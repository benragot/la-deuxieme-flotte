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

import fr.quatrevieux.araknemu.core.event.EventsSubscriber;
import fr.quatrevieux.araknemu.core.event.Listener;
import fr.quatrevieux.araknemu.data.living.entity.player.PlayerWaypoint;
import fr.quatrevieux.araknemu.data.living.repository.player.PlayerWaypointRepository;
import fr.quatrevieux.araknemu.data.world.entity.environment.MapTemplate;
import fr.quatrevieux.araknemu.data.world.repository.environment.MapTemplateRepository;
import fr.quatrevieux.araknemu.data.world.repository.environment.MapTriggerRepository;
import fr.quatrevieux.araknemu.game.PreloadableService;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.area.AreaService;
import fr.quatrevieux.araknemu.game.exploration.event.ExplorationPlayerCreated;
import fr.quatrevieux.araknemu.game.exploration.event.MapJoined;
import fr.quatrevieux.araknemu.game.exploration.interaction.action.move.TeleportationTarget;
import fr.quatrevieux.araknemu.game.exploration.map.ExplorationMap;
import fr.quatrevieux.araknemu.game.exploration.map.ExplorationMapService;
import fr.quatrevieux.araknemu.network.game.out.info.Information;
import org.apache.logging.log4j.Logger;
import org.checkerframework.checker.nullness.qual.Nullable;

import java.util.Collection;
import java.util.Collections;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.stream.Collectors;

/**
 * Handle the waypoints (zaaps) : list, discovery by players
 *
 * The list is computed once from the map templates, no table is hard coded.
 * Disabled (no listener, no waypoint) unless the option {@code player.zaap.enabled} is set.
 */
public final class WaypointService implements PreloadableService, EventsSubscriber {
    private final boolean enabled;
    private final MapTemplateRepository mapRepository;
    private final MapTriggerRepository triggerRepository;
    private final AreaService areaService;
    private final ExplorationMapService mapService;
    private final PlayerWaypointRepository repository;

    private @Nullable Map<Integer, Waypoint> waypoints;

    public WaypointService(boolean enabled, MapTemplateRepository mapRepository, MapTriggerRepository triggerRepository, AreaService areaService, ExplorationMapService mapService, PlayerWaypointRepository repository) {
        this.enabled = enabled;
        this.mapRepository = mapRepository;
        this.triggerRepository = triggerRepository;
        this.areaService = areaService;
        this.mapService = mapService;
        this.repository = repository;
    }

    /**
     * Is the zaap option enabled ?
     */
    public boolean enabled() {
        return enabled;
    }

    @Override
    public void preload(Logger logger) {
        if (!enabled) {
            return;
        }

        logger.info("Computing waypoints...");
        logger.info("{} waypoints found", waypoints().size());
    }

    @Override
    public String name() {
        return "waypoint";
    }

    /**
     * All the waypoints, sorted by map id. Computed on the first call.
     * Empty when the option is disabled.
     */
    public synchronized Map<Integer, Waypoint> waypoints() {
        if (waypoints != null) {
            return waypoints;
        }

        final Map<Integer, Waypoint> computed = new TreeMap<>();

        if (enabled) {
            final Map<Integer, Set<Integer>> triggers = WaypointRegistry.triggerCells(triggerRepository.all());

            for (MapTemplate template : mapRepository.all()) {
                final Waypoint waypoint = WaypointRegistry.compute(
                    template,
                    triggers.getOrDefault(template.id(), Collections.emptySet()),
                    areaService.get(template.subAreaId()).area().superarea()
                );

                if (waypoint != null) {
                    computed.put(template.id(), waypoint);
                }
            }
        }

        waypoints = Collections.unmodifiableMap(computed);

        return waypoints;
    }

    /**
     * Get the waypoint of a map
     *
     * @return The waypoint, or null if the map has no zaap
     */
    public @Nullable Waypoint waypoint(int map) {
        return waypoints().get(map);
    }

    /**
     * Get the super area of a map
     */
    public int superArea(ExplorationMap map) {
        return map.subArea().area().superarea();
    }

    /**
     * Does the player know the waypoint of the given map ?
     */
    public boolean known(ExplorationPlayer player, int map) {
        return repository.has(new PlayerWaypoint(player.id(), map));
    }

    /**
     * Get the waypoints known by the player, sorted by map id
     */
    public Collection<Waypoint> known(ExplorationPlayer player) {
        final Map<Integer, Waypoint> all = waypoints();

        return repository.byPlayer(player.id()).stream()
            .map(entity -> all.get(entity.mapId()))
            .filter(java.util.Objects::nonNull)
            .sorted(java.util.Comparator.comparingInt(Waypoint::map))
            .collect(Collectors.toList())
        ;
    }

    /**
     * Discover the waypoint of the map if any
     *
     * @return true if the waypoint is newly discovered
     */
    public boolean discover(ExplorationPlayer player, ExplorationMap map) {
        if (waypoint(map.id()) == null || known(player, map.id())) {
            return false;
        }

        repository.add(new PlayerWaypoint(player.id(), map.id()));

        return true;
    }

    /**
     * Teleport the player to the arrival cell of the waypoint
     */
    public void teleport(ExplorationPlayer player, Waypoint waypoint) {
        new TeleportationTarget(mapService.load(waypoint.map()), waypoint.arrivalCell()).apply(player);
    }

    @Override
    public Listener[] listeners() {
        if (!enabled) {
            return new Listener[0];
        }

        return new Listener[] {
            new Listener<ExplorationPlayerCreated>() {
                @Override
                public void on(ExplorationPlayerCreated event) {
                    event.player().dispatcher().add(new DiscoverOnMapJoined(WaypointService.this, event.player()));
                }

                @Override
                public Class<ExplorationPlayerCreated> event() {
                    return ExplorationPlayerCreated.class;
                }
            },
        };
    }

    /**
     * Discover the waypoint when the player joins a map (change of map, or entry in game)
     */
    static final class DiscoverOnMapJoined implements Listener<MapJoined> {
        private final WaypointService service;
        private final ExplorationPlayer player;

        DiscoverOnMapJoined(WaypointService service, ExplorationPlayer player) {
            this.service = service;
            this.player = player;
        }

        @Override
        public void on(MapJoined event) {
            if (service.discover(player, event.map())) {
                player.send(new Information(24));
            }
        }

        @Override
        public Class<MapJoined> event() {
            return MapJoined.class;
        }
    }
}
