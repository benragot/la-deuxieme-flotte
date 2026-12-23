// @flag MOD_CELL_AIM
// Combat : pendant la visée d'un sort ou du corps à corps, seules les cases réagissent à la souris. Le dessin d'un gros monstre ne
// capte plus le clic destiné à la case derrière lui. Hors visée, survol et clic des personnages restent natifs.
_global.LDDF.register("cell-aim", function(loader)
{
   var S = new Object();
   _global.LDDF.cellAim = S;
   S.aiming = function()
   {
      var type = _global.API.datacenter.Game.interactionType;
      return type == 2 || type == 3;
   };
   var G = _global.dofus.datacenter.Game.prototype;
   S.origType = G.setInteractionType;
   G.setInteractionType = function(sType)
   {
      var S = _global.LDDF.cellAim;
      var C = _global.ank.battlefield.Constants;
      var gfx = _global.API.gfx;
      var before = S.aiming();
      S.origType.apply(this, arguments);
      var now = S.aiming();
      gfx.setInteraction(now ? C.INTERACTION_SPRITE_NONE : C.INTERACTION_SPRITE_RELEASE_OVER_OUT);
      // Le clip survolé change de nature : sa sortie de survol n'arrivera pas, le nom resterait affiché
      if (now != before && S.over != undefined)
      {
         gfx.onSpriteRollOut(S.over);
      }
   };

   // Nom et PDV affichés au survol de la case, comme au survol du personnage
   var B = _global.dofus.graphics.battlefield.DofusBattlefield.prototype;
   S.origSpriteOver = B.onSpriteRollOver;
   B.onSpriteRollOver = function(mcSprite)
   {
      _global.LDDF.cellAim.over = mcSprite;
      return _global.LDDF.cellAim.origSpriteOver.apply(this, arguments);
   };
   S.origSpriteOut = B.onSpriteRollOut;
   B.onSpriteRollOut = function(mcSprite)
   {
      _global.LDDF.cellAim.over = undefined;
      return _global.LDDF.cellAim.origSpriteOut.apply(this, arguments);
   };
   S.origCellOver = B.onCellRollOver;
   B.onCellRollOver = function(mcCell)
   {
      var S = _global.LDDF.cellAim;
      var r = S.origCellOver.apply(this, arguments);
      if (S.aiming())
      {
         var d = this.api.datacenter.Sprites.getItemAt(this.mapHandler.getCellData(mcCell.num).spriteOnID);
         while (d.hasParent)
         {
            d = d.linkedParent;
         }
         // onSpriteRollOver rappelle onCellRollOver : S.over arrête la boucle
         if (d.isVisible && d.mc != S.over)
         {
            this.onSpriteRollOver(d.mc);
         }
      }
      return r;
   };
   S.origCellOut = B.onCellRollOut;
   B.onCellRollOut = function(mcCell)
   {
      var S = _global.LDDF.cellAim;
      var r = S.origCellOut.apply(this, arguments);
      if (S.over != undefined)
      {
         this.onSpriteRollOut(S.over);
      }
      return r;
   };
});
