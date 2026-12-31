// v1.94 : « Ont es ? » -- editeur de carte de l'admin. On glisse les pictos
// (et le point rouge de la vraie porte) ; un lieu « a placer » se pose d'un
// clic sur la carte. Coordonnees 0..1 (largeur, hauteur de la carte).
// v1.99 : la carte s'agrandit (x1 a x8) ; les pictos gardent leur taille.
"use strict";

const CARTA_ZOOM_MAX = 8;

// Fenetre de zoom autour de l'editeur : molette, pincement, boutons, glisser le
// fond, vue d'ensemble. Renvoie { focus, nudge, dragged }.
function cartaZoom(root) {
  const ratio = Number(root.dataset.ratio) || 2;
  const view = document.createElement("div");
  view.className = "cz-view";
  view.tabIndex = 0;
  view.style.aspectRatio = String(ratio);
  root.before(view);
  view.appendChild(root);
  root.classList.add("cz-map");
  const tools = document.createElement("div");
  tools.className = "cz-tools";
  tools.innerHTML = '<button type="button" data-z="in" title="Agrandir" aria-label="Agrandir">+</button><output>×1</output>'
    + '<button type="button" data-z="out" title="Réduire" aria-label="Réduire">−</button>'
    + '<button type="button" data-z="all" title="Toute la carte" aria-label="Toute la carte">⤢</button>';
  const mini = document.createElement("div");
  mini.className = "cz-mini hidden";
  const miniImg = document.createElement("img");
  miniImg.src = root.querySelector("img").src;
  miniImg.alt = "";
  const frame = document.createElement("i");
  mini.append(miniImg, frame);
  view.append(tools, mini);
  let z = 1, left = 0, top = 0;   // left, top : coin de la fenetre, en largeurs / hauteurs de fenetre
  let dragged = false;

  function apply() {
    z = Math.min(CARTA_ZOOM_MAX, Math.max(1, z));
    if (z < 1.02) z = 1;
    left = Math.min(z - 1, Math.max(0, left));
    top = Math.min(z - 1, Math.max(0, top));
    root.style.width = root.style.height = z * 100 + "%";
    root.style.left = -left * 100 + "%";
    root.style.top = -top * 100 + "%";
    tools.querySelector("output").textContent = "×" + (Math.round(z * 10) / 10).toLocaleString("fr-FR");
    tools.querySelector('[data-z="in"]').disabled = z >= CARTA_ZOOM_MAX;
    tools.querySelector('[data-z="out"]').disabled = tools.querySelector('[data-z="all"]').disabled = z === 1;
    view.classList.toggle("is-zoomed", z > 1);
    mini.classList.toggle("hidden", z === 1);
    Object.assign(frame.style, { left: left / z * 100 + "%", top: top / z * 100 + "%", width: 100 / z + "%", height: 100 / z + "%" });
  }
  // Point de la fenetre (0..1) sous le doigt ou la souris
  const at = (x, y) => { const r = view.getBoundingClientRect(); return [(x - r.left) / r.width, (y - r.top) / r.height]; };
  // Le point de la carte vise reste sous le doigt
  function zoomTo(next, u = .5, v = .5) {
    next = Math.min(CARTA_ZOOM_MAX, Math.max(1, next));
    const mx = (left + u) / z, my = (top + v) / z;
    z = next;
    left = mx * z - u;
    top = my * z - v;
    apply();
  }
  function focus(x, y, next) {
    z = next || z;
    left = x * z - .5;
    top = y * z - .5;
    apply();
  }

  view.addEventListener("wheel", (ev) => {
    ev.preventDefault();
    zoomTo(z * Math.exp(-Math.max(-60, Math.min(60, ev.deltaY)) * .004), ...at(ev.clientX, ev.clientY));
  }, { passive: false });
  tools.addEventListener("click", (ev) => {
    const b = ev.target.closest("button");
    if (!b) return;
    if (b.dataset.z === "all") focus(.5, .5, 1);
    else zoomTo(b.dataset.z === "in" ? z * 1.6 : z / 1.6);
  });
  mini.addEventListener("click", (ev) => {
    const r = mini.getBoundingClientRect();
    focus((ev.clientX - r.left) / r.width, (ev.clientY - r.top) / r.height);
  });

  // Glisser le fond (un doigt), pincer (deux doigts)
  const fingers = new Map();
  let start = null;
  const begin = () => {
    const p = [...fingers.values()];
    start = { left, top, z, x: p[0].x, y: p[0].y };
    if (p.length > 1) {
      start.gap = Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y) || 1;
      const [u, v] = at((p[0].x + p[1].x) / 2, (p[0].y + p[1].y) / 2);
      start.mx = (left + u) / z;
      start.my = (top + v) / z;
    }
  };
  view.addEventListener("pointerdown", (ev) => {
    if (ev.target.closest(".cz-tools, .cz-mini")) return;
    if (!fingers.size) dragged = false;
    fingers.set(ev.pointerId, { x: ev.clientX, y: ev.clientY });
    begin();
  });
  window.addEventListener("pointermove", (ev) => {
    if (!fingers.has(ev.pointerId)) return;
    fingers.set(ev.pointerId, { x: ev.clientX, y: ev.clientY });
    const p = [...fingers.values()];
    const r = view.getBoundingClientRect();
    if (p.length > 1) {
      dragged = true;
      const [u, v] = at((p[0].x + p[1].x) / 2, (p[0].y + p[1].y) / 2);
      z = Math.min(CARTA_ZOOM_MAX, Math.max(1, start.z * Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y) / start.gap));
      left = start.mx * z - u;
      top = start.my * z - v;
      apply();
    } else if (dragged || Math.hypot(ev.clientX - start.x, ev.clientY - start.y) > 5) {
      dragged = true;
      left = start.left - (ev.clientX - start.x) / r.width;
      top = start.top - (ev.clientY - start.y) / r.height;
      apply();
    }
  });
  const lift = (ev) => {
    if (!fingers.delete(ev.pointerId)) return;
    if (fingers.size) begin();
  };
  window.addEventListener("pointerup", lift);
  window.addEventListener("pointercancel", lift);
  apply();
  return { view, focus, zoom: () => z, dragged: () => dragged };
}

function cartaEditor(root, opts) {
  const points = opts.points;
  const img = root.querySelector("img");
  const layer = document.createElement("div");
  layer.className = "ce-layer";
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 1 1");
  svg.setAttribute("preserveAspectRatio", "none");
  svg.classList.add("ce-stalks");
  root.append(svg, layer);
  const zoom = cartaZoom(root);
  let selected = opts.selected || null;
  let pending = null;          // lieu a poser d'un clic
  let nudge = null;

  const byId = (id) => points.find((p) => p.id === id);
  const canEdit = (p) => !opts.pick && (!opts.only || opts.only === p.id);
  const clamp = (v) => Math.min(1, Math.max(0, v));
  const pos = (ev) => {
    const r = root.getBoundingClientRect();
    return { x: clamp((ev.clientX - r.left) / r.width), y: clamp((ev.clientY - r.top) / r.height) };
  };

  function draw() {
    svg.innerHTML = "";
    layer.innerHTML = "";
    points.forEach((p) => {
      if (!p.placed || p.x == null) return;
      const editable = canEdit(p);
      const dim = !editable && !opts.pick;
      if (p.door_x != null && Math.hypot(p.door_x - p.x, p.door_y - p.y) > 0.004) {
        const line = document.createElementNS("http://www.w3.org/2000/svg", "line");
        line.setAttribute("x1", p.x); line.setAttribute("y1", p.y);
        line.setAttribute("x2", p.door_x); line.setAttribute("y2", p.door_y);
        line.setAttribute("vector-effect", "non-scaling-stroke");
        if (!editable) line.classList.add("ce-dim");
        svg.appendChild(line);
      }
      if (p.door_x != null && editable) {
        const door = document.createElement("span");
        door.className = "ce-door";
        door.title = "Vraie porte : glisser";
        door.style.left = p.door_x * 100 + "%";
        door.style.top = p.door_y * 100 + "%";
        drag(door, p, true);
        layer.appendChild(door);
      }
      const pin = document.createElement("span");
      pin.className = "ce-pin" + (p.id === selected ? " is-sel" : "") + (p.active ? "" : " is-off")
        + (dim ? " ce-dim" : "") + (p.partner ? " is-partner" : "")
        + (opts.pick ? " is-pick" + (opts.pick.has(p.id) ? " is-answer" : "") : "");
      pin.textContent = p.picto || "📍";
      pin.title = p.name_oc + (p.label ? " · " + p.label : "") + (editable ? " — glisser pour déplacer" : "");
      pin.style.left = p.x * 100 + "%";
      pin.style.top = p.y * 100 + "%";
      if (editable) drag(pin, p, false);
      if (opts.pick) pin.addEventListener("click", () => { if (!zoom.dragged()) opts.pick.toggle(p.id); });
      layer.appendChild(pin);
    });
    if (opts.onSelect) opts.onSelect(selected && byId(selected), pending);
  }

  function drag(el, p, door) {
    el.addEventListener("pointerdown", (ev) => {
      if (pending) return;     // on pose un lieu : le clic va a la carte
      ev.preventDefault();
      ev.stopPropagation();
      zoom.view.focus({ preventScroll: true });
      el.setPointerCapture(ev.pointerId);
      selected = p.id;
      let moved = false;
      const from = { x: ev.clientX, y: ev.clientY };
      const move = (e) => {
        if (!moved && Math.hypot(e.clientX - from.x, e.clientY - from.y) < 3) return;
        const q = pos(e);
        moved = true;
        if (door) { p.door_x = q.x; p.door_y = q.y; } else { p.x = q.x; p.y = q.y; }
        el.style.left = q.x * 100 + "%";
        el.style.top = q.y * 100 + "%";
      };
      const up = () => {
        el.removeEventListener("pointermove", move);
        el.removeEventListener("pointerup", up);
        if (moved) save(p, door);
        draw();
      };
      el.addEventListener("pointermove", move);
      el.addEventListener("pointerup", up);
    });
  }

  function save(p, door) {
    if (opts.onMove) opts.onMove(p, door);
  }

  root.addEventListener("click", (ev) => {
    if (!pending || zoom.dragged()) return;
    const p = byId(pending);
    const q = pos(ev);
    p.x = q.x; p.y = q.y; p.door_x = q.x; p.door_y = q.y; p.placed = 1;
    pending = null;
    selected = p.id;
    root.classList.remove("is-placing");
    save(p, false);
    save(p, true);
    draw();
  });

  // Fleches : un pixel de l'ecran (dix avec Maj), donc plus fin quand la carte est agrandie
  zoom.view.addEventListener("keydown", (ev) => {
    const dir = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[ev.key];
    const p = selected && byId(selected);
    if (!dir || !p || !p.placed || pending || !canEdit(p)) return;
    ev.preventDefault();
    const r = root.getBoundingClientRect();
    const step = ev.shiftKey ? 10 : 1;
    p.x = clamp(p.x + dir[0] * step / r.width);
    p.y = clamp(p.y + dir[1] * step / r.height);
    draw();
    clearTimeout(nudge);
    nudge = setTimeout(() => save(p, false), 350);
  });

  function place(id) {
    pending = id;
    selected = id;
    root.classList.add("is-placing");
    draw();
  }

  if (img.complete) draw(); else img.addEventListener("load", draw);
  draw();
  return { draw, place, zoom, select(id) { selected = id; draw(); }, points };
}

// Editeur de la page Carta : chaque deplacement est enregistre aussitot.
function cartaMapPage(root, points, moveUrl, selectedId) {
  const info = document.getElementById("ce-info");
  const status = document.getElementById("ce-status");
  let queue = Promise.resolve();   // dans l'ordre : le dernier deplacement gagne
  const editor = cartaEditor(root, {
    points, selected: selectedId,
    onMove(p, door) {
      const body = JSON.stringify({ id: p.id, x: door ? p.door_x : p.x, y: door ? p.door_y : p.y, door });
      status.textContent = "Enregistrement…";
      queue = queue.then(() => fetch(moveUrl, { method: "POST", headers: { "Content-Type": "application/json" }, body }))
        .then((r) => r.json()).then((d) => {
          status.textContent = d.ok ? "Enregistré ✓" : (d.error || "Erreur");
          const li = document.querySelector('[data-place="' + p.id + '"]');
          if (li && d.ok) li.closest("li").remove();
        }).catch(() => { status.textContent = "Erreur réseau"; });
    },
    onSelect(p, pending) {
      if (!info) return;
      if (pending) { info.textContent = p.picto + " " + p.name_oc + " : clique sur la carte à l'endroit exact. Agrandis-la si besoin."; return; }
      info.textContent = p ? (p.picto + " " + p.name_oc + (p.label ? " · " + p.label : ""))
        : "Glisse un picto pour le déplacer, ou son point rouge pour la vraie porte.";
      const edit = document.getElementById("ce-edit");
      if (edit) {
        edit.classList.toggle("hidden", !p);
        if (p) edit.href = edit.dataset.base.replace("/0", "/" + p.id);
      }
    },
  });
  document.querySelectorAll("[data-place]").forEach((btn) => {
    btn.addEventListener("click", () => editor.place(Number(btn.dataset.place)));
  });
  const p = selectedId && points.find((q) => q.id === selectedId);
  if (p && p.placed) editor.zoom.focus(p.x, p.y, 3);
  else if (p) editor.place(selectedId);
}

// Fiche d'un lieu : la carte remplit les champs caches x, y, door_x, door_y.
function cartaFormMap(root, points, pointId, models) {
  const form = root.closest("form");
  const field = (name) => form.querySelector('[name="' + name + '"]');
  const set = (name, v) => { field(name).value = v == null ? "" : v.toFixed(6); };
  let me = points.find((p) => p.id === pointId);
  if (!me) {
    me = { id: -1, x: null, y: null, door_x: null, door_y: null, placed: 0, active: 1, picto: "📍", name_oc: "Nouveau lieu" };
    points.push(me);
  }
  const editor = cartaEditor(root, {
    points, only: me.id, selected: me.id,
    onMove(p) {
      set("x", p.x); set("y", p.y); set("door_x", p.door_x); set("door_y", p.door_y);
      field("placed").value = "1";
      const hint = document.getElementById("cf-hint");
      if (hint) hint.textContent = "Position modifiée : pense à enregistrer.";
    },
  });
  const picto = field("picto");
  const updatePicto = () => {
    me.picto = picto.value.trim() || "📍";
    document.getElementById("cf-picto").textContent = me.picto;
    editor.draw();
  };
  picto.addEventListener("input", updatePicto);
  // Modele : remplit les noms, le picto et coche ses phrases
  const choice = document.getElementById("cf-model");
  if (choice) choice.addEventListener("change", () => {
    const m = models[choice.value];
    field("key").value = (m && m.key) || "";
    if (!m) return;
    field("name_oc").value = m.name_oc;
    field("name_fr").value = m.name_fr || "";
    picto.value = m.picto;
    updatePicto();
    form.querySelectorAll('[name="questions"]').forEach((box) => { box.checked = m.questions.includes(Number(box.value)); });
    // Les phrases cochees en haut de la liste, pour les voir
    Array.from(form.querySelectorAll('[name="questions"]:checked')).reverse()
      .forEach((box) => box.closest(".carta-pick").prepend(box.closest("label")));
  });
  if (me.placed) editor.zoom.focus(me.x, me.y, 2.5); else editor.place(me.id);
  const again = document.getElementById("cf-place");
  if (again) again.addEventListener("click", () => editor.place(me.id));
}

// Fiche d'une phrase : cliquer un lieu le coche dans la liste, et l'inverse.
function cartaPickMap(root, points) {
  const boxes = Array.from(root.closest("form").querySelectorAll('[name="places"]'));
  const box = (id) => boxes.find((b) => Number(b.value) === id);
  const count = document.getElementById("cq-count");
  const refresh = () => {
    const n = boxes.filter((b) => b.checked).length;
    count.textContent = n ? n + (n > 1 ? " lieux" : " lieu") : "aucun lieu";
    editor.draw();
  };
  const editor = cartaEditor(root, {
    points,
    pick: { has: (id) => box(id).checked, toggle(id) { box(id).checked = !box(id).checked; refresh(); } },
  });
  boxes.forEach((b) => b.addEventListener("change", refresh));
  refresh();
}

// Enregistrer un son dans le navigateur (micro) : le fichier part avec le formulaire.
function cartaRecorders() {
  document.querySelectorAll("[data-rec]").forEach((box) => {
    const btn = box.querySelector("button");
    const input = box.querySelector('input[type="file"]');
    const audio = box.querySelector("audio");
    if (!navigator.mediaDevices || !window.MediaRecorder || typeof DataTransfer === "undefined") {
      box.classList.add("hidden");
      return;
    }
    let rec = null;
    btn.addEventListener("click", async () => {
      if (rec && rec.state === "recording") { rec.stop(); return; }
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        const chunks = [];
        rec = new MediaRecorder(stream);
        rec.ondataavailable = (e) => chunks.push(e.data);
        rec.onstop = () => {
          stream.getTracks().forEach((t) => t.stop());
          const type = rec.mimeType || "audio/webm";
          const blob = new Blob(chunks, { type });
          const ext = type.includes("ogg") ? "ogg" : "webm";
          const dt = new DataTransfer();
          dt.items.add(new File([blob], "enregistrament." + ext, { type }));
          input.files = dt.files;
          audio.src = URL.createObjectURL(blob);
          audio.classList.remove("hidden");
          btn.textContent = "🎙️ Recommencer";
          btn.classList.remove("is-rec");
        };
        rec.start();
        btn.textContent = "⏹ Arrêter";
        btn.classList.add("is-rec");
      } catch (e) {
        btn.textContent = "Micro indisponible";
      }
    });
  });
}

document.addEventListener("DOMContentLoaded", () => {
  cartaRecorders();
  // Liste des phrases : ecouter sur place
  const player = new Audio();
  let playing = null;
  const stop = () => { if (playing) playing.textContent = "▶ écouter"; playing = null; player.pause(); };
  player.addEventListener("ended", stop);
  document.querySelectorAll("[data-play]").forEach((b) => b.addEventListener("click", () => {
    const again = playing === b;
    stop();
    if (again) return;
    playing = b;
    b.textContent = "⏸ arrêter";
    player.src = b.dataset.play;
    player.play().catch(() => { stop(); b.textContent = "illisible"; });
  }));
  document.querySelectorAll("[data-picto-pick]").forEach((b) => b.addEventListener("click", () => {
    const input = document.querySelector('[name="picto"]');
    input.value = b.textContent.trim();
    input.dispatchEvent(new Event("input"));
    document.querySelectorAll("[data-picto-pick]").forEach((x) => x.classList.toggle("on", x === b));
  }));
});
