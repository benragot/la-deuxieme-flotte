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

import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.interaction.Interaction;
import fr.quatrevieux.araknemu.game.exploration.map.ExplorationMap;
import fr.quatrevieux.araknemu.network.game.out.waypoint.WaypointLeaved;
import fr.quatrevieux.araknemu.network.game.out.waypoint.WaypointList;
import org.checkerframework.checker.nullness.qual.Nullable;

/**
 * Interaction opened by the skill "Utiliser" on a zaap : the waypoint list is displayed
 */
public final class WaypointInteraction implements Interaction {
    private final ExplorationPlayer player;
    private final WaypointService service;

    public WaypointInteraction(ExplorationPlayer player, WaypointService service) {
        this.player = player;
        this.service = service;
    }

    @Override
    public @Nullable Interaction start() {
        final ExplorationMap map = player.map();

        if (map == null) {
            return null;
        }

        player.send(new WaypointList(player.player().savedPosition().map(), available(map)));

        return this;
    }

    @Override
    public void stop() {
        player.interactions().remove();
        player.send(new WaypointLeaved());
    }

    /**
     * Travel to the waypoint of the given map, and close the interaction
     *
     * @throws IllegalArgumentException When the travel is not allowed (unknown waypoint, other super area, current map)
     */
    public void use(int mapId) {
        final ExplorationMap current = player.map();
        final Waypoint waypoint = service.waypoint(mapId);

        if (current == null || waypoint == null || mapId == current.id() || !service.known(player, mapId) || waypoint.superArea() != service.superArea(current)) {
            throw new IllegalArgumentException("Cannot use the waypoint " + mapId);
        }

        stop();
        service.teleport(player, waypoint);
    }

    /**
     * Waypoints known by the player, on the same super area as the current map (the current map included)
     */
    private java.util.Collection<Waypoint> available(ExplorationMap current) {
        final int superArea = service.superArea(current);

        return service.known(player).stream()
            .filter(waypoint -> waypoint.superArea() == superArea)
            .collect(java.util.stream.Collectors.toList())
        ;
    }
}
