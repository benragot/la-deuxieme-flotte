// @flag MOD_POUTCH_200
// Poutch Ingball niveau 200 des Kanojedos (serveur : mods/sql/040-poutch-200.sql) : les données du client s'arrêtent
// au grade 5 (niveau 100) ; sans le grade 6, niveau et résistances seraient « undefined » en combat.
_global.LDDF.register("poutch-200", function(loader)
{
   var T = _global.dofus.utils.DofusTranslator.prototype;
   _global.LDDF.p2M = T.getMonstersText;
   T.getMonstersText = function(id)
   {
      var o = _global.LDDF.p2M.apply(this, arguments);
      if (Number(id) == 494 && o != undefined)
      {
         o.g6 = {l: 200, r: [0, 0, 0, 0, 0, 0, 0]};
      }
      return o;
   };
});
