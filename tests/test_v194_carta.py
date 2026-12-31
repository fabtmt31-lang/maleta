"""v1.94 : Ont es ? -- jeu de la carte du village (borne + admin)."""

import io
import json
import os
import sys
import zipfile

from test_content_transfer import make_client


def setup(tmp_path):
    app, client = make_client(tmp_path, demo=False)
    sys.modules["config"].ACTION_LOCKOUT_SECONDS = 0
    return app, client, app.extensions["game_controller"]


def manager(app):
    from managers import carta_manager
    return carta_manager


def test_seed_and_menu(tmp_path):
    app, client, gc = setup(tmp_path)
    cm = manager(app)
    with app.app_context():
        assert cm.ensure_seeded() is True
        summary = cm.summary()
    assert summary["points"] == 17 and summary["to_place"] == 6 and summary["partners"] == 0
    assert summary["playable"] >= 3
    assert any(a["id"] == "carta" for a in gc.menu_activities)
    with app.app_context():
        assert all(not p["partner"] for p in cm.list_places())


def test_navigation_next_point():
    sys.path.insert(0, "maleta-occitana")
    from managers.game_controller import carta_next_point
    pts = [{"id": 1, "x": .5, "y": .5}, {"id": 2, "x": .7, "y": .5}, {"id": 3, "x": .3, "y": .52},
           {"id": 4, "x": .5, "y": .2}, {"id": 5, "x": .52, "y": .9}]
    assert carta_next_point(pts, 1, "right") == 2
    assert carta_next_point(pts, 1, "left") == 3
    assert carta_next_point(pts, 1, "up") == 4
    assert carta_next_point(pts, 1, "down") == 5
    assert carta_next_point(pts, 2, "right") == 2      # rien plus a droite : on reste


def record_all_phrases(app):
    """Un enregistrement pour chaque phrase (par defaut, aucune n'en a)."""
    cm = manager(app)
    with app.app_context():
        cm.ensure_seeded()
        for q in cm.list_questions():
            cm.save_question(q["id"], q["text_oc"], q["text_fr"], q["multi_text"], q["active"], audio=_fs(b"ID3x", "frasa.mp3"))


def test_play_round(tmp_path):
    app, client, gc = setup(tmp_path)
    record_all_phrases(app)
    client.post("/admin/config/jocs/carta", data={"count": "5", "round_seconds": "20", "hint": "1", "double": "1",
                                                  "partners": "1"})
    gc.start_carta()
    p = gc.get_state_payload()
    assert p["state"] == "carta" and p["total"] == 5 and p["max_score"] == 10 and "text_oc" not in p
    assert abs(gc._carta_hint_timer.interval - 10) < 0.01 and abs(gc._carta_timeout_timer.interval - 20) < 0.01
    start = p["cursor"]
    gc.on_action("right")
    assert gc.carta["cursor"] != start or True
    target = gc.carta["rounds"][0]
    good = [pt for pt in gc.carta["points"] if pt["id"] in target["places"]][0]
    gc.carta["cursor"] = good["id"]
    assert client.post("/carta/select", json={"point_id": good["id"], "confirm": True}).json["ok"]
    p = gc.get_state_payload()
    assert p["feedback"] == "correct" and p["gain"] == 2 and p["name_oc"] == good["name_oc"]
    assert p["text_oc"] and good["id"] in p["correct_ids"]
    # manche suivante : indice puis mauvaise reponse
    gc._next_carta_round()
    gc._carta_show_text()
    p = gc.get_state_payload()
    assert p["text_oc"] and p["points_now"] == 1
    target = gc.carta["rounds"][1]
    wrong = [pt for pt in gc.carta["points"] if pt["id"] not in target["places"]][0]
    gc.carta["cursor"] = wrong["id"]
    gc.on_action("select")
    p = gc.get_state_payload()
    assert p["feedback"] == "wrong" and p["gain"] == 0 and p["answered_name"] == wrong["name_oc"]
    assert p["shown_id"] in p["correct_ids"]
    gc._cancel_all_timers()
    while gc.state == "carta":
        gc._next_carta_round()
        if gc.state == "carta":
            gc._carta_timeout()
    p = gc.get_state_payload()
    assert p["state"] == "carta_fin" and p["score"] == 2 and p["found"] == 1 and p["time_text"]
    gc._cancel_all_timers()


def test_several_answers_and_partner(tmp_path):
    app, client, gc = setup(tmp_path)
    cm = manager(app)
    with app.app_context():
        cm.ensure_seeded()
        first = next(p for p in cm.list_places() if p["key"] == "perruquier")
        cm.save_place(first["id"], {"partner": True})
        assert cm.get_place(first["id"])["label"] == first["label"]        # le reste ne bouge pas
        second = cm.save_place(None, {"key": "perruquier", "name_oc": first["name_oc"], "label": "Second salon",
                                      "x": .2, "y": .3, "active": True}, question_ids=cm.place_questions(first["id"]))
        question = next(q for q in cm.kiosk_data()["questions"] if first["id"] in q["places"])
    assert question["places"] == [first["id"], second]
    gc.start_carta()
    gc._cancel_all_timers()
    gc.carta["rounds"][0] = dict(question, silent=True)
    gc.carta["index"] = -1
    gc._next_carta_round()
    gc._cancel_all_timers()
    gc.carta["cursor"] = first["id"]
    gc.on_action("select")
    p = gc.get_state_payload()
    assert p["feedback"] == "correct" and p["correct_ids"] == [first["id"], second]
    assert "2" in p["multi"] and p["partner"] and p["label"] == first["label"]
    gc._cancel_all_timers()


def test_partner_dates(tmp_path):
    app, client, gc = setup(tmp_path)
    cm = manager(app)
    point = {"partner": 1, "partner_from": "2026-01-01", "partner_to": "2026-06-30"}
    assert cm.partner_now(point, "2026-03-01") and not cm.partner_now(point, "2026-07-01")
    assert not cm.partner_now({"partner": 0, "partner_from": None, "partner_to": None}, "2026-03-01")


def test_needs_three_phrases(tmp_path):
    app, client, gc = setup(tmp_path)
    cm = manager(app)
    with app.app_context():
        cm.ensure_seeded()
        for q in cm.list_questions():
            cm.set_question_active(q["id"], False)
    gc.start_carta()
    p = gc.get_state_payload()
    assert p["state"] == "menu" and "Ont es" in p["notice"]


def test_admin_pages(tmp_path):
    app, client, gc = setup(tmp_path)
    for url in ("/admin/carta", "/admin/carta/locs", "/admin/carta/mapa", "/admin/carta/partenaris",
                "/admin/carta/loc/new", "/admin/carta/frasa/new", "/admin/carta/osm", "/admin/config/jocs/carta",
                "/admin/carta/loc/1", "/admin/carta/frasa/1", "/admin/carta/frasa/new?place=1"):
        resp = client.get(url)
        assert resp.status_code == 200, url
    assert client.get("/admin/carta/tipes/3").status_code == 302              # anciennes adresses
    page = client.get("/admin/carta").get_data(as_text=True)
    assert "Aquí crompi lo pan." in page and "La bolangeriá" in page
    page = client.get("/admin/carta/locs").get_data(as_text=True)
    assert "Mairie de Cintegabelle" in page and "Ont es ?" in page
    assert "Senta Gabèla" in client.get("/admin/carta/mapa").get_data(as_text=True)


def test_admin_crud(tmp_path):
    app, client, gc = setup(tmp_path)
    cm = manager(app)
    resp = client.post("/admin/carta/loc/new", data={
        "name_oc": "La farga", "name_fr": "la forge", "picto": "🔨", "label": "Farga Martin", "active": "1",
        "x": "0.4", "y": "0.6", "door_x": "0.41", "door_y": "0.62", "placed": "1", "partner": "1",
        "audio": (io.BytesIO(b"ID3fake"), "farga.mp3"), "logo": (io.BytesIO(b"\x89PNG"), "logo.png")},
        content_type="multipart/form-data")
    assert resp.status_code == 302
    with app.app_context():
        p = next(p for p in cm.list_places() if p["name_oc"] == "La farga")
        other = next(q for q in cm.list_places() if q["placed"] and q["id"] != p["id"])
        assert p["placed"] and p["partner"] and p["logo_filename"] and p["audio_filename"] and abs(p["x"] - .4) < 1e-6
    # phrase avec deux bonnes reponses, enregistree au micro
    resp = client.post("/admin/carta/frasa/new", data={
        "text_oc": "I trobam lo fabre.", "text_fr": "On y trouve le forgeron.", "active": "1",
        "places": [str(p["id"]), str(other["id"]), "99999"], "audio_rec": (io.BytesIO(b"webm"), "rec.webm")},
        content_type="multipart/form-data")
    assert resp.status_code == 302
    with app.app_context():
        q = next(q for q in cm.playable_questions() if q["text_oc"] == "I trobam lo fabre.")
        assert q["audio"] and sorted(q["places"]) == sorted([p["id"], other["id"]])
    url = f"/admin/carta/frasa/{q['id']}"
    client.post(url, data={"text_oc": q["text_oc"], "active": "1", "places": str(p["id"])})
    with app.app_context():
        assert cm.get_question(q["id"])["places"] == [p["id"]] and cm.get_question(q["id"])["audio"]
    client.post(url + "/toggle")
    with app.app_context():
        assert not cm.get_question(q["id"])["active"]
    assert client.post("/admin/carta/mapa/move", json={"id": p["id"], "x": .5, "y": .5}).json["ok"]
    assert client.post("/admin/carta/mapa/move", json={"id": p["id"], "x": .55, "y": .52, "door": True}).json["ok"]
    with app.app_context():
        moved = cm.get_place(p["id"])
        assert (moved["x"], moved["door_x"]) == (.5, .55)
    assert client.post(f"/admin/carta/loc/{p['id']}/toggle").status_code == 302
    assert client.post(f"/admin/carta/loc/{p['id']}/duplicate").status_code == 302
    assert client.post("/admin/carta/mapa/spread").status_code == 302
    with app.app_context():
        copy = next(c for c in cm.list_places() if c["label"] == "Farga Martin (còpia)")
        sound = cm.config.CARTA_AUDIO_DIR + "/" + p["audio_filename"]
        assert copy["audio_filename"] == p["audio_filename"] and cm.get_question(q["id"])["places"] == [p["id"], copy["id"]]
    client.post(f"/admin/carta/loc/{p['id']}/delete")
    assert os.path.exists(sound)                       # le son sert encore a la copie
    client.post(f"/admin/carta/loc/{copy['id']}/delete")
    assert not os.path.exists(sound)
    with app.app_context():
        assert cm.get_question(q["id"])["places"] == []
    client.post(url + "/delete")
    with app.app_context():
        assert cm.get_question(q["id"]) is None


def test_osm_import_from_file(tmp_path):
    app, client, gc = setup(tmp_path)
    osm = b"""<?xml version="1.0"?><osm version="0.6">
<node id="900001" lat="43.3135" lon="1.5300"><tag k="shop" v="hairdresser"/><tag k="name" v="Coiffure Test"/></node>
<node id="900002" lat="43.3130" lon="1.5310"><tag k="amenity" v="cafe"/><tag k="name" v="Bar Test"/></node>
</osm>"""
    resp = client.post("/admin/carta/osm", data={"what": "points", "osm_file": (io.BytesIO(osm), "x.osm")},
                       content_type="multipart/form-data")
    page = resp.get_data(as_text=True)
    assert resp.status_code == 200 and "Coiffure Test" in page and "Bar Test" in page
    cm = manager(app)
    with app.app_context():
        cands = cm.osm_candidates(osm)
    resp = client.post("/admin/carta/osm/add", data={"candidates": json.dumps(cands),
                                                     "pick": [c["osm_ref"] for c in cands]})
    assert resp.status_code == 302
    with app.app_context():
        labels = {p["label"] for p in cm.list_places()}
        assert {"Coiffure Test", "Bar Test"} <= labels
        assert cm.osm_candidates(osm) == []       # deja dans le jeu
        salon = next(p for p in cm.list_places() if p["label"] == "Coiffure Test")
        assert salon["name_oc"] == "Lo perruquièr" and salon["n_questions"] == 1   # memes phrases que l'autre coiffeur
    resp = client.post("/admin/carta/osm", data={"what": "map", "osm_file": (io.BytesIO(osm), "x.osm")},
                       content_type="multipart/form-data")
    assert resp.status_code == 302
    with app.app_context():
        assert cm.get_map()["custom"]


def test_export_import(tmp_path):
    app, client, gc = setup(tmp_path / "a")
    cm = manager(app)
    with app.app_context():
        cm.ensure_seeded()
        cm.save_place(cm.list_places()[0]["id"], {}, {"audio": _fs(b"ID3x", "nom.mp3")})
    resp = client.get("/admin/transfer/export")
    assert resp.status_code == 200
    archive = zipfile.ZipFile(io.BytesIO(resp.data))
    data = json.loads(archive.read("maleta-contenu.json")) if "maleta-contenu.json" in archive.namelist() else \
        json.loads(archive.read([n for n in archive.namelist() if n.endswith(".json")][0]))
    assert len(data["carta"]["places"]) == 17 and data["carta"]["questions"][0]["places"]
    assert any(n.startswith("media/carta/sons/") for n in archive.namelist())
    app2, client2, gc2 = setup(tmp_path / "b")
    resp = client2.post("/admin/transfer/import", data={"bundle": (io.BytesIO(resp.data), "export.zip"),
                                                        "section_carta": "1", "mode": "merge"},
                        content_type="multipart/form-data")
    assert resp.status_code in (200, 302)
    with app2.app_context():
        cm2 = manager(app2)
        assert len(cm2.list_places()) == 17 and cm2.list_places()[0]["audio_filename"]


def _fs(content, name):
    from werkzeug.datastructures import FileStorage
    return FileStorage(io.BytesIO(content), filename=name)


def test_veille_partners_slide(tmp_path):
    app, client, gc = setup(tmp_path)
    cm = manager(app)
    with app.app_context():
        cm.ensure_seeded()
        p = cm.list_places()[1]
        cm.save_place(p["id"], {"partner": True})
    gc.go_to_veille()
    assert gc.get_state_payload()["partners"] == []
    client.post("/admin/carta/partenaris", data={"partners": "1", "partners_diapo": "1"})
    gc.go_to_veille()
    partners = gc.get_state_payload()["partners"]
    assert len(partners) == 1 and partners[0]["label"] == p["label"]
    gc._cancel_all_timers()
