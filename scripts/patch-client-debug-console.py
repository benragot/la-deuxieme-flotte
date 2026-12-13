#!/usr/bin/env python3
"""Let any account open the client debug console (/console), e.g. to show the FPS counter (/fps).

The 1.29.1 client only opens it for game masters (dofus.utils.consoleParsers.ChatConsoleParser#process):

    case "CONSOLE":
        if (api.datacenter.Player.isAuthorized) api.ui.loadUIComponent("Debug", "Debug", {bAlwaysOnTop: true});
        else ... UNKNOW_COMMAND

compiled as  Push "isAuthorized"; GetMember; Not; If -> error;  Push "bAlwaysOnTop"...
The patch sets that If's offset to 0 (both branches continue to the console), in loader.swf and
modules/core.swf. Local-only debugging aid: the console only runs client-side commands (/fps, /mapid...);
server admin commands stay refused by the server. To undo: MOD_DEBUG_CONSOLE=0 and make patch-client.
Usage:
    python3 -I scripts/patch-client-debug-console.py [--check] [--client client]
"""
import argparse
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I drops the script folder
import swf  # noqa: E402

TARGET_FILES = ("loader.swf", "modules/core.swf")
CLASS = "dofus.utils.consoleParsers.ChatConsoleParser"


def find_gate(body):
    """Offset of the If's s16 jump offset in the decompressed body (and its current value)."""
    cp, pool = swf.class_pool(body, CLASS)
    authorized, on_top = (swf.const_ref(pool.index(s)) for s in ("isAuthorized", "bAlwaysOnTop"))

    # ... Push "isAuthorized" | GetMember | Not | If xx xx | Push "bAlwaysOnTop", ...
    hits = []
    p = cp
    while True:
        p = body.find(authorized + b"\x4e\x12\x9d\x02\x00", p + 1)
        if p < 0:
            break
        q = p + len(authorized) + 5
        if body[q + 2] == 0x96 and body[q + 5:q + 5 + len(on_top)] == on_top:
            hits.append(q)
    if len(hits) != 1:
        raise ValueError(f"expected 1 /console gate, found {len(hits)}")
    return hits[0], struct.unpack("<h", body[hits[0]:hits[0] + 2])[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--client", default=str(Path(__file__).resolve().parent.parent / "client"))
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    missing = 0
    for rel in TARGET_FILES:
        path = Path(args.client) / rel
        sig, version, body = swf.read_swf(path.read_bytes())
        pos, offset = find_gate(body)
        if offset == 0:
            print(f"{path}: already patched")
            continue
        if args.check:
            print(f"{path}: NOT patched")
            missing += 1
            continue
        body = body[:pos] + b"\x00\x00" + body[pos + 2:]
        path.write_bytes(swf.write_swf(sig, version, body))
        print(f"{path}: /console opened to every account")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
