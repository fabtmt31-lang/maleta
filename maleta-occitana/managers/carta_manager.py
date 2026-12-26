"""v1.94 : « Ont es ? » -- jeu de la carte de Senta Gabèla (Cintegabelle).

La borne dit une phrase en occitan (« Aquí crompi lo pan. ») ; le joueur
deplace le viseur de picto en picto sur la carte et valide le bon lieu.

- un TYPE de lieu (la bolangeriá) : nom oc/fr, pictogramme, son du nom,
  phrases (une tiree au hasard), message quand il y a plusieurs points ;
- un POINT : un lieu reel sur la carte (boutique, ecole...), avec son nom,
  son adresse, son logo, sa photo, le son de son nom, et s'il est
  « comerçant partenari ». x, y = picto ; door_x, door_y = vraie porte (un
  trait relie les deux quand le centre est trop dense). De 0 a 1 dans
  l'image de la carte. Un point « a placer » (placed = 0) n'est pas joue.

Fichiers : media/carta/sons (sons), media/carta/imatges (logos, photos,
pictos dessines), media/carta/mapa (fond de carte envoye). Carte et lieux
de depart : static/carta/senta-gabela.svg et .json.
"""

import datetime
import json
import math
import os
import random

import config
from db.database import get_db
from managers.upload_utils import safe_upload_name

KEY_MAP = "carta_map"
KEY_SEEDED = "carta_seeded"
AUDIO_EXTENSIONS = set(config.ALLOWED_AUDIO_EXTENSIONS) | {"webm"}
IMAGE_EXTENSIONS = set(config.ALLOWED_IMAGE_EXTENSIONS) | {"svg"}
PICTO_CHOICES = ["🥖", "🥩", "💅", "🏛️", "🧸", "✏️", "🎒", "🐦", "📰", "🏦", "🍕", "☕", "🍽️", "✂️", "💐",
                 "💊", "📮", "⛪", "🏥", "🚒", "⚽", "📚", "🛒", "🔧", "🍷", "🧀", "🥐", "🎨", "🎭", "🏊",
                 "🚌", "⛽", "🐴", "🌳", "🏰", "🎵"]
MIN_DISTANCE = 0.034          # ecart minimal entre deux pictos (en largeur de carte)


def _now_date():
    return datetime.date.today().isoformat()


def _setting(key, default=None):
    row = get_db().execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def _set_setting(key, value, commit=True):
    db = get_db()
    db.execute("INSERT INTO settings (key, value) VALUES (?, ?) "
               "ON CONFLICT(key) DO UPDATE SET value = excluded.value", (key, value))
    if commit:
        db.commit()


def _load_default_data():
    with open(config.CARTA_DEFAULT_DATA, encoding="utf-8") as f:
        return json.load(f)


# --- Fond de carte -----------------------------------------------------------------

def get_map():
    """{url, width, height, title, credit, custom, frame}."""
    try:
        stored = json.loads(_setting(KEY_MAP) or "{}")
    except ValueError:
        stored = {}
    default = _load_default_data()["map"]
    info = dict(default)
    info.update({k: v for k, v in stored.items() if k in ("filename", "width", "height", "title", "credit", "frame")})
    filename = info.get("filename")
    if filename and os.path.isfile(os.path.join(config.CARTA_MAP_DIR, filename)):
        info["url"] = "/media/carta/mapa/" + filename
        info["custom"] = True
    else:
        info["url"] = "/static/carta/senta-gabela.svg"
        info["custom"] = False
        info.update(width=default["width"], height=default["height"])
    info["ratio"] = round(info["width"] / max(1, info["height"]), 5)
    return info


def set_map_file(file_storage=None, svg_text=None, title=None, frame=None):
    """Nouveau fond de carte : une image envoyee, ou un SVG genere (OSM)."""
    os.makedirs(config.CARTA_MAP_DIR, exist_ok=True)
    old = get_map()
    if svg_text is not None:
        name = f"{os.urandom(4).hex()}_carta.svg"
        with open(os.path.join(config.CARTA_MAP_DIR, name), "w", encoding="utf-8") as f:
            f.write(svg_text)
        from managers import carta_osm
        width, height = carta_osm.WIDTH, carta_osm.HEIGHT
        credit = carta_osm.CREDIT
    else:
        name = _save(file_storage, config.CARTA_MAP_DIR, config.ALLOWED_CARTA_MAP_EXTENSIONS)
        if not name:
            raise ValueError("Aucun fichier choisi.")
        width, height = _image_size(os.path.join(config.CARTA_MAP_DIR, name))
        credit = ""
    value = {"filename": name, "width": width, "height": height, "title": title or old.get("title"),
             "credit": credit}
    if frame:
        value["frame"] = frame
    _set_setting(KEY_MAP, json.dumps(value, ensure_ascii=False))
    if old.get("custom") and old.get("filename") != name:
        _remove(config.CARTA_MAP_DIR, old.get("filename"))
    return get_map()


def reset_map():
    old = get_map()
    _set_setting(KEY_MAP, json.dumps({"title": old.get("title")}, ensure_ascii=False))
    if old.get("custom"):
        _remove(config.CARTA_MAP_DIR, old.get("filename"))


def _image_size(path):
    if path.lower().endswith(".svg"):
        import re
        with open(path, encoding="utf-8", errors="ignore") as f:
            head = f.read(4000)
        m = re.search(r'viewBox="\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)[\s,]+([\d.]+)', head)
        if m:
            return float(m.group(1)), float(m.group(2))
        return 1920, 935
    from PIL import Image
    with Image.open(path) as img:
        return img.size


# --- Depart : lieux de Senta Gabèla ---------------------------------------------------

def ensure_seeded():
    """Installe une seule fois les lieux de depart (types, phrases, points)."""
    if _setting(KEY_SEEDED):
        return False
    db = get_db()
    if db.execute("SELECT COUNT(*) AS n FROM carta_types").fetchone()["n"]:
        _set_setting(KEY_SEEDED, "1")
        return False
    install_default(commit=False)
    _set_setting(KEY_SEEDED, "1", commit=False)
    db.commit()
    return True


def install_default(commit=True):
    """Ajoute les types et lieux de depart qui manquent (rien n'est efface)."""
    data = _load_default_data()
    db = get_db()
    existing = {row["key"]: row["id"] for row in db.execute("SELECT id, key FROM carta_types") if row["key"]}
    added = 0
    for i, t in enumerate(data["types"], 1):
        if t["key"] in existing:
            continue
        cur = db.execute(
            "INSERT INTO carta_types (key, name_oc, name_fr, picto, multi_text, active, sort_order) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (t["key"], t["name_oc"], t["name_fr"], t["picto"], t.get("multi_text") or None,
             1 if t.get("active", 1) else 0, i))
        existing[t["key"]] = cur.lastrowid
        for j, ph in enumerate(t["phrases"], 1):
            db.execute("INSERT INTO carta_phrases (type_id, text_oc, text_fr, sort_order) VALUES (?, ?, ?, ?)",
                       (cur.lastrowid, ph["text_oc"], ph.get("text_fr"), j))
        added += 1
    refs = {row["osm_ref"] for row in db.execute("SELECT osm_ref FROM carta_points WHERE osm_ref IS NOT NULL")}
    has_points = {row["type_id"] for row in db.execute("SELECT DISTINCT type_id FROM carta_points")}
    for i, p in enumerate(data["points"], 1):
        type_id = existing.get(p["type"])
        if type_id is None or (p.get("osm_ref") and p["osm_ref"] in refs):
            continue
        if not p.get("osm_ref") and type_id in has_points:
            continue
        db.execute(
            "INSERT INTO carta_points (type_id, label, address, x, y, door_x, door_y, placed, osm_ref, sort_order) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (type_id, p.get("label") or None, p.get("address") or None, p["x"], p["y"], p.get("door_x"),
             p.get("door_y"), 1 if p.get("placed", 1) else 0, p.get("osm_ref"), i))
    if commit:
        db.commit()
    return added


# --- Types de lieux ---------------------------------------------------------------

def list_types(only_active=False):
    query = ("SELECT t.*, "
             "(SELECT COUNT(*) FROM carta_points p WHERE p.type_id = t.id) AS n_points, "
             "(SELECT COUNT(*) FROM carta_points p WHERE p.type_id = t.id AND p.active = 1 AND p.placed = 1) AS n_live, "
             "(SELECT COUNT(*) FROM carta_phrases f WHERE f.type_id = t.id) AS n_phrases, "
             "(SELECT COUNT(*) FROM carta_phrases f WHERE f.type_id = t.id AND f.audio_filename IS NOT NULL) AS n_phrase_audio "
             "FROM carta_types t ")
    if only_active:
        query += "WHERE t.active = 1 "
    return get_db().execute(query + "ORDER BY t.sort_order, t.id").fetchall()


def get_type(type_id):
    return get_db().execute("SELECT * FROM carta_types WHERE id = ?", (type_id,)).fetchone()


def save_type(type_id, name_oc, name_fr, picto, multi_text, active, audio=None, picto_image=None,
              clear_audio=False, clear_picto_image=False):
    name_oc = (name_oc or "").strip()
    if not name_oc:
        raise ValueError("Le nom en occitan est obligatoire.")
    fields = {"name_oc": name_oc, "name_fr": (name_fr or "").strip() or None,
              "picto": (picto or "").strip()[:8] or "📍", "multi_text": (multi_text or "").strip() or None,
              "active": 1 if active else 0}
    old = get_type(type_id) if type_id else None
    audio_name = save_audio(audio)
    image_name = save_image(picto_image)
    if audio_name or clear_audio:
        fields["audio_filename"] = audio_name
        if old:
            _remove(config.CARTA_AUDIO_DIR, old["audio_filename"])
    if image_name or clear_picto_image:
        fields["picto_filename"] = image_name
        if old:
            _remove(config.CARTA_IMAGES_DIR, old["picto_filename"])
    db = get_db()
    if old:
        db.execute("UPDATE carta_types SET " + ", ".join(f"{k} = ?" for k in fields) + " WHERE id = ?",
                   (*fields.values(), type_id))
    else:
        order = db.execute("SELECT COALESCE(MAX(sort_order), 0) + 1 AS n FROM carta_types").fetchone()["n"]
        fields["sort_order"] = order
        cur = db.execute(f"INSERT INTO carta_types ({', '.join(fields)}) VALUES ({', '.join('?' * len(fields))})",
                         tuple(fields.values()))
        type_id = cur.lastrowid
    db.commit()
    return type_id


def duplicate_type(type_id):
    t = get_type(type_id)
    if t is None:
        return None
    new_id = save_type(None, t["name_oc"] + " (còpia)", t["name_fr"], t["picto"], t["multi_text"], False)
    db = get_db()
    for ph in list_phrases(type_id):
        db.execute("INSERT INTO carta_phrases (type_id, text_oc, text_fr, sort_order) VALUES (?, ?, ?, ?)",
                   (new_id, ph["text_oc"], ph["text_fr"], ph["sort_order"]))
    db.commit()
    return new_id


def delete_type(type_id):
    t = get_type(type_id)
    if t is None:
        return
    phrases, points = list_phrases(type_id), list_points(type_id=type_id)
    db = get_db()
    db.execute("DELETE FROM carta_points WHERE type_id = ?", (type_id,))
    db.execute("DELETE FROM carta_phrases WHERE type_id = ?", (type_id,))
    db.execute("DELETE FROM carta_types WHERE id = ?", (type_id,))
    db.commit()
    _remove(config.CARTA_AUDIO_DIR, t["audio_filename"])
    _remove(config.CARTA_IMAGES_DIR, t["picto_filename"])
    for ph in phrases:
        _remove(config.CARTA_AUDIO_DIR, ph["audio_filename"])
    for p in points:
        _remove_point_files(p)


def set_type_active(type_id, active):
    db = get_db()
    db.execute("UPDATE carta_types SET active = ? WHERE id = ?", (1 if active else 0, type_id))
    db.commit()


# --- Phrases ----------------------------------------------------------------------

def list_phrases(type_id):
    return get_db().execute("SELECT * FROM carta_phrases WHERE type_id = ? ORDER BY sort_order, id",
                            (type_id,)).fetchall()


def get_phrase(phrase_id):
    return get_db().execute("SELECT * FROM carta_phrases WHERE id = ?", (phrase_id,)).fetchone()


def save_phrase(type_id, phrase_id, text_oc, text_fr, audio=None, clear_audio=False):
    text_oc = (text_oc or "").strip()
    if not text_oc:
        raise ValueError("La phrase en occitan est vide.")
    db = get_db()
    old = get_phrase(phrase_id) if phrase_id else None
    audio_name = save_audio(audio)
    if old and old["type_id"] == type_id:
        fields = {"text_oc": text_oc, "text_fr": (text_fr or "").strip() or None}
        if audio_name or clear_audio:
            fields["audio_filename"] = audio_name
            _remove(config.CARTA_AUDIO_DIR, old["audio_filename"])
        db.execute("UPDATE carta_phrases SET " + ", ".join(f"{k} = ?" for k in fields) + " WHERE id = ?",
                   (*fields.values(), phrase_id))
    else:
        order = db.execute("SELECT COALESCE(MAX(sort_order), 0) + 1 AS n FROM carta_phrases WHERE type_id = ?",
                           (type_id,)).fetchone()["n"]
        cur = db.execute("INSERT INTO carta_phrases (type_id, text_oc, text_fr, audio_filename, sort_order) "
                         "VALUES (?, ?, ?, ?, ?)", (type_id, text_oc, (text_fr or "").strip() or None, audio_name, order))
        phrase_id = cur.lastrowid
    db.commit()
    return phrase_id


def delete_phrase(phrase_id):
    ph = get_phrase(phrase_id)
    if ph is None:
        return None
    db = get_db()
    db.execute("DELETE FROM carta_phrases WHERE id = ?", (phrase_id,))
    db.commit()
    _remove(config.CARTA_AUDIO_DIR, ph["audio_filename"])
    return ph["type_id"]


# --- Points -----------------------------------------------------------------------

_POINT_SELECT = ("SELECT p.*, t.name_oc AS type_name_oc, t.name_fr AS type_name_fr, t.picto AS picto, "
                 "t.picto_filename AS picto_filename, t.active AS type_active, t.key AS type_key "
                 "FROM carta_points p JOIN carta_types t ON t.id = p.type_id ")


def list_points(type_id=None):
    if type_id:
        return get_db().execute(_POINT_SELECT + "WHERE p.type_id = ? ORDER BY p.sort_order, p.id",
                                (type_id,)).fetchall()
    return get_db().execute(_POINT_SELECT + "ORDER BY t.sort_order, t.id, p.sort_order, p.id").fetchall()


def get_point(point_id):
    return get_db().execute(_POINT_SELECT + "WHERE p.id = ?", (point_id,)).fetchone()


def _clamp(value, default=None):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return default
    if math.isnan(value):
        return default
    return max(0.0, min(1.0, value))


def _clean_date(value):
    value = (value or "").strip()
    try:
        return datetime.date.fromisoformat(value).isoformat() if value else None
    except ValueError:
        return None


def save_point(point_id, type_id, values, files=None):
    """values : label, address, x, y, door_x, door_y, partner, partner_from,
    partner_to, active, placed ; files : logo, photo, name_audio (+ clear_*)."""
    files = files or {}
    if get_type(type_id) is None:
        raise ValueError("Type de lieu inconnu.")
    old = get_point(point_id) if point_id else None
    fields = {"type_id": type_id, "label": (values.get("label") or "").strip() or None,
              "address": (values.get("address") or "").strip() or None,
              "partner": 1 if values.get("partner") else 0,
              "partner_from": _clean_date(values.get("partner_from")),
              "partner_to": _clean_date(values.get("partner_to")),
              "active": 1 if values.get("active", True) else 0}
    for key in ("x", "y"):
        fields[key] = _clamp(values.get(key), old[key] if old else 0.5)
    for key in ("door_x", "door_y"):
        if key in values:
            fields[key] = _clamp(values.get(key))
    if "placed" in values:
        fields["placed"] = 1 if values.get("placed") else 0
    for key, saver, directory in (("logo", save_image, config.CARTA_IMAGES_DIR),
                                  ("photo", save_image, config.CARTA_IMAGES_DIR),
                                  ("name_audio", save_audio, config.CARTA_AUDIO_DIR)):
        column = f"{key}_filename"
        name = saver(files.get(key))
        if name or files.get(f"clear_{key}"):
            fields[column] = name
            if old:
                _remove(directory, old[column])
    db = get_db()
    if old:
        db.execute("UPDATE carta_points SET " + ", ".join(f"{k} = ?" for k in fields) + " WHERE id = ?",
                   (*fields.values(), point_id))
    else:
        order = db.execute("SELECT COALESCE(MAX(sort_order), 0) + 1 AS n FROM carta_points").fetchone()["n"]
        fields["sort_order"] = order
        fields.setdefault("placed", 1)
        cur = db.execute(f"INSERT INTO carta_points ({', '.join(fields)}) VALUES ({', '.join('?' * len(fields))})",
                         tuple(fields.values()))
        point_id = cur.lastrowid
    db.commit()
    return point_id


def move_point(point_id, x, y, door=False):
    """Glisser sur la carte (admin) : deplace le picto, ou la vraie porte.
    Un point « a placer » devient place."""
    x, y = _clamp(x), _clamp(y)
    if x is None or y is None:
        raise ValueError("Position invalide.")
    db = get_db()
    if door:
        db.execute("UPDATE carta_points SET door_x = ?, door_y = ? WHERE id = ?", (x, y, point_id))
    else:
        db.execute("UPDATE carta_points SET x = ?, y = ?, placed = 1 WHERE id = ?", (x, y, point_id))
    db.commit()


def duplicate_point(point_id):
    p = get_point(point_id)
    if p is None:
        return None
    return save_point(None, p["type_id"], {
        "label": (p["label"] or "") + " (còpia)" if p["label"] else "", "address": p["address"],
        "x": min(1, p["x"] + 0.03), "y": min(1, p["y"] + 0.03), "partner": False, "active": False, "placed": p["placed"]})


def delete_point(point_id):
    p = get_point(point_id)
    if p is None:
        return
    db = get_db()
    db.execute("DELETE FROM carta_points WHERE id = ?", (point_id,))
    db.commit()
    _remove_point_files(p)


def set_point_active(point_id, active):
    db = get_db()
    db.execute("UPDATE carta_points SET active = ? WHERE id = ?", (1 if active else 0, point_id))
    db.commit()


def _remove_point_files(p):
    _remove(config.CARTA_IMAGES_DIR, p["logo_filename"])
    _remove(config.CARTA_IMAGES_DIR, p["photo_filename"])
    _remove(config.CARTA_AUDIO_DIR, p["name_audio_filename"])


def partner_now(point, today=None):
    """Partenaire aujourd'hui (case cochee et dans la periode, si elle est saisie)."""
    if not point["partner"]:
        return False
    today = today or _now_date()
    if point["partner_from"] and today < point["partner_from"]:
        return False
    if point["partner_to"] and today > point["partner_to"]:
        return False
    return True


def summary():
    db = get_db()
    row = db.execute(
        "SELECT COUNT(*) AS n, COALESCE(SUM(p.placed), 0) AS placed, COALESCE(SUM(p.partner), 0) AS partners, "
        "COALESCE(SUM(CASE WHEN p.osm_ref IS NOT NULL THEN 1 ELSE 0 END), 0) AS osm "
        "FROM carta_points p JOIN carta_types t ON t.id = p.type_id").fetchone()
    types = db.execute("SELECT COUNT(*) AS n, COALESCE(SUM(active), 0) AS a FROM carta_types").fetchone()
    return {"points": row["n"], "placed": row["placed"], "to_place": row["n"] - row["placed"],
            "partners": row["partners"], "osm": row["osm"], "types": types["n"], "types_active": types["a"],
            "playable": len(playable_types())}


# --- Ecartement automatique des pictos (« en eventail ») -----------------------------

def spread(points, ratio, min_distance=MIN_DISTANCE, iterations=80):
    """Ecarte les pictos trop proches les uns des autres, en les gardant pres
    de leur porte. points : [{id, x, y, door_x, door_y}] (modifies en place,
    renvoyes). ratio : largeur / hauteur de la carte."""
    pts = [p for p in points if p.get("x") is not None]
    for p in pts:
        p.setdefault("door_x", p["x"])
        p.setdefault("door_y", p["y"])
        if p["door_x"] is None:
            p["door_x"], p["door_y"] = p["x"], p["y"]
    for _ in range(iterations):
        moved = False
        for i, a in enumerate(pts):
            for b in pts[i + 1:]:
                dx = (b["x"] - a["x"])
                dy = (b["y"] - a["y"]) / ratio
                dist = math.hypot(dx, dy)
                if dist >= min_distance:
                    continue
                if dist < 1e-6:
                    angle = random.uniform(0, 2 * math.pi)
                    dx, dy, dist = math.cos(angle) * 1e-3, math.sin(angle) * 1e-3, 1e-3
                push = (min_distance - dist) / 2
                ux, uy = dx / dist, dy / dist
                a["x"] -= ux * push
                a["y"] -= uy * push * ratio
                b["x"] += ux * push
                b["y"] += uy * push * ratio
                moved = True
        for p in pts:
            # petit rappel vers la porte, et rester dans la carte
            p["x"] += (p["door_x"] - p["x"]) * 0.02
            p["y"] += (p["door_y"] - p["y"]) * 0.02
            p["x"] = min(0.98, max(0.02, p["x"]))
            p["y"] = min(0.96, max(0.04, p["y"]))
        if not moved:
            break
    return points


def auto_spread():
    """Admin : ecarte tous les pictos places (le trait garde la vraie porte)."""
    ratio = get_map()["ratio"]
    rows = [dict(r) for r in list_points() if r["placed"]]
    for r in rows:
        if r["door_x"] is None:
            r["door_x"], r["door_y"] = r["x"], r["y"]
            r["x"], r["y"] = r["door_x"], r["door_y"]
    spread(rows, ratio)
    db = get_db()
    for r in rows:
        db.execute("UPDATE carta_points SET x = ?, y = ?, door_x = ?, door_y = ? WHERE id = ?",
                   (round(r["x"], 5), round(r["y"], 5), r["door_x"], r["door_y"], r["id"]))
    db.commit()
    return len(rows)


# --- Import OpenStreetMap -------------------------------------------------------------

def osm_candidates(osm_bytes, frame=None):
    """Lieux d'OSM qui correspondent a un type du jeu et ne sont pas encore
    dans le jeu (meme reference OSM)."""
    from managers import carta_osm
    keys = {row["key"]: row for row in list_types() if row["key"]}
    known = {row["osm_ref"] for row in get_db().execute("SELECT osm_ref FROM carta_points WHERE osm_ref IS NOT NULL")}
    out = []
    for poi in carta_osm.extract_pois(osm_bytes, frame):
        key = carta_osm.game_type_for(poi)
        if not key or poi["osm_ref"] in known:
            continue
        t = keys.get(key)
        out.append({"osm_ref": poi["osm_ref"], "name": poi["name"], "street": poi["street"], "x": poi["x"],
                    "y": poi["y"], "type_key": key, "type_id": t["id"] if t else None,
                    "type_name": t["name_oc"] if t else key, "picto": t["picto"] if t else "📍"})
    return out


def import_osm_points(candidates):
    """Ajoute les lieux choisis (puis ecartement automatique)."""
    db = get_db()
    added = 0
    for c in candidates:
        if not c.get("type_id"):
            continue
        db.execute("INSERT INTO carta_points (type_id, label, address, x, y, door_x, door_y, placed, osm_ref, sort_order) "
                   "VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, 999)",
                   (c["type_id"], c.get("name") or None, c.get("street") or None, c["x"], c["y"], c["x"], c["y"],
                    c["osm_ref"]))
        added += 1
    db.commit()
    if added:
        auto_spread()
    return added


# --- Pour la borne ---------------------------------------------------------------------

def _audio_url(name):
    return "/media/carta/sons/" + name if name else None


def _phrase_audio_url(name):
    """v1.98 : None si l'enregistrement n'existe plus sur le disque -- la
    phrase est alors traitee comme une phrase sans son (texte tout de suite)."""
    return _audio_url(name) if name and os.path.isfile(os.path.join(config.CARTA_AUDIO_DIR, name)) else None


def silent_phrases():
    """Phrases des types jouables qui n'ont pas d'enregistrement."""
    return [f for t in playable_types() for f in list_phrases(t["id"]) if not _phrase_audio_url(f["audio_filename"])]


def _image_url(name):
    return "/media/carta/imatges/" + name if name else None


def playable_types():
    """Types actifs avec au moins une phrase et un point place et actif."""
    db = get_db()
    rows = db.execute(
        "SELECT t.* FROM carta_types t WHERE t.active = 1 "
        "AND EXISTS (SELECT 1 FROM carta_phrases f WHERE f.type_id = t.id) "
        "AND EXISTS (SELECT 1 FROM carta_points p WHERE p.type_id = t.id AND p.active = 1 AND p.placed = 1) "
        "ORDER BY t.sort_order, t.id").fetchall()
    return rows


def kiosk_data():
    """Carte, pictos (tous les points places et actifs) et types jouables."""
    today = _now_date()
    types = {t["id"]: t for t in playable_types()}
    points = []
    for p in list_points():
        if not (p["active"] and p["placed"] and p["type_active"]):
            continue
        points.append({
            "id": p["id"], "type_id": p["type_id"], "x": p["x"], "y": p["y"],
            "door_x": p["door_x"], "door_y": p["door_y"], "picto": p["picto"] or "📍",
            "picto_image": _image_url(p["picto_filename"]), "label": p["label"] or "",
            "address": p["address"] or "", "partner": partner_now(p, today),
            "logo": _image_url(p["logo_filename"]), "photo": _image_url(p["photo_filename"]),
            "name_audio": _audio_url(p["name_audio_filename"]),
            "name_oc": p["type_name_oc"], "name_fr": p["type_name_fr"] or "",
        })
    rounds = []
    for t in types.values():
        phrases = [{"text_oc": f["text_oc"], "text_fr": f["text_fr"] or "", "audio": _phrase_audio_url(f["audio_filename"])}
                   for f in list_phrases(t["id"])]
        rounds.append({"type_id": t["id"], "name_oc": t["name_oc"], "name_fr": t["name_fr"] or "",
                       "picto": t["picto"] or "📍", "audio": _audio_url(t["audio_filename"]),
                       "multi_text": t["multi_text"] or "", "phrases": phrases})
    return {"map": get_map(), "points": points, "types": rounds}


def partners():
    """Partenaires du moment (diapositive de remerciement de la veille)."""
    today = _now_date()
    return [{"label": p["label"] or p["type_name_oc"], "logo": _image_url(p["logo_filename"]),
             "picto": p["picto"] or "📍", "address": p["address"] or ""}
            for p in list_points() if p["active"] and partner_now(p, today)]


# --- Fichiers ---------------------------------------------------------------------

def _save(file_storage, target_dir, allowed):
    if file_storage is None or not getattr(file_storage, "filename", None):
        return None
    filename, ext = safe_upload_name(file_storage.filename)
    if ext not in allowed:
        raise ValueError(f"extension .{ext} non autorisée (autorisé : {', '.join(sorted(allowed))})")
    os.makedirs(target_dir, exist_ok=True)
    name = f"{os.urandom(4).hex()}_{filename}"
    file_storage.save(os.path.join(target_dir, name))
    return name


def save_audio(file_storage):
    return _save(file_storage, config.CARTA_AUDIO_DIR, AUDIO_EXTENSIONS)


def save_image(file_storage):
    return _save(file_storage, config.CARTA_IMAGES_DIR, IMAGE_EXTENSIONS)


def _remove(directory, filename):
    if not filename:
        return
    path = os.path.join(directory, os.path.basename(filename))
    try:
        if os.path.isfile(path):
            os.remove(path)
    except OSError:
        pass


# --- Export / import du contenu (Transfert) --------------------------------------------

def export_rows():
    """Types, phrases, points (avec les noms de fichiers) et fond de carte."""
    db = get_db()
    return {
        "types": [dict(r) for r in db.execute("SELECT * FROM carta_types ORDER BY id")],
        "phrases": [dict(r) for r in db.execute("SELECT * FROM carta_phrases ORDER BY id")],
        "points": [dict(r) for r in db.execute("SELECT * FROM carta_points ORDER BY id")],
        "map": json.loads(_setting(KEY_MAP) or "{}"),
    }


def export_files():
    """[(dossier, nom)] des fichiers utilises."""
    data = export_rows()
    files = []
    for t in data["types"]:
        files += [(config.CARTA_AUDIO_DIR, t["audio_filename"]), (config.CARTA_IMAGES_DIR, t["picto_filename"])]
    for ph in data["phrases"]:
        files.append((config.CARTA_AUDIO_DIR, ph["audio_filename"]))
    for p in data["points"]:
        files += [(config.CARTA_IMAGES_DIR, p["logo_filename"]), (config.CARTA_IMAGES_DIR, p["photo_filename"]),
                  (config.CARTA_AUDIO_DIR, p["name_audio_filename"])]
    if data["map"].get("filename"):
        files.append((config.CARTA_MAP_DIR, data["map"]["filename"]))
    return [(d, f) for d, f in files if f]


def export_file_kinds():
    """[(type de media de content_transfer, nom)] des fichiers utilises."""
    kinds = {config.CARTA_AUDIO_DIR: "carta_audio", config.CARTA_IMAGES_DIR: "carta_image",
             config.CARTA_MAP_DIR: "carta_map"}
    return [(kinds[d], f) for d, f in export_files()]


_FILE_KINDS = {"audio_filename": "carta_audio", "picto_filename": "carta_image", "logo_filename": "carta_image",
               "photo_filename": "carta_image", "name_audio_filename": "carta_audio"}


_TYPE_COLS = ("key", "name_oc", "name_fr", "picto", "picto_filename", "audio_filename", "multi_text", "active",
              "sort_order")
_PHRASE_COLS = ("text_oc", "text_fr", "audio_filename", "sort_order")
_POINT_COLS = ("label", "address", "x", "y", "door_x", "door_y", "placed", "logo_filename", "photo_filename",
               "name_audio_filename", "partner", "partner_from", "partner_to", "osm_ref", "active", "sort_order")


def import_rows_nocommit(data, replace=True, import_file=None):
    """Remplace le contenu du jeu par celui d'un export. import_file(kind,
    nom) copie un fichier de l'archive et renvoie son nom local (ou None)."""
    if import_file is not None:
        def remap(rows):
            out = []
            for row in rows or []:
                row = dict(row)
                for col, kind in _FILE_KINDS.items():
                    if row.get(col):
                        row[col] = import_file(kind, row[col])
                out.append(row)
            return out
        data = dict(data, types=remap(data.get("types")), phrases=remap(data.get("phrases")),
                    points=remap(data.get("points")))
        if isinstance(data.get("map"), dict) and data["map"].get("filename"):
            local = import_file("carta_map", data["map"]["filename"])
            data["map"] = dict(data["map"], filename=local) if local else {"title": data["map"].get("title")}
    db = get_db()
    if replace:
        db.execute("DELETE FROM carta_points")
        db.execute("DELETE FROM carta_phrases")
        db.execute("DELETE FROM carta_types")
    type_cols, phrase_cols, point_cols = _TYPE_COLS, _PHRASE_COLS, _POINT_COLS
    ids = {}
    for t in data.get("types") or []:
        if not t.get("name_oc"):
            continue
        cur = db.execute(f"INSERT INTO carta_types ({', '.join(type_cols)}) VALUES ({', '.join('?' * len(type_cols))})",
                         tuple(t.get(c) if c not in ("active", "sort_order") else int(t.get(c) or 0) for c in type_cols))
        ids[t.get("id")] = cur.lastrowid
    for ph in data.get("phrases") or []:
        if ph.get("type_id") in ids and ph.get("text_oc"):
            db.execute(f"INSERT INTO carta_phrases (type_id, {', '.join(phrase_cols)}) VALUES (?, {', '.join('?' * len(phrase_cols))})",
                       (ids[ph["type_id"]], *(ph.get(c) for c in phrase_cols)))
    for p in data.get("points") or []:
        if p.get("type_id") in ids:
            db.execute(f"INSERT INTO carta_points (type_id, {', '.join(point_cols)}) VALUES (?, {', '.join('?' * len(point_cols))})",
                       (ids[p["type_id"]], *(p.get(c) for c in point_cols)))
    if isinstance(data.get("map"), dict):
        _set_setting(KEY_MAP, json.dumps(data["map"], ensure_ascii=False), commit=False)
    _set_setting(KEY_SEEDED, "1", commit=False)
    return len(ids)


def merge_rows_nocommit(data, import_file=None):
    """v1.98 : import « Ajouter » -- garde les types, phrases, lieux et la carte
    de la borne ; ajoute ce qui manque et complete les cases vides (son, logo,
    traduction...). Renvoie (ajoutes, deja_presents, completes, avertissements)."""
    from managers.label_manager import normalize
    db = get_db()
    added = known = completed = 0
    warnings = []

    def value(row, col):
        got = row.get(col)
        if got and col in _FILE_KINDS and import_file is not None:
            got = import_file(_FILE_KINDS[col], got)
        return got if got != "" else None

    def complete(table, current, row, cols):
        """Remplit les seules cases vides. Renvoie 1 si quelque chose a change."""
        fields = {}
        for col in cols:
            if current[col] in (None, "") and row.get(col):
                got = value(row, col)
                if got:
                    fields[col] = got
        if not fields:
            return 0
        db.execute(f"UPDATE {table} SET {', '.join(c + ' = ?' for c in fields)} WHERE id = ?",
                   (*fields.values(), current["id"]))
        return 1

    def insert(table, row, cols, **extra):
        fields = {c: value(row, c) for c in cols}
        for c in ("active", "sort_order", "placed", "partner"):
            if c in fields:
                fields[c] = int(fields[c] or 0)
        fields.update(extra)
        return db.execute(f"INSERT INTO {table} ({', '.join(fields)}) VALUES ({', '.join('?' * len(fields))})",
                          tuple(fields.values())).lastrowid

    ids = {}
    types = [dict(r) for r in db.execute("SELECT * FROM carta_types ORDER BY id")]
    for t in data.get("types") or []:
        if not t.get("name_oc"):
            continue
        current = next((c for c in types if (t.get("key") and c["key"] == t["key"])
                        or normalize(c["name_oc"]) == normalize(t["name_oc"])), None)
        if current is None:
            ids[t.get("id")] = insert("carta_types", t, _TYPE_COLS)
            added += 1
        else:
            ids[t.get("id")] = current["id"]
            known += 1
            completed += complete("carta_types", current, t, ("name_fr", "picto_filename", "audio_filename", "multi_text"))

    phrases = [dict(r) for r in db.execute("SELECT * FROM carta_phrases ORDER BY id")]
    for ph in data.get("phrases") or []:
        type_id = ids.get(ph.get("type_id"))
        if type_id is None or not ph.get("text_oc"):
            continue
        current = next((c for c in phrases if c["type_id"] == type_id
                        and normalize(c["text_oc"]) == normalize(ph["text_oc"])), None)
        if current is None:
            insert("carta_phrases", ph, _PHRASE_COLS, type_id=type_id)
            added += 1
        else:
            known += 1
            completed += complete("carta_phrases", current, ph, ("text_fr", "audio_filename"))

    # Les positions n'ont de sens que sur la meme carte.
    try:
        here = json.loads(_setting(KEY_MAP) or "{}")
    except ValueError:
        here = {}
    same_map = (here.get("filename") or None) == ((data.get("map") or {}).get("filename") or None)
    points = [dict(r) for r in db.execute("SELECT * FROM carta_points ORDER BY id")]
    unplaced = 0

    def is_same(c, p, type_id):
        if c["type_id"] != type_id:
            return False
        if c["osm_ref"] and p.get("osm_ref"):
            return c["osm_ref"] == p["osm_ref"]
        if c["label"] and p.get("label"):
            return normalize(c["label"]) == normalize(p["label"])
        if not c["placed"] or not p.get("placed"):
            return True  # un des deux n'est pas encore place : le meme lieu a completer
        return same_map and abs(c["x"] - p["x"]) < 0.02 and abs(c["y"] - p["y"]) < 0.02

    for p in data.get("points") or []:
        type_id = ids.get(p.get("type_id"))
        if type_id is None:
            continue
        current = next((c for c in points if is_same(c, p, type_id)), None)
        if current is None:
            extra = {"type_id": type_id}
            if not same_map and p.get("placed"):
                extra["placed"] = 0
                unplaced += 1
            insert("carta_points", p, _POINT_COLS, **extra)
            added += 1
            continue
        points.remove(current)  # un lieu de la borne ne correspond qu'a un seul lieu du fichier
        known += 1
        done = complete("carta_points", current, p, ("label", "address", "logo_filename", "photo_filename",
                                                      "name_audio_filename", "osm_ref"))
        if same_map and not current["placed"] and p.get("placed"):
            db.execute("UPDATE carta_points SET x = ?, y = ?, door_x = ?, door_y = ?, placed = 1 WHERE id = ?",
                       (p.get("x"), p.get("y"), p.get("door_x"), p.get("door_y"), current["id"]))
            done = 1
        completed += done
    if completed:
        warnings.append(f"Ont es ? : {completed} élément(s) déjà présents complétés (son, logo, position…)")
    if unplaced:
        warnings.append(f"Ont es ? : {unplaced} lieu(x) ajouté(s) à placer — le fichier utilise une autre carte que la borne")
    _set_setting(KEY_SEEDED, "1", commit=False)
    return added, known - completed if known > completed else 0, completed, warnings
