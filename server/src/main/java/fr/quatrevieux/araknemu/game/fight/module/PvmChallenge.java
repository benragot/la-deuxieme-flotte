/*
 * This file is part of Araknemu.
 *
 * Araknemu is free software: you can redistribute it and/or modify
 * it under the terms of the GNU Lesser General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * Araknemu is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU Lesser General Public License for more details.
 *
 * You should have received a copy of the GNU Lesser General Public License
 * along with Araknemu.  If not, see <https://www.gnu.org/licenses/>.
 *
 * Copyright (c) 2017-2026 Vincent Quatrevieux
 */

package fr.quatrevieux.araknemu.game.fight.module;

import fr.quatrevieux.araknemu.game.fight.castable.effect.Element;

import java.util.Arrays;
import java.util.function.Predicate;

/**
 * Challenges of the PvM fights, with the identifiers of the client (lang file "fightChallenge")
 *
 * The bonuses and the boss exclusions come from StarLoco.
 * The predicate tells if the challenge can be completed, and makes sense, with the fighters of the fight.
 *
 * Not implemented, because the server cannot guarantee that they are feasible : 5 (Econome), 19 (Mains propres), 38 (Blitzkrieg),
 * 42 (Deux pour le prix d'un), 47 (Contamination), and 50 (Le cheat des devs) which is a joke.
 */
public enum PvmChallenge {
    ZOMBIE(1, 40, 2, Category.MOVE, f -> f.allPlayers(p -> f.movementPoints(p) >= 1), 1045),
    STATUE(2, 35, 2, Category.MOVE, f -> true, 1045),
    DESIGNATED_FIRST(3, 20, 4, Category.KILL, f -> f.monsters().size() > 1, 780),
    DESIGNATED_LAST(4, 10, 5, Category.KILL, f -> f.monsters().size() > 1, 780),
    VERSATILE(6, 75, 5, Category.ACTION, f -> true),
    GARDENER(7, 15, 1, Category.ACTION, f -> f.hasSpell(367), 113),
    NOMAD(8, 25, 2, Category.MOVE, f -> f.allPlayers(p -> f.movementPoints(p) >= 1), 1045),
    BARBARIAN(9, 60, 3, Category.ACTION, f -> f.allPlayers(f::canFightWithWeapon), 1071),
    CRUEL(10, 35, 10, Category.KILL, f -> f.monstersHaveDifferentLevels(), 780),
    MYSTIC(11, 60, 5, Category.ACTION, f -> f.allPlayers(f::canHurtAllMonstersWithSpells)),
    GRAVEDIGGER(12, 10, 0, Category.ACTION, f -> f.hasSpell(373), 113),
    CASINO(14, 15, 1, Category.ACTION, f -> f.hasSpell(101)),
    ARACHNOPHILE(15, 15, 1, Category.ACTION, f -> f.hasSpell(370), 113),
    UNTOUCHABLE(17, 40, 5, Category.LIFE, f -> true, 1071),
    INCURABLE(18, 25, 5, Category.ACTION, f -> f.hasEffect(108)),
    ELEMENTARY(20, 55, 5, Category.ACTION, f -> Arrays.stream(Element.values()).anyMatch(f::canWinWithOnly), 1072, 1085, 1086, 1087, 612, 478, 568, 940, 1188),
    KEEP_MOVEMENT_POINTS(21, 20, 5, Category.ACTION, f -> f.canAvoidEffect(77, 127, 169)),
    KEEP_ACTION_POINTS(22, 20, 5, Category.ACTION, f -> f.canAvoidEffect(84, 101, 168), 1071),
    KEEP_SIGHT(23, 20, 5, Category.ACTION, f -> f.canAvoidEffect(116, 320)),
    STUBBORN(24, 70, 5, Category.ACTION, f -> f.allPlayers(f::canHurtAllMonstersWithOneAction)),
    ORDERED(25, 10, 10, Category.KILL, f -> f.monstersHaveDifferentLevels(), 780),
    FEMALES_KILL(28, 35, 2, Category.KILL, f -> f.bothGenders()),
    MALES_KILL(29, 35, 2, Category.KILL, f -> f.bothGenders()),
    LITTLE_ONES_FIRST(30, 40, 2, Category.KILL, f -> f.lowestLevelGap() > 0 && f.lowestLevelGap() <= 10),
    FOCUS(31, 20, 5, Category.KILL, f -> f.monsters().size() > 1, 780, 865, 866),
    ELITIST(32, 40, 2, Category.KILL, f -> f.monsters().size() > 1, 780, 865, 866),
    SURVIVOR(33, 15, 2, Category.LIFE, f -> f.players().size() > 1 && f.lowestLevelGap() <= 10),
    UNPREDICTABLE(34, 40, 5, Category.KILL, f -> f.monsters().size() > 1, 780),
    HITMAN(35, 10, 10, Category.KILL, f -> f.monsters().size() > 1, 780),
    BOLD(36, 30, 3, Category.MOVE, f -> true, 1072, 1085, 1086, 1087),
    STICKY(37, 30, 3, Category.MOVE, f -> f.players().size() > 1, 1045, 612),
    ANCHORITE(39, 30, 3, Category.MOVE, f -> f.players().size() > 1),
    FAINTHEARTED(40, 20, 5, Category.MOVE, f -> true),
    PETULANT(41, 15, 3, Category.ACTION, f -> f.allPlayers(f::canSpendAllActionPoints), 113),
    ABNEGATION(43, 25, 5, Category.ACTION, f -> f.hasEffect(108)),
    SHARING(44, 30, 3, Category.KILL, f -> f.players().size() > 1 && f.monsters().size() >= f.players().size(), 1188),
    DUEL(45, 35, 5, Category.KILL, f -> f.players().size() > 1 && f.monsters().size() > 1),
    EACH_ITS_MONSTER(46, 65, 10, Category.KILL, f -> f.players().size() > 1 && f.monsters().size() >= f.players().size(), 1188),
    MULES_FIRST(48, 95, 5, Category.KILL, f -> f.lowestLevelGap() > 10),
    PROTECT_MULES(49, 65, 3, Category.LIFE, f -> f.lowestLevelGap() > 10),
    ;

    /**
     * Two challenges of the same category are never given together : they can contradict each other
     */
    enum Category {
        MOVE, ACTION, KILL, LIFE
    }

    private final int id;
    private final int baseBonus;
    private final int bonusPerMonster;
    private final Category category;
    private final Predicate<PvmChallengeFacts> feasible;
    private final int[] excludedBosses;

    PvmChallenge(int id, int baseBonus, int bonusPerMonster, Category category, Predicate<PvmChallengeFacts> feasible, int... excludedBosses) {
        this.id = id;
        this.baseBonus = baseBonus;
        this.bonusPerMonster = bonusPerMonster;
        this.category = category;
        this.feasible = feasible;
        this.excludedBosses = excludedBosses;
    }

    public int id() {
        return id;
    }

    /**
     * Bonus of experience and drop, in percent
     */
    public int bonus(int monsters) {
        return baseBonus + bonusPerMonster * monsters;
    }

    /**
     * Can the players complete this challenge on this fight ?
     */
    public boolean feasible(PvmChallengeFacts facts) {
        return Arrays.stream(excludedBosses).noneMatch(facts::hasMonster) && feasible.test(facts);
    }

    /**
     * Can both challenges be given on the same fight ?
     */
    public boolean compatible(PvmChallenge other) {
        return category != other.category
            // Fighting only with the weapon already imposes the position
            && !(this == BARBARIAN && other.category == Category.MOVE)
            && !(other == BARBARIAN && category == Category.MOVE)
        ;
    }
}
