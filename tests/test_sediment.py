"""SEDIMENT, SD-A: the memory and the map on the pads (DESIGN_SPEC.md §7.2, AD-46).
Fake engine and controllers; with BIOME_SCSYNTH_TESTS=1 the memory also runs in a real
audio server with a tone fed into the input bus."""

import os
import queue
import time
import unittest

from biome.config import load_config
from biome.core.parameters import build_parameters
from biome.core.session import PlaySession, load_mapping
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

    def memory_start(self, buf, seconds, rec=1.0):
        self.memory.append(("start", buf, seconds, rec))
        return 4242

    def memory_set(self, node, params):
        self.memory.append(("set", node, dict(params)))

    def memory_stop(self, node, buf):
        self.memory.append(("stop", node, buf))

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
               if a["device"] == "Launch Control XL 3" and a["parameter"].startswith("sediment.")}
        expected = {(n, r): f"sediment.{k}_{n}" for n in range(1, 5)
                    for r, k in ((1, "speed"), (2, "size"), (3, "scatter"))}
        expected.update({(8, 2): "sediment.memory_in", (8, 3): "sediment.release",
                         (8, 1): "sediment.length"})
        self.assertEqual(enc, expected)
        faders = {a["strip"]: a["parameter"] for a in self.s.mapping["faders"]["assign"]
                  if a["parameter"].startswith("sediment.")}
        self.assertEqual(faders, {n: f"sediment.level_{n}" for n in range(1, 5)})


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
        self.record(60)
        self.s.set_from_screen("sediment.level_2", 0.1)
        for x in range(4):
            self.press(x, 2)
        self.assertEqual(sorted(self.m.layers), [0, 1, 2, 3])
        self.press(6, 2)
        self.assertEqual(self.m.sounding, 4)
        self.assertEqual(self.m.layers[1].pad[1:], (6, 2), "layer 2 (quietest) taken over")
        self.assertIn("synth_kill", [c[0] for c in self.engine.calls])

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
        self.assertEqual(labels, ["Memory", "Layer 1", "Layer 2", "Layer 3", "Layer 4"])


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


if __name__ == "__main__":
    unittest.main()
