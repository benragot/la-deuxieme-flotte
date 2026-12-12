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

import fr.quatrevieux.araknemu.data.value.Position;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.interaction.action.environment.InteractiveObjectHandler;
import fr.quatrevieux.araknemu.game.exploration.map.ExplorationMap;
import fr.quatrevieux.araknemu.network.game.out.info.Information;
import org.checkerframework.checker.index.qual.NonNegative;

/**
 * Handle the zaap objects : skill 114 "Utiliser" (open the list) and 44 "Sauvegarder" (save the position)
 */
public final class WaypointHandler implements InteractiveObjectHandler {
    public static final int SKILL_USE = 114;
    public static final int SKILL_SAVE = 44;

    private final WaypointService service;

    public WaypointHandler(WaypointService service) {
        this.service = service;
    }

    @Override
    public boolean supports(int object, int skill) {
        return service.enabled()
            && WaypointRegistry.OBJECTS.contains(object)
            && (skill == SKILL_USE || skill == SKILL_SAVE)
        ;
    }

    @Override
    public void use(ExplorationPlayer player, @NonNegative int cell, int skill) {
        final ExplorationMap map = player.map();
        final Waypoint waypoint = map == null ? null : service.waypoint(map.id());

        if (map == null || waypoint == null) {
            throw new IllegalArgumentException("No waypoint on this map");
        }

        // Normally already discovered when joining the map
        service.discover(player, map);

        if (skill == SKILL_SAVE) {
            player.player().setSavedPosition(new Position(map.id(), waypoint.arrivalCell()));
            player.send(Information.positionSaved());
        } else {
            player.interactions().start(new WaypointInteraction(player, service));
        }
    }
}
