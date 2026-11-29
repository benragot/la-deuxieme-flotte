// @flag MOD_TACTICAL
// Mode tactique EN COMBAT : damier neutre à la place du sol, décors masqués, rien d'autre de touché.
// Calques de ank.battlefield.mc.ExternalContainer (profondeur) : InteractionCell 100 (zones de clic),
// Ground 200, Object1 300, Grid 400, Zone 500, Select 600, Pointer 700, Object2 800 (obstacles
// "cell<n>", objets interactifs "cellExt<n>", sélections "select<n>", sprites, effets).
//   - on masque (_visible) les tuiles du sol (sauf InteractionCell/Select s'ils y sont logés), tout Object1,
//     et les seules tuiles "cell<n>" d'Object2 ; les clics (InteractionCell), portées (Zone/Select),
//     sprites et effets restent intacts ;
//   - le damier est dessiné dans un clip LDDFTactical à la profondeur 250 (entre Ground et Object1),
//     avec la géométrie native des cases (cell.x/y + Constants.CELL_COORD[groundSlope], comme GridHandler).
// Un ticker vérifie à chaque frame « combat + carte construite + mode activé » : sortie de combat
// (victoire, défaite, abandon), changement ou reconstruction de carte -> restauration systématique.
_global.LDDF.register("tactical", function(loader)
{
   var L = _global.LDDF;
   var T = new Object();
   L.tactical = T;
   T.enabled = Number(_global.LDDF_CFG.TACTICAL_AUTO) == 1;
   T.applied = false;
   T.hidden = new Array();
   T.toggle = function()
   {
      this.enabled = !this.enabled;
      _global.LDDF.msg("Mode tactique " + (this.enabled ? "activé" : "désactivé") + (_global.LDDF.isFight() ? "" : " (effet en combat)"));
      this.update();
   };
   T.update = function()
   {
      var g = _global.API.gfx;
      var ext = g.container.ExternalContainer;
      if (this.applied && (ext != this.ext || ext.Object1 != this.object1 || this.layer._parent == undefined))
      {
         this.restore();
      }
      var want = this.enabled && _global.LDDF.isFight() && g.isMapBuild == true && ext != undefined;
      if (want && !this.applied)
      {
         this.apply(g, ext);
      }
      else if (!want && this.applied)
      {
         this.restore();
      }
   };
   T.hide = function(mc)
   {
      if (mc != undefined && mc._visible)
      {
         mc._visible = false;
         this.hidden.push(mc);
      }
   };
   T.apply = function(g, ext)
   {
      this.hidden = new Array();
      this.ext = ext;
      this.object1 = ext.Object1;
      this.applied = true;
      var s;
      for (s in ext.Ground)
      {
         if (typeof ext.Ground[s] == "movieclip" && s != "InteractionCell" && s != "Select")
         {
            this.hide(ext.Ground[s]);
         }
      }
      this.hide(ext.Object1);
      for (s in ext.Object2)
      {
         if (typeof ext.Object2[s] == "movieclip" && s.substr(0, 4) == "cell" && s.substr(0, 7) != "cellExt")
         {
            this.hide(ext.Object2[s]);
         }
      }
      this.layer = ext.createEmptyMovieClip("LDDFTactical", 250);
      this.draw(g, this.layer);
   };
   T.draw = function(g, mc)
   {
      var CC = _global.ank.battlefield.Constants.CELL_COORD;
      var PF = _global.ank.battlefield.utils.Pathfinding;
      var cells = g.mapHandler.getCellsData();
      var i = 0;
      while (i < cells.length)
      {
         var d = cells[i];
         if (d.active && d.x != undefined)
         {
            var color;
            var line;
            if (!d.lineOfSight)
            {
               color = 0x1E2228;
               line = 0x9AA3AF;
            }
            else if (d.movement == 0)
            {
               color = 0x4B5866;
               line = 0x2E3740;
            }
            else
            {
               var co = PF.getCaseCoordonnee(g.mapHandler, i);
               color = (Math.abs(Math.round(co.x + co.y)) % 2 == 0) ? 0xD9DACE : 0xBFC1B2;
               line = 0x8C8F80;
            }
            var p = CC[d.groundSlope];
            if (p == undefined || p.length < 4)
            {
               p = CC[1];
            }
            mc.lineStyle(1, line, 70);
            mc.beginFill(color, 100);
            mc.moveTo(d.x + p[0][0], d.y + p[0][1]);
            mc.lineTo(d.x + p[1][0], d.y + p[1][1]);
            mc.lineTo(d.x + p[2][0], d.y + p[2][1]);
            mc.lineTo(d.x + p[3][0], d.y + p[3][1]);
            mc.lineTo(d.x + p[0][0], d.y + p[0][1]);
            mc.endFill();
            if (!d.lineOfSight)
            {
               // obstacle : croix claire, lisible même sous un sprite
               mc.lineStyle(2, line, 80);
               mc.moveTo(d.x + p[0][0] / 2, d.y + p[0][1] / 2);
               mc.lineTo(d.x + p[2][0] / 2, d.y + p[2][1] / 2);
               mc.moveTo(d.x + p[1][0] / 2, d.y + p[1][1] / 2);
               mc.lineTo(d.x + p[3][0] / 2, d.y + p[3][1] / 2);
            }
         }
         i++;
      }
   };
   T.restore = function()
   {
      var i = 0;
      while (i < this.hidden.length)
      {
         this.hidden[i]._visible = true;
         i++;
      }
      this.hidden = new Array();
      this.layer.removeMovieClip();
      this.layer = undefined;
      this.ext = undefined;
      this.object1 = undefined;
      this.applied = false;
   };
   L.addTicker("tactical", function()
   {
      _global.LDDF.tactical.update();
   });
});
