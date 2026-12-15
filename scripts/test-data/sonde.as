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
   _global._level0 = this;
   _global.say("global=" + (_level0 == this) + " " + typeof _level0);
   delete _global._level0;
   this._level0 = this;
   _global.say("timeline=" + (_level0 == this) + " " + typeof _level0);
   _global.say("eval=" + (eval("_level0") == this) + " chemin=" + (eval("_level0._url") == this._url));
   _level0.essai = 7;
   _global.say("level0.essai=" + this.essai);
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
   var lc = new LocalConnection();
   lc.rc = function()
   {
      _global.say("droit=" + Math.round(_root._xmouse) + "," + Math.round(_root._ymouse));
   };
   _global.say("rc=" + _root.rc);
   lc.connect(_root.rc);
   _global.lc = lc;
   _root.createEmptyMovieClip("child",20);
   var ml = new MovieClipLoader();
   var l2 = new Object();
   l2.onLoadInit = function(mc)
   {
      _global.say("enfant=chargé");
   };
   l2.onLoadError = function(mc, e)
   {
      _global.say("enfant=erreur " + e);
   };
   ml.addListener(l2);
   _global.ml = ml;
   ml.loadClip("loader.swf",_root.child);
   setTimeout(function()
   {
      _global.say("quitte");
      fscommand("quit","");
   },14000);
   setInterval(function()
   {
      _global.say("texte=" + _root.tf.text);
   },2000);
}
