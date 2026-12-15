// @flag MOD_ITEM_RANGES
// Fenêtre d'objet, onglet « Effets » (dofus.graphics.gapi.controls.ItemViewer#updateCurrentTabInformations) :
// le client n'y montre que les effets tirés de l'exemplaire, et rien pour un objet vu sans exemplaire
// (butin, recette). Le client ne connaît pas les plages des modèles. Elles viennent du champ « lr » des données de
// langue ([[effet, min, max], …], max 0 = valeur fixe ; objets propres à un jeu, scripts/build_flavor.py), sinon de
// 58-item-ranges-data-NN.as (objets Dofus d'origine, tous les jeux ; scripts/gen-item-ranges-as.py).
// L'onglet affiche chaque effet du modèle :
//  - article d'une boutique (le serveur envoie le modèle, déjà « +11 à 35 Intelligence ») : ligne native ;
//  - exemplaire : « +26 Intelligence (11 à 35) » (valeur tirée, puis plage possible) ;
//  - sans exemplaire : « +11 à 35 Intelligence » (texte natif de l'effet avec deux paramètres) ;
//  - valeur fixe d'un équipement : « +27 en agilité (fixe) », sauf si l'exemplaire s'écarte du modèle (objet amélioré) ;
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
   L.irRanges = function(id)
   {
      var t = _global.API.lang.getItemUnicText(id);
      if (t == undefined || t.lr != undefined)
      {
         return t.lr;
      }
      var data = _global.LDDF.irData;
      var key = "|" + id + ":";
      for (var i = 0; i < data.length; i++)
      {
         var p = data[i].indexOf(key);
         if (p >= 0)
         {
            p += key.length;
            var rows = data[i].substring(p, data[i].indexOf("|", p)).split(";");
            for (var j = 0; j < rows.length; j++)
            {
               var f = rows[j].split(",");
               rows[j] = [Number(f[0]), Number(f[1]), f[2] == undefined ? 0 : Number(f[2])];
            }
            return rows;
         }
      }
      return undefined;
   };
   L.irApply = function(v)
   {
      var item = v._oItem;
      var lr = _global.LDDF.irRanges(item.unicID);
      if (lr == undefined || lr.length == 0)
      {
         return undefined;
      }
      var E = _global.dofus.datacenter.Effect;
      var have = item.effects;
      if (have == undefined)
      {
         have = new Array();
      }
      var st = item.superType;
      var equipment = (st >= 1 && st <= 5) || st == 7 || (st >= 10 && st <= 13);
      var used = new Array();
      var out = new _global.ank.utils.ExtendedArray();
      for (var i = 0; i < lr.length; i++)
      {
         var r = lr[i];
         // null, pas undefined : ffdec compile « var x = undefined » en DefineLocal2, qui garde la valeur du tour précédent
         var found = null;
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
         // Potion de forgemagie élémentaire : la ligne neutre du modèle est devenue une ligne d'un autre élément
         for (var j = 0; found == undefined && weaponLine && j < have.length; j++)
         {
            if (used[j] != true && ((have[j].type >= 91 && have[j].type <= 101) || have[j].type == 108))
            {
               found = have[j];
               used[j] = true;
            }
         }
         var nativeLine = found != undefined && (weaponLine || found.param2 > found.param1);
         if (r[2] > r[1] && !nativeLine)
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
            if (equipment && !weaponLine && r[2] <= r[1] && r[1] > 0 && base.param1 == r[1] && String(d).length > 0)
            {
               d += " (fixe)";
            }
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
