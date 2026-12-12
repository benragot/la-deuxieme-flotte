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


package fr.quatrevieux.araknemu.network.game.out.waypoint;

import fr.quatrevieux.araknemu.game.exploration.waypoint.Waypoint;

import java.util.Collection;

/**
 * Open the waypoint (zaap) list : {@code WC<saved map>|<map>;<cost>|...}
 *
 * The cost is always 0 (free travel)
 *
 * https://github.com/Emudofus/Dofus/blob/1.29/dofus/aks/Waypoints.as
 */
public final class WaypointList {
    private final int savedMap;
    private final Collection<Waypoint> waypoints;

    public WaypointList(int savedMap, Collection<Waypoint> waypoints) {
        this.savedMap = savedMap;
        this.waypoints = waypoints;
    }

    @Override
    public String toString() {
        final StringBuilder sb = new StringBuilder("WC").append(savedMap);

        for (Waypoint waypoint : waypoints) {
            sb.append('|').append(waypoint.map()).append(";0");
        }

        return sb.toString();
    }
}
