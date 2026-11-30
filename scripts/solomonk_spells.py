#!/usr/bin/env python3
"""Récupère les sorts d'une classe depuis solomonk.fr (Dofus Rétro 1.29) : « curl-er » des sorts.

Usage :
    python3 -I scripts/solomonk_spells.py                       # Crâ (classe 9) -> data/solomonk/cra-spells.json (+ .csv)
    python3 -I scripts/solomonk_spells.py --class-id 9 --slug cra
    python3 -I scripts/solomonk_spells.py --out /chemin/sortie.json --delay 0.5

Fonctionnement (pas de HTML à fouiller niveau par niveau, le site charge tout en AJAX) :
  1. GET /fr/classe/<id>/<slug>                       -> liste des sorts (data-spellid, nom)
  2. GET /ajax/get_spell_infos.php?lang=fr&ID=<sort>  -> JSON : nom, description, url, 6 niveaux
     (l'en-tête X-Requested-With: XMLHttpRequest + Referer est obligatoire, sinon « Restricted access »)
  3. GET /assets/fr/effects.js | states.js            -> libellés des effets et des états
  4. GET /ajax/get_monster_infos.php                  -> nom des monstres invoqués (effet 181)

Format d'un niveau renvoyé par le site (indices du JSON, tirés du JS de la page) :
  0 effets normaux, 1 effets critiques, 2 PA, 3-4 portée min/max, 5 coup critique (1/N), 6 échec critique (1/N),
  7 lancer en ligne, 8 ligne de vue, 9 cellules libres, 10 portée modifiable, 12 lancers/tour,
  13 lancers/tour/joueur, 14 tours entre deux lancers, 15 zones d'effet (2 lettres par effet),
  16 états requis, 17 états interdits, 18 niveau requis, 19 l'échec critique termine le tour.
  Un effet = [id, param1, param2, param3, durée, chance %, ...].

Sortie : un JSON complet (valeurs brutes + texte lisible) et un CSV à plat (une ligne par sort et par niveau).
Stdlib uniquement.
"""
import argparse
import csv
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE = "https://www.solomonk.fr"
UA = "Mozilla/5.0 (compatible; ldf-spell-fetch/1.0)"
ROOT = Path(__file__).resolve().parent.parent

AREA_SIZES = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXY"  # index = taille (tiré du JS du site)
AREA_SHAPES = {
    "C": "cercle", "X": "croix", "L": "ligne", "P": "point", "O": "anneau", "T": "ligne perpendiculaire",
    "G": "carré", "R": "rectangle", "Q": "carré (bord)", "U": "demi-cercle", "A": "toutes les cases", "a": "toutes les cases",
}
ELEMENTS = {"W": "eau", "E": "terre", "A": "air", "F": "feu", "N": "neutre"}


def http_get(url, ajax=False, referer=None, retries=3):
    headers = {"User-Agent": UA}
    if ajax:
        headers["X-Requested-With"] = "XMLHttpRequest"
        headers["Referer"] = referer or BASE + "/"
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8")
        except (urllib.error.URLError, TimeoutError) as e:
            last = e
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"échec GET {url} : {last}")


def parse_js_table(js, var, key_pattern):
    """Lit `e[12] = {d:"…",o:"+",e:"F"};` -> {12: {"d": "…", "o": "+", "e": "F"}}."""
    out = {}
    for m in re.finditer(var + r"\[(\d+)\]\s*=\s*\{(.*?)\};", js):
        body = m.group(2)
        entry = {}
        for km in re.finditer(r'(\w+):("(?:[^"\\]|\\.)*"|[^,}]+)', body):
            k, v = km.group(1), km.group(2)
            if v.startswith('"'):
                v = v[1:-1].replace("\\'", "'").replace('\\"', '"')
            entry[k] = v
        out[int(m.group(1))] = entry
    return out


class Solomonk:
    def __init__(self, delay, referer):
        self.delay = delay
        self.referer = referer
        self.effects = parse_js_table(http_get(BASE + "/assets/fr/effects.js"), "e", None)
        self.states = parse_js_table(http_get(BASE + "/assets/fr/states.js"), "s", None)
        self.monsters = {}

    def ajax_json(self, script, **params):
        url = f"{BASE}/ajax/{script}?" + urllib.parse.urlencode(params)
        time.sleep(self.delay)
        txt = http_get(url, ajax=True, referer=self.referer)
        try:
            return json.loads(txt)
        except json.JSONDecodeError:
            raise RuntimeError(f"réponse non JSON pour {url} : {txt[:120]!r}")

    def monster_name(self, mid):
        if mid not in self.monsters:
            try:
                self.monsters[mid] = self.ajax_json("get_monster_infos.php", lang="fr", NAME="true", URL="true", ID=mid).get("name")
            except RuntimeError:
                self.monsters[mid] = None
        return self.monsters[mid]

    def state_names(self, ids):
        return [self.states.get(i, {}).get("n", f"état {i}") for i in ids]

    def describe_effect(self, e):
        """Reproduit le texte affiché par le site pour un effet [id, p1, p2, p3, durée, chance, …]."""
        eid, p1, p2, p3, dur, chance = (list(e) + [None] * 6)[:6]
        eff = self.effects.get(eid, {"d": f"effet {eid}"})
        d = eff["d"]
        if "}#2" in d:
            if p2 and p2 > 0:
                d = re.sub(r"#1\{~1~2\sà\s-?\}#2", f"{p1} à {p2}", d)
            else:
                d = re.sub(r"#1\{~1~2\sà\s-?\}#2", "" if p1 is None else str(p1), d)
        else:
            if p1 and p1 > 0:
                if eid == 181:
                    name = self.monster_name(p1) or f"monstre {p1}"
                    d = d.replace("#1", f"{name} (Niv. {p2})")
                else:
                    d = d.replace("#1", str(p1))
            if p2:
                d = d.replace("#2", str(p2))
        if p3 and p3 > 0:
            if eid in (950, 951, 952):
                d = d.replace("#3", self.state_names([p3])[0])
            else:
                d = d.replace("#3", str(p3))
        if dur and dur > 0:
            d += f" ({dur} tour{'s' if dur > 1 else ''})"
        elif dur == -1:
            d += " (∞)"
        if chance and chance > 0:
            d = f"Dans {chance}% des cas : {d}"
        return d

    def describe_area(self, code):
        if code == "Pa":
            return {"code": code, "forme": "aucune", "taille": 0}
        return {"code": code, "forme": AREA_SHAPES.get(code[0], code[0]), "taille": AREA_SIZES.index(code[1]) if code[1] in AREA_SIZES else None}

    def effect_dict(self, e, area):
        eff = self.effects.get(e[0], {})
        return {
            "id": e[0],
            "params": e[1:],
            "texte": self.describe_effect(e),
            "element": ELEMENTS.get(eff.get("e")),
            "zone": self.describe_area(area) if area else None,
        }

    def level_dict(self, raw, n):
        infos = json.loads(raw) if isinstance(raw, str) else raw
        areas = re.findall(r".{2}", infos[15]) if infos[15] else []
        normal = [self.effect_dict(e, areas[i] if i < len(areas) else None) for i, e in enumerate(infos[0] or [])]
        # le site indexe les zones par position (current_areas[i]) pour les effets normaux comme critiques ;
        # infos[1] vaut null pour un sort sans coup critique
        crit = [self.effect_dict(e, areas[i] if i < len(areas) else None) for i, e in enumerate(infos[1] or [])]
        return {
            "niveau": n,
            "niveau_requis": infos[18],
            "pa": infos[2],
            "portee_min": infos[3],
            "portee_max": infos[4],
            "coup_critique": infos[5] or None,       # 1/N, None = pas de critique
            "echec_critique": infos[6] or None,
            "lancer_en_ligne": bool(infos[7]),
            "ligne_de_vue": bool(infos[8]),
            "cellules_libres": bool(infos[9]),
            "portee_modifiable": bool(infos[10]),
            "lancers_par_tour": infos[12] or None,
            "lancers_par_tour_par_joueur": infos[13] or None,
            "tours_entre_deux_lancers": infos[14] or None,
            "etats_requis": self.state_names(infos[16]),
            "etats_interdits": self.state_names(infos[17]),
            "echec_critique_finit_le_tour": bool(infos[19]),
            "effets": normal,
            "effets_critiques": crit,
            "id_niveau_interne": infos[20] if len(infos) > 20 else None,
            "brut": infos,
        }

    def fetch_spell(self, spell_id):
        data = self.ajax_json("get_spell_infos.php", lang="fr", ID=spell_id)
        levels = [self.level_dict(raw, i + 1) for i, raw in enumerate(data["levels"]) if raw]
        spell = {
            "id": spell_id,
            "nom": re.sub(r"\s*#\d+$", "", data["name"]),
            "description": data.get("description"),
            "url": data.get("url"),
            "niveaux": levels,
        }
        # glyphes (401) et pièges (400) : le paramètre 1 est l'id d'un sort « secondaire » avec ses propres niveaux
        specials = {}
        for lv in levels:
            for e in lv["effets"] + lv["effets_critiques"]:
                if e["id"] in (400, 401) and e["params"][0]:
                    specials[e["params"][0]] = e["id"]
        if specials:
            spell["sorts_speciaux"] = []
            for sid, kind in specials.items():
                sp = self.ajax_json("get_spell_infos.php", lang="fr", ONLY_LEVELS="true", ID=sid)
                spell["sorts_speciaux"].append({
                    "id": sid,
                    "type": "piège" if kind == 400 else "glyphe",
                    "niveaux": [self.level_dict(raw, i + 1) for i, raw in enumerate(sp) if raw],
                })
        return spell


def list_class_spells(page_html):
    spells, seen = [], set()
    for m in re.finditer(r'data-spellid="(\d+)".*?font-weight-bold">(.*?)</div>', page_html, re.S):
        sid = int(m.group(1))
        if sid not in seen:
            seen.add(sid)
            spells.append((sid, re.sub(r"\s*#\d+$", "", m.group(2).strip())))
    return spells


def write_csv(path, spells):
    cols = ["sort_id", "sort", "niveau", "niveau_requis", "pa", "portee_min", "portee_max", "coup_critique", "echec_critique",
            "lancer_en_ligne", "ligne_de_vue", "cellules_libres", "portee_modifiable", "lancers_par_tour",
            "lancers_par_tour_par_joueur", "tours_entre_deux_lancers", "etats_requis", "etats_interdits",
            "echec_critique_finit_le_tour", "effets", "zones", "effets_critiques"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for s in spells:
            for lv in s["niveaux"]:
                w.writerow([
                    s["id"], s["nom"], lv["niveau"], lv["niveau_requis"], lv["pa"], lv["portee_min"], lv["portee_max"],
                    lv["coup_critique"] or "", lv["echec_critique"] or "",
                    int(lv["lancer_en_ligne"]), int(lv["ligne_de_vue"]), int(lv["cellules_libres"]), int(lv["portee_modifiable"]),
                    lv["lancers_par_tour"] or "", lv["lancers_par_tour_par_joueur"] or "", lv["tours_entre_deux_lancers"] or "",
                    ", ".join(lv["etats_requis"]), ", ".join(lv["etats_interdits"]), int(lv["echec_critique_finit_le_tour"]),
                    " | ".join(e["texte"] for e in lv["effets"]),
                    " | ".join(f'{e["zone"]["forme"]} {e["zone"]["taille"]}' for e in lv["effets"] if e["zone"] and e["zone"]["forme"] != "aucune"),
                    " | ".join(e["texte"] for e in lv["effets_critiques"]),
                ])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--class-id", type=int, default=9, help="id de classe solomonk (9 = Crâ)")
    ap.add_argument("--slug", default="cra")
    ap.add_argument("--out", help="JSON de sortie (défaut : data/solomonk/<slug>-spells.json)")
    ap.add_argument("--delay", type=float, default=0.3, help="pause entre deux requêtes (s)")
    args = ap.parse_args()

    out = Path(args.out) if args.out else ROOT / "data" / "solomonk" / f"{args.slug}-spells.json"
    out.parent.mkdir(parents=True, exist_ok=True)

    page_url = f"{BASE}/fr/classe/{args.class_id}/{args.slug}"
    page = http_get(page_url)
    listing = list_class_spells(page)
    if not listing:
        sys.exit(f"Aucun sort trouvé sur {page_url} (structure de la page changée ?)")
    print(f"{len(listing)} sorts trouvés sur {page_url}")

    sk = Solomonk(args.delay, page_url)
    spells = []
    for sid, name in listing:
        spell = sk.fetch_spell(sid)
        print(f"  #{sid:<4} {spell['nom']:<28} {len(spell['niveaux'])} niveaux")
        spells.append(spell)

    out.write_text(json.dumps({"source": page_url, "classe_id": args.class_id, "sorts": spells}, ensure_ascii=False, indent=2), encoding="utf-8")
    csv_path = out.with_suffix(".csv")
    write_csv(csv_path, spells)
    print(f"-> {out}\n-> {csv_path}")


if __name__ == "__main__":
    main()
