// v1.94 : « Ont es ? » -- la carte du village. Tout le deroulement est decide
// par le serveur (game_controller.py) : cette page affiche la carte, les
// pictos, le viseur (qui saute de picto en picto), la bulle du lieu trouve et
// joue les sons (phrase, puis nom du lieu et nom du commerce).
"use strict";

const CARTA_RING = 2 * Math.PI * 25;
const CARTA_HUD_H = 106;      // haut de la carte dans la scene 1280 x 720
const CARTA_FOOT_H = 58;      // place gardee pour les aides en bas
let cartaKey = null;
let cartaFeedbackKey = null;
let cartaReplay = 0;
let cartaClock = null;
let cartaMapKey = null;
let cartaQueue = [];

function cartaAudio() { return document.getElementById("carta-audio"); }

function cartaPlayList(list) {
  const audio = cartaAudio();
  cartaQueue = (list || []).filter(Boolean);
  const next = () => {
    const src = cartaQueue.shift();
    if (!src) return;
    audio.src = src;
    audio.currentTime = 0;
    audio.play().catch(() => next());
  };
  audio.onended = next;
  audio.onerror = next;
  if (!audio.paused) audio.pause();
  next();
}

// Taille de la carte : la plus grande possible dans la scene, rapport garde.
function cartaLayout(map) {
  const box = document.getElementById("carta-map");
  const stage = box.parentElement;
  const sw = stage.clientWidth || 1280;
  const sh = stage.clientHeight || 720;
  const ratio = map.ratio || (map.width / map.height) || 2;
  let w = sw - 48;
  let h = w / ratio;
  const maxH = sh - CARTA_HUD_H - CARTA_FOOT_H;
  if (h > maxH) { h = maxH; w = h * ratio; }
  box.style.width = Math.round(w) + "px";
  box.style.height = Math.round(h) + "px";
  box.style.top = CARTA_HUD_H + "px";
  return { w, h };
}

function cartaBuildMap(payload) {
  const map = payload.map || {};
  const key = payload.id + "|" + map.url + "|" + payload.points.length;
  if (cartaMapKey === key) return;
  cartaMapKey = key;
  const img = document.getElementById("carta-map-img");
  if (img.getAttribute("src") !== map.url) img.src = map.url;
  document.getElementById("carta-credit").textContent = map.credit || "";
  const stalks = document.getElementById("carta-stalks");
  const pins = document.getElementById("carta-pins");
  stalks.innerHTML = "";
  pins.innerHTML = "";
  const ns = "http://www.w3.org/2000/svg";
  payload.points.forEach((p) => {
    if (p.door_x != null && p.door_y != null && Math.hypot(p.door_x - p.x, p.door_y - p.y) > 0.006) {
      const line = document.createElementNS(ns, "line");
      line.setAttribute("x1", p.x); line.setAttribute("y1", p.y);
      line.setAttribute("x2", p.door_x); line.setAttribute("y2", p.door_y);
      line.setAttribute("vector-effect", "non-scaling-stroke");
      stalks.appendChild(line);
    }
    const pin = document.createElement("button");
    pin.type = "button";
    pin.className = "carta-pin";
    pin.dataset.id = p.id;
    pin.style.left = (p.x * 100) + "%";
    pin.style.top = (p.y * 100) + "%";
    if (p.picto_image) {
      const im = document.createElement("img");
      im.src = p.picto_image;
      im.alt = "";
      pin.appendChild(im);
    } else {
      pin.textContent = p.picto;
    }
    pin.addEventListener("click", () => {
      fetch("/carta/select", { method: "POST", headers: { "Content-Type": "application/json" },
                               body: JSON.stringify({ point_id: p.id }) });
    });
    pins.appendChild(pin);
  });
  // Points rouges des vraies portes (dans des div, pour rester ronds)
  payload.points.forEach((p) => {
    if (p.door_x == null || Math.hypot(p.door_x - p.x, p.door_y - p.y) <= 0.006) return;
    const dot = document.createElement("span");
    dot.className = "carta-door";
    dot.style.left = (p.door_x * 100) + "%";
    dot.style.top = (p.door_y * 100) + "%";
    pins.insertBefore(dot, pins.firstChild);
  });
}

function cartaPlace(el, p) {
  el.style.left = (p.x * 100) + "%";
  el.style.top = (p.y * 100) + "%";
}

function showCarta(payload) {
  if (typeof stopDiaporama === "function") stopDiaporama();
  showOnly("carta");
  const size = cartaLayout(payload.map || {});
  cartaBuildMap(payload);
  const byId = {};
  payload.points.forEach((p) => { byId[p.id] = p; });

  // En-tete
  $("carta-progress").textContent = (payload.index + 1) + "/" + payload.total;
  $("carta-score").textContent = payload.score;
  const small = $("carta-small");
  const phrase = $("carta-phrase");
  const sub = $("carta-sub");
  const question = $("carta-question");
  document.getElementById("screen-carta").classList.toggle("is-silent", !!payload.silent);
  question.classList.toggle("is-correct", payload.feedback === "correct");
  question.classList.toggle("is-wrong", payload.feedback === "wrong" || payload.feedback === "timeout");
  phrase.classList.toggle("is-dots", !payload.text_oc);
  phrase.textContent = payload.text_oc ? "« " + payload.text_oc + " »" : "· · · · · · · · · ·";
  sub.innerHTML = "";
  if (payload.feedback === "correct") {
    small.textContent = payload.gain > 1 ? "Plan polit ! Sens indici" : "Plan polit !";
    sub.textContent = payload.multi || payload.text_fr || "";
  } else if (payload.feedback) {
    small.textContent = payload.feedback === "timeout" ? "Temps acabat…" : "Pas aquí…";
    sub.textContent = payload.text_fr || "";
  } else if (payload.text_oc) {
    // v1.98 : phrase sans enregistrement -> a lire, des le debut
    small.textContent = payload.silent ? "Legís e tròba lo lòc !" : payload.petits ? "Escota e tròba lo lòc !" : "Indici";
    const pts = payload.max_score > payload.total ? " · +" + payload.points_now + " ara" : "";
    sub.textContent = (payload.text_fr || "") + pts;
  } else {
    small.textContent = "Escota e tròba lo lòc !";
  }

  // Pictos
  const good = new Set(payload.correct_ids || []);
  document.querySelectorAll("#carta-pins .carta-pin").forEach((pin) => {
    const id = Number(pin.dataset.id);
    pin.classList.toggle("is-near", !payload.feedback && id === payload.cursor);
    pin.classList.toggle("is-good", !!payload.feedback && good.has(id));
    pin.classList.toggle("is-bad", payload.feedback === "wrong" && id === payload.answered_id);
    pin.classList.toggle("is-dim", !!payload.feedback && !good.has(id) && id !== payload.answered_id);
  });

  // Viseur
  const cursor = $("carta-cursor");
  const cur = byId[payload.cursor];
  cursor.classList.toggle("hidden", !cur || !!payload.feedback);
  if (cur) cartaPlace(cursor, cur);
  const hover = $("carta-hover");
  hover.classList.toggle("hidden", !(payload.petits && cur && !payload.feedback));
  if (payload.petits && cur) { hover.textContent = cur.name_oc; cartaPlace(hover, cur); }

  // Bulle du lieu (trouve, ou bonne reponse montree)
  const bubble = $("carta-bubble");
  const wrong = $("carta-wrong");
  const shown = payload.feedback ? byId[payload.shown_id] : null;
  bubble.classList.toggle("hidden", !shown);
  wrong.classList.add("hidden");
  if (shown) {
    let html = '<div class="carta-oc"></div><div class="carta-fr"></div>';
    if (payload.partner) {
      html += '<div class="carta-sponsor"><div class="carta-logo"></div><div><div class="carta-sk">Comerçant partenari</div>'
        + '<div class="carta-sn"></div><div class="carta-sa"></div></div></div>';
    } else if (payload.label && payload.feedback === "correct") {
      html += '<div class="carta-label"></div>';
    }
    if (payload.gain) html += '<div class="carta-plus">+' + payload.gain + "</div>";
    bubble.innerHTML = html;
    bubble.querySelector(".carta-oc").textContent = payload.name_oc;
    bubble.querySelector(".carta-fr").textContent = payload.name_fr || "";
    if (payload.partner) {
      const logo = bubble.querySelector(".carta-logo");
      if (payload.logo) {
        const im = document.createElement("img");
        im.src = payload.logo;
        im.alt = "";
        logo.appendChild(im);
      } else {
        logo.textContent = shown.picto;
      }
      bubble.querySelector(".carta-sn").textContent = payload.label || "";
      bubble.querySelector(".carta-sa").textContent = payload.address || "";
    } else if (bubble.querySelector(".carta-label")) {
      bubble.querySelector(".carta-label").textContent = payload.label;
    }
    // Au-dessus du picto, ou en dessous s'il est trop haut ; jamais hors de la carte
    const below = shown.y < 0.42;
    bubble.classList.toggle("is-below", below);
    bubble.style.left = (shown.x * 100) + "%";
    bubble.style.top = (shown.y * 100) + "%";
    bubble.style.setProperty("--shift", "0px");
    requestAnimationFrame(() => {
      const half = bubble.offsetWidth / 2;
      const px = shown.x * size.w;
      let shift = 0;
      if (px - half < 8) shift = 8 - (px - half);
      if (px + half > size.w - 8) shift = (size.w - 8) - (px + half);
      bubble.style.setProperty("--shift", shift + "px");
    });
    if (payload.answered_name) {
      const bad = byId[payload.answered_id];
      if (bad) {
        wrong.textContent = "✗ as causit : " + payload.answered_name;
        cartaPlace(wrong, bad);
        wrong.classList.remove("hidden");
      }
    }
  }

  // Sons : la phrase a chaque nouveau lieu (et « tornar escotar ») ; le nom
  // du lieu puis du commerce au retour.
  if (cartaKey !== payload.round_key) {
    cartaKey = payload.round_key;
    cartaFeedbackKey = null;
    cartaReplay = payload.replay;
    cartaPlayList([payload.audio]);
  } else if (payload.replay !== cartaReplay) {
    cartaReplay = payload.replay;
    cartaPlayList([payload.audio]);
  }
  if (payload.feedback && cartaFeedbackKey !== payload.round_key) {
    cartaFeedbackKey = payload.round_key;
    cartaPlayList([payload.name_audio, payload.feedback === "correct" ? payload.shop_audio : null]);
  }

  // Temps total + anneau du lieu en cours
  clearInterval(cartaClock);
  const base = payload.elapsed_ms || 0;
  const spent = payload.spent_ms || 0;
  const since = performance.now();
  const arc = $("carta-ring-arc");
  arc.style.strokeDasharray = String(CARTA_RING);
  const tick = () => {
    const now = payload.feedback ? 0 : performance.now() - since;
    const s = Math.floor((base + now) / 1000);
    $("carta-time").textContent = Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");
    const left = payload.feedback ? 0 : Math.max(0, payload.round_ms - spent - now);
    arc.style.strokeDashoffset = String(CARTA_RING * (1 - left / payload.round_ms));
    arc.classList.toggle("is-late", left <= payload.round_ms / 2);
    if (!payload.text_oc && !payload.feedback) {
      const toHint = Math.ceil((left - payload.round_ms / 2) / 1000);
      sub.textContent = payload.hint ? (toHint > 0 ? "💡 La frasa escrita dins " + toHint + " s" : "💡 Indici") : "Escota plan…";
    }
  };
  tick();
  if (!payload.feedback) cartaClock = setInterval(tick, 200);
}

function stopCarta() {
  clearInterval(cartaClock);
  cartaKey = null;
  cartaFeedbackKey = null;
  cartaMapKey = null;
  cartaQueue = [];
  const audio = cartaAudio();
  if (audio && !audio.paused) audio.pause();
}

function showCartaFin(payload) {
  stopCarta();
  if (typeof stopDiaporama === "function") stopDiaporama();
  showOnly("cartaFin");
  const max = payload.max_score || payload.total;
  setFin(screens.cartaFin, $("carta-fin-score"), $("carta-fin-total"), String(payload.score),
    max === payload.total ? totalLabel(payload.total) : "ponches " + totalLabel(max),
    starsForRatio(max ? payload.score / max : 0));
  $("carta-fin-detail").textContent = payload.found + (payload.found > 1 ? " lòcs trobats" : " lòc trobat")
    + " sus " + payload.total;
}

document.addEventListener("DOMContentLoaded", () => {
  const speaker = document.getElementById("carta-speaker");
  if (speaker) speaker.addEventListener("click", () => {
    if (cartaAudio().src) cartaPlayList([cartaAudio().src]);
  });
});
