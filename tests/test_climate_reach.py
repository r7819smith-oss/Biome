"""0.12.0a3: Climate reach (how far the climate leans) and the readout of what it is doing."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import test_grain_mode


class ReachTests(unittest.TestCase):
    setUp = test_grain_mode.GrainModeTests.setUp
    advance = test_grain_mode.GrainModeTests.advance

    def lean(self, pid="mycelium.population"):
        return self.s.instrument.host.params.lean.get(pid, 0.0)

    def test_reach_one_is_the_old_strength(self):
        self.assertAlmostEqual(self.settled(1.0) * 2, self.settled(2.0), delta=0.02)

    def settled(self, reach):
        self.s.params["climate.reach"].set(reach)
        self.s.params["climate.density"].set(1.0)
        self.advance(240, dt=0.25)
        return self.lean()

    def test_reach_scales_the_lean_both_ways(self):
        base = self.settled(1.0)
        self.assertGreater(base, 0.05)
        double = self.settled(2.0)
        self.assertGreater(double, base * 1.6)
        half = self.settled(0.5)
        self.assertLess(half, base * 0.7)

    def test_default_reach_is_twice(self):
        self.assertEqual(self.s.params["climate.reach"].value, 2.0)       # Roy's choice after testing 0.12.0a3

    def test_the_readout_names_the_biggest_leans(self):
        self.assertIn("not being leaned", self.s.climate_readout())
        self.settled(1.0)
        text = self.s.climate_readout()
        self.assertTrue(text.startswith("Climate is leaning MYCELIUM:"), text)
        self.assertIn("%", text)
        self.assertLessEqual(text.count("%"), 3)


if __name__ == "__main__":
    unittest.main()
