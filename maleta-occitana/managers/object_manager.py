"""CRUD des objets et association des tags NFC.

Toute la logique "base de donnees" pour le mode Descobèrta d'objèctes /
Tròba l'objècte passe par ici, aussi bien depuis l'admin que depuis le jeu.
"""

import os

from managers.upload_utils import safe_upload_name

from db.database import get_db
import config


def list_objects(only_active=False):
    """v0.8 : aussi utilisee par le jeu "Memòria" (objets actifs) -- chaque
    objet a deja name_fr/name_oc obligatoires en base, donc aucun filtre
    supplementaire n'est necessaire (contrairement a la v0.72, qui exigeait
    une image -- plus le cas depuis que Memòria associe les mots FR/OC,
    voir concept-borne-interactive.md et managers/game_controller.py)."""
    db = get_db()
    query = "SELECT * FROM objects"
    if only_active:
        query += " WHERE active = 1"
    query += " ORDER BY sort_order ASC, id ASC"
    return db.execute(query).fetchall()


def get_object(object_id):
    db = get_db()
    return db.execute("SELECT * FROM objects WHERE id = ?", (object_id,)).fetchone()


def list_objects_with_tag(only_active=True):
    """Objets utilisables pour le jeu "Tròba l'objècte" : il faut un tag NFC
    physique associe, sinon le visiteur n'aurait aucun moyen de "trouver"
    l'objet demande. DISTINCT car un objet peut avoir plusieurs tags."""
    db = get_db()
    query = """
        SELECT DISTINCT objects.*
        FROM objects
        JOIN tags ON tags.object_id = objects.id
    """
    if only_active:
        query += " WHERE objects.active = 1"
    query += " ORDER BY objects.sort_order ASC, objects.id ASC"
    return db.execute(query).fetchall()


def get_object_by_tag_uid(uid):
    """Utilise par le jeu : un tag est scanne, on retrouve l'objet associe (ou None)."""
    db = get_db()
    row = db.execute(
        """
        SELECT objects.*
        FROM tags
        JOIN objects ON objects.id = tags.object_id
        WHERE tags.uid = ? AND objects.active = 1
        """,
        (uid,),
    ).fetchone()
    return row


def create_object(name_oc, name_fr, category, image_filename=None, audio_filename=None):
    db = get_db()
    cur = db.execute(
        """
        INSERT INTO objects (name_oc, name_fr, category, image_filename, audio_filename)
        VALUES (?, ?, ?, ?, ?)
        """,
        (name_oc, name_fr, category, image_filename, audio_filename),
    )
    db.commit()
    if config.DEMO_MODE:
        ensure_demo_tags()
    return cur.lastrowid


def update_object(object_id, name_oc, name_fr, category, active,
                   image_filename=None, audio_filename=None,
                   clear_image=False, clear_audio=False):
    """v1.03 : clear_image/clear_audio permettent de RETIRER l'image ou le son
    d'un objet (case "Retirer" de la fiche) -- avant, on pouvait seulement les
    remplacer. Utile notamment apres avoir supprime le fichier depuis la
    Médiathèque : l'objet pointait sinon vers un fichier absent (image
    cassee sur le kiosque). Un nouveau fichier fourni reste prioritaire."""
    db = get_db()
    existing = get_object(object_id)
    if existing is None:
        raise ValueError(f"objet {object_id} introuvable")

    # Ne remplace le fichier que si un nouveau a ete fourni (upload optionnel a l'edition)
    if image_filename:
        new_image = image_filename
    elif clear_image:
        new_image = None
    else:
        new_image = existing["image_filename"]
    if audio_filename:
        new_audio = audio_filename
    elif clear_audio:
        new_audio = None
    else:
        new_audio = existing["audio_filename"]

    db.execute(
        """
        UPDATE objects
        SET name_oc = ?, name_fr = ?, category = ?, active = ?,
            image_filename = ?, audio_filename = ?
        WHERE id = ?
        """,
        (name_oc, name_fr, category, 1 if active else 0, new_image, new_audio, object_id),
    )
    db.commit()


def delete_object(object_id):
    """Supprime l'objet. Les tags qui pointaient dessus restent en base
    (object_id passe a NULL) pour ne pas perdre le tag physique deja colle.
    v1.8 : ses etiquettes partent avec (object_labels)."""
    db = get_db()
    db.execute("DELETE FROM object_labels WHERE object_id = ?", (object_id,))
    db.execute("DELETE FROM objects WHERE id = ?", (object_id,))
    db.commit()


def set_object_active(object_id, active):
    db = get_db()
    db.execute("UPDATE objects SET active = ? WHERE id = ?", (1 if active else 0, object_id))
    db.commit()


# --- Tags NFC -----------------------------------------------------------

# v1.2 : prefixe des tags simules de la version de demo (aucun lecteur NFC) --
# un par objet, cree automatiquement, pour que Tròba l'objècte soit jouable
# et que le panneau "Pausar un objècte" du kiosque puisse "poser" n'importe
# quel objet. Jamais exportes (voir content_transfer.py) : ils ne
# correspondent a aucun tag physique.
DEMO_TAG_PREFIX = "DEMO-"


def ensure_demo_tags():
    """v1.2 (demo) : associe un tag simule a chaque objet qui n'en a pas."""
    db = get_db()
    db.execute(
        """
        INSERT OR IGNORE INTO tags (uid, object_id)
        SELECT ? || objects.id, objects.id FROM objects
        WHERE NOT EXISTS (SELECT 1 FROM tags WHERE tags.object_id = objects.id)
        """,
        (DEMO_TAG_PREFIX,),
    )
    db.commit()


def list_tags_for_object(object_id):
    db = get_db()
    return db.execute("SELECT * FROM tags WHERE object_id = ?", (object_id,)).fetchall()


def pair_tag(uid, object_id):
    """Associe un tag (deja lu par le lecteur NFC) a un objet.

    Si l'UID existe deja (le tag etait associe a un autre objet, ou reutilise),
    on met simplement a jour l'association plutot que d'echouer -- pratique
    quand on recolle une etiquette sur un nouvel objet.
    """
    db = get_db()
    existing = db.execute("SELECT * FROM tags WHERE uid = ?", (uid,)).fetchone()
    if existing:
        db.execute("UPDATE tags SET object_id = ? WHERE uid = ?", (object_id, uid))
    else:
        db.execute("INSERT INTO tags (uid, object_id) VALUES (?, ?)", (uid, object_id))
    db.commit()


def unpair_tag(uid):
    db = get_db()
    db.execute("UPDATE tags SET object_id = NULL WHERE uid = ?", (uid,))
    db.commit()


# --- Fichiers medias ------------------------------------------------------

def save_image(file_storage):
    return _save_upload(file_storage, config.OBJECT_IMAGES_DIR, config.ALLOWED_IMAGE_EXTENSIONS)


def save_audio(file_storage):
    return _save_upload(file_storage, config.OBJECT_AUDIO_DIR, config.ALLOWED_AUDIO_EXTENSIONS)


def _save_upload(file_storage, target_dir, allowed_extensions):
    if file_storage is None or file_storage.filename == "":
        return None
    # v0.72 (revue de code) : secure_filename() en plus du prefixe aleatoire
    # deja en place -- le nom de fichier original (controle par le client
    # HTTP) n'etait jusqu'ici jamais assaini avant d'etre concatene au chemin
    # de destination. Un nom contenant un "/" (ou un antislash mal interprete
    # depuis un poste Windows) produisait un sous-dossier inexistant et
    # faisait planter file_storage.save() avec une FileNotFoundError non
    # rattrapee par la route admin (500 sur un upload pourtant legitime).
    # secure_filename() retire aussi tout ".." et caracteres speciaux, en plus
    # de os.path.basename() (deja utilise ailleurs, ex. mediatheque_manager.py).
    # v1.03 : voir managers/upload_utils.py (extension traitee a part)
    filename, ext = safe_upload_name(file_storage.filename)
    if ext not in allowed_extensions:
        raise ValueError(f"extension .{ext} non autorisee (autorise : {sorted(allowed_extensions)})")
    os.makedirs(target_dir, exist_ok=True)
    # Prefixe par un id de fichier temporaire pour eviter les collisions de noms
    safe_name = f"{os.urandom(4).hex()}_{filename}"
    file_storage.save(os.path.join(target_dir, safe_name))
    return safe_name


# --- v1.8 : dessin pour les jeux (PNG a fond transparent) ----------------------

def save_drawing(file_storage):
    return _save_upload(file_storage, config.OBJECT_DRAWINGS_DIR, config.ALLOWED_DRAWING_EXTENSIONS)


def drawing_info(filename):
    """{"transparent", "width", "height"} du dessin, ou None s'il est illisible.
    Transparent = au moins un pixel pas completement opaque."""
    if not filename:
        return None
    path = os.path.join(config.OBJECT_DRAWINGS_DIR, os.path.basename(filename))
    try:
        from PIL import Image

        with Image.open(path) as img:
            width, height = img.size
            if img.mode == "P" and "transparency" in img.info:
                img = img.convert("RGBA")
            if img.mode in ("RGBA", "LA"):
                transparent = img.getchannel("A").getextrema()[0] < 255
            else:
                transparent = False
    except ImportError:
        # Demo de bureau sans Pillow : en-tete PNG seul (canal alpha ou tRNS).
        return _png_header_info(path)
    except Exception:  # noqa: BLE001 -- fichier absent ou pas une image
        return None
    return {"transparent": transparent, "width": width, "height": height}


def _png_header_info(path):
    import struct

    try:
        with open(path, "rb") as fh:
            data = fh.read(1 << 20)
    except OSError:
        return None
    if data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        return None
    width, height, _depth, color_type = struct.unpack(">IIBB", data[16:26])
    transparent = color_type in (4, 6) or b"tRNS" in data
    return {"transparent": transparent, "width": width, "height": height}


def set_drawing(object_id, filename, use_in_game):
    """Le dessin n'est valide pour le jeu que s'il est transparent."""
    info = drawing_info(filename)
    game = 1 if (use_in_game and info and info["transparent"]) else 0
    db = get_db()
    db.execute("UPDATE objects SET drawing_filename = ?, drawing_game = ? WHERE id = ?",
               (filename or None, game, object_id))
    db.commit()
    return info


def drawing_report():
    """v1.9.1 : pourquoi chaque objet actif est (ou n'est pas) dans
    Calandreta golut. status : ok | not_ticked | not_transparent | unreadable
    | no_drawing."""
    report = []
    for row in get_db().execute("SELECT * FROM objects WHERE active = 1 ORDER BY sort_order, id").fetchall():
        obj = dict(row)
        if not obj.get("drawing_filename"):
            status = "no_drawing"
        elif obj.get("drawing_game"):
            status = "ok"
        else:
            info = drawing_info(obj["drawing_filename"])
            status = "unreadable" if info is None else ("not_ticked" if info["transparent"] else "not_transparent")
        report.append({"id": obj["id"], "name_oc": obj["name_oc"], "image": obj.get("image_filename"),
                       "drawing": obj.get("drawing_filename"), "status": status})
    order = {"unreadable": 0, "not_transparent": 1, "not_ticked": 2, "no_drawing": 3, "ok": 4}
    return sorted(report, key=lambda o: order[o["status"]])


def list_game_drawings():
    """Objets actifs dont le dessin est valide pour Calandreta golut."""
    return get_db().execute(
        "SELECT * FROM objects WHERE active = 1 AND drawing_game = 1 AND drawing_filename IS NOT NULL "
        "ORDER BY sort_order, id").fetchall()
