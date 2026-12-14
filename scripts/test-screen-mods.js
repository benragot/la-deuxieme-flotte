// Bords de l'écran (24-screen-edges.as) et transparence derrière les décors (25-see-behind.as), sans le client.
// Usage : node scripts/test-screen-mods.js
const fs = require("fs"), path = require("path"), vm = require("vm"), assert = require("assert");
const proto = (o) => { const f = function () {}; Object.assign(f.prototype, o); return f; };
let now = 0, tick, items, tiles, G;
const C = { CELL_WIDTH: 53, CELL_HEIGHT: 27, SPRITE_POINTS_OFFSET: 46, GHOSTVIEW_SPRITE_ALPHA: 60 };
class Sprite { // pieds en (x, y), dessin de 30 x 60 au-dessus
  constructor(cell, x, y) { this._x = x; this._y = y; this._oData = { cellNum: cell, allowGhostMode: true, isVisible: true, mc: this }; this.depth = cell * 100 + 30;
    this._mcGfx = { _alpha: 100, getBounds: () => ({ xMin: this._x - 15, xMax: this._x + 15, yMin: this._y - 60, yMax: this._y }) }; this._mcBattlefield = G.API.gfx; }
  setDepth() { this.depth = this._oData.cellNum * 100 + 30; } swapDepths(d) { this.depth = d; } setAlpha(a) { this._mcGfx._alpha = a; }
}
const OverHead = proto({ setPosition() {} }), Points = proto({ addPoints(id, x, y) { this._oList = { [id]: [{ _x: x, _y: y, _tf: { _width: 40 } }] }; } });
const Effects = proto({}); Effects.prototype.addProperty = function (n, get) { Object.defineProperty(this, n, { get }); };
const bf = { bGhostView: false, _bMapBuild: true, screenWidth: 742, screenHeight: 432, container: { _x: 0, _y: 0, _xscale: 100, ExternalContainer: { Object2: {} } },
  datacenter: { Map: { width: 15, height: 17 } }, mapHandler: { getCellsData: () => tiles } };
G = { LDDF: { register: (n, fn) => fn(), addTicker: (n, fn) => { tick = fn; } },
  API: { gfx: bf, datacenter: { Sprites: { getItems: () => items } } },
  flash: { geom: { Matrix: function () {} }, display: { BitmapData: function () { this.draw = (mc) => { this.mc = mc; }; this.dispose = () => {};
    this.getPixel32 = (x, y) => (this.mc.opaque(x * 4, y * 4) ? 0xff000000 : 0); } } },
  dofus: { graphics: { battlefield: { EffectsOverHead: Effects } } },
  ank: { battlefield: { Constants: C, PointsHandler: Points, SpriteHandler: proto({ setSpriteGhostView() {} }), MapHandler: proto({ build() {} }), mc: { OverHead, Sprite },
    utils: { SpriteDepthFinder: { getFreeDepthOnCell: (m, s, n, g) => n * 100 + 30 + (g ? 100000 : 0) } } } } };
for (const f of ["24-screen-edges.as", "25-see-behind.as"])
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, "../mods/client/as2", f), "utf8"), { _global: G, getTimer: () => now });

// Étiquette de 120 x 20 posée à 65 px au-dessus du sprite
function label(x, y) {
  const o = new OverHead();
  Object.assign(o, { _mcBattlefield: bf, _mcSprite: { _x: x, _y: y }, _x: x, _y: y, _xscale: 100 });
  o._mcItems = { getBounds: () => ({ xMin: o._x - 60, xMax: o._x + 60, yMin: o._y - 65, yMax: o._y - 45 }) };
  o.setPosition(20, 120);
  return o._mcItems.getBounds();
}
assert.deepStrictEqual(label(400, 200), { xMin: 340, xMax: 460, yMin: 135, yMax: 155 });
assert.strictEqual(label(10, 200).xMin, 0);
assert.strictEqual(label(735, 200).xMax, 742);
assert.strictEqual(label(400, 20).yMin, 0);
console.log("ok  noms : inchangés au centre, ramenés dans l'écran aux bords");
function points(x, y) { const h = new Points(); h._mcBattlefield = bf; h.addPoints("1", x, y - 50, "-12", 0); return h._oList["1"][0]; }
assert.deepStrictEqual([points(400, 300)._x, points(400, 300)._y], [400, 250]);
assert.strictEqual(points(400, 0)._y - 46 - 14, 0);
assert.strictEqual(points(5, 300)._x, 20);
assert.strictEqual(points(740, 300)._x, 722);
console.log("ok  dégâts : inchangés au centre, course entière visible en haut, texte entier sur les côtés");

// Bâtiment de 100 x 120 sur la case 200 (x 300 à 400, y 180 à 300), moitié droite transparente
const wall = { _x: 300, _y: 300, _xscale: 100, _yscale: 100, _visible: true, opaque: (x) => x < 50,
  getBounds(ref) { return ref === this ? { xMin: 0, xMax: 100, yMin: -120, yMax: 0 } : { xMin: 300, xMax: 400, yMin: 180, yMax: 300 }; } };
tiles = []; tiles[200] = { mcObject2: wall }; for (let i = 0; i < 200; i++) tiles[i] = {};
const s = new Sprite(150, 250, 280); items = { 1: s._oData };
const at = (x, cell = 150) => { s._x = x; s._oData.cellNum = cell; now += 60; tick(); return s._mcGfx._alpha; };
assert.strictEqual(at(250), 100);
assert.strictEqual(at(325), 60); assert.ok(s.depth > 100000);
s.setDepth(); assert.ok(s.depth > 100000, "un pas de plus garde la profondeur");
assert.strictEqual(at(380), 100); assert.ok(s.depth < 100000);
assert.strictEqual(at(325, 210), 100, "devant le bâtiment");
at(325); now += 2000; wall._visible = false; tick(); assert.strictEqual(s._mcGfx._alpha, 100, "décor masqué (combat)");
wall._visible = true; at(325); new G.ank.battlefield.SpriteHandler().setSpriteGhostView(true); assert.strictEqual(s._mcGfx._alpha, 100, "option native");
// Carte pleine : 50 personnages en mouvement, 500 décors ; au plus 4 calculs par image, tous revus en moins d'une demi-seconde
items = {}; for (let i = 0; i < 50; i++) items[i] = new Sprite(150, 250 + i, 280)._oData;
let calls = 0; const ghost = G.LDDF.ghost, original = ghost.hiddenPoints; ghost.hiddenPoints = function () { calls++; return original.apply(this, arguments); };
ghost.waiting = []; now += 2000; const seen = new Set();
for (let f = 0; f < 30; f++) { calls = 0; now += 17; for (const k in items) items[k].mc._x += 1; tick(); assert.ok(calls <= 4); for (const k in items) if (items[k].mc._lddfT) seen.add(k); }
assert.strictEqual(seen.size, 50);
console.log("ok  transparence : seulement derrière la partie opaque du décor, retirée à la sortie");
