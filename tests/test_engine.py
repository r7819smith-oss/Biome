import socket
import threading
import time
import unittest
from pathlib import Path

from pythonosc.osc_packet import OscPacket

from biome.config import load_config
from biome.engine.engine import (MASTER_DB_RANGE, OUTPUT_GROUP, SOURCES_GROUP, SYNTHDEF_DIR,
                                 AudioEngine, clamp, db_to_amp)
from biome.engine.osc import OscClient, build_bundle, build_message
from biome.engine.server import actual_sample_rate, build_command, diagnose


def parse(dgram):
    return [(m.message.address, list(m.message.params)) for m in OscPacket(dgram).messages]


class BuildCommandTests(unittest.TestCase):
    def setUp(self):
        self.config = load_config("macos", use_user_settings=False)

    def test_uses_dedicated_localhost_port(self):
        cmd = build_command(Path("/x/scsynth"), self.config)
        self.assertEqual(cmd[0], "/x/scsynth")
        self.assertEqual(cmd[cmd.index("-u") + 1], "57510")
        self.assertEqual(cmd[cmd.index("-B") + 1], "127.0.0.1")
        self.assertNotIn("-H", cmd)

    def test_macos_uses_device_sample_rate_and_pi_requests_48k(self):
        mac = build_command(Path("scsynth"), self.config)
        self.assertEqual(mac[mac.index("-S") + 1], "0")
        pi = build_command(Path("scsynth"), load_config("raspberry_pi", use_user_settings=False))
        self.assertEqual(pi[pi.index("-S") + 1], "48000")

    def test_device_argument_overrides_config(self):
        cmd = build_command(Path("scsynth"), self.config, device="USB Audio CODEC")
        self.assertEqual(cmd[cmd.index("-H") + 1], "USB Audio CODEC")


class ServerDiagnosticsTests(unittest.TestCase):
    def test_sample_rate_failure_gives_audio_midi_setup_advice(self):
        log = ["Requested sample rate 48000.000000 was not available - attempting to use "
               "sample rate of 16000.000000", "could not initialize audio."]
        self.assertIn("Audio MIDI Setup", diagnose(log))
        self.assertIsNone(diagnose(["SuperCollider 3 server ready."]))

    def test_actual_sample_rate_prefers_measured_then_nominal(self):
        self.assertEqual(actual_sample_rate([1, 0, 0, 2, 3, 0.1, 0.2, 48000.0, 47999.5]), 47999.5)
        self.assertEqual(actual_sample_rate([1, 0, 0, 2, 3, 0.1, 0.2, 44100.0, 0.0]), 44100.0)
        self.assertIsNone(actual_sample_rate([1]))


class OscEncodingTests(unittest.TestCase):
    def test_message_round_trip(self):
        self.assertEqual(parse(build_message("/n_set", 1000, "freq", 220.0)),
                         [("/n_set", [1000, "freq", 220.0])])

    def test_bundle_carries_future_timestamp(self):
        when = time.time() + 0.5
        packet = OscPacket(build_bundle(when, [("/n_set", 1, "gate", 0)]))
        self.assertAlmostEqual(packet.messages[0].time, when, delta=0.01)


class OscClientTests(unittest.TestCase):
    def test_request_waits_for_matching_reply(self):
        fake = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        fake.bind(("127.0.0.1", 0))

        def serve():
            data, addr = fake.recvfrom(1024)
            fake.sendto(build_message("/done", "/other"), addr)
            fake.sendto(build_message("/done", "/notify", 0), addr)

        threading.Thread(target=serve, daemon=True).start()
        client = OscClient("127.0.0.1", fake.getsockname()[1])
        try:
            reply = client.request("/notify", (1,), "/done", 2.0, match=lambda p: p[0] == "/notify")
            self.assertEqual(reply, ["/notify", 0])
            self.assertIsNone(client.request("/status", (), "/status.reply", 0.2))
        finally:
            client.close()
            fake.close()


class FakeClient:
    def __init__(self):
        self.sent, self.bundles = [], []

    def send(self, address, *args):
        self.sent.append((address, *args))

    def send_bundle(self, delay, messages):
        self.bundles.append((delay, messages))


class AudioEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = AudioEngine(server=None, config=load_config("macos", use_user_settings=False))
        self.engine.client = FakeClient()
        self.engine.master_node = 1001

    def test_many_struck_notes_never_lose_a_hum(self):
        """OR-B soak finding: one-shot notes must not push a long-running synth out of
        the engine's memory, or it can never be released."""
        hum = self.engine.synth_on("biome_orb_hum", {"freq": 220.0, "amp": 0.05})
        for _ in range(600):
            self.engine.synth_on("biome_orb_bell", {"freq": 440.0, "amp": 0.1, "decay": 1.0})
        self.engine.synth_release(hum, 2.0)
        delay, msgs = self.engine.client.bundles[-1]
        self.assertEqual(msgs[0][:2], ("/n_set", hum))
        self.assertIn("gate", msgs[0])

    def test_prism_band_synths_start_apart_and_later_messages_wait_for_them(self):
        """0.10.1a9: eight band synths in one audio block gave DSP peaks of 130-140%."""
        e = self.engine
        slot = e.prism_slot_take()
        nodes = [e.prism_band_on(slot, i, {"opIn": 0, "itIn": 0.5, "mvIn": 0.5}) for i in range(8)]
        delays = [d for d, m in e.client.bundles if m[0][0] == "/s_new"]
        self.assertEqual(len(delays), 8)
        steps = [b - a for a, b in zip(delays, delays[1:])]
        self.assertTrue(all(abs(x - e.PRISM_BAND_GAP_S) < 1e-6 for x in steps))
        e.prism_band_run(nodes[7], True)                 # the last one does not exist yet
        run_delay = e.client.bundles[-1][0]
        self.assertGreater(run_delay, delays[7] - 0.02, "its run message comes after its creation")

    def test_a_note_can_start_later_by_the_server_clock(self):
        self.engine.synth_on("biome_orb_pluck", {"freq": 220.0}, at=0.25)
        delay, _msgs = self.engine.client.bundles[-1]
        self.assertAlmostEqual(delay, self.engine.latency + 0.25)
        self.engine.synth_on("biome_orb_pluck", {"freq": 220.0}, at=9.0)
        self.assertAlmostEqual(self.engine.client.bundles[-1][0], self.engine.latency + 2.0, msg="at most 2 s")

    def test_master_recording_follows_the_master_synth_on_the_output_bus(self):
        """GIG-A: source "master" reads hardware bus 0, right after the master synth."""
        from biome.engine.osc import build_message
        self.engine.fx_node, self.engine.meter_node = 1002, 1003
        node = self.engine.record_start(96, "/tmp/x.wav", source="master")
        start = self.engine.client.sent[-1][-1]
        self.assertEqual(start, build_message("/s_new", "biome_record2", node, 3, 1001,
                                              "in_bus", 0, "buf", 96))
        with self.assertRaises(ValueError):
            self.engine.record_start(96, "/tmp/x.wav", source="elsewhere")

    def test_master_volume_is_clamped(self):
        self.assertEqual(self.engine.set_master_db(12), MASTER_DB_RANGE[1])
        self.assertEqual(self.engine.set_master_db(-200), MASTER_DB_RANGE[0])
        self.assertEqual(self.engine.client.sent[-1], ("/n_set", 1001, "gain", db_to_amp(-60)))

    def test_voice_parameters_are_clamped(self):
        self.assertEqual(self.engine.set_voice("amp", 3), 0.5)
        self.assertEqual(self.engine.set_voice("freq", float("nan")), 20.0)
        with self.assertRaises(KeyError):
            self.engine.set_voice("feedback", 1)

    def test_voice_writes_to_private_bus_via_timestamped_bundle(self):
        self.assertTrue(self.engine.voice_on())
        self.assertFalse(self.engine.voice_on())
        delay, [(address, name, node, action, group, *args)] = self.engine.client.bundles[0]
        self.assertEqual((address, name, group), ("/s_new", "biome_test_voice", SOURCES_GROUP))
        out_bus = args[args.index("out") + 1]
        self.assertGreaterEqual(out_bus, 4, "must not write to hardware outputs or inputs")
        self.assertGreater(delay, 0)
        self.assertTrue(self.engine.voice_off())
        self.assertEqual(self.engine.client.bundles[-1][1], [("/n_set", node, "gate", 0)])

    def test_mute(self):
        self.engine.set_mute(True)
        self.assertEqual(self.engine.client.sent[-1], ("/n_set", 1001, "mute", 1))

    def test_groups_are_distinct(self):
        self.assertNotEqual(SOURCES_GROUP, OUTPUT_GROUP)

    def test_helpers(self):
        self.assertAlmostEqual(db_to_amp(-6.0206), 0.5, places=4)
        self.assertEqual(clamp(5, 0, 1), 1)


class SynthDefFileTests(unittest.TestCase):
    def test_every_source_has_a_compiled_file(self):
        for source in SYNTHDEF_DIR.glob("*.scd"):
            compiled = source.with_suffix(".scsyndef")
            self.assertTrue(compiled.exists(), f"{compiled.name} missing: run scripts/build_synthdefs.sh")
            self.assertEqual(compiled.read_bytes()[:4], b"SCgf")


if __name__ == "__main__":
    unittest.main()
