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

import fr.quatrevieux.araknemu.core.dbal.executor.QueryExecutor;
import fr.quatrevieux.araknemu.core.dbal.repository.EntityNotFoundException;
import fr.quatrevieux.araknemu.core.dbal.repository.Record;
import fr.quatrevieux.araknemu.core.dbal.repository.RepositoryException;
import fr.quatrevieux.araknemu.core.dbal.repository.RepositoryUtils;
import fr.quatrevieux.araknemu.data.living.entity.player.PlayerFruit;
import fr.quatrevieux.araknemu.data.living.repository.player.PlayerFruitRepository;
import fr.quatrevieux.araknemu.data.transformer.Transformer;
import fr.quatrevieux.araknemu.data.value.ItemTemplateEffectEntry;

import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.List;

/**
 * SQL implementation of the fruit eaten by players
 */
final class SqlPlayerFruitRepository implements PlayerFruitRepository {
    private final QueryExecutor executor;
    private final RepositoryUtils<PlayerFruit> utils;
    private final Transformer<List<ItemTemplateEffectEntry>> effectsTransformer;

    public SqlPlayerFruitRepository(QueryExecutor executor, Transformer<List<ItemTemplateEffectEntry>> effectsTransformer) {
        this.executor = executor;
        this.effectsTransformer = effectsTransformer;
        this.utils = new RepositoryUtils<>(this.executor, new Loader());
    }

    @Override
    public void initialize() throws RepositoryException {
        try {
            executor.query(
                "CREATE TABLE PLAYER_FRUIT (" +
                    "PLAYER_ID INTEGER PRIMARY KEY," +
                    "ITEM_TEMPLATE_ID INTEGER," +
                    "ITEM_EFFECTS TEXT" +
                ")"
            );
        } catch (SQLException e) {
            throw new RepositoryException(e);
        }
    }

    @Override
    public void destroy() throws RepositoryException {
        try {
            executor.query("DROP TABLE PLAYER_FRUIT");
        } catch (SQLException e) {
            throw new RepositoryException(e);
        }
    }

    @Override
    public PlayerFruit add(PlayerFruit entity) throws RepositoryException {
        utils.update(
            "REPLACE INTO PLAYER_FRUIT (PLAYER_ID, ITEM_TEMPLATE_ID, ITEM_EFFECTS) VALUES (?, ?, ?)",
            stmt -> {
                stmt.setInt(1, entity.playerId());
                stmt.setInt(2, entity.itemTemplateId());
                stmt.setString(3, effectsTransformer.serialize(entity.effects()));
            }
        );

        return entity;
    }

    @Override
    public void delete(PlayerFruit entity) throws RepositoryException {
        final int count = utils.update(
            "DELETE FROM PLAYER_FRUIT WHERE PLAYER_ID = ?",
            stmt -> stmt.setInt(1, entity.playerId())
        );

        if (count != 1) {
            throw new EntityNotFoundException();
        }
    }

    @Override
    public PlayerFruit get(PlayerFruit entity) throws RepositoryException {
        return utils.findOne(
            "SELECT * FROM PLAYER_FRUIT WHERE PLAYER_ID = ?",
            stmt -> stmt.setInt(1, entity.playerId())
        );
    }

    @Override
    public boolean has(PlayerFruit entity) throws RepositoryException {
        return utils.aggregate(
            "SELECT COUNT(*) FROM PLAYER_FRUIT WHERE PLAYER_ID = ?",
            stmt -> stmt.setInt(1, entity.playerId())
        ) > 0;
    }

    private class Loader implements RepositoryUtils.Loader<PlayerFruit> {
        @Override
        public PlayerFruit create(Record record) throws SQLException {
            return new PlayerFruit(
                record.getInt("PLAYER_ID"),
                record.getInt("ITEM_TEMPLATE_ID"),
                record.unserialize("ITEM_EFFECTS", effectsTransformer)
            );
        }

        @Override
        public PlayerFruit fillKeys(PlayerFruit entity, ResultSet keys) throws SQLException {
            throw new UnsupportedOperationException();
        }
    }
}
