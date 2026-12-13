// Journal de combat (mods/client/as2/56-chat.as) sans le client : le fichier est de l'ES3 valide, exécuté ici avec des
// doublures. Les paquets GA passent par onActions, les messages par showMessage, comme dans le client.
// Usage : node scripts/test-chat-mod.js
const fs = require("fs"), path = require("path"), vm = require("vm"), assert = require("assert");

const TEXT = {
  LOST_LP: "<b>%1</b> perd <b>%2</b> PDV.", WIN_LP: "<b>%1</b> gagne <b>%2</b> PDV.", NOCHANGE_LP: "<b>%1</b> n'a rien subi.",
  HAS_ATTACK_CC: "<b>%1</b> attaque au corps à corps.", HAS_LAUNCH_SPELL: "<b>%1</b> lance <b>%2</b>.",
};
const SPRITES = { 1: { name: "Moi", accessories: [{ unicID: 5 }] }, "-1": { name: "Arakne" }, "-2": { name: "Arakne" }, "-3": { name: "Tofu" } };
let out, now = 0, tick;
const proto = (o) => { const f = function () {}; Object.assign(f.prototype, o); return f; };
const noop = () => {};
const G = {
  LDDF_CFG: {},
  LDDF: { cfgNumber: (k, def) => def, register: (n, fn) => fn(), addTicker: (n, fn) => { tick = fn; } },
  ank: { gapi: { controls: { ChatArea: proto({ setTextFieldProperties: noop }) } } },
  dofus: {
    aks: { GameActions: proto({ onActions: noop }), Game: proto({ onTurnFinish: noop, onTurnMiddle: noop, onTurnStart: noop }) },
    Kernel: proto({ showMessage: (t, m) => { out.push(m); } }),
  },
  API: {
    lang: { getText: (k) => TEXT[k], getItemUnicText: () => ({ n: "Épée" }) },
    datacenter: { Sprites: { getItemAt: (id) => SPRITES[id], getItems: () => SPRITES } },
  },
};
vm.runInNewContext(fs.readFileSync(path.join(__dirname, "../mods/client/as2/56-chat.as"), "utf8"),
  { _global: G, getTimer: () => now });

const kernel = new G.dofus.Kernel(), actions = new G.dofus.aks.GameActions(), game = new G.dofus.aks.Game();
const say = (m) => kernel.showMessage(undefined, m, "INFO_FIGHT_CHAT");
const fill = (k, a, b) => TEXT[k].replace("%1", a).replace("%2", b);
const cast = (s) => say(fill("HAS_LAUNCH_SPELL", "Moi", s));
// Les paquets d'un lancer arrivent d'un coup, les messages suivent la file d'animations
function hits(list) {
  for (const [id, v, e] of list) actions.onActions(`;100;1;${id},${v},${e}`);
  return list.map(([id, v]) => () => say(v == 0 ? fill("NOCHANGE_LP", SPRITES[id].name)
    : fill(v < 0 ? "LOST_LP" : "WIN_LP", SPRITES[id].name, Math.abs(v))));
}
const COLORS = { "#4D4D4D": "n", "#8B4513": "t", "#1E64D2": "e", "#3CC24A": "a", "#D21E1E": "f", "#000000": "" };
function check(name, run, expected) {
  out = [];
  run();
  now += 10000; // silence : le ticker écrit le bloc
  tick();
  const got = out.map((m) => m.replace(/<font color="(.*?)">(.*?)<\/font>/g, (x, c, v) => v + COLORS[c]).replace(/<.*?>/g, ""));
  assert.deepStrictEqual(got, expected, name);
  console.log("ok  " + name);
}

check("Œil de Taupe : une ligne d'effet, une ligne par cible, le soin total à la fin", () => {
  cast("Oeil de Taupe");
  for (const n of ["Arakne", "Arakne", "Tofu"]) say(`<b>${n}</b> : -6 en portée (3 tours)`);
  const m = hits([[-1, -12, 2], [1, 6, 2], [-2, -12, 2], [1, 6, 2], [-3, -9, 2], [1, 4, 2]]);
  m[0](); m[1](); m[2]();
  say("<b>Arakne</b> est mort !");
  m[3](); m[4](); m[5]();
}, ["Moi lance Oeil de Taupe.", "Arakne (x2), Tofu : -6 en portée (3 tours)", "Arakne perd 12e PDV.", "Arakne perd 12e PDV.",
  "Arakne est mort !", "Tofu perd 9e PDV.", "Moi gagne 16e PDV."]);

check("arme à deux éléments : détail par élément, réduction sans coupure du groupe", () => {
  say(fill("HAS_ATTACK_CC", "Moi"));
  const m = hits([[-3, -10, 4], [1, 5, 4], [-3, -8, 3], [1, 4, 3]]);
  m[0](); m[1]();
  say("<b>Tofu</b> réduit les dommages de <b>2</b>.");
  m[2](); m[3]();
}, ["Moi attaque avec Épée.", "Tofu perd 18 (10f+8a) PDV.", "Tofu réduit les dommages de 2.", "Moi gagne 9 (5f+4a) PDV."]);

check("zone : la cible qui ne subit rien a sa ligne, même homonyme d'une cible touchée", () => {
  cast("Flèche");
  hits([[-1, -7, 4], [-2, 0, 4]]).forEach((f) => f());
}, ["Moi lance Flèche.", "Arakne perd 7f PDV.", "Arakne n'a rien subi."]);

check("deux lancers et un changement de tour ne se mélangent pas", () => {
  cast("A");
  hits([[-3, -5, 0], [1, 2, 0]]).forEach((f) => f());
  cast("B");
  hits([[-3, -6, 0]])[0]();
  game.onTurnFinish();
  hits([[-3, -1, 0]])[0]();
}, ["Moi lance A.", "Tofu perd 5n PDV.", "Moi gagne 2n PDV.", "Moi lance B.", "Tofu perd 6n PDV.", "Tofu perd 1n PDV."]);
