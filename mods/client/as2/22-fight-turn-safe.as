// @flag MOD_FIGHT_TURN_SAFE
// Fin de tour rapide sans perte (combat). Trois défauts du client 1.29.1 quand le tour change alors que des
// actions sont encore en file (passer son tour juste après un sort / un déplacement, tour d'un monstre) :
//   1. dofus.aks.Game#onTurnMiddle (paquet GTM) appelle sequencer.clearAllNextActions() sur chaque combattant :
//      les messages « X perd N PDV » encore en file sont jetés (rien dans le chat). On exécute d'abord les
//      messages de chat en attente (actions non bloquantes Kernel.showMessage), puis la file est vidée.
//   2. Puis setSpritePosition pose le sprite sur sa case, mais le déplacement en cours (CyclicTimer -> basicMove)
//      continue à partir de là : le personnage glisse au-delà de la case et peut y rester. On arrête le
//      déplacement (fin du segment forcée, bStop = vrai : animation par défaut, isInMove faux) avant de le poser.
//   3. La fin de tour demandée par la touche (LDDF.requestEndTurn, 41-keys.as) attend que l'action en cours
//      soit finie (GAF reçu) et que la file du joueur soit vide, au plus TURN_END_WAIT_MS.
// Le serveur (fight.turn.clientReadyTimeout, GTR/GT) évite déjà ces cas ; ce mod couvre le délai dépassé.
_global.LDDF.register("fight-turn-safe", function(loader)
{
   var L = _global.LDDF;
   var T = new Object();
   L.turnSafe = T;
   T.endWait = L.cfgNumber("TURN_END_WAIT_MS", 5000, 0, 20000);
   T.pending = false;
   T.since = 0;
   T.inTurnMiddle = false;
   T.saved = 0;
   T.stopped = 0;

   // Message de chat en file ?
   T.isMessage = function(a)
   {
      if (a == undefined || a.waitEnd == true || a.fn == undefined)
      {
         return false;
      }
      var K = _global.dofus.Kernel.prototype;
      if (a.fn == K.showMessage || a.fn == _global.LDDF.turnSafe.origShow)
      {
         return true;
      }
      var CH = _global.LDDF.chat;
      return CH != undefined && a.fn == CH.origShow;
   };
   T.origShow = _global.dofus.Kernel.prototype.showMessage;

   // --- 1. File vidée : on joue d'abord les messages de chat en attente ---
   var Q = _global.ank.utils.Sequencer.prototype;
   T.origClear = Q.clearAllNextActions;
   Q.clearAllNextActions = function()
   {
      var T = _global.LDDF.turnSafe;
      if (_global.LDDF.isFight() && this._aActions != undefined)
      {
         var pending = this._aActions.slice(1);
         var i = 0;
         while (i < pending.length)
         {
            var a = pending[i];
            if (T.isMessage(a))
            {
               try
               {
                  a.fn.apply(a.object, a.parameters);
                  T.saved++;
               }
               catch (e)
               {
               }
            }
            i++;
         }
      }
      return T.origClear.apply(this, arguments);
   };

   // --- 2. Sprite reposé par le GTM pendant un déplacement : on arrête le déplacement d'abord ---
   T.stopMove = function(sprite)
   {
      var C = _global.ank.utils.CyclicTimer;
      var list = C._aFunctions;
      var move = _global.ank.battlefield.mc.Sprite.prototype.basicMove;
      if (list == undefined)
      {
         return undefined;
      }
      var i = list.length - 1;
      while (i >= 0)
      {
         var f = list[i];
         if (f.objRef == sprite && f.fn == move)
         {
            list.splice(i, 1);
            var p = f.paramsEnd.slice(0);
            p[4] = true;
            try
            {
               f.fnEnd.apply(f.objFnEnd, p);
            }
            catch (e)
            {
            }
            this.stopped++;
         }
         i--;
      }
   };
   var G = _global.dofus.aks.Game.prototype;
   T.origTurnMiddle = G.onTurnMiddle;
   G.onTurnMiddle = function()
   {
      var T = _global.LDDF.turnSafe;
      T.inTurnMiddle = true;
      var r;
      try
      {
         r = T.origTurnMiddle.apply(this, arguments);
      }
      catch (e)
      {
         T.inTurnMiddle = false;
         throw e;
      }
      T.inTurnMiddle = false;
      return r;
   };
   var S = _global.ank.battlefield.mc.Sprite.prototype;
   T.origSetPosition = S.setPosition;
   S.setPosition = function()
   {
      var T = _global.LDDF.turnSafe;
      if (T.inTurnMiddle)
      {
         T.stopMove(this);
      }
      return T.origSetPosition.apply(this, arguments);
   };

   // --- 3. Fin de tour différée jusqu'à la fin de l'action en cours ---
   T.busy = function()
   {
      var d = _global.API.datacenter.Player.data;
      if (d == undefined)
      {
         return false;
      }
      if (d.GameActionsManager != undefined && d.GameActionsManager.m_bNextAction == true)
      {
         return true;
      }
      return d.sequencer != undefined && d.sequencer.isPlaying();
   };
   T.canEnd = function()
   {
      var api = _global.API;
      return api.datacenter.Game.isFight && api.datacenter.Game.isRunning && api.datacenter.Player.isCurrentPlayer;
   };
   L.requestEndTurn = function()
   {
      var T = _global.LDDF.turnSafe;
      if (!T.busy())
      {
         T.pending = false;
         _global.API.network.Game.turnEnd();
         return undefined;
      }
      T.pending = true;
      T.since = getTimer();
   };
   L.addTicker("fight-turn-safe", function()
   {
      var T = _global.LDDF.turnSafe;
      if (!T.pending)
      {
         return undefined;
      }
      if (!T.canEnd())
      {
         T.pending = false;
         return undefined;
      }
      if (!T.busy() || getTimer() - T.since > T.endWait)
      {
         T.pending = false;
         _global.API.network.Game.turnEnd();
      }
   });
});
