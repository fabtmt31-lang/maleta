// Modifications « version web » injectées dans les VRAIES pages de la Maleta
// (mode démo) pour les maquettes. Rien de tout cela n'est dans l'appli :
// c'est le dessin de ce que le mode MALETA_WEB=1 devra afficher.
window.MaletaWeb = (() => {
  const css = (text) => { const s = document.createElement('style'); s.textContent = text; document.head.appendChild(s); };
  const ICON = {
    sound: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 5 6 9H2v6h4l5 4V5z"/><path d="M15.5 8.5a5 5 0 0 1 0 7M19 5a10 10 0 0 1 0 14"/></svg>',
    full: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M8 3H5a2 2 0 0 0-2 2v3M21 8V5a2 2 0 0 0-2-2h-3M3 16v3a2 2 0 0 0 2 2h3M16 21h3a2 2 0 0 0 2-2v-3"/></svg>',
    keys: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="6" width="20" height="13" rx="2"/><path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M7 15h10"/></svg>',
    play: '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg>',
  };
  const NEW = 'outline:3px dashed #B3141C;outline-offset:4px;';

  // Écran de jeu commun : plus de NFC, d'icône admin ni de diaporama ;
  // boutons son et plein écran ; recòrds gardés.
  function kiosk() {
    css(`.tile-troba_objecte, #menu-diaporama-icon, #menu-admin-icon, #demo-nfc-toggle, #demo-nfc-panel { display:none !important; }`);
    const icons = document.querySelector('.menu-extra-icons');
    if (icons && !icons.querySelector('.web-btn')) {
      for (const [k, t] of [['sound', 'Son'], ['full', 'Plen ecran']]) {
        const b = document.createElement('button');
        b.className = 'icon-btn web-btn'; b.title = t; b.innerHTML = ICON[k];
        icons.appendChild(b);
      }
    }
    const tiles = [...document.querySelectorAll('#menu-tiles .tile')].filter(t => !t.classList.contains('tile-troba_objecte'));
    tiles.forEach((t, i) => { const n = t.querySelector('.tile-num'); if (n) n.textContent = String(i + 1).padStart(2, '0'); });
    if (tiles[0]) { document.querySelectorAll('#menu-tiles .tile.selected').forEach(t => t.classList.remove('selected')); tiles[0].classList.add('selected'); }
    const banner = document.querySelector('.nfc-banner');
    if (banner) {
      banner.querySelector('.nfc-banner-icon').innerHTML = ICON.keys;
      banner.querySelector('.nfc-banner-oc').textContent = 'Juga amb lo clavièr o la mirga';
      banner.querySelector('.nfc-banner-oc').nextElementSibling.textContent =
        'Flèches pour choisir, Entrée pour valider, Échap pour revenir — ou clique directement sur un jeu.';
    }
  }

  function overlay(inner) {
    const o = document.createElement('div');
    o.style.cssText = 'position:fixed;inset:0;z-index:9999;display:flex;align-items:center;justify-content:center;background:rgba(28,18,16,.55);backdrop-filter:blur(5px);';
    o.innerHTML = inner; document.body.appendChild(o);
  }
  const card = 'background:#FFF8E8;border:4px solid #1C1210;border-radius:28px;box-shadow:10px 11px 0 #1C1210;padding:46px 58px;text-align:center;color:#1C1210;max-width:860px;';
  const key = (k) => `<span style="display:inline-flex;align-items:center;justify-content:center;min-width:40px;height:34px;padding:0 10px;border-radius:9px;background:#1C1210;color:#FFF8E8;font:800 15px Manrope,sans-serif;margin:0 3px">${k}</span>`;
  const help = (keys, label) => `<div style="display:flex;align-items:center;gap:8px;font:600 16px Manrope,sans-serif">${keys.map(key).join('')}<span>${label}</span></div>`;

  // 1er affichage : le son ne peut démarrer qu'après un clic.
  function comencar() {
    overlay(`<div style="${card}">
      <div style="font:800 15px Unbounded,sans-serif;letter-spacing:.12em;color:#B3141C">LA MALETA OCCITANA</div>
      <div style="font:900 64px/1.05 Unbounded,sans-serif;margin:14px 0 8px">Juga en occitan !</div>
      <div style="font:500 20px Manrope,sans-serif;opacity:.8;margin-bottom:30px">Des jeux pour découvrir l'occitan, en famille ou en classe.</div>
      <button style="display:inline-flex;align-items:center;gap:14px;font:900 30px Unbounded,sans-serif;color:#FFF8E8;background:#B3141C;border:4px solid #1C1210;border-radius:20px;padding:18px 44px;box-shadow:6px 7px 0 #1C1210">
        <span style="width:30px;height:30px;display:inline-block">${ICON.play}</span>Començar</button>
      <div style="display:flex;gap:26px;justify-content:center;flex-wrap:wrap;margin-top:34px">
        ${help(['← ↑ → ↓'], 'causir')}${help(['Entrée'], 'validar')}${help(['Échap'], 'tornar')}${help(['1', '2', '3'], 'respondre')}
      </div>
      <div style="font:500 14.5px Manrope,sans-serif;opacity:.65;margin-top:22px">🔊 Monte le son : les jeux parlent occitan. Sur tablette ou téléphone, touche l'écran.</div>
    </div>`);
  }

  function tropDeMonde() {
    overlay(`<div style="${card}">
      <div style="font-size:64px;line-height:1">🎒</div>
      <div style="font:900 50px/1.1 Unbounded,sans-serif;margin:16px 0 10px">Tròp de monde,<br>torna lèu !</div>
      <div style="font:500 20px Manrope,sans-serif;opacity:.8">Il y a trop de joueurs en ce moment. Réessaie dans quelques minutes.</div>
      <button style="margin-top:28px;font:800 22px Unbounded,sans-serif;color:#1C1210;background:#F5C518;border:4px solid #1C1210;border-radius:16px;padding:12px 34px;box-shadow:5px 6px 0 #1C1210">Tornar ensajar</button>
    </div>`);
  }

  // Recòrds : « Uèi » + « 7 darrièrs jorns » (au lieu de « De totjorn »).
  function records() {
    const h = document.querySelector('#records-all-box h2');
    if (h) { h.textContent = 'Los 7 darrièrs jorns'; h.parentElement.style.cssText += NEW; }
    const f = document.querySelector('.rec-foot');
    if (f) {
      const n = document.createElement('div');
      n.style.cssText = 'font:600 15px Manrope,sans-serif;opacity:.75;margin-top:6px;text-align:center';
      n.textContent = 'Les scores de plus de 7 jours sont effacés chaque nuit.';
      f.parentElement.insertBefore(n, f);
    }
  }

  // Admin : connexion par identifiant + mot de passe.
  function adminLogin() {
    const form = document.querySelector('form');
    if (!form) return;
    form.innerHTML = `
      <input type="text" placeholder="Identificant" value="fabien" style="margin-bottom:10px">
      <input type="password" placeholder="Senhal (12 caractèrs minimum)" value="••••••••••••••">
      <button type="submit">Entrar</button>
      <p style="font-size:13px;opacity:.7;margin:12px 0 0">Après 5 essais ratés, la connexion est bloquée quelques minutes.</p>`;
    form.style.cssText += NEW;
    document.querySelectorAll('p, div').forEach(e => {
      if (e.tagName === 'P' && /code PIN/.test(e.textContent)) e.textContent = 'Administration du site : connexion avec ton identifiant.';
      if (e.classList.contains('demo-hint')) e.remove();
    });
    document.querySelectorAll('a').forEach(a => { if (/quiòsc|kiosque|Tornar/i.test(a.textContent)) a.remove(); });
  }

  // Admin : barre latérale et tableau de bord réduits.
  function adminCommon() {
    const drop = ['/admin/media', '/admin/eveniments', '/admin/maj', '/admin/jocs', '/admin/atudar'];
    document.querySelectorAll('.sidebar a').forEach(a => {
      const p = new URL(a.href).pathname;
      if (drop.includes(p)) a.remove();
      if (/Veire|Vei/.test(a.textContent) && a.classList.contains('sidebar-footer-link')) a.lastChild.textContent = 'Veire lo site';
    });
    document.querySelectorAll('.sidebar a, .sidebar span, .sidebar div').forEach(e => {
      for (const n of e.childNodes) if (n.nodeType === 3 && /Objèctes & tags|Objèctes &amp; tags/.test(n.textContent)) n.textContent = n.textContent.replace(/ & tags/, '');
    });
    document.querySelectorAll('.demo-banner, .demo-ribbon, [class*="demo-badge"]').forEach(e => e.remove());
    const brand = document.querySelector('.sidebar-brand');
    if (brand && !brand.querySelector('.web-badge')) {
      const b = document.createElement('span');
      b.className = 'web-badge'; b.textContent = 'EN LINHA';
      b.style.cssText = 'display:inline-block;margin-top:6px;padding:3px 8px;border-radius:6px;background:#3FA34D;color:#fff;font:800 11px Manrope,sans-serif;letter-spacing:.08em;vertical-align:middle;';
      (brand.querySelector('div, span:last-child') || brand).appendChild(document.createElement('br')); brand.lastElementChild.after(b);
    }
  }
  function adminDashboard() {
    adminCommon();
    document.querySelectorAll('.game-troba_objecte, .dash-frame').forEach(e => e.remove());
    document.querySelectorAll('.card-kicker').forEach(k => { k.textContent = k.textContent.replace('sur la borne', 'sur le site'); });
    document.querySelectorAll('h2, h3').forEach(h => { h.textContent = h.textContent.replace('sus la borne', 'sul site'); });
  }
  function adminEscota() {
    adminCommon();
    const active = document.querySelector('input[name="active"]');
    const lab = active && active.closest('label');
    if (lab) lab.lastChild.textContent = ' Actif (visible dans le jeu)';
    const n = document.createElement('div');
    n.style.cssText = NEW + 'margin:14px 0;padding:12px 14px;border-radius:10px;background:#FFF6E0;';
    n.innerHTML = `<label class="checkbox-label"><input type="checkbox"> <b>Publicar en linha</b></label>
      <div style="font-size:13.5px;opacity:.8;margin-top:6px">À cocher seulement si les droits sont réglés (auteur, interprète ou SACEM).
      Décoché : le fichier reste dans l'admin mais n'est jamais proposé aux joueurs.</div>`;
    if (lab) lab.after(n); else document.querySelector('.form-actions').before(n);
    document.querySelectorAll('textarea').forEach(t => { t.placeholder = t.placeholder.replace('sur la borne', 'dans le jeu'); t.rows = 4; });
    n.scrollIntoView({ block: 'center' });
  }

  // Fausse barre d'adresse au-dessus d'une page admin (maquettes seulement).
  function chrome(url) {
    const bar = document.createElement('div');
    bar.style.cssText = 'position:fixed;left:0;right:0;top:0;height:44px;z-index:99999;background:#F1EEE8;border-bottom:1px solid #D6D0C4;display:flex;align-items:center;gap:10px;padding:0 14px;font:13.5px Manrope,sans-serif;color:#3A302C';
    bar.innerHTML = '<span style="display:flex;gap:6px"><i style="width:12px;height:12px;border-radius:50%;background:#EC6A5E"></i><i style="width:12px;height:12px;border-radius:50%;background:#F4BF4F"></i><i style="width:12px;height:12px;border-radius:50%;background:#61C554"></i></span>'
      + '<span style="flex:1;height:28px;border-radius:8px;background:#fff;border:1px solid #DDD6CA;display:flex;align-items:center;padding:0 12px">🔒&nbsp;' + url + '</span>';
    document.body.appendChild(bar);
    document.body.style.paddingTop = '44px';
    document.querySelectorAll('.sidebar').forEach(s => { if (getComputedStyle(s).position === 'fixed' || getComputedStyle(s).position === 'sticky') s.style.top = '44px'; });
  }

  return { chrome, kiosk, comencar, tropDeMonde, records, adminLogin, adminDashboard, adminEscota };
})();
