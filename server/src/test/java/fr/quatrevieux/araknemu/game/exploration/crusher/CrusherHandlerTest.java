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


package fr.quatrevieux.araknemu.game.exploration.crusher;

import fr.arakne.utils.maps.serializer.CellData;
import fr.arakne.utils.maps.serializer.InteractiveObjectData;
import fr.quatrevieux.araknemu.game.GameBaseCase;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.interaction.action.ActionType;
import fr.quatrevieux.araknemu.game.exploration.interaction.action.ExplorationActionRegistry;
import fr.quatrevieux.araknemu.game.exploration.interaction.action.environment.InteractWithObjectFactory;
import fr.quatrevieux.araknemu.game.exploration.interaction.exchange.ExchangeDialog;
import fr.quatrevieux.araknemu.game.item.ItemService;
import fr.quatrevieux.araknemu.game.player.inventory.InventoryEntry;
import org.apache.logging.log4j.Logger;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.Mockito;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

class CrusherHandlerTest extends GameBaseCase {
    private static final int CELL = 100;

    private ExplorationPlayer player;
    private CrusherHandler handler;

    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();

        dataSet.pushMaps().pushSubAreas().pushAreas().pushItemTemplates().pushItemSets();
        RuneTestData.push(dataSet);

        player = explorationPlayer();
        handler = new CrusherHandler(new CrusherService(true), container.get(ItemService.class), container.get(Logger.class));
        requestStack.clear();
    }

    private void putObject(int number) {
        final InteractiveObjectData object = Mockito.mock(InteractiveObjectData.class);
        final CellData data = Mockito.mock(CellData.class);

        Mockito.when(object.interactive()).thenReturn(true);
        Mockito.when(object.number()).thenReturn(number);
        Mockito.when(data.layer2()).thenReturn(object);

        player.map().template().cells()[CELL] = data;
    }

    @Test
    void supports() {
        assertTrue(handler.supports(7021, 181));
        assertTrue(handler.supports(7021, 121)); // Ignored, but not an error
        assertFalse(handler.supports(7021, 114));
        assertFalse(handler.supports(7000, 181));
        assertFalse(handler.supports(0, 0));
    }

    @Test
    void disabled() {
        final CrusherHandler disabled = new CrusherHandler(new CrusherService(false), container.get(ItemService.class), container.get(Logger.class));

        assertFalse(disabled.supports(7021, 181));
        assertFalse(disabled.supports(7021, 121));
    }

    @Test
    void useOpensTheCraftWindow() {
        handler.use(player, CELL, 181);

        requestStack.assertAll("ECK3|8;181");
        assertTrue(player.interactions().interacting());
        assertTrue(player.interactions().get(ExchangeDialog.class) != null);
    }

    @Test
    void skill121IsIgnored() {
        handler.use(player, CELL, 121);

        requestStack.assertEmpty();
        assertFalse(player.interactions().interacting());
    }

    @Test
    void throughTheInteractAction() {
        final ExplorationActionRegistry registry = new ExplorationActionRegistry(new InteractWithObjectFactory(handler));

        putObject(7021);
        player.interactions().push(registry.create(player, ActionType.INTERACT, new String[] {"" + CELL, "181"}));

        requestStack.assertLast("ECK3|8;181");
        assertTrue(player.interactions().interacting());
    }

    @Test
    void throughTheInteractActionWithDisabledOption() {
        final ExplorationActionRegistry registry = new ExplorationActionRegistry(new InteractWithObjectFactory(
            new CrusherHandler(new CrusherService(false), container.get(ItemService.class), container.get(Logger.class))
        ));

        putObject(7021);

        assertThrows(IllegalArgumentException.class, () -> player.interactions().push(registry.create(player, ActionType.INTERACT, new String[] {"" + CELL, "181"})));
        assertFalse(player.interactions().interacting());
    }

    @Test
    void cannotOpenWhenBusy() {
        player.interactions().start(new CrusherExchangeParty(player, new CrusherService(true), container.get(ItemService.class), container.get(Logger.class)).dialog());

        assertThrows(IllegalStateException.class, () -> handler.use(player, CELL, 181));
    }

    @Test
    void defaultConfigurationIsDisabled() {
        // Vanilla option : the crusher does nothing unless player.crusher.enabled is set
        assertFalse(container.get(CrusherService.class).enabled());
    }

    @Test
    void windowThenBreakThroughThePackets() {
        final InventoryEntry entry = player.inventory().add(container.get(ItemService.class).create(2419, true), 1);

        handler.use(player, CELL, 181);
        player.interactions().get(ExchangeDialog.class).item(entry.id(), 1);
        player.interactions().get(ExchangeDialog.class).accept();

        requestStack.assertOne("EcK");
    }
}
