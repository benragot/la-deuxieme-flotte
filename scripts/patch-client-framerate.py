#!/usr/bin/env python3
"""Change the frame rate of the 1.29.1 client (20 FPS by default) and re-time the sprite animations.

1. Header: the client runs at the frame rate of the root SWF (loader.swf); in AS2 every movie loaded
   afterwards plays at that rate whatever its own header says. loader.swf, modules/core.swf and
   modules/soma.swf are set to --fps. Moves (Sprite#basicMove uses getTimer) and timers (setInterval)
   keep their speed.
2. Re-timing (--retime): with k = fps / 20, every DefineSprite of clips/sprites/**.swf gets k frames for
   each original frame, so animations keep their duration (without it a running character takes k
   strides per step):
     * hold: the k-1 extra frames repeat the image (same 20 distinct images per second);
     * interpolation (--interpolate 10,11,...,120,121 = sprite file names; patch-client.sh passes the 12 classes): the extra frames are NEW images
       for every part that is only moved/rotated/scaled/recoloured between two frames (PlaceObject2
       move tags): translation, axis lengths and angles, colour transform are interpolated, by default
       on a Catmull-Rom curve through the neighbouring frames (--mode linear: straight lines). Parts that
       are swapped, added or removed, or mirrored, stay discrete. The last frame of a looping clip
       (no script on it) is interpolated towards the first one.
   Frame scripts stay on the first copy of their frame; frame labels stay valid; ActionGotoFrame
   (n -> k(n-1)+1) and numeric GotoFrame2 arguments are remapped. Files whose scripts use frame
   numbers otherwise (_totalframes, _currentframe, gotoAndStop/gotoAndPlay methods, stream sound)
   are left untouched and reported.
   Originals are kept in client/clips.fps-orig/ (output is always regenerated from them: idempotent).

3. Spells (--spell-speed 0.85): clips/spells/*.swf are not re-timed by --retime (they play fps/20 times
   faster than at 20 FPS, judged fine); --spell-speed S slows them down by 1/S on top of that: every
   DefineSprite AND the main timeline of each file get 1/S frames per original frame on average (frame i
   gets frame_start(i+1) - frame_start(i) frames: 1 or 2 for 0.85), extra frames interpolated as above.
   Per-frame code (onEnterFrame particles, ~1 file in 4) keeps its speed.

Not handled yet (still fps/20 times faster): gfx/map clips, UI timelines, per-frame onEnterFrame
code (damage numbers: --points).

Usage:
    python3 -I scripts/patch-client-framerate.py [--fps 60] [--check] [--restore] [--client client]
    python3 -I scripts/patch-client-framerate.py --fps 60 --retime --interpolate 110,111 [--spell-speed 0.85]
"""
import argparse
import hashlib
import math
import shutil
import struct
import sys
import time
import zlib
from pathlib import Path

ORIGINAL_FPS = 20.0
TARGET_FILES = ("loader.swf", "modules/core.swf", "modules/soma.swf")
RETIME_DIR = "clips/sprites"
BACKUP_DIR = "clips.fps-orig"
SPELL_DIR = "clips/spells"  # spell animations (icons/ excluded)
PROGRESS_EVERY = 5.0  # seconds between two progress lines while re-timing
SKIP_MARKERS = (b"_totalframes", b"_currentframe", b"gotoAndStop", b"gotoAndPlay")

# --------------------------------------------------------------------------------------------- SWF


def read_swf(raw):
    """Return (signature, version, uncompressed body after the 8-byte header)."""
    sig = raw[:3]
    if sig == b"CWS":
        return sig, raw[3], zlib.decompress(raw[8:])
    if sig == b"FWS":
        return sig, raw[3], raw[8:]
    raise ValueError(f"unsupported SWF signature {sig!r}")


def write_swf(sig, version, body):
    size = struct.pack("<I", len(body) + 8)
    if sig == b"CWS":
        return b"CWS" + bytes([version]) + size + zlib.compress(body, 9)
    return b"FWS" + bytes([version]) + size + body


def rate_offset(body):
    nbits = body[0] >> 3
    return (5 + 4 * nbits + 7) // 8  # RECT size in bytes; frame rate (u16 8.8) then frame count follow


def get_fps(raw):
    _, _, body = read_swf(raw)
    off = rate_offset(body)
    return struct.unpack("<H", body[off:off + 2])[0] / 256


def set_fps(raw, fps):
    sig, version, body = read_swf(raw)
    off = rate_offset(body)
    return write_swf(sig, version, body[:off] + struct.pack("<H", round(fps * 256)) + body[off + 2:])


def iter_tags(d, p, end):
    """Yield (code, header_start, body_start, body_length)."""
    while p < end:
        h = struct.unpack("<H", d[p:p + 2])[0]
        code, ln, b = h >> 6, h & 63, p + 2
        if ln == 63:
            ln = struct.unpack("<I", d[b:b + 4])[0]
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


def read_matrix(r):
    """MATRIX -> (a, b, c, d, tx, ty) as ints (a..d in 16.16, t in twips)."""
    a = d = 1 << 16
    b = c = 0
    if r.u(1):
        n = r.u(5); a, d = r.s(n), r.s(n)
    if r.u(1):
        n = r.u(5); b, c = r.s(n), r.s(n)
    n = r.u(5)
    return (a, b, c, d, r.s(n), r.s(n))


def write_matrix(w, m):
    a, b, c, d, tx, ty = m
    if (a, d) != (1 << 16, 1 << 16):
        n = sbits(a, d); w.u(1, 1); w.u(n, 5); w.s(a, n); w.s(d, n)
    else:
        w.u(0, 1)
    if (b, c) != (0, 0):
        n = sbits(b, c); w.u(1, 1); w.u(n, 5); w.s(b, n); w.s(c, n)
    else:
        w.u(0, 1)
    n = sbits(tx, ty) if (tx, ty) != (0, 0) else 0
    w.u(n, 5); w.s(tx, n) if n else None; w.s(ty, n) if n else None


IDENTITY_CX = (256, 256, 256, 256, 0, 0, 0, 0)


def read_cxform_alpha(r):
    has_add, has_mult, n = r.u(1), r.u(1), r.u(4)
    mult = tuple(r.s(n) for _ in range(4)) if has_mult else (256, 256, 256, 256)
    add = tuple(r.s(n) for _ in range(4)) if has_add else (0, 0, 0, 0)
    return mult + add


def write_cxform_alpha(w, cx):
    mult, add = cx[:4], cx[4:]
    has_mult, has_add = mult != (256, 256, 256, 256), add != (0, 0, 0, 0)
    vals = (mult if has_mult else ()) + (add if has_add else ())
    n = sbits(*vals) if vals else 1
    w.u(has_add, 1); w.u(has_mult, 1); w.u(n, 4)
    for v in vals:
        w.s(v, n)


def parse_place2(body):
    """PlaceObject2 -> (flags, depth, char or None, matrix or None, cxform or None)."""
    flags, depth = body[0], struct.unpack("<H", body[1:3])[0]
    p, char, matrix, cx = 3, None, None, None
    if flags & 0x02:
        char = struct.unpack("<H", body[p:p + 2])[0]; p += 2
    if flags & 0x04:
        r = BitReader(body, p); matrix = read_matrix(r); p = r.end()
    if flags & 0x08:
        r = BitReader(body, p); cx = read_cxform_alpha(r); p = r.end()
    return flags, depth, char, matrix, cx


def place2_move(depth, matrix, cx):
    flags = 0x01
    payload = b""
    if matrix is not None:
        flags |= 0x04
        w = BitWriter(); write_matrix(w, matrix); payload += w.bytes()
    if cx is not None:
        flags |= 0x08
        w = BitWriter(); write_cxform_alpha(w, cx); payload += w.bytes()
    return tag(26, bytes([flags]) + struct.pack("<H", depth) + payload)


# -------------------------------------------------------------------------------- interpolation


def lerp_angle(a0, a1, t):
    da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    return a0 + da * t


def lerp_matrix(m0, m1, t):
    """Interpolate axis lengths/angles (no shrink on rotation) and translation; None if mirrored."""
    a0, b0, c0, d0 = (v / 65536 for v in m0[:4])
    a1, b1, c1, d1 = (v / 65536 for v in m1[:4])
    det0, det1 = a0 * d0 - b0 * c0, a1 * d1 - b1 * c1
    if det0 * det1 <= 0:
        return None
    sx = math.hypot(a0, b0) * (1 - t) + math.hypot(a1, b1) * t
    sy = math.hypot(c0, d0) * (1 - t) + math.hypot(c1, d1) * t
    rx = lerp_angle(math.atan2(b0, a0), math.atan2(b1, a1), t)
    ry = lerp_angle(math.atan2(d0, c0), math.atan2(d1, c1), t)
    a, b, c, d = sx * math.cos(rx), sx * math.sin(rx), sy * math.cos(ry), sy * math.sin(ry)
    tx = round(m0[4] + (m1[4] - m0[4]) * t)
    ty = round(m0[5] + (m1[5] - m0[5]) * t)
    return (round(a * 65536), round(b * 65536), round(c * 65536), round(d * 65536), tx, ty)


def lerp_cx(c0, c1, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(c0, c1))


def decompose(m):
    """matrix -> (det, [x-axis length, y-axis length, x-axis angle, y-axis angle, tx, ty])."""
    a, b, c, d = (v / 65536 for v in m[:4])
    return a * d - b * c, [math.hypot(a, b), math.hypot(c, d), math.atan2(b, a), math.atan2(d, c), m[4], m[5]]


def wrap(da):
    return (da + math.pi) % (2 * math.pi) - math.pi


def catmull_rom(p0, p1, p2, p3, t):
    return 0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                  + (3 * p1 - p0 - 3 * p2 + p3) * t * t * t)


def curve_matrix(mp, m0, m1, mn, t):
    """Catmull-Rom through the previous/next keyframes (mp/mn may be None: endpoint repeated).
    Passes exactly through m0 (t=0) and m1 (t=1), continuous speed across keyframes. None if mirrored."""
    det0, q0 = decompose(m0)
    det1, q1 = decompose(m1)
    if det0 * det1 <= 0:
        return None
    qp = decompose(mp)[1] if mp is not None and decompose(mp)[0] * det0 > 0 else None
    qn = decompose(mn)[1] if mn is not None and decompose(mn)[0] * det1 > 0 else None
    for i in (2, 3):  # unwrap angles around m0 -> m1
        q1[i] = q0[i] + wrap(q1[i] - q0[i])
        if qp is not None:
            qp[i] = q0[i] - wrap(q0[i] - qp[i])
        if qn is not None:
            qn[i] = q1[i] + wrap(qn[i] - q1[i])
    qp, qn = qp or q0, qn or q1
    sx, sy, rx, ry, tx, ty = (catmull_rom(qp[i], q0[i], q1[i], qn[i], t) for i in range(6))
    sx, sy = max(sx, 0.0), max(sy, 0.0)
    a, b, c, d = sx * math.cos(rx), sx * math.sin(rx), sy * math.cos(ry), sy * math.sin(ry)
    return (round(a * 65536), round(b * 65536), round(c * 65536), round(d * 65536), round(tx), round(ty))


# ---------------------------------------------------------------------------- frame scripts


def parse_actions(code):
    """-> list of (offset, opcode, payload); stops after ActionEnd."""
    out, i = [], 0
    while i < len(code):
        op = code[i]
        if op == 0:
            out.append((i, 0, b""))
            break
        if op >= 0x80:
            ln = struct.unpack("<H", code[i + 1:i + 3])[0]
            out.append((i, op, code[i + 3:i + 3 + ln]))
            i += 3 + ln
        else:
            out.append((i, op, b""))
            i += 1
    return out


def encode_action(op, payload):
    return bytes([op]) + (struct.pack("<H", len(payload)) + payload if op >= 0x80 else b"")


def push_number(v):
    return encode_action(0x96, b"\x07" + struct.pack("<i", v))  # Push integer


def frame_start(i, k):
    """0-based index of the first new frame of original frame i (k frames per original, k may be
    fractional: frame i then gets frame_start(i+1) - frame_start(i) >= 1 frames)."""
    return k * i if isinstance(k, int) else math.floor(i * k + 0.5)


def remap_actions(code, k):
    """Remap frame numbers in a frame script; None if it can't be done safely."""
    acts = parse_actions(code)
    if not any(op in (0x81, 0x9F, 0x8A) for _, op, _ in acts):
        return code
    if any(op in (0x9B, 0x8E, 0x94, 0x8F) for _, op, _ in acts):
        return None  # nested blocks: jump fix-up not implemented
    # GotoFrame2 prologue: if (typeof top == "number") top = k*top - (k-1)
    if isinstance(k, int):
        skip = push_number(k) + b"\x0c" + push_number(k - 1) + b"\x0b"
    else:  # top = int((top - 1) * k + 0.5) + 1   (same rounding as frame_start)
        skip = (push_number(1) + b"\x0b" + encode_action(0x96, b"\x06" + struct.pack("<d", k)[4:]
                + struct.pack("<d", k)[:4]) + b"\x0c" + encode_action(0x96, b"\x06" + struct.pack("<d", 0.5)[4:]
                + struct.pack("<d", 0.5)[:4]) + b"\x0a\x18" + push_number(1) + b"\x0a")
    prologue = (b"\x4c\x44" + encode_action(0x96, b"\x00number\x00") + b"\x66\x12"
                + encode_action(0x9D, struct.pack("<h", len(skip))) + skip)
    pieces, new_off = [], {}
    pos = 0
    for off, op, payload in acts:
        if op == 0x9F:
            if payload[0] & 0x02:
                return None  # scene bias
            pieces.append((None, prologue)); pos += len(prologue)
        new_off[off] = pos
        if op == 0x81:
            payload = struct.pack("<H", frame_start(struct.unpack("<H", payload[:2])[0], k))
        elif op == 0x8A:
            payload = struct.pack("<H", frame_start(struct.unpack("<H", payload[:2])[0], k)) + payload[2:]
        enc = encode_action(op, payload)
        pieces.append((off, enc)); pos += len(enc)
    new_off[len(code)] = pos
    ends = {off: off + len(encode_action(op, p)) for off, op, p in acts}
    out = bytearray()
    for off, enc in pieces:
        if off is not None:
            op = enc[0]
            if op in (0x99, 0x9D):
                target = ends[off] + struct.unpack("<h", enc[3:5])[0]
                if target not in new_off:
                    return None
                enc = enc[:3] + struct.pack("<h", new_off[target] - (new_off[off] + len(enc)))
        out += enc
    return bytes(out)


# -------------------------------------------------------------------------------- re-timing


class Stats:
    def __init__(self):
        self.sprites = self.interpolated_parts = self.frames = 0
        self.skipped = []


def retime_sprite(body, k, interpolate, stats):
    """DefineSprite body -> new body with k frames per original frame (k int, or float: see
    frame_start), or None if unsafe."""
    sid, count = struct.unpack("<HH", body[:4])
    frames, cur = [], []
    for code, hs, bs, ln in iter_tags(body, 4, len(body)):
        if code == 0:
            break
        if code in (18, 19, 45):
            return None  # stream sound would desync
        if code == 1:
            frames.append(cur); cur = []
            continue
        cur.append((code, body[hs:bs + ln], body[bs:bs + ln]))
    if len(frames) < 2 or frame_start(len(frames), k) > 0xFFFF:
        return None

    # display-list state after each frame: depth -> (char, matrix, cxform); and depths replaced per frame
    states, replaced, state = [], [], {}
    for fr in frames:
        rep = set()
        for code, _, tb in fr:
            if code == 26:
                flags, depth, char, matrix, cx = parse_place2(tb)
                old = state.get(depth)
                if flags & 0x02 or old is None:
                    rep.add(depth)
                    state[depth] = (char, matrix or (65536, 0, 0, 65536, 0, 0), cx or IDENTITY_CX)
                else:
                    state[depth] = (old[0], matrix or old[1], cx or old[2])
            elif code in (4, 70):  # PlaceObject / PlaceObject3: depth at [2:4], never interpolated
                depth = struct.unpack("<H", tb[2:4])[0]
                rep.add(depth); state[depth] = (None, None, None)
            elif code in (5, 28):  # RemoveObject (char, depth) / RemoveObject2 (depth)
                depth = struct.unpack("<H", tb[2:4] if code == 5 else tb[0:2])[0]
                rep.add(depth); state.pop(depth, None)
        states.append(dict(state)); replaced.append(rep)

    def neighbour(s, rep, depth, char):
        """Matrix of the same part instance in a neighbouring keyframe, or None."""
        if s is None or depth in rep or depth not in s or s[depth][0] != char:
            return None
        return s[depth][1]

    def extra_frames(n, s0, s1, rep, sp=None, rep0=(), sn=None, rep2=()):
        """k-1 frames between keyframes s0 -> s1 (rep: depths replaced in s1); sp/sn: keyframes
        before s0 / after s1 for curves (rep0/rep2: depths replaced in s0 / sn)."""
        out = []
        for j in range(1, n):
            t = j / n
            tags = b""
            if interpolate:
                for depth in sorted(s1):
                    if depth in rep or depth not in s0:
                        continue
                    (c0, m0, x0), (c1, m1, x1) = s0[depth], s1[depth]
                    if c0 is None or c0 != c1 or m0 is None or m1 is None:
                        continue
                    if m0 == m1:
                        m = None
                    elif interpolate == "curve":
                        m = curve_matrix(neighbour(sp, rep0, depth, c0), m0, m1,
                                         neighbour(sn, rep2, depth, c0), t)
                    else:
                        m = lerp_matrix(m0, m1, t)
                    if m0 != m1 and m is None:
                        continue  # mirrored: stays discrete
                    cx = lerp_cx(x0, x1, t) if x0 != x1 else None
                    if m is None and cx is None:
                        continue
                    tags += place2_move(depth, m, cx)
                    if j == 1:
                        stats.interpolated_parts += 1
            out.append(tags + tag(1, b""))
        return b"".join(out)

    out = bytearray(body[:2] + struct.pack("<H", frame_start(len(frames), k)))
    last = len(frames) - 1
    loops = not any(code == 12 for code, _, _ in frames[last])
    for i, fr in enumerate(frames):
        n = frame_start(i + 1, k) - frame_start(i, k)
        for code, raw, tb in fr:
            if code == 12:
                new = remap_actions(tb, k)
                if new is None:
                    return None
                raw = tag(12, new)
            out += raw
        out += tag(1, b"")
        if i < last:
            # previous keyframe (wraps to the last one for a looping clip: same character is enough)
            if i > 0:
                sp, rep0 = states[i - 1], replaced[i]
            else:
                sp, rep0 = (states[last], ()) if loops else (None, ())
            if i + 2 <= last:
                sn, rep2 = states[i + 2], replaced[i + 2]
            else:
                sn, rep2 = (states[0], ()) if loops else (None, ())
            out += extra_frames(n, states[i], states[i + 1], replaced[i + 1], sp, rep0, sn, rep2)
        else:
            if loops and interpolate:
                # wrap to frame 1: parts present in both with the same character are interpolated
                sp, rep0 = (states[i - 1], replaced[i]) if i > 0 else (None, ())
                sn, rep2 = (states[1], replaced[1]) if last >= 1 else (None, ())
                out += extra_frames(n, states[i], states[0], set(), sp, rep0, sn, rep2)
            else:
                out += extra_frames(n, states[i], states[i], set())
    out += tag(0, b"")
    stats.sprites += 1
    stats.frames += len(frames)
    return bytes(out)


def retime_swf(raw, k, interpolate, stats, name, root=False):
    sig, version, body = read_swf(raw)
    if any(m in body for m in SKIP_MARKERS):
        stats.skipped.append(f"{name}: frame numbers used by scripts")
        return None
    start = rate_offset(body) + 4
    out = bytearray(body[:start])
    changed = False
    for code, hs, bs, ln in iter_tags(body, start, len(body)):
        if code == 39:
            new = retime_sprite(body[bs:bs + ln], k, interpolate, stats)
            if new is not None:
                out += tag(39, new, force_long=True)
                changed = True
                continue
            if root and sum(1 for c, *_ in iter_tags(body, bs + 4, bs + ln) if c == 1) > 1:
                # all or nothing (spells): a part left at the old speed would end out of step
                stats.skipped.append(f"{name}: an animation can't be re-timed (script)")
                return None
        out += body[hs:bs + ln]
    if root:  # main timeline of the file too (spells): same treatment as a DefineSprite body
        count = struct.unpack("<H", body[start - 2:start])[0]
        tags = bytes(out[start:])
        if count > 1:
            new = retime_sprite(b"\0\0" + struct.pack("<H", count) + tags, k, interpolate, stats)
            if new is None:
                stats.skipped.append(f"{name}: main timeline can't be re-timed")
                return None
            else:
                out = bytearray(out[:start - 2] + new[2:4] + new[4:])
                changed = True
    return write_swf(sig, version, bytes(out)) if changed else None


def frame_counts(raw):
    _, _, body = read_swf(raw)
    res = []
    for code, hs, bs, ln in iter_tags(body, rate_offset(body) + 4, len(body)):
        if code == 39:
            shows = sum(1 for c, *_ in iter_tags(body, bs + 4, bs + ln) if c == 1)
            res.append((struct.unpack("<H", body[bs + 2:bs + 4])[0], shows))
    return res


# ------------------------------------------------------------------------------------------ main


def retime_all(client, k, interpolate_names, check, mode="curve", folder=RETIME_DIR, recursive=True,
               root=False):
    """Re-time folder/**.swf (k frames per original frame). interpolate_names: file stems to interpolate
    (files directly in folder), or "*" for all of them."""
    backup_root = client / BACKUP_DIR
    stats = Stats()
    files = sorted((client / folder).rglob("*.swf") if recursive else (client / folder).glob("*.swf"))
    settings = repr((k, "*" if interpolate_names == "*" else sorted(interpolate_names), mode, folder, recursive, root))
    stamp = stamp_path(client, folder)
    if not check and stamp.exists() and stamp.read_text() == stamp_text(settings, files):
        print(f"{folder}: already re-timed with these settings, skipped "
              f"({len(files)} files unchanged since; delete {stamp.relative_to(client)} to force)")
        return 0
    stamp.unlink(missing_ok=True)  # written back only once every file is done
    done = bad = 0
    started = last = time.monotonic()
    for n, path in enumerate(files, 1):
        now = time.monotonic()
        if now - last >= PROGRESS_EVERY:  # long runs (minutes): show that work goes on
            last = now
            print(f"  {folder}: {n - 1}/{len(files)} files ({(n - 1) * 100 // len(files)} %, "
                  f"{now - started:.0f} s)", flush=True)
        rel = path.relative_to(client)
        backup = backup_root / rel
        source = backup.read_bytes() if backup.exists() else path.read_bytes()
        interp = (mode if (interpolate_names == "*" or path.stem in interpolate_names)
                  and path.parent == client / folder else None)
        if check:
            if not backup.exists() or path.read_bytes() == source:
                continue  # never re-timed, or left untouched on purpose (reported when patching)
            ok = all(n == frame_start(o, k) and s == n for (n, s), (o, _) in
                     zip(frame_counts(path.read_bytes()), frame_counts(source)) if o > 1)
            bad += not ok
            if not ok:
                print(f"{rel}: frame counts are not x{k}")
            continue
        new = retime_swf(source, k, interp, stats, str(rel), root)
        if new is None:
            if backup.exists() and path.read_bytes() != source:
                path.write_bytes(source)  # left untouched now: back to the original
            continue
        if not backup.exists():
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, backup)
        path.write_bytes(new)
        done += 1
    if check:
        print(f"{folder}: {'OK' if not bad else f'{bad} files wrong'}")
        return bad
    print(f"{folder}: {done} files re-timed x{k:g}, {stats.sprites} animations, "
          f"{stats.interpolated_parts} interpolated part moves "
          f"({mode}: {'all' if interpolate_names == '*' else ', '.join(sorted(interpolate_names)) or 'none'})")
    for s in stats.skipped:
        print(f"  left untouched: {s}")
    stamp.parent.mkdir(parents=True, exist_ok=True)
    stamp.write_text(stamp_text(settings, files))
    return 0


def stamp_path(client, folder):
    """Tampon d'un dossier re-timé : réglages + empreinte des fichiers obtenus (backup dir, hors du jeu)."""
    return client / BACKUP_DIR / (folder.replace("/", "_") + ".stamp")


def stamp_text(settings, files):
    """Le re-timing (plusieurs minutes) n'est refait que si ce texte change : code de ce script, réglages, ou
    fichiers du dossier (nom + taille ; un fichier remis à l'original ou un client recloné change les tailles)."""
    h = hashlib.sha256(Path(__file__).read_bytes())
    h.update(settings.encode())
    for path in files:
        h.update(f"{path.name}:{path.stat().st_size}\n".encode())
    return h.hexdigest() + "\n"


def restore_all(client):
    backup_root = client / BACKUP_DIR
    for stamp in backup_root.glob("*.stamp") if backup_root.exists() else ():
        stamp.unlink()
    n = 0
    if backup_root.exists():
        for backup in backup_root.rglob("*.swf"):
            shutil.copy2(backup, client / backup.relative_to(backup_root))
            n += 1
    print(f"{RETIME_DIR}: {n} files restored from {BACKUP_DIR}/")


# ------------------------------------------------------------------------------ damage numbers
#
# ank.battlefield.mc.Points (loader.swf and modules/core.swf) animates the damage/heal numbers once per
# frame:   initialize: _nI = 0; _nSz = 100; _nVy = -20;
#          onEnterFrame: _xscale = _yscale = _nT; _nT = 100 + _nSz * sin(_nI += 1.2); _nSz *= 0.85;
#                        _nY += (_nVy *= 0.7); removed once it has risen SPRITE_POINTS_OFFSET (46) px
# i.e. 12 frames = 0.6 s at 20 FPS. For n = k x slowdown frames per original frame the same curve is
# obtained with 1.2/n, 0.85^(1/n), r = 0.7^(1/n) and _nVy0 = -20*0.7/0.3 * (1-r)/r (same total rise).
# Font size: ank.battlefield.Constants.SPRITE_POINTS_TEXTFORMAT = new TextFormat(FONT2_NAME, 18).
# The literals are replaced in place (same sizes: the int -20 becomes a float32), at positions found
# in <file>.points.orig, which also holds the original values for --restore.

POINTS_CLASS = b"__Packages.ank.battlefield.mc.Points\x00"
CONSTANTS_CLASS = b"__Packages.ank.battlefield.Constants\x00"


def as2_double(v):
    b = struct.pack("<d", v)
    return b"\x06" + b[4:] + b[:4]


def points_sites(body):
    """Offsets (of the push type byte) of 1.2, 0.85, 0.7, -20 in Points and of 18 in Constants."""
    m = body.find(POINTS_CLASS)
    sites = []
    p = m
    for v in (1.2, 0.85, 0.7):
        p = body.find(as2_double(v), p + 1)
        if p < 0 or p - m > 8000:
            raise ValueError(f"literal {v} not found in Points")
        sites.append(p)
    p = body.find(b"\x07" + struct.pack("<i", -20), m)
    if p < 0 or p - m > 8000:
        raise ValueError("literal -20 not found in Points")
    sites.append(p)
    c = body.find(CONSTANTS_CLASS)
    cp = body.find(b"\x88", c)
    ln, n = struct.unpack("<HH", body[cp + 1:cp + 5])
    pool = body[cp + 5:cp + 3 + ln].split(b"\x00")[:n]
    idx = pool.index(b"SPRITE_POINTS_TEXTFORMAT")
    ref = bytes([8, idx]) if idx < 256 else b"\x09" + struct.pack("<H", idx)
    p = body.find(ref + b"\x07" + struct.pack("<i", 18), cp)
    if p < 0 or p - cp > 60000:
        raise ValueError("SPRITE_POINTS_TEXTFORMAT size not found")
    sites.append(p + len(ref))
    return sites


def points_values(k, slowdown, size):
    n = k * slowdown
    r = 0.7 ** (1 / n)
    v0 = -(20 * 0.7 / 0.3) * (1 - r) / r
    return [as2_double(1.2 / n), as2_double(0.85 ** (1 / n)), as2_double(r),
            b"\x01" + struct.pack("<f", v0), b"\x07" + struct.pack("<i", round(size))]


def patch_points(client, k, slowdown, size, check=False, restore=False):
    wrong = 0
    for rel in ("loader.swf", "modules/core.swf"):
        path = client / rel
        backup = path.with_name(path.name + ".points.orig")
        raw = path.read_bytes()
        body = read_swf(raw)[2]
        if not backup.exists():
            if restore or check:
                print(f"{path}: damage numbers not patched")
                wrong += check
                continue
            shutil.copy2(path, backup)
        orig = read_swf(backup.read_bytes())[2]
        osites = points_sites(orig)
        originals = [orig[p:p + len(v)] for p, v in zip(osites, points_values(1, 1, 18))]
        values = originals if restore else points_values(k, slowdown, size)
        # map the sites relative to their class (other patches may insert code elsewhere in the file)
        sites = []
        for p, key in zip(osites, [POINTS_CLASS] * 4 + [CONSTANTS_CLASS]):
            sites.append(body.find(key) + (p - orig.find(key)))
        for p, op in zip(sites, osites):
            if body[p - 8:p] != orig[op - 8:op]:
                sys.exit(f"{path}: damage numbers code differs from {backup.name}, not patched")
        if check:
            ok = all(body[p:p + len(v)] == v for p, v in zip(sites, values))
            print(f"{path}: damage numbers {'ok' if ok else 'NOT as asked'}")
            wrong += not ok
            continue
        for p, v in zip(sites, values):
            body = body[:p] + v + body[p + len(v):]
        sig, version, _ = read_swf(raw)
        path.write_bytes(write_swf(sig, version, body))
        print(f"{path}: damage numbers " + ("restored" if restore else
              f"x{k * slowdown:g} frames per step ({slowdown:g}x slower than original), size {size:g}"))
    return wrong


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--client", default=str(Path(__file__).resolve().parent.parent / "client"))
    ap.add_argument("--fps", type=float, default=60.0, help="target frame rate (default 60; 40 = x2)")
    ap.add_argument("--check", action="store_true", help="exit 1 if the client is not patched as asked")
    ap.add_argument("--restore", action="store_true", help="put the original 20 FPS and sprites back")
    ap.add_argument("--retime", action="store_true", help=f"re-time {RETIME_DIR} (k = fps/20 frames each)")
    ap.add_argument("--interpolate", default="", help="sprite files to interpolate, e.g. 110,111")
    ap.add_argument("--spell-speed", type=float, default=1.0,
                    help=f"spell animations ({SPELL_DIR}/*.swf, played at --fps, i.e. fps/20 times faster than "
                         "original): 0.85 = 15 %% slower; frames interpolated (1.0 = untouched)")
    ap.add_argument("--mode", choices=("curve", "linear"), default="curve",
                    help="interpolation: curve (Catmull-Rom through neighbouring frames, default) or linear")
    ap.add_argument("--points", action="store_true", help="re-time the damage numbers (ank.battlefield.mc.Points)")
    ap.add_argument("--points-slowdown", type=float, default=1.5, help="damage numbers: x slower than original (1.5)")
    ap.add_argument("--points-size", type=float, default=22, help="damage numbers font size (original 18)")
    args = ap.parse_args()
    client = Path(args.client)
    target = ORIGINAL_FPS if args.restore else args.fps
    if not 1 <= target <= 120:
        ap.error("--fps must be between 1 and 120 (Flash Player limit)")
    k = target / ORIGINAL_FPS
    if args.retime and (k != int(k) or k < 2):
        ap.error("--retime needs --fps = 20 x an integer >= 2 (40, 60...)")

    wrong = 0
    for rel in TARGET_FILES:
        path = client / rel
        raw = path.read_bytes()
        current = get_fps(raw)
        if current == target:
            print(f"{path}: {current:g} FPS (ok)")
            continue
        if args.check:
            print(f"{path}: {current:g} FPS, expected {target:g}")
            wrong += 1
            continue
        new = set_fps(raw, target)
        if get_fps(new) != target:
            sys.exit(f"{path}: verification failed after patch")
        path.write_bytes(new)
        print(f"{path}: {current:g} -> {target:g} FPS")
    if args.restore:
        patch_points(client, 1, 1, 18, restore=True)
        restore_all(client)
        return 0
    if args.points:
        wrong += patch_points(client, int(k) if k == int(k) else k, args.points_slowdown, args.points_size,
                              check=args.check)
    if args.retime:
        names = {n.strip() for n in args.interpolate.split(",") if n.strip()}
        wrong += retime_all(client, int(k), names, args.check, args.mode)
    if args.spell_speed == 1.0 and not args.check:
        spell_backup = client / BACKUP_DIR / SPELL_DIR
        stamp_path(client, SPELL_DIR).unlink(missing_ok=True)
        restored = 0
        for backup in sorted(spell_backup.glob("*.swf")) if spell_backup.exists() else ():
            path = client / SPELL_DIR / backup.name
            if path.read_bytes() != backup.read_bytes():
                shutil.copy2(backup, path); restored += 1
        if restored:
            print(f"{SPELL_DIR}: {restored} files back to their original speed")
    if args.spell_speed != 1.0:
        if not 0.3 <= args.spell_speed < 1.0:
            ap.error("--spell-speed must be between 0.3 and 1 (slower only)")
        wrong += retime_all(client, 1 / args.spell_speed, "*", args.check, args.mode,
                            folder=SPELL_DIR, recursive=False, root=True)
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
