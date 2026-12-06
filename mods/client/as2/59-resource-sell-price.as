// @flag MOD_RESOURCE_SELL_PRICE
// Prix de revente des ressources aux PNJ marchands (La Deuxième Flotte : prix plein, serveur
// economy.npc.resourceSellPriceMultiplier = RESOURCE_SELL_RATE de flavors/<jeu>/flavor.env).
// Le client calcule le prix affiché de la vente : objet.price = p (langue) x priceMultiplicator, posé à
// SELL_PRICE_MULTIPLICATOR (0,1) pour TOUT objet d'inventaire par CharactersManager#getItemObjectFromData.
// Ce mod met RESOURCE_SELL_PRICE_RATE aux objets de super-type 9 (ressources) : le prix affiché = le gain réel.
_global.LDDF.register("resource-sell-price", function(loader)
{
   var L = _global.LDDF;
   L.resourceSellRate = L.cfgNumber("RESOURCE_SELL_PRICE_RATE", 1, 0, 100);
   var CM = _global.dofus.managers.CharactersManager.prototype;
   L.origGetItemObjectFromData = CM.getItemObjectFromData;
   CM.getItemObjectFromData = function()
   {
      var it = _global.LDDF.origGetItemObjectFromData.apply(this, arguments);
      if (it != undefined && it.superType == 9)
      {
         it.priceMultiplicator = _global.LDDF.resourceSellRate;
      }
      return it;
   };
});
