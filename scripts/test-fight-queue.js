// File d'actions de combat (mods/client/as2/26-fight-queue.as) et sort sur soi (27-self-cast.as), sans le client : fichiers
// exécutés ici avec des doublures (carte en ligne : distance = écart des numéros de case). Le « serveur » de la doublure
// répond quand le test appelle finish(). Usage : node scripts/test-fight-queue.js
const fs = require("fs"), path = require("path"), vm = require("vm"), assert = require("assert");
const noop = () => {};
const proto = (o) => { const f = function () {}; Object.assign(f.prototype, o); return f; };
let G, B, net, errors, ticks, server, me, ms, shift, gm;

function setup() {
  net = []; errors = []; ticks = []; shift = false;
  const cells = Array.from({ length: 40 }, (_, num) => ({ num, on: {}, movement: 4, mc: { num },
    addSpriteOnID(i) { this.on[i] = true; }, removeSpriteOnID(i) { delete this.on[i]; }, get spriteOnID() { return Object.keys(this.on)[0]; } }));
  const map = { getCellData: (n) => cells[n] };
  me = { id: "1", cellNum: 5, _ap: 9, _mp: 3, get AP() { return this._ap; }, get MP() { return this._mp; },
    CharacteristicsManager: { getModeratorValue: () => 0 }, sequencer: { on: false, isPlaying() { return this.on; } } };
  cells[5].addSpriteOnID("1"); cells[6].addSpriteOnID("-1"); cells[10].addSpriteOnID("-2");
  const Acts = proto({ sendActions(t, p) { net.push([t, ...p]); }, onActionsStart: noop, onActions: noop });
  const acts = new Acts();
  me.GameActionsManager = { w: false, isWaiting() { return this.w; }, clear() { this.w = false; },
    transmittingMove(t, p) { if (!this.w) { this.w = true; acts.sendActions(t, p); } },
    transmittingOther(t, p) { if (!this.w) { this.w = true; acts.sendActions(t, p); } } };
  const Game = { isFight: true, isRunning: true, isSpectator: false, interactionType: 1, setInteractionType(t) { this.interactionType = { move: 1, spell: 2, cc: 3 }[t]; } };
  const Basics = {};
  const Player = { data: me, ID: "1", isCurrentPlayer: true, RangeModerator: 0, canMoveInAllDirections: false, currentUseObject: null };
  const pathFind = (m, a, b, o) => { if (Math.abs(b - a) > o.nMaxLength) return null; const r = []; for (let i = a; i != b; ) r.push({ num: (i += Math.sign(b - a)) }); return r; }; // sans la case de départ, comme le client
  Player.InteractionsManager = { setState: noop, calculatePath(m, cell, release) {
    if (cell == me.cellNum || map.getCellData(cell).spriteOnID !== undefined) return false;
    if (!release) Basics.interactionsManager_path = pathFind(m, me.cellNum, cell, { nMaxLength: me.MP });
    return release && Basics.interactionsManager_path != null; } };
  Player.SpellsManager = { _aSpellsCountByTurn: [], _aSpellsCountByPlayer: [], _aSpellsDelay: [],
    checkCanLaunchSpell(id) { const ok = me.AP >= SPELLS[id].apCost; if (!ok) Basics.spellManager_errorMsg = "PA"; return ok; },
    checkCanLaunchSpellOnCell(m, s, c) { const d = Math.abs(c.num - me.cellNum); return d >= s.rangeMin && d <= s.rangeMax && this.checkCanLaunchSpell(s.ID); } };
  const DB = proto({
    onCellRollOver(mc) {
      if (Game.interactionType == 1) Player.InteractionsManager.calculatePath(map, mc.num, false);
      else Basics.gfx_canLaunch = Player.SpellsManager.checkCanLaunchSpellOnCell(map, Player.currentUseObject, map.getCellData(mc.num)); },
    onCellRelease(mc) {
      if (Game.interactionType == 1) { if (Player.InteractionsManager.calculatePath(map, mc.num, true)) me.GameActionsManager.transmittingMove(1, [Basics.interactionsManager_path.map((c) => c.num).join(",")]); return; }
      if (Basics.gfx_canLaunch) me.GameActionsManager.transmittingOther(Game.interactionType == 2 ? 300 : 303, Game.interactionType == 2 ? [Player.currentUseObject.ID, mc.num] : [mc.num]);
      else if (Basics.spellManager_errorMsg) errors.push(Basics.spellManager_errorMsg);
      delete Basics.spellManager_errorMsg; Player.currentUseObject = null; Game.setInteractionType("move"); } });
  const SM = proto({ addLaunchedSpell: noop });
  const GM = proto({ switchToSpellLaunch(s, isSpell) { Player.currentUseObject = s; Basics.gfx_canLaunch = false; Game.setInteractionType(isSpell ? "spell" : "cc"); } });
  const MS = proto({ click: noop });
  ms = new MS(); ms.currentTab = "Spells";
  B = new DB(); gm = new GM();
  const api = { datacenter: { Game, Player, Basics, Sprites: {} }, gfx: B, kernel: { showMessage: (t, m) => errors.push(m), TutorialManager: {}, GameManager: gm }, ui: { removeCursor: noop, getUIComponent: () => ({ _msShortcuts: ms }) } };
  B.api = gm.api = api; B.mapHandler = map; B.setInteraction = noop;
  G = { API: api,
    LDDF: { log: [], register: (n, fn) => fn(), addTicker: (n, fn) => ticks.push(fn) },
    ank: { battlefield: { Constants: {}, utils: { Pathfinding: { pathFind }, Compressor: { compressPath: (p) => p.map((c) => c.num).join(",") } } } },
    dofus: { aks: { GameActions: Acts }, managers: { GameManager: GM, SpellsManager: SM },
      graphics: { battlefield: { DofusBattlefield: DB }, gapi: { controls: { MouseShortcuts: MS } } } } };
  for (const f of ["26-fight-queue.as", "27-self-cast.as"])
    vm.runInNewContext(fs.readFileSync(path.join(__dirname, "../mods/client/as2", f), "utf8"),
      { _global: G, getTimer: () => 0, Key: { SHIFT: 16, isDown: () => shift }, _root: root,
        LocalConnection: function () { lcs.push(this); this.connect = (name) => { this.name = name; }; this.send = (...a) => sent.push(a); },
        Mouse: { addListener(l) { mouse = l; } },
        ContextMenu: function () { this.hideBuiltInItems = noop; } });
  server = { acts, cells, finish(ap, cell) {
    me._ap -= ap;
    if (cell !== undefined) { cells[me.cellNum].removeSpriteOnID("1"); me.cellNum = cell; cells[cell].addSpriteOnID("1"); }
    me.GameActionsManager.clear(); tick(); } };
}
const SPELLS = { 0: { ID: 0, apCost: 3, rangeMin: 1, rangeMax: 1 }, 7: { ID: 7, apCost: 2, rangeMin: 0, rangeMax: 4 }, 8: { ID: 8, apCost: 2, rangeMin: 1, rangeMax: 4 } };
const tick = () => ticks.forEach((t) => t());
const click = (n) => { B.onCellRollOver({ num: n }); B.onCellRelease({ num: n }); tick(); };
const hit = (id, n) => { gm.switchToSpellLaunch(SPELLS[id], id != 0); click(n); };
// jeu.swf passe le nom de sa LocalConnection dans l'adresse du jeu (_root.rc)
let lcs, root, sent, mouse;
const resetRoot = () => { lcs = []; sent = []; root = { rc: "_lddf_rc0.5", _xmouse: 400, _ymouse: 20 }; };
resetRoot();
function test(name, fn) { resetRoot(); setup(); fn(); console.log("ok  " + name); }

test("3 coups de dagues à la suite : 3 envois, un par un ; le 4e est refusé faute de PA", () => {
  hit(0, 6); hit(0, 6); hit(0, 6);
  assert.strictEqual(net.length, 1);
  gm.switchToSpellLaunch(SPELLS[0], false);
  assert.deepStrictEqual(errors, ["PA"]);
  server.finish(3); assert.strictEqual(net.length, 2);
  server.finish(3); server.finish(3);
  assert.deepStrictEqual(net, [[303, 6], [303, 6], [303, 6]]);
});
test("déplacement puis corps à corps depuis la case d'arrivée, puis sort", () => {
  click(8); hit(0, 10); // 10 est à 2 cases de 8 : hors de portée, rien en file
  assert.strictEqual(G.LDDF.fightQueue.items.length, 0);
  server.cells[10].removeSpriteOnID("-2"); server.cells[9].addSpriteOnID("-2");
  hit(0, 9); hit(8, 9);
  assert.strictEqual(me.cellNum, 5); assert.deepStrictEqual(Object.keys(server.cells[5].on), ["1"]);
  server.finish(0, 8); server.finish(3); server.finish(2);
  assert.deepStrictEqual(net, [[1, "6,7,8"], [303, 9], [300, 8, 9]].slice(0, 3));
});
test("les PM des déplacements en attente sont comptés ; une seule case est un déplacement", () => {
  server.cells[6].removeSpriteOnID("-1");
  click(7); click(9); // 2 PM puis 2 : il n'en reste qu'un
  assert.strictEqual(G.LDDF.fightQueue.items.length, 0);
  click(8); server.finish(0, 7); me._mp = 1; tick();
  assert.deepStrictEqual(net, [[1, "6,7"], [1, "8"]]);
});
test("sort puis déplacement : jamais deux envois à la fois", () => {
  server.cells[6].removeSpriteOnID("-1");
  hit(8, 7); click(8);
  assert.strictEqual(net.length, 1);
  server.finish(2);
  assert.deepStrictEqual(net, [[300, 8, 7], [1, "6,7,8"]]);
});
test("cible morte, case non atteinte, refus du serveur, tour fini : file vidée", () => {
  hit(0, 6); hit(0, 6); hit(8, 6);
  server.cells[6].removeSpriteOnID("-1"); server.finish(3);
  assert.strictEqual(net.length, 1); assert.strictEqual(errors.length, 1);
  click(8); hit(8, 9); server.finish(0, 6);
  assert.strictEqual(net.length, 2); assert.strictEqual(errors.length, 2);
  hit(8, 9); hit(8, 9); server.acts.onActions(";0"); tick();
  assert.strictEqual(net.length, 3); assert.strictEqual(G.LDDF.fightQueue.busy(), false);
  hit(8, 9); hit(8, 9); G.API.datacenter.Player.isCurrentPlayer = false; tick();
  assert.strictEqual(G.LDDF.fightQueue.items.length, 0);
});
test("Maj + clic : sort sur soi, y compris après un déplacement en attente ; portée minimale respectée", () => {
  shift = true;
  ms.click({ target: { contentData: SPELLS[7] } });
  assert.deepStrictEqual(net, [[300, 7, 5]]);
  server.cells[6].removeSpriteOnID("-1"); click(7); ms.click({ target: { contentData: SPELLS[7] } });
  server.finish(2); server.finish(0, 7); server.finish(2);
  assert.deepStrictEqual(net.slice(1), [[1, "6,7"], [300, 7, 7]]);
  ms.click({ target: { contentData: SPELLS[8] } });
  assert.deepStrictEqual(errors, ["Ce sort ne peut pas être lancé sur soi."]);
});
test("clic droit venu de jeu.swf : le sort de la case sous la souris est lancé sur soi", () => {
  assert.strictEqual(lcs[0].name, "_lddf_rc0.5");
  ms._ctr1 = { _visible: true, contentData: SPELLS[8], hitTest: () => false };
  ms._ctr2 = { _visible: true, contentData: SPELLS[7], hitTest: (x, y) => x == 400 && y == 20 };
  lcs[0].rc();
  assert.deepStrictEqual(net, [[300, 7, 5]]);
  ms._ctr2.hitTest = () => false; lcs[0].rc();   // clic droit ailleurs : rien
  assert.strictEqual(net.length, 1);
});
test("souris sur une case de sort : jeu insensible, survol et clic gauche rejoués une fois ; tout est rendu en sortant", () => {
  const seen = [], muted = () => sent.length && !sent[sent.length - 1][2];
  let inside = true;
  const ctr = ms._ctr2 = { _visible: true, contentData: SPELLS[7], hitTest: () => inside, _mcHighlight: { _visible: false }, _nLastClickTime: 1 };
  ctr._mcInteraction = { onRollOver() { seen.push("over"); ctr._mcHighlight._visible = true; }, onRollOut() { seen.push("out"); ctr._mcHighlight._visible = false; },
    onRelease() { seen.push("clic"); ctr._nLastClickTime++; }, onPress() { seen.push("appui"); }, onDragOut() { seen.push("sorti"); } };
  tick(); assert(!muted());                                   // sans survol natif (case couverte par une fenêtre) : rien
  ctr._mcInteraction.onRollOver(); tick(); assert(muted());
  assert.deepStrictEqual(sent[sent.length - 1], ["_lddf_rc0.5m", "souris", false]);
  ctr._mcInteraction.onRollOut(); tick();                     // sortie envoyée par le lecteur : survol remis
  mouse.onMouseDown(); mouse.onMouseUp(); tick(); tick();     // clic non transmis : rejoué une fois
  mouse.onMouseDown(); mouse.onMouseUp(); ctr._nLastClickTime++; tick();   // clic transmis : pas rejoué
  assert.deepStrictEqual(seen, ["over", "out", "over", "clic"]);
  mouse.onMouseDown(); inside = false; tick(); assert(!muted());           // sort glissé hors de sa case
  assert.deepStrictEqual(seen.slice(4), ["appui", "sorti"]);
  mouse.onMouseUp(); inside = true; tick(); assert(muted());
  const seen1 = []; let near = true;                                      // case voisine : jamais rendu entre les deux
  ms._ctr1 = { _visible: true, contentData: SPELLS[8], hitTest: () => near, _mcHighlight: { _visible: false }, _mcInteraction: { onRollOver: () => seen1.push("over"), onRollOut: () => seen1.push("out") } };
  sent.length = 0; tick(); tick(); assert(sent.every((m) => !m[2]) && muted()); assert.deepStrictEqual(seen1, ["over"]);
  near = false; tick(); assert(muted()); assert(seen1.includes("out"));
  G.API.datacenter.Game.isRunning = false; tick(); assert(!muted());       // fin du combat
  G.API.datacenter.Game.isRunning = true;
  G.LDDF.selfCast.onMenu(); assert.deepStrictEqual(net, [[300, 7, 5]]);    // secours : le menu s'est ouvert, le sort part quand même
});
