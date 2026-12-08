"""v1.92c : page Configuracion > Recòrds -- filtres, journées, sélection,
initiales, remise à zéro avec sauvegarde, réglages, export CSV."""

import datetime

from test_content_transfer import make_client


def seed(app):
    from db.database import get_db
    from managers import records_manager
    today = datetime.date.today()
    old = (today - datetime.timedelta(days=3)).isoformat()
    with app.app_context():
        records_manager.add("calandreta_golut", "LEA", 210, None, "210 ponches")
        records_manager.add("calandreta_golut", "TOM", 185, None, "185 ponches")
        records_manager.add("que_ausisses", "MAX", 9, 38200, "9 ponches")
        rid = records_manager.add("memoria_6", "JULI", 540, 48000, "540")
        get_db().execute("UPDATE scores SET day = ? WHERE id = ?", (old, rid))
        get_db().commit()
    return old


def test_page_filters_and_csv(tmp_path):
    app, client = make_client(tmp_path, demo=False)
    old = seed(app)
    page = client.get("/admin/records?period=week").get_data(as_text=True)
    assert "Recòrds" in page and "LEA" in page and "JULI" in page and "4</div>" in page
    page = client.get("/admin/records?period=today").get_data(as_text=True)
    assert "JULI" not in page and "LEA" in page
    page = client.get("/admin/records?period=all&game=calandreta_golut").get_data(as_text=True)
    assert "MAX" not in page and "Effacer 2 recòrd(s)" in page
    page = client.get(f"/admin/records?period=week&day={old}").get_data(as_text=True)
    assert "JULI" in page and "TOM" not in page
    assert "TOM" not in client.get("/admin/records?period=all&q=le").get_data(as_text=True)
    csv = client.get("/admin/records?period=all&format=csv")
    assert csv.mimetype == "text/csv" and "LEA" in csv.get_data(as_text=True)
    assert "Recòrds" in client.get("/admin/config").get_data(as_text=True)
    assert "Gérer tous les recòrds" in client.get("/admin/config/jocs/calandreta_golut").get_data(as_text=True)


def test_delete_rename_reset_restore(tmp_path):
    app, client = make_client(tmp_path, demo=False)
    old = seed(app)
    from managers import records_manager
    with app.app_context():
        ids = {r["initials"]: r["id"] for r in records_manager.search()[0]}
    client.post("/admin/records", data={"action": "rename", "ids": [ids["TOM"]], "initials": "tòni"})
    client.post("/admin/records", data={"action": "delete_ids", "ids": [ids["MAX"]], "period": "all"})
    client.post("/admin/records", data={"action": "delete_day", "target_day": old, "period": "all"})
    with app.app_context():
        assert sorted(r["initials"] for r in records_manager.search()[0]) == ["LEA", "TONI"]
        assert len(records_manager.list_backups()) == 2
    client.post("/admin/records", data={"action": "reset", "reset_scope": "all", "reset_game": "calandreta_golut",
                                        "period": "all"})
    with app.app_context():
        assert records_manager.count() == 0
        name = records_manager.list_backups()[0]["name"]
    client.post("/admin/records", data={"action": "restore", "backup": name})
    with app.app_context():
        assert records_manager.count() == 2
        assert records_manager.restore("../x") == 0


def test_settings_banned_and_keep(tmp_path):
    app, client = make_client(tmp_path, demo=False)
    seed(app)
    from managers import records_manager
    client.post("/admin/records", data={"action": "settings", "keep_days": "30", "banned": "pipi, Zut;lea"})
    with app.app_context():
        s = records_manager.get_settings()
        assert s == {"keep_days": 30, "banned": ["PIPI", "ZUT", "LEA"]}
        assert records_manager.clean_initials("zut") == "???"
        records_manager.add("vertadier", "pipi", 3)
        assert records_manager.top("vertadier")[0]["initials"] == "???"
        # JULI (il y a 3 jours) reste, un recòrd de 40 jours part
        from db.database import get_db
        get_db().execute("INSERT INTO scores (game, initials, score, day) VALUES ('vertadier', 'OLD', 1, ?)",
                         ((datetime.date.today() - datetime.timedelta(days=40)).isoformat(),))
        get_db().commit()
        assert records_manager.purge() == 1
    assert "PIPI, ZUT, LEA" in client.get("/admin/records").get_data(as_text=True)
