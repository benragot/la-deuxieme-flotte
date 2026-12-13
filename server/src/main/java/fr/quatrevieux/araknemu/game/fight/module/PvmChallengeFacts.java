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

import fr.quatrevieux.araknemu.data.constant.Characteristic;
import fr.quatrevieux.araknemu.game.fight.Fight;
import fr.quatrevieux.araknemu.game.fight.castable.Castable;
import fr.quatrevieux.araknemu.game.fight.castable.closeCombat.CastableWeapon;
import fr.quatrevieux.araknemu.game.fight.castable.effect.Element;
import fr.quatrevieux.araknemu.game.fight.fighter.monster.MonsterFighter;
import fr.quatrevieux.araknemu.game.fight.fighter.player.PlayerFighter;
import fr.quatrevieux.araknemu.game.spell.Spell;
import fr.quatrevieux.araknemu.game.spell.effect.SpellEffect;
import org.checkerframework.checker.nullness.qual.Nullable;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.EnumSet;
import java.util.List;
import java.util.Set;
import java.util.function.Predicate;
import java.util.stream.Collectors;

/**
 * What the fighters can do at the start of a PvM fight. Used to check that a challenge is feasible.
 */
public final class PvmChallengeFacts {
    /** Elements of the effects 85 to 89 (percent life), 91 to 95 (steal life) and 96 to 100 (damage) */
    private static final Element[] EFFECT_ELEMENTS = {Element.WATER, Element.EARTH, Element.AIR, Element.FIRE, Element.NEUTRAL};

    private final List<PlayerFighter> players;
    private final List<MonsterFighter> monsters;

    public PvmChallengeFacts(Fight fight) {
        this(
            // The order of the teams is random, so do not rely on the team number
            fight.fighters().stream().filter(PlayerFighter.class::isInstance).map(PlayerFighter.class::cast).collect(Collectors.toList()),
            fight.fighters().stream().filter(MonsterFighter.class::isInstance).map(MonsterFighter.class::cast).collect(Collectors.toList())
        );
    }

    PvmChallengeFacts(List<PlayerFighter> players, List<MonsterFighter> monsters) {
        this.players = players;
        this.monsters = monsters;
    }

    public List<PlayerFighter> players() {
        return players;
    }

    public List<MonsterFighter> monsters() {
        return monsters;
    }

    boolean allPlayers(Predicate<PlayerFighter> predicate) {
        return players.stream().allMatch(predicate);
    }

    boolean hasMonster(int templateId) {
        return monsters.stream().anyMatch(monster -> monster.monster().id() == templateId);
    }

    boolean monstersHaveDifferentLevels() {
        return monsters.stream().mapToInt(MonsterFighter::level).distinct().count() > 1;
    }

    boolean bothGenders() {
        return players.stream().map(player -> player.player().spriteInfo().gender()).distinct().count() > 1;
    }

    /**
     * Difference between the two lowest (and distinct) levels of the players, or 0 if they all have the same level
     */
    int lowestLevelGap() {
        final int[] levels = players.stream().mapToInt(PlayerFighter::level).distinct().sorted().toArray();

        return levels.length < 2 ? 0 : levels[1] - levels[0];
    }

    int movementPoints(PlayerFighter player) {
        return player.characteristics().get(Characteristic.MOVEMENT_POINT);
    }

    /**
     * At least one player can cast this spell
     */
    boolean hasSpell(int spellId) {
        return players.stream().anyMatch(player -> spells(player).stream().anyMatch(spell -> spell.id() == spellId));
    }

    /**
     * At least one player has a spell or a weapon with one of these effects
     */
    boolean hasEffect(int... effects) {
        return players.stream().anyMatch(player -> actions(player).stream().anyMatch(action -> hasEffect(action, effects)));
    }

    /**
     * At least one player has one of these effects, but all of them can hurt the monsters without it
     */
    boolean canAvoidEffect(int... effects) {
        return hasEffect(effects) && allPlayers(player -> monsters.stream().allMatch(
            monster -> actions(player).stream().anyMatch(action -> !hasEffect(action, effects) && canHurt(player, action, monster))
        ));
    }

    private static boolean hasEffect(Castable action, int... effects) {
        return action.effects().stream().anyMatch(effect -> Arrays.stream(effects).anyMatch(id -> id == effect.effect()));
    }

    /**
     * The player has a real weapon (i.e. not its fists), which can hurt all the monsters
     */
    boolean canFightWithWeapon(PlayerFighter player) {
        final Castable weapon = player.closeCombat().orElse(null);

        return weapon instanceof CastableWeapon
            && weapon.apCost() <= player.characteristics().get(Characteristic.ACTION_POINT)
            && canHurtAllMonsters(player, weapon)
        ;
    }

    /**
     * For each monster, the player has at least one spell to hurt it
     */
    boolean canHurtAllMonstersWithSpells(PlayerFighter player) {
        return monsters.stream().allMatch(monster -> spells(player).stream().anyMatch(action -> canHurt(player, action, monster)));
    }

    boolean canHurtAllMonstersWithOneAction(PlayerFighter player) {
        // A spell which is not available on each turn is too slow to win a fight with it only
        return actions(player).stream()
            .filter(action -> action.constraints().launchDelay() <= 1)
            .anyMatch(action -> canHurtAllMonsters(player, action))
        ;
    }

    /**
     * All players have an attack of this element (and only this one), and no monster is immune to it
     */
    boolean canWinWithOnly(Element element) {
        return monsters.stream().allMatch(monster -> vulnerable(monster, element))
            && allPlayers(player -> actions(player).stream().anyMatch(action -> elements(player, action).equals(EnumSet.of(element))))
        ;
    }

    boolean canSpendAllActionPoints(PlayerFighter player) {
        return canSpend(
            player.characteristics().get(Characteristic.ACTION_POINT),
            spells(player).stream()
                .filter(spell -> spell.constraints().launchDelay() <= 1 && spell.constraints().requiredStates().length == 0)
                .collect(Collectors.toList())
        );
    }

    /**
     * Is there a combination of these spells whose cost is exactly the given action points ?
     */
    static boolean canSpend(int actionPoints, Collection<Spell> spells) {
        if (actionPoints < 0) {
            return false;
        }

        final boolean[] reachable = new boolean[actionPoints + 1];
        reachable[0] = true;

        for (Spell spell : spells) {
            final int cost = spell.apCost();

            if (cost <= 0) {
                continue;
            }

            final int perTurn = spell.constraints().launchPerTurn();
            final int max = spell.constraints().launchDelay() > 0 ? 1 : (perTurn > 0 ? perTurn : actionPoints / cost);

            for (int cast = 0; cast < max; ++cast) {
                for (int points = actionPoints; points >= cost; --points) {
                    reachable[points] |= reachable[points - cost];
                }
            }
        }

        return reachable[actionPoints];
    }

    private boolean canHurtAllMonsters(PlayerFighter player, Castable action) {
        return monsters.stream().allMatch(monster -> canHurt(player, action, monster));
    }

    private static boolean canHurt(PlayerFighter player, Castable action, MonsterFighter monster) {
        return elements(player, action).stream().anyMatch(element -> vulnerable(monster, element));
    }

    private static boolean vulnerable(MonsterFighter monster, Element element) {
        return monster.characteristics().get(element.percentResistance()) < 100;
    }

    /**
     * Spells that the player has enough action points to cast
     */
    private static List<Spell> spells(PlayerFighter player) {
        final List<Spell> spells = new ArrayList<>();

        for (Spell spell : player.spells()) {
            if (spell.apCost() <= player.characteristics().get(Characteristic.ACTION_POINT)) {
                spells.add(spell);
            }
        }

        return spells;
    }

    private static List<Castable> actions(PlayerFighter player) {
        final List<Castable> actions = new ArrayList<>(spells(player));

        player.closeCombat()
            .filter(weapon -> weapon.apCost() <= player.characteristics().get(Characteristic.ACTION_POINT))
            .ifPresent(actions::add)
        ;

        return actions;
    }

    /**
     * Elements of the damage of an action
     */
    private static Set<Element> elements(PlayerFighter player, Castable action) {
        final Set<Element> elements = EnumSet.noneOf(Element.class);

        for (SpellEffect effect : action.effects()) {
            final @Nullable Element element = element(player, action, effect.effect());

            if (element != null) {
                elements.add(element);
            }
        }

        return elements;
    }

    /**
     * Element of the damage of an effect, or null if it's not an elemental attack
     */
    static @Nullable Element element(PlayerFighter player, Castable action, int effectId) {
        if (effectId >= 91 && effectId <= 100) {
            // Mod fruits : all damage of the spells are converted to this element
            final @Nullable Element converted = action instanceof Spell ? player.player().properties().characteristics().fruitElement() : null;

            return converted != null ? converted : EFFECT_ELEMENTS[(effectId - 91) % 5];
        }

        return effectId >= 85 && effectId <= 89 ? EFFECT_ELEMENTS[effectId - 85] : null;
    }
}
