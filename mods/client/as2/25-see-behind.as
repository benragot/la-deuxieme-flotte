// @flag MOD_SEE_BEHIND
// Personnage ou monstre caché par un décor : affiché en transparence par-dessus, seulement tant qu'il est caché.
// C'est l'effet natif de l'option « Transparence » (Battlefield#setSpriteGhostView : profondeur + MAX_DEPTH_IN_MAP et
// opacité GHOSTVIEW_SPRITE_ALPHA), appliqué sprite par sprite. Option native cochée -> elle garde la main.
// « Caché » : 12 points du corps comparés aux tuiles Object2 « cell<n> » placées devant ; les pixels transparents des
// tuiles (souvent des bitmaps) ne comptent pas : chaque tuile utile est dessinée une fois au 1/4 pour lire son opacité.
// shortcut: les objets « cellExt<n> » (clips externes) ne comptent pas comme décor, à ajouter si l'un d'eux gêne en jeu.
_global.LDDF.register("see-behind", function(loader)
{
   var G = new Object();
   _global.LDDF.ghost = G;
   G.scale = 0.25;
   G.next = 0;
   G.tiles = undefined;

   G.clearTiles = function()
   {
      var i = 0;
      while (i < this.tiles.length)
      {
         this.tiles[i].bmp.dispose();
         i++;
      }
      this.tiles = undefined;
      this.version = getTimer();
   };
   // Tuiles assez hautes pour cacher quelqu'un, dans le repère d'Object2
   G.readTiles = function(g)
   {
      this.tiles = new Array();
      var layer = g.container.ExternalContainer.Object2;
      var cells = g.mapHandler.getCellsData();
      var i = 0;
      while (i < cells.length)
      {
         var mc = cells[i].mcObject2;
         if (mc != undefined)
         {
            var b = mc.getBounds(layer);
            if (b.yMax - b.yMin > 25 && b.xMax - b.xMin > 8)
            {
               this.tiles.push({num:i, mc:mc, b:b});
            }
         }
         i++;
      }
   };
   // Tuile opaque au point (x, y) d'Object2 ?
   G.covers = function(t, x, y)
   {
      if (x < t.b.xMin || x > t.b.xMax || y < t.b.yMin || y > t.b.yMax)
      {
         return false;
      }
      if (t.bmp == undefined)
      {
         t.l = t.mc.getBounds(t.mc);
         t.bmp = new _global.flash.display.BitmapData(Math.max(1, Math.min(2000, Math.ceil((t.l.xMax - t.l.xMin) * this.scale))), Math.max(1, Math.min(2000, Math.ceil((t.l.yMax - t.l.yMin) * this.scale))), true, 0);
         t.bmp.draw(t.mc, new _global.flash.geom.Matrix(this.scale, 0, 0, this.scale, -t.l.xMin * this.scale, -t.l.yMin * this.scale));
      }
      var lx = (x - t.mc._x) * 100 / t.mc._xscale - t.l.xMin;
      var ly = (y - t.mc._y) * 100 / t.mc._yscale - t.l.yMin;
      return (t.bmp.getPixel32(Math.floor(lx * this.scale), Math.floor(ly * this.scale)) >>> 24) > 100;
   };
   // Nombre de points du corps cachés (0 à 12)
   G.hiddenPoints = function(g, mc, d)
   {
      var b = mc._mcGfx.getBounds(mc._parent);
      var h = Math.max(20, Math.min(90, mc._y - b.yMin));
      var w = Math.max(6, Math.min(24, (b.xMax - b.xMin) / 3));
      var front = new Array();
      var i = this.tiles.length - 1;
      while (i >= 0 && this.tiles[i].num > d.cellNum)   // triées par case : seulement celles de devant
      {
         var t = this.tiles[i];
         if (t.mc._visible && t.b.xMax > mc._x - w && t.b.xMin < mc._x + w && t.b.yMax > mc._y - h && t.b.yMin < mc._y)
         {
            front.push(t);
         }
         i--;
      }
      var n = 0;
      var p = 0;
      while (front.length > 0 && p < 12)
      {
         var x = mc._x + (p % 3 - 1) * w / 2;
         var y = mc._y - h * (0.15 + 0.22 * Math.floor(p / 3));
         i = 0;
         while (i < front.length)
         {
            if (this.covers(front[i], x, y))
            {
               n++;
               break;
            }
            i++;
         }
         p++;
      }
      return n;
   };
   G.toggle = function(mc, hide)
   {
      if (hide)
      {
         mc._lddfAlpha = mc._mcGfx._alpha;
         mc._lddfGhost = true;
      }
      else
      {
         mc._lddfGhost = false;
         mc.setAlpha(mc._lddfAlpha);
      }
      mc.setDepth();
   };
   G.releaseAll = function()
   {
      var items = _global.API.datacenter.Sprites.getItems();
      var k;
      for (k in items)
      {
         if (items[k].mc._lddfGhost)
         {
            this.toggle(items[k].mc, false);
         }
      }
   };
   // Un passage toutes les 50 ms, 4 personnages au plus par image : sur une carte pleine de monde le calcul s'étale
   // au lieu de faire perdre des images.
   G.waiting = new Array();
   G.update = function()
   {
      var now = getTimer();
      var g = _global.API.gfx;
      if (g.bGhostView || !g._bMapBuild)
      {
         this.waiting = new Array();
         return undefined;
      }
      if (this.waiting.length == 0)
      {
         if (now < this.next)
         {
            return undefined;
         }
         this.next = now + 50;
         if (this.tiles == undefined)
         {
            this.readTiles(g);
         }
         var items = _global.API.datacenter.Sprites.getItems();
         for (var k in items)
         {
            this.waiting.push(items[k]);
         }
      }
      var left = 4;
      while (left > 0 && this.waiting.length > 0)
      {
         if (this.check(g, this.waiting.pop(), now))
         {
            left--;
         }
      }
   };
   // Renvoie vrai si le calcul a été fait (immobile sur une carte inchangée : 1 fois par seconde, tuiles masquées ou sprite chargé après coup)
   G.check = function(g, d, now)
   {
      var mc = d.mc;
      if (mc._mcGfx == undefined || !d.allowGhostMode || !d.isVisible)
      {
         return false;
      }
      var alpha = _global.ank.battlefield.Constants.GHOSTVIEW_SPRITE_ALPHA;
      // Sprite redessiné (monture, équipement) : son opacité est revenue à 100
      if (mc._lddfGhost && mc._mcGfx._alpha > alpha)
      {
         mc.setAlpha(alpha);
      }
      if (mc._x == mc._lddfX && mc._y == mc._lddfY && mc._lddfV == this.version && now < mc._lddfT)
      {
         return false;
      }
      mc._lddfX = mc._x;
      mc._lddfY = mc._y;
      mc._lddfV = this.version;
      mc._lddfT = now + 1000;
      var n = this.hiddenPoints(g, mc, d);
      // Entrée à 3 points, sortie à 1 : pas de clignotement au bord d'un décor
      if (mc._lddfGhost ? n <= 1 : n >= 3)
      {
         this.toggle(mc, !mc._lddfGhost);
         if (mc._lddfGhost && mc._mcGfx._alpha > alpha)
         {
            mc.setAlpha(alpha);
         }
      }
      return true;
   };

   var S = _global.ank.battlefield.mc.Sprite.prototype;
   G.origSetDepth = S.setDepth;
   S.setDepth = function(nCellNum)
   {
      var r = _global.LDDF.ghost.origSetDepth.apply(this, arguments);
      var g = this._mcBattlefield;
      if (this._lddfGhost && !g.bGhostView)
      {
         this.swapDepths(_global.ank.battlefield.utils.SpriteDepthFinder.getFreeDepthOnCell(g.mapHandler, this._oSprites, nCellNum == undefined ? this._oData.cellNum : nCellNum, true));
      }
      return r;
   };
   // Option native : repartir de sprites opaques, sinon elle mémorise 60 % comme opacité normale
   var H = _global.ank.battlefield.SpriteHandler.prototype;
   G.origGhostView = H.setSpriteGhostView;
   H.setSpriteGhostView = function(bool)
   {
      _global.LDDF.ghost.releaseAll();
      return _global.LDDF.ghost.origGhostView.apply(this, arguments);
   };
   // Carte chargée ou case modifiée (porte, ressource récoltée) : tuiles relues
   var M = _global.ank.battlefield.MapHandler.prototype;
   G.origBuild = M.build;
   M.build = function()
   {
      _global.LDDF.ghost.clearTiles();
      return _global.LDDF.ghost.origBuild.apply(this, arguments);
   };
   _global.LDDF.addTicker("see-behind", function()
   {
      _global.LDDF.ghost.update();
   });
});
