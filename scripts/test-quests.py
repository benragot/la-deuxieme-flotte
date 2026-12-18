#!/usr/bin/env python3
"""Testeur des quêtes de StarLoco (mods/sql/050-starloco-quests.sql), headless, sur une base et un serveur de TEST seulement.

Un Crâ de test (compte « quete », personnage « Bot-Quete », maître du jeu pour la commande `goto`) fait chaque quête de bout
en bout : dialogues, combats (sort « Flèche Magique » mortel dans la base de test, comme test-dungeon.py), carte à visiter.
Contrôles : état dans « Tes quêtes » (QL), étape et objectifs (QS), objets consommés et récompenses.

Préparation (serveur de test ARRÊTÉ ; refuse une base dont le nom ne contient pas « _test ») : personnage remis à zéro,
niveau 10, objets à apporter (plumes, eau, fleurs).
  FLAVOR=temporix DB_NAME=araknemu_temporix_test python3 -I scripts/test-quests.py --prepare
Puis, serveur de test lancé (REALM_PORT=14444 GAME_PORT=15555 FLAVOR=… DB_NAME=…) :
  python3 -I scripts/test-quests.py                  # toutes les quêtes, dans l'ordre (180 après 179, 182 après 181)
  python3 -I scripts/test-quests.py --only 183,184   # quelques-unes (sur un personnage fraîchement préparé)
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dofusbot import db, net, testkit  # noqa: E402
from dofusbot.bot import SPRITE_MONSTER_GROUP, FightStarted  # noqa: E402

ACCOUNT, NAME, PLAYER_ID = "quete", "Bot-Quete", 710000
DEADLY_SPELL = "141,1,,,0,0,|141,1,,,0,0,|1|1|63|0|100|false|false|false|false|0|0|0|0|PaPa||1;3;18;19;41|0|false"
ITEMS = {289: 6, 421: 6, 384: 3, 311: 4, 884: 2}  # à apporter : 184, 173, 185, 199

# Scénarios : (« goto », carte) | (« talk », PNJ, réponses) | (« kill », cartes, monstre) | (« state », quête, état[, étape])
#   | (« items », {objet: variation depuis le début de la quête})
# « talk » : le dialogue doit proposer chaque réponse dans l'ordre ; sans réponse = ouvrir puis fermer (objectif « parler à »).
SCENARIOS: dict[int, list[tuple]] = {
    183: [("goto", 10337), ("talk", 868, [3248, 3249, 3251, 3253]), ("state", 183, "finished")],
    200: [("goto", 10273), ("talk", 891, [3389, 3391, 3393, 3394]), ("state", 200, "finished")],
    184: [("goto", 10282), ("talk", 869, [3262, 3269, 3263, 3266]), ("state", 184, "active", "349|757,0;785,0"),
          ("talk", 869, []), ("state", 184, "finished"), ("items", {289: -6, 421: -6, 6897: 2, 8537: 1})],
    185: [("goto", 10258), ("talk", 870, [3258]), ("state", 185, "active"), ("talk", 870, [3259]),
          ("state", 185, "finished"), ("items", {311: -4})],
    199: [("goto", 10304), ("talk", 887, [3363]), ("talk", 887, []), ("state", 199, "finished"), ("items", {884: -2})],
    189: [("goto", 10354), ("talk", 879, [3328, 3330]), ("state", 189, "active"), ("talk", 879, []), ("state", 189, "finished")],
    188: [("goto", 10305), ("talk", 876, [3398]), ("state", 188, "active", "358|778,0"), ("kill", [10305], 999),
          ("state", 188, "finished")],
    173: [("goto", 10290), ("talk", 846, [3150, 3152, 3154]), ("state", 173, "active", "332|720,0"), ("talk", 846, []),
          ("state", 173, "active", "346|750,0"), ("goto", 10307), ("state", 173, "finished"), ("items", {384: -3})],
    172: [("goto", 10295), ("talk", 843, [3118, 3120]), ("state", 172, "active", "329|701,0;713,0"),
          ("kill", [10295, 10297, 10288, 10290, 10344, 10345], 973), ("state", 172, "active", "329|701,1;713,0"),
          ("goto", 10295), ("talk", 843, []), ("state", 172, "finished")],
    174: [("goto", 10307), ("talk", 847, [3158, 3159]), ("state", 174, "active"),
          ("kill", [10338, 10339, 10343, 10346, 10348], 976), ("kill", [10295, 10297, 10288, 10290], 974),
          ("kill", [10277, 10278, 10280, 10281, 10282, 10286, 10287], 971),
          ("kill", [10303, 10306, 10307, 10308, 10309, 10310], 980), ("state", 174, "finished"), ("items", {8536: 1})],
    179: [("goto", 10307), ("talk", 855, [3208]), ("state", 179, "active"), ("goto", 10281), ("talk", 861, []),
          ("state", 179, "active", "345|747,0;748,0;749,0;751,0"),  # dans l'ordre : le pont avant la sortie ne compte pas
          ("goto", 10317), ("talk", 860, []), ("goto", 10281), ("talk", 861, []), ("goto", 10341), ("talk", 862, []),
          ("state", 179, "active", "345|747,1;748,1;749,1;751,0"), ("goto", 10307), ("talk", 855, []), ("state", 179, "finished")],
    180: [("goto", 10307), ("talk", 855, [3240]), ("state", 180, "active"), ("goto", 10286), ("talk", 858, []),
          ("goto", 10317), ("talk", 859, []), ("goto", 10302), ("talk", 848, []),
          ("state", 180, "active", "347|752,1;753,1;754,1;755,0"), ("goto", 10307), ("talk", 855, []),
          ("state", 180, "finished"), ("items", {8535: 1})],
    181: [("goto", 10295), ("talk", 856, [3213, 3216, 3217, 3218, 3219, 3221, 3222]), ("state", 181, "active", "343|745,0"),
          ("goto", 10297), ("talk", 857, [3223, 3224, 3226]), ("state", 181, "active", "342|744,0"),
          ("goto", 10286), ("talk", 858, []), ("state", 181, "finished"), ("items", {8528: 0})],
    182: [("goto", 10297), ("talk", 857, [3227, 3229, 3230, 3231]), ("state", 182, "active"),
          ("goto", 10317), ("talk", 859, [3232]), ("state", 182, "finished"), ("items", {8529: 0})],
    191: [("goto", 10303), ("talk", 880, [3335]), ("fight",), ("state", 191, "finished"), ("items", {8534: 1})],
    193: [("goto", 10332), ("talk", 884, [3349]), ("fight",), ("state", 193, "active", "365|793,1;794,0"),
          ("talk", 884, []), ("state", 193, "finished"), ("items", {8545: 1})],
    43: [("goto", 7423), ("talk", 524, [1878]), ("fight",), ("state", 43, "finished")],
}


class Failure(Exception):
    """La quête ne peut pas continuer."""


def prepare() -> None:
    db.require_test()
    levels = ", ".join(f"SPELL_LVL_{n} = {db.sql_str(DEADLY_SPELL)}" for n in range(1, 7))
    db.query(f"UPDATE SPELL SET {levels} WHERE SPELL_ID = 161")
    db.ensure_account(ACCOUNT, ACCOUNT)
    xp = db.query("SELECT EXPERIENCE FROM PLAYER_XP WHERE PLAYER_LEVEL = 10")[0][0]
    statements = [
        f"UPDATE ACCOUNT SET PERMISSIONS = 1023 WHERE USERNAME = '{ACCOUNT}'",
        f"DELETE FROM PLAYER_QUEST WHERE PLAYER_ID = {PLAYER_ID}",
        f"DELETE FROM PLAYER_ITEM WHERE PLAYER_ID = {PLAYER_ID}", f"DELETE FROM PLAYER_SPELL WHERE PLAYER_ID = {PLAYER_ID}",
        f"DELETE FROM PLAYER WHERE PLAYER_ID = {PLAYER_ID}",
        "INSERT INTO PLAYER (PLAYER_ID, ACCOUNT_ID, SERVER_ID, PLAYER_NAME, RACE, SEX, COLOR1, COLOR2, COLOR3, PLAYER_LEVEL, "
        "PLAYER_STATS, MAP_ID, CELL_ID, CHANNELS, BOOST_POINTS, SPELL_POINTS, LIFE_POINTS, PLAYER_EXPERIENCE, "
        f"SAVED_MAP_ID, SAVED_CELL_ID, PLAYER_KAMAS) SELECT {PLAYER_ID}, ACCOUNT_ID, 1, '{NAME}', 9, 0, -1, -1, -1, 10, "
        f"'b:1ugo;', 10300, 320, 'i*p#$%!?:', 0, 0, 60000, {xp}, 10300, 320, 1000 FROM ACCOUNT WHERE USERNAME = '{ACCOUNT}'",
        f"INSERT INTO PLAYER_SPELL (PLAYER_ID, SPELL_ID, CLASS_SPELL, SPELL_LEVEL, SPELL_POSITION) VALUES ({PLAYER_ID}, 161, 1, 6, 1)",
    ] + [
        "INSERT INTO PLAYER_ITEM (PLAYER_ID, ITEM_ENTRY_ID, ITEM_TEMPLATE_ID, ITEM_EFFECTS, QUANTITY, POSITION) "
        f"VALUES ({PLAYER_ID}, {n}, {item}, '', {qty}, -1)" for n, (item, qty) in enumerate(ITEMS.items(), 1)
    ]
    db.query(";".join(statements))
    print(f"OK : {NAME} prêt dans {db.DB} (niveau 10, objets {ITEMS})")


class Tester:
    def __init__(self, args, log):
        self.log = log
        args.user, args.password, args.name = ACCOUNT, ACCOUNT, NAME
        self.bot = testkit.connect(args, log, fight_timeout=240)

    def goto(self, mid: int) -> None:
        bot = self.bot
        game_map = bot.world.map(mid)
        cell = max(sorted(game_map.walkable - set(game_map.triggers)), key=lambda c: min(len(game_map.reachable(c)), 100))
        bot.c.send(f"BAgoto map {mid} cell {cell} --force")
        if bot.map.id == mid:
            bot.drain(1.0)
        else:
            bot.wait("GDM|", timeout=6)
        bot.refresh_map()
        bot.drain(0.5)

    def talk(self, template: int, path: list[int]) -> None:
        bot = self.bot
        sprite = bot.npc(template)
        if sprite is None:
            raise Failure(f"PNJ {template} absent de la carte {bot.map.id}")
        bot.approach(bot.sprites[sprite][0])
        bot.c.send(f"DC{sprite}")
        for step in range(len(path) + 1):
            p = bot.wait("DQ", "DCE", "DV", "GJK", timeout=6)
            if p.startswith("GJK"):  # combat lancé par la réponse (FIGHT)
                bot.on_packet(p)
                return
            if p.startswith("DV"):
                if step < len(path):
                    raise Failure(f"PNJ {template} : dialogue fermé avant la réponse {path[step]}")
                return
            if not p.startswith("DQ"):
                raise Failure(f"PNJ {template} sur {bot.map.id} : pas de dialogue ({p})")
            question = p[2:].split("|")[0].split(";")[0]
            offered = [int(r) for r in (p[2:].split("|") + [""])[1].split(";") if r]
            self.log(f"  PNJ {template} : question {question}, réponses {offered}")
            if step == len(path):
                bot.c.send("DV")
                bot.drain(1.0)
                return
            if path[step] not in offered:
                bot.c.send("DV")
                raise Failure(f"PNJ {template} : question {question} sans la réponse {path[step]} ({offered})")
            bot.c.send(f"DR{question}|{path[step]}")
        bot.drain(1.0)

    def fight(self) -> None:
        bot = self.bot
        if bot.fight is None:
            try:
                bot.wait("GJK", timeout=6)
            except net.ProtocolError:
                raise Failure(f"aucun combat lancé sur {bot.map.id}")
        if not bot.run_fight():
            raise Failure(f"combat perdu sur {bot.map.id}")
        bot.drain(1.5)

    def kill(self, maps: list[int], monster: int) -> None:
        """Combat un groupe qui contient le monstre, sur la première carte de la liste où il y en a un."""
        bot = self.bot
        for _ in range(3):
            for mid in maps:
                self.goto(mid)
                groups = [c for c, t, name in bot.sprites.values()
                          if t == SPRITE_MONSTER_GROUP and str(monster) in name.split(",")]
                if not groups:
                    continue
                try:
                    bot.approach(groups[0])
                    bot.move_to(groups[0], allow_occupied_goal=True)
                    bot.drain(2.0)
                except FightStarted:
                    pass
                if bot.fight is None:
                    continue
                self.log(f"  combat contre un groupe avec le monstre {monster} sur {mid}")
                self.fight()
                return
            bot.drain(10.0)  # groupes battus : ils reviennent
        raise Failure(f"aucun groupe avec le monstre {monster} sur {maps}")

    def state(self, quest: int) -> tuple[str, str]:
        bot = self.bot
        bot.c.send("QL")
        states = {e.split(";")[0]: e.split(";")[1] for e in bot.wait("QL", timeout=5)[3:].split("|") if e}
        state = {"0": "active", "1": "finished"}.get(states.get(str(quest)), "none")
        bot.c.send(f"QS{quest}")
        step = bot.wait("QS", timeout=5) if state != "none" else ""
        return state, "|".join(step[2:].split("|")[1:3])


def run(tester: Tester, quest: int, check) -> None:
    bot = tester.bot
    before = {}
    for action in SCENARIOS[quest]:
        kind = action[0]
        if kind == "goto":
            tester.goto(action[1])
        elif kind == "talk":
            if not before:
                before = {i: bot.count(i) for i in (8528, 8529, 8534, 8535, 8536, 8537, 8545, 6897, *ITEMS)}
            tester.talk(action[1], action[2])
            if bot.fight is not None:
                tester.fight()
        elif kind == "fight":
            tester.fight()
        elif kind == "kill":
            tester.kill(action[1], action[2])
        elif kind == "state":
            state, step = tester.state(action[1])
            wanted = action[2] + (f" {action[3]}" if len(action) > 3 else "")
            got = state + (f" {step}" if len(action) > 3 else "")
            check(got == wanted, f"quête {quest} : {got}" + ("" if got == wanted else f" (attendu {wanted})"))
            if got != wanted:
                raise Failure(f"quête {quest} arrêtée")
        elif kind == "items":
            for item, delta in action[1].items():
                got = bot.count(item) - before[item]
                check(got == delta, f"quête {quest} : objet {item} {got:+d}" + ("" if got == delta else f" (attendu {delta:+d})"))


def main() -> int:
    ap = testkit.parser(__doc__)
    ap.add_argument("--prepare", action="store_true", help="prépare le personnage (serveur de test arrêté)")
    ap.add_argument("--only", help="quêtes à faire, ex. « 183,184 » (ordre des scénarios gardé)")
    args = ap.parse_args()
    if args.prepare:
        prepare()
        return 0
    db.require_test()
    wanted = {int(q) for q in args.only.split(",")} if args.only else set(SCENARIOS)
    log = testkit.logger()
    problems, check = testkit.checker(log)
    done = []
    try:
        tester = Tester(args, log)
    except net.ProtocolError as e:
        return testkit.finish([str(e)], "")
    for quest in [q for q in SCENARIOS if q in wanted]:
        log(f"--- quête {quest}")
        try:
            run(tester, quest, check)
            done.append(quest)
        except (Failure, net.ProtocolError, FightStarted) as e:
            check(False, f"quête {quest} : {e}")
            if tester.bot.fight is not None:
                break  # combat en cours : le reste ne peut pas suivre
    tester.bot.c.close()
    return testkit.finish(problems, f"{len(done)} quêtes faites de bout en bout : {', '.join(map(str, done))}")


if __name__ == "__main__":
    sys.exit(main())
