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
 * Copyright (c) 2017-2019 Vincent Quatrevieux
 */

package fr.quatrevieux.araknemu.data.world.repository.implementation.sql;

import fr.quatrevieux.araknemu.core.dbal.executor.ConnectionPoolExecutor;
import fr.quatrevieux.araknemu.game.GameBaseCase;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.Arrays;
import java.util.stream.Collectors;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

class SqlEquipmentDropRepositoryTest extends GameBaseCase {
    private SqlEquipmentDropRepository repository;

    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();

        repository = new SqlEquipmentDropRepository(new ConnectionPoolExecutor(app.database().get("game")));
    }

    @Test
    void missingTableIsEmpty() {
        assertTrue(repository.all().isEmpty());
    }

    @Test
    void addAndAll() {
        repository.initialize();

        assertTrue(repository.all().isEmpty());

        repository.add(39);
        repository.add(2411);

        assertEquals(2, repository.all().size());
        assertTrue(repository.all().contains(39));
        assertTrue(repository.all().contains(2411));

        repository.destroy();
        assertTrue(repository.all().isEmpty());
    }

    @Test
    void byMonster() {
        assertTrue(repository.byMonster().isEmpty()); // missing tables

        repository.initialize();
        repository.addMonster(31, 1);
        repository.addMonster(34, 1);
        repository.addMonster(36, 2);
        repository.addFamilyItem(1, 39);
        repository.addFamilyItem(1, 2411);
        repository.addFamilyItem(2, 40);

        assertEquals(3, repository.byMonster().size());
        assertEquals(Arrays.asList(39, 2411), repository.byMonster().get(31).stream().sorted().collect(Collectors.toList()));
        assertEquals(Arrays.asList(39, 2411), repository.byMonster().get(34).stream().sorted().collect(Collectors.toList()));
        assertEquals(Arrays.asList(40), repository.byMonster().get(36));

        repository.destroy();
    }

    @Test
    void bossesByMap() {
        assertTrue(repository.bossesByMap().isEmpty()); // missing table

        repository.initialize();
        repository.addBoss(2083, 147);
        repository.addBoss(6836, 58);
        repository.addBoss(6836, 430);

        assertEquals(2, repository.bossesByMap().size());
        assertEquals(Arrays.asList(147), repository.bossesByMap().get(2083));
        assertEquals(Arrays.asList(58, 430), repository.bossesByMap().get(6836).stream().sorted().collect(Collectors.toList()));

        repository.destroy();
    }
}
