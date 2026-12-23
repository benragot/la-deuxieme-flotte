// Sonde de la visée et de la barre de sorts (28-cell-aim.as, 27-self-cast.as) dans le vrai lecteur : faux jeu (cases, dessins, sort) aux mêmes noms que le client, vraie souris.
// Le jeu note la case sous la souris à chaque clic (« CLIC ») et le lancer reçu (« LANCE ») : ils doivent être identiques.
// Compilée et jouée par scripts/test-launcher.py (sonde-swf, visee) dans .github/workflows/en-ligne.yml.
if (_global.started != true)
{
   _global.started = true;
   _global.lines = new Array();
   _global.say = function(t)
   {
      if (_global.ok == true)
      {
         _global.S.send(t);
      }
      else
      {
         _global.lines.push(t);
      }
   };
   _global.S = new XMLSocket();
   _global.S.onConnect = function(success)
   {
      _global.ok = success;
      var i = 0;
      while (i < _global.lines.length)
      {
         _global.S.send(_global.lines[i]);
         i++;
      }
   };
   _global.S.connect("127.0.0.1",4444);
   //NOYAU
   Stage.scaleMode = "noScale";
   Stage.align = "TL";
   // --- classes, comme ank.battlefield et dofus : gestionnaires posés sur le prototype (InteractionHandler#setEnabledProtoAll) ---
   _global.classe = function()
   {
      var f = function()
      {
      };
      f.prototype.__proto__ = MovieClip.prototype;
      return f;
   };
   _global.actif = function(p, oui)
   {
      if (oui)
      {
         p.onRelease = p._release;
         p.onRollOver = p._rollOver;
         p.onRollOut = p.onReleaseOutside = p._rollOut;
      }
      else
      {
         delete p.onRelease;
         delete p.onRollOver;
         delete p.onRollOut;
         delete p.onReleaseOutside;
      }
   };
   _global.ank = {battlefield:{Constants:{INTERACTION_SPRITE_NONE:9, INTERACTION_SPRITE_RELEASE_OVER_OUT:12}, mc:{Sprite:classe(), InteractiveObject:classe(), Cell:classe()}}};
   var SP = _global.ank.battlefield.mc.Sprite.prototype;
   SP._release = function()
   {
      _global.API.gfx.onSpriteRelease(this);
   };
   SP._rollOver = function()
   {
      _global.API.gfx.onSpriteRollOver(this);
   };
   SP._rollOut = function()
   {
      _global.API.gfx.onSpriteRollOut(this);
   };
   var CP = _global.ank.battlefield.mc.Cell.prototype;
   CP._release = function()
   {
      _global.API.gfx.onCellRelease(this);
   };
   CP._rollOver = function()
   {
      _global.API.gfx.onCellRollOver(this);
   };
   CP._rollOut = function()
   {
      _global.API.gfx.onCellRollOut(this);
   };
   actif(SP, true);
   actif(CP, true);
   _global.dofus = {datacenter:{Game:classe()}, graphics:{battlefield:{DofusBattlefield:classe()}, gapi:{controls:{MouseShortcuts:classe(), timeline:{TimelineItem:classe()}}}}};
   _global.dofus.datacenter.Game.prototype.setInteractionType = function(t)
   {
      this.interactionType = t == "spell" ? 2 : (t == "cc" ? 3 : 1);
   };
   var B = _global.dofus.graphics.battlefield.DofusBattlefield.prototype;
   B.setInteraction = function(n)
   {
      _global.actif(_global.ank.battlefield.mc.Sprite.prototype, n == 12);
   };
   B.onCellRollOver = function(mc)
   {
      _global.API.datacenter.Basics.gfx_canLaunch = _global.API.datacenter.Game.interactionType > 1;
   };
   B.onCellRollOut = function(mc)
   {
      _global.API.datacenter.Basics.gfx_canLaunch = false;
   };
   B.onCellRelease = function(mc)
   {
      var G = _global.API.datacenter.Game;
      if (G.interactionType == 1)
      {
         _global.say("MARCHE " + mc.num);
         return undefined;
      }
      if (_global.API.datacenter.Basics.gfx_canLaunch)
      {
         _global.say("LANCE " + G.interactionType + " " + mc.num + _global.API.datacenter.Player.currentUseObject.nom);
      }
      G.setInteractionType("move");
   };
   B.onSpriteRelease = function(mc)
   {
      if (_global.API.datacenter.Game.interactionType == 1)
      {
         _global.say("FICHE " + mc.data.id);
         return undefined;
      }
      this.onCellRelease(_root.cells["c" + mc.data.cellNum]);
   };
   B.onSpriteRollOver = function(mc)
   {
      this.onCellRollOver(_root.cells["c" + mc.data.cellNum]);
      (new Color(mc)).setTransform({ra:60, rb:102, ga:60, gb:102, ba:60, bb:102});
      // nom au-dessus de la tête (TextOverHead)
      var h = _root.heads.createEmptyMovieClip("h", 1);
      h._x = mc._x - 40;
      h._y = mc._y - 50;
      h.beginFill(0, 70);
      h.moveTo(0, 0);
      h.lineTo(80, 0);
      h.lineTo(80, 20);
      h.lineTo(0, 20);
      h.endFill();
      h.createTextField("t", 3, 0, 0, 80, 20);
      h.t.selectable = false;
      h.t.text = mc.data.id + " (120)";
   };
   B.onSpriteRollOut = function(mc)
   {
      this.onCellRollOut(_root.cells["c" + mc.data.cellNum]);
      (new Color(mc)).setTransform({ra:100, rb:0, ga:100, gb:0, ba:100, bb:0});
      _root.heads.h.removeMovieClip();
   };
   // --- carte : 14 rangées de 11 cases en losange, sous les dessins ---
   _root.createEmptyMovieClip("cells", 10);
   _root.createEmptyMovieClip("sprites", 20);
   _root.createEmptyMovieClip("heads", 30);
   var g = new Object();
   g.__proto__ = B;
   g.api = new Object();
   _global.API = {gfx:g, datacenter:{Game:new Object(), Sprites:new Object(), Basics:new Object(), Player:{isCurrentPlayer:true, data:{cellNum:45}}}};
   g.api = _global.API;
   _global.API.datacenter.Game.__proto__ = _global.dofus.datacenter.Game.prototype;
   _global.API.datacenter.Game.interactionType = 1;
   _global.API.datacenter.Game.isRunning = true;
   _global.API.datacenter.Sprites.getItemAt = function(id)
   {
      return _global.persos[id];
   };
   _global.persos = new Object();
   g.mapHandler = new Object();
   g.mapHandler.getCellData = function(num)
   {
      for (var k in _global.persos)
      {
         if (_global.persos[k].cellNum == num)
         {
            return {spriteOnID:k, mc:_root.cells["c" + num]};
         }
      }
      return {mc:_root.cells["c" + num]};
   };
   var n = 0;
   while (n < 154)
   {
      var c = _root.cells.createEmptyMovieClip("c" + n, n + 1);
      var j = Math.floor(n / 11);
      c._x = 80 + (n % 11) * 53 + (j % 2) * 26.5;
      c._y = 180 + j * 13.5;
      c.beginFill(n % 2 ? 13421772 : 15658734, 100);
      c.moveTo(-26.5, 0);
      c.lineTo(0, -13.5);
      c.lineTo(26.5, 0);
      c.lineTo(0, 13.5);
      c.lineTo(-26.5, 0);
      c.endFill();
      c.__proto__ = CP;
      c.num = n;
      n++;
   }
   // icone.swf : carré de 60 px en (-20,-10) dans un fichier de version 6 ; ici, corps de 60 px au-dessus des pieds, agrandi par taille
   _global.ml = new MovieClipLoader();
   _global.pose = function(d, num)
   {
      d.cellNum = num;
      d.mc._x = _root.cells["c" + num]._x;
      d.mc._y = _root.cells["c" + num]._y;
   };
   _global.perso = function(id, num, taille)
   {
      var s = _root.sprites.createEmptyMovieClip("sprite" + id, _root.sprites.getNextHighestDepth());
      s.__proto__ = _global.ank.battlefield.mc.Sprite.prototype;
      var d = {id:id, mc:s, isVisible:true, hasParent:false};
      s.data = d;
      _global.persos[id] = d;
      s.createEmptyMovieClip("_mcXtraBack", 10);
      s.createEmptyMovieClip("_mcGfx", 20);
      s._mcGfx._x = -10;
      s._mcGfx._y = -40;
      s._xscale = s._yscale = taille;
      _global.pose(d, num);
      _global.ml.loadClip("icone.swf", s._mcGfx);
   };
   perso("moi", 45, 100);
   perso("gros", 125, 200);
   perso("petit", 49, 100);
   perso("allie", 130, 100);
   // Barre de sorts dans un fichier de version 8, comme core.swf ; cases montées comme ank.gapi.controls.Container
   // comme GameManager#switchToSpellLaunch
   _global.vise = function(type, sort)
   {
      _global.API.datacenter.Player.currentUseObject = sort;
      _global.API.datacenter.Game.setInteractionType(type);
      _global.API.datacenter.Basics.gfx_canLaunch = false;
      // comme DofusCore#forceMouseOver : un bouton posé sous la souris, qui s'enlève dès qu'il est survolé : la case est survolée de nouveau
      var f = _root.createEmptyMovieClip("_mcForceOver", 1000);
      f._x = _root._xmouse;
      f._y = _root._ymouse;
      f.beginFill(0, 0);
      f.moveTo(-5, -5);
      f.lineTo(5, -5);
      f.lineTo(5, 5);
      f.lineTo(-5, 5);
      f.endFill();
      f.onRollOver = f.onRollOut = function()
      {
         this.removeMovieClip();
      };
   };
   _global.API.kernel = {GameManager:{switchToSpellLaunch:function(sort)
   {
      _global.vise("spell", sort);
   }}};
   _global.API.ui = {getUIComponent:function()
   {
      return {_msShortcuts:_global.ms};
   }};
   var M = _global.dofus.graphics.gapi.controls.MouseShortcuts.prototype;
   M.click = function(e)
   {
      _global.vise("spell", e.target.contentData);
   };
   _global.caseSort = function(n, nom)
   {
      var c = _global.ms.createEmptyMovieClip("_ctr" + n, n);
      c._x = 40 + 60 * n;
      c.contentData = {name:nom, nom:" " + nom};
      c.evenement = function(type)
      {
         if (type == "click")
         {
            _global.ms.click({target:this});
         }
         else if (type == "drag")
         {
            _global.say("GLISSE " + this.contentData.name);
         }
         else
         {
            _global.bulle = type == "over" ? this.contentData.name : "";
         }
      };
      var h = c.createEmptyMovieClip("_mcHighlight", 100);
      h.beginFill(16711680, 60);
      h.lineTo(30, 0);
      h.lineTo(30, 5);
      h.lineTo(0, 5);
      h.endFill();
      h._visible = false;
      var m = c.createEmptyMovieClip("_mcInteraction", 0);
      m.beginFill(255, 100);
      m.lineTo(30, 0);
      m.lineTo(30, 30);
      m.lineTo(0, 30);
      m.endFill();
      m.trackAsMenu = true;
      m.onRelease = function()
      {
         if (getTimer() - this._parent._nLastClickTime < 250)
         {
            _global.say("DOUBLE");
         }
         else
         {
            var c = this._parent;
            setTimeout(function()
            {
               c.evenement("click");
            }, 250);
         }
         this._parent._sLastMouseAction = "Release";
         this._parent._nLastClickTime = getTimer();
      };
      m.onPress = function()
      {
         this._parent._sLastMouseAction = "Press";
      };
      m.onRollOver = m.onDragOver = function()
      {
         this._parent._mcHighlight._visible = true;
         this._parent._sLastMouseAction = "RollOver";
         this._parent.evenement("over");
      };
      m.onRollOut = function()
      {
         this._parent._mcHighlight._visible = false;
         this._parent._sLastMouseAction = "RollOver";
         this._parent.evenement("out");
      };
      m.onDragOut = function()
      {
         this._parent._mcHighlight._visible = false;
         if (this._parent._sLastMouseAction == "Press")
         {
            this._parent.evenement("drag");
         }
         this._parent._sLastMouseAction = "DragOut";
         this._parent.evenement("out");
      };
   };
   _global.mlb = new MovieClipLoader();
   var lb = new Object();
   lb.onLoadInit = function(mc)
   {
      _global.ms = mc.createEmptyMovieClip("ms", 50);
      _global.ms.__proto__ = _global.dofus.graphics.gapi.controls.MouseShortcuts.prototype;
      _global.ms.currentTab = "Spells";
      _global.caseSort(1, "boost");
      _global.caseSort(2, "feu");
   };
   _global.mlb.addListener(lb);
   var barre = _root.createEmptyMovieClip("barre", 40);
   barre._x = 100;
   barre._y = 420;
   _global.mlb.loadClip("icone8.swf", barre.createEmptyMovieClip("c", 1));
   _global.LDDF = {register:function(name, fn)
   {
      fn();
   }, log:{push:function(s)
   {
      _global.say(s);
   }}, addTicker:function(name, fn)
   {
      _root.createEmptyMovieClip("ticker", 50).onEnterFrame = fn;
   }};
   //MOD
   // écran large : _root agrandi et décalé
   _root._x = 10;
   _root._xscale = _root._yscale = 105;
   // --- touches : a sort, c corps à corps, b le petit monstre marche, d invocation pendant la visée, e fin du tour, f fin du combat,
   // t les deux reprennent, q bulle d'aide affichée ---
   var kl = new Object();
   kl.onKeyDown = function()
   {
      var k = Key.getCode();
      var G = _global.API.datacenter.Game;
      if (k == 65 || k == 67)
      {
         _global.vise(k == 65 ? "spell" : "cc", {nom:""});
      }
      if (k == 69 || k == 70)
      {
         // comme GameManager#clearSpellLaunch
         delete _global.API.datacenter.Player.currentUseObject;
         _global.API.datacenter.Player.isCurrentPlayer = k != 69;
         G.isRunning = k != 70;
         G.setInteractionType("move");
      }
      if (k == 84)
      {
         _global.API.datacenter.Player.isCurrentPlayer = G.isRunning = true;
      }
      if (k == 81)
      {
         _global.say("BULLE " + _global.bulle);
      }
      if (k == 66)
      {
         _global.pose(_global.persos.petit, _global.persos.petit.cellNum == 49 ? 51 : 49);
      }
      if (k == 68)
      {
         _global.perso("invocation", 106, 100);
      }
   };
   Key.addListener(kl);
   _root.onMouseDown = function()
   {
      var i = 0;
      var num = -1;
      while (i < 154)
      {
         var c = _root.cells["c" + i];
         if (Math.abs(_root._xmouse - c._x) / 26.5 + Math.abs(_root._ymouse - c._y) / 13.5 < 1)
         {
            num = i;
         }
         i++;
      }
      _global.say("CLIC " + _global.API.datacenter.Game.interactionType + " " + num);
   };
   setTimeout(function()
   {
      _global.say("PRET");
   },4000);
}
