"""SEDIMENT held loops and fossils through a real PlaySession's scenes (SD-L4)."""

import json
import unittest

import test_scenes as ts
from biome.core.scenes import Scene, capture
from biome.hal.events import ControlEvent

LC = "Launch Control XL 3"


class Lib:
    user_folder = "/x"

    def find(self, rel):
        return type("S", (), {"seconds": 14.0, "path": f"/x/{rel}", "channels": 2})()


class SedimentSceneTests(unittest.TestCase):
    setUp = ts.RecallTests.setUp
    run_until_done = ts.RecallTests.run_until_done
    settle = ts.RecallTests.settle

    def record(self, seconds):
        for i in range(int(seconds * 4)):
            self.s.engine.memory_events.put(((i + 1) * 12000, 0.3, 0.5, 0.0))
        self.settle(0.3)

    def held_loop(self):
        self.s.sample_library = Lib()
        self.s.select("sediment")
        self.settle(3)
        sed = self.s.instrument
        self.record(60)
        for x in (6, 2):
            self.s.handle(ControlEvent("Launchpad Pro MK3", "press", "pad", 100, x, 1))
        sed.layers[0].latched = True                     # (Latch, so it keeps playing)
        for x in (2, 6):
            self.s.handle(ControlEvent("Launchpad Pro MK3", "release", "pad", 0, x, 1))
        sed._edit_newest("hold_loop")                    # (the Pro MK3 does this with Shift + OK; the Launch Control no longer has a button)
        self.settle(1.5)
        sed.fossils[0].rel = "Fossils/held.wav"                # the library file now exists
        self.assertTrue(sed.layers[0].held)
        return sed

    def test_a_scene_brings_back_a_held_loop_through_the_json_file(self):
        sed = self.held_loop()
        scene = Scene.from_json(json.loads(json.dumps(capture(self.s, "Held").to_json())))
        self.assertEqual(len(scene.front_state["layers"]), 1)
        self.assertEqual(scene.front_samples["fossil_1"], "Fossils/held.wav")
        self.assertIn("fossil_1_loop", scene.front_samples)
        sed.release_all()
        self.settle(1)
        self.assertEqual(sed.sounding, 0)
        self.player.keep_alive = True
        self.assertTrue(self.player.start(0, scene))
        self.run_until_done()
        self.settle(3)
        self.assertEqual(self.s.instrument.sounding, 1, self.log[-10:])
        self.assertTrue(any("plays fossil 1 again" in m for m in self.log))
        self.assertTrue(any("Scene saves SEDIMENT: layer 1 on fossil 1" in m for m in self.log))

    def test_a_scene_brings_back_a_held_loop_when_sediment_is_an_extra(self):
        """0.10.3a11 (Roy: the loop did not come back): an extra that stays playing was given
        its settings and sounds but never its living state."""
        sed = self.held_loop()
        self.s.select("orbital", keep=True)
        self.s.select("resonance", keep=True)
        self.settle(4)
        self.assertIn(sed, self.s.extras, "SEDIMENT is an extra now")
        scene = Scene.from_json(json.loads(json.dumps(capture(self.s, "Extra").to_json())))
        item = next(x for x in scene.extras if x["id"] == "sediment")
        self.assertEqual(len(item["state"]["layers"]), 1)
        sed.release_all()
        self.settle(1)
        self.assertEqual(sed.sounding, 0)
        self.player.keep_alive = True
        self.assertTrue(self.player.start(0, scene))
        self.run_until_done(limit=120.0)
        self.settle(4)
        self.assertEqual(sed.sounding, 1, self.log[-12:])

    def test_a_scene_says_when_a_loop_over_the_live_memory_cannot_be_kept(self):
        self.s.select("sediment")
        self.settle(3)
        sed = self.s.instrument
        self.record(60)
        self.s.handle(ControlEvent("Launchpad Pro MK3", "press", "pad", 100, 3, 1))
        capture(self.s, "Live")
        self.assertTrue(any("play the live memory" in m for m in self.log), self.log[-6:])


if __name__ == "__main__":
    unittest.main()
