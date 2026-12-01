"""Tests against a real scsynth. Skipped unless BIOME_SCSYNTH_TESTS=1.

They need a working audio backend (on Linux, a running JACK server; in the cloud
container `jackd -d dummy -r 48000` is enough). They prove the control path works;
they do not prove anything about sound quality or real-time stability.
"""

import os
import time
import unittest

from biome.config import find_scsynth, load_config
from biome.engine.engine import AudioEngine
from biome.engine.server import ScsynthServer

ENABLED = os.environ.get("BIOME_SCSYNTH_TESTS") == "1"


@unittest.skipUnless(ENABLED, "set BIOME_SCSYNTH_TESTS=1 to run against a real scsynth")
class ScsynthIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.config = load_config()
        scsynth = find_scsynth(self.config)
        self.assertIsNotNone(scsynth, "scsynth not found")
        self.engine = AudioEngine(ScsynthServer(scsynth, self.config), self.config)
        self.engine.start()

    def tearDown(self):
        self.engine.stop(fade_s=0.1)
        self.assertFalse(self.engine.server.running)

    def wait_for_output(self, predicate, timeout=4.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if predicate(max(self.engine.output_levels)):
                return True
            time.sleep(0.1)
        return False

    def test_voice_sounds_mutes_and_stays_below_ceiling(self):
        ceiling = 10 ** (self.config["audio"]["limiter_ceiling_db"] / 20)
        self.engine.set_master_db(0)
        self.engine.set_voice("amp", 0.5)
        self.engine.voice_on()
        self.assertTrue(self.wait_for_output(lambda level: level > 0.05), "no output")
        self.assertLessEqual(max(self.engine.output_levels), ceiling + 1e-3)
        self.engine.set_mute(True)
        self.assertTrue(self.wait_for_output(lambda level: level < 1e-4), "mute failed")
        self.assertEqual(self.engine.failures, [])


if __name__ == "__main__":
    unittest.main()
