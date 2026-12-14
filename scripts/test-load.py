#!/usr/bin/env python3
"""Charge du serveur : N robots (scripts/bot.py run) jouent en même temps, sur une base de TEST.

Pendant ce temps : temps de réponse du jeu mesuré chaque seconde, et à mi-parcours 5 robots coupés net (comme un client fermé
en plein combat) puis reconnectés. Échec si un robot échoue, si le serveur s'arrête ou écrit une exception, ou s'il répond en
plus de 500 ms (95 % des mesures).

  export REALM_PORT=14444 GAME_PORT=15555 DB_NAME=…_test FLAVOR=temporix
  python3 -I scripts/test-load.py --prepare --players 50 ; ./scripts/test-server.sh start 14444
  python3 -I scripts/test-load.py --players 50 --minutes 30
"""
import argparse
import os
import random
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dofusbot import db, net, testkit  # noqa: E402
from dofusbot.flavor import ROOT  # noqa: E402
from dofusbot.world import GameMap  # noqa: E402

ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
ap.add_argument("--players", type=int, default=20)
ap.add_argument("--prepare", action="store_true", help="serveur arrêté : crée les robots, niveau 60, et sort")
ap.add_argument("--minutes", type=float, default=10)
args = ap.parse_args()
db.require_test()
DIR = ROOT / "logs" / f"test-{os.environ.get('REALM_PORT', '14444')}"
names = [chr(97 + i % 26) * (1 + i // 26) for i in range(args.players)]
if args.prepare:   # serveur arrêté : il garde les personnages en mémoire
    if db.server_running():
        sys.exit("Serveur de test lancé : l'arrêter d'abord")
    xp = db.query("SELECT EXPERIENCE FROM PLAYER_XP WHERE PLAYER_LEVEL = 60")[0][0]
    # Cartes d'Astrub avec des monstres, réparties entre les robots
    maps = [int(m) for m, in db.query("SELECT DISTINCT M.id FROM maps M JOIN MONSTER_GROUP_POSITION T ON T.MAP_ID = M.id WHERE M.SUBAREA_ID = 95 ORDER BY M.id")]
    rng = random.Random(1)
    for name in names:
        user = db.sql_str(f"charge{name}")
        db.ensure_account(f"charge{name}", "charge")
        m = GameMap.load(rng.choice(maps))
        cell = rng.choice(sorted(m.walkable - set(m.triggers)))
        db.query(f"DELETE FROM PLAYER WHERE PLAYER_NAME = {db.sql_str('Charge-' + name)}")
        db.query("INSERT INTO PLAYER (ACCOUNT_ID, SERVER_ID, PLAYER_NAME, RACE, SEX, COLOR1, COLOR2, COLOR3, PLAYER_LEVEL, PLAYER_STATS, MAP_ID, CELL_ID, CHANNELS, "
                 "BOOST_POINTS, SPELL_POINTS, LIFE_POINTS, PLAYER_EXPERIENCE, SAVED_MAP_ID, SAVED_CELL_ID, PLAYER_KAMAS) "
                 f"SELECT ACCOUNT_ID, 1, {db.sql_str('Charge-' + name)}, 9, 0, -1, -1, -1, 60, 'a:60;e:60;', {m.id}, {cell}, 'i*p#$%!?:', 0, 60, 10000, {xp}, {m.id}, {cell}, 0 "
                 f"FROM ACCOUNT WHERE USERNAME = {user}")
    sys.exit(print(f"OK : {len(names)} robots de niveau 60 prêts ; démarrer le serveur de test"))
log = testkit.logger()
problems, check = testkit.checker(log)
end = time.monotonic() + args.minutes * 60


def start(i: int):
    letter = names[i]
    out = open(DIR / f"robot-{letter}.log", "a", encoding="utf-8")
    minutes = max(0.5, (end - time.monotonic()) / 60)
    return subprocess.Popen([sys.executable, "-I", str(ROOT / "scripts/bot.py"), "run", "--user", f"charge{letter}", "--password", "charge",
                             "--name", f"Charge-{letter}", "--fights", "100000", "--minutes", str(minutes), "--seed", str(i), "--max-group-ratio", "0.8", "--maps", MAPS],
                            stdout=out, stderr=subprocess.STDOUT), Path(out.name)


for f in DIR.glob("robot-*.log"):
    f.unlink()
MAPS = ",".join(m for m, in db.query("SELECT id FROM maps WHERE SUBAREA_ID = 95"))
log_start = (DIR / "server.log").stat().st_size
pid = (DIR / "pid").read_text().strip()
db.ensure_account("chargesonde", "charge")
robots = []
for i in range(args.players):
    robots.append(start(i))
    time.sleep(0.3)
probe = net.connect_game("chargesonde", "charge")
delays, cut, next_report = [], False, time.monotonic() + 60
half = time.monotonic() + args.minutes * 30
while time.monotonic() < end:
    t = time.monotonic()
    probe.send("ping")
    probe.wait("pong", timeout=10)
    delays.append((time.monotonic() - t) * 1000)
    if not cut and t > half:
        cut = True
        for i in range(min(5, args.players)):
            robots[i][0].kill()
        time.sleep(2)
        for i in range(min(5, args.players)):
            robots[i] = start(i)
        log("5 robots coupés net puis reconnectés")
    if t > next_report:
        next_report += 60
        rss, cpu = subprocess.run(["ps", "-o", "rss=,time=", "-p", pid], capture_output=True, text=True).stdout.split()
        log(f"mémoire {int(rss) // 1024} Mo, temps processeur {cpu}, robots en marche {sum(r.poll() is None for r, _ in robots)}")
    time.sleep(1)

fights = 0
for process, path in robots:
    try:
        process.wait(timeout=240)   # fin du combat en cours
    except subprocess.TimeoutExpired:
        process.kill()
    text = path.read_text(encoding="utf-8")
    fights += text.count("combat gagné") + text.count("combat perdu")
    check(process.returncode == 0, f"{path.stem} : {text.strip().splitlines()[-1][:160]}")
with open(DIR / "server.log", encoding="utf-8", errors="replace") as f:
    f.seek(log_start)
    # Connexion coupée net (robots tués) : attendu, comme un client fermé brutalement
    errors = [line for line in f if re.search(r"FATAL|Exception", line) and not re.search(r"UndefinedPacket|Connection reset|Broken pipe|Uncaught exception", line)]
check(not errors, f"{len(errors)} erreur(s) du serveur {''.join(errors[:3])[:400]}")
delays.sort()
p95 = delays[int(len(delays) * .95)]
check(p95 < 500, f"réponse du serveur : médiane {delays[len(delays) // 2]:.0f} ms, 95 % sous {p95:.0f} ms, pire {delays[-1]:.0f} ms")
sys.exit(testkit.finish(problems, f"{args.players} joueurs, {args.minutes:g} min, {fights} combats"))
