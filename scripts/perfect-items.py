#!/usr/bin/env python3
"""Met en jets parfaits les objets déjà portés par un personnage (inventaire et équipés).

Chaque caractéristique tirée au hasard passe à la meilleure valeur du modèle (bonus au maximum, malus au minimum).
Jamais de baisse, jamais d'ajout ni de retrait : un bonus ajouté (+1 PA) reste, les dégâts d'arme gardent leur plage
(elle est retirée à chaque coup), un objet rayonnant ou le Bouclier de l'Infini (effets 2000, 2001) n'est pas touché.
Serveur ARRÊTÉ (il garde les personnages en mémoire). Rejouable. Jeu actif, ou FLAVOR=temporix.

  python3 -I scripts/perfect-items.py --name Temporix-Test [--dry-run]
"""
import argparse
import importlib.util
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from dofusbot.db import DB, query, server_running, sql_str  # noqa: E402

spec = importlib.util.spec_from_file_location("create_character", HERE / "create-character.py")
cc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cc)
KEEP = {2000, 2001}  # rayonnant (déjà parfait x1,5), rang du Bouclier de l'Infini


def perfect(current, template, rules):
    """Effets de l'exemplaire avec les meilleurs jets du modèle."""
    by_id, negative, charac_ids, handlers = rules
    best = {}  # effet -> meilleures valeurs, dans l'ordre du modèle
    for raw in filter(None, template.split(",")):
        eid, lo, hi = (int(p or "0", 16) for p in raw.split("#")[:3])
        etype = by_id.get(eid, ("", ""))[1]
        if hi <= lo or not ((etype == "CHARACTERISTIC" and eid in charac_ids)
                            or handlers.get(eid) in ("AddSpecialEffect", "SubSpecialEffect")):
            continue
        malus = eid in negative or handlers.get(eid) == "SubSpecialEffect"
        best.setdefault(eid, []).append((malus, lo if malus else hi))
    entries = current.split(",") if current else []
    if any(int(e.split("#")[0], 16) in KEEP for e in entries):
        return current
    out = []
    for e in entries:
        parts = e.split("#")
        eid = int(parts[0], 16)
        if best.get(eid):
            malus, target = best[eid].pop(0)
            value = int(parts[1] or "0", 16)
            value = min(value, target) if malus else max(value, target)
            parts[1], parts[4] = f"{value:x}", f"0d0+{value}"
        out.append("#".join(parts))
    return ",".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--name", required=True, help="personnage")
    ap.add_argument("--dry-run", action="store_true", help="affiche les changements sans les écrire")
    args = ap.parse_args()
    if not args.dry_run and server_running():
        sys.exit("Le serveur de jeu tourne : make stop d'abord.")
    ids = query(f"SELECT PLAYER_ID FROM PLAYER WHERE PLAYER_NAME = {sql_str(args.name)}")
    if len(ids) != 1:
        sys.exit(f"{len(ids)} personnage(s) nommé(s) « {args.name} » dans {DB} (1 attendu)")
    pid = ids[0][0]
    rules = cc.load_effect_rules()
    rows = query("SELECT I.ITEM_ENTRY_ID, T.ITEM_NAME, I.ITEM_EFFECTS, T.ITEM_EFFECTS FROM PLAYER_ITEM I "
                 f"JOIN ITEM_TEMPLATE T ON T.ITEM_TEMPLATE_ID = I.ITEM_TEMPLATE_ID WHERE I.PLAYER_ID = {pid}")
    sql = []
    for entry, name, current, template in rows:
        new = perfect(current, template, rules)
        if new != current:
            print(f"  {name}")
            sql.append(f"UPDATE PLAYER_ITEM SET ITEM_EFFECTS = {sql_str(new)} WHERE PLAYER_ID = {pid} AND ITEM_ENTRY_ID = {entry};")
    if sql and not args.dry_run:
        subprocess.run(["mariadb", "--default-character-set=utf8mb4", DB],
                       input="START TRANSACTION;\n" + "\n".join(sql) + "\nCOMMIT;\n", text=True, check=True)
    print(f"{'À faire' if args.dry_run else 'OK'} : {len(sql)} objets passés en jets parfaits sur {len(rows)} ({args.name}, {DB})")


if __name__ == "__main__":
    main()
