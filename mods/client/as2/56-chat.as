// @flag MOD_CHAT
// Meilleur chat :
//   - CHAT_FONT_SCALE : taille de police du chat (style "ChatTextArea", donc chat général et journal de combat)
//     multipliée par ce facteur (1 = inchangé) ;
//   - CHAT_GROUP_DAMAGES = 1 : les dégâts d'une même attaque sont regroupés, une ligne par entité touchée :
//       « <Nom> perd <total> (<A>+<B>) PDV. » avec A, B = dégâts de chaque effet, colorés par élément
//       (neutre gris foncé, terre marron, eau bleu, air vert, feu rouge) et le total en noir ;
//     « X attaque au corps à corps. » devient « X attaque avec <arme>. » quand l'arme est connue.
// Le serveur ajoute l'élément en 3e champ du paquet GA 100 (« cible,valeur,élément », 0 neutre … 4 feu ;
// ignoré par le client d'origine). GameActions.onActions est enveloppée pour noter ces paquets ; le
// message « X perd N PDV. » (Kernel.showMessage, type INFO_FIGHT_CHAT) est ensuite rapproché de son paquet
// par nom + valeur, retenu quelques instants (CH.idleMs sans nouveau message) puis écrit groupé. Tout autre
// message de combat, et chaque changement de tour (GTF, GTM, GTS), vide d'abord le tampon : l'ordre du journal
// est conservé et les dégâts d'un tour (poison de début de tour…) ne se mêlent pas à ceux du précédent.
// Un paquet GA 100 dont le message n'est jamais venu est oublié après CH.queueMs (sinon sa couleur
// d'élément irait à un autre message de même nom et même valeur). Les modèles de texte viennent de la langue (LOST_LP,
// HAS_ATTACK_CC) : aucun texte de dégâts n'est écrit en dur.
_global.LDDF.register("chat", function(loader)
{
   var CH = new Object();
   _global.LDDF.chat = CH;
   CH.scale = _global.LDDF.cfgNumber("CHAT_FONT_SCALE", 1.15, 1, 2);
   CH.group = _global.LDDF.cfgNumber("CHAT_GROUP_DAMAGES", 1, 0, 1) == 1;
   CH.idleMs = 750;
   CH.queueMs = 5000;
   CH.last = 0;
   CH.colors = new Array("#4D4D4D", "#8B4513", "#1E64D2", "#3CC24A", "#D21E1E");
   CH.queue = new Array();
   CH.buf = new Array();
   CH.kernel = undefined;
   CH.tplLost = undefined;
   CH.tplCC = undefined;

   // --- 1. Taille de police : le style est partagé (StylesManager._styles), modifié une seule fois ---
   if (CH.scale != 1)
   {
      var A = _global.ank.gapi.controls.ChatArea.prototype;
      CH.origProps = A.setTextFieldProperties;
      A.setTextFieldProperties = function()
      {
         var CH = _global.LDDF.chat;
         var st = this.getStyle();
         if (st != undefined && st.lddfScaled != true && st.size > 0)
         {
            st.size = Math.round(st.size * CH.scale * 2) / 2;
            st.lddfScaled = true;
         }
         return CH.origProps.apply(this, arguments);
      };
   }
   if (!CH.group)
   {
      return undefined;
   }

   // --- 2. Paquets GA 100 : on retient (cible, valeur, élément) dans l'ordre d'arrivée ---
   var G = _global.dofus.aks.GameActions.prototype;
   CH.origOnActions = G.onActions;
   G.onActions = function(sExtraData)
   {
      var CH = _global.LDDF.chat;
      try
      {
         var a = String(sExtraData).split(";");
         if (a[1] == "100" && a.length >= 4)
         {
            var p = a.slice(3).join(";").split(",");
            var v = Number(p[1]);
            var api = _global.API;
            if (p.length >= 2 && !isNaN(v) && v != 0 && api != undefined)
            {
               var sp = api.datacenter.Sprites.getItemAt(p[0]);
               CH.purge();
               CH.queue.push({id:p[0], name:sp.name, value:v, elem:p.length >= 3 ? Number(p[2]) : -1, t:getTimer()});
               if (CH.queue.length > 60)
               {
                  CH.queue.shift();
               }
            }
         }
      }
      catch (e)
      {
      }
      return CH.origOnActions.apply(this, arguments);
   };

   // --- 3. Messages du journal de combat ---
   var K = _global.dofus.Kernel.prototype;
   CH.origShow = K.showMessage;
   K.showMessage = function(sTitle, sMsg, sType)
   {
      var CH = _global.LDDF.chat;
      if (sType != "INFO_FIGHT_CHAT" || _global.API == undefined)
      {
         return CH.origShow.apply(this, arguments);
      }
      CH.kernel = this;
      var text = String(sMsg);
      var lp = CH.parseLP(text);
      if (lp != undefined)
      {
         CH.add(lp.kind, lp.name, lp.value);
         return undefined;
      }
      CH.flush();
      var cc = CH.parseCC(text);
      if (cc != undefined)
      {
         arguments[1] = cc;
      }
      return CH.origShow.apply(this, arguments);
   };

   // Découpe un modèle de langue « pre%1mid%2post » (ou « pre%1post » si hasSecond est faux)
   CH.template = function(key, hasSecond)
   {
      var t = String(_global.API.lang.getText(key));
      var i = t.indexOf("%1");
      if (i < 0)
      {
         return undefined;
      }
      var tpl = {pre:t.substring(0, i)};
      var rest = t.substring(i + 2);
      if (hasSecond)
      {
         var j = rest.indexOf("%2");
         if (j < 0)
         {
            return undefined;
         }
         tpl.mid = rest.substring(0, j);
         tpl.post = rest.substring(j + 2);
      }
      else
      {
         tpl.post = rest;
      }
      return tpl;
   };
   CH.endsWith = function(s, e)
   {
      return s.length >= e.length && s.substr(s.length - e.length) == e;
   };
   // « X perd N PDV. » (kind lost), « X gagne N PDV. » (win), « X n'a rien subi. » (none, vol de vie à 0)
   CH.parseLP = function(text)
   {
      if (this.tplLost == undefined)
      {
         this.tplLost = this.template("LOST_LP", true);
         this.tplWin = this.template("WIN_LP", true);
         this.tplNone = this.template("NOCHANGE_LP", false);
      }
      var r = this.parse2(this.tplLost, text);
      if (r != undefined)
      {
         r.kind = "lost";
         return r;
      }
      r = this.parse2(this.tplWin, text);
      if (r != undefined)
      {
         r.kind = "win";
         return r;
      }
      var t = this.tplNone;
      if (t != undefined && text.indexOf(t.pre) == 0 && this.endsWith(text, t.post) && text.length > t.pre.length + t.post.length)
      {
         return {kind:"none", name:text.substring(t.pre.length, text.length - t.post.length), value:0};
      }
      return undefined;
   };
   CH.parse2 = function(t, text)
   {
      if (t == undefined || text.indexOf(t.pre) != 0 || !this.endsWith(text, t.post))
      {
         return undefined;
      }
      var inner = text.substring(t.pre.length, text.length - t.post.length);
      var m = inner.lastIndexOf(t.mid);
      if (m < 0)
      {
         return undefined;
      }
      var v = Number(inner.substring(m + t.mid.length));
      if (isNaN(v) || inner.substring(m + t.mid.length) == "")
      {
         return undefined;
      }
      return {name:inner.substring(0, m), value:v};
   };
   CH.parseCC = function(text)
   {
      if (this.tplCC == undefined)
      {
         this.tplCC = this.template("HAS_ATTACK_CC", false);
      }
      var t = this.tplCC;
      if (t == undefined || text.indexOf(t.pre) != 0 || !this.endsWith(text, t.post))
      {
         return undefined;
      }
      var name = text.substring(t.pre.length, text.length - t.post.length);
      var weapon = this.weaponOf(name);
      if (weapon == undefined)
      {
         return undefined;
      }
      return t.pre + name + "</b> attaque avec <b>" + weapon + "</b>.";
   };
   // Nom de l'arme (emplacement 0 des accessoires) du combattant portant ce nom
   CH.weaponOf = function(name)
   {
      var api = _global.API;
      var items = api.datacenter.Sprites.getItems();
      var k;
      for (k in items)
      {
         var sp = items[k];
         if (sp.name == name)
         {
            var acc = sp.accessories[0];
            if (acc != undefined && acc.unicID > 0)
            {
               var txt = api.lang.getItemUnicText(acc.unicID);
               if (txt.n != undefined && txt.n != "")
               {
                  return String(txt.n);
               }
            }
            return undefined;
         }
      }
      return undefined;
   };

   // Oublie les paquets GA 100 trop anciens (message jeté par le client ou jamais affiché)
   CH.purge = function()
   {
      var now = getTimer();
      while (this.queue.length > 0 && now - this.queue[0].t > this.queueMs)
      {
         this.queue.shift();
      }
   };
   // Changement de tour : le tampon est écrit avant que le client traite le paquet
   var GM = _global.dofus.aks.Game.prototype;
   CH.turnFns = ["onTurnFinish", "onTurnMiddle", "onTurnStart"];
   CH.origTurn = new Object();
   var f = 0;
   while (f < CH.turnFns.length)
   {
      CH.origTurn[CH.turnFns[f]] = GM[CH.turnFns[f]];
      f++;
   }
   GM.onTurnFinish = function()
   {
      _global.LDDF.chat.flush();
      return _global.LDDF.chat.origTurn.onTurnFinish.apply(this, arguments);
   };
   GM.onTurnMiddle = function()
   {
      _global.LDDF.chat.flush();
      return _global.LDDF.chat.origTurn.onTurnMiddle.apply(this, arguments);
   };
   GM.onTurnStart = function()
   {
      _global.LDDF.chat.flush();
      return _global.LDDF.chat.origTurn.onTurnStart.apply(this, arguments);
   };

   // --- 4. Tampon de dégâts, regroupé par entité ---
   // Rapproche le message de son paquet GA 100 (même nom, même valeur signée) : élément + id de la cible
   CH.add = function(kind, name, value)
   {
      var elem = -1;
      var id = "n:" + name;
      var signed = kind == "lost" ? -value : value;
      this.purge();
      var i = 0;
      while (kind != "none" && i < this.queue.length)
      {
         var q = this.queue[i];
         if (q.name == name && q.value == signed)
         {
            elem = q.elem;
            id = "i:" + q.id;
            this.queue.splice(i, 1);
            break;
         }
         i++;
      }
      if (kind == "none")
      {
         // pas de paquet à valeur non nulle : retrouver l'id par une entrée déjà tamponnée du même nom
         var b = 0;
         while (b < this.buf.length)
         {
            if (this.buf[b].name == name && this.buf[b].id.substr(0, 2) == "i:")
            {
               id = this.buf[b].id;
               break;
            }
            b++;
         }
      }
      this.buf.push({kind:kind, id:id, name:name, value:value, elem:elem});
      this.last = getTimer();
   };
   CH.flush = function()
   {
      if (this.buf.length == 0)
      {
         return undefined;
      }
      var buf = this.buf;
      this.buf = new Array();
      var groups = new Array();
      var i = 0;
      while (i < buf.length)
      {
         var e = buf[i];
         var g = undefined;
         var j = 0;
         while (j < groups.length)
         {
            if (groups[j].id == e.id && groups[j].kind == e.kind)
            {
               g = groups[j];
               break;
            }
            j++;
         }
         if (g == undefined)
         {
            g = {kind:e.kind, id:e.id, name:e.name, total:0, parts:new Array()};
            groups.push(g);
         }
         g.total += e.value;
         g.parts.push(e);
         i++;
      }
      i = 0;
      while (i < groups.length)
      {
         var gr = groups[i];
         i++;
         if (gr.kind == "none")
         {
            // « n'a rien subi » : une seule fois, et seulement si l'entité n'a ni perdu ni gagné de PDV
            var other = false;
            var o = 0;
            while (o < groups.length)
            {
               if (groups[o].id == gr.id && groups[o].kind != "none")
               {
                  other = true;
               }
               o++;
            }
            if (!other)
            {
               this.origShow.call(this.kernel, undefined, this.tplNone.pre + gr.name + this.tplNone.post, "INFO_FIGHT_CHAT");
            }
            continue;
         }
         var tpl = gr.kind == "win" ? this.tplWin : this.tplLost;
         var parts = new Array();
         var n = 0;
         while (n < gr.parts.length)
         {
            var pe = gr.parts[n];
            var c = this.colors[pe.elem >= 0 && pe.elem < this.colors.length ? pe.elem : 0];
            parts.push("<font color=\"" + c + "\">" + Math.abs(pe.value) + "</font>");
            n++;
         }
         // un seul effet : pas de parenthèses, le nombre garde la couleur de son élément
         var line = tpl.pre + gr.name + tpl.mid + parts[0] + tpl.post;
         if (parts.length > 1)
         {
            line = tpl.pre + gr.name + tpl.mid + "<font color=\"#000000\">" + Math.abs(gr.total) + "</font> (" + parts.join("+") + ")" + tpl.post;
         }
         this.origShow.call(this.kernel, undefined, line, "INFO_FIGHT_CHAT");
      }
   };
   _global.LDDF.addTicker("chat-flush", function()
   {
      var CH = _global.LDDF.chat;
      if (CH.buf.length > 0 && getTimer() - CH.last > CH.idleMs)
      {
         CH.flush();
      }
   });
});
