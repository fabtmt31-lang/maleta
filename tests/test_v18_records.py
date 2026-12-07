"""v1.8d : recòrds -- temps total, initiales (4 lettres ou passer), tableaux
du jour et de toujours, admin (activer, retirer, remise a zero)."""

import sys

from test_content_transfer import make_client


def setup(tmp_path, n_questions=3):
    app, client = make_client(tmp_path, demo=False)
    sys.modules["config"].ACTION_LOCKOUT_SECONDS = 0
    for i in range(n_questions):
        client.post("/admin/quiz/new", data={"question_fr": f"Q{i} ?", "choice_a": "a", "choice_b": "b",
                                             "choice_c": "c", "correct_choice": "a"})
    return app, client, app.extensions["game_controller"]


def play_quiz(gc, answers):
    gc.start_quiz()
    for choice in answers:
        gc._handle_quiz_answer(choice)
        gc._advance_quiz()
    gc._cancel_all_timers()


def test_disabled_by_default(tmp_path):
    app, client, gc = setup(tmp_path)
    play_quiz(gc, "aaa")
    assert gc.state == "quiz_fin" and gc.pending_record is None
    assert gc.get_state_payload()["time_text"].startswith("Temps total")
    gc._after_fin()
    assert gc.state == "menu" and "records" not in gc.menu_extras


def test_initials_and_ranking(tmp_path):
    app, client, gc = setup(tmp_path)
    client.post("/admin/config/jocs/quiz_calandreta/records", data={"action": "settings", "records": "1"})
    assert gc.menu_extras[0] == "records"
    play_quiz(gc, "aab")
    assert gc.get_state_payload()["record"] == {"day_rank": 1, "all_rank": 1}
    gc.on_action("select")                       # ecran de fin -> initiales
    assert gc.state == "initials"
    for action in ("down", "right", "up", "right"):   # A, puis Z, puis case vide
        gc.on_action(action)
    payload = gc.get_state_payload()
    assert payload["letters"] == ["A", "Z", None, None] and payload["pos"] == 2
    gc.set_initials_text("léa")
    gc.on_action("select")
    assert gc.state == "records"
    payload = gc.get_state_payload()
    assert payload["day"][0]["initials"] == "LA"  # « é » ignore : lettres A-Z seulement
    assert payload["day"][0]["score_text"] == "2/3" and payload["highlight"] == payload["day"][0]["id"]
    gc.on_action("back")
    assert gc.state == "menu"

    # meme score, plus lent : classe apres ; « 2 » = ne pas s'inscrire
    with app.app_context():
        from managers import records_manager
        records_manager.add("quiz_calandreta", "TOM", 2, 999999, "2/3")
        assert [r["initials"] for r in records_manager.top("quiz_calandreta")][1] == "TOM"
        assert records_manager.rank_of("quiz_calandreta", 2, 0)[0] == 1
        assert records_manager.qualifies("quiz_calandreta", 0, 0) is None
    play_quiz(gc, "aaa")
    gc._after_fin()
    gc.on_action("quiz_b")
    assert gc.state == "menu"
    with app.app_context():
        assert len(records_manager.top("quiz_calandreta", "all")) == 2


def test_duel_winner_only_and_admin(tmp_path):
    app, client, gc = setup(tmp_path, n_questions=2)
    client.post("/admin/config/jocs/quiz_calandreta/records", data={"action": "settings", "records": "1"})
    gc.start_duel()
    for _ in range(2):
        gc._handle_duel_answer("p2", gc.duel["questions"][gc.duel["index"]]["correct_choice"])
        gc._handle_duel_answer("p1", "z")
        gc._advance_duel()
    gc._cancel_all_timers()
    assert gc.pending_record["board"] == "duel_occitan" and gc.pending_record["player"] == "p2"
    assert "J1" in gc.get_state_payload()["time_text"]
    gc._after_fin()
    assert gc.get_state_payload()["player"] == "p2"
    gc.set_initials_text("ZOE")
    gc._save_initials()
    gc._cancel_all_timers()
    page = client.get("/admin/config/jocs/quiz_calandreta").get_data(as_text=True)
    assert "ZOE" in page and "Duèl" in page
    with app.app_context():
        from managers import records_manager
        sid = records_manager.top("duel_occitan")[0]["id"]
    client.post("/admin/config/jocs/quiz_calandreta/records", data={"action": "delete", "score_id": str(sid)})
    with app.app_context():
        assert records_manager.top("duel_occitan") == []
        records_manager.add("quiz_calandreta", "AB", 1, 10, "1/2")
    client.post("/admin/config/jocs/quiz_calandreta/records", data={"action": "reset_all"})
    with app.app_context():
        assert records_manager.top("quiz_calandreta", "all") == []


def test_memoria_board_and_diaporama(tmp_path):
    app, client, gc = setup(tmp_path, n_questions=0)
    client.post("/admin/config/jocs/memoria/records",
                data={"action": "settings", "records": "1", "records_diapo": "1"})
    with app.app_context():
        from managers import records_manager
        records_manager.add("memoria_6", "LEA", 612, 72000, "612 punts")
    gc.go_to_veille()
    payload = gc.get_state_payload()
    assert payload["records"][0]["rows"][0]["initials"] == "LEA"
    gc.go_to_menu()
    gc.open_records()
    payload = gc.get_state_payload()
    assert [b["key"] for b in payload["boards"]] == ["memoria_6", "memoria_12"]
    gc.on_action("right")
    assert gc.get_state_payload()["index"] == 1
    gc._cancel_all_timers()
