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

Répartition entre familles de monstres (12/12) : chaque équipement est réservé à UNE famille (races du client :
Bouftous, Larves, Blops...), choisie parmi celles qui ont des monstres à ±10 niveaux de l'objet, en équilibrant les parts
à chaque niveau (seule famille de la tranche = toute la tranche). Pour tout trouver, il faut donc explorer.
  * Un objet n'est réservé qu'à une famille bien présente (MIN_PLACES apparitions) sur des cartes atteignables à pied
    depuis Astrub : jamais à Moon, aux Wabbits ou à Nowel (pas de passage).
  * Un monstre qui aurait moins de MIN_ITEMS objets à son niveau (boss, île isolée) en partage avec d'autres familles.
Sorties : tables EQUIPMENT_DROP_MONSTER (monstre -> famille) et EQUIPMENT_DROP_FAMILY (famille -> objets), et le guide
lisible docs/temporix-drops.md. Les Dofus restent communs à tous les monstres.

Usage : python3 -I scripts/build_temporix_drops.py [--db araknemu_temporix] [--client DIR] [--check] [--stats]
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import convert_starloco as cs  # noqa: E402

OUT = ROOT / "flavors/temporix/sql/020-equipment-drop.sql"
GUIDE = ROOT / "docs/temporix-drops.md"
SPREAD = 10       # ± niveaux autour du monstre (EquipmentDropProvider#LEVEL_BELOW / LEVEL_ABOVE)
MIN_PLACES = 10   # apparitions atteignables à pied pour qu'une famille puisse avoir des objets réservés
MIN_ITEMS = 8     # objets possibles au minimum pour chaque monstre
START_MAPS = (7411, 10300)  # Astrub, Incarnam
# Races du client qui ne sont pas des familles à chasser : invocations, boss divers, PNJ, conquêtes, tutoriel, quêtes...
NOT_FAMILIES = {None, -1, 0, 1, 18, 19, 27, 29, 32, 50, 78}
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


def query(db: str, sql: str) -> list[list[str]]:
    out = subprocess.check_output(["mariadb", db, "-N", "-B", "--raw", "--default-character-set=utf8mb4", "-e", sql])
    return [line.split("\t") for line in out.decode("utf8").split("\n") if line]


def ints(text: str) -> list[int]:
    return [int(x) for x in re.findall(r"\d+", text or "")]


def reachable_maps(db: str) -> set[int]:
    """Cartes atteignables à pied : déclencheurs, téléports de PNJ (suite de dialogue) et sorties de combat."""
    links = defaultdict(set)
    for src, args in query(db, "SELECT MAP_ID, ARGUMENTS FROM MAP_TRIGGER WHERE ACTION = 0"):
        if re.match(r"\d+,\d+$", args):
            links[int(src)].add(ints(args)[0])
    teleports, following = defaultdict(set), defaultdict(set)
    for resp, action, args in query(db, "SELECT RESPONSE_ID, ACTION, ARGUMENTS FROM NPC_RESPONSE_ACTION WHERE ACTION IN ('TELEPORT', 'NEXT')"):
        if action == "TELEPORT":
            teleports[int(resp)].add(ints(args)[0])
        else:
            following[int(resp)].update(ints(args))
    responses = {int(i): ints(r) for i, r in query(db, "SELECT QUESTION_ID, IFNULL(RESPONSE_IDS, '') FROM NPC_QUESTION")}
    for src, questions in query(db, "SELECT MAP_ID, IFNULL(QUESTIONS, '') FROM NPC"):
        todo, done = ints(questions), set()
        while todo:
            question = todo.pop()
            if question not in done:
                done.add(question)
                for resp in responses.get(question, []):
                    links[int(src)] |= teleports[resp]
                    todo.extend(following[resp])
    for src, dst in query(db, "SELECT MAP_ID, WIN_FIGHT_TELEPORT_MAP_ID FROM MONSTER_GROUP JOIN MONSTER_GROUP_POSITION USING(MONSTER_GROUP_ID) WHERE WIN_FIGHT_TELEPORT_MAP_ID > 0"):
        links[int(src)].add(int(dst))
    seen, todo = set(START_MAPS), deque(START_MAPS)
    while todo:
        for dst in links[todo.popleft()] - seen:
            seen.add(dst)
            todo.append(dst)
    return seen


class Family:
    def __init__(self, name: str):
        self.name = name
        self.monsters: set[int] = set()
        self.levels: Counter = Counter()   # niveau -> apparitions
        self.walkable: Counter = Counter()  # idem, cartes atteignables à pied
        self.zones: Counter = Counter()
        self.own: list[tuple[int, int, int]] = []     # objets réservés
        self.shared: list[tuple[int, int, int]] = []  # objets partagés

    def near(self, level: int, items=None) -> list:
        return [i for i in (self.own + self.shared if items is None else items) if abs(i[2] - level) <= SPREAD]


def load_families(client: Path, db: str, top: int) -> dict[int, Family]:
    files = sorted((client / "data/lang/swf").glob("monsters_fr_*.swf"), key=lambda p: int(p.stem.rsplit("_", 1)[1]))
    lang = cs.swf_lang_globals(files[-1])
    race = {mid: m.get("b") for mid, m in lang["M"].items()}
    grades = {int(i): [int(g.split("@")[0]) for g in c.split("|") if "@" in g]
              for i, c in query(db, "SELECT MONSTER_ID, CHARACTERISTICS FROM MONSTER_TEMPLATE")}
    walk = reachable_maps(db)
    spawns = []  # (carte atteignable, zone, [(monstre, niveaux)])
    for monsters, map_id, zone in query(db, "SELECT G.MONSTERS, P.MAP_ID, IFNULL(S.SUBAREA_NAME, '') FROM MONSTER_GROUP G "
                                            "JOIN MONSTER_GROUP_POSITION P USING(MONSTER_GROUP_ID) LEFT JOIN maps M ON M.id = P.MAP_ID "
                                            "LEFT JOIN SUBAREA S USING(SUBAREA_ID) ORDER BY P.MAP_ID, G.MONSTER_GROUP_ID"):
        entries = []
        for part in monsters.split("|"):
            mid, *bounds = ints(part.split("x")[0])
            low, high = (bounds[0], bounds[-1]) if bounds else (0, 10**6)
            entries.append((mid, [min(x, top) for x in grades.get(mid, []) if low <= x <= high]))
        spawns.append((int(map_id) in walk, zone, entries))

    # Monstre sans vraie famille : celle des monstres qui l'accompagnent le plus souvent, sinon la plus proche en niveau.
    def true_family(mid):
        return None if race.get(mid) in NOT_FAMILIES else race[mid]
    family_of, beside, alone_levels = {}, defaultdict(Counter), defaultdict(set)
    levels_of = defaultdict(Counter)
    for _, _, entries in spawns:
        for mid, lv in entries:
            fam = true_family(mid)
            if fam is not None:
                family_of[mid] = fam
                levels_of[fam].update(lv)
            else:
                alone_levels[mid].update(lv)
                beside[mid].update(f for f in (true_family(o) for o, _ in entries) if f is not None)
    for mid, lv in sorted(alone_levels.items()):
        if beside[mid]:
            family_of[mid] = min(beside[mid], key=lambda f: (-beside[mid][f], f))
        else:
            level = max(lv, default=1)
            family_of[mid] = min(levels_of, key=lambda f: (-sum(n for x, n in levels_of[f].items() if abs(x - level) <= SPREAD), f))

    families = {f: Family(lang["MR"][f]["n"]) for f in sorted(set(family_of.values()))}
    for walkable, zone, entries in spawns:
        for mid, lv in entries:
            fam = families[family_of[mid]]
            fam.monsters.add(mid)
            fam.levels.update(lv)
            fam.zones[(zone, walkable)] += 1
            if walkable:
                # Une apparition compte une fois, répartie sur les niveaux possibles du monstre.
                fam.walkable.update({x: n / len(lv) for x, n in Counter(lv).items()})
    return families


def share(items: list[tuple[int, int, int]], families: dict[int, Family]) -> None:
    """Donne chaque équipement à une seule famille, à parts égales à chaque niveau."""
    def presence(fam, level):
        return sum(n for x, n in fam.walkable.items() if abs(x - level) <= SPREAD)
    choices = {}
    for level in sorted({i[2] for i in items}):
        count = {f: presence(fam, level) for f, fam in families.items()}
        good = [f for f, n in count.items() if n >= MIN_PLACES]
        choices[level] = good or [f for f, n in count.items() if n > 0]
    # Les niveaux où le choix est le plus réduit d'abord ; à égalité, l'ordre des types mélange les emplacements.
    for item in sorted(items, key=lambda i: (len(choices[i[2]]), i[2], i[1], i[0])):
        if not choices[item[2]]:
            raise SystemExit(f"objet {item[0]} (niveau {item[2]}) : aucune famille atteignable à ±{SPREAD} niveaux")
        best = min(choices[item[2]], key=lambda f: (len(families[f].near(item[2])),
                                                  sum(i[1] == item[1] for i in families[f].near(item[2])),
                                                  len(families[f].own), f))
        families[best].own.append(item)
    used = Counter()
    for f, fam in families.items():
        for level in sorted(fam.levels):
            pool = [i for i in items if abs(i[2] - level) <= SPREAD and i not in fam.own and i not in fam.shared]
            while pool and len(fam.near(level)) < MIN_ITEMS:
                types = Counter(i[1] for i in fam.near(level))
                pick = min(pool, key=lambda i: (types[i[1]], used[i[0]], abs(i[2] - level), i[0]))
                pool.remove(pick)
                used[pick[0]] += 1
                fam.shared.append(pick)


def render_families(families: dict[int, Family]) -> str:
    monsters = [(m, f) for f, fam in families.items() for m in sorted(fam.monsters)]
    items = [(f, i[0]) for f, fam in families.items() for i in sorted(fam.own + fam.shared)]
    lines = ["-- Répartition entre familles de monstres : guide lisible dans docs/temporix-drops.md."]
    for table, cols, key, rows in (
        ("EQUIPMENT_DROP_MONSTER", ("MONSTER_ID", "FAMILY_ID"), "MONSTER_ID", sorted(monsters)),
        ("EQUIPMENT_DROP_FAMILY", ("FAMILY_ID", "ITEM_TEMPLATE_ID"), "FAMILY_ID, ITEM_TEMPLATE_ID", items),
    ):
        lines.append(f"CREATE TABLE IF NOT EXISTS {table} ({cols[0]} INT NOT NULL, {cols[1]} INT NOT NULL, PRIMARY KEY ({key}));")
        lines.append(f"DELETE FROM {table};")
        for i in range(0, len(rows), 200):
            lines.append(f"INSERT INTO {table} ({', '.join(cols)}) VALUES " + ",".join(f"({a},{b})" for a, b in rows[i:i + 200]) + ";")
    return "\n".join(lines) + "\n"


def render_guide(families: dict[int, Family], names: dict[int, str]) -> str:
    out = ["# TemporiX : quel monstre donne quel équipement ?", "",
           "GÉNÉRÉ par `scripts/build_temporix_drops.py` : ne pas modifier à la main.", "",
           f"Chaque combat gagné donne en moyenne 1,5 équipement pour 100 de prospection (`EQUIPMENT_DROP_PER_FIGHT`) de la **famille** d'un des monstres battus, à ±{SPREAD}",
           "niveaux du sien ; chaque monstre a en plus une petite chance (`EQUIPMENT_DROP`, en %) d'en donner un autre. Chaque objet est « réservé » à une seule famille. Un peu moins de la moitié sont aussi « partagés » avec les monstres qui auraient",
           "trop peu de choix à leur niveau (boss, îles isolées). Le butin habituel des monstres et les Dofus ne changent pas.", ""]

    def listing(items):
        return ", ".join(f"{names[i[0]]} ({i[2]})" for i in sorted(items, key=lambda i: (i[2], i[0])))
    for fam in sorted(families.values(), key=lambda x: (min(x.levels, default=0), x.name)):
        zones = [z for (z, _), _ in fam.zones.most_common(3) if z]
        note = "" if fam.own else " — aucun objet réservé (zone isolée ou monstre rare)"
        out += [f"## {fam.name} (niveau {min(fam.levels, default=0)} à {max(fam.levels, default=0)})", "",
                f"Où : {', '.join(zones)}{note}", ""]
        if fam.own:
            out += [f"- **{len(fam.own)} réservés** : {listing(fam.own)}"]
        if fam.shared:
            out += [f"- {len(fam.shared)} partagés : {listing(fam.shared)}"]
        out.append("")
    return "\n".join(out)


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
    ap.add_argument("--db", default="araknemu_temporix")
    ap.add_argument("--client", type=Path, default=DEFAULT_CLIENT)
    ap.add_argument("--check", action="store_true", help="échoue si le fichier versionné diffère")
    ap.add_argument("--stats", action="store_true")
    a = ap.parse_args()
    rows = load_db_items(a.db)
    kept, why = select(load_client_items(a.client), rows)
    equipments = [k for k in kept if k[1] != DOFUS]
    families = load_families(a.client, a.db, max(k[2] for k in equipments))
    share(equipments, families)
    text = render(kept) + render_families(families)
    names = {int(i): n.strip() for i, n in query(a.db, "SELECT ITEM_TEMPLATE_ID, ITEM_NAME FROM ITEM_TEMPLATE")}
    guide = render_guide(families, names)
    owned = Counter(i[0] for fam in families.values() for i in fam.own)
    assert set(owned) == {i[0] for i in equipments} and max(owned.values()) == 1
    print(f"familles : {len(families)}, dont {sum(bool(x.own) for x in families.values())} avec des objets réservés")
    by_type = Counter(t for _, t, _ in kept)
    print(f"réserve : {len(kept)} objets ; Dofus : {by_type[DOFUS]} ; écartés : {dict(why)}")
    print("par type :", dict(sorted(by_type.items())))
    if a.stats:
        lv = Counter((l // 20) * 20 for _, t, l in kept if t != DOFUS)
        print("par tranche de niveau :", dict(sorted(lv.items())))
        for f, fam in families.items():
            sizes = [len(fam.near(x)) for x in fam.levels]
            print(f"  {fam.name} : réservés {len(fam.own)}, partagés {len(fam.shared)}, par monstre {min(sizes, default=0)} à {max(sizes, default=0)}")
    if a.check:
        for path, expected in ((OUT, text), (GUIDE, guide)):
            if not path.exists() or path.read_text() != expected:
                print("DIFFÉRENT de", path)
                return 1
        print("identique")
        return 0
    OUT.write_text(text)
    GUIDE.write_text(guide)
    print("écrit", OUT, GUIDE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
