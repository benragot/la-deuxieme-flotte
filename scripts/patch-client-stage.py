#!/usr/bin/env python3
"""Widen the Flash stage of client/loader.swf (MOD_WIDESCREEN): 742x556 (4/3) -> (742 + left) x 556.

The projector sizes its window and its full-screen "showAll" scaling from the header RECT of the
main SWF (loader.swf). The extra width is used on the LEFT by mods/client/as2/50-widescreen.as,
which shifts the whole game right (``_root._x = WIDESCREEN_LEFT``) and lays the chat out in the
free column. Only the header RECT changes (its bit width may grow); tags and frame rate are kept.

Called by scripts/patch-client.sh on a loader.swf freshly restored from the originals (idempotent:
the target width is absolute, a second run changes nothing).

    python3 -I scripts/patch-client-stage.py [--client client] [--left 246] [--check]
"""
import argparse
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE_WIDTH = 742
HEIGHT = 556


def read_rect(body):
    nbits = body[0] >> 3
    bits = "".join(f"{b:08b}" for b in body[:(5 + 4 * nbits + 7) // 8 + 1])
    vals = []
    for i in range(4):
        raw = int(bits[5 + i * nbits:5 + (i + 1) * nbits], 2)
        if raw >> (nbits - 1):
            raw -= 1 << nbits
        vals.append(raw)
    return vals, (5 + 4 * nbits + 7) // 8


def write_rect(vals):
    nbits = max(max(abs(v) for v in vals).bit_length() + 1, 1)
    bits = f"{nbits:05b}" + "".join(format(v & ((1 << nbits) - 1), f"0{nbits}b") for v in vals)
    bits += "0" * (-len(bits) % 8)
    return bytes(int(bits[i:i + 8], 2) for i in range(0, len(bits), 8))


def load(path):
    raw = path.read_bytes()
    if raw[:3] == b"CWS":
        return raw[:4], zlib.decompress(raw[8:])
    if raw[:3] == b"FWS":
        return raw[:4], raw[8:]
    sys.exit(f"{path}: not a SWF file")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--client", default=str(ROOT / "client"))
    ap.add_argument("--left", type=int, default=246, help="extra width on the left, in pixels (0-600)")
    ap.add_argument("--check", action="store_true", help="print the current stage size and exit")
    args = ap.parse_args()
    if not 0 <= args.left <= 600:
        sys.exit("--left must be between 0 and 600")
    path = Path(args.client) / "loader.swf"
    head, body = load(path)
    vals, size = read_rect(body)
    width, height = (vals[1] - vals[0]) / 20, (vals[3] - vals[2]) / 20
    if args.check:
        print(f"{path}: stage {width:g}x{height:g}")
        return
    if (vals[0], vals[2], vals[3]) != (0, 0, HEIGHT * 20) or vals[1] < BASE_WIDTH * 20:
        sys.exit(f"{path}: unexpected stage RECT {vals} (742x556 expected)")
    target = (BASE_WIDTH + args.left) * 20
    if vals[1] == target:
        print(f"{path}: stage already {target // 20}x{HEIGHT}")
        return
    body = write_rect([0, target, 0, HEIGHT * 20]) + body[size:]
    out = head + struct.pack("<I", 8 + len(body)) + (zlib.compress(body, 9) if head[:1] == b"C" else body)
    path.write_bytes(out)
    print(f"{path}: stage {width:g}x{height:g} -> {target // 20}x{HEIGHT}")


if __name__ == "__main__":
    main()
