"""0.10.1a4: the flight recorder groups errors, notes DSP peaks over 100% and writes a report."""

import tempfile
import unittest
from pathlib import Path

from biome.core.diagnostics import Diagnostics, MAX_GROUPS


def boom(pid):
    raise KeyError(pid)


def caught(pid="resonance.coupling"):
    try:
        boom(pid)
    except KeyError as exc:
        return exc


class DiagnosticsTests(unittest.TestCase):
    def test_the_same_error_is_one_group_with_a_count(self):
        d = Diagnostics()
        d.note("Scene 5 recalled")
        self.assertTrue(d.error(caught(), "playing PRISM (front); DSP 40% avg"))
        self.assertFalse(d.error(caught(), "later"))
        self.assertTrue(d.error(caught("other"), "x"))
        self.assertEqual(d.error_total, 3)
        self.assertEqual(len(d.groups), 2)
        first = next(iter(d.groups.values()))
        self.assertEqual(first["count"], 2)
        self.assertIn("Scene 5 recalled", " ".join(first["before"]))
        self.assertEqual(first["context"], "playing PRISM (front); DSP 40% avg", "context of the first time")
        self.assertIn("test_diagnostics.py", first["where"] + first["trace"])

    def test_peaks_over_100_are_noted_with_what_was_playing_and_not_too_often(self):
        d = Diagnostics()
        self.assertFalse(d.peak(60, 99, 0.0, "a"))
        self.assertTrue(d.peak(70, 128, 1.0, "PRISM and RESONANCE"))
        self.assertFalse(d.peak(70, 130, 2.0, "again at once"), "one note every few seconds")
        self.assertTrue(d.peak(70, 111, 30.0, "later"))
        self.assertEqual((d.peak_count, round(d.worst_peak)), (2, 130))
        self.assertIn("DSP over 100%: 2 times, worst 130%", d.summary_lines()[-1])

    def test_it_stays_bounded(self):
        d = Diagnostics()
        for i in range(MAX_GROUPS + 20):
            d.error(caught(f"id{i}"), "")
        self.assertLessEqual(len(d.groups), MAX_GROUPS)

    def test_the_report_file_is_written_when_something_changed(self):
        path = Path(tempfile.mkdtemp()) / "sub" / "diagnostics.txt"
        d = Diagnostics(path, "0.10.1a4")
        d.write(0.0)
        self.assertFalse(path.exists(), "nothing to say yet")
        d.error(caught(), "playing X")
        d.peak(50, 120, 0.0, "playing X")
        d.write(10.0)
        text = path.read_text()
        self.assertIn("KeyError", text)
        self.assertIn("resonance.coupling", text)
        self.assertIn("DSP peaks over the limit", text)
        self.assertIn("playing X", text)

    def test_a_clean_run_still_refreshes_and_says_what_it_saw(self):
        """0.10.1a10 (Roy: the report said 0 and 0 and he could not tell a clean run from a stale file)."""
        tmp = Path(tempfile.mkdtemp()) / "diagnostics.txt"
        d = Diagnostics(tmp, "0.10.1a10")
        d.write(0.0, force=True)
        d.reading(12.0, 30.0)
        d.reading(41.0, 88.0)
        d.recall()
        d.write(5.0)                                   # nothing wrong and too soon: not rewritten
        self.assertNotIn("Scene recalls: 1", tmp.read_text())
        d.write(31.0)                                  # 30 s on: rewritten with the summary
        text = tmp.read_text()
        self.assertIn("Scene recalls: 1", text)
        self.assertIn("2 DSP readings", text)
        self.assertIn("highest average 41%, highest peak 88%", text)

    def test_the_report_looks_back_over_recent_minutes(self):
        import time
        d = Diagnostics()
        d.began = time.monotonic() - 40 * 60                 # running for 40 minutes
        base = time.monotonic()
        for minutes_ago, avg, peak in ((35, 70, 99), (20, 50, 95), (12, 30, 40), (8, 40, 60), (2, 25, 35), (1, 20, 30)):
            d._window.append((base - minutes_ago * 60, avg, peak))
        d._recall_times.extend([base - 20 * 60, base - 8 * 60, base - 60])
        lines = d.window_lines(base)
        five = next(l for l in lines if l.startswith("Last 5 min"))
        fifteen = next(l for l in lines if l.startswith("Last 15 min"))
        thirty = next(l for l in lines if l.startswith("Last 30 min"))
        self.assertIn("highest average 25%", five)
        self.assertIn("scene recalls 1", five)
        self.assertIn("highest average 40%", fifteen)       # 12, 8, 2 and 1 minutes ago
        self.assertIn("highest peak 60%", fifteen)
        self.assertIn("scene recalls 2", fifteen)
        self.assertIn("highest average 50%", thirty)
        self.assertIn("scene recalls 3", thirty)
        self.assertIn("Last 15 min", d.report())
        fresh = Diagnostics()
        self.assertEqual(len(fresh.window_lines()), 1)       # only the 5 minute line on a new run
        self.assertIn("no DSP readings", fresh.window_lines()[0])

    def test_an_unwritable_report_never_raises(self):
        d = Diagnostics(Path("/proc/nonexistent/x/diagnostics.txt"))
        d.error(caught(), "")
        d.write(0.0, force=True)
        self.assertTrue(d.write_problem)


class ControlIntegrationTests(unittest.TestCase):
    def test_an_internal_error_reaches_the_snapshot_the_log_and_the_file(self):
        import os
        import time
        from unittest import mock
        from biome.config import load_config
        from biome.core.control import ControlThread
        from biome.hal.controllers import load_profiles
        from biome.hal.midi import MidiManager
        from test_bed import LaneFake
        from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
        tmp = Path(tempfile.mkdtemp())
        with mock.patch.dict(os.environ, {"BIOME_SETTINGS": str(tmp / "s.json"),
                                          "BIOME_SAMPLES": str(tmp / "samples")}):
            config = load_config()
            config["presets"]["user_dir"] = str(tmp / "presets")
            logged = []
            control = ControlThread(config, engine=LaneFake(), log=logged.append,
                                    midi=MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                                                     profiles=load_profiles()))
            control.start()
            try:
                end = time.time() + 3
                while time.time() < end and control.snapshot().audio != "running":
                    time.sleep(0.02)
                self.assertTrue((tmp / "diagnostics.txt").exists(), "the report exists from the start")
                control._internal_error(caught())
                control._internal_error(caught())
                end = time.time() + 3
                while time.time() < end and not control.snapshot().diag_lines:
                    time.sleep(0.02)
                snap = control.snapshot()
                self.assertTrue(any("2 x KeyError" in line for line in snap.diag_lines), snap.diag_lines)
                self.assertTrue(any("Diagnostics: a new kind" in line for line in logged))
                self.assertTrue(snap.diag_path.endswith("diagnostics.txt"))
            finally:
                control.stop()
            self.assertIn("KeyError", (tmp / "diagnostics.txt").read_text())


if __name__ == "__main__":
    unittest.main()
