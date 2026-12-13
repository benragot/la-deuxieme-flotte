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

package fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.reward;

import fr.quatrevieux.araknemu.data.value.Position;
import fr.quatrevieux.araknemu.data.world.entity.environment.npc.ResponseAction;
import fr.quatrevieux.araknemu.game.GameBaseCase;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.Action;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.condition.DialogCondition;
import fr.quatrevieux.araknemu.game.item.ItemService;
import fr.quatrevieux.araknemu.game.player.inventory.InventoryEntry;
import fr.quatrevieux.araknemu.network.game.out.info.Information;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class RewardActionsTest extends GameBaseCase {
    private ExplorationPlayer player;
    private ItemService service;

    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();

        dataSet.pushItemTemplates().pushItemSets();
        service = container.get(ItemService.class);
        player = explorationPlayer();
    }

    @Test
    void addObjects() {
        Action action = new AddObjects.Factory(service).create(new ResponseAction(1, "ADD_OBJECTS", "284,3;2425"));

        assertTrue(action.check(player));
        requestStack.clear();
        action.apply(player);

        assertEquals(3, DialogCondition.count(player.player(), 284));
        assertEquals(1, DialogCondition.count(player.player(), 2425));
        requestStack.assertOne(new Information(21, 3, 284));
    }

    @Test
    void removeObjects() {
        Action action = new RemoveObjects.Factory().create(new ResponseAction(1, "REM_OBJECTS", "284,3;2425,1"));

        InventoryEntry salt = player.inventory().add(service.create(284), 2);
        assertFalse(action.check(player));

        player.inventory().add(service.create(284), 2);
        assertFalse(action.check(player));

        InventoryEntry amulet = player.inventory().add(service.create(2425), 1);
        assertTrue(action.check(player));

        action.apply(player);

        assertEquals(1, DialogCondition.count(player.player(), 284));
        assertEquals(0, DialogCondition.count(player.player(), 2425));
        assertEquals(0, amulet.quantity());
    }

    @Test
    void addExperience() {
        long before = player.player().properties().experience().current();

        Action action = new AddExperience.Factory(1.0).create(new ResponseAction(1, "ADD_XP", "1200"));
        assertTrue(action.check(player));
        action.apply(player);

        assertEquals(before + 1200, player.player().properties().experience().current());
    }

    @Test
    void addExperienceWithQuestRate() {
        long before = player.player().properties().experience().current();

        Action action = new AddExperience.Factory(50.0).create(new ResponseAction(1, "ADD_XP", "1200"));
        action.apply(player);

        assertEquals(before + 60000, player.player().properties().experience().current());
        requestStack.assertLast(new Information(8, 60000L));
    }

    @Test
    void addKamas() {
        long before = player.inventory().kamas();

        new AddKamas.Factory().create(new ResponseAction(1, "ADD_KAMAS", "320")).apply(player);

        assertEquals(before + 320, player.inventory().kamas());
    }

    @Test
    void savePosition() {
        Action action = new SavePosition.Factory().create(new ResponseAction(1, "SAVE_POS", "10175,239"));

        assertTrue(action.check(player));
        action.apply(player);

        assertEquals(new Position(10175, 239), player.player().savedPosition());
    }
}
