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

package fr.quatrevieux.araknemu.network.game.out.quest;

import fr.quatrevieux.araknemu.data.world.entity.quest.QuestTemplate;

import java.util.List;
import java.util.function.Predicate;
import java.util.stream.Collectors;

/**
 * Details of the current step of a quest
 * Format : "QS[quest]|[step]|[objective],[1 if reached];...|[previous steps]|[next steps]|[dialog];[dialog parameters]"
 *
 * https://github.com/Emudofus/Dofus/blob/1.29/dofus/aks/Quests.as
 */
public final class QuestStep {
    private final QuestTemplate quest;
    private final List<QuestTemplate.Objective> objectives;
    private final Predicate<QuestTemplate.Objective> reached;
    private final String previous;
    private final String next;

    /**
     * @param reached Check if an objective is reached
     */
    public QuestStep(QuestTemplate quest, Predicate<QuestTemplate.Objective> reached) {
        this(quest, quest.objectives(), reached, "", "");
    }

    /**
     * @param objectives The displayed objectives of the step
     * @param previous The previous step id, or empty string
     * @param next The next step id, or empty string
     */
    public QuestStep(QuestTemplate quest, List<QuestTemplate.Objective> objectives, Predicate<QuestTemplate.Objective> reached, String previous, String next) {
        this.quest = quest;
        this.objectives = objectives;
        this.reached = reached;
        this.previous = previous;
        this.next = next;
    }

    @Override
    public String toString() {
        final String objectives = this.objectives.stream()
            .map(objective -> objective.id() + "," + (reached.test(objective) ? "1" : "0"))
            .collect(Collectors.joining(";"))
        ;

        return "QS" + quest.id() + "|" + quest.stepId() + "|" + objectives + "|" + previous + "|" + next + "|" + quest.dialogId() + ";";
    }
}
