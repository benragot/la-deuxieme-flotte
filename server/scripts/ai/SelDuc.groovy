import fr.quatrevieux.araknemu.game.fight.ai.action.util.CastSpell
import fr.quatrevieux.araknemu.game.fight.ai.factory.scripting.AbstractScriptingAiBuilderFactory
import fr.quatrevieux.araknemu.game.fight.ai.simulation.Simulator

/*
 * La Deuxième Flotte - Les Terres du Sel-à-Vie (flavors/flotte/content/terres-du-sel-a-vie.json, champ "ai").
 * Boss Duc de la Moutarde-au-Nez : Moutarde qui Monte (boost) sous 75 %% de vie, appelle un Navet s'il a moins de
 * 2 alliés, puis frappe (Glyphe de Moutarde : brûlure immédiate + glyphe ; Louche Ducale au contact) et s'approche.
 * Pipeline : chaque action est tentée dans l'ordre, la première possible est jouée, puis on recommence.
 */
class SelDuc extends AbstractScriptingAiBuilderFactory {
    final Simulator simulator

    SelDuc(Simulator simulator) {
        this.simulator = simulator
    }

    @Override
    protected void configure() {
        whether({ fighter().life().current() * 100 < fighter().life().max() * 75 }) {
            boostSelf(simulator)
        }
        whether({ helper().allies().count() < 2 }) {
            invoke(simulator)
        }
        attackFromBestCell(simulator)
        moveNearEnemy()
    }
}
