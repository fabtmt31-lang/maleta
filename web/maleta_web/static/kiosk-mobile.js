// La Maleta en linha : telephone et tablette (ecran tactile). Rien ne se passe
// sur ordinateur : tout est sous la classe « web-tactile » posee par
// kiosk-web-tete.js. Mise en page : kiosk-mobile.css.
//
//   - plein ecran au toucher de « Començar » (Android ; iPhone : voir l'appli) ;
//   - « Ajouter a l'ecran d'accueil » : bouton (Android) ou explication (iPhone) ;
//   - bouton « ← » dans les jeux (a la place de Echap) ;
//   - bouton « i » du menu : pages du site, installation ;
//   - « Vira lo telefòn » pour les jeux qui ne se jouent qu'en paysage ;
//   - vibration a la bonne / mauvaise reponse ;
//   - initiales d'un recòrd avec le clavier du telephone ;
//   - Calandreta golut : toucher n'importe ou = saut.
(function () {
  "use strict";
  const root = document.documentElement;
  if (!root.classList.contains("web-tactile")) return;

  const top = (() => { try { return window.top.document ? window.top : window; } catch (e) { return window; } })();
  const post = (url, body) => fetch(url, {
    method: "POST", headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  }).catch(() => {});
  const action = (name) => post("/dev/action/" + encodeURIComponent(name));
  const ICON = {
    back: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>',
    info: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.01"/></svg>',
    share: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12M8 7l4-4 4 4"/><path d="M5 11v8a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-8"/></svg>',
    rotate: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="7" y="2" width="10" height="20" rx="2"/><path d="M3 15a9 9 0 0 0 6 6M21 9a9 9 0 0 0-6-6"/><path d="M3 15l-.5-3M3 15l3-.5M21 9l.5 3M21 9l-3 .5"/></svg>',
  };

  // --- Appareil -------------------------------------------------------------------
  const ua = navigator.userAgent || "";
  const isIOS = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
  function isInstalled() {
    try {
      return top.matchMedia("(display-mode: fullscreen)").matches || top.matchMedia("(display-mode: standalone)").matches
        || top.navigator.standalone === true;
    } catch (e) { return false; }
  }
  const canInstallAndroid = () => !!(top.maletaInstallPrompt);

  // --- Plein ecran ------------------------------------------------------------------
  function fullscreenTarget() {
    return window.frameElement || document.documentElement;
  }
  function isFullscreen() {
    try { return !!(top.document.fullscreenElement || top.document.webkitFullscreenElement); } catch (e) { return false; }
  }
  function enterFullscreen() {
    if (isInstalled() || isFullscreen()) return;
    const el = fullscreenTarget();
    const req = el.requestFullscreen || el.webkitRequestFullscreen;
    if (!req) return;  // iPhone : pas de plein ecran pour une page (voir l'appli)
    try {
      const p = req.call(el, { navigationUI: "hide" });
      if (p && p.catch) p.catch(() => {});
    } catch (e) { /* refuse */ }
  }
  // Paysage force (Android, en plein ecran) pour les jeux qui le demandent.
  function lockLandscape(lock) {
    const o = top.screen && top.screen.orientation;
    if (!o || !o.lock) return;
    try {
      if (lock) { const p = o.lock("landscape"); if (p && p.catch) p.catch(() => {}); }
      else if (o.unlock) o.unlock();
    } catch (e) { /* non pris en charge */ }
  }

  // --- Installer l'appli ----------------------------------------------------------
  function installHtml() {
    if (isInstalled()) return "";
    if (canInstallAndroid()) {
      return `<div class="mob-install"><b>Juga sens las barras del navigador</b>
        <button type="button" class="mob-install-btn">Installar l'aplicacion</button></div>`;
    }
    if (isIOS) {
      return `<div class="mob-install"><b>Juga en plen ecran</b>
        <span>Touche ${ICON.share} puis « Sur l'écran d'accueil » : La Maleta s'ouvrira comme une appli, sans barres.</span></div>`;
    }
    return "";
  }
  function bindInstall(box) {
    const btn = box.querySelector(".mob-install-btn");
    if (!btn) return;
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const prompt = top.maletaInstallPrompt;
      if (!prompt) return;
      prompt.prompt();
      if (prompt.userChoice) prompt.userChoice.then(() => { top.maletaInstallPrompt = null; btn.closest(".mob-install").remove(); });
    });
  }

  // --- « Començar » : plein ecran au meme toucher -----------------------------------
  function adaptComencar() {
    const card = document.querySelector("#web-comencar .web-card");
    if (!card || card.dataset.mob) return;
    card.dataset.mob = "1";
    const note = card.querySelector(".web-note");
    if (note) note.textContent = "🔊 Monte le son : les jeux parlent occitan. Touche l'écran pour jouer.";
    let seen = 0;
    try { seen = parseInt(localStorage.getItem("maleta_install_vist") || "0", 10); } catch (e) { /* rien */ }
    if (seen < 3) {
      const html = installHtml();
      if (html) {
        card.insertAdjacentHTML("beforeend", html);
        bindInstall(card);
        try { localStorage.setItem("maleta_install_vist", String(seen + 1)); } catch (e) { /* rien */ }
      }
    }
    // Avant le gestionnaire de kiosk-web.js (le geste est encore « frais »).
    const go = card.querySelector(".web-go");
    if (go) go.addEventListener("click", enterFullscreen, true);
  }

  // --- Boutons « ← » et « i » ---------------------------------------------------------
  const NO_BACK = new Set(["screen-menu", "screen-attract", "screen-initials", "screen-externe"]);
  function addButtons() {
    if (!document.getElementById("mob-back")) {
      const back = document.createElement("button");
      back.type = "button";
      back.id = "mob-back";
      back.className = "mob-back";
      back.title = "Tornar";
      back.setAttribute("aria-label", "Tornar");
      back.innerHTML = ICON.back;
      back.addEventListener("click", (e) => { e.stopPropagation(); back.blur(); action("back"); });
      document.body.appendChild(back);
    }
    const icons = document.querySelector(".menu-extra-icons");
    if (icons && !icons.querySelector(".mob-info-btn")) {
      const info = document.createElement("button");
      info.type = "button";
      info.className = "icon-btn web-btn mob-info-btn";
      info.title = "Informacions";
      info.setAttribute("aria-label", "Informacions");
      info.innerHTML = ICON.info;
      info.addEventListener("click", (e) => { e.stopPropagation(); info.blur(); showInfo(); });
      icons.insertBefore(info, icons.firstChild);
    }
  }
  function showInfo() {
    let o = document.getElementById("mob-info");
    if (o) o.remove();
    o = document.createElement("div");
    o.id = "mob-info";
    o.className = "web-overlay";
    o.innerHTML = `<div class="web-card mob-info-card" role="dialog" aria-label="Informacions">
      <div class="web-kicker">La Maleta Occitana</div>
      <a class="mob-link" href="/qu-es-aquo" target="_top">Qu'es aquò ?</a>
      <a class="mob-link" href="/mentions-legales" target="_top">Mentions légales</a>
      ${installHtml()}
      <p class="web-note">Carte : © contributeurs OpenStreetMap</p>
      <button type="button" class="web-retry mob-close">Tornar al jòc</button></div>`;
    document.body.appendChild(o);
    bindInstall(o);
    o.addEventListener("click", (e) => { e.stopPropagation(); if (e.target === o || e.target.closest(".mob-close")) o.remove(); });
  }

  // --- Ecran affiche : bouton « ← », « Vira lo telefòn » ---------------------------
  // Jeux qui ne se jouent qu'en paysage (grille, carte, deux joueurs, canvas).
  const LANDSCAPE_ONLY = new Set(["screen-memoria", "screen-golut", "screen-carta", "screen-duel"]);
  let current = null;
  function visibleScreen() {
    const s = document.querySelector(".screen:not(.hidden)");
    return s ? s.id : null;
  }
  function onScreen() {
    const id = visibleScreen();
    if (id === current) return;
    current = id;
    const back = document.getElementById("mob-back");
    if (back) back.classList.toggle("hidden", !id || NO_BACK.has(id));
    const landscape = LANDSCAPE_ONLY.has(id);
    root.classList.toggle("web-need-landscape", landscape);
    if (isFullscreen()) lockLandscape(landscape);
    if (id === "screen-initials") prepareInitials();
  }
  function addRotate() {
    if (document.getElementById("mob-rotate")) return;
    const r = document.createElement("div");
    r.id = "mob-rotate";
    r.className = "mob-rotate";
    r.innerHTML = `${ICON.rotate}<b>Vira lo telefòn</b><span>Aqueste jòc se juga de travèrs.</span>
      <button type="button" class="web-retry">Tornar al menú</button>`;
    r.querySelector("button").addEventListener("click", (e) => { e.stopPropagation(); action("back"); });
    document.body.appendChild(r);
  }

  // --- Initiales d'un recòrd : clavier du telephone ----------------------------------
  let initialsInput = null;
  function prepareInitials() {
    if (!initialsInput) {
      initialsInput = document.createElement("input");
      initialsInput.type = "text";
      initialsInput.className = "mob-initials-input";
      initialsInput.maxLength = 4;
      initialsInput.autocapitalize = "characters";
      initialsInput.autocomplete = "off";
      initialsInput.spellcheck = false;
      initialsInput.setAttribute("enterkeyhint", "done");
      initialsInput.setAttribute("aria-label", "Inicialas");
      initialsInput.addEventListener("input", () => {
        const text = initialsInput.value.toUpperCase().replace(/[^A-Z]/g, "").slice(0, 4);
        if (initialsInput.value !== text) initialsInput.value = text;
        post("/records/letters", { text });
      });
      initialsInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter") { e.preventDefault(); initialsInput.blur(); action("select"); }
        e.stopPropagation();
      });
      document.body.appendChild(initialsInput);
      const boxes = document.getElementById("initials-boxes");
      if (boxes) boxes.addEventListener("click", () => initialsInput.focus());
    }
    initialsInput.value = "";
    const foot = document.querySelector("#screen-initials footer");
    if (foot && !foot.querySelector(".mob-keyboard-btn")) {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "web-hint-btn mob-keyboard-btn";
      b.textContent = "Escriure";
      b.addEventListener("click", (e) => { e.stopPropagation(); initialsInput.focus(); });
      foot.insertBefore(b, foot.querySelector(".web-hint-btn"));
    }
  }

  // --- Vibration a la bonne / mauvaise reponse ----------------------------------------
  const GOOD = new Set(["correct", "match"]);
  const BAD = new Set(["wrong", "mismatch", "timeout"]);
  let lastFeedback = null;
  function findFeedback(payload) {
    if (!payload || typeof payload !== "object") return null;
    if (typeof payload.feedback === "string") return payload.feedback;
    for (const k in payload) {
      const v = payload[k];
      if (v && typeof v === "object" && !Array.isArray(v) && typeof v.feedback === "string") return v.feedback;
    }
    return null;
  }
  function vibrate(pattern) {
    try { if (navigator.vibrate) navigator.vibrate(pattern); } catch (e) { /* rien */ }
  }
  function bindSocket() {
    const socket = window.maletaSocket;
    if (!socket) return;
    socket.on("state_changed", (payload) => {
      const fb = findFeedback(payload);
      if (fb && fb !== lastFeedback) {
        if (GOOD.has(fb)) vibrate(35);
        else if (BAD.has(fb)) vibrate([70, 50, 70]);
      }
      lastFeedback = fb;
      setTimeout(onScreen, 0);
    });
  }

  // --- Calandreta golut : toucher n'importe ou = saut -------------------------------
  let touchStart = null;
  document.addEventListener("pointerdown", (e) => {
    if (e.pointerType !== "touch") return;
    touchStart = { x: e.clientX, y: e.clientY, t: Date.now() };
  }, true);
  document.addEventListener("pointerup", (e) => {
    if (e.pointerType !== "touch" || !touchStart) return;
    const quick = Date.now() - touchStart.t < 260 && Math.hypot(e.clientX - touchStart.x, e.clientY - touchStart.y) < 18;
    touchStart = null;
    let g = null;
    try { g = typeof golut !== "undefined" ? golut : null; } catch (err) { g = null; }
    if (quick && g && current === "screen-golut" && !e.target.closest("button") && typeof golutJump === "function") golutJump();
  }, true);

  // --- Textes qui parlent de boutons : on parle de toucher l'ecran ---------------------
  function adaptTexts() {
    document.querySelectorAll(".fin-hint").forEach((h) => {
      if (h.dataset.mob) return;
      h.dataset.mob = "1";
      h.textContent = "Toca l'ecran per tornar al menú";
    });
    document.querySelectorAll(".fin-record span").forEach((s) => {
      if (s.dataset.mob) return;
      s.dataset.mob = "1";
      s.textContent = "Novèl recòrd ! Toca l'ecran per marcar tas inicialas";
    });
    const note = document.querySelector("#screen-initials .rec-note");
    if (note && !note.dataset.mob) {
      note.dataset.mob = "1";
      note.textContent = "Toca « Escriure » per picar tas inicialas · Te vòls pas marcar : « Passar ».";
    }
  }

  // --- Mise en place ------------------------------------------------------------------
  function start() {
    adaptTexts();
    addButtons();
    addRotate();
    adaptComencar();
    bindSocket();
    onScreen();
    new MutationObserver(() => { addButtons(); adaptComencar(); onScreen(); })
      .observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ["class"] });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
