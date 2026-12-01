#!/usr/bin/env python3
"""Place un personnage existant sur une carte/case (ex. sortir un personnage de test d'un donjon).

Serveur ARRÊTÉ obligatoire (Araknemu garde les personnages en mémoire et écraserait la base). La case doit être
praticable (même règle que le bot : CellMovement#walkable, mouvement > 1). Rejouable.

Usage :
  python3 -I scripts/move-character.py --name Bug-Testeur --map 11927 [--cell 330 | --near 330] [--save]
  (--save : point de retour aussi ; GAME_PORT=15555 si la base est servie par une instance de test)
  (--near : case praticable la plus proche de la case donnée, ex. celle d'un PNJ)
"""
import argparse
import os
import socket
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dofusbot import db  # noqa: E402
from dofusbot.world import GameMap  # noqa: E402


def server_running() -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        # GAME_PORT : port du serveur qui sert la base visée (défaut 5555 ; ex. 15555 pour une instance de test)
        return s.connect_ex(("127.0.0.1", int(os.environ.get("GAME_PORT", "5555")))) == 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--name", required=True)
    ap.add_argument("--map", type=int, required=True)
    cell = ap.add_mutually_exclusive_group(required=True)
    cell.add_argument("--cell", type=int)
    cell.add_argument("--near", type=int, help="case praticable libre la plus proche de celle-ci")
    ap.add_argument("--save", action="store_true", help="déplace aussi le point de retour (SAVED_MAP_ID/SAVED_CELL_ID)")
    args = ap.parse_args()

    rows = db.query(f"SELECT PLAYER_ID FROM PLAYER WHERE PLAYER_NAME = {db.sql_str(args.name)}")
    if len(rows) != 1:
        sys.exit(f"Personnage introuvable ou ambigu : {args.name}")
    m = GameMap.load(args.map)
    if args.cell is not None:
        target = args.cell
        if target not in m.walkable:
            sys.exit(f"Case {target} non praticable sur la carte {args.map}")
    else:
        candidates = sorted((c for c in m.walkable if c != args.near and c not in m.triggers),
                            key=lambda c: (m.distance(c, args.near), c))
        if not candidates:
            sys.exit(f"Aucune case praticable sur la carte {args.map}")
        target = candidates[0]
    if server_running():
        sys.exit("Le serveur de jeu tourne (port 5555) : make stop d'abord.")
    saved = f", SAVED_MAP_ID = {args.map}, SAVED_CELL_ID = {target}" if args.save else ""
    db.query(f"UPDATE PLAYER SET MAP_ID = {args.map}, CELL_ID = {target}{saved} WHERE PLAYER_ID = {int(rows[0][0])}")
    print(f"OK : {args.name} placé carte {args.map} case {target}" + (" (point de retour aussi)" if args.save else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
