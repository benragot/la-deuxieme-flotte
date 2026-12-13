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
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I drops the script folder
import swf  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BASE_WIDTH = 742
HEIGHT = 556


def read_rect(body):
    r = swf.BitReader(body, 0)
    nbits = r.u(5)
    return [r.s(nbits) for _ in range(4)]


def write_rect(vals):
    w, nbits = swf.BitWriter(), swf.sbits(*vals)
    w.u(nbits, 5)
    for v in vals:
        w.s(v, nbits)
    return w.bytes()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--client", default=str(ROOT / "client"))
    ap.add_argument("--left", type=int, default=246, help="extra width on the left, in pixels (0-600)")
    ap.add_argument("--check", action="store_true", help="print the current stage size and exit")
    args = ap.parse_args()
    if not 0 <= args.left <= 600:
        sys.exit("--left must be between 0 and 600")
    path = Path(args.client) / "loader.swf"
    sig, version, body = swf.read_swf(path.read_bytes())
    vals = read_rect(body)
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
    body = write_rect([0, target, 0, HEIGHT * 20]) + body[swf.rate_offset(body):]
    path.write_bytes(swf.write_swf(sig, version, body))
    print(f"{path}: stage {width:g}x{height:g} -> {target // 20}x{HEIGHT}")


if __name__ == "__main__":
    main()
