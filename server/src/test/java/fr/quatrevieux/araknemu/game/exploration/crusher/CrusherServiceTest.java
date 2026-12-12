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
import fr.quatrevieux.araknemu.data.world.repository.item.ItemTemplateRepository;
import fr.quatrevieux.araknemu.data.world.repository.item.ItemTypeRepository;
import fr.quatrevieux.araknemu.game.GameBaseCase;
import fr.quatrevieux.araknemu.game.item.Item;
import fr.quatrevieux.araknemu.game.item.ItemService;
import fr.quatrevieux.araknemu.game.item.RadiantItemFactory;
import fr.quatrevieux.araknemu.game.player.infinity.InfinityShield;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Random;

import static fr.quatrevieux.araknemu.game.exploration.crusher.RuneTestData.effect;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class CrusherServiceTest extends GameBaseCase {
    private ItemService items;

    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();

        dataSet.pushItemTemplates();
        dataSet.pushUsableItems();
        dataSet.pushItemSets();
        RuneTestData.push(dataSet);

        items = container.get(ItemService.class);
    }

    @Test
    void enabled() {
        assertTrue(new CrusherService(true).enabled());
        assertFalse(new CrusherService(false).enabled());
    }

    @Test
    void eligible() throws Exception {
        final CrusherService service = new CrusherService(true);

        assertTrue(service.eligible(items.create(2411))); // helmet
        assertTrue(service.eligible(items.create(39))); // amulet
        assertTrue(service.eligible(items.create(2419))); // ring
        assertTrue(service.eligible(items.create(2428))); // belt
        assertTrue(service.eligible(items.create(8225))); // boots
        assertTrue(service.eligible(items.create(2414))); // mantle
        assertTrue(service.eligible(items.create(40))); // weapon
        assertTrue(service.eligible(items.create(RuneTestData.equipment(dataSet, 9001, 82, 5, effect(Effect.ADD_VITALITY, 10))))); // common shield
        assertTrue(service.eligible(items.create(RuneTestData.equipment(dataSet, 9002, 18, 5, effect(Effect.ADD_VITALITY, 10))))); // pet

        assertFalse(service.eligible(items.create(694))); // Dofus
        assertFalse(service.eligible(items.create(284))); // resource
        assertFalse(service.eligible(items.create(283))); // usable
        assertFalse(service.eligible(items.create(1523))); // rune
    }

    @Test
    void infinityShieldIsNotBreakable() {
        final CrusherService service = new CrusherService(true);
        final Item shield = items.retrieve(RuneTestData.SHIELD, InfinityShield.effects(InfinityShield.State.of(500, 0)));

        assertFalse(service.eligible(shield));
        assertFalse(service.breakable(shield));
        assertTrue(service.crush(shield).isEmpty());
    }

    @Test
    void breakable() throws Exception {
        final CrusherService service = new CrusherService(true);

        assertTrue(service.breakable(items.create(2411)));
        assertTrue(service.breakable(items.create(2416))); // hammer : summons bonus
        assertFalse(service.breakable(items.create(40))); // weapon with only damage
        assertFalse(service.breakable(items.create(694))); // Dofus
        assertFalse(service.breakable(items.create(RuneTestData.equipment(dataSet, 9003, 1, 5, effect(Effect.ADD_CRITICAL_FAILURE, 3))))); // no rune
        assertFalse(service.breakable(items.create(RuneTestData.equipment(dataSet, 9004, 1, 5, effect(Effect.SUB_VITALITY, 3))))); // malus
        assertFalse(service.breakable(items.create(RuneTestData.equipment(dataSet, 9005, 1, 5))));
        assertTrue(service.breakable(items.create(RuneTestData.equipment(dataSet, 9006, 1, 5, effect(Effect.SUB_VITALITY, 3), effect(Effect.ADD_AGILITY, 1)))));
    }

    @Test
    void minimalYield() throws Exception {
        // 300 vitality at 50 % = 150 : 5 Ra Vi (30), nothing else
        final Item item = items.create(RuneTestData.equipment(dataSet, 9010, 1, 100, effect(Effect.ADD_VITALITY, 300)));

        assertEquals(runes(1554, 5), new CrusherService(true, new FixedRandom(0)).crush(item));
    }

    @Test
    void maximalYield() throws Exception {
        // 300 vitality at 80 % = 240 : 8 Ra Vi
        final Item item = items.create(RuneTestData.equipment(dataSet, 9011, 1, 100, effect(Effect.ADD_VITALITY, 300)));

        assertEquals(runes(1554, 8), new CrusherService(true, new FixedRandom(1)).crush(item));
    }

    @Test
    void convertsTheBiggestRuneFirst() throws Exception {
        // 500 pods at 50 % = 250 : 2 Ra (200) + 1 Pa (30) + 2 base (20)
        final Item item = items.create(RuneTestData.equipment(dataSet, 9012, 10, 100, effect(Effect.ADD_PODS, 500)));

        assertEquals(runes(7445, 2, 7444, 1, 7443, 2), new CrusherService(true, new FixedRandom(0, 0.99)).crush(item));
    }

    @Test
    void remainderOfTheBaseRuneIsRandomlyRounded() throws Exception {
        // 7 strength at 50 % = 3.5 : 1 Pa Fo (3), then 0.5 Fo
        final Item item = items.create(RuneTestData.equipment(dataSet, 9013, 1, 100, effect(Effect.ADD_STRENGTH, 7)));

        assertEquals(runes(1545, 1, 1519, 1), new CrusherService(true, new FixedRandom(0, 0.4)).crush(item));
        assertEquals(runes(1545, 1), new CrusherService(true, new FixedRandom(0, 0.6)).crush(item));
    }

    @Test
    void severalBonuses() throws Exception {
        final Item item = items.create(RuneTestData.equipment(dataSet, 9014, 16, 100, effect(Effect.ADD_VITALITY, 300), effect(Effect.ADD_STRENGTH, 40), effect(Effect.ADD_DISCERNMENT, 20)));

        // vitality 150 : 5 Ra Vi. strength 20 : 2 Ra Fo. prospection 10 : 3 Pa Prospe (9) + 1 Prospe
        assertEquals(runes(1554, 5, 1551, 2, 10662, 3, 7451, 1), new CrusherService(true, new FixedRandom(0, 0.99, 0, 0.99, 0, 0.99)).crush(item));
    }

    @Test
    void sameRuneFromSeveralBonusesAreMerged() throws Exception {
        final Item item = items.create(RuneTestData.equipment(dataSet, 9015, 1, 100, effect(Effect.ADD_DAMAGE, 20), effect(Effect.ADD_DAMAGE2, 20)));

        // Legacy and current damage bonuses : the same rune
        assertEquals(runes(7435, 20), new CrusherService(true, new FixedRandom(0, 0)).crush(item));
    }

    @Test
    void alwaysAtLeastOneRune() throws Exception {
        final Item item = items.create(RuneTestData.equipment(dataSet, 9016, 1, 100, effect(Effect.ADD_ACTION_POINTS, 1)));

        // 0.5 PA : no round up
        assertEquals(runes(1557, 1), new CrusherService(true, new FixedRandom(0, 0.99)).crush(item));
    }

    @Test
    void fallbackRuneIsTheOneOfTheStrongestBonus() throws Exception {
        final Item item = items.create(RuneTestData.equipment(dataSet, 9017, 1, 100, effect(Effect.ADD_STRENGTH, 1), effect(Effect.ADD_MOVEMENT_POINTS, 1)));

        assertEquals(runes(1558, 1), new CrusherService(true, new FixedRandom(0, 0.99, 0, 0.99)).crush(item));
    }

    @Test
    void noRuneForOtherEffects() throws Exception {
        final Item item = items.create(RuneTestData.equipment(dataSet, 9018, 1, 100, effect(Effect.ADD_CRITICAL_FAILURE, 5), effect(Effect.SUB_AGILITY, 4)));

        assertTrue(new CrusherService(true).crush(item).isEmpty());
    }

    @Test
    void weaponDamageGivesNothing() {
        assertTrue(new CrusherService(true).crush(items.create(40)).isEmpty());
        assertEquals(runes(7442, 1), new CrusherService(true, new FixedRandom(0, 0.99)).crush(items.create(2416))); // only the summons bonus
    }

    @Test
    void notBreakableItemGivesNothing() {
        assertTrue(new CrusherService(true).crush(items.create(694)).isEmpty());
        assertTrue(new CrusherService(true).crush(items.create(284)).isEmpty());
    }

    @Test
    void radiantItemGivesMore() throws Exception {
        final RadiantItemFactory radiant = new RadiantItemFactory(items, container.get(ItemTemplateRepository.class), container.get(ItemTypeRepository.class));
        final Item normal = items.create(2411, true);
        final Item shining = radiant.create(2411);
        final CrusherService service = new CrusherService(true, new FixedRandom(0.5));

        assertTrue(weight(service.crush(shining)) > weight(service.crush(normal)));
    }

    @Test
    void yieldIsBetween50And80Percent() throws Exception {
        final Item item = items.create(RuneTestData.equipment(dataSet, 9020, 1, 100, effect(Effect.ADD_VITALITY, 300)));
        final CrusherService service = new CrusherService(true, new Random(12345));
        final double fullWeight = 300 * 25; // 0.25 point by vitality, in hundredths
        double total = 0;

        for (int i = 0; i < 5000; ++i) {
            final double weight = weight(service.crush(item));

            // The rounding of the last rune moves the weight by at most one base rune (3 vitality = 75)
            assertTrue(weight >= fullWeight * 0.5 - 75 && weight <= fullWeight * 0.8 + 75, "weight " + weight);
            total += weight;
        }

        assertEquals(fullWeight * 0.65, total / 5000, fullWeight * 0.02);
    }

    @Test
    void everyBreakableItemGivesRunes() throws Exception {
        final CrusherService service = new CrusherService(true, new Random(1));

        for (int id : new int[] {39, 2411, 2414, 2416, 2419, 2422, 2425, 2428, 2641, 8213, 849}) {
            final Item item = items.create(id, true);

            assertTrue(service.breakable(item), "item " + id);

            for (int i = 0; i < 200; ++i) {
                final Map<Integer, Integer> result = service.crush(item);

                assertFalse(result.isEmpty(), "item " + id);

                for (Map.Entry<Integer, Integer> rune : result.entrySet()) {
                    assertTrue(RuneTable.byItem(rune.getKey()) != null);
                    assertTrue(rune.getValue() > 0);
                }
            }
        }
    }

    private static long weight(Map<Integer, Integer> runes) {
        long total = 0;

        for (Map.Entry<Integer, Integer> rune : runes.entrySet()) {
            total += (long) RuneTable.byItem(rune.getKey()).weight() * rune.getValue();
        }

        return total;
    }

    private static Map<Integer, Integer> runes(int... idAndCount) {
        final Map<Integer, Integer> map = new LinkedHashMap<>();

        for (int i = 0; i < idAndCount.length; i += 2) {
            map.put(idAndCount[i], idAndCount[i + 1]);
        }

        return map;
    }

    /**
     * Random which returns the given values, cyclically
     */
    private static final class FixedRandom extends Random {
        private final double[] values;
        private int index = 0;

        private FixedRandom(double... values) {
            this.values = values;
        }

        @Override
        public double nextDouble() {
            return values[index++ % values.length];
        }
    }
}
