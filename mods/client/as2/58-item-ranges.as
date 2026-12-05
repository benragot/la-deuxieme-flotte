// @flag MOD_ITEM_RANGES
// Fenêtre d'objet, onglet « Effets » (dofus.graphics.gapi.controls.ItemViewer#updateCurrentTabInformations) :
// le client n'y montre que les effets tirés de l'exemplaire, et rien pour un objet vu sans exemplaire
// (butin, recette). Le client ne connaît pas les plages des modèles : pour les objets dont les données de
// langue portent « lr » ([[effet, min, max], …], max 0 = valeur fixe ; écrit par scripts/build_flavor.py),
// l'onglet affiche chaque effet du modèle :
//  - exemplaire : « +26 Intelligence (11 à 35) » (valeur tirée, puis plage possible) ;
//  - sans exemplaire : « +11 à 35 Intelligence » (texte natif de l'effet avec deux paramètres) ;
//  - dégâts d'une arme : ligne native (elle montre déjà la plage).
// Les effets de l'exemplaire absents du modèle (ex. élément d'un Fruit d'Écho) suivent, inchangés.
// Les lignes restent des dofus.datacenter.Effect (ItemViewerItem en lit couleur, icône d'élément…) : seule
// leur description est remplacée, par une propriété posée sur l'instance.
_global.LDDF.register("item-ranges", function(loader)
{
   var L = _global.LDDF;
   var V = _global.dofus.graphics.gapi.controls.ItemViewer.prototype;
   L.irOrig = V.updateCurrentTabInformations;
   L.irDesc = function()
   {
      return this.lddfDesc;
   };
   L.irLine = function(base, d)
   {
      var o = new _global.dofus.datacenter.Effect(base.type, base.param1, base.param2, base.param3, base.param4);
      o.lddfDesc = d;
      o.addProperty("description", _global.LDDF.irDesc, null);
      return o;
   };
   L.irApply = function(v)
   {
      var item = v._oItem;
      var t = _global.API.lang.getItemUnicText(item.unicID);
      if (t == undefined || t.lr == undefined || t.lr.length == 0)
      {
         return undefined;
      }
      var E = _global.dofus.datacenter.Effect;
      var have = item.effects;
      if (have == undefined)
      {
         have = new Array();
      }
      var used = new Array();
      var out = new _global.ank.utils.ExtendedArray();
      for (var i = 0; i < t.lr.length; i++)
      {
         var r = t.lr[i];
         var found = undefined;
         for (var j = 0; j < have.length; j++)
         {
            if (used[j] != true && have[j].type == r[0])
            {
               found = have[j];
               used[j] = true;
               break;
            }
         }
         var base;
         var d;
         // Dégâts / vols de vie / soins d'une arme (91 à 101, 108) : la ligne native montre déjà « 11 à 35 »
         var weaponLine = (r[0] >= 91 && r[0] <= 101) || r[0] == 108;
         if (r[2] > r[1] && !(weaponLine && found != undefined))
         {
            if (found != undefined)
            {
               base = found;
               d = found.description + " (" + r[1] + " à " + r[2] + ")";
            }
            else
            {
               base = new E(r[0], r[1], r[2]);
               d = base.description;
            }
         }
         else
         {
            base = found != undefined ? found : new E(r[0], r[1]);
            d = base.description;
         }
         if (d != undefined && String(d).length > 0)
         {
            out.push(_global.LDDF.irLine(base, d));
         }
      }
      for (var k = 0; k < have.length; k++)
      {
         if (used[k] != true && have[k].description.length > 0)
         {
            out.push(have[k]);
         }
      }
      v._lstInfos.dataProvider = out;
      return true;
   };
   V.updateCurrentTabInformations = function()
   {
      var res = _global.LDDF.irOrig.apply(this, arguments);
      if (this._sCurrentTab == "Effects" && this._oItem != undefined)
      {
         _global.LDDF.irApply(this);
      }
      return res;
   };
});
