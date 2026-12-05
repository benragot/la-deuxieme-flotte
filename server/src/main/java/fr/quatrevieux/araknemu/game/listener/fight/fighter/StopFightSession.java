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
 */

package fr.quatrevieux.araknemu.game.listener.fight.fighter;

import fr.quatrevieux.araknemu.core.event.EventsSubscriber;
import fr.quatrevieux.araknemu.core.event.Listener;
import fr.quatrevieux.araknemu.game.fight.event.FightFinished;
import fr.quatrevieux.araknemu.game.fight.event.FightLeaved;
import fr.quatrevieux.araknemu.game.fight.fighter.player.PlayerFighter;
import fr.quatrevieux.araknemu.game.player.characteristic.PlayerLife;

/**
 * Stop the fight session on leave or fight end, restore the life points if enabled, and save the player
 */
public final class StopFightSession implements EventsSubscriber {
    private final PlayerFighter fighter;
    private final Listener[] listeners;

    private final boolean restoreLife;
    private final boolean restoreDeadLife;

    public StopFightSession(PlayerFighter fighter) {
        this(fighter, false, false);
    }

    /**
     * @param restoreLife true to restore all life points when leaving the fight (mod), false for the vanilla behavior
     * @param restoreDeadLife true to also restore players who died in the fight. Ignored if restoreLife is false
     */
    public StopFightSession(PlayerFighter fighter, boolean restoreLife, boolean restoreDeadLife) {
        this.fighter = fighter;
        this.restoreLife = restoreLife;
        this.restoreDeadLife = restoreDeadLife;
        this.listeners = new Listener[] { new OnLeave(), new OnFinish() };
    }

    private void apply(boolean restore) {
        if (restoreLife && restore) {
            restoreLife();
        }

        fighter.player().stop(fighter);
        fighter.player().save();
    }

    /**
     * Restore all life points when leaving the fight.
     * A player who died in the fight (life = 0) stays dead, unless restoreDeadLife is enabled.
     */
    private void restoreLife() {
        final PlayerLife life = fighter.player().properties().life();

        if (restoreDeadLife || life.current() > 0) {
            life.set(life.max());
        }
    }

    @Override
    public Listener[] listeners() {
        return listeners;
    }

    public final class OnLeave implements Listener<FightLeaved> {
        @Override
        public void on(FightLeaved event) {
            // Leaving during the placement: the fight never started, so nothing was lost
            apply(fighter.fight().active());
        }

        @Override
        public Class<FightLeaved> event() {
            return FightLeaved.class;
        }
    }

    public final class OnFinish implements Listener<FightFinished> {
        @Override
        public void on(FightFinished event) {
            apply(true);
        }

        @Override
        public Class<FightFinished> event() {
            return FightFinished.class;
        }
    }
}
