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

package fr.quatrevieux.araknemu.network.game.out.fight;

import fr.quatrevieux.araknemu.game.fight.fighter.Fighter;
import org.checkerframework.checker.nullness.qual.Nullable;

/**
 * Add a challenge to the current fight
 *
 * Fields : id ; show the target button ; target id ; base xp bonus ; team xp bonus ; base drop bonus ; team drop bonus
 */
public final class FightChallenge {
    private final int id;
    private final @Nullable Fighter target;
    private final int bonus;

    public FightChallenge(int id, @Nullable Fighter target, int bonus) {
        this.id = id;
        this.target = target;
        this.bonus = bonus;
    }

    @Override
    public String toString() {
        return "Gd" + id + ";" + (target == null ? "0;" : "1;" + target.id()) + ";" + bonus + ";0;" + bonus + ";0";
    }
}
