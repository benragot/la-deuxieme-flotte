import fr.quatrevieux.araknemu.game.fight.ai.action.util.CastSpell
import fr.quatrevieux.araknemu.game.fight.ai.factory.scripting.AbstractScriptingAiBuilderFactory
import fr.quatrevieux.araknemu.game.fight.ai.simulation.Simulator

/*
 * La Deuxième Flotte - L'Œil de la Coupure (flavors/flotte/content/oeil-de-la-coupure.json, champ "ai").
 * Boss Souverain Aldéric : Colère du Mauvais Perdant sous 70 % de vie, rappelle un Écho s'il a moins de 2 alliés,
 * vole des PA (debuff), puis frappe depuis la meilleure case et poursuit le joueur.
 * Pipeline : chaque action est tentée dans l'ordre, la première possible est jouée, puis on recommence.
 */
class OeiAlderic extends AbstractScriptingAiBuilderFactory {
    final Simulator simulator

    OeiAlderic(Simulator simulator) {
        this.simulator = simulator
    }

    @Override
    protected void configure() {
        whether({ fighter().life().current() * 100 < fighter().life().max() * 70 }) {
            boostSelf(simulator)
        }
        whether({ helper().allies().count() < 2 }) {
            invoke(simulator)
        }
        debuff(simulator)
        attackFromBestCell(simulator)
        moveNearEnemy()
    }
}
