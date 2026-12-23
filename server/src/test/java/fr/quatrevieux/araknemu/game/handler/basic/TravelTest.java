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
import fr.quatrevieux.araknemu.game.exploration.map.GeolocationService;
import fr.quatrevieux.araknemu.game.exploration.map.TravelService;
import fr.quatrevieux.araknemu.game.exploration.map.cell.ExplorationMapCell;
import fr.quatrevieux.araknemu.network.game.in.basic.AskTravel;
import fr.quatrevieux.araknemu.network.game.out.basic.TravelStep;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.Collections;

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

        // 10300 <-> 10540 <-> 10340 (3, 6), and a teleport on the same map, right next to the player
        dataSet.pushTrigger(new MapTrigger(10300, 336, 0, "10540,250", ""));
        dataSet.pushTrigger(new MapTrigger(10300, 294, 0, "10300,336", ""));
        dataSet.pushTrigger(new MapTrigger(10540, 280, 0, "10340,250", ""));
        dataSet.pushTrigger(new MapTrigger(10540, 300, 0, "10300,279", ""));
        dataSet.pushTrigger(new MapTrigger(10340, 280, 0, "10540,250", ""));

        player = explorationPlayer();
        player.changeCell(279);
        requestStack.clear();
        handler = new Travel(container.get(TravelService.class), container.get(GeolocationService.class), true);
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

        handler.handle(session, packet);
        final Path<ExplorationMapCell> path = receivedPath();
        assertEquals(336, path.target().id());
        assertTrue(path.stream().noneMatch(step -> step.cell().id() == 294));

        final ExplorationMap next = container.get(ExplorationMapService.class).load(10540);
        player.changeMap(next, 250);
        handler.handle(session, packet);
        assertEquals(280, receivedPath().target().id());

        player.changeMap(container.get(ExplorationMapService.class).load(10340), 250);
        handler.handle(session, packet);
        requestStack.assertLast("BaGK");
    }

    @Test
    void shouldPreferOutdoorMap() throws Exception {
        final String cells = String.join("", Collections.nCopies(479, "HhGaeaaaaa"));

        dataSet
            .pushMap(99001, "", 15, 17, "", cells, "|", new Geolocation(3, 6), 449, true)
            .pushMap(99002, "", 15, 17, "", cells, "|", new Geolocation(8, 8), 449, true)
        ;
        dataSet.pushTrigger(new MapTrigger(99001, 236, 0, "10340,250", ""));

        // In a house at the same position as the outdoor map : not arrived yet
        player.changeMap(container.get(ExplorationMapService.class).load(99001), 250);
        handler.handle(session, to(3, 6));
        assertEquals(236, receivedPath().target().id());

        // Only an indoor map at this position
        player.changeMap(container.get(ExplorationMapService.class).load(99002), 250);
        handler.handle(session, to(8, 8));
        requestStack.assertLast("BaGK");
    }

    @Test
    void shouldOnlyJumpBetweenDistantMapsWhenThereIsNoOtherWay() throws Exception {
        final String cells = String.join("", Collections.nCopies(479, "HhGaeaaaaa"));

        dataSet
            .pushMap(99010, "", 15, 17, "", cells, "|", new Geolocation(50, 50), 449, false)
            .pushMap(99011, "", 15, 17, "", cells, "|", new Geolocation(51, 50), 449, false)
            .pushMap(99012, "", 15, 17, "", cells, "|", new Geolocation(52, 50), 449, false)
            .pushMap(99013, "", 15, 17, "", cells, "|", new Geolocation(70, 70), 449, false)
            .pushMap(99014, "", 15, 17, "", cells, "|", new Geolocation(80, 80), 449, false)
            .pushMap(99015, "", 15, 17, "", cells, "|", new Geolocation(51, 50), 449, true)
        ;
        dataSet.pushTrigger(new MapTrigger(99010, 236, 0, "99012,250", "")); // jump
        dataSet.pushTrigger(new MapTrigger(99012, 300, 0, "99010,250", ""));
        dataSet.pushTrigger(new MapTrigger(99010, 280, 0, "99015,250", "")); // by a house
        dataSet.pushTrigger(new MapTrigger(99015, 300, 0, "99012,250", ""));
        dataSet.pushTrigger(new MapTrigger(99010, 336, 0, "99011,250", "")); // from touching map to touching map
        dataSet.pushTrigger(new MapTrigger(99011, 300, 0, "99010,350", ""));
        dataSet.pushTrigger(new MapTrigger(99011, 280, 0, "99010,350", ""));
        dataSet.pushTrigger(new MapTrigger(99011, 236, 0, "99012,250", ""));
        dataSet.pushTrigger(new MapTrigger(99010, 350, 0, "99013,250", "")); // passage : there is a way back
        dataSet.pushTrigger(new MapTrigger(99013, 300, 0, "99010,250", ""));
        dataSet.pushTrigger(new MapTrigger(99010, 222, 0, "99014,250", "")); // teleport without way back

        player.changeMap(container.get(ExplorationMapService.class).load(99010), 250);

        handler.handle(session, to(52, 50));
        assertEquals(336, receivedPath().target().id());

        handler.handle(session, to(70, 70));
        assertEquals(350, receivedPath().target().id());

        handler.handle(session, to(80, 80));
        requestStack.assertLast("BaGE");
    }

    @Test
    void duringFightShouldNotCloseSession() throws Exception {
        session.setExploration(null);

        assertErrorPacket(TravelStep.UNREACHABLE, () -> handler.handle(session, new AskTravel(new Geolocation(3, 6), 0)));
    }

    @Test
    void unreachable() throws Exception {
        assertErrorPacket(TravelStep.UNREACHABLE, () -> handler.handle(session, to(99, 99)));

        // Same position, but on another super area
        assertErrorPacket(TravelStep.UNREACHABLE, () -> handler.handle(session, new AskTravel(new Geolocation(3, 6), 42)));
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
