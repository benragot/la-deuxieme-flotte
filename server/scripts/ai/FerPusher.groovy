import fr.quatrevieux.araknemu.game.fight.ai.action.util.CastSpell
import fr.quatrevieux.araknemu.game.fight.ai.factory.scripting.AbstractScriptingAiBuilderFactory
import fr.quatrevieux.araknemu.game.fight.ai.simulation.Simulator

/*
 * La Deuxième Flotte - Île de la Ferraille (flavors/flotte/content/ile-de-la-ferraille.json, champ "ai").
 * Pousseur (Écrou-Baton) : coup de tête qui pousse au contact, graissage des alliés, écrou à distance.
 * Pipeline : chaque action est tentée dans l'ordre, la première possible est jouée, puis on recommence.
 */
class FerPusher extends AbstractScriptingAiBuilderFactory {
    final Simulator simulator

    FerPusher(Simulator simulator) {
        this.simulator = simulator
    }

    @Override
    protected void configure() {
        // Au contact (ou en s'y plaçant) : Coup de Tête Fileté et sa poussée ; à distance : Lancer d'Écrou.
        attackFromBestCell(simulator)
        boostAllies(simulator)
        boostSelf(simulator)
        moveNearEnemy()
    }
}
