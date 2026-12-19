// v1.9 : Calandreta golut et Qué ausisses ? -- charge AVANT kiosk.js, qui
// appelle showGolut / showQa... depuis renderState ($, showOnly, screens et
// MALETA_KEY_MAP viennent de kiosk.js : utilises seulement a l'appel).

// ===================== Calandreta golut =====================================
// Le jeu se deroule entierement ici (canvas, ~60 images/s). Le serveur fournit
// les tours (mot a attraper) et les dessins ; la page renvoie le score a la fin
// (POST /golut/end). Deplacement : fleches du clavier ou manette MAINTENUES
// (lues ici), appuis transmis par la borne ("golut_input") sinon.

const GOLUT = {
  POINTS_GOOD: 10, POINTS_BAD: -5, ROUND_BONUS: 5, SERIES_MIN: 3, SERIES_STEP: 5,
  BASE_FALL: 150, FALL_STEP: 0.13, BASE_SPAWN: 0.95, SPAWN_STEP: 0.08, TARGET_SHARE: 0.42,
  // v1.95 : alouette plus petite (elle attrape avec la tete et le bec), ailes
  // sur la tete (« s'aparar »), apparitions equitables, nouveau mot au centre.
  BIRD: 0.68,              // taille de l'alouette (1.05 avant la v1.95)
  ITEM: 88,                // taille des objets qui tombent (scene 1280x720)
  SHIELD_TIME: 0.8,        // ailes sur la tete (s)
  SHIELD_WAIT: 2.0,        // recharge apres (s)
  FAIR_GAP: 210,           // jamais un intrus a moins de ca d'un bon objet qui arrive en meme temps
  FAIR_TIME: 0.9,          // « en meme temps » : arrivees au sol a moins de 0,9 s d'ecart
  WORD_PAUSE: 1.6,         // nouveau mot : jeu fige, carte au centre (s)
  WORD_FLASH: 2.0,         // puis le bandeau clignote (s)
};
let golut = null;

function golutHeldKeys() {
  // Touches clavier reglees pour gauche / droite (Manèta & clavièr) + fleches.
  const map = window.MALETA_KEY_MAP || {};
  const keys = { left: new Set(["ArrowLeft"]), right: new Set(["ArrowRight"]) };
  Object.keys(map).forEach((key) => {
    (map[key] || []).forEach((action) => { if (keys[action]) keys[action].add(key); });
  });
  return keys;
}

function showGolut(payload) {
  if (typeof stopDiaporama === "function") stopDiaporama();
  showOnly("golut");
  if (golut && golut.id === payload.id) return;          // meme partie (reconnexion)
  stopGolut();
  startGolut(payload);
}

function startGolut(payload) {
  const canvas = document.getElementById("golut-canvas");
  const images = {};
  payload.items.forEach((item) => {
    const img = new Image();
    img.src = item.drawing;
    images[item.id] = img;
  });
  golut = {
    id: payload.id, rounds: payload.rounds, items: payload.items, images, duration: payload.duration,
    roundSeconds: payload.round_seconds, jumpAllowed: payload.jump, shieldAllowed: payload.shield !== false,
    canvas, ctx: canvas.getContext("2d"), started: null, last: null, round: -1, pausedMs: 0, pauseUntil: 0,
    pauseStart: 0, shieldUntil: 0, shieldReady: 0, puffs: [], score: 0, good: 0, bad: 0, streak: 0, bestStreak: 0, roundsFull: 0,
    falling: [], popups: [], sparks: [], spawnIn: 0.4, roundTargets: 0, roundMissed: 0, countdown: null,
    bird: { x: 0.5, y: 0, vy: 0, vx: 0, face: 1, pose: "rest", poseUntil: 0 },
    held: { left: false, right: false, padLeft: false, padRight: false }, impulse: { dir: 0, until: 0 },
    pointerX: null, ended: false, raf: null, keys: golutHeldKeys(), audio: new Audio(),
  };
  document.getElementById("golut-jump-hint").classList.toggle("hidden", !payload.jump);
  document.getElementById("golut-shield-hint").classList.toggle("hidden", payload.shield === false);
  document.getElementById("golut-newword").classList.add("hidden");
  document.getElementById("golut-word-pic").removeAttribute("src");
  document.getElementById("golut-score").textContent = "0";
  golutResize();
  golut.raf = requestAnimationFrame(golutFrame);
}

function stopGolut() {
  if (!golut) return;
  cancelAnimationFrame(golut.raf);
  try { golut.audio.pause(); } catch (e) { /* rien */ }
  clearTimeout(golut.cardTimer);
  document.getElementById("golut-newword").classList.add("hidden");
  golut = null;
}

function golutResize() {
  if (!golut) return;
  const c = golut.canvas;
  const w = c.clientWidth || 1280;
  const h = c.clientHeight || 720;
  const shown = c.getBoundingClientRect().width || w;
  const ratio = Math.min(3, (window.devicePixelRatio || 1) * shown / w);
  if (c.width !== Math.round(w * ratio) || c.height !== Math.round(h * ratio)) {
    c.width = Math.round(w * ratio);
    c.height = Math.round(h * ratio);
  }
  golut.w = w;
  golut.h = h;
  golut.ratio = ratio;
  golut.ground = h * 0.80;
  golut.unit = Math.min(w / 1280, h / 720);       // echelle (dessine pour la scene 1280x720)
}
window.addEventListener("resize", golutResize);

function golutNextRound(now) {
  const g = golut;
  if (g.round >= 0 && g.roundTargets > 0 && g.roundMissed === 0) {
    g.score += GOLUT.ROUND_BONUS;
    g.roundsFull += 1;
    golutPopup("+" + GOLUT.ROUND_BONUS + " · totes !", g.w / 2, g.h * 0.36, "good", 1.6);
  }
  g.round += 1;
  g.roundTargets = 0;
  g.roundMissed = 0;
  const r = g.rounds[g.round % g.rounds.length];
  g.target = r.id;
  const item = g.items.find((i) => i.id === r.id);
  const word = (r.name_oc || "").toUpperCase();
  document.getElementById("golut-word").textContent = word;
  document.getElementById("golut-word-fr").textContent = r.name_fr || "";
  document.getElementById("golut-round").textContent = (g.round + 1) + " / " + g.rounds.length;
  if (typeof fitText === "function") fitText(document.getElementById("golut-word"), 22);
  const pic = document.getElementById("golut-word-pic");
  if (item) pic.src = item.drawing;
  // Les objets de l'ancien mot partent en fumee : pas de piege juste apres le changement.
  g.falling.forEach((f) => golutPuff(f.x, f.y + f.size / 2));
  g.falling = [];
  g.spawnIn = 0.5;
  golutShowCard(r, item, now);
  if (r.audio) {
    g.audio.src = r.audio;
    g.audio.play().catch(() => {});
  }
}

function golutShowCard(r, item, now) {
  // v1.95 : le mot arrive en grand au centre, le jeu se fige, puis la carte
  // « vole » vers le bandeau qui clignote.
  const g = golut;
  const card = document.getElementById("golut-newword");
  document.getElementById("golut-nw-label").textContent = g.round === 0 ? "Atrapa…" : "Novèl mot ! Atrapa…";
  document.getElementById("golut-nw-word").textContent = (r.name_oc || "").toUpperCase();
  document.getElementById("golut-nw-fr").textContent = r.name_fr || "";
  document.getElementById("golut-nw-round").textContent = (g.round + 1) + " / " + g.rounds.length;
  const img = document.getElementById("golut-nw-pic");
  if (item) img.src = item.drawing; else img.removeAttribute("src");
  if (typeof fitText === "function") fitText(document.getElementById("golut-nw-word"), 34);
  card.classList.remove("hidden", "fly", "pop");
  void card.offsetWidth;
  card.classList.add("pop");
  g.pauseStart = now;
  g.pauseUntil = now + GOLUT.WORD_PAUSE * 1000;
  clearTimeout(g.cardTimer);
  const game = g;
  g.cardTimer = setTimeout(() => {
    if (golut !== game) return;
    card.classList.add("fly");
    const hud = document.querySelector("#screen-golut .golut-word");
    hud.classList.remove("flash");
    void hud.offsetWidth;
    hud.classList.add("flash");
    game.cardTimer = setTimeout(() => {
      if (golut === game) card.classList.add("hidden");
      hud.classList.remove("flash");
    }, GOLUT.WORD_FLASH * 1000);
  }, (GOLUT.WORD_PAUSE - 0.35) * 1000);
}

function golutPuff(x, y) {
  const g = golut;
  for (let i = 0; i < 7; i++) {
    const a = Math.random() * Math.PI * 2;
    const v = (40 + Math.random() * 70) * g.unit;
    g.puffs.push({ x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 30 * g.unit, r: (14 + Math.random() * 14) * g.unit,
                   t: 0, life: 0.7 + Math.random() * 0.3 });
  }
}

function golutSpawn() {
  const g = golut;
  const others = g.items.filter((i) => i.id !== g.target);
  const isTarget = !others.length || Math.random() < GOLUT.TARGET_SHARE;
  const item = isTarget ? g.items.find((i) => i.id === g.target) : others[Math.floor(Math.random() * others.length)];
  const size = GOLUT.ITEM * g.unit;
  const speed = GOLUT.BASE_FALL * (1 + GOLUT.FALL_STEP * g.round) * g.unit * (0.85 + Math.random() * 0.3);
  const y = g.h * 0.2 - size;
  g.falling.push({ id: item.id, x: golutFairX(isTarget, y, speed, size), y, size, speed,
                   spin: (Math.random() - 0.5) * 0.6, angle: 0, target: isTarget });
  if (isTarget) g.roundTargets += 1;
}

function golutFairX(isTarget, y, speed, size) {
  // v1.95 : un intrus ne tombe jamais pres d'un bon objet qui arrive au sol
  // presque en meme temps (sinon on ne peut pas prendre l'un sans l'autre).
  const g = golut;
  const arrive = (yy, sp) => (g.ground - yy) / sp;
  const mine = arrive(y, speed);
  const rivals = g.falling.filter((f) => f.target !== isTarget && !f.bounce &&
    Math.abs(arrive(f.y, f.speed) - mine) < GOLUT.FAIR_TIME);
  const gap = GOLUT.FAIR_GAP * g.unit;
  const lo = size / 2, span = g.w - size;
  let best = lo + Math.random() * span, bestDist = -1;
  for (let i = 0; i < 16; i++) {
    const x = lo + Math.random() * span;
    const dist = rivals.reduce((m, f) => Math.min(m, Math.abs(f.x - x)), Infinity);
    if (dist >= gap) return x;
    if (dist > bestDist) { bestDist = dist; best = x; }
  }
  for (let x = lo; x <= lo + span; x += size / 3) {    // ecran charge : on cherche la plus grande place libre
    const dist = rivals.reduce((m, f) => Math.min(m, Math.abs(f.x - x)), Infinity);
    if (dist > bestDist) { bestDist = dist; best = x; }
  }
  return best;
}

function golutPopup(text, x, y, kind, life) {
  golut.popups.push({ text, x, y, kind, t: 0, life: life || 1.1 });
}

function golutPadState() {
  const pads = navigator.getGamepads ? navigator.getGamepads() : [];
  let left = false, right = false;
  for (const pad of pads) {
    if (!pad) continue;
    const ax = pad.axes[0] || 0;
    left = left || ax < -0.5 || !!(pad.buttons[14] && pad.buttons[14].pressed);
    right = right || ax > 0.5 || !!(pad.buttons[15] && pad.buttons[15].pressed);
  }
  golut.held.padLeft = left;
  golut.held.padRight = right;
}

function golutInput(data) {
  if (!golut || !data) return;
  const h = golut.held;
  const holding = h.left || h.right || h.padLeft || h.padRight;
  if (data.action === "jump") golutJump();
  else if (data.action === "shield") golutShield();
  else if (!holding && (data.action === "left" || data.action === "right")) {
    // Appui simple (manette lue par la borne) : petit elan dans la direction.
    golut.impulse = { dir: data.action === "left" ? -1 : 1, until: performance.now() + 260 };
  }
}

function golutPaused(now) {
  return !golut || golut.started === null || (now || performance.now()) < golut.pauseUntil;
}

function golutJump() {
  const b = golut.bird;
  const now = performance.now();
  if (!golut.jumpAllowed || b.y < -1 || golutPaused(now) || golut.shieldUntil > now) return;
  b.vy = -950 * golut.unit;
  b.pose = "jump";
}

function golutShield() {
  // v1.95 « s'aparar » : ailes sur la tete ~0,8 s, ce qui tombe dessus rebondit
  // (ni point ni penalite) ; puis ~2 s de recharge (jauge sous l'alouette).
  const g = golut;
  const now = performance.now();
  if (!g.shieldAllowed || g.ended || golutPaused(now) || now < g.shieldReady) return;
  g.shieldUntil = now + GOLUT.SHIELD_TIME * 1000;
  g.shieldReady = g.shieldUntil + GOLUT.SHIELD_WAIT * 1000;
  g.bird.pose = "shield";
}

window.addEventListener("keydown", (event) => {
  if (!golut) return;
  if (golut.keys.left.has(event.key)) golut.held.left = true;
  if (golut.keys.right.has(event.key)) golut.held.right = true;
}, true);
window.addEventListener("keyup", (event) => {
  if (!golut) return;
  if (golut.keys.left.has(event.key)) golut.held.left = false;
  if (golut.keys.right.has(event.key)) golut.held.right = false;
}, true);
window.addEventListener("blur", () => { if (golut) golut.held.left = golut.held.right = false; });
// Toucher / souris : l'alouette va vers le doigt ; tap en haut = saut.
["pointerdown", "pointermove"].forEach((type) => document.addEventListener(type, (event) => {
  if (!golut || (type === "pointermove" && !event.buttons)) return;
  if (event.target.closest && !event.target.closest("#screen-golut")) return;
  const rect = golut.canvas.getBoundingClientRect();
  const k = golut.w / (rect.width || golut.w);
  const px = (event.clientX - rect.left) * k, py = (event.clientY - rect.top) * k;
  if (type === "pointerdown") {
    const s = golut.unit * GOLUT.BIRD;
    const onBird = Math.abs(px - golut.bird.x * golut.w) < 80 * s && py > golut.ground - 200 * s && py < golut.ground + 30 * s;
    if (onBird) { golutShield(); return; }              // toucher l'alouette : ailes sur la tete
    if (py < golut.ground - 220 * golut.unit) golutJump();
  }
  golut.pointerX = px;
}));
document.addEventListener("pointerup", () => { if (golut) golut.pointerX = null; });

function golutFrame(now) {
  const g = golut;
  if (!g) return;
  // v1.92 : « 3, 2, 1… Zo ! » avant le premier mot
  if (g.countdown === null) {
    g.countdown = now;
    golutBuildTrack();
  }
  if (g.started === null) {
    const c = (now - g.countdown) / 1000;
    const label = c < 1 ? "3" : c < 2 ? "2" : c < 3 ? "1" : "Zo !";
    const el = document.getElementById("golut-count");
    if (el.dataset.v !== label) {
      el.dataset.v = label;
      el.textContent = label;
      el.classList.remove("hidden", "pop");
      void el.offsetWidth;
      el.classList.add("pop");
    }
    if (c >= 3) {
      g.started = now;
      g.last = now;
      el.classList.add("hidden");
      golutNextRound(now);
    } else {
      g.last = now;
      golutDraw(now);
      golut.raf = requestAnimationFrame(golutFrame);
      return;
    }
  }
  const dt = Math.min(0.05, (now - g.last) / 1000);
  const paused = now < g.pauseUntil;
  if (paused || g.last < g.pauseUntil) {             // le temps de jeu s'arrete pendant la carte
    g.pausedMs += Math.max(0, Math.min(now, g.pauseUntil) - Math.max(g.last, g.pauseStart));
  }
  g.last = now;
  const elapsed = (now - g.started - g.pausedMs) / 1000;
  if (!g.ended && elapsed >= g.duration) {
    golutEnd();
  }
  if (!g.ended && !paused && Math.floor(elapsed / g.roundSeconds) > g.round && g.round + 1 < g.rounds.length) {
    golutNextRound(now);
  }

  golutPadState();
  if (now < g.pauseUntil) golutEffects(dt);
  else golutUpdate(dt, now);
  golutDraw(now);

  const left = Math.max(0, g.duration - elapsed);
  const secs = Math.ceil(left);
  document.getElementById("golut-time").textContent = Math.floor(secs / 60) + ":" + String(secs % 60).padStart(2, "0");
  const done = Math.min(1, elapsed / g.duration);
  document.getElementById("golut-bar").style.width = (100 * done) + "%";
  document.getElementById("golut-bar-bird").style.left = "calc(20px + (100% - 40px) * " + done.toFixed(4) + ")";
  if (golut) golut.raf = requestAnimationFrame(golutFrame);
}

function golutUpdate(dt, now) {
  const g = golut;
  const b = g.bird;
  const h = g.held;
  // Deplacement (en fraction de la largeur de l'ecran)
  let dir = (h.left || h.padLeft ? -1 : 0) + (h.right || h.padRight ? 1 : 0);
  if (!dir && g.impulse.until > now) dir = g.impulse.dir;
  if (!dir && g.pointerX !== null) {
    const dx = g.pointerX / g.w - b.x;
    dir = Math.abs(dx) < 0.01 ? 0 : Math.sign(dx);
  }
  const speed = 0.85;                                   // largeurs d'ecran par seconde
  b.vx += ((dir * speed) - b.vx) * Math.min(1, dt * 14);
  const s = g.unit * GOLUT.BIRD;
  const margin = 120 * s / g.w;                        // l'alouette reste entiere a l'ecran
  b.x = Math.max(margin, Math.min(1 - margin, b.x + b.vx * dt));
  if (dir) b.face = dir;
  // Saut
  if (b.y < 0 || b.vy < 0) {
    b.vy += 2600 * g.unit * dt;
    b.y = Math.min(0, b.y + b.vy * dt);
    if (b.y === 0) { b.vy = 0; if (b.pose === "jump") b.pose = "rest"; }
  }
  const shielded = g.shieldUntil > now;
  if (shielded) b.pose = "shield";
  else if (b.pose === "shield") b.pose = "rest";
  if (b.pose !== "jump" && b.pose !== "shield" && b.poseUntil < now) b.pose = "rest";

  // Chute et prises
  if (!g.ended) {
    g.spawnIn -= dt;
    if (g.spawnIn <= 0) {
      golutSpawn();
      g.spawnIn = Math.max(0.35, GOLUT.BASE_SPAWN - GOLUT.SPAWN_STEP * g.round) * (0.75 + Math.random() * 0.5);
    }
  }
  const bx = b.x * g.w;
  const by = g.ground + b.y;
  // v1.95 : elle attrape avec la tete et le bec (plus avec tout le corps)
  const mouthX = bx + b.face * 50 * s;
  const mouthW = 56 * s;
  const topY = by - 185 * s;
  g.falling = g.falling.filter((f) => {
    if (f.bounce) {                                    // rebond sur les ailes : s'envole hors de l'ecran
      f.vy += 1400 * g.unit * dt;
      f.x += f.vx * dt;
      f.y += f.vy * dt;
      f.angle += f.spin * 4 * dt;
      return f.y < g.h + f.size && f.x > -f.size && f.x < g.w + f.size;
    }
    f.y += f.speed * dt;
    f.angle += f.spin * dt;
    const cy = f.y + f.size / 2;
    if (!g.ended && shielded && Math.abs(f.x - bx) < 110 * s + f.size * 0.35 && cy > topY - f.size * 0.5 && cy < by - 20 * s) {
      golutBounce(f, bx);
      return true;
    }
    if (!g.ended && Math.abs(f.x - mouthX) < mouthW + f.size * 0.3 && cy > topY - f.size * 0.2 && cy < by - 50 * s) {
      golutCatch(f, now);
      return false;
    }
    if (f.y > g.ground + 20 * g.unit) {
      if (f.target) g.roundMissed += 1;
      return false;
    }
    return true;
  });
  golutEffects(dt);
}

function golutEffects(dt) {
  const g = golut;
  g.popups = g.popups.filter((p) => (p.t += dt) < p.life);
  g.sparks = g.sparks.filter((p) => (p.t += dt) < p.life);
  g.puffs = g.puffs.filter((p) => (p.t += dt) < p.life);
}

function golutBounce(f, bx) {
  // Ni point ni penalite. Un bon objet renvoye ne compte pas comme rate.
  const g = golut;
  f.bounce = true;
  if (f.target) g.roundTargets = Math.max(0, g.roundTargets - 1);
  const side = f.x < bx ? -1 : 1;
  f.vx = side * (220 + Math.random() * 120) * g.unit;
  f.vy = -(520 + Math.random() * 160) * g.unit;
  golutPopup("PAF !", f.x, f.y, "paf", 0.8);
}

function golutBuildTrack() {
  // Barre de temps de la partie, decoupee en tours
  const ticks = document.getElementById("golut-ticks");
  ticks.innerHTML = "";
  const n = Math.max(1, Math.round(golut.duration / golut.roundSeconds));
  for (let i = 1; i < n; i++) {
    const t = document.createElement("span");
    t.style.left = (100 * i / n) + "%";
    ticks.appendChild(t);
  }
}

function golutCatch(f, now) {
  const g = golut;
  const b = g.bird;
  if (f.target) {
    g.good += 1;
    g.streak += 1;
    g.bestStreak = Math.max(g.bestStreak, g.streak);
    const series = g.streak >= GOLUT.SERIES_MIN ? GOLUT.SERIES_STEP * g.streak : 0;
    g.score += GOLUT.POINTS_GOOD + series;
    golutPopup("+" + GOLUT.POINTS_GOOD + (series ? " · sèria +" + series : ""), f.x, f.y, "good");
    for (let i = 0; i < 6; i++) {
      const a = -Math.PI * (0.15 + 0.7 * Math.random());
      const v = (160 + Math.random() * 160) * g.unit;
      g.sparks.push({ x: f.x, y: f.y + f.size / 2, vx: Math.cos(a) * v, vy: Math.sin(a) * v, r: 10 + Math.random() * 8,
                      t: 0, life: 0.7 });
    }
    if (b.pose !== "jump") { b.pose = "eat"; b.poseUntil = now + 350; }
  } else {
    g.bad += 1;
    g.streak = 0;
    g.score = Math.max(0, g.score + GOLUT.POINTS_BAD);
    golutPopup(String(GOLUT.POINTS_BAD), f.x, f.y, "bad");
    b.pose = "oops";
    b.poseUntil = now + 600;
  }
  document.getElementById("golut-score").textContent = g.score;
  const box = document.getElementById("golut-series-box");
  box.classList.toggle("hidden", g.streak < GOLUT.SERIES_MIN);
  document.getElementById("golut-series").textContent = "×" + g.streak + " 🔥";
  document.getElementById("golut-series-next").textContent = "+" + GOLUT.SERIES_STEP * (g.streak + 1) + " al seguent";
}

function golutEnd() {
  const g = golut;
  g.ended = true;
  if (g.roundTargets > 0 && g.roundMissed === 0 && g.falling.every((f) => !f.target || f.bounce)) {
    g.score += GOLUT.ROUND_BONUS;
    g.roundsFull += 1;
  }
  document.getElementById("golut-score").textContent = g.score;
  fetch("/golut/end", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ id: g.id, score: g.score, good: g.good, bad: g.bad, best_streak: g.bestStreak,
                           rounds_full: g.roundsFull }),
  }).catch(() => {});
}

// --- v1.92 : decor (paysage occitan) et alouette redessinee --------------------
// Les formes reprennent la maquette docs/maquettes/v1.92 : chemins SVG dessines
// sur le canvas avec Path2D, dans un repere 1280 x 800 mis a l'echelle.
const GOLUT_INK = "#1C1210";
const GOLUT_SCENE = (() => {
  const P = (d) => new Path2D(d);
  return {
    far: P("M0 500 Q160 420 330 470 T680 450 T1010 470 T1280 440 V800 H0Z"),
    near: P("M0 560 Q200 500 420 545 T860 530 T1280 520 V800 H0Z"),
    ground: P("M0 640 Q320 620 640 636 T1280 628 V800 H0Z"),
    cypress: [P("M120 560 q-16 -90 0 -150 q16 60 0 150z"), P("M152 566 q-12 -70 0 -118 q12 48 0 118z"),
              P("M1180 548 q-16 -90 0 -150 q16 60 0 150z")],
    grass: P("M60 660 l6 -14 l4 14 M300 690 l6 -14 l4 14 M520 668 l6 -14 l4 14 M900 700 l6 -14 l4 14 M1100 664 l6 -14 l4 14 M720 720 l6 -14 l4 14"),
    village: [
      ["M0 20 h70 v44 h-70z", "#F3DDB8"], ["M-6 22 L35 -4 L76 22Z", "#C2553A"],
      ["M80 -40 h26 v104 h-26z", "#EBD2A6"], ["M76 -38 L93 -66 L110 -38Z", "#C2553A"],
      ["M116 28 h60 v36 h-60z", "#F3DDB8"], ["M110 30 L146 6 L182 30Z", "#C2553A"],
      ["M20 36 h12 v14 h-12z", "#7FB3D5"], ["M40 36 h12 v14 h-12z", "#7FB3D5"], ["M88 -20 h10 v14 h-10z", "#7FB3D5"],
      ["M93 -92 h22 v14 h-22z", "#F5C518"],
    ].map(([d, fill]) => [P(d), fill]),
  };
})();

function golutBackground(g) {
  // Decor fixe pre-dessine (une fois par taille d'ecran)
  const key = g.w + "x" + g.h + "x" + g.ratio;
  if (g.bgKey === key) return g.bg;
  const c = document.createElement("canvas");
  c.width = Math.round(g.w * g.ratio);
  c.height = Math.round(g.h * g.ratio);
  const ctx = c.getContext("2d");
  ctx.setTransform(g.ratio * g.w / 1280, 0, 0, g.ratio * g.h / 800, 0, 0);
  const sky = ctx.createLinearGradient(0, 0, 0, 800);
  sky.addColorStop(0, "#7CC3EE");
  sky.addColorStop(0.7, "#CDEBFA");
  sky.addColorStop(1, "#FFF1D0");
  ctx.fillStyle = sky;
  ctx.fillRect(0, 0, 1280, 800);
  const sun = ctx.createRadialGradient(1190, 200, 4, 1190, 200, 56);
  sun.addColorStop(0, "#FFE27A");
  sun.addColorStop(1, "#FFC93C");
  ctx.fillStyle = sun;
  ctx.beginPath(); ctx.arc(1190, 200, 56, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = "#A8CF8A"; ctx.fill(GOLUT_SCENE.far);
  // village + clocher + drapeau occitan
  ctx.save();
  ctx.translate(860, 410);
  ctx.strokeStyle = "#5A4A40"; ctx.lineWidth = 2;
  GOLUT_SCENE.village.forEach(([path, fill]) => { ctx.fillStyle = fill; ctx.fill(path); ctx.stroke(path); });
  ctx.beginPath(); ctx.moveTo(93, -66); ctx.lineTo(93, -92); ctx.stroke();
  ctx.strokeStyle = "#B3141C"; ctx.lineWidth = 2.5;
  ctx.beginPath(); ctx.moveTo(98, -88); ctx.lineTo(110, -82); ctx.moveTo(110, -88); ctx.lineTo(98, -82); ctx.stroke();
  ctx.restore();
  ctx.fillStyle = "#88BE5E"; ctx.fill(GOLUT_SCENE.near);
  ctx.lineWidth = 3; ctx.strokeStyle = GOLUT_INK; ctx.fillStyle = "#3E7A3A";
  GOLUT_SCENE.cypress.forEach((path) => { ctx.fill(path); ctx.stroke(path); });
  // olivier
  ctx.fillStyle = "#7A5634"; ctx.fillRect(324, 520, 12, 40);
  ctx.fillStyle = "#8FAE6A";
  ctx.beginPath(); ctx.ellipse(330, 512, 44, 28, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  // pre
  ctx.fillStyle = "#6FA84A"; ctx.lineWidth = 4; ctx.fill(GOLUT_SCENE.ground); ctx.stroke(GOLUT_SCENE.ground);
  ctx.strokeStyle = "#4E8A33"; ctx.lineCap = "round"; ctx.stroke(GOLUT_SCENE.grass);
  [[200, 700, "#F5C518"], [430, 720, "#fff"], [780, 690, "#E8604C"], [1010, 730, "#F5C518"], [90, 745, "#fff"],
   [610, 760, "#E8604C"], [1180, 700, "#fff"]].forEach(([x, y, col]) => {
    ctx.fillStyle = col; ctx.beginPath(); ctx.arc(x, y, 6.5, 0, Math.PI * 2); ctx.fill();
  });
  g.bg = c;
  g.bgKey = key;
  return c;
}

function golutDraw(now) {
  const g = golut;
  const ctx = g.ctx;
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.drawImage(golutBackground(g), 0, 0);
  ctx.setTransform(g.ratio, 0, 0, g.ratio, 0, 0);
  const sx = g.w / 1280, sy = g.h / 800;
  // nuages qui defilent lentement
  ctx.fillStyle = "rgba(255,255,255,.9)";
  [[220, 230, 1], [760, 190, 1.2], [470, 300, 0.7]].forEach(([x, y, k], i) => {
    const cx = ((x + now / (60 + i * 25)) % 1500 - 110) * sx;
    ctx.beginPath();
    ctx.ellipse(cx, y * sy, 90 * k * sx, 30 * k * sy, 0, 0, Math.PI * 2);
    ctx.ellipse(cx + 60 * k * sx, (y - 15) * sy, 60 * k * sx, 28 * k * sy, 0, 0, Math.PI * 2);
    ctx.fill();
  });

  // Ombres au sol : la ou l'objet va tomber (grandit en approchant)
  g.falling.forEach((f) => {
    const near = Math.max(0, Math.min(1, (f.y - g.h * 0.15) / (g.ground - g.h * 0.15)));
    ctx.fillStyle = `rgba(28,18,16,${0.08 + 0.16 * near})`;
    ctx.beginPath();
    ctx.ellipse(f.x, g.ground + 8 * g.unit, f.size * (0.18 + 0.22 * near), 7 * g.unit, 0, 0, Math.PI * 2);
    ctx.fill();
  });
  // Objets qui tombent (+ traits de vitesse pour les plus rapides)
  g.falling.forEach((f) => {
    if (f.speed > 220 * g.unit) {
      ctx.strokeStyle = "rgba(28,18,16,.3)"; ctx.lineWidth = 2 * g.unit;
      ctx.beginPath();
      ctx.moveTo(f.x - 10 * g.unit, f.y - 4 * g.unit); ctx.lineTo(f.x - 10 * g.unit, f.y - 44 * g.unit);
      ctx.moveTo(f.x + 12 * g.unit, f.y - 8 * g.unit); ctx.lineTo(f.x + 12 * g.unit, f.y - 54 * g.unit);
      ctx.stroke();
    }
    const img = g.images[f.id];
    ctx.save();
    ctx.translate(f.x, f.y + f.size / 2);
    ctx.rotate(f.angle);
    ctx.shadowColor = "rgba(0,0,0,.18)";
    ctx.shadowOffsetX = 4;
    ctx.shadowOffsetY = 5;
    if (img && img.complete && img.naturalWidth) {
      const k = f.size / Math.max(img.naturalWidth, img.naturalHeight);
      ctx.drawImage(img, -img.naturalWidth * k / 2, -img.naturalHeight * k / 2, img.naturalWidth * k, img.naturalHeight * k);
    } else {
      ctx.fillStyle = f.target ? "#e0703a" : "#888";
      ctx.beginPath();
      ctx.arc(0, 0, f.size / 3, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  });

  const b = g.bird;
  const moving = Math.abs(b.vx) > 0.08 && b.y === 0;
  const blink = b.pose === "rest" && (now % 3200) < 130;
  const s = g.unit * GOLUT.BIRD;
  drawLark(ctx, b.x * g.w, g.ground + b.y, s, b.pose, b.face, now, moving, blink);
  // Jauge de recharge des ailes (sous l'alouette)
  if (g.shieldAllowed && g.shieldReady > now && g.started !== null) {
    const total = (GOLUT.SHIELD_TIME + GOLUT.SHIELD_WAIT) * 1000;
    const k = 1 - (g.shieldReady - now) / total;
    const w = 110 * s, h = 12 * s, x0 = b.x * g.w - w / 2, y0 = g.ground + 34 * s;
    ctx.fillStyle = "#FFF8E8"; ctx.strokeStyle = GOLUT_INK; ctx.lineWidth = 3 * s;
    golutRound(ctx, x0, y0, w, h, h / 2); ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#F5C518";
    golutRound(ctx, x0 + 2 * s, y0 + 2 * s, Math.max(0, (w - 4 * s) * k), h - 4 * s, (h - 4 * s) / 2); ctx.fill();
  }

  // Fumee (objets de l'ancien mot)
  g.puffs.forEach((p) => {
    const a = 1 - p.t / p.life;
    ctx.globalAlpha = Math.max(0, a * 0.9);
    ctx.fillStyle = "#FFF8E8";
    ctx.strokeStyle = "rgba(28,18,16,.35)";
    ctx.lineWidth = 2 * g.unit;
    ctx.beginPath();
    ctx.arc(p.x + p.vx * p.t, p.y + p.vy * p.t, p.r * (0.6 + 0.6 * p.t / p.life), 0, Math.PI * 2);
    ctx.fill(); ctx.stroke();
    ctx.globalAlpha = 1;
  });

  // Etoiles de prise
  g.sparks.forEach((p) => {
    const a = 1 - p.t / p.life;
    ctx.globalAlpha = Math.max(0, a);
    golutStar(ctx, p.x + p.vx * p.t, p.y + p.vy * p.t + 300 * p.t * p.t * g.unit, p.r * g.unit, p.t * 4);
    ctx.globalAlpha = 1;
  });

  // Points qui s'envolent
  g.popups.forEach((p) => {
    const a = 1 - p.t / p.life;
    const grow = Math.min(1, p.t * 8);
    ctx.globalAlpha = Math.max(0, a);
    ctx.font = `900 ${Math.round(44 * g.unit * (0.7 + 0.3 * grow))}px Unbounded, "Archivo Black", sans-serif`;
    ctx.textAlign = "center";
    ctx.lineJoin = "round";
    ctx.lineWidth = 9 * g.unit;
    ctx.strokeStyle = "#FFF8E8";
    ctx.fillStyle = p.kind === "bad" ? "#B3141C" : p.kind === "paf" ? GOLUT_INK : "#1d7a2f";
    const y = p.y - p.t * 80 * g.unit;
    ctx.strokeText(p.text, p.x, y);
    ctx.fillText(p.text, p.x, y);
    ctx.globalAlpha = 1;
  });
}

function golutRound(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

function golutStar(ctx, x, y, r, rot) {
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(rot);
  ctx.beginPath();
  for (let i = 0; i < 10; i++) {
    const rr = i % 2 ? r * 0.45 : r;
    const a = -Math.PI / 2 + i * Math.PI / 5;
    ctx.lineTo(Math.cos(a) * rr, Math.sin(a) * rr);
  }
  ctx.closePath();
  ctx.fillStyle = "#F5C518";
  ctx.strokeStyle = GOLUT_INK;
  ctx.lineWidth = Math.max(1.5, r * 0.18);
  ctx.fill();
  ctx.stroke();
  ctx.restore();
}

// L'alouette (« l'alauza ») -- poses : rest (repos, cligne de l'oeil), eat
// (bec ouvert), jump (ailes levees), oops (plumes ebouriffees, yeux en croix).
// (x, y) = pieds ; face = 1 (vers la droite) ou -1.
const LARK = (() => {
  const P = (d) => new Path2D(d);
  return {
    legs: P("M-14 -8 L-18 22 M-26 22 L-8 22 M14 -8 L18 22 M8 22 L28 22"),
    legsJump: P("M-14 -8 L-24 8 M14 -8 L6 10"),
    tail: P("M-62 -40 L-112 -62 L-100 -38 L-116 -18 L-60 -22 Z"),
    belly: P("M-30 -30 Q0 22 48 -18 Q40 -60 6 -62 Q-24 -60 -30 -30 Z"),
    speckles: P("M2 -40 l4 9 M18 -30 l4 9 M-6 -20 l4 9 M14 -14 l4 9 M30 -40 l4 9"),
    scarf: P("M8 -86 Q44 -70 78 -92 L84 -72 Q44 -50 6 -66 Z"),
    scarfStripe: P("M10 -76 Q44 -62 80 -82"),
    scarfEnd: P("M-4 -70 L-30 -34 L-12 -34 L4 -62 Z"),
    scarfEndStripe: P("M-6 -66 L-20 -44"),
    wing: P("M-46 -64 Q-8 -92 26 -60 Q8 -22 -34 -14 Q-62 -30 -46 -64 Z"),
    wingLines: P("M-30 -52 Q-6 -66 14 -50 M-36 -36 Q-12 -46 8 -34"),
    wingUp: P("M-30 -70 Q-90 -170 -40 -190 Q0 -160 18 -78 Z"),
    wingUpLines: P("M-36 -110 Q-50 -150 -38 -170 M-20 -100 Q-24 -140 -14 -160"),
    crest: P("M30 -150 L20 -196 L42 -160 L52 -192 L58 -152 Z"),
    beak: P("M80 -128 L122 -118 L80 -106 Z"),
    beakTop: P("M80 -128 L124 -146 L84 -116 Z"),
    beakLow: P("M82 -114 L120 -100 L80 -104 Z"),
    beakOops: P("M80 -124 L118 -110 L80 -106 Z"),
    ruffle: P("M-40 -96 l-10 -20 M-10 -104 l-4 -22 M-66 -70 l-20 -10 M20 -168 l-6 -16"),
    eyeX: P("M48 -134 L64 -118 M64 -134 L48 -118"),
    eyeShut: P("M46 -126 Q56 -118 66 -126"),
    // v1.95 : ailes croisees au-dessus de la tete, en parapluie
    wingShield: P("M-96 30 Q-90 -40 0 -58 Q30 -60 52 -50 Q20 -30 6 -2 Q-40 -4 -96 30 Z"),
    wingShieldLines: P("M-70 12 Q-60 -26 -10 -42 M-44 4 Q-36 -16 0 -28"),
  };
})();

function drawLark(ctx, x, y, s, pose, face, now, moving, blink) {
  const L = LARK;
  const fill = (path, color) => { ctx.fillStyle = color; ctx.fill(path); ctx.stroke(path); };
  ctx.save();
  ctx.translate(x, y);
  const hop = moving ? Math.abs(Math.sin(now / 70)) * 6 : 0;
  ctx.scale(face * s, s);
  if (pose === "oops") ctx.translate(Math.sin(now / 30) * 3, 0);
  ctx.translate(0, -hop);
  ctx.lineJoin = "round";
  ctx.lineCap = "round";
  ctx.strokeStyle = GOLUT_INK;
  // pattes (trottinent quand elle court)
  ctx.save();
  ctx.strokeStyle = "#E8892B"; ctx.lineWidth = 7;
  if (pose === "jump") ctx.stroke(L.legsJump);
  else {
    if (moving) { ctx.translate(0, hop); ctx.transform(1, 0, Math.sin(now / 70) * 0.25, 1, 0, 0); }
    ctx.stroke(L.legs);
  }
  ctx.restore();
  ctx.lineWidth = 5;
  fill(L.tail, "#8A6440");
  ctx.fillStyle = "#D2A46C";
  ctx.beginPath(); ctx.ellipse(0, -46, 70, 56, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  ctx.fillStyle = "#F7E7C8"; ctx.fill(L.belly);
  ctx.save(); ctx.strokeStyle = "#B98A55"; ctx.lineWidth = 4; ctx.stroke(L.speckles); ctx.restore();
  fill(L.scarf, "#F5C518");
  ctx.save(); ctx.strokeStyle = "#B3141C"; ctx.lineWidth = 7; ctx.stroke(L.scarfStripe); ctx.restore();
  fill(L.scarfEnd, "#F5C518");
  ctx.save(); ctx.strokeStyle = "#B3141C"; ctx.lineWidth = 5; ctx.stroke(L.scarfEndStripe); ctx.restore();
  if (pose === "jump") {
    ctx.save(); ctx.translate(0, -70); ctx.rotate(Math.sin(now / 55) * 0.18); ctx.translate(0, 70);
    fill(L.wingUp, "#9C7146");
    ctx.strokeStyle = "#6E4D2C"; ctx.lineWidth = 4; ctx.stroke(L.wingUpLines); ctx.restore();
  } else {
    fill(L.wing, "#9C7146");
    ctx.save(); ctx.strokeStyle = "#6E4D2C"; ctx.lineWidth = 4; ctx.stroke(L.wingLines); ctx.restore();
  }
  // huppe (bouge un peu)
  ctx.save();
  ctx.translate(44, -150);
  ctx.rotate(pose === "oops" ? 0.32 : Math.sin(now / 400) * 0.08);
  ctx.translate(-44, 150);
  fill(L.crest, "#9C7146");
  ctx.restore();
  ctx.fillStyle = "#D2A46C";
  ctx.beginPath(); ctx.arc(44, -118, 40, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  ctx.fillStyle = "rgba(242,160,138,.8)";
  ctx.beginPath(); ctx.arc(26, -104, 9, 0, Math.PI * 2); ctx.fill();
  // oeil
  if (pose === "oops") ctx.stroke(L.eyeX);
  else if (blink || pose === "shield") ctx.stroke(L.eyeShut);
  else {
    ctx.fillStyle = "#fff"; ctx.beginPath(); ctx.arc(56, -126, 13, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.fillStyle = GOLUT_INK; ctx.beginPath(); ctx.arc(60, -125, 7, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = "#fff"; ctx.beginPath(); ctx.arc(63, -128, 2.5, 0, Math.PI * 2); ctx.fill();
  }
  // bec
  if (pose === "eat") { fill(L.beakTop, "#F0902A"); fill(L.beakLow, "#E07A1C"); }
  else if (pose === "oops") fill(L.beakOops, "#F0902A");
  else fill(L.beak, "#F0902A");
  if (pose === "oops") {
    ctx.save(); ctx.strokeStyle = "#6E4D2C"; ctx.lineWidth = 4; ctx.stroke(L.ruffle); ctx.restore();
  }
  if (pose === "shield") {
    [1, -1].forEach((dir) => {
      ctx.save();
      ctx.translate(30, -150);
      ctx.scale(dir, 1);
      ctx.lineWidth = 5;
      fill(L.wingShield, "#9C7146");
      ctx.strokeStyle = "#6E4D2C"; ctx.lineWidth = 4; ctx.stroke(L.wingShieldLines);
      ctx.restore();
    });
  }
  ctx.restore();
}

function showGolutFin(payload) {
  stopGolut();
  if (typeof stopDiaporama === "function") stopDiaporama();
  showOnly("golutFin");
  setFin(screens.golutFin, $("golut-fin-score"), $("golut-fin-total"), String(payload.score || 0), "ponches",
    payload.score >= 150 ? 3 : payload.score >= 70 ? 2 : payload.score > 0 ? 1 : 0);
  const parts = [payload.good + " bon(s)", payload.bad + " marrit(s)"];
  if (payload.best_streak >= GOLUT.SERIES_MIN) parts.push("sèria max ×" + payload.best_streak);
  $("golut-fin-detail").textContent = parts.join(" · ");
}

// ===================== Qué ausisses ? =========================================
let qaKey = null;
let qaReplay = 0;
let qaClock = null;

function qaPlay() {
  const audio = $("qa-audio");
  audio.currentTime = 0;
  audio.play().catch(() => {});
}

// v1.92 : temps par mot (anneau autour du haut-parleur), mot ecrit en
// indice a la moitie du temps, +2 avant l'indice / +1 apres.
const QA_RING = 2 * Math.PI * 52;

function showQa(payload) {
  if (typeof stopDiaporama === "function") stopDiaporama();
  showOnly("qa");
  const nfc = payload.mode === "nfc";
  $("qa-progress").textContent = (payload.index + 1) + " / " + payload.total;
  $("qa-title").textContent = nfc ? "Escota e pausa l'objècte" : "Escota e causís l'imatge";
  $("qa-score").textContent = payload.score;

  // Indice
  const hint = $("qa-hint");
  const word = $("qa-word");
  const label = $("qa-hint-label");
  const sub = $("qa-word-hint");
  const pts = $("qa-pts");
  hint.classList.toggle("is-on", !!payload.word);
  hint.classList.toggle("is-correct", payload.feedback === "correct");
  hint.classList.toggle("is-wrong", payload.feedback === "wrong" || payload.feedback === "timeout");
  word.textContent = payload.word ? "« " + payload.word + " »" : (payload.blanks || "");
  word.classList.toggle("qa-blanks", !payload.word && !!payload.blanks);
  sub.textContent = "";
  if (payload.feedback === "correct") {
    label.textContent = payload.points > 1 ? "Plan ausit ! Sens indici" : "Plan ausit !";
    pts.textContent = "+" + payload.points + (payload.points > 1 ? " ponches" : " ponch");
  } else if (payload.feedback) {
    label.textContent = payload.feedback === "timeout" ? "Temps acabat ! Èra" : "Èra";
    sub.textContent = payload.name_fr || "";
    pts.textContent = "0";
  } else {
    pts.textContent = "+" + payload.points_now + (payload.points_now > 1 ? " ponches" : " ponch");
    label.textContent = payload.word ? "Indici" : "";
  }
  pts.classList.toggle("hidden", (payload.max_score === payload.total && !payload.feedback)
    || (!!payload.feedback && !payload.points));

  document.querySelectorAll("#screen-qa .qa-images-only").forEach((el) => el.classList.toggle("hidden", nfc));
  $("qa-nfc").classList.toggle("hidden", !nfc || !!payload.feedback);
  const box = $("qa-choices");
  box.innerHTML = "";
  box.classList.toggle("hidden", nfc && !payload.feedback);
  const cards = nfc ? (payload.feedback && payload.image ? [{ id: payload.correct_id, image: payload.image }] : []) : payload.choices;
  cards.forEach((choice, index) => {
    const card = document.createElement("button");
    card.type = "button";
    let cls = "qa-card";
    if (!nfc && index === payload.cursor && !payload.feedback) cls += " selected";
    if (payload.feedback && choice.id === payload.correct_id) cls += " is-correct";
    if (payload.feedback === "wrong" && choice.id === payload.answered_id) cls += " is-wrong";
    card.className = cls;
    const img = document.createElement("img");
    img.src = choice.image;
    img.alt = "";
    card.appendChild(img);
    if (!nfc) {
      const letter = document.createElement("span");
      letter.className = "qa-letter";
      letter.textContent = "ABCD"[index];
      card.appendChild(letter);
    }
    card.addEventListener("click", () => {
      if (!nfc) fetch("/que_ausisses/select", { method: "POST", headers: { "Content-Type": "application/json" },
                                                body: JSON.stringify({ index }) });
    });
    box.appendChild(card);
  });
  // Son : a chaque nouveau mot, et a chaque « tornar escotar »
  const audio = $("qa-audio");
  if (qaKey !== payload.word_key || audio.dataset.src !== payload.audio) {
    qaKey = payload.word_key;
    qaReplay = payload.replay;
    audio.src = payload.audio;
    audio.dataset.src = payload.audio;
    qaPlay();
  } else if (payload.replay !== qaReplay) {
    qaReplay = payload.replay;
    qaPlay();
  }
  // Temps total + anneau du mot en cours
  clearInterval(qaClock);
  const base = payload.elapsed_ms || 0;
  const spent = payload.spent_ms || 0;
  const since = performance.now();
  const arc = $("qa-ring-arc");
  const tick = () => {
    const now = payload.feedback ? 0 : performance.now() - since;
    const s = Math.floor((base + now) / 1000);
    $("qa-time").textContent = Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");
    const left = payload.feedback ? 0 : Math.max(0, payload.word_ms - spent - now);
    arc.style.strokeDashoffset = String(QA_RING * (1 - left / payload.word_ms));
    arc.classList.toggle("is-late", left <= payload.word_ms / 2);
    $("qa-secs").textContent = payload.feedback ? "" : Math.ceil(left / 1000) + " s";
    if (!payload.word && !payload.feedback && payload.hint) {
      const toHint = Math.ceil((left - payload.word_ms / 2) / 1000);
      label.textContent = toHint > 0 ? "Indici dins " + toHint + " s" : "Indici";
    } else if (!payload.word && !payload.feedback) {
      label.textContent = "Escota plan…";
    }
  };
  arc.style.strokeDasharray = String(QA_RING);
  tick();
  if (!payload.feedback) qaClock = setInterval(tick, 200);
}

function stopQa() {
  clearInterval(qaClock);
  qaKey = null;
  const audio = document.getElementById("qa-audio");
  if (audio && !audio.paused) audio.pause();
}

function showQaFin(payload) {
  stopQa();
  if (typeof stopDiaporama === "function") stopDiaporama();
  showOnly("qaFin");
  const max = payload.max_score || payload.total;
  setFin(screens.qaFin, $("qa-fin-score"), $("qa-fin-total"), String(payload.score),
    max === payload.total ? totalLabel(payload.total) : "ponches " + totalLabel(max),
    starsForRatio(max ? payload.score / max : 0));
}

document.addEventListener("DOMContentLoaded", () => {
  const speaker = document.getElementById("qa-speaker");
  if (speaker) speaker.addEventListener("click", qaPlay);
  const golutSpeaker = document.getElementById("golut-speaker");
  if (golutSpeaker) golutSpeaker.addEventListener("click", () => {
    if (golut && golut.audio.src) { golut.audio.currentTime = 0; golut.audio.play().catch(() => {}); }
  });
});
