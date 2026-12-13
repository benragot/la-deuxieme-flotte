#!/usr/bin/env python3
"""Bot Cra headless pour le serveur local (aucune interface graphique).

Crée si besoin le compte `bot` (base du jeu actif, sans toucher aux autres comptes) puis, par le protocole,
le Cra « Bot-Cra ». Serveur lancé requis (make start).

Modes :
  walk  : N déplacements A* sur la carte courante, vérifiés par le serveur puis après reconnexion.
  run   : boucle autonome — zone selon le niveau (ville d'Astrub 1-39, Tainéla/Berceau 40+), combats
          (Flèche Enflammée, sinon Flèche Magique), montée des sorts (Magique puis Enflammée),
          banque la plus proche dès 90 % des pods. S'arrête après --fights combats ou --minutes.
          Sortie OK si au moins un combat gagné (et si --expect-level / --expect-bank sont atteints).

Usage :
  python3 -I scripts/bot.py walk [--moves 5] [--seed N]
  python3 -I scripts/bot.py run [--fights 10] [--minutes 30] [--bank-ratio 0.9] [--expect-level N] [--expect-bank] [--fight-timeout 1800]
                                [--maps 812,838] [--max-group-ratio 1.5]
Options communes : [--user bot] [--password bot] [--name Bot-Cra] [-v]
"""
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dofusbot import net, testkit  # noqa: E402
from dofusbot.bot import FightTimeout, ZoneUnreachable  # noqa: E402
from dofusbot.world import World  # noqa: E402


def walk(args, world) -> int:
    rng = random.Random(args.seed)
    bot = testkit.connect(args, print, world=world)
    print(f"en jeu : {args.name} (id {bot.player_id}) carte {bot.map.id} case {bot.cell}, pods {bot.pods}")
    zone = sorted(set(bot.map.reachable(bot.cell)) - set(bot.map.triggers))
    ok = 0
    for i in range(args.moves):
        goal = rng.choice([c for c in zone if c != bot.cell and c not in bot.occupied()])
        start = bot.cell
        if bot.move_to(goal):
            ok += 1
            print(f"  déplacement {i + 1}/{args.moves} : {start} -> {goal} (distance {bot.map.distance(start, goal)}) OK")
        else:
            print(f"  déplacement {i + 1}/{args.moves} : {start} -> {goal} refusé")
    final = bot.cell
    bot.c.close()
    bot = testkit.connect(args, print, world=world)  # reconnexion : la position vient du serveur (sprite GM)
    bot.c.close()
    if ok != args.moves:
        print(f"ÉCHEC : {args.moves - ok} déplacement(s) refusé(s) ou tronqué(s)")
        return 1
    if bot.cell != final:
        print(f"ÉCHEC : position après reconnexion {bot.cell}, attendue {final}")
        return 1
    print(f"OK : {ok} déplacements acceptés, position {final} conservée après reconnexion")
    return 0


def run(args, world) -> int:
    log = testkit.logger()
    only = {int(x) for x in args.maps.split(",")} if args.maps else None
    bot = testkit.connect(args, log, world=world, seed=args.seed, bank_ratio=args.bank_ratio,
                          max_group_ratio=args.max_group_ratio, only_maps=only, fight_timeout=args.fight_timeout)
    start_level = bot.level
    log(f"en jeu : {args.name} niveau {bot.level}, carte {bot.map.id} case {bot.cell}, "
        f"pods {bot.pods[0]}/{bot.pods[1]}, sorts {bot.spells.get(161)}/{bot.spells.get(165)} (Magique/Enflammée)")
    deadline = time.monotonic() + args.minutes * 60
    errors = 0
    problems_stop = None
    while bot.stats["fights"] < args.fights and time.monotonic() < deadline:
        try:
            bot.guarded_step()
            errors = 0
        except net.ProtocolError as e:
            errors += 1
            log(f"  erreur : {e}")
            if isinstance(e, (FightTimeout, ZoneUnreachable)) or errors >= 5 or "fermée" in str(e):
                problems_stop = str(e)  # inutile de réessayer : arrêt immédiat avec un message clair
                break
            try:
                bot.c.drain(2.0, on_packet=bot.on_packet)
                if bot.fight is None:
                    bot.refresh_map()
            except net.ProtocolError as again:
                problems_stop = str(again)
                break
    s = bot.stats
    log(f"bilan : niveau {start_level} -> {bot.level}, {s['fights']} combats ({s['won']} gagnés, {s['lost']} perdus), "
        f"{s['casts']} sorts lancés, {s['maps']} cartes, {s['upgrades']} montées de sort, {s['banked']} objets déposés, "
        f"sorts {bot.spells.get(161)}/{bot.spells.get(165)}, pods {bot.pods[0]}/{bot.pods[1]}, carte {bot.map.id}")
    bot.c.close()
    problems = []
    if problems_stop:
        problems.append(problems_stop)
    if s["won"] == 0:
        problems.append("aucun combat gagné")
    if args.expect_level and bot.level < args.expect_level:
        problems.append(f"niveau {bot.level} < {args.expect_level}")
    if args.expect_bank and s["banked"] == 0:
        problems.append("aucun dépôt en banque")
    return testkit.finish(problems, f"{s['won']}/{s['fights']} combats gagnés, niveau {bot.level}")


def main() -> int:
    ap = testkit.parser(__doc__, name="Bot-Cra")
    ap.add_argument("mode", nargs="?", default="walk", choices=["walk", "run"])
    ap.add_argument("--seed", type=int)
    ap.add_argument("--moves", type=int, default=5)
    ap.add_argument("--fights", type=int, default=10)
    ap.add_argument("--minutes", type=float, default=30)
    ap.add_argument("--bank-ratio", type=float, default=0.9)
    ap.add_argument("--max-group-ratio", type=float, default=1.5,
                    help="n'attaque que les groupes dont la somme des niveaux <= ratio x niveau du bot")
    ap.add_argument("--fight-timeout", type=float, default=1800,
                    help="durée max d'un combat en secondes ; au-delà, erreur sans quitter le combat (défaut 1800)")
    ap.add_argument("--maps", help="cartes où chasser (ex. 812,838), au lieu de la zone selon le niveau")
    ap.add_argument("--expect-level", type=int)
    ap.add_argument("--expect-bank", action="store_true")
    args = ap.parse_args()

    world = World()
    try:
        return walk(args, world) if args.mode == "walk" else run(args, world)
    except net.ProtocolError as e:
        print(f"ÉCHEC : {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
