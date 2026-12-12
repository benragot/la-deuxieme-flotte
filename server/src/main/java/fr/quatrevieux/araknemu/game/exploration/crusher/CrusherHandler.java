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


package fr.quatrevieux.araknemu.game.exploration.crusher;

import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.interaction.action.environment.InteractiveObjectHandler;
import fr.quatrevieux.araknemu.game.item.ItemService;
import org.apache.logging.log4j.Logger;
import org.checkerframework.checker.index.qual.NonNegative;

/**
 * Handle the crusher object (graphic 7021) : skill 181 "Briser un objet" opens the craft window
 *
 * The skill 121 is sent by the client for the same object : it is ignored
 */
public final class CrusherHandler implements InteractiveObjectHandler {
    public static final int OBJECT = 7021;
    public static final int SKILL_BREAK = 181;
    public static final int SKILL_IGNORED = 121;

    private final CrusherService service;
    private final ItemService itemService;
    private final Logger logger;

    public CrusherHandler(CrusherService service, ItemService itemService, Logger logger) {
        this.service = service;
        this.itemService = itemService;
        this.logger = logger;
    }

    @Override
    public boolean supports(int object, int skill) {
        return service.enabled()
            && object == OBJECT
            && (skill == SKILL_BREAK || skill == SKILL_IGNORED)
        ;
    }

    @Override
    public void use(ExplorationPlayer player, @NonNegative int cell, int skill) {
        if (skill != SKILL_BREAK) {
            return;
        }

        player.interactions().start(new CrusherExchangeParty(player, service, itemService, logger).dialog());
    }
}
