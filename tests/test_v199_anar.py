import re
"""v1.99 : « Anar mai luènh » -- ressources pour aller plus loin (admin, borne
avec QR code, compteurs, statistiques, export / import)."""

import io
import json
import sqlite3
import sys
import zipfile

from test_content_transfer import make_client

PNG = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
       b"\x00\x00\x00\rIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82")


def temas(app):
    from managers import ressorsas_manager
    with app.app_context():
        return {t["name_oc"]: t["id"] for t in ressorsas_manager.list_temas()}


def items(app):
    from managers import ressorsas_manager
    with app.app_context():
        return {i["title"]: i for i in ressorsas_manager.list_items()}


def add(client, title, url, tema_id, thumb=False, active=True):
    data = {"title": title, "url": url, "tema_id": str(tema_id or ""), "desc_oc": "En occitan.",
            "desc_fr": "En français."}
    if active:
        data["active"] = "on"
    if thumb:
        data["thumb"] = (io.BytesIO(PNG), "vinheta.png")
    return client.post("/admin/ressorsas/new", data=data, content_type="multipart/form-data", follow_redirects=True)


def open_anar(gc):
    gc.go_to_menu()
    gc.menu_index = [a["id"] for a in gc.menu_activities].index("anar_mai_luenh")
    gc.on_action("select")


def test_depart_et_admin(tmp_path):
    app, client = make_client(tmp_path, demo=False)
    assert list(temas(app)) == ["Mèdias", "En linha", "Aprene", "Jòcs", "Musica"]
    assert list(items(app)) == ["Òc Tele", "Jornalet", "Dicod'Òc", "Calandreta"]
    assert all(i["desc_oc"] and i["desc_fr"] and i["url"].startswith("https://") for i in items(app).values())
    page = client.get("/admin/ressorsas").get_data(as_text=True)
    assert "Anar mai luènh" in page and "oc-tele.eu" in page and "Mèdias" in page
    # Ajout, adresse completee, refus des adresses invalides
    page = add(client, "Lo Jòc", "exemple.org/jòc", temas(app)["Jòcs"], thumb=True).get_data(as_text=True)
    assert "« Lo Jòc » enregistré" in page
    assert items(app)["Lo Jòc"]["url"] == "https://exemple.org/jòc" and items(app)["Lo Jòc"]["thumb_filename"]
    for bad in ("javascript:alert(1)", "ftp://exemple.org", "https://", "https://a b.org", "https://u@exemple.org"):
        page = add(client, "Mal", bad, None).get_data(as_text=True)
        assert "Mal" not in items(app), bad
    # Ordre, masquer, modifier, themes
    jornalet = items(app)["Jornalet"]["id"]
    client.post(f"/admin/ressorsas/{jornalet}/move", data={"dir": "up"})
    assert list(items(app))[:2] == ["Jornalet", "Òc Tele"]
    client.post(f"/admin/ressorsas/{jornalet}/toggle_active")
    assert not items(app)["Jornalet"]["active"]
    client.post(f"/admin/ressorsas/{jornalet}/edit", data={"title": "Jornalet !", "url": "https://www.jornalet.com/",
                                                          "tema_id": "", "desc_oc": "", "desc_fr": "", "active": "on"},
                follow_redirects=True)
    assert items(app)["Jornalet !"]["tema_id"] is None and items(app)["Jornalet !"]["active"]
    page = client.post("/admin/ressorsas/temas", data={"action": "add", "name_oc": "MEDIAS"}, follow_redirects=True)
    assert "existe déjà" in page.get_data(as_text=True), re.findall(r"flash[^>]*>[^<]*", page.get_data(as_text=True))
    client.post("/admin/ressorsas/temas", data={"action": "add", "name_oc": "Teatre", "name_fr": "Théâtre",
                                                "icon": "people", "color": "#123456"})
    client.post("/admin/ressorsas/temas", data={"action": "up", "tema_id": temas(app)["Teatre"]})
    assert list(temas(app))[-2:] == ["Teatre", "Musica"]
    client.post("/admin/ressorsas/temas", data={"action": "delete", "tema_id": temas(app)["Jòcs"]})
    assert items(app)["Lo Jòc"]["tema_id"] is None
    thumb = items(app)["Lo Jòc"]["thumb_filename"]
    assert client.get(f"/media/ressorsas/{thumb}").status_code == 200
    client.post(f"/admin/ressorsas/{items(app)['Lo Jòc']['id']}/delete")
    assert "Lo Jòc" not in items(app)
    # Page de reglages du jeu et barre laterale
    page = client.get("/admin/config/jocs/anar_mai_luenh").get_data(as_text=True)
    assert "ressource(s) visible(s)" in page


def test_borne_qr_et_compteurs(tmp_path):
    app, client = make_client(tmp_path, demo=False)
    sys.modules["config"].ACTION_LOCKOUT_SECONDS = 0
    gc = app.extensions["game_controller"]
    open_anar(gc)
    payload = gc.get_state_payload()
    assert payload["state"] == "anar" and len(payload["items"]) == 4 and payload["links"] is False
    assert [t["name"] for t in payload["temas"]] == ["Tot", "Mèdias", "En linha", "Aprene"]
    assert [t["count"] for t in payload["temas"]] == [4, 2, 1, 1]
    gc.on_action("down")                                   # Mèdias
    assert [i["title"] for i in gc.get_state_payload()["items"]] == ["Òc Tele", "Jornalet"]
    gc.on_action("right")
    gc.on_action("select")                                 # fiche de Jornalet
    payload = gc.get_state_payload()
    assert payload["state"] == "anar_detail" and payload["item"]["title"] == "Jornalet"
    assert payload["item"]["host"] == "jornalet.com" and payload["item"]["desc_fr"]
    gc.on_action("right")                                  # ressource suivante, fiche ouverte
    assert gc.get_state_payload()["item"]["title"] == "Òc Tele"
    gc.on_action("select")
    assert gc.state == "anar"
    client.post("/anar/tema", json={"index": 0})
    client.post("/anar/select", json={"index": 2})
    assert gc.state == "anar_detail" and gc.get_state_payload()["item"]["title"] == "Dicod'Òc"
    client.post("/anar/clic", json={"id": gc.get_state_payload()["item"]["id"]})
    client.post("/anar/clic", json={"id": 999})            # inconnu : ignore
    client.post("/anar/back")
    assert gc.state == "anar"
    gc.on_action("back")
    assert gc.state == "menu"
    vues = {t: (i["vistas"], i["clics"]) for t, i in items(app).items()}
    assert vues == {"Òc Tele": (1, 0), "Jornalet": (1, 0), "Dicod'Òc": (1, 1), "Calandreta": (0, 0)}
    conn = sqlite3.connect(sys.modules["config"].DATABASE_PATH)
    assert conn.execute("SELECT COUNT(*) FROM stats_sessions WHERE activity = 'anar_mai_luenh'").fetchone()[0] == 1
    client.post("/admin/ressorsas/comptadors")
    assert all(i["vistas"] == 0 for i in items(app).values())
    # Ecran de la borne : QR code genere sur place (aucun service exterieur)
    page = client.get("/").get_data(as_text=True)
    assert 'id="screen-anar"' in page and "js/qrcode.js" in page and 'id="anar-menu-btn"' not in page
    assert client.get("/static/js/qrcode.js").status_code == 200
    # Plus rien de visible : message au menu
    from managers import ressorsas_manager
    with app.app_context():
        for i in ressorsas_manager.list_items():
            ressorsas_manager.set_active(i["id"], False)
    open_anar(gc)
    assert gc.state == "menu" and "pas encara" in gc.menu_notice


def test_demo_lien(tmp_path):
    app, client = make_client(tmp_path, demo=True)
    sys.modules["config"].ACTION_LOCKOUT_SECONDS = 0
    gc = app.extensions["game_controller"]
    open_anar(gc)
    assert gc.get_state_payload()["links"] is True
    assert 'id="anar-menu-btn"' in client.get("/").get_data(as_text=True)


def test_export_import(tmp_path):
    app, client = make_client(tmp_path / "a", demo=False)
    from managers import content_transfer
    client.post("/admin/ressorsas/temas", data={"action": "add", "name_oc": "Teatre", "icon": "people", "color": "#123456"})
    add(client, "Lo Jòc", "https://exemple.org/joc", temas(app)["Teatre"], thumb=True)
    with app.app_context():
        name, payload = content_transfer.build_export()
    zf = zipfile.ZipFile(io.BytesIO(payload))
    data = json.loads(zf.read("maleta-contenu.json"))
    assert [i["title"] for i in data["ressorsas"]["items"]][-1] == "Lo Jòc"
    assert any(n.startswith("media/ressorsas/") for n in zf.namelist())

    app2, client2 = make_client(tmp_path / "b", demo=False)
    from managers import content_transfer, ressorsas_manager
    with app2.app_context():
        data, archive = content_transfer.read_bundle(io.BytesIO(payload))
        report = content_transfer.import_bundle(data, archive, ["ressorsas"])
        r = report["sections"]["ressorsas"]
        assert (r["label"], r["added"], r["skipped"]) == ("Anar mai luènh", 1, 4)
        got = {i["title"]: i for i in ressorsas_manager.list_items()}
        assert got["Lo Jòc"]["tema_oc"] == "Teatre" and got["Lo Jòc"]["thumb_filename"]
        assert ressorsas_manager.kiosk_items()[-1]["thumb"].startswith("/media/ressorsas/")
