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


package fr.quatrevieux.araknemu.network.game.in.waypoint;

import fr.quatrevieux.araknemu.game.exploration.waypoint.Waypoint;
import fr.quatrevieux.araknemu.network.game.out.waypoint.WaypointLeaved;
import fr.quatrevieux.araknemu.network.game.out.waypoint.WaypointList;
import fr.quatrevieux.araknemu.network.game.out.waypoint.WaypointUseError;
import org.junit.jupiter.api.Test;

import java.util.Arrays;
import java.util.Collections;

import static org.junit.jupiter.api.Assertions.assertEquals;

class WaypointPacketsTest {
    @Test
    void parseUse() {
        assertEquals(10300, new WaypointUse.Parser().parse("10300").map());
        assertEquals("WU", new WaypointUse.Parser().code());
    }

    @Test
    void parseLeave() {
        assertEquals("WV", new WaypointLeave.Parser().code());
        new WaypointLeave.Parser().parse("");
    }

    @Test
    void outPackets() {
        assertEquals("WV", new WaypointLeaved().toString());
        assertEquals("WUE", new WaypointUseError().toString());
        assertEquals("WC10300", new WaypointList(10300, Collections.emptyList()).toString());
        assertEquals("WC10300|10300;0|10340;0", new WaypointList(10300, Arrays.asList(
            new Waypoint(10300, 1, 2, 3),
            new Waypoint(10340, 1, 2, 3)
        )).toString());
    }
}
