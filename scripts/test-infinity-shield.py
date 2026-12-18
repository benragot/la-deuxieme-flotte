#!/usr/bin/env python3
"""Test de bout en bout du Gardien et du Bouclier de l'Infini (TemporiX), headless, rejouable. Aucune interface graphique.

« Bug-Testeur » (compte `bot`, jamais un personnage de l'humain) est remis à zéro par SQL (hors ligne : objets, banque,
kamas, position) puis, par le réseau :
  A. reçoit 10 potions de l'alchimiste (PNJ 9121) de la carte 952, en boit une -> Palais des Lacs (10853), retour au zaap
     proposé au palais seulement, deuxième potion ; parle au Gardien (PNJ 9120) : bouclier donné (OAKO,
     base : effet 7d1 rang 1), redemandé -> refusé ; équipé (OM) : stats As = +8 vitalité, +2 % dommages ;
     concasseur ouvert par le Gardien : équipements brisés (EcK, runes) ; « Nourris mon bouclier » avec le bouclier ÉQUIPÉ : rang attendu
     (calculé par ce script, indépendamment du serveur), effets 2001 / vitalité / dommages / prospection dans OAKO et dans
     As, vie cohérente ; vente du bouclier à un PNJ refusée ; déconnexion / reconnexion : même rang ;
  B. du rang 999 au rang 1000 : +7500 vitalité, +2000 % dommages, +200 prospection ; les runes en trop restent
     (les plus petites sont mangées d'abord) ;
  C. objet rayonnant (effet 2000) : équipé, mis en banque et repris, effets inchangés ;
     fée d'artifice achetée au marchand puis utilisée (effet 654 : GA 228 diffusé sur la carte) ;
  D. depuis la statue d'Incarnam (10300, départ de toutes les classes) : potions de l'alchimiste, une bue -> palais.
Exemple (instance de test, base neuve) :
  FLAVOR=temporix DB_NAME=araknemu_temporix_test_f REALM_PORT=22444 GAME_PORT=23555 python3 -I scripts/test-infinity-shield.py
"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dofusbot import db, net, testkit  # noqa: E402
from dofusbot.db import fixed_effects  # noqa: E402

SHIELD, GUARDIAN, QUESTION = 50001, 9120, 99150
GIVE, FEED = 99151, 99152
START_MAP, START_CELL, PALACE_MAP, PALACE_CELL = 952, 204, 10853, 403
CRUSHER = 99154
POTION, ALCHEMIST, ALCHEMIST_QUESTION = 50002, 9121, 99160
SHIELD_SLOT = 15
VITALITY_AT, PERCENT_DAMAGE_AT = 3, 13  # index dans la liste des caractéristiques de « As » (Characteristic.values())
RA_FO, FO = 1551, 1519  # runes : 10 points (poids 10) et 1 point
RING = 2425  # Amulette du Bouftou (niveau 3, force et intelligence), emplacement 0 : base du test de l'objet rayonnant
RING_SLOT = 0
EQUIPMENT = [892, 1497, 6500, 6804]  # à briser (niveaux 4 à 100)


# --- règles du bouclier, réécrites ici (indépendantes du serveur) ---------------------------------------------------
def cost(rank: int) -> int:
    """Coût du rang r -> r+1 en centièmes de point : 500 + r³ / 550."""
    return 500 + rank ** 3 // 550


def advance(rank: int, progress: int, weight: int) -> tuple[int, int]:
    progress += weight
    while rank < 1000 and progress >= cost(rank):
        progress -= cost(rank)
        rank += 1
    return (1000, 0) if rank >= 1000 else (rank, progress)


def bonuses(rank: int) -> tuple[int, int, int]:
    p = lambda m: (m * rank + 500) // 1000  # noqa: E731
    return p(7500), p(2000), p(200)


def parse_effects(effects: str) -> dict[str, tuple[int, int, int]]:
    out = {}
    for e in filter(None, effects.split(",")):
        f = e.split("#")
        out[f[0]] = (int(f[1] or "0", 16), int(f[2] or "0", 16), int(f[3] or "0", 16))
    return out


def shield_state(effects: str) -> tuple[int, int]:
    """(rang, progression en centièmes) d'après l'effet 7d1 : min = rang, max = points entiers, special = centièmes."""
    rank, points, centi = parse_effects(effects)["7d1"]
    return rank, points * 100 + centi


def main() -> int:  # noqa: C901
    ap = testkit.parser(__doc__)
    args = ap.parse_args()
    db.require_test()
    log = testkit.logger()
    problems, check = testkit.checker(log)

    # ---- 0. le personnage existe ; remise à zéro hors ligne
    pid = testkit.prepare_character(args, log)
    account = int(db.query(f"SELECT ACCOUNT_ID FROM PLAYER WHERE PLAYER_ID = {pid}")[0][0])

    def reset() -> None:
        db.query(f"DELETE FROM PLAYER_ITEM WHERE PLAYER_ID = {pid}")
        db.query(f"DELETE FROM BANK_ITEM WHERE ACCOUNT_ID = {account}")
        db.query(f"UPDATE PLAYER SET MAP_ID = {START_MAP}, CELL_ID = {START_CELL}, PLAYER_KAMAS = 200000, PLAYER_LEVEL = 10 WHERE PLAYER_ID = {pid}")

    def give(entry: int, template: int, effects: str, qty: int = 1, pos: int = -1) -> None:
        db.query("INSERT INTO PLAYER_ITEM (PLAYER_ID, ITEM_ENTRY_ID, ITEM_TEMPLATE_ID, ITEM_EFFECTS, QUANTITY, POSITION) VALUES "
                 f"({pid}, {entry}, {template}, {db.sql_str(effects)}, {qty}, {pos})")

    def template_effects(tid: int) -> str:
        return db.query(f"SELECT IFNULL(ITEM_EFFECTS, '') FROM ITEM_TEMPLATE WHERE ITEM_TEMPLATE_ID = {tid}")[0][0]

    def inventory() -> dict[int, tuple[int, int, int, str]]:
        """entrée -> (modèle, quantité, position, effets) depuis la base (chaque changement est enregistré)."""
        return {int(e): (int(t), int(q), int(p), fx) for e, t, q, p, fx in db.query(
            f"SELECT ITEM_ENTRY_ID, ITEM_TEMPLATE_ID, QUANTITY, POSITION, IFNULL(ITEM_EFFECTS, '') FROM PLAYER_ITEM WHERE PLAYER_ID = {pid}")}

    def shield_entry() -> tuple[int, tuple[int, int, int, str]] | None:
        return next(((e, v) for e, v in inventory().items() if v[0] == SHIELD), None)

    def rune_weight() -> int:
        """Poids des runes de l'inventaire, en centièmes de point (table du serveur lue dans RuneTable.java)."""
        return sum(runes[t][1] * q for t, q, _, _ in inventory().values() if t in runes)

    runes = testkit.rune_table()

    class Session:
        """Connexion du personnage : état du bot, paquets reçus."""

        def __init__(self) -> None:
            self.seen: list[str] = []
            self.bot = testkit.connect(args, log, capture=self.seen)
            self.ask = next(p for p in self.seen if p.startswith("ASK"))

        def close(self) -> None:
            self.bot.c.close()
            time.sleep(3)

        def send(self, packet: str, wait: float = 0.8) -> list[str]:
            self.seen.clear()
            self.bot.c.send(packet)
            self.bot.drain(wait)
            return list(self.seen)

        def stat(self, index: int) -> tuple[int, int]:
            """(base, équipement) d'une caractéristique dans le dernier « As »."""
            f = self.bot.as_packet.split("|")[9 + index].split(",")
            return int(f[0]), int(f[1])

        def discernment(self) -> int:
            return int(self.bot.as_packet.split("|")[8])

        def life(self) -> tuple[int, int]:
            a, b = self.bot.as_packet.split("|")[5].split(",")
            return int(a), int(b)

        def talk(self, response: int) -> list[str]:
            """Va près du Gardien, ouvre le dialogue et choisit la réponse. Renvoie les paquets reçus."""
            bot = self.bot
            bot.c.send(f"DC{bot.go_npc(GUARDIAN)}")
            dq = bot.wait("DQ", "DCE", timeout=5)
            if dq != f"DQ{QUESTION}|{CRUSHER};{GIVE};{FEED};{GIVE + 2}":
                raise net.ProtocolError(f"question du Gardien inattendue : {dq}")
            self.seen.clear()
            bot.c.send(f"DR{QUESTION}|{response}")
            bot.drain(1.5)
            return list(self.seen)

        def alchemist(self, palace: bool, response: int) -> list[str]:
            bot = self.bot
            bot.c.send(f"DC{bot.go_npc(ALCHEMIST)}")
            dq = bot.wait("DQ", "DCE", timeout=5)
            answers = [1, 2, 3] if palace else [1, 3]
            check(dq == f"DQ{ALCHEMIST_QUESTION}|" + ";".join(str(ALCHEMIST_QUESTION + n) for n in answers), f"réponses de l'alchimiste : {dq}")
            got = self.send(f"DR{ALCHEMIST_QUESTION}|{ALCHEMIST_QUESTION + response}", 1.5)
            if bot.cell is None:  # téléporté
                bot.refresh_map()
            return got

        def drink(self) -> None:
            entry, before = next((e, v[1]) for e, v in inventory().items() if v[0] == POTION)
            self.send(f"OU{entry}", 2.0)
            if self.bot.cell is None:  # téléporté
                self.bot.refresh_map()
            left = sum(v[1] for v in inventory().values() if v[0] == POTION)
            check((self.bot.map.id, self.bot.cell) == (PALACE_MAP, PALACE_CELL), f"potion : carte {self.bot.map.id} case {self.bot.cell}")
            check(left == before - 1, f"une seule potion bue ({before} -> {left})")

    def oako(packets: list[str], template: int = SHIELD) -> list[tuple[int, int, str]]:
        """(entrée, position, effets) des OAKO d'un modèle."""
        out = []
        for p in packets:
            if p.startswith("OAKO"):
                f = p[4:].split("~")
                if int(f[1], 16) == template:
                    out.append((int(f[0], 16), int(f[3], 16) if f[3] else -1, f[4]))
        return out

    def messages(packets: list[str]) -> list[str]:
        return [p for p in packets if p.startswith("cs")]

    try:
        # ===================================================================================================
        log("A. donner, équiper, briser, nourrir (bouclier équipé)")
        reset()
        for n, tid in enumerate(EQUIPMENT, start=1):
            give(n, tid, fixed_effects(template_effects(tid)))
        s = Session()
        bot = s.bot
        check(bot.map.id == START_MAP, f"départ carte {bot.map.id}")
        s.alchemist(False, 1)
        check(sum(v[1] for v in inventory().values() if v[0] == POTION) == 10, "10 potions reçues")
        s.drink()
        s.alchemist(True, 2)
        check(bot.map.id == 951, f"retour au zaap d'Amakna (carte {bot.map.id})")
        s.drink()
        guardian = bot.sprites.get(bot.npc(GUARDIAN))
        check(guardian is not None and guardian[0] == 297, f"Gardien visible au palais (sprite {guardian})")

        got = s.talk(GIVE)
        new = oako(got)
        check(len(new) == 1, f"bouclier donné (OAKO {new})")
        entry = new[0][0]
        row = shield_entry()
        check(row is not None and shield_state(row[1][3]) == (1, 0), f"base : rang 1, 0 point ({row and row[1][3]})")
        check(row is not None and parse_effects(row[1][3]).get("7d") == (8, 0, 0) and parse_effects(row[1][3]).get("8a") == (2, 0, 0),
              "effets du rang 1 : +8 vitalité, +2 dommages, pas de prospection")
        check(bool(messages(got)), f"message du serveur : {messages(got)}")
        got = s.talk(GIVE)
        check(not oako(got) and bool(messages(got)), f"redemandé : refusé avec message ({messages(got)})")
        check(sum(1 for v in inventory().values() if v[0] == SHIELD) == 1, "un seul bouclier en base")

        vit0, dmg0, disc0 = s.stat(VITALITY_AT)[1], s.stat(PERCENT_DAMAGE_AT)[1], s.discernment()
        got = s.send(f"OM{entry}|{SHIELD_SLOT}")
        check(any(p == f"OM{entry}|{SHIELD_SLOT}" for p in got), "bouclier équipé (OM)")
        check(s.stat(VITALITY_AT)[1] == vit0 + 8 and s.stat(PERCENT_DAMAGE_AT)[1] == dmg0 + 2, "As : +8 vitalité, +2 % dommages")

        # concasseur
        check("ECK3|8;181" in s.talk(CRUSHER), "fenêtre du concasseur")
        for n in range(1, len(EQUIPMENT) + 1):
            s.send(f"EMO+{n}|1", 0.4)
        got = s.send("EK", 1.5)
        check("EcK" in got, "équipements brisés (EcK)")
        s.send("EV", 0.5)
        weight = rune_weight()
        check(weight > 0 and not any(v[0] in EQUIPMENT for v in inventory().values()), f"runes reçues : {weight / 100:.2f} points")

        # nourrir, bouclier équipé
        life_before, max_before = s.life()
        got = s.talk(FEED)
        rank, progress = advance(1, 0, weight)
        new = oako(got)
        check(len(new) == 1 and new[0][1] == SHIELD_SLOT, f"nouveau bouclier OAKO toujours équipé en {SHIELD_SLOT} ({new})")
        row = shield_entry()
        check(row is not None and shield_state(row[1][3]) == (rank, progress), f"rang attendu {rank} (+{progress}) : base {row and shield_state(row[1][3])}")
        check(new and shield_state(new[0][2]) == (rank, progress), "paquet OAKO : même rang et mêmes points")
        vit, dmg, prosp = bonuses(rank)
        fx = parse_effects(new[0][2]) if new else {}
        check(fx.get("7d") == (vit, 0, 0) and fx.get("8a") == (dmg, 0, 0) and (fx.get("b0", (0, 0, 0))[0] == prosp), f"effets du paquet : vitalité {vit}, dommages {dmg}, prospection {prosp} ({fx})")
        check(s.stat(VITALITY_AT)[1] == vit0 + vit and s.stat(PERCENT_DAMAGE_AT)[1] == dmg0 + dmg, f"As : vitalité {s.stat(VITALITY_AT)[1] - vit0}, dommages {s.stat(PERCENT_DAMAGE_AT)[1] - dmg0}")
        check(s.discernment() == disc0 + prosp, f"As : prospection +{s.discernment() - disc0} (attendu +{prosp})")
        life, mx = s.life()
        check(mx == max_before + vit - 8 and life >= life_before, f"vie {life}/{mx} (avant {life_before}/{max_before}) : barre cohérente")
        check(rune_weight() == 0, "toutes les runes ont été mangées")
        check(bool(messages(got)), f"message du résultat : {messages(got)}")
        state_a = (rank, progress)

        # vente refusée
        bot.c.send(f"ER0|{bot.go_npc(9107)}")  # marchand de boucliers
        got_store = bot.wait("ECK", timeout=5)
        check(got_store.startswith("ECK0"), f"boutique ouverte ({got_store})")
        entry = shield_entry()[0]
        got = s.send(f"ES{entry}|1", 1.0)
        check("ESE" in got, f"vente du bouclier refusée ({[p for p in got if p.startswith('ES')]})")
        check(shield_entry() is not None, "le bouclier est toujours là")
        s.send("EV", 0.5)

        s.close()
        s = Session()
        bot = s.bot
        check(shield_state(shield_entry()[1][3]) == state_a, f"après reconnexion : rang {shield_state(shield_entry()[1][3])} = {state_a}")
        check(shield_entry()[1][2] == SHIELD_SLOT, "toujours équipé après reconnexion")
        asked = [x.split("~") for x in s.ask.split("|")[10].split(";") if x] if s.ask.count("|") >= 10 else []
        sent = [x for x in asked if int(x[1], 16) == SHIELD]
        check(len(sent) == 1 and shield_state(sent[0][4]) == state_a and sent[0][3] == f"{SHIELD_SLOT:x}", f"ASK : bouclier {sent}")
        check(s.stat(VITALITY_AT)[1] == vit0 + bonuses(state_a[0])[0], f"stats après reconnexion : {bot.as_packet[:60]}")
        s.close()

        # ===================================================================================================
        log("B. rang 1000 : runes en trop gardées")
        reset()
        give(1, SHIELD, template_effects(SHIELD))
        db.query(f"UPDATE PLAYER_ITEM SET ITEM_EFFECTS = '7d1#3e7#0#0#0d0+999,7d#8#0#0#0d0+8,8a#2#0#0#0d0+2' WHERE PLAYER_ID = {pid} AND ITEM_ENTRY_ID = 1")
        give(2, FO, template_effects(FO), qty=50)
        give(3, RA_FO, template_effects(RA_FO), qty=2500)
        db.query(f"UPDATE PLAYER_ITEM SET POSITION = {SHIELD_SLOT} WHERE PLAYER_ID = {pid} AND ITEM_ENTRY_ID = 1")
        db.query(f"UPDATE PLAYER SET MAP_ID = {PALACE_MAP}, CELL_ID = {PALACE_CELL} WHERE PLAYER_ID = {pid}")
        s = Session()
        bot = s.bot
        vit0 = s.stat(VITALITY_AT)[1] - 8
        dmg0 = s.stat(PERCENT_DAMAGE_AT)[1] - 2
        disc0 = s.discernment()
        need = cost(999)
        got = s.talk(FEED)
        row = shield_entry()
        check(row is not None and shield_state(row[1][3]) == (1000, 0), f"rang {row and shield_state(row[1][3])}")
        fx = parse_effects(row[1][3]) if row else {}
        check(fx.get("7d") == (7500, 0, 0) and fx.get("8a") == (2000, 0, 0) and fx.get("b0") == (200, 0, 0), f"effets : {fx}")
        check(s.stat(VITALITY_AT)[1] == vit0 + 7500, f"As : vitalité +{s.stat(VITALITY_AT)[1] - vit0} (attendu +7500)")
        check(s.stat(PERCENT_DAMAGE_AT)[1] == dmg0 + 2000, f"As : dommages +{s.stat(PERCENT_DAMAGE_AT)[1] - dmg0} % (attendu +2000)")
        check(s.discernment() == disc0 + 200, f"As : prospection +{s.discernment() - disc0} (attendu +200)")
        left = {t: q for t, q, _, _ in inventory().values() if t in (FO, RA_FO)}
        eaten_ra = -(-(need - 100 * 50) // 1000)  # les 50 petites runes d'abord, puis le minimum de grosses
        check(left.get(FO, 0) == 0 and left.get(RA_FO) == 2500 - eaten_ra, f"runes en trop gardées : {left} (attendu Ra Fo {2500 - eaten_ra})")
        check(left.get(RA_FO, 0) > 0, "il reste des runes")
        got = s.talk(FEED)
        check(left == {t: q for t, q, _, _ in inventory().values() if t in (FO, RA_FO)}, "rang maximal : plus rien n'est mangé")
        s.close()

        # ===================================================================================================
        log("C. objet rayonnant (équipé, banque) et fée d'artifice")
        reset()
        base = template_effects(RING)
        ring_fx = fixed_effects(base)
        radiant = ",".join(f"{e.split('#')[0]}#{(int(e.split('#')[1], 16) * 3 + 1) // 2:x}#0#0#0d0+{(int(e.split('#')[1], 16) * 3 + 1) // 2}"
                           for e in ring_fx.split(",")) + ",7d0#0#0#0#0d0+0"
        give(1, RING, radiant)
        s = Session()
        bot = s.bot
        ring_boost = {k: v[0] for k, v in parse_effects(radiant).items() if k != "7d0"}
        before = {k: s.stat(i) for k, i in (("7e", 7), ("76", 2))}
        got = s.send(f"OM1|{RING_SLOT}", 0.8)
        check(any(p == f"OM1|{RING_SLOT}" for p in got), "amulette rayonnante équipée")
        check(s.stat(7)[1] - before["7e"][1] == ring_boost["7e"] and s.stat(2)[1] - before["76"][1] == ring_boost["76"],
              f"As : bonus x1,5 réels ({ring_boost})")
        s.send("OM1|-1", 0.8)
        check(bot.go_bank(), "banque : amulette déposée")
        in_bank = db.query(f"SELECT ITEM_EFFECTS FROM BANK_ITEM WHERE ACCOUNT_ID = {account} AND ITEM_TEMPLATE_ID = {RING}")
        check(in_bank == [[radiant]], f"en banque, effets inchangés ({in_bank})")
        bankers = bot.bank_maps()
        check(bot.travel(set(bankers)), "retour chez le banquier")
        bot.c.send(f"DC{bot.go_npc(*bankers[bot.map.id])}")
        bot.wait("DQ", timeout=5)
        bot.c.send("DR318|259")
        check(bot.wait("ECK", timeout=5).startswith("ECK5"), "banque rouverte")
        bank_entry = int(db.query(f"SELECT ITEM_ENTRY_ID FROM BANK_ITEM WHERE ACCOUNT_ID = {account} AND ITEM_TEMPLATE_ID = {RING}")[0][0])
        got = s.send(f"EMO-{bank_entry}|1", 1.0)
        s.send("EV", 0.5)
        back = [v for v in inventory().values() if v[0] == RING]
        check(len(back) == 1 and back[0][3] == radiant, f"objet repris, effets inchangés ({back and back[0][3]})")
        entry = next(e for e, v in inventory().items() if v[0] == RING)
        s.send(f"OM{entry}|{RING_SLOT}", 0.8)
        check(s.stat(7)[1] - before["7e"][1] == ring_boost["7e"], "rééquipé : bonus identiques")

        # fée d'artifice : achat chez l'Aubergiste (9112) puis utilisation ; l'alchimiste d'Astrub ramène au palais
        check(bot.travel({7411}), "marche jusqu'au zaap d'Astrub")
        s.alchemist(False, 1)
        s.drink()
        check(bot.travel({9015}), "le palais se quitte à pied")  # pas l'inverse : porte de maison (9015:207) non gérée par le serveur
        s.drink()
        bot.c.send(f"ER0|{bot.go_npc(9112)}")
        check(bot.wait("ECK", timeout=5).startswith("ECK0"), "boutique de l'Aubergiste")
        fairy = 2240
        got = s.send(f"EB{fairy}|1", 1.0)
        s.send("EV", 0.5)
        entries = [e for e, v in inventory().items() if v[0] == fairy]
        check(len(entries) == 1, f"fée {fairy} achetée ({[p for p in got if p.startswith('EB')]})")
        cell = next(c for c in sorted(bot.map.walkable) if c != bot.cell)
        got = s.send(f"OU{entries[0]}|0|{cell}", 1.5)
        fw = [p for p in got if p.startswith("GA") and ";228;" in p]
        check(bool(fw), f"fée utilisée : effet 654 pris en charge ({fw})")
        log("  quantité de fées après usage : " + str(sum(v[1] for v in inventory().values() if v[0] == fairy)))
        s.close()

        log("D. alchimiste de la statue d'Incarnam (départ des nouveaux personnages)")
        db.query(f"UPDATE PLAYER SET MAP_ID = 10300, CELL_ID = 320 WHERE PLAYER_ID = {pid}")
        s = Session()
        bot = s.bot
        check(bot.map.id == 10300, f"départ à Incarnam (carte {bot.map.id})")
        s.alchemist(False, 1)
        s.drink()
        s.close()
    except (net.ProtocolError, StopIteration, KeyError, IndexError) as e:
        problems.append(f"{type(e).__name__} {e}")
    return testkit.finish(problems, "Gardien et Bouclier de l'Infini de bout en bout")


if __name__ == "__main__":
    sys.exit(main())
