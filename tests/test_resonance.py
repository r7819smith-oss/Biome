"""RESONANCE, RS-A: the sculpture of sixteen objects struck on the pads and screen, their
materials, damping, lights and picture state (DESIGN_SPEC.md 7.5). Fake engine and
controllers; the SynthDef itself is checked in a real audio server in
test_scsynth_integration."""

import unittest

from biome.core.parameters import build_parameters
from biome.core.session import PlaySession
from legacy_lcxl import legacy_mapping as load_mapping
from biome.hal.controllers import load_profiles
from biome.hal.midi import ControlEvent, MidiManager
from biome.instruments import INSTRUMENTS
from biome.instruments.placeholders import PLACEHOLDERS
from biome.instruments.resonance import (MAX_STRIKES_PER_S, OBJECTS, Resonance, degree_of,
                                         object_hz, object_of_pad, place_of_pad)
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_session import FakeEngine

LPP = "Launchpad Pro MK3"
LCX = "Launch Control XL 3"


def ev(device, kind, control, value=0, x=None, y=None):
    return ControlEvent(device, kind, control, value, x, y)


class Base(unittest.TestCase):
    coupling = 0.0          # the older tests count single strikes: no sympathetic ones

    def setUp(self):
        self.now = 100.0
        self.midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        self.midi.poll(force=True)
        self.engine = FakeEngine()
        self.logged = []
        self.s = PlaySession(self.engine, self.midi, build_parameters(Resonance, -18.0),
                             load_mapping("resonance"), Resonance, clock=lambda: self.now,
                             log=self.logged.append)
        for e in self.midi.drain():
            self.s.handle(e)
        self.r = self.s.instrument
        self.started_in_rhythm = bool(self.r.rhythm)       # 0.10.1a2: the default is Rhythm mode
        self.started_coupling = self.s.params["resonance.coupling"].value
        self.s.params["resonance.rhythm"].set(0)           # the older tests play the sculpture
        if self.coupling is not None:
            self.s.params["resonance.coupling"].set(self.coupling)
        else:                                              # these tests want the sculpture's own Coupling
            self.s.params["resonance.coupling"].set(0.35)
            self.r._coupling_saved = None
        self.s.tick()

    def run_for(self, seconds, step=0.02):
        for _ in range(int(round(seconds / step))):
            self.now += step
            self.s.tick()

    def press(self, x, y, velocity=100):
        self.s.handle(ev(LPP, "press", "pad", velocity, x, y))
        self.s.handle(ev(LPP, "release", "pad", 0, x, y))

    def button(self, device, control, **kw):
        self.s.handle(ev(device, "press", control, 127))
        self.s.handle(ev(device, "release", control, 0))

    def strikes(self):
        return [c for c in self.engine.of("synth_on") if c[2] == "biome_res_modal"]


class ResonanceTests(Base):
    def test_it_starts_in_rhythm_mode_with_coupling_off(self):
        """0.10.1a2 (Roy): RESONANCE defaults to Rhythm mode, which starts with Coupling off."""
        self.assertTrue(self.started_in_rhythm)
        self.assertEqual(self.started_coupling, 0.0)

    def test_is_a_real_instrument(self):
        self.assertIs(INSTRUMENTS["resonance"], Resonance)
        self.assertTrue(Resonance.available)
        self.assertNotIn(Resonance, PLACEHOLDERS)
        self.assertEqual([c.name for c in INSTRUMENTS.values()][-1], "RESONANCE")

    def test_a_pad_strikes_its_object(self):
        self.press(0, 7)
        (call,) = self.strikes()
        args = call[3]
        self.assertGreater(args["amp"], 0)
        self.assertLessEqual(args["amp"], 0.25)
        self.assertEqual(args["material"], 0, "the bottom row is wood")
        self.assertEqual(self.r.selected, 12)

    def test_pitch_rises_to_the_right_and_up(self):
        hz = [object_hz(degree_of(o), 9, 0) for o in range(OBJECTS)]
        bottom_left, bottom_right = hz[12], hz[15]
        self.assertGreater(bottom_right, bottom_left)
        self.assertGreater(hz[8], hz[15] * 0.99, "the row above starts above the row below's end")
        self.assertEqual(max(hz), hz[3])
        self.assertEqual(min(hz), bottom_left)

    def test_where_it_is_struck(self):
        self.assertEqual(object_of_pad(0, 0), 0)
        self.assertEqual(object_of_pad(7, 7), 15)
        self.assertEqual(object_of_pad(3, 2), 5)
        self.assertLess(place_of_pad(0, 1), place_of_pad(1, 1))
        self.assertLess(place_of_pad(1, 1), place_of_pad(0, 0))
        self.assertLess(place_of_pad(0, 0), place_of_pad(1, 0))
        self.press(0, 5)
        self.press(1, 4)
        low, high = (c[3]["place"] for c in self.strikes())
        self.assertLess(low, high)

    def test_harder_is_louder(self):
        self.press(0, 7, 30)
        self.run_for(0.1)
        self.press(0, 7, 120)
        soft, hard = (c[3]["amp"] for c in self.strikes())
        self.assertLess(soft, hard)

    def test_shift_and_a_pad_change_the_material_without_a_sound(self):
        before = self.r.materials[12]
        self.s.handle(ev(LPP, "press", "corner_top_left", 127))
        self.press(0, 7)
        self.s.handle(ev(LPP, "release", "corner_top_left", 0))
        self.assertEqual(self.r.materials[12], (before + 1) % 3)
        self.assertEqual(self.strikes(), [])
        self.press(0, 7)
        self.assertEqual(self.strikes()[0][3]["material"], (before + 1) % 3)

    def test_clear_then_a_pad_silences_the_object(self):
        self.press(0, 7)
        node = self.strikes()[0][1]
        self.button(LPP, "left_3")
        self.press(0, 7)
        self.assertIn(("synth_release", node, 0.12), self.engine.of("synth_release"))
        self.assertEqual(self.r.energy[12], 0.0)
        self.press(0, 7)
        self.assertEqual(len(self.strikes()), 2, "the next press strikes again")

    def test_striking_again_fades_the_last_ring(self):
        self.press(0, 7)
        first = self.strikes()[0][1]
        self.run_for(0.2)
        self.press(0, 7)
        self.assertEqual([c[1] for c in self.engine.of("synth_release")], [first])

    def test_strikes_a_second_are_bounded(self):
        for i in range(MAX_STRIKES_PER_S + 10):
            self.press(i % 8, 7)
        self.assertEqual(len(self.strikes()), MAX_STRIKES_PER_S)
        self.assertGreater(self.r.strikes_dropped, 0)
        self.run_for(1.1)
        self.press(0, 7)
        self.assertEqual(len(self.strikes()), MAX_STRIKES_PER_S + 1)

    def test_a_muted_material_is_silent(self):
        self.s.handle(ev(LCX, "press", "button_upper", 127, x=0))      # strip 1 upper: mute Wood
        self.s.handle(ev(LCX, "release", "button_upper", 0, x=0))
        self.assertIn(0, self.r.muted)
        self.press(0, 7)
        self.assertEqual(self.strikes(), [])

    def test_energy_fades_and_the_count_follows(self):
        self.press(0, 7)
        self.assertEqual(self.r.sounding, 1)
        self.run_for(6.0)
        self.assertEqual(self.r.sounding, 0)

    def test_the_lights_show_materials_and_energy(self):
        driver = self.midi.driver(LPP)
        idx = lambda x, y: driver.led_index("pad", x, y)
        leds = self.s.desired_leds(LPP)
        quiet = leds[idx(0, 7)]
        self.press(0, 7)
        self.run_for(0.2)
        loud = self.s.desired_leds(LPP)[idx(2, 7)]    # the next object is not lit up
        mine = self.s.desired_leds(LPP)[idx(1, 7)]
        self.assertGreater(sum(mine), sum(quiet))
        self.assertGreater(sum(mine), sum(loud))

    def test_screen_touch_strikes_and_arms(self):
        self.r.handle_touch("pad", (0, 7, True))
        self.r.handle_touch("pad", (0, 7, False))
        self.assertEqual(len(self.strikes()), 1)
        self.r.handle_touch("damp", True)
        self.assertTrue(self.r.visual_state()["damp"])
        self.r.handle_touch("pad", (0, 7, True))
        self.assertEqual(self.r.energy[12], 0.0)
        self.r.handle_touch("material", True)
        self.assertTrue(self.r.visual_state()["material"])
        self.r.handle_touch("pad", (0, 7, True))
        self.assertEqual(self.r.materials[12], 1)
        self.assertFalse(self.r.visual_state()["material"])

    def test_visual_state_has_sixteen_nodes(self):
        v = self.r.visual_state()
        self.assertEqual(v["sculpt"], 4)
        self.assertEqual(len(v["nodes"]), 16)

    def test_knobs_reach_the_strike(self):
        self.s.params["resonance.damping"].set(1.0)
        self.s.params["resonance.stiffness"].set(0.9)
        self.s.params["resonance.tension"].set(1.0)
        self.press(0, 7)
        args = self.strikes()[0][3]
        self.assertEqual(args["damping"], 1.0)
        self.assertAlmostEqual(args["stiff"], 0.9)
        self.assertGreater(args["freq"], object_hz(0, 9, 0) * 1.4, "tension raises the pitch")

    def test_scene_state_keeps_materials(self):
        self.r.materials[3] = 2
        state = self.r.save_state()
        self.r.materials[3] = 0
        self.r.restore_state(state)
        self.assertEqual(self.r.materials[3], 2)
        self.r.restore_state({"materials": [9] * 3})        # bad state: ignored
        self.assertEqual(self.r.materials[3], 2)

    def test_deactivating_releases_everything(self):
        self.press(0, 7)
        self.press(7, 0)
        self.r.deactivate()
        self.assertEqual(len(self.engine.of("synth_release")), 2)
        self.assertEqual(self.r.sounding, 0)


class CouplingBowFreezeTests(Base):
    coupling = None         # the default coupling

    def at(self, bx, by):
        return [c for c in self.strikes()]

    def test_a_strike_moves_its_neighbours_a_little_later(self):
        self.press(2, 5)                                     # object 9 (second column, third row)
        self.assertEqual(len(self.strikes()), 1, "the neighbours wait their turn")
        self.run_for(0.5)
        calls = self.strikes()
        self.assertGreater(len(calls), 1)
        first = calls[0][3]["amp"]
        for c in calls[1:]:
            self.assertLess(c[3]["amp"], first, "a passed-on strike is weaker")
        self.assertTrue(self.r.pulses or self.r.coupled_played)

    def test_no_coupling_no_neighbours(self):
        self.s.params["resonance.coupling"].set(0.0)
        self.press(2, 5)
        self.run_for(1.0)
        self.assertEqual(len(self.strikes()), 1)

    def test_it_dies_out_and_never_runs_away(self):
        self.s.params["resonance.coupling"].set(1.0)
        self.s.params["resonance.transfer"].set(1.0)
        self.press(2, 5, 127)
        self.run_for(4.0)
        n = len(self.strikes())
        self.assertLess(n, 60, "bounded by hops, refractory time and the per-second cap")
        self.run_for(3.0)
        self.assertEqual(len(self.strikes()), n, "nothing more happens by itself")
        self.assertEqual(self.r._queue, [])

    def test_energy_movement_sets_how_fast(self):
        self.s.params["resonance.movement"].set(1.0)
        self.press(2, 5)
        self.run_for(0.06)
        fast = len(self.strikes())
        self.assertGreater(fast, 1)

    def test_a_muted_neighbour_stays_quiet(self):
        for m in (0, 1, 2):
            self.r.muted.add(m)
        self.press(2, 5)                                      # muted itself
        self.run_for(1.0)
        self.assertEqual(self.strikes(), [])

    def test_pressure_bows_and_release_stops_it(self):
        self.s.params["resonance.coupling"].set(0.0)
        self.s.handle(ev(LPP, "press", "pad", 100, 0, 7))
        node = self.strikes()[0][1]
        self.s.handle(ev(LPP, "pressure", "pad", 100, 0, 7))
        sets = [c for c in self.engine.of("synth_set") if c[1] == node]
        self.assertTrue(sets and sets[-1][2]["bow"] > 0.5)
        self.assertGreater(sets[-1][2]["amp"], 0)
        self.assertGreater(self.r.energy[12], 0.5)
        self.s.handle(ev(LPP, "release", "pad", 0, 0, 7))
        last = [c for c in self.engine.of("synth_set") if c[1] == node][-1]
        self.assertEqual(last[2]["bow"], 0.0)

    def test_a_resting_finger_does_not_bow(self):
        self.s.params["resonance.coupling"].set(0.0)
        self.s.handle(ev(LPP, "press", "pad", 100, 0, 7))
        self.s.handle(ev(LPP, "pressure", "pad", 10, 0, 7))
        self.assertEqual(self.engine.of("synth_set"), [])

    def test_holding_on_the_screen_bows_gently(self):
        self.s.params["resonance.coupling"].set(0.0)
        self.r.handle_touch("pad", (0, 7, True))
        self.run_for(0.5)
        self.assertTrue(any(c[2].get("bow") for c in self.engine.of("synth_set")))
        self.r.handle_touch("pad", (0, 7, False))
        self.assertEqual(self.engine.of("synth_set")[-1][2]["bow"], 0.0)

    def test_freeze_holds_everything_and_unfreeze_lets_go(self):
        self.s.params["resonance.coupling"].set(0.0)
        self.press(0, 7)
        node = self.strikes()[0][1]
        self.button(LPP, "left_7")
        self.assertTrue(self.r.frozen)
        self.assertIn(("synth_set", node, {"hold": 1.0}), self.engine.of("synth_set"))
        self.press(2, 7)
        self.assertEqual(self.strikes()[1][3]["hold"], 1.0, "new strikes ring on too")
        self.run_for(8.0)
        self.assertEqual(self.r.sounding, 2, "frozen objects keep their light")
        self.button(LPP, "left_7")
        self.assertFalse(self.r.frozen)
        self.assertIn(("synth_set", node, {"hold": 0.0}), self.engine.of("synth_set"))
        self.run_for(8.0)
        self.assertEqual(self.r.sounding, 0)

    def test_random_variation_and_energy_change_the_strike(self):
        self.s.params["resonance.coupling"].set(0.0)
        self.s.params["resonance.random"].set(1.0)
        for _ in range(4):
            self.run_for(0.1)
            self.press(0, 7)
        freqs = {round(c[3]["freq"], 3) for c in self.strikes()}
        self.assertGreater(len(freqs), 1)
        self.s.params["resonance.random"].set(0.0)
        self.s.params["resonance.energy"].set(0.0)
        self.run_for(0.2)
        self.press(0, 7)
        self.s.params["resonance.energy"].set(1.0)
        self.run_for(0.2)
        self.press(0, 7)
        low, high = self.strikes()[-2][3]["amp"], self.strikes()[-1][3]["amp"]
        self.assertLess(low, high)

    def test_pulses_are_in_the_picture_state(self):
        self.press(2, 5)
        self.run_for(0.4)
        v = self.r.visual_state()
        self.assertIn("pulses", v)
        self.assertIn("frozen", v)


class SourcesTests(Base):
    """RS-C: six materials, a library sound as the strike, and Live input."""

    def test_there_are_six_materials_and_a_press_goes_through_all_of_them(self):
        from biome.instruments.resonance import MATERIALS, MATERIAL_COLOURS
        self.assertEqual(len(MATERIALS), 6)
        self.assertEqual(len(MATERIAL_COLOURS), 6)
        start = self.r.materials[12]
        seen = []
        for _ in range(6):
            self.s.handle(ev(LPP, "press", "corner_top_left", 127))
            self.press(0, 7)
            self.s.handle(ev(LPP, "release", "corner_top_left", 0))
            seen.append(self.r.materials[12])
        self.assertEqual(sorted(seen), [0, 1, 2, 3, 4, 5])
        self.assertEqual(self.r.materials[12], start)

    def test_the_new_materials_strike_with_their_number(self):
        for m in (3, 4, 5):
            self.r.materials[12] = m
            self.run_for(0.1)
            self.press(0, 7)
            self.assertEqual(self.strikes()[-1][3]["material"], m)

    def test_upper_buttons_four_to_six_mute_the_new_materials(self):
        self.s.handle(ev(LCX, "press", "button_upper", 127, x=4))
        self.s.handle(ev(LCX, "release", "button_upper", 0, x=4))
        self.assertIn(4, self.r.muted)
        self.r.materials[12] = 4
        self.press(0, 7)
        self.assertEqual(self.strikes(), [])

    def test_a_scene_keeps_the_new_materials(self):
        self.r.materials[5] = 5
        state = self.r.save_state()
        self.r.materials[5] = 0
        self.r.restore_state(state)
        self.assertEqual(self.r.materials[5], 5)
        self.r.restore_state({"materials": [7] * 16})
        self.assertEqual(self.r.materials[5], 0, "a bad number becomes wood, never an error")

    def test_the_click_is_the_default_strike_and_the_sample_needs_its_buffer(self):
        self.press(0, 7)
        self.assertEqual(self.engine.of("synth_on")[-1][2], "biome_res_modal")
        self.s.params["resonance.exciter"].set(1)
        self.run_for(0.1)
        self.press(0, 7)
        self.assertEqual(self.engine.of("synth_on")[-1][2], "biome_res_modal", "not loaded: the click")
        self.r.sound.buffer = lambda: 800
        self.run_for(0.1)
        self.press(0, 7)
        call = self.engine.of("synth_on")[-1]
        self.assertEqual(call[2], "biome_res_modal_s")
        self.assertEqual(call[3]["buf"], 800)
        self.assertTrue(0 <= call[3]["start"] <= 1)

    def test_a_sample_strike_is_heard_and_every_kind_of_strike_uses_it(self):
        """0.8.0a6 (Roy heard no sample): the slice is also heard as recorded (Sample heard in the
        strike), and pad, sympathetic and input strikes all use the sample."""
        self.r.sound.buffer = lambda: 800
        self.s.params["resonance.exciter"].set(1)
        self.s.params["resonance.coupling"].set(0.8)
        self.s.params["resonance.sample_start"].set(0.25)
        self.s.params["resonance.sample_length"].set(0.5)
        level = [0.0]
        self.s.input_level = lambda: level[0]
        self.s.params["resonance.input_strike"].set(1)
        self.run_for(0.3)
        self.press(2, 5)
        self.run_for(0.6)
        level[0] = 0.6
        self.run_for(0.1)
        calls = self.engine.of("synth_on")
        self.assertGreater(len(calls), 3, "pad, neighbours and the input strike")
        for c in calls:
            self.assertEqual(c[2], "biome_res_modal_s")
            self.assertEqual(c[3]["buf"], 800)
            self.assertAlmostEqual(c[3]["slen"], 0.5)
            self.assertAlmostEqual(c[3]["dry"], 0.7)
            self.assertAlmostEqual(c[3]["start"], 0.25)

    def test_input_sensitivity_decides_what_strikes(self):
        level = [0.0]
        self.s.input_level = lambda: level[0]
        self.s.params["resonance.input_strike"].set(1)
        self.s.params["resonance.input_sensitivity"].set(0.0)
        self.run_for(0.3)
        level[0] = 0.1                                   # a faint sound: not enough when insensitive
        self.run_for(0.1)
        self.assertEqual(self.strikes(), [])
        level[0] = 0.0
        self.run_for(0.3)
        self.s.params["resonance.input_sensitivity"].set(1.0)
        self.run_for(0.1)
        level[0] = 0.1
        self.run_for(0.1)
        self.assertEqual(len(self.strikes()), 1)

    def test_the_picture_names_the_strike_sound_and_how_to_change_it(self):
        self.assertIn("click", " ".join(self.r.visual_state()["info"]))
        self.s.handle(ev(LCX, "press", "button_lower", 127, x=1))      # Strike with: Sample
        self.assertEqual(self.s.params.value("resonance.exciter"), 1)
        info = " ".join(self.r.visual_state()["info"])
        self.assertIn("sample Pulse", info)
        self.assertIn("Samples", info)
        self.assertTrue(any("Use for Strike" in t for t in self.logged))

    def test_the_strike_sound_is_a_sample_slot(self):
        self.assertEqual(self.r.sample_choices(), {"strike": "Pulse.wav"})
        self.r.use_samples({"strike": "Mist.wav"})
        self.assertEqual(self.r.sample_choices(), {"strike": "Mist.wav"})
        self.r.use_samples({})
        self.assertEqual(self.r.sample_choices(), {"strike": "Pulse.wav"})
        self.assertFalse(self.r.sample_slot_in_use("strike"))
        self.s.params["resonance.exciter"].set(1)
        self.assertTrue(self.r.sample_slot_in_use("strike"))

    def test_the_old_ringing_switch_is_hidden_but_still_works_when_set(self):
        """0.9.0a8 (Roy's pick): no button or Controls entry for ringing objects with the live input."""
        self.assertEqual(self.s.params.value("resonance.input"), 0)
        self.assertNotIn("resonance.input", [pid for g in self.r.control_groups() for pid in g[2]])
        self.assertFalse(any(a["action"] == "input" for a in load_mapping("resonance")["buttons"]["assign"]))
        self.press(0, 7)
        self.assertEqual(self.strikes()[0][3]["in_amt"], 0.0)
        node = self.strikes()[0][1]
        self.s.set_from_screen("resonance.input", 1)
        self.assertIn(("synth_set", node, {"in_amt": 0.3}), self.engine.of("synth_set"))
        self.run_for(0.1)
        self.press(2, 7)
        self.assertAlmostEqual(self.strikes()[-1][3]["in_amt"], 0.3)

    def test_strike_with_steps_click_sample_input_and_input_strikes_with_a_slice_of_the_input(self):
        press = lambda: (self.s.handle(ev(LCX, "press", "button_lower", 127, x=1)),
                         self.s.handle(ev(LCX, "release", "button_lower", 0, x=1)))
        press(); self.assertEqual(self.s.params.value("resonance.exciter"), 1)
        press(); self.assertEqual(self.s.params.value("resonance.exciter"), 2)
        self.assertTrue(any("slice of the live input" in t for t in self.logged))
        self.press(0, 7)
        call = [c for c in self.engine.of("synth_on") if c[2] == "biome_res_modal_i"][-1]
        self.assertAlmostEqual(call[3]["in_amt"], 0.3, msg="Input level")
        self.assertAlmostEqual(call[3]["slen"], self.s.params.value("resonance.sample_length"))
        self.assertTrue(any("live input" in l for l in self.r._info()))
        press(); self.assertEqual(self.s.params.value("resonance.exciter"), 0)

    def test_a_sudden_input_sound_strikes_the_selected_object(self):
        level = [0.0]
        self.s.input_level = lambda: level[0]
        self.run_for(0.2)
        level[0] = 0.4
        self.run_for(0.2)
        self.assertEqual(self.strikes(), [], "off by default")
        self.s.params["resonance.input_strike"].set(1)
        level[0] = 0.0
        self.run_for(0.3)
        self.press(2, 7)                                 # choose object 13
        n = len(self.strikes())
        level[0] = 0.5                                   # a clap
        self.run_for(0.04)
        new = self.strikes()[n:]
        self.assertEqual(len(new), 1)
        self.assertEqual(self.engine.of("synth_on")[-1][3]["material"], self.r.materials[13])
        self.assertGreater(new[0][3]["amp"], 0)
        self.run_for(1.0)
        self.assertEqual(len(self.strikes()), n + 1, "a steady sound does not strike again")
        self.assertEqual(self.r.input_strikes, 1)
        level[0] = 0.0
        self.run_for(0.5)
        level[0] = 0.5
        self.run_for(0.04)
        self.assertEqual(len(self.strikes()), n + 2, "the next clap does")

    def test_input_strikes_has_a_button_and_a_warning(self):
        self.s.handle(ev(LCX, "press", "button_lower", 127, x=2))
        self.s.handle(ev(LCX, "release", "button_lower", 0, x=2))
        self.assertEqual(self.s.params.value("resonance.input_strike"), 1)
        self.assertTrue(any("headphones" in t for t in self.logged))


if __name__ == "__main__":
    unittest.main()
