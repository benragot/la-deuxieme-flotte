// @flag MOD_FIGHT_CLEAR_EFFECTS
// Effets en double dans la liste des effets d'un combattant (vu le 15/12, Tir Critique deux fois).
// Quand un combattant meurt, Araknemu retire ses effets et resynchronise : GIe (tout effacer) puis un GIE par
// effet encore actif (DispelDeadFighterBuff). Dans le client 1.29.1, dofus.aks.Game#onClearAllEffect fait
// `for (a in datacenter.Sprites)` : il parcourt les champs de l'ExtendedObject (_items, _count…), pas les
// sprites, donc rien n'est effacé et chaque GIE renvoyé s'ajoute à l'ancien (ligne en double, ou valeur
// additionnée par EffectsManager#addEffect si le nombre de tours est le même).
// Correctif : parcourir les sprites eux-mêmes (getItems()).
_global.LDDF.register("fight-clear-effects", function(loader)
{
   _global.dofus.aks.Game.prototype.onClearAllEffect = function(sExtraData)
   {
      var items = this.api.datacenter.Sprites.getItems();
      for (var k in items)
      {
         items[k].EffectsManager.terminateAllEffects();
      }
   };
});
