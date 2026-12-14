// Exécute du code ActionScript 2 du client (classes décompilées par ffdec, mods de mods/client/as2) dans node, avec la tolérance
// d'AS2 : lire une propriété ou appeler une méthode absente donne undefined au lieu d'une erreur. Pour les tests, sans le client.
// Lancer avec : node --expose-internals (analyseur acorn fourni avec node).
const fs = require("fs"), path = require("path"), vm = require("vm");
const acorn = require("internal/deps/acorn/acorn/dist/acorn");

// a.b -> $g(a,"b") ; a.f(x) -> $c(a,"f",[x]) ; f(x) -> $f(...) ; a.b = v -> $s(a,"b",v)
function tolerant(code) {
  const ast = acorn.parse(code, { ecmaVersion: 2020, allowReturnOutsideFunction: true });
  const src = (n) => code.slice(n.start, n.end);
  const key = (n) => (n.computed ? gen(n.property) : JSON.stringify(n.property.name));
  function gen(n) {
    if (!n) return "";
    switch (n.type) {
      case "MemberExpression": return `$g(${gen(n.object)},${key(n)})`;
      case "CallExpression": {
        const args = `[${n.arguments.map(gen).join(",")}]`;
        if (n.callee.type == "MemberExpression") return `$c(${gen(n.callee.object)},${key(n.callee)},${args})`;
        return `$f(typeof ${src(n.callee)} == "undefined" ? undefined : ${gen(n.callee)},${args})`;
      }
      case "NewExpression": return `$n(${gen(n.callee)},[${n.arguments.map(gen).join(",")}])`;
      case "AssignmentExpression":
        if (n.left.type == "MemberExpression") {
          const o = gen(n.left.object), k = key(n.left), op = n.operator.slice(0, -1);
          return `$s(${o},${k},${op ? `$g(${o},${k}) ${op} (${gen(n.right)})` : gen(n.right)})`;
        } break;
      case "UpdateExpression":
        if (n.argument.type == "MemberExpression")
          return `$u(${gen(n.argument.object)},${key(n.argument)},${n.operator == "++" ? 1 : -1},${n.prefix})`;
        break;
      case "UnaryExpression":
        if (n.operator == "delete" && n.argument.type == "MemberExpression") return `$d(${gen(n.argument.object)},${key(n.argument)})`;
        break;
      case "BinaryExpression":
        if (n.operator == "instanceof") return `$i(${gen(n.left)},${gen(n.right)})`;
    }
    // Autres nœuds : texte d'origine, enfants remplacés
    const kids = [];
    for (const k of Object.keys(n)) for (const c of [].concat(n[k])) if (c && typeof c == "object" && c.type) kids.push(c);
    kids.sort((a, b) => a.start - b.start);
    let out = "", at = n.start;
    for (const c of kids) { if (c.start < at) continue; out += code.slice(at, c.start) + gen(c); at = c.end; }
    return out + code.slice(at, n.end);
  }
  return gen(ast);
}

// Corps d'une fonction à partir de son accolade ouvrante (chaînes ignorées)
function block(s, i) {
  let depth = 0, quote = "";
  for (let j = i; j < s.length; j++) {
    const c = s[j];
    if (quote) { if (c == "\\") j++; else if (c == quote) quote = ""; continue; }
    if (c == '"' || c == "'") quote = c;
    else if (c == "{") depth++;
    else if (c == "}" && --depth == 0) return j + 1;
  }
  throw new Error("accolade non fermée");
}

// dir : dossier scripts/__Packages de l'export ffdec ; globals : _global du client ; stubs : noms complets fournis par le test
function runtime(dir, sandbox, stubs = {}) {
  const G = sandbox._global, missing = new Set();
  const H = {
    $g: (o, k) => (o === undefined || o === null ? undefined : o[k]),
    $s: (o, k, v) => { if (o !== undefined && o !== null) o[k] = v; return v; },
    $u: (o, k, by, prefix) => { if (o == null) return undefined; const old = Number(o[k]); o[k] = old + by; return prefix ? old + by : old; },
    $c: (o, k, a) => { const f = H.$g(o, k); return typeof f == "function" ? f.apply(o, a) : void missing.add(String(k)); },
    $f: (f, a) => (typeof f == "function" ? f.apply(undefined, a) : undefined),
    $n: (f, a) => (typeof f == "function" ? Reflect.construct(f, a) : {}),
    $d: (o, k) => (o == null ? false : delete o[k]),
    $i: (o, f) => typeof f == "function" && o instanceof f,
  };
  Object.assign(sandbox, H);
  vm.createContext(sandbox);
  const eva = (code, name) => vm.runInContext(code, sandbox, { filename: name });
  const classes = {};
  const pack = (prefix) => new Proxy({}, { get(t, k) {
    if (typeof k != "string" || k in t) return t[k];
    const full = prefix + k;
    if (full in stubs) return (t[k] = stubs[full]);
    if (fs.existsSync(path.join(dir, full.replace(/\./g, "/") + ".as"))) return (t[k] = load(full));
    if (fs.existsSync(path.join(dir, full.replace(/\./g, "/")))) return (t[k] = pack(full + "."));
    return undefined;
  } });
  function load(full) {
    if (classes[full]) return classes[full];
    const s = fs.readFileSync(path.join(dir, full.replace(/\./g, "/") + ".as"), "utf8").replace(/^﻿/, "");
    const head = s.match(/class\s+([\w.]+)(?:\s+extends\s+([\w.]+))?[^{]*\{/);
    const parent = head[2] && head[2] != "Object" ? eva(head[2].includes(".") ? head[2] : `_global.${head[2]}`, full) : undefined;
    const C = function (...a) { return C.$ctor ? C.$ctor.apply(this, a) : parent && parent.apply(this, a); };
    C.prototype = Object.create(parent ? parent.prototype : Object.prototype, { constructor: { value: C, writable: true, configurable: true } });
    if (parent) Object.setPrototypeOf(C, parent);
    classes[full] = C;
    C.$super = parent ? parent.prototype : {};
    C.$superCtor = parent || function () {};
    const short = full.split(".").pop(), wrap = (code) => eva(`(function($C,$S,$P){with($C){return (${code})}})`, full)(C, C.$super, C.$superCtor);
    const define = (target, name, value) => Object.defineProperty(target, name, { value, writable: true, configurable: true, enumerable: false });
    const inits = [];  // valeurs des variables : après les méthodes, comme AS2
    let i = head.index + head[0].length;
    const member = /\s*(static\s+)?(?:var\s+(\w+)(\s*=\s*)?|function\s+(?:(get|set)\s+(?=\w+\s*\())?(\w+)\s*\(([^)]*)\)\s*(?=\{))/y;
    for (;;) {
      member.lastIndex = i; const m = member.exec(s); if (!m) break; i = member.lastIndex;
      const target = m[1] ? C : C.prototype;
      if (m[2]) {
        const end = s.indexOf(";", i);
        const name = m[2], code = s.slice(i, end);
        if (m[3]) inits.push(() => define(target, name, wrap(tolerant(`(${code})`))));
        i = end + 1; continue;
      }
      const end = block(s, i);
      const params = m[6].split(",").map((x) => x.trim().replace(/:.*/, "")).filter((x) => x && x != "Void").join(",");
      const body = s.slice(i, end).replace(/\bsuper\s*\(\s*\)/g, "$P.call(this)").replace(/\bsuper\s*\(/g, "$P.call(this,")
        .replace(/\bsuper\.(\w+)\s*\(\s*\)/g, "$S.$1.call(this)").replace(/\bsuper\.(\w+)\s*\(/g, "$S.$1.call(this,").replace(/\bsuper\b/g, "$S");
      i = end;
      let fn;
      try { fn = wrap(tolerant(`(function (${params}) ${body})`)); }
      catch (e) { if (!(e instanceof SyntaxError)) throw e; missing.add(`${full}#${m[5]} (non décompilée)`); continue; }
      if (m[4]) {
        const old = Object.getOwnPropertyDescriptor(target, m[5]) || {};
        Object.defineProperty(target, m[5], { configurable: true, enumerable: false, get: old.get, set: old.set, [m[4]]: fn });
      } else if (m[5] == short && !m[1]) C.$ctor = fn;
      else define(target, m[5], fn);
    }
    inits.forEach((init) => init());
    return C;
  }
  for (const name of ["ank", "dofus", "mx"]) sandbox[name] = G[name] = pack(name + ".");
  return { load, missing, run: (file) => eva(tolerant(fs.readFileSync(file, "utf8")), file) };
}
module.exports = { runtime, tolerant };
