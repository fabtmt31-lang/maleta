"""v1.92d : Eveniments -- fiche, chevauchement, demarrer / terminer, menu
filtre et jeu mis en avant, recòrds de l'evenement, reglages des jeux,
bandeau, export du contenu sans les scores."""

import datetime
import io
import json
import zipfile

from test_content_transfer import make_client

FMT = "%Y-%m-%dT%H:%M"


def dt(hours):
    return (datetime.datetime.now() + datetime.timedelta(hours=hours)).strftime(FMT)


def form(**extra):
    data = {"name": "Fèsta d'Òc", "subtitle": "Tolosa", "starts_at": dt(-1), "ends_at": dt(5), "auto": "1",
            "banner": "1", "banner_text": "Benvenguda !", "banner_color": "blue",
            "games": ["calandreta_golut", "troba_objecte", "quiz_calandreta"], "featured": "calandreta_golut",
            "theme": "", "records": "1", "records_diapo": "1", "photos": "all", "fin_text": "Vèni a l'estand !",
            "ov_calandreta_golut_duration": "120"}
    data.update(extra)
    return data


def test_event_dresses_the_kiosk(tmp_path):
    app, client = make_client(tmp_path, demo=False)
    gc = app.extensions["game_controller"]
    resp = client.post("/admin/eveniments/enregistrar", data=form())
    assert resp.status_code == 302
    page = client.get("/admin/eveniments").get_data(as_text=True)
    assert "Fèsta d&#39;Òc" in page and "Terminer maintenant" in page
    # menu : jeux de l'evenement, jeu mis en avant en premier
    ids = [a["id"] for a in gc.menu_activities]
    assert ids == ["calandreta_golut", "troba_objecte", "quiz_calandreta"]
    assert gc.menu_activities[0].get("featured") and "records" in gc.menu_extras
    payload = gc.get_state_payload()
    assert payload["event"]["name"] == "Fèsta d'Òc" and payload["event"]["color"] == "blue"
    assert payload["event"]["fin_text"] == "Vèni a l'estand !"
    # reglage de jeu propre a l'evenement
    assert gc._game_setting("calandreta_golut", "duration", 60) == 120
    # recòrds de l'evenement
    event_id = payload["event"]["id"]
    gc._prepare_record("calandreta_golut", 42, 0, "42 ponches")
    assert gc.pending_record["event_id"] == event_id
    gc.pending_record = None
    from managers import records_manager
    with app.app_context():
        records_manager.add("calandreta_golut", "LEA", 42, 0, "42", event_id)
        records_manager.add("calandreta_golut", "OLD", 99, 0, "99")
    gc.open_records("calandreta_golut")
    rec = gc.get_state_payload()
    assert rec["first_label"] == "Fèsta d'Òc" and [r["initials"] for r in rec["day"]] == ["LEA"]
    # l'admin page Recòrds connait l'evenement
    assert "événement en cours" in client.get("/admin/records?period=event").get_data(as_text=True)
    # terminer : retour a la normale
    client.post(f"/admin/eveniments/{event_id}/stop")
    assert gc.event is None and gc.get_state_payload()["event"] is None
    assert gc._game_setting("calandreta_golut", "duration", 60) == 60
    assert "troba_objecte" in [a["id"] for a in gc.menu_activities] and len(gc.menu_activities) > 3
    page = client.get("/admin/eveniments").get_data(as_text=True)
    assert "LEA" in page  # gagnant dans le bilan des passes
    assert "événement « Fèsta d&#39;Òc »" in client.get(f"/admin/estadisticas?periode=ev{event_id}").get_data(as_text=True)


def test_overlap_manual_and_duplicate(tmp_path):
    app, client = make_client(tmp_path, demo=False)
    from managers import event_manager
    client.post("/admin/eveniments/enregistrar", data=form(starts_at=dt(24), ends_at=dt(30)))
    resp = client.post("/admin/eveniments/enregistrar", data=form(name="Autre", starts_at=dt(26), ends_at=dt(40)))
    assert resp.status_code == 400 and "chevauchent" in resp.get_data(as_text=True)
    resp = client.post("/admin/eveniments/enregistrar", data=form(name="Fin avant", starts_at=dt(50), ends_at=dt(49)))
    assert resp.status_code == 400
    # a la main : pas actif avant « Demarrer »
    client.post("/admin/eveniments/enregistrar", data=form(name="Salon", starts_at=dt(60), ends_at=dt(70), auto=""))
    gc = app.extensions["game_controller"]
    with app.app_context():
        salon = [e for e in event_manager.list_events() if e["name"] == "Salon"][0]
        assert salon["status"] == "upcoming"
    client.post(f"/admin/eveniments/{salon['id']}/start")
    assert gc.event and gc.event["name"] == "Salon"
    client.post(f"/admin/eveniments/{salon['id']}/stop")
    with app.app_context():
        assert event_manager.get(salon["id"])["status"] == "past"
    resp = client.post(f"/admin/eveniments/{salon['id']}/duplicate")
    assert resp.status_code == 302
    with app.app_context():
        copy = event_manager.list_events()[-1]
        assert copy["name"] == "Salon" and copy["status"] == "upcoming" and copy["auto"]
    assert client.get(f"/admin/eveniments/{copy['id']}").status_code == 200
    assert client.get("/admin/eveniments/nou").status_code == 200


def test_theme_banner_and_export(tmp_path):
    app, client = make_client(tmp_path, demo=False)
    client.post("/admin/eveniments/enregistrar", data=form(theme="nuech"))
    html = client.get("/").get_data(as_text=True)
    assert 'data-template="nuech"' in html and 'id="event-banner"' in html
    from managers import records_manager, event_manager
    with app.app_context():
        event_id = event_manager.active()["id"]
        records_manager.add("calandreta_golut", "LEA", 42, 0, "42", event_id)
    data = client.get("/admin/transfer/export?media=1&settings=0").data
    content = json.loads(zipfile.ZipFile(io.BytesIO(data)).read("maleta-contenu.json"))
    assert content["events"][0]["name"] == "Fèsta d'Òc" and "scores" not in content
    assert content["events"][0]["options"]["theme"] == "nuech"
    app2, client2 = make_client(tmp_path / "autre", demo=False)
    for _ in range(2):  # le second import ne double pas l'evenement
        client2.post("/admin/transfer/import", data={"bundle": (io.BytesIO(data), "e.zip"), "mode": "merge",
                                                            "section_events": "1"},
                     content_type="multipart/form-data")
    from managers import event_manager as em2, records_manager as rm2  # modules de la 2e appli
    assert em2 is not event_manager
    with app2.app_context():
        events = em2.list_events()
        assert len(events) == 1 and "calandreta_golut" in events[0]["games"]
        assert rm2.count() == 0


def test_event_memoria_themes_and_labels(tmp_path):
    app, client = make_client(tmp_path, demo=False)
    gc = app.extensions["game_controller"]
    client.post("/admin/villages/new", data={"name_fr": "Ville", "name_oc": "Vila"})
    resp = client.post("/admin/eveniments/enregistrar", data=form(
        games=["memoria", "troba_objecte"], featured="memoria", mem_themes=["vilatges", "label:7"],
        mem_sizes=["6"], lab_troba_objecte=["3", "5"]))
    assert resp.status_code == 302
    ov = gc.event["overrides"]
    assert ov["memoria"] == {"themes": ["vilatges", "label:7"], "sizes": [6]}
    assert ov["troba_objecte"]["labels"] == [3, 5]
    assert gc._game_setting("troba_objecte", "labels", []) == [3, 5]
    # filtre des themes : seul « Vilas e vilatges » (s'il est jouable) reste
    gc.reload_settings(broadcast=False)
    with app.app_context():
        themes = gc._memoria_themes()
        assert all(t["activity_id"] == "memoria_vilatge" for t in themes)
        assert len(gc._memoria_themes(apply_event=False)) >= len(themes)
    # les deux tailles cochees = comme d'habitude (pas d'override)
    event_id = gc.event["id"]
    client.post("/admin/eveniments/enregistrar", data=form(id=str(event_id), games=["memoria"], mem_sizes=["6", "12"]))
    assert "memoria" not in gc.event["overrides"]
    page = client.get(f"/admin/eveniments/{event_id}").get_data(as_text=True)
    assert "Memòria · thèmes proposés" in page and "12 parelhs" in page


class Done:
    returncode, stdout, stderr = 0, "", ""


def test_power_button(tmp_path):
    app, client = make_client(tmp_path, demo=False)
    page = client.get("/admin/atudar").get_data(as_text=True)
    assert "Éteindre la maleta" in page and "mode développement" in page and "disabled" in page
    resp = client.post("/admin/atudar", data={"action": "poweroff"})
    assert resp.status_code == 302  # refuse hors borne : rien n'est eteint
    import config
    from managers import power_manager
    calls = []
    config.HARDWARE_MODE = "pc"
    try:
        assert power_manager.request("poweroff", run=lambda *a, **k: calls.append(a[0]) or Done(), delay=0) in (
            None, "commande systemctl introuvable")
        assert power_manager.request("rm") == "action inconnue"
        config.DEMO_MODE = True
        assert "démonstration" in power_manager.available()
    finally:
        config.HARDWARE_MODE = "dev"
        config.DEMO_MODE = False
    import time
    time.sleep(0.2)
    assert calls in ([], [["systemctl", "poweroff", "--no-wall"]])
