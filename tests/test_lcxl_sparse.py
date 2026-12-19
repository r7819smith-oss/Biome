"""0.10.6a1: the sparse Launch Control XL 3 layout (proposal /lcxl/lcxl-sparse-proposal.md,
approved by Roy 2026-12-19). One pattern in every instrument."""

import unittest

from biome.core.parameters import build_parameters
from biome.core.session import PlaySession, load_mapping
from biome.hal.controllers import load_profiles
from biome.hal.midi import MidiManager
from biome.instruments.mycelium import Mycelium
from biome.instruments.orbital import Orbital
from biome.instruments.prism import Prism, fader_gain
from biome.instruments.resonance import Resonance
from biome.instruments.sediment import Sediment
from legacy_lcxl import MODULES, set_knob_layers
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_session import FakeEngine
from biome.hal.events import ControlEvent

LCX = "Launch Control XL 3"
CLASSES = {"mycelium": Mycelium, "sediment": Sediment, "orbital": Orbital,
           "resonance": Resonance, "prism": Prism}


def lc(mapping, section):
    return [a for a in mapping[section]["assign"] if a["device"] == LCX]


class SparseLayoutTests(unittest.TestCase):
    def setUp(self):
        set_knob_layers(False)          # the real setting (other test files switch it on)

    def mapping(self, name):
        m = load_mapping(name)
        return ({(a["row"], a["strip"]): a["parameter"] for a in lc(m, "encoders")},
                {a["strip"]: a["parameter"] for a in lc(m, "faders")},
                {(a["control"], a.get("strip")): a["action"] for a in lc(m, "buttons")})

    def test_faders_follow_one_pattern(self):
        for name in CLASSES:
            _, f, _ = self.mapping(name)
            self.assertEqual((f[6], f[7], f[8]), ("fx.delay", "fx.reverb", "master.volume"), name)
            self.assertEqual(sorted(f), list(range(1, 9)), name)

    def test_effect_knobs_sit_in_the_same_place(self):
        for name in CLASSES:
            e, _, _ = self.mapping(name)
            if name == "prism":                 # the top row is the eight bands
                self.assertEqual((e[(2, 6)], e[(2, 7)]), ("fx.delay_time", "fx.reverb_size"))
                continue
            self.assertEqual((e[(3, 6)], e[(3, 7)], e[(2, 6)]),
                             ("fx.delay_time", "fx.reverb_size", "fx.delay_feedback"), name)

    def test_bottom_row_of_strips_1_to_5_is_dark_and_strip_8_has_three_macros(self):
        for name in CLASSES:
            e, _, _ = self.mapping(name)
            self.assertFalse([k for k in e if k[0] == 3 and k[1] <= 5], name)
            if name != "prism":
                self.assertEqual(sorted(k for k in e if k[1] == 8), [(1, 8), (2, 8), (3, 8)], name)

    def test_no_instrument_has_more_than_about_twenty_five_knobs(self):
        for name in CLASSES:
            e, _, _ = self.mapping(name)
            self.assertLessEqual(len(e), 25, name)

    def test_buttons_are_only_what_the_launchpad_cannot_do(self):
        allowed = {"track_left", "track_right", "shift", "button_upper", "button_lower", "page_up", "page_down"}
        for name in CLASSES:
            _, _, b = self.mapping(name)
            self.assertFalse([k for k in b if k[0] == "button_lower" and k[1] != 8], name)
            self.assertFalse([k for k in b if k[0] not in allowed], name)
        _, _, g = self.mapping("prism")
        self.assertEqual({k for k in g if k[0] in ("button_upper", "track_left", "shift")}, set())
        m = load_mapping("sediment")
        acts = {(a["control"], a.get("strip")): a["action"] for a in lc(m, "buttons")}
        self.assertEqual(acts[("button_lower", 8)], "mute", "the one panic button stays")
        self.assertEqual(acts[("page_up", None)], "preset_previous")
        self.assertNotIn("all_off", acts.values())
        self.assertNotIn("record", acts.values())

    def test_every_mapped_parameter_exists(self):
        for name, cls in CLASSES.items():
            reg = build_parameters(cls, -18.0)
            m = load_mapping(name)
            for section in ("encoders", "faders"):
                for a in lc(m, section):
                    pid = a["parameter"]
                    if name == "mycelium" and pid.startswith("mycelium.strip_"):
                        continue                # a role (top, tone, level), resolved per strip
                    self.assertIn(pid, reg.ids(), f"{name}: {pid}")

    def test_pro_knobs_do_not_change_with_shift(self):
        for name, cls in CLASSES.items():
            midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
            midi.poll(force=True)
            s = PlaySession(FakeEngine(), midi, build_parameters(cls, -18.0), load_mapping(name), cls,
                            clock=lambda: 100.0)
            inst = s.instrument
            for a in lc(load_mapping(name), "encoders"):
                pid = a["parameter"]
                self.assertEqual(inst.resolve(pid), inst.resolve(pid), name)
            s.handle(ControlEvent(LCX, "press", "shift", 127))
            for a in lc(load_mapping(name), "encoders"):
                if name == "mycelium" and a["parameter"].startswith("mycelium.strip_"):
                    role = a["parameter"].split(".")[2]
                    k = int(a["parameter"].split(".")[1][6:]) - 1
                    s.handle(ControlEvent(LCX, "release", "shift", 0))
                    base = inst.resolve(a["parameter"])
                    s.handle(ControlEvent(LCX, "press", "shift", 127))
                    self.assertEqual(inst.resolve(a["parameter"]), base, f"{name} {role} {k}")
                    continue
                self.assertEqual(inst.resolve(a["parameter"]), a["parameter"], f"{name} {a['parameter']}")
            s.handle(ControlEvent(LCX, "release", "shift", 0))
            self.assertFalse(inst.layer2 if hasattr(inst, "layer2") else getattr(inst, "layer", False), name)
            s.handle(ControlEvent(LCX, "press", "shift", 127))
            s.handle(ControlEvent(LCX, "release", "shift", 0))      # a quick tap no longer latches a layer
            self.assertFalse(inst.layer2 if hasattr(inst, "layer2") else getattr(inst, "layer", False), name)


class PrismZoneTests(unittest.TestCase):
    def setUp(self):
        set_knob_layers(False)
        midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        midi.poll(force=True)
        self.s = PlaySession(FakeEngine(), midi, build_parameters(Prism, -18.0), load_mapping("prism"), Prism,
                             clock=lambda: 100.0)
        self.p = self.s.instrument

    def test_faders_1_to_4_are_band_pairs_and_5_is_source_level(self):
        _, f, _ = SparseLayoutTests.mapping(self, "prism")
        self.assertEqual([f[n] for n in range(1, 6)],
                         ["prism.zone_1", "prism.zone_2", "prism.zone_3", "prism.zone_4", "prism.in_level"])

    def test_a_pair_fader_turns_both_bands_down_and_never_above_unity(self):
        self.assertAlmostEqual(self.p.band_gain(0), 1.0, places=3)
        self.p.params["prism.zone_1"].set(0.4)
        low = self.p.band_gain(0)
        self.assertLess(low, 1.0)
        self.assertAlmostEqual(self.p.band_gain(1), low)          # bands 1 and 2 together
        self.assertAlmostEqual(self.p.band_gain(2), 1.0, places=3)  # band 3 is on fader 2
        self.p.params["prism.zone_1"].set(1.0)                    # the top of the fader is still unity
        self.assertAlmostEqual(self.p.band_gain(0), 1.0, places=3)
        self.p.params["prism.zone_1"].set(0.0)
        self.assertEqual(self.p.band_gain(1), 0.0)
        self.assertGreater(fader_gain(0.8), 0.99)

    def test_pair_faders_are_not_in_presets(self):
        self.assertTrue(all(f"prism.zone_{z}" in Prism.not_in_presets for z in range(1, 5)))


if __name__ == "__main__":
    unittest.main()
