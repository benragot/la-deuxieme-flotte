// Teinte des icônes de sorts (mods/client/as2/65-spell-tint.as, avec 60-site-spells.as et 57-fruits.as) sans le client, sur les VRAIES données de langue du client
// (sorts, effets, classes : lues par scripts/convert_starloco.py ; client de $LDDF_CLIENT_DIR ou du checkout principal).
// Affiche la teinte de chaque sort de chaque classe, puis vérifie quelques cas et le comportement du Loader.
// Usage : node scripts/test-spell-tint.js [--quiet]
const fs = require("fs"), path = require("path"), vm = require("vm"), assert = require("assert"), cp = require("child_process");

const py = `import json, sys
sys.path.insert(0, "scripts")
import build_flavor as bf, convert_starloco as c
from pathlib import Path
d = Path(bf.default_client(), "data", "lang", "swf")
s, e, g = (c.client_lang(k, d) for k in ("spells", "effects", "classes"))
print(json.dumps({"S": {k: {"n": v["n"], "l1": v.get("l1")} for k, v in s["S"].items()}, "E": e["E"],
                  "G": {k: {"n": v.get("ln") or v.get("sn"), "s": v["s"]} for k, v in g["G"].items()}}))`;
const D = JSON.parse(cp.execFileSync("python3", ["-I", "-c", py], { cwd: path.join(__dirname, ".."), maxBuffer: 1 << 28 }));

const PRE = "clips/spells/icons/";
function Spell(id, level) { this.id = id; this.level = level; }
function Translator() {}
Translator.prototype.getSpellText = (id) => D.S[id];
Translator.prototype.getEffectText = (id) => D.E[id];
let redraws = 0;
function MouseShortcuts() { this._sCurrentTab = "Spells"; }
MouseShortcuts.prototype.modelChanged = () => {};
MouseShortcuts.prototype.updateSpells = () => redraws++;
Spell.prototype.getSpellLevelText = function (field) { const s = new Translator().getSpellText(this.id); return s && s["l" + this.level] ? s["l" + this.level][field] : undefined; };
function Loader() { this.transform = { colorTransform: { redMultiplier: 1, greenMultiplier: 1, blueMultiplier: 1, alphaMultiplier: 1 } }; }
Loader.prototype.__set__contentPath = function (p) { this._path = p; return p; };
Loader.prototype.__get__contentPath = function () { return this._path; };
Loader.prototype.addProperty = function (n, get, set) { Object.defineProperty(this, n, { get, set, configurable: true }); };
const G = {
  LDDF: { register: (n, fn) => fn() },
  ank: { gapi: { controls: { Loader } } },
  dofus: { Constants: { SPELLS_ICONS_PATH: PRE }, datacenter: { Spell }, utils: { DofusTranslator: Translator },
    graphics: { gapi: { controls: { MouseShortcuts } } } },
  API: { lang: new Translator(), datacenter: { Player: { Inventory: [] } } },
};
const mod = (f) => vm.runInNewContext(fs.readFileSync(path.join(__dirname, "../mods/client/as2", f), "utf8"), { _global: G });
mod("60-site-spells.as"); mod("65-spell-tint.as");
const L = G.LDDF, NAME = { W: "Eau (bleu)", E: "Terre (ocre)", F: "Feu (rouge)", A: "Air (vert)", N: "inchangé (Neutre ou placement)", S: "sans dégâts (jaune)" };
const el = (id) => L.tintElement(Number(id), 0);

if (!process.argv.includes("--quiet"))
  for (const [cid, c] of Object.entries(D.G))
    if (Number(cid) <= 12) {
      console.log(`\n== ${c.n}`);
      for (const id of c.s.map(Number).filter((x) => x < 1900)) console.log(`  ${String(id).padStart(4)} ${D.S[id].n.padEnd(32)} ${NAME[el(id)]}`);
    }

const find = (n) => Object.keys(D.S).find((k) => D.S[k].n == n);
assert.strictEqual(el(find("Flèche Magique")), "F");
assert.strictEqual(el(find("Pression")), "E");
assert.strictEqual(el(find("Flèche Glacée")), "F", "Feu puis retrait de PA");
assert.strictEqual(el(find("Bulle")), "W");
assert.strictEqual(el(find("Epée Divine")), "A");
assert.strictEqual(el(find("Punition")), "N", "672 : neutre");
for (const n of ["Bond", "Transposition", "Attirance"]) if (find(n)) assert.strictEqual(el(find(n)), "N", n + " : placement, inchangé");
for (const [id, tint] of Object.entries({ 111: "S", 106: "S", 126: "S", 123: "S", 149: "S", 447: "W", 200: "F", 450: "N" }))
  assert.strictEqual(el(id), tint, D.S[id].n);
assert.strictEqual(new Translator().getSpellText(161).n, "Flèche Magique", "sorts du site chargés");
// Dans les données : un sort qui ne frappe pas (soin), un piège (élément du sort posé) et un Neutre seul
const sample = (pred) => Object.keys(D.S).find((k) => D.S[k].l1 && pred(D.S[k].l1[0].map((e) => e[0])));
const heal = sample((t) => t.length == 1 && t[0] == 108), trap = sample((t) => t.length == 1 && t[0] == 400), neutral = sample((t) => t.length == 1 && t[0] == 100);
assert.strictEqual(el(heal), "S", "soin");
assert.strictEqual(el(neutral), "N", "neutre seul");
const sub = D.S[trap].l1[0][0][1];
assert.strictEqual(el(trap), L.tintElement(sub, 1), "piège = sort posé");
assert.strictEqual(el(999999), "N", "sort inconnu : pas de teinte");
console.log(`\nok  ${D.S[heal].n} : jaune ; ${D.S[neutral].n} : inchangé ; piège ${D.S[trap].n} -> ${NAME[el(trap)]}`);

// Loader : teinte posée, alpha gardé, remise à 1 au contenu suivant ; un Loader jamais teinté n'est pas touché
const ld = new Loader(), ct = () => ld.transform.colorTransform;
ld.contentPath = PRE + find("Flèche Magique") + ".swf";
assert.deepStrictEqual([ct().redMultiplier, ct().greenMultiplier, ct().blueMultiplier, ct().alphaMultiplier], [...L.tintColors.F, 1]);
ld.contentPath = PRE + neutral + ".swf";
assert.deepStrictEqual([ct().redMultiplier, ct().greenMultiplier, ct().blueMultiplier], [1, 1, 1]);
const other = new Loader(); other.transform.colorTransform.redMultiplier = 0.5; other.contentPath = "clips/items/1/1.swf";
assert.strictEqual(other.transform.colorTransform.redMultiplier, 0.5);
assert.strictEqual(other.contentPath, "clips/items/1/1.swf");
console.log("ok  Loader : teinte posée puis retirée, alpha et transformations du client respectés");

// Fruit d'Écho (Flotte) : la barre est redessinée quand l'élément change, et seulement alors
mod("57-fruits.as");
const bar = new MouseShortcuts(), inv = G.API.datacenter.Player.Inventory;
bar.modelChanged({}); redraws = 0;
inv.push({ position: 20, _aEffects: [[700, 96]] }); bar.modelChanged({}); bar.modelChanged({});
assert.deepStrictEqual([redraws, el(find("Flèche Magique")), el(111)], [1, "W", "S"]);
bar._sCurrentTab = "Items"; inv.pop(); bar.modelChanged({}); assert.strictEqual(redraws, 1, "onglet des objets");
console.log("ok  Fruit d'Écho : barre redessinée au changement d'élément");
