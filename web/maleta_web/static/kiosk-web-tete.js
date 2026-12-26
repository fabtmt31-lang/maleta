// La Maleta en linha : charge dans <head> de l'ecran de jeu (mode web), avant
// la mise a l'echelle de la scene (templates/kiosk.html, layoutStage).
//
// Sur ordinateur et tablette : rien ne change (scene 1280x720).
// Sur telephone (ecran tactile sans souris) :
//   - paysage : scene moins haute (560 au lieu de 720), donc tout est plus
//     gros ; classe « web-compact » pour les ajustements (kiosk-mobile.css) ;
//   - portrait : scene etroite de 540 de large et aussi haute que l'ecran ;
//     classe « web-portrait » (mises en page portrait, kiosk-mobile.css).
(function () {
  "use strict";
  window.MALETA_WEB = true;  // lu par kiosk.js
  var root = document.documentElement;
  var touch = false;
  try {
    touch = window.matchMedia("(hover: none) and (pointer: coarse)").matches;
  } catch (e) { /* tres vieux navigateur */ }
  if (/[?&]tactile=1\b/.test(location.search)) touch = true;  // essais
  if (touch) root.classList.add("web-tactile");

  var COMPACT_H = 560, PORTRAIT_W = 540;

  window.maletaStageLayout = function (w, h) {
    var portrait = touch && h > w;
    // Petit ecran en paysage : telephone (une tablette garde la scene normale).
    var compact = touch && !portrait && h < 600;
    root.classList.toggle("web-portrait", portrait);
    root.classList.toggle("web-compact", compact);
    if (portrait) {
      var scale = w / PORTRAIT_W;
      return { scale: scale, sw: PORTRAIT_W, sh: h / scale };
    }
    if (compact) {
      var s = h / COMPACT_H;
      return { scale: s, sw: Math.max(960, w / s), sh: COMPACT_H };
    }
    return null;
  };
})();
