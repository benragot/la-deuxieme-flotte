#!/usr/bin/env python3
"""Génère `mods/client/as2/58-item-ranges-data.as` : plages des effets des équipements d'origine (mod MOD_ITEM_RANGES).

Le client 1.29.1 ne connaît pas les jets possibles d'un objet (« 11 à 35 Intelligence ») : seuls les modèles du
serveur (ITEM_TEMPLATE) les portent. Commun à tous les jeux ; les objets propres à un jeu gardent leur champ « lr »,
prioritaire (scripts/build_flavor.py). À relancer après une conversion qui change les objets, puis `make patch-client`.
Usage : python3 -I scripts/gen-item-ranges-as.py [--seed build/seed-araknemu.sql] [--check]
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "mods" / "client" / "as2" / "58-item-ranges-data.as"
ROW = re.compile(r"^\((\d+), (\d+), '(?:[^'\\]|\\.|'')*', \d+, '([0-9a-fA-F#,d+\-]*)',")
# émote, texte, sort modifié (281-294 : le 1er paramètre est le sort) : pas une caractéristique (comme tout effet >= 600 :
# sort appris, vie d'un familier, état…)
SKIP = {10, 146, *range(281, 295)}
# Types portables : gardés même sans jet variable, pour afficher « (fixe) » (mêmes super-types que 58-item-ranges.as)
EQUIPMENT = {*range(1, 12), *range(16, 24), 81, 82, 102, 114}
CHUNK = 30000  # une chaîne AS2 (table de constantes d'un DoAction : 65535 octets au plus)


def ranges(effects):
    out = []
    for e in filter(None, effects.split(",")):
        parts = e.split("#")
        eid = int(parts[0], 16)
        if eid >= 600 or eid in SKIP:
            continue  # laissé à l'affichage natif de l'exemplaire
        lo, hi = int(parts[1] or "0", 16), int(parts[2] or "0", 16)
        out.append((eid, lo, hi if hi > lo else 0))
    return out


def load(seed):
    items, inside = {}, False
    with seed.open(encoding="utf-8") as f:
        for line in f:
            if line.startswith("INSERT INTO"):
                inside = line.startswith("INSERT INTO `ITEM_TEMPLATE` ")
            elif inside and (m := ROW.match(line)):
                r = ranges(m.group(3))
                if any(hi for _, _, hi in r) or (r and int(m.group(2)) in EQUIPMENT):  # sinon l'affichage natif suffit
                    items[int(m.group(1))] = r
    return items


def render(items):
    chunks, cur = [], "|"
    for iid in sorted(items):
        entry = f"{iid}:" + ";".join(f"{e},{lo},{hi}" if hi else f"{e},{lo}" for e, lo, hi in items[iid]) + "|"
        if len(cur) + len(entry) > CHUNK:
            chunks.append(cur)
            cur = "|"
        cur += entry
    chunks.append(cur)
    return chunks


def source(chunk, n, total):
    return "\n".join([
        "// @flag MOD_ITEM_RANGES",
        "// @data",
        f"// GÉNÉRÉ par scripts/gen-item-ranges-as.py ({n}/{total}) : ne pas modifier à la main.",
        "// « |objet:effet,min,max;effet,valeur|… », lu à l'ouverture d'un objet par 58-item-ranges.as",
        "if (_global.LDDF.irData == undefined)",
        "{",
        "   _global.LDDF.irData = new Array();",
        "}",
        f'_global.LDDF.irData.push("{chunk}");',
    ]) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seed", type=Path, default=ROOT / "build" / "seed-araknemu.sql")
    ap.add_argument("--check", action="store_true", help="échoue si les fichiers générés ne sont pas à jour")
    args = ap.parse_args()
    items = load(args.seed)
    if len(items) < 3000:
        sys.exit(f"ÉCHEC : {len(items)} objets lus dans {args.seed} (format du seed changé ?)")
    chunks = render(items)
    files = {OUT.with_name(f"{OUT.stem}-{n:02d}.as"): source(c, n, len(chunks)) for n, c in enumerate(chunks, 1)}
    old = set(OUT.parent.glob(f"{OUT.stem}-*.as"))
    if args.check:
        stale = [p.name for p, t in files.items() if not p.exists() or p.read_text(encoding="utf-8") != t]
        stale += [p.name for p in old - set(files)]
        if stale:
            sys.exit("ÉCHEC : pas à jour : " + ", ".join(sorted(stale)))
        print(f"{len(items)} objets, {len(files)} fichiers : à jour")
        return
    for p in old - set(files):
        p.unlink()
    for p, t in files.items():
        p.write_text(t, encoding="utf-8")
    print(f"{len(items)} objets -> {len(files)} fichiers {OUT.stem}-NN.as")


if __name__ == "__main__":
    main()
