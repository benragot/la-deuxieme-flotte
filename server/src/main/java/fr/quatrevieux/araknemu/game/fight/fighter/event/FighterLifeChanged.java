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

package fr.quatrevieux.araknemu.game.fight.fighter.event;

import fr.quatrevieux.araknemu.game.fight.castable.effect.Element;
import fr.quatrevieux.araknemu.game.fight.fighter.Fighter;
import org.checkerframework.checker.nullness.qual.Nullable;

/**
 * Fighter life is changed
 */
public final class FighterLifeChanged {
    private final Fighter fighter;
    private final Fighter caster;
    private final int value;
    private final @Nullable Element element;

    public FighterLifeChanged(Fighter fighter, Fighter caster, int value) {
        this(fighter, caster, value, null);
    }

    public FighterLifeChanged(Fighter fighter, Fighter caster, int value, @Nullable Element element) {
        this.fighter = fighter;
        this.caster = caster;
        this.value = value;
        this.element = element;
    }

    /**
     * Element of the damage, or null for heal / unknown cause
     */
    public @Nullable Element element() {
        return element;
    }

    public Fighter fighter() {
        return fighter;
    }

    public Fighter caster() {
        return caster;
    }

    /**
     * Life change value
     * Negative for loosing life, positive for heal
     */
    public int value() {
        return value;
    }
}
