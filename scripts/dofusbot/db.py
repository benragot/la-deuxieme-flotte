"""Accès à la base du jeu actif (flavor ; araknemu_clean par défaut) via le client `mariadb` (admin unix_socket, comme les autres scripts)."""
from __future__ import annotations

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
