"""SWF containers, tags and AS2 bytecode: shared by as2-dis.py and patch-client-*.py."""
import struct
import zlib


def read_swf(raw):
    """Return (signature, version, uncompressed body after the 8-byte header)."""
    sig = raw[:3]
    if sig == b"CWS":
        return sig, raw[3], zlib.decompress(raw[8:])
    if sig == b"FWS":
        return sig, raw[3], raw[8:]
    raise ValueError(f"unsupported SWF signature {sig!r}")


def write_swf(sig, version, body):
    head = sig + bytes([version]) + struct.pack("<I", len(body) + 8)
    return head + (zlib.compress(body, 9) if sig == b"CWS" else body)


def rate_offset(body):
    """RECT size in bytes; frame rate (u16 8.8), frame count, then the tags follow."""
    return (5 + 4 * (body[0] >> 3) + 7) // 8


def iter_tags(d, p=None, end=None):
    """Yield (code, header_start, body_start, body_length), by default for the whole SWF body."""
    p = rate_offset(d) + 4 if p is None else p
    end = len(d) if end is None else end
    while p < end:
        h, = struct.unpack("<H", d[p:p + 2])
        code, ln, b = h >> 6, h & 63, p + 2
        if ln == 63:
            ln, = struct.unpack("<I", d[b:b + 4])
            b += 4
        yield code, p, b, ln
        p = b + ln


def tag(code, body, force_long=False):
    if len(body) < 63 and not force_long:
        return struct.pack("<H", (code << 6) | len(body)) + body
    return struct.pack("<HI", (code << 6) | 63, len(body)) + body


# ------------------------------------------------------------------------------------ bit fields


class BitReader:
    def __init__(self, data, pos):
        self.data, self.bit = data, pos * 8

    def u(self, n):
        v = 0
        for _ in range(n):
            v = (v << 1) | ((self.data[self.bit >> 3] >> (7 - (self.bit & 7))) & 1)
            self.bit += 1
        return v

    def s(self, n):
        v = self.u(n)
        return v - (1 << n) if n and v >> (n - 1) else v

    def end(self):
        return (self.bit + 7) // 8


class BitWriter:
    def __init__(self):
        self.bits = []

    def u(self, v, n):
        self.bits += [(v >> (n - 1 - i)) & 1 for i in range(n)]

    def s(self, v, n):
        self.u(v & ((1 << n) - 1), n)

    def bytes(self):
        bits = self.bits + [0] * (-len(self.bits) % 8)
        return bytes(int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8))


def sbits(*values):
    return max([1] + [(v.bit_length() if v >= 0 else (~v).bit_length()) + 1 for v in values])


# ---------------------------------------------------------------------------------- AS2 bytecode


def parse_actions(code, i=0):
    """Linear parse (function bodies are inline) -> [(offset, opcode, payload)]; stops after ActionEnd."""
    out = []
    while i < len(code):
        op = code[i]
        if op < 0x80:
            out.append((i, op, b""))
            i += 1
            if op == 0:
                break
        else:
            ln, = struct.unpack("<H", code[i + 1:i + 3])
            out.append((i, op, code[i + 3:i + 3 + ln]))
            i += 3 + ln
    return out


def encode_action(op, payload=b""):
    return bytes([op]) + (struct.pack("<H", len(payload)) + payload if op >= 0x80 else b"")


def constant_pool(payload):
    """Strings of an ActionConstantPool (0x88) payload."""
    count, = struct.unpack("<H", payload[:2])
    return [s.decode("latin1") for s in payload[2:].split(b"\0")[:count]]


def class_pool(body, cls):
    """(offset of the constant pool action, its strings) of a class given by its full name."""
    m = body.find(b"__Packages." + cls.encode() + b"\0")
    if m < 0:
        raise ValueError(f"class {cls} not found")
    cp = body.find(b"\x88", m)
    ln, = struct.unpack("<H", body[cp + 1:cp + 3])
    return cp, constant_pool(body[cp + 3:cp + 3 + ln])


def as2_double(v):
    """Push item of a double (the two 32-bit halves are swapped)."""
    b = struct.pack("<d", v)
    return b"\x06" + b[4:] + b[:4]


def const_ref(i):
    """Push item of the constant number i."""
    return bytes([8, i]) if i < 256 else b"\x09" + struct.pack("<H", i)


def decode_push(payload, pool):
    """ActionPush payload -> [(kind, value)]."""
    vals, j = [], 0
    while j < len(payload):
        t = payload[j]
        j += 1
        if t == 0:
            k = payload.index(b"\0", j)
            vals.append(("str", payload[j:k].decode("latin1"))); j = k + 1
        elif t == 1:
            vals.append(("float", struct.unpack("<f", payload[j:j + 4])[0])); j += 4
        elif t in (2, 3):
            vals.append(("null" if t == 2 else "undef", None))
        elif t == 4:
            vals.append(("reg", payload[j])); j += 1
        elif t == 5:
            vals.append(("bool", bool(payload[j]))); j += 1
        elif t == 6:
            vals.append(("double", struct.unpack("<d", payload[j + 4:j + 8] + payload[j:j + 4])[0])); j += 8
        elif t == 7:
            vals.append(("int", struct.unpack("<i", payload[j:j + 4])[0])); j += 4
        elif t == 8:
            vals.append(("const", pool[payload[j]])); j += 1
        elif t == 9:
            vals.append(("const", pool[struct.unpack("<H", payload[j:j + 2])[0]])); j += 2
        else:
            raise ValueError(f"push type {t}")
    return vals


def push(*items, pool=()):
    """ActionPush of ("reg" | "const" | "str" | "int", value) items."""
    body = b""
    for kind, value in items:
        body += {"reg": lambda v: bytes([4, v]), "const": lambda v: const_ref(pool.index(v)),
                 "str": lambda v: b"\0" + v.encode("ascii") + b"\0",
                 "int": lambda v: b"\x07" + struct.pack("<i", v)}[kind](value)
    return encode_action(0x96, body)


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

    out, ins = bytearray(), dict(insertions)
    for off, op, payload in actions:
        if op in (0x99, 0x9D):  # Jump / If
            nxt = off + 5
            rel, = struct.unpack("<h", payload)
            new_rel = shift(nxt + rel, strict=False) - shift(nxt, strict=True)
            if not -32768 <= new_rel <= 32767:
                raise ValueError("branch out of range")
            payload = struct.pack("<h", new_rel)
        elif op in (0x8E, 0x9B, 0x94):  # DefineFunction2 / DefineFunction / With: trailing u16 size
            body_start = off + 3 + len(payload)
            size, = struct.unpack("<H", payload[-2:])
            # an insertion inside [body_start, body_end) grows the body
            new_size = size + sum(len(blk) for pos, blk in insertions if body_start <= pos < body_start + size)
            payload = payload[:-2] + struct.pack("<H", new_size)
        elif op == 0x8F:
            raise ValueError("ActionTry not supported")
        out += ins.get(off, b"") + encode_action(op, payload)
    return bytes(out)
