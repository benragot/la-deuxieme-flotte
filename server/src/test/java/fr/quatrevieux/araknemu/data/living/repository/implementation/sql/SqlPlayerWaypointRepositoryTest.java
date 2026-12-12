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


package fr.quatrevieux.araknemu.data.living.repository.implementation.sql;

import fr.quatrevieux.araknemu.core.dbal.repository.EntityNotFoundException;
import fr.quatrevieux.araknemu.data.living.entity.player.PlayerWaypoint;
import fr.quatrevieux.araknemu.data.living.repository.player.PlayerWaypointRepository;
import fr.quatrevieux.araknemu.game.GameBaseCase;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

class SqlPlayerWaypointRepositoryTest extends GameBaseCase {
    private PlayerWaypointRepository repository;

    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();

        dataSet.use(PlayerWaypoint.class);
        repository = container.get(PlayerWaypointRepository.class);
    }

    @Test
    void addGetHasDelete() {
        assertFalse(repository.has(new PlayerWaypoint(5, 10300)));
        assertThrows(EntityNotFoundException.class, () -> repository.get(new PlayerWaypoint(5, 10300)));

        repository.add(new PlayerWaypoint(5, 10300));
        repository.add(new PlayerWaypoint(5, 10300)); // already known : no-op

        assertTrue(repository.has(new PlayerWaypoint(5, 10300)));
        assertEquals(10300, repository.get(new PlayerWaypoint(5, 10300)).mapId());
        assertFalse(repository.has(new PlayerWaypoint(6, 10300)));
        assertFalse(repository.has(new PlayerWaypoint(5, 10340)));

        repository.delete(new PlayerWaypoint(5, 10300));
        assertFalse(repository.has(new PlayerWaypoint(5, 10300)));
        assertThrows(EntityNotFoundException.class, () -> repository.delete(new PlayerWaypoint(5, 10300)));
    }

    @Test
    void byPlayer() {
        repository.add(new PlayerWaypoint(5, 10300));
        repository.add(new PlayerWaypoint(5, 10340));
        repository.add(new PlayerWaypoint(6, 10540));

        assertEquals(2, repository.byPlayer(5).size());
        assertEquals(1, repository.byPlayer(6).size());
        assertEquals(0, repository.byPlayer(7).size());
    }
}
