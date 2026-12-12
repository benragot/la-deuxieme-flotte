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
 * Copyright (c) 2026 La Deuxième Flotte
 */


package fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.infinity;

import fr.quatrevieux.araknemu.data.world.entity.environment.npc.ResponseAction;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.Action;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.ActionFactory;
import fr.quatrevieux.araknemu.game.player.infinity.InfinityShieldService;

/**
 * Feed the Infinity Shield with all the runes of the player
 *
 * The result (or the reason why nothing happened) is told to the player by a message.
 * The action is always available : the answer is shown to every player.
 */
public final class InfinityShieldFeed implements Action {
    public static final String TYPE = "INFINITY_SHIELD_FEED";

    private final InfinityShieldService service;

    public InfinityShieldFeed(InfinityShieldService service) {
        this.service = service;
    }

    @Override
    public boolean check(ExplorationPlayer player) {
        return true;
    }

    @Override
    public void apply(ExplorationPlayer player) {
        service.feed(player);
    }

    public static final class Factory implements ActionFactory {
        private final InfinityShieldService service;

        public Factory(InfinityShieldService service) {
            this.service = service;
        }

        @Override
        public String type() {
            return TYPE;
        }

        @Override
        public Action create(ResponseAction entity) {
            return new InfinityShieldFeed(service);
        }
    }
}
