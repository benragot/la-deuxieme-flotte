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

import fr.quatrevieux.araknemu.data.constant.Effect;
import fr.quatrevieux.araknemu.data.value.ItemTemplateEffectEntry;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

class InfinityShieldTest {
    @Test
    void costs() {
        assertEquals(500, InfinityShield.costToNext(1)); // 5 points
        assertEquals(500, InfinityShield.costToNext(5));
        assertEquals(727, InfinityShield.costToNext(50));
        assertEquals(28909, InfinityShield.costToNext(250)); // 289 points
        assertEquals(1813232, InfinityShield.costToNext(999)); // 18132 points

        assertThrows(IllegalArgumentException.class, () -> InfinityShield.costToNext(0));
        assertThrows(IllegalArgumentException.class, () -> InfinityShield.costToNext(1000));
    }

    @Test
    void totalCostReachesRank600AtLevel200() {
        assertEquals(0, InfinityShield.totalCost(1));
        assertEquals(500, InfinityShield.totalCost(2));
        assertEquals(4501, InfinityShield.totalCost(10)); // 45 points
        assertEquals(94000, InfinityShield.totalCost(100)); // 940 points
        assertEquals(59012093, InfinityShield.totalCost(600)); // 590 000 points : the loot of a player from level 1 to 200
        assertEquals(454135823, InfinityShield.totalCost(1000)); // 4.5 million points

        long sum = 0;

        for (int rank = 1; rank < 1000; ++rank) {
            assertEquals(sum, InfinityShield.totalCost(rank));
            sum += InfinityShield.costToNext(rank);
        }

        assertEquals(sum, InfinityShield.totalCost(1000));
        assertThrows(IllegalArgumentException.class, () -> InfinityShield.totalCost(0));
        assertThrows(IllegalArgumentException.class, () -> InfinityShield.totalCost(1001));
    }

    @Test
    void bonusesAreProportionalToTheRank() {
        assertEquals(7500, InfinityShield.vitality(1000));
        assertEquals(2000, InfinityShield.damagePercent(1000));
        assertEquals(200, InfinityShield.prospection(1000));

        assertEquals(8, InfinityShield.vitality(1)); // 7.5 rounded
        assertEquals(2, InfinityShield.damagePercent(1));
        assertEquals(0, InfinityShield.prospection(1));
        assertEquals(1, InfinityShield.prospection(3)); // 0.6
        assertEquals(750, InfinityShield.vitality(100));
        assertEquals(200, InfinityShield.damagePercent(100));
        assertEquals(20, InfinityShield.prospection(100));
        assertEquals(3750, InfinityShield.vitality(500));
    }

    @Test
    void effectsOmitNullBonuses() {
        final List<ItemTemplateEffectEntry> start = InfinityShield.effects(InfinityShield.State.START);

        assertEquals(3, start.size());
        assertEquals(Effect.INFINITY_SHIELD_RANK, start.get(0).effect());
        assertEquals(1, start.get(0).min());
        assertEquals(0, start.get(0).max());
        assertEquals(0, start.get(0).special());
        assertEquals(Effect.ADD_VITALITY, start.get(1).effect());
        assertEquals(8, start.get(1).min());
        assertEquals(Effect.ADD_DAMAGE_PERCENT, start.get(2).effect());
        assertEquals(2, start.get(2).min());

        final List<ItemTemplateEffectEntry> max = InfinityShield.effects(InfinityShield.State.of(1000, 0));

        assertEquals(4, max.size());
        assertEquals(1000, max.get(0).min());
        assertEquals(7500, max.get(1).min());
        assertEquals(2000, max.get(2).min());
        assertEquals(Effect.ADD_DISCERNMENT, max.get(3).effect());
        assertEquals(200, max.get(3).min());
    }

    @Test
    void effectsStoreRankAndPoints() {
        final InfinityShield.State state = InfinityShield.State.of(12, 345);
        final ItemTemplateEffectEntry rank = InfinityShield.effects(state).get(0);

        assertEquals(12, rank.min());
        assertEquals(3, rank.max()); // 3 whole points
        assertEquals(45, rank.special()); // + 45 hundredths
    }

    @Test
    void stateStart() {
        assertEquals(1, InfinityShield.State.START.rank());
        assertEquals(0, InfinityShield.State.START.progress());
        assertFalse(InfinityShield.State.START.maxed());
        assertEquals(InfinityShield.totalCost(1000), InfinityShield.State.START.remaining());
    }

    @Test
    void stateIsClamped() {
        assertEquals(1, InfinityShield.State.of(-5, 0).rank());
        assertEquals(1000, InfinityShield.State.of(5000, 20).rank());
        assertEquals(0, InfinityShield.State.of(1000, 20).progress());
        assertEquals(0, InfinityShield.State.of(3, -10).progress());
        assertEquals(InfinityShield.costToNext(3) - 1, InfinityShield.State.of(3, 99999).progress());
        assertTrue(InfinityShield.State.of(1000, 0).maxed());
        assertEquals(0, InfinityShield.State.of(1000, 0).remaining());
    }

    @Test
    void addWeight() {
        InfinityShield.State state = InfinityShield.State.START.add(100);

        assertEquals(1, state.rank());
        assertEquals(100, state.progress());

        state = state.add(400); // 500 : the first rank is complete
        assertEquals(2, state.rank());
        assertEquals(0, state.progress());

        state = state.add(500 + 500 + 7); // rank 2 to 3, then 3 to 4
        assertEquals(4, state.rank());
        assertEquals(7, state.progress());
    }

    @Test
    void addWeightCrossesSeveralRanks() {
        final InfinityShield.State state = InfinityShield.State.START.add(InfinityShield.totalCost(10) + 77);

        assertEquals(10, state.rank());
        assertEquals(77, state.progress());
        assertEquals(InfinityShield.State.of(10, 77), state);
        assertEquals(InfinityShield.State.of(10, 77).hashCode(), state.hashCode());
    }

    @Test
    void addWeightIsCappedAtMaxRank() {
        final InfinityShield.State state = InfinityShield.State.START.add(InfinityShield.totalCost(1000) + 123456);

        assertEquals(1000, state.rank());
        assertEquals(0, state.progress());
        assertEquals(state, state.add(5000));
        assertEquals(1000, InfinityShield.State.START.add(InfinityShield.totalCost(1000)).rank());
        assertEquals(999, InfinityShield.State.START.add(InfinityShield.totalCost(1000) - 1).rank());
        assertThrows(IllegalArgumentException.class, () -> InfinityShield.State.START.add(-1));
    }

    @Test
    void remaining() {
        final InfinityShield.State state = InfinityShield.State.of(10, 77);

        assertEquals(InfinityShield.totalCost(1000) - InfinityShield.totalCost(10) - 77, state.remaining());
        assertEquals(state.remaining(), InfinityShield.State.START.add(InfinityShield.totalCost(10) + 77).remaining());
    }

    @Test
    void consumeEverythingWhenUnderTheNeed() {
        assertArrayEquals(new int[] {3, 2}, InfinityShield.consume(new long[] {100, 300}, new int[] {3, 2}, 10000));
    }

    @Test
    void consumeSmallestFirst() {
        // 500 needed : the 100 runes first (up to 500), the big stack is untouched
        assertArrayEquals(new int[] {0, 5}, InfinityShield.consume(new long[] {1000, 100}, new int[] {5, 10}, 500));
        assertArrayEquals(new int[] {0, 4, 0}, InfinityShield.consume(new long[] {1000, 100, 300}, new int[] {5, 4, 1}, 400));
    }

    @Test
    void consumeCoversTheRemainderWithTheSmallestBigRune() {
        // Need 250 : two runes of 100, then 50 remains : one rune of 300 (the smallest bigger than 50)
        assertArrayEquals(new int[] {2, 1, 0}, InfinityShield.consume(new long[] {100, 300, 1000}, new int[] {2, 5, 5}, 250));
        // Not enough small runes : 100 x 1, then covers 150 with a 300
        assertArrayEquals(new int[] {1, 1, 0}, InfinityShield.consume(new long[] {100, 300, 1000}, new int[] {1, 5, 5}, 250));
        // Need 30 only : one rune of 100 covers it
        assertArrayEquals(new int[] {1}, InfinityShield.consume(new long[] {100}, new int[] {10}, 30));
    }

    @Test
    void consumeNothingWhenNoNeed() {
        assertArrayEquals(new int[] {0, 0}, InfinityShield.consume(new long[] {100, 300}, new int[] {3, 2}, 0));
    }

    @Test
    void consumeSkipsEmptyStacks() {
        assertArrayEquals(new int[] {0, 2}, InfinityShield.consume(new long[] {100, 300}, new int[] {0, 5}, 450));
    }

    @Test
    void consumeUnsortedInput() {
        assertArrayEquals(new int[] {0, 3, 0}, InfinityShield.consume(new long[] {1000, 100, 300}, new int[] {1, 3, 1}, 300));
    }

    @Test
    void consumeInvalid() {
        assertThrows(IllegalArgumentException.class, () -> InfinityShield.consume(new long[] {1}, new int[] {1, 2}, 5));
        assertThrows(IllegalArgumentException.class, () -> InfinityShield.consume(new long[] {0}, new int[] {1}, 5));
        assertThrows(IllegalArgumentException.class, () -> InfinityShield.consume(new long[] {5}, new int[] {-1}, 5));
    }
}
