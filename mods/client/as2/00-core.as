// @always
// Noyau LDDF : registre des mods + accroche unique sur dofus.DofusLoader.initCore.
// Ce code est compilé par ffdec dans un DoAction inséré AVANT celui qui appelle
// dofus.DofusLoader.main(this) : les classes (DoInitAction) existent déjà, aucune instance n'est créée.
// initCore s'exécute après le chargement de tous les modules (core.swf compris) : les mods
// s'installent donc sur les prototypes définitifs. Chaque mod est isolé par try/catch.
// _global.API est créé APRÈS initCore (file d'attente de DofusCore) : les mods ne le lisent qu'à l'usage.
// Règle de code : pas de fermeture sur des variables locales (le compilateur peut les placer en
// registres) ; tout état partagé passe par _global.LDDF.
// Ouvert par jeu.swf (scripts/patch-client-rightclick.py, qui retire le menu du clic droit), le jeu n'est plus _level0 : le nom
// disparaît. Le client l'utilise (_level0._loader, file d'attente de QueueEmbedMovieClip, créée avant ce code) : on le recrée.
// Le lecteur s'y comporte aussi autrement sur trois points, réparés ici (mesurés par la sonde scripts/test-data/sonde.as).
if (_level0 == undefined)
{
   _global._level0 = this;
   // Selection.getFocus() rend « _level0.instance1.instance2.<clip> », que le client relit avec eval
   this.instance1 = this;
   this.instance2 = this;
   _global.ank.utils.QueueEmbedMovieClip._mcEnterFrame = this.createEmptyMovieClip("_mcQueueEnterFrame", this.getNextHighestDepth());
   // hitTest(x, y) lit x, y dans le repère de la fenêtre au lieu de celui de _root
   _global.LDDF_HIT = MovieClip.prototype.hitTest;
   MovieClip.prototype.hitTest = function(x, y, shape)
   {
      if (arguments.length < 2)
      {
         return _global.LDDF_HIT.call(this, x);
      }
      var p = {x:x, y:y};
      _root.localToGlobal(p);
      return _global.LDDF_HIT.call(this, p.x, p.y, shape);
   };
   _global.ASSetPropFlags(MovieClip.prototype, ["hitTest"], 1);
   // Un clip rempli par MovieClipLoader.loadClip perd getBounds, localToGlobal et Color (icônes décalées, sorts grisés) ; par
   // loadMovie, non. loadClip passe donc par loadMovie et envoie lui-même les événements.
   _global.LDDF_LOADS = new Array();
   MovieClipLoader.prototype.loadClip = function(url, mc)
   {
      // loadMovie retrouve le clip par son chemin, où le premier de chaque nom gagne. Or ServersManager nomme pareil le clip de chaque
      // carte, et DofusLoader.reboot celui des modules : on renomme le nouveau
      var p = mc;
      while (p._parent != undefined)
      {
         var first = p._parent[p._name];
         if (typeof first == "movieclip" && first.getDepth() != p.getDepth())
         {
            p._name += "_" + p.getDepth();
         }
         p = p._parent;
      }
      var parent = mc._parent;   // une fois rempli, mc ne se retrouve que par son nom : la file le relit dans son parent
      var Q = _global.LDDF_LOADS;
      var i = Q.length - 1;
      while (i >= 0)
      {
         if (Q[i].parent == parent && Q[i].name == mc._name)
         {
            Q.splice(i, 1);
         }
         i--;
      }
      mc.loadMovie(url);
      mc.lddfWait = true;   // effacé par le lecteur quand le fichier remplace le contenu du clip
      Q.push({ldr:this, parent:parent, name:mc._name, started:false, missing:0});
      return true;
   };
   MovieClipLoader.prototype.unloadClip = function(mc)
   {
      mc.unloadMovie();
      return true;
   };
   MovieClipLoader.prototype.getProgress = function(mc)
   {
      return {bytesLoaded:mc.getBytesLoaded(), bytesTotal:mc.getBytesTotal()};
   };
   this.createEmptyMovieClip("lddfLoads", this.getNextHighestDepth()).onEnterFrame = function()
   {
      var Q = _global.LDDF_LOADS;
      var i = 0;
      while (i < Q.length)
      {
         var e = Q[i];
         var mc = e.parent[e.name];
         var total = mc.getBytesTotal();
         if (mc._parent == undefined)
         {
            Q.splice(i, 1);
         }
         else if (total < 0)
         {
            // shortcut: fichier absent = taille -1 pendant 30 images, à revoir si un client charge ses fichiers par Internet
            e.missing++;
            if (e.missing < 30)
            {
               i++;
            }
            else
            {
               Q.splice(i, 1);
               e.ldr.broadcastMessage("onLoadError", mc, "URLNotFound", 0);
            }
         }
         else if (mc.lddfWait == true || !(total > 0))
         {
            i++;
         }
         else
         {
            // fichier de version 6 (images de sorts) : ses propres méthodes de position échouent dans jeu.swf. Pas __proto__ : LangFileLoader
            // enregistre tout ce qu'un for..in voit, donc aussi les ajouts du jeu à MovieClip.prototype
            if (!(mc instanceof MovieClip))
            {
               var names = ["getBounds", "localToGlobal", "globalToLocal", "hitTest"];
               var j = names.length;
               while (j--)
               {
                  mc[names[j]] = MovieClip.prototype[names[j]];
               }
               _global.ASSetPropFlags(mc, names, 1);
            }
            if (!e.started)
            {
               e.started = true;
               e.ldr.broadcastMessage("onLoadStart", mc);
            }
            e.ldr.broadcastMessage("onLoadProgress", mc, mc.getBytesLoaded(), total);
            if (mc.getBytesLoaded() < total)
            {
               i++;
            }
            else
            {
               Q.splice(i, 1);
               e.ldr.broadcastMessage("onLoadComplete", mc, 0);
               e.ldr.broadcastMessage("onLoadInit", mc);
            }
         }
      }
   };
}
if (_global.LDDF == undefined)
{
   _global.LDDF = new Object();
   _global.LDDF.mods = new Array();
   _global.LDDF.log = new Array();
   _global.LDDF.tickers = new Array();
   _global.LDDF.keys = new Array();
   _global.LDDF.keyLog = new Array();
   _global.LDDF.installed = false;
   _global.LDDF.keysInstalled = false;
   _global.LDDF.register = function(name, fn)
   {
      this.mods.push({name:name, fn:fn});
   };
   _global.LDDF.install = function(loader)
   {
      if (this.installed)
      {
         return undefined;
      }
      this.installed = true;
      var i = 0;
      while (i < this.mods.length)
      {
         var m = this.mods[i];
         try
         {
            m.fn(loader);
            this.log.push(m.name + ": ok");
         }
         catch (e)
         {
            this.log.push(m.name + ": ERREUR " + e);
         }
         i++;
      }
   };
   _global.LDDF.cfgNumber = function(key, def, min, max)
   {
      var n = Number(_global.LDDF_CFG[key]);
      if (isNaN(n))
      {
         n = def;
      }
      if (n < min)
      {
         n = min;
      }
      if (n > max)
      {
         n = max;
      }
      return n;
   };
   _global.LDDF.isFight = function()
   {
      var api = _global.API;
      return api != undefined && api.datacenter.Game.isFight == true;
   };
   _global.LDDF.msg = function(text)
   {
      var api = _global.API;
      if (api != undefined)
      {
         api.kernel.showMessage(undefined, "<b>[LDDF]</b> " + text, "INFO_CHAT");
      }
   };
   // --- Ticker : une fonction par frame (20 fps), désactivée si elle lève ---
   _global.LDDF.addTicker = function(name, fn)
   {
      this.tickers.push({name:name, fn:fn, dead:false});
      if (_root.lddfTick == undefined)
      {
         var t = _root.createEmptyMovieClip("lddfTick", 99980);
         t.onEnterFrame = function()
         {
            _global.LDDF.tick();
         };
      }
   };
   _global.LDDF.tick = function()
   {
      if (_global.API == undefined)
      {
         return undefined;
      }
      var i = 0;
      while (i < this.tickers.length)
      {
         var t = this.tickers[i];
         if (!t.dead)
         {
            try
            {
               t.fn();
            }
            catch (e)
            {
               t.dead = true;
               this.log.push("ticker " + t.name + ": ERREUR " + e);
            }
         }
         i++;
      }
   };
   // --- Raccourcis : traités avant ceux du client, seulement si aucun champ texte n'a le focus ---
   // fn(code, nativeBound) renvoie true si la touche est consommée (sinon le client la traite).
   _global.LDDF.addKey = function(code, name, fn)
   {
      if (isNaN(code) || code <= 0)
      {
         return undefined;
      }
      this.keys.push({code:code, name:name, fn:fn});
      if (this.keysInstalled)
      {
         return undefined;
      }
      this.keysInstalled = true;
      var P = _global.dofus.managers.KeyManager.prototype;
      _global.LDDF.origOnKeyDown = P.onKeyDown;
      P.onKeyDown = function()
      {
         var L = _global.LDDF;
         var code = Key.getCode();
         var focus = Selection.getFocus();
         var entry = {c:code, a:Key.getAscii(), f:focus, r:this._bPressedKeys[code] != undefined, u:false};
         L.keyLog.push(entry);
         if (L.keyLog.length > 12)
         {
            L.keyLog.shift();
         }
         if (!entry.r && focus == undefined && !Key.isDown(Key.CONTROL) && !Key.isDown(Key.SHIFT))
         {
            if (L.handleKey(this, code))
            {
               entry.u = true;
               this._bPressedKeys[code] = true;
               return undefined;
            }
         }
         return L.origOnKeyDown.apply(this, arguments);
      };
   };
   _global.LDDF.nativeBound = function(km, code)
   {
      var lists = [km._aNoChatShortcuts, km._aAnyTimeShortcuts];
      var j = 0;
      while (j < lists.length)
      {
         var a = lists[j];
         var i = 0;
         while (i < a.length)
         {
            if (Number(a[i].k) == code && (a[i].c == undefined || a[i].c == 0) && String(a[i].d).substr(0, 5) != "CODE_")
            {
               return true;
            }
            i++;
         }
         j++;
      }
      return false;
   };
   _global.LDDF.handleKey = function(km, code)
   {
      if (_global.API == undefined)
      {
         return false;
      }
      var bound = this.nativeBound(km, code);
      var i = 0;
      while (i < this.keys.length)
      {
         var k = this.keys[i];
         if (k.code == code)
         {
            var used = false;
            try
            {
               used = k.fn(code, bound) == true;
            }
            catch (e)
            {
               this.log.push("touche " + k.name + ": ERREUR " + e);
            }
            if (used)
            {
               return true;
            }
         }
         i++;
      }
      return false;
   };
   _global.LDDF.origInitCore = _global.dofus.DofusLoader.prototype.initCore;
   _global.dofus.DofusLoader.prototype.initCore = function()
   {
      var r = _global.LDDF.origInitCore.apply(this, arguments);
      _global.LDDF.install(this);
      return r;
   };
}
