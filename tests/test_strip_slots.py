"""MYCELIUM second growth, SG-C: strip slots. Each of the five strips plays a species
chosen per preset; controls, buttons and lights follow it."""

import unittest

from biome.core.parameters import build_parameters
from biome.core.session import PlaySession
from legacy_lcxl import legacy_mapping as load_mapping
from biome.hal.controllers import load_profiles
from biome.hal.events import ControlEvent
from biome.hal.midi import MidiManager
from biome.instruments.mycelium import SPECIES_LED, Mycelium
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_session import FakeEngine

LPP, LCX = "Launchpad Pro MK3", "Launch Control XL 3"
DRONE, MIST, PLUCK, PULSE, BLOOM = range(5)


class StripSlotTests(unittest.TestCase):
    def setUp(self):
        self.t = 100.0
        self.midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        self.midi.poll(force=True)
        self.log = []
        self.s = PlaySession(FakeEngine(), self.midi, build_parameters(Mycelium, -18.0),
                             load_mapping("mycelium"), Mycelium, clock=lambda: self.t,
                             log=self.log.append)
        for e in self.midi.drain():
            self.s.handle(e)
        self.m = self.s.instrument
        self.steps = []
        self.s.preset_step = self.steps.append

    def press(self, device, control, strip=None, pressed=True):
        self.s.handle(ControlEvent(device, "press" if pressed else "release", control,
                                   127 if pressed else 0, strip))

    def strips(self):
        return [int(self.s.params.value(f"mycelium.strip_{k}")) for k in range(1, 6)]

    def test_defaults_are_the_familiar_layout(self):
        self.assertEqual(self.strips(), [DRONE, MIST, PLUCK, PULSE, BLOOM])
        self.assertEqual(self.m.resolve("mycelium.strip_3.top"), "mycelium.pluck_density")

    def test_setting_a_strip_swaps_so_no_species_is_doubled(self):
        self.s.set_from_screen("mycelium.strip_1", PULSE)
        self.assertEqual(self.strips(), [PULSE, MIST, PLUCK, DRONE, BLOOM])
        self.assertIn("Strip 1: Pulse, strip 4: Drone", self.log[-1])

    def test_a_preset_can_rearrange_all_five(self):
        target = [BLOOM, PULSE, DRONE, MIST, PLUCK]
        values = dict(self.s.instrument_values())
        values.update({f"mycelium.strip_{k + 1}": v for k, v in enumerate(target)})
        self.s.apply_values(values)
        self.assertEqual(self.strips(), target)
        self.s.apply_values({})                          # a preset without slots: defaults
        self.assertEqual(self.strips(), [DRONE, MIST, PLUCK, PULSE, BLOOM])

    def test_controls_and_lights_follow_the_strip(self):
        self.s.set_from_screen("mycelium.strip_5", MIST)    # Mist on strip 5, Bloom on 2
        before = self.s.params.value("mycelium.air_mist")
        self.s.encoder_glide_s = 0
        self.s.handle(ControlEvent(LCX, "turn", "encoder", 10, 4, 1))   # strip 5, middle
        self.assertGreater(self.s.params.value("mycelium.air_mist"), before)
        driver = self.midi.driver(LCX)
        leds = self.s.desired_leds(LCX)
        self.assertEqual(leds[driver.led_index("encoder", 4, 0)], SPECIES_LED[MIST])
        self.assertEqual(leds[driver.led_index("encoder", 1, 0)], SPECIES_LED[BLOOM])
        self.press(LCX, "button_upper", 4)                   # fade strip 5: Mist fades
        self.assertEqual(self.m.gain_target[MIST], 0.0)
        self.assertEqual(self.m.gain_target[BLOOM], 1.0)
        self.press(LPP, "track_select_2")                    # strip 2 now chooses Bloom
        self.assertEqual(self.s.params.value("mycelium.species"), BLOOM)

    def test_hold_a_species_button_and_press_a_seed_button(self):
        self.press(LPP, "track_select_3")                    # hold Pluck (strip 3)
        self.press(LPP, "bottom_1")                          # strip 1's seed button
        self.press(LPP, "track_select_3", pressed=False)
        self.assertEqual(self.strips(), [PLUCK, MIST, DRONE, PULSE, BLOOM])
        self.assertEqual(self.m.eco.organisms, {}, "no seed while choosing")
        self.press(LPP, "bottom_1")                          # afterwards: seeds Pluck again
        self.assertTrue(any(o.species == PLUCK for o in self.m.eco.organisms.values()))

    def test_shift_and_page_buttons_step_the_last_touched_strip(self):
        self.s.handle(ControlEvent(LCX, "turn", "encoder", 1, 3, 2))    # touch strip 4
        self.press(LCX, "shift")
        self.press(LCX, "page_down")
        self.press(LCX, "shift", pressed=False)
        self.assertEqual(self.strips()[3], BLOOM, "Pulse -> Bloom on strip 4")
        self.assertEqual(self.strips()[4], PULSE, "swapped")
        self.assertEqual(self.steps, [], "presets did not change")
        self.press(LCX, "page_down")                         # without Shift: presets
        self.assertEqual(self.steps, [1])

    def test_hold_a_species_button_and_press_the_arrows_to_step_its_strip(self):
        """0.10.7a2 (Roy): on the Launchpad, hold a species button and press up or down."""
        self.press(LPP, "track_select_2")                     # hold strip 2's species button (Mist)
        self.press(LPP, "left_1")                             # up: the next species (Pluck)
        self.assertEqual(self.strips(), [DRONE, PLUCK, MIST, PULSE, BLOOM], "swapped, none doubled")
        self.press(LPP, "left_1")                             # still held: Pluck -> Pulse
        self.assertEqual(self.strips(), [DRONE, PULSE, MIST, PLUCK, BLOOM])
        self.press(LPP, "left_2")                             # down: back to Pluck
        self.assertEqual(self.strips(), [DRONE, PLUCK, MIST, PULSE, BLOOM])
        self.assertEqual(int(self.s.params.value("mycelium.species")), PLUCK, "pads plant it")
        self.assertEqual(sorted(self.strips()), sorted(set(self.strips())))
        self.press(LPP, "track_select_2", pressed=False)
        self.press(LPP, "left_1")                             # not held: the arrows do their usual job
        self.assertEqual(self.strips(), [DRONE, PLUCK, MIST, PULSE, BLOOM])
        # the species wraps round the whole list, the strip holding strip 1's species swaps
        self.press(LPP, "track_select_1")
        self.press(LPP, "left_2")                             # Drone down: wraps to the last species
        self.assertEqual(self.strips()[0], 7)
        self.assertEqual(len(set(self.strips())), 5)


if __name__ == "__main__":
    unittest.main()
