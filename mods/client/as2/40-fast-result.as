// @flag MOD_FAST_RESULT
// Écran de fin de combat (dofus.graphics.gapi.ui.GameResult, chargé par GameManager avec bAlwaysOnTop) :
//   - Entrée / Espace le ferment (callClose -> unloadThis) ; Échap le fait déjà nativement
//     (raccourci ESCAPE -> callCloseOnLastUI).
// Les touches ne sont prises que si l'écran est ouvert et qu'aucun champ texte n'a le focus
// (sinon Entrée garde son rôle natif d'ouverture du chat).
_global.LDDF.register("fast-result", function(loader)
{
   var L = _global.LDDF;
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
});
