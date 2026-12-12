// @flag MOD_SHOP_SORT
// Boutique d'un PNJ marchand (dofus.graphics.gapi.ui.NpcShop) : articles rangés par niveau croissant, puis par
// numéro d'objet. Le serveur les envoie sans ordre (NpcStore : HashMap) et le client les affiche tels quels.
// La liste du marchand (_livInventory2) applique son tri courant (_sCurrentSort) à chaque mise à jour
// (InventoryViewer#updateData, aussi au changement d'onglet ou de type) : on le pose avant ses données.
// Le menu « + » de la liste permet toujours un autre tri ; l'inventaire du joueur n'est pas touché.
_global.LDDF.register("shop-sort", function(loader)
{
   var L = _global.LDDF;
   var S = _global.dofus.graphics.gapi.ui.NpcShop.prototype;
   var V = _global.dofus.graphics.gapi.controls.InventoryViewer.prototype;
   L.shopSortOrigModel = S.modelChanged;
   L.shopSortOrigSort = V.sortInventory;
   S.modelChanged = function()
   {
      if (this._livInventory2._sCurrentSort == undefined)
      {
         this._livInventory2._sCurrentSort = "_itemLevel";
         this._livInventory2.lddfShop = true;
      }
      return _global.LDDF.shopSortOrigModel.apply(this, arguments);
   };
   V.sortInventory = function(sField)
   {
      if (this.lddfShop == true && sField == "_itemLevel")
      {
         // Même niveau : numéro d'objet (ordre stable d'une ouverture à l'autre)
         this._oDataViewer.dataProvider.sortOn(["_itemLevel", "_nUnicID"], Array.NUMERIC);
         this._sCurrentSort = sField;
         this._nLastProviderLen = this._oDataViewer.dataProvider.length;
         this._nLastFilterID = this._nCurrentFilterID;
         this._oDataViewer.modelChanged();
         return undefined;
      }
      return _global.LDDF.shopSortOrigSort.apply(this, arguments);
   };
});
