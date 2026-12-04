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

package fr.quatrevieux.araknemu.game.handler.fight;

import fr.quatrevieux.araknemu.game.fight.Fight;
import fr.quatrevieux.araknemu.game.fight.fighter.player.PlayerFighter;
import fr.quatrevieux.araknemu.game.fight.module.ClientTurnReadyModule;
import fr.quatrevieux.araknemu.game.handler.AbstractFightingPacketHandler;
import fr.quatrevieux.araknemu.network.game.GameSession;
import fr.quatrevieux.araknemu.network.game.in.fight.TurnReadyAcknowledge;

/**
 * The client has played all the actions of the ended turn
 * Ignored if the wait for clients is disabled, or if the player is no longer in fight
 */
public final class AcknowledgeTurnReady extends AbstractFightingPacketHandler<TurnReadyAcknowledge> {
    @Override
    protected void handle(GameSession session, Fight fight, PlayerFighter fighter, TurnReadyAcknowledge packet) {
        final ClientTurnReadyModule readiness = fight.attachment(ClientTurnReadyModule.class);

        if (readiness != null) {
            readiness.ready(fighter);
        }
    }

    @Override
    protected void handleNotInFight(GameSession session, TurnReadyAcknowledge packet) {
        // Late acknowledge, sent after the end of the fight : ignore
    }

    @Override
    public Class<TurnReadyAcknowledge> packet() {
        return TurnReadyAcknowledge.class;
    }
}
