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


package fr.quatrevieux.araknemu.game.player.infinity;

import fr.quatrevieux.araknemu.data.constant.Characteristic;
import fr.quatrevieux.araknemu.data.constant.Effect;
import fr.quatrevieux.araknemu.data.living.entity.account.AccountBank;
import fr.quatrevieux.araknemu.data.living.entity.account.BankItem;
import fr.quatrevieux.araknemu.data.living.entity.player.Player;
import fr.quatrevieux.araknemu.data.living.repository.player.PlayerItemRepository;
import fr.quatrevieux.araknemu.data.value.ItemTemplateEffectEntry;
import fr.quatrevieux.araknemu.game.GameBaseCase;
import fr.quatrevieux.araknemu.game.account.bank.Bank;
import fr.quatrevieux.araknemu.game.account.bank.BankService;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.crusher.RuneTable;
import fr.quatrevieux.araknemu.game.exploration.crusher.RuneTestData;
import fr.quatrevieux.araknemu.game.item.Item;
import fr.quatrevieux.araknemu.game.item.ItemService;
import fr.quatrevieux.araknemu.game.item.effect.CharacteristicEffect;
import fr.quatrevieux.araknemu.game.item.effect.ItemEffect;
import fr.quatrevieux.araknemu.game.player.characteristic.PlayerLife;
import fr.quatrevieux.araknemu.game.player.inventory.InventoryEntry;
import fr.quatrevieux.araknemu.game.player.inventory.slot.ShieldSlot;
import fr.quatrevieux.araknemu.network.game.out.account.Stats;
import org.apache.logging.log4j.Logger;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.Mockito;

import java.util.List;
import java.util.stream.Collectors;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class InfinityShieldServiceTest extends GameBaseCase {
    private ExplorationPlayer player;
    private ItemService items;
    private InfinityShieldService service;

    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();

        dataSet.pushItemTemplates();
        dataSet.pushItemSets();
        RuneTestData.push(dataSet);
        dataSet.use(AccountBank.class, BankItem.class);

        items = container.get(ItemService.class);
        player = explorationPlayer();
        service = new InfinityShieldService(RuneTestData.SHIELD, items, container.get(BankService.class), container.get(Logger.class));

        requestStack.clear();
    }

    @Test
    void enabled() {
        assertTrue(service.enabled());
        assertFalse(new InfinityShieldService(0, items, container.get(BankService.class), container.get(Logger.class)).enabled());
    }

    @Test
    void giveCreatesTheShieldAtRankOne() {
        assertTrue(service.give(player));

        final InventoryEntry entry = shield();

        assertEquals(1, entry.quantity());
        assertTrue(entry.isDefaultPosition());
        assertEquals(InfinityShield.State.START, InfinityShield.state(entry.item()));
        assertTrue(InfinityShield.isShield(entry.item()));
        assertEquals(8, boost(entry.item(), Characteristic.VITALITY));
        assertEquals(2, boost(entry.item(), Characteristic.PERCENT_DAMAGE));
        requestStack.assertLastMatches("cs.+");
    }

    @Test
    void giveTwiceIsRefused() {
        assertTrue(service.give(player));
        requestStack.clear();

        assertFalse(service.give(player));

        assertEquals(1, count(RuneTestData.SHIELD));
        requestStack.assertLastMatches("cs.+");
    }

    @Test
    void giveIsRefusedWhenEquipped() {
        player.inventory().add(items.retrieve(RuneTestData.SHIELD, InfinityShield.effects(InfinityShield.State.of(30, 0))), 1, ShieldSlot.SLOT_ID);

        assertFalse(service.give(player));

        assertEquals(1, count(RuneTestData.SHIELD));
    }

    @Test
    void giveIsRefusedWhenInTheBank() {
        final Bank bank = container.get(BankService.class).load(player.account());

        bank.add(items.retrieve(RuneTestData.SHIELD, InfinityShield.effects(InfinityShield.State.of(30, 0))), 1);

        assertFalse(service.give(player));

        assertEquals(0, count(RuneTestData.SHIELD));
        requestStack.assertLastMatches("cs.+");
    }

    @Test
    void giveAgainWhenLost() {
        assertTrue(service.give(player));
        shield().remove(1);

        assertTrue(service.give(player));
        assertEquals(1, count(RuneTestData.SHIELD));
    }

    @Test
    void giveWhenDisabled() {
        final InfinityShieldService disabled = new InfinityShieldService(0, items, container.get(BankService.class), container.get(Logger.class));

        assertFalse(disabled.give(player));
        assertFalse(disabled.feed(player));
        assertEquals(0, count(RuneTestData.SHIELD));
    }

    @Test
    void giveWithoutTemplateGivesNothing() {
        final InfinityShieldService missing = new InfinityShieldService(77777, items, container.get(BankService.class), container.get(Logger.class));

        assertFalse(missing.give(player));
        assertEquals(0, count(77777));
        requestStack.assertLastMatches("cs.+");
    }

    @Test
    void feedWithoutShield() {
        player.inventory().add(items.create(1519), 10);
        requestStack.clear();

        assertFalse(service.feed(player));

        assertEquals(10, count(1519));
        requestStack.assertLastMatches("cs.+");
    }

    @Test
    void feedWithoutRunes() {
        service.give(player);
        requestStack.clear();

        assertFalse(service.feed(player));

        assertEquals(InfinityShield.State.START, InfinityShield.state(shield().item()));
        requestStack.assertLastMatches("cs.+");
    }

    @Test
    void feedConsumesAllTheRunes() {
        service.give(player);
        player.inventory().add(items.create(1519), 10); // 10 x 1 point
        player.inventory().add(items.create(1523), 7); // 7 x 0.75 point
        requestStack.clear();

        assertTrue(service.feed(player));

        // 15.25 points : rank 1 -> 2 costs 5.02, 2 -> 3 costs 5.04, 3 -> 4 costs 5.06 : rank 4, 0.13 point
        assertEquals(0, count(1519));
        assertEquals(0, count(1523));
        assertEquals(InfinityShield.State.of(4, 13), InfinityShield.state(shield().item()));
        assertEquals(1, count(RuneTestData.SHIELD));

        final ItemTemplateEffectEntry rank = shield().item().specials().get(0).toTemplate();

        assertEquals(Effect.INFINITY_SHIELD_RANK, rank.effect());
        assertEquals(4, rank.min());
        assertEquals(0, rank.max());
        assertEquals(13, rank.special());
        requestStack.assertLastMatches("cs.+");
    }

    @Test
    void feedFractionalWeightsAreKept() {
        service.give(player);
        player.inventory().add(items.create(1523), 7); // 5.25 points

        service.feed(player);

        // Rank 2, 0.23 points : the hundredths are stored
        assertEquals(InfinityShield.State.of(2, 23), InfinityShield.state(shield().item()));
    }

    @Test
    void feedTwiceAccumulates() {
        service.give(player);
        player.inventory().add(items.create(1519), 3);
        service.feed(player);
        player.inventory().add(items.create(1519), 3);
        service.feed(player);

        assertEquals(InfinityShield.State.of(2, 100 * 6 - 502), InfinityShield.state(shield().item()));
    }

    @Test
    void feedUpdatesTheBonuses() {
        service.give(player);
        player.inventory().add(items.create(1551), 8); // Ra Fo : 10 points each

        service.feed(player);

        final InfinityShield.State state = InfinityShield.state(shield().item());

        assertEquals(InfinityShield.State.START.add(8000), state);
        assertEquals(InfinityShield.vitality(state.rank()), boost(shield().item(), Characteristic.VITALITY));
        assertEquals(InfinityShield.damagePercent(state.rank()), boost(shield().item(), Characteristic.PERCENT_DAMAGE));
        assertTrue(state.rank() > 10);
    }

    @Test
    void feedEquippedShieldRecomputesTheCharacteristicsAndTheLife() {
        player.inventory().add(items.retrieve(RuneTestData.SHIELD, InfinityShield.effects(InfinityShield.State.START)), 1, ShieldSlot.SLOT_ID);
        player.inventory().add(items.create(1551), 20);

        final PlayerLife life = player.player().properties().life();
        final int vitalityBefore = player.player().properties().characteristics().get(Characteristic.VITALITY);
        final int damageBefore = player.player().properties().characteristics().get(Characteristic.PERCENT_DAMAGE);

        life.set(life.max() / 2);
        final int lifeBefore = life.current();
        final int maxBefore = life.max();
        requestStack.clear();

        assertTrue(service.feed(player));

        final InfinityShield.State state = InfinityShield.State.START.add(20000);
        final int vitalityGain = InfinityShield.vitality(state.rank()) - InfinityShield.vitality(1);
        final InventoryEntry entry = shield();

        // Still equipped, same slot
        assertEquals(ShieldSlot.SLOT_ID, entry.position());
        assertEquals(state, InfinityShield.state(entry.item()));

        // Characteristics are recomputed
        assertEquals(vitalityBefore + vitalityGain, player.player().properties().characteristics().get(Characteristic.VITALITY));
        assertEquals(damageBefore + InfinityShield.damagePercent(state.rank()) - InfinityShield.damagePercent(1), player.player().properties().characteristics().get(Characteristic.PERCENT_DAMAGE));

        // The life bar is coherent : the maximum grows, and the life is not lost by the swap
        assertEquals(maxBefore + vitalityGain, life.max());
        assertEquals(lifeBefore + vitalityGain, life.current());

        // And sent immediately
        requestStack.assertContains(Stats.class);
    }

    @Test
    void feedEquippedShieldWithFullLifeKeepsFullLife() {
        player.inventory().add(items.retrieve(RuneTestData.SHIELD, InfinityShield.effects(InfinityShield.State.START)), 1, ShieldSlot.SLOT_ID);
        player.inventory().add(items.create(1551), 20);

        final PlayerLife life = player.player().properties().life();
        life.set(life.max());

        service.feed(player);

        assertEquals(life.max(), life.current());
    }

    @Test
    void feedRunesBeyondTheMaximumRankAreNotConsumed() {
        final long need = InfinityShield.totalCost(1000) - InfinityShield.totalCost(997); // 3 ranks to go

        player.inventory().add(items.retrieve(RuneTestData.SHIELD, InfinityShield.effects(InfinityShield.State.of(997, 0))), 1);
        player.inventory().add(items.create(1551), 1000); // Ra Fo, 10 points each
        player.inventory().add(items.create(1519), 5); // Fo, 1 point each

        assertTrue(service.feed(player));

        assertEquals(1000, InfinityShield.state(shield().item()).rank());
        assertEquals(0, InfinityShield.state(shield().item()).progress());

        // The smallest runes first : the 5 Fo (5 points = 500), then Ra Fo to cover the remaining need
        final long expectedRaFo = (need - 500 + 999) / 1000;

        assertEquals(0, count(1519));
        assertEquals(1000 - expectedRaFo, count(1551));
        assertTrue(expectedRaFo < 10);
    }

    @Test
    void feedAtMaximumRankConsumesNothing() {
        player.inventory().add(items.retrieve(RuneTestData.SHIELD, InfinityShield.effects(InfinityShield.State.of(1000, 0))), 1);
        player.inventory().add(items.create(1551), 50);
        requestStack.clear();

        assertFalse(service.feed(player));

        assertEquals(50, count(1551));
        requestStack.assertLastMatches("cs.+");
    }

    @Test
    void feedWithAllTheRunesOfTheTableAndHuntingRune() {
        service.give(player);

        long expected = 0;

        for (RuneTable.Rune rune : RuneTable.all()) {
            player.inventory().add(items.create(rune.itemTemplateId()), 2);
            expected += 2L * rune.weight();
        }

        assertTrue(service.feed(player));

        assertEquals(InfinityShield.State.START.add(expected), InfinityShield.state(shield().item()));

        for (RuneTable.Rune rune : RuneTable.all()) {
            assertEquals(0, count(rune.itemTemplateId()));
        }
    }

    @Test
    void feedIgnoresOtherItems() {
        service.give(player);
        player.inventory().add(items.create(2411, true), 1);
        player.inventory().add(items.create(284), 20);
        player.inventory().add(items.create(1519), 1);

        service.feed(player);

        assertEquals(1, count(2411));
        assertEquals(20, count(284));
        assertEquals(0, count(1519));
    }

    @Test
    void feedFailureOnTheNewItemLosesNothing() {
        service.give(player);
        player.inventory().add(items.create(1519), 10);

        final ItemService broken = Mockito.mock(ItemService.class);

        Mockito.when(broken.retrieve(Mockito.anyInt(), Mockito.anyList())).thenThrow(new IllegalStateException("broken"));

        final InfinityShieldService failing = new InfinityShieldService(RuneTestData.SHIELD, broken, container.get(BankService.class), container.get(Logger.class));
        requestStack.clear();

        assertFalse(failing.feed(player));

        assertEquals(10, count(1519));
        assertEquals(InfinityShield.State.START, InfinityShield.state(shield().item()));
        requestStack.assertLastMatches("cs.+");
    }

    @Test
    void feedFailureWhileEquippingTheNewItemRestoresTheOldOne() {
        final InventoryEntry equipped = player.inventory().add(items.retrieve(RuneTestData.SHIELD, InfinityShield.effects(InfinityShield.State.of(20, 0))), 1, ShieldSlot.SLOT_ID);
        final Item oldItem = equipped.item();

        player.inventory().add(items.create(1519), 10);

        // An item which cannot be put into the shield slot : not a shield
        final ItemService wrong = Mockito.mock(ItemService.class);

        Mockito.when(wrong.retrieve(Mockito.anyInt(), Mockito.anyList())).thenReturn(items.create(2411));

        final InfinityShieldService failing = new InfinityShieldService(RuneTestData.SHIELD, wrong, container.get(BankService.class), container.get(Logger.class));

        assertFalse(failing.feed(player));

        assertEquals(10, count(1519));
        assertEquals(1, count(RuneTestData.SHIELD));
        assertEquals(ShieldSlot.SLOT_ID, shield().position());
        assertEquals(InfinityShield.State.of(20, 0), InfinityShield.state(shield().item()));
        assertTrue(player.inventory().bySlot(ShieldSlot.SLOT_ID).isPresent());
        assertEquals(oldItem.effects(), shield().item().effects());
    }

    @Test
    void feedIsSavedAndSurvivesReloading() {
        service.give(player);
        player.inventory().add(items.create(1551), 3);

        service.feed(player);

        final InfinityShield.State expected = InfinityShield.State.START.add(3000);
        final List<InfinityShield.State> reloaded = container.get(PlayerItemRepository.class)
            .byPlayer(new Player(player.id()))
            .stream()
            .filter(entity -> entity.itemTemplateId() == RuneTestData.SHIELD)
            .map(entity -> InfinityShield.state(items.retrieve(entity.itemTemplateId(), entity.effects())))
            .collect(Collectors.toList())
        ;

        assertEquals(1, reloaded.size());
        assertEquals(expected, reloaded.get(0));
        assertEquals(0, container.get(PlayerItemRepository.class).byPlayer(new Player(player.id())).stream().filter(e -> e.itemTemplateId() == 1551).count());
    }

    @Test
    void stateOfAnItemWithoutTheEffectIsRankOne() {
        assertEquals(InfinityShield.State.START, InfinityShield.state(items.create(2411)));
        assertFalse(InfinityShield.isShield(items.create(2411)));
    }

    @Test
    void pointsFormat() {
        assertEquals("0", InfinityShieldService.points(0));
        assertEquals("5", InfinityShieldService.points(500));
        assertEquals("5,02", InfinityShieldService.points(502));
        assertEquals("5,05", InfinityShieldService.points(505));
        assertEquals("12,75", InfinityShieldService.points(1275));
    }

    private InventoryEntry shield() {
        for (InventoryEntry entry : player.inventory()) {
            if (entry.templateId() == RuneTestData.SHIELD) {
                return entry;
            }
        }

        throw new AssertionError("No shield in the inventory");
    }

    private int count(int templateId) {
        int total = 0;

        for (InventoryEntry entry : player.inventory()) {
            if (entry.templateId() == templateId) {
                total += entry.quantity();
            }
        }

        return total;
    }

    private int boost(Item item, Characteristic characteristic) {
        int total = 0;

        for (ItemEffect effect : item.effects()) {
            if (effect instanceof CharacteristicEffect && ((CharacteristicEffect) effect).characteristic() == characteristic) {
                total += ((CharacteristicEffect) effect).boost();
            }
        }

        return total;
    }
}
