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

package fr.quatrevieux.araknemu.game.exploration.interaction.action.environment;

import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import org.checkerframework.checker.index.qual.NonNegative;

/**
 * Handle the use of an interactive object of the map (zaap, crusher...)
 *
 * @see InteractWithObject
 */
public interface InteractiveObjectHandler {
    /**
     * Does this handler support the given object and skill ?
     *
     * @param object The graphic id of the object (layer 2 of the cell)
     * @param skill The skill id, see SK.d in skills_xx_xxx.swf
     */
    public boolean supports(int object, int skill);

    /**
     * Use the object. Called when the player has finished its move, the player is not busy.
     *
     * @param player The player. Is always on map
     * @param cell The cell of the object
     * @param skill The skill id
     */
    public void use(ExplorationPlayer player, @NonNegative int cell, int skill);
}
