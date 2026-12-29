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
            self.assertEqual((e[(3, 6)], e[(3, 7)], e[(2, 6)]),
                             ("fx.delay_time", "fx.reverb_size", "fx.delay_feedback"), name)

    def test_bottom_row_of_strips_1_to_5_is_dark_and_strip_8_has_three_macros(self):
        for name in CLASSES:
            e, _, _ = self.mapping(name)
            # 0.10.10a1: ORBITAL's Pull between objects is the one bottom knob (Roy approved, OR-I1)
            allowed = {(3, 5)} if name == "orbital" else set()
            self.assertFalse([k for k in e if k[0] == 3 and k[1] <= 5 and k not in allowed], name)
            if name != "prism":
                self.assertEqual(sorted(k for k in e if k[1] == 8), [(1, 8), (2, 8), (3, 8)], name)

    def test_no_instrument_has_more_than_about_twenty_five_knobs(self):
        for name in CLASSES:
            e, _, _ = self.mapping(name)
            self.assertLessEqual(len(e), 25, name)

    def test_buttons_are_only_what_the_launchpad_cannot_do(self):
        allowed = {"track_left", "track_right", "shift", "button_upper", "button_lower", "page_up", "page_down",
                   "record"}          # 0.12.20a1 (Roy): the Record button starts the master recording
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
        self.assertEqual(acts[("record", None)], "master_record")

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


class MixerPageKnobTests(unittest.TestCase):
    """0.10.6a2 (Roy): on the Instruments page the Launch Control knobs are global settings."""

    def setUp(self):
        set_knob_layers(False)
        midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        midi.poll(force=True)
        self.now = 100.0
        self.s = PlaySession(FakeEngine(), midi, build_parameters(Orbital, -18.0), load_mapping("orbital"),
                             Orbital, clock=lambda: self.now)
        self.p = self.s.instrument
        self.now = 100.0

    def turn(self, row, strip, ticks=8):
        self.s.handle(ControlEvent(LCX, "turn", "encoder", ticks, strip - 1, row - 1))
        for _ in range(10):                               # knobs glide to the new value
            self.now += 0.05
            self.s.tick()

    def test_knobs_set_global_settings_only_while_the_page_is_open(self):
        reg = self.s.params
        mass, gain, master = reg.value("orbital.mass_1"), reg.value("input.gain"), reg.value("master.volume")
        self.turn(1, 1)                                   # playing: strip 1 top is the family's Mass
        self.assertNotEqual(reg.value("orbital.mass_1"), mass)
        self.assertEqual(reg.value("input.gain"), gain)
        self.s.open_selector(True)
        mass = reg.value("orbital.mass_1")
        for _ in range(6):
            self.turn(1, 1)
            self.turn(1, 8)
            self.turn(1, 2)                               # strip 2 top has no global job
        self.assertEqual(reg.value("orbital.mass_1"), mass, "the instrument's knob is quiet")
        self.assertNotEqual(reg.value("input.gain"), gain)
        self.assertNotEqual(reg.value("master.volume"), master)
        self.s.open_selector(False)
        mass = reg.value("orbital.mass_1")
        self.turn(1, 1)
        self.assertNotEqual(reg.value("orbital.mass_1"), mass, "back to the instrument")

    def test_the_global_knob_set(self):
        m = load_mapping("orbital")["mixer_page"]["encoders"]["assign"]
        got = {(a["row"], a["strip"]): a["parameter"] for a in m}
        self.assertEqual(got, {(1, 1): "input.gain", (2, 1): "input.dry", (2, 6): "fx.delay_feedback",
                               (3, 6): "fx.delay_time", (3, 7): "fx.reverb_size", (1, 8): "master.volume",
                               (2, 8): "bed.level", (3, 8): "bed.fade",
                               (1, 2): "music.tempo", (2, 2): "music.key", (3, 2): "music.scale"})
        for pid in got.values():
            self.assertIn(pid, self.s.params.ids())

    def test_tempo_key_and_scale_knobs_reach_the_playing_instrument(self):
        reg = self.s.params
        self.s.open_selector(True)
        tempo, key, scale = reg.value("orbital.tempo"), reg.value("orbital.key"), reg.value("orbital.scale")
        self.turn(1, 2, 4)
        after = reg.value("orbital.tempo")
        self.assertGreaterEqual(after, tempo + 4)                 # about 1.25 bpm a tick
        self.assertEqual(reg.value("music.tempo"), after)
        for _ in range(3):
            self.turn(2, 2, 4)                            # key: a step every 6 ticks
        self.assertEqual(reg.value("orbital.key"), (key + 2) % 12)
        for _ in range(3):
            self.turn(3, 2, 4)
        self.assertEqual(reg.value("orbital.scale"), scale + 2)
        self.s.open_selector(False)
        self.turn(1, 2)                                   # off the page strip 2 is the family's Mass
        self.assertEqual(reg.value("orbital.tempo"), after)


class PrismButtonTests(unittest.TestCase):
    def setUp(self):
        set_knob_layers(False)
        midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        midi.poll(force=True)
        self.s = PlaySession(FakeEngine(), midi, build_parameters(Prism, -18.0), load_mapping("prism"), Prism,
                             clock=lambda: 100.0)
        self.p = self.s.instrument

    def tap(self, control):
        self.s.handle(ControlEvent("Launchpad Pro MK3", "press", control, 127))
        self.s.handle(ControlEvent("Launchpad Pro MK3", "release", control, 0))

    def test_fixed_length_is_the_instrument_and_shift_fixed_length_is_line_in(self):
        v = self.p.params.value
        lens, live = v("prism.lens"), v("prism.live")
        self.tap("left_6")
        self.assertEqual((v("prism.lens"), v("prism.live")), (1 - lens, live), "no Shift: Instrument only")
        self.s.handle(ControlEvent("Launchpad Pro MK3", "press", "corner_top_left", 127))
        self.tap("left_6")
        self.assertEqual((v("prism.lens"), v("prism.live")), (1 - lens, 1 - live), "Shift: Line in only")
        self.tap("left_6")
        self.assertEqual(v("prism.live"), live)
        self.s.handle(ControlEvent("Launchpad Pro MK3", "release", "corner_top_left", 0))

    def test_fixed_length_alone_is_the_instrument_source_with_the_page_open_or_closed(self):
        v = self.p.params.value
        for page in (False, True, False):
            self.s.open_selector(page)
            lens, live = v("prism.lens"), v("prism.live")
            self.tap("left_6")
            self.assertEqual((v("prism.lens"), v("prism.live")), (1 - lens, live), f"page open: {page}")

    def test_shift_fixed_length_is_line_in_on_the_instruments_page_too(self):
        v = self.p.params.value
        self.s.open_selector(True)
        lens, live = v("prism.lens"), v("prism.live")
        self.s.handle(ControlEvent("Launchpad Pro MK3", "press", "corner_top_left", 127))
        self.tap("left_6")
        self.s.handle(ControlEvent("Launchpad Pro MK3", "release", "corner_top_left", 0))
        self.assertEqual((v("prism.lens"), v("prism.live")), (lens, 1 - live))
        self.assertFalse(self.p.modifier, "Shift let go")

    def test_delay_feedback_is_back_on_prism(self):
        m = load_mapping("prism")
        got = {(a["row"], a["strip"]): a["parameter"] for a in m["encoders"]["assign"] if a["device"] == LCX}
        self.assertEqual(got[(2, 6)], "fx.delay_feedback")


if __name__ == "__main__":
    unittest.main()
