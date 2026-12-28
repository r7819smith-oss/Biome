"""MYCELIUM second growth, SG-B: Contest (Roy's dice-roll idea), and the Off/On
switches for Movement and Contest."""

import random
import unittest
from collections import Counter

from biome.core.parameters import build_parameters
from biome.core.session import PlaySession, load_mapping
from biome.hal.controllers import load_profiles
from biome.hal.midi import MidiManager
from biome.instruments.ecosystem import CONVERT_S, MAX_CONVERTING, Ecosystem
from biome.instruments.mycelium import Mycelium
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_session import FakeEngine


def grown(eco, cell, species, energy=0.9):
    o = eco.plant(cell, species, energy, 10000.0)
    o.age = 3000.0
    return o


class ContestTests(unittest.TestCase):
    def run_for(self, eco, seconds, dt=0.05, **kw):
        for _ in range(int(seconds / dt)):
            eco.step(dt, **kw)

    def test_no_contests_at_zero(self):
        eco = Ecosystem(random.Random(1))
        grown(eco, (3, 3), 0), grown(eco, (4, 3), 1)
        self.run_for(eco, 300, contest=0.0)
        self.assertEqual(eco.contests, 0)
        self.assertEqual(sorted(o.species for o in eco.organisms.values()), [0, 1])

    def test_loser_converts_slowly_and_keeps_its_place(self):
        eco = Ecosystem(random.Random(2))
        a, b = grown(eco, (3, 3), 0), grown(eco, (4, 3), 4)
        while a.was is None and b.was is None:
            eco.step(0.05, contest=1.0)
        loser = a if a.was is not None else b
        winner = b if loser is a else a
        self.assertEqual(loser.species, winner.species)
        self.assertEqual(loser.cell, (3, 3) if loser is a else (4, 3))
        self.assertLess(loser.converting, 0.1)
        self.run_for(eco, CONVERT_S / 2, contest=0.0)
        self.assertAlmostEqual(loser.converting, 0.5, delta=0.05)
        self.run_for(eco, CONVERT_S / 2 + 0.2, contest=0.0)
        self.assertIsNone(loser.converting)
        self.assertEqual(eco.conversions, 1)

    def test_roughly_once_per_pair_every_30_s_at_half(self):
        eco = Ecosystem(random.Random(3))
        a, b = grown(eco, (3, 3), 0), grown(eco, (4, 3), 1)
        a.frozen = b.frozen = False
        rolls = 0
        for _ in range(int(600 / 0.05)):
            eco.step(0.05, contest=0.5)
            for o in (a, b):                 # undo any conversion, to keep rolling
                if o.was is not None:
                    o.species, o.was, o.converted = o.was, None, 0.0
        self.assertTrue(10 <= eco.contests <= 35, eco.contests)

    def test_fair_dice(self):
        """No species is favoured: over many contests each wins about as often."""
        wins = Counter()
        for seed in range(400):
            eco = Ecosystem(random.Random(seed))
            a, b = grown(eco, (3, 3), seed % 5), grown(eco, (4, 3), (seed + 1 + seed // 5) % 5)
            if a.species == b.species:
                continue
            while a.was is None and b.was is None:
                eco.step(0.1, contest=1.0)
            wins[a.species if b.was is not None else b.species] += 1
        counts = [wins[s] for s in range(5)]
        self.assertGreater(min(counts), 0.5 * max(counts), counts)

    def test_frozen_and_seedlings_take_no_part(self):
        eco = Ecosystem(random.Random(4))
        a, b = grown(eco, (3, 3), 0), grown(eco, (4, 3), 1)
        c = eco.plant((5, 4), 2, 0.9, 10000.0)       # young: still a seedling for a while
        a.frozen = True
        c.seedling, c.vigour = True, 1.2
        self.run_for(eco, 120, contest=1.0)
        self.assertEqual(eco.contests, 0)

    def test_allies_add_to_a_side(self):
        """Roy, 2026-12-04: two orange against one green should count."""
        wins = Counter()
        for seed in range(300):
            eco = Ecosystem(random.Random(seed))
            g = grown(eco, (3, 3), 0)                     # one Drone
            p1, p2 = grown(eco, (4, 3), 2), grown(eco, (4, 4), 2)   # two Plucks, touching it
            while not eco.results:
                eco.step(0.1, contest=1.0)
            sides, lost = eco.results[0]
            if lost is None:
                continue
            wins[sides[0][0]] += 1
            pluck = next(s for s in sides if s[0] == 2)
            self.assertEqual(pluck[2], 2, "both Plucks are on one side")
        self.assertGreater(wins[2], 1.3 * wins[0], wins)

    def test_three_species_fight_each_other(self):
        eco = Ecosystem(random.Random(7))
        grown(eco, (3, 3), 0), grown(eco, (4, 3), 1), grown(eco, (3, 4), 2)
        seen = Counter()
        for _ in range(4000):
            eco.step(0.1, contest=1.0)
            for sides, lost in eco.results:
                if len(sides) == 3 and lost:
                    lowest = {sp for sp, roll, _ in sides if roll == sides[-1][1]}
                    self.assertTrue(all(eco.organisms[i].was in lowest for i in lost))
                    seen[sides[0][0]] += 1
            eco.results.clear()
            for o in eco.organisms.values():              # undo, to keep all three fighting
                if o.was is not None:
                    o.species, o.was, o.converted = o.was, None, 0.0
        self.assertEqual(len(seen), 3, f"each species won some three-way fights: {seen}")

    def test_bounded_conversions(self):
        eco = Ecosystem(random.Random(5))
        for x in range(4):
            for y in range(4):
                grown(eco, (x * 2 % 8, y * 2 % 8 if x % 2 else y), (x + y) % 5)
        for _ in range(2000):
            eco.step(0.05, contest=1.0, limit=16)
            self.assertLessEqual(sum(o.was is not None for o in eco.organisms.values()),
                                 MAX_CONVERTING)


class SoundAndSwitchTests(unittest.TestCase):
    def setUp(self):
        self.t = 100.0
        midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        midi.poll(force=True)
        self.engine = FakeEngine()
        self.s = PlaySession(self.engine, midi, build_parameters(Mycelium, -18.0),
                             load_mapping("mycelium"), Mycelium, clock=lambda: self.t)
        for e in midi.drain():
            self.s.handle(e)
        self.m = self.s.instrument
        self.s.params["mycelium.warmth"].set(0.0)      # 0.12.0a4: Warmth now defaults to 1; these tests are about the plain (lite) voices

    def tick(self, seconds, dt=0.05):
        for _ in range(int(seconds / dt)):
            self.t += dt
            self.s.tick()

    def test_conversion_crossfades_the_voice(self):
        eco = self.m.eco
        a = grown(eco, (3, 3), 0)
        self.tick(0.2)
        on_before = len(self.engine.of("synth_on"))
        a.was, a.species = 0, 1                      # as if it lost to a Mist
        self.tick(0.2)
        ons = self.engine.of("synth_on")[on_before:]
        self.assertEqual([c[2] for c in ons], ["biome_myc_mist_lite"])
        self.assertEqual(ons[0][3].get("attack"), 8.0)
        self.assertTrue(any(r[2] == 8.0 for r in self.engine.of("synth_release")))
        v = self.m.visual_state()
        self.assertIn(a.id, v["converting"])

    def test_contests_are_reported(self):
        """Roy, 2026-12-04: make it clear when a fight is happening."""
        log = []
        self.s.log = log.append
        eco = self.m.eco
        grown(eco, (3, 3), 0), grown(eco, (4, 3), 4)
        self.s.params["mycelium.contest"].set(1.0)
        eco.rng = random.Random(5)
        for _ in range(4000):
            if any(o.was is not None for o in eco.organisms.values()):
                break
            self.tick(0.1)
        lines = [m for m in log if m.startswith("Contest:")]
        self.assertTrue(lines and " vs " in lines[-1] and " becomes " in lines[-1], lines)
        fights = self.m.visual_state()["fights"]
        self.assertTrue(any(" beat " in f and "turning" in f for f in fights), fights)
        self.assertTrue(fights[-1].startswith("Contests so far"))
        eco.results.append((((1, 7, 1), (2, 7, 1)), None))   # a tie
        self.tick(0.2)
        self.assertIn("A tie at the top", log[-1])
        self.assertTrue(any(f.endswith(": tie") for f in self.m.visual_state()["fights"]))

    def test_switches_turn_movement_and_contest_off(self):
        p = self.s.params
        self.assertEqual((p["mycelium.movement_on"].value, p["mycelium.contest_on"].value), (1, 1))
        self.assertEqual(p["mycelium.contest_on"].value_text(), "On")
        self.s.set_from_screen("mycelium.movement_on", 0)
        self.s.set_from_screen("mycelium.contest_on", 0)
        p["mycelium.movement"].value = 1.0
        p["mycelium.contest"].value = 1.0
        eco = self.m.eco
        grown(eco, (3, 3), 0), grown(eco, (4, 3), 1)
        self.tick(120, dt=0.1)
        self.assertEqual((eco.moved_count, eco.contests), (0, 0))
        self.assertEqual(p["mycelium.contest_on"].value_text(), "Off")


if __name__ == "__main__":
    unittest.main()
