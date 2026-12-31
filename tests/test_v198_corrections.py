"""v1.98 : corrections de la relecture (16 bugs) et « Santat de la borna »."""

import io
import json
import os
import sys
import time
import zipfile

from test_content_transfer import make_client
from test_v18_escota import add as add_escota
from test_v19_jocs import add_object, png
from test_v192_events import dt, form
from test_v194_carta import manager, record_all_phrases


def setup(path, lockout=0, demo=False):
    app, client = make_client(path, demo=demo)
    sys.modules["config"].ACTION_LOCKOUT_SECONDS = lockout
    return app, client, app.extensions["game_controller"]


def sent(gc):
    """Evenements envoyes a la page de la borne."""
    events, emit = [], gc.socketio.emit
    gc.socketio.emit = lambda name, *a, **k: (events.append((name, a[0] if a else None)), emit(name, *a, **k))[1]
    return events


def tag(app, client, name):
    """Objet avec un tag NFC ; renvoie (id, uid)."""
    from managers import object_manager
    add_object(client, name)
    with app.app_context():
        obj = [o for o in object_manager.list_objects() if o["name_oc"] == name][0]
        from db.database import get_db
        get_db().execute("INSERT INTO tags (uid, object_id) VALUES (?, ?)", ("04" + name, obj["id"]))
        get_db().commit()
    return obj["id"], "04" + name


# --- 1 : Calandreta golut ------------------------------------------------------

def test_golut_score_is_not_cut(tmp_path):
    app, client, gc = setup(tmp_path)
    for name in ("Pòma", "Pera", "Prima"):
        add_object(client, name, drawing=True)
    gc.start_golut()
    client.post("/golut/end", json={"id": gc.golut["id"], "score": 970, "good": 27, "bad": 3, "best_streak": 13})
    assert gc.get_state_payload()["score"] == 970
    gc.start_golut()
    client.post("/golut/end", json={"id": gc.golut["id"], "score": 10 ** 9, "good": 10 ** 6})
    from managers.game_controller import golut_max_score
    assert gc.get_state_payload()["score"] == golut_max_score(180, 8)     # 60 s : impossible d'en attraper plus
    gc._cancel_all_timers()


# --- 2 : import d'Ont es ? -----------------------------------------------------

def export(client):
    return client.get("/admin/transfer/export").data


def carta_import(client, payload, mode):
    return client.post("/admin/transfer/import", content_type="multipart/form-data", data={
        "bundle": (io.BytesIO(payload), "export.zip"), "section_carta": "1", "mode": mode}).get_data(as_text=True)


def test_carta_merge_keeps_the_kiosk_places(tmp_path):
    app, client, _ = setup(tmp_path / "a")
    record_all_phrases(app)
    cm = manager(app)
    with app.app_context():
        rex = cm.save_place(None, {"name_oc": "Lo cinèma", "name_fr": "le cinéma", "picto": "🎬", "label": "Lo Rex",
                                   "x": .4, "y": .4, "active": True})
        cm.save_question(None, "Aquí agachi un filme.", "", place_ids=[rex])
    payload = export(client)

    app, client, _ = setup(tmp_path / "b")
    cm = manager(app)
    with app.app_context():
        cm.ensure_seeded()
        mine = cm.save_place(None, {"name_oc": "La botiga", "label": "Ma botiga", "x": .1, "y": .1, "active": True})
        bread = next(q for q in cm.list_questions() if q["text_oc"] == "Aquí crompi lo pan.")
        cm.save_question(bread["id"], bread["text_oc"], bread["text_fr"], place_ids=[mine])
        n_questions = len(cm.list_questions())
    page = carta_import(client, payload, "merge")
    assert "complétés" in page
    with app.app_context():
        labels = [p["label"] for p in cm.list_places()]
        assert "Ma botiga" in labels and "Lo Rex" in labels and len(labels) == 19
        assert len(cm.list_questions()) == n_questions + 1
        assert [q["text_oc"] for q in cm.silent_questions()] == ["Aquí agachi un filme."]
        assert cm.get_question(bread["id"])["places"] == [mine]             # reponses choisies ici : gardees
        before = cm.export_rows()
    carta_import(client, payload, "merge")                                # deux fois : rien en double
    with app.app_context():
        after = cm.export_rows()
        assert [len(after[k]) for k in ("places", "questions")] == [len(before[k]) for k in ("places", "questions")]
    assert not os.path.exists(tmp_path / "b" / "sauvegardes")

    # « Remplacer » : la carte du fichier, apres une sauvegarde qui permet de revenir
    page = carta_import(client, payload, "replace")
    assert "maleta-sauvegarde-" in page
    with app.app_context():
        labels = [p["label"] for p in cm.list_places()]
        assert "Ma botiga" not in labels and len(labels) == 18
    folder = tmp_path / "b" / "sauvegardes"
    carta_import(client, (folder / os.listdir(folder)[0]).read_bytes(), "replace")
    with app.app_context():
        assert "Ma botiga" in [p["label"] for p in cm.list_places()]


# --- 5 : Escota occitan --------------------------------------------------------

def test_escota_unreadable_file_goes_back_to_the_list(tmp_path):
    app, client, gc = setup(tmp_path)
    add_escota(client, "Se canta")
    gc.open_escota()
    client.post("/escota/select", json={"index": 0})
    assert gc.state == "escota_play"
    events = sent(gc)
    client.post("/escota/failed", json={"id": 999})
    assert gc.state == "escota_play"
    client.post("/escota/failed", json={"id": gc.escota["playing"]["id"]})
    assert gc.state == "escota" and any(n == "sound_notice" and "Se canta" in d["text"] for n, d in events)
    gc._cancel_all_timers()


# --- 6 : Ont es ?, texte selon l'enregistrement ----------------------------------

def test_carta_text_depends_on_the_recording(tmp_path):
    app, client, gc = setup(tmp_path)
    gc.start_carta()                                    # aucune phrase enregistree
    p = gc.get_state_payload()
    assert p["silent"] and p["text_oc"] and p["audio"] is None and p["points_now"] == 1
    assert p["max_score"] == p["total"]
    record_all_phrases(app)
    gc._carta_hint_timer = None
    gc.start_carta()
    p = gc.get_state_payload()
    assert not p["silent"] and p["audio"] and "text_oc" not in p and p["points_now"] == 2
    assert gc._carta_hint_timer.interval == p["round_ms"] / 2000
    assert p["max_score"] == 2 * p["total"]
    # fichier du son disparu du disque : comme une phrase sans son
    folder = sys.modules["config"].CARTA_AUDIO_DIR
    for name in os.listdir(folder):
        os.remove(os.path.join(folder, name))
    gc.start_carta()
    assert gc.get_state_payload()["silent"] and gc.get_state_payload()["text_oc"]
    gc._cancel_all_timers()


# --- 7 et 8 : Tròba l'objècte ----------------------------------------------------

def test_troba_hint_and_no_time_limit(tmp_path):
    app, client, gc = setup(tmp_path)
    for name in ("Pòma", "Pera"):
        tag(app, client, name)
    client.post("/admin/config/jocs/troba_objecte", data={"seconds": "0", "count": "0", "hint": "1", "skip": "1"})
    seen = []
    gc.start_troba()
    assert gc._idle_timer is not None and gc._idle_timer.interval == 180   # partie abandonnee : retour au menu
    gc._on_troba_hint()
    assert gc.troba["hint"]
    broadcast = gc._broadcast_state
    gc._broadcast_state = lambda *a, **k: (seen.append(bool(gc.troba and gc.troba.get("hint"))), broadcast(*a, **k))[1]
    gc._after_troba_feedback(advance=False)
    assert gc.troba["hint"]                                                # meme mot : l'indice reste
    seen.clear()
    gc._after_troba_feedback(advance=True)
    assert seen and not any(seen)                                          # mot suivant : jamais tout de suite
    gc._after_troba_feedback(advance=True)
    assert gc.state == "troba_fin" and gc._idle_timer is None
    gc._cancel_all_timers()


# --- 9 et 10 : ecran de fin ------------------------------------------------------

def test_end_screen_keeps_the_record(tmp_path):
    app, client, gc = setup(tmp_path, lockout=0.35)
    _, uid = tag(app, client, "Pòma")
    for name in ("Pera", "Prima"):
        add_object(client, name, drawing=True)
    add_object(client, "Peis", drawing=True)
    client.post("/admin/config/jocs/calandreta_golut/records", data={"action": "settings", "records": "1"})
    gc.start_golut()
    client.post("/golut/end", json={"id": gc.golut["id"], "score": 50, "good": 5})
    assert gc.pending_record
    gc.on_tag_scanned(uid)
    assert gc.state == "golut_fin" and gc.pending_record
    gc.on_action("select")                                                 # appui de trop en fin de partie
    assert gc.state == "golut_fin"
    assert 0.5 < gc._input_lockout_until - time.monotonic() <= 1.0
    gc._input_lockout_until = 0
    gc.on_action("select")
    assert gc.state == "initials"
    # sans recòrd en attente, un objet pose ouvre toujours Descobèrta
    gc._cancel_all_timers()
    gc.state, gc.pending_record = "golut_fin", None
    gc.on_tag_scanned(uid)
    assert gc.state == "descoberta"
    gc._cancel_all_timers()


# --- 11 : evenement avec un autre theme --------------------------------------------

def test_event_theme_waits_for_the_end_of_the_game(tmp_path):
    app, client, gc = setup(tmp_path)
    gc.start_carta()
    events = sent(gc)
    client.post("/admin/eveniments/enregistrar", data=form(theme="nuech"))
    assert gc.state == "carta" and not any(n == "reload_page" for n, _ in events)
    gc.go_to_menu()
    assert [n for n, _ in events].count("reload_page") == 1
    gc.go_to_menu()
    assert [n for n, _ in events].count("reload_page") == 1


# --- 12 : etiquettes supprimees, fusionnees, reimportees -----------------------------

def test_deleted_label_does_not_break_games(tmp_path):
    app, client, gc = setup(tmp_path)
    from managers import label_manager, settings_manager
    with app.app_context():
        a, b = label_manager.create_label("Frucha"), label_manager.create_label("Bèstias")
    oid, _ = tag(app, client, "Pòma")
    with app.app_context():
        label_manager.set_object_labels(oid, [a])

    def choose(*ids):
        with app.app_context():
            settings_manager.set_game_settings("troba_objecte", {"labels": list(ids)})
        gc.reload_settings()

    def labels():
        with app.app_context():
            return settings_manager.get_game_settings("troba_objecte")["labels"]

    choose(a)
    client.post(f"/admin/objects/etiquetas/{a}/merge", data={"target": str(b)})
    assert labels() == [b]
    client.post("/admin/eveniments/enregistrar", data=form(games=["troba_objecte", "memoria"], featured=""))
    from db.database import get_db
    with app.app_context():
        row = get_db().execute("SELECT id, options FROM events").fetchone()
        options = json.loads(row["options"])
        options["overrides"] = {"troba_objecte": {"labels": [b]}, "memoria": {"themes": ["all", f"label:{b}"]}}
        get_db().execute("UPDATE events SET options = ? WHERE id = ?", (json.dumps(options), row["id"]))
        get_db().commit()
    # « Remplacer » recree les etiquettes : le reglage les retrouve par leur nom
    payload = export(client)
    client.post("/admin/transfer/import", content_type="multipart/form-data", data={
        "bundle": (io.BytesIO(payload), "e.zip"), "section_labels": "1", "section_objects": "1", "mode": "replace",
        "tags": "1"})
    with app.app_context():
        new = label_manager.find_by_name("Bèstias")["id"]
    assert labels() == [new]
    page = client.post(f"/admin/objects/etiquetas/{new}/delete", follow_redirects=True).get_data(as_text=True)
    assert labels() == [] and "Tròba l&#39;objècte" in page
    with app.app_context():
        overrides = json.loads(get_db().execute("SELECT options FROM events").fetchone()["options"])["overrides"]
    assert overrides == {"troba_objecte": {}, "memoria": {"themes": ["all"]}}
    choose(987)                                                            # reglage d'avant la v1.98
    gc.start_troba()
    assert gc.state == "troba"
    gc._cancel_all_timers()


# --- 13 : Mediatèca ------------------------------------------------------------------

def test_event_logo_is_used(tmp_path):
    app, client, gc = setup(tmp_path)
    client.post("/admin/eveniments/enregistrar", data=dict(form(), logo=(png("RGB"), "logo.png")),
                content_type="multipart/form-data")
    from managers import mediatheque_manager
    with app.app_context():
        branding = [i for i in mediatheque_manager.scan_media() if i["key"] == "branding"]
    assert len(branding) == 1 and branding[0]["used"]


# --- 14 : sauvegardes ----------------------------------------------------------------

def test_backups_stay_small(tmp_path, monkeypatch):
    app, client, gc = setup(tmp_path)
    add_object(client, "Pòma")
    from managers import content_transfer as ct
    with app.app_context():
        full = ct.create_backup()
        light = ct.create_backup(include_media=False)
        assert any(n.startswith("media/") for n in zipfile.ZipFile(full).namelist())
        assert "-textes-" in light and not any(n.startswith("media/") for n in zipfile.ZipFile(light).namelist())
        assert len(ct.list_backups()) == 2 and len(ct.list_backups(with_media=True)) == 1
        folder = os.path.dirname(full)
        for i in range(6):
            with open(os.path.join(folder, f"maleta-sauvegarde-2026010{i + 1}-000000.zip"), "wb") as f:
                f.truncate(400)
        monkeypatch.setattr(ct, "BACKUP_MAX_BYTES", 500)                    # trop gros : on n'en garde que 2
        ct.create_backup()
        assert len(ct.list_backups(with_media=True)) == 2 and os.path.exists(light)
        # disque presque plein : contenu sans les medias plutot que pas de sauvegarde
        monkeypatch.setattr(ct, "BACKUP_DISK_MARGIN", 10 ** 18)
        assert "-textes-" in ct.create_backup()
        assert len(ct.list_backups(with_media=True)) == 2                   # rien d'efface pour rien
    assert not [n for n in os.listdir(folder) if n.endswith(".part")]


# --- 16 : demo -------------------------------------------------------------------------

def test_demo_click_covers_every_end_screen(tmp_path):
    root = os.path.join(os.path.dirname(__file__), "..", "maleta-occitana")
    with open(os.path.join(root, "static", "js", "kiosk-demo.js"), encoding="utf-8") as f:
        script = f.read()
    with open(os.path.join(root, "templates", "kiosk.html"), encoding="utf-8") as f:
        ids = [part.split('"')[0] for part in f.read().split('<section id="')[1:]]
    ends = [i for i in ids if i.endswith("-fin")]
    assert len(ends) >= 8 and all(f'"{i}": "select"' in script for i in ends)


# --- Tableau de bord ---------------------------------------------------------------------

def test_dashboard_health(tmp_path):
    app, client, gc = setup(tmp_path)
    from managers import health_manager, settings_manager
    page = client.get("/admin/").get_data(as_text=True)
    for label in ("Tròba l&#39;objècte", "Calandreta golut", "Qué ausisses ?", "Ont es ?", "Escota occitan", "Memòria"):
        assert label in page
    assert "Santat de la borna" in page and "code d&#39;origine" in page and "aucune pour l&#39;instant" in page

    def warned():
        with app.app_context():
            games = health_manager.games(gc)
            return {i["title"] for i in health_manager.report(games, {"kind": "simulated"}) if i["level"] == "warn"}

    assert {"Escota occitan", "Code admin", "Sauvegarde du contenu", "Ont es ?"} <= warned()
    page = client.post("/admin/sauvegarda", follow_redirects=True).get_data(as_text=True)
    assert "Contenu sauvegardé : sauvegardes/maleta-sauvegarde-" in page and "aujourd&#39;hui à" in page
    with app.app_context():
        settings_manager.set_admin_pin("4821")
        settings_manager.set_ui_settings({"hidden": ["escota_occitan"]})   # jeu retire du menu : plus une alerte
    record_all_phrases(app)
    assert not {"Escota occitan", "Code admin", "Sauvegarde du contenu", "Ont es ?"} & warned()
    add_object(client, "Pòma")
    folder = sys.modules["config"].OBJECT_IMAGES_DIR
    os.remove(os.path.join(folder, [n for n in os.listdir(folder) if not n.startswith(".")][0]))
    assert "Objèctes" in warned()
    with app.test_client() as visitor:
        assert visitor.post("/admin/sauvegarda").status_code == 302 and len(
            os.listdir(tmp_path / "sauvegardes")) == 1                       # reserve a l'admin


def test_dashboard_thresholds_match_the_kiosk(tmp_path):
    """« Jogable » dans l'admin = le jeu se lance vraiment."""
    app, client, gc = setup(tmp_path)
    from managers import health_manager
    start = {"troba_objecte": gc.start_troba, "vertadier": gc.start_vertadier, "calandreta_golut": gc.start_golut,
             "que_ausisses": gc.start_qa, "carta": gc.start_carta, "escota_occitan": gc.open_escota}
    for step in range(3):
        if step == 1:
            for name in ("Pòma", "Pera", "Prima"):
                add_object(client, name, drawing=True)
            add_escota(client, "Se canta")
        if step == 2:
            tag(app, client, "Peis")
        with app.app_context():
            games = {g["id"]: g["playable"] for g in health_manager.games(gc)}
        for game_id, launch in start.items():
            launch()
            assert (gc.state != "menu") == games[game_id], (step, game_id)
            gc.go_to_menu()
