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


class AutoParts(unittest.TestCase):
    """0.12.1a1 (D2): autonomous weather, the decision part."""

    def make(self):
        import random
        from biome.core.weather import AutoWeather
        return AutoWeather(random.Random(1))

    def test_off_never_asks(self):
        a = self.make()
        for t in range(0, 3 * 3600, 5):
            self.assertIsNone(a.step(float(t), False, 0, False, False, 0.0))

    def test_waits_a_long_quiet_time_then_asks_a_gentle_weather(self):
        from biome.core.weather import AUTO_FIRST_GAP_S, AUTO_KINDS
        a = self.make()
        a.step(0.0, True, 0, False, False, 0.0)
        got = None
        for t in range(1, 3600):
            got = a.step(float(t), True, 0, False, False, 0.0)
            if got:
                break
        self.assertIsNotNone(got)
        self.assertGreaterEqual(t, AUTO_FIRST_GAP_S[0])
        self.assertIn(got, AUTO_KINDS)
        self.assertNotIn(4, AUTO_KINDS)                     # never Storm on its own

    def test_never_during_a_scene_change_or_when_busy(self):
        a = self.make()
        a.step(0.0, True, 0, False, False, 0.0)
        for t in range(1, 4000):
            self.assertIsNone(a.step(float(t), True, 0, False, True, 0.0))
            self.assertIsNone(a.step(float(t) + 0.5, True, 0, False, False, 80.0))

    def test_stays_out_of_the_way_of_your_own_weather_and_rests_between(self):
        a = self.make()
        a.step(0.0, True, 0, False, False, 0.0)
        for t in range(1, 6000):
            self.assertIsNone(a.step(float(t), True, 2, True, False, 0.0))   # you chose Stillness: never replaced
        a2, begun, last = self.make(), [], 0
        a2.step(0.0, True, 0, False, False, 0.0)
        t = 0
        while t < 4 * 3600:
            t += 1
            got = a2.step(float(t), True, 0, False, False, 0.0)
            if got:
                begun.append(t)
                a2.step(t + 0.5, True, got, True, False, 0.0)
                a2.step(t + 210.0, True, 0, False, False, 0.0)      # it ran its course
                t += 210
        self.assertGreaterEqual(len(begun), 4)
        self.assertLessEqual(len(begun), 14)                         # rare: about one in 15 to 30 minutes
        for x, y in zip(begun, begun[1:]):
            self.assertGreater(y - x, 14 * 60)

    def test_reset_restarts_the_quiet_time(self):
        a = self.make()
        a.step(0.0, True, 0, False, False, 0.0)
        a.reset(5000.0)
        self.assertGreaterEqual(a.due, 5000.0 + 600.0)


class AutoLive(Live):
    def test_default_off_and_nothing_happens(self):
        self.assertEqual(int(self.s.params["weather.auto"].value), 0)
        self.run_for(30)
        self.assertEqual(int(self.s.params["weather.now"].value), 0)

    def test_on_it_begins_by_itself_gently_and_ends_by_itself(self):
        self.s.params["weather.auto"].set(1)
        self.s.params["weather.intensity"].set(1.0)
        self.run_for(1)
        self.s.auto_weather.due = self.s.clock()
        self.run_for(2)
        self.assertIn(int(self.s.params["weather.now"].value), (1, 2, 3))
        self.assertTrue(self.s.auto_weather.mine)
        self.run_for(SWELL_S + HOLD_S + RECEDE_S + 10)
        self.assertEqual(int(self.s.params["weather.now"].value), 0)
        self.assertGreater(self.s.auto_weather.due, self.s.clock())

    def test_not_during_a_scene_change_and_settle_ends_it(self):
        self.s.params["weather.auto"].set(1)
        self.run_for(1)
        self.s.note_scene_change(8.0)
        self.s.auto_weather.due = self.s.clock()
        self.run_for(5)
        self.assertEqual(int(self.s.params["weather.now"].value), 0)
        self.s._scene_change_until = 0.0
        self.s.auto_weather.due = self.s.clock()
        self.run_for(2)
        self.assertNotEqual(int(self.s.params["weather.now"].value), 0)
        self.s._settle()
        self.assertEqual(int(self.s.params["weather.now"].value), 0)
        self.assertGreaterEqual(self.s.auto_weather.due, self.s.clock() + 600.0)
        self.run_for(10)
        self.assertEqual(int(self.s.params["weather.now"].value), 0)
