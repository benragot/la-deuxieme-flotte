#!/usr/bin/env python3
"""Smoke-test protocole : login du compte de test sur le realm (REALM_PORT, défaut 4444), sans client graphique.

Usage : python3 -I scripts/smoke-login.py [utilisateur] [mot_de_passe]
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
    host, port, _ = net.login_realm(args.user, args.password)
except (net.ProtocolError, OSError) as e:
    sys.exit(f"ÉCHEC : {e}")
print(f"OK : login realm réussi, serveur de jeu {host}:{port} annoncé")
