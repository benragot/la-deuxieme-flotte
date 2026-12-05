#!/usr/bin/env python3
"""Testeur de parcours d'une île, headless (aucune interface graphique), sur une instance de TEST seulement.

Le personnage de test (« Bug-Testeur », compte `bot`) part du débarcadère de l'île précédente et suit les vrais
dialogues : traversée aller, retour, aller ; chaque quête de l'île acceptée puis rendue (objets, XP, kamas exacts,
« Tes quêtes ») ; entrée du donjon avec la clé gagnée. Les chemins de réponses sont cherchés dans la base.

Préparation (serveur de test ARRÊTÉ) : Bug-Testeur de haut niveau sur le débarcadère de l'île précédente
(create-character.py --account bot --name Bug-Testeur, move-character.py), objets listés par --needs
(give-items.py --with-effects --quantity 12), quêtes de l'île précédente finies (PLAYER_QUEST : FINISHED = 1 ; sinon le passeur
parle d'abord de sa quête).

Usage : REALM_PORT=14444 GAME_PORT=15555 DB_NAME=araknemu_flotte_test FLAVOR=flotte \\
          python3 -I scripts/test-islands.py terres-du-sel-a-vie clochers-engloutis [--needs]
        (un seul argument = île 1 : départ au point de départ de l'île, pas de traversée ; ex. ile-de-la-ferraille)
"""
from __future__ import annotations

import collections
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dofusbot import db, net  # noqa: E402
from dofusbot.bot import SPRITE_NPC, Bot  # noqa: E402
from dofusbot.world import World  # noqa: E402

CONTENT = Path(__file__).resolve().parent.parent / "flavors" / os.environ.get("FLAVOR", "flotte") / "content"
IDS = "BETWEEN 90000 AND 99999"  # questions et réponses des jeux


def quest_xp_rate() -> float:
    """Taux d'XP des quêtes du serveur (quest.rate.xp) : $RATE_QUEST_XP, sinon flavors/<jeu>/flavor.env, sinon 1."""
    if os.environ.get("RATE_QUEST_XP"):
        return float(os.environ["RATE_QUEST_XP"])
    env = CONTENT.parent / "flavor.env"
    m = re.search(r"RATE_QUEST_XP:=([0-9.]+)", env.read_text(encoding="utf-8")) if env.exists() else None
    return float(m.group(1)) if m else 1.0


class Tester:
    def __init__(self):
        self.failed = 0
        self.responses = {
            int(q): [int(x) for x in (r or "").replace(",", ";").split(";") if x.strip().isdigit()]
            for q, r in db.query(f"SELECT QUESTION_ID, RESPONSE_IDS FROM NPC_QUESTION WHERE QUESTION_ID {IDS}")}
        self.actions = collections.defaultdict(dict)
        for r, action, arg in db.query(
                f"SELECT RESPONSE_ID, ACTION, ARGUMENTS FROM NPC_RESPONSE_ACTION WHERE RESPONSE_ID {IDS}"):
            self.actions[int(r)][action] = arg
        conn = net.connect_game("bot", "bot")
        player, ask = net.select_or_create(conn, "Bug-Testeur")
        self.bot = Bot(conn, player, World(), log=lambda _: None)
        self.bot.on_packet(ask)
        self.bot.enter_game()
        self.bot.drain(1.0)

    def check(self, ok: bool, message: str) -> None:
        print(("  ok     " if ok else "  ÉCHEC  ") + message, flush=True)
        self.failed += not ok

    def count(self, template: int) -> int:
        return sum(i.quantity for i in self.bot.items.values() if i.template == template)

    def quest_state(self, quest: int) -> str | None:
        """« 0 » en cours, « 1 » finie, None absente de « Tes quêtes »."""
        self.bot.c.send("QL")
        listing = self.bot.wait("QL", timeout=5)[3:]
        return {e.split(";")[0]: e.split(";")[1] for e in listing.split("|") if e}.get(str(quest))

    def go(self, npc: int) -> int:
        """Marche jusqu'au PNJ ; renvoie son sprite."""
        bot = self.bot
        mid = int(db.query(f"SELECT MAP_ID FROM NPC WHERE NPC_ID = {npc}")[0][0])
        if bot.map.id != mid and not bot.travel({mid}):
            raise SystemExit(f"ÉCHEC : carte {mid} inatteignable depuis {bot.map.id}")
        sprite = next(s for s, (_, t, name) in bot.sprites.items() if t == SPRITE_NPC and name == str(npc))
        goal = bot.sprites[sprite][0]
        for cell in sorted(bot.map.reachable(bot.cell, blocked=bot.occupied()),
                           key=lambda c: bot.map.distance(c, goal))[:3]:
            if bot.move_to(cell):
                break
        return sprite

    def path_to(self, offered: list[int], action: str, arg: str) -> list[int] | None:
        """Plus court chemin de réponses vers l'action voulue (1er champ de l'argument = arg)."""
        todo, seen = collections.deque([r] for r in offered), set()
        while todo:
            path = todo.popleft()
            acts = self.actions[path[-1]]
            if path[-1] in seen:
                continue
            seen.add(path[-1])
            if acts.get(action, "").split(",")[0] == arg:
                return path
            if "NEXT" in acts:
                todo.extend(path + [r] for r in self.responses.get(int(acts["NEXT"]), []))
        return None

    def talk(self, npc: int, action: str, arg) -> list[str] | None:
        """Ouvre le dialogue et choisit les réponses réellement proposées jusqu'à l'action ; None si impossible."""
        bot, trail = self.bot, []
        bot.c.send(f"DC{self.go(npc)}")
        dq = bot.wait("DQ", "DCE", "BN", timeout=5)
        while dq.startswith("DQ") and len(trail) < 12:
            question, _, offered = dq[2:].partition("|")
            question = question.split(";")[0]
            path = self.path_to([int(x) for x in offered.split(";") if x], action, str(arg))
            if not path:
                break
            trail.append(f"{question}:{path[0]}")
            bot.c.send(f"DR{question}|{path[0]}")
            if len(path) == 1:
                bot.drain(1.5)
                if "LEAVE" not in self.actions[path[0]]:
                    bot.c.send("DV")
                    bot.drain(0.5)
                return trail
            dq = bot.wait("DQ", "DV", timeout=5)
        bot.c.send("DV")
        bot.drain(0.5)
        return None

    def teleport(self, npc: int, target: int, label: str) -> None:
        trail = self.talk(npc, "TELEPORT", target)
        try:
            self.bot.refresh_map()
        except net.ProtocolError:
            pass
        self.check(trail is not None and self.bot.map.id == target, f"{label} : {trail} -> carte {self.bot.map.id}")

    def npc_leading_to(self, maps: list[int], target: int) -> int:
        """PNJ de ces cartes dont le dialogue mène au téléport voulu."""
        for npc, questions in db.query("SELECT NPC_ID, QUESTIONS FROM NPC WHERE NPC_ID >= 9000 AND MAP_ID IN "
                                       f"({','.join(map(str, maps))})"):
            offered = [r for q in questions.split(";") for r in self.responses.get(int(q), [])]
            if self.path_to(offered, "TELEPORT", str(target)):
                return int(npc)
        raise SystemExit(f"ÉCHEC : aucun PNJ ne mène à la carte {target}")

    def quest(self, q: dict) -> None:
        trail = self.talk(q["npc"], "QUEST_START", q["id"])
        self.check(self.quest_state(q["id"]) == "0", f"quête {q['id']} acceptée : {trail}")
        expected = collections.Counter()
        for item, n, taken in q["require"]:
            expected[item] -= n if taken else 0
        for item, n in q["rewards"].get("items", []):
            expected[item] += n
        before = {i: self.count(i) for i in expected}
        xp, kamas = self.bot.xp, self.bot.kamas
        trail = self.talk(q["npc"], "QUEST_END", q["id"])
        self.check(self.quest_state(q["id"]) == "1", f"quête {q['id']} rendue : {trail}")
        got = {i: self.count(i) - before[i] for i in expected}
        self.check(got == dict(expected), f"objets {got}")
        gains = (self.bot.xp - xp, self.bot.kamas - kamas)
        self.check(gains == (int(q["rewards"]["xp"] * quest_xp_rate()), q["rewards"]["kamas"]), f"XP +{gains[0]}, kamas +{gains[1]}")


def crossing_item(prev: dict, cur: dict) -> int | None:
    """Objet de traversée : condition `PO=` d'une question de `prev` dont une réponse téléporte vers l'île `cur`."""
    target = f"@arrival:{cur['island']['key']}"
    for npc in prev["npcs"]:
        for q in npc.get("questions", []):
            m = re.search(r"PO=(\d+)", q.get("condition") or "")
            if m and any(target in json.dumps(r[2]) for r in q["responses"]):
                return int(m.group(1))
    return None


def main() -> int:
    names = [a for a in sys.argv[1:] if not a.startswith("-")]
    if "-h" in sys.argv or "--help" in sys.argv or len(names) not in (1, 2):
        print(__doc__)
        return 0 if ("-h" in sys.argv or "--help" in sys.argv) else 2
    islands = [json.loads((CONTENT / f"{n}.json").read_text()) for n in names]
    prev, cur = (islands[0] if len(islands) == 2 else None), islands[-1]
    if "--needs" in sys.argv:
        needed = {r[0] for q in cur["quests"] for r in q["require"]}
        if prev:
            item = crossing_item(prev, cur)
            if item is None:  # repli : amélioration du navire de l'île précédente
                item = 50017 + 100 * (cur["island"]["order"] - 2)
            needed.add(item)
        print(",".join(map(str, sorted(needed))))
        return 0
    t = Tester()
    if prev:
        here, there = ((d["island"].get("arrival") or d["island"]["start"])["map"] for d in (prev, cur))
        go, back = t.npc_leading_to(prev["island"]["maps"], there), t.npc_leading_to(cur["island"]["maps"], here)
        t.teleport(go, there, "aller")
        t.teleport(back, here, "retour")
        t.teleport(go, there, "aller")
    for q in cur["quests"]:
        t.quest(q)
    room = cur["dungeon"]["rooms"][0]["map"]
    t.teleport(t.npc_leading_to(cur["island"]["maps"], room), room, "entrée du donjon")
    t.bot.c.close()
    print(f"{'ÉCHEC' if t.failed else 'OK'} : {names[-1]}")
    return 1 if t.failed else 0


if __name__ == "__main__":
    sys.exit(main())
