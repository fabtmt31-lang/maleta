// node admin.js <url> <identifiant> <fichier-mdp> : maquettes /gestion (contenu injecte dans la vraie mise en page).
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const [base, user, pwFile] = process.argv.slice(2);
const out = path.resolve(__dirname, '..');
const thumb = (c, t) => `<span style="display:inline-flex;align-items:center;justify-content:center;width:96px;height:42px;border-radius:8px;background:${c};color:#fff;font:900 11px Unbounded,sans-serif">${t}</span>`;
const rows = [["#B3141C","ÒC TELE","Òc Tele","Mèdias","oc-tele.eu",1],["#2E5E4E","JORNALET","Jornalet","Mèdias","jornalet.com",1],
  ["#1F6B3A","DICOD'ÒC","Dicod'Òc","En linha","locongres.org",1],["#6B3FA0","VIDAS","Vidas","En linha","vidas.occitanie…",1],
  ["#C46A12","CALANDRETA","Calandreta","Aprene","calandreta.org",1],["#1C1210","JÒC","Exemple : un jeu","Jòcs","exemple.org",0]];
const LIST = `<div class="page-header"><div><div class="page-kicker">Site en linha</div><h1>Anar mai luènh</h1>
  <p class="muted" style="margin-top:4px">Les ressources proposées après les jeux : une vignette, un titre, une description et un lien. Classées par thème, dans l'ordre choisi ici.</p></div>
  <div><a class="button" href="#">+ Ajouter une ressource</a></div></div>
  <div class="card elev" style="margin-bottom:16px"><div class="card-kicker">Thèmes</div>
   <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:6px">
   ${["📺 Mèdias · 2","🌐 En linha · 2","📖 Aprene · 1","🎲 Jòcs · 1","🎵 Musica · 0"].map(t=>`<span class="chip-radio"><span>${t}</span></span>`).join("")}
   <input class="input" placeholder="+ nouveau thème" style="width:200px"> <span class="muted">· glisser pour changer l'ordre</span></div></div>
  <div class="card elev"><table class="admin-table"><thead><tr><th></th><th>Vignette</th><th>Titre</th><th>Thème</th><th>Lien</th><th>Visible</th><th></th></tr></thead><tbody>
  ${rows.map(r=>`<tr class="${r[5]?"":"inactive"}"><td class="muted">⋮⋮</td><td>${thumb(r[0],r[1])}</td><td><strong>${r[2]}</strong></td><td>${r[3]}</td><td><a href="#">${r[4]} ↗</a></td>
   <td><span class="toggle ${r[5]?"on":"off"}"></span></td><td class="row-actions"><a href="#">Modifier</a> · <a class="link-danger" href="#">Supprimer</a></td></tr>`).join("")}
  </tbody></table></div>`;
const FORM = `<div class="page-header"><div><div class="page-eyebrow"><a href="#">Anar mai luènh</a></div><h1>Ajouter une ressource</h1></div></div>
  <form class="object-form card elev" style="max-width:760px" onsubmit="return false">
  <label>Adresse du site <input type="text" inputmode="url" value="https://www.locongres.org/oc/aplicacions/dicodoc"><small class="muted">https:// uniquement. S'ouvre dans un nouvel onglet.</small></label>
  <label>Titre <input type="text" value="Dicod'Òc"></label>
  <div class="field-block"><span class="field-label">Thème</span><div class="chips">
   ${["Mèdias","En linha","Aprene","Jòcs","Musica"].map((t,i)=>`<label class="chip-radio"><input type="radio" name="t" ${i===1?"checked":""}><span>${t}</span></label>`).join("")}</div></div>
  <label>Description <textarea rows="3">Les dictionnaires occitan ⇄ français du Congrès permanent de la lenga occitana, en ligne et gratuits.</textarea>
   <small class="muted">2 ou 3 lignes. Les deux premières s'affichent sur la vignette, le reste dans le détail.</small></label>
  <label>Vignette <input type="file"><small class="muted">png, jpg ou webp. Recadrée en 2:1 (ex. 800 × 400). Sans vignette : couleur du thème et titre.</small></label>
  <div style="display:flex;gap:14px;align-items:center">${thumb("#1F6B3A","DICOD'ÒC").replace("width:96px;height:42px","width:240px;height:120px;font-size:22px")}<span class="muted">Aperçu</span></div>
  <label class="checkbox-label"><input type="checkbox" checked> Visible sur le site</label>
  <div class="form-actions"><button class="button">Enregistrer</button><a class="button btn-secondary" href="#">Annuler</a></div></form>`;
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1280, height: 860 }, deviceScaleFactor: 1.25 });
  await p.goto(base + '/gestion/login');
  await p.fill('input[name=username]', user);
  await p.fill('input[name=password]', fs.readFileSync(pwFile, 'utf8').trim());
  await Promise.all([p.waitForNavigation(), p.click('button[type=submit]')]);
  await p.goto(base + '/gestion/escota');
  for (const [name, html] of [['7-gestion-liste', LIST], ['8-gestion-formulari', FORM]]) {
    await p.evaluate(([h]) => {
      document.querySelector('.admin-main').innerHTML = h;
      document.querySelectorAll('.sidebar-link').forEach(a => a.classList.remove('active'));
      const ref = [...document.querySelectorAll('.sidebar-link')].find(a => /Escota/.test(a.textContent));
      const n = ref.cloneNode(true); n.classList.add('active');
      n.querySelector('span').textContent = 'Anar mai luènh';
      const badge = n.querySelector('.sidebar-badge'); if (badge) badge.textContent = '6';
      n.querySelector('svg').innerHTML = '<circle cx="12" cy="12" r="9"/><path d="M15.5 8.5l-2 5-5 2 2-5z"/>';
      ref.after(n);
    }, [html]);
    await p.screenshot({ path: `${out}/${name}.png` });
  }
  await b.close();
})();
