"""v1.8c : une seule Memòria (themes, taille selon le contenu, chrono, series,
score) et un seul Quiz (1 ou 2 joueurs)."""

import sys

from test_content_transfer import make_client


def seed(app, n_objects=14, n_label=7, villages=0):
    from db.database import get_db
    from managers import label_manager

    with app.app_context():
        db = get_db()
        for i in range(n_objects):
            db.execute("INSERT INTO objects (name_oc, name_fr, active, image_filename) VALUES (?, ?, 1, ?)",
                       (f"oc{i}", f"fr{i}", f"i{i}.png"))
        for i in range(villages):
            db.execute("INSERT INTO villages (name_fr, name_oc, active) VALUES (?, ?, 1)", (f"V{i}", f"Vo{i}"))
        db.commit()
        nadal = label_manager.create_label("Nadal")
        label_manager.add_label(list(range(1, n_label + 1)), nadal)
        small = label_manager.create_label("Petit")
        label_manager.add_label([1, 2], small)
        return nadal


def controller(app):
    sys.modules["config"].ACTION_LOCKOUT_SECONDS = 0
    return app.extensions["game_controller"]


def test_score_formula(tmp_path):
    make_client(tmp_path, demo=False)
    from managers.game_controller import memoria_score, memoria_streak_bonus

    assert memoria_score(6, 14, 72, 0, False)["score"] == 512
    assert memoria_score(6, 14, 72, 100, False)["score"] == 612
    assert memoria_score(12, 14, 72, 100, True)["score"] == 2 * (1000 - 50 - 288 + 100)
    assert memoria_score(6, 60, 400, 0, False)["score"] == 0
    assert [memoria_streak_bonus(n) for n in range(1, 6)] == [0, 0, 100, 150, 200]


def test_themes_and_sizes(tmp_path):
    app, _ = make_client(tmp_path, demo=False)
    nadal = seed(app)
    gc = controller(app)
    gc._open_memoria_choice("memoria")
    payload = gc.get_state_payload()
    assert payload["state"] == "memoria_choice" and payload["title"] == "Quin tèma ?"
    assert [o["label"] for o in payload["options"]] == ["Totes los objèctes", "Nadal"]  # pas de vilatges, Petit < 6
    # Nadal : 7 objets -> 6 parelhs seulement
    gc.on_action("right")
    gc.on_action("select")
    payload = gc.get_state_payload()
    assert payload["title"] == "Quantas cartas ?" and [o["pairs"] for o in payload["options"]] == [6]
    gc.on_action("select")
    assert gc.state == "memoria" and gc.memoria["total_pairs"] == 6
    ids = {c["pair_id"] for c in gc.memoria["cards"]}
    assert ids <= set(range(1, 8))
    assert gc.get_state_payload()["activity_label_oc"] == "Nadal"
    gc._cancel_all_timers()
    # Tous les objets (14) : 6 ou 12 parelhs
    gc._open_memoria_choice("memoria")
    gc.on_action("select")
    assert [o["pairs"] for o in gc.get_state_payload()["options"]] == [6, 12]
    gc._cancel_all_timers()
    assert nadal


def test_single_theme_goes_to_size(tmp_path):
    app, _ = make_client(tmp_path, demo=False)
    seed(app, n_objects=8, n_label=0)
    gc = controller(app)
    gc._open_memoria_choice("memoria")
    assert gc.get_state_payload()["title"] == "Quantas cartas ?"
    gc._cancel_all_timers()


def play_all(gc, wrong_first=0):
    cards = gc.memoria["cards"]
    pairs = {}
    for i, c in enumerate(cards):
        pairs.setdefault(c["pair_id"], []).append(i)
    order = list(pairs.values())
    for _ in range(wrong_first):
        a, b = order[0][0], order[1][0]
        for idx in (a, b):
            gc.memoria["cursor"] = idx
            gc._flip_memoria_card()
        gc._resolve_memoria_reveal(False)
    for k, (a, b) in enumerate(order):
        for idx in (a, b):
            gc.memoria["cursor"] = idx
            gc._flip_memoria_card()
        last = k == len(order) - 1
        if k == 2:
            assert gc.get_state_payload()["last_bonus"] == 100
        gc._resolve_memoria_reveal(last)


def test_streak_and_final_score(tmp_path):
    app, _ = make_client(tmp_path, demo=False)
    seed(app, n_objects=6, n_label=0)
    gc = controller(app)
    gc.start_memoria("memoria", 6)
    assert gc.get_state_payload()["elapsed"] is None
    play_all(gc, wrong_first=1)
    assert gc.state == "memoria_fin"
    payload = gc.get_state_payload()
    result = payload["result"]
    # 6 paires d'affilee apres 1 erreur : +100 +150 +200 +250
    assert result["bonus"] == 700 and result["extra_attempts"] == 1
    assert result["score"] == 1000 - 25 - 4 * payload["seconds"] + 700
    gc._cancel_all_timers()


def test_quiz_players(tmp_path):
    app, client = make_client(tmp_path, demo=False)
    client.post("/admin/quiz/new", data={
        "question_fr": "Q ?", "choice_a": "a", "choice_b": "b", "choice_c": "c", "correct_choice": "a"})
    gc = controller(app)
    from managers.game_controller import MENU_ACTIVITIES
    assert [a["id"] for a in MENU_ACTIVITIES] == ["troba_objecte", "vertadier", "memoria", "quiz_calandreta", "calandreta_golut", "que_ausisses", "carta", "escota_occitan", "anar_mai_luenh"]
    gc.go_to_menu()
    gc.menu_index = 3
    gc.on_action("select")
    payload = gc.get_state_payload()
    assert payload["state"] == "quiz_players" and [o["label"] for o in payload["options"]] == ["1 jogador", "2 jogadors"]
    gc.on_action("right")
    gc.on_action("select")
    assert gc.state == "duel"
    gc.go_to_menu()
    gc.menu_index = 3
    gc.on_action("select")
    gc.on_action("back")
    assert gc.state == "menu"
    # la rubrique Quiz regle aussi le Duèl
    client.post("/admin/config/jocs/quiz_calandreta", data={"seconds": "20", "count": "8",
                                                            "duel_seconds": "10", "duel_count": "5"})
    assert gc._game_setting("duel_occitan", "count", None) == 5
    assert gc._game_setting("quiz_calandreta", "seconds", None) == 20
    gc._cancel_all_timers()
