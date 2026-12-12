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


package fr.quatrevieux.araknemu.game.exploration.waypoint;

import fr.arakne.utils.maps.constant.CellMovement;
import fr.arakne.utils.maps.serializer.CellData;
import fr.arakne.utils.maps.serializer.InteractiveObjectData;
import fr.arakne.utils.value.Dimensions;
import fr.quatrevieux.araknemu.data.value.Geolocation;
import fr.quatrevieux.araknemu.data.world.entity.environment.MapTemplate;
import org.junit.jupiter.api.Test;
import org.mockito.Mockito;

import java.util.Collections;
import java.util.HashSet;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

class WaypointRegistryTest {
    static final int WIDTH = 15;
    static final int HEIGHT = 17;
    static final int SIZE = 2 * WIDTH * HEIGHT - WIDTH - HEIGHT + 1;

    static CellData cell(CellMovement movement, int object) {
        final CellData data = Mockito.mock(CellData.class);
        final InteractiveObjectData layer2 = Mockito.mock(InteractiveObjectData.class);

        Mockito.when(layer2.interactive()).thenReturn(object != 0);
        Mockito.when(layer2.number()).thenReturn(object);
        Mockito.when(data.active()).thenReturn(true);
        Mockito.when(data.movement()).thenReturn(movement);
        Mockito.when(data.layer2()).thenReturn(layer2);

        return data;
    }

    /**
     * Create a map where all cells are blocked, except the given cells ; the zaap object is on the given cell
     */
    static MapTemplate map(int id, int zaapCell, int zaapObject, int... walkable) {
        final CellData[] cells = new CellData[SIZE];

        for (int i = 0; i < SIZE; ++i) {
            cells[i] = cell(CellMovement.NOT_WALKABLE, 0);
        }

        for (int cell : walkable) {
            cells[cell] = cell(CellMovement.DEFAULT, 0);
        }

        if (zaapCell >= 0) {
            cells[zaapCell] = cell(CellMovement.NOT_WALKABLE_INTERACTIVE, zaapObject);
        }

        return new MapTemplate(id, "date", new Dimensions(WIDTH, HEIGHT), "", cells, new int[0][], new Geolocation(0, 0), 1, false);
    }

    private static int[] range(int from, int to) {
        final int[] cells = new int[to - from + 1];

        for (int i = 0; i < cells.length; ++i) {
            cells[i] = from + i;
        }

        return cells;
    }

    @Test
    void noZaap() {
        assertNull(WaypointRegistry.compute(map(1, -1, 0, range(60, 70)), Collections.emptySet(), 3));
    }

    @Test
    void noWalkableCell() {
        assertThrows(IllegalStateException.class, () -> WaypointRegistry.compute(map(1, 17, 7000), Collections.emptySet(), 3));
    }

    @Test
    void notZaapObject() {
        assertNull(WaypointRegistry.compute(map(1, 17, 1234, range(60, 70)), Collections.emptySet(), 3));
    }

    @Test
    void allZaapObjects() {
        for (int object : new int[] {7000, 7026, 7029, 4287}) {
            final Waypoint waypoint = WaypointRegistry.compute(map(5, 17, object, range(60, 70)), Collections.emptySet(), 3);

            assertNotNull(waypoint, "object " + object);
            assertEquals(5, waypoint.map());
            assertEquals(17, waypoint.objectCell());
            assertEquals(3, waypoint.superArea());
        }
    }

    @Test
    void arrivalIsNearestWalkableCell() {
        final Waypoint waypoint = WaypointRegistry.compute(map(5, 17, 7000, range(60, 70)), Collections.emptySet(), 3);

        assertTrue(waypoint.arrivalCell() >= 60 && waypoint.arrivalCell() <= 70);
        assertEquals(true, waypoint.arrivalCell() != 17);
    }

    @Test
    void arrivalSkipsTriggers() {
        final int nearest = WaypointRegistry.compute(map(5, 17, 7000, range(60, 70)), Collections.emptySet(), 3).arrivalCell();
        final Set<Integer> triggers = new HashSet<>();
        triggers.add(nearest);

        final int arrival = WaypointRegistry.compute(map(5, 17, 7000, range(60, 70)), triggers, 3).arrivalCell();

        assertTrue(arrival != nearest);
        assertTrue(arrival >= 60 && arrival <= 70);
    }

    @Test
    void arrivalIsNotInIsolatedPocket() {
        // Cell 2 is walkable and next to the zaap (17), but surrounded by blocked cells : it is an isolated pocket
        final int[] walkable = range(60, 70);
        final int[] cells = new int[walkable.length + 1];
        System.arraycopy(walkable, 0, cells, 0, walkable.length);
        cells[walkable.length] = 2;

        final Waypoint waypoint = WaypointRegistry.compute(map(5, 17, 7000, cells), Collections.emptySet(), 3);

        assertTrue(waypoint.arrivalCell() >= 60 && waypoint.arrivalCell() <= 70, "arrival " + waypoint.arrivalCell());
    }

    @Test
    void triggersGroupedByMap() {
        final java.util.Map<Integer, Set<Integer>> cells = WaypointRegistry.triggerCells(java.util.Arrays.asList(
            new fr.quatrevieux.araknemu.data.world.entity.environment.MapTrigger(1, 10, 0, "", ""),
            new fr.quatrevieux.araknemu.data.world.entity.environment.MapTrigger(1, 11, 0, "", ""),
            new fr.quatrevieux.araknemu.data.world.entity.environment.MapTrigger(2, 12, 0, "", "")
        ));

        assertEquals(new HashSet<>(java.util.Arrays.asList(10, 11)), cells.get(1));
        assertEquals(Collections.singleton(12), cells.get(2));
    }
}
