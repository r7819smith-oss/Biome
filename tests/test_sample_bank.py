"""Sounds in the audio server and auditioning them (milestone SL-B).

The first tests use a stand-in engine that records commands; with BIOME_SCSYNTH_TESTS=1
the rest load, stream, play and free real files in a real audio server.
"""

import os
import queue
import tempfile
import time
import unittest
from pathlib import Path

from biome.core.sample_bank import (FIRST_BUFFER, REUSE_AFTER_S, STREAM_FRAMES, Audition,
                                    SampleBank)
from biome.core.samples import MemoryBudget, SampleInfo, read_header
from test_samples import aiff, wav

ENABLED = os.environ.get("BIOME_SCSYNTH_TESTS") == "1"


def info(path: Path, rel=None) -> SampleInfo:
    h = read_header(path)
    return SampleInfo(str(path), rel or path.name, "Test", str(path.parent), **h)


class RecordingEngine:
    """Records buffer and player commands; tests push the server's replies."""

    def __init__(self, rate=48000.0):
        self.sample_events = queue.SimpleQueue()
        self.calls = []
        self.server = type("S", (), {"sample_rate": rate})()
        self._nodes = iter(range(5000, 6000))

    def buffer_load(self, buf, path, channels=None):
        self.calls.append(("load", buf, path, channels))

    def buffer_cue(self, buf, path, channels, file_channels=None):
        self.calls.append(("cue", buf, path, channels, file_channels))

    def buffer_free(self, buf, close=False):
        self.calls.append(("free", buf, close))

    def sample_on(self, synthdef, buf, params):
        node = next(self._nodes)
        self.calls.append(("on", synthdef, buf, dict(params), node))
        return node

    def sample_release(self, node, release=0.3):
        self.calls.append(("release", node))

    def sample_kill(self, node, fade_s=0.1):
        self.calls.append(("kill", node))

    def done(self, buf, command="/b_allocRead"):
        self.sample_events.put(("done", command, buf))


class BankTests(unittest.TestCase):
    def setUp(self):
        d = Path(tempfile.mkdtemp())
        self.short = info(wav(d / "short.wav", 2, 48000, 48000))               # 1 s stereo
        self.mono = info(wav(d / "mono.wav", 1, 44100, 4410))
        self.long = info(wav(d / "long.wav", 2, 44100, 44100 * 25))           # 25 s: streamed
        self.quad = info(wav(d / "quad.wav", 4, 48000, 480))
        self.engine = RecordingEngine()
        self.bank = SampleBank(MemoryBudget(64))
        self.bank.attach(self.engine)

    def test_short_sound_loads_whole_and_frees_when_released(self):
        a = self.bank.acquire(self.short)
        self.assertEqual(self.engine.calls[0], ("load", FIRST_BUFFER, self.short.path, None))
        self.assertEqual((a.stream, a.channels, a.player), (False, 2, "biome_sample_play2"))
        self.assertEqual(self.bank.budget.used, 48000 * 2 * 4)
        self.engine.done(a.buf)
        self.bank.poll()
        self.assertEqual(a.state, "ready")
        b = self.bank.acquire(self.short)                  # shared, not loaded twice
        self.assertIs(a, b)
        self.assertEqual(len(self.engine.calls), 1)
        self.bank.release(a)
        self.assertEqual(self.engine.calls[-1][0], "load")
        self.bank.release(b)
        self.assertEqual(self.engine.calls[-1], ("free", FIRST_BUFFER, False))
        self.assertEqual(self.bank.budget.used, 0)

    def test_long_sound_streams_with_a_cue_buffer(self):
        a = self.bank.acquire(self.long)
        self.assertEqual(self.engine.calls[0], ("cue", a.buf, self.long.path, 2, None))
        self.assertTrue(a.stream)
        self.assertEqual(a.nbytes, STREAM_FRAMES * 2 * 4)
        self.engine.done(a.buf, "/b_read")
        self.bank.poll()
        self.assertEqual(a.state, "ready")
        self.bank.release(a)
        self.assertEqual(self.engine.calls[-1], ("free", a.buf, True))   # file closed too

    def test_mono_and_many_channels_pick_channels(self):
        m = self.bank.acquire(self.short, mono=True)
        self.assertEqual(self.engine.calls[-1][3], [0])
        q = self.bank.acquire(self.quad)
        self.assertEqual(q.channels, 2)
        self.assertEqual(self.engine.calls[-1][3], [0, 1])
        self.assertNotEqual(m.buf, q.buf)

    def test_memory_limit_streams_or_refuses(self):
        bank = SampleBank(MemoryBudget(1))                 # 1 MB
        bank.attach(self.engine)
        big = info(wav(Path(tempfile.mkdtemp()) / "big.wav", 2, 48000, 48000 * 3))   # 1.1 MB whole
        a = bank.acquire(big)
        self.assertTrue(a.stream)                          # too big whole: streamed instead
        self.assertIsNone(bank.acquire(self.long))         # a second cue buffer does not fit
        self.assertIn("not enough sample memory", bank.problem)

    def test_failures_are_reported(self):
        a = self.bank.acquire(self.short)
        self.engine.sample_events.put(("fail", "/b_allocRead", a.buf,
                                       "File '/x' could not be opened: No such file"))
        self.bank.poll()
        self.assertEqual(a.state, "failed")
        self.assertIn("could not be opened", a.problem)
        self.assertIsNone(SampleBank(MemoryBudget(8)).acquire(self.short))   # no server

    def test_freed_buffer_numbers_rest_before_reuse(self):
        a = self.bank.acquire(self.short)
        self.bank.release(a)
        b = self.bank.acquire(self.mono)
        self.assertNotEqual(a.buf, b.buf)
        self.assertNotIn(a.buf, self.bank._free)
        time.sleep(REUSE_AFTER_S + 0.05)
        self.bank.poll()
        self.assertIn(a.buf, self.bank._free)

    def test_server_restart_forgets_everything(self):
        self.bank.acquire(self.short)
        self.bank.attach(RecordingEngine())
        self.assertEqual(self.bank.loaded(), ())
        self.assertEqual(self.bank.budget.used, 0)


class AuditionTests(unittest.TestCase):
    def setUp(self):
        d = Path(tempfile.mkdtemp())
        self.one = info(wav(d / "one.wav", 1, 48000, 4800))
        self.two = info(wav(d / "two.wav", 2, 44100, 44100 * 30))          # streamed
        self.engine = RecordingEngine(rate=48000.0)
        self.bank = SampleBank(MemoryBudget(64))
        self.bank.attach(self.engine)
        self.lines = []
        self.a = Audition(self.bank, log=self.lines.append)

    def test_plays_when_loaded_and_frees_after_it_ends(self):
        self.a.play(self.one)
        self.assertEqual(self.a.view()[:2], ("loading", "one.wav"))
        self.a.tick()
        self.assertFalse(any(c[0] == "on" for c in self.engine.calls))   # not before loaded
        self.engine.done(FIRST_BUFFER)
        self.bank.poll()
        self.a.tick()
        on = [c for c in self.engine.calls if c[0] == "on"][0]
        self.assertEqual(on[1], "biome_sample_play1")
        self.assertAlmostEqual(on[3]["amp"], 10 ** (-12 / 20))      # -12 dB default
        self.assertEqual(self.a.state, "playing")
        self.engine.sample_events.put(("end", on[4]))     # it reached its end
        self.bank.poll()
        self.assertEqual(self.a.state, "idle")
        self.assertEqual(self.engine.calls[-1], ("free", FIRST_BUFFER, False))

    def test_streamed_sound_plays_at_the_right_speed(self):
        self.a.play(self.two)
        self.engine.done(FIRST_BUFFER, "/b_read")
        self.bank.poll()
        self.a.tick()
        on = [c for c in self.engine.calls if c[0] == "on"][0]
        self.assertEqual(on[1], "biome_sample_stream2")
        self.assertAlmostEqual(on[3]["rate"], 44100 / 48000)
        self.assertEqual(self.a.view()[2], "streamed from disk")

    def test_next_sound_waits_for_the_fade(self):
        self.a.play(self.one)
        self.engine.done(FIRST_BUFFER)
        self.bank.poll()
        self.a.tick()
        first = self.a.node
        self.a.play(self.two)
        self.assertEqual(self.engine.calls[-1], ("release", first))
        self.assertEqual(self.a.view()[:2], ("stopping", "one.wav"))
        self.engine.sample_events.put(("end", first))
        self.bank.poll()
        self.assertEqual(self.a.view()[:2], ("loading", "two.wav"))

    def test_stop_while_loading_and_a_missing_file(self):
        self.a.play(self.one)
        self.a.stop()
        self.assertEqual(self.a.state, "idle")
        self.a.play(self.one)
        buf = self.bank.loaded()[0].buf
        self.engine.sample_events.put(("fail", "/b_allocRead", buf, "could not be opened"))
        self.bank.poll()
        self.a.tick()
        self.assertEqual(self.a.state, "idle")
        self.assertTrue(any("Cannot play one.wav" in line for line in self.lines))

    def test_player_that_never_reports_its_end_is_killed(self):
        import biome.core.sample_bank as sb
        self.a.play(self.one)
        self.engine.done(FIRST_BUFFER)
        self.bank.poll()
        self.a.tick()
        self.a.stop()
        self.a.stopping_at -= sb.END_TIMEOUT_S + 1
        self.a.tick()
        self.assertIn(("kill", 5000), self.engine.calls)
        self.assertEqual(self.a.state, "idle")


@unittest.skipUnless(ENABLED, "set BIOME_SCSYNTH_TESTS=1 to run against a real scsynth")
class RealServerTests(unittest.TestCase):
    """Makes quiet sound (-30 dB master)."""

    @classmethod
    def setUpClass(cls):
        from biome.config import find_scsynth, load_config
        from biome.engine.engine import AudioEngine
        from biome.engine.server import ScsynthServer
        cls.config = load_config()
        cls.engine = AudioEngine(ScsynthServer(find_scsynth(cls.config), cls.config), cls.config)
        cls.engine.start()
        cls.engine.set_master_db(-30)

    @classmethod
    def tearDownClass(cls):
        cls.engine.stop(fade_s=0.1)

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.bank = SampleBank(MemoryBudget(64))
        self.bank.attach(self.engine)
        self.audition = Audition(self.bank)

    def run_until(self, predicate, timeout=6.0):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            self.bank.poll()
            self.audition.tick()
            if predicate():
                return True
            time.sleep(0.01)
        return False

    def noisy(self, path, channels, rate, seconds, kind="wav"):
        """A file of quiet noise, so the output meter can see it play."""
        import random
        import struct
        frames = int(rate * seconds)
        r = random.Random(1)
        data = b"".join(struct.pack("<h", int(r.uniform(-8000, 8000))) for _ in range(frames * channels))
        p = wav(path, channels, rate, frames)
        raw = bytearray(p.read_bytes())
        raw[-len(data):] = data
        p.write_bytes(bytes(raw))
        return info(p)

    def test_short_and_streamed_sounds_play_and_are_freed(self):
        for sample in (self.noisy(self.dir / "short.wav", 2, 48000, 0.6),
                       self.noisy(self.dir / "mono44.wav", 1, 44100, 0.6),
                       self.noisy(self.dir / "long.wav", 2, 44100, 21.0)):
            with self.subTest(sample.rel):
                self.audition.play(sample)
                self.assertTrue(self.run_until(lambda: self.audition.state == "playing"),
                                self.bank.loaded()[0].problem if self.bank.loaded() else "")
                self.assertTrue(self.run_until(lambda: max(self.engine.output_levels) > 1e-4),
                                "no sound")
                self.audition.stop()
                self.assertTrue(self.run_until(lambda: self.audition.state == "idle"))
                self.assertEqual(self.bank.budget.used, 0)
        # Freed in the server too: the buffers report no frames afterwards.
        time.sleep(0.6)
        for buf in (FIRST_BUFFER, FIRST_BUFFER + 1, FIRST_BUFFER + 2):
            reply = self.engine.client.request("/b_query", (buf,), "/b_info", 2.0,
                                               match=lambda p, b=buf: p[0] == b)
            self.assertEqual(reply[1], 0, f"buffer {buf} not freed")
        self.assertEqual(self.engine.failures, [])

    def test_short_sound_ends_by_itself(self):
        sample = self.noisy(self.dir / "blip.wav", 1, 48000, 0.2)
        self.audition.play(sample)
        self.assertTrue(self.run_until(lambda: self.audition.state == "playing"))
        self.assertTrue(self.run_until(lambda: self.audition.state == "idle", 3.0))

    def test_missing_file_is_reported(self):
        lines = []
        self.audition.log = lines.append
        sample = info(wav(self.dir / "gone.wav"))
        os.remove(sample.path)
        self.audition.play(sample)
        self.assertTrue(self.run_until(lambda: self.audition.state == "idle"))
        self.assertTrue(any("could not be opened" in line for line in lines), lines)
        self.assertEqual(self.engine.failures, [])

    def test_aiff_and_four_channels(self):
        for sample in (info(aiff(self.dir / "a.aiff", 2, 44100, 4410)),
                       info(wav(self.dir / "quad.wav", 4, 48000, 4800))):
            with self.subTest(sample.rel):
                self.audition.play(sample)
                self.assertTrue(self.run_until(lambda: self.audition.state == "playing"))
                self.assertTrue(self.run_until(lambda: self.audition.state == "idle", 3.0))
