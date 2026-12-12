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

import fr.quatrevieux.araknemu.data.constant.Effect;
import org.checkerframework.checker.nullness.qual.Nullable;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.EnumMap;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Table of the runes (items of type 78), and of the characteristic they carry
 *
 * The values come from the {@code runes} table of StarLoco (reference/starloco-game/game.sql) :
 * each rune gives {@code bonus} points of its characteristic, and weighs {@code weight} in the Infinity Shield.
 * The weights are stored in hundredths, so all the computations are done on integers.
 */
public final class RuneTable {
    private static final List<Rune> RUNES = new ArrayList<>();
    private static final Map<Integer, Rune> BY_ID = new HashMap<>();
    private static final Map<Effect, List<Rune>> BY_EFFECT = new EnumMap<>(Effect.class);

    static {
        add(1519, Effect.ADD_STRENGTH, 1, 100); // Fo
        add(1521, Effect.ADD_WISDOM, 1, 300); // Sa
        add(1522, Effect.ADD_INTELLIGENCE, 1, 100); // Ine
        add(1523, Effect.ADD_VITALITY, 3, 75); // Vi
        add(1524, Effect.ADD_AGILITY, 1, 100); // Age
        add(1525, Effect.ADD_CHANCE, 1, 100); // Cha
        add(1545, Effect.ADD_STRENGTH, 3, 300); // Pa Fo
        add(1546, Effect.ADD_WISDOM, 3, 900); // Pa Sa
        add(1547, Effect.ADD_INTELLIGENCE, 3, 300); // Pa Ine
        add(1548, Effect.ADD_VITALITY, 10, 250); // Pa Vi
        add(1549, Effect.ADD_AGILITY, 3, 300); // Pa Age
        add(1550, Effect.ADD_CHANCE, 3, 300); // Pa Cha
        add(1551, Effect.ADD_STRENGTH, 10, 1000); // Ra Fo
        add(1552, Effect.ADD_WISDOM, 10, 3000); // Ra Sa
        add(1553, Effect.ADD_INTELLIGENCE, 10, 1000); // Ra Ine
        add(1554, Effect.ADD_VITALITY, 30, 750); // Ra Vi
        add(1555, Effect.ADD_AGILITY, 10, 1000); // Ra Age
        add(1556, Effect.ADD_CHANCE, 10, 1000); // Ra Cha
        add(1557, Effect.ADD_ACTION_POINTS, 1, 10000); // Ga Pa
        add(1558, Effect.ADD_MOVEMENT_POINTS, 1, 9000); // Ga Pme
        add(7433, Effect.ADD_CRITICAL_HIT, 1, 3000); // Cri
        add(7434, Effect.ADD_HEAL_POINTS, 1, 2000); // So
        add(7435, Effect.ADD_DAMAGE2, 1, 2000); // Do
        add(7436, Effect.ADD_DAMAGE_PERCENT, 1, 200); // Do Per
        add(7437, Effect.ADD_COUNTER_DAMAGE, 1, 3000); // Do Ren
        add(7438, Effect.ADD_RANGE_POINTS, 1, 5100); // PO
        add(7442, Effect.ADD_SUMMONS, 1, 3000); // Invo
        add(7443, Effect.ADD_PODS, 10, 100); // Pod
        add(7444, Effect.ADD_PODS, 30, 300); // Pa Pod
        add(7445, Effect.ADD_PODS, 100, 1000); // Ra Pod
        add(7446, Effect.ADD_TRAP_DAMAGE, 1, 1500); // Pi
        add(7447, Effect.ADD_TRAP_PERCENT_DAMAGE, 1, 200); // Pi Per
        add(7448, Effect.ADD_INITIATIVE, 10, 100); // Ini
        add(7449, Effect.ADD_INITIATIVE, 30, 300); // Pa Ini
        add(7450, Effect.ADD_INITIATIVE, 100, 1000); // Ra Ini
        add(7451, Effect.ADD_DISCERNMENT, 1, 300); // Prospe
        add(7452, Effect.ADD_REDUCE_DAMAGE_FIRE, 1, 200); // Re Feu
        add(7453, Effect.ADD_REDUCE_DAMAGE_WIND, 1, 200); // Re Air
        add(7454, Effect.ADD_REDUCE_DAMAGE_WATER, 1, 200); // Re Eau
        add(7455, Effect.ADD_REDUCE_DAMAGE_EARTH, 1, 200); // Re Terre
        add(7456, Effect.ADD_REDUCE_DAMAGE_NEUTRAL, 1, 200); // Re Neutre
        add(7457, Effect.ADD_REDUCE_DAMAGE_PERCENT_FIRE, 1, 600); // Re Per Feu
        add(7458, Effect.ADD_REDUCE_DAMAGE_PERCENT_WIND, 1, 600); // Re Per Air
        add(7459, Effect.ADD_REDUCE_DAMAGE_PERCENT_EARTH, 1, 600); // Re Per Terre
        add(7460, Effect.ADD_REDUCE_DAMAGE_PERCENT_NEUTRAL, 1, 600); // Re Per Neutre
        add(7560, Effect.ADD_REDUCE_DAMAGE_PERCENT_WATER, 1, 600); // Re Per Eau
        add(10057, null, 1, 500); // Rune de chasse : no characteristic, only feeds the Infinity Shield
        add(10613, Effect.ADD_TRAP_DAMAGE, 3, 4500); // Pa Pi
        add(10615, Effect.ADD_TRAP_PERCENT_DAMAGE, 3, 600); // Pa Pi Per
        add(10616, Effect.ADD_TRAP_PERCENT_DAMAGE, 10, 2000); // Ra Pi Per
        add(10618, Effect.ADD_DAMAGE_PERCENT, 3, 600); // Pa Do Per
        add(10619, Effect.ADD_DAMAGE_PERCENT, 10, 2000); // Ra Do Per
        add(10662, Effect.ADD_DISCERNMENT, 3, 900); // Pa Prospe

        for (List<Rune> group : BY_EFFECT.values()) {
            // Biggest rune first
            group.sort(Comparator.comparingInt(Rune::bonus).reversed());
        }
    }

    private RuneTable() {}

    /**
     * Get all the runes
     */
    public static List<Rune> all() {
        return Collections.unmodifiableList(RUNES);
    }

    /**
     * Get a rune by its item template id
     *
     * @return The rune, or null if the template is not a rune
     */
    public static @Nullable Rune byItem(int itemTemplateId) {
        return BY_ID.get(itemTemplateId);
    }

    /**
     * Get the runes which carry the given characteristic, the biggest first (Ra, Pa, then the base rune)
     *
     * @param effect The item effect. The legacy damage effect (112) is the same as the damage effect 121
     *
     * @return The runes, or an empty list when there is no rune for this effect
     */
    public static List<Rune> forEffect(Effect effect) {
        final List<Rune> runes = BY_EFFECT.get(effect == Effect.ADD_DAMAGE ? Effect.ADD_DAMAGE2 : effect);

        return runes == null ? Collections.emptyList() : Collections.unmodifiableList(runes);
    }

    private static void add(int itemTemplateId, @Nullable Effect effect, int bonus, int weight) {
        final Rune rune = new Rune(itemTemplateId, effect, bonus, weight);

        RUNES.add(rune);
        BY_ID.put(itemTemplateId, rune);

        if (effect != null) {
            BY_EFFECT.computeIfAbsent(effect, e -> new ArrayList<>()).add(rune);
        }
    }

    /**
     * A rune item
     */
    public static final class Rune {
        private final int itemTemplateId;
        private final @Nullable Effect effect;
        private final int bonus;
        private final int weight;

        private Rune(int itemTemplateId, @Nullable Effect effect, int bonus, int weight) {
            this.itemTemplateId = itemTemplateId;
            this.effect = effect;
            this.bonus = bonus;
            this.weight = weight;
        }

        /**
         * The item template id
         */
        public int itemTemplateId() {
            return itemTemplateId;
        }

        /**
         * The characteristic effect, or null for a rune without characteristic
         */
        public @Nullable Effect effect() {
            return effect;
        }

        /**
         * The number of characteristic points carried by the rune
         */
        public int bonus() {
            return bonus;
        }

        /**
         * The weight of the rune in hundredths of weight points (see the Infinity Shield)
         */
        public int weight() {
            return weight;
        }
    }
}
