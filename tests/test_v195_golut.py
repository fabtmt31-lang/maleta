"""v1.95 : Calandreta golut revu -- alouette plus petite, « s'aparar » (ailes
sur la tete, bouton 2 / bas), apparitions equitables, nouveau mot au centre.
Le jeu tourne dans la page (canvas) : on verifie ici ce que le serveur
transmet, le reglage admin et la presence des elements dans la page."""

import pathlib

from test_v19_jocs import add_object, setup

JS = pathlib.Path(__file__).resolve().parents[1] / "maleta-occitana" / "static" / "js" / "kiosk-jocs-v19.js"


def start(tmp_path, **settings):
    app, client, gc = setup(tmp_path)
    for name in ("A", "B", "C"):
        add_object(client, name, drawing=True)
    if settings:
        client.post("/admin/config/jocs/calandreta_golut", data=settings)
    gc.start_golut()
    return app, client, gc


def test_shield_actions_forwarded(tmp_path):
    app, client, gc = start(tmp_path)
    sent = []
    original = gc.socketio.emit
    gc.socketio.emit = lambda event, data=None, **kw: sent.append((event, data))
    try:
        for action in ("quiz_b", "down", "vertadier_no", "duel_p1_b", "select", "left"):
            gc.on_action(action)
    finally:
        gc.socketio.emit = original
    golut = [data["action"] for event, data in sent if event == "golut_input"]
    assert golut == ["shield", "shield", "shield", "shield", "jump", "left"]
    assert gc.state == "golut"
    gc._cancel_all_timers()


def test_shield_setting(tmp_path):
    app, client, gc = start(tmp_path)
    assert gc.get_state_payload()["shield"] is True          # active par defaut
    gc._cancel_all_timers()
    page = client.get("/admin/config/jocs/calandreta_golut").get_data(as_text=True)
    assert 'name="shield"' in page and "S'aparar" in page
    client.post("/admin/config/jocs/calandreta_golut", data={"duration": "30", "jump": "1"})
    with app.app_context():
        from managers import settings_manager
        s = settings_manager.get_game_settings("calandreta_golut")
    assert s["shield"] is False and s["jump"] is True
    gc.start_golut()
    assert gc.get_state_payload()["shield"] is False
    gc._cancel_all_timers()


def test_kiosk_page_elements(tmp_path):
    app, client, gc = setup(tmp_path)
    page = client.get("/").get_data(as_text=True)
    for element in ('id="golut-newword"', 'id="golut-nw-word"', 'id="golut-shield-hint"', "s&#39;aparar"):
        assert element in page or element.replace("&#39;", "'") in page, element
    # Que le mot occitan : ni le dessin ni le francais (ce serait la reponse).
    for hint in ("golut-nw-pic", "golut-word-pic", "golut-nw-fr", "golut-word-fr"):
        assert hint not in page, hint


def test_game_rules_in_script():
    js = JS.read_text(encoding="utf-8")
    for rule in ("BIRD: 0.68", "SHIELD_TIME: 0.8", "SHIELD_WAIT: 2.0", "FAIR_GAP", "WORD_PAUSE: 1.6",
                 "function golutFairX", "function golutShield", "function golutShowCard", "function golutPuff",
                 'pose === "shield"', "pausedMs"):
        assert rule in js, rule
    assert "word-pic" not in js and "nw-pic" not in js and "name_fr" not in js.split("// ===================== Qué ausisses")[0]


def test_rounds_without_french(tmp_path):
    app, client, gc = start(tmp_path)
    rounds = gc.get_state_payload()["rounds"]
    assert rounds and all(r["name_oc"] and "name_fr" not in r for r in rounds)
    gc._cancel_all_timers()
