"""NAV-B: the Launchpad Pro's page buttons and arrows (Roy, 2026-12-04: "session = yes,
select ... note = no, cancel, back; Chord = toggle between picture and control; Custom =
toggle between main screen and sample; Sequencer = toggle main screen and presets;
Projects = toggle between biome instrument choosing screen and the current instrument ...
make sure that the left, right, up, and down keys ... are useable for navigation of
whatever main object is selected"). Fake hardware and engine; the window part needs Qt."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from biome.core.session import CELL_SHOW_S
from biome.hal.events import ControlEvent
from biome.instruments.ecosystem import SPECIES
import test_grain_mode
from test_gui import HAVE_QT

LPP = "Launchpad Pro MK3"
LEFT, RIGHT, UP, DOWN = "top_1", "top_2", "left_1", "left_2"
OK, BACK, CHORD, CUSTOM, SEQUENCER, PROJECTS = "top_3", "top_4", "top_5", "top_6", "top_7", "top_8"


class NavTests(unittest.TestCase):
    setUp = test_grain_mode.GrainModeTests.setUp
    advance = test_grain_mode.GrainModeTests.advance

    def button(self, control):
        self.s.handle(ControlEvent(LPP, "press", control, 127, None, None))
        self.s.handle(ControlEvent(LPP, "release", control, 0, None, None))

    def lit(self, control):
        driver = self.midi.driver(LPP)
        return sum(self.s.desired_leds(LPP)[driver.led_index(control)])

    def test_page_buttons_toggle(self):
        nav = self.s.nav
        for control, page in ((CUSTOM, "samples"), (SEQUENCER, "presets"),
                              (PROJECTS, "instruments")):
            self.button(control)
            self.assertEqual(nav.page, page)
            self.button(control)
            self.assertIsNone(nav.page, f"{page}: pressed again, back to the instrument")
        self.button(CUSTOM)
        self.button(BACK)
        self.assertIsNone(nav.page, "Note = back")

    def test_chord_swaps_picture_and_controls(self):
        nav, serial = self.s.nav, self.s.nav.serial
        self.assertEqual(nav.view, "picture")
        self.button(CHORD)
        self.assertEqual(nav.view, "controls")
        self.assertGreater(nav.serial, serial, "the screen sees the change")
        self.button(CHORD)
        self.assertEqual(nav.view, "picture")
        self.button(CHORD)
        self.button(BACK)
        self.assertEqual(nav.view, "picture", "Back from the controls: the picture")

    def test_arrows_move_a_square_on_the_field_and_ok_plants(self):
        nav = self.s.nav
        self.button(RIGHT)                                   # first press only shows it
        self.assertEqual(nav.cell, (3, 3))
        self.assertEqual(self.m.visual_state()["cursor"], (3, 3))
        self.button(RIGHT)
        self.button(DOWN)
        self.button(DOWN)
        self.assertEqual(nav.cell, (4, 5))
        for _ in range(10):
            self.button(LEFT)
        self.assertEqual(nav.cell, (0, 5), "stops at the edge")
        before = len(self.m.eco.organisms)
        self.button(OK)
        self.assertEqual(len(self.m.eco.organisms), before + 1, "OK = a tap on that square")
        self.assertTrue(any((round(o.x), round(o.y)) == (0, 5)
                            for o in self.m.eco.organisms.values()))
        self.assertIsNone(nav.page, "OK on the field opens no page")

    def test_the_square_hides_after_a_while_and_back_clears_it(self):
        self.button(UP)
        self.assertIsNotNone(self.m.visual_state()["cursor"])
        self.advance(CELL_SHOW_S + 0.5, dt=0.1)
        self.assertIsNone(self.s.nav.cell)
        self.assertIsNone(self.m.visual_state()["cursor"])
        self.button(UP)
        self.button(BACK)
        self.assertIsNone(self.s.nav.cell)

    def test_controls_view_arrows_tabs_and_values(self):
        nav = self.s.nav
        self.button(CHORD)
        labels = [g[0] for g in self.m.control_groups()]
        first = self.s.nav_controls()
        self.assertEqual(self.s.nav_control_id(), first[0])
        self.button(DOWN)
        self.assertEqual(self.s.nav_control_id(), first[1])
        self.button(RIGHT)                                   # not grabbed: next tab
        self.assertEqual(nav.tab, labels[1])
        self.assertEqual(self.s.nav_control_id(), self.s.nav_controls()[0])
        self.button(LEFT)
        self.button(DOWN)
        pid = self.s.nav_control_id()
        p = self.s.params[pid]
        before = p.normalized()
        self.button(OK)                                      # grab
        self.assertTrue(nav.grab)
        self.button(RIGHT)
        self.button(RIGHT)
        self.assertNotEqual(p.normalized(), before, "◄ ► change the grabbed value")
        self.assertEqual(nav.tab, labels[0], "and not the tab")
        self.button(BACK)                                    # let go, stay on the controls
        self.assertFalse(nav.grab)
        self.assertEqual(nav.view, "controls")

    def test_the_screen_tells_the_session_its_view_and_tab(self):
        self.s.nav_view("controls")
        self.assertEqual(self.s.nav.view, "controls")
        label = [g[0] for g in self.m.control_groups()][2]
        self.s.nav_tab(label)
        self.assertEqual(self.s.nav.tab, label)
        self.s.nav_tab("No such tab")
        self.assertEqual(self.s.nav.tab, label)

    def test_samples_page_arrows(self):
        self.button(CUSTOM)
        first = self.s.nav_sample_rel()
        self.assertTrue(first)
        self.button(DOWN)
        self.assertNotEqual(self.s.nav_sample_rel(), first)
        self.button(UP)
        self.assertEqual(self.s.nav_sample_rel(), first)
        focus = self.m.sample_focus()
        self.button(RIGHT)
        self.assertNotEqual(self.m.sample_focus(), focus, "◄ ► choose the voice for Use for")
        chosen = []
        self.s.sample_ok = chosen.append
        self.button(OK)
        self.assertEqual(chosen, [first], "OK hands the sound on (plays it, then uses it)")

    def test_arrows_do_not_move_the_field_while_a_page_is_open(self):
        self.button(SEQUENCER)
        self.button(RIGHT)
        self.assertIsNone(self.s.nav.cell)


class SampleOkTests(unittest.TestCase):
    """OK on the Samples page: the first press plays the sound, the second uses it."""

    def test_first_plays_second_uses(self):
        from biome.core.control import ControlThread

        class Audition:
            def __init__(self):
                self.playing = None

            def view(self):
                return ("playing", self.playing, "") if self.playing else ("idle", "", "")

            def play(self, sample):
                self.playing = sample.rel

        class Sample:
            rel = "Mine/mine.wav"

        class Library:
            def find(self, rel):
                return Sample() if rel == Sample.rel else None

        class Instrument:
            sample_slots = {"drone": "Drone"}
            chosen = []

            def sample_focus(self):
                return "drone"

            def choose_sample(self, slot, rel):
                self.chosen.append((slot, rel))

        c = ControlThread.__new__(ControlThread)
        c.audition, c.samples, c.log = Audition(), Library(), lambda t: None
        session = type("S", (), {"instrument": Instrument()})()
        c._sample_ok(session, Sample.rel)
        self.assertEqual(c.audition.playing, Sample.rel)
        self.assertEqual(Instrument.chosen, [])
        c._sample_ok(session, Sample.rel)
        self.assertEqual(Instrument.chosen, [("drone", Sample.rel)])


@unittest.skipUnless(HAVE_QT, "PySide6 not installed")
class WindowFollows(unittest.TestCase):
    def test_slider_and_sample_row_outlines(self):
        from PySide6.QtWidgets import QApplication
        from biome.ui.widgets import ParamSlider, TouchButton
        QApplication.instance() or QApplication([])
        s = ParamSlider("a", "A")
        s.set_focus("selected")
        self.assertEqual(s.focus, "selected")
        s.grab()                                             # paints without errors
        s.set_focus("grabbed")
        s.grab()
        b = TouchButton("x")
        b.set_outlined(True)
        b.grab()
        self.assertTrue(b.outlined)


if __name__ == "__main__":
    unittest.main()
