"""0.10.6a4: one global Tempo, Key and Scale for every instrument (Roy, 2026-12-19)."""

import unittest

from biome.core.parameters import FOLLOWED_IDS, build_parameters
from biome.core.scenes import Scene, capture
from biome.core.session import PlaySession, load_mapping
from biome.hal.controllers import load_profiles
from biome.hal.midi import MidiManager
from biome.instruments.mycelium import Mycelium
from biome.instruments.orbital import Orbital
from biome.instruments.prism import Prism
from biome.instruments.resonance import Resonance
from biome.instruments.sediment import Sediment
from legacy_lcxl import set_knob_layers
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_session import FakeEngine
import test_scenes as ts

HAVE = {"mycelium": ("tempo", "key", "scale"), "orbital": ("tempo", "key", "scale"),
        "resonance": ("tempo", "key", "scale"), "sediment": ("tempo",), "prism": ("tempo",)}
CLASSES = {"mycelium": Mycelium, "orbital": Orbital, "resonance": Resonance, "sediment": Sediment, "prism": Prism}


class GlobalMusicTests(unittest.TestCase):
    def setUp(self):
        set_knob_layers(False)
        midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        midi.poll(force=True)
        self.s = PlaySession(FakeEngine(), midi, build_parameters(Orbital, -18.0), load_mapping("orbital"),
                             Orbital, clock=lambda: 100.0)

    def test_defaults_are_tempo_90_key_a_minor_pentatonic(self):
        v = self.s.params.value
        self.assertEqual((v("music.tempo"), v("music.key"), v("music.scale")), (90, 9, 0))
        self.assertEqual((v("orbital.tempo"), v("orbital.key"), v("orbital.scale")), (90, 9, 0))

    def test_every_instrument_follows_the_same_parameter(self):
        for name, cls in CLASSES.items():
            reg = self.s.registry_for(cls)
            for kind in HAVE[name]:
                self.assertIs(reg[f"{name}.{kind}"], self.s.params[f"music.{kind}"], f"{name}.{kind}")
                self.assertIn(f"{name}.{kind}", FOLLOWED_IDS)

    def test_setting_it_in_one_instrument_sets_it_in_all(self):
        self.s.set_from_screen("orbital.tempo", 123)
        self.s.set_from_screen("orbital.key", 4)
        self.s.set_from_screen("orbital.scale", 2)
        for name, cls in CLASSES.items():
            reg = self.s.registry_for(cls)
            self.assertEqual(reg.value(f"{name}.tempo"), 123, name)
            if "key" in HAVE[name]:
                self.assertEqual((reg.value(f"{name}.key"), reg.value(f"{name}.scale")), (4, 2), name)

    def test_presets_save_nothing_and_ignore_what_they_hold(self):
        values = self.s.instrument_values()
        self.assertFalse([k for k in values if k.endswith((".tempo", ".key", ".scale"))])
        self.s.set_from_screen("orbital.tempo", 130)
        self.s.apply_values({"orbital.tempo": 60.0, "orbital.key": 0.0, "orbital.scale": 3.0})
        self.assertEqual(self.s.params.value("music.tempo"), 130, "an old preset does not change the global tempo")
        self.assertEqual((self.s.params.value("music.key"), self.s.params.value("music.scale")), (9, 0))

    def test_a_scene_stores_them_and_old_scenes_leave_them_alone(self):
        self.s.set_from_screen("music.tempo", 111)
        self.s.set_from_screen("music.key", 7)
        scene = capture(self.s, "Song")
        self.assertEqual(scene.music, {"tempo": 111.0, "key": 7.0, "scale": 0.0})
        again = Scene.from_json(scene.to_json())
        self.assertEqual(again.music, scene.music)
        old = scene.to_json()
        del old["music"]
        self.assertEqual(Scene.from_json(old).music, {}, "a scene saved before 0.10.6a4 has none")


class SceneRecallTests(unittest.TestCase):
    setUp = ts.RecallTests.setUp
    run_until_done = ts.RecallTests.run_until_done
    settle = ts.RecallTests.settle

    def test_a_recall_brings_back_the_scenes_tempo_key_and_scale(self):
        self.s.select("orbital", keep=True)
        self.settle(3)
        self.s.set_from_screen("music.tempo", 70)
        self.s.set_from_screen("music.key", 2)
        scene = capture(self.s, "Slow")
        self.s.set_from_screen("music.tempo", 150)
        self.s.set_from_screen("music.key", 11)
        self.assertTrue(self.player.start(0, scene))
        self.run_until_done()
        self.assertEqual((self.s.params.value("music.tempo"), self.s.params.value("music.key")), (70, 2))
        self.assertEqual(self.s.registry_for(Orbital).value("orbital.tempo"), 70)

    def test_an_old_scene_leaves_them_alone(self):
        self.s.select("orbital", keep=True)
        self.settle(3)
        scene = capture(self.s, "Old")
        scene.music = {}
        self.s.set_from_screen("music.tempo", 140)
        self.assertTrue(self.player.start(0, scene))
        self.run_until_done()
        self.assertEqual(self.s.params.value("music.tempo"), 140)


if __name__ == "__main__":
    unittest.main()
