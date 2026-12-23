// @flag MOD_CELL_AIM
// Combat : pendant la visée d'un sort ou du corps à corps, seules les cases réagissent à la souris. Le dessin d'un monstre ne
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
   // Zone de clic vide. Retirer les gestionnaires (INTERACTION_SPRITE_NONE) ne suffit pas : un dessin qui en a eu continue d'arrêter la
   // souris, sans rien déclencher (mesuré dans le lecteur : scripts/test-data/visee.as)
   S.none = _root.createEmptyMovieClip("lddfNoHit", 99979);
   var G = _global.dofus.datacenter.Game.prototype;
   S.origType = G.setInteractionType;
   G.setInteractionType = function(sType)
   {
      var S = _global.LDDF.cellAim;
      var mc = _global.ank.battlefield.mc;
      var before = S.aiming();
      S.origType.apply(this, arguments);
      var now = S.aiming();
      if (now)
      {
         mc.Sprite.prototype.hitArea = S.none;
         mc.InteractiveObject.prototype.hitArea = S.none;
      }
      else
      {
         delete mc.Sprite.prototype.hitArea;
         delete mc.InteractiveObject.prototype.hitArea;
      }
      // Souris immobile : le lecteur n'annonce pas la sortie de survol, le nom resterait affiché
      if (now != before && S.over != undefined)
      {
         _global.API.gfx.onSpriteRollOut(S.over);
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
            // Personnage en marche, présent sur deux cases : le client vient de tester la portée sur la sienne, pas sur la case survolée
            if (d.cellNum != mcCell.num)
            {
               S.origCellOver.apply(this, arguments);
            }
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
