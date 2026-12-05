#!/usr/bin/env python3
"""Crée (ou recrée) un personnage « de test » complet dans araknemu_clean.

Rejouable : si un personnage du même nom existe déjà sur le serveur, il est
supprimé (PLAYER + PLAYER_ITEM + PLAYER_SPELL + PLAYER_QUEST) puis recréé, dans une seule
transaction. Refuse de tourner si le serveur de jeu écoute (port 5555), car
Araknemu garde les personnages en mémoire et écraserait la base.

Préréglage par défaut (« The Lynx ») :
  - Sacrieur niveau 200, 101 dans chaque caractéristique (parchemins), 995 points
    de caractéristique et 0 point de sort ;
  - tous les Dofus, tous les familiers + tous les équipements de niveau > 100 connus du client, en jets parfaits
    (même règle que ItemService#create(..., maximize=true) d'Araknemu), chacun
    avec +1 PA en bonus (+1 PM pour les amulettes) ;
  - les 20 sorts de Sacrieur et les sorts spéciaux génériques au plus haut niveau permis par --level (6 dès le niveau 100) ;
  - position de départ : temple Kanojedo d'Amakna (--map/--cell).

Les objets sont dans l'inventaire (non équipés) : à l'humain de choisir.
Araknemu n'implémente pas les montures : aucune dragodinde n'est créée.

Usage : python3 -I scripts/create-character.py [--name "The Lynx"] [--account test]
"""
import argparse
import re
import os
import socket
import struct
import subprocess
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JAVA = ROOT / "server/src/main/java/fr/quatrevieux/araknemu"
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from dofusbot.flavor import active_db  # noqa: E402
from dofusbot.spells import parse_level  # noqa: E402

DB = active_db()  # base du jeu actif (araknemu_clean pour « dofus »)

RACE_SACRIEUR = 11
SCROLL_STAT = 101
# Characteristic.id() = ordinal + 8 : STRENGTH=10, VITALITY=11, WISDOM=12, LUCK=13, AGILITY=14, INTELLIGENCE=15
BASE_STATS = [10, 11, 12, 13, 14, 15]

# SUPER_TYPE (ITEM_TYPE) des équipements : amulette, arme, anneau, ceinture, botte, bouclier, coiffe, cape
EQUIPMENT_SUPER_TYPES = (1, 2, 3, 4, 5, 7, 10, 11)
DOFUS_SUPER_TYPE = 13
PET_SUPER_TYPE = 12  # familiers : tous niveaux ; exigent PetSlot + WearableFactory(PET) côté serveur
AMULET_TYPE = 1
EFFECT_AP = 111  # ADD_ACTION_POINTS
EFFECT_MP = 128  # ADD_MOVEMENT_POINTS

# Sorts spéciaux génériques (parchemins de sorts StarLoco `objectsactions` + maîtrises d'armes).
SPECIAL_SPELLS = [
    390, 391, 392, 393, 394, 395, 396, 397,  # Maîtrises : bâton, épée, arcs, marteaux, baguettes, dagues, pelles, haches
    370, 373,                                # Invocation d'Arakne, Invocation de Chaferfu
    364, 366,                                # Boomerang Perfide, Marteau de Moon
    350, 368, 369, 367,                      # Flamiche, Libération, Foudroiement, Cawotte
    413,                                     # Capture d'âmes
    421,                                     # Douleur Partagée (sort spécial Sacrieur)
    1911,                                    # Invocation de Dopeul Sacrieur (temple Kanojedo ; 1900 + id de classe)
]
SPELL_LEVEL = 6
# Temple Kanojedo d'Amakna : carte 534, case d'arrivée du trigger depuis la carte 32 (MAP_TRIGGER 32/312 -> 534,372).
KANOJEDO_MAP, KANOJEDO_CELL = 534, 372
DEFAULT_SPELL_POSITION = 63  # PlayerSpell.DEFAULT_POSITION (hors barre)


def sql_str(value):
    return "'" + str(value).replace("\\", "\\\\").replace("'", "\\'") + "'"


def query(sql):
    out = subprocess.run(
        ["mariadb", "--default-character-set=utf8mb4", "-N", "-B", "--raw", DB, "-e", sql],
        check=True, capture_output=True, text=True,
    ).stdout
    return [line.split("\t") for line in out.splitlines() if line]


def load_effect_rules():
    """Lit les règles de génération d'effets directement dans le code Java d'Araknemu."""
    effects = {}  # nom -> (id, type)
    for name, eid, etype in re.findall(r"(\w+)\((\d+),\s*Type\.(\w+)\)", (JAVA / "data/constant/Effect.java").read_text()):
        effects[name] = (int(eid), etype)
    by_id = {eid: (name, etype) for name, (eid, etype) in effects.items()}

    charac = (JAVA / "game/item/effect/mapping/EffectToCharacteristicMapping.java").read_text()
    negative = {effects[n][0] for n, m in re.findall(r"set\(Effect\.(\w+),\s*([+-]\d+)", charac) if int(m) < 0}
    charac_ids = {effects[n][0] for n in re.findall(r"set\(Effect\.(\w+),", charac)}

    special = (JAVA / "game/item/effect/mapping/EffectToSpecialMapping.java").read_text()
    handlers = {effects[n][0]: h for n, h in re.findall(r"handlers\.put\(Effect\.(\w+),\s*new (\w+)\(", special)}
    return by_id, negative, charac_ids, handlers


def maximize_effects(template_effects, rules):
    """Équivalent Python de WearableFactory/WeaponFactory avec maximize=true."""
    by_id, negative, charac_ids, handlers = rules
    weapon, charac, special = [], [], []
    for raw in filter(None, template_effects.split(",")):
        parts = raw.split("#")
        parts += [""] * (5 - len(parts))
        eid, emin, emax, extra = (int(p or "0", 16) for p in parts[:4])
        text = parts[4]
        if eid not in by_id:
            raise SystemExit(f"Effet inconnu d'Araknemu : {eid} ({raw})")
        etype = by_id[eid][1]
        if etype == "WEAPON":
            weapon.append([eid, emin, emax, extra, f"1d{emax - emin + 1}+{emin - 1}"])
        elif etype == "CHARACTERISTIC":
            if eid not in charac_ids:
                raise SystemExit(f"Effet caractéristique non mappé : {eid}")
            value = emin if eid in negative else max(emin, emax)
            charac.append([eid, value, 0, 0, None])
        elif etype == "SPECIAL":
            handler = handlers.get(eid)
            if handler == "AddSpecialEffect":
                value = max(emin, emax)
                special.append([eid, value, 0, extra, f"0d0+{value}"])
            elif handler == "SubSpecialEffect":
                special.append([eid, emin, 0, extra, f"0d0+{emin}"])
            else:
                special.append([eid, emin, emax, extra, text])
        # Type USE : ignoré par les fabriques d'équipement.
    return weapon, charac, special


def client_item_ids():
    """Prédicat « ITEM_TEMPLATE_ID connu du client » (data/lang/swf/items_fr_*.swf), ou None sans client.

    Le client 1.29.1 coupe la connexion à l'entrée d'un personnage qui porte un objet dont il
    ignore le modèle (objets StarLoco 1.39 postérieurs, ex. 11539+). Les ID apparaissent dans le
    bytecode AS comme ActionPush entier (0x07 + int32 LE) ou double (0x06 + float64 LE).
    """
    files = sorted((ROOT / "client/data/lang/swf").glob("items_fr_*.swf"))
    if not files:
        return None
    data = b""
    for path in files:
        raw = path.read_bytes()
        data += zlib.decompress(raw[8:]) if raw[:3] == b"CWS" else raw

    def known(template_id):
        return (b"\x07" + struct.pack("<i", template_id)) in data or \
               (b"\x06" + struct.pack("<d", float(template_id))) in data
    return known


def add_bonus(charac, effect_id):
    for entry in charac:
        if entry[0] == effect_id:
            entry[1] += 1
            return
    charac.append([effect_id, 1, 0, 0, None])


def serialize(entries):
    out = []
    for eid, a, b, c, text in entries:
        if text is None:  # CharacteristicEffect#toTemplate
            text = f"0d0+{a}"
        out.append(f"{eid:x}#{a:x}#{b:x}#{c:x}#{text}")
    return ",".join(out)


def server_running():
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", int(os.environ.get("GAME_PORT", "5555")))) == 0  # instance de test : GAME_PORT=15555


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", default="The Lynx")
    parser.add_argument("--account", default="test")
    parser.add_argument("--server-id", type=int, default=1)
    parser.add_argument("--level", type=int, default=200)
    parser.add_argument("--min-item-level", type=int, default=101)
    parser.add_argument("--race", type=int, default=RACE_SACRIEUR,
                        help="classe (1-12 ; défaut 11 = Sacrieur, 9 = Crâ) : sorts de classe + Dopeul 1900+classe")
    parser.add_argument("--sex", type=int, choices=(0, 1), default=0)
    parser.add_argument("--map", type=int, default=KANOJEDO_MAP, help="carte de départ (défaut : temple Kanojedo d'Amakna)")
    parser.add_argument("--cell", type=int, default=KANOJEDO_CELL, help="case de départ")
    parser.add_argument("--dry-run", action="store_true", help="affiche le SQL sans l'exécuter")
    parser.add_argument("--delete", action="store_true", help="supprime seulement le personnage (et ses objets/sorts)")
    parser.add_argument("--spells-only", action="store_true",
                        help="ajoute/remonte les sorts d'un personnage existant (garde objets, position et barre de sorts)")
    args = parser.parse_args()

    if not args.dry_run and server_running():
        sys.exit("Le serveur de jeu tourne (port 5555) : make stop d'abord.")

    if args.delete:
        name = sql_str(args.name)
        subprocess.run(["mariadb", "--default-character-set=utf8mb4", DB], text=True, check=True, input=(
            "START TRANSACTION;"
            f"SET @old := (SELECT PLAYER_ID FROM PLAYER WHERE PLAYER_NAME = {name} AND SERVER_ID = {args.server_id});"
            "DELETE FROM PLAYER_ITEM WHERE PLAYER_ID = @old;"
            "DELETE FROM PLAYER_SPELL WHERE PLAYER_ID = @old;"
            "DELETE FROM PLAYER_QUEST WHERE PLAYER_ID = @old;"
            "DELETE FROM PLAYER WHERE PLAYER_ID = @old;"
            "COMMIT;"
        ))
        print(f"OK : {args.name} supprimé (s'il existait).")
        return

    account = query(f"SELECT ACCOUNT_ID FROM ACCOUNT WHERE USERNAME = {sql_str(args.account)}")
    if not account:
        sys.exit(f"Compte introuvable : {args.account}")
    account_id = int(account[0][0])

    race = query(f"SELECT START_LIFE, PER_LEVEL_LIFE, RACE_SPELLS, MAP_ID, CELL_ID FROM PLAYER_RACE WHERE RACE_ID = {args.race}")[0]
    start_life, per_level_life = int(race[0]), int(race[1])
    race_spells = [int(s) for s in race[2].split("|")]
    # sorts spéciaux : « Douleur Partagée » (421) est propre au Sacrieur ; le Dopeul est 1900 + id de classe
    special_spells = [s for s in SPECIAL_SPELLS if s not in (421, 1911)]
    if args.race == RACE_SACRIEUR:
        special_spells.append(421)
    special_spells.append(1900 + args.race)
    map_id, cell_id = int(race[3]), int(race[4])
    xp = int(query(f"SELECT EXPERIENCE FROM PLAYER_XP WHERE PLAYER_LEVEL = {args.level}")[0][0])

    boost_points = (args.level - 1) * 5
    # CharacteristicsTransformer : identifiants et valeurs en base 32
    stats = "".join(f"{_b32(sid)}:{_b32(SCROLL_STAT)};" for sid in BASE_STATS)
    life = start_life + per_level_life * (args.level - 1) + SCROLL_STAT  # PV max hors équipement

    rules = load_effect_rules()
    items = query(
        "SELECT i.ITEM_TEMPLATE_ID, i.ITEM_TYPE, i.ITEM_EFFECTS, i.ITEM_NAME FROM ITEM_TEMPLATE i "
        "JOIN ITEM_TYPE t ON t.TYPE_ID = i.ITEM_TYPE "
        f"WHERE t.SUPER_TYPE IN ({DOFUS_SUPER_TYPE}, {PET_SUPER_TYPE}) "
        f"OR (t.SUPER_TYPE IN {EQUIPMENT_SUPER_TYPES} AND i.ITEM_LEVEL >= {args.min_item_level}) "
        "ORDER BY t.SUPER_TYPE, i.ITEM_LEVEL, i.ITEM_TEMPLATE_ID"
    )
    known = client_item_ids()
    if known is not None:
        skipped = [(tid, nm) for tid, _, _, nm in items if not known(int(tid))]
        items = [row for row in items if known(int(row[0]))]
        if skipped:
            print(f"Écartés (absents du client 1.29.1) : {', '.join(f'{nm} ({tid})' for tid, nm in skipped)}",
                  file=sys.stderr)
    else:
        print("Attention : client/ absent, objets non filtrés (risque de déconnexion du client).", file=sys.stderr)

    spells = query(
        "SELECT SPELL_ID, SPELL_LVL_1, SPELL_LVL_2, SPELL_LVL_3, SPELL_LVL_4, SPELL_LVL_5, SPELL_LVL_6 "
        f"FROM SPELL WHERE SPELL_ID IN ({','.join(map(str, race_spells + special_spells))})"
    )

    def max_spell_level(raws) -> int:
        """Plus haut niveau de sort permis au niveau du personnage (`min_player_level <= --level`, comme test-spell.py)."""
        best = 0
        for n, raw in enumerate(raws, start=1):
            parsed = parse_level(raw) if raw and raw != "NULL" else None
            if parsed and parsed.min_player_level <= args.level:
                best = n
        # sort dont tous les niveaux exigent plus que --level : niveau 1 (comportement d'avant)
        return best or int(any(raws[0:1]) and raws[0] != "NULL")

    spell_levels = {int(row[0]): max_spell_level(row[1:]) for row in spells}

    name = sql_str(args.name)

    def spell_rows(player_expr):
        rows = []
        for position, sid in enumerate(race_spells + special_spells, start=1):
            level = min(SPELL_LEVEL, spell_levels.get(sid, 0))
            if level < 1:
                sys.exit(f"Sort {sid} absent ou sans niveau dans SPELL")
            is_class = sid in race_spells
            pos = position if is_class and position <= 24 else DEFAULT_SPELL_POSITION
            rows.append(
                "INSERT INTO PLAYER_SPELL (PLAYER_ID, SPELL_ID, CLASS_SPELL, SPELL_LEVEL, SPELL_POSITION) "
                f"VALUES ({player_expr}, {sid}, {int(is_class)}, {level}, {pos}) "
                "ON DUPLICATE KEY UPDATE SPELL_LEVEL = VALUES(SPELL_LEVEL);"
            )
        return rows

    if args.spells_only:
        existing = query(f"SELECT PLAYER_ID FROM PLAYER WHERE PLAYER_NAME = {name} AND SERVER_ID = {args.server_id}")
        if not existing:
            sys.exit(f"Personnage introuvable : {args.name}")
        script = "\n".join(["START TRANSACTION;", *spell_rows(int(existing[0][0])), "COMMIT;"]) + "\n"
        if args.dry_run:
            print(script)
            return
        subprocess.run(["mariadb", "--default-character-set=utf8mb4", DB], input=script, text=True, check=True)
        print(f"OK : sorts de {args.name} mis à jour ({len(race_spells) + len(special_spells)} sorts).")
        return

    sql = [
        "START TRANSACTION;",
        f"SET @old := (SELECT PLAYER_ID FROM PLAYER WHERE PLAYER_NAME = {name} AND SERVER_ID = {args.server_id});",
        "DELETE FROM PLAYER_ITEM WHERE PLAYER_ID = @old;",
        "DELETE FROM PLAYER_SPELL WHERE PLAYER_ID = @old;",
        "DELETE FROM PLAYER_QUEST WHERE PLAYER_ID = @old;",
        "DELETE FROM PLAYER WHERE PLAYER_ID = @old;",
        "INSERT INTO PLAYER (ACCOUNT_ID, SERVER_ID, PLAYER_NAME, RACE, SEX, COLOR1, COLOR2, COLOR3, PLAYER_LEVEL, "
        "PLAYER_STATS, MAP_ID, CELL_ID, CHANNELS, BOOST_POINTS, SPELL_POINTS, LIFE_POINTS, PLAYER_EXPERIENCE, "
        "SAVED_MAP_ID, SAVED_CELL_ID, PLAYER_KAMAS) VALUES "
        f"({account_id}, {args.server_id}, {name}, {args.race}, {args.sex}, -1, -1, -1, {args.level}, "
        f"{sql_str(stats)}, {args.map}, {args.cell}, {sql_str('i*p#$%!?:')}, {boost_points}, 0, {life}, {xp}, "
        f"{map_id}, {cell_id}, 0);",
        "SET @pid := LAST_INSERT_ID();",
    ]

    for entry_id, (tid, ttype, effects, _) in enumerate(items, start=1):
        weapon, charac, special = maximize_effects(effects, rules)
        add_bonus(charac, EFFECT_MP if int(ttype) == AMULET_TYPE else EFFECT_AP)
        sql.append(
            "INSERT INTO PLAYER_ITEM (PLAYER_ID, ITEM_ENTRY_ID, ITEM_TEMPLATE_ID, ITEM_EFFECTS, QUANTITY, POSITION) "
            f"VALUES (@pid, {entry_id}, {tid}, {sql_str(serialize(weapon + charac + special))}, 1, -1);"
        )

    sql += spell_rows("@pid")
    sql.append("COMMIT;")
    script = "\n".join(sql) + "\n"

    if args.dry_run:
        print(script)
        return

    subprocess.run(["mariadb", "--default-character-set=utf8mb4", DB], input=script, text=True, check=True)
    pid = query(f"SELECT PLAYER_ID FROM PLAYER WHERE PLAYER_NAME = {name} AND SERVER_ID = {args.server_id}")[0][0]
    print(f"OK : {args.name} (PLAYER_ID {pid}) — classe {args.race} niv. {args.level}, {len(items)} objets, "
          f"{len(race_spells) + len(special_spells)} sorts, {boost_points} points de caractéristique.")


def _b32(value):
    digits = "0123456789abcdefghijklmnopqrstuv"
    out = ""
    while True:
        value, rem = divmod(value, 32)
        out = digits[rem] + out
        if value == 0:
            return out


if __name__ == "__main__":
    main()
