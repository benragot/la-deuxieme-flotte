// @flag MOD_MAP_LOADING_FIX
// « Chargement de la carte… » qui reste affiché ~40 s sur une carte déjà chargée (vu le 4/12).
// Au changement de carte, le client reçoit GA;2 (dofus.aks.GameActions#onActions) et met dans la file
// d'actions du perso : gfx.clear, clearGame, une attente de 50 ms, PUIS l'affichage du message
// (CenterText « CenterTextMap », timer 40000). Le message n'est retiré que par
// DofusBattlefield#onMapLoaded. Si la carte (reçue par GDM, envoyé AVANT GA;2 par Araknemu) est
// construite pendant ces 50 ms (fichier local + 60 FPS : 2-3 images de 16 ms), onMapLoaded passe
// avant l'affichage et le message reste jusqu'à la fin de son timer.
// Correctif : ne pas afficher « CenterTextMap » quand la carte est déjà construite
// (Battlefield#isMapBuild : faux après gfx.clear, vrai dans DispatchMapLoaded juste avant onMapLoaded).
_global.LDDF.register("map-loading", function(loader)
{
   var L = _global.LDDF;
   var G = _global.ank.gapi.Gapi;
   L.origLoadUIComponent = G.prototype.loadUIComponent;
   G.prototype.loadUIComponent = function(sLink, sInstanceName, oParams, oInitParams)
   {
      var L = _global.LDDF;
      if (sInstanceName == "CenterTextMap" && _global.API.gfx.isMapBuild == true)
      {
         L.mapLoadingSkipped = (L.mapLoadingSkipped == undefined ? 0 : L.mapLoadingSkipped) + 1;
         return undefined;
      }
      return L.origLoadUIComponent.apply(this, arguments);
   };
});
