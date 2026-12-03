#!/usr/bin/env python3
"""Carte du monde d'une flavor : dessine l'archipel et l'écrit au format du client (clips/maps/<super-zone>.swf).

Le client 1.29 (ank.gapi.controls.MapNavigator) assemble la carte du monde avec des symboles exportés
« i_j » : un morceau de 15 x 15 cartes (600 x 345 px, 40 x 23 px par carte) couvrant les coordonnées
x de 15i à 15i+14 et y de 15j à 15j+14. La super-zone vient de MapExplorer : getMapAreaInfos(sous-zone),
détournée par le mod des textes de la flavor (70-flavor-texts.as, voir build_flavor.py).

Dessin : mer, contours de l'île tirés des cases praticables des cartes FINALES (miroir compris, lues dans
flavors/<jeu>/sql/100-*.sql), teinte par zone (groupes de monstres du contenu), repères (épave, village,
cimetière des coques, entrées de donjon, moulin), route maritime entre les îles, noms. Plusieurs îles
(un fichier de contenu chacune) sur la même carte. Sortie versionnée : flavors/<jeu>/client/files/clips/maps/<id>.swf
(copiée dans le client par scripts/patch-client.sh). Aucune donnée du client n'y entre.

Pillow requis (site-packages utilisateur) -> lancer SANS -I :
  python3 scripts/build_flavor_worldmap.py [--flavor flotte] [--preview /chemin/apercu.png] [--check]
"""
from __future__ import annotations

import argparse
import json
import math
import random
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flavor_maps as fm  # noqa: E402

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
except ImportError:  # pragma: no cover
    sys.exit("Pillow absent : lancer avec python3 sans -I (Pillow est dans le site-packages utilisateur)")

ROOT = fm.ROOT
MAP_W, MAP_H = 40, 23          # pixels par carte (600 x 345 par morceau de 15 x 15)
CHUNK = 15
CHUNKS = range(-2, 2)          # morceaux -2..1 sur chaque axe : coordonnées -30..29
SCALE = 3                      # dessin en haute définition puis réduit (bords lisses)
FONTS = ["/System/Library/Fonts/Supplemental/Luminari.ttf", "/System/Library/Fonts/Supplemental/Trattatello.ttf",
         "/System/Library/Fonts/Supplemental/Georgia Bold.ttf"]
SEA = (122, 166, 184)
SEA_DEEP = (96, 140, 163)
SHALLOW = (158, 197, 204)
INK = (66, 48, 34)
ZONE_COLORS = {"village": (214, 189, 140), "beach": (232, 214, 160), "dunes": (205, 172, 110),
               "graveyard": (160, 146, 128), "north": (150, 110, 86),
               "marsh": (214, 216, 204), "fields": (218, 190, 108), "farm": (176, 150, 98),
               "gothic": (112, 112, 124), "stone": (184, 180, 164), "lava": (206, 96, 44), "ash": (110, 92, 84),
               "jungle": (110, 142, 78), "canopy": (148, 124, 82), "snow": (236, 241, 244), "ice": (176, 212, 228),
               "ruin": (170, 160, 186), "void": (104, 88, 140)}
# Teinte des zones (nom du groupe de monstres du contenu) ; carte sans groupe : `default_zone` de l'île ou règle
# de l'île 1 (village au sud de la plage, nord sinon)
ZONE_OF_GROUP = {"Plage aux Pious": "beach", "Dunes de la Casse": "dunes", "Cimetière des Coques": "graveyard",
                 "Potagers Noyés": "marsh", "Marais Salants": "marsh", "Champs des Épouvantails": "fields",
                 "Cuisines du Bouillon-Cube": "farm", "Saloir du Duc": "farm"}
# Défaut de l'en-tête de forme : rectangle 600 x 345 rempli par le bitmap (remplissage bitmap borné, échelle 20).
SHAPE_TEMPLATE = bytes.fromhex("0000" "780005dc00000d7a00" "0141" "0000"
                               "d94000050000000010" "15ebb80d7a7d289078ca19e8bb83c5af4000")


def font(size: int):
    for f in FONTS:
        if Path(f).exists():
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def zone_of(group_maps: dict[int, str], mid: int, coords: dict[int, tuple[int, int]], default: str | None = None) -> str:
    """Zone d'une carte : celle de ses monstres ; sans monstres, `default` ou village au sud de la plage, nord sinon."""
    if mid in group_maps:
        return group_maps[mid]
    if default:
        return default
    beach = [coords[m][1] for m, z in group_maps.items() if z == "beach" and m in coords]
    return "village" if beach and coords[mid][1] > max(beach) else "north"


def draw_world(contents: list[dict], maps: dict[int, str], coords: dict[int, tuple[int, int]]) -> Image.Image:
    x0, y0 = CHUNKS[0] * CHUNK, CHUNKS[0] * CHUNK
    W, H = len(CHUNKS) * CHUNK * MAP_W, len(CHUNKS) * CHUNK * MAP_H
    S = SCALE
    rnd = random.Random(1129)

    def px(x: float, y: float) -> tuple[float, float]:
        return ((x - x0) * MAP_W * S, (y - y0) * MAP_H * S)

    # Masque de terre : cases praticables de chaque carte, étalées puis lissées
    land = Image.new("L", (W * S, H * S), 0)
    dl = ImageDraw.Draw(land)
    for mid, data in maps.items():
        gm_x, gm_y = coords[mid]
        width = 15
        for i in range(len(data) // 10):
            cell = fm.decode_cell(data[i * 10:i * 10 + 10])
            if not (cell["active"] and cell["mov"] > 1):
                continue
            line, col = divmod(i, 2 * width - 1)
            sx, sy = (2 * col, 2 * line) if col < width else (2 * (col - width) + 1, 2 * line + 1)
            cx, cy = px(gm_x + (sx + 0.5) / (2 * width - 1), gm_y + (sy + 0.5) / (2 * width + 3))
            r = 2.2 * S
            dl.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    land = land.filter(ImageFilter.GaussianBlur(5 * S)).point(lambda v: 255 if v > 70 else 0)
    shallow = land.filter(ImageFilter.GaussianBlur(9 * S)).point(lambda v: 255 if v > 12 else 0)

    img = Image.new("RGB", (W * S, H * S), SEA)
    d = ImageDraw.Draw(img)
    # Mer : légère houle (dégradé vers le large) et vaguelettes
    cx_isl = sum(px(*coords[m])[0] for m in coords) / len(coords)
    cy_isl = sum(px(*coords[m])[1] for m in coords) / len(coords)
    deep = Image.new("L", img.size, 0)
    dd = ImageDraw.Draw(deep)
    for k in range(12, 0, -1):
        rr = k * 110 * S
        dd.ellipse((cx_isl - rr * 1.6, cy_isl - rr, cx_isl + rr * 1.6, cy_isl + rr), fill=int(255 * k / 12))
    img = Image.composite(Image.new("RGB", img.size, SEA_DEEP), img, deep.filter(ImageFilter.GaussianBlur(40 * S)))
    d = ImageDraw.Draw(img)
    for _ in range(900):
        wx, wy = rnd.uniform(0, W * S), rnd.uniform(0, H * S)
        L = rnd.uniform(6, 14) * S
        col = (SEA[0] + 25, SEA[1] + 22, SEA[2] + 18)
        d.arc((wx - L, wy - L / 3, wx, wy + L / 3), 200, 340, fill=col, width=max(1, S))
        d.arc((wx, wy - L / 3, wx + L, wy + L / 3), 200, 340, fill=col, width=max(1, S))
    img.paste(Image.new("RGB", img.size, SHALLOW), mask=shallow)

    # Terre : teinte par zone (rectangle de chaque carte, fondu), découpée par le masque
    groups: dict[int, str] = {}
    default_of: dict[int, str | None] = {}
    for content in contents:
        own: dict[int, str] = {}
        for g in content["groups"]:
            for m in g["maps"]:
                own.setdefault(m, g.get("zone") or ZONE_OF_GROUP.get(g["name"], "north"))
        for m in content["island"]["maps"]:
            if m in coords:
                groups.setdefault(m, zone_of(own, m, coords, content["island"].get("default_zone")))
    tint = Image.new("RGB", img.size, ZONE_COLORS["village"])
    dt = ImageDraw.Draw(tint)
    for mid, (gx, gy) in coords.items():
        a, b = px(gx, gy)
        dt.rectangle((a, b, a + MAP_W * S, b + MAP_H * S), fill=ZONE_COLORS[groups.get(mid, "north")])
    tint = tint.filter(ImageFilter.GaussianBlur(10 * S))
    grain = Image.effect_noise(img.size, 24).filter(ImageFilter.GaussianBlur(S))
    tint = ImageChops.multiply(tint, Image.merge("RGB", [grain.point(lambda v: 205 + v // 5)] * 3))
    img.paste(tint, mask=land)
    # Trait de côte
    edge = land.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3 if S < 3 else 5))
    img.paste(Image.new("RGB", img.size, INK), mask=edge)
    d = ImageDraw.Draw(img)

    # Repères
    def at(mid: int, fx: float = 0.5, fy: float = 0.5) -> tuple[float, float]:
        gx, gy = coords[mid]
        return px(gx + fx, gy + fy)

    def hut(x: float, y: float, s: float) -> None:
        d.rectangle((x - s, y, x + s, y + s * 1.2), fill=(150, 110, 70), outline=INK, width=S)
        d.polygon([(x - s * 1.4, y), (x, y - s * 1.3), (x + s * 1.4, y)], fill=(196, 160, 70), outline=INK)

    def gear(x: float, y: float) -> None:
        r = 6 * S
        for k in range(8):
            a = k * math.pi / 4
            d.line((x, y, x + math.cos(a) * r * 1.5, y + math.sin(a) * r * 1.5), fill=INK, width=2 * S)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(120, 116, 110), outline=INK, width=S)
        d.ellipse((x - r / 3, y - r / 3, x + r / 3, y + r / 3), fill=SHALLOW)

    def pot(x: float, y: float) -> None:
        r = 6 * S
        d.ellipse((x - r * 1.2, y - r * 0.4, x + r * 1.2, y + r * 1.1), fill=(70, 66, 60), outline=INK, width=S)
        d.rectangle((x - r * 1.5, y - r * 0.2, x - r * 1.1, y + r * 0.1), fill=INK)
        d.rectangle((x + r * 1.1, y - r * 0.2, x + r * 1.5, y + r * 0.1), fill=INK)
        d.ellipse((x - r, y - r * 0.6, x + r, y), fill=(214, 178, 40), outline=INK, width=S)

    def door(x: float, y: float) -> None:
        r = 6 * S
        d.pieslice((x - r * 1.2, y - r * 1.4, x + r * 1.2, y + r), 180, 360, fill=(130, 124, 116), outline=INK, width=S)
        d.rectangle((x - r * 1.2, y - r * 0.2, x + r * 1.2, y + r), fill=(130, 124, 116), outline=INK, width=S)
        d.rectangle((x - r * 0.5, y - r * 0.4, x + r * 0.5, y + r), fill=(34, 30, 28))

    def mill(x: float, y: float) -> None:
        s_ = 4 * S
        d.polygon([(x - s_, y + 2 * s_), (x - s_ * 0.6, y - s_), (x + s_ * 0.6, y - s_), (x + s_, y + 2 * s_)],
                  fill=(226, 214, 186), outline=INK)
        for k in range(4):  # ailes à l'envers (sens antihoraire)
            a = -k * math.pi / 2 - math.pi / 4
            d.line((x, y - s_, x + math.cos(a) * s_ * 2.6, y - s_ + math.sin(a) * s_ * 2.6), fill=INK, width=2 * S)

    landing = []
    for content in contents:
        isl = content["island"]
        arrival = (isl.get("start") or isl["arrival"])["map"]
        landing.append(arrival)
        village = {n["map"] for n in content.get("npcs", [])} - {(content.get("dungeon") or {}).get("coords_from")}
        for k, mid in enumerate(sorted(village | {arrival})):
            if mid in coords:
                x, y = at(mid)
                hut(x - 6 * S + k * 9 * S, y - 2 * S, 4 * S)
        if isl.get("start"):
            # Épave (coque renversée + mât) au sud de la plage d'arrivée
            x, y = at(arrival, 0.5, 1.15)
            d.chord((x - 16 * S, y - 9 * S, x + 16 * S, y + 7 * S), 0, 180, fill=(110, 78, 52), outline=INK, width=S)
            d.line((x + 2 * S, y - 1 * S, x + 9 * S, y - 16 * S), fill=INK, width=2 * S)
            d.polygon([(x + 9 * S, y - 16 * S), (x + 17 * S, y - 12 * S), (x + 8 * S, y - 9 * S)],
                      fill=(225, 215, 190), outline=INK)
        for m in isl.get("landmarks", {}).get("mill", []):
            if m in coords:
                mill(*at(m, 0.3, 0.4))
        dg = content.get("dungeon")
        if dg and dg["coords_from"] in coords:
            {"gear": gear, "pot": pot}.get(dg.get("icon", "gear"), door)(*at(dg["coords_from"]))
    # Cimetière des coques : côtes de navires
    for mid, z in groups.items():
        if z == "graveyard" and (coords[mid][0] + coords[mid][1]) % 2 == 0:
            x, y = at(mid)
            for k in range(3):
                d.arc((x - 8 * S + k * 4 * S, y - 6 * S, x + k * 4 * S, y + 6 * S), 180, 360, fill=INK, width=S)
    # Route maritime entre les îles (bateau de Jean-Marteau)
    for a_mid, b_mid in zip(landing, landing[1:]):
        (ax, ay), (bx, by) = at(a_mid, 0.2, 0.9), at(b_mid, 0.2, 0.6)
        steps = 26
        for k in range(0, steps, 2):
            t0, t1 = k / steps, (k + 1) / steps
            bend = lambda t: 34 * S * math.sin(math.pi * t)  # noqa: E731
            p0 = (ax + (bx - ax) * t0, ay + (by - ay) * t0 + bend(t0))
            p1 = (ax + (bx - ax) * t1, ay + (by - ay) * t1 + bend(t1))
            if all(land.getpixel((int(q[0]), int(q[1]))) < 128 for q in (p0, p1)):  # en mer seulement
                d.line((p0, p1), fill=(70, 60, 50), width=2 * S)

    # Îles encore inconnues : silhouettes dans la brume
    fog = Image.new("L", img.size, 0)
    df = ImageDraw.Draw(fog)
    unknown = [(-17, -12), (20, -12), (-12, 13), (17, 11), (-25, 1), (5, -21)] if len(contents) < 8 else []
    for k, (ux, uy) in enumerate(unknown):
        a, b = px(ux, uy)
        for _ in range(7):
            rx, ry = rnd.uniform(14, 34) * S, rnd.uniform(8, 18) * S
            ox, oy = rnd.uniform(-30, 30) * S, rnd.uniform(-14, 14) * S
            df.ellipse((a + ox - rx, b + oy - ry, a + ox + rx, b + oy + ry), fill=255)
    fog = fog.filter(ImageFilter.GaussianBlur(10 * S)).point(lambda v: 160 if v > 90 else int(v * 1.6))
    img.paste(Image.new("RGB", img.size, (176, 190, 186)), mask=fog)
    d = ImageDraw.Draw(img)
    fq = font(30 * S)
    for ux, uy in unknown:
        a, b = px(ux, uy)
        d.text((a, b), "?", font=fq, fill=(120, 132, 130), anchor="mm")

    # Noms : à droite de l'île, ou à gauche, ou dessous (`label_side` : left, below)
    title = font(16 * S)
    sub = font(11 * S)
    for content in contents:
        isl = content["island"]
        own = [coords[m] for m in isl["maps"] if m in coords]
        xs, ys = [c[0] for c in own], [c[1] for c in own]
        left = isl.get("label_side") == "left"
        a, b = px(min(xs) - 0.4 if left else max(xs) + 1.3, (min(ys) + max(ys)) / 2)
        anchor = "rm" if left else "lm"
        if isl.get("label_side") == "below":
            a, b = px((min(xs) + max(xs)) / 2 + 0.5, max(ys) + 2.7)
            anchor = "mm"
        d.text((a, b), isl["name"], font=title, fill=INK, anchor=anchor)
        if isl.get("levels"):
            d.text((a, b + 20 * S), f"niveaux {isl['levels']}", font=sub, fill=INK, anchor=anchor)
    sua = contents[0]["island"].get("superarea", {}).get("name", "")
    if sua:
        a, b = px(-28, -28)
        d.text((a, b), sua, font=font(24 * S), fill=(48, 70, 84), anchor="lm")
    a, b = px(9, -8)
    d.text((a, b), "Mer inexplorée", font=font(13 * S), fill=(60, 88, 104), anchor="mm")
    # Rose des vents
    cx, cy = px(26.5, 26)
    r = 30 * S
    for ang, ln in ((0, 1.0), (90, 1.0), (180, 1.0), (270, 1.0), (45, 0.55), (135, 0.55), (225, 0.55), (315, 0.55)):
        t = math.radians(ang)
        tip = (cx + math.sin(t) * r * ln, cy - math.cos(t) * r * ln)
        left = (cx + math.sin(t - 1.2) * r * 0.16, cy - math.cos(t - 1.2) * r * 0.16)
        right = (cx + math.sin(t + 1.2) * r * 0.16, cy - math.cos(t + 1.2) * r * 0.16)
        d.polygon([left, tip, right], fill=(232, 222, 196) if ang % 90 else INK, outline=INK)
    d.text((cx, cy - r - 10 * S), "N", font=font(13 * S), fill=INK, anchor="mm")
    return img.resize((W, H), Image.LANCZOS)


def lossless2(char_id: int, im: Image.Image) -> bytes:
    """DefineBitsLossless2 format 5 : ARGB prémultiplié, ligne par ligne (image opaque ici)."""
    rgba = im.convert("RGBA").tobytes()
    argb = bytearray(len(rgba))
    argb[0::4], argb[1::4], argb[2::4], argb[3::4] = rgba[3::4], rgba[0::4], rgba[1::4], rgba[2::4]
    return struct.pack("<HBHH", char_id, 5, im.width, im.height) + zlib.compress(bytes(argb), 9)


def tag(code: int, payload: bytes) -> bytes:
    if len(payload) < 63:
        return struct.pack("<H", (code << 6) | len(payload)) + payload
    return struct.pack("<HI", (code << 6) | 63, len(payload)) + payload


def build_swf(img: Image.Image) -> bytes:
    tags = b""
    cid = 1
    for i in CHUNKS:
        for j in CHUNKS:
            ox, oy = (i - CHUNKS[0]) * CHUNK * MAP_W, (j - CHUNKS[0]) * CHUNK * MAP_H
            part = img.crop((ox, oy, ox + CHUNK * MAP_W, oy + CHUNK * MAP_H))
            bmp, shape, sprite = cid, cid + 1, cid + 2
            cid += 3
            shp = bytearray(SHAPE_TEMPLATE)
            shp[0:2] = struct.pack("<H", shape)
            shp[13:15] = struct.pack("<H", bmp)
            place = bytes([0x06]) + struct.pack("<HH", 1, shape) + b"\0"
            sp = struct.pack("<HH", sprite, 1) + tag(26, place) + tag(1, b"") + tag(0, b"")
            tags += tag(36, lossless2(bmp, part)) + tag(2, bytes(shp)) + tag(39, sp)
            tags += tag(56, struct.pack("<HH", 1, sprite) + f"{i}_{j}".encode() + b"\0")
    rect = bytes.fromhex("78000" "5dc00000d7a00")  # même rectangle que le morceau (sans importance)
    body = rect + struct.pack("<HH", 20 << 8, 1) + tag(9, b"\xff\xff\xff") + tags + tag(1, b"") + tag(0, b"")
    return b"CWS" + bytes([6]) + struct.pack("<I", 8 + len(body)) + zlib.compress(body, 9)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--flavor", default="flotte")
    ap.add_argument("--preview", help="écrit aussi l'image entière (PNG) à ce chemin")
    ap.add_argument("--check", action="store_true", help="échoue si le fichier versionné n'est pas à jour")
    args = ap.parse_args()
    fdir = ROOT / "flavors" / args.flavor
    contents = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((fdir / "content").glob("*.json"))]
    contents.sort(key=lambda c: c["island"].get("order", 0))
    if not contents:
        sys.exit("aucun contenu")
    sua = contents[0]["island"].get("superarea")
    if any(c["island"].get("superarea", {}).get("id") != (sua or {}).get("id") for c in contents):
        sys.exit("ÉCHEC : toutes les îles doivent être dans la même super-zone (une seule carte du monde)")
    if not sua:
        print("pas de super-zone dans le contenu : rien à dessiner")
        return 0
    on_island = {m for c in contents for m in c["island"]["maps"]}  # sans les salles de donjon réécrites
    maps = {m: d for m, d in fm.flavor_maps(args.flavor).items() if m in on_island}
    sql_text = "\n".join(p.read_text(encoding="utf-8") for p in sorted((fdir / "sql").glob("100-*.sql")))
    coords = {}
    for line in sql_text.splitlines():
        if line.startswith("UPDATE maps SET mapData") and "MAP_X" in line:
            mid = int(line.rsplit("WHERE id = ", 1)[1].rstrip(";"))
            x = int(line.split("MAP_X = ", 1)[1].split(",")[0])
            y = int(line.split("MAP_Y = ", 1)[1].split(" ")[0])
            coords[mid] = (x, y)
    if not coords or set(coords) != set(maps):
        sys.exit("ÉCHEC : cartes de l'île introuvables dans flavors/<jeu>/sql/100-*.sql (lancer build_flavor.py)")
    img = draw_world(contents, maps, coords)
    if args.preview:
        img.save(args.preview)
    out = fdir / "client" / "files" / "clips" / "maps" / f"{int(sua['id'])}.swf"
    data = build_swf(img)
    if out.exists() and out.read_bytes() == data:
        print(f"{out.relative_to(ROOT)} : à jour")
        return 0
    if args.check:
        print(f"{out.relative_to(ROOT)} : PÉRIMÉ")
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    print(f"{out.relative_to(ROOT)} : écrit ({len(data) // 1024} Ko, {len(CHUNKS) ** 2} morceaux)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
