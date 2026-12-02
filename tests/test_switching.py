"""Milestone 1B: placeholder instruments, switching between instruments (spec §5.8), the
Launchpad instrument selector and the home screen. Fake hardware and engine."""

import os
import time
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from biome.config import load_config
from biome.core.control import ControlThread
from biome.core.parameters import build_parameters
from biome.core.session import PlaySession, load_mapping
from biome.hal.controllers import load_profiles
from biome.hal.events import ControlEvent
from biome.hal.midi import MidiManager
from biome.instruments import INSTRUMENTS
from biome.instruments.placeholders import PLACEHOLDERS, Placeholder
from biome.instruments.test_voice import TestVoice
from test_gui import HAVE_QT, wait_for
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_session import FakeEngine

LPP = "Launchpad Pro MK3"
LCX = "Launch Control XL 3"
LPP_PORT = "Launchpad Pro MK3 LPProMK3 MIDI"
LCX_OUT = "LCXL3 2 DAW In"


def ev(device, kind, control, value=0, x=None, y=None):
    return ControlEvent(device, kind, control, value, x, y)


class SwitchingTests(unittest.TestCase):
    def setUp(self):
        self.now = 100.0
        self.backend = FakeBackend(ROY_INPUTS, ROY_OUTPUTS)
        self.midi = MidiManager(backend=self.backend, profiles=load_profiles())
        self.midi.poll(force=True)
        self.engine = FakeEngine()
        self.log = []
        self.s = PlaySession(self.engine, self.midi, build_parameters(TestVoice, -18.0),
                             load_mapping("test_voice"), TestVoice, log=self.log.append,
                             clock=lambda: self.now, choices=list(INSTRUMENTS.values()),
                             switch_fade_s=1.0)
        for e in self.midi.drain():
            self.s.handle(e)

    def advance(self, seconds):
        self.now += seconds
        self.s.tick()

    def press(self, x, y, velocity=100):
        self.s.handle(ev(LPP, "press", "pad", velocity, x, y))

    def pad_leds(self, device=LPP):
        driver = self.midi.driver(device)
        leds = self.s.desired_leds(device)
        return {(x, y): leds[driver.led_index("pad", x, y)] for y in range(8) for x in range(8)}

    def test_six_instruments_in_spec_order(self):
        self.assertEqual([c.name for c in INSTRUMENTS.values()],
                         ["Test voice", "MYCELIUM", "SEDIMENT", "ORBITAL", "PRISM", "RESONANCE"])
        self.assertTrue(all(issubclass(c, Placeholder) and not c.available for c in PLACEHOLDERS))

    def test_switch_fades_out_then_starts_the_next_instrument(self):
        self.s.set_from_screen("voice.release", 8.0)        # long tails
        self.press(0, 7)
        self.press(1, 7)
        old = self.s.instrument
        self.assertTrue(self.s.select("mycelium"))
        self.assertTrue(self.s.switching)
        self.assertEqual(len(self.engine.of("off")), 2, "held notes released at once")
        ons = len(self.engine.of("on"))
        self.press(3, 3)
        self.s.touch("note", True)
        self.assertEqual(len(self.engine.of("on")), ons, "nothing new starts during the fade")
        self.assertEqual(set(self.pad_leds().values()), {(0, 0, 0)}, "pads dark while switching")
        self.advance(0.5)
        self.assertIs(self.s.instrument, old)
        self.advance(0.6)
        self.assertFalse(self.s.switching)
        self.assertEqual(self.s.instrument.id, "mycelium")
        self.assertEqual(len(self.engine.of("kill")), 2, "long release tails ended after the fade")
        self.assertEqual(self.s.params.ids(), ["master.volume", "input.gain", "input.dry"])
        self.assertEqual(len(set(self.pad_leds().values())), 1, "placeholder shows one dim colour")
        self.assertNotEqual(set(self.pad_leds().values()), {(0, 0, 0)})

    def test_parameters_are_kept_and_master_volume_is_shared(self):
        self.s.set_from_screen("voice.cutoff", 3000)
        self.s.select("orbital")
        self.advance(1.1)
        self.s.set_from_screen("master.volume", -30)
        self.assertEqual(self.engine.master_db, -30)
        self.s.select("test_voice")
        self.advance(1.1)
        self.assertEqual(self.s.instrument.id, "test_voice")
        self.assertAlmostEqual(self.s.params.value("voice.cutoff"), 3000)
        self.assertEqual(self.s.params.value("master.volume"), -30)
        self.press(0, 7)
        self.assertAlmostEqual(self.engine.of("on")[-1][2]["cutoff"], 3000)

    def test_a_later_choice_during_the_fade_wins(self):
        self.s.select("mycelium")
        self.advance(0.3)
        self.s.select("sediment")
        self.advance(0.8)
        self.assertEqual(self.s.instrument.id, "sediment")
        self.s.select("prism")
        self.advance(0.3)
        self.s.select("sediment")                   # change of mind: back to the leaving one
        self.advance(0.8)
        self.assertEqual(self.s.instrument.id, "sediment")

    def test_choosing_the_current_or_an_unknown_instrument(self):
        old = self.s.instrument
        self.assertTrue(self.s.select("test_voice"))
        self.assertFalse(self.s.switching)
        self.assertIs(self.s.instrument, old)
        self.assertFalse(self.s.select("nonexistent"))

    def test_unreadable_mapping_keeps_the_current_instrument(self):
        def broken(iid):
            raise ValueError("damaged file")
        self.s._mapping_loader = broken
        self.press(0, 7)
        self.assertFalse(self.s.select("mycelium"))
        self.assertFalse(self.s.switching)
        self.assertEqual(self.s.instrument.sounding, 1, "still playing")
        self.assertTrue(any("Cannot switch" in line for line in self.log))

    def test_launchpad_selector(self):
        self.press(0, 7)                                 # held before the selector opens
        self.s.handle(ev(LPP, "press", "top_1", 127))
        self.assertTrue(self.s.selector_open)
        leds = self.pad_leds()
        row = [leds[(x, 0)] for x in range(8)]
        self.assertEqual(row[0], (47, 79, 75), "current instrument brightest, own colour")
        self.assertNotEqual(row[1], (0, 0, 0))
        self.assertEqual(row[6:], [(0, 0, 0)] * 2)
        self.assertEqual(leds[(0, 7)], (0, 0, 0), "other rows dark")
        driver = self.midi.driver(LPP)
        self.assertEqual(self.s.desired_leds(LPP)[driver.led_index("top_1")], (100, 110, 100))
        self.press(4, 4)                                 # not the selector row: nothing
        self.assertEqual(len(self.engine.of("on")), 1)
        self.s.handle(ev(LPP, "release", "pad", 0, 0, 7))
        self.assertEqual(len(self.engine.of("off")), 1, "a held pad still releases")
        self.press(2, 0)                                 # SEDIMENT
        self.assertFalse(self.s.selector_open)
        self.assertTrue(self.s.switching)
        self.advance(1.1)
        self.assertEqual(self.s.instrument.id, "sediment")

    def test_selector_button_again_closes_without_switching(self):
        self.s.handle(ev(LPP, "press", "top_1", 127))
        self.s.handle(ev(LPP, "press", "top_1", 127))
        self.assertFalse(self.s.selector_open)
        self.assertFalse(self.s.switching)
        self.press(0, 7)
        self.assertEqual(len(self.engine.of("on")), 1, "pads play again")

    def test_leds_no_longer_used_go_dark(self):
        self.advance(1)                                  # full LED state sent
        lcx = self.backend.opened_out[LCX_OUT]
        start = len(lcx.sent)
        self.s.select("prism")
        self.advance(1.1)
        self.advance(0.1)
        changed = {}
        for m in lcx.sent[start:]:
            if m.type == "sysex":
                changed[m.data[7]] = tuple(m.data[8:11])
        driver = self.midi.driver(LCX)
        for strip in range(8):                           # the test voice's encoder lights
            self.assertEqual(changed.get(driver.led_index("encoder", strip, 0)), (0, 0, 0))

    def test_shutdown_and_audio_restart_during_a_switch(self):
        self.press(0, 7)
        old = self.s.instrument
        self.s.select("mycelium")
        self.s.engine_replaced(FakeEngine())
        self.assertEqual(old.sounding, 0)
        self.assertEqual(old.releasing, [], "the leaving instrument forgot its synths too")
        self.s.close()
        self.assertFalse(self.s.switching)


class ControlThreadSwitchTests(unittest.TestCase):
    def test_commands_and_snapshot(self):
        config = load_config()
        config["instruments"]["switch_fade_s"] = 0.1
        c = ControlThread(config, engine=FakeEngine(),
                          midi=MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                                           profiles=load_profiles()))
        c.start()
        try:
            self.assertTrue(wait_for(lambda: c.snapshot().instrument_id == "test_voice"))
            self.assertEqual(len(c.snapshot().instruments), 6)
            c.command("selector", True)
            self.assertTrue(wait_for(lambda: c.snapshot().selector_open))
            c.command("select_instrument", "resonance")
            self.assertTrue(wait_for(lambda: c.snapshot().instrument == "RESONANCE"))
            snap = c.snapshot()
            self.assertFalse(snap.selector_open or snap.switching)
            self.assertEqual([p.id for p in snap.params], ["master.volume", "input.gain", "input.dry"])
            self.assertTrue(snap.visual.get("placeholder"))
        finally:
            c.stop()


@unittest.skipUnless(HAVE_QT, "PySide6 is not installed")
class HomeScreenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        from biome.ui.window import MainWindow
        config = load_config()
        config["instruments"]["switch_fade_s"] = 0.1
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

    def until(self, predicate, timeout=3.0):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            self.app.processEvents()
            self.window.refresh()
            if predicate():
                return True
            time.sleep(0.01)
        return False

    def test_choose_a_placeholder_and_come_back(self):
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        w = self.window
        QTest.mouseClick(w.home_button, Qt.LeftButton)
        self.assertTrue(self.until(lambda: w.pages.currentWidget() is w.home))
        self.assertEqual(len(w.home.tiles), 6)
        for tile in w.home.tiles.values():
            self.assertGreaterEqual(tile.height(), 88, "large touch targets")
        QTest.mouseClick(w.home.tiles["mycelium"], Qt.LeftButton)
        self.assertTrue(self.until(lambda: w.home_button.text == "MYCELIUM"
                                   and w.pages.currentWidget() is w.play_page))
        self.assertEqual(list(w.sliders), ["master.volume"], "input bars are on the System page")
        self.assertTrue(self.until(lambda: w.picture.visual.get("placeholder")), "picture says so")
        w.toggle_controls()
        self.assertTrue(w.notice.isVisibleTo(w))
        w.toggle_controls()
        self.assertFalse(w.note.isVisibleTo(w), "no hold-to-play note for a placeholder")
        QTest.mouseClick(w.home_button, Qt.LeftButton)
        self.assertTrue(self.until(lambda: w.pages.currentWidget() is w.home))
        QTest.mouseClick(w.home.tiles["test_voice"], Qt.LeftButton)
        self.assertTrue(self.until(lambda: w.home_button.text == "Test voice"))
        self.assertEqual(len(w.sliders), 10)
        self.assertTrue(w.note.isVisibleTo(w))
        self.assertGreaterEqual(w.sliders["voice.cutoff"].height(), 44)

    def test_back_leaves_the_home_screen(self):
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        w = self.window
        QTest.mouseClick(w.home_button, Qt.LeftButton)
        self.assertTrue(self.until(lambda: w.pages.currentWidget() is w.home))
        QTest.mouseClick(w.home.back_button, Qt.LeftButton)
        self.assertTrue(self.until(lambda: w.pages.currentWidget() is w.play_page))
        self.assertEqual(self.control.snapshot().instrument_id, "test_voice")


if __name__ == "__main__":
    unittest.main()
