"""Bot Cra : état du personnage, exploration (A* + graphe de cartes), combat, sorts, banque.

Tout est piloté par les paquets réels du serveur (formats vérifiés dans le code Araknemu, cf. net.py) :
  As<xp>,<min>,<max>|<kamas>|<pts carac>|<pts sort>|<align>|<vie>,<max>|…   (stats)
  SL<id>~<niv>~<pos>;…  /  SUK<id>~<niv>~<pos>  /  SUE                       (sorts, montée de sort)
  ASK|…|<objets id~modèle~qté~pos~effets ; hexadécimal>  /  OAKO… / OQ<id>|<qté> / OR<id>  (inventaire)
  AN<niveau>                                                                  (niveau gagné)
  GM|+…;<id>;<nom>;<type>;…  type -3 = groupe de monstres, -4 = PNJ (nom = modèle), >0 = joueur
Combat : GJK… -> GP<places>|<équipe> -> GR1 -> GS -> GTS<id>|<durée> … GTM|id;0;vie;PA;PM;cellule;;max
  GA300<sort>;<cellule> / GA001<chemin> -> GAS<id> … GA0;… … GAF<fin>|<id> -> GKK<fin> ; Gt = fin de tour ;
  GE… = fin de combat.
Banque : DC<id PNJ> -> DQ318…|259;… -> DR318|259 -> ECK5 + EL… ; EMO+<objet>|<qté> ; EV.
"""
from __future__ import annotations

import random
import time
from dataclasses import dataclass, field

from . import db, net, spells
from .flavor import ROOT, active_flavor
from .world import ALL, B64_INDEX, RESTRICTED, GameMap, World, decode_path, encode_path

CELL_DURATION = 0.25  # s / case : ordre de grandeur de la course du client (le serveur ne vérifie pas le temps)
SPRITE_MONSTER_GROUP, SPRITE_NPC = -3, -4
BANK_QUESTION, BANK_RESPONSE = 318, 259


class FightStarted(Exception):
    """Un combat a commencé (agression ou groupe touché) pendant une action d'exploration."""


@dataclass
class Fighter:
    id: int
    cell: int
    team: int
    life: int = 1
    max_life: int = 1
    ap: int = 0
    mp: int = 0
    dead: bool = False


@dataclass
class FightState:
    my_team: int | None = None
    fighters: dict[int, Fighter] = field(default_factory=dict)
    places: list[int] = field(default_factory=list)
    my_turn: bool = False
    ended: str | None = None  # paquet GE
    turns: int = 0
    casts: dict = field(default_factory=dict)
    last_cast: int = 0  # n° du dernier tour où un sort est parti


@dataclass
class Item:
    id: int
    template: int
    quantity: int
    position: int  # -1 = inventaire (non équipé)


@dataclass
class Zone:
    name: str
    subareas: set[int]
    min_level: int
    max_level: int
    maps: set[int] | None = None  # cartes explicites (jeux générés) ; sinon toutes celles des sous-zones


class FightTimeout(net.ProtocolError):
    """Combat plus long que --fight-timeout : abandonné sans quitter l'écran de combat."""


class ZoneUnreachable(net.ProtocolError):
    """La zone de chasse n'est pas atteignable depuis la carte courante (ex. réapparition après une défaite)."""


def flavor_zones(flavor: str) -> list[Zone]:
    """Une zone par île d'un jeu généré, lue dans flavors/<jeu>/content/*.json (sous-zones, cartes, niveaux)."""
    import json
    zones = []
    for f in (ROOT / "flavors" / flavor / "content").glob("*.json"):
        isl = json.loads(f.read_text(encoding="utf-8")).get("island") or {}
        lo, _, hi = str(isl.get("levels", "")).replace("-", " à ").partition(" à ")
        if not (lo.strip().isdigit() and hi.strip().isdigit() and isl.get("maps")):
            continue
        zones.append((int(isl.get("order", 99)), Zone(
            isl.get("name", f.stem), {int(k) for k in isl.get("subarea_names", {})},
            int(lo), int(hi), {int(m) for m in isl["maps"]})))
    return [z for _, z in sorted(zones, key=lambda t: t[0])]


# Tainéla à partir du niveau 40 : testé du niveau 26 au niveau 30, le bot y perdait 5 combats sur 8
# (groupes de 5 à 8 monstres de niveau ~19) ; à Astrub il gagne tous ses combats jusqu'au niveau 26.
ZONES_BY_FLAVOR = {
    "dofus": [
        Zone("Astrub (ville)", {95}, 1, 39),
        Zone("Tainéla (Berceau)", {30}, 40, 200),
    ],
    # La Deuxième Flotte : une zone par île (JSON du jeu) ; la dernière couvre jusqu'au niveau 200.
    "flotte": flavor_zones("flotte") or [Zone("Île de la Ferraille", {161}, 1, 200)],
}
ZONES_BY_FLAVOR["flotte"][-1].max_level = 200
ZONES = ZONES_BY_FLAVOR.get(active_flavor(), ZONES_BY_FLAVOR["dofus"])


class Bot:
    def __init__(self, conn: net.Connection, player_id: int, world: World, log=print, seed=None,
                 bank_ratio: float = 0.9, max_group_ratio: float = 1.5, only_maps: set[int] | None = None,
                 fight_timeout: float = 1800.0, capture: list[str] | None = None):
        self.c = conn
        self.player_id = player_id
        self.world = world
        GameMap.exploration = ALL
        self.log = log
        self.rng = random.Random(seed)
        self.bank_ratio = bank_ratio
        self.max_group_ratio = max_group_ratio
        self.fight_timeout = fight_timeout  # durée max d'un combat (s) avant abandon (FightTimeout)
        self.only_maps = only_maps  # zone imposée (tests : --maps), sinon zone selon le niveau
        self.capture = capture  # si liste : tous les paquets reçus y sont ajoutés (testeurs)
        self.as_packet = ""  # dernier paquet de stats
        # exploration
        self.map: GameMap | None = None
        self.cell: int | None = None
        self.sprites: dict[int, tuple[int, int, str]] = {}  # id -> (cellule, type, nom)
        self.group_levels: dict[int, list[int]] = {}  # groupe de monstres -> niveaux (MonsterGroupSprite)
        # personnage
        self.level = 1
        self.xp = 0
        self.kamas = 0
        self.spell_points = 0
        self.life = (1, 1)
        self.life_at = time.monotonic()
        self.pods: tuple[int, int] = (0, 1)
        self.spells: dict[int, int] = {}
        self.items: dict[int, Item] = {}
        self.spell_data = spells.load([spells.FLECHE_MAGIQUE, spells.FLECHE_ENFLAMMEE])
        # combat
        self.fight: FightState | None = None
        self.stats = {"fights": 0, "won": 0, "lost": 0, "casts": 0, "banked": 0, "maps": 0, "upgrades": 0}

    # =========================================================================================
    # Paquets -> état
    # =========================================================================================
    def on_packet(self, p: str) -> None:
        if self.capture is not None:
            self.capture.append(p)
        if p.startswith("GJK"):
            self.fight = FightState()
            return
        if self.fight is not None and self._on_fight_packet(p):
            return
        if p.startswith("GDM|"):
            self.map = self.world.map(int(p.split("|")[1]))
            self.sprites.clear()
            self.group_levels.clear()
            self.cell = None
        elif p.startswith("GM|") and self.fight is None:
            for sprite in p[3:].split("|"):
                if sprite.startswith("+"):
                    f = sprite[1:].split(";")
                    sid, cell = int(f[3]), int(f[0])
                    if sid == self.player_id:
                        self.cell = cell
                    else:
                        stype = int(f[5]) if f[5].lstrip("-").isdigit() else 0
                        self.sprites[sid] = (cell, stype, f[4])
                        if stype == SPRITE_MONSTER_GROUP and len(f) > 7:
                            self.group_levels[sid] = [int(x) for x in f[7].split(",") if x.isdigit()]
                elif sprite.startswith("-") and sprite[1:].lstrip("-").isdigit():
                    self.sprites.pop(int(sprite[1:]), None)
        elif p.startswith("GA") and self.fight is None:
            # `GA<id>;1;<sprite>;<chemin>` (notre déplacement) ou `GA;1;<groupe>;<chemin>` (groupe de monstres qui se
            # déplace tout seul : sans ce suivi le bot marchait vers l'ancienne case du groupe, cf. Yvon sur 825).
            head = p[2:].split(";")
            if len(head) >= 4 and head[1] == "1":
                sid, target = int(head[2]), decode_path(head[3])[-1][1]
                if sid == self.player_id:
                    self.cell = target
                elif sid in self.sprites:
                    _, t, n = self.sprites[sid]
                    self.sprites[sid] = (target, t, n)
            elif len(head) >= 4 and head[1] == "4" and head[3].startswith(f"{self.player_id},"):
                self.cell = int(head[3].split(",")[1])  # téléport sur la même carte (déclencheur intérieur)
        elif p.startswith("Ow"):
            weight, total = p[2:].split("|")[:2]
            self.pods = (int(weight), max(1, int(total)))
        elif p.startswith("As"):
            self.as_packet = p
            f = p[2:].split("|")
            self.xp = int(f[0].split(",")[0])
            self.kamas = int(f[1])
            self.spell_points = int(f[3])
            life, max_life = f[5].split(",")
            self.life = (int(life), int(max_life))
            self.life_at = time.monotonic()
        elif p.startswith("AN"):
            self.level = int(p[2:])
            self.log(f"  *** niveau {self.level} ***")
        elif p.startswith("ASK|"):
            f = p.split("|")
            self.level = int(f[3])
            self.items.clear()
            for raw in f[10].split(";") if len(f) > 10 else []:
                self._add_item(raw)
        elif p.startswith("OAKO"):
            self._add_item(p[4:])
        elif p.startswith("OQ"):
            iid, qty = p[2:].split("|")[:2]
            if int(iid) in self.items:
                self.items[int(iid)].quantity = int(qty)
        elif p.startswith("OR") and p[2:].isdigit():
            self.items.pop(int(p[2:]), None)
        elif p.startswith("SL"):
            self.spells = {int(e.split("~")[0]): int(e.split("~")[1]) for e in p[2:].split(";") if "~" in e}
        elif p.startswith("SUK"):
            sid, lvl = p[3:].split("~")[:2]
            self.spells[int(sid)] = int(lvl)

    def _add_item(self, raw: str) -> None:
        f = raw.split("~")
        if len(f) < 4 or not f[0]:
            return
        iid = int(f[0], 16)
        self.items[iid] = Item(iid, int(f[1], 16), int(f[2], 16), int(f[3], 16) if f[3] else -1)

    def count(self, template: int) -> int:
        """Nombre d'exemplaires d'un objet dans l'inventaire."""
        return sum(i.quantity for i in self.items.values() if i.template == template)

    def current_life(self) -> int:
        """Vie estimée : Araknemu régénère 1 PV/s hors combat (player.lifeRegeneration.base = 1000 ms)."""
        life, max_life = self.life
        return min(max_life, life + int(time.monotonic() - self.life_at))

    def wait(self, *prefixes: str, timeout: float = 5.0) -> str:
        """Attente d'exploration : lève FightStarted si un combat commence entre-temps."""
        p = self.c.wait(*prefixes, "GJK", timeout=timeout, on_packet=self.on_packet)
        if p.startswith("GJK") and "GJK" not in prefixes:
            raise FightStarted()
        return p

    def drain(self, duration: float) -> None:
        self.c.drain(duration, on_packet=self.on_packet)
        if self.fight is not None:
            raise FightStarted()

    # =========================================================================================
    # Exploration
    # =========================================================================================
    def enter_game(self) -> None:
        self.c.send("GC1")
        self.wait("GDM|", timeout=10)
        self.refresh_map()

    def refresh_map(self) -> None:
        """GI -> sprites de la carte (dont le nôtre) puis GDK."""
        self.c.send("GI")
        self.wait("GDK", timeout=10)
        if self.cell is None:
            raise net.ProtocolError("position du personnage absente des sprites (GM)")

    def occupied(self, except_ids=()) -> set[int]:
        return {cell for sid, (cell, t, _) in self.sprites.items() if sid not in except_ids and t < 0}  # un joueur (type > 0) ne bloque pas

    def move_to(self, goal: int, allow_occupied_goal: bool = False) -> bool:
        """Chemin A* vers goal, confirmation serveur (GA<id>;1;…) puis acquittement GKK<id>.
        Renvoie True si le serveur a accepté le chemin complet."""
        blocked = self.occupied()
        if allow_occupied_goal:
            blocked.discard(goal)
        steps = self.map.find_path(self.cell, goal, blocked=blocked)
        if steps is None and self.fight is None and goal not in blocked:
            # Passage étroit occupé par un groupe (11131:339, île 6) : hors combat, on traverse la case d'un groupe.
            steps = self.map.find_path(self.cell, goal)
        if steps is None:
            return False
        if not steps:
            return True
        self.c.send("GA001" + encode_path(steps))
        while True:
            p = self.wait("GA", timeout=5)
            if p.startswith("GA;0"):
                return False
            head = p[2:].split(";")
            if len(head) >= 4 and head[1] == "1" and int(head[2]) == self.player_id:
                action_id = head[0]
                break
        accepted = decode_path(head[3])[-1][1]
        time.sleep(min(len(steps) * CELL_DURATION, 3.0))
        self.c.send(f"GKK{action_id}")
        return accepted == goal

    def approach(self, target: int) -> None:
        """Marche jusqu'à la case atteignable la plus proche de `target` (4 essais)."""
        for cell in sorted(self.map.reachable(self.cell, blocked=self.occupied()),
                           key=lambda c: self.map.distance(c, target))[:4]:
            if self.move_to(cell):
                break

    def npc(self, *templates: int) -> int | None:
        """Sprite d'un PNJ de la carte, selon son modèle."""
        return next((sid for sid, (_, t, name) in self.sprites.items()
                     if t == SPRITE_NPC and name.isdigit() and int(name) in templates), None)

    def go_npc(self, *templates: int) -> int:
        """Marche jusqu'à un PNJ de la carte ; renvoie son sprite."""
        sprite = self.npc(*templates)
        if sprite is None:
            raise net.ProtocolError(f"PNJ {sorted(templates)} absent des sprites de la carte {self.map.id}")
        self.approach(self.sprites[sprite][0])
        return sprite

    def take_trigger(self, trig) -> bool:
        """Marche jusqu'à un déclencheur et attend la nouvelle carte (GDM) puis ses sprites."""
        old = self.map.id
        if trig.cell == self.cell:
            # Déjà sur le déclencheur (case d'arrivée) : le téléport ne part qu'en fin de déplacement.
            step_off = next((c for c, n in self.map.reachable(self.cell, blocked=self.occupied()).items()
                             if n == 1), None)
            if step_off is None or not self.move_to(step_off):
                return False
        if not self.move_to(trig.cell):
            return False
        try:
            self.wait("GDM|", timeout=5)
        except net.ProtocolError:
            return False
        self.refresh_map()
        self.stats["maps"] += 1
        return self.map.id != old

    def travel(self, goals: set[int], max_hops: int = 200) -> bool:
        """Voyage jusqu'à une des cartes `goals` (route recalculée après chaque carte)."""
        hops, failures = 0, 0
        banned: set[tuple[int, int]] = set()
        while self.map.id not in goals and hops < max_hops and failures < 6:
            banned |= {(self.map.id, c) for c in self.occupied() if c in self.map.triggers}
            route = self.world.route(self.map.id, self.cell, goals, banned)
            if not route:
                self.log(f"  aucune route depuis {self.map.id} (case {self.cell})")
                time.sleep(1)   # l'appelant réessaie : sans pause, 10 Go de journal en 30 min
                return False
            trig = route[0]
            if self.take_trigger(trig):
                hops += 1
                continue
            failures += 1
            self.drain(1.0)
            if not self.take_trigger(trig):  # refus répété : on contourne ce déclencheur
                self.log(f"  déclencheur {self.map.id}:{trig.cell} -> {trig.map} refusé, contournement")
                banned.add((self.map.id, trig.cell))
            else:
                hops += 1
        return self.map.id in goals

    # =========================================================================================
    # Objectifs : zone, sorts, banque
    # =========================================================================================
    def zone(self) -> Zone:
        fitting = [z for z in ZONES if z.min_level <= self.level <= z.max_level] or ZONES[-1:]
        # préfère la zone qui contient la carte courante (îles isolées : on ne peut pas changer d'île à pied)
        here = [z for z in fitting if z.maps and self.map is not None and self.map.id in z.maps]
        return (here or fitting)[0]

    def upgrade_spells(self) -> None:
        """Flèche Magique jusqu'au niveau 5, puis Flèche Enflammée (priorité stricte : on garde les points)."""
        for sid in (spells.FLECHE_MAGIQUE, spells.FLECHE_ENFLAMMEE):
            while True:
                lvl = self.spells.get(sid)
                if lvl is None or lvl >= spells.MAX_UPGRADE_LEVEL:
                    break
                nxt = self.spell_data[sid][lvl]
                if nxt is None or self.spell_points < lvl or self.level < nxt.min_player_level:
                    return
                self.c.send(f"SB{sid}")
                p = self.c.wait("SUK", "SUE", timeout=5, on_packet=self.on_packet)
                if p.startswith("SUE"):
                    return
                self.spell_points -= lvl
                self.stats["upgrades"] += 1
                self.log(f"  sort {sid} -> niveau {self.spells[sid]}")

    def needs_bank(self) -> bool:
        return self.pods[0] >= self.bank_ratio * self.pods[1] and any(i.position == -1 for i in self.items.values())

    def bank_maps(self) -> dict[int, set[int]]:
        rows = db.query(
            "SELECT n.MAP_ID, n.NPC_TEMPLATE_ID FROM NPC n WHERE FIND_IN_SET('318', REPLACE(n.QUESTIONS, ';', ','))")
        out: dict[int, set[int]] = {}
        for mid, tpl in rows:
            if int(mid) in self.world.raw:
                out.setdefault(int(mid), set()).add(int(tpl))
        return out

    def go_bank(self) -> bool:
        """Va au banquier le plus proche (en nombre de cartes), dépose tout l'inventaire non équipé."""
        bankers = self.bank_maps()
        route = self.world.route(self.map.id, self.cell, set(bankers))
        if route is None:
            self.log("  aucune banque atteignable")
            return False
        self.log(f"  inventaire {self.pods[0]}/{self.pods[1]} pods -> banque ({len(route)} cartes)")
        if not self.travel(set(bankers)):
            return False
        if self.npc(*bankers[self.map.id]) is None:
            self.log(f"  banquier absent des sprites de la carte {self.map.id}")
            return False
        npc = self.go_npc(*bankers[self.map.id])
        self.c.send(f"DC{npc}")
        q = self.wait("DQ", "DCE", "BN", timeout=5)
        if not q.startswith(f"DQ{BANK_QUESTION}"):
            self.log(f"  dialogue banquier inattendu : {q}")
            self.c.send("DV")
            return False
        self.c.send(f"DR{BANK_QUESTION}|{BANK_RESPONSE}")
        try:  # le serveur ferme le dialogue (DV, cf. correctif OpenBank) puis ouvre l'échange (ECK5)
            p = self.wait("ECK", timeout=5)
        except net.ProtocolError:
            p = "aucun ECK"
        if not p.startswith("ECK5"):
            self.log(f"  banque non ouverte ({p}) : kamas {self.kamas}")
            self.c.send("DV")
            self.drain(0.5)
            return False
        before = self.pods[0]
        for item in [i for i in self.items.values() if i.position == -1]:
            self.c.send(f"EMO+{item.id}|{item.quantity}")
            self.drain(0.15)
            self.stats["banked"] += 1
        self.c.send("EV")
        self.drain(0.5)
        self.log(f"  dépôt banque : pods {before} -> {self.pods[0]}")
        return self.pods[0] < before

    # =========================================================================================
    # Combat
    # =========================================================================================
    def _on_fight_packet(self, p: str) -> bool:
        """Met à jour l'état du combat. True = paquet consommé (pas de traitement exploration)."""
        f = self.fight
        if p.startswith("GP"):
            parts = p[2:].split("|")
            f.my_team = int(parts[-1])
            mine = parts[f.my_team] if f.my_team < len(parts) - 1 else ""
            f.places = [((B64_INDEX[mine[i]] & 15) << 6) + B64_INDEX[mine[i + 1]] for i in range(0, len(mine) - 1, 2)]
            return True
        if p.startswith("GM|"):
            for sprite in p[3:].split("|"):
                if sprite.startswith("+"):
                    fl = sprite[1:].split(";")
                    team = int(next(x for x in reversed(fl) if x != ""))
                    fid = int(fl[3])
                    fighter = f.fighters.get(fid) or Fighter(fid, int(fl[0]), team)
                    fighter.cell, fighter.team = int(fl[0]), team
                    f.fighters[fid] = fighter
                    if fid == self.player_id:
                        f.my_team = team
                elif sprite.startswith("-") and sprite[1:].lstrip("-").isdigit():
                    f.fighters.pop(int(sprite[1:]), None)
            return True
        if p.startswith("GIC|"):
            for e in p[4:].split("|"):
                fid, cell = e.split(";")[:2]
                if int(fid) in f.fighters:
                    f.fighters[int(fid)].cell = int(cell)
            return True
        if p.startswith("GTM|"):
            for e in p[4:].split("|"):
                v = e.split(";")
                fid = int(v[0])
                if fid not in f.fighters:
                    continue
                ft = f.fighters[fid]
                if v[1] == "1":
                    ft.dead = True
                    continue
                ft.life, ft.ap, ft.mp = int(v[2]), int(v[3]), int(v[4])
                if v[5] not in ("", "-1"):
                    ft.cell = int(v[5])
                if len(v) > 7 and v[7]:
                    ft.max_life = int(v[7])
            return True
        if p.startswith("GTS"):
            f.my_turn = int(p[3:].split("|")[0]) == self.player_id
            return True
        if p.startswith("GTR"):  # fight.turn.clientReadyTimeout : « tour affiché », comme le client (turnOk)
            self.c.send("GT")
            return True
        if p.startswith("GA") and not p.startswith(("GAS", "GAF")):
            head = p[2:].split(";")
            if len(head) >= 4 and head[1] == "1":  # déplacement d'un combattant
                fid = int(head[2])
                if fid in f.fighters:
                    f.fighters[fid].cell = decode_path(head[3])[-1][1]
            elif len(head) >= 4 and head[1] in ("4", "5"):  # téléport / glissade (poussée, attirance)
                tid, _, cell = head[3].partition(",")
                if tid.lstrip("-").isdigit() and int(tid) in f.fighters and cell.isdigit():
                    f.fighters[int(tid)].cell = int(cell)
            elif len(head) >= 4 and head[1] == "103":  # mort
                fid = int(head[3].split(",")[0])
                if fid in f.fighters:
                    f.fighters[fid].dead = True
            elif len(head) >= 4 and head[1] in ("100", "108", "110"):  # vie -x / +x
                tid, delta = head[3].split(",")[:2]
                if tid.lstrip("-").isdigit() and int(tid) in f.fighters and delta.lstrip("-").isdigit():
                    ft = f.fighters[int(tid)]
                    ft.life += int(delta)
            return False
        if p.startswith("Gd"):  # défis : Gd<id>;… = donné, GdOK<id> = réussi, GdKO<id> = raté
            self.log(f"  défi {p[2:]}")
        if p.startswith("GE"):
            f.ended = p
        return False

    def me(self) -> Fighter:
        return self.fight.fighters[self.player_id]

    def enemies(self) -> list[Fighter]:
        f = self.fight
        return [x for x in f.fighters.values() if x.team != f.my_team and not x.dead]

    def castable_spells(self) -> list[int]:
        """Flèche Enflammée d'abord (si apprise selon la règle de niveau), sinon Flèche Magique."""
        out = []
        sid = spells.FLECHE_ENFLAMMEE
        if sid in self.spells:
            lvl = self.spell_data[sid][self.spells[sid] - 1]
            if lvl and self.level >= self.spell_data[sid][0].min_player_level:
                out.append(sid)
        if spells.FLECHE_MAGIQUE in self.spells:
            out.append(spells.FLECHE_MAGIQUE)
        return out

    def can_cast(self, sid: int, origin: int, target: Fighter, ap: int) -> bool:
        lvl = self.spell_data[sid][self.spells[sid] - 1]
        if lvl is None or ap < lvl.ap:
            return False
        if lvl.per_turn and self.fight.casts.get(sid, 0) >= lvl.per_turn:
            return False
        if lvl.per_target and self.fight.casts.get((sid, target.id), 0) >= lvl.per_target:
            return False
        d = self.map.distance(origin, target.cell)
        if not lvl.range_min <= d <= lvl.range_max:
            return False
        if lvl.line_only and not self.map.aligned(origin, target.cell):
            return False
        if lvl.line_of_sight:
            blockers = {x.cell for x in self.fight.fighters.values() if not x.dead} - {origin, target.cell}
            if not self.map.line_of_sight(origin, target.cell, blockers):
                return False
        return True

    def fight_action(self, packet: str) -> bool:
        """Envoie une action de combat ; attend GAF<fin>|<moi> (accepté) ou GA;0 (refus), acquitte (GKK)."""
        self.c.send(packet)
        while True:
            try:
                p = self.c.wait("GAF", "GA;0", "GE", timeout=8, on_packet=self.on_packet)
            except net.ProtocolError as e:
                if "fermée" in str(e):
                    raise
                self.log(f"  pas de fin d'action pour {packet} : on passe")
                return False
            if p.startswith("GA;0"):
                return False
            if p.startswith("GE"):
                return True
            end, _, fid = p[3:].partition("|")
            if fid == str(self.player_id):
                if end == "2":
                    time.sleep(0.4)
                self.c.send(f"GKK{end}")
                return True

    def play_turn(self) -> None:
        f = self.fight
        f.casts = {}
        f.turns += 1
        refused: set[tuple[int, int, int]] = set()
        moved = False
        for _ in range(8):
            me = self.me()
            enemies = sorted(self.enemies(), key=lambda e: self.map.distance(me.cell, e.cell))
            if not enemies or f.ended:
                return
            acted = False
            for sid in self.castable_spells():
                for e in enemies:
                    if (sid, me.cell, e.cell) in refused or not self.can_cast(sid, me.cell, e, me.ap):
                        continue
                    if self.fight_action(f"GA300{sid};{e.cell}"):
                        me.ap -= self.spell_data[sid][self.spells[sid] - 1].ap
                        f.casts[sid] = f.casts.get(sid, 0) + 1
                        f.casts[(sid, e.id)] = f.casts.get((sid, e.id), 0) + 1
                        self.stats["casts"] += 1
                        f.last_cast = f.turns
                        acted = True
                    else:
                        refused.add((sid, me.cell, e.cell))
                    break
                if acted:
                    break
            if acted:
                continue
            if moved or me.mp <= 0:
                return
            # Se placer : case atteignable avec les PM d'où un sort passe, sinon se rapprocher.
            blocked = {x.cell for x in f.fighters.values() if not x.dead and x.id != me.id}
            reach = self.map.reachable(me.cell, blocked=blocked, max_steps=me.mp, directions=RESTRICTED)
            best = None
            for cell, _ in sorted(reach.items(), key=lambda kv: kv[1]):
                if any((s, cell, e.cell) not in refused and self.can_cast(s, cell, e, me.ap)
                       for s in self.castable_spells() for e in enemies):
                    best = cell
                    break
            if best is None and (f.turns - f.last_cast) % 8 > 4:
                return  # attendre sur place : un monstre et le bot peuvent tourner en phase autour d'un obstacle
            if best is None:
                best = min(reach, key=lambda c: (self.map.distance(c, enemies[0].cell), reach[c]))
            moved = True
            if best == me.cell:
                return
            path = self.map.find_path(me.cell, best, blocked=blocked, directions=RESTRICTED)
            if path and self.fight_action("GA001" + encode_path(path)):
                me.mp -= len(path)
                me.cell = best

    def run_fight(self) -> bool:
        """Joue un combat jusqu'à GE. Renvoie True si gagné."""
        f = self.fight
        self.stats["fights"] += 1
        self.c.drain(0.5, on_packet=self.on_packet)
        if not f.ended:
            self.c.send("GR1")
        deadline = time.monotonic() + self.fight_timeout
        while not f.ended and time.monotonic() < deadline:
            try:
                p = self.c.wait("GTS", "GE", timeout=60, on_packet=self.on_packet)
            except net.ProtocolError:
                continue
            if p.startswith("GE"):
                break
            if f.my_turn:
                time.sleep(0.3)
                self.play_turn()
                if not f.ended:
                    self.c.send("Gt")
                f.my_turn = False
        if not f.ended:
            # pas de GE : on n'envoie PAS GC1 (le combat continue côté serveur), l'appelant décide
            raise FightTimeout(f"combat non terminé après {self.fight_timeout:.0f} s, abandon sans GC1")
        me = f.fighters.get(self.player_id)
        won = f.ended is not None and me is not None and not me.dead and not self.enemies()
        self.stats["won" if won else "lost"] += 1
        self.log(f"  combat {'gagné' if won else 'perdu'} en {f.turns} tour(s), "
                 f"{sum(1 for x in f.fighters.values() if x.team != f.my_team)} adversaire(s)")
        self.fight = None
        # Retour en exploration : comme le client après l'écran de fin de combat.
        self.c.drain(1.0, on_packet=self.on_packet)
        self.enter_game()
        return won

    # =========================================================================================
    # Boucle principale
    # =========================================================================================
    def attack_group(self) -> None:
        """Marche sur un groupe à la portée du bot ; lève FightStarted si le combat démarre."""
        # Groupe « à la portée » du bot : somme des niveaux <= max_group_ratio x son niveau.
        groups = [(sid, cell) for sid, (cell, t, _) in self.sprites.items() if t == SPRITE_MONSTER_GROUP
                  and sum(self.group_levels.get(sid, [0])) <= self.max_group_ratio * self.level]
        if not groups:
            return
        reach = self.map.reachable(self.cell, blocked=self.occupied(except_ids=[g[0] for g in groups]))
        groups = [g for g in groups if g[1] in reach]
        if not groups:
            return
        _, cell = min(groups, key=lambda g: reach[g[1]])
        self.move_to(cell, allow_occupied_goal=True)
        self.drain(1.5)

    def step(self) -> None:
        """Une décision : sorts > banque > zone > repos > combat > carte suivante de la zone."""
        self.upgrade_spells()
        if self.needs_bank():
            self.go_bank()
            return
        zone = self.zone()
        zone_maps = self.only_maps or zone.maps or self.world.maps_in_subareas(zone.subareas)
        if self.map.id not in zone_maps:
            self.log(f"  niveau {self.level} : direction {zone.name}")
            if not self.travel(zone_maps):
                raise ZoneUnreachable(
                    f"{zone.name} inatteignable depuis la carte {self.map.id} (niveau {self.level}) : zone hors du "
                    "graphe de cartes, par exemple réapparition après une défaite sur un autre point de retour")
            return
        life, max_life = self.current_life(), self.life[1]
        if life < 0.7 * max_life:
            wait = min(60, int(max_life - life) + 1)
            self.log(f"  repos {wait} s (vie {life}/{max_life})")
            self.drain(wait)
            return
        self.attack_group()
        # Pas de groupe atteignable ici : carte voisine dans la zone, au hasard.
        exits = [t for t in self.world.exits(self.map.id, self.cell) if t.map in zone_maps]
        if exits:
            self.take_trigger(self.rng.choice(exits))
        else:
            self.travel(zone_maps - {self.map.id})

    def guarded_step(self) -> None:
        try:
            if self.fight is not None:
                raise FightStarted()
            self.step()
        except FightStarted:
            self.run_fight()
