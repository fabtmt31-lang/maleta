// Ecran du kiosque : recoit l'etat du jeu par websocket (namespace /kiosk)
// et bascule entre les differents ecrans.
//
// v1.1 (refonte « 3 directions ») : les ecrans sont dessines pour une scene
// de 1280x720 mise a l'echelle de l'ecran reel (voir kiosk.html), et existent
// en 3 modeles (Senhal, Mercat, Nuèch) qui partagent EXACTEMENT les memes
// identifiants HTML -- ce fichier ne connait le modele actif que pour
// quelques details de presentation (numerotation des tuiles, « sus 10 » ou
// « / 10 », libelles des cartes Memòria). Plus aucun rappel de touche sur
// les tuiles du menu : il etait faux des que les touches etaient
// reassignees, et la barre d'aide en bas d'ecran l'indique deja (demande de
// Fabien).

const TEMPLATE = window.MALETA_TEMPLATE || document.body.dataset.template || "senhal";

const screens = {
  externe: document.getElementById("screen-externe"),
  attract: document.getElementById("screen-attract"),
  diaporama: document.getElementById("screen-diaporama"),
  descoberta: document.getElementById("screen-descoberta"),
  menu: document.getElementById("screen-menu"),
  troba: document.getElementById("screen-troba"),
  trobaFin: document.getElementById("screen-troba-fin"),
  vertadier: document.getElementById("screen-vertadier"),
  vertadierFin: document.getElementById("screen-vertadier-fin"),
  duel: document.getElementById("screen-duel"),
  duelFin: document.getElementById("screen-duel-fin"),
  memoriaChoice: document.getElementById("screen-memoria-choice"),
  initials: document.getElementById("screen-initials"),
  records: document.getElementById("screen-records"),
  memoria: document.getElementById("screen-memoria"),
  memoriaFin: document.getElementById("screen-memoria-fin"),
  quiz: document.getElementById("screen-quiz"),
  quizFin: document.getElementById("screen-quiz-fin"),
  escota: document.getElementById("screen-escota"),
  escotaPlay: document.getElementById("screen-escota-play"),
  anar: document.getElementById("screen-anar"),
  golut: document.getElementById("screen-golut"),
  golutFin: document.getElementById("screen-golut-fin"),
  qa: document.getElementById("screen-qa"),
  qaFin: document.getElementById("screen-qa-fin"),
  carta: document.getElementById("screen-carta"),
  cartaFin: document.getElementById("screen-carta-fin"),
};

function showOnly(name) {
  for (const key in screens) {
    screens[key].classList.toggle("hidden", key !== name);
  }
}

function $(id) {
  return document.getElementById(id);
}

// --- Ajustement automatique de la taille du texte (v1.1) --------------------
//
// Remplace les classes question-medium/long/xlong de la v1.03 : chaque texte
// variable (mot, question, reponse) part de la taille prevue par la maquette
// (font-size du CSS) et diminue jusqu'a tenir dans sa boite (largeur ET
// hauteur maximales definies dans le CSS du modele). Un mot occitan long ou
// une question de Quiz de 3 lignes reste ainsi toujours entierement visible.
// Les mesures se font dans le repere de la scene (avant mise a l'echelle),
// donc independamment de la resolution de l'ecran.
const fittedElements = new Set();

function fitText(el, minPx) {
  if (!el) return;
  fittedElements.add(el);
  el.dataset.fitMin = String(minPx || 14);
  el.style.fontSize = "";
  if (!el.offsetParent || !el.textContent) return; // ecran cache : refait a l'affichage
  const min = minPx || 14;
  const style = getComputedStyle(el);
  let size = parseFloat(style.fontSize) || 32;
  // Hauteur : on compare a la hauteur MAXIMALE prevue par le CSS (et non a la
  // boite courante, que les jambages des lettres depassent toujours un peu).
  const maxHeight = parseFloat(style.maxHeight);
  const tooBig = () =>
    el.scrollWidth > el.clientWidth + 1 ||
    (!isNaN(maxHeight) && el.scrollHeight > maxHeight + 2);
  let guard = 0;
  while (size > min && guard < 80 && tooBig()) {
    size = Math.max(min, size - Math.max(1, Math.round(size * 0.06)));
    el.style.fontSize = size + "px";
    guard++;
  }
}

function refitVisible() {
  fittedElements.forEach((el) => {
    if (el.offsetParent) fitText(el, Number(el.dataset.fitMin) || 14);
  });
}
window.maletaRefit = refitVisible;
if (document.fonts && document.fonts.ready) {
  // Les polices locales arrivent juste apres le premier rendu : les mesures
  // faites avant leur chargement seraient fausses.
  document.fonts.ready.then(refitVisible);
}

// --- Petits elements communs -------------------------------------------------

// Barre de progression (un segment/point par question) : faites, en cours, a venir.
function renderSteps(container, index, total) {
  if (!container) return;
  const count = Math.max(0, Math.min(total || 0, 30));
  container.innerHTML = "";
  for (let i = 0; i < count; i++) {
    const step = document.createElement("span");
    step.className = "step " + (i < index ? "step-done" : i === index ? "step-current" : "step-todo");
    container.appendChild(step);
  }
}

function totalLabel(total) {
  return TEMPLATE === "mercat" ? "/ " + total : "sus " + total;
}

// Etoiles du modele Mercat (masquees par le CSS des autres modeles).
function setStars(screen, stars) {
  const icons = screen.querySelectorAll(".fin-stars .icon");
  icons.forEach((icon, i) => icon.classList.toggle("on", i < stars));
}

function starsForRatio(ratio) {
  if (ratio >= 0.8) return 3;
  if (ratio >= 0.5) return 2;
  if (ratio > 0) return 1;
  return 0;
}

function setFin(screen, valueEl, totalEl, value, totalText, stars) {
  valueEl.textContent = value;
  totalEl.textContent = totalText;
  setStars(screen, stars);
  fitText(valueEl, 28);
}

// Retour visuel (Bravo ! / Fals ! / Temps acabat !) affiche sur la carte de
// la question. kind : "correct" | "wrong" | "" (rien).
function setFeedback(el, text, kind) {
  el.textContent = text || "";
  el.className = "q-feedback" + (kind ? " feedback-" + kind : "");
  const card = el.closest(".q-card");
  if (card) {
    card.classList.toggle("is-correct", kind === "correct");
    card.classList.toggle("is-wrong", kind === "wrong");
  }
}

function setAnswerState(el, state) {
  el.classList.toggle("is-right", state === "right");
  el.classList.toggle("is-dim", state === "dim");
}

// v1.03 (revue de code) : la barre de temps d'une question repartait a 100 %
// a CHAQUE nouvel etat recu sans retour visuel -- au Duèl, des que le joueur 1
// repondait, la barre se remplissait a nouveau alors que le minuteur du
// serveur continuait de tourner. Le serveur envoie desormais le temps restant
// ("time_left", en secondes) : on reconstitue le point de depart de la barre
// a partir de lui. Absent (null) = question qui vient de commencer.
function timerStartFor(timeLeft, durationMs) {
  if (typeof timeLeft !== "number") return performance.now();
  const leftMs = Math.min(durationMs, Math.max(0, timeLeft * 1000));
  return performance.now() - (durationMs - leftMs);
}

// Barre de temps animee cote client (le serveur ne pousse pas un tick par
// seconde). Un minuteur par ecran, pour ne jamais interferer entre jeux.
const timers = {};

function startTimer(name, barId, screenKey, durationMs, timeLeft) {
  stopTimer(name);
  const t = { start: timerStartFor(timeLeft, durationMs), duration: durationMs, raf: null };
  timers[name] = t;
  const bar = $(barId);
  const step = () => {
    const remaining = Math.max(0, 1 - (performance.now() - t.start) / t.duration);
    bar.style.width = (remaining * 100) + "%";
    bar.classList.toggle("timer-low", remaining < 0.25);
    if (remaining > 0 && !screens[screenKey].classList.contains("hidden") && timers[name] === t) {
      t.raf = requestAnimationFrame(step);
    }
  };
  step();
}

function stopTimer(name, barId) {
  const t = timers[name];
  if (t && t.raf) cancelAnimationFrame(t.raf);
  timers[name] = null;
  if (barId) {
    const bar = $(barId);
    bar.style.width = "0%";
    bar.classList.remove("timer-low");
  }
}

// v1.03 : la prononciation d'un objet continuait de jouer par-dessus l'ecran
// suivant (ex. retour au menu depuis Descobèrta) -- coupee des qu'on quitte
// les ecrans qui l'utilisent.
const AUDIO_STATES = ["descoberta", "troba", "troba_fin"];
function pauseObjectAudio() {
  const audio = $("object-audio");
  if (!audio.paused) audio.pause();
}

function playObjectAudio(filename) {
  const audio = $("object-audio");
  audio.src = "/media/objects/audio/" + encodeURIComponent(filename);
  audio.play().catch(() => {
    // lecture auto bloquee tant qu'il n'y a pas eu d'interaction -- sans
    // consequence en Chromium --kiosk avec l'autoplay autorise.
  });
}

// v1.92 : evenement en cours -- bandeau en haut (menu, veille, recòrds, fins ;
// cache pendant une partie) et phrase des ecrans de fin.
const EVENT_BANNER_STATES = ["menu", "veille", "records", "initials"];
function renderEvent(payload) {
  const ev = payload.event;
  const banner = $("event-banner");
  const show = !!(ev && ev.banner && (EVENT_BANNER_STATES.includes(payload.state) || /_fin$/.test(payload.state)));
  document.body.classList.toggle("ev-on", show);
  if (banner) {
    banner.classList.toggle("hidden", !show);
    if (ev) {
      banner.dataset.color = ev.color;
      $("eb-name").textContent = ev.name;
      $("eb-sub").textContent = [ev.subtitle, ev.dates].filter(Boolean).join(" · ");
      $("eb-text").textContent = ev.text;
      $("eb-text").classList.toggle("hidden", !ev.text);
    }
  }
  document.querySelectorAll(".fin-cta").forEach((el) => {
    if (el.dataset.base === undefined) el.dataset.base = el.textContent;
    el.textContent = (ev && ev.fin_text) || el.dataset.base;
  });
  if (window.maletaRefit) window.maletaRefit();
}

function renderState(payload) {
  renderEvent(payload);
  externeActive = payload.state === "externe";
  if (!AUDIO_STATES.includes(payload.state)) pauseObjectAudio();
  if (payload.state !== "escota_play") stopEscota();
  if (payload.state !== "golut") stopGolut();
  if (payload.state !== "que_ausisses") stopQa();
  if (payload.state !== "carta") stopCarta();
  if (payload.state === "descoberta" && payload.object) {
    showDescoberta(payload.object);
  } else if (payload.state === "veille") {
    showVeille(payload.media || [], Object.assign({}, payload.diaporama || {}, { records: payload.records || [],
                                                                         partners: payload.partners || [] }));
  } else if (payload.state === "menu") {
    showMenu(payload);
  } else if (payload.state === "troba") {
    showTroba(payload);
  } else if (payload.state === "troba_fin") {
    showTrobaFin(payload);
  } else if (payload.state === "vertadier") {
    showVertadier(payload);
  } else if (payload.state === "vertadier_fin") {
    showVertadierFin(payload);
  } else if (payload.state === "duel") {
    showDuel(payload);
  } else if (payload.state === "duel_fin") {
    showDuelFin(payload);
  } else if (payload.state === "initials") {
    showInitials(payload);
  } else if (payload.state === "records") {
    showRecords(payload);
  } else if (payload.state === "memoria_choice" || payload.state === "memoria_vilatge_choice"
             || payload.state === "quiz_players") {
    // v1.8 : meme ecran pour le theme de la Memòria et « Quants jogadors ? ».
    // v0.9 : ecran "Quantas cartas ?" (un seul gabarit pour les 2 variantes).
    showMemoriaChoice(payload);
  } else if (payload.state === "memoria" || payload.state === "memoria_vilatge") {
    // v0.8 : "Memòria" et "Memòria vilatge" partagent le MEME gabarit.
    showMemoria(payload);
  } else if (payload.state === "memoria_fin" || payload.state === "memoria_vilatge_fin") {
    showMemoriaFin(payload);
  } else if (payload.state === "quiz") {
    showQuiz(payload);
  } else if (payload.state === "quiz_fin") {
    showQuizFin(payload);
  } else if (payload.state === "anar" || payload.state === "anar_detail") {
    showAnar(payload);
  } else if (payload.state === "escota") {
    showEscota(payload);
  } else if (payload.state === "escota_play") {
    showEscotaPlay(payload);
  } else if (payload.state === "golut") {
    showGolut(payload);
  } else if (payload.state === "golut_fin") {
    showGolutFin(payload);
  } else if (payload.state === "que_ausisses") {
    showQa(payload);
  } else if (payload.state === "que_ausisses_fin") {
    showQaFin(payload);
  } else if (payload.state === "carta") {
    showCarta(payload);
  } else if (payload.state === "carta_fin") {
    showCartaFin(payload);
  } else if (payload.state === "externe") {
    showExterne(payload);
  } else {
    showVeille([]);
  }
  // v1.8 : bandeau « Novèl recòrd ! » sur les ecrans de fin
  if (String(payload.state).endsWith("_fin")) {
    document.querySelectorAll(".fin-record").forEach((el) => el.classList.toggle("hidden", !payload.record));
    document.querySelectorAll(".fin-time").forEach((el) => { el.textContent = payload.time_text || ""; });
  }
}

// --- Veille : diaporama si des medias actifs existent, sinon l'ecran
// "Pausa un objècte" (borne toute neuve, sans contenu photo/video). -------

// v1.5 : diaporama plus vivant (Configuracion > Diaporama e velha) --
// transitions tirees au hasard parmi celles choisies (fondu, glissement, zoom
// lent, mosaiques 2 / 4 photos, polaroids), ordre au hasard ou de la liste,
// photos « affiche » toujours seules et entieres, bandeau « Vèni jogar ».
// Tout en CSS (aucune bibliotheque) ; une seule « diapo » a la fois a l'ecran.
let diaporamaMedia = [];
let diaporamaSettings = {};
let diaporamaQueue = [];
let diaporamaTimer = null;
// v1.03 (revue de code) : "generation" du diaporama, incrementee a chaque
// arret -- une video dont la lecture echouait APRES l'arret ne relance plus
// de minuteur fantome.
let diaporamaGeneration = 0;
let diaporamaKey = null;

function showVeille(media, settings) {
  pauseObjectAudio();
  settings = settings || {};

  if (media.length === 0) {
    stopDiaporama();
    showOnly("attract");
    return;
  }
  // v1.03 : le meme etat "veille" arrive deux fois au chargement de la page
  // (etat initial, puis connexion websocket) -- on ne relance pas le
  // diaporama depuis le debut s'il tourne deja avec les memes medias.
  const key = JSON.stringify([media, settings]);
  if (!screens.diaporama.classList.contains("hidden") && key === diaporamaKey) {
    return;
  }
  stopDiaporama();
  showOnly("diaporama");
  diaporamaKey = key;
  diaporamaMedia = media;
  diaporamaSettings = settings;
  diaporamaQueue = [];
  renderDiaporamaBanner(settings);
  nextDiaporamaSlide();
}

function renderDiaporamaBanner(settings) {
  const banner = $("diaporama-banner");
  banner.classList.toggle("hidden", !settings.banner);
  banner.classList.toggle("is-top", settings.banner_position === "top");
  $("diaporama-banner-oc").textContent = settings.banner_oc || "";
  $("diaporama-banner-fr").textContent = settings.banner_fr || "";
  screens.diaporama.classList.toggle("has-banner", !!settings.banner);
  screens.diaporama.classList.toggle("banner-top", settings.banner_position === "top");
}

function stopDiaporama() {
  diaporamaGeneration++;
  diaporamaKey = null;
  if (diaporamaTimer) {
    clearTimeout(diaporamaTimer);
    diaporamaTimer = null;
  }
  const stage = $("diaporama-stage");
  stage.querySelectorAll("video").forEach((v) => { v.onended = null; v.pause(); });
  stage.innerHTML = "";
}

function shuffled(list) {
  const out = list.slice();
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

function takeDiaporamaItem() {
  if (!diaporamaQueue.length) {
    diaporamaQueue = diaporamaSettings.order === "list" ? diaporamaMedia.slice() : shuffled(diaporamaMedia);
    // v1.8 : une diapositive de recòrds toutes les 5 photos environ
    const boards = diaporamaSettings.records || [];
    boards.forEach((board, i) => {
      const pos = Math.min(diaporamaQueue.length, 4 + i * 5);
      diaporamaQueue.splice(pos, 0, { media_type: "records", board: board });
    });
    // v1.94 : merci aux commercants partenaires (Ont es ?), une fois par tour
    const partners = diaporamaSettings.partners || [];
    if (partners.length) {
      diaporamaQueue.splice(Math.min(diaporamaQueue.length, 2), 0, { media_type: "partners", partners: partners });
    }
  }
  return diaporamaQueue.shift();
}

// Photos « ordinaires » suivantes (pour une mosaique), sans les retirer si
// la file n'en contient pas assez.
function takeMorePhotos(count) {
  const picked = [];
  for (let i = 0; i < diaporamaQueue.length && picked.length < count; i++) {
    const item = diaporamaQueue[i];
    if (item.media_type === "image" && !item.fullscreen) picked.push(i);
  }
  if (picked.length < count) return null;
  return picked.reverse().map((i) => diaporamaQueue.splice(i, 1)[0]).reverse();
}

function mediaUrl(item) {
  if (item.url) return item.url;  // v1.92 : affiche d'un evenement
  return "/media/library/" + encodeURIComponent(item.filename);
}

function captionNode(text) {
  const el = document.createElement("div");
  el.className = "dslide-caption";
  el.textContent = text;
  return el;
}

function nextDiaporamaSlide() {
  if (!diaporamaMedia.length) return;
  const generation = diaporamaGeneration;
  const settings = diaporamaSettings;
  const seconds = settings.seconds || 8;
  const transitions = (settings.transitions && settings.transitions.length) ? settings.transitions : ["fade"];
  const item = takeDiaporamaItem();
  const slide = document.createElement("div");
  slide.className = "dslide";
  let duration = (item.display_seconds || seconds) * 1000;
  let video = null;

  if (item.media_type === "records") {
    slide.classList.add("dslide-single", "dslide-records", "fx-fade");
    const box = document.createElement("div");
    box.className = "dslide-records-box";
    const h = document.createElement("h2");
    h.textContent = "🏆 " + (item.board.title || "Los melhors del jorn") + " — " + item.board.label;
    box.appendChild(h);
    const ol = document.createElement("ol");
    item.board.rows.forEach((r) => {
      const li = document.createElement("li");
      li.innerHTML = "<span></span><strong></strong><em></em>";
      li.children[0].textContent = r.rank;
      li.children[1].textContent = r.initials;
      li.children[2].textContent = r.score_text;
      ol.appendChild(li);
    });
    box.appendChild(ol);
    slide.appendChild(box);
  } else if (item.media_type === "partners") {
    slide.classList.add("dslide-single", "dslide-records", "dslide-partners", "fx-fade");
    const box = document.createElement("div");
    box.className = "dslide-partners-box";
    const h = document.createElement("h2");
    h.textContent = "Mercé a nòstres partenaris !";
    box.appendChild(h);
    const grid = document.createElement("div");
    grid.className = "dslide-partners-grid";
    item.partners.forEach((p) => {
      const card = document.createElement("div");
      card.className = "dslide-partner";
      const logo = document.createElement("div");
      logo.className = "dslide-partner-logo";
      if (p.logo) { const im = document.createElement("img"); im.src = p.logo; im.alt = ""; logo.appendChild(im); }
      else logo.textContent = p.picto;
      const name = document.createElement("strong");
      name.textContent = p.label;
      const addr = document.createElement("small");
      addr.textContent = p.address || "";
      card.append(logo, name, addr);
      grid.appendChild(card);
    });
    box.appendChild(grid);
    const sub = document.createElement("p");
    sub.textContent = "Los trobaràs sus la carta d'« Ont es ? »";
    box.appendChild(sub);
    slide.appendChild(box);
  } else if (item.media_type === "video") {
    slide.classList.add("dslide-single", "fx-fade");
    video = document.createElement("video");
    video.muted = !settings.video_sound;   // v1.7 : Configuracion > Son
    video.playsInline = true;
    video.src = mediaUrl(item);
    slide.appendChild(video);
  } else if (item.fullscreen) {
    // Affiche : seule, entiere, sans effet ni recadrage, plus longtemps.
    slide.classList.add("dslide-single", "dslide-poster", "fx-fade");
    const img = document.createElement("img");
    img.src = mediaUrl(item);
    slide.appendChild(img);
    duration = (item.display_seconds || Math.max(15, seconds)) * 1000;
  } else {
    let fx = transitions[Math.floor(Math.random() * transitions.length)];
    const extra = fx === "mosaic2" ? 1 : fx === "mosaic4" ? 3 : fx === "polaroid" ? 2 : 0;
    const others = extra ? takeMorePhotos(extra) : [];
    if (others === null) fx = transitions.find((t) => !t.startsWith("mosaic") && t !== "polaroid") || "fade";
    const group = [item].concat(others || []);
    if (fx === "mosaic2" || fx === "mosaic4" || fx === "polaroid") {
      slide.classList.add(fx === "polaroid" ? "dslide-polaroid" : "dslide-mosaic", fx === "mosaic4" ? "mosaic-4" : "mosaic-2");
      group.forEach((photo, i) => {
        const tile = document.createElement("figure");
        tile.style.animationDelay = (i * 0.35) + "s";
        const img = document.createElement("img");
        img.src = mediaUrl(photo);
        tile.appendChild(img);
        if (photo.caption) tile.appendChild(captionNode(photo.caption));
        slide.appendChild(tile);
      });
      duration = Math.round(duration * (fx === "mosaic4" ? 1.6 : 1.3));
    } else {
      slide.classList.add("dslide-single", "fx-" + fx);
      slide.style.setProperty("--dslide-duration", (duration / 1000 + 1) + "s");
      const img = document.createElement("img");
      img.src = mediaUrl(item);
      slide.appendChild(img);
    }
  }
  if (item.caption && !slide.classList.contains("dslide-mosaic") && !slide.classList.contains("dslide-polaroid")) {
    slide.appendChild(captionNode(item.caption));
  }

  // Sur une affiche, le bandeau se reduit dans un coin pour ne pas la cacher.
  $("diaporama-banner").classList.toggle("is-compact", slide.classList.contains("dslide-poster"));

  const stage = $("diaporama-stage");
  const previous = Array.from(stage.children);
  stage.appendChild(slide);
  setTimeout(() => previous.forEach((el) => {
    el.querySelectorAll("video").forEach((v) => { v.onended = null; v.pause(); });
    el.remove();
  }), 1200);

  const advance = () => {
    if (generation !== diaporamaGeneration) return;
    nextDiaporamaSlide();
  };
  if (video) {
    video.onended = advance;
    video.play().catch(() => {
      // autoplay bloque : on passe au media suivant apres la duree prevue.
      if (generation !== diaporamaGeneration) return;
      diaporamaTimer = setTimeout(advance, duration);
    });
  } else {
    diaporamaTimer = setTimeout(advance, duration);
  }
}

// --- Descobèrta d'objèctes ---------------------------------------------------

let descobertaAudioFile = null;

function showDescoberta(obj) {
  stopDiaporama();
  showOnly("descoberta");

  $("object-name-oc").textContent = obj.name_oc;
  $("object-name-fr").textContent = obj.name_fr;
  const category = $("object-category");
  category.textContent = obj.category || "";
  category.classList.toggle("hidden", !obj.category);
  fitText($("object-name-oc"), 34);
  fitText($("object-name-fr"), 18);

  const img = $("object-image");
  const frame = img.closest(".desc-frame");
  if (obj.image_filename) {
    img.src = "/media/objects/images/" + encodeURIComponent(obj.image_filename);
    img.style.display = "";
    frame.classList.add("has-image");
  } else {
    img.removeAttribute("src");
    img.style.display = "none";
    frame.classList.remove("has-image");
  }

  // Le bouton « Escota » n'apparait que si une prononciation existe.
  const audioBtn = $("object-audio-btn");
  descobertaAudioFile = obj.audio_filename || null;
  audioBtn.classList.toggle("hidden", !descobertaAudioFile);
  if (descobertaAudioFile) playObjectAudio(descobertaAudioFile);
}

// --- Menu "Tria un jòc" ----------------------------------------------------

const ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"];

function tileNumber(index) {
  if (TEMPLATE === "nuech") return ROMAN[index] || String(index + 1);
  if (TEMPLATE === "senhal") return String(index + 1).padStart(2, "0");
  return "";
}

// v1.1 : icones des tuiles rendues une seule fois par le serveur (template
// #tile-icons dans kiosk.html) et clonees ici.
function tileIcon(activityId) {
  const tpl = $("tile-icons");
  const source = tpl.content.querySelector('[data-icon="' + activityId + '"]') ||
    tpl.content.querySelector('[data-icon="_fallback"]');
  return source ? source.firstElementChild.cloneNode(true) : document.createElement("span");
}

function buildTile(className, number, iconNode, labelOc, labelFr) {
  const tile = document.createElement("div");
  tile.className = className;
  const num = document.createElement("span");
  num.className = "tile-num";
  num.textContent = number;
  const icon = document.createElement("span");
  icon.className = "tile-icon";
  icon.appendChild(iconNode);
  const text = document.createElement("span");
  text.className = "tile-text";
  const oc = document.createElement("span");
  oc.className = "tile-label-oc";
  oc.textContent = labelOc;
  const fr = document.createElement("span");
  fr.className = "tile-label-fr";
  fr.textContent = labelFr;
  text.append(oc, fr);
  tile.append(num, icon, text);
  return tile;
}

function setNotice(el, text) {
  el.textContent = text || "";
  el.classList.toggle("hidden", !text);
}

function showMenu(payload) {
  stopDiaporama();
  showOnly("menu");

  const tiles = $("menu-tiles");
  tiles.innerHTML = "";
  tiles.style.setProperty("--tile-count", payload.activities.length);
  tiles.classList.remove("is-dense");
  payload.activities.forEach((activity, index) => {
    const selected = index === payload.selected_index;
    const tile = buildTile(
      "tile tile-" + activity.id + (selected ? " selected" : ""),
      tileNumber(index), tileIcon(activity.icon || activity.id), activity.label_oc, activity.label_fr
    );
    // v1.8 : jeu epingle -- jaquette a la place de l'icone
    if (activity.cover) {
      const img = document.createElement("img");
      img.src = activity.cover;
      img.alt = "";
      img.className = "tile-cover";
      const icon = tile.querySelector(".tile-icon");
      icon.innerHTML = "";
      icon.appendChild(img);
      icon.classList.add("has-cover");
    }
    if (activity.kind) tile.classList.add("tile-arcade");
    if (activity.featured) {
      // v1.92 : jeu mis en avant par l'evenement en cours
      tile.classList.add("tile-featured");
      const pill = document.createElement("span");
      pill.className = "tile-concors";
      pill.textContent = "🏆 Concors !";
      tile.appendChild(pill);
    }
    tiles.appendChild(tile);
  });
  tiles.querySelectorAll(".tile-label-oc").forEach((el) => fitText(el, 16));

  setNotice($("menu-notice"), payload.notice);

  // v0.8 : icones-slots de navigation virtuels juste apres la derniere tuile
  // (MENU_EXTRA_ICONS cote serveur) : "Cadre fotó" puis Admin. v1.5 : chacune
  // peut etre masquee (Configuracion > Jòcs e interfàcia) -- payload.extras.
  const extras = payload.extras || ["diaporama", "admin"];
  [["records", "menu-records-icon"], ["diaporama", "menu-diaporama-icon"], ["admin", "menu-admin-icon"]].forEach(([name, id]) => {
    const pos = extras.indexOf(name);
    $(id).classList.toggle("hidden", pos === -1);
    $(id).classList.toggle("selected", pos !== -1 && payload.selected_index === payload.activities.length + pos);
  });

  // v1.5 : options d'affichage du menu.
  const ui = payload.ui || {};
  const forced = ui.columns && ui.columns !== "auto" ? parseInt(ui.columns, 10) : 0;
  tiles.style.gridTemplateColumns = forced ? `repeat(${forced}, minmax(0, 1fr))` : "";
  tiles.classList.toggle("no-numbers", ui.show_numbers === false);
  // v1.98 : tuiles trop basses pour leur texte (8 jeux et plus) -> icone a gauche.
  const cramped = Array.from(tiles.children).some((tile) => tile.scrollHeight > tile.clientHeight + 1);
  if (cramped) {
    tiles.classList.add("is-dense");
    tiles.querySelectorAll(".tile-label-oc").forEach((el) => fitText(el, 14));
  }
  const banner = document.querySelector("#screen-menu .nfc-banner");
  if (banner) banner.classList.toggle("hidden", ui.show_pose_banner === false);
  requestAnimationFrame(reportMenuColumns);
}

// v1.5 : nombre de colonnes reellement affichees -> serveur, pour que haut /
// bas changent de rangee dans le menu (game_controller._move_menu_row).
let reportedMenuColumns = null;
function reportMenuColumns() {
  const list = Array.from(document.querySelectorAll("#menu-tiles > .tile"));
  if (!list.length || !window.maletaSocket) return;
  const top = list[0].offsetTop;
  const columns = list.filter((tile) => Math.abs(tile.offsetTop - top) < 4).length;
  if (columns && columns !== reportedMenuColumns) {
    reportedMenuColumns = columns;
    window.maletaSocket.emit("menu_layout", { columns });
  }
}
window.addEventListener("resize", () => { reportedMenuColumns = null; requestAnimationFrame(reportMenuColumns); });

// --- Tròba l'objècte --------------------------------------------------------

let lastTrobaAudioKey = null; // v0.83 : evite de rejouer le son a chaque re-render

function showTroba(payload) {
  stopDiaporama();
  showOnly("troba");

  $("troba-progress").textContent = (payload.index + 1) + " / " + payload.total;
  renderSteps($("troba-steps"), payload.index, payload.total);
  $("troba-score").textContent = "Punts : " + payload.score;
  $("troba-word-oc").textContent = payload.word_oc;

  const feedbackEl = $("troba-feedback");
  if (payload.feedback === "correct") setFeedback(feedbackEl, "Bravo !", "correct");
  else if (payload.feedback === "wrong") setFeedback(feedbackEl, "Ensaja tornarmai !", "wrong");
  else if (payload.feedback === "timeout") setFeedback(feedbackEl, "Temps acabat !", "wrong");
  else if (payload.feedback === "skipped") setFeedback(feedbackEl, "Passat !", "wrong");
  else setFeedback(feedbackEl, "", "");

  // v0.6 : revele l'image de l'objet uniquement pendant le retour visuel
  // (le serveur ne l'envoie que dans ce cas, voir game_controller.py).
  const revealCircle = $("troba-reveal-circle");
  const revealImage = $("troba-reveal-image");
  if (payload.feedback && payload.image_filename) {
    revealImage.src = "/media/objects/images/" + encodeURIComponent(payload.image_filename);
    revealCircle.classList.remove("hidden");
  } else {
    revealImage.removeAttribute("src");
    revealCircle.classList.add("hidden");
  }
  fitText($("troba-word-oc"), 28);

  // v0.83 : joue la prononciation de l'objet des qu'il est trouve -- une
  // seule fois par reponse (le serveur repousse l'etat courant a chaque
  // connexion/reconnexion websocket).
  if (payload.feedback === "correct" && payload.audio_filename) {
    const audioKey = payload.index + ":" + payload.feedback;
    if (lastTrobaAudioKey !== audioKey) {
      lastTrobaAudioKey = audioKey;
      playObjectAudio(payload.audio_filename);
    }
  } else if (!payload.feedback) {
    lastTrobaAudioKey = null;
  }

  // v1.8 : reglages de Configuracion > Jòcs > Tròba
  const hintEl = $("troba-hint");
  hintEl.textContent = payload.hint ? "Indici : " + payload.hint + "…" : "";
  hintEl.classList.toggle("hidden", !payload.hint);
  const skipHint = $("troba-skip-hint");
  if (skipHint) skipHint.classList.toggle("hidden", payload.skip_enabled === false);
  const unlimited = !payload.seconds_per_word;
  $("troba-timer-row").classList.toggle("hidden", unlimited);

  if (!payload.feedback && !unlimited) {
    startTimer("troba", "troba-timer-bar", "troba", payload.seconds_per_word * 1000, payload.time_left);
  } else {
    stopTimer("troba", "troba-timer-bar");
  }
}

function showTrobaFin(payload) {
  stopDiaporama();
  stopTimer("troba");
  showOnly("trobaFin");
  setFin(screens.trobaFin, $("troba-fin-score"), $("troba-fin-total"),
    String(payload.score), totalLabel(payload.total),
    starsForRatio(payload.total ? payload.score / payload.total : 0));
}

// --- Ven de l'occitan ? (ex-« Vertadièr o Occitan », v0.2) ------------------
//
// Reponse a la manette (vertadier_yes = « Vertadièr », vertadier_no = « Fals ») : le
// mot francais est affiche, le serveur revele feedback + explication une fois
// qu'une reponse a ete donnee (ou le temps ecoule).

function showVertadier(payload) {
  stopDiaporama();
  showOnly("vertadier");

  $("vertadier-progress").textContent = (payload.index + 1) + " / " + payload.total;
  renderSteps($("vertadier-steps"), payload.index, payload.total);
  $("vertadier-score").textContent = "Punts : " + payload.score;
  $("vertadier-word-fr").textContent = payload.word_fr || "";
  fitText($("vertadier-word-fr"), 24);

  const feedbackEl = $("vertadier-feedback");
  const explanationEl = $("vertadier-explanation");
  if (payload.feedback === "correct") setFeedback(feedbackEl, "Bravo !", "correct");
  else if (payload.feedback === "wrong") setFeedback(feedbackEl, "Fals !", "wrong");
  else if (payload.feedback === "timeout") setFeedback(feedbackEl, "Temps acabat !", "wrong");
  else setFeedback(feedbackEl, "", "");

  const answerTrue = $("vertadier-answer-true");
  const answerFalse = $("vertadier-answer-false");
  if (payload.feedback && "is_occitan" in payload) {
    explanationEl.textContent =
      (payload.is_occitan ? "Vertadièr — " : "Fals — ") + (payload.explanation || "");
    setAnswerState(answerTrue, payload.is_occitan ? "right" : "dim");
    setAnswerState(answerFalse, payload.is_occitan ? "dim" : "right");
  } else {
    explanationEl.textContent = "";
    setAnswerState(answerTrue, "");
    setAnswerState(answerFalse, "");
  }
  fitText(explanationEl, 14);

  if (!payload.feedback) {
    startTimer("vertadier", "vertadier-timer-bar", "vertadier", payload.seconds_per_word * 1000, payload.time_left);
  } else {
    stopTimer("vertadier", "vertadier-timer-bar");
  }
}

function showVertadierFin(payload) {
  stopDiaporama();
  stopTimer("vertadier");
  showOnly("vertadierFin");
  setFin(screens.vertadierFin, $("vertadier-fin-score"), $("vertadier-fin-total"),
    String(payload.score), totalLabel(payload.total),
    starsForRatio(payload.total ? payload.score / payload.total : 0));
}

// --- Duèl Occitan (v0.7, jeu a 2 joueurs) ----------------------------------
//
// Deux reponses independantes (answered_p1/answered_p2) et deux scores. Tant
// que feedback est absent, les blocs A/B restent neutres : le serveur ne
// revele jamais la bonne reponse avant que les deux joueurs aient repondu.

function showDuel(payload) {
  stopDiaporama();
  showOnly("duel");

  $("duel-progress").textContent = (payload.index + 1) + " / " + payload.total;
  renderSteps($("duel-steps"), payload.index, payload.total);
  $("duel-score-p1").textContent = payload.score_p1;
  $("duel-score-p2").textContent = payload.score_p2;
  $("duel-question").textContent = payload.question_fr || "";
  fitText($("duel-question"), 18);

  const choiceA = $("duel-choice-a");
  const choiceB = $("duel-choice-b");
  $("duel-choice-a-label").textContent = payload.choice_a;
  $("duel-choice-b-label").textContent = payload.choice_b;

  const feedbackEl = $("duel-feedback");
  const explanationEl = $("duel-explanation");
  const revealed = payload.feedback === "revealed";

  if (revealed) {
    setFeedback(feedbackEl, "Responsa revelada !", "correct");
    explanationEl.textContent = payload.explanation || "";
    setAnswerState(choiceA, payload.correct_choice === "a" ? "right" : "dim");
    setAnswerState(choiceB, payload.correct_choice === "b" ? "right" : "dim");
  } else {
    setFeedback(feedbackEl, "", "");
    explanationEl.textContent = "";
    setAnswerState(choiceA, "");
    setAnswerState(choiceB, "");
  }
  fitText($("duel-choice-a-label"), 16);
  fitText($("duel-choice-b-label"), 16);
  fitText(explanationEl, 14);

  updateDuelPlayerStatus("p1", payload.answered_p1, revealed, payload.correct_choice);
  updateDuelPlayerStatus("p2", payload.answered_p2, revealed, payload.correct_choice);

  if (!payload.feedback) {
    startTimer("duel", "duel-timer-bar", "duel", payload.seconds_per_question * 1000, payload.time_left);
  } else {
    stopTimer("duel", "duel-timer-bar");
  }
}

function updateDuelPlayerStatus(player, answered, revealed, correctChoice) {
  const statusEl = $("duel-player-" + player + "-status");
  const rowEl = $("duel-player-" + player);
  const base = "duel-player duel-player-" + player.slice(1);
  if (revealed) {
    if (answered === null) {
      statusEl.textContent = "Cap de responsa";
      rowEl.className = base + " duel-player-wrong";
    } else if (answered === correctChoice) {
      statusEl.textContent = "Bravo ! (" + (answered === "a" ? "1" : "2") + ")"; // v1.61 : reponses 1 / 2
      rowEl.className = base + " duel-player-correct";
    } else {
      statusEl.textContent = "Fals (" + (answered === "a" ? "1" : "2") + ")";
      rowEl.className = base + " duel-player-wrong";
    }
  } else if (answered !== null) {
    statusEl.textContent = "A respondut !";
    rowEl.className = base + " duel-player-answered";
  } else {
    statusEl.textContent = "…";
    rowEl.className = base;
  }
}

function showDuelFin(payload) {
  stopDiaporama();
  stopTimer("duel");
  showOnly("duelFin");

  const winnerEl = $("duel-fin-winner");
  if (payload.winner === "tie") {
    winnerEl.textContent = "Egalitat !";
  } else if (payload.winner === "p1") {
    winnerEl.textContent = "Jogador 1 ganha !";
  } else {
    winnerEl.textContent = "Jogador 2 ganha !";
  }
  $("duel-fin-scores").textContent =
    "Jogador 1 : " + payload.score_p1 + " / " + payload.total +
    "  —  Jogador 2 : " + payload.score_p2 + " / " + payload.total;
  const best = Math.max(payload.score_p1, payload.score_p2);
  setFin(screens.duelFin, $("duel-fin-score"), $("duel-fin-total"),
    payload.score_p1 + " – " + payload.score_p2, totalLabel(payload.total),
    starsForRatio(payload.total ? best / payload.total : 0));
}

// --- Memòria (v0.72, jeu 100% ecran/manette) --------------------------------
//
// v0.9 : ecran de choix de la taille de partie ("Quantas cartas ?"). Une
// option non jouable (pas assez de contenu) est grisee mais reste affichee --
// tenter de la valider affiche un message (payload.notice).
function showMemoriaChoice(payload) {
  stopDiaporama();
  showOnly("memoriaChoice");

  $("memoria-choice-eyebrow").textContent = payload.eyebrow || payload.activity_label_oc || "Memòria";
  $("memoria-choice-title").textContent = payload.title || "Quantas cartas ?";

  const tiles = $("memoria-choice-tiles");
  tiles.innerHTML = "";
  tiles.style.setProperty("--tile-count", Math.min(payload.options.length, 4));
  tiles.classList.toggle("tiles-choice-many", payload.options.length > 4);
  payload.options.forEach((option, index) => {
    const selected = index === payload.selected_index;
    const icon = option.icon || "memoria";
    let className = "tile tile-choice tile-" + icon + (selected ? " selected" : "");
    if (!option.available) className += " unavailable";
    const tile = buildTile(
      className, tileNumber(index), tileIcon(icon),
      option.label || (option.pairs + " parelhs"),
      (option.sub || (option.cards + " cartas")) + (option.available ? "" : " — pas pro de contengut")
    );
    if (option.color) tile.style.setProperty("--theme-color", option.color);
    if ((option.label || "").length > 12) tile.classList.add("tile-long");
    tiles.appendChild(tile);
  });
  // v1.8 : un nom de theme long (« Totes los objèctes ») tient dans sa tuile
  tiles.querySelectorAll(".tile-label-oc").forEach((el) => fitText(el, 18));
  selected_tile_scroll(tiles);

  setNotice($("memoria-choice-notice"), payload.notice);
}

// Grille de cartes construite dynamiquement, sur un nombre de colonnes FIXE
// (config.MEMORIA_GRID_COLUMNS, transmis par kiosk.html) pour que la
// navigation haut/bas cote serveur corresponde a un vrai deplacement de
// rangee. Une carte face cachee n'a AUCUN contenu cote client (le serveur ne
// l'envoie qu'une fois retournee ou trouvee) : elle affiche le dos du modele
// actif (template #memoria-card-back-tpl).

const MEMORIA_LANG_LABELS = TEMPLATE === "nuech"
  ? { fr: "francés", oc: "occitan" }
  : { fr: "FR", oc: "OC" };

function memoriaCheckIcon() {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("class", "icon memoria-card-check");
  const path = document.createElementNS(ns, "path");
  path.setAttribute("d", "M4 12.5l5 5L20 6.5");
  path.setAttribute("fill", "none");
  path.setAttribute("stroke", "currentColor");
  path.setAttribute("stroke-width", "2.6");
  path.setAttribute("stroke-linecap", "round");
  path.setAttribute("stroke-linejoin", "round");
  svg.appendChild(path);
  return svg;
}

function selected_tile_scroll(tiles) {
  const el = tiles.querySelector(".tile.selected");
  if (el && el.scrollIntoView) el.scrollIntoView({ block: "nearest" });
  return !!el;
}

// v1.8 : chrono de la Memòria -- le serveur envoie les secondes ecoulees,
// le kiosque fait avancer l'affichage entre deux etats.
let memoriaClock = null;
function formatClock(seconds) {
  const s = Math.max(0, Math.floor(seconds));
  return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");
}
function setMemoriaClock(elapsed, running) {
  if (memoriaClock) { clearInterval(memoriaClock.id); memoriaClock = null; }
  const el = $("memoria-time");
  if (elapsed === null || elapsed === undefined) { el.textContent = "0:00"; return; }
  const origin = performance.now() - elapsed * 1000;
  const tick = () => { el.textContent = formatClock((performance.now() - origin) / 1000); };
  tick();
  if (running) memoriaClock = { id: setInterval(tick, 500) };
}

let lastStreakKey = null;
function showMemoria(payload) {
  stopDiaporama();
  showOnly("memoria");
  setMemoriaClock(payload.elapsed, payload.elapsed !== null && payload.elapsed !== undefined);
  $("memoria-bonus").textContent = payload.bonus ? "+" + payload.bonus : "0";
  const streakEl = $("memoria-streak");
  if (payload.last_bonus) {
    const key = payload.matched_pairs + ":" + payload.last_bonus;
    streakEl.textContent = "Seria de " + payload.streak + " ! +" + payload.last_bonus;
    if (lastStreakKey !== key) {
      lastStreakKey = key;
      streakEl.classList.remove("hidden", "pop");
      void streakEl.offsetWidth; // relance l'animation
      streakEl.classList.add("pop");
    }
  } else if (!payload.feedback) {
    streakEl.classList.add("hidden");
  }

  // v0.8 : titre = libelle de la variante en cours ("Memòria" ou "Memòria vilatge").
  $("memoria-eyebrow").textContent = payload.activity_label_oc || "Memòria";
  $("memoria-progress").textContent = payload.matched_pairs + " / " + payload.total_pairs;
  $("memoria-attempts").textContent = payload.attempts;

  const feedbackEl = $("memoria-feedback");
  if (payload.feedback === "match") {
    feedbackEl.textContent = "Parelh trobat !";
    feedbackEl.className = "mem-feedback feedback-correct";
  } else {
    // "mismatch" ne merite pas de message d'echec : retrouver deux cartes qui
    // ne vont pas ensemble fait partie normale du jeu de memoire.
    feedbackEl.textContent = "";
    feedbackEl.className = "mem-feedback";
  }

  const grid = $("memoria-grid");
  grid.innerHTML = "";
  const columns = Number(getComputedStyle(grid).getPropertyValue("--mem-cols")) || 6;
  const rows = Math.ceil(payload.cards.length / columns);
  grid.style.setProperty("--mem-rows", rows);
  grid.classList.toggle("memoria-grid-tall", rows > 2);
  const backTpl = $("memoria-card-back-tpl");

  payload.cards.forEach((card, index) => {
    const cell = document.createElement("div");
    let className = "memoria-card";
    if (card.matched) className += " matched";
    else if (card.flipped) className += " flipped";
    if (index === payload.cursor) className += " selected";
    cell.className = className;

    if (card.kind === "fr" || card.kind === "oc") {
      // v0.8 : chaque carte montre un mot FRANCAIS ou OCCITAN, avec un petit
      // badge de langue. v1.03 : texte insere via textContent (un mot saisi
      // dans l'admin contenant "<" ou "&" cassait l'affichage).
      const face = document.createElement("div");
      face.className = "memoria-card-face memoria-card-front memoria-card-word memoria-card-word-" + card.kind;
      if (card.matched) {
        face.appendChild(memoriaCheckIcon());
      } else {
        const lang = document.createElement("span");
        lang.className = "memoria-card-lang";
        lang.textContent = MEMORIA_LANG_LABELS[card.kind];
        face.appendChild(lang);
      }
      const text = document.createElement("span");
      text.className = "memoria-card-text";
      text.textContent = card.text;
      face.appendChild(text);
      cell.appendChild(face);
    } else {
      cell.appendChild(backTpl.content.firstElementChild.cloneNode(true));
    }
    grid.appendChild(cell);
  });
  grid.querySelectorAll(".memoria-card-text").forEach((el) => fitText(el, 11));
}

function showMemoriaFin(payload) {
  stopDiaporama();
  showOnly("memoriaFin");
  screens.memoriaFin.querySelector(".fin-eyebrow span").textContent = payload.activity_label_oc || "Memòria";
  setMemoriaClock(null, false);
  const r = payload.result;
  $("memoria-fin-score").textContent =
    payload.total_pairs + " parelhs trobats en " + payload.attempts + " ensages, "
    + formatClock(payload.seconds || 0);
  // Etoiles (modele Mercat) : moins il a fallu d'essais par paire, mieux c'est.
  const perPair = payload.total_pairs ? payload.attempts / payload.total_pairs : 99;
  const stars = perPair <= 1.5 ? 3 : perPair <= 2.5 ? 2 : 1;
  if (r) {
    // v1.8 : score total, avec le detail du calcul
    let calc = r.base + " − " + r.penalty_attempts + " (ensages en mai) − " + r.penalty_time + " (temps)";
    if (r.bonus) calc += " + " + r.bonus + " (serias)";
    if (r.multiplier > 1) calc = "(" + calc + ") × " + r.multiplier;
    $("memoria-fin-calc").textContent = calc + " = " + r.score;
    setFin(screens.memoriaFin, $("memoria-fin-attempts"), $("memoria-fin-total"), String(r.score), "punts", stars);
  } else {
    $("memoria-fin-calc").textContent = "";
    setFin(screens.memoriaFin, $("memoria-fin-attempts"), $("memoria-fin-total"),
      String(payload.attempts), "ensages", stars);
  }
}

// --- v1.8 : recòrds -----------------------------------------------------------

function showInitials(payload) {
  stopDiaporama();
  typedInitials = payload.letters.filter((l) => l).join("");
  showOnly("initials");
  $("initials-eyebrow").textContent = payload.board_label + " · " + payload.score_text;
  const who = payload.player ? "Jogador " + payload.player.slice(1) + ", ganhaire ! " : "";
  const rank = payload.day_rank === 1 ? "Siás 1èr uèi" : "Siás " + payload.day_rank + "en uèi";
  $("initials-sub").textContent = who + rank + (payload.all_rank === 1 ? ", e 1èr de totjorn !" : ".")
    + " Escriu tas inicialas (fins a 4) :";
  const boxes = $("initials-boxes");
  boxes.innerHTML = "";
  payload.letters.forEach((letter, index) => {
    const box = document.createElement("div");
    box.className = "initial-box" + (index === payload.pos ? " selected" : "") + (letter ? "" : " empty");
    box.innerHTML = '<span class="initial-arrow up">▲</span><span class="initial-letter"></span><span class="initial-arrow down">▼</span>';
    box.querySelector(".initial-letter").textContent = letter || "·";
    boxes.appendChild(box);
  });
}

function showRecords(payload) {
  stopDiaporama();
  showOnly("records");
  const board = payload.boards[payload.index] || { label: "" };
  $("records-title").textContent = board.label;
  const tabs = $("records-tabs");
  tabs.innerHTML = "";
  payload.boards.forEach((b, i) => {
    const t = document.createElement("span");
    t.className = "rec-tab" + (i === payload.index ? " selected" : "");
    t.textContent = b.label;
    tabs.appendChild(t);
  });
  const dayTitle = document.querySelector("#records-day-box h2");
  if (dayTitle) dayTitle.textContent = payload.first_label || "Uèi";  // v1.92 : nom de l'evenement
  [["day", "records-day"], ["all", "records-all"]].forEach(([scope, id]) => {
    const list = $(id);
    list.innerHTML = "";
    const rows = payload[scope] || [];
    if (!rows.length) {
      const li = document.createElement("li");
      li.className = "rec-empty";
      li.textContent = "Encara degun : a tu de jogar !";
      list.appendChild(li);
    }
    rows.forEach((r) => {
      const li = document.createElement("li");
      li.className = r.id === payload.highlight ? "is-new" : "";
      li.innerHTML = '<span class="rec-rank"></span><span class="rec-name"></span><span class="rec-score"></span><span class="rec-time"></span>';
      li.querySelector(".rec-rank").textContent = r.rank;
      li.querySelector(".rec-name").textContent = r.initials;
      li.querySelector(".rec-score").textContent = r.score_text;
      li.querySelector(".rec-time").textContent = r.time_text;
      list.appendChild(li);
    });
  });
}

// --- Quiz Calandreta (v0.8) -------------------------------------------------
//
// Meme structure que « Ven de l'occitan ? », generalisee a 3 reponses (A/B/C).

function showQuiz(payload) {
  stopDiaporama();
  showOnly("quiz");

  $("quiz-progress").textContent = (payload.index + 1) + " / " + payload.total;
  renderSteps($("quiz-steps"), payload.index, payload.total);
  $("quiz-score").textContent = "Punts : " + payload.score;
  $("quiz-question").textContent = payload.question_fr || "";
  fitText($("quiz-question"), 18);

  const choices = { a: $("quiz-choice-a"), b: $("quiz-choice-b"), c: $("quiz-choice-c") };
  $("quiz-choice-a-label").textContent = payload.choice_a;
  $("quiz-choice-b-label").textContent = payload.choice_b;
  $("quiz-choice-c-label").textContent = payload.choice_c;

  const feedbackEl = $("quiz-feedback");
  const explanationEl = $("quiz-explanation");
  if (payload.feedback === "correct") setFeedback(feedbackEl, "Bravo !", "correct");
  else if (payload.feedback === "wrong") setFeedback(feedbackEl, "Fals !", "wrong");
  else if (payload.feedback === "timeout") setFeedback(feedbackEl, "Temps acabat !", "wrong");
  else setFeedback(feedbackEl, "", "");

  if (payload.feedback && payload.correct_choice) {
    explanationEl.textContent = payload.explanation || "";
    Object.entries(choices).forEach(([key, el]) => {
      setAnswerState(el, key === payload.correct_choice ? "right" : "dim");
    });
  } else {
    explanationEl.textContent = "";
    Object.values(choices).forEach((el) => setAnswerState(el, ""));
  }
  ["a", "b", "c"].forEach((k) => fitText($("quiz-choice-" + k + "-label"), 15));
  fitText(explanationEl, 14);

  if (!payload.feedback) {
    startTimer("quiz", "quiz-timer-bar", "quiz", payload.seconds_per_question * 1000, payload.time_left);
  } else {
    stopTimer("quiz", "quiz-timer-bar");
  }
}

function showQuizFin(payload) {
  stopDiaporama();
  stopTimer("quiz");
  showOnly("quizFin");
  setFin(screens.quizFin, $("quiz-fin-score"), $("quiz-fin-total"),
    String(payload.score), totalLabel(payload.total),
    starsForRatio(payload.total ? payload.score / payload.total : 0));
}

// --- Decor du modele Nuèch : ciel etoile (positions fixes, tirees une fois) --

(function buildSky() {
  const sky = $("sky");
  if (!sky) return;
  let seed = 7;
  const rand = () => {
    seed = (seed * 9301 + 49297) % 233280;
    return seed / 233280;
  };
  for (let i = 0; i < 70; i++) {
    const star = document.createElement("i");
    star.style.left = (rand() * 100).toFixed(2) + "%";
    star.style.top = (rand() * 100).toFixed(2) + "%";
    star.style.opacity = (0.2 + rand() * 0.45).toFixed(2);
    if (rand() > 0.85) star.className = "twinkle";
    sky.appendChild(star);
  }
})();

// Bouton « Escota » de Descobèrta : rejoue la prononciation (souris/tactile).
$("object-audio-btn").addEventListener("click", () => {
  if (descobertaAudioFile) playObjectAudio(descobertaAudioFile);
});

// --- Rendu initial + raccourcis admin : volontairement AVANT la connexion
// websocket ci-dessous, et independants d'elle (14/09/2026). -----------------
//
// Bug corrige ce jour-la : ce bloc etait place APRES `const socket =
// io("/kiosk")`. Si la bibliotheque socket.io ne se chargeait pas (jusqu'ici
// servie depuis un CDN externe -- voir kiosk.html, desormais servie en local)
// `io` n'existait pas et cette ligne levait une erreur JS qui arretait
// l'execution du reste du fichier : ni le rendu de l'etat initial, ni le
// raccourci Ctrl+Alt+A, ni le clic sur l'icone Admin ne s'executaient jamais.
// L'ecran restait bloque sur le HTML brut envoye par le serveur (l'ecran
// "Pausa un objècte", seul ecran visible par defaut avant que le JS ne
// bascule sur le bon etat). En les mettant ici, ces trois choses fonctionnent
// meme si la connexion temps reel echoue -- seules les mises a jour EN DIRECT
// (un autre visiteur qui joue, par ex.) resteraient alors indisponibles,
// jamais l'ecran d'accueil ni l'acces admin.

// Etat initial fourni par le serveur au chargement de la page (evite un
// flash "accueil" avant la premiere connexion websocket).
// --- v1.3 : jeu cache en cours (Admin > Jòcs amagats) ----------------------
//
// Centre de jòcs : page a part (/jocs/), qui lit elle-meme la manette.
// aprene : etapes de verification affichees ici, puis le serveur envoie le
// navigateur de la borne sur aprene (managers/hidden_games.py). Echap annule.

const EXTERNE_STEPS = [
  ["internet", "Connexion internet"],
  ["aprene", "aprene joignable"],
  ["login", "Connexion du compte compétition"],
];
let externeActive = false;

function showExterne(payload) {
  stopDiaporama();
  if (payload.kind === "jocs") {
    // v1.8 : jeu epingle au menu -> directement la partie
    window.location.href = payload.pinned && payload.rom_id ? "/jocs/joc/" + payload.rom_id : "/jocs/";
    return;
  }
  externeActive = true;
  showOnly("externe");
  $("externe-title").textContent = payload.title || "";
  const list = $("externe-steps");
  list.textContent = "";
  const current = EXTERNE_STEPS.findIndex(([key]) => key === payload.step);
  EXTERNE_STEPS.forEach(([key, label], index) => {
    const li = document.createElement("li");
    let mark = "⏳";
    if (payload.step === "playing" || index < current) mark = "✅";
    else if (index > current) { mark = "•"; li.className = "todo"; }
    else if (payload.error) mark = "❌";
    li.textContent = mark + " " + label + (index === current && !payload.error && payload.step !== "playing" ? "…" : "");
    list.appendChild(li);
  });
  // Message sous les etapes : l'erreur, ou -- une fois aprene ouvert -- ou
  // le trouver. Cet ecran n'est plus visible sur la borne elle-meme (son
  // navigateur est parti sur aprene) : on le voit depuis un autre appareil
  // (PC par le tunnel SSH...), qui n'affiche pas aprene.
  const info = $("externe-error");
  let text = "";
  if (payload.error) text = payload.error + " Retour au menu dans quelques secondes.";
  else if (payload.step === "playing") {
    text = "aprene est ouvert sur l'écran de la borne. Pour revenir à la Maleta : Échap deux fois sur la borne, " +
      "Échap ici, ou « Arrêter » dans l'admin (Jòcs amagats).";
  }
  info.textContent = text;
  info.classList.toggle("hidden", !text);
  $("externe-hint").textContent = payload.error ? "tornar al menú" : payload.step === "playing" ? "arrestar aprene" : "anullar";
}

window.addEventListener("keydown", (event) => {
  if (event.key !== "Escape" || !externeActive || event.repeat) return;
  event.preventDefault();
  event.stopImmediatePropagation();
  fetch("/externe/quitter", { method: "POST" });
}, true);

// v1.99 : Anar mai luènh -- sur le site / la demo, Entree (ou Espace) sur la
// fiche ouvre le lien (le navigateur ne l'accepte que pendant l'appui).
window.addEventListener("keydown", (event) => {
  if (event.key !== "Enter" && event.key !== " ") return;
  if (screens.anar.classList.contains("hidden") || $("anar-detail").classList.contains("hidden")) return;
  const link = $("anar-d-open");
  if (!link || link.classList.contains("hidden") || event.repeat || event.ctrlKey || event.altKey) return;
  event.preventDefault();
  event.stopImmediatePropagation();
  link.click();
}, true);

// v1.8 : saisie directe des initiales au clavier (lettres A-Z, Retour arriere)
let typedInitials = "";
window.addEventListener("keydown", (event) => {
  if (screens.initials.classList.contains("hidden") || event.ctrlKey || event.altKey || event.repeat) return;
  let next = null;
  if (/^[a-zA-Z]$/.test(event.key) && typedInitials.length < 4) next = typedInitials + event.key.toUpperCase();
  else if (event.key === "Backspace") next = typedInitials.slice(0, -1);
  if (next === null) return;
  event.preventDefault();
  event.stopImmediatePropagation();
  typedInitials = next;
  fetch("/records/letters", { method: "POST", headers: { "Content-Type": "application/json" },
                              body: JSON.stringify({ text: typedInitials }) });
}, true);

renderState(window.MALETA_INITIAL_STATE);

// Raccourci admin (Ctrl+Alt+A) : le kiosque tourne en Chromium --kiosk, sans
// barre d'adresse, ce raccourci reste disponible en secours (au cas ou la
// manette ne serait pas branchee) en plus de l'icone Admin du menu -- Fabien
// a demande de garder les deux (14/09/2026). Choisi plutot que Ctrl+Alt+Suppr,
// deja intercepte par Debian lui-meme (redemarrage de la machine) avant meme
// que le navigateur ne voie l'appui clavier.
window.addEventListener("keydown", (event) => {
  if (event.ctrlKey && event.altKey && event.key.toLowerCase() === "a") {
    window.location.href = "/admin";
  }
});

// Souris/tactile (facultatif) : l'icone Admin reste egalement cliquable
// directement, pour un futur ecran tactile ou une souris branchee en admin,
// sans devoir passer par la manette. v0.8 : meme principe pour la nouvelle
// icone "Cadre fotó" (ex-tuile) -- clic direct = bascule veille, sans passer
// par /dev/action pour rester coherent avec un futur clic tactile reel.
document.addEventListener("DOMContentLoaded", () => {
  const adminIcon = document.getElementById("menu-admin-icon");
  if (adminIcon) {
    adminIcon.addEventListener("click", () => {
      window.location.href = "/admin";
    });
  }
  const recordsIcon = document.getElementById("menu-records-icon");
  if (recordsIcon) {
    recordsIcon.addEventListener("click", () => fetch("/records/open", { method: "POST" }));
  }
  const diaporamaIcon = document.getElementById("menu-diaporama-icon");
  if (diaporamaIcon) {
    diaporamaIcon.addEventListener("click", () => {
      fetch("/diaporama", { method: "POST" });
    });
  }
});

// --- Clavier (v0.8) ---------------------------------------------------------
//
// Demande par Fabien : en plus de la manette, chaque action logique peut
// aussi etre declenchee par une touche de clavier assignee depuis
// Configuration > Manèta & clavièr (voir managers/settings_manager.py,
// get_gamepad_key_map()) -- LES DEUX COEXISTENT, jamais l'un ne remplace
// l'autre. Le mapping {touche: action} est fourni au chargement de page
// (voir kiosk.html, window.MALETA_KEY_MAP) ; reutilise la route existante
// /dev/action/<action> (deja utilisee par le panneau de dev et par le clic
// souris ci-dessus), pas besoin d'une nouvelle route serveur puisqu'elle
// est deja non protegee et appelle directement game_controller.on_action().
//
// Garde-fous : ignore un appui accompagne de Ctrl/Alt/Meta (pour ne jamais
// interferer avec le raccourci Ctrl+Alt+A ci-dessus, ni avec un raccourci
// navigateur/systeme quelconque) ; meme normalisation de la touche que cote
// admin (config.html) pour que les cles stockees correspondent bien.
//
// v0.81 : une meme touche peut desormais declencher PLUSIEURS actions (ex.
// la touche Entree peut a la fois valider un menu et repondre a un quiz) --
// window.MALETA_KEY_MAP associe donc chaque touche a une LISTE d'actions
// (voir managers/settings_manager.get_gamepad_key_map) ; on les envoie
// toutes, sans risque puisque GameController.on_action() ignore deja toute
// action non pertinente pour l'ecran affiche.
//
// v1.03 (revue de code) :
// - une touche MAINTENUE enfoncee se repete toute seule (~2 fois par seconde
//   apres un demi-seconde) : chaque repetition etait envoyee comme un nouvel
//   appui -- ex. Entree gardee enfoncee sur la tuile du Quiz ouvrait le jeu
//   puis validait la premiere reponse. Les repetitions sont ignorees.
// - les actions d'une meme touche partaient en parallele et pouvaient
//   arriver au serveur dans le desordre : elles sont envoyees une par une,
//   dans l'ordre.
// - une touche assignee n'a plus d'effet navigateur en plus (ex. Espace ou
//   Entree sur un bouton qui aurait le focus).
let keyQueue = Promise.resolve();
window.addEventListener("keydown", (event) => {
  if (event.ctrlKey || event.altKey || event.metaKey) return;
  const keyMap = window.MALETA_KEY_MAP || {};
  const key = event.key.length === 1 ? event.key.toLowerCase() : event.key;
  const actions = keyMap[key] || [];
  if (actions.length === 0) return;
  event.preventDefault();
  if (event.repeat) return;
  keyQueue = keyQueue.then(async () => {
    for (const action of actions) {
      try {
        await fetch("/dev/action/" + encodeURIComponent(action), { method: "POST" });
      } catch (err) {
        console.error("[kiosk] action clavier non envoyee :", action, err);
      }
    }
  });
});

// --- connexion websocket (mises a jour en direct) -------------------------
//
// Protegee par ce garde-fou : si `io` n'existe pas (bibliotheque absente ou
// non chargee, voir plus haut), on le signale dans la console au lieu de
// planter -- l'ecran reste utilisable (etat initial + admin, voir ci-dessus),
// seules les mises a jour temps reel manquent.
if (typeof io === "function") {
  const socket = io("/kiosk");
  window.maletaSocket = socket; // v1.5 : utilise par reportMenuColumns
  socket.on("connect", () => { reportedMenuColumns = null; });

  // v1.37 : apres une mise a jour (Admin > Mise a jour), l'appli redemarre
  // avec une nouvelle version : l'ecran se recharge pour en prendre le code.
  let serverVersion = null;
  socket.on("connect", () => {
    console.log("[kiosk] connecte au serveur");
    fetch("/version", { cache: "no-store" }).then((r) => r.json()).then((data) => {
      if (serverVersion && data.version !== serverVersion) window.location.reload();
      serverVersion = data.version;
    }).catch(() => {});
  });

  socket.on("state_changed", (payload) => {
    renderState(payload);
  });

  // Icone Admin du menu (voir showMenu ci-dessus / game_controller.py) :
  // evenement ponctuel, distinct de "state_changed", puisque selectionner
  // l'icone ne change aucun etat serveur -- seul le navigateur doit reagir.
  // v1.7 : casque USB branche / debranche (managers/sound_manager.py).
  let soundToastTimer = null;
  socket.on("sound_notice", (payload) => {
    const toast = document.getElementById("sound-toast");
    if (!toast || !payload || !payload.text) return;
    toast.textContent = payload.text;
    toast.classList.remove("hidden");
    clearTimeout(soundToastTimer);
    soundToastTimer = setTimeout(() => toast.classList.add("hidden"), 4000);
  });

  socket.on("escota_control", escotaControl);
  socket.on("golut_input", golutInput);
  // v1.92 : debut / fin d'un evenement qui change le theme de la borne
  socket.on("reload_page", () => window.location.reload());
  socket.on("open_admin", () => {
    window.location.href = "/admin";
  });
} else {
  console.error(
    "[kiosk] bibliotheque socket.io introuvable (static/js/socket.io.min.js) " +
    "-- l'ecran reste utilisable mais sans mises a jour en direct. " +
    "Voir README.md pour la reinstaller."
  );
}


// --- v1.8 : Escota occitan --------------------------------------------------------
// Liste : cartes (vignette, ou couleur + icone selon la rubrique), filtre par
// rubrique. Lecture : la borne pilote pause / -10 s / +10 s par l'evenement
// "escota_control" ; la fin de lecture est signalee au serveur (retour a la liste).
var escotaWatchdog = null;
var escotaItemId = null; // var : lu par renderState avant cette ligne (etat initial)

function escotaPost(what, data) {
  return fetch("/escota/" + what, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data || {}),
  }).catch(() => {});
}

function escotaFormat(seconds) {
  if (!isFinite(seconds) || seconds < 0) return "";
  seconds = Math.floor(seconds);
  return Math.floor(seconds / 60) + ":" + String(seconds % 60).padStart(2, "0");
}

function escotaCardVisual(item, big) {
  const box = document.createElement("span");
  box.className = "esc-visual" + (big ? " esc-visual-big" : "");
  box.style.setProperty("--esc-color", item.color || "#3f7fbf");
  if (item.thumb) {
    const img = document.createElement("img");
    img.src = item.thumb;
    img.alt = "";
    box.appendChild(img);
  } else {
    box.textContent = item.emoji || "🎵";
  }
  if (item.kind === "video") {
    const tag = document.createElement("span");
    tag.className = "esc-kind";
    tag.textContent = "▶ vidèo";
    box.appendChild(tag);
  }
  return box;
}

function showEscota(payload) {
  showOnly("escota");
  const chips = $("escota-chips");
  chips.innerHTML = "";
  (payload.rubrics || []).forEach((rubric, index) => {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "esc-chip" + (index === payload.rubric_index ? " selected" : "");
    chip.textContent = rubric.name;
    chip.addEventListener("click", () => escotaPost("rubric", { index }));
    chips.appendChild(chip);
  });
  const grid = $("escota-grid");
  grid.innerHTML = "";
  (payload.items || []).forEach((item, index) => {
    const card = document.createElement("button");
    card.type = "button";
    card.className = "esc-card" + (index === payload.selected_index ? " selected" : "");
    card.style.setProperty("--esc-color", item.color || "#3f7fbf");
    const title = document.createElement("span");
    title.className = "esc-card-title";
    title.textContent = item.title;
    const sub = document.createElement("span");
    sub.className = "esc-card-sub";
    sub.textContent = [item.rubric, item.duration_text].filter(Boolean).join(" · ");
    card.append(escotaCardVisual(item), title, sub);
    card.addEventListener("click", () => escotaPost("select", { index }));
    grid.appendChild(card);
  });
  const selected = grid.querySelector(".esc-card.selected");
  if (selected) selected.scrollIntoView({ block: "nearest" });
}

function escotaMediaElement() {
  return escotaItemId === null ? null : (!$("escota-video").classList.contains("hidden") ? $("escota-video") : $("escota-audio"));
}

function showEscotaPlay(payload) {
  showOnly("escotaPlay");
  const item = payload.playing;
  if (!item) return;
  $("escota-title").textContent = item.title;
  $("escota-sub").textContent = [item.rubric, item.kind === "video" ? "vidèo" : "son"].filter(Boolean).join(" · ");
  const lyrics = $("escota-lyrics");
  lyrics.textContent = item.lyrics || "";
  lyrics.classList.toggle("hidden", !item.lyrics);
  $("escota-lyrics-hint").classList.toggle("hidden", !item.lyrics);
  $("escota-play-main").classList.toggle("no-lyrics", !item.lyrics);
  $("escota-play-main").classList.toggle("is-video", item.kind === "video");
  $("escota-paused").classList.toggle("hidden", !payload.paused);
  if (escotaItemId !== item.id) {
    stopEscota();
    escotaItemId = item.id;
    const cover = $("escota-cover");
    cover.innerHTML = "";
    cover.appendChild(escotaCardVisual(item, true));
    const video = $("escota-video");
    const audio = $("escota-audio");
    const isVideo = item.kind === "video";
    video.classList.toggle("hidden", !isVideo);
    cover.classList.toggle("hidden", isVideo);
    const el = isVideo ? video : audio;
    el.src = item.url;
    el.currentTime = 0;
    el.onloadedmetadata = () => {
      $("escota-total").textContent = escotaFormat(el.duration);
      if (!item.duration && isFinite(el.duration)) escotaPost("duration", { id: item.id, seconds: el.duration });
    };
    el.ontimeupdate = () => {
      $("escota-time").textContent = escotaFormat(el.currentTime);
      $("escota-bar").style.width = el.duration ? (100 * el.currentTime / el.duration) + "%" : "0%";
    };
    el.onended = () => escotaPost("ended", { id: item.id });
    // v1.98 : fichier absent, illisible, ou rien au bout de 10 s : le serveur
    // revient a la liste avec un message (avant : lecteur bloque).
    const failed = () => { if (escotaItemId === item.id) escotaPost("failed", { id: item.id }); };
    el.onerror = failed;
    clearTimeout(escotaWatchdog);
    // Site : une connexion lente n'est pas un fichier illisible (onerror suffit),
    // et un telephone peut attendre un toucher avant de charger.
    if (!window.MALETA_WEB) escotaWatchdog = setTimeout(() => { if (el.readyState === 0) failed(); }, 10000);
    $("escota-time").textContent = "0:00";
    $("escota-total").textContent = item.duration_text || "";
    $("escota-bar").style.width = "0%";
    if (!payload.paused) el.play().catch(() => {});
    // Clic / toucher sur le lecteur : pause ou reprise.
    $("escota-media-box").onclick = () => escotaPost("pause", { paused: !el.paused });
  } else {
    const el = escotaMediaElement();
    if (el && payload.paused && !el.paused) el.pause();
    if (el && !payload.paused && el.paused && !el.ended) el.play().catch(() => {});
  }
}

function escotaControl(data) {
  const el = escotaMediaElement();
  if (!el || !data) return;
  if (data.cmd === "scroll") {
    $("escota-lyrics").scrollBy({ top: (data.delta || 0) * 140, behavior: "smooth" });
    return;
  }
  if (data.cmd === "pause") el.pause();
  else if (data.cmd === "play") el.play().catch(() => {});
  else if (data.cmd === "seek") {
    const target = Math.max(0, el.currentTime + (data.delta || 0));
    el.currentTime = el.duration ? Math.min(target, Math.max(0, el.duration - 0.25)) : target;
  }
  $("escota-paused").classList.toggle("hidden", data.cmd !== "pause" && !el.paused);
}

function stopEscota() {
  if (escotaItemId === null) return;
  escotaItemId = null;
  clearTimeout(escotaWatchdog);
  ["escota-audio", "escota-video"].forEach((id) => {
    const el = $(id);
    el.onended = el.onerror = el.ontimeupdate = el.onloadedmetadata = null;
    el.pause();
    el.removeAttribute("src");
    el.load();
  });
}


// --- v1.99 : Anar mai luènh -----------------------------------------------------
//
// Liste des ressources (filtre par theme) et fiche : grande vignette,
// description occitan + francais, QR code (genere ici, static/js/qrcode.js,
// aucun service exterieur) et, sur le site / la demo, le lien « Dobrir lo site ».
const ANAR_ICONS = {
  tv: '<rect x="3" y="6" width="18" height="12" rx="2"/><path d="M8 3l4 3 4-3M8 21h8"/>',
  globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.6 2.6 3.8 5.6 3.8 9s-1.2 6.4-3.8 9c-2.6-2.6-3.8-5.6-3.8-9s1.2-6.4 3.8-9z"/>',
  book: '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5z"/><path d="M4 20.5A2.5 2.5 0 0 0 6.5 23H20v-5"/>',
  dice: '<rect x="3.5" y="3.5" width="17" height="17" rx="3"/><path d="M8.5 8.5h.01M15.5 8.5h.01M12 12h.01M8.5 15.5h.01M15.5 15.5h.01"/>',
  music: '<path d="M9 18V5l11-2v13"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>',
  speaker: '<path d="M4 9.5h3.5L12 5.5v13l-4.5-4H4z"/><path d="M15.5 9a4 4 0 0 1 0 6"/>',
  people: '<circle cx="8" cy="8" r="3"/><circle cx="16.5" cy="8" r="3"/><path d="M2.5 20c0-3.2 2.5-5.5 5.5-5.5s5.5 2.3 5.5 5.5"/>',
  map: '<path d="M9 4.5L3.5 6.5v13L9 17.5l6 2 5.5-2v-13L15 6.5z"/><path d="M9 4.5v13M15 6.5v13"/>',
  external: '<path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
};
function anarIcon(name) {
  const span = document.createElement("span");
  span.className = "aml-ic";
  span.innerHTML = '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" ' +
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + (ANAR_ICONS[name] || ANAR_ICONS.globe) + "</svg>";
  return span;
}
function anarPost(what, data) {
  return fetch("/anar/" + what, { method: "POST", headers: { "Content-Type": "application/json" },
                                  body: JSON.stringify(data || {}) });
}
function anarThumb(item, cls) {
  const box = document.createElement("div");
  box.className = cls;
  box.style.setProperty("--aml-color", item.color || "#3F7FBF");
  if (item.thumb) {
    const img = document.createElement("img");
    img.src = item.thumb;
    img.alt = "";
    box.appendChild(img);
  } else {
    const name = document.createElement("span");
    name.className = "aml-thumb-name";
    name.textContent = item.title;
    box.append(anarIcon(item.icon), name);
  }
  return box;
}
function anarBadge(item) {
  const badge = document.createElement("span");
  badge.className = "aml-badge";
  badge.append(anarIcon(item.icon), document.createTextNode(item.tema || ""));
  badge.classList.toggle("hidden", !item.tema);
  return badge;
}
function anarQr(url) {
  const box = $("anar-d-qr");
  box.innerHTML = "";
  if (typeof qrcode !== "function") return;
  try {
    const qr = qrcode(0, "M");
    qr.addData(new URL(url).href);
    qr.make();
    box.innerHTML = qr.createSvgTag({ cellSize: 4, margin: 2, scalable: true });
  } catch (err) {
    console.error("[anar] QR code :", err);
  }
}
let anarItemId = null;
function showAnar(payload) {
  showOnly("anar");
  const chips = $("anar-chips");
  chips.innerHTML = "";
  (payload.temas || []).forEach((tema, index) => {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "aml-chip" + (index === payload.tema_index ? " selected" : "");
    if (tema.icon) chip.appendChild(anarIcon(tema.icon));
    const count = document.createElement("small");
    count.textContent = tema.count;
    chip.append(document.createTextNode(tema.name), count);
    chip.addEventListener("click", () => anarPost("tema", { index }));
    chips.appendChild(chip);
  });
  const grid = $("anar-grid");
  grid.innerHTML = "";
  (payload.items || []).forEach((item, index) => {
    const card = document.createElement("button");
    card.type = "button";
    card.className = "aml-card" + (index === payload.selected_index ? " selected" : "");
    const thumb = anarThumb(item, "aml-thumb");
    thumb.appendChild(anarBadge(item));
    const body = document.createElement("span");
    body.className = "aml-body";
    const name = document.createElement("span");
    name.className = "aml-name";
    name.textContent = item.title;
    const desc = document.createElement("span");
    desc.className = "aml-desc";
    desc.textContent = item.desc_oc || item.desc_fr;
    const host = document.createElement("span");
    host.className = "aml-host";
    host.append(anarIcon("external"), document.createTextNode(item.host));
    body.append(name, desc, host);
    card.append(thumb, body);
    card.addEventListener("click", () => anarPost("select", { index }));
    grid.appendChild(card);
  });
  const selected = grid.querySelector(".aml-card.selected");
  if (selected) selected.scrollIntoView({ block: "nearest" });

  const detail = $("anar-detail");
  const item = payload.state === "anar_detail" ? payload.item : null;
  detail.classList.toggle("hidden", !item);
  if (!item) { anarItemId = null; return; }
  const thumbBox = $("anar-d-thumb");
  thumbBox.innerHTML = "";
  thumbBox.appendChild(anarThumb(item, "aml-thumb aml-thumb-big"));
  const tema = $("anar-d-tema");
  tema.innerHTML = "";
  tema.append(anarIcon(item.icon), document.createTextNode(item.tema || ""));
  tema.classList.toggle("hidden", !item.tema);
  $("anar-d-title").textContent = item.title;
  $("anar-d-oc").textContent = item.desc_oc;
  $("anar-d-fr").textContent = item.desc_fr;
  $("anar-d-oc").classList.toggle("hidden", !item.desc_oc);
  $("anar-d-fr").classList.toggle("hidden", !item.desc_fr);
  const host = $("anar-d-host");
  host.innerHTML = "";
  host.append(anarIcon("external"), document.createTextNode(item.host));
  const link = $("anar-d-open");
  link.href = item.url;
  link.dataset.id = item.id;
  link.classList.toggle("hidden", !payload.links);
  if (anarItemId !== item.id) {
    anarItemId = item.id;
    anarQr(item.url);
  }
}
document.addEventListener("DOMContentLoaded", () => {
  const link = $("anar-d-open");
  if (link) link.addEventListener("click", () => anarPost("clic", { id: Number(link.dataset.id) }));
  const back = $("anar-d-back");
  if (back) back.addEventListener("click", (e) => { e.stopPropagation(); anarPost("back"); });
  const menu = $("anar-menu-btn");
  if (menu) menu.addEventListener("click", () => fetch("/dev/action/back", { method: "POST" }));
  const veil = $("anar-detail");
  if (veil) veil.addEventListener("click", (e) => { if (e.target === veil) anarPost("back"); });
});
