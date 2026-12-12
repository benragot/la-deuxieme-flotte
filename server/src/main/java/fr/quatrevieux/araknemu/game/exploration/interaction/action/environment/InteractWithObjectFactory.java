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
import fr.quatrevieux.araknemu.game.exploration.interaction.action.ActionType;
import fr.quatrevieux.araknemu.game.exploration.interaction.action.ExplorationActionRegistry;

/**
 * Create the {@link InteractWithObject} actions
 */
public final class InteractWithObjectFactory implements ExplorationActionRegistry.SelfRegisterable {
    private final InteractiveObjectHandler[] handlers;

    public InteractWithObjectFactory(InteractiveObjectHandler... handlers) {
        this.handlers = handlers;
    }

    @Override
    public void register(ExplorationActionRegistry factory) {
        factory.register(ActionType.INTERACT, this::create);
    }

    private InteractWithObject create(ExplorationPlayer player, ActionType action, String[] arguments) {
        if (arguments.length < 2) {
            throw new IllegalArgumentException("Cell or skill is missing");
        }

        final int cell = Integer.parseInt(arguments[0]);

        if (cell < 0) {
            throw new IllegalArgumentException("Invalid cell");
        }

        return new InteractWithObject(player, handlers, cell, Integer.parseInt(arguments[1]));
    }
}
