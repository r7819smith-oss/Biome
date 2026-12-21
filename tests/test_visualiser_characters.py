"""Per-instrument characters of the visualiser (V1): gentle, bounded, safe with bad data."""

import math
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from biome.visualiser.characters import Mycelium, Orbital, Resonance
from biome.visualiser.model import Model


def run(char, seconds, visual=None, start=0.0, fps=30):
    out = []
    t = start
    for _ in range(int(seconds * fps)):
        t += 1.0 / fps
        out = char.step(t)
    return out, t


def field(n, energy=0.6):
    return [[i, i % 8, 1 + i % 6, 1 + i // 6, energy, 0.8, False, False] for i in range(n)]


PALETTE = [["a", [120, 200, 70]]] * 8


class MyceliumLook(unittest.TestCase):
    def test_spores_bud_from_nearest_and_fade_back(self):
        c = Mycelium()
        c.feed(0.0, {"field": field(1), "palette": PALETTE, "limit": 12})
        run(c, 4)
        c.feed(4.0, {"field": field(2), "palette": PALETTE, "limit": 12})
        born = c.spores[1]
        self.assertAlmostEqual(born["x"], c.spores[0]["x"], places=2)     # starts at its parent
        self.assertEqual(born["size"], 0.0)
        out, t = run(c, 8, start=4.0)
        self.assertGreater(c.spores[1]["size"], 0.01)
        self.assertAlmostEqual(c.spores[1]["x"], c.spores[1]["tx"], delta=0.02)
        c.feed(t, {"field": field(1), "palette": PALETTE, "limit": 12})
        run(c, 8, start=t)
        self.assertNotIn(1, c.spores)

    def test_threads_and_bounds(self):
        c = Mycelium()
        c.feed(0.0, {"field": field(12), "palette": PALETTE, "limit": 12,
                     "relations": [[1, 1, 2, 2, 0, 1]] * 100})
        out, _ = run(c, 3)
        self.assertLess(len(out), 200)
        self.assertTrue(any(p[0] == "line" for p in out))


class OrbitalLook(unittest.TestCase):
    def test_bodies_follow_orbits_smoothly(self):
        c = Orbital()
        c.feed(0.0, {"bodies": [[0, 1, 6.0, 4.0, 0.5, False]], "trails": [[1, [[5.9, 3.9, 0.1], [5.8, 3.7, 0.5]]]]})
        run(c, 3)
        c.feed(3.0, {"bodies": [[0, 1, 4.0, 6.0, 0.5, False]], "trails": []})
        c.step(3.033)
        b = c.bodies[0]
        self.assertLess(abs(b["x"] - 0.75), 0.05)          # one frame later it has barely moved
        run(c, 4, start=3.033)
        self.assertAlmostEqual(c.bodies[0]["x"], 0.5, delta=0.03)

    def test_collision_ripple_and_sun(self):
        c = Orbital()
        c.feed(0.0, {"flashes": [[2.0, 2.0, 0.5]]})
        out, _ = run(c, 2)
        kinds = [p[0] for p in out]
        self.assertIn("ring", kinds)
        self.assertGreaterEqual(kinds.count("glow"), 2)        # the sun


class ResonanceLook(unittest.TestCase):
    def nodes(self, hot=()):
        return [[o, o % 4, o // 4, 0, 0.9 if o in hot else 0.0, False] for o in range(16)]

    def test_a_strike_gives_one_slow_ring_and_damp_shortens_it(self):
        c = Resonance()
        c.feed(0.0, {"nodes": self.nodes(), "colours": []})
        run(c, 1)
        c.feed(1.0, {"nodes": self.nodes({5})})
        run(c, 1, start=1.0)
        self.assertEqual(len(c.rings), 1)
        c.feed(2.0, {"nodes": self.nodes({5})})              # still ringing: no second ring
        self.assertEqual(len(c.rings), 1)
        _o, t = run(c, 3.0, start=2.0)
        self.assertEqual(len(c.rings), 1)                    # a ring lasts about five seconds
        run(c, 3.0, start=t)
        self.assertEqual(len(c.rings), 0)
        d = Resonance()
        d.feed(0.0, {"nodes": self.nodes(), "damp": True})
        d.feed(0.1, {"nodes": self.nodes({3}), "damp": True})
        d.step(0.1)
        run(d, 2.5, start=0.1)
        self.assertEqual(len(d.rings), 0)                    # damped: gone within about two seconds

    def test_points_light_quickly_and_fade_slowly(self):
        c = Resonance()
        c.feed(0.0, {"nodes": self.nodes({0})})
        run(c, 0.5)
        lit = c.nodes[0]["shown"]
        c.feed(0.5, {"nodes": self.nodes()})
        run(c, 0.5, start=0.5)
        self.assertGreater(lit, 0.8)
        self.assertGreater(c.nodes[0]["shown"], 0.2 * lit)   # still glowing half a second later


class WholeModel(unittest.TestCase):
    def state(self, front, visual):
        return {"instrument_id": front, "visual": visual, "dsp": [10, 10], "levels": [0, 0, 0.3, 0.3],
                "instruments": [["mycelium", "M", [1, 2, 3]], ["orbital", "O", [4, 5, 6]]],
                "mix": [["mycelium", "M", "front", -6, False, False], ["orbital", "O", "background", -9, False, False]]}

    def test_front_changes_cross_fade_and_dim_the_plain_orb(self):
        m = Model()
        m.feed(0.0, self.state("mycelium", {"field": field(3), "palette": PALETTE}))
        t = 0.0
        for _ in range(150):
            t += 0.033
            m.step(t)
        self.assertGreater(m.chars["mycelium"].presence, 0.95)
        self.assertLess(m.orbs["mycelium"].dim, 0.3)
        self.assertTrue(m.prims)
        m.feed(t, self.state("orbital", {"bodies": [[0, 0, 5, 5, 0.2, False]]}))
        for _ in range(150):
            t += 0.033
            m.step(t)
        self.assertNotIn("mycelium", m.chars)
        self.assertGreater(m.orbs["mycelium"].dim, 0.9)

    def test_other_instruments_and_junk_are_safe(self):
        m = Model()
        m.feed(0.0, self.state("prism", {"bands": [1]}))
        m.step(0.1)
        self.assertEqual(m.prims, [])
        m.feed(0.2, self.state("mycelium", {"field": [["x"], None, [1, "a"]], "palette": 5, "relations": [1]}))
        m.feed(0.3, self.state("orbital", {"bodies": "no", "trails": [3], "flashes": [[1]]}))
        m.feed(0.4, self.state("resonance", {"nodes": [[1]], "pulses": [["a"]]}))
        for i in range(10):
            m.step(0.5 + i * 0.033)

    def test_zoom_and_turn_are_slow(self):
        m = Model()
        m.feed(0.0, self.state("resonance", {"nodes": [[o, 0, 0, 0, 0.5, False] for o in range(16)]}))
        for i in range(120):
            m.step(i * 0.033)
        a = list(m.prims)
        m.step(120 * 0.033 + 0.033)
        b = m.prims
        moved = max(abs(x[1] - y[1]) + abs(x[2] - y[2]) for x, y in zip(a, b) if x[0] == "glow" and y[0] == "glow")
        self.assertLess(moved, 0.01)


class Painting(unittest.TestCase):
    def test_a_frame_paints_without_a_window(self):
        from PySide6.QtGui import QImage
        from biome.visualiser.render import paint
        m = Model()
        m.feed(0.0, WholeModel().state("orbital", {"bodies": [[0, 0, 5, 5, 0.2, False]], "flashes": [[3, 3, 0.2]],
                                                  "trails": [[0, [[4.0, 4.0, 0.1], [4.5, 4.2, 0.4]]]]}))
        for i in range(60):
            m.step(i * 0.033)
        img = QImage(480, 270, QImage.Format.Format_RGB32)
        paint(img, m, 2.0)
        self.assertGreater(max(img.pixelColor(x, 135).red() for x in range(0, 480, 4)), 30)


if __name__ == "__main__":
    unittest.main()
