"""SP-A: the sample grid's 64 slots (Roy, 2026-12-05: "move to the grid based saving")."""

import json
import tempfile
import unittest
from pathlib import Path

from biome.core.sample_grid import PALETTE, SLOTS, SampleGrid


class Sound:
    def __init__(self, rel, category, seconds=1.0):
        self.rel, self.category, self.seconds = rel, category, seconds


class Library:
    def __init__(self, sounds):
        self.sounds = sounds

    def find(self, rel):
        return next((s for s in self.sounds if s.rel == rel), None)


class GridTests(unittest.TestCase):
    def setUp(self):
        self.path = Path(tempfile.mkdtemp()) / "sample-grid.json"
        self.logged = []

    def test_first_fill_demo_first_then_once_only(self):
        sounds = [Sound("Recorded/a.wav", "Recorded"), Sound("Bloom.wav", "Demo"),
                  Sound("Textures/b.wav", "Textures")]
        grid = SampleGrid(self.path, log=self.logged.append)
        self.assertFalse(grid.filled)
        grid.first_fill(sounds)
        self.assertEqual([grid.rel(i) for i in range(4)],
                         ["Bloom.wav", "Recorded/a.wav", "Textures/b.wav", ""])
        self.assertTrue(any("3 sounds placed" in m for m in self.logged))
        grid.clear(0)
        grid.first_fill(sounds)                              # never again
        self.assertEqual(grid.rel(0), "")
        again = SampleGrid(self.path)                       # read back from the file
        self.assertTrue(again.filled)
        self.assertEqual(again.rel(1), "Recorded/a.wav")
        self.assertEqual(again.colour(1), grid.colour(1))

    def test_more_than_64(self):
        grid = SampleGrid(self.path, log=self.logged.append)
        grid.first_fill([Sound(f"s{i:03}.wav", "X") for i in range(70)])
        self.assertEqual(grid.rel(SLOTS - 1), "s063.wav")
        self.assertTrue(any("6 more stay in the folder" in m for m in self.logged))
        self.assertIsNone(grid.free_slot())

    def test_assign_colours_rename_and_views(self):
        grid = SampleGrid(self.path)
        grid.filled = True
        grid.assign(3, "x.wav")
        grid.assign(7, "y.wav")
        self.assertNotEqual(grid.colour(3), grid.colour(7), "a new slot gets an unused colour")
        grid.assign(3, "z.wav")
        self.assertEqual(grid.colour(3), PALETTE[0], "keeps its colour when refilled")
        grid.rename("y.wav", "Recorded/y2.wav")
        self.assertEqual(grid.rel(7), "Recorded/y2.wav")
        views = grid.views(Library([Sound("z.wav", "X", 2.5)]))
        self.assertEqual((views[3].name, views[3].seconds, views[3].missing), ("z", 2.5, False))
        self.assertTrue(views[7].missing)
        self.assertEqual(views[0].rel, "")
        self.assertEqual(grid.free_slot(3), 4)

    def test_a_damaged_file_starts_a_new_grid(self):
        self.path.write_text("{not json")
        grid = SampleGrid(self.path, log=self.logged.append)
        self.assertFalse(grid.filled)
        self.assertTrue(any("could not be read" in m for m in self.logged))
        grid.first_fill([Sound("a.wav", "X")])
        self.assertEqual(json.loads(self.path.read_text())["slots"][0]["rel"], "a.wav")


if __name__ == "__main__":
    unittest.main()
