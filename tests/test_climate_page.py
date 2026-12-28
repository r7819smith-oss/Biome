"""0.11.2a1: the Launchpad Climate page, opened from a pad on the Instruments page."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from biome.core.parameters import CLIMATE_IDS
from biome.hal.events import ControlEvent
import test_grain_mode

LPP = "Launchpad Pro MK3"
OK, BACK, PROJECTS = "top_3", "top_4", "top_8"


class ClimatePageTests(unittest.TestCase):
    setUp = test_grain_mode.GrainModeTests.setUp
    advance = test_grain_mode.GrainModeTests.advance

    def button(self, control):
        self.s.handle(ControlEvent(LPP, "press", control, 127, None, None))
        self.s.handle(ControlEvent(LPP, "release", control, 0, None, None))

    def pad(self, x, y, kind="press", value=100):
        self.s.handle(ControlEvent(LPP, kind, "pad", value, x, y))

    def open_climate(self):
        self.button(PROJECTS)
        self.assertEqual(self.s.nav.page, "instruments")
        self.pad(len(self.s.choices), self.s.selector_row)
        self.assertEqual(self.s.nav.page, "climate")

    def dial(self, i):
        return self.s.params[CLIMATE_IDS[i]].value

    def test_pad_after_the_instruments_opens_the_page_and_back_returns(self):
        self.open_climate()
        self.button(BACK)
        self.assertEqual(self.s.nav.page, "instruments")
        self.button(BACK)
        self.assertIsNone(self.s.nav.page)

    def test_arrows_reach_the_pad_and_ok_opens_it(self):
        self.button(PROJECTS)
        for _ in range(len(self.s.choices) + 2):
            self.button("top_2")
        self.assertEqual(self.s.nav.cursor, len(self.s.choices))
        self.button(OK)
        self.assertEqual(self.s.nav.page, "climate")

    def test_a_pad_sets_its_dial_and_the_neutral_row_centres_it(self):
        self.open_climate()
        self.pad(0, 0)
        self.assertEqual(self.dial(0), 1.0)
        self.pad(2, 5)
        self.assertAlmostEqual(self.dial(1), -2 / 3)
        self.pad(4, 3)
        self.assertEqual(self.dial(2), 0.0)
        self.pad(1, 0)                                  # a display column does nothing
        self.assertEqual(self.dial(0), 1.0)

    def test_the_bottom_row_settles_everything(self):
        self.open_climate()
        self.pad(0, 1)
        self.pad(6, 6)
        self.pad(5, 7)                                  # held: a short tap on these pads sets Intensity instead
        self.advance(1.0)
        self.assertNotEqual([self.dial(i) for i in range(4)], [0.0] * 4)
        self.advance(1.0)
        self.assertEqual([self.dial(i) for i in range(4)], [0.0] * 4)
        self.pad(5, 7, kind="release")

    def test_pressure_pushes_and_it_springs_back(self):
        self.open_climate()
        self.pad(0, 2)                                  # Energy +1/3
        self.pad(0, 2, "pressure", 127)
        self.advance(0.2)
        self.assertGreater(self.s._climate_push[0], 0.6)
        self.assertAlmostEqual(self.dial(0), 1 / 3)     # the dial itself is not moved
        self.pad(0, 2, "release", 0)
        push = self.s._climate_push[0]
        self.advance(10.0)
        self.assertLess(self.s._climate_push[0], push * 0.2)
        self.assertAlmostEqual(self.dial(0), 1 / 3)

    def test_the_page_lights_and_the_instruments_page_shows_the_pad(self):
        driver = self.midi.driver(LPP)
        self.button(PROJECTS)
        pad = driver.led_index("pad", len(self.s.choices), self.s.selector_row)
        self.assertGreater(sum(self.s.desired_leds(LPP)[pad]), 0)
        self.pad(len(self.s.choices), self.s.selector_row)
        self.pad(0, 0)
        leds = self.s.desired_leds(LPP)
        self.assertGreater(sum(leds[driver.led_index("pad", 0, 0)]), sum(leds[driver.led_index("pad", 0, 1)]))

    LC = "Launch Control XL 3"

    def test_launch_control_faders_are_the_dials_on_the_page(self):
        self.open_climate()
        self.s.handle(ControlEvent(self.LC, "position", "fader", 0, 1, None))     # takes over only after reaching the value
        self.s.handle(ControlEvent(self.LC, "position", "fader", 64, 1, None))
        self.assertEqual(self.dial(1), 0.0)
        self.s.handle(ControlEvent(self.LC, "position", "fader", 64, 2, None))      # reaches the dial first
        self.s.handle(ControlEvent(self.LC, "position", "fader", 127, 2, None))
        self.assertGreater(self.dial(2), 0.9)

    def test_shift_and_the_top_knobs_5_to_8_turn_the_dials_while_playing(self):
        self.s.shift_held = True
        for _ in range(8):
            self.s.handle(ControlEvent(self.LC, "turn", "encoder", 4, 4, 0))   # strip 5, top row
        self.advance(1.0)
        self.assertGreater(self.dial(0), 0.1)
        self.assertEqual(self.dial(1), 0.0)
        self.s.shift_held = False
        before = self.dial(0)
        self.s.handle(ControlEvent(self.LC, "turn", "encoder", 4, 4, 0))
        self.advance(1.0)
        self.assertEqual(self.dial(0), before)             # without Shift it is the instrument's own knob


if __name__ == "__main__":
    unittest.main()
