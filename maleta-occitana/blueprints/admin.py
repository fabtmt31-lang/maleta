"""Interface d'administration (protegee par PIN, comme sur HDP).

Etape 1 : section "Objets & tags", la plus urgente (elle alimente le mode
Descobèrta d'objèctes).
Etape 2 : section "Fotos & vidèos" (bibliotheque du "Cadre fotó & vidèo").
Ven de l'occitan (ex-« Ven de l'occitan ») / Quiz / Reglages generaux viendront s'ajouter au meme
gabarit dans une etape ulterieure.
"""

import datetime
import io
import time
from functools import wraps

from flask import (
    Blueprint, render_template, request, redirect, url_for, session, flash,
    current_app, jsonify, send_file, abort,
)

import config
from managers import (
    content_transfer, escota_manager, ressorsas_manager, hidden_games, label_manager, records_manager, update_manager, stats_manager, rom_manager, sound_manager, wifi_manager, media_manager, mediatheque_manager, object_manager, quiz_manager, settings_manager,
    vertadier_manager, village_manager,
)
from managers.tag_reader import SimulatedTagReader

admin_bp = Blueprint("admin", __name__, template_folder="../templates/admin")


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin.login"))
        # v1.03 (revue de code) : deconnexion automatique apres
        # config.ADMIN_SESSION_IDLE_MINUTES sans activite dans l'admin. L'admin
        # s'utilise sur la borne elle-meme : une session restee ouverte
        # laissait n'importe quel visiteur y entrer via l'icone du menu.
        # time.time() (et non monotonic) : l'horodatage vit dans le cookie de
        # session, il doit rester valable d'un redemarrage du service a l'autre.
        now = time.time()
        last_seen = session.get("admin_last_seen", now)
        if now - last_seen > config.ADMIN_SESSION_IDLE_MINUTES * 60:
            session.clear()
            flash("Session expirée après une période d'inactivité — reconnecte-toi.")
            return redirect(url_for("admin.login"))
        session["admin_last_seen"] = now
        return view(*args, **kwargs)
    return wrapped


_FR_DAYS = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]
_FR_MONTHS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


@admin_bp.app_template_filter("frday")
def frday(value):
    """v1.92 : « 2026-12-08 » -> « mar. 8 déc. »."""
    try:
        d = datetime.date.fromisoformat(str(value)[:10])
    except ValueError:
        return value
    return f"{_FR_DAYS[d.weekday()]} {d.day} {_FR_MONTHS[d.month - 1]}" + (
        f" {d.year}" if d.year != datetime.date.today().year else "")


@admin_bp.context_processor
def inject_app_version():
    """v0.82 : rend `app_version` disponible dans TOUTES les pages admin, y
    compris la page de connexion (contrairement a inject_sidebar_counts()
    ci-dessous, qui ne s'active qu'une fois connecte) -- demande par Fabien
    pour pouvoir verifier en un coup d'oeil, sans meme se connecter, que la
    version deployee correspond bien a la derniere archive envoyee (le
    correctif v0.81 sur le partage bouton/touche ne semblait pas s'appliquer
    chez lui, l'hypothese la plus probable etant un service non redemarre ou
    un navigateur qui sert une version en cache)."""
    return {"app_version": config.APP_VERSION, "demo_mode": config.DEMO_MODE, "web_mode": config.WEB_MODE}


@admin_bp.context_processor
def inject_ui_template():
    """v1.1 : l'admin prend l'apparence du modele d'interface choisi pour la
    borne (Senhal/Mercat/Nuèch, voir settings_manager.TEMPLATES) -- y compris
    la page de connexion. Voir <body data-template> dans base.html/login.html
    et les blocs [data-template=...] de static/css/admin.css."""
    try:
        template = settings_manager.get_theme()
    except Exception:  # base pas encore initialisee : apparence par defaut
        template = settings_manager.DEFAULT_THEME
    return {"ui_template": template}


@admin_bp.context_processor
def inject_sidebar_counts():
    """v0.5 (refonte visuelle) : la barre latérale groupée (maquette 1k)
    affiche un compteur à côté de chaque section ("Objèctes & tags 24",
    etc.) -- calculé une fois ici plutôt que dans chaque route, pour ne pas
    avoir à y penser à chaque nouvelle page admin (templates/admin/base.html
    est le seul a s'en servir). Ne fait aucune requête tant que la session
    n'est pas connectée (page de login), pour ne pas toucher la base sans
    raison."""
    if not session.get("admin_logged_in"):
        return {}
    return {
        "sidebar_counts": {
            "objects": len(object_manager.list_objects()),
            "media": len(media_manager.list_media()),
            "vertadier": len(vertadier_manager.list_words()),
            "villages": len(village_manager.list_villages()),
            "quiz": len(quiz_manager.list_questions()),
            "escota": escota_manager.counts()["total"],
            "ressorsas": ressorsas_manager.counts()["total"],
        }
    }


@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form.get("pin") == settings_manager.get_admin_pin():
            session["admin_logged_in"] = True
            session["admin_last_seen"] = time.time()
            # v1.1 : ouvre le tableau de bord (etat de chaque jeu) plutot que
            # directement la liste des objets.
            return redirect(url_for("admin.dashboard"))
        flash("Code PIN incorrect")
    demo_pin = None
    if config.DEMO_MODE and settings_manager.get_admin_pin() == config.ADMIN_PIN:
        demo_pin = config.ADMIN_PIN
    return render_template("admin/login.html", demo_pin=demo_pin)


@admin_bp.route("/logout")
def logout():
    # v0.6 : ramene a l'accueil du kiosque plutot qu'a l'ecran de login admin
    # -- signale par Fabien (l'admin est censee etre utilisee ponctuellement
    # depuis la borne, pas laissee ouverte sur l'ecran de connexion apres
    # deconnexion). Se reconnecter reste possible via /admin (icone du menu
    # ou raccourci clavier), qui redemande le PIN normalement.
    session.pop("admin_logged_in", None)
    return redirect(url_for("kiosk.index"))


@admin_bp.route("/")
@login_required
def dashboard():
    """v1.1 (maquettes « 3 directions ») : une carte par jeu de la borne, avec
    le nombre de contenus actifs et un badge « Jogable » / « A completar »
    calcule avec les MEMES seuils que ceux du kiosque (voir game_controller :
    un jeu sous le seuil affiche un message au visiteur au lieu de se lancer)."""
    objects = object_manager.list_objects()
    media = media_manager.list_media()
    vertadier_words = vertadier_manager.list_words()
    villages = village_manager.list_villages()
    quiz_questions = quiz_manager.list_questions()
    disk = mediatheque_manager.disk_usage()

    nb_objects_active = len([o for o in objects if o["active"]])
    nb_objects_tagged = len(object_manager.list_objects_with_tag(only_active=True))
    nb_media_active = len([m for m in media if m["active"]])
    nb_vertadier_active = len([w for w in vertadier_words if w["active"]])
    nb_villages_active = len([v for v in villages if v["active"]])
    nb_quiz_active = len([q for q in quiz_questions if q["active"]])
    memoria_min = config.MEMORIA_PAIR_COUNT_SMALL

    def game(game_id, label, count, unit, playable, manage_endpoint, add_endpoint, need):
        return {
            "id": game_id, "label": label, "count": count, "unit": unit,
            "playable": playable, "need": need,
            "url": url_for(manage_endpoint if playable else add_endpoint),
        }

    games = [
        game("troba_objecte", "Tròba l'objècte", nb_objects_tagged, "objèctes taguejats",
             nb_objects_tagged >= 1, "admin.objects_list", "admin.objects_list",
             "au moins 1 objet actif avec un tag NFC"),
        game("vertadier", "Ven de l'occitan ?", nb_vertadier_active, "mots",
             nb_vertadier_active >= 1, "admin.vertadier_list", "admin.vertadier_new",
             "au moins 1 mot actif"),
        # v1.41 : le Duèl utilise les questions du Quiz Calandreta.
        game("duel_occitan", "Duèl Occitan", nb_quiz_active, "questions du Quiz",
             nb_quiz_active >= 1, "admin.quiz_list", "admin.quiz_new",
             "au moins 1 question active"),
        game("memoria", "Memòria", nb_objects_active, "objèctes actius",
             nb_objects_active >= memoria_min, "admin.objects_list", "admin.object_new",
             f"au moins {memoria_min} objets actifs"),
        game("memoria_vilatge", "Memòria vilatge", nb_villages_active, "vilatges",
             nb_villages_active >= memoria_min, "admin.villages_list", "admin.village_new",
             f"au moins {memoria_min} vilatges actifs"),
        game("quiz_calandreta", "Quiz Calandreta", nb_quiz_active, "questions",
             nb_quiz_active >= 1, "admin.quiz_list", "admin.quiz_new",
             "au moins 1 question active"),
    ]

    return render_template(
        "admin/dashboard.html",
        games=games,
        nb_games_to_complete=len([g for g in games if not g["playable"]]),
        nb_objects=len(objects),
        nb_objects_active=nb_objects_active,
        nb_media=len(media),
        nb_media_active=nb_media_active,
        memoria_min_pairs=memoria_min,
        memoria_max_pairs=config.MEMORIA_PAIR_COUNT_LARGE,
        disk=disk,
        disk_free_label=mediatheque_manager.format_bytes(disk["free_bytes"]),
        disk_total_label=mediatheque_manager.format_bytes(disk["total_bytes"]),
        # v1.22 : etat du lecteur NFC (detecte / absent, recherche en continu)
        nfc=current_app.extensions["tag_reader"].status(),
        # v1.4 : encart « Aujourd'hui sur la borne »
        today_stats=stats_manager.today_summary(),
    )


# --- Objets ----------------------------------------------------------------

@admin_bp.route("/objects")
@login_required
def objects_list():
    objects = object_manager.list_objects()
    tags_by_object = {
        obj["id"]: object_manager.list_tags_for_object(obj["id"]) for obj in objects
    }
    return render_template("admin/objects_list.html", objects=objects, tags_by_object=tags_by_object,
                           labels=label_manager.list_labels(), labels_by_object=label_manager.labels_by_object())


@admin_bp.route("/objects/new", methods=["GET", "POST"])
@login_required
def object_new():
    if request.method == "POST":
        try:
            _save_object_form()
        except ValueError as exc:
            # v1.03 : un fichier refuse (extension non autorisee) donnait une
            # erreur 500 -- on reaffiche le formulaire, saisie conservee.
            flash(f"Fichier refusé : {exc}")
            return render_template("admin/object_form.html", obj=None, draft=request.form,
                                   labels=label_manager.list_labels(), chosen=_form_label_ids(), drawing=None)
        return redirect(url_for("admin.objects_list"))
    return render_template("admin/object_form.html", obj=None, labels=label_manager.list_labels(), chosen=[],
                           drawing=None)


@admin_bp.route("/objects/<int:object_id>/edit", methods=["GET", "POST"])
@login_required
def object_edit(object_id):
    obj = object_manager.get_object(object_id)
    if obj is None:
        flash("Objet introuvable")
        return redirect(url_for("admin.objects_list"))

    draft = None
    if request.method == "POST":
        try:
            _save_object_form(object_id=object_id)
            return redirect(url_for("admin.objects_list"))
        except ValueError as exc:
            # v1.03 : voir object_new -- plus d'erreur 500 sur un fichier refuse
            flash(f"Fichier refusé : {exc}")
            draft = request.form

    tags = object_manager.list_tags_for_object(object_id)
    admin_state = current_app.extensions["admin_state"]
    pairing_active = admin_state["pairing_object_id"] == object_id
    is_simulated = isinstance(current_app.extensions["tag_reader"], SimulatedTagReader)
    obj = object_manager.get_object(object_id)
    return render_template(
        "admin/object_form.html",
        obj=obj,
        draft=draft,
        tags=tags,
        pairing_active=pairing_active,
        is_simulated=is_simulated,
        labels=label_manager.list_labels(),
        chosen=_form_label_ids() if draft else [l["id"] for l in label_manager.labels_for_object(object_id)],
        drawing=object_manager.drawing_info(obj["drawing_filename"]),
    )


@admin_bp.route("/objects/<int:object_id>/delete", methods=["POST"])
@login_required
def object_delete(object_id):
    # v1.03 : desarme une association de tag en attente sur cet objet
    admin_state = current_app.extensions["admin_state"]
    with admin_state["lock"]:
        if admin_state["pairing_object_id"] == object_id:
            admin_state["pairing_object_id"] = None
            admin_state["pairing_started_at"] = None
    object_manager.delete_object(object_id)
    flash("Objet supprime (les tags associes restent en base, a re-associer si besoin)")
    return redirect(url_for("admin.objects_list"))


@admin_bp.route("/objects/<int:object_id>/toggle_active", methods=["POST"])
@login_required
def object_toggle_active(object_id):
    obj = object_manager.get_object(object_id)
    if obj is None:
        # v1.03 : element supprime entre-temps (page perimee, 2e onglet) -- evitait une erreur 500
        flash("Élément introuvable (déjà supprimé ?)")
        return redirect(url_for("admin.objects_list"))
    object_manager.set_object_active(object_id, not obj["active"])
    return redirect(url_for("admin.objects_list"))


def _form_label_ids():
    return [int(v) for v in request.form.getlist("labels") if v.isdigit()]


def _save_object_form(object_id=None):
    name_oc = request.form.get("name_oc", "").strip()
    name_fr = request.form.get("name_fr", "").strip()
    active = request.form.get("active") == "on"

    image_filename = None
    audio_filename = None
    if "image" in request.files and request.files["image"].filename:
        image_filename = object_manager.save_image(request.files["image"])
    else:
        # v0.6 : pas de nouvel upload -- l'utilisateur a peut-etre choisi un
        # fichier deja present dans la médiathèque via le sélecteur.
        image_filename = mediatheque_manager.resolve_existing(
            "object_image", request.form.get("existing_image_filename", "")
        )
    if "audio" in request.files and request.files["audio"].filename:
        audio_filename = object_manager.save_audio(request.files["audio"])
    else:
        audio_filename = mediatheque_manager.resolve_existing(
            "object_audio", request.form.get("existing_audio_filename", "")
        )
    drawing_filename = None
    if "drawing" in request.files and request.files["drawing"].filename:
        drawing_filename = object_manager.save_drawing(request.files["drawing"])

    # v1.8 : l'ancienne categorie (champ libre) n'est plus saisie -- etiquettes.
    if object_id is None:
        object_id = object_manager.create_object(name_oc, name_fr, None, image_filename, audio_filename)
        current_drawing = None
    else:
        existing = object_manager.get_object(object_id)
        object_manager.update_object(
            object_id, name_oc, name_fr, existing["category"], active, image_filename, audio_filename,
            clear_image=request.form.get("remove_image") == "on",
            clear_audio=request.form.get("remove_audio") == "on",
        )
        current_drawing = existing["drawing_filename"]
    label_manager.set_object_labels(object_id, _form_label_ids())

    if request.form.get("remove_drawing") == "on" and not drawing_filename:
        current_drawing = None
    info = object_manager.set_drawing(object_id, drawing_filename or current_drawing,
                                      request.form.get("drawing_game") == "on")
    if (drawing_filename or current_drawing) and info and not info["transparent"] and request.form.get("drawing_game") == "on":
        flash("Dessin enregistré, mais pas de fond transparent détecté : il n'est pas utilisé dans Calandreta golut.")


# --- Etiquettes (v1.8) ------------------------------------------------------------

@admin_bp.route("/objects/etiquetas")
@login_required
def labels_list():
    return render_template("admin/labels.html", labels=label_manager.list_labels(), colors=label_manager.COLORS,
                           similar=None, draft={})


@admin_bp.route("/objects/etiquetas/new", methods=["POST"])
@login_required
def labels_new():
    name_oc, name_fr = request.form.get("name_oc", ""), request.form.get("name_fr", "")
    try:
        label_manager.create_label(name_oc, name_fr, request.form.get("color"), force=request.form.get("force") == "1")
        flash(f"Étiquette « {name_oc.strip()} » ajoutée.")
    except label_manager.SimilarLabel as exc:
        return render_template("admin/labels.html", labels=label_manager.list_labels(), colors=label_manager.COLORS,
                               similar=exc.existing, draft=request.form)
    except label_manager.LabelError as exc:
        flash(str(exc))
    return redirect(url_for("admin.labels_list"))


@admin_bp.route("/objects/etiquetas/rapida", methods=["POST"])
@login_required
def labels_quick():
    """Creation depuis la fiche d'un objet (fetch) : meme anti-doublon."""
    name = request.form.get("name_oc", "")
    try:
        label_id = label_manager.create_label(name, request.form.get("name_fr", ""), force=request.form.get("force") == "1")
    except label_manager.SimilarLabel as exc:
        return jsonify({"error": str(exc), "similar": {"id": exc.existing["id"], "name_oc": exc.existing["name_oc"],
                                                       "color": exc.existing["color"]}})
    except label_manager.LabelError as exc:
        return jsonify({"error": str(exc)})
    label = label_manager.get_label(label_id)
    return jsonify({"id": label["id"], "name_oc": label["name_oc"], "color": label["color"]})


@admin_bp.route("/objects/etiquetas/<int:label_id>/edit", methods=["POST"])
@login_required
def labels_edit(label_id):
    try:
        label_manager.update_label(label_id, request.form.get("name_oc", ""), request.form.get("name_fr", ""),
                                   request.form.get("color"))
        flash("Étiquette renommée : tous ses objets sont à jour.")
    except label_manager.LabelError as exc:
        flash(str(exc))
    return redirect(url_for("admin.labels_list"))


@admin_bp.route("/objects/etiquetas/<int:label_id>/merge", methods=["POST"])
@login_required
def labels_merge(label_id):
    target = request.form.get("target", "")
    source = label_manager.get_label(label_id)
    try:
        label_manager.merge_labels(label_id, int(target) if target.isdigit() else -1)
        flash(f"« {source['name_oc']} » fusionnée dans « {label_manager.get_label(int(target))['name_oc']} ».")
    except label_manager.LabelError as exc:
        flash(str(exc))
    return redirect(url_for("admin.labels_list"))


@admin_bp.route("/objects/etiquetas/<int:label_id>/delete", methods=["POST"])
@login_required
def labels_delete(label_id):
    label = label_manager.get_label(label_id)
    if label is not None:
        label_manager.delete_label(label_id)
        flash(f"Étiquette « {label['name_oc']} » supprimée (les objets restent).")
    return redirect(url_for("admin.labels_list"))


# --- Association d'un tag NFC ------------------------------------------------

@admin_bp.route("/objects/<int:object_id>/pair_tag/start", methods=["POST"])
@login_required
def pair_tag_start(object_id):
    """Met le lecteur "en ecoute" pour le prochain tag pose : c'est ce tag qui
    sera associe a cet objet. Voir handle_uid_scanned() dans app.py."""
    admin_state = current_app.extensions["admin_state"]
    if object_manager.get_object(object_id) is None:
        return jsonify({"error": "objet introuvable"}), 404
    with admin_state["lock"]:
        admin_state["pairing_object_id"] = object_id
        # v1.03 : l'ecoute expire toute seule (voir handle_uid_scanned, app.py)
        admin_state["pairing_started_at"] = time.monotonic()
        admin_state["last_paired_uid"] = None
        admin_state["last_paired_object_id"] = None
    return jsonify({"ok": True, "timeout_seconds": config.PAIRING_TIMEOUT_SECONDS})


@admin_bp.route("/objects/<int:object_id>/pair_tag/cancel", methods=["POST"])
@login_required
def pair_tag_cancel(object_id):
    """v1.03 : bouton "Annuler" de la page objet, et envoye automatiquement
    quand on quitte cette page (voir object_form.html) -- sans ca, le mode
    association restait arme apres le depart de l'admin et detournait le tag
    du prochain visiteur."""
    admin_state = current_app.extensions["admin_state"]
    with admin_state["lock"]:
        if admin_state["pairing_object_id"] == object_id:
            admin_state["pairing_object_id"] = None
            admin_state["pairing_started_at"] = None
    return jsonify({"ok": True})


@admin_bp.route("/objects/<int:object_id>/pair_tag/status")
@login_required
def pair_tag_status(object_id):
    """Interrogee en boucle par la page (toutes les secondes) pendant
    l'association, pour savoir si un tag vient d'etre associe."""
    admin_state = current_app.extensions["admin_state"]
    with admin_state["lock"]:
        waiting = admin_state["pairing_object_id"] == object_id
        started_at = admin_state["pairing_started_at"]
        # v1.03 : uniquement le tag associe a CET objet (avant : le dernier
        # tag associe, quel que soit l'objet)
        paired = (
            admin_state["last_paired_uid"]
            if admin_state["last_paired_object_id"] == object_id
            else None
        )
    if waiting and started_at is not None and time.monotonic() - started_at > config.PAIRING_TIMEOUT_SECONDS:
        waiting = False
    return jsonify({"waiting": waiting, "paired_uid": paired})


@admin_bp.route("/objects/<int:object_id>/pair_tag/simulate", methods=["POST"])
@login_required
def pair_tag_simulate(object_id):
    """Bouton "simuler un scan" en mode dev (pas de lecteur NFC branche)."""
    tag_reader = current_app.extensions["tag_reader"]
    if not isinstance(tag_reader, SimulatedTagReader):
        return jsonify({"error": "simulation indisponible (lecteur NFC reel actif)"}), 400
    if object_manager.get_object(object_id) is None:
        return jsonify({"error": "objet introuvable"}), 404
    fake_uid = request.form.get("uid") or f"SIMU-{object_id}"
    tag_reader.simulate_uid(fake_uid)
    return jsonify({"ok": True, "uid": fake_uid})


@admin_bp.route("/objects/<int:object_id>/unpair_tag/<uid>", methods=["POST"])
@login_required
def unpair_tag(object_id, uid):
    object_manager.unpair_tag(uid)
    return redirect(url_for("admin.object_edit", object_id=object_id))


# --- Fotos & vidèos (Etape 2) ------------------------------------------------

@admin_bp.route("/media")
@login_required
def media_list():
    media = media_manager.list_media()
    return render_template(
        "admin/media_list.html", media=media, default_seconds=settings_manager.get_diaporama_settings()["seconds"]
    )


@admin_bp.route("/media/new", methods=["GET", "POST"])
@login_required
def media_new():
    if request.method == "POST":
        error = _save_media_form()
        if error:
            flash(error)
            return render_template("admin/media_form.html", item=None)
        return redirect(url_for("admin.media_list"))
    return render_template("admin/media_form.html", item=None)


@admin_bp.route("/media/bulk", methods=["GET", "POST"])
@login_required
def media_bulk():
    """v0.10 (demande par Fabien) : ajouter plusieurs photos/videos EN UNE
    FOIS a la mediatheque, plutot que de repeter le formulaire "/media/new"
    fichier par fichier -- utile pour importer d'un coup les photos d'un
    evenement. Une entree media est creee PAR fichier (legende vide, duree
    par defaut, actif) ; rien n'empeche de les editer individuellement
    ensuite (legende, duree, ordre) depuis la liste, exactement comme un
    media ajoute via le formulaire simple. Les fichiers dont l'extension
    n'est pas autorisee sont ignores individuellement (pas d'echec en bloc :
    un seul fichier invalide dans un lot de 30 ne doit pas faire perdre les
    29 autres) et listes dans le message d'erreur."""
    if request.method == "POST":
        files = [f for f in request.files.getlist("files") if f and f.filename]
        if not files:
            flash("Merci de choisir au moins une photo ou une vidéo à importer.")
            return render_template("admin/media_bulk.html")

        added = 0
        failed = []
        for file_storage in files:
            try:
                filename, media_type = media_manager.save_media_file(file_storage)
            except (ValueError, OSError):  # v1.03 : + OSError (disque plein, ecriture impossible)
                failed.append(file_storage.filename)
                continue
            if filename is None:
                continue
            media_manager.create_media(filename, media_type)
            added += 1

        # v0.10 : un seul flash() -- templates/admin/base.html n'affiche que
        # messages[0] (voir "{{ messages[0] }}"), donc tout combiner en un
        # seul message plutot que de risquer de perdre l'un des deux.
        message = f"{added} média(s) ajouté(s) à la médiathèque." if added else "Aucun média ajouté."
        if failed:
            message += " Fichier(s) ignoré(s) (extension non autorisée) : " + ", ".join(failed)
        flash(message)
        return redirect(url_for("admin.media_list"))

    return render_template("admin/media_bulk.html")


@admin_bp.route("/media/<int:media_id>/edit", methods=["GET", "POST"])
@login_required
def media_edit(media_id):
    item = media_manager.get_media(media_id)
    if item is None:
        flash("Media introuvable")
        return redirect(url_for("admin.media_list"))

    if request.method == "POST":
        error = _save_media_form(media_id=media_id)
        if error:
            flash(error)
            return render_template("admin/media_form.html", item=item)
        return redirect(url_for("admin.media_list"))

    return render_template("admin/media_form.html", item=item)


@admin_bp.route("/media/<int:media_id>/delete", methods=["POST"])
@login_required
def media_delete(media_id):
    media_manager.delete_media(media_id)
    flash("Media supprime")
    return redirect(url_for("admin.media_list"))


@admin_bp.route("/media/<int:media_id>/toggle_active", methods=["POST"])
@login_required
def media_toggle_active(media_id):
    item = media_manager.get_media(media_id)
    if item is None:
        # v1.03 : element supprime entre-temps (page perimee, 2e onglet) -- evitait une erreur 500
        flash("Élément introuvable (déjà supprimé ?)")
        return redirect(url_for("admin.media_list"))
    media_manager.set_media_active(media_id, not item["active"])
    return redirect(url_for("admin.media_list"))


@admin_bp.route("/media/<int:media_id>/move/<direction>", methods=["POST"])
@login_required
def media_move(media_id, direction):
    if direction in ("up", "down"):  # v1.03 : toute autre valeur donnait une erreur 500
        media_manager.move_media(media_id, direction)
    return redirect(url_for("admin.media_list"))


def _save_media_form(media_id=None):
    """Renvoie un message d'erreur (str) si l'upload echoue, None sinon --
    meme convention simple que le reste de l'admin (pas de validation WTForms
    pour l'instant, coherent avec _save_object_form)."""
    caption = request.form.get("caption", "").strip() or None
    display_seconds_raw = request.form.get("display_seconds", "").strip()
    display_seconds = int(display_seconds_raw) if display_seconds_raw.isdigit() else None
    active = request.form.get("active") == "on"

    filename = None
    media_type = None
    if "file" in request.files and request.files["file"].filename:
        try:
            filename, media_type = media_manager.save_media_file(request.files["file"])
        except ValueError as exc:
            return str(exc)
    else:
        # v0.6 : reutilisation d'un fichier deja present dans la médiathèque
        # (sélecteur), le type se deduit de l'extension comme pour un upload.
        existing = mediatheque_manager.resolve_existing(
            "library", request.form.get("existing_filename", "")
        )
        if existing:
            filename = existing
            media_type = media_manager.guess_media_type(existing)

    if media_id is None:
        if filename is None:
            return "Merci de choisir une photo ou une vidéo à ajouter."
        media_manager.create_media(filename, media_type, caption, display_seconds)
    else:
        media_manager.update_media(media_id, caption, display_seconds, active, filename, media_type)
    return None


# --- Ven de l'occitan (v0.2) ----------------------------------------------
#
# Contenu volontairement vide a la livraison -- voir vertadier_manager.py et
# concept-borne-interactive.md : la liste doit etre verifiee avec une source
# fiable avant d'etre saisie ici, jamais improvisee.

@admin_bp.route("/vertadier")
@login_required
def vertadier_list():
    words = vertadier_manager.list_words()
    return render_template("admin/vertadier_list.html", words=words)


@admin_bp.route("/vertadier/new", methods=["GET", "POST"])
@login_required
def vertadier_new():
    if request.method == "POST":
        _save_vertadier_form()
        return redirect(url_for("admin.vertadier_list"))
    return render_template("admin/vertadier_form.html", word=None)


@admin_bp.route("/vertadier/<int:word_id>/edit", methods=["GET", "POST"])
@login_required
def vertadier_edit(word_id):
    word = vertadier_manager.get_word(word_id)
    if word is None:
        flash("Mot introuvable")
        return redirect(url_for("admin.vertadier_list"))
    if request.method == "POST":
        _save_vertadier_form(word_id=word_id)
        return redirect(url_for("admin.vertadier_list"))
    return render_template("admin/vertadier_form.html", word=word)


@admin_bp.route("/vertadier/<int:word_id>/delete", methods=["POST"])
@login_required
def vertadier_delete(word_id):
    vertadier_manager.delete_word(word_id)
    flash("Mot supprimé")
    return redirect(url_for("admin.vertadier_list"))


@admin_bp.route("/vertadier/<int:word_id>/toggle_active", methods=["POST"])
@login_required
def vertadier_toggle_active(word_id):
    word = vertadier_manager.get_word(word_id)
    if word is None:
        # v1.03 : element supprime entre-temps (page perimee, 2e onglet) -- evitait une erreur 500
        flash("Élément introuvable (déjà supprimé ?)")
        return redirect(url_for("admin.vertadier_list"))
    vertadier_manager.set_word_active(word_id, not word["active"])
    return redirect(url_for("admin.vertadier_list"))


def _save_vertadier_form(word_id=None):
    word_fr = request.form.get("word_fr", "").strip()
    is_occitan = request.form.get("is_occitan") == "on"
    explanation = request.form.get("explanation", "").strip() or None
    source = request.form.get("source", "").strip() or None
    active = request.form.get("active") == "on"

    if word_id is None:
        vertadier_manager.create_word(word_fr, is_occitan, explanation, source)
    else:
        vertadier_manager.update_word(word_id, word_fr, is_occitan, explanation, source, active)


# --- Duèl Occitan --------------------------------------------------------------
# v1.41 : plus de questions propres au Duèl -- il utilise celles du Quiz
# Calandreta (game_controller.duel_question_from_quiz). Les anciennes adresses
# menent a la liste du Quiz.

@admin_bp.route("/duel")
@admin_bp.route("/duel/<path:rest>", methods=["GET", "POST"])
@login_required
def duel_list(rest=None):
    flash("Le Duèl Occitan utilise désormais les questions du Quiz Calandreta.")
    return redirect(url_for("admin.quiz_list"))


# --- Memòria vilatge (v0.8) ---------------------------------------------------
#
# Contenu volontairement vide a la livraison -- meme principe que
# Vertadièr/Duèl : voir village_manager.py et concept-borne-interactive.md,
# les noms de villes/vilatges doivent etre verifies avec une source fiable
# avant d'etre saisis ici, jamais improvises.

@admin_bp.route("/villages")
@login_required
def villages_list():
    villages = village_manager.list_villages()
    return render_template("admin/villages_list.html", villages=villages)


@admin_bp.route("/villages/new", methods=["GET", "POST"])
@login_required
def village_new():
    if request.method == "POST":
        _save_village_form()
        return redirect(url_for("admin.villages_list"))
    return render_template("admin/village_form.html", village=None)


@admin_bp.route("/villages/<int:village_id>/edit", methods=["GET", "POST"])
@login_required
def village_edit(village_id):
    village = village_manager.get_village(village_id)
    if village is None:
        flash("Vilatge introuvable")
        return redirect(url_for("admin.villages_list"))
    if request.method == "POST":
        _save_village_form(village_id=village_id)
        return redirect(url_for("admin.villages_list"))
    return render_template("admin/village_form.html", village=village)


@admin_bp.route("/villages/<int:village_id>/delete", methods=["POST"])
@login_required
def village_delete(village_id):
    village_manager.delete_village(village_id)
    flash("Vilatge supprimé")
    return redirect(url_for("admin.villages_list"))


@admin_bp.route("/villages/<int:village_id>/toggle_active", methods=["POST"])
@login_required
def village_toggle_active(village_id):
    village = village_manager.get_village(village_id)
    if village is None:
        # v1.03 : element supprime entre-temps (page perimee, 2e onglet) -- evitait une erreur 500
        flash("Élément introuvable (déjà supprimé ?)")
        return redirect(url_for("admin.villages_list"))
    village_manager.set_village_active(village_id, not village["active"])
    return redirect(url_for("admin.villages_list"))


def _save_village_form(village_id=None):
    name_fr = request.form.get("name_fr", "").strip()
    name_oc = request.form.get("name_oc", "").strip()
    source = request.form.get("source", "").strip() or None
    active = request.form.get("active") == "on"

    if village_id is None:
        village_manager.create_village(name_fr, name_oc, source)
    else:
        village_manager.update_village(village_id, name_fr, name_oc, source, active)


# --- Escota occitan (v1.8) ----------------------------------------------------------

@admin_bp.route("/escota")
@login_required
def escota_list():
    return render_template("admin/escota_list.html", items=escota_manager.list_items(),
                           rubrics=escota_manager.list_rubrics(), fmt=escota_manager.format_duration)


@admin_bp.route("/escota/new", methods=["GET", "POST"])
@login_required
def escota_new():
    if request.method == "POST" and _save_escota_form():
        return redirect(url_for("admin.escota_list"))
    return render_template("admin/escota_form.html", item=None, rubrics=escota_manager.list_rubrics(),
                           form=request.form if request.method == "POST" else {})


@admin_bp.route("/escota/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def escota_edit(item_id):
    item = escota_manager.get_item(item_id)
    if item is None:
        flash("Élément introuvable (déjà supprimé ?)")
        return redirect(url_for("admin.escota_list"))
    if request.method == "POST" and _save_escota_form(item):
        return redirect(url_for("admin.escota_list"))
    return render_template("admin/escota_form.html", item=item, rubrics=escota_manager.list_rubrics(),
                           form=request.form if request.method == "POST" else {})


@admin_bp.route("/escota/<int:item_id>/delete", methods=["POST"])
@login_required
def escota_delete(item_id):
    escota_manager.delete_item(item_id)
    flash("Élément supprimé")
    return redirect(url_for("admin.escota_list"))


@admin_bp.route("/escota/<int:item_id>/toggle_active", methods=["POST"])
@login_required
def escota_toggle_active(item_id):
    item = escota_manager.get_item(item_id)
    if item is None:
        flash("Élément introuvable (déjà supprimé ?)")
    else:
        escota_manager.set_active(item_id, not item["active"])
    return redirect(url_for("admin.escota_list"))


@admin_bp.route("/escota/rubricas", methods=["POST"])
@login_required
def escota_rubrics():
    """Rubriques : ajouter, renommer, supprimer (les elements restent)."""
    action = request.form.get("action")
    try:
        if action == "add":
            name = request.form.get("name", "")
            if escota_manager.find_rubric(name):
                flash(f"La rubrique « {escota_manager.find_rubric(name)['name']} » existe déjà.")
            elif escota_manager.get_or_create_rubric(name):
                flash("Rubrique ajoutée.")
        elif action == "rename":
            escota_manager.rename_rubric(int(request.form.get("rubric_id", "0")), request.form.get("name", ""))
            flash("Rubrique renommée.")
        elif action == "delete":
            escota_manager.delete_rubric(int(request.form.get("rubric_id", "0")))
            flash("Rubrique supprimée (ses éléments restent, sans rubrique).")
    except ValueError as exc:
        flash(str(exc))
    return redirect(url_for("admin.escota_list") + "#rubricas")


def _save_escota_form(item=None):
    """Enregistre le formulaire ; False (avec un message) s'il manque quelque chose."""
    title = request.form.get("title", "").strip()
    if not title:
        flash("Le titre est obligatoire.")
        return False
    new_rubric = request.form.get("new_rubric", "").strip()
    if new_rubric:
        rubric_id = escota_manager.get_or_create_rubric(new_rubric)
    else:
        try:
            rubric_id = int(request.form.get("rubric_id") or 0) or None
        except ValueError:
            rubric_id = None
    try:
        filename = escota_manager.save_media(request.files.get("media"))
        thumb = escota_manager.save_thumb(request.files.get("thumb"))
    except ValueError as exc:
        flash(f"Fichier refusé : {exc}")
        return False
    duration = request.form.get("duration")
    lyrics = request.form.get("lyrics", "")
    if item is None:
        if not filename:
            flash("Choisis un fichier son ou vidéo.")
            return False
        item_id = escota_manager.create_item(title, filename, rubric_id, thumb, lyrics, duration)
        if config.WEB_MODE:  # version web : case « Publicar en linha »
            escota_manager.set_publish_online(item_id, request.form.get("publish_online") == "on")
        flash(f"« {title} » ajouté.")
    else:
        escota_manager.update_item(item["id"], title, rubric_id, lyrics, request.form.get("active") == "on",
                                   filename=filename, thumb_filename=thumb,
                                   clear_thumb=bool(request.form.get("clear_thumb")), duration=duration)
        if config.WEB_MODE:
            escota_manager.set_publish_online(item["id"], request.form.get("publish_online") == "on")
        flash(f"« {title} » enregistré.")
    return True


# --- v1.98 : Anar mai luènh (ressources pour aller plus loin) ------------------------

@admin_bp.route("/ressorsas")
@login_required
def ressorsas_list():
    return render_template("admin/ressorsas_list.html", items=ressorsas_manager.list_items(),
                           temas=ressorsas_manager.list_temas(), icons=ressorsas_manager.TEMA_ICONS,
                           counts=ressorsas_manager.counts(), host_of=ressorsas_manager.host_of)


@admin_bp.route("/ressorsas/new", methods=["GET", "POST"])
@login_required
def ressorsas_new():
    if request.method == "POST" and _save_ressorsa_form():
        return redirect(url_for("admin.ressorsas_list"))
    return render_template("admin/ressorsas_form.html", item=None, temas=ressorsas_manager.list_temas(),
                           form=request.form if request.method == "POST" else {})


@admin_bp.route("/ressorsas/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def ressorsas_edit(item_id):
    item = ressorsas_manager.get_item(item_id)
    if item is None:
        flash("Ressource introuvable (déjà supprimée ?)")
        return redirect(url_for("admin.ressorsas_list"))
    if request.method == "POST" and _save_ressorsa_form(item):
        return redirect(url_for("admin.ressorsas_list"))
    return render_template("admin/ressorsas_form.html", item=item, temas=ressorsas_manager.list_temas(),
                           form=request.form if request.method == "POST" else {})


@admin_bp.route("/ressorsas/<int:item_id>/delete", methods=["POST"])
@login_required
def ressorsas_delete(item_id):
    ressorsas_manager.delete_item(item_id)
    flash("Ressource supprimée")
    return redirect(url_for("admin.ressorsas_list"))


@admin_bp.route("/ressorsas/<int:item_id>/toggle_active", methods=["POST"])
@login_required
def ressorsas_toggle_active(item_id):
    item = ressorsas_manager.get_item(item_id)
    if item is None:
        flash("Ressource introuvable (déjà supprimée ?)")
    else:
        ressorsas_manager.set_active(item_id, not item["active"])
    return redirect(url_for("admin.ressorsas_list"))


@admin_bp.route("/ressorsas/<int:item_id>/move", methods=["POST"])
@login_required
def ressorsas_move(item_id):
    ressorsas_manager.move_item(item_id, -1 if request.form.get("dir") == "up" else 1)
    return redirect(url_for("admin.ressorsas_list"))


@admin_bp.route("/ressorsas/comptadors", methods=["POST"])
@login_required
def ressorsas_reset_counts():
    ressorsas_manager.reset_counts()
    flash("Compteurs remis à zéro.")
    return redirect(url_for("admin.ressorsas_list"))


@admin_bp.route("/ressorsas/temas", methods=["POST"])
@login_required
def ressorsas_temas():
    """Themes : ajouter, modifier, monter/descendre, supprimer (les ressources restent)."""
    action = request.form.get("action")
    form = request.form
    try:
        tema_id = int(form.get("tema_id") or 0)
        if action == "add":
            ressorsas_manager.create_tema(form.get("name_oc"), form.get("name_fr"), form.get("icon"), form.get("color"))
            flash("Thème ajouté.")
        elif action == "update":
            ressorsas_manager.update_tema(tema_id, form.get("name_oc"), form.get("name_fr"), form.get("icon"),
                                          form.get("color"))
            flash("Thème enregistré.")
        elif action in ("up", "down"):
            ressorsas_manager.move_tema(tema_id, -1 if action == "up" else 1)
        elif action == "delete":
            ressorsas_manager.delete_tema(tema_id)
            flash("Thème supprimé (ses ressources restent, sans thème).")
    except ValueError as exc:
        flash(str(exc))
    return redirect(url_for("admin.ressorsas_list") + "#temas")


def _save_ressorsa_form(item=None):
    """Enregistre le formulaire ; False (avec un message) s'il manque quelque chose."""
    form = request.form
    try:
        tema_id = int(form.get("tema_id") or 0) or None
    except ValueError:
        tema_id = None
    try:
        thumb = ressorsas_manager.save_thumb(request.files.get("thumb"))
    except ValueError as exc:
        flash(f"Vignette refusée : {exc}")
        return False
    active = form.get("active") == "on"
    try:
        if item is None:
            ressorsas_manager.create_item(form.get("title"), form.get("url"), tema_id, form.get("desc_oc"),
                                          form.get("desc_fr"), thumb, active)
        else:
            ressorsas_manager.update_item(item["id"], form.get("title"), form.get("url"), tema_id, form.get("desc_oc"),
                                          form.get("desc_fr"), active, thumb_filename=thumb,
                                          clear_thumb=bool(form.get("clear_thumb")))
    except ValueError as exc:
        if thumb:
            ressorsas_manager._remove(thumb)
        flash(str(exc))
        return False
    flash(f"« {(form.get('title') or '').strip()} » enregistré.")
    return True


# --- Quiz Calandreta (v0.8) -----------------------------------------------------
#
# Contenu volontairement vide a la livraison -- meme principe que
# Vertadièr/Duèl : voir quiz_manager.py et concept-borne-interactive.md, les
# questions doivent etre verifiees avec une source fiable avant d'etre
# saisies ici, jamais improvisees.

@admin_bp.route("/quiz")
@login_required
def quiz_list():
    questions = quiz_manager.list_questions()
    return render_template("admin/quiz_list.html", questions=questions)


@admin_bp.route("/quiz/new", methods=["GET", "POST"])
@login_required
def quiz_new():
    if request.method == "POST":
        _save_quiz_form()
        return redirect(url_for("admin.quiz_list"))
    return render_template("admin/quiz_form.html", question=None)


@admin_bp.route("/quiz/<int:question_id>/edit", methods=["GET", "POST"])
@login_required
def quiz_edit(question_id):
    question = quiz_manager.get_question(question_id)
    if question is None:
        flash("Question introuvable")
        return redirect(url_for("admin.quiz_list"))
    if request.method == "POST":
        _save_quiz_form(question_id=question_id)
        return redirect(url_for("admin.quiz_list"))
    return render_template("admin/quiz_form.html", question=question)


@admin_bp.route("/quiz/<int:question_id>/delete", methods=["POST"])
@login_required
def quiz_delete(question_id):
    quiz_manager.delete_question(question_id)
    flash("Question supprimée")
    return redirect(url_for("admin.quiz_list"))


@admin_bp.route("/quiz/<int:question_id>/toggle_active", methods=["POST"])
@login_required
def quiz_toggle_active(question_id):
    question = quiz_manager.get_question(question_id)
    if question is None:
        # v1.03 : element supprime entre-temps (page perimee, 2e onglet) -- evitait une erreur 500
        flash("Élément introuvable (déjà supprimé ?)")
        return redirect(url_for("admin.quiz_list"))
    quiz_manager.set_question_active(question_id, not question["active"])
    return redirect(url_for("admin.quiz_list"))


def _save_quiz_form(question_id=None):
    question_fr = request.form.get("question_fr", "").strip()
    choice_a = request.form.get("choice_a", "").strip()
    choice_b = request.form.get("choice_b", "").strip()
    choice_c = request.form.get("choice_c", "").strip()
    correct_choice = request.form.get("correct_choice", "a")
    explanation = request.form.get("explanation", "").strip() or None
    source = request.form.get("source", "").strip() or None
    active = request.form.get("active") == "on"

    if question_id is None:
        quiz_manager.create_question(question_fr, choice_a, choice_b, choice_c, correct_choice, explanation, source)
    else:
        quiz_manager.update_question(
            question_id, question_fr, choice_a, choice_b, choice_c, correct_choice, explanation, source, active
        )


# --- Médiathèque globale (v0.2) -----------------------------------------------

# v0.6 : endpoint de service (media_object_image, etc. definis dans app.py)
# + extensions considerees "image"/"audio" pour choisir le type d'apercu --
# reprend ALLOWED_IMAGE_EXTENSIONS/ALLOWED_AUDIO_EXTENSIONS de config.py.
_MEDIATHEQUE_ENDPOINTS = {
    "object_image": "media_object_image",
    "object_audio": "media_object_audio",
    "object_drawing": "media_object_drawing",
    "library": "media_library_file",
    "branding": "media_branding_file",
}


def _mediatheque_preview_kind(filename):
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext in config.ALLOWED_IMAGE_EXTENSIONS:
        return "image"
    if ext in config.ALLOWED_AUDIO_EXTENSIONS:
        return "audio"
    if ext in {"mp4", "webm", "mov"}:
        return "video"
    return "other"


@admin_bp.route("/mediatheque")
@login_required
def mediatheque():
    items = mediatheque_manager.scan_media()
    disk = mediatheque_manager.disk_usage()
    nb_orphans = len([m for m in items if not m["used"]])
    for item in items:
        item["url"] = url_for(_MEDIATHEQUE_ENDPOINTS[item["key"]], filename=item["filename"])
        item["preview_kind"] = _mediatheque_preview_kind(item["filename"])
    return render_template(
        "admin/mediatheque.html",
        items=items,
        disk=disk,
        nb_orphans=nb_orphans,
        format_bytes=mediatheque_manager.format_bytes,
    )


@admin_bp.route("/mediatheque/browse")
@login_required
def mediatheque_browse():
    """v0.6 : alimente le sélecteur « choisir dans la médiathèque » (JS,
    voir static/js/admin.js) affiché a cote des champs d'upload -- une
    catégorie a la fois (meme decoupage que scan_media()/delete_file()),
    pour rester coherent avec le dossier ou le fichier choisi sera reellement
    utilise (pas de copie entre dossiers)."""
    key = request.args.get("key", "")
    endpoint = _MEDIATHEQUE_ENDPOINTS.get(key)
    items = [item for item in mediatheque_manager.scan_media() if item["key"] == key] if endpoint else []
    for item in items:
        item["url"] = url_for(endpoint, filename=item["filename"])
        item["preview_kind"] = _mediatheque_preview_kind(item["filename"])
    return jsonify({"items": items})


@admin_bp.route("/mediatheque/delete", methods=["POST"])
@login_required
def mediatheque_delete():
    key = request.form.get("key", "")
    filename = request.form.get("filename", "")
    try:
        mediatheque_manager.delete_file(key, filename)
        flash(f"Fichier « {filename} » supprimé.")
    except FileNotFoundError:
        flash(f"Fichier « {filename} » introuvable (déjà supprimé ?).")
    except ValueError as e:
        flash(f"Suppression impossible : {e}")
    return redirect(url_for("admin.mediatheque"))


# --- Configuration (v0.2) -----------------------------------------------------
#
# Regroupe tout ce qui n'est plus dans config.py/les variables d'environnement
# depuis la v0.2 : mot de passe, banniere (logo/croix), theme de couleur,
# mapping manette. Voir managers/settings_manager.py pour le stockage.
# v0.10 : HAT_ARROWS a demenage dans settings_manager.py (voir
# build_action_control_labels), partage avec le kiosque.


@admin_bp.route("/config")
@login_required
def config_home():
    """PIN, apparence, textes. v1.5 : manette, jeux & interface, diaporama
    sur des pages a part (config_maneta, config_jocs, config_diaporama)."""
    return render_template(
        "admin/config.html",
        branding=settings_manager.get_branding(),
        templates=settings_manager.TEMPLATES,
        kiosk_texts=settings_manager.get_kiosk_texts(),
        kiosk_text_fields=settings_manager.KIOSK_TEXT_FIELDS,
        sound_summary=_sound_summary(),
        wifi_summary=_wifi_summary(),
    )


def _sound_summary():
    """v1.7 : resume de la carte « Son » de Configuracion."""
    status = sound_manager.status()
    if not status["available"]:
        return "démo : géré par l'ordinateur" if config.DEMO_MODE else "à installer (Mesa a jorn)"
    current = status["current"]
    muted = sound_manager.get_settings()["muted"]
    where = f"{current['icon']} {current['label'].lower()}" if current else "sortie par défaut"
    return where + (" · coupé" if muted else "")


def _wifi_summary():
    if config.DEMO_MODE:
        return None
    try:
        status = wifi_manager.status()
    except Exception:  # noqa: BLE001 -- un resume ne doit jamais casser la page
        return "état inconnu"
    if not status.get("available"):
        return "indisponible"
    return f"connecté : {status['network']}" if status.get("connected") else "pas connecté"


@admin_bp.route("/config/maneta")
@login_required
def config_maneta():
    """v1.5 : Manèta & clavièr, un volet par jeu (avant : carte de config_home)."""
    input_bus = current_app.extensions["input_bus"]
    # v0.10 : libelles du controle reel de chaque action (voir
    # settings_manager.build_action_control_labels), aussi utilises par le kiosque.
    action_to_label, action_to_key = settings_manager.build_action_control_labels()
    return render_template(
        "admin/config_maneta.html",
        gamepad_actions=settings_manager.GAMEPAD_ACTIONS,
        action_to_label=action_to_label,
        action_to_key=action_to_key,
        pygame_available=input_bus.pygame_available,
        # v1.01 : texte saisi a la main par action, conflits de controle
        # partage, libelle technique actuel (indication dans le champ).
        action_label_overrides=settings_manager.get_action_label_overrides(),
        action_conflicts=settings_manager.build_action_conflicts(),
        kiosk_action_labels=settings_manager.build_kiosk_action_labels(),
        activity_control_sections=settings_manager.ACTIVITY_CONTROL_SECTIONS,
        gamepad_actions_by_key={entry["action"]: entry for entry in settings_manager.GAMEPAD_ACTIONS},
    )


# --- v1.5 : Jòcs e interfàcia, Diaporama e velha -----------------------------------

def _game_labels():
    from managers.game_controller import MENU_ACTIVITIES
    return {a["id"]: a for a in MENU_ACTIVITIES}


@admin_bp.route("/config/jocs", methods=["GET", "POST"])
@login_required
def config_jocs():
    """Jeux proposes (actifs, ordre) et options du menu de la borne."""
    if request.method == "POST":
        order = [g for g in request.form.get("order", "").split(",") if g in settings_manager.GAME_IDS]
        hidden = [g for g in settings_manager.GAME_IDS if not request.form.get(f"show_{g}")]
        if len(hidden) == len(settings_manager.GAME_IDS):
            flash("Il faut garder au moins un jeu dans le menu.")
            return redirect(url_for("admin.config_jocs"))
        try:
            return_seconds = int(request.form.get("return_seconds", 20))
        except ValueError:
            return_seconds = 20
        settings_manager.set_ui_settings({
            "order": order or settings_manager.GAME_IDS,
            "hidden": hidden,
            "columns": request.form.get("columns") if request.form.get("columns") in settings_manager.UI_COLUMNS else "auto",
            "show_pose_banner": bool(request.form.get("show_pose_banner")),
            "show_diapo_icon": bool(request.form.get("show_diapo_icon")),
            "show_admin_icon": bool(request.form.get("show_admin_icon")),
            "show_numbers": bool(request.form.get("show_numbers")),
            "return_seconds": return_seconds if return_seconds in settings_manager.UI_RETURN_SECONDS else 20,
        })
        current_app.extensions["game_controller"].reload_settings()
        flash("Jeux et interface enregistrés : la borne est à jour.")
        return redirect(url_for("admin.config_jocs"))
    return render_template("admin/config_jocs.html", ui=settings_manager.get_ui_settings(), games=_game_labels(),
                           summaries=_game_summaries(), game_settings=settings_manager.get_game_settings(),
                           seconds_label=_seconds_label,
                           columns=settings_manager.UI_COLUMNS, return_choices=settings_manager.UI_RETURN_SECONDS)


# --- v1.8 : une rubrique par jeu (Configuracion > Jòcs > <jeu>) ---------------------

# Onglet Contenu (liste a remplir) et volet Manèta & clavièr de chaque jeu.
GAME_PAGES = {
    "troba_objecte": {"content": ("admin.objects_list", "Objets avec tag NFC"), "buttons": "troba"},
    "vertadier": {"content": ("admin.vertadier_list", "Mots"), "buttons": "vertadier"},
    "quiz_calandreta": {"content": ("admin.quiz_list", "Questions (1 et 2 joueurs)"), "buttons": "quiz"},
    "memoria": {"content": ("admin.labels_list", "Thèmes (étiquettes)"), "buttons": "memoria"},
    "escota_occitan": {"content": ("admin.escota_list", "Sons et vidéos"), "buttons": None},
    "anar_mai_luenh": {"content": ("admin.ressorsas_list", "Ressources (sites, médias, jeux…)"), "buttons": None},
    "calandreta_golut": {"content": ("admin.objects_list", "Objets avec un dessin pour les jeux"), "buttons": None},
    "que_ausisses": {"content": ("admin.objects_list", "Objets avec un son"), "buttons": None},
    "carta": {"content": ("admin.carta_points", "Lieux de la carte"), "buttons": None},
}


def _game_summaries():
    """Resume du contenu de chaque jeu, pour les cartes de Configuracion > Jòcs."""
    from managers import quiz_manager, vertadier_manager, village_manager
    tagged = len(object_manager.list_objects_with_tag(only_active=True))
    images = sum(1 for o in object_manager.list_objects(only_active=True) if o["image_filename"])
    words = len(vertadier_manager.list_words(only_active=True))
    questions = len(quiz_manager.list_questions(only_active=True))
    villages = len(village_manager.list_villages(only_active=True))
    from managers import carta_manager
    carta_manager.ensure_seeded()
    carta = carta_manager.summary()
    return {
        "carta": "{} lieu(x) sur la carte · {} type(s) jouable(s){}".format(
            carta["placed"], carta["playable"], f" · {carta['to_place']} à placer" if carta["to_place"] else ""),
        "troba_objecte": f"{tagged} objet(s) avec tag",
        "vertadier": f"{words} mot(s)",
        "quiz_calandreta": f"{questions} question(s)",
        "memoria": f"{len(_memoria_themes())} thème(s) · {villages} vilatge(s)",
        "escota_occitan": f"{escota_manager.counts()['active']} élément(s) actif(s)",
        "anar_mai_luenh": "{active} ressource(s) visible(s) · {vistas} fiche(s) vue(s) · {clics} lien(s) ouvert(s)".format(
            **ressorsas_manager.counts()),
        "calandreta_golut": f"{len(object_manager.list_game_drawings())} dessin(s) pour les jeux",
        "que_ausisses": "{} objet(s) avec son et image · {} avec son et tag".format(
            sum(1 for o in object_manager.list_objects(only_active=True) if o["audio_filename"] and o["image_filename"]),
            sum(1 for o in object_manager.list_objects_with_tag(only_active=True) if o["audio_filename"])),
    }


def _memoria_themes():
    """v1.8 : themes que proposera la tuile Memòria (meme calcul que le kiosque)."""
    return current_app.extensions["game_controller"]._memoria_themes(apply_event=False)


def _seconds_label(seconds):
    if not seconds:
        return "sans limite"
    if seconds < 60:
        return f"{seconds} s"
    return f"{seconds // 60} min" + (f" {seconds % 60}" if seconds % 60 else "")


@admin_bp.route("/config/jocs/<game_id>", methods=["GET", "POST"])
@login_required
def config_joc(game_id):
    games = _game_labels()
    if game_id not in games or game_id not in GAME_PAGES:
        abort(404)
    all_settings = settings_manager.get_game_settings()
    settings = all_settings.get(game_id)
    if request.method == "POST" and game_id == "calandreta_golut" and request.form.get("action") == "tick_drawings":
        # v1.91 : dessins transparents ajoutes sans cocher la case du jeu
        n = 0
        for o in object_manager.drawing_report():
            if o["status"] == "not_ticked":
                object_manager.set_drawing(o["id"], o["drawing"], True)
                n += 1
        flash(f"{n} dessin(s) ajouté(s) à Calandreta golut.")
        return redirect(url_for("admin.config_joc", game_id=game_id) + "#contenu")
    if request.method == "POST" and settings is not None:
        values = {"seconds": request.form.get("seconds"), "count": request.form.get("count")} if "seconds" in settings else {}
        if game_id == "quiz_calandreta":
            # v1.8 : la rubrique Quiz regle aussi le Duèl (« 2 jogadors »)
            duel = {}
            for key in ("seconds", "count"):
                try:
                    duel[key] = int(request.form.get(f"duel_{key}"))
                except (TypeError, ValueError):
                    pass
            settings_manager.set_game_settings("duel_occitan", duel)
        if game_id == "calandreta_golut":
            values = {"duration": request.form.get("duration"), "jump": bool(request.form.get("jump")),
                      "shield": bool(request.form.get("shield")),
                      "labels": _form_label_ids() if request.form.get("objects_mode") == "labels" else []}
        if game_id == "que_ausisses":
            values = {"count": request.form.get("count"), "mode": request.form.get("mode") or "images",
                      "labels": _form_label_ids() if request.form.get("objects_mode") == "labels" else [],
                      "word_seconds": request.form.get("word_seconds"), "hint": bool(request.form.get("hint")),
                      "double": bool(request.form.get("double")), "blanks": bool(request.form.get("blanks"))}
        if game_id == "carta":
            values = {"count": request.form.get("count"), "round_seconds": request.form.get("round_seconds")}
            for key in ("hint", "double", "petits", "partners", "partners_diapo"):
                values[key] = bool(request.form.get(key))
        if game_id == "troba_objecte":
            values["skip"] = bool(request.form.get("skip"))
            values["hint"] = bool(request.form.get("hint"))
            values["labels"] = (_form_label_ids() if request.form.get("objects_mode") == "labels" else [])
        cleaned = {}
        for key, value in values.items():
            if key in ("seconds", "count", "duration", "word_seconds", "round_seconds"):
                try:
                    cleaned[key] = int(value)
                except (TypeError, ValueError):
                    continue
            else:
                cleaned[key] = value
        settings_manager.set_game_settings(game_id, cleaned)
        current_app.extensions["game_controller"].reload_settings()
        flash(f"Réglages de {games[game_id]['label_oc']} enregistrés : la borne est à jour.")
        return redirect(url_for("admin.config_joc", game_id=game_id))
    ui = settings_manager.get_ui_settings()
    page = GAME_PAGES[game_id]
    if game_id == "troba_objecte":
        seconds_choices, count_choices = settings_manager.TROBA_SECONDS_CHOICES, settings_manager.TROBA_COUNT_CHOICES
    else:
        seconds_choices, count_choices = settings_manager.QUESTION_SECONDS_CHOICES, settings_manager.QUESTION_COUNT_CHOICES
    return render_template(
        "admin/config_joc.html", game_id=game_id, game=games[game_id], settings=settings,
        enabled=game_id not in ui["hidden"], summary=_game_summaries()[game_id],
        content_endpoint=page["content"][0], content_label=page["content"][1], buttons_section=page["buttons"],
        seconds_choices=seconds_choices, count_choices=count_choices, seconds_label=_seconds_label,
        labels=label_manager.list_labels() if game_id in ("troba_objecte", "calandreta_golut", "que_ausisses") else [],
        drawing_report=object_manager.drawing_report() if game_id == "calandreta_golut" else [],
        golut_durations=settings_manager.GOLUT_DURATION_CHOICES, qa_counts=settings_manager.QA_COUNT_CHOICES,
        qa_seconds=settings_manager.QA_SECONDS_CHOICES,
        carta_counts=settings_manager.CARTA_COUNT_CHOICES, carta_seconds=settings_manager.CARTA_SECONDS_CHOICES,
        duel=all_settings["duel_occitan"] if game_id == "quiz_calandreta" else None,
        themes=_memoria_themes() if game_id == "memoria" else [],
        memoria_min=6,
        record_boards=[{"key": b, "label": records_manager.BOARD_LABELS[b],
                        "day": records_manager.top(b, "day"), "all": records_manager.top(b, "all")}
                       for b in records_manager.boards_for_setting(game_id)],
    )


@admin_bp.route("/config/jocs/<game_id>/records", methods=["POST"])
@login_required
def config_joc_records(game_id):
    """v1.8 : onglet Recòrds -- activer, diaporama, retirer, remettre a zero."""
    if game_id not in settings_manager.RECORD_GAMES:
        abort(404)
    action = request.form.get("action")
    boards = records_manager.boards_for_setting(game_id)
    if action == "settings":
        settings_manager.set_game_settings(game_id, {"records": bool(request.form.get("records")),
                                                     "records_diapo": bool(request.form.get("records_diapo"))})
        current_app.extensions["game_controller"].reload_settings()
        flash("Recòrds enregistrés : la borne est à jour.")
    elif action == "delete":
        try:
            records_manager.delete(int(request.form.get("score_id", "")))
            flash("Recòrd retiré.")
        except ValueError:
            pass
    elif action in ("reset_day", "reset_all"):
        records_manager.reset(boards, "day" if action == "reset_day" else "all")
        flash("Recòrds du jour remis à zéro." if action == "reset_day" else "Tous les recòrds de ce jeu sont effacés.")
    resp = redirect(url_for("admin.config_joc", game_id=game_id))
    return resp


@admin_bp.route("/config/jocs/<game_id>/actiu", methods=["POST"])
@login_required
def config_joc_toggle(game_id):
    """Interrupteur marche / arret d'une carte de jeu."""
    if game_id not in settings_manager.GAME_IDS:
        abort(404)
    ui = settings_manager.get_ui_settings()
    hidden = [g for g in ui["hidden"] if g != game_id]
    if not request.form.get("enabled"):
        hidden.append(game_id)
    if len(hidden) == len(settings_manager.GAME_IDS):
        flash("Il faut garder au moins un jeu dans le menu.")
    else:
        settings_manager.set_ui_settings({"hidden": hidden})
        current_app.extensions["game_controller"].reload_settings()
    return redirect(request.form.get("next") or url_for("admin.config_jocs"))


@admin_bp.route("/config/diaporama", methods=["GET", "POST"])
@login_required
def config_diaporama():
    """Ecran de veille automatique, bandeau, animations du diaporama."""
    sm = settings_manager
    if request.method == "POST":
        def number(name, choices, default):
            try:
                value = int(request.form.get(name, default))
            except ValueError:
                return default
            return value if value in choices else default
        hours = []
        for i in range(2):
            start, end = request.form.get(f"hour_start_{i}", "").strip(), request.form.get(f"hour_end_{i}", "").strip()
            if start and end:
                hours.append([start, end])
        sm.set_diaporama_settings({
            "veille_auto": bool(request.form.get("veille_auto")),
            "veille_seconds": number("veille_seconds", sm.VEILLE_DELAYS, 600),
            "veille_hours_only": bool(request.form.get("veille_hours_only")),
            "veille_hours": hours,
            "banner": bool(request.form.get("banner")),
            "banner_oc": request.form.get("banner_oc", ""),
            "banner_fr": request.form.get("banner_fr", ""),
            "banner_position": request.form.get("banner_position") if request.form.get("banner_position") in ("bottom", "top") else "bottom",
            "transitions": request.form.getlist("transitions"),
            "order": "list" if request.form.get("order") == "list" else "random",
            "seconds": number("seconds", sm.DIAPORAMA_SECONDS, 8),
        })
        current_app.extensions["game_controller"].reload_settings()
        flash("Diaporama et veille enregistrés.")
        return redirect(url_for("admin.config_diaporama"))
    return render_template("admin/config_diaporama.html", d=sm.get_diaporama_settings(),
                           delays=sm.VEILLE_DELAYS, transitions=sm.DIAPORAMA_TRANSITIONS, seconds=sm.DIAPORAMA_SECONDS,
                           media=media_manager.list_media())


@admin_bp.route("/config/diaporama/affiches", methods=["POST"])
@login_required
def config_diaporama_posters():
    """v1.5 : cases « Plein écran (affiche) » de la liste des medias."""
    ids = [i for i in request.form.getlist("fullscreen") if i.isdigit()]
    media_manager.set_fullscreen(ids)
    current_app.extensions["game_controller"].reload_settings()
    flash("Réglage des photos enregistré.")
    return redirect(url_for("admin.config_diaporama"))


@admin_bp.route("/config/diaporama/voir", methods=["POST"])
@login_required
def config_diaporama_preview():
    current_app.extensions["game_controller"].go_to_veille()
    flash("Diaporama lancé sur la borne (n'importe quel bouton pour revenir au menu).")
    return redirect(url_for("admin.config_diaporama"))


@admin_bp.route("/config/password", methods=["POST"])
@login_required
def config_password():
    current_pin = request.form.get("current_pin", "")
    new_pin = request.form.get("new_pin", "").strip()
    confirm_pin = request.form.get("confirm_pin", "").strip()

    if current_pin != settings_manager.get_admin_pin():
        flash("Mot de passe actuel incorrect")
    elif not new_pin or not new_pin.isdigit():
        flash("Le nouveau code doit être composé uniquement de chiffres")
    elif new_pin != confirm_pin:
        flash("Les deux saisies du nouveau code ne correspondent pas")
    else:
        settings_manager.set_admin_pin(new_pin)
        flash("Mot de passe changé")
    return redirect(url_for("admin.config_home"))


@admin_bp.route("/config/branding", methods=["POST"])
@login_required
def config_branding():
    try:
        if "logo" in request.files and request.files["logo"].filename:
            filename = settings_manager.save_branding_upload(request.files["logo"])
            settings_manager.set_logo_filename(filename)
        else:
            existing = mediatheque_manager.resolve_existing(
                "branding", request.form.get("existing_logo_filename", "")
            )
            if existing:
                settings_manager.set_logo_filename(existing)
        if "crotz" in request.files and request.files["crotz"].filename:
            filename = settings_manager.save_branding_upload(request.files["crotz"])
            settings_manager.set_crotz_filename(filename)
        else:
            existing = mediatheque_manager.resolve_existing(
                "branding", request.form.get("existing_crotz_filename", "")
            )
            if existing:
                settings_manager.set_crotz_filename(existing)
    except ValueError as exc:
        flash(str(exc))
        return redirect(url_for("admin.config_home"))
    flash("Bannière mise à jour — recharge l'écran du kiosque pour la voir (touche F5, ou redémarre le service).")
    return redirect(url_for("admin.config_home"))


@admin_bp.route("/config/branding/reset", methods=["POST"])
@login_required
def config_branding_reset():
    """Revient au SVG genere par defaut (retire le logo/la croix personnalises,
    sans supprimer les fichiers deja uploades -- juste le reglage qui pointe
    dessus, plus simple et moins risque qu'une suppression de fichier)."""
    which = request.form.get("which")
    if which == "logo":
        settings_manager.set_logo_filename(None)
    elif which == "crotz":
        settings_manager.set_crotz_filename(None)
    flash("Repassé à l'image par défaut")
    return redirect(url_for("admin.config_home"))


@admin_bp.route("/config/theme", methods=["POST"])
@login_required
def config_theme():
    theme_key = request.form.get("theme")
    try:
        settings_manager.set_theme(theme_key)
        flash("Modèle d'interface changé — recharge l'écran du kiosque pour le voir (touche F5, ou redémarre le service).")
    except ValueError:
        flash("Modèle inconnu")
    return redirect(url_for("admin.config_home"))


@admin_bp.route("/config/texts", methods=["POST"])
@login_required
def config_texts():
    """v0.10 : enregistre les textes visiteur personnalises (ecran d'accueil +
    menu). Un champ laisse vide revient a son texte par defaut -- voir
    settings_manager.set_kiosk_texts()."""
    texts = {
        field["key"]: request.form.get(field["key"], "")
        for field in settings_manager.KIOSK_TEXT_FIELDS
    }
    settings_manager.set_kiosk_texts(texts)
    flash("Textes du kiosque mis à jour — recharge l'écran du kiosque pour les voir (touche F5, ou redémarre le service).")
    return redirect(url_for("admin.config_home"))


@admin_bp.route("/config/action_labels", methods=["POST"])
@login_required
def config_action_labels():
    """v1.01 (signale par Fabien) : enregistre les libelles saisis a la main
    (un par action, ex. "A", "Select"...) qui remplacent desormais le
    libelle technique auto-calcule affiche dans les jeux -- utile quand la
    manette physique de Fabien n'affiche pas les memes textes que ceux
    devinés par le code (numero de bouton pygame, code d'axe...). Un champ
    laisse vide revient au libelle technique automatique."""
    overrides = {
        entry["action"]: request.form.get(entry["action"], "")
        for entry in settings_manager.GAMEPAD_ACTIONS
    }
    settings_manager.set_action_label_overrides(overrides)
    flash("Textes de bouton mis à jour — recharge l'écran du kiosque pour les voir (touche F5, ou redémarre le service).")
    return redirect(url_for("admin.config_maneta"))


# --- Configuration manette (v0.2) ---------------------------------------------

@admin_bp.route("/config/gamepad/listen/<action>", methods=["POST"])
@login_required
def gamepad_listen(action):
    input_bus = current_app.extensions["input_bus"]
    if not input_bus.pygame_available:
        return jsonify({"error": "aucune manette/pygame disponible sur cette machine"}), 400
    input_bus.begin_capture()
    return jsonify({"ok": True, "action": action})


@admin_bp.route("/config/gamepad/status")
@login_required
def gamepad_status():
    """Interrogee en boucle par la page pendant l'ecoute, meme principe que
    pair_tag_status() pour l'association de tags NFC.

    v0.4 : `captured` est desormais un dict {"kind": "button"|"hat"|"axis",
    ...} (ou None tant que rien n'est capture) au lieu d'un simple indice de
    bouton -- voir InputBus.poll_capture()."""
    input_bus = current_app.extensions["input_bus"]
    captured, still_capturing = input_bus.poll_capture()
    return jsonify({"captured": captured, "capturing": still_capturing})


@admin_bp.route("/config/gamepad/cancel", methods=["POST"])
@login_required
def gamepad_cancel():
    current_app.extensions["input_bus"].cancel_capture()
    return jsonify({"ok": True})


@admin_bp.route("/config/gamepad/assign", methods=["POST"])
@login_required
def gamepad_assign():
    """v0.4 : gere desormais les trois mecanismes (bouton/hat/axe) -- le
    formulaire cache envoie `kind` en plus de `action`, et les champs
    correspondant au type captu re (voir templates/admin/config.html)."""
    action = request.form.get("action")
    kind = request.form.get("kind")
    valid_actions = {a["action"] for a in settings_manager.GAMEPAD_ACTIONS}

    captured = None
    if action in valid_actions:
        if kind == "button":
            button_raw = request.form.get("button", "")
            if button_raw.isdigit():
                captured = {"kind": "button", "button": int(button_raw)}
        elif kind == "hat":
            hat_x = request.form.get("hat_x", "")
            hat_y = request.form.get("hat_y", "")
            if hat_x.lstrip("-").isdigit() and hat_y.lstrip("-").isdigit():
                captured = {"kind": "hat", "value": [int(hat_x), int(hat_y)]}
        elif kind == "axis":
            axis_raw = request.form.get("axis", "")
            sign_raw = request.form.get("sign", "")
            if axis_raw.lstrip("-").isdigit() and sign_raw.lstrip("-").isdigit():
                captured = {"kind": "axis", "axis": int(axis_raw), "sign": int(sign_raw)}

    if captured is None:
        flash("Assignation invalide")
        return redirect(url_for("admin.config_maneta"))

    button_map, hat_map, axis_map = settings_manager.assign_gamepad_control(action, captured)
    input_bus = current_app.extensions["input_bus"]
    input_bus.set_button_map(button_map)
    input_bus.set_hat_map(hat_map)
    input_bus.set_axis_map(axis_map)
    flash("Contrôle manette assigné")
    return redirect(url_for("admin.config_maneta"))


# --- Configuration clavier (v0.8) ----------------------------------------------
#
# Independant de la manette (voir settings_manager.py, section "Mapping
# clavier") : les deux coexistent, jamais l'un ne remplace l'autre. La
# capture de la touche se fait entierement cote navigateur (un ecouteur
# "keydown", voir templates/admin/config.html) -- ces routes se contentent
# d'enregistrer la touche deja capturee, pas de polling serveur necessaire
# contrairement a /config/gamepad/status.

@admin_bp.route("/config/keyboard/assign", methods=["POST"])
@login_required
def config_keyboard_assign():
    action = request.form.get("action", "")
    key = request.form.get("key", "")
    valid_actions = {a["action"] for a in settings_manager.GAMEPAD_ACTIONS}
    if action not in valid_actions or not key:
        flash("Assignation clavier invalide")
        return redirect(url_for("admin.config_maneta"))
    settings_manager.assign_keyboard_key(action, key)
    flash("Touche clavier assignée")
    return redirect(url_for("admin.config_maneta"))


@admin_bp.route("/config/keyboard/demo_defaults", methods=["POST"])
@login_required
def config_keyboard_demo_defaults():
    """v1.2 (demo) : remet le mapping clavier par defaut de la demo."""
    if not config.DEMO_MODE:
        return redirect(url_for("admin.config_maneta"))
    settings_manager.set_gamepad_key_map(settings_manager.DEMO_KEY_MAP)
    flash("Touches par défaut de la démo rétablies")
    return redirect(url_for("admin.config_maneta"))


@admin_bp.route("/config/keyboard/unassign", methods=["POST"])
@login_required
def config_keyboard_unassign():
    action = request.form.get("action", "")
    valid_actions = {a["action"] for a in settings_manager.GAMEPAD_ACTIONS}
    if action in valid_actions:
        settings_manager.unassign_keyboard_key(action)
        flash("Touche clavier retirée")
    return redirect(url_for("admin.config_maneta"))


# --- Exportar / Importar (v1.2) ----------------------------------------------
# Extraire le contenu saisi a la main (typiquement dans la version de demo)
# pour le reimplanter dans une autre installation (typiquement la borne).
# Voir managers/content_transfer.py pour le format.

# --- v1.6 : actions groupees des listes (static/js/list-tools.js) ------------------
# Activer / desactiver / supprimer plusieurs elements d'un coup. Avant une
# suppression, sauvegarde complete du contenu (comme un import « Remplacer ») ;
# les fichiers (images, sons, photos) qui ne servent plus a rien sont effaces.

def _bulk_ids():
    ids = []
    for value in request.form.getlist("ids"):
        if value.isdigit() and int(value) not in ids:
            ids.append(int(value))
    return ids


def _remove_unused_file(folder, filename, references):
    """Efface folder/filename si plus aucune ligne n'y fait reference.
    references : liste de (table, colonne)."""
    import os
    if not filename:
        return
    from db.database import get_db
    db = get_db()
    for table, column in references:
        if db.execute(f"SELECT 1 FROM {table} WHERE {column} = ? LIMIT 1", (filename,)).fetchone():
            return
    path = os.path.join(folder, os.path.basename(filename))
    try:
        os.remove(path)
    except OSError:
        pass


def _bulk(list_endpoint, noun, get, set_active, delete, extra=None, backup=True):
    ids = _bulk_ids()
    action = request.form.get("action")
    rows = [row for row in (get(i) for i in ids) if row is not None]
    if not rows:
        flash("Aucun élément sélectionné.")
        return redirect(url_for(list_endpoint))
    if action in ("activate", "deactivate"):
        for row in rows:
            set_active(row["id"], action == "activate")
        flash(f"{len(rows)} {noun} {'activé(s)' if action == 'activate' else 'désactivé(s)'}.")
    elif action == "delete":
        backup_name = None
        if backup:
            import os
            backup_name = os.path.basename(content_transfer.create_backup())
        for row in rows:
            delete(row)
        flash(f"{len(rows)} {noun} supprimé(s)." + (f" Sauvegarde faite avant : sauvegardes/{backup_name}" if backup_name else ""))
    elif extra and action in extra:
        extra[action](rows)
    else:
        flash("Action inconnue.")
    return redirect(url_for(list_endpoint))


@admin_bp.route("/objects/actions", methods=["POST"])
@login_required
def objects_bulk():
    def delete(row):
        admin_state = current_app.extensions["admin_state"]
        with admin_state["lock"]:
            if admin_state["pairing_object_id"] == row["id"]:
                admin_state["pairing_object_id"] = None
                admin_state["pairing_started_at"] = None
        object_manager.delete_object(row["id"])
        refs = [("objects", "image_filename")]
        _remove_unused_file(config.OBJECT_IMAGES_DIR, row["image_filename"], refs)
        _remove_unused_file(config.OBJECT_AUDIO_DIR, row["audio_filename"], [("objects", "audio_filename")])

    def label_action(add):
        def run(rows):
            value = request.form.get("label_id", "")
            label = label_manager.get_label(int(value)) if value.isdigit() else None
            if label is None:
                flash("Choisir une étiquette dans la liste.")
                return
            (label_manager.add_label if add else label_manager.remove_label)([r["id"] for r in rows], label["id"])
            flash(f"Étiquette « {label['name_oc']} » {'ajoutée à' if add else 'retirée de'} {len(rows)} objet(s).")
        return run

    def delete_and_files(row):
        delete(row)
        _remove_unused_file(config.OBJECT_DRAWINGS_DIR, row["drawing_filename"], [("objects", "drawing_filename")])

    return _bulk("admin.objects_list", "objet(s)", object_manager.get_object, object_manager.set_object_active,
                 delete_and_files, {"label_add": label_action(True), "label_remove": label_action(False)})


@admin_bp.route("/media/actions", methods=["POST"])
@login_required
def media_bulk_actions():
    def delete(row):
        media_manager.delete_media(row["id"])
        _remove_unused_file(config.MEDIA_LIBRARY_DIR, row["filename"], [("media_items", "filename")])

    def posters(on):
        def run(rows):
            from db.database import get_db
            db = get_db()
            images = [row for row in rows if row["media_type"] == "image"]
            db.executemany("UPDATE media_items SET fullscreen = ? WHERE id = ?", [(1 if on else 0, r["id"]) for r in images])
            db.commit()
            current_app.extensions["game_controller"].reload_settings()
            flash(f"{len(images)} photo(s) {'marquée(s) « affiche »' if on else 'redevenue(s) photo(s) ordinaire(s)'}.")
        return run

    return _bulk("admin.media_list", "média(s)", media_manager.get_media, media_manager.set_media_active, delete,
                 {"poster_on": posters(True), "poster_off": posters(False)})


@admin_bp.route("/vertadier/actions", methods=["POST"])
@login_required
def vertadier_bulk():
    return _bulk("admin.vertadier_list", "mot(s)", vertadier_manager.get_word, vertadier_manager.set_word_active,
                 lambda row: vertadier_manager.delete_word(row["id"]))


@admin_bp.route("/quiz/actions", methods=["POST"])
@login_required
def quiz_bulk():
    return _bulk("admin.quiz_list", "question(s)", quiz_manager.get_question, quiz_manager.set_question_active,
                 lambda row: quiz_manager.delete_question(row["id"]))


@admin_bp.route("/villages/actions", methods=["POST"])
@login_required
def villages_bulk():
    return _bulk("admin.villages_list", "vilatge(s)", village_manager.get_village, village_manager.set_village_active,
                 lambda row: village_manager.delete_village(row["id"]))


@admin_bp.route("/jocs/bibliotheca/actions", methods=["POST"])
@login_required
def jocs_library_bulk():
    # Les jeux ne sont jamais dans les sauvegardes (fichiers fournis par
    # l'ecole) : suppression definitive, annoncee dans la confirmation.
    return _bulk("admin.jocs_library", "jeu(x)", rom_manager.get_rom, rom_manager.set_active,
                 lambda row: rom_manager.delete_rom(row["id"]), backup=False)


# --- Statistiques d'utilisation (v1.4) -----------------------------------------
# Voir managers/stats_manager.py et docs/cahier-des-charges-statistiques.md.

STATS_PERIODS = [("jorn", "Aujourd'hui"), ("7", "7 jours"), ("30", "30 jours"), ("tot", "Tout")]


def _stats_period():
    name = request.args.get("periode", "7")
    if name.startswith("ev") and name[2:].isdigit():
        # v1.92 : statistiques d'un evenement (ses dates)
        from managers import event_manager
        event = event_manager.get(int(name[2:]))
        if event:
            fmt = event_manager.FMT
            return (name, datetime.datetime.strptime(event["starts_at"], fmt),
                    datetime.datetime.strptime(event["ends_at"], fmt), f"événement « {event['name']} »")
    if name not in dict(STATS_PERIODS):
        name = "7"
    start, end, label = stats_manager.period(name)
    return name, start, end, label


@admin_bp.route("/estadisticas")
@login_required
def stats_overview():
    name, start, end, label = _stats_period()
    return render_template("admin/stats.html", periode=name, periods=STATS_PERIODS, period_label=label,
                           data=stats_manager.overview(start, end), groups=stats_manager.GROUPS,
                           activities=stats_manager.ACTIVITIES, today=datetime.date.today())


@admin_bp.route("/estadisticas/jorn")
@login_required
def stats_day():
    try:
        date = datetime.date.fromisoformat(request.args.get("data", ""))
    except ValueError:
        date = datetime.date.today()
    return render_template("admin/stats_jorn.html", date=date, data=stats_manager.day(date),
                           previous=date - datetime.timedelta(days=1), next=date + datetime.timedelta(days=1),
                           is_today=date >= datetime.date.today(), groups=stats_manager.GROUPS,
                           today_year=datetime.date.today().year)


@admin_bp.route("/estadisticas/joc/<activity>")
@login_required
def stats_activity(activity):
    if activity not in stats_manager.ACTIVITIES:
        abort(404)
    name, start, end, label = _stats_period()
    return render_template("admin/stats_joc.html", activity=activity, periode=name, periods=STATS_PERIODS,
                           period_label=label, data=stats_manager.activity_detail(activity, start, end),
                           activities=stats_manager.ACTIVITIES)


@admin_bp.route("/estadisticas/export.csv")
@login_required
def stats_export():
    name, start, end, _ = _stats_period()
    content = stats_manager.export_csv(start, end)
    return current_app.response_class(
        content.encode("utf-8"), mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=maleta-statistiques-{name}-{datetime.date.today()}.csv"})


@admin_bp.route("/estadisticas/esfacar", methods=["POST"])
@login_required
def stats_reset():
    name = stats_manager.reset(current_app.extensions["game_controller"].stats)
    flash(f"Statistiques effacées. Une copie du journal a été gardée : sauvegardes/{name}")
    return redirect(url_for("admin.stats_overview"))


# --- Mise a jour depuis GitHub (v1.37, borne) -----------------------------------
# Voir managers/update_manager.py et maj/maleta-maj.py.

@admin_bp.route("/maj")
@login_required
def update_page():
    if config.DEMO_MODE:
        return redirect(url_for("admin.dashboard"))
    return render_template(
        "admin/maj.html",
        check=session.pop("update_check", None),
        installer=update_manager.installer_available(),
        state=update_manager.read_state(),
        log=update_manager.read_log(),
        release_url=update_manager.release_url(),
    )


@admin_bp.route("/maj/verificar", methods=["POST"])
@login_required
def update_check():
    try:
        session["update_check"] = update_manager.check()
    except update_manager.UpdateError as exc:
        session["update_check"] = {"error": str(exc)}
    return redirect(url_for("admin.update_page"))


@admin_bp.route("/maj/installar", methods=["POST"])
@login_required
def update_install():
    if config.DEMO_MODE:
        return redirect(url_for("admin.dashboard"))
    try:
        backup = update_manager.launch()
        flash(f"Mise à jour lancée (contenu sauvegardé : {backup}). La borne redémarre l'appli à la fin.")
    except update_manager.UpdateError as exc:
        flash(f"Mise à jour impossible : {exc}")
    return redirect(url_for("admin.update_page"))


@admin_bp.route("/maj/estat")
@login_required
def update_state():
    return jsonify({"version": config.APP_VERSION, "state": update_manager.read_state(),
                    "log": update_manager.read_log(15)})


@admin_bp.route("/transfer")
@login_required
def transfer():
    current = content_transfer.summarize(content_transfer.build_counts())
    return render_template(
        "admin/transfer.html",
        sections=content_transfer.SECTIONS,
        current=current,
        report=None,
    )


@admin_bp.route("/transfer/export")
@login_required
def transfer_export():
    filename, payload = content_transfer.build_export(
        include_media=request.args.get("media", "1") == "1",
        include_settings=request.args.get("settings", "1") == "1",
    )
    return send_file(
        io.BytesIO(payload), mimetype="application/zip",
        as_attachment=True, download_name=filename,
    )


@admin_bp.route("/transfer/templates")
@login_required
def transfer_templates():
    """v1.21 : modeles CSV vides, pour ecrire le contenu dans un tableur."""
    filename, payload = content_transfer.build_csv_templates()
    return send_file(
        io.BytesIO(payload), mimetype="application/zip",
        as_attachment=True, download_name=filename,
    )


@admin_bp.route("/transfer/import", methods=["POST"])
@login_required
def transfer_import():
    """Un ou plusieurs fichiers : export complet (.zip / .json) et/ou CSV
    (v1.21, un fichier par type de contenu). Chaque fichier est importe a son
    tour, les rapports sont additionnes."""
    uploads = [f for f in request.files.getlist("bundle") if f and f.filename]
    if not uploads:
        flash("Choisis d'abord un fichier d'export (.zip) ou des fichiers CSV.")
        return redirect(url_for("admin.transfer"))
    sections = [s["name"] for s in content_transfer.SECTIONS if request.form.get(f"section_{s['name']}")]
    if request.form.get("section_events"):
        sections.append("events")  # v1.92
    if request.form.get("section_carta"):
        sections.append("carta")  # v1.94
    if request.form.get("section_ressorsas"):
        sections.append("ressorsas")  # v1.98
    if not sections and not request.form.get("settings"):
        flash("Coche au moins une section à importer.")
        return redirect(url_for("admin.transfer"))
    csv_section = request.form.get("csv_type") or None
    if csv_section not in content_transfer.SECTIONS_BY_NAME:
        csv_section = None

    mode = request.form.get("mode", "merge")
    # v1.22 : tous les fichiers sont LUS avant de rien modifier. En mode
    # "Remplacer", un seul fichier illisible annule tout l'import (rien n'est
    # efface) ; en mode "Ajouter", les autres fichiers sont quand meme importes.
    bundles, errors = [], []
    for upload in uploads:
        try:
            data, archive = content_transfer.read_upload(upload.filename, upload.read(), csv_section)
        except content_transfer.ImportError_ as exc:
            errors.append(f"{upload.filename} non importé : {exc}")
            continue
        bundles.append((upload.filename, data, archive))
    if errors and mode == "replace":
        flash("Import annulé, rien n'a été effacé : " + " — ".join(errors))
        return redirect(url_for("admin.transfer"))

    report = content_transfer.import_bundles(
        bundles, sections,
        mode=mode,
        import_settings=bool(request.form.get("settings")),
        import_tags=bool(request.form.get("tags")),
    )
    report["warnings"][:0] = errors
    bundle_info = None
    for _, data, _ in bundles:
        if data.get("source") != "csv":
            bundle_info = {
                "app_version": data.get("app_version"),
                "source": data.get("source"),
                "exported_at": data.get("exported_at"),
            }
    return render_template(
        "admin/transfer.html",
        sections=content_transfer.SECTIONS,
        current=content_transfer.summarize(content_transfer.build_counts()),
        report=report,
        bundle_info=bundle_info,
        imported_files=[u.filename for u in uploads],
    )


# --- Jòcs amagats (v1.3) ------------------------------------------------------
# Jeux absents du menu des visiteurs, lances uniquement d'ici : competition
# aprene et centre de jòcs (emulateur NES / Super NES / Mega Drive / Atari 2600, borne seulement).
# Voir managers/hidden_games.py et docs/cahier-des-charges-jocs-amagats.md.

@admin_bp.route("/jocs")
@login_required
def jocs():
    controller = current_app.extensions["game_controller"]
    roms_count = rom_manager.counts()
    controls = rom_manager.get_controls()
    return render_template(
        "admin/jocs.html",
        aprene=hidden_games.get_aprene_settings(),
        running=controller.external_status(),
        roms_count=roms_count,
        roms_total=sum(roms_count.values()),
        systems=rom_manager.SYSTEMS,
        diagnostic=rom_manager.get_diagnostic(),
        audio_sync=rom_manager.get_audio_sync(),
        players_with_pad=[p for p in rom_manager.PLAYERS
                          if any(v["pad"] for v in controls["nes"][str(p)].values())],
        arcade=settings_manager.get_arcade_settings(),
        arcade_minutes=settings_manager.ARCADE_MINUTES_CHOICES,
        pinned_roms=[r for r in rom_manager.list_roms() if r["id"] in settings_manager.get_arcade_settings()["roms"]],
    )


@admin_bp.route("/jocs/menu", methods=["POST"])
@login_required
def jocs_menu():
    """v1.8 : arcade epinglee -- tuiles du menu (jeux retro, aprene) et duree max."""
    action = request.form.get("action")
    arcade = settings_manager.get_arcade_settings()
    if action == "aprene":
        settings_manager.set_arcade_settings(aprene=bool(request.form.get("pinned")))
    elif action == "max":
        settings_manager.set_arcade_settings(max_minutes=request.form.get("max_minutes"))
    elif action == "rom":
        try:
            rom_id = int(request.form.get("rom_id", ""))
        except ValueError:
            abort(400)
        roms = [r for r in arcade["roms"] if r != rom_id]
        if request.form.get("pinned"):
            roms.append(rom_id)
        settings_manager.set_arcade_settings(roms=roms)
    current_app.extensions["game_controller"].reload_settings()
    flash("Menu de la borne mis à jour.")
    target = request.form.get("next") or url_for("admin.jocs")
    return redirect(target if target.startswith("/admin/") else url_for("admin.jocs"))


@admin_bp.route("/jocs/aprene", methods=["POST"])
@login_required
def jocs_aprene_save():
    try:
        hidden_games.set_aprene_settings(
            request.form.get("url"), request.form.get("login"), request.form.get("password"),
            bool(request.form.get("gamepad")),
        )
        flash("Réglages aprene enregistrés")
    except ValueError as exc:
        flash(str(exc))
    return redirect(url_for("admin.jocs"))


@admin_bp.route("/jocs/aprene/tester", methods=["POST"])
@login_required
def jocs_aprene_test():
    step, message = hidden_games.check_aprene(hidden_games.get_aprene_settings()["url"])
    flash(message or "aprene répond : connexion internet OK.")
    return redirect(url_for("admin.jocs"))


@admin_bp.route("/jocs/aprene/lancar", methods=["POST"])
@login_required
def jocs_aprene_start():
    hidden_games.start_aprene(current_app._get_current_object())
    flash("aprene se lance sur l'écran de la borne (Échap deux fois pour revenir).")
    return redirect(url_for("admin.jocs"))


@admin_bp.route("/jocs/lancar", methods=["POST"])
@login_required
def jocs_centre_start():
    if config.DEMO_MODE:
        return redirect(url_for("admin.jocs"))
    hidden_games.start_jocs(current_app._get_current_object())
    flash("Centre de jòcs lancé sur l'écran de la borne (Échap pour revenir).")
    return redirect(url_for("admin.jocs"))


@admin_bp.route("/jocs/arrestar", methods=["POST"])
@login_required
def jocs_stop():
    current_app.extensions["game_controller"].stop_external()
    flash("Jeu arrêté : la borne revient au menu.")
    return redirect(url_for("admin.jocs"))


@admin_bp.route("/jocs/bibliotheca", methods=["GET", "POST"])
@login_required
def jocs_library():
    if config.DEMO_MODE:
        return redirect(url_for("admin.jocs"))
    if request.method == "POST":
        files = [f for f in request.files.getlist("files") if f and f.filename]
        images = [f for f in files if rom_manager.is_cover_file(f.filename)]
        added_ids, refused = [], []
        for file_storage in files:
            if any(file_storage is image for image in images):
                continue
            try:
                added_ids.append(rom_manager.add_rom_upload(file_storage))
            except ValueError as exc:
                refused.append(str(exc))
        # v1.33 : jaquettes envoyees avec les jeux (meme nom de fichier).
        covers = 0
        for image in images:
            try:
                if rom_manager.match_cover_upload(image, added_ids):
                    covers += 1
                else:
                    refused.append(f"{image.filename} : aucun jeu du même nom pour cette jaquette")
            except ValueError as exc:
                refused.append(f"{image.filename} : {exc}")
        message = f"{len(added_ids)} jeu(x) ajouté(s)." if added_ids else "Aucun jeu ajouté."
        if covers:
            message += f" {covers} jaquette(s) associée(s)."
        if refused:
            message += " Refusé(s) : " + " ; ".join(refused)
        if added_ids and rom_manager.get_covers_auto():
            current_app.extensions["cover_search"].start(added_ids)
        flash(message)
        return redirect(url_for("admin.jocs_library"))
    return render_template("admin/jocs_bibliotheca.html", roms=rom_manager.list_roms(), systems=rom_manager.SYSTEMS,
                           pinned=settings_manager.get_arcade_settings()["roms"],
                           cover_search=current_app.extensions["cover_search"].status(),
                           covers_auto=rom_manager.get_covers_auto())


@admin_bp.route("/jocs/bibliotheca/jaquettes", methods=["POST"])
@login_required
def jocs_library_covers():
    """v1.33 : recherche des jaquettes manquantes sur Internet."""
    if config.DEMO_MODE:
        return redirect(url_for("admin.jocs"))
    if "covers_auto" in request.form:
        rom_manager.set_covers_auto(request.form.get("covers_auto") == "1")
        flash("Réglage enregistré")
    elif current_app.extensions["cover_search"].start():
        flash("Recherche des jaquettes lancée (quelques secondes, rechargez la page).")
    else:
        flash("Une recherche est déjà en cours.")
    return redirect(url_for("admin.jocs_library"))


@admin_bp.route("/jocs/bibliotheca/<int:rom_id>", methods=["POST"])
@login_required
def jocs_library_edit(rom_id):
    try:
        cover = None
        if "cover" in request.files and request.files["cover"].filename:
            cover = rom_manager.save_cover(request.files["cover"])
        rom_manager.update_rom(
            rom_id, request.form.get("title"), request.form.get("players"),
            bool(request.form.get("active")), cover_filename=cover,
            clear_cover=bool(request.form.get("remove_cover")),
            system=request.form.get("system") or None,
        )
        flash("Jeu enregistré")
    except ValueError as exc:
        flash(str(exc))
    return redirect(url_for("admin.jocs_library"))


@admin_bp.route("/jocs/bibliotheca/<int:rom_id>/supprimir", methods=["POST"])
@login_required
def jocs_library_delete(rom_id):
    rom_manager.delete_rom(rom_id)
    flash("Jeu supprimé (fichier compris)")
    return redirect(url_for("admin.jocs_library"))


@admin_bp.route("/jocs/diagnostic", methods=["POST"])
@login_required
def jocs_diagnostic():
    rom_manager.set_diagnostic(bool(request.form.get("diagnostic")))
    return redirect(url_for("admin.jocs"))


@admin_bp.route("/jocs/son", methods=["POST"])
@login_required
def jocs_audio_sync():
    rom_manager.set_audio_sync(bool(request.form.get("audio_sync")))
    return redirect(url_for("admin.jocs"))


@admin_bp.route("/jocs/maneta")
@login_required
def jocs_controls():
    """v1.34 : une console a la fois (menu deroulant) + combinaison de sortie."""
    if config.DEMO_MODE:
        return redirect(url_for("admin.jocs"))
    system = request.args.get("console")
    if system not in rom_manager.SYSTEMS:
        system = next(iter(rom_manager.SYSTEMS))
    return render_template(
        "admin/jocs_maneta.html",
        system=system,
        controls=rom_manager.get_controls(),
        buttons=rom_manager.BUTTONS,
        six_buttons=rom_manager.get_six_buttons(),
        six_names=rom_manager.SIX_BUTTONS,
        systems=rom_manager.SYSTEMS,
        players=rom_manager.PLAYERS,
        quit_combo=rom_manager.get_quit_combo(),
        quit_combo_label=rom_manager.quit_combo_label(),
        quit_holds=rom_manager.QUIT_HOLDS,
    )


@admin_bp.route("/jocs/maneta/sortida", methods=["POST"])
@login_required
def jocs_controls_quit():
    """v1.34 : combinaison de sortie -- duree, suppression, ou capture sur la
    borne (comme les boutons : la manette est branchee sur la borne)."""
    data = request.get_json(silent=True) or request.form
    capture = current_app.extensions["pad_capture"]
    try:
        if data.get("action") == "capture":
            capture.arm_combo()
            current_app.extensions["socketio"].emit("pad_capture", {"seconds": capture.TIMEOUT, "combo": True},
                                                     namespace="/kiosk")
            return jsonify({"ok": True, "seconds": capture.TIMEOUT})
        if data.get("action") == "clear":
            rom_manager.set_quit_combo(buttons=[])
        elif data.get("action") == "default":
            rom_manager.set_quit_combo(buttons=rom_manager.DEFAULT_QUIT_COMBO["buttons"],
                                       hold=rom_manager.DEFAULT_QUIT_COMBO["hold"])
        if data.get("hold") not in (None, ""):
            rom_manager.set_quit_combo(hold=data.get("hold"))
    except (ValueError, TypeError) as exc:
        if request.is_json:
            return jsonify({"ok": False, "error": str(exc)}), 400
        flash(str(exc))
    if request.is_json:
        return jsonify({"ok": True})
    return redirect(url_for("admin.jocs_controls", console=data.get("console")))


@admin_bp.route("/jocs/maneta/assignar", methods=["POST"])
@login_required
def jocs_controls_assign():
    """Touche clavier (capturee dans la page) ou effacement d'un reglage."""
    data = request.get_json(silent=True) or request.form
    try:
        rom_manager.set_control(data.get("system"), data.get("player"), data.get("button"),
                                data.get("kind"), (data.get("value") or "").strip())
    except (ValueError, TypeError) as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400
    return jsonify({"ok": True})


@admin_bp.route("/jocs/maneta/escotar", methods=["POST"])
@login_required
def jocs_controls_listen():
    """Bouton de manette : la capture est faite par le navigateur de la BORNE
    (ecran de la borne, ou cette page si elle y est ouverte) -- la page admin
    peut etre ouverte sur un PC distant, sans la manette."""
    data = request.get_json(silent=True) or {}
    capture = current_app.extensions["pad_capture"]
    try:
        capture.arm(data.get("system"), data.get("player"), data.get("button"))
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400
    current_app.extensions["socketio"].emit("pad_capture", {"seconds": capture.TIMEOUT}, namespace="/kiosk")
    return jsonify({"ok": True, "seconds": capture.TIMEOUT})


@admin_bp.route("/jocs/maneta/escotar/estat")
@login_required
def jocs_controls_listen_status():
    return jsonify(current_app.extensions["pad_capture"].status())


@admin_bp.route("/jocs/maneta/escotar/anullar", methods=["POST"])
@login_required
def jocs_controls_listen_cancel():
    current_app.extensions["pad_capture"].cancel()
    return jsonify({"ok": True})


@admin_bp.route("/jocs/maneta/defauts", methods=["POST"])
@login_required
def jocs_controls_reset():
    rom_manager.reset_controls()
    flash("Manette : valeurs par défaut rétablies")
    return redirect(url_for("admin.jocs_controls", console=request.form.get("console")))


@admin_bp.route("/jocs/maneta/sieis", methods=["POST"])
@login_required
def jocs_controls_six():
    rom_manager.set_six_buttons(bool(request.form.get("six")))
    return redirect(url_for("admin.jocs_controls", console="md"))



# --- Son (v1.7, Configuracion > Son) ----------------------------------------------
# managers/sound_manager.py (PipeWire). Un seul volume general, pas de maximum.

def _find_output(name):
    if not sound_manager.available():
        return None
    return next((o for o in sound_manager.list_outputs() if o["name"] == name), None)


@admin_bp.route("/config/son")
@login_required
def config_son():
    return render_template("admin/config_son.html", status=sound_manager.status(),
                           s=sound_manager.get_settings(),
                           video_sound=settings_manager.get_diaporama_settings()["video_sound"])


@admin_bp.route("/config/son/sortida", methods=["POST"])
@login_required
def config_son_output():
    try:
        output = _find_output(request.form.get("name", ""))
        if output is None:
            flash("Cette sortie n'est plus disponible (débranchée ?).")
        else:
            settings = sound_manager.set_settings({"output": output["name"]})
            sound_manager.select(output, settings)
            flash(f"Le son sort maintenant sur « {output['label']} » ({output['description']}).")
    except sound_manager.SoundError as exc:
        flash(f"Impossible de changer de sortie : {exc}")
    return redirect(url_for("admin.config_son"))


@admin_bp.route("/config/son/reglatges", methods=["POST"])
@login_required
def config_son_settings():
    """Formulaire de la page ; le curseur de volume l'envoie aussi en direct (fetch)."""
    live = request.headers.get("X-Requested-With") == "fetch"
    values = {}
    try:
        values["volume"] = max(0, min(100, int(request.form.get("volume", ""))))
    except ValueError:
        pass
    if not live:
        values["auto_headset"] = bool(request.form.get("auto_headset"))
        values["muted"] = bool(request.form.get("muted"))
        settings_manager.set_diaporama_settings({"video_sound": bool(request.form.get("video_sound"))})
        current_app.extensions["game_controller"].reload_settings()
    elif "muted" in request.form:
        values["muted"] = request.form.get("muted") == "1"
    settings = sound_manager.set_settings(values)
    error = None
    if sound_manager.available():
        try:
            sound_manager.apply_volume(settings)
        except sound_manager.SoundError as exc:
            error = str(exc)
    if live:
        return jsonify({"ok": error is None, "volume": settings["volume"], "muted": settings["muted"], "error": error})
    flash(f"Réglages du son enregistrés{'' if error is None else ' (borne : ' + error + ')'}.")
    return redirect(url_for("admin.config_son"))


@admin_bp.route("/config/son/test", methods=["POST"])
@login_required
def config_son_test():
    name = request.form.get("name", "")
    try:
        output = _find_output(name) if name else None
        if not sound_manager.available():
            flash("Le gestionnaire de son n'est pas installé sur la borne.")
        elif name and output is None:
            flash("Cette sortie n'est plus disponible (débranchée ?).")
        else:
            sound_manager.play_test(output)
            flash(f"Son de test joué{' sur « ' + output['label'] + ' »' if output else ''}.")
    except sound_manager.SoundError as exc:
        flash(f"Son de test impossible : {exc}")
    return redirect(url_for("admin.config_son"))


# --- Wi-Fi (v1.3, borne) ----------------------------------------------------------
# Pour aprene seulement (managers/wifi_manager.py, NetworkManager).

@admin_bp.route("/wifi")
@login_required
def wifi():
    if config.DEMO_MODE:
        return redirect(url_for("admin.config_home"))
    status = wifi_manager.status()
    networks, scan_error = [], None
    if status["available"]:
        try:
            networks = wifi_manager.scan(rescan=request.args.get("actualiser") == "1")
        except wifi_manager.WifiError as exc:
            scan_error = str(exc)
    return render_template(
        "admin/wifi.html", status=status, networks=networks, scan_error=scan_error,
        bars=wifi_manager.bars, selected=request.args.get("reseau", ""),
    )


@admin_bp.route("/wifi/connectar", methods=["POST"])
@login_required
def wifi_connect():
    ssid = request.form.get("ssid", "")
    try:
        wifi_manager.connect(ssid, request.form.get("password", ""), hidden=bool(request.form.get("hidden")))
        flash(f"Connectée à « {ssid} ».")
    except wifi_manager.WifiError as exc:
        flash(f"Connexion à « {ssid} » impossible : {exc}")
    return redirect(url_for("admin.wifi"))


@admin_bp.route("/wifi/oblidar", methods=["POST"])
@login_required
def wifi_forget():
    ssid = request.form.get("ssid", "")
    try:
        wifi_manager.forget(ssid)
        flash(f"Réseau « {ssid} » oublié.")
    except wifi_manager.WifiError as exc:
        flash(str(exc))
    return redirect(url_for("admin.wifi"))


@admin_bp.route("/wifi/desconnectar", methods=["POST"])
@login_required
def wifi_disconnect():
    try:
        wifi_manager.disconnect()
        flash("Wi-Fi déconnecté.")
    except wifi_manager.WifiError as exc:
        flash(str(exc))
    return redirect(url_for("admin.wifi"))


@admin_bp.route("/wifi/tester", methods=["POST"])
@login_required
def wifi_test():
    step, message = hidden_games.check_aprene(hidden_games.get_aprene_settings()["url"])
    flash(message or "Internet OK — aprene répond.")
    return redirect(url_for("admin.wifi"))


# --- v1.92 : Configuracion > Recòrds (tous les scores de la borne) -----------

def _records_filters(source):
    period = source.get("period") or "week"
    if period not in dict(records_manager.PERIODS):
        period = "week"
    game = source.get("game") or ""
    if game not in records_manager.BOARD_LABELS:
        game = ""
    start, end = source.get("from") or "", source.get("to") or ""
    event = _active_event()
    if str(source.get("event") or "").isdigit():
        from managers import event_manager
        event = event_manager.get(int(source["event"])) or event
        period = "event"
    day_from, day_to = records_manager.period_range(period, start, end, event)
    if period == "event" and not event:
        day_from = day_to = records_manager.today()
    return {"period": period, "game": game, "from": start, "to": end, "initials": (source.get("q") or "").strip()[:4],
            "day": source.get("day") or "", "games": [game] if game else None,
            "day_from": day_from, "day_to": day_to, "event": event}


def _active_event():
    """Evenement en cours (v1.92d) -- None tant qu'il n'y en a pas."""
    try:
        from managers import event_manager
        return event_manager.active()
    except ImportError:
        return None


def _records_args(f, **extra):
    args = {"period": f["period"], "game": f["game"] or None, "q": f["initials"] or None,
            "from": f["from"] or None, "to": f["to"] or None, "day": f["day"] or None}
    args.update(extra)
    return {k: v for k, v in args.items() if v}


@admin_bp.route("/records")
@login_required
def records_page():
    f = _records_filters(request.args)
    day_from, day_to = (f["day"], f["day"]) if f["day"] else (f["day_from"], f["day_to"])
    items, total = records_manager.search(f["games"], day_from, day_to, f["initials"])
    info = records_manager.summary(f["games"], f["day_from"], f["day_to"], f["initials"])
    if request.args.get("format") == "csv":
        everything, _ = records_manager.search(f["games"], day_from, day_to, f["initials"], limit=1000000)
        return current_app.response_class(
            records_manager.export_csv(everything), mimetype="text/csv",
            headers={"Content-Disposition": f"attachment; filename=records-{records_manager.today()}.csv"})
    return render_template(
        "admin/records.html", f=f, items=items, total=total, info=info,
        periods=records_manager.PERIODS, boards=records_manager.BOARDS,
        reset_count=records_manager.count(f["games"], f["day_from"], f["day_to"]),
        reset_count_all=records_manager.count(f["games"]),
        settings=records_manager.get_settings(), keep_choices=records_manager.KEEP_CHOICES,
        backups=records_manager.list_backups()[:5], args=_records_args(f),
        game_label=records_manager.BOARD_LABELS.get(f["game"], ""),
        csv_args=_records_args(f, format="csv"),
    )


@admin_bp.route("/records", methods=["POST"])
@login_required
def records_action():
    f = _records_filters(request.form)
    action = request.form.get("action")
    ids = [int(i) for i in request.form.getlist("ids") if str(i).isdigit()]
    if action == "delete_ids" and ids:
        n, name = records_manager.remove(ids=ids, reason="sélection")
        flash(f"{n} recòrd(s) retiré(s)." + (f" Sauvegarde : sauvegardes/{name}" if name else ""))
    elif action == "rename" and ids:
        n, letters = records_manager.rename(ids, request.form.get("initials"))
        flash(f"Initiales changées en « {letters} » pour {n} recòrd(s).")
    elif action == "delete_day":
        day = request.form.get("target_day", "")
        n, name = records_manager.remove(f["games"], day, day, reason=f"journée {day}")
        flash(f"Journée du {day} : {n} recòrd(s) supprimé(s)." + (f" Sauvegarde : sauvegardes/{name}" if name else ""))
    elif action == "reset":
        games = [request.form["reset_game"]] if request.form.get("reset_game") in records_manager.BOARD_LABELS else None
        if request.form.get("reset_scope") == "all":
            n, name = records_manager.remove(games, reason="remise à zéro (tout)")
        else:
            n, name = records_manager.remove(games, f["day_from"], f["day_to"], reason="remise à zéro (période)")
        flash(f"{n} recòrd(s) effacé(s)." + (f" Sauvegarde faite avant : sauvegardes/{name}" if name else ""))
    elif action == "restore":
        n = records_manager.restore(request.form.get("backup", ""))
        flash(f"{n} recòrd(s) remis depuis la sauvegarde.")
    elif action == "settings":
        try:
            keep = int(request.form.get("keep_days", ""))
        except ValueError:
            keep = None
        records_manager.set_settings(keep, records_manager.parse_banned(request.form.get("banned", "")))
        flash("Réglages des recòrds enregistrés.")
    f["day"] = ""
    return redirect(url_for("admin.records_page", **_records_args(f)))


# --- v1.92 : Configuracion > Eveniments ---------------------------------------

def _event_form_values(form):
    from managers import event_manager
    overrides = {}
    for game, key, _, _ in event_manager.OVERRIDE_FIELDS:
        value = form.get(f"ov_{game}_{key}", "")
        if value != "":
            overrides.setdefault(game, {})[key] = value
    for game, _ in event_manager.LABEL_GAMES:
        values = [v for v in form.getlist(f"lab_{game}") if v.isdigit()]
        if values:
            overrides.setdefault(game, {})["labels"] = [int(v) for v in values]
    # Memòria : themes et tailles proposes pendant l'evenement
    overrides["memoria"] = {"themes": form.getlist("mem_themes"), "sizes": form.getlist("mem_sizes")}
    return {
        "name": form.get("name"), "subtitle": form.get("subtitle"),
        "starts_at": form.get("starts_at"), "ends_at": form.get("ends_at"), "auto": form.get("auto"),
        "options": {
            "banner": form.get("banner"), "banner_text": form.get("banner_text"),
            "banner_color": form.get("banner_color"), "games": form.getlist("games"),
            "featured": form.get("featured"), "theme": form.get("theme"),
            "records": form.get("records"), "records_diapo": form.get("records_diapo"),
            "photos": form.get("photos"), "fin_text": form.get("fin_text"), "overrides": overrides,
        },
    }


def _events_refresh():
    current_app.extensions["game_controller"].refresh_event()


def _event_form(event, error=None):
    from managers import event_manager
    return render_template(
        "admin/event_form.html", event=event, error=error, games=event_manager.EVENT_GAMES,
        record_games=event_manager.RECORD_FEATURED, colors=event_manager.BANNER_COLORS,
        photo_modes=event_manager.PHOTO_MODES, templates=settings_manager.TEMPLATES,
        override_fields=event_manager.OVERRIDE_FIELDS, override_choices=event_manager.override_choices(),
        label_games=event_manager.LABEL_GAMES, labels=label_manager.list_labels(),
        memoria_themes=event_manager.memoria_theme_choices(), memoria_sizes=event_manager.MEMORIA_SIZES,
        seconds_label=_seconds_label, base_settings=settings_manager.get_game_settings(),
        date_label=event_manager.date_label(event) if event.get("starts_at") and event.get("ends_at") else "",
    ), (400 if error else 200)


@admin_bp.route("/eveniments")
@login_required
def events_page():
    from managers import event_manager
    events = event_manager.list_events()
    for event in events:
        if event["status"] != "upcoming":
            event["summary"] = event_manager.summary(event)
        event["date_label"] = event_manager.date_label(event)
    return render_template(
        "admin/events.html",
        active=[e for e in events if e["status"] == "active"],
        upcoming=[e for e in events if e["status"] == "upcoming"],
        past=sorted((e for e in events if e["status"] == "past"), key=lambda e: e["starts_at"], reverse=True),
        game_labels=dict(event_manager.EVENT_GAMES),
    )


@admin_bp.route("/eveniments/nou")
@login_required
def events_new():
    from managers import event_manager
    start = datetime.datetime.now().replace(minute=0, second=0, microsecond=0) + datetime.timedelta(days=1)
    start = start.replace(hour=10)
    event = dict(event_manager.DEFAULT_OPTIONS, id=None, name="", subtitle="", auto=1, logo_filename=None,
                 starts_at=start.strftime(event_manager.FMT),
                 ends_at=start.replace(hour=18).strftime(event_manager.FMT), status="upcoming", manual="")
    return _event_form(event)


@admin_bp.route("/eveniments/<int:event_id>")
@login_required
def events_edit(event_id):
    from managers import event_manager
    event = event_manager.get(event_id)
    if event is None:
        abort(404)
    return _event_form(event)


@admin_bp.route("/eveniments/enregistrar", methods=["POST"])
@login_required
def events_save():
    from managers import event_manager
    event_id = request.form.get("id", "")
    event_id = int(event_id) if event_id.isdigit() else None
    values = _event_form_values(request.form)
    try:
        logo = settings_manager.save_branding_upload(request.files.get("logo"))
    except ValueError as exc:
        logo, values["error"] = None, f"Logo refusé : {exc}"
    if logo:
        values["logo_filename"] = logo
    elif request.form.get("remove_logo"):
        values["logo_filename"] = None
    error = values.pop("error", None)
    saved_id = None
    if not error:
        saved_id, error = event_manager.save(values, event_id)
    if error:
        current = event_manager.get(event_id) if event_id else {}
        event = dict(current or {}, **{k: values[k] for k in ("name", "subtitle", "starts_at", "ends_at")})
        event.update(event_manager.clean_options(values["options"]))
        event.update(id=event_id, auto=1 if values["auto"] else 0, status=(current or {}).get("status", "upcoming"),
                     logo_filename=(current or {}).get("logo_filename"), manual=(current or {}).get("manual", ""))
        return _event_form(event, error)
    _events_refresh()
    flash("Événement enregistré." + (" Il est en cours : la borne est à jour."
                                     if event_manager.get(saved_id)["status"] == "active" else ""))
    return redirect(url_for("admin.events_edit", event_id=saved_id))


@admin_bp.route("/eveniments/<int:event_id>/<action>", methods=["POST"])
@login_required
def events_action(event_id, action):
    from managers import event_manager
    event = event_manager.get(event_id)
    if event is None:
        abort(404)
    gc = current_app.extensions["game_controller"]
    if action == "start":
        error = event_manager.start(event_id)
        flash(error or f"« {event['name']} » a commencé : la borne est habillée pour l'événement.")
    elif action == "stop":
        event_manager.stop(event_id)
        flash(f"« {event['name']} » est terminé : la borne revient à la normale.")
    elif action == "duplicate":
        new_id = event_manager.duplicate(event_id)
        flash("Copie créée : changer les dates puis enregistrer.")
        _events_refresh()
        return redirect(url_for("admin.events_edit", event_id=new_id))
    elif action == "delete":
        event_manager.delete(event_id)
        flash("Événement supprimé (ses recòrds restent, sans classement d'événement).")
    elif action == "podium":
        _events_refresh()
        featured = event.get("featured")
        board = {"memoria": "memoria_6", "quiz_calandreta": "quiz_calandreta"}.get(featured, featured)
        gc.open_records(board or None)
        flash("La borne affiche les recòrds de l'événement (◀ ▶ pour les autres jeux).")
        return redirect(request.referrer or url_for("admin.events_page"))
    elif action == "voir":
        gc.go_to_menu()
        return redirect(url_for("kiosk.index"))
    _events_refresh()
    return redirect(url_for("admin.events_page"))


# --- v1.92 : eteindre / redemarrer la maleta -----------------------------------

@admin_bp.route("/atudar", methods=["GET", "POST"])
@login_required
def power_page():
    from managers import power_manager
    done = None
    if request.method == "POST":
        action = request.form.get("action")
        error = power_manager.request(action)
        if error:
            flash(f"Impossible : {error}.")
            return redirect(url_for("admin.power_page"))
        done = action
    return render_template("admin/power.html", reason=power_manager.available(), done=done)
