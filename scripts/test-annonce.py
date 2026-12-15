#!/usr/bin/env python3
"""Prouve qu'un joueur connecté reçoit dans son chat ce qu'envoie le Maître du Jeu : un robot entre en jeu, lance la
commande donnée, puis attend un paquet contenant le texte (« cs » : annonce ; « M018| » : expulsion avec sa raison).
  python3 -I scripts/test-annonce.py <compte> <mot de passe> <personnage> "<texte attendu>" -- <commande…>
Sur le Mac : REALM_PORT=14444 (serveur de test). En CI : via deploy-server.sh (scripts/test-deploy.sh).
"""
import subprocess
import sys

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from dofusbot import net  # noqa: E402

user, password, name, expected = sys.argv[1:5]
command = sys.argv[sys.argv.index("--") + 1:]
c = net.connect_game(user, password, host="127.0.0.1")
net.select_or_create(c, name)
c.send("GC1")
c.wait("GDM", timeout=10)
c.drain(1)
subprocess.run(command, check=True)
while True:
    p = c.wait("", timeout=120)   # une mise à jour envoie d'abord le paquet
    if expected in p:
        print(f"Reçu par {name} : {p}")
        break
c.close()
