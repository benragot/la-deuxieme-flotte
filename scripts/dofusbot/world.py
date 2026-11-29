"""Cartes, cellules et chemins, reproduisant ArakneUtils (fr.arakne.utils.maps) :

- cellule praticable : `active && movement > 0` (même règle que scripts/convert_starloco.py#decode_cells) ;
- coordonnées isométriques : CellCoordinate (cf. MapInfo.coords du convertisseur) ;
- directions a..h = EAST, SOUTH_EAST, SOUTH, SOUTH_WEST, WEST, NORTH_WEST, NORTH, NORTH_EAST,
  incréments (largeur w) : +1, +w, +2w-1, +w-1, -1, -w, -(2w-1), -(w-1) (Direction#nextCellIncrement) ;
- hors combat, un joueur ne peut utiliser que les directions « restreintes » (ordinal impair : b, d, f, h),
  cf. ValidateRestrictedDirections ;
- chemin envoyé dans GA001 : suite de triplets `<dir><cellule sur 2 car. base64>` ; le serveur
  (Decoder#decode) part de la cellule actuelle et avance en ligne droite dans `dir` jusqu'à chaque cellule.
"""
from __future__ import annotations

import heapq
from dataclasses import dataclass, field

from . import db

B64 = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_"
B64_INDEX = {c: i for i, c in enumerate(B64)}
DIRECTIONS = "abcdefgh"
RESTRICTED = (1, 3, 5, 7)  # SOUTH_EAST, SOUTH_WEST, NORTH_WEST, NORTH_EAST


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
class GameMap:
    id: int
    width: int
    height: int
    cells: int
    walkable: set[int]
    triggers: set[int] = field(default_factory=set)  # cellules de changement de carte (StopOnTrigger)

    @classmethod
    def load(cls, map_id: int) -> "GameMap":
        rows = db.query(f"SELECT width, height, mapData FROM maps WHERE id = {int(map_id)}")
        if not rows:
            raise LookupError(f"carte {map_id} absente de la base")
        width, height, data = int(rows[0][0]), int(rows[0][1]), rows[0][2]
        walkable = set()
        for idx in range(len(data) // 10):
            d = [B64_INDEX[c] for c in data[idx * 10: idx * 10 + 3]]
            if (d[0] & 32) >> 5 and (d[2] & 56) >> 3 > 0:
                walkable.add(idx)
        triggers = {int(r[0]) for r in db.query(f"SELECT CELL_ID FROM MAP_TRIGGER WHERE MAP_ID = {int(map_id)}")}
        return cls(map_id, width, height, len(data) // 10, walkable, triggers)

    def coords(self, cell: int) -> tuple[int, int]:
        w = self.width
        line = cell // (w * 2 - 1)
        column = cell - line * (w * 2 - 1)
        y = line - column % w
        x = (cell - (w - 1) * y) // w
        return x, y

    def distance(self, a: int, b: int) -> int:
        (ax, ay), (bx, by) = self.coords(a), self.coords(b)
        return abs(ax - bx) + abs(ay - by)

    def neighbor(self, cell: int, direction: int) -> int | None:
        nxt = cell + increment(direction, self.width)
        if not 0 <= nxt < self.cells:
            return None
        # Les directions restreintes déplacent d'exactement 1 en x ou en y : rejette les « sauts de ligne ».
        if direction in RESTRICTED and self.distance(cell, nxt) != 1:
            return None
        return nxt

    def passable(self, cell: int, goal: int) -> bool:
        """Praticable et pas un déclencheur (sauf si c'est la destination voulue)."""
        return cell in self.walkable and (cell not in self.triggers or cell == goal)

    def find_path(self, start: int, goal: int, blocked: set[int] = frozenset()) -> list[tuple[int, int]] | None:
        """A* en directions restreintes. Renvoie [(direction, cellule)] du 1er pas jusqu'à goal, ou None."""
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
            for direction in RESTRICTED:
                nxt = self.neighbor(cell, direction)
                if nxt is None or nxt in blocked or not self.passable(nxt, goal):
                    continue
                if g + 1 < cost.get(nxt, 1 << 30):
                    cost[nxt] = g + 1
                    came[nxt] = (cell, direction)
                    heapq.heappush(open_heap, (g + 1 + self.distance(nxt, goal), g + 1, nxt))
        return None

    def reachable(self, start: int) -> set[int]:
        seen, todo = {start}, [start]
        while todo:
            cell = todo.pop()
            for direction in RESTRICTED:
                nxt = self.neighbor(cell, direction)
                if nxt is not None and nxt not in seen and self.passable(nxt, -1):
                    seen.add(nxt)
                    todo.append(nxt)
        return seen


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
