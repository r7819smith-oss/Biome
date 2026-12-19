"""The Controls page in tabs (Roy, 2026-12-04: "group and use a more economical
presentation"). MYCELIUM groups its controls; the window shows one group at a time.
The test voice keeps its single page."""

import os
import time
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from biome.config import load_config
from biome.core.control import ControlThread
from biome.core.parameters import build_parameters
from biome.hal.controllers import load_profiles
from biome.hal.midi import MidiManager
from biome.instruments.ecosystem import SPECIES
from biome.instruments.mycelium import Mycelium
from biome.ui.system import INPUT_IDS
from test_gui import HAVE_QT, wait_for
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
import test_mycelium
from test_session import FakeEngine

GRAIN = ("density", "size", "spray", "position", "scatter")


class GroupTests(unittest.TestCase):
    setUp = test_mycelium.MyceliumTests.setUp

    def test_every_control_has_one_tab_and_grain_controls_follow_the_switch(self):
        groups = self.m.control_groups()
        labels = [g[0] for g in groups]
        self.assertEqual(labels, ["Field", "Moves", "Sound", "Layers", "Strips", "Drone", "Mist", "Pluck",
                                  "Pulse", "Bloom", "Spore", "Wanderer", "Resonator"])
        shown = [pid for g in groups for pid in g[2]]
        self.assertEqual(len(shown), len(set(shown)), "no control on two tabs")
        hidden = {f"mycelium.{g}_{s}" for s in SPECIES if s != "spore" for g in GRAIN}
        hidden -= {"mycelium.scatter_wanderer"}     # 0.4.2: Wanderer's own Pitch scatter
        everything = set(self.s.params.ids()) - set(INPUT_IDS)
        self.assertEqual(set(shown), everything - hidden)
        for label, rgb, pids in groups:
            self.assertLessEqual(len(pids), 10, f"{label}: fits five rows of two")
        self.s.set_from_screen("mycelium.grains_mist", 1)
        mist = dict((g[0], g[2]) for g in self.m.control_groups())["Mist"]
        self.assertTrue(all(f"mycelium.{g}_mist" in mist for g in GRAIN))


@unittest.skipUnless(HAVE_QT, "PySide6 not installed")
class TabScreenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def pump(self, w, seconds=0.3):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self.app.processEvents()
            w.refresh()
            time.sleep(0.01)

    def test_one_tab_at_a_time(self):
        from biome.ui.window import MainWindow
        c = ControlThread(load_config(), engine=FakeEngine(),
                          midi=MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                                           profiles=load_profiles()))
        c.start()
        w = MainWindow(c)
        w.resize(800, 480)
        w.show()
        try:
            c.command("select_instrument", "mycelium")
            self.assertTrue(wait_for(lambda: c.snapshot().instrument_id == "mycelium"
                                     and not c.snapshot().switching, 4))
            self.pump(w)
            w.toggle_controls()
            self.pump(w)
            visible = lambda: {pid for pid, s in w.sliders.items() if s.isVisible()}
            self.assertEqual(w.current_tab, "Field")
            self.assertEqual(visible(), set(Mycelium.FIELD_CONTROLS))
            self.assertTrue(w.tab_buttons["Field"].checked)
            w.show_tab("Mist")
            self.pump(w)
            self.assertIn("mycelium.level_mist", visible())
            self.assertNotIn("mycelium.density_mist", visible())
            c.command("set", "mycelium.grains_mist", 1)
            self.pump(w, 0.5)
            self.assertEqual(w.current_tab, "Mist", "the tab stays")
            self.assertIn("mycelium.density_mist", visible())
            c.command("select_instrument", "test_voice")
            self.assertTrue(wait_for(lambda: c.snapshot().instrument_id == "test_voice"
                                     and not c.snapshot().switching, 4))
            self.pump(w)
            self.assertEqual(w.tab_buttons, {})
            self.assertIn("voice.cutoff", visible())
        finally:
            w.close()
            c.stop()


if __name__ == "__main__":
    unittest.main()
