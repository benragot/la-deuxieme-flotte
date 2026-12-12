// @flag MOD_SPELL_SCROLLS
// Parchemins de sort vendus par un marchand dans chaque jeu (serveur : mods/sql/010-spell-scrolls.sql) :
//  - 50043 et 50044 (Boomerang perfide, Marteau de Moon) n'existent pas dans les données du client ;
//  - 720, 728, 730 et 8087 y sont à 1 kama : le client affiche ce prix-là, pas celui du serveur ;
//  - question 4225 du « Vendeur de parchemins » (PNJ 952) : l'original propose des oublis non gérés.
// Les textes d'un jeu (70-flavor-texts.as, installé après) restent prioritaires.
_global.LDDF.register("spell-scrolls", function(loader)
{
   var L = _global.LDDF;
   var T = _global.dofus.utils.DofusTranslator.prototype;
   L.ssI = T.getItemUnicText;
   L.ssDQ = T.getDialogQuestionText;
   L.ssNew = new Object();
   L.ssNew["50043"] = {n: "Parchemin de Sort Boomerang perfide", t: 75, d: "Un parchemin roulé autour d'un vieux boomerang qui revient toujours, surtout quand on ne l'attend pas. Apprend le sort Boomerang perfide.", ep: 1, g: 3, l: 1, wd: true, fm: true, w: 1, u: true, p: 10000};
   L.ssNew["50044"] = {n: "Parchemin de Sort Marteau de Moon", t: 75, d: "Les notes de Moon sur son marteau élémentaire, tachées de noix de coco. Apprend le sort Marteau de Moon.", ep: 1, g: 3, l: 1, wd: true, fm: true, w: 1, u: true, p: 10000};
   T.getItemUnicText = function(id)
   {
      var d = _global.LDDF.ssNew[String(id)];
      if (d != undefined)
      {
         return d;
      }
      var o = _global.LDDF.ssI.apply(this, arguments);
      var n = Number(id);
      if (o != undefined && (n == 720 || n == 728 || n == 730 || n == 8087))
      {
         o.p = 10000;
      }
      return o;
   };
   T.getDialogQuestionText = function(id)
   {
      if (Number(id) == 4225)
      {
         return "Bonjour, je m'appelle Parcho. Je vends tous les parchemins de sort, et je rachète tes ressources au prix fort !";
      }
      return _global.LDDF.ssDQ.apply(this, arguments);
   };
});
