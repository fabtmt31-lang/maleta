"""v1.6 : recherche / filtres / selection multiple des listes, titre de fin."""

import io
import os
import sys

from test_content_transfer import count, make_client


def _object(client, name, category="", image=True):
    data = {"name_oc": name, "name_fr": name + " fr", "category": category}
    if image:
        data["image"] = (io.BytesIO(b"\x89PNG" + name.encode()), name + ".png")
    client.post("/admin/objects/new", data=data, content_type="multipart/form-data")


def test_lists_have_search_filters_and_selection(tmp_path):
    app, client = make_client(tmp_path / "pc", demo=False)
    _object(client, "Fromatge", "Cosina")
    client.post("/admin/quiz/new", data={"question_fr": "Q ?", "choice_a": "a", "choice_b": "b", "choice_c": "c",
                                         "correct_choice": "a"})
    for url, key in [("/admin/objects", "objects"), ("/admin/media", "media"), ("/admin/vertadier", "vertadier"),
                     ("/admin/quiz", "quiz"), ("/admin/villages", "villages"), ("/admin/jocs/bibliotheca", "roms")]:
        page = client.get(url).get_data(as_text=True)
        assert f'data-list="{key}"' in page and f'data-lf-table="{key}"' in page, url
        assert "lf-check-all" in page and "list-tools.js" in page and "Supprimer…" in page, url
    page = client.get("/admin/objects").get_data(as_text=True)
    assert 'data-flags="active no-tag no-audio no-drawing no-label"' in page   # v1.8 : etiquettes, plus de categorie
    assert 'data-flags="active no-explanation no-source"' in client.get("/admin/quiz").get_data(as_text=True)


def test_bulk_actions_objects(tmp_path):
    app, client = make_client(tmp_path / "pc", demo=False)
    for name in ("Fromatge", "Cassolet", "Pastèl"):
        _object(client, name)
    images_dir = sys.modules["config"].OBJECT_IMAGES_DIR
    assert len(os.listdir(images_dir)) == 3

    client.get("/admin/objects")  # messages des creations
    client.post("/admin/objects/actions", data={"action": "deactivate", "ids": ["1", "2"]}, follow_redirects=True)
    with app.app_context():
        om = sys.modules["managers.object_manager"]
        assert [o["active"] for o in om.list_objects()] == [0, 0, 1]
    with app.app_context():
        lab = sys.modules["managers.label_manager"].create_label("Cosina", "Cuisine")
    client.post("/admin/objects/actions", data={"action": "label_add", "label_id": str(lab), "ids": ["1", "3"]},
                follow_redirects=True)
    with app.app_context():
        by = sys.modules["managers.label_manager"].labels_by_object()
        assert sorted(by) == [1, 3]

    page = client.post("/admin/objects/actions", data={"action": "delete", "ids": ["1", "2", "999"]},
                       follow_redirects=True).get_data(as_text=True)
    assert "2 objet(s) supprimé(s)" in page and "sauvegardes/maleta-sauvegarde-" in page
    assert count(app, "objects") == 1 and len(os.listdir(images_dir)) == 1   # images effacees
    assert any(n.startswith("maleta-sauvegarde-") for n in os.listdir(tmp_path / "pc" / "sauvegardes"))
    page = client.post("/admin/objects/actions", data={"action": "delete"}, follow_redirects=True).get_data(as_text=True)
    assert "Aucun élément sélectionné" in page


def test_bulk_actions_other_lists(tmp_path):
    app, client = make_client(tmp_path / "pc", demo=False)
    for i in range(3):
        client.post("/admin/quiz/new", data={"question_fr": f"Q{i} ?", "choice_a": "a", "choice_b": "b",
                                             "choice_c": "c", "correct_choice": "a"})
        client.post("/admin/villages/new", data={"name_fr": f"V{i}", "name_oc": f"W{i}"})
        client.post("/admin/vertadier/new", data={"word_fr": f"Mot{i}", "is_occitan": "on"})
    client.post("/admin/quiz/actions", data={"action": "delete", "ids": ["1", "3"]})
    client.post("/admin/villages/actions", data={"action": "deactivate", "ids": ["2"]})
    client.post("/admin/vertadier/actions", data={"action": "delete", "ids": ["2"]})
    assert count(app, "quiz_questions") == 1 and count(app, "vertadier_words") == 2
    with app.app_context():
        assert [v["active"] for v in sys.modules["managers.village_manager"].list_villages()] == [1, 0, 1]

    # Photos : « affiche » en groupe, suppression du fichier
    library = sys.modules["config"].MEDIA_LIBRARY_DIR
    client.post("/admin/media/new", data={"file": (io.BytesIO(b"\x89PNGa"), "a.png"), "caption": "A"},
                content_type="multipart/form-data")
    client.post("/admin/media/new", data={"file": (io.BytesIO(b"\x89PNGb"), "b.png"), "caption": "B"},
                content_type="multipart/form-data")
    assert count(app, "media_items") == 2
    client.post("/admin/media/actions", data={"action": "poster_on", "ids": ["1", "2"]})
    with app.app_context():
        assert [m["fullscreen"] for m in sys.modules["managers.media_manager"].list_media()] == [1, 1]
    files_before = len(os.listdir(library))
    client.post("/admin/media/actions", data={"action": "delete", "ids": ["2"]})
    assert count(app, "media_items") == 1 and len(os.listdir(library)) == files_before - 1


def test_fin_title_is_editable(tmp_path):
    app, client = make_client(tmp_path / "pc", demo=False)
    page = client.get("/").get_data(as_text=True)
    assert page.count("Cric e crac, es acabat !") == 7 and "Fin del Quiz" not in page
    assert "Titre de fin de partie" in client.get("/admin/config").get_data(as_text=True)
    sm = sys.modules["managers.settings_manager"]
    with app.app_context():
        texts = sm.get_kiosk_texts()
        texts["fin_title"] = "Acabat !"
        sm.set_kiosk_texts(texts)
    assert client.get("/").get_data(as_text=True).count("Acabat !") == 7


def test_duel_answers_numbered_and_player_buttons(tmp_path):
    app, client = make_client(tmp_path / "pc", demo=True)
    page = client.get("/").get_data(as_text=True)
    duel = page[page.index('id="screen-duel"'):page.index('id="screen-duel-fin"')]
    assert '<span class="answer-key">1</span>' in duel and '<span class="answer-key">2</span>' in duel
    assert "A : " not in duel and duel.count("duel-key") == 4
    assert '<span class="key duel-key">S</span><span class="key duel-key">D</span>' in duel   # touches de la demo
    with app.app_context():
        labels = {a["action"]: a["label"] for a in sys.modules["managers.settings_manager"].GAMEPAD_ACTIONS}
    assert labels["duel_p1_a"].endswith("réponse 1") and labels["duel_p2_b"].endswith("réponse 2")
