#!/usr/bin/env python3
"""Smoke-test protocole : handshake realm (4444) + login du compte de test, sans client graphique."""
import socket
import sys

HOST, PORT = "127.0.0.1", 4444
USER = sys.argv[1] if len(sys.argv) > 1 else "test"
PASSWORD = sys.argv[2] if len(sys.argv) > 2 else "test"
HASH = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_"


def crypt(password: str, key: str) -> str:
    out = []
    for i, c in enumerate(password):
        a, b = ord(c), ord(key[i])
        out.append(HASH[(a // 16 + b) % 64] + HASH[(a % 16 + b) % 64])
    return "#1" + "".join(out)


def recv_packets(sock, until: str, timeout=5.0):
    sock.settimeout(timeout)
    buf, packets = b"", []
    while not any(p.startswith(until) for p in packets):
        chunk = sock.recv(4096)
        if not chunk:
            break
        buf += chunk
        *done, buf = buf.split(b"\0")
        packets += [d.decode("utf-8", "replace").strip() for d in done if d]
    return packets


with socket.create_connection((HOST, PORT), timeout=5) as s:
    hc = recv_packets(s, "HC")
    key = next(p for p in hc if p.startswith("HC"))[2:]
    print(f"< HC (clé {len(key)} car.)")
    s.sendall(b"1.29.1\n\0")
    s.sendall(f"{USER}\n{crypt(PASSWORD, key)}\n\0".encode())
    packets = recv_packets(s, "AH")
    for p in packets:
        print("<", p[:80])
    if any(p.startswith("AlE") for p in packets):
        sys.exit("ÉCHEC : login refusé")
    if not any(p.startswith("AH") for p in packets):
        sys.exit("ÉCHEC : liste des serveurs non reçue")
    print("OK : login realm réussi, serveur de jeu annoncé")
