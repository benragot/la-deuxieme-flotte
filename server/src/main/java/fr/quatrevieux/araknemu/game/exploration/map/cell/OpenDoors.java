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

package fr.quatrevieux.araknemu.game.exploration.map.cell;

import fr.arakne.utils.maps.constant.CellMovement;
import fr.arakne.utils.maps.serializer.CellData;
import fr.arakne.utils.maps.serializer.CellLayerData;
import fr.arakne.utils.maps.serializer.GroundCellData;
import fr.arakne.utils.maps.serializer.InteractiveObjectData;
import fr.quatrevieux.araknemu.game.exploration.map.ExplorationMap;
import fr.quatrevieux.araknemu.network.game.out.game.ObjectFrame;
import fr.quatrevieux.araknemu.network.game.out.game.UpdateCells;

import java.util.Collection;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * Doors kept open on exploration maps (mod La Deuxième Flotte, config exploration.openDoors)
 *
 * In 1.29, players standing on plates open these doors for a few seconds : here they are always open,
 * walkable for the server (this loader) and for the client (packets sent when the map is loaded).
 * Fights are not changed : the client restores the cells when a fight starts (backup flag of UpdateCells).
 */
public final class OpenDoors implements CellLoader {
    /** Frame 3 of the 4 frames door clips (o*.swf 6550 to 6580) : opened */
    private static final int OPENED_FRAME = 3;

    private final Map<Integer, List<Integer>> cells;

    public OpenDoors(Map<Integer, List<Integer>> cells) {
        this.cells = cells;
    }

    @Override
    public Collection<ExplorationMapCell> load(ExplorationMap map, CellData[] data) {
        return cells(map).stream()
            .filter(id -> id >= 0 && id < data.length)
            .map(id -> new BasicCell(id, new Opened(data[id]), map))
            .collect(Collectors.toList())
        ;
    }

    /**
     * Packets which open the doors of the map on the client side (none if the map has no open door)
     */
    public Object[] packets(ExplorationMap map) {
        final List<Integer> doors = cells(map);

        if (doors.isEmpty()) {
            return new Object[0];
        }

        return new Object[] {
            new UpdateCells(doors.stream()
                .map(id -> UpdateCells.Data.fromProperties(id, true, UpdateCells.MOVEMENT.set(CellMovement.DEFAULT)))
                .toArray(UpdateCells.Data[]::new)
            ),
            new ObjectFrame(doors, OPENED_FRAME),
        };
    }

    private List<Integer> cells(ExplorationMap map) {
        return cells.getOrDefault(map.id(), Collections.emptyList());
    }

    /**
     * Same cell, but always walkable
     */
    private static final class Opened implements CellData {
        private final CellData cell;

        private Opened(CellData cell) {
            this.cell = cell;
        }

        @Override
        public boolean lineOfSight() {
            return cell.lineOfSight();
        }

        @Override
        public CellMovement movement() {
            return CellMovement.DEFAULT;
        }

        @Override
        public boolean active() {
            return true;
        }

        @Override
        public GroundCellData ground() {
            return cell.ground();
        }

        @Override
        public CellLayerData layer1() {
            return cell.layer1();
        }

        @Override
        public InteractiveObjectData layer2() {
            return cell.layer2();
        }
    }
}
