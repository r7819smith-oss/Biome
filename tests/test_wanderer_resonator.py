"""Wanderer and Resonator, MYCELIUM's last two sound-file species (milestone SG-E).

Wanderer plays a field recording from a slowly drifting point; Resonator strikes tuned
resonators with short slices of a sound. Both read their own sample, stay silent until
it is loaded, follow the strips, presets and second knob layer like the other species,
and can be switched to grains. Fake engine; with BIOME_SCSYNTH_TESTS=1 a field of both
plays in a real server.
"""

import os
import tempfile
import time
import unittest
from pathlib import Path

from biome.config import load_config
from biome.core.parameters import build_parameters
from biome.core.session import PlaySession
from legacy_lcxl import legacy_mapping as load_mapping
from biome.hal.controllers import load_profiles
from biome.hal.midi import MidiManager
from biome.instruments.ecosystem import SPECIES
from biome.instruments.mycelium import DEFAULT_SOUNDS, WANDERER_MAX_S, Mycelium
import test_grain_mode
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_sample_bank import info
from test_samples import wav
from test_spore import Library

ENABLED = os.environ.get("BIOME_SCSYNTH_TESTS") == "1"
WANDERER, RESONATOR = SPECIES.index("wanderer"), SPECIES.index("resonator")


class SampleSpeciesTests(unittest.TestCase):
    setUp = test_grain_mode.GrainModeTests.setUp
    advance = test_grain_mode.GrainModeTests.advance
    ready = test_grain_mode.GrainModeTests.ready
    on = test_grain_mode.GrainModeTests.on
    lcx = test_grain_mode.GrainModeTests.lcx

    def test_wanderer_is_silent_until_its_recording_is_loaded(self):
        self.m.eco.plant((2, 2), WANDERER, 0.8, 60.0)
        self.advance(0.3)
        self.assertEqual(self.on("biome_myc_wanderer"), [])
        self.ready()
        self.advance(0.3)
        on = self.on("biome_myc_wanderer")
        self.assertEqual(len(on), 1)
        values = on[0][3]
        self.assertIn("buf", values)
        self.assertEqual(values["motion"], 0.3, "Wanderer drift, its top knob")
        self.assertTrue(any(c[0] == "load" and c[2] == self.samples["wanderer"].path
                            for c in self.buffers.calls))

    def test_resonator_strike_rate_follows_its_knob(self):
        o = self.m.eco.plant((2, 2), RESONATOR, 0.8, 60.0)
        v = self.m.voices
        slow = v._values(o)["rate"]
        self.s.set_from_screen("mycelium.motion_resonator", 1.0)
        self.assertGreater(v._values(o)["rate"], slow * 1.5)
        self.ready()
        self.advance(0.3)
        self.assertEqual(len(self.on("biome_myc_resonator")), 1)

    def test_on_a_strip_with_both_layers_and_grains(self):
        self.s.set_from_screen("mycelium.strip_5", WANDERER)
        r = self.m.resolve
        self.assertEqual(r("mycelium.strip_5.top"), "mycelium.motion_wanderer")
        self.lcx("press", "shift")
        self.assertEqual(r("mycelium.strip_5.top"), "mycelium.scatter_wanderer")   # 0.4.2
        self.lcx("press", "button_upper", 1, x=4)          # Sound switch: grains
        self.assertEqual(self.s.params.value("mycelium.grains_wanderer"), 1)
        self.assertEqual(r("mycelium.strip_5.top"), "mycelium.spray_wanderer")

    def test_switching_back_from_grains_keeps_the_sound(self):
        self.s.set_from_screen("mycelium.grains_resonator", 1)
        self.m.eco.plant((2, 2), RESONATOR, 0.8, 60.0)
        self.advance(0.1)
        self.ready()
        self.advance(0.2)
        loaded = self.m.sounds[RESONATOR].loaded
        self.assertIsNotNone(loaded)
        self.s.set_from_screen("mycelium.grains_resonator", 0)
        self.advance(0.3)
        self.assertIs(self.m.sounds[RESONATOR].loaded, loaded, "its own voice still needs it")
        self.assertEqual(len(self.on("biome_myc_resonator")), 1)

    def test_wanderer_takes_longer_recordings(self):
        d = Path(tempfile.mkdtemp())
        long = info(wav(d / "walk.wav", 1, 8000, int(8000 * 200)), "walk.wav")
        too_long = info(wav(d / "hike.wav", 1, 8000, int(8000 * (WANDERER_MAX_S + 1))), "hike.wav")
        self.s.sample_library = Library(long, too_long)
        self.m.choose_sample("wanderer", "walk.wav")
        self.assertTrue(any("Wanderer plays walk.wav" in t for t in self.logged))
        self.m.eco.plant((2, 2), WANDERER, 0.8, 60.0)
        self.advance(0.2)
        self.assertTrue(any(c[0] == "load" and c[2] == long.path for c in self.buffers.calls))
        self.m.choose_sample("wanderer", "hike.wav")
        self.advance(0.2)
        self.assertTrue(any("hike.wav is too long for Wanderer (at most 5 minutes)" in t
                            for t in self.logged))

    def test_defaults_and_the_screen(self):
        self.assertEqual(self.m.sample_choices()["wanderer"], DEFAULT_SOUNDS["wanderer"])
        self.assertEqual(self.m.sample_choices()["resonator"], DEFAULT_SOUNDS["resonator"])
        names = [n for n, _ in self.m.visual_state()["palette"]]
        self.assertEqual(names[-2:], ["Wanderer", "Resonator"])


@unittest.skipUnless(ENABLED, "set BIOME_SCSYNTH_TESTS=1 to run with a real audio server")
class RealServerTests(unittest.TestCase):
    def test_wanderers_and_resonators_play_and_end_cleanly(self):
        from biome.config import find_scsynth
        from biome.core.sample_bank import SampleBank
        from biome.core.samples import MemoryBudget
        from biome.engine.engine import AudioEngine
        from biome.engine.server import ScsynthServer
        from biome.instruments.ecosystem import RESIDUE_S
        from test_sample_bank import RealServerTests as Bank
        config = load_config()
        engine = AudioEngine(ScsynthServer(find_scsynth(config), config), config)
        engine.start()
        try:
            engine.set_master_db(0)
            sound = Bank.noisy(None, Path(tempfile.mkdtemp()) / "n.wav", 1, 48000, 3.0)
            bank = SampleBank(MemoryBudget(64))
            bank.attach(engine)
            midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
            midi.poll(force=True)
            s = PlaySession(engine, midi, build_parameters(Mycelium, 0), load_mapping("mycelium"), Mycelium)
            s.sample_bank, s.sample_library = bank, Library(sound)
            m = s.instrument
            m.use_samples({k: sound.rel for k in SPECIES})
            for k in ("wanderer", "resonator"):
                s.set_from_screen(f"mycelium.level_{k}", 1.0)
                s.set_from_screen(f"mycelium.motion_{k}", 1.0)
            for i in range(8):
                o = m.eco.plant((i, 2 + 3 * (i % 2)), WANDERER if i % 2 else RESONATOR, 1.0, 600.0)
                o.frozen = True
            loudest, end = 0.0, time.monotonic() + 5.0
            while time.monotonic() < end:
                bank.poll()
                s.tick()
                loudest = max(loudest, *engine.output_levels)
                time.sleep(0.01)
            self.assertEqual(len(m.voices.nodes), 8)
            self.assertGreater(loudest, 0.01, "no sound")
            self.assertLessEqual(loudest, 10 ** (config["audio"]["limiter_ceiling_db"] / 20) + 1e-3)
            self.assertEqual(engine.failures, [], "both SynthDefs found and started")
            print(f"\n  4 Wanderers and 4 Resonators: peak output {loudest:.3f}")
            s.all_off()
            end = time.monotonic() + RESIDUE_S + 1.0
            while time.monotonic() < end:
                bank.poll()
                s.tick()
                time.sleep(0.01)
            reply = engine.client.request("/g_queryTree", (100, 0), "/g_queryTree.reply", 2.0)
            self.assertEqual(reply[2], 0, "no synths left in the sources group")
            m.release_resources()
        finally:
            engine.stop(fade_s=0.1)


if __name__ == "__main__":
    unittest.main()
