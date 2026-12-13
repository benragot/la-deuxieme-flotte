// @flag MOD_CRUSHER
// Concasseur (compétence 181) : la fenêtre d'atelier native (dofus.graphics.gapi.ui.Craft, 8 cases sur une ligne) devient
// une fenêtre « à briser » : inventaire réduit aux objets brisables, grille de 2 x 18 cases avec ascenseur en bas,
// boutons « Tout ajouter », « Tout retirer » et « Briser (n) ». Jusqu'à 1000 objets ou piles (CrusherExchangeParty.MAX_LINES).
// « Tout ajouter » prend ce que montre l'inventaire (la liste des types le filtre), sauf les objets rayonnants.
// Les dépôts partent groupés (« EMO+id|qté+id|qté », format natif de Exchange#movementItems) : 200 objets par paquet,
// car le serveur refuse plus de 4096 octets. Il répond un EMKO par objet : l'affichage est refait une fois par image.
// Les autres ateliers gardent la fenêtre d'origine.
_global.LDDF.register("crusher", function(loader)
{
   var L = _global.LDDF;
   var C = _global.dofus.graphics.gapi.ui.Craft.prototype;
   L.crMax = 1000;
   L.crSuperTypes = {t1:true, t2:true, t3:true, t4:true, t5:true, t7:true, t10:true, t11:true, t12:true}; // CrusherService.BREAKABLE
   L.crEffects = new Object(); // effets qui ont une rune (RuneTable) ; le serveur reste seul juge
   var ids = [111, 112, 115, 117, 118, 119, 121, 123, 124, 125, 126, 128, 138, 158, 174, 176, 178, 182, 210, 211, 212, 213, 214, 220, 225, 226, 240, 241, 242, 243, 244];
   for (var i = 0; i < ids.length; i++)
   {
      L.crEffects["e" + ids[i]] = true;
   }
   L.crOrig = {initGridWidth: C.initGridWidth, modelChanged: C.modelChanged, updateData: C.updateData, click: C.click};
   L.crHasEffect = function(item, ids)
   {
      var e = item._aEffects;
      for (var i = 0; i < e.length; i++)
      {
         if (ids["e" + e[i][0]] == true && e[i][1] > 0)
         {
            return true;
         }
      }
      return false;
   };
   L.crIsRadiant = function(item)
   {
      var e = item._aEffects;
      for (var i = 0; i < e.length; i++)
      {
         if (e[i][0] == 2000)
         {
            return true;
         }
      }
      return false;
   };
   L.crRefresh = function()
   {
      this.lddfDirty = false;
      if (this._cgLocal == undefined)
      {
         return undefined; // fenêtre fermée entre-temps
      }
      this.updateData();
      // Copie : la grille ne doit pas écouter la vraie liste, sinon elle se redessine à chaque objet
      var put = new _global.ank.utils.ExtendedArray();
      var count = 0;
      for (var j = 0; j < this._eaLocalDataProvider.length; j++)
      {
         put.push(this._eaLocalDataProvider[j]);
         count += this._eaLocalDataProvider[j].Quantity;
      }
      this._cgLocal.dataProvider = put;
      this.lddfCount = count;
      this._btnValidate.label = "Briser (" + count + ")";
   };
   L.crSend = function(items, sign, max)
   {
      var data = "";
      for (var i = 0; i < items.length && i < max; i++)
      {
         data += sign + items[i].ID + "|" + items[i].Quantity;
         if (i % 200 == 199)
         {
            _global.API.network.send("EMO" + data, false, undefined, true);
            data = "";
         }
      }
      if (data != "")
      {
         _global.API.network.send("EMO" + data, false, undefined, true);
      }
   };
   L.crAddAll = function(ui)
   {
      var all = ui._cgGrid.dataProvider;
      var items = new Array();
      for (var i = 0; i < all.length; i++)
      {
         if (!this.crIsRadiant(all[i]))
         {
            items.push(all[i]);
         }
      }
      this.crSend(items, "+", this.crMax - ui._eaLocalDataProvider.length);
   };
   C.initGridWidth = function()
   {
      if (this._nSkillId != 181)
      {
         return _global.LDDF.crOrig.initGridWidth.apply(this, arguments);
      }
      this._nMaxItem = _global.LDDF.crMax;
      // Seuls les équipements se brisent : filtre « Équipement » d'office, les deux autres n'ont plus d'utilité
      this._btnFilterRessoureces.selected = false;
      this._btnFilterEquipement.selected = true;
      this._btnSelectedFilterButton = this._btnFilterEquipement;
      this._aSelectedSuperTypes = _global.dofus.graphics.gapi.ui.Craft.FILTER_EQUIPEMENT;
      this._btnFilterRessoureces._visible = false;
      this._btnFilterNonEquipement._visible = false;
      // Ni objet fabriqué, ni recette : toute la largeur pour les objets à briser
      this._ctrPreview._visible = false;
      this._mcFiligrane._visible = false;
      this._btnMemoryRecall._visible = false;
      this._winLocal._x = 16;
      this._winLocal._y = 311;
      this._winLocal.setSize(711, 88);
      this._winLocal._visible = true;
      var g = this._cgLocal;
      g._x = 24;
      g._y = 317;
      g._bScrollBar = true;
      g.attachMovie("ScrollBar", "_sbVertical", 30);
      g._sbVertical.addEventListener("scroll", g);
      g.visibleColumnCount = 18;
      g.visibleRowCount = 2;
      g.setSize(696, 76);
      g._visible = true;
      this._btnCraft.toggle = false;
      this._btnCraft.label = "Tout ajouter";
      this._btnQuantity._x = 513;
      this._btnQuantity.setSize(92);
      this._btnQuantity.label = "Tout retirer";
      this._btnCraft._y = 405;
      this._btnQuantity._y = 405;
      this._btnValidate._y = 405;
      _global.LDDF.crRefresh.call(this);
   };
   // Inventaire : seulement ce qui se brise (aussi après un changement de type dans la liste)
   C.updateData = function()
   {
      var L = _global.LDDF;
      L.crOrig.updateData.apply(this, arguments);
      if (this._nSkillId != 181)
      {
         return undefined;
      }
      var all = this._cgGrid.dataProvider;
      var shown = new _global.ank.utils.ExtendedArray();
      for (var i = 0; i < all.length; i++)
      {
         if (L.crSuperTypes["t" + all[i].superType] == true && L.crHasEffect(all[i], L.crEffects))
         {
            shown.push(all[i]);
         }
      }
      this._cgGrid.dataProvider = shown;
   };
   C.modelChanged = function()
   {
      if (this._nSkillId != 181)
      {
         return _global.LDDF.crOrig.modelChanged.apply(this, arguments);
      }
      if (this.lddfDirty != true)
      {
         this.lddfDirty = true;
         this.addToQueue({object:this, method:_global.LDDF.crRefresh});
      }
   };
   C.click = function(e)
   {
      var L = _global.LDDF;
      if (this._nSkillId == 181)
      {
         if (e.target == this._btnCraft)
         {
            L.crAddAll(this);
            return undefined;
         }
         if (e.target == this._btnQuantity)
         {
            L.crSend(this._eaLocalDataProvider, "-", L.crMax);
            return undefined;
         }
         if (e.target == this._btnValidate)
         {
            if (this._eaLocalDataProvider.length > 0)
            {
               // « Oui » appelle Craft#yes, comme la confirmation native d'une recette inconnue
               this.api.kernel.showMessage("Concasseur", "Briser " + this.lddfCount + " objet(s) ? Ils seront détruits et remplacés par des runes.", "CAUTION_YESNO", {name:"confirmWrongCraft", listener:this});
            }
            return undefined;
         }
      }
      return L.crOrig.click.apply(this, arguments);
   };
});
