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
 * Copyright (c) 2017-2020 Vincent Quatrevieux
 */

package fr.quatrevieux.araknemu.network.game.out.game;

import java.util.Collection;

/**
 * Show a frame of the interactive objects (layer 2) of cells, ex : an opened door
 *
 * https://github.com/Emudofus/Dofus/blob/1.29/dofus/aks/Game.as (onFrameObject2)
 */
public final class ObjectFrame {
    private final Collection<Integer> cells;
    private final int frame;

    public ObjectFrame(Collection<Integer> cells, int frame) {
        this.cells = cells;
        this.frame = frame;
    }

    @Override
    public String toString() {
        final StringBuilder sb = new StringBuilder("GDF");

        for (int cell : cells) {
            sb.append('|').append(cell).append(';').append(frame);
        }

        return sb.toString();
    }
}
