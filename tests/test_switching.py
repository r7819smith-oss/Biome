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
        self.assertTrue(self.s.select("prism"))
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
        self.assertEqual(self.s.instrument.id, "prism")
        self.assertEqual(len(self.engine.of("kill")), 2, "long release tails ended after the fade")
        self.assertTrue({"master.volume", "input.gain", "input.dry", "bed.level", "bed.fade",
                         "prism.level"} <= set(self.s.params.ids()))
        self.assertNotEqual(set(self.pad_leds().values()), {(0, 0, 0)}, "PRISM lights its bands")

    def test_parameters_are_kept_and_master_volume_is_shared(self):
        self.s.set_from_screen("voice.cutoff", 3000)
        self.s.select("prism")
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
        self.s.select("sediment")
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
        self.assertFalse(self.s.select("sediment"))
        self.assertFalse(self.s.switching)
        self.assertEqual(self.s.instrument.sounding, 1, "still playing")
        self.assertTrue(any("Cannot switch" in line for line in self.log))

    def test_launchpad_selector(self):
        self.press(0, 7)                                 # held before the selector opens
        self.s.handle(ev(LPP, "press", "top_8", 127))    # Projects: the Instruments page
        self.assertTrue(self.s.selector_open)
        self.s.handle(ev(LPP, "press", "top_2", 127))    # ► moves the cursor off it
        leds = self.pad_leds()
        row = [leds[(x, 7)] for x in range(8)]
        self.assertEqual(row[0], (47, 79, 75), "current instrument brightest, own colour")
        self.assertNotEqual(row[1], (0, 0, 0))
        self.assertEqual(row[6:], [(0, 55, 50), (0, 0, 0)], "after the instruments: the Climate pad (0.11.2a1), then dark")
        self.assertEqual(leds[(7, 0)], (0, 0, 0), "the top row is dark")
        driver = self.midi.driver(LPP)
        self.assertEqual(self.s.desired_leds(LPP)[driver.led_index("top_8")], (100, 110, 100))
        self.press(4, 4)                                 # not the selector row: nothing
        self.assertEqual(len(self.engine.of("on")), 1)
        self.s.handle(ev(LPP, "release", "pad", 0, 0, 7))
        self.assertEqual(len(self.engine.of("off")), 1, "a held pad still releases")
        self.press(2, 7)                                 # SEDIMENT: a tap starts it (0.10.0), the page stays open
        self.assertTrue(self.s.selector_open)
        self.assertFalse(self.s.switching)
        self.assertEqual(self.s.instrument.id, "sediment")

    def button(self, control):
        self.s.handle(ev(LPP, "press", control, 127))
        self.s.handle(ev(LPP, "release", control, 0))

    def test_arrows_and_ok_switch_instruments(self):
        """NAV-A: ◄ ► move a pulsing cursor along the Instruments row, OK switches."""
        driver = self.midi.driver(LPP)
        self.assertLess(sum(self.s.desired_leds(LPP)[driver.led_index("top_1")]), 60,
                        "arrows dim while playing")
        self.button("top_3")                             # OK while playing: Instruments page
        self.assertTrue(self.s.selector_open)
        self.assertEqual(self.s.nav.cursor, 0, "starts on the current instrument")
        self.assertEqual(sum(self.s.desired_leds(LPP)[driver.led_index("top_1")]), 300)
        self.button("top_1")                             # ◄ at the left end: stays
        self.assertEqual(self.s.nav.cursor, 0)
        for _ in range(9):
            self.button("top_2")                         # ► stops at the Climate pad after the last instrument (0.11.2a1)
        self.assertEqual(self.s.nav.cursor, len(self.s.choices))
        self.button("top_1")
        self.button("top_1")
        self.button("top_1")
        self.button("top_1")                             # back to SEDIMENT (2)
        pulse = set()
        for _ in range(6):
            self.advance(0.2)
            pulse.add(self.pad_leds()[(self.s.nav.cursor, 7)])
        self.assertGreater(len(pulse), 2, "the cursor pad pulses")
        self.assertFalse(self.s.switching, "moving alone does not switch")
        self.button("top_3")                             # OK: starts it (0.10.0), the page stays open
        self.assertTrue(self.s.selector_open)
        self.assertFalse(self.s.switching)
        self.assertEqual(self.s.instrument.id, self.s.choices[2].id)

    def test_back_and_page_buttons(self):
        self.button("top_8")                             # Projects: Instruments
        self.button("top_4")                             # Back
        self.assertIsNone(self.s.nav.page)
        self.button("top_6")                             # Samples (the screen follows)
        self.assertEqual(self.s.nav.page, "samples")
        driver = self.midi.driver(LPP)
        self.assertEqual(self.s.desired_leds(LPP)[driver.led_index("top_6")], (100, 110, 100))
        self.press(0, 7)
        self.assertEqual(len(self.engine.of("on")), 0, "SP-A: pads choose sample slots there")
        self.button("top_7")                             # Sequencer: Presets replaces it
        self.assertEqual(self.s.nav.page, "presets")
        self.button("top_7")                             # pressed again: closed
        self.assertIsNone(self.s.nav.page)
        self.button("top_3")                             # OK reopens the last page used
        self.assertEqual(self.s.nav.page, "presets")
        self.button("left_8")                            # Record is shared (no recorder here)

    def test_selector_button_again_closes_without_switching(self):
        self.s.handle(ev(LPP, "press", "top_8", 127))
        self.s.handle(ev(LPP, "press", "top_8", 127))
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
        for strip in range(8):                           # the test voice's lights: PRISM sets its own
            self.assertIsNotNone(changed.get(driver.led_index("encoder", strip, 0)))

    def test_shutdown_and_audio_restart_during_a_switch(self):
        self.press(0, 7)
        old = self.s.instrument
        self.s.select("sediment")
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
            c.command("select_instrument", "prism")
            self.assertTrue(wait_for(lambda: c.snapshot().instrument == "PRISM"))
            snap = c.snapshot()
            self.assertFalse(snap.selector_open or snap.switching)
            ids = [p.id for p in snap.params]
            self.assertTrue({"master.volume", "prism.level", "prism.band_1"} <= set(ids))
            self.assertTrue(snap.visual.get("prism"))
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

    def test_the_screen_follows_the_controller_pages(self):
        """NAV-A: a page opened from the Launchpad shows on the screen, and back."""
        w = self.window
        self.control.command("page", "samples")          # as the Launchpad's Custom button
        self.assertTrue(self.until(lambda: w.pages.currentWidget() is w.samples))
        self.control.command("page", "instruments")
        self.assertTrue(self.until(lambda: w.pages.currentWidget() is w.home))
        current = self.control.snapshot().instrument_id
        self.assertTrue(self.until(lambda: w.home.tiles[current].cursor), "cursor framed")
        self.control.command("page", None)               # Back
        self.assertTrue(self.until(lambda: w.pages.currentWidget() is w.play_page))
        w._show_page("system")                           # a tap: shown at once
        self.assertIs(w.pages.currentWidget(), w.system)
        self.assertTrue(self.until(lambda: self.control.snapshot().page == "system"))

    def test_choose_prism_and_come_back(self):
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        w = self.window
        QTest.mouseClick(w.home_button, Qt.LeftButton)
        self.assertTrue(self.until(lambda: w.pages.currentWidget() is w.home))
        self.assertEqual(len(w.home.tiles), 6)
        for tile in w.home.tiles.values():
            self.assertGreaterEqual(tile.height(), 88, "large touch targets")
        QTest.mouseClick(w.home.tiles["prism"], Qt.LeftButton)
        self.assertTrue(self.until(lambda: w.home_button.text.startswith("PRISM")))
        w._show_page(None)                               # (a tap starts it and the page stays for mixing)
        self.assertTrue(self.until(lambda: w.pages.currentWidget() is w.play_page))
        self.assertIn("master.volume", w.sliders)
        self.assertTrue(self.until(lambda: w.picture.visual.get("prism")), "PRISM draws its bands")
        self.assertFalse(w.note.isVisibleTo(w), "no hold-to-play note for PRISM")
        QTest.mouseClick(w.home_button, Qt.LeftButton)
        self.assertTrue(self.until(lambda: w.pages.currentWidget() is w.home))
        QTest.mouseClick(w.home.tiles["test_voice"], Qt.LeftButton)      # it plays behind: a tap stops it
        self.assertTrue(self.until(lambda: w.home_button.text == "PRISM"))
        self.control.command("select_instrument", "test_voice")
        self.assertTrue(self.until(lambda: w.home_button.text.startswith("Test voice")))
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
