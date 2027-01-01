"""Milestone 1C: parameter presets (store, recall with glide, control thread commands and
the presets page). Files go to temporary folders; no hardware is used."""

import json
import os
import tempfile
import time
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from biome.config import load_config
from biome.core.control import ControlThread
from biome.core.parameters import build_parameters
from biome.core.presets import FACTORY_DIR, PresetError, PresetStore
from biome.core.session import PlaySession, load_mapping
from biome.hal.controllers import load_profiles
from biome.hal.events import ControlEvent
from biome.hal.midi import MidiManager
from biome.instruments import INSTRUMENTS
from biome.instruments.test_voice import TestVoice
from test_gui import HAVE_QT, wait_for
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_session import FakeEngine

TV = "test_voice"
LCX = "Launch Control XL 3"


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.user = Path(self.tmp.name)
        self.store = PresetStore(self.user)

    def tearDown(self):
        self.tmp.cleanup()

    def test_factory_presets_load_and_stay_in_range(self):
        factory = [p for p in self.store.list(TV) if p.kind == "factory"]
        self.assertEqual([p.name for p in factory], ["Bright pluck", "Low drone", "Soft swell"])
        params = {p.id: p for p in TestVoice.parameters()}
        for info in factory:
            self.assertEqual(info.problem, "")
            values = self.store.load(info, TV)
            self.assertEqual(set(values), set(params), info.name)
            for pid, v in values.items():
                self.assertEqual(params[pid]._clean(v), v, f"{info.name} {pid} out of range")
            self.assertLessEqual(values["voice.level"], 0.2, "conservative level")
        for path in FACTORY_DIR.rglob("*.json"):
            self.assertEqual(json.loads(path.read_text())["instrument"], path.parent.name)

    def test_orbital_factory_presets(self):
        """OR-F: seven ORBITAL presets, each naming every parameter, all in range and at
        conservative levels; the sample preset names sounds that exist."""
        from biome.core.parameters import build_parameters
        from biome.instruments.orbital import Orbital
        reg = build_parameters(Orbital)
        own = [pid for pid in reg.ids() if not pid.startswith(("master.", "bed.", "music.", "climate.", "connect.", "weather.", "memory."))]
        factory = [p for p in self.store.list("orbital") if p.kind == "factory"]
        self.assertEqual(len(factory), 7)
        for info in factory:
            self.assertEqual(info.problem, "", info.name)
            values = self.store.load(info, "orbital")
            self.assertEqual(set(values), set(own), info.name)
            for pid, v in values.items():
                self.assertEqual(reg[pid]._clean(v), v, f"{info.name} {pid} out of range")
            self.assertLessEqual(values["orbital.activity"], 16)
            for n in range(1, 5):
                self.assertLessEqual(values[f"orbital.level_{n}"], 1.0)
        walk = next(p for p in factory if p.name == "Sample walk")
        sounds = self.store.load_samples(walk, "orbital")
        self.assertEqual(set(sounds), {"bell", "pluck", "glass", "low"})
        for rel in sounds.values():
            self.assertTrue((FACTORY_DIR.parent / "samples" / "demo" / rel).exists(), rel)

    def test_mycelium_factory_presets(self):
        """2E (five) and SG-F (two) MYCELIUM presets, each naming every parameter, all in range."""
        from biome.core.parameters import FOLLOWED_IDS, SHARED_PARAMETER_IDS, build_parameters
        from biome.instruments.mycelium import Mycelium
        reg = build_parameters(Mycelium)
        own = [pid for pid in reg.ids() if pid not in SHARED_PARAMETER_IDS or pid in FOLLOWED_IDS]
        factory = [p for p in self.store.list("mycelium") if p.kind == "factory"]
        self.assertEqual(len(factory), 7)       # 2E five, SG-F two
        for info in factory:
            self.assertEqual(info.problem, "")
            values = self.store.load(info, "mycelium")
            self.assertEqual(sorted(values), sorted(own), info.name)
            for pid, v in values.items():
                self.assertEqual(reg[pid]._clean(v), v, f"{info.name} {pid} out of range")

    def test_sediment_factory_presets(self):
        """SD-F: seven SEDIMENT presets, each naming every parameter, all in range."""
        from biome.core.parameters import FOLLOWED_IDS, SHARED_PARAMETER_IDS, build_parameters
        from biome.instruments.sediment import Sediment
        reg = build_parameters(Sediment)
        own = [pid for pid in reg.ids() if (pid not in SHARED_PARAMETER_IDS or pid in FOLLOWED_IDS)
               and pid not in Sediment.not_in_presets]          # BG-B: Memory source
        factory = [p for p in self.store.list("sediment") if p.kind == "factory"]
        self.assertEqual(len(factory), 7)
        for info in factory:
            self.assertEqual(info.problem, "")
            values = self.store.load(info, "sediment")
            self.assertEqual(sorted(values), sorted(own), info.name)
            for pid, v in values.items():
                self.assertEqual(reg[pid]._clean(v), v, f"{info.name} {pid} out of range")

    def test_prism_factory_presets(self):
        """PR-F: ten PRISM presets, each naming every parameter, all in range; none turns on a source."""
        from biome.core.parameters import FOLLOWED_IDS, SHARED_PARAMETER_IDS, build_parameters
        from biome.instruments.prism import Prism
        reg = build_parameters(Prism)
        own = [pid for pid in reg.ids() if (pid not in SHARED_PARAMETER_IDS or pid in FOLLOWED_IDS) and pid not in Prism.not_in_presets]
        factory = [p for p in self.store.list("prism") if p.kind == "factory"]
        self.assertEqual(len(factory), 10)
        for info in factory:
            self.assertEqual(info.problem, "")
            values = self.store.load(info, "prism")
            self.assertEqual(sorted(values), sorted(own), info.name)
            for pid, v in values.items():
                self.assertEqual(reg[pid]._clean(v), v, f"{info.name} {pid} out of range")
        for pid in ("prism.live", "prism.lens", "prism.replace"):
            self.assertIn(pid, Prism.not_in_presets, "a preset never switches a source on")

    def test_save_list_load(self):
        info = self.store.save(TV, "  Night   air ", {"voice.cutoff": 900.0})
        self.assertEqual(info.name, "Night air")
        self.assertEqual(info.path, self.user / TV / "night-air.json")
        self.assertEqual(self.store.load(self.store.find(TV, "Night air"), TV), {"voice.cutoff": 900.0})
        data = json.loads(info.path.read_text())
        self.assertEqual((data["format"], data["version"], data["instrument"]), ("biome-preset", 1, TV))
        self.assertEqual(list((self.user / TV).glob("*.tmp")), [])

    def test_names_must_be_new_and_sensible(self):
        self.store.save(TV, "Mine", {})
        for name in ("mine", "Soft swell", "", "   ", "x" * 41):
            with self.subTest(name=name), self.assertRaises(PresetError):
                self.store.save(TV, name, {})

    def test_overwrite_rename_duplicate_delete(self):
        info = self.store.save(TV, "A", {"voice.rq": 0.3})
        info = self.store.save(TV, "A", {"voice.rq": 0.4}, replace=info)
        self.assertEqual(self.store.load(info, TV), {"voice.rq": 0.4})
        renamed = self.store.rename(info, TV, "B")
        self.assertFalse(info.path.exists())
        self.assertEqual(self.store.load(renamed, TV), {"voice.rq": 0.4})
        copy1 = self.store.duplicate(renamed, TV)
        copy2 = self.store.duplicate(renamed, TV)
        self.assertEqual((copy1.name, copy2.name), ("B copy", "B copy 2"))
        self.store.delete(copy1)
        self.assertEqual([p.name for p in self.store.list(TV) if p.kind == "user"], ["B", "B copy 2"])

    def test_factory_presets_are_read_only_but_can_be_duplicated(self):
        soft = self.store.find(TV, "Soft swell")
        for action in (lambda: self.store.save(TV, "Soft swell", {}, replace=soft),
                       lambda: self.store.rename(soft, TV, "Other"),
                       lambda: self.store.delete(soft)):
            with self.assertRaises(PresetError):
                action()
        copy = self.store.duplicate(soft, TV)
        self.assertEqual((copy.name, copy.kind), ("Soft swell copy", "user"))
        self.assertEqual(self.store.load(copy, TV), self.store.load(soft, TV))

    def test_damaged_newer_and_foreign_files_are_listed_not_loaded(self):
        folder = self.user / TV
        folder.mkdir(parents=True)
        (folder / "broken.json").write_text("{not json")
        (folder / "future.json").write_text(json.dumps(
            {"format": "biome-preset", "version": 99, "instrument": TV, "name": "Future", "parameters": {}}))
        (folder / "other.json").write_text(json.dumps(
            {"format": "biome-preset", "version": 1, "instrument": "orbital", "name": "O", "parameters": {}}))
        problems = {p.name: p.problem for p in self.store.list(TV) if p.kind == "user"}
        self.assertIn("damaged", problems["broken"])
        self.assertIn("newer BIOME", problems["future"])
        self.assertIn("another instrument", problems["other"])

    def test_next_name(self):
        self.store.save(TV, "Test voice 1", {})
        self.assertEqual(self.store.next_name(TV, "Test voice"), "Test voice 2")


class RecallTests(unittest.TestCase):
    def setUp(self):
        self.now = 10.0
        midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        midi.poll(force=True)
        self.engine = FakeEngine()
        self.s = PlaySession(self.engine, midi, build_parameters(TestVoice, -18.0), load_mapping(),
                             TestVoice, clock=lambda: self.now, choices=list(INSTRUMENTS.values()))
        for e in midi.drain():
            self.s.handle(e)

    def advance(self, seconds):
        self.now += seconds
        self.s.tick()

    def test_values_glide_then_land_exactly(self):
        self.s.handle(ControlEvent("Launchpad Pro MK3", "press", "pad", 100, 0, 7))
        self.s.apply_values({"voice.cutoff": 4800.0, "voice.transpose": -12.0}, glide_s=0.3)
        self.assertEqual(self.s.params.value("voice.transpose"), -12, "steps change at once")
        self.assertEqual(self.s.params.value("voice.cutoff"), 1200, "glides from where it was")
        self.assertEqual(self.s.instrument_values()["voice.cutoff"], 4800, "saving uses the target")
        self.advance(0.15)
        self.assertAlmostEqual(self.s.params.value("voice.cutoff"), (1200 * 4800) ** 0.5, delta=1)
        self.assertTrue(any(c[0] == "set" for c in self.engine.calls), "the sounding note follows")
        self.advance(0.2)
        self.assertEqual(self.s.params.value("voice.cutoff"), 4800.0)
        self.assertEqual(self.s.params.value("voice.level"), 0.12, "missing values: default")

    def test_master_volume_is_never_recalled(self):
        self.s.set_from_screen("master.volume", -40)
        self.s.apply_values({"master.volume": 0.0, "voice.rq": 0.2})
        self.assertEqual(self.s.params.value("master.volume"), -40)
        self.assertEqual(self.engine.master_db, -40)

    def test_a_hand_on_the_control_ends_the_glide(self):
        self.s.apply_values({"voice.cutoff": 8000.0}, glide_s=1.0)
        self.advance(0.1)
        self.s.handle(ControlEvent(LCX, "turn", "encoder", 4, 0, 0))
        self.advance(0.2)                  # the turn's own short glide (2C)
        held = self.s.params.value("voice.cutoff")
        self.assertLess(held, 4000, "the preset glide stopped, the turn moved on from there")
        self.advance(1.0)
        self.assertEqual(self.s.params.value("voice.cutoff"), held)

    def test_faders_pick_up_again_after_a_recall(self):
        key = (LCX, 0, "voice.level")
        pos = round(self.s.params["voice.level"].normalized() * 127)
        self.s.handle(ControlEvent(LCX, "position", "fader", pos, 0))
        self.assertTrue(self.s.takeover.picked.get(key))
        self.s.apply_values({"voice.level": 0.4})
        self.assertFalse(self.s.takeover.picked.get(key))
        self.s.handle(ControlEvent(LCX, "position", "fader", 10, 0))
        self.assertEqual(self.s.params.value("voice.level"), 0.4, "no jump")


class ControlThreadPresetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        config = load_config()
        config["presets"]["user_dir"] = self.tmp.name
        config["presets"]["glide_s"] = 0.05
        config["instruments"]["switch_fade_s"] = 0.05
        self.backend = FakeBackend(ROY_INPUTS, ROY_OUTPUTS)
        self.c = ControlThread(config, engine=FakeEngine(),
                               midi=MidiManager(backend=self.backend, profiles=load_profiles()))
        self.c.start()
        self.assertTrue(wait_for(lambda: len(self.c.snapshot().presets) == 3))

    def tearDown(self):
        self.c.stop()
        self.tmp.cleanup()

    def snap(self):
        return self.c.snapshot()

    def test_recall_change_save_and_manage(self):
        c = self.c
        c.command("preset_recall", "Low drone", "factory")
        self.assertTrue(wait_for(lambda: self.snap().preset == "Low drone"))
        self.assertTrue(wait_for(lambda: self.c.params.value("voice.cutoff") == 500.0))
        self.assertFalse(self.snap().preset_modified)
        c.command("set", "voice.cutoff", 700)
        self.assertTrue(wait_for(lambda: self.snap().preset_modified))
        c.command("preset_save")                                 # factory: refused, explained
        self.assertTrue(wait_for(lambda: any("Factory presets cannot" in m for m in self.snap().messages)))
        c.command("preset_save_new", "")
        self.assertTrue(wait_for(lambda: self.snap().preset == "Test voice 1"))
        self.assertEqual(self.snap().preset_kind, "user")
        self.assertFalse(self.snap().preset_modified)
        self.assertEqual(len(self.snap().presets), 4)
        c.command("preset_rename", "Dark drone")
        self.assertTrue(wait_for(lambda: self.snap().preset == "Dark drone"))
        c.command("preset_duplicate")
        self.assertTrue(wait_for(lambda: self.snap().preset == "Dark drone copy"))
        c.command("preset_delete")
        self.assertTrue(wait_for(lambda: self.snap().preset == "" and len(self.snap().presets) == 4))
        saved = json.loads((Path(self.tmp.name) / TV / "dark-drone.json").read_text())
        self.assertEqual(saved["parameters"]["voice.cutoff"], 700.0)
        self.assertNotIn("master.volume", saved["parameters"])
        c.command("preset_defaults")
        self.assertTrue(wait_for(lambda: self.c.params.value("voice.cutoff") == 1200.0))

    def test_page_buttons_step_through_presets(self):
        """2G (Roy): Launch Control page down / up = next / previous preset, wrapping."""
        import mido
        backend = self.backend
        self.assertTrue(wait_for(lambda: "LCXL3 2 DAW Out" in backend.opened_in))
        port = backend.opened_in["LCXL3 2 DAW Out"]
        names = [p.name for p in self.snap().presets]
        def press(cc):
            port.callback(mido.Message("control_change", channel=0, control=cc, value=127))
            port.callback(mido.Message("control_change", channel=0, control=cc, value=0))
        press(107)                                           # page down: the first
        self.assertTrue(wait_for(lambda: self.snap().preset == names[0]))
        press(107)
        self.assertTrue(wait_for(lambda: self.snap().preset == names[1]))
        press(106)
        press(106)                                           # page up past the first: wraps
        self.assertTrue(wait_for(lambda: self.snap().preset == names[-1]))

    def test_pad_recalls_the_matching_preset(self):
        names = [p.name for p in self.snap().presets]
        self.c._preset_pad(self.c.session, 1)
        self.assertTrue(wait_for(lambda: self.snap().preset == names[1]))
        kinds, current, armed = self.c._preset_slots(self.c.session)
        self.assertEqual((len(kinds), current), (len(names), 1))
        self.c._preset_pad(self.c.session, 60)                   # no preset there: nothing
        self.assertEqual(self.snap().preset, names[1])

    def test_shift_tap_saves_and_guards_overwrite(self):
        c, s = self.c, self.c.session
        n = len(self.snap().presets)
        c._preset_pad(s, 1)                                      # recall a factory preset
        self.assertTrue(wait_for(lambda: self.snap().preset != ""))
        c._preset_pad(s, 1, True)                                # factory: refused
        self.assertEqual(len(self.snap().presets), n)
        c._preset_pad(s, 40, True)                               # dark pad: saved as new
        self.assertTrue(wait_for(lambda: len(self.snap().presets) == n + 1 and self.snap().preset_kind == "user"))
        c._preset_pad(s, n, True)                                # first tap on a user preset: only arms
        self.assertEqual(c._preset_slots(s)[2], n)
        c.command("set", "voice.cutoff", 777)
        self.assertTrue(wait_for(lambda: self.snap().preset_modified))
        c._preset_pad(s, n, True)                                # second tap: replaced
        self.assertTrue(wait_for(lambda: not self.snap().preset_modified))
        self.assertEqual(len(self.snap().presets), n + 1)
        self.assertEqual(c._preset_slots(s)[2], -1)

    def test_a_clipping_input_is_reported(self):
        self.c.engine.input_levels = (1.0, 0.2)
        self.assertTrue(wait_for(lambda: any("peaking at full scale" in m for m in self.snap().messages), 5))

    def test_presets_belong_to_their_instrument(self):
        c = self.c
        c.command("preset_recall", "Soft swell", "factory")
        self.assertTrue(wait_for(lambda: self.snap().preset == "Soft swell"))
        c.command("select_instrument", "sediment")
        self.assertTrue(wait_for(lambda: self.snap().instrument_id == "sediment"))
        self.assertEqual(self.snap().preset, "")
        self.assertEqual({p.name for p in self.snap().presets} & {"Soft swell"}, set(),
                         "only SEDIMENT's own presets")
        c.command("select_instrument", TV)
        self.assertTrue(wait_for(lambda: self.snap().preset == "Soft swell"))
        self.assertAlmostEqual(self.c.params.value("voice.attack"), 1.5)


@unittest.skipUnless(HAVE_QT, "PySide6 is not installed")
class PresetPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        from biome.ui.window import MainWindow
        self.tmp = tempfile.TemporaryDirectory()
        config = load_config()
        config["presets"]["user_dir"] = self.tmp.name
        self.control = ControlThread(config, engine=FakeEngine(),
                                     midi=MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                                                      profiles=load_profiles()))
        self.control.start()
        self.window = MainWindow(self.control)
        self.window.resize(800, 480)
        self.window.show()

    def tearDown(self):
        self.window.close()
        self.control.stop()
        self.tmp.cleanup()

    def until(self, predicate, timeout=3.0):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            self.app.processEvents()
            self.window.refresh()
            if predicate():
                return True
            time.sleep(0.01)
        return False

    def test_tap_to_recall_save_and_two_tap_delete(self):
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        w, page = self.window, self.window.presets
        QTest.mouseClick(w.presets_button, Qt.LeftButton)
        self.assertTrue(self.until(lambda: w.pages.currentWidget() is page and len(page.rows) == 3))
        for row in page.rows.values():
            self.assertGreaterEqual(row.height(), 44)
        QTest.mouseClick(page.rows[("Bright pluck", "factory")], Qt.LeftButton)
        self.assertTrue(self.until(lambda: self.control.snapshot().preset == "Bright pluck"))
        self.assertFalse(page.delete.isEnabled(), "factory presets cannot be deleted")
        page.name_field.setText("My pluck")
        QTest.mouseClick(page.save_new, Qt.LeftButton)
        self.assertTrue(self.until(lambda: ("My pluck", "user") in page.rows
                                   and self.control.snapshot().preset == "My pluck"))
        QTest.mouseClick(page.delete, Qt.LeftButton)
        self.until(lambda: False, 0.2)
        self.assertIn(("My pluck", "user"), page.rows, "one tap does not delete")
        QTest.mouseClick(page.delete, Qt.LeftButton)
        self.assertTrue(self.until(lambda: ("My pluck", "user") not in page.rows))
        QTest.mouseClick(page.back_button, Qt.LeftButton)
        self.assertTrue(self.until(lambda: w.pages.currentWidget() is w.play_page))


if __name__ == "__main__":
    unittest.main()
