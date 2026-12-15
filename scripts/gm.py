#!/usr/bin/env python3
"""Maître du Jeu : se connecte au serveur avec le compte réservé, envoie des commandes d'administration Araknemu
(paquet BA<commande>, mêmes commandes que la console du client), affiche les réponses, se déconnecte.
Lancé par scripts/server-linux.sh sur le serveur en ligne ; testable sur le Mac avec un serveur de test (REALM_PORT).
  GM_USER=… GM_PASSWORD=… [GM_NAME=Le-Gardien] python3 -I scripts/gm.py '*msg Bonjour' '*online'
  … gm.py --joueurs     noms des joueurs en ligne (sans le Maître du Jeu), un par ligne
Sortie 1 si une commande répond une erreur. Le personnage est créé à la première connexion ; il choisit seulement son
personnage, sans entrer sur une carte : aucun joueur ne le voit apparaître.
"""
import html
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dofusbot import net  # noqa: E402

ERROR = "1"   # LogType.ERROR : BAT<type><message>
NAME = os.environ.get("GM_NAME", "Le-Gardien")


def run(commands: list[str]) -> list[tuple[str, str]]:
    """Renvoie [(type, message brut)] de toutes les réponses, dans l'ordre."""
    c = net.connect_game(os.environ["GM_USER"], os.environ["GM_PASSWORD"], host="127.0.0.1")
    out = []
    try:
        net.select_or_create(c, NAME)
        for command in commands:
            c.send("BA" + command)
            c.send("ping")   # traité après la commande : « pong » marque la fin de ses réponses
            while (p := c.wait("BAT", "pong", timeout=20)) != "pong":
                out.append((p[3], p[4:]))
    finally:
        c.close()
    return out


def text(message: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", message))


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    if args == ["--joueurs"]:
        lines = run(["*online --limit 1000"])
        if any(kind == ERROR for kind, _ in lines):
            print("\n".join(text(m) for _, m in lines), file=sys.stderr)
            return 1
        names = [m.group(1) for _, raw in lines if (m := re.search(r"ShowPlayerPopupMenu,([^']+)'", raw))]
        print("\n".join(n for n in names if n != NAME))
        return 0
    lines = run(args)
    for _, message in lines:
        print(text(message))
    return 1 if any(kind == ERROR for kind, _ in lines) else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, net.ProtocolError) as e:
        sys.exit(f"ERREUR : Maître du Jeu sans réponse du serveur ({e})")
