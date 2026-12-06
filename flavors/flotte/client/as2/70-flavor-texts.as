// @flag MOD_FLAVOR_TEXTS
// GÉNÉRÉ par scripts/build_flavor.py depuis flavors/<jeu>/content/*.json : ne pas modifier à la main.
// Textes et données du jeu pour le client (qui les lit d'ordinaire dans data/lang) : nouveaux monstres et
// sorts, zones renommées. Remplace la réponse de DofusTranslator#get*Text pour les identifiants listés.
if (_global.LDDF.ft == undefined) { _global.LDDF.ft = {M: new Object(), S: new Object(), SA: new Object(), A: new Object(), I: new Object(), IS: new Object(), N: new Object(), DQ: new Object(), DR: new Object(), MAP: new Object(), MIRROR: new Object(), SUA: new Object(), SAA: new Object(), QQ: new Object(), QS: new Object(), QO: new Object(), IP: new Object()}; }
_global.LDDF.register("flavor-texts", function(loader)
{
   var T = _global.dofus.utils.DofusTranslator.prototype;
   var L = _global.LDDF;
   L.ftOrig = {M: T.getMonstersText, S: T.getSpellText, SA: T.getMapSubAreaText, A: T.getMapAreaText,
      I: T.getItemUnicText, IS: T.getItemSetText, N: T.getNonPlayableCharactersText,
      DQ: T.getDialogQuestionText, DR: T.getDialogResponseText, MAP: T.getMapText, AI: T.getMapAreaInfos,
      SUA: T.getMapSuperAreaText, BUILD: _global.ank.battlefield.MapHandler.prototype.build};
   L.ftOrig.QQ = T.getQuestText;
   L.ftOrig.QS = T.getQuestStepText;
   L.ftOrig.QO = T.getQuestObjectiveText;
   // Quêtes : noms, étapes (description, récompenses) et objectifs de la fenêtre « Tes quêtes »
   T.getQuestText = function(id)
   {
      var d = _global.LDDF.ft.QQ[String(id)];
      return d != undefined ? d : _global.LDDF.ftOrig.QQ.apply(this, arguments);
   };
   T.getQuestStepText = function(id)
   {
      var d = _global.LDDF.ft.QS[String(id)];
      return d != undefined ? d : _global.LDDF.ftOrig.QS.apply(this, arguments);
   };
   T.getQuestObjectiveText = function(id)
   {
      var d = _global.LDDF.ft.QO[String(id)];
      return d != undefined ? d : _global.LDDF.ftOrig.QO.apply(this, arguments);
   };
   // Coordonnées propres à l'île (copie : l'objet d'origine est celui du cache de langue)
   T.getMapText = function(id)
   {
      var o = _global.LDDF.ftOrig.MAP.apply(this, arguments);
      var p = _global.LDDF.ft.MAP[String(id)];
      if (p == undefined) { return o; }
      var r = new Object();
      for (var k in o) { r[k] = o[k]; }
      r.x = p[0];
      r.y = p[1];
      if (p[2] != undefined) { r.sa = p[2]; }
      return r;
   };
   // Super-zone du jeu : la carte du monde charge clips/maps/<super-zone>.swf
   T.getMapAreaInfos = function(sa)
   {
      var o = _global.LDDF.ftOrig.AI.apply(this, arguments);
      var F = _global.LDDF.ft;
      if (o != undefined && F.SUPER != undefined && F.SA[String(sa)] != undefined)
      {
         o.superareaID = F.SUPER;
         o.superarea = F.SUA[String(F.SUPER)];
      }
      return o;
   };
   T.getMapSuperAreaText = function(id)
   {
      var n = _global.LDDF.ft.SUA[String(id)];
      return n != undefined ? n : _global.LDDF.ftOrig.SUA.apply(this, arguments);
   };
   // Cartes en miroir : les cases le sont déjà (fichiers de carte du jeu), l'image de fond non -> retournée
   // autour de l'axe central de la carte (cases de x = 0 à (largeur - 1) x CELL_WIDTH).
   _global.ank.battlefield.MapHandler.prototype.build = function(oMap)
   {
      var r = _global.LDDF.ftOrig.BUILD.apply(this, arguments);
      if (oMap != undefined && _global.LDDF.ft.MIRROR[String(oMap.id)] == true)
      {
         var bg = this._mcContainer.ExternalContainer.Ground.background;
         if (bg != undefined && bg._xscale > 0)
         {
            var w = (oMap.width - 1) * _global.ank.battlefield.Constants.CELL_WIDTH;
            bg._xscale = - bg._xscale;
            bg._x = w - bg._x;
         }
      }
      return r;
   };
   T.getNonPlayableCharactersText = function(id)
   {
      var d = _global.LDDF.ft.N[String(id)];
      return d != undefined ? d : _global.LDDF.ftOrig.N.apply(this, arguments);
   };
   T.getDialogQuestionText = function(id)
   {
      var d = _global.LDDF.ft.DQ[String(id)];
      return d != undefined ? d : _global.LDDF.ftOrig.DQ.apply(this, arguments);
   };
   T.getDialogResponseText = function(id)
   {
      var d = _global.LDDF.ft.DR[String(id)];
      return d != undefined ? d : _global.LDDF.ftOrig.DR.apply(this, arguments);
   };
   T.getItemUnicText = function(id)
   {
      var d = _global.LDDF.ft.I[String(id)];
      if (d != undefined) { return d; }
      var o = _global.LDDF.ftOrig.I.apply(this, arguments);
      var p = _global.LDDF.ft.IP[String(id)];
      if (p == undefined || o == undefined) { return o; }
      // Prix de boutique du jeu (IP) : copie, l'objet d'origine est celui du cache de langue
      var c = new Object();
      for (var k in o) { c[k] = o[k]; }
      c.p = p;
      return c;
   };
   T.getItemSetText = function(id)
   {
      var d = _global.LDDF.ft.IS[String(id)];
      return d != undefined ? d : _global.LDDF.ftOrig.IS.apply(this, arguments);
   };
   T.getMonstersText = function(id)
   {
      var d = _global.LDDF.ft.M[String(id)];
      return d != undefined ? d : _global.LDDF.ftOrig.M.apply(this, arguments);
   };
   T.getSpellText = function(id)
   {
      var d = _global.LDDF.ft.S[String(id)];
      return d != undefined ? d : _global.LDDF.ftOrig.S.apply(this, arguments);
   };
   T.getMapSubAreaText = function(id)
   {
      var o = _global.LDDF.ftOrig.SA.apply(this, arguments);
      var n = _global.LDDF.ft.SA[String(id)];
      if (n != undefined)
      {
         if (o == undefined) { o = new Object(); }
         o.n = n;
         var a = _global.LDDF.ft.SAA[String(id)];
         if (a != undefined) { o.a = a; }
      }
      return o;
   };
   T.getMapAreaText = function(id)
   {
      var o = _global.LDDF.ftOrig.A.apply(this, arguments);
      var n = _global.LDDF.ft.A[String(id)];
      if (n != undefined)
      {
         if (o == undefined) { o = new Object(); }
         o.n = n;
      }
      return o;
   };
});
