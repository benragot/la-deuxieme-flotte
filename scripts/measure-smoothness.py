#!/usr/bin/env python3
"""Mesure la fluidité des animations du client, image par image, sans ouvrir le jeu.

numpy et Pillow requis : lancer SANS -I. Le client n'est que lu.
  python3 scripts/measure-smoothness.py --self-test                    # calibrage : mouvements de fluidité connue
  python3 scripts/measure-smoothness.py --client ../client 10:runR,anim0R 1001:runR,hitR sort:104 --out build/smoothness
Cibles : <sprite>:<anim>,<anim>… (clips/sprites/<sprite>.swf) ou sort:<numéro> (clips/spells/<numéro>.swf, avec son
projectile « move », sa traînée « duplicate » et son impact « shoot »).

Chaque animation est posée dans un SWF jetable qui dure N images, rendu par ffdec (sans fenêtre), puis comparé d'une image
à la suivante. 1 image = 1/60 s, la cadence du client (MOD_FPS60).
  fluidité : images/s RESSENTIES, de 10 à 60. Sur 6 images glissantes (100 ms) : 60 x (somme d)^2 / (6 x somme d^2), où d =
             quantité de pixels changés ; moyenne pondérée par le mouvement. Mouvement réparti sur toutes les images = 60,
             tout le mouvement 1 image sur 3 = 20. Une accélération normale ne coûte presque rien (fenêtre courte).
  nouvelles : part des images différentes de la précédente, x 60.
  gel : plus longue suite d'images identiques entre deux mouvements, en ms.
walk* / run* donnent deux lignes : le corps seul, puis le corps qui avance à l'écran comme dans le jeu. Le client déplace les
personnages par une minuterie de 40 ms (ank.utils.CyclicTimer._nInterval), pas à chaque image : --move-interval la simule.

Limites : ffdec n'exécute pas le code. Les sorts dont des particules bougent par script sont signalés « code » (ces particules
ne sont pas mesurées). La cadence réelle de l'ordinateur ne l'est pas non plus : /console puis /fps en jeu.
"""
import argparse
import base64
import html
import io
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

import swf

ROOT = Path(__file__).resolve().parent.parent
JAVA = Path(os.environ.get("JAVA_HOME", "/opt/homebrew/opt/openjdk@17")) / "bin" / "java"
FPS = 60
WINDOW = 6
STAGE = 360  # px, scène carrée centrée sur l'animation
WRAPPER = 65000  # identifiant libre pour la scène principale d'un sort
DIRECTIONS = {"S": (1, 0), "R": (.894, .447), "F": (0, 1), "L": (-.894, -.447), "B": (0, -1)}
SPEEDS = {"walk": (.07, .06), "run": (.17, .15)}  # px/ms, horizontal / autres (ank.battlefield.mc.Sprite)
FIGHT_FACTOR = 0.75  # FIGHT_MOVE_FACTOR de mods/client/mods.env


def rect(half):
    w = swf.BitWriter()
    w.u(16, 5)
    for v in (-half, half, -half, half):
        w.s(v * 20, 16)
    return w.bytes()


def place(char, x, y, move):
    w = swf.BitWriter()
    tx, ty = round(x * 20), round(y * 20)
    n = swf.sbits(tx, ty)
    w.u(0, 2); w.u(n, 5); w.s(tx, n); w.s(ty, n)
    return swf.tag(26, bytes([5 if move else 6]) + struct.pack("<H", 1) + (b"" if move else struct.pack("<H", char))
                   + w.bytes())


def test_movie(defs, char, positions, version=8):
    """SWF : l'objet char à positions[i] (px) sur l'image i."""
    out = rect(STAGE // 2) + struct.pack("<HH", FPS * 256, len(positions)) + defs
    last = None
    for p in positions:
        if p != last:
            out += place(char, *p, move=last is not None)
            last = p
        out += swf.tag(1, b"")
    return swf.write_swf(b"FWS", version, out + swf.tag(0, b""))


def split(body):
    """(tags de définition, tags de la scène principale, {nom exporté: id}, {id: corps de DefineSprite})."""
    defs, stage, names, sprites = b"", b"", {}, {}
    for code, hs, bs, ln in swf.iter_tags(body):
        if code in (0, 1, 4, 5, 12, 18, 19, 26, 28, 43, 45, 70):
            stage += body[hs:bs + ln]
            continue
        if code in (9, 24, 56, 57, 59, 69):  # fond, protection, exports, imports, code : inutiles au rendu
            if code == 56:
                p = bs + 2
                for _ in range(struct.unpack("<H", body[bs:bs + 2])[0]):
                    end = body.index(0, p + 2)
                    names[body[p + 2:end].decode("latin1")] = struct.unpack("<H", body[p:p + 2])[0]
                    p = end + 1
            continue
        defs += body[hs:bs + ln]
        if code == 39:
            sprites[struct.unpack("<H", body[bs:bs + 2])[0]] = body[bs:bs + ln]
    return defs, stage, names, sprites


def duration(sprites, char, memo):
    """Images jusqu'à la fin du clip et de ses clips enfants."""
    if char not in sprites:
        return 1
    if char not in memo:
        memo[char] = 1
        frame = longest = 0
        for code, _, bs, ln in swf.iter_tags(sprites[char], 4):
            if code == 1:
                frame += 1
            elif code == 26 and sprites[char][bs] & 2:
                child = struct.unpack("<H", sprites[char][bs + 3:bs + 5])[0]
                longest = max(longest, frame + duration(sprites, child, memo))
        memo[char] = max(frame, longest)
    return memo[char]


def move_positions(anim, n, interval):
    """Position affichée à chaque image : le client ne la change que toutes les `interval` ms (0 = à chaque image)."""
    kind = "walk" if anim.startswith("walk") else "run"
    dx, dy = DIRECTIONS[anim[-1]]
    speed = SPEEDS[kind][0 if anim[-1] == "S" else 1] * FIGHT_FACTOR
    times = [i * 1000 / FPS for i in range(n)]
    if interval:
        times = [t // interval * interval for t in times]
    return [((t - times[-1] / 2) * speed * dx, (t - times[-1] / 2) * speed * dy) for t in times]


def score(d):
    """Quantité de mouvement entre images consécutives -> (fluidité, nouvelles images/s, gel en ms)."""
    d = np.where(np.asarray(d, float) > max(d, default=0) * 1e-3, d, 0)  # bruit d'arrondi = image identique
    moving = np.flatnonzero(d)
    if len(moving) < 2:
        return None  # image fixe, ou un seul changement : rien à juger
    d = d[moving[0]:moving[-1] + 1]
    gap = int(np.diff(np.flatnonzero(d)).max()) - 1
    fresh = FPS * np.count_nonzero(d) / len(d)
    w = np.lib.stride_tricks.sliding_window_view(d, min(WINDOW, len(d)))
    total = w.sum(1)
    squares = (w ** 2).sum(1)
    ok = total > 0
    return (FPS * float(np.sum(total[ok] ** 3 / squares[ok]) / total[ok].sum() / w.shape[1]), fresh, gap * 1000 / FPS)


def render(movies, jar):
    """{nom: octets SWF} -> (nom, images RGB) ; ffdec n'est lancé qu'une fois."""
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp, "in"), Path(tmp, "out")
        src.mkdir()
        for i, data in enumerate(movies.values()):
            (src / f"m{i:04d}.swf").write_bytes(data)
        subprocess.run([str(JAVA), "-Djava.awt.headless=true", "-jar", str(jar), "-format", "frame:png", "-export",
                        "frame", str(dst), str(src)], check=True, capture_output=True)
        for i, name in enumerate(movies):
            files = sorted((dst / f"m{i:04d}.swf").rglob("*.png"), key=lambda f: int(f.stem))
            if not files:
                sys.exit(f"{name} : ffdec n'a rendu aucune image")
            yield name, [Image.open(f).convert("RGB") for f in files]


def changes(images):
    a = [np.asarray(im).astype(np.int16) for im in images]
    return [float(np.abs(y - x).sum()) for x, y in zip(a, a[1:])]


def png(images, **options):
    out = io.BytesIO()
    images[0].save(out, "PNG", **options)
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()


def report(rows, path):
    """Page autonome : note, mouvement par image, 12 images consécutives, ralenti x6."""
    parts = ["<!doctype html><meta charset=utf-8><title>Fluidité des animations</title><style>body{font:15px system-ui;"
             "margin:2em;max-width:1100px}section{border-top:1px solid #ccc;padding:1em 0}.b{display:flex;align-items:"
             "flex-end;height:60px;gap:1px}.b i{width:7px;background:#2a78d6;min-height:1px}img{max-width:100%}</style>"
             "<h1>Fluidité des animations</h1><p>60 = mouvement réparti sur toutes les images ; 20 = saccadé (cadence "
             "d'origine). Barres : quantité de mouvement à chaque 1/60 s ; un trou = image identique à la précédente."]
    for name, images, d, s, note in sorted(rows, key=lambda r: r[3][0] if r[3] else 99):
        a = np.stack([np.asarray(im) for im in images])
        ys, xs = np.nonzero((a != a[0, 0, 0]).any(axis=(0, 3)))
        box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1) if len(xs) else (0, 0, 1, 1)
        crop = [im.crop(box) for im in images]
        mid = max(0, len(crop) // 2 - 6)
        w, h = crop[0].size
        strip = Image.new("RGB", ((w + 4) * len(crop[mid:mid + 12]), h), "#ccc")
        for i, im in enumerate(crop[mid:mid + 12]):
            strip.paste(im, (i * (w + 4), 0))
        top = max(d, default=0) or 1
        title = f"{s[0]:.0f} / 60" if s else "image fixe"
        parts.append(f"<section><h2>{html.escape(name)} : {title}</h2><p>{html.escape(note)}</p><div class=b>"
                     + "".join(f"<i style='height:{100 * v / top:.0f}%'></i>" for v in d)
                     + f"</div><p>12 images consécutives (0,2 s)</p><img src='{png([strip])}'><p>Ralenti x6</p><img src='"
                     + png(crop, save_all=True, append_images=crop[1:], duration=100, loop=0) + "'></section>")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(parts), encoding="utf-8")


def self_test(jar):
    """Un carré de 20 px avance de 2 px par 1/60 s : seule la régularité des images change."""
    shape = swf.BitWriter()
    shape.u(1, 4); shape.u(0, 4)  # 1 bit d'index de remplissage, 0 de trait
    shape.u(0, 1); shape.u(0b00011, 5); shape.u(10, 5); shape.s(-200, 10); shape.s(-200, 10); shape.u(1, 1)
    for vertical, delta in ((0, 400), (1, 400), (0, -400), (1, -400)):
        shape.u(0b11, 2); shape.u(8, 4); shape.u(0, 1); shape.u(vertical, 1); shape.s(delta, 10)
    shape.u(0, 6)
    defs = swf.tag(2, struct.pack("<H", 1) + rect(10) + b"\x01\x00\xff\x00\x00" + b"\x00" + shape.bytes())
    n = 60
    cases = {"60 images/s": (range(n), 60), "30 images/s": ([i // 2 * 2 for i in range(n)], 30),
             "20 images/s": ([i // 3 * 3 for i in range(n)], 20),
             "minuterie 40 ms": ([i * 1000 / FPS // 40 * 40 * FPS / 1000 for i in range(n)], 25),
             "accélération continue": ([i * (i + 20) / 80 for i in range(n)], 60)}
    movies = {k: test_movie(defs, 1, [(2 * x - n, 0) for x in xs]) for k, (xs, _) in cases.items()}
    for name, images in render(movies, jar):
        got, want = score(changes(images)), cases[name][1]
        print(f"{name:24} attendu {want}, mesuré {got[0]:.1f} (nouvelles {got[1]:.0f}/s, gel {got[2]:.0f} ms)")
        assert len(images) == n and abs(got[0] - want) <= 3, name
    assert score([0, 0, 0]) is None
    print("calibrage OK")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("targets", nargs="*", help="10:runR,anim0R  sort:104")
    ap.add_argument("--client", type=Path, default=ROOT / "client")
    ap.add_argument("--ffdec", type=Path, default=os.environ.get("FFDEC_JAR", ROOT / "tools/ffdec/ffdec-cli.jar"))
    ap.add_argument("--out", type=Path, help="dossier du rapport index.html")
    ap.add_argument("--max-frames", type=int, default=90, help="images rendues au plus par animation (90 = 1,5 s)")
    ap.add_argument("--move-interval", type=float, default=40, help="ms entre deux pas d'un déplacement (0 = chaque image)")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test(args.ffdec)
    if not args.targets:
        ap.error("aucune cible (ou --self-test)")
    movies, notes = {}, {}
    for target in args.targets:
        name, _, anims = target.partition(":")
        path = args.client / "clips" / (f"spells/{anims}.swf" if name == "sort" else f"sprites/{name}.swf")
        _, version, body = swf.read_swf(path.read_bytes())
        defs, stage, names, sprites = split(body)
        if name == "sort":
            count = body[swf.rate_offset(body) + 2:swf.rate_offset(body) + 4]
            sprites[WRAPPER] = struct.pack("<H", WRAPPER) + count + stage
            defs += swf.tag(39, sprites[WRAPPER], force_long=True)
            # projectile et impact : exportés à part, posés par ank.battlefield.VisualEffectHandler
            names = {target: WRAPPER} | {f"{target}/{k}": names[k] for k in ("move", "duplicate", "shoot") if k in names}
            anims = ",".join(names)
        for anim in anims.split(","):
            if anim not in names:
                ap.error(f"{path.name} : pas d'animation {anim!r} ({', '.join(sorted(names))})")
            n = min(args.max_frames, max(2, duration(sprites, names[anim], {}) + 1))
            label = anim if name == "sort" else f"{name}:{anim}"
            movies[label] = test_movie(defs, names[anim], [(0, 0)] * n, version)
            notes[label] = "code : particules animées par script non mesurées" if (
                name == "sort" and any(k in body for k in (b"onEnterFrame", b"attachMovie", b"duplicateMovieClip"))) else ""
            if anim.startswith(("walk", "run")) and anim[-1] in DIRECTIONS:
                label += " + déplacement"
                movies[label] = test_movie(defs, names[anim], move_positions(anim, 60, args.move_interval), version)
                notes[label] = f"position changée toutes les {args.move_interval:g} ms" if args.move_interval else ""
    rows = []
    print(f"{'animation':34} fluidité  nouvelles/s  gel ms  images")
    for name, images in render(movies, args.ffdec):
        d = changes(images)
        s = score(d)
        rows.append((name, images, d, s, notes[name]))
        print(f"{name:34} " + (f"{s[0]:8.0f}  {s[1]:11.0f}  {s[2]:6.0f}" if s else f"{'fixe':>8}  {'':11}  {'':6}")
              + f"  {len(images):6}  {notes[name]}", flush=True)
    if args.out:
        report(rows, args.out / "index.html")
        print(f"rapport : {args.out / 'index.html'}")


if __name__ == "__main__":
    main()
