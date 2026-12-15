#!/usr/bin/env bash
#
# Construit l'archive de la VERSION WEB (La Maleta en linha, sur le VPS) :
#
#   bash packaging/build_web_archive.sh   -> dist/maleta-web-v<version>.tar.gz (+ .sha256)
#
# Installation et mise a jour sur le VPS :
#   tar xzf maleta-web-v<version>.tar.gz
#   cd maleta-web-v<version> && sudo bash install.sh
#
# Rien de la borne n'en depend : ni demo-latest, ni l'archive de la borne.
# Jamais de base de donnees, de medias, de cle ni de mot de passe dedans.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERSION="$(sed -n 's/^WEB_VERSION = "\([0-9.]*\)".*/\1/p' "${ROOT}/web/maleta_web/setup.py")"
[[ -n "$VERSION" ]] || { echo "WEB_VERSION introuvable" >&2; exit 1; }
NOM="maleta-web-v${VERSION}"
BUILD="${ROOT}/build/web"
OUT="${ROOT}/dist/${NOM}.tar.gz"

rm -rf "${BUILD}"
mkdir -p "${BUILD}/${NOM}" "${ROOT}/dist"
DEST="${BUILD}/${NOM}"

# L'appli commune (moins ce qui ne sert qu'a la borne).
tar -C "${ROOT}" \
    --exclude='__pycache__' --exclude='*.pyc' --exclude='*.db' --exclude='.secret_key' \
    --exclude='sauvegardes' --exclude='maleta-occitana/static/vendor' --exclude='maleta-occitana/maj' \
    --exclude='maleta-occitana/install.sh' --exclude='maleta-occitana/run_pc.py' \
    --exclude='maleta-occitana/run_dev.py' --exclude='maleta-occitana/importer_contenu.py' \
    -cf - maleta-occitana | tar -C "${DEST}" -xf -
find "${DEST}/maleta-occitana/media" -type f ! -name '.gitkeep' -delete
# La partie web.
tar -C "${ROOT}" --exclude='__pycache__' --exclude='*.pyc' -cf - web | tar -C "${DEST}" -xf -
rm -f "${DEST}/web/requirements.txt"
cp "${ROOT}/web/requirements.txt" "${DEST}/requirements.txt"
cp "${ROOT}/web/deploy/install.sh" "${DEST}/install.sh"
echo "${VERSION}" > "${DEST}/VERSION"
cat > "${DEST}/LISEZ-MOI.txt" <<TXT
La Maleta en linha v${VERSION} (version web)

Installation ou mise a jour sur le VPS (Debian / Ubuntu) :

    tar xzf ${NOM}.tar.gz
    cd ${NOM}
    sudo bash install.sh

Par defaut : site maleta.appsdoc.fr, service sur 127.0.0.1:8005, administration
sur /gestion. Le script demande l'identifiant et le mot de passe du premier
compte de l'administration (rien n'est ecrit dans l'archive).
Options : sudo bash install.sh --help

Ensuite : maleta-web etat | journal | sudo maleta-web compte ... | sudo maleta-web maj
TXT
chmod 0755 "${DEST}/install.sh" "${DEST}/web/deploy/"*
# Garde-fou : jamais de donnees dans l'archive.
if find "${DEST}" \( -name '*.db' -o -name '.secret_key' -o -name '*.sqlite' \) | grep -q .; then
    echo "Donnees trouvees dans l'archive : arret." >&2; exit 1
fi

rm -f "${OUT}" "${OUT}.sha256"
tar -C "${BUILD}" --owner=0 --group=0 --numeric-owner --sort=name -czf "${OUT}" "${NOM}"
(cd "${ROOT}/dist" && sha256sum "${NOM}.tar.gz" > "${NOM}.tar.gz.sha256")
echo "== Archive web : ${OUT} ($(du -h "${OUT}" | cut -f1)) =="
