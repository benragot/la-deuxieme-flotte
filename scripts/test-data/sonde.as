// Sonde (scripts/test-data/sonde.swf, AS2, version 8 comme loader.swf) : rapporte par XMLSocket (127.0.0.1:4444) ce que le jeu
// utilise du lecteur, pour comparer le jeu lancé seul et dans jeu.swf (scripts/patch-client-rightclick.py). Recompiler :
// FFDEC_JAR=<projet>/tools/ffdec/ffdec-cli.jar JAVA=/opt/homebrew/opt/openjdk@17/bin/java python3 -I scripts/test-launcher.py sonde-swf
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
   _global.say("url=" + _root._url);
   _global.say("level0=" + (_level0 == this) + " type=" + typeof _level0 + " url0=" + _level0._url + " root=" + (_root == this) + " cible=" + this._target);
   //NOYAU
   Stage.scaleMode = "noScale";
   Stage.align = "TL";
   _global.say("stage=" + Stage.width + "x" + Stage.height + " " + Stage.scaleMode);
   var so = SharedObject.getLocal("sonde");
   so.data.n = so.data.n == undefined ? 1 : so.data.n + 1;
   so.flush();
   _global.say("so=" + so.data.n);
   fscommand("trapallkeys","true");
   _root.createTextField("tf",10,10,10,300,30);
   _root.tf.type = "input";
   _root.tf.border = true;
   Selection.setFocus(_root.tf);
   _global.say("focus=" + (eval(Selection.getFocus()) == _root.tf));
   var kl = new Object();
   kl.onKeyDown = function()
   {
      _global.say("touche=" + Key.getCode());
   };
   Key.addListener(kl);
   var sl = new Object();
   sl.onResize = function()
   {
      _global.say("taille=" + Stage.width + "x" + Stage.height);
   };
   Stage.addListener(sl);
   _root.onMouseDown = function()
   {
      _global.say("clic=" + Math.round(_root._xmouse) + "," + Math.round(_root._ymouse));
   };
   _global.say("rc=" + _root.rc);
   // Ce que le jeu demande à une icône chargée (ank.gapi.controls.Loader, MouseShortcuts), _root décalé comme en écran large.
   // icone.swf : carré de 60 px en (-20,-10), 3 Mo de vide, version 6 ; V = 1 posé par sa première image.
   _global.mesure = function(mc, e)
   {
      var b = mc.getBounds();
      var p = {x:0, y:0};
      mc.localToGlobal(p);
      var o = mc.transform;
      (new Color(mc)).setTransform({ra:50, rb:0, ga:50, gb:0, ba:50, bb:0});
      var gris = o.colorTransform.redMultiplier;
      (new Color(mc)).setTransform({ra:100, rb:0, ga:100, gb:0, ba:100, bb:0});
      // comme LangFileLoader, qui enregistre tout ce qu'il voit
      MovieClip.prototype.ajoutDuJeu = 1;
      var cles = "";
      for (var k in mc)
      {
         cles += k;
      }
      delete MovieClip.prototype.ajoutDuJeu;
      var q = mc.getBounds(mc._parent._parent);
      _global.say(e + " large=" + mc._width + " parent=" + q.xMin + "," + q.yMin + " cles=" + cles + " chemin=" + (eval(String(mc)) == mc) + " nom=" + _global.noms[mc] + " enfant=" + typeof mc.createEmptyMovieClip("k", 5));
      _global.say(e + " V=" + mc.V + " bords=" + b.xMin + "," + b.yMin + "," + b.xMax + "," + b.yMax + " position=" + p.x + "," + p.y + " couleur=" + gris + "," + o.colorTransform.redMultiplier + " clic=" + mc._parent.hitTest(110, 110, true) + "," + mc._parent.hitTest(20, 20, true));
   };
   // Ce que le jeu demande au lecteur, sur un clip à chaque profondeur de chargement (pas à l'intérieur d'un fichier
   // de version 6 : ses clips internes répondent mal dans jeu.swf, et le jeu n'interroge que le clip chargé) : les lignes API doivent être les mêmes avec et sans jeu.swf
   _global.api = function(nom, c)
   {
      var bornes = function(b)
      {
         return " " + Math.round(b.xMin) + "," + Math.round(b.yMin) + "," + Math.round(b.xMax) + "," + Math.round(b.yMax);
      };
      var s = "API " + nom + " bornes" + bornes(c.getBounds()) + bornes(c.getBounds(c)) + bornes(c.getBounds(c._parent)) + bornes(c.getBounds(_root)) + bornes(c.getBounds(_root.autre));
      var b = c.getBounds();
      var p = {x:(b.xMin + b.xMax) / 2, y:(b.yMin + b.yMax) / 2};
      c.localToGlobal(p);
      s += " global " + Math.round(p.x) + "," + Math.round(p.y);
      var q = {x:p.x, y:p.y};
      c.globalToLocal(q);
      s += " local " + Math.round(q.x) + "," + Math.round(q.y);
      _root.globalToLocal(p);
      s += " touche " + c.hitTest(p.x, p.y, false) + c.hitTest(p.x, p.y, true) + c.hitTest(p.x, p.y) + c.hitTest(p.x + 300, p.y, false) + c.hitTest(p.x + 300, p.y, true) + c.hitTest(_root.autre) + c.hitTest(c._parent);
      _global.say(s);
      s = "API " + nom + " taille " + c._width + "x" + c._height;
      p = {x:c._xmouse, y:c._ymouse};
      c.localToGlobal(p);
      q = {x:_root._xmouse, y:_root._ymouse};
      _root.localToGlobal(q);
      s += " souris " + (Math.abs(p.x - q.x) < 2 && Math.abs(p.y - q.y) < 2);
      (new Color(c)).setTransform({ra:50, rb:9, ga:50, gb:0, ba:50, bb:0});
      var k = (new Color(c)).getTransform();
      s += " couleur " + k.ra + "," + k.rb + "," + c.transform.colorTransform.redMultiplier;
      (new Color(c)).setTransform({ra:100, rb:0, ga:100, gb:0, ba:100, bb:0});
      s += " matrice " + c.transform.matrix.tx + "," + c.transform.concatenatedMatrix.a;
      s += " cible " + c._target + " " + (eval(String(c)) == c) + (eval(c._target) == c) + " " + (c instanceof MovieClip);
      var e = c.createEmptyMovieClip("enfant", 90);
      var g = c.createEmptyMovieClip("autre", 91);
      e.swapDepths(g);
      s += " enfants " + e.getDepth() + "," + g.getDepth() + "," + c.getNextHighestDepth() + "," + (c.getInstanceAtDepth(91) == e) + "," + (c.enfant == e);
      e.createTextField("tf", 1, 0, 0, 50, 20);
      e.tf.type = "input";
      var avant = eval(Selection.getFocus());
      Selection.setFocus(e.tf);
      s += " focus " + (eval(Selection.getFocus()) == e.tf) + "," + eval(Selection.getFocus())._parent._name;
      Selection.setFocus(avant);
      e.removeMovieClip();
      g.removeMovieClip();
      s += " " + typeof c.enfant + "," + (c._parent[c._name] == c);
      _global.say(s);
   };
   _global.apis = function()
   {
      var mc = _root.barre.c;
      api("racine", _root.autre);
      api("charge", mc);
      api("dedans", mc.fond);
      api("case", mc.ms._ctr1);
      api("charge2", mc.hote.c);
   };
   // Le vrai 27-self-cast.as, sur une case de sort montée comme ank.gapi.controls.Container, au-dessus d'un bouton (cases de la carte)
   _global.bouton = function(mc, nom, x, y)
   {
      mc._x = x;
      mc._y = y;
      mc.beginFill(255, 100);
      mc.lineTo(40, 0);
      mc.lineTo(40, 40);
      mc.lineTo(0, 40);
      mc.endFill();
      mc.onRelease = function()
      {
         _global.say("gauche=" + nom);
      };
   };
   bouton(_root.createEmptyMovieClip("autre", 30), "autre", 100, 200);
   _global.installe = function(mc)
   {
      bouton(mc.createEmptyMovieClip("fond", 40), "fond", 200, 100);
      var hote = mc.createEmptyMovieClip("hote", 60);
      hote._x = 100;
      hote._y = 200;
      hote._xscale = 50;
      _global.ml.loadClip("icone.swf", hote.createEmptyMovieClip("c", 1));
      _global.dofus = {graphics:{gapi:{controls:{MouseShortcuts:function() {}}}}};
      var M = _global.dofus.graphics.gapi.controls.MouseShortcuts.prototype;
      M.click = function()
      {
         _global.say("sort vise");
      };
      var ms = mc.createEmptyMovieClip("ms", 50);
      ms.currentTab = "Spells";
      var ctr = ms.createEmptyMovieClip("_ctr1", 1);
      ctr._x = 200;
      ctr._y = 100;
      ctr.contentData = {name:"boost"};
      ctr.dispatchEvent = function(e)
      {
         if (e.type == "click")
         {
            this._parent.click({target:this});
         }
      };
      ctr.createEmptyMovieClip("_mcHighlight", 100)._visible = false;
      var mi = ctr.createEmptyMovieClip("_mcInteraction", 0);
      bouton(mi, "", 0, 0);
      mi.trackAsMenu = true;
      mi.onRelease = function()
      {
         this._parent.dispatchEvent({type:"click"});
         this._parent._nLastClickTime = getTimer();
      };
      mi.onRollOver = function()
      {
         this._parent._mcHighlight._visible = true;
      };
      mi.onRollOut = function()
      {
         this._parent._mcHighlight._visible = false;
         _global.say("sortie");
      };
      ms.__proto__ = M;
      var P = {isCurrentPlayer:true, data:{cellNum:7}};
      var B = new Object();
      _global.API = {datacenter:{Game:{isRunning:true}, Player:P, Basics:B}, ui:{getUIComponent:function() { return {_msShortcuts:ms}; }},
         kernel:{GameManager:{switchToSpellLaunch:function(s) { P.currentUseObject = s; }}},
         gfx:{mapHandler:{getCellData:function(n) { return {mc:n}; }}, onCellRollOver:function() { B.gfx_canLaunch = true; },
            onCellRelease:function(n) { _global.say("sort sur soi, case " + n); }}};
      _global.LDDF = {log:{push:function(s) { _global.say(s); }}, register:function(n, f) { f(); }, addTicker:function(n, f)
      {
         _root.createEmptyMovieClip("ticker", _root.getNextHighestDepth()).onEnterFrame = f;
      }};
      //CLIC_DROIT
   };
   _global.ml = new MovieClipLoader();
   var l2 = new Object();
   l2.onLoadInit = function(mc)
   {
      _global.mesure(mc, mc._parent._name);
      if (mc._parent._name == "hote")
      {
         bouton(mc.createEmptyMovieClip("essai", 3), "essai", 10, 20);
         setTimeout(_global.apis, 3000);
      }
      if (mc._parent._name == "barre")
      {
         _global.installe(mc);
      }
   };
   l2.onLoadError = function(mc, e)
   {
      _global.say(mc._parent._name + "=" + e);
   };
   _global.ml.addListener(l2);
   _global.noms = new Object();
   _global.charge = function(nom, url)
   {
      var h = _root[nom] == undefined ? _root.createEmptyMovieClip(nom, _root.getNextHighestDepth()) : _root[nom];
      h._x = h._y = 100;
      var c = h.createEmptyMovieClip("c", 1);
      _global.noms[c] = 1;   // comme GlobalSpriteHandler (coiffes, capes) : le nom du clip sert de clé, il ne doit pas changer
      _global.ml.loadClip(url, c);
   };
   _root._x = 50;
   _root._xscale = _root._yscale = 200;
   charge("icone", "icone.swf");
   charge("absente", "absent.swf");
   charge("barre", "icone8.swf");
   charge("supprimee", "icone.swf");
   _root.supprimee.removeMovieClip();
   charge("rechargee", "absent.swf");
   charge("rechargee", "icone.swf");
   // 60 chargements d'un coup : la première image de chaque fichier est exécutée avant onLoadInit
   _global.serie = 0;
   var l3 = new Object();
   l3.onLoadInit = function(mc)
   {
      _global.serie += mc.V;
      if (_global.serie == 60)
      {
         _global.say("serie=60");
      }
   };
   _global.ml3 = new MovieClipLoader();
   _global.ml3.addListener(l3);
   var n = 0;
   while (n < 60)
   {
      _global.ml3.loadClip("icone.swf", _root.createEmptyMovieClip("s" + n, _root.getNextHighestDepth()));
      n++;
   }
   // ServersManager (cartes, documents) : un clip de plus à chaque carte, toujours du même nom ; 3 et 4 : même nom de parent (reboot)
   _global.carte = function(n)
   {
      var l = new Object();
      l.onLoadInit = function(mc)
      {
         _global.say("carte" + n + "=" + mc.V);
         if (n == 1)
         {
            _global.ml4.unloadClip(mc);
         }
         if (n < 4)
         {
            _global.carte(n + 1);
         }
      };
      _global.ml4 = new MovieClipLoader();
      _global.ml4.addListener(l);
      var h = n < 3 ? _root : _root.createEmptyMovieClip("modules", _root.getNextHighestDepth());
      _global.ml4.loadClip("icone.swf", h.createEmptyMovieClip("carte", h.getNextHighestDepth()));
   };
   carte(1);
   setTimeout(function()
   {
      _root._xscale = _root._yscale = 150;
   },3000);
   setTimeout(function()
   {
      _global.say("quitte");
      fscommand("quit","");
   },22000);
   setInterval(function()
   {
      _global.say("texte=" + _root.tf.text);
   },2000);
}
