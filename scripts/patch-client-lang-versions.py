#!/usr/bin/env python3
"""Patch client/data/lang/versions.swf so the client also loads the LAST language file.

Bug in the 1.29.1 client (loader.swf, dofus.DofusLoader#updateNextXtra):

    _aCurrentXtra = _aXtraList.shift().split(",");
    if (!(_aXtraList.length > 0 && _aCurrentXtra[2])) continue;   // last entry always skipped

The official CDN list (lang/versions_<lang>.txt) ends with an extra entry, so nothing real is lost.
With a local data server the client builds the list with ``for (k in VERSIONS[lang])`` from
versions.swf: AS2 enumerates in reverse insertion order, so the first file declared in versions.swf
("monsters") is the last one and is never loaded -> no ANKXTRASO_M/MR/MSR cache -> monster names
"undefined" in game.

Fix: right after the ``VERSIONS.<lang> = new Array()`` statements, declare a dummy entry
``VERSIONS.<lang>.zzLastSkipped = 0`` for every language. It is enumerated last and is the one
skipped by the client; every real file is loaded.

Idempotent (marker detection), keeps a backup ``versions.swf.orig``. Usage:
    python3 -I scripts/patch-client-lang-versions.py [--check] [--client client]
--check: exit 0 if already patched, 1 otherwise (no write).
"""
import argparse
import shutil
import struct
import sys
import zlib
from pathlib import Path

MARKER = "zzLastSkipped"


def parse_actions(code):
    """Return [(offset, opcode, payload)] for an AS2 action stream (stops at ActionEnd)."""
    actions, i = [], 0
    while i < len(code):
        op = code[i]
        if op == 0:
            actions.append((i, 0, b""))
            break
        if op < 0x80:
            actions.append((i, op, b""))
            i += 1
        else:
            ln, = struct.unpack("<H", code[i + 1:i + 3])
            actions.append((i, op, code[i + 3:i + 3 + ln]))
            i += 3 + ln
    return actions


def push_pool_indexes(payload):
    """Constant-pool indexes pushed by an ActionPush payload (types 8 and 9)."""
    out, j = [], 0
    sizes = {1: 4, 2: 0, 3: 0, 4: 1, 5: 1, 6: 8, 7: 4}
    while j < len(payload):
        t = payload[j]
        j += 1
        if t == 0:
            j = payload.index(b"\0", j) + 1
        elif t == 8:
            out.append(payload[j])
            j += 1
        elif t == 9:
            out.append(struct.unpack("<H", payload[j:j + 2])[0])
            j += 2
        elif t in sizes:
            j += sizes[t]
        else:
            raise ValueError(f"unknown push type {t}")
    return out


def push(*items):
    """Build an ActionPush from ("pool", index) / ("str", inline string) / ("int", value) items."""
    body = b""
    for kind, value in items:
        if kind == "pool":
            body += bytes([8, value]) if value < 256 else b"\x09" + struct.pack("<H", value)
        elif kind == "str":
            body += b"\x00" + value.encode("ascii") + b"\x00"
        elif kind == "int":
            body += b"\x07" + struct.pack("<i", value)
    return b"\x96" + struct.pack("<H", len(body)) + body


def patch(data):
    """Return patched uncompressed SWF body (after the 8-byte header) or raise."""
    nbits = data[0] >> 3
    p = (5 + 4 * nbits + 7) // 8 + 4
    while p < len(data):
        h, = struct.unpack("<H", data[p:p + 2])
        code, ln, hl = h >> 6, h & 63, 2
        if ln == 63:
            ln, = struct.unpack("<I", data[p + 2:p + 6])
            hl = 6
        if code == 12:  # DoAction
            break
        p += hl + ln
    else:
        raise ValueError("no DoAction tag")
    actions_code = data[p + hl:p + hl + ln]
    actions = parse_actions(actions_code)
    if actions[0][1] != 0x88:
        raise ValueError("DoAction does not start with a constant pool")
    pool_payload = actions[0][2]
    count, = struct.unpack("<H", pool_payload[:2])
    pool = [s.decode("latin1") for s in pool_payload[2:].split(b"\0")[:count]]
    versions_idx = pool.index("VERSIONS")

    # Statements until the first GetMember (0x4E) are "VERSIONS = new Array()" then
    # "VERSIONS.<lang> = new Array()" ; insertion point = start of the first file assignment.
    langs, pending, stmt_start, insert_at = [], [], None, None
    for off, op, payload in actions[1:]:
        if stmt_start is None:
            stmt_start = off
        if op == 0x4E:
            insert_at = stmt_start
            break
        if op == 0x96:
            pending += [pool[idx] for idx in push_pool_indexes(payload)
                        if idx != versions_idx and pool[idx] != "Array"]
        if op in (0x4F, 0x1D):  # SetMember / SetVariable ends a statement
            langs += pending
            pending, stmt_start = [], None
    if insert_at is None or not langs:
        raise ValueError("unexpected versions.swf layout")

    extra = b""
    for lang in langs:
        extra += push(("pool", versions_idx)) + b"\x1c"              # VERSIONS
        extra += push(("pool", pool.index(lang))) + b"\x4e"          # .<lang>
        extra += push(("str", MARKER), ("int", 0)) + b"\x4f"         # .zzLastSkipped = 0
    new_code = actions_code[:insert_at] + extra + actions_code[insert_at:]
    new_tag = struct.pack("<HI", (12 << 6) | 63, len(new_code)) + new_code
    return data[:p] + new_tag + data[p + hl + ln:], langs


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--client", default=str(Path(__file__).resolve().parent.parent / "client"))
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    path = Path(args.client) / "data" / "lang" / "versions.swf"
    raw = path.read_bytes()
    if raw[:3] not in (b"CWS", b"FWS"):
        sys.exit(f"{path}: not a SWF file")
    body = zlib.decompress(raw[8:]) if raw[:3] == b"CWS" else raw[8:]
    if MARKER.encode() in body:
        print(f"{path}: already patched")
        return 0
    if args.check:
        print(f"{path}: NOT patched")
        return 1

    new_body, langs = patch(body)
    header = b"CWS" + raw[3:4] + struct.pack("<I", len(new_body) + 8)
    backup = path.with_suffix(".swf.orig")
    if not backup.exists():
        shutil.copy2(path, backup)
    path.write_bytes(header + zlib.compress(new_body, 9))
    print(f"{path}: patched ({', '.join(langs)}), backup {backup.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
