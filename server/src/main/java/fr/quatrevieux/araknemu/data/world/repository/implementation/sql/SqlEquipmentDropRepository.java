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

import fr.quatrevieux.araknemu.core.dbal.executor.QueryExecutor;
import fr.quatrevieux.araknemu.core.dbal.repository.Record;
import fr.quatrevieux.araknemu.core.dbal.repository.RepositoryException;
import fr.quatrevieux.araknemu.core.dbal.repository.RepositoryUtils;
import fr.quatrevieux.araknemu.data.world.repository.item.EquipmentDropRepository;

import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.Collection;

/**
 * SQL implementation of {@link EquipmentDropRepository}
 */
final class SqlEquipmentDropRepository implements EquipmentDropRepository {
    private final QueryExecutor executor;
    private final RepositoryUtils<Integer> utils;

    public SqlEquipmentDropRepository(QueryExecutor executor) {
        this.executor = executor;
        this.utils = new RepositoryUtils<>(executor, new Loader());
    }

    @Override
    public void initialize() {
        try {
            executor.query("CREATE TABLE EQUIPMENT_DROP (ITEM_TEMPLATE_ID INTEGER PRIMARY KEY)");
        } catch (SQLException e) {
            throw new RepositoryException(e);
        }
    }

    @Override
    public void destroy() {
        try {
            executor.query("DROP TABLE EQUIPMENT_DROP");
        } catch (SQLException e) {
            throw new RepositoryException(e);
        }
    }

    @Override
    public void add(int itemTemplateId) {
        utils.update("INSERT INTO EQUIPMENT_DROP (ITEM_TEMPLATE_ID) VALUES (?)", stmt -> stmt.setInt(1, itemTemplateId));
    }

    @Override
    public Collection<Integer> all() {
        try {
            return utils.findAll("SELECT ITEM_TEMPLATE_ID FROM EQUIPMENT_DROP");
        } catch (RepositoryException e) {
            // Missing table : disabled pool
            return new ArrayList<>();
        }
    }

    private static class Loader implements RepositoryUtils.Loader<Integer> {
        @Override
        public Integer create(Record record) throws SQLException {
            return record.getInt("ITEM_TEMPLATE_ID");
        }

        @Override
        public Integer fillKeys(Integer entity, ResultSet keys) {
            throw new RepositoryException("Read-only entity");
        }
    }
}
