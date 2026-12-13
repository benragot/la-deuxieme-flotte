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
import fr.quatrevieux.araknemu.game.fight.module.PvmChallengesModule;
import fr.quatrevieux.araknemu.game.handler.AbstractFightingPacketHandler;
import fr.quatrevieux.araknemu.network.game.GameSession;
import fr.quatrevieux.araknemu.network.game.in.fight.ChallengeTargetRequest;

/**
 * Show the target of a challenge to the player
 *
 * @see PvmChallengesModule#showTarget(PlayerFighter, int)
 */
public final class ShowChallengeTarget extends AbstractFightingPacketHandler<ChallengeTargetRequest> {
    @Override
    public void handle(GameSession session, Fight fight, PlayerFighter fighter, ChallengeTargetRequest packet) throws Exception {
        final PvmChallengesModule challenges = fight.attachment(PvmChallengesModule.class);

        if (challenges != null) {
            challenges.showTarget(fighter, packet.challengeId());
        }
    }

    @Override
    public Class<ChallengeTargetRequest> packet() {
        return ChallengeTargetRequest.class;
    }
}
