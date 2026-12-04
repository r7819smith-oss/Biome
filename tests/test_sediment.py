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
        self.assertEqual(enc, {(5, 2): "sediment.memory_in", (7, 1): "sediment.length"})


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


if __name__ == "__main__":
    unittest.main()
