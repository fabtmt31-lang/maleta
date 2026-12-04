"""Son de la borne (v1.7) -- PipeWire, pilote avec pw-dump / wpctl / pw-play.

Tout le son de la borne passe par Chromium (sons des objets, jeux,
emulateur, videos du diaporama). Sans gestionnaire de son, ALSA envoie tout
sur la premiere carte : un casque USB branche reste muet. install.sh
installe PipeWire (pipewire, pipewire-pulse, pipewire-alsa, wireplumber),
qui voit les sorties branchees a chaud ; ce module :

- liste les sorties (haut-parleurs / HDMI / casque USB -- pas de Bluetooth,
  choix de Fabien) et change la sortie par defaut ;
- applique UN volume general (pas de volume par sortie, pas de maximum :
  la borne peut servir en exterieur) et la coupure du son ;
- SoundWatcher : bascule sur le casque quand on le branche, revient a la
  sortie choisie quand on le debranche, et previent la borne.

Reglages (table settings, cle sound_settings) : sortie choisie, bascule
auto, volume, coupure. Le son des videos du diaporama est un reglage du
diaporama (settings_manager, video_sound).
"""

import json
import logging
import math
import os
import shutil
import struct
import subprocess
import threading
import wave

import config

logger = logging.getLogger(__name__)

TIMEOUT = 8
KEY_SOUND = "sound_settings"
SOUND_DEFAULTS = {
    "output": "",          # node.name de la sortie choisie ("" = celle de PipeWire)
    "auto_headset": True,  # « si possible » (choix de Fabien)
    "volume": 70,          # en %
    "muted": False,
}
KIND_LABELS = {"speakers": "Haut-parleurs", "hdmi": "Écran (HDMI)", "usb": "Casque USB"}
KIND_ICONS = {"speakers": "🔈", "hdmi": "🖥", "usb": "🎧"}


class SoundError(RuntimeError):
    """Message affichable tel quel dans l'admin."""


def _env():
    """L'appli tourne en service systeme (utilisateur maleta) : il lui faut le
    dossier d'execution de la session pour joindre PipeWire."""
    env = os.environ.copy()
    if not env.get("XDG_RUNTIME_DIR") and hasattr(os, "getuid"):
        env["XDG_RUNTIME_DIR"] = f"/run/user/{os.getuid()}"
    return env


def _default_runner(args, timeout=TIMEOUT):
    result = subprocess.run(args, capture_output=True, text=True, timeout=timeout, env=_env())
    if result.returncode != 0:
        message = (result.stderr or result.stdout).strip()
        raise SoundError(message or f"{args[0]} a échoué (code {result.returncode}).")
    return result.stdout


RUNNER = _default_runner     # remplace dans les tests
WHICH = shutil.which


def available():
    """PipeWire installe (outils presents) -- jamais sur la demo Windows."""
    return not config.DEMO_MODE and all(WHICH(t) for t in ("pw-dump", "wpctl"))


def _run(args, timeout=TIMEOUT):
    try:
        return RUNNER(args, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise SoundError("Le gestionnaire de son ne répond pas (délai dépassé).") from exc
    except OSError as exc:
        raise SoundError(f"Gestionnaire de son introuvable : {exc}") from exc


# --- Lecture de l'etat ---------------------------------------------------------

def _kind(props):
    name = (props.get("node.name") or "").lower()
    desc = (props.get("node.description") or "").lower()
    if props.get("device.api") == "bluez5" or name.startswith("bluez_"):
        return None                                   # pas de Bluetooth
    if props.get("device.bus") == "usb" or name.startswith("alsa_output.usb-"):
        return "usb"
    if "hdmi" in name or "hdmi" in desc or "displayport" in desc:
        return "hdmi"
    if name.startswith("alsa_output."):
        return "speakers"
    return None                                       # sorties virtuelles, "auto_null"...


def _metadata_default(objects):
    for obj in objects:
        if obj.get("type") != "PipeWire:Interface:Metadata":
            continue
        if (obj.get("props") or {}).get("metadata.name") != "default":
            continue
        for entry in obj.get("metadata") or []:
            if entry.get("key") == "default.audio.sink":
                value = entry.get("value")
                if isinstance(value, str):
                    try:
                        value = json.loads(value)
                    except ValueError:
                        return value
                if isinstance(value, dict):
                    return value.get("name")
    return None


def list_outputs():
    """Sorties utilisables : [{id, name, description, kind, label, icon, default}]."""
    try:
        objects = json.loads(_run(["pw-dump"]) or "[]")
    except ValueError as exc:
        raise SoundError("Réponse illisible du gestionnaire de son.") from exc
    default_name = _metadata_default(objects)
    outputs = []
    for obj in objects:
        if obj.get("type") != "PipeWire:Interface:Node":
            continue
        props = ((obj.get("info") or {}).get("props")) or {}
        if props.get("media.class") != "Audio/Sink":
            continue
        kind = _kind(props)
        if kind is None:
            continue
        outputs.append({
            "id": obj.get("id"),
            "name": props.get("node.name", ""),
            "description": props.get("node.description") or props.get("node.nick") or props.get("node.name", ""),
            "kind": kind,
            "label": KIND_LABELS[kind],
            "icon": KIND_ICONS[kind],
            "default": props.get("node.name") == default_name,
        })
    order = {"speakers": 0, "hdmi": 1, "usb": 2}
    outputs.sort(key=lambda o: (order[o["kind"]], o["description"]))
    return outputs


def current_output(outputs):
    return next((o for o in outputs if o["default"]), None)


def status():
    """Pour l'admin : {available, message, outputs, current}."""
    if config.DEMO_MODE:
        return {"available": False, "outputs": [], "current": None,
                "message": "Sur la démo, le son est géré par l'ordinateur (Windows, Linux)."}
    if not available():
        return {"available": False, "outputs": [], "current": None,
                "message": "Le gestionnaire de son (PipeWire) n'est pas installé : faire la mise à jour "
                           "(Mesa a jorn) ou relancer sudo bash install.sh. En attendant, le son sort "
                           "sur la sortie par défaut."}
    try:
        outputs = list_outputs()
    except SoundError as exc:
        return {"available": False, "outputs": [], "current": None,
                "message": f"Le gestionnaire de son ne répond pas : {exc}"}
    return {"available": True, "outputs": outputs, "current": current_output(outputs), "message": ""}


# --- Actions -------------------------------------------------------------------

def set_default(output):
    _run(["wpctl", "set-default", str(output["id"])])


def apply_volume(settings):
    """Volume general et coupure sur la sortie par defaut."""
    volume = max(0, min(100, int(settings["volume"])))
    _run(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{volume / 100:.2f}"])
    _run(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "1" if settings["muted"] else "0"])


def select(output, settings):
    set_default(output)
    apply_volume(settings)


def test_sound_path():
    """Petit carillon (deux notes) genere une fois dans le dossier de donnees."""
    path = os.path.join(config.DATA_DIR, "son-de-test.wav")
    if os.path.exists(path):
        return path
    rate, frames = 44100, bytearray()
    for freq, length in ((660, 0.22), (880, 0.42)):
        count = int(rate * length)
        for i in range(count):
            envelope = min(1.0, i / 400) * (1 - i / count) ** 1.5
            sample = int(18000 * envelope * math.sin(2 * math.pi * freq * i / rate))
            frames += struct.pack("<hh", sample, sample)
    with wave.open(path, "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(bytes(frames))
    return path


def play_test(output=None):
    args = ["pw-play"]
    if output is not None:
        args += ["--target", output["name"]]
    args.append(test_sound_path())
    _run(args, timeout=10)


# --- Reglages ------------------------------------------------------------------

def get_settings():
    from managers import settings_manager

    stored = settings_manager._load_json_setting(KEY_SOUND)
    s = dict(SOUND_DEFAULTS)
    if isinstance(stored.get("output"), str):
        s["output"] = stored["output"]
    for key in ("auto_headset", "muted"):
        if key in stored:
            s[key] = bool(stored[key])
    try:
        s["volume"] = max(0, min(100, int(stored.get("volume", s["volume"]))))
    except (TypeError, ValueError):
        pass
    return s


def set_settings(values):
    from managers import settings_manager

    s = get_settings()
    s.update({k: v for k, v in values.items() if k in SOUND_DEFAULTS})
    settings_manager._set(KEY_SOUND, json.dumps(s))
    return get_settings()


# --- Branchement / debranchement du casque -------------------------------------

def decide(previous, previous_default, outputs, settings):
    """Que faire apres un changement de sorties ? -> (sortie a activer, message)
    ou (None, None). previous = noms des sorties au tour precedent,
    previous_default = la sortie qui jouait alors."""
    names = {o["name"] for o in outputs}
    if settings["auto_headset"]:
        headset = next((o for o in outputs if o["name"] not in previous and o["kind"] == "usb"), None)
        if headset:
            return headset, "🎧 Casc brancat : lo son passa al casc"
    if previous_default and previous_default in previous - names:
        # La sortie qui jouait a ete debranchee : retour a la sortie choisie.
        target = next((o for o in outputs if o["name"] == settings["output"]), None) \
            or next((o for o in outputs if o["kind"] != "usb"), None) or (outputs[0] if outputs else None)
        if target:
            if not previous_default.startswith("alsa_output.usb-"):
                return target, None
            return target, f"{target['icon']} Casc desbrancat : lo son torna sus « {target['label']} »"
    return None, None


def initial_target(outputs, settings):
    """Au demarrage : le casque s'il est branche (bascule auto), sinon la
    sortie choisie si elle est la."""
    if settings["auto_headset"]:
        headset = next((o for o in outputs if o["kind"] == "usb"), None)
        if headset:
            return headset
    return next((o for o in outputs if o["name"] == settings["output"]), None)


class SoundWatcher:
    """Regarde les sorties toutes les 3 s (borne seulement, PipeWire present)."""

    INTERVAL = 3

    def __init__(self, app, socketio):
        self.app, self.socketio = app, socketio
        self._stop = threading.Event()
        self.previous = None
        self.previous_default = None

    def start(self):
        if not available():
            return False
        threading.Thread(target=self._loop, name="maleta-son", daemon=True).start()
        return True

    def stop(self):
        self._stop.set()

    def tick(self):
        with self.app.app_context():
            settings = get_settings()
        outputs = list_outputs()
        names = {o["name"] for o in outputs}
        current = current_output(outputs)
        if self.previous is None:
            target, message = initial_target(outputs, settings), None
            if target is None and outputs:
                apply_volume(settings)
        elif names != self.previous:
            target, message = decide(self.previous, self.previous_default, outputs, settings)
        else:
            target, message = None, None
        self.previous = names
        self.previous_default = target["name"] if target else (current["name"] if current else None)
        if target is not None:
            select(target, settings)
            if message:
                self.socketio.emit("sound_notice", {"text": message}, namespace="/kiosk")
        return target, message

    def _loop(self):
        while not self._stop.is_set():
            try:
                self.tick()
            except Exception as exc:  # noqa: BLE001 -- ne jamais tuer le fil
                logger.warning("Son : %s", exc)
            self._stop.wait(self.INTERVAL)
