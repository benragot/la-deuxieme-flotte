if (_global.started != true)
{
   _global.started = true;
   _global.lines = new Array();
   _global.say = function(t) { if (_global.ok == true) { _global.S.send(t); } else { _global.lines.push(t); } };
   _global.S = new XMLSocket();
   _global.S.onConnect = function(success) { _global.ok = success; var i = 0; while (i < _global.lines.length) { _global.S.send(_global.lines[i]); i++; } };
   _global.S.connect("127.0.0.1",4444);
   //NOYAU
   Stage.scaleMode = "noScale";
   Stage.align = "TL";
   _global.ev = function(mc, quoi, e) { _global.say("EV " + mc.n + " " + quoi + " " + e); };
   _global.cellProto = function() { var p = new Object(); p.__proto__ = MovieClip.prototype; p._release = function() { _global.ev(this, this.quoi, "release"); }; p._rollOver = function() { _global.ev(this, this.quoi, "over"); }; p._rollOut = function() { _global.ev(this, this.quoi, "out"); }; return p; };
   _global.on = function(p) { p.onRelease = p._release; p.onRollOver = p._rollOver; p.onRollOut = p.onReleaseOutside = p._rollOut; };
   _global.off = function(p) { delete p.onRelease; delete p.onRollOver; delete p.onRollOut; delete p.onReleaseOutside; };
   _global.ml = new MovieClipLoader();
   _root.createEmptyMovieClip("cells",10);
   _root.createEmptyMovieClip("sprites",20);
   _root.createEmptyMovieClip("heads",30);
   _global.CP = cellProto();
   _global.CP._rollOver = function() { _global.ev(this, "case", "over"); if (this.n == 13) { var h = _root.heads.createEmptyMovieClip("h", 1); h._x = this._x; h._y = this._y; h.beginFill(0, 70); h.moveTo(0,0); h.lineTo(60,0); h.lineTo(60,40); h.lineTo(0,40); h.endFill(); h.createTextField("t",3,0,0,60,40); h.t.selectable = false; h.t.text = "Monstre (120)"; }
      if (this.n == 14) { (new Color(_root.sprites.s14)).setTransform({ra:60,rb:102,ga:60,gb:102,ba:60,bb:102}); } };
   on(_global.CP);
   _global.P = new Array();
   _global.sprite = function(n)
   {
      var s = _root.sprites.createEmptyMovieClip("s" + n, n + 1);
      s.__proto__ = _global.P[n];
      s.n = n; s.quoi = "sprite";
      s._x = 20 + (n % 10) * 70 + 20; s._y = 60 + Math.floor(n / 10) * 100;
      s.createEmptyMovieClip("bas",10);
      s.createEmptyMovieClip("gfx",20);
      s.createEmptyMovieClip("haut",30);
      _global.ml.loadClip("icone.swf", s.gfx);
   };
   var n = 0;
   while (n < 16)
   {
      var c = _root.cells.createEmptyMovieClip("c" + n, n + 1);
      c._x = 20 + (n % 10) * 70; c._y = 60 + Math.floor(n / 10) * 100;
      c.beginFill(16711680,100); c.moveTo(0,0); c.lineTo(60,0); c.lineTo(60,40); c.lineTo(0,40); c.lineTo(0,0); c.endFill();
      c.__proto__ = _global.CP; c.n = n; c.quoi = "case";
      _global.P[n] = cellProto();
      if (n != 5) { on(_global.P[n]); }
      if (n != 2 && n != 12 && n != 13) { sprite(n); }
      n++;
   }
   setTimeout(function()
   {
      var P = _global.P; var R = _root.sprites;
      _global.off(P[1]);
      _global.off(P[2]); _global.sprite(2);
      R.s3.createEmptyMovieClip("vide",40); R.s3.hitArea = R.s3.vide;
      _global.off(P[4]); R.s4.enabled = false;
      _global.off(P[6]); R.s6.onRelease = function() {}; delete R.s6.onRelease;
      _global.off(P[7]); R.s7.createEmptyMovieClip("vide",40); R.s7.hitArea = R.s7.vide;
      _global.off(P[10]); _global.on(P[10]); _global.off(P[10]);
      _global.off(P[11]); _global.on(P[11]);
      _global.off(P[14]);
      _global.off(_global.CP); _global.on(_global.CP);
      _global.off(P[15]); _root.sprites.s15.gfx.enabled = false;
      _global.say("PRET");
   },4000);
   var kl = new Object();
   kl.onKeyDown = function() { var k = Key.getCode(); _global.say("touche " + k); if (k == 65) { _global.off(_global.P[8]); } if (k == 66) { _global.off(_global.P[9]); } };
   Key.addListener(kl);
   _root.onMouseDown = function() { _global.say("CLIC " + Math.round(_root._xmouse) + "," + Math.round(_root._ymouse)); };
}
