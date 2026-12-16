"""Milestone 1D: input gain and dry monitoring, the performance screen (picture and
controls), the System page and diagnostics. Fake engine and hardware."""

import os
import tempfile
import time
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from biome import __version__
from biome.config import load_config
from biome.core.control import ControlThread
from biome.core.parameters import build_parameters
from biome.core.session import PlaySession, load_mapping
from biome.engine.engine import AudioEngine
from biome.hal.controllers import load_profiles
from biome.hal.events import ControlEvent
from biome.hal.midi import MidiManager
from biome.instruments.test_voice import TestVoice
from test_gui import HAVE_QT, wait_for
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_session import FakeEngine
from test_stability import ServerEngine


class InputTests(unittest.TestCase):
    def setUp(self):
        midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        self.engine = FakeEngine()
        self.s = PlaySession(self.engine, midi, build_parameters(TestVoice, -18.0), load_mapping(),
                             TestVoice)

    def test_input_parameters_reach_the_engine(self):
        self.s.set_from_screen("input.gain", 6)
        self.assertEqual(self.engine.input, (6, -60))
        self.s.set_from_screen("input.dry", -12)
        self.assertEqual(self.engine.input, (6, -12))

    def test_dry_monitoring_starts_off_and_says_so(self):
        p = self.s.params["input.dry"]
        self.assertTrue(p.is_off)
        self.assertEqual(p.display(), "Dry monitoring off")
        self.assertEqual(self.s.params.value("input.gain"), 0.0)

    def test_input_settings_are_not_part_of_presets(self):
        self.s.set_from_screen("input.gain", 10)
        self.assertNotIn("input.gain", self.s.instrument_values())
        self.s.apply_values({"input.gain": -20, "input.dry": 0})
        self.assertEqual(self.s.params.value("input.gain"), 10)
        self.assertTrue(self.s.params["input.dry"].is_off)

    def test_engine_clamps_and_sends(self):
        class Client:
            def __init__(self):
                self.sent = []

            def send(self, *args):
                self.sent.append(args)

        engine = AudioEngine.__new__(AudioEngine)
        engine.client, engine.meter_node = Client(), 1001
        engine.set_input(99, 5)
        self.assertEqual((engine.input_gain_db, engine.dry_db), (24.0, 0.0))
        _, node, _, gain, _, dry = engine.client.sent[-1]
        self.assertEqual(node, 1001)
        self.assertAlmostEqual(gain, 10 ** (24 / 20))
        self.assertEqual(dry, 1.0)
        engine.set_input(0, -60)
        self.assertEqual(engine.client.sent[-1][-1], 0.0, "minimum dry level is silence")

    def test_input_settings_survive_an_audio_restart(self):
        engines = []

        class InputEngine(ServerEngine):
            def set_input(self, gain_db, dry_db):
                self.input = (gain_db, dry_db)

        def factory():
            engines.append(InputEngine())
            return engines[-1]

        c = ControlThread(load_config(), engine_factory=factory,
                          midi=MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                                           profiles=load_profiles()))
        c.RESTART_DELAY_S = 0.05
        c.start()
        try:
            self.assertTrue(wait_for(lambda: c.snapshot().audio == "running"))
            c.command("set", "input.gain", 9)
            c.command("set", "input.dry", -20)
            self.assertTrue(wait_for(lambda: getattr(engines[0], "input", None) == (9, -20)))
            engines[0].server.running = False
            self.assertTrue(wait_for(lambda: len(engines) == 2 and c.snapshot().audio == "running"))
            self.assertEqual(engines[1].input, (9, -20))
        finally:
            c.stop()

    def test_snapshot_carries_diagnostics(self):
        engine = FakeEngine()
        engine.synth_count = 7
        c = ControlThread(load_config(), engine=engine,
                          midi=MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                                           profiles=load_profiles()))
        c.start()
        try:
            self.assertTrue(wait_for(lambda: c.snapshot().synths == 7))
            self.assertGreater(c.snapshot().memory_mb, 1)
        finally:
            c.stop()


@unittest.skipUnless(HAVE_QT, "PySide6 is not installed")
class PerformanceScreenTests(unittest.TestCase):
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

    def test_picture_takes_most_of_the_screen_and_shows_held_pads(self):
        w = self.window
        self.until(lambda: False, 0.2)
        self.assertIs(w.view.currentWidget(), w.picture)
        share = w.picture.width() * w.picture.height() / (w.width() * w.height())
        self.assertGreater(share, 0.45, f"picture area {share:.0%}")
        self.control.session.handle(ControlEvent("Launchpad Pro MK3", "press", "pad", 100, 2, 3))
        self.assertTrue(self.until(lambda: (2, 3) in {(x, y) for x, y, _ in w.picture.visual.get("held", ())}))

    def test_controls_button_swaps_picture_and_bars(self):
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        w = self.window
        QTest.mouseClick(w.controls_button, Qt.LeftButton)
        self.assertIs(w.view.currentWidget(), w.controls_page)
        self.assertEqual(w.controls_button.text, "Picture")
        QTest.mouseClick(w.controls_button, Qt.LeftButton)
        self.assertIs(w.view.currentWidget(), w.picture)
        for b in (w.controls_button, w.system_button):
            self.assertGreaterEqual(b.height(), 35)

    def test_system_page_input_picture_off_and_diagnostics(self):
        from PySide6.QtCore import QPoint, Qt
        from PySide6.QtTest import QTest
        w, page = self.window, self.window.system
        QTest.mouseClick(w.system_button, Qt.LeftButton)
        self.assertTrue(self.until(lambda: w.pages.currentWidget() is page))
        self.assertTrue(self.until(lambda: f"BIOME {__version__}" in page.info.text()))
        self.assertIn("Controllers:", page.info.text())
        slider = page.sliders["input.gain"]
        y = slider.height() // 2
        QTest.mousePress(slider, Qt.LeftButton, Qt.NoModifier, QPoint(10, y))
        QTest.mouseMove(slider, QPoint(10 + slider.width() // 4, y))
        QTest.mouseRelease(slider, Qt.LeftButton, Qt.NoModifier, QPoint(10 + slider.width() // 4, y))
        self.assertTrue(wait_for(lambda: self.control.params.value("input.gain") > 5, 2))
        QTest.mouseClick(page.screen, Qt.LeftButton)                # picture, 15 a second
        self.assertEqual(w.timer.interval(), 66)
        QTest.mouseClick(page.screen, Qt.LeftButton)                # bars only
        self.assertFalse(w.picture_enabled)
        QTest.mouseClick(page.back_button, Qt.LeftButton)
        self.assertTrue(self.until(lambda: w.pages.currentWidget() is w.play_page))
        self.assertIs(w.view.currentWidget(), w.controls_page, "bars always shown")
        self.assertFalse(w.controls_button.isVisibleTo(w))
        self.assertNotIn("input.gain", w.sliders, "input bars are only on the System page")
        QTest.mouseClick(w.system_button, Qt.LeftButton)
        QTest.mouseClick(page.screen, Qt.LeftButton)                # back to picture, 30 a second
        self.assertEqual(w.timer.interval(), 33)
        self.assertTrue(w.picture_enabled)

    def test_the_system_page_hides_advanced_settings_until_asked(self):
        """0.10.1a13: Everyday and Advanced."""
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        w, page = self.window, self.window.system
        QTest.mouseClick(w.system_button, Qt.LeftButton)
        self.assertTrue(self.until(lambda: w.pages.currentWidget() is page))
        self.assertFalse(page.input_mode.isVisibleTo(page), "line in mode: advanced")
        self.assertTrue(page.reopen.isVisibleTo(page), "reopen audio stays everyday")
        QTest.mouseClick(page.advanced, Qt.LeftButton)
        self.assertTrue(page.input_mode.isVisibleTo(page))
        QTest.mouseClick(page.advanced, Qt.LeftButton)
        self.assertFalse(page.input_mode.isVisibleTo(page))

    def test_the_system_page_has_a_prominent_reopen_audio_button(self):
        """0.10.1a17 (Roy found no panic button on the System page): first, full width, same action as the hold."""
        from unittest import mock
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        w, page = self.window, self.window.system
        QTest.mouseClick(w.system_button, Qt.LeftButton)
        self.assertTrue(self.until(lambda: w.pages.currentWidget() is page))
        self.assertIn("Reopen audio", page.reopen.text)
        self.assertLess(page.reopen.geometry().y(), page.output.geometry().y(), "above the sound devices")
        with mock.patch.object(page.control, "command") as command:
            QTest.mouseClick(page.reopen, Qt.LeftButton)
        command.assert_called_with("panic_audio")

    def test_the_audio_buffer_button_is_under_advanced_and_asks_for_the_next_size(self):
        """0.10.1a18."""
        from unittest import mock
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        w, page = self.window, self.window.system
        QTest.mouseClick(w.system_button, Qt.LeftButton)
        self.assertTrue(self.until(lambda: w.pages.currentWidget() is page))
        self.assertFalse(page.buffer.isVisibleTo(page))
        QTest.mouseClick(page.advanced, Qt.LeftButton)
        self.assertTrue(page.buffer.isVisibleTo(page))
        self.assertIn("256", page.buffer.text)
        with mock.patch.object(page.control, "command") as command:
            QTest.mouseClick(page.buffer, Qt.LeftButton)
        command.assert_called_with("audio_buffer", 512)

    def test_screen_choices_are_remembered_in_the_settings(self):
        import json
        from unittest import mock
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        from biome.ui.window import MainWindow
        settings = os.path.join(self.tmp.name, "settings.json")
        with mock.patch.dict(os.environ, {"BIOME_SETTINGS": settings}):
            w = MainWindow(self.control, remember=True)
            QTest.mouseClick(w.system.screen, Qt.LeftButton)       # picture, 15 a second
            QTest.mouseClick(w.system.screen, Qt.LeftButton)       # bars only
            self.assertTrue(wait_for(lambda: os.path.exists(settings) and
                                     json.load(open(settings)).get("ui", {}).get("max_fps") == 15))
            self.assertEqual(json.load(open(settings))["ui"]["show_picture"], False)
            w.close()
        w2 = MainWindow(self.control, max_fps=15, show_picture=False)
        self.assertIs(w2.view.currentWidget(), w2.controls_page)
        self.assertIn("bars only", w2.system.screen.text)
        w2.close()


if __name__ == "__main__":
    unittest.main()
