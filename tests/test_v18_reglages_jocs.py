"""v1.8b : Configuracion > Jòcs, une rubrique par jeu ; reglages de Tròba,
Ven de l'occitan, Quiz et Duèl appliques par le GameController."""

from test_content_transfer import make_client


def setup_objects(app, n=12):
    from db.database import get_db
    from managers import label_manager

    with app.app_context():
        db = get_db()
        for i in range(n):
            oid = db.execute("INSERT INTO objects (name_oc, name_fr, active) VALUES (?, ?, 1)",
                             (f"Oc{i}", f"fr{i}")).lastrowid
            db.execute("INSERT INTO tags (uid, object_id) VALUES (?, ?)", (f"UID{i}", oid))
        db.commit()
        lab = label_manager.create_label("Nadal", "Noël")
        label_manager.add_label([1, 2, 3], lab)
        return lab


def test_pages_and_defaults(tmp_path):
    app, client = make_client(tmp_path, demo=False)
    page = client.get("/admin/config/jocs").get_data(as_text=True)
    assert "Régler →" in page and "/admin/config/jocs/troba_objecte" in page
    for game in ("troba_objecte", "vertadier", "quiz_calandreta", "memoria"):
        assert client.get(f"/admin/config/jocs/{game}").status_code == 200
    assert client.get("/admin/config/jocs/nope").status_code == 404
    with app.app_context():
        from managers import settings_manager
        troba = settings_manager.get_game_settings("troba_objecte")
    assert troba["seconds"] == 15 and troba["count"] == 10 and troba["skip"] and not troba["hint"]


def test_troba_settings_applied(tmp_path):
    app, client = make_client(tmp_path, demo=False)
    lab = setup_objects(app)
    gc = app.extensions["game_controller"]
    resp = client.post("/admin/config/jocs/troba_objecte", data={
        "seconds": "0", "count": "0", "objects_mode": "labels", "labels": [str(lab)], "hint": "1"})
    assert resp.status_code == 302
    gc.start_troba()
    assert sorted(w["id"] for w in gc.troba["words"]) == [1, 2, 3]
    assert gc.troba.get("deadline") is None  # sans limite
    assert gc._troba_word_timer is None and gc._troba_hint_timer is not None
    gc._on_troba_hint()
    state = gc._troba_payload("troba", gc.troba)
    assert state["seconds_per_word"] == 0 and state["hint"] == gc.troba["words"][0]["name_fr"][0].upper()
    gc._cancel_all_timers()

    client.post("/admin/config/jocs/troba_objecte", data={"seconds": "30", "count": "5", "objects_mode": "all", "skip": "1"})
    gc.start_troba()
    assert len(gc.troba["words"]) == 5
    assert gc._troba_word_timer is not None and gc._troba_hint_timer is None
    gc._skip_troba_word()
    assert gc.troba["feedback"] == "skipped"
    gc._cancel_all_timers()

    client.post("/admin/config/jocs/troba_objecte", data={"seconds": "30", "count": "5", "objects_mode": "all"})
    gc.start_troba()
    gc._skip_troba_word()  # bouton passer desactive (case decochee)
    assert gc.troba["feedback"] is None
    assert gc._troba_payload("troba", gc.troba)["skip_enabled"] is False
    gc._cancel_all_timers()


def test_invalid_values_and_toggle(tmp_path):
    app, client = make_client(tmp_path, demo=False)
    client.post("/admin/config/jocs/quiz_calandreta", data={"seconds": "abc", "count": "999"})
    client.post("/admin/config/jocs/vertadier", data={"seconds": "20", "count": "8"})
    with app.app_context():
        from managers import settings_manager
        quiz = settings_manager.get_game_settings("quiz_calandreta")
        assert (quiz["seconds"], quiz["count"]) == (15, 6)
        vert = settings_manager.get_game_settings("vertadier")
        assert (vert["seconds"], vert["count"]) == (20, 8)
    gc = app.extensions["game_controller"]
    assert gc._game_setting("vertadier", "count", None) == 8
    client.post("/admin/config/jocs/memoria/actiu", data={})
    assert "memoria" not in [a["id"] for a in gc.menu_activities]
    client.post("/admin/config/jocs/memoria/actiu", data={"enabled": "1"})
    assert "memoria" in [a["id"] for a in gc.menu_activities]
