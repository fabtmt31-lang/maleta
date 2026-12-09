"""Transforme un extrait OpenStreetMap (.osm) en carte SVG au style de la Maleta.

Usage : python3 -I render.py cinta.osm map.js
Sortie : un fichier JS qui definit VB, cintaSvg(opts), mapPos(x, y, W, H) et OSM_POI.
Donnees (c) les contributeurs d'OpenStreetMap, licence ODbL.
"""
import json
import math
import sys
import xml.etree.ElementTree as ET
from html import escape

LAT0, LON0 = 43.3133, 1.5302     # centre du cadre
W, H = 1920, 935                 # meme rapport que la zone carte du jeu (1232 x 600)
SCALE = 1.67                     # pixels par metre (environ 1150 m de large)
KX = 111320 * math.cos(math.radians(LAT0)) * SCALE
KY = 110574 * SCALE


def proj(lat, lon):
    return (W / 2 + (lon - LON0) * KX, H / 2 + (LAT0 - lat) * KY)


root = ET.parse(sys.argv[1]).getroot()
nodes = {}
node_tags = {}
for n in root.iter("node"):
    nodes[n.get("id")] = proj(float(n.get("lat")), float(n.get("lon")))
    t = {k.get("k"): k.get("v") for k in n.findall("tag")}
    if t:
        node_tags[n.get("id")] = t
ways = {}
for w in root.iter("way"):
    refs = [nd.get("ref") for nd in w.findall("nd") if nd.get("ref") in nodes]
    ways[w.get("id")] = ({k.get("k"): k.get("v") for k in w.findall("tag")}, refs)
relations = []
for r in root.iter("relation"):
    t = {k.get("k"): k.get("v") for k in r.findall("tag")}
    mem = [(m.get("ref"), m.get("role")) for m in r.findall("member") if m.get("type") == "way"]
    relations.append((t, mem))


def pts(refs):
    return [nodes[r] for r in refs]


def d_line(p):
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in p)


def d_poly(p):
    return d_line(p) + " Z"


def visible(p, margin=200):
    return any(-margin < x < W + margin and -margin < y < H + margin for x, y in p)


def rings(member_refs):
    """Assemble des morceaux de chemins en anneaux (multipolygones)."""
    segs = [list(r) for r in member_refs if len(r) > 1]
    out = []
    while segs:
        ring = segs.pop(0)
        changed = True
        while ring[0] != ring[-1] and changed:
            changed = False
            for i, s in enumerate(segs):
                if s[0] == ring[-1]:
                    ring += s[1:]
                elif s[-1] == ring[-1]:
                    ring += s[::-1][1:]
                elif s[-1] == ring[0]:
                    ring = s[:-1] + ring
                elif s[0] == ring[0]:
                    ring = s[::-1][:-1] + ring
                else:
                    continue
                segs.pop(i)
                changed = True
                break
        out.append(ring)
    return out


# ---------------------------------------------------------------- surfaces
FILL = {
    "farmland": "url(#fields)", "meadow": "url(#fields)", "grass": "#D3E3B2", "forest": "#A9CC8E",
    "wood": "#A9CC8E", "cemetery": "url(#crosses)", "allotments": "#CFE0A8", "residential": "#F0E4C8",
    "education": "#F6E6AE", "school": "#F6E6AE", "kindergarten": "#F6E6AE", "park": "#B3D59A",
    "garden": "#C6DDA4", "playground": "#C6DDA4", "pitch": "#8CC48A", "sports_centre": "#BEDCA6",
    "swimming_pool": "#8EC5E0", "water": "#8EC5E0", "basin": "#8EC5E0", "parking": "#E6DCC4",
    "military": "#EADFC6", "asphalte": "#E6DCC4", "track": "#D9A77C",
}
ORDER = ["farmland", "meadow", "residential", "military", "grass", "allotments", "forest", "wood", "park",
         "garden", "cemetery", "education", "school", "kindergarten", "sports_centre", "parking", "asphalte",
         "playground", "pitch", "track", "swimming_pool", "basin", "water"]
STROKE = {"education": "#E2C86E", "school": "#E2C86E", "kindergarten": "#E2C86E", "pitch": "#5E9A5E",
          "cemetery": "#7FA866", "swimming_pool": "#5A9CC4", "water": "#5A9CC4", "basin": "#5A9CC4"}


def area_kind(t):
    for k in ("leisure", "amenity", "landuse", "natural", "water"):
        v = t.get(k)
        if v in FILL:
            return v
    return None


areas = {k: [] for k in ORDER}
in_relation = set()
for t, mem in relations:
    if t.get("type") != "multipolygon":
        continue
    kind = area_kind(t)
    for ref, _role in mem:
        in_relation.add(ref)
    if not kind:
        continue
    outer = [ways[ref][1] for ref, role in mem if ref in ways and role != "inner"]
    for ring in rings(outer):
        p = pts(ring)
        if len(p) > 2 and visible(p):
            areas[kind].append(d_poly(p))
for wid, (t, refs) in ways.items():
    if len(refs) < 3 or refs[0] != refs[-1] or "building" in t:
        continue
    kind = area_kind(t)
    p = pts(refs)
    if kind and visible(p):
        areas[kind].append(d_poly(p))

buildings = []
for wid, (t, refs) in ways.items():
    if "building" in t and len(refs) > 2:
        p = pts(refs)
        if visible(p, 20):
            buildings.append(d_poly(p))

# ---------------------------------------------------------------- eau
rivers = []
streams = []
for wid, (t, refs) in ways.items():
    p = pts(refs)
    if not visible(p):
        continue
    if t.get("waterway") == "river":
        rivers.append(d_line(p))
    elif t.get("waterway") in ("stream", "ditch"):
        streams.append(d_line(p))

# ---------------------------------------------------------------- routes
ROAD = {  # largeur en px, couleur
    "secondary": (17, "#F5C518"), "tertiary": (15, "#FFFDF6"), "unclassified": (11, "#FFFDF6"),
    "residential": (11, "#FFFDF6"), "living_street": (10, "#FFFDF6"), "service": (6, "#FFFDF6"),
    "track": (5, "#F3E3BE"),
}
roads = {k: [] for k in ROAD}
paths = []
labels = {}
bridges = []
for wid, (t, refs) in ways.items():
    hw = t.get("highway")
    if not hw or len(refs) < 2:
        continue
    p = pts(refs)
    if not visible(p):
        continue
    if hw in ROAD:
        roads[hw].append(d_line(p))
        if t.get("bridge") == "yes" and hw in ("secondary", "tertiary"):
            bridges.append(p)
        name = t.get("name")
        if name and hw in ("secondary", "tertiary", "residential", "unclassified"):
            length = sum(math.dist(p[i], p[i + 1]) for i in range(len(p) - 1))
            if p[-1][0] < p[0][0]:
                p = p[::-1]
            if name not in labels or labels[name][0] < length:
                labels[name] = (length, p, hw)
    elif hw in ("footway", "path", "steps", "pedestrian", "cycleway"):
        paths.append(d_line(p))


def label_paths():
    defs, texts = [], []
    for i, (name, (length, p, hw)) in enumerate(sorted(labels.items())):
        fs = 14 if hw == "secondary" else 12
        if length < len(name) * fs * 0.62 + 20:
            continue
        # le texte ne doit pas sortir du cadre
        if not all(-10 < x < W + 10 and -10 < y < H + 10 for x, y in (p[0], p[-1])) and length < 400:
            continue
        defs.append(f'<path id="rl{i}" d="{d_line(p)}"/>')
        texts.append(
            f'<text font-family="Manrope" font-weight="800" font-size="{fs}" fill="#1C1210" dy="{fs * 0.36:.1f}" '
            f'stroke="{"#F5C518" if hw == "secondary" else "#FFFDF6"}" stroke-width="3" paint-order="stroke">'
            f'<textPath href="#rl{i}" startOffset="50%" text-anchor="middle">{escape(name)}</textPath></text>')
    return "".join(defs), "".join(texts)


# ---------------------------------------------------------------- lieux
POI_KEYS = ("shop", "amenity", "craft", "office", "tourism", "historic", "leisure")
poi = []


def add_poi(t, xy):
    for k in POI_KEYS:
        if k in t:
            poi.append({"kind": f"{k}={t[k]}", "name": t.get("name", ""), "x": round(xy[0]), "y": round(xy[1]),
                        "street": t.get("addr:street", "")})
            return


for nid, t in node_tags.items():
    add_poi(t, nodes[nid])
for wid, (t, refs) in ways.items():
    if refs and any(k in t for k in POI_KEYS) and "highway" not in t:
        p = pts(refs)
        add_poi(t, (sum(x for x, _ in p) / len(p), sum(y for _, y in p) / len(p)))
poi = [q for q in poi if 0 <= q["x"] <= W and 0 <= q["y"] <= H]


def find(kind, name_part=""):
    for q in poi:
        if q["kind"] == kind and name_part.lower() in q["name"].lower():
            return q
    return None


# ---------------------------------------------------------------- SVG
def halo(txt, x, y, fs=16, fill="#1C1210", rot=0, italic=False, sw=5):
    r = f' transform="rotate({rot} {x:.0f} {y:.0f})"' if rot else ""
    st = ' font-style="italic"' if italic else ""
    return (f'<text x="{x:.0f}" y="{y:.0f}"{r}{st} text-anchor="middle" font-family="Unbounded" font-weight="800" '
            f'font-size="{fs}" fill="{fill}" stroke="#FFF8E8" stroke-width="{sw}" stroke-linejoin="round" '
            f'paint-order="stroke">{escape(txt)}</text>')


parts = []
for kind in ORDER:
    if areas[kind]:
        st = STROKE.get(kind)
        stroke = f' stroke="{st}" stroke-width="2"' if st else ""
        parts.append(f'<path d="{" ".join(areas[kind])}" fill="{FILL[kind]}"{stroke} fill-rule="evenodd"/>')
for d in rivers:
    parts.append(f'<path d="{d}" stroke="#5A9CC4" stroke-width="118" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
for d in rivers:
    parts.append(f'<path d="{d}" stroke="#8EC5E0" stroke-width="110" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
for d in streams:
    parts.append(f'<path d="{d}" stroke="#6FA9CF" stroke-width="4" fill="none" stroke-linecap="round"/>')
parts.append(f'<path d="{" ".join(buildings)}" fill="#DCC898" stroke="#B89A5E" stroke-width="1.5"/>')
parts.append(f'<path d="{" ".join(paths)}" stroke="#9C7F55" stroke-width="2.5" fill="none" stroke-dasharray="6 5" stroke-linecap="round"/>')
casing = []
fills = []
for hw in ["track", "service", "living_street", "residential", "unclassified", "tertiary", "secondary"]:
    if not roads[hw]:
        continue
    w, col = ROAD[hw]
    d = " ".join(roads[hw])
    casing.append(f'<path d="{d}" stroke="#1C1210" stroke-width="{w + 4}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    fills.append(f'<path d="{d}" stroke="{col}" stroke-width="{w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
parts += casing + fills
ldefs, ltexts = label_paths()

# reperes (non-cibles du jeu)
marks = []
eg = find("amenity=place_of_worship")
if eg:
    x, y = eg["x"], eg["y"]
    marks.append(f'<rect x="{x - 15}" y="{y - 15}" width="30" height="30" rx="8" fill="#FFF8E8" stroke="#1C1210" stroke-width="3"/>'
                 f'<path d="M{x} {y - 10} V{y + 10} M{x - 7} {y - 3} H{x + 7}" stroke="#1C1210" stroke-width="3.5"/>')
    marks.append(halo("Glèisa", x, y + 34, 14))
to = find("tourism=viewpoint")
if to:
    x, y = to["x"], to["y"]
    marks.append(f'<circle cx="{x}" cy="{y}" r="13" fill="#FFF8E8" stroke="#1C1210" stroke-width="3"/>'
                 f'<path d="M{x} {y - 10} L{x + 4} {y} L{x} {y + 10} L{x - 4} {y} Z" fill="#B3141C"/>')
    marks.append(halo("Taula d'orientacion", x + 10, y + 32, 13))
for kind, name, txt, dy, fill in [
    ("leisure=park", "Rivals", "Parc Rivals", 30, "#3E6B2A"),
    ("leisure=pitch", "Canals", "Estadi Lucien Canals", 6, "#2F5E2F"),
    ("leisure=park", "Fagadet", "Jardin Fagadet", 0, "#3E6B2A"),
]:
    q = find(kind, name)
    if q:
        marks.append(halo(txt, q["x"], q["y"] + dy, 14, fill))
cem = [d for d in areas["cemetery"]]
if cem:
    import re
    nums = [float(v) for v in re.findall(r"-?\d+\.?\d*", cem[0])]
    cx = sum(nums[0::2]) / len(nums[0::2]); cy = sum(nums[1::2]) / len(nums[1::2])
    marks.append(halo("Cementèri", cx, cy + 5, 14, "#3E6B2A"))
for p in bridges[:1]:
    x = sum(a for a, _ in p) / len(p); y = sum(b for _, b in p) / len(p)
    marks.append(halo("Pont", x + 52, y - 14, 15))

svg_body = (
    '<defs>'
    '<pattern id="crosses" width="22" height="22" patternUnits="userSpaceOnUse"><rect width="22" height="22" fill="#A9CC8E"/>'
    '<path d="M11 6 V16 M7 9.5 H15" stroke="#7FA866" stroke-width="2.2"/></pattern>'
    '<pattern id="fields" width="30" height="30" patternUnits="userSpaceOnUse" patternTransform="rotate(30)">'
    '<rect width="30" height="30" fill="#E4E6BD"/><path d="M0 15 H30" stroke="#D5D8A8" stroke-width="3"/></pattern>'
    + ldefs + '</defs>'
    f'<rect width="{W}" height="{H}" fill="#F3EAD2"/>'
    + "".join(parts) + ltexts + "".join(marks)
)

js = f"""// Carte de Cintegabelle generee depuis OpenStreetMap par render.py (ne pas modifier a la main).
// Donnees (c) les contributeurs d'OpenStreetMap, licence ODbL. Coordonnees : pixels du cadre {W} x {H}.
const VB = {{ x: 0, y: 0, w: {W}, h: {H} }};
const CINTA_BODY = {json.dumps(svg_body, ensure_ascii=False)};
const OSM_POI = {json.dumps(poi, ensure_ascii=False)};
function cintaSvg(opts = {{}}) {{
  const credit = opts.noCredit ? "" : `<text x="{W - 14}" y="{H - 12}" text-anchor="end" font-family="Manrope" font-weight="700" font-size="15" fill="#1C1210" opacity=".75" stroke="#F3EAD2" stroke-width="4" paint-order="stroke">© les contributeurs d'OpenStreetMap</text>`;
  const title = opts.noTitle ? "" : `<text x="{W - 30}" y="64" text-anchor="end" font-family="Unbounded" font-weight="800" font-size="40" fill="#1C1210" stroke="#FFF8E8" stroke-width="9" stroke-linejoin="round" paint-order="stroke">Senta Gabèla</text>`;
  return `<svg viewBox="0 0 {W} {H}" preserveAspectRatio="${{opts.par || "xMidYMid slice"}}" xmlns="http://www.w3.org/2000/svg">${{CINTA_BODY}}${{title}}${{credit}}</svg>`;
}}
function mapPos(x, y, Wd, Hd) {{
  const s = Math.max(Wd / VB.w, Hd / VB.h);
  return [(Wd - VB.w * s) / 2 + (x - VB.x) * s, (Hd - VB.h * s) / 2 + (y - VB.y) * s];
}}
"""
open(sys.argv[2], "w").write(js)
print(f"{len(buildings)} batiments, {sum(len(v) for v in roads.values())} routes, {len(labels)} noms, {len(poi)} lieux, {len(js) // 1024} Ko")
for q in poi:
    if q["name"] or q["kind"].startswith("shop"):
        print(q["kind"], "|", q["name"], "|", q["x"], q["y"])
