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
import fr.quatrevieux.araknemu.game.item.Item;
import fr.quatrevieux.araknemu.game.item.ItemService;
import fr.quatrevieux.araknemu.game.item.RadiantItemFactory;
import fr.quatrevieux.araknemu.game.item.SuperType;
import org.apache.logging.log4j.Logger;
import org.checkerframework.checker.nullness.qual.Nullable;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;

/**
 * Drop equipments and Dofus on each defeated monster (mod TemporiX)
 *
 * For each monster :
 * - With the equipment chance, an equipment of the family of the monster whose level is in [monster level - 10, monster level + 10]
 *   (the lower bound is extended by steps of 5 when there is no item in this range). The level of the monster is limited to
 *   the highest item level. A monster without family can drop any equipment of the pool.
 * - If it is a dungeon boss, in its room, whose level is high enough : with the Dofus chance, a Dofus of the pool
 *
 * Each winner also gets, per won fight, an average number of equipments proportional to its prospection,
 * picked from the families of the defeated monsters.
 *
 * Each dropped item can be radiant, see {@link RadiantItemFactory}.
 * The item is given to one winner player, randomly chosen with a probability proportional to its prospection.
 * Summoned monsters give nothing.
 *
 * The pool is loaded and checked once, on construction : each template must be creatable, serializable and reloadable,
 * including its radiant version. A broken template is removed from the pool (and logged), so it cannot break the end of a fight.
 */
public final class EquipmentDropProvider implements DropRewardProvider {
    private static final int LEVEL_BELOW = 10;
    private static final int LEVEL_ABOVE = 10;
    private static final int LEVEL_STEP = 5;

    private final ItemService service;
    private final RadiantItemFactory radiantFactory;
    private final double equipmentChance;
    private final double equipmentPerFight;
    private final double dofusChance;
    private final int dofusMinLevel;
    private final double radiantChance;
    private final Logger logger;
    private final RandomUtil random = new RandomUtil();

    private final List<ItemTemplate> equipments = new ArrayList<>(); // sorted by level
    private final List<ItemTemplate> dofus = new ArrayList<>();
    private final Map<Integer, List<ItemTemplate>> equipmentsByMonster = new HashMap<>(); // each one sorted by level
    private final Map<Integer, Collection<Integer>> bossesByMap;

    public EquipmentDropProvider(
        ItemService service,
        ItemTemplateRepository templateRepository,
        EquipmentDropRepository dropRepository,
        RadiantItemFactory radiantFactory,
        double equipmentChance,
        double equipmentPerFight,
        double dofusChance,
        int dofusMinLevel,
        double radiantChance,
        Logger logger
    ) {
        this.service = service;
        this.radiantFactory = radiantFactory;
        this.equipmentChance = equipmentChance;
        this.equipmentPerFight = equipmentPerFight;
        this.dofusChance = dofusChance;
        this.dofusMinLevel = dofusMinLevel;
        this.radiantChance = radiantChance;
        this.logger = logger;
        this.bossesByMap = dropRepository.bossesByMap();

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

        results.applyToLoosers(new MonsterDrops(players.winners, won, bossesByMap.getOrDefault(results.fight().map().id(), Collections.emptyList()))).giveFightEquipments();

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

        dropRepository.byMonster().forEach((monster, items) -> {
            final Set<Integer> allowed = new HashSet<>(items);

            equipmentsByMonster.put(monster, equipments.stream().filter(item -> allowed.contains(item.id())).collect(Collectors.toList()));
        });

        if (dofusChance > 0 && bossesByMap.isEmpty()) {
            logger.warn("Dofus drop is enabled but the table DUNGEON_BOSS is missing or empty : no Dofus will be dropped");
        }

        if (equipments.isEmpty() && dofus.isEmpty()) {
            if (equipmentChance > 0 || equipmentPerFight > 0 || dofusChance > 0) {
                logger.warn("Equipment drop is enabled but the table EQUIPMENT_DROP is missing or empty : no equipment will be dropped");
            }

            return;
        }

        logger.info("Equipment drop pool : {} equipments, {} Dofus, {} ignored, {} monsters with a family", equipments.size(), dofus.size(), broken, equipmentsByMonster.size());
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

    private @Nullable ItemTemplate pickEquipment(int monsterId, int monsterLevel) {
        final List<ItemTemplate> candidates = equipmentsByMonster.getOrDefault(monsterId, equipments);
        final int level = Math.min(monsterLevel, equipments.get(equipments.size() - 1).level());
        final int high = level + LEVEL_ABOVE;
        int low = level - LEVEL_BELOW;

        while (true) {
            final int from = firstIndexAtLeast(candidates, low);
            final int to = firstIndexAtLeast(candidates, high + 1);

            if (to > from) {
                return candidates.get(from + random.nextInt(to - from));
            }

            if (from == 0) {
                return null; // Nothing below the range : extending the bound is useless
            }

            low -= LEVEL_STEP;
        }
    }

    private static int firstIndexAtLeast(List<ItemTemplate> items, int level) {
        int lo = 0;
        int hi = items.size();

        while (lo < hi) {
            final int mid = (lo + hi) >>> 1;

            if (items.get(mid).level() < level) {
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
        private final Collection<Integer> bosses;
        private final List<MonsterFighter> defeated = new ArrayList<>();

        private MonsterDrops(List<PlayerFighter> winners, Map<Integer, List<Item>> won, Collection<Integer> bosses) {
            this.winners = winners;
            this.won = won;
            this.bosses = bosses;
        }

        @Override
        public void onMonster(MonsterFighter fighter) {
            defeated.add(fighter);

            if (!equipments.isEmpty() && roll(equipmentChance)) {
                give(pickEquipment(fighter.monster().id(), fighter.level()), pickWinner());
            }

            if (!dofus.isEmpty() && bosses.contains(fighter.monster().id()) && fighter.level() >= dofusMinLevel && roll(dofusChance)) {
                give(random.of(dofus), pickWinner());
            }
        }

        /**
         * Equipments given once per fight to each winner, whatever the number of monsters, for each 100 of its prospection :
         * with 1.5, 100 = one or two, 200 = three, 300 = four or five
         */
        private void giveFightEquipments() {
            if (equipments.isEmpty() || defeated.isEmpty()) {
                return;
            }

            for (PlayerFighter winner : winners) {
                final double average = equipmentPerFight * winner.characteristics().discernment() / 100;
                final int guaranteed = (int) average;
                final int count = guaranteed + (roll((average - guaranteed) * 100) ? 1 : 0);

                for (int i = 0; i < count; ++i) {
                    final MonsterFighter monster = random.of(defeated);

                    give(pickEquipment(monster.monster().id(), monster.level()), winner);
                }
            }
        }

        private void give(@Nullable ItemTemplate template, PlayerFighter winner) {
            if (template == null) {
                return;
            }

            try {
                won.computeIfAbsent(winner.id(), id -> new ArrayList<>()).add(generate(template));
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
    }
}
