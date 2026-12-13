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

import fr.arakne.utils.value.Interval;
import fr.quatrevieux.araknemu.data.constant.Effect;
import fr.quatrevieux.araknemu.data.value.ItemTemplateEffectEntry;
import fr.quatrevieux.araknemu.data.value.Position;
import fr.quatrevieux.araknemu.data.world.entity.item.ItemTemplate;
import fr.quatrevieux.araknemu.data.world.entity.monster.MonsterGroupData;
import fr.quatrevieux.araknemu.data.world.repository.item.EquipmentDropRepository;
import fr.quatrevieux.araknemu.data.world.repository.item.ItemTemplateRepository;
import fr.quatrevieux.araknemu.data.world.repository.item.ItemTypeRepository;
import fr.quatrevieux.araknemu.game.exploration.map.ExplorationMapService;
import fr.quatrevieux.araknemu.game.fight.Fight;
import fr.quatrevieux.araknemu.game.fight.FightBaseCase;
import fr.quatrevieux.araknemu.game.fight.FightService;
import fr.quatrevieux.araknemu.game.fight.ending.EndFightResults;
import fr.quatrevieux.araknemu.game.fight.ending.reward.RewardType;
import fr.quatrevieux.araknemu.game.fight.ending.reward.drop.DropReward;
import fr.quatrevieux.araknemu.game.fight.fighter.Fighter;
import fr.quatrevieux.araknemu.game.fight.fighter.FighterFactory;
import fr.quatrevieux.araknemu.game.fight.fighter.invocation.DoubleFighter;
import fr.quatrevieux.araknemu.game.fight.fighter.monster.MonsterFighter;
import fr.quatrevieux.araknemu.game.fight.fighter.player.PlayerFighter;
import fr.quatrevieux.araknemu.game.fight.team.FightTeam;
import fr.quatrevieux.araknemu.game.fight.team.MonsterGroupTeam;
import fr.quatrevieux.araknemu.game.item.Item;
import fr.quatrevieux.araknemu.game.item.ItemService;
import fr.quatrevieux.araknemu.game.item.RadiantItemFactory;
import fr.quatrevieux.araknemu.data.world.entity.monster.MonsterTemplate;
import fr.quatrevieux.araknemu.game.monster.Monster;
import fr.quatrevieux.araknemu.game.monster.MonsterService;
import fr.quatrevieux.araknemu.game.monster.environment.LivingMonsterGroupPosition;
import fr.quatrevieux.araknemu.game.monster.environment.MonsterEnvironmentService;
import fr.quatrevieux.araknemu.game.monster.group.MonsterGroup;
import fr.quatrevieux.araknemu.game.monster.group.MonsterGroupFactory;
import fr.arakne.utils.maps.constant.Direction;
import fr.quatrevieux.araknemu.game.monster.environment.RandomCellSelector;
import org.apache.logging.log4j.Logger;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.Mockito;

import java.time.Duration;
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
    void perFightIsProportionalToTheProspection() throws Exception {
        pool(equipment(9001, level));

        final EquipmentDropProvider provider = provider(0, 1.5, 0, 0, 0);
        final List<MonsterFighter> group = Arrays.asList(monsters.get(0), monsters.get(0), monsters.get(0), monsters.get(0));

        for (int prospection : new int[] {0, 100, 200, 300}) {
            player.fighter().characteristics().alterDiscernment(prospection - player.fighter().characteristics().discernment());

            final int expected = prospection * 15; // 1000 fights x 1.5 for each 100

            // The number of monsters changes nothing
            assertBetween(expected - 100, expected + 100, dropAll(provider, 1000).size());
            assertBetween(expected - 100, expected + 100, dropAll(provider, 1000, group).size());
        }

        assertEquals(0, drop(provider, Collections.emptyList()).createdItems().size());
    }

    @Test
    void perFightGivesToEachWinnerAccordingToItsOwnProspection() throws Exception {
        pool(equipment(9001, level));

        final PlayerFighter first = player.fighter();
        final PlayerFighter second = makePlayerFighter(other);

        first.characteristics().alterDiscernment(200 - first.characteristics().discernment());
        second.characteristics().alterDiscernment(400 - second.characteristics().discernment());

        final EndFightResults results = new EndFightResults(fight, Arrays.asList(first, second), Collections.singletonList(monsters.get(0)));
        final DropRewardProvider.Scope scope = provider(0, 1.5, 0, 0, 0).initialize(results);
        final DropReward r1 = new DropReward(RewardType.WINNER, first, Collections.emptyList());
        final DropReward r2 = new DropReward(RewardType.WINNER, second, Collections.emptyList());

        scope.provide(r1);
        scope.provide(r2);

        assertEquals(3, r1.createdItems().size());
        assertEquals(6, r2.createdItems().size());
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

        assertEquals(0, dropAll(provider(0, 100, level + 1, 0), 50).size());
        assertEquals(50, dropAll(provider(0, 100, level, 0), 50).size());
    }

    @Test
    void dofusChanceAndBossMultiplier() throws Exception {
        pool(dofus(9101, 6));

        final EquipmentDropProvider provider = provider(0, 4, 1, 0);

        assertBetween(20, 65, dropAll(provider, 1000, monsters).size()); // 1000 x 4% = 40

        final List<MonsterFighter> bosses = bossMonsters();

        assertTrue(bosses.get(0).team() instanceof MonsterGroupTeam);
        assertBetween(150, 250, dropAll(provider, 1000, bosses).size()); // 1000 x 20% = 200
    }

    @Test
    void bossChanceIsCapped() throws Exception {
        pool(dofus(9101, 6));

        assertEquals(1000, dropAll(provider(0, 50, 1, 0), 1000, bossMonsters()).size());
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
    void winnerIsChosenByProspection() throws Exception {
        pool(equipment(9001, level));

        final PlayerFighter first = player.fighter();
        final PlayerFighter second = makePlayerFighter(other);

        first.characteristics().alterDiscernment(100 - first.characteristics().discernment());
        second.characteristics().alterDiscernment(300 - second.characteristics().discernment());

        final EquipmentDropProvider provider = provider(100, 0, 0, 0);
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
        return provider(equipment, 0, dofus, dofusMinLevel, radiant);
    }

    private EquipmentDropProvider provider(double equipment, double perFight, double dofus, int dofusMinLevel, double radiant) {
        return new EquipmentDropProvider(
            container.get(ItemService.class),
            container.get(ItemTemplateRepository.class),
            dropRepository,
            new RadiantItemFactory(container.get(ItemService.class), container.get(ItemTemplateRepository.class), container.get(ItemTypeRepository.class)),
            equipment,
            perFight,
            dofus,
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

    private List<MonsterFighter> bossMonsters() throws Exception {
        final MonsterService service = container.get(MonsterService.class);
        final MonsterGroupTeam team = new MonsterGroupTeam(
            new MonsterGroup(
                new LivingMonsterGroupPosition(
                    container.get(MonsterGroupFactory.class),
                    container.get(MonsterEnvironmentService.class),
                    container.get(FightService.class),
                    new MonsterGroupData(3, Duration.ofMillis(60000), 4, 3, Arrays.asList(new MonsterGroupData.Monster(31, new Interval(1, 100), 1)), "", new Position(0, 0), false),
                    new RandomCellSelector(), false
                ),
                6,
                Arrays.asList(service.load(31).all().get(2), service.load(34).all().get(3)),
                Direction.WEST,
                container.get(ExplorationMapService.class).load(10340).get(123),
                new Position(10340, 123)
            ),
            Arrays.asList(fight.map().get(125), fight.map().get(126)),
            1,
            container.get(FighterFactory.class)
        );

        return Collections.singletonList(level60Monster(team));
    }
}
