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
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I drops the script folder
import swf  # noqa: E402

MARKER = "zzLastSkipped"


def patch(data):
    """Return patched uncompressed SWF body (after the 8-byte header) or raise."""
    hs, bs, ln = next((t[1:] for t in swf.iter_tags(data) if t[0] == 12), (0, 0, 0))  # DoAction
    actions_code = data[bs:bs + ln]
    actions = swf.parse_actions(actions_code)
    if not actions or actions[0][1] != 0x88:
        raise ValueError("no DoAction starting with a constant pool")
    pool = swf.constant_pool(actions[0][2])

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
            pending += [name for kind, name in swf.decode_push(payload, pool)
                        if kind == "const" and name not in ("VERSIONS", "Array")]
        if op in (0x4F, 0x1D):  # SetMember / SetVariable ends a statement
            langs += pending
            pending, stmt_start = [], None
    if insert_at is None or not langs:
        raise ValueError("unexpected versions.swf layout")

    extra = b""
    for lang in langs:
        extra += swf.push(("const", "VERSIONS"), pool=pool) + b"\x1c"              # VERSIONS
        extra += swf.push(("const", lang), pool=pool) + b"\x4e"          # .<lang>
        extra += swf.push(("str", MARKER), ("int", 0)) + b"\x4f"         # .zzLastSkipped = 0
    new_code = actions_code[:insert_at] + extra + actions_code[insert_at:]
    return data[:hs] + swf.tag(12, new_code, force_long=True) + data[bs + ln:], langs


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--client", default=str(Path(__file__).resolve().parent.parent / "client"))
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    path = Path(args.client) / "data" / "lang" / "versions.swf"
    _, version, body = swf.read_swf(path.read_bytes())
    if MARKER.encode() in body:
        print(f"{path}: already patched")
        return 0
    if args.check:
        print(f"{path}: NOT patched")
        return 1

    new_body, langs = patch(body)
    backup = path.with_suffix(".swf.orig")
    if not backup.exists():
        shutil.copy2(path, backup)
    path.write_bytes(swf.write_swf(b"CWS", version, new_body))
    print(f"{path}: patched ({', '.join(langs)}), backup {backup.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
