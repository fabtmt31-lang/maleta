// La Maleta en linha : la souris dans tous les jeux (mode web seulement).
//
// Deja cliquables sur la borne (ecran tactile) et donc pas repris ici :
// images de Qué ausisses ?, pictos de Ont es ?, cartes et filtres d'Escota,
// boutons « tornar escotar ». Deja geres par kiosk-demo.js : tuiles du menu,
// cartes Memòria, reponses de Ven de l'occitan, du Quiz et du Duèl, clic
// droit = retour. Ce fichier ajoute le reste :
//   - fin de partie (golut, Qué ausisses, Ont es) : clic = continuer ;
//   - initiales d'un recòrd : clic sur une case, ▲ ▼, molette, boutons
//     « Validar » et « Passar » (les lettres se tapent aussi au clavier) ;
//   - tableau des recòrds : clic sur un onglet de jeu, bouton « Tornar » ;
//   - Calandreta golut : l'alouette suit la souris, clic = saut ;
//   - Escota (lecture) : clic sur la barre = aller a ce moment, bouton « Tornar ».
(function () {
  "use strict";

  const post = (url, body) => fetch(url, {
    method: "POST",
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  }).catch(() => {});
  const action = (name) => post("/dev/action/" + encodeURIComponent(name));
  const visible = (id) => {
    const el = document.getElementById(id);
    return el && !el.classList.contains("hidden");
  };
  // Plusieurs appuis de suite : les uns apres les autres, dans l'ordre.
  let queue = Promise.resolve();
  const actions = (name, count) => {
    for (let i = 0; i < count; i++) queue = queue.then(() => action(name));
  };
  const indexIn = (el) => Array.prototype.indexOf.call(el.parentElement.children, el);
  const selectedIndex = (parent, cls) => {
    const sel = parent && parent.querySelector("." + cls + ".selected");
    return sel ? indexIn(sel) : -1;
  };

  function webButton(label, onClick, extra) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "web-hint-btn" + (extra ? " " + extra : "");
    b.textContent = label;
    b.addEventListener("click", (e) => { e.stopPropagation(); b.blur(); onClick(); });
    return b;
  }

  // Boutons ajoutes une fois dans les pieds d'ecran.
  function addButtons() {
    const add = (screenId, buttons) => {
      const foot = document.querySelector("#" + screenId + " footer");
      if (!foot || foot.querySelector(".web-hint-btn")) return;
      buttons.forEach((b) => foot.appendChild(b));
    };
    add("screen-initials", [
      webButton("Validar", () => action("select"), "web-hint-main"),
      webButton("Passar", () => action("quiz_b")),
    ]);
    add("screen-records", [webButton("Tornar al menú", () => action("back"))]);
    add("screen-escota-play", [webButton("Tornar a la lista", () => action("back"))]);
    add("screen-escota", [webButton("Tornar al menú", () => action("back"))]);
    const golutFoot = document.querySelector("#screen-golut footer");
    if (golutFoot && !golutFoot.querySelector(".web-golut-hint")) {
      const hint = document.createElement("span");
      hint.className = "hint web-golut-hint";
      hint.textContent = "o la mirga : seguís lo cursor, clic per sautar, roleta per s'aparar";
      golutFoot.appendChild(hint);
    }
  }

  // --- Clics --------------------------------------------------------------------
  const FIN_SCREENS = ["screen-golut-fin", "screen-qa-fin", "screen-carta-fin"];

  document.addEventListener("click", (event) => {
    if (event.button !== 0) return;
    const t = event.target;
    if (!t.closest || t.closest("button, a, .web-overlay")) return;

    // Fin de partie : continuer.
    const screen = t.closest(".screen");
    if (screen && FIN_SCREENS.indexOf(screen.id) !== -1) { action("select"); return; }

    // Initiales : case visee, puis lettre suivante / precedente.
    let el;
    if ((el = t.closest("#initials-boxes > .initial-box"))) {
      const target = indexIn(el);
      const current = selectedIndex(el.parentElement, "initial-box");
      if (current !== -1 && target !== current) {
        actions(target > current ? "right" : "left", Math.abs(target - current));
      }
      if (t.closest(".initial-arrow.up")) actions("up", 1);
      else if (t.closest(".initial-arrow.down")) actions("down", 1);
      return;
    }

    // Recòrds : onglet du jeu.
    if ((el = t.closest("#records-tabs > .rec-tab"))) {
      const target = indexIn(el);
      const current = selectedIndex(el.parentElement, "rec-tab");
      if (current !== -1 && target !== current) actions(target > current ? "right" : "left", Math.abs(target - current));
      return;
    }

    // Escota : clic sur la barre de progression.
    if ((el = t.closest("#screen-escota-play .esc-track"))) {
      const media = ["escota-video", "escota-audio"].map((id) => document.getElementById(id))
        .find((m) => m && !m.classList.contains("hidden") && m.currentSrc);
      if (media && isFinite(media.duration) && media.duration > 0) {
        const r = el.getBoundingClientRect();
        media.currentTime = Math.max(0, Math.min(1, (event.clientX - r.left) / r.width)) * media.duration;
      }
    }
  });

  // Molette sur les initiales : changer la lettre de la case choisie.
  let wheelAt = 0;
  document.addEventListener("wheel", (event) => {
    if (!visible("screen-initials") || !event.target.closest || !event.target.closest("#initials-boxes")) return;
    event.preventDefault();
    const now = Date.now();
    if (now - wheelAt < 120) return;
    wheelAt = now;
    actions(event.deltaY < 0 ? "up" : "down", 1);
  }, { passive: false });

  // --- Calandreta golut : l'alouette suit la souris -------------------------------
  // `golut` : etat du jeu en cours (kiosk-jocs-v19.js, variable globale).
  function golutState() {
    try { return typeof golut !== "undefined" ? golut : null; } catch (e) { return null; }
  }
  document.addEventListener("pointermove", (event) => {
    const g = golutState();
    if (!g || event.pointerType !== "mouse" || event.buttons || !g.canvas) return;
    if (!event.target.closest || !event.target.closest("#screen-golut")) return;
    const rect = g.canvas.getBoundingClientRect();
    g.pointerX = (event.clientX - rect.left) * (g.w / (rect.width || g.w));
  });
  // Clic = saut, partout. Capture : la borne (kiosk-jocs-v19.js) ferait
  // « s'aparar » quand on clique sur l'alouette, or elle suit le curseur :
  // a la souris, s'aparar = roulette vers le bas (ou ↓ / 2 au clavier).
  document.addEventListener("pointerdown", (event) => {
    const g = golutState();
    if (!g || event.pointerType !== "mouse" || event.button !== 0 || !g.canvas) return;
    if (!event.target.closest || !event.target.closest("#screen-golut") || event.target.closest("button")) return;
    event.stopPropagation();
    const rect = g.canvas.getBoundingClientRect();
    g.pointerX = (event.clientX - rect.left) * (g.w / (rect.width || g.w));
    if (typeof golutJump === "function") golutJump();
  }, true);
  let golutWheelAt = 0;
  document.addEventListener("wheel", (event) => {
    const g = golutState();
    if (!g || !event.target.closest || !event.target.closest("#screen-golut")) return;
    event.preventDefault();
    const now = Date.now();
    if (event.deltaY <= 0 || now - golutWheelAt < 300) return;
    golutWheelAt = now;
    if (typeof golutShield === "function") golutShield();
  }, { passive: false });
  // Relacher le bouton ne doit pas arreter l'alouette (kiosk-jocs-v19.js remet
  // pointerX a null) : on la laisse suivre le curseur.
  document.addEventListener("pointerup", (event) => {
    const g = golutState();
    if (!g || event.pointerType !== "mouse" || !g.canvas) return;
    const rect = g.canvas.getBoundingClientRect();
    setTimeout(() => { if (golutState() === g) g.pointerX = (event.clientX - rect.left) * (g.w / (rect.width || g.w)); }, 0);
  });
  // Les fleches reprennent la main sur la souris.
  window.addEventListener("keydown", (event) => {
    const g = golutState();
    if (g && /^Arrow/.test(event.key)) g.pointerX = null;
  }, true);
  document.addEventListener("mouseleave", () => { const g = golutState(); if (g) g.pointerX = null; });

  // --- Mise en place --------------------------------------------------------------
  const start = addButtons;  // pieds d'ecran fixes (templates/kiosk.html)
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
