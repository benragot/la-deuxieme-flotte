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

import fr.quatrevieux.araknemu.data.constant.Characteristic;
import fr.quatrevieux.araknemu.data.value.Position;
import fr.quatrevieux.araknemu.game.fight.Fight;
import fr.quatrevieux.araknemu.game.fight.FightBaseCase;
import fr.quatrevieux.araknemu.game.fight.castable.FightCastScope;
import fr.quatrevieux.araknemu.game.fight.castable.effect.Element;
import fr.quatrevieux.araknemu.game.fight.ending.EndFightResults;
import fr.quatrevieux.araknemu.game.fight.ending.reward.RewardType;
import fr.quatrevieux.araknemu.game.fight.ending.reward.drop.DropReward;
import fr.quatrevieux.araknemu.game.fight.ending.reward.drop.pvm.provider.PvmXpProvider;
import fr.quatrevieux.araknemu.game.fight.fighter.Fighter;
import fr.quatrevieux.araknemu.game.fight.fighter.PlayableFighter;
import fr.quatrevieux.araknemu.game.fight.fighter.monster.MonsterFighter;
import fr.quatrevieux.araknemu.game.fight.fighter.player.PlayerFighter;
import fr.quatrevieux.araknemu.game.fight.map.FightMap;
import fr.quatrevieux.araknemu.game.fight.state.ActiveState;
import fr.quatrevieux.araknemu.game.fight.state.FinishState;
import fr.quatrevieux.araknemu.game.fight.state.InitialiseState;
import fr.quatrevieux.araknemu.game.fight.state.NullState;
import fr.quatrevieux.araknemu.game.fight.state.PlacementState;
import fr.quatrevieux.araknemu.game.fight.state.StatesFlow;
import fr.quatrevieux.araknemu.game.fight.team.MonsterGroupTeam;
import fr.quatrevieux.araknemu.game.fight.turn.action.cast.CastFailed;
import fr.quatrevieux.araknemu.game.fight.turn.action.event.FightActionStarted;
import fr.quatrevieux.araknemu.game.fight.turn.action.factory.ActionsFactory;
import fr.quatrevieux.araknemu.game.fight.type.PvmType;
import fr.quatrevieux.araknemu.game.handler.fight.ShowChallengeTarget;
import fr.quatrevieux.araknemu.game.monster.group.MonsterGroup;
import fr.quatrevieux.araknemu.game.spell.Spell;
import fr.quatrevieux.araknemu.game.spell.SpellConstraints;
import fr.quatrevieux.araknemu.game.spell.effect.SpellEffect;
import fr.quatrevieux.araknemu.game.spell.effect.area.CellArea;
import fr.quatrevieux.araknemu.game.spell.effect.target.SpellEffectTarget;
import fr.quatrevieux.araknemu.network.game.in.fight.ChallengeTargetRequest;
import org.apache.logging.log4j.Logger;
import org.junit.jupiter.api.Test;
import org.mockito.Mockito;

import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

class PvmChallengesModuleTest extends FightBaseCase {
    private Fight fight;
    private PvmChallengesModule module;
    private PlayerFighter fighter;
    private List<Fighter> monsters;

    /**
     * Start a fight with only the given challenges
     */
    private void start(PvmChallenge... challenges) throws Exception {
        start(false, challenges);
    }

    private void start(boolean withAlly, PvmChallenge... challenges) throws Exception {
        fight = createPvmFight();
        fight.register(new CommonEffectsModule(fight));
        fight.register(new LaunchedSpellsModule(fight));

        if (withAlly) {
            fight.state(PlacementState.class).joinTeam(makePlayerFighter(other), fight.team(0));
        }

        module = new PvmChallengesModule(fight, true);
        fighter = player.fighter();
        monsters = new ArrayList<>(fight.team(1).fighters());

        // Register the listeners only, to not let the module select the challenges
        Arrays.stream(module.listeners()).forEach(fight.dispatcher()::add);
        fight.nextState();
        module.start(Arrays.asList(challenges));
        requestStack.clear();
        fight.turnList().start();
        playTurnOf(fighter);
    }

    private void playTurnOf(PlayableFighter target) {
        for (int i = 0; i < 10 && !fight.turnList().currentFighter().equals(target); ++i) {
            fight.turnList().current().get().stop();
        }

        assertEquals(target, fight.turnList().currentFighter());
    }

    private void assertRunning(PvmChallenge challenge) {
        assertFalse(has("GdKO" + challenge.id()), "Failed");
        assertFalse(has("GdOK" + challenge.id()), "Completed");
    }

    private void assertFailed(PvmChallenge challenge) {
        assertTrue(has("GdKO" + challenge.id()));
        assertEquals(1, PvmChallengesModule.bonus(fight));
    }

    private void assertCompleted(PvmChallenge challenge) {
        assertTrue(has("GdOK" + challenge.id()));
        assertEquals(1 + challenge.bonus(2) / 100d, PvmChallengesModule.bonus(fight), .001);
    }

    private boolean has(String packet) {
        return requestStack.channel.getMessages().stream().anyMatch(message -> message.toString().equals(packet));
    }

    private void killAll() {
        monsters.forEach(monster -> monster.life().kill(fighter));
    }

    @Test
    void disabledOrNotPvm() throws Exception {
        final Fight pvm = createPvmFight();
        assertEquals(0, new PvmChallengesModule(pvm, false).listeners().length);
        assertNull(pvm.attachment(PvmChallengesModule.class));
        assertEquals(1, PvmChallengesModule.bonus(pvm));

        final Fight duel = createFight(false);
        assertEquals(0, new PvmChallengesModule(duel, true).listeners().length);
        assertNull(duel.attachment(PvmChallengesModule.class));
    }

    @Test
    void shouldGiveTwoChallengesOnStart() throws Exception {
        assertEquals(2, challengesOnStart(createPvmFight()));
    }

    @Test
    void shouldGiveThreeChallengesInDungeon() throws Exception {
        final Fight dungeon = createPvmFight();
        final Field field = MonsterGroup.class.getDeclaredField("winFightTeleportPosition");
        field.setAccessible(true);
        field.set(((MonsterGroupTeam) dungeon.team(1)).group(), new Position(10340, 125));

        assertEquals(3, challengesOnStart(dungeon));
    }

    private long challengesOnStart(Fight fight) {
        fight.register(new PvmChallengesModule(fight, true));
        assertTrue(fight.state() instanceof PlacementState);
        requestStack.clear();
        fight.nextState();

        return requestStack.channel.getMessages().stream().filter(message -> message.toString().startsWith("Gd")).count();
    }

    /**
     * The order of the teams is random in game
     */
    @Test
    void shouldGiveChallengesWhenMonstersAreTheFirstTeam() throws Exception {
        final FightMap map = loadFightMap(10340);

        fight = new Fight(
            1, container.get(PvmType.class), map, new ArrayList<>(Arrays.asList(createMonsterTeam(map), createTeam0(map))),
            new StatesFlow(new NullState(), new InitialiseState(), new PlacementState(false), new ActiveState(), new FinishState()),
            container.get(Logger.class), executor, container.get(ActionsFactory.Factory.class)
        );
        fight.register(new PvmChallengesModule(fight, true));
        fight.nextState();
        requestStack.clear();
        fight.nextState();
        assertTrue(requestStack.channel.getMessages().stream().anyMatch(message -> message.toString().startsWith("Gd")));

        requestStack.clear();
        new ArrayList<>(fight.team(0).fighters()).forEach(monster -> monster.life().kill(player.fighter()));
        assertTrue(requestStack.channel.getMessages().stream().anyMatch(message -> message.toString().matches("Gd[OK][KO].*")));
    }

    @Test
    void selectGivesOnlyFeasibleAndCompatibleChallenges() throws Exception {
        start();

        final PvmChallengeFacts facts = new PvmChallengeFacts(fight);

        for (int i = 0; i < 500; ++i) {
            final List<PvmChallenge> selected = module.select(facts, 3);

            assertEquals(3, selected.size());
            assertTrue(selected.stream().allMatch(challenge -> challenge.feasible(facts)));
            assertTrue(selected.get(0).compatible(selected.get(1)));
            assertTrue(selected.get(0).compatible(selected.get(2)));
            assertTrue(selected.get(1).compatible(selected.get(2)));
        }
    }

    @Test
    void soloPlayerCannotHaveTeamChallenges() throws Exception {
        start();
        final PvmChallengeFacts facts = new PvmChallengeFacts(fight);

        for (PvmChallenge challenge : Arrays.asList(
            PvmChallenge.FEMALES_KILL, PvmChallenge.MALES_KILL, PvmChallenge.LITTLE_ONES_FIRST, PvmChallenge.MULES_FIRST, PvmChallenge.PROTECT_MULES,
            PvmChallenge.SURVIVOR, PvmChallenge.STICKY, PvmChallenge.ANCHORITE, PvmChallenge.SHARING, PvmChallenge.DUEL, PvmChallenge.EACH_ITS_MONSTER,
            PvmChallenge.BARBARIAN // No weapon
        )) {
            assertFalse(challenge.feasible(facts), challenge.name());
        }

        assertTrue(PvmChallenge.CRUEL.feasible(facts)); // levels 4 and 9
        assertTrue(PvmChallenge.HITMAN.feasible(facts));
    }

    @Test
    void monstersOfSameLevelCannotBeOrdered() throws Exception {
        start();
        final MonsterFighter monster = new PvmChallengeFacts(fight).monsters().get(0);

        final PvmChallengeFacts sameLevel = new PvmChallengeFacts(Collections.singletonList(fighter), Arrays.asList(monster, monster));
        assertFalse(PvmChallenge.CRUEL.feasible(sameLevel));
        assertFalse(PvmChallenge.ORDERED.feasible(sameLevel));

        final PvmChallengeFacts alone = new PvmChallengeFacts(Collections.singletonList(fighter), Collections.singletonList(monster));
        assertFalse(PvmChallenge.DESIGNATED_FIRST.feasible(alone));
        assertFalse(PvmChallenge.FOCUS.feasible(alone));
        assertFalse(PvmChallenge.HITMAN.feasible(alone));
    }

    @Test
    void genderChallengesNeedBothGenders() throws Exception {
        start(true);
        final PvmChallengeFacts facts = new PvmChallengeFacts(fight);
        final boolean both = player.spriteInfo().gender() != other.spriteInfo().gender();

        assertEquals(2, facts.players().size());
        assertEquals(both, PvmChallenge.FEMALES_KILL.feasible(facts));
        assertEquals(both, PvmChallenge.MALES_KILL.feasible(facts));
        assertFalse(PvmChallenge.FEMALES_KILL.feasible(new PvmChallengeFacts(Arrays.asList(fighter, fighter), facts.monsters())));
    }

    @Test
    void canWinWithOnlyIgnoresImmuneMonsters() throws Exception {
        start();
        final PvmChallengeFacts facts = new PvmChallengeFacts(fight);

        for (Element element : Element.values()) {
            if (facts.canWinWithOnly(element)) {
                monsters.get(0).characteristics().alter(element.percentResistance(), 200);
                assertFalse(facts.canWinWithOnly(element));
            }
        }

        assertFalse(PvmChallenge.ELEMENTARY.feasible(facts));
        assertFalse(PvmChallenge.STUBBORN.feasible(facts));
    }

    @Test
    void canSpend() {
        assertTrue(PvmChallengeFacts.canSpend(0, Collections.emptyList()));
        assertFalse(PvmChallengeFacts.canSpend(6, Collections.emptyList()));
        assertTrue(PvmChallengeFacts.canSpend(6, Collections.singletonList(spell(3, 0, 0))));
        assertFalse(PvmChallengeFacts.canSpend(6, Collections.singletonList(spell(3, 1, 0))));
        assertFalse(PvmChallengeFacts.canSpend(6, Collections.singletonList(spell(3, 0, 1))));
        assertTrue(PvmChallengeFacts.canSpend(7, Arrays.asList(spell(3, 1, 0), spell(4, 1, 0))));
        assertFalse(PvmChallengeFacts.canSpend(7, Arrays.asList(spell(4, 0, 0), spell(5, 0, 0))));
    }

    private Spell spell(int cost, int perTurn, int delay) {
        final Spell spell = Mockito.mock(Spell.class);
        final SpellConstraints constraints = Mockito.mock(SpellConstraints.class);

        Mockito.when(spell.apCost()).thenReturn(cost);
        Mockito.when(spell.constraints()).thenReturn(constraints);
        Mockito.when(constraints.launchPerTurn()).thenReturn(perTurn);
        Mockito.when(constraints.launchDelay()).thenReturn(delay);

        return spell;
    }

    @Test
    void petulant() throws Exception {
        start(PvmChallenge.PETULANT);
        fight.turnList().current().get().points().useActionPoints(6);
        fight.turnList().current().get().stop();
        assertRunning(PvmChallenge.PETULANT);

        // No combination of spells costs exactly the 6 AP : the turn is ignored
        playNextTurn();
        assertFalse(PvmChallenge.PETULANT.feasible(new PvmChallengeFacts(fight)));
        assertRunning(PvmChallenge.PETULANT);

        fight.turnList().current().get().stop();
        fighter.characteristics().alter(Characteristic.ACTION_POINT, fighter.spells().get(3).apCost() - 6);
        playTurnOf(fighter);
        assertTrue(PvmChallenge.PETULANT.feasible(new PvmChallengeFacts(fight)));
        fight.turnList().current().get().stop();
        assertFailed(PvmChallenge.PETULANT);
        assertTrue(has("Im0188;" + player.name()));
    }

    /**
     * The last turn must respect the conditions too, even if the fight ends before the player passes
     */
    @Test
    void lastTurnPetulant() throws Exception {
        startWithPetulantFeasible();
        fight.turnList().current().get().points().useActionPoints(1);
        killAll();
        assertFailed(PvmChallenge.PETULANT);
    }

    @Test
    void lastTurnPetulantRespected() throws Exception {
        startWithPetulantFeasible();
        fight.turnList().current().get().points().useActionPoints(fight.turnList().current().get().points().actionPoints());
        killAll();
        assertCompleted(PvmChallenge.PETULANT);
    }

    private void startWithPetulantFeasible() throws Exception {
        start(PvmChallenge.PETULANT);
        fight.turnList().current().get().points().useActionPoints(6);
        fight.turnList().current().get().stop();
        fighter.characteristics().alter(Characteristic.ACTION_POINT, fighter.spells().get(3).apCost() - 6);
        playTurnOf(fighter);
    }

    @Test
    void lastTurnMoves() throws Exception {
        start(PvmChallenge.ZOMBIE, PvmChallenge.STATUE, PvmChallenge.NOMAD);
        fight.turnList().current().get().points().useMovementPoints(1);
        fighter.move(fight.map().get(198));
        killAll();
        assertTrue(has("GdOK1"));
        assertTrue(has("GdKO2"));
        assertTrue(has("GdKO8")); // 2 MP left
    }

    @Test
    void monstersKilledDuringTheirOwnTurnDoNotCheckThePlayerTurn() throws Exception {
        start(PvmChallenge.NOMAD);
        fight.turnList().current().get().points().useMovementPoints(3);
        fight.turnList().current().get().stop();
        assertTrue(fight.turnList().currentFighter() instanceof MonsterFighter);
        killAll();
        assertCompleted(PvmChallenge.NOMAD);
    }

    @Test
    void zombieFailsAsSoonAsTheSecondMovementPointIsUsed() throws Exception {
        start(PvmChallenge.ZOMBIE);
        fight.turnList().current().get().points().useMovementPoints(1);
        assertRunning(PvmChallenge.ZOMBIE);
        fight.turnList().current().get().points().useMovementPoints(1);
        assertFailed(PvmChallenge.ZOMBIE);
    }

    @Test
    void designatedLastKilledFirstByAMonster() throws Exception {
        start(PvmChallenge.DESIGNATED_LAST);
        final Fighter target = target(PvmChallenge.DESIGNATED_LAST);

        target.life().kill(target);
        assertFailed(PvmChallenge.DESIGNATED_LAST);
    }

    @Test
    void designatedLastKilledLast() throws Exception {
        start(PvmChallenge.DESIGNATED_LAST);
        final Fighter target = target(PvmChallenge.DESIGNATED_LAST);

        monsters.stream().filter(monster -> !monster.equals(target)).forEach(monster -> monster.life().kill(fighter));
        assertRunning(PvmChallenge.DESIGNATED_LAST);
        target.life().kill(fighter);
        assertCompleted(PvmChallenge.DESIGNATED_LAST);
    }

    @Test
    void sharingFailsIfAMonsterIsNotKilledByAPlayer() throws Exception {
        start(true, PvmChallenge.SHARING);
        monsters.get(0).life().kill(fighter);
        monsters.get(1).life().kill(monsters.get(1));
        assertFailed(PvmChallenge.SHARING);
    }

    @Test
    void keepPoints() throws Exception {
        start(PvmChallenge.KEEP_MOVEMENT_POINTS, PvmChallenge.KEEP_ACTION_POINTS, PvmChallenge.KEEP_SIGHT);
        apply(fighter, 169, 1, false); // On itself
        apply(monsters.get(0), 100, 0, false);
        assertRunning(PvmChallenge.KEEP_MOVEMENT_POINTS);
        apply(monsters.get(0), 169, 1, false);
        assertTrue(has("GdKO21"));
        assertRunning(PvmChallenge.KEEP_ACTION_POINTS);
        apply(monsters.get(0), 168, 1, true); // Trap or glyph
        assertTrue(has("GdKO22"));
        assertRunning(PvmChallenge.KEEP_SIGHT);
        apply(monsters.get(0), 116, 1, false);
        assertFailed(PvmChallenge.KEEP_SIGHT);
    }

    @Test
    void poisonIsAnAttack() throws Exception {
        start(PvmChallenge.FOCUS, PvmChallenge.ELEMENTARY);
        apply(monsters.get(0), 96, 3, false);
        apply(monsters.get(0), 96, 3, false);
        apply(monsters.get(1), 97, 3, true); // Traps are not aimed at someone
        assertRunning(PvmChallenge.FOCUS);
        assertRunning(PvmChallenge.ELEMENTARY);
        apply(monsters.get(0), 97, 3, false);
        assertTrue(has("GdKO20"));
        assertRunning(PvmChallenge.FOCUS);
        apply(monsters.get(1), 96, 3, false);
        assertFailed(PvmChallenge.FOCUS);
    }

    /**
     * Apply a spell with a single effect
     */
    private void apply(Fighter target, int effectId, int duration, boolean indirect) {
        final SpellEffect effect = Mockito.mock(SpellEffect.class);
        final Spell spell = Mockito.mock(Spell.class);
        final SpellConstraints constraints = Mockito.mock(SpellConstraints.class);

        Mockito.when(effect.effect()).thenReturn(effectId);
        Mockito.when(effect.duration()).thenReturn(duration);
        Mockito.when(effect.min()).thenReturn(1);
        Mockito.when(effect.area()).thenReturn(new CellArea());
        Mockito.when(effect.target()).thenReturn(SpellEffectTarget.DEFAULT);
        Mockito.when(spell.constraints()).thenReturn(constraints);

        fight.effects().apply(indirect
            ? FightCastScope.fromCell(spell, fighter, target.cell(), target.cell(), Collections.singletonList(effect))
            : FightCastScope.simple(spell, fighter, target.cell(), Collections.singletonList(effect))
        );
    }

    @Test
    void versatile() throws Exception {
        start(PvmChallenge.VERSATILE);
        cast(3);
        assertRunning(PvmChallenge.VERSATILE);

        playNextTurn();
        cast(3);
        assertRunning(PvmChallenge.VERSATILE);
        fight.turnList().current().get().points().addActionPoints(10);
        cast(3);
        assertFailed(PvmChallenge.VERSATILE);
    }

    private void cast(int spellId) {
        final Spell spell = fighter.spells().get(spellId);

        fight.dispatch(new FightActionStarted(
            fight.actions().cast().create(fighter, spell, fighter.cell()),
            new CastFailed(fighter, spell)
        ));
    }

    private void playNextTurn() {
        fight.turnList().current().get().stop();
        playTurnOf(fighter);
    }

    @Test
    void barbarianAndStubborn() throws Exception {
        start(PvmChallenge.BARBARIAN, PvmChallenge.STUBBORN);
        cast(3);
        assertTrue(has("GdKO9"));
        assertRunning(PvmChallenge.STUBBORN);
        cast(3);
        assertRunning(PvmChallenge.STUBBORN);
        cast(6);
        assertFailed(PvmChallenge.STUBBORN);
    }

    @Test
    void zombieAndNomad() throws Exception {
        start(PvmChallenge.ZOMBIE, PvmChallenge.NOMAD);
        fight.turnList().current().get().points().useMovementPoints(1);
        fight.turnList().current().get().stop();
        assertRunning(PvmChallenge.ZOMBIE);
        assertTrue(has("GdKO8")); // 2 MP left

        playTurnOf(fighter);
        fight.turnList().current().get().points().useMovementPoints(3);
        fight.turnList().current().get().stop();
        assertFailed(PvmChallenge.ZOMBIE);
    }

    @Test
    void zombieWithoutMovementPointsIsExcused() throws Exception {
        start(PvmChallenge.ZOMBIE);
        fight.turnList().current().get().points().useMovementPoints(1);
        fighter.characteristics().alter(Characteristic.MOVEMENT_POINT, -10);
        playNextTurn();
        playNextTurn();
        assertRunning(PvmChallenge.ZOMBIE);
    }

    @Test
    void statue() throws Exception {
        start(PvmChallenge.STATUE);
        playNextTurn();
        assertRunning(PvmChallenge.STATUE);
        fighter.move(fight.map().get(198));
        fight.turnList().current().get().stop();
        assertFailed(PvmChallenge.STATUE);
    }

    @Test
    void faintheartedAndBold() throws Exception {
        start(PvmChallenge.FAINTHEARTED, PvmChallenge.BOLD);
        monsters.get(0).move(fight.map().get(198));
        monsters.get(1).move(fight.map().get(170));
        fighter.move(fight.map().get(183)); // Adjacent to 198
        playNextTurn();

        assertTrue(has("GdKO40"));
        assertRunning(PvmChallenge.BOLD);
    }

    @Test
    void untouchable() throws Exception {
        start(PvmChallenge.UNTOUCHABLE);
        fighter.life().damage(monsters.get(0), 1);
        assertFailed(PvmChallenge.UNTOUCHABLE);
    }

    @Test
    void incurable() throws Exception {
        start(PvmChallenge.INCURABLE);
        fighter.life().damage(monsters.get(0), 10);
        fighter.life().heal(fighter, 1, Element.WATER); // Steal life
        assertRunning(PvmChallenge.INCURABLE);
        fighter.life().heal(fighter, 1);
        assertFailed(PvmChallenge.INCURABLE);
    }

    @Test
    void cruelAndOrdered() throws Exception {
        start(PvmChallenge.CRUEL, PvmChallenge.ORDERED);
        monsters.get(0).life().kill(fighter); // lowest level
        assertRunning(PvmChallenge.CRUEL);
        assertTrue(has("GdKO25"));
        assertTrue(has("Gf" + monsters.get(1).id() + "|" + monsters.get(1).cell().id()));
        monsters.get(1).life().kill(fighter);
        assertCompleted(PvmChallenge.CRUEL);
    }

    @Test
    void designatedTarget() throws Exception {
        start(PvmChallenge.DESIGNATED_FIRST);
        final Fighter target = target(PvmChallenge.DESIGNATED_FIRST);

        target.life().kill(fighter);
        assertCompleted(PvmChallenge.DESIGNATED_FIRST);
    }

    @Test
    void designatedTargetNotFirst() throws Exception {
        start(PvmChallenge.DESIGNATED_FIRST, PvmChallenge.ELITIST);
        final Fighter target = target(PvmChallenge.DESIGNATED_FIRST);

        monsters.stream().filter(monster -> !monster.equals(target)).findFirst().get().life().kill(fighter);
        assertTrue(has("GdKO3"));
    }

    private Fighter target(PvmChallenge challenge) throws Exception {
        requestStack.clear();
        new ShowChallengeTarget().handle(session, fight, fighter, new ChallengeTargetRequest.Parser().parse(Integer.toString(challenge.id())));

        return monsters.stream().filter(monster -> has("Gf" + monster.id() + "|" + monster.cell().id())).findFirst().get();
    }

    @Test
    void focus() throws Exception {
        start(PvmChallenge.FOCUS);
        monsters.get(0).life().damage(fighter, 1);
        monsters.get(0).life().damage(fighter, 1);
        assertRunning(PvmChallenge.FOCUS);
        monsters.get(1).life().damage(fighter, 1);
        assertFailed(PvmChallenge.FOCUS);
    }

    @Test
    void elementary() throws Exception {
        start(PvmChallenge.ELEMENTARY);
        monsters.get(0).life().damage(fighter, 1, 1, Element.FIRE);
        monsters.get(0).life().damage(fighter, 1, 1, Element.FIRE);
        assertRunning(PvmChallenge.ELEMENTARY);
        monsters.get(0).life().damage(fighter, 1, 1, Element.WATER);
        assertFailed(PvmChallenge.ELEMENTARY);
    }

    @Test
    void sharing() throws Exception {
        start(true, PvmChallenge.SHARING);
        monsters.get(0).life().kill(fighter);
        assertRunning(PvmChallenge.SHARING);
        monsters.get(1).life().kill(other.fighter());
        assertCompleted(PvmChallenge.SHARING);
    }

    @Test
    void sharingFailedAsSoonAsImpossible() throws Exception {
        start(true, PvmChallenge.SHARING, PvmChallenge.SURVIVOR);
        killAll();
        assertTrue(has("GdKO44"));
        assertTrue(has("GdOK33"));
    }

    @Test
    void survivor() throws Exception {
        start(true, PvmChallenge.SURVIVOR);
        other.fighter().life().kill(monsters.get(0));
        assertFailed(PvmChallenge.SURVIVOR);
    }

    @Test
    void completedChallengeIncreasesTheExperience() throws Exception {
        start(PvmChallenge.STATUE);
        final EndFightResults results = new EndFightResults(fight, Collections.singletonList(fighter), monsters);
        final long base = xp(results);

        killAll();
        assertCompleted(PvmChallenge.STATUE);
        assertTrue(base > 0);
        assertEquals(base * 1.39, xp(results), 3); // 35% + 2 x 2%
    }

    private long xp(EndFightResults results) {
        final DropReward reward = new DropReward(RewardType.WINNER, fighter, Collections.emptyList());
        new PvmXpProvider().initialize(results).provide(reward);

        return reward.xp();
    }
}
