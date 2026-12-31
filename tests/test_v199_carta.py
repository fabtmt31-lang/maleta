"""v1.99 : Ont es ? -- on part des phrases (une ou plusieurs bonnes reponses),
nom du lieu avant de valider, reprise du contenu de la v1.98."""

import io
import json
import os
import sqlite3
import sys

from test_content_transfer import make_client
from test_v194_carta import _fs, manager, setup


def legacy_rows(app, conn):
    """Contenu d'une borne en v1.98 : deux coiffeurs, une phrase en plus, un
    type desactive, un type sans lieu."""
    cfg = sys.modules["config"]
    os.makedirs(cfg.CARTA_AUDIO_DIR, exist_ok=True)
    for name in ("nom.mp3", "frasa.mp3"):
        with open(os.path.join(cfg.CARTA_AUDIO_DIR, name), "wb") as f:
            f.write(b"ID3")
    types = [(1, "perruquier", "Lo perruquièr", "✂️", "nom.mp3", "I a {n} perruquièrs", 1, 1),
             (2, "bolangier", "La bolangeriá", "🥖", None, None, 1, 2), (3, None, "La farga", "🔨", None, None, 1, 3),
             (4, "farmacia", "La farmàcia", "💊", None, None, 0, 4), (5, None, "Lo molin", "🌾", None, None, 1, 5)]
    conn.executemany("INSERT INTO carta_types (id, key, name_oc, picto, audio_filename, multi_text, active, sort_order) "
                     "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", types)
    conn.executemany("INSERT INTO carta_phrases (type_id, text_oc, audio_filename, sort_order) VALUES (?, ?, ?, ?)",
                     [(1, "Aquí me fan copar los pials.", "frasa.mp3", 1), (1, "Me cal un shampoing.", None, 2),
                      (2, "Aquí crompi lo pan.", None, 1), (3, "Aquí se fa lo fèrre.", None, 1),
                      (4, "Aquí crompam los remèdis.", None, 1), (5, "Aquí se fa la farina.", None, 1)])
    conn.executemany("INSERT INTO carta_points (type_id, label, x, y, placed, active, partner) VALUES (?, ?, ?, ?, ?, ?, ?)",
                     [(1, "Salon A", .2, .3, 1, 1, 1), (1, "Salon B", .4, .3, 1, 1, 0), (2, "Lo forn", .5, .5, 1, 1, 0),
                      (3, None, .6, .6, 1, 1, 0), (4, "Farmàcia", .7, .7, 1, 1, 0)])
    conn.commit()


def test_content_of_v198_is_kept(tmp_path):
    app, client, gc = setup(tmp_path)
    conn = sqlite3.connect(sys.modules["config"].DATABASE_PATH)
    legacy_rows(app, conn)
    cm = manager(app)
    page = client.get("/admin/carta").get_data(as_text=True)               # la reprise se fait toute seule
    assert "Me cal un shampoing." in page and "Lo perruquièr" in page
    with app.app_context():
        places = {p["label"] or p["name_oc"]: p for p in cm.list_places()}
        questions = {q["text_oc"]: q for q in cm.list_questions()}
        assert len(places) == 5 and len(questions) == 6
        salons = [places["Salon A"]["id"], places["Salon B"]["id"]]
        for text in ("Aquí me fan copar los pials.", "Me cal un shampoing."):
            assert questions[text]["places"] == salons and questions[text]["multi_text"] == "I a {n} perruquièrs"
        assert questions["Aquí me fan copar los pials."]["audio"]
        assert places["Salon A"]["partner"] and places["Salon B"]["audio_filename"] == "nom.mp3"
        assert not places["Farmàcia"]["active"] and not questions["Aquí crompam los remèdis."]["active"]
        assert questions["Aquí se fa la farina."]["places"] == []           # type sans lieu : la phrase est gardee
        assert cm.ensure_seeded() is False and len(cm.list_places()) == 5   # une seule fois
        # Meme jeu qu'avant : une question par ancien type jouable
        data = cm.kiosk_data()
        drawn = cm.draw_questions(data["questions"], 0)
        assert len(drawn) == 3 and len({tuple(q["places"]) for q in drawn}) == 3
        # Activer la phrase de la farmàcia active aussi son lieu
    page = client.post(f"/admin/carta/frasa/{questions['Aquí crompam los remèdis.']['id']}/toggle",
                       follow_redirects=True).get_data(as_text=True)
    assert "avec son lieu : La farmàcia" in page
    # Les tables d'avant restent la (retour a la v1.98 possible)
    assert conn.execute("SELECT COUNT(*) FROM carta_points").fetchone()[0] == 5


def test_everything_deleted_stays_deleted(tmp_path):
    app, client, gc = setup(tmp_path)
    conn = sqlite3.connect(sys.modules["config"].DATABASE_PATH)
    conn.execute("INSERT INTO settings (key, value) VALUES ('carta_seeded', '1')")   # v1.98 videe par l'admin
    conn.commit()
    client.get("/admin/carta")
    with app.app_context():
        assert manager(app).list_places() == []


def test_old_export_can_be_imported(tmp_path):
    import zipfile
    app, client, gc = setup(tmp_path)
    old = {"types": [{"id": 7, "key": None, "name_oc": "La farga", "picto": "🔨", "audio_filename": "nom.mp3", "active": 1,
                      "sort_order": 1}],
           "phrases": [{"id": 1, "type_id": 7, "text_oc": "Aquí se fa lo fèrre.", "audio_filename": "f.mp3"}],
           "points": [{"id": i, "type_id": 7, "label": f"Farga {i}", "x": .1 * i, "y": .5, "placed": 1, "active": 1}
                      for i in (1, 2)], "map": {}}
    export = zipfile.ZipFile(io.BytesIO(client.get("/admin/transfer/export").data))
    name = next(n for n in export.namelist() if n.endswith(".json"))
    data = json.loads(export.read(name))
    data["carta"] = old

    def send(mode):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as z:
            z.writestr(name, json.dumps(data))
            z.writestr("media/carta/sons/nom.mp3", b"ID3")
            z.writestr("media/carta/sons/f.mp3", b"ID3")
        return client.post("/admin/transfer/import", content_type="multipart/form-data", data={
            "bundle": (io.BytesIO(buffer.getvalue()), "v198.zip"), "section_carta": "1", "mode": mode})

    cm = manager(app)
    for mode, total in (("merge", 19), ("merge", 19), ("replace", 2)):
        assert send(mode).status_code in (200, 302)
        with app.app_context():
            forges = [p for p in cm.list_places() if p["name_oc"] == "La farga"]
            q = next(q for q in cm.list_questions() if q["text_oc"] == "Aquí se fa lo fèrre.")
            assert len(cm.list_places()) == total and q["places"] == [p["id"] for p in forges] and q["audio"]
            assert len({p["audio_filename"] for p in forges}) == 1          # un seul fichier pour les deux


def test_first_touch_shows_the_name(tmp_path):
    app, client, gc = setup(tmp_path)
    gc.start_carta()
    gc._cancel_all_timers()
    target = gc.carta["rounds"][0]
    good = target["places"][0]
    gc.carta["cursor"] = next(p["id"] for p in gc.carta["points"] if p["id"] not in target["places"])
    touch = lambda **k: client.post("/carta/select", json=dict({"point_id": good}, **k)).json["ok"]  # noqa: E731
    assert not touch(confirm=True)                       # « Aquí ! » d'un lieu qui n'est plus vise
    assert touch()
    p = gc.get_state_payload()
    assert p["cursor"] == good and p["feedback"] is None
    assert next(q for q in p["points"] if q["id"] == good)["name_oc"]
    assert not touch() and gc.carta["feedback"] is None  # double tap : trop rapide pour avoir lu
    gc.carta["aimed_at"] -= 1
    assert touch() and gc.carta["feedback"] == "correct"
    gc._cancel_all_timers()


def test_draw_avoids_the_same_place(tmp_path):
    app, client, gc = setup(tmp_path)
    cm = manager(app)
    questions = [{"id": 1, "places": [1]}, {"id": 2, "places": [1]}, {"id": 3, "places": [2]}, {"id": 4, "places": [3]},
                 {"id": 5, "places": [1, 2, 3]}]
    for _ in range(40):
        ids = {q["id"] for q in cm.draw_questions(questions, 0)}
        assert len(ids) == 4 and not {1, 2} <= ids       # jamais deux fois exactement les memes reponses
        assert len(cm.draw_questions(questions, 2)) == 2
    singles = questions[:4]
    for _ in range(20):
        places = [q["places"][0] for q in cm.draw_questions(singles, 3)]
        assert sorted(places) == [1, 2, 3]


def test_second_shop_of_a_kind(tmp_path):
    """Un second coiffeur cree d'apres le modele : memes phrases, meme son."""
    app, client, gc = setup(tmp_path)
    cm = manager(app)
    with app.app_context():
        cm.ensure_seeded()
        first = next(p for p in cm.list_places() if p["key"] == "perruquier")
        cm.save_place(first["id"], {}, {"audio": _fs(b"ID3", "nom.mp3")})
        model = next(m for m in cm.list_models() if m["key"] == "perruquier")
        assert model["place_id"] == first["id"] and model["questions"] == cm.place_questions(first["id"])
        assert len([m for m in cm.list_models() if m["key"] == "bolangier"]) == 1
    resp = client.post("/admin/carta/loc/new", data={"key": "perruquier", "name_oc": model["name_oc"], "active": "1",
                                                     "placed": "0", "questions": [str(i) for i in model["questions"]]})
    with app.app_context():
        new = cm.list_places()[-1]
        assert resp.location.endswith(f"/admin/carta/mapa?point={new['id']}")       # il reste a le placer
        assert new["audio_filename"] and not new["placed"]
        q = cm.get_question(model["questions"][0])
        assert q["places"] == [first["id"], new["id"]] and q["live"] == [first["id"]]
