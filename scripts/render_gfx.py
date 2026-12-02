#!/usr/bin/env python3
"""Planche PNG de monstres, PNJ et icônes d'objets du client (ffdec sans fenêtre) : choisir des apparences empruntées.

Pillow requis : lancer SANS -I.
  python3 scripts/render_gfx.py --client client --cache /tmp/gfx --out /tmp/x.png --monsters 119,148 --npcs 863,553 --items 6791,8124
  --sprites 1074  (numéros de clips/sprites directement)
"""
from __future__ import annotations

import argparse
import os
import struct
import subprocess
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image, ImageChops, ImageDraw, ImageFont  # noqa: E402
import build_flavor as bf  # noqa: E402

JAVA = Path(os.environ.get("JAVA_HOME", "/opt/homebrew/opt/openjdk@17")) / "bin" / "java"


def ffdec(jar: str, *args: str) -> None:
    subprocess.run([str(JAVA), "-Djava.awt.headless=true", "-jar", jar, *args], check=True, capture_output=True)


def wide_stage(src: Path, dst: Path) -> None:
    """Copie du SWF avec une scène de 800 x 800 px (celle des icônes fait 1 px)."""
    raw = src.read_bytes()
    body = zlib.decompress(raw[8:]) if raw[:3] == b"CWS" else raw[8:]
    old = (5 + 4 * (body[0] >> 3) + 7) // 8
    bits = f"{15:05b}" + "".join(f"{v & 0x7FFF:015b}" for v in (-4000, 12000, -4000, 12000))
    bits += "0" * (-len(bits) % 8)
    body = int(bits, 2).to_bytes(len(bits) // 8, "big") + body[old:]
    dst.write_bytes(b"FWS" + raw[3:4] + struct.pack("<I", 8 + len(body)) + body)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--client", default=str(bf.ROOT / "client"))
    ap.add_argument("--ffdec", default=os.environ.get("FFDEC_JAR", str(bf.ROOT / "tools/ffdec/ffdec-cli.jar")))
    ap.add_argument("--cache", required=True)
    ap.add_argument("--out", required=True)
    for k in ("monsters", "npcs", "items", "sprites"):
        ap.add_argument(f"--{k}", default="")
    a = ap.parse_args()
    cache, lang = Path(a.cache), Path(a.client, "data", "lang", "swf")
    cache.mkdir(parents=True, exist_ok=True)

    def ids(s: str) -> list[int]:
        return [int(x) for x in s.split(",") if x]
    todo: list[tuple[str, str, Path]] = []
    if a.monsters:
        m = bf.client_monsters(lang)
        todo += [(f"M{i} {m[i]['n']}", "s", Path(a.client, "clips/sprites", f"{m[i]['g']}.swf")) for i in ids(a.monsters)]
    if a.npcs:
        g = dict(bf.db_query("araknemu_clean", f"SELECT NPC_TEMPLATE_ID, GFXID FROM NPC_TEMPLATE WHERE NPC_TEMPLATE_ID IN ({a.npcs})"))
        todo += [(f"N{i}", "s", Path(a.client, "clips/sprites", f"{g[str(i)]}.swf")) for i in ids(a.npcs) if str(i) in g]
    todo += [(f"S{i}", "s", Path(a.client, "clips/sprites", f"{i}.swf")) for i in ids(a.sprites)]
    if a.items:
        it = bf.client_items(lang)
        todo += [(f"I{i} {it[i]['n']}", "i", Path(a.client, "clips/items", str(it[i]["t"]), f"{it[i]['g']}.swf")) for i in ids(a.items)]
    tiles = []
    for label, kind, swf in todo:
        png = cache / f"{swf.parent.name}-{swf.stem}.png"
        if not png.exists():
            d = cache / f"{swf.parent.name}-{swf.stem}.d"
            try:
                if not swf.exists():
                    raise FileNotFoundError(swf)
                if kind == "i":
                    tmp = cache / f"{swf.parent.name}-{swf.stem}.swf"
                    wide_stage(swf, tmp)
                    ffdec(a.ffdec, "-format", "frame:png", "-select", "1", "-export", "frame", str(d), str(tmp))
                    im = Image.open(next(d.glob("**/*.png"))).convert("RGB")
                    box = ImageChops.difference(im, Image.new("RGB", im.size, im.getpixel((0, 0)))).getbbox()
                    im = im.crop(box) if box else im
                else:
                    ffdec(a.ffdec, "-format", "sprite:png", "-select", "1", "-export", "sprite", str(d), str(swf))
                    src = sorted(d.glob("DefineSprite_*_staticR")) or sorted(d.glob("DefineSprite_*_static*")) or \
                        sorted(x for x in d.glob("DefineSprite_*_*"))
                    im0 = Image.open(src[0] / "1.png").convert("RGBA")
                    im = Image.new("RGB", im0.size, "white")
                    im.paste(im0, mask=im0)
                im.save(png)
            except Exception as e:  # noqa: BLE001 - outil de repérage : case d'erreur
                print(f"{label} : {e!r}")
                continue
        im = Image.open(png)
        im.thumbnail((150, 150))
        tiles.append((label, im))
    cols = 8
    sheet = Image.new("RGB", (cols * 160, -(-len(tiles) // cols) * 180), "white")
    d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 11)
    for k, (label, im) in enumerate(tiles):
        x, y = k % cols * 160, k // cols * 180
        sheet.paste(im, (x + (160 - im.width) // 2, y + 20 + (150 - im.height) // 2))
        d.text((x + 3, y + 3), label[:26], font=f, fill="black")
    sheet.save(a.out)
    print(f"{a.out} : {len(tiles)} images")
    return 0


if __name__ == "__main__":
    sys.exit(main())
