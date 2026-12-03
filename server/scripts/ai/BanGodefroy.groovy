import fr.quatrevieux.araknemu.game.fight.ai.factory.scripting.AbstractScriptingAiBuilderFactory
import fr.quatrevieux.araknemu.game.fight.ai.simulation.Simulator

/*
 * La Deuxième Flotte - La Banquise des Chroniques (flavors/flotte/content/banquise-des-chroniques.json, champ "ai").
 * Boss Archiviste Godefroy le Hors-Sujet : Je Développe... (boost, bouclier) sous 80 %% de vie, convoque une Goutte
 * d'Encre s'il a moins de 2 alliés, puis frappe depuis la meilleure case (Hors-Sujet, Note Assassine, Passoire) et s'approche.
 * Pipeline : chaque action est tentée dans l'ordre, la première possible est jouée, puis on recommence.
 */
class BanGodefroy extends AbstractScriptingAiBuilderFactory {
    final Simulator simulator

    BanGodefroy(Simulator simulator) {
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
