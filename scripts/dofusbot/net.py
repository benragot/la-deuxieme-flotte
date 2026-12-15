"""Connexion au serveur local (realm 4444 puis jeu 5555), comme le client 1.29.1.

Formats vérifiés dans le code Araknemu :
  - AA<nom>|<race>|<sexe 0/1>|<c1>|<c2>|<c3>   (AddCharacterRequest) -> AAK + ALK… ou AAE<code>
  - ALK<temps>|<nb>|<id>;<nom>;…               (CharactersList)
  - GDM|<map>|<date>|<clé>                       (MapData)
  - GM|+<cellule>;<orientation>;<bonus>;<id>;<nom>;…  (AddSprites / PlayerSprite) ; |-<id> = retrait
  - GA001<chemin> -> GA<actionId>;1;<spriteId>;<chemin avec départ>  (Move / GameActionResponse) ;
    GA;0 = refus (NOOP) ; fin du déplacement : GKK<actionId> (GameActionAcknowledge)
"""
from __future__ import annotations

import os
import socket
import time

HASH = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_"
RACE_CRA = 9


def crypt(password: str, key: str) -> str:
    out = []
    for i, c in enumerate(password):
        a, b = ord(c), ord(key[i])
        out.append(HASH[(a // 16 + b) % 64] + HASH[(a % 16 + b) % 64])
    return "#1" + "".join(out)


class ProtocolError(RuntimeError):
    pass


class Connection:
    def __init__(self, sock: socket.socket, log=None):
        self.sock = sock
        self.buf = b""
        self.pending: list[str] = []
        self.log = log

    def send(self, packet: str) -> None:
        if self.log:
            self.log(f"> {packet}")
        self.sock.sendall(packet.encode() + b"\n\0")

    def _read(self, timeout: float) -> None:
        self.sock.settimeout(timeout)
        chunk = self.sock.recv(65536)
        if not chunk:
            raise ProtocolError("connexion fermée par le serveur")
        self.buf += chunk
        *done, self.buf = self.buf.split(b"\0")
        for d in done:
            p = d.decode("utf-8", "replace").strip()
            if p:
                if self.log:
                    self.log(f"< {p[:160]}")
                self.pending.append(p)

    def wait(self, *prefixes: str, timeout: float = 5.0, on_packet=None) -> str:
        """Attend le premier paquet commençant par un des préfixes. Les autres paquets reçus entre-temps
        sont passés à on_packet (mise à jour de l'état) puis oubliés."""
        deadline = time.monotonic() + timeout
        while True:
            while self.pending:
                p = self.pending.pop(0)
                if on_packet:
                    on_packet(p)
                if p.startswith(prefixes):
                    return p
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise ProtocolError(f"délai dépassé en attendant {prefixes}")
            try:
                self._read(remaining)
            except socket.timeout:
                raise ProtocolError(f"délai dépassé en attendant {prefixes}") from None

    def drain(self, duration: float, on_packet=None) -> None:
        """Lit tout ce qui arrive pendant `duration` secondes."""
        deadline = time.monotonic() + duration
        while True:
            while self.pending:
                p = self.pending.pop(0)
                if on_packet:
                    on_packet(p)
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return
            try:
                self._read(remaining)
            except socket.timeout:
                return

    def close(self) -> None:
        self.sock.close()


def login_realm(user: str, password: str, log=None) -> tuple[str, int, str]:
    """Renvoie (hôte, port, ticket) du serveur de jeu (realm : REALM_HOST, défaut 127.0.0.1 ; REALM_PORT, défaut 4444)."""
    with socket.create_connection((os.environ.get("REALM_HOST", "127.0.0.1"), int(os.environ.get("REALM_PORT", "4444"))), timeout=5) as s:
        c = Connection(s, log)
        key = c.wait("HC")[2:]
        c.sock.sendall(b"1.29.1\n\0")
        c.sock.sendall(f"{user}\n{crypt(password, key)}\n\0".encode())
        p = c.wait("AH", "AlE")
        if p.startswith("AlE"):
            raise ProtocolError(f"login refusé ({p})")
        server_id = p[2:].split(";")[0]
        c.send(f"AX{server_id}")
        ayk = c.wait("AY")
        if not ayk.startswith("AYK"):
            raise ProtocolError(f"sélection du serveur refusée ({ayk})")
        addr, token = ayk[3:].split(";", 1)
        ghost, gport = addr.split(":")
        return ghost, int(gport), token


def parse_characters(alk: str) -> list[tuple[int, str]]:
    return [(int(p.split(";")[0]), p.split(";")[1]) for p in alk.split("|")[2:] if ";" in p]


def connect_game(user: str, password: str, log=None, host: str | None = None) -> Connection:
    """host : force l'adresse du serveur de jeu (celle annoncée par le realm est l'adresse publique)."""
    ghost, port, token = login_realm(user, password, log=log)
    c = Connection(socket.create_connection((host or ghost, port), timeout=5), log)
    c.wait("HG")
    c.send(f"AT{token}")
    atk = c.wait("AT")
    if not atk.startswith("ATK"):
        raise ProtocolError(f"ticket refusé ({atk})")
    return c


def select_or_create(c: Connection, name: str) -> tuple[int, str]:
    """Sélectionne le personnage `name`, le crée (Crâ) s'il n'existe pas.
    Renvoie (id, paquet ASK) : l'ASK porte le niveau et l'inventaire, à transmettre à l'état du bot."""
    c.send("AL")
    chars = parse_characters(c.wait("ALK"))
    found = [cid for cid, cname in chars if cname == name]
    if not found:
        c.send(f"AA{name}|{RACE_CRA}|0|-1|-1|-1")
        p = c.wait("AAK", "AAE")
        if p.startswith("AAE"):
            raise ProtocolError(f"création de {name} refusée ({p})")
        chars = parse_characters(c.wait("ALK"))
        found = [cid for cid, cname in chars if cname == name]
        if not found:
            raise ProtocolError(f"{name} absent de la liste après création")
    c.send(f"AS{found[0]}")
    p = c.wait("ASK", "ASE")
    if p.startswith("ASE"):
        raise ProtocolError(f"sélection de {name} refusée ({p})")
    return found[0], p
