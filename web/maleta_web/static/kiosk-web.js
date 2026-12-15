// La Maleta en linha : ce qui s'ajoute a l'ecran de jeu de la borne
// (templates/kiosk.html, mode web seulement). Voir docs/cahier-des-charges-web.md §4.
(function () {
  "use strict";
  const ICON = {
    sound: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11 5 6 9H2v6h4l5 4V5z"/><path d="M15.5 8.5a5 5 0 0 1 0 7M19 5a10 10 0 0 1 0 14"/></svg>',
    mute: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11 5 6 9H2v6h4l5 4V5z"/><path d="m22 9-6 6M16 9l6 6"/></svg>',
    full: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 3H5a2 2 0 0 0-2 2v3M21 8V5a2 2 0 0 0-2-2h-3M3 16v3a2 2 0 0 0 2 2h3M16 21h3a2 2 0 0 0 2-2v-3"/></svg>',
    keys: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="2" y="6" width="20" height="13" rx="2"/><path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M7 15h10"/></svg>',
    play: '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>',
  };

  // --- Son : coupe / remis (memorise dans le navigateur) ---------------------
  let muted = false;
  try { muted = localStorage.getItem("maleta_muet") === "1"; } catch (e) { /* navigation privee */ }
  const nativePlay = HTMLMediaElement.prototype.play;
  HTMLMediaElement.prototype.play = function () {
    this.muted = muted;
    return nativePlay.apply(this, arguments);
  };
  function applyMute() {
    document.querySelectorAll("audio, video").forEach((m) => { m.muted = muted; });
    document.querySelectorAll(".web-sound-btn").forEach((b) => {
      b.innerHTML = muted ? ICON.mute : ICON.sound;
      b.title = muted ? "Remetre lo son" : "Copar lo son";
      b.setAttribute("aria-label", b.title);
    });
  }
  function toggleMute() {
    muted = !muted;
    try { localStorage.setItem("maleta_muet", muted ? "1" : "0"); } catch (e) { /* rien */ }
    applyMute();
  }

  // --- Plein ecran (le cadre du jeu dans la page d'accueil) -----------------
  function toggleFullscreen() {
    const doc = (window.top && window.top.document) || document;
    if (doc.fullscreenElement) { doc.exitFullscreen().catch(() => {}); return; }
    const target = window.frameElement || document.documentElement;
    if (target.requestFullscreen) target.requestFullscreen().catch(() => {});
  }

  function addMenuButtons() {
    const icons = document.querySelector(".menu-extra-icons");
    if (!icons || icons.querySelector(".web-sound-btn")) return;
    const sound = document.createElement("button");
    sound.type = "button";
    sound.className = "icon-btn web-btn web-sound-btn";
    sound.addEventListener("click", (e) => { e.stopPropagation(); toggleMute(); sound.blur(); });
    const full = document.createElement("button");
    full.type = "button";
    full.className = "icon-btn web-btn web-full-btn";
    full.title = "Plen ecran";
    full.setAttribute("aria-label", "Plen ecran");
    full.innerHTML = ICON.full;
    full.addEventListener("click", (e) => { e.stopPropagation(); toggleFullscreen(); full.blur(); });
    icons.appendChild(sound);
    icons.appendChild(full);
    applyMute();
  }

  // --- Textes propres au site ------------------------------------------------
  function setText(el, text) {
    if (el && el.textContent !== text) el.textContent = text;  // jamais de boucle avec l'observateur
  }
  function adaptTexts() {
    document.querySelectorAll(".nfc-banner").forEach((banner) => {
      const icon = banner.querySelector(".nfc-banner-icon");
      if (icon && !icon.dataset.web) { icon.dataset.web = "1"; icon.innerHTML = ICON.keys; }
      setText(banner.querySelector(".nfc-banner-oc"), "Juga amb lo clavièr o la mirga");
      setText(banner.querySelector(".nfc-banner-fr"),
        "Flèches pour choisir, Entrée pour valider, Échap pour revenir — ou clique directement sur un jeu.");
    });
    setText(document.querySelector("#records-all-box h2"), "Los 7 darrièrs jorns");
  }

  // --- Fenetres par-dessus le jeu -----------------------------------------------
  function overlay(id, html) {
    let o = document.getElementById(id);
    if (!o) {
      o = document.createElement("div");
      o.id = id;
      o.className = "web-overlay";
      document.body.appendChild(o);
    }
    o.innerHTML = html;
    return o;
  }
  const key = (k) => `<kbd>${k}</kbd>`;

  function showComencar() {
    const o = overlay("web-comencar", `<div class="web-card" role="dialog" aria-labelledby="web-comencar-title">
      <div class="web-kicker">La Maleta Occitana</div>
      <h1 id="web-comencar-title">Juga en occitan !</h1>
      <p class="web-lead">Des jeux pour découvrir l'occitan, en famille ou en classe.</p>
      <button type="button" class="web-go">${ICON.play}<span>Començar</span></button>
      <div class="web-keys">
        <span>${key("← ↑ → ↓")} causir</span><span>${key("Entrée")} validar</span>
        <span>${key("Échap")} tornar</span><span>${key("1")}${key("2")}${key("3")} respondre</span>
      </div>
      <p class="web-note">🔊 Monte le son : les jeux parlent occitan. Sur tablette ou téléphone, touche l'écran.</p>
    </div>`);
    const go = () => {
      // Le clic debloque le son (regle des navigateurs, Safari compris).
      const a = document.getElementById("object-audio");
      if (a) { try { a.muted = true; const p = nativePlay.call(a); if (p) p.then(() => { a.pause(); a.muted = muted; }).catch(() => {}); } catch (e) { /* rien */ } }
      o.remove();
      window.focus();
    };
    o.querySelector(".web-go").addEventListener("click", (e) => { e.stopPropagation(); go(); });
    o.addEventListener("click", (e) => e.stopPropagation());
    const onKey = (e) => {
      if (!document.getElementById("web-comencar")) { document.removeEventListener("keydown", onKey, true); return; }
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault(); e.stopImmediatePropagation(); go();
        document.removeEventListener("keydown", onKey, true);
      } else {
        e.stopImmediatePropagation();
      }
    };
    document.addEventListener("keydown", onKey, true);
    o.querySelector(".web-go").focus();
  }

  function showFull() {
    overlay("web-full", `<div class="web-card"><div class="web-emoji">🎒</div>
      <h1>Tròp de monde,<br>torna lèu !</h1>
      <p class="web-lead">Il y a trop de joueurs en ce moment. Réessaie dans quelques minutes.</p>
      <button type="button" class="web-retry" onclick="window.location.reload()">Tornar ensajar</button></div>`);
  }

  let lostTimer = null;
  function connectionLost() {
    clearTimeout(lostTimer);
    lostTimer = setTimeout(() => {
      const t = overlay("web-lost", `<div class="web-toast">Connexion perduda… La partida tòrna tre que la connexion es restablida.</div>`);
      t.classList.add("web-overlay-toast");
    }, 1500);
  }
  function connectionBack() {
    clearTimeout(lostTimer);
    const t = document.getElementById("web-lost");
    if (t) t.remove();
  }

  // --- Garde la partie en vie tant qu'on joue (lecture d'une video...) -----
  let lastInteraction = Date.now();
  ["keydown", "pointerdown", "touchstart"].forEach((ev) =>
    document.addEventListener(ev, () => { lastInteraction = Date.now(); }, { capture: true, passive: true }));
  function anyMediaPlaying() {
    return Array.from(document.querySelectorAll("audio, video")).some((m) => !m.paused && !m.ended);
  }

  function bindSocket() {
    const socket = window.maletaSocket;
    if (!socket) return;
    socket.on("parties_full", showFull);
    socket.on("party_renewed", () => window.location.reload());
    socket.on("disconnect", connectionLost);
    socket.on("connect", connectionBack);
    setInterval(() => {
      if (document.visibilityState !== "visible") return;
      if (Date.now() - lastInteraction < 20 * 60 * 1000 || anyMediaPlaying()) socket.emit("ping_partida", {});
    }, 120 * 1000);
  }

  // Raccourci Ctrl+Alt+A de la borne : pas d'admin depuis le jeu en ligne.
  window.addEventListener("keydown", (e) => {
    if (e.ctrlKey && e.altKey && e.key.toLowerCase() === "a") e.stopImmediatePropagation();
  }, true);

  function start() {
    addMenuButtons();
    adaptTexts();
    bindSocket();
    showComencar();
    // kiosk.js redessine certains ecrans : on remet les boutons si besoin.
    new MutationObserver(() => { addMenuButtons(); adaptTexts(); })
      .observe(document.body, { childList: true, subtree: true });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
