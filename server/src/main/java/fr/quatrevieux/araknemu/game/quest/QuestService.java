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

import fr.quatrevieux.araknemu.core.event.EventsSubscriber;
import fr.quatrevieux.araknemu.core.event.Listener;
import fr.quatrevieux.araknemu.data.living.entity.player.PlayerQuest;
import fr.quatrevieux.araknemu.data.living.repository.player.PlayerQuestRepository;
import fr.quatrevieux.araknemu.data.world.entity.quest.QuestTemplate;
import fr.quatrevieux.araknemu.data.world.repository.quest.QuestTemplateRepository;
import fr.quatrevieux.araknemu.game.exploration.event.ExplorationPlayerCreated;
import fr.quatrevieux.araknemu.game.exploration.event.MapJoined;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.reward.ItemList;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.condition.DialogCondition;
import fr.quatrevieux.araknemu.game.fight.ending.reward.RewardType;
import fr.quatrevieux.araknemu.game.fight.event.FightFinished;
import fr.quatrevieux.araknemu.game.fight.fighter.Fighter;
import fr.quatrevieux.araknemu.game.fight.fighter.event.PlayerFighterCreated;
import fr.quatrevieux.araknemu.game.fight.fighter.monster.MonsterFighter;
import fr.quatrevieux.araknemu.game.fight.fighter.player.PlayerFighter;
import fr.quatrevieux.araknemu.game.fight.type.PvmType;
import fr.quatrevieux.araknemu.game.item.ItemService;
import fr.quatrevieux.araknemu.game.player.GamePlayer;
import fr.quatrevieux.araknemu.network.game.out.info.Information;
import org.checkerframework.checker.nullness.qual.Nullable;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.Predicate;
import java.util.stream.Collectors;

/**
 * Handle quests of players
 *
 * The state is always read from the database : quests are only used by dialogs, fights, maps and by the quest book.
 * Without any quest template (default data), the quest book is empty and nothing else changes.
 *
 * A quest is a list of steps. When all the objectives of the current step are reached, the step rewards are given,
 * then the next step starts, or the quest is finished after the last one.
 */
public final class QuestService implements EventsSubscriber {
    private final QuestTemplateRepository templateRepository;
    private final PlayerQuestRepository playerQuestRepository;
    private final @Nullable ItemService itemService;
    private final double xpRate;

    private volatile @Nullable Map<Integer, List<QuestTemplate>> quests;
    private volatile Set<Integer> monsters = Collections.emptySet();
    private volatile Set<Integer> maps = Collections.emptySet();

    public QuestService(QuestTemplateRepository templateRepository, PlayerQuestRepository playerQuestRepository) {
        this(templateRepository, playerQuestRepository, null, 1.0);
    }

    /**
     * @param itemService Used to create the items of the step rewards (null : no item given)
     * @param xpRate Multiplier of the step rewards experience (see GameConfiguration#questXpRate())
     */
    public QuestService(QuestTemplateRepository templateRepository, PlayerQuestRepository playerQuestRepository, @Nullable ItemService itemService, double xpRate) {
        this.templateRepository = templateRepository;
        this.playerQuestRepository = playerQuestRepository;
        this.itemService = itemService;
        this.xpRate = xpRate;
    }

    /**
     * Get the first step of a quest
     *
     * @return The step, or null if the quest is not defined
     */
    public @Nullable QuestTemplate template(int questId) {
        final List<QuestTemplate> steps = steps(questId);

        return steps.isEmpty() ? null : steps.get(0);
    }

    /**
     * Get all the steps of a quest, in order (empty if the quest is not defined)
     */
    public List<QuestTemplate> steps(int questId) {
        return loaded().getOrDefault(questId, Collections.emptyList());
    }

    /**
     * Load the templates on the first call, and index the monsters and maps of the objectives
     */
    private Map<Integer, List<QuestTemplate>> loaded() {
        Map<Integer, List<QuestTemplate>> loaded = quests;

        if (loaded == null) {
            loaded = new HashMap<>();

            for (QuestTemplate step : templateRepository.all()) {
                loaded.computeIfAbsent(step.id(), id -> new ArrayList<>()).add(step);
            }

            final List<QuestTemplate.Objective> objectives = loaded.values().stream()
                .flatMap(List::stream)
                .flatMap(step -> step.objectives().stream())
                .collect(Collectors.toList())
            ;

            monsters = objectives.stream().map(QuestTemplate.Objective::monsterId).filter(id -> id > 0).collect(Collectors.toSet());
            maps = objectives.stream().map(QuestTemplate.Objective::mapId).filter(id -> id > 0).collect(Collectors.toSet());
            quests = loaded;
        }

        return loaded;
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
        return active(player, questId) != null;
    }

    /**
     * Check if the quest is finished
     */
    public boolean isFinished(GamePlayer player, int questId) {
        return quests(player).stream().anyMatch(quest -> quest.questId() == questId && quest.finished());
    }

    /**
     * Check if the objective is completed by the player (on a quest in progress or finished)
     */
    public boolean isCompleted(GamePlayer player, int objectiveId) {
        return quests(player).stream().anyMatch(quest -> quest.objectives().contains(objectiveId));
    }

    /**
     * Start the quest and notify the player
     */
    public void start(GamePlayer player, int questId) {
        final QuestTemplate first = template(questId);

        playerQuestRepository.add(new PlayerQuest(player.id(), questId, false, first == null ? 0 : first.stepId(), Collections.emptySet()));
        // Im054 : "Nouvelle quête : %1"
        player.send(new Information(54, questId));
    }

    /**
     * Finish the quest and notify the player
     */
    public void finish(GamePlayer player, int questId) {
        final PlayerQuest quest = active(player, questId);

        playerQuestRepository.add(
            quest == null
                ? new PlayerQuest(player.id(), questId, true)
                : new PlayerQuest(player.id(), questId, true, quest.stepId(), quest.objectives())
        );
        // Im056 : "Quête terminée : %1"
        player.send(new Information(56, questId));
    }

    /**
     * Get the current step of a quest of the player
     */
    public @Nullable QuestTemplate step(PlayerQuest quest) {
        return steps(quest.questId()).stream()
            .filter(step -> step.stepId() == quest.stepId())
            .findFirst()
            .orElse(template(quest.questId()))
        ;
    }

    /**
     * Get the objectives of the step for the player (objectives of other classes are filtered)
     */
    public List<QuestTemplate.Objective> objectives(GamePlayer player, QuestTemplate step) {
        final int race = player.race().race().ordinal();

        return step.objectives().stream()
            .filter(objective -> objective.race() == 0 || objective.race() == race)
            .collect(Collectors.toList())
        ;
    }

    /**
     * Check if the player currently reaches the objective
     * An item objective is reached while the player owns the items, others once completed
     */
    public boolean isReached(GamePlayer player, PlayerQuest quest, QuestTemplate.Objective objective) {
        if (objective.itemId() != 0) {
            return DialogCondition.count(player, objective.itemId()) >= objective.quantity();
        }

        return quest.objectives().contains(objective.id());
    }

    /**
     * Check if all the given objectives are in the current step of the quest in progress, and not yet completed
     */
    public boolean canComplete(GamePlayer player, int questId, Collection<Integer> objectiveIds) {
        final PlayerQuest quest = active(player, questId);
        final QuestTemplate step = quest == null ? null : step(quest);

        if (quest == null || step == null) {
            return false;
        }

        final Set<Integer> available = objectives(player, step).stream().map(QuestTemplate.Objective::id).collect(Collectors.toSet());

        return objectiveIds.stream().allMatch(id -> available.contains(id) && !quest.objectives().contains(id));
    }

    /**
     * Complete objectives of the current step
     * If all the objectives of the step are reached, the rewards are given, and the next step starts (or the quest is finished)
     */
    public void complete(GamePlayer player, int questId, Collection<Integer> objectiveIds) {
        final PlayerQuest quest = active(player, questId);
        final QuestTemplate step = quest == null ? null : step(quest);

        if (quest == null || step == null) {
            return;
        }

        final Set<Integer> completed = new LinkedHashSet<>(quest.objectives());

        completed.addAll(objectiveIds);

        final PlayerQuest updated = new PlayerQuest(player.id(), questId, false, step.stepId(), completed);

        if (!objectives(player, step).stream().allMatch(objective -> isReached(player, updated, objective))) {
            playerQuestRepository.add(updated);
            // Im055 : "Quête mise à jour : %1"
            player.send(new Information(55, questId));
            return;
        }

        final List<QuestTemplate> steps = steps(questId);
        final int next = steps.indexOf(step) + 1;

        if (next < steps.size()) {
            playerQuestRepository.add(new PlayerQuest(player.id(), questId, false, steps.get(next).stepId(), completed));
            player.send(new Information(55, questId));
        } else {
            playerQuestRepository.add(new PlayerQuest(player.id(), questId, true, step.stepId(), completed));
            player.send(new Information(56, questId));
        }

        reward(player, step);
    }

    @Override
    public Listener[] listeners() {
        return new Listener[] {
            new Listener<ExplorationPlayerCreated>() {
                @Override
                public void on(ExplorationPlayerCreated event) {
                    final GamePlayer player = event.player().player();

                    event.player().dispatcher().add(new Listener<MapJoined>() {
                        @Override
                        public void on(MapJoined joined) {
                            onMap(player, joined.map().id());
                        }

                        @Override
                        public Class<MapJoined> event() {
                            return MapJoined.class;
                        }
                    });
                }

                @Override
                public Class<ExplorationPlayerCreated> event() {
                    return ExplorationPlayerCreated.class;
                }
            },
            new Listener<PlayerFighterCreated>() {
                @Override
                public void on(PlayerFighterCreated event) {
                    final PlayerFighter fighter = event.fighter();

                    fighter.dispatcher().add(new Listener<FightFinished>() {
                        @Override
                        public void on(FightFinished finished) {
                            if (finished.reward().type() == RewardType.WINNER && fighter.fight().type() instanceof PvmType) {
                                onFightWon(fighter.player(), killed(fighter));
                            }
                        }

                        @Override
                        public Class<FightFinished> event() {
                            return FightFinished.class;
                        }
                    });
                }

                @Override
                public Class<PlayerFighterCreated> event() {
                    return PlayerFighterCreated.class;
                }
            },
        };
    }

    /**
     * Complete the "go on the map" objectives of the current steps
     */
    public void onMap(GamePlayer player, int mapId) {
        loaded();

        if (!maps.contains(mapId)) {
            return;
        }

        completeMatching(player, objective -> objective.mapId() == mapId);
    }

    /**
     * Complete the "kill monsters in one fight" objectives of the current steps
     *
     * @param killed Count of killed monsters, by monster template id
     */
    public void onFightWon(GamePlayer player, Map<Integer, Integer> killed) {
        loaded();

        if (killed.keySet().stream().noneMatch(monsters::contains)) {
            return;
        }

        completeMatching(player, objective -> objective.monsterId() > 0 && killed.getOrDefault(objective.monsterId(), 0) >= objective.quantity());
    }

    private void completeMatching(GamePlayer player, Predicate<QuestTemplate.Objective> matching) {
        for (PlayerQuest quest : quests(player)) {
            final QuestTemplate step = quest.finished() ? null : step(quest);

            if (step == null) {
                continue;
            }

            final List<Integer> ids = objectives(player, step).stream()
                .filter(objective -> !quest.objectives().contains(objective.id()) && matching.test(objective))
                .map(QuestTemplate.Objective::id)
                .collect(Collectors.toList())
            ;

            if (!ids.isEmpty()) {
                complete(player, quest.questId(), ids);
            }
        }
    }

    /**
     * Count the monsters of the opposite teams, by monster id
     */
    private static Map<Integer, Integer> killed(PlayerFighter fighter) {
        final Map<Integer, Integer> killed = new LinkedHashMap<>();

        for (Fighter other : fighter.fight().fighters().all()) {
            if (other instanceof MonsterFighter && !other.team().equals(fighter.team())) {
                killed.merge(((MonsterFighter) other).monster().id(), 1, Integer::sum);
            }
        }

        return killed;
    }

    private void reward(GamePlayer player, QuestTemplate step) {
        final long xp = (long) (step.rewardXp() * xpRate);

        if (xp > 0) {
            player.properties().experience().add(xp);
            // Im08 : "Tu as gagné %1 points d'expérience."
            player.send(new Information(8, xp));
        }

        if (step.rewardKamas() > 0) {
            player.inventory().addKamas(step.rewardKamas());
            // Im045 : "Tu as gagné %1 kamas."
            player.send(new Information(45, step.rewardKamas()));
        }

        if (itemService == null) {
            return;
        }

        for (Map.Entry<Integer, Integer> item : ItemList.parse(step.rewardItems()).entrySet()) {
            for (int count = 0; count < item.getValue(); ++count) {
                player.inventory().add(itemService.create(item.getKey()));
            }

            // Im021 : "Tu as obtenu %1 '%2'."
            player.send(new Information(21, item.getValue(), item.getKey()));
        }
    }

    private @Nullable PlayerQuest active(GamePlayer player, int questId) {
        return quests(player).stream()
            .filter(quest -> quest.questId() == questId && !quest.finished())
            .findFirst()
            .orElse(null)
        ;
    }
}
