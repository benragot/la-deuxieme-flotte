#!/usr/bin/env python3
"""Images du client en Full HD (MOD_FULL_HD) : décors, carte du monde, icônes de sorts, illustrations, fonds d'interface.

Le jeu est dessiné pour 742 x 556 ; en 1920 x 1080 tout est étiré x 1,94. Les dessins vectoriels (personnages, monstres,
fenêtres, textes) restent nets, pas les images : chacune est recalculée 2 fois plus fine par Real-ESRGAN et l'échelle de
son remplissage est divisée par 2. Même taille à l'écran, mêmes cases, mêmes contours cliquables.

    python3 scripts/patch-client-hd.py --client client            # applique (idempotent ; ~10 min la 1re fois)
    python3 scripts/patch-client-hd.py --client client --restore  # remet les originaux
    python3 scripts/patch-client-hd.py --client client --check    # compte les fichiers Full HD

SANS -I (numpy, Pillow). Outil d'IA : scripts/install-upscaler.sh (--tool). Résultats gardés dans --cache (build/hd-cache),
par empreinte du fichier source et de ce script : un autre client ou une 2e application ne recalcule rien.
Originaux : <client>/clips.hd-orig/. À lancer AVANT patch-client-framerate.py : les sprites sont re-timés depuis
clips.fps-orig/, donc cette copie est traitée aussi. Un fichier traité porte un tag inconnu de Flash (MARK).
Laissés tels quels : images déjà fines, ombres et vignettes de moins de 32 px, animations de sorts (5 images floues).
"""
import argparse
import hashlib
import io
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import swf  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ("clips/gfx/*.swf", "clips/maps/*.swf", "clips/artworks/**/*.swf", "clips/items/**/*.swf",
           "clips/spells/icons/*.swf", "clips/sprites/**/*.swf", "modules/core.swf")
BACKUP, FPS_BACKUP = "clips.hd-orig", "clips.fps-orig"
MARK = 1001                     # code de tag non attribué
IMAGES, SHAPES, MORPHS = (6, 20, 21, 35, 36), (2, 22, 32, 83), (46, 84)
PAD = 8                         # bord répété autour de l'image pendant le calcul, retiré ensuite
MIN_SIZE = 32                   # px ; ombres (30 x 15) et vignettes floues exclues. Décors : MIN_DECOR
MIN_DECOR = 4
FINE = 11                       # twips par pixel : en dessous, l'image est déjà 2 fois plus fine que la scène
BATCH = 500                     # images par lancement de l'outil


# ------------------------------------------------------------------------------------------ formes


def read_matrix(r):
    scale, rot = (65536, 65536), None
    if r.u(1):
        n = r.u(5); scale = (r.s(n), r.s(n))
    if r.u(1):
        n = r.u(5); rot = (r.s(n), r.s(n))
    n = r.u(5); move = (r.s(n), r.s(n))
    r.bit = r.end() * 8
    return scale, rot, move


def write_matrix(scale, rot, move):
    w = swf.BitWriter()
    for pair in (scale, rot):
        w.u(pair is not None, 1)
        if pair is not None:
            n = swf.sbits(*pair); w.u(n, 5); w.s(pair[0], n); w.s(pair[1], n)
    n = swf.sbits(*move); w.u(n, 5); w.s(move[0], n); w.s(move[1], n)
    return w.bytes()


def shape_fills(code, body, finer=()):
    """-> ([(image, twips par pixel)], corps où l'échelle des images de `finer` est divisée par 2).
    Lit TOUS les tableaux de styles, y compris ceux du milieu du tracé (sinon décor 2 fois trop gros et coupé)."""
    r = swf.BitReader(body, 2)
    color = 4 if code in (32, 83) else 3
    found, out, last = [], bytearray(), 0

    def align():
        r.bit = r.end() * 8

    def rect():
        n = r.u(5); r.bit += 4 * n; align()

    def u16():
        return r.u(8) | r.u(8) << 8

    def count():
        n = r.u(8)
        return u16() if n == 255 and code != 2 else n

    def fill():
        nonlocal last
        kind = r.u(8)
        if kind == 0:
            r.bit += 8 * color
        elif kind in (0x10, 0x12, 0x13):
            read_matrix(r)
            stops = r.u(8) & 15
            r.bit += 8 * stops * (1 + color) + (16 if kind == 0x13 else 0)
        elif 0x40 <= kind <= 0x43:
            image, at = u16(), r.end()
            scale, rot, move = read_matrix(r)
            a, d = scale; b, c = rot or (0, 0)
            found.append((image, max((a * a + b * b) ** .5, (c * c + d * d) ** .5) / 65536))
            if image in finer:
                out.extend(body[last:at] + write_matrix((a // 2, d // 2), rot and (b // 2, c // 2), move))
                last = r.end()
        else:
            raise ValueError(f"remplissage {kind}")

    def styles():
        for _ in range(count()):
            fill()
        for _ in range(count()):
            r.bit += 16
            if code != 83:
                r.bit += 8 * color
                continue
            flags = r.u(8); r.bit += 8
            if flags >> 4 & 3 == 2:
                r.bit += 16
            if flags & 8:
                fill()
            else:
                r.bit += 32
        return r.u(4), r.u(4)

    rect()
    if code == 83:
        rect(); r.bit += 8
    nfill, nline = styles()
    while True:
        if r.u(1):                                  # trait droit ou courbe
            if r.u(1):
                n = r.u(4) + 2
                n = 2 * n if r.u(1) else 1 + n      # à part : « r.bit += » lit r.bit avant r.u()
                r.bit += n
            else:
                n = r.u(4) + 2; r.bit += 4 * n
            continue
        flags = r.u(5)
        if not flags:
            break
        if flags & 1:
            n = r.u(5); r.bit += 2 * n
        r.bit += nfill * ((flags >> 1 & 1) + (flags >> 2 & 1)) + nline * (flags >> 3 & 1)
        if flags & 16:
            align(); nfill, nline = styles()
    if r.end() != len(body):
        raise ValueError(f"forme lue jusqu'à {r.end()} sur {len(body)}")
    return found, bytes(out) + body[last:]


# ------------------------------------------------------------------------------------------ images


def decode(code, body, tables):
    """-> (image RVB telle que stockée, donc multipliée par la transparence ; transparence ou None)"""
    from PIL import Image
    if code in (20, 36):
        fmt, w, h = struct.unpack_from("<BHH", body, 2)
        if fmt == 3:
            n, size = body[7] + 1, 4 if code == 36 else 3
            raw, row = zlib.decompress(body[8:]), (w + 3) // 4 * 4
            colors = [raw[i * size:i * size + size] for i in range(n)]
            px = b"".join(colors[min(v, n - 1)] for y in range(h) for v in raw[n * size + y * row:n * size + y * row + w])
            bands = Image.frombytes("RGBA" if size == 4 else "RGB", (w, h), px).split()
            return Image.merge("RGB", bands[:3]), bands[3] if size == 4 else None
        if fmt != 5:
            raise ValueError(f"format {fmt}")
        a, red, green, blue = Image.frombytes("RGBA", (w, h), zlib.decompress(body[7:])).split()
        return Image.merge("RGB", (red, green, blue)), a if code == 36 else None
    jpeg, alpha = body[2:], None
    if code == 35:
        n = struct.unpack_from("<I", body, 2)[0]
        jpeg, alpha = body[6:6 + n], zlib.decompress(body[6 + n:])
    elif code == 6 and tables:
        jpeg = tables[:-2] + jpeg[2:]
    jpeg = jpeg.replace(b"\xff\xd9\xff\xd8", b"")   # double en-tête des anciens exports Flash
    im = Image.open(io.BytesIO(jpeg)).convert("RGB")
    return im, Image.frombytes("L", im.size, alpha) if alpha else None


def blur(x, radius):
    import numpy as np
    for axis in (0, 1):
        n, i = x.shape[axis], np.arange(x.shape[axis])
        total = np.concatenate([np.zeros_like(np.take(x, [0], axis)), np.cumsum(x, axis)], axis)
        x = np.take(total, np.minimum(n, i + radius + 1), axis) - np.take(total, np.maximum(0, i - radius), axis)
    return x


def true_colors(im, alpha):
    """Couleurs non multipliées, prolongées dans le vide : ni liseré noir, ni quadrillage entre les cases du sol."""
    import numpy as np
    from PIL import Image
    a, c = np.asarray(alpha, float) / 255, np.asarray(im, float)
    known = a > .12
    if not known.any():
        return im
    px = np.where(known[..., None], np.minimum(255, c / np.maximum(a, .01)[..., None]), 0)
    out, weight, filled = px.copy(), known.astype(float), known.copy()
    for radius in (1, 2, 4, 8, 16, 32, 64, 5000):
        if filled.all():
            break
        w = blur(weight, radius)
        new = (w > .5) & ~filled
        for k in range(3):
            out[..., k][new] = blur(px[..., k] * weight, radius)[new] / w[new]
        filled |= new
    return Image.fromarray(np.clip(out, 0, 255).round().astype("uint8"))


def pad(im):
    import numpy as np
    from PIL import Image
    x = np.asarray(im)
    return Image.fromarray(np.pad(x, ((PAD, PAD), (PAD, PAD)) + ((0, 0),) * (x.ndim - 2), "edge")).convert("RGB")


def keep_mean(up, low):
    """La moyenne de chaque bloc 2 x 2 reste le pixel d'origine : l'IA ne décale pas les couleurs d'une case à l'autre."""
    import numpy as np
    from PIL import Image
    u, l = np.asarray(up, "float32"), np.asarray(low, "float32")
    u, l = u.reshape(*u.shape[:2], -1), l.reshape(*l.shape[:2], -1)
    diff = l - u.reshape(l.shape[0], 2, l.shape[1], 2, -1).mean((1, 3))
    grown = [np.asarray(Image.fromarray(diff[..., k]).resize(up.size, Image.BILINEAR)) for k in range(diff.shape[2])]
    return Image.fromarray(np.clip(u + np.stack(grown, -1), 0, 255).round().astype("uint8").squeeze())


# ------------------------------------------------------------------------------------------ fichiers


def is_hd(raw):
    return any(code == MARK for code, *_ in swf.iter_tags(swf.read_swf(raw)[2]))


def pick(raw, decor):
    """Images à refaire : {id: (code, corps)}, tables JPEG, images illisibles. Une forme illisible -> ValueError."""
    body = swf.read_swf(raw)[2]
    images, scale, keep, tables = {}, {}, set(), b""
    for code, _, p, n in swf.iter_tags(body):
        data = body[p:p + n]
        if code == 8:
            tables = data
        elif code in IMAGES:
            images[struct.unpack_from("<H", data)[0]] = (code, data)
    if not images:
        return {}, tables, 0
    for code, _, p, n in swf.iter_tags(body):
        data = body[p:p + n]
        if code in SHAPES:
            try:
                fills = shape_fills(code, data)[0]
            except IndexError as e:
                raise ValueError(f"forme illisible : {e}") from e
            for image, twips in fills:
                scale[image] = max(scale.get(image, 0), twips)
        elif code in MORPHS:                        # échelle non modifiable ici : image laissée telle quelle
            keep |= {i for i in images if any(bytes((t,)) + struct.pack("<H", i) in data for t in range(0x40, 0x44))}
        elif code == 56:                            # image exportée = utilisable par le code, taille à garder
            q = 2
            for _ in range(struct.unpack_from("<H", data)[0]):
                keep.add(struct.unpack_from("<H", data, q)[0]); q = data.index(0, q + 2) + 1
    chosen, bad = {}, 0
    for i, (code, data) in images.items():
        if i in keep or scale.get(i, 0) <= FINE:
            continue
        try:
            size = max(decode(code, data, tables)[0].size)
        except Exception:                           # JPEG abîmé d'origine : laissé tel quel
            bad += 1
            continue
        if size >= (MIN_DECOR if decor else MIN_SIZE):
            chosen[i] = (code, data)
    return chosen, tables, bad


def extract(job):
    key, path, decor, folder = job
    try:
        chosen, tables, bad = pick(Path(path).read_bytes(), decor)
    except ValueError as e:
        return key, [], f"laissé tel quel : {e}"
    for i, (code, data) in chosen.items():
        im, alpha = decode(code, data, tables)
        pad(true_colors(im, alpha) if alpha else im).save(Path(folder, f"{key}_{i}_c.png"))
        if alpha and not decor_ground(path):
            pad(alpha).save(Path(folder, f"{key}_{i}_a.png"))
    return key, sorted(chosen), f"{bad} image(s) illisible(s) laissée(s)" if bad else ""


def decor_ground(path):
    """Sols g*.swf : transparence agrandie en douceur, sinon les cases voisines ne se recouvrent plus."""
    return Path(path).parent.name == "gfx" and Path(path).name[0] == "g"


def rebuild(job):
    from PIL import Image, ImageChops
    key, path, ids, folder, cache = job
    sig, version, body = swf.read_swf(Path(path).read_bytes())
    ids, start = set(ids), swf.rate_offset(body) + 4
    tables = next((body[p:p + n] for c, _, p, n in swf.iter_tags(body) if c == 8), b"")
    out = bytearray(body[:start] + swf.tag(MARK, b"FullHD"))

    def read(i, kind, size):
        im = Image.open(Path(folder, f"{key}_{i}_{kind}.png"))
        if im.size != (2 * (size[0] + 2 * PAD), 2 * (size[1] + 2 * PAD)):
            raise SystemExit(f"ERREUR : image {key}_{i} de taille inattendue {im.size}")
        return im.crop((2 * PAD, 2 * PAD, im.width - 2 * PAD, im.height - 2 * PAD))
    for code, head, p, n in swf.iter_tags(body, start):
        data = body[p:p + n]
        i = struct.unpack_from("<H", data)[0] if code in IMAGES else None
        if i in ids:
            low, alpha = decode(code, data, tables)
            im = keep_mean(read(i, "c", low.size).convert("RGB"), true_colors(low, alpha) if alpha else low)
            if alpha:
                big = alpha.resize(im.size, Image.BICUBIC) if decor_ground(path) \
                    else keep_mean(read(i, "a", low.size).convert("L"), alpha)
                im = ImageChops.multiply(im, Image.merge("RGB", (big,) * 3))
            f = io.BytesIO(); im.save(f, "JPEG", quality=90, subsampling=0); jpeg = f.getvalue()
            code, data = (35, struct.pack("<HI", i, len(jpeg)) + jpeg + zlib.compress(big.tobytes(), 9)) if alpha \
                else (21, struct.pack("<H", i) + jpeg)
        elif code in SHAPES and ids:
            data = shape_fills(code, data, ids)[1]
        else:
            out += body[head:p + n]
            continue
        out += swf.tag(code, data, force_long=True)
    tmp = Path(cache, key + ".tmp")
    tmp.write_bytes(swf.write_swf(sig, version, bytes(out)))
    tmp.rename(Path(cache, key + ".swf"))


def compute(missing, tool, cache):
    """missing : [(clé, fichier source, décor ?)] -> écrit cache/<clé>.swf, ou <clé>.none (rien à refaire)."""
    cache.mkdir(parents=True, exist_ok=True)
    notes = []
    with tempfile.TemporaryDirectory(dir=cache) as tmp, ProcessPoolExecutor(4) as pool:
        src, dst = Path(tmp, "in"), Path(tmp, "out")
        done = total = 0
        waiting = []

        def flush():
            nonlocal waiting, done
            if waiting:
                dst.mkdir()
                run = subprocess.run([str(tool), "-i", str(src), "-o", str(dst), "-n", "realesr-animevideov3", "-s", "2",
                                      "-m", str(tool.parent / "models")], capture_output=True, text=True)
                if len(list(dst.iterdir())) != len(list(src.iterdir())):
                    raise SystemExit(f"ERREUR : upscaling incomplet\n{run.stderr[-800:]}")
                list(pool.map(rebuild, [(k, p, ids, str(dst), str(cache)) for k, p, ids in waiting]))
                shutil.rmtree(dst)
            shutil.rmtree(src); src.mkdir()
            waiting = []
            print(f"  {done}/{len(missing)} fichiers, {total} images refaites", flush=True)
        src.mkdir()
        paths = {k: p for k, p, _ in missing}
        for at in range(0, len(missing), 4):
            part = missing[at:at + 4]
            for key, ids, note in pool.map(extract, [(k, str(p), d, str(src)) for k, p, d in part]):
                done += 1; total += len(ids)
                if note:
                    notes.append(f"  {paths[key].name} : {note}")
                if ids:
                    waiting.append((key, str(paths[key]), ids))
                else:
                    Path(cache, key + ".none").touch()
            if sum(len(w[2]) for w in waiting) >= BATCH:
                flush()
        flush()
    print("\n".join(notes)) if notes else None


def clone(src, dst):
    """Copie sans place disque en plus sur Mac (clone APFS), copie normale ailleurs. Remplace dst d'un coup."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".hdtmp")
    if subprocess.run(["cp", "-c", str(src), str(tmp)], capture_output=True).returncode:
        shutil.copyfile(src, tmp)
    tmp.replace(dst)


def targets(client):
    for pattern in SOURCES:
        yield from sorted(client.glob(pattern))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--client", type=Path, default=ROOT / "client")
    ap.add_argument("--tool", type=Path, default=ROOT / "tools/realesrgan/realesrgan-ncnn-vulkan")
    ap.add_argument("--cache", type=Path, default=ROOT / "build/hd-cache")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--restore", action="store_true")
    a = ap.parse_args()
    if not (a.client / "loader.swf").exists():
        sys.exit(f"ERREUR : client introuvable : {a.client}")

    if a.restore:
        n = 0
        for backup in sorted((a.client / BACKUP).rglob("*.swf")):
            rel = backup.relative_to(a.client / BACKUP)
            for path in (a.client / rel, a.client / FPS_BACKUP / rel):
                if path.exists() and is_hd(path.read_bytes()):
                    clone(backup, path)
                    n += 1
        print(f"Full HD : {n} fichiers remis d'origine")
        return 0
    if a.check:
        n = sum(is_hd(p.read_bytes()) for p in targets(a.client))
        print(f"Full HD : {n} fichiers")
        return 0

    code = Path(__file__).read_bytes()
    todo = []                                       # (rel, source, clé)
    for path in targets(a.client):
        rel = path.relative_to(a.client)
        source = a.client / FPS_BACKUP / rel
        source = source if source.exists() else path
        raw = source.read_bytes()
        if not is_hd(raw):
            todo.append((rel, source, hashlib.sha256(code + str(rel).encode() + raw).hexdigest()[:24]))
    missing = [(k, s, rel.parts[1] in ("gfx", "maps")) for rel, s, k in todo
               if not any((a.cache / f"{k}{x}").exists() for x in (".swf", ".none"))]
    if missing:
        try:
            import numpy, PIL  # noqa: F401,E401
        except ImportError:
            print("Full HD ignoré : numpy ou Pillow absent (pip3 install --user numpy pillow)")
            return 0
        if not a.tool.exists():
            print("Full HD ignoré : outil absent (./scripts/install-upscaler.sh, 52 Mo)")
            return 0
        compute(missing, a.tool, a.cache)
    n = 0
    for rel, source, key in todo:
        new = a.cache / f"{key}.swf"
        if not new.exists():
            continue
        if rel.parts[0] == "clips":                 # core.swf : original déjà dans build/client-orig/
            clone(source, a.client / BACKUP / rel)
        clone(new, source)
        if source != a.client / rel:
            clone(new, a.client / rel)
        n += 1
    print(f"Full HD : {n} fichiers passés en Full HD, les autres déjà faits ou sans image à refaire")
    return 0


if __name__ == "__main__":
    sys.exit(main())
