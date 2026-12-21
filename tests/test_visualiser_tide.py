"""The Living tide (V2): one field the five instruments act on; safe with odd data; sheds work."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from biome.config import load_config
from biome.core.control import ControlThread
from biome.hal.controllers import load_profiles
from biome.hal.midi import MidiManager
from biome.visualiser.launcher import VisualiserLauncher
from biome.visualiser.model import Model
from biome.visualiser.tide import ASPECT, MAX_THREADS, MIN_THREADS, Tide
from biome.web.server import VISUAL_KEYS, WebRemote
from test_gui import wait_for
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_session import FakeEngine


def nodes(hot=()):
    return [[o, o % 4, o // 4, 0, 0.9 if o in hot else 0.0, False] for o in range(16)]


def mix(hot=(), bodies=True):
    return {
        "orbital": {"bodies": [[0, 1, 6.0, 4.0, 0.5, False], [1, 2, 2.0, 3.0, 0.2, False]] if bodies else [],
                    "flashes": []},
        "resonance": {"nodes": nodes(hot)},
        "mycelium": {"field": [[0, 1, 2.0, 2.0, 0.5, 0.8, False, False]], "palette": [["a", [100, 200, 100]]] * 8,
                     "limit": 12},
        "sediment": {"wave": [[0.2 + 0.1 * c for c in range(8)] for _ in range(8)], "listening": True,
                     "erosion": 0.4, "marks": [[0, 2, 0.2, 0.4, -1, 0.7]]},
        "prism": {"prism": True, "bands": [[i, 0.1 * i, 0.5, False, False, 0, 0, 0, 0] for i in range(8)], "keep": False},
    }


def run(t, seconds, start=0.0, fps=30):
    now = start
    for _ in range(int(seconds * fps)):
        now += 1.0 / fps
        t.step(now)
    return now


class TideJobs(unittest.TestCase):
    def test_each_instrument_does_its_own_job(self):
        t = Tide()
        t.feed(0.0, mix(), 0.4)
        self.assertEqual(len(t.wells), 3)                       # the sun and two bodies bend the flow
        self.assertEqual(len(t.nodes), 1)                       # mycelium gathers
        self.assertEqual(len(t.ribbons), 8)                     # sediment's memory
        self.assertTrue(t.recording)
        self.assertEqual(t.playheads[0][0], 2)
        self.assertTrue(t.have_prism)
        self.assertAlmostEqual(t.band_levels[3], 0.3)

    def test_a_strike_is_one_wave_and_changes_the_standing_pattern(self):
        t = Tide()
        t.feed(0.0, mix(), 0.0)
        before = list(t.modes)
        t.feed(1.0, mix(hot={5}), 0.0)
        self.assertEqual(len(t.waves), 1)
        t.feed(1.2, mix(hot={5}), 0.0)                          # still ringing: no second wave
        self.assertEqual(len(t.waves), 1)
        self.assertNotEqual(t.modes, before)
        run(t, 1.0, start=1.2)
        self.assertGreater(len(t.dots), 0)                      # sand-like dots on the nodal lines
        run(t, 6.0, start=2.2)
        self.assertEqual(t.waves, [])

    def test_threads_stay_in_the_picture_and_move_gently(self):
        t = Tide()
        t.feed(0.0, mix(hot={3}), 0.5)
        run(t, 20)
        for th in t.threads:
            self.assertTrue(0 <= th.x <= ASPECT and 0 <= th.y <= 1)
            self.assertLessEqual((th.vx ** 2 + th.vy ** 2) ** 0.5, 0.0036)

    def test_wells_swirl_the_flow(self):
        t = Tide()
        t.feed(0.0, {"orbital": {"bodies": [[0, 0, 6.0, 4.0, 0.5, False]]}}, 0.0)
        for th in t.threads:
            th.x, th.y, th.vx, th.vy = 1.5, 0.5, 0.0, 0.0
        t.step(0.033)
        # a thread west of the well at (x, 0.5) is pushed up or down (round it), not just towards it
        moved = [abs(th.vy) for th in t.threads[:20]]
        self.assertGreater(max(moved), 0.00005)

    def test_prism_colours_and_freeze(self):
        t = Tide()
        t.feed(0.0, mix(), 0.0)
        a = t.palette(0.2)
        run(t, 30)
        self.assertNotEqual(t.palette(0.2), a)                  # the hue drifts slowly
        v = mix()
        v["prism"]["keep"] = True
        t.feed(30.0, v, 0.0)
        frozen = t.hue_phase
        run(t, 10, start=30.0)
        self.assertEqual(t.hue_phase, frozen)                   # Freeze holds the colours

    def test_junk_is_safe(self):
        t = Tide()
        t.feed(0.0, {"orbital": {"bodies": "no"}, "resonance": {"nodes": [[1]]}, "mycelium": {"field": [["x"]]},
                     "sediment": {"wave": [["a"]], "marks": [[1]]}, "prism": {"bands": [[9, 1]]}}, 0.2)
        t.feed(0.1, {"orbital": 5, "sediment": None}, 0.2)
        run(t, 1)

    def test_it_sheds_threads_then_frames_when_slow_and_wins_back(self):
        t = Tide()
        t.t = 0.0
        for _ in range(200):
            t.timed(40.0)
        self.assertEqual(t.count, MIN_THREADS)
        self.assertEqual(t.fps_scale, 0.5)
        for i in range(2000):
            t.t = i * 0.1
            t.timed(5.0)
        self.assertEqual(t.fps_scale, 1.0)
        self.assertGreater(t.count, MIN_THREADS)
        self.assertLessEqual(t.count, MAX_THREADS)


class TheModelLooks(unittest.TestCase):
    def state(self, look):
        return {"instrument_id": "orbital", "visual": mix()["orbital"], "dsp": [10, 10], "levels": [0, 0, 0.3, 0.3],
                "instruments": [], "mix": [], "mix_visual": mix(), "visuals_look": look}

    def test_look_follows_biome_and_the_local_key(self):
        m = Model()
        m.feed(0.0, self.state("tide"))
        self.assertEqual(m.active_look, "tide")
        m.feed(0.1, self.state("characters"))
        self.assertEqual(m.active_look, "characters")
        m.local_look = "tide"
        self.assertEqual(m.active_look, "tide")
        m2 = Model()
        s = self.state("tide")
        del s["visuals_look"]
        m2.feed(0.0, s)
        self.assertEqual(m2.active_look, "characters")          # an older BIOME: today's look

    def test_a_tide_frame_paints_and_is_quick_enough(self):
        import time
        from PySide6.QtGui import QImage
        from biome.visualiser.render import paint
        m = Model()
        m.feed(0.0, self.state("tide"))
        img = QImage(960, 540, QImage.Format.Format_RGB32)
        t0 = time.perf_counter()
        for i in range(60):
            m.step(i / 30)
            paint(img, m, i / 30)
        per_frame = (time.perf_counter() - t0) * 1000 / 60
        self.assertLess(per_frame, 80.0)                        # very loose: only catches a runaway cost
        self.assertGreater(max(img.pixelColor(x, 270).red() + img.pixelColor(x, 270).green() for x in range(0, 960, 6)), 20)

    def test_characters_still_paint(self):
        from PySide6.QtGui import QImage
        from biome.visualiser.render import paint
        m = Model()
        m.feed(0.0, self.state("characters"))
        for i in range(30):
            m.step(i / 30)
        paint(QImage(480, 270, QImage.Format.Format_RGB32), m, 1.0)


class BiomeSide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = ControlThread(load_config(use_user_settings=False), engine=FakeEngine(),
                              midi=MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                                               profiles=load_profiles()))
        cls.c.start()
        cls.c.command("select_instrument", "mycelium")
        assert wait_for(lambda: cls.c.snapshot().instrument_id == "mycelium" and not cls.c.snapshot().switching, 4)

    @classmethod
    def tearDownClass(cls):
        cls.c.stop()

    def test_every_playing_instrument_is_summarised_read_only(self):
        self.assertTrue(wait_for(lambda: "mycelium" in self.c.snapshot().mix_visual, 3))
        mv = self.c.snapshot().mix_visual
        self.assertIn("field", mv["mycelium"])

    def test_the_page_state_carries_it_and_the_look(self):
        saved = []
        launcher = VisualiserLauncher(look="tide", save=saved.append, log=lambda t: None)
        r = WebRemote(self.c, port=0, code="246810", log=lambda t: None, visuals=launcher)
        s = r.state()
        self.assertIn("mycelium", s["mix_visual"])
        self.assertEqual(s["visuals_look"], "tide")
        self.assertTrue(r.command("visuals_look", ["characters"]))
        self.assertEqual(r.state()["visuals_look"], "characters")
        self.assertEqual(saved, ["characters"])
        self.assertFalse(r.command("visuals_look", ["rain"]))
        self.assertFalse(r.command("visuals_look", []))
        bare = WebRemote(self.c, port=0, code="246810", log=lambda t: None)
        self.assertFalse(bare.command("visuals_look", ["tide"]))

    def test_sediment_keys_are_published_for_the_picture(self):
        for k in ("wave", "erosion", "marks", "listening", "strata"):
            self.assertIn(k, VISUAL_KEYS)


class LookButton(unittest.TestCase):
    def test_system_page_look_button(self):
        from PySide6.QtWidgets import QApplication
        from biome.ui.system import SystemPage
        QApplication.instance() or QApplication([])
        saved = []
        launcher = VisualiserLauncher(look="tide", save=saved.append, log=lambda t: None)
        c = type("C", (), {"command": lambda *a: None,
                           "snapshot": lambda self: type("S", (), {"params": ()})()})()
        page = SystemPage(c, visuals=launcher)
        self.assertEqual(page.look_button.text, "Visuals look: Tide")
        page._look_tapped()
        self.assertEqual(page.look_button.text, "Visuals look: Characters")
        self.assertEqual(saved, ["characters"])
        self.assertTrue(SystemPage(c).look_button.isHidden())


if __name__ == "__main__":
    unittest.main()
