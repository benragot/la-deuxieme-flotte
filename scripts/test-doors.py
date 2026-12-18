#!/usr/bin/env python3
"""Testeur des portes à dalles ouvertes (exploration.openDoors, mods/server/mods.env OPEN_DOORS), headless, un seul joueur.

Pour chaque carte de OPEN_DOORS, « Bug-Testeur » (compte `bot`, rendu maître du jeu pour la commande `goto`) :
  1. est posé sur une case d'arrivée de la carte d'où la porte fermée bloque quelque chose ;
  2. reçoit, après GI, les paquets GDC (cases praticables) et GDF (porte ouverte, image 3) de toutes les cases de la carte ;
  3. marche à travers la porte jusqu'au déclencheur qu'elle bloquait (nouvelle carte attendue), sinon jusqu'à une case
     de la porte : le serveur doit accepter le chemin complet.
--closed : contrôle inverse sur un serveur lancé avec OPEN_DOORS=" " : aucun paquet, chemin refusé ou tronqué (sauf déclencheur
posé sur la porte : là c'est le client qui s'arrête devant une case `movement` 0, ank.battlefield.utils.Pathfinding).

Préparation (serveur de test ARRÊTÉ) : python3 -I scripts/test-doors.py --prepare
Puis (serveur de test lancé) : REALM_PORT=16444 GAME_PORT=17555 FLAVOR=… DB_NAME=…_test python3 -I scripts/test-doors.py [--only 10700,2017] [-v]
"""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dofusbot import db, net, testkit  # noqa: E402
from dofusbot.flavor import ROOT  # noqa: E402
from dofusbot.world import World  # noqa: E402


def open_doors() -> dict[int, list[int]]:
    """OPEN_DOORS de mods/server/mods.env : {carte: [cases]}."""
    value = re.search(r'OPEN_DOORS:=([^}]*)\}', (ROOT / "mods/server/mods.env").read_text(encoding="utf-8")).group(1)
    return {int(m): [int(c) for c in cells.split(",")] for m, cells in (e.split(":") for e in value.split("|"))}


def arrivals(world: World) -> dict[int, set[int]]:
    """Cases d'arrivée de chaque carte : téléports, victoires de donjon, PNJ."""
    out: dict[int, set[int]] = {}
    for trigs in world.triggers.values():
        for t in trigs.values():
            out.setdefault(t.map, set()).add(t.target_cell)
    for m, c in db.query("SELECT WIN_FIGHT_TELEPORT_MAP_ID, WIN_FIGHT_TELEPORT_CELL_ID FROM MONSTER_GROUP WHERE WIN_FIGHT_TELEPORT_MAP_ID > 0"):
        out.setdefault(int(m), set()).add(int(c))
    return out


def base(gm, cells: list[int]) -> set[int]:
    """Cases praticables porte fermée : un déclencheur l'est aussi (TriggerCell ; le client finit un chemin sur une case
    `movement` 1), sauf s'il est sur la porte elle-même (`movement` 0 : le client s'arrête avant)."""
    return set(gm.walkable) | (set(gm.triggers) - set(cells))


def plan(gm, cells: list[int], starts: set[int]) -> list[tuple[int, int, int | None]]:
    """[(départ, but, carte attendue ou None)] : par case de départ, un déclencheur que seule la porte ouverte rend
    atteignable ; à défaut, une case de la porte. Modifie gm.walkable : à remettre par l'appelant."""
    closed = base(gm, cells)
    starts = sorted(c for c in starts if c in closed) or sorted(gm.walkable)
    trips = []
    for s in starts:
        gm.walkable = closed
        before = {t.cell for t in gm.reachable_triggers(s)}
        gm.walkable = closed | set(cells)
        new = sorted((t for t in gm.reachable_triggers(s) if t.cell not in before and t.cell != s), key=lambda t: t.cell)
        if new and new[0].map not in {t for _, _, t in trips}:
            trips.append((s, new[0].cell, new[0].map))
    for s in [] if trips else starts:
        door = next((c for c in cells if c in gm.reachable(s) and c not in gm.triggers), None)
        if door is not None:
            return [(s, door, None)]
    return trips


def main() -> int:
    ap = testkit.parser(__doc__)
    ap.add_argument("--prepare", action="store_true", help="compte bot maître du jeu (serveur arrêté)")
    ap.add_argument("--only", help="cartes à tester, séparées par des virgules")
    ap.add_argument("--closed", action="store_true", help="contrôle : serveur lancé avec OPEN_DOORS vide")
    args = ap.parse_args()
    log = testkit.logger()
    if args.prepare:
        db.require_test()
        db.ensure_account(args.user, args.password)
        db.query(f"UPDATE ACCOUNT SET PERMISSIONS = 1023 WHERE USERNAME = {db.sql_str(args.user)}")
        print("OK : compte maître du jeu prêt")
        return 0

    doors = open_doors()
    if args.only:
        doors = {m: c for m, c in doors.items() if str(m) in args.only.split(",")}
    world = World()
    arr = arrivals(world)
    problems, check = testkit.checker(log)
    bot = testkit.connect(args, log, world=world)
    capture: list[str] = []
    bot.capture = capture
    for mid, cells in sorted(doors.items()):
        if mid not in world.raw:
            log(f"carte {mid} absente de ce jeu : ignorée")
            continue
        gm = world.map(mid)
        raw = set(gm.walkable)
        trips = plan(gm, cells, arr.get(mid, set()))
        gm.walkable = raw
        check(bool(trips), f"{mid} : un chemin passe par la porte {cells}")
        for start, goal, target in trips:
            test_trip(args, bot, capture, check, gm, mid, cells, start, goal, target)
    bot.c.close()
    return testkit.finish(problems, f"{len(doors)} cartes : portes {'fermées' if args.closed else 'ouvertes, franchies seul'}")


def test_trip(args, bot, capture, check, gm, mid, cells, start, goal, target) -> None:
    if True:
        bot.c.send(f"BAgoto map {mid} cell {start} --force")
        if bot.map is not None and bot.map.id == mid:
            bot.drain(1.0)
        else:
            bot.wait("GDM|", timeout=6)
        capture.clear()
        bot.refresh_map()
        gdc = next((x for x in capture if x.startswith("GDC")), "")
        gdf = next((x for x in capture if x.startswith("GDF|")), "")
        sent = {int(c.split(";")[0]) for c in gdc[3:].split("|") if c}
        if args.closed:
            check(not gdc and not gdf, f"{mid} : aucun paquet de porte (serveur sans OPEN_DOORS)")
        else:
            check(sent == set(cells) and gdf == "GDF|" + "|".join(f"{c};3" for c in cells), f"{mid} : GDC + GDF reçus pour {cells}")
        closed = set(gm.walkable)
        gm.walkable = base(gm, cells) | set(cells)  # ce que voit un client qui a reçu GDC
        try:
            accepted = bot.move_to(goal)
            changed = False
            if target is not None:
                try:
                    bot.wait("GDM|", timeout=4)
                    bot.refresh_map()
                    changed = bot.map.id == target
                except net.ProtocolError:
                    pass
        finally:
            gm.walkable = closed
        what = f"déclencheur {goal} -> carte {target}" if target else f"case de porte {goal}"
        if args.closed and goal in cells:
            # Déclencheur sur la porte : le serveur l'accepte (TriggerCell), c'est le client qui s'arrête devant (`movement` 0)
            bot.log(f"     {mid} : {what} sur la porte, bloqué par le client seulement (serveur : {'accepté' if changed else 'refusé'})")
        elif args.closed:
            check(not (changed if target else accepted), f"{mid} : depuis {start}, {what} refusé porte fermée")
        else:
            check(changed if target else accepted, f"{mid} : depuis {start}, {what} atteint à travers la porte")


if __name__ == "__main__":
    sys.exit(main())
