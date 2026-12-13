#!/usr/bin/env python3
"""Testeur de sort en combat, headless (aucune interface graphique) : vérifie qu'un sort marche vraiment.

Construit sur le bot (`scripts/dofusbot/`). Crée si besoin le compte `bot` et un Cra dédié « Bug-Testeur »
(jamais les personnages de l'humain), lui ajoute le sort testé dans PLAYER_SPELL (personnage déconnecté),
l'emmène à Astrub, engage un groupe de monstres puis, au premier tour, lance le sort sur une case libre à portée.

Contrôles :
  - le serveur accepte le lancer (pas de GA;0) ;
  - si le sort invoque (effets 181/185/405), un paquet GA;181 (ou 185/405) arrive et le sprite invoqué
    porte bien l'un des monstres attendus, au grade attendu ;
  - aucune nouvelle exception dans le journal d'erreurs du serveur pendant le test (--errors-log ; absent = échec).
Puis le combat continue normalement (Flèches) jusqu'à la fin : l'IA de l'invocation est exercée aussi.

Usage (serveur lancé) :
  python3 -I scripts/test-spell.py [--spell 370] [--level 6] [--name Bug-Testeur] [--minutes 10] [-v]
                                   [--errors-log … (défaut : selon REALM_PORT)] [--far]
"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dofusbot import db, net, spells, testkit  # noqa: E402
from dofusbot.bot import Bot, Fighter  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = os.environ.get("REALM_PORT", "4444")  # le journal suit le serveur visé (test-server.sh : logs/test-<port>/)
ERRORS_LOG = os.path.join(ROOT, "server" if PORT == "4444" else f"logs/test-{PORT}", "logs", "errors.log")
DEFAULT_SPELL_POSITION = 63  # PlayerSpell.DEFAULT_POSITION (hors barre)
INVOCATION_EFFECTS = ("181", "185", "405")  # MonsterInvocationModule : param1 = monstre, param2 = grade


def spell_level_raw(spell: int, level: int) -> str:
    rows = db.query(f"SELECT SPELL_LVL_{int(level)} FROM SPELL WHERE SPELL_ID = {int(spell)}")
    if not rows or not rows[0][0] or rows[0][0] == "NULL":
        raise SystemExit(f"Sort {spell} niveau {level} absent de la table SPELL")
    return rows[0][0]


def expected_invocations(raw: str) -> dict[int, set[int]]:
    """Monstres invoqués par ce niveau de sort (effets normaux + critiques) -> grades."""
    out: dict[int, set[int]] = {}
    for e in ";".join(raw.split("|")[:2]).split(";"):
        p = e.split(",")
        if len(p) > 2 and p[0] in INVOCATION_EFFECTS:
            out.setdefault(int(p[1]), set()).add(int(p[2]))
    return out


def grant_spell(player_id: int, spell: int, level: int) -> None:
    """Personnage déconnecté : le grimoire est relu au prochain chargement (SpellBookService#load)."""
    db.query("INSERT INTO PLAYER_SPELL (PLAYER_ID, SPELL_ID, CLASS_SPELL, SPELL_LEVEL, SPELL_POSITION) "
             f"VALUES ({int(player_id)}, {int(spell)}, 0, {int(level)}, {DEFAULT_SPELL_POSITION}) "
             "ON DUPLICATE KEY UPDATE SPELL_LEVEL = VALUES(SPELL_LEVEL)")


class SpellTester(Bot):
    def __init__(self, *a, spell: int, spell_raw: str, far: bool = False, **kw):
        super().__init__(*a, **kw)
        self.far = far
        self.test_spell = spell
        self.test_level = spells.parse_level(spell_raw)
        self.result: dict | None = None  # rempli au premier tour de combat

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


def main() -> int:
    ap = testkit.parser(__doc__)
    ap.add_argument("--spell", type=int, default=370, help="sort testé (défaut 370 : Invocation d'Arakne)")
    ap.add_argument("--level", type=int, help="niveau du sort donné au testeur (défaut : le plus haut niveau "
                                              "autorisé pour le niveau du personnage, champ 18 du sort)")
    ap.add_argument("--minutes", type=float, default=10)
    ap.add_argument("--errors-log", default=ERRORS_LOG, help="défaut : %(default)s")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--far", action="store_true", help="vise les cases à portée maximale d'abord")
    args = ap.parse_args()
    if not os.path.isfile(args.errors_log):
        raise SystemExit(f"ÉCHEC : journal d'erreurs du serveur introuvable ({args.errors_log}) : voir --errors-log")
    log = testkit.logger()

    rows = db.query(f"SELECT PLAYER_LEVEL FROM PLAYER WHERE PLAYER_NAME = {db.sql_str(args.name)}")
    player_level = int(rows[0][0]) if rows else 1
    if args.level is None:  # sinon le serveur refuse le lancer (Im1169 : niveau de personnage insuffisant)
        levels = spells.load([args.spell]).get(args.spell, [])
        args.level = max([n for n, lv in enumerate(levels, 1) if lv and lv.min_player_level <= player_level] or [1])
    raw = spell_level_raw(args.spell, args.level)
    expected = expected_invocations(raw)
    name = db.query(f"SELECT SPELL_NAME FROM SPELL WHERE SPELL_ID = {args.spell}")[0][0]
    log(f"sort {args.spell} « {name} » niveau {args.level}"
        + (f", invocations attendues : {expected}" if expected else ""))
    for mid in expected:
        if not db.query(f"SELECT 1 FROM MONSTER_TEMPLATE WHERE MONSTER_ID = {mid}"):
            log(f"  ATTENTION : monstre {mid} absent de MONSTER_TEMPLATE (le serveur lèvera EntityNotFoundException)")

    try:
        grant_spell(testkit.prepare_character(args, log), args.spell, args.level)
        bot = testkit.connect(args, log, bot_class=SpellTester, seed=args.seed, max_group_ratio=3.0,
                              spell=args.spell, spell_raw=raw, far=args.far)
        log(f"en jeu : {args.name} niveau {bot.level}, carte {bot.map.id}, sort {args.spell} "
            f"niveau {bot.spells.get(args.spell)}")
        if args.spell not in bot.spells:
            print(f"ÉCHEC : le sort {args.spell} n'est pas dans le grimoire envoyé par le serveur (SL)")
            return 1
        err_before = os.path.getsize(args.errors_log)
        deadline = time.monotonic() + args.minutes * 60
        while bot.result is None and time.monotonic() < deadline:
            bot.guarded_step()
        bot.c.close()
    except net.ProtocolError as e:
        print(f"ÉCHEC : {e}")
        return 1

    res = bot.result
    if res is None:
        print(f"ÉCHEC : aucun combat engagé en {args.minutes} min")
        return 1
    with open(args.errors_log, encoding="utf-8", errors="replace") as fh:
        if os.path.getsize(args.errors_log) >= err_before:  # plus petit : journal remplacé pendant le test, tout est neuf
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
        elif not all(inv["grade"] in expected.get(inv["monster"], ()) for inv in res["invocations"]):
            problems.append(f"monstre ou grade invoqué inattendu "
                            f"{[(i['monster'], i['grade']) for i in res['invocations']]}, attendu {expected}")
    if new_errors:
        first = next((line for line in new_errors.splitlines() if "Exception" in line), new_errors[:300])
        problems.append(f"nouvelle erreur serveur : {first.strip()[:300]}")
    if problems:
        return testkit.finish(problems, "")
    what = ", ".join(f"monstre {i['monster']} grade {i['grade']} (id {i['id']})" for i in res["invocations"])
    print(f"OK : sort {args.spell} niveau {args.level} (PA {bot.test_level.ap}, portée {bot.test_level.range_min}-"
          f"{bot.test_level.range_max}) lancé case {res['cell']} à {res['distance']} cases" + (f", invocation : {what}" if what else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
