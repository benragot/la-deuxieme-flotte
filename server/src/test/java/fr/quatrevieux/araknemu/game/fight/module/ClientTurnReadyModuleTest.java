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

import fr.quatrevieux.araknemu.game.fight.Fight;
import fr.quatrevieux.araknemu.game.fight.FightBaseCase;
import fr.quatrevieux.araknemu.game.fight.state.PlacementState;
import fr.quatrevieux.araknemu.game.fight.turn.FightTurn;
import fr.quatrevieux.araknemu.game.handler.fight.AcknowledgeTurnReady;
import fr.quatrevieux.araknemu.game.handler.fight.EndFighterTurn;
import fr.quatrevieux.araknemu.network.game.in.fight.TurnEnd;
import fr.quatrevieux.araknemu.network.game.in.fight.TurnReadyAcknowledge;
import fr.quatrevieux.araknemu.network.game.out.account.Stats;
import fr.quatrevieux.araknemu.network.game.out.fight.turn.FinishTurn;
import fr.quatrevieux.araknemu.network.game.out.fight.turn.StartTurn;
import fr.quatrevieux.araknemu.network.game.out.fight.turn.TurnMiddle;
import fr.quatrevieux.araknemu.network.game.out.fight.turn.TurnReady;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

class ClientTurnReadyModuleTest extends FightBaseCase {
    private Fight fight;

    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();
    }

    @Test
    void defaultConfigurationIsDisabled() throws Exception {
        fight = createFight();
        assertEquals(0, configuration.fight().clientTurnReadyTimeout());
        assertNull(fight.attachment(ClientTurnReadyModule.class));
    }

    @Test
    void disabledShouldNotAttach() throws Exception {
        fight = createFight();
        new ClientTurnReadyModule(fight, 0);

        assertNull(fight.attachment(ClientTurnReadyModule.class));
    }

    @Test
    void disabledShouldStartNextTurnImmediately() throws Exception {
        fight = createFight();
        new ClientTurnReadyModule(fight, 0);
        startFight();

        FightTurn turn = player.fighter().turn();
        new EndFighterTurn().handle(session, new TurnEnd());

        assertSame(other.fighter(), fight.turnList().current().get().fighter());
        requestStack.assertAll(
            new FinishTurn(turn),
            new TurnMiddle(fight.fighters()),
            new Stats(player.fighter().properties()),
            new StartTurn(other.fighter().turn())
        );
    }

    @Test
    void shouldWaitForAllPlayersBeforeNextTurn() throws Exception {
        fight = createFight();
        ClientTurnReadyModule module = new ClientTurnReadyModule(fight, 10000);
        assertSame(module, fight.attachment(ClientTurnReadyModule.class));
        startFight();

        FightTurn turn = player.fighter().turn();
        new EndFighterTurn().handle(session, new TurnEnd());

        requestStack.assertAll(
            new FinishTurn(turn),
            new TurnReady(player.fighter())
        );
        assertTrue(module.waiting());
        assertSame(turn, fight.turnList().current().get());
        assertFalse(turn.active());

        requestStack.clear();
        new AcknowledgeTurnReady().handle(session, new TurnReadyAcknowledge());

        // other player has not answered yet
        assertTrue(module.waiting());
        requestStack.assertEmpty();

        module.ready(other.fighter());

        assertFalse(module.waiting());
        assertSame(other.fighter(), fight.turnList().current().get().fighter());
        requestStack.assertAll(
            new TurnMiddle(fight.fighters()),
            new Stats(player.fighter().properties()),
            new StartTurn(other.fighter().turn())
        );
    }

    @Test
    void sameAcknowledgeTwiceShouldBeIgnored() throws Exception {
        fight = createFight();
        ClientTurnReadyModule module = new ClientTurnReadyModule(fight, 10000);
        startFight();

        new EndFighterTurn().handle(session, new TurnEnd());

        module.ready(player.fighter());
        module.ready(player.fighter());

        assertTrue(module.waiting());
        assertSame(player.fighter(), fight.turnList().current().get().fighter());
    }

    @Test
    void timeoutShouldStartNextTurn() throws Exception {
        fight = createFight();
        ClientTurnReadyModule module = new ClientTurnReadyModule(fight, 50);
        startFight();

        new EndFighterTurn().handle(session, new TurnEnd());
        assertTrue(module.waiting());

        Thread.sleep(300);

        assertFalse(module.waiting());
        assertSame(other.fighter(), fight.turnList().current().get().fighter());
    }

    @Test
    void lateAcknowledgeShouldNotReleaseNextWait() throws Exception {
        fight = createFight();
        ClientTurnReadyModule module = new ClientTurnReadyModule(fight, 50);
        startFight();

        // First turn end : nobody answers, the timeout releases the wait
        new EndFighterTurn().handle(session, new TurnEnd());
        Thread.sleep(300);
        assertFalse(module.waiting());
        assertSame(other.fighter(), fight.turnList().current().get().fighter());

        // Second wait, long enough to be observed
        ClientTurnReadyModule slow = module;
        module.await(other.fighter(), () -> {});
        assertTrue(slow.waiting());

        // Late "GT" of the first wait : ignored
        module.ready(player.fighter());
        module.ready(other.fighter());
        assertTrue(module.waiting());

        // "GT" of the second wait : releases
        module.ready(player.fighter());
        module.ready(other.fighter());
        assertFalse(module.waiting());
    }

    @Test
    void fightStoppedDuringWaitShouldNotStartNextTurn() throws Exception {
        fight = createFight();
        ClientTurnReadyModule module = new ClientTurnReadyModule(fight, 10000);
        startFight();

        FightTurn turn = player.fighter().turn();
        new EndFighterTurn().handle(session, new TurnEnd());
        fight.turnList().stop();

        module.ready(player.fighter());
        module.ready(other.fighter());

        assertFalse(module.waiting());
        assertFalse(fight.turnList().current().isPresent() && fight.turnList().current().get() != turn);
    }

    @Test
    void acknowledgeWithoutWaitShouldBeIgnored() throws Exception {
        fight = createFight();
        new ClientTurnReadyModule(fight, 10000);
        startFight();
        requestStack.clear();

        new AcknowledgeTurnReady().handle(session, new TurnReadyAcknowledge());

        assertSame(player.fighter(), fight.turnList().current().get().fighter());
        requestStack.assertEmpty();
    }

    @Test
    void acknowledgeNotInFightShouldBeIgnored() throws Exception {
        handlePacket(new TurnReadyAcknowledge());
        requestStack.assertEmpty();
    }

    @Test
    void parser() throws Exception {
        fight = createFight();
        assertEquals("GT", new TurnReadyAcknowledge.Parser().code());
        assertEquals("GTR" + player.fighter().id(), new TurnReady(player.fighter()).toString());
    }

    private void startFight() {
        fight.state(PlacementState.class).startFight();
        fight.turnList().start();
        requestStack.clear();
    }
}
