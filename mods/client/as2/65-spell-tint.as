// @flag MOD_SPELL_TINT
// Icônes de sorts teintées selon ce que fait le sort (barre de sorts, grimoire, fiches de sort, création de personnage) :
//   Eau bleuté, Air vert, Feu rouge orangé, Terre ocre, Neutre inchangé, sort sans dégâts (boost, soin, invocation,
//   état, retrait de PA/PM…) jaune, sort de placement sans dégâts (téléporte, pousse, attire, échange) inchangé.
// Règle : effets normaux du niveau 1, dans l'ordre ; le premier effet de dégâts ou de vol de vie Eau/Terre/Air/Feu
// donne la teinte (sort mixte = son premier élément non neutre). Seulement du Neutre : inchangé. Aucun dégât : jaune.
// Piège (effet 400) ou glyphe (401) : effets du sort posé (paramètre 1), un seul niveau.
// L'élément d'un effet est celui des données de langue du client (EF[id].e : 85-88, 91-95, 96-100), plus 672 et 82 = Neutre, 131 = Feu.
// Toutes les icônes de sorts passent par ank.gapi.controls.Loader#contentPath (Container compris) : on teinte le Loader,
// parent de l'image ; les transformations natives (sort grisé ou rouge en combat) sont posées sur l'image elle-même
// et se cumulent. Multiplicateurs seuls (pas de décalage) : un sort grisé reste aussi sombre qu'avant.
_global.LDDF.register("spell-tint", function(loader)
{
   var L = _global.LDDF;
   var P = _global.ank.gapi.controls.Loader.prototype;
   L.tintOrigSetPath = P.__set__contentPath;
   // multiplicateurs rouge, vert, bleu
   L.tintColors = {W:[0.7, 0.9, 1.35], A:[0.72, 1.2, 0.68], F:[1.35, 0.7, 0.58], E:[1.1, 0.8, 0.48], S:[1.3, 1.2, 0.55]};
   L.tintElement = function(id, depth)
   {
      var fx = new _global.dofus.datacenter.Spell(id, 1).getSpellLevelText(0);
      if (fx == undefined)
      {
         return "N";
      }
      var res = "S";
      for (var i = 0; i < fx.length; i++)
      {
         var t = Number(fx[i][0]);
         var e = null;
         if ((t == 400 || t == 401) && depth == 0)
         {
            e = this.tintElement(Number(fx[i][1]), 1);
         }
         else if (t == 672 || t == 82)
         {
            e = "N"; // Punition (dégâts selon la vie) et vol de vie fixe : neutres, sans élément dans la langue
         }
         else if (t == 131)
         {
            e = "F"; // poison par PA utilisé : dégâts Feu (DamageOnActionPointUseHandler), sans élément dans la langue
         }
         else if (t == 89)
         {
            e = null; // % des PDV du lanceur : dans les sorts de classe, le prix payé par le lanceur, pas une frappe
         }
         else if (t == 4 || t == 5 || t == 6 || t == 8 || t == 783 || t == 784)
         {
            e = "N"; // placement (téléporte, recule, attire, échange, pousse, retour) : icône d'origine, pas jaune
         }
         else
         {
            e = _global.API.lang.getEffectText(t).e;
         }
         if (e == "W" || e == "E" || e == "F" || e == "A")
         {
            return e;
         }
         if (e == "N")
         {
            res = "N";
         }
      }
      return res;
   };
   L.tintApply = function(mc, path)
   {
      var pre = _global.dofus.Constants.SPELLS_ICONS_PATH;
      var c = null;
      if (typeof path == "string" && pre != undefined && path.indexOf(pre) == 0)
      {
         c = this.tintColors[this.tintElement(parseInt(path.substr(pre.length)), 0)];
      }
      if (c == null && !mc._bLddfTint)
      {
         return undefined; // jamais teinté : on ne touche pas à une transformation posée par le client
      }
      mc._bLddfTint = c != null;
      if (c == null)
      {
         c = [1, 1, 1];
      }
      var t = mc.transform.colorTransform;
      t.redMultiplier = c[0];
      t.greenMultiplier = c[1];
      t.blueMultiplier = c[2];
      mc.transform.colorTransform = t;
   };
   L.tintSetPath = function(path)
   {
      var r = _global.LDDF.tintOrigSetPath.call(this, path);
      try
      {
         _global.LDDF.tintApply(this, path);
      }
      catch (e)
      {
      }
      return r;
   };
   P.addProperty("contentPath", P.__get__contentPath, L.tintSetPath);
});
