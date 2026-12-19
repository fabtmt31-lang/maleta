"""Acces SQLite - pas d'ORM, meme choix que sur Histoires du Soir.

Un connexion par requete (via `get_db()`), fermee automatiquement a la fin
de la requete Flask par `close_db` (enregistre dans app.py). Cela evite les
soucis de connexion SQLite partagee entre threads (important ici car le
lecteur NFC et le poll manette tournent dans des threads a part).
"""

import sqlite3

from flask import g

import config


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(config.DATABASE_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


ESCOTA_DEFAULT_RUBRICS = ("Cançons", "Contes", "Vidèos", "Entrevistas")


def init_db():
    """Cree les tables si elles n'existent pas encore. Ne supprime jamais rien."""
    with open(config.SCHEMA_PATH, "r", encoding="utf-8") as f:
        schema = f.read()
    conn = sqlite3.connect(config.DATABASE_PATH)
    try:
        had_escota = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'escota_rubrics'").fetchone()
        had_ressorsas = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'ressorsa_temas'").fetchone()
        conn.executescript(schema)
        _add_missing_columns(conn)
        if not had_escota:
            # v1.8 : rubriques de depart d'Escota occitan (une seule fois :
            # une rubrique supprimee ne revient pas)
            conn.executemany("INSERT OR IGNORE INTO escota_rubrics (name, sort_order) VALUES (?, ?)",
                             [(name, i) for i, name in enumerate(ESCOTA_DEFAULT_RUBRICS, 1)])
        if not had_ressorsas:
            # v1.96 : themes et ressources de depart d'« Anar mai luènh » (une
            # seule fois : ce qui est supprime dans l'admin ne revient pas)
            from managers.ressorsas_manager import seed_defaults
            seed_defaults(conn)
        conn.commit()
    finally:
        conn.close()


# v1.5 : colonnes ajoutees a une table existante (CREATE TABLE IF NOT EXISTS
# ne touche pas une table deja creee) -- ajoutees sans rien effacer.
ADDED_COLUMNS = [
    ("media_items", "fullscreen", "INTEGER NOT NULL DEFAULT 0"),
    # v1.8 : dessin PNG transparent pour les jeux (Calandreta golut)
    ("objects", "drawing_filename", "TEXT"),
    ("objects", "drawing_game", "INTEGER NOT NULL DEFAULT 0"),
    # v1.92 : recòrd fait pendant un evenement (classement de l'evenement)
    ("scores", "event_id", "INTEGER"),
]


def _add_missing_columns(conn):
    for table, column, definition in ADDED_COLUMNS:
        existing = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
        if column not in existing:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
