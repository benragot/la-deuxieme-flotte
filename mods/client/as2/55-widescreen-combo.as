// @flag MOD_WIDESCREEN
// Listes déroulantes (ank.gapi.controls.ComboBox : filtres de l'inventaire, HDV, etc.) avec le jeu décalé.
// Code natif : calculateListSize (appelé par arrange / dataProvider, pas à l'ouverture) range dans
// _nListX/_nListY la position du coin de la liste en coordonnées GLOBALES (this.localToGlobal) ; drawList
// crée ensuite le popup _mcComboBoxPopup dans le clip _sMcListParent (défaut "_root") et le dessine à ces
// coordonnées, comme si elles étaient LOCALES à ce clip. C'est juste tant que _root est en (0,0) à l'échelle 1 ;
// avec MOD_WIDESCREEN (_root._x = colonne de gauche) la liste s'ouvrait décalée d'autant à droite, hors de la
// fenêtre / hors de la scène : impossible de choisir un filtre.
// Correctif : à chaque ouverture, recalcul de la position (le clip a pu bouger depuis arrange) puis conversion
// globale -> locale au parent réel du popup (globalToLocal : tient compte de _root._x, _xscale, etc., donc
// d'un décalage dynamique). Aucune constante : neutre si _root est en (0,0).
_global.LDDF.register("widescreen-combo", function(loader)
{
   var P = _global.ank.gapi.controls.ComboBox.prototype;
   _global.LDDF.origComboDrawList = P.drawList;
   P.drawList = function()
   {
      try
      {
         var s = String(this._sMcListParent);
         var p;
         if (s == "_parent")
         {
            p = this._parent;
         }
         else if (s == "_root")
         {
            p = _root;
         }
         else
         {
            p = eval(new _global.ank.utils.ExtendedString(s).replace("this", String(this)));
         }
         if (p == undefined)
         {
            p = this._parent;
         }
         this.calculateListSize();
         var pt = {x:this._nListX, y:this._nListY};
         p.globalToLocal(pt);
         this._nListX = pt.x;
         this._nListY = pt.y;
      }
      catch (e)
      {
         _global.LDDF.log.push("widescreen-combo: ERREUR " + e);
      }
      return _global.LDDF.origComboDrawList.apply(this, arguments);
   };
});
