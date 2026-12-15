// Maquettes de la version web (docs/cahier-des-charges-web.md).
// Prend les VRAIES pages de la Maleta (mode démo, contenu de
// tests/fixtures/maleta-contenu-demo.zip + quelques recòrds fictifs) et y
// injecte web.js. Lancer l'appli d'abord, sur 127.0.0.1:5077 :
//   MALETA_DEMO=1 MALETA_DATA_DIR=/tmp/maleta-maquettes python run_dev.py (port 5077)
// puis : node docs/maquettes/web/src/shot.js
const { chromium } = require('playwright');
const path = require('path');
const APP = 'http://127.0.0.1:5077';
const OUT = path.join(__dirname, '..');
const FRAME = 'file://' + path.join(__dirname, 'frame.html');
const WEBJS = path.join(__dirname, 'web.js');

(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ deviceScaleFactor: 1 });
  const errs = [];
  const api = await ctx.newPage();
  await api.goto(APP + '/version');
  const act = async (a, n = 1) => { for (let i = 0; i < n; i++) { await api.evaluate(a => fetch('/dev/action/' + a, { method: 'POST' }), a); await api.waitForTimeout(120); } };
  const post = (u, body) => api.evaluate(([u, body]) => fetch(u, { method: 'POST', body: body ? new URLSearchParams(body) : undefined }), [u, body]);
  const toMenu = async () => { await act('back', 3); await api.waitForTimeout(600); };

  async function shot(name, { kind = 'browser', w = 1440, h = 900, url, src = '/', fn = [] }) {
    const p = await ctx.newPage({ viewport: { width: w, height: h } });
    await p.setViewportSize({ width: w, height: h });
    p.on('pageerror', e => errs.push(name + ': ' + e.message));
    const qs = new URLSearchParams({ kind, w, h, src: APP + src, url: url || (kind === 'admin' ? 'gestion.maleta.exemple.fr' + src.replace('/admin', '') : 'maleta.exemple.fr') });
    if (kind === 'admin') {
      // Admin : la page elle-même (cookie de connexion), avec une fausse barre d'adresse.
      await p.goto(APP + src); await p.waitForTimeout(1200);
      await p.addScriptTag({ path: WEBJS });
      for (const name of fn) await p.evaluate(n => window.MaletaWeb[n](), name);
      await p.evaluate(u => window.MaletaWeb.chrome(u), qs.get('url'));
      await p.waitForTimeout(400);
      await p.screenshot({ path: path.join(OUT, name + '.png') });
      await p.close(); return;
    }
    await p.goto(FRAME + '?' + qs);
    await p.waitForTimeout(2200);
    for (const id of ['app', 'app2']) {
      const el = await p.$('#' + id); if (!el) continue;
      const f = await el.contentFrame();
      await f.addScriptTag({ path: WEBJS });
      for (const name of fn) await f.evaluate(n => window.MaletaWeb[n](), name);
    }
    await p.waitForTimeout(500);
    await p.screenshot({ path: path.join(OUT, name + '.png') });
    await p.close();
  }

  await toMenu();
  await shot('1-arrivada-comencar', { fn: ['kiosk', 'comencar'] });
  await shot('2-menu-fenestra-larga', { w: 1680, h: 900, fn: ['kiosk'] });
  // Quiz > 2 jogadors = Duèl, au clavier (S D / K L)
  await act('right', 3); await act('select'); await api.waitForTimeout(500);
  await act('right'); await act('select'); await api.waitForTimeout(900);
  await shot('3-duel-clavier', { fn: ['kiosk'] });
  await toMenu();
  await api.evaluate(() => fetch('/records/open', { method: 'POST' })); await api.waitForTimeout(800);
  await shot('4-records-7-jorns', { fn: ['kiosk', 'records'] });
  await toMenu();
  await shot('5-telefon', { kind: 'phone-land', w: 1420, h: 960, fn: ['kiosk'] });
  await shot('6-trop-de-monde', { fn: ['kiosk', 'tropDeMonde'] });
  await api.goto(APP + '/admin/logout');
  await shot('7-gestion-connexion', { kind: 'admin', w: 1280, h: 760, src: '/admin/login', fn: ['adminLogin'] });
  await post('/admin/login', { pin: '1234' });
  await shot('8-gestion-tableau-de-bord', { kind: 'admin', w: 1440, h: 900, src: '/admin/', fn: ['adminDashboard'] });
  await shot('9-gestion-escota-publicar', { kind: 'admin', w: 1440, h: 900, src: '/admin/escota/new', fn: ['adminEscota'] });
  await toMenu();
  console.log('errors', errs);
  await b.close();
})();
