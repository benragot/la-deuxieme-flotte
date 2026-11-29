// @flag MOD_POC_BADGE
// PoC Jalon 1 : badge discret « [Modded] » en haut à gauche, posé une fois le cœur initialisé.
// Aucune logique de jeu touchée ; la profondeur maximale garde le badge au-dessus de l'interface.
_global.LDDF.register("poc-badge", function(loader)
{
   var tf = _root.createTextField("lddfBadge", 1048000, 2, 1, 160, 16);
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
