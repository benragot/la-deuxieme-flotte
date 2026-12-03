import fr.quatrevieux.araknemu.game.fight.ai.action.util.CastSpell
import fr.quatrevieux.araknemu.game.fight.ai.factory.scripting.AbstractScriptingAiBuilderFactory
import fr.quatrevieux.araknemu.game.fight.ai.simulation.Simulator

/*
 * La Deuxième Flotte - La Caldeira des Forges Molles (flavors/flotte/content/caldeira-des-forges-molles.json, champ "ai").
 * Boss Maître Rognard l'Enclume-Fendue : Chauffé à Blanc (boost) sous 80 %% de vie, embauche un Apprenti Ramolli s'il a
 * moins de 2 alliés, puis frappe depuis la meilleure case (Marteau-Pilon et sa poussée, Coulée de Laitier, Pince à
 * Creuset qui attire) et s'approche.
 * Pipeline : chaque action est tentée dans l'ordre, la première possible est jouée, puis on recommence.
 */
class CalRognard extends AbstractScriptingAiBuilderFactory {
    final Simulator simulator

    CalRognard(Simulator simulator) {
        this.simulator = simulator
    }

    @Override
    protected void configure() {
        whether({ fighter().life().current() * 100 < fighter().life().max() * 80 }) {
            boostSelf(simulator)
        }
        whether({ helper().allies().count() < 2 }) {
            invoke(simulator)
        }
        attackFromBestCell(simulator)
        moveNearEnemy()
    }
}
