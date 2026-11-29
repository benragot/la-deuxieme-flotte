// @flag MOD_KEYS
// Raccourcis clavier (codes Key.getCode(), sans Ctrl ni Maj), actifs seulement si aucun champ texte
// n'a le focus (chat, login, recherche, popups) : contrôle Selection.getFocus() comme le KeyManager.
//   KEY_END_TURN (Espace)  : combat en cours, mon tour -> fin de tour (api.network.Game.turnEnd, comme le
//                            bouton) ; phase de placement -> Prêt / Pas prêt (ChallengeMenu.sendReadyState).
//                            En combat la touche est toujours consommée ; hors combat elle reste au client.
//   KEY_TACTICAL (T)       : active / désactive le mode tactique (MOD_TACTICAL).
//   KEY_CREATURE (X)       : force / relâche le mode créature hors combat (même bascule que le client
//                            quand la carte est trop peuplée : aks.Game.onSpriteMovement).
// Une touche déjà liée à un raccourci natif (sans modificateur) est laissée au client, sauf Espace en combat.
_global.LDDF.register("keys", function(loader)
{
   var L = _global.LDDF;
   L.addKey(L.cfgNumber("KEY_END_TURN", 32, 0, 255), "end-turn", function(code, bound)
   {
      var api = _global.API;
      var G = api.datacenter.Game;
      if (!G.isFight)
      {
         return false;
      }
      var cm = api.ui.getUIComponent("ChallengeMenu");
      if (cm != undefined)
      {
         cm.sendReadyState();
      }
      else if (G.isRunning && api.datacenter.Player.isCurrentPlayer)
      {
         api.network.Game.turnEnd();
      }
      return true;
   });
   if (L.tactical != undefined)
   {
      L.addKey(L.cfgNumber("KEY_TACTICAL", 84, 0, 255), "tactical", function(code, bound)
      {
         if (bound)
         {
            return false;
         }
         _global.LDDF.tactical.toggle();
         return true;
      });
   }
   // --- Mode créature forcé ---
   var C = new Object();
   L.creature = C;
   C.forced = false;
   C.apply = function(on)
   {
      var api = _global.API;
      var items = api.datacenter.Sprites.getItems();
      var k;
      for (k in items)
      {
         var s = items[k];
         if (s instanceof _global.dofus.datacenter.Character && s.canSwitchInCreaturesMode && !(s instanceof _global.dofus.datacenter.Mutant))
         {
            if (on && !s.bInCreaturesMode)
            {
               s.tmpGfxFile = s.gfxFile;
               s.tmpMount = s.mount;
               s.mount = undefined;
               api.gfx.setSpriteGfx(s.id, _global.dofus.Constants.CLIPS_PERSOS_PATH + s.Guild + "2.swf");
               s.bInCreaturesMode = true;
            }
            else if (!on && s.bInCreaturesMode)
            {
               s.mount = s.tmpMount;
               delete s.tmpMount;
               var f = s.tmpGfxFile != undefined ? s.tmpGfxFile : s.gfxFile;
               delete s.tmpGfxFile;
               api.gfx.setSpriteGfx(s.id, f);
               s.bInCreaturesMode = false;
            }
         }
      }
      api.datacenter.Game.isInCreaturesMode = on;
   };
   var P = _global.dofus.aks.Game.prototype;
   L.origSpriteMovement = P.onSpriteMovement;
   P.onSpriteMovement = function(bAdd, oSprite, aEffect)
   {
      var L = _global.LDDF;
      var r = L.origSpriteMovement.apply(this, arguments);
      if (L.creature.forced && !L.isFight())
      {
         L.creature.apply(true);
      }
      return r;
   };
   L.addKey(L.cfgNumber("KEY_CREATURE", 88, 0, 255), "creature", function(code, bound)
   {
      var L = _global.LDDF;
      if (bound)
      {
         return false;
      }
      if (L.isFight())
      {
         L.msg("Mode créature : indisponible en combat");
         return true;
      }
      L.creature.forced = !L.creature.forced;
      L.creature.apply(L.creature.forced);
      L.msg("Mode créature " + (L.creature.forced ? "forcé" : "automatique"));
      return true;
   });
});
