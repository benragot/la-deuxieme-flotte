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

package fr.quatrevieux.araknemu.data.world.repository.implementation.sql;

import fr.quatrevieux.araknemu.core.dbal.executor.QueryExecutor;
import fr.quatrevieux.araknemu.core.dbal.repository.Record;
import fr.quatrevieux.araknemu.core.dbal.repository.RepositoryException;
import fr.quatrevieux.araknemu.core.dbal.repository.RepositoryUtils;
import fr.quatrevieux.araknemu.data.world.entity.quest.QuestTemplate;
import fr.quatrevieux.araknemu.data.world.repository.quest.QuestTemplateRepository;
import org.apache.commons.lang3.StringUtils;

import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;

/**
 * SQL implementation of quests definitions
 *
 * OBJECTIVES format : "id,item,quantity;id" (without item : reached only by finishing the quest)
 */
final class SqlQuestTemplateRepository implements QuestTemplateRepository {
    private final QueryExecutor executor;
    private final RepositoryUtils<QuestTemplate> utils;

    public SqlQuestTemplateRepository(QueryExecutor executor) {
        this.executor = executor;
        this.utils = new RepositoryUtils<>(this.executor, new Loader());
    }

    @Override
    public void initialize() throws RepositoryException {
        try {
            executor.query(
                "CREATE TABLE QUEST_TEMPLATE (" +
                    "QUEST_ID INTEGER PRIMARY KEY," +
                    "STEP_ID INTEGER," +
                    "DIALOG_ID INTEGER," +
                    "OBJECTIVES VARCHAR(255)" +
                ")"
            );
        } catch (SQLException e) {
            throw new RepositoryException(e);
        }
    }

    @Override
    public void destroy() throws RepositoryException {
        try {
            executor.query("DROP TABLE QUEST_TEMPLATE");
        } catch (SQLException e) {
            throw new RepositoryException(e);
        }
    }

    @Override
    public QuestTemplate get(QuestTemplate entity) throws RepositoryException {
        return utils.findOne(
            "SELECT * FROM QUEST_TEMPLATE WHERE QUEST_ID = ?",
            stmt -> stmt.setInt(1, entity.id())
        );
    }

    @Override
    public boolean has(QuestTemplate entity) throws RepositoryException {
        return utils.aggregate(
            "SELECT COUNT(*) FROM QUEST_TEMPLATE WHERE QUEST_ID = ?",
            stmt -> stmt.setInt(1, entity.id())
        ) > 0;
    }

    @Override
    public Collection<QuestTemplate> all() throws RepositoryException {
        return utils.findAll("SELECT * FROM QUEST_TEMPLATE");
    }

    private static class Loader implements RepositoryUtils.Loader<QuestTemplate> {
        @Override
        public QuestTemplate create(Record record) throws SQLException {
            final List<QuestTemplate.Objective> objectives = new ArrayList<>();

            for (String objective : StringUtils.split(record.getString("OBJECTIVES"), ';')) {
                final String[] parts = StringUtils.split(objective, ',');

                objectives.add(new QuestTemplate.Objective(
                    Integer.parseInt(parts[0]),
                    parts.length > 1 ? Integer.parseInt(parts[1]) : 0,
                    parts.length > 2 ? Integer.parseInt(parts[2]) : 1
                ));
            }

            return new QuestTemplate(
                record.getInt("QUEST_ID"),
                record.getInt("STEP_ID"),
                record.getInt("DIALOG_ID"),
                objectives
            );
        }

        @Override
        public QuestTemplate fillKeys(QuestTemplate entity, ResultSet keys) {
            throw new RepositoryException("Read-only entity");
        }
    }
}
