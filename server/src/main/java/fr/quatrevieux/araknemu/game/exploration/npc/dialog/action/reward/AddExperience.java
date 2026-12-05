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

import fr.quatrevieux.araknemu.data.world.entity.environment.npc.ResponseAction;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.Action;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.ActionFactory;
import fr.quatrevieux.araknemu.network.game.out.info.Information;

/**
 * Give experience to the player (quest rewards). Arguments : the experience amount
 */
public final class AddExperience implements Action {
    private final long experience;
    private final double rate;

    public AddExperience(long experience) {
        this(experience, 1.0);
    }

    public AddExperience(long experience, double rate) {
        this.experience = experience;
        this.rate = rate;
    }

    @Override
    public boolean check(ExplorationPlayer player) {
        return true;
    }

    @Override
    public void apply(ExplorationPlayer player) {
        final long amount = (long) (experience * rate);

        if (amount <= 0) {
            return;
        }

        player.player().properties().experience().add(amount);
        // Im08 : "Tu as gagné %1 points d'expérience."
        player.send(new Information(8, amount));
    }

    public static final class Factory implements ActionFactory {
        private final double rate;

        /**
         * @param rate Quest XP multiplier (see GameConfiguration#questXpRate())
         */
        public Factory(double rate) {
            this.rate = rate;
        }

        @Override
        public String type() {
            return "ADD_XP";
        }

        @Override
        public Action create(ResponseAction entity) {
            return new AddExperience(Long.parseLong(entity.arguments().trim()), rate);
        }
    }
}
