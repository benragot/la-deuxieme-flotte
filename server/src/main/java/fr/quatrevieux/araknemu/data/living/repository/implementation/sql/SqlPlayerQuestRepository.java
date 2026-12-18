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
import fr.quatrevieux.araknemu.data.living.entity.player.PlayerQuest;
import fr.quatrevieux.araknemu.data.living.repository.player.PlayerQuestRepository;
import org.apache.commons.lang3.StringUtils;

import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.Arrays;
import java.util.Collection;
import java.util.LinkedHashSet;
import java.util.Objects;
import java.util.stream.Collectors;

/**
 * SQL implementation of quests of players
 */
final class SqlPlayerQuestRepository implements PlayerQuestRepository {
    private final QueryExecutor executor;
    private final RepositoryUtils<PlayerQuest> utils;

    public SqlPlayerQuestRepository(QueryExecutor executor) {
        this.executor = executor;
        this.utils = new RepositoryUtils<>(this.executor, new Loader());
    }

    @Override
    public void initialize() throws RepositoryException {
        try {
            executor.query(
                "CREATE TABLE PLAYER_QUEST (" +
                    "PLAYER_ID INTEGER," +
                    "QUEST_ID INTEGER," +
                    "FINISHED BOOLEAN," +
                    "STEP_ID INTEGER DEFAULT 0," +
                    "OBJECTIVES VARCHAR(255) DEFAULT ''," +
                    "PRIMARY KEY (PLAYER_ID, QUEST_ID)" +
                ")"
            );
        } catch (SQLException e) {
            throw new RepositoryException(e);
        }
    }

    @Override
    public void destroy() throws RepositoryException {
        try {
            executor.query("DROP TABLE PLAYER_QUEST");
        } catch (SQLException e) {
            throw new RepositoryException(e);
        }
    }

    @Override
    public Collection<PlayerQuest> byPlayer(int playerId) {
        return utils.findAll(
            "SELECT * FROM PLAYER_QUEST WHERE PLAYER_ID = ? ORDER BY QUEST_ID",
            stmt -> stmt.setInt(1, playerId)
        );
    }

    @Override
    public PlayerQuest add(PlayerQuest entity) throws RepositoryException {
        utils.update(
            "REPLACE INTO PLAYER_QUEST (PLAYER_ID, QUEST_ID, FINISHED, STEP_ID, OBJECTIVES) VALUES (?, ?, ?, ?, ?)",
            stmt -> {
                stmt.setInt(1, entity.playerId());
                stmt.setInt(2, entity.questId());
                stmt.setBoolean(3, entity.finished());
                stmt.setInt(4, entity.stepId());
                stmt.setString(5, entity.objectives().stream().map(String::valueOf).collect(Collectors.joining(",")));
            }
        );

        return entity;
    }

    @Override
    public void delete(PlayerQuest entity) throws RepositoryException {
        final int count = utils.update(
            "DELETE FROM PLAYER_QUEST WHERE PLAYER_ID = ? AND QUEST_ID = ?",
            stmt -> {
                stmt.setInt(1, entity.playerId());
                stmt.setInt(2, entity.questId());
            }
        );

        if (count != 1) {
            throw new EntityNotFoundException();
        }
    }

    @Override
    public PlayerQuest get(PlayerQuest entity) throws RepositoryException {
        return utils.findOne(
            "SELECT * FROM PLAYER_QUEST WHERE PLAYER_ID = ? AND QUEST_ID = ?",
            stmt -> {
                stmt.setInt(1, entity.playerId());
                stmt.setInt(2, entity.questId());
            }
        );
    }

    @Override
    public boolean has(PlayerQuest entity) throws RepositoryException {
        return utils.aggregate(
            "SELECT COUNT(*) FROM PLAYER_QUEST WHERE PLAYER_ID = ? AND QUEST_ID = ?",
            stmt -> {
                stmt.setInt(1, entity.playerId());
                stmt.setInt(2, entity.questId());
            }
        ) > 0;
    }

    private static class Loader implements RepositoryUtils.Loader<PlayerQuest> {
        @Override
        public PlayerQuest create(Record record) throws SQLException {
            return new PlayerQuest(
                record.getInt("PLAYER_ID"),
                record.getInt("QUEST_ID"),
                record.getBoolean("FINISHED"),
                record.getInt("STEP_ID"),
                Arrays.stream(StringUtils.split(Objects.toString(record.getNullableString("OBJECTIVES"), ""), ','))
                    .map(Integer::parseInt)
                    .collect(Collectors.toCollection(LinkedHashSet::new))
            );
        }

        @Override
        public PlayerQuest fillKeys(PlayerQuest entity, ResultSet keys) throws SQLException {
            throw new UnsupportedOperationException();
        }
    }
}
