#!/usr/bin/env python3
"""Testeur de dialogue PNJ, headless (aucune interface graphique) : quêtes, voyages, entrées de donjon.

Le personnage de test (« Bug-Testeur », compte `bot`, jamais un personnage de l'humain) marche jusqu'au PNJ,
ouvre le dialogue et suit un chemin « question:réponse » : chaque question reçue (DQ) doit être celle attendue
et proposer la réponse choisie. Contrôles ensuite : objets gagnés/perdus (OAKO, OQ, OR), XP et kamas (As),
carte d'arrivée (GDM) après un téléport.

Exemples (serveur lancé ; instance de test : REALM_PORT=14444 DB_NAME=araknemu_flotte_test FLAVOR=flotte) :
  # quête de Gertrude : proposition puis acceptation -> quête 1001 en cours dans « Tes quêtes »
  python3 -I scripts/test-dialog.py --npc 9001 --path 90150:90150,90151:90151,90152:90153 --end 90153 --quest 1001:active
  # rendu : objets consommés, récompenses, XP et kamas
  python3 -I scripts/test-dialog.py --npc 9001 --path 90155:90158,90156:90160 --end 90157 \\
      --items 50001:-5,50015:+1,50014:+2 --quest 1001:finished --xp 220 --kamas 90
  # simple vérification de la question d'ouverture
  python3 -I scripts/test-dialog.py --npc 9002 --path 90205 --map 10175
Pour préparer l'inventaire : scripts/give-items.py (serveur ARRÊTÉ).
"""
from __future__ import annotations

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dofusbot import db, net  # noqa: E402
from dofusbot.bot import SPRITE_NPC, Bot  # noqa: E402
from dofusbot.world import World  # noqa: E402


def count(bot: Bot, template: int) -> int:
    return sum(i.quantity for i in bot.items.values() if i.template == template)


def main() -> int:  # noqa: C901
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--npc", type=int, required=True, help="NPC_ID (= modèle pour les PNJ de flavor)")
    ap.add_argument("--path", required=True,
                    help="« q:r,q:r,… » questions attendues et réponses choisies ; une question seule en dernier = "
                         "on vérifie la question puis on quitte le dialogue")
    ap.add_argument("--end", type=int, help="question attendue après la dernière réponse")
    ap.add_argument("--items", default="", help="variations attendues « objet:+n,objet:-n »")
    ap.add_argument("--xp", type=int, help="XP gagnée attendue (exacte)")
    ap.add_argument("--kamas", type=int, help="kamas gagnés attendus (exacts)")
    ap.add_argument("--quest", help="état attendu dans « Tes quêtes » (QL/QS) : « id:active », « id:finished » ou « id:none »")
    ap.add_argument("--objectives", help="avec --quest id:active : objectifs attendus, ex. « 1,0,0 » (1 = coché)")
    ap.add_argument("--map", type=int, help="carte attendue à la fin (téléport)")
    ap.add_argument("--user", default="bot")
    ap.add_argument("--password", default="bot")
    ap.add_argument("--name", default="Bug-Testeur")
    ap.add_argument("-v", "--verbose", action="store_true", help="affiche tous les paquets")
    args = ap.parse_args()
    t0 = time.monotonic()

    def log(msg):
        print(f"[{int(time.monotonic() - t0):4d}s] {msg}", flush=True)

    rows = db.query(f"SELECT MAP_ID, CELL_ID, NPC_TEMPLATE_ID FROM NPC WHERE NPC_ID = {args.npc}")
    if not rows:
        raise SystemExit(f"PNJ {args.npc} absent de la table NPC")
    npc_map, _, template = (int(v) for v in rows[0])
    steps = []
    for part in args.path.split(","):
        q, _, r = part.partition(":")
        steps.append((int(q), int(r) if r else None))
    expected = {}
    for part in filter(None, args.items.split(",")):
        iid, delta = part.split(":")
        expected[int(iid)] = int(delta)

    if db.ensure_account(args.user, args.password):
        log(f"compte {args.user} créé")
    try:
        conn = net.connect_game(args.user, args.password, log=log if args.verbose else None)
        player_id, ask = net.select_or_create(conn, args.name)
        bot = Bot(conn, player_id, World(), log=log)
        bot.on_packet(ask)
        bot.enter_game()
        bot.drain(1.0)
        if bot.map.id != npc_map:
            log(f"trajet carte {bot.map.id} -> {npc_map}")
            if not bot.travel({npc_map}):
                print(f"ÉCHEC : carte du PNJ {npc_map} inatteignable depuis {bot.map.id}")
                return 1
        npc = next((sid for sid, (_, t, name) in bot.sprites.items()
                    if t == SPRITE_NPC and name.isdigit() and int(name) == template), None)
        if npc is None:
            print(f"ÉCHEC : PNJ (modèle {template}) absent des sprites de la carte {bot.map.id}")
            return 1
        npc_cell = bot.sprites[npc][0]
        for cell in sorted(bot.map.reachable(bot.cell, blocked=bot.occupied()),
                           key=lambda c: bot.map.distance(c, npc_cell))[:3]:
            if bot.move_to(cell):
                break
        before = {iid: count(bot, iid) for iid in expected}
        xp0, kamas0 = bot.xp, bot.kamas
        bot.c.send(f"DC{npc}")
        dq = bot.wait("DQ", "DCE", "BN", timeout=5)
        for i, (q, r) in enumerate(steps):
            offered = dq[2:].split("|")[1].split(";") if dq.startswith("DQ") and "|" in dq else []
            got = dq[2:].split("|")[0].split(";")[0] if dq.startswith("DQ") else dq
            log(f"question {got}, réponses {offered}")
            if got != str(q):
                bot.c.send("DV")
                print(f"ÉCHEC : étape {i + 1} : question {q} attendue, reçu {dq}")
                return 1
            if r is None:
                bot.c.send("DV")
                bot.drain(0.5)
                break
            if str(r) not in offered:
                bot.c.send("DV")
                print(f"ÉCHEC : étape {i + 1} : réponse {r} non proposée par la question {q} ({offered})")
                return 1
            bot.c.send(f"DR{q}|{r}")
            last = i == len(steps) - 1
            if not last or args.end:
                dq = bot.wait("DQ", "DV", timeout=5)
            if last and args.end:
                got = dq[2:].split("|")[0].split(";")[0] if dq.startswith("DQ") else dq
                if got != str(args.end):
                    print(f"ÉCHEC : question {args.end} attendue après la dernière réponse, reçu {dq}")
                    return 1
                log(f"question finale {got}")
                bot.c.send("DV")
        bot.drain(2.0)
        if args.map is not None:
            try:
                bot.refresh_map()
            except net.ProtocolError:
                pass
        after = {iid: count(bot, iid) for iid in expected}
        end_map, end_cell = bot.map.id, bot.cell
        xp1, kamas1 = bot.xp, bot.kamas
        quest_list, quest_step = "", ""
        if args.quest:
            bot.c.send("QL")
            quest_list = bot.wait("QL", timeout=5)
            log(f"liste des quêtes : {quest_list}")
            if args.quest.endswith(":active"):
                bot.c.send(f"QS{args.quest.split(':')[0]}")
                quest_step = bot.wait("QS", timeout=5)
                log(f"étape : {quest_step}")
        bot.c.close()
    except net.ProtocolError as e:
        print(f"ÉCHEC : {e}")
        return 1

    problems = []
    for iid, delta in expected.items():
        if after[iid] - before[iid] != delta:
            problems.append(f"objet {iid} : {before[iid]} -> {after[iid]} ({delta:+d} attendu)")
    if args.xp is not None and xp1 - xp0 != args.xp:
        problems.append(f"XP {xp0} -> {xp1} (+{args.xp} attendu)")
    if args.kamas is not None and kamas1 - kamas0 != args.kamas:
        problems.append(f"kamas {kamas0} -> {kamas1} (+{args.kamas} attendu)")
    if args.quest:
        qid, _, wanted = args.quest.partition(":")
        states = {e.split(";")[0]: e.split(";")[1] for e in quest_list[3:].split("|") if e}
        state = {"0": "active", "1": "finished"}.get(states.get(qid), "none")
        if state != wanted:
            problems.append(f"quête {qid} : état {state}, {wanted} attendu")
        if args.objectives and quest_step:
            got = ",".join(o.split(",")[1] for o in quest_step.split("|")[2].split(";"))
            if got != args.objectives:
                problems.append(f"objectifs {got}, {args.objectives} attendus")
    if args.map is not None and end_map != args.map:
        problems.append(f"carte {end_map}, {args.map} attendue")
    if problems:
        print("ÉCHEC : " + " ; ".join(problems))
        return 1
    print(f"OK : dialogue {args.path} du PNJ {args.npc}"
          + (f" ; objets {', '.join(f'{i}:{after[i] - before[i]:+d}' for i in expected)}" if expected else "")
          + (f" ; XP +{xp1 - xp0}" if args.xp is not None else "")
          + (f" ; kamas +{kamas1 - kamas0}" if args.kamas is not None else "")
          + (f" ; quête {args.quest}" if args.quest else "")
          + (f" ; carte {end_map} case {end_cell}" if args.map is not None else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
