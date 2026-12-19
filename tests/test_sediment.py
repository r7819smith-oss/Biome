"""SEDIMENT, SD-A: the memory and the map on the pads (DESIGN_SPEC.md §7.2, AD-46).
Fake engine and controllers; with BIOME_SCSYNTH_TESTS=1 the memory also runs in a real
audio server with a tone fed into the input bus."""

import os
import queue
import time
import unittest

from biome.config import load_config
from biome.core.parameters import build_parameters
from biome.core.session import PlaySession
from legacy_lcxl import legacy_mapping as load_mapping
from biome.hal.controllers import load_profiles
from biome.hal.midi import MidiManager
from biome.instruments import INSTRUMENTS
from biome.instruments.sediment import (MEMORY_BUFFER, MEMORY_S, REPORTS_PER_S, Sediment,
                                        colour_of, level_of)
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_session import FakeEngine

ENABLED = os.environ.get("BIOME_SCSYNTH_TESTS") == "1"
LPP = "Launchpad Pro MK3"


class MemoryEngine(FakeEngine):
    meter_node = 1001

    def __init__(self):
        super().__init__()
        self.memory_events = queue.SimpleQueue()
        self.memory = []

    def memory_start(self, buf, seconds, rec=1.0, resample=0.0, **source):
        self.memory.append(("start", buf, seconds, rec))
        self.started_with = dict(source)                     # BG-B: the source it starts with
        return 4242

    def memory_set(self, node, params):
        self.memory.append(("set", node, dict(params)))

    def memory_stop(self, node, buf):
        self.memory.append(("stop", node, buf))

    fossil_events = queue.SimpleQueue()

    def fossil_keep(self, pairs, start, frames, total, paths=None):
        self.memory.append(("keep", tuple(pairs), start, frames, total, paths))

    def fossil_load(self, bufl, bufr, path, channels):
        self.memory.append(("load", bufl, bufr, path, channels))

    def fossil_free(self, bufl, bufr):
        self.memory.append(("free", bufl, bufr))

    def report(self, peak, bright=0.5, count=1):
        for _ in range(count):
            self.memory_events.put((0.0, peak, bright, 0.0))


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


class SedimentTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        self.midi.poll(force=True)
        self.engine = MemoryEngine()
        self.logged = []
        self.s = PlaySession(self.engine, self.midi, build_parameters(Sediment, -18.0),
                             load_mapping("sediment"), Sediment, clock=self.clock,
                             log=self.logged.append)
        for e in self.midi.drain():
            self.s.handle(e)
        self.m = self.s.instrument
        self.m.latch = False       # (0.10.3a12: Latch starts on; these tests are about pads that stop on release)
        self.s.tick()

    def tick(self):
        self.clock.t += 0.01
        self.s.tick()

    def pads(self):
        driver = self.midi.driver(LPP)
        leds = self.s.desired_leds(LPP)
        return {(x, y): leds[driver.led_index("pad", x, y)] for y in range(8) for x in range(8)}

    def test_is_a_real_instrument_now(self):
        self.assertIs(INSTRUMENTS["sediment"], Sediment)
        self.assertTrue(Sediment.available)

    def test_starts_listening_into_the_memory(self):
        self.assertEqual(self.engine.memory[0], ("start", MEMORY_BUFFER, MEMORY_S, 1.0))
        self.assertTrue(self.m.visual_state()["listening"])
        self.assertTrue(any("listening" in t for t in self.logged))

    def test_brightness_scale(self):
        self.assertEqual(level_of(0.0), 0.0)
        self.assertEqual(level_of(10 ** (-60 / 20)), 0.0, "below the quiet end: dark")
        self.assertGreater(level_of(10 ** (-50 / 20)), 0.1, "faint sound still shows")
        self.assertEqual(level_of(1.0), 1.0)
        self.assertLess(level_of(0.05), level_of(0.3))
        dark, bright = colour_of(1.0, 0.0), colour_of(1.0, 1.0)
        self.assertGreater(bright[0], dark[0])
        self.assertEqual(colour_of(0.0, 1.0), (0, 0, 0), "silence is dark")

    def test_sound_enters_top_right_and_settles_down(self):
        self.engine.report(0.5)                       # a loud quarter second
        self.tick()
        pads = self.pads()
        self.assertNotEqual(pads[(7, 0)], (0, 0, 0), "newest: top right")
        self.assertEqual(pads[(0, 0)], (0, 0, 0))
        self.assertEqual(pads[(7, 1)], (0, 0, 0))
        self.engine.report(0.0, count=int(4 * REPORTS_PER_S))    # 4 s of silence after it
        self.tick()
        pads = self.pads()
        self.assertEqual(pads[(7, 0)], (0, 0, 0), "now quiet")
        self.assertNotEqual(pads[(5, 0)], (0, 0, 0), "two pads further left (about 2 s each)")
        self.engine.report(0.0, count=int(15 * REPORTS_PER_S))   # another 15 s
        self.tick()
        lit = [k for k, v in self.pads().items() if v != (0, 0, 0)]
        self.assertEqual(lit, [(5, 1)], "one row down after 15 s")

    def test_colour_follows_brightness(self):
        self.engine.report(0.5, bright=0.0)
        self.engine.report(0.0, count=8)
        self.engine.report(0.5, bright=1.0)
        self.tick()
        pads = self.pads()
        dull, shiny = pads[(6, 0)], pads[(7, 0)]
        self.assertGreater(shiny[0] + shiny[1], dull[0] + dull[1])

    def test_memory_length_rescales_the_grid(self):
        self.engine.report(0.5)
        self.engine.report(0.0, count=20 * REPORTS_PER_S)     # 20 s ago: second row at 120 s
        self.tick()
        self.assertTrue(any(v != (0, 0, 0) for (x, y), v in self.pads().items() if y == 1))
        self.s.set_from_screen("sediment.length", 30.0)      # rows of 3.75 s: row 5
        lit = [k for k, v in self.pads().items() if v != (0, 0, 0)]
        self.assertEqual([y for _, y in lit], [5])
        self.assertIn("strata", self.m.visual_state())
        self.assertEqual(len(self.m.visual_state()["strata"]), 64)

    def test_memory_in_reaches_the_writer(self):
        self.s.set_from_screen("sediment.memory_in", 0.25)
        self.assertIn(("set", 4242, {"rec": 0.25}), self.engine.memory)

    def test_restart_and_switching_away(self):
        self.m.engine_replaced()
        self.tick()
        self.assertEqual([c[0] for c in self.engine.memory], ["start", "start"],
                         "listens again on the new server")
        self.m.deactivate()
        self.m.release_resources()
        self.assertEqual(self.engine.memory[-1], ("stop", 4242, MEMORY_BUFFER))
        self.tick()
        self.assertEqual(len(self.engine.memory), 3, "not restarted once switched away")

    def test_no_audio_no_crash(self):
        self.s.engine = None
        self.m.engine_replaced()
        self.tick()
        self.assertFalse(self.m.visual_state()["listening"])

    def test_mapping_uses_the_planned_knobs(self):
        enc = {(a["strip"], a["row"]): a["parameter"] for a in self.s.mapping["encoders"]["assign"]
               if a["device"] == "Launch Control XL 3"}
        expected = {(n, r): f"sediment.{k}_{n}" for n in range(1, 5)
                    for r, k in ((1, "speed"), (2, "size"), (3, "scatter"))}
        expected.update({(8, 2): "sediment.memory_in", (8, 3): "sediment.release",
                         (8, 1): "sediment.length",
                         (5, 1): "sediment.erosion", (5, 2): "sediment.resample",
                         (5, 3): "sediment.saturation",
                         (6, 1): "fx.delay_time", (6, 2): "fx.delay_feedback",
                         (6, 3): "sediment.movement",
                         (7, 1): "fx.reverb_size", (7, 2): "sediment.diffusion",
                         (7, 3): "sediment.drift"})
        self.assertEqual(enc, expected)
        faders = {a["strip"]: a["parameter"] for a in self.s.mapping["faders"]["assign"]}
        self.assertEqual(faders, {**{n: f"sediment.level_{n}" for n in range(1, 5)},
                                  5: "sediment.fossil_level", 6: "fx.delay", 7: "fx.reverb",
                                  8: "master.volume"})


class PlayingTests(SedimentTests):
    """SD-B: pads bring moments back as grain clouds on four layers."""

    def record(self, seconds, peak=0.3, frame0=0.0):
        n = int(seconds * REPORTS_PER_S)
        for i in range(n):
            self.engine.memory_events.put((frame0 + (i + 1) * 48000 / REPORTS_PER_S, peak, 0.5, 0.0))
        self.tick()

    def press(self, x, y, velocity=100):
        from biome.hal.events import ControlEvent
        self.s.handle(ControlEvent(LPP, "press", "pad", velocity, x, y))

    def release(self, x, y):
        from biome.hal.events import ControlEvent
        self.s.handle(ControlEvent(LPP, "release", "pad", 0, x, y))

    def layers_on(self):
        return [c for c in self.engine.calls if c[0] == "synth_on" and c[2] == "biome_sed_layer"]

    def test_press_plays_that_moment(self):
        self.record(60)
        self.press(3, 1)                       # 15 s + 4 pads (~7.5 s) ago
        on = self.layers_on()
        self.assertEqual(len(on), 1)
        args = on[0][3]
        self.assertEqual((args["bufl"], args["bufr"]), (MEMORY_BUFFER, MEMORY_BUFFER - 1))
        write = 60 * 48000
        start_s = (args["start"] * MEMORY_S * 48000 - write) / 48000
        self.assertAlmostEqual(start_s, -(15 + 4 * 1.875 + 1.875), delta=0.05)
        self.assertAlmostEqual(args["span"], 1.875 / MEMORY_S, places=5)
        self.assertEqual(self.m.sounding, 1)
        self.release(3, 1)
        self.assertEqual(self.m.sounding, 0)
        self.assertEqual(self.engine.calls[-1][0], "synth_release")

    def test_nothing_recorded_there_yet(self):
        self.record(10)
        self.press(0, 7)                       # nearly two minutes ago
        self.assertEqual(self.layers_on(), [])
        self.press(7, 0)                       # newest: allowed, but never the last 0.5 s
        start = self.layers_on()[0][3]["start"] * MEMORY_S
        self.assertLessEqual(start + self.layers_on()[0][3]["span"] * MEMORY_S, 10 - 0.5 + 1e-6)

    def test_velocity_and_pressure(self):
        self.record(60)
        self.press(5, 0, velocity=40)
        self.press(5, 1, velocity=127)
        soft, loud = (c[3]["amp"] for c in self.layers_on())
        self.assertLess(soft, loud)
        from biome.hal.events import ControlEvent
        self.s.handle(ControlEvent(LPP, "pressure", "pad", 127, 5, 1))
        sets = [c for c in self.engine.calls if c[0] == "synth_set"]
        self.assertGreater(sets[-1][2]["density"], self.layers_on()[1][3]["density"])
        self.assertGreater(sets[-1][2]["amp"], loud)

    def test_four_layers_then_the_quietest_is_taken(self):
        self.record(90)
        self.s.set_from_screen("sediment.level_2", 0.1)
        for y in range(4):                     # one row each (two in a row would loop, SD-C)
            self.press(2, y)
        self.assertEqual(sorted(self.m.layers), [0, 1, 2, 3])
        self.press(6, 4)
        self.assertEqual(self.m.sounding, 4)
        self.assertEqual(self.m.layers[1].pad[1:], (6, 4), "layer 2 (quietest) taken over")
        self.assertIn("synth_kill", [c[0] for c in self.engine.calls])

    def test_fading_layers_are_bounded(self):
        from biome.instruments.sediment import MAX_FADING
        self.record(90)
        self.s.set_from_screen("sediment.release", 1.0)    # the longest Release
        for i in range(MAX_FADING + 3):
            self.press(2 + i % 6, i % 4)
            self.release(2 + i % 6, i % 4)
        self.assertEqual(len(self.engine.of("synth_release")), MAX_FADING + 3)
        self.assertEqual(len(self.m._fading), MAX_FADING)
        self.assertEqual(len(self.engine.of("synth_kill")), 3, "the three oldest fades cut short")
        self.m.engine_replaced()                # a new audio server: old nodes are gone
        self.assertEqual(len(self.m._fading), 0)

    def test_knobs_reach_the_layer(self):
        self.record(60)
        self.press(2, 2)
        self.s.set_from_screen("sediment.speed_1", 0.5)
        self.s.set_from_screen("sediment.size_1", 0.6)
        last = [c for c in self.engine.calls if c[0] == "synth_set"][-1][2]
        self.assertEqual((last["speed"], last["grain"]), (0.5, 0.6))

    def test_held_moment_light_follows_it_down(self):
        self.record(60)
        self.press(7, 0)
        before = self.m.visual_state()["layers"][0][1]
        self.clock.t += 15.0
        after = self.m.visual_state()["layers"][0][1]
        self.assertEqual(after[1], before[1] + 1, "one row down after 15 s")
        driver = self.midi.driver(LPP)
        leds = self.s.desired_leds(LPP)
        r, g, b = leds[driver.led_index("pad", *after)]
        self.assertGreater(g + b, r, "lit in layer 1's teal")

    def test_all_off_restart_and_tabs(self):
        self.record(60)
        self.press(1, 1)
        self.m.release_all()
        self.assertEqual(self.m.sounding, 0)
        self.press(1, 1)
        self.m.engine_replaced()
        self.assertEqual(self.m.sounding, 0, "forgotten with the old server")
        labels = [g[0] for g in self.m.control_groups()]
        self.assertEqual(labels, ["Memory", "Shaping", "Loops", "Layer 1", "Layer 2", "Layer 3",
                                  "Layer 4", "Space"])


class FossilAndLoopTests(PlayingTests):
    """SD-C: fossils, loops between two pads and the left column."""

    def button(self, control, pressed=True, device=LPP, x=None):
        from biome.hal.events import ControlEvent
        self.s.handle(ControlEvent(device, "press" if pressed else "release", control,
                                   127 if pressed else 0, x))

    def keeps(self):
        return [m for m in self.engine.memory if m[0] == "keep"]

    def test_shift_and_pad_keeps_a_fossil_that_plays_from_its_button(self):
        self.record(60)
        self.button("corner_top_left")
        self.press(3, 1)
        self.button("corner_top_left", False)
        self.assertEqual(self.layers_on(), [], "keeping does not play")
        (keep,) = self.keeps()
        _, pairs, start, frames, total, paths = keep
        self.assertEqual(pairs, ((80, MEMORY_BUFFER), (81, MEMORY_BUFFER - 1)))
        self.assertEqual(total, int(MEMORY_S * 48000))
        self.assertAlmostEqual((60 * 48000 - start) / 48000, 15 + 5 * 1.875, delta=0.05)
        self.assertEqual(frames, int(round(1.875 * 48000)))
        self.assertIsNone(paths, "no sample library in this test: kept in memory only")
        driver = self.midi.driver(LPP)
        leds = self.s.desired_leds(LPP)
        self.assertGreater(sum(leds[driver.led_index("track_select_1")]),
                           3 * sum(leds[driver.led_index("track_select_2")]), "slot 1 gold")
        self.button("track_select_1")
        on = self.layers_on()[-1][3]
        self.assertEqual((on["bufl"], on["bufr"], on["start"], on["span"]), (80, 81, 0.0, 1.0))
        self.assertEqual(self.m.sounding, 1)
        self.button("track_select_1", False)
        self.assertEqual(self.m.sounding, 0)
        self.button("left_3")                                   # Clear + fossil forgets it
        self.button("track_select_1")
        self.button("left_3", False)
        self.assertIn(("free", 80, 81), self.engine.memory)
        self.assertEqual(self.m.fossils, {})

    def test_shift_while_playing_keeps_what_is_heard(self):
        """Roy, 2026-12-05: "much better if heard something cool while playing and then
        save it as a fossil"."""
        self.record(60)
        self.press(6, 1)
        self.press(2, 1)                        # a loop between two pads
        self.clock.t += 3.0
        self.button("corner_top_left")
        self.button("corner_top_left", False)
        (keep,) = self.keeps()
        _, pairs, start, frames, total, paths = keep
        self.assertAlmostEqual(frames / 48000, 5 * 1.875, delta=0.05, msg="the whole loop")
        now_frame = 60 * 48000 + 3.0 * 48000
        self.assertAlmostEqual((now_frame - start) / 48000, 3 + 15 + 6 * 1.875, delta=0.1)
        self.assertEqual(self.m.sounding, 1, "it keeps playing")
        self.assertTrue(any("Fossil 1 kept from layer 1" in m for m in self.logged))
        driver = self.midi.driver(LPP)
        leds = self.s.desired_leds(LPP)
        self.assertEqual(leds[driver.led_index("track_select_1")], (127, 127, 110), "flashes")
        self.clock.t += 1.0
        leds = self.s.desired_leds(LPP)
        self.assertNotEqual(leds[driver.led_index("track_select_1")], (127, 127, 110))

    def test_silent_moments_are_not_kept(self):
        self.record(30, peak=0.0)
        self.record(30, peak=0.3, frame0=30 * 48000)
        self.button("corner_top_left")
        self.press(3, 2)                        # about 40 s ago: silence
        self.button("corner_top_left", False)
        self.assertEqual(self.keeps(), [])
        self.assertTrue(any("is silent there" in m for m in self.logged))
        self.button("corner_top_left")
        self.press(0, 6)                        # not recorded yet
        self.button("corner_top_left", False)
        self.assertTrue(any("has not been recorded yet" in m for m in self.logged))
        self.assertEqual(self.m.fossils, {})

    def test_fossil_level_and_eight_slots(self):
        self.record(60)
        self.button("corner_top_left")
        for x in range(8):
            self.press(x, 2)
            self.release(x, 2)
        self.press(0, 3)
        self.button("corner_top_left", False)
        self.assertEqual(len(self.keeps()), 8)
        self.assertTrue(any("All 8 fossils" in m for m in self.logged))
        self.button("track_select_8")
        before = self.layers_on()[-1][3]["amp"]
        self.s.set_from_screen("sediment.fossil_level", 0.4)
        after = [c for c in self.engine.calls if c[0] == "synth_set"][-1][2]["amp"]
        self.assertAlmostEqual(after, before / 2, places=6)

    def test_two_pads_in_a_row_loop_between_them(self):
        self.record(60)
        self.press(6, 1)
        self.press(2, 1)                        # held: the layer now loops from 2 to 6
        self.assertEqual(len(self.layers_on()), 1, "no second layer")
        loop = [c for c in self.engine.calls if c[0] == "synth_set"][-1][2]
        self.assertAlmostEqual(loop["span"] * MEMORY_S, 5 * 1.875, delta=0.05)
        write = 60 * 48000
        self.assertAlmostEqual((write - loop["start"] * MEMORY_S * 48000) / 48000,
                               15 + 5 * 1.875 + 1.875, delta=0.05)
        self.release(2, 1)
        self.assertEqual(self.m.sounding, 1, "the second pad only marks the end")
        self.release(6, 1)
        self.assertEqual(self.m.sounding, 0)

    def test_latch_reverse_and_loop_length(self):
        self.record(60)
        self.button("left_4")                   # Latch
        self.button("left_5")                   # Reverse
        self.button("left_6")                   # Loop length: 1 beat at 90 bpm
        self.press(4, 1)
        self.release(4, 1)
        self.assertEqual(self.m.sounding, 1, "latched")
        on = self.layers_on()[-1][3]
        self.assertEqual(on["dir"], -1)
        self.assertAlmostEqual(on["span"] * MEMORY_S, 60 / 90, places=4)
        self.press(4, 1)                         # press again: stops
        self.release(4, 1)
        self.assertEqual(self.m.sounding, 0)
        self.press(5, 2)
        self.button("left_4")                   # Latch off: what no hand holds is let go
        self.assertEqual(self.m.sounding, 1, "still held")
        self.release(5, 2)
        self.assertEqual(self.m.sounding, 0)
        for _ in range(6):
            self.button("left_6")
        self.assertEqual(self.m.loop_beats, 0, "free again after 1, 2, 4, 8, 1/2, 1/4")

    def test_clear_and_pad_stops_that_layer(self):
        self.record(60)
        self.button("left_4")
        self.press(1, 1)
        self.release(1, 1)
        self.button("left_3")
        self.press(1, 1)
        self.button("left_3", False)
        self.assertEqual(self.m.sounding, 0)

    def test_hold_still_keeps_the_map_and_plays_what_it_shows(self):
        self.record(60, peak=0.0)
        self.record(2, peak=0.5)                # a loud moment, now at the top right
        lit = self.pads()[(7, 0)]
        self.button("left_7")
        self.clock.t += 20
        self.record(20, peak=0.0, frame0=62 * 48000)
        self.assertEqual(self.pads()[(7, 0)], lit, "the map does not move")
        self.press(7, 0)
        on = self.layers_on()[-1][3]
        newest = 82 * 48000
        self.assertAlmostEqual((newest - on["start"] * MEMORY_S * 48000) / 48000,
                               20 + 1.875, delta=0.1, msg="20 s older than shown")
        self.button("left_7")
        self.assertNotEqual(self.pads()[(7, 0)], lit, "moving again")

    def test_fossils_in_presets(self):
        self.m.fossils[2] = __import__("biome.instruments.sediment_fossils",
                                       fromlist=["Fossil"]).Fossil(2, 1.9, "Fossils/a.wav")
        self.assertEqual(self.m.sample_choices(), {"fossil_3": "Fossils/a.wav"})
        self.m.use_samples({})
        self.assertIn(2, self.m.fossils, "a preset without fossils leaves them")

        class Lib:
            user_folder = "/x"

            def find(self, rel):
                return type("S", (), {"seconds": 2.0, "path": f"/x/{rel}", "channels": 2})() \
                    if rel == "Fossils/b.wav" else None
        self.s.sample_library = Lib()
        self.m.use_samples({"fossil_1": "Fossils/b.wav", "fossil_2": "Fossils/gone.wav"})
        self.assertEqual(list(self.m.fossils), [0])
        self.assertIn(("load", 80, 81, "/x/Fossils/b.wav", 2), self.engine.memory)
        self.assertTrue(any("not in the sample library" in m for m in self.logged))

    def test_launchpad_x_side_buttons_play_fossils(self):
        self.record(60)
        self.button("corner_top_left")
        self.press(3, 1)
        self.button("corner_top_left", False)
        self.button("scene_1", device="Launchpad X")
        self.assertEqual(self.m.sounding, 1)


class ShapingTests(FossilAndLoopTests):
    """SD-D: erosion, resample, the Shift layer, mute and latch on the Launch Control."""
    LCXL = "Launch Control XL 3"

    def turn(self, strip, row, ticks=20):
        from biome.hal.events import ControlEvent
        self.s.handle(ControlEvent(self.LCXL, "turn", "encoder", ticks, strip - 1, row - 1))
        self.clock.t += 0.5
        self.s.tick()

    def test_erosion_wears_older_moments_and_never_fossils(self):
        self.record(90)
        self.s.set_from_screen("sediment.erosion", 1.0)
        self.press(7, 0)                       # newest
        self.press(7, 4)                       # 60 s ago: half of Memory length
        new, old = (c[3]["erode"] for c in self.layers_on())
        self.assertLess(new, 0.05)
        self.assertAlmostEqual(old, 0.5, delta=0.03)
        self.clock.t += 30
        self.tick()
        sets = [c[2] for c in self.engine.calls if c[0] == "synth_set" and "erode" in c[2]]
        self.assertGreater(sets[-1]["erode"], 0.7, "keeps wearing as it ages")
        top, low = self.pads()[(3, 0)], self.pads()[(3, 3)]
        self.assertGreater(sum(top), sum(low), "older rows darker")
        self.release(7, 0)
        self.release(7, 4)
        self.button("corner_top_left")
        self.press(3, 2)
        self.button("corner_top_left", False)
        self.button("track_select_1")
        self.assertEqual(self.layers_on()[-1][3]["erode"], 0.0, "fossils are preserved")

    def test_resample_reaches_the_memory(self):
        self.s.set_from_screen("sediment.resample", 0.5)
        self.assertIn(("set", 4242, {"resample": 0.5}), self.engine.memory)
        self.assertEqual(self.s.params["sediment.resample"].maximum, 0.7, "bounded below 1")

    def test_shift_layer_gives_direction_tone_width(self):
        self.record(60)
        self.press(2, 1)
        self.button("shift", device=self.LCXL)             # held
        self.turn(1, 1, -40)                               # strip 1 top: Direction
        self.button("shift", False, device=self.LCXL)
        self.assertLess(self.s.params["sediment.direction_1"].value, 1.0)
        self.assertEqual(self.s.params["sediment.speed_1"].value, 1.0, "speed untouched")
        self.clock.t += 1.0                                # a tap latches layer 2
        self.button("shift", device=self.LCXL)
        self.button("shift", False, device=self.LCXL)
        self.assertTrue(self.m.layer2)
        self.turn(5, 1, 20)                                # strip 5 is the same on layer 2
        self.assertGreater(self.s.params["sediment.erosion"].value, 0)
        self.turn(5, 3, 20)                                # strip 5 bottom: Saturation
        self.assertGreater(self.s.params["sediment.saturation"].value, 0)
        last = [c[2] for c in self.engine.calls if c[0] == "synth_set"][-1]
        self.assertGreater(last["sat"], 0)
        self.s.set_from_screen("sediment.direction_1", 0.0)
        last = [c[2] for c in self.engine.calls if c[0] == "synth_set"][-1]
        self.assertEqual(last["dir"], 0.25, "never quite stops")

    def test_touching_the_picture_plays(self):
        """SD-E: a touch on a band plays like that pad; the picture knows where."""
        self.record(60)
        self.m.handle_touch("pad", (2, 1, True))
        self.assertEqual(self.m.sounding, 1)
        marks = self.m.visual_state()["marks"]
        self.assertEqual(marks[0][1], 1, "in band 2")
        self.assertTrue(0.25 <= marks[0][2] < marks[0][3] <= 0.375 + 0.01, marks)
        self.assertEqual(len(self.m.visual_state()["wave"]), 8)
        self.m.handle_touch("pad", (2, 1, False))
        self.assertEqual(self.m.sounding, 0)

    def test_tempo_on_track_buttons(self):
        """Layout 2: Tempo moved off the knobs to track ◄ ► (Shift held: 10 bpm)."""
        tempo = self.s.params["sediment.tempo"].value
        self.button("track_right", device=self.LCXL)
        self.button("track_right", False, device=self.LCXL)
        self.assertEqual(self.s.params["sediment.tempo"].value, tempo + 1)
        self.button("shift", device=self.LCXL)
        self.button("track_left", device=self.LCXL)
        self.button("track_left", False, device=self.LCXL)
        self.button("shift", False, device=self.LCXL)
        self.assertEqual(self.s.params["sediment.tempo"].value, tempo - 9)
        self.assertFalse(self.m.layer2, "Shift used with a button does not latch")

    def test_mute_and_latch_buttons(self):
        self.record(60)
        self.press(2, 1)
        self.button("button_upper", device=self.LCXL, x=0)      # strip 1: mute layer 1
        self.assertEqual([c[2] for c in self.engine.calls if c[0] == "synth_set"][-1]["amp"], 0)
        self.button("button_upper", device=self.LCXL, x=0)
        self.assertGreater([c[2] for c in self.engine.calls if c[0] == "synth_set"][-1]["amp"], 0)
        self.button("button_lower", device=self.LCXL, x=0)      # latch layer 1
        self.release(2, 1)
        self.assertEqual(self.m.sounding, 1, "latched")
        self.button("button_lower", device=self.LCXL, x=0)
        self.assertEqual(self.m.sounding, 0, "pressed again: let go")


class JoinTests(unittest.TestCase):
    def test_two_mono_parts_become_one_stereo_file(self):
        import tempfile
        import wave
        from pathlib import Path
        from biome.instruments.sediment_fossils import join_parts
        d = Path(tempfile.mkdtemp())
        for name, byte in (("l.wav", 1), ("r.wav", 2)):
            with wave.open(str(d / name), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(3)
                w.setframerate(48000)
                w.writeframes(bytes([byte, 0, 0]) * 10)
        join_parts(d / "l.wav", d / "r.wav", d / "Fossils" / "f.wav")
        with wave.open(str(d / "Fossils" / "f.wav"), "rb") as w:
            self.assertEqual((w.getnchannels(), w.getsampwidth(), w.getnframes()), (2, 3, 10))
            self.assertEqual(w.readframes(1), bytes([1, 0, 0, 2, 0, 0]))


class PictureTests(unittest.TestCase):
    def test_strata_draw(self):
        from test_gui import HAVE_QT
        if not HAVE_QT:
            self.skipTest("PySide6 not installed")
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication
        from biome.ui.picture import InstrumentPicture as Picture
        QApplication.instance() or QApplication([])
        pic = Picture()
        pic.resize(900, 600)
        visual = {"strata": tuple((i / 64, (i % 8) / 7) for i in range(64)),
                  "layers": ((0, (3, 2)), (2, (7, 0)), (1, None)),
                  "memory_length": 120.0, "memory_filled": 37.0, "listening": True}
        pic.show_state("SEDIMENT", (184, 138, 64), visual)
        image = pic.grab().toImage()
        self.assertFalse(image.isNull())

    def test_cross_section_draws_and_plays_by_touch(self):
        """SD-E: waveform bands, erosion, layer marks and fossil stones; touching a band
        sends a pad, touching a stone a fossil."""
        from test_gui import HAVE_QT
        if not HAVE_QT:
            self.skipTest("PySide6 not installed")
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtCore import QPointF, Qt
        from PySide6.QtGui import QMouseEvent
        from PySide6.QtWidgets import QApplication
        from biome.ui.picture import InstrumentPicture as Picture
        QApplication.instance() or QApplication([])
        import math as m
        pic = Picture()
        pic.resize(1000, 640)
        wave = tuple(tuple(abs(m.sin(c / 5 + y)) for c in range(48)) for y in range(8))
        visual = {"strata": tuple((0.6, (i % 8) / 7) for i in range(64)), "wave": wave,
                  "erosion": 0.8, "marks": ((0, 1, 0.2, 0.35, -1, 0.5), (2, -1, 0, 1, 3, 0)),
                  "fossils": ((0, 2.5), (3, 1.2)), "layers": (),
                  "memory_length": 120.0, "memory_filled": 90.0, "listening": True}
        pic.show_state("SEDIMENT", (184, 138, 64), visual)
        image = pic.grab().toImage()
        if os.environ.get("BIOME_SHOT"):
            image.save(os.environ["BIOME_SHOT"])
        touched = []
        pic.touched.connect(lambda n, v: touched.append((n, v)))
        stones, area, _ = pic._strata_areas(pic.rect().toRectF().adjusted(1, 1, -1, -1))

        def click(x, y):
            for kind, f in ((QMouseEvent.MouseButtonPress, pic.mousePressEvent),
                            (QMouseEvent.MouseButtonRelease, pic.mouseReleaseEvent)):
                f(QMouseEvent(kind, QPointF(x, y), QPointF(x, y), Qt.LeftButton,
                              Qt.LeftButton, Qt.NoModifier))
        click(area.left() + area.width() * 0.6, area.top() + area.height() * 0.3)
        click(stones.center().x(), stones.top() + stones.height() * 3.5 / 8)
        self.assertEqual(touched, [("pad", (4, 2, True)), ("pad", (4, 2, False)),
                                   ("fossil", (3, True)), ("fossil", (3, False))])


@unittest.skipUnless(ENABLED, "set BIOME_SCSYNTH_TESTS=1 to run with a real audio server")
class RealServerTests(unittest.TestCase):
    def test_memory_reports_what_comes_in(self):
        from biome.config import find_scsynth
        from biome.engine.engine import SOURCES_GROUP, AudioEngine
        from biome.engine.server import ScsynthServer
        config = load_config()
        engine = AudioEngine(ScsynthServer(find_scsynth(config), config), config)
        engine.start()
        try:
            node = engine.memory_start(MEMORY_BUFFER, MEMORY_S)

            def collect(seconds):
                got, end = [], time.monotonic() + seconds
                while time.monotonic() < end:
                    try:
                        got.append(engine.memory_events.get(timeout=0.1))
                    except queue.Empty:
                        pass
                return got

            quiet = collect(1.5)
            self.assertGreaterEqual(len(quiet), 4, "about four reports a second")
            frames = [q[0] for q in quiet]
            self.assertTrue(all(b > a for a, b in zip(frames, frames[1:])), "writing moves on")
            self.assertLess(max(q[1] for q in quiet), 0.01, "dummy input: silence")
            tone = 7000
            engine.client.send("/s_new", "biome_test_voice", tone, 0, SOURCES_GROUP,
                               "out", engine.input_bus, "amp", 0.3, "attack", 0.01)
            loud = collect(1.5)[-3:]
            self.assertGreater(min(q[1] for q in loud), 0.05, "the tone is heard")
            engine.memory_set(node, {"rec": 0.0})
            time.sleep(0.6)
            muted = collect(1.0)[-2:]
            self.assertLess(max(q[1] for q in muted), 0.01, "Memory in at 0 writes silence")
            engine.client.send("/n_free", tone)
            engine.memory_stop(node, MEMORY_BUFFER)
            self.assertEqual(engine.failures, [])
            print(f"\n  memory reports: quiet peak {max(q[1] for q in quiet):.4f}, "
                  f"tone peak {min(q[1] for q in loud):.3f}, brightness {loud[-1][2]:.2f}")
        finally:
            engine.stop(fade_s=0.1)

    def test_memory_records_the_other_instrument(self):
        """BG-B: with Memory source "Other instrument" the memory hears a note played on
        another lane, and not the input."""
        from biome.config import find_scsynth
        from biome.engine.engine import SOURCES_GROUP, AudioEngine
        from biome.engine.server import ScsynthServer
        config = load_config()
        engine = AudioEngine(ScsynthServer(find_scsynth(config), config), config)
        engine.start()
        try:
            node = engine.memory_start(MEMORY_BUFFER, MEMORY_S, src_in=0.0, src_other=1.0,
                                       other_bus=engine.lane_buses[1])

            def peaks(seconds):
                got, end = [], time.monotonic() + seconds
                while time.monotonic() < end:
                    try:
                        got.append(engine.memory_events.get(timeout=0.1)[1])
                    except queue.Empty:
                        pass
                return got[-3:]

            engine.client.send("/s_new", "biome_test_voice", 7001, 0, SOURCES_GROUP,
                               "out", engine.input_bus, "amp", 0.3, "attack", 0.01)
            self.assertLess(max(peaks(1.5)), 0.01, "the input is not recorded")
            lane = engine.lane(1)
            note = lane.note_on({"freq": 330.0, "amp": 0.3, "cutoff": 3000})
            heard = peaks(1.5)
            self.assertGreater(min(heard), 0.05, "the other lane is recorded")
            engine.set_lane_amp(1, 0.0)                     # Background level off...
            self.assertGreater(min(peaks(1.2)), 0.05, "...the memory still hears it")
            lane.note_off(note, 0.05)
            engine.client.send("/n_free", 7001)
            engine.memory_stop(node, MEMORY_BUFFER)
            self.assertEqual(engine.failures, [])
        finally:
            engine.stop(fade_s=0.1)

    def test_layer_plays_back_what_was_recorded(self):
        """SD-B: a tone recorded into the memory comes back from a layer, within the
        ceiling at gentle and extreme settings; silence played back stays silent."""
        from biome.config import find_scsynth
        from biome.engine.engine import SOURCES_GROUP, AudioEngine
        from biome.engine.server import ScsynthServer
        config = load_config()
        ceiling = 10 ** (config["audio"]["limiter_ceiling_db"] / 20) + 1e-3
        engine = AudioEngine(ScsynthServer(find_scsynth(config), config), config)
        engine.start()
        try:
            engine.set_master_db(0)
            node = engine.memory_start(MEMORY_BUFFER, MEMORY_S)
            time.sleep(1.0)                              # 1 s of silence first
            tone = 7000
            engine.client.send("/s_new", "biome_test_voice", tone, 0, SOURCES_GROUP,
                               "out", engine.input_bus, "amp", 0.3, "attack", 0.01)
            time.sleep(2.0)
            engine.client.send("/n_free", tone)
            engine.memory_set(node, {"rec": 0.0})        # keep what is there
            frames = MEMORY_S * engine.memory_frames_per_second()
            base = {"bufl": MEMORY_BUFFER, "bufr": MEMORY_BUFFER - 1,
                    "span": 1.0 / MEMORY_S, "attack": 0.02, "release": 0.2}
            report = []
            for name, extra in (("tone, gentle", {"start": 1.5 / MEMORY_S, "amp": 0.12}),
                                ("tone, extreme", {"start": 1.5 / MEMORY_S, "amp": 0.25,
                                                   "speed": 2.0, "grain": 1.0, "density": 40,
                                                   "scatter": 1.0}),
                                ("tone, crossfade", {"start": 0.5 / MEMORY_S, "span": 1.5 / MEMORY_S,
                                                     "amp": 0.25, "xfade": 0.5, "density": 40,
                                                     "scatter": 0.3}),
                                ("tone, ping-pong", {"start": 0.5 / MEMORY_S, "span": 1.5 / MEMORY_S,
                                                     "amp": 0.25, "mode": 1, "density": 40,
                                                     "scatter": 0.3}),
                                ("tone, wander slow drift", {"start": 0.5 / MEMORY_S,
                                                             "span": 1.5 / MEMORY_S, "amp": 0.25,
                                                             "mode": 2, "tspeed": 0.02,
                                                             "ldrift": 1.0, "xfade": 0.5}),
                                ("silence", {"start": 0.05 / MEMORY_S, "span": 0.4 / MEMORY_S,
                                             "amp": 0.25, "scatter": 0.0})):
                layer = engine.synth_on("biome_sed_layer", dict(base, **extra))
                loudest, end = 0.0, time.monotonic() + 1.5
                while time.monotonic() < end:
                    if time.monotonic() > end - 1.0:
                        loudest = max(loudest, *engine.output_levels)
                    time.sleep(0.01)
                engine.synth_kill(layer, 0.05)
                time.sleep(0.4)
                report.append(f"{name} {loudest:.3f}")
                self.assertLessEqual(loudest, ceiling, name)
                if name == "silence":
                    self.assertLess(loudest, 0.01, "silence stays silent")
                else:
                    self.assertGreater(loudest, 0.02, f"{name}: the tone comes back")
            engine.memory_stop(node, MEMORY_BUFFER)
            self.assertEqual(engine.failures, [])
            self.assertGreater(frames, 0)
            print("\n  layer peaks: " + ", ".join(report))
        finally:
            engine.stop(fade_s=0.1)

    def test_fossil_is_copied_saved_and_plays(self):
        """SD-C: /b_gen copy takes a moment out of the memory (across the wrap point),
        /b_write saves both halves, the joined file holds the tone, and the fossil plays
        after the memory has recorded silence over the original."""
        import tempfile
        import wave
        from pathlib import Path
        from biome.config import find_scsynth
        from biome.engine.engine import SOURCES_GROUP, AudioEngine
        from biome.engine.server import ScsynthServer
        from biome.instruments.sediment_fossils import join_parts
        config = load_config()
        engine = AudioEngine(ScsynthServer(find_scsynth(config), config), config)
        engine.start()
        d = Path(tempfile.mkdtemp())
        try:
            engine.set_master_db(0)
            seconds = 3.0                               # a short memory, so it wraps soon
            node = engine.memory_start(MEMORY_BUFFER, seconds)
            sr = engine.memory_frames_per_second()
            total = int(round(seconds * sr))
            tone = 7000
            engine.client.send("/s_new", "biome_test_voice", tone, 0, SOURCES_GROUP,
                               "out", engine.input_bus, "amp", 0.3, "attack", 0.01)
            time.sleep(4.0)                             # tone throughout, wrapped once
            engine.client.send("/n_free", tone)
            parts = (str(d / "l.wav"), str(d / "r.wav"))
            engine.fossil_keep([(80, MEMORY_BUFFER), (81, MEMORY_BUFFER - 1)],
                               total - int(0.5 * sr), int(1.0 * sr), total, parts)
            written, end = set(), time.monotonic() + 5
            while len(written) < 2 and time.monotonic() < end:
                try:
                    kind, command, buf = engine.fossil_events.get(timeout=0.1)[:3]
                except queue.Empty:
                    continue
                self.assertEqual(kind, "done", command)
                if command == "/b_write":
                    written.add(buf)
            self.assertEqual(written, {80, 81})
            join_parts(Path(parts[0]), Path(parts[1]), d / "f.wav")
            with wave.open(str(d / "f.wav"), "rb") as w:
                self.assertEqual((w.getnchannels(), w.getnframes()), (2, int(1.0 * sr)))
                raw = w.readframes(w.getnframes())
            peak = max(abs(int.from_bytes(raw[i:i + 3], "little", signed=True))
                       for i in range(0, len(raw), 3)) / 2 ** 23
            self.assertGreater(peak, 0.05, "the tone is in the file, both sides of the wrap")
            time.sleep(3.5)                             # the memory is all silence now
            layer = engine.synth_on("biome_sed_layer", {"bufl": 80, "bufr": 81, "start": 0,
                                                        "span": 1, "amp": 0.12, "dir": -1})
            loudest, end = 0.0, time.monotonic() + 1.5
            while time.monotonic() < end:
                if time.monotonic() > end - 1.0:
                    loudest = max(loudest, *engine.output_levels)
                time.sleep(0.01)
            engine.synth_kill(layer, 0.05)
            time.sleep(0.3)
            engine.fossil_free(80, 81)
            engine.memory_stop(node, MEMORY_BUFFER)
            self.assertGreater(loudest, 0.02, "the fossil plays (backwards) after the memory moved on")
            self.assertEqual(engine.failures, [])
            print(f"\n  fossil: file peak {peak:.3f}, played back {loudest:.3f}")
        finally:
            engine.stop(fade_s=0.1)

    def test_shaping_and_resample_stay_bounded(self):
        """SD-D: every shaping control at its extreme, with Resample at its top feeding
        the layer back into the memory for several seconds: the output stays under the
        ceiling and what the memory records stays under its limiter."""
        from biome.config import find_scsynth
        from biome.engine.engine import SOURCES_GROUP, AudioEngine
        from biome.engine.server import ScsynthServer
        config = load_config()
        ceiling = 10 ** (config["audio"]["limiter_ceiling_db"] / 20) + 1e-3
        engine = AudioEngine(ScsynthServer(find_scsynth(config), config), config)
        engine.start()
        try:
            engine.set_master_db(0)
            seconds = 4.0
            node = engine.memory_start(MEMORY_BUFFER, seconds, resample=0.7)
            tone = 7000
            engine.client.send("/s_new", "biome_test_voice", tone, 0, SOURCES_GROUP,
                               "out", engine.input_bus, "amp", 0.3, "attack", 0.01)
            time.sleep(1.0)
            layers = [engine.synth_on("biome_sed_layer", {
                "bufl": MEMORY_BUFFER, "bufr": MEMORY_BUFFER - 1, "start": 0.0, "span": 1.0,
                "amp": 0.25, "density": 40, "grain": 1.0, "scatter": 1.0, "speed": sp,
                "dir": d, "erode": 1.0, "tone": t, "width": 1.0, "move": 1.0, "drift": 1.0,
                "sat": 1.0, "diffuse": 1.0}) for sp, d, t in ((2.0, 1, 1.0), (0.25, -1, 0.0),
                                                              (1.0, 0.25, 0.5), (1.5, -0.25, 0.8))]
            loudest, recorded, end = 0.0, 0.0, time.monotonic() + 8.0
            while time.monotonic() < end:
                loudest = max(loudest, *engine.output_levels)
                try:
                    while True:
                        recorded = max(recorded, engine.memory_events.get_nowait()[1])
                except queue.Empty:
                    pass
                time.sleep(0.01)
            engine.client.send("/n_free", tone)
            for layer in layers:
                engine.synth_kill(layer, 0.05)
            time.sleep(0.3)
            engine.memory_stop(node, MEMORY_BUFFER)
            print(f"\n  shaping extremes with resample: output peak {loudest:.3f}, "
                  f"memory peak {recorded:.3f}")
            self.assertLessEqual(loudest, ceiling)
            self.assertLessEqual(recorded, 0.92)
            self.assertGreater(loudest, 0.01, "it still sounds")
            self.assertEqual(engine.failures, [])
        finally:
            engine.stop(fade_s=0.1)


if __name__ == "__main__":
    unittest.main()
