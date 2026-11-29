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
import zlib
from pathlib import Path

MARKER = b"_nChatPrevScroll"
TARGET_FILES = ("loader.swf", "modules/core.swf")
CLASS_POOL_KEY = b"setTextWithBottomStart"
FUNCTION = "setTextFieldProperties"


def iter_tags(swf):
    nbits = swf[0] >> 3
    p = (5 + 4 * nbits + 7) // 8 + 4
    while p < len(swf):
        h, = struct.unpack("<H", swf[p:p + 2])
        code, ln, hl = h >> 6, h & 63, 2
        if ln == 63:
            ln, = struct.unpack("<I", swf[p + 2:p + 6])
            hl = 6
        yield p, code, hl, ln
        p += hl + ln


def parse_actions(code, start=0):
    """Linear parse (function bodies are inline): list of [offset, opcode, payload]."""
    out, i = [], start
    while i < len(code):
        op = code[i]
        if op < 0x80:
            out.append([i, op, b""])
            i += 1
            if op == 0 and i >= len(code):
                break
        else:
            ln, = struct.unpack("<H", code[i + 1:i + 3])
            out.append([i, op, code[i + 3:i + 3 + ln]])
            i += 3 + ln
    return out


def decode_push(payload, pool):
    vals, j = [], 0
    while j < len(payload):
        t = payload[j]
        j += 1
        if t == 0:
            k = payload.index(b"\0", j)
            vals.append(("str", payload[j:k].decode("latin1")))
            j = k + 1
        elif t == 1:
            j += 4; vals.append(("float", None))
        elif t in (2, 3):
            vals.append(("null", None))
        elif t == 4:
            vals.append(("reg", payload[j])); j += 1
        elif t == 5:
            vals.append(("bool", payload[j])); j += 1
        elif t == 6:
            j += 8; vals.append(("double", None))
        elif t == 7:
            vals.append(("int", struct.unpack("<i", payload[j:j + 4])[0])); j += 4
        elif t == 8:
            vals.append(("const", pool[payload[j]])); j += 1
        elif t == 9:
            vals.append(("const", pool[struct.unpack("<H", payload[j:j + 2])[0]])); j += 2
        else:
            raise ValueError(f"push type {t}")
    return vals


def push(*items, pool_index):
    body = b""
    for kind, value in items:
        if kind == "reg":
            body += bytes([4, value])
        elif kind == "const":
            idx = pool_index[value]
            body += bytes([8, idx]) if idx < 256 else b"\x09" + struct.pack("<H", idx)
        elif kind == "str":
            body += b"\x00" + value.encode("ascii") + b"\x00"
    return b"\x96" + struct.pack("<H", len(body)) + body


def insert_code(code, insertions):
    """Insert byte blocks at action offsets, fixing branch offsets and container sizes.

    A branch targeting exactly an insertion point lands AFTER the inserted block.
    """
    actions = parse_actions(code)
    starts = {a[0] for a in actions}
    for pos, _ in insertions:
        if pos not in starts:
            raise ValueError(f"insertion at {pos:#x} is not an action boundary")

    def shift(addr, strict):
        return addr + sum(len(blk) for pos, blk in insertions if (addr > pos if strict else addr >= pos))

    patched = {}
    for off, op, payload in actions:
        if op in (0x99, 0x9D):  # Jump / If
            nxt = off + 5
            rel, = struct.unpack("<h", payload)
            new_rel = shift(nxt + rel, strict=False) - shift(nxt, strict=True)
            if not -32768 <= new_rel <= 32767:
                raise ValueError("branch out of range")
            patched[off] = bytes([op]) + struct.pack("<Hh", 2, new_rel)
        elif op in (0x8E, 0x9B, 0x94):  # DefineFunction2 / DefineFunction / With: trailing u16 size
            body_start = off + 3 + len(payload)
            size, = struct.unpack("<H", payload[-2:])
            # an insertion inside [body_start, body_end) grows the body
            new_size = size + sum(len(blk) for pos, blk in insertions if body_start <= pos < body_start + size)
            patched[off] = bytes([op]) + struct.pack("<H", len(payload)) + payload[:-2] + struct.pack("<H", new_size)
        elif op == 0x8F:
            raise ValueError("ActionTry not supported")

    out, ins = bytearray(), dict(insertions)
    for off, op, payload in actions:
        if off in ins:
            out += ins[off]
        out += patched.get(off) or (bytes([op]) if op < 0x80 else code[off:off + 3 + len(payload)])
    return bytes(out)


def patch_actions(code):
    actions = parse_actions(code)
    if actions[0][1] != 0x88:
        raise ValueError("no constant pool")
    count, = struct.unpack("<H", actions[0][2][:2])
    pool = [s.decode("latin1") for s in actions[0][2][2:].split(b"\0")[:count]]
    pool_index = {s: i for i, s in enumerate(pool)}

    # body of ChatArea.prototype.setTextFieldProperties
    body = None
    for k, (off, op, payload) in enumerate(actions[:-1]):
        nxt = actions[k + 1]
        if op == 0x96 and nxt[1] == 0x8E and decode_push(payload, pool)[-1:] == [("const", FUNCTION)]:
            start = nxt[0] + 3 + len(nxt[2])
            body = (start, start + struct.unpack("<H", nxt[2][-2:])[0])
            break
    if body is None:
        raise ValueError(f"{FUNCTION} not found")

    save_at = restore_at = None
    for off, op, payload in actions:
        if not body[0] <= off < body[1] or op != 0x96:
            continue
        vals = decode_push(payload, pool)
        if vals == [("reg", 1), ("const", "_nPreviousMaxscroll"), ("reg", 1), ("const", "_tText")]:
            save_at = off
        elif vals == [("int", 0), ("reg", 1), ("const", "onChanged")]:
            restore_at = off
    if save_at is None or restore_at is None:
        raise ValueError("unexpected ChatArea code")

    marker = MARKER.decode()
    save = (push(("reg", 1), ("str", marker), ("reg", 1), ("const", "_tText"), pool_index=pool_index) + b"\x4e"
            + push(("const", "scroll"), pool_index=pool_index) + b"\x4e\x4f")
    restore = (push(("reg", 1), ("const", "_tText"), pool_index=pool_index) + b"\x4e"
               + push(("const", "scroll"), ("reg", 1), ("str", marker), pool_index=pool_index) + b"\x4e\x4f")
    return insert_code(code, [(save_at, save), (restore_at, restore)])


def patch_swf(raw):
    swf = zlib.decompress(raw[8:]) if raw[:3] == b"CWS" else raw[8:]
    for p, code, hl, ln in iter_tags(swf):
        if code != 59:  # DoInitAction: u16 sprite id + actions
            continue
        tag = swf[p + hl:p + hl + ln]
        if CLASS_POOL_KEY not in tag:
            continue
        new_actions = patch_actions(tag[2:])
        new_tag = tag[:2] + new_actions
        swf = swf[:p] + struct.pack("<HI", (59 << 6) | 63, len(new_tag)) + new_tag + swf[p + hl + ln:]
        return b"CWS" + raw[3:4] + struct.pack("<I", len(swf) + 8) + zlib.compress(swf, 9)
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
        body = zlib.decompress(raw[8:]) if raw[:3] == b"CWS" else raw[8:]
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
