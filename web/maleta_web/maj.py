"""Mise a jour du site depuis /gestion (voir web/deploy/maleta-web-maj.py).

Le site tourne sans aucun droit root : il ne fait que deposer le mot
« verifier » ou « installer » dans DATA_DIR/maj/demande, et lire l'etat ecrit
par root dans /var/lib/maleta-web-maj (etat.json, journal.txt).
"""

import json
import os
import time

import config

DOSSIER_ETAT = os.environ.get("MALETA_MAJ_ETAT_DIR", "/var/lib/maleta-web-maj")
DEMANDES = ("verifier", "installer")
JOURNAL_MAX = 20000


def _demande_path():
    return os.path.join(config.DATA_DIR, "maj", "demande")


def disponible():
    """Vrai sur un serveur installe par install.sh (le dossier d'etat existe)."""
    return os.path.isdir(DOSSIER_ETAT)


def etat():
    try:
        with open(os.path.join(DOSSIER_ETAT, "etat.json"), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    data["en_attente"] = os.path.exists(_demande_path())
    try:
        age = time.time() - os.path.getmtime(_demande_path())
        data["attente_secondes"] = int(age)
    except OSError:
        pass
    return data


def journal():
    try:
        with open(os.path.join(DOSSIER_ETAT, "journal.txt"), encoding="utf-8", errors="replace") as f:
            texte = f.read()
    except OSError:
        return ""
    return texte[-JOURNAL_MAX:]


def demander(quoi):
    if quoi not in DEMANDES:
        raise ValueError(quoi)
    dossier = os.path.dirname(_demande_path())
    os.makedirs(dossier, exist_ok=True)
    tmp = os.path.join(dossier, ".demande.tmp")
    with open(tmp, "w", encoding="ascii") as f:
        f.write(quoi + "\n")
    os.replace(tmp, _demande_path())
