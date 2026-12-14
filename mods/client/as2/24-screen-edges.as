// @flag MOD_SCREEN_EDGES
// Noms au survol, icônes d'effets et chiffres de dégâts gardés dans la zone visible de la carte.
// Le client a déjà un recalage (OverHead#setPosition), mais il compare des coordonnées de la fenêtre à celles de la
// carte : avec l'écran large (_root décalé et agrandi) le test n'est jamais vrai. Les chiffres (Points) n'en ont aucun :
// ils montent de SPRITE_POINTS_OFFSET à partir de 50 px au-dessus des pieds, donc hors de l'écran en haut de la carte.
_global.LDDF.register("screen-edges", function(loader)
{
   var E = new Object();
   _global.LDDF.edges = E;
   // Zone visible dans le repère des clips OverHead / Points : écran ∩ masque de la carte (Container#applyMask)
   E.view = function(g)
   {
      var C = _global.ank.battlefield.Constants;
      var c = g.container;
      var z = c._xscale / 100;
      var map = g.datacenter.Map;
      return {xMin:Math.max(0, -c._x / z), yMin:Math.max(0, -c._y / z), xMax:Math.min((map.width - 1) * C.CELL_WIDTH, (g.screenWidth - c._x) / z), yMax:Math.min((map.height - 1) * C.CELL_HEIGHT, (g.screenHeight - c._y) / z)};
   };
   // Décalage à ajouter à [a, b] pour tenir dans [min, max] (le début gagne si l'élément est trop grand)
   E.shift = function(a, b, min, max)
   {
      return Math.max(min - a, Math.min(0, max - b));
   };
   // Les icônes d'effets se chargent après la pose : largeur annoncée d'avance (sans elle, largeur totale = NaN)
   _global.dofus.graphics.battlefield.EffectsOverHead.prototype.addProperty("width", function()
   {
      var n = 0;
      var k;
      for (k in this._aEffectsQty)
      {
         n++;
      }
      return n * 20;
   }, null);
   var O = _global.ank.battlefield.mc.OverHead.prototype;
   E.origSetPosition = O.setPosition;
   O.setPosition = function(nItemsHeight, nMaxWidth)
   {
      var E = _global.LDDF.edges;
      var r = E.origSetPosition.apply(this, arguments);
      this._x = this._mcSprite._x;
      var b = this._mcItems.getBounds(this._parent);
      if (b.xMax < b.xMin || b.xMin > 100000)
      {
         return r;
      }
      var half = nMaxWidth * this._xscale / 200;
      var v = E.view(this._mcBattlefield);
      this._x += E.shift(Math.min(b.xMin, this._x - half), Math.max(b.xMax, this._x + half), v.xMin, v.xMax);
      this._y += E.shift(b.yMin, b.yMax, v.yMin, v.yMax);
      return r;
   };
   var P = _global.ank.battlefield.PointsHandler.prototype;
   E.origAddPoints = P.addPoints;
   P.addPoints = function(sID, nX, nY, sValue, nColor)
   {
      var E = _global.LDDF.edges;
      var v = E.view(this._mcBattlefield);
      // Haut de course = nY - OFFSET, moins la demi-hauteur du texte
      nY = Math.max(nY, v.yMin + _global.ank.battlefield.Constants.SPRITE_POINTS_OFFSET + 14);
      var r = E.origAddPoints.apply(this, [sID, nX, nY, sValue, nColor]);
      var list = this._oList[sID];
      var p = list[list.length - 1];
      var half = p._tf._width / 2;
      p._x += E.shift(nX - half, nX + half, v.xMin, v.xMax);
      return r;
   };
});
