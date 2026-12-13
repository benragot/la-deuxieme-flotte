"""Préparation et bilan communs des testeurs (scripts/bot.py, scripts/test-*.py)."""
from __future__ import annotations

import argparse
import re
import time

from . import db, net
from .bot import Bot
from .flavor import ROOT
from .world import World

RUNE_TABLE = ROOT / "server/src/main/java/fr/quatrevieux/araknemu/game/exploration/crusher/RuneTable.java"


def parser(doc: str, name: str = "Bug-Testeur") -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=doc.splitlines()[0])
    ap.add_argument("--user", default="bot")
    ap.add_argument("--password", default="bot")
    ap.add_argument("--name", default=name)
    ap.add_argument("-v", "--verbose", action="store_true", help="affiche tous les paquets")
    return ap


def logger():
    t0 = time.monotonic()
    return lambda msg: print(f"[{int(time.monotonic() - t0):4d}s] {msg}", flush=True)


def login(args, log) -> tuple[net.Connection, int, str]:
    """Compte (créé si absent), connexion, personnage (créé si absent) : connexion, id, paquet ASK."""
    if db.ensure_account(args.user, args.password):
        log(f"compte {args.user} créé")
    conn = net.connect_game(args.user, args.password, log=log if args.verbose else None)
    return (conn, *net.select_or_create(conn, args.name))


def prepare_character(args, log) -> int:
    """Le personnage existe et il est hors ligne : on peut écrire en base. Renvoie son id."""
    conn, player_id, _ = login(args, log)
    conn.close()
    time.sleep(3)  # enregistrement du personnage à la déconnexion
    return player_id


def connect(args, log, bot_class=Bot, world: World | None = None, **kw) -> Bot:
    """Bot en jeu, sprites de sa carte reçus."""
    conn, player_id, ask = login(args, log)
    bot = bot_class(conn, player_id, world or World(), log=log, **kw)
    bot.on_packet(ask)
    bot.enter_game()
    bot.drain(1.0)
    return bot


def checker(log):
    """(problèmes, check) : check(ok, message) affiche le contrôle et garde les échecs."""
    problems: list[str] = []

    def check(ok: bool, msg: str) -> None:
        log(("ok   " if ok else "ÉCHEC ") + msg)
        if not ok:
            problems.append(msg)

    return problems, check


def finish(problems: list[str], success: str) -> int:
    """Dernière ligne et code de sortie d'un testeur."""
    print("ÉCHEC : " + " ; ".join(problems) if problems else f"OK : {success}")
    return int(bool(problems))


def rune_table() -> dict[int, tuple[int, int]]:
    """rune -> (bonus, poids en centièmes de point), lu dans RuneTable.java."""
    return {int(i): (int(b), int(w)) for i, b, w in
            re.findall(r"add\((\d+), (?:Effect\.\w+|null), (\d+), (\d+)\);", RUNE_TABLE.read_text(encoding="utf-8"))}
