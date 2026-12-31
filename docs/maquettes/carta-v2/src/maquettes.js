// Maquettes « Ont es ? » v2 : les vraies pages de l'appli, retouchées dans le navigateur.
// node maquettes.js <url du serveur de test> <dossier de sortie>
const { chromium } = require("playwright");
const [URL, OUT] = process.argv.slice(2);
const x = (code) => fetch(URL + "/_x", { method: "POST", body: code }).then(async (r) => { const t = await r.text(); if (!r.ok) throw t.slice(0, 900); return t; });

const COMMON = `.carta-bird,.carta-hover{display:none!important}
 .carta-cursor{width:66px;height:66px;margin:-33px 0 0 -33px;border-width:4px;box-shadow:0 0 0 3px #FFF8E8}
 .carta-pin.is-near{width:48px;height:48px;font-size:25px;border:3px solid #1C1210;background:#F5C518;box-shadow:none;filter:none;text-shadow:none}
 .carta-stalks line{display:none}.carta-door{display:none}
 .m-name{position:absolute;z-index:6;transform:translate(-50%,42px);background:#FFF8E8;border:3px solid #1C1210;border-radius:16px;box-shadow:4px 5px 0 #1C1210;padding:9px 12px 10px 16px;display:flex;align-items:center;gap:16px;white-space:nowrap}
 .m-name.up{transform:translate(-50%,calc(-100% - 42px))}
 .m-name.right{transform:translate(42px,-50%);padding:5px 6px 5px 14px;gap:12px;border-width:2.5px;box-shadow:3px 3px 0 #1C1210;border-radius:14px}.m-name.right b{font-size:21px}.m-name.right .m-ok{font-size:15px;padding:4px 10px 4px 5px;border-width:2px;border-radius:10px;gap:7px}
 .m-name b{display:block;font-family:var(--display);font-size:23px;line-height:1.1}.m-name i{display:block;font-style:normal;font-size:15px;opacity:.75;margin-top:2px}
 .m-ok{background:#B3141C;color:#FFF4DC;border:3px solid #1C1210;border-radius:12px;padding:8px 13px;font-weight:800;font-size:18px;display:flex;gap:9px;align-items:center}
 .m-ok u{text-decoration:none;background:#FFF4DC;color:#1C1210;border-radius:50%;width:25px;height:25px;display:flex;align-items:center;justify-content:center;font-size:15px}`;
const PINS = {
  now: "",
  a: COMMON + `.carta-pin:not(.is-near):not(.is-good){width:27px;height:27px;font-size:14px;border-width:1.5px;box-shadow:none}`,
  b: COMMON + `.carta-pin:not(.is-near):not(.is-good){width:27px;height:27px;font-size:20px;border:0;background:none;box-shadow:none;filter:drop-shadow(0 0 1.5px #fff) drop-shadow(0 0 1.5px #fff)}`,
  c: COMMON + `.carta-pin:not(.is-near):not(.is-good){width:15px;height:15px;font-size:0;border-width:2px;box-shadow:none;background:#B3141C}`,
};

(async () => {
  await x(`
import io
from werkzeug.datastructures import FileStorage
from managers import carta_manager as cm
from db.database import get_db
wav = open("son.wav","rb").read()
with app.app_context():
    sm.set_theme("senhal"); cm.ensure_seeded()
    get_db().execute("UPDATE carta_points SET placed=1, active=1"); get_db().execute("UPDATE carta_types SET active=1"); get_db().commit()
    for t in cm.list_types():
        for f in cm.list_phrases(t["id"]):
            cm.save_phrase(t["id"], f["id"], f["text_oc"], f["text_fr"], audio=FileStorage(io.BytesIO(wav), filename="s.wav"))
gc.reload_settings(); gc.start_carta(); gc._cancel_all_timers()`);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 2 });
  p.on("pageerror", (e) => console.log("PAGEERR", e.message));
  const base = JSON.parse(await x("import json; r=json.dumps(gc.get_state_payload())"));
  const id = (name) => base.points.find((q) => q.name_oc === name).id;
  await p.goto(URL + "/"); await p.waitForTimeout(600);
  const show = (css, patch, bubble) => p.evaluate(({ css, payload, bubble }) => {
    let st = document.getElementById("m-css"); if (!st) { st = document.createElement("style"); st.id = "m-css"; document.head.append(st); } st.textContent = css;
    document.querySelectorAll(".m-name").forEach((n) => n.remove());
    showCarta(payload); clearInterval(cartaClock);
    (bubble || []).forEach((h) => { const q = payload.points.find((k) => k.id === h.id), d = document.createElement("div");
      d.className = "m-name" + (h.pos ? " " + h.pos : ""); d.style.left = q.x * 100 + "%"; d.style.top = q.y * 100 + "%"; d.innerHTML = h.html; document.getElementById("carta-map").append(d); });
  }, { css, payload: { ...base, spent_ms: 6000, elapsed_ms: 34000, index: 2, score: 4, ...patch }, bubble });
  const map = p.locator("#carta-map");
  const bar = id("Lo bar");
  for (const k of Object.keys(PINS)) { await show(PINS[k], { cursor: bar }); await p.waitForTimeout(450); await map.screenshot({ path: `${OUT}/_pins-${k}.png` }); }
  const ok = '<span class="m-ok"><u>1</u>Aquí !</span>';
  await show(PINS.a, { cursor: bar }, [{ id: bar, pos: "right", html: "<span><b>Lo bar</b></span>" + ok }]); await p.waitForTimeout(450);
  await p.screenshot({ path: OUT + "/2-seleccion.png" });
  const good = [id("Lo restaurant"), id("La pizzariá")];
  await show(PINS.a, { cursor: good[0], feedback: "correct", correct_ids: good, answered_id: good[1], shown_id: null, gain: 1, score: 5, index: 3,
    text_oc: "Aquí manjam amb los amics.", text_fr: "C'est là qu'on mange avec les amis.", multi: "2 responsas possiblas : totas son bonas !" },
  [{ id: good[1], pos: "up", html: "<span><b>La pizzariá</b><i>la pizzeria · as causit</i></span><span class='m-ok' style='background:#F5C518;color:#1C1210'>+1</span>" },
   { id: good[0], html: "<span><b>Lo restaurant</b><i>bona responsa tanben</i></span>" }]); await p.waitForTimeout(450);
  await p.screenshot({ path: OUT + "/3-doas-responsas.png" });

  // --- Admin -------------------------------------------------------------
  const a = await b.newPage({ viewport: { width: 1360, height: 900 }, deviceScaleFactor: 2 });
  a.on("pageerror", (e) => console.log("PAGEERR", e.message));
  await a.goto(URL + "/_login");
  const icon = Object.fromEntries(base.points.map((q) => [q.name_oc, q.picto]));
  const tabs = (on) => [["Frasas", 9], ["Lòcs", 17], ["Carta", ""], ["Partenaris", 0]].map(([t, n]) => `<a class="${t === on ? "on" : ""}">${t} <span>${n}</span></a>`).join("");
  const ACSS = `.m-chips{display:flex;flex-wrap:wrap;gap:6px}.m-chip{border:2px solid var(--line);border-radius:999px;padding:3px 10px;font-weight:700;font-size:14px;background:#fff;white-space:nowrap}
   .m-chip.add{border-style:dashed;background:none;opacity:.75}.m-chip.on{background:#DFF3DA;border-color:#3FA34D}
   .m-tools{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:0 0 12px}.m-tools input{flex:1;min-width:220px;padding:9px 14px;border:2px solid var(--line);border-radius:12px;font:inherit;background:#fff}
   .m-play{border:2px solid var(--ink);border-radius:999px;padding:3px 10px;font-weight:800;font-size:13px;white-space:nowrap;background:#fff}.m-play.no{border-color:var(--accent);color:var(--accent)}
   .m-zoom{position:absolute;right:10px;bottom:10px;z-index:9;display:flex;gap:5px}.m-zoom span{width:38px;height:38px;border:2px solid #1C1210;border-radius:12px;background:#FFF8E8;color:#1C1210;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:21px}
   .m-zoom .z{font-size:14px;background:#F5C518}.m-mini{position:absolute;left:12px;bottom:12px;z-index:9;width:170px;border:2px solid #1C1210;border-radius:10px;overflow:hidden;line-height:0}.m-mini img{width:100%}.m-mini i{position:absolute;border:3px solid #B3141C;background:rgba(179,20,28,.12)}
   .m-view{position:relative;overflow:hidden;border:3px solid var(--ink);border-radius:14px}.m-view .carta-editor{border:0;border-radius:0;position:absolute;overflow:visible;outline:none!important}
   .m-tip{position:absolute;left:12px;top:12px;z-index:9;background:#1C1210;color:#FFF8E8;border-radius:12px;padding:9px 14px;font-weight:700;font-size:15px}
   .m-ans.ce-pin{background:#3FA34D!important;border-color:#1C1210;opacity:1!important;box-shadow:0 0 0 5px rgba(63,163,77,.35)}
   .m-list{display:grid;grid-template-columns:1fr 1fr;gap:4px 14px}.m-list label{display:flex;gap:8px;align-items:center;font-weight:600;font-size:14px;padding:4px 6px;border-radius:8px}.m-list label.on{background:#DFF3DA}
   td strong{white-space:nowrap}.admin-table td{padding-top:9px;padding-bottom:9px}td .m-fr{display:block;font-size:13px;opacity:.7;margin-top:2px}`;
  const openAdmin = async (path, on) => { await a.goto(URL + path); await a.addStyleTag({ content: ACSS }); await a.evaluate((h) => { document.querySelector(".carta-tabs").innerHTML = h; }, tabs(on)); };
  const R = [
    ["Aquí crompi lo pan.", "C'est là que j'achète le pain.", 1, ["La bolangeriá"], 1],
    ["Aquí manjam amb los amics.", "C'est là qu'on mange avec les amis.", 0, ["Lo restaurant", "La pizzariá"], 1],
    ["Aquí me fan copar los pials.", "C'est là qu'on me coupe les cheveux.", 1, ["Lo perruquièr"], 1],
    ["Aquí apreni.", "C'est là que j'apprends.", 1, ["L'escòla mairala", "L'escòla primària", "Lo collègi", "La Calandreta"], 1],
    ["Aquí aprenèm en occitan !", "Ici, on apprend en occitan !", 1, ["La Calandreta"], 1],
    ["I trobam la sala dels maridatges.", "On y trouve la salle des mariages.", 1, ["L'ostal de comuna"], 1],
    ["Aquí bevèm un cafè.", "C'est là qu'on boit un café.", 0, ["Lo bar"], 1],
    ["Aquí mandi las letras.", "C'est là que j'envoie les lettres.", 1, ["La pòsta"], 0],
    ["Aquí espèri lo tren.", "C'est là que j'attends le train.", 0, [], 1],
  ];
  const chip = (n) => `<span class="m-chip">${icon[n] || "📍"} ${n}</span>`;
  await openAdmin("/admin/carta/tipes", "Frasas");
  await a.evaluate(({ rows }) => {
    document.querySelector(".carta-toolbar").innerHTML = '<p class="muted">Une phrase = une question du jeu. À chaque phrase, un ou plusieurs lieux qui sont de bonnes réponses.</p><a class="button">+ Nouvelle phrase</a>';
    document.querySelector(".carta-toolbar").insertAdjacentHTML("afterend", '<div class="m-tools"><input placeholder="Rechercher une phrase, un lieu…"><span class="m-chip on">Toutes 9</span><span class="m-chip">Sans son 3</span><span class="m-chip">Sans lieu 1</span><span class="m-chip">Plusieurs réponses 2</span></div>');
    document.querySelector("table").outerHTML = '<table class="admin-table"><thead><tr><th>Actif</th><th>Phrase</th><th>Son</th><th>Bonnes réponses</th><th>Jeu</th><th></th></tr></thead><tbody>' + rows + "</tbody></table>";
  }, { rows: R.map(([oc, fr, son, l, on]) => `<tr class="${on ? "" : "inactive"}"><td><button class="toggle ${on ? "on" : "off"}">${on ? "actif" : "inactif"}</button></td><td><strong>« ${oc} »</strong><span class="m-fr">${fr}</span></td><td>${son ? '<span class="m-play">▶ écouter</span>' : '<span class="m-play no">🎙️ enregistrer</span>'}</td><td><div class="m-chips">${l.map(chip).join("")}<span class="m-chip add">+ lieu</span></div></td><td>${!on ? '<span class="pill-mini pill-neutral">inactive</span>' : l.length ? '<span class="pill-mini pill-ok">jouable</span>' : '<span class="pill-mini pill-warn">sans lieu</span>'}</td><td class="row-actions"><a>Modifier</a></td></tr>`).join("") });
  await a.screenshot({ path: OUT + "/4-admin-frasas.png" });

  // Zoom : la carte est agrandie, les pictos gardent leur taille
  const zoom = (z, cx, cy, h, extra) => a.evaluate(({ z, cx, cy, h, extra }) => {
    const ed = document.querySelector(".carta-editor"), v = document.createElement("div"); v.className = "m-view"; ed.before(v); const w = v.clientWidth; v.append(ed);
    const ratio = 1920 / 935, W = w * z, H = W / ratio; h = h || w / ratio; v.style.height = h + "px";
    const l = Math.min(0, Math.max(w - W, w / 2 - cx * W)), t = Math.min(0, Math.max(h - H, h / 2 - cy * H));
    Object.assign(ed.style, { width: W + "px", left: l + "px", top: t + "px" });
    v.insertAdjacentHTML("beforeend", `<div class="m-zoom"><span>+</span><span class="z">×${z}</span><span>−</span><span title="Toute la carte">⤢</span></div>` + (extra || "")
      + (z > 1 ? `<div class="m-mini"><img src="${ed.querySelector("img").src}"><i style="left:${-l / W * 100}%;top:${-t / H * 100}%;width:${w / W * 100}%;height:${h / H * 100}%"></i></div>` : ""));
  }, { z, cx, cy, h, extra });
  await openAdmin("/admin/carta/mapa", "Carta");
  await zoom(4, 0.625, 0.45, 600, '<div class="m-tip">☕ Lo bar : clique à l\'endroit exact</div>');
  await a.evaluate(() => { document.querySelector(".carta-credit-line").insertAdjacentHTML("afterend", '<p class="muted">Molette ou pincement : zoom · glisser le fond : se déplacer · flèches du clavier : ajuster le lieu choisi au plus fin.</p>'); });
  await a.evaluate((pic) => { document.querySelectorAll(".ce-pin").forEach((n) => { if (n.textContent === pic) n.remove(); });
    const pan = document.querySelectorAll(".carta-side .carta-panel")[1]; pan.querySelector("h3").textContent = "À placer (1)"; pan.querySelector("p").innerHTML = '<span class="m-chip on">' + pic + " Lo bar</span>"; }, icon["Lo bar"]);
  await a.screenshot({ path: OUT + "/6-admin-zoom.png" });

  await openAdmin("/admin/carta/mapa", "Frasas");
  const ans = ["Lo restaurant", "La pizzariá"];
  await a.evaluate(({ pts, ans }) => {
    const side = document.querySelector(".carta-side"), grid = document.querySelector(".carta-map-grid");
    grid.style.gridTemplateColumns = "400px minmax(0,1fr)"; grid.prepend(side);
    side.innerHTML = `<div class="carta-panel"><h2>La phrase</h2><label class="carta-field">Occitan <input type="text" value="Aquí manjam amb los amics."></label><label class="carta-field">Français <input type="text" value="C'est là qu'on mange avec les amis."></label>
      <div class="carta-sound"><span class="field-label">Son de la phrase</span><div class="carta-rec"><span class="button btn-secondary">🎙️ Enregistrer</span><span class="button btn-secondary">Choisir un fichier</span></div><small class="muted">Sans son, le texte s'affiche tout de suite.</small></div>
      <label class="carta-field">Message s'il y a plusieurs réponses <input type="text" value="2 responsas possiblas : totas son bonas !"></label><label class="checkbox-label"><input type="checkbox" checked> Active (proposée dans le jeu)</label>
      <div class="form-actions"><span class="button">Enregistrer</span></div></div>`;
    const right = grid.children[1]; right.className = "carta-panel";
    right.insertAdjacentHTML("afterbegin", '<h2>Bonnes réponses : 2 lieux</h2><p class="muted" style="margin-top:0">Clique les lieux sur la carte, ou coche-les dans la liste.</p>');
    right.querySelector(".carta-credit-line").outerHTML = '<div class="m-list" style="margin-top:12px;grid-template-columns:repeat(3,1fr)">' + pts.map((q) => `<label class="${ans.includes(q.name_oc) ? "on" : ""}"><input type="checkbox" ${ans.includes(q.name_oc) ? "checked" : ""}>${q.picto} ${q.name_oc}</label>`).join("") + "</div>";
  }, { pts: base.points, ans });
  await zoom(1, .5, .5);
  await a.evaluate((pic) => document.querySelectorAll(".ce-pin").forEach((n) => { if (pic.includes(n.textContent)) n.classList.add("m-ans"); }), ans.map((n) => icon[n]));
  await a.screenshot({ path: OUT + "/5-admin-frasa.png" });
  await b.close();
})().catch((e) => { console.log("ERR", e); process.exit(1); });
