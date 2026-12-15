#!/usr/bin/env python3
"""Applique une potion de forgemagie élémentaire aux armes d'un personnage, comme dans Dofus 1.29.

Chaque ligne de dégâts neutres (effet 100) passe dans l'élément de la potion, min et max ramenés au coefficient
de la potion (formule StarLoco JobAction : niveau 1 -> 50 %, 25 -> 68 %, 50 -> 85 %, minimum 1).
Les potions ne sont pas consommées (Araknemu n'a pas la forgemagie). Serveur ARRÊTÉ. Rejouable : une arme sans
dégâts neutres n'est plus touchée. Jeu actif, ou FLAVOR=temporix.

  python3 -I scripts/elemental-potion.py --name Temporix-Test --potion ouragan --item "Dagues Lassay" [--item …] [--dry-run]
"""
import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dofusbot.db import DB, query, server_running, sql_str  # noqa: E402

# potion -> (effet de dégâts, coefficient %) ; ids StarLoco 1333…1348
POTIONS = {
    "etincelle": (99, 50), "flambee": (99, 68), "incendie": (99, 85),
    "goutte": (96, 50), "averse": (96, 68), "tsunami": (96, 85),
    "courant-d-air": (98, 50), "rafale": (98, 68), "ouragan": (98, 85),
    "eboulement": (97, 50), "secousse": (97, 68), "seisme": (97, 85),
}


def convert(effects, element, coef):
    out = []
    for e in effects.split(","):
        parts = e.split("#")
        if int(parts[0], 16) == 100:
            lo = max(int(parts[1], 16) * coef // 100, 1)
            hi = max(int(parts[2] or "0", 16) * coef // 100, lo)
            parts[:3] = [f"{element:x}", f"{lo:x}", f"{hi:x}"]
            parts[4] = f"1d{hi - lo + 1}+{lo - 1}"
        out.append("#".join(parts))
    return ",".join(out)


assert convert("64#c#14#0#1d9+11,7d#1#0#0#0d0+1", 98, 85) == "62#a#11#0#1d8+9,7d#1#0#0#0d0+1"
assert convert("64#2#1e#0#1d29+1", 98, 85) == "62#1#19#0#1d25+0"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--name", required=True, help="personnage")
    ap.add_argument("--potion", required=True, choices=POTIONS)
    ap.add_argument("--item", action="append", required=True, help="nom exact de l'arme (répétable)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if not args.dry_run and server_running():
        sys.exit("Le serveur de jeu tourne : make stop d'abord.")
    ids = query(f"SELECT PLAYER_ID FROM PLAYER WHERE PLAYER_NAME = {sql_str(args.name)}")
    if len(ids) != 1:
        sys.exit(f"{len(ids)} personnage(s) nommé(s) « {args.name} » dans {DB} (1 attendu)")
    pid = ids[0][0]
    element, coef = POTIONS[args.potion]
    names = ",".join(sql_str(n) for n in args.item)
    rows = query("SELECT I.ITEM_ENTRY_ID, T.ITEM_NAME, I.ITEM_EFFECTS FROM PLAYER_ITEM I JOIN ITEM_TEMPLATE T "
                 f"ON T.ITEM_TEMPLATE_ID = I.ITEM_TEMPLATE_ID WHERE I.PLAYER_ID = {pid} AND T.ITEM_NAME IN ({names})")
    missing = set(args.item) - {r[1] for r in rows}
    if missing:
        sys.exit(f"Introuvable chez {args.name} : {', '.join(sorted(missing))}")
    sql = []
    for entry, name, current in rows:
        new = convert(current, element, coef)
        print(f"  {name} : {'déjà sans dégâts neutres' if new == current else new}")
        if new != current:
            sql.append(f"UPDATE PLAYER_ITEM SET ITEM_EFFECTS = {sql_str(new)} WHERE PLAYER_ID = {pid} AND ITEM_ENTRY_ID = {entry};")
    if sql and not args.dry_run:
        subprocess.run(["mariadb", "--default-character-set=utf8mb4", DB],
                       input="START TRANSACTION;\n" + "\n".join(sql) + "\nCOMMIT;\n", text=True, check=True)
    print(f"{'À faire' if args.dry_run else 'OK'} : potion {args.potion} sur {len(sql)} arme(s) ({args.name}, {DB})")


if __name__ == "__main__":
    main()
