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

import fr.quatrevieux.araknemu.core.network.exception.ErrorPacket;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.waypoint.WaypointInteraction;
import fr.quatrevieux.araknemu.game.handler.AbstractExploringPacketHandler;
import fr.quatrevieux.araknemu.network.game.GameSession;
import fr.quatrevieux.araknemu.network.game.in.waypoint.WaypointUse;
import fr.quatrevieux.araknemu.network.game.out.waypoint.WaypointUseError;

/**
 * Travel to a waypoint from the opened waypoint list
 */
public final class UseWaypoint extends AbstractExploringPacketHandler<WaypointUse> {
    @Override
    public void handle(GameSession session, ExplorationPlayer exploration, WaypointUse packet) throws Exception {
        try {
            exploration.interactions().get(WaypointInteraction.class).use(packet.map());
        } catch (IllegalArgumentException e) {
            throw new ErrorPacket(new WaypointUseError(), e);
        }
    }

    @Override
    public Class<WaypointUse> packet() {
        return WaypointUse.class;
    }
}
