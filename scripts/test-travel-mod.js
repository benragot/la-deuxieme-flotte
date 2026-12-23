// Voyage automatique (mods/client/as2/66-travel.as) sans le client : le fichier est de l'ES3 valide, exécuté ici avec des doublures.
// Usage : node scripts/test-travel-mod.js
const fs = require("fs"), path = require("path"), vm = require("vm"), assert = require("assert");

const proto = (o) => { const f = function () {}; Object.assign(f.prototype, o); return f; };
const noop = () => {};
let sent = [], said = [], walks = [], teleports = 0, natives = 0, cancelled = 0, shift = false, listeners = 0;
const Manager = proto({ transmittingMove: (t, p) => walks.push(p[0]), 
  isWaiting: () => false, cancel: () => cancelled++ });
const me = new Manager();
const player = { isAuthorized: false, data: { cellNum: 200, GameActionsManager: me } };
const G = {
  LDDF: { register: (n, fn) => fn() },
  dofus: {
    graphics: { gapi: { ui: { MapExplorer: proto({ addListeners: noop, doubleClick: () => teleports++ }) } } },
    managers: { GameActionsManager: Manager },
    aks: { Game: proto({ onMapLoaded: noop, onJoin: noop }), DataProcessor: proto({ postProcess: () => natives++ }), Aks: proto({ send: (p) => sent.push(p) }) },
  },
  API: {
    kernel: { showMessage: (t, m) => said.push(m) },
    ui: { getUIComponent: () => ({ callClose: noop }) }, datacenter: { Player: player, Game: { isFight: false } },
  },
};
vm.runInNewContext(fs.readFileSync(path.join(__dirname, "../mods/client/as2/66-travel.as"), "utf8"),
  { _global: G, Key: { SHIFT: 16, isDown: () => shift } });

const L = G.LDDF, net = (G.API.network = new G.dofus.aks.Aks());

const ui = Object.assign(new G.dofus.graphics.gapi.ui.MapExplorer(), { api: G.API, _dmMap: { superarea: 10 },
  _mnMap: { addEventListener: () => listeners++ } });
const game = new G.dofus.aks.Game(), data = new G.dofus.aks.DataProcessor();
const click = (x, y) => ui.doubleClick({ coordinates: { x, y } });
const receive = (p) => data.postProcess(p[0], p[1], p[2] == "E", p);
const mapsAsk = () => { sent = []; game.onMapLoaded(); return sent.length; };

ui.addListeners(); assert.equal(listeners, 1);
player.isAuthorized = true; ui.addListeners(); assert.equal(listeners, 1, "maître de jeu : déjà écouté");
shift = true; click(1, 1); assert.deepEqual([teleports, sent.length], [1, 0], "Maj : téléportation");
shift = false; click(-3, 4); assert.deepEqual(sent, ["BaG-3,4,10"]);
receive("BaGabc"); assert.deepEqual(walks, ["abc"]); assert.equal(said.length, 1);
assert.equal(mapsAsk(), 1, "nouvelle carte : redemande");
receive("BaGdef"); assert.equal(said.length, 1, "un seul message de départ");
receive("BaGK"); assert.equal(said.length, 2); assert.equal(mapsAsk(), 0, "arrivé");
for (const stop of [() => me.transmittingMove(1, ["sol"]), () => game.onJoin(), () => receive("BaGE")]) {
  click(5, 5); assert.equal(mapsAsk(), 1); stop(); assert.equal(mapsAsk(), 0);
  const n = walks.length; receive("BaGxyz"); assert.equal(walks.length, n, "réponse tardive ignorée");
}
// Toute action du joueur arrête le voyage : objet, dialogue, téléportation, console, zaap, boutique, porte, défi
for (const p of ["OU12|", "Ou12|", "DC-5", "DR1|2", "BaM1,2", "BAgoto", "WU7411", "ER0|-1", "GA500120;114", "GA9001"]) {
  click(5, 5); net.send(p, true); assert.equal(sent.pop(), p); assert.equal(mapsAsk(), 0, p);
}
for (const p of ["GKK0", "GI", "BD", "OM1|-1", "BM*|salut|", "BaG5,5,10"]) { click(5, 5); net.send(p); assert.equal(mapsAsk(), 1, p + " : le voyage continue"); }
const nativeMove = L.tvOrig.move; L.tvOrig.move = function (t, p) { net.send("GA001" + p[0]); };
click(5, 5); receive("BaGabc"); assert.equal(sent.pop(), "GA001abc"); assert.equal(mapsAsk(), 1, "la marche du voyage ne l'arrête pas"); L.tvOrig.move = nativeMove;
me.isWaiting = () => true; click(6, 6); assert.equal(cancelled, 1, "déjà en marche : arrêt d'abord");
G.API.datacenter.Game.isFight = true; sent = []; click(7, 7); assert.equal(sent.length, 0, "combat");
receive("BT123"); assert.equal(natives, 1, "autres paquets intacts");
console.log("OK : voyage automatique (mod client)");
