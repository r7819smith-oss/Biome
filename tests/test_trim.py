"""Trimming a sound's start and end (SP-C): the loudness picture, the trimmer with a
stand-in audio server, and the Launchpad timeline on the Samples page."""

import os
import queue
import struct
import tempfile
import time
import unittest
import wave
from pathlib import Path

from biome.core import trim
from biome.core.sample_bank import SampleBank
from biome.core.samples import MemoryBudget, SampleInfo, read_header
from biome.core.trim import BOXES, MIN_REGION, Trimmer, overview
from biome.hal.events import ControlEvent
import test_grain_mode
from test_nav_b import LPP, OK, BACK, CUSTOM, LEFT, RIGHT, UP

ENABLED = os.environ.get("BIOME_SCSYNTH_TESTS") == "1"


def shaped(n, frames=64000):
    """Silence for the first quarter, loud in the middle half, quiet in the last."""
    out = []
    for i in range(frames):
        part = i * 4 // frames
        amp = (0.0, 0.9, 0.9, 0.1)[part]
        out.append(amp * (1 if (i // 20) % 2 else -1))
    return out


def write_wav(path, width=2, channels=2, frames=64000):
    full = (1 << (8 * width - 1)) - 1
    data = bytearray()
    for v in shaped(None, frames):
        sample = int(v * full).to_bytes(width, "little", signed=True)
        data += sample * channels
    with wave.open(str(path), "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(width)
        w.setframerate(48000)
        w.writeframes(bytes(data))
    return path


def write_aiff(path, frames=64000):
    data = b"".join(struct.pack(">h", int(v * 32767)) for v in shaped(None, frames))
    rate = bytes.fromhex("400EBB80000000000000")           # 48000 as 80-bit extended
    comm = struct.pack(">hIh", 1, frames, 16) + rate
    ssnd = struct.pack(">II", 0, 0) + data
    body = (b"AIFF" + b"COMM" + struct.pack(">I", len(comm)) + comm
            + b"SSND" + struct.pack(">I", len(ssnd)) + ssnd)
    Path(path).write_bytes(b"FORM" + struct.pack(">I", len(body)) + body)
    return path


def info(path, rel):
    return SampleInfo(str(path), rel, "Test", str(Path(path).parent), **read_header(path))


class Overview(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())

    def check(self, peaks):
        self.assertEqual(len(peaks), BOXES)
        self.assertEqual(max(peaks), 1.0)
        self.assertTrue(all(p == 0 for p in peaks[:15]), "silent start")
        self.assertTrue(all(p > 0.9 for p in peaks[17:47]), "loud middle")
        self.assertTrue(all(0.05 < p < 0.2 for p in peaks[49:]), "quiet end")

    def test_wav_16_and_24_bit(self):
        self.check(overview(write_wav(self.d / "a.wav", 2)))
        self.check(overview(write_wav(self.d / "b.wav", 3, channels=1)))

    def test_aiff(self):
        self.check(overview(write_aiff(self.d / "c.aif")))


class Engine:
    def __init__(self):
        self.sample_events = queue.SimpleQueue()
        self.calls = []
        self.server = type("S", (), {"sample_rate": 48000.0})()
        self._nodes = iter(range(5000, 6000))

    def buffer_load(self, buf, path, channels=None):
        self.calls.append(("load", buf))

    def buffer_free(self, buf, close=False):
        self.calls.append(("free", buf))

    def sample_on(self, synthdef, buf, params):
        node = next(self._nodes)
        self.calls.append(("on", synthdef, buf, dict(params)))
        return node

    def sample_set(self, node, params):
        self.calls.append(("set", node, dict(params)))

    def sample_release(self, node, release=0.3):
        self.calls.append(("release", node))

    def buffer_write(self, buf, path, fmt, frames, start):
        self.calls.append(("write", buf, path, fmt, frames, start))


class TrimmerTests(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.sample = info(write_wav(self.d / "Loop.wav"), "Loop.wav")
        self.engine = Engine()
        self.bank = SampleBank(MemoryBudget(64))
        self.bank.attach(self.engine)
        self.logged, self.saved = [], []
        self.t = Trimmer(self.bank, self.d / "user", log=self.logged.append,
                         on_saved=lambda slot, path: self.saved.append((slot, path)))

    def ready(self):
        self.assertTrue(self.t.open(5, self.sample))
        buf = self.engine.calls[0][1]
        self.engine.sample_events.put(("done", "/b_allocRead", buf))
        for _ in range(200):
            self.bank.poll()
            self.t.tick()
            if self.t.peaks:
                break
            time.sleep(0.01)
        return buf

    def test_loops_the_region_and_moves_its_ends(self):
        self.ready()
        on = next(c for c in self.engine.calls if c[0] == "on")
        self.assertEqual(on[1], "biome_trim_loop2")
        self.assertEqual((on[3]["start"], on[3]["end"]), (0, 64000))
        self.assertEqual(len(self.t.peaks), BOXES)
        self.t.box(16)                                     # nearer the start
        self.assertEqual((self.t.start, self.t.point), (16 / BOXES, "start"))
        self.t.box(47)                                     # nearer the end
        self.assertEqual((self.t.end, self.t.point), (48 / BOXES, "end"))
        self.t.nudge(-1)
        self.assertAlmostEqual(self.t.end, 48 / BOXES - MIN_REGION)
        last = [c for c in self.engine.calls if c[0] == "set"][-1][2]
        self.assertEqual(last, {"start": 16000, "end": round((48 / BOXES - MIN_REGION) * 64000)})
        self.t.box(10, end=True)                           # before the start: never crossed
        self.assertGreater(self.t.end, self.t.start)
        self.t.box(3)                                      # left of the start: the start
        self.assertEqual(self.t.start, 3 / BOXES)

    def test_saves_a_new_file_and_keeps_the_original(self):
        buf = self.ready()
        self.t.save()
        self.assertIn("Nothing trimmed", self.logged[-1])
        self.t.set(0.25, 0.75)
        self.t.save()
        write = next(c for c in self.engine.calls if c[0] == "write")
        self.assertEqual(write[1:], (buf, str(self.d / "user/Trimmed/Loop trim.wav"), "int24",
                                     32000, 16000))
        self.t.box(0)
        self.assertEqual(self.t.start, 0.25, "nothing moves while saving")
        self.engine.sample_events.put(("done", "/b_write", buf))
        self.bank.poll()
        self.assertEqual(self.saved, [(5, self.d / "user/Trimmed/Loop trim.wav")])
        self.assertFalse(self.t.active)
        self.assertTrue((self.d / "Loop.wav").exists())
        self.assertIn(("release", 5000), self.engine.calls)

    def test_cancel_lets_the_sound_go(self):
        buf = self.ready()
        self.t.close()
        self.assertFalse(self.t.active)
        self.t._closing[0] = (self.t._closing[0][0], None, time.monotonic() - 5)
        self.t.tick()
        self.assertIn(("free", buf), self.engine.calls)

    def test_too_long_or_empty(self):
        long = SampleInfo("x", "x.wav", "T", "", frames=48000 * 400, channels=2,
                          sample_rate=48000.0, bits=16, encoding="pcm")
        self.assertFalse(self.t.open(1, long))
        self.assertIn("too long", self.logged[-1])
        self.assertFalse(self.t.open(1, None))


class LaunchpadTrimTests(unittest.TestCase):
    """Fixed Length on the Samples page turns the pads into the sound's timeline."""
    setUp = test_grain_mode.GrainModeTests.setUp

    def button(self, control):
        self.s.handle(ControlEvent(LPP, "press", control, 127, None, None))
        self.s.handle(ControlEvent(LPP, "release", control, 0, None, None))

    def pad(self, i):
        self.s.handle(ControlEvent(LPP, "press", "pad", 100, i % 8, i // 8))
        self.s.handle(ControlEvent(LPP, "release", "pad", 0, i % 8, i // 8))

    def test_fixed_length_opens_the_timeline(self):
        from biome.core.sample_grid import SampleGrid
        grid = SampleGrid(None)
        grid.assign(2, "a.wav")
        self.s.sample_grid = grid
        t = type("T", (), {})()
        t.active, t.slot, t.peaks, t.start, t.end, t.point = False, 2, (0.5,) * 64, 0.0, 1.0, "start"
        moves, saved = [], []
        t.box = lambda i, end=None: moves.append(("box", i, end))
        t.nudge = lambda n: moves.append(("nudge", n))
        t.toggle_point = lambda: moves.append("point")
        t.save = lambda: saved.append(True)
        t.close = lambda: setattr(t, "active", False)
        self.s.trimmer = t
        self.s.trim_open = lambda i: setattr(t, "active", True)
        self.button(CUSTOM)
        self.pad(3)
        self.button("left_6")                              # empty slot: nothing
        self.assertFalse(t.active)
        self.pad(2)
        self.button("left_6")
        self.assertTrue(t.active)
        self.assertEqual(self.m.sounding, 0, "Fixed Length is the grid's on this page")
        self.pad(40)
        self.button(RIGHT)
        self.button(UP)
        self.assertEqual(moves, [("box", 40, None), ("nudge", 1), "point"])
        driver = self.midi.driver(LPP)
        self.assertEqual(self.s.desired_leds(LPP)[driver.led_index("pad", 7, 7)][0], 127,
                         "the end box is red")
        self.button(OK)
        self.assertEqual(saved, [True])
        self.button(BACK)
        self.assertFalse(t.active, "Note cancels")
        self.assertEqual(self.s.nav.page, "samples")


from test_gui import HAVE_QT


@unittest.skipUnless(HAVE_QT, "PySide6 not installed")
class ScreenTrimTests(unittest.TestCase):
    def test_timeline_replaces_the_grid_and_markers_drag(self):
        from types import SimpleNamespace
        from PySide6.QtCore import QPointF, Qt
        from PySide6.QtGui import QMouseEvent
        from PySide6.QtWidgets import QApplication
        from biome.core.sample_grid import SlotView
        from biome.ui.samples import SamplesPage
        QApplication.instance() or QApplication([])
        sent = []
        page = SamplesPage(SimpleNamespace(command=lambda *a: sent.append(a)))
        page.resize(800, 480)
        page.show()
        grid = tuple(SlotView(i, "a.wav" if i == 2 else "", "a", (230, 80, 70), 4.0, False)
                     for i in range(64))
        snap = SimpleNamespace(trim=(), sample_grid=grid, nav_slot=2)
        page._show_trim(snap)
        self.assertTrue(page.trim_button.isVisible() and page.grid.isVisible())
        page.trim_button.clicked.emit()
        self.assertEqual(sent[-1], ("trim_open", 0))      # _slot set by show_snapshot
        snap.trim = (2, "a", (0.5,) * 64, 0.25, 0.75, "start", 4.0, False)
        page._show_trim(snap)
        self.assertTrue(page.trim.isVisible() and not page.grid.isVisible())
        self.assertIn("1.00 s to 3.00 s", page.trim_label.text())
        w = page.trim
        for kind, x in ((QMouseEvent.MouseButtonPress, w.width() * 0.75),
                        (QMouseEvent.MouseMove, w.width() * 0.5),
                        (QMouseEvent.MouseButtonRelease, w.width() * 0.5)):
            ev = QMouseEvent(kind, QPointF(x, 10), QPointF(x, 10), Qt.LeftButton,
                             Qt.LeftButton, Qt.NoModifier)
            {QMouseEvent.MouseButtonPress: w.mousePressEvent,
             QMouseEvent.MouseMove: w.mouseMoveEvent,
             QMouseEvent.MouseButtonRelease: w.mouseReleaseEvent}[kind](ev)
        name, a, b, point = sent[-1]
        self.assertEqual((name, a, point), ("trim_set", 0.25, "end"))
        self.assertAlmostEqual(b, 0.5, places=2)
        page.trim_save.clicked.emit()
        self.assertEqual(sent[-1], ("trim_save",))


@unittest.skipUnless(ENABLED, "set BIOME_SCSYNTH_TESTS=1 to run with a real audio server")
class RealServerTrim(unittest.TestCase):
    """Loops a region in a real scsynth and writes the trimmed file."""

    def test_loop_and_write(self):
        from biome.config import find_scsynth, load_config
        from biome.engine.engine import AudioEngine
        from biome.engine.server import ScsynthServer
        config = load_config()
        engine = AudioEngine(ScsynthServer(find_scsynth(config), config), config)
        engine.start()
        engine.set_master_db(-30)
        try:
            d = Path(tempfile.mkdtemp())
            sample = info(write_wav(d / "Loop.wav"), "Loop.wav")
            bank = SampleBank(MemoryBudget(64))
            bank.attach(engine)
            saved = []
            t = Trimmer(bank, d / "user", on_saved=lambda s, p: saved.append(p))
            self.assertTrue(t.open(0, sample))
            end = time.monotonic() + 5
            while t.node is None and time.monotonic() < end:
                bank.poll()
                t.tick()
                time.sleep(0.02)
            self.assertIsNotNone(t.node)
            t.set(0.25, 0.5)
            time.sleep(0.5)
            t.save()
            end = time.monotonic() + 5
            while not saved and time.monotonic() < end:
                bank.poll()
                t.tick()
                time.sleep(0.02)
            self.assertEqual(len(saved), 1)
            h = read_header(saved[0])
            self.assertEqual((h["frames"], h["channels"], h["bits"]), (16000, 2, 24))
            peaks = overview(saved[0], 4)
            self.assertTrue(all(p > 0.9 for p in peaks), "the loud part was kept")
        finally:
            engine.stop(fade_s=0.1)


if __name__ == "__main__":
    unittest.main()
