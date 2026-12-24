"""Version web de la Maleta Occitana : tout ce qui n'existe qu'en ligne.

Appele par app.create_app() quand MALETA_WEB=1 (jamais sur la borne) :
- make_router()  : avant les blueprints -- base (colonnes et tables propres
                   au site), touches fixes, parties par visiteur ;
- register()     : apres -- page d'accueil du site (le jeu dans un cadre
                   16/9), pages « Qu'es aquò ? » et mentions legales, routes
                   retirees, connexion de l'admin par identifiant, CSRF,
                   limites, en-tetes de securite, websocket par partie.
Detail : docs/cahier-des-charges-web.md.
"""

import datetime
import hmac
import html
import logging
import os
import re
import secrets
import threading
import time

from flask import (Blueprint, abort, current_app, flash, g, jsonify, redirect, render_template, request,
                   send_from_directory, session, url_for)
from flask_socketio import emit, join_room
from markupsafe import Markup

import config
from db.database import get_db
from maleta_web import accounts, maj
from maleta_web.parties import COOKIE, PartiesFull, PartyRouter

logger = logging.getLogger(__name__)

WEB_VERSION = "0.3.2"  # archive maleta-web-v<WEB_VERSION>.tar.gz
HERE = os.path.dirname(os.path.abspath(__file__))

bp = Blueprint("maleta_web", __name__, static_folder="static", static_url_path="/web-static",
               template_folder="templates")

# Touches fixes (§4 du cahier des charges) : celles de la demo, + Espace.
WEB_KEY_MAP = {
    "ArrowLeft": ["left"], "ArrowRight": ["right"], "ArrowUp": ["up"], "ArrowDown": ["down"],
    "Enter": ["select"], " ": ["select"], "Escape": ["back"],
    "1": ["vertadier_yes", "quiz_a"], "2": ["vertadier_no", "quiz_b"], "3": ["quiz_c"],
    "s": ["duel_p1_a"], "d": ["duel_p1_b"], "k": ["duel_p2_a"], "l": ["duel_p2_b"],
}

# Routes du jeu qui n'existent pas en ligne (NFC, diaporama, jeux externes).
BLOCKED_PREFIXES = ("/dev/panel", "/dev/simulate_tag", "/demo/objects", "/demo/place", "/diaporama",
                    "/externe", "/jocs", "/media/library")
# Pages de l'admin retirees en ligne (§6) : point d'acces -> 404.
BLOCKED_ADMIN = {
    "admin.media_list", "admin.media_new", "admin.media_bulk", "admin.media_edit", "admin.media_delete",
    "admin.media_toggle_active", "admin.media_move", "admin.media_bulk_actions",
    "admin.config_maneta", "admin.config_diaporama", "admin.config_diaporama_posters",
    "admin.config_diaporama_preview", "admin.config_password", "admin.config_action_labels",
    "admin.config_son", "admin.config_son_output", "admin.config_son_settings", "admin.config_son_test",
    "admin.power_page",
}
BLOCKED_ADMIN_PREFIXES = ("admin.wifi", "admin.update_", "admin.jocs", "admin.events", "admin.config_gamepad",
                          "admin.config_keyboard", "admin.gamepad_", "admin.keyboard_", "admin.object_pair",
                          "admin.object_unpair", "admin.pair_", "admin.unpair_", "admin.power")

# Pages du site, modifiables dans l'admin (Pages du site).
PAGES = {
    "qu_es_aquo": {"title": "Qu'es aquò ?", "path": "/qu-es-aquo", "file": "qu-es-aquo.txt"},
    "mentions": {"title": "Mentions légales", "path": "/mentions-legales", "file": "mentions-legales.txt"},
}

KIOSK_POST_RATE = 20      # actions par seconde et par visiteur (rafale : x2)
LOGIN_MAX_FAILURES = 5    # puis pause croissante


# --- avant les blueprints ------------------------------------------------------------

def make_router(app, socketio):
    with app.app_context():
        _migrate()
        from managers import settings_manager
        settings_manager.set_gamepad_key_map(WEB_KEY_MAP)
        purge_records()
    _disable_events()
    _add_admin_routes()
    max_parties = int(os.environ.get("MALETA_WEB_MAX_PARTIES", "200"))
    idle = int(os.environ.get("MALETA_WEB_PARTY_IDLE", "900"))
    return PartyRouter(app, socketio, max_parties=max_parties, idle_seconds=idle)


def _migrate():
    db = get_db()
    cols = {r["name"] for r in db.execute("PRAGMA table_info(escota_items)").fetchall()}
    if "publish_online" not in cols:
        db.execute("ALTER TABLE escota_items ADD COLUMN publish_online INTEGER NOT NULL DEFAULT 0")
    accounts.create_table(db)
    db.commit()


def _disable_events():
    """Pas d'evenements en ligne (decision du 15/12/2026)."""
    from managers import event_manager
    event_manager.active = lambda *args, **kwargs: None


def purge_records(days=7):
    """Recòrds : 7 jours glissants (aujourd'hui + les 6 jours d'avant)."""
    limit = (datetime.date.today() - datetime.timedelta(days=days - 1)).isoformat()
    db = get_db()
    removed = db.execute("DELETE FROM scores WHERE day < ?", (limit,)).rowcount
    db.commit()
    return removed


def _add_admin_routes():
    from blueprints.admin import admin_bp, login_required

    @login_required
    def web_pages():
        if request.method == "POST":
            for key in PAGES:
                text = request.form.get(key)
                if text is not None:
                    save_page(key, text)
            flash("Pages enregistrées.")
            return redirect(url_for("admin.web_pages"))
        return render_template("web/pages_admin.html", pages={k: dict(v, text=load_page(k)) for k, v in PAGES.items()})

    @login_required
    def web_maj():
        if request.method == "POST":
            quoi = request.form.get("quoi")
            if not maj.disponible():
                flash("Mise à jour possible seulement sur le serveur installé avec install.sh.")
            elif quoi in maj.DEMANDES:
                maj.demander(quoi)
                flash("Vérification demandée." if quoi == "verifier" else
                      "Mise à jour demandée : le site redémarre tout seul à la fin (une à deux minutes).")
            return redirect(url_for("admin.web_maj"))
        return render_template("web/maj.html", version=WEB_VERSION, disponible=maj.disponible(),
                               etat=maj.etat(), journal=maj.journal())

    @login_required
    def web_maj_etat():
        return jsonify(dict(maj.etat(), version=WEB_VERSION, journal=maj.journal()))

    if not getattr(admin_bp, "_maleta_web_pages", False):
        admin_bp.add_url_rule("/pages", "web_pages", web_pages, methods=["GET", "POST"])
        admin_bp.add_url_rule("/mise-a-jour", "web_maj", web_maj, methods=["GET", "POST"])
        admin_bp.add_url_rule("/mise-a-jour/etat", "web_maj_etat", web_maj_etat)
        admin_bp._maleta_web_pages = True


# --- pages du site -----------------------------------------------------------------

def _pages_dir():
    return os.path.join(config.DATA_DIR, "pages")


def load_page(key):
    path = os.path.join(_pages_dir(), PAGES[key]["file"])
    if not os.path.exists(path):
        path = os.path.join(HERE, "pages", PAGES[key]["file"])
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def save_page(key, text):
    os.makedirs(_pages_dir(), exist_ok=True)
    with open(os.path.join(_pages_dir(), PAGES[key]["file"]), "w", encoding="utf-8") as f:
        f.write(text.replace("\r\n", "\n"))


_URL_RE = re.compile(r"(https?://[^\s<]+)")


def render_page_text(text):
    """Texte simple -> HTML : « ## » titre, ligne vide = paragraphe, **gras**,
    « - » liste, adresses web en liens. Tout le reste est echappe."""
    out, items = [], []

    def inline(line):
        line = html.escape(line)
        line = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", line)
        return _URL_RE.sub(r'<a href="\1" rel="noopener" target="_blank">\1</a>', line)

    def flush():
        if items:
            out.append("<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>")
            items.clear()

    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [l for l in block.split("\n") if l.strip()]
        para = []
        for line in lines:
            if line.startswith("## "):
                flush()
                out.append(f"<h2>{inline(line[3:])}</h2>")
            elif line.lstrip().startswith("- "):
                items.append(inline(line.lstrip()[2:]))
            else:
                flush()
                para.append(inline(line))
        flush()
        if para:
            out.append("<p>" + "<br>".join(para) + "</p>")
    return Markup("\n".join(out))


# --- CSRF ----------------------------------------------------------------------------

def csrf_token():
    token = session.get("csrf_token")
    if not token:
        token = session["csrf_token"] = secrets.token_urlsafe(32)
    return token


def _check_csrf():
    expected = session.get("csrf_token")
    sent = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
    if not expected or not sent or not hmac.compare_digest(expected, sent):
        abort(400, "Jeton de sécurité manquant ou périmé : recharger la page.")


# --- limites -------------------------------------------------------------------------

class RateLimiter:
    """Seau a jetons par cle (visiteur), en memoire."""

    def __init__(self, rate, burst):
        self.rate, self.burst = rate, burst
        self._buckets = {}
        self._lock = threading.Lock()

    def allow(self, key, now=None):
        now = time.monotonic() if now is None else now
        with self._lock:
            tokens, last = self._buckets.get(key, (self.burst, now))
            tokens = min(self.burst, tokens + (now - last) * self.rate)
            if len(self._buckets) > 20000:
                self._buckets.clear()
            if tokens < 1:
                self._buckets[key] = (tokens, now)
                return False
            self._buckets[key] = (tokens - 1, now)
            return True


class LoginGuard:
    """Pause croissante apres LOGIN_MAX_FAILURES echecs, par adresse et par identifiant."""

    def __init__(self):
        self._fails = {}
        self._lock = threading.Lock()

    def wait_seconds(self, keys, now=None):
        now = time.time() if now is None else now
        with self._lock:
            return max((max(0, until - now) for count, until in (self._fails.get(k, (0, 0)) for k in keys)), default=0)

    def failed(self, keys, now=None):
        now = time.time() if now is None else now
        with self._lock:
            for k in keys:
                count, _ = self._fails.get(k, (0, 0))
                count += 1
                pause = 0 if count < LOGIN_MAX_FAILURES else min(3600, 30 * 2 ** (count - LOGIN_MAX_FAILURES))
                self._fails[k] = (count, now + pause)

    def succeeded(self, keys):
        with self._lock:
            for k in keys:
                self._fails.pop(k, None)


def client_ip():
    # Derriere nginx (127.0.0.1) : adresse transmise par X-Real-IP.
    if request.remote_addr in ("127.0.0.1", "::1"):
        return request.headers.get("X-Real-IP") or request.remote_addr
    return request.remote_addr or "?"


# --- apres les blueprints ------------------------------------------------------------

def register(app, socketio, router):
    app.config.update(
        MAX_CONTENT_LENGTH=int(os.environ.get("MALETA_WEB_MAX_UPLOAD_MB", "60")) * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("MALETA_COOKIE_SECURE", "1") == "1",
        SESSION_COOKIE_NAME="maleta_gestion",
    )
    app.register_blueprint(bp)
    kiosk_limiter = RateLimiter(KIOSK_POST_RATE, KIOSK_POST_RATE * 2)
    login_guard = LoginGuard()
    app.extensions["maleta_web"] = {"version": WEB_VERSION, "login_guard": login_guard}

    @app.context_processor
    def inject_web():
        maj_dispo = bool(session.get("admin_logged_in")) and maj.etat().get("etat") == "disponible"
        return {"web_mode": True, "csrf_token": csrf_token, "web_version": WEB_VERSION, "maj_dispo": maj_dispo}

    # Le site : « / » = le jeu dans son cadre ; le jeu lui-meme sur /jeu.
    kiosk_index = app.view_functions["kiosk.index"]

    def jeu():
        try:
            return kiosk_index()
        except PartiesFull:
            return render_template("web/full.html"), 503

    app.add_url_rule("/jeu", "maleta_web.jeu", jeu)
    app.view_functions["kiosk.index"] = lambda: render_template("web/shell.html")

    # Escota : seuls les fichiers « Publicar en linha ».
    media_escota = app.view_functions["media_escota"]

    def media_escota_web(filename):
        row = get_db().execute("SELECT 1 FROM escota_items WHERE filename = ? AND active = 1 AND publish_online = 1",
                               (filename,)).fetchone()
        if row is None:
            abort(404)
        return media_escota(filename)

    app.view_functions["media_escota"] = media_escota_web

    # Connexion a l'admin par identifiant + mot de passe.
    app.view_functions["admin.login"] = lambda: login_view(login_guard)

    @app.before_request
    def web_before():
        path = request.path
        if path.startswith(BLOCKED_PREFIXES) or (path == "/admin" or path.startswith("/admin/")) and \
                config.ADMIN_URL_PREFIX != "/admin":
            abort(404)
        endpoint = request.endpoint or ""
        if endpoint in BLOCKED_ADMIN or endpoint.startswith(BLOCKED_ADMIN_PREFIXES):
            abort(404)
        if request.method == "POST":
            if request.blueprint == "admin":
                _check_csrf()
            elif request.blueprint == "kiosk":
                key = request.cookies.get(COOKIE) or client_ip()
                if not kiosk_limiter.allow(key):
                    return jsonify({"ok": False, "error": "trop de requêtes"}), 429

    @app.after_request
    def web_after(response):
        pid = getattr(g, "maleta_party_id", None)
        if pid and request.cookies.get(COOKIE) != pid:
            response.set_cookie(COOKIE, pid, httponly=True, samesite="Lax",
                                secure=app.config["SESSION_COOKIE_SECURE"])
        h = response.headers
        h.setdefault("X-Content-Type-Options", "nosniff")
        h.setdefault("Referrer-Policy", "same-origin")
        h.setdefault("X-Frame-Options", "SAMEORIGIN")
        if request.path.startswith("/media/"):
            # Fichiers envoyes depuis l'admin (un SVG peut contenir du script).
            h["Content-Security-Policy"] = "sandbox; default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'"
        else:
            h.setdefault("Content-Security-Policy",
                         "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
                         "img-src 'self' data: blob:; media-src 'self' blob:; connect-src 'self' ws: wss:; "
                         "frame-ancestors 'self'; object-src 'none'; base-uri 'self'; form-action 'self'")
        return response

    @app.errorhandler(PartiesFull)
    def full(_error):
        if request.path.startswith("/jeu"):
            return render_template("web/full.html"), 503
        return jsonify({"ok": False, "error": "complet"}), 503

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("web/page.html", title="Pagina introbabla",
                               body=Markup("<p>Cette page n'existe pas.</p><p><a href=\"/\">Revenir au jeu</a></p>")), 404

    # Websocket : chaque navigateur rejoint la room de sa partie.
    @socketio.on("connect", namespace="/kiosk")
    def kiosk_connect(auth=None):
        try:
            party = router.get(create=True)
        except PartiesFull:
            emit("parties_full", {})
            return
        join_room(party.party_id)
        emit("state_changed", party.get_state_payload())
        if request.cookies.get(COOKIE) != party.party_id:
            # Partie fermee entre-temps (inactivite) : le navigateur recharge
            # la page pour recevoir le cookie de sa nouvelle partie.
            emit("party_renewed", {})

    @socketio.on("menu_layout", namespace="/kiosk")
    def kiosk_menu_layout(data):
        party = router.get(create=False)
        if party is not None:
            party.set_menu_columns((data or {}).get("columns"))

    @socketio.on("ping_partida", namespace="/kiosk")
    def kiosk_ping(_data=None):
        router.get(create=False)  # garde la partie en vie (lecture d'une video...)

    # Pages publiques.
    for key, page in PAGES.items():
        def view(key=key):
            return render_template("web/page.html", title=PAGES[key]["title"], body=render_page_text(load_page(key)))
        app.add_url_rule(page["path"], f"maleta_web.page_{key}", view)

    @app.route("/robots.txt")
    def robots():
        body = f"User-agent: *\nDisallow: {config.ADMIN_URL_PREFIX}/\nDisallow: /jeu\n"
        return body, 200, {"Content-Type": "text/plain; charset=utf-8"}

    @app.route("/manifest.webmanifest")
    def manifest():
        """Appli installable (« Ajouter a l'ecran d'accueil ») : s'ouvre sans barres."""
        icon = lambda name, size, purpose="any": {  # noqa: E731
            "src": url_for("maleta_web.static", filename="icones/" + name), "sizes": f"{size}x{size}",
            "type": "image/png", "purpose": purpose}
        data = {
            "name": "La Maleta Occitana", "short_name": "La Maleta", "lang": "oc",
            "description": "Des jeux pour découvrir l'occitan, en famille ou en classe.",
            "start_url": "/?app=1", "scope": "/", "id": "/",
            "display": "fullscreen", "display_override": ["fullscreen", "standalone"], "orientation": "any",
            "background_color": "#F5C518", "theme_color": "#1C1210",
            "icons": [icon("icone-192.png", 192), icon("icone-512.png", 512),
                      icon("icone-masquable-512.png", 512, "maskable")],
        }
        response = jsonify(data)
        response.headers["Content-Type"] = "application/manifest+json"
        response.headers["Cache-Control"] = "public, max-age=3600"
        return response

    @app.route("/sw.js")
    def service_worker():
        """Le minimum pour etre installable : aucune mise en cache (toujours en ligne)."""
        body = ("// La Maleta en linha : pas de cache hors ligne, le jeu a besoin du serveur.\n"
                "self.addEventListener('install', () => self.skipWaiting());\n"
                "self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()));\n")
        return body, 200, {"Content-Type": "text/javascript; charset=utf-8", "Cache-Control": "no-cache",
                           "Service-Worker-Allowed": "/"}

    @app.route("/sante")
    def health():
        return jsonify({"ok": True, "version": WEB_VERSION, "parties": router.count()})

    def records_loop():
        while True:
            time.sleep(3600)
            try:
                with app.app_context():
                    purge_records()
            except Exception:
                logger.exception("Purge des recòrds impossible")

    threading.Thread(target=records_loop, name="maleta-web-records", daemon=True).start()
    logger.info("Version web %s : admin sur %s", WEB_VERSION, config.ADMIN_URL_PREFIX)


# --- connexion de l'admin ------------------------------------------------------------

def login_view(guard):
    if request.method == "POST":
        _check_csrf()
        username = (request.form.get("username") or "").strip().lower()
        password = request.form.get("password") or ""
        keys = ["ip:" + client_ip(), "user:" + username]
        wait = guard.wait_seconds(keys)
        if wait > 0:
            flash(f"Trop d'essais : réessaie dans {int(wait) + 1} s.")
        elif accounts.check(username, password):
            guard.succeeded(keys)
            session.clear()
            session["admin_logged_in"] = True
            session["admin_last_seen"] = time.time()
            session["admin_user"] = username
            return redirect(url_for("admin.dashboard"))
        else:
            guard.failed(keys)
            logger.warning("Connexion admin refusee (%s, %s)", username or "?", client_ip())
            flash("Identifiant ou mot de passe incorrect.")
    return render_template("web/login.html", has_accounts=accounts.count() > 0)
