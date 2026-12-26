"""v1.9 : Calandreta golut (alouette qui attrape les dessins) et
Qué ausisses ? (ecouter un mot, choisir l'image ou poser l'objet)."""

import io
import sys

from test_content_transfer import make_client
from test_v18_etiquettes import png


def setup(tmp_path):
    app, client = make_client(tmp_path, demo=False)
    sys.modules["config"].ACTION_LOCKOUT_SECONDS = 0
    return app, client, app.extensions["game_controller"]


def add_object(client, name, drawing=False, image=True, audio=True, labels=()):
    data = {"name_oc": name, "name_fr": name + "-fr", "labels": [str(l) for l in labels]}
    if image:
        data["image"] = (png("RGB"), name + ".png")
    if audio:
        data["audio"] = (io.BytesIO(b"ID3fake"), name + ".mp3")
    if drawing:
        data["drawing"] = (png("RGBA"), name + "-d.png")
        data["drawing_game"] = "on"
    resp = client.post("/admin/objects/new", data=data, content_type="multipart/form-data")
    assert resp.status_code == 302


def test_menu_has_both_games(tmp_path):
    app, client, gc = setup(tmp_path)
    gc.go_to_menu()
    ids = [a["id"] for a in gc.get_state_payload()["activities"]]
    assert "calandreta_golut" in ids and "que_ausisses" in ids
    page = client.get("/").get_data(as_text=True)
    assert 'id="golut-canvas"' in page and 'id="qa-choices"' in page and "kiosk-jocs-v19.js" in page


def test_golut_needs_drawings(tmp_path):
    app, client, gc = setup(tmp_path)
    add_object(client, "Pòma", drawing=True)
    add_object(client, "Pera")                     # pas de dessin : ignore
    gc.start_golut()
    assert gc.state == "menu" and "almens 3" in gc.get_state_payload()["notice"]


def test_golut_play_and_record(tmp_path):
    app, client, gc = setup(tmp_path)
    for name in ("Pòma", "Pera", "Prima", "Fromatge"):
        add_object(client, name, drawing=True)
    client.post("/admin/config/jocs/calandreta_golut", data={"duration": "30"})
    client.post("/admin/config/jocs/calandreta_golut/records", data={"action": "settings", "records": "1"})
    gc.start_golut()
    payload = gc.get_state_payload()
    assert payload["state"] == "golut" and payload["duration"] == 30
    assert len(payload["rounds"]) == 4 and len(payload["items"]) == 4
    assert all(r["name_oc"] and r["audio"] for r in payload["rounds"])
    assert all(a["id"] != b["id"] for a, b in zip(payload["rounds"], payload["rounds"][1:]))
    assert payload["items"][0]["drawing"].endswith(".png")

    assert client.post("/golut/end", json={"id": payload["id"] + 1, "score": 50}).status_code in (200, 400, 409)
    assert gc.state == "golut"                       # mauvaise partie : ignore
    client.post("/golut/end", json={"id": payload["id"], "score": 999999, "good": 9, "bad": 2,
                                    "best_streak": 5, "rounds_full": 2})
    fin = gc.get_state_payload()
    assert fin["state"] == "golut_fin" and fin["score"] == 10 * 9 + 5 * 45 + 5 * 4   # maximum possible avec 9 bons objets
    assert fin["good"] == 9 and fin["best_streak"] == 5 and fin["record"]["all_rank"] == 1
    gc._cancel_all_timers()
    gc.on_action("select")
    assert gc.state == "initials"


def test_golut_inputs(tmp_path):
    app, client, gc = setup(tmp_path)
    for name in ("A", "B", "C"):
        add_object(client, name, drawing=True)
    gc.start_golut()
    sent = []
    original = gc.socketio.emit
    gc.socketio.emit = lambda event, data=None, **kw: sent.append((event, data))
    try:
        gc.on_action("left")
        gc.on_action("select")
    finally:
        gc.socketio.emit = original
    assert ("golut_input", {"action": "left"}) in sent and ("golut_input", {"action": "jump"}) in sent
    gc.on_action("back")
    assert gc.state == "menu"


def test_que_ausisses_images(tmp_path):
    app, client, gc = setup(tmp_path)
    for name in ("Pòma", "Pera", "Prima", "Fromatge", "Pan"):
        add_object(client, name)
    add_object(client, "Mut", audio=False)          # sans son : ignore
    client.post("/admin/config/jocs/que_ausisses", data={"count": "5", "mode": "images", "hint": "1", "double": "1"})
    client.post("/admin/config/jocs/que_ausisses/records", data={"action": "settings", "records": "1"})
    gc.start_qa()
    p = gc.get_state_payload()
    assert p["state"] == "que_ausisses" and p["total"] == 5 and len(p["choices"]) == 4
    assert "word" not in p and p["audio"].endswith(".mp3")
    gc._qa_show_word()
    assert gc.get_state_payload()["word"]
    gc.on_action("quiz_b")
    assert gc.get_state_payload()["replay"] == 1
    for n in range(5):
        p = gc.get_state_payload()
        target = gc.qa["words"][gc.qa["index"]]["id"]
        index = [c["id"] for c in p["choices"]].index(target)
        if n == 4:
            index = (index + 1) % 4                  # une erreur
        client.post("/que_ausisses/select", json={"index": index})
        p = gc.get_state_payload()
        assert p["feedback"] == ("wrong" if n == 4 else "correct") and p["correct_id"] == target
        gc._next_qa_word()
    fin = gc.get_state_payload()
    # mot 1 apres l'indice (+1), mots 2 a 4 avant (+2), mot 5 faux
    assert fin["state"] == "que_ausisses_fin" and fin["score"] == 7 and fin["total"] == 5 and fin["max_score"] == 10
    assert fin["record"]["all_rank"] == 1 and fin["time_text"].startswith("Temps total")
    gc._cancel_all_timers()


def test_que_ausisses_needs_four(tmp_path):
    app, client, gc = setup(tmp_path)
    for name in ("A", "B", "C"):
        add_object(client, name)
    gc.start_qa()
    assert gc.state == "menu" and "almens 4" in gc.get_state_payload()["notice"]


def test_que_ausisses_nfc(tmp_path):
    app, client, gc = setup(tmp_path)
    for name in ("A", "B", "C"):
        add_object(client, name, image=False)
    with app.app_context():
        from managers import object_manager
        for i, obj in enumerate(object_manager.list_objects(only_active=True)):
            object_manager.pair_tag(f"UID{i}", obj["id"])
    client.post("/admin/config/jocs/que_ausisses", data={"count": "5", "mode": "nfc", "hint": "1", "double": "1"})
    gc.start_qa()
    p = gc.get_state_payload()
    assert p["mode"] == "nfc" and p["total"] == 3 and p["choices"] == []
    target = gc.qa["words"][0]["id"]
    with app.app_context():
        from managers import object_manager
        uid = next(t["uid"] for t in object_manager.list_tags_for_object(target))
    gc.on_tag_scanned(uid)
    p = gc.get_state_payload()
    assert p["feedback"] == "correct" and gc.qa["score"] == 2
    gc._cancel_all_timers()


def test_admin_pages(tmp_path):
    app, client, gc = setup(tmp_path)
    golut = client.get("/admin/config/jocs/calandreta_golut").get_data(as_text=True)
    assert "Durée" in golut or "durée" in golut
    qa = client.get("/admin/config/jocs/que_ausisses").get_data(as_text=True)
    assert "nfc" in qa.lower()
    client.post("/admin/config/jocs/que_ausisses", data={"count": "15", "mode": "nfc"})
    with app.app_context():
        from managers import settings_manager
        s = settings_manager.get_game_settings("que_ausisses")
    assert s["count"] == 15 and s["mode"] == "nfc"


def test_golut_drawing_report_and_tick(tmp_path):
    """v1.91 : photo seule, dessin ajoute plus tard a un objet existant (case
    cochee par defaut), dessin non coche -> bouton pour tout valider."""
    app, client, gc = setup(tmp_path)
    for name in ("A", "B", "C"):
        add_object(client, name)                     # photos seulement
    gc.start_golut()
    assert "ara : 0" in gc.get_state_payload()["notice"]
    page = client.get("/admin/config/jocs/calandreta_golut").get_data(as_text=True)
    assert "pas de dessin (photo seule)" in page
    form = client.get("/admin/objects/1/edit").get_data(as_text=True)
    assert 'name="drawing_game" checked' in form    # pas encore de dessin : coche par defaut
    client.post("/admin/objects/1/edit", data={"name_oc": "A", "name_fr": "a", "active": "on",
                                               "drawing": (png("RGBA"), "a.png"), "drawing_game": "on"},
                content_type="multipart/form-data")
    for oid in (2, 3):                               # dessins ajoutes sans cocher la case
        client.post(f"/admin/objects/{oid}/edit", data={"name_oc": "X", "name_fr": "x", "active": "on",
                                                        "drawing": (png("RGBA"), "x.png")},
                    content_type="multipart/form-data")
    page = client.get("/admin/config/jocs/calandreta_golut").get_data(as_text=True)
    assert "case non cochée" in page and "tick_drawings" in page
    client.post("/admin/config/jocs/calandreta_golut", data={"action": "tick_drawings"})
    gc.start_golut()
    assert gc.state == "golut"
    gc.on_action("back")


def test_maneta_info_sections(tmp_path):
    app, client, gc = setup(tmp_path)
    page = client.get("/admin/config/maneta").get_data(as_text=True)
    for section in ("volet-escota_occitan", "volet-calandreta_golut", "volet-que_ausisses"):
        assert section in page
    assert "pause / reprendre" in page and "revenir à la liste" in page


def test_que_ausisses_timer_and_hint(tmp_path):
    """v1.92 : indice a mi-temps, temps ecoule = faux, reglages."""
    app, client, gc = setup(tmp_path)
    for name in ("Pòma", "Pera", "Prima", "Fromatge"):
        add_object(client, name)
    client.post("/admin/config/jocs/que_ausisses", data={"count": "5", "mode": "images", "word_seconds": "10",
                                                         "hint": "1", "double": "1", "blanks": "1"})
    gc.start_qa()
    p = gc.get_state_payload()
    assert p["word_ms"] == 10000 and p["points_now"] == 2 and "word" not in p
    assert set(p["blanks"]) <= {"_", " ", "'"} and p["max_score"] == 8
    assert abs(gc._qa_word_timer.interval - 5) < 0.01 and abs(gc._qa_timeout_timer.interval - 10) < 0.01
    gc._qa_show_word()
    p = gc.get_state_payload()
    assert p["word"] and p["points_now"] == 1 and "blanks" not in p
    gc._qa_timeout()
    p = gc.get_state_payload()
    assert p["feedback"] == "timeout" and p["points"] == 0 and gc.qa["score"] == 0
    gc._cancel_all_timers()
    gc.go_to_menu()
    client.post("/admin/config/jocs/que_ausisses", data={"count": "5", "mode": "images", "word_seconds": "20"})
    gc.start_qa()
    p = gc.get_state_payload()
    assert not p["hint"] and p["points_now"] == 1 and p["max_score"] == 4 and gc._qa_word_timer is None or \
        not gc._qa_word_timer.is_alive()
    gc._cancel_all_timers()
