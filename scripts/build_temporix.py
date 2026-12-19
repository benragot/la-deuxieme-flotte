#!/usr/bin/env python3
"""Marchands et donjons sans clef de Dofus TemporiX (voir docs/flavors.md).

Sorties (générées, versionnées, ne pas modifier à la main) :
  - flavors/temporix/sql/100-merchants.sql : prix serveur = prix affiché, effet des fées d'artifice, PNJ marchands
    (un par catégorie) et Gardien de l'Infini dans le hall du Palais des Lacs (10853), potions pour y aller, leurs questions de dialogue ;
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
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_flavor as bf  # noqa: E402
import flavor_maps as fm  # noqa: E402
from dofusbot.testkit import rune_table  # noqa: E402
from dofusbot.world import RESTRICTED, GameMap, Trigger  # noqa: E402

ROOT = bf.ROOT
FLAVOR_DIR = ROOT / "flavors" / "temporix"
JAVA = ROOT / "server" / "src" / "main" / "java" / "fr" / "quatrevieux" / "araknemu"

# --------------------------------------------------------------------------------------------------------------------
# Cartes : tout est dans le hall du Palais des Lacs (maison 1051 du client, montagne des Koalaks, porte 9015:207).
# --------------------------------------------------------------------------------------------------------------------
MARKET_MAP = 10853
ARRIVAL_CELL = 403              # case où arrive la porte du palais, et la potion
OLD_MARKET_MAP, OLD_MARKET_CELL = 952, 95      # ancien marché, à côté du zaap d'Amakna : PNJ aux potions
ASTRUB_MAP, ASTRUB_CELL = 7411, 182            # zaap d'Astrub : PNJ aux potions pour les nouveaux personnages
START_MAP, START_CELL = 10300, 293             # statue d'Incarnam (10300:320), départ de toutes les classes : PNJ aux potions
ZAAP_MAP, ZAAP_CELL = 951, 245                 # retour du palais : carte du zaap d'Amakna

# --------------------------------------------------------------------------------------------------------------------
# Super types d'objets (SuperType.java) que les fabriques du serveur savent créer (GameModule : DefaultItemFactory)
# --------------------------------------------------------------------------------------------------------------------
SUPER_SOLD = {1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12}  # jamais Dofus (13) ni objets de quête (14)
NEVER_SOLD_TYPES = {23, 24, 25, 80, 84, 78, 90, 26, 83, 85, 97, 91, 92, 113}  # Dofus, quête, documents, missions, clefs,
# runes (rendues par le concasseur), fantômes de familier, potions de forgemagie, pierres d'âme, montures, objets vivants
NEVER_SOLD_NAME = re.compile(r"\((MJ|GM)\)|\bGM\b", re.I)
KEY_TYPE = 84
FIREWORK_TYPE = 74
LEARN_SPELL, FIREWORK, ADD_LIFE = 0x25C, 0x28E, 0x6E
ADD_CHARACT_USE = range(0x25E, 0x264)   # 606..611 : parchemins de caractéristique
FIREWORK_EFFECT = "28e#{size:x}#0#{sprite:x}#0d0+0"  # [taille, 0, sprite de sort] (FireworkEffect / LaunchFirework)
EQUIPMENT_FLOOR = 4  # prix plancher des équipements = niveau² x 4 (et au moins leur poids en runes : crush_weight)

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

# Morceau F : Gardien de l'Infini et Bouclier de l'Infini (objet 50001, type 82).
SHIELD_ID = 50001                  # = INFINITY_SHIELD_ITEM de flavor.env
GUARDIAN_ID, GUARDIAN_CELL = 9120, 297
GUARDIAN_LOOK = 606                # NPC_TEMPLATE « Gardien » du client
GUARDIAN_QUESTION = 99150          # réponses 99151 (donner), 99152 (nourrir), 99153 (au revoir), 99154 (concasseur)
POTION_ID = 50002                  # téléporte au palais (effet 601 : carte, case ; le client connaît l'effet et ne l'affiche pas)
ALCHEMIST_ID, ALCHEMIST_CELL, ALCHEMIST_LOOK = 9121, 416, 557
ALCHEMIST_QUESTION = 99160
EXTRA_NPCS: list[dict] = [         # `template` : PNJ déjà décrit, posé une fois de plus
    {"id": GUARDIAN_ID, "look": GUARDIAN_LOOK, "map": MARKET_MAP, "cell": GUARDIAN_CELL, "orientation": 3,
     "name": "Gardien de l'Infini", "question": str(GUARDIAN_QUESTION)},
    {"id": ALCHEMIST_ID, "look": ALCHEMIST_LOOK, "map": MARKET_MAP, "cell": ALCHEMIST_CELL, "orientation": 3,
     "name": "Alchimiste du Palais", "question": str(ALCHEMIST_QUESTION)},
    {"id": ALCHEMIST_ID + 1, "template": ALCHEMIST_ID, "map": OLD_MARKET_MAP, "cell": OLD_MARKET_CELL, "orientation": 3,
     "question": str(ALCHEMIST_QUESTION)},
    {"id": ALCHEMIST_ID + 2, "template": ALCHEMIST_ID, "map": ASTRUB_MAP, "cell": ASTRUB_CELL, "orientation": 1,
     "question": str(ALCHEMIST_QUESTION)},
    {"id": ALCHEMIST_ID + 3, "template": ALCHEMIST_ID, "map": START_MAP, "cell": START_CELL, "orientation": 3,
     "question": str(ALCHEMIST_QUESTION)},
]
# Ordre d'application des actions d'une réponse = clé primaire (RESPONSE_ID, ACTION), donc alphabétique :
# INFINITY_SHIELD_FEED / INFINITY_SHIELD_GIVE passent avant LEAVE.
EXTRA_QUESTIONS: list[dict] = [
    {"id": GUARDIAN_QUESTION,
     "text": "Brise des équipements au concasseur : chacun te rend des runes. Donne-les-moi, mon Bouclier de l'Infini les "
             "mangera et gagnera des rangs, jusqu'au rang 1000.",
     "responses": [(GUARDIAN_QUESTION + 4, "Ouvre-moi le concasseur.", ["CRUSHER"]),
                   (GUARDIAN_QUESTION + 1, "Donne-moi le Bouclier de l'Infini.", [["INFINITY_SHIELD_GIVE"], ["LEAVE"]]),
                   (GUARDIAN_QUESTION + 2, "Nourris mon bouclier avec toutes mes runes.", [["INFINITY_SHIELD_FEED"], ["LEAVE"]]),
                   (GUARDIAN_QUESTION + 3, "À bientôt !", ["LEAVE"])]},
    {"id": ALCHEMIST_QUESTION,
     "text": "Les marchands et le Gardien de l'Infini sont tous au Palais des Lacs, dans la montagne des Koalaks. "
             "Une gorgée de ma potion et tu y es. C'est cadeau !",
     "responses": [(ALCHEMIST_QUESTION + 1, "Donne-moi 10 potions.", [["ADD_OBJECTS", f"{POTION_ID},10"], ["LEAVE"]]),
                   # visible seulement au palais (TELEPORT « carte du PNJ>carte,case »)
                   (ALCHEMIST_QUESTION + 2, "Ramène-moi au zaap d'Amakna.",
                    [["LEAVE"], ["TELEPORT", f"{MARKET_MAP}>{ZAAP_MAP},{ZAAP_CELL}"]]),
                   (ALCHEMIST_QUESTION + 3, "À bientôt !", ["LEAVE"])]},
]
POTION_NAME = "Potion du Palais des Lacs"
SHIELD_NAME = "Bouclier de l'Infini"
SHIELD_DESCRIPTION = ("Ce bouclier mange les runes que tu lui donnes et gagne des rangs, jusqu'au rang 1000 : "
                      "vitalité, puissance et prospection grandissent avec lui. Il est lié à ton compte.")
EXTRA_ITEM_TEXTS: dict[int, dict] = {  # icône (g) et drapeaux du « Bouclier Tigré » ; effet 2001 : mod MOD_RADIANT
    SHIELD_ID: {"n": SHIELD_NAME, "t": 82, "d": SHIELD_DESCRIPTION, "ep": 1, "g": 39, "l": 1, "wd": True, "fm": True,
                "w": 1, "p": 0},
    POTION_ID: {"n": POTION_NAME, "t": 12, "d": "Cette potion téléporte au Palais des Lacs, chez les marchands et le Gardien "
                "de l'Infini.", "ep": 1, "g": 144, "l": 1, "wd": True, "fm": True, "w": 1, "u": True, "p": 0},
}
# Familiers maison vendus par la Marchande de familiers : (numéro, nom, gfx d'un familier du client, prix, effets, texte).
# PA = 6f (111), PM = 80 (128), PO = 75 (117).
PETS = [
    (50003, "Croum du Temps", 15, 100_000, "6f#1#0#0#0d0+1", "+1 PA"),
    (50004, "Dragoune des Lacs", 48, 500_000, "80#1#0#0#0d0+1,75#1#0#0#0d0+1", "+1 PM et +1 PO"),
    (50005, "Fëanor de l'Infini", 45, 1_000_000, "6f#1#0#0#0d0+1,80#1#0#0#0d0+1,75#1#0#0#0d0+1", "+1 PA, +1 PM et +1 PO"),
]
for _id, _name, _gfx, _price, _fx, _txt in PETS:
    EXTRA_ITEM_TEXTS[_id] = {"n": _name, "t": 18, "d": f"Un compagnon du Palais des Lacs : {_txt}.", "ep": 1, "g": _gfx,
                             "l": 1, "wd": True, "fm": True, "w": 10, "c": "PZ=1", "p": _price}


def pet_items() -> list:
    return [Item(i, EXTRA_ITEM_TEXTS[i], [i, 18, n, 1, fx, 10, 0, p, "", ""]) for i, n, _g, p, fx, _t in PETS]

FIRST_NPC_ID = 9101
FIRST_DIALOG_ID = 99101

# Emplacements des marchands dans le hall : fixés sur l'aperçu de la carte (render_map.py --grid), vérifiés par `check_layout`.
SLOTS = [182, 183, 237, 240, 241, 294, 295, 296, 298, 299, 300, 352, 356, 358, 360, 410]


# --------------------------------------------------------------------------------------------------------------------
# Lecture du seed (INSERT multi-lignes de convert_starloco.py : un tuple par ligne)
# --------------------------------------------------------------------------------------------------------------------
TOKEN = re.compile(r"\s*(?:'((?:[^'\\]|\\.)*)'|(-?\d+)|(NULL))\s*,?")
ESCAPE = re.compile(r"\\(.)")


def default_seed() -> str:
    seed = bf.main_checkout() / "build" / "seed-araknemu.sql"
    return str(seed if seed.is_file() else ROOT / "build" / "seed-araknemu.sql")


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


def rune_weights() -> dict[int, float]:
    """Effet d'objet -> poids en centièmes de point d'un point de bonus (RuneTable.java)."""
    ids = {n: int(i) for n, i in re.findall(r"^\s*([A-Z0-9_]+)\(\s*(\d+)\s*,\s*Type", (JAVA / "data/constant/Effect.java").read_text(), re.M)}
    weights = {ids[effect]: rune_table()[int(rune)][1] / rune_table()[int(rune)][0]
               for rune, effect in re.findall(r"add\((\d+), Effect\.(\w+),", (JAVA / "game/exploration/crusher/RuneTable.java").read_text())}
    weights[112] = weights[121]  # même caractéristique (RuneTable#forEffect)
    return weights


RUNE_WEIGHTS = rune_weights()


def crush_weight(effects: str) -> float:
    """Poids moyen, en centièmes de point de bouclier, des runes rendues par le concasseur (CrusherService : 65 % en moyenne)."""
    bonuses = []
    for e in filter(None, (effects or "").split(",")):
        f = [int(x or "0", 16) for x in e.split("#")[:3]]
        if f[0] in RUNE_WEIGHTS and f[1] > 0:
            bonuses.append(((f[1] + max(f[1:])) / 2 * RUNE_WEIGHTS[f[0]], RUNE_WEIGHTS[f[0]]))
    # jamais brisé pour rien : au moins une rune
    return max(0.65 * sum(b[0] for b in bonuses), max((b[1] for b in bonuses), default=0))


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
        self.crush_weight = crush_weight(seed[4])
        self.weapon_info = seed[9] or ""
        self.seed_price = seed[7]
        self.firework: tuple[int, int] | None = None
        self.new_effects: str | None = None  # ITEM_EFFECTS réécrit (fées d'artifice)

    @property
    def effect_ids(self) -> list[int]:
        return [int(e[0], 16) for e in self.effects]

    def price(self, wear: bool) -> int:
        """Prix d'achat, identique côté serveur et côté client : équipements au moins niveau² x 4 et 100 kamas par point
        de bouclier rendu au concasseur (sinon un familier à 4 kamas vaut 200 points)."""
        return max(self.shown_price, self.level * self.level * EQUIPMENT_FLOOR, round(self.crush_weight)) if wear else self.shown_price


def sort_key(it: Item):
    return (it.level, strip_accents(it.name).lower(), it.id)


def strip_accents(s: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")


def load_items(seed_rows: list[list], client_items: dict) -> dict[int, Item]:
    """Objets connus du client ET du seed."""
    seed = {r[0]: r for r in seed_rows}
    items = {}
    for ident, c in client_items.items():
        if ident in seed and seed[ident][1] == c["t"]:
            items[ident] = Item(ident, c, seed[ident])
    for ident, (sprite, size) in FIREWORKS.items():
        if ident in items:
            items[ident].firework = (sprite, size)
            items[ident].new_effects = FIREWORK_EFFECT.format(size=size, sprite=sprite)
    return items


def eligible(it: Item, super_of: dict[int, int], types_handled: set[int], effect_type: dict[int, str],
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


# --------------------------------------------------------------------------------------------------------------------
# Cartes et itinéraire
# --------------------------------------------------------------------------------------------------------------------
class MapInfo(GameMap):
    decor: list[dict]  # cases décodées (flavor_maps.decode_cell)

    def pixel(self, cell: int) -> tuple[float, float]:
        line, col = divmod(cell, 2 * self.width - 1)
        r, k = (line * 2, col) if col < self.width else (line * 2 + 1, col - self.width)
        return 53 * k + (26 if r % 2 else 0), 13.5 * r

    def touches(self, zone, cell: int) -> bool:
        """Le déclencheur/objet `cell` est atteignable depuis la zone (une case voisine y est, ou lui-même)."""
        return cell in zone or any(self.neighbor(cell, d) in zone for d in RESTRICTED)


def load_world(seed: str, maps: set[int]) -> tuple[dict[int, MapInfo], dict[int, list[tuple[int, int, int, str]]], set[int]]:
    """(cartes demandées, déclencheurs {carte: [(case, carte d'arrivée, case d'arrivée, conditions)]}, cartes à groupes)."""
    pat = re.compile(r"^\((%s)," % "|".join(str(m) for m in sorted(maps)))
    rows = read_seed(seed, {"maps": lambda l: bool(pat.match(l)), "MAP_TRIGGER": None, "MONSTER_GROUP_POSITION": None})
    infos = {}
    for mid, _date, width, height, _key, data, *_ in rows["maps"]:
        infos[mid] = MapInfo.parse(mid, width, height, data)
        infos[mid].decor = [fm.decode_cell(data[i:i + 10]) for i in range(0, len(data), 10)]
    out: dict[int, list] = defaultdict(list)
    for m, cell, action, args, cond in rows["MAP_TRIGGER"]:
        if action == 0:
            t, tc = (int(x) for x in args.split(",")[:2])
            out[m].append((cell, t, tc, cond or ""))
    for m, info in infos.items():
        info.triggers = {c: Trigger(c, t, tc) for c, t, tc, _ in out[m]}
    return infos, out, {r[0] for r in rows["MONSTER_GROUP_POSITION"]}


def check_layout(seed: str, slots: list[int], errors: list[str], client: Path) -> None:
    """Hall du palais (marchands, Gardien, alchimiste) : cases libres, visibles et accessibles, aucune sortie bouchée."""
    import gfx_bounds
    infos, triggers, groups = load_world(seed, {MARKET_MAP} | {n["map"] for n in EXTRA_NPCS})
    bounds = gfx_bounds.object_bounds(str(client))
    for n in EXTRA_NPCS:
        info = infos[n["map"]]
        if n["cell"] not in info.walkable or n["cell"] in info.triggers:
            errors.append(f"PNJ {n['id']} : case {n['cell']} non praticable ou déclencheur")
        if bf.hidden_ratio(info.decor, info.width, n["cell"], bounds) > bf.NPC_HIDDEN_MAX:
            errors.append(f"PNJ {n['id']} : caché par le décor")
    slots = slots + [n["cell"] for n in EXTRA_NPCS if n["map"] == MARKET_MAP]
    m = infos[MARKET_MAP]
    if MARKET_MAP in groups:
        errors.append(f"carte {MARKET_MAP} : groupe de monstres")
    if len(set(slots)) != len(slots):
        errors.append("emplacements en double")
    for c in slots:
        d = m.decor[c]
        if c not in m.walkable or c in m.triggers:
            errors.append(f"emplacement {c} : non praticable ou déclencheur")
        if d["o1"] or d["o2"]:
            errors.append(f"emplacement {c} : objet de décor sur la case")
        if any(m.distance(c, t) < 3 for t in m.triggers):
            errors.append(f"emplacement {c} : à moins de 3 cases d'une sortie")
        if bf.hidden_ratio(m.decor, m.width, c, bounds) > bf.NPC_HIDDEN_MAX:
            errors.append(f"emplacement {c} : caché par le décor")
    for i, a in enumerate(slots):          # silhouettes de ~50 x 54 px (sprite 45 px de large) : jamais l'une sur l'autre
        for b in slots[i + 1:]:
            (ax, ay), (bx, by) = m.pixel(a), m.pixel(b)
            if abs(ax - bx) < 50 and abs(ay - by) < 54:
                errors.append(f"emplacements {a} et {b} : silhouettes qui se chevauchent")
            if m.distance(a, b) < 2:
                errors.append(f"emplacements {a} et {b} : cases voisines")
    free = m.reachable(ARRIVAL_CELL, set(slots))
    for c in m.triggers:
        if not m.touches(free, c):
            errors.append(f"carte {MARKET_MAP} : la sortie {c} n'est plus atteignable une fois les PNJ posés")
    for c in slots:
        if sum(m.neighbor(c, d) in free for d in RESTRICTED) < 2:
            errors.append(f"emplacement {c} : moins de 2 cases libres autour (PNJ inaccessible)")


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


def build_stores(items: dict[int, Item], super_of: dict[int, int], handled: set[int], effect_type: dict[int, str]) -> list[dict]:
    """Un dict par PNJ : clef, nom, apparence, accueil, articles triés."""
    stores = []
    for mer in MERCHANTS:
        lst = [it for it in items.values() if it.type in mer["types"]
               and eligible(it, super_of, handled, effect_type, mer["kind"])]
        lst.sort(key=sort_key if mer["kind"] in ("wear", "weapon") else lambda it: (strip_accents(it.name).lower(), it.id))
        if mer["key"] == "familiers":
            lst = pet_items() + lst
        stores.append({**mer, "items": lst, "wear": mer["kind"] in ("wear", "weapon")})
    res = [it for it in items.values() if super_of.get(it.type) == RESOURCE_SUPER
           and eligible(it, super_of, handled, effect_type, "resource")]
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
           "-- Marchands de TemporiX : un PNJ par catégorie dans le hall du Palais des Lacs (carte %d)." % MARKET_MAP, ""]
    prices: dict[int, int] = {}
    for st in stores:
        for it in st["items"]:
            prices[it.id] = it.price(st["wear"])
    seed_price = {}
    for st in stores:
        for it in st["items"]:
            seed_price[it.id] = it.seed_price
    out.append("-- Prix serveur = prix affiché par le client (équipements : au moins niveau² x %d et leur poids en runes)" % EQUIPMENT_FLOOR)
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
    out.append(f"-- {POTION_NAME}")
    out.append(f"DELETE FROM ITEM_TEMPLATE WHERE ITEM_TEMPLATE_ID = {POTION_ID};")
    out.append("INSERT INTO ITEM_TEMPLATE (ITEM_TEMPLATE_ID, ITEM_TYPE, ITEM_NAME, ITEM_LEVEL, ITEM_EFFECTS, WEIGHT, ITEM_SET_ID, "
               f"PRICE, CONDITIONS, WEAPON_INFO) VALUES ({POTION_ID}, 12, {sql(POTION_NAME)}, 1, "
               f"'259#0#{MARKET_MAP:x}#{ARRIVAL_CELL:x}#0d0+0', 1, 0, 0, '', '');")
    out.append("-- Familiers maison (Marchande de familiers)")
    for ident, name, _g, price, fx, _t in PETS:
        out.append(f"DELETE FROM ITEM_TEMPLATE WHERE ITEM_TEMPLATE_ID = {ident};")
        out.append("INSERT INTO ITEM_TEMPLATE (ITEM_TEMPLATE_ID, ITEM_TYPE, ITEM_NAME, ITEM_LEVEL, ITEM_EFFECTS, WEIGHT, ITEM_SET_ID, "
                   f"PRICE, CONDITIONS, WEAPON_INFO) VALUES ({ident}, 18, {sql(name)}, 1, '{fx}', 10, 0, {price}, '', '');")
    for n in EXTRA_NPCS:  # PNJ hors boutique
        if "template" not in n:
            out.append(f"-- {n['name']}")
            out.append("INSERT INTO NPC_TEMPLATE (NPC_TEMPLATE_ID, GFXID, SCALE_X, SCALE_Y, SEX, COLOR1, COLOR2, COLOR3, ACCESSORIES, "
                       f"EXTRA_CLIP, CUSTOM_ARTWORK, STORE_ITEMS) SELECT {n['id']}, GFXID, SCALE_X, SCALE_Y, SEX, COLOR1, COLOR2, COLOR3, "
                       f"ACCESSORIES, EXTRA_CLIP, CUSTOM_ARTWORK, NULL FROM NPC_TEMPLATE WHERE NPC_TEMPLATE_ID = {n['look']};")
        out.append(f"INSERT INTO NPC (NPC_ID, NPC_TEMPLATE_ID, MAP_ID, CELL_ID, ORIENTATION, QUESTIONS) "
                   f"VALUES ({n['id']}, {n.get('template', n['id'])}, {n['map']}, {n['cell']}, {n.get('orientation', 1)}, '{n['question']}');")
    for q in EXTRA_QUESTIONS:
        out.append(f"INSERT INTO NPC_QUESTION (QUESTION_ID, RESPONSE_IDS, PARAMETERS, CONDITIONS) VALUES ({q['id']}, "
                   f"'{';'.join(str(r[0]) for r in q['responses'])}'" + ", '', '');")
        for rid, _label, action in q["responses"]:
            for act in bf.actions_of(action):
                out.append("INSERT INTO NPC_RESPONSE_ACTION (RESPONSE_ID, ACTION, ARGUMENTS) VALUES "
                           f"({rid}, {sql(act[0])}, {sql(act[1] if len(act) > 1 else '')});")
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


def check_extra_items(seed: str, errors: list[str], client: Path, items: dict) -> None:
    """Objets ajoutés : numéro libre (seed et client), icône présente dans le client."""
    known = {r[0] for r in read_seed(seed, {"ITEM_TEMPLATE": None})["ITEM_TEMPLATE"]} | set(items)
    for ident, data in EXTRA_ITEM_TEXTS.items():
        if ident in known:
            errors.append(f"objet {ident} déjà pris")
        if not (client / "clips" / "items" / str(data["t"]) / f"{data['g']}.swf").exists():
            errors.append(f"objet {ident} : icône absente du client")


def key_actions(seed: str) -> tuple[list[tuple], list[int]]:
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


def build_dungeons_sql(seed: str) -> tuple[str, list[tuple]]:
    keys, cond_questions = key_actions(seed)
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
    for n in (n for n in EXTRA_NPCS if "template" not in n):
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


def summary(stores, keys, slots) -> str:
    out = [f"Marché : carte {MARKET_MAP} ({len(stores)} PNJ)"]
    for st, nid, cell in zip(stores, npc_ids(stores), slots):
        el = "EL" + "|".join(f"{it.id};{','.join('#'.join(e) for e in it.effects)}" for it in st["items"])
        out.append(f"  {nid} case {cell:3d} {st['name']:55s} {len(st['items']):4d} articles, paquet EL {len(el)} octets")
    out.append(f"Donjons : {len(keys)} lignes de clef supprimées")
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
    items = load_items(rows["ITEM_TEMPLATE"], client_items)
    effect_type, handled = effect_tables()
    errors: list[str] = []
    stores = build_stores(items, super_of, handled, effect_type)
    looks = seed_looks(args.seed)
    slots = SLOTS
    if len(slots) < len(stores):
        errors.append(f"{len(stores)} PNJ pour {len(slots)} emplacements")
    check_all(stores, looks, errors)
    check_layout(args.seed, slots, errors, client)
    check_extra_items(args.seed, errors, client, items)
    for st in stores:  # icônes : un objet sans icône s'afficherait vide
        for it in st["items"]:
            if not (client / "clips" / "items" / str(it.type) / f"{it.client['g']}.swf").exists():
                errors.append(f"objet {it.id} : icône absente du client")
                break
    dungeons, keys = build_dungeons_sql(args.seed)
    if errors:
        sys.exit("ÉCHEC :\n  " + "\n  ".join(errors[:40]))
    outputs = {FLAVOR_DIR / "sql" / "100-merchants.sql": build_merchants_sql(stores, looks, slots),
               FLAVOR_DIR / "sql" / "110-dungeons.sql": dungeons,
               FLAVOR_DIR / "sql" / "120-infinity-shield.sql": build_shield_sql()}
    for name, text in build_texts(stores).items():
        outputs[FLAVOR_DIR / "client" / "as2" / name] = text
    if args.summary:
        print(summary(stores, keys, slots))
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
