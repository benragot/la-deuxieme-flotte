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


package fr.quatrevieux.araknemu.data.living.entity.player;

/**
 * A waypoint (zaap) discovered by a player (mod TemporiX)
 */
public final class PlayerWaypoint {
    private final int playerId;
    private final int mapId;

    public PlayerWaypoint(int playerId, int mapId) {
        this.playerId = playerId;
        this.mapId = mapId;
    }

    public int playerId() {
        return playerId;
    }

    /**
     * The map of the discovered waypoint
     */
    public int mapId() {
        return mapId;
    }
}
