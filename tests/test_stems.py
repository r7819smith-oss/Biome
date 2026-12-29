"""Stem recording (0.12.20a1): one file per instrument beside the master recording."""

import os
import queue
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))

from biome.config import load_config
from biome.core.recorder import STEM_BUFFERS_BY_ID, STEM_NAMES, Recorder, StemTake
from biome.engine.engine import AudioEngine
from biome.engine.osc import build_message
from test_engine import FakeClient

ENABLED = os.environ.get("BIOME_SCSYNTH_TESTS") == "1"


class EngineStemTests(unittest.TestCase):
    def setUp(self):
        self.e = AudioEngine(server=None, config=load_config("macos", use_user_settings=False))
        self.e.client = FakeClient()
        self.e.fx_node = 1002
        self.e.lane_nodes = [2000 + i for i in range(self.e.LANES)]

    def test_stem_buses_are_private_and_in_instrument_order(self):
        e = self.e
        buses = [e.stem_bus(i) for i in e.STEM_IDS]
        self.assertEqual(buses, sorted(set(buses)))
        self.assertGreater(buses[0], e.prism_bus_base + 32 * (e.PRISM_SLOTS - 1))
        self.assertEqual(e.stem_trash_bus, buses[-1] + 2)
        self.assertEqual(tuple(STEM_BUFFERS_BY_ID), e.STEM_IDS)       # the recorder's order is the engine's

    def test_lanes_write_to_the_spare_bus_until_stems_are_recorded(self):
        e = self.e
        e.set_lane_stem(3, "orbital")
        self.assertEqual(e._stem_out_for(3), e.stem_trash_bus)
        e.stems_begin()
        self.assertEqual(e._stem_out_for(3), e.stem_bus("orbital"))
        self.assertIn(("/n_set", 2003, "stem_out", e.stem_bus("orbital")), e.client.sent)
        e.set_lane_stem(3, "prism")                    # a scene recall moved PRISM onto the lane
        self.assertEqual(e.client.sent[-1], ("/n_set", 2003, "stem_out", e.stem_bus("prism")))
        e.stems_end()
        self.assertEqual(e.client.sent[-1], ("/n_set", 2000 + e.LANES - 1, "stem_out", e.stem_trash_bus))
        self.assertEqual(e._stem_out_for(3), e.stem_trash_bus)

    def test_an_instrument_without_a_stem_goes_to_the_spare_bus(self):
        self.e.set_lane_stem(0, "test_voice")
        self.e.stems_begin()
        self.assertEqual(self.e._stem_out_for(0), self.e.stem_trash_bus)

    def test_stem_recorder_runs_after_the_lanes_and_reports_its_peak(self):
        e = self.e
        node = e.record_start(901, "/tmp/s.wav", source="stem:sediment")
        start = e.client.sent[-1][-1]
        self.assertEqual(start, build_message("/s_new", "biome_stem_rec", node, 3, 1002,
                                              "in_bus", e.stem_bus("sediment"), "buf", 901, "id", 1))
        e._on_stem("/biome/stem", [node, 1, 0.25, 0.5])
        e._on_stem("/biome/stem", [node, 1, 0.1, 0.2])
        self.assertEqual(e.stem_peaks[1], 0.5)
        e.stems_begin()
        self.assertEqual(e.stem_peaks, {})


class FakeStemEngine:
    def __init__(self):
        self.sample_events = queue.SimpleQueue()
        self.calls, self.stem_peaks, self.active = [], {}, False

    def record_start(self, buf, path, sample_format="int24", source="input"):
        self.calls.append(("start", buf, Path(path).name, source))
        Path(path).write_bytes(b"RIFF")
        return 7000 + buf

    def record_stop(self, node, buf):
        self.calls.append(("stop", buf))

    def stems_begin(self):
        self.active = True

    def stems_end(self):
        self.active = False


class StemTakeTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "BIOME Recordings"
        self.messages = []
        self.engine = FakeStemEngine()
        self.master = Recorder(self.root, log=self.messages.append, source="master", buffer=96,
                               subfolder="", prefix="BIOME")
        self.master.attach(self.engine)
        self.take = StemTake(self.master, log=self.messages.append)
        self.take.attach(self.engine)

    def begin(self):
        folder = self.take.folder_for()
        self.assertIsNotNone(folder)
        self.assertTrue(self.master.start(folder / "Master.wav"))
        self.assertTrue(self.take.start())
        return folder

    def test_a_take_is_a_folder_with_the_master_and_five_stems_from_one_start(self):
        folder = self.begin()
        self.assertEqual(folder.parent, self.root)
        names = [c[2] for c in self.engine.calls]
        self.assertEqual(names, ["Master.wav"] + [STEM_NAMES[s] + ".wav" for s in STEM_BUFFERS_BY_ID])
        self.assertEqual([c[3] for c in self.engine.calls[1:]], [f"stem:{s}" for s in STEM_BUFFERS_BY_ID])
        self.assertTrue(self.engine.active)

    def close_all(self):
        for buf in (96, *STEM_BUFFERS_BY_ID.values()):
            self.master.on_event(("done", "/b_close", buf))
            self.take.on_event(("done", "/b_close", buf))
        self.take.tidy()

    def test_silent_stems_are_removed_and_take_txt_says_so(self):
        folder = self.begin()
        self.engine.stem_peaks = {2: 0.3, 4: 1.0}          # ORBITAL played; PRISM hit full scale
        self.master.stop()
        self.take.tick()
        self.assertFalse(self.engine.active)               # the stem buses are given back
        self.close_all()
        left = sorted(p.name for p in folder.iterdir())
        self.assertEqual(left, ["Master.wav", "ORBITAL.wav", "PRISM.wav", "take.txt"])
        text = (folder / "take.txt").read_text()
        self.assertIn("MYCELIUM: not played", text)
        self.assertIn("ORBITAL: highest level -10.5 dBFS", text)
        self.assertTrue(any("PRISM stem reached full scale" in m for m in self.messages))
        self.assertTrue(any("Stems saved" in m and "ORBITAL, PRISM" in m for m in self.messages))

    def test_the_stems_stop_when_the_master_ends_by_itself(self):
        self.begin()
        self.master.started -= 121 * 60
        self.master.tick()                                 # the two-hour limit
        self.assertFalse(self.master.recording)
        self.take.tick()
        self.assertFalse(self.take.active)
        stops = [c for c in self.engine.calls if c[0] == "stop"]
        self.assertEqual(len(stops), 6)

    def test_no_room_means_master_only(self):
        from biome.core import recorder
        old = recorder._free_mb
        recorder._free_mb = lambda folder: 1000.0
        try:
            self.assertIsNone(self.take.folder_for())
        finally:
            recorder._free_mb = old
        self.assertIn("Stems need", self.messages[-1])


@unittest.skipUnless(ENABLED, "set BIOME_SCSYNTH_TESTS=1 to run against a real scsynth")
class RealStemTests(unittest.TestCase):
    """A real scsynth: a note on a lane tagged ORBITAL lands in ORBITAL.wav only; files line up."""

    def test_the_stem_holds_its_instrument_and_files_align(self):
        from biome.config import find_scsynth
        from biome.engine.server import ScsynthServer
        config = load_config()
        engine = AudioEngine(ScsynthServer(find_scsynth(config), config), config)
        engine.start()
        try:
            root = Path(tempfile.mkdtemp()) / "BIOME Recordings"
            messages = []
            master = Recorder(root, log=messages.append, source="master", buffer=96, subfolder="", prefix="BIOME")
            master.attach(engine)
            take = StemTake(master, log=messages.append)
            take.attach(engine)
            engine.set_lane_stem(2, "orbital")
            folder = take.folder_for()
            self.assertTrue(master.start(folder / "Master.wav"))
            self.assertTrue(take.start())
            engine.lane(2).synth_on("biome_orb_hum", {"freq": 220.0, "amp": 0.1})
            time.sleep(2.5)
            master.stop()
            take.tick()
            end = time.monotonic() + 8
            while time.monotonic() < end and take.recorders:
                while not engine.sample_events.empty():
                    event = engine.sample_events.get()
                    master.on_event(event)
                    take.on_event(event)
                take.tidy()
                time.sleep(0.02)
            self.assertEqual(engine.failures, [])
            left = sorted(p.name for p in folder.iterdir())
            self.assertEqual(left, ["Master.wav", "ORBITAL.wav", "take.txt"], messages)
            sizes = [(folder / n).stat().st_size for n in ("Master.wav", "ORBITAL.wav")]
            self.assertLess(abs(sizes[0] - sizes[1]), 48000 * 6 * 0.3)    # within 0.3 s of each other
            body = (folder / "ORBITAL.wav").read_bytes()
            body = body[body.index(b"data") + 8:]
            peak = max(abs(int.from_bytes(body[i:i + 3], "big", signed=True))
                       for i in range(0, min(len(body), 600000) - 2, 21))
            self.assertGreater(peak, 100000)
        finally:
            engine.stop(fade_s=0.1)


if __name__ == "__main__":
    unittest.main()
