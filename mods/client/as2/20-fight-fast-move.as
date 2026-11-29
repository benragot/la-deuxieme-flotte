// @flag MOD_FIGHT_FAST_MOVE
// Déplacements rapides EN COMBAT uniquement (hors combat : vitesse d'origine).
// ank.battlefield.mc.Sprite.moveToCell lit les tables statiques WALK/RUN/MOUNT_SPEEDS (px/ms) ;
// on les remplace par des copies ×FIGHT_MOVE_SPEED le temps de l'appel (synchrone), puis on remet
// les originales. Les glissades (poussées, "slide") gardent leur vitesse. Le déplacement se termine
// toujours par basicMoveEnd -> seq.onActionEnd() : la file d'actions (et le GKK) n'est pas touchée.
_global.LDDF.register("fight-fast-move", function(loader)
{
   var L = _global.LDDF;
   var k = L.cfgNumber("FIGHT_MOVE_SPEED", 3, 1, 5);
   var S = _global.ank.battlefield.mc.Sprite;
   var m = new Object();
   m.walk = S.WALK_SPEEDS;
   m.run = S.RUN_SPEEDS;
   m.mount = S.MOUNT_SPEEDS;
   m.fwalk = new Array();
   m.frun = new Array();
   m.fmount = new Array();
   var i = 0;
   while (i < m.walk.length)
   {
      m.fwalk.push(m.walk[i] * k);
      m.frun.push(m.run[i] * k);
      m.fmount.push(m.mount[i] * k);
      i++;
   }
   L.moveSpeeds = m;
   L.origMoveToCell = S.prototype.moveToCell;
   S.prototype.moveToCell = function(seq, cellNum, bStop, sSpeedType, sAnimation, bForceAnimation)
   {
      var L = _global.LDDF;
      if (sSpeedType == "slide" || !L.isFight())
      {
         return L.origMoveToCell.apply(this, arguments);
      }
      var C = _global.ank.battlefield.mc.Sprite;
      var m = L.moveSpeeds;
      C.WALK_SPEEDS = m.fwalk;
      C.RUN_SPEEDS = m.frun;
      C.MOUNT_SPEEDS = m.fmount;
      try
      {
         L.origMoveToCell.apply(this, arguments);
      }
      catch (e)
      {
         L.log.push("fight-fast-move: ERREUR " + e);
      }
      C.WALK_SPEEDS = m.walk;
      C.RUN_SPEEDS = m.run;
      C.MOUNT_SPEEDS = m.mount;
   };
});
