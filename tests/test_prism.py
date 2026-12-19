"""PRISM, PR-A: the eight bands, their levels, mutes, solos and positions, the source
switches (line in off at start), meters, lights and picture state (DESIGN_SPEC.md 7.4).
Fake engine and controllers; the SynthDef itself is checked in a real audio server in
test_scsynth_integration."""

import json
import unittest
from pathlib import Path

from biome.core.parameters import build_parameters
from biome.core.session import PlaySession
from legacy_lcxl import legacy_mapping as load_mapping
from biome.hal.controllers import load_profiles
from biome.hal.midi import ControlEvent, MidiManager
from biome.instruments import INSTRUMENTS
from biome.instruments.placeholders import PLACEHOLDERS
from biome.instruments.prism import (BANDS, BAND_COLOURS, FADER_UNITY, FEEDBACK_WARNING, Prism, band_of_row,
                                     crossovers, fader_gain)
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_session import FakeEngine

LPP = "Launchpad Pro MK3"
LCX = "Launch Control XL 3"


def ev(device, kind, control, value=0, x=None, y=None):
    return ControlEvent(device, kind, control, value, x, y)


class Base(unittest.TestCase):
    def setUp(self):
        self.now = 100.0
        self.midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        self.midi.poll(force=True)
        self.engine = FakeEngine()
        self.logged = []
        self.s = PlaySession(self.engine, self.midi, build_parameters(Prism, -18.0),
                             load_mapping("prism"), Prism, clock=lambda: self.now,
                             log=self.logged.append)
        for e in self.midi.drain():
            self.s.handle(e)
        self.p = self.s.instrument
        self.s.tick()

    def tick(self, n=3):
        for _ in range(n):
            self.now += 0.02
            self.s.tick()

    def press(self, device, control, x=None, y=None):
        self.s.handle(ev(device, "press", control, 127, x, y))
        self.s.handle(ev(device, "release", control, 0, x, y))

    def synths(self):
        return [c for c in self.engine.of("synth_on") if c[2] == "biome_prism"]

    def last_set(self):
        sets = self.engine.of("synth_set")
        return sets[-1][2] if sets else {}


class PrismTests(Base):
    def test_is_a_real_instrument(self):
        self.assertIs(INSTRUMENTS["prism"], Prism)
        self.assertTrue(Prism.available)
        self.assertEqual(PLACEHOLDERS, ())
        self.assertEqual([c.name for c in INSTRUMENTS.values()][-2:], ["PRISM", "RESONANCE"])

    def test_one_synth_starts_with_every_band_open_and_line_in_off(self):
        self.p.activate()
        self.tick()
        (call,) = self.synths()
        args = call[3]
        self.assertEqual(args["s_live"], 0.0, "line in is off at every start")
        self.assertEqual(args["s_lens"], 0.0)
        for i in range(1, BANDS + 1):
            self.assertEqual(args[f"g{i}"], 1.0)
            self.assertEqual(args[f"p{i}"], 0.0)
        self.assertEqual(self.p.params.value("prism.live"), 0)
        self.tick(20)
        self.assertEqual(len(self.synths()), 1, "it is not started again")

    def test_nothing_is_sent_when_nothing_changed(self):
        self.p.activate()
        self.tick()
        before = len(self.engine.of("synth_set"))
        self.tick(10)
        self.assertEqual(len(self.engine.of("synth_set")), before)

    def test_the_sound_plays_once_its_buffer_is_ready(self):
        self.s.set_from_screen("prism.sample", 1)        # (it is off by default since 0.10.0)
        self.p.activate()
        self.tick()
        self.assertEqual(self.synths()[0][3]["s_sample"], 0.0, "no buffer yet: silent, not an error")
        self.p.sound.buffer = lambda: 123
        self.tick()
        self.assertEqual(self.last_set()["s_sample"], 1.0)
        self.assertEqual(self.last_set()["buf"], 123.0)

    def test_the_row_under_the_grid_mutes_a_band(self):
        self.p.activate()
        self.tick()
        self.press(LPP, "track_select_3")
        self.tick()
        self.assertEqual(self.last_set()["g3"], 0.0)
        self.assertEqual(self.p.muted, {2})
        self.press(LPP, "track_select_3")
        self.tick()
        self.assertEqual(self.last_set()["g3"], 1.0)

    def test_launch_control_upper_buttons_mute_bands(self):
        self.p.activate()
        self.tick()
        self.s.handle(ev(LCX, "press", "button_upper", 127, x=7))
        self.s.handle(ev(LCX, "release", "button_upper", 0, x=7))
        self.tick()
        self.assertEqual(self.last_set()["g8"], 0.0)

    def test_top_row_is_the_highest_band(self):
        self.assertEqual(band_of_row(0), 7)
        self.assertEqual(band_of_row(7), 0)

    def test_band_levels_are_tapered_and_positions_pass_through(self):
        self.p.activate()
        self.tick()
        self.s.set_from_screen("prism.band_4", 0.5)
        self.s.set_from_screen("prism.pos_4", -0.8)
        self.tick()
        sent = self.last_set()
        self.assertAlmostEqual(sent["g4"], 10 ** (-18 / 20), places=3)     # 50%: -18 dB
        self.assertAlmostEqual(sent["p4"], -0.8)

    def test_fader_taper_uses_the_whole_travel(self):
        self.assertEqual(fader_gain(0.0), 0.0)
        self.assertAlmostEqual(fader_gain(FADER_UNITY), 1.0, places=3)
        self.assertAlmostEqual(fader_gain(1.0), 4.0, delta=0.02)           # +12 dB
        steps = [fader_gain(x / 20) for x in range(21)]
        self.assertEqual(steps, sorted(steps), "never goes backwards")
        self.assertGreater(fader_gain(0.5), 0.1, "the middle of the travel is clearly audible")
        self.assertLess(fader_gain(0.05), 0.02)

    def test_a_fresh_band_fader_sits_at_unity(self):
        self.assertAlmostEqual(self.p.band_gain(0), 1.0, places=3)

    def test_launch_control_has_a_fader_for_each_of_the_eight_bands(self):
        faders = load_mapping("prism")["faders"]["assign"]
        self.assertEqual({a["parameter"] for a in faders}, {f"prism.band_{i}" for i in range(1, 9)})
        self.assertEqual(len(faders), 8, "master volume gave up fader 8")
        self.assertEqual(self.s.fader_map[(LCX, 7)]["parameter"], "prism.band_8")

    def test_an_instrument_may_take_a_shared_control_over_only_by_saying_so(self):
        from biome.core import session as sess
        orig = sess._read
        def fake(name):
            d = orig(name)
            if name == "prism":
                for a in d["faders"]["assign"]:
                    a.pop("override", None)
            return d
        sess._read = fake
        try:
            with self.assertRaises(ValueError):
                load_mapping("prism")
        finally:
            sess._read = orig

    def test_shift_gives_the_last_two_faders_output_and_master(self):
        self.assertEqual(self.p.resolve("prism.band_8"), "prism.band_8")
        self.s.handle(ev(LCX, "press", "shift", 127))
        self.assertEqual(self.p.resolve("prism.band_8"), "master.volume")
        self.assertEqual(self.p.resolve("prism.band_7"), "prism.level")
        self.assertEqual(self.p.resolve("prism.band_6"), "prism.band_6")
        self.s.handle(ev(LCX, "release", "shift", 0))
        self.s.handle(ev(LCX, "press", "shift", 127))               # a held press that does not latch
        self.s.handle(ev(LCX, "release", "shift", 0))

    def test_keep_amount_holds_the_hardest_press_and_follow_lets_it_fall(self):
        self.s.handle(ev(LPP, "press", "pad", 100, 2, 5))
        self.s.handle(ev(LPP, "pressure", "pad", 120, 2, 5))
        self.s.handle(ev(LPP, "pressure", "pad", 5, 2, 5))          # the finger lifts: pressure falls
        self.s.handle(ev(LPP, "release", "pad", 0, 2, 5))
        self.tick()
        self.assertAlmostEqual(self.p._bands[2]["sent"]["itIn"], 120 / 127, places=2)
        self.s.handle(ev(LPP, "press", "left_5", 127))              # Keep amount off
        self.s.handle(ev(LPP, "release", "left_5", 0))
        self.assertEqual(self.p.params.value("prism.keep"), 0)
        self.s.handle(ev(LPP, "press", "pad", 100, 2, 5))
        self.s.handle(ev(LPP, "pressure", "pad", 120, 2, 5))
        self.s.handle(ev(LPP, "pressure", "pad", 5, 2, 5))
        self.tick()
        self.assertAlmostEqual(self.p._bands[2]["sent"]["itIn"], 0.2, places=2, msg="follows the pressure")

    def test_keep_amount_is_on_the_launch_control_too_and_explained_on_screen(self):
        self.s.handle(ev(LCX, "press", "button_lower", 127, x=3))
        self.s.handle(ev(LCX, "release", "button_lower", 0, x=3))
        self.assertEqual(self.p.params.value("prism.keep"), 0)
        self.assertTrue(any("Keep amount" in l for l in self.p.visual_state()["info"]))
        self.assertTrue(any("hold its first pad" in l for l in self.p.visual_state()["info"]))

    def test_holding_the_first_pad_solos_the_band_and_a_tap_sets_original(self):
        self.s.handle(ev(LPP, "press", "pad", 100, 2, 6))           # band 2: Stretch
        self.s.handle(ev(LPP, "release", "pad", 0, 2, 6))
        self.s.handle(ev(LPP, "press", "pad", 100, 0, 6))           # hold Original in the same row
        self.now += 0.1
        self.tick()
        self.assertEqual(self.p.solos(), set(), "not yet: it is still a tap")
        self.now += 0.4
        self.tick()
        self.assertEqual(self.p.solos(), {1})
        self.assertEqual(self.p.params.value("prism.op_2"), 2, "Stretch is kept while soloing")
        self.s.handle(ev(LPP, "release", "pad", 0, 0, 6))
        self.tick()
        self.assertEqual(self.p.solos(), set())
        self.assertEqual(self.p.params.value("prism.op_2"), 2)
        self.s.handle(ev(LPP, "press", "pad", 100, 0, 6))           # a quick tap
        self.s.handle(ev(LPP, "release", "pad", 0, 0, 6))
        self.assertEqual(self.p.params.value("prism.op_2"), 0)

    def test_line_in_is_switched_on_with_a_feedback_warning(self):
        self.p.activate()
        self.tick()
        self.s.handle(ev(LCX, "press", "button_lower", 127, x=1))
        self.s.handle(ev(LCX, "release", "button_lower", 0, x=1))
        self.tick()
        self.assertEqual(self.p.params.value("prism.live"), 1)
        self.assertEqual(self.last_set()["s_live"], 1.0)
        self.assertIn(FEEDBACK_WARNING, self.logged)
        self.s.handle(ev(LCX, "press", "button_lower", 127, x=1))
        self.s.handle(ev(LCX, "release", "button_lower", 0, x=1))
        self.tick()
        self.assertEqual(self.last_set()["s_live"], 0.0)

    def test_the_line_in_can_run_alone_or_with_the_sound(self):
        self.s.set_from_screen("prism.sample", 1)
        self.p.activate()
        self.p.sound.buffer = lambda: 150
        self.s.set_from_screen("prism.live", 1)
        self.tick()
        self.assertEqual(len(self.synths()), 1)
        sent = self.p._sent
        self.assertEqual((sent["s_sample"], sent["s_live"]), (1.0, 1.0))
        self.s.set_from_screen("prism.sample", 0)
        self.tick()
        self.assertEqual((self.p._sent["s_sample"], self.p._sent["s_live"]), (0.0, 1.0), "line in alone")

    def test_the_line_in_switch_is_on_the_phone_page_but_gain_and_monitoring_are_not(self):
        """0.9.0a10: Roy asked for Line in on the iPad; the gain and dry monitoring stay home."""
        from biome.web.server import LEFT_OUT
        self.assertNotIn("prism.live", LEFT_OUT)
        self.assertIn("input.gain", LEFT_OUT)
        self.assertIn("input.dry", LEFT_OUT)

    def test_clear_brings_every_band_back(self):
        self.p.activate()
        self.press(LPP, "track_select_2")
        self.s.set_from_screen("prism.pos_5", 0.7)
        self.press(LPP, "left_3")
        self.tick()
        self.assertEqual(self.p.muted, set())
        self.assertEqual(self.p.params.value("prism.pos_5"), 0.0)

    def test_clear_still_resets_every_band_with_the_scene_chord_wired_in(self):
        """0.10.1a24 (Roy: Clear did nothing on PRISM after a22): a tap, and a hold whose release never arrives."""
        cleared = []
        self.s.scene_clear_tap = cleared.append
        ops = lambda: [int(self.p.params.value(f"prism.op_{i}")) for i in range(1, 9)]
        self.s.handle(ev(LPP, "press", "pad", 100, 2, 7))
        self.assertNotEqual(ops(), [0] * 8)
        self.press(LPP, "left_3")
        self.assertEqual(ops(), [0] * 8)
        self.s.handle(ev(LPP, "press", "pad", 100, 2, 7))
        self.s.handle(ev(LPP, "press", "left_3", 127))               # the release is lost
        self.tick(40)
        self.assertEqual(ops(), [0] * 8)
        self.s.handle(ev(LPP, "release", "left_3", 0))
        self.s.handle(ev(LPP, "press", "pad", 100, 2, 7))
        self.s.handle(ev(LPP, "press", "left_3", 127))               # the chord: a scene button meanwhile
        self.s.handle(ev(LPP, "press", "right_2", 127))
        self.s.handle(ev(LPP, "release", "left_3", 0))
        self.tick(40)
        self.assertEqual(cleared, [1])
        self.assertNotEqual(ops(), [0] * 8, "the bands were not wiped")

    def test_all_off_silences_and_a_touch_brings_it_back(self):
        self.p.activate()
        self.tick()
        self.p.release_all()
        self.assertTrue(self.engine.of("synth_release"))
        self.tick(5)
        self.assertEqual(len(self.synths()), 1, "stays silent")
        self.press(LPP, "track_select_8")
        self.tick()
        self.assertEqual(len(self.synths()), 2)

    def test_deactivating_releases_the_synth(self):
        self.p.activate()
        self.tick()
        self.p.deactivate()
        self.assertEqual(len(self.engine.of("synth_release")), 1)
        self.tick(5)
        self.assertEqual(len(self.synths()), 1)

    def test_a_restarted_audio_server_starts_it_again(self):
        self.p.activate()
        self.tick()
        self.p.engine_replaced()
        self.tick()
        self.assertEqual(len(self.synths()), 2)

    def test_scenes_keep_mutes_and_solos(self):
        self.p.muted, self.p.solo = {1, 6}, {3}
        saved = json.loads(json.dumps(self.p.save_state()))
        self.p.clear_bands()
        self.p.restore_state(saved)
        self.assertEqual((self.p.muted, self.p.solo), ({1, 6}, {3}))
        self.p.restore_state({"muted": ["x", 99, 2]})            # nonsense is ignored
        self.assertEqual(self.p.muted, {2})

    def test_crossovers_move_an_octave_each_way_and_stay_in_order(self):
        base = crossovers(0.5)
        self.assertEqual(base, (80.0, 160.0, 320.0, 640.0, 1250.0, 2500.0, 5000.0))
        self.assertEqual(crossovers(0.0)[0], 40.0)
        self.assertEqual(crossovers(1.0)[0], 160.0)
        for shift in (0.0, 0.25, 0.5, 0.75, 1.0):
            c = crossovers(shift)
            self.assertEqual(list(c), sorted(c))

    def test_meters_show_in_the_lights_and_the_picture(self):
        self.p.activate()
        self.engine.prism_levels = tuple([0.0] * 8 + [0.04, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.2])
        import time
        self.engine.prism_time = time.monotonic()
        self.tick()
        v = self.p.visual_state()
        self.assertTrue(v["prism"])
        self.assertEqual(len(v["bands"]), BANDS)
        self.assertGreater(v["bands"][0][2], 0.2, "a quiet band is still visible")
        self.assertGreater(v["bands"][7][2], v["bands"][0][2])
        self.assertEqual(len(v["colours"]), BANDS)
        driver = self.midi.driver(LPP)
        leds = self.p.led_state(LPP, driver)
        top_row = [leds[driver.led_index("pad", x, 0)] for x in range(8)]      # band 8
        bottom_row = [leds[driver.led_index("pad", x, 7)] for x in range(8)]   # band 1
        self.assertGreater(sum(top_row[3]), sum(bottom_row[3]), "the louder band lights further")
        for rgb in leds.values():
            self.assertTrue(all(0 <= c <= 127 for c in rgb))

    def test_meters_settle_when_no_replies_arrive(self):
        self.p.activate()
        self.p.meters = (0.0,) * 8 + (0.5,) * 8
        for _ in range(40):
            self.tick()
        self.assertLess(max(self.p.meters), 0.05)

    def test_every_mapped_parameter_exists(self):
        ids = {p.id for p in Prism.parameters()}
        mapping = load_mapping("prism")
        for group in ("encoders", "faders"):
            for a in mapping[group]["assign"]:
                self.assertTrue(a["parameter"] in ids or a["parameter"] == "master.volume")
        for pid in (g for _, _, ids_ in Prism(None).control_groups() for g in ids_):
            self.assertTrue(pid in ids or pid.startswith(("fx.", "master.")), pid)

    def test_band_colours_are_spectral_and_distinct(self):
        self.assertEqual(len(set(BAND_COLOURS)), BANDS)


    # PR-B: operations -------------------------------------------------------------

    def ops(self):
        return [int(self.p.params.value(f"prism.op_{i}")) for i in range(1, 9)]

    def test_a_pad_column_chooses_the_bands_operation_and_velocity_its_intensity(self):
        self.tick()
        self.s.handle(ev(LPP, "press", "pad", 127, 1, 7))          # bottom row = band 1, column 2 = Freeze
        self.tick()
        self.assertEqual(self.ops()[0], 1)
        self.assertEqual(self.p._bands[0]["sent"]["opIn"], 1.0)
        self.assertEqual(self.p._bands[0]["sent"]["itIn"], 1.0)
        self.s.handle(ev(LPP, "release", "pad", 0, 1, 7))
        self.tick()
        self.assertEqual(self.p._bands[0]["sent"]["opIn"], 1.0, "the operation stays on when the pad is let go")
        self.s.handle(ev(LPP, "press", "pad", 64, 2, 0))           # top row = band 8, column 3 = Stretch
        self.tick()
        self.assertEqual(self.ops()[7], 2)
        self.assertAlmostEqual(self.p._bands[7]["sent"]["itIn"], 64 / 127, places=2)

    def test_pressure_changes_the_intensity_while_held(self):
        self.s.handle(ev(LPP, "press", "pad", 40, 2, 5))           # band 3, Stretch
        self.s.handle(ev(LPP, "pressure", "pad", 120, 2, 5))
        self.tick()
        self.assertAlmostEqual(self.p._bands[2]["sent"]["itIn"], 120 / 127, places=2)
        self.s.handle(ev(LPP, "release", "pad", 0, 2, 5))
        self.s.handle(ev(LPP, "pressure", "pad", 10, 2, 5))
        self.tick()
        self.assertAlmostEqual(self.p._bands[2]["sent"]["itIn"], 120 / 127, places=2, msg="no pressure effect after release")

    def test_channel_pressure_follows_the_pad_held(self):
        self.s.handle(ev("Launchpad X", "press", "pad", 40, 1, 4))
        self.s.handle(ev("Launchpad X", "pressure", "pads", 100))
        self.tick()
        self.assertAlmostEqual(self.p._bands[3]["sent"]["itIn"], 100 / 127, places=2)

    def test_pitch_goes_up_with_pressure_and_down_with_shift(self):
        self.s.handle(ev(LPP, "press", "pad", 127, 3, 6))          # band 2, Pitch
        self.tick()
        self.assertEqual(self.p._bands[1]["sent"]["opIn"], 3.0)
        self.assertEqual(self.p._bands[1]["sent"]["itIn"], 1.0, "full pressure: an octave up")
        self.s.handle(ev(LPP, "press", "corner_top_left", 127))
        self.s.handle(ev(LPP, "press", "pad", 127, 3, 5))          # band 3, with Shift held
        self.tick()
        self.assertEqual(self.p._bands[2]["sent"]["itIn"], 0.0, "an octave down")
        self.s.handle(ev(LPP, "release", "corner_top_left", 0))

    def test_a_soft_press_still_does_something(self):
        self.s.handle(ev(LPP, "press", "pad", 1, 1, 7))
        self.tick()
        self.assertGreaterEqual(self.p._bands[0]["sent"]["itIn"], 0.2)

    def test_original_undoes_an_operation(self):
        self.s.handle(ev(LPP, "press", "pad", 100, 2, 7))
        self.s.handle(ev(LPP, "release", "pad", 0, 2, 7))
        self.s.handle(ev(LPP, "press", "pad", 100, 0, 7))
        self.s.handle(ev(LPP, "release", "pad", 0, 0, 7))
        self.tick()
        self.assertEqual(self.p._bands[0]["sent"]["opIn"], 0.0)

    def test_freeze_on_a_frozen_band_takes_a_new_picture(self):
        self.s.handle(ev(LPP, "press", "pad", 100, 1, 7))
        self.s.handle(ev(LPP, "release", "pad", 0, 1, 7))
        self.tick()
        self.s.handle(ev(LPP, "press", "pad", 100, 1, 7))
        self.tick()
        self.assertEqual(self.p._bands[0]["sent"]["opIn"], 0.0, "briefly off so the freeze lets go")
        for _ in range(12):
            self.tick(2)
            self.now += 0.02
        self.tick()
        self.assertEqual(self.p._bands[0]["sent"]["opIn"], 1.0, "then frozen again")

    def test_freeze_is_smooth_by_default_and_classic_is_a_switch(self):
        """0.10.2a1 (PRISM-G1): the band synths get the Freeze switch, the Freeze synths the time too."""
        self.assertEqual(self.p.params.value("prism.freeze_classic"), 0)
        self.assertEqual(self.p.params.value("prism.freeze_time"), 3.0)
        self.tick()
        self.assertEqual(self.p._bands[0]["sent"]["frzClassic"], 0.0)
        self.assertEqual(self.p._bands[0]["frz"]["sent"]["frzT"], 3.0)
        self.s.set_from_screen("prism.freeze_classic", 1)
        self.s.set_from_screen("prism.freeze_time", 6.0)
        self.tick()
        for b in self.p._bands:
            self.assertEqual(b["sent"]["frzClassic"], 1.0)
            self.assertEqual(b["frz"]["sent"]["frzClassic"], 1.0)
            self.assertEqual(b["frz"]["sent"]["frzT"], 6.0)

    def test_the_new_freeze_settings_are_inside_the_engine_ranges(self):
        from biome.engine.engine import AudioEngine as Engine
        for synth, pid, key in (("biome_prism_band", "prism.lens_amount", "lensAmt"),
                                ("biome_prism_frz", "prism.lens_amount", "lensAmt"),
                                ("biome_prism_band", "prism.gentle", "gentle"),
                                ("biome_prism_band", "prism.blend_time", "blendT"),
                                ("biome_prism_frzl", "prism.gentle", "gentle"),
                                ("biome_prism_band", "prism.freeze_classic", "frzClassic"),
                                ("biome_prism_frz", "prism.freeze_classic", "frzClassic"),
                                ("biome_prism_frz", "prism.freeze_time", "frzT")):
            ranges = Engine.INSTRUMENT_SYNTHS[synth]
            param = next(q for q in Prism.parameters() if q.id == pid)
            self.assertGreaterEqual(param.minimum, ranges[key][0])
            self.assertLessEqual(param.maximum, ranges[key][1])

    def test_columns_five_to_eight_are_smear_pulse_scatter_regenerate(self):
        self.tick()
        for column, op in ((4, 4), (5, 5), (6, 6), (7, 7)):
            self.s.handle(ev(LPP, "press", "pad", 90, column, 4))      # band 4
            self.s.handle(ev(LPP, "release", "pad", 0, column, 4))
            self.tick()
            self.assertEqual(self.p._bands[3]["sent"]["opIn"], float(op))
            self.assertAlmostEqual(self.p._bands[3]["sent"]["itIn"], 90 / 127, places=2)
        self.assertEqual([self.p.params["prism.op_4"].value_text()], ["Regenerate"])

    def test_pressure_changes_every_operation_but_pitch_goes_both_ways(self):
        for column in (4, 5, 6, 7):
            self.s.handle(ev(LPP, "press", "pad", 40, column, 3))      # band 5
            self.s.handle(ev(LPP, "pressure", "pad", 127, column, 3))
            self.tick()
            self.assertEqual(self.p._bands[4]["sent"]["itIn"], 1.0)
            self.s.handle(ev(LPP, "release", "pad", 0, column, 3))

    def test_movement_knobs_and_tempo_reach_the_synth(self):
        enc = {(a["strip"], a["row"]): a["parameter"] for a in load_mapping("prism")["encoders"]["assign"]
               if a["device"] == LCX}
        for strip in range(1, 9):
            self.assertEqual(enc[(strip, 2)], f"prism.mv_{strip}")
        self.s.set_from_screen("prism.mv_6", 0.9)
        self.s.set_from_screen("prism.tempo", 140)
        self.tick()
        self.assertAlmostEqual(self.p._bands[5]["sent"]["mvIn"], 0.9)
        self.assertEqual(self.p._sent["tempo"], 140.0)
        self.s.handle(ev(LCX, "press", "shift", 127))
        self.assertEqual(self.p.resolve("prism.it_5"), "prism.tempo")
        self.s.handle(ev(LCX, "release", "shift", 0))

    def test_solo_button_plus_a_row_pad_latches_a_solo(self):
        self.tick()
        self.s.handle(ev(LPP, "press", "left_4", 127))
        self.s.handle(ev(LPP, "press", "pad", 100, 0, 7))
        self.s.handle(ev(LPP, "release", "pad", 0, 0, 7))
        self.s.handle(ev(LPP, "release", "left_4", 0))
        self.tick()
        sent = self.p._sent
        self.assertEqual(sent["g1"], 1.0)
        for i in range(2, BANDS + 1):
            self.assertEqual(sent[f"g{i}"], 0.0)
        self.assertEqual(self.ops()[0], 0, "a solo press does not change the operation")
        self.s.handle(ev(LPP, "press", "left_4", 127))               # again: it lets go
        self.s.handle(ev(LPP, "press", "pad", 100, 0, 7))
        self.s.handle(ev(LPP, "release", "left_4", 0))
        self.tick()
        for i in range(1, BANDS + 1):
            self.assertEqual(self.p._sent[f"g{i}"], 1.0)

    def test_a_solo_overrides_a_mute(self):
        self.press(LPP, "track_select_1")
        self.s.handle(ev(LPP, "press", "left_4", 127))
        self.s.handle(ev(LPP, "press", "pad", 100, 0, 7))
        self.tick()
        self.assertEqual(self.p._sent["g1"], 1.0)

    def test_the_top_knobs_are_intensity_and_shift_gives_the_second_layer(self):
        enc = {(a["strip"], a["row"]): a["parameter"] for a in load_mapping("prism")["encoders"]["assign"]
               if a["device"] == LCX}
        for strip in range(1, 9):
            self.assertEqual(enc[(strip, 1)], f"prism.it_{strip}")
            self.assertEqual(enc[(strip, 3)], f"prism.pos_{strip}")
        self.assertEqual(self.p.resolve("prism.it_1"), "prism.it_1")
        self.s.handle(ev(LCX, "press", "shift", 127))
        self.assertEqual(self.p.resolve("prism.it_1"), "prism.in_level")
        self.assertEqual(self.p.resolve("prism.it_2"), "prism.level")
        self.assertEqual(self.p.resolve("prism.it_3"), "prism.shift")
        self.assertEqual(self.p.resolve("prism.it_4"), "prism.speed")
        self.assertEqual(self.p.resolve("prism.it_8"), "prism.it_8")
        self.assertEqual(self.p.resolve("prism.it_5"), "prism.tempo")
        self.assertEqual(self.p.resolve("prism.it_6"), "prism.it_6", "unlisted knobs stay")
        self.assertEqual(self.p.resolve("prism.pos_1"), "prism.pos_1")
        self.s.handle(ev(LCX, "release", "shift", 0))
        self.assertEqual(self.p.resolve("prism.it_1"), "prism.in_level", "a quick tap latches layer 2")
        self.s.handle(ev(LCX, "press", "shift", 127))
        self.s.handle(ev(LCX, "release", "shift", 0))
        self.assertEqual(self.p.resolve("prism.it_1"), "prism.it_1", "and again releases it")

    def test_the_screen_steps_a_bands_operation(self):
        self.p.handle_touch("operation", 2)
        self.assertEqual(self.ops()[2], 1)
        for _ in range(7):
            self.p.handle_touch("operation", 2)
        self.assertEqual(self.ops()[2], 0, "back to Original after Regenerate")

    def test_the_pad_lights_show_each_rows_operation(self):
        self.s.handle(ev(LPP, "press", "pad", 100, 2, 7))
        self.s.handle(ev(LPP, "release", "pad", 0, 2, 7))
        self.tick()
        driver = self.midi.driver(LPP)
        leds = self.p.led_state(LPP, driver)
        row = [sum(leds[driver.led_index("pad", x, 7)]) for x in range(8)]
        self.assertEqual(row.index(max(row)), 2, "the chosen operation is the brightest")
        self.assertGreater(row[6], 0, "every column is an operation now")

    def test_the_picture_names_the_operation(self):
        self.s.handle(ev(LPP, "press", "pad", 100, 1, 7))
        self.tick()
        band = self.p.visual_state()["bands"][0]
        self.assertEqual((band[7], band[8] > 0.5), (1, True))
        self.assertEqual(self.p.visual_state()["ops"][1], "Frz")

    def test_clear_also_puts_every_band_back_to_original(self):
        self.s.handle(ev(LPP, "press", "pad", 100, 2, 7))
        self.press(LPP, "left_3")
        self.assertEqual(self.ops(), [0] * 8)


class BandSynthTests(Base):
    """0.10.1a3: each band's operations run in their own synth, paused while it is on Original."""

    def setUp(self):
        super().setUp()
        from unittest import mock
        self.clock = [1000.0]
        patcher = mock.patch("biome.instruments.prism.time.monotonic", lambda: self.clock[0])
        patcher.start()
        self.addCleanup(patcher.stop)

    def calls(self, name):
        return self.engine.of(name)

    def test_eight_band_synths_start_paused_and_every_band_passes_through(self):
        self.p.activate()
        self.tick()
        self.assertEqual(len(self.calls("prism_band_on")), 8)
        self.assertEqual(self.calls("prism_band_run"), [])
        args = self.synths()[0][3]
        self.assertTrue(all(args[f"act{i}"] == 0.0 for i in range(1, 9)))
        self.assertIn("bus_base", args)

    def test_an_operation_wakes_its_band_and_is_heard_after_the_warm_up(self):
        self.p.activate()
        self.tick()
        self.s.handle(ev(LPP, "press", "pad", 127, 1, 7))          # band 1, Freeze
        self.tick()
        runs = self.calls("prism_band_run")
        self.assertEqual(len(runs), 1, "only that band wakes")
        self.assertTrue(runs[0][2])
        self.assertEqual(self.last_set()["act1"] if "act1" in self.last_set() else 0.0, 0.0,
                         "not heard until its history has filled")
        self.clock[0] += 0.6
        self.tick()
        self.assertEqual(self.p._sent["act1"], 1.0)
        self.assertEqual(self.p._sent["act2"], 0.0)

    def test_a_band_back_on_original_is_paused_after_its_operation_has_faded(self):
        self.s.set_from_screen("prism.freeze_classic", 1)           # (the smooth Freeze's synth is tested below)
        self.p.activate()
        self.tick()
        self.s.handle(ev(LPP, "press", "pad", 127, 1, 7))
        self.tick()
        self.clock[0] += 0.6
        self.tick()
        self.press(LPP, "pad", 0, 7)                                # Original again
        self.tick()
        self.assertEqual(self.p.params.value("prism.op_1"), 0)
        self.assertEqual(self.p._sent["act1"], 1.0, "still passing through its band synth")
        self.clock[0] += 3.0                                        # Blend time 2 s + 0.5
        self.tick()
        self.assertEqual(self.p._sent["act1"], 0.0)
        self.clock[0] += 0.5
        self.tick()
        runs = self.calls("prism_band_run")
        self.assertFalse(runs[-1][2], "then it is paused")

    def test_the_smooth_freeze_synth_runs_only_while_a_band_is_frozen_and_fading(self):
        """0.10.2a1: the smooth Freeze's synth is paused until Freeze is chosen (it costs nothing
        before), keeps running for the Freeze time after, then is paused with its weight cleared; the
        band's own synth stays awake meanwhile so the frozen sound is not cut short."""
        self.p.activate()
        self.tick()
        self.assertEqual(len(self.calls("prism_frz_on")), 8)
        self.assertEqual(self.calls("prism_frz_run"), [])
        self.s.handle(ev(LPP, "press", "pad", 127, 1, 7))          # band 1, Freeze
        self.tick()
        runs = self.calls("prism_frz_run")
        self.assertEqual([r[2] for r in runs], [True], "only band 1's Freeze synth wakes")
        self.clock[0] += 0.6
        self.tick()
        self.press(LPP, "pad", 0, 7)                                # Original again
        self.tick()
        self.clock[0] += 2.0                                        # past the band's usual 1.5 s
        self.tick()
        self.assertEqual(self.p._sent["act1"], 1.0, "its band synth waits for the Freeze to fade out")
        self.assertEqual(len(self.calls("prism_frz_run")), 1)
        self.clock[0] += 2.0                                        # Freeze time 3 s + tail
        self.tick()
        self.assertEqual([r[2] for r in self.calls("prism_frz_run")], [True, False])
        self.assertEqual(len(self.calls("prism_frz_clear")), 1, "the weight on its bus is cleared")
        self.clock[0] += 2.5
        self.tick()
        self.assertEqual(self.p._sent["act1"], 0.0, "then the band is back on its own path")

    def test_only_four_bands_use_the_full_freeze_synth_the_rest_use_the_lite_one(self):
        """0.10.2a2: Roy's mini dropped out with many bands frozen; the fifth and later smooth
        Freezes use a lighter synth."""
        self.p.activate()
        self.tick()
        for row in range(8):
            self.s.handle(ev(LPP, "press", "pad", 127, 1, 7 - row))
            self.tick()
        self.assertEqual(len(self.calls("prism_frz_on")), 8 + 4, "four lite synths are made when needed")
        lite = [c for c in self.calls("prism_frz_on") if c[4]]
        self.assertEqual(len(lite), 4)
        running = [r for r in self.calls("prism_frz_run") if r[2]]
        self.assertEqual(len(running), 8)
        full_nodes = {c[1] for c in self.calls("prism_frz_on") if not c[4]}
        self.assertEqual(sum(1 for r in running if r[1] in full_nodes), 4)

    def test_gentle_blend_settings_reach_the_band_synths(self):
        self.tick()
        self.assertEqual(self.p._bands[0]["sent"]["gentle"], 1.0)
        self.assertEqual(self.p._bands[0]["sent"]["blendT"], 2.0)
        self.s.set_from_screen("prism.gentle", 0)
        self.s.set_from_screen("prism.blend_time", 5.0)
        self.tick()
        self.assertEqual(self.p._bands[3]["sent"]["gentle"], 0.0)
        self.assertEqual(self.p._bands[3]["sent"]["blendT"], 5.0)
        self.assertEqual(self.p._bands[3]["frz"]["sent"]["gentle"], 0.0)

    def test_lens_amount_reaches_every_band_and_freeze_synth(self):
        self.tick()
        self.assertEqual(self.p._bands[0]["sent"]["lensAmt"], 1.0)
        self.s.set_from_screen("prism.lens_amount", 0.4)
        self.tick()
        for b in self.p._bands:
            self.assertEqual(b["sent"]["lensAmt"], 0.4)
            self.assertEqual(b["frz"]["sent"]["lensAmt"], 0.4)

    def test_clear_lets_a_smooth_freeze_fade_out_and_pauses_it(self):
        """Clear puts every band back on Original (0.10.1a22-a24); a frozen band's smooth Freeze
        synth then fades out over Freeze time and is paused, its bus weight cleared."""
        self.p.activate()
        self.tick()
        self.s.handle(ev(LPP, "press", "pad", 127, 1, 7))
        self.tick()
        self.clock[0] += 0.6
        self.tick()
        self.p.clear_bands()
        self.tick()
        self.assertEqual(self.p.params.value("prism.op_1"), 0)
        self.clock[0] += 5.0
        self.tick()
        self.assertEqual([r[2] for r in self.calls("prism_frz_run")], [True, False])
        self.assertEqual(len(self.calls("prism_frz_clear")), 1)

    def test_classic_freeze_does_not_wake_the_smooth_synth(self):
        self.s.set_from_screen("prism.freeze_classic", 1)
        self.p.activate()
        self.tick()
        self.s.handle(ev(LPP, "press", "pad", 127, 1, 7))
        self.tick()
        self.assertEqual(self.calls("prism_frz_run"), [])
        self.assertTrue(self.calls("prism_band_run")[-1][2])

    def test_releasing_frees_the_band_synths(self):
        self.p.activate()
        self.tick()
        self.p.release_all()
        (freed,) = self.calls("prism_release")
        self.assertEqual(len(freed[2]), 16, "eight band synths and eight Freeze synths")


class PrismSynthDefTests(unittest.TestCase):
    def test_the_compiled_synthdef_is_committed(self):
        root = Path(__file__).resolve().parents[1] / "sc" / "synthdefs"
        self.assertTrue((root / "biome_prism.scd").exists())
        self.assertTrue((root / "biome_prism.scsyndef").exists())
        self.assertTrue((root / "biome_prism_band.scd").exists())
        self.assertTrue((root / "biome_prism_band.scsyndef").exists())

    def test_the_engine_knows_every_value_the_instrument_sends(self):
        from biome.engine.engine import AudioEngine
        ranges = AudioEngine.INSTRUMENT_SYNTHS["biome_prism"]
        s = Base()
        s.setUp()
        for name in s.p._wanted():
            self.assertIn(name, ranges)


if __name__ == "__main__":
    unittest.main()


class PresetPadTests(Base):
    """0.9.0rc2: on the Presets page the pad grid chooses presets."""

    def test_pads_recall_presets_and_light_the_current_one(self):
        recalled = []
        self.s.preset_pad = lambda i, save=False: recalled.append(i)
        self.s.preset_slots = lambda: (("factory", "factory", "user"), 1, -1)
        self.s.open_page("presets")
        self.press(LPP, "pad", 1, 0)
        self.press(LPP, "pad", 0, 1)                     # the ninth pad
        self.assertEqual(recalled, [1, 8])
        driver = self.midi.driver(LPP)
        leds = self.s.desired_leds(LPP)
        self.assertEqual(leds[driver.led_index("pad", 1, 0)], (127, 127, 127))
        self.assertNotEqual(leds[driver.led_index("pad", 0, 0)], (0, 0, 0))
        self.assertEqual(leds[driver.led_index("pad", 3, 0)], (0, 0, 0))
        self.assertEqual(leds[driver.led_index("pad", 2, 0)], (0, 50, 80))     # a user preset


class OperationGlideTests(Base):
    """0.9.0: a recall or scene that changes an operation fades through the neutral amount."""

    def run_for(self, seconds, step=0.25):
        t = 0.0
        while t < seconds:
            self.now += step
            self.s.tick()
            self.p.update(self.now)
            t += step

    def test_operation_change_glides_over_the_fade(self):
        v = self.s.params.value
        self.s._set("prism.op_3", 2)
        self.s._set("prism.it_3", 0.8)
        self.s.apply_values({"prism.op_3": 5, "prism.it_3": 0.6}, 8.0)
        self.assertEqual(v("prism.op_3"), 2)                      # not yet
        self.run_for(2.0)
        self.assertEqual(v("prism.op_3"), 2)
        self.assertLess(v("prism.it_3"), 0.8)                     # the old one is fading out
        self.run_for(3.0)                                         # past the half
        self.assertEqual(v("prism.op_3"), 5)
        self.assertLess(v("prism.it_3"), 0.6)                     # new one rising
        self.run_for(4.0)
        self.assertEqual(v("prism.op_3"), 5)
        self.assertAlmostEqual(v("prism.it_3"), 0.6, places=3)

    def test_to_original_fades_out_then_switches(self):
        v = self.s.params.value
        self.s._set("prism.op_2", 6)
        self.s._set("prism.it_2", 1.0)
        self.s.apply_values({"prism.op_2": 0, "prism.it_2": 0.5}, 8.0)
        self.run_for(4.0)
        self.assertEqual(v("prism.op_2"), 6)
        self.run_for(5.0)
        self.assertEqual(v("prism.op_2"), 0)

    def test_a_hand_on_the_band_ends_its_glide(self):
        self.s._set("prism.op_4", 1)
        self.s.apply_values({"prism.op_4": 4}, 8.0)
        self.run_for(1.0)
        self.s._set("prism.it_4", 0.3)                            # the player moves the amount
        self.run_for(10.0)
        self.assertEqual(self.s.params.value("prism.op_4"), 1)
