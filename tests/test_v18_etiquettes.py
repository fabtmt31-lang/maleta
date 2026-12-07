"""v1.8a : gestion des etiquettes (sans doublons) et dessin des objets."""

import io
import json
import zipfile


from test_content_transfer import ALL_SECTIONS, count, make_client


def png(mode):
    """PNG 8x8 sans Pillow (absent de la demo de bureau, donc de la CI)."""
    import struct
    import zlib

    alpha = mode == "RGBA"
    pixel = b"\xff\x00\x00" + (b"\x00" if alpha else b"")
    raw = b"".join(b"\x00" + pixel * 8 for _ in range(8))

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    head = struct.pack(">IIBBBBB", 8, 8, 8, 6 if alpha else 2, 0, 0, 0)
    return io.BytesIO(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(raw))
                      + chunk(b"IEND", b""))


def test_labels_duplicates_merge(tmp_path):
    app, client = make_client(tmp_path, demo=False)
    with app.app_context():
        from managers import label_manager as lm

        nadal = lm.create_label("Nadal", "Noël")
        try:
            lm.create_label("nadal", "")
            raise AssertionError("doublon accepte")
        except lm.LabelError:
            pass
        try:
            lm.create_label("Fèsta", "noel")
            raise AssertionError("similaire non signale")
        except lm.SimilarLabel as exc:
            assert exc.existing["id"] == nadal
        cosina = lm.create_label("Cosina", "Cuisine")
        assert lm.get_or_create("COSINA") == cosina
        lm.update_label(cosina, "Cosinas", "Cuisine", None)
        assert lm.get_label(cosina)["name_oc"] == "Cosinas"

    resp = client.post("/admin/objects/new", data={
        "name_oc": "Pòt", "name_fr": "Pot", "labels": [str(nadal), str(cosina)]})
    assert resp.status_code == 302
    with app.app_context():
        assert sorted(l["id"] for l in lm.labels_for_object(1)) == sorted([nadal, cosina])
        lm.merge_labels(cosina, nadal)
        assert [l["id"] for l in lm.labels_for_object(1)] == [nadal]
        lm.delete_label(nadal)
        assert lm.labels_for_object(1) == []

    page = client.get("/admin/objects/etiquetas").get_data(as_text=True)
    assert resp.status_code == 302 and "Etiquet" in page


def test_label_quick_json(tmp_path):
    _, client = make_client(tmp_path, demo=False)
    first = client.post("/admin/objects/etiquetas/rapida", data={"name_oc": "Animals"}).get_json()
    assert first["name_oc"] == "Animals" and first["id"]
    again = client.post("/admin/objects/etiquetas/rapida", data={"name_oc": "animals"}).get_json()
    assert "error" in again


def test_drawing_transparency(tmp_path):
    app, client = make_client(tmp_path, demo=False)
    client.post("/admin/objects/new", data={
        "name_oc": "Gat", "name_fr": "Chat", "drawing": (png("RGBA"), "gat.png"), "drawing_game": "on",
    }, content_type="multipart/form-data")
    resp = client.post("/admin/objects/new", data={
        "name_oc": "Can", "name_fr": "Chien", "drawing": (png("RGB"), "can.png"), "drawing_game": "on",
    }, content_type="multipart/form-data", follow_redirects=True)
    assert "transparent" in resp.get_data(as_text=True)
    with app.app_context():
        from managers import object_manager

        names = [o["name_oc"] for o in object_manager.list_game_drawings()]
        assert names == ["Gat"]


def test_export_import_labels(tmp_path):
    app, client = make_client(tmp_path / "a", demo=False)
    with app.app_context():
        from managers import label_manager as lm

        lid = lm.create_label("Nadal", "Noël")
    client.post("/admin/objects/new", data={
        "name_oc": "Estela", "name_fr": "Étoile", "labels": [str(lid)],
        "drawing": (png("RGBA"), "estela.png"), "drawing_game": "on",
    }, content_type="multipart/form-data")
    data = client.get("/admin/transfer/export?media=1&settings=0").data
    content = json.loads(zipfile.ZipFile(io.BytesIO(data)).read("maleta-contenu.json"))
    assert content["objects"][0]["labels"] == ["Nadal"]
    assert content["objects"][0]["drawing_game"] == 1
    assert "category" not in content["objects"][0]

    app2, client2 = make_client(tmp_path / "b", demo=False)
    sections = dict(ALL_SECTIONS, section_labels="1")
    client2.post("/admin/transfer/import", data={
        "bundle": (io.BytesIO(data), "export.zip"), "mode": "merge", **sections,
    }, content_type="multipart/form-data")
    assert count(app2, "labels") == 1
    assert count(app2, "object_labels") == 1
    with app2.app_context():
        from managers import object_manager

        assert [o["name_oc"] for o in object_manager.list_game_drawings()] == ["Estela"]


def test_old_category_ignored_and_csv_labels(tmp_path):
    app, client = make_client(tmp_path, demo=False)
    bundle = json.dumps({"format": "maleta-occitana-contenu", "format_version": 1, "objects": [
        {"name_oc": "Pan", "name_fr": "Pain", "category": "Manjar", "labels": ["Manjar", "manjar", "Cosina"]}]})
    client.post("/admin/transfer/import", data={
        "bundle": (io.BytesIO(bundle.encode()), "c.json"), "mode": "merge", **ALL_SECTIONS,
    }, content_type="multipart/form-data")
    assert count(app, "labels") == 2
    assert count(app, "object_labels") == 2
    with app.app_context():
        from managers import content_transfer

        data, _ = content_transfer.read_csv(
            "objectes.csv", "mot_occitan;mot_francais;etiquettes\nLach;Lait;Manjar, Cosina\n".encode())
        assert data["objects"][0]["labels"] == ["Manjar", "Cosina"]
        export = content_transfer._to_csv(content_transfer.SECTIONS[1], [{"name_oc": "Pan", "labels": ["A", "B"]}])
        assert "Pan;;A, B;" in export
