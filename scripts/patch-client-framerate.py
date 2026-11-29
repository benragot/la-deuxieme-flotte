#!/usr/bin/env python3
"""Change the frame rate of the 1.29.1 client (20 FPS by default) — step 1: SWF header only.

The client runs at the frame rate declared in the header of the root SWF (loader.swf); in AS2
every movie loaded afterwards (modules, clips/sprites, gfx) plays at that rate, whatever its own
header says. modules/core.swf and modules/soma.swf are patched too, for consistency.

What changes with the header alone:
  * character moves keep their speed (ank.battlefield.mc.Sprite#basicMove uses getTimer()),
    timers/chronos keep theirs (setInterval) — they only get smoother;
  * timeline animations (sprites, spells, hits, effects) and per-frame onEnterFrame code
    (damage numbers, visual effects...) play fps/20 times FASTER. Re-timing them is step 2/3
    (not done yet): this mode is a performance test of Flash Player at the new rate.

The frame rate is a u16 8.8 fixed-point value right after the RECT of the SWF header; only those
two bytes change (CWS files are recompressed). Idempotent, no backup needed: --restore puts 20 back.
Usage:
    python3 -I scripts/patch-client-framerate.py [--fps 60] [--check] [--restore] [--client client]
"""
import argparse
import struct
import sys
import zlib
from pathlib import Path

ORIGINAL_FPS = 20.0
TARGET_FILES = ("loader.swf", "modules/core.swf", "modules/soma.swf")


def read_swf(raw):
    """Return (signature, version, uncompressed body after the 8-byte header)."""
    sig = raw[:3]
    if sig == b"CWS":
        return sig, raw[3], zlib.decompress(raw[8:])
    if sig == b"FWS":
        return sig, raw[3], raw[8:]
    raise ValueError(f"unsupported SWF signature {sig!r}")


def rate_offset(body):
    nbits = body[0] >> 3
    return (5 + 4 * nbits + 7) // 8  # RECT size in bytes; the frame rate follows


def get_fps(raw):
    _, _, body = read_swf(raw)
    off = rate_offset(body)
    return struct.unpack("<H", body[off:off + 2])[0] / 256


def set_fps(raw, fps):
    sig, version, body = read_swf(raw)
    off = rate_offset(body)
    body = body[:off] + struct.pack("<H", round(fps * 256)) + body[off + 2:]
    size = struct.pack("<I", len(body) + 8)
    if sig == b"CWS":
        return b"CWS" + bytes([version]) + size + zlib.compress(body, 9)
    return b"FWS" + bytes([version]) + size + body


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--client", default=str(Path(__file__).resolve().parent.parent / "client"))
    ap.add_argument("--fps", type=float, default=60.0, help="target frame rate (default 60; 40 = x2)")
    ap.add_argument("--check", action="store_true", help="exit 1 if a file is not at --fps")
    ap.add_argument("--restore", action="store_true", help="put the original 20 FPS back")
    args = ap.parse_args()
    target = ORIGINAL_FPS if args.restore else args.fps
    if not 1 <= target <= 120:
        ap.error("--fps must be between 1 and 120 (Flash Player limit)")

    wrong = 0
    for rel in TARGET_FILES:
        path = Path(args.client) / rel
        raw = path.read_bytes()
        current = get_fps(raw)
        if current == target:
            print(f"{path}: {current:g} FPS (ok)")
            continue
        if args.check:
            print(f"{path}: {current:g} FPS, expected {target:g}")
            wrong += 1
            continue
        new = set_fps(raw, target)
        if get_fps(new) != target:
            sys.exit(f"{path}: verification failed after patch")
        path.write_bytes(new)
        print(f"{path}: {current:g} -> {target:g} FPS")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
