"""PRISM, PR-A: the eight bands, their levels, mutes, solos and positions, the source
switches (line in off at start), meters, lights and picture state (DESIGN_SPEC.md 7.4).
Fake engine and controllers; the SynthDef itself is checked in a real audio server in
test_scsynth_integration."""

import json
import unittest
from pathlib import Path

from biome.core.parameters import build_parameters
from biome.core.session import PlaySession, load_mapping
from biome.hal.controllers import load_profiles
from biome.hal.midi import ControlEvent, MidiManager
from biome.instruments import INSTRUMENTS
from biome.instruments.placeholders import PLACEHOLDERS
from biome.instruments.prism import BANDS, BAND_COLOURS, FEEDBACK_WARNING, Prism, band_of_row, crossovers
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

    def test_holding_the_left_pad_of_a_row_solos_that_band(self):
        self.p.activate()
        self.tick()
        self.s.handle(ev(LPP, "press", "pad", 100, 0, 7))        # the bottom row is band 1
        self.tick()
        sent = self.p._sent
        self.assertEqual(sent["g1"], 1.0)
        for i in range(2, BANDS + 1):
            self.assertEqual(sent[f"g{i}"], 0.0)
        self.s.handle(ev(LPP, "release", "pad", 0, 0, 7))
        self.tick()
        for i in range(1, BANDS + 1):
            self.assertEqual(self.p._sent[f"g{i}"], 1.0)

    def test_a_solo_overrides_a_mute(self):
        self.p.activate()
        self.press(LPP, "track_select_1")
        self.s.handle(ev(LPP, "press", "pad", 100, 0, 7))
        self.tick()
        self.assertEqual(self.p._sent["g1"], 1.0)

    def test_top_row_is_the_highest_band(self):
        self.assertEqual(band_of_row(0), 7)
        self.assertEqual(band_of_row(7), 0)

    def test_other_columns_wait_for_the_next_milestone(self):
        self.p.activate()
        self.tick()
        before = len(self.engine.of("synth_set"))
        self.s.handle(ev(LPP, "press", "pad", 100, 3, 2))
        self.tick()
        self.assertEqual(len(self.engine.of("synth_set")), before)
        self.assertTrue(any("next milestones" in m for m in self.logged))

    def test_band_levels_are_tapered_and_positions_pass_through(self):
        self.p.activate()
        self.tick()
        self.s.set_from_screen("prism.band_4", 0.5)
        self.s.set_from_screen("prism.pos_4", -0.8)
        self.tick()
        sent = self.last_set()
        self.assertAlmostEqual(sent["g4"], 0.25)
        self.assertAlmostEqual(sent["p4"], -0.8)

    def test_launch_control_faders_set_band_levels_and_fader_8_stays_master(self):
        assigned = {a["parameter"] for a in load_mapping("prism")["faders"]["assign"]} - {"master.volume"}
        self.assertEqual(assigned, {f"prism.band_{i}" for i in range(1, 8)})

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

    def test_the_line_in_is_kept_off_the_phone_page(self):
        from biome.web.server import LEFT_OUT
        self.assertIn("prism.live", LEFT_OUT)

    def test_clear_brings_every_band_back(self):
        self.p.activate()
        self.press(LPP, "track_select_2")
        self.s.set_from_screen("prism.pos_5", 0.7)
        self.press(LPP, "left_3")
        self.tick()
        self.assertEqual(self.p.muted, set())
        self.assertEqual(self.p.params.value("prism.pos_5"), 0.0)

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


class PrismSynthDefTests(unittest.TestCase):
    def test_the_compiled_synthdef_is_committed(self):
        root = Path(__file__).resolve().parents[1] / "sc" / "synthdefs"
        self.assertTrue((root / "biome_prism.scd").exists())
        self.assertTrue((root / "biome_prism.scsyndef").exists())

    def test_the_engine_knows_every_value_the_instrument_sends(self):
        from biome.engine.engine import AudioEngine
        ranges = AudioEngine.INSTRUMENT_SYNTHS["biome_prism"]
        s = Base()
        s.setUp()
        for name in s.p._wanted():
            self.assertIn(name, ranges)


if __name__ == "__main__":
    unittest.main()
