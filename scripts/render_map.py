#!/usr/bin/env python3
"""Aperçu PNG de cartes (fond, sol, pentes, objets), sans le client graphique : choisir des cartes, vérifier un décor.

Images du client exportées une fois par ffdec (~5 min, ignorées par git), dans build/gfx-png/<bibliothèque>/ :
  for f in g1 g2 o1 … o11 : ffdec-cli -format sprite:png -export sprite build/gfx-png/$f client/clips/gfx/$f.swf
Pillow requis : lancer SANS -I.

  python3 scripts/render_map.py --client client --gfx build/gfx-png --out /tmp/x.png 10175 7454     # cartes d'origine
  … --sql flavors/flotte/sql/100-<île>.sql                                                         # cartes finales
  … --grid       numéro de chaque case praticable ; --scale 0.5
  … --sheet 6    planche de plusieurs cartes (6 colonnes) ; --layout place les cartes selon leurs coordonnées
  … --mirror     retourne les cartes d'origine comme build_flavor.py
  … --mark carte:case[:texte]   pastille (PNJ, arrivée)
Marques : rouge = case non praticable (--grid), vert = placements de combat non dessinés. Approximations : 1re image des
animations, fond non découpé. Le rendu réel reste à valider dans le jeu.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flavor_maps as fm  # noqa: E402
import gfx_bounds as gb  # noqa: E402
import struct, zlib  # noqa: E402,E401
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

CW, HW, HH, LH = 53, 26.5, 13.5, 20


def union_bounds(path: Path) -> dict[str, tuple]:
    """{nom exporté: boîte de toutes les images du sprite} = cadre des PNG de ffdec."""
    raw = path.read_bytes()
    body = zlib.decompress(raw[8:]) if raw[:3] == b"CWS" else raw[8:]
    start = (5 + 4 * (body[0] >> 3) + 7) // 8 + 4
    shapes, _, _ = gb._library(path)
    exports, full = {}, {}
    for code, p, ln in gb._tags(body, start, len(body)):
        if code == 56:
            n = struct.unpack_from("<H", body, p)[0]
            q = p + 2
            for _i in range(n):
                cid = struct.unpack_from("<H", body, q)[0]
                e = body.index(0, q + 2)
                exports[body[q + 2:e].decode("latin-1")] = cid
                q = e + 1
        elif code == 39:
            sid = struct.unpack_from("<H", body, p)[0]
            at, placed = {}, []
            for c2, p2, _l in gb._tags(body, p + 4, p + ln):
                if c2 != 26:
                    continue
                flags = body[p2]
                depth = struct.unpack_from("<H", body, p2 + 1)[0]
                q = p2 + 3
                cid, m = at.get(depth, (None, (1.0, 0.0, 0.0, 1.0, 0, 0)))
                if flags & 2:
                    cid = struct.unpack_from("<H", body, q)[0]
                    q += 2
                    if not flags & 1:
                        m = (1.0, 0.0, 0.0, 1.0, 0, 0)
                if flags & 4:
                    m = gb._matrix(gb._Bits(body, q))
                at[depth] = (cid, m)
                if cid is not None:
                    placed.append((cid, m))
            full[sid] = placed
    memo: dict[int, tuple | None] = {}

    def bounds(cid: int):
        if cid in shapes:
            return shapes[cid]
        if cid not in memo:
            memo[cid] = box = None
            for child, (a, b0, c1, d, tx, ty) in set(full.get(cid, ())):
                r = bounds(child)
                if r is None:
                    continue
                pts = [(a * x + c1 * y + tx, b0 * x + d * y + ty) for x in r[:2] for y in r[2:]]
                cur = (min(q[0] for q in pts), max(q[0] for q in pts), min(q[1] for q in pts), max(q[1] for q in pts))
                box = cur if box is None else (min(box[0], cur[0]), max(box[1], cur[1]), min(box[2], cur[2]), max(box[3], cur[3]))
            memo[cid] = box
        return memo[cid]
    return {name: tuple(v / 20 for v in b) for name, cid in exports.items()
            if name.isdigit() and (b := bounds(cid)) is not None}


class Gfx:
    def __init__(self, client: str, gfx: str):
        self.dirs: dict[str, dict[int, Path]] = {"g": {}, "o": {}}
        self.bounds: dict[str, dict[int, tuple]] = {"g": {}, "o": {}}
        for swf in sorted(Path(client, "clips", "gfx").glob("[go]*.swf")):
            kind = swf.stem[0]
            cache = Path(gfx, swf.stem + ".bounds.json")
            if not cache.exists():
                cache.write_text(json.dumps(union_bounds(swf)))
            for name, b in json.loads(cache.read_text()).items():
                self.bounds[kind].setdefault(int(name), b)
            for d in Path(gfx, swf.stem).glob("DefineSprite_*_*"):
                name = d.name.split("_")[-1]
                if name.isdigit():
                    self.dirs[kind].setdefault(int(name), d)

    @lru_cache(maxsize=4000)
    def image(self, kind: str, gfx: int, frame: int, rot: int, flip: int):
        """-> (image, dx, dy) : coin haut-gauche par rapport à l'ancre."""
        d, b = self.dirs[kind].get(gfx), self.bounds[kind].get(gfx)
        if d is None or b is None:
            return None
        f = d / f"{frame}.png"
        if not f.exists():
            f = d / "1.png"
        im = Image.open(f).convert("RGBA")
        x0, x1, y0, y1 = b
        if flip:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
            x0, x1 = -x1, -x0
        if rot:
            # rotation horaire ; 90° et 270° : échelle 51,85 % x 192,86 % avant rotation (Flash : rotation ∘ échelle)
            if rot % 2:
                im = im.resize((max(1, round(im.width * .5185)), max(1, round(im.height * 1.9286))))
                x0, x1, y0, y1 = x0 * .5185, x1 * .5185, y0 * 1.9286, y1 * 1.9286
            im = im.transpose({1: Image.ROTATE_270, 2: Image.ROTATE_180, 3: Image.ROTATE_90}[rot])
            for _ in range(rot):
                x0, x1, y0, y1 = -y1, -y0, x0, x1
        return im, x0, y0


def render(g: Gfx, data: str, width: int, height: int, bg: int, mirror_bg: bool, grid=False, marks=()) -> Image.Image:
    W, H = int((width - 1) * CW), int((height - 1) * 2 * HH)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))

    def put(kind, gfx, frame, rot, flip, x, y):
        r = g.image(kind, gfx, frame, rot, flip)
        if r:
            im, dx, dy = r
            img.alpha_composite(im, (max(0, round(x + dx)), max(0, round(y + dy))),
                                (max(0, -round(x + dx)), max(0, -round(y + dy)))) if \
                x + dx < W and y + dy < H and x + dx + im.width > 0 and y + dy + im.height > 0 else None
    if bg:
        r = g.image("g", bg, 1, 0, 1 if mirror_bg else 0)
        if r:
            put("g", bg, 1, 0, 1 if mirror_bg else 0, W if mirror_bg else 0, 0)
    cells = [fm.decode_cell(data[i:i + 10]) for i in range(0, len(data), 10)]
    pos = []
    for i, c in enumerate(cells):
        line, col = divmod(i, 2 * width - 1)
        x, y = (col * CW, 2 * line * HH) if col < width else ((col - width) * CW + HW, (2 * line + 1) * HH)
        pos.append((x, y - LH * (c["glvl"] - 7)))
    for layer in ("gnum", "o1", "o2"):
        for c, (x, y) in zip(cells, pos):
            if not c["active"] or not c[layer]:
                continue
            if layer == "gnum":
                sl = c["slope"]
                put("g", c["gnum"], sl if sl != 1 else 1, c["grot"] if sl == 1 else 0, c["gflip"], x, y)
            elif layer == "o1":
                put("o", c["o1"], 1, c["o1rot"] if c["slope"] == 1 else 0, c["o1flip"], x, y)
            else:
                put("o", c["o2"], 1, 0, c["o2flip"], x, y)
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 12)
    if grid:
        for i, (c, (x, y)) in enumerate(zip(cells, pos)):
            if c["active"] and c["mov"] > 1:
                d.polygon([(x - HW, y), (x, y - HH), (x + HW, y), (x, y + HH)], outline=(255, 255, 255, 120))
                d.text((x, y), str(i), font=f, fill="white", stroke_width=2, stroke_fill="black", anchor="mm")
            elif c["active"]:
                d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(255, 0, 0, 255))
    for cell, text in marks:
        x, y = pos[cell]
        d.ellipse((x - 12, y - 8, x + 12, y + 8), fill=(255, 0, 255, 255), outline="white")
        d.rectangle((x - 13, y - 65, x + 13, y), outline=(255, 0, 255, 255), width=2)
        d.text((x, y - 72), text, font=f, fill="white", stroke_width=2, stroke_fill="black", anchor="mm")
    return img


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("maps", nargs="*", type=int)
    ap.add_argument("--client", default=str(fm.ROOT / "client"))
    ap.add_argument("--gfx", default=str(fm.ROOT / "build" / "gfx-png"))
    ap.add_argument("--db", default="araknemu_clean")
    ap.add_argument("--sql", help="SQL généré d'une île : dessine les cartes finales (toutes si aucune carte donnée)")
    ap.add_argument("--subarea", type=int, help="toutes les cartes extérieures d'une sous-zone (base)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--grid", action="store_true")
    ap.add_argument("--mirror", action="store_true")
    ap.add_argument("--layout", action="store_true")
    ap.add_argument("--sheet", type=int, default=4)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--mark", action="append", default=[])
    a = ap.parse_args()
    from build_flavor import db_query
    finals = {}
    if a.sql:
        for line in Path(a.sql).read_text(encoding="utf-8").splitlines():
            m = re.match(r"^UPDATE maps SET mapData = '([^']*)'.*MAP_X = (-?\d+), MAP_Y = (-?\d+) WHERE id = (\d+);$", line)
            if m:
                finals[int(m.group(4))] = (m.group(1), int(m.group(2)), int(m.group(3)))
    ids = a.maps or sorted(finals)
    cond = f"SUBAREA_ID = {a.subarea}" if a.subarea is not None else f"id IN ({','.join(map(str, ids))})"
    rows = db_query(a.db, f"SELECT id, width, height, mapData, MAP_X, MAP_Y, date FROM maps WHERE {cond} ORDER BY MAP_Y, MAP_X, id")
    g = Gfx(a.client, a.gfx)
    tiles = []
    for mid, w, h, data, x, y, date in rows:
        mid, w, h, x, y = int(mid), int(w), int(h), int(x), int(y)
        files = list(Path(a.client, "data", "maps").glob(f"{mid}_*X.swf"))
        v = fm.map_swf_vars(files[0]) if files else {}
        if a.subarea is not None and not a.maps and not v.get("bOutdoor"):
            continue
        mirrored = a.mirror or mid in finals
        if mid in finals:
            data, x, y = finals[mid]
        elif a.mirror:
            data, x = fm.transform_map(data, w, True, {}), -x
        marks = [(int(p[1]), p[2] if len(p) > 2 else "") for p in (m.split(":") for m in a.mark) if int(p[0]) == mid]
        im = render(g, data, w, h, int(v.get("backgroundNum") or 0), mirrored, a.grid, marks).convert("RGB")
        im = im.resize((round(im.width * a.scale), round(im.height * a.scale)), Image.LANCZOS)
        ImageDraw.Draw(im).text((4, 2), f"{mid} ({x},{y})", fill="yellow", stroke_width=2, stroke_fill="black",
                                font=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 13))
        tiles.append((im, x, y, mid))
    if not tiles:
        sys.exit("aucune carte")
    tw, th = max(t[0].width for t in tiles), max(t[0].height for t in tiles)
    if a.layout:
        x0, y0 = min(t[1] for t in tiles), min(t[2] for t in tiles)
        place, n = {}, 0
        size = ((max(t[1] for t in tiles) - x0 + 1) * tw, (max(t[2] for t in tiles) - y0 + 1) * th)
        pts = []
        for t in tiles:
            pts.append(((t[1] - x0) * tw, (t[2] - y0) * th))
            if pts[-1] in place:
                n += 1
                print(f"superposées : {place[pts[-1]]} et {t[3]}")
            place[pts[-1]] = t[3]
    else:
        cols = min(a.sheet, len(tiles))
        size = (cols * tw, -(-len(tiles) // cols) * th)
        pts = [((k % cols) * tw, (k // cols) * th) for k in range(len(tiles))]
    sheet = Image.new("RGB", size)
    for t, p in zip(tiles, pts):
        sheet.paste(t[0], p)
    sheet.save(a.out)
    print(f"{a.out} : {len(tiles)} cartes, {size[0]} x {size[1]} px")
    return 0


if __name__ == "__main__":
    sys.exit(main())
