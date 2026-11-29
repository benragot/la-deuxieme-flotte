#!/usr/bin/env python3
"""Slow down sprite moves during fights in the 1.29.1 client (default x0.75 = 25 % slower).

ank.battlefield.mc.Sprite#moveToCell (loader.swf and modules/core.swf) computes the move speed:

    speed = WALK_SPEEDS|RUN_SPEEDS|MOUNT_SPEEDS[direction] * _oData.speedModerator;   // px per ms

then basicMove advances by min(elapsed ms, 50) * speed each frame. At 20 FPS fight frames often take
more than 50 ms, so moves were clipped (slower) in fights; at 60 FPS they never are, and fight moves
look too fast. The patch inserts right after that line:

    if (_global.API.datacenter.Game.isFight) speed = speed * FACTOR;

(string literals only: the constant pool is untouched; branches and function sizes are fixed by
insert_code() of patch-client-chat-scroll.py). Re-running with another --factor rewrites the factor in
place; --restore sets it back to 1.0 (original speed, keeps the other client patches). A copy of each
file before the first insertion is kept as <file>.fightspeed.orig.
Usage:
    python3 -I scripts/patch-client-fight-move-speed.py [--factor 0.75] [--check] [--restore] [--client client]
"""
import argparse
import importlib.util
import shutil
import struct
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("chat_scroll", HERE / "patch-client-chat-scroll.py")
cs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cs)

TARGET_FILES = ("loader.swf", "modules/core.swf")
CLASS_KEY = b"__Packages.ank.battlefield.mc.Sprite\x00"


def lit(s):
    return b"\x00" + s.encode("ascii") + b"\x00"


def as2_double(v):
    b = struct.pack("<d", v)
    return b"\x06" + b[4:] + b[:4]


# if (_global.API.datacenter.Game.isFight) { ...speed * factor... }
CHECK = (b"\x96" + struct.pack("<H", len(lit("_global"))) + lit("_global") + b"\x1c"
         + b"".join(b"\x96" + struct.pack("<H", len(lit(n))) + lit(n) + b"\x4e"
                    for n in ("API", "datacenter", "Game", "isFight"))
         + b"\x12")  # Not


def block(reg, factor):
    body = (b"\x96" + struct.pack("<H", 11) + bytes([4, reg]) + as2_double(factor)  # Push rN, factor
            + b"\x0c" + b"\x87\x01\x00" + bytes([reg]) + b"\x17")                 # Mul; StoreReg rN; Pop
    return CHECK + b"\x9d\x02\x00" + struct.pack("<h", len(body)) + body


def find_class_tag(swf):
    """The class name is exported (ExportAssets); its code is the next DoInitAction tag."""
    m = swf.find(CLASS_KEY)
    if m < 0:
        raise ValueError("ank.battlefield.mc.Sprite not found")
    for p, code, hl, ln in cs.iter_tags(swf):
        if code == 59 and p > m:
            if b"moveToCell" not in swf[p + hl:p + hl + ln]:
                raise ValueError("ank.battlefield.mc.Sprite code not where expected")
            return p, hl, ln
    raise ValueError("ank.battlefield.mc.Sprite code not found")


def find_site(code):
    """-> (offset after 'speed = ... * speedModerator', speed register)."""
    acts = cs.parse_actions(code)
    count, = struct.unpack("<H", acts[0][2][:2])
    pool = [s.decode("latin1") for s in acts[0][2][2:].split(b"\0")[:count]]
    hits = []
    for i in range(len(acts) - 7):
        (o0, op0, p0), a1, a2, a3, a4, a5, a6, a7 = acts[i:i + 8]
        if op0 != 0x96:
            continue
        vals = cs.decode_push(p0, pool)
        if len(vals) != 3 or vals[0][0] != "reg" or vals[1:] != [("reg", 1), ("const", "_oData")]:
            continue
        reg = vals[0][1]
        if (a1[1] == 0x4E and a2[1] == 0x96 and cs.decode_push(a2[2], pool) == [("const", "speedModerator")]
                and a3[1] == 0x4E and a4[1] == 0x0C and a5[1] == 0x87 and a5[2] == bytes([reg])
                and a6[1] == 0x17):
            hits.append((a7[0], reg))
    if len(hits) != 1:
        raise ValueError(f"expected 1 speed computation in Sprite, found {len(hits)}")
    return hits[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--client", default=str(HERE.parent / "client"))
    ap.add_argument("--factor", type=float, default=0.75, help="fight move speed factor (0.75 = 25 %% slower)")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--restore", action="store_true", help="factor back to 1.0 (original speed)")
    args = ap.parse_args()
    factor = 1.0 if args.restore else args.factor
    if not 0.1 <= factor <= 3:
        ap.error("--factor must be between 0.1 and 3")

    wrong = 0
    for rel in TARGET_FILES:
        path = Path(args.client) / rel
        raw = path.read_bytes()
        swf = zlib.decompress(raw[8:]) if raw[:3] == b"CWS" else raw[8:]
        p, hl, ln = find_class_tag(swf)
        tag = swf[p + hl:p + hl + ln]
        code = tag[2:]
        at = code.find(CHECK)
        if at >= 0:  # already patched: rewrite the factor in place
            fpos = at + len(CHECK) + 5 + 5  # If (5 bytes), Push header (3) + reg (2)
            current = code[fpos:fpos + 9]
            wanted = as2_double(factor)
            if current == wanted:
                print(f"{path}: fight moves x{factor:g} (ok)")
                continue
            if args.check:
                print(f"{path}: fight moves factor differs")
                wrong += 1
                continue
            code = code[:fpos] + wanted + code[fpos + 9:]
        else:
            if args.check:
                print(f"{path}: NOT patched")
                wrong += 1
                continue
            if args.restore:
                print(f"{path}: not patched")
                continue
            site, reg = find_site(code)
            code = cs.insert_code(code, [(site, block(reg, factor))])
            backup = path.with_name(path.name + ".fightspeed.orig")
            if not backup.exists():
                shutil.copy2(path, backup)
        new_tag = tag[:2] + code
        swf = swf[:p] + struct.pack("<HI", (59 << 6) | 63, len(new_tag)) + new_tag + swf[p + hl + ln:]
        out = raw[:3] + raw[3:4] + struct.pack("<I", len(swf) + 8) + (zlib.compress(swf, 9) if raw[:3] == b"CWS" else swf)
        path.write_bytes(out)
        print(f"{path}: fight moves x{factor:g}")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
