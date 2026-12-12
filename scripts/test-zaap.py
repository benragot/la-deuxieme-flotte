#!/usr/bin/env python3
"""Testeur de zaaps (TemporiX), headless : découverte, liste, voyage, refus, sauvegarde. Aucune interface graphique.

« Bug-Testeur » (compte `bot`) marche jusqu'à un zaap A (carte 7411, Astrub par défaut), et le script vérifie par le
réseau (GA500<case>;<compétence>, WC, WU, WV, WUE, Im024, Im06) :
  1. arrivée sur la carte A : zaap A découvert (Im024 la 1re fois, ligne dans PLAYER_WAYPOINT) ;
  2. compétence 114 : liste « WC<carte sauvegardée>|A;0|… » (zaaps connus de la super-zone de A, coût 0), puis WV ferme la liste (WV renvoyé) ;
  3. WU sans liste ouverte -> WUE ;
  4. B (même super-zone) et C (autre super-zone) ajoutés dans PLAYER_WAYPOINT par SQL : la liste contient A et B, pas C ;
  5. WU de la carte courante, de C, d'une carte sans zaap -> WUE, la liste reste ouverte ;
  6. WU B -> WV puis nouvelle carte B, case d'arrivée praticable et différente de celle du zaap ;
  7. compétence 44 sur B -> Im06 et PLAYER.SAVED_MAP_ID / SAVED_CELL_ID = B / case d'arrivée ;
  8. liste ouverte sur B : « WC B|A;0|B;0 » (carte sauvegardée en tête), retour par WU A ; ré-arrivée sur A : pas de nouvel Im024.

Exemple (instance de test, zaaps activés : flavors/temporix) :
  FLAVOR=temporix DB_NAME=araknemu_temporix_test_a REALM_PORT=14444 GAME_PORT=15555 python3 -I scripts/test-zaap.py
Les cartes A, B, C sont des paramètres (--a --b --c) : les 33 zaaps sont listés par `--list`.
"""
from __future__ import annotations

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dofusbot import db, net  # noqa: E402
from dofusbot.bot import Bot  # noqa: E402
from dofusbot.world import B64_INDEX, World  # noqa: E402

ZAAP_OBJECTS = {7000, 7026, 7029, 4287}


def zaap_cell(data: str) -> int | None:
    """Case du zaap (couche 2 interactive, objet de ZAAP_OBJECTS), lue dans le mapData de la base."""
    for i in range(len(data) // 10):
        d = [B64_INDEX[c] for c in data[i * 10: i * 10 + 10]]
        number = ((d[0] & 2) << 12) + ((d[7] & 1) << 12) + (d[8] << 6) + d[9]
        if (d[7] & 2) >> 1 and number in ZAAP_OBJECTS:
            return i
    return None


def all_zaaps() -> dict[int, tuple[int, int]]:
    """carte -> (case du zaap, super-zone), calculé indépendamment du serveur."""
    rows = db.query("SELECT m.id, m.mapData, a.SUPERAREA_ID FROM maps m JOIN SUBAREA s ON s.SUBAREA_ID = m.SUBAREA_ID "
                    "JOIN AREA a ON a.AREA_ID = s.AREA_ID")
    found = {}
    for map_id, data, superarea in rows:
        cell = zaap_cell(data)
        if cell is not None:
            found[int(map_id)] = (cell, int(superarea))
    return found


def main() -> int:  # noqa: C901
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--a", type=int, default=7411, help="carte du 1er zaap (marche jusque-là)")
    ap.add_argument("--b", type=int, default=4263, help="autre zaap de la même super-zone que A")
    ap.add_argument("--c", type=int, default=10297, help="zaap d'une autre super-zone")
    ap.add_argument("--nozaap", type=int, default=7412, help="carte sans zaap (refus attendu)")
    ap.add_argument("--list", action="store_true", help="liste les zaaps de la base et quitte")
    ap.add_argument("--user", default="bot")
    ap.add_argument("--password", default="bot")
    ap.add_argument("--name", default="Bug-Testeur")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()
    t0 = time.monotonic()

    def log(msg):
        print(f"[{int(time.monotonic() - t0):4d}s] {msg}", flush=True)

    zaaps = all_zaaps()
    if args.list:
        for m, (cell, sa) in sorted(zaaps.items()):
            print(f"carte {m} case {cell} super-zone {sa}")
        print(f"{len(zaaps)} zaaps")
        return 0
    for name in ("a", "b", "c"):
        if getattr(args, name) not in zaaps:
            raise SystemExit(f"--{name} {getattr(args, name)} n'est pas une carte à zaap (voir --list)")
    if zaaps[args.a][1] != zaaps[args.b][1] or zaaps[args.a][1] == zaaps[args.c][1]:
        raise SystemExit("A et B doivent être dans la même super-zone, C dans une autre")
    if args.nozaap in zaaps:
        raise SystemExit(f"--nozaap {args.nozaap} a un zaap")

    problems: list[str] = []

    def check(ok: bool, msg: str) -> None:
        log(("ok   " if ok else "ÉCHEC ") + msg)
        if not ok:
            problems.append(msg)

    if db.ensure_account(args.user, args.password):
        log(f"compte {args.user} créé")
    try:
        conn = net.connect_game(args.user, args.password, log=log if args.verbose else None)
        player_id, ask = net.select_or_create(conn, args.name)
        bot = Bot(conn, player_id, World(), log=log)
        seen: list[str] = []
        base_on_packet = bot.on_packet

        def on_packet(p: str) -> None:
            seen.append(p)
            base_on_packet(p)

        bot.on_packet = on_packet
        pid = int(player_id)
        db.query(f"DELETE FROM PLAYER_WAYPOINT WHERE PLAYER_ID = {pid}")
        bot.on_packet(ask)
        bot.enter_game()
        bot.drain(1.0)

        def waypoints() -> set[int]:
            return {int(r[0]) for r in db.query(f"SELECT MAP_ID FROM PLAYER_WAYPOINT WHERE PLAYER_ID = {pid}")}

        def goto_zaap(map_id: int) -> None:
            """Marche jusqu'à la carte du zaap, puis sur une case voisine de l'objet."""
            if bot.map.id != map_id:
                log(f"trajet carte {bot.map.id} -> {map_id}")
                if not bot.travel({map_id}):
                    raise net.ProtocolError(f"carte {map_id} inatteignable depuis {bot.map.id}")
            cell = zaaps[map_id][0]
            near = sorted(bot.map.reachable(bot.cell, blocked=bot.occupied()), key=lambda c: bot.map.distance(c, cell))
            for c in near[:4]:
                if bot.move_to(c):
                    break

        def send_wait(packet: str, *prefixes: str, timeout: float = 5.0) -> str:
            bot.c.send(packet)
            return bot.wait(*prefixes, timeout=timeout)

        # 1. arrivée sur A (à pied, ou directement à l'entrée en jeu si le personnage y est déjà)
        goto_zaap(args.a)
        bot.drain(1.0)
        check(bot.map.id == args.a, f"arrivée sur la carte {args.a}")
        check(any(p.startswith("Im024") for p in seen), "message Im024 à la découverte")
        # Les zaaps traversés en chemin (Incarnam) sont découverts aussi : seuls ceux de la super-zone de A sont listés
        sa = zaaps[args.a][1]
        check(args.a in waypoints(), f"PLAYER_WAYPOINT contient {args.a} (obtenu {sorted(waypoints())})")

        def listed(*extra: int) -> str:
            return "|".join(f"{m};0" for m in sorted({m for m in waypoints() | set(extra) if zaaps[m][1] == sa}))

        # 2. liste, fermeture, WU sans liste
        wc = send_wait(f"GA500{zaaps[args.a][0]};114", "WC")
        saved = db.query(f"SELECT SAVED_MAP_ID FROM PLAYER WHERE PLAYER_ID = {pid}")[0][0]
        check(wc == f"WC{saved}|{listed()}", f"liste après découverte : {wc}")
        check(send_wait("WV", "WV") == "WV", "WV ferme la liste (WV renvoyé)")
        check(send_wait("WU" + str(args.b), "WUE", "WV", "GDM") == "WUE", "WU sans liste ouverte -> WUE")

        # 3. B et C connus
        db.query(f"INSERT IGNORE INTO PLAYER_WAYPOINT (PLAYER_ID, MAP_ID) VALUES ({pid}, {args.b}), ({pid}, {args.c})")
        wc = send_wait(f"GA500{zaaps[args.a][0]};114", "WC")
        expect = f"WC{saved}|{listed()}"
        check(wc == expect, f"liste avec B et C connus : {wc} (attendu {expect}, C exclu)")

        # 4. refus
        for target, why in ((args.a, "carte courante"), (args.c, "autre super-zone"), (args.nozaap, "carte sans zaap"),
                            (99999, "carte inconnue")):
            check(send_wait(f"WU{target}", "WUE", "WV", "GDM") == "WUE", f"WU {target} refusé ({why})")

        # 5. voyage vers B
        got = send_wait(f"WU{args.b}", "WUE", "WV")
        check(got == "WV", f"WU {args.b} -> WV (obtenu {got})")
        bot.wait("GDM|", timeout=5)
        bot.refresh_map()
        check(bot.map.id == args.b, f"carte {bot.map.id} après le voyage (attendu {args.b})")
        check(bot.cell in bot.map.walkable and bot.cell != zaaps[args.b][0],
              f"case d'arrivée {bot.cell} praticable et distincte du zaap ({zaaps[args.b][0]})")
        arrival_b = bot.cell
        check(args.b in waypoints(), "B reste dans PLAYER_WAYPOINT")

        # 6. sauvegarde sur B
        goto_zaap(args.b)
        im = send_wait(f"GA500{zaaps[args.b][0]};44", "Im06", "Im1")
        check(im.startswith("Im06"), f"compétence 44 -> {im}")

        # 7. retour vers A, liste avec la carte sauvegardée
        wc = send_wait(f"GA500{zaaps[args.b][0]};114", "WC")
        check(wc == f"WC{args.b}|{listed()}", f"liste sur B : {wc}")
        seen.clear()
        check(send_wait(f"WU{args.a}", "WUE", "WV") == "WV", f"WU {args.a} accepté")
        bot.wait("GDM|", timeout=5)
        bot.refresh_map()
        bot.drain(0.5)
        check(bot.map.id == args.a, f"retour sur la carte {args.a}")
        check(not any(p.startswith("Im024") for p in seen), "pas de nouvel Im024 sur un zaap déjà connu")
        bot.c.close()
        # Le personnage est enregistré en base à la déconnexion
        time.sleep(3)
        row = db.query(f"SELECT SAVED_MAP_ID, SAVED_CELL_ID FROM PLAYER WHERE PLAYER_ID = {pid}")[0]
        check(row[0] == str(args.b), f"SAVED_MAP_ID = {row[0]} en base (attendu {args.b})")
        check(row[1] == str(arrival_b), f"SAVED_CELL_ID = {row[1]} en base (case d'arrivée {arrival_b})")
    except net.ProtocolError as e:
        print(f"ÉCHEC : {e}")
        return 1

    if problems:
        print("ÉCHEC : " + " ; ".join(problems))
        return 1
    print(f"OK : zaaps {args.a} -> {args.b} -> {args.a} (liste, découverte, refus, sauvegarde)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
