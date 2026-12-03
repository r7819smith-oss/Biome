"""MYCELIUM second growth, SG-A: Movement (organisms glide now and then; Key moves to
the screen and to Shift + track left/right)."""

import random
import unittest

from biome.core.parameters import build_parameters
from biome.core.session import PlaySession, load_mapping
from biome.hal.controllers import load_profiles
from biome.hal.events import ControlEvent
from biome.hal.midi import MidiManager
from biome.instruments.ecosystem import MOVE_S, Ecosystem
from biome.instruments.mycelium import Mycelium
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_session import FakeEngine

LCX = "Launch Control XL 3"


def grown(eco, cell, species=0):
    o = eco.plant(cell, species, 0.9, 10000.0)
    o.age = 3000.0                  # mid-life (of 10000 s): grown, not old
    return o


class EcosystemMovementTests(unittest.TestCase):
    def setUp(self):
        self.eco = Ecosystem(random.Random(3))

    def run_for(self, seconds, dt=0.05, **kw):
        for _ in range(int(seconds / dt)):
            self.eco.step(dt, **kw)

    def test_still_at_zero(self):
        o = grown(self.eco, (3, 3))
        self.run_for(300, movement=0.0)
        self.assertEqual((o.x, o.y), (3.0, 3.0))
        self.assertEqual(self.eco.moved_count, 0)

    def test_moves_now_and_then_at_half(self):
        """At 0.5 about once every one to two minutes."""
        o = grown(self.eco, (3, 3))
        o.feed = 0.05                       # kept alive for the ten minutes
        self.run_for(600, movement=0.5)
        self.assertTrue(3 <= self.eco.moved_count <= 12, self.eco.moved_count)
        self.assertIn(o.id, self.eco.organisms)

    def test_glide_keeps_its_square_until_it_arrives(self):
        o = grown(self.eco, (3, 3))
        self.eco.rng = random.Random(0)
        while o.dest is None:
            self.eco.step(0.05, movement=1.0)
        dest = o.dest
        self.assertEqual(o.cell, (3, 3))
        self.assertIs(self.eco.at(dest), o, "the target square is reserved")
        self.assertIsNone(self.eco.plant(dest, 1, 0.5, 100.0))
        self.eco.step(MOVE_S / 2, movement=0.0)
        self.assertNotIn((o.x, o.y), ((3.0, 3.0), (float(dest[0]), float(dest[1]))))
        self.assertEqual(o.cell, (3, 3), "pitch and neighbours wait until it settles")
        for _ in range(int(MOVE_S / 0.05) + 2):
            self.eco.step(0.05, movement=0.0)
        self.assertEqual(o.cell, dest)
        self.assertEqual((o.x, o.y), (float(dest[0]), float(dest[1])))
        self.assertIsNone(self.eco.at((3, 3)))

    def test_frozen_and_seedlings_stay_put(self):
        a = grown(self.eco, (1, 1))
        a.frozen = True
        b = grown(self.eco, (6, 6))
        b.seedling = True
        b.vigour = 1.2
        self.run_for(200, movement=1.0)
        self.assertEqual(a.cell, (1, 1))
        self.assertTrue(b.cell == (6, 6) or not b.seedling)

    def test_never_two_in_one_square(self):
        for x in range(4):
            for y in range(4):
                grown(self.eco, (x, y), (x + y) % 5)
        for _ in range(4000):
            self.eco.step(0.05, movement=1.0, limit=16)
            homes = [o.home for o in self.eco.organisms.values()]
            cells = [o.cell for o in self.eco.organisms.values()]
            self.assertEqual(len(set(homes)), len(homes))
            self.assertEqual(len(set(cells)), len(cells))
        self.assertGreater(self.eco.moved_count, 0)

    def test_saved_where_it_is_going(self):
        o = grown(self.eco, (3, 3))
        while o.dest is None:
            self.eco.step(0.05, movement=1.0)
        saved = self.eco.save()["organisms"][0]
        self.assertEqual((saved["x"], saved["y"]), (float(o.dest[0]), float(o.dest[1])))


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.t = 100.0
        midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        midi.poll(force=True)
        self.s = PlaySession(FakeEngine(), midi, build_parameters(Mycelium, -18.0),
                             load_mapping("mycelium"), Mycelium, clock=lambda: self.t)
        self.s.encoder_glide_s = 0          # values change at once here
        for e in midi.drain():
            self.s.handle(e)

    def test_movement_knob_on_strip_8(self):
        p = self.s.params["mycelium.movement"]
        self.assertEqual(p.value, 0.5)
        for _ in range(10):
            self.s.handle(ControlEvent(LCX, "turn", "encoder", -5, 7, 2))
        self.assertLess(p.value, 0.5)

    def test_shift_and_track_step_the_key(self):
        key, scale = self.s.params["mycelium.key"], self.s.params["mycelium.scale"]
        k0, s0 = key.value, scale.value
        self.s.handle(ControlEvent(LCX, "press", "track_right", 1))
        self.assertEqual((key.value, scale.value), (k0, (s0 + 1) % 4))
        self.s.handle(ControlEvent(LCX, "press", "shift", 1))
        self.s.handle(ControlEvent(LCX, "press", "track_right", 1))
        self.s.handle(ControlEvent(LCX, "press", "track_right", 1))
        self.assertEqual(key.value, (k0 + 2) % 12)
        self.s.handle(ControlEvent(LCX, "press", "track_left", 1))
        self.assertEqual(key.value, (k0 + 1) % 12)
        self.s.handle(ControlEvent(LCX, "release", "shift", 0))
        self.s.handle(ControlEvent(LCX, "press", "track_left", 1))
        self.assertEqual((key.value, scale.value), ((k0 + 1) % 12, s0))


if __name__ == "__main__":
    unittest.main()
