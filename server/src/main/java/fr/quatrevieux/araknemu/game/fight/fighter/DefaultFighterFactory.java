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

package fr.quatrevieux.araknemu.game.fight.fighter;

import fr.quatrevieux.araknemu.core.event.Dispatcher;
import fr.quatrevieux.araknemu.game.fight.fighter.event.PlayerFighterCreated;
import fr.quatrevieux.araknemu.game.fight.fighter.monster.MonsterFighter;
import fr.quatrevieux.araknemu.game.fight.fighter.player.PlayerFighter;
import fr.quatrevieux.araknemu.game.fight.team.FightTeam;
import fr.quatrevieux.araknemu.game.listener.fight.SendFightJoined;
import fr.quatrevieux.araknemu.game.listener.fight.fighter.LeaveOnDisconnect;
import fr.quatrevieux.araknemu.game.listener.fight.fighter.SendFightLeaved;
import fr.quatrevieux.araknemu.game.listener.fight.fighter.SendSpellBoosted;
import fr.quatrevieux.araknemu.game.listener.fight.fighter.SendStats;
import fr.quatrevieux.araknemu.game.listener.fight.fighter.StopFightSession;
import fr.quatrevieux.araknemu.game.monster.Monster;
import fr.quatrevieux.araknemu.game.player.GamePlayer;

import java.util.concurrent.atomic.AtomicInteger;

/**
 * Default implementation of the fighter factory
 */
public final class DefaultFighterFactory implements FighterFactory {
    private static final int MIN_ID = -1_000_000_000;

    private final Dispatcher dispatcher;
    private final AtomicInteger lastId = new AtomicInteger();
    private final int minId;
    private final boolean restoreLife;
    private final boolean restoreDeadLife;
    private final int maxPlayerResistance;

    public DefaultFighterFactory(Dispatcher dispatcher) {
        this(dispatcher, false, false);
    }

    public DefaultFighterFactory(Dispatcher dispatcher, boolean restoreLife, boolean restoreDeadLife) {
        this(dispatcher, MIN_ID, restoreLife, restoreDeadLife);
    }

    public DefaultFighterFactory(Dispatcher dispatcher, int minId) {
        this(dispatcher, minId, false, false);
    }

    public DefaultFighterFactory(Dispatcher dispatcher, int minId, boolean restoreLife, boolean restoreDeadLife) {
        this(dispatcher, minId, restoreLife, restoreDeadLife, 0);
    }

    public DefaultFighterFactory(Dispatcher dispatcher, boolean restoreLife, boolean restoreDeadLife, int maxPlayerResistance) {
        this(dispatcher, MIN_ID, restoreLife, restoreDeadLife, maxPlayerResistance);
    }

    /**
     * @param maxPlayerResistance Maximum percent resistance of a player fighter (0 for no limit)
     */
    public DefaultFighterFactory(Dispatcher dispatcher, int minId, boolean restoreLife, boolean restoreDeadLife, int maxPlayerResistance) {
        this.maxPlayerResistance = maxPlayerResistance;
        this.dispatcher = dispatcher;
        this.minId = minId;
        this.restoreLife = restoreLife;
        this.restoreDeadLife = restoreDeadLife;
    }

    @Override
    public PlayerFighter create(GamePlayer player) {
        final PlayerFighter fighter = new PlayerFighter(player, maxPlayerResistance);

        fighter.dispatcher().add(new SendFightJoined(fighter));
        fighter.dispatcher().register(new StopFightSession(fighter, restoreLife, restoreDeadLife));
        fighter.dispatcher().add(new SendFightLeaved(fighter));
        fighter.dispatcher().add(new LeaveOnDisconnect(fighter));
        fighter.dispatcher().add(new SendStats(fighter));
        fighter.dispatcher().add(new SendSpellBoosted(fighter));

        dispatcher.dispatch(new PlayerFighterCreated(fighter));

        return fighter;
    }

    @Override
    public Fighter create(Monster monster, FightTeam team) {
        return generate(id -> new MonsterFighter(id, monster, team));
    }

    @Override
    public Fighter generate(FighterGenerator generator) {
        final int id = lastId.updateAndGet(last -> {
            final int next = last - 1;

            return next < minId ? -1 : next;
        });

        return generator.create(id);
    }
}
