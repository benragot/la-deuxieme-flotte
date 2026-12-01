#!/usr/bin/env python3
"""Compile le contenu d'une flavor (flavors/<jeu>/content/*.json) en données serveur et textes client.

Sorties (générées, versionnées, ne pas modifier à la main) :
  - flavors/<jeu>/sql/100-<contenu>.sql : îles (cartes recyclées isolées du monde Dofus, départ des personnages),
    sorts, monstres, récompenses, groupes. Idempotent : appliqué par reset-db.sh après le seed (make reload-data) ;
  - flavors/<jeu>/client/as2/70-flavor-texts.as : mod client (flag MOD_FLAVOR_TEXTS) qui fournit au client les
    noms et données des nouveaux monstres/sorts et renomme les zones (le client lit ses textes dans data/lang).

Pur et déterministe : mêmes entrées -> mêmes fichiers. Les sprites et races des monstres viennent du client
(`monsters_fr_*.swf`) : il faut le client installé (client/). Assertions d'intégrité : la génération échoue sinon.

Usage : python3 -I scripts/build_flavor.py [--flavor flotte] [--client client/] [--check]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import convert_starloco as c  # noqa: E402
import flavor_maps as fm  # noqa: E402

ROOT = c.ROOT
ELEMENT_DAMAGE = {"neutral": 100, "earth": 97, "fire": 99, "water": 96, "air": 98}
# Characteristic.id() = ordinal + 8 (base 32 dans MONSTER_TEMPLATE.CHARACTERISTICS)
CHAR = {"pa": 8, "pm": 9, "strength": 10, "wisdom": 12, "chance": 13, "agility": 14, "intelligence": 15,
        "dodge_pa": 28, "dodge_pm": 29}
RES_FLAT = {"neutral": 30, "earth": 34, "water": 38, "air": 42, "fire": 46}
RES_PCT = {"neutral": 31, "earth": 35, "water": 39, "air": 43, "fire": 47}
# Effets d'objets (Effect.java, hexadécimal dans ITEM_TEMPLATE.ITEM_EFFECTS)
ITEM_STAT = {"strength": 118, "agility": 119, "chance": 123, "wisdom": 124, "vitality": 125, "intelligence": 126,
             "initiative": 174, "crit": 115, "prospection": 176, "flatDamage": 112, "percentDamage": 138, "pa": 111,
             "pm": 128}
WEAPON_DAMAGE = {"neutral": 100, "earth": 97, "fire": 99, "water": 96, "air": 98, "lifesteal_water": 91,
                 "lifesteal_earth": 92, "lifesteal_air": 93, "lifesteal_fire": 94, "lifesteal_neutral": 95}
HEAL_EFFECT = 110
AREA_RE = re.compile(r"[PCXLDTO][a-z]")
CRIT_BONUS = 3       # coup critique d'un sort de monstre : +3 aux dégâts/soins
CRIT_RATE = 50       # 1/50
AI_NAME_MAX = 12     # MONSTER_TEMPLATE.AI VARCHAR(12)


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
        return '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'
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
    if kind == "heal":
        lo, hi = e[1] + bonus, e[2] + bonus
        return [108, lo, hi if hi > lo else None, None, 0, 0, dice(lo, hi)]
    if kind in ("pm_loss", "pa_loss", "pm_bonus", "shield"):
        # Bouclier = vitalité temporaire (125) : absorbe N points au total. La réduction 265 s'appliquerait à CHAQUE
        # coup (N x (200 + Intel + boost élément) / 200, ReduceDamageHandler) : un Crabe niv. 9 était intuable au niv. 13.
        eid = {"pm_loss": 127, "pa_loss": 101, "pm_bonus": 128, "shield": 125}[kind]
        return [eid, e[1], None, None, e[2], 0, dice(e[1], e[1])]
    if kind == "push":
        return [5, e[1], None, None, 0, 0, ""]
    if kind == "summon":
        return [181, e[1], e[2], None, 0, 0, ""]
    raise ValueError(f"effet inconnu : {e}")


def spell_level(sp: dict) -> list:
    """Sort du contenu -> niveau au format client (20 champs, même ordre qu'Araknemu)."""
    normal = [effect(e, False) for e in sp["effects"]]
    crit = [effect(e, True) for e in sp["effects"]] if any(e[0] in ("damage", "heal") for e in sp["effects"]) else []
    areas = sp["area"] * (len(normal) + len(crit))
    return [normal, crit, sp["ap"], sp["range"][0], sp["range"][1], CRIT_RATE if crit else 0, 0,
            False, sp["los"], bool(sp.get("free_cell")), False, 0,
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
    return ",".join(out)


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
    if content["island"]["start"]["map"] not in maps:
        errors.append("carte de départ hors de l'île")
    for s in content["spells"]:
        if not AREA_RE.fullmatch(s["area"]):
            errors.append(f"sort {s['id']} : zone {s['area']!r} invalide")
        if not 0 <= s["range"][0] <= s["range"][1]:
            errors.append(f"sort {s['id']} : portée {s['range']}")
        for e in s["effects"]:
            if e[0] == "summon" and e[1] not in monsters:
                errors.append(f"sort {s['id']} : invoque le monstre {e[1]} absent")
    for m in content["monsters"]:
        if len(m["ai"]) > AI_NAME_MAX or not (ROOT / "server" / "scripts" / "ai").glob("*.groovy"):
            errors.append(f"monstre {m['id']} : IA {m['ai']!r}")
        ai_files = {p.stem.upper() for p in (ROOT / "server" / "scripts" / "ai").glob("*.groovy")}
        if m["ai"] not in ai_files | {"AGGRESSIVE", "RUNAWAY", "SUPPORT", "FIXED", "TACTICAL", "BLOCKING", "LUNATIC"}:
            errors.append(f"monstre {m['id']} : IA {m['ai']} sans script server/scripts/ai/*.groovy")
        for sid in m["spells"]:
            if sid not in spells:
                errors.append(f"monstre {m['id']} : sort {sid} absent")
    items = {i["id"]: i for i in content.get("items", [])}
    sets = {st["id"] for st in content.get("item_sets", [])}
    for it in content.get("items", []):
        for k in it.get("stats", {}):
            if k not in ITEM_STAT:
                errors.append(f"objet {it['id']} : caractéristique {k} inconnue")
        if it.get("set") and it["set"] not in sets:
            errors.append(f"objet {it['id']} : panoplie {it['set']} absente")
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
        for q in n["questions"]:
            if q["id"] in qids:
                errors.append(f"question {q['id']} en double")
            qids.add(q["id"])
            for rid, label, action in q["responses"]:
                if rids.setdefault(rid, (label, action)) != (label, action):
                    errors.append(f"réponse {rid} redéfinie différemment")
    for rid, (_, action) in rids.items():
        if action[0] == "NEXT" and action[1] not in qids:
            errors.append(f"réponse {rid} : question suivante {action[1]} absente")
        if action[0] not in ("NEXT", "LEAVE"):
            errors.append(f"réponse {rid} : action {action[0]} non gérée")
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
    if errors:
        sys.exit("ÉCHEC des assertions :\n  " + "\n  ".join(errors))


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


def island_links(maps: list[int], source_db: str) -> tuple[list[tuple[int, int, int, int]], int]:
    """Déclencheurs à ajouter [(carte, case, carte cible, case cible)] et nombre de liens d'origine gardés."""
    from dofusbot.world import GameMap
    ids = ",".join(str(m) for m in maps)
    info, gms = {}, {}
    for mid, w, h, data, x, y in db_query(source_db, f"SELECT id, width, height, mapData, MAP_X, MAP_Y FROM maps "
                                                      f"WHERE id IN ({ids})"):
        gms[int(mid)] = GameMap.parse(int(mid), int(w), int(h), data)
        info[int(mid)] = (int(x), int(y))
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
    taken = {m: set(existing[m]) for m in maps}
    kept = 0
    for m in sorted(maps):
        x, y = info[m]
        for (dx, dy), side in sorted(SIDES.items()):
            nb = by_pos.get((x + dx, y + dy))
            if nb is None:
                continue
            # lien d'origine utilisable : déclencheur vers la voisine, collé à la grande zone praticable
            if any(t == nb and any(gms[m].neighbor(c, d) in zones[m] for d in (1, 3, 5, 7))
                   for c, t in existing[m].items()):
                kept += 1
                continue
            cands = [c for c in zones[m] if c not in taken[m]]
            cell = min(cands, key=lambda c: (side_rank(gms[m], c, side, *extent[m]), c))
            taken[m].add(cell)
            departures.append((m, cell, nb, side))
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
    triggers = []
    for mid, cell, args in db_query(source_db, f"SELECT MAP_ID, CELL_ID, ARGUMENTS FROM MAP_TRIGGER WHERE ACTION = 0 "
                                               f"AND MAP_ID IN ({ids}) ORDER BY MAP_ID, CELL_ID"):
        target, tcell = (int(v) for v in args.split(",")[:2])
        if target in widths:
            triggers.append((int(mid), int(cell), target, tcell))
    triggers += list(links)
    if mirror:
        triggers = [(m, fm.mirror_cell(c, widths[m]), t, fm.mirror_cell(tc, widths[t])) for m, c, t, tc in triggers]
    # Points utiles par carte finale (passages, arrivées, départ, PNJ) : le décor bloquant ne doit pas les couper.
    spots: dict[int, set[int]] = {}
    for m, c, t, tc in triggers:
        spots.setdefault(m, set()).add(c)
        spots.setdefault(t, set()).add(tc)
    for mid, cell in [(isl["start"]["map"], isl["start"]["cell"])] + [(n["map"], n["cell"]) for n in npcs]:
        spots.setdefault(mid, set()).add(cell)
    from dofusbot.world import GameMap
    rows = []
    for mid, w, h, data, places, x, y in source:
        mid, w, h = int(mid), int(w), int(h)
        nx = ox - int(x) if mirror else int(x) - ox
        new_places = fm.mirror_places(places, w) if mirror and "|" in places else places
        free = fm.transform_map(data, w, mirror, decor, block=False)
        keep = unblock_paths(GameMap.parse(mid, w, h, free),
                             lambda k: GameMap.parse(mid, w, h, fm.transform_map(data, w, mirror, decor, keep=k)),
                             spots.get(mid, set()), set(place_cells(new_places)))
        rows.append((mid, fm.transform_map(data, w, mirror, decor, keep=keep), new_places, nx, int(y) - oy, w, h,
                     free, keep))  # [7] : sans blocage, [8] : cases dont l'objet est retiré (check_layout)
    return rows, sorted(triggers)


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
    if errors:
        sys.exit("ÉCHEC du garde-fou de décor (python3 -I scripts/gfx_bounds.py <images> pour les tailles) :\n  "
                 + "\n  ".join(errors))


def check_layout(isl: dict, content: dict, rows: list[tuple], triggers=()) -> None:
    """Cases du fichier de contenu (cartes finales) : praticables ; décor bloquant sans couper de chemin."""
    from dofusbot.world import GameMap
    gms = {r[0]: GameMap.parse(r[0], r[5], r[6], r[1]) for r in rows}
    free = {r[0]: GameMap.parse(r[0], r[5], r[6], r[7]) for r in rows}  # même carte, cases de décor non bloquées
    errors = []
    spots = [("départ", isl["start"]["map"], isl["start"]["cell"])]
    spots += [(f"PNJ {n['id']}", n["map"], n["cell"]) for n in content.get("npcs", [])]
    for m, c, t, tc in triggers:
        spots += [(f"passage {m}:{c}", m, c), (f"arrivée {m}:{c} -> {t}:{tc}", t, tc)]
    for label, mid, cell in spots:
        if cell not in gms[mid].walkable:
            errors.append(f"{label} : case {cell} non praticable sur la carte finale {mid}")
    for r in rows:
        lost = [c for c in place_cells(r[2]) if c in free[r[0]].walkable and c not in gms[r[0]].walkable]
        if lost:
            errors.append(f"carte {r[0]} : placements de combat bloqués par le décor : {lost}")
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
    if errors:
        sys.exit("ÉCHEC des assertions de l'agencement :\n  " + "\n  ".join(errors))


def build_sql(name: str, content: dict, lang_m: dict, links, layout=None) -> str:  # noqa: C901
    isl = content["island"]
    maps = ",".join(str(m) for m in isl["maps"])
    spell_ids = ",".join(str(s["id"]) for s in content["spells"])
    monster_ids = ",".join(str(m["id"]) for m in content["monsters"])
    group_ids = ",".join(str(g["id"]) for g in content["groups"])
    st = isl["start"]
    out = [
        f"-- GÉNÉRÉ par scripts/build_flavor.py depuis flavors/<jeu>/content/{name}.json : ne pas modifier à la main.",
        f"-- {isl['name']} : cartes recyclées isolées du monde Dofus, sorts, monstres, groupes. Idempotent.",
        "",
        "-- Départ, statue et point de retour de toutes les classes : sur l'île (données de jeu, pas de joueur).",
        f"UPDATE PLAYER_RACE SET MAP_ID = {st['map']}, CELL_ID = {st['cell']}, "
        f"ASTRUB_MAP_ID = {st['map']}, ASTRUB_CELL_ID = {st['cell']};",
        "",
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
    out.append("")
    out.append(f"-- Déclencheurs entre cartes de l'île : ceux d'origine + {len(links)} liens ajoutés (build_flavor.py#island_links)")
    for m, cell, nb, arrival in triggers:
        out.append(f"INSERT INTO MAP_TRIGGER (MAP_ID, CELL_ID, ACTION, ARGUMENTS, CONDITIONS) VALUES "
                   f"({m}, {cell}, 0, '{nb},{arrival}', '') ON DUPLICATE KEY UPDATE ACTION = 0, "
                   f"ARGUMENTS = '{nb},{arrival}', CONDITIONS = '';")
    out.append("")
    for sub, label in isl.get("subarea_names", {}).items():
        out.append(f"UPDATE SUBAREA SET SUBAREA_NAME = {sql(label)} WHERE SUBAREA_ID = {int(sub)};")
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
                       "COLOR1, COLOR2, COLOR3, ACCESSORIES, EXTRA_CLIP, CUSTOM_ARTWORK, NULL FROM NPC_TEMPLATE "
                       f"WHERE NPC_TEMPLATE_ID = {int(n['look_from'])};")
            out.append(f"INSERT INTO NPC (NPC_ID, NPC_TEMPLATE_ID, MAP_ID, CELL_ID, ORIENTATION, QUESTIONS) VALUES "
                       f"({n['id']}, {n['id']}, {n['map']}, {n['cell']}, {n['orientation']}, '{n['questions'][0]['id']}');")
        for q in questions:
            out.append(f"INSERT INTO NPC_QUESTION (QUESTION_ID, RESPONSE_IDS, PARAMETERS, CONDITIONS) VALUES "
                       f"({q['id']}, '{';'.join(str(r[0]) for r in q['responses'])}', '', '');")
        for rid in sorted(responses):
            action = responses[rid][2]
            out.append(f"INSERT INTO NPC_RESPONSE_ACTION (RESPONSE_ID, ACTION, ARGUMENTS) VALUES "
                       f"({rid}, '{action[0]}', '{action[1] if len(action) > 1 else ''}');")
    out += ["", "-- Monstres (un grade chacun, sprites recyclés)",
            f"DELETE FROM MONSTER_TEMPLATE WHERE MONSTER_ID IN ({monster_ids});",
            f"DELETE FROM MONSTER_REWARD WHERE MONSTER_ID IN ({monster_ids});",
            f"DELETE FROM MONSTER_REWARD_ITEM WHERE MONSTER_ID IN ({monster_ids});"]
    for m in content["monsters"]:
        gfx = int(lang_m[m["gfx_from"]]["g"])
        ch = {CHAR["pa"]: m["pa"], CHAR["pm"]: m["pm"], CHAR["dodge_pa"]: m["level"], CHAR["dodge_pm"]: m["level"]}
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
    return "\n".join(out) + "\n"


def build_as2(name: str, content: dict, lang_m: dict, lang_i: dict, rows: list[tuple]) -> str:
    isl = content["island"]
    lines = [
        "// @flag MOD_FLAVOR_TEXTS",
        f"// GÉNÉRÉ par scripts/build_flavor.py depuis content/{name}.json : ne pas modifier à la main.",
        "// Textes et données du jeu pour le client (qui les lit d'ordinaire dans data/lang) : nouveaux monstres et",
        "// sorts, zones renommées. Remplace la réponse de DofusTranslator#get*Text pour les identifiants listés.",
        "if (_global.LDDF.ft == undefined) { _global.LDDF.ft = {M: new Object(), S: new Object(), SA: new Object(), "
        "A: new Object(), I: new Object(), IS: new Object(), N: new Object(), DQ: new Object(), DR: new Object(), "
        "MAP: new Object(), MIRROR: new Object(), SUA: new Object()}; }",
    ]
    # Cartes de l'île : coordonnées propres (bandeau, carte du monde), fond retourné pour les cartes en miroir
    for mid, _data, _places, x, y, _w, _h, _free, _keep in rows:
        lines.append(f'_global.LDDF.ft.MAP["{mid}"] = [{x}, {y}];')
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
        w = it.get("weapon")
        if w:
            obj["e"] = [w["crit_bonus"], w["ap"], w["range"][0], w["range"][1], w["crit_rate"], w["fail_rate"], False, True]
        lines.append(f'_global.LDDF.ft.I["{it["id"]}"] = {as2(obj)};')
    for st in content.get("item_sets", []):
        members = [it["id"] for it in content.get("items", []) if it.get("set") == st["id"]]
        lines.append(f'_global.LDDF.ft.IS["{st["id"]}"] = {as2({"n": st["name"], "i": members})};')
    for n in content.get("npcs", []):
        lines.append(f'_global.LDDF.ft.N["{n["id"]}"] = {as2({"n": n["name"], "a": [3]})};')
        for q in n["questions"]:
            lines.append(f'_global.LDDF.ft.DQ["{q["id"]}"] = {as2(q["text"])};')
            for rid, label, _ in q["responses"]:
                lines.append(f'_global.LDDF.ft.DR["{rid}"] = {as2(label)};')
    for sub, label in isl.get("subarea_names", {}).items():
        lines.append(f'_global.LDDF.ft.SA["{int(sub)}"] = {as2(label)};')
    lines.append(f'_global.LDDF.ft.A["{int(isl["area_id"])}"] = {as2(isl["name"])};')
    lines += [
        '_global.LDDF.register("flavor-texts", function(loader)',
        "{",
        "   var T = _global.dofus.utils.DofusTranslator.prototype;",
        "   var L = _global.LDDF;",
        "   L.ftOrig = {M: T.getMonstersText, S: T.getSpellText, SA: T.getMapSubAreaText, A: T.getMapAreaText,",
        "      I: T.getItemUnicText, IS: T.getItemSetText, N: T.getNonPlayableCharactersText,",
        "      DQ: T.getDialogQuestionText, DR: T.getDialogResponseText, MAP: T.getMapText, AI: T.getMapAreaInfos,",
        "      SUA: T.getMapSuperAreaText, BUILD: _global.ank.battlefield.MapHandler.prototype.build};",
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
        "      return d != undefined ? d : _global.LDDF.ftOrig.I.apply(this, arguments);",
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


def item_icons(content: dict, lang_i: dict) -> str:
    """Icônes à copier dans le client du jeu (patch-client.sh) : « source destination » relatifs au client,
    pour les objets dont le type diffère de celui de l'objet emprunté (cf. build_as2)."""
    lines = ["# Généré par scripts/build_flavor.py : icônes d'objets copiées par scripts/patch-client.sh",
             "# (source = icône de l'objet emprunté, destination = clips/items/<type de l'objet>/<id>.swf)"]
    for it in content.get("items", []):
        src = lang_i[it["icon_from"]]
        if int(src["t"]) != it["type"]:
            lines.append(f"clips/items/{src['t']}/{src['g']}.swf clips/items/{it['type']}/{it['id']}.swf")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--flavor", default="flotte")
    ap.add_argument("--client", default=str(ROOT / "client"), help="client de référence (sprites, races)")
    ap.add_argument("--source-db", default="araknemu_clean",
                    help="base de référence pour les cartes et leurs déclencheurs (seed seul, sans calque de flavor)")
    ap.add_argument("--check", action="store_true", help="échoue si les fichiers générés ne sont pas à jour")
    args = ap.parse_args()

    fdir = ROOT / "flavors" / args.flavor
    sources = sorted((fdir / "content").glob("*.json"))
    if not sources:
        print(f"{fdir}/content : aucun contenu")
        return 0
    lang_dir = Path(args.client) / "data" / "lang" / "swf"
    lang_m = client_monsters(lang_dir)
    lang_i = client_items(lang_dir)
    outputs: dict[Path, str] = {}
    texts = []
    for src in sources:
        content = json.loads(src.read_text(encoding="utf-8"))
        check(content)
        for m in content["monsters"]:
            for ref in (m["gfx_from"], m["race_from"]):
                if ref not in lang_m:
                    sys.exit(f"ÉCHEC : monstre {m['id']} emprunte le monstre {ref} inconnu du client")
        links, kept = island_links(content["island"]["maps"], args.source_db)
        print(f"{src.name} : {kept} liens d'origine entre cartes voisines, {len(links)} ajoutés")
        layout = island_layout(content["island"], args.source_db, links, content.get("npcs", []))
        check_decor(content["island"], args.client)
        check_layout(content["island"], content, layout[0], layout[1])
        outputs[fdir / "sql" / f"100-{src.stem}.sql"] = build_sql(src.stem, content, lang_m, links, layout)
        for it in content.get("items", []):
            if it["icon_from"] not in lang_i:
                sys.exit(f"ÉCHEC : objet {it['id']} emprunte l'icône de l'objet {it['icon_from']} inconnu du client")
            src_icon = Path(args.client) / "clips" / "items" / str(lang_i[it["icon_from"]]["t"]) / \
                f"{lang_i[it['icon_from']]['g']}.swf"
            if not src_icon.exists():
                sys.exit(f"ÉCHEC : objet {it['id']} : icône {src_icon} absente du client")
        outputs[fdir / "client" / "item-icons.txt"] = item_icons(content, lang_i)
        texts.append(build_as2(src.stem, content, lang_m, lang_i, layout[0]))
    if len(texts) > 1:
        sys.exit("un seul fichier de contenu géré pour l'instant (le mod de textes n'en fusionne pas plusieurs)")
    outputs[fdir / "client" / "as2" / "70-flavor-texts.as"] = texts[0]

    stale = []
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
