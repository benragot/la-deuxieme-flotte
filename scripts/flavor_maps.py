#!/usr/bin/env python3
"""Cartes d'une flavor : miroir gauche-droite des cartes recyclées, décor remplacé, fichiers de carte du client.

Bibliothèque (utilisée par scripts/build_flavor.py) :
  - format d'une case du client 1.29 (ank.battlefield.utils.Compressor, 10 caractères base 64) ;
  - miroir d'une carte : cases, pentes, rotations et retournements des calques, placements de combat, directions ;
  - remplacement d'éléments de décor (calques objets 1 et 2) par d'autres images du client.

Outil (appelé par scripts/patch-client.sh, sans base de données) :
  python3 -I scripts/flavor_maps.py --flavor flotte --client build/clients/flotte [--check]
  Lit les cartes transformées dans flavors/<jeu>/sql/100-*.sql (lignes « UPDATE maps SET mapData = … »
  générées par build_flavor.py) et écrit pour chacune `data/maps/<id>_<date>.swf` dans le client : même en-tête
  que le fichier d'origine (`<id>_<date>X.swf` : fond, musique, ambiance…), mapData en clair. Le serveur envoie
  alors une clé vide (`GDM|id|date|`) et le client charge le fichier sans « X », non chiffré.
  Le fond d'une carte (image `backgroundNum`) ne peut pas être retourné ici : le mod client des textes de la
  flavor (70-flavor-texts.as) le retourne à l'affichage pour les cartes en miroir.
"""
from __future__ import annotations

import argparse
import re
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
H = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_"
HI = {ch: i for i, ch in enumerate(H)}


def decode_cell(s: str) -> dict:
    h = [HI[ch] for ch in s]
    return {
        "active": (h[0] & 32) >> 5, "los": h[0] & 1, "grot": (h[1] & 48) >> 4, "glvl": h[1] & 15,
        "mov": (h[2] & 56) >> 3, "gnum": ((h[0] & 24) << 6) + ((h[2] & 7) << 6) + h[3],
        "slope": (h[4] & 60) >> 2, "gflip": (h[4] & 2) >> 1,
        "o1": ((h[0] & 4) << 11) + ((h[4] & 1) << 12) + (h[5] << 6) + h[6],
        "o1rot": (h[7] & 48) >> 4, "o1flip": (h[7] & 8) >> 3, "o2flip": (h[7] & 4) >> 2,
        "o2int": (h[7] & 2) >> 1, "o2": ((h[0] & 2) << 12) + ((h[7] & 1) << 12) + (h[8] << 6) + h[9],
    }


def encode_cell(c: dict) -> str:
    """Inverse exact de decode_cell (le bit 6 de h0 n'existe pas : 64 valeurs par caractère)."""
    h = [0] * 10
    h[0] = (c["active"] << 5) | c["los"] | ((c["gnum"] >> 6) & 24) | ((c["o1"] >> 11) & 4) | ((c["o2"] >> 12) & 2)
    h[1] = (c["grot"] << 4) | c["glvl"]
    h[2] = (c["mov"] << 3) | ((c["gnum"] >> 6) & 7)
    h[3] = c["gnum"] & 63
    h[4] = (c["slope"] << 2) | (c["gflip"] << 1) | ((c["o1"] >> 12) & 1)
    h[5] = (c["o1"] >> 6) & 63
    h[6] = c["o1"] & 63
    h[7] = (c["o1rot"] << 4) | (c["o1flip"] << 3) | (c["o2flip"] << 2) | (c["o2int"] << 1) | ((c["o2"] >> 12) & 1)
    h[8] = (c["o2"] >> 6) & 63
    h[9] = c["o2"] & 63
    return "".join(H[v] for v in h)


def mirror_cell(cell: int, width: int) -> int:
    """Case symétrique (axe vertical de l'écran) : lignes de `width` puis `width - 1` cases."""
    line, col = divmod(cell, 2 * width - 1)
    if col < width:
        return line * (2 * width - 1) + (width - 1 - col)
    return line * (2 * width - 1) + width + (width - 2 - (col - width))


# Pente du sol : 1 + coins relevés (bits O=1, N=2, E=4, S=8), déduit des hauteurs voisines sur toutes les
# cartes (ex. 4 = O+N : rampe qui monte vers le haut-gauche). Le miroir échange les coins O et E.
def mirror_slope(slope: int) -> int:
    if slope < 1:
        return slope
    bits = slope - 1
    return 1 + ((bits & 0b1010) | ((bits & 1) << 2) | ((bits & 4) >> 2))


def mirror_rot(rot: int) -> int:
    return (4 - rot) % 4


def pick(choices, cell: int):
    """Remplaçant déterministe (plusieurs choix possibles : varie selon la case)."""
    if isinstance(choices, list):
        return choices[(cell * 7919) % len(choices)]
    return choices


def transform_map(data: str, width: int, mirror: bool, decor: dict[int, object], block: bool = True,
                  keep: frozenset[int] = frozenset()) -> str:
    """mapData en clair -> mapData en miroir (si demandé) avec le décor remplacé (calques objets 1 et 2).

    Flash compose rotation puis échelle : miroir ∘ R(θ) ∘ S(sx) = R(-θ) ∘ S(-sx) -> rotation opposée et
    retournement inversé, pour le sol comme pour les objets.
    block : une case qui reçoit un objet de remplacement devient non praticable (mouvement 0, comme les cases
    d'objets du jeu) : sinon un personnage s'y arrête « dans » l'objet et se confond avec lui (vu en jeu le 1/12,
    statues Wabbit posées sur des cases praticables). Ligne de vue inchangée.
    keep : cases finales qui doivent rester praticables (passage, chemin que le blocage couperait) : l'objet
    d'origine y est retiré au lieu d'être remplacé (cf. build_flavor.py#island_layout).
    """
    n = len(data) // 10
    cells = [decode_cell(data[i * 10:i * 10 + 10]) for i in range(n)]
    out = [None] * n
    for i, c in enumerate(cells):
        c = dict(c)
        j = mirror_cell(i, width) if mirror else i
        for layer in ("o1", "o2"):
            if c[layer] in decor:
                if j in keep:
                    c[layer] = 0
                    if layer == "o2":
                        c["o2flip"] = c["o2int"] = 0
                    continue
                c[layer] = int(pick(decor[c[layer]], i))
                if layer == "o2":
                    c["o2int"] = 0  # le décor posé à la place d'un zaap, d'une fontaine… n'est pas cliquable
                if block:
                    c["mov"] = 0
        if mirror:
            if c["slope"] != 1:
                # Sol en pente : le client affiche l'image de la pente (gotoAndStop(slope)), sans rotation, puis
                # la retourne si gflip. L'image de la pente miroir est déjà le miroir de l'originale : changer
                # aussi gflip la retournerait une 2e fois (pente à l'envers, trous laissant voir le fond).
                c["slope"] = mirror_slope(c["slope"])
            elif c["gnum"]:
                c["grot"], c["gflip"] = mirror_rot(c["grot"]), 1 - c["gflip"]
            if c["o1"]:
                c["o1rot"], c["o1flip"] = mirror_rot(c["o1rot"]), 1 - c["o1flip"]
            if c["o2"]:
                c["o2flip"] = 1 - c["o2flip"]
        out[j] = encode_cell(c)
    return "".join(out)


# « Soleils » au sol (images des calques objets 1 et 2) : le joueur y lit « clique ici pour changer de carte ».
# 1030 et 4088 : soleil jaune ; 1029 : soleil rouge ; 745 : terrier avec un soleil dessiné dans l'image.
SUNS = frozenset({1030, 4088, 1029, 745})


def suns_of(data: str) -> list[int]:
    """Cases de la carte (mapData en clair) qui affichent un soleil (une case inactive n'est pas dessinée)."""
    cells = (decode_cell(data[i:i + 10]) for i in range(0, len(data), 10))
    return [i for i, c in enumerate(cells) if c["active"] and (c["o1"] in SUNS or c["o2"] in SUNS)]


def edit_suns(data: str, remove, add=()) -> str:
    """mapData sans les soleils des cases `remove`, avec un soleil jaune sur les cases `add` (mouvement inchangé)."""
    out = [data[i:i + 10] for i in range(0, len(data), 10)]
    for i in remove:
        c = decode_cell(out[i])
        if c["o1"] in SUNS:
            c["o1"] = c["o1rot"] = c["o1flip"] = 0
        if c["o2"] in SUNS:
            c["o2"] = c["o2flip"] = c["o2int"] = 0
        out[i] = encode_cell(c)
    for i in add:
        c = decode_cell(out[i])
        layer = "o1" if not c["o1"] else "o2"
        if c[layer]:
            raise ValueError(f"case {i} : pas de calque libre pour un soleil")
        c[layer] = 1030
        out[i] = encode_cell(c)
    return "".join(out)


def mirror_places(places: str, width: int) -> str:
    teams = []
    for team in places.split("|"):
        cells = [HI[team[k]] * 64 + HI[team[k + 1]] for k in range(0, len(team) - 1, 2)]
        teams.append("".join(H[m // 64] + H[m % 64] for m in (mirror_cell(c, width) for c in cells)))
    return "|".join(teams)


# --- fichiers de carte du client (SWF : variables posées par un DoAction) ---

def _tags(body: bytes, pos: int):
    while pos < len(body):
        code_len = struct.unpack_from("<H", body, pos)[0]
        code, length, hdr = code_len >> 6, code_len & 63, 2
        if length == 63:
            length, hdr = struct.unpack_from("<I", body, pos + 2)[0], 6
        yield code, body[pos + hdr:pos + hdr + length]
        pos += hdr + length
        if code == 0:
            return


def _tag(code: int, payload: bytes) -> bytes:
    if len(payload) < 63 and code != 12:
        return struct.pack("<H", (code << 6) | len(payload)) + payload
    return struct.pack("<HI", (code << 6) | 63, len(payload)) + payload


def _read_swf(path: Path) -> tuple[int, bytes, bytes]:
    raw = path.read_bytes()
    version = raw[3]
    body = zlib.decompress(raw[8:]) if raw[:3] == b"CWS" else raw[8:]
    nbits = body[0] >> 3
    rect_len = (5 + 4 * nbits + 7) // 8
    return version, body[:rect_len + 4], body[rect_len + 4:]  # (version, rect + cadence + images, tags)


def _push_values(payload: bytes, pool: list[str]) -> list:
    vals, p = [], 0
    while p < len(payload):
        t = payload[p]; p += 1
        if t == 0:
            e = payload.index(0, p); vals.append(payload[p:e].decode("utf-8")); p = e + 1
        elif t == 1:
            vals.append(struct.unpack_from("<f", payload, p)[0]); p += 4
        elif t in (2, 3):
            vals.append(None)
        elif t == 4:
            vals.append(("reg", payload[p])); p += 1
        elif t == 5:
            vals.append(bool(payload[p])); p += 1
        elif t == 6:
            hi, lo = struct.unpack_from("<II", payload, p); vals.append(struct.unpack("<d", struct.pack("<II", lo, hi))[0]); p += 8
        elif t == 7:
            vals.append(struct.unpack_from("<i", payload, p)[0]); p += 4
        elif t == 8:
            vals.append(pool[payload[p]]); p += 1
        elif t == 9:
            vals.append(pool[struct.unpack_from("<H", payload, p)[0]]); p += 2
        else:
            raise ValueError(f"type Push inconnu {t}")
    return vals


def map_swf_vars(path: Path) -> dict:
    """Variables d'un fichier de carte (id, width, height, backgroundNum, ambianceId, musicId, bOutdoor,
    capabilities, mapData) : suite Push nom, valeur / SetVariable du DoAction."""
    _, _, tags = _read_swf(path)
    out = {}
    for code, payload in _tags(tags, 0):
        if code != 12:
            continue
        pool, stack, p = [], [], 0
        while p < len(payload) and payload[p]:
            op = payload[p]; p += 1
            data = b""
            if op >= 0x80:
                ln = struct.unpack_from("<H", payload, p)[0]; data = payload[p + 2:p + 2 + ln]; p += 2 + ln
            if op == 0x88:
                cnt = struct.unpack_from("<H", data, 0)[0]
                pool = data[2:].split(b"\0")[:cnt]
                pool = [s.decode("utf-8") for s in pool]
            elif op == 0x96:
                stack += _push_values(data, pool)
            elif op == 0x1D and len(stack) >= 2:
                val, name = stack.pop(), stack.pop()
                if isinstance(name, str):
                    out[name] = val
                stack.clear()
            else:
                stack.clear()
    return out


def _as_push(value) -> bytes:
    if isinstance(value, bool):
        return b"\x05" + bytes([1 if value else 0])
    if isinstance(value, int):
        return b"\x07" + struct.pack("<i", value)
    if isinstance(value, float):
        hi_lo = struct.pack("<d", value)
        lo, hi = struct.unpack("<II", hi_lo)
        return b"\x06" + struct.pack("<II", hi, lo)
    return b"\x00" + str(value).encode("utf-8") + b"\0"


def write_map_swf(src: Path, dst: Path, map_data: str) -> None:
    """Fichier de carte en clair : variables du fichier d'origine, mapData remplacé (SWF compressé)."""
    version, head, _ = _read_swf(src)
    v = map_swf_vars(src)
    missing = {"id", "width", "height", "mapData"} - set(v)
    if missing:
        raise ValueError(f"{src.name} : variables absentes {sorted(missing)}")
    v["mapData"] = map_data
    actions = b""
    for name in ("id", "width", "height", "backgroundNum", "ambianceId", "musicId", "bOutdoor", "capabilities",
                 "mapData"):
        if name in v:
            push = _as_push(name) + _as_push(v[name])
            actions += b"\x96" + struct.pack("<H", len(push)) + push + b"\x1d"
    body = head + _tag(9, b"\0\0\0") + _tag(12, actions + b"\0") + _tag(1, b"") + _tag(0, b"")
    out = b"CWS" + bytes([version]) + struct.pack("<I", 8 + len(body)) + zlib.compress(body, 9)
    dst.write_bytes(out)


MAP_LINE = re.compile(r"^UPDATE maps SET mapData = '([^']*)'(?:.* MAP_X = (-?\d+), MAP_Y = (-?\d+))?.* WHERE id = (\d+);$")


def read_maps(sql_files) -> dict[int, tuple[str, tuple[int, int] | None]]:
    """Cartes écrites par build_flavor.py : {id: (mapData en clair, (x, y))} ; salles de donjon : pas de coordonnées."""
    out = {}
    for sql_file in sql_files:
        for line in sql_file.read_text(encoding="utf-8").splitlines():
            if m := MAP_LINE.match(line):
                out[int(m[4])] = (m[1], (int(m[2]), int(m[3])) if m[2] else None)
    return out


def flavor_maps(flavor: str) -> dict[int, tuple[str, tuple[int, int] | None]]:
    """Cartes transformées d'un jeu (lignes générées de ses calques SQL)."""
    return read_maps(sorted((ROOT / "flavors" / flavor / "sql").glob("100-*.sql")))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--flavor", required=True)
    ap.add_argument("--client", required=True, help="dossier du client du jeu (jamais client/ de Dofus)")
    ap.add_argument("--check", action="store_true", help="échoue si un fichier de carte manque ou diffère")
    args = ap.parse_args()
    maps = flavor_maps(args.flavor)
    if not maps:
        print(f"Cartes de la flavor {args.flavor} : aucune carte transformée")
        return 0
    mdir = Path(args.client) / "data" / "maps"
    if (Path(args.client).resolve() == (ROOT / "client").resolve()):
        sys.exit("ÉCHEC : refus d'écrire dans client/ (client du jeu dofus)")
    written = stale = 0
    for mid, (data, _) in sorted(maps.items()):
        srcs = sorted(mdir.glob(f"{mid}_*X.swf"))
        if len(srcs) != 1:
            sys.exit(f"ÉCHEC : carte {mid} : fichier d'origine introuvable ou ambigu dans {mdir} ({len(srcs)})")
        src = srcs[0]
        dst = src.with_name(src.name[:-5] + ".swf")
        tmp = dst.with_suffix(".tmp")
        write_map_swf(src, tmp, data)
        if dst.exists() and dst.read_bytes() == tmp.read_bytes():
            tmp.unlink()
            continue
        stale += 1
        if args.check:
            tmp.unlink()
        else:
            tmp.replace(dst)
            written += 1
    if args.check:
        print(f"Cartes de la flavor {args.flavor} : {len(maps)}, {stale} à réécrire")
        return 1 if stale else 0
    print(f"Cartes de la flavor {args.flavor} : {len(maps)} ({written} écrites, en clair, dans {mdir})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
