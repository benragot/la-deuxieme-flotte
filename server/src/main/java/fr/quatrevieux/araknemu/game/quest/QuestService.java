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

package fr.quatrevieux.araknemu.game.quest;

import fr.quatrevieux.araknemu.data.living.entity.player.PlayerQuest;
import fr.quatrevieux.araknemu.data.living.repository.player.PlayerQuestRepository;
import fr.quatrevieux.araknemu.data.world.entity.quest.QuestTemplate;
import fr.quatrevieux.araknemu.data.world.repository.quest.QuestTemplateRepository;
import fr.quatrevieux.araknemu.game.player.GamePlayer;
import fr.quatrevieux.araknemu.network.game.out.info.Information;
import org.checkerframework.checker.nullness.qual.Nullable;

import java.util.Collection;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * Handle quests of players
 *
 * The state is always read from the database : quests are only used by dialogs and by the quest book.
 * Without any quest template (default data), the quest book is empty and nothing else changes.
 */
public final class QuestService {
    private final QuestTemplateRepository templateRepository;
    private final PlayerQuestRepository playerQuestRepository;

    private volatile @Nullable Map<Integer, QuestTemplate> templates;

    public QuestService(QuestTemplateRepository templateRepository, PlayerQuestRepository playerQuestRepository) {
        this.templateRepository = templateRepository;
        this.playerQuestRepository = playerQuestRepository;
    }

    /**
     * Get a quest definition
     *
     * @return The quest, or null if not defined
     */
    public @Nullable QuestTemplate template(int questId) {
        Map<Integer, QuestTemplate> loaded = templates;

        if (loaded == null) {
            loaded = templateRepository.all().stream().collect(Collectors.toMap(QuestTemplate::id, quest -> quest));
            templates = loaded;
        }

        return loaded.get(questId);
    }

    /**
     * Get the defined quests started or finished by the player
     */
    public Collection<PlayerQuest> quests(GamePlayer player) {
        return playerQuestRepository.byPlayer(player.id())
            .stream()
            .filter(quest -> template(quest.questId()) != null)
            .collect(Collectors.toList())
        ;
    }

    /**
     * Check if the quest is started and not yet finished
     */
    public boolean isActive(GamePlayer player, int questId) {
        return quests(player).stream().anyMatch(quest -> quest.questId() == questId && !quest.finished());
    }

    /**
     * Check if the quest is finished
     */
    public boolean isFinished(GamePlayer player, int questId) {
        return quests(player).stream().anyMatch(quest -> quest.questId() == questId && quest.finished());
    }

    /**
     * Start the quest and notify the player
     */
    public void start(GamePlayer player, int questId) {
        playerQuestRepository.add(new PlayerQuest(player.id(), questId, false));
        // Im054 : "Nouvelle quête : %1"
        player.send(new Information(54, questId));
    }

    /**
     * Finish the quest and notify the player
     */
    public void finish(GamePlayer player, int questId) {
        playerQuestRepository.add(new PlayerQuest(player.id(), questId, true));
        // Im056 : "Quête terminée : %1"
        player.send(new Information(56, questId));
    }

    /**
     * Check if the player currently owns what the objective asks
     */
    public boolean isReached(GamePlayer player, QuestTemplate.Objective objective) {
        return objective.itemId() != 0 && player.inventory()
            .stream()
            .filter(entry -> entry.item().template().id() == objective.itemId())
            .mapToInt(entry -> entry.quantity())
            .sum() >= objective.quantity()
        ;
    }
}
