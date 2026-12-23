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

package fr.quatrevieux.araknemu.game.handler.basic;

import fr.quatrevieux.araknemu.core.dbal.repository.EntityNotFoundException;
import fr.quatrevieux.araknemu.core.network.exception.ErrorPacket;
import fr.quatrevieux.araknemu.core.network.parser.PacketHandler;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.map.ExplorationMap;
import fr.quatrevieux.araknemu.game.exploration.map.GeolocationService;
import fr.quatrevieux.araknemu.game.exploration.map.TravelService;
import fr.quatrevieux.araknemu.network.game.GameSession;
import fr.quatrevieux.araknemu.network.game.in.basic.AskTravel;
import fr.quatrevieux.araknemu.network.game.out.basic.TravelStep;

import java.util.function.Predicate;

/**
 * Give the next walk to reach a world map position (mod La Deuxième Flotte)
 * The client performs it like any other move, then asks again on the next map
 *
 * Disabled by default (player.travel) : every position is unreachable, like during a fight
 */
public final class Travel implements PacketHandler<GameSession, AskTravel> {
    private final TravelService service;
    private final GeolocationService geolocation;
    private final boolean enabled;

    public Travel(TravelService service, GeolocationService geolocation, boolean enabled) {
        this.service = service;
        this.geolocation = geolocation;
        this.enabled = enabled;
    }

    @Override
    public void handle(GameSession session, AskTravel packet) {
        final ExplorationPlayer exploration = session.exploration();
        final ExplorationMap map = exploration == null ? null : exploration.map();

        if (!enabled || exploration == null || map == null) {
            throw new ErrorPacket(TravelStep.UNREACHABLE);
        }

        final boolean indoor;

        try {
            // A house or an underground often has the same position as the map above : go outside if there is one
            indoor = geolocation.find(
                packet.geolocation(),
                new GeolocationService.GeolocationContext().superArea(packet.superarea())
            ).indoor();
        } catch (EntityNotFoundException e) {
            throw new ErrorPacket(TravelStep.UNREACHABLE);
        }

        final Predicate<ExplorationMap> isTarget = candidate ->
            candidate.geolocation().equals(packet.geolocation())
            && candidate.subArea().area().superarea() == packet.superarea()
            && candidate.indoor() == indoor
        ;

        if (isTarget.test(map)) {
            session.send(TravelStep.ARRIVED);
            return;
        }

        session.send(
            service.nextPath(exploration.cell(), isTarget)
                .map(path -> new TravelStep(path.encode()))
                .orElse(TravelStep.UNREACHABLE)
        );
    }

    @Override
    public Class<AskTravel> packet() {
        return AskTravel.class;
    }
}
