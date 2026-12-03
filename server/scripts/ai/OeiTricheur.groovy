import fr.quatrevieux.araknemu.game.fight.ai.action.util.CastSpell
import fr.quatrevieux.araknemu.game.fight.ai.factory.scripting.AbstractScriptingAiBuilderFactory
import fr.quatrevieux.araknemu.game.fight.ai.simulation.Simulator

/*
 * La Deuxième Flotte - L'Œil de la Coupure (flavors/flotte/content/oeil-de-la-coupure.json, champ "ai").
 * Tricheur (Écho de Tricheur) : frappe depuis la meilleure case, puis file avec ses PM restants avant qu'on recompte les dés.
 * Pipeline : chaque action est tentée dans l'ordre, la première possible est jouée, puis on recommence.
 */
class OeiTricheur extends AbstractScriptingAiBuilderFactory {
    final Simulator simulator

    OeiTricheur(Simulator simulator) {
        this.simulator = simulator
    }

    @Override
    protected void configure() {
        attackFromBestCell(simulator)
        whether({ get(CastSpell.LAST_CAST) != null }) {
            moveFarEnemies()
            otherwise {
                moveNearEnemy()
            }
        }
    }
}
