"""Milestone 2A: MYCELIUM's ecosystem without sound: organisms live, grow, age and die;
planting, selecting, pressure, long-press removal, freezing; lights and picture.
Fake engine and hardware."""

import os
import random
import time
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from biome.config import load_config
from biome.core.control import ControlThread
from biome.core.parameters import build_parameters
from biome.core.session import PlaySession
from legacy_lcxl import legacy_mapping as load_mapping
from biome.hal.events import ControlEvent
from biome.hal.controllers import load_profiles
from biome.hal.midi import MidiManager
from biome.instruments import INSTRUMENTS
from biome.instruments.ecosystem import MAX_ORGANISMS, MAX_RESIDUES, SPECIES, Ecosystem
from biome.instruments.mycelium import LONG_PRESS_S, SPECIES_LED, Mycelium
from biome.instruments.mycelium_sound import octave_shift
from test_gui import HAVE_QT, wait_for
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_session import FakeEngine

LPP = "Launchpad Pro MK3"


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


class EcosystemTests(unittest.TestCase):
    def setUp(self):
        self.eco = Ecosystem(random.Random(1))

    def run_for(self, seconds, dt=0.05, **kw):
        for _ in range(int(seconds / dt)):
            self.eco.step(dt, **kw)

    def test_spores_regrow_a_field_that_is_dying_out(self):
        """2G: left alone, a field must not simply die out (60-minute autonomous test)."""
        self.eco.plant((3, 3), 2, 0.6, 20.0)
        self.run_for(30, resources=0.0, lifespan=20.0)   # it lives and dies naturally
        self.assertEqual(len(self.eco.spores), 1)
        self.run_for(120, resources=1.0, lifespan=20.0)
        self.assertGreater(self.eco.sprouted, 0)
        self.assertTrue(all(o.species == 2 for o in self.eco.organisms.values()))

    def test_no_spores_without_resources_or_after_pruning_or_all_off(self):
        self.eco.plant((3, 3), 2, 0.6, 20.0)
        self.run_for(30, resources=0.0, lifespan=20.0)
        self.run_for(120, resources=0.0, lifespan=20.0)
        self.assertEqual(self.eco.sprouted, 0, "resources 0: nothing sprouts")
        o = self.eco.plant((5, 5), 0, 0.6, 60.0)
        self.eco.remove(o.id)                            # removed by the player
        self.assertEqual(len(self.eco.spores), 1, "pruning leaves no spore")
        self.eco.clear()
        self.assertEqual(self.eco.spores, [], "all notes off: the field stays empty")

    def test_an_organism_grows_ages_and_dies_leaving_a_residue(self):
        o = self.eco.plant((3, 4), 0, 0.4, 60)
        self.run_for(o.lifespan * 0.25)
        self.assertGreater(o.energy, 0.8, "grows while young")
        peak = o.energy
        self.run_for(o.lifespan * 0.4)
        self.assertLess(o.energy, peak, "slowly declines in middle age")
        self.run_for(o.lifespan * 0.4)
        self.assertNotIn(o.id, self.eco.organisms, "dies by the end of its lifespan")
        self.assertEqual(len(self.eco.residues), 1)
        self.run_for(5)
        self.assertEqual(self.eco.residues, [], "the residue fades away")

    def test_growth_rate_speeds_up_life(self):
        slow, fast = Ecosystem(random.Random(2)), Ecosystem(random.Random(2))
        a = slow.plant((0, 0), 0, 0.3, 100)
        b = fast.plant((0, 0), 0, 0.3, 100)
        for _ in range(100):
            slow.step(0.05, growth=0.5)
            fast.step(0.05, growth=3.0)
        self.assertGreater(b.energy, a.energy)

    def test_feeding_and_freezing(self):
        o = self.eco.plant((1, 1), 2, 0.3, 30)
        p = self.eco.plant((2, 2), 2, 0.3, 30)
        o.feed = 1.0
        self.run_for(10)
        self.assertGreater(o.energy, p.energy)
        p.frozen = True
        energy, age = p.energy, p.age
        self.run_for(100)
        self.assertIn(p.id, self.eco.organisms, "frozen organisms do not die")
        self.assertEqual((p.energy, p.age), (energy, age))
        self.assertNotIn(o.id, self.eco.organisms)

    def test_population_and_residues_are_bounded(self):
        for i in range(64):
            self.eco.plant((i % 8, i // 8), i % 3, 0.5, 100)
        self.assertEqual(len(self.eco.organisms), MAX_ORGANISMS)
        self.assertIsNone(self.eco.plant((7, 7), 0, 0.5, 100))
        self.eco.clear()
        self.assertEqual(len(self.eco.residues), MAX_RESIDUES)

    def test_lowering_the_limit_withers_the_weakest_gradually(self):
        for i in range(10):
            o = self.eco.plant((i % 8, i // 8), 0, 0.2 + i * 0.05, 1000)
        weakest = min(self.eco.organisms.values(), key=lambda o: o.energy).id
        self.eco.step(0.05, limit=6)
        self.assertEqual(len(self.eco.organisms), 9, "one at a time")
        self.assertNotIn(weakest, self.eco.organisms)
        self.run_for(5, limit=6)
        self.assertEqual(len(self.eco.organisms), 6)

    def test_a_long_stall_does_not_age_everything_at_once(self):
        o = self.eco.plant((0, 0), 0, 0.5, 20)
        self.eco.step(60)
        self.assertIn(o.id, self.eco.organisms)

    def test_state_round_trip(self):
        self.eco.plant((1, 2), 1, 0.5, 50).frozen = True
        self.eco.plant((5, 6), 2, 0.7, 80)
        other = Ecosystem(random.Random(3))
        other.restore(self.eco.save())
        self.assertEqual(sorted((o.cell, o.species, o.frozen) for o in other.organisms.values()),
                         [((1, 2), 1, True), ((5, 6), 2, False)])
        other.restore({"organisms": [{"species": "x"}, {"bad": 1}]})
        self.assertEqual(other.organisms, {}, "damaged entries are skipped")


class MyceliumTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        self.midi.poll(force=True)
        self.engine = FakeEngine()
        self.s = PlaySession(self.engine, self.midi, build_parameters(Mycelium, -18.0),
                             load_mapping("mycelium"), Mycelium, clock=self.clock)
        for e in self.midi.drain():
            self.s.handle(e)
        self.m = self.s.instrument

    def pad(self, x, y, kind="press", value=100):
        self.s.handle(ControlEvent(LPP, kind, "pad", value, x, y))

    def button(self, control, pressed=True):
        self.s.handle(ControlEvent(LPP, "press" if pressed else "release", control,
                                   1 if pressed else 0))

    def advance(self, seconds, dt=0.01):
        for _ in range(int(seconds / dt)):
            self.clock.t += dt
            self.s.tick()

    def test_registered_with_its_mapping(self):
        self.assertIs(INSTRUMENTS["mycelium"], Mycelium)
        self.assertTrue(Mycelium.available)
        r = self.s.instrument.resolve                # SG-C: strips stand for their species
        params = {r(a["parameter"]) for a in self.s.mapping["encoders"]["assign"]}
        # 2G (Roy): one strip per species, then three ecosystem strips.
        # 0.4.2 (Roy's choice): each voice's own knobs (Spore not on a strip by default)
        species = {"mycelium.motion_drone", "mycelium.shimmer_drone", "mycelium.sub_drone",
                   "mycelium.motion_mist", "mycelium.air_mist", "mycelium.focus_mist",
                   "mycelium.pluck_density", "mycelium.ring_pluck", "mycelium.body_pluck",
                   "mycelium.pulse_chaos", "mycelium.gate_pulse", "mycelium.swing_pulse",
                   "mycelium.motion_bloom", "mycelium.chord_bloom", "mycelium.unfold_bloom"}
        self.assertEqual(params, species | {"mycelium." + n for n in (
            "growth", "population", "spread", "mutation", "lifespan", "resources", "harmony",
            "tempo", "movement")})       # SG-A: Movement in place of Key
        faders = {r(a["parameter"]) for a in self.s.mapping["faders"]["assign"]}
        self.assertEqual(faders, {f"mycelium.level_{s}" for s in SPECIES[:5]} | {"fx.delay", "fx.reverb", "master.volume"})
        strips = {(a["strip"], a["row"]): a for a in self.s.mapping["encoders"]["assign"]}
        for i, s in enumerate(SPECIES[:5]):     # each species strip lit in its colour
            for row in (1, 2, 3):
                self.assertEqual(self.s.instrument.control_species(r(strips[(i + 1, row)]["parameter"])), i)
                self.assertEqual(tuple(strips[(i + 1, row)]["colour"]), SPECIES_LED[i])

    def test_press_plants_and_selects_and_harder_press_gives_more_energy(self):
        self.pad(1, 1, value=127)
        self.pad(1, 1, "release")
        self.pad(2, 2, value=10)
        self.pad(2, 2, "release")
        strong, weak = self.m.eco.at((1, 1)), self.m.eco.at((2, 2))
        self.assertGreater(strong.energy, weak.energy)
        self.assertEqual(self.m.selected, weak.id)
        self.pad(1, 1)
        self.pad(1, 1, "release")
        self.assertEqual(self.m.selected, strong.id, "press an organism to select it")
        self.assertEqual(self.m.sounding, 2)

    def test_long_press_removes_but_planting_press_does_not(self):
        self.pad(4, 4)
        self.advance(LONG_PRESS_S + 0.2)
        self.assertIsNotNone(self.m.eco.at((4, 4)), "holding the planting press keeps it")
        self.pad(4, 4, "release")
        self.pad(4, 4)
        self.advance(LONG_PRESS_S / 2)
        self.assertIsNotNone(self.m.eco.at((4, 4)))
        self.advance(LONG_PRESS_S)
        self.assertIsNone(self.m.eco.at((4, 4)))
        self.pad(4, 4, "release")
        self.assertEqual(len(self.m.eco.residues), 1)

    def test_pressure_feeds_the_pressed_organism(self):
        self.pad(0, 0, value=40)
        self.pad(0, 0, "release")
        self.pad(6, 6, value=40)
        self.s.handle(ControlEvent(LPP, "pressure", "pad", 127, 6, 6))
        self.advance(0.5)
        self.assertEqual(self.m.eco.at((6, 6)).feed, 1.0)
        self.pad(6, 6, "release")
        self.assertEqual(self.m.eco.at((6, 6)).feed, 0.0, "feeding stops on release")
        self.assertGreater(self.m.eco.at((6, 6)).energy, self.m.eco.at((0, 0)).energy)

    def test_modifier_freezes_and_species_buttons_choose(self):
        self.button("track_select_2")                      # Mist
        self.assertEqual(self.s.params.value("mycelium.species"), 1)
        self.assertEqual(self.s.params["mycelium.species"].display(), "Plant species Mist")
        self.pad(3, 3)
        self.pad(3, 3, "release")
        o = self.m.eco.at((3, 3))
        self.assertEqual(o.species, 1)
        self.button("corner_top_left")
        self.pad(3, 3)
        self.pad(3, 3, "release")
        self.button("corner_top_left", False)
        self.assertTrue(o.frozen)
        self.pad(5, 5)                                     # modifier up: plants again
        self.assertIsNotNone(self.m.eco.at((5, 5)))

    def test_clear_duplicate_and_the_left_column(self):
        """Launchpad layout v2 (Roy, 2026-12-04, 0.3.11)."""
        self.pad(3, 3)
        self.pad(3, 3, "release")
        o = self.m.eco.at((3, 3))
        self.button("left_4")                              # Duplicate held
        self.pad(3, 3)
        self.pad(3, 3, "release")
        self.button("left_4", False)
        copies = [c for c in self.m.eco.organisms.values() if c is not o]
        self.assertEqual(len(copies), 1)
        self.assertEqual(copies[0].species, o.species)
        self.assertEqual(max(abs(copies[0].cell[0] - 3), abs(copies[0].cell[1] - 3)), 1)
        self.button("left_3")                              # Clear held
        self.pad(3, 3)
        self.pad(3, 3, "release")
        self.button("left_3", False)
        self.assertIsNone(self.m.eco.at((3, 3)), "removed at once")
        self.assertEqual(len(self.m.eco.organisms), 1)
        scale, key = (self.s.params.value(p) for p in ("mycelium.scale", "mycelium.key"))
        self.button("left_5")                              # Quantise: scale
        self.button("left_5", False)
        self.assertNotEqual(self.s.params.value("mycelium.scale"), scale)
        self.button("corner_top_left")                     # Shift + Quantise: key
        self.button("left_5")
        self.button("left_5", False)
        self.button("corner_top_left", False)
        self.assertNotEqual(self.s.params.value("mycelium.key"), key)
        self.button("left_7")                              # Play: pause
        self.assertTrue(self.m.paused)
        self.button("left_7", False)
        self.button("left_6")                              # Fixed Length: thin out
        self.assertEqual(len(self.m.eco.organisms), 0)

    def test_leds_show_species_energy_and_buttons(self):
        driver = self.midi.driver(LPP)
        self.button("track_select_3")                      # Pluck
        self.pad(2, 5, value=127)
        leds = self.s.desired_leds(LPP)
        r, g, b = leds[driver.led_index("pad", 2, 5)]
        self.assertGreater(r, g)                           # amber
        self.assertEqual(leds[driver.led_index("pad", 0, 0)], (0, 0, 0), "empty cells dark")
        self.assertEqual(leds[driver.led_index("track_select_3")], (127, 60, 8), "current species bright")
        self.assertLess(sum(leds[driver.led_index("track_select_1")]), 40, "others dim")
        self.assertLess(sum(leds[driver.led_index("corner_top_left")]), 80, "modifier dim until held")

    def test_screen_touches(self):
        self.s.touch("pad", (1, 6, True))
        self.s.touch("pad", (1, 6, False))
        o = self.m.eco.at((1, 6))
        self.assertIsNotNone(o)
        self.s.touch("freeze", True)
        self.assertTrue(o.frozen)
        vs = self.m.visual_state()
        self.assertEqual(vs["population"], 1)
        self.assertEqual(vs["info"][0], "Drone")
        self.assertTrue(vs["info"][4])

    def test_all_off_clears_the_field(self):
        for x in range(4):
            self.pad(x, 0)
            self.pad(x, 0, "release")
        self.s.all_off()
        self.assertEqual(self.m.eco.organisms, {})

    def test_ecosystem_runs_on_its_own(self):
        self.s.set_from_screen("mycelium.lifespan", 20)
        self.s.set_from_screen("mycelium.spread", 0)
        self.s.set_from_screen("mycelium.resources", 0)     # no spores sprouting (2G)
        for x in range(5):
            self.pad(x, 7)
            self.pad(x, 7, "release")
        self.advance(40, dt=0.02)
        self.assertEqual(self.m.eco.organisms, {}, "they all lived and died")
        self.assertEqual(self.m.eco.died, 5)


class EffectsTests(unittest.TestCase):
    """2E: shared reverb and delay, with sends per instrument."""

    def make(self):
        from biome.instruments import INSTRUMENTS
        midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        midi.poll(force=True)
        clock = Clock()
        engine = FakeEngine()
        s = PlaySession(engine, midi, build_parameters(Mycelium, -18.0), load_mapping("mycelium"),
                        Mycelium, clock=clock, choices=list(INSTRUMENTS.values()), switch_fade_s=0.5)
        return s, engine, clock

    def test_picture_shows_the_environment(self):
        s, engine, clock = self.make()
        s.instrument.params["mycelium.resources"].set(0.2)
        s.instrument.params["fx.reverb"].set(0.6)
        v = s.instrument.visual_state()
        self.assertEqual(v["resources"], 0.2)
        self.assertEqual(v["space"], 0.6)

    def test_sends_follow_the_instrument_and_are_kept_per_instrument(self):
        s, engine, clock = self.make()
        self.assertEqual(engine.effects["reverb"], 0.35, "MYCELIUM's default space")
        for pos in (44, 46, 70):                    # fader 7, reverb send (2G): take over, raise
            s.handle(ControlEvent("Launch Control XL 3", "position", "fader", pos, 6))
        for _ in range(30):
            clock.t += 0.01
            s.tick()
        self.assertGreater(engine.effects["reverb"], 0.35)
        mine = engine.effects["reverb"]
        s.select("test_voice")
        for _ in range(100):
            clock.t += 0.01
            s.tick()
        self.assertEqual(s.instrument.id, "test_voice")
        self.assertEqual((engine.effects["reverb"], engine.effects["delay"]), (0.0, 0.0),
                         "the test voice stays dry")
        s.select("mycelium")
        for _ in range(100):
            clock.t += 0.01
            s.tick()
        self.assertEqual(engine.effects["reverb"], mine, "kept while away")

    def test_effects_are_part_of_presets_and_restored_after_audio_restart(self):
        s, engine, clock = self.make()
        self.assertIn("fx.reverb", s.instrument_values())
        s.apply_values({"fx.reverb": 0.9, "fx.delay_time": 1.2})
        self.assertEqual(engine.effects["reverb"], 0.9)
        self.assertEqual(engine.effects["time"], 1.2)
        new = FakeEngine()
        s.engine_replaced(new)
        self.assertEqual(new.effects["reverb"], 0.9)

    def test_engine_clamps_effects(self):
        from biome.engine.engine import AudioEngine
        engine = AudioEngine.__new__(AudioEngine)
        engine.client, engine.fx_node = None, None
        engine.fx = {"reverb": 0.0, "delay": 0.0, "size": 0.75, "time": 0.45, "feedback": 0.4}
        engine.set_effects({"feedback": 5, "time": 99, "reverb": -1, "nonsense": 3})
        args = dict(zip(engine._fx_args()[::2], engine._fx_args()[1::2]))
        self.assertEqual((args["feedback"], args["time"], args["reverb"]), (0.85, 2.0, 0.0))
        self.assertNotIn("nonsense", args)


class InteractionTests(unittest.TestCase):
    """2C: spreading (Roy's fungal idea), mutation, harmonising, crowding."""

    def grown(self, eco, cell, species=0):
        o = eco.plant(cell, species, 0.9, 1000)
        o.age, o.energy = o.lifespan * 0.4, 0.95
        return o

    def test_a_grown_organism_spreads_weaker_copies_to_its_neighbours(self):
        eco = Ecosystem(random.Random(4))
        parent = self.grown(eco, (3, 3))
        for _ in range(int(120 / 0.05)):
            parent.energy = 0.95                         # keep the parent healthy
            eco.step(0.05, spread=1.0, mutation=0.3)
        self.assertGreater(eco.spread_count, 2)
        for o in eco.organisms.values():
            if o is not parent and o.parent == parent.id:
                x, y = o.cell
                self.assertLessEqual(max(abs(x - 3), abs(y - 3)), 2)
        first = [o for o in eco.organisms.values() if o.parent == parent.id]
        self.assertTrue(first, "children nearby")

    def test_seedlings_start_weak_and_some_fail(self):
        eco = Ecosystem(random.Random(5))
        parent = self.grown(eco, (0, 0))
        parent.frozen = True                             # stays as it is throughout
        taken = failed = 0
        for i in range(200):
            child = eco._seed(parent, (4, 4), 0.8, 40)
            self.assertLess(child.energy, parent.energy)
            self.assertTrue(child.seedling)
            parent.energy = 0.95
            while child.id in eco.organisms and child.seedling:
                eco.step(0.25)
            if child.id in eco.organisms:
                taken += 1
                eco.remove(child.id, residue=False)
            else:
                failed += 1
        self.assertGreater(taken, 20)
        self.assertGreater(failed, 10, "some seedlings do not take hold")

    def test_spreading_respects_the_limit_frozen_and_species_mutation(self):
        eco = Ecosystem(random.Random(6))
        a = self.grown(eco, (1, 1))
        b = self.grown(eco, (6, 6))
        b.frozen = True
        for _ in range(int(300 / 0.05)):
            for o in (a, b):
                o.energy = 0.95
            eco.step(0.05, spread=1.0, mutation=1.0, limit=6)
            self.assertLessEqual(len(eco.organisms), 6)
        self.assertFalse([o for o in eco.organisms.values() if o.parent == b.id],
                         "a frozen organism does not spread")
        eco2 = Ecosystem(random.Random(7))
        p = self.grown(eco2, (0, 0))
        species = {eco2._seed(p, (1, 1), 1.0, 40).species for _ in range(200)
                   if not eco2.organisms.pop(eco2._next_id - 1, None) is None or True}
        self.assertGreater(len(species), 1, "high mutation sometimes changes species")

    def test_harmony_pulls_tuning_in(self):
        eco = Ecosystem(random.Random(8))
        a, b = self.grown(eco, (2, 2)), self.grown(eco, (3, 2))
        a.detune, b.detune = 30.0, -20.0
        for _ in range(int(60 / 0.05)):
            eco.step(0.05, harmony=1.0)
            a.energy = b.energy = 0.9
        self.assertLess(abs(a.detune), 5)
        self.assertLess(abs(b.detune), 5)

    def test_crowding_drains_and_resources_soften_it(self):
        def run(resources):
            eco = Ecosystem(random.Random(9))
            for x in range(3):
                for y in range(3):
                    self.grown(eco, (x, y))
            centre = eco.at((1, 1))
            for _ in range(int(10 / 0.05)):
                eco.step(0.05, resources=resources)
            return centre.energy
        self.assertLess(run(0.0), run(1.0))


class SoundTests(unittest.TestCase):
    """2B: one synth per organism, following the ecosystem."""

    setUp = MyceliumTests.setUp
    pad = MyceliumTests.pad
    button = MyceliumTests.button
    advance = MyceliumTests.advance

    def tap(self, x, y, value=100):
        self.pad(x, y, value=value)
        self.pad(x, y, "release")

    def test_pitch_from_column_and_row(self):
        from biome.instruments.mycelium_sound import note_to_hz, pitch_hz
        d2 = note_to_hz(38)
        self.assertAlmostEqual(pitch_hz(0, 7, 2, 0), d2)                 # bottom-left: D2
        self.assertAlmostEqual(pitch_hz(1, 7, 2, 0), note_to_hz(41))     # F, minor pentatonic
        self.assertAlmostEqual(pitch_hz(5, 7, 2, 0), note_to_hz(50))     # D an octave up
        self.assertAlmostEqual(pitch_hz(0, 6, 2, 0), note_to_hz(43))     # one row up: 2 notes
        self.assertAlmostEqual(pitch_hz(0, 7, 2, 3), note_to_hz(26) * 2)  # harmonic series
        for x in range(8):
            for y in range(8):
                for scale in range(4):
                    self.assertLessEqual(pitch_hz(x, y, 11, scale), 2000.0)

    def test_warmth_reaches_drone_mist_and_bloom_only(self):
        """0.10.4 MY-T1 / 0.10.5a2: Warmth defaults to 0, where those three voices use their plain
        (lite) synths without the setting; above 0 they swap to the full synths, which carry it;
        no other voice ever gets it."""
        from biome.instruments.mycelium import SPECIES
        self.assertEqual(self.s.params.value("mycelium.warmth"), 0.5)      # 0.12.0a5: Roy's default is half Warmth
        self.s.set_from_screen("mycelium.warmth", 0.0)                       # these steps are about the plain voices
        self.assertIn("mycelium.warmth", type(self.m).SOUND_CONTROLS)
        # no contests or movement: they convert organisms at random and made this test flaky
        self.s.set_from_screen("mycelium.contest_on", 0)
        self.s.set_from_screen("mycelium.movement_on", 0)
        for i, name in enumerate(SPECIES):
            self.s.set_from_screen("mycelium.species", i)
            self.tap(i, 7 - (i % 4))
        self.advance(0.5)
        started = {c[2]: c[3] for c in self.engine.of("synth_on")}
        for name in ("drone", "mist", "bloom"):
            self.assertIn(f"biome_myc_{name}_lite", started)
            self.assertNotIn(f"biome_myc_{name}", started)
            self.assertNotIn("warm", started[f"biome_myc_{name}_lite"])
        self.engine.calls.clear()
        self.s.set_from_screen("mycelium.warmth", 0.8)
        self.advance(3.0)
        full = {c[2]: c[3] for c in self.engine.of("synth_on")}
        for name in ("drone", "mist", "bloom"):
            self.assertEqual(full[f"biome_myc_{name}_warm"]["warm"], 0.8, name)
            self.assertNotIn("hum", full[f"biome_myc_{name}_warm"])
        self.assertTrue(self.engine.of("synth_release"), "the plain voices fade out")
        self.engine.calls.clear()
        self.s.set_from_screen("mycelium.hum", 0.4)          # a Layer on: the full voices
        self.advance(3.0)
        layered = {c[2]: c[3] for c in self.engine.of("synth_on")}
        for name in ("drone", "mist", "bloom"):
            self.assertEqual(layered[f"biome_myc_{name}"]["warm"], 0.8, name)
            self.assertIn("hum", layered[f"biome_myc_{name}"])
        self.s.set_from_screen("mycelium.hum", 0.0)
        for synth, args in list(started.items()) + list(full.items()) + list(layered.items()):
            if not synth.startswith(("biome_myc_drone", "biome_myc_mist", "biome_myc_bloom")):
                self.assertNotIn("warm", args, synth)
        self.advance(3.0)
        self.engine.calls.clear()
        self.s.set_from_screen("mycelium.warmth", 0.0)       # and back to the plain voices
        self.advance(3.0)
        back = {c[2] for c in self.engine.of("synth_on")}
        self.assertIn("biome_myc_drone_lite", back)

    def test_every_param_sent_to_a_synth_is_in_the_engine_ranges(self):
        """0.10.4a2: the real engine raised KeyError 'warm' because the fake engine does not
        check names. Every parameter MYCELIUM sends, for every voice and in grain mode, must
        be one the engine knows (and the other way round for Warmth)."""
        from biome.engine.engine import AudioEngine
        from biome.instruments.mycelium import SPECIES
        self.s.set_from_screen("mycelium.warmth", 0.5)
        for pid in ("hum", "mist_body", "haze", "grit", "grain_shape", "grain_hold",
                    "grain_drift", "grain_pair", "shared_bloom", "texture"):   # MY-T2, T3a, T3b
            self.s.set_from_screen(f"mycelium.{pid}", 1 if pid in ("grain_hold", "grain_pair") else 0.6)
        for x, y in ((0, 0), (1, 0), (0, 1), (1, 1)):             # a cluster: a wash starts too
            self.m.eco.plant((x, y), 0, 0.8, 60.0)
        for grains in (0, 1):
            for i, name in enumerate(SPECIES):
                if name != "spore":
                    self.s.set_from_screen(f"mycelium.grains_{name}", grains)
                self.s.set_from_screen("mycelium.species", i)
                self.tap(i, 6 - (i % 3))
            self.advance(1.0)
        calls = self.engine.of("synth_on")
        self.assertGreaterEqual(len({c[2] for c in calls}), 6)
        for c in calls:
            ranges = AudioEngine.INSTRUMENT_SYNTHS[c[2]]
            for key in c[3]:
                self.assertIn(key, ranges, f"{c[2]} is sent '{key}' but the engine has no range for it")
            AudioEngine._synth_args(AudioEngine, c[2], c[3])      # the real check, as the engine does it

    def test_layers_default_to_zero_and_the_hum_budget_holds(self):
        """0.10.5 MY-T2: Hum, Mist body, Haze and Grit start at 0; at most HUM_MAX organisms
        carry a Hum layer; a Mist that starts while the computer is busy gets no second band."""
        from biome.instruments.mycelium import SPECIES
        from biome.instruments.mycelium_sound import HUM_MAX
        for pid in ("hum", "mist_body", "haze", "grit"):
            self.assertEqual(self.s.params.value(f"mycelium.{pid}"), 0.0)
        self.assertEqual(self.m.LAYER_CONTROLS[:4], ("mycelium.hum", "mycelium.mist_body",
                                                     "mycelium.haze", "mycelium.grit"))
        self.s.set_from_screen("mycelium.hum", 0.5)
        self.s.set_from_screen("mycelium.mist_body", 0.5)
        self.s.set_from_screen("mycelium.species", SPECIES.index("drone"))
        for i in range(9):
            self.tap(i % 8, 2 + i // 8 * 3)
        self.advance(1.0)
        voices = self.m.voices
        self.assertEqual(len(voices.hum_on), HUM_MAX)
        sent = [v["hum"] for _, v in voices.sent.values()]
        self.assertEqual(sum(1 for h in sent if h > 0), HUM_MAX)
        self.assertEqual(sum(1 for h in sent if h == 0), len(sent) - HUM_MAX)
        # busy computer: a new Mist gets no second band, the old one keeps it
        self.engine.dsp_avg = 70.0
        self.s.set_from_screen("mycelium.species", SPECIES.index("mist"))
        self.tap(7, 7)
        self.advance(1.0)
        mists = [oid for oid, o in self.m.eco.organisms.items() if SPECIES[o.species] == "mist"]
        self.assertTrue(mists)
        self.assertFalse(any(oid in voices.body_ok for oid in mists))
        self.engine.dsp_avg = 0.0
        self.s.set_from_screen("mycelium.species", SPECIES.index("mist"))
        self.tap(6, 6)
        self.advance(1.0)
        self.assertEqual(len(voices.body_ok), 1)

    def test_shared_bloom_washes_and_texture(self):
        """0.10.8a1 MY-T3b: no wash while Shared bloom is 0; clusters of 3 or more neighbours get
        one (at most 2, low and quiet), none below 3; a busy computer starts none; Texture lifts
        the voices' settings without moving the knobs."""
        from biome.instruments.mycelium_sound import WASH, WASH_MAX
        self.s.set_from_screen("mycelium.contest_on", 0)
        self.s.set_from_screen("mycelium.movement_on", 0)
        for cell in ((0, 0), (1, 0), (0, 1), (5, 5), (6, 5), (5, 6), (6, 6), (3, 7), (7, 0), (7, 2)):
            self.m.eco.plant(cell, 0, 0.8, 60.0)           # clusters of 3 and 4, and loners
        self.advance(1.0)
        self.assertEqual([c for c in self.engine.of("synth_on") if c[2] == WASH], [], "off by default")
        self.s.set_from_screen("mycelium.shared_bloom", 0.7)
        self.advance(1.0)
        washes = [c for c in self.engine.of("synth_on") if c[2] == WASH]
        self.assertEqual(len(washes), WASH_MAX, "the two clusters")
        for c in washes:
            self.assertLessEqual(c[3]["freq"], 220.0)
            self.assertGreaterEqual(c[3]["freq"], 40.0)
            self.assertGreater(c[3]["amp"], 0.0)
            self.assertLessEqual(c[3]["amp"], 0.05)
        self.engine.calls.clear()
        self.s.set_from_screen("mycelium.shared_bloom", 0.0)
        self.advance(1.0)
        self.assertGreaterEqual(len(self.engine.of("synth_release")), WASH_MAX, "the washes fade out")
        # a busy computer starts no new wash
        self.engine.calls.clear()
        self.engine.dsp_avg = 70.0
        self.s.set_from_screen("mycelium.shared_bloom", 0.7)
        self.advance(3.0)
        self.assertEqual([c for c in self.engine.of("synth_on") if c[2] == WASH], [])
        # Texture: the voices use their fuller versions, the knobs stay where they are
        self.engine.dsp_avg = 0.0
        self.engine.calls.clear()
        self.s.set_from_screen("mycelium.texture", 1.0)
        self.advance(3.0)
        self.assertEqual(self.s.params.value("mycelium.warmth"), 0.5)      # unchanged: the default
        self.assertEqual(self.s.params.value("mycelium.hum"), 0.0)
        drones = [c for c in self.engine.of("synth_on") if c[2] == "biome_myc_drone"]
        self.assertTrue(drones)
        self.assertEqual(drones[0][3]["warm"], 1.0)
        self.assertTrue(any(c[3]["hum"] > 0 for c in drones), "Texture lifts Hum for the budgeted voices")

    def test_each_organism_gets_a_synth_of_its_species(self):
        self.s.set_from_screen("mycelium.warmth", 0.0)       # 0.12.0a4: the default is full Warmth; this test is about the plain voices
        self.tap(0, 7)
        self.s.set_from_screen("mycelium.species", 2)
        self.tap(7, 0)
        self.advance(0.2)
        on = self.engine.of("synth_on")
        self.assertEqual([c[2] for c in on], ["biome_myc_drone_lite", "biome_myc_pluck"])
        left, right = on[0][3], on[1][3]
        self.assertLess(left["pan"], 0)
        self.assertGreater(right["pan"], 0)
        self.assertLess(left["freq"], right["freq"])
        self.assertGreater(left["attack"], right["attack"], "drones fade in slowly")

    def test_energy_changes_reach_the_synth_but_not_too_often(self):
        self.tap(3, 3, value=20)
        self.advance(10)
        sets = [c for c in self.engine.of("synth_set")]
        self.assertTrue(sets, "growing changes level and brightness")
        self.assertLessEqual(len(sets), 10 / 0.15 + 1)
        amps = [c[2]["amp"] for c in sets if "amp" in c[2]]
        self.assertGreater(amps[-1], amps[0], "louder as it grows")

    def test_death_releases_with_a_residue_and_tails_are_bounded(self):
        from biome.instruments.ecosystem import RESIDUE_S
        self.tap(2, 2)
        self.advance(0.2)
        self.pad(2, 2)
        self.advance(LONG_PRESS_S + 0.1)
        self.pad(2, 2, "release")
        self.assertEqual(self.engine.of("synth_release")[-1][2], RESIDUE_S)
        self.s.set_from_screen("mycelium.population", 16)
        for round_ in range(3):                             # many deaths in a short time
            for i in range(16):
                self.tap(i % 8, i // 8)
            self.advance(0.1)
            self.s.all_off()
            self.advance(0.1)
        self.assertLessEqual(len(self.m.voices.releasing), 16)
        self.assertLessEqual(self.m.voices.synths, 32, "16 living plus 16 fading at most")
        self.assertTrue(self.engine.of("synth_kill"), "the oldest tails were ended")

    def test_key_change_glides_every_organism(self):
        self.tap(1, 1)
        self.tap(4, 4)
        self.advance(0.2)
        before = len(self.engine.of("synth_set"))
        self.s.set_from_screen("mycelium.key", 7)
        self.advance(0.1)
        freqs = [c for c in self.engine.of("synth_set")[before:] if "freq" in c[2]]
        self.assertEqual(len(freqs), 2)

    def test_switching_away_fades_out_and_ends_everything(self):
        from biome.instruments.mycelium_sound import SWITCH_RELEASE_S
        for x in range(3):
            self.tap(x, 5)
        self.advance(0.2)
        self.m.deactivate()
        releases = self.engine.of("synth_release")
        self.assertEqual([c[2] for c in releases], [SWITCH_RELEASE_S] * 3)
        self.advance(0.5)                     # the framework still updates it during the fade
        self.assertEqual(len(self.engine.of("synth_on")), 3, "no new synths while fading out")
        self.m.release_resources()
        self.assertEqual(len(self.engine.of("synth_kill")), 3)

    def test_pluck_density_scales_pluck_rate(self):
        self.s.set_from_screen("mycelium.species", 2)
        self.tap(4, 4)
        self.advance(0.2)
        rate = self.engine.of("synth_on")[-1][3]["rate"]
        self.s.set_from_screen("mycelium.pluck_density", 2.0)
        self.advance(0.2)
        new = [c[2]["rate"] for c in self.engine.of("synth_set") if "rate" in c[2]][-1]
        self.assertGreater(new, rate * 3)

    def test_encoders_glide_and_fast_turns_are_limited(self):
        p = self.s.params["mycelium.lifespan"]
        before = p.normalized()
        self.s.handle(ControlEvent("Launch Control XL 3", "turn", "encoder", 3, 7, 0))
        self.assertAlmostEqual(p.normalized(), before, msg="not yet: it glides")
        self.advance(0.2)
        self.assertAlmostEqual(p.normalized(), before + 3 / 128, places=4)
        self.s.handle(ControlEvent("Launch Control XL 3", "turn", "encoder", 60, 7, 0))
        self.advance(0.2)
        self.assertAlmostEqual(p.normalized(), before + 7 / 128, places=4, msg="limited to 4")

    def test_species_strips_shape_each_species(self):
        """2G (Roy): motion, tone and octave per species, from that species' strip."""
        self.tap(2, 3)                                   # a Drone (the default species)
        self.advance(1.0)
        before = dict(self.engine.of("synth_on")[-1][3])
        for c in self.engine.of("synth_set"):
            before.update(c[2])
        self.s.set_from_screen("mycelium.octave_drone", 1)
        self.s.set_from_screen("mycelium.tone_drone", 1.0)
        self.s.set_from_screen("mycelium.motion_drone", 1.0)
        self.advance(0.5)
        after = dict(before)
        for c in self.engine.of("synth_set"):
            after.update(c[2])
        self.assertAlmostEqual(after["freq"], before["freq"] * 2, delta=before["freq"] * 0.01)
        self.assertGreater(after["bright"], before["bright"])
        self.assertEqual(before["motion"], 0.3)
        self.assertEqual(after["motion"], 1.0, "Motion (2G follow-up)")

    def test_neighbours_of_other_species_react(self):
        """2G follow-up (Roy): subtle reactions between neighbouring species."""
        eco = self.s.instrument.eco
        drone = eco.plant((3, 3), 0, 0.5, 120.0)
        alone = eco.reactions(drone)
        self.assertEqual(alone, (0.0, 1.0, 0.0))
        eco.plant((4, 3), 1, 0.5, 120.0)                 # a Mist: haze, darker
        eco.plant((3, 4), 4, 0.5, 120.0)                 # a Bloom: brighter, more motion
        eco.plant((2, 3), 2, 0.5, 120.0)                 # a Pluck: more active
        tone, rate, motion = eco.reactions(drone)
        self.assertAlmostEqual(tone, 0.0)                # one Mist and one Bloom cancel
        self.assertGreater(rate, 1.0)
        self.assertGreater(motion, 0.0)
        self.assertEqual(len(eco.relations()), 5, "drone with each, Bloom with Mist and Pluck")
        eco.plant((3, 2), 0, 0.5, 120.0)                 # same species: no reaction
        self.assertEqual(len(eco.relations()), 5 + 2, "the new Drone meets Mist and Pluck only")
        mist = eco.at((4, 3))
        before = mist.energy
        eco.step(1.0, growth=0.0, resources=1.0)          # Drones feed their neighbours
        self.assertGreater(mist.energy, before)
        v = self.s.instrument.visual_state()
        self.assertEqual(len(v["relations"]), 7)
        self.s.instrument.selected = mist.id
        self.assertEqual(self.s.instrument.visual_state()["near"], "brighter, more motion, fed",
                         "Mist next to the Bloom and the Drones; named on the screen")

    def test_octaves_stay_in_range_and_in_the_scale(self):
        self.assertEqual(octave_shift(100.0, 1), 200.0)
        self.assertEqual(octave_shift(65.0, -2), 65.0 / 4 * 4)    # folded back up
        self.assertEqual(octave_shift(1500.0, 2), 1500.0)         # folded back down
        for octaves in (-2, -1, 0, 1, 2):
            self.assertTrue(40.0 <= octave_shift(41.0, octaves) <= 2000.0)

    def test_strip_buttons_fade_a_species_gradually(self):
        """2G (Roy): the upper button under a strip mutes its species, never suddenly."""
        LCX = "Launch Control XL 3"
        self.tap(2, 3)                                   # a Drone
        self.advance(2.0)
        def amp():
            values = dict(self.engine.of("synth_on")[-1][3])
            for c in self.engine.of("synth_set"):
                values.update(c[2])
            return values["amp"]
        loud = amp()
        self.s.handle(ControlEvent(LCX, "press", "button_upper", 127, 0))
        self.s.handle(ControlEvent(LCX, "release", "button_upper", 0, 0))
        self.advance(1.0)
        self.assertTrue(0 < amp() < loud, "fading, not cut")
        self.advance(3.5)
        self.assertEqual(amp(), 0.0)
        self.assertEqual(len(self.s.instrument.eco.organisms), 1, "it lives on, silent")
        self.s.handle(ControlEvent(LCX, "press", "button_upper", 127, 0))
        self.advance(4.5)
        self.assertGreater(amp(), loud * 0.5, "back in")

    def test_strip_buttons_prompt_a_seed(self):
        """2G (Roy): the lower button prompts a seed of that species."""
        LCX = "Launch Control XL 3"
        eco = self.s.instrument.eco
        self.s.handle(ControlEvent(LCX, "press", "button_lower", 127, 3))     # no Pulse yet
        self.assertEqual([o.species for o in eco.organisms.values()], [3], "a new Pulse")
        parent = next(iter(eco.organisms.values()))
        parent.seedling = False
        self.s.handle(ControlEvent(LCX, "press", "button_lower", 127, 3))
        child = [o for o in eco.organisms.values() if o.id != parent.id][0]
        self.assertEqual(child.parent, parent.id, "spread from the Pulse")
        self.assertTrue(max(abs(child.x - parent.x), abs(child.y - parent.y)) <= 1)
        for _ in range(40):
            self.s.handle(ControlEvent(LCX, "press", "button_lower", 127, 3))
        self.assertLessEqual(len(eco.organisms), int(self.s.params.value("mycelium.population")))

    def test_spare_buttons_pause_scale_fade_all_and_thin_out(self):
        """2G (Roy): clear uses for the spare buttons."""
        LCX, LPP_ = "Launch Control XL 3", "Launchpad Pro MK3"
        press = lambda control, strip=None: self.s.handle(ControlEvent(LCX, "press", control, 127, strip))
        m = self.s.instrument
        self.tap(2, 3, value=30)                              # a weak Drone
        self.tap(5, 5, value=120)                             # a strong one
        self.advance(1.0)
        press("play")                                          # pause: time stands still
        ages = {o.id: o.age for o in m.eco.organisms.values()}
        self.advance(2.0)
        self.assertEqual({o.id: o.age for o in m.eco.organisms.values()}, ages)
        press("play")
        self.advance(0.5)
        self.assertTrue(all(o.age > ages[o.id] for o in m.eco.organisms.values()))
        scale = self.s.params.value("mycelium.scale")
        press("track_right")
        self.assertEqual(self.s.params.value("mycelium.scale"), scale + 1)
        press("track_left")
        press("track_left")
        self.assertEqual(self.s.params.value("mycelium.scale"), (scale - 1) % 4, "wraps round")
        press("button_upper", 5)                               # fade the whole field
        self.advance(4.5)
        self.assertEqual(m.gain, [0.0] * len(SPECIES))
        press("button_upper", 5)
        self.advance(4.5)
        self.assertEqual(m.gain, [1.0] * len(SPECIES))
        weakest = min(m.eco.organisms.values(), key=lambda o: o.energy).id
        press("button_lower", 5)                               # thin out
        self.assertNotIn(weakest, m.eco.organisms)
        self.assertEqual(len(m.eco.organisms), 1)
        self.s.handle(ControlEvent(LPP_, "press", "track_select_6", 127))   # Launchpad: field fade
        self.assertEqual(m.gain_target, [0.0] * len(SPECIES))
        self.s.handle(ControlEvent(LPP_, "press", "bottom_5", 127))         # Launchpad: Bloom seed
        self.assertIn(4, [o.species for o in m.eco.organisms.values()])

    def test_the_screen_shows_the_control_being_moved(self):
        """2G (Roy): a cue on the picture instead of swapping to the Controls page."""
        LCX = "Launch Control XL 3"
        self.assertEqual(self.s.adjusting(), ())
        self.s.handle(ControlEvent(LCX, "turn", "encoder", 1, 2, 1))     # Pluck ring (0.4.2)
        name, value, species, waiting = self.s.adjusting()
        self.assertEqual((name, species, waiting), ("Pluck ring", 2, False))
        self.s.handle(ControlEvent(LCX, "turn", "encoder", 1, 5, 0))     # growth
        self.assertIsNone(self.s.adjusting()[2], "an ecosystem control has no species")
        self.s.handle(ControlEvent(LCX, "position", "fader", 127, 3))    # Pulse level, far off
        self.assertEqual(self.s.adjusting()[0], "Pulse level")
        self.assertTrue(self.s.adjusting()[3], "waiting for takeover")
        self.advance(3.0)
        self.assertEqual(self.s.adjusting(), (), "gone after a few seconds")

    def test_stepped_knobs_move_with_small_turns(self):
        """Roy, 2C: population (top 2), key and scale (middle 1-2) did nothing, because a
        small step was rounded back to the same whole value."""
        LCX = "Launch Control XL 3"
        self.s.set_from_screen("mycelium.grains_pluck", 1)     # 0.4.2: Octave is on grain strips
        for (x, y), pid in (((5, 1), "mycelium.population"), ((2, 2), "mycelium.octave_pluck")):
            p = self.s.params[pid]
            before = p.value
            for _ in range(6):
                self.s.handle(ControlEvent(LCX, "turn", "encoder", 1, x, y))
            self.assertEqual(p.value, before + 1, pid)
            for _ in range(12):
                self.s.handle(ControlEvent(LCX, "turn", "encoder", -1, x, y))
            self.assertEqual(p.value, max(p.minimum, before - 1), pid)

    def test_pulse_and_bloom_species_and_the_shared_clock(self):
        """2D: two more species; Pulses read a shared clock so they stay in time."""
        self.s.set_from_screen("mycelium.warmth", 0.0)       # 0.12.0a4: the default is full Warmth; this test is about the plain voices
        self.button("track_select_4")
        self.assertEqual(self.s.params["mycelium.species"].display(), "Plant species Pulse")
        self.tap(1, 4)
        self.tap(2, 4)
        self.button("track_select_5")
        self.tap(5, 4)
        self.advance(0.2)
        defs = [c[2] for c in self.engine.of("synth_on")]
        self.assertEqual(defs.count("biome_myc_clock"), 1, "one clock for every Pulse")
        self.assertEqual(defs.count("biome_myc_pulse"), 2)
        self.assertEqual(defs.count("biome_myc_bloom_lite"), 1)
        pulse = next(c for c in self.engine.of("synth_on") if c[2] == "biome_myc_pulse")
        self.assertEqual(pulse[3]["chaos"], 0.5, "Pulses bounce by default (Roy, 2D)")
        self.s.set_from_screen("mycelium.pulse_chaos", 0)
        self.advance(0.1)
        self.assertTrue([c for c in self.engine.of("synth_set")
                         if c[1] == pulse[1] and c[2].get("chaos") == 0.0],
                        "chaos 0: locked to the clock")
        clock = next(c[1] for c in self.engine.of("synth_on") if c[2] == "biome_myc_clock")
        self.s.set_from_screen("mycelium.tempo", 120)
        self.advance(0.1)
        self.assertIn(("synth_set", clock, {"tempo": 120.0}), self.engine.calls)
        self.m.deactivate()
        self.assertIn(clock, [c[1] for c in self.engine.of("synth_release")],
                      "the clock fades out with the Pulses")
        self.m.release_resources()
        self.assertEqual(self.m.voices.synths, 0)

    def test_after_an_audio_restart_the_organisms_sound_again(self):
        self.tap(6, 6)
        self.advance(0.2)
        new = FakeEngine()
        self.s.engine_replaced(new)
        self.advance(0.2)
        self.assertEqual(len(new.of("synth_on")), 1)
        self.assertFalse([c for c in new.calls if c[0] != "synth_on"
                          and c[0] != "synth_set"], "nothing sent about the old synths")


@unittest.skipUnless(HAVE_QT, "PySide6 is not installed")
class MyceliumScreenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_tapping_the_picture_plants_and_chooses_species(self):
        from PySide6.QtCore import QPoint, QRectF, Qt
        from PySide6.QtTest import QTest
        from biome.ui.window import MainWindow
        c = ControlThread(load_config(), engine=FakeEngine(),
                          midi=MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                                           profiles=load_profiles()))
        c.start()
        w = MainWindow(c)
        w.resize(800, 480)
        w.show()
        try:
            c.command("select_instrument", "mycelium")
            self.assertTrue(wait_for(lambda: c.snapshot().instrument_id == "mycelium"
                                     and not c.snapshot().switching, 4))
            end = time.monotonic() + 2
            while time.monotonic() < end and "field" not in w.picture.visual:
                self.app.processEvents()
                w.refresh()
            pic = w.picture
            left, top, cell = pic._grid(QRectF(pic.rect()).adjusted(1, 1, -1, -1))
            pic.repaint()
            QTest.mouseClick(pic, Qt.LeftButton, Qt.NoModifier,
                             QPoint(int(left + cell * 2.5), int(top + cell * 3.5)))
            self.assertTrue(wait_for(lambda: c.snapshot().visual.get("population") == 1))
            species = pic._chips[("species", 2)].center().toPoint()
            QTest.mouseClick(pic, Qt.LeftButton, Qt.NoModifier, species)
            self.assertTrue(wait_for(lambda: c.snapshot().visual.get("species") == 2))
        finally:
            w.close()
            c.stop()


if __name__ == "__main__":
    unittest.main()
