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


package fr.quatrevieux.araknemu.network.game.out.exchange;

/**
 * Open the craft window of the client, used by the crusher : {@code ECK3|<number of slots>;<skill id>}
 *
 * The client builds the window ({@code Craft}) with a grid of {@code slots} cells for the skill
 */
public final class CraftCreated {
    private final int slots;
    private final int skill;

    public CraftCreated(int slots, int skill) {
        this.slots = slots;
        this.skill = skill;
    }

    @Override
    public String toString() {
        return "ECK3|" + slots + ";" + skill;
    }
}
