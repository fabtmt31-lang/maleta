"""Version web : une partie par visiteur.

Sur la borne, un seul GameController pilote l'unique ecran, et chaque
changement est envoye a tous les navigateurs ouverts. En ligne, chaque
visiteur a sa partie (WebGameController), reconnue par un cookie, et l'ecran
n'est envoye qu'a lui (une « room » Socket.IO par partie).

PartyRouter prend la place du GameController dans
app.extensions["game_controller"] : les routes du jeu (blueprints/kiosk.py)
l'utilisent sans changement, il les renvoie vers la partie du visiteur. Les
appels de l'admin (reload_settings...) s'appliquent a toutes les parties.
"""

import logging
import re
import secrets
import threading
import time

from flask import g, has_request_context, request

import config
from managers import game_controller as gc_module
from managers.game_controller import GameController

logger = logging.getLogger(__name__)

COOKIE = "maleta_partida"
_ID_RE = re.compile(r"^[A-Za-z0-9_-]{20,64}$")

# Jeux et icones absents en ligne (docs/cahier-des-charges-web.md, §2).
HIDDEN_GAMES = {"troba_objecte"}
ALLOWED_EXTRAS = {"records"}
GOLUT_GOOD_PER_SECOND = 1.3  # ~0,7 bon objet par seconde en moyenne, 1,2 au plus rapide


class PartiesFull(Exception):
    """Plafond de parties simultanees atteint."""


class RoomSocket:
    """socketio limite a la room d'une partie : tout emit ne va qu'au visiteur."""

    def __init__(self, socketio, room):
        self._socketio = socketio
        self.room = room

    def emit(self, event, data=None, namespace=None, **kwargs):
        for key in ("to", "room", "broadcast", "include_self", "skip_sid"):
            kwargs.pop(key, None)
        self._socketio.emit(event, data, namespace=namespace, to=self.room, **kwargs)


class WebGameController(GameController):
    """Le GameController de la borne, sans materiel ni veille ni evenements."""

    def __init__(self, socketio, app, party_id, stats=None):
        self.party_id = party_id
        self.last_seen = time.monotonic()
        self.closed = False
        self._golut_started = None
        self._golut_no_record = False
        self._last_record_saved = 0.0
        self.stats = stats
        super().__init__(RoomSocket(socketio, party_id), app)

    # --- retire en ligne ----------------------------------------------------
    def _start_event_watch(self):
        pass

    def _arm_veille_timer(self):
        pass

    def _arcade_tiles(self, arcade):
        return []

    def go_to_veille(self, idle_seconds=0):
        self.go_to_menu()

    def open_diaporama(self):
        self.go_to_menu()

    def on_tag_scanned(self, uid):
        return None

    def start_troba(self):
        self.go_to_menu()

    def current_theme(self, base_theme):
        return base_theme

    def reload_settings(self, broadcast=True):
        super().reload_settings(broadcast=False)
        with self._lock:
            self.event = None
            self._event_signature = None
            self.menu_activities = [a for a in self.menu_activities
                                    if a["id"] not in HIDDEN_GAMES and a.get("kind") not in ("rom", "aprene")]
            self.menu_extras = [e for e in self.menu_extras if e in ALLOWED_EXTRAS]
            self.menu_index = min(self.menu_index, max(0, len(self.menu_activities) + len(self.menu_extras) - 1))
        if broadcast and self.state == gc_module.STATE_MENU:
            self._broadcast_state()

    # --- recòrds : anti-triche simple ---------------------------------------
    def start_golut(self):
        self._golut_started = time.monotonic()
        super().start_golut()

    def golut_finished(self, game_id, result):
        """Le score de Calandreta golut vient du navigateur : une partie finie
        bien avant sa duree, ou un score impossible, n'entre pas aux recòrds."""
        golut = self.golut or {}
        elapsed = time.monotonic() - (self._golut_started or time.monotonic())
        duration = int(golut.get("duration") or 0)
        def num(key):
            try:
                return int((result or {}).get(key) or 0)
            except (TypeError, ValueError):
                return 0
        score, good = num("score"), num("good")
        too_fast = duration and elapsed < duration * 0.8
        # Les series rapportent gros : le score se juge d'apres le nombre de bons
        # objets, lui-meme limite par ce qui peut tomber (GOLUT dans kiosk-jocs-v19.js).
        too_high = (good > GOLUT_GOOD_PER_SECOND * duration
                    or score > gc_module.golut_max_score(good, len(golut.get("rounds") or [])))
        self._golut_no_record = bool(too_fast or too_high)
        if self._golut_no_record:
            logger.warning("Golut : score %s refuse aux recòrds (partie de %.0f s sur %s s)", score, elapsed, duration)
        try:
            return super().golut_finished(game_id, result)
        finally:
            self._golut_no_record = False

    def _prepare_record(self, board, score, total_ms, score_text, player=None):
        if self._golut_no_record:
            with self._lock:
                self.pending_record = None
            return
        super()._prepare_record(board, score, total_ms, score_text, player)

    def _save_initials(self):
        # Au plus un recòrd toutes les 10 secondes par visiteur.
        now = time.monotonic()
        if now - self._last_record_saved < 10:
            with self._lock:
                self.initials = None
            self.go_to_menu()
            return
        self._last_record_saved = now
        super()._save_initials()

    # --- fin de partie ------------------------------------------------------
    def close(self):
        self.closed = True
        self._cancel_all_timers()
        stats = self.stats
        if stats is not None:
            idle = int(time.monotonic() - self.last_seen)
            stats.observe({"state": gc_module.STATE_VEILLE, "idle_seconds": idle})


def _party_recorder(shared):
    """Enregistreur de statistiques d'une partie (sans la reprise de demarrage,
    faite une seule fois par l'enregistreur commun), meme verrou que lui."""
    from managers.stats_manager import StatsRecorder
    rec = StatsRecorder.__new__(StatsRecorder)
    rec.app = shared.app
    rec._lock = shared._lock
    rec.visit_id = None
    rec.session = None
    return rec


class PartyRouter:
    """Remplace le GameController unique : renvoie vers la partie du visiteur."""

    def __init__(self, app, socketio, max_parties=200, idle_seconds=900):
        from managers.stats_manager import StatsRecorder
        self._app = app
        self._socketio = socketio
        self.max_parties = max_parties
        self.idle_seconds = idle_seconds
        self._parties = {}
        self._lock = threading.Lock()
        self.stats = StatsRecorder(app)  # reprise + purge au demarrage, verrou commun
        # Partie « modele » jamais affichee : sert a l'admin (_memoria_themes...).
        self._reference = WebGameController(socketio, app, "__modele__", None)
        threading.Thread(target=self._cleanup_loop, name="maleta-web-parties", daemon=True).start()

    # --- parties ------------------------------------------------------------
    def party_id_from_request(self):
        if not has_request_context():
            return None
        pid = getattr(g, "maleta_party_id", None) or request.cookies.get(COOKIE)
        return pid if pid and _ID_RE.match(pid) else None

    def get(self, create=True):
        pid = self.party_id_from_request()
        with self._lock:
            party = self._parties.get(pid) if pid else None
            if party is None:
                if not create:
                    return None
                if len(self._parties) >= self.max_parties:
                    raise PartiesFull()
                pid = secrets.token_urlsafe(24)
                party = WebGameController(self._socketio, self._app, pid, _party_recorder(self.stats))
                self._parties[pid] = party
                logger.info("Nouvelle partie (%d en cours)", len(self._parties))
            party.last_seen = time.monotonic()
        if has_request_context():
            g.maleta_party_id = pid
        return party

    def count(self):
        with self._lock:
            return len(self._parties)

    def _cleanup_loop(self):
        while True:
            time.sleep(30)
            try:
                self.cleanup()
            except Exception:
                logger.exception("Nettoyage des parties impossible")

    def cleanup(self, now=None):
        now = time.monotonic() if now is None else now
        with self._lock:
            old = [pid for pid, p in self._parties.items() if now - p.last_seen > self.idle_seconds]
            closed = [self._parties.pop(pid) for pid in old]
        for party in closed:
            try:
                party.close()
            except Exception:
                logger.exception("Fermeture d'une partie impossible")
        if closed:
            logger.info("%d partie(s) fermee(s) apres inactivite", len(closed))
        return len(closed)

    # --- appels de l'admin : toutes les parties -----------------------------
    def _all(self):
        with self._lock:
            return list(self._parties.values())

    def reload_settings(self, broadcast=True):
        self._reference.reload_settings(broadcast=False)
        for party in self._all():
            party.reload_settings(broadcast)

    def refresh_event(self):
        return None

    def go_to_veille(self, *args, **kwargs):
        return None

    def stop_external(self, *args, **kwargs):
        return None

    def external_status(self):
        return None

    def current_theme(self, base_theme):
        return base_theme

    def _memoria_themes(self, apply_event=True):
        return self._reference._memoria_themes(apply_event=apply_event)

    @property
    def menu_activities(self):
        return self._reference.menu_activities

    # --- tout le reste : la partie du visiteur ------------------------------
    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return getattr(self.get(), name)
