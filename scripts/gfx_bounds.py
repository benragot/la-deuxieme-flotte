#!/usr/bin/env python3
"""Taille des objets de décor du client (calques objets 1 et 2 des cartes), lue dans clips/gfx/o*.swf.

Chaque objet est un DefineSprite exporté sous son numéro (ExportAssets). Sa boîte englobante = union, sur la
1re image, des boîtes des formes (DefineShape*/DefineMorphShape) et sprites qu'il place, transformées par la
matrice du PlaceObject. Pas de rendu (ffdec inutile) : même résultat que l'export PNG de ffdec à 1-2 px près
(arrondi des traits).

Bibliothèque (scripts/build_flavor.py : garde-fous du remplacement de décor) et outil :
  python3 -I scripts/gfx_bounds.py [--client client] 111 1178 1652   # largeur x hauteur, haut/bas/gauche/droite
Coordonnées en pixels, origine = point d'ancrage de l'objet sur sa case (y < 0 : au-dessus de la case).
"""
from __future__ import annotations

import argparse
import struct
import sys
import zlib
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHAPES = {2, 22, 32, 83}  # DefineShape 1-4 : id puis RECT des bornes
MORPHS = {46, 84}         # DefineMorphShape 1-2 : id puis RECT de début


class _Bits:
    def __init__(self, data: bytes, pos: int):
        self.data, self.bit = data, pos * 8

    def u(self, n: int) -> int:
        v = 0
        for _ in range(n):
            v = (v << 1) | ((self.data[self.bit >> 3] >> (7 - (self.bit & 7))) & 1)
            self.bit += 1
        return v

    def s(self, n: int) -> int:
        v = self.u(n)
        return v - (1 << n) if n and v & (1 << (n - 1)) else v


def _rect(data: bytes, pos: int) -> tuple[int, int, int, int]:
    b = _Bits(data, pos)
    n = b.u(5)
    return b.s(n), b.s(n), b.s(n), b.s(n)  # xmin, xmax, ymin, ymax (twips)


def _matrix(b: _Bits) -> tuple[float, float, float, float, int, int]:
    a = d = 1.0
    b0 = c1 = 0.0
    if b.u(1):
        n = b.u(5); a = b.s(n) / 65536; d = b.s(n) / 65536
    if b.u(1):
        n = b.u(5); b0 = b.s(n) / 65536; c1 = b.s(n) / 65536
    n = b.u(5)
    return a, b0, c1, d, b.s(n), b.s(n)


def _tags(body: bytes, pos: int, end: int):
    while pos < end:
        code_len = struct.unpack_from("<H", body, pos)[0]
        code, length, hdr = code_len >> 6, code_len & 63, 2
        if length == 63:
            length, hdr = struct.unpack_from("<I", body, pos + 2)[0], 6
        yield code, pos + hdr, length
        pos += hdr + length
        if code == 0:
            return


def _library(path: Path) -> tuple[dict, dict, dict]:
    """(bornes des formes, premières images des sprites, exports) d'un fichier o*.swf."""
    raw = path.read_bytes()
    body = zlib.decompress(raw[8:]) if raw[:3] == b"CWS" else raw[8:]
    start = (5 + 4 * (body[0] >> 3) + 7) // 8 + 4
    shapes, sprites, exports = {}, {}, {}
    for code, p, ln in _tags(body, start, len(body)):
        if code in SHAPES or code in MORPHS:
            shapes[struct.unpack_from("<H", body, p)[0]] = _rect(body, p + 2)
        elif code == 39:  # DefineSprite : id, nb d'images, tags imbriqués
            sid = struct.unpack_from("<H", body, p)[0]
            placed = []
            for c2, p2, ln2 in _tags(body, p + 4, p + ln):
                if c2 == 1:  # ShowFrame : 1re image seulement
                    break
                if c2 == 26:  # PlaceObject2
                    flags = body[p2]
                    q = p2 + 3
                    cid = None
                    if flags & 0x02:
                        cid = struct.unpack_from("<H", body, q)[0]; q += 2
                    m = _matrix(_Bits(body, q)) if flags & 0x04 else (1.0, 0.0, 0.0, 1.0, 0, 0)
                    if cid is not None:
                        placed.append((cid, m))
                elif c2 == 4:  # PlaceObject
                    cid = struct.unpack_from("<H", body, p2)[0]
                    placed.append((cid, _matrix(_Bits(body, p2 + 4))))
            sprites[sid] = placed
        elif code == 56:  # ExportAssets
            n = struct.unpack_from("<H", body, p)[0]
            q = p + 2
            for _ in range(n):
                cid = struct.unpack_from("<H", body, q)[0]
                e = body.index(0, q + 2)
                exports[body[q + 2:e].decode("latin-1")] = cid
                q = e + 1
    return shapes, sprites, exports


def _bounds(cid: int, shapes: dict, sprites: dict, depth: int = 0):
    if cid in shapes:
        return shapes[cid]
    if cid not in sprites or depth > 8:
        return None
    box = None
    for child, (a, b0, c1, d, tx, ty) in sprites[cid]:
        r = _bounds(child, shapes, sprites, depth + 1)
        if r is None:
            continue
        x0, x1, y0, y1 = r
        xs, ys = [], []
        for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
            xs.append(a * x + c1 * y + tx); ys.append(b0 * x + d * y + ty)
        cur = (min(xs), max(xs), min(ys), max(ys))
        box = cur if box is None else (min(box[0], cur[0]), max(box[1], cur[1]), min(box[2], cur[2]),
                                       max(box[3], cur[3]))
    return box


@lru_cache(maxsize=None)
def object_bounds(client: str) -> dict[int, tuple[float, float, float, float]]:
    """{gfx : (gauche, droite, haut, bas)} en pixels pour tous les objets de clips/gfx/o*.swf du client."""
    out = {}
    for path in sorted(Path(client, "clips", "gfx").glob("o*.swf")):
        shapes, sprites, exports = _library(path)
        for name, cid in exports.items():
            if not name.isdigit():
                continue
            r = _bounds(cid, shapes, sprites)
            if r is not None:
                out.setdefault(int(name), tuple(v / 20 for v in r))
    return out


def size(client: str, gfx: int) -> tuple[float, float]:
    x0, x1, y0, y1 = object_bounds(client)[gfx]
    return x1 - x0, y1 - y0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--client", default=str(ROOT / "client"))
    ap.add_argument("gfx", nargs="*", type=int)
    args = ap.parse_args()
    b = object_bounds(args.client)
    print(f"{len(b)} objets lus dans {args.client}/clips/gfx/o*.swf")
    for g in args.gfx:
        if g not in b:
            print(f"{g} : absent")
            continue
        x0, x1, y0, y1 = b[g]
        print(f"{g} : {x1 - x0:.0f} x {y1 - y0:.0f} px (gauche {x0:.0f}, droite {x1:.0f}, haut {y0:.0f}, bas {y1:.0f})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
