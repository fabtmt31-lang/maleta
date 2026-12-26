"""Etiquettes des objets (v1.8).

Liste officielle (page Admin > Objèctes > Etiquetas) : on ne tape plus une
categorie a la main dans un objet, on choisit une ou plusieurs etiquettes.
Anti-doublon : accents, majuscules, espaces et pluriel simple ignores, et
comparaison avec le nom occitan ET le nom francais des etiquettes
existantes (« noel » propose « Nadal (Noël) »).

Les etiquettes servent aussi de themes a la Memòria (toutes celles qui ont
au moins 6 objets actifs avec image) et de filtre aux jeux.
"""

import json
import re
import unicodedata

from db.database import get_db

COLORS = ["#E2892B", "#B3141C", "#3E8E41", "#2E86C1", "#6C5B7B", "#8D6E63", "#D4AC0D", "#16A085", "#C2185B", "#546E7A"]


class LabelError(ValueError):
    """Message affichable tel quel dans l'admin."""


class SimilarLabel(LabelError):
    def __init__(self, existing):
        self.existing = existing
        name = existing["name_oc"] + (f" ({existing['name_fr']})" if existing["name_fr"] else "")
        super().__init__(f"Ressemble à « {name} », qui existe déjà.")


def normalize(text):
    text = unicodedata.normalize("NFD", text or "")
    text = "".join(c for c in text if unicodedata.category(c) != "Mn").casefold()
    return re.sub(r"[^a-z0-9]", "", text)


def _stems(text):
    n = normalize(text)
    if not n:
        return set()
    out = {n}
    for suffix in ("s", "x"):
        if n.endswith(suffix) and len(n) > 3:
            out.add(n[:-1])
    return out


def _close(a, b):
    """Une seule lettre de difference (faute de frappe), pour les mots >= 5."""
    if min(len(a), len(b)) < 5 or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) <= 1
    short, long_ = sorted((a, b), key=len)
    return any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))


def find_similar(name_oc, name_fr="", exclude_id=None):
    wanted = _stems(name_oc) | _stems(name_fr)
    for label in list_labels():
        if label["id"] == exclude_id:
            continue
        have = _stems(label["name_oc"]) | _stems(label["name_fr"])
        if wanted & have or any(_close(a, b) for a in wanted for b in have):
            return label
    return None


def list_labels():
    """Avec n_objects (objets) et n_images (objets actifs avec image)."""
    return get_db().execute("""
        SELECT labels.*,
               COUNT(object_labels.object_id) AS n_objects,
               SUM(CASE WHEN objects.active = 1 AND objects.image_filename IS NOT NULL
                        AND objects.image_filename != '' THEN 1 ELSE 0 END) AS n_images
        FROM labels
        LEFT JOIN object_labels ON object_labels.label_id = labels.id
        LEFT JOIN objects ON objects.id = object_labels.object_id
        GROUP BY labels.id
        ORDER BY labels.sort_order, labels.name_oc COLLATE NOCASE
    """).fetchall()


def get_label(label_id):
    return get_db().execute("SELECT * FROM labels WHERE id = ?", (label_id,)).fetchone()


def _clean(name_oc, name_fr, color):
    name_oc = " ".join((name_oc or "").split())[:40]
    name_fr = " ".join((name_fr or "").split())[:40] or None
    if not normalize(name_oc):
        raise LabelError("Le nom occitan de l'étiquette est obligatoire.")
    if color not in COLORS:
        color = None
    return name_oc, name_fr, color


def create_label(name_oc, name_fr="", color=None, force=False):
    name_oc, name_fr, color = _clean(name_oc, name_fr, color)
    similar = find_similar(name_oc, name_fr or "")
    if similar is not None:
        if not force or normalize(similar["name_oc"]) == normalize(name_oc):
            raise SimilarLabel(similar)
    db = get_db()
    if color is None:
        color = COLORS[db.execute("SELECT COUNT(*) FROM labels").fetchone()[0] % len(COLORS)]
    cur = db.execute("INSERT INTO labels (name_oc, name_fr, color) VALUES (?, ?, ?)", (name_oc, name_fr, color))
    db.commit()
    return cur.lastrowid


def update_label(label_id, name_oc, name_fr="", color=None):
    name_oc, name_fr, color = _clean(name_oc, name_fr, color)
    for label in list_labels():
        if label["id"] != label_id and normalize(label["name_oc"]) == normalize(name_oc):
            raise LabelError(f"« {label['name_oc']} » existe déjà : utiliser « Fusionner ».")
    db = get_db()
    current = get_label(label_id)
    if current is None:
        raise LabelError("Étiquette introuvable.")
    db.execute("UPDATE labels SET name_oc = ?, name_fr = ?, color = ? WHERE id = ?",
               (name_oc, name_fr, color or current["color"], label_id))
    db.commit()


def merge_labels(source_id, target_id):
    """Reunit source dans target (les objets gardent target), puis supprime source."""
    if source_id == target_id or get_label(source_id) is None or get_label(target_id) is None:
        raise LabelError("Choisir deux étiquettes différentes.")
    db = get_db()
    db.execute("INSERT OR IGNORE INTO object_labels (object_id, label_id) "
               "SELECT object_id, ? FROM object_labels WHERE label_id = ?", (target_id, source_id))
    db.execute("DELETE FROM labels WHERE id = ?", (source_id,))
    db.commit()
    remap_references({source_id: target_id})


def delete_label(label_id):
    """Renvoie les jeux qui ne proposaient que certaines etiquettes, dont celle-ci."""
    db = get_db()
    db.execute("DELETE FROM labels WHERE id = ?", (label_id,))
    db.commit()
    return remap_references({label_id: None})


# --- v1.98 : etiquettes choisies dans les reglages des jeux et les evenements ---
# Elles y sont gardees par numero : une etiquette supprimee, fusionnee ou
# recreee par un import doit y etre suivie, sinon le jeu ne trouve plus rien.

def existing_ids(label_ids):
    if not label_ids:
        return []
    known = {row["id"] for row in get_db().execute("SELECT id FROM labels")}
    return [i for i in label_ids if i in known]


def names_by_id():
    """Photo des etiquettes avant un import (voir repair_references)."""
    return {row["id"]: row["name_oc"] for row in get_db().execute("SELECT id, name_oc FROM labels")}


def repair_references(before):
    """Apres un import : retrouve par leur nom les etiquettes de `before`."""
    mapping = {}
    for label_id, name in before.items():
        label = find_by_name(name)
        new_id = label["id"] if label is not None else None
        if new_id != label_id:
            mapping[label_id] = new_id
    return remap_references(mapping)


def remap_references(mapping):
    """{ancien numero: nouveau numero ou None (supprimee)} applique aux
    reglages des jeux et aux evenements. Renvoie les jeux concernes."""
    from managers import settings_manager
    if not mapping:
        return []

    def ids(values):
        return list(dict.fromkeys(n for n in (mapping.get(v, v) for v in values) if n is not None))

    touched = []
    for game_id, game in settings_manager.get_game_settings().items():
        labels = game.get("labels") or []
        if labels and ids(labels) != labels:
            settings_manager.set_game_settings(game_id, {"labels": ids(labels)})
            touched.append(game_id)

    db = get_db()
    for row in db.execute("SELECT id, options FROM events").fetchall():
        try:
            options = json.loads(row["options"] or "{}")
            overrides = options.get("overrides") or {}
        except (ValueError, AttributeError):
            continue
        changed = False
        for values in overrides.values():
            if not isinstance(values, dict):
                continue
            for key in ("labels", "themes"):
                old = values.get(key)
                if not isinstance(old, list) or not old:
                    continue
                if key == "labels":
                    new = ids(old)
                else:  # Memòria : "all", "vilatges", "label:<numero>"
                    new = []
                    for theme in old:
                        prefix, _, number = str(theme).partition(":")
                        if prefix == "label" and number.isdigit():
                            target = mapping.get(int(number), int(number))
                            theme = f"label:{target}" if target is not None else None
                        if theme is not None and theme not in new:
                            new.append(theme)
                if new != old:
                    changed = True
                    if new:
                        values[key] = new
                    else:
                        del values[key]
        if changed:
            db.execute("UPDATE events SET options = ? WHERE id = ?", (json.dumps(options, ensure_ascii=False), row["id"]))
    db.commit()
    return touched


# --- Objets <-> etiquettes ---------------------------------------------------

def labels_for_object(object_id):
    return get_db().execute("""
        SELECT labels.* FROM labels JOIN object_labels ON object_labels.label_id = labels.id
        WHERE object_labels.object_id = ? ORDER BY labels.name_oc COLLATE NOCASE
    """, (object_id,)).fetchall()


def labels_by_object():
    out = {}
    for row in get_db().execute("""
        SELECT object_labels.object_id, labels.* FROM object_labels
        JOIN labels ON labels.id = object_labels.label_id ORDER BY labels.name_oc COLLATE NOCASE
    """):
        out.setdefault(row["object_id"], []).append(row)
    return out


def set_object_labels(object_id, label_ids, commit=True):
    db = get_db()
    valid = {row["id"] for row in db.execute("SELECT id FROM labels")}
    db.execute("DELETE FROM object_labels WHERE object_id = ?", (object_id,))
    db.executemany("INSERT OR IGNORE INTO object_labels (object_id, label_id) VALUES (?, ?)",
                   [(object_id, i) for i in dict.fromkeys(label_ids) if i in valid])
    if commit:
        db.commit()


def add_label(object_ids, label_id):
    db = get_db()
    db.executemany("INSERT OR IGNORE INTO object_labels (object_id, label_id) VALUES (?, ?)",
                   [(i, label_id) for i in object_ids])
    db.commit()


def remove_label(object_ids, label_id):
    db = get_db()
    db.executemany("DELETE FROM object_labels WHERE object_id = ? AND label_id = ?", [(i, label_id) for i in object_ids])
    db.commit()


def object_ids_with_labels(label_ids):
    """Objets qui portent au moins une de ces etiquettes (filtre des jeux)."""
    if not label_ids:
        return None
    marks = ",".join("?" for _ in label_ids)
    return {row[0] for row in get_db().execute(
        f"SELECT DISTINCT object_id FROM object_labels WHERE label_id IN ({marks})", list(label_ids))}


def find_by_name(name):
    """Etiquette dont le nom occitan (ou francais) correspond, sans accents."""
    n = normalize(name)
    if not n:
        return None
    for label in list_labels():
        if normalize(label["name_oc"]) == n or (label["name_fr"] and normalize(label["name_fr"]) == n):
            return label
    return None


def get_or_create(name, commit=True):
    """Import : retrouve l'etiquette par son nom, sinon la cree."""
    label = find_by_name(name)
    if label is not None:
        return label["id"]
    name_oc, name_fr, color = _clean(name, "", None)
    db = get_db()
    cur = db.execute("INSERT INTO labels (name_oc, name_fr, color) VALUES (?, ?, ?)",
                     (name_oc, None, COLORS[db.execute("SELECT COUNT(*) FROM labels").fetchone()[0] % len(COLORS)]))
    if commit:
        db.commit()
    return cur.lastrowid
