"""Each voice's own knobs (0.4.2; Roy chose the set on 2026-12-04 after finding the
shared Tone/Octave and Width/Fade/Detune knobs uninspiring).

The strips give each synth voice its own controls (VOICE_KNOBS); the values reach the
SynthDefs under their argument names; the defaults leave the voices as they were. With
BIOME_SCSYNTH_TESTS=1 every voice plays in a real server with its knobs at both ends,
stays below the ceiling and keeps sounding.
"""

import os
import tempfile
import time
import unittest
from pathlib import Path

from biome.config import load_config
from biome.core.parameters import build_parameters
from biome.core.session import PlaySession, load_mapping
from biome.engine.engine import AudioEngine
from biome.hal.controllers import load_profiles
from biome.hal.midi import MidiManager
from biome.instruments.ecosystem import SPECIES
from biome.instruments.mycelium import (CHARACTER, VOICE_KNOBS, Mycelium, strip_parameters,
                                        voice_parameter)
from biome.instruments.mycelium_sound import SYNTH_ARG
import test_grain_mode
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_spore import Library

ENABLED = os.environ.get("BIOME_SCSYNTH_TESTS") == "1"
SYNTH_VOICES = [s for s in SPECIES if s != "spore"]


class KnobTests(unittest.TestCase):
    setUp = test_grain_mode.GrainModeTests.setUp
    advance = test_grain_mode.GrainModeTests.advance
    ready = test_grain_mode.GrainModeTests.ready
    on = test_grain_mode.GrainModeTests.on

    def test_every_voice_has_six_knobs_of_its_own(self):
        for i, s in enumerate(SYNTH_VOICES):
            one = strip_parameters(SPECIES.index(s))
            two = strip_parameters(SPECIES.index(s), shift=True)
            knobs = [one[r] for r in ("top", "tone", "octave")] + \
                    [two[r] for r in ("top", "tone", "octave")]
            self.assertEqual(len(set(knobs)), 6, s)
            for pid in knobs:
                self.assertIn(pid, self.s.params.ids(), pid)
            self.assertNotIn(f"mycelium.tone_{s}", knobs[:3], "Tone is on the Controls page")
            for key, _, _ in CHARACTER[s]:
                self.assertIn(f"mycelium.{key}_{s}", knobs, f"{s} {key} is on a knob")

    def test_knobs_reach_the_synthdef_and_defaults_change_nothing(self):
        for s in SYNTH_VOICES:
            ranges = AudioEngine.INSTRUMENT_SYNTHS[f"biome_myc_{s}"]
            for key, _, default in CHARACTER[s]:
                self.assertIn(SYNTH_ARG.get(key, key), ranges, f"{s} {key}")
        o = self.m.eco.plant((2, 2), SPECIES.index("pluck"), 0.8, 60.0)
        values = self.m.voices._values(o)
        self.assertEqual((values["ring"], values["body"], values["echo"]), (0.5, 0.5, 0.0))
        self.s.set_from_screen("mycelium.echo_pluck", 0.7)
        self.assertEqual(self.m.voices._values(o)["echo"], 0.7)
        p = self.m.eco.plant((3, 3), SPECIES.index("pulse"), 0.8, 60.0)
        self.s.set_from_screen("mycelium.gate_pulse", 0.9)
        self.assertEqual(self.m.voices._values(p)["gate_len"], 0.9, "not the envelope's gate")
        d = self.m.eco.plant((4, 4), SPECIES.index("drone"), 0.8, 60.0)
        self.s.set_from_screen("mycelium.drift_drone", 0.4)
        self.assertEqual(self.m.voices._values(d)["wander"], 0.4)
        self.assertNotIn("gate", self.m.voices._values(p))

    def test_grain_mode_keeps_its_grain_knobs(self):
        self.s.set_from_screen("mycelium.grains_bloom", 1)
        b = SPECIES.index("bloom")
        self.assertEqual(strip_parameters(b, grains=True)["top"], "mycelium.density_bloom")
        o = self.m.eco.plant((2, 2), b, 0.8, 60.0)
        self.assertNotIn("chord", self.m.voices._values(o), "the grain voice has no chord")

    def test_controls_page_tab_lists_the_knobs_then_tone_and_octave(self):
        tabs = dict((g[0], g[2]) for g in self.m.control_groups())
        mist = tabs["Mist"]
        self.assertEqual(mist[:3], ("mycelium.level_mist", "mycelium.motion_mist", "mycelium.grains_mist"))
        self.assertEqual(mist[-2:], ("mycelium.tone_mist", "mycelium.octave_mist"))
        self.assertEqual(self.s.params["mycelium.motion_mist"].name, "Mist breath")
        self.assertEqual(self.s.params["mycelium.fade_mist"].name, "Mist swell")


@unittest.skipUnless(ENABLED, "set BIOME_SCSYNTH_TESTS=1 to run with a real audio server")
class RealServerTests(unittest.TestCase):
    def test_every_voice_with_its_knobs_at_both_ends(self):
        from biome.config import find_scsynth
        from biome.core.sample_bank import SampleBank
        from biome.core.samples import MemoryBudget
        from biome.engine.server import ScsynthServer
        from test_sample_bank import RealServerTests as Bank
        config = load_config()
        ceiling = 10 ** (config["audio"]["limiter_ceiling_db"] / 20) + 1e-3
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
            report = []
            for name in SYNTH_VOICES:
                k = SPECIES.index(name)
                s.set_from_screen(f"mycelium.level_{name}", 1.0)
                for i in range(4):
                    o = m.eco.plant((1 + 2 * i, 2 + (i % 2) * 3), k, 1.0, 600.0)
                    o.frozen = True
                peaks = []
                for setting in ("default", 0.0, 1.0):
                    knobs = {voice_parameter(name, key) for layer in VOICE_KNOBS[name]
                             for key in layer} - {f"mycelium.tone_{name}"}
                    for pid in knobs:
                        p = s.params[pid]
                        s.set_from_screen(pid, p.default if setting == "default"
                                          else p.from_normalized(setting))
                    loudest, end = 0.0, time.monotonic() + 3.0
                    while time.monotonic() < end:
                        bank.poll()
                        s.tick()
                        if time.monotonic() > end - 2.0:
                            loudest = max(loudest, *engine.output_levels)
                        time.sleep(0.01)
                    peaks.append(loudest)
                    self.assertLessEqual(loudest, ceiling, f"{name} {setting}")
                    self.assertGreater(loudest, 0.003, f"{name} {setting}: silent")
                report.append(f"{name} {peaks[0]:.3f} / {peaks[1]:.3f} / {peaks[2]:.3f}")
                for o in list(m.eco.organisms.values()):
                    m.eco.remove(o.id)
                end = time.monotonic() + 1.0
                while time.monotonic() < end:
                    bank.poll()
                    s.tick()
                    time.sleep(0.01)
            self.assertEqual(engine.failures, [], "every SynthDef found and started")
            print("\n  peaks with knobs at default / all 0 / all 1:\n  " + "\n  ".join(report))
            s.all_off()
            m.release_resources()
        finally:
            engine.stop(fade_s=0.1)


if __name__ == "__main__":
    unittest.main()
