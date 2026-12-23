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

import fr.arakne.utils.maps.path.Decoder;
import fr.arakne.utils.maps.path.Path;
import fr.quatrevieux.araknemu.core.network.exception.ErrorPacket;
import fr.quatrevieux.araknemu.data.value.Geolocation;
import fr.quatrevieux.araknemu.data.world.entity.environment.MapTrigger;
import fr.quatrevieux.araknemu.game.GameBaseCase;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.map.ExplorationMap;
import fr.quatrevieux.araknemu.game.exploration.map.ExplorationMapService;
import fr.quatrevieux.araknemu.game.exploration.map.TravelService;
import fr.quatrevieux.araknemu.game.exploration.map.cell.ExplorationMapCell;
import fr.quatrevieux.araknemu.network.game.in.basic.AskTravel;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

class TravelTest extends GameBaseCase {
    private ExplorationPlayer player;
    private Travel handler;

    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();

        // 10300 -> 10540 -> 10340 (3, 6), and a teleport on the same map, right next to the player
        dataSet.pushTrigger(new MapTrigger(10300, 336, 0, "10540,250", ""));
        dataSet.pushTrigger(new MapTrigger(10300, 294, 0, "10300,336", ""));
        dataSet.pushTrigger(new MapTrigger(10540, 280, 0, "10340,250", ""));

        player = explorationPlayer();
        player.changeCell(279);
        requestStack.clear();
        handler = new Travel(container.get(TravelService.class), true);
    }

    private AskTravel to(int x, int y) {
        return new AskTravel(new Geolocation(x, y), player.map().subArea().area().superarea());
    }

    private Path<ExplorationMapCell> receivedPath() throws Exception {
        final String packet = requestStack.channel.getMessages().peek().toString();

        assertTrue(packet.startsWith("BaG"));

        return new Decoder<>(player.map()).decode(packet.substring(3), player.cell());
    }

    @Test
    void shouldWalkToTheTriggerOfEachMap() throws Exception {
        final AskTravel packet = to(3, 6);

        handler.handle(session, player, packet);
        final Path<ExplorationMapCell> path = receivedPath();
        assertEquals(336, path.target().id());
        assertTrue(path.stream().noneMatch(step -> step.cell().id() == 294));

        final ExplorationMap next = container.get(ExplorationMapService.class).load(10540);
        player.changeMap(next, 250);
        handler.handle(session, player, packet);
        assertEquals(280, receivedPath().target().id());

        player.changeMap(container.get(ExplorationMapService.class).load(10340), 250);
        handler.handle(session, player, packet);
        requestStack.assertLast("BaGK");
    }

    @Test
    void unreachable() {
        handler.handle(session, player, to(99, 99));
        requestStack.assertLast("BaGE");

        // Same position, but on another super area
        handler.handle(session, player, new AskTravel(new Geolocation(3, 6), 42));
        requestStack.assertLast("BaGE");
    }

    @Test
    void disabledByDefault() {
        assertThrows(ErrorPacket.class, () -> handlePacket(to(3, 6)));
    }

    @Test
    void parse() throws Exception {
        final AskTravel packet = new AskTravel.Parser().parse("-3,12,10");

        assertEquals(new Geolocation(-3, 12), packet.geolocation());
        assertEquals(10, packet.superarea());
    }
}
