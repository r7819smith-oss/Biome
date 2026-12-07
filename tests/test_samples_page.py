"""The Samples page and the audition level (milestone SL-C)."""

import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from biome.core.sample_bank import AUDITION_DB_RANGE, Audition, SampleBank
from biome.core.samples import MemoryBudget
from test_gui import HAVE_QT, wait_for
from test_sample_bank import RecordingEngine, info
from test_samples import aiff, wav

ENABLED = os.environ.get("BIOME_SCSYNTH_TESTS") == "1"


class LevelTests(unittest.TestCase):
    def test_level_is_clamped_and_follows_a_playing_sound(self):
        engine = RecordingEngine()
        engine.sample_set = lambda node, params: engine.calls.append(("set", node, dict(params)))
        bank = SampleBank(MemoryBudget(16))
        bank.attach(engine)
        a = Audition(bank)
        self.assertEqual(a.level_db, -12.0)
        self.assertEqual(a.set_level(+20), AUDITION_DB_RANGE[1])        # at most -6 dB
        self.assertEqual(a.set_level(-90), AUDITION_DB_RANGE[0])
        a.set_level(-6)
        a.play(info(wav(Path(tempfile.mkdtemp()) / "x.wav")))
        engine.done(100)
        bank.poll()
        a.tick()
        on = [c for c in engine.calls if c[0] == "on"][0]
        self.assertAlmostEqual(on[3]["amp"], 10 ** (-6 / 20))
        a.set_level(-18)
        self.assertEqual(engine.calls[-1], ("set", on[4], {"amp": 10 ** (-18 / 20)}))


@unittest.skipUnless(HAVE_QT, "PySide6 not installed")
class SamplesPageTests(unittest.TestCase):
    def setUp(self):
        from PySide6.QtWidgets import QApplication
        from biome.config import load_config
        from biome.core.control import ControlThread
        from biome.hal.controllers import load_profiles
        from biome.hal.midi import MidiManager
        from biome.ui.window import MainWindow
        from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
        from test_session import FakeEngine
        self.app = QApplication.instance() or QApplication([])
        self.tmp = Path(tempfile.mkdtemp())
        root = self.tmp / "BIOME Samples"
        wav(root / "Field recordings" / "rain.wav", 2, 48000, 48000 * 30)      # streamed
        wav(root / "Field recordings" / "bird.wav", 1, 48000, 48000 * 2)
        aiff(root / "Textures" / "hum.aiff", 1, 44100, 44100)
        self.env = mock.patch.dict(os.environ, {"BIOME_SAMPLES": str(root),
                                                "BIOME_SETTINGS": str(self.tmp / "s" / "settings.json")})
        self.env.start()
        config = load_config()
        config["presets"]["user_dir"] = str(self.tmp / "presets")
        config["samples"]["demo_folder"] = str(self.tmp / "no demo")    # just the test's sounds
        self.control = ControlThread(config, engine=FakeEngine(),
                                     midi=MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                                                      profiles=load_profiles()))
        self.control.start()
        self.window = MainWindow(self.control, remember=False)
        self.window.show()
        self.assertTrue(self.until(lambda: self.control.snapshot().samples.count == 3))

    def tearDown(self):
        self.window.close()
        self.control.stop()
        self.env.stop()

    def until(self, predicate, timeout=3.0):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            self.app.processEvents()
            self.window.refresh()
            if predicate():
                return True
            time.sleep(0.01)
        return False

    def test_the_grid_shows_the_sounds(self):
        """SP-A: the first time, the grid fills itself from the library, in order."""
        page = self.window.samples
        self.window.samples_button.clicked.emit()
        self.assertTrue(self.until(lambda: self.window.pages.currentWidget() is page))
        self.assertTrue(self.until(lambda: sum(1 for v in page.grid.slots if v.rel) == 3))
        self.assertEqual([v.name for v in page.grid.slots[:3]], ["bird", "rain", "hum"])
        self.assertEqual(len({v.colour for v in page.grid.slots[:3]}), 3, "each its own colour")
        page.grid.tapped.emit(1)
        self.assertTrue(self.until(lambda: "rain, 0:30" in page.status.text()))
        self.assertIn("Slot 2 (row 1, pad 2)", page.status.text())
        image = page.grid.grab().toImage()
        self.assertFalse(image.isNull())
        page.grid.tapped.emit(10)
        self.assertTrue(self.until(lambda: "Slot 11 (row 2, pad 3) is empty" in page.status.text()))
        self.assertTrue((self.tmp / "s" / "sample-grid.json").exists(), "kept beside the settings")

    def test_voice_buttons_choose_which_voice_a_sound_is_for(self):
        """0.6.0a9 (Roy): on the Samples page a button for each voice shows its sound;
        the lit one is the voice "Use for" chooses for, and tapping another changes it."""
        page = self.window.samples
        self.control.command("select_instrument", "orbital")
        self.window._show_page("samples")
        self.assertTrue(self.until(lambda: list(page.voice_buttons) == ["bell", "pluck", "glass", "low"]))
        self.assertTrue(page.voice_box.isVisible())
        self.assertTrue(page.voice_buttons["bell"].checked)
        self.assertIn("Bell: Pulse", page.voice_buttons["bell"].text)
        page.voice_buttons["glass"].clicked.emit()
        self.assertTrue(self.until(lambda: self.control.snapshot().sample_focus == "glass"))
        self.assertTrue(self.until(lambda: page.voice_buttons["glass"].checked))
        self.assertFalse(page.voice_buttons["bell"].checked)
        page.grid.tapped.emit(0)
        self.assertTrue(self.until(lambda: page.use_button.text == "Use for Glass"))
        page.use_button.clicked.emit()
        self.assertTrue(self.until(lambda: "Glass: bird" in page.voice_buttons["glass"].text))

    def test_tap_plays(self):
        page = self.window.samples
        self.window._show_page("samples")
        self.assertTrue(self.until(lambda: page.slot_of("Field recordings/bird.wav") == 0))
        sent = []
        real = self.control.command
        self.control.command = lambda *a: (sent.append(a), real(*a))
        page.grid.tapped.emit(0)
        self.assertIn(("sample_slot", 0), sent)
        # No audio server in this test: the sound cannot play, and BIOME says why.
        self.assertTrue(self.until(lambda: any("Cannot play" in m for m in
                                               self.control.snapshot().messages)))

    def test_level_slider_sets_and_saves_the_level(self):
        from biome.ui.samples import level_db, level_position
        page = self.window.samples
        self.window._show_page("samples")
        self.assertEqual(level_db(1.0), AUDITION_DB_RANGE[1])
        self.assertAlmostEqual(level_position(-12.0), 0.75)
        page.level.moved.emit("audition.level", 1.0)
        self.assertTrue(self.until(lambda: self.control.snapshot().audition_db == -6.0))
        self.assertEqual(page.level.text, "-6 dB")
        self.control.command("audition_level", -9.0, True)                # drag ended
        settings = self.tmp / "s" / "settings.json"
        self.assertTrue(self.until(lambda: settings.exists() and '"audition_db": -9.0' in
                                   settings.read_text()))

    def test_record_and_import_buttons(self):
        page = self.window.samples
        self.window._show_page("samples")
        sent = []
        real = self.control.command
        self.control.command = lambda *a: (sent.append(a), real(*a))
        page.record.clicked.emit()
        self.assertEqual(sent[-1], ("record",))
        # The test engine cannot record, and BIOME says why.
        self.assertTrue(self.until(lambda: any("Cannot record" in m for m in
                                               self.control.snapshot().messages)))
        snap = self.control.snapshot()
        page.show_snapshot(type(snap)(**{**snap.__dict__,
                                         "recording": (True, 75.0, "Recording x.wav")}))
        self.assertTrue(page.record.checked)
        self.assertEqual(page.record.on_text, "Stop 1:15")
        self.assertIn("Recording line in: Recording x.wav (1:15)", page.status.text())
        src = wav(self.tmp / "Desktop" / "drum.wav", 1, 48000, 4800)
        with mock.patch("biome.ui.samples.QFileDialog.getOpenFileNames",
                        return_value=([str(src)], "")):
            page.import_button.clicked.emit()
        self.assertEqual(sent[-1], ("samples_import", [str(src)]))
        self.assertTrue(self.until(lambda: any(v.rel == "Imported/drum.wav" for v in page._sounds)))

    def test_dropping_files_on_the_window_imports_them(self):
        from PySide6.QtCore import QMimeData, QPointF, Qt, QUrl
        from PySide6.QtGui import QDropEvent
        src = wav(self.tmp / "Desktop" / "bell.wav", 1, 48000, 4800)
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(str(src))])
        drop = QDropEvent(QPointF(10, 10), Qt.CopyAction, mime, Qt.LeftButton, Qt.NoModifier)
        self.window.dropEvent(drop)
        self.assertTrue(drop.isAccepted())
        self.assertIs(self.window.pages.currentWidget(), self.window.samples)
        self.assertTrue(self.until(lambda: self.control.snapshot().samples.count == 4))
        self.assertTrue((self.tmp / "BIOME Samples" / "Imported" / "bell.wav").exists())

    def test_empty_library_says_where_to_put_sounds(self):
        from biome.core.samples import FolderStatus, SamplesView
        from biome.ui.samples import SamplesPage
        page = SamplesPage(self.control)
        snap = self.control.snapshot()
        empty = SamplesView("ready", folders=(FolderStatus(str(Path.home() / "Music" / "BIOME Samples"),
                                                           "user", True),))
        page.show_snapshot(type(snap)(**{**snap.__dict__, "samples": empty}))
        self.assertIn("Put WAV or AIFF files in ~/Music/BIOME Samples", page.empty.text())


@unittest.skipUnless(ENABLED, "set BIOME_SCSYNTH_TESTS=1 to run against a real scsynth")
class RealLevelTests(unittest.TestCase):
    """Makes quiet sound."""

    def test_louder_level_is_louder_and_still_limited(self):
        import random
        import struct
        from biome.config import find_scsynth, load_config
        from biome.engine.engine import AudioEngine
        from biome.engine.server import ScsynthServer
        config = load_config()
        engine = AudioEngine(ScsynthServer(find_scsynth(config), config), config)
        engine.start()
        try:
            engine.set_master_db(-12)
            path = Path(tempfile.mkdtemp()) / "tone.wav"
            frames = 48000 * 3
            r = random.Random(2)
            p = wav(path, 1, 48000, frames)
            data = b"".join(struct.pack("<h", int(r.uniform(-20000, 20000))) for _ in range(frames))
            raw = bytearray(p.read_bytes())
            raw[-len(data):] = data
            p.write_bytes(bytes(raw))
            bank = SampleBank(MemoryBudget(16))
            bank.attach(engine)
            a = Audition(bank)
            a.set_level(-30)
            a.play(info(path))
            end = time.monotonic() + 3
            while a.state != "playing" and time.monotonic() < end:
                bank.poll()
                a.tick()
                time.sleep(0.01)
            time.sleep(0.6)
            quiet = max(engine.output_levels)
            a.set_level(-6)
            time.sleep(0.6)
            loud = max(engine.output_levels)
            self.assertGreater(loud, quiet * 5)         # 24 dB apart is about 16 times
            ceiling = 10 ** (config["audio"]["limiter_ceiling_db"] / 20)
            self.assertLessEqual(loud, ceiling + 1e-3)
            a.stop()
        finally:
            engine.stop(fade_s=0.1)
