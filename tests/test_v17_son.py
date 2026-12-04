"""v1.7 : Configuracion > Son (PipeWire simule) et Wi-Fi dans Configuracion."""

import json
import sys

from test_content_transfer import make_client


def _node(i, name, desc, **props):
    return {"id": i, "type": "PipeWire:Interface:Node",
            "info": {"props": {"media.class": "Audio/Sink", "node.name": name, "node.description": desc, **props}}}


SPEAKERS = _node(40, "alsa_output.pci-0000_00_1f.3.analog-stereo", "Audio interne Stéréo analogique")
HDMI = _node(41, "alsa_output.pci-0000_00_1f.3.hdmi-stereo", "HDMI 1")
USB = _node(52, "alsa_output.usb-Logitech_H390-00.analog-stereo", "Logitech H390", **{"device.bus": "usb"})
BT = _node(60, "bluez_output.AA_BB.1", "Casque BT", **{"device.api": "bluez5"})


class FakePipeWire:
    def __init__(self, nodes, default):
        self.nodes, self.default, self.calls = list(nodes), default, []

    def __call__(self, args, timeout=None):
        self.calls.append(args)
        if args[0] == "pw-dump":
            meta = {"type": "PipeWire:Interface:Metadata", "props": {"metadata.name": "default"},
                    "metadata": [{"key": "default.audio.sink", "value": {"name": self.default}}]}
            return json.dumps(self.nodes + [meta])
        if args[:2] == ["wpctl", "set-default"]:
            self.default = next(n["info"]["props"]["node.name"] for n in self.nodes if str(n["id"]) == args[2])
        return ""


def _install(fake, demo=False):
    sm = sys.modules["managers.sound_manager"]
    sm.RUNNER = fake
    sm.WHICH = lambda tool: "/usr/bin/" + tool
    return sm


def test_outputs_listing_and_selection(tmp_path):
    app, client = make_client(tmp_path / "pc", demo=False)
    fake = FakePipeWire([SPEAKERS, HDMI, USB, BT], SPEAKERS["info"]["props"]["node.name"])
    sm = _install(fake)
    outputs = sm.list_outputs()
    assert [o["kind"] for o in outputs] == ["speakers", "hdmi", "usb"]          # pas de Bluetooth
    assert outputs[0]["default"]

    page = client.get("/admin/config/son").get_data(as_text=True)
    assert "Casque USB" in page and "Logitech H390" in page and "Casque BT" not in page
    assert "Volume maximum" not in page and "Son des vidéos du diaporama" in page

    page = client.post("/admin/config/son/sortida", data={"name": USB["info"]["props"]["node.name"]},
                       follow_redirects=True).get_data(as_text=True)
    assert "Casque USB" in page and fake.default.startswith("alsa_output.usb-")
    assert ["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "0.70"] in fake.calls
    with app.app_context():
        assert sm.get_settings()["output"] == USB["info"]["props"]["node.name"]

    # Volume en direct (curseur) puis formulaire complet
    r = client.post("/admin/config/son/reglatges", data={"volume": "45"}, headers={"X-Requested-With": "fetch"})
    assert r.get_json() == {"ok": True, "volume": 45, "muted": False, "error": None}
    assert ["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "0.45"] in fake.calls
    client.post("/admin/config/son/reglatges", data={"volume": "60", "muted": "1", "video_sound": "1"})
    assert ["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "1"] in fake.calls
    with app.app_context():
        s = sm.get_settings()
        assert s["volume"] == 60 and s["muted"] and not s["auto_headset"]
        assert sys.modules["managers.settings_manager"].get_diaporama_settings()["video_sound"] is True

    client.post("/admin/config/son/test", data={"name": HDMI["info"]["props"]["node.name"]})
    assert any(c[0] == "pw-play" and "--target" in c and c[-1].endswith("son-de-test.wav") for c in fake.calls)
    assert "Son" in client.get("/admin/config").get_data(as_text=True)


def test_headset_plug_and_unplug(tmp_path):
    app, client = make_client(tmp_path / "pc", demo=False)
    fake = FakePipeWire([SPEAKERS, HDMI], SPEAKERS["info"]["props"]["node.name"])
    sm = _install(fake)
    notices = []

    class Sock:
        def emit(self, event, payload, namespace=None):
            notices.append((event, payload["text"], namespace))

    watcher = sm.SoundWatcher(app, Sock())
    assert watcher.tick() == (None, None)                        # rien de branche : volume seulement
    fake.nodes.append(USB)
    target, message = watcher.tick()
    assert target["kind"] == "usb" and fake.default == USB["info"]["props"]["node.name"]
    assert notices[-1][0] == "sound_notice" and "casc" in notices[-1][1] and notices[-1][2] == "/kiosk"
    fake.nodes.remove(USB)
    fake.default = HDMI["info"]["props"]["node.name"]             # WirePlumber choisit n'importe quoi
    target, message = watcher.tick()
    assert target["kind"] == "speakers" and "desbrancat" in message
    # HDMI debranche alors qu'il ne jouait pas : rien
    fake.nodes.remove(HDMI)
    assert watcher.tick() == (None, None)

    # Bascule automatique coupee : on ne bouge pas
    with app.app_context():
        sm.set_settings({"auto_headset": False})
    fake.nodes.append(USB)
    assert watcher.tick() == (None, None)


def test_sound_without_pipewire_and_demo(tmp_path):
    app, client = make_client(tmp_path / "pc", demo=False)
    sm = sys.modules["managers.sound_manager"]
    sm.WHICH = lambda tool: None
    page = client.get("/admin/config/son").get_data(as_text=True)
    assert "PipeWire" in page and "Mesa a jorn" in page and "Son des vidéos du diaporama" in page
    assert "à installer" in client.get("/admin/config").get_data(as_text=True)

    app, client = make_client(tmp_path / "demo", demo=True)
    page = client.get("/admin/config/son").get_data(as_text=True)
    assert "Sur la démo" in page
    config = client.get("/admin/config").get_data(as_text=True)
    assert "admin/config/son" in config and "admin/wifi" not in config
    page = client.get("/").get_data(as_text=True)
    assert 'id="sound-toast"' in page


def test_wifi_moved_to_configuration(tmp_path):
    app, client = make_client(tmp_path / "pc", demo=False)
    wm = sys.modules["managers.wifi_manager"]
    wm.status = lambda: {"available": True, "device": "wlan0", "connected": True, "network": "Escòla", "ip": "1.2.3.4",
                         "message": ""}
    wm.scan = lambda rescan=False: []
    page = client.get("/admin/wifi").get_data(as_text=True)
    assert 'href="/admin/config"' in page and "Jòcs amagats</a></div>" not in page
    assert 'sidebar-link active" href="/admin/config"' in page
    assert "connecté : Escòla" in client.get("/admin/config").get_data(as_text=True)
