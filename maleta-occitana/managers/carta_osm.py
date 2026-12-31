"""v1.94 : « Ont es ? » -- carte du village depuis OpenStreetMap.

Deux usages :
- dessiner la carte (SVG aux couleurs de la Maleta) a partir d'un export
  OpenStreetMap (.osm, XML) : batiments, rues et leurs noms, riviere, parcs,
  cimetiere, stades ;
- trouver les lieux du jeu (boulangerie, mairie, ecoles...) avec leur
  position, pour les proposer dans l'admin (« Importer depuis OpenStreetMap »).

Donnees (c) les contributeurs d'OpenStreetMap, licence ODbL : la mention est
ecrite sur la carte.

La borne peut telecharger l'extrait elle-meme (fetch_osm, api.openstreetmap.org)
ou on peut envoyer un fichier .osm exporte depuis openstreetmap.org.
"""

import math
import re
import urllib.request
import xml.etree.ElementTree as ET
from html import escape

# Cadre de Senta Gabèla (Cintegabelle) : du college a la Calandreta, jusqu'au pont.
DEFAULT_FRAME = {"lat": 43.3133, "lon": 1.5302, "width_m": 1150, "title": "Senta Gabèla"}
WIDTH, HEIGHT = 1920, 935            # meme rapport que l'ecran du jeu
CREDIT = "© les contributeurs d'OpenStreetMap"
OSM_API = "https://api.openstreetmap.org/api/0.6/map?bbox={w:.5f},{s:.5f},{e:.5f},{n:.5f}"
USER_AGENT = "maleta-occitana/1.94 (borne educative)"

# Lieux d'OpenStreetMap -> modele de lieu du jeu (cle de carta_places)
OSM_TYPES = [
    ("amenity", "townhall", "comuna"),
    ("shop", "bakery", "bolangier"),
    ("shop", "butcher", "maselier"),
    ("shop", "hairdresser", "perruquier"),
    ("shop", "beauty", "bela"),
    ("shop", "florist", "flors"),
    ("shop", "newsagent", "jornal"),
    ("shop", "tobacco", "jornal"),
    ("amenity", "bank", "banca"),
    ("amenity", "bar", "bar"),
    ("amenity", "pub", "bar"),
    ("amenity", "cafe", "bar"),
    ("amenity", "restaurant", "restaurant"),
    ("amenity", "fast_food", "pizza"),
    ("amenity", "pharmacy", "farmacia"),
    ("amenity", "post_office", "pòsta"),
    ("amenity", "kindergarten", "mairala"),
]


def frame_bbox(frame=None):
    f = dict(DEFAULT_FRAME, **(frame or {}))
    half_w = f["width_m"] / 2
    half_h = half_w * HEIGHT / WIDTH
    dlon = half_w / (111320 * math.cos(math.radians(f["lat"])))
    dlat = half_h / 110574
    return {"s": f["lat"] - dlat, "n": f["lat"] + dlat, "w": f["lon"] - dlon, "e": f["lon"] + dlon}


def fetch_osm(frame=None, timeout=60):
    """Telecharge l'extrait OSM du cadre (un peu plus large) -- bytes XML."""
    b = frame_bbox(frame)
    mx, my = (b["e"] - b["w"]) * 0.1, (b["n"] - b["s"]) * 0.1
    url = OSM_API.format(w=b["w"] - mx, s=b["s"] - my, e=b["e"] + mx, n=b["n"] + my)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (URL fixe)
        return resp.read()


class _Projection:
    def __init__(self, frame):
        f = dict(DEFAULT_FRAME, **(frame or {}))
        self.lat0, self.lon0 = f["lat"], f["lon"]
        scale = WIDTH / f["width_m"]
        self.kx = 111320 * math.cos(math.radians(self.lat0)) * scale
        self.ky = 110574 * scale

    def __call__(self, lat, lon):
        return (WIDTH / 2 + (lon - self.lon0) * self.kx, HEIGHT / 2 + (self.lat0 - lat) * self.ky)


def _parse(osm_bytes, frame):
    root = ET.fromstring(osm_bytes)
    proj = _Projection(frame)
    nodes, node_tags, ways, relations = {}, {}, {}, []
    for n in root.iter("node"):
        nodes[n.get("id")] = proj(float(n.get("lat")), float(n.get("lon")))
        t = {k.get("k"): k.get("v") for k in n.findall("tag")}
        if t:
            node_tags[n.get("id")] = t
    for w in root.iter("way"):
        refs = [nd.get("ref") for nd in w.findall("nd") if nd.get("ref") in nodes]
        ways[w.get("id")] = ({k.get("k"): k.get("v") for k in w.findall("tag")}, refs)
    for r in root.iter("relation"):
        t = {k.get("k"): k.get("v") for k in r.findall("tag")}
        relations.append((t, [(m.get("ref"), m.get("role")) for m in r.findall("member") if m.get("type") == "way"]))
    return nodes, node_tags, ways, relations


def _d_line(p):
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in p)


def _visible(p, margin=200):
    return any(-margin < x < WIDTH + margin and -margin < y < HEIGHT + margin for x, y in p)


def _rings(member_refs):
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


FILL = {
    "farmland": "url(#cfields)", "meadow": "url(#cfields)", "grass": "#D3E3B2", "forest": "#A9CC8E",
    "wood": "#A9CC8E", "cemetery": "url(#ccrosses)", "allotments": "#CFE0A8", "residential": "#F0E4C8",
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
ROAD = {"secondary": (17, "#F5C518"), "primary": (19, "#F5C518"), "tertiary": (15, "#FFFDF6"),
        "unclassified": (11, "#FFFDF6"), "residential": (11, "#FFFDF6"), "living_street": (10, "#FFFDF6"),
        "service": (6, "#FFFDF6"), "track": (5, "#F3E3BE")}
ROAD_ORDER = ["track", "service", "living_street", "residential", "unclassified", "tertiary", "secondary", "primary"]
POI_KEYS = ("shop", "amenity", "craft", "office", "tourism", "historic", "leisure")


def _area_kind(t):
    for k in ("leisure", "amenity", "landuse", "natural", "water"):
        if t.get(k) in FILL:
            return t[k]
    return None


def _halo(txt, x, y, fs=16, fill="#1C1210", italic=False):
    st = ' font-style="italic"' if italic else ""
    return (f'<text x="{x:.0f}" y="{y:.0f}"{st} text-anchor="middle" font-family="Unbounded, sans-serif" '
            f'font-weight="800" font-size="{fs}" fill="{fill}" stroke="#FFF8E8" stroke-width="5" '
            f'stroke-linejoin="round" paint-order="stroke">{escape(txt)}</text>')


def extract_pois(osm_bytes, frame=None):
    """Lieux nommes ou typés du cadre : [{kind, name, street, x, y, osm_ref}] (x, y de 0 a 1)."""
    nodes, node_tags, ways, _ = _parse(osm_bytes, frame)
    out = []

    def add(t, xy, ref):
        for k in POI_KEYS:
            if k in t:
                x, y = xy[0] / WIDTH, xy[1] / HEIGHT
                if 0 <= x <= 1 and 0 <= y <= 1:
                    out.append({"kind": f"{k}={t[k]}", "name": t.get("name", ""), "street": t.get("addr:street", ""),
                                "x": round(x, 5), "y": round(y, 5), "osm_ref": ref, "tags": t})
                return

    for nid, t in node_tags.items():
        add(t, nodes[nid], f"node/{nid}")
    for wid, (t, refs) in ways.items():
        if refs and "highway" not in t and any(k in t for k in POI_KEYS):
            p = [nodes[r] for r in refs]
            add(t, (sum(a for a, _ in p) / len(p), sum(b for _, b in p) / len(p)), f"way/{wid}")
    return out


def game_type_for(poi):
    """Cle du modele de lieu du jeu pour un lieu OSM, ou None."""
    tags = poi.get("tags") or {}
    if tags.get("amenity") == "school":
        name = (tags.get("name") or "").lower()
        if "calandreta" in name or "calendreta" in name:
            return "calandreta"
        if "coll" in name:
            return "collegi"
        if "maternelle" in name:
            return "mairala"
        return "primaria"
    if tags.get("amenity") in ("restaurant", "fast_food") and "pizza" in (tags.get("cuisine") or "") + (tags.get("name") or "").lower():
        return "pizza"
    for key, value, game_type in OSM_TYPES:
        if tags.get(key) == value:
            return game_type
    return None


def render_svg(osm_bytes, frame=None):
    """Carte SVG (texte) du cadre, aux couleurs de la Maleta."""
    f = dict(DEFAULT_FRAME, **(frame or {}))
    nodes, node_tags, ways, relations = _parse(osm_bytes, f)
    pts = lambda refs: [nodes[r] for r in refs]  # noqa: E731

    areas = {k: [] for k in ORDER}
    for t, mem in relations:
        if t.get("type") != "multipolygon":
            continue
        kind = _area_kind(t)
        if not kind:
            continue
        outer = [ways[ref][1] for ref, role in mem if ref in ways and role != "inner"]
        for ring in _rings(outer):
            p = pts(ring)
            if len(p) > 2 and _visible(p):
                areas[kind].append(_d_line(p) + " Z")
    for t, refs in ways.values():
        if len(refs) < 3 or refs[0] != refs[-1] or "building" in t:
            continue
        kind = _area_kind(t)
        if kind and _visible(pts(refs)):
            areas[kind].append(_d_line(pts(refs)) + " Z")

    buildings = [_d_line(pts(refs)) + " Z" for t, refs in ways.values()
                 if "building" in t and len(refs) > 2 and _visible(pts(refs), 20)]
    rivers, streams, paths, bridges = [], [], [], []
    roads = {k: [] for k in ROAD}
    labels = {}
    for t, refs in ways.values():
        if len(refs) < 2:
            continue
        p = pts(refs)
        if not _visible(p):
            continue
        if t.get("waterway") == "river":
            rivers.append(_d_line(p))
        elif t.get("waterway") in ("stream", "ditch", "canal"):
            streams.append(_d_line(p))
        hw = t.get("highway")
        if hw in ROAD:
            roads[hw].append(_d_line(p))
            if t.get("bridge") == "yes" and hw in ("primary", "secondary", "tertiary"):
                bridges.append(p)
            name = t.get("name")
            if name and hw in ("primary", "secondary", "tertiary", "residential", "unclassified"):
                length = sum(math.dist(p[i], p[i + 1]) for i in range(len(p) - 1))
                if p[-1][0] < p[0][0]:
                    p = p[::-1]
                if name not in labels or labels[name][0] < length:
                    labels[name] = (length, p, hw)
        elif hw in ("footway", "path", "steps", "pedestrian", "cycleway"):
            paths.append(_d_line(p))

    parts = []
    for kind in ORDER:
        if areas[kind]:
            st = STROKE.get(kind)
            stroke = f' stroke="{st}" stroke-width="2"' if st else ""
            parts.append(f'<path d="{" ".join(areas[kind])}" fill="{FILL[kind]}"{stroke} fill-rule="evenodd"/>')
    for width, color in ((118, "#5A9CC4"), (110, "#8EC5E0")):
        for d in rivers:
            parts.append(f'<path d="{d}" stroke="{color}" stroke-width="{width}" fill="none" '
                         'stroke-linecap="round" stroke-linejoin="round"/>')
    for d in streams:
        parts.append(f'<path d="{d}" stroke="#6FA9CF" stroke-width="4" fill="none" stroke-linecap="round"/>')
    if buildings:
        parts.append(f'<path d="{" ".join(buildings)}" fill="#DCC898" stroke="#B89A5E" stroke-width="1.5"/>')
    if paths:
        parts.append(f'<path d="{" ".join(paths)}" stroke="#9C7F55" stroke-width="2.5" fill="none" '
                     'stroke-dasharray="6 5" stroke-linecap="round"/>')
    casing, fills = [], []
    for hw in ROAD_ORDER:
        if roads[hw]:
            w, col = ROAD[hw]
            d = " ".join(roads[hw])
            casing.append(f'<path d="{d}" stroke="#1C1210" stroke-width="{w + 4}" fill="none" '
                          'stroke-linecap="round" stroke-linejoin="round"/>')
            fills.append(f'<path d="{d}" stroke="{col}" stroke-width="{w}" fill="none" '
                         'stroke-linecap="round" stroke-linejoin="round"/>')
    parts += casing + fills

    ldefs, ltexts = [], []
    for i, (name, (length, p, hw)) in enumerate(sorted(labels.items())):
        fs = 14 if hw in ("primary", "secondary") else 12
        if length < len(name) * fs * 0.62 + 20:
            continue
        if length < 400 and not all(-10 < x < WIDTH + 10 and -10 < y < HEIGHT + 10 for x, y in (p[0], p[-1])):
            continue
        ldefs.append(f'<path id="crl{i}" d="{_d_line(p)}"/>')
        halo = "#F5C518" if hw in ("primary", "secondary") else "#FFFDF6"
        ltexts.append(f'<text font-family="Manrope, sans-serif" font-weight="800" font-size="{fs}" fill="#1C1210" '
                      f'dy="{fs * 0.36:.1f}" stroke="{halo}" stroke-width="3" paint-order="stroke">'
                      f'<textPath href="#crl{i}" startOffset="50%" text-anchor="middle">{escape(name)}</textPath></text>')

    # Reperes (ce ne sont pas des lieux a trouver)
    marks = []
    pois = extract_pois(osm_bytes, f)

    def find(kind, part=""):
        return next((q for q in pois if q["kind"] == kind and part.lower() in q["name"].lower()), None)

    eg = find("amenity=place_of_worship")
    if eg:
        x, y = eg["x"] * WIDTH, eg["y"] * HEIGHT
        marks.append(f'<rect x="{x - 15:.0f}" y="{y - 15:.0f}" width="30" height="30" rx="8" fill="#FFF8E8" '
                     f'stroke="#1C1210" stroke-width="3"/><path d="M{x:.0f} {y - 10:.0f} V{y + 10:.0f} '
                     f'M{x - 7:.0f} {y - 3:.0f} H{x + 7:.0f}" stroke="#1C1210" stroke-width="3.5"/>')
        marks.append(_halo("Glèisa", x, y + 34, 14))
    vp = find("tourism=viewpoint")
    if vp:
        x, y = vp["x"] * WIDTH, vp["y"] * HEIGHT
        marks.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="13" fill="#FFF8E8" stroke="#1C1210" stroke-width="3"/>'
                     f'<path d="M{x:.0f} {y - 10:.0f} L{x + 4:.0f} {y:.0f} L{x:.0f} {y + 10:.0f} L{x - 4:.0f} {y:.0f} Z" fill="#B3141C"/>')
        marks.append(_halo("Taula d'orientacion", x + 10, y + 32, 13))
    for q in pois:
        if q["kind"] in ("leisure=park", "leisure=pitch") and q["name"]:
            name = q["name"].replace("Stade ", "Estadi ")
            marks.append(_halo(name, q["x"] * WIDTH, q["y"] * HEIGHT + 6, 14, "#2F5E2F"))
    if areas["cemetery"]:
        nums = [float(v) for v in re.findall(r"-?\d+\.?\d*", areas["cemetery"][0])]
        cx, cy = sum(nums[0::2]) / len(nums[0::2]), sum(nums[1::2]) / len(nums[1::2])
        marks.append(_halo("Cementèri", cx, cy + 5, 14, "#3E6B2A"))
    for p in bridges[:1]:
        x, y = sum(a for a, _ in p) / len(p), sum(b for _, b in p) / len(p)
        marks.append(_halo("Pont", x + 52, y - 14, 15))

    title = escape(f.get("title") or "")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}">'
        '<defs>'
        '<pattern id="ccrosses" width="22" height="22" patternUnits="userSpaceOnUse"><rect width="22" height="22" fill="#A9CC8E"/>'
        '<path d="M11 6 V16 M7 9.5 H15" stroke="#7FA866" stroke-width="2.2"/></pattern>'
        '<pattern id="cfields" width="30" height="30" patternUnits="userSpaceOnUse" patternTransform="rotate(30)">'
        '<rect width="30" height="30" fill="#E4E6BD"/><path d="M0 15 H30" stroke="#D5D8A8" stroke-width="3"/></pattern>'
        + "".join(ldefs) + '</defs>'
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#F3EAD2"/>' + "".join(parts) + "".join(ltexts) + "".join(marks)
        + (f'<text x="{WIDTH - 30}" y="64" text-anchor="end" font-family="Unbounded, sans-serif" font-weight="800" '
           f'font-size="40" fill="#1C1210" stroke="#FFF8E8" stroke-width="9" stroke-linejoin="round" '
           f'paint-order="stroke">{title}</text>' if title else "")
        + f'<text x="{WIDTH - 14}" y="{HEIGHT - 12}" text-anchor="end" font-family="Manrope, sans-serif" '
          f'font-weight="700" font-size="15" fill="#1C1210" opacity=".75" stroke="#F3EAD2" stroke-width="4" '
          f'paint-order="stroke">{escape(CREDIT)}</text></svg>'
    )
