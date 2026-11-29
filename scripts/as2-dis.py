#!/usr/bin/env python3
"""Minimal AS2 disassembler for the Dofus 1.29.1 client SWFs (diagnosis of client-side bugs).

    python3 -I scripts/as2-dis.py client/loader.swf --find setTextWithBottomStart   # classes defining a name
    python3 -I scripts/as2-dis.py client/loader.swf dofus.DofusLoader                # methods of a class
    python3 -I scripts/as2-dis.py client/loader.swf dofus.DofusLoader updateNextXtra # disassemble a method

Classes live in DoInitAction tags (``__Packages.<class>`` + constant pool); a method is the
DefineFunction2 that follows ``Push ..., "<method>"``. A class may be defined in several SWFs
(loader.swf and modules/core.swf): the first one loaded (loader.swf) wins.
"""
import argparse
import re
import struct
import sys
import zlib

OPS = {0x0A: "Add", 0x0B: "Sub", 0x0C: "Mul", 0x0D: "Div", 0x0E: "Eq", 0x0F: "Less", 0x10: "And", 0x11: "Or",
       0x12: "Not", 0x13: "StrEq", 0x17: "Pop", 0x18: "ToInt", 0x1C: "GetVar", 0x1D: "SetVar", 0x21: "StrAdd",
       0x26: "Trace", 0x3A: "Delete", 0x3B: "Delete2", 0x3C: "DefLocal", 0x3D: "CallFunc", 0x3E: "Return",
       0x3F: "Mod", 0x40: "New", 0x41: "DefLocal2", 0x42: "InitArray", 0x43: "InitObject", 0x44: "TypeOf",
       0x46: "Enumerate", 0x47: "Add2", 0x48: "Less2", 0x49: "Equals2", 0x4A: "ToNumber", 0x4B: "ToString",
       0x4C: "PushDup", 0x4D: "Swap", 0x4E: "GetMember", 0x4F: "SetMember", 0x50: "Inc", 0x51: "Dec",
       0x52: "CallMethod", 0x53: "NewMethod", 0x54: "InstanceOf", 0x55: "Enum2", 0x60: "BitAnd", 0x61: "BitOr",
       0x62: "BitXor", 0x63: "Shl", 0x64: "Shr", 0x65: "UShr", 0x66: "StrictEq", 0x67: "Greater",
       0x68: "StrGreater", 0x69: "Extends", 0x87: "StoreReg", 0x88: "ConstPool", 0x8E: "DefFunc2",
       0x8F: "Try", 0x94: "With", 0x96: "Push", 0x99: "Jump", 0x9B: "DefFunc", 0x9D: "If"}


def load(path):
    raw = open(path, "rb").read()
    return zlib.decompress(raw[8:]) if raw[:3] == b"CWS" else raw


def class_code(d, cls):
    m = d.find(b"__Packages." + cls.encode() + b"\x00")
    if m < 0:
        sys.exit(f"class {cls} not found")
    cp = d.find(b"\x88", m)
    ln, n = struct.unpack("<HH", d[cp + 1:cp + 5])
    pool = [s.decode("latin1") for s in d[cp + 5:cp + 3 + ln].split(b"\x00")[:n]]
    return cp, pool


def push_args(a, pool):
    out, i = [], 0
    while i < len(a):
        t = a[i]; i += 1
        if t == 0:
            k = a.index(b"\0", i); out.append(repr(a[i:k].decode("latin1"))); i = k + 1
        elif t == 1:
            out.append(str(struct.unpack("<f", a[i:i + 4])[0])); i += 4
        elif t in (2, 3):
            out.append("null" if t == 2 else "undef")
        elif t == 4:
            out.append(f"r{a[i]}"); i += 1
        elif t == 5:
            out.append(str(bool(a[i]))); i += 1
        elif t == 6:
            hi, lo = struct.unpack("<II", a[i:i + 8]); out.append(str(struct.unpack("<d", struct.pack("<II", lo, hi))[0])); i += 8
        elif t == 7:
            out.append(str(struct.unpack("<i", a[i:i + 4])[0])); i += 4
        elif t == 8:
            out.append("C:" + pool[a[i]]); i += 1
        elif t == 9:
            out.append("C:" + pool[struct.unpack("<H", a[i:i + 2])[0]]); i += 2
        else:
            out.append(f"?{t}"); break
    return out


def actions(d, start, stop):
    i = start
    while i < stop:
        op = d[i]
        if op == 0:
            return
        if op < 0x80:
            yield i, op, b""; i += 1
        else:
            ln, = struct.unpack("<H", d[i + 1:i + 3]); yield i, op, d[i + 3:i + 3 + ln]; i += 3 + ln


def methods(d, cp, pool):
    """Yield (name, body_start, body_end) for each `Push ..., "name"; DefFunc2` of the class."""
    prev = None
    for off, op, a in actions(d, cp, len(d)):  # stops at the ActionEnd of the class tag
        if op == 0x8E and prev is not None:
            args = push_args(prev, pool)
            size, = struct.unpack("<H", a[-2:])
            body = off + 3 + len(a)
            if args and args[-1].startswith("C:"):
                yield args[-1][2:], body, body + size
        prev = a if op == 0x96 else None


def disassemble(d, pool, start, stop):
    for off, op, a in actions(d, start, stop):
        name = OPS.get(op, hex(op))
        if op == 0x96:
            print(f"{off:08x} Push {', '.join(push_args(a, pool))}")
        elif op in (0x99, 0x9D):
            print(f"{off:08x} {name} -> {off + 5 + struct.unpack('<h', a)[0]:08x}")
        elif op == 0x87:
            print(f"{off:08x} StoreReg r{a[0]}")
        elif op == 0x8E:
            print(f"{off:08x} DefFunc2 len={struct.unpack('<H', a[-2:])[0]}")
        else:
            print(f"{off:08x} {name}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("swf")
    ap.add_argument("cls", nargs="?")
    ap.add_argument("method", nargs="?")
    ap.add_argument("--find", help="list classes whose constant pool contains this name")
    args = ap.parse_args()
    d = load(args.swf)
    if args.find:
        for m in re.finditer(rb"__Packages\.([\w.]+)\x00", d):
            cp = d.find(b"\x88", m.end(), m.end() + 40)
            if cp < 0:
                continue
            ln, n = struct.unpack("<HH", d[cp + 1:cp + 5])
            if args.find.encode() + b"\x00" in d[cp + 5:cp + 3 + ln]:
                print(m.group(1).decode())
        return
    if not args.cls:
        ap.error("class or --find required")
    cp, pool = class_code(d, args.cls)
    found = False
    for name, start, stop in methods(d, cp, pool):
        if args.method is None:
            print(name)
        elif name == args.method:
            disassemble(d, pool, start, stop)
            found = True
            break
    if args.method and not found:
        sys.exit(f"method {args.method} not found in {args.cls}")


if __name__ == "__main__":
    main()
