"""v1.94 : administration du jeu « Ont es ? » (carte du village).

Onglets : Frasas (les phrases et leurs bonnes reponses), Lòcs (les lieux),
Carta (placer les pictos, fond de carte, import OpenStreetMap), Partenaris
(commerces partenaires) ; les reglages du jeu restent dans Configuracion >
Jòcs > Ont es ?. Les routes s'ajoutent au blueprint de l'admin.
"""

import json

from flask import abort, current_app, flash, jsonify, redirect, render_template, request, url_for

from blueprints.admin import admin_bp, login_required
from managers import carta_manager, carta_osm, settings_manager


def _reload():
    controller = current_app.extensions.get("game_controller")
    if controller is not None:
        controller.reload_settings()


def _common():
    carta_manager.ensure_seeded()
    return {"summary": carta_manager.summary(), "map_info": carta_manager.get_map()}


def _points_json(points):
    return json.dumps([{k: p[k] for k in ("id", "x", "y", "door_x", "door_y", "placed", "active", "picto", "label",
                                          "name_oc", "partner")} for p in points],
                      ensure_ascii=False).replace("</", "<\\/")


def _float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _int(value, default=None):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _recorded(field):
    """Son enregistre dans le navigateur (MediaRecorder), envoye comme fichier."""
    upload = request.files.get(field)
    return upload if upload and upload.filename else None


def _ids(field):
    return [int(v) for v in request.form.getlist(field) if v.isdigit()]


# --- Frasas -------------------------------------------------------------------------

@admin_bp.route("/carta")
@login_required
def carta_questions():
    ctx = _common()
    questions = carta_manager.list_questions()
    counts = {"nosound": sum(1 for q in questions if not q["audio"]),
              "noplace": sum(1 for q in questions if not q["live"]),
              "many": sum(1 for q in questions if len(q["places"]) > 1)}
    return render_template("admin/carta_questions.html", tab="frasas", questions=questions, counts=counts,
                           places={p["id"]: p for p in carta_manager.list_places()}, **ctx)


def _question_form(question_id):
    ctx = _common()
    q = carta_manager.get_question(question_id) if question_id else None
    if question_id and q is None:
        abort(404)
    if request.method == "POST":
        form = request.form
        try:
            carta_manager.save_question(
                question_id, form.get("text_oc"), form.get("text_fr"), form.get("multi_text"),
                bool(form.get("active")), place_ids=_ids("places"),
                audio=_recorded("audio_rec") or request.files.get("audio"), clear_audio=bool(form.get("clear_audio")))
        except ValueError as exc:
            flash(str(exc))
            return redirect(request.url)
        _reload()
        flash("Phrase enregistrée." if _ids("places") else
              "Phrase enregistrée. Choisis au moins un lieu pour qu'elle soit jouée.")
        return redirect(url_for("admin.carta_questions"))
    places = carta_manager.list_places()
    chosen = set(q["places"]) if q else set(_int(v) for v in request.args.getlist("place"))
    return render_template("admin/carta_question_form.html", tab="frasas", q=q, places=places, chosen=chosen,
                           points_json=_points_json(places), **ctx)


@admin_bp.route("/carta/frasa/new", methods=["GET", "POST"])
@login_required
def carta_question_new():
    return _question_form(None)


@admin_bp.route("/carta/frasa/<int:question_id>", methods=["GET", "POST"])
@login_required
def carta_question_edit(question_id):
    return _question_form(question_id)


@admin_bp.route("/carta/frasa/<int:question_id>/<action>", methods=["POST"])
@login_required
def carta_question_action(question_id, action):
    q = carta_manager.get_question(question_id)
    if q is None:
        abort(404)
    if action == "delete":
        carta_manager.delete_question(question_id)
        flash("Phrase supprimée. Ses lieux restent sur la carte.")
    elif action == "toggle":
        woken = carta_manager.set_question_active(question_id, not q["active"])
        if woken:
            flash("Phrase activée, avec son lieu : " + ", ".join(woken) + ".")
    else:
        abort(404)
    _reload()
    return redirect(url_for("admin.carta_questions"))


@admin_bp.route("/carta/tipes")
@admin_bp.route("/carta/tipes/<path:old>")
@login_required
def carta_old_types(old=None):
    """Anciennes adresses (jusqu'a la v1.98) : les types sont dans les lieux."""
    return redirect(url_for("admin.carta_questions"))


# --- Lòcs ---------------------------------------------------------------------------

@admin_bp.route("/carta/locs")
@login_required
def carta_points():
    ctx = _common()
    return render_template("admin/carta_points.html", tab="locs", points=carta_manager.list_places(),
                           today=carta_manager._now_date(), partner_now=carta_manager.partner_now, **ctx)


def _place_form(place_id):
    ctx = _common()
    place = carta_manager.get_place(place_id) if place_id else None
    if place_id and place is None:
        abort(404)
    if request.method == "POST":
        form = request.form
        values = {key: form.get(key) for key in ("name_oc", "name_fr", "picto", "label", "address", "partner_from",
                                                 "partner_to")}
        if form.get("key") is not None:
            values["key"] = form.get("key")
        values["partner"] = bool(form.get("partner"))
        values["active"] = bool(form.get("active"))
        for key in ("x", "y", "door_x", "door_y"):
            if form.get(key) not in (None, ""):
                values[key] = form.get(key)
        if form.get("placed") is not None:
            values["placed"] = form.get("placed") == "1"
        files = {}
        for key in ("picto_image", "audio", "logo", "photo", "name_audio"):
            files[key] = _recorded(key + "_rec") or request.files.get(key)
            files[f"clear_{key}"] = bool(form.get(f"clear_{key}"))
        try:
            new_id = carta_manager.save_place(place_id, values, files, question_ids=_ids("questions"))
        except ValueError as exc:
            flash(str(exc))
            return redirect(request.url)
        _reload()
        if values.get("placed"):
            flash("Lieu enregistré.")
            return redirect(url_for("admin.carta_points"))
        flash("Lieu enregistré : il reste à le placer sur la carte.")
        return redirect(url_for("admin.carta_map", point=new_id))
    models = carta_manager.list_models()
    return render_template("admin/carta_point_form.html", tab="locs", point=place,
                           questions=carta_manager.list_questions(),
                           chosen=set(carta_manager.place_questions(place_id)) if place else set(),
                           models=models, models_json=json.dumps(models, ensure_ascii=False).replace("</", "<\\/"),
                           picto_choices=carta_manager.PICTO_CHOICES,
                           points_json=_points_json(carta_manager.list_places()), **ctx)


@admin_bp.route("/carta/loc/new", methods=["GET", "POST"])
@login_required
def carta_point_new():
    return _place_form(None)


@admin_bp.route("/carta/loc/<int:point_id>", methods=["GET", "POST"])
@login_required
def carta_point_edit(point_id):
    return _place_form(point_id)


@admin_bp.route("/carta/loc/<int:point_id>/<action>", methods=["POST"])
@login_required
def carta_point_action(point_id, action):
    place = carta_manager.get_place(point_id)
    if place is None:
        abort(404)
    if action == "delete":
        carta_manager.delete_place(point_id)
        flash("Lieu supprimé.")
    elif action == "toggle":
        carta_manager.set_place_active(point_id, not place["active"])
    elif action == "duplicate":
        new_id = carta_manager.duplicate_place(point_id)
        flash("Lieu dupliqué (inactif) : place la copie sur la carte.")
        _reload()
        return redirect(url_for("admin.carta_map", point=new_id))
    elif action == "partner":
        carta_manager.save_place(point_id, {"partner": not place["partner"]})
    else:
        abort(404)
    _reload()
    return redirect(request.form.get("next") or url_for("admin.carta_points"))


# --- Carta (editeur) --------------------------------------------------------------

@admin_bp.route("/carta/mapa")
@login_required
def carta_map():
    ctx = _common()
    points = carta_manager.list_places()
    return render_template("admin/carta_map.html", tab="carta", points=points,
                           points_json=_points_json(points),
                           selected=_int(request.args.get("point")), **ctx)


@admin_bp.route("/carta/mapa/move", methods=["POST"])
@login_required
def carta_map_move():
    data = request.get_json(silent=True) or {}
    try:
        carta_manager.move_place(_int(data.get("id"), -1), _float(data.get("x")), _float(data.get("y")),
                                 door=bool(data.get("door")))
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400
    _reload()
    return jsonify({"ok": True})


@admin_bp.route("/carta/mapa/<action>", methods=["POST"])
@login_required
def carta_map_action(action):
    if action == "spread":
        n = carta_manager.auto_spread()
        flash(f"{n} picto(s) écartés : chaque trait garde la vraie porte.")
    elif action == "upload":
        try:
            carta_manager.set_map_file(request.files.get("map"), title=request.form.get("title") or None)
            flash("Nouveau fond de carte enregistré. Vérifie la place des pictos.")
        except ValueError as exc:
            flash(str(exc))
    elif action == "reset":
        carta_manager.reset_map()
        flash("Fond de carte d'origine (Senta Gabèla, OpenStreetMap) remis.")
    elif action == "title":
        info = carta_manager.get_map()
        value = {k: info.get(k) for k in ("filename", "width", "height", "credit", "frame") if info.get("custom")}
        value["title"] = (request.form.get("title") or "").strip() or info.get("title")
        carta_manager._set_setting(carta_manager.KEY_MAP, json.dumps(value, ensure_ascii=False))
        flash("Titre enregistré.")
    else:
        abort(404)
    _reload()
    return redirect(url_for("admin.carta_map"))


# --- Import OpenStreetMap -----------------------------------------------------------

def _frame_from_form():
    frame = dict(carta_osm.DEFAULT_FRAME)
    stored = carta_manager.get_map().get("frame") or {}
    frame.update({k: stored[k] for k in ("lat", "lon", "width_m", "title") if k in stored})
    for key in ("lat", "lon", "width_m"):
        value = _float(request.form.get(key))
        if value is not None:
            frame[key] = value
    if request.form.get("title"):
        frame["title"] = request.form.get("title").strip()
    if not (-90 <= frame["lat"] <= 90 and -180 <= frame["lon"] <= 180 and 200 <= frame["width_m"] <= 5000):
        raise ValueError("Cadre invalide (largeur entre 200 et 5000 m).")
    return frame


def _osm_bytes(frame):
    upload = request.files.get("osm_file")
    if upload and upload.filename:
        data = upload.read()
        if not data.lstrip().startswith(b"<"):
            raise ValueError("Ce fichier n'est pas un export .osm (XML).")
        return data
    return carta_osm.fetch_osm(frame)


@admin_bp.route("/carta/osm", methods=["GET", "POST"])
@login_required
def carta_osm_import():
    ctx = _common()
    frame = dict(carta_osm.DEFAULT_FRAME)
    frame.update(ctx["map_info"].get("frame") or {})
    if request.method == "GET":
        return render_template("admin/carta_osm.html", tab="carta", frame=frame, candidates=None, **ctx)
    try:
        frame = _frame_from_form()
        data = _osm_bytes(frame)
    except Exception as exc:  # noqa: BLE001 -- reseau, fichier : on le dit simplement
        flash(f"OpenStreetMap : {exc}")
        return redirect(url_for("admin.carta_osm_import"))
    what = request.form.get("what", "points")
    if what == "map":
        try:
            svg = carta_osm.render_svg(data, frame)
        except Exception as exc:  # noqa: BLE001
            flash(f"Carte impossible à dessiner : {exc}")
            return redirect(url_for("admin.carta_osm_import"))
        carta_manager.set_map_file(svg_text=svg, title=frame.get("title"), frame=frame)
        _reload()
        flash("Fond de carte redessiné depuis OpenStreetMap. Vérifie la place des pictos.")
        return redirect(url_for("admin.carta_map"))
    candidates = carta_manager.osm_candidates(data, frame)
    return render_template("admin/carta_osm.html", tab="carta", frame=frame, candidates=candidates,
                           candidates_json=json.dumps(candidates, ensure_ascii=False),
                           models=carta_manager.list_models(), **ctx)


@admin_bp.route("/carta/osm/add", methods=["POST"])
@login_required
def carta_osm_add():
    try:
        candidates = json.loads(request.form.get("candidates") or "[]")
    except ValueError:
        candidates = []
    chosen = set(request.form.getlist("pick"))
    picked = []
    for c in candidates:
        if c.get("osm_ref") in chosen:
            c["model"] = _int(request.form.get("model_" + c["osm_ref"]), c.get("model"))
            picked.append(c)
    n = carta_manager.import_osm_places(picked)
    _reload()
    flash(f"{n} lieu(x) ajouté(s) depuis OpenStreetMap (pictos écartés automatiquement).")
    return redirect(url_for("admin.carta_map"))


# --- Partenaris ---------------------------------------------------------------------

@admin_bp.route("/carta/partenaris", methods=["GET", "POST"])
@login_required
def carta_partners():
    ctx = _common()
    if request.method == "POST":
        settings_manager.set_game_settings("carta", {"partners": bool(request.form.get("partners")),
                                                     "partners_diapo": bool(request.form.get("partners_diapo"))})
        _reload()
        flash("Réglages des partenaires enregistrés.")
        return redirect(url_for("admin.carta_partners"))
    today = carta_manager._now_date()
    shops = [p for p in carta_manager.list_places() if p["label"]]
    return render_template("admin/carta_partners.html", tab="partenaris", shops=shops, today=today,
                           partner_now=carta_manager.partner_now,
                           settings=settings_manager.get_game_settings("carta"), **ctx)
