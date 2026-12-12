#!/usr/bin/env python3
"""Génère la réserve de drops de TemporiX : flavors/temporix/sql/020-equipment-drop.sql (table EQUIPMENT_DROP).

La réserve = équipements (types 1-11, 16-22, 81, 82), familiers (18) et Dofus (23) que le serveur peut donner en
fin de combat (`EquipmentDropProvider`). Le serveur ne lit pas le client : ce script croise
  * les données du client (`client/data/lang/swf/items_fr_*.swf`, dernier fichier trié) : objet connu, non éthéré ;
  * la base de jeu (ITEM_TEMPLATE, lecture seule via `mariadb`) : effets, conditions, type ;
  * le code du serveur (`Effect.java`, `EffectToCharacteristicMapping.java`, `EffectToSpecialMapping.java`) pour ne garder
    que des objets dont les effets sont gérés (sinon la création de l'objet échouerait).
Écartés : inconnus du client, éthérés, sans effet utile, effet non géré, réservés à l'administration
(condition `PX=` = niveau de MJ, nom contenant « (MJ) »), non équipables (condition `BI=`), armes sans fiche.
Le serveur revérifie chaque objet au démarrage (création, sérialisation, rechargement, version rayonnante).

Usage : python3 -I scripts/build_temporix_drops.py [--db araknemu_clean] [--client DIR] [--check] [--stats]
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import convert_starloco as cs  # noqa: E402

OUT = ROOT / "flavors/temporix/sql/020-equipment-drop.sql"
JAVA = ROOT / "server/src/main/java/fr/quatrevieux/araknemu"
TYPES = {*range(1, 12), 16, 17, 18, 19, 20, 21, 22, 23, 81, 82}
DOFUS = 23
WEAPON_TYPES = {2, 3, 4, 5, 6, 7, 8, 19, 20, 21, 22}
DEFAULT_CLIENT = Path("/Users/benjaminragot/la-deuxieme-flotte/client")


def effect_types() -> dict[int, tuple[str, str]]:
    src = (JAVA / "data/constant/Effect.java").read_text()
    return {int(i): (n, t) for n, i, t in re.findall(r"^\s*(\w+)\((\d+),\s*Type\.(\w+)\)", src, re.M)}


def mapped(file: str, pattern: str) -> set[str]:
    return set(re.findall(pattern, (JAVA / file).read_text()))


def load_client_items(client: Path) -> dict:
    files = sorted((client / "data/lang/swf").glob("items_fr_*.swf"), key=lambda p: int(p.stem.rsplit("_", 1)[1]))
    if not files:
        sys.exit(f"items_fr_*.swf introuvable dans {client}/data/lang/swf")
    return cs.swf_lang_globals(files[-1])["I"]["u"]


def load_db_items(db: str) -> list[list[str]]:
    out = subprocess.check_output(
        ["mariadb", db, "-N", "-B", "--default-character-set=latin1", "-e",
         "SELECT ITEM_TEMPLATE_ID, ITEM_TYPE, ITEM_NAME, ITEM_LEVEL, IFNULL(ITEM_EFFECTS,''), IFNULL(CONDITIONS,''), IFNULL(WEAPON_INFO,'') FROM ITEM_TEMPLATE ORDER BY ITEM_TEMPLATE_ID"]
    )
    return [line.split("\t") for line in out.decode("latin1").split("\n") if line]


def select(client_items: dict, rows: list[list[str]]) -> tuple[list[tuple[int, int, int]], Counter]:
    etypes = effect_types()
    char_ok = mapped("game/item/effect/mapping/EffectToCharacteristicMapping.java", r"set\(Effect\.(\w+),")
    special_ok = mapped("game/item/effect/mapping/EffectToSpecialMapping.java", r"handlers\.put\(Effect\.(\w+),")
    kept, why = [], Counter()
    for r in rows:
        iid, typ, name, level, effects, cond = int(r[0]), int(r[1]), r[2], int(r[3]), r[4], r[5]
        if typ not in TYPES:
            continue
        c = client_items.get(iid)
        if c is None:
            why["inconnu du client"] += 1
        elif c.get("et"):
            why["éthéré"] += 1
        elif "(MJ)" in name or "PX=" in cond or "PX>" in cond:
            why["administration"] += 1
        elif "BI=" in cond:
            why["non équipable"] += 1
        elif typ in WEAPON_TYPES and not re.fullmatch(r"(\d+;){6}\d+", r[6]):
            why["arme sans fiche"] += 1  # le serveur refuse de la créer (WeaponFactory#parseInfo)
        else:
            useful, broken = False, False
            for part in filter(None, effects.split(",")):
                eid = int(part.split("#")[0], 16)
                ename, etype = etypes.get(eid, ("?", "?"))
                if etype == "CHARACTERISTIC":
                    if ename in char_ok:
                        useful = True
                    else:
                        broken = True
                elif etype == "WEAPON":
                    useful = True
                elif etype == "SPECIAL" and ename in special_ok:
                    useful = True
                elif etype == "?":
                    broken = True
            if broken:
                why["effet non géré"] += 1
            elif not useful:
                why["sans effet"] += 1
            else:
                kept.append((iid, typ, level))
    return kept, why


def render(kept: list[tuple[int, int, int]]) -> str:
    lines = [
        "-- GÉNÉRÉ par scripts/build_temporix_drops.py : ne pas modifier à la main.",
        "-- Réserve des drops d'équipements, familiers et Dofus de TemporiX (voir docs/temporix-plan.md, morceau B).",
        "CREATE TABLE IF NOT EXISTS EQUIPMENT_DROP (ITEM_TEMPLATE_ID INT NOT NULL PRIMARY KEY);",
        "DELETE FROM EQUIPMENT_DROP;",
    ]
    ids = [k[0] for k in kept]
    for i in range(0, len(ids), 200):
        lines.append("INSERT INTO EQUIPMENT_DROP (ITEM_TEMPLATE_ID) VALUES " + ",".join(f"({x})" for x in ids[i:i + 200]) + ";")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="araknemu_clean")
    ap.add_argument("--client", type=Path, default=DEFAULT_CLIENT)
    ap.add_argument("--check", action="store_true", help="échoue si le fichier versionné diffère")
    ap.add_argument("--stats", action="store_true")
    a = ap.parse_args()
    kept, why = select(load_client_items(a.client), load_db_items(a.db))
    text = render(kept)
    by_type = Counter(t for _, t, _ in kept)
    print(f"réserve : {len(kept)} objets ; Dofus : {by_type[DOFUS]} ; écartés : {dict(why)}")
    print("par type :", dict(sorted(by_type.items())))
    if a.stats:
        lv = Counter((l // 20) * 20 for _, t, l in kept if t != DOFUS)
        print("par tranche de niveau :", dict(sorted(lv.items())))
    if a.check:
        if not OUT.exists() or OUT.read_text() != text:
            print("DIFFÉRENT de", OUT)
            return 1
        print("identique")
        return 0
    OUT.write_text(text)
    print("écrit", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
