"""Bot d'exploration : entrée en jeu, suivi de la position, déplacements validés par le serveur."""
from __future__ import annotations

import time

from . import net
from .world import GameMap, decode_path, encode_path

CELL_DURATION = 0.25  # s / case : ordre de grandeur de la course du client (le serveur ne vérifie pas le temps)


class Bot:
    def __init__(self, conn: net.Connection, player_id: int, log=print):
        self.c = conn
        self.player_id = player_id
        self.log = log
        self.map: GameMap | None = None
        self.cell: int | None = None
        self.occupied: dict[int, int] = {}  # sprite id -> cellule (autres joueurs, PNJ, groupes de monstres)
        self.pods: tuple[int, int] | None = None

    # ---- état -------------------------------------------------------------------------------
    def on_packet(self, p: str) -> None:
        if p.startswith("GDM|"):
            map_id = int(p.split("|")[1])
            if self.map is None or self.map.id != map_id:
                self.map = GameMap.load(map_id)
            self.occupied.clear()
            self.cell = None
        elif p.startswith("GM|"):
            for sprite in p[3:].split("|"):
                if sprite.startswith("+"):
                    f = sprite[1:].split(";")
                    sid, cell = int(f[3]), int(f[0])
                    if sid == self.player_id:
                        self.cell = cell
                    else:
                        self.occupied[sid] = cell
                elif sprite.startswith("-"):
                    self.occupied.pop(int(sprite[1:]), None)
        elif p.startswith("Ow"):
            weight, total = p[2:].split("|")[:2]
            self.pods = (int(weight), int(total))
        elif p.startswith("GA") and ";1;" in p:  # déplacement d'un sprite (le nôtre ou un autre)
            _, _, sid, path = p[2:].split(";", 3)
            target = decode_path(path)[-1][1]
            if int(sid) == self.player_id:
                self.cell = target
            else:
                self.occupied[int(sid)] = target

    # ---- entrée en jeu ------------------------------------------------------------------------
    def enter_game(self) -> None:
        self.c.send("GC1")
        self.c.wait("GDM|", timeout=10, on_packet=self.on_packet)
        self.refresh_map()

    def refresh_map(self) -> None:
        """GI -> sprites de la carte (dont le nôtre) puis GDK."""
        self.c.send("GI")
        self.c.wait("GDK", timeout=10, on_packet=self.on_packet)
        if self.cell is None:
            raise net.ProtocolError("position du personnage absente des sprites (GM)")

    # ---- déplacement --------------------------------------------------------------------------
    def move_to(self, goal: int) -> bool:
        """Envoie un chemin A* vers goal, attend la confirmation serveur puis acquitte (GKK).
        Renvoie True si le serveur a accepté le chemin complet."""
        steps = self.map.find_path(self.cell, goal, blocked=set(self.occupied.values()))
        if steps is None:
            raise net.ProtocolError(f"aucun chemin {self.cell} -> {goal} sur la carte {self.map.id}")
        if not steps:
            return True
        start = self.cell
        self.c.send("GA001" + encode_path(steps))
        while True:
            p = self.c.wait("GA", timeout=5, on_packet=self.on_packet)
            if p.startswith("GA;0"):
                self.log(f"  refus serveur pour {start} -> {goal}")
                return False
            head = p[2:].split(";")
            if len(head) >= 4 and head[1] == "1" and int(head[2]) == self.player_id:
                action_id = head[0]
                break
        accepted = decode_path(head[3])[-1][1]
        time.sleep(min(len(steps) * CELL_DURATION, 3.0))
        self.c.send(f"GKK{action_id}")
        self.c.drain(0.2, on_packet=self.on_packet)
        if accepted != goal:
            self.log(f"  chemin tronqué par le serveur : arrivée {accepted} au lieu de {goal}")
            return False
        return True
