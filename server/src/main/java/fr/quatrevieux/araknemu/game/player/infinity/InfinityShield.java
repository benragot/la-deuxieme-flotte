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
import fr.quatrevieux.araknemu.game.item.Item;
import fr.quatrevieux.araknemu.game.item.effect.SpecialEffect;
import org.checkerframework.checker.nullness.qual.Nullable;

import java.util.ArrayList;
import java.util.List;

/**
 * Rules of the Infinity Shield (mod TemporiX) : a shield which grows with the weight of the runes it eats
 *
 * This class is pure : it only computes ranks, points and effects.
 *
 * - The rank goes from 1 to {@link #MAX_RANK}. Rank r to r + 1 costs {@code 5 + r / 50} points of rune weight,
 *   so about 15 000 points for the 1000 ranks.
 * - The bonuses are proportional to the rank, rounded : at the maximal rank, +7500 vitality, +2000 damage percent
 *   ("power") and +200 prospection. A null bonus is not written on the item.
 * - The rank and the points are kept in the effect {@link Effect#INFINITY_SHIELD_RANK} of the item :
 *   min = rank, max = whole points toward the next rank, special = hundredths of point (the runes weigh
 *   fractions of point, like 0.75, which should not be lost).
 *
 * All the weights are expressed in hundredths of points ("centi-points") : a rune of weight 0.75 is 75.
 */
public final class InfinityShield {
    public static final int MIN_RANK = 1;
    public static final int MAX_RANK = 1000;

    public static final int VITALITY_AT_MAX_RANK = 7500;
    public static final int DAMAGE_PERCENT_AT_MAX_RANK = 2000;
    public static final int PROSPECTION_AT_MAX_RANK = 200;

    /**
     * Tuned with scripts/simulate-temporix-shield.py : rank 600 when a player reaches the level 200
     */
    private static final long COST_DIVISOR = 550;

    private InfinityShield() {}

    /**
     * Cost to pass from the given rank to the next one, in centi-points : 500 + rank^3 / 550
     *
     * @param rank The current rank, from 1 to 999
     */
    public static long costToNext(int rank) {
        if (rank < MIN_RANK || rank >= MAX_RANK) {
            throw new IllegalArgumentException("Invalid rank " + rank);
        }

        return 500 + (long) rank * rank * rank / COST_DIVISOR;
    }

    /**
     * Total cost to reach the given rank from rank 1, in centi-points
     */
    public static long totalCost(int rank) {
        if (rank < MIN_RANK || rank > MAX_RANK) {
            throw new IllegalArgumentException("Invalid rank " + rank);
        }

        long total = 0;

        for (int i = MIN_RANK; i < rank; ++i) {
            total += costToNext(i);
        }

        return total;
    }

    /**
     * Check if the item is an Infinity Shield (it carries the rank effect)
     */
    public static boolean isShield(Item item) {
        return item.specials().stream().anyMatch(effect -> effect.effect() == Effect.INFINITY_SHIELD_RANK);
    }

    /**
     * Read the state of a shield item. An item without the rank effect is a shield at rank 1 without point
     */
    public static State state(Item item) {
        for (SpecialEffect effect : item.specials()) {
            if (effect.effect() == Effect.INFINITY_SHIELD_RANK) {
                final int[] arguments = effect.arguments();

                return State.of(arguments[0], arguments[1] * 100L + arguments[2]);
            }
        }

        return State.START;
    }

    /**
     * The effects of the shield for the given state : the rank effect, then the non-null bonuses
     */
    public static List<ItemTemplateEffectEntry> effects(State state) {
        final List<ItemTemplateEffectEntry> effects = new ArrayList<>(4);

        effects.add(new ItemTemplateEffectEntry(
            Effect.INFINITY_SHIELD_RANK,
            state.rank(),
            (int) (state.progress() / 100),
            (int) (state.progress() % 100),
            "0d0+" + state.rank()
        ));

        add(effects, Effect.ADD_VITALITY, vitality(state.rank()));
        add(effects, Effect.ADD_DAMAGE_PERCENT, damagePercent(state.rank()));
        add(effects, Effect.ADD_DISCERNMENT, prospection(state.rank()));

        return effects;
    }

    /**
     * Vitality bonus at the given rank
     */
    public static int vitality(int rank) {
        return proportional(VITALITY_AT_MAX_RANK, rank);
    }

    /**
     * Damage percent bonus ("power") at the given rank
     */
    public static int damagePercent(int rank) {
        return proportional(DAMAGE_PERCENT_AT_MAX_RANK, rank);
    }

    /**
     * Prospection bonus at the given rank
     */
    public static int prospection(int rank) {
        return proportional(PROSPECTION_AT_MAX_RANK, rank);
    }

    /**
     * Choose the runes to consume to feed the shield
     *
     * The runes beyond the need (to reach the maximal rank) are not consumed. The smallest runes are eaten first,
     * and when the last rune is bigger than the remaining need, the smallest rune which covers it is used.
     *
     * @param weights The weight of one rune of each stack, in centi-points (positive)
     * @param quantities The number of runes of each stack
     * @param need The weight needed, in centi-points. May be 0 : nothing is consumed
     *
     * @return The number of runes to consume in each stack
     */
    public static int[] consume(long[] weights, int[] quantities, long need) {
        if (weights.length != quantities.length) {
            throw new IllegalArgumentException("Weights and quantities must have the same size");
        }

        final int[] consumed = new int[weights.length];
        final Integer[] order = new Integer[weights.length];

        for (int i = 0; i < order.length; ++i) {
            order[i] = i;

            if (weights[i] <= 0 || quantities[i] < 0) {
                throw new IllegalArgumentException("Invalid rune stack");
            }
        }

        java.util.Arrays.sort(order, java.util.Comparator.comparingLong(i -> weights[i]));

        long remaining = need;

        for (int index : order) {
            if (remaining <= 0) {
                break;
            }

            final int count = (int) Math.min(quantities[index], remaining / weights[index]);

            consumed[index] += count;
            remaining -= count * weights[index];

            if (remaining > 0 && count < quantities[index]) {
                // The next rune of this stack is bigger than the need : it covers it
                consumed[index]++;
                remaining = 0;
            }
        }

        return consumed;
    }

    private static int proportional(int max, int rank) {
        return (int) ((max * (long) rank + MAX_RANK / 2) / MAX_RANK);
    }

    private static void add(List<ItemTemplateEffectEntry> effects, Effect effect, int value) {
        if (value > 0) {
            effects.add(new ItemTemplateEffectEntry(effect, value, 0, 0, "0d0+" + value));
        }
    }

    /**
     * Rank and progress of a shield (immutable)
     */
    public static final class State {
        public static final State START = new State(MIN_RANK, 0);

        private final int rank;
        private final long progress;

        private State(int rank, long progress) {
            this.rank = rank;
            this.progress = progress;
        }

        /**
         * Create a state. Invalid values are brought back in the valid range
         *
         * @param rank The rank
         * @param progress The progress toward the next rank, in centi-points
         */
        public static State of(int rank, long progress) {
            final int validRank = Math.max(MIN_RANK, Math.min(MAX_RANK, rank));

            if (validRank == MAX_RANK) {
                return new State(MAX_RANK, 0);
            }

            return new State(validRank, Math.max(0, Math.min(progress, costToNext(validRank) - 1)));
        }

        /**
         * The current rank, from 1 to 1000
         */
        public int rank() {
            return rank;
        }

        /**
         * The progress toward the next rank, in centi-points
         */
        public long progress() {
            return progress;
        }

        /**
         * Is the maximal rank reached ?
         */
        public boolean maxed() {
            return rank == MAX_RANK;
        }

        /**
         * The weight needed to reach the maximal rank, in centi-points
         */
        public long remaining() {
            return totalCost(MAX_RANK) - totalCost(rank) - progress;
        }

        /**
         * Add weight to the shield. The weight beyond the maximal rank is lost
         *
         * @param weight The weight to add, in centi-points
         */
        public State add(long weight) {
            if (weight < 0) {
                throw new IllegalArgumentException("Negative weight");
            }

            int newRank = rank;
            long newProgress = progress + weight;

            while (newRank < MAX_RANK && newProgress >= costToNext(newRank)) {
                newProgress -= costToNext(newRank);
                ++newRank;
            }

            return of(newRank, newProgress);
        }

        @Override
        public boolean equals(@Nullable Object obj) {
            if (!(obj instanceof State)) {
                return false;
            }

            final State other = (State) obj;

            return rank == other.rank && progress == other.progress;
        }

        @Override
        public int hashCode() {
            return 31 * rank + Long.hashCode(progress);
        }

        @Override
        public String toString() {
            return "rank " + rank + " (+" + progress + "/" + (maxed() ? 0 : costToNext(rank)) + ")";
        }
    }
}
