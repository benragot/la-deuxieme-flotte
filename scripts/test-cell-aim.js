// Visée à la case (28-cell-aim.as) avec le VRAI code du client (clics, survols, types d'interaction) ; seuls le dessin et le réseau
// sont simulés. La souris est imitée : le dessin d'un personnage arrête la souris, même
// privé de ses gestionnaires, sauf s'il a une zone de clic vide (hitArea). Règle mesurée dans le vrai lecteur : scripts/test-data/visee.as.
// Usage : node --expose-internals scripts/test-cell-aim.js <export ffdec du client>/scripts/__Packages (voir test-fight-real-client.js)
const path = require("path"), assert = require("assert");
const { runtime } = require("./as2-run.js");
const nop = () => {}, G = {};
class MC {}
const rt = runtime(process.argv[2], { _global: G, getTimer: () => 0, MovieClip: MC, TextFormat: MC, Key: {}, Color: MC, _level0: new MC(), _root: { createEmptyMovieClip: () => new MC() }, System: { capabilities: { version: "8" } }, Number, Object, Array, String },
  { "mx.events.EventDispatcher": { initialize: nop }, "ank.utils.Logger": { err: nop }, "dofus.graphics.battlefield.TextOverHead": MC, "dofus.graphics.gapi.core.DofusAdvancedComponent": MC });
const D = G.dofus, A = G.ank;
const stub = (o = {}) => new Proxy(o, { get: (t, k) => (k in t ? t[k] : nop) });
const own = (C, props) => { const o = Object.create(C.prototype); for (const k in props) Object.defineProperty(o, k, { value: props[k], writable: true, configurable: true }); return o; };

const sent = [], labels = new Set(), cells = {}, sprites = {};
const game = new D.datacenter.Game(); game._bRunning = true; game._nState = 3;
const player = { currentUseObject: null, isCurrentPlayer: true, data: { cellNum: 1, CharacteristicsManager: stub(), GameActionsManager: { transmittingOther: (t, p) => sent.push([t, ...p]) } },
  SpellsManager: { checkCanLaunchSpellOnCell: () => true }, InteractionsManager: stub() };
const api = (G.API = { datacenter: { Game: game, Player: player, Basics: {}, Map: { data: [] }, Sprites: { getItemAt: (i) => sprites[i] } },
  kernel: { TutorialManager: {}, GameManager: {} }, ui: stub({ getUIComponent: nop }), lang: stub() });
const gfx = (api.gfx = own(D.graphics.battlefield.DofusBattlefield, { api, isMapBuild: true, mapHandler: { getCellData: (n) => cells[n] || {} },
  interactionHandler: new A.battlefield.InteractionHandler({}, { Map: { data: [] } }), addSpriteOverHeadItem: (id) => labels.add(id),
  removeSpriteOverHeadLayer: (id) => labels.delete(id), selectSprite: nop, unSelect: nop, drawPointer: nop, hidePointer: nop, clearZoneLayer: nop, hideSpriteInfos: nop, showSpriteInfosIfWeNeed: nop }));
const cell = (num, id) => { cells[num] = { num, spriteOnID: id }; cells[num].mc = own(A.battlefield.mc.Cell, { _mcBattlefield: gfx, data: cells[num] }); };
const monster = (id, num, isVisible = true) => { cell(num, id); const d = (sprites[id] = own(D.datacenter.Monster, { id, name: "Monstre" + id, cellNum: num, isVisible, hasParent: false, isClear: false }));
  d.mc = own(A.battlefield.mc.Sprite, { _mcBattlefield: gfx, _oData: d }); };
monster("-1", 20); monster("-2", 10); monster("-3", 11, false); cell(12);

let under;
const mouse = (sprite, num) => { // personnage dessiné sous la souris (ou aucun), case sous la souris
  const next = sprite && !sprites[sprite].mc.hitArea ? sprites[sprite].mc : cells[num].mc;
  if (next === under) return; if (under && under.onRollOut) under.onRollOut(); under = next; if (next.onRollOver) next.onRollOver(); };
const aim = (type) => { player.currentUseObject = { ID: 7 }; game.setInteractionType(type); };
const start = () => { sent.length = 0; labels.clear(); under = undefined; game.setInteractionType("move"); const C = A.battlefield.Constants; gfx.setInteraction(C.INTERACTION_CELL_RELEASE_OVER_OUT); gfx.setInteraction(C.INTERACTION_SPRITE_RELEASE_OVER_OUT); };

// Sans le mod : le clic derrière le gros monstre part sur la case du gros monstre (le défaut signalé)
start(); aim("spell"); mouse("-1", 10); under.onRelease();
assert.deepStrictEqual(sent, [[300, 7, 20]]);
console.log("ok  sans le mod : le gros monstre (case 20) capte le clic fait sur la case 10");

// Frise : clic et survol d'un portrait pendant la visée
const Item = rt.load("dofus.graphics.gapi.controls.timeline.TimelineItem");
Object.defineProperty(D.graphics.gapi.controls, "timeline", { value: { TimelineItem: Item } });
for (const id in sprites) sprites[id].mc.showEffects = nop;
const portrait = (id) => own(Item, { _oData: sprites[id], _mcBackRect: {}, api, gapi: stub({ getUIComponent: nop, loadUIComponent: (n) => sent.push(n) }) });
const timeline = () => { start(); aim("spell"); const p = portrait("-2"); p.onRollOver(); assert.deepStrictEqual([...labels], ["-2"]); p.onRollOut();
  assert.deepStrictEqual([...labels], []); p.onRollOver(); p.onRelease(); assert.deepStrictEqual(sent, [[300, 7, 10]]); };
timeline();

G.LDDF = { register: (n, fn) => fn() };
rt.run(path.join(__dirname, "../mods/client/as2/28-cell-aim.as"));
for (const [type, packet] of [["spell", [300, 7, 10]], ["cc", [303, 10]]]) {
  start(); mouse("-1", 10); assert.deepStrictEqual([...labels], ["-1"], "hors visée : survol du dessin, natif");
  aim(type); assert.deepStrictEqual([...labels], [], "nom du gros monstre retiré");
  mouse("-1", 10); assert.deepStrictEqual([...labels], ["-2"], "nom du monstre de la case");
  under.onRelease(); assert.deepStrictEqual(sent, [packet]);
  assert.deepStrictEqual([...labels], []); assert.strictEqual(game.interactionType, 1);
  mouse("-1", 10); assert.deepStrictEqual([...labels], ["-1"], "après le lancer : survol natif");
}
console.log("ok  sort et corps à corps : case cliquée, nom du monstre de la case, survol natif rétabli ensuite");
start(); aim("spell"); mouse("-1", 12); under.onRelease(); assert.deepStrictEqual(sent, [[300, 7, 12]]);
start(); aim("spell"); mouse(null, 20); under.onRelease(); assert.deepStrictEqual(sent, [[300, 7, 20]]);
console.log("ok  case vide derrière le monstre, et case du gros monstre lui-même");
start(); aim("spell"); mouse(null, 11); assert.deepStrictEqual([...labels], []);
console.log("ok  monstre invisible : son nom n'est pas révélé");
timeline();
start(); const item = portrait("-2"); item.onRollOver(); assert.deepStrictEqual([...labels], ["-2"]); item.onRelease(); assert.deepStrictEqual(sent, ["PlayerInfos"]);
item.onRollOut(); assert.deepStrictEqual([...labels], []);
console.log("ok  frise : un portrait se vise comme sans le mod ; hors visée, il ouvre la fiche");
const tested = []; cells[12].spriteOnID = "-2"; player.SpellsManager.checkCanLaunchSpellOnCell = (m, s, c) => (tested.push(c.num), true);
start(); aim("spell"); mouse(null, 12); assert.strictEqual(tested.pop(), 12); cells[12].spriteOnID = undefined;
console.log("ok  monstre en marche, présent sur deux cases : portée calculée pour la case survolée");
sprites["-2"].hasParent = true; sprites["-2"].linkedParent = sprites["-1"];
start(); aim("spell"); mouse(null, 10); assert.deepStrictEqual([...labels], ["-1"]); mouse(null, 12); assert.deepStrictEqual([...labels], []);
console.log("ok  personnage porté : nom du porteur, retiré à la sortie de la case");
