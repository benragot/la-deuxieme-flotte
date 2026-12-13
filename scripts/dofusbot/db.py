"""Accès à la base du jeu actif (flavor ; araknemu_clean par défaut) via le client `mariadb` (admin unix_socket, comme les autres scripts)."""
from __future__ import annotations

import os
import socket
import subprocess

from .flavor import active_db

DB = active_db()  # base du jeu actif (araknemu_clean pour « dofus »)


def sql_str(value) -> str:
    return "'" + str(value).replace("\\", "\\\\").replace("'", "\\'") + "'"


def query(sql: str) -> list[list[str]]:
    out = subprocess.run(
        ["mariadb", "--default-character-set=utf8mb4", "-N", "-B", "--raw", DB, "-e", sql],
        check=True, capture_output=True, text=True,
    ).stdout
    return [line.split("\t") for line in out.splitlines() if line]


def require_test() -> None:
    """À appeler avant d'effacer ou de préparer des données : seule une base de test (DB_NAME=…_test…) est acceptée."""
    if "_test" not in DB:
        raise SystemExit(f"REFUS : {DB} n'est pas une base de test (DB_NAME=…_test)")


def server_running() -> bool:
    """Serveur de jeu lancé ? GAME_PORT : port du serveur qui sert la base visée (ex. 15555 pour une instance de test)."""
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", int(os.environ.get("GAME_PORT", "5555")))) == 0


def fixed_effects(effects: str) -> str:
    """Effets d'un modèle (`id#min#max#0#dés`, hexadécimal) -> effets d'un objet : jet maximal, valeurs fixes."""
    out = []
    for e in filter(None, effects.split(",")):
        f = e.split("#")
        if len(f) >= 3 and f[2] not in ("", "0"):
            f = [f[0], f[2], "0", "0", f"0d0+{int(f[2], 16)}"]
        out.append("#".join(f))
    return ",".join(out)


def ensure_account(username: str, password: str) -> bool:
    """Crée le compte bot s'il n'existe pas (mot de passe en clair : Araknemu le re-hash en argon2
    à la première connexion). Ne modifie jamais un compte existant. Renvoie True si créé."""
    if query(f"SELECT ACCOUNT_ID FROM ACCOUNT WHERE USERNAME = {sql_str(username)}"):
        return False
    query(
        "INSERT INTO ACCOUNT (USERNAME, PASSWORD, PSEUDO, PERMISSIONS, QUESTION, ANSWER) VALUES "
        f"({sql_str(username)}, {sql_str(password)}, {sql_str(username.capitalize() + 'Bot')}, 0, 'DELETE?', 'DELETE')"
    )
    return True
