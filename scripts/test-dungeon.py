#!/usr/bin/env python3
"""Testeur de donjons, headless : un bot par donjon, sur une base et un serveur de TEST seulement.

Pour chaque donjon de data/dungeons.json, un Crâ niveau 200 (compte « donjonNN ») :
  1. parle au PNJ d'entrée (ou passe par l'entrée à pied) et doit arriver dans la première salle ;
  2. combat le groupe de chaque salle : la victoire doit l'amener sur la carte et la case prévues ;
  3. traverse les couloirs à pied, et après le boss doit pouvoir sortir du donjon ;
  4. combat enfin, un par un, les groupes des salles d'un autre embranchement (amené là par la commande `goto`).
Le sort « Flèche Magique » de la base de test tue en un coup : on teste le parcours, pas la difficulté.

Préparation (serveur de test ARRÊTÉ ; refuse une base qui ne finit pas par « _test ») :
  FLAVOR=dofus DB_NAME=araknemu_dofus_test python3 -I scripts/test-dungeon.py --prepare
Puis, serveur de test lancé (REALM_PORT=14444 GAME_PORT=15555 FLAVOR=… DB_NAME=…) :
  python3 -I scripts/test-dungeon.py --list
  python3 -I scripts/test-dungeon.py --only 3 [-v]     # un donjon, par numéro ou partie du nom ; rejouable
  python3 -I scripts/test-dungeon.py --only 0,5,12     # plusieurs, à la suite
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections import deque
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dofusbot import db, net  # noqa: E402
from dofusbot.bot import SPRITE_MONSTER_GROUP, SPRITE_NPC, Bot, FightStarted  # noqa: E402
from dofusbot.world import ALL, GameMap, World  # noqa: E402

DUNGEONS = json.loads((Path(__file__).resolve().parent.parent / "data" / "dungeons.json").read_text(encoding="utf-8"))
# Effet 141 (tue la cible) : des boss sont invulnérables aux dégâts ou les renvoient. Le bot valide l'enchaînement des
# salles, pas la difficulté : Kimbo (1045) et Kralamour (423) restent imbattables pour un vrai joueur (CLAUDE.md, Donjons).
DEADLY_SPELL = "141,1,,,0,0,|141,1,,,0,0,|1|1|63|0|100|false|false|false|false|0|0|0|0|PaPa||1;3;18;19;41|0|false"
KEYS_EACH = 50


class Failure(Exception):
    """Le donjon ne peut pas continuer."""


def account(index: int) -> str:
    return f"donjon{index:02d}"


def character(index: int) -> str:
    return f"Bot-Donjon-{chr(97 + index // 26)}{chr(97 + index % 26)}"


def entry_map(dungeon: dict) -> int:
    return dungeon["entry"]["map"] if dungeon.get("entry") else dungeon["start"][0]


def dungeon_keys(dungeon: dict) -> set[int]:
    return {k for v in dungeon.get("keys", {}).values() for k in (v if isinstance(v, list) else [v])}


def prepare(with_keys: bool) -> None:
    """Comptes, personnages, clefs et sort mortel, dans la base de test."""
    if not db.DB.endswith("_test"):
        raise SystemExit(f"REFUS : {db.DB} n'est pas une base de test (DB_NAME=…_test)")
    levels = ", ".join(f"SPELL_LVL_{n} = {db.sql_str(DEADLY_SPELL)}" for n in range(1, 7))
    db.query(f"UPDATE SPELL SET {levels} WHERE SPELL_ID = 161")
    world = World()
    xp = db.query("SELECT EXPERIENCE FROM PLAYER_XP WHERE PLAYER_LEVEL = 200")[0][0]
    for i, dungeon in enumerate(DUNGEONS):
        db.ensure_account(account(i), account(i))
        mid = entry_map(dungeon)
        game_map = world.map(mid)
        npcs = [int(c) for c, in db.query(f"SELECT CELL_ID FROM NPC WHERE MAP_ID = {mid}")]
        npc = (dungeon.get("entry") or {}).get("npc")
        near = [int(c) for c, in db.query(f"SELECT CELL_ID FROM NPC WHERE MAP_ID = {mid} AND NPC_TEMPLATE_ID = {npc}")] if npc else []
        free = sorted(c for c in game_map.walkable if c not in game_map.triggers and c not in npcs)
        cell = max(free, key=lambda c: (min(len(game_map.reachable(c)), 30), -game_map.distance(c, near[0]) if near else 0))
        pid = 700000 + i
        statements = [
            f"UPDATE ACCOUNT SET PERMISSIONS = 1023 WHERE USERNAME = '{account(i)}'",
            f"DELETE FROM PLAYER_ITEM WHERE PLAYER_ID = {pid}", f"DELETE FROM PLAYER_SPELL WHERE PLAYER_ID = {pid}",
            f"DELETE FROM PLAYER WHERE PLAYER_ID = {pid}",
            "INSERT INTO PLAYER (PLAYER_ID, ACCOUNT_ID, SERVER_ID, PLAYER_NAME, RACE, SEX, COLOR1, COLOR2, COLOR3, PLAYER_LEVEL, "
            "PLAYER_STATS, MAP_ID, CELL_ID, CHANNELS, BOOST_POINTS, SPELL_POINTS, LIFE_POINTS, PLAYER_EXPERIENCE, "
            f"SAVED_MAP_ID, SAVED_CELL_ID, PLAYER_KAMAS) SELECT {pid}, ACCOUNT_ID, 1, '{character(i)}', 9, 0, -1, -1, -1, 200, "
            f"'b:1ugo;', {mid}, {cell}, 'i*p#$%!?:', 0, 0, 60000, {xp}, {mid}, {cell}, 100000 FROM ACCOUNT WHERE USERNAME = '{account(i)}'",
            f"INSERT INTO PLAYER_SPELL (PLAYER_ID, SPELL_ID, CLASS_SPELL, SPELL_LEVEL, SPELL_POSITION) VALUES ({pid}, 161, 1, 6, 1)",
        ]
        if with_keys:
            statements += [
                "INSERT INTO PLAYER_ITEM (PLAYER_ID, ITEM_ENTRY_ID, ITEM_TEMPLATE_ID, ITEM_EFFECTS, QUANTITY, POSITION) "
                f"VALUES ({pid}, {n}, {key}, '', {KEYS_EACH}, -1)" for n, key in enumerate(sorted(dungeon_keys(dungeon)), 1)]
        db.query(";".join(statements))
    print(f"OK : {len(DUNGEONS)} bots prêts dans {db.DB} ({'avec' if with_keys else 'sans'} clefs)")


def dead_ends(world: World) -> list[str]:
    """Contrôle sans serveur : depuis chaque case d'arrivée, la fin du donjon puis la sortie restent atteignables."""
    errors = []
    for d in DUNGEONS:
        rooms = {r["map"]: r for r in d["rooms"]}
        groups: dict[int, list[int]] = {}
        for m, c in db.query("SELECT MAP_ID, CELL_ID FROM MONSTER_GROUP_POSITION WHERE MAP_ID IN "
                             f"({','.join(map(str, rooms))})"):
            groups.setdefault(int(m), []).append(int(c))
        npcs = {int(m) for m, in db.query("SELECT DISTINCT MAP_ID FROM NPC")}
        entry = d.get("entry") or {}

        def following(mid: int, cell: int) -> list[tuple[int, int]]:
            game_map = world.map(mid)
            zone = game_map.reachable(cell)
            out = [(t.map, t.target_cell) for t in game_map.reachable_triggers(cell)]
            if mid in rooms and "win" in rooms[mid] and any(g == -1 or g in zone for g in groups.get(mid, [])):
                out.append(tuple(rooms[mid]["win"]))
            out += [tuple(w) for g, w in rooms.get(mid, {}).get("wins", {}).items() if int(g) in zone]
            if mid in npcs:
                out += [tuple(t[str(mid)]) for t in d["responses"].values() if str(mid) in t]
            return out

        starts = {tuple(v) for t in d["responses"].values() for m, v in t.items() if int(m) == entry.get("map")}
        starts = {s for s in starts if s[0] in d["start"]} or {(link[2], link[3]) for link in d["links"] if link[2] in d["start"]}
        starts |= {(m, c) for m in d["start"] for t in ([] if starts else world.triggers.values()) for x in t.values()
                   if x.map == m for c in [x.target_cell]}
        if not starts and entry:
            errors.append(f"{d['name']} : aucune entrée")
        inside = set(rooms) | set(d.get("via", [])) | {d["end"], *d["outside"]}
        graph, todo = {}, list(starts)
        while todo:
            node = todo.pop()
            if node in graph:
                continue
            # dehors, ou hors des cartes du donjon et de ses labyrinthes : on ne suit plus
            graph[node] = [] if node[0] in d["outside"] and node[0] != d["end"] else following(*node)
            if node[0] in inside or len(graph) < 400:
                todo += graph[node]
        for goals, label in (({d["end"]}, "fin"), (set(d["outside"]), "sortie")):
            if not goals:
                continue
            good = {n for n in graph if n[0] in goals}
            grown = True
            while grown:
                more = {n for n, nxt in graph.items() if n not in good and any(x in good for x in nxt)}
                good |= more
                grown = bool(more)
            stuck = sorted({n for n in graph if n[0] in inside and n not in good and (label == "sortie" or n[0] not in d["outside"])})
            if stuck:
                errors.append(f"{d['name']} : {label} inatteignable depuis {stuck[:6]}")
    return errors


class Tester:
    def __init__(self, index: int, world: World, verbose: bool):
        self.dungeon = DUNGEONS[index]
        self.verbose = verbose
        self.errors: list[str] = []
        self.rooms = {r["map"]: r for r in self.dungeon["rooms"]}
        self.done: list[tuple[int, int]] = []  # (salle, case du groupe ou 0)
        conn = net.connect_game(account(index), account(index))
        player, ask = net.select_or_create(conn, character(index))
        self.bot = Bot(conn, player, world, log=self.debug, fight_timeout=240)
        self.bot.on_packet(ask)
        self.bot.enter_game()
        self.bot.drain(0.3)

    def debug(self, message: str) -> None:
        if self.verbose:
            print("     " + message, flush=True)

    def say(self, message: str) -> None:
        print("  " + message, flush=True)

    def error(self, message: str) -> None:
        self.errors.append(message)
        self.say("ÉCHEC  " + message)

    # ---- actions ----
    def goto(self, mid: int, cell: int) -> None:
        if self.bot.fight is not None:
            raise Failure(f"combat précédent non terminé, salle {mid} non testée")
        same = self.bot.map.id == mid
        self.bot.c.send(f"BAgoto map {mid} cell {cell} --force")
        if same:
            self.bot.drain(1.0)
        else:
            self.bot.wait("GDM|", timeout=6)
        self.bot.refresh_map()

    def talk(self, template: int, path: list[int] | None = None) -> bool:
        """Parle au PNJ et suit `path` (ou toute réponse qui mène ailleurs). Vrai si la carte a changé."""
        bot = self.bot
        sprite = next((s for s, (_, t, name) in bot.sprites.items() if t == SPRITE_NPC and name == str(template)), None)
        if sprite is None:
            raise Failure(f"PNJ {template} absent de la carte {bot.map.id}")
        start, step = (bot.map.id, bot.cell), 0
        bot.c.send(f"DC{sprite}")
        while True:
            p = bot.wait("DQ", "DCE", "BN", "DV", "GDM|", timeout=6)
            if p.startswith("GDM|"):
                bot.refresh_map()
                return True
            if p.startswith("DV"):
                bot.drain(1.0)
                bot.refresh_map()
                return (bot.map.id, bot.cell) != start
            if not p.startswith("DQ"):
                raise Failure(f"PNJ {template} sur {bot.map.id} : pas de dialogue ({p})")
            question = p[2:].split("|")[0].split(";")[0]
            offered = [int(r) for r in (p[2:].split("|") + [""])[1].split(";") if r]
            self.debug(f"PNJ {template} question {question} réponses {offered}")
            if path is not None:
                if step >= len(path) or path[step] not in offered:
                    bot.c.send("DV")
                    raise Failure(f"PNJ {template} sur {bot.map.id} : question {question}, réponses {offered}, attendu "
                                  f"{path[step] if step < len(path) else 'fin du dialogue'}")
                choice = path[step]
            else:
                leaving = [r for r in offered if str(bot.map.id) in self.dungeon["responses"].get(str(r), {})]
                going = [r for r in offered if str(r) in self.dungeon.get("next", {})]
                if not leaving and not going and not offered:
                    bot.c.send("DV")
                    bot.drain(0.5)
                    return False
                choice = (leaving or going or offered)[0]
            step += 1
            bot.c.send(f"DR{question}|{choice}")

    def walk_to(self, wanted, label: str) -> None:
        """Marche jusqu'à une case de `wanted` (groupe), au besoin par les téléporteurs internes de la carte."""
        bot = self.bot
        for _ in range(12):
            reach = bot.map.reachable(bot.cell, blocked=bot.occupied() - set(wanted))
            here = [c for c in wanted if c in reach]
            if here:
                bot.move_to(min(here, key=lambda c: reach[c]), allow_occupied_goal=True)
                bot.drain(1.5)
                return
            # largeur d'abord sur les téléporteurs de la carte
            todo, seen, first = deque([(bot.cell, None)]), {bot.cell}, None
            while todo and first is None:
                cell, origin = todo.popleft()
                zone = bot.map.reachable(cell)
                if origin is not None and any(c in zone for c in wanted):
                    first = origin
                    break
                for trig in bot.map.reachable_triggers(cell):
                    if trig.map == bot.map.id and trig.target_cell not in seen:
                        seen.add(trig.target_cell)
                        todo.append((trig.target_cell, origin or trig))
            if first is None:
                break
            bot.move_to(first.cell)
            bot.drain(1.0)
        raise Failure(f"salle {bot.map.id} : {label} inatteignable depuis la case {bot.cell}")

    def fight(self, only_cell: int | None = None) -> None:
        """Combat un groupe de la salle et vérifie la carte d'arrivée."""
        bot, room = self.bot, self.rooms[self.bot.map.id]
        groups = []
        for attempt in range(14):  # groupe déjà battu : il revient après 30 s
            groups = [c for c, t, _ in bot.sprites.values() if t == SPRITE_MONSTER_GROUP
                      and (only_cell is None or c == only_cell)]
            if groups:
                break
            bot.drain(4.0)
        if not groups:
            raise Failure(f"salle {room['map']} : aucun monstre")
        started = False
        for _ in range(4):
            groups = [c for c, t, _ in bot.sprites.values() if t == SPRITE_MONSTER_GROUP
                      and (only_cell is None or c == only_cell)]
            try:
                reach = bot.map.reachable(bot.cell, blocked=bot.occupied() - set(groups))
                target = min(groups, key=lambda c: reach.get(c, 9999))
                self.walk_to(groups, "groupe de monstres")
            except FightStarted:
                started = True
                break
        if not started:
            raise Failure(f"salle {room['map']} : le combat ne démarre pas (groupe case {groups})")
        if not bot.run_fight() and bot.map.id not in {w[0] for w in ([room["win"]] if "win" in room else room["wins"].values())}:
            raise Failure(f"salle {room['map']} : combat perdu")
        win = room["win"] if "win" in room else room["wins"].get(str(target))
        self.done.append((room["map"], target if "wins" in room else 0))
        if win is None:
            raise Failure(f"salle {room['map']} : groupe {target} sans suite prévue")
        if [bot.map.id, bot.cell] != win:
            self.error(f"salle {room['map']} : après la victoire, carte {bot.map.id} case {bot.cell} au lieu de {win}")
            if bot.map.id == room["map"]:
                raise Failure(f"salle {room['map']} : bloqué, pas de salle suivante")
        else:
            self.say(f"ok     salle {room['map']} gagnée -> {win[0]}")

    # ---- scénario ----
    def enter(self) -> None:
        entry = self.dungeon.get("entry")
        if entry is None:
            self.goto(self.dungeon["start"][0], self.bot.map.id and self.arrival(self.dungeon["start"][0]))
            self.say(f"note   pas d'entrée dans le jeu : bot placé en {self.bot.map.id}")
            return
        if self.bot.map.id != entry["map"]:
            self.goto(entry["map"], self.arrival(entry["map"]))
        if entry.get("trigger"):
            if not self.bot.travel(set(self.dungeon["start"]), max_hops=4):
                raise Failure(f"entrée à pied depuis {entry['map']} impossible")
        elif not self.talk(entry["npc"], entry["path"]):
            raise Failure(f"l'entrée ne téléporte pas (carte {self.bot.map.id})")
        if self.bot.map.id not in self.dungeon["start"]:
            raise Failure(f"l'entrée mène en {self.bot.map.id} au lieu de {self.dungeon['start']}")
        self.say(f"ok     entrée {entry['map']} -> première salle {self.bot.map.id}")

    def arrival(self, mid: int) -> int:
        """Case où le donjon fait arriver sur cette carte."""
        for room in self.dungeon["rooms"]:
            for win in [room["win"]] if "win" in room else room["wins"].values():
                if win[0] == mid:
                    return win[1]
        for targets in self.dungeon["responses"].values():
            for m, c in targets.values():
                if m == mid:
                    return c
        for triggers in self.bot.world.triggers.values():
            for t in triggers.values():
                if t.map == mid and t.target_cell in self.bot.world.map(mid).walkable:
                    return t.target_cell
        game_map = self.bot.world.map(mid)
        return max(sorted(game_map.walkable - set(game_map.triggers)), key=lambda c: min(len(game_map.reachable(c)), 100))

    def fought(self, mid: int) -> bool:
        return any(m == mid for m, _ in self.done)

    def run_through(self) -> None:
        """De l'entrée à la sortie."""
        bot, end, outside = self.bot, self.dungeon["end"], set(self.dungeon["outside"])
        reached_end = False
        for _ in range(120):
            mid = bot.map.id
            reached_end |= mid == end
            if mid in outside and reached_end and (mid != end or self.done):
                self.say(f"ok     sorti du donjon en {mid}")
                return
            if mid in self.rooms and (not self.fought(mid) or "wins" in self.rooms[mid]):
                cells = [int(c) for c in self.rooms[mid].get("wins", {})]
                cells.sort(key=lambda c: self.rooms[mid]["wins"][str(c)][0] != end)  # le boss, s'il est là
                only = next((c for c in cells if (mid, c) not in self.done
                             and c in bot.map.reachable(bot.cell, blocked=bot.occupied() - {c})), None)
                if only is not None or not cells:
                    self.fight(only)
                    continue
            if mid == end and not outside:
                self.say(f"note   dernière salle {mid} atteinte ; pas de sortie connue dans les données")
                return
            goals = outside if mid == end else {m for m in self.rooms if not self.fought(m)} | {end}
            route = bot.world.route(mid, bot.cell, goals - {mid})
            if not route and mid != end:  # labyrinthe fermé par un PNJ (Skeunk) : d'abord jusqu'à ce PNJ
                route = bot.world.route(mid, bot.cell, {int(m) for t in self.dungeon["responses"].values() for m in t
                                                        if int(m) != entry_map(self.dungeon)} - {mid})
            if route and (mid == end or len(route) < 12) and not self.prefer_npc(mid):
                if not bot.take_trigger(route[0]):
                    raise Failure(f"passage {mid}:{route[0].cell} -> {route[0].map} refusé")
                self.say(f"ok     passage {mid} -> {bot.map.id}")
                continue
            if self.leave_by_npc(mid):
                self.say(f"ok     PNJ {mid} -> {bot.map.id}")
                continue
            raise Failure(f"bloqué en {mid} (case {bot.cell}) : ni combat, ni passage, ni PNJ pour continuer")
        raise Failure("parcours trop long (boucle)")

    def prefer_npc(self, mid: int) -> bool:
        return any(str(mid) in targets for rid, targets in self.dungeon["responses"].items()
                   if not self.dungeon.get("entry") or int(rid) not in self.dungeon["entry"].get("path", []))

    def leave_by_npc(self, mid: int) -> bool:
        for _, kind, name in list(self.bot.sprites.values()):
            if kind == SPRITE_NPC and name.isdigit():
                try:
                    if self.talk(int(name)):
                        return True
                except Failure as e:
                    self.debug(str(e))
        return False

    def other_branches(self) -> None:
        """Salles d'un autre embranchement : amené sur place, un combat par groupe."""
        for mid, room in self.rooms.items():
            for cell in [int(c) for c in room.get("wins", {})] or [0]:
                if (mid, cell) in self.done:
                    continue
                try:
                    arrivals = self.arrival_cells(mid) or [self.arrival(mid)]
                    good = [a for a in arrivals if not cell or cell in self.bot.world.map(mid).reachable(a)]
                    if cell and not good:
                        raise Failure(f"salle {mid} : groupe {cell} inatteignable depuis les arrivées {arrivals}")
                    self.goto(mid, good[0] if good else arrivals[0])
                    self.fight(cell or None)
                except (Failure, net.ProtocolError) as e:
                    self.error(str(e))

    def arrival_cells(self, mid: int) -> list[int]:
        found = [w[1] for r in self.dungeon["rooms"] for w in ([r["win"]] if "win" in r else r["wins"].values()) if w[0] == mid]
        found += [c for t in self.dungeon["responses"].values() for m, c in t.values() if m == mid]
        found += [link[3] for link in self.dungeon["links"] if link[2] == mid]
        inside = set(self.rooms) | set(self.dungeon.get("via", [])) | {self.dungeon["end"], entry_map(self.dungeon)}
        found += [t.target_cell for m, ts in self.bot.world.triggers.items() if m in inside for t in ts.values() if t.map == mid]
        return found

    def run(self) -> bool:
        print(f"== {self.dungeon['name']} ({len(self.rooms)} salles à combat)", flush=True)
        try:
            self.enter()
            self.run_through()
        except (Failure, net.ProtocolError) as e:
            self.error(str(e))
        through = len({m for m, _ in self.done})
        self.other_branches()
        self.bot.c.close()
        fought = {m for m, _ in self.done}
        verdict = "OK" if not self.errors and fought == set(self.rooms) else "ÉCHEC"
        print(f"{verdict} : {self.dungeon['name']} — {through} salles à la suite, {len(fought)}/{len(self.rooms)} salles "
              f"testées, {len(self.errors)} erreur(s)" + (" — " + " | ".join(self.errors) if self.errors else ""), flush=True)
        return verdict == "OK"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--prepare", action="store_true", help="crée les bots dans la base de test (serveur arrêté)")
    ap.add_argument("--no-keys", action="store_true", help="avec --prepare : sans clef (TemporiX)")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--dead-ends", action="store_true", help="contrôle des culs-de-sac dans la base (sans serveur)")
    ap.add_argument("--only", default="", help="numéros ou morceaux de nom, séparés par des virgules")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()
    if args.prepare:
        prepare(not args.no_keys)
        return 0
    if args.dead_ends:
        GameMap.exploration = ALL
        errors = dead_ends(World())
        print("\n".join(f"ÉCHEC  {e}" for e in errors) or f"OK : {len(DUNGEONS)} donjons sans cul-de-sac")
        return int(bool(errors))
    if args.list:
        for i, d in enumerate(DUNGEONS):
            print(f"{i:2d} {d['name']} ({len(d['rooms'])} salles)")
        return 0
    wanted = [w.strip().lower() for w in args.only.split(",") if w.strip()]
    chosen = [i for i, d in enumerate(DUNGEONS)
              if not wanted or str(i) in wanted or any(not w.isdigit() and w in d["name"].lower() for w in wanted)]
    if not db.DB.endswith("_test"):
        raise SystemExit(f"REFUS : {db.DB} n'est pas une base de test (DB_NAME=…_test)")
    if not chosen:
        raise SystemExit("Aucun donjon ne correspond (--list)")
    world, ok = World(), 0
    started = time.monotonic()
    for i in chosen:
        try:
            ok += Tester(i, world, args.verbose).run()
        except (net.ProtocolError, OSError) as e:
            print(f"ÉCHEC : {DUNGEONS[i]['name']} — {e}", flush=True)
    print(f"{'OK' if ok == len(chosen) else 'ÉCHEC'} : {ok}/{len(chosen)} donjons en {time.monotonic() - started:.0f} s")
    return 0 if ok == len(chosen) else 1


if __name__ == "__main__":
    sys.exit(main())
