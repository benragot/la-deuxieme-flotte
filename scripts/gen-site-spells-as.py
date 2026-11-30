#!/usr/bin/env python3
"""Génère `mods/client/as2/60-site-spells.as` : les niveaux de sorts de `data/solomonk/*-spells.json` en littéraux AS2.

Le client 1.29.1 lit ses propres sorts (info-bulles, portée, PA) dans `spells_fr_*.swf`, pas sur le serveur :
le mod `MOD_SITE_SPELLS` remplace donc, au runtime, les niveaux l1..l6 des sorts du site (même format de 20 champs).
À relancer après `scripts/solomonk_spells.py`, puis `make patch-client`. Usage : python3 -I scripts/gen-site-spells-as.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import convert_starloco as c  # noqa: E402

OUT = c.ROOT / "mods" / "client" / "as2" / "60-site-spells.as"


def lit(v):
    if v is None:
        return "null"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, str):
        return '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return "[" + ", ".join(lit(x) for x in v) + "]"


def main():
    spells = c.load_site_spells_raw()
    lines = [
        "// @flag MOD_SITE_SPELLS",
        "// GÉNÉRÉ par scripts/gen-site-spells-as.py depuis data/solomonk/*-spells.json : ne pas modifier à la main.",
        "// Remplace au runtime les niveaux l1..l6 des sorts du site dans `api.lang.getSpellText(id)` (le client",
        "// lit ses sorts dans spells_fr_*.swf) : info-bulles, PA, portée, zones, effets = valeurs de solomonk.fr.",
        "_global.LDDF.siteSpells = new Object();",
    ]
    lines.append("_global.LDDF.siteSpellTexts = new Object();")
    for sid in sorted(spells):
        levels = spells[sid]["levels"]
        lines.append(f'_global.LDDF.siteSpells["{sid}"] = [' + ", ".join(lit(lv) for lv in levels) + "];")
        # nom et description du site (ex. 164 « Flèche Chercheuse » 1.29.1 -> « Flèche Empoisonnée »)
        lines.append(f'_global.LDDF.siteSpellTexts["{sid}"] = [{lit(spells[sid]["name"])}, {lit(spells[sid]["description"])}];')
    lines += [
        '_global.LDDF.register("site-spells", function(loader)',
        "{",
        "   var T = _global.dofus.utils.DofusTranslator.prototype;",
        "   _global.LDDF.origGetSpellText = T.getSpellText;",
        "   T.getSpellText = function(id)",
        "   {",
        "      var L = _global.LDDF;",
        "      var o = L.origGetSpellText.apply(this, arguments);",
        "      var d = L.siteSpells[String(id)];",
        "      if (o != undefined && d != undefined)",
        "      {",
        "         var i = 0;",
        "         while (i < d.length)",
        '            o["l" + (i + 1)] = d[i++];',
        "         var t = L.siteSpellTexts[String(id)];",
        "         if (t != undefined)",
        "         {",
        "            o.n = t[0];",
        "            if (t[1] != undefined && t[1] != \"\")",
        "            {",
        "               o.d = t[1];",
        "            }",
        "         }",
        "      }",
        "      return o;",
        "   };",
        "});",
    ]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(spells)} sorts -> {OUT.relative_to(c.ROOT)}")


if __name__ == "__main__":
    main()
