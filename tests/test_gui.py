"""Milestone 0E: control thread and window, headless (Qt's offscreen platform).

The window is tested with simulated mouse input; real touch input needs Roy's
touchscreen test later. No sound or hardware is used here.
"""

import os
import time
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from biome.config import load_config
from biome.core import control as control_module
from biome.core.control import ControlThread
from biome.hal.controllers import load_profiles
from biome.hal.midi import MidiManager
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_session import FakeEngine

try:
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    HAVE_QT = True
except ImportError:
    HAVE_QT = False


def wait_for(predicate, timeout=3.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.01)
    return False


class ControlThreadTests(unittest.TestCase):
    def setUp(self):
        self.backend = FakeBackend(ROY_INPUTS, ROY_OUTPUTS)
        self.engine = FakeEngine()
        self.control = ControlThread(load_config(), engine=self.engine,
                                     midi=MidiManager(backend=self.backend, profiles=load_profiles()))
        self.control.start()
        self.assertTrue(wait_for(lambda: self.control.snapshot().audio == "running"))

    def tearDown(self):
        self.control.stop()

    def view(self, pid):
        return next(v for v in self.control.snapshot().params if v.id == pid)

    def test_snapshot_shows_controllers_and_parameters(self):
        self.assertTrue(wait_for(lambda: len(self.control.snapshot().controllers) == 2))
        self.assertEqual(self.view("master.volume").text, "-18 dB")

    def test_screen_changes_reach_the_session_and_come_back(self):
        self.control.command("screen_note", True)
        self.assertTrue(wait_for(lambda: self.control.snapshot().voices == 1))
        self.control.command("set_position", "voice.cutoff", 1.0)
        self.assertTrue(wait_for(lambda: self.view("voice.cutoff").text == "12000 Hz"))
        self.assertIn({"cutoff": 12000.0}, [c[2] for c in self.engine.of("set")])
        self.control.command("screen_note", False)
        self.assertTrue(wait_for(lambda: self.control.snapshot().voices == 0))

    def test_mute_from_the_screen(self):
        self.control.command("mute", True)
        self.assertTrue(wait_for(lambda: self.control.snapshot().muted))
        self.control.command("toggle_mute")
        self.assertTrue(wait_for(lambda: not self.control.snapshot().muted))

    def test_master_recording_from_the_screen_is_separate_from_line_in(self):
        """GIG-A: the REC button records BIOME's output; line in's recorder stays idle."""
        import tempfile
        self.control.stop()
        folder = tempfile.mkdtemp()
        config = load_config()
        config["recordings"] = {"folder": folder}
        engine = FakeEngine()
        taken = []
        engine.record_start = lambda buf, path, sample_format="int24", source="input": \
            taken.append((buf, path, source)) or 7001
        engine.record_stop = lambda node, buf: taken.append(("stop", node, buf))
        self.control = ControlThread(config, engine=engine,
                                     midi=MidiManager(backend=self.backend, profiles=load_profiles()))
        self.control.start()
        self.assertTrue(wait_for(lambda: self.control.snapshot().audio == "running"))
        self.control.command("master_record")
        self.assertTrue(wait_for(lambda: self.control.snapshot().master_rec[0]))
        self.assertFalse(self.control.snapshot().recording[0])
        buf, path, source = taken[0]
        self.assertEqual((buf, source), (96, "master"))
        self.assertEqual(os.path.dirname(path), folder)
        self.control.command("master_record")
        self.assertTrue(wait_for(lambda: not self.control.snapshot().master_rec[0]))
        self.assertEqual(taken[1], ("stop", 7001, 96))

    def test_scenes_from_the_screen(self):
        """GIG-B: save, rename, recall and clear through the control thread."""
        import tempfile
        self.control.stop()
        os.environ["BIOME_SETTINGS"] = os.path.join(tempfile.mkdtemp(), "settings.json")
        try:
            self.control = ControlThread(load_config(), engine=FakeEngine(),
                                         midi=MidiManager(backend=self.backend, profiles=load_profiles()))
        finally:
            del os.environ["BIOME_SETTINGS"]
        self.control.start()
        self.assertTrue(wait_for(lambda: self.control.snapshot().audio == "running"))
        self.assertEqual(len(self.control.snapshot().scenes), 8)
        self.assertTrue(all(not s.name for s in self.control.snapshot().scenes))
        self.control.command("scene_save", 1, "Opening")
        self.assertTrue(wait_for(lambda: self.control.snapshot().scenes[1].name == "Opening"))
        snap = self.control.snapshot()
        self.assertEqual(snap.scene_now, 1)
        self.assertEqual(snap.scenes[1].front, "Test voice")
        self.control.command("scene_rename", 1, "Intro")
        self.assertTrue(wait_for(lambda: self.control.snapshot().scenes[1].name == "Intro"))
        self.control.command("scene_save", 1)                    # saved: needs a second save
        self.assertTrue(wait_for(lambda: "save again to replace" in " ".join(self.control.snapshot().messages)))
        self.control.command("scene_recall", 1)
        self.control.command("scene_recall", 4)                  # empty
        self.assertTrue(wait_for(lambda: "Scene 5 is empty" in " ".join(self.control.snapshot().messages)))
        self.assertFalse(self.control.snapshot().scene_keep_alive)
        self.control.command("scene_keep_alive", True)           # the System-page switch
        self.assertTrue(wait_for(lambda: self.control.snapshot().scene_keep_alive))
        self.assertTrue(self.control.snapshot().scenes[1].alive)
        self.control.command("scene_save_now", 1)                # saving again: the switch is global
        self.assertTrue(wait_for(lambda: "Saved scene 2" in " ".join(self.control.snapshot().messages)))
        self.assertTrue(self.control.snapshot().scene_keep_alive)
        self.control.command("scene_keep_alive", False)
        self.assertTrue(wait_for(lambda: not self.control.snapshot().scene_keep_alive))
        self.control.command("scene_clear", 1)
        self.assertTrue(wait_for(lambda: not self.control.snapshot().scenes[1].name))
        self.assertEqual(self.control.snapshot().scene_now, -1)

    def test_a_recall_during_a_fade_is_held_and_applied_when_it_ends(self):
        """0.10.1a15 (Roy): a scene recall that comes in before the last fade has ended waits."""
        import tempfile
        self.control.stop()
        os.environ["BIOME_SETTINGS"] = os.path.join(tempfile.mkdtemp(), "settings.json")
        try:
            self.control = ControlThread(load_config(), engine=FakeEngine(),
                                         midi=MidiManager(backend=self.backend, profiles=load_profiles()))
        finally:
            del os.environ["BIOME_SETTINGS"]
        self.control.start()
        self.assertTrue(wait_for(lambda: self.control.snapshot().audio == "running"))
        self.control.command("scene_save", 0, "One")
        self.control.command("scene_save", 1, "Two")
        self.assertTrue(wait_for(lambda: self.control.snapshot().scenes[1].name == "Two"))
        from unittest import mock
        from biome.core.scenes import ScenePlayer
        busy = mock.PropertyMock(return_value=True)              # a recall is still changing things
        patch = mock.patch.object(ScenePlayer, "busy", busy)
        patch.start()
        self.addCleanup(patch.stop)
        self.control.command("scene_recall", 0)
        self.assertTrue(wait_for(lambda: "Scene change in progress: scene 1 follows" in
                                 " ".join(self.control.snapshot().messages)))
        self.control.command("scene_recall", 1)                  # the latest request replaces the held one
        self.assertTrue(wait_for(lambda: "scene 2 follows instead" in " ".join(self.control.snapshot().messages)))
        self.assertNotIn("Scene 1:", " ".join(self.control.snapshot().messages), "nothing was applied yet")
        busy.return_value = False                                # the fade is over
        self.assertTrue(wait_for(lambda: "Scene 2:" in " ".join(self.control.snapshot().messages)))
        self.assertNotIn("Scene 1:", " ".join(self.control.snapshot().messages))

    def test_malformed_requests_are_ignored(self):
        self.control.command("set", "no.such.parameter", 1)
        self.control.command("set_position")
        self.control.command("unknown")
        self.control.command("mute", True)
        self.assertTrue(wait_for(lambda: self.control.snapshot().muted))
        self.assertTrue(self.control.alive)

    def test_stop_releases_voices_and_restores_controllers(self):
        self.control.command("screen_note", True)
        self.assertTrue(wait_for(lambda: self.control.snapshot().voices == 1))
        self.control.stop()
        self.assertFalse(self.control.alive)
        self.assertEqual(len(self.engine.of("off")), 1)
        lcx = self.backend.opened_out["LCXL3 2 DAW In"].sent[-1]
        self.assertEqual(lcx.bytes(), [0x9F, 0x0C, 0x00], "Launch Control left DAW mode")
        self.assertEqual(self.control.snapshot().audio, "stopped")


class AudioMissingTests(unittest.TestCase):
    def test_controllers_and_window_work_without_audio(self):
        original = control_module.find_scsynth
        control_module.find_scsynth = lambda config: None
        try:
            c = ControlThread(load_config(), midi=MidiManager(
                backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles()))
            c.start()
            self.assertTrue(wait_for(lambda: c.snapshot().audio == "failed"))
            self.assertIn("SuperCollider", c.snapshot().audio_detail)
            c.command("screen_note", True)
            self.assertTrue(wait_for(lambda: c.snapshot().voices == 1))
            self.assertTrue(c.alive)
            c.stop()
        finally:
            control_module.find_scsynth = original


@unittest.skipUnless(HAVE_QT, "PySide6 is not installed")
class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        from biome.ui.window import MainWindow
        self.engine = FakeEngine()
        self.control = ControlThread(load_config(), engine=self.engine,
                                     midi=MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                                                      profiles=load_profiles()))
        self.control.start()
        self.window = MainWindow(self.control)
        self.window.resize(800, 480)
        self.window.show()
        self.pump()

    def tearDown(self):
        self.window.close()
        self.control.stop()

    def pump(self, seconds=0.15):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.01)
        self.window.refresh()

    def test_touch_targets_are_finger_sized_on_a_7_inch_screen(self):
        for widget in list(self.window.sliders.values()) + [self.window.mute, self.window.note,
                                                            self.window.all_off]:
            self.assertGreaterEqual(widget.height(), 44, widget)

    def test_scaling_follows_the_window_size(self):
        small = self.window.sliders["voice.cutoff"].height()
        self.window.resize(1600, 960)
        self.pump()
        self.assertGreaterEqual(self.window.sliders["voice.cutoff"].height(), small * 1.9)

    def test_dragging_a_bar_changes_the_parameter_without_jumping(self):
        slider = self.window.sliders["voice.cutoff"]
        start = slider.position
        y = slider.height() // 2
        QTest.mousePress(slider, Qt.LeftButton, Qt.NoModifier, QPoint(slider.width() - 5, y))
        self.pump(0.05)
        self.assertAlmostEqual(slider.position, start, msg="pressing alone does not jump")
        QTest.mouseMove(slider, QPoint(slider.width() - 5 - slider.width() // 4, y))
        QTest.mouseRelease(slider, Qt.LeftButton, Qt.NoModifier,
                           QPoint(slider.width() - 5 - slider.width() // 4, y))
        self.assertTrue(wait_for(lambda: self.control.params.value("voice.cutoff") < 1200, 2))

    def test_mute_button_and_status(self):
        QTest.mouseClick(self.window.mute, Qt.LeftButton)
        self.assertTrue(wait_for(lambda: self.control.snapshot().muted))
        self.pump()
        self.assertTrue(self.window.mute.checked)
        self.assertEqual(self.window.audio_light.text, "Audio")
        self.assertIn("Launchpad Pro MK3", self.window.midi_lights)
        self.assertEqual(self.window.midi_lights["Launchpad Pro MK3"].text,
                         "Launchpad" if self.window.width() >= 1000 else "LP")   # 0.10.1: tiny names on small windows

    def test_hold_to_play_button(self):
        QTest.mousePress(self.window.note, Qt.LeftButton)
        self.assertTrue(wait_for(lambda: self.control.snapshot().voices == 1))
        QTest.mouseRelease(self.window.note, Qt.LeftButton)
        self.assertTrue(wait_for(lambda: self.control.snapshot().voices == 0))

    def test_controller_changes_show_on_screen(self):
        from biome.hal.events import ControlEvent
        self.control.session.handle(ControlEvent("Launch Control XL 3", "turn", "encoder", 20, 0, 0))
        self.pump(0.1)
        self.assertNotEqual(self.window.sliders["voice.cutoff"].text, "1200 Hz")


@unittest.skipUnless(HAVE_QT, "PySide6 not installed")
class TopBarFitTests(unittest.TestCase):
    """0.7.0a2: the top bar (title, lights, REC, MUTE) must fit its window, or the status
    lights are drawn over each other (Roy's mini, 2026-12-10)."""

    def test_the_top_bar_fits_at_the_mini_and_the_small_screen(self):
        app = QApplication.instance() or QApplication([])
        from test_bed import LaneFake
        control = ControlThread(load_config(), engine=LaneFake(),
                                midi=MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                                                 profiles=load_profiles()))
        control.start()
        try:
            from biome.ui.window import MainWindow
            self.assertTrue(wait_for(lambda: control.snapshot().audio == "running"))
            control.command("select_instrument", "orbital", True)      # a background: the longest label
            self.assertTrue(wait_for(lambda: control.snapshot().bed != ""))
            window = MainWindow(control)
            # With a background instrument (the longest label) at the mini's window size and
            # at the small 800x480 screen (0.10.1: the controller lights shorten there).
            for width, height in ((1340, 735), (800, 480)):
                window.resize(width, height)
                window.show()
                end = time.time() + 0.8
                while time.time() < end:
                    app.processEvents()
                    time.sleep(0.02)
                need = window.top.minimumSize().width()
                have = window.outer.contentsRect().width()
                self.assertLessEqual(need, have, f"{width}x{height}: top bar needs {need}, has {have}")
        finally:
            control.stop()


if __name__ == "__main__":
    unittest.main()
