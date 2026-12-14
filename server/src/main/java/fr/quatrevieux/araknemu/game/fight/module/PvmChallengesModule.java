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
 * Copyright (c) 2017-2026 Vincent Quatrevieux
 */

package fr.quatrevieux.araknemu.game.fight.module;

import fr.arakne.utils.maps.constant.Direction;
import fr.arakne.utils.value.constant.Gender;
import fr.arakne.utils.value.helper.RandomUtil;
import fr.quatrevieux.araknemu.core.event.Listener;
import fr.quatrevieux.araknemu.game.fight.Fight;
import fr.quatrevieux.araknemu.game.fight.castable.FightCastScope;
import fr.quatrevieux.araknemu.game.fight.castable.effect.Element;
import fr.quatrevieux.araknemu.game.fight.castable.validator.CastConstraintValidator;
import fr.quatrevieux.araknemu.game.fight.event.FightStopped;
import fr.quatrevieux.araknemu.game.fight.fighter.Fighter;
import fr.quatrevieux.araknemu.game.fight.fighter.PlayableFighter;
import fr.quatrevieux.araknemu.game.fight.fighter.event.FighterDie;
import fr.quatrevieux.araknemu.game.fight.fighter.event.FighterLifeChanged;
import fr.quatrevieux.araknemu.game.fight.fighter.monster.MonsterFighter;
import fr.quatrevieux.araknemu.game.fight.fighter.player.PlayerFighter;
import fr.quatrevieux.araknemu.game.fight.map.BattlefieldCell;
import fr.quatrevieux.araknemu.game.fight.map.FightCell;
import fr.quatrevieux.araknemu.game.fight.state.ActiveState;
import fr.quatrevieux.araknemu.game.fight.state.FightState;
import fr.quatrevieux.araknemu.game.fight.team.MonsterGroupTeam;
import fr.quatrevieux.araknemu.game.fight.turn.FightTurn;
import fr.quatrevieux.araknemu.game.fight.turn.action.Action;
import fr.quatrevieux.araknemu.game.fight.turn.action.cast.Cast;
import fr.quatrevieux.araknemu.game.fight.turn.action.closeCombat.CloseCombat;
import fr.quatrevieux.araknemu.game.fight.turn.action.event.FightActionStarted;
import fr.quatrevieux.araknemu.game.fight.turn.event.MovementPointsUsed;
import fr.quatrevieux.araknemu.game.fight.turn.event.TurnStarted;
import fr.quatrevieux.araknemu.game.fight.turn.event.TurnStopped;
import fr.quatrevieux.araknemu.game.fight.type.PvmType;
import fr.quatrevieux.araknemu.game.spell.Spell;
import fr.quatrevieux.araknemu.game.spell.effect.SpellEffect;
import fr.quatrevieux.araknemu.network.game.out.fight.CellShown;
import fr.quatrevieux.araknemu.network.game.out.fight.FightChallenge;
import fr.quatrevieux.araknemu.network.game.out.fight.FightChallengeResult;
import fr.quatrevieux.araknemu.network.game.out.info.Information;
import org.checkerframework.checker.nullness.qual.Nullable;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.Set;
import java.util.stream.Collectors;
import java.util.stream.Stream;

/**
 * Give two challenges to the players on each PvM fight, three in dungeons.
 * Each completed challenge increases the experience and the drops of the fight.
 *
 * Only feasible challenges are given (see {@link PvmChallenge#feasible(PvmChallengeFacts)}).
 * The challenges about the end of the turn also ignore the turns on which the player cannot respect it,
 * because of its position or its lost points : see {@link #onTurnStarted(FightTurn)}.
 *
 * The module is only attached to the fight if it's enabled (see {@link Fight#attachment(Class)}).
 */
public final class PvmChallengesModule implements FightModule {
    /** Spells to cast each time they are available */
    private static final Map<PvmChallenge, Integer> REQUIRED_SPELLS = new HashMap<>();

    static {
        REQUIRED_SPELLS.put(PvmChallenge.GARDENER, 367);
        REQUIRED_SPELLS.put(PvmChallenge.GRAVEDIGGER, 373);
        REQUIRED_SPELLS.put(PvmChallenge.CASINO, 101);
        REQUIRED_SPELLS.put(PvmChallenge.ARACHNOPHILE, 370);
    }

    private final Fight fight;
    private final boolean enabled;
    private final RandomUtil random = new RandomUtil();

    private final List<Entry> entries = new ArrayList<>();
    private List<PlayerFighter> players = Collections.emptyList();
    private List<MonsterFighter> monsters = Collections.emptyList();

    // State of the current turn
    private @Nullable FightCell startCell;
    private Collection<FightCell> reachable = Collections.emptyList();
    private boolean canSpendActionPoints = false;
    private final Set<Integer> castableSpells = new HashSet<>();
    private final Set<Integer> turnActions = new HashSet<>();

    public PvmChallengesModule(Fight fight, boolean enabled) {
        this.fight = fight;
        this.enabled = enabled && fight.type() instanceof PvmType;

        if (this.enabled) {
            fight.attach(this);
        }
    }

    /**
     * Multiplier of the experience and drop for the completed challenges of the fight. 1 if there is none.
     */
    public static double bonus(Fight fight) {
        final PvmChallengesModule module = fight.attachment(PvmChallengesModule.class);

        if (module == null) {
            return 1;
        }

        return 1 + module.entries.stream().filter(entry -> entry.won).mapToInt(entry -> entry.bonus).sum() / 100d;
    }

    @Override
    public void stateChanged(FightState newState) {
        // Wait for the end of the initialisation of the fight, so the client is ready to show the challenges
        if (enabled && newState instanceof ActiveState) {
            start(select(new PvmChallengeFacts(fight), isDungeon() ? 3 : 2));
        }
    }

    @Override
    public Listener[] listeners() {
        if (!enabled) {
            return new Listener[0];
        }

        return new Listener[] {
            new Listener<TurnStarted>() {
                @Override
                public void on(TurnStarted event) {
                    onTurnStarted(event.turn());
                }

                @Override
                public Class<TurnStarted> event() {
                    return TurnStarted.class;
                }
            },
            new Listener<TurnStopped>() {
                @Override
                public void on(TurnStopped event) {
                    onTurnStopped(event.turn());
                }

                @Override
                public Class<TurnStopped> event() {
                    return TurnStopped.class;
                }
            },
            new Listener<FightActionStarted>() {
                @Override
                public void on(FightActionStarted event) {
                    onAction(event.action());
                }

                @Override
                public Class<FightActionStarted> event() {
                    return FightActionStarted.class;
                }
            },
            new Listener<MovementPointsUsed>() {
                @Override
                public void on(MovementPointsUsed event) {
                    onMovementPointsUsed(event.fighter());
                }

                @Override
                public Class<MovementPointsUsed> event() {
                    return MovementPointsUsed.class;
                }
            },
            new Listener<FighterLifeChanged>() {
                @Override
                public void on(FighterLifeChanged event) {
                    onLifeChanged(event);
                }

                @Override
                public Class<FighterLifeChanged> event() {
                    return FighterLifeChanged.class;
                }
            },
            new Listener<FighterDie>() {
                @Override
                public void on(FighterDie event) {
                    onDie(event.fighter(), event.caster());
                }

                @Override
                public Class<FighterDie> event() {
                    return FighterDie.class;
                }
            },
            new Listener<FightStopped>() {
                @Override
                public void on(FightStopped event) {
                    onFightStopped();
                }

                @Override
                public Class<FightStopped> event() {
                    return FightStopped.class;
                }
            },
        };
    }

    /**
     * Show the target of a challenge to one player
     */
    public void showTarget(PlayerFighter player, int challengeId) {
        for (Entry entry : entries) {
            if (entry.challenge.id() == challengeId && entry.running && entry.target != null && !entry.target.dead()) {
                player.send(new CellShown(entry.target, entry.target.cell().id()));
            }
        }
    }

    /**
     * Only the groups of the dungeon rooms teleport the winners (to the next room)
     */
    private boolean isDungeon() {
        return fight.teams().stream()
            .filter(MonsterGroupTeam.class::isInstance)
            .anyMatch(team -> !((MonsterGroupTeam) team).group().winFightTeleportPosition().isNull())
        ;
    }

    /**
     * Select feasible challenges. There can be less than requested if the fighters do not allow more compatible challenges
     */
    List<PvmChallenge> select(PvmChallengeFacts facts, int count) {
        final List<PvmChallenge> feasible = Arrays.stream(PvmChallenge.values()).filter(challenge -> challenge.feasible(facts)).collect(Collectors.toList());
        List<PvmChallenge> best = Collections.emptyList();

        // The first challenges can exclude too many others (i.e. BARBARIAN) : try again with another order
        for (int i = 0; i < 20 && best.size() < count; ++i) {
            final List<PvmChallenge> selected = new ArrayList<>();

            for (PvmChallenge challenge : random.shuffle(feasible)) {
                if (selected.size() < count && selected.stream().allMatch(challenge::compatible)) {
                    selected.add(challenge);
                }
            }

            if (selected.size() > best.size()) {
                best = selected;
            }
        }

        return best;
    }

    void start(List<PvmChallenge> challenges) {
        final PvmChallengeFacts facts = new PvmChallengeFacts(fight);

        players = facts.players();
        monsters = facts.monsters();

        for (PvmChallenge challenge : challenges) {
            final Entry entry = new Entry(challenge, challenge.bonus(monsters.size()));

            entries.add(entry);
            entry.target = selectTarget(challenge);
            send(new FightChallenge(challenge.id(), entry.target, entry.bonus));
        }
    }

    private void onTurnStarted(FightTurn turn) {
        final PlayableFighter fighter = turn.fighter();

        turnActions.clear();
        castableSpells.clear();
        startCell = fighter.cell();

        if (!(fighter instanceof PlayerFighter)) {
            return;
        }

        reachable = reachable(fighter.cell(), turn.points().movementPoints());

        for (Entry entry : running()) {
            final Integer requiredSpell = REQUIRED_SPELLS.get(entry.challenge);

            if (requiredSpell != null) {
                castable(turn).stream().map(Spell::id).filter(requiredSpell::equals).forEach(castableSpells::add);
            } else if (entry.challenge == PvmChallenge.PETULANT) {
                canSpendActionPoints = PvmChallengeFacts.canSpend(turn.points().actionPoints(), castable(turn));
            } else if (entry.challenge == PvmChallenge.UNPREDICTABLE) {
                changeTarget(entry);
            }
        }
    }

    private void onTurnStopped(FightTurn turn) {
        // The turn is also stopped by the death of the last monster : its conditions must be respected too
        if (!(turn.fighter() instanceof PlayerFighter) || turn.fighter().dead()) {
            return;
        }

        final PlayerFighter player = (PlayerFighter) turn.fighter();

        for (Entry entry : running()) {
            if (!respectedOnTurnEnd(entry.challenge, turn, player)) {
                fail(entry, player);
            }
        }
    }

    private boolean respectedOnTurnEnd(PvmChallenge challenge, FightTurn turn, PlayerFighter player) {
        final int usedMovementPoints = turn.points().usedMovementPoints();
        final Integer requiredSpell = REQUIRED_SPELLS.get(challenge);

        if (requiredSpell != null) {
            return !castableSpells.contains(requiredSpell) || turnActions.contains(requiredSpell);
        }

        switch (challenge) {
            case ZOMBIE:
                return usedMovementPoints == 1 || (usedMovementPoints == 0 && reachable.size() == 1);

            case STATUE:
                return player.cell().equals(startCell);

            case NOMAD:
                return turn.points().movementPoints() == 0 || reachable(player.cell(), 1).size() == 1;

            case BOLD:
                return isNear(player.cell(), player, false) || reachable.stream().noneMatch(cell -> isNear(cell, player, false));

            case STICKY:
                return isNear(player.cell(), player, true) || reachable.stream().noneMatch(cell -> isNear(cell, player, true));

            case ANCHORITE:
                return !isNear(player.cell(), player, true) || reachable.stream().allMatch(cell -> isNear(cell, player, true));

            case FAINTHEARTED:
                return !isNear(player.cell(), player, false) || reachable.stream().allMatch(cell -> isNear(cell, player, false));

            case PETULANT:
                return turn.points().actionPoints() == 0 || !canSpendActionPoints;

            default:
                return true;
        }
    }

    /**
     * Do not wait for the end of the turn when the second movement point is used
     */
    private void onMovementPointsUsed(Fighter fighter) {
        if (!(fighter instanceof PlayerFighter)) {
            return;
        }

        final PlayerFighter player = (PlayerFighter) fighter;

        for (Entry entry : running()) {
            if (entry.challenge == PvmChallenge.ZOMBIE && player.turn().points().usedMovementPoints() > 1) {
                fail(entry, player);
            }
        }
    }

    /**
     * A cast is applied, including the ones of traps and glyphs
     */
    public void onCast(FightCastScope cast) {
        if (!(cast.caster() instanceof PlayerFighter)) {
            return;
        }

        final PlayerFighter player = (PlayerFighter) cast.caster();

        for (FightCastScope.EffectScope scope : cast.effects()) {
            for (Fighter target : scope.targets()) {
                if (target.team().equals(player.team())) {
                    continue;
                }

                for (Entry entry : running()) {
                    if (!respectedOnEffect(entry, player, target, cast, scope.effect())) {
                        fail(entry, player);
                    }
                }
            }
        }
    }

    private boolean respectedOnEffect(Entry entry, PlayerFighter player, Fighter enemy, FightCastScope cast, SpellEffect effect) {
        final int id = effect.effect();

        switch (entry.challenge) {
            case KEEP_MOVEMENT_POINTS:
                return id != 77 && id != 127 && id != 169;

            case KEEP_ACTION_POINTS:
                return id != 84 && id != 101 && id != 168;

            case KEEP_SIGHT:
                return id != 116 && id != 320;

            default:
                // Casting a poison is an attack, but its damage come later. Direct damage are handled by onLifeChanged()
                final @Nullable Element element = PvmChallengeFacts.element(player, cast.action(), id);

                return cast.indirect() || effect.duration() == 0 || element == null || respectedOnAttack(entry, player, enemy, element);
        }
    }

    private void onAction(Action action) {
        if (!(action.performer() instanceof PlayerFighter)) {
            return;
        }

        final PlayerFighter player = (PlayerFighter) action.performer();
        final int actionId; // Spell id, or 0 for the close combat

        if (action instanceof Cast) {
            actionId = ((Cast) action).spell().id();
        } else if (action instanceof CloseCombat) {
            actionId = 0;
        } else {
            return;
        }

        final boolean alreadyDone = !turnActions.add(actionId);

        for (Entry entry : running()) {
            final boolean failed;

            switch (entry.challenge) {
                case VERSATILE:
                    failed = alreadyDone;
                    break;

                case BARBARIAN:
                    failed = actionId != 0;
                    break;

                case MYSTIC:
                    failed = actionId == 0;
                    break;

                case STUBBORN:
                    failed = !Objects.equals(entry.owners.getOrDefault(player, actionId), actionId);
                    entry.owners.put(player, actionId);
                    break;

                default:
                    failed = false;
            }

            if (failed) {
                fail(entry, player);
            }
        }
    }

    private void onLifeChanged(FighterLifeChanged event) {
        final Fighter fighter = event.fighter();
        final Fighter caster = event.caster();

        if (event.value() < 0) {
            // Only the attacks of a player during its own turn : its poisons and traps are not aimed at someone
            final boolean attack = caster instanceof PlayerFighter && caster.isPlaying() && !fighter.team().equals(caster.team());

            for (Entry entry : running()) {
                if (entry.challenge == PvmChallenge.UNTOUCHABLE && fighter instanceof PlayerFighter) {
                    fail(entry, (PlayerFighter) fighter);
                } else if (attack && !respectedOnAttack(entry, (PlayerFighter) caster, fighter, event.element())) {
                    fail(entry, (PlayerFighter) caster);
                }
            }
        } else if (event.value() > 0 && event.element() == null) { // The element is only set by steal life, which is not a heal
            for (Entry entry : running()) {
                if (entry.challenge == PvmChallenge.INCURABLE && caster instanceof PlayerFighter && fighter.team().equals(caster.team())) {
                    fail(entry, (PlayerFighter) caster);
                } else if (entry.challenge == PvmChallenge.ABNEGATION && fighter instanceof PlayerFighter && fighter.isPlaying()) {
                    fail(entry, (PlayerFighter) fighter);
                }
            }
        }
    }

    private boolean respectedOnAttack(Entry entry, PlayerFighter player, Fighter enemy, @Nullable Object element) {
        switch (entry.challenge) {
            case ELEMENTARY:
                if (element != null && entry.element == null) {
                    entry.element = element;
                }

                return element == null || element == entry.element;

            case FOCUS:
                if (entry.target == null || entry.target.dead()) {
                    entry.target = enemy;
                }

                return enemy.equals(entry.target);

            case ELITIST:
            case UNPREDICTABLE:
                return enemy.equals(entry.target);

            case DUEL:
            case EACH_ITS_MONSTER:
                return player.equals(entry.owners.computeIfAbsent(enemy, key -> player));

            default:
                return true;
        }
    }

    private void onDie(Fighter fighter, Fighter caster) {
        if (fighter instanceof PlayerFighter) {
            for (Entry entry : running()) {
                if (entry.challenge == PvmChallenge.SURVIVOR || entry.challenge == PvmChallenge.PROTECT_MULES || !canShareKills(entry)) {
                    fail(entry, (PlayerFighter) fighter);
                }
            }
        } else if (fighter instanceof MonsterFighter) {
            final PlayerFighter killer = playerOf(caster);

            for (Entry entry : running()) {
                if (killer != null && !respectedOnKill(entry, (MonsterFighter) fighter, killer)) {
                    fail(entry, killer);
                } else if (fighter.equals(entry.target)) {
                    onTargetDie(entry, killer);
                }
            }
        }
    }

    private boolean respectedOnKill(Entry entry, MonsterFighter monster, PlayerFighter killer) {
        switch (entry.challenge) {
            case DESIGNATED_FIRST:
            case HITMAN:
                return monster.equals(entry.target);

            case CRUEL:
                return aliveMonsters().noneMatch(other -> other.level() < monster.level());

            case ORDERED:
                return aliveMonsters().noneMatch(other -> other.level() > monster.level());

            case FEMALES_KILL:
                return killer.player().spriteInfo().gender() == Gender.FEMALE;

            case MALES_KILL:
                return killer.player().spriteInfo().gender() == Gender.MALE;

            case LITTLE_ONES_FIRST:
            case MULES_FIRST:
                return players.stream().noneMatch(player -> player.level() < killer.level());

            case SHARING:
            case EACH_ITS_MONSTER:
                entry.killers.add(killer);

                return canShareKills(entry);

            default:
                return true;
        }
    }

    private void onTargetDie(Entry entry, @Nullable PlayerFighter killer) {
        switch (entry.challenge) {
            case DESIGNATED_LAST:
                // Even if it has not been killed by a player
                if (aliveMonsters().findAny().isPresent()) {
                    fail(entry, killer);
                }
                break;

            case DESIGNATED_FIRST:
            case ELITIST:
                win(entry);
                break;

            case HITMAN:
            case CRUEL:
            case ORDERED:
                changeTarget(entry);
                break;
        }
    }

    private void onFightStopped() {
        final boolean victory = !aliveMonsters().findAny().isPresent();

        for (Entry entry : running()) {
            // A monster which has not been killed by a player can be missing to share the kills
            if (victory && canShareKills(entry)) {
                win(entry);
            } else {
                fail(entry, null);
            }
        }
    }

    /**
     * For the challenges which ask a kill to each player : is it still possible ?
     */
    private boolean canShareKills(Entry entry) {
        if (entry.challenge != PvmChallenge.SHARING && entry.challenge != PvmChallenge.EACH_ITS_MONSTER) {
            return true;
        }

        final long missing = players.stream().filter(player -> !entry.killers.contains(player)).count();

        return missing <= aliveMonsters().count()
            && players.stream().noneMatch(player -> player.dead() && !entry.killers.contains(player))
        ;
    }

    private Stream<MonsterFighter> aliveMonsters() {
        return monsters.stream().filter(monster -> !monster.dead());
    }

    private @Nullable Fighter selectTarget(PvmChallenge challenge) {
        final List<MonsterFighter> alive = aliveMonsters().collect(Collectors.toList());

        if (alive.isEmpty()) {
            return null;
        }

        switch (challenge) {
            case DESIGNATED_FIRST:
            case DESIGNATED_LAST:
            case ELITIST:
            case UNPREDICTABLE:
            case HITMAN:
                return random.of(alive);

            case CRUEL:
                return Collections.min(alive, Comparator.comparingInt(MonsterFighter::level));

            case ORDERED:
                return Collections.max(alive, Comparator.comparingInt(MonsterFighter::level));

            default:
                return null;
        }
    }

    private void changeTarget(Entry entry) {
        final Fighter target = entry.target = selectTarget(entry.challenge);

        if (target != null) {
            send(new CellShown(target, target.cell().id()));
        }
    }

    private void send(Object packet) {
        players.get(0).team().send(packet);
    }

    private List<Entry> running() {
        return entries.stream().filter(entry -> entry.running).collect(Collectors.toList());
    }

    private void win(Entry entry) {
        entry.running = false;
        entry.won = true;
        send(new FightChallengeResult(entry.challenge.id(), true));
    }

    private void fail(Entry entry, @Nullable PlayerFighter culprit) {
        entry.running = false;
        send(new FightChallengeResult(entry.challenge.id(), false));

        if (culprit != null) {
            send(new Information(188, culprit.player().name()));
        }
    }

    /**
     * Get the player who controls the fighter (itself, or its invoker)
     */
    private static @Nullable PlayerFighter playerOf(Fighter fighter) {
        Fighter current = fighter;

        while (current != null && !(current instanceof PlayerFighter)) {
            current = current.invoker();
        }

        return (PlayerFighter) current;
    }

    /**
     * Spells which can be cast now, on at least one cell
     */
    private List<Spell> castable(FightTurn turn) {
        final CastConstraintValidator<Spell> validator = fight.actions().cast().validator();
        final List<Spell> spells = new ArrayList<>();

        for (Spell spell : turn.fighter().spells()) {
            for (BattlefieldCell cell : fight.map()) {
                if (validator.check(turn, spell, cell)) {
                    spells.add(spell);
                    break;
                }
            }
        }

        return spells;
    }

    /**
     * Cells on which the fighter can end its turn, including the current one
     */
    private Set<FightCell> reachable(FightCell from, int movementPoints) {
        final Set<FightCell> visited = new HashSet<>();
        List<FightCell> current = Collections.singletonList(from);

        visited.add(from);

        for (int i = 0; i < movementPoints && !current.isEmpty(); ++i) {
            final List<FightCell> next = new ArrayList<>();

            for (FightCell cell : current) {
                for (FightCell adjacent : adjacent(cell)) {
                    if (adjacent.walkable() && visited.add(adjacent)) {
                        next.add(adjacent);
                    }
                }
            }

            current = next;
        }

        return visited;
    }

    private List<FightCell> adjacent(FightCell cell) {
        return Arrays.stream(Direction.restrictedDirections())
            .map(direction -> fight.map().decoder().nextCellByDirection(cell, direction))
            .filter(Optional::isPresent)
            .map(Optional::get)
            .collect(Collectors.toList())
        ;
    }

    /**
     * Is there an ally (or an enemy) on a cell adjacent to the given one ?
     */
    private boolean isNear(FightCell cell, PlayerFighter player, boolean ally) {
        return adjacent(cell).stream()
            .map(FightCell::fighter)
            .anyMatch(fighter -> fighter != null && !fighter.equals(player) && fighter.team().equals(player.team()) == ally)
        ;
    }

    private static final class Entry {
        private final PvmChallenge challenge;
        private final int bonus;
        private final Set<Fighter> killers = new HashSet<>();
        /** Action of each player (stubborn), or player who attacks each enemy (duel) */
        private final Map<Fighter, Object> owners = new HashMap<>();

        private boolean running = true;
        private boolean won = false;
        private @Nullable Fighter target;
        private @Nullable Object element;

        private Entry(PvmChallenge challenge, int bonus) {
            this.challenge = challenge;
            this.bonus = bonus;
        }
    }
}
