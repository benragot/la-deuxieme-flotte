#!/usr/bin/env python3
"""Vérifie patch-client-hd.py sans client ni IA : python3 -I scripts/test-client-hd.py

Forme fabriquée avec deux tableaux de styles (le 2e au milieu du tracé) : les deux échelles sont divisées par 2, le
reste du tracé est inchangé, une image non choisie n'est pas touchée."""
import importlib
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import swf  # noqa: E402
hd = importlib.import_module("patch-client-hd")


def fill(image, scale):
    return b"\x41" + struct.pack("<H", image) + hd.write_matrix((scale, scale), (0, 0), (-7, 12))


def shape(s1, s2, s3):
    w = swf.BitWriter(); w.u(1, 5); w.u(0, 4)
    head = struct.pack("<H", 9) + w.bytes() + b"\x02" + fill(5, s1) + fill(6, s2) + b"\x00"
    w = swf.BitWriter(); w.u(1, 4); w.u(0, 4)                   # 1 bit de remplissage, 0 de trait
    w.u(0, 1); w.u(0b00010, 5); w.u(1, 1)                      # change de remplissage
    w.u(0b11, 2); w.u(0, 4); w.u(1, 1); w.s(1, 2); w.s(-1, 2)  # trait
    w.u(0, 1); w.u(0b10000, 5)                                 # nouveaux styles
    mid = w.bytes() + b"\x01" + fill(5, s3) + b"\x00"
    w = swf.BitWriter(); w.u(1, 4); w.u(0, 4); w.u(0, 6)
    return head + mid + w.bytes()


T = 20 * 65536
body = shape(T, T, T)
found, same = hd.shape_fills(32, body)
assert found == [(5, 20), (6, 20), (5, 20)] and same == body
found, new = hd.shape_fills(32, body, {5})
assert new == shape(T // 2, T, T // 2), "seule l'image 5 change, dans les deux tableaux"
raw = b"FWS\x08" + struct.pack("<I", 0) + b"\x00" + b"\x00\x14\x01\x00"
assert not hd.is_hd(raw + swf.tag(0, b"")) and hd.is_hd(raw + swf.tag(hd.MARK, b"x") + swf.tag(0, b""))
print("OK")
