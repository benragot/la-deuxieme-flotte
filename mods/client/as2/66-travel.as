// @flag MOD_TRAVEL
// Voyage automatique : double-clic sur une case de la carte du monde -> le personnage y va à pied, de carte en carte.
// Le client ne retient que la destination. À chaque arrivée sur une carte (GDK), il envoie « BaG<x>,<y>,<super-zone> » ; le serveur
// (option player.travel) répond « BaG<chemin> » (marche jusqu'au prochain passage, jouée comme un clic au sol), « BaGK » (arrivé)
// ou « BaGE » (pas de chemin à pied). Un clic au sol, un combat ou toute autre action du joueur (tvStops) arrêtent le voyage.
// Maître de jeu : la téléportation d'origine passe sur Maj + double-clic.
_global.LDDF.register("travel", function(loader)
{
   var L = _global.LDDF;
   var E = _global.dofus.graphics.gapi.ui.MapExplorer.prototype;
   var A = _global.dofus.managers.GameActionsManager.prototype;
   var G = _global.dofus.aks.Game.prototype;
   var D = _global.dofus.aks.DataProcessor.prototype;
   var K = _global.dofus.aks.Aks.prototype;
   L.tvOrig = {addListeners:E.addListeners, doubleClick:E.doubleClick, move:A.transmittingMove, onMapLoaded:G.onMapLoaded, onJoin:G.onJoin, postProcess:D.postProcess, send:K.send};
   // Paquets d'une action du joueur : action de jeu, dialogue, échange ou boutique, zaap, objet utilisé, console et téléportation du maître de jeu
   L.tvStops = ["GA", "D", "E", "W", "OU", "Ou", "BA", "BaM"];
   L.tvTarget = null;
   L.tvSending = false;
   L.tvSay = function(text)
   {
      _global.API.kernel.showMessage(undefined, text, "INFO_CHAT");
   };
   L.tvAsk = function()
   {
      var t = this.tvTarget;
      _global.API.network.send("BaG" + t.x + "," + t.y + "," + t.s, false);
   };
   L.tvReply = function(path)
   {
      var t = this.tvTarget;
      if (t == null)
      {
         return undefined;
      }
      if (path == "E" || path == "K")
      {
         this.tvTarget = null;
         this.tvSay(path == "K" ? "Vous êtes en [" + t.x + ", " + t.y + "]." : "Pas de chemin à pied jusqu'en [" + t.x + ", " + t.y + "].");
         return undefined;
      }
      if (!t.started)
      {
         t.started = true;
         this.tvSay("En route vers [" + t.x + ", " + t.y + "]. Cliquez au sol pour vous arrêter.");
         _global.API.ui.getUIComponent("MapExplorer").callClose();
      }
      this.tvSending = true;
      _global.API.datacenter.Player.data.GameActionsManager.transmittingMove(1, [path]);
      this.tvSending = false;
   };
   E.addListeners = function()
   {
      var r = _global.LDDF.tvOrig.addListeners.apply(this, arguments);
      // Le client d'origine n'écoute le double-clic que pour un maître de jeu
      if (!this.api.datacenter.Player.isAuthorized)
      {
         this._mnMap.addEventListener("doubleClick", this);
      }
      return r;
   };
   E.doubleClick = function(oEvent)
   {
      var L = _global.LDDF;
      var c = oEvent.coordinates;
      if (this.api.datacenter.Player.isAuthorized && Key.isDown(Key.SHIFT))
      {
         return L.tvOrig.doubleClick.apply(this, arguments);
      }
      if (this.api.datacenter.Game.isFight || this.dungeon != undefined || c.x == undefined || c.y == undefined)
      {
         return undefined;
      }
      var me = this.api.datacenter.Player.data;
      if (me.GameActionsManager.isWaiting())
      {
         // En marche : le serveur calcule le chemin depuis la case où le personnage s'arrête
         me.GameActionsManager.cancel(me.cellNum);
      }
      L.tvTarget = {x:c.x, y:c.y, s:this._dmMap.superarea, started:false};
      L.tvAsk();
   };
   A.transmittingMove = function()
   {
      var L = _global.LDDF;
      if (!L.tvSending)
      {
         L.tvTarget = null;
      }
      return L.tvOrig.move.apply(this, arguments);
   };
   K.send = function(sData)
   {
      var L = _global.LDDF;
      for (var i = 0; !L.tvSending && i < L.tvStops.length; i++)
      {
         if (sData.indexOf(L.tvStops[i]) == 0)
         {
            L.tvTarget = null;
         }
      }
      return L.tvOrig.send.apply(this, arguments);
   };
   G.onJoin = function()
   {
      _global.LDDF.tvTarget = null;
      return _global.LDDF.tvOrig.onJoin.apply(this, arguments);
   };
   G.onMapLoaded = function()
   {
      var r = _global.LDDF.tvOrig.onMapLoaded.apply(this, arguments);
      if (_global.LDDF.tvTarget != null)
      {
         _global.LDDF.tvAsk();
      }
      return r;
   };
   D.postProcess = function(sType, sAction, bError, sData)
   {
      if (sData.substr(0, 3) == "BaG")
      {
         _global.LDDF.tvReply(sData.substr(3));
         return undefined;
      }
      return _global.LDDF.tvOrig.postProcess.apply(this, arguments);
   };
});
