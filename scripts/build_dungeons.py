#!/usr/bin/env python3
"""Donjons : data/dungeons.json (référence) -> SQL commun à tous les jeux.

StarLoco fait avancer un joueur dans un donjon par des règles de fin de combat (`endfight_action`, scripts Lua
`dungeons/*.lua`) que le convertisseur ne reprend pas. Araknemu sait le faire par groupe de monstres
(`MONSTER_GROUP.WIN_FIGHT_TELEPORT_*`). Ce script écrit :
  - mods/sql/020-dungeons.sql : salle suivante après victoire, groupes absents, entrées et sorties, passages ;
  - flavors/temporix/sql/111-dungeons-free.sql : les mêmes entrées, sans clef, et la table DUNGEON_BOSS (seuls monstres
    qui donnent des Dofus) : règles du jeu TemporiX.

Format de data/dungeons.json, un objet par donjon :
  entry      {map, npc, path} réponses à donner au PNJ d'entrée ; {map, trigger} = on entre à pied ; null = aucune
  rooms      [{map, win: [carte, case]}] ; wins {case du groupe: [carte, case]} si la salle a plusieurs issues ;
             boss [monstres] = le ou les boss, dans la salle où ils se combattent ;
             spawn [[case, monstres]] = groupes de la salle (remplacent ceux du dump)
  responses  {réponse: {carte du PNJ: [carte, case]}} ; keys {réponse: objet(s) donnés} ; rewards {réponse: objets}
  questions  {question: [réponses]} ; next {réponse: question} ; leave [réponses qui ferment le dialogue]
  links      [carte, case, carte, case] passages à pied ajoutés ; npcs PNJ ajoutés (id) ou dont la question change
  via        couloirs sans combat traversés entre deux salles
  clear      cartes où l'on retire les groupes du dump

Usage : python3 -I scripts/build_dungeons.py [--check]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "data" / "dungeons.json"
OUT_COMMON = ROOT / "mods" / "sql" / "020-dungeons.sql"
OUT_FREE = ROOT / "flavors" / "temporix" / "sql" / "111-dungeons-free.sql"
FIRST_GROUP_ID, LAST_GROUP_ID = 80001, 80999
RESPAWN_MS = 30000


def quote(text: str) -> str:
    return "'" + text.replace("\\", "\\\\").replace("'", "''") + "'"


def as_list(value) -> list:
    return value if isinstance(value, list) else [value]


def validate(dungeons: list[dict]) -> None:
    """Chaque salle mène à une salle du donjon, à sa fin ou dehors ; les identifiants ne se répètent pas."""
    errors, npc_ids, owner = [], set(), {}
    for d in dungeons:
        rooms = {r["map"] for r in d["rooms"]}
        known = rooms | {d["end"], *d["start"], *d["outside"]}
        known |= {link[2] for link in d["links"]}
        known |= {int(m) for targets in d["responses"].values() for m in targets}
        known |= set(d.get("via", []))
        for room in d["rooms"]:
            if room["map"] in owner:
                errors.append(f"salle {room['map']} dans « {owner[room['map']]} » et « {d['name']} »")
            owner[room["map"]] = d["name"]
            for target in [room["win"]] if "win" in room else room["wins"].values():
                if target[0] not in known:
                    errors.append(f"{d['name']} : {room['map']} mène à {target[0]}, hors du donjon")
        for npc in d.get("npcs", []):
            if "id" in npc:
                if npc["id"] in npc_ids:
                    errors.append(f"PNJ {npc['id']} en double")
                npc_ids.add(npc["id"])
        for rid, targets in d["responses"].items():
            if len(teleport(targets)) > 255:
                errors.append(f"réponse {rid} : arguments trop longs")
    if errors:
        raise SystemExit("ÉCHEC data/dungeons.json :\n  " + "\n  ".join(errors))


def teleport(targets: dict) -> str:
    """Arguments de l'action TELEPORT : `carte du PNJ>carte,case;…` (réponse cachée ailleurs)."""
    return ";".join(f"{src}>{m},{c}" for src, (m, c) in targets.items())


def merge_responses(dungeons: list[dict]) -> tuple[dict, dict, dict]:
    """Une même réponse (« Sortir du donjon ») sert dans plusieurs donjons : une destination par carte."""
    targets, keys, rewards = {}, {}, {}
    for d in dungeons:
        for rid, by_map in d["responses"].items():
            for src, dest in by_map.items():
                if targets.setdefault(int(rid), {}).setdefault(src, dest) != dest:
                    raise SystemExit(f"ÉCHEC : réponse {rid} sur la carte {src} : deux destinations")
        keys.update({int(r): as_list(k) for r, k in d.get("keys", {}).items()})
        rewards.update({int(r): v for r, v in d.get("rewards", {}).items()})
    return targets, keys, rewards


def common_sql(dungeons: list[dict]) -> str:
    out = ["-- GÉNÉRÉ par scripts/build_dungeons.py depuis data/dungeons.json : ne pas modifier à la main. Idempotent.",
           f"DELETE FROM MONSTER_GROUP_POSITION WHERE MONSTER_GROUP_ID BETWEEN {FIRST_GROUP_ID} AND {LAST_GROUP_ID};",
           f"DELETE FROM MONSTER_GROUP WHERE MONSTER_GROUP_ID BETWEEN {FIRST_GROUP_ID} AND {LAST_GROUP_ID};",
           "-- NPC_RESPONSE_ACTION.ARGUMENTS : plusieurs destinations par réponse",
           "ALTER TABLE NPC_RESPONSE_ACTION MODIFY ARGUMENTS VARCHAR(255) DEFAULT NULL;"]
    group_id = FIRST_GROUP_ID
    targets, keys, rewards = merge_responses(dungeons)
    questions, nexts, leaves = {}, {}, set()
    for d in dungeons:
        out += ["", f"-- {d['name']}"]
        maps = [r["map"] for r in d["rooms"]]
        ids = ",".join(map(str, maps))
        if d.get("clear"):
            out.append(f"DELETE FROM MONSTER_GROUP_POSITION WHERE MAP_ID IN ({','.join(map(str, d['clear']))});")
        # Un groupe errant permettrait de sauter le groupe de la salle : il ne reste que s'il est seul.
        out.append("DELETE p FROM MONSTER_GROUP_POSITION p JOIN (SELECT DISTINCT MAP_ID FROM MONSTER_GROUP_POSITION "
                   f"WHERE CELL_ID >= 0 AND MAP_ID IN ({ids})) f USING (MAP_ID) WHERE p.CELL_ID = -1;")
        for room in d["rooms"]:
            if "spawn" in room:
                out.append(f"DELETE FROM MONSTER_GROUP_POSITION WHERE MAP_ID = {room['map']};")
                for cell, monsters in room["spawn"]:
                    out.append("INSERT INTO MONSTER_GROUP (MONSTER_GROUP_ID, RESPAWN_TIME, MAX_SIZE, MAX_COUNT, MONSTERS, "
                               f"COMMENT, FIXED_TEAM_NUMBER) VALUES ({group_id}, {RESPAWN_MS}, 0, 1, {quote(monsters)}, "
                               f"{quote('donjon ' + str(room['map']))}, 1);")
                    out.append("INSERT INTO MONSTER_GROUP_POSITION (MAP_ID, CELL_ID, MONSTER_GROUP_ID) "
                               f"VALUES ({room['map']}, {cell}, {group_id});")
                    group_id += 1
            update = ("UPDATE MONSTER_GROUP g JOIN MONSTER_GROUP_POSITION p USING (MONSTER_GROUP_ID) "
                      "SET g.WIN_FIGHT_TELEPORT_MAP_ID = {}, g.WIN_FIGHT_TELEPORT_CELL_ID = {} WHERE p.MAP_ID = {}{};")
            if "win" in room:
                out.append(update.format(*room["win"], room["map"], ""))
            for cell, (m, c) in room.get("wins", {}).items():
                out.append(update.format(m, c, room["map"], f" AND p.CELL_ID = {cell}"))
        for a, b, m, c in d["links"]:
            out.append(f"DELETE FROM MAP_TRIGGER WHERE MAP_ID = {a} AND CELL_ID = {b};")
            out.append(f"INSERT INTO MAP_TRIGGER (MAP_ID, CELL_ID, ACTION, ARGUMENTS, CONDITIONS) VALUES ({a}, {b}, 0, '{m},{c}', '');")
        for npc in d.get("npcs", []):
            if "id" in npc:
                out.append(f"DELETE FROM NPC WHERE NPC_ID = {npc['id']};")
                out.append("INSERT INTO NPC (NPC_ID, NPC_TEMPLATE_ID, MAP_ID, CELL_ID, ORIENTATION, QUESTIONS) VALUES "
                           f"({npc['id']}, {npc['npc']}, {npc['map']}, {npc['cell']}, {npc['orientation']}, '{npc['question']}');")
            else:
                out.append(f"UPDATE NPC SET QUESTIONS = '{npc['question']}' WHERE NPC_TEMPLATE_ID = {npc['npc']} AND MAP_ID = {npc['map']};")
        questions.update({int(q): r for q, r in d.get("questions", {}).items()})
        nexts.update({int(r): q for r, q in d.get("next", {}).items()})
        leaves |= set(d.get("leave", []))
    if group_id > LAST_GROUP_ID + 1:
        raise SystemExit("ÉCHEC : trop de groupes ajoutés")
    out += ["", "-- Dialogues d'entrée et de sortie"]
    for qid, responses in sorted(questions.items()):
        out.append(f"INSERT INTO NPC_QUESTION (QUESTION_ID, RESPONSE_IDS, PARAMETERS, CONDITIONS) VALUES ({qid}, "
                   f"'{';'.join(map(str, responses))}', '', '') ON DUPLICATE KEY UPDATE RESPONSE_IDS = VALUES(RESPONSE_IDS);")
    edited = sorted({*targets, *nexts, *leaves})
    out.append(f"DELETE FROM NPC_RESPONSE_ACTION WHERE RESPONSE_ID IN ({','.join(map(str, edited))});")
    rows = [(r, "LEAVE", "") for r in sorted(leaves | set(targets))] + [(r, "NEXT", str(q)) for r, q in sorted(nexts.items())]
    for rid in sorted(targets):
        rows.append((rid, "TELEPORT", teleport(targets[rid])))
        if rid in keys:
            rows.append((rid, *key_action(keys[rid])))
        if rid in rewards:
            rows.append((rid, "ADD_OBJECTS", rewards[rid]))
    for rid, action, arguments in sorted(rows):
        out.append(f"INSERT INTO NPC_RESPONSE_ACTION (RESPONSE_ID, ACTION, ARGUMENTS) VALUES ({rid}, '{action}', {quote(arguments)});")
    return "\n".join(out) + "\n"


def key_action(items: list[int]) -> tuple[str, str]:
    return ("REM_OBJECT", f"{items[0]},1,1") if len(items) == 1 else ("REM_OBJECTS", ";".join(f"{i},1" for i in items))


def free_sql(dungeons: list[dict]) -> str:
    _, keys, _ = merge_responses(dungeons)
    bosses = [f"({r['map']},{b})" for d in dungeons for r in d["rooms"] for b in r.get("boss", [])]
    return ("-- GÉNÉRÉ par scripts/build_dungeons.py depuis data/dungeons.json : ne pas modifier à la main. Idempotent.\n"
            "-- TemporiX : les donjons s'ouvrent sans clef.\n"
            f"DELETE FROM NPC_RESPONSE_ACTION WHERE ACTION IN ('REM_OBJECT', 'REM_OBJECTS') AND RESPONSE_ID IN "
            f"({','.join(map(str, sorted(keys)))});\n"
            "-- TemporiX : seuls ces boss, dans leur salle, donnent des Dofus (EquipmentDropProvider).\n"
            "CREATE TABLE IF NOT EXISTS DUNGEON_BOSS (MAP_ID INT NOT NULL, MONSTER_ID INT NOT NULL, PRIMARY KEY (MAP_ID, MONSTER_ID));\n"
            "DELETE FROM DUNGEON_BOSS;\n"
            f"INSERT INTO DUNGEON_BOSS (MAP_ID, MONSTER_ID) VALUES {','.join(bosses)};\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="échoue si les fichiers générés ne sont pas à jour")
    args = ap.parse_args()
    dungeons = json.loads(SOURCE.read_text(encoding="utf-8"))
    validate(dungeons)
    stale = []
    for path, text in ((OUT_COMMON, common_sql(dungeons)), (OUT_FREE, free_sql(dungeons))):
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(str(path.relative_to(ROOT)))
        else:
            path.write_text(text, encoding="utf-8")
    if stale:
        print("ÉCHEC : fichiers générés périmés : " + ", ".join(stale))
        return 1
    print(f"OK : {len(dungeons)} donjons, {sum(len(d['rooms']) for d in dungeons)} salles à combat")
    return 0


if __name__ == "__main__":
    sys.exit(main())
