"""0.10.0a12: an old SEDIMENT memory ending after a new one started must not free the new one's buffers."""
import unittest

from biome.engine.engine import AudioEngine


class FakeClient:
    def __init__(self):
        self.sent = []

    def send(self, *args):
        self.sent.append(args)

    def send_bundle(self, delay, messages):
        self.sent.append(("bundle", tuple(messages)))


class MemoryStopTests(unittest.TestCase):
    def engine(self):
        e = object.__new__(AudioEngine)
        e.client, e.latency, e.memory_node = FakeClient(), 0.0, None
        return e

    def test_the_current_memory_frees_its_buffers(self):
        e = self.engine()
        e.memory_node = 50
        e.memory_stop(50, 40)
        self.assertTrue(any(m[0] == "bundle" for m in e.client.sent))
        self.assertIsNone(e.memory_node)

    def test_an_old_memory_leaves_the_new_ones_buffers_alone(self):
        e = self.engine()
        e.memory_node = 51                      # a newer memory is running
        e.memory_stop(50, 40)
        self.assertFalse(any(m[0] == "bundle" for m in e.client.sent))
        self.assertEqual(e.memory_node, 51)
        self.assertIn(("/n_free", 50), e.client.sent)


if __name__ == "__main__":
    unittest.main()
