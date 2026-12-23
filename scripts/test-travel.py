#!/usr/bin/env python3
"""Testeur du voyage automatique (paquet BaG, player.travel), headless : joue le rôle du mod client MOD_TRAVEL.

« Bug-Testeur » (compte `bot`) demande chaque destination `x,y,super-zone` donnée en argument, marche le chemin reçu, puis redemande à
chaque nouvelle carte jusqu'à « BaGK ». Vérifie que chaque marche est acceptée en entier, change de carte, et que l'arrivée est à
la bonne position. Une destination précédée de « ! » doit être refusée (BaGE).

  FLAVOR=dofus DB_NAME=araknemu_dofus_test REALM_PORT=14444 GAME_PORT=15555 python3 -I scripts/test-travel.py \\
      --at 7411,230 -- -1,13,0 '!99,99,0'
  (--at CARTE,CASE : position de départ, écrite en base ; « -- » avant des positions négatives)
"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dofusbot import db, testkit  # noqa: E402
from dofusbot.world import decode_path  # noqa: E402

MAX_MAPS = 300


def main() -> int:
    ap = testkit.parser(__doc__)
    ap.add_argument("--at", help="CARTE,CASE de départ")
    ap.add_argument("targets", nargs="+")
    args = ap.parse_args()
    log = testkit.logger()
    problems, check = testkit.checker(log)
    db.require_test()
    if args.at:
        map_id, cell = map(int, args.at.split(","))
        pid = testkit.prepare_character(args, log)
        db.query(f"UPDATE PLAYER SET MAP_ID = {map_id}, CELL_ID = {cell} WHERE PLAYER_ID = {pid}")
    bot = testkit.connect(args, log)

    for target in args.targets:
        refused, target = target.startswith("!"), target.lstrip("!")
        crossed, slowest = 0, 0.0
        while crossed < MAX_MAPS:
            t0 = time.monotonic()
            bot.c.send(f"BaG{target}")
            answer = bot.wait("BaG", timeout=20)[3:]
            slowest = max(slowest, time.monotonic() - t0)
            if answer in ("K", "E"):
                break
            start = bot.map.id
            bot.c.send("GA001" + answer)
            while not (p := bot.wait("GA", timeout=5)).startswith("GA;0") and p.split(";")[1:3] != ["1", str(bot.player_id)]:
                pass
            if p.startswith("GA;0") or decode_path(p.split(";")[3])[-1][1] != decode_path(answer)[-1][1]:
                answer = f"marche refusée ou coupée carte {start} case {bot.cell} : {answer} -> {p}"
                break
            time.sleep(0.25)  # marche instantanée sinon : déconnexion par la limite de paquets du serveur
            bot.c.send("GKK" + p[2:].split(";")[0])
            bot.wait("GDM|", timeout=5)
            bot.refresh_map()
            crossed += 1
        x, y, _ = db.query(f"SELECT MAP_X, MAP_Y, id FROM maps WHERE id = {bot.map.id}")[0]
        there = f"{x},{y}" == target.rsplit(",", 1)[0]
        check((answer == "E") if refused else (answer == "K" and there),
              f"{'!' if refused else ''}{target} : {answer}, {crossed} cartes, carte {bot.map.id} [{x},{y}], réponse max {slowest * 1000:.0f} ms")
    bot.c.close()
    return testkit.finish(problems, f"{len(args.targets)} voyages")


if __name__ == "__main__":
    sys.exit(main())
