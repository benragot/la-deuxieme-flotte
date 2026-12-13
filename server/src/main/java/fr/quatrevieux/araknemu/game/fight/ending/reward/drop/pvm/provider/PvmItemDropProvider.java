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
 * Copyright (c) 2017-2020 Vincent Quatrevieux
 */

package fr.quatrevieux.araknemu.game.fight.ending.reward.drop.pvm.provider;

import fr.arakne.utils.value.helper.RandomUtil;
import fr.quatrevieux.araknemu.data.world.entity.monster.MonsterRewardItem;
import fr.quatrevieux.araknemu.game.fight.ending.EndFightResults;
import fr.quatrevieux.araknemu.game.fight.ending.reward.drop.DropReward;
import fr.quatrevieux.araknemu.game.fight.fighter.monster.MonsterFighter;
import fr.quatrevieux.araknemu.game.fight.fighter.operation.FighterOperation;
import fr.quatrevieux.araknemu.game.fight.module.PvmChallengesModule;
import fr.quatrevieux.araknemu.game.item.RadiantItemFactory;
import org.apache.commons.lang3.tuple.MutablePair;
import org.apache.commons.lang3.tuple.Pair;
import org.apache.logging.log4j.Logger;
import org.checkerframework.checker.nullness.qual.Nullable;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;

/**
 * Provider for dropped items on a Pvm fight
 *
 * - get all item rewards from monsters
 * - filters items with a discernment rate higher than the team discernment
 * - randomize the dropped items
 * - distribute the same number of items between all winners
 * - for each items, remove one from the quantity, and test the rate
 *
 * Note: each winners can only have one occurrence of an item, per monster
 */
public final class PvmItemDropProvider implements DropRewardProvider {
    private final double rate;
    private final @Nullable RadiantItemFactory radiantFactory;
    private final double radiantChance;
    private final @Nullable Logger logger;
    private final RandomUtil random = new RandomUtil();

    public PvmItemDropProvider() {
        this(1.0);
    }

    /**
     * @param rate Drop chance multiplier. Should be a positive value.
     */
    public PvmItemDropProvider(double rate) {
        this(rate, null, 0, null);
    }

    /**
     * @param rate Drop chance multiplier. Should be a positive value.
     * @param radiantFactory Factory for radiant items (mod TemporiX), or null to disable
     * @param radiantChance Chance, in percent, for a dropped equipment or Dofus to be radiant
     * @param logger Logger for the radiant creation errors
     */
    public PvmItemDropProvider(double rate, @Nullable RadiantItemFactory radiantFactory, double radiantChance, @Nullable Logger logger) {
        this.rate = rate;
        this.radiantFactory = radiantFactory;
        this.radiantChance = radiantChance;
        this.logger = logger;
    }

    @Override
    public DropRewardProvider.Scope initialize(EndFightResults results) {
        final ExtractDrops operation = new ExtractDrops(
            results.winners().stream()
                .mapToInt(fighter -> fighter.characteristics().discernment())
                .sum()
        );

        results.applyToLoosers(operation);

        return new Scope(
            random.shuffle(operation.dropsAndQuantity),
            (int) Math.ceil((double) operation.dropsAndQuantity.size() / (double) results.winners().size()),
            rate * PvmChallengesModule.bonus(results.fight())
        );
    }

    private class Scope implements DropRewardProvider.Scope {
        private final List<Pair<MonsterRewardItem, Integer>> dropsAndQuantity;
        private final int maxPerFighter;
        private final double rate;

        public Scope(List<Pair<MonsterRewardItem, Integer>> dropsAndQuantity, int maxPerFighter, double rate) {
            this.dropsAndQuantity = dropsAndQuantity;
            this.maxPerFighter = maxPerFighter;
            this.rate = rate;
        }

        @Override
        public void provide(DropReward reward) {
            final ItemDropIterator iterator = new ItemDropIterator(dropsAndQuantity);

            for (int count = maxPerFighter; count > 0 && iterator.hasNext(); --count) {
                final MonsterRewardItem drop = iterator.next();

                iterator.remove();

                if (random.decimal(100) > drop.rate() * rate) {
                    continue;
                }

                addDrop(reward, drop.itemTemplateId());
            }
        }

        private void addDrop(DropReward reward, int itemTemplateId) {
            if (radiantFactory != null && radiantChance > 0 && random.decimal(100) < radiantChance) {
                try {
                    if (radiantFactory.eligible(itemTemplateId)) {
                        reward.addItem(radiantFactory.create(itemTemplateId));

                        return;
                    }
                } catch (Exception e) {
                    if (logger != null) {
                        logger.error("Failed to create the radiant item " + itemTemplateId, e);
                    }
                }
            }

            reward.addItem(itemTemplateId);
        }
    }

    private static class ItemDropIterator implements Iterator<MonsterRewardItem> {
        private final List<Pair<MonsterRewardItem, Integer>> dropsAndQuantity;

        private int current = -1;

        public ItemDropIterator(List<Pair<MonsterRewardItem, Integer>> dropsAndQuantity) {
            this.dropsAndQuantity = dropsAndQuantity;
        }

        @Override
        public boolean hasNext() {
            return dropsAndQuantity.size() > current + 1;
        }

        @Override
        public MonsterRewardItem next() {
            return dropsAndQuantity.get(++current).getKey();
        }

        @Override
        public void remove() {
            final Pair<MonsterRewardItem, Integer> currentPair = dropsAndQuantity.get(current);

            // Remove one from the quantity
            currentPair.setValue(currentPair.getValue() - 1);

            // Out of quantity : remove the item and move cursor to left
            if (currentPair.getValue() == 0) {
                dropsAndQuantity.remove(current--);
            }
        }
    }

    private static class ExtractDrops implements FighterOperation {
        private final int discernment;

        private final List<Pair<MonsterRewardItem, Integer>> dropsAndQuantity = new ArrayList<>();

        public ExtractDrops(int discernment) {
            this.discernment = discernment;
        }

        @Override
        public void onMonster(MonsterFighter fighter) {
            for (MonsterRewardItem item : fighter.reward().items()) {
                if (discernment >= item.discernment()) {
                    dropsAndQuantity.add(new MutablePair<>(item, item.quantity()));
                }
            }
        }
    }
}
