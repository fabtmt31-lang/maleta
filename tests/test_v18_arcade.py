"""v1.8 : arcade epinglee -- une tuile du menu par jeu retro epingle (et pour
aprene), lancement direct, duree de jeu maximale avec avertissement."""

import io
import sys

from werkzeug.datastructures import FileStorage

from test_content_transfer import make_client


def setup(tmp_path):
    app, client = make_client(tmp_path, demo=False)
    sys.modules["config"].ACTION_LOCKOUT_SECONDS = 0
    from managers import rom_manager
    with app.app_context():
        rom_id = rom_manager.add_rom_upload(FileStorage(io.BytesIO(b"NES\x1a" + bytes(40000)), filename="Super_Tux.nes"))
    return app, client, app.extensions["game_controller"], rom_id


def test_pin_rom_and_launch(tmp_path):
    app, client, gc, rom_id = setup(tmp_path)
    assert not any(a.get("kind") for a in gc.menu_activities)
    client.post("/admin/jocs/menu", data={"action": "rom", "rom_id": rom_id, "pinned": "1",
                                          "next": "/admin/jocs/bibliotheca"})
    tile = gc.menu_activities[-1]
    assert tile["kind"] == "rom" and tile["label_oc"] == "Super Tux" and tile["label_fr"] == "NES"
    assert "checked" in client.get("/admin/jocs/bibliotheca").get_data(as_text=True).split('name="rom_id" value="%d"' % rom_id)[1][:400]
    # La tuile lance directement la partie
    gc.go_to_menu()
    gc.menu_index = len(gc.menu_activities) - 1
    gc.on_action("select")
    payload = gc.get_state_payload()
    assert payload["state"] == "externe" and payload["kind"] == "jocs" and payload["pinned"] and payload["rom_id"] == rom_id
    page = client.get(f"/jocs/joc/{rom_id}").get_data(as_text=True)
    assert "tornar al menú" in page and f"jocsPartida(" in page and ", true);" in page
    assert gc._arcade_stop_timer is None                    # sans limite par defaut
    client.post("/externe/quitter")
    assert gc.state == "menu"
    # Desepingler
    client.post("/admin/jocs/menu", data={"action": "rom", "rom_id": rom_id})
    assert not any(a.get("kind") for a in gc.menu_activities)


def test_max_duration(tmp_path):
    app, client, gc, rom_id = setup(tmp_path)
    client.post("/admin/jocs/menu", data={"action": "rom", "rom_id": rom_id, "pinned": "1"})
    client.post("/admin/jocs/menu", data={"action": "max", "max_minutes": "5"})
    client.post("/admin/jocs/menu", data={"action": "max", "max_minutes": "7"})  # refuse
    from managers import settings_manager
    with app.app_context():
        assert settings_manager.get_arcade_settings()["max_minutes"] == 5
    sent = []
    gc.socketio.emit = lambda event, data=None, **kw: sent.append((event, data))
    gc.start_pinned(gc.menu_activities[-1])
    assert gc._arcade_warn_timer.interval == 240 and gc._arcade_stop_timer.interval == 300
    gc._arcade_warn_timer.cancel()
    gc._arcade_stop_timer.cancel()
    gc._arcade_warn_timer.function()
    assert gc.external["warning"] == "Encara una minuta !"
    assert any(e == "state_changed" and d.get("warning") for e, d in sent)
    gc._arcade_stop_timer.function()
    assert gc.state == "menu" and "Temps de jòc acabat" in gc.menu_notice


def test_aprene_tile_needs_credentials(tmp_path):
    app, client, gc, rom_id = setup(tmp_path)
    client.post("/admin/jocs/menu", data={"action": "aprene", "pinned": "1"})
    assert not any(a.get("kind") == "aprene" for a in gc.menu_activities)
    page = client.get("/admin/jocs").get_data(as_text=True)
    assert "Arcade épinglée" in page
    from managers import hidden_games
    with app.app_context():
        hidden_games.set_aprene_settings(hidden_games.DEFAULT_APRENE_URL, "user", "pass", False)
    gc.reload_settings()
    assert gc.menu_activities[-1]["kind"] == "aprene"
