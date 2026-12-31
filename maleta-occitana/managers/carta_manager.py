"""v1.94 : « Ont es ? » -- jeu de la carte de Senta Gabèla (Cintegabelle).

La borne dit une phrase en occitan (« Aquí crompi lo pan. ») ; le joueur
deplace le viseur de picto en picto sur la carte et valide le bon lieu.

v1.99 : on part des phrases, plus des types de lieux.
- une PHRASE (carta_questions) : texte oc/fr, son, message s'il y a plusieurs
  bonnes reponses, et la liste des LIEUX qui repondent (carta_answers) ;
- un LIEU (carta_places) : pictogramme, nom oc/fr et son de ce nom ; nom du
  commerce, adresse, logo, photo, « comerçant partenari ». x, y = picto ;
  door_x, door_y = vraie porte (un trait relie les deux quand le centre est
  trop dense). De 0 a 1 dans l'image de la carte. Un lieu « a placer »
  (placed = 0) n'est pas joue.
- un MODELE (« bolangier ») : nom, picto et phrase tout prets pour un nouveau
  lieu (static/carta/senta-gabela.json) ; aucun modele n'est obligatoire.
Un meme fichier (son du nom de deux coiffeurs) peut servir a plusieurs lieux :
il n'est efface que quand plus rien ne l'utilise (_drop_file).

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
KEY_V2 = "carta_v2"            # v1.99 : contenu repris dans carta_places / carta_questions
MIN_PLAYABLE = 3               # phrases jouables et lieux sur la carte, au moins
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


# --- Depart, et reprise du contenu d'avant la v1.99 --------------------------------------

def _legacy_default():
    """Contenu de depart au format « types, phrases, lieux »."""
    data = _load_default_data()
    types = [dict(t, id=t["key"], sort_order=i) for i, t in enumerate(data["types"], 1)]
    phrases = [dict(ph, type_id=t["key"]) for t in data["types"] for ph in t["phrases"]]
    points = [dict(p, type_id=p["type"], sort_order=i) for i, p in enumerate(data["points"], 1)]
    return {"types": types, "phrases": phrases, "points": points}


def convert_legacy(data):
    """v1.98 et avant (type -> phrases, type -> lieux) vers la v1.99 (phrase ->
    lieux) : chaque lieu recoit le nom et le picto de son type, chaque phrase
    tous les lieux de son type. Le jeu ne change donc pas. Rien n'est perdu :
    une phrase sans lieu et un lieu sans phrase sont gardes."""
    types = {t.get("id"): t for t in data.get("types") or [] if t.get("name_oc")}
    order = {tid: i for i, tid in enumerate(sorted(types, key=lambda k: (types[k].get("sort_order") or 0)))}
    places, by_type = [], {}
    points = [p for p in data.get("points") or [] if p.get("type_id") in types]
    points.sort(key=lambda p: (order[p["type_id"]], p.get("sort_order") or 0))
    for n, p in enumerate(points, 1):
        t = types[p["type_id"]]
        place = {c: p.get(c) for c in _PLACE_COLS}
        place.update({c: t.get(c) for c in ("key", "name_oc", "name_fr", "picto", "picto_filename", "audio_filename")})
        place.update(id=n, sort_order=n, placed=1 if p.get("placed", 1) else 0,
                     active=1 if p.get("active", 1) and t.get("active", 1) else 0)
        places.append(place)
        by_type.setdefault(p["type_id"], []).append(n)
    questions = []
    phrases = [f for f in data.get("phrases") or [] if f.get("type_id") in types and f.get("text_oc")]
    phrases.sort(key=lambda f: (order[f["type_id"]], f.get("sort_order") or 0))
    for n, f in enumerate(phrases, 1):
        t = types[f["type_id"]]
        questions.append({"id": n, "text_oc": f["text_oc"], "text_fr": f.get("text_fr"),
                          "audio_filename": f.get("audio_filename"), "multi_text": t.get("multi_text"),
                          "active": 1 if t.get("active", 1) else 0, "sort_order": n,
                          "places": list(by_type.get(f["type_id"], []))})
    return {"version": 2, "places": places, "questions": questions, "map": data.get("map")}


def normalize_data(data):
    """Contenu d'un export, ancien ou nouveau, au format v1.99."""
    data = data or {}
    return data if "questions" in data or "places" in data else convert_legacy(data)


def _insert(table, row, cols):
    fields = {c: row.get(c) if row.get(c) != "" else None for c in cols}
    for c in ("active", "sort_order", "placed", "partner"):
        if c in fields:
            fields[c] = int(fields[c] or 0)
    for c in ("x", "y"):
        if c in fields:
            fields[c] = _clamp(fields[c], 0.5)
    return get_db().execute(f"INSERT INTO {table} ({', '.join(fields)}) VALUES ({', '.join('?' * len(fields))})",
                            tuple(fields.values())).lastrowid


def _link(question_id, place_id):
    get_db().execute("INSERT OR IGNORE INTO carta_answers (question_id, place_id) VALUES (?, ?)", (question_id, place_id))


def _insert_all(data):
    ids = {p.get("id"): _insert("carta_places", p, _PLACE_COLS) for p in data.get("places") or [] if p.get("name_oc")}
    for q in data.get("questions") or []:
        if not q.get("text_oc"):
            continue
        question_id = _insert("carta_questions", q, _QUESTION_COLS)
        for place_id in q.get("places") or []:
            if place_id in ids:
                _link(question_id, ids[place_id])
    return ids


def ensure_seeded():
    """Une seule fois : reprend le contenu de la v1.98, ou installe les lieux
    de depart sur une borne neuve."""
    if _setting(KEY_V2):
        return False
    db = get_db()
    # Verrou d'ecriture d'abord : l'admin et la borne peuvent arriver ensemble.
    if not db.in_transaction:
        db.execute("BEGIN IMMEDIATE")
        if _setting(KEY_V2):
            db.rollback()
            return False
    legacy = {name: [dict(r) for r in db.execute(f"SELECT * FROM {table} ORDER BY id")]
              for name, table in (("types", "carta_types"), ("phrases", "carta_phrases"), ("points", "carta_points"))}
    if legacy["types"]:
        _insert_all(convert_legacy(legacy))
    elif not _setting(KEY_SEEDED):
        _insert_all(convert_legacy(_legacy_default()))
    _set_setting(KEY_SEEDED, "1", commit=False)
    _set_setting(KEY_V2, "1", commit=False)
    db.commit()
    return True


# --- Modeles de lieux -----------------------------------------------------------------

def _norm(text):
    from managers.label_manager import normalize
    return normalize(text or "")


def _same_kind(a, b):
    """Deux boulangeries : meme modele, ou meme nom occitan."""
    return bool(a["key"] and a["key"] == b["key"]) or _norm(a["name_oc"]) == _norm(b["name_oc"])


def list_models():
    """Pour un nouveau lieu : d'abord les lieux deja sur la borne (un par
    sorte, avec leur nom corrige et leur son), puis les modeles livres."""
    out = []
    for p in list_places():
        if not any(_same_kind(p, m) for m in out):
            out.append({"key": p["key"], "name_oc": p["name_oc"], "name_fr": p["name_fr"], "picto": p["picto"] or "📍",
                        "place_id": p["id"], "phrases": []})
    for t in _load_default_data()["types"]:
        model = {"key": t["key"], "name_oc": t["name_oc"], "name_fr": t["name_fr"], "picto": t["picto"],
                 "place_id": None, "phrases": [ph["text_oc"] for ph in t["phrases"]]}
        same = next((m for m in out if _same_kind(model, m)), None)
        if same:
            same["phrases"] = model["phrases"]
        else:
            out.append(model)
    questions = list_questions()
    places = {p["id"]: p for p in list_places()}
    for i, m in enumerate(out):
        texts = {_norm(t) for t in m["phrases"]}
        m["index"] = i
        # Phrases deja reliees a un lieu de cette sorte (ou phrase du modele)
        m["questions"] = [q["id"] for q in questions
                          if any(_same_kind(places[pid], m) for pid in q["places"]) or _norm(q["text_oc"]) in texts]
    return out


# --- Phrases ----------------------------------------------------------------------

def list_questions():
    """Toutes les phrases, avec « places » (lieux des bonnes reponses), « live »
    (ceux qui sont sur la carte de la borne) et « audio » (None si absent)."""
    db = get_db()
    answers = {}
    for row in db.execute("SELECT a.question_id, a.place_id, p.active, p.placed FROM carta_answers a "
                          "JOIN carta_places p ON p.id = a.place_id ORDER BY p.sort_order, p.id"):
        answers.setdefault(row["question_id"], []).append(row)
    out = []
    for row in db.execute("SELECT * FROM carta_questions ORDER BY sort_order, id"):
        q = dict(row)
        links = answers.get(q["id"], [])
        q["places"] = [a["place_id"] for a in links]
        q["live"] = [a["place_id"] for a in links if a["active"] and a["placed"]]
        q["audio"] = _phrase_audio_url(q["audio_filename"])
        out.append(q)
    return out


def get_question(question_id):
    return next((q for q in list_questions() if q["id"] == question_id), None)


def save_question(question_id, text_oc, text_fr, multi_text=None, active=True, place_ids=None, audio=None,
                  clear_audio=False):
    """place_ids : lieux des bonnes reponses (None : ne pas y toucher)."""
    text_oc = (text_oc or "").strip()
    if not text_oc:
        raise ValueError("La phrase en occitan est vide.")
    old = get_question(question_id) if question_id else None
    fields = {"text_oc": text_oc, "text_fr": (text_fr or "").strip() or None,
              "multi_text": (multi_text or "").strip() or None, "active": 1 if active else 0}
    audio_name = save_audio(audio)
    if audio_name or clear_audio:
        fields["audio_filename"] = audio_name
    db = get_db()
    if old:
        db.execute("UPDATE carta_questions SET " + ", ".join(f"{k} = ?" for k in fields) + " WHERE id = ?",
                   (*fields.values(), question_id))
    else:
        fields["sort_order"] = db.execute("SELECT COALESCE(MAX(sort_order), 0) + 1 AS n FROM carta_questions").fetchone()["n"]
        question_id = db.execute(
            f"INSERT INTO carta_questions ({', '.join(fields)}) VALUES ({', '.join('?' * len(fields))})",
            tuple(fields.values())).lastrowid
    if place_ids is not None:
        known = {r["id"] for r in db.execute("SELECT id FROM carta_places")}
        db.execute("DELETE FROM carta_answers WHERE question_id = ?", (question_id,))
        for place_id in place_ids:
            if place_id in known:
                _link(question_id, place_id)
    db.commit()
    if old and "audio_filename" in fields:
        _drop_file(config.CARTA_AUDIO_DIR, old["audio_filename"])
    return question_id


def set_question_active(question_id, active):
    """Activer une phrase dont tous les lieux sont inactifs (la farmàcia, au
    depart) active aussi ses lieux : renvoie leurs noms."""
    db = get_db()
    db.execute("UPDATE carta_questions SET active = ? WHERE id = ?", (1 if active else 0, question_id))
    woken = []
    if active:
        places = [p for p in list_places() if p["id"] in get_question(question_id)["places"]]
        if places and not any(p["active"] for p in places):
            woken = [p["name_oc"] for p in places]
            db.executemany("UPDATE carta_places SET active = 1 WHERE id = ?", [(p["id"],) for p in places])
    db.commit()
    return woken


def delete_question(question_id):
    q = get_question(question_id)
    if q is None:
        return
    db = get_db()
    db.execute("DELETE FROM carta_answers WHERE question_id = ?", (question_id,))
    db.execute("DELETE FROM carta_questions WHERE id = ?", (question_id,))
    db.commit()
    _drop_file(config.CARTA_AUDIO_DIR, q["audio_filename"])


# --- Lieux ------------------------------------------------------------------------

def list_places():
    return get_db().execute(
        "SELECT p.*, (SELECT COUNT(*) FROM carta_answers a WHERE a.place_id = p.id) AS n_questions "
        "FROM carta_places p ORDER BY p.sort_order, p.id").fetchall()


def get_place(place_id):
    return get_db().execute("SELECT * FROM carta_places WHERE id = ?", (place_id,)).fetchone()


def place_questions(place_id):
    return [r["question_id"] for r in
            get_db().execute("SELECT question_id FROM carta_answers WHERE place_id = ?", (place_id,))]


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


_PLACE_FILES = (("picto_image", "picto_filename", "image"), ("audio", "audio_filename", "audio"),
                ("logo", "logo_filename", "image"), ("photo", "photo_filename", "image"),
                ("name_audio", "name_audio_filename", "audio"))


def save_place(place_id, values, files=None, question_ids=None):
    """values : name_oc, name_fr, picto, key, label, address, x, y, door_x,
    door_y, partner, partner_from, partner_to, active, placed (ce qui manque
    garde sa valeur) ; files : picto_image, audio, logo, photo, name_audio
    (+ clear_*) ; question_ids : phrases auxquelles ce lieu repond."""
    files = files or {}
    old = get_place(place_id) if place_id else None
    fields = {}
    for key in ("name_oc", "name_fr", "picto", "key", "label", "address"):
        if key in values or old is None:
            fields[key] = (values.get(key) or "").strip() or None
    if "name_oc" in fields and not fields["name_oc"]:
        raise ValueError("Le nom en occitan est obligatoire.")
    if "picto" in fields:
        fields["picto"] = (fields["picto"] or "📍")[:8]
    for key in ("partner_from", "partner_to"):
        if key in values:
            fields[key] = _clean_date(values.get(key))
    for key in ("partner", "active", "placed"):
        if key in values:
            fields[key] = 1 if values.get(key) else 0
    for key in ("x", "y"):
        fields[key] = _clamp(values.get(key), old[key] if old else 0.5)
    for key in ("door_x", "door_y"):
        if key in values:
            fields[key] = _clamp(values.get(key))
    replaced = []
    for key, column, kind in _PLACE_FILES:
        name = (save_audio if kind == "audio" else save_image)(files.get(key))
        if name or files.get(f"clear_{key}"):
            fields[column] = name
            if old:
                replaced.append((config.CARTA_AUDIO_DIR if kind == "audio" else config.CARTA_IMAGES_DIR, old[column]))
    db = get_db()
    if old:
        db.execute("UPDATE carta_places SET " + ", ".join(f"{k} = ?" for k in fields) + " WHERE id = ?",
                   (*fields.values(), place_id))
    else:
        # Second coiffeur : meme son du nom et meme picto dessine que le premier
        twin = [p for p in list_places() if _same_kind(p, fields)]
        for column in ("audio_filename", "picto_filename"):
            if not fields.get(column):
                fields[column] = next((p[column] for p in twin if p[column]), None)
        fields["sort_order"] = db.execute("SELECT COALESCE(MAX(sort_order), 0) + 1 AS n FROM carta_places").fetchone()["n"]
        place_id = db.execute(
            f"INSERT INTO carta_places ({', '.join(fields)}) VALUES ({', '.join('?' * len(fields))})",
            tuple(fields.values())).lastrowid
    if question_ids is not None:
        known = {r["id"] for r in db.execute("SELECT id FROM carta_questions")}
        db.execute("DELETE FROM carta_answers WHERE place_id = ?", (place_id,))
        for question_id in question_ids:
            if question_id in known:
                _link(question_id, place_id)
    db.commit()
    for directory, name in replaced:
        _drop_file(directory, name)
    return place_id


def move_place(place_id, x, y, door=False):
    """Glisser sur la carte (admin) : deplace le picto, ou la vraie porte.
    Un lieu « a placer » devient place."""
    x, y = _clamp(x), _clamp(y)
    if x is None or y is None:
        raise ValueError("Position invalide.")
    db = get_db()
    if door:
        db.execute("UPDATE carta_places SET door_x = ?, door_y = ? WHERE id = ?", (x, y, place_id))
    else:
        db.execute("UPDATE carta_places SET x = ?, y = ?, placed = 1 WHERE id = ?", (x, y, place_id))
    db.commit()


def duplicate_place(place_id):
    """Copie inactive, a cote, qui repond aux memes phrases."""
    p = get_place(place_id)
    if p is None:
        return None
    return save_place(None, {
        **{k: p[k] for k in ("key", "name_oc", "name_fr", "picto", "address", "placed")},
        "label": p["label"] + " (còpia)" if p["label"] else "", "active": False,
        "x": min(1, p["x"] + 0.03), "y": min(1, p["y"] + 0.03)}, question_ids=place_questions(place_id))


def delete_place(place_id):
    p = get_place(place_id)
    if p is None:
        return
    db = get_db()
    db.execute("DELETE FROM carta_answers WHERE place_id = ?", (place_id,))
    db.execute("DELETE FROM carta_places WHERE id = ?", (place_id,))
    db.commit()
    for _, column, kind in _PLACE_FILES:
        _drop_file(config.CARTA_AUDIO_DIR if kind == "audio" else config.CARTA_IMAGES_DIR, p[column])


def set_place_active(place_id, active):
    db = get_db()
    db.execute("UPDATE carta_places SET active = ? WHERE id = ?", (1 if active else 0, place_id))
    db.commit()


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
    places, questions = list_places(), list_questions()
    placed = sum(1 for p in places if p["placed"])
    return {"points": len(places), "placed": placed, "to_place": len(places) - placed,
            "partners": sum(1 for p in places if p["partner"]), "osm": sum(1 for p in places if p["osm_ref"]),
            "questions": len(questions), "playable": len(playable_questions(questions)), "live": len(live_places())}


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
    rows = [dict(r) for r in list_places() if r["placed"]]
    for r in rows:
        if r["door_x"] is None:
            r["door_x"], r["door_y"] = r["x"], r["y"]
            r["x"], r["y"] = r["door_x"], r["door_y"]
    spread(rows, ratio)
    db = get_db()
    for r in rows:
        db.execute("UPDATE carta_places SET x = ?, y = ?, door_x = ?, door_y = ? WHERE id = ?",
                   (round(r["x"], 5), round(r["y"], 5), r["door_x"], r["door_y"], r["id"]))
    db.commit()
    return len(rows)


# --- Import OpenStreetMap -------------------------------------------------------------

def osm_candidates(osm_bytes, frame=None):
    """Lieux d'OSM qui correspondent a un modele et ne sont pas encore dans le
    jeu (meme reference OSM). « model » : son rang dans list_models()."""
    from managers import carta_osm
    models = {m["key"]: m for m in list_models() if m["key"]}
    known = {row["osm_ref"] for row in get_db().execute("SELECT osm_ref FROM carta_places WHERE osm_ref IS NOT NULL")}
    out = []
    for poi in carta_osm.extract_pois(osm_bytes, frame):
        key = carta_osm.game_type_for(poi)
        if not key or poi["osm_ref"] in known:
            continue
        m = models.get(key)
        out.append({"osm_ref": poi["osm_ref"], "name": poi["name"], "street": poi["street"], "x": poi["x"],
                    "y": poi["y"], "model": m["index"] if m else None, "picto": m["picto"] if m else "📍"})
    return out


def import_osm_places(candidates):
    """Ajoute les lieux choisis, relies aux phrases de leur modele, puis
    ecarte les pictos."""
    models = list_models()
    added = 0
    for c in candidates:
        if not isinstance(c.get("model"), int) or not 0 <= c["model"] < len(models):
            continue
        m = models[c["model"]]
        place_id = save_place(None, {
            "key": m["key"], "name_oc": m["name_oc"], "name_fr": m["name_fr"], "picto": m["picto"],
            "label": c.get("name"), "address": c.get("street"), "x": c["x"], "y": c["y"], "door_x": c["x"],
            "door_y": c["y"], "placed": True, "active": True}, question_ids=m["questions"])
        get_db().execute("UPDATE carta_places SET osm_ref = ? WHERE id = ?", (c["osm_ref"], place_id))
        added += 1
    get_db().commit()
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


def silent_questions():
    """Phrases jouables qui n'ont pas d'enregistrement."""
    return [q for q in playable_questions() if not q["audio"]]


def _image_url(name):
    return "/media/carta/imatges/" + name if name else None


def live_places():
    """Lieux sur la carte de la borne : actifs et places."""
    return [p for p in list_places() if p["active"] and p["placed"]]


def playable_questions(questions=None):
    """Phrases actives avec au moins un lieu sur la carte."""
    return [q for q in (list_questions() if questions is None else questions) if q["active"] and q["live"]]


def is_playable():
    return len(playable_questions()) >= MIN_PLAYABLE and len(live_places()) >= MIN_PLAYABLE


def kiosk_data():
    """Carte, pictos (tous les lieux places et actifs) et phrases jouables."""
    today = _now_date()
    points = [{
        "id": p["id"], "x": p["x"], "y": p["y"], "door_x": p["door_x"], "door_y": p["door_y"],
        "picto": p["picto"] or "📍", "picto_image": _image_url(p["picto_filename"]),
        "name_oc": p["name_oc"], "name_fr": p["name_fr"] or "", "audio": _audio_url(p["audio_filename"]),
        "label": p["label"] or "", "address": p["address"] or "", "partner": partner_now(p, today),
        "logo": _image_url(p["logo_filename"]), "photo": _image_url(p["photo_filename"]),
        "name_audio": _audio_url(p["name_audio_filename"]),
    } for p in live_places()]
    questions = [{"id": q["id"], "text_oc": q["text_oc"], "text_fr": q["text_fr"] or "", "audio": q["audio"],
                  "multi_text": q["multi_text"] or "", "places": q["live"]} for q in playable_questions()]
    return {"map": get_map(), "points": points, "questions": questions}


def draw_questions(questions, count):
    """Phrases d'une partie : jamais deux phrases avec les memes reponses
    (« Aquí crompi lo pan » et « Aquí crompi una cocha »), et tant que
    possible des lieux qui n'ont pas encore servi. count <= 0 : toutes."""
    groups = {}
    for q in questions:
        groups.setdefault(frozenset(q["places"]), []).append(q)
    answers = list(groups)
    random.shuffle(answers)
    chosen, used = [], set()
    for places in answers:
        if not places & used:
            chosen.append(places)
            used |= places
    chosen += [places for places in answers if places not in chosen]
    if count > 0:
        chosen = chosen[:count]
    random.shuffle(chosen)
    return [random.choice(groups[places]) for places in chosen]


def partners():
    """Partenaires du moment (diapositive de remerciement de la veille)."""
    ensure_seeded()
    today = _now_date()
    return [{"label": p["label"] or p["name_oc"], "logo": _image_url(p["logo_filename"]),
             "picto": p["picto"] or "📍", "address": p["address"] or ""}
            for p in list_places() if p["active"] and partner_now(p, today)]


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


def _drop_file(directory, filename):
    """Efface un fichier que plus aucun lieu ni aucune phrase n'utilise."""
    if filename and filename not in {f for _, f in export_files()}:
        _remove(directory, filename)


# --- Export / import du contenu (Transfert) --------------------------------------------

_PLACE_COLS = ("key", "name_oc", "name_fr", "picto", "picto_filename", "audio_filename", "label", "address", "x", "y",
               "door_x", "door_y", "placed", "logo_filename", "photo_filename", "name_audio_filename", "partner",
               "partner_from", "partner_to", "osm_ref", "active", "sort_order")
_QUESTION_COLS = ("text_oc", "text_fr", "audio_filename", "multi_text", "active", "sort_order")
_FILE_KINDS = {"audio_filename": "carta_audio", "picto_filename": "carta_image", "logo_filename": "carta_image",
               "photo_filename": "carta_image", "name_audio_filename": "carta_audio"}


def export_rows():
    """Lieux, phrases (avec leurs lieux), noms de fichiers et fond de carte."""
    db = get_db()
    answers = {}
    for row in db.execute("SELECT question_id, place_id FROM carta_answers ORDER BY place_id"):
        answers.setdefault(row["question_id"], []).append(row["place_id"])
    return {
        "version": 2,
        "places": [dict(r) for r in db.execute("SELECT * FROM carta_places ORDER BY id")],
        "questions": [dict(r, places=answers.get(r["id"], []))
                      for r in db.execute("SELECT * FROM carta_questions ORDER BY id")],
        "map": json.loads(_setting(KEY_MAP) or "{}"),
    }


def export_files():
    """[(dossier, nom)] des fichiers utilises."""
    data = export_rows()
    folders = {"carta_audio": config.CARTA_AUDIO_DIR, "carta_image": config.CARTA_IMAGES_DIR}
    files = {(folders[kind], row[col]): True for row in data["places"] + data["questions"]
             for col, kind in _FILE_KINDS.items() if row.get(col)}
    if data["map"].get("filename"):
        files[(config.CARTA_MAP_DIR, data["map"]["filename"])] = True
    return list(files)


def export_file_kinds():
    """[(type de media de content_transfer, nom)] des fichiers utilises."""
    kinds = {config.CARTA_AUDIO_DIR: "carta_audio", config.CARTA_IMAGES_DIR: "carta_image",
             config.CARTA_MAP_DIR: "carta_map"}
    return [(kinds[d], f) for d, f in export_files()]


def _importer(import_file):
    """import_file(kind, nom) copie un fichier de l'archive ; un son partage
    par plusieurs lieux n'est copie qu'une fois."""
    done = {}

    def value(row, col):
        got = row.get(col)
        if got and col in _FILE_KINDS and import_file is not None:
            key = (_FILE_KINDS[col], got)
            if key not in done:
                done[key] = import_file(*key)
            got = done[key]
        return got if got != "" else None
    return value


def import_rows_nocommit(data, import_file=None):
    """« Remplacer » : le contenu du jeu devient celui de l'export (v1.94 a
    v1.98 compris)."""
    data = normalize_data(data)
    value = _importer(import_file)
    data = dict(data, places=[{c: value(p, c) for c in ("id", *_PLACE_COLS)} for p in data.get("places") or []],
                questions=[dict({c: value(q, c) for c in ("id", *_QUESTION_COLS)}, places=q.get("places"))
                           for q in data.get("questions") or []])
    if isinstance(data.get("map"), dict) and data["map"].get("filename") and import_file is not None:
        local = import_file("carta_map", data["map"]["filename"])
        data["map"] = dict(data["map"], filename=local) if local else {"title": data["map"].get("title")}
    db = get_db()
    for table in ("carta_answers", "carta_questions", "carta_places"):
        db.execute(f"DELETE FROM {table}")
    ids = _insert_all(data)
    if isinstance(data.get("map"), dict):
        _set_setting(KEY_MAP, json.dumps(data["map"], ensure_ascii=False), commit=False)
    for key in (KEY_SEEDED, KEY_V2):
        _set_setting(key, "1", commit=False)
    return len(ids)


def merge_rows_nocommit(data, import_file=None):
    """v1.98 : import « Ajouter » -- garde les phrases, les lieux et la carte de
    la borne ; ajoute ce qui manque et complete les cases vides (son, logo,
    traduction...). Renvoie (ajoutes, deja_presents, completes, avertissements)."""
    data = normalize_data(data)
    value = _importer(import_file)
    db = get_db()
    added = known = completed = 0
    warnings = []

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

    # Les positions n'ont de sens que sur la meme carte.
    try:
        here = json.loads(_setting(KEY_MAP) or "{}")
    except ValueError:
        here = {}
    same_map = (here.get("filename") or None) == ((data.get("map") or {}).get("filename") or None)
    places = [dict(r) for r in db.execute("SELECT * FROM carta_places ORDER BY id")]
    ids, new_ids, unplaced = {}, set(), 0

    def is_same(c, p):
        if not _same_kind(c, {"key": p.get("key"), "name_oc": p["name_oc"]}):
            return False
        if c["osm_ref"] and p.get("osm_ref"):
            return c["osm_ref"] == p["osm_ref"]
        if c["label"] and p.get("label"):
            return _norm(c["label"]) == _norm(p["label"])
        if not c["placed"] or not p.get("placed"):
            return True  # un des deux n'est pas encore place : le meme lieu a completer
        return same_map and abs(c["x"] - p["x"]) < 0.02 and abs(c["y"] - p["y"]) < 0.02

    for p in data.get("places") or []:
        if not p.get("name_oc"):
            continue
        current = next((c for c in places if is_same(c, p)), None)
        if current is None:
            row = {c: value(p, c) for c in _PLACE_COLS}
            if not same_map and p.get("placed"):
                row["placed"] = 0
                unplaced += 1
            ids[p.get("id")] = _insert("carta_places", row, _PLACE_COLS)
            new_ids.add(ids[p.get("id")])
            added += 1
            continue
        places.remove(current)  # un lieu de la borne ne correspond qu'a un seul lieu du fichier
        ids[p.get("id")] = current["id"]
        known += 1
        done = complete("carta_places", current, p, ("name_fr", "picto_filename", "audio_filename", "label", "address",
                                                     "logo_filename", "photo_filename", "name_audio_filename", "osm_ref"))
        if same_map and not current["placed"] and p.get("placed"):
            db.execute("UPDATE carta_places SET x = ?, y = ?, door_x = ?, door_y = ?, placed = 1 WHERE id = ?",
                       (p.get("x"), p.get("y"), p.get("door_x"), p.get("door_y"), current["id"]))
            done = 1
        completed += done

    questions = [dict(r) for r in db.execute("SELECT * FROM carta_questions ORDER BY id")]
    linked = {r["question_id"] for r in db.execute("SELECT DISTINCT question_id FROM carta_answers")}
    for q in data.get("questions") or []:
        if not q.get("text_oc"):
            continue
        answers = [ids[pid] for pid in q.get("places") or [] if pid in ids]
        current = next((c for c in questions if _norm(c["text_oc"]) == _norm(q["text_oc"])), None)
        if current is None:
            question_id = _insert("carta_questions", {c: value(q, c) for c in _QUESTION_COLS}, _QUESTION_COLS)
            added += 1
        else:
            question_id = current["id"]
            known += 1
            completed += complete("carta_questions", current, q, ("text_fr", "audio_filename", "multi_text"))
            if question_id in linked:  # reponses choisies sur la borne : on n'y ajoute que les nouveaux lieux
                answers = [pid for pid in answers if pid in new_ids]
        for place_id in answers:
            _link(question_id, place_id)
    if completed:
        warnings.append(f"Ont es ? : {completed} élément(s) déjà présents complétés (son, logo, position…)")
    if unplaced:
        warnings.append(f"Ont es ? : {unplaced} lieu(x) ajouté(s) à placer — le fichier utilise une autre carte que la borne")
    for key in (KEY_SEEDED, KEY_V2):
        _set_setting(key, "1", commit=False)
    return added, known - completed if known > completed else 0, completed, warnings
