#!/usr/bin/env python3
"""Testeur de boutique PNJ, headless (aucune interface graphique) : achat, parchemin de sort, revente de ressource.

Construit sur le bot (`scripts/dofusbot/`). Le personnage de test (« Bug-Testeur », compte `bot`, jamais un
personnage de l'humain) marche jusqu'au PNJ marchand, ouvre « Acheter/Vendre » (ER0), puis :
  1. vérifie que la boutique (EL) propose l'objet --buy, l'achète (EB) et contrôle le prix payé (ITEM_TEMPLATE.PRICE) ;
  2. si l'objet est un parchemin de sort (effet 604), l'utilise (OU) : le sort doit être appris (SL/SUK), ou refusé
     par « Im17 » (cantLearnSpell) quand la condition de classe (PG=n) ne correspond pas (--expect-refused) ;
  3. revend --sell-qty ressource(s) --sell (ES) et contrôle le gain : prix × --sell-rate (arrondi inférieur) × quantité.
Kamas et ressources à donner d'abord, serveur ARRÊTÉ :
  python3 -I scripts/give-items.py --name Bug-Testeur --items 50001 --quantity 10 --kamas 50000

Usage (serveur lancé) :
  python3 -I scripts/test-npc-store.py --npc 9004 --buy 10506 --sell 50001 --sell-rate 1.0 [-v]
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

LEARN_SPELL = "25c"


def main() -> int:  # noqa: C901
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--npc", type=int, required=True, help="modèle du PNJ marchand (NPC_TEMPLATE_ID)")
    ap.add_argument("--buy", type=int, help="objet à acheter (modèle)")
    ap.add_argument("--expect-refused", action="store_true", help="le parchemin doit être refusé (autre classe)")
    ap.add_argument("--sell", type=int, help="ressource à revendre (modèle, déjà dans l'inventaire)")
    ap.add_argument("--sell-qty", type=int, default=5)
    ap.add_argument("--sell-rate", type=float, default=1.0, help="economy.npc.resourceSellPriceMultiplier attendu")
    ap.add_argument("--user", default="bot")
    ap.add_argument("--password", default="bot")
    ap.add_argument("--name", default="Bug-Testeur")
    ap.add_argument("-v", "--verbose", action="store_true", help="affiche tous les paquets")
    args = ap.parse_args()
    t0 = time.monotonic()

    def log(msg):
        print(f"[{int(time.monotonic() - t0):4d}s] {msg}", flush=True)

    npcs = [(int(m), int(c)) for m, c in db.query(f"SELECT MAP_ID, CELL_ID FROM NPC WHERE NPC_TEMPLATE_ID = {args.npc}")]
    if not npcs:
        raise SystemExit(f"PNJ {args.npc} absent de la table NPC")
    prices = {int(i): (int(p), e) for i, p, e in db.query(
        "SELECT ITEM_TEMPLATE_ID, PRICE, IFNULL(ITEM_EFFECTS, '') FROM ITEM_TEMPLATE WHERE ITEM_TEMPLATE_ID IN "
        f"({','.join(str(i) for i in (args.buy, args.sell) if i) or '0'})")}
    spell = None
    if args.buy:
        eff = [e.split("#") for e in prices[args.buy][1].split(",") if e.startswith(LEARN_SPELL + "#")]
        spell = int(eff[0][3], 16) if eff else None
    problems = []
    if db.ensure_account(args.user, args.password):
        log(f"compte {args.user} créé")
    try:
        conn = net.connect_game(args.user, args.password, log=log if args.verbose else None)
        player_id, ask = net.select_or_create(conn, args.name)
        bot = Bot(conn, player_id, World(), log=log)
        bot.on_packet(ask)
        bot.enter_game()
        bot.drain(1.0)
        npc_maps = {m for m, _ in npcs}
        if bot.map.id not in npc_maps:
            log(f"trajet carte {bot.map.id} -> {sorted(npc_maps)}")
            if not bot.travel(npc_maps):
                print(f"ÉCHEC : carte du PNJ {sorted(npc_maps)} inatteignable depuis {bot.map.id}")
                return 1
        npc = next((sid for sid, (_, t, name) in bot.sprites.items()
                    if t == SPRITE_NPC and name.isdigit() and int(name) == args.npc), None)
        if npc is None:
            print(f"ÉCHEC : PNJ {args.npc} absent des sprites de la carte {bot.map.id}")
            return 1
        log(f"PNJ {args.npc} (sprite {npc}) carte {bot.map.id} ; kamas {bot.kamas}")

        def open_store() -> list[int]:
            bot.c.send(f"ER0|{npc}")
            p = bot.wait("ECK", "EV", "BN", "Im", timeout=5)
            if not p.startswith("ECK"):
                raise net.ProtocolError(f"boutique non ouverte : {p}")
            el = bot.wait("EL", timeout=5)
            return [int(x.split(";")[0]) for x in el[2:].split("|") if x]

        sold = open_store()
        log(f"boutique : {len(sold)} objets {sold}")
        if args.buy:
            if args.buy not in sold:
                problems.append(f"objet {args.buy} absent de la boutique")
            else:
                before = bot.kamas
                bot.c.send(f"EB{args.buy}|1")
                p = bot.wait("EBK", "EBE", timeout=5)
                bot.drain(1.0)
                paid = before - bot.kamas
                log(f"achat {args.buy} : {p}, payé {paid} (prix {prices[args.buy][0]})")
                if not p.startswith("EBK") or paid != prices[args.buy][0]:
                    problems.append(f"achat {args.buy} : {p}, payé {paid} au lieu de {prices[args.buy][0]}")
        if args.sell:
            stack = next((i for i in bot.items.values() if i.template == args.sell and i.position == -1), None)
            if stack is None or stack.quantity < args.sell_qty:
                problems.append(f"ressource {args.sell} absente ou < {args.sell_qty} (give-items.py d'abord)")
            else:
                before = bot.kamas
                bot.c.send(f"ES{stack.id}|{args.sell_qty}")
                p = bot.wait("ESK", "ESE", timeout=5)
                bot.drain(1.0)
                expected = int(args.sell_rate * prices[args.sell][0]) * args.sell_qty
                log(f"revente {args.sell_qty} × {args.sell} : {p}, gagné {bot.kamas - before} (attendu {expected})")
                if bot.kamas - before != expected:
                    problems.append(f"revente {args.sell} : gagné {bot.kamas - before}, attendu {expected}")
        bot.c.send("EV")
        bot.drain(1.0)
        if args.buy and spell is not None and not problems:
            scroll = next((i for i in bot.items.values() if i.template == args.buy), None)
            had = spell in bot.spells
            bot.c.send(f"OU{scroll.id}|")
            bot.drain(2.0)
            learned = spell in bot.spells
            still = scroll.id in bot.items
            log(f"parchemin {args.buy} (sort {spell}) : sort appris {learned} (avant {had}), parchemin gardé {still}")
            if args.expect_refused and (learned and not had or not still):
                problems.append(f"parchemin {args.buy} accepté alors qu'il devait être refusé")
            if not args.expect_refused and (not learned or still):
                problems.append(f"parchemin {args.buy} : sort {spell} non appris ou parchemin non consommé")
        bot.c.close()
    except net.ProtocolError as e:
        print(f"ÉCHEC : {e}")
        return 1
    if problems:
        print("ÉCHEC : " + " ; ".join(problems))
        return 1
    print("OK : boutique du PNJ %d" % args.npc
          + (f", achat {args.buy}" if args.buy else "")
          + (f" ({'refusé' if args.expect_refused else 'sort ' + str(spell) + ' appris'})" if spell else "")
          + (f", revente {args.sell}" if args.sell else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
