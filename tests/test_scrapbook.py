"""0.12.40a1 (Stage E1): the silent musical-memory scrapbook."""

import os
import random
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from biome.core.scrapbook import GAP_S, MAX_MOMENTS, Moment, Scrapbook, calm_score
import test_weather


def snap(players=("mycelium",), dials=(0.0, 0.0, 0.0, 0.0)):
    return lambda: {"dials": dials, "tempo": 90, "key": 9, "scale": 0, "players": players}


class Parts(unittest.TestCase):
    def test_off_keeps_nothing_and_on_waits_20_to_30_s_first(self):
        b = Scrapbook(random.Random(1))
        for t in range(0, 100):
            self.assertFalse(b.step(float(t), False, snap(), False, 0.0))
        self.assertEqual(b.moments, [])
        b.step(1000.0, True, snap(), False, 0.0)           # switched on: the clock starts
        self.assertFalse(b.step(1000.0 + GAP_S[0] - 1, True, snap(), False, 0.0))
        self.assertTrue(b.step(1000.0 + GAP_S[1] + 0.1, True, snap(), False, 0.0))
        self.assertEqual(len(b.moments), 1)

    def test_one_moment_every_20_to_30_s(self):
        b = Scrapbook(random.Random(2))
        t = 0.0
        b.step(t, True, snap(), False, 0.0)
        while t < 600:
            t += 0.25
            b.step(t, True, snap(), False, 0.0)
        self.assertTrue(600 / GAP_S[1] - 1 <= len(b.moments) <= 600 / GAP_S[0] + 1, len(b.moments))

    def test_nothing_playing_busy_or_changing_keeps_nothing(self):
        b = Scrapbook(random.Random(3))
        b.step(0.0, True, snap(), False, 0.0)
        b.due = 1.0
        self.assertFalse(b.step(2.0, True, snap(players=()), False, 0.0))     # nothing playing
        b.due = 1.0
        self.assertFalse(b.step(2.0, True, snap(), True, 0.0))                # a scene change
        b.due = 1.0
        self.assertFalse(b.step(2.0, True, snap(), False, 70.0))              # computer busy
        self.assertEqual(b.moments, [])
        b.due = 1.0
        self.assertTrue(b.step(2.0, True, snap(), False, 10.0))

    def test_it_stays_bounded_and_the_newest_are_kept(self):
        b = Scrapbook()
        for i in range(MAX_MOMENTS * 3):
            b.add(Moment(float(i), (0, 0, 0, 0), 90, 9, 0, ("mycelium",), 0.5))
            self.assertLessEqual(len(b.moments), MAX_MOMENTS)
        self.assertEqual(b.moments[-1].t, MAX_MOMENTS * 3 - 1)
        self.assertEqual([m.t for m in b.moments], sorted(m.t for m in b.moments))
        self.assertGreater(b.thinned, 0)
        newest = [m.t for m in b.moments[-MAX_MOMENTS // 2:]]
        self.assertEqual(newest, list(range(MAX_MOMENTS * 3 - MAX_MOMENTS // 2, MAX_MOMENTS * 3)))

    def test_calm_score_in_range_and_calmer_when_gentler(self):
        self.assertGreater(calm_score((-1, -1, 1, -1)), calm_score((1, 1, -1, 1)))
        for d in ((-1, -1, -1, -1), (1, 1, 1, 1), (0, 0, 0, 0)):
            self.assertTrue(0.0 <= calm_score(d) <= 1.0)

    def test_status_line(self):
        b = Scrapbook()
        self.assertTrue(b.status_text(False, 0.5).startswith("Memory: off"))
        self.assertIn("nothing kept yet", b.status_text(True, 0.5))
        for i in range(37):
            b.add(Moment(float(i), (0, 0, 0, 0), 90, 9, 0, ("mycelium",), 0.5))
        self.assertIn("remembering 37 moments", b.status_text(True, 0.5))
        self.assertIn("still keeping 37 moments", b.status_text(False, 0.5))


class Through(test_weather.Live):
    def test_default_off_and_silent(self):
        self.assertEqual(int(self.s.params["memory.on"].value), 0)
        self.run_for(120)
        self.assertEqual(self.s.scrapbook.moments, [])
        self.assertIn("Memory: off", self.s.memory_status())

    def test_on_it_fills_without_touching_any_setting(self):
        before = {pid: self.s.params[pid].value for pid in self.s.params.ids() if not pid.startswith("memory.")}
        self.s.params["memory.on"].set(1)
        self.run_for(200)
        n = len(self.s.scrapbook.moments)
        self.assertGreaterEqual(n, 5)
        self.assertIn(f"remembering {n} moments", self.s.memory_status())
        m = self.s.scrapbook.moments[-1]
        self.assertTrue(m.players)
        self.assertFalse(any(m.notes.values()))      # no organisms were planted here, so no notes
        after = {pid: self.s.params[pid].value for pid in before}
        self.assertEqual(before, after)

    def test_not_during_a_scene_change_and_settle_keeps_it(self):
        self.s.params["memory.on"].set(1)
        self.run_for(1)
        self.s.note_scene_change(8.0)
        self.s.scrapbook.due = self.s.clock()
        self.run_for(5)
        self.assertEqual(self.s.scrapbook.moments, [])
        self.s._scene_change_until = 0.0
        self.s.scrapbook.due = self.s.clock()
        self.run_for(2)
        self.assertEqual(len(self.s.scrapbook.moments), 1)
        self.s._settle()
        self.assertEqual(len(self.s.scrapbook.moments), 1)


if __name__ == "__main__":
    unittest.main()
