#!/usr/bin/env python3
"""Bot Cra headless — jalon 1 : compte + personnage dédiés, entrée en jeu, déplacements A* sur la carte.

Crée si besoin le compte `bot` (base araknemu_clean, sans toucher aux autres comptes) puis, par le protocole,
le Cra « Bot-Cra ». Fait N déplacements vers des cases praticables aléatoires de la carte courante (jamais
sur une case de changement de carte), vérifie que le serveur accepte chaque chemin en entier, puis se
reconnecte et vérifie que la position finale a bien été enregistrée côté serveur.

Serveur lancé requis (make start).

Usage : python3 -I scripts/bot.py [--moves 5] [--seed N] [--user bot] [--password bot] [--name Bot-Cra] [-v]
"""
import argparse
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dofusbot import db, net  # noqa: E402
from dofusbot.bot import Bot  # noqa: E402


def session(args, log):
    conn = net.connect_game(args.user, args.password, log=log if args.verbose else None)
    player_id = net.select_or_create(conn, args.name)
    bot = Bot(conn, player_id, log=log)
    bot.enter_game()
    return bot


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    ap.add_argument("--user", default="bot")
    ap.add_argument("--password", default="bot")
    ap.add_argument("--name", default="Bot-Cra")
    ap.add_argument("--moves", type=int, default=5)
    ap.add_argument("--seed", type=int)
    ap.add_argument("-v", "--verbose", action="store_true", help="affiche tous les paquets")
    args = ap.parse_args()
    rng = random.Random(args.seed)

    if db.ensure_account(args.user, args.password):
        print(f"compte {args.user} créé")

    try:
        bot = session(args, print)
        print(f"en jeu : {args.name} (id {bot.player_id}) carte {bot.map.id} case {bot.cell}, pods {bot.pods}")
        zone = sorted(bot.map.reachable(bot.cell) - bot.map.triggers)
        print(f"carte {bot.map.id} : {len(bot.map.walkable)} cases praticables, {len(zone)} atteignables, "
              f"{len(bot.map.triggers)} déclencheurs")
        ok = 0
        for i in range(args.moves):
            goal = rng.choice([c for c in zone if c != bot.cell and c not in bot.occupied.values()])
            start = bot.cell
            if bot.move_to(goal):
                ok += 1
                print(f"  déplacement {i + 1}/{args.moves} : {start} -> {goal} (distance {bot.map.distance(start, goal)}) OK")
        final = bot.cell
        bot.c.close()

        bot = session(args, print)  # reconnexion : la position vient du serveur (sprite GM)
        bot.c.close()
    except net.ProtocolError as e:
        print(f"ÉCHEC : {e}")
        return 1

    if ok != args.moves:
        print(f"ÉCHEC : {args.moves - ok} déplacement(s) refusé(s) ou tronqué(s)")
        return 1
    if bot.cell != final:
        print(f"ÉCHEC : position après reconnexion {bot.cell}, attendue {final}")
        return 1
    print(f"OK : {ok} déplacements acceptés, position {final} conservée après reconnexion")
    return 0


if __name__ == "__main__":
    sys.exit(main())
