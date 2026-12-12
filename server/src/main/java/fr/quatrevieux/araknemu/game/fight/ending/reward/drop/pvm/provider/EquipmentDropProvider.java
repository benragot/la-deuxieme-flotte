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
 * Copyright (c) 2017-2019 Vincent Quatrevieux
 */

package fr.quatrevieux.araknemu.game.fight.ending.reward.drop.pvm.provider;

import fr.arakne.utils.value.helper.RandomUtil;
import fr.quatrevieux.araknemu.data.value.ItemTemplateEffectEntry;
import fr.quatrevieux.araknemu.data.world.entity.item.ItemTemplate;
import fr.quatrevieux.araknemu.data.world.repository.item.EquipmentDropRepository;
import fr.quatrevieux.araknemu.data.world.repository.item.ItemTemplateRepository;
import fr.quatrevieux.araknemu.game.fight.ending.EndFightResults;
import fr.quatrevieux.araknemu.game.fight.ending.reward.drop.DropReward;
import fr.quatrevieux.araknemu.game.fight.fighter.monster.MonsterFighter;
import fr.quatrevieux.araknemu.game.fight.fighter.operation.FighterOperation;
import fr.quatrevieux.araknemu.game.fight.fighter.player.PlayerFighter;
import fr.quatrevieux.araknemu.game.fight.team.MonsterGroupTeam;
import fr.quatrevieux.araknemu.game.item.Item;
import fr.quatrevieux.araknemu.game.item.ItemService;
import fr.quatrevieux.araknemu.game.item.RadiantItemFactory;
import fr.quatrevieux.araknemu.game.item.SuperType;
import org.apache.logging.log4j.Logger;
import org.checkerframework.checker.nullness.qual.Nullable;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Drop equipments and Dofus on each defeated monster (mod TemporiX)
 *
 * For each monster :
 * - With the equipment chance, an equipment of the pool whose level is in [monster level - 10, monster level + 5]
 *   (the lower bound is extended by steps of 5 when there is no item in this range)
 * - With the Dofus chance (x5 for a boss), if the monster level is high enough, a Dofus of the pool
 *
 * Each dropped item can be radiant, see {@link RadiantItemFactory}.
 * The item is given to one winner player, randomly chosen with a probability proportional to its prospection.
 * Summoned monsters give nothing.
 *
 * The pool is loaded and checked once, on construction : each template must be creatable, serializable and reloadable,
 * including its radiant version. A broken template is removed from the pool (and logged), so it cannot break the end of a fight.
 */
public final class EquipmentDropProvider implements DropRewardProvider {
    private static final int BOSS_MULTIPLIER = 5;
    private static final int LEVEL_BELOW = 10;
    private static final int LEVEL_ABOVE = 5;
    private static final int LEVEL_STEP = 5;

    private final ItemService service;
    private final RadiantItemFactory radiantFactory;
    private final double equipmentChance;
    private final double dofusChance;
    private final int dofusMinLevel;
    private final double radiantChance;
    private final Logger logger;
    private final RandomUtil random = new RandomUtil();

    private final List<ItemTemplate> equipments = new ArrayList<>(); // sorted by level
    private final List<ItemTemplate> dofus = new ArrayList<>();

    public EquipmentDropProvider(
        ItemService service,
        ItemTemplateRepository templateRepository,
        EquipmentDropRepository dropRepository,
        RadiantItemFactory radiantFactory,
        double equipmentChance,
        double dofusChance,
        int dofusMinLevel,
        double radiantChance,
        Logger logger
    ) {
        this.service = service;
        this.radiantFactory = radiantFactory;
        this.equipmentChance = equipmentChance;
        this.dofusChance = dofusChance;
        this.dofusMinLevel = dofusMinLevel;
        this.radiantChance = radiantChance;
        this.logger = logger;

        loadPool(templateRepository, dropRepository);
    }

    /**
     * Number of equipments (without Dofus) in the pool
     */
    public int equipmentCount() {
        return equipments.size();
    }

    /**
     * Number of Dofus in the pool
     */
    public int dofusCount() {
        return dofus.size();
    }

    @Override
    public DropRewardProvider.Scope initialize(EndFightResults results) {
        if (equipments.isEmpty() && dofus.isEmpty()) {
            return DropRewardProvider.Scope.NOOP;
        }

        final CollectPlayers players = results.applyToWinners(new CollectPlayers());

        if (players.winners.isEmpty()) {
            return DropRewardProvider.Scope.NOOP;
        }

        final Map<Integer, List<Item>> won = new HashMap<>();

        results.applyToLoosers(new MonsterDrops(players.winners, won));

        return won.isEmpty() ? DropRewardProvider.Scope.NOOP : reward -> {
            final List<Item> items = won.get(reward.fighter().id());

            if (items != null) {
                items.forEach(reward::addItem);
            }
        };
    }

    private void loadPool(ItemTemplateRepository templateRepository, EquipmentDropRepository dropRepository) {
        final List<Integer> ids = new ArrayList<>(dropRepository.all());
        int broken = 0;

        for (int id : ids) {
            try {
                final ItemTemplate template = templateRepository.get(id);

                check(template);

                if (service.create(template, true).type().superType() == SuperType.DOFUS) {
                    dofus.add(template);
                } else {
                    equipments.add(template);
                }
            } catch (Exception e) {
                ++broken;
                logger.warn("Equipment drop : item {} ignored ({})", id, e.toString());
            }
        }

        equipments.sort(Comparator.comparingInt(ItemTemplate::level));

        if (equipments.isEmpty() && dofus.isEmpty()) {
            if (equipmentChance > 0 || dofusChance > 0) {
                logger.warn("Equipment drop is enabled but the table EQUIPMENT_DROP is missing or empty : no equipment will be dropped");
            }

            return;
        }

        logger.info("Equipment drop pool : {} equipments, {} Dofus, {} ignored", equipments.size(), dofus.size(), broken);
    }

    /**
     * Check that the item (and its radiant version) can be created, serialized and reloaded
     */
    private void check(ItemTemplate template) {
        final Item item = service.create(template, true);
        final Item radiant = radiantFactory.radiant(item);

        for (Item created : new Item[] {item, radiant, service.create(template, false)}) {
            final List<ItemTemplateEffectEntry> entries = new ArrayList<>();

            created.effects().forEach(effect -> entries.add(effect.toTemplate()));

            final Item reloaded = service.retrieve(template.id(), entries);

            if (!reloaded.effects().equals(created.effects())) {
                throw new IllegalStateException("Effects changed after reload");
            }
        }

        if (!RadiantItemFactory.isRadiant(radiant)) {
            throw new IllegalStateException("Radiant marker lost");
        }
    }

    private @Nullable ItemTemplate pickEquipment(int level) {
        final int high = level + LEVEL_ABOVE;
        int low = level - LEVEL_BELOW;

        while (true) {
            final int from = firstIndexAtLeast(low);
            final int to = firstIndexAtLeast(high + 1);

            if (to > from) {
                return equipments.get(from + random.nextInt(to - from));
            }

            if (from == 0 || equipments.isEmpty()) {
                return null; // Nothing below the range : extending the bound is useless
            }

            low -= LEVEL_STEP;
        }
    }

    private int firstIndexAtLeast(int level) {
        int lo = 0;
        int hi = equipments.size();

        while (lo < hi) {
            final int mid = (lo + hi) >>> 1;

            if (equipments.get(mid).level() < level) {
                lo = mid + 1;
            } else {
                hi = mid;
            }
        }

        return lo;
    }

    private boolean roll(double percent) {
        return percent > 0 && random.decimal(100) < percent;
    }

    private Item generate(ItemTemplate template) {
        return roll(radiantChance) ? radiantFactory.create(template) : service.create(template, false);
    }

    private static final class CollectPlayers implements FighterOperation {
        private final List<PlayerFighter> winners = new ArrayList<>();

        @Override
        public void onPlayer(PlayerFighter fighter) {
            winners.add(fighter);
        }
    }

    private final class MonsterDrops implements FighterOperation {
        private final List<PlayerFighter> winners;
        private final Map<Integer, List<Item>> won;

        private MonsterDrops(List<PlayerFighter> winners, Map<Integer, List<Item>> won) {
            this.winners = winners;
            this.won = won;
        }

        @Override
        public void onMonster(MonsterFighter fighter) {
            if (!equipments.isEmpty() && roll(equipmentChance)) {
                give(pickEquipment(fighter.level()));
            }

            if (!dofus.isEmpty() && fighter.level() >= dofusMinLevel && roll(Math.min(dofusChance * (boss(fighter) ? BOSS_MULTIPLIER : 1), 100))) {
                give(random.of(dofus));
            }
        }

        private void give(@Nullable ItemTemplate template) {
            if (template == null) {
                return;
            }

            try {
                won.computeIfAbsent(pickWinner().id(), id -> new ArrayList<>()).add(generate(template));
            } catch (Exception e) {
                logger.error("Failed to create the dropped equipment " + template.id(), e);
            }
        }

        private PlayerFighter pickWinner() {
            long total = 0;

            for (PlayerFighter winner : winners) {
                total += Math.max(winner.characteristics().discernment(), 0);
            }

            if (total <= 0) {
                return random.of(winners);
            }

            long pick = random.rand(1, (int) Math.min(total, Integer.MAX_VALUE));

            for (PlayerFighter winner : winners) {
                pick -= Math.max(winner.characteristics().discernment(), 0);

                if (pick <= 0) {
                    return winner;
                }
            }

            return winners.get(winners.size() - 1);
        }

        /**
         * A boss is a monster of a group which teleports the winners after the fight : the dungeon groups
         */
        private boolean boss(MonsterFighter fighter) {
            return fighter.team() instanceof MonsterGroupTeam
                && !((MonsterGroupTeam) fighter.team()).group().winFightTeleportPosition().isNull()
            ;
        }
    }
}
