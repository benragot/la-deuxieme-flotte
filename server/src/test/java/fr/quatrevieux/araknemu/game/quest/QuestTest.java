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

package fr.quatrevieux.araknemu.game.quest;

import fr.quatrevieux.araknemu.core.dbal.executor.ConnectionPoolExecutor;
import fr.quatrevieux.araknemu.data.living.entity.player.PlayerQuest;
import fr.quatrevieux.araknemu.data.living.repository.player.PlayerQuestRepository;
import fr.quatrevieux.araknemu.data.world.entity.environment.npc.ResponseAction;
import fr.quatrevieux.araknemu.data.world.entity.quest.QuestTemplate;
import fr.quatrevieux.araknemu.data.world.repository.quest.QuestTemplateRepository;
import fr.quatrevieux.araknemu.game.GameBaseCase;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.Action;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.quest.CompleteObjective;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.quest.FinishQuest;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.quest.StartQuest;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.condition.DialogCondition;
import fr.quatrevieux.araknemu.game.item.ItemService;
import fr.quatrevieux.araknemu.network.game.in.quest.AskQuestList;
import fr.quatrevieux.araknemu.network.game.in.quest.AskQuestStep;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class QuestTest extends GameBaseCase {
    private ExplorationPlayer player;
    private QuestService service;

    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();

        dataSet.pushItemTemplates().pushItemSets();
        dataSet.use(PlayerQuest.class, QuestTemplate.class);
        new ConnectionPoolExecutor(app.database().get("game")).query(
            "INSERT INTO QUEST_TEMPLATE (QUEST_ID, STEP_ID, DIALOG_ID, OBJECTIVES) VALUES (1001, 2001, 90151, '10010,284,3;10011'), (1002, 2002, 90152, '10020')"
        );
        // StarLoco like quest : two steps, rewards, kill / map / dialog objectives, one objective by class
        new ConnectionPoolExecutor(app.database().get("game")).query(
            "INSERT INTO QUEST_TEMPLATE (QUEST_ID, STEP_ID, DIALOG_ID, OBJECTIVES, STEP_ORDER, REWARD_XP, REWARD_KAMAS, REWARD_ITEMS) VALUES " +
                "(173, 346, 3571, '750,map,10340', 1, 25, 0, '')," +
                "(173, 332, 3569, '720;721,kill,31,2;722,kill,34,1@1;723,kill,36,1@9', 0, 120, 150, '284,2')"
        );

        player = explorationPlayer();
        service = container.get(QuestService.class);
        requestStack.clear();
    }

    private boolean condition(String condition) {
        return DialogCondition.parse(condition, service).test(player);
    }

    @Test
    void repositories() throws Exception {
        final PlayerQuestRepository quests = container.get(PlayerQuestRepository.class);
        final PlayerQuest quest = new PlayerQuest(5, 1001, false);

        assertFalse(quests.has(quest));
        quests.add(quest);
        assertFalse(quests.get(quest).finished());
        quests.add(new PlayerQuest(5, 1001, true));
        assertTrue(quests.get(quest).finished());
        assertEquals(1, quests.byPlayer(5).size());
        assertEquals(0, quests.byPlayer(6).size());
        quests.delete(quest);
        assertFalse(quests.has(quest));

        final QuestTemplateRepository templates = container.get(QuestTemplateRepository.class);
        final QuestTemplate template = templates.get(new QuestTemplate(1001, 2001, 0, null));

        assertTrue(templates.has(template));
        assertEquals(4, templates.all().size());
        assertEquals(2001, template.stepId());
        assertEquals(90151, template.dialogId());
        assertEquals(2, template.objectives().size());
        assertEquals(284, template.objectives().get(0).itemId());
        assertEquals(3, template.objectives().get(0).quantity());
        assertEquals(0, template.objectives().get(1).itemId());

        final QuestTemplate step = templates.get(new QuestTemplate(173, 332, 0, null));

        assertEquals(120, step.rewardXp());
        assertEquals(150, step.rewardKamas());
        assertEquals("284,2", step.rewardItems());
        assertEquals(31, step.objectives().get(1).monsterId());
        assertEquals(2, step.objectives().get(1).quantity());
        assertEquals(1, step.objectives().get(2).race());
        assertEquals(10340, templates.get(new QuestTemplate(173, 346, 0, null)).objectives().get(0).mapId());

        quests.add(new PlayerQuest(5, 173, false, 346, new java.util.LinkedHashSet<>(java.util.Arrays.asList(720, 721))));
        assertEquals(346, quests.get(new PlayerQuest(5, 173, false)).stepId());
        assertEquals(java.util.Arrays.asList(720, 721), new java.util.ArrayList<>(quests.get(new PlayerQuest(5, 173, false)).objectives()));
    }

    @Test
    void stepsObjectivesAndRewards() throws Exception {
        final Action objective = new CompleteObjective.Factory(service).create(new ResponseAction(1, "QUEST_OBJECTIVE", "173,720"));
        final long xp = player.player().properties().experience().current();
        final long kamas = player.inventory().kamas();

        assertEquals(332, service.template(173).stepId());
        assertFalse(objective.check(player));
        assertTrue(condition("QO!720"));

        service.start(player.player(), 173);
        handlePacket(new AskQuestStep(173));
        // Feca (class 1) : the Cra objective 723 is hidden
        requestStack.assertLast("QS173|332|720,0;721,0;722,0||346|3569;");

        assertTrue(objective.check(player));
        objective.apply(player);
        requestStack.assertLast("Im055;173");
        assertFalse(objective.check(player));
        assertTrue(condition("QO=720&QE=173"));

        // Not enough monsters, wrong fight type, then the right fight
        service.onFightWon(player.player(), java.util.Collections.singletonMap(31, 1));
        service.onMap(player.player(), 10340);
        handlePacket(new AskQuestStep(173));
        requestStack.assertLast("QS173|332|720,1;721,0;722,0||346|3569;");

        final java.util.Map<Integer, Integer> killed = new java.util.HashMap<>();
        killed.put(31, 2);
        killed.put(34, 1);
        requestStack.clear();
        service.onFightWon(player.player(), killed);

        // Step completed : rewards and next step
        requestStack.assertOne("Im055;173");
        requestStack.assertOne("Im08;120");
        requestStack.assertOne("Im045;150");
        requestStack.assertOne("Im021;2~284");
        assertEquals(xp + 120, player.player().properties().experience().current());
        assertEquals(kamas + 150, player.inventory().kamas());
        assertEquals(2, DialogCondition.count(player.player(), 284));

        handlePacket(new AskQuestStep(173));
        requestStack.assertLast("QS173|346|750,0|332||3571;");

        service.onMap(player.player(), 10340);
        requestStack.assertOne("Im056;173");
        assertTrue(service.isFinished(player.player(), 173));
        assertEquals(xp + 145, player.player().properties().experience().current());
        assertTrue(condition("QO=750&QT=173"));
        handlePacket(new AskQuestStep(173));
        requestStack.assertLast("QS173|346|750,1|332||3571;");
    }

    @Test
    void questBook() throws Exception {
        handlePacket(new AskQuestList());
        requestStack.assertLast("QL+");

        // Not started : no details
        requestStack.clear();
        handlePacket(new AskQuestStep(1001));
        handlePacket(new AskQuestStep(404));
        requestStack.assertEmpty();

        service.start(player.player(), 1001);
        requestStack.assertLast("Im054;1001");

        handlePacket(new AskQuestStep(1001));
        requestStack.assertLast("QS1001|2001|10010,0;10011,0|||90151;");

        player.inventory().add(container.get(ItemService.class).create(284), 3);
        handlePacket(new AskQuestStep(1001));
        requestStack.assertLast("QS1001|2001|10010,1;10011,0|||90151;");

        service.finish(player.player(), 1001);
        requestStack.assertLast("Im056;1001");
        service.start(player.player(), 1002);

        handlePacket(new AskQuestList());
        requestStack.assertLast("QL+1001;1;0|1002;0;1");

        // Finished quest clicked in the book : all objectives are shown as done
        handlePacket(new AskQuestStep(1001));
        requestStack.assertLast("QS1001|2001|10010,1;10011,1|||90151;");
    }

    @Test
    void parseStepRequest() throws Exception {
        assertEquals(1001, new AskQuestStep.Parser().parse("1001").questId());
        assertEquals(1001, new AskQuestStep.Parser().parse("1001|+1").questId());
    }

    @Test
    void actionsAndConditions() {
        final Action start = new StartQuest.Factory(service).create(new ResponseAction(1, "QUEST_START", "1001"));
        final Action finish = new FinishQuest.Factory(service).create(new ResponseAction(1, "QUEST_END", "1001"));

        assertTrue(start.check(player));
        assertFalse(finish.check(player));
        assertTrue(condition("QE!1001&QT!1001"));
        assertFalse(condition("QE=1001"));

        start.apply(player);

        assertFalse(start.check(player));
        assertTrue(finish.check(player));
        assertTrue(condition("QE=1001&QT!1001"));

        finish.apply(player);

        assertFalse(start.check(player));
        assertFalse(finish.check(player));
        assertTrue(condition("QT=1001&QE!1001"));

        // Quest not defined : never startable, and conditions are ignored
        assertFalse(new StartQuest(service, 404).check(player));
        assertTrue(condition("QE=404"));
        assertTrue(condition("QT=404"));
    }
}
