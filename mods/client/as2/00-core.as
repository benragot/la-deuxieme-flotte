// @always
// Noyau LDDF : registre des mods + accroche unique sur dofus.DofusLoader.initCore.
// Ce code est compilé par ffdec dans un DoAction inséré AVANT celui qui appelle
// dofus.DofusLoader.main(this) : les classes (DoInitAction) existent déjà, aucune instance n'est créée.
// initCore s'exécute après le chargement de tous les modules (core.swf compris) : les mods
// s'installent donc sur les prototypes définitifs. Chaque mod est isolé par try/catch.
if (_global.LDDF == undefined)
{
   _global.LDDF = new Object();
   _global.LDDF.mods = new Array();
   _global.LDDF.log = new Array();
   _global.LDDF.installed = false;
   _global.LDDF.register = function(name, fn)
   {
      this.mods.push({name:name, fn:fn});
   };
   _global.LDDF.install = function(loader)
   {
      if (this.installed)
      {
         return undefined;
      }
      this.installed = true;
      var i = 0;
      while (i < this.mods.length)
      {
         var m = this.mods[i];
         try
         {
            m.fn(loader);
            this.log.push(m.name + ": ok");
         }
         catch (e)
         {
            this.log.push(m.name + ": ERREUR " + e);
         }
         i++;
      }
   };
   _global.LDDF.origInitCore = _global.dofus.DofusLoader.prototype.initCore;
   _global.dofus.DofusLoader.prototype.initCore = function()
   {
      var r = _global.LDDF.origInitCore.apply(this, arguments);
      _global.LDDF.install(this);
      return r;
   };
}
