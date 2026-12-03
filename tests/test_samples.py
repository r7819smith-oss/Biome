"""The shared sample library's index (milestone SL-A).

Test files are written here byte by byte, following the WAV and AIFF specifications
cited in biome/core/samples.py, so the header reader is checked against files it did
not write itself. With BIOME_SCSYNTH_TESTS=1 the same files are also loaded by the real
audio server, which must agree on frames, channels and sample rate.
"""

import math
import os
import struct
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from biome.core.samples import (DEMO, UNSORTED, MemoryBudget, SampleError, SampleLibrary,
                                load_index, read_header, scan_folders)

ENABLED = os.environ.get("BIOME_SCSYNTH_TESTS") == "1"


def wav(path, channels=1, rate=48000, frames=480, tag=1, bits=16, extensible=False,
        data_size=None, riff_size=None):
    block = channels * bits // 8
    data = bytes(frames * block)
    if extensible:
        guid = struct.pack("<H", tag) + bytes.fromhex("000000001000800000aa00389b71")
        fmt = struct.pack("<HHIIHHHHI", 0xFFFE, channels, rate, rate * block, block, bits,
                          22, bits, 0) + guid
    else:
        fmt = struct.pack("<HHIIHH", tag, channels, rate, rate * block, block, bits)
    extra = b"LIST" + struct.pack("<I", 5) + b"hello" + b"\0"     # an odd chunk, padded
    body = (b"WAVE" + b"fmt " + struct.pack("<I", len(fmt)) + fmt + extra
            + b"data" + struct.pack("<I", len(data) if data_size is None else data_size) + data)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(b"RIFF" + struct.pack("<I", len(body) if riff_size is None
                                                  else riff_size) + body)
    return Path(path)


def extended(value: float) -> bytes:
    """An 80-bit IEEE extended number, as AIFF stores its sample rate."""
    if value == 0:
        return bytes(10)
    exponent = math.frexp(value)[1] - 1
    mantissa = int(value * 2 ** (63 - exponent))
    return struct.pack(">H", exponent + 16383) + mantissa.to_bytes(8, "big")


def aiff(path, channels=2, rate=44100, frames=441, bits=16, kind=None):
    comm = struct.pack(">hIh", channels, frames, bits) + extended(rate)
    form = b"AIFF"
    if kind is not None:
        form = b"AIFC"
        comm += kind + b"\x04none" + b"\0"           # pascal string, padded to even
    data = bytes(frames * channels * bits // 8)
    ssnd = struct.pack(">II", 0, 0) + data
    body = (form + b"COMM" + struct.pack(">I", len(comm)) + comm
            + b"SSND" + struct.pack(">I", len(ssnd)) + ssnd)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(b"FORM" + struct.pack(">I", len(body)) + body)
    return Path(path)


class HeaderTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def test_wav_pcm_float_and_extensible(self):
        h = read_header(wav(self.dir / "a.wav", 1, 48000, 480))
        self.assertEqual((h["frames"], h["channels"], h["sample_rate"], h["bits"], h["encoding"]),
                         (480, 1, 48000.0, 16, "pcm"))
        h = read_header(wav(self.dir / "b.wav", 2, 96000, 1000, tag=3, bits=32))
        self.assertEqual((h["frames"], h["channels"], h["encoding"]), (1000, 2, "float"))
        h = read_header(wav(self.dir / "c.wav", 2, 44100, 300, tag=1, bits=24, extensible=True))
        self.assertEqual((h["frames"], h["bits"], h["encoding"]), (300, 24, "pcm"))
        h = read_header(wav(self.dir / "d.wav", 1, 48000, 64, tag=3, bits=32, extensible=True))
        self.assertEqual(h["encoding"], "float")

    def test_wav_left_unfinished_by_a_recorder(self):
        """As scsynth 3.13 reads them (checked against the server): a RIFF size of 0 or a
        data size past the end still play what is there; a data size of 0 is no sound."""
        h = read_header(wav(self.dir / "r.wav", 2, 48000, 500, riff_size=0))
        self.assertEqual(h["frames"], 500)
        h = read_header(wav(self.dir / "s.wav", 1, 48000, 100, data_size=0xFFFFFFFF,
                            riff_size=0xFFFFFFFF))
        self.assertEqual(h["frames"], 100)
        h = read_header(wav(self.dir / "t.wav", 1, 48000, 100, data_size=40))
        self.assertEqual(h["frames"], 20)
        with self.assertRaises(SampleError):
            read_header(wav(self.dir / "u.wav", 1, 48000, 100, data_size=0))

    def test_aiff_and_aifc(self):
        h = read_header(aiff(self.dir / "a.aif", 2, 44100, 441))
        self.assertEqual((h["frames"], h["channels"], h["sample_rate"], h["bits"]),
                         (441, 2, 44100.0, 16))
        for rate in (22050, 48000, 88200, 96000, 192000):
            self.assertEqual(read_header(aiff(self.dir / f"{rate}.aiff", 1, rate, 10))["sample_rate"],
                             float(rate))
        h = read_header(aiff(self.dir / "b.aifc", 1, 48000, 48, bits=32, kind=b"fl32"))
        self.assertEqual(h["encoding"], "float")
        h = read_header(aiff(self.dir / "c.aifc", 2, 48000, 48, kind=b"sowt"))
        self.assertEqual(h["encoding"], "pcm")

    def test_unusable_files_say_why(self):
        bad = self.dir / "text.wav"
        bad.write_text("this is a text file, not a sound file")
        cases = {
            bad: "not a WAV or AIFF",
            wav(self.dir / "mp3ish.wav", tag=85): "compressed WAV",
            aiff(self.dir / "ima.aifc", kind=b"ima4"): "compressed AIFF (ima4)",
            wav(self.dir / "empty.wav", frames=0): "no sound",
            wav(self.dir / "silly.wav", rate=50): "sample rate",
        }
        rf64 = self.dir / "big.wav"
        rf64.write_bytes(b"RF64" + bytes(40))
        cases[rf64] = "RF64"
        for path, why in cases.items():
            with self.assertRaises(SampleError, msg=path.name) as ctx:
                read_header(path)
            self.assertIn(why, str(ctx.exception))


class ScanTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "BIOME Samples"
        self.demo = Path(tempfile.mkdtemp()) / "demo"
        wav(self.root / "Field recordings" / "rain.wav", 2, 48000, 48000 * 3)
        wav(self.root / "Field recordings" / "deep" / "birds.wav", 1, 48000, 48000)
        aiff(self.root / "Textures" / "hum.aiff", 1, 44100, 44100)
        wav(self.root / "loose.wav")
        (self.root / "notes.txt").write_text("not a sound")
        (self.root / "._rain.wav").write_bytes(b"\0" * 10)          # macOS metadata file
        wav(self.root / ".hidden" / "secret.wav")
        (self.root / "Broken").mkdir()
        (self.root / "Broken" / "bad.wav").write_text("this is a text file, not a sound file")
        wav(self.demo / "hello.wav")
        self.folders = [(str(self.root), "user"), (str(self.demo), "demo")]

    def test_finds_sounds_with_categories_and_skips_the_rest(self):
        r = scan_folders(self.folders)
        by_rel = {s.rel: s for s in r.samples}
        self.assertEqual(set(by_rel), {"Field recordings/rain.wav",
                                       "Field recordings/deep/birds.wav", "Textures/hum.aiff",
                                       "loose.wav", "Broken/bad.wav", "hello.wav"})
        self.assertEqual(by_rel["Field recordings/deep/birds.wav"].category, "Field recordings")
        self.assertEqual(by_rel["loose.wav"].category, UNSORTED)
        self.assertEqual(by_rel["hello.wav"].category, DEMO)
        self.assertIn("not a WAV or AIFF", by_rel["Broken/bad.wav"].problem)
        rain = by_rel["Field recordings/rain.wav"]
        self.assertAlmostEqual(rain.seconds, 3.0)
        self.assertEqual(rain.server_bytes(), 48000 * 3 * 2 * 4)
        self.assertEqual(rain.server_bytes(mono=True), 48000 * 3 * 4)
        self.assertEqual(r.samples[-1].category, DEMO)          # the demo comes last
        self.assertEqual([f.files for f in r.folders], [5, 1])

    def test_missing_folder_is_reported_not_an_error(self):
        r = scan_folders([(str(self.root.parent / "nowhere"), "user")])
        self.assertEqual(r.samples, ())
        self.assertFalse(r.folders[0].found)

    def test_index_saves_rereading_and_notices_changes(self):
        index_path = self.root.parent / "settings" / "sample-index.json"
        lib = SampleLibrary(self.folders, index_path)
        lib.rescan()
        lib.wait()
        self.assertEqual(lib.result.read, 6)
        self.assertTrue(index_path.exists())
        lib.rescan()
        lib.wait()
        self.assertEqual(lib.result.read, 0)                 # all from the index
        time.sleep(0.01)
        wav(self.root / "loose.wav", 1, 48000, 960)          # changed
        wav(self.root / "Textures" / "new.wav")              # new
        lib.rescan()
        lib.wait()
        self.assertEqual(lib.result.read, 2)
        loose = [s for s in lib.samples if s.rel == "loose.wav"][0]
        self.assertEqual(loose.frames, 960)
        self.assertEqual(len(load_index(index_path)), 7)

    def test_damaged_index_is_ignored(self):
        index_path = self.root.parent / "sample-index.json"
        index_path.write_text("{ not json")
        self.assertEqual(load_index(index_path), {})
        lib = SampleLibrary(self.folders, index_path)
        lib.rescan()
        lib.wait()
        self.assertEqual(lib.view().count, 5)

    def test_stops_at_the_file_limit(self):
        r = scan_folders(self.folders, max_files=3)
        self.assertEqual(len(r.samples), 3)
        self.assertTrue(r.truncated)

    def test_view_summarises_for_the_screen(self):
        lib = SampleLibrary(self.folders, None, memory_mb=256)
        self.assertEqual(lib.view().state, "not scanned")
        lib.rescan()
        self.assertEqual(lib.view().state, "scanning")
        line = lib.wait()
        self.assertEqual(line, "Sample library: 5 sounds in 4 categories.")
        v = lib.view()
        self.assertEqual(v.state, "ready")
        self.assertEqual(v.categories, (("Field recordings", 2), ("Textures", 1),
                                        (UNSORTED, 1), (DEMO, 1)))
        self.assertEqual(len(v.problems), 1)
        self.assertEqual(v.memory_limit_mb, 256)
        self.assertIs(lib.view(), v)                          # not rebuilt each frame

    def test_rescan_during_a_scan_runs_once_more(self):
        lib = SampleLibrary(self.folders, None)
        lib.rescan()
        lib.rescan()
        self.assertTrue(lib._again)
        lib.wait()
        self.assertTrue(lib.scanning)                         # the second scan started
        lib.wait()
        self.assertFalse(lib.scanning)


class MemoryTests(unittest.TestCase):
    def test_budget_refuses_rather_than_going_over(self):
        m = MemoryBudget(1)                                   # 1 MB
        self.assertTrue(m.reserve("a", 600_000))
        self.assertFalse(m.reserve("b", 600_000))
        self.assertTrue(m.reserve("a", 600_000))              # already held
        m.release("a")
        self.assertTrue(m.reserve("b", 600_000))
        self.assertEqual(m.used, 600_000)


class ControlAndScreenTests(unittest.TestCase):
    def test_control_thread_publishes_the_library_and_rescans(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from biome.config import load_config
        from biome.core.control import ControlThread
        from biome.hal.midi import MidiManager
        from test_midi import FakeBackend
        from test_session import FakeEngine
        tmp = Path(tempfile.mkdtemp())
        root = tmp / "samples"
        wav(root / "Textures" / "one.wav")
        env = {"BIOME_SAMPLES": str(root), "BIOME_SETTINGS": str(tmp / "s" / "settings.json")}
        with mock.patch.dict(os.environ, env):
            config = load_config()
            config["samples"]["demo_folder"] = str(tmp / "no demo")     # just the test's sounds
            c = ControlThread(config, engine=FakeEngine(),
                              midi=MidiManager(backend=FakeBackend([], []), poll_interval=60))
            c.start()
            try:
                self.assertTrue(_wait(lambda: c.snapshot().samples.state == "ready"))
                v = c.snapshot().samples
                self.assertEqual(v.count, 1)
                self.assertEqual(v.categories, (("Textures", 1),))
                self.assertTrue(any("Sample library: 1 sound" in m for m in c.snapshot().messages))
                wav(root / "Textures" / "two.wav")
                c.command("samples_rescan")
                self.assertTrue(_wait(lambda: c.snapshot().samples.count == 2))
                self.assertTrue((tmp / "s" / "sample-index.json").exists())
            finally:
                c.stop()

    def test_system_page_text(self):
        from biome.core.samples import FolderStatus, SamplesView
        from biome.ui.system import samples_text
        home = str(Path.home())
        missing = SamplesView("ready", folders=(FolderStatus(home + "/Music/BIOME Samples",
                                                             "user", False),),
                              memory_limit_mb=256)
        text = samples_text(missing)
        self.assertIn("0 sounds", text)
        self.assertIn("~/Music/BIOME Samples not found", text)
        full = SamplesView("ready", 3, (("Textures", 2), ("Demo", 1)), 12.4,
                           (("Broken/bad.wav", "not a WAV or AIFF file"),),
                           (FolderStatus(home + "/Music/BIOME Samples", "user", True, 4),),
                           memory_limit_mb=256)
        text = samples_text(full)
        self.assertIn("3 sounds, 12 min (Textures 2, Demo 1)", text)
        self.assertIn("Folder ~/Music/BIOME Samples; sample memory 0 of 256 MB in use", text)
        self.assertIn("1 file cannot be used: Broken/bad.wav (not a WAV or AIFF file)", text)


def _wait(predicate, timeout=5.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if predicate():
            return True
        time.sleep(0.02)
    return False


@unittest.skipUnless(ENABLED, "set BIOME_SCSYNTH_TESTS=1 to run against a real scsynth")
class ServerAgreesTests(unittest.TestCase):
    """The audio server reads the same files and must report what the index says."""

    def test_scsynth_reads_what_the_index_says(self):
        from biome.config import find_scsynth, load_config
        from biome.engine.engine import AudioEngine
        from biome.engine.server import ScsynthServer
        config = load_config()
        engine = AudioEngine(ScsynthServer(find_scsynth(config), config), config)
        engine.start()
        try:
            d = Path(tempfile.mkdtemp())
            files = [wav(d / "pcm.wav", 2, 48000, 4800), wav(d / "f.wav", 1, 44100, 999, tag=3, bits=32),
                     wav(d / "ext.wav", 2, 96000, 1234, bits=24, extensible=True),
                     aiff(d / "a.aiff", 1, 44100, 4410), aiff(d / "c.aifc", 2, 48000, 480, kind=b"sowt"),
                     wav(d / "rec.wav", 1, 48000, 777, riff_size=0),
                     wav(d / "long.wav", 1, 48000, 555, data_size=0xFFFFFFFF, riff_size=0xFFFFFFFF),
                     wav(d / "cut.wav", 2, 48000, 100, data_size=200)]
            for i, path in enumerate(files):
                h = read_header(path)
                buf = 900 + i
                done = engine.client.request("/b_allocRead", (buf, str(path), 0, 0), "/done", 3.0,
                                             match=lambda p: p[:2] == ["/b_allocRead", buf])
                self.assertIsNotNone(done, path.name)
                info = engine.client.request("/b_query", (buf,), "/b_info", 2.0,
                                             match=lambda p: p[0] == buf)
                self.assertIsNotNone(info, path.name)
                self.assertEqual((info[1], info[2]), (h["frames"], h["channels"]), path.name)
                self.assertAlmostEqual(info[3], h["sample_rate"], places=1, msg=path.name)
                engine.client.send("/b_free", buf)
        finally:
            engine.stop(fade_s=0.1)
