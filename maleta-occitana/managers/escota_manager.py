"""Escota occitan (v1.8) : sons et videos en occitan, ranges par rubrique.

Une tuile du menu de la borne : liste des elements (filtre par rubrique),
puis lecture (pause, -10 s / +10 s, paroles si elles sont saisies).
Fichiers dans media/escota/ (vignettes facultatives dans media/escota/vignetas/).
"""

import os

import config
from db.database import get_db
from managers.upload_utils import safe_upload_name

# Couleur et icone d'une carte sans vignette, selon sa rubrique.
RUBRIC_STYLES = {
    "cancons": ("#e0703a", "🎵"),
    "contes": ("#6a5acd", "📖"),
    "videos": ("#2a8a6e", "🎬"),
    "entrevistas": ("#c0558a", "🎙"),
}
DEFAULT_STYLES = [("#3f7fbf", "🔊"), ("#b8860b", "🎧"), ("#5f8f3a", "🔈"), ("#9b4dca", "📻")]


def _fold(text):
    import unicodedata

    text = unicodedata.normalize("NFKD", (text or "").strip().lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def rubric_style(name, rubric_id=None):
    key = _fold(name).replace(" ", "")
    if key in RUBRIC_STYLES:
        return RUBRIC_STYLES[key]
    return DEFAULT_STYLES[(rubric_id or 0) % len(DEFAULT_STYLES)]


def media_kind_for(filename):
    ext = os.path.splitext(filename or "")[1].lstrip(".").lower()
    return "video" if ext in config.ALLOWED_ESCOTA_VIDEO_EXTENSIONS else "audio"


# --- Rubriques ------------------------------------------------------------------

def list_rubrics():
    db = get_db()
    return db.execute(
        "SELECT r.*, (SELECT COUNT(*) FROM escota_items i WHERE i.rubric_id = r.id) AS n_items "
        "FROM escota_rubrics r ORDER BY r.sort_order, r.id").fetchall()


def find_rubric(name):
    """Rubrique du meme nom (sans tenir compte des accents ni des majuscules)."""
    target = _fold(name)
    if not target:
        return None
    for row in get_db().execute("SELECT * FROM escota_rubrics").fetchall():
        if _fold(row["name"]) == target:
            return row
    return None


def get_or_create_rubric(name, commit=True):
    name = (name or "").strip()
    if not name:
        return None
    existing = find_rubric(name)
    if existing:
        return existing["id"]
    db = get_db()
    order = db.execute("SELECT COALESCE(MAX(sort_order), 0) + 1 AS n FROM escota_rubrics").fetchone()["n"]
    cur = db.execute("INSERT INTO escota_rubrics (name, sort_order) VALUES (?, ?)", (name, order))
    if commit:
        db.commit()
    return cur.lastrowid


def rename_rubric(rubric_id, name):
    name = (name or "").strip()
    if not name:
        raise ValueError("Le nom de la rubrique est vide.")
    other = find_rubric(name)
    if other and other["id"] != rubric_id:
        raise ValueError(f"La rubrique « {other['name']} » existe déjà.")
    db = get_db()
    db.execute("UPDATE escota_rubrics SET name = ? WHERE id = ?", (name, rubric_id))
    db.commit()


def delete_rubric(rubric_id):
    """Les elements de la rubrique restent (sans rubrique)."""
    db = get_db()
    db.execute("UPDATE escota_items SET rubric_id = NULL WHERE rubric_id = ?", (rubric_id,))
    db.execute("DELETE FROM escota_rubrics WHERE id = ?", (rubric_id,))
    db.commit()


# --- Elements --------------------------------------------------------------------

_SELECT = ("SELECT i.*, r.name AS rubric_name FROM escota_items i "
           "LEFT JOIN escota_rubrics r ON r.id = i.rubric_id ")


def list_items(only_active=False):
    query = _SELECT + ("WHERE i.active = 1 " if only_active else "")
    query += "ORDER BY COALESCE(r.sort_order, 9999), i.sort_order, i.id"
    return get_db().execute(query).fetchall()


def get_item(item_id):
    return get_db().execute(_SELECT + "WHERE i.id = ?", (item_id,)).fetchone()


def counts():
    row = get_db().execute("SELECT COUNT(*) AS n, COALESCE(SUM(active), 0) AS a FROM escota_items").fetchone()
    return {"total": row["n"], "active": row["a"]}


def create_item(title, filename, rubric_id=None, thumb_filename=None, lyrics=None, duration=None,
                active=True, commit=True):
    db = get_db()
    order = db.execute("SELECT COALESCE(MAX(sort_order), 0) + 1 AS n FROM escota_items").fetchone()["n"]
    cur = db.execute(
        "INSERT INTO escota_items (title, rubric_id, filename, media_kind, thumb_filename, lyrics, duration, active, sort_order) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (title.strip(), rubric_id, filename, media_kind_for(filename), thumb_filename, _clean_lyrics(lyrics),
         _clean_duration(duration), 1 if active else 0, order))
    if commit:
        db.commit()
    return cur.lastrowid


def update_item(item_id, title, rubric_id, lyrics, active, filename=None, thumb_filename=None,
                clear_thumb=False, duration=None):
    item = get_item(item_id)
    if item is None:
        return
    db = get_db()
    fields = {"title": title.strip(), "rubric_id": rubric_id, "lyrics": _clean_lyrics(lyrics), "active": 1 if active else 0}
    if filename:
        fields.update(filename=filename, media_kind=media_kind_for(filename), duration=_clean_duration(duration))
        _remove(config.ESCOTA_DIR, item["filename"])
    elif duration and not item["duration"]:
        fields["duration"] = _clean_duration(duration)
    if thumb_filename or clear_thumb:
        fields["thumb_filename"] = thumb_filename
        _remove(config.ESCOTA_THUMBS_DIR, item["thumb_filename"])
    db.execute("UPDATE escota_items SET " + ", ".join(f"{k} = ?" for k in fields) + " WHERE id = ?",
               (*fields.values(), item_id))
    db.commit()


def set_duration(item_id, seconds):
    """Duree lue par le lecteur de la borne si elle n'etait pas connue."""
    seconds = _clean_duration(seconds)
    if seconds:
        db = get_db()
        db.execute("UPDATE escota_items SET duration = ? WHERE id = ? AND duration IS NULL", (seconds, item_id))
        db.commit()


def set_publish_online(item_id, publish):
    """Version web uniquement (colonne publish_online)."""
    db = get_db()
    db.execute("UPDATE escota_items SET publish_online = ? WHERE id = ?", (1 if publish else 0, item_id))
    db.commit()


def set_active(item_id, active):
    db = get_db()
    db.execute("UPDATE escota_items SET active = ? WHERE id = ?", (1 if active else 0, item_id))
    db.commit()


def delete_item(item_id):
    item = get_item(item_id)
    if item is None:
        return
    db = get_db()
    db.execute("DELETE FROM escota_items WHERE id = ?", (item_id,))
    db.commit()
    _remove(config.ESCOTA_DIR, item["filename"])
    _remove(config.ESCOTA_THUMBS_DIR, item["thumb_filename"])


def _clean_lyrics(text):
    text = (text or "").replace("\r\n", "\n").strip()
    return text or None


def _clean_duration(value):
    try:
        value = int(round(float(value)))
    except (TypeError, ValueError):
        return None
    return value if 0 < value < 24 * 3600 else None


def format_duration(seconds):
    if not seconds:
        return ""
    seconds = int(seconds)
    return f"{seconds // 60}:{seconds % 60:02d}" if seconds < 3600 else f"{seconds // 3600}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"


# --- Fichiers ---------------------------------------------------------------------

def _save(file_storage, target_dir, allowed):
    if file_storage is None or not file_storage.filename:
        return None
    filename, ext = safe_upload_name(file_storage.filename)
    if ext not in allowed:
        raise ValueError(f"extension .{ext} non autorisée (autorisé : {', '.join(sorted(allowed))})")
    os.makedirs(target_dir, exist_ok=True)
    name = f"{os.urandom(4).hex()}_{filename}"
    file_storage.save(os.path.join(target_dir, name))
    return name


def save_media(file_storage):
    return _save(file_storage, config.ESCOTA_DIR,
                 config.ALLOWED_ESCOTA_AUDIO_EXTENSIONS | config.ALLOWED_ESCOTA_VIDEO_EXTENSIONS)


def save_thumb(file_storage):
    return _save(file_storage, config.ESCOTA_THUMBS_DIR, config.ALLOWED_IMAGE_EXTENSIONS)


def _remove(directory, filename):
    if not filename:
        return
    path = os.path.join(directory, os.path.basename(filename))
    try:
        if os.path.isfile(path):
            os.remove(path)
    except OSError:
        pass


# --- Borne -----------------------------------------------------------------------

def kiosk_items():
    """Elements actifs, prets pour l'ecran de la borne."""
    items = []
    for row in list_items(only_active=True):
        # Version web : seuls les fichiers dont les droits sont regles (case
        # « Publicar en linha », colonne ajoutee par maleta_web.setup).
        if config.WEB_MODE and not row["publish_online"]:
            continue
        color, emoji = rubric_style(row["rubric_name"], row["rubric_id"])
        items.append({
            "id": row["id"], "title": row["title"], "rubric_id": row["rubric_id"],
            "rubric": row["rubric_name"] or "", "kind": row["media_kind"],
            "url": "/media/escota/" + row["filename"],
            "thumb": "/media/escota/vignetas/" + row["thumb_filename"] if row["thumb_filename"] else None,
            "lyrics": row["lyrics"] or "", "duration": row["duration"],
            "duration_text": format_duration(row["duration"]), "color": color, "emoji": emoji,
        })
    return items
