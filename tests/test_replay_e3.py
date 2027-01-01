"""0.12.60a1 (Stage E3): memory replay on ORBITAL and RESONANCE, and the choice between instruments."""

import os
import random
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from biome.core.replay import Replayer, make_plan, move_note, shifts
from biome.core.scrapbook import Moment
import test_orbital
import test_resonance

PENT = (0, 3, 5, 7, 10)


class Parts(unittest.TestCase):
    def test_moved_notes_stay_valid_for_every_instrument(self):
        for seed in range(80):
            rng = random.Random(seed)
            for words, step, _ in shifts(5):
                o = move_note("orbital", (1, 4, 0, 0.2, 0.5), step, 5)
                self.assertTrue(5 + o[1] >= 0)
                r = move_note("resonance", (seed % 16, 0.6, 0.5), step, 5)
                self.assertTrue(0 <= r[0] < 16)
                m = move_note("mycelium", (seed % 8, (seed // 8) % 8, 0.5), step, 5)
                self.assertTrue(0 <= m[0] < 8 and 0 <= m[1] < 8)

    def test_a_plan_names_its_instrument(self):
        m = Moment(0, (0,) * 4, 90, 9, 0, ("orbital",), 0.5, {"orbital": [(0, 3, 0, 0.0, 0.5), (1, 2, 0, 0.1, 0.5)]})
        p = make_plan(m, 900.0, PENT, random.Random(1), "orbital")
        self.assertEqual(p.instrument, "orbital")
        self.assertIn("on ORBITAL", p.text)

    def test_replayer_picks_among_ready_instruments_with_notes(self):
        ms = [Moment(float(t), (0,) * 4, 90, 9, 0, ("resonance",), 0.5, {"resonance": [(1, 0.5, 0.5), (6, 0.5, 0.5)]})
              for t in range(0, 300, 20)]
        r = Replayer(random.Random(5))
        r.step(1000.0, True, 0.5, ["resonance", "mycelium"], ms, PENT, True)
        r.due = 1000.0
        plan = r.step(1100.0, True, 0.5, ["resonance", "mycelium"], ms, PENT, True)
        self.assertEqual(plan.instrument, "resonance")         # mycelium has no notes
        r.due = 1000.0
        self.assertIsNone(r.step(1200.0, True, 0.5, ["orbital"], ms, PENT, True))
        self.assertIn("ORBITAL", r.block)


class OrbitalReplay(test_orbital.OrbitalTests):
    def test_orbital_remembers_and_replays_softly(self):
        self.s.set_from_screen("orbital.absorb", 30.0)         # keep the objects, however they settle
        self.s.params["memory.on"].set(1)
        self.s.params["memory.fast"].set(1)
        for _ in range(11):                                    # objects get absorbed by the sun now and then: add more
            for x, y in ((1, 3), (5, 5), (2, 6)):
                if self.o.next_slot is None and len(self.o.bodies) < 6:
                    self.press(x, y, velocity=127)
            self.run_for(20, step=0.05)
        self.assertTrue(any(m.notes.get("orbital") for m in self.s.scrapbook.moments))
        lines = [l for l in self.logged if "playing back" in l]
        self.assertTrue(lines, self.logged[-5:])
        self.assertIn("on ORBITAL", lines[0])
        normal = [c[3]["amp"] for c in self.engine.of("synth_on") if c[2].startswith("biome_orb_") and c[2] != "biome_orb_hum"]
        self.assertTrue(normal)

    def test_settle_ends_a_pending_orbital_echo(self):
        self.press(1, 3, velocity=127)
        self.o.memory_echo([(0, 2, 0, 0.0, 0.5), (1, 3, 0, 0.0, 0.5)], 0.6, 0.5)
        self.assertTrue(self.o.memory_active)
        self.s._settle()
        self.assertFalse(self.o.memory_active)

    def test_no_objects_is_named(self):
        self.assertIn("no objects", self.o.memory_playable())


class ResonanceReplay(test_resonance.Base):
    def test_resonance_remembers_strikes_and_replays_them_softly(self):
        self.s.params["memory.on"].set(1)
        self.s.params["memory.fast"].set(1)
        for i in range(40):
            self.press(1 + (i % 4) * 2, 1 + (i // 4) % 4 * 2, velocity=110)
            self.run_for(3.0, step=0.1)
        self.assertTrue(any(m.notes.get("resonance") for m in self.s.scrapbook.moments))
        lines = [l for l in self.logged if "playing back" in l and "RESONANCE" in l]
        self.assertTrue(lines, self.logged[-5:])
        self.assertIn("moved", lines[0])

    def test_a_memory_strike_is_not_remembered_and_tells_nobody(self):
        board = self.s.signals
        before_log = len(self.r._memory_log)
        self.r.memory_echo([(5, 0.8, 0.5)], 0.6, 0.5)
        self.run_for(10, step=0.1)
        self.assertEqual(len(self.r._memory_log), before_log)
        self.assertFalse([e for e in board.events if e.kind == "strike"])
        self.assertTrue(self.strikes())                        # but it did sound
        self.assertLess(self.strikes()[-1][3]["amp"], 0.1)     # softly

    def test_settle_ends_pending_strikes(self):
        self.r.memory_echo([(5, 0.8, 0.5), (6, 0.8, 0.5)], 0.6, 0.5)
        self.assertTrue(self.r.memory_active)
        self.s._settle()
        self.assertFalse(self.r.memory_active)


if __name__ == "__main__":
    unittest.main()
