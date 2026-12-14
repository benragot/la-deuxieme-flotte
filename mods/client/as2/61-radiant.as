// @flag MOD_RADIANT
// Objets rayonnants (Dofus TemporiX, 12/12) : nom doré. Le serveur marque l'exemplaire par l'effet 2000
// (RADIANT_ITEM, « 7d0 » dans les effets) et, pour un objet du classement, 2001 (INFINITY_SHIELD_RANK).
//  1. dofus.datacenter.Item#style (getter __get__style, lié par addProperty sur le prototype) renvoie
//     « Radiant » si l'exemplaire porte l'effet 2000, avant « ItemSet » et « Ethereal » ; sinon le getter
//     d'origine. Les écrans lisent ce nom + « ToolTip » / « LeftMediumBoldLabel » / « LeftSmallLabel » :
//     ItemViewer (nom), ListInventoryViewerItem(NoPrice) (inventaire en liste, coffre, échange, boutique),
//     infobulles de GridInventoryViewer, Inventory, ChooseFeed, ItemSetViewer, GameResultPlayer(PVP).
//  2. Les trois styles sont ajoutés par StylesManager.setStyle (le paquet DofusStylePackage est chargé par
//     DofusLoader, sans toucher à la classe) : or vif 0xFFC400 sur fond sombre (fenêtre d'objet, infobulles),
//     or foncé 0x9A6B00 pour l'étiquette posée sur fond clair (listes, comme ItemSetLeftSmallLabel).
//  3. getEffectText(2000) = « Objet rayonnant », getEffectText(2001) = « Rang #1 / 1000 » ; l'original
//     (éventuellement déjà enveloppé par MOD_FRUITS) est chaîné pour tous les autres effets.
//  4. ank.gapi.controls.Container#contentData (toutes les cases d'objets : inventaire, équipement porté, coffre,
//     échange, concasseur) : étoile dorée dessinée en haut à droite de l'icône, la quantité étant en haut à gauche.
//  5. dofus.datacenter.Item#criticalHitBonus (« Bonus coups critiques : +N » de la fenêtre d'objet) : x1,5 arrondi
//     au-dessus, comme CastableWeaponEffect côté serveur ; la valeur vient du modèle, pas de l'exemplaire.
// Non dorés : écran de fin de combat (le paquet GE ne porte que « modèle~quantité », donc l'objet créé n'a
// aucun effet), liens d'objet dans le chat, infobulles de l'atelier (Craft/SecureCraft/CraftViewer) et de la
// barre des bonbons (Buff), qui n'utilisent pas style.
_global.LDDF.register("radiant", function(loader)
{
   var L = _global.LDDF;
   var I = _global.dofus.datacenter.Item.prototype;
   var T = _global.dofus.utils.DofusTranslator.prototype;
   var M = _global.ank.gapi.styles.StylesManager;
   M.setStyle("RadiantToolTip", {font:"_sans", embedfonts:false, size:10, color:16761856, bold:false, italic:false, bgcolor:0, bgalpha:70});
   M.setStyle("RadiantLeftMediumBoldLabel", {labelfont:"Font2", labelembedfonts:true, labelalign:"left", labelsize:11, labelcolor:16761856, labelbold:false, labelitalic:false});
   M.setStyle("RadiantLeftSmallLabel", {labelfont:"Font1", labelembedfonts:true, labelalign:"left", labelsize:10, labelcolor:10120960, labelbold:false, labelitalic:false});
   L.radOrigStyle = I.__get__style;
   L.radOrigET = T.getEffectText;
   L.radText2000 = {d: "Objet rayonnant", c: 0, o: "", t: true};
   L.radText2001 = {d: "Rang #1 / 1000", c: 0, o: "", t: true};
   L.radIsRadiant = function(item)
   {
      var e = item._aEffects;
      for (var i = 0; i < e.length; i++)
      {
         if (Number(e[i][0]) == 2000)
         {
            return true;
         }
      }
      return false;
   };
   L.radStyle = function()
   {
      if (_global.LDDF.radIsRadiant(this))
      {
         return "Radiant";
      }
      return _global.LDDF.radOrigStyle.apply(this, arguments);
   };
   I.addProperty("style", L.radStyle, null);
   L.radOrigCritBonus = I.__get__criticalHitBonus;
   I.addProperty("criticalHitBonus", function()
   {
      var bonus = _global.LDDF.radOrigCritBonus.call(this);
      return _global.LDDF.radIsRadiant(this) && bonus > 0 ? Math.ceil(bonus * 1.5) : bonus;
   }, null);
   T.getEffectText = function(id)
   {
      var n = Number(id);
      if (n == 2000)
      {
         return _global.LDDF.radText2000;
      }
      if (n == 2001)
      {
         return _global.LDDF.radText2001;
      }
      return _global.LDDF.radOrigET.apply(this, arguments);
   };
   var C = _global.ank.gapi.controls.Container.prototype;
   L.radOrigSetContent = C.__set__contentData;
   L.radSetContent = function(item)
   {
      _global.LDDF.radOrigSetContent.call(this, item);
      // Les cases sont réutilisées (défilement, tri, filtre) : l'étoile est refaite à chaque contenu.
      this._mcLddfStar.removeMovieClip();
      if (!_global.LDDF.radIsRadiant(item))
      {
         return undefined;
      }
      var star = this.createEmptyMovieClip("_mcLddfStar", 40); // entre l'icône (20) et la surbrillance (100)
      var r = this.__width * 0.2;
      star._x = this.__width - r - 1;
      star._y = r + 1;
      star.lineStyle(1, 0x4A2F00, 100);
      star.beginFill(0xFFC400, 100);
      star.moveTo(0, -r);
      for (var i = 1; i <= 10; i++)
      {
         var d = i % 2 ? r * 0.45 : r;
         star.lineTo(d * Math.sin(i * Math.PI / 5), -d * Math.cos(i * Math.PI / 5));
      }
      star.endFill();
   };
   C.addProperty("contentData", C.__get__contentData, L.radSetContent);
});
