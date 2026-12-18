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
 * Copyright (c) 2026 La Deuxième Flotte
 */

package fr.quatrevieux.araknemu.game.exploration.npc.dialog.condition;

import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.player.GamePlayer;
import fr.quatrevieux.araknemu.game.player.inventory.InventoryEntry;
import fr.quatrevieux.araknemu.game.quest.QuestService;
import org.checkerframework.checker.nullness.qual.Nullable;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Predicate;

/**
 * Condition of a NPC question (NPC_QUESTION.CONDITIONS), evaluated when "npc.dialog.conditions" is enabled
 *
 * Syntax (subset of the Dofus 1.29 conditions) : "&" (and) binds tighter than "|" (or), no parenthesis
 * - PO=id : the player has at least one item of template id
 * - PO=id,n : the player has at least n items of template id
 * - PO!id : the player has no item of template id
 * - QE=id, QE!id : the quest is (or not) in progress
 * - QT=id, QT!id : the quest is (or not) finished
 * - QO=id, QO!id : the quest objective is (or not) completed
 * - PL=n, PL!n, PL>n, PL<n : player level
 * - PG=n, PG!n : player class (race id, 9 = Crâ)
 *
 * Also used for the items use conditions (ITEM_TEMPLATE.CONDITIONS, "player.item.useConditions")
 *
 * Any unsupported part is considered as true (same behavior as before : no condition checked)
 */
public final class DialogCondition {
    private DialogCondition() {
    }

    /**
     * Parse the condition string
     *
     * @param condition The condition. Empty string means always true
     */
    public static Predicate<ExplorationPlayer> parse(String condition) {
        return parse(condition, null);
    }

    /**
     * Parse the condition string
     *
     * @param condition The condition. Empty string means always true
     * @param quests Service for check quests. If null, quests conditions are considered as true
     */
    public static Predicate<ExplorationPlayer> parse(String condition, @Nullable QuestService quests) {
        final String trimmed = condition.trim();

        if (trimmed.isEmpty()) {
            return player -> true;
        }

        final List<Predicate<ExplorationPlayer>> alternatives = new ArrayList<>();

        for (String alternative : trimmed.split("\\|")) {
            Predicate<ExplorationPlayer> all = player -> true;

            for (String atom : alternative.split("&")) {
                all = all.and(atom(atom.trim(), quests));
            }

            alternatives.add(all);
        }

        return player -> alternatives.stream().anyMatch(predicate -> predicate.test(player));
    }

    private static Predicate<ExplorationPlayer> atom(String atom, @Nullable QuestService quests) {
        if (atom.length() < 4) {
            return player -> true;
        }

        // Case sensitive, like the official syntax : "PG" is the class, but "Pg" is the alignment gift
        final String key = atom.substring(0, 2);
        final char operator = atom.charAt(2);
        final String value = atom.substring(3).trim();

        try {
            switch (key) {
                case "PO":
                    return items(operator, value);

                case "PL":
                    final int level = Integer.parseInt(value);

                    return player -> compare(player.player().properties().experience().level(), operator, level);

                case "PG":
                    final int race = Integer.parseInt(value);

                    return player -> compare(player.player().race().race().ordinal(), operator, race);

                case "QE":
                case "QT":
                    return quest(key, operator, Integer.parseInt(value), quests);

                case "QO":
                    return objective(operator, Integer.parseInt(value), quests);

                default:
                    return player -> true;
            }
        } catch (NumberFormatException e) {
            return player -> true;
        }
    }

    private static Predicate<ExplorationPlayer> quest(String key, char operator, int questId, @Nullable QuestService quests) {
        if (quests == null || (operator != '=' && operator != '!')) {
            return player -> true;
        }

        final boolean expected = operator == '=';

        return player -> quests.template(questId) == null || expected == (
            "QE".equals(key)
                ? quests.isActive(player.player(), questId)
                : quests.isFinished(player.player(), questId)
        );
    }

    private static Predicate<ExplorationPlayer> objective(char operator, int objectiveId, @Nullable QuestService quests) {
        if (quests == null || (operator != '=' && operator != '!')) {
            return player -> true;
        }

        final boolean expected = operator == '=';

        return player -> expected == quests.isCompleted(player.player(), objectiveId);
    }

    private static Predicate<ExplorationPlayer> items(char operator, String value) {
        final String[] parts = value.split(",");
        final int itemId = Integer.parseInt(parts[0].trim());
        final int quantity = parts.length > 1 ? Integer.parseInt(parts[1].trim()) : 1;

        switch (operator) {
            case '=':
                return player -> count(player.player(), itemId) >= quantity;

            case '!':
                return player -> count(player.player(), itemId) == 0;

            case '<':
                return player -> count(player.player(), itemId) < quantity;

            case '>':
                return player -> count(player.player(), itemId) > quantity;

            default:
                return player -> true;
        }
    }

    private static boolean compare(int actual, char operator, int expected) {
        switch (operator) {
            case '=':
                return actual == expected;

            case '!':
                return actual != expected;

            case '<':
                return actual < expected;

            case '>':
                return actual > expected;

            default:
                return true;
        }
    }

    /**
     * Count items of the given template in the player inventory
     */
    public static int count(GamePlayer player, int itemId) {
        return player.inventory()
            .stream()
            .filter(entry -> entry.item().template().id() == itemId)
            .mapToInt(InventoryEntry::quantity)
            .sum()
        ;
    }
}
