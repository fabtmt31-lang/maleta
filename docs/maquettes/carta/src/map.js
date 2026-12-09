// Carte stylisee de Cintegabelle, tracee a la main d'apres une capture osmap.fr
// (donnees (c) les contributeurs d'OpenStreetMap, ODbL). Coordonnees = pixels de la capture.
// viewBox 0 100 1920 935  (rapport 2.053, identique a la zone carte 1232 x 600 du jeu)
const VB = { x: 0, y: 100, w: 1920, h: 935 };

function road(d, w) { return { d, w }; }
const MAIN = [
  road("M860 525 C 900 545 950 562 1000 565 S 1150 575 1300 596 S 1500 588 1620 575 S 1800 555 1930 543", 24),
  road("M860 525 C 842 565 845 615 862 665 S 922 800 982 880 S 1062 990 1100 1040", 22),
  road("M902 545 C 908 600 932 660 962 720 S 1032 860 1072 930 S 1092 980 1102 1000", 20),
  road("M1095 985 C 1130 1005 1160 1022 1195 1040", 22),
];
const MAJOR = [
  road("M520 100 C 620 230 760 380 870 512", 18),            // Route d'Auterive
  road("M565 100 C 470 180 350 280 262 385", 16),            // Av. F. Mitterrand
  road("M915 508 C 1000 472 1080 452 1142 440", 16),         // Bd du Dr Pech
  road("M1282 100 C 1232 230 1182 360 1142 440 C 1112 500 1090 545 1080 572", 16), // Av. du Lauragais
  road("M1142 440 C 1252 412 1352 382 1472 332 C 1602 302 1752 242 1925 160", 15), // Ch. de l'Autan
  road("M1600 572 C 1680 420 1780 262 1882 115", 14),        // Rue du 8 Mai 1945
];
const MINOR = [
  road("M0 335 C 120 352 200 372 262 385 C 350 440 420 520 490 582 C 560 562 620 548 650 548", 12), // Ch. de Ville
  road("M362 302 C 420 380 470 450 522 522", 11),            // Rue Jean Jaures
  road("M870 500 C 800 512 720 528 650 548", 13),            // Ch. du Stade
  road("M650 552 C 652 650 632 760 582 905", 12),
  road("M482 600 C 452 690 422 760 392 832", 11),            // Rue du 19 Mars 1962
  road("M932 508 C 950 380 966 250 986 100", 11),            // Ch. de Planole
  road("M1002 350 C 1040 345 1080 345 1122 352", 9),         // Rue de la Cite
  road("M1002 350 C 990 400 985 440 975 480", 8),
  road("M1332 402 C 1382 442 1442 470 1502 492", 9),         // Impasse Paulet
  road("M1312 140 C 1382 180 1432 210 1462 232", 9),
  road("M1442 772 C 1472 700 1502 650 1530 588", 10),        // Ch. Cantolaouzetto
  road("M1650 600 C 1750 630 1840 660 1925 690", 10),
  road("M932 602 C 962 640 992 672 1012 702 C 1042 762 1072 860 1102 932", 9), // Rue du Calvaire
  road("M862 900 L 922 1040", 9), road("M925 880 L 985 1040", 9),
  road("M502 545 C 540 502 570 472 602 452", 9),             // Rue L. Lajaunie
  road("M1000 208 C 1040 206 1080 205 1110 210", 8),
  road("M1180 640 C 1260 650 1330 660 1400 690", 8),
  road("M1700 300 C 1720 360 1730 420 1740 470", 8),
];

const RESID = [
  "M880 100 L1290 100 L1150 440 L930 505 Z",
  "M1300 100 L1925 100 L1925 540 L1160 570 L1160 445 Z",
  "M1120 600 L1925 556 L1925 682 L1450 770 L1150 830 L1110 700 Z",
  "M262 395 L490 590 L650 560 L600 905 L392 905 L300 640 L0 600 L0 345 Z",
  "M0 100 L515 100 L360 300 L0 330 Z",
  "M860 880 L1000 860 L1090 1040 L840 1040 Z",
];
const OLD = "M868 560 C 862 620 902 720 952 800 S 1042 950 1080 1000 L 1098 990 C 1078 925 1038 850 1000 762 S 918 618 904 552 Z";

function halo(txt, x, y, o = {}) {
  const fs = o.fs || 22, fam = o.fam || "Unbounded", w = o.w || 800, fill = o.fill || "#1C1210";
  const rot = o.rot ? ` transform="rotate(${o.rot} ${x} ${y})"` : "";
  const st = o.style || "";
  return `<text x="${x}" y="${y}"${rot} text-anchor="middle" font-family="${fam}" font-weight="${w}" font-size="${fs}" fill="${fill}" style="${st}" stroke="#FFF8E8" stroke-width="${o.sw || 6}" stroke-linejoin="round" paint-order="stroke">${txt}</text>`;
}
function onPath(id, txt, o = {}) {
  return `<text font-family="Manrope" font-weight="800" font-size="${o.fs || 17}" fill="#1C1210" letter-spacing=".5" dy="6"><textPath href="#${id}" startOffset="${o.at || "50%"}" text-anchor="middle">${txt}</textPath></text>`;
}

function cintaSvg(opts = {}) {
  const r = (list, extra, col) => list.map(x => `<path d="${x.d}" stroke="${col}" stroke-width="${x.w + extra}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>`).join("");
  const all = [...MINOR, ...MAJOR];
  return `<svg viewBox="${VB.x} ${VB.y} ${VB.w} ${VB.h}" preserveAspectRatio="${opts.par || "xMidYMid slice"}" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <pattern id="houses" width="46" height="40" patternUnits="userSpaceOnUse" patternTransform="rotate(-14)">
      <rect width="46" height="40" fill="#EADCB9"/>
      <rect x="5" y="6" width="16" height="12" rx="2" fill="#DCC898"/><rect x="27" y="4" width="13" height="15" rx="2" fill="#DCC898"/>
      <rect x="9" y="25" width="13" height="10" rx="2" fill="#DCC898"/><rect x="28" y="24" width="12" height="11" rx="2" fill="#DCC898"/>
    </pattern>
    <pattern id="dense" width="22" height="18" patternUnits="userSpaceOnUse" patternTransform="rotate(58)">
      <rect width="22" height="18" fill="#D7BF8C"/><rect x="2" y="2" width="18" height="6" fill="#C9AC72"/><rect x="2" y="10" width="18" height="6" fill="#CDB27A"/>
    </pattern>
    <pattern id="crosses" width="26" height="26" patternUnits="userSpaceOnUse">
      <rect width="26" height="26" fill="#A9CC8E"/><path d="M13 7 V19 M8 11 H18" stroke="#7FA866" stroke-width="2.5"/>
    </pattern>
    <pattern id="fields" width="30" height="30" patternUnits="userSpaceOnUse" patternTransform="rotate(30)">
      <rect width="30" height="30" fill="#E4E6BD"/><path d="M0 15 H30" stroke="#D5D8A8" stroke-width="3"/>
    </pattern>
    ${MAIN.map((m, i) => `<path id="mn${i}" d="${m.d}"/>`).join("")}
    ${MAJOR.map((m, i) => `<path id="mj${i}" d="${m.d}"/>`).join("")}
  </defs>
  <rect x="0" y="100" width="1920" height="935" fill="#F3EAD2"/>
  <path d="M0 100 L515 100 L360 300 L0 330 Z" fill="url(#fields)"/>
  <path d="M0 600 L300 640 L392 905 L460 1035 L0 1035 Z" fill="url(#fields)"/>
  ${RESID.slice(0, 4).map(d => `<path d="${d}" fill="url(#houses)"/>`).join("")}
  <path d="${RESID[5]}" fill="url(#houses)"/>
  <!-- verts -->
  <path d="M750 100 L885 100 L892 250 L832 335 L762 240 Z" fill="#B9D7A0"/>
  <path d="M1080 820 C 1300 770 1500 690 1925 630 L1925 770 C 1700 790 1450 870 1220 1040 L1110 1040 Z" fill="#C6DDA4"/>
  <path d="M652 560 L762 560 L802 618 L858 640 L878 760 L940 900 L905 1040 L690 1040 L722 920 L702 760 L662 700 Z" fill="#B3D59A"/>
  <path d="M595 372 L700 300 L792 410 L702 492 Z" fill="url(#crosses)" stroke="#7FA866" stroke-width="3"/>
  <!-- ecoles / college (aplat jaune pale) -->
  <path d="M392 232 L622 322 L565 522 L392 425 Z" fill="#F6E6AE" stroke="#E2C86E" stroke-width="3"/>
  <path d="M90 648 L322 648 L304 895 L90 895 Z" fill="#F6E6AE" stroke="#E2C86E" stroke-width="3"/>
  <path d="M495 590 L645 588 L640 660 L500 662 Z" fill="#F6E6AE" stroke="#E2C86E" stroke-width="3"/>
  <!-- batiments principaux -->
  <g fill="#D7BF8C" stroke="#B89A5E" stroke-width="3">
    <path d="M440 300 L520 300 L520 340 L560 340 L560 420 L500 420 L500 470 L450 470 L450 400 L420 400 Z"/>
    <rect x="110" y="712" width="182" height="40" rx="4"/><rect x="128" y="752" width="40" height="40" rx="4"/>
    <rect x="525" y="598" width="90" height="34" rx="4"/>
  </g>
  <!-- sport -->
  <g fill="#8CC48A" stroke="#5E9A5E" stroke-width="3">
    <ellipse cx="165" cy="850" rx="78" ry="42"/>
    <path d="M610 745 L742 760 L728 902 L598 888 Z"/>
    <path d="M470 900 L640 920 L622 1040 L450 1040 Z"/>
    <path d="M550 664 L640 670 L632 736 L545 730 Z"/>
  </g>
  <g fill="none" stroke="#fff" stroke-width="3" opacity=".85">
    <ellipse cx="165" cy="850" rx="58" ry="26"/>
    <path d="M622 760 L716 771 L704 884 L611 874 Z M613 817 L710 828"/><circle cx="662" cy="822" r="18"/>
    <path d="M590 668 L585 732"/>
  </g>
  <!-- vieille ville -->
  <path d="${OLD}" fill="url(#dense)"/>
  <path d="M788 600 L852 608 L846 662 L784 655 Z" fill="#E6D7B4" stroke="#C8B07C" stroke-width="3"/>
  <!-- eau -->
  <path d="M820 100 C 800 190 840 250 812 320 C 790 380 830 420 840 470" stroke="#6FA9CF" stroke-width="7" fill="none" stroke-linecap="round"/>
  <path d="M700 1040 C 742 990 792 950 832 900" stroke="#6FA9CF" stroke-width="7" fill="none" stroke-linecap="round"/>
  <path d="M1140 1040 C 1262 942 1452 862 1652 822 C 1782 797 1862 772 1925 762 L1925 1040 Z" fill="#8EC5E0" stroke="#5A9CC4" stroke-width="5"/>
  <path d="M1300 1000 C 1420 930 1560 880 1700 860" stroke="#B5DAEE" stroke-width="5" fill="none" stroke-linecap="round" stroke-dasharray="40 30"/>
  <!-- routes : contour encre puis blanc / jaune -->
  ${r(all, 6, "#1C1210")}${r(MAIN, 7, "#1C1210")}
  ${r(all, 0, "#FFFDF6")}${r(MAIN, 0, "#F5C518")}
  <circle cx="642" cy="550" r="22" fill="#FFFDF6" stroke="#1C1210" stroke-width="3"/><circle cx="642" cy="550" r="9" fill="#B3D59A" stroke="#1C1210" stroke-width="2"/>
  <!-- pont -->
  <path d="M1085 975 L1125 1000 M1068 1000 L1108 1025" stroke="#1C1210" stroke-width="5" stroke-linecap="round"/>
  <!-- reperes non-cibles -->
  <g font-family="Manrope">
    <rect x="1030" y="672" width="44" height="44" rx="10" fill="#FFF8E8" stroke="#1C1210" stroke-width="3"/>
    <path d="M1052 680 V708 M1042 690 H1062" stroke="#1C1210" stroke-width="4"/>
    <circle cx="1180" cy="850" r="18" fill="#FFF8E8" stroke="#1C1210" stroke-width="3"/>
    <path d="M1180 836 L1185 850 L1180 864 L1175 850 Z" fill="#B3141C"/>
  </g>
  ${onPath("mn0", "AVENGUDA DE BOLBONA", { at: "24%" })}
  ${onPath("mn0", "AVENGUDA DE CALMONT", { at: "72%" })}
  ${onPath("mj0", "ROTA D'AUTARIBA", { at: "30%", fs: 15 })}
  ${onPath("mj4", "CAMIN DE L'AUTAN", { at: "50%", fs: 14 })}
  ${onPath("mj3", "AV. DEL LAURAGUÉS", { at: "30%", fs: 14 })}
  ${onPath("mj2", "BD DEL DOCTOR PECH", { at: "50%", fs: 13 })}
  <g>
    <rect x="1290" y="580" width="58" height="28" rx="6" fill="#1C1210"/><text x="1319" y="600" text-anchor="middle" font-family="Unbounded" font-weight="800" font-size="16" fill="#F5C518">D35</text>
    <rect x="660" y="283" width="58" height="28" rx="6" fill="#1C1210"/><text x="689" y="303" text-anchor="middle" font-family="Unbounded" font-weight="800" font-size="16" fill="#F5C518">D35</text>
  </g>
  ${halo("Arièja", 1560, 955, { fs: 40, fill: "#2F6E97", rot: -18, style: "font-style:italic" })}
  ${halo("Parc Rivals", 800, 980, { fs: 22, fill: "#3E6B2A" })}
  ${halo("Estadi", 665, 830, { fs: 17, fill: "#2F5E2F" })}
  ${halo("Cementèri", 695, 405, { fs: 16, fill: "#3E6B2A" })}
  ${halo("Glèisa", 1052, 745, { fs: 16 })}
  ${halo("Taula d'orientacion", 1180, 895, { fs: 14 })}
  ${halo("Pont", 1150, 975, { fs: 16 })}
  ${halo("Plaça Mistral", 818, 690, { fs: 13 })}
  ${halo("Cintagabèla", 1700, 160, { fs: 34, sw: 8 })}
  <g transform="translate(1850 420)">
    <circle r="40" fill="#FFF8E8" stroke="#1C1210" stroke-width="4"/>
    <path d="M0 -30 L10 0 L0 30 L-10 0 Z" fill="#1C1210"/><path d="M0 -30 L10 0 L-10 0 Z" fill="#B3141C"/>
    <text y="-46" text-anchor="middle" font-family="Unbounded" font-weight="800" font-size="18" fill="#1C1210" stroke="#FFF8E8" stroke-width="5" paint-order="stroke">N</text>
  </g>
  ${opts.noCredit ? "" : `<text x="1905" y="1024" text-anchor="end" font-family="Manrope" font-weight="700" font-size="15" fill="#1C1210" opacity=".7" stroke="#F3EAD2" stroke-width="4" paint-order="stroke">© les contributeurs d'OpenStreetMap · tracé provisoire</text>`}
  </svg>`;
}

// Position ecran d'un point de la capture dans une boite W x H (preserveAspectRatio slice).
function mapPos(x, y, W, H) {
  const s = Math.max(W / VB.w, H / VB.h);
  const ox = (W - VB.w * s) / 2, oy = (H - VB.h * s) / 2;
  return [ox + (x - VB.x) * s, oy + (y - VB.y) * s];
}
