#!/usr/bin/env python3
"""Remplace l'inventaire d'un personnage de test TemporiX par des objets rayonnants : un exemplaire de chaque Dofus et de chaque
équipement de niveau >= --min-level de la réserve de butin (EQUIPMENT_DROP_FAMILY : connus du client, non éthérés).

Tout le reste est effacé, équipement porté compris, sauf le Bouclier de l'Infini (effet 2001, son rang) et le familier porté.
Sauvegarde d'abord les objets dans build/backup/ : `mariadb <base> < fichier` (serveur arrêté) remet l'ancien inventaire.
Serveur ARRÊTÉ (il garde les personnages en mémoire). Rejouable.

  FLAVOR=temporix python3 -I scripts/radiant-items.py --name Temporix-Test [--min-level 101] [--dry-run]
"""
import argparse
import importlib.util
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from dofusbot.db import DB, query, server_running, sql_str  # noqa: E402

spec = importlib.util.spec_from_file_location("create_character", HERE / "create-character.py")
cc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cc)
DAMAGE = {82, *range(85, 90), *range(91, 101), 144}  # EffectsUtils#isDamageEffect
SPECIAL_BONUSES = {158, 174, 176}  # RadiantItemFactory#SPECIAL_BONUSES : pods, initiative, prospection
RADIANT, RANK = "7d0#0#0#0#0d0+0", "7d1#"


def radiant(template, rules):
    """Équivalent Python de RadiantItemFactory#create."""
    def boost(n):
        return (n * 3 + 1) // 2
    weapon, charac, special = cc.maximize_effects(template, rules)
    for e in weapon:
        if e[0] in DAMAGE:
            e[1], e[2] = boost(e[1]), boost(e[2])
            e[4] = f"1d{max(e[2] - e[1], 0) + 1}+{e[1] - 1}"
    for e in charac:
        if e[0] not in rules[1]:
            e[1] = boost(e[1])
    for e in special:
        if e[0] in SPECIAL_BONUSES:
            e[1] = boost(e[1])
            e[4] = f"0d0+{e[1]}"
    return ",".join(filter(None, (cc.serialize(weapon + charac + special), RADIANT)))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--name", required=True, help="personnage")
    ap.add_argument("--min-level", type=int, default=101)
    ap.add_argument("--dry-run", action="store_true", help="compte les objets sans rien écrire")
    args = ap.parse_args()
    if not args.dry_run and server_running():
        sys.exit("Le serveur de jeu tourne : make stop d'abord.")
    ids = query(f"SELECT PLAYER_ID FROM PLAYER WHERE PLAYER_NAME = {sql_str(args.name)}")
    if len(ids) != 1:
        sys.exit(f"{len(ids)} personnage(s) nommé(s) « {args.name} » dans {DB} (1 attendu)")
    pid = ids[0][0]
    rules = cc.load_effect_rules()
    items = query("SELECT ITEM_TEMPLATE_ID, ITEM_EFFECTS FROM ITEM_TEMPLATE JOIN ITEM_TYPE ON TYPE_ID = ITEM_TYPE "
                  f"WHERE SUPER_TYPE = {cc.DOFUS_SUPER_TYPE} OR (SUPER_TYPE IN {cc.EQUIPMENT_SUPER_TYPES} AND ITEM_LEVEL >= {args.min_level} "
                  "AND ITEM_TEMPLATE_ID IN (SELECT ITEM_TEMPLATE_ID FROM EQUIPMENT_DROP_FAMILY)) ORDER BY SUPER_TYPE, ITEM_LEVEL, ITEM_TEMPLATE_ID")
    kept = query("SELECT ITEM_ENTRY_ID, ITEM_NAME FROM PLAYER_ITEM JOIN ITEM_TEMPLATE USING (ITEM_TEMPLATE_ID) JOIN ITEM_TYPE ON TYPE_ID = ITEM_TYPE "
                 f"WHERE PLAYER_ID = {pid} AND (PLAYER_ITEM.ITEM_EFFECTS LIKE '%{RANK}%' OR (SUPER_TYPE = {cc.PET_SUPER_TYPE} AND POSITION >= 0))")
    total = int(query(f"SELECT COUNT(*) FROM PLAYER_ITEM WHERE PLAYER_ID = {pid}")[0][0])
    entry = max((int(k[0]) for k in kept), default=0)
    rows = ",\n".join(f"({pid}, {entry + n}, {tid}, {sql_str(radiant(effects, rules))}, 1, -1)"
                      for n, (tid, effects) in enumerate(items, start=1))
    summary = f"{total - len(kept)} objets retirés, {len(items)} rayonnants ajoutés, gardés : {', '.join(k[1] for k in kept) or 'aucun'} ({args.name}, {DB})"
    if args.dry_run:
        print(f"À faire : {summary}")
        return

    backup = HERE.parent / f"build/backup/{DB}-{args.name}-objets-{datetime.now():%Y%m%d-%H%M%S}.sql"
    backup.parent.mkdir(parents=True, exist_ok=True)
    dump = subprocess.run(["mariadb-dump", "--default-character-set=utf8mb4", "--no-create-info", "--skip-triggers", "--single-transaction",
                           f"--where=PLAYER_ID = {pid}", DB, "PLAYER_ITEM"], capture_output=True, text=True, check=True).stdout
    backup.write_text(f"{dump.splitlines()[0]}\nDELETE FROM PLAYER_ITEM WHERE PLAYER_ID = {pid};\n" + "\n".join(dump.splitlines()[1:]) + "\n")
    subprocess.run(["mariadb", "--default-character-set=utf8mb4", DB], text=True, check=True, input=(
        "START TRANSACTION;\n"
        f"DELETE FROM PLAYER_ITEM WHERE PLAYER_ID = {pid} AND ITEM_ENTRY_ID NOT IN ({','.join([k[0] for k in kept] or ['0'])});\n"
        f"INSERT INTO PLAYER_ITEM (PLAYER_ID, ITEM_ENTRY_ID, ITEM_TEMPLATE_ID, ITEM_EFFECTS, QUANTITY, POSITION) VALUES\n{rows};\nCOMMIT;\n"))
    print(f"OK : {summary}\nAncien inventaire : {backup}")


if __name__ == "__main__":
    main()
