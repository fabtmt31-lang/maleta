"""Ecran du kiosque (ce qui s'affiche en plein ecran sur la borne) + routes
de test pour developper sans lecteur NFC ni manette branches."""

from flask import Blueprint, render_template, jsonify, current_app, abort, redirect, request, url_for

import config
from managers import object_manager, settings_manager
from managers.tag_reader import SimulatedTagReader

kiosk_bp = Blueprint("kiosk", __name__)


@kiosk_bp.route("/")
def index():
    game_controller = current_app.extensions["game_controller"]
    # v0.2 : logo/croix personnalises (admin > Configuration). v1.1 : le
    # theme de couleur est remplace par un modele d'interface complet
    # (Senhal/Mercat/Nuèch, voir settings_manager.TEMPLATES).
    # Lu a chaque chargement de page (pas via websocket) : un changement fait
    # depuis l'admin necessite de recharger l'ecran du kiosque (F5, ou
    # redemarrer le service) pour etre applique -- suffisant pour un reglage
    # qu'on ne change pas en cours d'evenement, pas besoin de plus complexe.
    branding = settings_manager.get_branding()
    return render_template(
        "kiosk.html",
        initial_state=game_controller.get_state_payload(),
        branding=branding,
        # v1.92 : un evenement en cours peut choisir un autre theme
        template=game_controller.current_theme(branding["theme"]),
        # v1.1 : nombre de colonnes de la grille Memòria (doit correspondre a
        # la navigation haut/bas cote serveur, voir config.py).
        memoria_grid_columns=config.MEMORIA_GRID_COLUMNS,
        # v0.8 : mapping clavier (Configuration > Manette/Clavier) -- envoye
        # au chargement de page, meme principe que initial_state, pour que
        # kiosk.js sache quelles touches declenchent quelles actions (voir
        # window.MALETA_KEY_MAP dans kiosk.html).
        key_map=settings_manager.get_gamepad_key_map(),
        # v0.10 (demande par Fabien) : libelle COURT du vrai controle assigne
        # a chaque action (ex. "3", "▲", "A2+", "E", ou une combinaison "3 / E"
        # si manette ET clavier sont assignes) -- rendu ici, une seule fois au
        # chargement de page (meme principe que key_map ci-dessus : un
        # changement de mapping depuis l'admin necessite un rechargement pour
        # etre pris en compte). Remplace les lettres A/B/X/Y codees en dur qui
        # ne correspondaient plus forcement a rien une fois le mapping
        # personnalise -- voir templates/kiosk.html.
        action_labels=settings_manager.build_kiosk_action_labels(),
        # v0.10 (demande par Fabien) : quelques textes visiteur (ecran
        # d'accueil + menu) rendus editables depuis Configuration, pour
        # qu'une ecole puisse adapter le message a son contexte -- meme
        # principe de rendu qu'au-dessus (lu une fois au chargement de page).
        texts=settings_manager.get_kiosk_texts(),
        demo_mode=config.DEMO_MODE,
    )


@kiosk_bp.route("/dev/panel")
def dev_panel():
    """Page de test, utile uniquement en mode dev (pas de lecteur NFC / manette
    branches) : liste les objets et permet de simuler la pose de leur tag."""
    objects = object_manager.list_objects()
    objects_with_tags = []
    for obj in objects:
        tags = object_manager.list_tags_for_object(obj["id"])
        objects_with_tags.append({"object": obj, "tags": tags})
    return render_template("dev_panel.html", objects_with_tags=objects_with_tags)


@kiosk_bp.route("/dev/simulate_tag/<uid>", methods=["POST"])
def dev_simulate_tag(uid):
    tag_reader = current_app.extensions["tag_reader"]
    if not isinstance(tag_reader, SimulatedTagReader):
        return jsonify({"error": "simulation indisponible (lecteur NFC reel actif)"}), 400
    tag_reader.simulate_uid(uid)
    return jsonify({"ok": True, "uid": uid})


@kiosk_bp.route("/diaporama", methods=["POST"])
def diaporama():
    """Clic sur l'icone « Cadre fotó » du menu (v1.31)."""
    current_app.extensions["game_controller"].open_diaporama()
    return jsonify({"ok": True})


@kiosk_bp.route("/records/open", methods=["POST"])
def records_open():
    """v1.8 : clic sur l'icone trophee du menu (tableaux des recòrds)."""
    controller = current_app.extensions["game_controller"]
    with controller._dispatch_lock:
        if controller.state == "menu":
            controller.open_records()
    return jsonify({"ok": True})


@kiosk_bp.route("/records/letters", methods=["POST"])
def records_letters():
    """v1.8 : initiales tapees au clavier (demo, clavier branche)."""
    controller = current_app.extensions["game_controller"]
    text = (request.get_json(silent=True) or {}).get("text", "")
    with controller._dispatch_lock:
        controller.set_initials_text(text)
    return jsonify({"ok": True})


def _int(value, default=None):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


@kiosk_bp.route("/golut/end", methods=["POST"])
def golut_end():
    """v1.9 : fin d'une partie de Calandreta golut (le jeu tourne dans la page)."""
    data = request.get_json(silent=True) or {}
    ok = current_app.extensions["game_controller"].golut_finished(_int(data.get("id")), data)
    return jsonify({"ok": bool(ok)})


@kiosk_bp.route("/que_ausisses/select", methods=["POST"])
def qa_select():
    """v1.9 : clic / toucher sur une image de Qué ausisses ?"""
    data = request.get_json(silent=True) or {}
    current_app.extensions["game_controller"].select_qa(_int(data.get("index"), -1))
    return jsonify({"ok": True})


@kiosk_bp.route("/carta/select", methods=["POST"])
def carta_select():
    """v1.94 : Ont es ? -- toucher / clic sur un picto (1er : son nom,
    2e : valider) ou sur « Aquí ! » (confirm)."""
    data = request.get_json(silent=True) or {}
    ok = current_app.extensions["game_controller"].select_carta(_int(data.get("point_id"), -1),
                                                                 confirm=bool(data.get("confirm")))
    return jsonify({"ok": bool(ok)})


@kiosk_bp.route("/anar/<what>", methods=["POST"])
def anar_event(what):
    """Anar mai luènh -- clic sur une carte (select), un theme (tema),
    « Tornar a la lista » (back), lien « Dobrir lo site » ouvert (clic)."""
    controller = current_app.extensions["game_controller"]
    data = request.get_json(silent=True) or {}
    if what == "select":
        controller.select_anar(_int(data.get("index"), -1))
    elif what == "tema":
        controller.select_anar_tema(_int(data.get("index"), -1))
    elif what == "back":
        controller.anar_back()
    elif what == "clic":
        controller.anar_clic(_int(data.get("id"), -1))
    else:
        return jsonify({"ok": False}), 404
    return jsonify({"ok": True})


@kiosk_bp.route("/escota/<what>", methods=["POST"])
def escota_event(what):
    """v1.8 : Escota occitan -- clic sur une carte (select) ou un filtre
    (rubric), pause depuis le lecteur (pause), fin de lecture (ended)."""
    controller = current_app.extensions["game_controller"]
    data = request.get_json(silent=True) or {}
    if what == "select":
        controller.select_escota(_int(data.get("index"), -1))
    elif what == "rubric":
        controller.select_escota_rubric(_int(data.get("index"), -1))
    elif what == "pause":
        controller.escota_set_paused(bool(data.get("paused")))
    elif what == "ended":
        controller.escota_ended(_int(data.get("id")))
    elif what == "failed":  # v1.98 : fichier absent ou illisible
        controller.escota_failed(_int(data.get("id")))
    elif what == "duration":
        item_id, seconds = _int(data.get("id")), data.get("seconds")
        if item_id:
            from managers import escota_manager
            escota_manager.set_duration(item_id, seconds)
    else:
        return jsonify({"ok": False}), 404
    return jsonify({"ok": True})


@kiosk_bp.route("/dev/action/<action>", methods=["POST"])
def dev_action(action):
    """Simule une action manette (mode dev, sans manette branchee) : back,
    select, left, right, answer_1, answer_2. Etape 2 : remplace
    l'ancienne route /dev/back, moins generique (elle forcait toujours le
    retour a l'accueil, sans passer par le dispatcher d'etats)."""
    current_app.extensions["game_controller"].on_action(action)
    return jsonify({"ok": True, "action": action})


# --- Version de demo (v1.2) ---------------------------------------------------
# Aucun lecteur NFC sur un PC de demo : le panneau "Pausar un objècte" du
# kiosque (static/js/kiosk-demo.js) liste les objets actifs et "pose" celui
# qu'on clique, via son tag simule (voir object_manager.ensure_demo_tags).

@kiosk_bp.route("/demo/objects")
def demo_objects():
    if not config.DEMO_MODE:
        abort(404)
    object_manager.ensure_demo_tags()
    items = []
    for obj in object_manager.list_objects(only_active=True):
        items.append({
            "id": obj["id"],
            "name_oc": obj["name_oc"],
            "name_fr": obj["name_fr"],
            "image": url_for("media_object_image", filename=obj["image_filename"]) if obj["image_filename"] else None,
        })
    return jsonify({"objects": items})


@kiosk_bp.route("/demo/place/<int:object_id>", methods=["POST"])
def demo_place(object_id):
    if not config.DEMO_MODE:
        abort(404)
    tag_reader = current_app.extensions["tag_reader"]
    if not isinstance(tag_reader, SimulatedTagReader):
        return jsonify({"error": "simulation indisponible (lecteur NFC reel actif)"}), 400
    object_manager.ensure_demo_tags()
    tags = object_manager.list_tags_for_object(object_id)
    if not tags:
        return jsonify({"error": "objet introuvable"}), 404
    tag_reader.simulate_uid(tags[0]["uid"])
    return jsonify({"ok": True})


@kiosk_bp.route("/demo/pointer", methods=["POST"])
def demo_pointer():
    """v1.2 : clic souris sur une tuile, une carte ou une reponse du Duèl
    (voir GameController.on_pointer et static/js/kiosk-demo.js). Aussi pour
    la version web (MALETA_WEB=1), qui se joue au clavier et a la souris."""
    if not (config.DEMO_MODE or config.WEB_MODE):
        abort(404)
    data = request.get_json(silent=True) or {}
    index = data.get("index")
    current_app.extensions["game_controller"].on_pointer(
        str(data.get("kind", "")),
        index=index if isinstance(index, int) else None,
        choice=data.get("choice"),
    )
    return jsonify({"ok": True})


# --- v1.3 : jeux caches -------------------------------------------------------

@kiosk_bp.route("/externe/quitter", methods=["POST"])
def externe_quit():
    """Echap sur l'ecran de la borne pendant un jeu cache (verifications
    aprene, centre de jòcs) : retour au menu. Ne fait rien hors jeu cache."""
    current_app.extensions["game_controller"].stop_external()
    return jsonify({"ok": True})


@kiosk_bp.route("/version")
def version():
    """v1.37 : l'ecran de la borne se recharge si la version change (mise a jour)."""
    return jsonify({"version": config.APP_VERSION})


@kiosk_bp.route("/externe/manette", methods=["POST"])
def externe_pad():
    """v1.3 : bouton de manette lu par le navigateur de la borne pendant un
    reglage arme depuis l'admin (Jòcs amagats > Manèta). Sans reglage en
    cours, ignore."""
    data = request.get_json(silent=True) or {}
    capture = current_app.extensions["pad_capture"]
    if "labels" in data:  # v1.34 : combinaison de sortie
        return jsonify({"ok": capture.submit_combo(data.get("labels"))})
    return jsonify({"ok": capture.submit(data.get("label"))})


@kiosk_bp.route("/externe/retour")
def externe_return():
    """v1.3 (version demo) : la page d'aprene renvoie la fenetre ici pour
    signaler « quit », « login_failed »... (voir PAGE_SCRIPT dans
    managers/browser_driver.py), puis la borne reprend la main."""
    message = request.args.get("message", "")
    controller = current_app.extensions["game_controller"]
    handler = controller._external_handler
    if message in ("quit", "login_failed", "page_error") and hasattr(handler, "on_message"):
        handler.on_message(message)
    return redirect(url_for("kiosk.index"))
