import fr.quatrevieux.araknemu.game.fight.ai.action.util.CastSpell
import fr.quatrevieux.araknemu.game.fight.ai.factory.scripting.AbstractScriptingAiBuilderFactory
import fr.quatrevieux.araknemu.game.fight.ai.simulation.Simulator

/*
 * La Deuxième Flotte - Île de la Ferraille (flavors/flotte/content/ile-de-la-ferraille.json, champ "ai").
 * Fonceur au corps-à-corps (Rat d'Égoût-dron) : retrait de PA d'abord, morsure ensuite, ne recule jamais.
 * Pipeline : chaque action est tentée dans l'ordre, la première possible est jouée, puis on recommence.
 */
class FerRusher extends AbstractScriptingAiBuilderFactory {
    final Simulator simulator

    FerRusher(Simulator simulator) {
        this.simulator = simulator
    }

    @Override
    protected void configure() {
        debuff(simulator)
        attack(simulator)
        moveNearEnemy()
    }
}
