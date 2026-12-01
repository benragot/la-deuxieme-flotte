import fr.quatrevieux.araknemu.game.fight.ai.action.util.CastSpell
import fr.quatrevieux.araknemu.game.fight.ai.factory.scripting.AbstractScriptingAiBuilderFactory
import fr.quatrevieux.araknemu.game.fight.ai.simulation.Simulator

/*
 * La Deuxième Flotte - Île de la Ferraille (flavors/flotte/content/ile-de-la-ferraille.json, champ "ai").
 * Tank qui colle (Crabe à Clé-à-Molette) : bouclier en début de tour, se colle à l'ennemi et pince.
 * Pipeline : chaque action est tentée dans l'ordre, la première possible est jouée, puis on recommence.
 */
class FerTank extends AbstractScriptingAiBuilderFactory {
    final Simulator simulator

    FerTank(Simulator simulator) {
        this.simulator = simulator
    }

    @Override
    protected void configure() {
        boostSelf(simulator)
        attack(simulator)
        moveNearEnemy()
    }
}
