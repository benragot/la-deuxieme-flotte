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
 * Copyright (c) 2017-2024 Vincent Quatrevieux
 */

package fr.quatrevieux.araknemu.game.fight.castable.effect.handler;

import fr.quatrevieux.araknemu.game.fight.Fight;
import fr.quatrevieux.araknemu.game.fight.castable.BaseCastScope;
import fr.quatrevieux.araknemu.game.fight.castable.FightCastScope;
import fr.quatrevieux.araknemu.game.fight.castable.closeCombat.CastableWeapon;
import fr.quatrevieux.araknemu.game.fight.castable.effect.EffectValue;
import fr.quatrevieux.araknemu.game.fight.fighter.Fighter;
import fr.quatrevieux.araknemu.game.fight.fighter.FighterData;
import fr.quatrevieux.araknemu.game.fight.map.FightCell;
import fr.quatrevieux.araknemu.game.spell.effect.SpellEffect;
import org.checkerframework.checker.index.qual.NonNegative;

/**
 * Base implementation for effect handler which has its effect value diminished by the distance from
 * the center of the area effect.
 *
 * Note: Only a single "dice" is rolled for all targets, so all targets have the same base value (except the reduction)
 *
 * Only method {@link EffectHandler#handle(FightCastScope, BaseCastScope.EffectScope)} is implemented, and marked as final.
 * So you need to implement :
 * - {@link EffectHandler#buff(FightCastScope, BaseCastScope.EffectScope)} for applying the effect as buff
 * - {@link AbstractAttenuableAreaEffectHandler#applyOnTarget(FightCastScope, SpellEffect, Fighter, EffectValue, int)} for applying the effect on each target
 *
 * Note: The application of the effect is stopped if the fight is not active anymore (e.g. last target died by the effect)
 *
 * Mod: when weapon attenuation is disabled (option fight.weapon.areaAttenuation = false), a weapon
 * ({@link CastableWeapon}) applies its full value on every cell of its area (distance always 0). Spells are not affected.
 */
public abstract class AbstractAttenuableAreaEffectHandler implements EffectHandler {
    private final Fight fight;
    private final boolean weaponAttenuation;

    public AbstractAttenuableAreaEffectHandler(Fight fight) {
        this(fight, true);
    }

    /**
     * @param fight The fight
     * @param weaponAttenuation Apply distance attenuation to weapons ? If false, weapons have full value on all cells of their area
     */
    public AbstractAttenuableAreaEffectHandler(Fight fight, boolean weaponAttenuation) {
        this.fight = fight;
        this.weaponAttenuation = weaponAttenuation;
    }

    @Override
    public final void handle(FightCastScope cast, BaseCastScope<Fighter, FightCell>.EffectScope effect) {
        final Fight fight = this.fight;
        final SpellEffect spellEffect = effect.effect();
        final EffectValue.Context context = EffectValue.preRoll(spellEffect, cast.caster());
        final boolean attenuate = weaponAttenuation || !(cast.action() instanceof CastableWeapon);

        effect.forEachTargetAndDistance((target, distance) -> {
            if (!fight.active()) {
                return false;
            }

            return applyOnTarget(cast, spellEffect, target, context.forTarget(target), attenuate ? distance : 0);
        });
    }

    /**
     * Apply the effect on the target
     *
     * @param cast The cast action arguments
     * @param effect The spell effect to apply
     * @param target The target of the effect
     * @param value The pre-roll value. Buff hooks are already applied
     * @param distance The distance from the center of the area effect
     *
     * @return true to continue the application of the effect on the next target, false to stop
     *
     * @see EffectValue#preRoll(SpellEffect, FighterData) Called to get the pre-roll value
     * @see EffectValue.Context#forTarget(FighterData) Called to get the effect value instance for the target
     */
    protected abstract boolean applyOnTarget(FightCastScope cast, SpellEffect effect, Fighter target, EffectValue value, @NonNegative int distance);
}
