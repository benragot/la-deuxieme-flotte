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
 * Copyright (c) 2026 La Deuxième Flotte
 */

package fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.reward;

import fr.quatrevieux.araknemu.data.value.Position;
import fr.quatrevieux.araknemu.data.world.entity.environment.npc.ResponseAction;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.Action;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.ActionFactory;
import fr.quatrevieux.araknemu.network.game.out.info.Information;
import fr.quatrevieux.araknemu.util.Splitter;

/**
 * Set the saved (respawn) position of the player, like a zaap. Arguments : "map,cell"
 */
public final class SavePosition implements Action {
    private final Position position;

    public SavePosition(Position position) {
        this.position = position;
    }

    @Override
    public boolean check(ExplorationPlayer player) {
        return true;
    }

    @Override
    public void apply(ExplorationPlayer player) {
        player.player().setSavedPosition(position);
        player.send(Information.positionSaved());
    }

    public static final class Factory implements ActionFactory {
        @Override
        public String type() {
            return "SAVE_POS";
        }

        @Override
        public Action create(ResponseAction entity) {
            final Splitter splitter = new Splitter(entity.arguments(), ',');

            return new SavePosition(new Position(splitter.nextNonNegativeInt(), splitter.nextNonNegativeInt()));
        }
    }
}
