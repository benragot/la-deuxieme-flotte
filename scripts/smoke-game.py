#!/usr/bin/env python3
"""Smoke-test protocole complet sans client graphique :
realm (REALM_PORT, défaut 4444) login -> ticket -> serveur de jeu -> sélection du 1er personnage -> entrée en jeu.
Affiche les pods (paquet Ow<poids>|<max>). Nécessite un personnage existant (n'en crée jamais).

Usage : python3 -I scripts/smoke-game.py [utilisateur] [mot_de_passe]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dofusbot import net  # noqa: E402

ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
ap.add_argument("user", nargs="?", default="test")
ap.add_argument("password", nargs="?", default="test")
args = ap.parse_args()
try:
    c = net.connect_game(args.user, args.password)
    c.send("AL")
    characters = net.parse_characters(c.wait("ALK"))
    if not characters:
        sys.exit("ÉCHEC : aucun personnage sur le compte (crée-en un en jeu d'abord)")
    player_id, name = characters[0]
    print(f"< personnage {name} (id {player_id})")
    c.send(f"AS{player_id}")
    p = c.wait("ASK", "ASE")
    if p.startswith("ASE"):
        sys.exit(f"ÉCHEC : sélection de {name} refusée ({p})")
    c.send("GC1")
    weight, pods = c.wait("Ow", timeout=10)[2:].split("|")[:2]
except (net.ProtocolError, OSError) as e:
    sys.exit(f"ÉCHEC : {e}")
print(f"OK : en jeu, pods {weight} / {pods}")
