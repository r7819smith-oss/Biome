"""Living Ecosystems Stage A: climate dials, leans and their limits (0.11.0a1)."""

import unittest

from biome.core.climate import LEAN_CAP, RESPONSES, Climate, qualities
from biome.core.parameters import CLIMATE_IDS, SHARED_PARAMETER_IDS, ParameterRegistry, build_parameters
from biome.instruments.mycelium import Mycelium
from biome.instruments.orbital import Orbital


def run(climate, targets, seconds, ids=("mycelium", "orbital"), start=0.0):
    out, t = None, start
    while t < start + seconds:
        t += 0.05
        got = climate.step(t, targets, ids)
        out = got if got is not None else out
    return out, t


class ClimateTests(unittest.TestCase):
    def test_neutral_makes_no_lean(self):
        out, _ = run(Climate(), [0, 0, 0, 0], 120)
        self.assertEqual(out["mycelium"], {})
        self.assertEqual(out["orbital"], {})

    def test_wander_needs_instability(self):
        for s in (0.0, 0.5, 1.0):
            self.assertEqual(qualities(0, 0, s, 0, wander=0.9)["wander"], 0.0)
        self.assertGreater(qualities(0, 0, -1, 0, wander=0.9)["wander"], 0.8)

    def test_quadrants(self):
        q = qualities(1, 0, -1, 0)
        self.assertEqual((q["turbulence"], q["fragility"]), (1, 0))
        q = qualities(-1, 0, -1, 0)
        self.assertEqual((q["turbulence"], q["fragility"]), (0, 1))
        q = qualities(0, 1, 0, -1)
        self.assertEqual(q["mass"], 1)
        q = qualities(0, -1, 0, 1)
        self.assertEqual(q["gestures"], 1)
        self.assertEqual(qualities(1, 0, 1, 0)["structure"], 1)

    def test_instruments_follow_at_their_own_pace(self):
        c = Climate()
        out, _ = run(c, [1, 0, 0, 0], 12, ids=("mycelium", "resonance"))
        self.assertGreater(c.following["resonance"][0], 0.5)        # quick (12 s)
        self.assertLess(c.following["mycelium"][0], 0.25)           # slow (60 s)

    def test_leans_are_capped_and_gentle(self):
        out, _ = run(Climate(), [1, 1, -1, 1], 600)
        for lean in out.values():
            for v in lean.values():
                self.assertLessEqual(abs(v), LEAN_CAP + 1e-9)
        out, _ = run(Climate(), [-1, -1, 1, -1], 600)
        self.assertTrue(all(abs(v) <= LEAN_CAP + 1e-9 for lean in out.values() for v in lean.values()))

    def test_wander_is_smooth(self):
        c = Climate()
        run(c, [0, 0, -1, 0], 600)
        values, t = [], 600.0
        for _ in range(400):
            t += 0.05
            got = c.step(t, [0, 0, -1, 0], ("orbital",))
            if got is not None:
                values.append(got["orbital"].get("orbital.gravity", 0.0))
        steps = [abs(b - a) for a, b in zip(values, values[1:])]
        self.assertLess(max(steps), 0.01)                           # never a jump
        self.assertGreater(max(values) - min(values), 0.02)         # but it does move

    def test_responses_name_real_settings(self):
        for cls in (Mycelium, Orbital):
            reg = build_parameters(cls)
            for pid, gains in RESPONSES[cls.id]:
                self.assertIn(pid, reg, pid)
                for name in gains:
                    self.assertIn(name, qualities(0, 0, 0, 0))

    def test_registry_lean(self):
        reg = build_parameters(Mycelium)
        own = reg.value("mycelium.spread")
        told = reg.set_lean({"mycelium.spread": 0.2})
        self.assertEqual(told, ["mycelium.spread"])
        self.assertAlmostEqual(reg.value("mycelium.spread"), own + 0.2, places=6)
        self.assertEqual(reg["mycelium.spread"].value, own)           # the player's own setting is untouched
        self.assertEqual(reg.set_lean({"mycelium.spread": 0.205}), [])  # too small a move to tell the instrument
        reg.set_lean({"mycelium.spread": 0.9})
        self.assertEqual(reg.value("mycelium.spread"), 1.0)           # stays inside its range
        self.assertEqual(reg.set_lean({}), ["mycelium.spread"])
        self.assertEqual(reg.value("mycelium.spread"), own)

    def test_stepped_setting_stays_whole(self):
        reg = build_parameters(Orbital)
        reg.set_lean({"orbital.activity": 0.3})
        self.assertEqual(reg.value("orbital.activity"), int(reg.value("orbital.activity")))
        self.assertGreater(reg.value("orbital.activity"), reg["orbital.activity"].value)

    def test_dials_are_shared_and_centred(self):
        for pid in CLIMATE_IDS:
            self.assertIn(pid, SHARED_PARAMETER_IDS)
            self.assertEqual(build_parameters(Mycelium)[pid].value, 0.0)

    def test_stopped_instrument_starts_fresh(self):
        c = Climate()
        run(c, [1, 1, 1, 1], 30)
        self.assertIn("mycelium", c.following)
        c.step(40.0, [1, 1, 1, 1], ("orbital",))
        self.assertNotIn("mycelium", c.following)


class SessionClimateTests(unittest.TestCase):
    """The play session glides the dials and leans the playing instrument's settings."""

    def setUp(self):
        from biome.core.session import PlaySession, load_mapping
        from biome.hal.controllers import load_profiles
        from biome.hal.midi import MidiManager
        from legacy_lcxl import set_knob_layers
        from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
        from test_session import FakeEngine
        set_knob_layers(False)
        midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        midi.poll(force=True)
        self.now = [100.0]
        self.s = PlaySession(FakeEngine(), midi, build_parameters(Orbital, -18.0), load_mapping("orbital"),
                             Orbital, clock=lambda: self.now[0])

    def run_for(self, seconds):
        end = self.now[0] + seconds
        while self.now[0] < end:
            self.now[0] += 0.05
            self.s.tick()

    def test_neutral_changes_nothing(self):
        before = self.s.params.value("orbital.collision")
        self.run_for(30)
        self.assertEqual(self.s.params.value("orbital.collision"), before)
        self.assertEqual(self.s.params.lean, {})

    def test_energy_leans_but_the_players_setting_stays(self):
        own = self.s.params["orbital.collision"].value
        self.s.set_from_screen("climate.energy", 1.0)
        self.run_for(90)
        self.assertGreater(self.s.params.value("orbital.collision"), own)
        self.assertEqual(self.s.params["orbital.collision"].value, own)
        self.s.set_from_screen("climate.energy", 0.0)
        self.run_for(240)
        self.assertAlmostEqual(self.s.params.value("orbital.collision"), own, places=2)


class StageBResponses(unittest.TestCase):
    def test_all_five_respond_and_name_real_settings(self):
        from biome.instruments.prism import Prism
        from biome.instruments.resonance import Resonance
        from biome.instruments.sediment import Sediment
        for cls in (Resonance, Sediment, Prism):
            reg = build_parameters(cls)
            self.assertTrue(RESPONSES[cls.id])
            for pid, gains in RESPONSES[cls.id]:
                self.assertIn(pid, reg, pid)
                for name in gains:
                    self.assertIn(name, qualities(0, 0, 0, 0))

    def test_never_switches_a_feature_on(self):
        from biome.core.climate import UP_ONLY, WHEN_ON
        from biome.instruments.resonance import Resonance
        reg = build_parameters(Resonance)
        reg["resonance.development"].set(0.0)
        reg.set_lean({"resonance.development": 0.3, "resonance.ring": 0.1}, WHEN_ON, UP_ONLY)
        self.assertEqual(reg.value("resonance.development"), 0.0)
        self.assertGreater(reg.value("resonance.ring"), reg["resonance.ring"].value)
        reg["resonance.development"].set(0.4)
        reg.set_lean({"resonance.development": 0.3}, WHEN_ON, UP_ONLY)
        self.assertGreater(reg.value("resonance.development"), 0.4)

    def test_prism_is_never_made_faster(self):
        from biome.core.climate import UP_ONLY, WHEN_ON
        from biome.instruments.prism import Prism
        reg = build_parameters(Prism)
        own = reg["prism.freeze_time"].value
        reg.set_lean({"prism.freeze_time": -0.3}, WHEN_ON, UP_ONLY)
        self.assertEqual(reg.value("prism.freeze_time"), own)
        reg.set_lean({"prism.freeze_time": 0.3}, WHEN_ON, UP_ONLY)
        self.assertGreater(reg.value("prism.freeze_time"), own)

    def test_density_fades_when_the_computer_is_busy(self):
        def pull(load):
            c = Climate()
            t, got = 0.0, None
            while t < 400:
                t += 0.05
                r = c.step(t, [0, 1, 0, 0], ("orbital",), load)
                got = r if r is not None else got
            return got["orbital"].get("orbital.pull", 0.0)
        self.assertGreater(pull(20.0), pull(55.0))
        self.assertGreater(pull(55.0), 0.0)
        self.assertEqual(pull(60.0), 0.0)


class ClimateInScenes(SessionClimateTests):
    def test_scene_keeps_the_dials(self):
        from biome.core.scenes import Scene, capture
        self.s.set_from_screen("climate.energy", 0.6)
        self.s.set_from_screen("climate.stability", -0.4)
        scene = capture(self.s, "Storm")
        self.assertAlmostEqual(scene.climate["energy"], 0.6)
        again = Scene.from_json(scene.to_json())
        self.assertEqual(again.climate, scene.climate)

    def test_an_old_scene_has_no_climate_and_a_bad_one_is_clamped(self):
        from biome.core.scenes import Scene, capture
        data = capture(self.s, "Old").to_json()
        del data["climate"]
        self.assertEqual(Scene.from_json(data).climate, {})
        data["climate"] = {"energy": 5, "colour": 1, "rate": "x"}
        self.assertEqual(Scene.from_json(data).climate, {"energy": 1.0})


if __name__ == "__main__":
    unittest.main()
