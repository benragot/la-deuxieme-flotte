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

import fr.quatrevieux.araknemu.game.GameBaseCase;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.item.ItemService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class DialogConditionTest extends GameBaseCase {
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
    void emptyAndUnknownAreTrue() {
        assertTrue(DialogCondition.parse("").test(player));
        assertTrue(DialogCondition.parse("  ").test(player));
        assertTrue(DialogCondition.parse("QE!26").test(player));
        assertTrue(DialogCondition.parse("PO=abc").test(player));
    }

    @Test
    void hasItem() {
        assertFalse(DialogCondition.parse("PO=284").test(player));
        assertTrue(DialogCondition.parse("PO!284").test(player));

        player.inventory().add(service.create(284), 3);

        assertTrue(DialogCondition.parse("PO=284").test(player));
        assertTrue(DialogCondition.parse("PO=284,3").test(player));
        assertFalse(DialogCondition.parse("PO=284,4").test(player));
        assertFalse(DialogCondition.parse("PO!284").test(player));
        assertEquals(3, DialogCondition.count(player.player(), 284));
    }

    @Test
    void quantityOnMultipleEntries() {
        player.inventory().add(service.create(2425), 2);
        player.inventory().add(service.create(2425), 3);

        assertTrue(DialogCondition.parse("PO=2425,5").test(player));
        assertFalse(DialogCondition.parse("PO=2425,6").test(player));
    }

    @Test
    void level() {
        int level = player.player().properties().experience().level();

        assertTrue(DialogCondition.parse("PL>" + (level - 1)).test(player));
        assertFalse(DialogCondition.parse("PL>" + level).test(player));
        assertTrue(DialogCondition.parse("PL<" + (level + 1)).test(player));
        assertTrue(DialogCondition.parse("PL=" + level).test(player));
        assertFalse(DialogCondition.parse("PL!" + level).test(player));
    }

    @Test
    void playerClass() {
        int race = player.player().race().race().ordinal();

        assertTrue(DialogCondition.parse("PG=" + race).test(player));
        assertFalse(DialogCondition.parse("PG=" + (race + 1)).test(player));
        assertTrue(DialogCondition.parse("PG!" + (race + 1)).test(player));
        assertFalse(DialogCondition.parse("PG!" + race).test(player));
        assertTrue(DialogCondition.parse("PG=" + (race + 1) + "|PG=" + race).test(player));
    }

    @Test
    void keysAreCaseSensitive() {
        int race = player.player().race().race().ordinal();

        // "Pg" is the alignment gift (ex. "Pg=10" on alignment costumes) : not handled, so always true
        assertTrue(DialogCondition.parse("Pg=" + (race + 1)).test(player));
        assertTrue(DialogCondition.parse("Pg>" + (race + 1) + ",3").test(player));
    }

    @Test
    void andOr() {
        player.inventory().add(service.create(284), 1);

        assertTrue(DialogCondition.parse("PO=284&PO!2425").test(player));
        assertFalse(DialogCondition.parse("PO=284&PO=2425").test(player));
        assertTrue(DialogCondition.parse("PO=2425|PO=284").test(player));
        assertFalse(DialogCondition.parse("PO=2425|PO=39").test(player));
        assertTrue(DialogCondition.parse("PO=2425&PO=39|PO=284").test(player));
    }
}
