"""Comptes de l'administration du site (identifiant + mot de passe).

Les mots de passe ne sont jamais stockes : seulement leur empreinte
(werkzeug, scrypt). Les comptes se creent sur le serveur, en ligne de commande :
    sudo maleta-web compte ajouter <identifiant>
"""

import re

from werkzeug.security import check_password_hash, generate_password_hash

from db.database import get_db

MIN_LENGTH = 12
USERNAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,31}$")
# Empreinte factice : meme temps de calcul quand l'identifiant n'existe pas.
_DUMMY = generate_password_hash("maleta-occitana-compte-absent")


def create_table(db):
    db.execute("CREATE TABLE IF NOT EXISTS web_accounts ("
               " username TEXT PRIMARY KEY,"
               " password_hash TEXT NOT NULL,"
               " created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")


def validate(username, password):
    if not USERNAME_RE.match(username or ""):
        return "Identifiant : 2 à 32 caractères, minuscules, chiffres, « . », « - » ou « _ »."
    if len(password or "") < MIN_LENGTH:
        return f"Mot de passe : au moins {MIN_LENGTH} caractères."
    return None


def set_password(username, password):
    error = validate(username, password)
    if error:
        raise ValueError(error)
    db = get_db()
    db.execute("INSERT INTO web_accounts (username, password_hash) VALUES (?, ?) "
               "ON CONFLICT(username) DO UPDATE SET password_hash = excluded.password_hash",
               (username, generate_password_hash(password)))
    db.commit()


def delete(username):
    db = get_db()
    removed = db.execute("DELETE FROM web_accounts WHERE username = ?", (username,)).rowcount
    db.commit()
    return removed


def list_usernames():
    return [r["username"] for r in get_db().execute("SELECT username FROM web_accounts ORDER BY username")]


def count():
    return get_db().execute("SELECT COUNT(*) AS n FROM web_accounts").fetchone()["n"]


def check(username, password):
    row = get_db().execute("SELECT password_hash FROM web_accounts WHERE username = ?", (username,)).fetchone()
    if row is None:
        check_password_hash(_DUMMY, password or "")
        return False
    return check_password_hash(row["password_hash"], password or "")
