#!/usr/bin/env python3
"""Testeur du concasseur (TemporiX), headless : fenêtre de craft, refus, casse, runes rendues. Aucune interface graphique.

« Bug-Testeur » (compte `bot`, jamais un personnage de l'humain) est placé sur la carte du concasseur (2051, objet 7021
case 257) avec des équipements du jeu (jets maximaux, insérés en base : le personnage est hors ligne à ce moment-là),
puis, par le réseau :
  1. marche jusqu'au concasseur, GA500<case>;181 -> « ECK3|8;181 » (fenêtre de craft du client, 8 cases) ;
  2. EMO+ d'un Dofus, d'une ressource et d'une arme sans bonus -> refusés (aucun EMKO, message du serveur) ;
  3. EMO+ des équipements -> « EMKO+<id>|<qté> » ; EMO- retire une ligne (« EMKO-<id> ») ;
  4. EK -> « EcK » (le client vide sa grille), les équipements disparaissent (OR / OQ), les runes arrivent (OAKO, Im021) ;
     en base : lignes retirées, runes présentes, poids de runes dans [50 %, 80 %] de celui des bonus (à une rune de base près) ;
  5. EK sur une grille vide : rien ; EV ferme (« EV ») ; on rouvre la fenêtre, on recommence (tour 2) avec une pile dont
     on ne casse qu'une partie ; la pile restante, le Dofus, la ressource et l'arme sont intacts.
Exemple (instance de test, concasseur activé : flavors/temporix) :
  FLAVOR=temporix DB_NAME=araknemu_temporix_test_f REALM_PORT=22444 GAME_PORT=23555 python3 -I scripts/test-crusher.py
Les équipements viennent de la table de drops (EQUIPMENT_DROP) ; --items id,id,… pour imposer les modèles du tour 1.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dofusbot import db, net  # noqa: E402
from dofusbot.bot import Bot  # noqa: E402
from dofusbot.world import GameMap, World  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RUNE_TABLE = ROOT / "server/src/main/java/fr/quatrevieux/araknemu/game/exploration/crusher/RuneTable.java"
CRUSHER_MAP, CRUSHER_CELL, SKILL = 2051, 257, 181
DEFAULT_ITEMS = "892,1497,6500,6804,8273"  # niveaux 4, 30, 60, 100, 100
EQUIPMENT_TYPES = (1, 9, 10, 11, 16, 17)


def rune_table() -> tuple[dict[int, tuple[int, float]], dict[str, float], dict[str, float]]:
    """(rune -> (bonus, poids), poids par point selon l'identifiant d'effet hexadécimal, poids de la rune de base)."""
    runes = {int(i): (int(b), int(w) / 100) for i, b, w in
             re.findall(r"add\((\d+), (?:Effect\.\w+|null), (\d+), (\d+)\);", RUNE_TABLE.read_text())}
    unit: dict[str, float] = {}
    base: dict[str, float] = {}
    for rid, effects in db.query(f"SELECT ITEM_TEMPLATE_ID, ITEM_EFFECTS FROM ITEM_TEMPLATE WHERE ITEM_TEMPLATE_ID IN ({','.join(map(str, runes))})"):
        effect = (effects or "").split("#")[0]
        if effect and effect != "31b":  # 31b : rune de chasse, sans caractéristique
            bonus, weight = runes[int(rid)]
            unit[effect] = weight / bonus
            base[effect] = min(base.get(effect, weight), weight)
    unit["70"] = unit["79"]  # effet 112 (ancien dommages) = dommages
    base["70"] = base["79"]
    return runes, unit, base


def fixed_effects(effects: str) -> str:
    """Jet maximal, valeurs fixes (comme give-items.py --with-effects)."""
    out = []
    for e in filter(None, effects.split(",")):
        f = e.split("#")
        if len(f) >= 3 and f[2] not in ("", "0"):
            f = [f[0], f[2], "0", "0", f"0d0+{int(f[2], 16)}"]
        out.append("#".join(f))
    return ",".join(out)


def bonus_weight(effects: str, unit: dict[str, float], base: dict[str, float]) -> tuple[float, float]:
    """(poids total des bonus à rune, marge d'arrondi = une rune de base par bonus) d'un objet à jets fixes."""
    total, slack = 0.0, 0.0
    for e in filter(None, effects.split(",")):
        f = e.split("#")
        if f[0] in unit and int(f[1], 16) > 0:
            total += int(f[1], 16) * unit[f[0]]
            slack += base[f[0]]  # le reste est arrondi au hasard : au plus une rune de base de plus ou de moins
    return total, slack


def main() -> int:  # noqa: C901
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--items", default=DEFAULT_ITEMS, help="modèles d'équipements du tour 1 (ids séparés par des virgules)")
    ap.add_argument("--user", default="bot")
    ap.add_argument("--password", default="bot")
    ap.add_argument("--name", default="Bug-Testeur")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()
    t0 = time.monotonic()

    def log(msg):
        print(f"[{int(time.monotonic() - t0):4d}s] {msg}", flush=True)

    problems: list[str] = []

    def check(ok: bool, msg: str) -> None:
        log(("ok   " if ok else "ÉCHEC ") + msg)
        if not ok:
            problems.append(msg)

    runes, unit, base = rune_table()
    round1 = [int(i) for i in args.items.split(",")]
    templates = {int(r[0]): r for r in db.query(
        "SELECT ITEM_TEMPLATE_ID, ITEM_TYPE, ITEM_NAME, ITEM_LEVEL, IFNULL(ITEM_EFFECTS, '') FROM ITEM_TEMPLATE "
        f"WHERE ITEM_TEMPLATE_ID IN ({','.join(map(str, round1 + [1497]))})")}
    for t in round1:
        if t not in templates or int(templates[t][1]) not in EQUIPMENT_TYPES:
            raise SystemExit(f"modèle {t} inconnu ou pas un équipement cassable (types {EQUIPMENT_TYPES})")
    # Tour 2 : une pile de 3 anneaux (on n'en casse que 1), et les objets à refuser
    stack_tpl = 1497
    dofus = int(db.query("SELECT ITEM_TEMPLATE_ID FROM ITEM_TEMPLATE WHERE ITEM_TYPE = 23 ORDER BY ITEM_TEMPLATE_ID LIMIT 1")[0][0])
    resource = int(db.query("SELECT ITEM_TEMPLATE_ID FROM ITEM_TEMPLATE WHERE ITEM_TYPE = 48 ORDER BY ITEM_TEMPLATE_ID LIMIT 1")[0][0])
    weapon = None
    for tid, effects in db.query("SELECT ITEM_TEMPLATE_ID, IFNULL(ITEM_EFFECTS, '') FROM ITEM_TEMPLATE WHERE ITEM_TYPE = 6 AND ITEM_LEVEL < 20 ORDER BY ITEM_TEMPLATE_ID"):
        if effects and not any(e.split("#")[0] in unit for e in effects.split(",")):
            weapon = int(tid)  # arme dont tous les effets sont des dégâts : aucune rune
            break
    if weapon is None:
        raise SystemExit("aucune arme sans bonus trouvée dans la base")
    log(f"à refuser : Dofus {dofus}, ressource {resource}, arme sans bonus {weapon}")

    if db.ensure_account(args.user, args.password):
        log(f"compte {args.user} créé")

    # --- 0. le personnage existe ; hors ligne, on le place et on lui donne ses objets
    conn = net.connect_game(args.user, args.password, log=log if args.verbose else None)
    player_id, _ = net.select_or_create(conn, args.name)
    conn.close()
    pid = int(player_id)
    time.sleep(3)  # enregistrement du personnage à la déconnexion

    crusher = GameMap.load(CRUSHER_MAP)
    start = min((c for c in crusher.walkable if c not in crusher.triggers), key=lambda c: (crusher.distance(c, CRUSHER_CELL), c))
    entries: dict[int, int] = {}  # modèle -> entrée d'inventaire
    rows = []
    stack_entry = 50  # pile de 3 anneaux identiques (jets maximaux) pour le tour 2
    for n, (tid, qty) in enumerate([(t, 1) for t in round1] + [(dofus, 1), (resource, 5), (weapon, 1)], start=1):
        entries[tid] = n
        effects = fixed_effects(templates[tid][4]) if tid in round1 else ""
        rows.append(f"({pid}, {n}, {tid}, {db.sql_str(effects)}, {qty}, -1)")
    rows.append(f"({pid}, {stack_entry}, {stack_tpl}, {db.sql_str(fixed_effects(templates[stack_tpl][4]))}, 3, -1)")
    db.query(f"DELETE FROM PLAYER_ITEM WHERE PLAYER_ID = {pid}")
    db.query("INSERT INTO PLAYER_ITEM (PLAYER_ID, ITEM_ENTRY_ID, ITEM_TEMPLATE_ID, ITEM_EFFECTS, QUANTITY, POSITION) VALUES " + ",".join(rows))
    db.query(f"UPDATE PLAYER SET MAP_ID = {CRUSHER_MAP}, CELL_ID = {start} WHERE PLAYER_ID = {pid}")
    log(f"{args.name} placé carte {CRUSHER_MAP} case {start}, {len(rows)} lignes d'inventaire")

    def inventory() -> dict[int, tuple[int, int]]:
        """entrée -> (modèle, quantité), depuis la base (le serveur enregistre chaque changement d'inventaire)."""
        return {int(e): (int(t), int(q)) for e, t, q in db.query(
            f"SELECT ITEM_ENTRY_ID, ITEM_TEMPLATE_ID, QUANTITY FROM PLAYER_ITEM WHERE PLAYER_ID = {pid}")}

    def rune_weight_in_inventory() -> tuple[float, dict[int, int]]:
        found = {t: q for t, q in inventory().values() if t in runes}
        return sum(runes[t][1] * q for t, q in found.items()), found

    try:
        conn = net.connect_game(args.user, args.password, log=log if args.verbose else None)
        _, ask = net.select_or_create(conn, args.name)
        bot = Bot(conn, player_id, World(), log=log)
        seen: list[str] = []
        base_on_packet = bot.on_packet

        def on_packet(p: str) -> None:
            seen.append(p)
            base_on_packet(p)

        bot.on_packet = on_packet
        bot.on_packet(ask)
        bot.enter_game()
        bot.drain(1.0)
        check(bot.map.id == CRUSHER_MAP, f"carte {bot.map.id} à l'entrée en jeu (attendu {CRUSHER_MAP})")

        def open_window() -> None:
            near = sorted(bot.map.reachable(bot.cell, blocked=bot.occupied()), key=lambda c: bot.map.distance(c, CRUSHER_CELL))
            for c in near[:4]:
                if bot.move_to(c):
                    break
            seen.clear()
            bot.c.send(f"GA500{CRUSHER_CELL};{SKILL}")
            got = bot.wait("ECK", timeout=5)
            check(got == "ECK3|8;181", f"fenêtre de craft : {got}")

        def put(entry: int, qty: int) -> list[str]:
            seen.clear()
            bot.c.send(f"EMO+{entry}|{qty}")
            bot.drain(0.8)
            return [p for p in seen if p.startswith(("EMKO", "cs"))]

        def take(entry: int, qty: int) -> list[str]:
            seen.clear()
            bot.c.send(f"EMO-{entry}|{qty}")
            bot.drain(0.8)
            return [p for p in seen if p.startswith("EMKO")]

        def crush() -> list[str]:
            seen.clear()
            bot.c.send("EK")
            got = bot.wait("EcK", "EV", timeout=5)
            bot.drain(0.8)
            check(got == "EcK", f"EK -> {got}")
            return list(seen)

        # --- 1. fenêtre
        open_window()

        # --- 2. refus
        for what, tid in (("Dofus", dofus), ("ressource", resource), ("arme sans bonus", weapon)):
            got = put(entries[tid], 1)
            check(not any(p.startswith("EMKO") for p in got) and any(p.startswith("cs") for p in got),
                  f"{what} refusé avec un message ({got})")

        # --- 3. dépôt des équipements, retrait d'une ligne
        for tid in round1:
            got = put(entries[tid], 1)
            check(got[:1] == [f"EMKO+{entries[tid]}|1"], f"dépôt de {templates[tid][2]} (niveau {templates[tid][3]}) : {got}")
        got = take(entries[round1[0]], 1)
        check(got == [f"EMKO-{entries[round1[0]]}"], f"retrait d'une ligne : {got}")
        got = put(entries[round1[0]], 1)
        check(got[:1] == [f"EMKO+{entries[round1[0]]}|1"], f"remise de la ligne : {got}")

        # --- 4. casse
        before_weight, _ = rune_weight_in_inventory()
        seen_break = crush()
        check(any(p == "EcK" for p in seen_break), "EcK reçu")
        check(sum(1 for p in seen_break if p.startswith("OR")) >= len(round1), "OR : équipements retirés côté client")
        check(any(p.startswith("OAKO") for p in seen_break), "OAKO : runes reçues côté client")
        check(any(p.startswith("Im021") for p in seen_break), "Im021 : message d'obtention des runes")
        time.sleep(0.5)
        inv = inventory()
        for tid in round1:
            check(entries[tid] not in inv, f"{templates[tid][2]} retiré de l'inventaire")
        for tid in (dofus, resource, weapon):
            check(entries[tid] in inv, f"objet refusé {tid} toujours là")
        weight, found = rune_weight_in_inventory()
        low = high = 0.0
        for tid in round1:
            total, slack = bonus_weight(fixed_effects(templates[tid][4]), unit, base)
            low += total * 0.5 - slack
            high += total * 0.8 + slack
        log("runes : " + ", ".join(f"{q} x {t}" for t, q in sorted(found.items())) + f" = {weight - before_weight:.2f} points")
        for tid in round1:
            total, _ = bonus_weight(fixed_effects(templates[tid][4]), unit, base)
            log(f"  {templates[tid][2]} (niveau {templates[tid][3]}) : bonus pesant {total:.1f} points")
        check(max(0.0, low) <= weight - before_weight <= high,
              f"poids des runes {weight - before_weight:.2f} dans [{max(0.0, low):.2f} ; {high:.2f}]")

        # --- 5. grille vide, fermeture, nouvelle fenêtre
        seen.clear()
        bot.c.send("EK")
        bot.drain(0.8)
        check(not any(p.startswith(("EcK", "OR", "OQ")) for p in seen), "EK sur une grille vide : rien ne se passe")
        seen.clear()
        bot.c.send("EV")
        got = bot.wait("EV", timeout=5)
        check(got == "EV", "EV ferme la fenêtre")
        open_window()

        # --- tour 2 : une pile de 3 anneaux, on en casse 1
        got = put(stack_entry, 1)
        check(got[:1] == [f"EMKO+{stack_entry}|1"], f"tour 2 : dépôt d'1 anneau de la pile de 3 : {got}")
        before_weight, _ = rune_weight_in_inventory()
        crush()
        time.sleep(0.5)
        inv = inventory()
        check(inv.get(stack_entry, (0, 0)) == (stack_tpl, 2), f"pile restante {inv.get(stack_entry)} (attendu {(stack_tpl, 2)})")
        total, slack = bonus_weight(fixed_effects(templates[stack_tpl][4]), unit, base)
        weight, found = rune_weight_in_inventory()
        gained = weight - before_weight
        check(max(0.0, total * 0.5 - slack) <= gained <= total * 0.8 + slack,
              f"tour 2 : {gained:.2f} points de runes pour un bonus pesant {total:.1f}")
        seen.clear()
        bot.c.send("EV")
        bot.wait("EV", timeout=5)
        bot.c.close()
    except net.ProtocolError as e:
        print(f"ÉCHEC : {e}")
        return 1

    if problems:
        print("ÉCHEC : " + " ; ".join(problems))
        return 1
    print("OK : concasseur (fenêtre, refus, casse, runes, pile partielle, fermeture)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
