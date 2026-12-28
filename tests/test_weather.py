"""0.12.0a1 (Stage D): Weather, slow excursions on top of the climate."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from biome.core.parameters import CLIMATE_IDS
from biome.core.scenes import Scene, capture
from biome.core.weather import HOLD_S, RECEDE_S, SWELL_S, VECTORS, WEATHER_GAIN, Weather
import test_grain_mode
from test_climate_page import ClimatePageTests as _Page


class Parts(unittest.TestCase):
    def run_for(self, w, seconds, req, intensity=1.0, load=0.0, t0=0.0):
        t, out = t0, [0.0] * 4
        while t < t0 + seconds:
            t += 0.5
            out = w.step(t, req, intensity, load)
        return t, out

    def test_it_swells_slowly_holds_and_goes_by_itself(self):
        w = Weather()
        t, out = self.run_for(w, 5, 1)
        self.assertLess(abs(out[0]), 0.1 * VECTORS["bloom"][0])           # barely there after 5 s
        t, out = self.run_for(w, SWELL_S, 1, t0=t)
        self.assertAlmostEqual(out[0], VECTORS["bloom"][0] * WEATHER_GAIN, places=2)       # at its height
        t, out = self.run_for(w, HOLD_S + RECEDE_S + 2, 1, t0=t)
        self.assertEqual(out, [0.0] * 4)
        self.assertTrue(w.finished)                                         # the session puts the selector back to Clear

    def test_intensity_scales_it_and_zero_is_nothing(self):
        w = Weather()
        _, half = self.run_for(w, SWELL_S + 1, 4, intensity=0.5)
        self.assertAlmostEqual(half[0], VECTORS["storm"][0] * 0.5 * WEATHER_GAIN, places=2)
        w = Weather()
        _, none = self.run_for(w, SWELL_S + 1, 4, intensity=0.0)
        self.assertEqual(none, [0.0] * 4)

    def test_asking_for_another_replaces_smoothly(self):
        w = Weather()
        t, _ = self.run_for(w, SWELL_S + 1, 1)
        t, out = self.run_for(w, 1, 3, t0=t)
        self.assertGreater(out[0], 0.5 * VECTORS["bloom"][0] * WEATHER_GAIN)               # not a switch: the old one is still mostly there
        t, out = self.run_for(w, SWELL_S + 25, 3, t0=t)
        for a, b in zip(out, VECTORS["frost"]):
            self.assertAlmostEqual(a, max(-1.0, min(1.0, b * WEATHER_GAIN)), places=2)

    def test_cancel_lets_go_within_seconds_without_a_jump(self):
        w = Weather()
        t, before = self.run_for(w, SWELL_S + 1, 4)
        w.cancel(6.0)
        t, early = self.run_for(w, 0.5, 0, t0=t)
        self.assertGreater(early[0], 0.9 * before[0])
        t, late = self.run_for(w, 7, 0, t0=t)
        self.assertEqual(late, [0.0] * 4)

    def test_it_rests_when_the_computer_is_busy(self):
        w = Weather()
        t, _ = self.run_for(w, SWELL_S + 1, 1)
        t, out = self.run_for(w, 30, 1, load=70.0, t0=t)
        self.assertLess(abs(out[0]), 0.05)
        self.assertIn("resting", w.status_text(1.0))

    def test_weather_may_lean_a_setting_further_than_the_climate_alone(self):
        from biome.core.climate import LEAN_CAP, Climate
        from biome.core.weather import WEATHER_BOOST, WEATHER_CAP_EXTRA
        out = {}
        for cap, boost in ((LEAN_CAP, 1.0), (LEAN_CAP + WEATHER_CAP_EXTRA, 1.0 + WEATHER_BOOST)):
            c, t = Climate(), 0.0
            for _ in range(4000):
                t += 0.05
                res = c.step(t, [1.0, 1.0, -1.0, 1.0], ["resonance"], 0.0, None, cap=cap, boost=boost)
            out[cap] = max(abs(v) for v in res["resonance"].values())
        self.assertAlmostEqual(out[LEAN_CAP], LEAN_CAP, places=3)
        self.assertGreater(out[LEAN_CAP + WEATHER_CAP_EXTRA], LEAN_CAP + 0.05)

    def test_status_line(self):
        w = Weather()
        self.assertEqual(w.status_text(0.5), "Weather: clear.")
        self.run_for(w, 20, 2, intensity=0.5)
        self.assertIn("Stillness", w.status_text(0.5))
        self.assertIn("easing in", w.status_text(0.5))


class Live(unittest.TestCase):
    """Through the session: the climate follows the weather, the Launchpad row, Settle and scenes."""
    setUp = test_grain_mode.GrainModeTests.setUp
    advance = test_grain_mode.GrainModeTests.advance
    button, pad, open_climate, dial = _Page.button, _Page.pad, _Page.open_climate, _Page.dial

    def run_for(self, seconds):
        self.advance(seconds, dt=0.25)

    def tap(self, x):
        self.pad(x, 7)
        self.pad(x, 7, kind="release")

    def felt(self, i=0):
        shown = list(self.s.climate.following.values())
        return sum(f[i] for f in shown) / len(shown)

    def test_a_pad_starts_a_weather_and_a_second_tap_lets_it_go(self):
        self.open_climate()
        self.tap(0)
        self.assertEqual(int(self.s.params["weather.now"].value), 1)
        self.tap(0)
        self.assertEqual(int(self.s.params["weather.now"].value), 0)
        self.tap(3)
        self.assertEqual(int(self.s.params["weather.now"].value), 4)

    def test_four_pads_set_four_intensities(self):
        self.open_climate()
        got = []
        for x in range(4, 8):
            self.tap(x)
            got.append(self.s.params["weather.intensity"].value)
        self.assertEqual(got, [0.25, 0.5, 0.75, 1.0])

    def test_weather_moves_the_climate_not_the_dials_you_set(self):
        self.s.params["weather.intensity"].set(1.0)
        self.s.params["weather.now"].set(4)                 # Storm
        self.run_for(80)
        self.assertEqual(self.dial(0), 0.0)                 # your Energy dial is where you left it
        self.assertGreater(self.s.climate.dials[0], 0.4)    # but the climate has risen
        self.assertGreater(self.s.climate.dials[3], 0.3)
        self.assertLess(self.s.climate.dials[2], -0.3)

    def test_it_ends_by_itself_and_the_selector_returns_to_clear(self):
        self.s.params["weather.intensity"].set(1.0)
        self.s.params["weather.now"].set(1)
        self.run_for(SWELL_S + HOLD_S + RECEDE_S + 10)
        self.assertEqual(int(self.s.params["weather.now"].value), 0)
        self.assertLess(abs(self.s.climate.dials[0]), 0.02)

    def test_settle_clears_the_weather_too(self):
        self.open_climate()
        self.s.params["weather.now"].set(2)
        self.run_for(30)
        self.pad(5, 7)                                       # held 1.5 s: Settle
        self.run_for(2.0)
        self.pad(5, 7, kind="release")
        self.assertEqual(int(self.s.params["weather.now"].value), 0)
        self.run_for(20)
        self.assertFalse(self.s.weather.active)

    def test_a_scene_keeps_intensity_and_never_a_weather_in_progress(self):
        self.s.params["weather.intensity"].set(0.8)
        self.s.params["weather.now"].set(4)
        scene = capture(self.s, "Calm")
        self.assertEqual(Scene.from_json(scene.to_json()).climate["weather"], 0.8)
        self.assertNotIn("weather.now", str(scene.to_json()))

    def test_the_status_line_carries_the_weather(self):
        self.s.params["weather.now"].set(3)
        self.run_for(10)
        self.assertIn("Frost", self.s.weather.status_text(0.5))


if __name__ == "__main__":
    unittest.main()
