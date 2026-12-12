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

import org.checkerframework.checker.index.qual.NonNegative;

/**
 * A waypoint (zaap) of the world
 */
public final class Waypoint {
    private final @NonNegative int map;
    private final @NonNegative int objectCell;
    private final @NonNegative int arrivalCell;
    private final int superArea;

    public Waypoint(@NonNegative int map, @NonNegative int objectCell, @NonNegative int arrivalCell, int superArea) {
        this.map = map;
        this.objectCell = objectCell;
        this.arrivalCell = arrivalCell;
        this.superArea = superArea;
    }

    /**
     * The map id
     */
    public @NonNegative int map() {
        return map;
    }

    /**
     * The cell of the zaap object
     */
    public @NonNegative int objectCell() {
        return objectCell;
    }

    /**
     * The cell where the players arrive, and the saved position when saving at this waypoint
     */
    public @NonNegative int arrivalCell() {
        return arrivalCell;
    }

    /**
     * The super area of the map : a player can only travel between waypoints of the same super area
     */
    public int superArea() {
        return superArea;
    }
}
