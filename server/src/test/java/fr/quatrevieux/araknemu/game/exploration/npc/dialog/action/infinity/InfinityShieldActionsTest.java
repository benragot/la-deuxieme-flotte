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
import fr.quatrevieux.araknemu.game.GameBaseCase;
import fr.quatrevieux.araknemu.game.account.bank.BankService;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.crusher.RuneTestData;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.Action;
import fr.quatrevieux.araknemu.game.item.ItemService;
import fr.quatrevieux.araknemu.game.player.infinity.InfinityShield;
import fr.quatrevieux.araknemu.game.player.infinity.InfinityShieldService;
import fr.quatrevieux.araknemu.game.player.inventory.InventoryEntry;
import org.apache.logging.log4j.Logger;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertTrue;

class InfinityShieldActionsTest extends GameBaseCase {
    private ExplorationPlayer player;
    private InfinityShieldService service;
    private ItemService items;

    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();

        dataSet.pushItemTemplates();
        dataSet.pushItemSets();
        dataSet.use(fr.quatrevieux.araknemu.data.living.entity.account.AccountBank.class, fr.quatrevieux.araknemu.data.living.entity.account.BankItem.class);
        RuneTestData.push(dataSet);

        items = container.get(ItemService.class);
        player = explorationPlayer();
        service = new InfinityShieldService(RuneTestData.SHIELD, items, container.get(BankService.class), container.get(Logger.class));
    }

    @Test
    void factoryTypes() {
        assertEquals("INFINITY_SHIELD_GIVE", new InfinityShieldGive.Factory(service).type());
        assertEquals("INFINITY_SHIELD_FEED", new InfinityShieldFeed.Factory(service).type());
    }

    @Test
    void give() {
        final Action action = new InfinityShieldGive.Factory(service).create(new ResponseAction(1, "INFINITY_SHIELD_GIVE", ""));

        assertInstanceOf(InfinityShieldGive.class, action);
        assertTrue(action.check(player));

        action.apply(player);
        action.apply(player); // Second time : refused, but no error and no second shield

        int shields = 0;

        for (InventoryEntry entry : player.inventory()) {
            if (entry.templateId() == RuneTestData.SHIELD) {
                shields += entry.quantity();
            }
        }

        assertEquals(1, shields);
    }

    @Test
    void feed() {
        final Action give = new InfinityShieldGive.Factory(service).create(new ResponseAction(1, "INFINITY_SHIELD_GIVE", ""));
        final Action feed = new InfinityShieldFeed.Factory(service).create(new ResponseAction(2, "INFINITY_SHIELD_FEED", ""));

        assertInstanceOf(InfinityShieldFeed.class, feed);
        assertTrue(feed.check(player));

        give.apply(player);
        player.inventory().add(items.create(1551), 6);
        feed.apply(player);

        for (InventoryEntry entry : player.inventory()) {
            if (entry.templateId() == RuneTestData.SHIELD) {
                assertEquals(InfinityShield.State.START.add(6000), InfinityShield.state(entry.item()));
                return;
            }
        }

        throw new AssertionError("No shield");
    }

    @Test
    void feedWithoutAnythingDoesNotFail() {
        new InfinityShieldFeed.Factory(service).create(new ResponseAction(2, "INFINITY_SHIELD_FEED", "")).apply(player);
    }
}
