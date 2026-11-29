// @flag MOD_FAST_RESULT
// Écran de fin de combat (dofus.graphics.gapi.ui.GameResult, chargé par GameManager avec bAlwaysOnTop) :
//   - Entrée / Espace le ferment (callClose -> unloadThis) ; Échap le fait déjà nativement
//     (raccourci ESCAPE -> callCloseOnLastUI) ;
//   - fermeture automatique optionnelle après FIGHT_RESULT_AUTOCLOSE_S secondes (0 = désactivée).
// Les touches ne sont prises que si l'écran est ouvert et qu'aucun champ texte n'a le focus
// (sinon Entrée garde son rôle natif d'ouverture du chat).
_global.LDDF.register("fast-result", function(loader)
{
   var L = _global.LDDF;
   L.resultAutoClose = L.cfgNumber("FIGHT_RESULT_AUTOCLOSE_S", 0, 0, 600);
   L.closeResult = function(code, bound)
   {
      var ui = _global.API.ui.getUIComponent("GameResult");
      if (ui == undefined)
      {
         return false;
      }
      ui.callClose();
      return true;
   };
   L.addKey(13, "result-enter", L.closeResult);
   L.addKey(32, "result-space", L.closeResult);
   if (L.resultAutoClose > 0)
   {
      L.addTicker("result-autoclose", function()
      {
         var L = _global.LDDF;
         var ui = _global.API.ui.getUIComponent("GameResult");
         if (ui == undefined)
         {
            return undefined;
         }
         if (ui._lddfOpenedAt == undefined)
         {
            ui._lddfOpenedAt = getTimer();
         }
         else if (getTimer() - ui._lddfOpenedAt >= L.resultAutoClose * 1000)
         {
            ui.callClose();
         }
      });
   }
});
