#!/usr/bin/python3
"""La Maleta en linha : mise a jour depuis GitHub.

Installe par install.sh dans /usr/local/sbin/maleta-web-maj (root) ;
s'utilise par :  sudo maleta-web maj [--verifier] [--forcer]

Lit la publication « web-latest » du depot (jamais « demo-latest », qui est
celle des bornes), telecharge l'archive maleta-web-v<version>.tar.gz si elle
est plus recente que la version installee, verifie son empreinte SHA-256
(annoncee par GitHub, ou fichier .sha256 publie a cote), son contenu, puis
rejoue son install.sh sans question. En cas d'echec, l'ancien code est remis.

Reglages possibles dans /etc/default/maleta-web :
  MAJ_DEPOT=proprietaire/depot   MAJ_ETIQUETTE=web-latest
Uniquement la bibliotheque standard de Python.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request

DEPOT = "fabtmt31-lang/maleta"
ETIQUETTE = "web-latest"
REGLAGES = "/etc/default/maleta-web"
CODE = "/opt/maleta-web"
ARCHIVE_RE = re.compile(r"^maleta-web-v(\d+(?:\.\d+)*)\.tar\.gz$")
TAILLE_MAX = 200 * 1024 * 1024
DELAI = 60
ELEMENTS_CODE = ("maleta-occitana", "web", "requirements.txt", "VERSION")


def lire_reglages():
    conf = {"depot": DEPOT, "etiquette": ETIQUETTE}
    try:
        with open(REGLAGES, encoding="utf-8") as f:
            for ligne in f:
                cle, _, valeur = ligne.strip().partition("=")
                valeur = valeur.strip().strip('"')
                if cle == "MAJ_DEPOT" and re.fullmatch(r"[\w.-]+/[\w.-]+", valeur):
                    conf["depot"] = valeur
                elif cle == "MAJ_ETIQUETTE" and re.fullmatch(r"[\w.-]+", valeur):
                    conf["etiquette"] = valeur
    except OSError:
        pass
    if conf["etiquette"] == "demo-latest" or conf["etiquette"].startswith("v"):
        sys.exit("Etiquette refusee : celle-ci est reservee aux bornes.")
    return conf


def version_tuple(texte):
    return tuple(int(x) for x in re.findall(r"\d+", texte or "")) or (0,)


def obtenir(url, accept="application/vnd.github+json"):
    req = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": "maleta-web-maj"})
    return urllib.request.urlopen(req, timeout=DELAI)


def telecharger(url, chemin):
    h = hashlib.sha256()
    taille = 0
    with obtenir(url, "application/octet-stream") as r, open(chemin, "wb") as f:
        while True:
            bloc = r.read(1 << 16)
            if not bloc:
                break
            taille += len(bloc)
            if taille > TAILLE_MAX:
                raise RuntimeError("archive trop grosse")
            h.update(bloc)
            f.write(bloc)
    return h.hexdigest()


def extraire(archive, dossier, racine_attendue):
    """N'accepte que des fichiers et dossiers sous racine_attendue/ (pas de liens)."""
    with tarfile.open(archive, "r:gz") as tar:
        membres = tar.getmembers()
        for m in membres:
            nom = m.name.rstrip("/")
            if nom != racine_attendue and not nom.startswith(racine_attendue + "/"):
                raise RuntimeError(f"contenu inattendu : {m.name}")
            if ".." in nom.split("/") or nom.startswith("/"):
                raise RuntimeError(f"chemin refuse : {m.name}")
            if not (m.isfile() or m.isdir()):
                raise RuntimeError(f"type de fichier refuse : {m.name}")
        for m in membres:
            m.mode = (m.mode | 0o644) & 0o755 if m.isfile() else 0o755
            m.uid = m.gid = 0
            m.uname = m.gname = "root"
        tar.extractall(dossier, members=membres)
    base = os.path.join(dossier, racine_attendue)
    for requis in ("install.sh", "VERSION", "web/run_web.py", "maleta-occitana/app.py"):
        if not os.path.isfile(os.path.join(base, requis)):
            raise RuntimeError(f"archive incomplete : {requis} manquant")
    return base


def main(args):
    if os.geteuid() != 0:
        sys.exit("A lancer avec sudo : sudo maleta-web maj")
    verifier = "--verifier" in args
    forcer = "--forcer" in args
    conf = lire_reglages()

    installee = "0"
    try:
        with open(os.path.join(CODE, "VERSION"), encoding="utf-8") as f:
            installee = f.read().strip()
    except OSError:
        pass

    url = f"https://api.github.com/repos/{conf['depot']}/releases/tags/{conf['etiquette']}"
    with obtenir(url) as r:
        publication = json.load(r)
    archives = [a for a in publication.get("assets", []) if ARCHIVE_RE.match(a.get("name", ""))]
    if not archives:
        sys.exit(f"Aucune archive maleta-web-v*.tar.gz dans « {conf['etiquette']} ».")
    archive = max(archives, key=lambda a: version_tuple(ARCHIVE_RE.match(a["name"]).group(1)))
    publiee = ARCHIVE_RE.match(archive["name"]).group(1)
    print(f"Installee : {installee}   Publiee : {publiee}")
    if version_tuple(publiee) <= version_tuple(installee) and not forcer:
        print("Deja a jour.")
        return 0
    if verifier:
        print("Une mise a jour est disponible : sudo maleta-web maj")
        return 0

    attendue = (archive.get("digest") or "").removeprefix("sha256:").lower()
    if not attendue:
        fichier_sha = next((a for a in publication.get("assets", [])
                            if a.get("name") == archive["name"] + ".sha256"), None)
        if fichier_sha:
            with obtenir(fichier_sha["browser_download_url"], "application/octet-stream") as r:
                attendue = r.read(200).decode("ascii", "replace").split()[0].lower()
    if not re.fullmatch(r"[0-9a-f]{64}", attendue):
        sys.exit("Empreinte SHA-256 de l'archive introuvable : mise a jour refusee.")

    with tempfile.TemporaryDirectory(prefix="maleta-web-maj-") as tmp:
        chemin = os.path.join(tmp, archive["name"])
        print(f"Telechargement de {archive['name']}...")
        if telecharger(archive["browser_download_url"], chemin) != attendue:
            sys.exit("Empreinte SHA-256 differente : archive refusee.")
        base = extraire(chemin, os.path.join(tmp, "x"), archive["name"][: -len(".tar.gz")])

        # Sauvegarde des donnees avant d'installer (base, medias, pages).
        if os.path.exists("/usr/local/sbin/maleta-web-sauvegarde"):
            if subprocess.run(["/usr/local/sbin/maleta-web-sauvegarde"]).returncode != 0:
                sys.exit("Sauvegarde impossible : mise a jour annulee.")

        # Copie de l'ancien code, pour revenir en arriere si install.sh echoue.
        secours = os.path.join(tmp, "ancien")
        os.makedirs(secours)
        for e in ELEMENTS_CODE:
            src = os.path.join(CODE, e)
            if os.path.isdir(src):
                shutil.copytree(src, os.path.join(secours, e), symlinks=True)
            elif os.path.isfile(src):
                shutil.copy2(src, secours)

        resultat = subprocess.run(["bash", "install.sh", "--non-interactif"], cwd=base,
                                  stdin=subprocess.DEVNULL)
        if resultat.returncode != 0:
            print("install.sh a echoue : retour a la version precedente.", file=sys.stderr)
            for e in ELEMENTS_CODE:
                cible = os.path.join(CODE, e)
                if os.path.isdir(cible):
                    shutil.rmtree(cible)
                elif os.path.exists(cible):
                    os.remove(cible)
                src = os.path.join(secours, e)
                if os.path.isdir(src):
                    shutil.copytree(src, cible, symlinks=True)
                elif os.path.isfile(src):
                    shutil.copy2(src, cible)
            subprocess.run(["systemctl", "restart", "maleta-web"])
            return 1
    print(f"Mise a jour terminee : version {publiee}.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
