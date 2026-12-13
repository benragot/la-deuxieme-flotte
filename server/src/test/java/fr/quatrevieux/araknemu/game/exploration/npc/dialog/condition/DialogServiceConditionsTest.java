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
 * Copyright (c) 2026 La Deuxième Flotte
 */

package fr.quatrevieux.araknemu.game.exploration.npc.dialog.condition;

import fr.quatrevieux.araknemu.data.world.entity.environment.npc.Question;
import fr.quatrevieux.araknemu.data.world.entity.environment.npc.ResponseAction;
import fr.quatrevieux.araknemu.data.world.repository.environment.npc.QuestionRepository;
import fr.quatrevieux.araknemu.data.world.repository.environment.npc.ResponseActionRepository;
import fr.quatrevieux.araknemu.game.GameBaseCase;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.DialogService;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.NpcQuestion;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.ActionFactory;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.parameter.ParametersResolver;
import fr.quatrevieux.araknemu.game.item.ItemService;
import org.apache.logging.log4j.LogManager;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class DialogServiceConditionsTest extends GameBaseCase {
    private ExplorationPlayer player;

    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();

        dataSet.pushItemTemplates().pushItemSets();
        dataSet.pushQuestion(new Question(90150, new int[] {90150}, new String[0], "PO!284"));
        dataSet.pushResponseAction(new ResponseAction(90150, "LEAVE", ""));
        player = explorationPlayer();
    }

    private DialogService service(boolean enabled) throws Exception {
        return new DialogService(
            container.get(QuestionRepository.class),
            container.get(ResponseActionRepository.class),
            new ActionFactory[0],
            container.get(ParametersResolver.class),
            LogManager.getLogger(),
            enabled,
            null
        );
    }

    @Test
    void disabledIgnoresConditions() throws Exception {
        player.inventory().add(container.get(ItemService.class).create(284));
        NpcQuestion question = service(false).byIds(new int[] {90150}).iterator().next();

        assertTrue(question.check(player));
    }

    @Test
    void enabledEvaluatesConditions() throws Exception {
        NpcQuestion question = service(true).byIds(new int[] {90150}).iterator().next();

        assertTrue(question.check(player));

        player.inventory().add(container.get(ItemService.class).create(284));

        assertFalse(question.check(player));
    }
}
