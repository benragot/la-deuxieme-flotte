#!/usr/bin/env python3
"""Testeur de soleils, headless (aucune interface graphique) : chaque soleil au sol doit faire changer de carte.

Le personnage de test (« Bug-Testeur », compte `bot`, jamais un personnage de l'humain) visite toutes les cartes qu'il
peut rejoindre à pied depuis sa position et marche sur chaque soleil ; le serveur doit l'envoyer sur la carte
et la case prévues par MAP_TRIGGER. Sur chaque île : y placer d'abord le personnage (scripts/move-character.py,
serveur ARRÊTÉ). Complète le garde-fou hors ligne de build_flavor.py (dead_suns).

Usage (serveur lancé ; instance de test : REALM_PORT=14444 DB_NAME=araknemu_flotte_test FLAVOR=flotte) :
  python3 -I scripts/test-suns.py [--max-maps 100] [-v]
"""
from __future__ import annotations

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import flavor_maps as fm  # noqa: E402
from dofusbot import db, net  # noqa: E402
from dofusbot.bot import Bot  # noqa: E402
from dofusbot.world import World  # noqa: E402

TRIES = 4  # un groupe de monstres peut occuper le soleil un moment


def explore(world: World, start: tuple[int, int], max_maps: int) -> tuple[set[int], set[tuple[int, int]]]:
    """Cartes et passages (carte, case) accessibles à pied depuis `start`."""
    todo, nodes, maps, cells = [start], {start}, set(), set()
    while todo:
        mid, cell = todo.pop()
        maps.add(mid)
        if len(maps) > max_maps:
            raise SystemExit(f"ÉCHEC : plus de {max_maps} cartes accessibles : île non isolée ? (--max-maps)")
        for trig in world.exits(mid, cell):
            cells.add((mid, trig.cell))
            node = (trig.map, trig.target_cell)
            if node not in nodes:
                nodes.add(node)
                todo.append(node)
    return maps, cells


def main() -> int:  # noqa: C901
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--max-maps", type=int, default=100)
    ap.add_argument("--user", default="bot")
    ap.add_argument("--password", default="bot")
    ap.add_argument("--name", default="Bug-Testeur")
    ap.add_argument("-v", "--verbose", action="store_true", help="affiche tous les paquets")
    args = ap.parse_args()
    t0 = time.monotonic()

    def log(msg):
        print(f"[{int(time.monotonic() - t0):4d}s] {msg}", flush=True)

    if db.ensure_account(args.user, args.password):
        log(f"compte {args.user} créé")
    errors, tested, refused = [], 0, 0
    try:
        conn = net.connect_game(args.user, args.password, log=log if args.verbose else None)
        player_id, ask = net.select_or_create(conn, args.name)
        world = World()
        bot = Bot(conn, player_id, world, log=log)
        bot.on_packet(ask)
        bot.enter_game()
        bot.drain(1.0)
        maps, cells = explore(world, (bot.map.id, bot.cell), args.max_maps)
        todo: dict[int, dict[int, int]] = {}  # carte -> soleil -> essais
        for mid in sorted(maps):
            for sun in fm.suns_of(world.raw[mid][2]):
                if sun not in world.map(mid).triggers:
                    errors.append(f"carte {mid} case {sun} : aucun passage sur ce soleil")
                elif (mid, sun) not in cells:
                    errors.append(f"carte {mid} case {sun} : soleil inatteignable")
                else:
                    todo.setdefault(mid, {})[sun] = 0
        total = sum(len(s) for s in todo.values())
        log(f"départ carte {bot.map.id} : {len(maps)} cartes accessibles, {total} soleils à essayer")
        while any(todo.values()):
            mid = bot.map.id
            here = bot.map.reachable(bot.cell)
            ready = [t for t in world.exits(mid, bot.cell) if t.cell in todo.get(mid, {})]
            if not ready:
                # Prochain soleil le plus proche en nombre de cartes ; route() vise une carte, pas une de ses zones.
                hop = next_hop(world, (mid, bot.cell), todo)
                if hop is None:
                    break
                if not bot.take_trigger(hop):
                    bot.drain(2.0)
                    refused += 1
                    if refused > 20:
                        errors.append(f"passage {mid}:{hop.cell} refusé plusieurs fois")
                        break
                continue
            trig = min(ready, key=lambda t: (todo[mid][t.cell], here.get(t.cell, 999), t.cell))
            if bot.take_trigger(trig):
                del todo[mid][trig.cell]
                tested += 1
                if (bot.map.id, bot.cell) != (trig.map, trig.target_cell):
                    errors.append(f"carte {mid} case {trig.cell} : arrivée {bot.map.id}:{bot.cell}, "
                                  f"{trig.map}:{trig.target_cell} attendue")
                if tested % 25 == 0:
                    log(f"{tested}/{total} soleils essayés")
                continue
            todo[mid][trig.cell] += 1
            if todo[mid][trig.cell] >= TRIES:
                del todo[mid][trig.cell]
                errors.append(f"carte {mid} case {trig.cell} : pas de changement de carte")
            bot.drain(2.0)
            bot.refresh_map()
        errors += [f"carte {m} case {c} : soleil non essayé" for m, s in todo.items() for c in s]
        bot.c.close()
    except net.ProtocolError as e:
        errors.append(str(e))
    if errors:
        print(f"ÉCHEC : {len(errors)} problème(s), {tested} soleil(s) bons\n  " + "\n  ".join(errors))
        return 1
    print(f"OK : {tested} soleils essayés sur {len(maps)} cartes, tous font changer de carte")
    return 0 if tested else 1


def next_hop(world: World, start: tuple[int, int], todo: dict[int, dict[int, int]]):
    """1er passage à prendre vers la zone la plus proche qui contient un soleil à essayer (None : aucune)."""
    seen, queue = {start}, [(start, None)]
    for node, first in queue:
        for trig in world.exits(*node):
            if first is not None and trig.cell in todo.get(node[0], {}):
                return first
            nxt = (trig.map, trig.target_cell)
            if nxt not in seen:
                seen.add(nxt)
                queue.append((nxt, first or trig))
    return None


if __name__ == "__main__":
    sys.exit(main())
