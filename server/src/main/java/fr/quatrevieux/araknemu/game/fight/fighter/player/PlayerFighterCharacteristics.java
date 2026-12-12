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
 * Copyright (c) 2017-2019 Vincent Quatrevieux
 */

package fr.quatrevieux.araknemu.game.fight.fighter.player;

import fr.quatrevieux.araknemu.data.constant.Characteristic;
import fr.quatrevieux.araknemu.game.fight.fighter.AbstractFighterCharacteristics;
import fr.quatrevieux.araknemu.game.player.characteristic.CharacterCharacteristics;
import fr.quatrevieux.araknemu.game.world.creature.characteristics.Characteristics;
import fr.quatrevieux.araknemu.game.world.creature.characteristics.MutableCharacteristics;
import org.checkerframework.checker.index.qual.NonNegative;

/**
 * Player fighter characteristics
 */
public final class PlayerFighterCharacteristics extends AbstractFighterCharacteristics implements CharacterCharacteristics {
    private final CharacterCharacteristics baseCharacteristics;
    private final @NonNegative int maxPercentResistance;
    private int discernmentBoost = 0;

    public PlayerFighterCharacteristics(CharacterCharacteristics baseCharacteristics, PlayerFighter fighter) {
        this(baseCharacteristics, fighter, 0);
    }

    /**
     * @param maxPercentResistance Maximum percent resistance (equipment + buffs) for each element. 0 for no limit
     */
    public PlayerFighterCharacteristics(CharacterCharacteristics baseCharacteristics, PlayerFighter fighter, @NonNegative int maxPercentResistance) {
        super(fighter, baseCharacteristics);

        this.baseCharacteristics = baseCharacteristics;
        this.maxPercentResistance = maxPercentResistance;
    }

    /**
     * Get the characteristic value, with the percent resistances capped
     * Negative resistances and fixed resistances are never altered
     */
    @Override
    public int get(Characteristic characteristic) {
        final int value = super.get(characteristic);

        if (maxPercentResistance > 0 && isPercentResistance(characteristic)) {
            return Math.min(value, maxPercentResistance);
        }

        return value;
    }

    private static boolean isPercentResistance(Characteristic characteristic) {
        switch (characteristic) {
            case RESISTANCE_PERCENT_NEUTRAL:
            case RESISTANCE_PERCENT_EARTH:
            case RESISTANCE_PERCENT_FIRE:
            case RESISTANCE_PERCENT_WATER:
            case RESISTANCE_PERCENT_AIR:
                return true;

            default:
                return false;
        }
    }

    @Override
    public int initiative() {
        return baseCharacteristics.initiative();
    }

    @Override
    public MutableCharacteristics base() {
        return baseCharacteristics.base();
    }

    @Override
    public Characteristics stuff() {
        return baseCharacteristics.stuff();
    }

    @Override
    public Characteristics feats() {
        return baseCharacteristics.feats();
    }

    @Override
    public Characteristics boost() {
        return buffs();
    }

    @Override
    public int boostPoints() {
        return baseCharacteristics.boostPoints();
    }

    @Override
    public @NonNegative int discernment() {
        return Math.max(baseCharacteristics.discernment() + discernmentBoost, 0);
    }

    @Override
    public void alterDiscernment(int value) {
        discernmentBoost += value;
    }

    @Override
    public int pods() {
        return baseCharacteristics.pods();
    }
}
