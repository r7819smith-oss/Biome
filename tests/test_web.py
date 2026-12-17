"""The phone and iPad page (WEB-A, AD-42): local network only, an access code, the
snapshot as JSON, and only the screen's own commands."""

import json
import os
import unittest
import urllib.error
import urllib.request

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from biome.config import load_config
from biome.core.control import ControlThread
from biome.hal.controllers import load_profiles
from biome.hal.midi import MidiManager
from biome.web import server as web
from biome.web.server import WebRemote, local_client, token_for
from test_gui import HAVE_QT, wait_for
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_session import FakeEngine


class Pieces(unittest.TestCase):
    def test_only_local_network_devices(self):
        for ok in ("192.168.1.20", "10.0.0.5", "172.16.3.4", "127.0.0.1", "169.254.1.1",
                   "::1", "fe80::1", "fd00::5", "::ffff:192.168.1.9"):
            self.assertTrue(local_client(ok), ok)
        for bad in ("8.8.8.8", "81.2.69.160", "2a00:1450::1", "::ffff:8.8.8.8", "nonsense"):
            self.assertFalse(local_client(bad), bad)

    def test_codes_and_wrong_guesses(self):
        now = [0.0]
        r = WebRemote(None, code="123456", clock=lambda: now[0])
        self.assertEqual(len(web.new_code()), 6)
        self.assertEqual(r.try_code("a", "123456"), "ok")
        for _ in range(web.WRONG_LIMIT - 1):
            self.assertEqual(r.try_code("a", "000000"), "wrong")
        self.assertEqual(r.try_code("a", "000000"), "wait")
        self.assertEqual(r.try_code("a", "123456"), "wait", "even the right code waits")
        self.assertEqual(r.try_code("b", "123456"), "ok", "another device is not held up")
        now[0] = web.WRONG_WAIT_S + 1
        self.assertEqual(r.try_code("a", "123456"), "ok")

    def test_the_cookie_follows_the_code(self):
        r = WebRemote(None, code="123456")
        self.assertTrue(r.signed_in(f"x=1; biome_remote={token_for('123456')}"))
        self.assertFalse(r.signed_in(None))
        self.assertFalse(r.signed_in("biome_remote=123456"))
        r.code = "654321"
        self.assertFalse(r.signed_in(f"biome_remote={token_for('123456')}"),
                         "a new code signs every phone out")


class Served(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = ControlThread(load_config(use_user_settings=False), engine=FakeEngine(),
                              midi=MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                                               profiles=load_profiles()))
        cls.c.start()
        cls.c.command("select_instrument", "mycelium")
        assert wait_for(lambda: cls.c.snapshot().instrument_id == "mycelium"
                        and not cls.c.snapshot().switching, 4)
        cls.r = WebRemote(cls.c, port=0, host="127.0.0.1", code="246810", log=lambda t: None)
        assert cls.r.start()
        cls.base = f"http://127.0.0.1:{cls.r.port}"

    @classmethod
    def tearDownClass(cls):
        cls.r.stop()
        cls.c.stop()

    def call(self, path, data=None, cookie=True, kind="application/json"):
        body = None if data is None else json.dumps(data).encode()
        req = urllib.request.Request(self.base + path, data=body)
        if body is not None:
            req.add_header("Content-Type", kind)
        if cookie:
            req.add_header("Cookie", f"biome_remote={token_for('246810')}")
        try:
            with urllib.request.urlopen(req, timeout=3) as resp:
                return resp.status, resp.headers, resp.read()
        except urllib.error.HTTPError as e:
            return e.code, e.headers, e.read()

    def command(self, name, *args):
        status, _, body = self.call("/command", {"name": name, "args": list(args)})
        return status == 200 and json.loads(body)["ok"]

    def test_state_says_which_voices_use_a_sound(self):
        """0.6.0a5 (Roy): the page marks the voices that play a sound now."""
        status, _, body = self.call("/state")
        state = json.loads(body)
        self.assertEqual(set(state["slots_in_use"]), {"spore", "wanderer", "resonator"})
        self.assertEqual(len(state["slots"]), 8)
        page = self.call("/", cookie=False)[2]
        self.assertIn(b"Choose sound", page)
        self.assertIn(b"slots_in_use", page)

    def test_page_and_signing_in(self):
        status, headers, body = self.call("/", cookie=False)
        self.assertEqual(status, 200)
        self.assertIn(b"<canvas id=\"field\"", body)
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertEqual(self.call("/state", cookie=False)[0], 401)
        self.assertEqual(self.call("/command", {"name": "toggle_mute", "args": []},
                                   cookie=False)[0], 401)
        self.assertEqual(self.call("/login", {"code": "111111"}, cookie=False)[0], 403)
        status, headers, _ = self.call("/login", {"code": "246810"}, cookie=False)
        self.assertEqual(status, 200)
        cookie = headers["Set-Cookie"]
        self.assertIn(token_for("246810"), cookie)
        self.assertIn("SameSite=Strict", cookie)
        self.assertIn("HttpOnly", cookie)

    def test_state_carries_the_recording_and_accepts_the_record_command(self):
        """GIG-A: the page's Rec button sends master_record; the state says if it runs."""
        s = json.loads(self.call("/state")[2])
        self.assertEqual(s["rec"], [False, 0])
        status, _, _ = self.call("/command", {"name": "master_record", "args": []})
        self.assertEqual(status, 200)
        self.assertEqual(self.call("/command", {"name": "master_record", "args": [1]})[0], 400)

    def test_scenes_are_listed_and_only_saved_ones_recalled(self):
        s = json.loads(self.call("/state")[2])
        self.assertEqual(len(s["scenes"]), 8)
        self.assertEqual(s["scene_now"], -1)
        self.assertEqual(self.call("/command", {"name": "scene_recall", "args": [0]})[0], 400)  # empty
        self.assertEqual(self.call("/command", {"name": "scene_recall", "args": [9]})[0], 400)
        self.assertEqual(self.call("/command", {"name": "scene_recall", "args": ["0"]})[0], 400)

    def test_saving_a_scene_from_the_phone_is_checked_and_needs_two_taps_to_replace(self):
        """GIG-D: the second player can save; a saved slot is replaced only by a second save."""
        bad = ([8], ["0"], [True], [0, 5], [0, "x" * 31], [-1], [])
        for args in bad:
            self.assertEqual(self.call("/command", {"name": "scene_save", "args": args})[0], 400, args)
        self.assertEqual(self.call("/command", {"name": "scene_save", "args": [6, "From phone"]})[0], 200)
        self.assertTrue(wait_for(lambda: self.c.snapshot().scenes[6].name == "From phone"))
        self.c.command("scene_rename", 6, "Kept")
        self.assertTrue(wait_for(lambda: self.c.snapshot().scenes[6].name == "Kept"))
        self.call("/command", {"name": "scene_save", "args": [6]})          # first tap: asks only
        self.assertTrue(wait_for(lambda: "save again to replace" in " ".join(self.c.snapshot().messages)))
        self.assertEqual(self.c.snapshot().scenes[6].name, "Kept")
        self.call("/command", {"name": "scene_save", "args": [6]})          # second tap: replaces
        self.assertTrue(wait_for(lambda: "Saved scene 7" in " ".join(self.c.snapshot().messages)))
        for args in ([8], ["0"], [True], [-1], []):
            self.assertEqual(self.call("/command", {"name": "scene_clear_tap", "args": args})[0], 400, args)
        self.call("/command", {"name": "scene_clear_tap", "args": [6]})     # 0.10.1a22: first tap asks only
        self.assertTrue(wait_for(lambda: "will be cleared" in " ".join(self.c.snapshot().messages)))
        self.assertTrue(self.c.snapshot().scenes[6].name)
        self.call("/command", {"name": "scene_clear_tap", "args": [6]})     # second tap clears
        self.assertTrue(wait_for(lambda: not self.c.snapshot().scenes[6].name and
                                 self.c.snapshot().scene_now == -1))

    def test_commands_must_be_json(self):
        """A form posted from another web site cannot be JSON without asking first."""
        status, _, _ = self.call("/command", {"name": "toggle_mute", "args": []}, kind="text/plain")
        self.assertEqual(status, 400)

    def test_state_mirrors_the_snapshot(self):
        status, _, body = self.call("/state")
        self.assertEqual(status, 200)
        s = json.loads(body)
        self.assertEqual(s["instrument_id"], "mycelium")
        labels = [g[0] for g in s["groups"]]
        self.assertEqual(labels[:5], ["Main", "Field", "Moves", "Sound", "Strips"])
        ids = {p["id"] for p in s["params"]}
        self.assertIn("master.volume", ids)
        self.assertNotIn("input.dry", ids, "monitoring stays on the System page")
        grains = next(p for p in s["params"] if p["id"] == "mycelium.grains_mist")
        self.assertEqual(grains["labels"], ["Synth", "Grains"])
        self.assertIn("palette", s["visual"])
        self.assertEqual(len(s["visual"]["palette"]), 8)
        self.assertEqual(len(s["levels"]), 4)
        self.assertEqual(len(s["presets"]), 7)

    def test_settings_presets_and_planting(self):
        self.assertTrue(self.command("set_position", "mycelium.level_pluck", 0.25))
        self.assertTrue(wait_for(lambda: abs(next(
            v.position for v in self.c.snapshot().params if v.id == "mycelium.level_pluck")
            - 0.25) < 0.01))
        self.assertTrue(self.command("set", "mycelium.species", 3))
        before = self.c.snapshot().visual.get("population", 0)
        self.assertTrue(self.command("touch", "pad", [6, 1, True]))
        self.assertTrue(self.command("touch", "pad", [6, 1, False]))
        self.assertTrue(wait_for(lambda: self.c.snapshot().visual.get("population", 0) > before))
        self.assertTrue(any(o[2:4] == (6, 1) and o[1] == 3
                            for o in self.c.snapshot().visual["field"]))
        name, kind = self.c.snapshot().presets[0].name, self.c.snapshot().presets[0].kind
        self.assertTrue(self.command("preset_recall", name, kind))
        self.assertTrue(wait_for(lambda: self.c.snapshot().preset == name))

    def test_sounds_for_each_species(self):
        """Roy, 2026-12-04: "no sample choice options for phone or iPad"."""
        status, _, body = self.call("/sounds")
        listed = json.loads(body)
        self.assertEqual(status, 200)
        rels = [s[0] for s in listed["sounds"]]
        self.assertIn("Drone low.wav", rels)
        state = json.loads(self.call("/state")[2])
        self.assertEqual(state["sounds_key"], listed["key"])
        self.assertEqual(len(state["grid"]), 64, "SP-B: the sample grid's 64 tiles")
        filled = [t for t in state["grid"] if t]
        self.assertTrue(filled and all(t[2] in rels and len(t[1]) == 3 for t in filled))
        self.assertIsInstance(state["grid_sel"], int)
        self.assertEqual([s[0] for s in state["slots"]][-2:], ["wanderer", "resonator"])
        self.assertTrue(self.command("use_sample", "wanderer", "Drone low.wav"))
        self.assertTrue(wait_for(lambda: dict((s, r) for s, _, r in self.c.snapshot().sample_slots)
                                 ["wanderer"] == "Drone low.wav"))
        self.assertTrue(self.command("audition", "Mist.wav"))
        self.assertTrue(self.command("audition_stop"))
        self.assertFalse(self.command("use_sample", "wanderer", "../../etc/passwd"))
        self.assertFalse(self.command("use_sample", "nobody", "Mist.wav"))
        self.assertFalse(self.command("audition", "/Users/roy/secret.wav"))
        self.assertEqual(self.call("/sounds", cookie=False)[0], 401)

    def test_anything_else_is_refused(self):
        for name, args in (("set_position", ["input.dry", 1.0]),      # feedback risk
                           ("set_position", ["master.volume", 2.0]),  # out of range
                           ("set_position", ["nothing.here", 0.5]),
                           ("set", ["master.volume", float("nan")]),
                           ("touch", ["note", True]),
                           ("touch", ["pad", [9, 1, True]]),
                           ("touch", ["pad", [1, 1, "yes"]]),
                           ("preset_recall", ["No such preset", "user"]),
                           ("preset_delete", []), ("save_settings", [{"web": {"enabled": True}}]),
                           ("samples_import", [["/"]]), ("sample_delete", ["a.wav"]),
                           ("select_instrument", ["test_voice"]), ("restart_audio", [])):
            self.assertFalse(self.command(name, *args), name)

    def test_unknown_paths(self):
        self.assertEqual(self.call("/settings.json")[0], 404)
        self.assertEqual(self.call("/../config/defaults.json")[0], 404)


class Switching(unittest.TestCase):
    class Control:
        def __init__(self):
            self.sent = []

        def command(self, *args):
            self.sent.append(args)

    def test_off_by_default_and_remembered(self):
        c = self.Control()
        r = WebRemote.from_config(c, load_config(use_user_settings=False))
        self.assertFalse(r.running)
        self.assertEqual(r.port, 8765)
        self.assertEqual(c.sent, [("save_settings", {"web": {"code": r.code}})],
                         "a code is made once and kept")
        r.port = 0
        r.host = "127.0.0.1"
        r.log = lambda t: None
        self.assertTrue(r.switch(True))
        self.assertTrue(r.running)
        self.assertEqual(c.sent[-1], ("save_settings", {"web": {"enabled": True}}))
        r.switch(False)
        self.assertFalse(r.running)
        self.assertEqual(c.sent[-1], ("save_settings", {"web": {"enabled": False}}))

        r.new_code()
        self.assertEqual(c.sent[-1], ("save_settings", {"web": {"code": r.code}}))
        self.assertTrue(r.set_code(" 4321 "))                 # one of his own choosing
        self.assertEqual(c.sent[-1], ("save_settings", {"web": {"code": "4321"}}))
        for bad in ("12a456", "123", "123456789", "１２３４"):
            self.assertFalse(r.set_code(bad), bad)
        self.assertEqual(r.code, "4321")

    def test_starts_when_the_settings_say_so(self):
        c = self.Control()
        config = load_config(use_user_settings=False)
        config["web"] = {"enabled": True, "port": 0, "code": "135790"}
        r = WebRemote.from_config(c, config)
        try:
            self.assertTrue(r.running)
            self.assertEqual(r.code, "135790")
            self.assertEqual(c.sent, [], "nothing new to remember")
        finally:
            r.stop()

    def test_a_busy_port_is_explained(self):
        a = WebRemote(self.Control(), port=0, host="127.0.0.1", log=lambda t: None)
        a.start()
        try:
            b = WebRemote(self.Control(), port=a.port, host="127.0.0.1", log=lambda t: None)
            self.assertFalse(b.switch(True, remember=False))
            self.assertIn(f"port {a.port}", b.problem)
        finally:
            a.stop()


@unittest.skipUnless(HAVE_QT, "PySide6 not installed")
class SystemPageSwitch(unittest.TestCase):
    def test_switch_shows_where_and_the_code(self):
        from PySide6.QtWidgets import QApplication
        from biome.ui.system import SystemPage
        QApplication.instance() or QApplication([])
        c = Switching.Control()
        c.snapshot = lambda: type("S", (), {"params": ()})()
        r = WebRemote(c, port=0, host="127.0.0.1", code="112233", log=lambda t: None)
        page = SystemPage(c, r)
        try:
            self.assertFalse(page.web.checked)
            self.assertIn("home Wi-Fi", page.web_note.text())
            page._web_switched(True)
            self.assertTrue(page.web.checked and r.running)
            self.assertIn("Access code: 112233", page.web_note.text())
            self.assertIn(f":{r.port}", page.web_note.text())
            page._web_set_code("")                            # empty: a new random one
            self.assertNotEqual(r.code, "112233")
            self.assertIn(f"Access code: {r.code}", page.web_note.text())
            page._web_set_code("24680")
            self.assertIn("Access code: 24680", page.web_note.text())
            page._web_set_code("abc")
            self.assertEqual(r.code, "24680")
            self.assertIn("4 to 8 digits", page.web_note.text())
            page._web_switched(False)
            self.assertFalse(page.web.checked or r.running)
        finally:
            r.stop()
        self.assertTrue(SystemPage(c).web.isHidden(), "no server: no switch")


class ServedOrbital(unittest.TestCase):
    """GIG-D: ORBITAL on the phone: the space is drawn and the throw and side buttons work."""

    @classmethod
    def setUpClass(cls):
        cls.c = ControlThread(load_config(use_user_settings=False), engine=FakeEngine(),
                              midi=MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                                               profiles=load_profiles()))
        cls.c.start()
        cls.c.command("select_instrument", "orbital")
        assert wait_for(lambda: cls.c.snapshot().instrument_id == "orbital"
                        and not cls.c.snapshot().switching, 4)
        cls.r = WebRemote(cls.c, port=0, host="127.0.0.1", code="246810", log=lambda t: None)
        assert cls.r.start()
        cls.base = f"http://127.0.0.1:{cls.r.port}"

    @classmethod
    def tearDownClass(cls):
        cls.r.stop()
        cls.c.stop()

    call = Served.call

    def test_the_space_is_in_the_state_and_the_touch_commands_are_checked(self):
        self.assertEqual(self.call("/command", {"name": "touch", "args": ["pad", [1, 1, True]]})[0], 200)
        self.assertEqual(self.call("/command", {"name": "touch", "args": ["pad", [1, 1, False]]})[0], 200)
        self.assertTrue(wait_for(lambda: json.loads(self.call("/state")[2])["visual"].get("bodies")))
        visual = json.loads(self.call("/state")[2])["visual"]
        for key in ("sun", "bodies", "trails", "family_colours", "forces", "frozen"):
            self.assertIn(key, visual)
        ok = ({"name": "touch", "args": ["throw", [1.0, 1.0, 3.0, 2.5]]},
              {"name": "touch", "args": ["force", True]}, {"name": "touch", "args": ["clear", True]},
              {"name": "touch", "args": ["lock", True]}, {"name": "touch", "args": ["duplicate", True]},
              {"name": "touch", "args": ["freeze", True]})
        for command in ok:
            self.assertEqual(self.call("/command", command)[0], 200, command)
        for command in ({"name": "touch", "args": ["throw", [1, 1, 3]]},
                        {"name": "touch", "args": ["throw", [1, 1, 3, "x"]]},
                        {"name": "touch", "args": ["throw", [1, 1, 3, 99]]},
                        {"name": "touch", "args": ["throw", True]},
                        {"name": "touch", "args": ["force", False]},
                        {"name": "touch", "args": ["select_instrument", True]}):
            self.assertEqual(self.call("/command", command)[0], 400, command)

    def test_the_panic_command_is_accepted_without_arguments_only(self):
        """0.10.1a16: the page's hold-to-reopen button."""
        self.assertEqual(self.call("/command", {"name": "panic_audio", "args": []})[0], 200)
        self.assertEqual(self.call("/command", {"name": "panic_audio", "args": [1]})[0], 400)

    def test_a_thrown_object_moves(self):
        self.c.command("all_off")
        self.c.command("touch", "pad", (1, 1, True))
        self.assertTrue(wait_for(lambda: self.c.snapshot().visual.get("bodies")))
        b = self.c.snapshot().visual["bodies"][0]
        self.assertEqual(self.call("/command", {"name": "touch", "args": [
            "throw", [b[2], b[3], b[2] + 2.0, b[3]]]})[0], 200)
        self.assertTrue(wait_for(lambda: self.c.snapshot().visual["bodies"] and
                                 abs(self.c.snapshot().visual["bodies"][0][2] - b[2]) > 0.05, 3))


class ServedResonance(unittest.TestCase):
    """RS-C: RESONANCE on the phone: the sculpture is drawn, pads strike and bow it, the
    buttons work, and Live input stays off the page."""

    @classmethod
    def setUpClass(cls):
        cls.c = ControlThread(load_config(use_user_settings=False), engine=FakeEngine(),
                              midi=MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                                               profiles=load_profiles()))
        cls.c.start()
        cls.c.command("select_instrument", "resonance")
        assert wait_for(lambda: cls.c.snapshot().instrument_id == "resonance"
                        and not cls.c.snapshot().switching, 4)
        cls.r = WebRemote(cls.c, port=0, host="127.0.0.1", code="246810", log=lambda t: None)
        assert cls.r.start()
        cls.base = f"http://127.0.0.1:{cls.r.port}"

    @classmethod
    def tearDownClass(cls):
        cls.r.stop()
        cls.c.stop()

    call = Served.call

    def test_the_sculpture_is_in_the_state_and_touches_are_checked(self):
        self.assertEqual(self.call("/command", {"name": "touch", "args": ["pad", [0, 7, True]]})[0], 200)
        self.assertEqual(self.call("/command", {"name": "touch", "args": ["pad", [0, 7, False]]})[0], 200)
        visual = json.loads(self.call("/state")[2])["visual"]
        for key in ("sculpt", "nodes", "colours", "muted", "damp", "material", "frozen", "pulses"):
            self.assertIn(key, visual)
        self.assertEqual(len(visual["nodes"]), 16)
        for name in ("material", "damp", "freeze"):
            self.assertEqual(self.call("/command", {"name": "touch", "args": [name, True]})[0], 200, name)
        self.assertEqual(self.call("/command", {"name": "touch", "args": ["damp", False]})[0], 400)

    def test_live_input_cannot_be_switched_from_the_page(self):
        ids = [p[0] for p in json.loads(self.call("/state")[2])["params"]] \
            if isinstance(json.loads(self.call("/state")[2])["params"][0], list) else \
            [p["id"] for p in json.loads(self.call("/state")[2])["params"]]
        self.assertNotIn("resonance.input", ids)
        self.assertEqual(self.call("/command", {"name": "set", "args": ["resonance.input", 1]})[0], 400)


class ServedPrism(unittest.TestCase):
    """PRISM PR-E: the bands are drawn on the phone, pads choose operations, the chips work, and
    Line in stays off the page."""

    @classmethod
    def setUpClass(cls):
        cls.c = ControlThread(load_config(use_user_settings=False), engine=FakeEngine(),
                              midi=MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                                               profiles=load_profiles()))
        cls.c.start()
        cls.c.command("select_instrument", "prism")
        assert wait_for(lambda: cls.c.snapshot().instrument_id == "prism"
                        and not cls.c.snapshot().switching, 4)
        cls.r = WebRemote(cls.c, port=0, host="127.0.0.1", code="246810", log=lambda t: None)
        assert cls.r.start()
        cls.base = f"http://127.0.0.1:{cls.r.port}"

    @classmethod
    def tearDownClass(cls):
        cls.r.stop()
        cls.c.stop()

    call = Served.call

    def test_the_bands_are_in_the_state_and_pads_and_chips_work(self):
        visual = json.loads(self.call("/state")[2])["visual"]
        for key in ("prism", "bands", "ops", "colours", "sources", "keep"):
            self.assertIn(key, visual)
        self.assertEqual(len(visual["bands"]), 8)
        self.assertEqual(self.call("/command", {"name": "touch", "args": ["pad", [2, 7, True]]})[0], 200)
        self.assertEqual(self.call("/command", {"name": "touch", "args": ["pad", [2, 7, False]]})[0], 200)
        self.assertTrue(wait_for(lambda: json.loads(self.call("/state")[2])["visual"]["bands"][0][7] == 2, 3),
                        "band 1 now Stretch")
        for name in ("keep", "lens", "replace", "sample", "clear"):
            self.assertEqual(self.call("/command", {"name": "touch", "args": [name, True]})[0], 200, name)
        self.assertEqual(self.call("/command", {"name": "touch", "args": ["live", True]})[0], 200)

    def test_the_mixer_is_in_the_state_and_validates_its_commands(self):
        mix = json.loads(self.call("/state")[2])["mix"]
        self.assertEqual([m[0] for m in mix], ["prism"])
        self.assertEqual(self.call("/command", {"name": "mix", "args": ["prism", "mute"]})[0], 200)
        self.assertTrue(wait_for(lambda: json.loads(self.call("/state")[2])["mix"][0][4], 3))
        self.assertEqual(self.call("/command", {"name": "mix", "args": ["prism", "mute"]})[0], 200)
        self.assertEqual(self.call("/command", {"name": "mix", "args": ["prism", "db", -6]})[0], 200)
        self.assertEqual(self.call("/command", {"name": "mix", "args": ["prism", "db", 99]})[0], 400)
        self.assertEqual(self.call("/command", {"name": "mix", "args": ["orbital", "mute"]})[0], 400, "not playing")
        self.assertEqual(self.call("/command", {"name": "mix", "args": ["prism", "boom"]})[0], 400)

    def test_the_instrument_selector_lists_instruments_and_toggles_them(self):
        """0.10.1a5 (Roy: an instrument selector on the iPad): every built instrument is listed;
        a tap starts or stops one; an unknown id is refused."""
        state = json.loads(self.call("/state")[2])
        ids = [i[0] for i in state["instruments"]]
        self.assertEqual(set(ids), {"test_voice", "mycelium", "sediment", "orbital", "resonance", "prism"})
        self.assertEqual(self.call("/command", {"name": "toggle_player", "args": ["orbital"]})[0], 200)
        self.assertTrue(wait_for(lambda: "orbital" in [m[0] for m in json.loads(self.call("/state")[2])["mix"]], 4),
                        "ORBITAL is playing")
        self.assertEqual(self.call("/command", {"name": "toggle_player", "args": ["orbital"]})[0], 200)
        self.assertTrue(wait_for(lambda: [m[0] for m in json.loads(self.call("/state")[2])["mix"]] == ["prism"], 6),
                        "a second tap stops it again")
        self.assertEqual(self.call("/command", {"name": "toggle_player", "args": ["nothing"]})[0], 400)
        self.assertEqual(self.call("/command", {"name": "toggle_player", "args": []})[0], 400)
        self.assertEqual(self.call("/command", {"name": "toggle_player", "args": [7]})[0], 400)
        page = self.call("/")[2].decode() if isinstance(self.call("/")[2], bytes) else self.call("/")[2]
        self.assertIn('$("title").onclick', page)

    def test_the_diagnostics_report_is_served_to_a_signed_in_page_only(self):
        status, _, body = self.call("/diagnostics")
        self.assertEqual(status, 200)
        text = body.decode() if isinstance(body, bytes) else body
        self.assertIn("BIOME diagnostics", text)

    def test_a_tick_for_each_instrument_prism_can_hear(self):
        hear = lambda: {h[0]: h for h in json.loads(self.call("/state")[2])["visual"]["hear"]}
        self.assertEqual(set(hear()), {"test_voice", "mycelium", "sediment", "orbital", "resonance"})
        self.assertTrue(hear()["mycelium"][2], "ticked by default")
        self.assertEqual(self.call("/command", {"name": "touch", "args": ["from_mycelium", True]})[0], 200)
        self.assertTrue(wait_for(lambda: not hear()["mycelium"][2], 3))
        self.assertEqual(self.call("/command", {"name": "touch", "args": ["from_nothing", True]})[0], 200)

    def test_line_in_is_on_the_page_for_prism_but_gain_and_monitoring_are_not(self):
        """0.9.0a10 (Roy: the iPad missed Line in on/off); the warning shows in the page's messages."""
        ids = [p["id"] if isinstance(p, dict) else p[0] for p in json.loads(self.call("/state")[2])["params"]]
        self.assertIn("prism.live", ids)
        self.assertNotIn("input.gain", ids)
        self.assertEqual(self.call("/command", {"name": "set", "args": ["prism.live", 1]})[0], 200)
        self.assertTrue(wait_for(lambda: any("Line in is on" in m for m in json.loads(self.call("/state")[2])["messages"]), 3))
        self.assertEqual(self.call("/command", {"name": "set", "args": ["prism.live", 0]})[0], 200)
        self.assertEqual(self.call("/command", {"name": "set", "args": ["input.gain", 1]})[0], 400)


if __name__ == "__main__":
    unittest.main()
