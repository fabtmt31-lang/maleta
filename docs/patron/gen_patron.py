#!/usr/bin/env python3
"""Génère le patron de l'habillage (docs/patron/patron-maleta.html).

Toutes les cotes sont en millimètres. Chaque pièce est décrite par ses
dimensions et une liste de repères (perçages, découpes, marquages) ; le
script dessine la pièce à l'échelle, ses cotes d'ensemble et un tableau
des repères. La page HTML s'imprime en A4 paysage (marges 0, échelle
100 %) ; le PDF voisin en est l'impression.

    python3 docs/patron/gen_patron.py
"""
import math
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "patron-maleta.html")

INK = "#1d1d1b"
CUT = "#c0392b"      # à découper / percer
MARK = "#2471a3"     # à tracer, pièce rapportée, pas de découpe
DIM = "#555"
FILL = "#f3ead9"     # contreplaqué
FILL18 = "#ead9bd"
FILLM = "#e8eef2"    # métal / plexi


def f(v):
    """Nombre court : 12, 12.5, 12.25."""
    if abs(v - round(v)) < 1e-6:
        return str(int(round(v)))
    return ("%.2f" % v).rstrip("0").rstrip(".")


# ---------------------------------------------------------------- dessin
class Draw:
    """Une pièce dessinée à l'échelle. Coordonnées pièce : origine en bas à
    gauche, x vers la droite, y vers le haut (comme sur le tableau)."""

    def __init__(self, w, h, scale, ml=12, mr=6, mt=6, mb=12):
        self.w, self.h, self.s = w, h, scale
        self.k = 1.0 / scale          # 1 mm sur papier, en mm pièce
        self.ml, self.mr, self.mt, self.mb = (m * self.k for m in (ml, mr, mt, mb))
        self.el = []

    def X(self, x):
        return x

    def Y(self, y):
        return self.h - y

    # primitives -----------------------------------------------------
    def rect(self, x, y, w, h, stroke=INK, fill="none", sw=0.3, dash=None, rx=0):
        d = ' stroke-dasharray="%s"' % " ".join(f(v * self.k) for v in dash) if dash else ""
        self.el.append('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" stroke="%s" stroke-width="%s"%s/>'
                       % (f(x), f(self.Y(y + h)), f(w), f(h), f(rx), fill, stroke, f(sw * self.k), d))

    def circle(self, x, y, d, stroke=CUT, fill="#fff", sw=0.3, dash=None):
        da = ' stroke-dasharray="%s"' % " ".join(f(v * self.k) for v in dash) if dash else ""
        self.el.append('<circle cx="%s" cy="%s" r="%s" fill="%s" stroke="%s" stroke-width="%s"%s/>'
                       % (f(x), f(self.Y(y)), f(d / 2), fill, stroke, f(sw * self.k), da))
        # croix de centre
        c = max(d / 2 + 1.2 * self.k, 2 * self.k)
        self.line(x - c, y, x + c, y, stroke=stroke, sw=0.12)
        self.line(x, y - c, x, y + c, stroke=stroke, sw=0.12)

    def line(self, x1, y1, x2, y2, stroke=INK, sw=0.25, dash=None):
        da = ' stroke-dasharray="%s"' % " ".join(f(v * self.k) for v in dash) if dash else ""
        self.el.append('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-width="%s"%s/>'
                       % (f(x1), f(self.Y(y1)), f(x2), f(self.Y(y2)), stroke, f(sw * self.k), da))

    def path(self, d, stroke=INK, fill="none", sw=0.3):
        self.el.append('<path d="%s" fill="%s" stroke="%s" stroke-width="%s"/>' % (d, fill, stroke, f(sw * self.k)))

    def text(self, x, y, s, size=2.4, color=INK, anchor="middle", weight="normal", rot=0, italic=False):
        tr = ' transform="rotate(%s %s %s)"' % (rot, f(x), f(self.Y(y))) if rot else ""
        st = ' font-style="italic"' if italic else ""
        self.el.append('<text x="%s" y="%s" font-size="%s" fill="%s" text-anchor="%s" font-weight="%s" dominant-baseline="middle"%s%s>%s</text>'
                       % (f(x), f(self.Y(y)), f(size * self.k), color, anchor, weight, st, tr, s))

    def marker(self, x, y, n, dx=4, dy=4):
        """Numéro de repère, décalé de (dx, dy) mm papier."""
        mx, my = x + dx * self.k, y + dy * self.k
        self.line(x, y, mx, my, stroke=MARK, sw=0.15)
        self.el.append('<circle cx="%s" cy="%s" r="%s" fill="#fff" stroke="%s" stroke-width="%s"/>'
                       % (f(mx), f(self.Y(my)), f(1.9 * self.k), MARK, f(0.25 * self.k)))
        self.text(mx, my, str(n), size=2.3, color=MARK, weight="bold")

    def dimh(self, x1, x2, y, off=-7, label=None, size=2.3):
        """Cote horizontale entre x1 et x2, à off mm papier sous y."""
        yy = y + off * self.k
        self.line(x1, y, x1, yy - 1.2 * self.k * (1 if off < 0 else -1), stroke=DIM, sw=0.12)
        self.line(x2, y, x2, yy - 1.2 * self.k * (1 if off < 0 else -1), stroke=DIM, sw=0.12)
        self._arrowline(x1, yy, x2, yy)
        self.text((x1 + x2) / 2, yy + 1.6 * self.k, label or f(abs(x2 - x1)), size=size, color=DIM)

    def dimv(self, y1, y2, x, off=-7, label=None, size=2.3):
        xx = x + off * self.k
        s = 1 if off < 0 else -1
        self.line(x, y1, xx - 1.2 * self.k * s, y1, stroke=DIM, sw=0.12)
        self.line(x, y2, xx - 1.2 * self.k * s, y2, stroke=DIM, sw=0.12)
        self._arrowline(xx, y1, xx, y2)
        self.text(xx - 1.6 * self.k, (y1 + y2) / 2, label or f(abs(y2 - y1)), size=size, color=DIM, rot=-90)

    def _arrowline(self, x1, y1, x2, y2):
        self.line(x1, y1, x2, y2, stroke=DIM, sw=0.15)
        L = math.hypot(x2 - x1, y2 - y1) or 1
        ux, uy = (x2 - x1) / L, (y2 - y1) / L
        a = 1.4 * self.k
        for (px, py, sx) in ((x1, y1, 1), (x2, y2, -1)):
            p1 = (px + sx * (ux * a - uy * a * 0.35), py + sx * (uy * a + ux * a * 0.35))
            p2 = (px + sx * (ux * a + uy * a * 0.35), py + sx * (uy * a - ux * a * 0.35))
            self.el.append('<path d="M%s %s L%s %s L%s %s Z" fill="%s"/>' % (
                f(px), f(self.Y(py)), f(p1[0]), f(self.Y(p1[1])), f(p2[0]), f(self.Y(p2[1])), DIM))

    def svg(self):
        x0, y0 = -self.ml, -self.mt
        W = self.w + self.ml + self.mr
        H = self.h + self.mt + self.mb
        return ('<svg xmlns="http://www.w3.org/2000/svg" width="%smm" height="%smm" viewBox="%s %s %s %s" '
                'font-family="Helvetica, Arial, sans-serif">%s</svg>'
                % (f(W * self.s), f(H * self.s), f(x0), f(y0), f(W), f(H), "".join(self.el)))


# ---------------------------------------------------------------- pièces
def feat_detail(ft):
    t = ft[0]
    if t == "hole":
        _, pts, d = ft[:3]
        return "Ø %s — %s" % (f(d), " ; ".join("(%s, %s)" % (f(x), f(y)) for x, y in pts))
    if t in ("cut", "mark", "part", "rcut"):
        x, y, w, h = ft[1:5]
        return "%s × %s — x %s → %s, y %s → %s" % (f(w), f(h), f(x), f(x + w), f(y), f(y + h))
    return ""


def draw_piece(p, scale, extra=None, fill=FILL, ml=12, mb=12, mr=6, mt=6):
    """p : dict(w, h, feats=[(type, ..., num, desc, opts)])."""
    D = Draw(p["w"], p["h"], scale, ml=ml, mb=mb, mr=mr, mt=mt)
    D.rect(0, 0, p["w"], p["h"], fill=fill, sw=0.4)
    for zone in p.get("bands", []):        # bandes grisées (ex. cornières)
        x, y, w, h, col = zone
        D.rect(x, y, w, h, stroke="none", fill=col, sw=0)
    if p.get("cornieres"):
        c = 25
        D.rect(c, c, p["w"] - 2 * c, p["h"] - 2 * c, stroke="#999", sw=0.12, dash=(1.2, 1.2))
    for ft in p["feats"]:
        t = ft[0]
        opts = ft[-1] if isinstance(ft[-1], dict) else {}
        if t == "hole":
            pts, d, n = ft[1], ft[2], ft[3]
            for i, (x, y) in enumerate(pts):
                D.circle(x, y, d, stroke=opts.get("stroke", CUT), dash=opts.get("dash"),
                         fill=opts.get("fill", "#fff"))
            if n is not None:
                mx, my = pts[0]
                dx, dy = opts.get("m", (3.5, 3.5))
                D.marker(mx + (d / 2) * 0.7, my + (d / 2) * 0.7, n, dx, dy)
        elif t in ("cut", "mark", "part", "rcut"):
            x, y, w, h, n = ft[1:6]
            if t == "cut":
                D.rect(x, y, w, h, stroke=CUT, fill="#fff", sw=0.3)
            elif t == "rcut":
                D.rect(x, y, w, h, stroke=CUT, fill="#fff", sw=0.3, rx=opts.get("r", 10))
            elif t == "mark":
                D.rect(x, y, w, h, stroke=MARK, fill="none", sw=0.22, dash=(1.5, 1))
            else:
                D.rect(x, y, w, h, stroke=MARK, fill=opts.get("fill", "rgba(36,113,163,.10)"), sw=0.2, dash=(1.5, 1))
            if opts.get("label"):
                D.text(x + w / 2, y + h / 2, opts["label"], size=opts.get("ls", 2.1), color=opts.get("lc", MARK))
            if n is not None:
                dx, dy = opts.get("m", (3.5, 3.5))
                ax, ay = opts.get("at", (x + w, y + h))
                D.marker(ax, ay, n, dx, dy)
    D.dimh(0, p["w"], 0, off=-6)
    D.dimv(0, p["h"], 0, off=-6)
    for e in p.get("dims", []):
        if e[0] == "h":
            D.dimh(*e[1:])
        else:
            D.dimv(*e[1:])
    if extra:
        extra(D)
    return D.svg()


def table(rows, head=("Rep.", "Élément", "Cotes depuis l'origine (x, y)"), cls="tb"):
    h = "".join("<th>%s</th>" % c for c in head)
    b = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % c for c in r) for r in rows)
    return '<table class="%s"><tr>%s</tr>%s</table>' % (cls, h, b)


def feat_rows(p):
    rows = []
    for ft in p["feats"]:
        t = ft[0]
        n = ft[3] if t == "hole" else ft[5]
        desc = ft[4] if t == "hole" else ft[6]
        if n is None or desc is None:
            continue
        rows.append(('<b class="m">%s</b>' % n, desc, feat_detail(ft)))
    return rows


# ---------------------------------------------------------------- mise en page
pages = []


def page(title, body, scale_txt="cotes en mm"):
    pages.append((title, body, scale_txt))


def at(x, y, html, w=None, cls=""):
    st = "left:%smm;top:%smm;" % (f(x), f(y))
    if w:
        st += "width:%smm;" % f(w)
    return '<div class="a %s" style="%s">%s</div>' % (cls, st, html)


def ptitle(rep, name, sub):
    return '<div class="pt"><span class="rep">%s</span> %s <span class="sub">%s</span></div>' % (rep, name, sub)


LEG = ('<div class="leg"><span style="color:%s">━ rouge</span> à découper / percer · '
       '<span style="color:%s">┅ bleu</span> à tracer, pièce rapportée · '
       '<span style="color:#999">┅ gris</span> limite des cornières (25 mm) · '
       'origine (0, 0) = coin <b>bas gauche</b> du dessin</div>' % (CUT, MARK))


# ================================================================ PIÈCES
# --- caisson (bas) -------------------------------------------------------
B1 = dict(w=620, h=460, cornieres=True, feats=[
    ("hole", [(50, 50), (570, 50), (50, 370), (570, 370)], 4, 1,
     "Avant-trous des 4 pieds Ø 30 (percer par-dessous)", {"m": (4, 3)}),
    ("hole", [(80, 415), (540, 415)], 6.5, 2,
     "Pivots des béquilles : boulon M6 tête bombée + rondelles + écrou frein", {"m": (4, -5)}),
    ("part", 432, 31, 179, 184, 3, "Emplacement du M920q (sur 2 cales B11)",
     {"label": "M920q", "m": (-5, 3), "at": (432, 215)}),
    ("part", 447, 33, 20, 180, None, None, {"fill": "rgba(36,113,163,.25)"}),
    ("part", 577, 33, 20, 180, 4, "Cales PC B11 180×20×20, vissées par-dessous",
     {"fill": "rgba(36,113,163,.25)", "m": (-6, -4), "at": (577, 120)}),
    ("part", 40, 250, 300, 60, 5, "Multiprise (vis ou adhésif double face)",
     {"label": "multiprise", "m": (4, 3)}),
    ("part", 200, 160, 100, 60, 6, "Carte encodeur Zero Delay (embases adhésives)",
     {"label": "encodeur", "m": (4, 3)}),
    ("part", 60, 395, 210, 40, 7, "Béquille rangée (dessous) — tourne de 90° vers l'arrière",
     {"label": "béquille (dessous)", "ls": 1.9, "m": (4, 2), "fill": "none"}),
    ("part", 350, 395, 210, 40, None, None, {"label": "béquille (dessous)", "ls": 1.9, "fill": "none"}),
])

B2 = dict(w=620, h=141, cornieres=True, feats=[
    ("cut", 242.5, 22, 135, 80, 1,
     "Découpe de la poignée encastrée (à reprendre sur la poignée achetée, cuvette ≤ 35 mm de profondeur)",
     {"label": "poignée", "m": (4, 3)}),
    ("mark", 97.5, 86, 45, 55, 2, "Fermeture papillon, partie levier (gabarit du fabricant), axes x 120 et 500",
     {"m": (4, -3), "at": (142.5, 113)}),
    ("mark", 477.5, 86, 45, 55, None, None, {}),
])

B3 = dict(w=620, h=141, cornieres=True, feats=[
    ("cut", 547.5, 126, 25, 15, 1, "Encoche de passage des câbles de l'écran (bord haut)",
     {"m": (-9, -4), "at": (547.5, 133)}),
    ("part", 9, 111, 602, 18, 2, "Bandeau B6 collé-vissé (dessus à 129, au ras du plateau)",
     {"label": "bandeau B6", "m": (4, -5), "at": (300, 111)}),
    ("mark", 10, 135, 600, 6, 3, "Charnière piano 600 du couvercle, sur la face extérieure",
     {"m": (4, 4), "at": (100, 141)}),
])

B4 = dict(w=442, h=141, cornieres=True, feats=[
    ("hole", [(141, 66)], 72, 1, "Ventilateur 80 mm (sortie d'air), grille à l'extérieur", {"m": (6, 4)}),
    ("hole", [(141 - 35.75, 66 - 35.75), (141 + 35.75, 66 - 35.75), (141 - 35.75, 66 + 35.75), (141 + 35.75, 66 + 35.75)],
     4.3, 2, "Vis du ventilateur M4 (entraxe 71,5)", {"m": (-3, 5)}),
    ("part", 30, 108, 397, 15, 3, "Tasseau B10 15×15 (dessus à 123 : appui du plateau)",
     {"m": (4, -5), "at": (300, 108)}),
    ("mark", 40, 85, 40, 20, 4, "Compas (partie caisson) : position exacte selon la notice",
     {"label": "compas", "ls": 1.8, "m": (-3, -6), "at": (60, 85)}),
])

B5 = dict(w=442, h=141, cornieres=True, feats=[
    ("cut", 22, 19, 184, 37, 1, "Fenêtre du M920q (façade affleurante : 2 USB + jack)",
     {"label": "fenêtre M920q", "m": (4, 3)}),
    ("mark", 14, 10, 200, 55, 2, "Volet B13 205×55×3 + charnière 200 en haut + 2 aimants Ø 8",
     {"m": (4, -3), "at": (214, 40)}),
    ("cut", 358, 66, 48, 28, 3, "Embase IEC C14 interrupteur + fusible (découpe à reprendre sur l'embase)",
     {"label": "IEC", "m": (-5, -5), "at": (358, 66)}),
    ("part", 15, 108, 397, 15, 4, "Tasseau B10 15×15 (dessus à 123)",
     {"m": (4, -6), "at": (250, 108)}),
    ("mark", 362, 100, 40, 20, None, None, {"label": "compas", "ls": 1.8}),
])

B6 = dict(w=602, h=30, feats=[
    ("cut", 536, 18, 30, 12, 1, "Fente de passage des câbles (côté arrière), axe x 551", {"m": (-6, 4), "at": (536, 30)}),
    ("mark", 11, 0, 580, 3, 2, "Charnière piano 580 du plateau (bord avant, dessus)", {"m": (4, -4), "at": (200, 0)}),
])

B7 = dict(w=600, h=410, feats=[
    ("hole", [(90, 52)], 24, 1, "Manche : trou du fût Ø 24 (vis de platine : reporter depuis la platine)", {"m": (-5, 6)}),
    ("hole", [(190, 52), (235, 52), (300, 52), (345, 52)], 28, 2,
     "Boutons 1 à 4 (vert, rouge, jaune, bleu), boutons à visser 30 mm", {"m": (-4, 6)}),
    ("hole", [(235, 132), (300, 132)], 24, 3, "Select (gauche) et Start (droite), boutons 24 mm", {"m": (-4, 6)}),
    ("rcut", 230, 315, 140, 80, 4, "Ouverture du bac à cartes, angles r 10", {"r": 10, "m": (4, 3)}),
    ("hole", [(575, 25)], 22, 5, "Trou de doigt pour soulever le plateau", {"m": (-5, 6)}),
    ("mark", 410, 65, 140, 110, 6, "Zone NFC « pose la carte ici » (marquage, pas de découpe) ; "
     "fenêtre LED Ø 6 à placer d'après le lecteur ; lamage 90×70×3 dessous si besoin",
     {"label": "zone NFC", "m": (4, 3)}),
    ("hole", [(40, 8), (560, 8)], 8, 7, "2 aimants Ø 8 sous le chant avant (contre-plaques sur le tasseau)",
     {"m": (5, 5), "stroke": MARK, "dash": (1, 0.8)}),
    ("mark", 0, 0, 600, 98, None, None, {}),
    ("mark", 10, 406, 580, 4, 8, "Charnière piano 580 (bord arrière, vers le bandeau B6)", {"m": (4, 4), "at": (450, 410)}),
])

# --- couvercle -------------------------------------------------------------
def cross_path(cx, cy, R, D):
    """Croix occitane simplifiée (4 bras, 12 pommeaux)."""
    a0, a1, n = 0.10 * R, 0.52 * R, 0.16 * R
    pts = []
    out = ""
    for i in range(4):
        th = i * math.pi / 2
        c, s = math.cos(th), math.sin(th)
        rot = lambda x, y: (cx + x * c - y * s, D.Y(cy + x * s + y * c))
        seq = [("M" if i == 0 else "L", [(a0, -a0)]),
               ("Q", [(0.62 * R, -a0 * 1.1), (R, -a1)]),
               ("Q", [(R - 2 * n, -a1 / 2), (R, 0)]),
               ("Q", [(R - 2 * n, a1 / 2), (R, a1)]),
               ("Q", [(0.62 * R, a0 * 1.1), (a0, a0)])]
        for cmd, ps in seq:
            out += cmd + " ".join("%s %s" % (f(round(rot(*p)[0], 2)), f(round(rot(*p)[1], 2))) for p in ps) + " "
        for (x, y) in ((R, -a1), (R, 0), (R, a1)):
            pts.append(rot(x + 0.05 * R, y * 1.05))
    out += "Z"
    D.path(out, stroke="#b8860b", fill="rgba(212,160,23,.35)", sw=0.3)
    for (x, y) in pts:
        D.el.append('<circle cx="%s" cy="%s" r="%s" fill="rgba(212,160,23,.5)" stroke="#b8860b" stroke-width="%s"/>'
                    % (f(round(x, 2)), f(round(y, 2)), f(0.055 * R), f(0.2 * D.k)))


L1 = dict(w=620, h=460, cornieres=True, feats=[
    ("mark", 130, 80, 360, 360, 1, "Croix occitane Ø 360 (vinyle ou peinture), centre (310, 260)",
     {"m": (4, 3)}),
    ("mark", 160, 30, 300, 36, 2, "Bandeau de texte « LA MALETA OCCITANA »", {"m": (4, 3)}),
])

L2 = dict(w=620, h=91, cornieres=True, feats=[
    ("mark", 97.5, 0, 45, 30, 1, "Fermeture papillon, partie gâche (en face du levier), axes x 120 et 500",
     {"m": (4, 3), "at": (142.5, 30)}),
    ("mark", 477.5, 0, 45, 30, None, None, {}),
])

L3 = dict(w=620, h=91, cornieres=True, feats=[
    ("cut", 547.5, 0, 25, 15, 1, "Encoche des câbles (bord de la feuillure, en face de celle de B3)",
     {"m": (-9, 5), "at": (547.5, 8)}),
    ("part", 80, 20, 160, 71, 2, "Berceaux L8 (collés-vissés au fond et au dessus)",
     {"label": "L8", "m": (4, 3)}),
    ("part", 380, 20, 160, 71, None, None, {"label": "L8"}),
    ("mark", 10, 0, 600, 6, 3, "Charnière piano 600 sur la face extérieure", {"m": (4, -4), "at": (150, 0)}),
])

L4 = dict(w=442, h=91, cornieres=True, feats=[
    ("part", 110.5, 73, 40, 18, 1, "Traverses L6 (vissées à travers le côté)", {"m": (3, 4), "at": (150.5, 91)}),
    ("part", 210.5, 73, 40, 18, None, None, {}),
    ("part", 105.5, 20, 150, 53, 2, "Cale latérale L9 150×53×30", {"label": "L9", "m": (4, -4), "at": (255.5, 20)}),
    ("part", 343, 20, 18, 71, 3, "Traverse haute L7", {"m": (4, 3), "at": (361, 91)}),
    ("mark", 30, 30, 40, 20, 4, "Compas (partie couvercle) : selon la notice", {"label": "compas", "ls": 1.8,
                                                                               "m": (-3, 5), "at": (50, 50)}),
])

L5 = dict(w=442, h=91, cornieres=True, feats=[
    ("part", 291.5, 73, 40, 18, 1, "Traverses L6", {"m": (-6, 4), "at": (291.5, 91)}),
    ("part", 191.5, 73, 40, 18, None, None, {}),
    ("part", 186.5, 20, 150, 53, 2, "Cale latérale L9", {"label": "L9", "m": (-6, -4), "at": (186.5, 20)}),
    ("part", 81, 20, 18, 71, 3, "Traverse haute L7", {"m": (-6, 3), "at": (81, 91)}),
    ("mark", 372, 30, 40, 20, None, None, {"label": "compas", "ls": 1.8}),
])

C1 = dict(w=600, h=356, feats=[
    ("cut", 34.5, 31, 531, 301, 1, "Fenêtre (= zone d'image 531×299 + 2 : à reprendre sur l'écran)",
     {"label": "fenêtre", "m": (4, 3)}),
    ("mark", 28.5, 25, 543, 313, 2, "Feuillure au dos : 6 mm de large, 3 mm de profondeur (défonceuse)",
     {"m": (-6, -4), "at": (28.5, 25)}),
    ("cut", 270, 341, 60, 15, 3, "Encoche de doigt (bord haut)", {"m": (4, 3), "at": (330, 356)}),
    ("hole", [(150, 6), (450, 6), (6, 178), (594, 178), (100, 350), (233, 350), (367, 350), (500, 350)], 10, 4,
     "8 aimants néodyme Ø 10×3, au dos, affleurants", {"m": (3, 4)}),
    ("hole", [(100, 6), (500, 6)], 8, 5, "2 ergots : tourillons Ø 8, dépassant de 10 au dos", {"m": (-2, 5)}),
])

# ---------------------------------------------------------------- PAGE 1 : dimensions générales
def overall():
    out = []
    s = 1 / 10.0
    # --- face fermée
    D = Draw(620, 275, s, ml=12, mb=12, mt=6, mr=6)
    D.rect(0, 0, 18, 25, fill="#444", sw=0.2)      # pieds
    D.rect(602, 0, 18, 25, fill="#444", sw=0.2)
    D.rect(0, 25, 620, 150, fill=FILL, sw=0.4)
    D.rect(0, 175, 620, 100, fill=FILL18, sw=0.4)
    D.rect(242.5, 25 + 9 + 22, 135, 80, fill="#ddd", sw=0.25)
    for x in (120, 500):
        D.rect(x - 20, 160, 40, 30, fill="#bbb", sw=0.25)
    D.text(310, 225, "couvercle (100)", size=2.4)
    D.text(150, 140, "caisson (150)", size=2.4)
    D.dimh(0, 620, 0, off=-6)
    D.dimv(0, 275, 0, off=-6)
    D.dimv(25, 175, 620, off=6, label="150")
    D.dimv(175, 275, 620, off=6, label="100")
    out.append(at(12, 22, '<div class="pt">Face avant, fermée <span class="sub">éch. 1:10</span></div>' + D.svg()))
    # --- côté fermé
    D = Draw(460, 275, s, ml=12, mb=12, mt=6, mr=10)
    D.rect(25, 0, 30, 25, fill="#444", sw=0.2)
    D.rect(405, 0, 30, 25, fill="#444", sw=0.2)
    D.rect(0, 25, 460, 150, fill=FILL, sw=0.4)
    D.rect(0, 175, 460, 100, fill=FILL18, sw=0.4)
    D.rect(9 + 22, 25 + 9 + 19, 184, 37, fill="#333", sw=0.2)
    D.rect(9 + 14, 25 + 9 + 10, 200, 55, stroke=MARK, sw=0.2, dash=(1, 1))
    D.rect(9 + 358, 25 + 9 + 66, 48, 28, fill="#333", sw=0.2)
    D.text(20, 225, "← avant", size=2.2, anchor="start")
    D.text(230, 225, "PC + IEC", size=2, color="#666")
    D.dimh(0, 460, 0, off=-6)
    D.dimv(0, 275, 460, off=8, label="275 (250 sans pieds)")
    out.append(at(105, 22, '<div class="pt">Côté droit, fermée <span class="sub">éch. 1:10</span></div>' + D.svg()))
    # --- dessus
    D = Draw(620, 460, s, ml=12, mb=12, mt=6, mr=6)
    D.rect(0, 0, 620, 460, fill=FILL18, sw=0.4)
    cross_path(310, 260, 180, D)
    D.text(310, 48, "LA MALETA OCCITANA", size=2.4, weight="bold")
    D.text(310, -18, "avant (poignée)", size=2.1, color="#666")
    D.dimh(0, 620, 0, off=-6)
    D.dimv(0, 460, 0, off=-6)
    out.append(at(12, 74, '<div class="pt">Dessus <span class="sub">éch. 1:10</span></div>' + D.svg()))
    # --- ouverte, de côté (avant à gauche)
    th = math.radians(-100)

    def lid(ly, lz):  # repère du couvercle → (u depuis l'avant, v depuis la table)
        y = 150 + ly * math.cos(th) - lz * math.sin(th)
        z = -230 + ly * math.sin(th) + lz * math.cos(th)
        return (230 - z, y + 25)

    s = 1 / 8.0
    D = Draw(640, 630, s, ml=18, mb=12, mt=8, mr=14)
    D.rect(30, 0, 30, 25, fill="#444", sw=0.2)
    D.rect(400, 0, 30, 25, fill="#444", sw=0.2)
    D.rect(415 - 20, 7, 210, 18, fill="#8a6d3b", sw=0.2)     # béquille dépliée
    D.rect(585, 0, 30, 7, fill="#333", sw=0.2)
    D.rect(0, 25, 460, 150, fill=FILL, sw=0.4)
    D.rect(10, 163, 410, 2, fill="#9ab", sw=0.1)               # plateau
    D.rect(55, 165, 8, 30, fill="#c33", sw=0.1)                # manche
    D.circle(59, 200, 30, stroke="#900", fill="#c33")

    def poly(pts, **kw):
        d = "M" + " L".join("%s %s" % (f(round(u, 2)), f(round(D.Y(v), 2))) for u, v in pts) + " Z"
        D.path(d, **kw)

    poly([lid(0, 0), lid(100, 0), lid(100, 460), lid(0, 460)], fill=FILL18, sw=0.4)
    poly([lid(25, 27), lid(70, 27), lid(70, 352), lid(25, 352)], fill="#333", sw=0.2)
    poly([lid(11, 10), lid(20, 10), lid(20, 366), lid(11, 366)], fill="#c9a66b", sw=0.2)
    cu, cv = lid(47, 189.5)
    D.circle(cu, cv, 10, stroke="#d4a017", fill="#fff")
    D.text(cu - 14 / s * 0.1, cv + 2, "", size=2)
    # compas
    a, b = (440, 25 + 120), lid(35, 60)
    D.line(a[0], a[1], b[0], b[1], stroke="#777", sw=0.5)
    top = max(lid(ly, lz)[1] for ly in (0, 100) for lz in (0, 460))
    back = max(lid(ly, lz)[0] for ly in (0, 100) for lz in (0, 460))
    D.dimh(0, back, 0, off=-6, label="%s" % f(round(back)))
    D.dimh(0, 460, 25, off=-3.5, label="460", size=2)
    D.dimv(0, top, back, off=6, label="%s" % f(round(top)))
    D.dimv(0, cv, 0, off=-6, label="%s" % f(round(cv)))
    D.dimv(0, 165, 0, off=-13, label="165")
    D.text(cu + 2 / s * 0.6, cv, "centre écran", size=2, anchor="start", color="#8a6d00")
    D.text(80, 210, "manche", size=2, anchor="start", color="#456")
    D.text(470, 40, "béquille dépliée", size=2, anchor="start", color="#6b4f1d")
    D.text(250, 520, "couvercle ouvert à 100°", size=2.2, color="#555")
    out.append(at(176, 22, '<div class="pt">Ouverte, de côté (avant à gauche) <span class="sub">éch. 1:8</span></div>' + D.svg()))
    rows = [
        ("Fermée (sans pieds)", "620 × 460 × 250"),
        ("Fermée, sur ses pieds", "620 × 460 × 275"),
        ("Ouverte, sur ses pieds", "620 de large × %s de profondeur × %s de haut" % (f(round(back)), f(round(top)))),
        ("Hauteur du plateau (surface)", "≈ 165 au-dessus de la table"),
        ("Centre de l'écran", "≈ %s au-dessus de la table" % f(round(cv))),
        ("Béquilles dépliées", "dépassent de 145 derrière le caisson"),
        ("Poids estimé", "≈ 12 à 13 kg avec l'écran"),
        ("Contreplaqué", "peuplier 9 mm (caisse), 18 mm (renforts), 6 mm (plateau)"),
    ]
    out.append(at(105, 74, table(rows, head=("Dimensions générales", "mm")), w=66))
    return "".join(out)


page("Dimensions générales", overall(), "cotes en mm")

# ---------------------------------------------------------------- PAGE 2 : liste de débit
debit = [
    ("B1", "Fond du caisson", 1, "620 × 460", "CP 9"),
    ("B2", "Face avant du caisson", 1, "620 × 141", "CP 9"),
    ("B3", "Face arrière du caisson", 1, "620 × 141", "CP 9"),
    ("B4", "Côté gauche du caisson", 1, "442 × 141", "CP 9"),
    ("B5", "Côté droit du caisson", 1, "442 × 141", "CP 9"),
    ("B6", "Bandeau arrière (charnière du plateau)", 1, "602 × 30", "CP 18"),
    ("B7", "Plateau", 1, "600 × 410", "CP 6"),
    ("B8", "Plexi du plateau (mêmes perçages)", 1, "598 × 408", "PMMA 2"),
    ("B9", "Tasseau avant (appui du plateau)", 1, "602 × 15 × 15", "sapin"),
    ("B10", "Tasseaux latéraux", 2, "397 × 15 × 15", "sapin"),
    ("B11", "Cales du PC", 2, "180 × 20 × 20", "sapin"),
    ("B12", "Béquilles", 2, "210 × 40", "CP 18 ou hêtre"),
    ("B13", "Volet de la fenêtre PC", 1, "205 × 55", "CP bouleau 3"),
    ("B14", "Bac à cartes : longs / courts / fond", "2 / 2 / 1", "170×35 / 80×35 / 170×110", "15 / 15 / CP 6"),
    ("L1", "Dessus du couvercle", 1, "620 × 460", "CP 9"),
    ("L2", "Face avant du couvercle", 1, "620 × 91", "CP 9"),
    ("L3", "Face arrière du couvercle", 1, "620 × 91", "CP 9"),
    ("L4 / L5", "Côtés du couvercle", 2, "442 × 91", "CP 9"),
    ("L6", "Traverses VESA (inserts M6)", 2, "602 × 40", "CP 18"),
    ("L7", "Traverse haute", 1, "602 × 71", "CP 18"),
    ("L8", "Berceaux (appui bas de l'écran)", 2, "160 × 71", "CP 18"),
    ("L9", "Cales latérales de l'écran", 2, "150 × 53 × 30", "bois massif"),
    ("L10", "Fronton (bandeau décoré)", 1, "602 × 80", "CP bouleau 3"),
    ("L11", "Plaque VESA", 1, "300 × 200", "alu 3"),
    ("C1", "Cadre avant amovible", 1, "600 × 356", "CP 9"),
    ("C2", "Plexi de l'écran (en feuillure)", 1, "541 × 311", "PMMA 3"),
]
quinc = [
    ("Charnières piano", "600 (couvercle), 580 (plateau), 200 (volet)"),
    ("Compas de couvercle", "2, verrouillables à 100° (charge ≥ 5 kg)"),
    ("Fermetures papillon", "2, avec gâches"),
    ("Poignée encastrée", "1 (découpe ≈ 135 × 80)"),
    ("Cornières alu 25 × 25", "≈ 5,3 m ; 8 coins boule"),
    ("Profilé d'emboîtement mâle / femelle", "2 × 2,2 m chacun (feuillure de fermeture)"),
    ("Pieds caoutchouc", "4 × Ø 30, h 25 ; 2 patins 40 × 40 × 7 (béquilles)"),
    ("Béquilles", "2 boulons M6 × 40 tête bombée, 4 rondelles, 2 écrous frein"),
    ("Écran", "4 inserts M6 à visser, 4 molettes M6, 4 vis VESA M4 × 10–12 (+ entretoises)"),
    ("Cadre", "8 aimants néodyme Ø 10 × 3 + 8 contre-plaques acier, 2 tourillons Ø 8"),
    ("Plateau", "2 aimants Ø 8 + contre-plaques"),
    ("Câbles", "passe-câble à brosse, gaine spirale, embases adhésives, colliers"),
    ("Électricité", "embase IEC C14 + interrupteur + fusible, multiprise courte"),
    ("Air", "ventilateur 80 mm 5 V (USB) + grille"),
    ("Assemblage", "vis à bois 3,5 × 30 (≈ 100), 3,5 × 16 (≈ 50), colle vinylique"),
    ("Finition", "peinture noir mat (intérieur du couvercle), vernis ou peinture extérieure"),
]
p2 = at(12, 22, '<div class="pt">Liste de débit <span class="sub">longueur × largeur (× épaisseur), en mm</span></div>'
        + table(debit, head=("Rep.", "Pièce", "Qté", "Dimensions", "Matériau"), cls="tb sm"), w=160)
p2 += at(180, 22, '<div class="pt">Quincaillerie</div>' + table(quinc, head=("Article", "Quantité / détail"), cls="tb sm"), w=105)
p2 += at(180, 160, '<div class="note"><b>Conventions d\'assemblage.</b> Le fond et le dessus sont pleins (620 × 460). '
         'Les faces avant et arrière (620) posent sur le fond ; les côtés (442) se glissent entre elles. '
         'Hauteur des parois : 141 au caisson, 91 au couvercle (+ 9 du fond ou du dessus = 150 et 100). '
         'Les cornières alu couvrent 25 mm sur chaque arête : aucun perçage à moins de 25 mm d\'un bord extérieur. '
         'Les parois sont dessinées vues <b>de l\'extérieur</b>, sauf B3 et L3 vues de l\'intérieur (depuis l\'avant).</div>', w=105)
page("Liste de débit et quincaillerie", p2)

# ---------------------------------------------------------------- PAGE 3 : fond + faces avant/arrière
p3 = at(12, 20, ptitle("B1", "Fond du caisson", "vu de dessus (face intérieure), avant en bas · éch. 1:5 · CP 9")
        + draw_piece(B1, 1 / 5.0))
p3 += at(152, 20, table(feat_rows(B1)), w=133)
p3 += at(152, 92, ptitle("B2", "Face avant du caisson", "vue de l'extérieur, bord bas sur le fond · éch. 1:5")
         + draw_piece(B2, 1 / 5.0))
p3 += at(152, 140, table(feat_rows(B2)), w=133)
p3 += at(12, 132, ptitle("B3", "Face arrière du caisson", "vue de l'intérieur, depuis l'avant · éch. 1:5")
         + draw_piece(B3, 1 / 5.0))
p3 += at(12, 178, table(feat_rows(B3)), w=135)
p3 += at(152, 178, LEG, w=133)
page("Caisson — fond, faces avant et arrière", p3, "éch. 1:5")

# ---------------------------------------------------------------- PAGE 4 : côtés + petites pièces
p4 = at(12, 20, ptitle("B4", "Côté gauche du caisson", "vu de l'extérieur, avant à droite · éch. 1:5") + draw_piece(B4, 1 / 5.0))
p4 += at(12, 66, table(feat_rows(B4)), w=125)
p4 += at(150, 20, ptitle("B5", "Côté droit du caisson", "vu de l'extérieur, avant à gauche · éch. 1:5")
         + draw_piece(B5, 1 / 5.0))
p4 += at(150, 66, table(feat_rows(B5)), w=135)

# petites pièces à 1:5
p4 += at(12, 112, ptitle("B6", "Bandeau arrière", "vu de dessus, bord arrière en haut · éch. 1:5 · CP 18")
         + draw_piece(B6, 1 / 5.0, fill=FILL18))
p4 += at(12, 135, table(feat_rows(B6)), w=125)

BEQ = dict(w=210, h=40, feats=[
    ("hole", [(20, 20)], 6.5, 1, "Pivot Ø 6,5 (boulon M6)", {"m": (3, 4)}),
    ("part", 170, 0, 40, 40, 2, "Patin caoutchouc 40×40×7 dessous", {"m": (3, 4), "at": (210, 40)}),
])
p4 += at(150, 108, ptitle("B12", "Béquilles ×2", "1:5 · CP 18, angles r 5")
         + draw_piece(BEQ, 1 / 5.0, fill=FILL18))
VOL = dict(w=205, h=55, feats=[
    ("mark", 2.5, 50, 200, 5, 1, "Charnière 200 (bord haut)", {"m": (3, 4), "at": (150, 55)}),
    ("hole", [(16, 6), (189, 6)], 8, 2, "Contre-plaques des aimants", {"m": (3, 4), "stroke": MARK}),
    ("cut", 82.5, 0, 40, 8, 3, "Encoche de doigt 40×8", {"m": (3, -4), "at": (122.5, 0)}),
])
p4 += at(215, 108, ptitle("B13", "Volet", "1:5 · bouleau 3") + draw_piece(VOL, 1 / 5.0))
small = [
    ('<b class="m">B12</b>', "Béquille ①", "Ø 6,5 — (20, 20)"),
    ('<b class="m">B12</b>', "Béquille ②", "40 × 40 sous l'extrémité"),
    ('<b class="m">B13</b>', "Volet ① ② ③", "charnière en haut ; contre-plaques (16, 6) (189, 6) ; encoche 40×8"),
    ('<b class="m">B9</b>', "Tasseau avant 602 × 15 × 15", "collé-vissé sur B2, dessus à 123 du bord bas"),
    ('<b class="m">B10</b>', "Tasseaux latéraux 397 × 15 × 15", "voir B4 ③ et B5 ④"),
    ('<b class="m">B11</b>', "Cales PC 180 × 20 × 20", "voir B1 ④ ; 2 vis par cale, par-dessous"),
    ('<b class="m">B14</b>', "Bac à cartes", "cadre 170 × 110 extérieur (2 × 170×35×15, 2 × 80×35×15) "
     "+ fond 170 × 110 × 6 ; centré sous l'ouverture B7 ④, vissé sous le plateau"),
]
p4 += at(150, 140, table(small, head=("Rep.", "Pièce", "Détail")), w=135)
p4 += at(12, 160, LEG, w=125)
page("Caisson — côtés et petites pièces", p4, "éch. 1:5")

# ---------------------------------------------------------------- PAGE 5 : plateau
p5 = at(12, 20, ptitle("B7", "Plateau", "vu de dessus, avant (joueur) en bas · éch. 1:4 · CP 6 + plexi 2")
        + draw_piece(B7, 1 / 4.0, extra=lambda D: (
            D.text(475, 90, "y < 98 : sous le fronton", size=1.9, color=MARK),
            D.text(90, 28, "manche", size=2, color="#555"),
            [D.text(x, 30, t, size=2, color="#555") for x, t in ((190, "1 vert"), (235, "2 rouge"), (300, "3 jaune"), (345, "4 bleu"))],
            D.text(235, 112, "Select", size=2, color="#555"), D.text(300, 112, "Start", size=2, color="#555"),
        )))
p5 += at(183, 20, table(feat_rows(B7)), w=102)
p5 += at(183, 112, '<div class="note"><b>Position.</b> Le bord avant du plateau est à 10 mm de la face avant '
         'extérieure ; il pose sur les tasseaux B9 et B10 (dessus à 132 du dessous du caisson) et pivote sur la '
         'charnière arrière fixée au bandeau B6. Surface (plexi compris) : 140 au-dessus du dessous du caisson, '
         '≈ 165 au-dessus de la table.<br><br><b>Perçage.</b> Percer le plexi et le plateau ensemble, plexi '
         'posé dessus et 1 mm en retrait de chaque bord (plexi 598 × 408). Forets étagés ou scie cloche ; '
         'trous du plexi à 1 mm de plus que le bois.<br><br><b>Manche.</b> 8 mm d\'épaisseur au total (6 + 2) : '
         'vérifier la longueur du fût, sinon lamer le dessous autour de la platine.<br><br>'
         'Gabarit de perçage à l\'échelle 1:1 : pages 10 et 11.</div>', w=102)
p5 += at(12, 160, LEG, w=165)
page("Plateau", p5, "éch. 1:4")

# ---------------------------------------------------------------- PAGE 6 : couvercle
p6 = at(12, 20, ptitle("L1", "Dessus du couvercle", "vu de l'extérieur, avant en bas · éch. 1:6")
        + draw_piece(L1, 1 / 6.0, fill=FILL18, extra=lambda D: (cross_path(310, 260, 180, D),
                                                                   D.text(310, 48, "LA MALETA OCCITANA", size=2.4, weight="bold"))))
p6 += at(12, 120, '<div class="pt">L1</div>' + table(feat_rows(L1)), w=128)
p6 += at(12, 138, '<div class="pt">L2</div>' + table(feat_rows(L2)), w=128)
p6 += at(12, 152, '<div class="pt">L4 / L5 (repères identiques, en miroir)</div>' + table(feat_rows(L4)), w=128)
W = dict(mt=7, mb=10)
p6 += at(150, 20, ptitle("L2", "Face avant du couvercle", "vue de l'extérieur, feuillure en bas · 1:5") + draw_piece(L2, 1 / 5.0, **W))
p6 += at(150, 59, ptitle("L3", "Face arrière du couvercle", "vue de l'intérieur, feuillure en bas · 1:5") + draw_piece(L3, 1 / 5.0, **W))
p6 += at(150, 98, table(feat_rows(L3)), w=135)
p6 += at(150, 118, ptitle("L4", "Côté gauche", "vu de l'extérieur, avant à droite · 1:5") + draw_piece(L4, 1 / 5.0, **W))
p6 += at(150, 157, ptitle("L5", "Côté droit", "vu de l'extérieur, avant à gauche · 1:5") + draw_piece(L5, 1 / 5.0, **W))
page("Couvercle — dessus et parois", p6, "éch. 1:6 et 1:5")
# ---------------------------------------------------------------- PAGE 7 : implantation intérieure du couvercle
def lid_inside():
    s = 1 / 4.0
    D = Draw(602, 442, s, ml=12, mb=14, mt=11, mr=16)
    # repère : x depuis la paroi gauche intérieure, y depuis la paroi arrière (charnière) intérieure
    D.rect(0, 0, 602, 442, fill="#2b2b2b", sw=0.4)
    D.rect(0, 361, 602, 81, fill="#c9a66b", stroke=MARK, sw=0.2)            # fronton
    D.text(301, 401, "L10 fronton 602 × 80 × 3 (contre le dessus)", size=2.4, color="#3b2a0a")
    D.rect(0, 343, 602, 18, fill=FILL18, sw=0.25)                            # traverse haute
    D.text(301, 352, "L7 traverse haute 602 × 71 × 18", size=2.1)
    for x0 in (71, 371):
        D.rect(x0, 0, 160, 18, fill=FILL18, sw=0.25)
        D.text(x0 + 80, 9, "L8 berceau", size=2)
        D.circle(x0 + 30, 7, 8.5, stroke=CUT)
    D.rect(31, 18, 540, 325, fill="rgba(80,80,80,.9)", stroke="#999", sw=0.25)
    D.text(301, 330, "écran 24″ (≈ 540 × 325 × 45)", size=2.2, color="#ddd")
    for yc in (130.5, 230.5):
        D.rect(0, yc - 20, 602, 40, fill="rgba(234,217,189,.85)", sw=0.25)
    D.text(560, 130.5, "L6", size=2.2)
    D.text(560, 230.5, "L6", size=2.2)
    D.rect(0, 105.5, 30, 150, fill="rgba(234,217,189,.6)", sw=0.25, dash=(1, 0.8))
    D.rect(572, 105.5, 30, 150, fill="rgba(234,217,189,.6)", sw=0.25, dash=(1, 0.8))
    D.text(15, 180.5, "L9", size=2.2)
    D.text(587, 180.5, "L9", size=2.2)
    D.rect(151, 80.5, 300, 200, fill="rgba(200,210,220,.85)", stroke="#567", sw=0.3)
    D.text(301, 180.5, "L11 plaque VESA", size=2.4, color="#234")
    for x in (181, 421):
        for y in (130.5, 230.5):
            D.circle(x, y, 12, stroke=CUT, fill="#e44")
    for x in (251, 351):
        for y in (130.5, 230.5):
            D.circle(x, y, 4.5, stroke="#234", fill="#fff")
    D.line(551, 0, 551, 18, stroke="#e8a33d", sw=0.8)
    D.line(551, 18, 551, 70, stroke="#e8a33d", sw=0.8, dash=(1.5, 1))
    D.text(553, 50, "câbles (x 551)", size=2, color="#e8a33d", anchor="start")
    for (x, y) in ((8, 8), (594, 8), (8, 434), (594, 434)):
        D.circle(x, y, 10, stroke="#333", fill="#555")
    D.dimh(0, 602, 0, off=-7)
    D.dimv(0, 442, 0, off=-7)
    D.dimv(0, 130.5, 602, off=5, label="130,5")
    D.dimv(130.5, 230.5, 602, off=5, label="100")
    D.dimh(0, 181, 442, off=6, label="181")
    D.dimh(181, 421, 442, off=6, label="240")
    D.dimv(343, 361, 602, off=5, label="18")
    D.text(301, -12, "charnière (arrière de la valise)", size=2.2, color="#666")
    return D.svg()


p7 = at(12, 20, '<div class="pt">Implantation intérieure du couvercle <span class="sub">couvercle ouvert, vu de face, charnière en bas · '
        'éch. 1:4</span></div>' + lid_inside())
inside = [
    ('<b class="m">L8</b>', "Berceaux ×2, 160 × 71 × 18", "x 71 → 231 et 371 → 531, y 0 → 18 ; collés-vissés à L3 et L1 ; "
     "face côté écran à 20 de la feuillure ; trou Ø 8,5 × 12 pour l'ergot du cadre à x 101 et 501, à 7 du bord"),
    ('<b class="m">L6</b>', "Traverses ×2, 602 × 40 × 18", "axes à y 130,5 et 230,5 ; contre le dessus L1 ; "
     "inserts M6 à x 181 et 421 (<b>à ajuster au VESA réel</b>)"),
    ('<b class="m">L11</b>', "Plaque VESA 300 × 200 × 3 alu", "trous VESA 100 Ø 4,5 ; trous Ø 6,5 des molettes ; voir détail"),
    ('<b class="m">L9</b>', "Cales latérales ×2", "x 0 → 30 et 572 → 602, y 105,5 → 255,5 ; sous les traverses, face à 20 de la feuillure"),
    ('<b class="m">L7</b>', "Traverse haute 602 × 71 × 18", "y 343 → 361 ; face côté écran à 20 de la feuillure"),
    ('<b class="m">L10</b>', "Fronton 602 × 80 × 3", "y 361 → 441, collé contre le dessus (décor à l'extérieur)"),
    ("—", "Butées caoutchouc ×4", "dans les angles, épaisseur réglée pour serrer le cadre fermé"),
    ("—", "Empilage depuis la feuillure", "cadre 11 → 20, plexi en feuillure 17 → 20, dalle 25, dos de l'écran 70, "
     "plaque 70 → 73, traverse 73 → 91, dessus 91 → 100"),
]
p7 += at(12, 159, '<div class="leg">Repère : x depuis le côté gauche intérieur, y depuis la face arrière intérieure (charnière).</div>', w=170)
p7 += at(192, 20, table(inside, head=("Rep.", "Pièce", "Position")), w=93)
PLQ = dict(w=300, h=200, feats=[
    ("hole", [(100, 50), (200, 50), (100, 150), (200, 150)], 4.5, 1, "VESA 100 : vis M4", {"m": (3, 4)}),
    ("hole", [(30, 50), (270, 50), (30, 150), (270, 150)], 6.5, 2, "Molettes M6 vers les inserts", {"m": (3, 4)}),
])
p7 += at(192, 108, ptitle("L11", "Plaque VESA", "éch. 1:5 · alu 3, angles r 10") + draw_piece(PLQ, 1 / 5.0, fill=FILLM))
p7 += at(192, 165, table(feat_rows(PLQ)), w=93)
page("Couvercle — implantation intérieure, fixation de l'écran", p7, "éch. 1:4")

# ---------------------------------------------------------------- PAGE 8 : cadre
p8 = at(12, 20, ptitle("C1", "Cadre avant amovible", "vu de face (côté joueur), couvercle ouvert : bord bas = côté charnière · éch. 1:4 · CP 9")
        + draw_piece(C1, 1 / 4.0, fill=FILL18))
p8 += at(183, 20, table(feat_rows(C1)), w=102)
p8 += at(183, 110, '<div class="note"><b>Au dos.</b> Les aimants et les ergots sont <i>au dos</i> (côté écran) ; '
         'vus de face ils sont aux mêmes cotes. Les contre-plaques acier se vissent en face : 2 sur les berceaux, '
         '2 sur les cales latérales, 4 sur la traverse haute.<br><br><b>Pose.</b> On engage les deux ergots dans les '
         'berceaux, on rabat le cadre : les aimants le tiennent. On le retire par l\'encoche du haut.<br><br>'
         '<b>Plexi C2</b> 541 × 311 × 3 dans la feuillure ②, tenu par 4 points de silicone ou 6 tournettes. '
         'Sans défonceuse : cadre en deux couches, CP 6 (fenêtre 531 × 301) + CP 3 (fenêtre 543 × 313).<br><br>'
         '<b>Placement.</b> Le cadre (600 × 356) se pose à 1 mm des côtés intérieurs et à 1 mm de la face arrière '
         'intérieure du couvercle (x + 1, y + 1 dans le repère de la page 7).</div>', w=102)
p8 += at(12, 160, LEG, w=165)
page("Cadre avant amovible", p8, "éch. 1:4")

# ---------------------------------------------------------------- PAGE 9 : calepinage
def nest(W, H, parts, scale, fill, title):
    D = Draw(W, H, scale, ml=8, mb=10, mt=4, mr=4)
    D.rect(0, 0, W, H, fill="#fafafa", stroke="#888", sw=0.3, dash=(2, 1))
    for (x, y, w, h, lab) in parts:
        D.rect(x, H - y - h, w, h, fill=fill, sw=0.3)
        D.text(x + w / 2, H - y - h / 2, lab, size=2.2 if w * scale > 18 else 1.7)
    D.dimh(0, W, 0, off=-5, size=2)
    D.dimv(0, H, 0, off=-5, size=2)
    return '<div class="pt">%s</div>' % title + D.svg()


k = 4
s9 = [(0, 0, 620, 460, "B1 620×460"), (620 + k, 0, 620, 460, "L1 620×460"),
      (1248, 0, 600, 356, "C1 600×356"), (1852, 0, 442, 141, "B4 442×141"), (1852, 145, 442, 141, "B5 442×141"),
      (1852, 290, 442, 91, "L4 442×91"), (0, 464, 620, 141, "B2 620×141"), (624, 464, 620, 141, "B3 620×141"),
      (1248, 464, 620, 91, "L2 620×91"), (1872, 464, 620, 91, "L3 620×91"), (1248, 360, 442, 91, "L5 442×91")]
p9 = at(12, 20, nest(2500, 1220, s9, 1 / 12.5, FILL,
                     "Contreplaqué 9 mm — 1 panneau 2500 × 1220 <span class=\"sub\">éch. 1:12,5 · trait de scie 4 mm · "
                     "tout tient dans une bande de 2500 × 610 : un demi-panneau suffit</span>"))
s18 = [(0, 0, 602, 40, "L6"), (0, 44, 602, 40, "L6"), (0, 88, 602, 71, "L7 602×71"), (0, 163, 602, 30, "B6 602×30"),
       (0, 197, 160, 71, "L8"), (164, 197, 160, 71, "L8"), (328, 197, 210, 40, "B12"), (328, 241, 210, 40, "B12")]
p9 += at(12, 136, nest(650, 350, s18, 1 / 12.5, FILL18, "CP 18 mm — 650 × 350 <span class=\"sub\">éch. 1:12,5</span>"))
s6 = [(0, 0, 600, 410, "B7 600×410"), (0, 414, 170, 110, "B14")]
p9 += at(78, 136, nest(650, 560, s6, 1 / 12.5, FILL, "CP 6 mm — 650 × 560 <span class=\"sub\">éch. 1:12,5</span>"))
s3 = [(0, 0, 602, 80, "L10 602×80"), (0, 84, 205, 55, "B13")]
p9 += at(140, 136, nest(620, 160, s3, 1 / 12.5, FILL, "CP bouleau 3 mm — 620 × 160 <span class=\"sub\">éch. 1:12,5</span>"))
p9 += at(200, 136, '<div class="note"><b>À commander découpé.</b> Plexi 2 mm 598 × 408 (B8) ; plexi 3 mm '
         '541 × 311 (C2) ; alu 3 mm 300 × 200 (L11). Bois massif : tasseaux 15 × 15 (602 + 2 × 397), '
         'tasseau 20 × 20 (2 × 180), baguette 35 × 15 (2 × 170 + 2 × 80), cales L9 30 × 53 (2 × 150).<br><br>'
         'Beaucoup de magasins de bricolage débitent le panneau 9 mm sur place : donner la liste de la page 2.</div>', w=85)
page("Calepinage des panneaux", p9, "éch. 1:12,5")

# ---------------------------------------------------------------- PAGES 10-11 : gabarit 1:1
def gabarit(x0, x1, part):
    y0, y1 = 0, 172
    D = Draw(x1 - x0, y1 - y0, 1.0, ml=4, mb=4, mt=3, mr=4)
    D.rect(0, 0, x1 - x0, y1 - y0, fill="none", stroke="#bbb", sw=0.2, dash=(2, 1))
    for gx in range(int(math.ceil(x0 / 10.0)) * 10, x1 + 1, 10):
        D.line(gx - x0, 0, gx - x0, y1, stroke="#eee" if gx % 50 else "#ccc", sw=0.15)
        if gx % 50 == 0:
            D.text(gx - x0, y1 - 3, "x %d" % gx, size=2.2, color="#999")
    for gy in range(0, y1 + 1, 10):
        D.line(0, gy, x1 - x0, gy, stroke="#eee" if gy % 50 else "#ccc", sw=0.15)
        if gy % 50 == 0 and gy:
            D.text(3, gy + 2, "y %d" % gy, size=2.2, color="#999", anchor="start")
    D.line(0, 0, x1 - x0, 0, stroke=INK, sw=0.6)
    D.text((x1 - x0) / 2, 3.5, "bord avant du plateau (y 0) : aligner ici", size=2.6, color=INK)
    holes = [(90, 52, 24, "manche Ø 24"), (190, 52, 28, "1 vert Ø 28"), (235, 52, 28, "2 rouge Ø 28"),
             (300, 52, 28, "3 jaune Ø 28"), (345, 52, 28, "4 bleu Ø 28"),
             (235, 132, 24, "Select Ø 24"), (300, 132, 24, "Start Ø 24")]
    for (x, y, d, lab) in holes:
        if x0 + d / 2 <= x <= x1 - d / 2:
            D.circle(x - x0, y, d, stroke=CUT, fill="none", sw=0.35)
            D.text(x - x0, y - d / 2 - 4, lab, size=2.4, color=CUT)
            D.text(x - x0, y + d / 2 + 3.5, "(%d, %d)" % (x, y), size=2.1, color="#777")
    if x1 > 410:
        D.rect(410 - x0, 65, min(x1, 550) - 410, 110 if 175 < y1 else y1 - 65, stroke=MARK, fill="none", sw=0.3, dash=(2, 1))
        D.text((410 + min(x1, 550)) / 2 - x0, 120, "zone NFC (x 410 → 550)", size=2.6, color=MARK)
    # repères de raccord
    for xr in (300,):
        if x0 <= xr <= x1:
            D.line(xr - x0, 10, xr - x0, y1 - 8, stroke=MARK, sw=0.3, dash=(3, 2))
            D.text(xr - x0 + 1.5, 160, "raccord x %d" % xr, size=2.2, color=MARK, anchor="start")
    # contrôle d'échelle
    D.line(5, 22, 105, 22, stroke=INK, sw=0.4)
    D.line(5, 20, 5, 24, stroke=INK, sw=0.4)
    D.line(105, 20, 105, 24, stroke=INK, sw=0.4)
    D.text(55, 25.5, "contrôle : 100 mm", size=2.2)
    return D.svg()


g1 = at(8, 18, '<div class="pt">Gabarit 1:1 — partie gauche <span class="sub">x 50 → 320 · imprimer à 100 %, '
        'vérifier le trait de 100 mm, scotcher sur le plateau et pointer les centres</span></div>' + gabarit(50, 320, 1))
page("Gabarit de perçage 1:1 du plateau (1/2)", g1, "éch. 1:1")
g2 = at(8, 18, '<div class="pt">Gabarit 1:1 — partie droite <span class="sub">x 280 → 550 · superposer le bouton 3 (raccord x 300) '
        'des deux feuilles</span></div>' + gabarit(280, 550, 2))
page("Gabarit de perçage 1:1 du plateau (2/2)", g2, "éch. 1:1")

# ---------------------------------------------------------------- PAGE 12 : assemblage
steps = [
    ("1", "Débiter", "Toutes les pièces de la page 2. Repérer chaque pièce au crayon (B1, L3…), côté intérieur."),
    ("2", "Percer à plat", "Avant tout assemblage : découpes et trous des pages 3 à 8 (fenêtre PC, IEC, ventilateur, "
     "poignée, encoches de câbles, plateau, cadre). Feuillure du cadre à la défonceuse."),
    ("3", "Caisson", "Coller-visser B2 et B3 sur B1, puis B4 et B5 entre elles. Vérifier l'équerrage aux diagonales "
     "(≈ 772 sur le fond). Coller B9, B10 (dessus à 123 du bord bas des parois) et le bandeau B6."),
    ("4", "Couvercle", "Même méthode avec L1 à L5. Coller L8, L7, L9 ; visser les traverses L6 (sans colle : on "
     "pourra les déplacer si le VESA de l'écran est décalé). Poser les inserts M6."),
    ("5", "Fermer, puis scier ?", "Variante plus juste : assembler une seule caisse fermée de 250, puis la scier "
     "en deux à 150 du bas. Les deux moitiés coïncident parfaitement. Prévoir alors B2-L2, B3-L3, B4-L4 et B5-L5 "
     "d'un seul tenant (250 − 18 = 232, + 3 de trait de scie = 235 de haut)."),
    ("6", "Finition", "Poncer, arrondir légèrement les arêtes, peindre l'intérieur du couvercle en noir mat, "
     "peindre ou vernir l'extérieur. Croix et texte sur L1."),
    ("7", "Quincaillerie", "Profilés d'emboîtement, charnière piano 600, cornières et coins, fermetures papillon "
     "(lever et gâche en face), poignée, pieds, béquilles, compas (ouverture réglée à 100°)."),
    ("8", "Électronique", "Multiprise, embase IEC, M920q sur ses cales (façade dans la fenêtre), encodeur, "
     "ventilateur. Plateau : plexi, manche, boutons, lecteur NFC dessous, bac à cartes, charnière 580."),
    ("9", "Écran", "Plaque VESA sur l'écran, écran posé sur les berceaux, molettes serrées dans les inserts. "
     "Câbles en gaine spirale par l'encoche x 560, près de l'axe de la charnière. Contre-plaques, puis le cadre."),
    ("10", "Essais", "Fermer avec le manche en place (rien ne doit toucher), ouvrir à 100°, pousser le haut de "
     "l'écran : béquilles dépliées, la valise ne doit pas basculer."),
]
p12 = at(12, 22, table(steps, head=("", "Étape", "Détail"), cls="tb steps"), w=273)
p12 += at(12, 172, '<div class="note"><b>À vérifier sur le matériel acheté avant de découper :</b> zone d\'image et '
          'position du VESA de l\'écran ; épaisseur réelle de l\'écran (≤ 45) ; découpe de la poignée et de l\'embase IEC ; '
          'platine et longueur du fût du manche ; diamètre des boutons ; gabarits des fermetures et des compas ; '
          'dimensions du M920q (183 × 179 × 34,5).</div>', w=273)
page("Ordre d'assemblage", p12)

# ---------------------------------------------------------------- HTML
CSS = """
@page { size: 297mm 210mm; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; background: #888; font-family: Helvetica, Arial, sans-serif; color: #1d1d1b; }
.page { width: 297mm; height: 210mm; position: relative; background: #fff; overflow: hidden;
        margin: 6mm auto; page-break-after: always; break-after: page; }
@media print { body { background: #fff; } .page { margin: 0; } }
.hd { position: absolute; left: 12mm; right: 12mm; top: 7mm; height: 9mm; border-bottom: .4mm solid #1d1d1b;
      display: flex; align-items: flex-end; justify-content: space-between; padding-bottom: 1.2mm; }
.hd .t { font-size: 4.2mm; font-weight: bold; }
.hd .t small { font-weight: normal; color: #8a6d00; font-size: 3mm; margin-right: 2mm; }
.hd .r { font-size: 2.8mm; color: #555; text-align: right; }
.ft { position: absolute; left: 12mm; right: 12mm; bottom: 5mm; font-size: 2.3mm; color: #888;
      display: flex; justify-content: space-between; border-top: .2mm solid #ccc; padding-top: 1mm; }
.a { position: absolute; }
.pt { font-size: 3mm; font-weight: bold; margin-bottom: .8mm; white-space: nowrap; }
.pt .rep { background: #1d1d1b; color: #fff; padding: 0 1.2mm; border-radius: .6mm; margin-right: 1mm; }
.pt .sub { font-weight: normal; color: #666; font-size: 2.4mm; margin-left: 1mm; }
table.tb { border-collapse: collapse; width: 100%; font-size: 2.35mm; }
table.tb th { text-align: left; background: #efe7d6; padding: .6mm 1mm; border-bottom: .3mm solid #b9a77f; }
table.tb td { padding: .5mm 1mm; border-bottom: .15mm solid #ddd; vertical-align: top; }
table.tb.sm td, table.tb.sm th { font-size: 2.25mm; padding: .45mm 1mm; }
table.steps td { font-size: 2.6mm; padding: 1.1mm 1.2mm; }
table.steps td:first-child { font-weight: bold; color: #8a6d00; width: 6mm; }
table.steps td:nth-child(2) { font-weight: bold; width: 30mm; }
b.m { color: #2471a3; }
.note { font-size: 2.4mm; line-height: 1.38; background: #f7f3ea; border-left: .8mm solid #d4a017; padding: 1.5mm 2mm; }
.leg { font-size: 2.2mm; color: #555; }
"""

N = len(pages)
html = ['<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>Patron — La Maleta Occitana</title>'
        '<style>%s</style></head><body>' % CSS]
for i, (title, body, sc) in enumerate(pages, 1):
    html.append('<section class="page"><div class="hd"><div class="t"><small>La Maleta Occitana · patron de la valise</small>%s</div>'
                '<div class="r">%s<br>page %d / %d</div></div>%s'
                '<div class="ft"><span>Imprimer en A4 paysage, échelle 100 %%, sans marges. Cotes en mm, '
                'à vérifier sur le matériel réel.</span><span>docs/patron/gen_patron.py</span></div></section>'
                % (title, sc, i, N, body))
html.append("</body></html>")
with open(OUT, "w", encoding="utf-8") as fh:
    fh.write("\n".join(html))
print(OUT, N, "pages")
