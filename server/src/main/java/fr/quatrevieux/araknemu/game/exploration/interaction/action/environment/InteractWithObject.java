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

import fr.arakne.utils.maps.serializer.CellData;
import fr.arakne.utils.maps.serializer.InteractiveObjectData;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.interaction.action.Action;
import fr.quatrevieux.araknemu.game.exploration.interaction.action.ActionQueue;
import fr.quatrevieux.araknemu.game.exploration.interaction.action.ActionType;
import fr.quatrevieux.araknemu.game.exploration.map.ExplorationMap;
import org.checkerframework.checker.index.qual.NonNegative;

/**
 * Use an interactive object of the map (GA500 cell;skill)
 *
 * The client sends the move to the object, and then this action : it's queued, and started at the end of the move.
 */
public final class InteractWithObject implements Action {
    private final ExplorationPlayer player;
    private final InteractiveObjectHandler[] handlers;
    private final @NonNegative int cell;
    private final int skill;

    public InteractWithObject(ExplorationPlayer player, InteractiveObjectHandler[] handlers, @NonNegative int cell, int skill) {
        this.player = player;
        this.handlers = handlers;
        this.cell = cell;
        this.skill = skill;
    }

    @Override
    public void start(ActionQueue queue) {
        final ExplorationMap map = player.map();

        if (map == null) {
            return;
        }

        final CellData[] cells = map.template().cells();

        if (cell >= cells.length) {
            throw new IllegalArgumentException("Invalid cell " + cell);
        }

        final InteractiveObjectData object = cells[cell].layer2();

        if (!object.interactive()) {
            throw new IllegalArgumentException("No interactive object on cell " + cell);
        }

        for (InteractiveObjectHandler handler : handlers) {
            if (handler.supports(object.number(), skill)) {
                handler.use(player, cell, skill);
                return;
            }
        }

        throw new IllegalArgumentException("Unsupported skill " + skill + " on object " + object.number());
    }

    @Override
    public ExplorationPlayer performer() {
        return player;
    }

    @Override
    public ActionType type() {
        return ActionType.INTERACT;
    }

    @Override
    public Object[] arguments() {
        return new Object[] {cell, skill};
    }
}
