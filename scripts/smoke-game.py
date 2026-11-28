#!/usr/bin/env python3
"""Smoke-test protocole complet sans client graphique :
realm (4444) login -> ticket -> serveur de jeu (5555) -> sélection du 1er personnage -> entrée en jeu.
Affiche les pods (paquet Ow<poids>|<max>) et les stats reçues. Nécessite un personnage existant.

Usage : python3 scripts/smoke-game.py [utilisateur] [mot_de_passe]
"""
import socket
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from importlib import import_module

login = import_module("smoke-login")  # réutilise crypt() et recv_packets()

USER = sys.argv[1] if len(sys.argv) > 1 else "test"
PASSWORD = sys.argv[2] if len(sys.argv) > 2 else "test"


def main() -> int:
    with socket.create_connection(("127.0.0.1", 4444), timeout=5) as s:
        key = next(p for p in login.recv_packets(s, "HC") if p.startswith("HC"))[2:]
        s.sendall(b"1.29.1\n\0")
        s.sendall(f"{USER}\n{login.crypt(PASSWORD, key)}\n\0".encode())
        packets = login.recv_packets(s, "AH")
        server_id = next(p for p in packets if p.startswith("AH"))[2:].split(";")[0]
        s.sendall(f"AX{server_id}\n\0".encode())
        ayk = next(p for p in login.recv_packets(s, "AY") if p.startswith("AY"))
        if not ayk.startswith("AYK"):
            print("ÉCHEC sélection serveur :", ayk)
            return 1
        addr, token = ayk[3:].split(";", 1)
        host, port = addr.split(":")

    with socket.create_connection((host, int(port)), timeout=5) as g:
        login.recv_packets(g, "HG")
        g.sendall(f"AT{token}\n\0".encode())
        print("<", next(p for p in login.recv_packets(g, "AT") if p.startswith("AT")))
        g.sendall(b"AL\n\0")
        alk = next(p for p in login.recv_packets(g, "AL") if p.startswith("AL"))
        parts = alk.split("|")
        if len(parts) < 3:
            print("ÉCHEC : aucun personnage sur le compte (crée-en un en jeu d'abord)")
            return 1
        player_id, name = parts[2].split(";")[:2]
        print(f"< personnage {name} (id {player_id})")
        g.sendall(f"AS{player_id}\n\0".encode())
        print("<", next(p for p in login.recv_packets(g, "AS") if p.startswith("AS"))[:60])
        g.sendall(b"GC1\n\0")
        packets = login.recv_packets(g, "Ow", timeout=10)
        ow = next((p for p in packets if p.startswith("Ow")), None)
        if ow is None:
            print("ÉCHEC : paquet Ow (pods) non reçu")
            return 1
        weight, pods = ow[2:].split("|")[:2]
        print(f"OK : en jeu, pods {weight} / {pods}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
