// @flag MOD_FRUITS
// Fruits d'Écho (La Deuxième Flotte, 5/12). Le serveur (FruitService) envoie le fruit mangé comme un objet
// de la case 20 de l'inventaire (FruitBuffEntry, jamais stocké) : le client l'affiche alors dans la barre
// des bonbons en haut de l'écran (dofus.graphics.gapi.ui.Buff, cases 20 à LAST_CONTAINER), et un clic
// ouvre ses effets (BuffInfos). Ce mod ajoute :
//  1. le texte de l'effet 700 (« élément des sorts »), absent du client : « Tous vos sorts frappent en #4 »,
//     #4 = texte de l'effet envoyé par le serveur (Feu, Eau, Terre, Air, Neutre) ;
//  2. l'élément du fruit dans le grimoire et les infobulles de sorts : Spell#getSpellLevelText(0 | 1)
//     (effets normaux / critiques, lus par effectsNormalHit, descriptionNormalHit, elements…) renvoie une
//     copie où les dégâts (96-100) et vols de vie (91-95) prennent l'élément du fruit, comme le serveur
//     (EffectsHandler#attackEffectId : sorts seulement, les armes gardent leur élément).
_global.LDDF.register("fruits", function(loader)
{
   var L = _global.LDDF;
   var T = _global.dofus.utils.DofusTranslator.prototype;
   var S = _global.dofus.datacenter.Spell.prototype;
   L.fruitOrig = {ET: T.getEffectText, SLT: S.getSpellLevelText};
   L.fruitEffect700 = {d: "Tous vos sorts frappent en #4", c: 0, o: "", t: true};
   T.getEffectText = function(id)
   {
      if (Number(id) == 700)
      {
         return _global.LDDF.fruitEffect700;
      }
      return _global.LDDF.fruitOrig.ET.apply(this, arguments);
   };
   // Effet de dégâts (96 à 100) de l'élément du fruit mangé, 0 sans fruit élémentaire
   L.fruitDamage = function()
   {
      var inv = _global.API.datacenter.Player.Inventory;
      if (inv == undefined)
      {
         return 0;
      }
      for (var i = 0; i < inv.length; i++)
      {
         var it = inv[i];
         if (it != undefined && it.position == 20)
         {
            var e = it._aEffects;
            for (var j = 0; j < e.length; j++)
            {
               if (Number(e[j][0]) == 700)
               {
                  return Number(e[j][1]);
               }
            }
         }
      }
      return 0;
   };
   L.fruitRemap = function(a, dmg)
   {
      var out = new Array();
      for (var i = 0; i < a.length; i++)
      {
         var e = a[i];
         var t = Number(e[0]);
         if (t >= 91 && t <= 100)
         {
            var c = new Array();
            for (var j = 0; j < e.length; j++)
            {
               c.push(e[j]);
            }
            c[0] = t <= 95 ? dmg - 5 : dmg;
            out.push(c);
         }
         else
         {
            out.push(e);
         }
      }
      return out;
   };
   S.getSpellLevelText = function(field, level)
   {
      var r = _global.LDDF.fruitOrig.SLT.apply(this, arguments);
      if ((field == 0 || field == 1) && r != undefined && r.length > 0)
      {
         var dmg = _global.LDDF.fruitDamage();
         if (dmg >= 96 && dmg <= 100)
         {
            return _global.LDDF.fruitRemap(r, dmg);
         }
      }
      return r;
   };
   // Barre de sorts : le client ne la redessine pas quand l'inventaire change ; la teinte des icônes (65-spell-tint.as) suit l'élément du fruit
   var M = _global.dofus.graphics.gapi.controls.MouseShortcuts.prototype;
   L.fruitOrig.MC = M.modelChanged;
   M.modelChanged = function()
   {
      _global.LDDF.fruitOrig.MC.apply(this, arguments);
      var dmg = _global.LDDF.fruitDamage();
      if (dmg != this._nLddfFruit && this._sCurrentTab == "Spells")
      {
         this.updateSpells();
      }
      this._nLddfFruit = dmg;
   };
});
