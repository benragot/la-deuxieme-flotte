#!/usr/bin/env python3
"""Convertisseur déterministe StarLoco-Game (Dofus 1.39.8) -> Araknemu (Dofus 1.29.1).

Entrées (lecture seule) :
  reference/starloco-game/game.sql              dump game StarLoco (à jour au 08/05/2023)
  reference/starloco-game/db-init/02-login.sql  noms des zones / sous-zones
  reference/starloco-game/src/.../Constant.java sorts de classe (départ + montée de niveau)
  server/src/main/java/.../data/constant/Effect.java     IDs d'effets supportés (items)
  server/src/main/java/.../game/fight/module/*.java      IDs d'effets gérés en combat (sorts)
  client/data/maps/*.swf (optionnel)                      date + mapData de référence du client 1.29.1
  data/map-keys-recovered.csv (optionnel)                 clés retrouvées par scripts/recover_map_keys.py
  server/src/test/java/.../game/GameDataSet.java         données 1.29 officielles d'Araknemu :
                                                         PLAYER_XP, ITEM_TYPE, base PLAYER_RACE
Sorties :
  build/seed-araknemu.sql          INSERTs des tables "monde" (jamais ACCOUNT / PLAYER*)
  build/conversion-report.md       rapport chiffré (aussi copié dans docs/conversion-report.md)

Le script est pur (aucun accès DB), idempotent et déterministe : même entrée -> même sortie octet
pour octet (tri systématique, aucun horodatage).
"""
from __future__ import annotations

import json
import re
import struct
import sys
import urllib.parse
import zlib
from collections import Counter, OrderedDict
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REF = ROOT / "reference" / "starloco-game"
SERVER = ROOT / "server"
GAME_SQL = REF / "game.sql"
LOGIN_SQL = REF / "db-init" / "02-login.sql"
CONSTANT_JAVA = REF / "src" / "org" / "starloco" / "locos" / "kernel" / "Constant.java"
EFFECT_JAVA = SERVER / "src/main/java/fr/quatrevieux/araknemu/data/constant/Effect.java"
FIGHT_MODULES = SERVER / "src/main/java/fr/quatrevieux/araknemu/game/fight/module"
DATASET_JAVA = SERVER / "src/test/java/fr/quatrevieux/araknemu/game/GameDataSet.java"
CLIENT_MAPS = ROOT / "client" / "data" / "maps"
CLIENT_LANG = ROOT / "client" / "data" / "lang" / "swf"
RECOVERED_KEYS = ROOT / "data" / "map-keys-recovered.csv"
LUA_KEYS = ROOT / "data" / "map-keys-starloco-lua.csv"  # clés de scripts/data/maps/*.lua (StarLoco), exactes, absentes de game.sql
OUT_DIR = ROOT / "build"
OUT_SQL = OUT_DIR / "seed-araknemu.sql"
OUT_REPORT = OUT_DIR / "conversion-report.md"
DOC_REPORT = ROOT / "docs" / "conversion-report.md"

# Positions de départ validées par Araknemu avec le client 1.29.1 (GameDataSet.pushRaces) :
# statue d'Incarnam et Astrub. Vérifiées ci-dessous contre les cartes converties.
START_MAP, START_CELL = 10300, 320
# Statues d'Astrub par classe (StarLoco scripts/data/Breed.lua, ASTRUB_STATUES) : (carte, cellule)
ASTRUB_STATUES = {1: (7398, 299), 2: (7545, 311), 3: (7442, 255), 4: (7392, 282), 5: (7332, 337), 6: (7446, 299),
                  7: (7361, 192), 8: (7427, 267), 9: (7378, 338), 10: (7395, 357), 11: (7336, 198), 12: (8035, 384)}
RACE_IDS = list(range(1, 13))
MAX_SPELL_LEARN_LEVEL = 100  # au-delà : sorts "Dopeul" (niveau 200) absents de 1.29

B64 = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_"
B64_INDEX = {c: i for i, c in enumerate(B64)}

# Types de StarLoco (fight/ia/type/IA1..3.java) : 1 = attaque au hasard, 2 = fonce sur l'ennemi, 3 = attaque, soigne puis
# recule ; les autres (boss, dopeuls) : AGGRESSIVE. 1 (Branche Invocatrice) : LUNATIC d'Araknemu n'invoque pas.
AI_BY_TYPE = {0: "FIXED", 1: "AGGRESSIVE", 2: "AGGRESSIVE", 3: "TACTICAL"}

# Effets nuisibles : un sort de monstre lancé sur soi (portée 0) avec une zone ne touche pas son lanceur si StarLoco
# n'a rempli aucune cible. Sans cela le Chêne Mou se poussait, se drainait et sautait son propre tour.
# 141 (tuer) exclu volontairement : l'IA lancerait sans risque des sorts qui tuent toute l'équipe (Mominotor).
SELF_HARM_EFFECTS = {5, 6, 77, 82, 84, *range(85, 90), *range(91, 102), 116, 127, 140, 145, *range(152, 158),
                     162, 163, 168, 169, 171, 186, *range(215, 220), *range(267, 272)}
NOT_SELF = 2  # SpellEffectTarget.NOT_SELF
# Cibles absentes de StarLoco, déduites des effets du client : la Malédiction du Mominotor (dégâts, tuer, puis apparence et
# -3 PM pendant 2 tours) ne tue que les invocations ; le glyphe du Kaskargo, posé sous ses pieds, l'épargne.
# Sorts de classe lancés sur soi (hors règle auto), d'après leur description dans le client : Dissolution vole la vie
# autour du Sacrieur, sans lui ; Maladresse de Masse et Fourvoiement ne visent que les ennemis ; Épée Divine épargne
# le lanceur et ne monte que ses dégâts à lui (1 = pas son équipe, 2 = pas lui, 32 = lui seul).
SPELL_TARGET_FIXES = {823: "2;8;0;2", 946: "2;2;2;2;2", 439: "2", 54: "1", 68: "1;1;1", 145: "2;32"}

# PA / PM ajoutés par StarLoco à des objets qui n'en donnent pas en Dofus Rétro (fiches solomonk.fr, 14/12 ; autres effets
# identiques) : {objet: effet retiré}, 6f = +PA, 80 = +PM. Exemplaires déjà possédés : scripts/migrate-db.sh (même liste).
FAKE_ITEM_EFFECTS = {6988: "6f", 8270: "6f", 8272: "80", 8277: "6f", 8280: "6f", 8283: "6f", 8284: "6f", 8366: "6f"}

# Salles du Chêne Mou : StarLoco y met les versions « Irascible » (991, 992), bouche-trous à 200 PV et sans stats.
# Vraies salles de Dofus Rétro (xixou.io/guides/donjons/donjon-du-chene-mou) : versions normales (253, 651).
DUNGEON_ROOMS = {
    8714: ["260,110,110"] + ["253,72,84"] * 4 + ["651,80,92"] * 3,
    9121: ["253,72,84"] * 2 + ["651,80,92"] * 6,
    9122: ["258,130,130"] + ["253,72,84"] * 4 + ["651,80,92"] * 3,
    9125: ["260,110,110"] + ["258,130,130"] * 2 + ["253,72,84"] * 3 + ["651,80,92"] * 2,
}


# --------------------------------------------------------------------------------------------
# Lecture du dump SQL (une instruction INSERT ... VALUES (...); par ligne, format Navicat)
# --------------------------------------------------------------------------------------------
_ESCAPES = {"0": "\0", "'": "'", '"': '"', "b": "\b", "n": "\n", "r": "\r", "t": "\t", "Z": "\x1a", "\\": "\\"}


def parse_values(s: str, pos: int) -> list[tuple]:
    """Parse '(v1, v2, ...), (...);' à partir de pos. Retourne une liste de tuples."""
    rows, n = [], len(s)
    while pos < n:
        while pos < n and s[pos] in " ,\t\r\n":
            pos += 1
        if pos >= n or s[pos] == ";":
            break
        if s[pos] != "(":
            raise ValueError(f"'(' attendu à {pos}: {s[pos:pos+40]!r}")
        pos += 1
        row = []
        while True:
            while s[pos] == " ":
                pos += 1
            c = s[pos]
            if c in "'\"":
                quote = c
                pos += 1
                buf = []
                while True:
                    ch = s[pos]
                    if ch == "\\":
                        buf.append(_ESCAPES.get(s[pos + 1], s[pos + 1]))
                        pos += 2
                    elif ch == quote:
                        if pos + 1 < n and s[pos + 1] == quote:
                            buf.append(quote)
                            pos += 2
                        else:
                            pos += 1
                            break
                    else:
                        buf.append(ch)
                        pos += 1
                row.append("".join(buf))
            else:
                m = re.compile(r"[^,)]*").match(s, pos)
                tok = m.group(0).strip()
                pos = m.end()
                if tok.upper() == "NULL":
                    row.append(None)
                elif re.fullmatch(r"-?\d+", tok):
                    row.append(int(tok))
                else:
                    row.append(tok)  # décimaux conservés en texte (déterminisme)
            while s[pos] == " ":
                pos += 1
            if s[pos] == ",":
                pos += 1
                continue
            if s[pos] == ")":
                pos += 1
                break
            raise ValueError(f"',' ou ')' attendu à {pos}: {s[pos:pos+40]!r}")
        rows.append(tuple(row))
    return rows


def load_dump(path: Path, tables: set[str]) -> dict[str, list[tuple]]:
    data: dict[str, list[tuple]] = {t: [] for t in tables}
    rx = re.compile(r"INSERT INTO `(\w+)` VALUES ")
    with path.open(encoding="utf-8", errors="strict") as fh:
        for line in fh:
            if not line.startswith("INSERT INTO"):
                continue
            m = rx.match(line)
            if m and m.group(1) in tables:
                data[m.group(1)].extend(parse_values(line, m.end()))
    return data


# --------------------------------------------------------------------------------------------
# Sources Araknemu
# --------------------------------------------------------------------------------------------
def araknemu_item_effect_ids() -> set[int]:
    txt = EFFECT_JAVA.read_text(encoding="utf-8")
    ids = {int(x) for x in re.findall(r"^\s+[A-Z][A-Z0-9_]*\((\d+)", txt, re.M)}
    if len(ids) < 100:
        raise SystemExit("Parsing Effect.java suspect")
    return ids


def araknemu_fight_effect_ids() -> set[int]:
    ids: set[int] = set()
    for f in sorted(FIGHT_MODULES.glob("*.java")):
        ids |= {int(x) for x in re.findall(r"\.register\((\d+)\s*,", f.read_text(encoding="utf-8"))}
    if len(ids) < 50:
        raise SystemExit("Parsing des handlers de combat suspect")
    return ids


def araknemu_invocation_effect_ids() -> set[str]:
    """Effets dont param1 = monstre et param2 = grade (MonsterService#load(min).get(max)) : 181, 185, 405."""
    txt = (FIGHT_MODULES / "MonsterInvocationModule.java").read_text(encoding="utf-8")
    ids = set(re.findall(r"\.register\((\d+)\s*,\s*new\s+(?:Monster|Static|KillAndReplaceBy)InvocationHandler\(", txt))
    if "181" not in ids:
        raise SystemExit("Parsing des handlers d'invocation suspect")
    return ids


INVOCATION_EFFECTS = araknemu_invocation_effect_ids()


def _dataset_method(name: str) -> str:
    txt = DATASET_JAVA.read_text(encoding="utf-8")
    start = txt.index(f"public GameDataSet {name}(")
    end = txt.index("\n    public ", start + 1)
    body = txt[start:end]
    # concatène les littéraux Java "..." + "..."
    parts = re.findall(r'"((?:[^"\\]|\\.)*)"', body)
    unescape = {"n": "\n", "t": "\t", "r": "\r"}
    return "".join(re.sub(r"\\(.)", lambda m: unescape.get(m.group(1), m.group(1)), p) for p in parts)


def araknemu_experience() -> list[tuple[int, int]]:
    sql = _dataset_method("pushExperience")
    rows = [(int(a), int(b)) for a, b in re.findall(r"\((\d+),\s*(\d+)\)", sql)]
    return rows


def araknemu_item_types() -> list[tuple]:
    sql = _dataset_method("pushItemTypes")
    sql = sql[sql.index("VALUES") + len("VALUES"):]
    return parse_values(sql, 0)


def araknemu_races() -> dict[int, tuple]:
    sql = _dataset_method("pushRaces")
    cols_txt = sql[sql.index("(") + 1: sql.index(")")]
    cols = [c.strip() for c in cols_txt.split(",")]
    rows = parse_values(sql, sql.index("VALUES") + len("VALUES"))
    return {r[0]: dict(zip(cols, r)) for r in rows}


# --------------------------------------------------------------------------------------------
# Sources StarLoco (Java)
# --------------------------------------------------------------------------------------------
def starloco_class_spells() -> dict[int, list[int]]:
    txt = CONSTANT_JAVA.read_text(encoding="latin-1")
    class_ids = {m.group(1): int(m.group(2)) for m in re.finditer(r"CLASS_(\w+)\s*=\s*(\d+)\s*;", txt)}

    def blocks(method: str) -> dict[int, str]:
        start = txt.index(method)
        end = txt.index("\n    }\n", start)
        body = txt[start:end]
        out = {}
        parts = re.split(r"case\s+(?:Constant\.)?CLASS_(\w+)\s*:", body)
        for name, block in zip(parts[1::2], parts[2::2]):
            out[class_ids[name]] = block
        return out

    start = blocks("public static HashMap<Integer, Integer> getStartSortsPlaces(")
    levelup = blocks("public static void onLevelUpSpells(")
    result = {}
    for cid in RACE_IDS:
        spells = [int(x) for x in re.findall(r"start\.put\((\d+),", start[cid])]
        lv = [(int(l), int(s)) for l, s in re.findall(r"lvl == (\d+)\)\s*perso\.learnSpell\((\d+)", levelup[cid])]
        spells += [s for l, s in sorted(lv) if l <= MAX_SPELL_LEARN_LEVEL]
        result[cid] = spells
    return result


# --------------------------------------------------------------------------------------------
# Cartes
# --------------------------------------------------------------------------------------------
def decrypt_map_data(data: str, key_hex: str) -> str:
    """Algorithme du client 1.29 (cf. ArakneUtils Key/XorCipher/Checksum)."""
    key = urllib.parse.unquote("".join(chr(int(key_hex[i:i + 2], 16)) for i in range(0, len(key_hex) - 1, 2)))
    checksum = sum(ord(c) % 16 for c in key) % 16
    offset = checksum * 2
    out = []
    for i in range(0, len(data) - 1, 2):
        out.append(chr(int(data[i:i + 2], 16) ^ ord(key[(i // 2 + offset) % len(key)])))
    return urllib.parse.unquote("".join(out))


def load_client_item_ids(candidates) -> set[int] | None:
    """IDs d'objets (parmi `candidates`) connus du client (`items_fr_*.swf`), ou None si le client est absent.

    Le client 1.29.1 coupe la connexion à l'entrée en jeu d'un personnage qui possède un objet dont il
    ignore le modèle. Dans le bytecode AS des fichiers de langue, un ID est poussé en entier
    (0x07 + int32 LE) ou en double (0x06 + float64 LE).
    """
    files = sorted(CLIENT_LANG.glob("items_fr_*.swf")) if CLIENT_LANG.is_dir() else []
    if not files:
        return None
    data = b"".join(zlib.decompress(raw[8:]) if raw[:3] == b"CWS" else raw
                    for raw in (f.read_bytes() for f in files))
    return {i for i in candidates
            if b"\x07" + struct.pack("<i", i) in data or b"\x06" + struct.pack("<d", float(i)) in data}


def swf_lang_globals(path: Path) -> dict:
    """Évalue les DoAction d'un fichier de langue 1.29 (`S = new Object(); S[165] = {n:…, l1:[…]}; …`).

    Les fichiers de langue ne contiennent que des littéraux : Push, InitArray, InitObject, Get/SetVariable,
    SetMember (+ `System.security.allowDomain(...)` ignoré). Renvoie les variables globales affectées.
    """
    raw = path.read_bytes()
    d = zlib.decompress(raw[8:]) if raw[:3] == b"CWS" else raw
    pos = (5 + 4 * (d[0] >> 3) + 7) // 8 + 4  # RECT + FrameRate + FrameCount (en-tête de 8 octets déjà retiré)
    env: dict = {}
    while pos < len(d):
        h, = struct.unpack("<H", d[pos:pos + 2]); pos += 2
        code, ln = h >> 6, h & 63
        if ln == 63:
            ln, = struct.unpack("<I", d[pos:pos + 4]); pos += 4
        if code == 12:  # DoAction
            pool, stack, i, end = [], [], pos, pos + ln
            while i < end and d[i]:
                op = d[i]
                a = b""
                if op >= 0x80:
                    n, = struct.unpack("<H", d[i + 1:i + 3]); a = d[i + 3:i + 3 + n]; i += 3 + n
                else:
                    i += 1
                if op == 0x88:  # ConstPool
                    pool = [s.decode("utf-8") for s in a[2:].split(b"\0")[:struct.unpack("<H", a[:2])[0]]]
                elif op == 0x96:  # Push
                    j = 0
                    while j < len(a):
                        t = a[j]; j += 1
                        if t == 0:
                            k = a.index(b"\0", j); stack.append(a[j:k].decode("utf-8")); j = k + 1
                        elif t == 1:
                            stack.append(struct.unpack("<f", a[j:j + 4])[0]); j += 4
                        elif t in (2, 3):
                            stack.append(None)
                        elif t == 4:
                            raise ValueError("registre inattendu dans un fichier de langue")
                        elif t == 5:
                            stack.append(bool(a[j])); j += 1
                        elif t == 6:
                            hi, lo = struct.unpack("<II", a[j:j + 8])
                            v = struct.unpack("<d", struct.pack("<II", lo, hi))[0]
                            stack.append(int(v) if v.is_integer() else v); j += 8
                        elif t == 7:
                            stack.append(struct.unpack("<i", a[j:j + 4])[0]); j += 4
                        elif t == 8:
                            stack.append(pool[a[j]]); j += 1
                        elif t == 9:
                            stack.append(pool[struct.unpack("<H", a[j:j + 2])[0]]); j += 2
                        else:
                            raise ValueError(f"type Push {t} inconnu")
                elif op == 0x42:  # InitArray : n puis n valeurs (la première dépilée = élément 0)
                    n = int(stack.pop()); stack.append([stack.pop() for _ in range(n)])
                elif op == 0x43:  # InitObject : n puis n couples (valeur, nom)
                    n = int(stack.pop()); o = {}
                    for _ in range(n):
                        v = stack.pop(); o[stack.pop()] = v
                    stack.append(dict(reversed(list(o.items()))))
                elif op == 0x1C:  # GetVariable
                    name = stack.pop(); stack.append(env.setdefault(name, {}) if name not in env else env[name])
                elif op == 0x1D:  # SetVariable
                    v = stack.pop(); env[stack.pop()] = v
                elif op == 0x4E:  # GetMember
                    k = stack.pop(); o = stack.pop(); stack.append(o.get(k) if isinstance(o, dict) else None)
                elif op == 0x4F:  # SetMember
                    v = stack.pop(); k = stack.pop(); o = stack.pop()
                    if isinstance(o, dict):
                        o[int(k) if isinstance(k, float) and k.is_integer() else k] = v
                elif op == 0x40:  # new Object()
                    stack.pop(); n = int(stack.pop()); [stack.pop() for _ in range(n)]; stack.append({})
                elif op == 0x52:  # CallMethod (allowDomain) : résultat ignoré
                    stack.pop(); stack.pop(); n = int(stack.pop()); [stack.pop() for _ in range(n)]
                    stack.append(None)
                elif op == 0x17:  # Pop
                    stack.pop()
                else:
                    raise ValueError(f"opcode AS2 {op:#x} inattendu dans {path.name}")
        pos += ln
    return env


def client_lang(kind: str, lang_dir: Path = CLIENT_LANG) -> dict | None:
    """Variables du fichier de langue `<kind>_fr_<version>.swf` le plus récent, ou None si le client est absent."""
    files = sorted(lang_dir.glob(f"{kind}_fr_*.swf"), key=lambda p: int(re.findall(r"\d+", p.stem)[-1]))
    return swf_lang_globals(files[-1]) if files else None


def load_client_spells() -> dict[int, dict] | None:
    """Sorts du client 1.29.1 (`spells_fr_*.swf`, version la plus récente), ou None si le client est absent.

    `S[id] = {n: nom, l1..l6: [effets, effets critiques, PA, PO min, PO max, taux CC, taux EC, ligne de vue,
    case libre, en ligne, PO modifiable, lancers/tour, lancers/cible, relance, ?, zones, états requis,
    états interdits, niveau requis, EC = fin de tour]}` : les mêmes 20 champs que les niveaux Araknemu.
    """
    lang = client_lang("spells")
    return None if lang is None else lang.get("S", {})


def load_client_class_spells() -> dict[int, list[int]] | None:
    """Sorts de classe du client (`classes_fr_*.swf`, `G[classe].s`, ordre d'apprentissage), Dopeul (19xx) exclu."""
    lang = client_lang("classes")
    if lang is None:
        return None
    g = lang.get("G", {})
    return {cid: [int(x) for x in g[cid]["s"] if int(x) < 1900] for cid in RACE_IDS if cid in g}


def client_spell_level(lvl: list | None) -> str | None:
    """Niveau de sort du client (liste de 20 champs) -> format Araknemu (20 champs `|`, effets `;`, params `,`).

    Effet client `[id, min, max, spécial, durée, probabilité, dés]` = effet Araknemu `id,min,max,spécial,durée,
    probabilité,dés` (null -> vide ; une durée -1 = infinie est gardée telle quelle).
    """
    if not isinstance(lvl, list) or len(lvl) != 20:
        return None

    def effects(lst) -> str:
        out = []
        for e in lst or []:
            p = (list(e) + [None] * 7)[:7]
            out.append(",".join("" if v is None else str(v) for v in p))
        return ";".join(out)

    def num(v) -> str:
        return str(int(v)) if isinstance(v, (int, float)) and not isinstance(v, bool) else "0"

    def boolean(v) -> str:
        return "true" if v is True else "false"

    def states(v) -> str:
        return ";".join(str(int(x)) for x in v) if isinstance(v, list) else ""

    return "|".join([
        effects(lvl[0]), effects(lvl[1]), num(lvl[2]), num(lvl[3]), num(lvl[4]), num(lvl[5]), num(lvl[6]),
        boolean(lvl[7]), boolean(lvl[8]), boolean(lvl[9]), boolean(lvl[10]),
        num(lvl[11]), num(lvl[12]), num(lvl[13]), num(lvl[14]),
        lvl[15] if isinstance(lvl[15], str) else "", states(lvl[16]), states(lvl[17]), num(lvl[18]),
        boolean(lvl[19]),
    ])


def site_level_fields(lv: dict) -> list:
    """Niveau « brut » du site -> 20 champs au format du client 1.29.1 (effet = `[id, min, max, spécial, durée,
    proba, dés]` : sur le site les dés sont en 9e position, après `""` et un booléen)."""
    def eff(lst):
        res = []
        for e in lst or []:
            dice = e[8] if len(e) > 8 and isinstance(e[8], str) else (e[6] if len(e) > 6 and isinstance(e[6], str) else "")
            res.append(list(e[:6]) + [dice])
        return res
    brut = list(lv["brut"][:20])
    brut[0], brut[1] = eff(brut[0]), eff(brut[1])
    return brut


def load_site_spells_raw() -> dict[int, dict]:
    """{sort: {"name": nom, "levels": [20 champs client, …]}} depuis `data/solomonk/*-spells.json`."""
    out: dict[int, dict] = {}
    for path in sorted((ROOT / "data" / "solomonk").glob("*-spells.json")):
        for sp in json.loads(path.read_text(encoding="utf-8"))["sorts"]:
            out[int(sp["id"])] = {"name": sp["nom"], "description": sp.get("description") or "",
                                  "levels": [site_level_fields(lv) for lv in sp["niveaux"]]}
    return out


def load_site_spells() -> dict[int, dict]:
    """Sorts de `data/solomonk/*-spells.json` (produits par `scripts/solomonk_spells.py`), prioritaires sur le client.

    Le site (Dofus Rétro, solomonk.fr) est la référence voulue pour les sorts qu'il couvre (aujourd'hui : Crâ).
    Chaque niveau a les 20 champs Araknemu (le 21e du site, id interne, est ignoré).
    Retourne {sort: {"name": nom, "levels": [niveau Araknemu (20 champs `|`), …]}}.
    """
    out: dict[int, dict] = {}
    for sid, sp in load_site_spells_raw().items():
        levels = [client_spell_level(f) for f in sp["levels"]]
        if levels and all(levels):
            out[sid] = {"name": sp["name"], "levels": levels}
    return out


def load_client_maps() -> dict[int, tuple[str, Path]] | None:
    """Index {map_id: (date, fichier swf)} de client/data/maps, ou None si le client est absent."""
    if not CLIENT_MAPS.is_dir():
        return None
    index: dict[int, tuple[str, Path]] = {}
    for f in sorted(CLIENT_MAPS.iterdir()):
        m = re.fullmatch(r"(\d+)_(\d+)(X?)\.swf", f.name)
        if m:
            index[int(m.group(1))] = (m.group(2), f)
    return index


def is_hex(value: str) -> bool:
    return bool(re.fullmatch(r"[0-9a-fA-F]+", value))


def try_decrypt(data: str, key: str) -> str | None:
    """Déchiffre une mapData ; None si la clé ne produit pas des cellules valides (base64, multiple de 10)."""
    try:
        plain = decrypt_map_data(data, key)
    except (ValueError, IndexError, ZeroDivisionError, UnicodeDecodeError):
        return None
    if not plain or len(plain) % 10 or any(c not in B64_INDEX for c in plain):
        return None
    return plain


def load_recovered_keys() -> dict[int, tuple[str, str]]:
    """{map_id: (date client, clé)} : clés retrouvées par cryptanalyse, puis clés exactes des scripts Lua de StarLoco."""
    out = {}
    for path in (RECOVERED_KEYS, LUA_KEYS):
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines()[1:]:
            if line.strip():
                mid, date, key = line.split(",")[:3]
                out[int(mid)] = (date, key)
    return out


def swf_raw(path: Path) -> bytes:
    raw = path.read_bytes()
    return raw[:8] + zlib.decompress(raw[8:]) if raw[:3] == b"CWS" else raw


def swf_indoor(path: Path) -> int:
    """1 = maison ou souterrain : « bOutdoor = false » dans la carte swf du client (même bytecode dans les 9209 cartes)."""
    m = re.search(rb"bOutdoor\x00.*?\x96\x04\x00\x08\x0b\x05([\x00\x01])\x1d", swf_raw(path), re.S)
    return int(m is not None and m.group(1) == b"\x00")


def swf_map_data(path: Path) -> str | None:
    """Extrait la chaîne mapData du pool de constantes d'une carte swf 1.29 (CWS/FWS)."""
    raw = swf_raw(path)
    k = raw.find(b"mapData\x00")
    if k < 0:
        return None
    k += len(b"mapData\x00")
    end = raw.find(b"\x00", k)
    try:
        return raw[k:end].decode("ascii")
    except UnicodeDecodeError:
        return None


def cell_count(width: int, height: int) -> int:
    return width * height + (width - 1) * (height - 1)


@dataclass
class MapInfo:
    id: int
    cells: int
    walkable: set[int]
    fightable: bool = False  # chaque équipe a au moins une case de placement praticable
    width: int = 15

    def coords(self, cell: int) -> tuple[int, int]:
        """Coordonnées isométriques d'une cellule (cf. ArakneUtils CellCoordinate)."""
        w = self.width
        line = cell // (w * 2 - 1)
        column = cell - line * (w * 2 - 1)
        y = line - column % w
        x = (cell - (w - 1) * y) // w
        return x, y

    def nearest_walkable(self, cell: int) -> int:
        cx, cy = self.coords(cell)
        return min(sorted(self.walkable), key=lambda c: abs(self.coords(c)[0] - cx) + abs(self.coords(c)[1] - cy))


def decode_cells(map_data: str) -> tuple[int, set[int]]:
    walkable = set()
    for idx in range(len(map_data) // 10):
        cell = map_data[idx * 10: idx * 10 + 10]
        d = [B64_INDEX[c] for c in cell]
        active = (d[0] & 32) >> 5
        movement = (d[2] & 56) >> 3
        if active and movement > 0:
            walkable.add(idx)
    return len(map_data) // 10, walkable


# --------------------------------------------------------------------------------------------
# Rapport
# --------------------------------------------------------------------------------------------
@dataclass
class Stats:
    source: int = 0
    kept: int = 0
    reasons: Counter = field(default_factory=Counter)
    fixes: Counter = field(default_factory=Counter)

    def drop(self, reason: str):
        self.reasons[reason] += 1

    def fix(self, what: str, n: int = 1):
        self.fixes[what] += n


class Report:
    def __init__(self):
        self.tables: "OrderedDict[str, Stats]" = OrderedDict()
        self.notes: list[str] = []
        self.checks: list[tuple[str, bool, str]] = []

    def t(self, name: str) -> Stats:
        return self.tables.setdefault(name, Stats())

    def check(self, label: str, ok: bool, detail: str = ""):
        self.checks.append((label, ok, detail))

    def markdown(self) -> str:
        lines = ["# Rapport de conversion StarLoco -> Araknemu", "",
                 "Généré par `scripts/convert_starloco.py` (déterministe).", "",
                 "| Table Araknemu | Source | Insérées | Filtrées | Corrections |", "|---|---:|---:|---:|---|"]
        for name, s in self.tables.items():
            fixes = ", ".join(f"{k}: {v}" for k, v in sorted(s.fixes.items())) or "-"
            lines.append(f"| `{name}` | {s.source} | {s.kept} | {sum(s.reasons.values())} | {fixes} |")
        lines += ["", "## Motifs de filtrage", ""]
        for name, s in self.tables.items():
            for reason, n in sorted(s.reasons.items(), key=lambda x: (-x[1], x[0])):
                lines.append(f"- `{name}` — {reason} : {n}")
        lines += ["", "## Assertions d'intégrité", ""]
        for label, ok, detail in self.checks:
            lines.append(f"- [{'x' if ok else ' '}] {label}" + (f" — {detail}" if detail else ""))
        lines += ["", "## Notes / écarts connus", ""] + [f"- {n}" for n in self.notes]
        return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------------------------
# Écriture SQL
# --------------------------------------------------------------------------------------------
def sql_value(v) -> str:
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, int):
        return str(v)
    s = str(v).replace("\\", "\\\\").replace("'", "\\'").replace("\n", "\\n").replace("\r", "\\r").replace("\0", "\\0")
    return f"'{s}'"


def b32(n: int) -> str:
    """Entier en base 32 (PLAYER_STATS, MONSTER_TEMPLATE.CHARACTERISTICS)."""
    digits = "0123456789abcdefghijklmnopqrstuv"
    neg, n, out = n < 0, abs(n), ""
    while n:
        out = digits[n % 32] + out
        n //= 32
    return ("-" if neg else "") + (out or "0")


class SqlWriter:
    def __init__(self):
        self.parts: list[str] = [
            "-- Généré par scripts/convert_starloco.py — NE PAS ÉDITER À LA MAIN",
            "SET NAMES utf8mb4;",
            "SET FOREIGN_KEY_CHECKS = 0;",
            "SET autocommit = 0;",
        ]

    def table(self, name: str, cols: list[str], rows: list[tuple], batch: int = 200):
        self.parts.append(f"\n-- {name}: {len(rows)} lignes")
        self.parts.append(f"DELETE FROM `{name}`;")
        col_sql = ", ".join(f"`{c}`" for c in cols)
        for i in range(0, len(rows), batch):
            chunk = rows[i:i + batch]
            vals = ",\n".join("(" + ", ".join(sql_value(v) for v in r) + ")" for r in chunk)
            self.parts.append(f"INSERT INTO `{name}` ({col_sql}) VALUES\n{vals};")

    def text(self) -> str:
        return "\n".join(self.parts + ["COMMIT;", "SET FOREIGN_KEY_CHECKS = 1;", ""])


# --------------------------------------------------------------------------------------------
# Conversion
# --------------------------------------------------------------------------------------------
def convert_item_effects(raw: str, valid: set[int], stats: Stats) -> str:
    out = []
    for eff in [e for e in (raw or "").split(",") if e.strip()]:
        parts = eff.split("#")
        try:
            eid = int(parts[0], 16)
            nums = [int(p, 16) if p else 0 for p in (parts[1:4] + ["0", "0", "0"])[:3]]
        except ValueError:
            stats.fix("effet illisible retiré")
            continue
        if eid not in valid:
            stats.fix(f"effet non supporté retiré")
            continue
        if any(n < 0 for n in nums):
            stats.fix("effet à paramètre négatif retiré")
            continue
        text = "#".join(parts[4:]) if len(parts) > 4 else ""
        out.append("#".join([format(eid, "x")] + [format(n, "x") for n in nums] + [text]))
    return ",".join(out)


def convert_spell_level(raw: str, fight_ids: set[int], stats: Stats) -> str | None:
    """Format StarLoco 'eff|eff,crit|crit, ap, ...' -> Araknemu 'eff;eff|crit;crit|ap|...' (20 champs)."""
    if raw is None or raw.strip() in ("", "-1"):
        return None
    fields = [f.strip() for f in raw.split(",")]
    if len(fields) < 20:
        stats.fix("niveau de sort illisible ignoré")
        return None
    if len(fields) > 20:
        # Variante StarLoco : liste d'états séparée par ',' (parfois entre crochets, parfois dupliquée).
        # Champs fixes 0..15, 16 = états requis, 17..-3 = états interdits, -2 = niveau min, -1 = fin de tour.
        forbidden = []
        for tok in re.findall(r"-?\d+", " ".join(fields[17:-2])):
            if tok not in forbidden:
                forbidden.append(tok)
        fields = fields[:17] + [";".join(forbidden)] + fields[-2:]
        stats.fix("liste d'états multi-champs normalisée")
    fields[16] = ";".join(re.findall(r"-?\d+", fields[16])) if fields[16] not in ("", "-1") else ""
    fields[17] = ";".join(dict.fromkeys(re.findall(r"-?\d+", fields[17]))) if fields[17] not in ("", "-1") else ""
    areas_raw = fields[15]
    areas = [areas_raw[i:i + 2] for i in range(0, len(areas_raw) - 1, 2)]

    def effects(s: str) -> list[str]:
        if s in ("", "-1"):
            return []
        res = []
        for e in s.split("|"):
            p = [x.strip() for x in e.split(";")]
            p = ["" if x == "-1" else x for x in p]
            res.append(p)
        return res

    normal, crit = effects(fields[0]), effects(fields[1])
    if len(normal) + len(crit) != len(areas):
        # zones manquantes/en trop : on complète avec 'Pa' (case unique) ou on tronque
        stats.fix("zones d'effet réalignées")
        areas = (areas + ["Pa"] * (len(normal) + len(crit)))[:len(normal) + len(crit)]

    kept_normal, kept_crit, kept_areas = [], [], []
    for idx, e in enumerate(normal + crit):
        try:
            eid = int(e[0])
        except (ValueError, IndexError):
            eid = -1
        if eid < 0:
            stats.fix("effet de sort à id invalide retiré")
            continue
        if eid not in fight_ids:
            # conservé : Araknemu l'ignore au cast (log "No handler found"), et le retirer décalerait
            # l'index des cibles SPELL_TARGET (indexées par position d'effet)
            stats.fix("effet de sort sans handler Araknemu (conservé)")
        # params numériques non négatifs (sauf param 4 = durée, -1 autorisé)
        clean = list(e) + [""] * (7 - len(e))
        ok = True
        for pi in (1, 2, 5):
            if clean[pi] and (not re.fullmatch(r"\d+", clean[pi])):
                ok = False
        if clean[3] and not re.fullmatch(r"-?\d+", clean[3]):
            ok = False
        if clean[4] and not re.fullmatch(r"-1|\d+", clean[4]):
            ok = False
        if not ok:
            stats.fix("effet de sort à paramètres invalides retiré")
            continue
        (kept_normal if idx < len(normal) else kept_crit).append(",".join(clean[:7]))
        kept_areas.append(areas[idx])

    def nn(x: str) -> str:
        return x if re.fullmatch(r"\d+", x) else "0"

    ap, rmin, rmax = nn(fields[2]), nn(fields[3]), nn(fields[4])
    if int(rmax) < int(rmin):
        stats.fix("portée max < min corrigée")
        rmin, rmax = rmax, rmin
    states_req = "" if fields[16] in ("", "-1") else fields[16].replace(" ", "")
    states_forb = "" if fields[17] in ("", "-1") else fields[17].replace(" ", "")
    for st in (states_req, states_forb):
        if st and not re.fullmatch(r"-?\d+(;-?\d+)*", st):
            stats.fix("états illisibles vidés")
    states_req = states_req if re.fullmatch(r"(-?\d+(;-?\d+)*)?", states_req) else ""
    states_forb = states_forb if re.fullmatch(r"(-?\d+(;-?\d+)*)?", states_forb) else ""

    def integer(x: str) -> str:
        return x if re.fullmatch(r"-?\d+", x) else "0"

    def boolean(x: str) -> str:
        return "true" if x == "true" else "false"

    out = [
        ";".join(kept_normal), ";".join(kept_crit), ap, rmin, rmax, nn(fields[5]), nn(fields[6]),
        boolean(fields[7]), boolean(fields[8]), boolean(fields[9]), boolean(fields[10]),
        integer(fields[11]), integer(fields[12]), integer(fields[13]), integer(fields[14]),
        "".join(kept_areas), states_req, states_forb, integer(fields[18]), boolean(fields[19]),
    ]
    for a in kept_areas:
        if len(a) != 2 or a[0] not in "PCDLXTO" or a[1] not in B64_INDEX:
            raise ValueError(f"zone d'effet invalide {a!r}")
    return "|".join(out)


def main() -> int:
    for p in (GAME_SQL, LOGIN_SQL, CONSTANT_JAVA, EFFECT_JAVA, DATASET_JAVA):
        if not p.exists():
            print(f"ERREUR: fichier source introuvable : {p}", file=sys.stderr)
            return 1

    rep = Report()
    item_effects = araknemu_item_effect_ids()
    fight_effects = araknemu_fight_effect_ids() | item_effects
    game = load_dump(GAME_SQL, {"maps", "scripted_cells", "monsters", "mobgroups_fix", "drops", "item_template",
                                "itemsets", "npc_template", "npcs", "npc_questions", "npc_reponses_actions",
                                "sorts", "subarea_data", "objectsactions"})
    login = load_dump(LOGIN_SQL, {"world_base_areas", "world_base_sub_areas"})
    w = SqlWriter()

    # ---------------- PLAYER_XP / ITEM_TYPE (données 1.29 officielles embarquées par Araknemu)
    xp = araknemu_experience()
    s = rep.t("PLAYER_XP"); s.source = s.kept = len(xp)
    w.table("PLAYER_XP", ["PLAYER_LEVEL", "EXPERIENCE"], xp)

    item_types = sorted(araknemu_item_types())
    s = rep.t("ITEM_TYPE"); s.source = s.kept = len(item_types)
    w.table("ITEM_TYPE", ["TYPE_ID", "TYPE_NAME", "SUPER_TYPE", "EFFECT_AREA"], item_types)
    item_type_ids = {r[0] for r in item_types}

    # ---------------- AREA / SUBAREA
    areas = sorted((r[0], r[2], r[1]) for r in login["world_base_areas"])
    s = rep.t("AREA"); s.source = s.kept = len(areas)
    w.table("AREA", ["AREA_ID", "AREA_NAME", "SUPERAREA_ID"], areas)
    sub_meta = {r[0]: r for r in game["subarea_data"]}
    subareas = []
    for r in sorted(login["world_base_sub_areas"]):
        sid, aid, name = r[0], r[1], r[2]
        meta = sub_meta.get(sid)
        align = meta[1] if meta else 0
        if align not in (-1, 0, 1, 2, 3):
            align = 0
        subareas.append((sid, aid, name, int(bool(meta and meta[2])), align))
    s = rep.t("SUBAREA"); s.source = s.kept = len(subareas)
    w.table("SUBAREA", ["SUBAREA_ID", "AREA_ID", "SUBAREA_NAME", "CONQUESTABLE", "ALIGNMENT"], subareas)
    subarea_ids = {r[0] for r in subareas}

    # ---------------- SPELL
    s = rep.t("SPELL")
    spells = []
    spell_levels: dict[int, int] = {}
    # Le client 1.29.1 fait foi pour les sorts (StarLoco a les valeurs 1.39 : Flèche Enflammée 4 PA portée 1-3
    # au lieu de 6 PA 1-5, niveaux d'apprentissage, effets…) : tout sort connu du client prend ses niveaux et son
    # nom ; StarLoco ne fournit plus que le sprite d'animation et les cibles d'effets (SPELL_TARGET).
    client_spells = load_client_spells()
    class_spells = {x for spells_ in (load_client_class_spells() or {}).values() for x in spells_}
    from_client: set[int] = set()
    site_spells = load_site_spells()
    from_site: set[int] = set()
    if client_spells is None:
        rep.notes.append("Client absent (`client/data/lang/swf`) : sorts StarLoco 1.39 NON remplacés par ceux du "
                         "client 1.29.1 (portées, PA et effets faux).")

    def keep_target(r: tuple, levels: list, source: str) -> tuple:
        """Cibles StarLoco (SPELL_TARGET) indexées par position d'effet : gardées si la suite d'effets est la même."""
        def ids(lvl_: str) -> list[str]:
            return [e.split(",")[0] for k in (0, 1) for e in lvl_.split("|")[k].split(";") if e]
        try:
            sl_lvl = convert_spell_level(r[4], fight_effects, Stats())
        except ValueError:
            sl_lvl = None
        if str(r[10] or "").strip() not in ("", "0") and (sl_lvl is None or ids(sl_lvl) != ids(levels[0])):
            s.fix(f"sort du {source} : SPELL_TARGET StarLoco retiré (effets différents)")
            return (*r[:10], "")
        return r

    for r in sorted(game["sorts"], key=lambda x: x[0]):
        s.source += 1
        sid, name, sprite, sprite_info = r[0], r[1], r[2], r[3]
        if sid <= 0:
            s.drop("id <= 0 (coup de poing interne StarLoco)")
            continue
        cs = client_spells.get(sid) if client_spells is not None else None
        if cs is not None and client_spell_level(cs.get("l1")) is not None:
            levels = [client_spell_level(cs.get(f"l{i + 1}")) for i in range(6)]
            for li, lvl in enumerate(levels):
                if lvl is None:
                    continue
                f = lvl.split("|")
                if int(f[4]) < int(f[3]):  # 3 sorts de monstres du client (294, 592, 661)
                    f[3], f[4] = f[4], f[3]
                    levels[li] = "|".join(f)
                    s.fix("sort du client : portée max < min corrigée")
                n_eff = sum(1 for k in (0, 1) for e in f[k].split(";") if e)
                if len(f[15]) != 2 * n_eff or any(f[15][i] not in "PCDLXTO" or f[15][i + 1] not in B64_INDEX
                                                   for i in range(0, len(f[15]), 2)):
                    raise ValueError(f"sort client {sid} : zones {f[15]!r} pour {n_eff} effets")
            r = keep_target(r, levels, "client")
            name = cs.get("n") or name
            from_client.add(sid)
            s.fix("sort remplacé par les données du client 1.29.1")
        else:
            try:
                levels = [convert_spell_level(r[4 + i], fight_effects, s) for i in range(6)]
            except ValueError as e:
                s.drop(f"niveau invalide ({e})")
                continue
            if client_spells is not None:
                s.fix("sort inconnu du client 1.29.1 (données StarLoco gardées)")
        site = site_spells.get(sid)
        if site is not None:
            # solomonk.fr fait foi : niveaux et nom remplacés ; cibles StarLoco gardées seulement si mêmes effets
            levels = list(site["levels"])
            r = keep_target(r, levels, "site")
            name = site["name"]
            from_site.add(sid)
            s.fix("sort remplacé par les données de solomonk.fr")
        # Araknemu exige des niveaux contigus à partir du niveau 1
        while levels and levels[-1] is None:
            levels.pop()
        if not levels or any(l is None for l in levels):
            s.drop("aucun niveau exploitable / niveaux non contigus")
            continue
        spell_levels[sid] = len(levels)
        target = re.sub(r"\s", "", str(r[10] or ""))
        target = target if re.fullmatch(r"(\d+(;\d+)*)?", target) else ""
        if target in ("", "0") and sid not in class_spells:
            f = levels[0].split("|")
            effects_ = [int(e.split(",")[0]) for e in f[0].split(";") if e]
            if f[4] == "0":
                masks = [NOT_SELF if e in SELF_HARM_EFFECTS and f[15][2 * i] != "P" else 0 for i, e in enumerate(effects_)]
                if any(masks):
                    target = ";".join(map(str, masks))
                    s.fix("sort de zone lancé sur soi : le lanceur n'est plus touché")
        target = SPELL_TARGET_FIXES.get(sid, target)
        if len(target) > 32:  # SPELL_TARGET VARCHAR(32) ; les effets au-delà prennent la cible par défaut (0)
            parts_t = target.split(";")
            while len(";".join(parts_t)) > 32:
                parts_t.pop()
            target = ";".join(parts_t)
            s.fix("SPELL_TARGET tronqué à 32 caractères")
        sprite_info = sprite_info if re.fullmatch(r"-?\d+,-?\d+,-?\d+", str(sprite_info)) else "0,0,0"
        spells.append((sid, name, max(sprite, 0) if isinstance(sprite, int) else 0, sprite_info,
                       *(levels + [None] * (6 - len(levels))), target))
        s.kept += 1
    # SPELL est écrit après MONSTER_TEMPLATE : les effets d'invocation ont besoin des grades des monstres.

    # ---------------- ITEM_SET / ITEM_TEMPLATE
    s = rep.t("ITEM_SET")
    item_sets = []
    for r in sorted(game["itemsets"], key=lambda x: x[0]):
        s.source += 1
        groups = []
        for grp in (r[3] or "").split(";"):
            kept = []
            for e in [x for x in grp.split(",") if x.strip()]:
                try:
                    eid, val = (int(v) for v in e.split(":")[:2])
                except ValueError:
                    s.fix("bonus illisible retiré"); continue
                if eid not in item_effects or val < 0:
                    s.fix("bonus non supporté retiré"); continue
                kept.append(f"{eid}:{val}")
            groups.append(",".join(kept))
        while groups and groups[-1] == "":
            groups.pop()
        item_sets.append((r[0], r[1][:50], ";".join(groups)))
        s.kept += 1
    w.table("ITEM_SET", ["ITEM_SET_ID", "ITEM_SET_NAME", "ITEM_SET_BONUS"], item_sets)
    item_set_ids = {r[0] for r in item_sets}

    s = rep.t("ITEM_TEMPLATE")
    items = []
    client_items = load_client_item_ids(r[0] for r in game["item_template"])
    if client_items is None:
        rep.notes.append("Client absent (`client/data/lang/swf`) : objets NON recoupés avec le client 1.29.1.")
    else:
        rep.notes.append("Objets recoupés avec le client 1.29.1 (`items_fr_*.swf`) : un modèle inconnu du client "
                         "le déconnecte à l'entrée en jeu d'un personnage qui le possède ; ces modèles sont écartés, "
                         "ainsi que leurs drops et ventes PNJ.")
    # Parchemins de sort : StarLoco apprend le sort par `objectsactions` (type 6, args = sort) et laisse l'effet
    # 604 (0x25c) sans sort, voire aucun effet ; Araknemu (LearnSpellEffect) lit le sort dans le 3e paramètre.
    learn_spell = {int(a[0]): int(a[2]) for a in game["objectsactions"] if str(a[1]) == "6" and str(a[2]).isdigit()}
    for r in sorted(game["item_template"], key=lambda x: x[0]):
        s.source += 1
        iid, itype, name, level, effects, pods, pano, price, cond, weapon = r[:10]
        if iid in learn_spell:
            effects = f"25c#0#0#{learn_spell[iid]:x}#0d0+0"
            s.fix("parchemin de sort : sort appris (objectsactions type 6) dans l'effet 604")
        if iid in FAKE_ITEM_EFFECTS:
            effects = ",".join(e for e in effects.split(",") if not e.startswith(FAKE_ITEM_EFFECTS[iid] + "#"))
            s.fix("PA ou PM absent de Dofus Rétro retiré")
        if iid <= 0:
            s.drop("id <= 0"); continue
        if client_items is not None and iid not in client_items:
            s.drop("absent du client 1.29.1"); continue
        if itype not in item_type_ids:
            s.drop("type d'objet inconnu en 1.29"); continue
        if pano not in item_set_ids:
            pano = 0
        weapon = weapon if weapon and re.fullmatch(r"\d+(;\d+){6}", weapon) else ""
        items.append((iid, itype, name[:50], max(level, 1), convert_item_effects(effects, item_effects, s),
                      max(pods, 0), pano, max(price, 0), (cond or "")[:100], weapon))
        s.kept += 1
    w.table("ITEM_TEMPLATE", ["ITEM_TEMPLATE_ID", "ITEM_TYPE", "ITEM_NAME", "ITEM_LEVEL", "ITEM_EFFECTS", "WEIGHT",
                              "ITEM_SET_ID", "PRICE", "CONDITIONS", "WEAPON_INFO"], items)
    item_ids = {r[0] for r in items}

    # ---------------- maps
    client_maps = load_client_maps()
    recovered_keys = load_recovered_keys()
    if client_maps is None:
        rep.notes.append("Client absent (`client/data/maps`) : cartes NON recoupées avec le client 1.29.1.")
    else:
        rep.notes.append(f"Cartes recoupées avec le client 1.29.1 (`client/data/maps`, {len(client_maps)} cartes) : "
                         "seules les cartes présentes dans le client et déchiffrables (clé StarLoco, sinon clé "
                         f"retrouvée par cryptanalyse dans `data/map-keys-recovered.csv`, {len(recovered_keys)} clés) "
                         "sont gardées, avec la date et la mapData du client.")
    s = rep.t("maps")
    maps_rows, map_infos, map_monsters = [], {}, {}
    for r in sorted(game["maps"], key=lambda x: x[0]):
        s.source += 1
        (mid, date, width, height, places, key, data, monsters, _caps, mappos, numgroup, _minsize, _fix, maxsize,
         *_rest) = r
        if not data:
            s.drop("mapData vide"); continue
        if width <= 0 or height <= 0:
            s.drop("dimensions invalides"); continue
        plain = data
        if client_maps is not None:
            # Le client 1.29.1 fait foi : il charge data/maps/{id}_{date}[X].swf et déchiffre sa mapData avec
            # la clé envoyée par le serveur. On reprend donc date + mapData du client, déchiffrées avec la clé StarLoco.
            if mid not in client_maps:
                s.drop("carte absente du client 1.29.1"); continue
            client_date, client_file = client_maps[mid]
            client_data = swf_map_data(client_file)
            if client_data is None:
                s.drop("swf client illisible"); continue
            if is_hex(client_data):
                # Les clés de data/ passent d'abord : celles du dump peuvent être abîmées (1789 : carte brouillée).
                rec = recovered_keys.get(mid)
                if rec and rec[0] == client_date and try_decrypt(client_data, rec[1]) is not None:
                    key = rec[1]
                    s.fix("clé retrouvée (cryptanalyse ou scripts Lua StarLoco)")
                decrypted = try_decrypt(client_data, key) if key else None
                if decrypted is None:
                    s.drop("carte chiffrée côté client, aucune clé valide" if not key
                           else "clé StarLoco incompatible avec la version client, clé non retrouvée"); continue
                client_data = decrypted
            if str(date) != client_date:
                s.fix("date et mapData alignées sur la version client")
            date, data, plain = client_date, client_data, client_data
        # mapData chiffrée = hexadécimal pur (les données en clair utilisent l'alphabet base64 complet)
        if key and re.fullmatch(r"[0-9a-fA-F]+", data):
            try:
                plain = decrypt_map_data(data, key)
                s.fix("mapData déchiffrée")
            except (ValueError, IndexError, ZeroDivisionError):
                s.drop("mapData chiffrée indéchiffrable"); continue
        expected = cell_count(width, height)
        if len(plain) != expected * 10 or any(c not in B64_INDEX for c in plain):
            s.drop("mapData corrompue (taille/charset)"); continue
        try:
            x, y, sub = (int(v) for v in str(mappos).split(",")[:3])
        except ValueError:
            s.drop("mappos illisible"); continue
        if sub == 537 and 537 not in subarea_ids:  # donjon des Forgerons : sous-zone absente du dump -> celle de son entrée (1130)
            sub = 103
            s.fix("sous-zone du donjon des Forgerons rétablie")
        if sub not in subarea_ids:
            s.drop("sous-zone inconnue"); continue
        cells, walkable = decode_cells(plain)
        if not walkable:
            s.drop("aucune cellule praticable"); continue
        # places : 2 équipes, cellules < nb cellules
        places = (places or "").strip()  # 10149 (boss des Rats du Château) commence par une tabulation
        teams = places.split("|")
        good = len(teams) == 2 and all(len(t) % 2 == 0 and all(c in B64_INDEX for c in t) for t in teams)
        if good:
            for t in teams:
                for i in range(0, len(t), 2):
                    if B64_INDEX[t[i]] * 64 + B64_INDEX[t[i + 1]] >= cells:
                        good = False
        if not good:
            s.fix("places invalides vidées")
            places = "|"
        maps_rows.append((mid, str(date)[:12], width, height, key or "", plain, places, x, y, sub,
                          swf_indoor(client_maps[mid][1]) if client_maps else 0))
        team_cells = [{B64_INDEX[t[i]] * 64 + B64_INDEX[t[i + 1]] for i in range(0, len(t), 2)}
                      for t in places.split("|")] if places != "|" else [set(), set()]
        fightable = len(team_cells) == 2 and all(tc & walkable for tc in team_cells)
        map_infos[mid] = MapInfo(mid, cells, walkable, fightable, width)
        map_monsters[mid] = (monsters or "", numgroup, maxsize)
        s.kept += 1
    w.table("maps", ["id", "date", "width", "height", "key", "mapData", "places", "MAP_X", "MAP_Y", "SUBAREA_ID",
                     "INDOOR"], maps_rows)

    # ---------------- MAP_TRIGGER
    s = rep.t("MAP_TRIGGER")
    triggers = {}
    unwalkable_targets = 0
    for r in sorted(game["scripted_cells"], key=lambda x: (x[0], x[1], x[2], x[3])):
        s.source += 1
        mid, cid, action, event, args, cond = r
        if action != 0 or event != 1:
            s.drop("action non supportée par Araknemu (seul le téléport sur case est géré)"); continue
        if mid not in map_infos or not (0 <= cid < map_infos[mid].cells):
            s.drop("carte/cellule source invalide"); continue
        if (mid, cid) in ((7443, 184), (7443, 233)):
            # Astrub [6,-19] -> [1,-8] : pleine herbe, sans retour, et 233 est la case d'arrivée depuis la carte de gauche
            s.drop("téléport erroné de StarLoco"); continue
        try:
            tmap, tcell = (int(v) for v in args.split(",")[:2])
        except ValueError:
            s.drop("arguments illisibles"); continue
        if tmap not in map_infos or not (0 <= tcell < map_infos[tmap].cells):
            s.drop("carte/cellule cible absente ou invalide"); continue
        if (mid, cid) in triggers:
            s.drop("doublon (map, cellule)"); continue
        if tcell not in map_infos[tmap].walkable:
            # arrivée sur une case bloquée (souvent géométrie 1.39 vs 1.29) : recalée sur la plus proche praticable
            tcell = map_infos[tmap].nearest_walkable(tcell)
            unwalkable_targets += 1
            s.fix("arrivée recalée sur la case praticable la plus proche")
        triggers[(mid, cid)] = (mid, cid, 0, f"{tmap},{tcell}", "" if cond in ("-1", None) else cond)
        s.kept += 1
    w.table("MAP_TRIGGER", ["MAP_ID", "CELL_ID", "ACTION", "ARGUMENTS", "CONDITIONS"], list(triggers.values()))

    # ---------------- MONSTER_TEMPLATE / MONSTER_REWARD
    s = rep.t("MONSTER_TEMPLATE"); sr = rep.t("MONSTER_REWARD")
    monsters, rewards, grade_levels = [], [], {}

    for r in sorted(game["monsters"], key=lambda x: x[0]):
        s.source += 1; sr.source += 1
        (mid, name, gfx, _align, grades, colors, stats, stats_infos, mspells, pdvs, points, inits, kmin, kmax, exps,
         ai_type, *_rest) = r
        g_list = [g for g in (grades or "").split("|") if g]
        # StarLoco remplit les grades absents par « -1 » en fin de liste (ex. Arakne 246 : 6 grades + 4 × -1) ;
        # sans ce nettoyage, tout le monstre était écarté et le sort qui l'invoque ne faisait rien.
        # Même chose pour « 1@ » (Moskito 61, Blop Reinette Royal 1187) : leurs salles de donjon étaient vides.
        while g_list and re.fullmatch(r"-1|\d+@", g_list[-1]):
            g_list.pop()
            s.fix("grade vide (-1) en fin de liste ignoré")
        if not g_list:
            s.drop("aucun grade"); sr.drop("aucun grade"); continue

        def per_grade(col: str, n: int, default: str) -> list[str]:
            vals = (col or "").split("|")
            return [(vals[i] if i < len(vals) and vals[i] not in ("", "-1") else default) for i in range(n)]

        n = len(g_list)
        st, sp, pv, pt, it, xp_ = (per_grade(stats, n, "0,0,0,0,0"), per_grade(mspells, n, ""),
                                   per_grade(pdvs, n, "1"), per_grade(points, n, "3;3"),
                                   per_grade(inits, n, "0"), per_grade(exps, n, "0"))
        info = ((stats_infos or "0;0;0;1").split(";") + ["0", "0", "0", "1"])[:4]
        chars, lives, initiatives, spell_cols, levels = [], [], [], [], []
        try:
            for i, g in enumerate(g_list):
                lvl_s, res_s = g.split("@", 1)
                lvl = int(lvl_s)
                res = [int(v) for v in res_s.split(";")]
                if len(res) < 7:
                    raise ValueError("résistances incomplètes")
                f, sag, intel, cha, agi = (int(v) for v in st[i].split(",")[:5])
                ap, mp = (int(v) for v in pt[i].split(";")[:2])
                life = int(pv[i]); ini = int(it[i])
                if lvl <= 0 or life <= 0:
                    raise ValueError("niveau/vie <= 0")
                c = OrderedDict()
                # ids Araknemu (Characteristic.id() = ordinal + 8), sérialisés en base 32
                for cid_, val in ((8, ap), (9, mp), (10, f), (12, sag), (13, cha), (14, agi), (15, intel),
                                  (17, int(info[3])), (18, int(info[0])), (21, int(info[1])), (22, int(info[2])), (28, res[5]), (29, res[6]),
                                  (31, res[0]), (35, res[1]), (47, res[2]), (39, res[3]), (43, res[4])):
                    if val:
                        c[cid_] = val
                chars.append(f"{lvl}@" + "".join(f"{b32(k)}:{b32(v)};" for k, v in c.items()))
                lives.append(str(life)); initiatives.append(str(ini)); levels.append(lvl)
                gs = []
                for e in [x for x in sp[i].split(";") if x]:
                    sid_s, slvl_s = (e.split("@") + ["1"])[:2]
                    if not (sid_s.isdigit() and slvl_s.isdigit()):
                        s.fix("sort de monstre illisible retiré"); continue
                    sid_, slvl = int(sid_s), int(slvl_s)
                    if sid_ not in spell_levels:
                        s.fix("sort de monstre inexistant retiré"); continue
                    if not 1 <= slvl <= spell_levels[sid_]:
                        s.fix("niveau de sort de monstre borné")
                        slvl = min(max(slvl, 1), spell_levels[sid_])
                    gs.append(f"{sid_}@{slvl}")
                spell_cols.append(";".join(gs))
        except (ValueError, IndexError) as e:
            s.drop(f"grade illisible ({type(e).__name__}: {str(e)[:40]})"); sr.drop("monstre écarté"); continue
        colors = colors if re.fullmatch(r"-?\d+,-?\d+,-?\d+", str(colors)) else "-1,-1,-1"
        monsters.append((mid, name[:100], gfx, colors, AI_BY_TYPE.get(ai_type, "AGGRESSIVE"), "|".join(chars),
                         "|".join(lives), "|".join(initiatives), "|".join(spell_cols)))
        grade_levels[mid] = levels
        s.kept += 1
        xp_vals = [str(max(int(v), 0)) if re.fullmatch(r"-?\d+", v) else "0" for v in xp_]
        rewards.append((mid, max(min(kmin, kmax), 0), max(kmin, kmax, 0), "|".join(xp_vals)))
        sr.kept += 1
    # ---------------- SPELL (suite) : effets d'invocation
    # StarLoco lit le 2e paramètre comme un NIVEAU (SpellEffect#applyEffect_181 -> Monster#getGradeByLevel, sinon
    # grade aléatoire) ; Araknemu comme un numéro de GRADE 1-indexé (GradeSet#get). Ex. Blop Griotte : niveaux
    # 30..38 -> grades 1..5. Pour l'Arakne (niveaux 1..6), niveau == grade.
    s = rep.t("SPELL")

    def fix_invocations(lvl: str | None) -> str | None:
        if lvl is None:
            return None
        f = lvl.split("|")
        for k in (0, 1):
            effs = []
            for e in f[k].split(";"):
                p = e.split(",")
                if len(p) > 2 and p[0] in INVOCATION_EFFECTS and p[1].isdigit():
                    mid_ = int(p[1])
                    if mid_ not in grade_levels:
                        s.fix("invocation vers monstre absent (laissée telle quelle)")
                    else:
                        lv = grade_levels[mid_]
                        want = int(p[2]) if p[2].isdigit() else 1
                        if want in lv:
                            g = lv.index(want) + 1
                        elif 1 <= want <= len(lv):  # déjà un numéro de grade (sens officiel 1.29) : conservé
                            g = want
                        else:  # StarLoco : grade aléatoire ; ici le grade de niveau le plus proche (déterministe)
                            g = min(range(len(lv)), key=lambda i: (abs(lv[i] - want), i)) + 1
                            s.fix("invocation : niveau sans grade -> grade le plus proche")
                        if str(g) != p[2]:
                            s.fix("invocation : niveau StarLoco traduit en grade Araknemu")
                            p[2] = str(g)
                effs.append(",".join(p))
            f[k] = ";".join(effs)
        return "|".join(f)

    # sorts du client : le 2e paramètre est déjà un numéro de grade (Arakne 370 : 246,1..6)
    spells = [row if row[0] in from_client or row[0] in from_site else (*row[:4], *(fix_invocations(l) for l in row[4:10]), row[10])
              for row in spells]
    w.table("SPELL", ["SPELL_ID", "SPELL_NAME", "SPELL_SPRITE", "SPELL_SPRITE_ARG", "SPELL_LVL_1", "SPELL_LVL_2",
                      "SPELL_LVL_3", "SPELL_LVL_4", "SPELL_LVL_5", "SPELL_LVL_6", "SPELL_TARGET"], spells)

    w.table("MONSTER_TEMPLATE", ["MONSTER_ID", "MONSTER_NAME", "GFXID", "COLORS", "AI", "CHARACTERISTICS",
                                 "LIFE_POINTS", "INITIATIVES", "SPELLS"], monsters)
    w.table("MONSTER_REWARD", ["MONSTER_ID", "MIN_KAMAS", "MAX_KAMAS", "EXPERIENCES"], rewards)

    # ---------------- MONSTER_REWARD_ITEM
    s = rep.t("MONSTER_REWARD_ITEM")
    drops = {}
    for r in sorted(game["drops"], key=lambda x: (x[1], x[3])):
        s.source += 1
        _mn, mid, _on, iid, p1, p2, p3, p4, p5, ceil, action, level = r
        if mid == 0:
            s.drop("drop global StarLoco (monstre 0) non géré par Araknemu"); continue
        if mid not in grade_levels:
            s.drop("monstre absent"); continue
        if iid not in item_ids:
            s.drop("objet absent"); continue
        if str(action) not in ("1", "-1"):
            s.drop("drop conditionnel (action StarLoco spécifique)"); continue
        pct = max(float(p) for p in (p1, p2, p3, p4, p5))
        rate = int(round(pct))
        if rate < 1:
            s.fix("taux < 1% relevé à 1")
            rate = 1
        if rate > 100:
            s.fix("taux > 100% borné à 100")
            rate = 100
        if (mid, iid) in drops:
            s.drop("doublon (monstre, objet)"); continue
        drops[(mid, iid)] = (mid, iid, 1, max(int(ceil), 0), rate)
        s.kept += 1
    w.table("MONSTER_REWARD_ITEM", ["MONSTER_ID", "ITEM_TEMPLATE_ID", "QUANTITY", "DISCERNMENT", "RATE"],
            list(drops.values()))

    # ---------------- MONSTER_GROUP / MONSTER_GROUP_POSITION
    s = rep.t("MONSTER_GROUP"); sp_ = rep.t("MONSTER_GROUP_POSITION")
    groups, positions = [], {}
    gid = 0
    for mid in sorted(map_monsters):
        raw, numgroup, maxsize = map_monsters[mid]
        if not raw.strip("|"):
            continue
        s.source += 1; sp_.source += 1
        if not map_infos[mid].fightable:
            s.drop("carte sans cases de placement praticables (spawn/combat impossible)")
            sp_.drop("groupe écarté"); continue
        agg: "OrderedDict[int, list[int]]" = OrderedDict()
        for e in [x for x in raw.split("|") if x]:
            try:
                mon, level = (int(v) for v in e.split(",")[:2])  # 'monstre,niveau'
            except ValueError:
                s.fix("entrée de groupe illisible retirée"); continue
            if mon not in grade_levels:
                s.fix("monstre absent retiré du groupe"); continue
            if level not in grade_levels[mon]:
                s.fix("niveau sans grade correspondant retiré"); continue
            agg.setdefault(mon, []).append(level)
        if not agg:
            s.drop("aucun monstre valide"); sp_.drop("groupe écarté"); continue
        parts = []
        for mon in sorted(agg):
            lvls = agg[mon]
            parts.append(f"{mon},{min(lvls)},{max(lvls)}" + (f"x{len(lvls)}" if len(lvls) > 1 else ""))
        gid += 1
        size = maxsize if isinstance(maxsize, int) and 1 <= maxsize <= 8 else 8
        count = numgroup if isinstance(numgroup, int) and 1 <= numgroup <= 10 else 3
        groups.append((gid, 60000, size, count, "|".join(parts), f"map {mid}"[:24], 0, 0, 0))
        positions[(mid, -1)] = (mid, -1, gid)
        s.kept += 1; sp_.kept += 1

    for r in sorted(game["mobgroups_fix"], key=lambda x: (x[0], x[1])):
        s.source += 1; sp_.source += 1
        mid, cid, data, donjon, _salle, timer = r
        if mid in DUNGEON_ROOMS:
            data = ";".join(DUNGEON_ROOMS[mid])
            s.fix("salle de donjon corrigée (DUNGEON_ROOMS)")
        if mid not in map_infos or cid not in map_infos[mid].walkable or not map_infos[mid].fightable:
            s.drop("groupe fixe : carte/cellule invalide ou carte sans placements"); sp_.drop("groupe fixe écarté"); continue
        if (mid, cid) in positions:
            s.drop("groupe fixe : doublon"); sp_.drop("doublon"); continue
        comp: "OrderedDict[tuple, int]" = OrderedDict()
        bad = False
        for e in [x for x in data.split(";") if x]:
            try:
                vals = [int(v) for v in e.split(",")]
                mon, lmin, lmax = vals[0], vals[1], vals[2] if len(vals) > 2 else vals[1]
            except (ValueError, IndexError):
                bad = True; break
            if mon not in grade_levels:
                bad = True; break
            lv = grade_levels[mon]
            if not any(lmin <= l <= lmax for l in lv):
                s.fix("intervalle de niveau recalé sur les grades")
                lmin, lmax = min(lv), max(lv)
            comp[(mon, lmin, lmax)] = comp.get((mon, lmin, lmax), 0) + 1
        if bad or not comp:
            s.drop("groupe fixe : monstre absent/illisible"); sp_.drop("groupe fixe écarté"); continue
        gid += 1
        mons = "|".join(f"{m},{a},{b}" + (f"x{n}" if n > 1 else "") for (m, a, b), n in comp.items())
        groups.append((gid, max(int(timer), 1000), 0, 1, mons, (donjon or "fixe")[:24], 0, 0, 1))
        positions[(mid, cid)] = (mid, cid, gid)
        s.kept += 1; sp_.kept += 1
    w.table("MONSTER_GROUP", ["MONSTER_GROUP_ID", "RESPAWN_TIME", "MAX_SIZE", "MAX_COUNT", "MONSTERS", "COMMENT",
                              "WIN_FIGHT_TELEPORT_MAP_ID", "WIN_FIGHT_TELEPORT_CELL_ID", "FIXED_TEAM_NUMBER"], groups)
    w.table("MONSTER_GROUP_POSITION", ["MAP_ID", "CELL_ID", "MONSTER_GROUP_ID"], sorted(positions.values()))

    # ---------------- NPC_QUESTION / NPC_RESPONSE_ACTION / NPC_TEMPLATE / NPC
    sq = rep.t("NPC_QUESTION"); sa = rep.t("NPC_RESPONSE_ACTION")
    question_ids = {r[0] for r in game["npc_questions"] if r[0] > 0}
    actions = {}
    dungeon_need: dict[int, int] = {}  # réponse « donjon » (15) -> carte où doit se trouver le joueur (0 = aucune)
    starloco_types: dict[int, set] = {}  # réponse -> types d'actions StarLoco (pour ne déplacer que des entrées pures)
    for r in sorted(game["npc_reponses_actions"], key=lambda x: (x[0], x[1], x[2])):
        sa.source += 1
        rid, typ, args = r[0], r[1], (r[2] or "").strip()
        starloco_types.setdefault(rid, set()).add(typ)
        if typ == 1:
            if args.upper() == "DV":
                act = ("LEAVE", "")
            elif args.isdigit() and int(args) in question_ids:
                act = ("NEXT", args)
            else:
                sa.drop("NEXT vers question absente"); continue
        elif typ == 0:
            try:
                tm, tc = (int(v) for v in args.split(",")[:2])
            except ValueError:
                sa.drop("TELEPORT illisible"); continue
            if tm not in map_infos or not 0 <= tc < map_infos[tm].cells:
                sa.drop("TELEPORT vers carte absente"); continue
            act = ("TELEPORT", f"{tm},{tc}")
        elif typ == -1:
            act = ("BANK", "")
        elif typ == 229 and rid == 3373:
            # Ganymède Ylfot (Incarnam) : le script Lua téléporte à la statue d'Astrub de la classe
            # (ASTRUB_STATUES) et sauve la position = action native GOTO_ASTRUB d'Araknemu.
            # (229 sert aussi au bateau, réponse 2358 : non géré.)
            act = ("GOTO_ASTRUB", "")
        elif typ == 15:
            # Téléportation donjon StarLoco (Action.java case 15) : « map,cellule,clef,carte du PNJ ».
            # Avec clef : téléporte puis retire 1 clef. Araknemu : REM_OBJECT clef,1,1 (réponse affichée seulement si
            # le joueur a la clef) + TELEPORT + LEAVE (actions appliquées dans l'ordre de la clé primaire :
            # LEAVE < REM_OBJECT < TELEPORT, le dialogue est fermé avant le téléport).
            try:
                tm, tc, key = (int(v) for v in args.split(",")[:3])
            except ValueError:
                sa.drop("donjon (15) illisible"); continue
            if tm not in map_infos or not 0 <= tc < map_infos[tm].cells:
                sa.drop("donjon (15) vers carte absente"); continue
            if key > 0 and key not in item_ids:
                sa.drop("donjon (15) : clef absente des objets"); continue
            extra = [("LEAVE", "")] + ([("REM_OBJECT", f"{key},1,1")] if key > 0 else [])
            for a in extra:
                if (rid, a[0]) not in actions:
                    actions[(rid, a[0])] = (rid, a[0], a[1])
            act = ("TELEPORT", f"{tm},{tc}")
            need = args.split(",")[3] if len(args.split(",")) > 3 else "0"
            dungeon_need[rid] = int(need) if need.lstrip("-").isdigit() and int(need) > 0 else 0
            sa.fix("donjon (15) converti en REM_OBJECT + TELEPORT + LEAVE")
        else:
            sa.drop(f"type d'action StarLoco non supporté"); continue
        if (rid, act[0]) in actions:
            sa.drop("doublon (réponse, action)"); continue
        actions[(rid, act[0])] = (rid, act[0], act[1])
        sa.kept += 1

    questions = []
    for r in sorted(game["npc_questions"], key=lambda x: x[0]):
        sq.source += 1
        qid, resp, params, cond = r[0], r[1] or "", r[2] or "", r[3] or ""
        if qid <= 0:
            sq.drop("id <= 0"); continue
        rids = [x for x in re.split(r"[;,]", resp) if x.strip().isdigit()]
        prm = [x for x in re.split(r"[;,]", params) if x.strip()]
        questions.append((qid, ";".join(rids)[:100], ";".join(prm)[:100], "" if cond == "-1" else cond[:256]))
        sq.kept += 1
    qids = {q[0] for q in questions}  # NPC_QUESTION est écrit après NPC (réparation des entrées de donjon)

    st = rep.t("NPC_TEMPLATE")
    templates, tpl_question = [], {}
    for r in sorted(game["npc_template"], key=lambda x: x[0]):
        st.source += 1
        (tid, _bonus, gfx, sx, sy, sex, c1, c2, c3, acc, extra, art, initq, ventes, *_rest) = r
        acc = acc if re.fullmatch(r"[0-9a-fA-F]*(,[0-9a-fA-F]*){3,4}", str(acc)) else "0,0,0,0,0"
        store_ids = [x for x in re.split(r"[,;]", ventes or "") if x.isdigit() and int(x) in item_ids]
        if len(set(store_ids)) != len(store_ids):
            st.fix("doublons retirés des boutiques")
        store = ",".join(dict.fromkeys(store_ids))
        templates.append((tid, gfx, sx, sy, 1 if sex == 1 else 0, c1, c2, c3, acc, extra, art, store or None))
        # StarLoco (NpcTemplate.LegacyData) : « question » ou « carte,question|carte,question… » (modèle placé sur
        # plusieurs cartes ; carte inconnue -> première entrée). Clé None = toutes cartes.
        per_map: dict = {}
        for part in [x for x in str(initq or "").split("|") if x]:
            m_, _, q_ = part.rpartition(",")
            q_ = q_.split(";")[0]
            if q_.isdigit() and int(q_) in qids and (not m_ or m_.isdigit()):
                per_map.setdefault(int(m_) if m_ else None, q_)
        if per_map:
            if len(per_map) > 1 or None not in per_map:
                st.fix("question initiale par carte (carte,question|…)")
            tpl_question[tid] = per_map
        st.kept += 1
    w.table("NPC_TEMPLATE", ["NPC_TEMPLATE_ID", "GFXID", "SCALE_X", "SCALE_Y", "SEX", "COLOR1", "COLOR2", "COLOR3",
                             "ACCESSORIES", "EXTRA_CLIP", "CUSTOM_ARTWORK", "STORE_ITEMS"], templates)
    tpl_ids = {t[0] for t in templates}

    sn = rep.t("NPC")
    npcs = []
    seen = set()
    for r in sorted(game["npcs"], key=lambda x: (x[0], x[2], x[1])):
        sn.source += 1
        mid, tid, cid, orient = r[0], r[1], r[2], r[3]
        if tid not in tpl_ids:
            sn.drop("template absent"); continue
        if mid not in map_infos or not 0 <= cid < map_infos[mid].cells:
            sn.drop("carte/cellule invalide"); continue
        if (mid, cid) in seen:
            sn.drop("doublon (carte, cellule)"); continue
        seen.add((mid, cid))
        pm = tpl_question.get(tid, {})
        npcs.append((len(npcs) + 1, tid, mid, cid, orient if 0 <= orient <= 7 else 1,
                     pm.get(mid) or pm.get(None) or next(iter(pm.values()), "")))
        sn.kept += 1

    # Entrées de donjon : StarLoco ne téléporte que si le joueur est sur la carte exigée (4e argument), ce
    # qu'Araknemu ne sait pas vérifier. Dans le dump, certaines questions proposent la réponse d'un AUTRE donjon
    # (ex. Fungus, carte 11927 : réponse 4580 des Blops, carte 11878 -> entrée chez les Blops). Réparation :
    # si la question n'est posée que sur une carte et qu'une seule réponse donjon orpheline exige cette carte,
    # elle la remplace (Fungus : 766) ; sinon le téléport et le retrait de clef sont retirés (comportement StarLoco).
    q_index = {q[0]: i for i, q in enumerate(questions)}
    next_q = {rid: int(a[2]) for (rid, kind), a in actions.items() if kind == "NEXT"}

    def question_maps() -> dict[int, set[int]]:
        out: dict[int, set[int]] = {}
        for n in npcs:
            todo = [int(n[5])] if n[5] else []
            while todo:
                qq = todo.pop()
                if qq in out and n[2] in out[qq] or qq not in q_index:
                    continue
                out.setdefault(qq, set()).add(n[2])
                todo += [next_q[int(r_)] for r_ in questions[q_index[qq]][1].split(";") if r_ and int(r_) in next_q]
        return out

    def offered_maps(qmaps) -> dict[int, set[int]]:
        out: dict[int, set[int]] = {}
        for qq, maps in qmaps.items():
            for r_ in questions[q_index[qq]][1].split(";"):
                if r_:
                    out.setdefault(int(r_), set()).update(maps)
        return out

    qmaps = question_maps()
    offered = offered_maps(qmaps)
    leave_only = {rid for (rid, _k) in actions if {k for (r2, k) in actions if r2 == rid} == {"LEAVE"}}
    for qq in sorted(qmaps):
        if len(qmaps[qq]) != 1:
            continue
        here = next(iter(qmaps[qq]))
        rids = questions[q_index[qq]][1].split(";")
        missing = [o for o, nd in sorted(dungeon_need.items()) if nd == here and here not in offered.get(o, set())
                   and (o, "TELEPORT") in actions and str(o) not in rids and starloco_types[o] <= {1, 15}]
        if len(missing) != 1:
            continue
        wrong = [i for i, r_ in enumerate(rids) if r_ and dungeon_need.get(int(r_)) not in (None, 0, here)]
        leaves = [i for i, r_ in enumerate(rids) if r_ and int(r_) in leave_only]
        slot = wrong[0] if wrong else (leaves[0] if len(leaves) == 1 else None)
        if slot is None:
            continue
        sq.fix("donjon : " + ("réponse d'un autre donjon" if wrong else "réponse sans action (DV/trousseau)")
               + " remplacée par l'entrée de cette carte")
        rids[slot] = str(missing[0])
        offered.setdefault(missing[0], set()).add(here)
        questions[q_index[qq]] = (qq, ";".join(rids), *questions[q_index[qq]][2:])
        qmaps = question_maps()
        offered = offered_maps(qmaps)
    # Même PNJ placé à l'entrée ET dans les salles du donjon (labyrinthes) : hors de la carte d'entrée, StarLoco
    # refuse (« pas sur la bonne carte ») ; Araknemu renverrait au début en prenant une clef -> PNJ muet là.
    offered = offered_maps(qmaps)

    def reachable_questions(start: str) -> set[int]:
        seen_q, todo = set(), [int(start)] if start else []
        while todo:
            qq = todo.pop()
            if qq in seen_q or qq not in q_index:
                continue
            seen_q.add(qq)
            todo += [next_q[int(r_)] for r_ in questions[q_index[qq]][1].split(";") if r_ and int(r_) in next_q]
        return seen_q

    for i, n in enumerate(npcs):
        rids = {int(r_) for qq in reachable_questions(n[5]) for r_ in questions[q_index[qq]][1].split(";") if r_}
        if any(dungeon_need.get(r_) and dungeon_need[r_] != n[2] and dungeon_need[r_] in offered.get(r_, set())
               for r_ in rids):
            npcs[i] = (*n[:5], "")
            sn.fix("PNJ d'entrée de donjon placé hors de l'entrée : rendu muet")
    w.table("NPC", ["NPC_ID", "NPC_TEMPLATE_ID", "MAP_ID", "CELL_ID", "ORIENTATION", "QUESTIONS"], npcs)
    qmaps = question_maps()
    offered = offered_maps(qmaps)
    for r_, need in sorted(dungeon_need.items()):
        if need and r_ in offered and need not in offered[r_]:
            for kind in ("TELEPORT", "REM_OBJECT"):
                actions.pop((r_, kind), None)
            sa.fix("donjon proposé hors de sa carte : téléport retiré (StarLoco refuse aussi)")
    w.table("NPC_QUESTION", ["QUESTION_ID", "RESPONSE_IDS", "PARAMETERS", "CONDITIONS"], questions)
    w.table("NPC_RESPONSE_ACTION", ["RESPONSE_ID", "ACTION", "ARGUMENTS"], list(actions.values()))

    # ---------------- PLAYER_RACE
    s = rep.t("PLAYER_RACE")
    base = araknemu_races()
    class_spells = starloco_class_spells()
    client_class_spells = load_client_class_spells()
    if client_class_spells is not None:
        for rid in RACE_IDS:
            if rid in client_class_spells and sorted(client_class_spells[rid]) != sorted(class_spells[rid]):
                s.fix("sorts de classe StarLoco différents du client 1.29.1 (client gardé)")
            class_spells[rid] = client_class_spells.get(rid, class_spells[rid])
    races = []
    for rid in RACE_IDS:
        s.source += 1
        b = base[rid]
        sp = [x for x in class_spells[rid] if x in spell_levels]
        missing = [x for x in class_spells[rid] if x not in spell_levels]
        if missing:
            s.fix(f"sorts de classe absents retirés", len(missing))
        races.append((rid, b["RACE_NAME"], b["RACE_STATS"], b["START_DISCERNMENT"], b["START_PODS"], b["START_LIFE"],
                      b["PER_LEVEL_LIFE"], b["STATS_BOOST"], "|".join(map(str, sp)), START_MAP, START_CELL,
                      *ASTRUB_STATUES[rid], b["DEFAULT_CLOSE_COMBAT"], b["DEFAULT_WEAPON_ABILITY"],
                      b["WEAPONS_ABILITIES"]))
        s.kept += 1
    w.table("PLAYER_RACE", ["RACE_ID", "RACE_NAME", "RACE_STATS", "START_DISCERNMENT", "START_PODS", "START_LIFE",
                            "PER_LEVEL_LIFE", "STATS_BOOST", "RACE_SPELLS", "MAP_ID", "CELL_ID", "ASTRUB_MAP_ID",
                            "ASTRUB_CELL_ID", "DEFAULT_CLOSE_COMBAT", "DEFAULT_WEAPON_ABILITY", "WEAPONS_ABILITIES"],
            races)

    # ---------------- Assertions d'intégrité
    rep.check("12 races présentes", len(races) == 12 and [r[0] for r in races] == RACE_IDS)
    checks = [("départ Incarnam", (START_MAP, START_CELL))]
    checks += [(f"statue d'Astrub race {rid}", mc) for rid, mc in sorted(ASTRUB_STATUES.items())]
    for label, (m, c) in checks:
        ok = m in map_infos and c in map_infos[m].walkable
        rep.check(f"carte {label} {m} cellule {c} présente et praticable", ok)
    for r in races:
        sp = r[8].split("|")
        rep.check(f"race {r[0]} {r[1]} : {len(sp)} sorts de classe, sorts de départ niveau 1 présents",
                  len(sp) >= 3 and all(int(x) in spell_levels for x in sp), r[8])
    if client_spells is not None:
        not_client = sorted({int(x) for r in races for x in r[8].split("|") if x} - from_client - from_site)
        rep.check("sorts de classe tous repris du client 1.29.1 ou de solomonk.fr", not not_client, str(not_client[:10]))
        fe = next((row for row in spells if row[0] == 165), None)
        fe1 = fe[4].split("|") if fe else []
        want = ["4", "1", "3"] if 165 in from_site else ["6", "1", "5"]
        rep.check(f"Flèche Enflammée (165) niveau 1 : {want[0]} PA, portée {want[1]}-{want[2]} "
                  f"({'solomonk.fr' if 165 in from_site else 'client 1.29.1'})", fe1[2:5] == want, "|".join(fe1[2:5]))
    missing_site = sorted(set(site_spells) - from_site)
    rep.check("sorts de solomonk.fr tous appliqués", not missing_site, str(missing_site))
    bad_range = 0
    bad_areas = 0
    for row in spells:
        for lvl in row[4:10]:
            if lvl is None:
                continue
            f = lvl.split("|")
            if int(f[4]) < int(f[3]):
                bad_range += 1
            n_eff = len([x for x in f[0].split(";") if x]) + len([x for x in f[1].split(";") if x])
            if n_eff * 2 != len(f[15]):
                bad_areas += 1
    rep.check("0 portée de sort max < min", bad_range == 0, str(bad_range))
    rep.check("0 sort avec nb zones != nb effets", bad_areas == 0, str(bad_areas))
    unknown_item_eff = sum(1 for it in items for e in it[4].split(",") if e and int(e.split("#")[0], 16) not in item_effects)
    unknown_set_eff = sum(1 for st_ in item_sets for g in st_[2].split(";") for e in g.split(",")
                          if e and int(e.split(":")[0]) not in item_effects)
    rep.check("0 effet d'objet/panoplie inconnu d'Effect.java", unknown_item_eff + unknown_set_eff == 0,
              f"{unknown_item_eff + unknown_set_eff}")
    if client_items is not None:
        unknown_items = sum(1 for it in items if it[0] not in client_items)
        rep.check("objets : tous connus du client 1.29.1", unknown_items == 0, str(unknown_items))
    bad_ref = sum(1 for d in drops.values() if d[1] not in item_ids) + \
        sum(1 for t in templates for x in re.split(r"[,;]", t[11] or "") if x and int(x) not in item_ids)
    rep.check("drops et boutiques PNJ : objets tous présents", bad_ref == 0, str(bad_ref))
    bad_trig = sum(1 for t in triggers.values() if t[0] not in map_infos or int(t[3].split(",")[0]) not in map_infos)
    rep.check("triggers : cartes source et cible toutes présentes", bad_trig == 0, str(bad_trig))
    bad_arrival = sum(1 for t in triggers.values()
                      if int(t[3].split(",")[1]) not in map_infos[int(t[3].split(",")[0])].walkable)
    rep.check("triggers : toutes les arrivées sont sur une case praticable", bad_arrival == 0, str(bad_arrival))
    rep.check("drops : taux entiers dans [1, 100]", all(1 <= d[4] <= 100 for d in drops.values()))
    bad_grp = 0
    for g in groups:
        for e in g[4].split("|"):
            m, a, b = (int(v) for v in e.split("x")[0].split(","))
            if m not in grade_levels or not any(a <= l <= b for l in grade_levels[m]):
                bad_grp += 1
    rep.check("groupes de monstres : chaque monstre a un grade dans l'intervalle", bad_grp == 0, str(bad_grp))
    no_place = sum(1 for (m, _c) in positions if not map_infos[m].fightable)
    rep.check("groupes de monstres : toutes leurs cartes ont des placements de combat praticables", no_place == 0,
              str(no_place))
    bad_mspell = sum(1 for mo in monsters for g in mo[8].split("|") for e in g.split(";")
                     if e and int(e.split("@")[0]) not in spell_levels)
    rep.check("sorts de monstres tous présents dans SPELL", bad_mspell == 0, str(bad_mspell))
    # Effets d'invocation (MonsterInvocationModule : 181, 185, 405) : param1 = monstre, param2 = grade (1-indexé).
    # Un monstre absent fait échouer le sort en silence (EntityNotFoundException côté serveur).
    # Contrôle strict sur les sorts accessibles aux joueurs (classes + parchemins StarLoco `objectsactions` type 6) ;
    # quelques sorts de monstres/WIP StarLoco visent des monstres corrompus ou absents (comptés dans le rapport).
    player_spells = {int(x) for r in races for x in r[8].split("|") if x} | {
        int(a[2]) for a in game["objectsactions"] if str(a[1]) == "6" and str(a[2]).isdigit()}
    bad_invoc = sorted({(row[0], int(p[1]), int(p[2])) for row in spells if row[0] in player_spells
                        for lvl in row[4:10] if lvl
                        for e in lvl.split("|")[0].split(";") + lvl.split("|")[1].split(";") if e
                        for p in [e.split(",")] if p[0] in INVOCATION_EFFECTS
                        and (int(p[1]) not in grade_levels or not 1 <= int(p[2]) <= len(grade_levels[int(p[1])]))})
    rep.check("sorts d'invocation des joueurs (classes, parchemins) : monstre et grade présents", not bad_invoc,
              ", ".join(f"sort {a}→{b}@{c}" for a, b, c in bad_invoc[:10]) or "0")
    spell_ids = {row[0] for row in spells}
    bad_scroll = sorted(r[0] for r in items if r[0] in learn_spell and learn_spell[r[0]] not in spell_ids)
    rep.check("parchemins de sort : sort appris présent dans SPELL (effet 604)", not bad_scroll,
              str(bad_scroll[:10]) if bad_scroll else "0")
    bad_rem = sum(1 for a in actions.values() if a[1] == "REM_OBJECT" and int(a[2].split(",")[0]) not in item_ids)
    rep.check("PNJ : objets retirés (REM_OBJECT, clefs de donjon) tous présents", bad_rem == 0, str(bad_rem))
    bad_dj = sorted(r_ for r_, need in dungeon_need.items() if need and (r_, "TELEPORT") in actions
                    and r_ in offered and offered[r_] != {need})
    rep.check("PNJ : entrées de donjon proposées seulement depuis leur carte", not bad_dj, str(bad_dj[:10]) if bad_dj else "0")
    bad_npc_q = sum(1 for n in npcs if n[5] and int(n[5]) not in qids)
    rep.check("PNJ : questions initiales toutes présentes", bad_npc_q == 0, str(bad_npc_q))
    for excluded in (1184, 7787):
        rep.check(f"carte {excluded} écartée ou valide", excluded not in map_infos or bool(map_infos[excluded].walkable),
                  "présente (valide)" if excluded in map_infos else "écartée")

    rep.notes += [
        "Sources : `game.sql` (StarLoco-Game, export du 08/05/2023, inclut les mises à jour db-init 05→09) et "
        "`db-init/02-login.sql` (noms des zones/sous-zones).",
        "`PLAYER_XP`, `ITEM_TYPE` et la base de `PLAYER_RACE` (caractéristiques, boosts, corps-à-corps, maîtrises) "
        "proviennent des données 1.29 officielles embarquées dans Araknemu (`GameDataSet.java`), StarLoco ne les "
        "stockant pas en base. Les sorts de classe viennent de `Constant.java` StarLoco (départ + montée de niveau ≤ 100).",
        f"Toutes les races démarrent sur la statue d'Incarnam ({START_MAP}:{START_CELL}), point d'apparition validé par "
        f"Araknemu avec le client 1.29.1 ; statues d'Astrub par classe (`ASTRUB_STATUES` StarLoco).",
        "Drops : StarLoco a un taux décimal par grade ; Araknemu un taux entier unique. On prend le max des grades, "
        "arrondi et borné à [1, 100] — les drops très rares (< 1 %) sont donc relevés à 1 %.",
        "Drops globaux StarLoco (monstre 0, ex. parchemins) ignorés : non supportés par Araknemu.",
        "Groupes de monstres aléatoires : un groupe par carte (cellule -1 = aléatoire), taille max = `maxSize`, "
        "nombre de groupes = `numgroup`, respawn 60 s. Groupes fixes (`mobgroups_fix`) : composition exacte (MAX_SIZE 0).",
        "IA StarLoco → Araknemu : 0→FIXED, 1→AGGRESSIVE, 2→AGGRESSIVE, 3→TACTICAL, autres→AGGRESSIVE.",
        "Réponses PNJ : type 1 → NEXT/LEAVE (DV), 0 → TELEPORT, -1 → BANK ; les autres actions StarLoco sont "
        "ignorées (la réponse est alors masquée par Araknemu si elle n'a plus d'action).",
        "Triggers : seules les téléportations sur case (ActionID 0 / EventID 1) sont reprises ; "
        f"{unwalkable_targets} téléportations arrivaient sur une cellule non praticable de la carte cible : arrivée "
        "recalée sur la cellule praticable la plus proche (distance isométrique).",
        "Effets de sorts sans handler de combat Araknemu conservés : Araknemu les ignore au lancement (log), "
        "les retirer décalerait les cibles `SPELL_TARGET` indexées par position.",
    ]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_SQL.write_text(w.text(), encoding="utf-8")
    md = rep.markdown()
    OUT_REPORT.write_text(md, encoding="utf-8")
    DOC_REPORT.parent.mkdir(parents=True, exist_ok=True)
    DOC_REPORT.write_text(md, encoding="utf-8")

    print(f"{'Table':<24}{'source':>8}{'insérées':>10}{'filtrées':>10}")
    for name, st_ in rep.tables.items():
        print(f"{name:<24}{st_.source:>8}{st_.kept:>10}{sum(st_.reasons.values()):>10}")
    failed = [c for c in rep.checks if not c[1]]
    print(f"\nAssertions : {len(rep.checks) - len(failed)}/{len(rep.checks)} OK")
    for label, _, detail in failed:
        print(f"  ÉCHEC : {label} {detail}")
    print(f"Seed : {OUT_SQL.relative_to(ROOT)}  |  Rapport : {DOC_REPORT.relative_to(ROOT)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
