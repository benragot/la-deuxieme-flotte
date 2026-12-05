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

import fr.quatrevieux.araknemu.core.event.Listener;
import fr.quatrevieux.araknemu.game.fight.Fight;
import fr.quatrevieux.araknemu.game.fight.fighter.Fighter;
import fr.quatrevieux.araknemu.game.fight.fighter.player.PlayerFighter;
import fr.quatrevieux.araknemu.network.game.out.fight.turn.TurnReady;
import org.checkerframework.checker.nullness.qual.Nullable;

import java.time.Duration;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ScheduledFuture;

/**
 * Wait for the clients to play all the actions of the ended turn before starting the next one
 *
 * Like the official server, "GTR[fighter id]" is sent after the end of the turn.
 * The client puts the acknowledge at the end of the action queue of this fighter, and sends "GT" when it's reached.
 * The next turn starts when all player fighters have answered, or when the timeout expires.
 *
 * Without this wait, the "GTM" of the next turn clears the action queues of the client:
 * the queued damage messages are lost, and a running move is teleported to its target while still interpolating.
 *
 * The module is only attached to the fight if the timeout is positive (see {@link Fight#attachment(Class)}).
 */
public final class ClientTurnReadyModule implements FightModule {
    private final Fight fight;
    private final Duration timeout;
    private static final int MAX_LATE = 3;

    private final Set<PlayerFighter> waiting = new HashSet<>();
    /** Number of "GT" still expected from a client which missed a timeout : they must not release a later wait */
    private final Map<PlayerFighter, Integer> late = new HashMap<>();
    private @Nullable Runnable next;
    private @Nullable ScheduledFuture<?> timer;

    /**
     * @param fight The fight
     * @param timeout Maximum wait duration, in milliseconds. 0 to disable the module.
     */
    public ClientTurnReadyModule(Fight fight, int timeout) {
        this.fight = fight;
        this.timeout = Duration.ofMillis(timeout);

        if (timeout > 0) {
            fight.attach(this);
        }
    }

    @Override
    public Listener[] listeners() {
        return new Listener[0];
    }

    /**
     * Send the "GTR" packet and wait for the clients before calling next
     * If there is no player to wait for, next is called immediately
     *
     * @param ended The fighter whose turn has ended
     * @param next Action to perform when all clients are ready
     */
    public void await(Fighter ended, Runnable next) {
        release(); // Should not happen, but never keep two pending turns

        for (Fighter fighter : fight.fighters()) {
            if (fighter instanceof PlayerFighter) {
                waiting.add((PlayerFighter) fighter);
            }
        }

        if (waiting.isEmpty() || !fight.alive()) {
            waiting.clear();
            next.run();
            return;
        }

        this.next = next;
        fight.send(new TurnReady(ended));
        timer = fight.schedule(this::timeout, timeout);
    }

    /**
     * The client of the fighter has played all actions
     */
    public void ready(PlayerFighter fighter) {
        // Players who left the fight will never answer
        late.keySet().retainAll(fight.fighters().all());

        final Integer debt = late.get(fighter);

        // This "GT" answers to a previous turn, for which the timeout has already expired
        if (debt != null) {
            if (debt <= 1) {
                late.remove(fighter);
            } else {
                late.put(fighter, debt - 1);
            }

            return;
        }

        if (!waiting.remove(fighter)) {
            return;
        }

        waiting.retainAll(fight.fighters().all());

        if (waiting.isEmpty()) {
            release();
        }
    }

    /**
     * Is the module waiting for a client ?
     */
    public boolean waiting() {
        return next != null;
    }

    /**
     * The timer has expired : remember the clients which did not answer, then start the next turn
     */
    private void timeout() {
        for (PlayerFighter fighter : waiting) {
            late.merge(fighter, 1, (old, one) -> Math.min(MAX_LATE, old + one));
        }

        release();
    }

    /**
     * Stop the wait, and start the next turn
     */
    private void release() {
        final Runnable next = this.next;
        final ScheduledFuture<?> timer = this.timer;

        this.next = null;
        this.timer = null;
        waiting.clear();

        if (timer != null) {
            timer.cancel(false);
        }

        if (next != null) {
            next.run();
        }
    }
}
