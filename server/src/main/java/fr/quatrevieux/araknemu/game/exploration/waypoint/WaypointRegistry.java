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

import fr.arakne.utils.maps.AbstractCellDataAdapter;
import fr.arakne.utils.maps.DofusMap;
import fr.arakne.utils.maps.constant.Direction;
import fr.arakne.utils.maps.path.Decoder;
import fr.arakne.utils.maps.serializer.CellData;
import fr.arakne.utils.maps.serializer.InteractiveObjectData;
import fr.arakne.utils.value.Dimensions;
import fr.quatrevieux.araknemu.data.world.entity.environment.MapTemplate;
import fr.quatrevieux.araknemu.data.world.entity.environment.MapTrigger;
import org.checkerframework.checker.nullness.qual.Nullable;

import java.util.ArrayDeque;
import java.util.Collection;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Optional;
import java.util.Queue;
import java.util.Set;

/**
 * Compute the waypoints of the world from the map templates
 *
 * A map has a waypoint when one of its interactive objects is a zaap. The arrival cell is the nearest walkable cell
 * which is not a map trigger, and is connected to the biggest walkable area of the map (not an isolated pocket).
 */
final class WaypointRegistry {
    /** Graphic ids of the zaap objects */
    static final Set<Integer> OBJECTS = Collections.unmodifiableSet(new HashSet<>(java.util.Arrays.asList(7000, 7026, 7029, 4287)));

    private WaypointRegistry() {}

    /**
     * Compute the waypoint of a map
     *
     * @param template The map
     * @param triggerCells Cells which have a trigger on the map
     * @param superArea The map super area
     *
     * @return The waypoint, or null if there is no zaap on the map
     */
    static @Nullable Waypoint compute(MapTemplate template, Set<Integer> triggerCells, int superArea) {
        final CellData[] cells = template.cells();
        int zaapCell = -1;

        for (int i = 0; i < cells.length; ++i) {
            final InteractiveObjectData object = cells[i].layer2();

            if (object.interactive() && OBJECTS.contains(object.number())) {
                zaapCell = i;
                break;
            }
        }

        if (zaapCell == -1) {
            return null;
        }

        final int arrival = arrivalCell(template, zaapCell, triggerCells);

        return new Waypoint(template.id(), zaapCell, arrival, superArea);
    }

    /**
     * Group the triggers by map
     */
    static Map<Integer, Set<Integer>> triggerCells(Collection<MapTrigger> triggers) {
        final Map<Integer, Set<Integer>> cells = new HashMap<>();

        for (MapTrigger trigger : triggers) {
            cells.computeIfAbsent(trigger.map(), id -> new HashSet<>()).add(trigger.cell());
        }

        return cells;
    }

    private static int arrivalCell(MapTemplate template, int zaapCell, Set<Integer> triggerCells) {
        final TemplateMap map = new TemplateMap(template);
        final Decoder<TemplateCell> decoder = new Decoder<>(map);
        final int size = map.size();

        // Label the connected areas of walkable cells (without triggers)
        final int[] area = new int[size];
        int areaCount = 0;
        int biggestArea = 0;
        int biggestSize = 0;

        for (int start = 0; start < size; ++start) {
            if (area[start] != 0 || !usable(map, start, triggerCells)) {
                continue;
            }

            ++areaCount;
            int count = 0;
            final Queue<Integer> queue = new ArrayDeque<>();

            queue.add(start);
            area[start] = areaCount;

            while (!queue.isEmpty()) {
                final int current = queue.poll();
                ++count;

                for (Direction direction : Direction.values()) {
                    final Optional<TemplateCell> next = decoder.nextCellByDirection(map.get(current), direction);

                    if (next.isPresent() && area[next.get().id()] == 0 && usable(map, next.get().id(), triggerCells)) {
                        area[next.get().id()] = areaCount;
                        queue.add(next.get().id());
                    }
                }
            }

            if (count > biggestSize) {
                biggestSize = count;
                biggestArea = areaCount;
            }
        }

        if (areaCount == 0) {
            throw new IllegalStateException("No walkable cell found on map " + template.id());
        }

        // Nearest cell of the biggest area
        final TemplateCell zaap = map.get(zaapCell);
        int best = -1;
        int bestDistance = Integer.MAX_VALUE;

        for (int cell = 0; cell < size; ++cell) {
            if (area[cell] != biggestArea) {
                continue;
            }

            final int distance = zaap.coordinate().distance(map.get(cell));

            if (distance < bestDistance) {
                best = cell;
                bestDistance = distance;
            }
        }

        if (best == -1) {
            throw new IllegalStateException("No walkable cell found around the zaap of map " + template.id());
        }

        return best;
    }

    private static boolean usable(TemplateMap map, int cell, Set<Integer> triggerCells) {
        return map.get(cell).walkable() && !triggerCells.contains(cell);
    }

    private static final class TemplateMap implements DofusMap<TemplateCell> {
        private final MapTemplate template;
        private final TemplateCell[] cells;

        private TemplateMap(MapTemplate template) {
            this.template = template;
            this.cells = new TemplateCell[template.cells().length];
        }

        @Override
        public int size() {
            return cells.length;
        }

        @Override
        public TemplateCell get(int id) {
            if (cells[id] == null) {
                cells[id] = new TemplateCell(this, template.cells()[id], id);
            }

            return cells[id];
        }

        @Override
        public Dimensions dimensions() {
            return template.dimensions();
        }
    }

    private static final class TemplateCell extends AbstractCellDataAdapter<TemplateMap, TemplateCell> {
        private TemplateCell(TemplateMap map, CellData data, int id) {
            super(map, data, id);
        }
    }
}
