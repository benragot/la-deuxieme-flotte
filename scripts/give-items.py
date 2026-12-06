#!/usr/bin/env python3
"""Ajoute des objets sans effet (clefs, ressources…) dans l'inventaire d'un personnage existant.

Rejouable : pour chaque modèle, la pile de l'inventaire (POSITION -1, sans effet) est portée à AU MOINS
--quantity ; une pile déjà plus grosse n'est pas réduite, rien n'est jamais supprimé. Refuse de tourner si le
serveur de jeu écoute (port 5555) : Araknemu garde les personnages en mémoire et écraserait la base.
Seuls les modèles sans effet sont acceptés (un objet à effets demanderait des jets, cf. create-character.py).

Exemples :
  python3 -I scripts/give-items.py --type 84 --quantity 20            # 20 de chaque clef de donjon à The Lynx
  python3 -I scripts/give-items.py --items 1568,1569 --name Agygu --dry-run
  python3 -I scripts/give-items.py --kamas 50000 --name Bug-Testeur  # kamas portés à au moins 50 000
"""
import argparse
import os
import socket
import subprocess
import sys

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from dofusbot.flavor import active_db  # noqa: E402

DB = active_db()  # base du jeu actif (araknemu_clean pour « dofus »)
INVENTORY_POSITION = -1
MAX_QUANTITY = 32767  # PLAYER_ITEM.QUANTITY smallint


def query(sql: str) -> list[list[str]]:
    out = subprocess.run(["mariadb", "--default-character-set=utf8mb4", "-N", "-B", "--raw", DB, "-e", sql],
                         check=True, capture_output=True, text=True).stdout
    return [line.split("\t") for line in out.splitlines() if line]


def sql_str(value) -> str:
    return "'" + str(value).replace("\\", "\\\\").replace("'", "\\'") + "'"


def fixed_effects(effects: str) -> str:
    """Effets d'un modèle (`id#min#max#0#dés`, hexadécimal) -> effets d'un objet : jet maximal, valeurs fixes."""
    out = []
    for e in filter(None, effects.split(",")):
        f = e.split("#")
        if len(f) >= 3 and f[2] not in ("", "0"):
            f = [f[0], f[2], "0", "0", f"0d0+{int(f[2], 16)}"]
        out.append("#".join(f))
    return ",".join(out)


def server_running() -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", int(os.environ.get("GAME_PORT", "5555")))) == 0  # instance de test : GAME_PORT=15555


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--name", default="The Lynx", help="personnage (défaut : The Lynx)")
    sel = ap.add_mutually_exclusive_group()
    sel.add_argument("--type", type=int, help="tous les modèles de ce type d'objet (84 = clefs de donjon)")
    sel.add_argument("--items", help="IDs de modèles séparés par des virgules")
    ap.add_argument("--quantity", type=int, default=20)
    ap.add_argument("--kamas", type=int, help="kamas portés à au moins cette valeur (jamais réduits)")
    ap.add_argument("--with-effects", action="store_true",
                    help="accepte aussi les modèles à effets (consommables, équipements) : jet maximal de chaque effet")
    ap.add_argument("--dry-run", action="store_true", help="affiche le SQL sans l'exécuter")
    args = ap.parse_args()
    if args.type is None and args.items is None and args.kamas is None:
        ap.error("--type, --items ou --kamas requis")
    if not 1 <= args.quantity <= MAX_QUANTITY:
        sys.exit(f"--quantity doit être entre 1 et {MAX_QUANTITY}")

    rows = query(f"SELECT PLAYER_ID FROM PLAYER WHERE PLAYER_NAME = {sql_str(args.name)}")
    if len(rows) != 1:
        sys.exit(f"Personnage introuvable ou ambigu : {args.name}")
    pid = int(rows[0][0])

    if args.type is None and args.items is None:
        templates = []
    elif args.type is not None:
        where = f"ITEM_TYPE = {args.type}"
    else:
        ids = [int(x) for x in args.items.split(",") if x.strip()]
        where = f"ITEM_TEMPLATE_ID IN ({','.join(map(str, ids))})"
    if args.type is not None or args.items is not None:
        templates = query(f"SELECT ITEM_TEMPLATE_ID, ITEM_NAME, ITEM_EFFECTS FROM ITEM_TEMPLATE WHERE {where} "
                          "ORDER BY ITEM_TEMPLATE_ID")
    if (args.type is not None or args.items is not None) and not templates:
        sys.exit("Aucun modèle d'objet correspondant")
    if args.with_effects:
        templates = [(t[0], t[1], fixed_effects(t[2])) for t in templates]
    else:
        for t in templates:
            if t[2]:
                print(f"ignoré (modèle à effets, voir --with-effects) : {t[0]} {t[1]}")
        templates = [t for t in templates if not t[2]]

    stacks = {(int(tid), eff or ""): (int(entry), int(qty)) for entry, tid, qty, eff in query(
        "SELECT ITEM_ENTRY_ID, ITEM_TEMPLATE_ID, QUANTITY, IFNULL(ITEM_EFFECTS, '') FROM PLAYER_ITEM "
        f"WHERE PLAYER_ID = {pid} AND POSITION = {INVENTORY_POSITION}")}
    next_entry = int(query(f"SELECT COALESCE(MAX(ITEM_ENTRY_ID), 0) + 1 FROM PLAYER_ITEM WHERE PLAYER_ID = {pid}")[0][0])

    sql = ["START TRANSACTION;"]
    added, raised, kept = 0, 0, 0
    for tid, name, effects in templates:
        tid = int(tid)
        if (tid, effects) in stacks:
            entry, qty = stacks[(tid, effects)]
            if qty >= args.quantity:
                kept += 1
                continue
            sql.append(f"UPDATE PLAYER_ITEM SET QUANTITY = {args.quantity} "
                       f"WHERE PLAYER_ID = {pid} AND ITEM_ENTRY_ID = {entry};")
            raised += 1
        else:
            sql.append("INSERT INTO PLAYER_ITEM (PLAYER_ID, ITEM_ENTRY_ID, ITEM_TEMPLATE_ID, ITEM_EFFECTS, QUANTITY, "
                       f"POSITION) VALUES ({pid}, {next_entry}, {tid}, {sql_str(effects)}, {args.quantity}, {INVENTORY_POSITION});")
            next_entry += 1
            added += 1
    if args.kamas is not None:
        sql.append(f"UPDATE PLAYER SET PLAYER_KAMAS = GREATEST(IFNULL(PLAYER_KAMAS, 0), {max(0, args.kamas)}) "
                   f"WHERE PLAYER_ID = {pid};")
    sql.append("COMMIT;")
    script = "\n".join(sql) + "\n"

    if args.dry_run:
        print(script)
        return 0
    if server_running():
        sys.exit(f"Le serveur de jeu tourne (port {os.environ.get('GAME_PORT', '5555')}) : make stop d'abord.")
    subprocess.run(["mariadb", "--default-character-set=utf8mb4", DB], input=script, text=True, check=True)
    print(f"OK : {args.name} — {added} piles créées, {raised} complétées, {kept} déjà >= {args.quantity} "
          f"({len(templates)} modèles, {args.quantity} de chaque)"
          + (f", kamas >= {args.kamas}." if args.kamas is not None else "."))
    return 0


if __name__ == "__main__":
    sys.exit(main())
