// @flag MOD_SPELL_DOWNGRADE
// Grimoire (dofus.graphics.gapi.ui.Spells) : bouton « - » à gauche du « + » de chaque sort de niveau 2 ou plus.
// Un clic envoie « SD<id du sort> » (paquet ajouté au serveur, option player.spell.downgrade) : le sort perd un
// niveau et les points de sort payés pour ce niveau sont rendus (niveau N = N - 1 points). Le serveur répond
// comme pour le « + » (SUK = sort mis à jour, puis les stats) ; le client rafraîchit alors la liste lui-même.
// Pas de bouton en combat (refusé par le serveur, comme le « + »).
// La ligne de sort (dofus.graphics.gapi.ui.spells.SpellsItem, symbole de core.swf) : _btnBoost en (275, 16),
// _lblBoost (texte « x points nécessaires », aligné à droite) juste à sa gauche : décalé de la largeur du « - ».
// Le bouton est un composant Button natif avec les fonds ButtonMoinsUp/Down du client (même style que le « + »).
_global.LDDF.register("spell-downgrade", function(loader)
{
   var L = _global.LDDF;
   var P = _global.dofus.graphics.gapi.ui.spells.SpellsItem.prototype;
   L.sdOrig = {setValue: P.setValue};
   L.sdListener = new Object();
   L.sdListener.click = function(e)
   {
      _global.LDDF.spellDowngrade(e.target._parent);
   };
   L.spellDowngrade = function(row)
   {
      var api = _global.API;
      var spell = row._oItem;
      if (api == undefined || spell == undefined || spell.level <= 1 || this.isFight())
      {
         return undefined;
      }
      api.sounds.events.onSpellsBoostButtonClick();
      api.network.send("SD" + spell.ID);
      // fiche détaillée du sort ouverte dans le grimoire : niveau inférieur affiché tout de suite (comme le « + »)
      var ui = api.ui.getUIComponent("Spells");
      var viewer = ui._sfivSpellFullInfosViewer;
      if (viewer != undefined && viewer.spell != undefined && viewer.spell.ID == spell.ID)
      {
         viewer.spell = new _global.dofus.datacenter.Spell(spell.ID, spell.level - 1);
      }
   };
   L.sdUpdate = function(row, used, item)
   {
      var boost = row._btnBoost;
      if (boost == undefined)
      {
         return undefined;
      }
      var btn = row._lddfBtnLower;
      if (btn == undefined)
      {
         var w = boost._width;
         var h = boost._height;
         btn = row.attachMovie("Button", "_lddfBtnLower", 100, {_x:boost._x - w - 2, _y:boost._y, _width:w, _height:h, backgroundUp:"ButtonMoinsUp", backgroundDown:"ButtonMoinsDown", styleName:"OrangeButton", label:"", toggle:false, radio:false, enabled:true});
         btn.addEventListener("click", this.sdListener);
         row._lddfBtnLower = btn;
         row._lddfLblBoostX = row._lblBoost._x;
         row._lddfShift = w + 2;
      }
      var show = used && item != undefined && item.level > 1 && !this.isFight() && row._lblLevel._visible != false;
      btn._visible = show;
      row._lblBoost._x = show ? row._lddfLblBoostX - row._lddfShift : row._lddfLblBoostX;
   };
   P.setValue = function(used, suggested, item)
   {
      var r = _global.LDDF.sdOrig.setValue.apply(this, arguments);
      _global.LDDF.sdUpdate(this, used, item);
      return r;
   };
});
