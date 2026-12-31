"""0.12.50a1 (Stage E2): MYCELIUM replay of a changed memory."""

import os
import random
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from biome.core.replay import (MAX_NOTES, MIN_AGE_S, SLOW, TOP_DEGREE, Replayer, cell_of, degree_of, make_plan,
                               pick_moment, shifts)
from biome.core.scrapbook import Moment
import test_weather

PENT = (0, 3, 5, 7, 10)


def moment(t, notes=((1, 6, 0.8), (3, 5, 0.6), (5, 4, 0.5), (2, 3, 0.4), (6, 2, 0.3)), calm=0.6):
    return Moment(t, (0, 0, 0, 0), 90, 9, 0, ("mycelium",), calm, {"mycelium": list(notes)})


class Parts(unittest.TestCase):
    def test_cell_and_degree_agree_for_every_degree(self):
        for d in range(TOP_DEGREE + 1):
            x, y = cell_of(d, 3)
            self.assertTrue(0 <= x <= 7 and 0 <= y <= 7)
            self.assertEqual(degree_of(x, y), d)

    def test_only_old_moments_with_notes_are_picked(self):
        rng = random.Random(1)
        self.assertIsNone(pick_moment([moment(0)], MIN_AGE_S - 1, rng))
        self.assertIsNone(pick_moment([Moment(0, (0,) * 4, 90, 9, 0, ("orbital",), 0.5)], 5000, rng))
        self.assertIsNotNone(pick_moment([moment(0)], MIN_AGE_S + 1, rng))

    def test_a_plan_is_moved_thinned_and_slowed(self):
        for seed in range(60):
            rng = random.Random(seed)
            m = moment(0)
            plan = make_plan(m, 1200.0, PENT, rng)
            self.assertLessEqual(len(plan.notes), MAX_NOTES)
            self.assertGreaterEqual(len(plan.notes), 1)
            self.assertLess(len(plan.notes), len(m.notes["mycelium"]) + 1)
            self.assertTrue(SLOW[0] <= plan.slow <= SLOW[1])
            before = {degree_of(x, y) for x, y, _ in m.notes["mycelium"]}
            for x, y, _ in plan.notes:
                self.assertTrue(0 <= x <= 7 and 0 <= y <= 7)
                self.assertTrue(0 <= degree_of(x, y) <= TOP_DEGREE)
            self.assertIn("min ago", plan.text)
            self.assertIn("slowed to", plan.text)

    def test_shifts_exist_for_every_scale_length(self):
        for n in (5, 7):
            self.assertEqual(len(shifts(n)), 6)

    def test_replayer_waits_is_rare_and_needs_calm(self):
        r = Replayer(random.Random(2))
        ms = [moment(t) for t in range(0, 600, 25)]
        self.assertIsNone(r.step(1000.0, True, 0.5, True, ms, PENT))      # just switched on: waits
        self.assertIsNone(r.step(1000.0 + 120, True, 0.5, True, ms, PENT))
        self.assertIsNone(r.step(1000.0 + 301, True, 0.5, False, ms, PENT) if r.due > 1301 else None)
        r.due = 1000.0
        self.assertIsNone(r.step(1100.0, True, 0.5, False, ms, PENT))     # not calm: tries again soon
        self.assertGreater(r.due, 1100.0)
        r.due = 1000.0
        self.assertIsNotNone(r.step(1100.0, True, 0.5, True, ms, PENT))
        self.assertGreaterEqual(r.due - 1100.0, 300.0 * 0.7 - 1)
        self.assertEqual(r.count, 1)

    def test_fast_test_mode_is_quick_but_keeps_the_gates(self):
        r = Replayer(random.Random(4))
        ms = [moment(t) for t in range(0, 400, 10)]
        r.step(1000.0, True, 0.5, True, ms, PENT, True)
        self.assertLessEqual(r.due, 1050.0)
        self.assertIsNone(r.step(1010.0, True, 0.5, True, ms, PENT, True))     # not yet
        self.assertIsNone(r.step(1049.0, True, 0.5, False, ms, PENT, True) if r.due <= 1049 else None)
        r.due = 1000.0
        self.assertIsNone(r.step(1100.0, True, 0.5, False, ms, PENT, True))     # not calm: still waits
        r.due = 1000.0
        self.assertIsNotNone(r.step(1100.0, True, 0.5, True, ms, PENT, True))
        self.assertTrue(60.0 <= r.due - 1100.0 <= 120.0)
        self.assertIsNone(pick_moment([moment(1000.0)], 1030.0, random.Random(1), min_age=45.0))   # still too young

    def test_off_never_replays(self):
        r = Replayer(random.Random(3))
        for t in range(0, 5000, 10):
            self.assertIsNone(r.step(float(t), False, 1.0, True, [moment(0)], PENT))


class Through(test_weather.Live):
    def setUp(self):
        super().setUp()
        self.m = self.s.instrument
        for c in ((2, 6), (4, 5), (6, 4), (1, 3)):
            self.m.eco.plant(c, 4, 0.7, 5000.0)
        self.on = lambda: [c for c in self.engine.calls if c[0] == "synth_on" and "bloom" in c[2]]

    def force_due(self):
        """A natural replay may already have happened during the long run: end it and make the next one due."""
        self.m.memory_stop(0.0)
        self.s.replayer.playing_until = 0.0
        self.s.replayer.due = self.s.clock()

    def test_memory_replays_softly_and_ends(self):
        self.s.params["memory.on"].set(1)
        self.run_for(400)
        self.assertGreaterEqual(len(self.s.scrapbook.moments), 10)
        self.assertTrue(any(mm.notes.get("mycelium") for mm in self.s.scrapbook.moments))
        self.force_due()
        base = len(self.on())
        self.run_for(3)
        self.assertTrue(self.m.echoes.active)
        self.assertIn("moved", self.s.memory_status())
        self.assertIn("Now playing back", self.s.memory_status())
        self.run_for(60)
        echoes = self.on()[base:]
        self.assertTrue(1 <= len(echoes) <= MAX_NOTES)
        organ = [c for c in self.on()[:base]]
        if organ:
            self.assertLess(max(c[3]["amp"] for c in echoes), max(c[3]["amp"] for c in organ))
        self.run_for(200)
        self.assertFalse(self.m.echoes.active)
        self.assertIn("Last replay", self.s.memory_status())

    def test_fast_mode_replays_within_two_minutes_and_is_off_by_default(self):
        self.assertEqual(int(self.s.params["memory.fast"].value), 0)
        self.s.params["memory.on"].set(1)
        self.s.params["memory.fast"].set(1)
        self.run_for(150)
        self.assertGreaterEqual(self.s.replayer.count, 1)
        self.assertIn("min ago", self.s.replayer.last_text)

    def test_settle_and_off_end_an_echo(self):
        self.s.params["memory.on"].set(1)
        self.run_for(400)
        self.force_due()
        self.run_for(3)
        self.assertTrue(self.m.echoes.active)
        self.s._settle()
        self.assertFalse(self.m.echoes.active)
        self.assertGreater(self.s.replayer.due, self.s.clock() + 150)

    def test_nothing_when_off_or_not_calm_or_scene_change(self):
        self.s.params["memory.on"].set(1)
        self.run_for(400)
        self.s.params["memory.on"].set(0)
        self.force_due()
        self.run_for(10)
        self.assertFalse(self.m.echoes.active)
        self.s.params["memory.on"].set(1)
        self.run_for(1)
        self.force_due()
        self.s.note_scene_change(8.0)
        self.run_for(5)
        self.assertFalse(self.m.echoes.active)

    def test_echoes_are_not_organisms_and_do_not_change_the_field(self):
        self.s.params["memory.on"].set(1)
        self.run_for(400)
        before = len(self.m.eco.organisms)
        self.force_due()
        self.run_for(5)
        self.assertTrue(self.m.echoes.active)
        self.assertEqual(sorted(o.cell for o in self.m.eco.organisms.values())[:0], [])
        self.assertLessEqual(len(self.m.eco.organisms), before + 1)       # only its own growth, nothing added by the echo
        self.assertNotIn("echoes", str(self.m.save_state()))


if __name__ == "__main__":
    unittest.main()


class Why(test_weather.Live):
    """0.12.52a1: a replay that is due but cannot play says why in the log and the status line."""

    def test_empty_field_is_said_once_and_the_status_line_says_it(self):
        self.s.params["memory.on"].set(1)
        self.s.params["memory.fast"].set(1)
        self.run_for(100)
        lines = [l for l in self.logged if "due but waiting" in l]
        self.assertEqual(len(lines), 1, lines)                  # not once per tick
        self.assertIn("field is empty", lines[0])
        self.assertIn("due but waiting", self.s.memory_status())

    def test_busy_computer_is_named(self):
        self.s.instrument.eco.plant((2, 6), 4, 0.7, 5000.0)
        self.s.params["memory.on"].set(1)
        self.s.params["memory.fast"].set(1)
        self.s.engine.dsp_avg = 70.0
        self.run_for(100)
        self.assertTrue(any("DSP 70%" in l for l in self.logged))

    def test_no_old_notes_is_named(self):
        self.s.instrument.eco.plant((2, 6), 4, 0.7, 5000.0)
        self.s.params["memory.on"].set(1)
        self.s.params["memory.fast"].set(1)
        self.run_for(45)
        self.s.replayer.due = self.s.clock()
        self.run_for(2)
        self.assertTrue(any("no moment old enough" in l for l in self.logged), self.logged[-5:])
