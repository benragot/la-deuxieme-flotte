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
   _global.cellProto = function() { var p = new Object(); p.__proto__ = MovieClip.prototype; p._release = function() { _global.ev(this, this.quoi, "release"); if (this.quoi == "case" && this.n == 14) { delete _root.sprites.s14.hitArea; _root.sprites.s14.hitArea = undefined; } if (this.quoi == "case" && this.n == 15) { delete _global.P[15].hitArea; } }; p._rollOver = function() { _global.ev(this, this.quoi, "over"); }; p._rollOut = function() { _global.ev(this, this.quoi, "out"); }; return p; };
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
      if (true) { on(_global.P[n]); }
      if (n != 5 && n != 6 && n != 12 && n != 13) { sprite(n); }
      n++;
   }
   setTimeout(function()
   {
      var P = _global.P; var R = _root.sprites;
      _root.createEmptyMovieClip("vide",99979);
      var V = _root.vide; _global.V = V;
      P[1].hitArea = V;
      P[2].hitArea = V; delete P[2].hitArea;
      R.s3.hitArea = V; delete R.s3.hitArea;
      R.s4.hitArea = V; R.s4.hitArea = undefined;
      P[5].hitArea = V; _global.sprite(5);
      P[6].hitArea = V; _global.sprite(6); delete P[6].hitArea;
      R.s7.hitArea = V; R.s7.hitArea = null;
      _global.say("PRET");
   },4000);
   var kl = new Object();
   kl.onKeyDown = function() { var k = Key.getCode(); _global.say("touche " + k); if (k == 65) { _global.P[8].hitArea = _global.V; } if (k == 66) { _global.P[9].hitArea = _global.V; } if (k == 67) { _root.sprites.s10.hitArea = _global.V; } if (k == 68) { _root.sprites.s11.hitArea = _global.V; } if (k == 69) { _root.sprites.s14.hitArea = _global.V; } if (k == 70) { _global.P[15].hitArea = _global.V; } };
   Key.addListener(kl);
   _root.onMouseDown = function() { _global.say("CLIC " + Math.round(_root._xmouse) + "," + Math.round(_root._ymouse)); };
}
