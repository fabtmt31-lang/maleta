// v1.94 : « Ont es ? » -- editeur de carte de l'admin. On glisse les pictos
// (et le point rouge de la vraie porte) ; un lieu « a placer » se pose d'un
// clic sur la carte. Coordonnees 0..1 (largeur, hauteur de la carte).
"use strict";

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
  let selected = opts.selected || null;
  let pending = null;          // lieu a poser d'un clic

  const byId = (id) => points.find((p) => p.id === id);
  const pos = (ev) => {
    const r = root.getBoundingClientRect();
    return { x: Math.min(1, Math.max(0, (ev.clientX - r.left) / r.width)),
             y: Math.min(1, Math.max(0, (ev.clientY - r.top) / r.height)) };
  };

  function draw() {
    svg.innerHTML = "";
    layer.innerHTML = "";
    points.forEach((p) => {
      if (!p.placed || p.x == null) return;
      const editable = !opts.only || opts.only === p.id;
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
        + (editable ? "" : " ce-dim") + (p.partner ? " is-partner" : "");
      pin.textContent = p.picto || "📍";
      pin.title = (p.label || p.type_name_oc || "") + (editable ? " — glisser pour déplacer" : "");
      pin.style.left = p.x * 100 + "%";
      pin.style.top = p.y * 100 + "%";
      if (editable) drag(pin, p, false);
      layer.appendChild(pin);
    });
    if (opts.onSelect) opts.onSelect(selected && byId(selected), pending);
  }

  function drag(el, p, door) {
    el.addEventListener("pointerdown", (ev) => {
      ev.preventDefault();
      ev.stopPropagation();
      el.setPointerCapture(ev.pointerId);
      selected = p.id;
      let moved = false;
      const move = (e) => {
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
    if (!pending) return;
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

  function place(id) {
    pending = id;
    selected = id;
    root.classList.add("is-placing");
    draw();
  }

  if (img.complete) draw(); else img.addEventListener("load", draw);
  draw();
  return { draw, place, select(id) { selected = id; draw(); }, points };
}

// Editeur de la page Carta : chaque deplacement est enregistre aussitot.
function cartaMapPage(root, points, moveUrl, selectedId) {
  const info = document.getElementById("ce-info");
  const status = document.getElementById("ce-status");
  const editor = cartaEditor(root, {
    points, selected: selectedId,
    onMove(p, door) {
      status.textContent = "Enregistrement…";
      fetch(moveUrl, { method: "POST", headers: { "Content-Type": "application/json" },
                       body: JSON.stringify({ id: p.id, x: door ? p.door_x : p.x, y: door ? p.door_y : p.y, door }) })
        .then((r) => r.json()).then((d) => {
          status.textContent = d.ok ? "Enregistré ✓" : (d.error || "Erreur");
          const li = document.querySelector('[data-place="' + p.id + '"]');
          if (li && d.ok) li.closest("li").remove();
        }).catch(() => { status.textContent = "Erreur réseau"; });
    },
    onSelect(p, pending) {
      if (!info) return;
      if (pending) { info.textContent = "Clique sur la carte à l'endroit du lieu."; return; }
      info.textContent = p ? (p.picto + " " + (p.label || p.type_name_oc) + (p.label ? " · " + p.type_name_oc : ""))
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
  if (selectedId) {
    const p = points.find((q) => q.id === selectedId);
    if (p && !p.placed) editor.place(selectedId);
  }
}

// Formulaire d'un lieu : la carte remplit les champs caches x, y, door_x, door_y.
function cartaFormMap(root, points, pointId) {
  const form = root.closest("form");
  const set = (name, v) => { form.querySelector('[name="' + name + '"]').value = v == null ? "" : v.toFixed(5); };
  let me = points.find((p) => p.id === pointId);
  if (!me) {
    me = { id: -1, x: null, y: null, door_x: null, door_y: null, placed: 0, active: 1, picto: "📍" };
    points.push(me);
  }
  const sel = form.querySelector('[name="type_id"]');
  const updatePicto = () => {
    const opt = sel.options[sel.selectedIndex];
    me.picto = opt ? opt.dataset.picto : "📍";
    editor.draw();
  };
  const editor = cartaEditor(root, {
    points, only: me.id, selected: me.id,
    onMove(p) {
      set("x", p.x); set("y", p.y); set("door_x", p.door_x); set("door_y", p.door_y);
      form.querySelector('[name="placed"]').value = "1";
      const hint = document.getElementById("cf-hint");
      if (hint) hint.textContent = "Position modifiée : pense à enregistrer.";
    },
  });
  sel.addEventListener("change", updatePicto);
  updatePicto();
  if (!me.placed) editor.place(me.id);
  const again = document.getElementById("cf-place");
  if (again) again.addEventListener("click", () => editor.place(me.id));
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
  document.querySelectorAll("[data-picto-pick]").forEach((b) => b.addEventListener("click", () => {
    const input = document.querySelector('[name="picto"]');
    input.value = b.textContent.trim();
    document.querySelectorAll("[data-picto-pick]").forEach((x) => x.classList.toggle("on", x === b));
  }));
});
