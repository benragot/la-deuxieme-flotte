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
 * Copyright (c) 2017-2026 Vincent Quatrevieux
 */

package fr.quatrevieux.araknemu.game.exploration.interaction.action.environment;

import fr.arakne.utils.maps.serializer.CellData;
import fr.arakne.utils.maps.serializer.InteractiveObjectData;
import fr.quatrevieux.araknemu.game.GameBaseCase;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.interaction.action.ActionType;
import fr.quatrevieux.araknemu.game.exploration.interaction.action.ExplorationActionRegistry;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.Mockito;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

class InteractWithObjectTest extends GameBaseCase {
    private ExplorationPlayer player;
    private ExplorationActionRegistry registry;
    private String used = "";

    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();

        dataSet.pushMaps().pushSubAreas().pushAreas();
        player = explorationPlayer();
        registry = new ExplorationActionRegistry(new InteractWithObjectFactory(new InteractiveObjectHandler() {
            @Override
            public boolean supports(int object, int skill) {
                return skill == 114;
            }

            @Override
            public void use(ExplorationPlayer player, int cell, int skill) {
                used += cell + ";" + skill;
            }
        }));
    }

    private void use(String... arguments) {
        player.interactions().push(registry.create(player, ActionType.INTERACT, arguments));
    }

    @Test
    void badArguments() {
        assertThrows(IllegalArgumentException.class, () -> use("12"));
        assertThrows(IllegalArgumentException.class, () -> use("-1", "114"));
        assertThrows(IllegalArgumentException.class, () -> use("10000", "114"));
        assertThrows(IllegalArgumentException.class, () -> use("100", "114"));
        assertEquals("", used);
    }

    @Test
    void useObject() {
        final int cell = 100;
        final InteractiveObjectData object = Mockito.mock(InteractiveObjectData.class);
        final CellData data = Mockito.mock(CellData.class);

        Mockito.when(object.interactive()).thenReturn(true);
        Mockito.when(object.number()).thenReturn(7000);
        Mockito.when(data.layer2()).thenReturn(object);

        player.map().template().cells()[cell] = data;

        use("" + cell, "114");
        assertEquals(cell + ";114", used);
        assertThrows(IllegalArgumentException.class, () -> use("" + cell, "115"));
    }
}
