#!/usr/bin/env bash
#
# La Maleta en linha -- installation / mise a jour sur le VPS (Debian, Ubuntu).
#
#   tar xzf maleta-web-v<version>.tar.gz
#   cd maleta-web-v<version> && sudo bash install.sh
#
# Peut etre relance autant de fois qu'on veut (c'est aussi la mise a jour) :
# le code est remplace, les donnees (base, medias, comptes) ne sont jamais
# touchees.
#
#   Code        /opt/maleta-web            (root, lecture seule pour le service)
#   Donnees     /var/lib/maleta-web        (utilisateur maleta-web)
#   Reglages    /etc/default/maleta-web    (port, domaine... cree une seule fois)
#   Service     maleta-web.service         (127.0.0.1:8005 par defaut)
#   Commande    maleta-web                 (comptes, etat, journal, sauvegarde, maj)
#   Sauvegarde  /var/backups/maleta-web    (chaque nuit, 14 jours gardes)
#   nginx       /etc/nginx/sites-available/<domaine>  (cree s'il n'existe pas)
#
# Options :
#   --domaine NOM      nom du site (defaut : maleta.appsdoc.fr)
#   --port N           port local du service (defaut : 8005)
#   --sans-nginx       ne pas toucher a nginx
#   --non-interactif   aucune question (mise a jour automatique)
#
# Aucun mot de passe n'est ecrit dans ce script ni dans l'archive : le compte
# de l'administration (/gestion) est cree a la premiere installation, en
# tapant le mot de passe au clavier.

set -euo pipefail

SOURCE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CODE=/opt/maleta-web
DONNEES=/var/lib/maleta-web
SAUVEGARDES=/var/backups/maleta-web
REGLAGES=/etc/default/maleta-web
UTILISATEUR=maleta-web
SERVICE=maleta-web

DOMAINE=""
PORT=""
NGINX=1
INTERACTIF=1
[[ -t 0 ]] || INTERACTIF=0

while [[ $# -gt 0 ]]; do
    case "$1" in
        --domaine) DOMAINE="${2:?}"; shift 2 ;;
        --port) PORT="${2:?}"; shift 2 ;;
        --sans-nginx) NGINX=0; shift ;;
        --non-interactif) INTERACTIF=0; shift ;;
        -h|--help) sed -n '2,30p' "$0"; exit 0 ;;
        *) echo "Option inconnue : $1" >&2; exit 2 ;;
    esac
done

etape() { printf '\n\033[1;34m== %s\033[0m\n' "$*"; }
info() { printf '   %s\n' "$*"; }
attention() { printf '\033[1;33m   ! %s\033[0m\n' "$*"; }
erreur() { printf '\033[1;31mErreur : %s\033[0m\n' "$*" >&2; exit 1; }
question() {  # question "texte" defaut(o/n) -> 0 si oui
    local reponse defaut="$2"
    if [[ $INTERACTIF -eq 0 ]]; then [[ "$defaut" == o ]]; return; fi
    read -r -p "   $1 [$([[ $defaut == o ]] && echo O/n || echo o/N)] " reponse || true
    reponse="${reponse:-$defaut}"
    [[ "${reponse,,}" == o* || "${reponse,,}" == y* ]]
}

# --- verifications -------------------------------------------------------------------

[[ $EUID -eq 0 ]] || erreur "lancer avec sudo : sudo bash install.sh"
[[ -f "$SOURCE/web/run_web.py" && -f "$SOURCE/maleta-occitana/app.py" ]] \
    || erreur "lancer install.sh depuis le dossier extrait de l'archive."
command -v apt-get >/dev/null || erreur "il faut une Debian ou une Ubuntu (apt)."
VERSION="$(cat "$SOURCE/VERSION" 2>/dev/null || echo '?')"

# Reglages deja enregistres (une reinstallation garde le meme domaine et port).
if [[ -f "$REGLAGES" ]]; then
    ANCIEN_PORT="$(sed -n 's/^MALETA_WEB_PORT=//p' "$REGLAGES" | tr -d '"')"
    ANCIEN_DOMAINE="$(sed -n 's/^MALETA_WEB_DOMAINE=//p' "$REGLAGES" | tr -d '"')"
fi
PORT="${PORT:-${ANCIEN_PORT:-8005}}"
DOMAINE="${DOMAINE:-${ANCIEN_DOMAINE:-maleta.appsdoc.fr}}"
[[ "$PORT" =~ ^[0-9]+$ ]] || erreur "port invalide : $PORT"
[[ "$DOMAINE" =~ ^[a-z0-9.-]+$ ]] || erreur "domaine invalide : $DOMAINE"

echo "La Maleta en linha v${VERSION} -> https://${DOMAINE}/ (service sur 127.0.0.1:${PORT})"

if [[ -z "${ANCIEN_PORT:-}" ]] && command -v ss >/dev/null && ss -ltnH "sport = :$PORT" | grep -q .; then
    erreur "le port $PORT est deja utilise par un autre programme (ss -ltnp). Choisir --port."
fi

# --- paquets systeme -----------------------------------------------------------------

etape "Paquets systeme"
PAQUETS=(python3 python3-venv python3-pip sqlite3 rsync curl ca-certificates)
MANQUANTS=()
for p in "${PAQUETS[@]}"; do dpkg -s "$p" >/dev/null 2>&1 || MANQUANTS+=("$p"); done
if [[ ${#MANQUANTS[@]} -gt 0 ]]; then
    info "installation : ${MANQUANTS[*]}"
    apt-get update -qq
    DEBIAN_FRONTEND=noninteractive apt-get install -y -qq "${MANQUANTS[@]}" >/dev/null
else
    info "deja presents."
fi
python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' || erreur "Python 3.9 ou plus recent necessaire."

# --- utilisateur et dossiers ---------------------------------------------------------

etape "Utilisateur et dossiers"
if ! id "$UTILISATEUR" >/dev/null 2>&1; then
    useradd --system --home-dir "$DONNEES" --no-create-home --shell /usr/sbin/nologin "$UTILISATEUR"
    info "utilisateur $UTILISATEUR cree."
fi
install -d -m 0750 -o "$UTILISATEUR" -g "$UTILISATEUR" "$DONNEES" "$DONNEES/pages" "$DONNEES/maj"
# Etat des mises a jour : ecrit par root, lu par le site (/gestion › Mise a jour).
install -d -m 0755 -o root -g root /var/lib/maleta-web-maj
install -d -m 0700 -o root -g root "$SAUVEGARDES"
install -d -m 0755 "$CODE"

# --- code ----------------------------------------------------------------------------

etape "Code (version ${VERSION})"
# Copie dans un dossier neuf puis echange : le service n'a jamais un melange
# de deux versions.
NEUF="$CODE/.neuf"
rm -rf "$NEUF"
install -d -m 0755 "$NEUF"
rsync -a --exclude '__pycache__' --exclude '*.pyc' \
    "$SOURCE/maleta-occitana" "$SOURCE/web" "$SOURCE/requirements.txt" "$SOURCE/VERSION" "$NEUF/"
chown -R root:root "$NEUF"
chmod -R u=rwX,go=rX "$NEUF"

# Environnement Python : refait seulement si les dependances changent.
BESOINS="$(sha256sum "$NEUF/requirements.txt" | cut -d' ' -f1)"
if [[ ! -x "$CODE/venv/bin/python" ]] || [[ "$(cat "$CODE/venv/.besoins" 2>/dev/null)" != "$BESOINS" ]] \
        || ! "$CODE/venv/bin/python" -c 'import flask_socketio, simple_websocket, PIL' 2>/dev/null; then
    info "environnement Python (pip)..."
    rm -rf "$CODE/venv.neuf"
    python3 -m venv "$CODE/venv.neuf"
    "$CODE/venv.neuf/bin/pip" install -q --upgrade pip >/dev/null
    "$CODE/venv.neuf/bin/pip" install -q -r "$NEUF/requirements.txt"
    echo "$BESOINS" > "$CODE/venv.neuf/.besoins"
    # Le service lance venv/bin/python directement : le venv peut etre
    # deplace (seuls les raccourcis de venv/bin, inutilises, gardent l'ancien chemin).
    rm -rf "$CODE/venv.ancien"
    [[ -d "$CODE/venv" ]] && mv "$CODE/venv" "$CODE/venv.ancien"
    mv "$CODE/venv.neuf" "$CODE/venv"
    rm -rf "$CODE/venv.ancien"
else
    info "environnement Python inchange."
fi

# Echange des dossiers de code.
for d in maleta-occitana web requirements.txt VERSION; do
    rm -rf "$CODE/.ancien-$d"
    [[ -e "$CODE/$d" ]] && mv "$CODE/$d" "$CODE/.ancien-$d"
    mv "$NEUF/$d" "$CODE/$d"
done
rm -rf "$NEUF" "$CODE"/.ancien-*
info "installe dans $CODE"

# --- reglages ------------------------------------------------------------------------

etape "Reglages"
if [[ ! -f "$REGLAGES" ]]; then
    cat > "$REGLAGES" <<EOF
# La Maleta en linha : reglages du service (lus par systemd).
# Apres modification : sudo systemctl restart maleta-web
MALETA_WEB_DOMAINE=${DOMAINE}
MALETA_WEB_HOST=127.0.0.1
MALETA_WEB_PORT=${PORT}
# Cookies "Secure" : le site doit etre servi en HTTPS (mettre 0 seulement pour un essai en http).
MALETA_COOKIE_SECURE=1
# Nombre de parties en meme temps (au-dela : page "Tròp de monde").
MALETA_WEB_MAX_PARTIES=200
# Taille maximale d'un envoi de fichier dans /gestion (Mo).
MALETA_WEB_MAX_UPLOAD_MB=60
TZ=Europe/Paris
EOF
    chmod 0644 "$REGLAGES"
    info "cree : $REGLAGES"
else
    info "garde : $REGLAGES"
fi

# --- service systemd -----------------------------------------------------------------

etape "Service systemd"
cat > "/etc/systemd/system/${SERVICE}.service" <<EOF
[Unit]
Description=La Maleta en linha (version web)
After=network.target

[Service]
Type=simple
User=${UTILISATEUR}
Group=${UTILISATEUR}
EnvironmentFile=${REGLAGES}
Environment=MALETA_WEB=1
Environment=MALETA_DATA_DIR=${DONNEES}
Environment=MALETA_APP_DIR=${CODE}/maleta-occitana
Environment=PYTHONUNBUFFERED=1
Environment=PYTHONDONTWRITEBYTECODE=1
WorkingDirectory=${DONNEES}
ExecStart=${CODE}/venv/bin/python ${CODE}/web/run_web.py
Restart=always
RestartSec=3
TimeoutStopSec=10
UMask=0027
# Le service ne peut ecrire que dans ses donnees.
NoNewPrivileges=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectSystem=strict
ProtectHome=yes
ReadWritePaths=${DONNEES}
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictSUIDSGID=yes
LockPersonality=yes
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
CapabilityBoundingSet=
SystemCallArchitectures=native

[Install]
WantedBy=multi-user.target
EOF

# Commandes d'exploitation.
install -m 0755 "$SOURCE/web/deploy/maleta-web" /usr/local/bin/maleta-web
install -m 0755 "$SOURCE/web/deploy/maleta-web-sauvegarde" /usr/local/sbin/maleta-web-sauvegarde
install -m 0755 "$SOURCE/web/deploy/maleta-web-maj.py" /usr/local/sbin/maleta-web-maj

# Sauvegarde chaque nuit.
cat > "/etc/systemd/system/${SERVICE}-sauvegarde.service" <<EOF
[Unit]
Description=La Maleta en linha : sauvegarde de la base et des medias

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/maleta-web-sauvegarde
EOF
cat > "/etc/systemd/system/${SERVICE}-sauvegarde.timer" <<EOF
[Unit]
Description=La Maleta en linha : sauvegarde chaque nuit

[Timer]
OnCalendar=*-*-* 03:20
RandomizedDelaySec=20min
Persistent=true

[Install]
WantedBy=timers.target
EOF

# Mise a jour demandee depuis /gestion : le site depose « verifier » ou
# « installer » dans ${DONNEES}/maj/demande ; root la traite (maleta-web-maj).
cat > "/etc/systemd/system/${SERVICE}-maj.path" <<EOF
[Unit]
Description=La Maleta en linha : demande de mise a jour depuis /gestion

[Path]
PathExists=${DONNEES}/maj/demande
Unit=${SERVICE}-maj.service

[Install]
WantedBy=multi-user.target
EOF
cat > "/etc/systemd/system/${SERVICE}-maj.service" <<EOF
[Unit]
Description=La Maleta en linha : mise a jour demandee depuis /gestion
After=network-online.target

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/maleta-web-maj --demande
TimeoutStartSec=30min
EOF
cat > "/etc/systemd/system/${SERVICE}-maj-verif.service" <<EOF
[Unit]
Description=La Maleta en linha : y a-t-il une nouvelle version ?
After=network-online.target

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/maleta-web-maj --verifier
EOF
cat > "/etc/systemd/system/${SERVICE}-maj-verif.timer" <<EOF
[Unit]
Description=La Maleta en linha : verification des mises a jour chaque nuit

[Timer]
OnCalendar=*-*-* 04:40
RandomizedDelaySec=30min
Persistent=true

[Install]
WantedBy=timers.target
EOF

if [[ -d /run/systemd/system ]]; then
    systemctl daemon-reload
    systemctl enable --quiet "${SERVICE}.service" "${SERVICE}-sauvegarde.timer" \
        "${SERVICE}-maj.path" "${SERVICE}-maj-verif.timer"
    systemctl start --quiet "${SERVICE}-sauvegarde.timer" "${SERVICE}-maj.path" "${SERVICE}-maj-verif.timer"
    systemctl restart "${SERVICE}.service"
    info "service demarre, attente de la reponse..."
    OK=0
    for _ in $(seq 1 30); do
        if curl -fsS "http://127.0.0.1:${PORT}/sante" >/dev/null 2>&1; then OK=1; break; fi
        sleep 1
    done
    if [[ $OK -eq 1 ]]; then
        info "le service repond : $(curl -fsS "http://127.0.0.1:${PORT}/sante")"
    else
        journalctl -u "$SERVICE" -n 30 --no-pager || true
        erreur "le service ne repond pas sur le port ${PORT} (voir le journal ci-dessus)."
    fi
else
    attention "systemd absent (conteneur ?) : service non demarre."
fi

# --- nginx ---------------------------------------------------------------------------

if [[ $NGINX -eq 1 ]]; then
    etape "nginx (${DOMAINE})"
    if ! command -v nginx >/dev/null; then
        if systemctl is-active --quiet apache2 2>/dev/null; then
            attention "Apache est en service et nginx absent : a configurer a la main (proxy vers 127.0.0.1:${PORT}, WebSocket sur /socket.io/)."
            NGINX=0
        elif question "nginx n'est pas installe. L'installer ?" o; then
            DEBIAN_FRONTEND=noninteractive apt-get install -y -qq nginx >/dev/null
        else
            NGINX=0
        fi
    fi
fi
if [[ $NGINX -eq 1 ]]; then
    SITE="/etc/nginx/sites-available/${DOMAINE}"
    if [[ -e "$SITE" ]]; then
        info "garde : $SITE (deja present, pas modifie)."
        grep -q "127.0.0.1:${PORT}" "$SITE" || attention "$SITE ne renvoie pas vers 127.0.0.1:${PORT} : a verifier."
    else
        cat > "$SITE" <<EOF
# La Maleta en linha : ${DOMAINE} -> service maleta-web (127.0.0.1:${PORT}).
# Cree par install.sh ; jamais remplace ensuite (certbot y ajoute le HTTPS).
server {
    listen 80;
    listen [::]:80;
    server_name ${DOMAINE};

    client_max_body_size 64m;
    access_log /var/log/nginx/${DOMAINE}.access.log;
    error_log /var/log/nginx/${DOMAINE}.error.log;

    location /socket.io/ {
        proxy_pass http://127.0.0.1:${PORT};
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_buffering off;
        proxy_read_timeout 3600s;
    }

    location / {
        proxy_pass http://127.0.0.1:${PORT};
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_read_timeout 120s;
    }
}
EOF
        ln -sf "$SITE" "/etc/nginx/sites-enabled/${DOMAINE}"
        info "cree : $SITE"
    fi
    # VPS sans IPv6 : on retire l'ecoute IPv6 de notre bloc seulement.
    if ! nginx -t >/dev/null 2>&1 && nginx -t 2>&1 | grep -q "Address family not supported" \
            && grep -q "Cree par install.sh" "$SITE"; then
        sed -i '/listen \[::\]:80;/d' "$SITE"
    fi
    if nginx -t >/dev/null 2>&1; then
        systemctl reload nginx 2>/dev/null || systemctl start nginx 2>/dev/null || true
        info "nginx recharge."
    else
        nginx -t || true
        attention "configuration nginx invalide : rien n'a ete recharge."
    fi

    # Certificat HTTPS (Let's Encrypt).
    if ! grep -q "listen 443\|listen \[::\]:443" "$SITE" 2>/dev/null; then
        if [[ $INTERACTIF -eq 1 ]] && question "Demander le certificat HTTPS (Let's Encrypt) pour ${DOMAINE} ? (le nom doit deja pointer vers ce serveur)" o; then
            if ! command -v certbot >/dev/null; then
                DEBIAN_FRONTEND=noninteractive apt-get install -y -qq certbot python3-certbot-nginx >/dev/null
            fi
            certbot --nginx -d "$DOMAINE" --redirect || attention "certbot a echoue : relancer plus tard : sudo certbot --nginx -d ${DOMAINE} --redirect"
        else
            attention "pas encore de HTTPS : sudo certbot --nginx -d ${DOMAINE} --redirect"
        fi
    fi
fi

# --- compte de l'administration ------------------------------------------------------

etape "Compte de l'administration (/gestion)"
COMPTES="$(maleta-web compte liste 2>/dev/null || true)"
if [[ -z "$COMPTES" || "$COMPTES" == "(aucun compte)" ]]; then
    if [[ $INTERACTIF -eq 1 ]]; then
        read -r -p "   Identifiant du compte (defaut : admin) : " IDENT || true
        IDENT="${IDENT:-admin}"
        until maleta-web compte ajouter "$IDENT"; do
            question "Recommencer ?" o || break
        done
    else
        attention "aucun compte : sudo maleta-web compte ajouter <identifiant>"
    fi
else
    info "comptes existants : $(echo "$COMPTES" | tr '\n' ' ')"
fi

etape "Termine"
echo "   Site        : https://${DOMAINE}/"
echo "   Gestion     : https://${DOMAINE}/gestion"
echo "   Etat        : maleta-web etat      Journal : maleta-web journal"
echo "   Comptes     : sudo maleta-web compte ajouter|liste|supprimer"
echo "   Mise a jour : sudo maleta-web maj   (ou relancer install.sh d'une archive plus recente)"
