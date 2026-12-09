const { chromium } = require('playwright');
const names = { 1: "1-debut-ecoute", 2: "2-indici-moitie", 3: "3-trobat", 4: "4-doas-bolangerias", 5: "5-error", 6: "6-admin-carta", 7: "7-admin-locs", 8: "8-admin-tipe", 9: "0-carta-cintagabela" };
(async () => {
  const b = await chromium.launch(); const errs = [];
  for (const v of Object.keys(names)) {
    const p = await b.newPage({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1 });
    p.on('pageerror', e => errs.push(e.message));
    await p.goto('file://' + __dirname + '/mock.html?v=' + v); await p.waitForTimeout(400);
    await p.screenshot({ path: __dirname + '/../' + names[v] + '.png' }); await p.close();
  }
  console.log('errors', errs); await b.close();
})();
