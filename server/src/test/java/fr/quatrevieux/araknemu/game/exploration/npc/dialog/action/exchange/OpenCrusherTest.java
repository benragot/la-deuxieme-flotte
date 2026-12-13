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
import fr.quatrevieux.araknemu.game.GameBaseCase;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.crusher.CrusherService;
import fr.quatrevieux.araknemu.game.exploration.interaction.exchange.ExchangeDialog;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.Action;
import fr.quatrevieux.araknemu.game.item.ItemService;
import fr.quatrevieux.araknemu.game.player.inventory.InventoryEntry;
import org.apache.logging.log4j.Logger;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class OpenCrusherTest extends GameBaseCase {
    @Test
    void opensTheWindowInPlaceOfTheCurrentInteraction() throws Exception {
        dataSet.pushItemTemplates().pushItemSets();

        final ExplorationPlayer player = explorationPlayer();
        final Action action = action(true);
        final InventoryEntry entry = player.inventory().add(container.get(ItemService.class).create(2411, true));

        assertTrue(action.check(player));
        action.apply(player);
        requestStack.assertLast("ECK3|8;181");

        player.interactions().get(ExchangeDialog.class).item(entry.id(), 1);
        requestStack.assertLast("EMKO+" + entry.id() + "|1");

        action.apply(player); // Another interaction is running : it is closed first
        requestStack.assertLast("ECK3|8;181");
    }

    @Test
    void hiddenWhenDisabled() throws Exception {
        assertFalse(action(false).check(explorationPlayer()));
    }

    private Action action(boolean enabled) {
        final OpenCrusher.Factory factory = new OpenCrusher.Factory(new CrusherService(enabled), container.get(ItemService.class), container.get(Logger.class));

        assertEquals("CRUSHER", factory.type());

        return factory.create(new ResponseAction(1, "CRUSHER", ""));
    }
}
