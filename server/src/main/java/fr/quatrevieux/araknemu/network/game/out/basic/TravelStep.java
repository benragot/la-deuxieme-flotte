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

package fr.quatrevieux.araknemu.network.game.out.basic;

/**
 * Next walk of a travel, handled by the client mod MOD_TRAVEL (mod La Deuxième Flotte)
 *
 * Format: BaG[path], with the same path as a move action, or BaGK (already arrived), BaGE (no way by foot)
 */
public final class TravelStep {
    public static final TravelStep ARRIVED = new TravelStep("K");
    public static final TravelStep UNREACHABLE = new TravelStep("E");

    private final String path;

    public TravelStep(String path) {
        this.path = path;
    }

    @Override
    public String toString() {
        return "BaG" + path;
    }
}
