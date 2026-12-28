"""Grain mode on any strip (milestone SG-D2, Roy 2026-12-04).

Each species can play its synth or grains of its own sample. In grain mode a strip's
knobs are Density, Size and Octave, and with the Launch Control's Shift held Spray,
Position and Pitch scatter. Shift + a strip's upper button switches the species.
Neighbouring grain organisms shift each other's grain position at random. Fake engine
and hardware; with BIOME_SCSYNTH_TESTS=1 a full field of grains plays in a real server.
"""

import os
import tempfile
import time
import unittest
from pathlib import Path

from biome.config import load_config
from biome.core.parameters import build_parameters
from biome.core.sample_bank import SampleBank
from biome.core.samples import MemoryBudget
from biome.core.session import PlaySession
from legacy_lcxl import legacy_mapping as load_mapping
from biome.hal.controllers import load_profiles
from biome.hal.events import ControlEvent
from biome.hal.midi import MidiManager
from biome.instruments.ecosystem import SPECIES
from biome.instruments.mycelium import DEFAULT_SOUNDS, FREE_AFTER_S, SPECIES_LED, Mycelium
from biome.instruments.mycelium_sound import MODE_FADE_S, NEAR_SHIFT_MAX
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_mycelium import Clock
from test_sample_bank import RecordingEngine, info
from test_samples import wav
from test_session import FakeEngine
from test_spore import Library

ENABLED = os.environ.get("BIOME_SCSYNTH_TESTS") == "1"
LCX = "Launch Control XL 3"
MIST, PULSE, SPORE = SPECIES.index("mist"), SPECIES.index("pulse"), SPECIES.index("spore")


class GrainModeTests(unittest.TestCase):
    def setUp(self):
        d = Path(tempfile.mkdtemp())
        files = {rel: info(wav(d / f"{i}.wav", 1, 48000, 4800), rel)
                 for i, rel in enumerate(sorted(set(DEFAULT_SOUNDS.values())))}
        self.samples = {s: files[rel] for s, rel in DEFAULT_SOUNDS.items()}
        self.mine = info(wav(d / "mine.wav", 1, 48000, 4800), "Mine/mine.wav")
        self.clock = Clock()
        self.logged = []
        self.midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        self.midi.poll(force=True)
        self.engine = FakeEngine()
        self.s = PlaySession(self.engine, self.midi, build_parameters(Mycelium, -18.0),
                             load_mapping("mycelium"), Mycelium, clock=self.clock,
                             log=self.logged.append)
        for e in self.midi.drain():
            self.s.handle(e)
        self.buffers = RecordingEngine()
        self.bank = SampleBank(MemoryBudget(64))
        self.bank.attach(self.buffers)
        self.s.sample_bank = self.bank
        self.s.sample_library = Library(*files.values(), self.mine)
        self.m = self.s.instrument
        self.s.params["mycelium.warmth"].set(0.0)      # 0.12.0a4: Warmth now defaults to 1; these tests are about the plain (lite) voices

    def advance(self, seconds, dt=0.01):
        for _ in range(int(seconds / dt)):
            self.clock.t += dt
            self.bank.poll()
            self.s.tick()

    def ready(self):
        """The server reports every load done."""
        for c in self.buffers.calls:
            if c[0] == "load":
                self.buffers.done(c[1])
        self.bank.poll()

    def lcx(self, kind, control, value=127, x=None, y=None):
        self.s.handle(ControlEvent(LCX, kind, control, value, x, y))

    def on(self, synthdef):
        return [c for c in self.engine.calls if c[0] == "synth_on" and c[2] == synthdef]

    def test_grain_shape_hold_drift_pair_use_the_full_grain_voice_only_when_on(self):
        """0.10.6a1 MY-T3a: all four default off and the plain grain voice is used, without the
        settings; any one on swaps to the full grain voice, which carries them; at most PAIR_MAX
        organisms carry a Pair."""
        from biome.instruments.mycelium import SPECIES
        from biome.instruments.mycelium_sound import PAIR_MAX
        spore = SPECIES.index("spore")
        for pid in ("shape", "hold", "drift", "pair"):
            self.assertEqual(self.s.params.value(f"mycelium.grain_{pid}"), 0.0)
        for i in range(6):
            self.m.eco.plant((i, 2), spore, 0.8, 60.0)
        self.advance(0.2)
        self.ready()
        self.advance(0.5)
        plain = self.on("biome_myc_spore")
        self.assertEqual(len(plain), 6)
        for c in plain:
            for key in ("shape", "hold", "gdrift", "pair"):
                self.assertNotIn(key, c[3])
        self.engine.calls.clear()
        self.s.set_from_screen("mycelium.grain_shape", 0.5)
        self.s.set_from_screen("mycelium.grain_pair", 1)
        self.advance(1.0)
        full = self.on("biome_myc_spore_full")
        self.assertEqual(len(full), 6)
        self.assertTrue(all(c[3]["shape"] == 0.5 for c in full))
        sent = [v["pair"] for _, v in self.m.voices.sent.values()]
        self.assertEqual(sum(1 for p in sent if p > 0), PAIR_MAX)
        self.engine.calls.clear()
        self.s.set_from_screen("mycelium.grain_shape", 0.0)
        self.s.set_from_screen("mycelium.grain_pair", 0)
        self.advance(1.0)
        self.assertEqual(len(self.on("biome_myc_spore")), 6)

    def test_sound_switch_crossfades_between_synth_and_grains(self):
        o = self.m.eco.plant((2, 2), MIST, 0.8, 60.0)
        self.advance(0.2)
        synth = self.on("biome_myc_mist_lite")[0][1]
        self.s.set_from_screen("mycelium.grains_mist", 1)
        self.assertTrue(any("Mist: grains of Mist.wav" in t for t in self.logged))
        self.advance(0.1)
        self.ready()
        self.advance(0.2)
        self.assertIn(("synth_release", synth, MODE_FADE_S), self.engine.calls)
        grains = self.on("biome_myc_spore")
        self.assertEqual(len(grains), 1, "the grain voice fades in")
        self.assertGreaterEqual(grains[0][3]["attack"], MODE_FADE_S)
        buf = grains[0][3]["buf"]
        self.assertTrue(any(c[0] == "load" and c[2] == self.samples["mist"].path and c[1] == buf
                            for c in self.buffers.calls), "Mist grains read Mist's own sample")
        self.s.set_from_screen("mycelium.grains_mist", 0)
        self.advance(0.2)
        self.assertIn(("synth_release", grains[0][1], MODE_FADE_S), self.engine.calls)
        self.assertEqual(len(self.on("biome_myc_mist_lite")), 2, "the synth comes back")
        self.advance(FREE_AFTER_S)
        self.assertTrue(any(c[0] == "free" and c[1] == buf for c in self.buffers.calls),
                        "its sample is freed once the grains have faded")
        self.assertIn(o.id, self.m.eco.organisms)

    def test_only_species_in_grain_mode_load_a_sound(self):
        self.m.eco.plant((2, 2), MIST, 0.8, 60.0)
        self.m.eco.plant((5, 5), 0, 0.8, 60.0)
        self.advance(0.3)
        self.assertEqual([c for c in self.buffers.calls if c[0] == "load"], [])

    def test_pulse_grains_need_no_clock(self):
        self.s.set_from_screen("mycelium.grains_pulse", 1)
        self.m.eco.plant((2, 2), PULSE, 0.8, 60.0)
        self.advance(0.1)
        self.ready()
        self.advance(0.2)
        self.assertEqual(self.on("biome_myc_clock"), [])
        self.assertEqual(len(self.on("biome_myc_spore")), 1)

    def test_strip_knobs_follow_the_mode_and_shift(self):
        r = self.m.resolve
        self.assertEqual(r("mycelium.strip_2.top"), "mycelium.motion_mist")
        self.s.set_from_screen("mycelium.grains_mist", 1)
        roles = {role: r(f"mycelium.strip_2.{role}") for role in ("top", "tone", "octave", "level")}
        self.assertEqual(roles, {"top": "mycelium.density_mist", "tone": "mycelium.size_mist",
                                 "octave": "mycelium.octave_mist", "level": "mycelium.level_mist"})
        self.lcx("press", "shift")
        roles = {role: r(f"mycelium.strip_2.{role}") for role in ("top", "tone", "octave", "level")}
        self.assertEqual(roles, {"top": "mycelium.spray_mist", "tone": "mycelium.position_mist",
                                 "octave": "mycelium.scatter_mist", "level": "mycelium.level_mist"})
        self.assertEqual({role: r(f"mycelium.strip_1.{role}") for role in ("top", "tone", "octave")},
                         {"top": "mycelium.drift_drone", "tone": "mycelium.width_drone",
                          "octave": "mycelium.fade_drone"}, "synth strips: their own layer")
        self.clock.t += 1.0                    # held, not tapped: no latch
        self.lcx("release", "shift", 0)
        self.assertEqual(r("mycelium.strip_2.top"), "mycelium.density_mist")

    def test_turning_a_knob_with_shift_changes_the_shift_layer(self):
        self.s.set_from_screen("mycelium.grains_mist", 1)
        spray = self.s.params.value("mycelium.spray_mist")
        density = self.s.params.value("mycelium.density_mist")
        self.lcx("press", "shift")
        self.lcx("turn", "encoder", 20, x=1, y=0)
        self.advance(0.5)
        self.assertGreater(self.s.params.value("mycelium.spray_mist"), spray)
        self.assertEqual(self.s.params.value("mycelium.density_mist"), density)

    def test_shift_and_upper_button_switch_the_sound_without_fading(self):
        self.lcx("press", "shift")
        self.lcx("press", "button_upper", 1, x=1)
        self.lcx("release", "button_upper", 0, x=1)
        self.assertEqual(self.s.params.value("mycelium.grains_mist"), 1)
        self.assertEqual(self.m.gain_target[MIST], 1.0, "not faded")
        self.lcx("release", "shift", 0)
        self.lcx("press", "button_upper", 1, x=1)               # without Shift: still fades
        self.assertEqual(self.m.gain_target[MIST], 0.0)

    def test_a_tap_of_shift_latches_the_second_layer(self):
        """The Launch Control keeps Shift + turn for its own display, so a quick tap of
        Shift latches the layer instead (Roy's mini, 0.3.15)."""
        self.s.set_from_screen("mycelium.grains_mist", 1)
        self.lcx("press", "shift")
        self.clock.t += 0.2
        self.lcx("release", "shift", 0)
        self.assertTrue(self.m.layer)
        self.assertTrue(any("Knob layer 2" in t for t in self.logged))
        self.assertEqual(self.m.resolve("mycelium.strip_2.top"), "mycelium.spray_mist")
        spray = self.s.params.value("mycelium.spray_mist")
        self.lcx("turn", "encoder", 20, x=1, y=0)                # no Shift held now
        self.advance(0.5)
        self.assertGreater(self.s.params.value("mycelium.spray_mist"), spray)
        self.lcx("press", "button_upper", 1, x=1)                # upper button: Sound switch
        self.assertEqual(self.s.params.value("mycelium.grains_mist"), 0)
        self.assertEqual(self.m.gain_target[MIST], 1.0, "not faded")
        self.lcx("press", "shift")
        self.lcx("release", "shift", 0)
        self.assertFalse(self.m.layer, "a second tap goes back")

    def test_holding_shift_for_something_else_does_not_latch(self):
        self.lcx("press", "shift")
        self.s.handle(ControlEvent(LCX, "press", "page_down", 1))   # Shift + page: strips
        self.lcx("release", "shift", 0)
        self.assertFalse(self.m.layer)
        self.lcx("press", "shift")
        self.clock.t += 1.0                                         # a long hold
        self.lcx("release", "shift", 0)
        self.assertFalse(self.m.layer)

    def test_the_log_shows_what_arrives_while_shift_is_held(self):
        self.lcx("press", "shift")
        self.lcx("turn", "encoder", 1, x=1, y=0)
        self.lcx("turn", "encoder", 1, x=1, y=0)
        self.lcx("release", "shift", 0)
        lines = [t for t in self.logged if t.startswith("With Shift held")]
        self.assertEqual(lines, ["With Shift held, Launch Control XL 3 sent: encoder 2, row 1 turn"])
        self.s.handle(ControlEvent(LCX, "unmapped", "CC 99 = 1 on channel 3"))
        self.assertTrue(any("does not use: CC 99" in t for t in self.logged))

    def test_synth_second_layer_width_fade_and_detune(self):
        o = self.m.eco.plant((0, 4), 0, 0.8, 60.0)             # a Drone at the far left
        o2 = self.m.eco.plant((6, 4), 0, 0.8, 60.0)
        v = self.m.voices
        before = v._values(o)
        self.s.set_from_screen("mycelium.width_drone", 0.0)
        self.assertEqual(v._values(o)["pan"], 0.0, "no width: centred")
        self.s.set_from_screen("mycelium.width_drone", 1.0)
        self.assertLess(v._values(o)["pan"], before["pan"], "wider than before")
        self.assertNotIn("mycelium.detune_drone", self.s.params.ids(), "0.4.2: Drone has Drift")
        mist = self.m.eco.plant((0, 2), 1, 0.8, 60.0)          # Detune: a Mist
        before = v._values(mist)
        self.s.set_from_screen("mycelium.detune_mist", 1.0)
        a = v._values(mist)["freq"] / before["freq"]
        self.assertNotAlmostEqual(a, 1.0, places=3)
        self.assertLessEqual(abs(a - 1.0), 2 ** (1 / 12) - 1 + 1e-6, "at most a semitone")
        self.assertEqual(v._values(mist)["freq"], v._values(mist)["freq"], "a fixed offset")
        self.s.set_from_screen("mycelium.fade_drone", 2.0)
        self.advance(0.2)
        on = [c for c in self.on("biome_myc_drone_lite")]
        self.assertEqual(on[0][3]["attack"], 6.0, "Drone's 3 s fade-in, doubled")
        self.m.eco.remove(o.id)
        self.advance(0.2)
        self.assertIn(("synth_release", on[0][1], 8.0), self.engine.calls, "residue fade doubled")

    def test_spore_is_always_grains(self):
        self.s.set_from_screen("mycelium.strip_5", SPORE)
        k = self.m.strips.index(SPORE)
        self.assertEqual(self.m.resolve(f"mycelium.strip_{k + 1}.top"), "mycelium.density_spore")
        self.assertNotIn("mycelium.grains_spore", self.s.params.ids())
        self.lcx("press", "shift")
        self.lcx("press", "button_upper", 1, x=k)
        self.assertTrue(any("Spore cloud always plays grains" in t for t in self.logged))

    def test_shift_layer_lights_paler(self):
        self.s.set_from_screen("mycelium.grains_mist", 1)
        normal = self.m.control_colour("mycelium.strip_2.top", (0, 0, 0))
        self.assertEqual(normal, SPECIES_LED[MIST])
        self.lcx("press", "shift")
        pale = self.m.control_colour("mycelium.strip_2.top", (0, 0, 0))
        self.assertTrue(all(p > n for p, n in zip(pale, normal)))
        self.assertTrue(all(p > n for p, n in zip(self.m.control_colour("mycelium.strip_1.top", (0, 0, 0)),
                                                  SPECIES_LED[0])), "synth strips too")
        self.assertEqual(self.m.control_colour("mycelium.strip_1.level", (0, 0, 0)), SPECIES_LED[0])

    def test_samples_page_chooses_for_the_strip_touched_last(self):
        self.lcx("turn", "encoder", 1, x=2, y=1)                 # strip 3: Pluck
        self.assertEqual(self.m.sample_focus(), "pluck")
        self.s.set_from_screen("mycelium.species", MIST)         # choosing a species to plant
        self.assertEqual(self.m.sample_focus(), "mist")
        self.m.choose_sample("mist", "Mine/mine.wav")
        self.assertTrue(any("Mist grains will play Mine/mine.wav: Mist is set to Synth" in t
                            for t in self.logged))
        self.assertEqual(self.m.sample_choices()["mist"], "Mine/mine.wav")

    def test_neighbours_shift_the_grain_position_at_random(self):
        self.s.set_from_screen("mycelium.grains_mist", 1)
        a = self.m.eco.plant((2, 2), MIST, 0.8, 60.0)
        alone = self.m.eco.plant((6, 6), MIST, 0.8, 60.0)
        b = self.m.eco.plant((3, 2), 0, 0.8, 60.0)
        for o in (a, alone, b):
            o.frozen = True
        v = self.m.voices
        self.m.voices.rng.seed(3)
        shift = v._near_shift(a)
        self.assertNotEqual(shift, 0.0)
        self.assertLessEqual(abs(shift), NEAR_SHIFT_MAX)
        self.assertEqual(v._near_shift(a), shift, "kept while its neighbours stay")
        self.assertEqual(v._near_shift(alone), 0.0)
        self.m.eco.remove(b.id)
        self.assertEqual(v._near_shift(a), 0.0, "rolled again when they change")
        position = self.s.params.value("mycelium.position_mist")
        values = v._values(alone)
        self.assertEqual(values["position"], position)

    def test_presets_keep_each_species_sound(self):
        self.m.choose_sample("pulse", "Mine/mine.wav")
        choices = self.m.sample_choices()
        self.assertEqual(set(choices), set(SPECIES))
        self.m.use_samples({"spore": "Mine/mine.wav"})          # a preset from SG-D
        self.assertEqual(self.m.sample_choices()["pulse"], DEFAULT_SOUNDS["pulse"])
        self.assertEqual(self.m.sample_choices()["spore"], "Mine/mine.wav")


@unittest.skipUnless(ENABLED, "set BIOME_SCSYNTH_TESTS=1 to run with a real audio server")
class RealServerGrainFieldTests(unittest.TestCase):
    """Sixteen organisms of all six species, every one in grain mode, full levels and
    full density, at 0 dB master: below the ceiling, no server errors, and the audio
    load printed so it can be compared with the Mac mini."""

    def test_full_field_of_grains(self):
        from biome.config import find_scsynth
        from biome.engine.engine import AudioEngine
        from biome.engine.server import ScsynthServer
        from biome.instruments.ecosystem import RESIDUE_S
        from test_sample_bank import RealServerTests
        config = load_config()
        engine = AudioEngine(ScsynthServer(find_scsynth(config), config), config)
        engine.start()
        try:
            engine.set_master_db(0)
            d = Path(tempfile.mkdtemp())
            sounds = [RealServerTests.noisy(None, d / f"n{i}.wav", 1, 48000, 3.0) for i in range(len(SPECIES))]
            bank = SampleBank(MemoryBudget(64))
            bank.attach(engine)
            midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
            midi.poll(force=True)
            session = PlaySession(engine, midi, build_parameters(Mycelium, 0), load_mapping("mycelium"),
                                  Mycelium)
            session.sample_bank, session.sample_library = bank, Library(*sounds)
            m = session.instrument
            m.use_samples({s: sounds[i].rel for i, s in enumerate(SPECIES)})
            session.set_from_screen("mycelium.population", 16)
            for s in SPECIES:
                session.set_from_screen(f"mycelium.level_{s}", 1.0)
                session.set_from_screen(f"mycelium.density_{s}", 4.0)
                session.set_from_screen(f"mycelium.size_{s}", 0.5)
                session.set_from_screen(f"mycelium.scatter_{s}", 0.5)
                if s != "spore":
                    session.set_from_screen(f"mycelium.grains_{s}", 1)
            for i in range(16):
                o = m.eco.plant((i % 8, 2 + 3 * (i // 8)), i % len(SPECIES), 1.0, 600.0)
                o.frozen = True
            loudest, end, last = 0.0, time.monotonic() + 6.0, 0.0
            while time.monotonic() < end:
                bank.poll()
                session.tick()
                loudest = max(loudest, *engine.output_levels)
                if time.monotonic() - last > 1.0:     # the audio load, as the window asks
                    engine.request_status()
                    last = time.monotonic()
                time.sleep(0.01)
            ceiling = 10 ** (config["audio"]["limiter_ceiling_db"] / 20)
            self.assertEqual(len(m.voices.nodes), 16, "every organism plays grains")
            self.assertGreater(loudest, 0.01, "no sound")
            self.assertLessEqual(loudest, ceiling + 1e-3)
            self.assertEqual(engine.failures, [])
            print(f"\n  Grain field, 16 organisms: peak output {loudest:.3f}, "
                  f"audio load {engine.dsp_avg:.1f}% average, {engine.dsp_peak:.1f}% peak")
            session.all_off()
            end = time.monotonic() + RESIDUE_S + 1.0
            while time.monotonic() < end:
                bank.poll()
                session.tick()
                time.sleep(0.01)
            reply = engine.client.request("/g_queryTree", (100, 0), "/g_queryTree.reply", 2.0)
            self.assertEqual(reply[2], 0, "no synths left in the sources group")
            m.release_resources()
        finally:
            engine.stop(fade_s=0.1)


if __name__ == "__main__":
    unittest.main()
