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

package fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.fight;

import fr.quatrevieux.araknemu.data.value.Position;
import fr.quatrevieux.araknemu.data.world.entity.environment.npc.ResponseAction;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.interaction.dialog.NpcDialog;
import fr.quatrevieux.araknemu.game.exploration.map.ExplorationMap;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.Action;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.ActionFactory;
import fr.quatrevieux.araknemu.game.fight.FightService;
import fr.quatrevieux.araknemu.game.fight.builder.PvmBuilder;
import fr.quatrevieux.araknemu.game.monster.Monster;
import fr.quatrevieux.araknemu.game.monster.MonsterService;
import fr.quatrevieux.araknemu.game.monster.group.MonsterGroup;
import fr.arakne.utils.maps.constant.Direction;

import java.util.ArrayList;
import java.util.List;

/**
 * Close the dialog and start a fight against monsters (quest fights, like StarLoco forceFight)
 * The response is available only if a fight can be started on the map
 *
 * Arguments : "monster,grade;monster,grade" (grade from 1 to 6)
 */
public final class StartFight implements Action {
    private final FightService fightService;
    private final MonsterService monsterService;
    private final String monsters;

    /**
     * @param monsters "monster,grade;monster,grade", resolved on apply (monsters are not loaded with the dialogs)
     */
    public StartFight(FightService fightService, MonsterService monsterService, String monsters) {
        this.fightService = fightService;
        this.monsterService = monsterService;
        this.monsters = monsters;
    }

    @Override
    public boolean check(ExplorationPlayer player) {
        final ExplorationMap map = player.map();

        return map != null && map.canLaunchFight();
    }

    @Override
    @SuppressWarnings("argument") // The group has no position handler : it is never on the map
    public void apply(ExplorationPlayer player) {
        final ExplorationMap map = player.map();

        if (map == null) {
            return;
        }

        final List<Monster> monsters = new ArrayList<>();

        for (String monster : this.monsters.split(";")) {
            final String[] parts = monster.split(",");

            monsters.add(monsterService.load(Integer.parseInt(parts[0].trim())).get(parts.length > 1 ? Integer.parseInt(parts[1].trim()) : 1));
        }

        player.interactions().get(NpcDialog.class).stop();

        final MonsterGroup group = new MonsterGroup(null, -1, monsters, Direction.SOUTH_EAST, player.cell(), new Position(0, 0));

        fightService.handler(PvmBuilder.class).start(
            builder -> builder
                .randomize(false)
                .map(map)
                .initiator(player.player())
                .monsterGroup(group)
        );
    }

    public static final class Factory implements ActionFactory {
        private final FightService fightService;
        private final MonsterService monsterService;

        public Factory(FightService fightService, MonsterService monsterService) {
            this.fightService = fightService;
            this.monsterService = monsterService;
        }

        @Override
        public String type() {
            return "FIGHT";
        }

        @Override
        public Action create(ResponseAction entity) {
            return new StartFight(fightService, monsterService, entity.arguments());
        }
    }
}
