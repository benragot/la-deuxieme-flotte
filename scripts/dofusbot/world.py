"""Cartes, cellules, chemins et graphe du monde, reproduisant ArakneUtils (fr.arakne.utils.maps) :

- cellule praticable : `active && movement > 1` (CellMovement#walkable ; movement 1 = objet interactif) ;
  ligne de vue : bit 0 du 1er caractère de la cellule (CellData#lineOfSight) ;
- coordonnées isométriques : CellCoordinate (cf. MapInfo.coords du convertisseur) ;
- directions a..h = EAST, SOUTH_EAST, SOUTH, SOUTH_WEST, WEST, NORTH_WEST, NORTH, NORTH_EAST,
  incréments (largeur w) : +1, +w, +2w-1, +w-1, -1, -w, -(2w-1), -(w-1) (Direction#nextCellIncrement) ;
- hors combat un joueur se déplace dans les 8 directions (droit ALLOW_MOVE_ALL_DIRECTION, donné à tous) ; en
  combat, seulement dans les directions « restreintes » (ordinal impair : b, d, f, h) ;
- chemin envoyé dans GA001 : suite de triplets `<dir><cellule sur 2 car. base64>` ; le serveur
  (Decoder#decode) part de la cellule actuelle et avance en ligne droite dans `dir` jusqu'à chaque cellule ;
- changements de carte : table MAP_TRIGGER (ACTION 0 = téléport `carte,cellule`), y compris les bords de carte.
"""
from __future__ import annotations

import heapq
from collections import deque
from dataclasses import dataclass, field
from typing import ClassVar

from . import db

B64 = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_"
B64_INDEX = {c: i for i, c in enumerate(B64)}
DIRECTIONS = "abcdefgh"
RESTRICTED = (1, 3, 5, 7)  # SOUTH_EAST, SOUTH_WEST, NORTH_WEST, NORTH_EAST
ALL = (1, 3, 5, 7, 0, 2, 4, 6)  # hors combat, un joueur se déplace aussi en diagonale (ALLOW_MOVE_ALL_DIRECTION)


def increment(direction: int, width: int) -> int:
    return (1, width, 2 * width - 1, width - 1, -1, -width, -(2 * width - 1), -(width - 1))[direction]


def encode_cell(cell: int) -> str:
    return B64[(cell >> 6) & 15] + B64[cell & 63]


def decode_cell(code: str) -> int:
    return ((B64_INDEX[code[0]] & 15) << 6) + B64_INDEX[code[1]]


def decode_path(path: str) -> list[tuple[int, int]]:
    """Triplets -> [(direction, cellule)] tels qu'envoyés (sans expansion)."""
    return [(DIRECTIONS.index(path[i]), decode_cell(path[i + 1:i + 3])) for i in range(0, len(path) - 2, 3)]


@dataclass
class Trigger:
    cell: int
    map: int
    target_cell: int


@dataclass
class GameMap:
    id: int
    width: int
    height: int
    cells: int
    walkable: set[int]
    sight: set[int]  # cellules qui laissent passer la ligne de vue
    triggers: dict[int, Trigger] = field(default_factory=dict)
    subarea: int = -1
    area: int = -1
    # Directions d'un déplacement hors combat : Bot passe à ALL ; build_flavor.py garde les 4, plus prudentes.
    exploration: ClassVar[tuple[int, ...]] = RESTRICTED

    @classmethod
    def parse(cls, map_id: int, width: int, height: int, data: str) -> "GameMap":
        walkable, sight = set(), set()
        for idx in range(len(data) // 10):
            d = [B64_INDEX[c] for c in data[idx * 10: idx * 10 + 3]]
            # CellMovement#walkable : ordinal > 1 (1 = NOT_WALKABLE_INTERACTIVE)
            if (d[0] & 32) >> 5 and (d[2] & 56) >> 3 > 1:
                walkable.add(idx)
            if d[0] & 1:
                sight.add(idx)
        return cls(map_id, width, height, len(data) // 10, walkable, sight)

    @classmethod
    def load(cls, map_id: int) -> "GameMap":
        """Charge une seule carte (sans passer par World)."""
        rows = db.query(f"SELECT width, height, mapData FROM maps WHERE id = {int(map_id)}")
        if not rows:
            raise LookupError(f"carte {map_id} absente de la base")
        m = cls.parse(map_id, int(rows[0][0]), int(rows[0][1]), rows[0][2])
        for cell, args in db.query(f"SELECT CELL_ID, ARGUMENTS FROM MAP_TRIGGER WHERE MAP_ID = {int(map_id)}"):
            tmap, tcell = args.split(",")[:2]
            m.triggers[int(cell)] = Trigger(int(cell), int(tmap), int(tcell))
        return m

    # ---- géométrie ----------------------------------------------------------------------------
    def coords(self, cell: int) -> tuple[int, int]:
        w = self.width
        line = cell // (w * 2 - 1)
        column = cell - line * (w * 2 - 1)
        y = line - column % w
        x = (cell - (w - 1) * y) // w
        return x, y

    def cell_at(self, x: int, y: int) -> int | None:
        cell = x * self.width + y * (self.width - 1)
        if 0 <= cell < self.cells and self.coords(cell) == (x, y):
            return cell
        return None

    def distance(self, a: int, b: int) -> int:
        (ax, ay), (bx, by) = self.coords(a), self.coords(b)
        return abs(ax - bx) + abs(ay - by)

    def aligned(self, a: int, b: int) -> bool:
        (ax, ay), (bx, by) = self.coords(a), self.coords(b)
        return ax == bx or ay == by

    def neighbor(self, cell: int, direction: int) -> int | None:
        nxt = cell + increment(direction, self.width)
        if not 0 <= nxt < self.cells:
            return None
        # Les directions restreintes déplacent d'exactement 1 en x ou en y : rejette les « sauts de ligne ».
        if self.distance(cell, nxt) != (1 if direction in RESTRICTED else 2):
            return None
        return nxt

    def line_of_sight(self, a: int, b: int, blockers: set[int] = frozenset()) -> bool:
        """Ligne de vue a -> b (cellules intermédiaires seulement), tracé « supercover » entre les centres.
        Approximation de BattlefieldSight : le serveur reste juge (refus GA;0 -> autre cible/case)."""
        (ax, ay), (bx, by) = self.coords(a), self.coords(b)
        dx, dy = bx - ax, by - ay
        n = max(abs(dx), abs(dy)) * 4
        seen = set()
        for i in range(1, n):
            t = i / n
            x, y = ax + dx * t, ay + dy * t
            for cx in {round(x - 0.01), round(x + 0.01)}:
                for cy in {round(y - 0.01), round(y + 0.01)}:
                    c = self.cell_at(cx, cy)
                    if c is None or c in (a, b) or c in seen:
                        continue
                    seen.add(c)
                    if c not in self.sight or c in blockers:
                        return False
        return True

    # ---- chemins ------------------------------------------------------------------------------
    def passable(self, cell: int, goal: int) -> bool:
        """Praticable et pas un déclencheur (sauf si c'est la destination voulue)."""
        return cell in self.walkable and (cell not in self.triggers or cell == goal)

    def find_path(self, start: int, goal: int, blocked: set[int] = frozenset(),
                  directions=None) -> list[tuple[int, int]] | None:
        """A* (en combat : directions=RESTRICTED). Renvoie [(direction, cellule)] du 1er pas jusqu'à goal, ou None."""
        if start == goal:
            return []
        if not self.passable(goal, goal) or goal in blocked:
            return None
        open_heap = [(self.distance(start, goal), 0, start)]
        came: dict[int, tuple[int, int]] = {}
        cost = {start: 0}
        while open_heap:
            _, g, cell = heapq.heappop(open_heap)
            if cell == goal:
                steps = []
                while cell != start:
                    prev, direction = came[cell]
                    steps.append((direction, cell))
                    cell = prev
                return steps[::-1]
            if g > cost.get(cell, 1 << 30):
                continue
            for direction in directions or self.exploration:
                nxt = self.neighbor(cell, direction)
                if nxt is None or nxt in blocked or not self.passable(nxt, goal):
                    continue
                if g + 1 < cost.get(nxt, 1 << 30):
                    cost[nxt] = g + 1
                    came[nxt] = (cell, direction)
                    heapq.heappush(open_heap, (g + 1 + self.distance(nxt, goal), g + 1, nxt))
        return None

    def reachable(self, start: int, blocked: set[int] = frozenset(), max_steps: int | None = None,
                  directions=None) -> dict[int, int]:
        """Cellules atteignables (hors déclencheurs) -> nombre de pas (en combat : directions=RESTRICTED)."""
        seen, todo = {start: 0}, deque([start])
        while todo:
            cell = todo.popleft()
            if max_steps is not None and seen[cell] >= max_steps:
                continue
            for direction in directions or self.exploration:
                nxt = self.neighbor(cell, direction)
                if nxt is not None and nxt not in seen and nxt not in blocked and self.passable(nxt, -1):
                    seen[nxt] = seen[cell] + 1
                    todo.append(nxt)
        return seen

    def reachable_triggers(self, start: int) -> list[Trigger]:
        zone = self.reachable(start)
        out = []
        for cell, trig in self.triggers.items():
            if cell in self.walkable and any(self.neighbor(cell, d) in zone for d in self.exploration) or cell == start:
                out.append(trig)
        return out


def encode_path(steps: list[tuple[int, int]]) -> str:
    """Compresse en triplets aux changements de direction (comme le client), segments <= 8 cases."""
    out, run = [], 0
    for i, (direction, cell) in enumerate(steps):
        run += 1
        last = i == len(steps) - 1
        if last or steps[i + 1][0] != direction or run >= 8:
            out.append(DIRECTIONS[direction] + encode_cell(cell))
            run = 0
    return "".join(out)


class World:
    """Toutes les cartes (chargées une fois depuis la base du jeu actif) + graphe des téléports."""

    def __init__(self):
        self.raw: dict[int, tuple[int, int, str, int, int]] = {}
        for mid, w, h, data, sub, area in db.query(
            "SELECT m.id, m.width, m.height, m.mapData, IFNULL(m.SUBAREA_ID, -1), IFNULL(s.AREA_ID, -1) "
            "FROM maps m LEFT JOIN SUBAREA s ON s.SUBAREA_ID = m.SUBAREA_ID"
        ):
            self.raw[int(mid)] = (int(w), int(h), data, int(sub), int(area))
        self.triggers: dict[int, dict[int, Trigger]] = {}
        for mid, cell, args, cond in db.query(
            "SELECT MAP_ID, CELL_ID, ARGUMENTS, IFNULL(CONDITIONS, '') FROM MAP_TRIGGER WHERE ACTION = 0"
        ):
            parts = args.split(",")
            if cond or len(parts) < 2 or not parts[0].lstrip("-").isdigit() or int(parts[0]) not in self.raw:
                continue  # téléport conditionnel ou vers une carte écartée
            self.triggers.setdefault(int(mid), {})[int(cell)] = Trigger(int(cell), int(parts[0]), int(parts[1]))
        self.cache: dict[int, GameMap] = {}
        self._reach: dict[tuple[int, int], list[Trigger]] = {}

    def map(self, map_id: int) -> GameMap:
        if map_id not in self.cache:
            w, h, data, sub, area = self.raw[map_id]
            m = GameMap.parse(map_id, w, h, data)
            m.triggers = dict(self.triggers.get(map_id, {}))
            m.subarea, m.area = sub, area
            self.cache[map_id] = m
        return self.cache[map_id]

    def maps_in_subareas(self, subareas) -> set[int]:
        return {mid for mid, r in self.raw.items() if r[3] in subareas}

    def exits(self, map_id: int, cell: int) -> list[Trigger]:
        key = (map_id, cell)
        if key not in self._reach:
            self._reach[key] = self.map(map_id).reachable_triggers(cell)
        return self._reach[key]

    def route(self, map_id: int, cell: int, goals: set[int],
              banned: set[tuple[int, int]] = frozenset()) -> list[Trigger] | None:
        """BFS sur (carte, cellule d'arrivée) : liste des déclencheurs à emprunter pour atteindre une carte
        de `goals`. Ne passe que par des déclencheurs atteignables à pied depuis la cellule d'arrivée.
        `banned` : déclencheurs (carte, cellule) à ignorer (occupés par un PNJ, refusés…)."""
        if map_id in goals:
            return []
        start = (map_id, cell)
        prev: dict[tuple[int, int], tuple[tuple[int, int], Trigger] | None] = {start: None}
        todo = deque([start])
        while todo:
            node = todo.popleft()
            for trig in self.exits(*node):
                nxt = (trig.map, trig.target_cell)
                if nxt in prev or (node[0], trig.cell) in banned:
                    continue
                prev[nxt] = (node, trig)
                if trig.map in goals:
                    hops = []
                    while prev[nxt] is not None:
                        nxt, t = prev[nxt]
                        hops.append(t)
                    return hops[::-1]
                todo.append(nxt)
        return None
