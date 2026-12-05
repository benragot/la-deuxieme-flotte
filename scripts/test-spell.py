#!/usr/bin/env python3
"""Testeur de sort en combat, headless (aucune interface graphique) : vérifie qu'un sort marche vraiment.

Construit sur le bot (`scripts/dofusbot/`). Crée si besoin le compte `bot` et un Cra dédié « Bug-Testeur »
(jamais les personnages de l'humain), lui ajoute le sort testé dans PLAYER_SPELL (personnage déconnecté),
l'emmène à Astrub, engage un groupe de monstres puis, au premier tour, lance le sort sur une case libre à portée.

Contrôles :
  - le serveur accepte le lancer (pas de GA;0) ;
  - si le sort invoque (effets 181/185/405), un paquet GA;181 (ou 185/405) arrive et le sprite invoqué
    porte bien l'un des monstres attendus ;
  - aucune nouvelle exception dans le journal d'erreurs du serveur pendant le test (--errors-log).
Puis le combat continue normalement (Flèches) jusqu'à la fin : l'IA de l'invocation est exercée aussi.

Usage (serveur lancé) :
  python3 -I scripts/test-spell.py [--spell 370] [--level 6] [--name Bug-Testeur] [--minutes 10] [-v]
                                   [--errors-log server/logs/errors.log] [--far]
"""
from __future__ import annotations

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dofusbot import db, net  # noqa: E402
from dofusbot.bot import Bot, Fighter, FightStarted  # noqa: E402
from dofusbot.spells import parse_level  # noqa: E402
from dofusbot.world import World  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_SPELL_POSITION = 63  # PlayerSpell.DEFAULT_POSITION (hors barre)
INVOCATION_EFFECTS = ("181", "185", "405")  # MonsterInvocationModule : param1 = monstre, param2 = grade
DIRECTIONS = (1, 3, 5, 7)  # directions de combat (pas de diagonales)


def spell_level_raw(spell: int, level: int) -> str:
    rows = db.query(f"SELECT SPELL_LVL_{int(level)} FROM SPELL WHERE SPELL_ID = {int(spell)}")
    if not rows or not rows[0][0] or rows[0][0] == "NULL":
        raise SystemExit(f"Sort {spell} niveau {level} absent de la table SPELL")
    return rows[0][0]


def spell_min_player_level(spell: int, level: int) -> int | None:
    rows = db.query(f"SELECT SPELL_LVL_{int(level)} FROM SPELL WHERE SPELL_ID = {int(spell)}")
    parsed = parse_level(rows[0][0]) if rows and rows[0][0] and rows[0][0] != "NULL" else None
    return parsed.min_player_level if parsed else None


def expected_invocations(raw: str) -> dict[int, int]:
    """Monstres invoqués par ce niveau de sort (effets normaux + critiques) -> grade."""
    normal, critical = raw.split("|")[:2]
    out = {}
    for e in (normal + ";" + critical).split(";"):
        p = e.split(",")
        if len(p) > 2 and p[0] in INVOCATION_EFFECTS:
            out[int(p[1])] = int(p[2])
    return out


def ensure_character(args, log) -> int:
    rows = db.query(f"SELECT PLAYER_ID FROM PLAYER WHERE PLAYER_NAME = {db.sql_str(args.name)}")
    if rows:
        return int(rows[0][0])
    conn = net.connect_game(args.user, args.password, log=log if args.verbose else None)
    player_id, _ = net.select_or_create(conn, args.name)
    conn.close()
    time.sleep(1.0)  # laisse le serveur sauver et décharger le personnage avant d'écrire PLAYER_SPELL
    log(f"personnage {args.name} créé (id {player_id})")
    return player_id


def grant_spell(player_id: int, spell: int, level: int) -> None:
    """Personnage déconnecté : le grimoire est relu au prochain chargement (SpellBookService#load)."""
    db.query("INSERT INTO PLAYER_SPELL (PLAYER_ID, SPELL_ID, CLASS_SPELL, SPELL_LEVEL, SPELL_POSITION) "
             f"VALUES ({int(player_id)}, {int(spell)}, 0, {int(level)}, {DEFAULT_SPELL_POSITION}) "
             "ON DUPLICATE KEY UPDATE SPELL_LEVEL = VALUES(SPELL_LEVEL)")


class SpellTester(Bot):
    def __init__(self, *a, spell: int, spell_raw: str, expected: dict[int, int], far: bool = False, **kw):
        super().__init__(*a, **kw)
        self.far = far
        self.test_spell = spell
        self.test_level = parse_level(spell_raw)
        self.expected = expected
        self.result: dict | None = None  # rempli au premier tour de combat
        self.capture: list[str] | None = None

    def on_packet(self, p: str) -> None:
        if self.capture is not None:
            self.capture.append(p)
        super().on_packet(p)

    def target_cells(self) -> list[int]:
        """Cases libres et praticables à portée du sort, les plus proches d'abord."""
        f, me = self.fight, self.me()
        occupied = {x.cell for x in f.fighters.values() if not x.dead}
        lvl = self.test_level
        cells = [c for c in self.map.walkable if c not in occupied
                 and lvl.range_min <= self.map.distance(me.cell, c) <= max(lvl.range_max, lvl.range_min)]
        if lvl.line_only:
            cells = [c for c in cells if self.map.aligned(me.cell, c)]
        if lvl.range_min == 0 and me.cell not in cells:
            cells.append(me.cell)  # portée minimale 0 (soins, sorts sur soi) : la case du lanceur est une cible valide
        if self.far:  # portée maximale d'abord (contrôle des portées du client 1.29.1)
            return sorted(cells, key=lambda c: (-self.map.distance(me.cell, c), c))
        return sorted(cells, key=lambda c: (self.map.distance(me.cell, c), c))

    def test_cast(self) -> None:
        me = self.me()
        res = {"cast": False, "invocations": [], "refused": [], "messages": [], "ap": me.ap}
        if me.ap < self.test_level.ap:
            res["error"] = f"PA insuffisants ({me.ap} < {self.test_level.ap})"
            self.result = res
            return
        for cell in self.target_cells()[:6]:
            self.capture = []
            ok = self.fight_action(f"GA300{self.test_spell};{cell}")
            self.c.drain(0.8, on_packet=self.on_packet)  # GA;181 / GTM éventuels après GAF
            packets, self.capture = self.capture, None
            res["messages"] += [p for p in packets if p.startswith("Im")]
            if not ok or any(p.startswith("GA;0") for p in packets):
                res["refused"].append(cell)
                continue
            res["cast"], res["cell"] = True, cell
            res["distance"] = self.map.distance(me.cell, cell)
            for p in packets:
                head = p[2:].split(";")
                if len(head) >= 4 and head[1] in INVOCATION_EFFECTS:
                    # GA;181;<lanceur>;+<cellule>;<dir>;0;<id>;<monstre>;-2;<gfx>;<grade>;… (sprite = suite du paquet)
                    sprite = ";".join(head[3:]).lstrip("+").split(";")
                    inv = {"packet": p[:120], "id": int(sprite[3]), "monster": int(sprite[4]),
                           "grade": int(sprite[7]) if len(sprite) > 7 and sprite[7].isdigit() else None}
                    res["invocations"].append(inv)
                    self.fight.fighters[inv["id"]] = Fighter(inv["id"], int(sprite[0]), self.fight.my_team)
            me.ap -= self.test_level.ap
            break
        self.result = res

    def play_turn(self) -> None:
        if self.result is None:
            self.test_cast()
        super().play_turn()

    def step_to_fight(self) -> None:
        """Va à Astrub et engage le premier groupe atteignable (lève FightStarted)."""
        zone = self.zone()
        zone_maps = self.world.maps_in_subareas(zone.subareas)
        if self.map.id not in zone_maps:
            self.log(f"  direction {zone.name}")
            if not self.travel(zone_maps):
                raise net.ProtocolError(f"impossible d'atteindre {zone.name}")
            return
        life, max_life = self.current_life(), self.life[1]
        if life < 0.7 * max_life:
            self.drain(min(60, int(max_life - life) + 1))
            return
        if self.attack_group():
            return
        exits = [t for t in self.world.exits(self.map.id, self.cell) if t.map in zone_maps]
        if exits:
            self.take_trigger(self.rng.choice(exits))


def errors_size(path: str) -> int:
    try:
        return os.path.getsize(path)
    except OSError:
        return -1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--spell", type=int, default=370, help="sort testé (défaut 370 : Invocation d'Arakne)")
    ap.add_argument("--level", type=int, help="niveau du sort donné au testeur (défaut : le plus haut niveau "
                                              "autorisé pour le niveau du personnage, champ 18 du sort)")
    ap.add_argument("--user", default="bot")
    ap.add_argument("--password", default="bot")
    ap.add_argument("--name", default="Bug-Testeur")
    ap.add_argument("--minutes", type=float, default=10)
    ap.add_argument("--errors-log", default=os.path.join(ROOT, "server", "logs", "errors.log"))
    ap.add_argument("--seed", type=int)
    ap.add_argument("--far", action="store_true", help="vise les cases à portée maximale d'abord")
    ap.add_argument("-v", "--verbose", action="store_true", help="affiche tous les paquets")
    args = ap.parse_args()
    t0 = time.monotonic()

    def log(msg):
        print(f"[{int(time.monotonic() - t0):4d}s] {msg}", flush=True)

    rows = db.query(f"SELECT PLAYER_LEVEL FROM PLAYER WHERE PLAYER_NAME = {db.sql_str(args.name)}")
    player_level = int(rows[0][0]) if rows else 1
    if args.level is None:  # sinon le serveur refuse le lancer (Im1169 : niveau de personnage insuffisant)
        args.level = max([lv for lv in range(1, 7) if (pl := spell_min_player_level(args.spell, lv)) is not None
                          and pl <= player_level] or [1])
    raw = spell_level_raw(args.spell, args.level)
    expected = expected_invocations(raw)
    name = db.query(f"SELECT SPELL_NAME FROM SPELL WHERE SPELL_ID = {args.spell}")[0][0]
    log(f"sort {args.spell} « {name} » niveau {args.level}"
        + (f", invocations attendues : {expected}" if expected else ""))
    for mid in expected:
        if not db.query(f"SELECT 1 FROM MONSTER_TEMPLATE WHERE MONSTER_ID = {mid}"):
            log(f"  ATTENTION : monstre {mid} absent de MONSTER_TEMPLATE (le serveur lèvera EntityNotFoundException)")

    if db.ensure_account(args.user, args.password):
        log(f"compte {args.user} créé")
    try:
        player_id = ensure_character(args, log)
        grant_spell(player_id, args.spell, args.level)
        conn = net.connect_game(args.user, args.password, log=log if args.verbose else None)
        player_id, ask = net.select_or_create(conn, args.name)
        bot = SpellTester(conn, player_id, World(), log=log, seed=args.seed, max_group_ratio=3.0,
                          spell=args.spell, spell_raw=raw, expected=expected, far=args.far)
        bot.on_packet(ask)
        bot.enter_game()
        log(f"en jeu : {args.name} niveau {bot.level}, carte {bot.map.id}, sort {args.spell} "
            f"niveau {bot.spells.get(args.spell)}")
        if args.spell not in bot.spells:
            print(f"ÉCHEC : le sort {args.spell} n'est pas dans le grimoire envoyé par le serveur (SL)")
            return 1
        err_before = errors_size(args.errors_log)
        deadline = t0 + args.minutes * 60
        while bot.result is None and time.monotonic() < deadline:
            try:
                if bot.fight is not None:
                    raise FightStarted()
                bot.step_to_fight()
            except FightStarted:
                bot.run_fight()
        bot.c.close()
    except net.ProtocolError as e:
        print(f"ÉCHEC : {e}")
        return 1

    res = bot.result
    if res is None:
        print(f"ÉCHEC : aucun combat engagé en {args.minutes} min")
        return 1
    new_errors = ""
    err_after = errors_size(args.errors_log)
    if err_before >= 0 and err_after > err_before:
        with open(args.errors_log, encoding="utf-8", errors="replace") as fh:
            fh.seek(err_before)
            new_errors = fh.read()
    log(f"résultat : {res}")
    problems = []
    if res.get("error"):
        problems.append(res["error"])
    elif not res["cast"]:
        problems.append(f"lancer refusé sur les cases {res['refused']} (messages {res['messages']})")
    elif expected:
        if not res["invocations"]:
            problems.append("aucune invocation (pas de GA;181/185/405)")
        elif not all(inv["monster"] in expected for inv in res["invocations"]):
            problems.append(f"monstre invoqué inattendu {[i['monster'] for i in res['invocations']]}")
    if new_errors:
        first = next((line for line in new_errors.splitlines() if "Exception" in line), new_errors[:300])
        problems.append(f"nouvelle erreur serveur : {first.strip()[:300]}")
    if problems:
        print("ÉCHEC : " + " ; ".join(problems))
        return 1
    what = ", ".join(f"monstre {i['monster']} grade {i['grade']} (id {i['id']})" for i in res["invocations"])
    print(f"OK : sort {args.spell} niveau {args.level} (PA {bot.test_level.ap}, portée {bot.test_level.range_min}-"
          f"{bot.test_level.range_max}) lancé case {res['cell']} à {res['distance']} cases" + (f", invocation : {what}" if what else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
