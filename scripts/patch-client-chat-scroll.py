#!/usr/bin/env python3
"""Patch the 1.29.1 client chat so it stays at the bottom when new lines arrive.

Bug (ank.gapi.controls.ChatArea, defined in loader.swf and modules/core.swf):

    setTextFieldProperties():
        _nPreviousMaxscroll = _tText.maxscroll;
        setTextWithBottomStart();          // _tText.text = "" ... htmlText += whole history -> scroll = 1
        ...
        onChanged() -> addScrollBar():
            if (Math.abs(_nPreviousMaxscroll - _tText.scroll) < STOP_SCROLL_LENGTH || ...)
                _tText.scroll = _tText.maxscroll;   // auto-scroll only if the reader was near the bottom

With Flash Player 32 the rewrite resets ``scroll`` to 1 before the comparison, so as soon as the
history is longer than STOP_SCROLL_LENGTH lines the chat jumps to the top on every message.

Fix (two inserted statements in setTextFieldProperties):
    this._nChatPrevScroll = this._tText.scroll;     // before _nPreviousMaxscroll = ...
    this._tText.scroll = this._nChatPrevScroll;     // just before onChanged()
so addScrollBar compares with the real previous position: near the bottom -> follows new lines,
scrolled up -> stays where the reader was.

Idempotent (marker), keeps ``<file>.orig`` backups. Usage:
    python3 -I scripts/patch-client-chat-scroll.py [--check] [--client client]
"""
import argparse
import shutil
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I drops the script folder
import swf  # noqa: E402

MARKER = b"_nChatPrevScroll"
TARGET_FILES = ("loader.swf", "modules/core.swf")
CLASS_POOL_KEY = b"setTextWithBottomStart"
FUNCTION = "setTextFieldProperties"


def patch_actions(code):
    actions = swf.parse_actions(code)
    if actions[0][1] != 0x88:
        raise ValueError("no constant pool")
    pool = swf.constant_pool(actions[0][2])

    # body of ChatArea.prototype.setTextFieldProperties
    body = None
    for k, (off, op, payload) in enumerate(actions[:-1]):
        nxt = actions[k + 1]
        if op == 0x96 and nxt[1] == 0x8E and swf.decode_push(payload, pool)[-1:] == [("const", FUNCTION)]:
            start = nxt[0] + 3 + len(nxt[2])
            body = (start, start + struct.unpack("<H", nxt[2][-2:])[0])
            break
    if body is None:
        raise ValueError(f"{FUNCTION} not found")

    save_at = restore_at = None
    for off, op, payload in actions:
        if not body[0] <= off < body[1] or op != 0x96:
            continue
        vals = swf.decode_push(payload, pool)
        if vals == [("reg", 1), ("const", "_nPreviousMaxscroll"), ("reg", 1), ("const", "_tText")]:
            save_at = off
        elif vals == [("int", 0), ("reg", 1), ("const", "onChanged")]:
            restore_at = off
    if save_at is None or restore_at is None:
        raise ValueError("unexpected ChatArea code")

    marker = MARKER.decode()
    save = (swf.push(("reg", 1), ("str", marker), ("reg", 1), ("const", "_tText"), pool=pool) + b"\x4e"
            + swf.push(("const", "scroll"), pool=pool) + b"\x4e\x4f")
    restore = (swf.push(("reg", 1), ("const", "_tText"), pool=pool) + b"\x4e"
               + swf.push(("const", "scroll"), ("reg", 1), ("str", marker), pool=pool) + b"\x4e\x4f")
    return swf.insert_code(code, [(save_at, save), (restore_at, restore)])


def patch_swf(raw):
    _, version, body = swf.read_swf(raw)
    for code, hs, bs, ln in swf.iter_tags(body):
        if code != 59:  # DoInitAction: u16 sprite id + actions
            continue
        tag = body[bs:bs + ln]
        if CLASS_POOL_KEY not in tag:
            continue
        new_tag = swf.tag(59, tag[:2] + patch_actions(tag[2:]), force_long=True)
        return swf.write_swf(b"CWS", version, body[:hs] + new_tag + body[bs + ln:])
    raise ValueError("ChatArea class not found")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--client", default=str(Path(__file__).resolve().parent.parent / "client"))
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    missing = 0
    for rel in TARGET_FILES:
        path = Path(args.client) / rel
        raw = path.read_bytes()
        body = swf.read_swf(raw)[2]
        if MARKER in body:
            print(f"{path}: already patched")
            continue
        if args.check:
            print(f"{path}: NOT patched")
            missing += 1
            continue
        new = patch_swf(raw)
        backup = path.with_name(path.name + ".orig")
        if not backup.exists():
            shutil.copy2(path, backup)
        path.write_bytes(new)
        print(f"{path}: patched, backup {backup.name}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
