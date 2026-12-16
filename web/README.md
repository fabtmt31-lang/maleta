# La Maleta en linha (version web)

Le même jeu que la borne, dans un navigateur : clavier et souris, une partie
par visiteur, recòrds sur 7 jours, administration sur `/gestion`.
Cahier des charges : `docs/cahier-des-charges-web.md`.

- `run_web.py` : lance le serveur (`MALETA_WEB=1`) ou gère les comptes (`compte ...`).
- `maleta_web/` : parties par visiteur, comptes, pages du site, sécurité.
- `deploy/` : `install.sh` et les commandes installées sur le VPS.

## Essai en local

    pip install -r web/requirements.txt
    MALETA_DATA_DIR=/tmp/maleta-web MALETA_COOKIE_SECURE=0 python web/run_web.py compte ajouter essai
    MALETA_DATA_DIR=/tmp/maleta-web MALETA_COOKIE_SECURE=0 python web/run_web.py
    # http://127.0.0.1:8005/  et  http://127.0.0.1:8005/gestion

## Archive et installation sur le VPS

    bash packaging/build_web_archive.sh        # dist/maleta-web-v<version>.tar.gz
    # sur le VPS :
    tar xzf maleta-web-v<version>.tar.gz && cd maleta-web-v<version> && sudo bash install.sh

Chaque push sur la branche de la version web publie aussi l'archive dans la
pre-release `web-latest` (workflow `build-web.yml`), que /gestion › Mesa a jorn
(ou `sudo maleta-web maj` sur le serveur) installe. Les bornes, elles, ne lisent que `demo-latest` : rien de cette
branche ne leur parvient.

La version se règle dans `maleta_web/setup.py` (`WEB_VERSION`) : à augmenter
à chaque livraison pour que `maleta-web maj` la voie.
