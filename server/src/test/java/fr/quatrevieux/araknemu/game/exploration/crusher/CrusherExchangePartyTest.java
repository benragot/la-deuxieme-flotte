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

import fr.quatrevieux.araknemu.data.constant.Effect;
import fr.quatrevieux.araknemu.game.GameBaseCase;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.exchange.ExchangeType;
import fr.quatrevieux.araknemu.game.exploration.interaction.exchange.ExchangeDialog;
import fr.quatrevieux.araknemu.game.exploration.interaction.exchange.ExchangeInteraction;
import fr.quatrevieux.araknemu.game.item.Item;
import fr.quatrevieux.araknemu.game.item.ItemService;
import fr.quatrevieux.araknemu.game.item.inventory.exception.InventoryException;
import fr.quatrevieux.araknemu.game.player.infinity.InfinityShield;
import fr.quatrevieux.araknemu.game.player.inventory.InventoryEntry;
import fr.quatrevieux.araknemu.game.player.inventory.slot.HelmetSlot;
import fr.quatrevieux.araknemu.network.game.out.chat.ServerMessage;
import fr.quatrevieux.araknemu.network.game.out.exchange.CraftResult;
import fr.quatrevieux.araknemu.network.game.out.exchange.ExchangeLeaved;
import fr.quatrevieux.araknemu.network.game.out.info.Information;
import org.apache.logging.log4j.Logger;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.Mockito;

import java.util.Random;

import static fr.quatrevieux.araknemu.game.exploration.crusher.RuneTestData.effect;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

class CrusherExchangePartyTest extends GameBaseCase {
    private ExplorationPlayer player;
    private ItemService items;
    private CrusherService service;
    private CrusherExchangeParty party;

    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();

        dataSet.pushItemTemplates();
        dataSet.pushItemSets();
        RuneTestData.push(dataSet);

        items = container.get(ItemService.class);
        player = explorationPlayer();
        service = new CrusherService(true, new Random(5));
        party = new CrusherExchangeParty(player, service, items, container.get(Logger.class));

        requestStack.clear();
    }

    @Test
    void getters() {
        assertSame(player, party.actor());
        assertNull(party.target());
        assertEquals(ExchangeType.FACTORY_TABLE, party.type());
        assertEquals("ECK3|8;181", party.created().toString());
    }

    @Test
    void start() {
        player.interactions().start(party.dialog());

        requestStack.assertAll("ECK3|8;181");
        assertTrue(player.interactions().busy());
        assertTrue(player.interactions().get(ExchangeInteraction.class) instanceof ExchangeDialog);
    }

    @Test
    void putItem() {
        final InventoryEntry entry = add(2411, 1);
        requestStack.clear();

        party.item(entry.id(), 1);

        requestStack.assertAll("EMKO+" + entry.id() + "|1");
        assertEquals(1, entry.quantity()); // Nothing is taken until the break
    }

    @Test
    void putStackIsLimitedToTheQuantity() {
        final InventoryEntry entry = add(2411, 3);

        party.item(entry.id(), 2);
        requestStack.assertLast("EMKO+" + entry.id() + "|2");

        party.item(entry.id(), 5);
        requestStack.assertLast("EMKO+" + entry.id() + "|3");

        requestStack.clear();
        party.item(entry.id(), 1);
        requestStack.assertEmpty();
    }

    @Test
    void putEquippedItemIsRefused() {
        final InventoryEntry entry = player.inventory().add(items.create(2411, true), 1, HelmetSlot.SLOT_ID);

        party.item(entry.id(), 1);

        requestStack.assertLastMatches("cs.+");
        requestStack.assertNotContainsPrefix("EMKO");
    }

    @Test
    void putNotBreakableItemsIsRefused() throws Exception {
        final InventoryEntry dofus = add(694, 1);
        final InventoryEntry resource = add(284, 5);
        final InventoryEntry noRune = add(40, 1);
        final InventoryEntry shield = player.inventory().add(items.retrieve(RuneTestData.SHIELD, InfinityShield.effects(InfinityShield.State.of(50, 0))), 1);

        for (InventoryEntry entry : new InventoryEntry[] {dofus, resource, noRune, shield}) {
            requestStack.clear();
            party.item(entry.id(), 1);

            requestStack.assertLastMatches("cs.+");
            requestStack.assertNotContainsPrefix("EMKO");
        }
    }

    @Test
    void putUnknownEntryIsIgnored() {
        party.item(12345, 1);
        party.item(12345, -1);
        party.item(1, 0);

        requestStack.assertEmpty();
    }

    @Test
    void putIsLimitedToTheNumberOfSlots() throws Exception {
        final InventoryEntry growing = add(2411, 3);

        party.item(growing.id(), 1);

        for (int i = 1; i < CrusherExchangeParty.MAX_LINES; ++i) {
            party.item(add(RuneTestData.equipment(dataSet, 20000 + i, 1, 5, effect(Effect.ADD_VITALITY, 10)).id(), 1).id(), 1);
        }

        // The window is full : a new item is refused
        final InventoryEntry extra = add(2419, 1);
        requestStack.clear();
        party.item(extra.id(), 1);

        requestStack.assertLastMatches("cs.+");
        requestStack.assertNotContainsPrefix("EMKO");

        // An item already in the window can still grow
        party.item(growing.id(), 1);
        requestStack.assertLast("EMKO+" + growing.id() + "|2");
    }

    @Test
    void takeItem() {
        final InventoryEntry entry = add(2411, 5);

        party.item(entry.id(), 4);
        party.item(entry.id(), -1);
        requestStack.assertLast("EMKO+" + entry.id() + "|3");

        party.item(entry.id(), -3);
        requestStack.assertLast("EMKO-" + entry.id());

        // Not in the window anymore
        requestStack.clear();
        party.item(entry.id(), -1);
        requestStack.assertEmpty();

        // Nothing to break
        party.toggleAccept();
        requestStack.assertEmpty();
        assertEquals(5, entry.quantity());
    }

    @Test
    void takeMoreThanTheQuantityRemovesTheLine() {
        final InventoryEntry entry = add(2411, 2);

        party.item(entry.id(), 2);
        party.item(entry.id(), -10);

        requestStack.assertLast("EMKO-" + entry.id());
    }

    @Test
    void breakItem() {
        final InventoryEntry entry = add(2419, 1); // +28 vitality

        party.item(entry.id(), 1);
        requestStack.clear();

        party.toggleAccept();

        assertThrows(InventoryException.class, () -> player.inventory().get(entry.id()));
        requestStack.assertContains(CraftResult.class);
        requestStack.assertOne("EcK");

        int runes = 0;

        for (InventoryEntry inventoryEntry : player.inventory()) {
            assertTrue(RuneTable.byItem(inventoryEntry.templateId()) != null);
            runes += inventoryEntry.quantity();
        }

        assertTrue(runes >= 1);
    }

    @Test
    void breakGivesTheRunesOfTheService() {
        final Random random = new Random(99);
        final CrusherService expected = new CrusherService(true, random);
        final Item item = items.create(2411, true);
        final InventoryEntry entry = player.inventory().add(item, 1);

        party = new CrusherExchangeParty(player, new CrusherService(true, new Random(99)), items, container.get(Logger.class));
        party.item(entry.id(), 1);
        party.toggleAccept();

        for (java.util.Map.Entry<Integer, Integer> rune : expected.crush(item).entrySet()) {
            int found = 0;

            for (InventoryEntry inventoryEntry : player.inventory()) {
                if (inventoryEntry.templateId() == rune.getKey()) {
                    found += inventoryEntry.quantity();
                }
            }

            assertEquals(rune.getValue(), found, "rune " + rune.getKey());
        }
    }

    @Test
    void breakPartOfAStack() {
        final InventoryEntry entry = add(2419, 3);

        party.item(entry.id(), 2);
        party.toggleAccept();

        assertEquals(1, entry.quantity());
        assertSame(entry, player.inventory().get(entry.id()));
    }

    @Test
    void breakSeveralItemsAndStackRunes() {
        final InventoryEntry first = add(2419, 2);
        final InventoryEntry second = add(2411, 1);
        final InventoryEntry existingRunes = add(1548, 7); // Pa Vi already in the bag

        party = new CrusherExchangeParty(player, new CrusherService(true, new FixedRandomForTest(0)), items, container.get(Logger.class));
        party.item(first.id(), 2);
        party.item(second.id(), 1);
        party.toggleAccept();

        assertThrows(InventoryException.class, () -> player.inventory().get(first.id()));
        assertThrows(InventoryException.class, () -> player.inventory().get(second.id()));

        // Ring : 28 vitality at 50 % = 14 : 1 Pa Vi + 2 Vi (4 remaining, 1.33 rounded up). Helmet : 40 int and 40 strength at 50 % : 2 Ra of each
        assertEquals(9, existingRunes.quantity());
        assertSame(existingRunes, player.inventory().get(existingRunes.id()));
        assertEquals(4, quantityOf(1523));
        assertEquals(2, quantityOf(1553));
        assertEquals(2, quantityOf(1551));
    }

    @Test
    void runesAreInformedToThePlayer() throws Exception {
        final InventoryEntry entry = add(RuneTestData.equipment(dataSet, 9300, 1, 100, effect(Effect.ADD_VITALITY, 300)).id(), 1);

        party = new CrusherExchangeParty(player, new CrusherService(true, new FixedRandomForTest(0)), items, container.get(Logger.class));
        party.item(entry.id(), 1);
        requestStack.clear();
        party.toggleAccept();

        // 300 vitality at 50 % : 5 Ra Vi
        requestStack.assertOne(new Information(21, 5, 1554));
        requestStack.assertOne("EcK");
        assertEquals(5, quantityOf(1554));
    }

    @Test
    void windowIsEmptyAfterTheBreak() {
        final InventoryEntry entry = add(2419, 1);

        party.item(entry.id(), 1);
        party.toggleAccept();
        requestStack.clear();

        party.toggleAccept(); // Nothing more to break

        requestStack.assertEmpty();
    }

    @Test
    void itemEquippedWhileTheWindowIsOpenIsNotBroken() {
        final InventoryEntry entry = add(2411, 1);
        party.item(entry.id(), 1);

        entry.move(HelmetSlot.SLOT_ID, 1);
        requestStack.clear();

        party.toggleAccept();

        assertEquals(HelmetSlot.SLOT_ID, entry.position());
        assertSame(entry, player.inventory().get(entry.id()));
        requestStack.assertOne("EMKO-" + entry.id());
        requestStack.assertNotContainsPrefix("EcK");
        assertEquals(0, quantityOf(1554));
    }

    @Test
    void itemDeletedWhileTheWindowIsOpenCancelsTheBreak() {
        final InventoryEntry kept = add(2411, 1);
        final InventoryEntry deleted = add(2419, 1);

        party.item(kept.id(), 1);
        party.item(deleted.id(), 1);
        deleted.remove(1);
        requestStack.clear();

        party.toggleAccept();

        assertSame(kept, player.inventory().get(kept.id())); // The valid item is not broken either
        requestStack.assertOne("EMKO-" + kept.id());
        requestStack.assertOne("EMKO-" + deleted.id());
        requestStack.assertNotContainsPrefix("EcK");
    }

    @Test
    void quantityReducedWhileTheWindowIsOpenCancelsTheBreak() {
        final InventoryEntry entry = add(2419, 3);

        party.item(entry.id(), 3);
        entry.remove(2);
        requestStack.clear();

        party.toggleAccept();

        assertEquals(1, entry.quantity());
        requestStack.assertOne("EMKO-" + entry.id());
        requestStack.assertNotContainsPrefix("EcK");
    }

    @Test
    void canBreakAfterARejection() {
        final InventoryEntry entry = add(2411, 1);

        party.item(entry.id(), 1);
        entry.move(HelmetSlot.SLOT_ID, 1);
        party.toggleAccept();

        assertEquals(HelmetSlot.SLOT_ID, entry.position());

        // The player takes the item off and starts again
        entry.unequip();
        requestStack.clear();
        party.item(entry.id(), 1);
        party.toggleAccept();

        assertThrows(InventoryException.class, () -> player.inventory().get(entry.id()));
        requestStack.assertOne("EcK");
    }

    @Test
    void missingRuneTemplateDestroysNothing() throws Exception {
        // A rune template which does not exist in the database
        final InventoryEntry entry = add(RuneTestData.equipment(dataSet, 9400, 1, 100, effect(Effect.ADD_VITALITY, 300)).id(), 1);
        final ItemService broken = Mockito.mock(ItemService.class);

        Mockito.when(broken.create(Mockito.anyInt())).thenThrow(new IllegalStateException("Unknown template"));

        party = new CrusherExchangeParty(player, service, broken, container.get(Logger.class));
        party.item(entry.id(), 1);
        requestStack.clear();

        party.toggleAccept();

        assertSame(entry, player.inventory().get(entry.id()));
        assertEquals(1, entry.quantity());
        requestStack.assertOne("EMKO-" + entry.id());
        requestStack.assertNotContainsPrefix("EcK");
        requestStack.assertLastMatches("cs.+");
    }

    @Test
    void failureWhileAddingTheRunesRestoresTheItems() throws Exception {
        final InventoryEntry first = add(2419, 2);
        final InventoryEntry second = add(RuneTestData.equipment(dataSet, 9500, 1, 100, effect(Effect.ADD_VITALITY, 300)).id(), 1);
        final ItemService broken = Mockito.mock(ItemService.class);
        final Item brokenRune = Mockito.mock(Item.class);

        // The rune item is unusable : adding it to the inventory fails after the equipments are removed
        Mockito.when(brokenRune.template()).thenThrow(new IllegalStateException("broken"));
        Mockito.when(brokenRune.effects()).thenThrow(new IllegalStateException("broken"));
        Mockito.when(broken.create(Mockito.anyInt())).thenReturn(brokenRune);

        party = new CrusherExchangeParty(player, service, broken, container.get(Logger.class));
        party.item(first.id(), 2);
        party.item(second.id(), 1);
        requestStack.clear();

        party.toggleAccept();

        assertEquals(2, quantityOfTemplate(2419));
        assertEquals(1, quantityOfTemplate(9500));
        requestStack.assertNotContainsPrefix("EcK");
        requestStack.assertLastMatches("cs.+");
    }

    @Test
    void leaveDoesNotTouchTheInventory() {
        final InventoryEntry entry = add(2419, 2);

        player.interactions().start(party.dialog());
        party.item(entry.id(), 2);
        requestStack.clear();

        party.leave();

        assertFalse(player.interactions().busy());
        requestStack.assertAll(ExchangeLeaved.cancelled());
        assertEquals(2, entry.quantity());
        assertEquals(0, quantityOf(1554));
    }

    @Test
    void stopTheInteractionLikeADisconnectionDoesNotTouchTheInventory() {
        final InventoryEntry entry = add(2419, 2);

        player.interactions().start(party.dialog());
        party.item(entry.id(), 2);

        player.interactions().stop();

        assertFalse(player.interactions().busy());
        assertEquals(2, entry.quantity());
        assertSame(entry, player.inventory().get(entry.id()));
    }

    @Test
    void dialogRoutesToTheParty() {
        final InventoryEntry entry = add(2419, 1);

        player.interactions().start(party.dialog());
        player.interactions().get(ExchangeDialog.class).item(entry.id(), 1);
        player.interactions().get(ExchangeDialog.class).accept();

        assertThrows(InventoryException.class, () -> player.inventory().get(entry.id()));
    }

    @Test
    void kamasAreIgnored() {
        party.kamas(1000);

        requestStack.assertEmpty();
        assertEquals(15225, player.inventory().kamas());
    }

    private InventoryEntry add(int templateId, int quantity) {
        return player.inventory().add(items.create(templateId, true), quantity);
    }

    private int quantityOf(int templateId) {
        return quantityOfTemplate(templateId);
    }

    private int quantityOfTemplate(int templateId) {
        int total = 0;

        for (InventoryEntry entry : player.inventory()) {
            if (entry.templateId() == templateId) {
                total += entry.quantity();
            }
        }

        return total;
    }

    private static final class FixedRandomForTest extends Random {
        private final double value;

        private FixedRandomForTest(double value) {
            this.value = value;
        }

        @Override
        public double nextDouble() {
            return value;
        }
    }
}
