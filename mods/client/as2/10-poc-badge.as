// @flag MOD_POC_BADGE
// PoC Jalon 1 : badge discret « [Modded] » en haut à gauche, posé une fois le cœur initialisé.
// Aucune logique de jeu touchée. Profondeur 99990 : au-dessus des clips du loader/cœur, sous
// SoundNest (99999), sans gonfler _root.getNextHighestDepth() utilisé par le client.
_global.LDDF.register("poc-badge", function(loader)
{
   var tf = _root.createTextField("lddfBadge", 99990, 2, 1, 480, 16);
   tf.selectable = false;
   tf.mouseWheelEnabled = false;
   var fmt = new TextFormat();
   fmt.font = "_sans";
   fmt.size = 9;
   fmt.color = 0xBBBBBB;
   tf.text = "[Modded] " + _global.LDDF_CFG.LABEL;
   tf.setTextFormat(fmt);
   tf._alpha = 70;
});
