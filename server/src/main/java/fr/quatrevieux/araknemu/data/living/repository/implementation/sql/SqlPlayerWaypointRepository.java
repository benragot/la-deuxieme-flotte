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
import fr.quatrevieux.araknemu.data.living.entity.player.PlayerWaypoint;
import fr.quatrevieux.araknemu.data.living.repository.player.PlayerWaypointRepository;

import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.Collection;

/**
 * SQL implementation of the waypoints discovered by players
 */
final class SqlPlayerWaypointRepository implements PlayerWaypointRepository {
    private final QueryExecutor executor;
    private final RepositoryUtils<PlayerWaypoint> utils;

    public SqlPlayerWaypointRepository(QueryExecutor executor) {
        this.executor = executor;
        this.utils = new RepositoryUtils<>(this.executor, new Loader());
    }

    @Override
    public void initialize() throws RepositoryException {
        try {
            executor.query(
                "CREATE TABLE PLAYER_WAYPOINT (" +
                    "PLAYER_ID INTEGER," +
                    "MAP_ID INTEGER," +
                    "PRIMARY KEY (PLAYER_ID, MAP_ID)" +
                ")"
            );
        } catch (SQLException e) {
            throw new RepositoryException(e);
        }
    }

    @Override
    public void destroy() throws RepositoryException {
        try {
            executor.query("DROP TABLE PLAYER_WAYPOINT");
        } catch (SQLException e) {
            throw new RepositoryException(e);
        }
    }

    @Override
    public PlayerWaypoint add(PlayerWaypoint entity) throws RepositoryException {
        utils.update(
            "REPLACE INTO PLAYER_WAYPOINT (PLAYER_ID, MAP_ID) VALUES (?, ?)",
            stmt -> {
                stmt.setInt(1, entity.playerId());
                stmt.setInt(2, entity.mapId());
            }
        );

        return entity;
    }

    @Override
    public void delete(PlayerWaypoint entity) throws RepositoryException {
        final int count = utils.update(
            "DELETE FROM PLAYER_WAYPOINT WHERE PLAYER_ID = ? AND MAP_ID = ?",
            stmt -> {
                stmt.setInt(1, entity.playerId());
                stmt.setInt(2, entity.mapId());
            }
        );

        if (count != 1) {
            throw new EntityNotFoundException();
        }
    }

    @Override
    public PlayerWaypoint get(PlayerWaypoint entity) throws RepositoryException {
        return utils.findOne(
            "SELECT * FROM PLAYER_WAYPOINT WHERE PLAYER_ID = ? AND MAP_ID = ?",
            stmt -> {
                stmt.setInt(1, entity.playerId());
                stmt.setInt(2, entity.mapId());
            }
        );
    }

    @Override
    public boolean has(PlayerWaypoint entity) throws RepositoryException {
        return utils.aggregate(
            "SELECT COUNT(*) FROM PLAYER_WAYPOINT WHERE PLAYER_ID = ? AND MAP_ID = ?",
            stmt -> {
                stmt.setInt(1, entity.playerId());
                stmt.setInt(2, entity.mapId());
            }
        ) > 0;
    }

    @Override
    public Collection<PlayerWaypoint> byPlayer(int playerId) {
        return utils.findAll(
            "SELECT * FROM PLAYER_WAYPOINT WHERE PLAYER_ID = ?",
            stmt -> stmt.setInt(1, playerId)
        );
    }

    private static final class Loader implements RepositoryUtils.Loader<PlayerWaypoint> {
        @Override
        public PlayerWaypoint create(Record record) throws SQLException {
            return new PlayerWaypoint(record.getInt("PLAYER_ID"), record.getInt("MAP_ID"));
        }

        @Override
        public PlayerWaypoint fillKeys(PlayerWaypoint entity, ResultSet keys) throws SQLException {
            throw new UnsupportedOperationException();
        }
    }
}
