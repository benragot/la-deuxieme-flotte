// @flag MOD_SELF_CAST
// Combat : clic droit ou Maj + clic gauche sur un sort de la barre = lancé sur soi (sans viser).
// AS2 n'a pas d'événement « clic droit » et ne peut pas retirer le menu du lecteur. Le jeu est donc ouvert par jeu.swf
// (AS3, scripts/patch-client-rightclick.py) : il retire le menu et prévient ce code par une LocalConnection dont il donne le nom dans l'adresse du jeu (_root.rc).
// Le lecteur ne prévient pas jeu.swf d'un clic droit fait sur un bouton AS2, et une case de sort en est un : tant que la souris est sur
// une case, jeu.swf rend le jeu insensible à la souris (S.mute) et ce code rejoue les gestes natifs de la case (S.tick).
// Secours, avec ou sans jeu.swf : si le menu s'ouvre quand même, ContextMenu.onSelect lance le sort.
// Passe par la visée et le clic natifs (ou la file de 26-fight-queue.as) : mêmes contrôles qu'un lancer normal.
_global.LDDF.register("self-cast", function(loader)
{
   var S = new Object();
   _global.LDDF.selfCast = S;
   // Renvoie true si le geste est pris en charge (combat, onglet des sorts, case remplie)
   S.cast = function(ms, ctr)
   {
      var api = _global.API;
      var P = api.datacenter.Player;
      if (!api.datacenter.Game.isRunning || !P.isCurrentPlayer || ms.currentTab != "Spells" || ctr == ms._ctrCC || ctr.contentData == undefined)
      {
         return false;
      }
      var spell = ctr.contentData;
      P.currentUseObject = null;
      api.kernel.GameManager.switchToSpellLaunch(spell, true);
      if (P.currentUseObject != spell)
      {
         return true;
      }
      var Q = _global.LDDF.fightQueue;
      var num = Q != undefined ? Q.plan().cell : P.data.cellNum;
      var mc = api.gfx.mapHandler.getCellData(num).mc;
      api.gfx.onCellRollOver(mc);
      if (!api.datacenter.Basics.gfx_canLaunch)
      {
         if (api.datacenter.Basics.spellManager_errorMsg == undefined)
         {
            api.datacenter.Basics.spellManager_errorMsg = "Ce sort ne peut pas être lancé sur soi.";
         }
      }
      api.gfx.onCellRelease(mc);
      return true;
   };
   var M = _global.dofus.graphics.gapi.controls.MouseShortcuts.prototype;
   S.origClick = M.click;
   M.click = function(oEvent)
   {
      if (Key.isDown(Key.SHIFT) && _global.LDDF.selfCast.cast(this, oEvent.target))
      {
         return undefined;
      }
      return _global.LDDF.selfCast.origClick.apply(this, arguments);
   };
   // Case de sort remplie sous la souris
   S.slot = function()
   {
      var ms = _global.API.ui.getUIComponent("Banner")._msShortcuts;
      if (!_global.API.datacenter.Game.isRunning || ms.currentTab != "Spells")
      {
         return undefined;
      }
      var i = 1;
      while (i < 24)
      {
         var ctr = ms["_ctr" + i];
         if (ctr != undefined && ctr._visible && ctr.contentData != undefined && ctr.hitTest(_root._xmouse, _root._ymouse, false))
         {
            return ctr;
         }
         i++;
      }
   };
   S.rightClick = function(from)
   {
      var ctr = this.slot();
      _global.LDDF.log.push("clic droit (" + from + ") : " + (ctr == undefined ? "hors des sorts" : ctr.contentData.name));
      if (ctr != undefined)
      {
         this.cast(_global.API.ui.getUIComponent("Banner")._msShortcuts, ctr);
      }
   };
   S.onMenu = function()
   {
      _global.LDDF.selfCast.rightClick("menu");
   };
   S.mute = function(on)
   {
      this.out.send(_root.rc + "m", "souris", !on);
   };
   // À chaque image et à chaque mouvement de la souris, jeu ouvert par jeu.swf
   S.tick = function()
   {
      var ctr = this.on;
      if (ctr == undefined)
      {
         ctr = this.slot();
         // Surbrillance = la case a reçu la souris elle-même : aucune fenêtre ne la couvre
         if (ctr != undefined && ctr._mcHighlight._visible && !this.pressed)
         {
            this.on = ctr;
            this.down = this.up = false;
            this.mute(true);
         }
         return undefined;
      }
      var mi = ctr._mcInteraction;
      if (this.up)
      {
         this.up = false;
         // Le lecteur n'a pas transmis le clic (cas normal une fois le jeu insensible)
         if (ctr._nLastClickTime == this.lastClick)
         {
            mi.onRelease();
         }
      }
      var next = this.slot();
      if (next != ctr)
      {
         if (this.down)
         {
            this.down = false;
            this.on = undefined;
            mi.onPress();
            mi.onDragOut();
         }
         else
         {
            // D'une case à la voisine, le jeu reste insensible : un clic droit immédiat y marche aussi (survol au tick suivant)
            this.on = next;
            mi.onRollOut();
         }
         this.mute(this.on != undefined);
      }
      else if (!ctr._mcHighlight._visible)
      {
         mi.onRollOver();
      }
   };
   // Dès le mouvement, sans attendre l'image suivante : le clic qui suit la sortie d'une case de sort serait perdu
   S.onMouseMove = S.tick;
   S.onMouseDown = function()
   {
      this.pressed = true;
      if (this.on != undefined)
      {
         this.down = true;
         this.lastClick = this.on._nLastClickTime;
      }
   };
   S.onMouseUp = function()
   {
      this.pressed = false;
      this.up = this.down;
      this.down = false;
   };
   if (_root.rc != undefined)
   {
      S.lc = new LocalConnection();
      S.lc.rc = function()
      {
         _global.LDDF.selfCast.rightClick("jeu.swf");
      };
      S.lc.connect(_root.rc);
      S.out = new LocalConnection();
      Mouse.addListener(S);
   }
   // La barre déplaçable recrée ses cases : menu posé dès qu'il manque
   S.next = 0;
   _global.LDDF.addTicker("self-cast", function()
   {
      var S = _global.LDDF.selfCast;
      if (S.out != undefined)
      {
         S.tick();
      }
      if (getTimer() < S.next)
      {
         return undefined;
      }
      S.next = getTimer() + 500;
      if (S.out != undefined)
      {
         S.mute(S.on != undefined);   // répété : un message perdu ne doit pas laisser le jeu insensible
      }
      var ms = _global.API.ui.getUIComponent("Banner")._msShortcuts;
      var i = 1;
      while (i < 24)
      {
         var ctr = ms["_ctr" + i];
         if (ctr != undefined && ctr._lddfMenu != true)
         {
            var menu = new ContextMenu(S.onMenu);
            menu.hideBuiltInItems();
            ctr.menu = menu;
            ctr._lddfMenu = true;
         }
         i++;
      }
   });
});
