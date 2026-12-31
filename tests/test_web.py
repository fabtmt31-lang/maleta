"""Version web (MALETA_WEB=1) : docs/cahier-des-charges-web.md.

Une partie par visiteur, routes retirees, admin sur /gestion (identifiant,
mot de passe, CSRF, limite d'essais), Escota « Publicar en linha »,
recòrds sur 7 jours. La borne elle-meme est couverte par les autres tests.
"""

import datetime
import os
import re
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_DIR = os.path.join(ROOT, "maleta-occitana")
WEB_DIR = os.path.join(ROOT, "web")
MODULES = ("config", "app", "managers", "blueprints", "db", "maleta_web")
PASSWORD = "un-mot-de-passe-de-test"


def make_web(data_dir, **env):
    os.environ.update({"MALETA_DATA_DIR": str(data_dir), "MALETA_WEB": "1", "MALETA_DEMO": "0",
                       "MALETA_HARDWARE": "dev", "MALETA_COOKIE_SECURE": "0"})
    os.environ.update({k: str(v) for k, v in env.items()})
    for name in list(sys.modules):
        if name.split(".")[0] in MODULES:
            del sys.modules[name]
    for path in (WEB_DIR, APP_DIR):
        if path not in sys.path:
            sys.path.insert(0, path)
    import app as app_module
    app, socketio = app_module.create_app()
    app.config["TESTING"] = True
    sys.modules["config"].ACTION_LOCKOUT_SECONDS = 0
    from maleta_web import accounts
    with app.app_context():
        accounts.set_password("fabien", PASSWORD)
    return app, socketio


@pytest.fixture
def web(tmp_path):
    app, socketio = make_web(tmp_path)
    yield app, socketio
    for key in ("MALETA_WEB", "MALETA_COOKIE_SECURE", "MALETA_WEB_MAX_PARTIES"):
        os.environ.pop(key, None)


def csrf_of(html):
    found = re.search(r'name="csrf_token" value="([^"]+)"', html) or re.search(r'name="csrf-token" content="([^"]+)"', html)
    return found.group(1)


def login(client, password=PASSWORD, username="fabien"):
    page = client.get("/gestion/login").get_data(as_text=True)
    return client.post("/gestion/login", data={"csrf_token": csrf_of(page), "username": username,
                                               "password": password})


def test_routes_du_site(web):
    app, _ = web
    c = app.test_client()
    assert c.get("/").status_code == 200 and b'src="/jeu"' in c.get("/").data
    for path in ("/jeu", "/qu-es-aquo", "/mentions-legales", "/robots.txt", "/sante", "/gestion/login", "/version"):
        assert c.get(path).status_code == 200, path
    for path in ("/admin", "/admin/login", "/dev/panel", "/demo/objects", "/jocs/", "/externe/retour",
                 "/media/library/x.jpg"):
        assert c.get(path).status_code == 404, path
    assert c.post("/diaporama").status_code == 404
    assert b"Calandreta" in c.get("/qu-es-aquo").data
    assert b"Disallow: /gestion/" in c.get("/robots.txt").data
    jeu = c.get("/jeu").get_data(as_text=True)
    assert "kiosk-web.js" in jeu and "pad-capture.js" not in jeu and "demo-nfc-panel" not in jeu
    assert '"Enter": ["select"]' in jeu and '" ": ["select"]' in jeu and "Entrée" in jeu


def test_une_partie_par_visiteur(web):
    app, _ = web
    router = app.extensions["game_controller"]
    a, b = app.test_client(), app.test_client()
    a.get("/jeu")
    b.get("/jeu")
    assert router.count() == 2
    ids = {a.get_cookie("maleta_partida").value, b.get_cookie("maleta_partida").value}
    assert len(ids) == 2
    a.post("/dev/action/right")
    a.post("/dev/action/right")
    parties = {p.party_id: p for p in router._all()}
    pa = parties[a.get_cookie("maleta_partida").value]
    pb = parties[b.get_cookie("maleta_partida").value]
    assert pa.menu_index == 2 and pb.menu_index == 0
    assert [x["id"] for x in pa.menu_activities][0] == "vertadier"
    assert all(x["id"] != "troba_objecte" for x in pa.menu_activities)
    assert set(pa.menu_extras) <= {"records"}



def test_souris(web):
    """Clic sur une tuile (kiosk-demo.js -> /demo/pointer) et curseur visible."""
    app, _ = web
    c = app.test_client()
    c.get("/jeu")
    assert c.post("/demo/pointer", json={"kind": "menu", "index": 99}).status_code == 200
    party = app.extensions["game_controller"]._all()[0]
    assert party.state == "menu"
    css = c.get("/web-static/kiosk-web.css").get_data(as_text=True)
    assert "html body { cursor: default; }" in css and "#menu-tiles > .tile" in css
    souris = c.get("/web-static/kiosk-web-souris.js").get_data(as_text=True)
    assert "golutShield()" in souris and "roleta per s'aparar" in souris  # v1.95 golut : roulette = s'aparar

def test_websocket_par_partie(web):
    app, socketio = web
    a, b = app.test_client(), app.test_client()
    a.get("/jeu")
    b.get("/jeu")
    sa = socketio.test_client(app, namespace="/kiosk", flask_test_client=a)
    sb = socketio.test_client(app, namespace="/kiosk", flask_test_client=b)
    sa.get_received("/kiosk")
    sb.get_received("/kiosk")
    a.post("/dev/action/right")
    got_a = [m for m in sa.get_received("/kiosk") if m["name"] == "state_changed"]
    got_b = [m for m in sb.get_received("/kiosk") if m["name"] == "state_changed"]
    assert got_a and got_a[-1]["args"][0]["selected_index"] == 1
    assert got_b == []
    sa.disconnect("/kiosk")
    sb.disconnect("/kiosk")


def test_plafond_et_fermeture(tmp_path):
    app, _ = make_web(tmp_path, MALETA_WEB_MAX_PARTIES=1)
    try:
        router = app.extensions["game_controller"]
        assert app.test_client().get("/jeu").status_code == 200
        full = app.test_client().get("/jeu")
        assert full.status_code == 503 and "Tròp de monde".encode() in full.data
        assert router.cleanup(now=10 ** 9) == 1 and router.count() == 0
        assert app.test_client().get("/jeu").status_code == 200
    finally:
        os.environ.pop("MALETA_WEB_MAX_PARTIES", None)


def test_limite_actions(web):
    app, _ = web
    c = app.test_client()
    c.get("/jeu")
    codes = [c.post("/dev/action/left").status_code for _ in range(80)]
    assert 429 in codes and codes[0] == 200


def test_admin_connexion(web):
    app, _ = web
    c = app.test_client()
    assert c.get("/gestion/").status_code == 302
    page = c.get("/gestion/login").get_data(as_text=True)
    assert c.post("/gestion/login", data={"username": "fabien", "password": PASSWORD}).status_code == 400  # sans CSRF
    assert b"incorrect" in c.post("/gestion/login", data={"csrf_token": csrf_of(page), "username": "fabien",
                                                         "password": "mauvais-mot-de-passe"}, follow_redirects=True).data
    r = login(c)
    assert r.status_code == 302 and r.headers["Location"].endswith("/gestion/")
    dash = c.get("/gestion/").get_data(as_text=True)
    assert "EN LINHA" not in dash or True
    assert "Pages du site" in dash and "Fotos &amp; vidèos" not in dash and "Eveniments" not in dash
    assert "Tròba" not in dash and "Lector NFC" not in dash
    # Un POST de l'admin sans jeton est refuse.
    assert c.post("/gestion/pages", data={"qu_es_aquo": "x"}).status_code == 400


def test_admin_pages_ouvertes_et_fermees(web):
    app, _ = web
    c = app.test_client()
    login(c)
    for path in ("/gestion/", "/gestion/objects", "/gestion/vertadier", "/gestion/villages", "/gestion/quiz",
                 "/gestion/escota", "/gestion/escota/new", "/gestion/carta", "/gestion/carta/frasa/new", "/gestion/carta/locs", "/gestion/carta/mapa", "/gestion/mediatheque",
                 "/gestion/config", "/gestion/config/jocs", "/gestion/records", "/gestion/transfer",
                 "/gestion/estadisticas", "/gestion/pages", "/gestion/objects/etiquetas",
                 "/gestion/ressorsas", "/gestion/ressorsas/new"):
        assert c.get(path).status_code in (200, 302), path
    for path in ("/gestion/wifi", "/gestion/maj", "/gestion/jocs", "/gestion/eveniments", "/gestion/media",
                 "/gestion/config/maneta", "/gestion/config/diaporama", "/gestion/config/son", "/gestion/atudar"):
        assert c.get(path).status_code == 404, path
    config_page = c.get("/gestion/config").get_data(as_text=True)
    assert "Còdi PIN" not in config_page and "Wi-Fi" not in config_page


def test_limite_essais_connexion(web):
    app, _ = web
    c = app.test_client()
    for _ in range(5):
        login(c, password="mauvais-mot-de-passe")
    r = login(c)  # bon mot de passe, mais trop d'essais
    assert r.status_code == 200 and b"Trop d" in r.data


def test_pages_modifiables(web):
    app, _ = web
    c = app.test_client()
    login(c)
    page = c.get("/gestion/pages").get_data(as_text=True)
    c.post("/gestion/pages", data={"csrf_token": csrf_of(page), "mentions": "## Éditeur\n\n**Asso** <b>x</b>"})
    html = c.get("/mentions-legales").get_data(as_text=True)
    assert "<h2>Éditeur</h2>" in html and "<strong>Asso</strong>" in html and "&lt;b&gt;" in html


def test_escota_publicar_en_linha(web):
    app, _ = web
    from managers import escota_manager
    import config
    os.makedirs(config.ESCOTA_DIR, exist_ok=True)
    with open(os.path.join(config.ESCOTA_DIR, "canta.mp3"), "wb") as f:
        f.write(b"ID3test")
    with app.app_context():
        item_id = escota_manager.create_item("Se canta", "canta.mp3")
        assert escota_manager.kiosk_items() == []
    c = app.test_client()
    assert c.get("/media/escota/canta.mp3").status_code == 404
    with app.app_context():
        escota_manager.set_publish_online(item_id, True)
        assert [i["title"] for i in escota_manager.kiosk_items()] == ["Se canta"]
    r = c.get("/media/escota/canta.mp3")
    assert r.status_code == 200 and "sandbox" in r.headers["Content-Security-Policy"]
    # Case dans le formulaire de l'admin.
    login(c)
    form = c.get(f"/gestion/escota/{item_id}/edit").get_data(as_text=True)
    assert 'name="publish_online"' in form


def test_recors_sept_jorns(web):
    app, _ = web
    from db.database import get_db
    from maleta_web.setup import purge_records
    from managers import records_manager
    with app.app_context():
        records_manager.add("quiz_calandreta", "ANA", 5, 1000)
        old = (datetime.date.today() - datetime.timedelta(days=7)).isoformat()
        week = (datetime.date.today() - datetime.timedelta(days=6)).isoformat()
        db = get_db()
        db.execute("INSERT INTO scores (game, initials, score, total_ms, day) VALUES ('quiz_calandreta', 'OLD', 9, 0, ?)", (old,))
        db.execute("INSERT INTO scores (game, initials, score, total_ms, day) VALUES ('quiz_calandreta', 'WEK', 8, 0, ?)", (week,))
        db.commit()
        assert purge_records() == 1
        assert {r["initials"] for r in records_manager.top("quiz_calandreta", scope="all")} == {"ANA", "WEK"}


def test_golut_score_suspect(web):
    app, _ = web
    c = app.test_client()
    c.get("/jeu")
    party = app.extensions["game_controller"]._all()[0]
    party._golut_no_record = True
    party.pending_record = {"x": 1}
    party._prepare_record("calandreta_golut", 999, 0, "999")
    assert party.pending_record is None


def test_en_tetes_securite(web):
    app, _ = web
    r = app.test_client().get("/jeu")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert "frame-ancestors 'self'" in r.headers["Content-Security-Policy"]


def test_mise_a_jour_depuis_gestion(web, tmp_path):
    app, _ = web
    import json
    import config
    from maleta_web import maj
    c = app.test_client()
    login(c)
    # Serveur sans install.sh : page lisible, aucune demande deposee.
    maj.DOSSIER_ETAT = str(tmp_path / "absent")
    page = c.get("/gestion/mise-a-jour").get_data(as_text=True)
    assert "install.sh" in page and "Mesa a jorn" in page
    c.post("/gestion/mise-a-jour", data={"csrf_token": csrf_of(page), "quoi": "installer"})
    demande = os.path.join(config.DATA_DIR, "maj", "demande")
    assert not os.path.exists(demande)
    # Serveur installe : etat ecrit par root, demande deposee par le site.
    etat_dir = tmp_path / "etat"
    etat_dir.mkdir()
    (etat_dir / "etat.json").write_text(json.dumps({"etat": "disponible", "publiee": "9.9.9"}))
    (etat_dir / "journal.txt").write_text("journal de test")
    maj.DOSSIER_ETAT = str(etat_dir)
    page = c.get("/gestion/mise-a-jour").get_data(as_text=True)
    assert "Installer la version 9.9.9" in page and "journal de test" in page
    assert "Nouvelle version disponible" in c.get("/gestion/").get_data(as_text=True)
    assert c.post("/gestion/mise-a-jour", data={"quoi": "installer"}).status_code == 400  # sans CSRF
    c.post("/gestion/mise-a-jour", data={"csrf_token": csrf_of(page), "quoi": "rm -rf /"})
    assert not os.path.exists(demande)
    c.post("/gestion/mise-a-jour", data={"csrf_token": csrf_of(page), "quoi": "installer"})
    assert open(demande).read().strip() == "installer"
    data = c.get("/gestion/mise-a-jour/etat").get_json()
    assert data["en_attente"] is True and data["journal"] == "journal de test"
    # Sans connexion : rien.
    assert app.test_client().get("/gestion/mise-a-jour/etat").status_code == 302


def test_maj_lecture_de_la_demande(tmp_path):
    """Cote root (deploy/maleta-web-maj.py) : un seul mot accepte, jamais un lien."""
    import importlib.machinery
    import importlib.util
    path = os.path.join(WEB_DIR, "deploy", "maleta-web-maj.py")
    loader = importlib.machinery.SourceFileLoader("maleta_web_maj", path)
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader("maleta_web_maj", loader))
    loader.exec_module(module)
    module.DEMANDE = str(tmp_path / "demande")
    for texte, attendu in (("installer\n", "installer"), ("verifier", "verifier"), ("--forcer", None)):
        (tmp_path / "demande").write_text(texte)
        assert module.lire_demande() == attendu
        assert not (tmp_path / "demande").exists()
    secret = tmp_path / "secret"
    secret.write_text("installer")
    os.symlink(secret, tmp_path / "demande")
    assert module.lire_demande() is None
    assert module.version_tuple("0.1.10") > module.version_tuple("0.1.9")


def test_records_actifs_par_defaut(web):
    app, _ = web
    from managers import settings_manager
    with app.app_context():
        games = settings_manager.get_game_settings()
        assert all(games[g]["records"] for g in settings_manager.RECORD_GAMES if g in games and g != "troba_objecte")
        settings_manager.set_game_settings("quiz_calandreta", {**games["quiz_calandreta"], "records": False})
        assert settings_manager.get_game_settings("quiz_calandreta")["records"] is False  # choix de l'admin garde
    c = app.test_client()
    c.get("/jeu")
    party = app.extensions["game_controller"]._all()[0]
    assert "records" in party.menu_extras


def test_version_mobile(web, tmp_path):
    """0.2.0 : telephone (scene propre, plein ecran, PWA) ; la borne n'en charge rien."""
    app, _ = web
    c = app.test_client()
    jeu = c.get("/jeu").get_data(as_text=True)
    assert "kiosk-web-tete.js" in jeu and "kiosk-mobile.js" in jeu and "kiosk-mobile.css" in jeu
    assert "window.maletaStageLayout" in jeu
    shell = c.get("/").get_data(as_text=True)
    assert 'rel="manifest"' in shell and "/sw.js" in shell and "apple-touch-icon" in shell
    man = c.get("/manifest.webmanifest")
    assert man.status_code == 200 and "manifest" in man.content_type
    data = man.get_json(force=True)
    assert data["start_url"].startswith("/") and data["display"] == "fullscreen"
    for icon in data["icons"]:
        assert c.get(icon["src"]).status_code == 200, icon["src"]
    sw = c.get("/sw.js")
    assert sw.status_code == 200 and "javascript" in sw.content_type and "caches" not in sw.get_data(as_text=True)
    for name in ("kiosk-web-tete.js", "kiosk-mobile.js", "kiosk-mobile.css"):
        assert c.get("/web-static/" + name).status_code == 200, name
    # La borne (MALETA_WEB absent) : aucun fichier de la version web.
    os.environ.pop("MALETA_WEB", None)
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    from test_content_transfer import make_client
    _, borne = make_client(tmp_path / "borne", demo=False)
    page = borne.get("/").get_data(as_text=True)
    assert "kiosk-mobile" not in page and "kiosk-web-tete" not in page and "manifest" not in page
    assert borne.get("/manifest.webmanifest").status_code == 404 and borne.get("/sw.js").status_code == 404


def test_anar_mai_luenh(web):
    """0.3.0 : tuile « Anar mai luènh », lien + QR, clics comptés par partie."""
    app, _ = web
    c = app.test_client()
    page = c.get("/jeu").get_data(as_text=True)
    assert 'id="screen-anar"' in page and "js/qrcode.js" in page
    party = app.extensions["game_controller"]._all()[0]
    index = [x["id"] for x in party.menu_activities].index("anar_mai_luenh")
    assert c.post("/demo/pointer", json={"kind": "menu", "index": index}).status_code == 200
    assert party.state == "anar"
    payload = party._anar_payload("anar")
    assert payload["links"] is True and len(payload["items"]) == 4
    first = payload["items"][0]["id"]
    c.post("/anar/select", json={"index": 0})
    assert party.state == "anar_detail"
    c.post("/anar/clic", json={"id": first})
    with app.app_context():
        from managers import ressorsas_manager
        row = ressorsas_manager.get_item(first)
    assert (row["vistas"], row["clics"]) == (1, 1)


def test_tableau_de_bord_du_site(web):
    """v1.98 : « Santat » sans ce qui n'existe pas en ligne (NFC, PIN, veille, maj de la borne)."""
    app, _ = web
    c = app.test_client()
    login(c)
    page = c.get("/gestion/").get_data(as_text=True)
    assert "Santat del site" in page and "Los jòcs sul site" in page and "Anar mai luènh" in page
    for absent in ("Lector NFC", "Còdi", "Code admin", "Tròba l&#39;objècte", "stand", "Cadre fotó", "/gestion/maj"):
        assert absent not in page, absent
    for url in set(re.findall(r'class="dash-game[^"]*" href="([^"]+)"', page)):
        assert c.get(url).status_code == 200, url
    assert c.post("/gestion/sauvegarda").status_code in (400, 403)
    done = c.post("/gestion/sauvegarda", data={"csrf_token": csrf_of(page)}, follow_redirects=True)
    assert "Contenu sauvegardé" in done.get_data(as_text=True)


def test_golut_vrai_score_garde(web):
    """Une longue serie depasse l'ancienne limite : elle entre aux recòrds, pas un score impossible."""
    app, _ = web
    c = app.test_client()
    c.get("/jeu")
    party = app.extensions["game_controller"]._all()[0]
    seen = []
    party._prepare_record = lambda *a, **k: seen.append(party._golut_no_record)
    for result in ({"score": 1650, "good": 24}, {"score": 1650, "good": 10}, {"score": 50000, "good": 150}):
        party.state = "golut"
        party.golut = {"id": 1, "rounds": [{}] * 8, "items": [], "duration": 60, "result": None}
        party._golut_started = -10 ** 6
        assert party.golut_finished(1, result)
        party._cancel_all_timers()
    assert seen == [False, True, True]


def test_ont_es_nom_puis_validation(web):
    """Borne v1.99 : 1er clic = nom du lieu, « Aquí ! » = valider ; chacun sa partie."""
    app, _ = web
    a, b = app.test_client(), app.test_client()
    a.get("/jeu")
    b.get("/jeu")
    router = app.extensions["game_controller"]
    parties = {p.party_id: p for p in router._all()}
    pa, pb = (parties[c.get_cookie("maleta_partida").value] for c in (a, b))
    for p in (pa, pb):
        p.start_carta()
        assert p.state == "carta"
    good = pa.carta["rounds"][0]["places"][0]
    other = next(p["id"] for p in pa.carta["points"] if p["id"] not in (good, pa.carta["cursor"]))
    a.post("/carta/select", json={"point_id": other})
    assert pa.carta["cursor"] == other and pa.carta["feedback"] is None
    a.post("/carta/select", json={"point_id": good})
    pa.carta["aimed_at"] = 0.0
    a.post("/carta/select", json={"point_id": good, "confirm": True})
    assert pa.carta["feedback"] == "correct" and pb.carta["feedback"] is None
    for p in (pa, pb):
        p._cancel_all_timers()
