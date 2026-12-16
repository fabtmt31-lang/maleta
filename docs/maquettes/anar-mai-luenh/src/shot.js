// node shot.js : captures des maquettes (Playwright) dans le dossier parent.
const { chromium } = require('playwright');
const path = require('path');
const dir = path.resolve(__dirname);
const out = path.resolve(__dirname, '..');
const frames = [['menu', 1280, 720, '1-menu-tuile'], ['liste', 1280, 720, '2-liste'], ['theme', 1280, 720, '3-filtre-medias'],
  ['detail', 1280, 720, '4-detalh-qr'], ['tel-liste', 540, 1170, '5-telefon-liste'], ['tel-detail', 540, 1170, '6-telefon-detalh']];
(async () => {
  const b = await chromium.launch();
  for (const [f, w, h, name] of frames) {
    const p = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: f.startsWith('tel') ? 1.5 : 1.25 });
    await p.goto('file://' + dir + '/mock.html#' + f);
    await p.waitForTimeout(400);
    await p.screenshot({ path: `${out}/${name}.png` });
    await p.close();
  }
  await b.close();
})();
