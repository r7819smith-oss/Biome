"""The optional visualiser (0.10.41a1): read-only feed, guard rules, gentle model, and
that it stays out of BIOME's commands."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from biome.config import load_config
from biome.core.control import ControlThread
from biome.hal.controllers import load_profiles
from biome.hal.midi import MidiManager
from biome.visualiser.feed import Feed
from biome.visualiser.guard import Guard
from biome.visualiser.model import Model, db_to_size
from biome.web.server import WebRemote
from test_gui import wait_for
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_session import FakeEngine


def state(dsp=10.0, scene=None, busy=False, mix=None, levels=(0, 0, 0.5, 0.4)):
    return {"dsp": [dsp, dsp], "scene_now": scene, "scene_busy": busy,
            "instruments": [["mycelium", "MYCELIUM", [200, 150, 90]]],
            "mix": mix if mix is not None else [["mycelium", "MYCELIUM", "front", -6.0, False, False]],
            "levels": list(levels)}


class GuardRules(unittest.TestCase):
    def test_quiet_feed_is_fine(self):
        g = Guard()
        for t in range(0, 30):
            g.update(float(t), state(30))
            g.tick(float(t))
        self.assertEqual(g.reason, "")

    def test_high_dsp_for_five_seconds_stops_it(self):
        g = Guard()
        for t in range(0, 4):
            g.update(float(t), state(70))
            g.tick(float(t))
        self.assertEqual(g.reason, "")
        g.update(5.0, state(70))
        g.tick(5.0)
        self.assertIn("DSP", g.reason)

    def test_a_short_spike_is_forgiven(self):
        g = Guard()
        g.update(0.0, state(70)); g.tick(0.0)
        g.update(3.0, state(40)); g.tick(3.0)
        g.update(7.0, state(70)); g.tick(7.0)
        self.assertEqual(g.reason, "")

    def test_lost_feed_waits_and_reconnects(self):
        g = Guard()
        g.update(0.0, state()); g.tick(0.0)
        g.update(2.0, None); g.tick(2.0)
        self.assertFalse(g.waiting)
        g.update(6.0, None); g.tick(6.0)
        self.assertEqual(g.reason, "")                 # no longer quits after 5 s
        self.assertTrue(g.waiting)                     # it waits, dims and says so
        g.update(60.0, None); g.tick(60.0)
        self.assertEqual(g.reason, "")
        g.update(61.0, state()); g.tick(61.0)          # BIOME is back
        self.assertFalse(g.waiting)

    def test_gives_up_after_a_long_absence(self):
        g = Guard()
        g.update(0.0, state()); g.tick(0.0)
        g.tick(700.0)
        self.assertIn("did not come back", g.reason)

    def test_old_high_load_does_not_stop_it_while_waiting(self):
        g = Guard()
        g.update(0.0, state(dsp=90)); g.tick(0.0)
        g.tick(3.0)
        g.tick(30.0)
        self.assertEqual(g.reason, "")

    def test_never_heard_from_stops_after_the_limit(self):
        g = Guard()
        g.tick(0.0)
        g.tick(5.5)
        self.assertIn("stopped answering", g.reason)

    def test_scene_change_makes_it_calm(self):
        g = Guard()
        g.update(0.0, state(scene=1)); self.assertFalse(g.calm(0.1))
        g.update(1.0, state(scene=2)); self.assertTrue(g.calm(1.5))
        self.assertFalse(g.calm(3.5))
        g.update(4.0, state(busy=True, scene=2)); self.assertTrue(g.calm(5.0))


class GentleModel(unittest.TestCase):
    def test_orbs_follow_the_mixer_and_settle_slowly(self):
        m = Model()
        m.feed(0.0, state())
        m.step(0.0)
        first = m.orbs["mycelium"].size
        for i in range(1, 300):
            m.step(i * 0.033)
        self.assertLess(first, m.orbs["mycelium"].size)
        self.assertAlmostEqual(m.orbs["mycelium"].size, db_to_size(-6.0), places=2)
        self.assertGreater(m.orbs["mycelium"].alpha, 0.99)

    def test_muted_fades_and_removed_goes(self):
        m = Model()
        m.feed(0.0, state())
        for i in range(200):
            m.step(i * 0.033)
        m.feed(7.0, state(mix=[["mycelium", "MYCELIUM", "front", -6.0, True, False]]))
        for i in range(300):
            m.step(7.0 + i * 0.033)
        self.assertLess(m.orbs["mycelium"].alpha, 0.02)
        m.feed(20.0, state(mix=[]))
        for i in range(600):
            m.step(20.0 + i * 0.033)
        self.assertNotIn("mycelium", m.orbs)

    def test_motion_is_slow(self):
        m = Model()
        m.feed(0.0, state())
        m.step(100.0)
        x0, y0 = m.orbs["mycelium"].x, m.orbs["mycelium"].y
        m.step(100.033)
        self.assertLess(abs(m.orbs["mycelium"].x - x0) + abs(m.orbs["mycelium"].y - y0), 0.002)

    def test_scene_change_adds_one_ring_that_ends(self):
        m = Model()
        m.feed(0.0, state(scene=1))
        m.feed(1.0, state(scene=2))
        m.step(1.0)
        self.assertEqual(len(m.rings), 1)
        m.step(20.0)
        self.assertEqual(m.rings, [])

    def test_bad_rows_do_not_crash_it(self):
        m = Model()
        m.feed(0.0, state(mix=[["x"], ["a", "A", "front", "loud", False, False]], levels=("a",)))
        m.step(0.0)


class CodeLookup(unittest.TestCase):
    def test_reads_the_local_settings_file_only_for_this_computer(self):
        import json
        import tempfile
        from biome.visualiser.app import local_code
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "settings.json")
            with open(path, "w") as f:
                json.dump({"web": {"code": "135790"}}, f)
            old = os.environ.get("BIOME_SETTINGS")
            os.environ["BIOME_SETTINGS"] = path
            try:
                self.assertEqual(local_code("127.0.0.1"), "135790")
                self.assertEqual(local_code("192.168.1.5"), "")
                os.environ["BIOME_SETTINGS"] = os.path.join(d, "missing.json")
                self.assertEqual(local_code("127.0.0.1"), "")
            finally:
                if old is None:
                    del os.environ["BIOME_SETTINGS"]
                else:
                    os.environ["BIOME_SETTINGS"] = old


class FeedAgainstRealPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = ControlThread(load_config(use_user_settings=False), engine=FakeEngine(),
                              midi=MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                                               profiles=load_profiles()))
        cls.c.start()
        cls.c.command("select_instrument", "mycelium")
        assert wait_for(lambda: cls.c.snapshot().instrument_id == "mycelium"
                        and not cls.c.snapshot().switching, 4)
        cls.r = WebRemote(cls.c, port=0, host="127.0.0.1", code="246810", log=lambda t: None)
        assert cls.r.start()

    @classmethod
    def tearDownClass(cls):
        cls.r.stop()
        cls.c.stop()

    def test_signs_in_and_reads_state(self):
        f = Feed("246810", port=self.r.port)
        self.assertTrue(f.login())
        s = f.poll()
        self.assertIsInstance(s, dict)
        self.assertIn("mix", s)
        m = Model()
        m.feed(0.0, s)
        m.step(0.0)

    def test_wrong_code_is_reported_and_not_retried(self):
        f = Feed("000000", port=self.r.port)
        self.assertFalse(f.login())
        self.assertIn("access code", f.problem)

    def test_nobody_home_is_just_false(self):
        f = Feed("246810", port=1)
        self.assertFalse(f.login())
        self.assertEqual(f.problem, "")

    def test_feed_only_uses_get_state_and_login(self):
        import inspect
        from biome.visualiser import feed
        src = inspect.getsource(feed)
        self.assertNotIn('"/command"', src)
        self.assertEqual(sorted(set(__import__("re").findall(r'_request\("(\w+)", "([^"]+)"', src))),
                         [("GET", "/state"), ("POST", "/login")])


if __name__ == "__main__":
    unittest.main()
