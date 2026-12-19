"""Slower growth and the build-up (Roy, 2026-12-04: "even at the slowest growth speed,
the sound comes in a bit too quick ... a bit of calming down and slower build up to more
chaotic mixes")."""

import unittest

from biome.instruments.ecosystem import SPECIES
import test_grain_mode

DRONE, PLUCK = SPECIES.index("drone"), SPECIES.index("pluck")


class BuildUpTests(unittest.TestCase):
    setUp = test_grain_mode.GrainModeTests.setUp
    advance = test_grain_mode.GrainModeTests.advance
    on = test_grain_mode.GrainModeTests.on

    def test_slowest_growth_is_five_times_slower_than_before(self):
        p = self.s.params["mycelium.growth"]
        self.assertEqual(p.minimum, 0.05)
        self.assertEqual(p.default, 1.0, "the usual speed is unchanged")

    def test_slow_growth_fades_new_organisms_in_slowly(self):
        self.m.eco.plant((1, 1), DRONE, 0.5, 60.0)
        self.advance(0.2)
        normal = self.on("biome_myc_drone_lite")[0][3]["attack"]
        self.s.set_from_screen("mycelium.growth", 0.05)
        self.m.eco.plant((5, 5), DRONE, 0.5, 60.0)
        self.advance(0.2)
        slow = self.on("biome_myc_drone_lite")[1][3]["attack"]
        self.assertEqual(normal, 3.0)
        self.assertGreater(slow, 12.0)
        self.assertLessEqual(slow, 30.0)

    def test_slow_growth_slows_energy_and_spreading(self):
        self.s.set_from_screen("mycelium.growth", 0.05)
        self.s.set_from_screen("mycelium.spread", 1.0)
        o = self.m.eco.plant((3, 3), DRONE, 0.2, 120.0)
        self.advance(20.0, dt=0.05)
        self.assertLess(o.energy, 0.3, "barely grown after 20 seconds")
        self.assertEqual(len(self.m.eco.organisms), 1, "no spreading yet")

    def test_off_by_default(self):
        self.assertEqual(self.s.params.value("mycelium.buildup"), 0.0)
        self.m.eco.plant((3, 3), DRONE, 0.8, 120.0)
        self.advance(0.1)
        self.assertEqual(self.m.build_level(self.clock.t), 1.0)

    def test_build_up_starts_calm_and_reaches_full(self):
        self.s.set_from_screen("mycelium.buildup", 2.0)          # minutes
        self.s.set_from_screen("mycelium.population", 12)
        o = self.m.eco.plant((3, 3), PLUCK, 0.8, 600.0)
        self.advance(0.2)
        self.assertLess(self.m.build_level(self.clock.t), 0.01)
        calm_rate = self.m.voices._values(o)["rate"]
        self.s.set_from_screen("mycelium.spread", 1.0)
        self.m.eco.plant((6, 6), DRONE, 1.0, 600.0)
        self.m.eco.plant((0, 6), DRONE, 1.0, 600.0)
        self.advance(40.0, dt=0.1)                              # spreading stops at a quarter
        self.assertLessEqual(len(self.m.eco.organisms), 4, "room for a quarter at first")
        self.m.eco.plant((7, 0), DRONE, 1.0, 600.0)             # planting by hand still works
        self.m.eco.plant((7, 1), DRONE, 1.0, 600.0)
        self.advance(5.0, dt=0.1)
        self.assertGreaterEqual(len(self.m.eco.organisms), 5, "what you plant stays")
        self.advance(15.0, dt=0.1)
        self.assertAlmostEqual(self.m.build_level(self.clock.t), 0.5, delta=0.03)
        self.advance(61.0, dt=0.1)
        self.assertEqual(self.m.build_level(self.clock.t), 1.0)
        if o.id in self.m.eco.organisms:
            self.assertGreater(self.m.voices._values(o)["rate"], calm_rate)

    def test_a_preset_or_an_empty_field_builds_up_again(self):
        self.s.set_from_screen("mycelium.buildup", 1.0)
        self.m.eco.plant((3, 3), DRONE, 0.8, 600.0)
        self.advance(70.0, dt=0.1)
        self.assertEqual(self.m.build_level(self.clock.t), 1.0)
        self.m.use_samples({})                                  # what a preset recall does
        self.advance(0.2)
        self.assertLess(self.m.build_level(self.clock.t), 0.05)
        self.advance(70.0, dt=0.1)
        for oid in list(self.m.eco.organisms):
            self.m.eco.remove(oid)
        self.advance(0.2)
        self.m.eco.plant((3, 3), DRONE, 0.8, 600.0)
        self.advance(0.2)
        self.assertLess(self.m.build_level(self.clock.t), 0.05, "empty field: again")


if __name__ == "__main__":
    unittest.main()
