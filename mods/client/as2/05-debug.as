// @flag MOD_DEBUG
// Diagnostic sans outil externe : KEY_DEBUG (J) écrit dans le chat
//   - les 12 dernières touches reçues par le KeyManager : code, caractère, focus (champ texte), répétition,
//     et qui l'a traitée (LDDF ou client) ;
//   - l'état des blocages de dofus.managers.GameManager.switchToSpellLaunch (sort refusé en silence si
//     la file d'actions du joueur joue, si une action attend son acquittement, ou hors combat lancé) ;
//   - le journal d'installation des mods (_global.LDDF.log).
// Le traitement est installé en tête (avant les autres touches LDDF) et ne consomme que KEY_DEBUG.
_global.LDDF.register("debug", function(loader)
{
   var L = _global.LDDF;
   L.addKey(L.cfgNumber("KEY_DEBUG", 74, 0, 255), "debug", function(code, bound)
   {
      if (bound)
      {
         return false;
      }
      _global.LDDF.dumpDebug();
      return true;
   });
   L.dumpDebug = function()
   {
      var L = _global.LDDF;
      var api = _global.API;
      var out = new Array();
      var i = 0;
      var keys = "";
      while (i < L.keyLog.length - 1)
      {
         var e = L.keyLog[i];
         keys += " " + e.c + "'" + (e.a > 32 ? String.fromCharCode(e.a) : "") + "'" + (e.f != undefined ? "[focus " + e.f + "]" : "") + (e.r ? "[rép]" : "") + (e.u ? "[LDDF]" : "");
         i++;
      }
      out.push("touches :" + keys);
      var p = api.datacenter.Player;
      var seq = p.data.sequencer;
      var gam = p.data.GameActionsManager;
      var head = seq._aActions[0];
      out.push("combat=" + api.datacenter.Game.isFight + " lancé=" + api.datacenter.Game.isRunning + " monTour=" + p.isCurrentPlayer + " file joue=" + seq.isPlaying() + " (" + seq._aActions.length + " actions, attente=" + (head == undefined ? "-" : head.waitEnd) + ", écourtées=" + seq._lddfStray + ") attenteGKK=" + gam.isWaiting() + " actionSuivante=" + gam.m_bNextAction);
      out.push("raccourcis client : " + api.kernel.KeyManager._aNoChatShortcuts.length + " hors chat, " + api.kernel.KeyManager._aAnyTimeShortcuts.length + " permanents, diffusion=" + api.kernel.KeyManager._bIsBroadcasting);
      if (L.turnSafe != undefined)
      {
         out.push("fin de tour : lignes de dégâts sauvées=" + L.turnSafe.saved + " déplacements arrêtés net=" + L.turnSafe.stopped + " fin de tour en attente=" + L.turnSafe.pending);
      }
      out.push("mods : " + L.log.join(" | "));
      i = 0;
      while (i < out.length)
      {
         L.msg(out[i]);
         i++;
      }
   };
});
