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
     on ne casse qu'une partie ; la pile restante, le Dofus, la ressource et l'arme sont intacts ;
  6. tour 3 : 1001 anneaux, envoyés par paquets de 200 (« EMO+id|1+id|1… », bouton « Tout ajouter » du client) : 1000 acceptés,
     le dernier refusé (concasseur plein) ; retrait groupé, remise, casse ; seul l'anneau refusé reste.
Exemple (instance de test, concasseur activé : flavors/temporix) :
  FLAVOR=temporix DB_NAME=araknemu_temporix_test_f REALM_PORT=22444 GAME_PORT=23555 python3 -I scripts/test-crusher.py
Les équipements viennent de la table de drops (EQUIPMENT_DROP) ; --items id,id,… pour imposer les modèles du tour 1.
"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dofusbot import db, net, testkit  # noqa: E402
from dofusbot.db import fixed_effects  # noqa: E402
from dofusbot.world import GameMap  # noqa: E402

CRUSHER_MAP, CRUSHER_CELL, SKILL = 2051, 257, 181
DEFAULT_ITEMS = "892,1497,6500,6804,8273"  # niveaux 4, 30, 60, 100, 100
EQUIPMENT_TYPES = (1, 9, 10, 11, 16, 17)


def rune_weights() -> tuple[dict[int, tuple[int, float]], dict[str, float], dict[str, float]]:
    """(rune -> (bonus, poids), poids par point selon l'identifiant d'effet hexadécimal, poids de la rune de base)."""
    runes = {rune: (bonus, weight / 100) for rune, (bonus, weight) in testkit.rune_table().items()}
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
    ap = testkit.parser(__doc__)
    ap.add_argument("--items", default=DEFAULT_ITEMS, help="modèles d'équipements du tour 1 (ids séparés par des virgules)")
    args = ap.parse_args()
    db.require_test()
    log = testkit.logger()
    problems, check = testkit.checker(log)

    runes, unit, base = rune_weights()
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

    # --- 0. le personnage existe ; hors ligne, on le place et on lui donne ses objets
    pid = testkit.prepare_character(args, log)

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
    bulk = range(1000, 2001)  # tour 3 : 1001 entrées séparées
    ring = db.sql_str(fixed_effects(templates[stack_tpl][4]))
    db.query("INSERT INTO PLAYER_ITEM (PLAYER_ID, ITEM_ENTRY_ID, ITEM_TEMPLATE_ID, ITEM_EFFECTS, QUANTITY, POSITION) VALUES "
             + ",".join(f"({pid}, {e}, {stack_tpl}, {ring}, 1, -1)" for e in bulk))
    log(f"{args.name} placé carte {CRUSHER_MAP} case {start}, {len(rows)} lignes d'inventaire")

    def inventory() -> dict[int, tuple[int, int]]:
        """entrée -> (modèle, quantité), depuis la base (le serveur enregistre chaque changement d'inventaire)."""
        return {int(e): (int(t), int(q)) for e, t, q in db.query(
            f"SELECT ITEM_ENTRY_ID, ITEM_TEMPLATE_ID, QUANTITY FROM PLAYER_ITEM WHERE PLAYER_ID = {pid}")}

    def rune_weight_in_inventory() -> tuple[float, dict[int, int]]:
        found = {t: q for t, q in inventory().values() if t in runes}
        return sum(runes[t][1] * q for t, q in found.items()), found

    try:
        seen: list[str] = []
        bot = testkit.connect(args, log, capture=seen)
        check(bot.map.id == CRUSHER_MAP, f"carte {bot.map.id} à l'entrée en jeu (attendu {CRUSHER_MAP})")

        def open_window() -> None:
            bot.approach(CRUSHER_CELL)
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

        # --- 6. tour 3 : 1001 anneaux en paquets groupés
        def move_bulk(sign: str) -> list[str]:
            seen.clear()
            for i in range(0, len(bulk), 200):
                bot.c.send("EMO" + "".join(f"{sign}{e}|1" for e in bulk[i:i + 200]))
            bot.drain(3)
            return [p for p in seen if p.startswith(("EMKO", "cs"))]

        got = move_bulk("+")
        check(sum(p.startswith("EMKO+") for p in got) == 1000, f"tour 3 : 1000 anneaux acceptés ({len(got)} réponses)")
        check(sum(p.startswith("cs") for p in got) == 1, "tour 3 : le 1001e est refusé avec un message")
        check(sum(p.startswith("EMKO-") for p in move_bulk("-")) == 1000, "tour 3 : retrait groupé")
        move_bulk("+")
        before_weight, _ = rune_weight_in_inventory()
        seen.clear()
        begin = time.monotonic()
        bot.c.send("EK")
        check(bot.wait("EcK", "EV", timeout=60) == "EcK", f"tour 3 : 1000 anneaux brisés en {time.monotonic() - begin:.1f} s")
        bot.drain(2)
        left = [e for e in inventory() if e in bulk]
        check(left == [2000], f"tour 3 : seul l'anneau refusé reste ({left[:5]})")
        gained = rune_weight_in_inventory()[0] - before_weight
        check(1000 * total * 0.6 <= gained <= 1000 * total * 0.7, f"tour 3 : {gained:.0f} points de runes (65 % de {1000 * total:.0f} attendus)")
        seen.clear()
        bot.c.send("EV")
        bot.wait("EV", timeout=5)
        bot.c.close()
    except net.ProtocolError as e:
        problems.append(str(e))
    return testkit.finish(problems, "concasseur (fenêtre, refus, casse, runes, pile partielle, fermeture)")


if __name__ == "__main__":
    sys.exit(main())
