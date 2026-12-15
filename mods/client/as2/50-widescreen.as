// @flag MOD_WIDESCREEN
// Disposition large et ADAPTATIVE : la scène passe en "noScale" ; à chaque changement de taille de fenêtre,
// le jeu natif (742x556) est mis à l'échelle pour remplir toute la hauteur (_root._xscale/_yscale) et la largeur
// restante devient la colonne de gauche (_root._x). Plus de bandes noires, quel que soit le format d'écran
// (16/9, 16/10 du MacBook…). Si la colonne est plus étroite que WIDESCREEN_LEFT, son contenu est réduit
// (texte plus petit, au plus ×0,5) pour garder une largeur utile ; sous WIDESCREEN_MIN_LEFT, bandes en haut/bas.
// L'en-tête de loader.swf (scripts/patch-client-stage.py, 742 + WIDESCREEN_LEFT) ne fixe que la fenêtre initiale.
// La colonne reçoit :
//   - en haut : le journal de combat (messages "INFO_FIGHT_CHAT" de GameActions), WIDESCREEN_FIGHT_CHAT_PCT % ;
//   - en bas  : le chat natif (_cChat du Banner) redimensionné, filtres et saisie compris.
// La place libérée dans le bandeau (ancien chat, x 0-350, y 432-556) reçoit, EN COMBAT seulement :
//   - le panneau d'effets du combattant choisi (clic sur un portrait de la frise ; défaut : mon personnage),
//     même liste que la fenêtre native PlayerInfos (EffectsManager.getEffects, rendu UI_PlayerInfosEffectsItem) ;
//   - la barre de raccourcis en plus native (MovableContainerBar, positions 15-23) en grille 3x3 fixe.
// Géométrie native relevée dans core.swf (symbole UI_Banner) : _cChat (0,432), _txtConsole (23,541),
// _btnHelp (0,537), fond de saisie (-7.5,536) 430x21, cercle à partir de x=353. Le clip "MASK" du cœur
// (cadre opaque autour de 0-742) est neutralisé à gauche, sinon il couvrirait la colonne.
// dofus.aks.Infos#sendScreenInfo remet Stage.scaleMode à "showAll" : le ticker le repasse en "noScale".
_global.LDDF.register("widescreen", function(loader)
{
   var L = _global.LDDF;
   var W = new Object();
   L.ws = W;
   W.refLeft = L.cfgNumber("WIDESCREEN_LEFT", 246, 120, 600);
   W.minLeft = L.cfgNumber("WIDESCREEN_MIN_LEFT", 100, 0, 600);
   W.fightPct = L.cfgNumber("WIDESCREEN_FIGHT_CHAT_PCT", 60, 15, 85);
   W.left = W.refLeft;
   W.k = 1;
   W.sw = -1;
   W.sh = -1;
   W.active = true;
   W.fight = false;
   W.pendingFight = false;
   W.fightMsgs = new Array();
   _root._x = W.left;

   // --- Mise à l'échelle adaptative : hauteur remplie, largeur restante = colonne ---
   W.fit = function()
   {
      if (Stage.scaleMode != "noScale")
      {
         Stage.scaleMode = "noScale";
         Stage.align = "TL";
         this.sw = -1;
      }
      var sw = Stage.width;
      var sh = Stage.height;
      if (sw == this.sw && sh == this.sh || sw <= 0 || sh <= 0)
      {
         return false;
      }
      this.sw = sw;
      this.sh = sh;
      var s = Math.min(sh / 556, sw / (742 + this.minLeft));
      var left = Math.max(0, Math.min(600, Math.floor(sw / s - 742)));
      _root._xscale = _root._yscale = s * 100;
      _root._x = (sw - (742 + left) * s) / 2 + left * s;
      _root._y = (sh - 556 * s) / 2;
      var changed = left != this.left;
      this.left = left;
      this.k = Math.min(1, Math.max(0.5, left / this.refLeft));
      _global.LDDF.log.push("widescreen: fenetre " + sw + "x" + sh + " echelle " + Math.round(s * 100) / 100 + " colonne " + left + " texte x" + Math.round(this.k * 100) / 100);
      return changed;
   };

   // --- Journal de combat : on marque les messages INFO_FIGHT_CHAT au passage dans Kernel.showMessage ---
   var K = _global.dofus.Kernel.prototype;
   W.origShowMessage = K.showMessage;
   K.showMessage = function(sTitle, sMsg, sType)
   {
      var W = _global.LDDF.ws;
      W.pendingFight = sType == "INFO_FIGHT_CHAT";
      var r = W.origShowMessage.apply(this, arguments);
      W.pendingFight = false;
      return r;
   };

   var C = _global.dofus.managers.ChatManager.prototype;
   W.origClear = C.clear;
   C.clear = function()
   {
      _global.LDDF.ws.fightMsgs = new Array();
      return _global.LDDF.ws.origClear.apply(this, arguments);
   };
   W.origRefresh = C.refresh;
   C.refresh = function(bForceRefresh)
   {
      var W = _global.LDDF.ws;
      var msgs = this._aMessages;
      if (W.pendingFight && msgs.length > 0 && msgs[msgs.length - 1].lddfSeen != true)
      {
         // ajouté à l'instant par addText : sort de l'historique général (qu'il ne pollue plus), va au journal
         W.fightMsgs.push(msgs.pop());
         if (W.fightMsgs.length > 150)
         {
            W.fightMsgs.shift();
         }
         W.pendingFight = false;
         W.renderFight(this);
         return undefined;
      }
      if (msgs.length > 0)
      {
         msgs[msgs.length - 1].lddfSeen = true;
      }
      return W.origRefresh.apply(this, arguments);
   };
   W.renderFight = function(cm)
   {
      var area = this.fightChat;
      if (area == undefined || area._parent == undefined)
      {
         return undefined;
      }
      var ts = _global.API.kernel.OptionsManager.getOption("TimestampInChat");
      var s = "";
      var shown = 0;
      var i = this.fightMsgs.length - 1;
      while (i >= 0 && shown < 40)
      {
         var m = this.fightMsgs[i];
         if (m.htmlSyntaxChecked != true)
         {
            var sh = _global.dofus.managers.ChatManager.safeHtml(m.text);
            m.lf = !sh.v || m.lf;
            m.text = sh.t;
            m.htmlSyntaxChecked = true;
         }
         s = (m.lf ? "<br/>" : "") + m.textStyleLeft + (ts ? m.timestamp : "") + m.text + m.textStyleRight + s;
         shown++;
         i--;
      }
      area.text = s;
   };

   // --- Frise : un clic sur un portrait choisit le combattant du panneau d'effets ---
   var TI = _global.dofus.graphics.gapi.controls.timeline.TimelineItem.prototype;
   W.origTimelineRelease = TI.onRelease;
   TI.onRelease = function()
   {
      var W = _global.LDDF.ws;
      var it = _global.API.datacenter.Game.interactionType;
      if (W.active && W.fx != undefined && W.fx._parent != undefined && !(this._oData.isVisible && (it == 2 || it == 3)))
      {
         W.sel = this._oData;
         W.fxSig = "";
         W.updateEffects();
         return undefined;
      }
      return W.origTimelineRelease.apply(this, arguments);
   };

   // --- Carte du monde et minimap : survol, coordonnées et double-clic ---
   // MapNavigator et MiniMap testent la souris par fond.hitTest(_root._xmouse, _root._ymouse, true) : coordonnées de _root,
   // que hitTest lit comme celles de la scène. _root étant décalé et agrandi, le point testé tombait à gauche du curseur :
   // l'ouest de la carte ne réagissait plus. Le fond reçoit un hitTest qui convertit d'abord le point.
   W.mapHit = function(x, y, shape)
   {
      if (arguments.length < 3)
      {
         return MovieClip.prototype.hitTest.apply(this, arguments);
      }
      var p = {x:x, y:y};
      _root.localToGlobal(p);
      return MovieClip.prototype.hitTest.call(this, p.x, p.y, shape);
   };
   W.wrapHit = function(proto, clip, name)
   {
      var f = function()
      {
         this[arguments.callee.clip].hitTest = _global.LDDF.ws.mapHit;
         return arguments.callee.orig.apply(this, arguments);
      };
      f.orig = proto[name];
      f.clip = clip;
      proto[name] = f;
   };
   var MN = _global.ank.gapi.controls.MapNavigator.prototype;
   W.wrapHit(MN, "_mcMapBackground", "onMouseDown");
   W.wrapHit(MN, "_mcMapBackground", "onMouseUp");
   W.wrapHit(MN, "_mcMapBackground", "onMouseMove");
   W.wrapHit(_global.dofus.graphics.gapi.controls.MiniMap.prototype, "_mcBg", "onMouseUp");

   // --- Barre de raccourcis en plus : grille 3x3 fixe en combat, cachée hors combat ---
   var B = _global.dofus.graphics.gapi.ui.Banner.prototype;
   W.origDisplayBar = B.displayMovableBar;
   B.displayMovableBar = function(bShow)
   {
      return _global.LDDF.ws.origDisplayBar.call(this, _global.LDDF.isFight());
   };
   var M = _global.dofus.graphics.gapi.ui.MovableContainerBar.prototype;
   W.barX = 258;
   W.barY = 449;
   W.origBarMove = M.move;
   M.move = function(x, y, bForceDraw)
   {
      var W = _global.LDDF.ws;
      if (this._name != "MovableBar")
      {
         return W.origBarMove.apply(this, arguments);
      }
      this._nMaxContainer = 9;
      this._nContainerNumber = 9;
      if (bForceDraw || this._aContainers == undefined)
      {
         this.drawBar();
      }
      this._x = W.barX;
      this._y = W.barY;
   };
   W.origBarDraw = M.drawBar;
   M.drawBar = function()
   {
      if (this._name != "MovableBar")
      {
         return _global.LDDF.ws.origBarDraw.apply(this, arguments);
      }
      this._nContainerNumber = 9;
      this._aContainers = new Array();
      this._mcContainers = this.createEmptyMovieClip("_mcContainers", 1);
      var o = new Object();
      o.backgroundRenderer = "UI_BannerContainerBackground";
      o.borderRenderer = "UI_BannerContainerBorder";
      o.dragAndDrop = true;
      o.enabled = true;
      o.highlightFront = true;
      o.highlightRenderer = "UI_BannerContainerHighLight";
      o.margin = 1;
      o.showLabel = false;
      o.styleName = "InventoryGridContainer";
      this._mcDragOne._visible = false;
      this._mcDragTwo._visible = false;
      this._mcContainers._x = 4;
      this._mcContainers._y = 4;
      var i = 0;
      while (i < 9)
      {
         o._x = (i % 3) * 28;
         o._y = Math.floor(i / 3) * 28;
         var c = this._mcContainers.attachMovie("Container", "_ctr" + i, i, o);
         c.setSize(25, 25);
         this._aContainers.push(c);
         i++;
      }
      this._mcBackground.setSize(3 * 28 + 5, 3 * 28 + 5);
      this.dispatchEvent({type:"drawBar"});
   };
   M.snapBar = function()
   {
   };

   // --- Mise en page du bandeau (une fois par instance de Banner) ---
   W.styleRect = function(parent, name, depth, style, x, y, w, h)
   {
      var r = parent.attachMovie("StylizedRectangle", name, depth, {_x:x, _y:y, styleName:style});
      r.setSize(w, h);
      return r;
   };
   W.label = function(parent, name, depth, x, y, w, color)
   {
      var tf = parent.createTextField(name, depth, x, y, w, 16);
      tf.selectable = false;
      tf.mouseWheelEnabled = false;
      var fmt = new TextFormat();
      fmt.font = "Verdana";
      fmt.size = 10;
      fmt.bold = true;
      fmt.color = color;
      tf.setNewTextFormat(fmt);
      return tf;
   };
   W.backColor = function(banner)
   {
      var k;
      for (k in banner)
      {
         var mc = banner[k];
         if (typeof mc == "movieclip" && mc._name.substr(0, 8) == "instance" && Math.abs(mc._y - 432) < 2 && mc._width > 700)
         {
            var t = new Color(mc).getTransform();
            if (t.ra == 0 && t.ga == 0 && t.ba == 0)
            {
               return (t.rb << 16) | (t.gb << 8) | t.bb;
            }
         }
      }
      return 0x4F4637;
   };
   W.layout = function(banner)
   {
      // la colonne est dessinée en unités "virtuelles" (cw x H) puis réduite d'un facteur k (texte lisible
      // même dans une colonne étroite) ; x0 = bord gauche dans le repère du bandeau
      var k = this.k;
      var x0 = -this.left;
      var cw = this.left / k;
      var H = 556 / k;
      var chat = banner._cChat;
      // fond opaque de la colonne, sous le chat (profondeur libre -16382 : d2 du symbole, entre fond et chat)
      var col = banner.createEmptyMovieClip("_lddfCol", -16382);
      col._x = x0;
      col._xscale = col._yscale = k * 100;
      col.beginFill(this.backColor(banner), 100);
      col.moveTo(0, 0);
      col.lineTo(cw, 0);
      col.lineTo(cw, H);
      col.lineTo(0, H);
      col.lineTo(0, 0);
      col.endFill();
      // journal de combat (mêmes styles que le chat natif)
      var fx = 3;
      var fw = cw - 6;
      var fh = Math.round((H - 24) * this.fightPct / 100);
      this.styleRect(col, "_bg1", 1, "WhiteChatStylizedRectangle", fx, 3, fw, fh);
      this.styleRect(col, "_bg2", 2, "BrownChatStylizedRectangle", fx, 3, fw, 16);
      this.styleRect(col, "_bg3", 3, "LightBrownChatStylizedRectangle", fx, 19, fw, fh - 16);
      var title = this.label(col, "_lblFight", 4, fx + 4, 3, fw - 8, 0xFFFFFF);
      title.text = _global.API.lang.getText("FIGHT");
      if (title.text == "" || title.text == "undefined" || title.text.substr(0, 1) == "!")
      {
         title.text = "Combat";
      }
      this.fightChat = col.attachMovie("ChatArea", "_lddfFightChat", 5, {_x:fx + 3, _y:22, styleName:"ChatTextArea", scrollBarSide:"left", scrollBarMargin:5, hideScrollBar:false, selectable:false, wordWrap:true});
      this.fightChat.setSize(fw - 6, fh - 22);
      // chat natif en bas de colonne (positions/tailles d'origine mémorisées : la mise en page est rejouée
      // à chaque changement de taille de fenêtre)
      var cy = fh + 8;
      var ch = H - 24 - cy;
      var shift = 350 - fw;
      chat._x = x0 + fx * k;
      chat._y = cy * k;
      chat._xscale = chat._yscale = k * 100;
      chat._txtChat.setSize(fw - 6, ch - 22);
      chat._btnOpenClose._visible = false;
      var k2;
      for (k2 in chat)
      {
         var c = chat[k2];
         if (c instanceof _global.ank.gapi.controls.StylizedRectangle)
         {
            if (c.lddfW0 == undefined)
            {
               c.lddfW0 = c.width;
            }
            c.setSize(fw - Math.max(0, 420 - c.lddfW0), H - cy - c._y);
         }
         else if (k2.substr(0, 10) == "_btnFilter")
         {
            if (c.lddfX0 == undefined)
            {
               c.lddfX0 = c._x;
            }
            if (c.lddfX0 >= 200)
            {
               c._x = c.lddfX0 - shift;
            }
         }
      }
      // saisie, bouton d'aide et leur fond : rangée du bas de la colonne, réduite de k
      var con = banner._txtConsole;
      if (con.lddfY0 == undefined)
      {
         con.lddfY0 = con._y;
         banner._btnHelp.lddfY0 = banner._btnHelp._y;
      }
      con._xscale = con._yscale = k * 100;
      con._x = x0 + 23 * k;
      con._y = 556 - k * (556 - con.lddfY0);
      con._width = (cw - 27) * k;
      banner._btnHelp._xscale = banner._btnHelp._yscale = k * 100;
      banner._btnHelp._x = x0 + k;
      banner._btnHelp._y = 556 - k * (556 - banner._btnHelp.lddfY0);
      for (k2 in banner)
      {
         var b = banner[k2];
         if (typeof b == "movieclip" && b._name.substr(0, 8) == "instance" && (b.lddfY0 != undefined || Math.abs(b._y - 536) < 2 && b._x < 0))
         {
            if (b.lddfY0 == undefined)
            {
               b.lddfY0 = b._y;
               b.lddfYS0 = b._yscale;
            }
            b._yscale = b.lddfYS0 * k;
            b._x = x0;
            b._width = this.left;
            b._y = 556 - k * (556 - b.lddfY0);
         }
      }
      // panneau d'effets du combattant, dans l'ancien emplacement du chat
      var fxp = banner.createEmptyMovieClip("_lddfFx", -16380);
      fxp._visible = false;
      this.styleRect(fxp, "_bg1", 1, "BrownChatStylizedRectangle", 4, 436, 250, 116);
      this.styleRect(fxp, "_bg2", 2, "LightBrownChatStylizedRectangle", 6, 454, 246, 96);
      this.label(fxp, "_lblTitle", 3, 8, 437, 242, 0xFFFFFF);
      var lst = fxp.attachMovie("List", "_lst", 4, {_x:7, _y:455, cellRenderer:"UI_PlayerInfosEffectsItem", rowHeight:35, styleName:"LightBrownList", enabled:false, autoScroll:false, multipleSelection:false, dblClickEnabled:false});
      lst.setSize(244, 94);
      this.fx = fxp;
      this.fxSig = "";
      this.banner = banner;
      this.fight = undefined; // force l'application de l'état combat/hors combat au prochain tick
      _global.LDDF.log.push("widescreen: bandeau " + banner._name + " chat " + chat._x + "," + chat._y + " fond " + this.backColor(banner));
      _global.API.kernel.ChatManager.refresh(true);
      this.renderFight();
   };

   W.updateEffects = function()
   {
      var api = _global.API;
      var fxp = this.fx;
      var s = this.sel;
      if (s == undefined || api.datacenter.Sprites.getItemAt(s.id) != s)
      {
         s = api.datacenter.Sprites.getItemAt(api.datacenter.Player.ID);
         this.sel = s;
      }
      if (s == undefined)
      {
         return undefined;
      }
      var eff = s.EffectsManager.getEffects();
      var sig = s.id + ":" + s.Level;
      var i = 0;
      while (i < eff.length)
      {
         sig += "|" + eff[i].description + "/" + eff[i].remainingTurnStr;
         i++;
      }
      if (sig == this.fxSig)
      {
         return undefined;
      }
      this.fxSig = sig;
      fxp._lblTitle.text = api.lang.getText("EFFECTS") + " " + s.name + " (" + api.lang.getText("LEVEL_SMALL") + s.Level + ")";
      fxp._lst.dataProvider = eff;
   };

   L.addTicker("widescreen", function()
   {
      var W = _global.LDDF.ws;
      if (W.fit() && W.banner != undefined && W.banner._parent != undefined)
      {
         W.layout(W.banner);
      }
      if (!W.maskDone)
      {
         var mask = _global.dofus.DofusCore.getClip().MASK;
         if (mask != undefined)
         {
            var k;
            for (k in mask)
            {
               if (typeof mask[k] == "movieclip" && mask[k]._x < -100)
               {
                  mask[k]._visible = false;
               }
            }
            W.maskDone = true;
         }
      }
      var banner = _global.API.ui.getUIComponent("Banner");
      if (banner == undefined)
      {
         W.banner = undefined;
         return undefined;
      }
      if (banner != W.banner)
      {
         if (banner._cChat._txtChat.initialized != true || banner._txtConsole == undefined)
         {
            return undefined;
         }
         W.layout(banner);
      }
      var fight = _global.LDDF.isFight();
      if (fight != W.fight)
      {
         W.fight = fight;
         W.sel = undefined;
         W.fxSig = "";
         W.fx._visible = fight;
         banner.displayMovableBar(fight);
      }
      if (fight)
      {
         W.updateEffects();
      }
   });
});
