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


package fr.quatrevieux.araknemu.game.handler.waypoint;

import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.waypoint.WaypointInteraction;
import fr.quatrevieux.araknemu.game.handler.AbstractExploringPacketHandler;
import fr.quatrevieux.araknemu.network.game.GameSession;
import fr.quatrevieux.araknemu.network.game.in.waypoint.WaypointLeave;

/**
 * Close the waypoint list
 */
public final class LeaveWaypoint extends AbstractExploringPacketHandler<WaypointLeave> {
    @Override
    public void handle(GameSession session, ExplorationPlayer exploration, WaypointLeave packet) {
        try {
            exploration.interactions().get(WaypointInteraction.class).stop();
        } catch (IllegalArgumentException e) {
            // No waypoint list opened : nothing to close
        }
    }

    @Override
    public Class<WaypointLeave> packet() {
        return WaypointLeave.class;
    }
}
