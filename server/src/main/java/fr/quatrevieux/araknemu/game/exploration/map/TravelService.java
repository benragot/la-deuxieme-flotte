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

package fr.quatrevieux.araknemu.game.exploration.map;

import fr.arakne.utils.maps.constant.Direction;
import fr.arakne.utils.maps.path.Decoder;
import fr.arakne.utils.maps.path.Path;
import fr.quatrevieux.araknemu.data.value.Position;
import fr.quatrevieux.araknemu.game.exploration.map.cell.ExplorationMapCell;
import fr.quatrevieux.araknemu.game.exploration.map.cell.trigger.TriggerCell;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Queue;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ConcurrentMap;
import java.util.function.Predicate;

/**
 * Find a way between maps, by foot : only by walking on teleport cells (mod La Deuxième Flotte)
 */
public final class TravelService {
    /** Extra cost of a cell occupied by a creature : crossed only if there is no other way */
    private static final int OCCUPIED_CELL_COST = 100;

    private final ExplorationMapService mapService;

    /** Teleport cells reachable by foot, by start cell : maps never change once loaded */
    private final ConcurrentMap<ExplorationMapCell, List<TriggerCell>> exits = new ConcurrentHashMap<>();

    public TravelService(ExplorationMapService mapService) {
        this.mapService = mapService;
    }

    /**
     * Get the walk to do on the current map, for the way crossing the fewest maps
     *
     * @param start The current cell
     * @param isTarget Check if the map is the destination
     *
     * @return The path to the next teleport cell, or empty if the destination cannot be reached by foot
     */
    public Optional<Path<ExplorationMapCell>> nextPath(ExplorationMapCell start, Predicate<ExplorationMap> isTarget) {
        return firstExit(start, isTarget).map(exit -> path(start, exit));
    }

    /**
     * Breadth-first search on arrival cells : two parts of a same map may not be connected
     */
    private Optional<TriggerCell> firstExit(ExplorationMapCell start, Predicate<ExplorationMap> isTarget) {
        final Map<ExplorationMapCell, TriggerCell> firstExits = new HashMap<>();
        final Queue<ExplorationMapCell> queue = new ArrayDeque<>();

        queue.add(start);

        while (!queue.isEmpty()) {
            final ExplorationMapCell current = queue.remove();

            for (TriggerCell exit : exits.computeIfAbsent(current, this::findExits)) {
                final Position target = exit.target();
                final ExplorationMap map = mapService.load(target.map());
                final ExplorationMapCell arrival = map.get(target.cell());
                final TriggerCell first = firstExits.getOrDefault(current, exit);

                if (isTarget.test(map)) {
                    return Optional.of(first);
                }

                if (firstExits.putIfAbsent(arrival, first) == null) {
                    queue.add(arrival);
                }
            }
        }

        return Optional.empty();
    }

    private List<TriggerCell> findExits(ExplorationMapCell start) {
        final Decoder<ExplorationMapCell> decoder = new Decoder<>(start.map());
        final List<TriggerCell> found = new ArrayList<>();
        final Set<ExplorationMapCell> visited = new HashSet<>();
        final Queue<ExplorationMapCell> queue = new ArrayDeque<>();

        visited.add(start);
        queue.add(start);

        while (!queue.isEmpty()) {
            final ExplorationMapCell current = queue.remove();

            for (Direction direction : Direction.values()) {
                decoder.nextCellByDirection(current, direction)
                    .filter(ExplorationMapCell::walkable)
                    .filter(visited::add)
                    .ifPresent(cell -> {
                        if (!(cell instanceof TriggerCell)) {
                            queue.add(cell);
                        } else if (((TriggerCell) cell).target().map() != start.map().id()) {
                            // A teleport on the same map does not reload it : the client would not ask for the next walk
                            found.add((TriggerCell) cell);
                        }
                    })
                ;
            }
        }

        return found;
    }

    private Path<ExplorationMapCell> path(ExplorationMapCell start, TriggerCell exit) {
        return new Decoder<>(start.map()).pathfinder()
            .directions(Direction.values())
            .walkablePredicate(cell -> cell.equals(exit) || (cell.walkable() && !(cell instanceof TriggerCell)))
            .cellWeightFunction(cell -> cell.free() ? 1 : OCCUPIED_CELL_COST)
            .findPath(start, exit)
        ;
    }
}
