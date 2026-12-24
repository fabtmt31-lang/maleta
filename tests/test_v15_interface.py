"""v1.5 : boutons propres a chaque jeu, jeux & interface, diaporama / veille."""

import json
import sys

from test_content_transfer import make_client


def _controller(app):
    controller = app.extensions["game_controller"]
    controller._start_epoch_timer = lambda *a, **k: None
    controller._reset_idle_timer = lambda *a, **k: None
    sys.modules["config"].ACTION_LOCKOUT_SECONDS = 0
    return controller


def test_legacy_shared_buttons_are_copied_to_each_game(tmp_path):
    app, client = make_client(tmp_path / "pc", demo=False)
    sm = sys.modules["managers.settings_manager"]
    with app.app_context():
        # Reglages enregistres avant la v1.5 (actions partagees)
        sm._set(sm.KEY_GAMEPAD_BUTTON_MAP if hasattr(sm, "KEY_GAMEPAD_BUTTON_MAP") else "gamepad_button_map",
                json.dumps({"3": ["answer_1", "select"], "2": ["answer_2"], "7": ["answer_3"]}))
        sm.set_gamepad_key_map({"1": ["answer_1"], "x": ["answer_3"]})
        sm._set("action_label_overrides", json.dumps({"answer_1": "X", "quiz_a": "Croix"}))
        buttons = sm.get_gamepad_button_map()
        assert buttons[3] == ["vertadier_yes", "quiz_a", "select"]
        assert buttons[2] == ["vertadier_no", "quiz_b"] and buttons[7] == ["quiz_c"]
        assert sm.get_gamepad_key_map() == {"1": ["vertadier_yes", "quiz_a"], "x": ["quiz_c"]}
        overrides = sm.get_action_label_overrides()
        assert overrides["vertadier_yes"] == "X" and overrides["quiz_a"] == "Croix"
        # Ensuite, chaque jeu se change separement
        sm.assign_keyboard_key("quiz_a", "a")
        keys = sm.get_gamepad_key_map()
        assert keys["1"] == ["vertadier_yes"] and keys["a"] == ["quiz_a"]


def test_each_game_has_its_own_buttons_and_troba_skip(tmp_path):
    app, client = make_client(tmp_path / "pc", demo=False)
    controller = _controller(app)
    client.post("/admin/quiz/new", data={"question_fr": "Q ?", "choice_a": "a", "choice_b": "b", "choice_c": "c",
                                         "correct_choice": "c"})
    controller.start_quiz()
    controller.on_action("vertadier_yes")              # bouton d'un autre jeu : ignore
    assert controller.quiz["feedback"] is None
    controller.on_action("quiz_c")
    assert controller.quiz["feedback"] == "correct"
    controller.go_to_menu()

    controller.state = "troba"
    controller.troba = {"words": [{"id": 1, "name_oc": "Fromatge", "name_fr": "Fromage", "image_filename": None, "audio_filename": None, "category": None}],
                        "index": 0, "score": 0, "feedback": None}
    controller.on_action("troba_skip")
    assert controller.troba["feedback"] == "skipped"


def test_games_order_hidden_and_vertical_navigation(tmp_path):
    app, client = make_client(tmp_path / "pc", demo=False)
    controller = _controller(app)
    page = client.get("/admin/config/jocs").get_data(as_text=True)
    assert "Ordre des tuiles" in page and "Disposition des tuiles" in page
    # Ven de l'occitan masque, Quiz en premier, 2 colonnes, sans icone Admin
    # (v1.8 : Duèl et Vilatges ne sont plus des tuiles -- ids ignores)
    form = {"order": "quiz_calandreta,troba_objecte,vertadier,duel_occitan,memoria,memoria_vilatge",
            "columns": "2", "show_quiz_calandreta": "1", "show_troba_objecte": "1",
            "show_memoria": "1", "show_pose_banner": "1", "show_diapo_icon": "1", "return_seconds": "40"}
    client.post("/admin/config/jocs", data=form, follow_redirects=True)
    payload = controller.get_state_payload()
    assert [a["id"] for a in payload["activities"]] == ["quiz_calandreta", "troba_objecte", "memoria"]
    assert payload["extras"] == ["diaporama"] and payload["ui"]["columns"] == "2"
    assert controller.menu_columns == 2 and controller.ui["return_seconds"] == 40

    controller.go_to_menu()
    # 3 tuiles (2 colonnes) + icone Cadre fotó (index 3, en haut)
    for action, expected in [("down", 2), ("down", 2), ("right", 3), ("up", 3), ("down", 0), ("right", 1), ("down", 2), ("up", 0), ("left", 3)]:
        controller.on_action(action)
        assert controller.menu_index == expected, (action, controller.menu_index)
    controller.menu_index = 0
    controller.on_action("select")
    assert controller.state == "quiz_players"  # 1re tuile = Quiz : « Quants jogadors ? »
    # Au moins un jeu
    page = client.post("/admin/config/jocs", data={"order": "quiz_calandreta", "columns": "auto"}, follow_redirects=True)
    assert "au moins un jeu" in page.get_data(as_text=True)


def test_menu_columns_reported_by_kiosk(tmp_path):
    app, client = make_client(tmp_path / "pc", demo=False)
    controller = _controller(app)
    controller.set_menu_columns(10)                    # une seule rangee (9 tuiles + cadre)
    controller.go_to_menu()
    controller.on_action("down")
    assert controller.menu_index == 0                  # rien en dessous
    controller.on_action("up")
    assert controller.menu_index == 9                  # icone « Cadre fotó » (v1.98 : 9 tuiles)
    controller.set_menu_columns("x")                   # valeur invalide ignoree
    assert controller.menu_columns == 10


def test_auto_veille_and_hours(tmp_path):
    import datetime
    app, client = make_client(tmp_path / "pc", demo=False)
    controller = app.extensions["game_controller"]
    sm = sys.modules["managers.settings_manager"]
    assert controller.diaporama_settings["veille_seconds"] == 600 and controller.diaporama_settings["veille_auto"]
    page = client.get("/admin/config/diaporama").get_data(as_text=True)
    assert "Écran de veille automatique" in page and "Vèni jogar amb la Maleta !" in page
    client.post("/admin/config/diaporama", data={
        "veille_auto": "1", "veille_seconds": "30", "banner": "1", "banner_oc": "Vèni !", "banner_fr": "Viens !",
        "banner_position": "top", "transitions": ["fade", "mosaic4"], "order": "list", "seconds": "6",
        "veille_hours_only": "1", "hour_start_0": "12:00", "hour_end_0": "13:30"})
    d = controller.diaporama_settings
    assert d["veille_seconds"] == 30 and d["transitions"] == ["fade", "mosaic4"] and d["banner_position"] == "top"
    assert d["veille_hours"] == [["12:00", "13:30"]]
    assert sm.veille_allowed_now(d, datetime.datetime(2026, 12, 1, 12, 45))
    assert not sm.veille_allowed_now(d, datetime.datetime(2026, 12, 1, 10, 0))

    # Le minuteur de veille ne tourne que sur le menu ; a l'echeance -> veille
    controller.go_to_menu()
    token = controller._veille_token
    assert controller._veille_timer is not None
    controller.diaporama_settings["veille_hours_only"] = False
    controller._on_veille_timer(token, 30)
    assert controller.state == "veille"
    payload = controller.get_state_payload()
    assert payload["diaporama"]["banner_oc"] == "Vèni !" and payload["diaporama"]["order"] == "list"
    controller._on_veille_timer(token, 30)              # minuteur perime : ignore
    controller.start_quiz() if False else None
    controller.go_to_menu()
    controller.state = "quiz"
    controller._arm_veille_timer()
    assert controller._veille_timer is None             # jamais pendant une partie


def test_posters_and_old_database_column(tmp_path):
    import sqlite3
    data = tmp_path / "pc"
    data.mkdir()
    # Base d'avant la v1.5 : media_items sans la colonne fullscreen
    conn = sqlite3.connect(data / "maleta.db")
    conn.execute("CREATE TABLE media_items (id INTEGER PRIMARY KEY AUTOINCREMENT, filename TEXT NOT NULL, "
                 "media_type TEXT NOT NULL, caption TEXT, display_seconds INTEGER, active INTEGER NOT NULL DEFAULT 1, "
                 "sort_order INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    conn.execute("INSERT INTO media_items (filename, media_type) VALUES ('affiche.png', 'image'), ('photo.jpg', 'image')")
    conn.commit()
    conn.close()
    app, client = make_client(data, demo=False)
    controller = app.extensions["game_controller"]
    client.post("/admin/config/diaporama/affiches", data={"fullscreen": ["1"]})
    controller.go_to_veille()
    media = controller.get_state_payload()["media"]
    assert [(m["filename"], m["fullscreen"]) for m in media] == [("affiche.png", True), ("photo.jpg", False)]
    assert media[0]["display_seconds"] is None          # duree par defaut cote ecran
    assert client.get("/admin/config/maneta").status_code == 200
    page = client.get("/admin/config").get_data(as_text=True)
    assert "Manèta &amp; clavièr" in page and "Jòcs e interfàcia" in page and "Diaporama e velha" in page
