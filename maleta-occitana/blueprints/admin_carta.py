"""v1.94 : administration du jeu « Ont es ? » (carte du village).

Onglets : Lòcs (liste des lieux), Carta (placer les pictos, fond de carte,
import OpenStreetMap), Tipes (types de lieux, phrases et sons), Partenaris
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
                                          "type_name_oc", "partner")} for p in points],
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


# --- Lòcs ---------------------------------------------------------------------------

@admin_bp.route("/carta")
@login_required
def carta_points():
    ctx = _common()
    return render_template("admin/carta_points.html", tab="locs", points=carta_manager.list_points(),
                           types=carta_manager.list_types(), today=carta_manager._now_date(),
                           partner_now=carta_manager.partner_now, **ctx)


def _point_form(point_id):
    ctx = _common()
    point = carta_manager.get_point(point_id) if point_id else None
    if point_id and point is None:
        abort(404)
    types = carta_manager.list_types()
    if request.method == "POST":
        form = request.form
        type_id = _int(form.get("type_id"))
        values = {key: form.get(key) for key in ("label", "address", "partner_from", "partner_to")}
        values["partner"] = bool(form.get("partner"))
        values["active"] = bool(form.get("active"))
        for key in ("x", "y", "door_x", "door_y"):
            if form.get(key) not in (None, ""):
                values[key] = form.get(key)
        if form.get("placed") is not None:
            values["placed"] = form.get("placed") == "1"
        files = {key: request.files.get(key) or _recorded(key + "_rec") for key in ("logo", "photo", "name_audio")}
        for key in ("logo", "photo", "name_audio"):
            files[f"clear_{key}"] = bool(form.get(f"clear_{key}"))
        try:
            new_id = carta_manager.save_point(point_id, type_id, values, files)
        except ValueError as exc:
            flash(str(exc))
            return redirect(request.url)
        _reload()
        flash("Lieu enregistré.")
        if form.get("next") == "map":
            return redirect(url_for("admin.carta_map", point=new_id))
        return redirect(url_for("admin.carta_points"))
    preset_type = _int(request.args.get("type_id"))
    return render_template("admin/carta_point_form.html", tab="locs", point=point, types=types,
                           preset_type=preset_type, points_json=_points_json(carta_manager.list_points()), **ctx)


@admin_bp.route("/carta/loc/new", methods=["GET", "POST"])
@login_required
def carta_point_new():
    return _point_form(None)


@admin_bp.route("/carta/loc/<int:point_id>", methods=["GET", "POST"])
@login_required
def carta_point_edit(point_id):
    return _point_form(point_id)


@admin_bp.route("/carta/loc/<int:point_id>/<action>", methods=["POST"])
@login_required
def carta_point_action(point_id, action):
    point = carta_manager.get_point(point_id)
    if point is None:
        abort(404)
    if action == "delete":
        carta_manager.delete_point(point_id)
        flash("Lieu supprimé.")
    elif action == "toggle":
        carta_manager.set_point_active(point_id, not point["active"])
    elif action == "duplicate":
        new_id = carta_manager.duplicate_point(point_id)
        flash("Lieu dupliqué : place la copie sur la carte.")
        _reload()
        return redirect(url_for("admin.carta_map", point=new_id))
    elif action == "partner":
        carta_manager.save_point(point_id, point["type_id"], {
            **{k: point[k] for k in ("label", "address", "x", "y", "partner_from", "partner_to")},
            "partner": not point["partner"], "active": bool(point["active"])})
    else:
        abort(404)
    _reload()
    return redirect(request.form.get("next") or url_for("admin.carta_points"))


# --- Carta (editeur) --------------------------------------------------------------

@admin_bp.route("/carta/mapa")
@login_required
def carta_map():
    ctx = _common()
    points = [dict(p) for p in carta_manager.list_points()]
    return render_template("admin/carta_map.html", tab="carta", points=points,
                           points_json=_points_json(points),
                           selected=_int(request.args.get("point")), **ctx)


@admin_bp.route("/carta/mapa/move", methods=["POST"])
@login_required
def carta_map_move():
    data = request.get_json(silent=True) or {}
    try:
        carta_manager.move_point(_int(data.get("id"), -1), _float(data.get("x")), _float(data.get("y")),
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
                           types=carta_manager.list_types(), **ctx)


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
            type_id = _int(request.form.get("type_" + c["osm_ref"]), c.get("type_id"))
            if type_id and carta_manager.get_type(type_id) is not None:
                c["type_id"] = type_id
                picked.append(c)
    n = carta_manager.import_osm_points(picked)
    _reload()
    flash(f"{n} lieu(x) ajouté(s) depuis OpenStreetMap (pictos écartés automatiquement).")
    return redirect(url_for("admin.carta_map"))


# --- Tipes de lòcs ----------------------------------------------------------------

@admin_bp.route("/carta/tipes")
@login_required
def carta_types():
    ctx = _common()
    playable = {t["id"] for t in carta_manager.playable_types()}
    return render_template("admin/carta_types.html", tab="tipes", types=carta_manager.list_types(),
                           playable=playable, **ctx)


def _type_form(type_id):
    ctx = _common()
    t = carta_manager.get_type(type_id) if type_id else None
    if type_id and t is None:
        abort(404)
    if request.method == "POST":
        form = request.form
        try:
            new_id = carta_manager.save_type(
                type_id, form.get("name_oc"), form.get("name_fr"), form.get("picto"), form.get("multi_text"),
                bool(form.get("active")), audio=request.files.get("audio") or _recorded("audio_rec"),
                picto_image=request.files.get("picto_image"), clear_audio=bool(form.get("clear_audio")),
                clear_picto_image=bool(form.get("clear_picto_image")))
        except ValueError as exc:
            flash(str(exc))
            return redirect(request.url)
        # Premiere phrase saisie avec un nouveau type
        if not type_id and (form.get("first_phrase") or "").strip():
            carta_manager.save_phrase(new_id, None, form.get("first_phrase"), form.get("first_phrase_fr"))
        _reload()
        flash("Type de lieu enregistré.")
        return redirect(url_for("admin.carta_type_edit", type_id=new_id))
    return render_template("admin/carta_type_form.html", tab="tipes", t=t,
                           phrases=carta_manager.list_phrases(type_id) if t else [],
                           points=carta_manager.list_points(type_id=type_id) if t else [],
                           picto_choices=carta_manager.PICTO_CHOICES, **ctx)


def _recorded(field):
    """Son enregistre dans le navigateur (MediaRecorder), envoye comme fichier."""
    upload = request.files.get(field)
    return upload if upload and upload.filename else None


@admin_bp.route("/carta/tipes/new", methods=["GET", "POST"])
@login_required
def carta_type_new():
    return _type_form(None)


@admin_bp.route("/carta/tipes/<int:type_id>", methods=["GET", "POST"])
@login_required
def carta_type_edit(type_id):
    return _type_form(type_id)


@admin_bp.route("/carta/tipes/<int:type_id>/<action>", methods=["POST"])
@login_required
def carta_type_action(type_id, action):
    t = carta_manager.get_type(type_id)
    if t is None:
        abort(404)
    if action == "delete":
        carta_manager.delete_type(type_id)
        flash(f"Type « {t['name_oc']} » supprimé, avec ses phrases et ses lieux.")
        _reload()
        return redirect(url_for("admin.carta_types"))
    if action == "toggle":
        carta_manager.set_type_active(type_id, not t["active"])
    elif action == "duplicate":
        new_id = carta_manager.duplicate_type(type_id)
        flash("Type dupliqué (inactif) : renomme-le puis ajoute ses lieux.")
        _reload()
        return redirect(url_for("admin.carta_type_edit", type_id=new_id))
    elif action == "phrase":
        try:
            carta_manager.save_phrase(type_id, _int(request.form.get("phrase_id")), request.form.get("text_oc"),
                                      request.form.get("text_fr"),
                                      audio=request.files.get("audio") or _recorded("audio_rec"),
                                      clear_audio=bool(request.form.get("clear_audio")))
            flash("Phrase enregistrée.")
        except ValueError as exc:
            flash(str(exc))
        _reload()
        return redirect(url_for("admin.carta_type_edit", type_id=type_id) + "#frasas")
    elif action == "phrase_delete":
        carta_manager.delete_phrase(_int(request.form.get("phrase_id"), -1))
        flash("Phrase supprimée.")
        _reload()
        return redirect(url_for("admin.carta_type_edit", type_id=type_id) + "#frasas")
    else:
        abort(404)
    _reload()
    return redirect(request.form.get("next") or url_for("admin.carta_types"))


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
    shops = [p for p in carta_manager.list_points() if p["label"]]
    return render_template("admin/carta_partners.html", tab="partenaris", shops=shops, today=today,
                           partner_now=carta_manager.partner_now,
                           settings=settings_manager.get_game_settings("carta"), **ctx)
