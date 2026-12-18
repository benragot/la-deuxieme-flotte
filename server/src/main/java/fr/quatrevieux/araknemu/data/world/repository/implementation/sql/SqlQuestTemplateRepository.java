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
import java.util.Objects;

/**
 * SQL implementation of quests definitions
 *
 * One row per step, ordered by STEP_ORDER. OBJECTIVES format, separated by ";" :
 * - "id" : completed by a dialog (QUEST_OBJECTIVE action), or by finishing the quest
 * - "id,item,quantity" : own the items
 * - "id,kill,monster,count" : kill the monsters in one fight
 * - "id,map,mapId" : go on the map
 * Suffix "@race" : only for this class (ex : "704,kill,974,1@1")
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
                    "QUEST_ID INTEGER," +
                    "STEP_ID INTEGER," +
                    "DIALOG_ID INTEGER," +
                    "OBJECTIVES TEXT," +
                    "STEP_ORDER INTEGER DEFAULT 0," +
                    "REWARD_XP INTEGER DEFAULT 0," +
                    "REWARD_KAMAS INTEGER DEFAULT 0," +
                    "REWARD_ITEMS VARCHAR(255) DEFAULT ''," +
                    "PRIMARY KEY (QUEST_ID, STEP_ID)" +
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
            "SELECT * FROM QUEST_TEMPLATE WHERE QUEST_ID = ? AND STEP_ID = ?",
            stmt -> {
                stmt.setInt(1, entity.id());
                stmt.setInt(2, entity.stepId());
            }
        );
    }

    @Override
    public boolean has(QuestTemplate entity) throws RepositoryException {
        return utils.aggregate(
            "SELECT COUNT(*) FROM QUEST_TEMPLATE WHERE QUEST_ID = ? AND STEP_ID = ?",
            stmt -> {
                stmt.setInt(1, entity.id());
                stmt.setInt(2, entity.stepId());
            }
        ) > 0;
    }

    @Override
    public Collection<QuestTemplate> all() throws RepositoryException {
        return utils.findAll("SELECT * FROM QUEST_TEMPLATE ORDER BY QUEST_ID, STEP_ORDER, STEP_ID");
    }

    private static class Loader implements RepositoryUtils.Loader<QuestTemplate> {
        @Override
        public QuestTemplate create(Record record) throws SQLException {
            final List<QuestTemplate.Objective> objectives = new ArrayList<>();

            for (String objective : StringUtils.split(record.getString("OBJECTIVES"), ';')) {
                objectives.add(objective(objective));
            }

            return new QuestTemplate(
                record.getInt("QUEST_ID"),
                record.getInt("STEP_ID"),
                record.getInt("DIALOG_ID"),
                objectives,
                record.getLong("REWARD_XP"),
                record.getLong("REWARD_KAMAS"),
                Objects.toString(record.getNullableString("REWARD_ITEMS"), "")
            );
        }

        private QuestTemplate.Objective objective(String value) {
            final String[] withRace = StringUtils.split(value, '@');
            final int race = withRace.length > 1 ? Integer.parseInt(withRace[1].trim()) : 0;
            final String[] parts = StringUtils.split(withRace[0], ',');
            final int id = Integer.parseInt(parts[0].trim());

            if (parts.length > 3 && "kill".equals(parts[1])) {
                return new QuestTemplate.Objective(id, 0, Integer.parseInt(parts[3].trim()), Integer.parseInt(parts[2].trim()), 0, race);
            }

            if (parts.length > 2 && "map".equals(parts[1])) {
                return new QuestTemplate.Objective(id, 0, 1, 0, Integer.parseInt(parts[2].trim()), race);
            }

            return new QuestTemplate.Objective(
                id,
                parts.length > 1 ? Integer.parseInt(parts[1].trim()) : 0,
                parts.length > 2 ? Integer.parseInt(parts[2].trim()) : 1,
                0,
                0,
                race
            );
        }

        @Override
        public QuestTemplate fillKeys(QuestTemplate entity, ResultSet keys) {
            throw new RepositoryException("Read-only entity");
        }
    }
}
