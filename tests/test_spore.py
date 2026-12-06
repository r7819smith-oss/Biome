"""Spore cloud, the first species that plays a sound file (milestone SG-D).

Spore grains read a sound from the sample bank. Until that sound is in the audio server
Spores grow silently; a change of sound fades the old grains out and frees the old sound
a little later. Presets remember the chosen sound. With BIOME_SCSYNTH_TESTS=1 a Spore
plays grains of a real file in a real audio server.
"""

import json
import os
import tempfile
import time
import unittest
from pathlib import Path

from biome.config import load_config
from biome.core.control import ControlThread
from biome.core.parameters import build_parameters
from biome.core.presets import PresetStore
from biome.core.sample_bank import SampleBank
from biome.core.samples import MemoryBudget
from biome.core.session import PlaySession, load_mapping
from biome.hal.controllers import load_profiles
from biome.hal.midi import MidiManager
from biome.instruments.ecosystem import SPECIES
from biome.instruments.mycelium import (DEFAULT_SOUNDS, DEFAULT_SPORE_SOUND, SPORE_FREE_AFTER_S, SPORE_MAX_S,
                                        Mycelium)
from test_gui import wait_for
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_mycelium import Clock
from test_sample_bank import RecordingEngine, info
from test_samples import wav
from test_session import FakeEngine

SPORE = SPECIES.index("spore")
ENABLED = os.environ.get("BIOME_SCSYNTH_TESTS") == "1"


class Library:
    """Stands in for the sample library: sounds by their path under the folder."""

    def __init__(self, *samples):
        self.by_rel = {s.rel: s for s in samples}

    def find(self, rel):
        return self.by_rel.get(rel)

    @property
    def samples(self):
        return tuple(self.by_rel.values())


class SporeTests(unittest.TestCase):
    def setUp(self):
        d = Path(tempfile.mkdtemp())
        self.bloom = info(wav(d / "bloom.wav", 2, 48000, 48000), DEFAULT_SPORE_SOUND)
        self.other = info(wav(d / "other.wav", 1, 48000, 4800), "Mine/other.wav")
        self.long = info(wav(d / "long.wav", 1, 8000, int(8000 * (SPORE_MAX_S + 1))), "long.wav")
        self.clock = Clock()
        self.logged = []
        self.midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        self.midi.poll(force=True)
        self.engine = FakeEngine()
        self.s = PlaySession(self.engine, self.midi, build_parameters(Mycelium, -18.0),
                             load_mapping("mycelium"), Mycelium, clock=self.clock,
                             log=self.logged.append)
        self.buffers = RecordingEngine()
        self.bank = SampleBank(MemoryBudget(64))
        self.bank.attach(self.buffers)
        self.s.sample_bank = self.bank
        self.s.sample_library = Library(self.bloom, self.other, self.long)
        self.m = self.s.instrument

    def advance(self, seconds, dt=0.01):
        for _ in range(int(seconds / dt)):
            self.clock.t += dt
            self.s.tick()

    def plant_spore(self):
        o = self.m.eco.plant((3, 3), SPORE, 0.8, 60.0)
        self.assertIsNotNone(o)
        return o.id

    def spore_synths(self):
        return [c for c in self.engine.calls if c[0] == "synth_on" and c[2] == "biome_myc_spore"]

    def loaded(self, sample):
        return [c for c in self.buffers.calls if c[0] == "load" and c[2] == sample.path]

    def test_silent_until_its_sound_is_loaded_then_grains_read_it(self):
        self.plant_spore()
        self.advance(0.3)
        self.assertEqual(self.spore_synths(), [], "no sound yet: no grains")
        load = self.loaded(self.bloom)
        self.assertEqual(len(load), 1, "the sound is loaded once, whole and mono")
        self.assertEqual(self.bank.loaded()[0].channels, 1)
        self.assertFalse(self.bank.loaded()[0].stream)
        self.buffers.done(load[0][1])
        self.bank.poll()
        self.advance(0.3)
        on = self.spore_synths()
        self.assertEqual(len(on), 1)
        self.assertEqual(on[0][3]["buf"], load[0][1])
        self.assertTrue(0.06 <= on[0][3]["grain"] <= 0.3)
        self.assertEqual((on[0][3]["spray"], on[0][3]["position"], on[0][3]["scatter"]), (0.4, 0.5, 0.0))

    def test_choosing_another_sound_fades_the_grains_and_frees_the_old_sound_later(self):
        self.plant_spore()
        self.advance(0.1)
        old = self.loaded(self.bloom)[0][1]
        self.buffers.done(old)
        self.bank.poll()
        self.advance(0.2)
        node = self.spore_synths()[0][1]
        self.m.choose_sample("spore", "Mine/other.wav")
        self.assertEqual(self.m.sample_choices()["spore"], "Mine/other.wav")
        self.assertTrue(any("Spore cloud grains play Mine/other.wav" in t for t in self.logged))
        self.advance(0.2)
        self.assertIn(("synth_release", node, 2.0), self.engine.calls, "old grains fade out")
        new = self.loaded(self.other)[0][1]
        self.assertNotEqual(new, old)
        self.assertNotIn(("free", old, False), self.buffers.calls, "not freed under the fade")
        self.advance(SPORE_FREE_AFTER_S)
        self.assertTrue(any(c[0] == "free" and c[1] == old for c in self.buffers.calls))
        self.buffers.done(new)
        self.bank.poll()
        self.advance(0.2)
        self.assertEqual(self.spore_synths()[-1][3]["buf"], new)

    def test_missing_and_too_long_sounds_are_explained_once(self):
        self.m.choose_sample("spore", "gone.wav")
        self.plant_spore()
        self.advance(1.0)
        missing = [t for t in self.logged if "gone.wav is not in the sample library" in t]
        self.assertEqual(len(missing), 1)
        self.m.choose_sample("spore", "long.wav")
        self.advance(1.0)
        long = [t for t in self.logged if "long.wav is too long for Spore cloud" in t]
        self.assertEqual(len(long), 1)
        self.assertEqual(self.spore_synths(), [])
        self.assertEqual(self.loaded(self.long), [], "never loaded")

    def test_preset_choices_and_defaults(self):
        self.m.use_samples({"spore": "Mine/other.wav", "mist": "Mine/other.wav"})
        self.assertEqual(self.m.sample_choices()["spore"], "Mine/other.wav")
        self.assertEqual(self.m.sample_choices()["mist"], "Mine/other.wav")
        self.m.use_samples({})                        # defaults, or a preset without one
        self.assertEqual(self.m.sample_choices(), DEFAULT_SOUNDS)
        self.assertEqual(list(Mycelium.sample_slots), list(SPECIES))

    def test_switching_away_releases_the_sound(self):
        self.plant_spore()
        self.advance(0.1)
        buf = self.loaded(self.bloom)[0][1]
        self.m.release_resources()
        self.assertTrue(any(c[0] == "free" and c[1] == buf for c in self.buffers.calls))

    def test_factory_presets_name_their_spore_sound(self):
        store = PresetStore(Path(tempfile.mkdtemp()))
        for p in store.list("mycelium"):
            # a demo sound, so every factory preset works on a fresh install
            self.assertIn(store.load_samples(p, "mycelium").get("spore"), set(DEFAULT_SOUNDS.values()), p.name)
            values = store.load(p, "mycelium")
            self.assertIn("mycelium.level_spore", values)


class PresetSampleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = PresetStore(Path(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def test_saved_duplicated_and_old_presets(self):
        p = self.store.save("mycelium", "Mine", {"mycelium.growth": 0.3},
                            samples={"spore": "Field/rain.wav"})
        data = json.loads(p.path.read_text())
        self.assertEqual(data["samples"], {"spore": "Field/rain.wav"})
        self.assertEqual(self.store.load_samples(p, "mycelium"), {"spore": "Field/rain.wav"})
        copy = self.store.duplicate(p, "mycelium")
        self.assertEqual(self.store.load_samples(copy, "mycelium"), {"spore": "Field/rain.wav"})
        old = self.store.save("mycelium", "Old", {"mycelium.growth": 0.3})
        self.assertEqual(self.store.load_samples(old, "mycelium"), {}, "presets from before SG-D")


class ControlThreadSporeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        config = load_config()
        config["presets"]["user_dir"] = self.tmp.name
        config["instruments"]["switch_fade_s"] = 0.05
        self.c = ControlThread(config, engine=FakeEngine(),
                               midi=MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                                                profiles=load_profiles()))
        self.c.start()
        self.c.command("select_instrument", "mycelium")
        self.assertTrue(wait_for(lambda: self.c.snapshot().instrument_id == "mycelium"))

    def tearDown(self):
        self.c.stop()
        self.tmp.cleanup()

    def slots(self):
        """The Spore slot only."""
        return tuple(s for s in self.c.snapshot().sample_slots if s[0] == "spore")

    def test_use_sample_save_and_recall(self):
        self.assertTrue(wait_for(lambda: self.slots() == (("spore", "Spore cloud", DEFAULT_SPORE_SOUND),)))
        self.c.command("use_sample", "spore", "Mine/other.wav")
        self.assertTrue(wait_for(lambda: self.slots()[0][2] == "Mine/other.wav"))
        self.c.command("preset_save_new", "")
        self.assertTrue(wait_for(lambda: self.c.snapshot().preset_kind == "user"))
        saved = next((Path(self.tmp.name) / "mycelium").glob("*.json"))
        self.assertEqual(json.loads(saved.read_text())["samples"]["spore"], "Mine/other.wav")
        self.c.command("preset_recall", "Still pond", "factory")
        self.assertTrue(wait_for(lambda: self.slots()[0][2] == DEFAULT_SPORE_SOUND))
        name = self.c.snapshot().presets
        user = next(p.name for p in name if p.kind == "user")
        self.c.command("preset_recall", user, "user")
        self.assertTrue(wait_for(lambda: self.slots()[0][2] == "Mine/other.wav"))
        self.c.command("preset_defaults")
        self.assertTrue(wait_for(lambda: self.slots()[0][2] == DEFAULT_SPORE_SOUND))

    def test_other_instruments_have_no_slots(self):
        self.c.command("select_instrument", "test_voice")
        self.assertTrue(wait_for(lambda: self.c.snapshot().instrument_id == "test_voice"))
        self.assertEqual(self.c.snapshot().sample_slots, ())


@unittest.skipUnless(ENABLED, "set BIOME_SCSYNTH_TESTS=1 to run with a real audio server")
class RealServerSporeTests(unittest.TestCase):
    """A Spore plays grains of a real file in a real server, quietly (-30 dB master).
    Proves the control path and the SynthDef; says nothing about how it sounds."""

    def test_spore_grains_play_a_file_and_end_cleanly(self):
        from biome.config import find_scsynth
        from biome.engine.engine import AudioEngine
        from biome.engine.server import ScsynthServer
        from biome.instruments.ecosystem import RESIDUE_S
        from test_sample_bank import RealServerTests
        config = load_config()
        engine = AudioEngine(ScsynthServer(find_scsynth(config), config), config)
        engine.start()
        try:
            engine.set_master_db(-30)
            d = Path(tempfile.mkdtemp())
            sample = RealServerTests.noisy(None, d / "noise.wav", 2, 48000, 2.0)
            bank = SampleBank(MemoryBudget(64))
            bank.attach(engine)
            midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
            midi.poll(force=True)
            session = PlaySession(engine, midi, build_parameters(Mycelium, -30), load_mapping("mycelium"),
                                  Mycelium)
            session.sample_bank, session.sample_library = bank, Library(sample)
            m = session.instrument
            m.use_samples({"spore": sample.rel})
            session.set_from_screen("mycelium.level_spore", 1.0)
            for i in range(4):
                o = m.eco.plant((i * 2, 3), SPORE, 1.0, 60.0)
                o.frozen = True
            loudest, end = 0.0, time.monotonic() + 4.0
            while time.monotonic() < end:
                bank.poll()
                session.tick()
                loudest = max(loudest, *engine.output_levels)
                time.sleep(0.01)
            self.assertIsNotNone(m.spore_buffer(), m.sounds[SPORE].problem or "the sound never loaded")
            self.assertGreater(loudest, 0.001, "no grains heard")
            self.assertLessEqual(loudest, 10 ** (config["audio"]["limiter_ceiling_db"] / 20) + 1e-3)
            self.assertEqual(engine.failures, [], "the Spore SynthDef was found and started")
            print(f"\n  Spore cloud, 4 organisms: peak output {loudest:.4f}")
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
