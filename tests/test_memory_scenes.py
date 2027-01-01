"""0.12.70a1 (Stage E4): scenes may keep the musical-memory scrapbook."""

import json
import os
import random
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from biome.core.scenes import Scene, capture
from biome.core.scrapbook import MAX_MOMENTS, SCENE_MOMENTS, Moment, Scrapbook, clean_moment
import test_scenes


def moment(t, notes=None):
    return Moment(float(t), (0.1, -0.2, 0.3, 0.0), 90.0, 9, 0, ("mycelium",), 0.6,
                  notes if notes is not None else {"mycelium": [(1, 6, 0.8), (3, 5, 0.6)], "orbital": [(0, 3, 0, 0.1, 0.5)],
                                                   "resonance": [(5, 0.6, 0.5)]})


class Parts(unittest.TestCase):
    def test_export_is_bounded_spread_over_the_past_and_keeps_the_newest(self):
        b = Scrapbook()
        for i in range(MAX_MOMENTS):
            b.add(moment(i * 10))
        out = b.export(5000.0)
        self.assertEqual(len(out), SCENE_MOMENTS)
        ages = [d["age"] for d in out]
        self.assertEqual(ages, sorted(ages, reverse=True))               # oldest first
        self.assertEqual(ages[-1], 5000.0 - (MAX_MOMENTS - 1) * 10)      # the newest is there
        self.assertLess(len(json.dumps(out)), 40_000)

    def test_round_trip_through_json_keeps_everything_and_ages(self):
        b = Scrapbook()
        for i in range(5):
            b.add(moment(100 + i * 25))
        data = json.loads(json.dumps(b.export(300.0)))
        c = Scrapbook()
        self.assertEqual(c.restore(data, 1000.0), 5)
        self.assertEqual([round(1000.0 - m.t) for m in c.moments], [200, 175, 150, 125, 100])
        self.assertEqual(c.moments[0].notes["mycelium"][0], (1.0, 6.0, 0.8))
        self.assertEqual(c.moments[0].players, ("mycelium",))

    def test_damaged_entries_are_skipped_never_fatal(self):
        bad = [None, 3, {}, {"dials": [1, 2]}, {"dials": [0, 0, 0, 0], "notes": {"mycelium": "x"}, "age": "old"},
               {"dials": [9, -9, "a", 0], "age": -5, "notes": {"orbital": [[1], [1, 2, 3, 4, 5, 6], "no"]}, "players": [1, "orbital"]}]
        c = Scrapbook()
        self.assertEqual(c.restore(bad, 500.0), 2)
        m = c.moments[-1]
        self.assertEqual(m.dials, (1.0, -1.0, 0.0, 0.0))
        self.assertEqual(m.players, ("orbital",))
        self.assertEqual(c.restore("nonsense", 500.0), 0)
        self.assertEqual(Scene.from_json({"front": "mycelium", "memory": "nonsense"}).memory, [])

    def test_an_old_scene_has_no_memory(self):
        self.assertEqual(Scene.from_json({"front": "mycelium", "name": "Old"}).memory, [])
        self.assertEqual(clean_moment({"dials": [0, 0, 0, 0]}, 10.0).t, 10.0)


class Recall(test_scenes.RecallTests):
    def fill(self, n=12):
        for i in range(n):
            self.s.scrapbook.add(moment(self.now - 600 + i * 40))

    def test_a_scene_saves_the_scrapbook_and_brings_it_back_only_with_the_switch(self):
        self.fill()
        keep = capture(self.s, "Remembers")
        self.assertEqual(len(keep.memory), 12)
        again = Scene.from_json(json.loads(json.dumps(keep.to_json())))
        self.assertEqual(len(again.memory), 12)
        self.s.scrapbook.clear()
        self.assertTrue(self.player.start(0, again))                    # the switch is Off by default
        self.run_until_done()
        self.assertEqual(self.s.scrapbook.moments, [])
        self.s.set_from_screen("memory.scenes", 1)
        self.assertTrue(self.player.start(1, again))
        self.run_until_done()
        self.assertEqual(len(self.s.scrapbook.moments), 12)
        self.assertTrue(any("scrapbook is back" in l for l in self.log))
        self.assertTrue(all(m.t <= self.now for m in self.s.scrapbook.moments))

    def test_a_scene_without_memory_leaves_the_scrapbook_alone(self):
        self.s.set_from_screen("memory.scenes", 1)
        empty = capture(self.s, "Empty")
        self.assertEqual(empty.memory, [])
        self.fill(7)
        self.assertTrue(self.player.start(0, empty))
        self.run_until_done()
        self.assertEqual(len(self.s.scrapbook.moments), 7)

    def test_switch_is_off_by_default_and_a_recall_can_not_replay_at_once(self):
        self.assertEqual(int(self.s.params["memory.scenes"].value), 0)
        self.s.set_from_screen("memory.scenes", 1)
        self.fill()
        keep = capture(self.s, "x")
        self.s.set_from_screen("memory.on", 1)
        self.assertTrue(self.player.start(0, keep))
        self.run_until_done()
        self.assertGreater(self.s.replayer.due or 0, self.now + 100)     # the quiet time starts again after a recall


if __name__ == "__main__":
    unittest.main()
