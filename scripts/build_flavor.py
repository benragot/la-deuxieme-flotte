#!/usr/bin/env python3
"""Compile le contenu d'une flavor (flavors/<jeu>/content/*.json) en données serveur et textes client.

Sorties (générées, versionnées, ne pas modifier à la main) :
  - flavors/<jeu>/sql/100-<contenu>.sql : îles (cartes recyclées isolées du monde Dofus, départ des personnages),
    sorts, monstres, récompenses, groupes. Idempotent : appliqué par reset-db.sh après le seed (make reload-data) ;
  - flavors/<jeu>/client/as2/70-flavor-texts.as : mod client (flag MOD_FLAVOR_TEXTS) qui fournit au client les
    noms et données des nouveaux monstres/sorts et renomme les zones (le client lit ses textes dans data/lang).

Pur et déterministe : mêmes entrées -> mêmes fichiers. Les sprites et races des monstres viennent du client
(`monsters_fr_*.swf`) : il faut le client installé (client/). Assertions d'intégrité : la génération échoue sinon.

Usage : python3 -I scripts/build_flavor.py [--flavor flotte] [--client client/] [--check] [--out dossier [--only île]] [--lenient]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import convert_starloco as c  # noqa: E402
import flavor_maps as fm  # noqa: E402

ROOT = c.ROOT
ELEMENT_DAMAGE = {"neutral": 100, "earth": 97, "fire": 99, "water": 96, "air": 98}
ELEMENT_NAME_FR = {"neutral": "Neutre", "earth": "Terre", "fire": "Feu", "water": "Eau", "air": "Air"}
# Characteristic.id() = ordinal + 8 (base 32 dans MONSTER_TEMPLATE.CHARACTERISTICS)
CHAR = {"pa": 8, "pm": 9, "strength": 10, "wisdom": 12, "chance": 13, "agility": 14, "intelligence": 15,
        "summons": 17, "dodge_pa": 28, "dodge_pm": 29}
RES_FLAT = {"neutral": 30, "earth": 34, "water": 38, "air": 42, "fire": 46}
RES_PCT = {"neutral": 31, "earth": 35, "water": 39, "air": 43, "fire": 47}
# Effets d'objets (Effect.java, hexadécimal dans ITEM_TEMPLATE.ITEM_EFFECTS)
ITEM_STAT = {"strength": 118, "agility": 119, "chance": 123, "wisdom": 124, "vitality": 125, "intelligence": 126,
             "initiative": 174, "crit": 115, "prospection": 176, "flatDamage": 112, "percentDamage": 138, "pa": 111, "po": 117,
             "pm": 128, "heal": 178, "summons": 182, "thorns": 220, "dodge_pa": 160, "dodge_pm": 161,
             "res_earth": 240, "res_water": 241, "res_air": 242, "res_fire": 243, "res_neutral": 244,
             "res_pct_earth": 210, "res_pct_water": 211, "res_pct_air": 212, "res_pct_fire": 213, "res_pct_neutral": 214}
WEAPON_DAMAGE = {"neutral": 100, "earth": 97, "fire": 99, "water": 96, "air": 98, "lifesteal_water": 91,
                 "lifesteal_earth": 92, "lifesteal_air": 93, "lifesteal_fire": 94, "lifesteal_neutral": 95}
HEAL_EFFECT = 110
# Parchemin de sort propre au jeu (`"learns_spell": id`, type 75) : effet 604 (LEARN_SPELL, LearnSpellEffect),
# sort dans le 3e paramètre, comme les parchemins du client (`25c#0#0#<sort>`).
LEARN_SPELL = 604
SCROLL_TYPE = 75
# Fruits d'Écho (5/12) : Friandises consommables (player.fruit.itemType = 42, FruitItem côté serveur) ; bonus permanent
# = caractéristiques tirées de l'objet ; « element » = effet 700 (CHANGE_ATTACK_ELEMENT), paramètre = effet de dégâts
# de l'élément (96-100) : tous les dégâts du mangeur passent dans cet élément. 700 n'est jamais montré au client.
FRUIT_TYPE = 42
CHANGE_ATTACK_ELEMENT = 700
AREA_RE = re.compile(r"[PCXLDTO][a-z]")
CRIT_BONUS = 3       # coup critique d'un sort de monstre : +3 aux dégâts/soins
CRIT_RATE = 50       # 1/50
AI_NAME_MAX = 12     # MONSTER_TEMPLATE.AI VARCHAR(12)
# Actions de réponse PNJ gérées par le serveur (DialogService ; ADD_*, REM_OBJECTS et SAVE_POS : mod quêtes).
# Une seule action de chaque type par réponse (clé primaire RESPONSE_ID, ACTION), appliquées dans l'ordre
# alphabétique : ADD_KAMAS, ADD_OBJECTS, ADD_XP, LEAVE, NEXT, QUEST_*, REM_OBJECT(S), SAVE_POS, TELEPORT.
RESPONSE_ACTIONS = {"NEXT", "LEAVE", "TELEPORT", "REM_OBJECT", "REM_OBJECTS", "ADD_OBJECTS", "ADD_XP", "ADD_KAMAS",
                    "SAVE_POS", "QUEST_START", "QUEST_END"}


LENIENT = False  # --lenient : les garde-fous affichent leurs erreurs sans arrêter la génération (diagnostic)
# Texte à article de lieu en majuscule en milieu de phrase (« vers La Canopée » -> « vers la Canopée »)
ARTICLE_RE = re.compile(r"\b(vers|sur|dans|à|de|jusqu'à) L[ae] [A-ZÉ]")
# Boutiques de PNJ (`"store"` d'un PNJ : nom de catalogue ou liste d'objets). Prix d'achat = ITEM_TEMPLATE.PRICE,
# fixé par `price` pour tout le jeu ; la revente au PNJ suit economy.npc.(resource)SellPriceMultiplier.
STORES = {
    # Tous les parchemins de sort du client 1.29.1 (StarLoco `objectsactions` type 6 : sort appris) : sorts
    # élémentaires, invocations, maîtrises d'armes et sorts spéciaux de classe (« PG=n » : réservé à la classe n,
    # vérifié si player.item.useConditions).
    "spell_scrolls": {"price": 10000, "items": [
        718, 719, 720, 721,                      # Flamiche, Libération, Foudroiement, Invocation d'Arakne
        724, 725, 726, 727, 728, 729, 730, 8087,  # Maîtrises : Bâton, Épée, Arc, Marteau, Baguette, Dagues, Pelle, Hache
        9200, 9201,                              # Invocation de Chaferfu, Cawotte
        731, 6664, 6966, 9916,                   # Brokle (Iop), Félintion (Ecaflip), Poisse (Sram), Laisse spirituelle (Osamodas)
        10506, 10507, 10508, 10509, 10510,       # Flèche de dispersion (Crâ), Retraite anticipée (Enutrof), Mise en garde (Féca),
        10511, 10512, 10513,                     # Mot Lotof (Eniripsa), Ivresse (Pandawa), Douleur partagée (Sacrieur),
                                                 # Arbre de vie (Sadida), Raulebaque (Xélor)
        # Sorts spéciaux connus du client sans parchemin 1.29.1 (Boomerang perfide : parchemin 10605 de la 1.39 ;
        # Marteau de Moon : appris chez un PNJ) : parchemins propres au jeu (`learns_spell`, île de la Ferraille)
        50043, 50044,                            # Boomerang perfide (364), Marteau de Moon (366)
    ]},
}
SUMMON_MAX_SUMMONS = 8  # plafond de `max_summons` (MAX_SUMMONED_CREATURES d'un monstre)


def fail(title: str, errors: list[str]) -> None:
    """Termine la génération sur les erreurs d'un garde-fou (ou, en mode --lenient, les affiche seulement)."""
    if not errors:
        return
    message = f"{title} :\n  " + "\n  ".join(errors)
    if LENIENT:
        print("GARDE-FOU (ignoré, --lenient) " + message)
        return
    sys.exit(message)


def default_client() -> str:
    """Client de référence : $LDDF_CLIENT_DIR, sinon <dépôt>/client, sinon le client du checkout principal (worktree git :
    `git rev-parse --git-common-dir` donne le .git du checkout principal). Jamais CLIENT_DIR de env.sh (client du jeu)."""
    env = os.environ.get("LDDF_CLIENT_DIR")
    if env:
        return env
    if (ROOT / "client").is_dir():
        return str(ROOT / "client")
    try:
        common = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                                check=True, capture_output=True, text=True).stdout.strip()
        main = Path(common).parent / "client"
        if main.is_dir():
            return str(main)
    except (OSError, subprocess.CalledProcessError):
        pass
    return str(ROOT / "client")


def actions_of(action) -> list[list]:
    """Action(s) d'une réponse : ["NEXT", q] | ["LEAVE"] | [["TELEPORT", "m,c"], ["LEAVE"], …]."""
    if action and isinstance(action[0], list):
        return action
    return [action]


def npc_store(n: dict) -> list[int]:
    """Objets vendus par le PNJ (`"store"` : nom de catalogue STORES ou liste d'identifiants), [] sans boutique."""
    store = n.get("store")
    if store is None:
        return []
    return list(STORES[store]["items"]) if isinstance(store, str) else [int(i) for i in store]


def npc_opening(n: dict) -> list[int]:
    """Questions d'ouverture d'un PNJ (NPC.QUESTIONS) : la première dont la condition passe est posée."""
    return n.get("opening") or [n["questions"][0]["id"]]


def b32(n: int) -> str:
    digits = "0123456789abcdefghijklmnopqrstuv"
    if n < 0:
        return "-" + b32(-n)
    out = ""
    while True:
        out = digits[n % 32] + out
        n //= 32
        if n == 0:
            return out


def sql(v) -> str:
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, int):
        return str(v)
    return "'" + str(v).replace("\\", "\\\\").replace("'", "\\'") + "'"


def as2(v) -> str:
    if v is None:
        return "null"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, str):
        return '"' + v.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k}: {as2(x)}" for k, x in v.items()) + "}"
    return "[" + ", ".join(as2(x) for x in v) + "]"


def dice(lo: int, hi: int) -> str:
    return f"1d{hi - lo + 1}+{lo - 1}" if hi > lo else f"0d0+{lo}"


def effect(e: list, crit: bool) -> list:
    """Effet du contenu -> effet client [id, min, max, spécial, durée, proba, dés]."""
    kind = e[0]
    bonus = CRIT_BONUS if crit else 0
    if kind == "damage":
        lo, hi = e[2] + bonus, e[3] + bonus
        return [ELEMENT_DAMAGE[e[1]], lo, hi if hi > lo else None, None, 0, 0, dice(lo, hi)]
    if kind == "steal":  # vol de vie
        lo, hi = e[2] + bonus, e[3] + bonus
        return [WEAPON_DAMAGE["lifesteal_" + e[1]], lo, hi if hi > lo else None, None, 0, 0, dice(lo, hi)]
    if kind == "heal":
        lo, hi = e[1] + bonus, e[2] + bonus
        return [108, lo, hi if hi > lo else None, None, 0, 0, dice(lo, hi)]
    if kind in ("pm_loss", "pa_loss", "pm_bonus", "pa_bonus", "shield"):
        # Bouclier = vitalité temporaire (125) : absorbe N points au total. La réduction 265 s'appliquerait à CHAQUE
        # coup (N x (200 + Intel + boost élément) / 200, ReduceDamageHandler) : un Crabe niv. 9 était intuable au niv. 13.
        eid = {"pm_loss": 127, "pa_loss": 101, "pm_bonus": 128, "pa_bonus": 111, "shield": 125}[kind]
        return [eid, e[1], None, None, e[2], 0, dice(e[1], e[1])]
    if kind in ("po_loss", "damage_pct"):
        eid = {"po_loss": 116, "damage_pct": 138}[kind]
        return [eid, e[1], None, None, e[2], 0, dice(e[1], e[1])]
    if kind == "push":
        return [5, e[1], None, None, 0, 0, ""]
    if kind == "pull":
        return [6, e[1], None, None, 0, 0, ""]
    if kind == "glyph":
        # Glyphe (AddGlyphHandler) : min = sort appliqué au début du tour de qui s'y trouve, max = niveau,
        # spécial = couleur, durée = tours ; taille = zone du sort
        return [401, e[1], 1, e[3] if len(e) > 3 else 2, e[2], 0, ""]
    if kind == "summon":
        return [181, e[1], e[2], None, 0, 0, ""]
    raise ValueError(f"effet inconnu : {e}")


# Portée modifiable (6/12) : les sorts à distance des tireurs, soigneurs et boss (IA propre, hors FER*) subissent
# les retraits/bonus de portée (≈ la moitié des monstres) ; les cogneurs (FERTANK/PUSHER/RUSHER) non.
# Surcharge : "modifiable_range": true|false sur le monstre (tous ses sorts) ou sur le sort.
MODIFIABLE_RANGE_AIS = {"FERKITER", "FERHEALER"}


def mark_modifiable_range(content: dict) -> None:
    spells = {s["id"]: s for s in content.get("spells", [])}
    for m in content.get("monsters", []):
        default = m["ai"] in MODIFIABLE_RANGE_AIS or not m["ai"].startswith("FER")
        for sid in m["spells"]:
            sp = spells.get(sid)
            if sp is not None and "modifiable_range" not in sp:
                sp["modifiable_range"] = bool(m.get("modifiable_range", default)) and sp["range"][1] > 1 \
                    and not sp.get("hidden")


def spell_level(sp: dict) -> list:
    """Sort du contenu -> niveau au format client (20 champs, même ordre qu'Araknemu)."""
    normal = [effect(e, False) for e in sp["effects"]]
    crit = [effect(e, True) for e in sp["effects"]] if any(e[0] in ("damage", "heal", "steal") for e in sp["effects"]) else []
    if sp.get("hidden"):
        crit = []  # sort de glyphe : appliqué tel quel
    areas = sp["area"] * (len(normal) + len(crit))
    return [normal, crit, sp["ap"], sp["range"][0], sp["range"][1], CRIT_RATE if crit else 0, 0,
            False, sp["los"], bool(sp.get("free_cell")), bool(sp.get("modifiable_range")), 0,
            sp["per_turn"], sp["per_target"], sp["cooldown"], areas, [], [], 0, False]


def item_effect(eid: int, lo: int, hi: int) -> str:
    """Effet d'objet Araknemu : `id#min#max#0#dés` en hexadécimal (max 0 et dés fixes si min == max)."""
    if hi > lo:
        return f"{eid:x}#{lo:x}#{hi:x}#0#1d{hi - lo + 1}+{lo - 1}"
    return f"{eid:x}#{lo:x}#0#0#0d0+{lo}"


def item_effects(it: dict) -> str:
    out = []
    for elem, lo, hi in (it.get("weapon") or {}).get("damage", []):
        out.append(item_effect(WEAPON_DAMAGE[elem], lo, hi))
    if it.get("heal"):
        out.append(item_effect(HEAL_EFFECT, it["heal"], it["heal"]))
    for k, (lo, hi) in it.get("stats", {}).items():
        out.append(item_effect(ITEM_STAT[k], lo, hi))
    if it.get("element"):
        # texte = nom de l'élément, affiché par le client (« Tous vos sorts frappent en #4 », mod MOD_FRUITS)
        dmg = ELEMENT_DAMAGE[it["element"]]
        out.append(f"{CHANGE_ATTACK_ELEMENT:x}#{dmg:x}#0#0#{ELEMENT_NAME_FR[it['element']]}")
    if it.get("learns_spell"):
        out.append(f"{LEARN_SPELL:x}#0#0#{int(it['learns_spell']):x}#0d0+0")
    return ",".join(out)


def item_ranges(it: dict) -> list:
    """Plages des effets du modèle pour le client (`[effet, min, max]`, max 0 = valeur fixe), effet 700 exclu :
    l'onglet « Effets » de la fenêtre d'objet affiche « +11 à 35 Intelligence » (mod MOD_ITEM_RANGES)."""
    out = []
    for e in filter(None, item_effects(it).split(",")):
        eid, lo, hi = (int(x, 16) for x in e.split("#")[:3])
        if eid not in (CHANGE_ATTACK_ELEMENT, LEARN_SPELL):
            out.append([eid, lo, hi])
    return out


def set_bonus(st: dict) -> str:
    """Bonus de panoplie Araknemu : une entrée par nombre d'objets portés à partir de 2 (`id:valeur,…;…`)."""
    counts = sorted(int(n) for n in st["bonus_by_count"])
    if counts != list(range(2, counts[-1] + 1)):
        sys.exit(f"ÉCHEC : panoplie {st['id']} : bonus attendus pour 2, 3, … objets (reçu {counts})")
    return ";".join(",".join(f"{ITEM_STAT[k]}:{v}" for k, v in st["bonus_by_count"][str(n)].items()) for n in counts)


def client_items(lang_dir: Path) -> dict:
    files = sorted(lang_dir.glob("items_fr_*.swf"), key=lambda p: int(re.findall(r"\d+", p.stem)[-1]))
    if not files:
        sys.exit(f"client absent : {lang_dir}/items_fr_*.swf introuvable (installer le client)")
    return c.swf_lang_globals(files[-1]).get("I", {}).get("u", {})


def client_monsters(lang_dir: Path) -> dict:
    files = sorted(lang_dir.glob("monsters_fr_*.swf"), key=lambda p: int(re.findall(r"\d+", p.stem)[-1]))
    if not files:
        sys.exit(f"client absent : {lang_dir}/monsters_fr_*.swf introuvable (installer le client)")
    return c.swf_lang_globals(files[-1]).get("M", {})


def check(content: dict) -> None:
    errors = []
    spells = {s["id"]: s for s in content["spells"]}
    monsters = {m["id"]: m for m in content["monsters"]}
    maps = set(content["island"]["maps"])
    if len(spells) != len(content["spells"]) or len(monsters) != len(content["monsters"]):
        errors.append("identifiants de sort/monstre en double")
    if arrival_of(content["island"])["map"] not in maps:
        errors.append("carte d'arrivée (départ) hors de l'île")
    for s in content["spells"]:
        if not AREA_RE.fullmatch(s["area"]):
            errors.append(f"sort {s['id']} : zone {s['area']!r} invalide")
        if not 0 <= s["range"][0] <= s["range"][1]:
            errors.append(f"sort {s['id']} : portée {s['range']}")
        for e in s["effects"]:
            if e[0] == "summon" and e[1] not in monsters:
                errors.append(f"sort {s['id']} : invoque le monstre {e[1]} absent")
        # Un soin à portée minimale > 0 ne peut pas viser le lanceur : un soigneur seul ne pourrait plus se soigner
        if any(e[0] == "heal" for e in s["effects"]) and s["range"][0] > 0 and not s.get("no_self"):
            errors.append(f"sort {s['id']} « {s['name']} » : soin de portée minimale {s['range'][0]} (le lanceur ne peut pas "
                          "se soigner ; mettre [0, n] ou \"no_self\": true si c'est voulu)")
    for m in content["monsters"]:
        if len(m["ai"]) > AI_NAME_MAX or not (ROOT / "server" / "scripts" / "ai").glob("*.groovy"):
            errors.append(f"monstre {m['id']} : IA {m['ai']!r}")
        ai_files = {p.stem.upper() for p in (ROOT / "server" / "scripts" / "ai").glob("*.groovy")}
        if m["ai"] not in ai_files | {"AGGRESSIVE", "RUNAWAY", "SUPPORT", "FIXED", "TACTICAL", "BLOCKING", "LUNATIC"}:
            errors.append(f"monstre {m['id']} : IA {m['ai']} sans script server/scripts/ai/*.groovy")
        for sid in m["spells"]:
            if sid not in spells:
                errors.append(f"monstre {m['id']} : sort {sid} absent")
        summons = monster_summons(m, spells)
        if "max_summons" in m and not summons:
            errors.append(f"monstre {m['id']} : max_summons sans sort d'invocation")
        if summons and not (isinstance(m.get("max_summons", 1), int) and 1 <= m.get("max_summons", 1) <= SUMMON_MAX_SUMMONS):
            errors.append(f"monstre {m['id']} : max_summons {m.get('max_summons')!r} hors [1, {SUMMON_MAX_SUMMONS}]")
    items = {i["id"]: i for i in content.get("items", [])}
    sets = {st["id"] for st in content.get("item_sets", [])}
    for it in content.get("items", []):
        for k in it.get("stats", {}):
            if k not in ITEM_STAT:
                errors.append(f"objet {it['id']} : caractéristique {k} inconnue")
        if it.get("set") and it["set"] not in sets:
            errors.append(f"objet {it['id']} : panoplie {it['set']} absente")
        if it["type"] == 23:
            errors.append(f"objet {it['id']} « {it['name']} » : un Fruit d'Écho est une Friandise (type {FRUIT_TYPE}) depuis le 5/12")
        if it["type"] == FRUIT_TYPE and not it.get("stats") and not it.get("element"):
            errors.append(f"objet {it['id']} « {it['name']} » : Fruit d'Écho sans caractéristiques ni élément")
        if it.get("element") is not None and (it["type"] != FRUIT_TYPE or it["element"] not in ELEMENT_DAMAGE):
            errors.append(f"objet {it['id']} : élément {it['element']!r} (seulement sur un fruit, type {FRUIT_TYPE} ; "
                          f"valeurs {', '.join(ELEMENT_DAMAGE)})")
        if it.get("learns_spell") is not None and (it["type"] != SCROLL_TYPE or not isinstance(it["learns_spell"], int)):
            errors.append(f"objet {it['id']} : learns_spell {it['learns_spell']!r} (entier, seulement sur un "
                          f"parchemin, type {SCROLL_TYPE})")
    for m in content["monsters"]:
        for iid, rate, _ in m.get("drops", []):
            if iid not in items:
                errors.append(f"monstre {m['id']} : drop {iid} absent des objets")
            if not 1 <= rate <= 100:
                errors.append(f"monstre {m['id']} : taux {rate} hors [1, 100]")
    qids, rids = set(), {}
    for n in content.get("npcs", []):
        if n["map"] not in maps:
            errors.append(f"PNJ {n['id']} : carte {n['map']} hors de l'île")
        if isinstance(n.get("store"), str) and n["store"] not in STORES:
            errors.append(f"PNJ {n['id']} : boutique {n['store']!r} inconnue ({', '.join(STORES)})")
        elif len(set(npc_store(n))) != len(npc_store(n)):
            errors.append(f"PNJ {n['id']} : objet en double dans la boutique (clé dupliquée au chargement)")
        opening = npc_opening(n)
        if len(";".join(str(q) for q in opening)) > 32:
            errors.append(f"PNJ {n['id']} : questions d'ouverture {opening} trop longues pour NPC.QUESTIONS (32 caractères)")
        for q in n["questions"]:
            if q["id"] in qids:
                errors.append(f"question {q['id']} en double")
            qids.add(q["id"])
            if len(q.get("condition", "")) > 256:
                errors.append(f"question {q['id']} : condition trop longue")
            for rid, label, action in q["responses"]:
                if rids.setdefault(rid, (label, action)) != (label, action):
                    errors.append(f"réponse {rid} redéfinie différemment")
        for qid in opening:
            if qid not in {q["id"] for q in n["questions"]}:
                errors.append(f"PNJ {n['id']} : question d'ouverture {qid} absente")
    for rid, (label, action) in rids.items():
        if len(label) > 250:
            errors.append(f"réponse {rid} : texte de {len(label)} caractères (250 au plus, le client coupe la réponse)")
        acts = actions_of(action)
        types = [a[0] for a in acts]
        if len(set(types)) != len(types):
            errors.append(f"réponse {rid} : deux actions du même type (clé primaire de NPC_RESPONSE_ACTION)")
        for a in acts:
            if a[0] not in RESPONSE_ACTIONS:
                errors.append(f"réponse {rid} : action {a[0]} non gérée")
            if a[0] == "NEXT" and not all(int(x) in qids for x in str(a[1]).split(";")):
                errors.append(f"réponse {rid} : question suivante {a[1]} absente")
        given = {int(x.split(",")[0]) for a in acts if a[0] == "ADD_OBJECTS" for x in str(a[1]).split(";") if x}
        taken = {int(x.split(",")[0]) for a in acts if a[0] in ("REM_OBJECTS", "REM_OBJECT") for x in str(a[1]).split(";") if x}
        if given & taken:
            errors.append(f"réponse {rid} : objets donnés et repris à la fois {sorted(given & taken)} "
                          "(ADD_OBJECTS s'applique avant REM_OBJECTS : ordre alphabétique des actions)")
    group_ids = set()
    for g in content["groups"]:
        if g["id"] in group_ids:
            errors.append(f"groupe {g['id']} en double")
        group_ids.add(g["id"])
        for mid, _ in g["monsters"]:
            if mid not in monsters:
                errors.append(f"groupe {g['id']} : monstre {mid} absent")
        for map_id in g["maps"]:
            if map_id not in maps:
                errors.append(f"groupe {g['id']} : carte {map_id} hors de l'île")
    errors += article_errors(content)
    fail("ÉCHEC des assertions", errors)


def monster_summons(m: dict, spells: dict[int, dict]) -> bool:
    """Le monstre a-t-il un sort d'invocation (effet `summon`) ?"""
    return any(e[0] == "summon" for sid in m["spells"] if sid in spells for e in spells[sid]["effects"])


def texts_of(node, path: str = ""):
    """Tous les textes d'un contenu (chemin, valeur), hors clés de commentaire (« _doc », « _maps », …)."""
    if isinstance(node, str):
        yield path, node
    elif isinstance(node, dict):
        for k, v in node.items():
            if not str(k).startswith("_"):
                yield from texts_of(v, f"{path}.{k}" if path else str(k))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from texts_of(v, f"{path}[{i}]")


def article_errors(content: dict) -> list[str]:
    """« vers La Canopée » : l'article d'un nom de lieu s'écrit en minuscule après une préposition."""
    return [f"{path} : article en majuscule en milieu de phrase « …{text[max(0, m.start() - 10):m.end() + 12]}… »"
            for path, text in texts_of(content) for m in ARTICLE_RE.finditer(text)]


def arrival_of(isl: dict) -> dict:
    """Arrivée sur l'île (bateau) : `start` (départ des classes) ou `arrival`."""
    return isl.get("start") or isl["arrival"]


# ------------------------------------------------------------------------------------------------
# Quêtes (2/12) : état par personnage dans PLAYER_QUEST (QuestService), affiché par la fenêtre « Tes quêtes » du
# client (paquets QL / QS). Une quête du contenu (id = identifiant, une étape) devient :
#   - une ligne QUEST_TEMPLATE et les textes client Q.q / Q.s / Q.o (getQuest*Text) : objectifs aux formats du
#     vrai jeu (type 3 « Ramener à », 2 « Montrer à », 9 « Retourner voir »), boussole vers le PNJ ; un objectif
#     d'objet est coché tant que le personnage possède l'objet ;
#   - un dialogue à états (conditions QE = en cours, QT = finie, PO = objet ; npc.dialog.conditions) : le donneur
#     pose la première question d'ouverture dont la condition passe : rendu (tout est réuni), en cours,
#     proposition (jamais commencée, quête précédente finie), puis ses répliques habituelles ;
#   - étapes « tuer » / « vaincre » = rapporter la preuve qui tombe du monstre ; « fabriquer » = montrer l'objet.
# Acceptation : QUEST_START. Rendu : REM_OBJECTS (objets consommés), ADD_OBJECTS, ADD_XP, ADD_KAMAS, QUEST_END.
# Identifiants : questions question_base + 0..8, réponses response_base + 0..14, objectifs id x 10 + 0..9.
# ------------------------------------------------------------------------------------------------
def expand_quests(content: dict, all_items: dict[int, dict]) -> None:
    """Ajoute au contenu les questions/réponses générées des quêtes (en place)."""
    npcs = {n["id"]: n for n in content.get("npcs", [])}
    quests = {q["key"]: q for q in content.get("quests", [])}
    for q in content.get("quests", []):
        n = npcs[q["npc"]]
        B, R = q["question_base"], q["response_base"]
        qid = q["id"]
        prereq = quests[q["prerequisite"]]["id"] if q.get("prerequisite") else None
        intro = q["intro"]
        if not 1 <= len(intro) <= 3 or not 1 <= len(q["completion"]) <= 3:
            sys.exit(f"ÉCHEC : quête {q['key']} : 1 à 3 répliques d'introduction et de fin")
        questions = []
        for i, text in enumerate(intro):
            if i < len(intro) - 1:
                responses = [[R + i, q.get("listen", "Je t'écoute."), ["NEXT", B + i + 1]]]
            else:
                responses = [[R + 3, f"J'accepte : « {q['title']} »", [["QUEST_START", str(qid)], ["NEXT", B + 3]]],
                             [R + 4, "Pas maintenant.", ["LEAVE"]]]
            qd = {"id": B + i, "text": text, "responses": responses}
            if i == 0:
                qd["condition"] = f"QE!{qid}&QT!{qid}" + (f"&QT={prereq}" if prereq else "")
            questions.append(qd)
        steps = " ".join(f"{k + 1}) {o}" for k, o in enumerate(q["objectives"]))
        questions.append({"id": B + 3, "text": f"« {q['title']} » : {steps}",
                          "responses": [[R + 5, "Compris, j'y vais !", ["LEAVE"]]]})
        questions.append({"id": B + 4, "condition": f"QE={qid}", "text": q["in_progress"],
                          "responses": [[R + 6, "Rappelle-moi ce qu'il faut faire.", ["NEXT", B + 3]],
                                        [R + 7, "J'y retourne.", ["LEAVE"]]]})
        reqs = q["require"]
        for iid, _, _ in reqs:
            if iid not in all_items:
                sys.exit(f"ÉCHEC : quête {q['key']} : objet {iid} inconnu")
        consumed = [(iid, qty) for iid, qty, consume in reqs if consume]
        shown = ", ".join(f"{qty} × {all_items[iid]['name']}" for iid, qty, _ in reqs)
        # « Voici » = on donne ; « Regarde » = on montre seulement (aucun objet consommé)
        default_give = f"Voici : {shown}." if consumed else f"Regarde : {shown}."
        rewards = [(iid, qty) for iid, qty in q["rewards"].get("items", [])]
        turn_in = [["QUEST_END", str(qid)], ["NEXT", B + 6]]
        if consumed:
            turn_in.append(["REM_OBJECTS", ";".join(f"{iid},{qty}" for iid, qty in consumed)])
        if rewards:
            turn_in.append(["ADD_OBJECTS", ";".join(f"{iid},{qty}" for iid, qty in rewards)])
        if q["rewards"].get("xp"):
            turn_in.append(["ADD_XP", str(q["rewards"]["xp"])])
        if q["rewards"].get("kamas"):
            turn_in.append(["ADD_KAMAS", str(q["rewards"]["kamas"])])
        questions.append({"id": B + 5, "condition": "&".join([f"QE={qid}"] + [f"PO={iid},{qty}" for iid, qty, _ in reqs]),
                          "text": q.get("ready", "Alors, montre-moi ce que tu rapportes !"),
                          "responses": [[R + 8, q.get("give", default_give), turn_in],
                                        [R + 9, "Pas tout de suite.", ["LEAVE"]]]})
        for i, text in enumerate(q["completion"]):
            if i < len(q["completion"]) - 1:
                responses = [[R + 10 + i, "Et ensuite ?", ["NEXT", B + 7 + i]]]
            else:
                responses = [list(r) for r in q.get("completion_responses", [])] + [[R + 14, "Merci, au revoir !", ["LEAVE"]]]
            questions.append({"id": B + 6 + i, "text": text, "responses": responses})
        # Passeur : la traversée de retour reste possible pendant la quête (sinon on est coincé sur l'île)
        travel = {r[0]: r for qd in n["questions"] if not qd.get("condition") for r in qd["responses"]
                  if any(x[0] == "TELEPORT" and str(x[1]).startswith("@arrival:") for x in actions_of(r[2]))}
        # Traversée vers l'avant : ses questions d'ouverture sont conditionnées (objet d'amélioration du navire) mais
        # passent après celles de la quête : pendant la quête, on y accède par une réponse (NEXT « a;b » : visible
        # seulement si l'une des questions passe, donc seulement avec l'objet)
        forward = [str(qd["id"]) for qd in n["questions"] if qd.get("condition")
                   and any(x[0] == "TELEPORT" and str(x[1]).startswith("@arrival:")
                           for r in qd["responses"] for x in actions_of(r[2]))]
        for qd in questions:
            if qd["id"] in (B, B + 4):
                qd["responses"] = qd["responses"] + [list(r) for r in travel.values()]
                if forward:
                    qd["responses"].append([R + 2, "Parlons de la traversée.", ["NEXT", ";".join(forward)]])
        n["opening"] = [B + 5, B + 4, B] + npc_opening(n)
        n["questions"] = n["questions"] + questions


def quest_objectives(q: dict) -> list[tuple[int, dict, str]]:
    """Objectifs d'une quête : (identifiant, texte client {t, p}, définition serveur « id[,objet,quantité] »)."""
    out = []
    for iid, qty, consume in q["require"]:
        oid = q["id"] * 10 + len(out)
        out.append((oid, {"t": 3 if consume else 2, "p": [q["npc"], iid, qty]}, f"{oid},{iid},{qty}"))
    oid = q["id"] * 10 + len(out)
    out.append((oid, {"t": 9, "p": [q["npc"]]}, str(oid)))
    return out


def resolve(arg: str, ctx: dict) -> str:
    """Arguments d'action : « @arrival:<île> » (arrivée du bateau), « @dungeon:<île> » (salle 1 du donjon)."""
    if not arg.startswith("@"):
        return arg
    kind, _, key = arg[1:].partition(":")
    try:
        return ctx[kind][key]
    except KeyError:
        if ctx.get("only"):
            return "0,0"
        sys.exit(f"ÉCHEC : référence {arg} inconnue (îles : {sorted(ctx.get('arrival', {}))})")


# ------------------------------------------------------------------------------------------------
# Donjons (2/12) : salles = cartes de donjons Dofus recyclées (hors de l'île), isolées ; un groupe fixe par salle ;
# victoire -> salle suivante (MONSTER_GROUP.WIN_FIGHT_TELEPORT, natif) ; dernière salle -> sortie sur l'île.
# Entrée : PNJ de l'île, réponse « donner la clef » (REM_OBJECT + TELEPORT @dungeon:<île> + LEAVE).
# Coordonnées affichées dans les salles = celles de la carte d'entrée (comme dans Dofus).
# ------------------------------------------------------------------------------------------------
def dungeon_rooms(dungeon: dict, source_db: str) -> list[dict]:
    """Salles : carte, case d'arrivée (grande zone praticable, hors placements, au plus près de son centre), sous-zone."""
    from dofusbot.world import GameMap
    ids = [r["map"] for r in dungeon["rooms"]]
    rows = {int(r[0]): r for r in db_query(source_db, "SELECT id, width, height, mapData, IFNULL(places, ''), SUBAREA_ID "
                                                       f"FROM maps WHERE id IN ({','.join(map(str, ids))})")}
    out, errors = [], []
    for room in dungeon["rooms"]:
        if room["map"] not in rows:
            sys.exit(f"ÉCHEC : salle {room['map']} absente de {source_db}")
        mid, w, h, data, places, sub = rows[room["map"]]
        gm = GameMap.parse(int(mid), int(w), int(h), data)
        zone = main_zone(gm)
        # `places` du contenu : remplace les placements d'origine (liste de deux listes de cases, ou texte encodé)
        new_places = None
        if room.get("places"):
            new_places = room["places"] if isinstance(room["places"], str) else encode_places(room["places"])
            places = new_places
        placements = set(place_cells(places)) if "|" in places else set()
        if len(placements) < 2:
            sys.exit(f"ÉCHEC : salle {room['map']} sans placements de combat")
        # Chaque équipe doit pouvoir accueillir tous les monstres de la salle (sinon des combattants sans case)
        teams = [place_cells(t) for t in places.split("|")[:2]]
        blocked = sorted(c for t in teams for c in t if c not in gm.walkable)
        if blocked and new_places:
            errors.append(f"salle {room['map']} ({room['name']}) : `places` sur des cases non praticables {blocked}")
        elif blocked:  # placements d'origine sur un obstacle : écartés (la salle garde les autres)
            teams = [[c for c in t if c in gm.walkable] for t in teams]
            new_places = places = encode_places(teams)
            placements = {c for t in teams for c in t}
            print(f"  salle {room['map']} : placements d'origine sur obstacle écartés {blocked}")
        count = sum(n for _, n in room["monsters"])
        if min(len(t) for t in teams) < count:
            errors.append(f"salle {room['map']} ({room['name']}) : {[len(t) for t in teams]} cases de placement par équipe "
                          f"pour {count} monstres (fournir `places` dans la salle)")
        # Les salles n'ont aucun passage (on en sort en gagnant le combat) : soleils retirés, carte réécrite en clair
        suns = fm.suns_of(data)
        clean = fm.edit_suns(data, suns) if suns else None
        cands = sorted(zone - placements)
        pts = [screen(c, gm.width) for c in cands]
        cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        cell = room.get("cell") or min(cands, key=lambda c: ((screen(c, gm.width)[0] - cx) ** 2
                                                            + (screen(c, gm.width)[1] - cy) ** 2, c))
        if cell not in zone:
            sys.exit(f"ÉCHEC : salle {room['map']} : case d'arrivée {cell} hors de la zone praticable")
        out.append({**room, "cell": cell, "subarea": int(sub), "clean": clean, "new_places": new_places})
    fail("ÉCHEC du garde-fou des salles de donjon", errors)
    return out


# ------------------------------------------------------------------------------------------------
# Liens entre cartes de l'île : les cartes recyclées n'ont que les déclencheurs de bord de StarLoco,
# souvent incomplets (îlots inaccessibles, passages à condition). On complète : pour chaque carte voisine
# (coordonnées) sans déclencheur direct, une case de départ au bord qui fait face et une case d'arrivée
# au bord opposé de la voisine, toutes deux dans la grande zone praticable de leur carte.
# Source : la base de référence (seed seul, jamais modifiée par une flavor) -> sortie déterministe.
# ------------------------------------------------------------------------------------------------
SIDES = {(1, 0): "right", (-1, 0): "left", (0, -1): "up", (0, 1): "down"}
OPPOSITE = {"right": "left", "left": "right", "up": "down", "down": "up"}


def db_query(database: str, query: str) -> list[list[str]]:
    import subprocess
    out = subprocess.run(["mariadb", "--default-character-set=utf8mb4", "-N", "-B", "--raw", database, "-e", query],
                         check=True, capture_output=True, text=True).stdout
    return [line.split("\t") for line in out.splitlines() if line]


def screen(cell: int, width: int) -> tuple[int, int]:
    """Position à l'écran (demi-cases) : lignes paires puis impaires du losange."""
    line, col = divmod(cell, 2 * width - 1)
    return (2 * col, 2 * line) if col < width else (2 * (col - width) + 1, 2 * line + 1)


def main_zone(gm) -> set[int]:
    """Plus grande zone praticable connexe d'une carte (déplacements en directions restreintes)."""
    left, best = set(gm.walkable), set()
    while left:
        zone = set(gm.reachable(min(left)))
        left -= zone
        if len(zone) > len(best):
            best = zone
    return best


def side_rank(gm, cell: int, side: str, maxx: int, maxy: int) -> tuple[int, int]:
    x, y = screen(cell, gm.width)
    dist = {"right": maxx - x, "left": x, "up": y, "down": maxy - y}[side]
    perp = abs(y - maxy // 2) if side in ("right", "left") else abs(x - maxx // 2)
    return dist, perp


def facing(gm, cell: int, side: str) -> bool:
    """La case est sur le bord `side` de la partie praticable de la carte (bord le plus proche, égalité comprise, ou à
    SUN_EDGE demi-cases au plus) : un soleil posé là se lit comme menant de ce côté. Repère = boîte des cases
    praticables, pas la carte entière (îlots flottants au milieu de la carte : île 8). Invariant par miroir."""
    box = getattr(gm, "_walk_box", None)
    if box is None:
        pts = [screen(c, gm.width) for c in gm.walkable] or [screen(cell, gm.width)]
        box = gm._walk_box = (min(p[0] for p in pts), min(p[1] for p in pts),
                              max(p[0] for p in pts), max(p[1] for p in pts))
    x, y = screen(cell, gm.width)
    dist = {"right": box[2] - x, "left": x - box[0], "up": y - box[1], "down": box[3] - y}
    return dist[side] <= SUN_EDGE or dist[side] == min(dist.values())


def shifts_of(isl: dict) -> dict[int, tuple[int, int]]:
    """Décalage des coordonnées d'origine par carte (`blocks` : [{"maps": […], "shift": [dx, dy]}]) : colle côte à côte
    des morceaux de plusieurs zones d'origine ; island_links relie alors les voisines."""
    return {m: tuple(b["shift"]) for b in isl.get("blocks", []) for m in b["maps"]}


def island_links(maps: list[int], source_db: str, shifts=None) -> tuple[list[tuple[int, int, int, int]], int]:
    """Déclencheurs à ajouter [(carte, case, carte cible, case cible)] et nombre de liens d'origine gardés."""
    from dofusbot.world import GameMap
    ids = ",".join(str(m) for m in maps)
    info, gms = {}, {}
    for mid, w, h, data, x, y in db_query(source_db, f"SELECT id, width, height, mapData, MAP_X, MAP_Y FROM maps "
                                                      f"WHERE id IN ({ids})"):
        gms[int(mid)] = GameMap.parse(int(mid), int(w), int(h), data)
        dx, dy = (shifts or {}).get(int(mid), (0, 0))
        info[int(mid)] = (int(x) + dx, int(y) + dy)
    missing = sorted(set(maps) - set(gms))
    if missing:
        sys.exit(f"ÉCHEC : cartes de l'île absentes de {source_db} : {missing}")
    existing: dict[int, dict[int, int]] = {m: {} for m in maps}  # carte -> case -> carte cible
    for mid, cell, args, cond in db_query(source_db, f"SELECT MAP_ID, CELL_ID, ARGUMENTS, IFNULL(CONDITIONS, '') "
                                                      f"FROM MAP_TRIGGER WHERE ACTION = 0 AND MAP_ID IN ({ids})"):
        target = int(args.split(",")[0])
        if target in gms:
            existing[int(mid)][int(cell)] = target
    by_pos = {pos: mid for mid, pos in info.items()}
    zones = {m: main_zone(gms[m]) for m in maps}
    extent = {}
    for m, gm in gms.items():
        pts = [screen(c, gm.width) for c in range(gm.cells)]
        extent[m] = (max(p[0] for p in pts), max(p[1] for p in pts))
    departures: list[tuple[int, int, int, str]] = []
    usable: set[frozenset] = set()
    taken = {m: set(existing[m]) for m in maps}
    kept = 0
    for m in sorted(maps):
        x, y = info[m]
        for (dx, dy), side in sorted(SIDES.items()):
            nb = by_pos.get((x + dx, y + dy))
            if nb is None:
                continue
            # lien d'origine utilisable : déclencheur vers la voisine, collé à la grande zone praticable, sur le bord qui
            # lui fait face (sinon écarté par island_layout : 5/12, zones recollées par `blocks`)
            if any(t == nb and facing(gms[m], c, side) and any(gms[m].neighbor(c, d) in zones[m] for d in (1, 3, 5, 7))
                   for c, t in existing[m].items()):
                kept += 1
                continue
            cands = [c for c in zones[m] if c not in taken[m]]
            # d'abord les cases dont le bord le plus proche est celui de la voisine (5/12 : départ choisi dans un coin,
            # plus près d'un autre bord : on cliquait sur un soleil « de gauche » et on arrivait en haut)
            cell = min(cands, key=lambda c: (not facing(gms[m], c, side), side_rank(gms[m], c, side, *extent[m]), c))
            taken[m].add(cell)
            departures.append((m, cell, nb, side))
        for c, t in existing[m].items():
            pair = {m, t}
            if t in info and abs(info[t][0] - x) + abs(info[t][1] - y) == 1:
                usable.add(frozenset(pair))
    # Départ sans case sur le bord qui fait face à la voisine (zone praticable en bande, 12138 de l'île 5) : son soleil
    # se lirait comme menant ailleurs. Retiré si les cartes restent toutes reliées sans lui (et sans son retour).
    def connected(edges: set) -> bool:
        seen, todo = {maps[0]}, [maps[0]]
        while todo:
            cur = todo.pop()
            for e in edges:
                if cur in e:
                    for n in e - {cur}:
                        if n not in seen:
                            seen.add(n)
                            todo.append(n)
        return seen == set(maps)
    edges = set(usable) | {frozenset((m, nb)) for m, _, nb, _ in departures}
    for m, cell, nb, side in sorted(departures):
        if facing(gms[m], cell, side) or not connected(edges - {frozenset((m, nb))}):
            continue
        edges.discard(frozenset((m, nb)))
        departures = [d for d in departures if {d[0], d[2]} != {m, nb}]
        print(f"  lien {m} <-> {nb} non ajouté : aucune case de {m} sur le bord qui fait face à {nb} (île reliée sans lui)")
    links = []
    for m, cell, nb, side in departures:
        opp = OPPOSITE[side]
        cands = [c for c in zones[nb] if c not in taken[nb]]
        # arrivée un peu en retrait du bord (2 demi-cases) pour ne pas retomber sur un départ
        arrival = min(cands, key=lambda c: (abs(side_rank(gms[nb], c, opp, *extent[nb])[0] - 2),
                                            side_rank(gms[nb], c, opp, *extent[nb])[1], c))
        links.append((m, cell, nb, arrival))
    return links, kept


def place_cells(places: str) -> list[int]:
    """Cases de placement de combat (« places » : 2 caractères base 64 par case, équipes séparées par « | »)."""
    return [fm.HI[t[k]] * 64 + fm.HI[t[k + 1]] for t in places.split("|") for k in range(0, len(t) - 1, 2)]


def encode_places(teams: list[list[int]]) -> str:
    """Inverse de place_cells : équipes séparées par « | », 2 caractères base 64 par case."""
    return "|".join("".join(fm.H[c // 64] + fm.H[c % 64] for c in t) for t in teams)


def keep_internal(isl: dict) -> set[tuple[int, int]]:
    """Déclencheurs d'origine voulus sur la même carte (`keep_internal` : [[carte, case], …] ou « carte:case »),
    en numéros de cases des cartes finales (après miroir, comme tout le contenu)."""
    out = set()
    for e in isl.get("keep_internal", []):
        m, c = (int(v) for v in e.split(":")) if isinstance(e, str) else (int(e[0]), int(e[1]))
        out.add((m, c))
    return out


def keep_links(isl: dict) -> set[tuple[int, int]]:
    """Déclencheurs d'origine voulus vers une carte de l'île qui n'est pas sa voisine directe (`keep_links` :
    [[carte, case], …] ou « carte:case », cases des cartes finales). Sans cela, un tel déclencheur est écarté (5/12 :
    10791:136 menait de 18,15 à 11,18, lien Dofus en diagonale gardé après le déplacement du Cloître par `blocks`)."""
    out = set()
    for e in isl.get("keep_links", []):
        m, c = (int(v) for v in e.split(":")) if isinstance(e, str) else (int(e[0]), int(e[1]))
        out.add((m, c))
    return out


def far_links(rows: list[tuple], triggers, allowed=frozenset()) -> list[tuple[int, int, int, int]]:
    """Déclencheurs vers une autre carte de l'île qui n'est pas sa voisine directe (coordonnées finales)."""
    pos = {r[0]: (r[3], r[4]) for r in rows}
    return [(m, c, t, tc) for m, c, t, tc in triggers
            if m != t and m in pos and t in pos and (m, c) not in allowed
            and abs(pos[m][0] - pos[t][0]) + abs(pos[m][1] - pos[t][1]) != 1]


def unblock_paths(free, final_of, spots: set[int], must: set[int] = frozenset()) -> frozenset[int]:
    """Cases de décor remplacé à laisser praticables (objet retiré) pour qu'aucun point utile de la carte
    (passages, arrivées, départ, PNJ) ne soit coupé d'un autre qu'il rejoignait sans le décor bloquant.

    must : cases qui doivent seulement rester praticables (placements de combat).
    free : GameMap sans blocage ; final_of(keep) -> GameMap finale. Chemin choisi = celui qui débloque le moins de
    cases (Dijkstra 0-1 : 1 par case de décor bloquée traversée).
    """
    import heapq
    from dofusbot.world import RESTRICTED
    keep: set[int] = set()
    for _ in range(200):
        gm = final_of(frozenset(keep))
        blocked = free.walkable - gm.walkable
        added = {c for c in spots | set(must) if c in blocked}
        if not added:
            for a in sorted(c for c in spots if c in gm.walkable):
                lost = (set(free.reachable(a)) & spots) - set(gm.reachable(a))
                if not lost:
                    continue
                goal = min(lost)
                dist, came, heap = {a: 0}, {}, [(0, a)]
                while heap:
                    d, cell = heapq.heappop(heap)
                    if cell == goal or d > dist[cell]:
                        continue
                    for direction in RESTRICTED:
                        nxt = free.neighbor(cell, direction)
                        if nxt is None or nxt not in free.walkable:
                            continue
                        nd = d + (1 if nxt in blocked else 0)
                        if nd < dist.get(nxt, 1 << 30):
                            dist[nxt], came[nxt] = nd, cell
                            heapq.heappush(heap, (nd, nxt))
                cell = goal
                while cell != a:
                    if cell in blocked:
                        added.add(cell)
                    cell = came[cell]
                break
        if not added:
            return frozenset(keep)
        keep |= added
    raise RuntimeError("unblock_paths : pas de convergence")


def island_layout(isl: dict, source_db: str, links, npcs=()) -> tuple[list[tuple], list[tuple[int, int, int, int]]]:
    """Cartes finales de l'île et tous leurs déclencheurs internes.

    -> ([(carte, mapData, places, x, y, largeur, hauteur)], [(carte, case, carte cible, case cible)]) : cartes en miroir si
    `mirror` (scripts/flavor_maps.py), décor remplacé (`decor`), coordonnées propres à l'île (`origin`) ;
    déclencheurs = ceux d'origine entre cartes de l'île + liens ajoutés, cases passées au miroir.
    """
    maps = isl["maps"]
    ids = ",".join(str(m) for m in maps)
    mirror = bool(isl.get("mirror"))
    ox, oy = isl.get("origin", [0, 0])
    decor = {int(k): v for k, v in isl.get("decor", {}).items()}
    source = db_query(source_db, f"SELECT id, width, height, mapData, IFNULL(places, ''), MAP_X, MAP_Y "
                                 f"FROM maps WHERE id IN ({ids}) ORDER BY id")
    widths = {int(r[0]): int(r[1]) for r in source}
    from dofusbot.world import GameMap
    original = {int(r[0]): GameMap.parse(int(r[0]), int(r[1]), int(r[2]), r[3]) for r in source}
    seeds = []
    for mid, cell, args in db_query(source_db, f"SELECT MAP_ID, CELL_ID, ARGUMENTS FROM MAP_TRIGGER WHERE ACTION = 0 "
                                               f"AND MAP_ID IN ({ids}) ORDER BY MAP_ID, CELL_ID"):
        target, tcell = (int(v) for v in args.split(",")[:2])
        # StarLoco pose quelques déclencheurs sur une case non praticable (ex. eau, 9955:15) : jamais atteignables.
        if target in widths and int(cell) in original[int(mid)].walkable:
            seeds.append((int(mid), int(cell), target, tcell))
    # Lien d'origine vers une voisine, mais posé sur un autre bord que celui qui lui fait face (zones recollées par
    # `blocks` : 11125:457, soleil du bas qui menait en haut) : écarté ; island_links a créé un lien du bon côté.
    pos0 = {int(r[0]): (int(r[5]) + shifts_of(isl).get(int(r[0]), (0, 0))[0],
                        int(r[6]) + shifts_of(isl).get(int(r[0]), (0, 0))[1]) for r in source}
    askew = [tr for tr in seeds if tr[0] != tr[2]
             and (side := SIDES.get((pos0[tr[2]][0] - pos0[tr[0]][0], pos0[tr[2]][1] - pos0[tr[0]][1]))) is not None
             and not facing(original[tr[0]], tr[1], side)]
    if askew:
        print(f"  {len(askew)} déclencheur(s) d'origine posé(s) sur un autre bord que leur voisine écarté(s) : "
              + ", ".join(f"{m}:{c}->{t}" for m, c, t, _ in askew))
        seeds = [tr for tr in seeds if tr not in askew]
    triggers = seeds + list(links)
    if mirror:
        triggers = [(m, fm.mirror_cell(c, widths[m]), t, fm.mirror_cell(tc, widths[t])) for m, c, t, tc in triggers]
        seeds = triggers[:len(seeds)]
    # Passage qui ramène sur la même carte (9457:260, 9463:189/364 : la carte se recharge pour rien) : écarté, sauf
    # `keep_internal` (cases des cartes finales)
    keep = keep_internal(isl)
    internal = [tr for tr in seeds if tr[0] == tr[2] and (tr[0], tr[1]) not in keep]
    if internal:
        print(f"  {len(internal)} déclencheur(s) d'origine vers la même carte écarté(s) (`keep_internal` pour les garder) : "
              + ", ".join(f"{m}:{c}->{tc}" for m, c, _, tc in internal))
        triggers = [tr for tr in triggers if tr not in internal]
        seeds = [tr for tr in seeds if tr not in internal]
    # Points utiles par carte finale (passages, arrivées, départ, PNJ) : le décor bloquant ne doit pas les couper.
    spots: dict[int, set[int]] = {}
    for m, c, t, tc in triggers:
        spots.setdefault(m, set()).add(c)
        spots.setdefault(t, set()).add(tc)
    for mid, cell in [(arrival_of(isl)["map"], arrival_of(isl)["cell"])] + [(n["map"], n["cell"]) for n in npcs]:
        spots.setdefault(mid, set()).add(cell)
    rows = []
    for mid, w, h, data, places, x, y in source:
        mid, w, h = int(mid), int(w), int(h)
        dx, dy = shifts_of(isl).get(mid, (0, 0))
        x, y = int(x) + dx, int(y) + dy
        nx = ox - int(x) if mirror else int(x) - ox
        new_places = fm.mirror_places(places, w) if mirror and "|" in places else places
        free = fm.transform_map(data, w, mirror, decor, block=False)
        keep = unblock_paths(GameMap.parse(mid, w, h, free),
                             lambda k: GameMap.parse(mid, w, h, fm.transform_map(data, w, mirror, decor, keep=k)),
                             spots.get(mid, set()), set(place_cells(new_places)))
        rows.append((mid, fm.transform_map(data, w, mirror, decor, keep=keep), new_places, nx, int(y) - oy, w, h,
                     free, keep))  # [7] : sans blocage, [8] : cases dont l'objet est retiré (check_layout)
    rows = [(*r[:2], join_places(GameMap.parse(r[0], r[5], r[6], r[1]), r[2]), *r[3:])
            for r in rows]
    # Lien d'origine vers une carte de l'île qui n'est plus sa voisine directe (zones recollées par `blocks`,
    # passages Dofus en diagonale) : écarté, sauf `keep_links` ; island_links a déjà relié chaque voisine.
    far = far_links(rows, seeds, keep_links(isl))
    if far:
        print(f"  {len(far)} déclencheur(s) d'origine vers une carte non voisine écarté(s) (`keep_links` pour les garder) : "
              + ", ".join(f"{m}:{c}->{t}" for m, c, t, _ in far))
        triggers = [tr for tr in triggers if tr not in far]
        seeds = [tr for tr in seeds if tr not in far]
    triggers = clear_arrivals(rows, triggers)
    rows = tidy_suns(isl, rows, triggers)
    triggers = drop_unreachable_triggers(isl, rows, triggers)
    if isl.get("sun_links"):
        rows = sun_links(isl, rows, triggers)
    return rows, sorted(triggers)


def drop_unreachable_triggers(isl: dict, rows: list[tuple], triggers) -> list[tuple]:
    """Retire les déclencheurs (graines StarLoco et liens générés : 9946:436 de l'île 7) qu'on ne peut atteindre à pied
    depuis l'arrivée, sans soleil (déjà retiré par tidy_suns s'il était inutile) et qui ne servent pas d'arrivée à un
    autre passage : personne ne peut les emprunter."""
    start = (arrival_of(isl)["map"], arrival_of(isl)["cell"])
    go = reachable_exits(rows, triggers, start)
    arrivals = {(t, tc) for _, _, t, tc in triggers}
    suns = {r[0]: set(fm.suns_of(r[1])) for r in rows}
    dropped = [(m, c, t, tc) for m, c, t, tc in triggers
               if (m, c) not in go and (m, c) not in arrivals and c not in suns[m]]
    if dropped:
        print(f"  {len(dropped)} déclencheur(s) inatteignable(s) à pied, sans soleil, retiré(s) : "
              + ", ".join(f"{m}:{c}" for m, c, _, _ in dropped))
    return [t for t in triggers if t not in dropped]


def clear_arrivals(rows: list[tuple], triggers) -> list[tuple]:
    """Recale les arrivées serrées entre des cases de passage (10704 -> 10790:28, île 3 : le moindre pas repartait en
    arrière) sur la case la plus proche, à 6 pas au plus, qui donne sur la carte sans traverser de passage."""
    from dofusbot.world import GameMap, Trigger
    gms = {r[0]: GameMap.parse(r[0], r[5], r[6], r[1]) for r in rows}
    for m, cell, t, tc in triggers:
        gms[m].triggers[cell] = Trigger(cell, t, tc)

    def settle(gm, start: int) -> int:
        for cross in (False, True):  # d'abord sans traverser de passage
            steps, todo = {start: 0}, [start]
            for cell in todo:
                if cell not in gm.triggers and len(gm.reachable(cell)) >= 12:
                    return cell
                for d in range(8):
                    nxt = gm.neighbor(cell, d)
                    if nxt in gm.walkable and nxt not in steps and steps[cell] < 6 and (cross or nxt not in gm.triggers):
                        steps[nxt] = steps[cell] + 1
                        todo.append(nxt)
        return start

    # Une arrivée sur une case de passage est aussi recalée (le moindre pas la ferait repartir)
    return [(m, c, t, tc if tc not in gms[t].triggers and len(gms[t].reachable(tc)) >= 12 else settle(gms[t], tc))
            for m, c, t, tc in triggers]


def join_places(gm, places: str) -> str:
    """Retire les placements de combat isolés à pied (3/12 : case 292 de 9449, île 4). `gm` sans déclencheurs : en
    combat, une case de passage se traverse."""
    if "|" not in places:
        return places
    teams = [place_cells(t) for t in places.split("|")[:2]]
    walk = [[c for c in t if c in gm.walkable] for t in teams]  # jamais de place sur un obstacle (3/12 : 9449 ; 5/12 audit)
    zones = [set(gm.reachable(c)) | {c} for t in walk for c in t]
    main = max(zones, key=lambda z: sum(c in z for t in walk for c in t), default=set())
    kept = [[c for c in t if c in main] for t in walk]
    if kept == teams or not all(kept):
        return places
    return encode_places(kept)


def sun_links(isl: dict, rows: list[tuple], triggers) -> list[tuple]:
    """Au moins un soleil visible par carte voisine et par zone praticable de la carte (`sun_links`) : sinon un
    passage ajouté est introuvable en jeu. Zone = passages atteignables depuis les voisins du passage (3/12 : le seul
    soleil de 827 vers 814, case 86, est dans une poche qu'on n'atteint que depuis 814 ; 231 restait invisible)."""
    from dofusbot.world import GameMap, Trigger, RESTRICTED
    reach = reachable_exits(rows, triggers, (arrival_of(isl)["map"], arrival_of(isl)["cell"]))
    out = []
    for r in rows:
        data, suns = r[1], set(fm.suns_of(r[1]))
        gm = GameMap.parse(r[0], r[5], r[6], r[1])
        for m, cell, t, tc in triggers:
            if m == r[0]:
                gm.triggers[cell] = Trigger(cell, t, tc)

        def zone(cell: int) -> frozenset[int]:
            starts = [n for d in RESTRICTED if (n := gm.neighbor(cell, d)) in gm.walkable and n not in gm.triggers]
            return frozenset(tr.cell for n in starts for tr in gm.reachable_triggers(n))

        exits: dict[tuple[int, frozenset[int]], list[int]] = {}
        for m, cell, t, _ in triggers:
            if m == r[0] and t != m and (m, cell) in reach:
                exits.setdefault((t, zone(cell)), []).append(cell)
        for _key, cells in sorted(exits.items(), key=lambda kv: (kv[0][0], sorted(kv[1]))):
            if suns & set(cells):
                continue
            for cell in sorted(cells):
                c = fm.decode_cell(data[cell * 10:cell * 10 + 10])
                if c["active"] and not (c["o1"] and c["o2"]):
                    data = fm.edit_suns(data, [], [cell])
                    suns.add(cell)
                    break
        out.append((r[0], data, *r[2:]))
    return out


def stranded_arrivals(rows: list[tuple], triggers, start: tuple[int, int]) -> list[str]:
    """Arrivées (carte:case) accessibles depuis `start` d'où l'on ne peut plus revenir à pied sur sa carte."""
    from dofusbot.world import GameMap, Trigger
    gms = {r[0]: GameMap.parse(r[0], r[5], r[6], r[1]) for r in rows}
    for m, cell, t, tc in triggers:
        gms[m].triggers[cell] = Trigger(cell, t, tc)
    back, seen, todo = {}, {start}, [start]
    while todo:
        node = todo.pop()
        for trig in gms[node[0]].reachable_triggers(node[1]):
            nxt = (trig.map, trig.target_cell)
            back.setdefault(nxt, set()).add(node)
            if nxt not in seen:
                seen.add(nxt)
                todo.append(nxt)
    home = {n for n in seen if n[0] == start[0]}
    todo = list(home)
    while todo:
        for node in back.get(todo.pop(), ()):
            if node not in home:
                home.add(node)
                todo.append(node)
    return sorted(f"{m}:{c}" for m, c in seen - home)


def reachable_exits(rows: list[tuple], triggers, start: tuple[int, int]) -> set[tuple[int, int]]:
    """Passages (carte, case) qu'un joueur parti de `start` peut prendre, à pied et de carte en carte.

    Une case de passage ne se traverse pas (le serveur y arrête le personnage et le téléporte) : un passage caché
    derrière un autre n'est donc pas atteignable."""
    from dofusbot.world import GameMap, Trigger
    gms = {r[0]: GameMap.parse(r[0], r[5], r[6], r[1]) for r in rows}
    for m, cell, t, tc in triggers:
        gms[m].triggers[cell] = Trigger(cell, t, tc)
    seen, exits, todo = {start}, set(), [start]
    while todo:
        mid, cell = todo.pop()
        for trig in gms[mid].reachable_triggers(cell):
            exits.add((mid, trig.cell))
            if (trig.map, trig.target_cell) not in seen:
                seen.add((trig.map, trig.target_cell))
                todo.append((trig.map, trig.target_cell))
    return exits


def dead_suns(rows: list[tuple], triggers, start: tuple[int, int]) -> list[tuple[int, int, str]]:
    """Soleils inutiles [(carte, case, raison)] : le joueur clique dessus et ne change pas de carte."""
    target = {(m, cell): t for m, cell, t, _ in triggers}
    reach = reachable_exits(rows, triggers, start)
    out = []
    for r in rows:
        for cell in fm.suns_of(r[1]):
            key = (r[0], cell)
            if key not in target:
                out.append((*key, "aucun passage sur cette case"))
            elif target[key] == r[0]:
                out.append((*key, "le passage ramène sur la même carte"))
            elif key not in reach:
                out.append((*key, "case que le joueur ne peut pas atteindre"))
    return out


SUN_EDGE = 2  # demi-cases : un soleil à cette distance d'un bord annonce la carte voisine de ce côté


def tidy_suns(isl: dict, rows: list[tuple], triggers) -> list[tuple]:
    """Retire les soleils inutiles (anciennes sorties vers le monde Dofus, coupées). Un soleil inutile au bord, face
    à un passage sans soleil vers la carte voisine de ce côté, est déplacé sur ce passage au lieu d'être retiré."""
    dead: dict[int, list[int]] = {}
    start = (arrival_of(isl)["map"], arrival_of(isl)["cell"])
    go = reachable_exits(rows, triggers, start)
    for m, cell, _ in dead_suns(rows, triggers, start):
        dead.setdefault(m, []).append(cell)
    by_pos = {(r[3], r[4]): r[0] for r in rows}
    out = []
    for r in rows:
        mid, data, w = r[0], r[1], r[5]
        pts = [screen(i, w) for i in range(len(data) // 10)]
        maxx, maxy = max(p[0] for p in pts), max(p[1] for p in pts)
        suns, moved = set(fm.suns_of(data)), set()
        for cell in dead.get(mid, []):
            x, y = pts[cell]
            dist = {"right": maxx - x, "left": x, "up": y, "down": maxy - y}
            for (dx, dy), side in SIDES.items():
                nb = by_pos.get((r[3] + dx, r[4] + dy))
                exits = [c for m, c, t, _ in triggers if m == mid and t == nb and (m, c) in go]
                if nb is not None and dist[side] <= SUN_EDGE and exits and not suns & set(exits):
                    moved.add(min(exits, key=lambda c: (abs(pts[c][0] - x) + abs(pts[c][1] - y), c)))
        out.append((*r[:1], fm.edit_suns(data, dead.get(mid, []), sorted(moved)), *r[2:]))
    return out


DECOR_MARGIN = 12  # px de débordement toléré pour un objet de remplacement (au-delà de l'original et de sa case)
CELL_HALF_W, CELL_HALF_H = 26.5, 13.5  # demi-case du client (CELL_WIDTH 53, CELL_HEIGHT 27)


def check_decor(isl: dict, client: str) -> None:
    """Garde-fou du décor remplacé : chaque image de remplacement tient dans l'encombrement de l'image d'origine
    (boîte englobante, ancrage sur la case), élargi à la case elle-même et de DECOR_MARGIN px.

    Sinon l'objet déborde sur les cases voisines praticables et cache les personnages (1/12 : caisse 91 x 91 à la
    place d'un bloc à oreilles 80 x 60, usine 237 x 304 à la place d'une statue). Tailles : scripts/gfx_bounds.py.
    """
    import gfx_bounds
    bounds = gfx_bounds.object_bounds(client)
    errors = []
    for src, repl in isl.get("decor", {}).items():
        src = int(src)
        if src not in bounds:
            errors.append(f"décor {src} : image d'origine inconnue du client")
            continue
        x0, x1, y0, y1 = bounds[src]
        ax0, ax1 = min(x0, -CELL_HALF_W) - DECOR_MARGIN, max(x1, CELL_HALF_W) + DECOR_MARGIN
        ay0, ay1 = min(y0, -CELL_HALF_H) - DECOR_MARGIN, max(y1, CELL_HALF_H) + DECOR_MARGIN
        for r in repl if isinstance(repl, list) else [repl]:
            if r not in bounds:
                errors.append(f"décor {src} -> {r} : image de remplacement inconnue du client")
                continue
            rx0, rx1, ry0, ry1 = bounds[r]
            if rx0 < ax0 or rx1 > ax1 or ry0 < ay0 or ry1 > ay1:
                errors.append(f"décor {src} ({x1 - x0:.0f} x {y1 - y0:.0f} px) -> {r} ({rx1 - rx0:.0f} x {ry1 - ry0:.0f} px) : "
                              f"déborde (x {rx0:.0f}..{rx1:.0f} pour {ax0:.0f}..{ax1:.0f}, "
                              f"y {ry0:.0f}..{ry1:.0f} pour {ay0:.0f}..{ay1:.0f})")
    fail("ÉCHEC du garde-fou de décor (python3 -I scripts/gfx_bounds.py <images> pour les tailles)", errors)


def check_layout(isl: dict, content: dict, rows: list[tuple], triggers=()) -> None:
    """Cases du fichier de contenu (cartes finales) : praticables ; décor bloquant sans couper de chemin."""
    from dofusbot.world import GameMap
    gms = {r[0]: GameMap.parse(r[0], r[5], r[6], r[1]) for r in rows}
    free = {r[0]: GameMap.parse(r[0], r[5], r[6], r[7]) for r in rows}  # même carte, cases de décor non bloquées
    errors = []
    spots = [("départ", arrival_of(isl)["map"], arrival_of(isl)["cell"])]
    spots += [(f"PNJ {n['id']}", n["map"], n["cell"]) for n in content.get("npcs", [])]
    for m, c, t, tc in triggers:
        spots += [(f"passage {m}:{c}", m, c), (f"arrivée {m}:{c} -> {t}:{tc}", t, tc)]
    for label, mid, cell in spots:
        if cell not in gms[mid].walkable:
            errors.append(f"{label} : case {cell} non praticable sur la carte finale {mid}")
    biggest: dict[int, int] = {}  # carte -> taille du plus gros groupe de monstres qui y apparaît
    for g in content.get("groups", []):
        size = len(g["monsters"]) if g.get("fixed") else g["max_size"]
        for mid in g["maps"]:
            biggest[mid] = max(biggest.get(mid, 0), size)
    for r in rows:
        lost = [c for c in place_cells(r[2]) if c in free[r[0]].walkable and c not in gms[r[0]].walkable]
        if lost:
            errors.append(f"carte {r[0]} : placements de combat bloqués par le décor : {lost}")
        teams = [place_cells(t) for t in r[2].split("|")[:2]] if "|" in r[2] else []
        obstacles = sorted(c for t in teams for c in t if c not in gms[r[0]].walkable)
        if obstacles:
            errors.append(f"carte {r[0]} : placements de combat sur des cases non praticables : {obstacles}")
        if biggest.get(r[0]) and max((len(t) for t in teams), default=0) < biggest[r[0]]:
            errors.append(f"carte {r[0]} : {[len(t) for t in teams]} placements par équipe pour des groupes de "
                          f"{biggest[r[0]]} monstres")
    # Soleils : chacun doit faire changer de carte (2/12 : 34 soleils d'anciennes sorties coupées ne menaient nulle part).
    start = (arrival_of(isl)["map"], arrival_of(isl)["cell"])
    target = {(m, c): t for m, c, t, _ in triggers}
    go = reachable_exits(rows, triggers, start)
    seen = {target[e] for e in go} | {start[0]}
    if set(gms) - seen:
        errors.append(f"cartes inatteignables à pied depuis l'arrivée : {sorted(set(gms) - seen)}")
    stuck = stranded_arrivals(rows, triggers, start)
    if stuck:  # un passage d'origine peut arriver sur une case isolée (11164 -> 11165:347, île 6) : joueur coincé
        errors.append(f"arrivées sans retour possible vers le débarcadère : {stuck}")
    errors += [f"soleil inutile carte {m} case {cell} : {why}" for m, cell, why in dead_suns(rows, triggers, start)]
    # Tout passage entre deux cartes de l'île mène à une voisine directe (5/12 : 18,15 -> 11,18), sauf `keep_links`
    pos = {r[0]: (r[3], r[4]) for r in rows}
    errors += [f"passage {m}:{c} mène de {pos[m]} à {pos[t]} (carte {t}), pas une voisine directe "
               f"(liste `keep_links` de l'île pour le garder)" for m, c, t, _ in far_links(rows, triggers, keep_links(isl))]
    # … et son soleil est sur le bord de la zone praticable qui fait face à cette voisine (5/12 : soleil « de gauche »
    # qui menait en haut). Carte sans blocage de décor ([7]), comme island_links.
    target_of = {(m, c): t for m, c, t, _ in triggers}
    for r in rows:
        for cell in fm.suns_of(r[1]):
            t = target_of.get((r[0], cell))
            side = SIDES.get((pos[t][0] - pos[r[0]][0], pos[t][1] - pos[r[0]][1])) if t in pos else None
            if side and not facing(free[r[0]], cell, side):
                errors.append(f"soleil {r[0]}:{cell} en {pos[r[0]]} mène à {pos[t]} ({side}) mais n'est pas sur ce bord")
    # Déclencheurs : pas de passage vers la même carte (hors `keep_internal`), pas d'arrivée posée sur un passage,
    # pas de passage introuvable (inatteignable à pied, sans soleil, qui ne sert pas d'arrivée)
    allowed = keep_internal(isl)
    for m, c, t, tc in triggers:
        if m == t and (m, c) not in allowed:
            errors.append(f"passage {m}:{c} ramène sur la même carte (liste `keep_internal` de l'île pour le garder)")
    cells = {(m, c) for m, c, _, _ in triggers}
    errors += [f"arrivée {m}:{c} -> {t}:{tc} posée sur un passage de la carte {t}" for m, c, t, tc in triggers
               if (t, tc) in cells]
    arrivals = {(t, tc) for _, _, t, tc in triggers}
    sunny = {r[0]: set(fm.suns_of(r[1])) for r in rows}
    errors += [f"passage {m}:{c} introuvable : inatteignable à pied, sans soleil, ne sert pas d'arrivée"
               for m, c, _, _ in triggers if (m, c) not in go and (m, c) not in arrivals and c not in sunny[m]]
    # Le décor rendu bloquant ne doit séparer aucun point utile (passages, arrivées, départ, PNJ) qui se
    # rejoignaient sans lui.
    important = {}
    for _, mid, cell in spots:
        important.setdefault(mid, set()).add(cell)
    for mid, cells in sorted(important.items()):
        for cell in sorted(cells):
            if cell not in free[mid].walkable or cell not in gms[mid].walkable:
                continue
            lost = (set(free[mid].reachable(cell)) & cells) - set(gms[mid].reachable(cell))
            if lost:
                errors.append(f"carte {mid} : le décor bloquant sépare la case {cell} de {sorted(lost)}")
    coords = [(r[3], r[4]) for r in rows]
    if len(set(coords)) != len(coords):
        errors.append("deux cartes de l'île aux mêmes coordonnées")
    fail("ÉCHEC des assertions de l'agencement", errors)


NPC_HALF_W, NPC_HEIGHT = 17, 65  # silhouette d'un PNJ (px), pieds au centre de sa case
NPC_HIDDEN_MAX = 0.25            # part de la silhouette qui peut passer sous des décors


def hidden_ratio(cells: list[dict], width: int, cell: int, bounds: dict) -> float:
    """Part de la silhouette d'un personnage posé sur `cell` couverte par la boîte des objets dessinés devant lui
    (calque objet 2 des cases de numéro supérieur ou égal). Boîte englobante : pessimiste pour les arbres ajourés."""
    def pos(c: int) -> tuple[float, float]:
        x, y = screen(c, width)
        return x * CELL_HALF_W, y * CELL_HALF_H - 20 * (cells[c]["glvl"] - 7)
    nx, ny = pos(cell)
    boxes = []
    for c in range(cell, len(cells)):
        gfx = cells[c]["o2"]
        if gfx in bounds:
            x0, x1, y0, y1 = bounds[gfx]
            if cells[c]["o2flip"]:
                x0, x1 = -x1, -x0
            ox, oy = pos(c)
            boxes.append((ox + x0, ox + x1, oy + y0, oy + y1))
    points = [(nx + NPC_HALF_W * (i / 5 - 0.9), ny - NPC_HEIGHT * (j + 0.5) / 20) for i in range(10) for j in range(20)]
    return sum(any(x0 < x < x1 and y0 < y < y1 for x0, x1, y0, y1 in boxes) for x, y in points) / len(points)


def check_npcs_visible(content: dict, rows: list[tuple], client: str) -> None:
    """Garde-fou : aucun PNJ caché par le décor (2/12 : Portier de la Marmite derrière un pilier)."""
    import gfx_bounds
    from dofusbot.world import GameMap
    bounds = gfx_bounds.object_bounds(client)
    by_map = {r[0]: r for r in rows}
    errors = []
    taken = {}
    for n in content.get("npcs", []):
        mid, data, _places, _x, _y, w, h = by_map[n["map"]][:7]
        cells = [fm.decode_cell(data[i:i + 10]) for i in range(0, len(data), 10)]
        ratio = hidden_ratio(cells, w, n["cell"], bounds)
        other = taken.setdefault((mid, n["cell"]), n["id"])
        if other != n["id"]:
            x, y = screen(n["cell"], w)
            used = {c for (m, c) in taken if m == mid}
            free = [c for c in GameMap.parse(mid, w, h, data).reachable(n["cell"])
                    if hidden_ratio(cells, w, c, bounds) == 0 and c not in used]
            free.sort(key=lambda c: abs(abs(screen(c, w)[0] - x) + abs(screen(c, w)[1] - y) - 4))
            errors.append(f"PNJ {n['id']} ({n['name']}), carte {mid} case {n['cell']} : case déjà occupée par le PNJ "
                          f"{other} ; cases dégagées proches : {free[:8]}")
        elif ratio > NPC_HIDDEN_MAX:
            x, y = screen(n["cell"], w)
            free = [c for c in GameMap.parse(mid, w, h, data).reachable(n["cell"])
                    if hidden_ratio(cells, w, c, bounds) == 0]
            free.sort(key=lambda c: abs(screen(c, w)[0] - x) + abs(screen(c, w)[1] - y))
            errors.append(f"PNJ {n['id']} ({n['name']}), carte {mid} case {n['cell']} : caché à {ratio:.0%} par le décor ; "
                          f"cases dégagées proches : {free[:8]}")
    fail("ÉCHEC du garde-fou de visibilité des PNJ", errors)


def build_sql(name: str, content: dict, lang_m: dict, links, layout=None, ctx=None, rooms=()) -> str:  # noqa: C901
    isl = content["island"]
    ctx = ctx or {}
    maps = ",".join(str(m) for m in isl["maps"])
    spell_ids = ",".join(str(s["id"]) for s in content["spells"])
    monster_ids = ",".join(str(m["id"]) for m in content["monsters"])
    group_ids = ",".join(str(g["id"]) for g in content["groups"])
    out = [
        f"-- GÉNÉRÉ par scripts/build_flavor.py depuis flavors/<jeu>/content/{name}.json : ne pas modifier à la main.",
        f"-- {isl['name']} : cartes recyclées isolées du monde Dofus, sorts, monstres, groupes. Idempotent.",
        "",
    ]
    if isl.get("start"):
        st = isl["start"]
        out += ["-- Départ, statue et point de retour de toutes les classes : sur l'île (données de jeu, pas de joueur).",
                f"UPDATE PLAYER_RACE SET MAP_ID = {st['map']}, CELL_ID = {st['cell']}, "
                f"ASTRUB_MAP_ID = {st['map']}, ASTRUB_CELL_ID = {st['cell']};", ""]
    out += [
        "-- Île isolée : plus de sortie vers le monde Dofus (bateaux, grottes), plus de PNJ ni de monstres d'origine.",
        f"DELETE FROM MAP_TRIGGER WHERE MAP_ID IN ({maps});",
        f"DELETE FROM NPC WHERE MAP_ID IN ({maps});",
        f"DELETE FROM MONSTER_GROUP_POSITION WHERE MAP_ID IN ({maps});",
        "",
    ]
    rows, triggers = layout
    out.append("-- Cartes de l'île (build_flavor.py#island_layout) : miroir, décor remplacé, coordonnées propres ; clé vide =")
    out.append("-- fichier de carte en clair, écrit dans le client du jeu par scripts/flavor_maps.py (lu ici par ce script).")
    for mid, data, places, x, y, _w, _h, _free, _keep in rows:
        out.append(f"UPDATE maps SET mapData = '{data}', places = '{places}', `key` = '', MAP_X = {x}, MAP_Y = {y} "
                   f"WHERE id = {mid};")
    for sub in isl.get("subareas", {}):  # sous-zones neuves : créées (nom de subarea_names, zone de l'île)
        out.append(f"INSERT INTO SUBAREA (SUBAREA_ID, AREA_ID, SUBAREA_NAME, CONQUESTABLE, ALIGNMENT) VALUES "
                   f"({int(sub)}, {int(isl['area_id'])}, {sql(isl['subarea_names'][sub])}, 0, 0) ON DUPLICATE KEY UPDATE "
                   f"AREA_ID = {int(isl['area_id'])}, SUBAREA_NAME = {sql(isl['subarea_names'][sub])};")
    for sub, sub_maps in isl.get("subareas", {}).items():
        out.append(f"UPDATE maps SET SUBAREA_ID = {int(sub)} WHERE id IN ({','.join(str(m) for m in sub_maps)});")
    out.append("")
    out.append(f"-- Déclencheurs entre cartes de l'île : ceux d'origine + {len(links)} liens ajoutés (build_flavor.py#island_links)")
    for m, cell, nb, arrival in triggers:
        out.append(f"INSERT INTO MAP_TRIGGER (MAP_ID, CELL_ID, ACTION, ARGUMENTS, CONDITIONS) VALUES "
                   f"({m}, {cell}, 0, '{nb},{arrival}', '') ON DUPLICATE KEY UPDATE ACTION = 0, "
                   f"ARGUMENTS = '{nb},{arrival}', CONDITIONS = '';")
    out.append("")
    for sub, label in isl.get("subarea_names", {}).items():
        out.append(f"UPDATE SUBAREA SET SUBAREA_NAME = {sql(label)}, AREA_ID = {int(isl['area_id'])} "
                   f"WHERE SUBAREA_ID = {int(sub)};")
    sua = isl.get("superarea", {}).get("id", 0)
    out.append(f"-- Super-zone {sua} : carte du monde propre au jeu ; téléportation MJ par la carte limitée à cette super-zone.")
    out.append(f"UPDATE AREA SET AREA_NAME = {sql(isl['name'])}, SUPERAREA_ID = {int(sua)} "
               f"WHERE AREA_ID = {int(isl['area_id'])};")
    out += ["", "-- Sorts (animations empruntées à des sorts existants)",
            f"DELETE FROM SPELL WHERE SPELL_ID IN ({spell_ids});"]
    for s in content["spells"]:
        lvl = c.client_spell_level(spell_level(s))
        cols = ", ".join([str(s["id"]), sql(s["name"]), "SPELL_SPRITE", "SPELL_SPRITE_ARG"] + [sql(lvl)] * 6 + ["''"])
        out.append("INSERT INTO SPELL (SPELL_ID, SPELL_NAME, SPELL_SPRITE, SPELL_SPRITE_ARG, SPELL_LVL_1, SPELL_LVL_2, "
                   "SPELL_LVL_3, SPELL_LVL_4, SPELL_LVL_5, SPELL_LVL_6, SPELL_TARGET) "
                   f"SELECT {cols} FROM SPELL WHERE SPELL_ID = {int(s['sprite_from'])};")
    items = content.get("items", [])
    if items:
        item_ids = ",".join(str(i["id"]) for i in items)
        out += ["", "-- Objets (ressources, consommables, clef, équipements, armes, Fruit d'Écho) et panoplies",
                f"DELETE FROM ITEM_TEMPLATE WHERE ITEM_TEMPLATE_ID IN ({item_ids});"]
        for it in items:
            w = it.get("weapon")
            info = (f"{w['ap']};{w['range'][0]};{w['range'][1]};{w['crit_rate']};{w['fail_rate']};{w['crit_bonus']};0"
                    if w else None)
            out.append("INSERT INTO ITEM_TEMPLATE (ITEM_TEMPLATE_ID, ITEM_TYPE, ITEM_NAME, ITEM_LEVEL, ITEM_EFFECTS, WEIGHT, "
                       "ITEM_SET_ID, PRICE, CONDITIONS, WEAPON_INFO) VALUES "
                       f"({it['id']}, {it['type']}, {sql(it['name'][:50])}, {it['level']}, {sql(item_effects(it))}, "
                       f"{it['weight']}, {it.get('set', 0)}, {it['price']}, '', {sql(info) if info else 'NULL'});")
        sets = content.get("item_sets", [])
        if sets:
            out.append(f"DELETE FROM ITEM_SET WHERE ITEM_SET_ID IN ({','.join(str(st['id']) for st in sets)});")
            for st in sets:
                out.append(f"INSERT INTO ITEM_SET (ITEM_SET_ID, ITEM_SET_NAME, ITEM_SET_BONUS) VALUES "
                           f"({st['id']}, {sql(st['name'][:50])}, {sql(set_bonus(st))});")
    npcs = content.get("npcs", [])
    if npcs:
        tids = ",".join(str(n["id"]) for n in npcs)
        questions = [q for n in npcs for q in n["questions"]]
        responses = {r[0]: r for q in questions for r in q["responses"]}
        out += ["", "-- PNJ (apparence empruntée à un PNJ existant) et dialogues",
                f"DELETE FROM NPC WHERE NPC_TEMPLATE_ID IN ({tids});",
                f"DELETE FROM NPC_TEMPLATE WHERE NPC_TEMPLATE_ID IN ({tids});",
                f"DELETE FROM NPC_QUESTION WHERE QUESTION_ID IN ({','.join(str(q['id']) for q in questions)});",
                f"DELETE FROM NPC_RESPONSE_ACTION WHERE RESPONSE_ID IN ({','.join(str(r) for r in sorted(responses))});"]
        for n in npcs:
            out.append("INSERT INTO NPC_TEMPLATE (NPC_TEMPLATE_ID, GFXID, SCALE_X, SCALE_Y, SEX, COLOR1, COLOR2, COLOR3, "
                       f"ACCESSORIES, EXTRA_CLIP, CUSTOM_ARTWORK, STORE_ITEMS) SELECT {n['id']}, GFXID, SCALE_X, SCALE_Y, SEX, "
                       "COLOR1, COLOR2, COLOR3, ACCESSORIES, EXTRA_CLIP, CUSTOM_ARTWORK, "
                       f"{sql(','.join(map(str, npc_store(n)))) if npc_store(n) else 'NULL'} FROM NPC_TEMPLATE "
                       f"WHERE NPC_TEMPLATE_ID = {int(n['look_from'])};")
            opening = ";".join(str(q) for q in npc_opening(n))
            out.append(f"INSERT INTO NPC (NPC_ID, NPC_TEMPLATE_ID, MAP_ID, CELL_ID, ORIENTATION, QUESTIONS) VALUES "
                       f"({n['id']}, {n['id']}, {n['map']}, {n['cell']}, {n['orientation']}, '{opening}');")
        priced = sorted({(STORES[n["store"]]["price"], i) for n in npcs if isinstance(n.get("store"), str)
                         and "price" in STORES[n["store"]] for i in npc_store(n)})
        for price in sorted({p_ for p_, _ in priced}):
            out.append(f"-- Boutique : prix d'achat ({price} kamas)")
            out.append(f"UPDATE ITEM_TEMPLATE SET PRICE = {price} WHERE ITEM_TEMPLATE_ID IN "
                       f"({','.join(str(i) for p_, i in priced if p_ == price)});")
        out.append("-- Questions : CONDITIONS évaluées si npc.dialog.conditions (DialogCondition : PO=objet[,n], PO!objet, PL>n)")
        for q in questions:
            out.append(f"INSERT INTO NPC_QUESTION (QUESTION_ID, RESPONSE_IDS, PARAMETERS, CONDITIONS) VALUES "
                       f"({q['id']}, '{';'.join(str(r[0]) for r in q['responses'])}', '', {sql(q.get('condition', ''))});")
        for rid in sorted(responses):
            for a in actions_of(responses[rid][2]):
                arg = resolve(str(a[1]), ctx) if len(a) > 1 else ""
                out.append(f"INSERT INTO NPC_RESPONSE_ACTION (RESPONSE_ID, ACTION, ARGUMENTS) VALUES "
                           f"({rid}, '{a[0]}', {sql(arg)});")
    quests = content.get("quests", [])
    if quests:
        out += ["", "-- Quêtes (fenêtre « Tes quêtes ») : OBJECTIVES = « id,objet,quantité;… », sans objet = coché à la fin",
                "CREATE TABLE IF NOT EXISTS QUEST_TEMPLATE (QUEST_ID INTEGER PRIMARY KEY, STEP_ID INTEGER, DIALOG_ID INTEGER, "
                "OBJECTIVES VARCHAR(255));",
                f"DELETE FROM QUEST_TEMPLATE WHERE QUEST_ID IN ({','.join(str(q['id']) for q in quests)});"]
        for q in quests:
            # Rappel du dialogue (bulle de la fenêtre) : la réplique qui donne la mission
            dialog = q["question_base"] + max(0, len(q["intro"]) - 2)
            objectives = ";".join(o for _, _, o in quest_objectives(q))
            out.append("INSERT INTO QUEST_TEMPLATE (QUEST_ID, STEP_ID, DIALOG_ID, OBJECTIVES) VALUES "
                       f"({q['id']}, {q['id']}, {dialog}, {sql(objectives)});")
    out += ["", "-- Monstres (un grade chacun, sprites recyclés)",
            f"DELETE FROM MONSTER_TEMPLATE WHERE MONSTER_ID IN ({monster_ids});",
            f"DELETE FROM MONSTER_REWARD WHERE MONSTER_ID IN ({monster_ids});",
            f"DELETE FROM MONSTER_REWARD_ITEM WHERE MONSTER_ID IN ({monster_ids});"]
    spells_by_id = {s["id"]: s for s in content["spells"]}
    for m in content["monsters"]:
        gfx = int(lang_m[m["gfx_from"]]["g"])
        ch = {CHAR["pa"]: m["pa"], CHAR["pm"]: m["pm"], CHAR["dodge_pa"]: m["level"], CHAR["dodge_pm"]: m["level"]}
        if monster_summons(m, spells_by_id):  # sans cette caractéristique le serveur refuse toute invocation (plafond 0)
            ch[CHAR["summons"]] = m.get("max_summons", 1)
        for k, v in m["stats"].items():
            ch[CHAR[k]] = v
        for k, v in m["res_flat"].items():
            ch[RES_FLAT[k]] = v
        for k, v in m["res_pct"].items():
            ch[RES_PCT[k]] = v
        chars = f"{m['level']}@" + "".join(f"{b32(k)}:{b32(v)};" for k, v in sorted(ch.items()) if v)
        spells = ";".join(f"{sid}@1" for sid in m["spells"])
        init = m["level"] * 10 + m["stats"].get("agility", 0)
        out.append("INSERT INTO MONSTER_TEMPLATE (MONSTER_ID, MONSTER_NAME, GFXID, COLORS, AI, CHARACTERISTICS, "
                   f"LIFE_POINTS, INITIATIVES, SPELLS) VALUES ({m['id']}, {sql(m['name'])}, {gfx}, '-1,-1,-1', "
                   f"{sql(m['ai'])}, {sql(chars)}, {sql(str(m['hp']))}, {sql(str(init))}, {sql(spells)});")
        out.append(f"INSERT INTO MONSTER_REWARD (MONSTER_ID, MIN_KAMAS, MAX_KAMAS, EXPERIENCES) VALUES "
                   f"({m['id']}, {m['kamas'][0]}, {m['kamas'][1]}, {sql(str(m['xp']))});")
        for iid, rate, pp in m.get("drops", []):
            out.append(f"INSERT INTO MONSTER_REWARD_ITEM (MONSTER_ID, ITEM_TEMPLATE_ID, QUANTITY, DISCERNMENT, RATE) "
                       f"VALUES ({m['id']}, {iid}, 1, {pp}, {rate});")
    out += ["", "-- Groupes de monstres (case -1 = apparition aléatoire)",
            f"DELETE FROM MONSTER_GROUP_POSITION WHERE MONSTER_GROUP_ID IN ({group_ids});",
            f"DELETE FROM MONSTER_GROUP WHERE MONSTER_GROUP_ID IN ({group_ids});"]
    for g in content["groups"]:
        if g.get("fixed"):
            monsters, size = "|".join(str(mid) for mid, _ in g["monsters"]), 0
        else:
            monsters, size = "|".join(f"{mid}x{rate}" for mid, rate in g["monsters"]), g["max_size"]
        out.append("INSERT INTO MONSTER_GROUP (MONSTER_GROUP_ID, RESPAWN_TIME, MAX_SIZE, MAX_COUNT, MONSTERS, COMMENT, "
                   "WIN_FIGHT_TELEPORT_MAP_ID, WIN_FIGHT_TELEPORT_CELL_ID, FIXED_TEAM_NUMBER) VALUES "
                   f"({g['id']}, {g['respawn_ms']}, {size}, {g['max_count']}, {sql(monsters)}, "
                   f"{sql(g['name'][:24])}, 0, 0, 0);")
        for map_id in g["maps"]:
            out.append(f"INSERT INTO MONSTER_GROUP_POSITION (MAP_ID, CELL_ID, MONSTER_GROUP_ID) "
                       f"VALUES ({map_id}, -1, {g['id']});")
    dg = content.get("dungeon")
    if dg:
        room_maps = ",".join(str(r["map"]) for r in rooms)
        gids = ",".join(str(r["group_id"]) for r in rooms)
        out += ["", f"-- Donjon « {dg['name']} » : {len(rooms)} salles (cartes de donjon recyclées, isolées). Un groupe fixe par",
                "-- salle ; la victoire mène à la salle suivante (WIN_FIGHT_TELEPORT), la dernière ramène sur l'île.",
                f"DELETE FROM MAP_TRIGGER WHERE MAP_ID IN ({room_maps});",
                f"DELETE FROM NPC WHERE MAP_ID IN ({room_maps});",
                f"DELETE FROM MONSTER_GROUP_POSITION WHERE MAP_ID IN ({room_maps});",
                f"DELETE FROM MONSTER_GROUP_POSITION WHERE MONSTER_GROUP_ID IN ({gids});",
                f"DELETE FROM MONSTER_GROUP WHERE MONSTER_GROUP_ID IN ({gids});"]
        for r in rooms:
            if r["clean"]:
                out.append(f"UPDATE maps SET mapData = '{r['clean']}', `key` = '' WHERE id = {r['map']};")
            if r.get("new_places"):
                out.append(f"UPDATE maps SET places = '{r['new_places']}' WHERE id = {r['map']};")
        for i, r in enumerate(rooms):
            nxt = rooms[i + 1] if i + 1 < len(rooms) else dg["exit"]
            monsters = "|".join(str(mid) for mid, count in r["monsters"] for _ in range(count))
            out.append(f"-- Salle {i + 1} : {r['name']} (arrivée case {r['cell']})")
            out.append("INSERT INTO MONSTER_GROUP (MONSTER_GROUP_ID, RESPAWN_TIME, MAX_SIZE, MAX_COUNT, MONSTERS, COMMENT, "
                       "WIN_FIGHT_TELEPORT_MAP_ID, WIN_FIGHT_TELEPORT_CELL_ID, FIXED_TEAM_NUMBER) VALUES "
                       f"({r['group_id']}, {dg.get('respawn_ms', 10000)}, 0, 1, {sql(monsters)}, "
                       f"{sql((dg['name'] + ' ' + str(i + 1))[:24])}, {nxt['map']}, {nxt['cell']}, 0);")
            out.append(f"INSERT INTO MONSTER_GROUP_POSITION (MAP_ID, CELL_ID, MONSTER_GROUP_ID) "
                       f"VALUES ({r['map']}, -1, {r['group_id']});")
        subs = sorted({r["subarea"] for r in rooms})
        for sub in subs:
            out.append(f"UPDATE SUBAREA SET SUBAREA_NAME = {sql(dg['name'])}, AREA_ID = {int(isl['area_id'])} "
                       f"WHERE SUBAREA_ID = {sub};")
    return "\n".join(out) + "\n"


def build_as2(name: str, content: dict, lang_m: dict, lang_i: dict, rows: list[tuple], rooms=()) -> list[str]:
    """Données d'une île pour le mod de textes (lignes AS2), assemblées par as2_file."""
    isl = content["island"]
    lines = [f"// --- {name}.json : {isl['name']}"]
    # Cartes de l'île : coordonnées propres (bandeau, carte du monde), fond retourné pour les cartes en miroir
    sub_of = {int(m): int(sub) for sub, ms in isl.get("subareas", {}).items() for m in ms}
    for mid, _data, _places, x, y, _w, _h, _free, _keep in rows:
        # [x, y] ou [x, y, sous-zone] : le client lit la sous-zone d'une carte dans getMapText(id).sa
        lines.append(f'_global.LDDF.ft.MAP["{mid}"] = [{x}, {y}{", " + str(sub_of[mid]) if mid in sub_of else ""}];')
        if isl.get("mirror"):
            lines.append(f'_global.LDDF.ft.MIRROR["{mid}"] = true;')
    sua = isl.get("superarea")
    if sua:
        lines.append(f'_global.LDDF.ft.SUPER = {int(sua["id"])};')
        lines.append(f'_global.LDDF.ft.SUA["{int(sua["id"])}"] = {as2(sua["name"])};')
    for s in content["spells"]:
        lvl = spell_level(s)
        obj = {"n": s["name"], "d": s["description"]}
        for i in range(1, 7):
            obj[f"l{i}"] = lvl
        lines.append(f'_global.LDDF.ft.S["{s["id"]}"] = {as2(obj)};')
    for m in content["monsters"]:
        src = lang_m[m["gfx_from"]]
        r = [m["res_pct"].get(k, 0) for k in ("neutral", "earth", "fire", "water", "air")] + [m["level"], m["level"]]
        obj = {"n": m["name"], "g": int(src["g"]), "b": int(lang_m[m["race_from"]]["b"]), "a": -1, "k": False,
               "g1": {"l": m["level"], "r": r}}
        lines.append(f'_global.LDDF.ft.M["{m["id"]}"] = {as2(obj)};')
    for it in content.get("items", []):
        obj = dict(lang_i[it["icon_from"]])  # icône, animation d'arme, usage : ceux de l'objet emprunté
        for k in ("s", "e", "c"):
            obj.pop(k, None)
        if int(obj["t"]) != it["type"]:
            # Icône = clips/items/<type>/<gfx>.swf (Item#iconFile) : rangée sous le type de l'objet emprunté.
            # Copie à clips/items/<type>/<id>.swf (item_icons, faite par patch-client.sh) ; seulement pour un
            # type différent : l'apparence portée (coiffe, cape, arme) dépend du gfx, garder celui d'origine.
            obj["g"] = it["id"]
        obj.update({"n": it["name"], "t": it["type"], "d": it["description"], "l": it["level"], "w": it["weight"],
                    "p": it["price"]})
        if it.get("set"):
            obj["s"] = it["set"]
        ranges = item_ranges(it)
        if ranges:
            obj["lr"] = ranges
        if it["type"] == FRUIT_TYPE:
            obj["u"] = True  # bouton « Utiliser » : le fruit se mange
            obj.pop("ut", None)
        w = it.get("weapon")
        if w:
            obj["e"] = [w["crit_bonus"], w["ap"], w["range"][0], w["range"][1], w["crit_rate"], w["fail_rate"], False, True]
        lines.append(f'_global.LDDF.ft.I["{it["id"]}"] = {as2(obj)};')
    for st in content.get("item_sets", []):
        members = [it["id"] for it in content.get("items", []) if it.get("set") == st["id"]]
        lines.append(f'_global.LDDF.ft.IS["{st["id"]}"] = {as2({"n": st["name"], "i": members})};')
    for n in content.get("npcs", []):
        # Prix affiché par le client (Item#price = langue `p` : 1 kama pour 4 parchemins) = prix de la boutique
        if isinstance(n.get("store"), str) and "price" in STORES[n["store"]]:
            for i in npc_store(n):
                lines.append(f'_global.LDDF.ft.IP["{i}"] = {STORES[n["store"]]["price"]};')
        # Actions du menu du PNJ (npc_fr `N.a`) : 1 = Acheter/Vendre, 3 = Parler
        lines.append(f'_global.LDDF.ft.N["{n["id"]}"] = {as2({"n": n["name"], "a": [1, 3] if npc_store(n) else [3]})};')
        for q in n["questions"]:
            lines.append(f'_global.LDDF.ft.DQ["{q["id"]}"] = {as2(q["text"])};')
            for rid, label, _ in q["responses"]:
                lines.append(f'_global.LDDF.ft.DR["{rid}"] = {as2(label)};')
    coords = {r[0]: (r[3], r[4]) for r in rows}
    npcs = {n["id"]: n for n in content.get("npcs", [])}
    for q in content.get("quests", []):
        rw = q["rewards"]
        x, y = coords[npcs[q["npc"]]["map"]]
        lines.append(f'_global.LDDF.ft.QQ["{q["id"]}"] = {as2(q["title"])};')
        step = {"n": q["title"], "d": q["summary"] + "\n" + "\n".join(f"- {o}" for o in q["objectives"]),
                "r": [rw.get("xp"), rw.get("kamas"), rw.get("items") or None, None, None, None]}
        lines.append(f'_global.LDDF.ft.QS["{q["id"]}"] = {as2(step)};')
        for oid, text, _ in quest_objectives(q):
            lines.append(f'_global.LDDF.ft.QO["{oid}"] = {as2({**text, "x": x, "y": y})};')
    for sub, label in isl.get("subarea_names", {}).items():
        lines.append(f'_global.LDDF.ft.SA["{int(sub)}"] = {as2(label)};')
        lines.append(f'_global.LDDF.ft.SAA["{int(sub)}"] = {int(isl["area_id"])};')
    lines.append(f'_global.LDDF.ft.A["{int(isl["area_id"])}"] = {as2(isl["name"])};')
    dg = content.get("dungeon")
    if dg:
        coords = {r[0]: (r[3], r[4]) for r in rows}[dg["coords_from"]]
        for r in rooms:
            lines.append(f'_global.LDDF.ft.MAP["{r["map"]}"] = [{coords[0]}, {coords[1]}];')
        for sub in sorted({r["subarea"] for r in rooms}):
            lines.append(f'_global.LDDF.ft.SA["{sub}"] = {as2(dg["name"])};')
            lines.append(f'_global.LDDF.ft.SAA["{sub}"] = {int(isl["area_id"])};')
    return lines


AS2_CHUNK = 40000  # octets par bloc : table de constantes d'un DoAction limitée à 65535 octets


def as2_data_files(stem: str, lines: list[str]) -> dict[str, str]:
    """Textes d'une île en fichiers « // @data » : un DoAction chacun (patch-client-mods.py)."""
    chunks, size = [[]], 0
    for line in lines:
        n = len(line.encode("utf-8")) + 1
        if size + n > AS2_CHUNK:
            chunks.append([])
            size = 0
        chunks[-1].append(line)
        size += n
    head = ("// @flag MOD_FLAVOR_TEXTS\n// @data\n"
            "// GÉNÉRÉ par scripts/build_flavor.py depuis flavors/<jeu>/content/*.json : ne pas modifier à la main.\n")
    return {f"71-{stem}-{i + 1}.as": head + "\n".join(c) + "\n" for i, c in enumerate(chunks)}


def as2_file() -> str:
    lines = [
        "// @flag MOD_FLAVOR_TEXTS",
        "// GÉNÉRÉ par scripts/build_flavor.py depuis flavors/<jeu>/content/*.json : ne pas modifier à la main.",
        "// Textes et données du jeu pour le client (qui les lit d'ordinaire dans data/lang) : nouveaux monstres et",
        "// sorts, zones renommées. Remplace la réponse de DofusTranslator#get*Text pour les identifiants listés.",
        "if (_global.LDDF.ft == undefined) { _global.LDDF.ft = {M: new Object(), S: new Object(), SA: new Object(), "
        "A: new Object(), I: new Object(), IS: new Object(), N: new Object(), DQ: new Object(), DR: new Object(), "
        "MAP: new Object(), MIRROR: new Object(), SUA: new Object(), SAA: new Object(), QQ: new Object(), QS: new Object(), QO: new Object(), IP: new Object()}; }",
    ]
    lines += [
        '_global.LDDF.register("flavor-texts", function(loader)',
        "{",
        "   var T = _global.dofus.utils.DofusTranslator.prototype;",
        "   var L = _global.LDDF;",
        "   L.ftOrig = {M: T.getMonstersText, S: T.getSpellText, SA: T.getMapSubAreaText, A: T.getMapAreaText,",
        "      I: T.getItemUnicText, IS: T.getItemSetText, N: T.getNonPlayableCharactersText,",
        "      DQ: T.getDialogQuestionText, DR: T.getDialogResponseText, MAP: T.getMapText, AI: T.getMapAreaInfos,",
        "      SUA: T.getMapSuperAreaText, BUILD: _global.ank.battlefield.MapHandler.prototype.build};",
        "   L.ftOrig.QQ = T.getQuestText;",
        "   L.ftOrig.QS = T.getQuestStepText;",
        "   L.ftOrig.QO = T.getQuestObjectiveText;",
        "   // Quêtes : noms, étapes (description, récompenses) et objectifs de la fenêtre « Tes quêtes »",
        "   T.getQuestText = function(id)",
        "   {",
        "      var d = _global.LDDF.ft.QQ[String(id)];",
        "      return d != undefined ? d : _global.LDDF.ftOrig.QQ.apply(this, arguments);",
        "   };",
        "   T.getQuestStepText = function(id)",
        "   {",
        "      var d = _global.LDDF.ft.QS[String(id)];",
        "      return d != undefined ? d : _global.LDDF.ftOrig.QS.apply(this, arguments);",
        "   };",
        "   T.getQuestObjectiveText = function(id)",
        "   {",
        "      var d = _global.LDDF.ft.QO[String(id)];",
        "      return d != undefined ? d : _global.LDDF.ftOrig.QO.apply(this, arguments);",
        "   };",
        "   // Coordonnées propres à l'île (copie : l'objet d'origine est celui du cache de langue)",
        "   T.getMapText = function(id)",
        "   {",
        "      var o = _global.LDDF.ftOrig.MAP.apply(this, arguments);",
        "      var p = _global.LDDF.ft.MAP[String(id)];",
        "      if (p == undefined) { return o; }",
        "      var r = new Object();",
        "      for (var k in o) { r[k] = o[k]; }",
        "      r.x = p[0];",
        "      r.y = p[1];",
        "      if (p[2] != undefined) { r.sa = p[2]; }",
        "      return r;",
        "   };",
        "   // Super-zone du jeu : la carte du monde charge clips/maps/<super-zone>.swf",
        "   T.getMapAreaInfos = function(sa)",
        "   {",
        "      var o = _global.LDDF.ftOrig.AI.apply(this, arguments);",
        "      var F = _global.LDDF.ft;",
        "      if (o != undefined && F.SUPER != undefined && F.SA[String(sa)] != undefined)",
        "      {",
        "         o.superareaID = F.SUPER;",
        "         o.superarea = F.SUA[String(F.SUPER)];",
        "      }",
        "      return o;",
        "   };",
        "   T.getMapSuperAreaText = function(id)",
        "   {",
        "      var n = _global.LDDF.ft.SUA[String(id)];",
        "      return n != undefined ? n : _global.LDDF.ftOrig.SUA.apply(this, arguments);",
        "   };",
        "   // Cartes en miroir : les cases le sont déjà (fichiers de carte du jeu), l'image de fond non -> retournée",
        "   // autour de l'axe central de la carte (cases de x = 0 à (largeur - 1) x CELL_WIDTH).",
        "   _global.ank.battlefield.MapHandler.prototype.build = function(oMap)",
        "   {",
        "      var r = _global.LDDF.ftOrig.BUILD.apply(this, arguments);",
        "      if (oMap != undefined && _global.LDDF.ft.MIRROR[String(oMap.id)] == true)",
        "      {",
        "         var bg = this._mcContainer.ExternalContainer.Ground.background;",
        "         if (bg != undefined && bg._xscale > 0)",
        "         {",
        "            var w = (oMap.width - 1) * _global.ank.battlefield.Constants.CELL_WIDTH;",
        "            bg._xscale = - bg._xscale;",
        "            bg._x = w - bg._x;",
        "         }",
        "      }",
        "      return r;",
        "   };",
        "   T.getNonPlayableCharactersText = function(id)",
        "   {",
        "      var d = _global.LDDF.ft.N[String(id)];",
        "      return d != undefined ? d : _global.LDDF.ftOrig.N.apply(this, arguments);",
        "   };",
        "   T.getDialogQuestionText = function(id)",
        "   {",
        "      var d = _global.LDDF.ft.DQ[String(id)];",
        "      return d != undefined ? d : _global.LDDF.ftOrig.DQ.apply(this, arguments);",
        "   };",
        "   T.getDialogResponseText = function(id)",
        "   {",
        "      var d = _global.LDDF.ft.DR[String(id)];",
        "      return d != undefined ? d : _global.LDDF.ftOrig.DR.apply(this, arguments);",
        "   };",
        "   T.getItemUnicText = function(id)",
        "   {",
        "      var d = _global.LDDF.ft.I[String(id)];",
        "      if (d != undefined) { return d; }",
        "      var o = _global.LDDF.ftOrig.I.apply(this, arguments);",
        "      var p = _global.LDDF.ft.IP[String(id)];",
        "      if (p == undefined || o == undefined) { return o; }",
        "      // Prix de boutique du jeu (IP) : copie, l'objet d'origine est celui du cache de langue",
        "      var c = new Object();",
        "      for (var k in o) { c[k] = o[k]; }",
        "      c.p = p;",
        "      return c;",
        "   };",
        "   T.getItemSetText = function(id)",
        "   {",
        "      var d = _global.LDDF.ft.IS[String(id)];",
        "      return d != undefined ? d : _global.LDDF.ftOrig.IS.apply(this, arguments);",
        "   };",
        "   T.getMonstersText = function(id)",
        "   {",
        "      var d = _global.LDDF.ft.M[String(id)];",
        "      return d != undefined ? d : _global.LDDF.ftOrig.M.apply(this, arguments);",
        "   };",
        "   T.getSpellText = function(id)",
        "   {",
        "      var d = _global.LDDF.ft.S[String(id)];",
        "      return d != undefined ? d : _global.LDDF.ftOrig.S.apply(this, arguments);",
        "   };",
        "   T.getMapSubAreaText = function(id)",
        "   {",
        "      var o = _global.LDDF.ftOrig.SA.apply(this, arguments);",
        "      var n = _global.LDDF.ft.SA[String(id)];",
        "      if (n != undefined)",
        "      {",
        "         if (o == undefined) { o = new Object(); }",
        "         o.n = n;",
        "         var a = _global.LDDF.ft.SAA[String(id)];",
        "         if (a != undefined) { o.a = a; }",
        "      }",
        "      return o;",
        "   };",
        "   T.getMapAreaText = function(id)",
        "   {",
        "      var o = _global.LDDF.ftOrig.A.apply(this, arguments);",
        "      var n = _global.LDDF.ft.A[String(id)];",
        "      if (n != undefined)",
        "      {",
        "         if (o == undefined) { o = new Object(); }",
        "         o.n = n;",
        "      }",
        "      return o;",
        "   };",
        "});",
    ]
    return "\n".join(lines) + "\n"


def item_icons(contents: list[dict], lang_i: dict) -> str:
    """Icônes à copier dans le client du jeu (patch-client.sh) : « source destination » relatifs au client,
    pour les objets dont le type diffère de celui de l'objet emprunté (cf. build_as2)."""
    lines = ["# Généré par scripts/build_flavor.py : icônes d'objets copiées par scripts/patch-client.sh",
             "# (source = icône de l'objet emprunté, destination = clips/items/<type de l'objet>/<id>.swf)"]
    for content in contents:
        for it in content.get("items", []):
            src = lang_i[it["icon_from"]]
            if int(src["t"]) != it["type"]:
                lines.append(f"clips/items/{src['t']}/{src['g']}.swf clips/items/{it['type']}/{it['id']}.swf")
    return "\n".join(lines) + "\n"


def check_all(contents: list[tuple[Path, dict]], source_db: str, only: bool = False) -> None:
    """Assertions entre îles : identifiants uniques, apparences de PNJ existantes."""
    errors = []
    for kind, key in (("sort", "spells"), ("monstre", "monsters"), ("objet", "items"), ("panoplie", "item_sets"),
                      ("PNJ", "npcs"), ("groupe", "groups"), ("quête", "quests")):
        seen: dict[int, str] = {}
        for src, content in contents:
            for x in content.get(key, []):
                if x["id"] in seen:
                    errors.append(f"{kind} {x['id']} défini dans {seen[x['id']]} et {src.name}")
                seen[x["id"]] = src.name
    qids: dict[int, str] = {}
    rids: dict[int, tuple] = {}
    for src, content in contents:
        for n in content.get("npcs", []):
            for q in n["questions"]:
                if q["id"] in qids and qids[q["id"]] != src.name:
                    errors.append(f"question {q['id']} définie dans {qids[q['id']]} et {src.name}")
                qids[q["id"]] = src.name
                for rid, label, action in q["responses"]:
                    if rids.setdefault(rid, (label, action)) != (label, action):
                        errors.append(f"réponse {rid} définie différemment dans deux îles")
    keys = [c["island"]["key"] for _, c in contents]
    if len(set(keys)) != len(keys):
        errors.append("deux îles avec la même clé")
    if not only and sum(1 for _, c in contents if c["island"].get("start")) != 1:
        errors.append("une et une seule île doit porter le départ des classes (island.start)")
    # Retours en jeu des îles 1 et 2 : tout objet tombe d'un monstre ; pas de sosies ; une panoplie par élément
    map_of: dict[int, str] = {}
    gfx_of: dict[int, str] = {}
    sub_of: dict[str, str] = {}
    icons: dict[int, tuple[int, str, bool]] = {}  # icône empruntée -> (objet, île, partage voulu), toutes îles confondues
    all_maps = sorted({m for _, c in contents for m in c["island"]["maps"]})
    src_sub = {int(r[0]): int(r[1]) for r in db_query(source_db, f"SELECT id, SUBAREA_ID FROM maps WHERE id IN "
                                                                 f"({','.join(map(str, all_maps))})")}
    for src, content in contents:
        dropped = {d[0] for m in content["monsters"] for d in m.get("drops", [])}
        errors += [f"{src.name} : objet {it['id']} « {it['name']} » ne tombe d'aucun monstre"
                   for it in content.get("items", []) if it["id"] not in dropped
                   and not any(it["id"] in st["items"] for st in STORES.values())]  # vendu en boutique
        rooms = [r["map"] for r in (content.get("dungeon") or {}).get("rooms", [])]
        for mid in content["island"]["maps"] + rooms:
            if mid in map_of:
                errors.append(f"carte {mid} utilisée deux fois ({map_of[mid]}, {src.name})")
            map_of[mid] = src.name
        for sub in content["island"].get("subarea_names", {}):
            if sub in sub_of:
                errors.append(f"sous-zone {sub} renommée par {sub_of[sub]} et {src.name}")
            sub_of[sub] = src.name
        # Sous-zones : celle d'une carte = celle de la base, sauf `subareas` ; chaque sous-zone renommée doit avoir une carte
        isl = content["island"]
        effective = {m: src_sub[m] for m in isl["maps"] if m in src_sub}
        for sub, sub_maps in isl.get("subareas", {}).items():
            if sub not in isl.get("subarea_names", {}):
                errors.append(f"{src.name} : `subareas` {sub} sans nom dans `subarea_names`")
            for m in sub_maps:
                if m not in effective:
                    errors.append(f"{src.name} : `subareas` {sub} : carte {m} hors de l'île")
                else:
                    effective[m] = int(sub)
        for sub, label in isl.get("subarea_names", {}).items():
            if int(sub) not in effective.values():
                errors.append(f"{src.name} : sous-zone {sub} « {label} » (subarea_names) ne contient aucune carte de l'île")
        for m in content["monsters"]:
            if m["gfx_from"] in gfx_of:
                errors.append(f"monstre {m['id']} : apparence {m['gfx_from']} déjà prise par {gfx_of[m['gfx_from']]}")
            gfx_of[m["gfx_from"]] = m["name"]
        # Règle de l'humain (4/12) : sur chaque île, une panoplie intelligence complète tombe de
        # monstres combattus hors donjon (dans un groupe de l'île, pas seulement dans une salle).
        outside = {mid for g in content.get("groups", []) for mid, _ in g["monsters"]}
        dropped_outside = {d[0] for m in content["monsters"] if m["id"] in outside for d in m.get("drops", [])}
        int_sets = [st for st in content.get("item_sets", [])
                    if "intelligence" in st["bonus_by_count"][max(st["bonus_by_count"], key=int)]]
        if not any(all(it["id"] in dropped_outside for it in content["items"] if it.get("set") == st["id"])
                   for st in int_sets):
            missing = {st["id"]: [it["id"] for it in content["items"]
                                  if it.get("set") == st["id"] and it["id"] not in dropped_outside] for st in int_sets}
            errors.append(f"{src.name} : aucune panoplie intelligence complète hors donjon "
                          f"(pièces seulement en donjon ou sans drop : {missing})")
        if content["island"].get("order", 1) >= 3:
            for st in content.get("item_sets", []):
                n = sum(it.get("set") == st["id"] for it in content["items"])
                if n != max(int(k) for k in st["bonus_by_count"]):
                    errors.append(f"panoplie {st['id']} : {n} pièces, bonus prévus jusqu'à {max(st['bonus_by_count'])}")
            for elem in ("strength", "intelligence", "chance", "agility"):
                if not any(elem in st["bonus_by_count"]["2"] for st in content.get("item_sets", [])):
                    errors.append(f"{src.name} : aucune panoplie {elem}")
        # Icônes : une par objet, toutes îles confondues (exception : `"icon_shared_ok": true` sur l'un des deux objets)
        for it in content.get("items", []):
            prev = icons.get(it["icon_from"])
            if prev and not (prev[2] or it.get("icon_shared_ok")):
                errors.append(f"objets {prev[0]} ({prev[1]}) et {it['id']} ({src.name}) : même icône ({it['icon_from']})")
            icons.setdefault(it["icon_from"], (it["id"], src.name, bool(it.get("icon_shared_ok"))))
    sold = {i for _, c in contents for n in c.get("npcs", []) for i in npc_store(n)}
    own_items = {it["id"] for _, c in contents for it in c.get("items", [])}
    if sold - own_items:
        found = {int(r[0]) for r in db_query(source_db, "SELECT ITEM_TEMPLATE_ID FROM ITEM_TEMPLATE WHERE ITEM_TEMPLATE_ID IN "
                                                        f"({','.join(map(str, sorted(sold - own_items)))})")}
        errors += [f"objet {i} vendu par un PNJ absent d'ITEM_TEMPLATE" for i in sorted(sold - own_items - found)]
    prices = {}
    for _, c in contents:
        for n in c.get("npcs", []):
            if isinstance(n.get("store"), str) and "price" in STORES.get(n["store"], {}):
                for i in npc_store(n):
                    if prices.setdefault(i, STORES[n["store"]]["price"]) != STORES[n["store"]]["price"]:
                        errors.append(f"objet {i} : deux prix de boutique différents")
    looks = {int(n["look_from"]) for _, c in contents for n in c.get("npcs", [])}
    if looks:
        found = {int(r[0]) for r in db_query(source_db, "SELECT NPC_TEMPLATE_ID FROM NPC_TEMPLATE WHERE NPC_TEMPLATE_ID IN "
                                                        f"({','.join(map(str, sorted(looks)))})")}
        errors += [f"apparence de PNJ {t} (look_from) absente de NPC_TEMPLATE" for t in sorted(looks - found)]
    fail("ÉCHEC des assertions entre îles", errors)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--flavor", default="flotte")
    ap.add_argument("--client", default=default_client(),
                    help="client de référence (sprites, races) ; défaut : $LDDF_CLIENT_DIR, <dépôt>/client, "
                         "sinon le client du checkout principal (worktree)")
    ap.add_argument("--source-db", default="araknemu_clean",
                    help="base de référence pour les cartes et leurs déclencheurs (seed seul, sans calque de flavor)")
    ap.add_argument("--check", action="store_true", help="échoue si les fichiers générés ne sont pas à jour")
    ap.add_argument("--only", help="contrôle une seule île (nom du JSON sans extension), sans toucher aux fichiers générés "
                                   "(exige --out)")
    ap.add_argument("--out", help="dossier où écrire les sorties au lieu de flavors/<jeu>/ (une île avec --only, "
                                  "toutes les îles sinon) : rien n'est écrit dans le dépôt")
    ap.add_argument("--content-dir", help="lit les JSON de contenu dans ce dossier (essais sur une copie ; exige --out)")
    ap.add_argument("--lenient", action="store_true",
                    help="diagnostic : les garde-fous affichent leurs erreurs sans arrêter la génération")
    args = ap.parse_args()
    global LENIENT
    LENIENT = args.lenient

    fdir = ROOT / "flavors" / args.flavor
    if args.only and not args.out:
        sys.exit("--only exige --out")
    if args.content_dir and not args.out:
        sys.exit("--content-dir exige --out")
    if args.out and args.check:
        sys.exit("--out et --check s'excluent")
    content_dir = Path(args.content_dir) if args.content_dir else fdir / "content"
    sources = sorted(content_dir.glob(f"{args.only or '*'}.json"))
    if not sources:
        print(f"{fdir}/content : aucun contenu")
        return 0
    lang_dir = Path(args.client) / "data" / "lang" / "swf"
    lang_m = client_monsters(lang_dir)
    lang_i = client_items(lang_dir)
    contents = [(src, json.loads(src.read_text(encoding="utf-8"))) for src in sources]
    all_items = {it["id"]: it for _, c in contents for it in c.get("items", [])}
    if args.only:  # noms des objets des autres îles (trophées) : les autres fichiers peuvent être en cours d'écriture
        for p in sorted(content_dir.glob("*.json")):
            try:
                for it in json.loads(p.read_text(encoding="utf-8")).get("items", []):
                    all_items.setdefault(it["id"], it)
            except (ValueError, KeyError):
                continue
        for _, c in contents:  # île pas encore écrite : nom provisoire (la génération complète exige le vrai objet)
            for q in c.get("quests", []):
                for iid, *_ in q["require"]:
                    all_items.setdefault(iid, {"id": iid, "name": f"objet {iid}"})
    for _, content in contents:
        expand_quests(content, all_items)
        mark_modifiable_range(content)
    contents.sort(key=lambda c: (c[1]["island"].get("order", 0), c[0].name))
    check_all(contents, args.source_db, bool(args.only))
    # Références entre îles et donjons (« @arrival:<île> », « @dungeon:<île> ») : résolues avant le SQL
    ctx: dict[str, dict[str, str]] = {"arrival": {}, "dungeon": {}}
    if args.only:
        ctx["only"] = {}
        ctx["only"]["1"] = "1"
    rooms_of: dict[str, list[dict]] = {}
    for _, content in contents:
        isl = content["island"]
        arr = arrival_of(isl)
        ctx["arrival"][isl["key"]] = f"{arr['map']},{arr['cell']}"
        if content.get("dungeon"):
            rooms = dungeon_rooms(content["dungeon"], args.source_db)
            rooms_of[isl["key"]] = rooms
            ctx["dungeon"][isl["key"]] = f"{rooms[0]['map']},{rooms[0]['cell']}"
            island_maps = set(isl["maps"])
            for r in rooms:
                if r["map"] in island_maps:
                    sys.exit(f"ÉCHEC : salle {r['map']} du donjon sur l'île même")
    outputs: dict[Path, str] = {}
    texts = []
    for src, content in contents:
        check(content)
        for m in content["monsters"]:
            for ref in (m["gfx_from"], m["race_from"]):
                if ref not in lang_m:
                    sys.exit(f"ÉCHEC : monstre {m['id']} emprunte le monstre {ref} inconnu du client")
        isl = content["island"]
        links, kept = island_links(isl["maps"], args.source_db, shifts_of(isl))
        print(f"{src.name} : {kept} liens d'origine entre cartes voisines, {len(links)} ajoutés")
        spots_npcs = list(content.get("npcs", []))
        if content.get("dungeon"):
            spots_npcs.append({"id": "sortie du donjon", **content["dungeon"]["exit"]})
        layout = island_layout(isl, args.source_db, links, spots_npcs)
        check_decor(isl, args.client)
        check_layout(isl, {**content, "npcs": spots_npcs}, layout[0], layout[1])
        check_npcs_visible(content, layout[0], args.client)
        rooms = rooms_of.get(isl["key"], [])
        outputs[fdir / "sql" / f"100-{src.stem}.sql"] = build_sql(src.stem, content, lang_m, links, layout, ctx, rooms)
        for it in content.get("items", []):
            if it["icon_from"] not in lang_i:
                sys.exit(f"ÉCHEC : objet {it['id']} emprunte l'icône de l'objet {it['icon_from']} inconnu du client")
            src_icon = Path(args.client) / "clips" / "items" / str(lang_i[it["icon_from"]]["t"]) / \
                f"{lang_i[it['icon_from']]['g']}.swf"
            if not src_icon.exists():
                sys.exit(f"ÉCHEC : objet {it['id']} : icône {src_icon} absente du client")
        texts.append((src.stem, build_as2(src.stem, content, lang_m, lang_i, layout[0], rooms)))
    outputs[fdir / "client" / "item-icons.txt"] = item_icons([c for _, c in contents], lang_i)
    as2_dir = fdir / "client" / "as2"
    outputs[as2_dir / "70-flavor-texts.as"] = as2_file()
    for stem, lines in texts:
        for name, text in as2_data_files(stem, lines).items():
            outputs[as2_dir / name] = text

    if args.out:
        for path, text in outputs.items():
            dst = Path(args.out) / path.name
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(text, encoding="utf-8")
        print(f"OK : {args.only or 'toutes les îles'} écrit dans {args.out}")
        return 0
    stale = []
    for path in sorted(as2_dir.glob("71-*.as")):
        if path not in outputs:
            print(f"{path.relative_to(ROOT)} : bloc en trop")
            stale.append(path)
            if not args.check:
                path.unlink()
    for path, text in outputs.items():
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current != text:
            stale.append(path)
            if not args.check:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
    for path in outputs:
        state = ("PÉRIMÉ" if args.check else "écrit") if path in stale else "à jour"
        print(f"{path.relative_to(ROOT)} : {state}")
    return 1 if args.check and stale else 0


if __name__ == "__main__":
    sys.exit(main())
