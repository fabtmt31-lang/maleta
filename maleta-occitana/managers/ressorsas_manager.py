"""« Anar mai luènh » (v1.98) : ressources pour continuer l'occitan a la maison.

Une tuile du menu : liste des ressources (sites, medias, jeux...) classees par
theme, puis une fiche (vignette, description occitan + francais, lien). Sur la
borne, hors ligne, la fiche montre un QR code a scanner ; sur le site en ligne
et la demo, en plus, un bouton « Dobrir lo site » (nouvel onglet).
Vignettes facultatives dans media/ressorsas/ (sinon couleur du theme + titre).
Compteurs : vistas (fiche ouverte) et clics (lien ouvert), dans l'admin et les
Estadísticas.
"""

import os
import re
from urllib.parse import urlsplit

import config
from db.database import get_db
from managers.upload_utils import safe_upload_name

# Icones proposees pour un theme (voir templates/kiosk/_macros.html).
TEMA_ICONS = {"tv": "Télé / médias", "globe": "Site / en ligne", "book": "Livre / apprendre", "dice": "Jeu",
              "music": "Musique", "speaker": "Son / radio", "people": "Associations", "map": "Lieux"}
COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
URL_MAX = 500

DEFAULT_TEMAS = [
    ("Mèdias", "Médias", "tv", "#B3141C"),
    ("En linha", "En ligne", "globe", "#1F6B3A"),
    ("Aprene", "Apprendre", "book", "#C46A12"),
    ("Jòcs", "Jeux", "dice", "#6B3FA0"),
    ("Musica", "Musique", "music", "#3F7FBF"),
]
# Ressources de depart (decision du 16/12/2026) : liens et textes a verifier
# dans l'admin ; aucune vignette (pas de logo d'un autre organisme sans accord).
DEFAULT_RESSORSAS = [
    ("Mèdias", "Òc Tele", "https://www.oc-tele.eu/",
     "La television en occitan : magazines, reportatges, dessenhs animats e emissions pels mainatges.",
     "La télévision en occitan : magazines, reportages, dessins animés et émissions pour les enfants."),
    ("Mèdias", "Jornalet", "https://www.jornalet.com/",
     "Lo jornal d'actualitat tot en occitan, mes a jorn cada jorn.",
     "Le journal d'actualité entièrement en occitan, mis à jour chaque jour."),
    ("En linha", "Dicod'Òc", "https://www.locongres.org/oc/aplicacions/dicodoc",
     "Los diccionaris occitan ⇄ francés del Congrès permanent de la lenga occitana, en linha e a gratis.",
     "Les dictionnaires occitan ⇄ français du Congrès permanent de la lenga occitana, en ligne et gratuits."),
    ("Aprene", "Calandreta", "https://www.calandreta.org/",
     "Las escòlas associativas bilingüas : trobar l'escòla mai pròcha, comprendre la pedagogia.",
     "Les écoles associatives bilingues : trouver l'école la plus proche, comprendre la pédagogie."),
]


def seed_defaults(conn):
    """Themes et ressources de depart (appele une fois par init_db)."""
    for order, (name_oc, name_fr, icon, color) in enumerate(DEFAULT_TEMAS, 1):
        conn.execute("INSERT OR IGNORE INTO ressorsa_temas (name_oc, name_fr, icon, color, sort_order) "
                     "VALUES (?, ?, ?, ?, ?)", (name_oc, name_fr, icon, color, order))
    ids = {row[1]: row[0] for row in conn.execute("SELECT id, name_oc FROM ressorsa_temas")}
    for order, (tema, title, url, desc_oc, desc_fr) in enumerate(DEFAULT_RESSORSAS, 1):
        conn.execute("INSERT INTO ressorsas (tema_id, title, url, desc_oc, desc_fr, sort_order) VALUES (?, ?, ?, ?, ?, ?)",
                     (ids.get(tema), title, url, desc_oc, desc_fr, order))


def _fold(text):
    import unicodedata

    text = unicodedata.normalize("NFKD", (text or "").strip().lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def clean_url(url):
    """Adresse http(s) complete, sinon ValueError (message pour l'admin)."""
    url = (url or "").strip()
    if not url:
        raise ValueError("L'adresse du site est obligatoire.")
    if "://" not in url:
        url = "https://" + url
    if len(url) > URL_MAX or any(c.isspace() for c in url):
        raise ValueError("Adresse invalide (espaces ou trop longue).")
    parts = urlsplit(url)
    try:
        parts.port  # port invalide (ex. « javascript:alert(1) » complete en https://) -> ValueError
        host = parts.hostname or ""
    except ValueError:
        host = ""
    if parts.scheme not in ("https", "http") or "@" in parts.netloc or "." not in host.strip("."):
        raise ValueError("L'adresse doit commencer par https:// (ou http://) et nommer un site (ex. https://exemple.org).")
    return url


def host_of(url):
    host = urlsplit(url or "").hostname or ""
    return host[4:] if host.startswith("www.") else host


def _clean_text(text, limit=600):
    text = (text or "").replace("\r\n", "\n").strip()
    return text[:limit] or None


# --- Themes ---------------------------------------------------------------------

def list_temas():
    return get_db().execute(
        "SELECT t.*, (SELECT COUNT(*) FROM ressorsas r WHERE r.tema_id = t.id) AS n_items "
        "FROM ressorsa_temas t ORDER BY t.sort_order, t.id").fetchall()


def get_tema(tema_id):
    return get_db().execute("SELECT * FROM ressorsa_temas WHERE id = ?", (tema_id,)).fetchone()


def _find_tema(name_oc):
    target = _fold(name_oc)
    for row in get_db().execute("SELECT * FROM ressorsa_temas").fetchall():
        if _fold(row["name_oc"]) == target:
            return row
    return None


def _tema_fields(name_oc, name_fr, icon, color):
    name_oc = (name_oc or "").strip()[:40]
    if not name_oc:
        raise ValueError("Le nom du thème (occitan) est vide.")
    icon = icon if icon in TEMA_ICONS else "globe"
    color = color if COLOR_RE.match(color or "") else "#3F7FBF"
    return name_oc, (name_fr or "").strip()[:40], icon, color


def create_tema(name_oc, name_fr="", icon="globe", color="#3F7FBF"):
    name_oc, name_fr, icon, color = _tema_fields(name_oc, name_fr, icon, color)
    if _find_tema(name_oc):
        raise ValueError(f"Le thème « {name_oc} » existe déjà.")
    db = get_db()
    order = db.execute("SELECT COALESCE(MAX(sort_order), 0) + 1 AS n FROM ressorsa_temas").fetchone()["n"]
    cur = db.execute("INSERT INTO ressorsa_temas (name_oc, name_fr, icon, color, sort_order) VALUES (?, ?, ?, ?, ?)",
                     (name_oc, name_fr, icon, color, order))
    db.commit()
    return cur.lastrowid


def update_tema(tema_id, name_oc, name_fr, icon, color):
    name_oc, name_fr, icon, color = _tema_fields(name_oc, name_fr, icon, color)
    other = _find_tema(name_oc)
    if other and other["id"] != tema_id:
        raise ValueError(f"Le thème « {other['name_oc']} » existe déjà.")
    db = get_db()
    db.execute("UPDATE ressorsa_temas SET name_oc = ?, name_fr = ?, icon = ?, color = ? WHERE id = ?",
               (name_oc, name_fr, icon, color, tema_id))
    db.commit()


def delete_tema(tema_id):
    """Les ressources du theme restent (sans theme)."""
    db = get_db()
    db.execute("UPDATE ressorsas SET tema_id = NULL WHERE tema_id = ?", (tema_id,))
    db.execute("DELETE FROM ressorsa_temas WHERE id = ?", (tema_id,))
    db.commit()


def _move(table, row_id, delta):
    db = get_db()
    ids = [r["id"] for r in db.execute(f"SELECT id FROM {table} ORDER BY sort_order, id").fetchall()]
    if row_id not in ids:
        return
    i = ids.index(row_id)
    j = i + (1 if delta > 0 else -1)
    if 0 <= j < len(ids):
        ids[i], ids[j] = ids[j], ids[i]
    for order, rid in enumerate(ids, 1):
        db.execute(f"UPDATE {table} SET sort_order = ? WHERE id = ?", (order, rid))
    db.commit()


def move_tema(tema_id, delta):
    _move("ressorsa_temas", tema_id, delta)


# --- Ressources --------------------------------------------------------------------

_SELECT = ("SELECT r.*, t.name_oc AS tema_oc, t.name_fr AS tema_fr, t.icon AS tema_icon, t.color AS tema_color "
           "FROM ressorsas r LEFT JOIN ressorsa_temas t ON t.id = r.tema_id ")


def list_items(only_active=False):
    query = _SELECT + ("WHERE r.active = 1 " if only_active else "")
    query += "ORDER BY COALESCE(t.sort_order, 9999), r.sort_order, r.id"
    return get_db().execute(query).fetchall()


def get_item(item_id):
    return get_db().execute(_SELECT + "WHERE r.id = ?", (item_id,)).fetchone()


def counts():
    row = get_db().execute("SELECT COUNT(*) AS n, COALESCE(SUM(active), 0) AS a, COALESCE(SUM(vistas), 0) AS v, "
                           "COALESCE(SUM(clics), 0) AS c FROM ressorsas").fetchone()
    return {"total": row["n"], "active": row["a"], "vistas": row["v"], "clics": row["c"]}


def create_item(title, url, tema_id=None, desc_oc=None, desc_fr=None, thumb_filename=None, active=True, commit=True):
    title = (title or "").strip()[:80]
    if not title:
        raise ValueError("Le titre est obligatoire.")
    url = clean_url(url)
    db = get_db()
    order = db.execute("SELECT COALESCE(MAX(sort_order), 0) + 1 AS n FROM ressorsas").fetchone()["n"]
    cur = db.execute(
        "INSERT INTO ressorsas (tema_id, title, url, desc_oc, desc_fr, thumb_filename, active, sort_order) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (tema_id, title, url, _clean_text(desc_oc), _clean_text(desc_fr), thumb_filename, 1 if active else 0, order))
    if commit:
        db.commit()
    return cur.lastrowid


def update_item(item_id, title, url, tema_id, desc_oc, desc_fr, active, thumb_filename=None, clear_thumb=False):
    item = get_item(item_id)
    if item is None:
        return
    title = (title or "").strip()[:80]
    if not title:
        raise ValueError("Le titre est obligatoire.")
    fields = {"title": title, "url": clean_url(url), "tema_id": tema_id, "desc_oc": _clean_text(desc_oc),
              "desc_fr": _clean_text(desc_fr), "active": 1 if active else 0}
    if thumb_filename or clear_thumb:
        fields["thumb_filename"] = thumb_filename
        _remove(item["thumb_filename"])
    db = get_db()
    db.execute("UPDATE ressorsas SET " + ", ".join(f"{k} = ?" for k in fields) + " WHERE id = ?",
               (*fields.values(), item_id))
    db.commit()


def set_active(item_id, active):
    db = get_db()
    db.execute("UPDATE ressorsas SET active = ? WHERE id = ?", (1 if active else 0, item_id))
    db.commit()


def move_item(item_id, delta):
    _move("ressorsas", item_id, delta)


def delete_item(item_id):
    item = get_item(item_id)
    if item is None:
        return
    db = get_db()
    db.execute("DELETE FROM ressorsas WHERE id = ?", (item_id,))
    db.commit()
    _remove(item["thumb_filename"])


def count(item_id, what):
    """Compteurs : « vistas » (fiche ouverte) ou « clics » (lien ouvert)."""
    if what not in ("vistas", "clics"):
        return
    db = get_db()
    db.execute(f"UPDATE ressorsas SET {what} = {what} + 1 WHERE id = ? AND active = 1", (item_id,))
    db.commit()


def reset_counts():
    db = get_db()
    db.execute("UPDATE ressorsas SET vistas = 0, clics = 0")
    db.commit()


# --- Fichiers ----------------------------------------------------------------------

def save_thumb(file_storage):
    if file_storage is None or not file_storage.filename:
        return None
    filename, ext = safe_upload_name(file_storage.filename)
    if ext not in config.ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError(f"extension .{ext} non autorisée (autorisé : {', '.join(sorted(config.ALLOWED_IMAGE_EXTENSIONS))})")
    os.makedirs(config.RESSORSAS_DIR, exist_ok=True)
    name = f"{os.urandom(4).hex()}_{filename}"
    file_storage.save(os.path.join(config.RESSORSAS_DIR, name))
    return name


def _remove(filename):
    if not filename:
        return
    path = os.path.join(config.RESSORSAS_DIR, os.path.basename(filename))
    try:
        if os.path.isfile(path):
            os.remove(path)
    except OSError:
        pass


# --- Borne -------------------------------------------------------------------------

def kiosk_items():
    """Ressources actives, pretes pour l'ecran (ordre : theme puis ressource)."""
    items = []
    for row in list_items(only_active=True):
        items.append({
            "id": row["id"], "title": row["title"], "url": row["url"], "host": host_of(row["url"]),
            "desc_oc": row["desc_oc"] or "", "desc_fr": row["desc_fr"] or "",
            "tema_id": row["tema_id"], "tema": row["tema_oc"] or "", "tema_fr": row["tema_fr"] or "",
            "icon": row["tema_icon"] or "globe", "color": row["tema_color"] or "#3F7FBF",
            "thumb": "/media/ressorsas/" + row["thumb_filename"] if row["thumb_filename"] else None,
        })
    return items


# --- Export / import du contenu (managers/content_transfer.py) ----------------------

def export_rows():
    """Themes et ressources (sans les compteurs) ; le theme par son nom."""
    db = get_db()
    temas = [{k: r[k] for k in ("name_oc", "name_fr", "icon", "color", "sort_order")}
             for r in db.execute("SELECT * FROM ressorsa_temas ORDER BY sort_order, id")]
    items = []
    for r in list_items():
        items.append({"tema": r["tema_oc"], "title": r["title"], "url": r["url"], "desc_oc": r["desc_oc"],
                      "desc_fr": r["desc_fr"], "thumb_filename": r["thumb_filename"], "active": r["active"],
                      "sort_order": r["sort_order"]})
    return {"temas": temas, "items": items}


def import_rows_nocommit(data, import_file=None):
    """Ajoute les themes et ressources absents (une ressource = son adresse).
    import_file(kind, nom) copie une vignette de l'archive (nom local ou None).
    Renvoie (ajoutees, ignorees)."""
    db = get_db()
    tema_ids = {_fold(r["name_oc"]): r["id"] for r in db.execute("SELECT id, name_oc FROM ressorsa_temas")}
    order = db.execute("SELECT COALESCE(MAX(sort_order), 0) AS n FROM ressorsa_temas").fetchone()["n"]
    for t in data.get("temas") or []:
        if not isinstance(t, dict):
            continue
        try:
            name_oc, name_fr, icon, color = _tema_fields(t.get("name_oc"), t.get("name_fr"), t.get("icon"), t.get("color"))
        except ValueError:
            continue
        if _fold(name_oc) in tema_ids:
            continue
        order += 1
        tema_ids[_fold(name_oc)] = db.execute(
            "INSERT INTO ressorsa_temas (name_oc, name_fr, icon, color, sort_order) VALUES (?, ?, ?, ?, ?)",
            (name_oc, name_fr, icon, color, order)).lastrowid
    known = {r["url"].rstrip("/").casefold() for r in db.execute("SELECT url FROM ressorsas")}
    item_order = db.execute("SELECT COALESCE(MAX(sort_order), 0) AS n FROM ressorsas").fetchone()["n"]
    added = skipped = 0
    for it in data.get("items") or []:
        try:
            url = clean_url(it.get("url"))
            title = str(it.get("title") or "").strip()[:80]
            if not title:
                raise ValueError
        except (ValueError, AttributeError):
            skipped += 1
            continue
        if url.rstrip("/").casefold() in known:
            skipped += 1
            continue
        known.add(url.rstrip("/").casefold())
        thumb = it.get("thumb_filename")
        thumb = import_file("ressorsas", thumb) if thumb and import_file else None
        item_order += 1
        db.execute("INSERT INTO ressorsas (tema_id, title, url, desc_oc, desc_fr, thumb_filename, active, sort_order) "
                   "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                   (tema_ids.get(_fold(it.get("tema"))), title, url, _clean_text(it.get("desc_oc")),
                    _clean_text(it.get("desc_fr")), thumb, 0 if it.get("active") in (0, False, "0") else 1, item_order))
        added += 1
    return added, skipped
