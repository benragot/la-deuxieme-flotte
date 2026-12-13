#!/usr/bin/env python3
"""Simule une partie de TemporiX du niveau 1 au niveau 200 et donne le rang atteint par le Bouclier de l'Infini.

But de réglage (humain, 13/12) : un joueur qui monte de 1 à 200 en brisant tout son butin finit au rang 600 environ (60 %).
À relancer après tout changement de RATE_XP, EQUIPMENT_DROP, prix des marchands ou coût des rangs (InfinityShield.java).

Modèle (moyennes, sans hasard), lu dans la base du jeu, en lecture seule, et calqué sur PvmXpProvider, EquipmentDropProvider,
PvmItemDropProvider et CrusherService :
  * joueur seul, qui combat des monstres de 70 % à 105 % de son niveau, selon leur fréquence sur les cartes (sans les
    quelques monstres à l'XP aberrante, plus de 10 fois la médiane) ; tout le butin est brisé (rendement moyen 65 %) et toutes les runes données au bouclier ;
  * les défis multiplient autant l'XP que le butin : sans effet sur le résultat ;
  * sagesse et prospection d'un équipement ordinaire (WISDOM, PROSPECTION), plus la prospection du bouclier.
Affiche aussi l'équipement de marchand le plus rentable à briser (points par kama) et le rang que paierait la fortune gagnée.

Usage : FLAVOR=temporix python3 -I scripts/simulate-temporix-shield.py
"""
import re
import sys
from bisect import bisect_right
from collections import defaultdict
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_temporix import crush_weight  # noqa: E402
from dofusbot.db import query  # noqa: E402

JAVA = ROOT / "server/src/main/java/fr/quatrevieux/araknemu"
FLAVOR = (ROOT / "flavors/temporix/flavor.env").read_text()
RATE_XP, RATE_DROP, EQUIPMENT_DROP, RADIANT = (
    float(re.search(rf"{k}:=([\d.]+)", FLAVOR)[1]) for k in ("RATE_XP", "RATE_DROP", "EQUIPMENT_DROP", "RADIANT_CHANCE"))
COST_DIVISOR = int(re.search(r"COST_DIVISOR = (\d+)", (JAVA / "game/player/infinity/InfinityShield.java").read_text())[1])
WISDOM, PROSPECTION = 0.5, 0.25  # par niveau du joueur, en plus des 100 de prospection de base


def main() -> None:
    level, weight, price, types, names = {}, {}, {}, {}, {}
    for i, t, lvl, eff, p, name in query("SELECT ITEM_TEMPLATE_ID, ITEM_TYPE, ITEM_LEVEL, ITEM_EFFECTS, PRICE, ITEM_NAME FROM ITEM_TEMPLATE"):
        i = int(i)
        level[i], types[i], price[i], names[i] = int(lvl), int(t), int(p), name
        breakable = types[i] in {*range(1, 12), 16, 17, 18, 19, 20, 21, 22, 81, 82}
        weight[i] = crush_weight(eff) if breakable else 0.0

    family = {int(m): int(f) for m, f in query("SELECT MONSTER_ID, FAMILY_ID FROM EQUIPMENT_DROP_MONSTER")}
    pool = defaultdict(list)
    for f, i in query("SELECT FAMILY_ID, ITEM_TEMPLATE_ID FROM EQUIPMENT_DROP_FAMILY"):
        pool[int(f)].append(int(i))
    natural, resale = defaultdict(float), defaultdict(float)
    for m, i, q, r in query("SELECT MONSTER_ID, ITEM_TEMPLATE_ID, QUANTITY, RATE FROM MONSTER_REWARD_ITEM"):
        i, n = int(i), int(q) * min(1.0, float(r) * RATE_DROP / 100)
        natural[int(m)] += weight.get(i, 0) * n
        if not weight.get(i):
            resale[int(m)] += price.get(i, 0) * n  # ressources revendues au prix plein (RESOURCE_SELL_RATE)

    # Fréquence de chaque monstre et niveau sur les cartes
    spawns = defaultdict(float)
    for data, n in query("SELECT MONSTERS, COUNT(*) FROM MONSTER_GROUP JOIN MONSTER_GROUP_POSITION USING (MONSTER_GROUP_ID) GROUP BY MONSTER_GROUP.MONSTER_GROUP_ID"):
        parts = [(int(m[1]), int(m[2] or 1), int(m[3] or m[2] or 9999), int(m[4] or 1))
                 for m in re.finditer(r"(\d+)(?:,(\d+)(?:,(\d+))?)?(?:x(\d+))?(?:\||$)", data)]
        rate = sum(p[3] for p in parts)
        for mid, low, high, r in parts:
            spawns[mid, low, high] += float(n) * r / rate
    rewards = {int(m): ((int(a) + int(b)) / 2, [int(x or 0) for x in xp.split("|")])
               for m, a, b, xp in query("SELECT MONSTER_ID, MIN_KAMAS, MAX_KAMAS, EXPERIENCES FROM MONSTER_REWARD")}
    grades = {int(m): [int(g.split("@")[0]) for g in c.split("|")]
              for m, c in query("SELECT MONSTER_ID, CHARACTERISTICS FROM MONSTER_TEMPLATE")}

    top = max(level[i] for items in pool.values() for i in items)
    by_level = defaultdict(list)  # niveau -> [apparitions, XP, butin famille, butin normal, kamas]
    for (mid, low, high), n in spawns.items():
        if mid not in rewards or mid not in family:
            continue
        kamas, xps = rewards[mid]
        fit = [(g, x) for g, x in zip(grades[mid], xps) if low <= g <= high]
        for g, x in fit:
            base, down = min(g, top), 10
            while not (found := [i for i in pool[family[mid]] if base - down <= level[i] <= base + 10]) and base > down:
                down += 5
            drop = sum(weight[i] for i in found) * EQUIPMENT_DROP / 100 * (1 + RADIANT / 200)
            by_level[g].append([n / len(fit) * v for v in (1, x, drop, natural[mid], kamas + resale[mid])])

    thresholds = [int(x) for (x,) in query("SELECT EXPERIENCE FROM PLAYER_XP ORDER BY PLAYER_LEVEL")]
    totals = [0, 0]
    for rank in range(1, 1000):
        totals.append(totals[-1] + 500 + rank ** 3 // COST_DIVISOR)
    rank_of = lambda w: min(1000, bisect_right(totals, w, 1) - 1)  # noqa: E731

    got = kamas = kills = 0.0
    print("niveau  monstres   points    rang   kamas")
    for lvl in range(1, 200):
        need = thresholds[lvl] - thresholds[lvl - 1]
        near = [m for g in by_level if 0.7 * lvl <= g <= max(1.05 * lvl, 6) for m in by_level[g]]
        limit = 10 * median(m[1] / m[0] for m in near)
        near = [m for m in near if m[1] / m[0] <= limit]
        n, xp, drop, usual, money = (sum(c) for c in zip(*near))
        # PvmXpProvider pour un joueur seul : 1,3 (niveaux des équipes) x 1 (un seul gagnant) x 2 (part du joueur)
        fights = need / (xp / n * RATE_XP * 1.3 * 2 * (1 + WISDOM * lvl / 100))
        prospection = 100 + PROSPECTION * lvl + rank_of(got) / 5
        got += fights * (drop / n * prospection / 100 + usual / n)
        kamas += fights * money / n
        kills += fights
        if (lvl + 1) % 20 == 0 or lvl == 198:
            print(f"{lvl + 1:6}{kills:10.0f}{got / 100:9.0f}{rank_of(got):8}{kamas:12.0f}   (+{(drop / n * prospection / 100 + usual / n) / 100:.1f} pts/monstre)")

    sold = {int(i) for (s,) in query("SELECT STORE_ITEMS FROM NPC_TEMPLATE WHERE STORE_ITEMS <> '' AND NPC_TEMPLATE_ID IN (SELECT NPC_TEMPLATE_ID FROM NPC)")
            for i in s.split(",")}
    best = sorted((i for i in sold if weight.get(i)), key=lambda i: price[i] / weight[i])
    print("\nMarchands, kamas par point de bouclier :")
    for i in best[:8] + best[len(best) // 2:len(best) // 2 + 1]:
        print(f"  {names[i]} (niv. {level[i]}) : {price[i]} k -> {weight[i] / 100:.2f} points, {price[i] * 100 / weight[i]:.1f} k/point")
    print(f"Rang 1000 = {totals[1000] / 100:.0f} points ; rang payé par la fortune gagnée : {rank_of(kamas / price[best[0]] * weight[best[0]])}")


if __name__ == "__main__":
    main()
