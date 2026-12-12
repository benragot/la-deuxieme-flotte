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
 * Copyright (c) 2026 La Deuxième Flotte
 */


package fr.quatrevieux.araknemu.game.exploration.waypoint;

import fr.quatrevieux.araknemu.core.network.exception.ErrorPacket;
import fr.quatrevieux.araknemu.data.living.entity.player.PlayerWaypoint;
import fr.quatrevieux.araknemu.data.living.repository.player.PlayerWaypointRepository;
import fr.quatrevieux.araknemu.data.value.Position;
import fr.quatrevieux.araknemu.data.world.entity.environment.MapTemplate;
import fr.quatrevieux.araknemu.data.world.repository.environment.MapTemplateRepository;
import fr.quatrevieux.araknemu.data.world.repository.environment.MapTriggerRepository;
import fr.quatrevieux.araknemu.game.GameBaseCase;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.area.AreaService;
import fr.quatrevieux.araknemu.game.exploration.map.ExplorationMap;
import fr.quatrevieux.araknemu.game.exploration.map.ExplorationMapService;
import fr.quatrevieux.araknemu.network.game.in.waypoint.WaypointLeave;
import fr.quatrevieux.araknemu.network.game.in.waypoint.WaypointUse;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.Mockito;

import java.util.Arrays;
import java.util.List;
import java.util.stream.Collectors;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

class WaypointServiceTest extends GameBaseCase {
    // 10300 and 10340 : super area 3 ; 10540 : super area 0 ; 10342 : no zaap
    private static final int ZAAP_CELL = 150;

    private ExplorationPlayer player;
    private WaypointService service;
    private WaypointHandler handler;
    private PlayerWaypointRepository repository;

    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();

        dataSet.pushMaps().pushSubAreas().pushAreas().use(PlayerWaypoint.class);
        player = explorationPlayer();
        repository = container.get(PlayerWaypointRepository.class);

        service = service(true);
        handler = new WaypointHandler(service);
    }

    private WaypointService service(boolean enabled) {
        final List<MapTemplate> templates = container.get(MapTemplateRepository.class).all().stream()
            .map(template -> {
                // Put a zaap on 3 of the 4 maps
                if (template.id() == 10342) {
                    return template;
                }

                template.cells()[ZAAP_CELL] = WaypointRegistryTest.cell(fr.arakne.utils.maps.constant.CellMovement.NOT_WALKABLE_INTERACTIVE, 7000);

                return template;
            })
            .collect(Collectors.toList())
        ;
        final MapTemplateRepository repo = Mockito.mock(MapTemplateRepository.class);
        Mockito.when(repo.all()).thenReturn(templates);

        return new WaypointService(
            enabled,
            repo,
            container.get(MapTriggerRepository.class),
            container.get(AreaService.class),
            container.get(ExplorationMapService.class),
            repository
        );
    }

    private ExplorationMap map(int id) {
        return container.get(ExplorationMapService.class).load(id);
    }

    private void know(int... maps) {
        for (int map : maps) {
            repository.add(new PlayerWaypoint(player.id(), map));
        }
    }

    private void goTo(int map) {
        player.leave();
        player.changeMap(map(map), 100);
        requestStack.clear();
    }

    @Test
    void waypointsComputedOnce() {
        assertEquals(Arrays.asList(10300, 10340, 10540), Arrays.asList(service.waypoints().keySet().toArray()));
        assertSame(service.waypoints(), service.waypoints());

        final Waypoint waypoint = service.waypoint(10340);
        assertNotNull(waypoint);
        assertEquals(ZAAP_CELL, waypoint.objectCell());
        assertNotEquals(ZAAP_CELL, waypoint.arrivalCell());
        assertTrue(map(10340).get(waypoint.arrivalCell()).walkable());
        assertEquals(3, waypoint.superArea());
        assertEquals(0, service.waypoint(10540).superArea());
        assertNull(service.waypoint(10342));
        assertNull(service.waypoint(1));
    }

    private static void assertSame(Object a, Object b) {
        assertTrue(a == b);
    }

    @Test
    void disabled() {
        final WaypointService disabled = service(false);

        assertFalse(disabled.enabled());
        assertTrue(disabled.waypoints().isEmpty());
        assertEquals(0, disabled.listeners().length);
        assertFalse(new WaypointHandler(disabled).supports(7000, 114));
        assertFalse(disabled.discover(player, map(10300)));
        disabled.preload(Mockito.mock(org.apache.logging.log4j.Logger.class));
    }

    @Test
    void enabledListeners() {
        assertEquals(1, service.listeners().length);
        assertEquals("waypoint", service.name());
        service.preload(Mockito.mock(org.apache.logging.log4j.Logger.class));
    }

    @Test
    void supports() {
        for (int object : new int[] {7000, 7026, 7029, 4287}) {
            assertTrue(handler.supports(object, 114));
            assertTrue(handler.supports(object, 44));
            assertFalse(handler.supports(object, 115));
        }

        assertFalse(handler.supports(1234, 114));
    }

    @Test
    void discoverOnMapJoined() throws Exception {
        player.dispatcher().add(new WaypointService.DiscoverOnMapJoined(service, player));

        goTo(10342);
        requestStack.assertEmpty();
        assertFalse(service.known(player, 10342));

        player.leave();
        player.changeMap(map(10340), 100);
        requestStack.assertOne("Im024;");
        assertTrue(service.known(player, 10340));
        assertTrue(repository.has(new PlayerWaypoint(player.id(), 10340)));

        // Second time : no message
        goTo(10300);
        requestStack.clear();
        player.leave();
        player.changeMap(map(10340), 100);
        requestStack.assertNotContainsPrefix("Im024");
        assertEquals(2, service.known(player).size()); // 10300 and 10340
    }

    @Test
    void discoverOnEntry() {
        // The listener registered by the service on player creation discovers the waypoint of the starting map
        player.dispatcher().add(new WaypointService.DiscoverOnMapJoined(service, player));
        player.leave();
        player.join(map(10300));

        assertTrue(service.known(player, 10300));
        requestStack.assertOne("Im024;");
    }

    @Test
    void useOpensListWithKnownSameSuperAreaWaypoints() throws Exception {
        know(10300, 10340, 10540);
        goTo(10340);

        handler.use(player, ZAAP_CELL, 114);

        assertTrue(player.interactions().interacting());
        requestStack.assertLast("WC" + player.player().savedPosition().map() + "|10300;0|10340;0");
    }

    @Test
    void useOnlyListsDiscovered() throws Exception {
        know(10340);
        goTo(10340);

        handler.use(player, ZAAP_CELL, 114);

        requestStack.assertLast("WC" + player.player().savedPosition().map() + "|10340;0");
    }

    @Test
    void useOnMapWithoutZaap() throws Exception {
        goTo(10342);

        assertThrows(IllegalArgumentException.class, () -> handler.use(player, ZAAP_CELL, 114));
    }

    @Test
    void saveDiscoversAndSavesArrivalCell() throws Exception {
        goTo(10340);

        handler.use(player, ZAAP_CELL, 44);

        assertEquals(new Position(10340, service.waypoint(10340).arrivalCell()), player.player().savedPosition());
        requestStack.assertLast("Im06;");
        assertFalse(player.interactions().interacting());
        assertTrue(service.known(player, 10340));
    }

    @Test
    void travel() throws Exception {
        know(10300, 10340);
        goTo(10340);
        handler.use(player, ZAAP_CELL, 114);
        requestStack.clear();

        handlePacket(new WaypointUse(10300));

        requestStack.assertContains(fr.quatrevieux.araknemu.network.game.out.waypoint.WaypointLeaved.class);
        assertFalse(player.interactions().interacting());
        assertEquals(10300, player.map().id());
        assertEquals(service.waypoint(10300).arrivalCell(), player.position().cell());
    }

    @Test
    void travelErrors() throws Exception {
        know(10300, 10340, 10540);
        goTo(10340);

        // Not opened
        assertUseError(10300);

        handler.use(player, ZAAP_CELL, 114);
        requestStack.clear();

        // Current map, unknown waypoint (no zaap), other super area, not discovered
        assertUseError(10340);
        assertUseError(10342);
        assertUseError(10540);
        assertUseError(99999);

        repository.delete(new PlayerWaypoint(player.id(), 10300));
        assertUseError(10300);

        // Still open, and nobody moved
        assertTrue(player.interactions().interacting());
        assertEquals(10340, player.map().id());
    }

    private void assertUseError(int map) throws Exception {
        final ErrorPacket error = assertThrows(ErrorPacket.class, () -> handlePacket(new WaypointUse(map)));

        assertEquals("WUE", error.packet().toString());
        assertEquals(10340, player.map().id());
    }

    @Test
    void leave() throws Exception {
        know(10340);
        goTo(10340);
        handler.use(player, ZAAP_CELL, 114);
        requestStack.clear();

        handlePacket(new WaypointLeave());

        requestStack.assertLast("WV");
        assertFalse(player.interactions().interacting());

        // No list opened : ignored
        requestStack.clear();
        handlePacket(new WaypointLeave());
        requestStack.assertEmpty();
    }
}
