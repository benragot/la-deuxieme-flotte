// File d'actions de combat (26-fight-queue.as, 27-self-cast.as, 28-cell-aim.as) avec le VRAI code du client : séquenceur, gestionnaires d'actions,
// de sorts et de chemins, lecture des paquets, clic sur une case. Seuls le dessin, l'horloge et le serveur sont simulés ; le
// serveur répond comme Araknemu (paquets relevés dans server/logs/game.log) et refuse (GA;0) une action envoyée trop tôt.
// Des milliers de tours avec des clics au hasard, à un rythme impossible pour un humain ; échec si une action est perdue, refusée
// alors que la visée l'acceptait, ou si le client reste bloqué.
//   1. exporter le client d'origine : java -jar tools/ffdec/ffdec-cli.jar -export script <dossier> build/client-orig/loader.swf
//   2. node --expose-internals scripts/test-fight-real-client.js <dossier>/scripts/__Packages [tours, défaut 3000] [graine]
const path = require("path"), assert = require("assert");
const { runtime } = require("./as2-run.js");
const [dir, turns = "3000", seed0 = "1"] = process.argv.slice(2);
let seed = Number(seed0);
const rnd = () => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed / 2147483648; };
let noiseSeed = 7; // délais (réseau, rythme des clics) : tirage séparé, pour rejouer les mêmes clics à un autre rythme
const noise = () => { noiseSeed = (noiseSeed * 1103515245 + 12345) % 2147483648; return noiseSeed / 2147483648; };
const pick = (a) => a[Math.floor(rnd() * a.length)];

// Horloge simulée
let now = 100000, timers = [];
const later = (delay, fn, key) => timers.push({ at: now + delay, fn, key });
const run = (ms) => { const end = now + ms; for (;;) {
  const due = timers.filter((t) => t.at <= end).sort((a, b) => a.at - b.at)[0];
  const frame = nextFrame;
  if (due && due.at <= frame) { now = Math.max(now, due.at); timers.splice(timers.indexOf(due), 1); due.fn(); continue; }
  if (frame > end) break;
  now = frame; nextFrame += 17; for (const t of tickers) t();
} now = end; };
let nextFrame = now, tickers = [];

const G = {}, nop = () => {};
class MC {}
const sandbox = { _global: G, getTimer: () => now, random: (n) => Math.floor(rnd() * n), MovieClip: MC, MovieClipLoader: MC, Key: { SHIFT: 16, isDown: () => false },
  ContextMenu: function () { this.hideBuiltInItems = nop; }, LocalConnection: function () { this.connect = nop; }, AsBroadcaster: { initialize(o) { o.broadcastMessage = nop; } }, _root: new MC(), _level0: new MC(), TextFormat: MC, Color: MC, Sound: MC, XML: MC, XMLSocket: MC, LoadVars: MC, SharedObject: { getLocal: () => ({ data: {} }) }, TextField: MC, Mouse: { addListener: nop }, Stage: { addListener: nop }, System: { security: {}, capabilities: {} },
  Number: Object.assign((v) => (v === "" || v === undefined ? NaN : Number(v)), { MAX_VALUE: Number.MAX_VALUE }) }; // AS2 : Number("") = NaN
Object.assign(G, { isNaN, parseInt, parseFloat });
const stub = (extra = {}) => new Proxy(extra, { get: (t, k) => (k in t ? t[k] : typeof k == "string" ? nop : undefined) });
const rt = runtime(dir, sandbox, {
  "ank.utils.Timer": { setTimer(ref, type, obj, fn, delay, args) { later(delay, () => fn.apply(obj, args || []), ref); }, removeTimer(ref) { timers = timers.filter((t) => t.key !== ref); } },
  "ank.utils.Logger": stub(), "ank.utils.PatternDecoder": stub({ combine: (s) => s }),
  "ank.utils.ExtendedString": function (v) { this.s = String(v); this.addLeftChar = (c, n) => this.s.padStart(n, c); this.toString = () => this.s; },
  "mx.events.EventDispatcher": { initialize(o) { o.dispatchEvent = nop; } },
  "dofus.DofusCore": { getInstance: () => stub() },
  "dofus.datacenter.Spell": function () {}, "dofus.datacenter.CloseCombat": function () {}, "dofus.datacenter.Item": function () {},
  "ank.battlefield.datacenter.VisualEffect": function () {},
});
const D = G.dofus, A = G.ank;
const own = (o, props) => { for (const k in props) Object.defineProperty(o, k, { value: props[k], writable: true, configurable: true, enumerable: true }); return o; };
const make = (C, props) => own(Object.create(C.prototype), props);

// Carte 15 x 17 vide, quelques murs
const W = 15, H = 17, N = W * H + (W - 1) * (H - 1);
const SPELLS = [
  { ID: 0, apCost: 4, rangeMin: 1, rangeMax: 1, launchCountByTurn: 0, launchCountByPlayerTurn: 0, delayBetweenLaunch: 0 },                     // corps à corps
  { ID: 1, apCost: 2, rangeMin: 1, rangeMax: 6, lineOfSight: true, launchCountByTurn: 2, launchCountByPlayerTurn: 0, delayBetweenLaunch: 0 },   // 2 par tour
  { ID: 2, apCost: 2, rangeMin: 0, rangeMax: 3, lineOfSight: true, launchCountByTurn: 0, launchCountByPlayerTurn: 1, delayBetweenLaunch: 0 },   // 1 par cible
  { ID: 3, apCost: 3, rangeMin: 0, rangeMax: 5, lineOnly: true, launchCountByTurn: 0, launchCountByPlayerTurn: 0, delayBetweenLaunch: 3 },      // relance 3 tours
  { ID: 4, apCost: 1, rangeMin: 1, rangeMax: 8, launchCountByTurn: 0, launchCountByPlayerTurn: 0, delayBetweenLaunch: 0, freeCell: true },
];
let net, messages, cells, me, mob, api, gfx, gm, server, Q;

function setup() {
  timers = []; tickers = []; net = []; messages = []; nextFrame = now;
  const map = make(A.battlefield.MapHandler, {});
  map.resetEmptyCells = nop;
  api = G.API = {};
  const datacenter = { Map: { width: W, height: H, data: [] }, Basics: {}, Sprites: { o: {}, getItemAt(i) { return this.o[i]; }, getItems() { return this.o; } } };
  map._oDatacenter = datacenter;
  cells = datacenter.Map.data;
  for (let i = 0; i < N; i++) {
    const l = Math.floor(i / (2 * W - 1)), c = i - l * (2 * W - 1), odd = c >= W;
    cells.push(Object.assign(new A.battlefield.datacenter.Cell(), { num: i, x: (odd ? c - W + 0.5 : c) * 53, y: (2 * l + (odd ? 1 : 0)) * 13.5, mc: { num: i },
      movement: rnd() < 0.08 ? 0 : 4, lineOfSight: true }));
  }
  datacenter.Game = new D.datacenter.Game(); Object.assign(datacenter.Game, { _nState: 3, _bRunning: true, _sCurrentPlayerID: "1", _bSpectator: false });
  datacenter.Game.setInteractionType("move");
  const P = (datacenter.Player = make(D.datacenter.LocalPlayer, { api, currentUseObject: null, summonedCreaturesID: {} }));
  Object.defineProperties(P, { ID: { value: "1", writable: true }, isCurrentPlayer: { get: () => datacenter.Game.currentPlayerID == "1" },
    Spells: { value: { findFirstItem: (k, id) => ({ item: SPELLS[id] }) } }, RangeModerator: { value: 0 }, SummonedCreatures: { value: 0, writable: true }, canMoveInAllDirections: { value: false } });
  const sprite = (id, cell) => {
    const s = make(D.datacenter.Character, { api, id, _nCellNum: cell, LP: 100, dispatchEvent: nop, broadcastMessage: nop, _bVisible: true,
      CharacteristicsManager: stub({ getModeratorValue: () => 0 }), EffectsManager: stub() });
    s.sequencer = new A.utils.Sequencer(1000);
    s.GameActionsManager = new D.managers.GameActionsManager(s, api);
    s.updateLP = nop; s.hasCarriedParent = s.hasCarriedChild = () => false;
    cells[cell].movement = 4; cells[cell].addSpriteOnID(id); datacenter.Sprites.o[id] = s;
    s.mc = stub({ setPosition: nop, clear: () => { cells[s.cellNum].removeSpriteOnID(id); delete datacenter.Sprites.o[id]; },
      setAnim: (a) => later(a == "Die" ? 500 : 250, () => s.sequencer.onActionEnd()),
      moveToCell(seq, num) { later(120, () => { cells[s.cellNum].removeSpriteOnID(id); s.cellNum = num; cells[num].addSpriteOnID(id); seq.onActionEnd(); }); } });
    return s;
  };
  const free = () => { for (;;) { const c = Math.floor(rnd() * N); if (cells[c].movement == 4 && cells[c].spriteOnID === undefined) return c; } };
  me = sprite("1", 221); me._ap = 12; me._mp = 6;
  mob = ["-1", "-2", "-3"].map((id, i) => sprite(id, i == 0 ? 236 : free()));
  P.SpellsManager = new D.managers.SpellsManager(P);
  Object.defineProperty(P, "data", { value: me, configurable: true });
  P.InteractionsManager = new D.managers.InteractionsManager(P, api);
  const handler = make(A.battlefield.SpriteHandler, { _oSprites: datacenter.Sprites });
  gfx = make(D.graphics.battlefield.DofusBattlefield, { api, spriteHandler: handler });
  for (const n of ["select", "unSelect", "drawPointer", "clearPointer", "clearZoneLayer", "drawZone", "addPointerShape", "setInteraction", "showSpriteInfosIfWeNeed", "removeSpriteBubble",
    "hideSpriteOverHead", "addSpritePoints", "autoCalculateSpriteDirection", "addSpriteBubble"]) Object.defineProperty(gfx, n, { value: nop });
  Object.defineProperties(gfx, { mapHandler: { value: map }, isMapBuild: { value: true }, isJumpActivate: { value: false }, visualEffectHandler: { value: { addEffect: nop } } });
  handler._mcBattlefield = gfx; handler.autoCalculateSpriteDirection = nop;
  gm = make(D.managers.GameManager, { api, _nLastSpellLaunch: 0 }); gm.drawAllowedZone = nop;
  const acts = make(D.aks.GameActions, { api, aks: { send: (p) => { net.push(p); later(5 + noise() * 60, () => server.receive(p)); } } });
  Object.assign(api, { datacenter, gfx, network: { GameActions: acts, Game: { turnEnd: nop } }, sounds: { events: stub() }, lang: stub({ getText: (k, p) => k, getSpellText: () => ({ n: "sort" }) }),
    ui: stub({ getUIComponent: () => stub() }),
    kernel: { showMessage: (t, m, k) => { if (k == "ERROR_CHAT") messages.push(m); }, GameManager: gm, TutorialManager: {}, TipsManager: stub(), SpeakingItemsManager: stub() } });
  server = makeServer(acts);
}

// Serveur : une action à la fois, effets quand le client acquitte (GKK) ou à la fin de la durée prévue
function makeServer(acts) {
  const s = { pending: null, refused: 0, done: [], cell: me.cellNum, ap: 12, mp: 6, dead: {}, early: 0 };
  const queue = [];  // paquets vers le client : ordre gardé malgré un délai variable
  let last = now;
  const send = (f, data) => { last = Math.max(last, now + 5 + noise() * 60); later(last - now, () => acts[f](data)); };
  const end = () => { const p = s.pending; s.pending = null; if (!p) return; timers = timers.filter((t) => t.key !== p); p.apply(); };
  s.receive = (p) => {
    if (p.startsWith("GKK")) return end();
    const type = Number(p.slice(2, 5)), args = p.slice(5);
    if (s.pending || s.over) { s.early++; return send("onActions", ";0"); }
    if (s.refuse) { s.refuse = false; s.refused++; return send("onActions", ";0"); }
    const a = (s.pending = {});
    send("onActionsStart", "1");
    if (type == 1) {
      const start = "a" + [s.cell >> 6, s.cell & 63].map((n) => A.utils.Compressor.encode64(n)).join(""); // case de départ ajoutée par le serveur
      const steps = A.battlefield.utils.Compressor.extractFullPath(gfx.mapHandler, start + args).map(Number).slice(1);
      const target = steps[steps.length - 1];
      if (s.trap && steps.length > 1) { steps.length = 1; s.trap = false; }
      a.apply = () => { s.mp -= steps.length; s.cell = steps[steps.length - 1]; assert(s.mp >= 0, "PM négatifs"); s.done.push("M" + target);
        send("onActions", `;129;1;1,-${steps.length}`); send("onActionsFinish", "2|1"); };
      const path = [s.cell, ...steps].map((num, i, l) => ({ num, dir: i ? A.battlefield.utils.Pathfinding.getDirection(gfx.mapHandler, l[i - 1], num) : 0 }));
      send("onActions", `0;1;1;${start}${A.battlefield.utils.Compressor.compressPath(path.slice(1))}`);
      later(300 * steps.length, end, a);
    } else {
      const [id, num] = type == 303 ? [0, Number(args)] : args.split(";").map(Number), spell = SPELLS[id];
      a.apply = () => { s.ap -= spell.apCost; assert(s.ap >= 0, "PA négatifs"); s.done.push(`S${id}@${num}`);
        send("onActions", `;102;1;1,-${spell.apCost}`);
        const hit = mob.find((m) => cells[num].spriteOnID == m.id && !s.dead[m.id]);
        if (hit) { send("onActions", `;100;1;${hit.id},-10,4`); if (s.kill == hit.id) { s.dead[hit.id] = true; send("onActions", `;103;1;${hit.id}`); } }
        send("onActionsFinish", "0|1"); };
      send("onActions", type == 303 ? `0;303;1;${num}` : `0;300;1;${id},${num},902,1,31,2,1`);
      later(500, end, a);
    }
  };
  return s;
}

// Un clic : survol puis relâchement, comme la souris
const over = (n) => gfx.onCellRollOver(cells[n].mc), release = (n) => { over(n); gfx.onCellRelease(cells[n].mc); };

G.LDDF = { register(n, fn) { fn(); }, addTicker(n, fn) { installed.push(fn); } };
const installed = [];
setup();
const MODS = path.join(__dirname, "../mods/client/as2");
G.LDDF.cfgNumber = (k, d) => d; G.LDDF.isFight = () => true;
// Le mod de fin de tour a besoin de classes non chargées ici : seul son état est fourni
G.LDDF.turnSafe = { busy: () => G.LDDF.fightQueue.busy(), since: 0 };
for (const f of ["26-fight-queue.as", "27-self-cast.as", "28-cell-aim.as"]) rt.run(path.join(MODS, f));
Q = G.LDDF.fightQueue;

const stats = { turns: 0, clicks: 0, queued: 0, sent: 0, cancelled: 0 };
function playTurn(t, slow) {
  setup(); tickers = installed.slice(); Q.items = []; Q.sent = undefined; Q.next = undefined; Q.wasBusy = false;
  const incident = rnd() < 0.2;
  if (incident) server[pick(["kill", "trap", "refuse"])] = "-1";
  const log = [], wanted = [];
  for (let i = 0, n = 2 + Math.floor(rnd() * 8); i < n; i++) {
    const before = Q.items.length, sentBefore = net.filter((p) => p.startsWith("GA")).length;
    let name;
    if (rnd() < 0.4) {
      const near = cells.filter((c) => A.battlefield.utils.Pathfinding.goalDistance(gfx.mapHandler, Q.plan().cell, c.num) <= 4);
      const c = pick(near).num; release(c); name = "M" + c;
    } else {
      const s = pick(SPELLS), target = s.freeCell || rnd() < 0.15 ? pick(cells).num : rnd() < 0.2 ? Q.plan().cell : pick(mob).cellNum;
      gm.switchToSpellLaunch(s, s.ID != 0); release(target); name = `S${s.ID}@${target}`;
      if (api.datacenter.Game.interactionType != 1) { api.datacenter.Game.setInteractionType("move"); api.datacenter.Player.currentUseObject = null; } // Échap
    }
    stats.clicks++;
    const taken = Q.items.length > before || net.filter((p) => p.startsWith("GA")).length > sentBefore;
    if (taken && name[0] == "M") name = "M" + (Q.items.length > before ? Q.items[Q.items.length - 1] : Q.sent).cell; // vers une case fermée : arrêt avant
    log.push(`${now} ${name}${taken ? " pris" : ""}`);
    if (taken) { wanted.push(name); if (Q.items.length > before) stats.queued++; }
    run(slow ? 5000 : [0, 0, 10, 40, 90, 200, 700][Math.floor(noise() * 7)]);
  }
  run(15000);
  const done = server.done, fail = (m) => { console.log(`ÉCHEC tour ${t}${slow ? " (clics lents)" : ""} (graine ${seed0}) : ${m}\nclics : ${log.join(" | ")}\nréseau : ${net.join(" ")}\nserveur : ${done.join(" ")}\nmessages : ${messages.join(" | ")}`); process.exit(1); };
  if (server.early) fail(`${server.early} action(s) envoyée(s) trop tôt`);
  if (Q.busy() || Q.items.length) fail("client bloqué");
  if (me.AP != server.ap || me.MP != server.mp || me.cellNum != server.cell) fail(`client et serveur différents : PA ${me.AP}/${server.ap} PM ${me.MP}/${server.mp} case ${me.cellNum}/${server.cell}`);
  let at = 0; for (const d of done) { const k = wanted.indexOf(d, at); if (k < 0 || (!incident && k != at)) fail("ordre des actions changé"); at = k + 1; }
  if (done.length < wanted.length) { if (!incident) fail(`actions perdues, demandées : ${wanted.join(" ")}`); if (!messages.length && done.length + server.refused < wanted.length) fail("annulation sans message"); stats.cancelled++; }
  const sprites = cells.filter((c) => c.allSpritesOn && c.allSpritesOn["1"]).map((c) => c.num);
  if (sprites.join() != String(me.cellNum)) fail(`personnage présent sur les cases ${sprites}`);
  stats.turns++; stats.sent += done.length;
  return { incident, log: log.map((l) => l.replace(/^\d+ /, "")).join(" | "), fail };
}
for (let t = 0; t < Number(turns); t++) {
  const start = seed, fast = playTurn(t, false), after = seed;
  if (fast.incident) continue;   // cible morte ou piège : un joueur lent verrait le résultat avant de cliquer
  seed = start;
  const slow = playTurn(t, true);
  if (fast.log != slow.log) slow.fail(`réponse différente selon le rythme des clics\nvite : ${fast.log}\nlent : ${slow.log}`);
  seed = after;
}
console.log(`OK : ${stats.turns} tours, ${stats.clicks} clics, ${stats.sent} actions jouées (${stats.queued} mises en attente), ${stats.cancelled} tours avec annulation justifiée (cible morte, piège, refus du serveur)`);
if (process.env.DEBUG) console.log("méthodes absentes :", [...rt.missing].join(" "));
