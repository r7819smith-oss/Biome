"""Recording line in and importing sounds (milestone SL-D)."""

import os
import queue
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from biome.core import recorder as rec
from biome.core.recorder import (IMPORTED, RECORD_BUFFER, RECORDED, Importer, Recorder,
                                 free_name)
from biome.core.samples import read_header
from test_samples import aiff, wav

ENABLED = os.environ.get("BIOME_SCSYNTH_TESTS") == "1"


class FakeRecordEngine:
    def __init__(self):
        self.sample_events = queue.SimpleQueue()
        self.calls = []

    def record_start(self, buf, path, sample_format="int24", source="input"):
        self.calls.append(("start", buf, path))
        return 7000

    def record_stop(self, node, buf):
        self.calls.append(("stop", node, buf))


class FreeNameTests(unittest.TestCase):
    def test_taken_names_get_a_number(self):
        d = Path(tempfile.mkdtemp())
        self.assertEqual(free_name(d, "a.wav"), d / "a.wav")
        (d / "a.wav").write_bytes(b"")
        self.assertEqual(free_name(d, "a.wav"), d / "a 2.wav")
        (d / "a 2.wav").write_bytes(b"")
        self.assertEqual(free_name(d, "a.wav"), d / "a 3.wav")


class RecorderTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "BIOME Samples"
        self.messages, self.saved = [], []
        self.engine = FakeRecordEngine()
        self.r = Recorder(self.root, log=self.messages.append, on_saved=self.saved.append)
        self.r.attach(self.engine)

    def test_start_stop_and_saved_once_closed(self):
        self.assertTrue(self.r.start())
        self.assertTrue(self.r.recording)
        kind, buf, path = self.engine.calls[0]
        self.assertEqual((kind, buf), ("start", RECORD_BUFFER))
        self.assertEqual(Path(path).parent, self.root / RECORDED)
        self.assertTrue(Path(path).name.startswith("Recording "))
        self.assertTrue((self.root / RECORDED).is_dir())
        self.assertEqual(self.r.view()[2], Path(path).name)
        self.r.toggle()                                         # the Record button again
        self.assertFalse(self.r.recording)
        self.assertEqual(self.engine.calls[1], ("stop", 7000, RECORD_BUFFER))
        self.assertEqual(self.saved, [])                        # not until the file is closed
        self.assertTrue(self.r.on_event(("done", "/b_close", RECORD_BUFFER)))
        self.assertEqual(self.saved, [Path(path)])
        self.assertFalse(self.r.on_event(("done", "/b_allocRead", 100)))   # a sample's

    def test_reminds_when_dry_monitoring_is_off(self):
        r = Recorder(self.root, log=self.messages.append, monitoring=lambda: False)
        r.attach(self.engine)
        r.start()
        self.assertIn("Dry monitoring is off", self.messages[-1])
        self.r.start()
        self.assertNotIn("Dry monitoring", self.messages[-1])

    def test_cannot_record_without_a_server_or_folder(self):
        r = Recorder(self.root, log=self.messages.append)
        r.attach(object())
        self.assertFalse(r.start())
        self.assertIn("audio server is not running", self.messages[-1])
        r = Recorder(None, log=self.messages.append)
        r.attach(self.engine)
        self.assertFalse(r.start())
        self.assertIn("no sample folder", self.messages[-1])

    def test_refuses_when_the_disk_is_nearly_full(self):
        with mock.patch.object(rec, "_free_mb", return_value=100.0):
            self.assertFalse(self.r.start())
        self.assertIn("MB free", self.messages[-1])

    def test_stops_itself_at_the_time_limit(self):
        self.r.start()
        self.r.started -= rec.MAX_MINUTES * 60
        self.r.tick()
        self.assertFalse(self.r.recording)
        self.assertIn("30 minutes", self.messages[-1])

    def test_failure_is_reported_and_tidied(self):
        self.r.start()
        self.r.on_event(("fail", "/b_write", -1, "cannot open file"))
        self.assertFalse(self.r.recording)
        self.assertIn("Recording failed: cannot open file", self.messages[-1])
        self.assertEqual(self.engine.calls[-1][0], "stop")

    def test_server_restart_ends_the_take(self):
        self.r.start()
        self.r.attach(FakeRecordEngine())
        self.assertFalse(self.r.recording)
        self.assertIn("may be incomplete", self.messages[-1])


class ImporterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "BIOME Samples"
        self.messages, self.saved = [], []
        self.i = Importer(self.root, log=self.messages.append, on_saved=self.saved.extend)

    def run_import(self, paths):
        self.i.start(paths)
        self.assertTrue(self.i.busy)
        end = time.monotonic() + 5
        while self.i.busy and time.monotonic() < end:
            self.i.poll()
            time.sleep(0.01)
        self.assertFalse(self.i.busy)

    def test_copies_good_files_and_skips_the_rest(self):
        src = self.tmp / "Desktop"
        a = wav(src / "kick.wav", 1, 48000, 480)
        b = aiff(src / "pad.aiff", 2, 44100, 441)
        (src / "notes.txt").write_text("hello")
        bad = src / "broken.wav"
        bad.write_bytes(b"RIFF" + bytes(40))
        self.run_import([a, b, src / "notes.txt", bad])
        imported = self.root / IMPORTED
        self.assertEqual(sorted(p.name for p in imported.iterdir()), ["kick.wav", "pad.aiff"])
        self.assertTrue(a.exists() and b.exists())                     # originals untouched
        self.assertEqual(read_header(imported / "kick.wav")["frames"], 480)
        self.assertEqual(len(self.saved), 2)
        self.assertIn("Imported 2 sounds into Imported.", self.messages)
        self.assertTrue(any(m.startswith("Not imported:") and "notes.txt" in m
                            and "broken.wav" in m for m in self.messages))

    def test_same_name_twice_is_not_overwritten(self):
        a = wav(self.tmp / "x" / "rain.wav", 1, 48000, 480)
        self.run_import([a])
        self.run_import([a])
        names = sorted(p.name for p in (self.root / IMPORTED).iterdir())
        self.assertEqual(names, ["rain 2.wav", "rain.wav"])

    def test_a_dropped_folder_is_walked(self):
        src = self.tmp / "Pack"
        wav(src / "one.wav", 1, 48000, 48)
        wav(src / "deeper" / "two.wav", 1, 48000, 48)
        (src / ".hidden.wav").write_bytes(b"")
        self.run_import([src])
        self.assertEqual(sorted(p.name for p in (self.root / IMPORTED).iterdir()),
                         ["one.wav", "two.wav"])

    def test_files_already_in_the_library_are_not_copied_again(self):
        inside = wav(self.root / IMPORTED / "here.wav", 1, 48000, 48)
        self.run_import([inside])
        self.assertTrue(any("already in the library" in m for m in self.messages))
        self.assertEqual([p.name for p in (self.root / IMPORTED).iterdir()], ["here.wav"])


class DemoFolderTests(unittest.TestCase):
    def test_demo_sounds_are_short_stereo_wavs(self):
        demo = Path(__file__).resolve().parent.parent / "samples" / "demo"
        sounds = sorted(demo.glob("*.wav"))
        self.assertEqual(len(sounds), 5)
        for path in sounds:
            h = read_header(path)
            self.assertEqual(h["channels"], 2, path.name)
            self.assertTrue(3.0 < h["frames"] / h["sample_rate"] < 8.0, path.name)


@unittest.skipUnless(ENABLED, "set BIOME_SCSYNTH_TESTS=1 to run against a real scsynth")
class RealRecordTests(unittest.TestCase):
    """Records two seconds of the (silent) input bus with a real scsynth."""

    def test_records_a_readable_wav(self):
        from biome.config import find_scsynth, load_config
        from biome.engine.engine import AudioEngine
        from biome.engine.server import ScsynthServer
        config = load_config()
        engine = AudioEngine(ScsynthServer(find_scsynth(config), config), config)
        engine.start()
        try:
            root = Path(tempfile.mkdtemp()) / "BIOME Samples"
            saved = []
            r = Recorder(root, on_saved=saved.append)
            r.attach(engine)
            self.assertTrue(r.start())
            time.sleep(2.0)
            r.stop()
            end = time.monotonic() + 5
            while not saved and time.monotonic() < end:
                while not engine.sample_events.empty():
                    r.on_event(engine.sample_events.get())
                time.sleep(0.02)
            self.assertEqual(len(saved), 1)
            h = read_header(saved[0])
            rate = engine.server.sample_rate            # measured, so a little off nominal
            self.assertEqual(h["channels"], 2)
            self.assertLess(abs(h["sample_rate"] - rate), rate * 0.01)
            self.assertGreater(h["frames"], rate * 1.5)
            self.assertEqual(engine.failures, [])
        finally:
            engine.stop(fade_s=0.1)


if __name__ == "__main__":
    unittest.main()
