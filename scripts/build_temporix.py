#!/usr/bin/env python3
"""Marchands et donjons sans clef de Dofus TemporiX (morceau E du plan docs/temporix-plan.md).

Sorties (générées, versionnées, ne pas modifier à la main) :
  - flavors/temporix/sql/100-merchants.sql : prix serveur = prix affiché, effet des fées d'artifice, PNJ marchands
    (un par catégorie) sur la carte du village d'Amakna, leurs questions de dialogue ;
  - flavors/temporix/sql/110-dungeons.sql : donjons sans clef (lignes REM_OBJECT qui consomment une clef supprimées) ;
  - flavors/temporix/client/as2/70-flavor-texts.as + 71-merchants-N.as : mod client `flavor-texts` (flag MOD_FLAVOR_TEXTS,
    le même code que celui de flotte) et ses données : noms des PNJ (`N`), dialogues (`DQ`, `DR`), prix affichés (`IP`).

Le morceau F y ajoute son PNJ, ses dialogues et son objet : voir `EXTRA_NPCS`, `EXTRA_QUESTIONS`, `EXTRA_ITEM_TEXTS` (données
simples, complétées à la main) ; les identifiants 9101+ (PNJ), 99101+ (questions/réponses) sont réservés à ce script.

Entrées : le seed `build/seed-araknemu.sql` (checkout principal, produit par convert_starloco.py ; --seed) et le client
(`items_fr_*.swf`, icônes ; --client). Pur et déterministe : mêmes entrées -> mêmes fichiers. Aucune base de données.
Assertions : la génération échoue (code 1) si une règle du plan est violée.

Usage : python3 -I scripts/build_temporix.py [--check] [--seed seed.sql] [--client client/] [--summary] [--out dossier]
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import unicodedata
from collections import defaultdict, deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_flavor as bf  # noqa: E402
import flavor_maps as fm  # noqa: E402

ROOT = bf.ROOT
FLAVOR_DIR = ROOT / "flavors" / "temporix"
JAVA = ROOT / "server" / "src" / "main" / "java" / "fr" / "quatrevieux" / "araknemu"

# --------------------------------------------------------------------------------------------------------------------
# Cartes : le marché est sur la carte du zaap du village d'Amakna (951), jamais sur une carte à monstres.
# --------------------------------------------------------------------------------------------------------------------
MARKET_MAP = 952   # voisine directe est de la carte du zaap (951) : place de sable dégagée, sans monstre
ZAAP_MAP = 951
ZAAP_GFX = (7000, 7026, 7029, 4287)
CRUSHER_MAP, CRUSHER_CELL = 2051, 257  # concasseur (morceau F) : itinéraire à pied vérifié dans MAP_TRIGGER

# --------------------------------------------------------------------------------------------------------------------
# Super types d'objets (SuperType.java) que les fabriques du serveur savent créer (GameModule : DefaultItemFactory)
# --------------------------------------------------------------------------------------------------------------------
SUPER_FACTORY = {"AMULET": 1, "WEAPON": 2, "RING": 3, "BELT": 4, "BOOT": 5, "USABLE": 6, "SHIELD": 7, "RESOURCE": 9,
                 "HELMET": 10, "MANTLE": 11, "PET": 12, "DOFUS": 13, "QUEST": 14}
SUPER_WEAR = {1, 2, 3, 4, 5, 7, 10, 11, 12}   # équipements : prix plancher niveau² x 4
SUPER_SOLD = {1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12}  # jamais Dofus (13) ni objets de quête (14)
NEVER_SOLD_TYPES = {23, 24, 25, 80, 84, 78, 90, 26, 83, 85, 97, 91, 92, 113}  # Dofus, quête, documents, missions, clefs,
# runes (rendues par le concasseur), fantômes de familier, potions de forgemagie, pierres d'âme, montures, objets vivants
NEVER_SOLD_NAME = re.compile(r"\((MJ|GM)\)|\bGM\b", re.I)
KEY_TYPE = 84
FIREWORK_TYPE = 74
LEARN_SPELL, FIREWORK, ADD_LIFE = 0x25C, 0x28E, 0x6E
ADD_CHARACT_USE = range(0x25E, 0x264)   # 606..611 : parchemins de caractéristique
FIREWORK_EFFECT = "28e#{size:x}#0#{sprite:x}#0d0+0"  # [taille, 0, sprite de sort] (FireworkEffect / LaunchFirework)
EQUIPMENT_FLOOR = 4  # prix plancher des équipements = niveau² x 4

FIREWORKS = {  # objet: (sprite de sort clips/spells/<n>.swf, taille) : StarLoco `objectsactions` 5 -> `animations`
    2240: (2900, 1), 6541: (2900, 2), 6542: (2900, 3), 6546: (2900, 7), 6547: (2900, 8), 6548: (2900, 9),
    6549: (2900, 10), 6550: (2900, 11), 6551: (2900, 12), 6552: (2900, 13), 6553: (2900, 14), 6554: (2900, 15),
    6555: (2901, 1), 6556: (2901, 2), 6557: (2901, 3), 6558: (2901, 4), 6559: (2901, 5), 6560: (2901, 6),
    6561: (2901, 7), 6562: (2901, 8), 6563: (2901, 9), 6564: (2901, 10), 6565: (2901, 11), 6566: (2901, 12),
    6567: (2901, 13), 6568: (2901, 14), 6569: (2901, 15), 6570: (2902, 1), 6571: (2902, 2), 6572: (2902, 3),
    6573: (2902, 4), 6574: (2902, 5), 6575: (2902, 6), 6576: (2902, 7), 6577: (2902, 8), 6578: (2902, 9),
    6579: (2902, 10), 6580: (2902, 11), 6581: (2902, 12), 6582: (2902, 13), 6583: (2902, 14), 6584: (2902, 15),
    6585: (2903, 1), 6586: (2903, 2), 6587: (2903, 3), 6588: (2903, 4), 6589: (2903, 5), 6590: (2903, 6),
    6591: (2903, 7), 6592: (2903, 8), 6593: (2903, 9), 6594: (2903, 10), 6595: (2903, 11), 6596: (2903, 12),
    6597: (2903, 13), 6598: (2903, 14), 6599: (2903, 15), 6600: (2905, 6), 6627: (2904, 1), 6628: (2904, 2),
    6629: (2904, 3), 6630: (2904, 4), 6631: (2904, 5), 6632: (2904, 6), 6633: (2904, 7), 6634: (2904, 8),
    6635: (2904, 9), 6636: (2904, 10), 6637: (2904, 11), 6638: (2904, 12), 6639: (2904, 13), 6640: (2904, 14),
    6641: (2904, 15), 9380: (2914, 6),
}

# Super types de conditions « inutiles » : un objet n'est vendu que s'il a au moins un effet que le serveur applique.
SPECIAL_HANDLED = {158, 159, 174, 175, 176, 177, 281, 282, 283, 284, 285, 286, 287, 288, 289, 290, 291, 292}

# --------------------------------------------------------------------------------------------------------------------
# Marchands : un par catégorie. `types` = types d'objets du client ; `kind` = règle d'éligibilité.
# `look` = NPC_TEMPLATE existant dont l'apparence est copiée (marchands du client, tous de gfx différents).
# --------------------------------------------------------------------------------------------------------------------
MERCHANTS = [
    {"key": "amulettes", "name": "Marchande d'amulettes", "look": 35, "types": [1], "kind": "wear",
     "greeting": "Bienvenue ! Mes amulettes viennent de toute l'Amakna. Regarde-les à ton aise."},
    {"key": "anneaux", "name": "Marchande d'anneaux", "look": 23, "types": [9], "kind": "wear",
     "greeting": "Un anneau au doigt, et l'aventure sourit ! Que puis-je pour toi ?"},
    {"key": "ceintures", "name": "Marchand de ceintures", "look": 79, "types": [10], "kind": "wear",
     "greeting": "Une bonne ceinture, ça tient un aventurier droit. Regarde mon étal."},
    {"key": "bottes", "name": "Marchande de bottes", "look": 42, "types": [11], "kind": "wear",
     "greeting": "Des bottes solides pour de longues routes. Entre, essaie, choisis."},
    {"key": "chapeaux", "name": "Chapelier", "look": 812, "types": [16], "kind": "wear",
     "greeting": "Coiffes, casques et chapeaux : tout ce qu'il faut pour se protéger la tête."},
    {"key": "capes", "name": "Marchand de capes et de sacs", "look": 1158, "types": [17, 81], "kind": "wear",
     "greeting": "Capes et sacs à dos pour tous les voyageurs. Tu cherches quelque chose ?"},
    {"key": "boucliers", "name": "Marchand de boucliers", "look": 40, "types": [82], "kind": "wear",
     "greeting": "Un bon bouclier vaut mieux qu'une longue prière. Regarde ce que j'ai."},
    {"key": "armes-1", "name": "Armurier des arcs, baguettes et bâtons", "look": 45, "types": [2, 3, 4], "kind": "weapon",
     "greeting": "Arcs, baguettes et bâtons : pour ceux qui préfèrent frapper de loin."},
    {"key": "armes-2", "name": "Armurier des épées, dagues et haches", "look": 38, "types": [6, 5, 19], "kind": "weapon",
     "greeting": "Épées, dagues et haches, affûtées chaque matin. Que veux-tu ?"},
    {"key": "armes-3", "name": "Armurier des marteaux, pelles et autres armes", "look": 43,
     "types": [7, 8, 20, 21, 22, 102, 114], "kind": "weapon",
     "greeting": "Marteaux, pelles et outils de combat : du solide, du lourd, du fiable."},
    {"key": "familiers", "name": "Marchande de familiers", "look": 47, "types": [18], "kind": "wear",
     "greeting": "Un petit compagnon fidèle pour tes aventures ? Choisis le tien."},
    {"key": "consommables", "name": "Aubergiste", "look": 293, "types": [33, 12, 49, 69, 37, 79, 74], "kind": "use",
     "greeting": "Pains, potions, poissons, viandes, bières et fées d'artifice : tout pour reprendre des forces et faire la fête."},
    {"key": "parchemins", "name": "Marchand de parchemins", "look": 952, "types": [76, 75, 73], "kind": "use",
     "greeting": "Parchemins de caractéristiques et de sorts : le savoir s'achète, mon ami."},
]
RESOURCE_MERCHANTS = [  # 3 PNJ « équilibrés » : l'ordre alphabétique est coupé en trois tranches de même taille
    {"key": "ressources", "look": 37, "name": "Marchand de ressources",
     "greeting": "Ressources de toutes sortes, au meilleur prix. Dis-moi ce qu'il te faut."},
    {"key": "ressources", "look": 51, "name": "Marchand de ressources",
     "greeting": "Ressources de toutes sortes, au meilleur prix. Dis-moi ce qu'il te faut."},
    {"key": "ressources", "look": 57, "name": "Marchand de ressources",
     "greeting": "Ressources de toutes sortes, au meilleur prix. Dis-moi ce qu'il te faut."},
]
RESOURCE_SUPER = 9

# Morceau F : Gardien de l'Infini (carte du concasseur) et Bouclier de l'Infini (objet 50001, type 82).
SHIELD_ID = 50001                  # = INFINITY_SHIELD_ITEM de flavor.env
SHIELD_ICON_FROM = 9484            # « Bouclier Tigré » du client : l'icône est clips/items/82/<g>.swf
GUARDIAN_ID, GUARDIAN_CELL = 9120, 300   # case libre à 3 cases du concasseur, silhouette 100 % visible (check_guardian)
GUARDIAN_LOOK = 606                # NPC_TEMPLATE « Gardien » du client
GUARDIAN_QUESTION = 99150          # réponses 99151 (donner), 99152 (nourrir), 99153 (au revoir)
EXTRA_NPCS: list[dict] = [
    {"id": GUARDIAN_ID, "look": GUARDIAN_LOOK, "map": CRUSHER_MAP, "cell": GUARDIAN_CELL, "orientation": 3,
     "name": "Gardien de l'Infini", "question": str(GUARDIAN_QUESTION)},
]
# Ordre d'application des actions d'une réponse = clé primaire (RESPONSE_ID, ACTION), donc alphabétique :
# INFINITY_SHIELD_FEED / INFINITY_SHIELD_GIVE passent avant LEAVE.
EXTRA_QUESTIONS: list[dict] = [
    {"id": GUARDIAN_QUESTION,
     "text": "Brise des équipements au concasseur : chacun te rend des runes. Donne-les-moi, mon Bouclier de l'Infini les "
             "mangera et gagnera des rangs, jusqu'au rang 1000.",
     "responses": [(GUARDIAN_QUESTION + 1, "Donne-moi le Bouclier de l'Infini.", [["INFINITY_SHIELD_GIVE"], ["LEAVE"]]),
                   (GUARDIAN_QUESTION + 2, "Nourris mon bouclier avec toutes mes runes.", [["INFINITY_SHIELD_FEED"], ["LEAVE"]]),
                   (GUARDIAN_QUESTION + 3, "À bientôt !", ["LEAVE"])]},
]
SHIELD_NAME = "Bouclier de l'Infini"
SHIELD_DESCRIPTION = ("Ce bouclier mange les runes que tu lui donnes et gagne des rangs, jusqu'au rang 1000 : "
                      "vitalité, puissance et prospection grandissent avec lui. Il est lié à ton compte.")
EXTRA_ITEM_TEXTS: dict[int, dict] = {  # icône (g) et drapeaux du « Bouclier Tigré » ; effet 2001 : mod MOD_RADIANT
    SHIELD_ID: {"n": SHIELD_NAME, "t": 82, "d": SHIELD_DESCRIPTION, "ep": 1, "g": 39, "l": 1, "wd": True, "fm": True,
                "w": 1, "p": 0},
}

FIRST_NPC_ID = 9101
FIRST_DIALOG_ID = 99101

# Emplacements du marché (carte 952) : fixés sur l'aperçu de la carte (render_map.py), vérifiés par `check_layout`.
# Trois rangées décalées (rangée r, colonne k du losange) de cases libres, sans objet, loin des sorties de carte.
SLOT_ROWS = {6: [2, 4, 6, 8, 12], 10: [1, 3, 5, 7, 9, 11], 14: [2, 4, 6, 8, 12]}
# Porte de la maison du concasseur : le dump n'a pas le déclencheur d'entrée (seule la sortie 2026:383 -> 709:314 existe)
CRUSHER_LINKS = [(709, 314, 2026, 383)]  # (carte, case, carte d'arrivée, case d'arrivée)


# --------------------------------------------------------------------------------------------------------------------
# Lecture du seed (INSERT multi-lignes de convert_starloco.py : un tuple par ligne)
# --------------------------------------------------------------------------------------------------------------------
TOKEN = re.compile(r"\s*(?:'((?:[^'\\]|\\.)*)'|(-?\d+)|(NULL))\s*,?")
ESCAPE = re.compile(r"\\(.)")


def default_seed() -> str:
    try:
        common = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                                check=True, capture_output=True, text=True).stdout.strip()
        main = Path(common).parent / "build" / "seed-araknemu.sql"
        if main.is_file():
            return str(main)
    except (OSError, subprocess.CalledProcessError):
        pass
    return str(ROOT / "build" / "seed-araknemu.sql")


def parse_tuple(line: str) -> list:
    """`(1, 'a\\'b', NULL),` -> [1, "a'b", None]."""
    line = line.strip()
    body = line[1:line.rindex(")")]
    values, pos = [], 0
    while pos < len(body):
        m = TOKEN.match(body, pos)
        if not m:
            raise ValueError(f"tuple illisible : {line[:120]}")
        if m.group(1) is not None:
            values.append(ESCAPE.sub(lambda e: {"n": "\n", "r": "\r", "t": "\t", "0": "\0"}.get(e.group(1), e.group(1)),
                                     m.group(1)))
        elif m.group(2) is not None:
            values.append(int(m.group(2)))
        else:
            values.append(None)
        pos = m.end()
    return values


def read_seed(path: str, wanted: dict[str, callable | None]) -> dict[str, list[list]]:
    """Lignes des tables demandées ; `wanted[table]` = filtre sur le début de ligne (None = tout garder)."""
    rows: dict[str, list[list]] = {t: [] for t in wanted}
    table = None
    insert = re.compile(r"^INSERT INTO `([^`]+)`")
    with open(path, encoding="utf-8") as f:
        for line in f:
            m = insert.match(line)
            if m:
                table = m.group(1)
                continue
            if table in wanted and line.startswith("("):
                flt = wanted[table]
                if flt is None or flt(line):
                    rows[table].append(parse_tuple(line))
            elif not line.startswith("("):
                table = None if line.strip() and not line.startswith("--") else table
    return rows


def effect_tables() -> tuple[dict[int, str], set[int]]:
    """({id d'effet: type}, ids d'effets de caractéristique/spéciaux que le serveur applique) lus dans le code Java."""
    types = {}
    for m in re.finditer(r"^\s*([A-Z0-9_]+)\(\s*(\d+)\s*,\s*Type\.([A-Z]+)\)", (JAVA / "data/constant/Effect.java").read_text(),
                         re.M):
        types[int(m.group(2))] = (m.group(1), m.group(3))
    names = {n: i for i, (n, _) in types.items()}
    handled = set()
    for path, regex in (("game/item/effect/mapping/EffectToCharacteristicMapping.java", r"set\(Effect\.([A-Z0-9_]+),"),
                        ("game/item/effect/mapping/EffectToSpecialMapping.java", r"handlers\.put\(Effect\.([A-Z0-9_]+),")):
        for m in re.finditer(regex, (JAVA / path).read_text()):
            handled.add(names[m.group(1)])
    return {i: t for i, (_, t) in types.items()}, handled


# --------------------------------------------------------------------------------------------------------------------
# Objets vendables
# --------------------------------------------------------------------------------------------------------------------
class Item:
    def __init__(self, ident: int, client: dict, seed: list):
        self.id = ident
        self.client = client
        self.type = client["t"]
        self.level = client["l"]
        self.name = client["n"]
        self.shown_price = client["p"]
        self.effects = [e.split("#") for e in (seed[4] or "").split(",") if e]
        self.weapon_info = seed[9] or ""
        self.seed_price = seed[7]
        self.condition = seed[8] or ""
        self.firework: tuple[int, int] | None = None
        self.new_effects: str | None = None  # ITEM_EFFECTS réécrit (fées d'artifice)

    @property
    def effect_ids(self) -> list[int]:
        return [int(e[0], 16) for e in self.effects]

    def price(self, wear: bool) -> int:
        """Prix d'achat, identique côté serveur et côté client : équipements au moins niveau² x 4."""
        return max(self.shown_price, self.level * self.level * EQUIPMENT_FLOOR) if wear else self.shown_price


def sort_key(it: Item):
    return (it.level, strip_accents(it.name).lower(), it.id)


def strip_accents(s: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")


def load_items(seed_rows: list[list], client_items: dict, client_dir: Path, firework_table: dict[int, tuple[int, int]]) \
        -> tuple[dict[int, Item], dict[int, int]]:
    """Objets connus du client ET du seed, avec le super type de leur type."""
    seed = {r[0]: r for r in seed_rows}
    items = {}
    for ident, c in client_items.items():
        if ident in seed and seed[ident][1] == c["t"]:
            items[ident] = Item(ident, c, seed[ident])
    for ident, (sprite, size) in firework_table.items():
        if ident in items:
            items[ident].firework = (sprite, size)
            items[ident].new_effects = FIREWORK_EFFECT.format(size=size, sprite=sprite)
    return items, {}


def eligible(it: Item, super_of: dict[int, int], types_handled: set[int], effect_type: dict[int, str], client_dir: Path,
             kind: str) -> bool:
    """Règles du plan : connu du client, non éthéré, prix > 0, ni Dofus/quête/clef/document, effet appliqué par le serveur."""
    c = it.client
    sup = super_of.get(it.type)
    if c.get("et") or c["p"] <= 0 or sup not in SUPER_SOLD or it.type in NEVER_SOLD_TYPES or NEVER_SOLD_NAME.search(it.name):
        return False
    ids = it.effect_ids
    if kind == "wear":
        return any(i in types_handled for i in ids)
    if kind == "weapon":
        return bool(it.weapon_info) and any(effect_type.get(i) == "WEAPON" for i in ids)
    if kind == "use":
        if it.type == FIREWORK_TYPE:
            return it.firework is not None
        return any(i in (ADD_LIFE, LEARN_SPELL) or i in ADD_CHARACT_USE for i in ids)
    if kind == "resource":
        return True
    raise ValueError(kind)


def slot_cell(r: int, k: int) -> int:
    return (r // 2) * 29 + (15 if r % 2 else 0) + k


def market_slots() -> list[int]:
    return [slot_cell(r, k) for r, ks in SLOT_ROWS.items() for k in ks]


# --------------------------------------------------------------------------------------------------------------------
# Cartes et itinéraire
# --------------------------------------------------------------------------------------------------------------------
class MapInfo:
    def __init__(self, ident: int, width: int, height: int, data: str):
        self.id, self.width, self.height = ident, width, height
        self.cells = [fm.decode_cell(data[i:i + 10]) for i in range(0, len(data), 10)]
        self.walkable = {i for i, c in enumerate(self.cells) if c["active"] and c["mov"] > 1}
        self.triggers: dict[int, tuple[int, int]] = {}

    def coords(self, cell: int) -> tuple[int, int]:
        w = self.width
        line = cell // (2 * w - 1)
        y = line - (cell - line * (2 * w - 1)) % w
        return (cell - (w - 1) * y) // w, y

    def distance(self, a: int, b: int) -> int:
        (ax, ay), (bx, by) = self.coords(a), self.coords(b)
        return abs(ax - bx) + abs(ay - by)

    def pixel(self, cell: int) -> tuple[float, float]:
        line, col = divmod(cell, 2 * self.width - 1)
        r, k = (line * 2, col) if col < self.width else (line * 2 + 1, col - self.width)
        return 53 * k + (26 if r % 2 else 0), 13.5 * r

    def neighbors(self, cell: int):
        w = self.width
        for d in (w, w - 1, -w, -(w - 1)):  # 4 directions (déplacement le plus restreint : suffisant)
            n = cell + d
            if 0 <= n < len(self.cells) and self.distance(cell, n) == 1:
                yield n

    def reach(self, start: int, blocked=frozenset()) -> set[int]:
        seen, todo = {start}, deque([start])
        while todo:
            cell = todo.popleft()
            for n in self.neighbors(cell):
                if n not in seen and n in self.walkable and n not in self.triggers and n not in blocked:
                    seen.add(n)
                    todo.append(n)
        return seen

    def touches(self, zone: set[int], cell: int) -> bool:
        """Le déclencheur/objet `cell` est atteignable depuis la zone (une case voisine y est, ou lui-même)."""
        return cell in zone or any(n in zone for n in self.neighbors(cell))


def load_world(seed: str, maps: set[int]) -> tuple[dict[int, MapInfo], dict[int, list[tuple[int, int, int, str]]], set[int]]:
    """(cartes demandées, déclencheurs {carte: [(case, carte d'arrivée, case d'arrivée, conditions)]}, cartes à groupes)."""
    pat = re.compile(r"^\((%s)," % "|".join(str(m) for m in sorted(maps)))
    rows = read_seed(seed, {"maps": lambda l: bool(pat.match(l)), "MAP_TRIGGER": None, "MONSTER_GROUP_POSITION": None})
    infos = {r[0]: MapInfo(r[0], r[2], r[3], r[5]) for r in rows["maps"]}
    out: dict[int, list] = defaultdict(list)
    for m, cell, action, args, cond in rows["MAP_TRIGGER"]:
        if action == 0:
            t, tc = (int(x) for x in args.split(",")[:2])
            out[m].append((cell, t, tc, cond or ""))
    for m, cell, dest, dcell in CRUSHER_LINKS:
        out[m] = [t for t in out[m] if t[0] != cell] + [(cell, dest, dcell, "")]
    for m, info in infos.items():
        info.triggers = {c: (t, tc) for c, t, tc, _ in out[m]}
    return infos, out, {r[0] for r in rows["MONSTER_GROUP_POSITION"]}


def find_route(triggers, src_map: int, dst_map: int) -> list[tuple[int, int, int, int]]:
    prev: dict[int, tuple | None] = {src_map: None}
    todo = deque([src_map])
    while todo:
        u = todo.popleft()
        for cell, t, tc, cond in triggers[u]:
            if not cond and t not in prev:
                prev[t] = (u, cell, tc)
                todo.append(t)
    if dst_map not in prev:
        return []
    route, x = [], dst_map
    while prev[x]:
        u, cell, tc = prev[x]
        route.append((u, cell, x, tc))
        x = u
    return route[::-1]


def check_route(seed: str, errors: list[str]) -> list[tuple[int, int, int, int]]:
    """Itinéraire à pied du marché (et du zaap) jusqu'au concasseur : chaque étape vérifiée case par case."""
    out: dict[int, list] = defaultdict(list)
    rows = read_seed(seed, {"MAP_TRIGGER": None})
    for m, cell, action, args, cond in rows["MAP_TRIGGER"]:
        if action == 0:
            t, tc = (int(x) for x in args.split(",")[:2])
            out[m].append((cell, t, tc, cond or ""))
    for m, cell, dest, dcell in CRUSHER_LINKS:
        out[m] = [t for t in out[m] if t[0] != cell] + [(cell, dest, dcell, "")]
    route = find_route(out, MARKET_MAP, CRUSHER_MAP)
    if not route:
        errors.append(f"aucun itinéraire de la carte {MARKET_MAP} à la carte {CRUSHER_MAP} dans MAP_TRIGGER")
        return []
    if not find_route(out, ZAAP_MAP, CRUSHER_MAP):
        errors.append(f"aucun itinéraire de la carte du zaap {ZAAP_MAP} au concasseur")
    infos, _, _ = load_world(seed, {m for m, _, _, _ in route} | {CRUSHER_MAP, MARKET_MAP})
    here = 204  # arrivée sur le marché depuis la carte du zaap (951:231 -> 952:204)
    for m, cell, dst, dcell in route:
        info = infos[m]
        zone = info.reach(here)
        if not info.touches(zone, cell):
            errors.append(f"carte {m} : sortie {cell} inatteignable depuis la case {here}")
        here = dcell
    last = infos[CRUSHER_MAP]
    if not last.touches(last.reach(here), CRUSHER_CELL):
        errors.append(f"carte {CRUSHER_MAP} : la case {CRUSHER_CELL} du concasseur est inatteignable depuis {here}")
    return route


def check_layout(seed: str, slots: list[int], errors: list[str]) -> None:
    infos, triggers, groups = load_world(seed, {MARKET_MAP, ZAAP_MAP})
    m = infos[MARKET_MAP]
    if MARKET_MAP in groups:
        errors.append(f"carte {MARKET_MAP} : groupe de monstres")
    if len(set(slots)) != len(slots):
        errors.append("emplacements en double")
    for c in slots:
        d = m.cells[c]
        if c not in m.walkable or c in m.triggers:
            errors.append(f"emplacement {c} : non praticable ou déclencheur")
        if d["o1"] or d["o2"]:
            errors.append(f"emplacement {c} : objet de décor sur la case")
        if any(m.distance(c, t) < 3 for t in m.triggers):
            errors.append(f"emplacement {c} : à moins de 3 cases d'une sortie")
    for i, a in enumerate(slots):          # silhouettes de ~50 x 54 px (sprite 45 px de large) : jamais l'une sur l'autre
        for b in slots[i + 1:]:
            (ax, ay), (bx, by) = m.pixel(a), m.pixel(b)
            if abs(ax - bx) < 50 and abs(ay - by) < 54:
                errors.append(f"emplacements {a} et {b} : silhouettes qui se chevauchent")
            if m.distance(a, b) < 2:
                errors.append(f"emplacements {a} et {b} : cases voisines")
    free = m.reach(next(iter(sorted(m.walkable - set(m.triggers) - set(slots)))), set(slots))
    for c in m.triggers:
        if not m.touches(free, c):
            errors.append(f"carte {MARKET_MAP} : la sortie {c} n'est plus atteignable une fois les PNJ posés")
    for c in slots:
        if sum(1 for n in m.neighbors(c) if n in free) < 2:
            errors.append(f"emplacement {c} : moins de 2 cases libres autour (PNJ inaccessible)")
    zaap = infos[ZAAP_MAP]
    if not any(zaap.cells[c]["o2"] in ZAAP_GFX or zaap.cells[c]["o1"] in ZAAP_GFX for c in range(len(zaap.cells))):
        errors.append(f"carte {ZAAP_MAP} : zaap introuvable")


# --------------------------------------------------------------------------------------------------------------------
# Génération
# --------------------------------------------------------------------------------------------------------------------
def sell_multiplier(sup: int | None) -> float:
    """Part du prix rendue par un PNJ : 0,1, sauf les ressources (RESOURCE_SELL_RATE : flavor.env, sinon mods/server/mods.env)."""
    if sup != RESOURCE_SUPER:
        return 0.1
    for env in (FLAVOR_DIR / "flavor.env", ROOT / "mods" / "server" / "mods.env"):
        if m := re.search(r'^: "\$\{RESOURCE_SELL_RATE:=([\d.]+)', env.read_text(encoding="utf-8"), re.M):
            return float(m.group(1))
    return 0.1


def build_stores(items: dict[int, Item], super_of: dict[int, int], handled: set[int], effect_type: dict[int, str],
                 errors: list[str]) -> list[dict]:
    """Un dict par PNJ : clef, nom, apparence, accueil, articles triés."""
    stores = []
    for mer in MERCHANTS:
        lst = [it for it in items.values() if it.type in mer["types"]
               and eligible(it, super_of, handled, effect_type, Path(), mer["kind"])]
        lst.sort(key=sort_key if mer["kind"] in ("wear", "weapon") else lambda it: (strip_accents(it.name).lower(), it.id))
        stores.append({**mer, "items": lst, "wear": mer["kind"] in ("wear", "weapon")})
    res = [it for it in items.values() if super_of.get(it.type) == RESOURCE_SUPER
           and eligible(it, super_of, handled, effect_type, Path(), "resource")]
    res.sort(key=lambda it: (strip_accents(it.name).lower(), it.id))
    size = -(-len(res) // len(RESOURCE_MERCHANTS))
    for i, mer in enumerate(RESOURCE_MERCHANTS):
        part = res[i * size:(i + 1) * size]
        first, last = (strip_accents(part[0].name)[0].upper(), strip_accents(part[-1].name)[0].upper())
        stores.append({**mer, "key": f"ressources-{i + 1}", "name": f"{mer['name']} ({first} à {last})", "types": [],
                       "kind": "resource", "items": part, "wear": False})
    return stores


def seed_looks(seed: str) -> dict[int, list]:
    rows = read_seed(seed, {"NPC_TEMPLATE": None})["NPC_TEMPLATE"]
    return {r[0]: r for r in rows}


def check_all(stores: list[dict], looks: dict[int, list], errors: list[str]) -> None:
    seen_look = set()
    owner: dict[int, str] = {}
    for st in stores:
        if st["look"] not in looks:
            errors.append(f"{st['key']} : apparence {st['look']} absente du seed")
        gfx = looks[st["look"]][1] if st["look"] in looks else None
        if gfx in seen_look:
            errors.append(f"{st['key']} : apparence (gfx {gfx}) déjà prise par un autre marchand")
        seen_look.add(gfx)
        if not st["items"]:
            errors.append(f"{st['key']} : boutique vide")
        for it in st["items"]:
            if it.id in owner and owner[it.id] != st["key"]:
                errors.append(f"objet {it.id} vendu par {owner[it.id]} et {st['key']}")
            owner[it.id] = st["key"]
            price = it.price(st["wear"])
            mult = sell_multiplier(RESOURCE_SUPER if st["kind"] == "resource" else None)
            # Ressource reprise au prix plein : opération neutre, jamais un gain
            if price < int(mult * price) or (mult < 1 and price <= int(mult * price)) or price <= 0:
                errors.append(f"objet {it.id} : prix d'achat {price} <= prix de revente {int(mult * price)}")
            if it.type == KEY_TYPE or it.type in NEVER_SOLD_TYPES:
                errors.append(f"objet {it.id} : type {it.type} interdit en boutique")


def chunks(seq, n):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def npc_ids(stores: list[dict]) -> list[int]:
    return [FIRST_NPC_ID + i for i in range(len(stores))]


def build_merchants_sql(stores: list[dict], looks: dict[int, list], slots: list[int]) -> str:
    sql = bf.sql
    out = ["-- GÉNÉRÉ par scripts/build_temporix.py : ne pas modifier à la main. Idempotent (rejoué par reset-db.sh).",
           "-- Marchands de TemporiX : un PNJ par catégorie sur la place du village d'Amakna (carte %d)." % MARKET_MAP, ""]
    prices: dict[int, int] = {}
    for st in stores:
        for it in st["items"]:
            prices[it.id] = it.price(st["wear"])
    seed_price = {}
    for st in stores:
        for it in st["items"]:
            seed_price[it.id] = it.seed_price
    out.append("-- Prix serveur = prix affiché par le client (équipements : au moins niveau² x %d)" % EQUIPMENT_FLOOR)
    todo = [(i, p) for i, p in sorted(prices.items()) if seed_price[i] != p]
    for part in chunks(todo, 150):
        cases = " ".join(f"WHEN {i} THEN {p}" for i, p in part)
        out.append(f"UPDATE ITEM_TEMPLATE SET PRICE = CASE ITEM_TEMPLATE_ID {cases} END "
                   f"WHERE ITEM_TEMPLATE_ID IN ({','.join(str(i) for i, _ in part)});")
    out += ["", "-- Fées d'artifice vendues : effet 654 (taille, 0, sprite de sort), absent du dump StarLoco"]
    fw = sorted({it.id: it for st in stores for it in st["items"] if it.new_effects}.values(), key=lambda it: it.id)
    for it in fw:
        out.append(f"UPDATE ITEM_TEMPLATE SET ITEM_EFFECTS = {sql(it.new_effects)} WHERE ITEM_TEMPLATE_ID = {it.id};")
    ids = npc_ids(stores)
    extra_ids = [n["id"] for n in EXTRA_NPCS]
    all_ids = ",".join(str(i) for i in ids + extra_ids)
    qids = [FIRST_DIALOG_ID + i for i in range(len(stores))] + [q["id"] for q in EXTRA_QUESTIONS]
    rids = [q for q in qids[:len(stores)]] + [r[0] for q in EXTRA_QUESTIONS for r in q["responses"]]
    out += ["", f"DELETE FROM NPC WHERE NPC_ID IN ({all_ids});",
            f"DELETE FROM NPC_TEMPLATE WHERE NPC_TEMPLATE_ID IN ({all_ids});",
            f"DELETE FROM NPC_QUESTION WHERE QUESTION_ID IN ({','.join(map(str, qids))});",
            f"DELETE FROM NPC_RESPONSE_ACTION WHERE RESPONSE_ID IN ({','.join(map(str, rids))});", ""]
    for st, nid, cell, qid in zip(stores, ids, slots, qids):
        out.append(f"-- {st['name']} ({len(st['items'])} articles) : apparence du PNJ {st['look']}")
        out.append("INSERT INTO NPC_TEMPLATE (NPC_TEMPLATE_ID, GFXID, SCALE_X, SCALE_Y, SEX, COLOR1, COLOR2, COLOR3, ACCESSORIES, "
                   f"EXTRA_CLIP, CUSTOM_ARTWORK, STORE_ITEMS) SELECT {nid}, GFXID, SCALE_X, SCALE_Y, SEX, COLOR1, COLOR2, COLOR3, "
                   f"ACCESSORIES, EXTRA_CLIP, CUSTOM_ARTWORK, {sql(','.join(str(it.id) for it in st['items']))} "
                   f"FROM NPC_TEMPLATE WHERE NPC_TEMPLATE_ID = {st['look']};")
        out.append(f"INSERT INTO NPC (NPC_ID, NPC_TEMPLATE_ID, MAP_ID, CELL_ID, ORIENTATION, QUESTIONS) "
                   f"VALUES ({nid}, {nid}, {MARKET_MAP}, {cell}, 3, '{qid}');")
        out.append(f"INSERT INTO NPC_QUESTION (QUESTION_ID, RESPONSE_IDS, PARAMETERS, CONDITIONS) VALUES ({qid}, '{qid}', '', '');")
        out.append(f"INSERT INTO NPC_RESPONSE_ACTION (RESPONSE_ID, ACTION, ARGUMENTS) VALUES ({qid}, 'LEAVE', '');")
    for n in EXTRA_NPCS:  # morceau F : PNJ hors boutique
        out.append(f"-- {n['name']}")
        out.append("INSERT INTO NPC_TEMPLATE (NPC_TEMPLATE_ID, GFXID, SCALE_X, SCALE_Y, SEX, COLOR1, COLOR2, COLOR3, ACCESSORIES, "
                   f"EXTRA_CLIP, CUSTOM_ARTWORK, STORE_ITEMS) SELECT {n['id']}, GFXID, SCALE_X, SCALE_Y, SEX, COLOR1, COLOR2, COLOR3, "
                   f"ACCESSORIES, EXTRA_CLIP, CUSTOM_ARTWORK, NULL FROM NPC_TEMPLATE WHERE NPC_TEMPLATE_ID = {n['look']};")
        out.append(f"INSERT INTO NPC (NPC_ID, NPC_TEMPLATE_ID, MAP_ID, CELL_ID, ORIENTATION, QUESTIONS) "
                   f"VALUES ({n['id']}, {n['id']}, {n['map']}, {n['cell']}, {n.get('orientation', 1)}, '{n['question']}');")
    for q in EXTRA_QUESTIONS:
        out.append(f"INSERT INTO NPC_QUESTION (QUESTION_ID, RESPONSE_IDS, PARAMETERS, CONDITIONS) VALUES ({q['id']}, "
                   f"'{';'.join(str(r[0]) for r in q['responses'])}'" + ", '', '');")
        for rid, _label, action in q["responses"]:
            for act in bf.actions_of(action):
                out.append("INSERT INTO NPC_RESPONSE_ACTION (RESPONSE_ID, ACTION, ARGUMENTS) VALUES "
                           f"({rid}, {sql(act[0])}, {sql(act[1] if len(act) > 1 else '')});")
    out += ["", "-- Accès à pied au concasseur : le dump n'a pas la porte d'entrée de la maison (carte 709)"]
    for m, cell, dest, dcell in CRUSHER_LINKS:
        out.append(f"DELETE FROM MAP_TRIGGER WHERE MAP_ID = {m} AND CELL_ID = {cell};")
        out.append(f"INSERT INTO MAP_TRIGGER (MAP_ID, CELL_ID, ACTION, ARGUMENTS, CONDITIONS) VALUES ({m}, {cell}, 0, '{dest},{dcell}', '');")
    return "\n".join(out) + "\n"


def build_shield_sql() -> str:
    """Objet 50001 : rang 1 (effet 2001 = rang, points, centièmes ; vitalité 8, dommages 2 %). Idempotent."""
    effects = "7d1#1#0#0#0d0+1,7d#8#0#0#0d0+8,8a#2#0#0#0d0+2"  # InfinityShield.effects(State.START)
    return "\n".join([
        "-- GÉNÉRÉ par scripts/build_temporix.py : ne pas modifier à la main. Idempotent (rejoué par reset-db.sh).",
        "-- Bouclier de l'Infini (type 82, niveau 1, prix 0) : ni dans EQUIPMENT_DROP ni chez un marchand.", "",
        f"DELETE FROM ITEM_TEMPLATE WHERE ITEM_TEMPLATE_ID = {SHIELD_ID};",
        "INSERT INTO ITEM_TEMPLATE (ITEM_TEMPLATE_ID, ITEM_TYPE, ITEM_NAME, ITEM_LEVEL, ITEM_EFFECTS, WEIGHT, ITEM_SET_ID, PRICE, "
        f"CONDITIONS, WEAPON_INFO) VALUES ({SHIELD_ID}, 82, {bf.sql(SHIELD_NAME)}, 1, '{effects}', 1, 0, 0, '', '');", ""])


def check_guardian(seed: str, errors: list[str], client: Path, items: dict, stores: list[dict]) -> None:
    """Gardien : case praticable, hors déclencheur, silhouette visible, sans gêner l'accès au concasseur ni la sortie ;
    objet 50001 absent du seed, des boutiques et de la réserve de drops ; icône du bouclier présente dans le client."""
    import flavor_maps
    import gfx_bounds
    rows = read_seed(seed, {"maps": lambda l: l.startswith(f"({CRUSHER_MAP},")})["maps"]
    infos, out, _ = load_world(seed, {CRUSHER_MAP})
    info = infos[CRUSHER_MAP]
    arrival = 397
    for m, cell, dest, dcell in find_route(out, MARKET_MAP, CRUSHER_MAP):
        if dest == CRUSHER_MAP:
            arrival = dcell
    cells = [flavor_maps.decode_cell(rows[0][5][i:i + 10]) for i in range(0, len(rows[0][5]), 10)]
    ratio = bf.hidden_ratio(cells, info.width, GUARDIAN_CELL, gfx_bounds.object_bounds(str(client)))
    if GUARDIAN_CELL not in info.reach(arrival):
        errors.append(f"Gardien : case {GUARDIAN_CELL} non praticable ou inatteignable")
    if GUARDIAN_CELL in info.triggers or GUARDIAN_CELL == CRUSHER_CELL:
        errors.append(f"Gardien : case {GUARDIAN_CELL} est un déclencheur ou le concasseur")
    if ratio > bf.NPC_HIDDEN_MAX:
        errors.append(f"Gardien : caché à {ratio:.0%} par le décor")
    zone = info.reach(arrival, blocked=frozenset({GUARDIAN_CELL}))
    if not info.touches(zone, CRUSHER_CELL):
        errors.append("Gardien : bouche l'accès au concasseur")
    for exit_cell in info.triggers:
        if not info.touches(zone, exit_cell) and exit_cell not in zone:
            errors.append(f"Gardien : bouche l'accès à la sortie {exit_cell}")
    if SHIELD_ID in {r[0] for r in read_seed(seed, {"ITEM_TEMPLATE": None})["ITEM_TEMPLATE"]} or SHIELD_ID in items:
        errors.append(f"objet {SHIELD_ID} déjà dans le seed")
    if any(it.id == SHIELD_ID for st in stores for it in st["items"]):
        errors.append(f"objet {SHIELD_ID} chez un marchand")
    if not (client / "clips" / "items" / "82" / f"{EXTRA_ITEM_TEXTS[SHIELD_ID]['g']}.swf").exists():
        errors.append("icône du Bouclier de l'Infini absente du client")


def key_actions(seed: str, items: dict[int, Item], super_of: dict[int, int]) -> tuple[list[tuple], list[int]]:
    """Lignes REM_OBJECT consommant une clef (type 84) : [(réponse, objet, arguments)] ; les autres (197, 4614, 4615) restent."""
    rows = read_seed(seed, {"NPC_RESPONSE_ACTION": lambda l: "REM_OBJECT" in l, "ITEM_TEMPLATE": None,
                            "NPC_QUESTION": lambda l: "PO=" in l})
    types = {r[0]: r[1] for r in rows["ITEM_TEMPLATE"]}
    keys = []
    for rid, action, args in rows["NPC_RESPONSE_ACTION"]:
        if action == "REM_OBJECT" and types.get(int(args.split(",")[0])) == KEY_TYPE:
            keys.append((rid, int(args.split(",")[0]), args))
    cond = []
    for qid, _resp, _par, conditions in rows["NPC_QUESTION"]:
        if conditions and any(types.get(int(x)) == KEY_TYPE for x in re.findall(r"PO=(\d+)", conditions)):
            cond.append(qid)
    return sorted(keys), sorted(cond)


def build_dungeons_sql(seed: str, items: dict[int, Item], super_of: dict[int, int]) -> tuple[str, list[tuple]]:
    keys, cond_questions = key_actions(seed, items, super_of)
    rows = read_seed(seed, {"NPC_QUESTION": lambda l: any(f"({q}," in l for q in cond_questions)})["NPC_QUESTION"]
    out = ["-- GÉNÉRÉ par scripts/build_temporix.py : ne pas modifier à la main. Idempotent.",
           "-- Donjons sans clef : les réponses de PNJ restent visibles et téléportent, sans consommer la clef.",
           "-- Les consommations non-clef (Ongle de Chevaucheur de Karne 382, Pomme de pik, Liste de jouets) sont conservées.", ""]
    for part in chunks(keys, 12):
        out.append("DELETE FROM NPC_RESPONSE_ACTION WHERE ACTION = 'REM_OBJECT' AND (" + " OR ".join(
            f"(RESPONSE_ID = {r} AND ARGUMENTS = {bf.sql(a)})" for r, _i, a in part) + ");")
    for qid, resp, par, conditions in rows:
        new = "&".join(x for x in conditions.split("&") if not (x.startswith("PO=") and
                                                                 items_type_is_key(seed, int(x[3:]))))
        out.append(f"UPDATE NPC_QUESTION SET CONDITIONS = {bf.sql(new)} WHERE QUESTION_ID = {qid} AND CONDITIONS = {bf.sql(conditions)};")
    return "\n".join(out) + "\n", keys


_KEY_IDS: set[int] | None = None


def items_type_is_key(seed: str, ident: int) -> bool:
    global _KEY_IDS
    if _KEY_IDS is None:
        _KEY_IDS = {r[0] for r in read_seed(seed, {"ITEM_TEMPLATE": None})["ITEM_TEMPLATE"] if r[1] == KEY_TYPE}
    return ident in _KEY_IDS


def build_texts(stores: list[dict]) -> dict[str, str]:
    """Textes client : mod `flavor-texts` (code identique à celui de flotte) + données des marchands (71-merchants-N.as)."""
    lines = ["// --- build_temporix.py : marchands de TemporiX"]
    for st in stores:
        for it in st["items"]:
            price = it.price(st["wear"])
            if price != it.shown_price:
                lines.append(f'_global.LDDF.ft.IP["{it.id}"] = {price};')
    ids = npc_ids(stores)
    for i, (st, nid) in enumerate(zip(stores, ids)):
        qid = FIRST_DIALOG_ID + i
        lines.append(f'_global.LDDF.ft.N["{nid}"] = {bf.as2({"n": st["name"], "a": [1, 3]})};')
        lines.append(f'_global.LDDF.ft.DQ["{qid}"] = {bf.as2(st["greeting"])};')
        lines.append(f'_global.LDDF.ft.DR["{qid}"] = {bf.as2("À bientôt !")};')
    for n in EXTRA_NPCS:
        lines.append(f'_global.LDDF.ft.N["{n["id"]}"] = {bf.as2({"n": n["name"], "a": n.get("actions", [3])})};')
    for q in EXTRA_QUESTIONS:
        lines.append(f'_global.LDDF.ft.DQ["{q["id"]}"] = {bf.as2(q["text"])};')
        for rid, label, _ in q["responses"]:
            lines.append(f'_global.LDDF.ft.DR["{rid}"] = {bf.as2(label)};')
    for ident, data in sorted(EXTRA_ITEM_TEXTS.items()):
        lines.append(f'_global.LDDF.ft.I["{ident}"] = {bf.as2(data)};')
    gen = "GÉNÉRÉ par scripts/build_flavor.py depuis flavors/<jeu>/content/*.json"
    files = {"70-flavor-texts.as": bf.as2_file().replace(gen, "GÉNÉRÉ par scripts/build_temporix.py")}
    for name, text in bf.as2_data_files("merchants", lines).items():
        files[name] = text.replace(gen, "GÉNÉRÉ par scripts/build_temporix.py")
    return files


def summary(stores, keys, route, slots) -> str:
    out = [f"Marché : carte {MARKET_MAP} ({len(stores)} PNJ)"]
    for st, nid, cell in zip(stores, npc_ids(stores), slots):
        el = "EL" + "|".join(f"{it.id};{','.join('#'.join(e) for e in it.effects)}" for it in st["items"])
        out.append(f"  {nid} case {cell:3d} {st['name']:55s} {len(st['items']):4d} articles, paquet EL {len(el)} octets")
    out.append(f"Donjons : {len(keys)} lignes de clef supprimées")
    out.append("Itinéraire : " + " ; ".join(f"{m}:{c}->{d}:{dc}" for m, c, d, dc in route) + f" ; concasseur {CRUSHER_MAP}:{CRUSHER_CELL}")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", default=default_seed())
    ap.add_argument("--client", default=bf.default_client())
    ap.add_argument("--check", action="store_true", help="échoue si les fichiers générés ne sont pas à jour")
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--out", help="écrit dans ce dossier au lieu du dépôt")
    args = ap.parse_args()
    client = Path(args.client)
    if not Path(args.seed).is_file():
        sys.exit(f"seed absent : {args.seed} (python3 scripts/convert_starloco.py)")
    rows = read_seed(args.seed, {"ITEM_TEMPLATE": None, "ITEM_TYPE": None})
    super_of = {r[0]: r[2] for r in rows["ITEM_TYPE"]}
    client_items = bf.client_items(client / "data" / "lang" / "swf")
    items, _ = load_items(rows["ITEM_TEMPLATE"], client_items, client, FIREWORKS)
    effect_type, handled = effect_tables()
    errors: list[str] = []
    stores = build_stores(items, super_of, handled, effect_type, errors)
    looks = seed_looks(args.seed)
    slots = market_slots()
    if len(slots) < len(stores):
        errors.append(f"{len(stores)} PNJ pour {len(slots)} emplacements")
    check_all(stores, looks, errors)
    check_layout(args.seed, slots, errors)
    check_guardian(args.seed, errors, client, items, stores)
    route = check_route(args.seed, errors)
    for st in stores:  # icônes : un objet sans icône s'afficherait vide
        for it in st["items"]:
            if not (client / "clips" / "items" / str(it.type) / f"{it.client['g']}.swf").exists():
                errors.append(f"objet {it.id} : icône absente du client")
                break
    dungeons, keys = build_dungeons_sql(args.seed, items, super_of)
    if errors:
        sys.exit("ÉCHEC :\n  " + "\n  ".join(errors[:40]))
    outputs = {FLAVOR_DIR / "sql" / "100-merchants.sql": build_merchants_sql(stores, looks, slots),
               FLAVOR_DIR / "sql" / "110-dungeons.sql": dungeons,
               FLAVOR_DIR / "sql" / "120-infinity-shield.sql": build_shield_sql()}
    for name, text in build_texts(stores).items():
        outputs[FLAVOR_DIR / "client" / "as2" / name] = text
    if args.summary:
        print(summary(stores, keys, route, slots))
    if args.out:
        for path, text in outputs.items():
            dst = Path(args.out) / path.name
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(text, encoding="utf-8")
        return 0
    as2_dir = FLAVOR_DIR / "client" / "as2"
    stale = [p for p in as2_dir.glob("71-merchants-*.as") if p not in outputs]
    bad = [p for p, t in outputs.items() if not p.exists() or p.read_text(encoding="utf-8") != t] + stale
    if args.check:
        for p in bad:
            print(f"pas à jour : {p.relative_to(ROOT)}")
        return 1 if bad else 0
    for p in stale:
        p.unlink()
    for p, t in outputs.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists() or p.read_text(encoding="utf-8") != t:
            p.write_text(t, encoding="utf-8")
            print(f"écrit : {p.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
