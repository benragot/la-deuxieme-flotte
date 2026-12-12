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

package fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.teleport;

import fr.quatrevieux.araknemu.data.value.Position;
import fr.quatrevieux.araknemu.data.world.entity.environment.npc.ResponseAction;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.interaction.action.move.Teleportation;
import fr.quatrevieux.araknemu.game.exploration.interaction.action.move.TeleportationTarget;
import fr.quatrevieux.araknemu.game.exploration.map.ExplorationMap;
import fr.quatrevieux.araknemu.game.exploration.map.ExplorationMapService;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.Action;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.ActionFactory;
import fr.quatrevieux.araknemu.util.Splitter;
import org.checkerframework.checker.nullness.qual.Nullable;

import java.util.Collections;
import java.util.HashMap;
import java.util.Map;

/**
 * Teleport to the given position
 *
 * Arguments : [mapid],[cellid],[cinematic]
 *
 * Cinematic is not required (if not set, or set to 0, no cinematic will be displayed)
 *
 * The same response can also be used on several maps (i.e. "leave the dungeon"), with one target per NPC map :
 * [npc mapid]>[mapid],[cellid];[npc mapid]>[mapid],[cellid]...
 * In this case, the response is available only on the listed maps
 */
public final class Teleport implements Action {
    private final ExplorationMapService service;
    private final @Nullable Position position;
    private final Map<Integer, Position> positionByMap;
    private final int cinematic;

    public Teleport(ExplorationMapService service, Position position, int cinematic) {
        this(service, position, Collections.emptyMap(), cinematic);
    }

    /**
     * @param positionByMap Teleport target, indexed by the id of the map where the response is selected
     */
    public Teleport(ExplorationMapService service, Map<Integer, Position> positionByMap) {
        this(service, null, positionByMap, 0);
    }

    private Teleport(ExplorationMapService service, @Nullable Position position, Map<Integer, Position> positionByMap, int cinematic) {
        this.service = service;
        this.position = position;
        this.positionByMap = positionByMap;
        this.cinematic = cinematic;
    }

    @Override
    public boolean check(ExplorationPlayer player) {
        // @todo check if map exists ?
        return target(player) != null;
    }

    @Override
    public void apply(ExplorationPlayer player) {
        final Position target = target(player);

        if (target == null) {
            return;
        }

        player.interactions().push(new Teleportation(
            player,
            new TeleportationTarget(
                service.load(target.map()),
                target.cell()
            ),
            cinematic
        ));
    }

    private @Nullable Position target(ExplorationPlayer player) {
        if (position != null) {
            return position;
        }

        final ExplorationMap map = player.map();

        return map == null ? null : positionByMap.get(map.id());
    }

    public static final class Factory implements ActionFactory {
        private final ExplorationMapService service;

        public Factory(ExplorationMapService service) {
            this.service = service;
        }

        @Override
        public String type() {
            return "TELEPORT";
        }

        @Override
        public Action create(ResponseAction entity) {
            if (entity.arguments().indexOf('>') != -1) {
                return new Teleport(service, parsePositionByMap(entity.arguments()));
            }

            final Splitter splitter = new Splitter(entity.arguments(), ',');

            return new Teleport(
                service,
                new Position(
                    splitter.nextNonNegativeInt(),
                    splitter.nextNonNegativeInt()
                ),
                splitter.nextIntOrDefault(0)
            );
        }

        private static Map<Integer, Position> parsePositionByMap(String arguments) {
            final Map<Integer, Position> positions = new HashMap<>();

            for (String entry : arguments.split(";")) {
                final Splitter splitter = new Splitter(entry, '>');
                final int sourceMap = splitter.nextNonNegativeInt();
                final Splitter target = new Splitter(splitter.nextPart(), ',');

                positions.put(sourceMap, new Position(target.nextNonNegativeInt(), target.nextNonNegativeInt()));
            }

            return positions;
        }
    }
}
