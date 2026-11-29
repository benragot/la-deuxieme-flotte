// @flag MOD_FIGHT_FAST_ANIM
// Sorts / animations rapides EN COMBAT. Mécanique du client (ank.utils.Sequencer) :
//   - une action « bloquante » (waitEnd) arme Timer.setTimer(obj, "sequencer", seq, onActionTimeOut, délai, [id]) ;
//   - elle se termine quand le clip appelle seq.onActionEnd() (GAC.applyEnd pour les animations de sprite,
//     MovieClip.end() pour les effets de sorts) ou, à défaut, quand le délai expire (10 s par défaut) ;
//   - le GKK<id> (actionAck) est une action NON bloquante placée derrière : il part dès que la file avance.
// Le mod plafonne à FIGHT_ANIM_MAX_MS le délai des seules actions d'animation (setAnim, setSpriteAnim,
// addEffect) : la file avance par le chemin natif onActionTimeOut -> onActionEnd, donc le GKK part
// normalement, plus tôt. L'animation continue de s'afficher en parallèle.
// Garde-fou : la fin tardive d'une animation écourtée appellerait onActionEnd() sur une AUTRE action
// (le client ne vérifie pas l'identifiant). Chaque écourtement est compté sur le séquenceur ; une fin de
// clip qui arrive alors que la tête de file n'est pas une animation en cours est absorbée.
_global.LDDF.register("fight-fast-anim", function(loader)
{
   var L = _global.LDDF;
   L.animCap = L.cfgNumber("FIGHT_ANIM_MAX_MS", 400, 100, 5000);
   L.animFns = [_global.ank.battlefield.mc.Sprite.prototype.setAnim, _global.ank.battlefield.SpriteHandler.prototype.setSpriteAnim, _global.ank.battlefield.Battlefield.prototype.setSpriteAnim, _global.ank.battlefield.VisualEffectHandler.prototype.addEffect];
   L.isAnimAction = function(a)
   {
      if (a == undefined || a.waitEnd != true)
      {
         return false;
      }
      var f = _global.LDDF.animFns;
      var i = 0;
      while (i < f.length)
      {
         if (a.fn == f[i])
         {
            return true;
         }
         i++;
      }
      return false;
   };
   L.swallowEnd = function(seq)
   {
      if (!(seq instanceof _global.ank.utils.Sequencer) || !(seq._lddfStray > 0))
      {
         return false;
      }
      if (!_global.LDDF.isFight())
      {
         seq._lddfStray = 0;
         return false;
      }
      if (seq._bPlaying && _global.LDDF.isAnimAction(seq._aActions[0]))
      {
         return false;
      }
      seq._lddfStray = seq._lddfStray - 1;
      return true;
   };
   // 1. Plafond du délai des animations bloquantes
   L.origSetTimer = _global.ank.utils.Timer.setTimer;
   _global.ank.utils.Timer.setTimer = function(mRefObject, sLayer, mFuncObject, fFunction, nInterval, aParams, bRepeat)
   {
      var L = _global.LDDF;
      if (sLayer == "sequencer" && nInterval > L.animCap && mFuncObject instanceof _global.ank.utils.Sequencer && L.isFight())
      {
         var head = mFuncObject._aActions[0];
         if (head != undefined && head.id == aParams[0] && L.isAnimAction(head))
         {
            nInterval = L.animCap;
            mFuncObject._lddfCapId = head.id;
         }
      }
      return L.origSetTimer.apply(_global.ank.utils.Timer, [mRefObject, sLayer, mFuncObject, fFunction, nInterval, aParams, bRepeat]);
   };
   // 2. Comptage des animations effectivement écourtées
   var Q = _global.ank.utils.Sequencer.prototype;
   L.origTimeOut = Q.onActionTimeOut;
   Q.onActionTimeOut = function(nActionID)
   {
      if (nActionID != undefined && nActionID == this._lddfCapId && this._aActions[0].id == nActionID)
      {
         var n = Number(this._lddfStray);
         if (isNaN(n))
         {
            n = 0;
         }
         this._lddfStray = Math.min(n + 1, 8);
         this._lddfCapId = undefined;
      }
      return _global.LDDF.origTimeOut.apply(this, arguments);
   };
   // 3. Absorption des fins tardives (effets de sorts et animations de sprites)
   if (MovieClip.prototype.end == undefined)
   {
      _global.ank.utils.Extensions.addExtensions();
   }
   L.origMcEnd = MovieClip.prototype.end;
   MovieClip.prototype.end = function(seq)
   {
      var s = seq;
      if (s == undefined)
      {
         s = this.getFirstParentProperty("_ACTION").sequencer;
      }
      if (_global.LDDF.swallowEnd(s))
      {
         return undefined;
      }
      return _global.LDDF.origMcEnd.apply(this, arguments);
   };
   var G = _global.ank.battlefield.GlobalSpriteHandler.prototype;
   L.origApplyEnd = G.applyEnd;
   G.applyEnd = function(mc)
   {
      var d = this.getSpriteData(mc);
      if (d != undefined && !d.bAnimLoop && _global.LDDF.swallowEnd(d.sequencer))
      {
         return undefined;
      }
      return _global.LDDF.origApplyEnd.apply(this, arguments);
   };
});
