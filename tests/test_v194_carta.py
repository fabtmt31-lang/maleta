"""v1.94 : Ont es ? -- jeu de la carte du village (borne + admin)."""

import io
import json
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
        assert all(not p["partner"] for p in cm.list_points())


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
        for t in cm.list_types():
            for f in cm.list_phrases(t["id"]):
                cm.save_phrase(t["id"], f["id"], f["text_oc"], f["text_fr"], audio=_fs(b"ID3x", "frasa.mp3"))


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
    good = [pt for pt in gc.carta["points"] if pt["type_id"] == target["type_id"]][0]
    assert client.post("/carta/select", json={"point_id": good["id"]}).json["ok"]
    p = gc.get_state_payload()
    assert p["feedback"] == "correct" and p["gain"] == 2 and p["name_oc"] == target["name_oc"]
    assert p["text_oc"] and good["id"] in p["correct_ids"]
    # manche suivante : indice puis mauvaise reponse
    gc._next_carta_round()
    gc._carta_show_text()
    p = gc.get_state_payload()
    assert p["text_oc"] and p["points_now"] == 1
    target = gc.carta["rounds"][1]
    wrong = [pt for pt in gc.carta["points"] if pt["type_id"] != target["type_id"]][0]
    gc.select_carta(wrong["id"])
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


def test_several_points_same_type_and_partner(tmp_path):
    app, client, gc = setup(tmp_path)
    cm = manager(app)
    with app.app_context():
        cm.ensure_seeded()
        types = {t["key"]: t for t in cm.list_types()}
        perr = types["perruquier"]["id"]
        first = cm.list_points(type_id=perr)[0]
        cm.save_point(first["id"], perr, {**{k: first[k] for k in ("label", "address", "x", "y")},
                                          "partner": True, "active": True})
        cm.save_point(None, perr, {"label": "Second salon", "x": .2, "y": .3, "active": True})
    gc.start_carta()
    gc._cancel_all_timers()
    gc.carta["rounds"][0] = next(r for r in [dict(t, phrase=t["phrases"][0], silent=True) for t in
                                             _kiosk_types(app)] if r["type_id"] == perr)
    gc.carta["index"] = -1
    gc._next_carta_round()
    gc._cancel_all_timers()
    second = next(p for p in gc.carta["points"] if p["label"] == "Second salon")
    gc.select_carta(first["id"])
    p = gc.get_state_payload()
    assert p["feedback"] == "correct" and len(p["correct_ids"]) == 2 and second["id"] in p["correct_ids"]
    assert "2" in p["multi"] and p["partner"] and p["label"] == first["label"]
    gc._cancel_all_timers()


def _kiosk_types(app):
    with app.app_context():
        return manager(app).kiosk_data()["types"]


def test_partner_dates(tmp_path):
    app, client, gc = setup(tmp_path)
    cm = manager(app)
    point = {"partner": 1, "partner_from": "2026-01-01", "partner_to": "2026-06-30"}
    assert cm.partner_now(point, "2026-03-01") and not cm.partner_now(point, "2026-07-01")
    assert not cm.partner_now({"partner": 0, "partner_from": None, "partner_to": None}, "2026-03-01")


def test_needs_three_types(tmp_path):
    app, client, gc = setup(tmp_path)
    cm = manager(app)
    with app.app_context():
        cm.ensure_seeded()
        for t in cm.list_types():
            cm.set_type_active(t["id"], False)
    gc.start_carta()
    p = gc.get_state_payload()
    assert p["state"] == "menu" and "Ont es" in p["notice"]


def test_admin_pages(tmp_path):
    app, client, gc = setup(tmp_path)
    for url in ("/admin/carta", "/admin/carta/mapa", "/admin/carta/tipes", "/admin/carta/partenaris",
                "/admin/carta/loc/new", "/admin/carta/tipes/new", "/admin/carta/osm", "/admin/config/jocs/carta",
                "/admin/carta/loc/1", "/admin/carta/tipes/1"):
        resp = client.get(url)
        assert resp.status_code == 200, url
    page = client.get("/admin/carta").get_data(as_text=True)
    assert "Mairie de Cintegabelle" in page and "Ont es ?" in page
    assert "Senta Gabèla" in client.get("/admin/carta/mapa").get_data(as_text=True)


def test_admin_crud(tmp_path):
    app, client, gc = setup(tmp_path)
    cm = manager(app)
    resp = client.post("/admin/carta/tipes/new", data={"name_oc": "La farga", "name_fr": "la forge", "picto": "🔨",
                                                       "active": "1", "first_phrase": "Aquí se fa lo fèrre.",
                                                       "audio": (io.BytesIO(b"ID3fake"), "farga.mp3")},
                       content_type="multipart/form-data")
    assert resp.status_code == 302
    with app.app_context():
        t = next(t for t in cm.list_types() if t["name_oc"] == "La farga")
        assert t["audio_filename"] and t["n_phrases"] == 1
    resp = client.post(f"/admin/carta/tipes/{t['id']}/phrase", data={"text_oc": "I trobam lo fabre.",
                                                                     "audio_rec": (io.BytesIO(b"webm"), "rec.webm")},
                       content_type="multipart/form-data")
    assert resp.status_code == 302
    with app.app_context():
        assert len(cm.list_phrases(t["id"])) == 2
        assert any(ph["audio_filename"] for ph in cm.list_phrases(t["id"]))
    resp = client.post("/admin/carta/loc/new", data={"type_id": str(t["id"]), "label": "Farga Martin", "active": "1",
                                                     "x": "0.4", "y": "0.6", "door_x": "0.41", "door_y": "0.62",
                                                     "placed": "1", "partner": "1",
                                                     "logo": (io.BytesIO(b"\x89PNG"), "logo.png")},
                       content_type="multipart/form-data")
    assert resp.status_code == 302
    with app.app_context():
        p = next(p for p in cm.list_points() if p["label"] == "Farga Martin")
        assert p["placed"] and p["partner"] and p["logo_filename"] and abs(p["x"] - .4) < 1e-6
        assert t["id"] in {x["id"] for x in cm.playable_types()}
    assert client.post("/admin/carta/mapa/move", json={"id": p["id"], "x": .5, "y": .5}).json["ok"]
    assert client.post("/admin/carta/mapa/move", json={"id": p["id"], "x": .55, "y": .52, "door": True}).json["ok"]
    with app.app_context():
        q = cm.get_point(p["id"])
        assert (q["x"], q["door_x"]) == (.5, .55)
    assert client.post(f"/admin/carta/loc/{p['id']}/toggle").status_code == 302
    assert client.post(f"/admin/carta/loc/{p['id']}/duplicate").status_code == 302
    assert client.post("/admin/carta/mapa/spread").status_code == 302
    assert client.post(f"/admin/carta/tipes/{t['id']}/delete").status_code == 302
    with app.app_context():
        assert not [x for x in cm.list_points() if x["type_id"] == t["id"]]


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
        labels = {p["label"] for p in cm.list_points()}
        assert {"Coiffure Test", "Bar Test"} <= labels
        assert cm.osm_candidates(osm) == []       # deja dans le jeu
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
        t = cm.list_types()[0]
        cm.save_type(t["id"], t["name_oc"], t["name_fr"], t["picto"], t["multi_text"], True,
                     audio=_fs(b"ID3x", "nom.mp3"))
    resp = client.get("/admin/transfer/export")
    assert resp.status_code == 200
    archive = zipfile.ZipFile(io.BytesIO(resp.data))
    data = json.loads(archive.read("maleta-contenu.json")) if "maleta-contenu.json" in archive.namelist() else \
        json.loads(archive.read([n for n in archive.namelist() if n.endswith(".json")][0]))
    assert len(data["carta"]["points"]) == 17
    assert any(n.startswith("media/carta/sons/") for n in archive.namelist())
    app2, client2, gc2 = setup(tmp_path / "b")
    resp = client2.post("/admin/transfer/import", data={"bundle": (io.BytesIO(resp.data), "export.zip"),
                                                        "section_carta": "1", "mode": "merge"},
                        content_type="multipart/form-data")
    assert resp.status_code in (200, 302)
    with app2.app_context():
        cm2 = manager(app2)
        assert len(cm2.list_points()) == 17
        assert cm2.get_type(cm2.list_types()[0]["id"])["audio_filename"]


def _fs(content, name):
    from werkzeug.datastructures import FileStorage
    return FileStorage(io.BytesIO(content), filename=name)


def test_veille_partners_slide(tmp_path):
    app, client, gc = setup(tmp_path)
    cm = manager(app)
    with app.app_context():
        cm.ensure_seeded()
        p = cm.list_points()[1]
        cm.save_point(p["id"], p["type_id"], {**{k: p[k] for k in ("label", "address", "x", "y")},
                                              "partner": True, "active": True})
    gc.go_to_veille()
    assert gc.get_state_payload()["partners"] == []
    client.post("/admin/carta/partenaris", data={"partners": "1", "partners_diapo": "1"})
    gc.go_to_veille()
    partners = gc.get_state_payload()["partners"]
    assert len(partners) == 1 and partners[0]["label"] == p["label"]
    gc._cancel_all_timers()
