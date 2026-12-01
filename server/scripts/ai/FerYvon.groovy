import fr.quatrevieux.araknemu.game.fight.ai.action.util.CastSpell
import fr.quatrevieux.araknemu.game.fight.ai.factory.scripting.AbstractScriptingAiBuilderFactory
import fr.quatrevieux.araknemu.game.fight.ai.simulation.Simulator

/*
 * La Deuxième Flotte - Île de la Ferraille (flavors/flotte/content/ile-de-la-ferraille.json, champ "ai").
 * Boss Yvon Rouiller : Tôle Blindée sous 90 %% de vie, appelle un rat s'il a moins de 2 alliés, Clé à Choc au contact, Pluie de Rivets à distance.
 * Pipeline : chaque action est tentée dans l'ordre, la première possible est jouée, puis on recommence.
 */
class FerYvon extends AbstractScriptingAiBuilderFactory {
    final Simulator simulator

    FerYvon(Simulator simulator) {
        this.simulator = simulator
    }

    @Override
    protected void configure() {
        whether({ fighter().life().current() * 100 < fighter().life().max() * 90 }) {
            boostSelf(simulator)
        }
        whether({ helper().allies().count() < 2 }) {
            invoke(simulator)
        }
        attackFromBestCell(simulator)
        moveNearEnemy()
    }
}
