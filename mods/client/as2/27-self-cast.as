// @flag MOD_SELF_CAST
// Combat : clic droit ou Maj + clic gauche sur un sort de la barre = lancé sur soi (sans viser).
// Flash n'a pas d'événement « clic droit » en AS2 : seul ContextMenu.onSelect est appelé, juste avant l'ouverture du menu du
// lecteur, qui ne peut pas être supprimé. D'où Maj + clic, sans menu.
// Passe par la visée et le clic natifs (ou la file de 26-fight-queue.as) : mêmes contrôles qu'un lancer normal.
_global.LDDF.register("self-cast", function(loader)
{
   var S = new Object();
   _global.LDDF.selfCast = S;
   // Renvoie true si le geste est pris en charge (combat, onglet des sorts, case remplie)
   S.cast = function(ms, ctr)
   {
      var api = _global.API;
      var P = api.datacenter.Player;
      if (!api.datacenter.Game.isRunning || !P.isCurrentPlayer || ms.currentTab != "Spells" || ctr == ms._ctrCC || ctr.contentData == undefined)
      {
         return false;
      }
      var spell = ctr.contentData;
      P.currentUseObject = null;
      api.kernel.GameManager.switchToSpellLaunch(spell, true);
      if (P.currentUseObject != spell)
      {
         return true;
      }
      var Q = _global.LDDF.fightQueue;
      var num = Q != undefined ? Q.plan().cell : P.data.cellNum;
      var mc = api.gfx.mapHandler.getCellData(num).mc;
      api.gfx.onCellRollOver(mc);
      if (!api.datacenter.Basics.gfx_canLaunch)
      {
         if (api.datacenter.Basics.spellManager_errorMsg == undefined)
         {
            api.datacenter.Basics.spellManager_errorMsg = "Ce sort ne peut pas être lancé sur soi.";
         }
      }
      api.gfx.onCellRelease(mc);
      return true;
   };
   var M = _global.dofus.graphics.gapi.controls.MouseShortcuts.prototype;
   S.origClick = M.click;
   M.click = function(oEvent)
   {
      if (Key.isDown(Key.SHIFT) && _global.LDDF.selfCast.cast(this, oEvent.target))
      {
         return undefined;
      }
      return _global.LDDF.selfCast.origClick.apply(this, arguments);
   };
   S.onMenu = function(obj, menu)
   {
      var S = _global.LDDF.selfCast;
      var ms = _global.API.ui.getUIComponent("Banner")._msShortcuts;
      var i = 1;
      while (i < 24)
      {
         // obj = la case elle-même ou un de ses clips
         var ctr = ms["_ctr" + i];
         if (ctr != undefined && (obj == ctr || String(obj).indexOf(String(ctr) + ".") == 0))
         {
            S.cast(ms, ctr);
            return undefined;
         }
         i++;
      }
   };
   // La barre déplaçable recrée ses cases : menu posé dès qu'il manque
   S.next = 0;
   _global.LDDF.addTicker("self-cast", function()
   {
      var S = _global.LDDF.selfCast;
      if (getTimer() < S.next)
      {
         return undefined;
      }
      S.next = getTimer() + 500;
      var ms = _global.API.ui.getUIComponent("Banner")._msShortcuts;
      var i = 1;
      while (i < 24)
      {
         var ctr = ms["_ctr" + i];
         if (ctr != undefined && ctr._lddfMenu != true)
         {
            var menu = new ContextMenu(S.onMenu);
            menu.hideBuiltInItems();
            ctr.menu = menu;
            ctr._lddfMenu = true;
         }
         i++;
      }
   });
});
