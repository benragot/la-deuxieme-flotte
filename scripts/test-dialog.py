#!/usr/bin/env python3
"""Testeur de dialogue PNJ, headless (aucune interface graphique) : quêtes, voyages, entrées de donjon.

Le personnage de test (« Bug-Testeur », compte `bot`, jamais un personnage de l'humain) marche jusqu'au PNJ,
ouvre le dialogue et suit un chemin « question:réponse » : chaque question reçue (DQ) doit être celle attendue
et proposer la réponse choisie. Contrôles ensuite : objets gagnés/perdus (OAKO, OQ, OR), XP et kamas (As),
carte d'arrivée (GDM) après un téléport.

Exemples (serveur lancé ; instance de test : REALM_PORT=14444 DB_NAME=araknemu_flotte_test FLAVOR=flotte) :
  # quête de Gertrude : proposition puis acceptation -> quête 1001 en cours dans « Tes quêtes »
  python3 -I scripts/test-dialog.py --npc 9001 --path 90150:90153 --end 90153 --quest 1001:active
  # rendu : objets consommés, récompenses, XP (220 x RATE_QUEST_XP=50) et kamas
  python3 -I scripts/test-dialog.py --npc 9001 --path 90155:90158,90156:90160 --end 90157 \\
      --items 50001:-5,50015:+1,50014:+2 --quest 1001:finished --xp 11000 --kamas 90
  # simple vérification de la question d'ouverture
  python3 -I scripts/test-dialog.py --npc 9002 --path 90205 --map 10175
  # une seule réponse (entrée de donjon…) : PNJ, objets et arrivée attendus sont lus dans la base
  python3 -I scripts/test-dialog.py --response 2801
Pour préparer l'inventaire : scripts/give-items.py (serveur ARRÊTÉ).
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dofusbot import db, net, testkit  # noqa: E402


def response_plan(rid: int) -> tuple[dict[int, tuple[int, int]], dict[int, int], dict[int, tuple[int, int]]]:
    """Réponse proposée dès l'ouverture d'un dialogue : PNJ (carte -> modèle, question), variations d'objets
    attendues, arrivée attendue selon la carte du PNJ (0 = toutes), d'après NPC_RESPONSE_ACTION."""
    actions = {a: args for a, args in db.query(f"SELECT ACTION, ARGUMENTS FROM NPC_RESPONSE_ACTION WHERE RESPONSE_ID = {rid}")}
    items: dict[int, int] = {}
    if "REM_OBJECT" in actions:  # objet,quantité,exigé
        item, qty = (actions["REM_OBJECT"].split(",") + ["1"])[:2]
        items[int(item)] = -int(qty or 1)
    for action, sign in (("REM_OBJECTS", -1), ("ADD_OBJECTS", 1)):  # objet,quantité;…
        for part in filter(None, actions.get(action, "").split(";")):
            item, qty = (part.split(",") + ["1"])[:2]
            items[int(item)] = items.get(int(item), 0) + sign * int(qty or 1)
    targets = {}
    for part in filter(None, actions.get("TELEPORT", "").split(";")):
        source, _, target = part.rpartition(">")  # « carte,case » ou « carte du PNJ>carte,case;… »
        targets[int(source or 0)] = tuple(int(v) for v in target.split(",")[:2])
    if not items and not targets:
        raise SystemExit(f"Réponse {rid} : aucun effet vérifiable ici (actions {actions}) ; utiliser --npc et --path avec un contrôle")
    npcs = {int(m): (int(t), int(q)) for m, t, q in db.query(
        "SELECT n.MAP_ID, n.NPC_TEMPLATE_ID, q.QUESTION_ID FROM NPC_QUESTION q "
        "JOIN NPC n ON FIND_IN_SET(q.QUESTION_ID, REPLACE(n.QUESTIONS, ';', ',')) "
        f"WHERE FIND_IN_SET('{rid}', REPLACE(q.RESPONSE_IDS, ';', ','))")}
    if targets and 0 not in targets:  # réponse cachée sur les autres cartes
        npcs = {m: v for m, v in npcs.items() if m in targets}
    if not npcs:
        raise SystemExit(f"Aucun PNJ ne pose directement une question proposant la réponse {rid}")
    return npcs, items, targets


def main() -> int:  # noqa: C901
    ap = testkit.parser(__doc__)
    ap.add_argument("--response", type=int, help="teste cette réponse (au lieu de --npc, --path et des contrôles)")
    ap.add_argument("--npc", type=int, help="NPC_ID (= modèle pour les PNJ de flavor)")
    ap.add_argument("--path",
                    help="« q:r,q:r,… » questions attendues et réponses choisies ; une question seule en dernier = "
                         "on vérifie la question puis on quitte le dialogue")
    ap.add_argument("--end", type=int, help="question attendue après la dernière réponse")
    ap.add_argument("--items", default="", help="variations attendues « objet:+n,objet:-n »")
    ap.add_argument("--xp", type=int, help="XP gagnée attendue (exacte)")
    ap.add_argument("--kamas", type=int, help="kamas gagnés attendus (exacts)")
    ap.add_argument("--quest", help="état attendu dans « Tes quêtes » (QL/QS) : « id:active », « id:finished » ou « id:none »")
    ap.add_argument("--objectives", help="avec --quest id:active : objectifs attendus, ex. « 1,0,0 » (1 = coché)")
    ap.add_argument("--map", type=int, help="carte attendue à la fin (téléport)")
    args = ap.parse_args()
    if args.response:
        if args.npc or args.path or args.end or args.items or args.quest or args.map:
            ap.error("--response déduit tout de la base : sans --npc, --path, --end, --items, --quest ni --map")
        npcs, expected, targets = response_plan(args.response)
        steps = [(None, args.response)]  # question connue une fois la carte du PNJ atteinte
    else:
        if not (args.npc and args.path):
            ap.error("--npc et --path requis (ou --response)")
        steps = [(int(q), int(r) if r else None) for q, _, r in (part.partition(":") for part in args.path.split(","))]
        expected = {int(i): int(delta) for i, delta in (part.split(":") for part in filter(None, args.items.split(",")))}
        if any(r is None for _, r in steps[:-1]):
            ap.error("--path : seule la dernière question peut être sans réponse")
        if steps[-1][1] is not None and not (args.end or expected or args.quest or args.map
                                             or args.xp is not None or args.kamas is not None):
            ap.error("rien ne prouverait que la dernière réponse a marché : ajouter --end, --items, --quest, --xp, --kamas ou --map")
        rows = db.query(f"SELECT MAP_ID, NPC_TEMPLATE_ID FROM NPC WHERE NPC_ID = {args.npc}")
        if not rows:
            raise SystemExit(f"PNJ {args.npc} absent de la table NPC")
        npcs, targets = {int(rows[0][0]): (int(rows[0][1]), None)}, {}
    if args.objectives and not (args.quest or "").endswith(":active"):
        ap.error("--objectives exige --quest id:active")
    log = testkit.logger()

    try:
        bot = testkit.connect(args, log)
        if bot.map.id not in npcs:
            log(f"trajet carte {bot.map.id} -> {sorted(npcs)}")
            if not bot.travel(set(npcs)):
                print(f"ÉCHEC : carte du PNJ {sorted(npcs)} inatteignable depuis {bot.map.id}")
                return 1
        npc_map = bot.map.id
        template, question = npcs[npc_map]
        if args.response:
            steps = [(question, args.response)]
        target = targets.get(npc_map) or targets.get(0) or ((args.map, None) if args.map else None)
        missing = {i: -d for i, d in expected.items() if bot.count(i) < -d}
        if missing:
            print(f"ÉCHEC : {args.name} n'a pas les objets exigés {missing} ; serveur arrêté : python3 -I scripts/give-items.py "
                  f"--name {args.name} --items {','.join(map(str, missing))} --quantity {max(missing.values())}")
            return 1
        npc = bot.go_npc(template)
        before = {iid: bot.count(iid) for iid in expected}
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
        if target:
            try:
                bot.refresh_map()
            except net.ProtocolError:
                pass
        after = {iid: bot.count(iid) for iid in expected}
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
        if args.objectives and state == "active":
            got = ",".join(o.split(",")[1] for o in quest_step.split("|")[2].split(";"))
            if got != args.objectives:
                problems.append(f"objectifs {got}, {args.objectives} attendus")
    if target and (end_map != target[0] or target[1] not in (None, end_cell)):
        problems.append(f"arrivée carte {end_map} case {end_cell}, attendue {target} (départ {npc_map})")
    return testkit.finish(
        problems, (f"réponse {args.response} (PNJ {template}, carte {npc_map})" if args.response else
                   f"dialogue {args.path} du PNJ {args.npc}")
        + (f" ; objets {', '.join(f'{i}:{after[i] - before[i]:+d}' for i in expected)}" if expected else "")
        + (f" ; XP +{xp1 - xp0}" if args.xp is not None else "")
        + (f" ; kamas +{kamas1 - kamas0}" if args.kamas is not None else "")
        + (f" ; quête {args.quest}" if args.quest else "")
        + (f" ; carte {end_map} case {end_cell}" if target else ""))


if __name__ == "__main__":
    sys.exit(main())
