"""v1.8 : Escota occitan -- admin (rubriques, ajout), borne (liste, filtre,
lecture, pause, fin), statistiques et export / import."""

import io
import sys

from test_content_transfer import make_client


def add(client, title, rubric_id=None, new_rubric="", lyrics="", name="son.mp3"):
    data = {"title": title, "rubric_id": str(rubric_id or ""), "new_rubric": new_rubric, "lyrics": lyrics,
            "duration": "95", "media": (io.BytesIO(b"ID3fake"), name)}
    return client.post("/admin/escota/new", data=data, content_type="multipart/form-data", follow_redirects=True)


def rubrics(app):
    from managers import escota_manager
    with app.app_context():
        return {r["name"]: r["id"] for r in escota_manager.list_rubrics()}


def test_admin_rubrics_and_items(tmp_path):
    app, client = make_client(tmp_path, demo=False)
    r = rubrics(app)
    assert list(r) == ["Cançons", "Contes", "Vidèos", "Entrevistas"]
    page = add(client, "Se canta", r["Cançons"], lyrics="Se canta, que cante\nCanta pas per ieu")
    assert "« Se canta » ajouté" in page.get_data(as_text=True)
    add(client, "Lo lop", new_rubric="contes")              # pas de doublon (accents / majuscules)
    add(client, "Teatre", new_rubric="Teatre")
    assert list(rubrics(app)) == ["Cançons", "Contes", "Vidèos", "Entrevistas", "Teatre"]
    page = client.post("/admin/escota/rubricas", data={"action": "add", "name": "VIDEOS"}, follow_redirects=True)
    assert "existe déjà" in page.get_data(as_text=True)
    page = add(client, "Mauvais", name="x.exe")
    assert "Fichier refusé" in page.get_data(as_text=True)
    listing = client.get("/admin/escota").get_data(as_text=True)
    assert "Se canta" in listing and "1:35" in listing and "Lo lop" in listing
    client.post("/admin/escota/rubricas", data={"action": "delete", "rubric_id": rubrics(app)["Teatre"]})
    from managers import escota_manager
    with app.app_context():
        items = {i["title"]: i for i in escota_manager.list_items()}
    assert items["Teatre"]["rubric_id"] is None
    assert items["Lo lop"]["rubric_name"] == "Contes"
    # Page de reglages du jeu
    page = client.get("/admin/config/jocs/escota_occitan").get_data(as_text=True)
    assert "Ouvrir Escota occitan" in page and 'data-tab="records"' not in page


def test_kiosk_flow_and_stats(tmp_path):
    app, client = make_client(tmp_path, demo=False)
    sys.modules["config"].ACTION_LOCKOUT_SECONDS = 0
    gc = app.extensions["game_controller"]
    gc.go_to_menu()
    gc.menu_index = [a["id"] for a in gc.menu_activities].index("escota_occitan")
    gc.on_action("select")
    assert gc.state == "menu" and "pas encara" in gc.menu_notice

    r = rubrics(app)
    add(client, "Se canta", r["Cançons"], lyrics="Se canta")
    add(client, "Lo lop", r["Contes"])
    add(client, "Clip", r["Vidèos"], name="clip.mp4")
    gc.go_to_menu()
    gc.menu_index = [a["id"] for a in gc.menu_activities].index("escota_occitan")
    gc.on_action("select")
    payload = gc.get_state_payload()
    assert payload["state"] == "escota" and len(payload["items"]) == 3
    assert [x["name"] for x in payload["rubrics"]] == ["Tot", "Cançons", "Contes", "Vidèos"]
    gc.on_action("down")                                   # filtre Cançons
    payload = gc.get_state_payload()
    assert [i["title"] for i in payload["items"]] == ["Se canta"]
    gc.on_action("down")
    gc.on_action("down")                                   # Vidèos
    assert gc.get_state_payload()["items"][0]["kind"] == "video"
    gc.on_action("up")
    gc.on_action("up")
    gc.on_action("up")                                     # retour a Tot
    gc.on_action("right")
    gc.on_action("select")
    payload = gc.get_state_payload()
    assert payload["state"] == "escota_play" and payload["playing"]["title"] == "Lo lop"
    assert gc._idle_timer is None                          # pas de retour au menu pendant l'ecoute

    sent = []
    gc.socketio.emit = lambda event, data=None, **kw: sent.append((event, data))
    gc.on_action("select")
    assert gc.escota["paused"] and ("escota_control", {"cmd": "pause"}) in sent
    assert gc._idle_timer is not None
    gc.on_action("right")
    assert ("escota_control", {"cmd": "seek", "delta": 10}) in sent
    gc.on_action("select")
    assert not gc.escota["paused"] and gc._idle_timer is None
    # Un objet pose pendant l'ecoute est ignore
    gc.on_tag_scanned("NOPE")
    assert gc.state == "escota_play"
    # Fin de lecture signalee par l'ecran -> liste
    playing = gc.escota["playing"]["id"]
    client.post("/escota/ended", json={"id": playing + 999})
    assert gc.state == "escota_play"
    client.post("/escota/ended", json={"id": playing})
    assert gc.state == "escota"
    client.post("/escota/select", json={"index": 0})
    assert gc.state == "escota_play"
    gc.on_action("back")
    assert gc.state == "escota"
    gc.on_action("back")
    assert gc.state == "menu"

    from managers import stats_manager
    import sqlite3
    conn = sqlite3.connect(sys.modules["config"].DATABASE_PATH)
    rows = conn.execute("SELECT detail FROM stats_sessions WHERE activity = 'escota_occitan'").fetchall()
    assert [r[0] for r in rows] == ["Lo lop", "Se canta"]
    assert "escota_occitan" in stats_manager.ACTIVITIES


def test_export_import(tmp_path):
    app, client = make_client(tmp_path / "a", demo=False)
    from managers import content_transfer
    add(client, "Se canta", rubrics(app)["Cançons"], lyrics="Se canta, que cante")
    add(client, "Teatre", new_rubric="Teatre")
    with app.app_context():
        name, payload = content_transfer.build_export()
    import json
    import zipfile
    zf = zipfile.ZipFile(io.BytesIO(payload))
    data = json.loads(zf.read("maleta-contenu.json"))
    assert [i["rubric"] for i in data["escota_items"]] == ["Cançons", "Teatre"]
    assert any(n.startswith("media/escota/") for n in zf.namelist())
    assert "Se canta" in zf.read("tableur/escota_items.csv").decode("utf-8-sig")

    app2, client2 = make_client(tmp_path / "b", demo=False)
    from managers import content_transfer, escota_manager
    with app2.app_context():
        data, archive = content_transfer.read_bundle(io.BytesIO(payload))
        report = content_transfer.import_bundle(data, archive, ["escota_items"])
        assert report["sections"]["escota_items"]["added"] == 2
        items = {i["title"]: i for i in escota_manager.list_items()}
        assert items["Teatre"]["rubric_name"] == "Teatre" and items["Se canta"]["lyrics"] == "Se canta, que cante"
        assert items["Se canta"]["duration"] == 95
        kiosk = escota_manager.kiosk_items()
        assert kiosk[0]["url"].startswith("/media/escota/")
    assert client2.get(kiosk[0]["url"]).status_code == 200
