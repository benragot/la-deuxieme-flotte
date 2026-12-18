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

package fr.quatrevieux.araknemu.game.exploration.map.cell;

import fr.quatrevieux.araknemu.data.world.entity.environment.MapTrigger;
import fr.quatrevieux.araknemu.data.world.repository.environment.MapTemplateRepository;
import fr.quatrevieux.araknemu.game.GameBaseCase;
import fr.quatrevieux.araknemu.game.GameConfiguration;
import fr.quatrevieux.araknemu.game.exploration.map.ExplorationMap;
import fr.quatrevieux.araknemu.game.exploration.map.ExplorationMapService;
import fr.quatrevieux.araknemu.game.exploration.map.cell.trigger.TriggerCell;
import fr.quatrevieux.araknemu.game.exploration.map.cell.trigger.TriggerLoader;
import fr.quatrevieux.araknemu.game.exploration.map.cell.trigger.MapTriggerService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertTrue;

class OpenDoorsTest extends GameBaseCase {
    private MapTemplateRepository repository;

    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();

        dataSet.pushMaps().pushSubAreas().pushAreas();
        repository = container.get(MapTemplateRepository.class);
    }

    @Test
    void defaultConfigOpensNothing() {
        assertTrue(container.get(GameConfiguration.class).openDoors().isEmpty());
        assertFalse(container.get(ExplorationMapService.class).load(10340).get(0).walkable());
    }

    @Test
    void closedCellBecomesWalkable() {
        ExplorationMap map = new ExplorationMap(
            repository.get(10340),
            new OpenDoors(Collections.singletonMap(10340, Arrays.asList(0, 9999))),
            container.get(ExplorationMapService.class).load(10340).subArea()
        );

        assertTrue(map.get(0).walkable());
        assertTrue(map.get(0).free());
        assertFalse(map.get(1).walkable());
        assertEquals(0, new OpenDoors(Collections.emptyMap()).packets(map).length);
        assertEquals("GDF|0;3|9999;3", new OpenDoors(Collections.singletonMap(10340, Arrays.asList(0, 9999))).packets(map)[1].toString());
    }

    @Test
    void triggerOnOpenDoorStaysTrigger() throws Exception {
        dataSet.pushTrigger(new MapTrigger(10340, 0, 0, "10300,321", "-1"));
        OpenDoors doors = new OpenDoors(Collections.singletonMap(10340, Arrays.asList(0)));

        ExplorationMap map = new ExplorationMap(
            repository.get(10340),
            new CellLoaderAggregate(new CellLoader[] {new TriggerLoader(container.get(MapTriggerService.class)), doors}),
            container.get(ExplorationMapService.class).load(10340).subArea()
        );

        assertInstanceOf(TriggerCell.class, map.get(0));
    }

    @Test
    void parseConfig() {
        setConfigValue("exploration.openDoors", " 10352:98 | 10700:328,271 ");
        Map<Integer, List<Integer>> doors = container.get(GameConfiguration.class).openDoors();

        assertEquals(Arrays.asList(98), doors.get(10352));
        assertEquals(Arrays.asList(328, 271), doors.get(10700));

        setConfigValue("exploration.openDoors", " ");
        assertTrue(container.get(GameConfiguration.class).openDoors().isEmpty());
    }
}
