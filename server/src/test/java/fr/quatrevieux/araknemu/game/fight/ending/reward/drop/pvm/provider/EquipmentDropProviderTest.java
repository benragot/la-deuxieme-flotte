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

import fr.quatrevieux.araknemu.data.constant.Effect;
import fr.quatrevieux.araknemu.data.value.ItemTemplateEffectEntry;
import fr.quatrevieux.araknemu.data.world.entity.item.ItemTemplate;
import fr.quatrevieux.araknemu.data.world.repository.item.EquipmentDropRepository;
import fr.quatrevieux.araknemu.data.world.repository.item.ItemTemplateRepository;
import fr.quatrevieux.araknemu.data.world.repository.item.ItemTypeRepository;
import fr.quatrevieux.araknemu.game.fight.Fight;
import fr.quatrevieux.araknemu.game.fight.FightBaseCase;
import fr.quatrevieux.araknemu.game.fight.ending.EndFightResults;
import fr.quatrevieux.araknemu.game.fight.ending.reward.RewardType;
import fr.quatrevieux.araknemu.game.fight.ending.reward.drop.DropReward;
import fr.quatrevieux.araknemu.game.fight.fighter.Fighter;
import fr.quatrevieux.araknemu.game.fight.fighter.invocation.DoubleFighter;
import fr.quatrevieux.araknemu.game.fight.fighter.monster.MonsterFighter;
import fr.quatrevieux.araknemu.game.fight.fighter.player.PlayerFighter;
import fr.quatrevieux.araknemu.game.fight.team.FightTeam;
import fr.quatrevieux.araknemu.game.item.Item;
import fr.quatrevieux.araknemu.game.item.ItemService;
import fr.quatrevieux.araknemu.game.item.RadiantItemFactory;
import fr.quatrevieux.araknemu.data.world.entity.monster.MonsterTemplate;
import fr.quatrevieux.araknemu.game.monster.Monster;
import fr.quatrevieux.araknemu.game.monster.MonsterService;
import org.apache.logging.log4j.Logger;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.Mockito;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import java.util.stream.Collectors;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class EquipmentDropProviderTest extends FightBaseCase {
    private Fight fight;
    private List<MonsterFighter> monsters;
    private int level;
    private Logger logger;
    private EquipmentDropRepository dropRepository;

    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();

        dataSet.pushMonsterTemplates();
        dataSet.pushItemSets();

        fight = createPvmFight();
        monsters = new ArrayList<>();

        for (Fighter fighter : fight.team(1).fighters()) {
            monsters.add((MonsterFighter) fighter);
        }

        monsters = new ArrayList<>(Collections.singletonList(level60Monster(fight.team(1))));
        level = 60;
        player.fighter().characteristics().alterDiscernment(100 - player.fighter().characteristics().discernment());
        logger = Mockito.mock(Logger.class);
        dropRepository = container.get(EquipmentDropRepository.class);
        dropRepository.initialize();
    }

    @Test
    void emptyPoolGivesNothing() throws Exception {
        final EquipmentDropProvider provider = provider(100, 100, 0, 0);

        assertEquals(0, provider.equipmentCount());
        assertEquals(0, provider.dofusCount());
        assertEquals(0, dropAll(provider, 20).size());
    }

    @Test
    void chanceZeroGivesNothing() throws Exception {
        pool(equipment(9001, level));

        assertEquals(0, dropAll(provider(0, 0, 0, 0), 200).size());
    }

    @Test
    void chanceOneHundredGivesOnePerMonster() throws Exception {
        pool(equipment(9001, level));

        final DropReward reward = drop(provider(100, 0, 0, 0), monsters);

        assertEquals(1, reward.createdItems().size());
        assertTrue(reward.items().isEmpty());
        assertEquals(9001, reward.createdItems().get(0).template().id());
        assertFalse(RadiantItemFactory.isRadiant(reward.createdItems().get(0)));
    }

    @Test
    void levelRange() throws Exception {
        pool(
            equipment(9001, level - 11),
            equipment(9002, level - 10),
            equipment(9003, level + 10),
            equipment(9004, level + 11)
        );

        final EquipmentDropProvider provider = provider(100, 0, 0, 0);
        final List<Integer> ids = dropAll(provider, 200).stream().map(i -> i.template().id()).distinct().sorted().collect(Collectors.toList());

        assertEquals(Arrays.asList(9002, 9003), ids);
    }

    @Test
    void familyRestrictsTheItems() throws Exception {
        pool(equipment(9001, level), equipment(9002, level), equipment(9003, level - 30));
        dropRepository.addMonster(9999, 1); // the monster of the fight
        dropRepository.addFamilyItem(1, 9002);
        dropRepository.addFamilyItem(1, 9003); // in the family, but not in the level range
        dropRepository.addMonster(31, 2);
        dropRepository.addFamilyItem(2, 9001);

        final List<Integer> ids = dropAll(provider(100, 0, 0, 0), 100).stream().map(i -> i.template().id()).distinct().collect(Collectors.toList());

        assertEquals(Collections.singletonList(9002), ids);
    }

    @Test
    void monsterWithoutFamilyUsesTheWholePool() throws Exception {
        pool(equipment(9001, level), equipment(9002, level));
        dropRepository.addMonster(31, 2);
        dropRepository.addFamilyItem(2, 9001);

        assertEquals(2, dropAll(provider(100, 0, 0, 0), 100).stream().map(i -> i.template().id()).distinct().count());
    }

    @Test
    void monsterLevelIsLimitedToTheHighestItem() throws Exception {
        pool(equipment(9001, level - 20), equipment(9002, level - 25));

        assertEquals(2, dropAll(provider(100, 0, 0, 0), 100).stream().map(i -> i.template().id()).distinct().count());
    }

    @Test
    void rangeIsExtendedDownwards() throws Exception {
        pool(equipment(9001, level - 23), equipment(9002, level - 40), equipment(9003, level + 11));

        final List<Integer> ids = dropAll(provider(100, 0, 0, 0), 50).stream().map(i -> i.template().id()).distinct().collect(Collectors.toList());

        assertEquals(Collections.singletonList(9001), ids);
    }

    @Test
    void nothingBelowRangeAndNothingInIt() throws Exception {
        pool(equipment(9001, level + 11), equipment(9002, level + 30));

        assertEquals(0, dropAll(provider(100, 0, 0, 0), 20).size());
    }

    @Test
    void chancePercent() throws Exception {
        pool(equipment(9001, level));

        final int count = dropAll(provider(20, 0, 0, 0), 2000).size();

        // 2000 fights x 20%
        assertBetween(350, 450, count);
    }

    @Test
    void eachItemOfEachMonsterIsRolledWithTheProspection() throws Exception {
        pool(equipment(9001, level), equipment(9002, level), equipment(9003, level), equipment(9004, level));

        final EquipmentDropProvider provider = provider(5, 0, 0, 0);
        final List<MonsterFighter> group = Arrays.asList(monsters.get(0), monsters.get(0), monsters.get(0));

        for (int prospection : new int[] {0, 100, 200, 300}) {
            player.fighter().characteristics().alterDiscernment(prospection - player.fighter().characteristics().discernment());

            final int expected = prospection * 6; // 1000 fights x 3 monsters x 4 items x 5%, for each 100

            assertBetween(expected - 200, expected + 200, dropAll(provider, 1000, group).size());
        }
    }

    @Test
    void eachWinnerUsesItsOwnProspection() throws Exception {
        pool(equipment(9001, level));

        final PlayerFighter first = player.fighter();
        final PlayerFighter second = makePlayerFighter(other);

        first.characteristics().alterDiscernment(-first.characteristics().discernment());
        second.characteristics().alterDiscernment(200 - second.characteristics().discernment());

        final EndFightResults results = new EndFightResults(fight, Arrays.asList(first, second), Collections.singletonList(monsters.get(0)));
        final DropRewardProvider.Scope scope = provider(50, 0, 0, 0).initialize(results);
        final DropReward r1 = new DropReward(RewardType.WINNER, first, Collections.emptyList());
        final DropReward r2 = new DropReward(RewardType.WINNER, second, Collections.emptyList());

        scope.provide(r1);
        scope.provide(r2);

        assertEquals(0, r1.createdItems().size());
        assertEquals(1, r2.createdItems().size());
    }

    @Test
    void dofusRadiantChanceIsAPartOfTheDofusChance() throws Exception {
        pool(dofus(9101, 6));
        dropRepository.addBoss(fight.map().id(), 9999);

        final List<Item> items = dropAll(provider(0, 40, 10, 1, 100), 2000);

        assertBetween(700, 900, items.size()); // 2000 x 40%
        assertBetween(140, 260, (int) items.stream().filter(RadiantItemFactory::isRadiant).count()); // 2000 x 10%
    }

    @Test
    void radiantChance() throws Exception {
        pool(equipment(9001, level));

        assertTrue(dropAll(provider(100, 0, 0, 100), 20).stream().allMatch(RadiantItemFactory::isRadiant));
        assertTrue(dropAll(provider(100, 0, 0, 0), 20).stream().noneMatch(RadiantItemFactory::isRadiant));

        final List<Item> items = dropAll(provider(100, 0, 0, 25), 1000);
        final long radiant = items.stream().filter(RadiantItemFactory::isRadiant).count();

        assertBetween(200, 300, (int) radiant); // 1000 x 25%
    }

    @Test
    void radiantDropHasPerfectStatsMultiplied() throws Exception {
        pool(equipment(9001, level));

        final Item item = dropAll(provider(100, 0, 0, 100), 1).get(0);

        assertEquals(20, item.effects().stream().filter(e -> e.effect() == Effect.ADD_VITALITY).mapToInt(e -> e.toTemplate().min()).sum()); // Max roll 10, single bonus : doubled
    }

    @Test
    void dofus() throws Exception {
        pool(dofus(9101, 6), dofus(9102, 6));
        dropRepository.addBoss(fight.map().id(), 9999);

        final EquipmentDropProvider provider = provider(0, 100, 1, 0);

        assertEquals(2, provider.dofusCount());
        assertEquals(0, provider.equipmentCount());

        final List<Item> items = dropAll(provider, 100);

        assertEquals(100, items.size());
        assertTrue(items.stream().anyMatch(i -> i.template().id() == 9101));
        assertTrue(items.stream().anyMatch(i -> i.template().id() == 9102));
    }

    @Test
    void dofusMinLevel() throws Exception {
        pool(dofus(9101, 6));
        dropRepository.addBoss(fight.map().id(), 9999);

        assertEquals(0, dropAll(provider(0, 100, level + 1, 0), 50).size());
        assertEquals(50, dropAll(provider(0, 100, level, 0), 50).size());
    }

    @Test
    void dofusChance() throws Exception {
        pool(dofus(9101, 6));
        dropRepository.addBoss(fight.map().id(), 9999);

        assertBetween(150, 250, dropAll(provider(0, 20, 1, 0), 1000).size());
    }

    @Test
    void onlyDungeonBossInItsRoomGivesDofus() throws Exception {
        pool(dofus(9101, 6));

        assertEquals(0, dropAll(provider(0, 100, 1, 0), 50).size());

        dropRepository.addBoss(fight.map().id(), 31); // another monster
        dropRepository.addBoss(fight.map().id() + 1, 9999); // another map
        assertEquals(0, dropAll(provider(0, 100, 1, 0), 50).size());

        dropRepository.addBoss(fight.map().id(), 9999);
        assertEquals(50, dropAll(provider(0, 100, 1, 0), 50).size());
    }

    @Test
    void brokenTemplateIsIgnored() throws Exception {
        dataSet.pushItemTemplate(new ItemTemplate(9201, 6, "Broken weapon", level, Arrays.asList(new ItemTemplateEffectEntry(Effect.INFLICT_DAMAGE_NEUTRAL, 1, 7, 0, "1d7+0")), 1, "", 0, null, 1));
        pool(equipment(9001, level));
        dropRepository.add(9201);
        dropRepository.add(987654); // Unknown template

        final EquipmentDropProvider provider = provider(100, 0, 0, 0);

        assertEquals(1, provider.equipmentCount());
        Mockito.verify(logger, Mockito.times(2)).warn(Mockito.anyString(), Mockito.anyInt(), Mockito.anyString());
        assertEquals(20, dropAll(provider, 20).size());
    }

    @Test
    void summonedFightersGiveNothingAndAreNotWinners() throws Exception {
        pool(equipment(9001, level));

        final EquipmentDropProvider provider = provider(100, 0, 0, 0);
        final Fighter invoc = new DoubleFighter(-10, player.fighter());

        final EndFightResults results = new EndFightResults(fight, Collections.singletonList(player.fighter()), Collections.singletonList(invoc));
        final DropReward reward = new DropReward(RewardType.WINNER, player.fighter(), Collections.emptyList());

        provider.initialize(results).provide(reward);

        assertTrue(reward.createdItems().isEmpty());

        // An invocation cannot win the item
        final EndFightResults onlyInvoc = new EndFightResults(fight, Collections.singletonList(invoc), Collections.singletonList(monsters.get(0)));

        provider.initialize(onlyInvoc).provide(new DropReward(RewardType.WINNER, invoc, Collections.emptyList()));
        assertEquals(0, dropAll(provider, 1, Collections.emptyList()).size());
    }

    @Test
    void dofusWinnerIsChosenByProspection() throws Exception {
        pool(dofus(9101, 6));
        dropRepository.addBoss(fight.map().id(), 9999);

        final PlayerFighter first = player.fighter();
        final PlayerFighter second = makePlayerFighter(other);

        first.characteristics().alterDiscernment(100 - first.characteristics().discernment());
        second.characteristics().alterDiscernment(300 - second.characteristics().discernment());

        final EquipmentDropProvider provider = provider(0, 100, 0, 0);
        final EndFightResults results = new EndFightResults(fight, Arrays.asList(first, second), Collections.singletonList(monsters.get(0)));

        int firstCount = 0;
        int secondCount = 0;

        for (int i = 0; i < 2000; ++i) {
            final DropRewardProvider.Scope scope = provider.initialize(results);
            final DropReward r1 = new DropReward(RewardType.WINNER, first, Collections.emptyList());
            final DropReward r2 = new DropReward(RewardType.WINNER, second, Collections.emptyList());

            scope.provide(r1);
            scope.provide(r2);

            firstCount += r1.createdItems().size();
            secondCount += r2.createdItems().size();
        }

        assertEquals(2000, firstCount + secondCount);
        assertBetween(400, 600, firstCount);
        assertBetween(1400, 1600, secondCount);
    }

    @Test
    void shouldNotGiveToLoosers() throws Exception {
        pool(equipment(9001, level));

        final EquipmentDropProvider provider = provider(100, 0, 0, 0);
        final EndFightResults results = new EndFightResults(fight, Collections.singletonList(player.fighter()), Collections.singletonList(monsters.get(0)));
        final DropReward reward = new DropReward(RewardType.LOOSER, makePlayerFighter(other), Collections.emptyList());

        provider.initialize(results).provide(reward);

        assertTrue(reward.createdItems().isEmpty());
    }

    private EquipmentDropProvider provider(double equipment, double dofus, int dofusMinLevel, double radiant) {
        return provider(equipment, dofus, 0, dofusMinLevel, radiant);
    }

    private EquipmentDropProvider provider(double equipment, double dofus, double dofusRadiant, int dofusMinLevel, double radiant) {
        return new EquipmentDropProvider(
            container.get(ItemService.class),
            container.get(ItemTemplateRepository.class),
            dropRepository,
            new RadiantItemFactory(container.get(ItemService.class), container.get(ItemTemplateRepository.class), container.get(ItemTypeRepository.class)),
            equipment,
            dofus,
            dofusRadiant,
            dofusMinLevel,
            radiant,
            logger
        );
    }

    private void pool(ItemTemplate... templates) {
        for (ItemTemplate template : templates) {
            dropRepository.add(template.id());
        }
    }

    private ItemTemplate equipment(int id, int level) throws Exception {
        return dataSet.pushItemTemplate(new ItemTemplate(id, 1, "Amulet " + id, level, Arrays.asList(new ItemTemplateEffectEntry(Effect.ADD_VITALITY, 5, 10, 0, "1d6+4")), 1, "", 0, "", 100));
    }

    private ItemTemplate dofus(int id, int level) throws Exception {
        return dataSet.pushItemTemplate(new ItemTemplate(id, 23, "Dofus " + id, level, Arrays.asList(new ItemTemplateEffectEntry(Effect.ADD_ACTION_POINTS, 1, 0, 0, "0d0+1")), 1, "", 0, "", 100));
    }

    private DropReward drop(EquipmentDropProvider provider, List<MonsterFighter> loosers) {
        final EndFightResults results = new EndFightResults(fight, Collections.singletonList(player.fighter()), new ArrayList<>(loosers));
        final DropReward reward = new DropReward(RewardType.WINNER, player.fighter(), Collections.emptyList());

        provider.initialize(results).provide(reward);

        return reward;
    }

    private List<Item> dropAll(EquipmentDropProvider provider, int fights) {
        return dropAll(provider, fights, monsters);
    }

    private List<Item> dropAll(EquipmentDropProvider provider, int fights, List<MonsterFighter> loosers) {
        final List<Item> items = new ArrayList<>();

        for (int i = 0; i < fights; ++i) {
            items.addAll(drop(provider, loosers).createdItems());
        }

        return items;
    }

    private MonsterFighter level60Monster(FightTeam team) throws Exception {
        final Monster base = container.get(MonsterService.class).load(31).all().get(2);
        final MonsterTemplate template = new MonsterTemplate(9999, "Test", 1, base.colors(), "AGGRESSIVE", new MonsterTemplate.Grade[] {
            new MonsterTemplate.Grade(60, 100, 10, base.characteristics(), Collections.emptyMap())
        });

        return new MonsterFighter(-77, new Monster(template, base.spells(), base.reward(), 0), team);
    }
}
