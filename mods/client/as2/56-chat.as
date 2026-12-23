// @flag MOD_CHAT
// Meilleur chat :
//   - CHAT_FONT_SCALE : taille de police du chat (style "ChatTextArea", donc chat général et journal de combat)
//     multipliée par ce facteur (1 = inchangé) ;
//   - CHAT_GROUP_DAMAGES = 1 : un lancer (sort ou arme) = un bloc, même en zone :
//       1. « X lance <sort>. » ;
//       2. par cible, « <Nom> perd <total> (<A>+<B>) PDV. » avec A, B = dégâts de chaque effet, colorés par élément
//          (neutre gris foncé, terre marron, eau bleu, air vert, feu rouge) et le total en noir ; un même effet sur
//          plusieurs cibles tient sur une ligne (« Bouftou (x2), Tofu : … ») ;
//       3. les soins en dernier, une ligne par entité soignée, additionnés et toujours en rouge (vol de vie en zone) ;
//     « X attaque au corps à corps. » devient « X attaque avec <arme>. » quand l'arme est connue.
// Le serveur ajoute l'élément en 3e champ du paquet GA 100 (« cible,valeur,élément », 0 neutre … 4 feu ;
// ignoré par le client d'origine). GameActions.onActions est enveloppée pour noter ces paquets ; le
// message « X perd N PDV. » (Kernel.showMessage, type INFO_FIGHT_CHAT) est ensuite rapproché de son paquet
// par nom + valeur. Tous les messages de combat sont retenus quelques instants (CH.idleMs sans nouveau message) ;
// le lancer suivant et chaque changement de tour (GTF, GTM, GTS) écrivent d'abord le bloc en cours : les dégâts
// d'un tour (poison de début de tour…) ne se mêlent pas à ceux du précédent.
// Test sans le jeu : node scripts/test-chat-mod.js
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
   CH.tplSpell = undefined;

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
            if (p.length >= 2 && !isNaN(v) && api != undefined)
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
      var launch = CH.parseLaunch(text);
      if (launch == undefined)
      {
         CH.buf.push({kind:"other", text:text});
         CH.last = getTimer();
         return undefined;
      }
      CH.flush();
      arguments[1] = launch;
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
   // Début d'un bloc : « X lance S. » tel quel, « X attaque au corps à corps. » avec l'arme ; undefined sinon
   CH.parseLaunch = function(text)
   {
      if (this.tplCC == undefined)
      {
         this.tplCC = this.template("HAS_ATTACK_CC", false);
         this.tplSpell = this.template("HAS_LAUNCH_SPELL", true);
      }
      var s = this.tplSpell;
      if (s != undefined && text.indexOf(s.pre) == 0 && text.indexOf(s.mid) > 0 && this.endsWith(text, s.post))
      {
         return text;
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
         return text;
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
      while (i < this.queue.length)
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
      // un gain de PDV est toujours rouge (couleur 4), quel que soit l'élément du sort
      this.buf.push({kind:kind, id:id, name:name, value:value, elem:kind == "win" ? 4 : elem});
      this.last = getTimer();
   };
   // Ligne « <b>Nom</b> : effet » : {name, effect} ; undefined pour tout autre message
   CH.parseEffect = function(text)
   {
      var i = text.indexOf("</b> : ");
      if (text.indexOf("<b>") != 0 || i < 0)
      {
         return undefined;
      }
      return {name:text.substring(3, i), effect:text.substr(i)};
   };
   CH.find = function(groups, kind, id)
   {
      var i = 0;
      while (i < groups.length)
      {
         if (groups[i].kind == kind && groups[i].id == id)
         {
            return groups[i];
         }
         i++;
      }
      return undefined;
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
         i++;
         if (e.kind == "other")
         {
            var fx = this.parseEffect(e.text);
            if (fx == undefined)
            {
               groups.push(e);
               continue;
            }
            var effects = this.find(groups, "effect", fx.effect);
            if (effects == undefined)
            {
               effects = {kind:"effect", id:fx.effect, names:new Array()};
               groups.push(effects);
            }
            var n = this.find(effects.names, "name", fx.name);
            if (n == undefined)
            {
               n = {kind:"name", id:fx.name, count:0};
               effects.names.push(n);
            }
            n.count++;
            continue;
         }
         var g = this.find(groups, e.kind, e.id);
         if (g == undefined)
         {
            g = {kind:e.kind, id:e.id, name:e.name, total:0, parts:new Array()};
            groups.push(g);
         }
         g.total += e.value;
         // soins : un seul nombre (en zone, un vol de vie soigne une fois par cible)
         var same = e.kind == "win" ? this.find(g.parts, "win", e.elem) : undefined;
         if (same == undefined)
         {
            g.parts.push({kind:e.kind, id:e.elem, value:e.value});
         }
         else
         {
            same.value += e.value;
         }
      }
      // les soins après tout le reste
      i = 0;
      while (i < groups.length * 2)
      {
         var gr = groups[i % groups.length];
         if ((gr.kind == "win") == (i >= groups.length))
         {
            var line = this.lineOf(gr, groups);
            if (line != undefined)
            {
               this.origShow.call(this.kernel, undefined, line, "INFO_FIGHT_CHAT");
            }
         }
         i++;
      }
   };
   CH.lineOf = function(gr, groups)
   {
      var parts = new Array();
      var i = 0;
      if (gr.kind == "other")
      {
         return gr.text;
      }
      if (gr.kind == "effect")
      {
         while (i < gr.names.length)
         {
            parts.push(gr.names[i].id + (gr.names[i].count > 1 ? " (x" + gr.names[i].count + ")" : ""));
            i++;
         }
         return "<b>" + parts.join(", ") + gr.id;
      }
      if (gr.kind == "none")
      {
         // « n'a rien subi » : seulement si l'entité n'a ni perdu ni gagné de PDV
         if (this.find(groups, "lost", gr.id) != undefined || this.find(groups, "win", gr.id) != undefined)
         {
            return undefined;
         }
         return this.tplNone.pre + gr.name + this.tplNone.post;
      }
      var tpl = gr.kind == "win" ? this.tplWin : this.tplLost;
      while (i < gr.parts.length)
      {
         var elem = gr.parts[i].id;
         var c = this.colors[elem >= 0 && elem < this.colors.length ? elem : 0];
         parts.push("<font color=\"" + c + "\">" + gr.parts[i].value + "</font>");
         i++;
      }
      // un seul effet : pas de parenthèses, le nombre garde la couleur de son élément
      var value = parts[0];
      if (parts.length > 1)
      {
         value = "<font color=\"#000000\">" + gr.total + "</font> (" + parts.join("+") + ")";
      }
      return tpl.pre + gr.name + tpl.mid + value + tpl.post;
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
