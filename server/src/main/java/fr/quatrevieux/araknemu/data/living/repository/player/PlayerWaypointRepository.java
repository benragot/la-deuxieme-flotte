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


package fr.quatrevieux.araknemu.data.living.repository.player;

import fr.quatrevieux.araknemu.core.dbal.repository.MutableRepository;
import fr.quatrevieux.araknemu.data.living.entity.player.PlayerWaypoint;

import java.util.Collection;

/**
 * Repository for the waypoints (zaaps) discovered by players
 *
 * The entity key is (player id, map id) : use it as criteria for get / has / delete.
 * Adding an already known waypoint is a no-op.
 */
public interface PlayerWaypointRepository extends MutableRepository<PlayerWaypoint> {
    /**
     * Get all the waypoints discovered by a player
     */
    public Collection<PlayerWaypoint> byPlayer(int playerId);
}
