"""ORBITAL, OR-A: the space, the sun, objects placed, selected and cleared on the pads,
their lights and one hum per object (DESIGN_SPEC.md R10). Fake engine and controllers;
the hum SynthDef itself is checked in a real audio server in test_scsynth_integration."""

import math
import unittest

from biome.core.parameters import build_parameters
from biome.core.session import PlaySession, load_mapping
from biome.hal.controllers import load_profiles
from biome.hal.midi import ControlEvent, MidiManager
from biome.instruments import INSTRUMENTS
from biome.instruments.orbital import (EDGE, MAX_OBJECTS, SIZE, SPACE_COLOUR, SUN,
                                       SUN_PADS, Orbital)
from biome.instruments.placeholders import PLACEHOLDERS
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_session import FakeEngine

LPP = "Launchpad Pro MK3"


def ev(device, kind, control, value=0, x=None, y=None):
    return ControlEvent(device, kind, control, value, x, y)


class OrbitalTests(unittest.TestCase):
    def setUp(self):
        self.now = 100.0
        self.midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        self.midi.poll(force=True)
        self.engine = FakeEngine()
        self.logged = []
        self.s = PlaySession(self.engine, self.midi, build_parameters(Orbital, -18.0),
                             load_mapping("orbital"), Orbital, clock=lambda: self.now,
                             log=self.logged.append)
        for e in self.midi.drain():
            self.s.handle(e)
        self.o = self.s.instrument
        self.s.tick()

    def run_for(self, seconds, step=0.02):
        for _ in range(int(round(seconds / step))):
            self.now += step
            self.s.tick()

    def press(self, x, y, velocity=100):
        self.s.handle(ev(LPP, "press", "pad", velocity, x, y))
        self.s.handle(ev(LPP, "release", "pad", 0, x, y))

    def clear(self):
        self.s.handle(ev(LPP, "press", "left_3", 127))
        self.s.handle(ev(LPP, "release", "left_3", 0))

    def hums(self):
        return [c for c in self.engine.of("synth_on") if c[2] == "biome_orb_hum"]

    def pads(self):
        driver = self.midi.driver(LPP)
        leds = self.s.desired_leds(LPP)
        return {(x, y): leds[driver.led_index("pad", x, y)] for y in range(8) for x in range(8)}

    def test_is_a_real_instrument_now(self):
        self.assertIs(INSTRUMENTS["orbital"], Orbital)
        self.assertTrue(Orbital.available)
        self.assertNotIn(Orbital, PLACEHOLDERS)

    def test_an_empty_pad_places_an_orbiting_object_with_a_hum(self):
        self.press(1, 4)
        self.assertEqual(len(self.o.bodies), 1)
        body = self.o.bodies[0]
        self.assertEqual(self.o.selected, 0, "the new object is selected")
        self.assertGreater(body.speed(), 0.5, "it starts already moving")
        self.run_for(0.1)
        self.assertEqual(len(self.hums()), 1)
        self.assertGreater(self.hums()[0][3]["amp"], 0)
        self.assertLessEqual(self.hums()[0][3]["amp"], 0.1, "a quiet hum")

    def test_the_sun_pads_are_refused(self):
        for pad in SUN_PADS:
            self.press(*pad)
        self.assertEqual(self.o.bodies, {})
        self.assertTrue(any("sun" in t for t in self.logged))

    def test_an_orbit_stays_in_the_space_and_keeps_going_round(self):
        self.press(1, 3)                               # about 2.5 pads from the sun
        angles = []
        for _ in range(40):                            # 20 s
            self.run_for(0.5)
            b = self.o.bodies[0]
            self.assertTrue(EDGE[0] <= b.x <= EDGE[1] and EDGE[0] <= b.y <= EDGE[1])
            self.assertGreater(b.distance(), 0.5, "never inside the sun")
            angles.append(math.atan2(b.y - SUN[1], b.x - SUN[0]))
        turned = sum((b - a + math.pi) % (2 * math.pi) - math.pi for a, b in zip(angles, angles[1:]))
        self.assertGreater(abs(turned), 2 * math.pi, "at least one full turn in 20 s")

    def test_hum_updates_are_limited(self):
        self.press(1, 3)
        self.run_for(10, step=0.005)                   # a fast control loop
        sets = self.engine.of("synth_set")
        self.assertGreater(len(sets), 20, "the hum follows the motion")
        self.assertLessEqual(len(sets), 10 * 15 + 2, "at most 15 updates a second")
        pans = [c[2]["pan"] for c in sets if "pan" in c[2]]
        self.assertLess(min(pans), -0.2)
        self.assertGreater(max(pans), 0.2, "the hum moves left and right as it orbits")
        self.assertTrue(all(-1 <= p <= 1 for p in pans))

    def test_pressing_an_object_selects_it_and_clear_removes_it(self):
        self.press(1, 1)
        self.press(6, 6)
        self.assertEqual(self.o.selected, 1)
        self.run_for(0.1)
        x, y = self.o.bodies[0].pad
        self.press(x, y)
        self.assertEqual(self.o.selected, 0)
        self.assertEqual(len(self.o.bodies), 2, "selecting adds nothing")
        self.clear()
        self.assertTrue(self.o.clearing)
        x, y = self.o.bodies[0].pad
        self.press(x, y)
        self.assertNotIn(0, self.o.bodies)
        self.assertFalse(self.o.clearing, "Clear is used once")
        self.assertEqual(len(self.engine.of("synth_release")), 1, "its hum fades out")
        self.clear()
        self.clear()
        self.assertFalse(self.o.clearing, "pressing Clear again cancels it")

    def test_at_most_eight_objects(self):
        free = [(x, y) for y in range(SIZE) for x in range(SIZE) if (x, y) not in SUN_PADS]
        for x, y in free[:MAX_OBJECTS + 2]:
            self.press(x, y)
        self.assertEqual(len(self.o.bodies), MAX_OBJECTS)
        self.assertEqual({b.family for b in self.o.bodies.values()}, {0, 1, 2, 3})
        self.assertTrue(any("eight" in t for t in self.logged))

    def test_harder_presses_throw_faster(self):
        self.press(1, 3, velocity=20)
        self.press(6, 4, velocity=127)                 # the same distance from the sun
        self.assertGreater(self.o.bodies[1].speed(), self.o.bodies[0].speed())

    def test_lights_show_space_sun_and_objects(self):
        pads = self.pads()
        self.assertTrue(all(pads[p] != (0, 0, 0) for p in SUN_PADS), "the sun glows")
        self.assertNotEqual(pads[(0, 0)], (0, 0, 0), "space is a dim blue, not off")
        self.press(0, 0)
        self.run_for(0.05)
        pad = self.o.bodies[0].pad
        self.assertGreater(sum(self.pads()[pad]), sum(pads[(0, 0)]), "the object is bright")

    def test_picture_state(self):
        self.press(1, 1)
        self.run_for(0.5)
        v = self.o.visual_state()
        self.assertEqual(v["space"], SIZE)
        self.assertEqual(len(v["bodies"]), 1)
        self.assertTrue(v["bodies"][0][5], "selected")
        self.assertTrue(v["trails"][0][1], "a trail behind it")

    def test_touch_places_like_a_pad(self):
        self.o.handle_touch("pad", (2, 6, True))
        self.assertEqual(len(self.o.bodies), 1)

    def test_simulation_speed_zero_point_one_nearly_stops(self):
        self.s.set_from_screen("orbital.sim_speed", 0.1)
        self.press(1, 3)
        start = (self.o.bodies[0].x, self.o.bodies[0].y)
        self.run_for(0.5)
        b = self.o.bodies[0]
        self.assertLess(math.hypot(b.x - start[0], b.y - start[1]), 0.3)

    def test_leaving_releases_every_hum(self):
        self.press(1, 1)
        self.press(6, 6)
        self.run_for(0.1)
        self.o.deactivate()
        self.assertEqual(self.o.bodies, {})
        self.assertEqual(len(self.engine.of("synth_release")), 2)

    def test_restart_starts_the_hums_again(self):
        self.press(1, 1)
        self.run_for(0.1)
        self.o.engine_replaced()
        self.run_for(0.1)
        self.assertEqual(len(self.hums()), 2)

    def test_space_colour_is_dark(self):
        self.assertLess(sum(SPACE_COLOUR), 60)


if __name__ == "__main__":
    unittest.main()
