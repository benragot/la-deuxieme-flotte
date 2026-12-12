#!/usr/bin/env python3
"""Vérifie qu'aucune feature de confort ne reste bloquée dans un seul jeu (règle : .claude/rules/confort-partage.md).

Tout réglage posé par un jeu (flavors/<jeu>/flavor.env et client.env) doit être classé par son commentaire :
  [jeu]      règle, équilibrage ou contenu propre à ce jeu (aucun intérêt ailleurs) ;
  [écart]    redéfinit volontairement un confort commun (mods/server/mods.env ou mods/client/mods.env).
Sans étiquette, c'est peut-être du confort oublié : le déplacer dans le socle commun, ou l'étiqueter avec la raison.
Même règle pour un mod client à 0 dans mods.env (confort désactivé par défaut) : [jeu] ou [écart] sur sa ligne.
Contrôle aussi que chaque option existe vraiment (lue par config.ini.example ou par un mod client).
Usage : python3 -I scripts/check-confort.py   (make check-confort)
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WHERE = {"DB_NAME", "CLIENT_DIR", "FLAVOR_TITLE"}  # où vit le jeu : pas un réglage
SHELL = re.compile(r'^: "\$\{([A-Z0-9_]+):=([^}]*)\}"(.*)$')
PLAIN = re.compile(r"^([A-Z][A-Z0-9_]*)=([^#]*)(.*)$")


def read(path, pattern):
    """{nom: (valeur, commentaire, n° de ligne)} d'un fichier de réglages (absent = vide)."""
    out = {}
    if path.is_file():
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if m := pattern.match(line):
                out[m.group(1)] = (m.group(2).strip(), m.group(3), n)
    return out


def check(root):
    errors = []
    server = read(root / "mods/server/mods.env", SHELL)
    client = read(root / "mods/client/mods.env", PLAIN)
    options = set(re.findall(r"^[^;#\n]*=.*\$\{([A-Z_]+):-", (root / "server/config.ini.example").read_text(encoding="utf-8"), re.M))

    for name, (_, _, n) in server.items():
        if name not in options:
            errors.append(f"mods/server/mods.env:{n} : {name} n'est lu par aucune ligne de server/config.ini.example")
    for name, (value, note, n) in client.items():
        if name.startswith("MOD_") and value == "0" and not re.search(r"\[(jeu|écart)\]", note):
            errors.append(f"mods/client/mods.env:{n} : {name}=0 sans [jeu] ni [écart] : confort désactivé partout ?")
    if server.get("RESOURCE_SELL_RATE") and float(server["RESOURCE_SELL_RATE"][0]) != float(client["RESOURCE_SELL_PRICE_RATE"][0]):
        errors.append("RESOURCE_SELL_RATE (serveur) différent de RESOURCE_SELL_PRICE_RATE (client) : prix affiché faux")

    # Catalogue des parchemins de sort : même liste dans le générateur de la flotte et le SQL commun
    sql = (root / "mods/sql/010-spell-scrolls.sql").read_text(encoding="utf-8")
    block = (root / "scripts/build_flavor.py").read_text(encoding="utf-8").split('"spell_scrolls": {', 1)[1].split("]}", 1)[0]
    wanted = set(re.findall(r"\b\d+\b", re.sub(r"#.*", "", block.split('"items": [', 1)[1])))
    for what, pattern in (("prix", r"SET PRICE = \d+ WHERE ITEM_TEMPLATE_ID IN \(([\d,]+)\)"), ("boutique", r"STORE_ITEMS = '([\d,]+)'")):
        if set(re.search(pattern, sql).group(1).split(",")) != wanted:
            errors.append(f"mods/sql/010-spell-scrolls.sql ({what}) : liste différente de STORES['spell_scrolls'] (scripts/build_flavor.py)")

    games = sorted(p.parent for p in (root / "flavors").glob("*/flavor.env"))
    for game in games:
        for path, pattern, common, known in (
            (game / "flavor.env", SHELL, server, options),
            (game / "client.env", PLAIN, client, set(client)),
        ):
            for name, (value, note, n) in read(path, pattern).items():
                if name in WHERE:
                    continue
                where = f"{path.relative_to(root)}:{n} : {name}={value}"
                if name not in known:
                    errors.append(f"{where} : option inconnue (ni config.ini.example, ni mods/client/mods.env)")
                elif name in common and common[name][0] == value:
                    errors.append(f"{where} : déjà la valeur commune, à supprimer")
                elif not re.search(r"\[(jeu|écart)\]", note):
                    errors.append(f"{where} : non classé. Confort -> socle commun ; sinon étiqueter [jeu] ou [écart] + raison")
    return games, server, client, errors


def main():
    games, server, client, errors = check(ROOT)
    if errors:
        sys.exit("ÉCHEC check-confort :\n  " + "\n  ".join(errors))
    active = sum(1 for k, v in client.items() if k.startswith(("MOD_", "FIX_")) and v[0] != "0")
    print(f"Confort partagé par {', '.join(g.name for g in games)} : {len(server)} options serveur, {active} mods client. Rien d'isolé.")


if __name__ == "__main__":
    main()
