#!/usr/bin/python3
"""La Maleta en linha : mise a jour depuis GitHub.

Installe par install.sh dans /usr/local/sbin/maleta-web-maj (root).

  sudo maleta-web maj [--forcer]    installe la derniere version publiee
  sudo maleta-web maj --verifier    dit seulement s'il y en a une
  maleta-web-maj --demande          (lance par systemd, voir plus bas)

Lit la publication « web-latest » du depot (jamais « demo-latest », qui est
celle des bornes), telecharge l'archive maleta-web-v<version>.tar.gz si elle
est plus recente que la version installee, verifie son empreinte SHA-256
(annoncee par GitHub, ou fichier .sha256 publie a cote), son contenu,
sauvegarde les donnees, puis rejoue son install.sh sans question. En cas
d'echec, l'ancien code est remis.

Depuis /gestion › Mise a jour : le site (utilisateur maleta-web, sans aucun
droit root) ecrit seulement le mot « verifier » ou « installer » dans
/var/lib/maleta-web/maj/demande. L'unite maleta-web-maj.path voit le fichier
et lance « maleta-web-maj --demande » (root), qui le lit puis l'efface. Le
site ne choisit ni l'archive, ni le depot, ni aucun argument. L'etat
(etat.json) et le journal de la derniere operation sont ecrits dans
/var/lib/maleta-web-maj, que le site peut lire mais pas modifier.
Chaque nuit, maleta-web-maj-verif.timer verifie s'il y a une nouvelle version.

Reglages possibles dans /etc/default/maleta-web :
  MAJ_DEPOT=proprietaire/depot   MAJ_ETIQUETTE=web-latest
Uniquement la bibliotheque standard de Python.
"""

import datetime
import fcntl
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import urllib.request

DEPOT = "fabtmt31-lang/maleta"
ETIQUETTE = "web-latest"
REGLAGES = "/etc/default/maleta-web"
CODE = "/opt/maleta-web"
DEMANDE = "/var/lib/maleta-web/maj/demande"
DOSSIER_ETAT = "/var/lib/maleta-web-maj"
ARCHIVE_RE = re.compile(r"^maleta-web-v(\d+(?:\.\d+)*)\.tar\.gz$")
TAILLE_MAX = 200 * 1024 * 1024
DELAI = 60
ELEMENTS_CODE = ("maleta-occitana", "web", "requirements.txt", "VERSION")


class Echec(Exception):
    pass


def maintenant():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def lire_etat():
    try:
        with open(os.path.join(DOSSIER_ETAT, "etat.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def ecrire_etat(**valeurs):
    """etat.json : lu par /gestion. Ecriture atomique, dossier root."""
    os.makedirs(DOSSIER_ETAT, mode=0o755, exist_ok=True)
    etat = lire_etat()
    etat.update(valeurs, date=maintenant())
    tmp = os.path.join(DOSSIER_ETAT, ".etat.json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(etat, f, ensure_ascii=False)
    os.chmod(tmp, 0o644)
    os.replace(tmp, os.path.join(DOSSIER_ETAT, "etat.json"))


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
        raise Echec("Etiquette refusee : celle-ci est reservee aux bornes.")
    return conf


def version_tuple(texte):
    return tuple(int(x) for x in re.findall(r"\d+", texte or "")) or (0,)


def version_installee():
    try:
        with open(os.path.join(CODE, "VERSION"), encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return "0"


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
                raise Echec("archive trop grosse")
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
                raise Echec(f"contenu inattendu : {m.name}")
            if ".." in nom.split("/") or nom.startswith("/"):
                raise Echec(f"chemin refuse : {m.name}")
            if not (m.isfile() or m.isdir()):
                raise Echec(f"type de fichier refuse : {m.name}")
        for m in membres:
            m.mode = (m.mode | 0o644) & 0o755 if m.isfile() else 0o755
            m.uid = m.gid = 0
            m.uname = m.gname = "root"
        tar.extractall(dossier, members=membres)
    base = os.path.join(dossier, racine_attendue)
    for requis in ("install.sh", "VERSION", "web/run_web.py", "maleta-occitana/app.py"):
        if not os.path.isfile(os.path.join(base, requis)):
            raise Echec(f"archive incomplete : {requis} manquant")
    return base


def chercher(conf):
    """(publication, archive, version publiee) de la derniere web-latest."""
    url = f"https://api.github.com/repos/{conf['depot']}/releases/tags/{conf['etiquette']}"
    try:
        with obtenir(url) as r:
            publication = json.load(r)
    except OSError as erreur:
        raise Echec(f"GitHub injoignable : {erreur}") from erreur
    archives = [a for a in publication.get("assets", []) if ARCHIVE_RE.match(a.get("name", ""))]
    if not archives:
        raise Echec(f"Aucune archive maleta-web-v*.tar.gz dans « {conf['etiquette']} ».")
    archive = max(archives, key=lambda a: version_tuple(ARCHIVE_RE.match(a["name"]).group(1)))
    return publication, archive, ARCHIVE_RE.match(archive["name"]).group(1)


def empreinte_attendue(publication, archive):
    attendue = (archive.get("digest") or "").removeprefix("sha256:").lower()
    if not attendue:
        fichier_sha = next((a for a in publication.get("assets", [])
                            if a.get("name") == archive["name"] + ".sha256"), None)
        if fichier_sha:
            with obtenir(fichier_sha["browser_download_url"], "application/octet-stream") as r:
                attendue = r.read(200).decode("ascii", "replace").split()[0].lower()
    if not re.fullmatch(r"[0-9a-f]{64}", attendue):
        raise Echec("Empreinte SHA-256 de l'archive introuvable : mise a jour refusee.")
    return attendue


def verifier(conf):
    installee = version_installee()
    _, _, publiee = chercher(conf)
    disponible = version_tuple(publiee) > version_tuple(installee)
    ecrire_etat(etat="disponible" if disponible else "a_jour", installee=installee, publiee=publiee,
                message="Nouvelle version disponible." if disponible else "Le site est à jour.",
                verifie=maintenant())
    print(f"Installee : {installee}   Publiee : {publiee}")
    print("Une mise a jour est disponible : sudo maleta-web maj" if disponible else "Deja a jour.")
    return 0


def installer(conf, forcer=False):
    installee = version_installee()
    publication, archive, publiee = chercher(conf)
    print(f"Installee : {installee}   Publiee : {publiee}")
    if version_tuple(publiee) <= version_tuple(installee) and not forcer:
        ecrire_etat(etat="a_jour", installee=installee, publiee=publiee, message="Le site est déjà à jour.",
                    verifie=maintenant())
        print("Deja a jour.")
        return 0
    attendue = empreinte_attendue(publication, archive)
    ecrire_etat(etat="installation", installee=installee, publiee=publiee,
                message=f"Installation de la version {publiee}…")

    with tempfile.TemporaryDirectory(prefix="maleta-web-maj-") as tmp:
        chemin = os.path.join(tmp, archive["name"])
        print(f"Telechargement de {archive['name']}...", flush=True)
        if telecharger(archive["browser_download_url"], chemin) != attendue:
            raise Echec("Empreinte SHA-256 differente : archive refusee.")
        base = extraire(chemin, os.path.join(tmp, "x"), archive["name"][: -len(".tar.gz")])

        # Sauvegarde des donnees avant d'installer (base, medias, pages).
        if os.path.exists("/usr/local/sbin/maleta-web-sauvegarde"):
            if subprocess.run(["/usr/local/sbin/maleta-web-sauvegarde"]).returncode != 0:
                raise Echec("Sauvegarde impossible : mise a jour annulee.")

        # Copie de l'ancien code, pour revenir en arriere si install.sh echoue.
        secours = os.path.join(tmp, "ancien")
        os.makedirs(secours)
        for e in ELEMENTS_CODE:
            src = os.path.join(CODE, e)
            if os.path.isdir(src):
                shutil.copytree(src, os.path.join(secours, e), symlinks=True)
            elif os.path.isfile(src):
                shutil.copy2(src, secours)

        sys.stdout.flush()
        resultat = subprocess.run(["bash", "install.sh", "--non-interactif"], cwd=base,
                                  stdin=subprocess.DEVNULL, stdout=sys.stdout, stderr=sys.stderr)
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
            raise Echec(f"L'installation de la version {publiee} a échoué : la version {installee} a été remise.")
    ecrire_etat(etat="termine", installee=publiee, publiee=publiee,
                message=f"Version {publiee} installée.", verifie=maintenant())
    print(f"Mise a jour terminee : version {publiee}.")
    return 0


def lire_demande():
    """Le mot ecrit par le site, lu sans suivre de lien, puis efface."""
    try:
        fd = os.open(DEMANDE, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return None
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > 64:
            return None
        texte = os.read(fd, 64).decode("ascii", "replace").strip()
    finally:
        os.close(fd)
        try:
            os.remove(DEMANDE)
        except OSError:
            pass
    return texte if texte in ("verifier", "installer") else None


def main(args):
    if os.geteuid() != 0:
        sys.exit("A lancer avec sudo : sudo maleta-web maj")
    depuis_site = "--demande" in args
    os.makedirs(DOSSIER_ETAT, mode=0o755, exist_ok=True)
    verrou = open(os.path.join(DOSSIER_ETAT, ".verrou"), "w")
    try:
        fcntl.flock(verrou, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("Une mise a jour est deja en cours.")
        return 1

    if depuis_site:
        demande = lire_demande()
        if demande is None:
            return 0
        # Journal de cette operation, affiche dans /gestion.
        journal = open(os.path.join(DOSSIER_ETAT, "journal.txt"), "w", encoding="utf-8")
        os.chmod(journal.name, 0o644)
        os.dup2(journal.fileno(), 1)
        os.dup2(journal.fileno(), 2)
        sys.stdout = sys.stderr = journal
        print(f"{maintenant()} : demande « {demande} » depuis /gestion", flush=True)
        args = ["--verifier"] if demande == "verifier" else []

    try:
        conf = lire_reglages()
        if "--verifier" in args:
            if not depuis_site:
                ecrire_etat(etat="verification", message="Vérification…")
            return verifier(conf)
        return installer(conf, forcer="--forcer" in args)
    except Echec as erreur:
        ecrire_etat(etat="echec", installee=version_installee(), message=str(erreur))
        print(f"Erreur : {erreur}", file=sys.stderr)
        return 1
    finally:
        sys.stdout.flush()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
