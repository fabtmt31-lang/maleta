"""v1.92 : eteindre / redemarrer la maleta depuis l'admin.

Sur la borne (Debian), l'utilisateur de l'appli a le droit d'eteindre et de
redemarrer l'ordinateur sans mot de passe : regle polkit posee par
install.sh (rejoue a chaque mise a jour). En demo (PC de l'utilisateur) et
en mode developpement, rien n'est eteint.
"""

import logging
import shutil
import subprocess
import threading

import config

logger = logging.getLogger(__name__)
DELAY_SECONDS = 3  # laisse le temps a la page « La maleta s'eteint » d'arriver


def available():
    """None si possible, sinon la raison (texte pour l'admin)."""
    if config.DEMO_MODE:
        return "version de démonstration : on ne va pas éteindre ton ordinateur !"
    if getattr(config, "HARDWARE_MODE", "dev") != "pc":
        return "mode développement : rien n'est éteint"
    if not shutil.which("systemctl"):
        return "commande systemctl introuvable"
    return None


def request(action, on_before=None, run=subprocess.run, delay=DELAY_SECONDS):
    """action : "poweroff" ou "reboot". Lance la commande apres un court
    delai. Renvoie None, ou la raison si ce n'est pas possible."""
    if action not in ("poweroff", "reboot"):
        return "action inconnue"
    reason = available()
    if reason:
        return reason

    def go():
        try:
            if on_before:
                on_before()
        except Exception:
            logger.exception("Avant l'arret")
        try:
            result = run(["systemctl", action, "--no-wall"], capture_output=True, text=True, timeout=30)
            if result.returncode != 0:
                logger.error("systemctl %s refuse : %s", action, (result.stderr or result.stdout).strip())
        except Exception:  # jamais d'exception perdue dans le minuteur
            logger.exception("systemctl %s", action)

    logger.info("Demande depuis l'admin : %s", action)
    threading.Timer(delay, go).start()
    return None
