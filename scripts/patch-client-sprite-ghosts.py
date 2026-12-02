#!/usr/bin/env python3
"""Remove the stray copies of a monster drawn far away from it (bug of the 1.29.1 sprite files).

Six files of clips/sprites were exported with instances forgotten on their main timeline, e.g. 1089.swf
(Marmiton du Bouillon-Cube): anim0L at (409, 303) px and a run animation at (440, 317) px. The client loads the
file in Sprite._mcGfx and attaches the real animation next to them, so every such monster drags frozen,
unclickable copies of itself. Other sprites have a legitimate main timeline (circles, mounts), always near
(0, 0): only the listed files, and only the instances further than MIN_DISTANCE, are touched.

Each stray PlaceObject2 tag gets a tag code unknown to Flash (skipped by the player), same length: reversible
with --restore. The copy kept by patch-client-framerate.py (clips.fps-orig/) is patched too, as the 60 FPS
sprites are rebuilt from it: run this script BEFORE it. Idempotent.
Usage:
    python3 -I scripts/patch-client-sprite-ghosts.py [--client client] [--check | --restore]
"""
import argparse
import importlib.util
import math
import struct
import sys
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "framerate", Path(__file__).resolve().parent / "patch-client-framerate.py")
fr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fr)

SPRITES = (1089, 1460, 1507, 1632, 9001, 9077)
MIN_DISTANCE = 150  # px
PLACE_OBJECT2 = 26
DISABLED = 1000     # unassigned tag code


def stray_tags(body, code):
    """Header offsets of the main timeline tags `code` that place an instance far from the origin."""
    res = []
    for c, hs, bs, ln in fr.iter_tags(body, fr.rate_offset(body) + 4, len(body)):
        if c == code:
            matrix = fr.parse_place2(body[bs:bs + ln])[3]
            if matrix and math.hypot(matrix[4], matrix[5]) > MIN_DISTANCE * 20:
                res.append(hs)
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--client", type=Path, default=Path("client"))
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="only report (exit 1 if a stray copy remains)")
    mode.add_argument("--restore", action="store_true", help="put the original instances back")
    args = ap.parse_args()

    old, new = (DISABLED, PLACE_OBJECT2) if args.restore else (PLACE_OBJECT2, DISABLED)
    files = instances = 0
    for root in (args.client, args.client / fr.BACKUP_DIR):
        for gfx in SPRITES:
            path = root / "clips/sprites" / f"{gfx}.swf"
            if not path.exists():
                if root == args.client:
                    sys.exit(f"ERROR: {path} not found")
                continue
            sig, version, body = fr.read_swf(path.read_bytes())
            found = stray_tags(body, old)
            if not found:
                continue
            files += 1
            instances += len(found)
            if args.check:
                print(f"{path}: {len(found)} stray instance(s)")
                continue
            body = bytearray(body)
            for hs in found:
                length = struct.unpack_from("<H", body, hs)[0] & 63
                struct.pack_into("<H", body, hs, new << 6 | length)
            path.write_bytes(fr.write_swf(sig, version, bytes(body)))
    if args.check:
        print("sprite ghosts: " + (f"{instances} stray instances in {files} files" if files else "OK"))
        sys.exit(1 if files else 0)
    print(f"sprite ghosts: {instances} instances {'restored' if args.restore else 'removed'} in {files} files"
          if files else "sprite ghosts: nothing to do")


if __name__ == "__main__":
    main()
