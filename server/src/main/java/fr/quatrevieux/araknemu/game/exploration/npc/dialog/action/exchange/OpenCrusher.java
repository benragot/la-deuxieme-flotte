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


package fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.exchange;

import fr.quatrevieux.araknemu.data.world.entity.environment.npc.ResponseAction;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.crusher.CrusherExchangeParty;
import fr.quatrevieux.araknemu.game.exploration.crusher.CrusherService;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.Action;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.ActionFactory;
import fr.quatrevieux.araknemu.game.item.ItemService;
import org.apache.logging.log4j.Logger;

/**
 * Open the crusher window from an NPC, for the games where the crusher object cannot be reached
 * The answer is hidden when the crusher is disabled
 */
public final class OpenCrusher implements Action {
    private final CrusherService service;
    private final ItemService itemService;
    private final Logger logger;

    public OpenCrusher(CrusherService service, ItemService itemService, Logger logger) {
        this.service = service;
        this.itemService = itemService;
        this.logger = logger;
    }

    @Override
    public boolean check(ExplorationPlayer player) {
        return service.enabled();
    }

    @Override
    public void apply(ExplorationPlayer player) {
        // The dialog must be closed before starting the exchange (see OpenBank)
        if (player.interactions().interacting()) {
            player.interactions().stop();
        }

        player.interactions().start(new CrusherExchangeParty(player, service, itemService, logger).dialog());
    }

    public static final class Factory implements ActionFactory {
        private final OpenCrusher action;

        public Factory(CrusherService service, ItemService itemService, Logger logger) {
            this.action = new OpenCrusher(service, itemService, logger);
        }

        @Override
        public String type() {
            return "CRUSHER";
        }

        @Override
        public Action create(ResponseAction entity) {
            return action;
        }
    }
}
