import fr.quatrevieux.araknemu.game.fight.ai.action.util.CastSpell
import fr.quatrevieux.araknemu.game.fight.ai.factory.scripting.AbstractScriptingAiBuilderFactory
import fr.quatrevieux.araknemu.game.fight.ai.simulation.Simulator

/*
 * La Deuxième Flotte - Île de la Ferraille (flavors/flotte/content/ile-de-la-ferraille.json, champ "ai").
 * Tireur qui garde ses distances (Piou Mazouté) : frappe, se place à portée en ligne de vue, puis recule.
 * Pipeline : chaque action est tentée dans l'ordre, la première possible est jouée, puis on recommence.
 */
class FerKiter extends AbstractScriptingAiBuilderFactory {
    final Simulator simulator

    FerKiter(Simulator simulator) {
        this.simulator = simulator
    }

    @Override
    protected void configure() {
        boostSelf(simulator)
        // Depuis la case actuelle : au contact le Coup d'Aile repousse, sinon Crachat de Mazout.
        attack(simulator)
        // Sinon se placer sur la meilleure case de tir (3-4 cases, ligne de vue) et tirer.
        attackFromBestCell(simulator)
        // A attaqué ce tour : fuit avec les PM restants ; sinon se rapproche pour pouvoir tirer.
        whether({ get(CastSpell.LAST_CAST) != null }) {
            moveFarEnemies()
            otherwise {
                moveNearEnemy()
            }
        }
    }
}
