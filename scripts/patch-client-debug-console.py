#!/usr/bin/env python3
"""Let any account open the client debug console (/console), e.g. to show the FPS counter (/fps).

The 1.29.1 client only opens it for game masters (dofus.utils.consoleParsers.ChatConsoleParser#process):

    case "CONSOLE":
        if (api.datacenter.Player.isAuthorized) api.ui.loadUIComponent("Debug", "Debug", {bAlwaysOnTop: true});
        else ... UNKNOW_COMMAND

compiled as  Push "isAuthorized"; GetMember; Not; If -> error;  Push "bAlwaysOnTop"...
The patch sets that If's offset to 0 (both branches continue to the console), in loader.swf and
modules/core.swf. Local-only debugging aid: the console only runs client-side commands (/fps, /mapid...);
server admin commands stay refused by the server. Backup <file>.console.orig (read by --restore, which
only puts the original jump offset back, keeping the other client patches).
Usage:
    python3 -I scripts/patch-client-debug-console.py [--check] [--restore] [--client client]
"""
import argparse
import shutil
import struct
import sys
import zlib
from pathlib import Path

TARGET_FILES = ("loader.swf", "modules/core.swf")
CLASS = b"__Packages.dofus.utils.consoleParsers.ChatConsoleParser\x00"


def find_gate(body):
    """Offset of the If's s16 jump offset in the decompressed body (and its current value)."""
    m = body.find(CLASS)
    if m < 0:
        raise ValueError("ChatConsoleParser not found")
    cp = body.find(b"\x88", m)
    ln, n = struct.unpack("<HH", body[cp + 1:cp + 5])
    pool = body[cp + 5:cp + 3 + ln].split(b"\x00")[:n]
    ia, top = pool.index(b"isAuthorized"), pool.index(b"bAlwaysOnTop")

    def cref(i):
        return bytes([8, i]) if i < 256 else b"\x09" + struct.pack("<H", i)

    # ... Push "isAuthorized" | GetMember | Not | If xx xx | Push "bAlwaysOnTop", ...
    hits = []
    p = cp
    while True:
        p = body.find(cref(ia) + b"\x4e\x12\x9d\x02\x00", p + 1)
        if p < 0:
            break
        q = p + len(cref(ia)) + 5
        if body[q + 2] == 0x96 and body[q + 5:q + 5 + len(cref(top))] == cref(top):
            hits.append(q)
    if len(hits) != 1:
        raise ValueError(f"expected 1 /console gate, found {len(hits)}")
    return hits[0], struct.unpack("<h", body[hits[0]:hits[0] + 2])[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--client", default=str(Path(__file__).resolve().parent.parent / "client"))
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--restore", action="store_true")
    args = ap.parse_args()

    missing = 0
    for rel in TARGET_FILES:
        path = Path(args.client) / rel
        backup = path.with_name(path.name + ".console.orig")
        raw = path.read_bytes()
        body = zlib.decompress(raw[8:]) if raw[:3] == b"CWS" else raw[8:]
        pos, offset = find_gate(body)
        if args.restore:
            # only the jump offset is put back (other patches, e.g. the frame rate, are kept)
            if offset != 0 or not backup.exists():
                print(f"{path}: not patched")
                continue
            braw = backup.read_bytes()
            _, original = find_gate(zlib.decompress(braw[8:]) if braw[:3] == b"CWS" else braw[8:])
            body = body[:pos] + struct.pack("<h", original) + body[pos + 2:]
            path.write_bytes(raw[:8] + (zlib.compress(body, 9) if raw[:3] == b"CWS" else body))
            print(f"{path}: /console back to game masters only")
            continue
        if offset == 0:
            print(f"{path}: already patched")
            continue
        if args.check:
            print(f"{path}: NOT patched")
            missing += 1
            continue
        body = body[:pos] + b"\x00\x00" + body[pos + 2:]
        new = raw[:8] + (zlib.compress(body, 9) if raw[:3] == b"CWS" else body)
        if not backup.exists():
            shutil.copy2(path, backup)
        path.write_bytes(new)
        print(f"{path}: /console opened to every account, backup {backup.name}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
