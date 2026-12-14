// @flag MOD_FIGHT_QUEUE
// Combat : file d'attente de toutes les actions du joueur (déplacement, corps à corps, sort, dans n'importe quel ordre).
// Le client refuse une visée tant que l'action précédente n'est pas finie (GameManager#switchToSpellLaunch : file
// d'animations, attente du serveur, 500 ms après un lancer) et rend les cases inertes (GameActions#onActionsStart).
// Ici on peut viser et cliquer tout de suite : l'action est gardée, puis envoyée par le chemin natif
// (GameActionsManager.transmitting*) quand la précédente est finie. Un seul envoi à la fois : le serveur ne voit rien de neuf.
//   - Visée et chemin calculés depuis l'état PRÉVU : case d'arrivée du dernier déplacement, PA/PM restants après ce qui
//     est déjà demandé (Q.under pose cet état sur les données du joueur le temps d'un appel, puis le retire).
//   - Avant l'envoi tout est revérifié avec l'état réel. File vidée : tour fini, position différente de celle prévue
//     (tacle, piège), cible morte ou déplacée (pas de PA gaspillés), lancer impossible, refus du serveur (GA;0).
//   - MOD_FIGHT_TURN_SAFE : la fin de tour demandée par Espace attend aussi la file.
_global.LDDF.register("fight-queue", function(loader)
{
   var L = _global.LDDF;
   var Q = new Object();
   L.fightQueue = Q;
   Q.items = new Array();
   Q.sent = undefined;
   Q.wasBusy = false;

   Q.canPlay = function()
   {
      var dc = _global.API.datacenter;
      return dc.Game.isFight && dc.Game.isRunning && dc.Game.isSpectator != true && dc.Player.isCurrentPlayer && dc.Player.data != undefined;
   };
   Q.busy = function()
   {
      var d = _global.API.datacenter.Player.data;
      return d.GameActionsManager.isWaiting() || d.GameActionsManager.m_bNextAction == true || d.sequencer.isPlaying();
   };
   Q.drop = function(text)
   {
      if (this.items.length > 0 && text != undefined)
      {
         _global.API.kernel.showMessage(undefined, text, "ERROR_CHAT");
      }
      this.items = new Array();
   };
   // État prévu une fois l'action en cours et la file terminées
   Q.plan = function()
   {
      var d = _global.API.datacenter.Player.data;
      var p = {cell:d.cellNum, ap:d.AP, mp:d.MP};
      var all = this.items;
      if (this.sent != undefined && this.busy())
      {
         // La dépense arrive pendant l'animation : min() évite de la compter deux fois
         p.ap = Math.min(p.ap, this.sent.ap0 - this.sent.ap);
         p.mp = Math.min(p.mp, this.sent.mp0 - this.sent.mp);
         if (this.sent.type == 1)
         {
            p.cell = this.sent.cell;
         }
      }
      var i = 0;
      while (i < all.length)
      {
         p.ap -= all[i].ap;
         p.mp -= all[i].mp;
         if (all[i].type == 1)
         {
            p.cell = all[i].cell;
         }
         i++;
      }
      return p;
   };
   // Appelle obj.fn(args) comme si le joueur était déjà dans l'état prévu (appel synchrone)
   // Lancers en attente comptés dans les limites du sort (par tour, par cible, délai de relance), sur des copies :
   // renvoie les vrais compteurs, à remettre ensuite
   Q.counters = ["_aSpellsCountByTurn", "_oSpellsCountByTurn_Counter", "_aSpellsCountByPlayer", "_oSpellsCountByPlayer_Counter", "_aSpellsDelay", "dispatchEvent"];
   Q.countCasts = function(sm)
   {
      var old = new Object();
      var i = 0;
      while (i < this.counters.length)
      {
         var name = this.counters[i];
         old[name] = sm[name];
         if (name.charAt(1) == "a")
         {
            sm[name] = old[name].slice(0);
         }
         else if (name.charAt(1) == "o")
         {
            sm[name] = new Object();
            for (var k in old[name])
            {
               sm[name][k] = old[name][k];
            }
         }
         i++;
      }
      sm.dispatchEvent = function()
      {
      };
      var all = this.items;
      if (this.sent.type == 2 && this.sent.counted != true && this.busy())
      {
         all = [this.sent].concat(all);
      }
      i = 0;
      while (i < all.length)
      {
         if (all[i].type == 2)
         {
            this.origAddLaunched.apply(sm, [{spell:all[i].spell, spriteOnID:all[i].target, remainingTurn:all[i].spell.delayBetweenLaunch}]);
         }
         i++;
      }
      return old;
   };
   Q.under = function(obj, fn, args)
   {
      if (!this.canPlay() || !this.busy() && this.items.length == 0)
      {
         return fn.apply(obj, args);
      }
      var api = _global.API;
      var d = api.datacenter.Player.data;
      var map = api.gfx.mapHandler;
      var p = this.plan();
      var old = {cell:d.cellNum, ap:d._ap, mp:d._mp};
      var r;
      var err;
      if (p.cell != old.cell)
      {
         map.getCellData(old.cell).removeSpriteOnID(d.id);
         map.getCellData(p.cell).addSpriteOnID(d.id);
         d.cellNum = p.cell;
      }
      d._ap = p.ap;
      d._mp = p.mp;
      var sm = api.datacenter.Player.SpellsManager;
      var casts = this.countCasts(sm);
      try
      {
         r = fn.apply(obj, args);
      }
      catch (e)
      {
         err = e;
      }
      for (var k in casts)
      {
         sm[k] = casts[k];
      }
      d._ap = old.ap;
      d._mp = old.mp;
      if (p.cell != old.cell)
      {
         map.getCellData(p.cell).removeSpriteOnID(d.id);
         map.getCellData(old.cell).addSpriteOnID(d.id);
         d.cellNum = old.cell;
      }
      if (err != undefined)
      {
         throw err;
      }
      return r;
   };
   Q.push = function(item)
   {
      item.from = this.plan().cell;
      this.items.push(item);
   };
   // Envoie la première action de la file, revérifiée avec l'état réel
   Q.send = function()
   {
      var api = _global.API;
      var d = api.datacenter.Player.data;
      var map = api.gfx.mapHandler;
      var a = this.items[0];
      if (a.from != d.cellNum)
      {
         this.drop("Actions en attente annulées : ton personnage n'est pas sur la case prévue.");
         return undefined;
      }
      if (a.type == 1)
      {
         var path = _global.ank.battlefield.utils.Pathfinding.pathFind(map, d.cellNum, a.cell, {bAllDirections:false, nMaxLength:d.MP});
         var s = path == null ? undefined : _global.ank.battlefield.utils.Compressor.compressPath(path);
         if (s == undefined || path[path.length - 1].num != a.cell || map.getCellData(a.cell).spriteOnID != undefined)
         {
            this.drop("Actions en attente annulées : le chemin n'est plus libre.");
            return undefined;
         }
         this.items.shift();
         this.next = a;
         d.GameActionsManager.transmittingMove(1, [s]);
      }
      else
      {
         var cell = map.getCellData(a.cell);
         if (cell.spriteOnID != a.target)
         {
            this.drop("Actions en attente annulées : la cible n'est plus sur la case visée.");
            return undefined;
         }
         var range = !a.spell.canBoostRange ? 0 : d.CharacteristicsManager.getModeratorValue(19) + api.datacenter.Player.RangeModerator;
         if (!api.datacenter.Player.SpellsManager.checkCanLaunchSpellOnCell(map, a.spell, cell, range))
         {
            var m = api.datacenter.Basics.spellManager_errorMsg;
            delete api.datacenter.Basics.spellManager_errorMsg;
            this.drop(m != undefined ? m : "Actions en attente annulées : lancer impossible sur cette case.");
            return undefined;
         }
         this.items.shift();
         this.next = a;
         if (a.type == 2)
         {
            d.GameActionsManager.transmittingOther(300, [a.spell.ID, a.cell]);
         }
         else
         {
            d.GameActionsManager.transmittingOther(303, [a.cell]);
         }
      }
      if (_global.LDDF.turnSafe != undefined)
      {
         _global.LDDF.turnSafe.since = getTimer();
      }
   };

   // --- Toute action envoyée (directe ou par la file) est notée : son coût et son arrivée servent à Q.plan ---
   var A = _global.dofus.aks.GameActions.prototype;
   Q.origSendActions = A.sendActions;
   A.sendActions = function(nActionType, aParams)
   {
      var Q = _global.LDDF.fightQueue;
      if (Q.canPlay())
      {
         var a = Q.next != undefined ? Q.next : {ap:0, mp:0};
         var d = _global.API.datacenter.Player.data;
         Q.sent = {type:a.type, cell:a.cell, spell:a.spell, target:a.target, ap:a.ap, mp:a.mp, ap0:d.AP, mp0:d.MP};
      }
      Q.next = undefined;
      return Q.origSendActions.apply(this, arguments);
   };
   // Cases actives pendant ses propres actions (natif : INTERACTION_CELL_NONE jusqu'au GAF)
   var SM = _global.dofus.managers.SpellsManager.prototype;
   Q.origAddLaunched = SM.addLaunchedSpell;
   SM.addLaunchedSpell = function()
   {
      _global.LDDF.fightQueue.sent.counted = true;
      return _global.LDDF.fightQueue.origAddLaunched.apply(this, arguments);
   };
   Q.origStart = A.onActionsStart;
   A.onActionsStart = function(sExtraData)
   {
      var dc = _global.API.datacenter;
      if (sExtraData == dc.Player.ID && _global.LDDF.fightQueue.canPlay())
      {
         dc.Player.data.GameActionsManager.m_bNextAction = true;
         return undefined;
      }
      return _global.LDDF.fightQueue.origStart.apply(this, arguments);
   };
   // GA;0 = action refusée par le serveur : la suite prévue n'a plus de sens. Le clear() est une sécurité : sur un refus simple le client se libère seul
   Q.origActions = A.onActions;
   A.onActions = function(sExtraData)
   {
      var Q = _global.LDDF.fightQueue;
      var r = Q.origActions.apply(this, arguments);
      if (sExtraData == ";0" && Q.canPlay())
      {
         _global.API.datacenter.Player.data.GameActionsManager.clear();
         Q.drop("Actions en attente annulées : action refusée par le serveur.");
      }
      return r;
   };

   // --- Visée possible tout de suite, portée affichée depuis la case prévue ---
   var M = _global.dofus.managers.GameManager.prototype;
   Q.origSwitch = M.switchToSpellLaunch;
   Q.aim = function(gm, oSpell, bSpell)
   {
      if (!gm.api.datacenter.Player.SpellsManager.checkCanLaunchSpell(oSpell.ID, undefined))
      {
         if (gm.api.datacenter.Basics.spellManager_errorMsg != undefined)
         {
            gm.api.kernel.showMessage(undefined, gm.api.datacenter.Basics.spellManager_errorMsg, "ERROR_CHAT");
            delete gm.api.datacenter.Basics.spellManager_errorMsg;
         }
         if (gm.api.datacenter.Player.currentUseObject == oSpell)
         {
            // Visée en cours devenue impossible (PA dépensés entre-temps)
            gm.api.datacenter.Player.currentUseObject = null;
            gm.api.ui.removeCursor();
            gm.api.datacenter.Game.setInteractionType("move");
         }
         return undefined;
      }
      _global.LDDF.fightQueue.origSwitch.apply(gm, [oSpell, bSpell, true]);
      gm.api.datacenter.Player.isCurrentSpellForced = undefined;
      gm.api.gfx.setInteraction(_global.ank.battlefield.Constants.INTERACTION_CELL_RELEASE_OVER_OUT);
   };
   M.switchToSpellLaunch = function(oSpell, bSpell, bForced)
   {
      var Q = _global.LDDF.fightQueue;
      if (bForced == true || !Q.canPlay())
      {
         return Q.origSwitch.apply(this, arguments);
      }
      return Q.under(Q, Q.aim, [this, oSpell, bSpell]);
   };

   // --- Survol et clic d'une case ---
   var B = _global.dofus.graphics.battlefield.DofusBattlefield.prototype;
   Q.origOver = B.onCellRollOver;
   B.onCellRollOver = function(mcCell)
   {
      return _global.LDDF.fightQueue.under(this, _global.LDDF.fightQueue.origOver, [mcCell]);
   };
   // Chemin depuis la case prévue : recalculé au clic, la souris a pu rester sur la case depuis l'action précédente
   Q.path = function(g, num)
   {
      var P = g.api.datacenter.Player;
      P.InteractionsManager.setState(true);
      P.InteractionsManager.calculatePath(g.mapHandler, num, false, true);
      return P.InteractionsManager.calculatePath(g.mapHandler, num, true, true, false, P.canMoveInAllDirections);
   };
   // Occupant de la case dans l'état prévu (après un déplacement en attente, le joueur y sera)
   // Case d'arrivée = fin du chemin, pas la case cliquée : vers une case fermée, le client s'arrête devant l'obstacle.
   // Un chemin n'inclut pas la case de départ.
   Q.move = function(p)
   {
      return {type:1, cell:p.length > 0 ? p[p.length - 1].num : _global.API.datacenter.Player.data.cellNum, ap:0, mp:p.length > 0 ? p.length : 0};
   };
   Q.occupant = function(map, num)
   {
      return map.getCellData(num).spriteOnID;
   };
   Q.origRelease = B.onCellRelease;
   B.onCellRelease = function(mcCell)
   {
      var Q = _global.LDDF.fightQueue;
      var api = this.api;
      var type = api.datacenter.Game.interactionType;
      if (!Q.canPlay() || api.kernel.TutorialManager.isTutorialMode || type < 1 || type > 3)
      {
         return Q.origRelease.apply(this, arguments);
      }
      var waiting = Q.busy() || Q.items.length > 0;
      var item;
      var basics = api.datacenter.Basics;
      if (type == 1)
      {
         if (!waiting)
         {
            // Déplacement direct : seul son coût est noté
            // Le client ignore un déplacement demandé moins de 800 ms après le précédent (CLICK_MIN_DELAY)
            basics.gfx_lastActionTime = 0;
            var direct = basics.interactionsManager_path;
            Q.next = Q.move(direct);
            var r = Q.origRelease.apply(this, arguments);
            Q.next = undefined;
            return r;
         }
         if (Q.under(Q, Q.path, [this, mcCell.num]) && basics.interactionsManager_path.length > 0)
         {
            Q.push(Q.move(basics.interactionsManager_path));
         }
         delete basics.interactionsManager_path;
         return true;
      }
      var spell = api.datacenter.Player.currentUseObject;
      if (spell == null || basics.gfx_canLaunch != true)
      {
         return Q.origRelease.apply(this, arguments);
      }
      item = {type:type, spell:spell, cell:mcCell.num, target:Q.under(Q, Q.occupant, [this.mapHandler, mcCell.num]), ap:Number(spell.apCost), mp:0};
      if (!waiting)
      {
         Q.next = item;
         Q.origRelease.apply(this, arguments);
         Q.next = undefined;
         return undefined;
      }
      Q.push(item);
      api.datacenter.Player.currentUseObject = null;
      api.ui.removeCursor();
      api.datacenter.Game.setInteractionType("move");
   };

   // --- Fin de tour demandée (Espace) : après la file ---
   if (L.turnSafe != undefined)
   {
      Q.origBusy = L.turnSafe.busy;
      L.turnSafe.busy = function()
      {
         return _global.LDDF.fightQueue.items.length > 0 || _global.LDDF.fightQueue.origBusy.apply(this, arguments);
      };
   }
   Q.update = function()
   {
      if (!this.canPlay())
      {
         this.items = new Array();
         this.sent = undefined;
         this.wasBusy = false;
         return undefined;
      }
      if (this.busy())
      {
         this.wasBusy = true;
         return undefined;
      }
      this.sent = undefined;
      if (this.items.length > 0)
      {
         this.send();
      }
      // La fin d'un déplacement efface les cases colorées de la carte : visée en cours redessinée
      var type = _global.API.datacenter.Game.interactionType;
      var spell = _global.API.datacenter.Player.currentUseObject;
      if (this.wasBusy && (type == 2 || type == 3) && spell != null)
      {
         _global.API.kernel.GameManager.switchToSpellLaunch(spell, type == 2);
      }
      this.wasBusy = false;
   };
   L.addTicker("fight-queue", function()
   {
      _global.LDDF.fightQueue.update();
   });
});
