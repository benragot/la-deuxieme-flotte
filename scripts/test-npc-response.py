#!/usr/bin/env python3
"""Testeur de réponse PNJ, headless (aucune interface graphique) : vérifie qu'une réponse de dialogue agit.

Construit sur le bot (`scripts/dofusbot/`). Le personnage de test (« Bug-Testeur », compte `bot`, jamais un
personnage de l'humain) marche jusqu'à la carte du PNJ qui propose la réponse, ouvre le dialogue, vérifie que la
réponse est proposée, la choisit puis contrôle les effets attendus d'après NPC_RESPONSE_ACTION :
  - TELEPORT map,cellule -> arrivée sur la carte (GDM) ;
  - REM_OBJECT objet,qté -> la quantité de l'objet baisse (OQ / OR).
Si la réponse exige un objet (clef de donjon) que le testeur n'a pas : donner l'objet d'abord, serveur ARRÊTÉ,
  python3 -I scripts/give-items.py --name Bug-Testeur --items <objet> --quantity 2

Usage (serveur lancé) :
  python3 -I scripts/test-npc-response.py --response 2801 [--name Bug-Testeur] [-v]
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


def response_context(rid: int):
    actions = {a: args for a, args in db.query(
        f"SELECT ACTION, ARGUMENTS FROM NPC_RESPONSE_ACTION WHERE RESPONSE_ID = {rid}")}
    if not actions:
        raise SystemExit(f"Réponse {rid} sans action dans NPC_RESPONSE_ACTION (elle ne fera rien en jeu)")
    questions = [int(q) for (q,) in db.query(
        f"SELECT QUESTION_ID FROM NPC_QUESTION WHERE FIND_IN_SET('{rid}', REPLACE(RESPONSE_IDS, ';', ','))")]
    npcs = []
    for q in questions:
        npcs += [(int(m), int(c), int(t), q) for m, c, t in db.query(
            "SELECT MAP_ID, CELL_ID, NPC_TEMPLATE_ID FROM NPC "
            f"WHERE FIND_IN_SET('{q}', REPLACE(QUESTIONS, ';', ','))")]
    if not npcs:
        raise SystemExit(f"Aucun PNJ ne pose directement une question proposant la réponse {rid} "
                         f"(questions {questions}) : seules les questions initiales sont assignées aux PNJ")
    return actions, npcs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--response", type=int, required=True)
    ap.add_argument("--user", default="bot")
    ap.add_argument("--password", default="bot")
    ap.add_argument("--name", default="Bug-Testeur")
    ap.add_argument("-v", "--verbose", action="store_true", help="affiche tous les paquets")
    args = ap.parse_args()
    t0 = time.monotonic()

    def log(msg):
        print(f"[{int(time.monotonic() - t0):4d}s] {msg}", flush=True)

    actions, npcs = response_context(args.response)
    log(f"réponse {args.response} : actions {actions} ; PNJ (carte, case, modèle, question) {npcs}")
    rem = actions.get("REM_OBJECT")
    item, qty = (int(rem.split(",")[0]), int((rem.split(",") + ["1"])[1] or 1)) if rem else (None, 0)
    target = tuple(int(v) for v in actions["TELEPORT"].split(",")[:2]) if "TELEPORT" in actions else None

    try:
        conn = net.connect_game(args.user, args.password, log=log if args.verbose else None)
        player_id, ask = net.select_or_create(conn, args.name)
        bot = Bot(conn, player_id, World(), log=log)
        bot.on_packet(ask)
        bot.enter_game()
        if item is not None:
            have = sum(i.quantity for i in bot.items.values() if i.template == item)
            if have < qty:
                print(f"ÉCHEC : {args.name} n'a pas l'objet {item} exigé ({have}/{qty}) ; serveur arrêté : "
                      f"python3 -I scripts/give-items.py --name {args.name} --items {item} --quantity 2")
                return 1
            log(f"objet {item} : {have} en inventaire")
        npc_maps = {m for m, _, _, _ in npcs}
        if bot.map.id not in npc_maps:
            log(f"trajet carte {bot.map.id} -> {sorted(npc_maps)}")
            if not bot.travel(npc_maps):
                print(f"ÉCHEC : carte du PNJ {sorted(npc_maps)} inatteignable depuis {bot.map.id}")
                return 1
        templates = {t: q for m, _, t, q in npcs if m == bot.map.id}
        npc = next((sid for sid, (_, t, name) in bot.sprites.items()
                    if t == SPRITE_NPC and name.isdigit() and int(name) in templates), None)
        if npc is None:
            print(f"ÉCHEC : PNJ {sorted(templates)} absent des sprites de la carte {bot.map.id}")
            return 1
        question = templates[int(bot.sprites[npc][2])]
        npc_cell = bot.sprites[npc][0]
        for cell in sorted(bot.map.reachable(bot.cell, blocked=bot.occupied()),
                           key=lambda c: bot.map.distance(c, npc_cell))[:3]:
            if bot.move_to(cell):
                break
        before = sum(i.quantity for i in bot.items.values() if i.template == item) if item else 0
        start_map = bot.map.id
        bot.c.send(f"DC{npc}")
        dq = bot.wait("DQ", "DCE", "BN", timeout=5)
        offered = dq[2:].split("|")[1].split(";") if dq.startswith("DQ") and "|" in dq else []
        log(f"dialogue : {dq}")
        if not dq.startswith(f"DQ{question}") or str(args.response) not in offered:
            bot.c.send("DV")
            print(f"ÉCHEC : réponse {args.response} non proposée (attendu question {question}, reçu {dq})")
            return 1
        bot.c.send(f"DR{question}|{args.response}")
        bot.drain(2.0)
        if target is not None:
            try:
                bot.refresh_map()
            except net.ProtocolError:
                pass
        after = sum(i.quantity for i in bot.items.values() if i.template == item) if item else 0
        end_map, end_cell = bot.map.id, bot.cell
        bot.c.close()
    except net.ProtocolError as e:
        print(f"ÉCHEC : {e}")
        return 1

    problems = []
    if target is not None and end_map != target[0]:
        problems.append(f"pas de téléport : carte {end_map} (départ {start_map}), attendue {target[0]}")
    if item is not None and before - after != qty:
        problems.append(f"objet {item} : {before} -> {after}, {qty} retiré(s) attendu(s)")
    if problems:
        print("ÉCHEC : " + " ; ".join(problems))
        return 1
    print(f"OK : réponse {args.response} appliquée"
          + (f", téléporté carte {end_map} case {end_cell}" if target else "")
          + (f", objet {item} {before} -> {after}" if item else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
