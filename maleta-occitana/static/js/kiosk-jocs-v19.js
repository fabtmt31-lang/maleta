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
    roundSeconds: payload.round_seconds, jumpAllowed: payload.jump, canvas, ctx: canvas.getContext("2d"),
    started: null, last: null, round: -1, score: 0, good: 0, bad: 0, streak: 0, bestStreak: 0, roundsFull: 0,
    falling: [], popups: [], spawnIn: 0.4, roundTargets: 0, roundMissed: 0,
    bird: { x: 0.5, y: 0, vy: 0, vx: 0, face: 1, pose: "rest", poseUntil: 0 },
    held: { left: false, right: false, padLeft: false, padRight: false }, impulse: { dir: 0, until: 0 },
    pointerX: null, ended: false, raf: null, keys: golutHeldKeys(), audio: new Audio(),
  };
  document.getElementById("golut-jump-hint").classList.toggle("hidden", !payload.jump);
  document.getElementById("golut-score").textContent = "0";
  golutResize();
  golut.raf = requestAnimationFrame(golutFrame);
}

function stopGolut() {
  if (!golut) return;
  cancelAnimationFrame(golut.raf);
  try { golut.audio.pause(); } catch (e) { /* rien */ }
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
  document.getElementById("golut-word").textContent = (r.name_oc || "").toUpperCase();
  document.getElementById("golut-word-fr").textContent = r.name_fr || "";
  document.getElementById("golut-round").textContent = (g.round + 1) + " / " + g.rounds.length;
  if (typeof fitText === "function") fitText(document.getElementById("golut-word"), 30);
  if (r.audio) {
    g.audio.src = r.audio;
    g.audio.play().catch(() => {});
  }
}

function golutSpawn() {
  const g = golut;
  const others = g.items.filter((i) => i.id !== g.target);
  const isTarget = !others.length || Math.random() < GOLUT.TARGET_SHARE;
  const item = isTarget ? g.items.find((i) => i.id === g.target) : others[Math.floor(Math.random() * others.length)];
  const size = 96 * g.unit;
  const speed = GOLUT.BASE_FALL * (1 + GOLUT.FALL_STEP * g.round) * g.unit * (0.85 + Math.random() * 0.3);
  g.falling.push({ id: item.id, x: size / 2 + Math.random() * (g.w - size), y: g.h * 0.2 - size, size, speed,
                   spin: (Math.random() - 0.5) * 0.6, angle: 0, target: isTarget });
  if (isTarget) g.roundTargets += 1;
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
  else if (!holding && (data.action === "left" || data.action === "right")) {
    // Appui simple (manette lue par la borne) : petit elan dans la direction.
    golut.impulse = { dir: data.action === "left" ? -1 : 1, until: performance.now() + 260 };
  }
}

function golutJump() {
  const b = golut.bird;
  if (!golut.jumpAllowed || b.y < -1) return;
  b.vy = -1050 * golut.unit;
  b.pose = "jump";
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
  golut.pointerX = (event.clientX - rect.left) * k;
  if (type === "pointerdown" && (event.clientY - rect.top) * k < golut.ground - 220 * golut.unit) golutJump();
}));
document.addEventListener("pointerup", () => { if (golut) golut.pointerX = null; });

function golutFrame(now) {
  const g = golut;
  if (!g) return;
  if (g.started === null) {
    g.started = now;
    g.last = now;
    golutNextRound(now);
  }
  const dt = Math.min(0.05, (now - g.last) / 1000);
  g.last = now;
  const elapsed = (now - g.started) / 1000;
  if (!g.ended && elapsed >= g.duration) {
    golutEnd();
  }
  if (!g.ended && Math.floor(elapsed / g.roundSeconds) > g.round && g.round + 1 < g.rounds.length) golutNextRound(now);

  golutPadState();
  golutUpdate(dt, now);
  golutDraw(now);

  const left = Math.max(0, g.duration - elapsed);
  const secs = Math.ceil(left);
  document.getElementById("golut-time").textContent = Math.floor(secs / 60) + ":" + String(secs % 60).padStart(2, "0");
  const inRound = (elapsed % g.roundSeconds) / g.roundSeconds;
  document.getElementById("golut-bar").style.width = (100 * (1 - inRound)) + "%";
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
  const margin = 125 * g.unit / g.w;                   // l'alouette reste entiere a l'ecran
  b.x = Math.max(margin, Math.min(1 - margin, b.x + b.vx * dt));
  if (dir) b.face = dir;
  // Saut
  if (b.y < 0 || b.vy < 0) {
    b.vy += 2600 * g.unit * dt;
    b.y = Math.min(0, b.y + b.vy * dt);
    if (b.y === 0) { b.vy = 0; if (b.pose === "jump") b.pose = "rest"; }
  }
  if (b.pose !== "jump" && b.poseUntil < now) b.pose = "rest";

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
  const catchW = 120 * g.unit;
  const headY = by - 150 * g.unit;
  g.falling = g.falling.filter((f) => {
    f.y += f.speed * dt;
    f.angle += f.spin * dt;
    const cy = f.y + f.size / 2;
    if (!g.ended && Math.abs(f.x - bx) < catchW / 2 + f.size * 0.3 && cy > headY - f.size * 0.2 && cy < by - 20 * g.unit) {
      golutCatch(f, now);
      return false;
    }
    if (f.y > g.ground + 20 * g.unit) {
      if (f.target) g.roundMissed += 1;
      return false;
    }
    return true;
  });
  g.popups = g.popups.filter((p) => (p.t += dt) < p.life);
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
}

function golutEnd() {
  const g = golut;
  g.ended = true;
  if (g.roundTargets > 0 && g.roundMissed === 0 && g.falling.every((f) => !f.target)) {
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

function golutDraw(now) {
  const g = golut;
  const ctx = g.ctx;
  ctx.setTransform(g.ratio, 0, 0, g.ratio, 0, 0);
  // Ciel et pre
  ctx.fillStyle = "#9fd1f3";
  ctx.fillRect(0, 0, g.w, g.h);
  ctx.fillStyle = "#ffffffaa";
  [[0.15, 0.32, 1], [0.72, 0.27, 1.3], [0.45, 0.5, 0.8]].forEach(([x, y, s]) => {
    const cx = ((x + now / 400000) % 1.2 - 0.1) * g.w;
    ctx.beginPath();
    ctx.ellipse(cx, y * g.h, 70 * s * g.unit, 26 * s * g.unit, 0, 0, Math.PI * 2);
    ctx.ellipse(cx + 50 * s * g.unit, y * g.h + 6, 50 * s * g.unit, 20 * s * g.unit, 0, 0, Math.PI * 2);
    ctx.fill();
  });
  ctx.fillStyle = "#7fb34c";
  ctx.fillRect(0, g.ground, g.w, g.h - g.ground);
  ctx.fillStyle = "#6c9c3d";
  ctx.fillRect(0, g.ground, g.w, 6 * g.unit);

  // Objets qui tombent
  g.falling.forEach((f) => {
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

  drawLark(ctx, g.bird.x * g.w, g.ground + g.bird.y, g.unit * 1.15, g.bird.pose, g.bird.face, now);

  // Points qui s'envolent
  g.popups.forEach((p) => {
    const a = 1 - p.t / p.life;
    ctx.globalAlpha = Math.max(0, a);
    ctx.font = `900 ${Math.round(46 * g.unit)}px Unbounded, "Archivo Black", sans-serif`;
    ctx.textAlign = "center";
    ctx.lineWidth = 6 * g.unit;
    ctx.strokeStyle = "#fffaf0";
    ctx.fillStyle = p.kind === "bad" ? "#B3141C" : "#1d7a2f";
    const y = p.y - p.t * 70 * g.unit;
    ctx.strokeText(p.text, p.x, y);
    ctx.fillText(p.text, p.x, y);
    ctx.globalAlpha = 1;
  });
}

// L'alouette (huppe, echarpe jaune et rouge) -- poses : rest, eat (bec
// ouvert), jump (ailes), oops (plumes ebouriffees). (x, y) = pieds.
function drawLark(ctx, x, y, s, pose, face, now) {
  const INK = "#1c1210", BODY = "#c9a06b", DARK = "#8a6a45", BELLY = "#f2e2c4", ORANGE = "#f0902a";
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(face * s, s);
  ctx.lineJoin = "round";
  ctx.lineCap = "round";
  ctx.lineWidth = 6;
  ctx.strokeStyle = INK;
  const shake = pose === "oops" ? Math.sin(now / 30) * 3 : 0;
  ctx.translate(shake, 0);
  // Pattes
  if (pose !== "jump") {
    ctx.strokeStyle = ORANGE;
    ctx.lineWidth = 7;
    [[-14, -6], [12, 6]].forEach(([lx, off]) => {
      ctx.beginPath(); ctx.moveTo(lx, -44); ctx.lineTo(lx - 4 + off * 0.2, -4); ctx.lineTo(lx + 10, -4); ctx.stroke();
    });
    ctx.strokeStyle = INK;
    ctx.lineWidth = 6;
  }
  // Queue
  ctx.fillStyle = DARK;
  ctx.beginPath(); ctx.moveTo(-58, -86); ctx.lineTo(-104, -100); ctx.lineTo(-92, -76); ctx.lineTo(-106, -56); ctx.lineTo(-54, -66); ctx.closePath();
  ctx.fill(); ctx.stroke();
  // Corps
  ctx.fillStyle = BODY;
  ctx.beginPath(); ctx.ellipse(0, -84, 64, 46, -0.12, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  ctx.fillStyle = BELLY;
  ctx.beginPath(); ctx.ellipse(16, -70, 36, 26, -0.2, 0, Math.PI * 2); ctx.fill();
  ctx.strokeStyle = DARK; ctx.lineWidth = 4;
  [[10, -78], [24, -72], [14, -62], [30, -60]].forEach(([fx, fy]) => { ctx.beginPath(); ctx.moveTo(fx, fy); ctx.lineTo(fx + 5, fy + 9); ctx.stroke(); });
  ctx.strokeStyle = INK; ctx.lineWidth = 6;
  // Aile
  ctx.fillStyle = DARK;
  ctx.beginPath();
  if (pose === "jump") {
    const flap = Math.sin(now / 60) * 10;
    ctx.moveTo(-10, -100); ctx.quadraticCurveTo(-60, -170 - flap, -30, -176 - flap); ctx.quadraticCurveTo(10, -150, 14, -104);
  } else {
    ctx.moveTo(-26, -106); ctx.quadraticCurveTo(10, -122, 22, -96); ctx.lineTo(-6, -62); ctx.quadraticCurveTo(-30, -70, -26, -106);
  }
  ctx.closePath(); ctx.fill(); ctx.stroke();
  // Tete
  ctx.fillStyle = BODY;
  // huppe
  ctx.beginPath(); ctx.moveTo(18, -160); ctx.lineTo(12, -198); ctx.lineTo(30, -168); ctx.lineTo(38, -192); ctx.lineTo(44, -162); ctx.closePath();
  ctx.fillStyle = DARK; ctx.fill(); ctx.stroke();
  ctx.fillStyle = BODY;
  ctx.beginPath(); ctx.arc(36, -138, 32, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  // Echarpe
  ctx.fillStyle = "#F5C518";
  ctx.beginPath(); ctx.moveTo(10, -112); ctx.quadraticCurveTo(38, -98, 64, -116); ctx.lineTo(68, -104); ctx.quadraticCurveTo(38, -84, 8, -100); ctx.closePath();
  ctx.fill(); ctx.stroke();
  ctx.fillStyle = "#B3141C";
  ctx.beginPath(); ctx.moveTo(30, -96); ctx.lineTo(24, -76); ctx.lineTo(38, -80); ctx.closePath(); ctx.fill(); ctx.stroke();
  // Oeil
  if (pose === "oops") {
    ctx.beginPath(); ctx.moveTo(38, -152); ctx.lineTo(52, -138); ctx.moveTo(52, -152); ctx.lineTo(38, -138); ctx.stroke();
  } else {
    ctx.fillStyle = "#fff";
    ctx.beginPath(); ctx.arc(46, -144, 11, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.fillStyle = INK;
    ctx.beginPath(); ctx.arc(49, -144, 5, 0, Math.PI * 2); ctx.fill();
  }
  // Bec
  ctx.fillStyle = ORANGE;
  ctx.beginPath();
  if (pose === "eat") {
    ctx.moveTo(64, -146); ctx.lineTo(102, -160); ctx.lineTo(68, -138); ctx.lineTo(100, -124); ctx.lineTo(64, -130);
  } else {
    ctx.moveTo(64, -146); ctx.lineTo(102, -136); ctx.lineTo(64, -128);
  }
  ctx.closePath(); ctx.fill(); ctx.stroke();
  // Plumes ebouriffees
  if (pose === "oops") {
    ctx.strokeStyle = DARK;
    [[-30, -134], [0, -140], [-50, -116]].forEach(([px, py]) => { ctx.beginPath(); ctx.moveTo(px, py); ctx.lineTo(px - 8, py - 18); ctx.stroke(); });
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
});
