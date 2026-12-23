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
import fr.quatrevieux.araknemu.game.exploration.map.cell.ExplorationMapCell;
import fr.quatrevieux.araknemu.game.exploration.map.cell.trigger.TriggerCell;
import org.checkerframework.checker.nullness.qual.Nullable;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.PriorityQueue;
import java.util.Queue;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ConcurrentMap;
import java.util.function.Predicate;
import java.util.stream.IntStream;

/**
 * Find a way between maps, by foot : only by walking on teleport cells (mod La Deuxième Flotte)
 */
public final class TravelService {
    /** Extra cost of a cell occupied by a creature : crossed only if there is no other way */
    private static final int OCCUPIED_CELL_COST = 100;

    /** Costs of a map change, 1 for a touching outdoor map : go indoor, then jump, only if there is no other way */
    private static final int INDOOR_COST = 1_000;
    private static final int JUMP_COST = 100_000;

    private final ExplorationMapService mapService;

    /** Teleport cells reachable by foot, by start cell : maps never change once loaded */
    private final ConcurrentMap<ExplorationMapCell, List<TriggerCell>> exits = new ConcurrentHashMap<>();

    public TravelService(ExplorationMapService mapService) {
        this.mapService = mapService;
    }

    /**
     * Get the walk to do on the current map, for the way crossing the fewest maps, from touching map to touching map if possible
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
     * Dijkstra on arrival cells : two parts of a same map may not be connected
     */
    private Optional<TriggerCell> firstExit(ExplorationMapCell start, Predicate<ExplorationMap> isTarget) {
        final Map<ExplorationMapCell, Integer> costs = new HashMap<>();
        final Queue<Step> queue = new PriorityQueue<>(Comparator.comparingInt((Step step) -> step.cost));

        queue.add(new Step(start, null, 0));

        while (!queue.isEmpty()) {
            final Step current = queue.remove();

            if (current.first != null && isTarget.test(current.cell.map())) {
                return Optional.of(current.first);
            }

            for (TriggerCell exit : exits.computeIfAbsent(current.cell, this::findExits)) {
                final ExplorationMapCell arrival = arrival(exit);
                final int cost = current.cost + cost(exit.map(), arrival.map());

                if (cost < costs.getOrDefault(arrival, Integer.MAX_VALUE)) {
                    costs.put(arrival, cost);
                    queue.add(new Step(arrival, current.first == null ? exit : current.first, cost));
                }
            }
        }

        return Optional.empty();
    }

    private ExplorationMapCell arrival(TriggerCell exit) {
        return mapService.load(exit.target().map()).get(exit.target().cell());
    }

    private static int cost(ExplorationMap from, ExplorationMap to) {
        if (isJump(from, to)) {
            return JUMP_COST;
        }

        return to.indoor() ? INDOOR_COST : 1;
    }

    /**
     * Check if the maps do not touch each other on the world map (a bridge may be crossed diagonally)
     */
    private static boolean isJump(ExplorationMap from, ExplorationMap to) {
        return Math.abs(from.geolocation().x() - to.geolocation().x()) > 1
            || Math.abs(from.geolocation().y() - to.geolocation().y()) > 1
            || from.subArea().area().superarea() != to.subArea().area().superarea()
        ;
    }

    /**
     * A jump without way back is a teleport, not a passage : many of them are errors in the game data
     */
    private boolean isPassage(TriggerCell exit) {
        final ExplorationMap from = exit.map();
        final ExplorationMap to = arrival(exit).map();

        // A teleport on the same map does not reload it : the client would not ask for the next walk
        if (from.equals(to)) {
            return false;
        }

        return !isJump(from, to) || IntStream.range(0, to.size())
            .mapToObj(to::get)
            .anyMatch(cell -> cell instanceof TriggerCell && ((TriggerCell) cell).target().map() == from.id())
        ;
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
                        } else if (isPassage((TriggerCell) cell)) {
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

    private static final class Step {
        private final ExplorationMapCell cell;
        private final @Nullable TriggerCell first;
        private final int cost;

        private Step(ExplorationMapCell cell, @Nullable TriggerCell first, int cost) {
            this.cell = cell;
            this.first = first;
            this.cost = cost;
        }
    }
}
