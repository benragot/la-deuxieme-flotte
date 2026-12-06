// @flag MOD_SHOP_KEYS
// Boutique d'un PNJ marchand (dofus.graphics.gapi.ui.NpcShop, instance « NpcShop ») : Entrée = bouton « Vendre »
// quand un objet de l'inventaire est sélectionné (le bouton est alors visible : NpcShop#setSellMode).
// Même chemin que le clic (NpcShop#click sur _btnSell) : quantité demandée pour une pile, vente directe sinon ;
// dans la fenêtre de quantité, Entrée garde son rôle natif (champ texte avec le focus : touche non reçue ici).
// Aucun achat au clavier. Sans boutique ouverte, Entrée garde son rôle natif (ouverture du chat).
_global.LDDF.register("shop-keys", function(loader)
{
   var L = _global.LDDF;
   L.shopSell = function(code, bound)
   {
      var ui = _global.API.ui.getUIComponent("NpcShop");
      if (ui == undefined || ui._oSelectedItem == undefined || ui._btnSell == undefined || ui._btnSell._visible != true)
      {
         return false;
      }
      ui.click({target: ui._btnSell});
      return true;
   };
   L.addKey(L.cfgNumber("KEY_SHOP_SELL", 13, 0, 255), "shop-sell", L.shopSell);
});
