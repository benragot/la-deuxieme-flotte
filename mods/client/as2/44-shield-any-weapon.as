// @flag MOD_SHIELD_ANY_WEAPON
// Aucune arme n'est « à deux mains » : dofus.datacenter.Item#needTwoHands (champ « tw » de la langue) vaut toujours faux.
// Ses seuls lecteurs sont l'inventaire (croix, emplacements arme / bouclier grisés) et ItemViewer (icône deux mains).
// Le serveur n'a jamais appliqué cette contrainte (ShieldSlot).
_global.LDDF.register("shield-any-weapon", function(loader)
{
   _global.dofus.datacenter.Item.prototype.addProperty("needTwoHands", function()
   {
      return false;
   }, null);
});
