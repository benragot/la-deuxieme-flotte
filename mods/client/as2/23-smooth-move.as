// @flag MOD_SMOOTH_MOVE
// Déplacements à chaque image (60 par seconde) au lieu d'une fois toutes les 40 ms.
// ank.utils.CyclicTimer.doCycle fait avancer les sprites (Sprite.basicMove, updateCarriedPosition) puis se rappelle par
// Timer.setTimer(…, "cyclicTimer", …, 40) : ce rappel est ignoré et doCycle est appelé une fois par image.
// Vitesse et durée inchangées : basicMove avance selon le temps réellement écoulé.
_global.LDDF.register("smooth-move", function(loader)
{
   var L = _global.LDDF;
   L.addTicker("smooth-move", function()
   {
      var C = _global.ank.utils.CyclicTimer;
      if (C._bPlaying)
      {
         // une exception retirerait le ticker, donc figerait tous les déplacements
         try
         {
            C.doCycle();
         }
         catch (e)
         {
         }
      }
   });
   L.smoothSetTimer = _global.ank.utils.Timer.setTimer;
   _global.ank.utils.Timer.setTimer = function(mRefObject, sLayer)
   {
      if (sLayer == "cyclicTimer")
      {
         return undefined;
      }
      return _global.LDDF.smoothSetTimer.apply(_global.ank.utils.Timer, arguments);
   };
});
