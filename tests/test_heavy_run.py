"""scripts/heavy_run.py drives a running BIOME through its web commands (checked here with a stand-in)."""
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SPEC = importlib.util.spec_from_file_location("heavy_run", Path(__file__).resolve().parent.parent / "scripts" / "heavy_run.py")
heavy = importlib.util.module_from_spec(SPEC)
sys.modules["heavy_run"] = heavy
SPEC.loader.exec_module(heavy)


class FakeRemote:
    def __init__(self):
        self.sent = []
        self.front_prism = False

    def state(self):
        ops = [{"id": f"prism.op_{b}", "pos": 0.0} for b in range(1, 9)] if self.front_prism else []
        return {"visuals": "on", "version": "x", "dsp": [20, 40], "scenes": [["A", "mycelium", "", True], ["", "", "", False]],
                "mix": [["mycelium", "MYCELIUM", "front", 0, False, False]],
                "instruments": [["mycelium", "MYCELIUM", [1, 1, 1]], ["prism", "PRISM", [1, 1, 1]]],
                "params": ops + [{"id": "fx.reverb", "pos": 0.2}, {"id": "fx.delay_feedback", "pos": 0.4}]}

    def command(self, name, *args):
        self.sent.append((name, *args))
        if name == "mix" and args[:2] == ("prism", "front"):
            self.front_prism = True
        return True


class HeavyRun(unittest.TestCase):
    def test_one_short_look(self):
        rem, saved = FakeRemote(), {}
        clock = {"t": 0.0}

        def fake_sleep(s):
            clock["t"] += s

        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(heavy, "REPORT", Path(d) / "r.txt"), \
                mock.patch.object(heavy, "DIAGNOSTICS", Path(d) / "diag.txt"), \
                mock.patch.object(heavy.time, "sleep", fake_sleep), \
                mock.patch.object(heavy.time, "monotonic", lambda: clock["t"]):
            ok = heavy.run_look(rem, "light", 0.5, 90.0, saved)
        self.assertTrue(ok)
        names = [c[0] for c in rem.sent]
        self.assertIn("visuals_look", names)
        self.assertIn("scene_recall", names)
        self.assertIn(("toggle_player", "prism"), rem.sent)
        self.assertIn(("mix", "prism", "front"), rem.sent)
        self.assertIn(("set", "prism.op_8", 1.0), rem.sent)       # Freeze on every band
        self.assertEqual(saved["fx.reverb"], 0.2)
        self.assertEqual(saved["prism.op_1"], 0.0)
        for name, *args in rem.sent:
            self.assertIn(name, ("visuals_look", "visuals_start", "scene_recall", "toggle_player", "mix", "set"))


if __name__ == "__main__":
    unittest.main()
