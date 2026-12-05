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

package fr.quatrevieux.araknemu.game.fight.map.util;

import fr.arakne.utils.value.helper.RandomUtil;
import fr.quatrevieux.araknemu.game.fight.map.FightCell;
import fr.quatrevieux.araknemu.game.fight.map.FightMap;
import org.checkerframework.checker.nullness.qual.Nullable;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * Generate placement cells on join fight
 */
public final class PlacementCellsGenerator {
    private final FightMap map;
    private final List<FightCell> available;
    private final RandomUtil random;
    private final Set<FightCell> forbidden;

    private int number = -1;

    /**
     * Construct the generator
     *
     * @param map The fight map
     * @param available List of placement cells
     */
    public PlacementCellsGenerator(FightMap map, List<FightCell> available) {
        this(map, available, Collections.emptyList());
    }

    /**
     * Construct the generator
     *
     * @param map The fight map
     * @param available List of placement cells
     * @param forbidden Cells (start places of the opponent teams) never used when the available cells are exhausted
     */
    public PlacementCellsGenerator(FightMap map, List<FightCell> available, Collection<FightCell> forbidden) {
        this(map, available, new RandomUtil(), forbidden);
    }

    private PlacementCellsGenerator(FightMap map, List<FightCell> available, RandomUtil random, Collection<FightCell> forbidden) {
        this.map = map;
        this.available = available;
        this.random = random;
        this.forbidden = new HashSet<>(forbidden);
    }

    /**
     * Get the next placement cell
     * The next cell is free and walkable cell
     *
     * If there is no more available start place, the free walkable cell of the map, which is not a start place
     * of an opponent team, and the nearest to the start places of the team is taken (deterministic)
     * If there is no more free cell on the map, return null
     */
    public @Nullable FightCell next() {
        if (number >= available.size() - 1) {
            return nearestFreeCell();
        }

        return nextAvailableCell();
    }

    /**
     * Returns the next available start cell
     */
    private @Nullable FightCell nextAvailableCell() {
        final FightCell cell = available.get(++number);

        if (cell.walkable()) {
            return cell;
        }

        return next();
    }

    /**
     * Get the free walkable cell, outside of the opponent start places, nearest to the start places of the team
     */
    private @Nullable FightCell nearestFreeCell() {
        final List<FightCell> candidates = new ArrayList<>();

        for (int i = 0; i < map.size(); ++i) {
            final FightCell cell = map.get(i);

            if (cell.walkable() && !forbidden.contains(cell)) {
                candidates.add(cell);
            }
        }

        if (candidates.isEmpty()) {
            return null;
        }

        // Without start place for the team, any cell is as good as another: keep the first free
        if (available.isEmpty()) {
            return candidates.get(0);
        }

        FightCell best = null;
        int bestDistance = Integer.MAX_VALUE;

        for (FightCell cell : candidates) {
            int distance = Integer.MAX_VALUE;

            for (FightCell start : available) {
                distance = Math.min(distance, start.coordinate().distance(cell));
            }

            if (distance < bestDistance) {
                best = cell;
                bestDistance = distance;
            }
        }

        return best;
    }

    /**
     * Randomize the available cells for the placement
     *
     * @param map The fight map
     * @param available The available cells
     */
    public static PlacementCellsGenerator randomized(FightMap map, List<FightCell> available) {
        return randomized(map, available, Collections.emptyList());
    }

    /**
     * Randomize the available cells for the placement
     *
     * @param map The fight map
     * @param available The available cells
     * @param forbidden Start places of the opponent teams
     */
    public static PlacementCellsGenerator randomized(FightMap map, List<FightCell> available, Collection<FightCell> forbidden) {
        final RandomUtil random = new RandomUtil(); // @todo keep static instance ?

        return new PlacementCellsGenerator(map, random.shuffle(available), random, forbidden);
    }
}
