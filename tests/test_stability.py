"""Milestone 0F: start-up, restart and error handling, single instance, monitoring."""

import os
import tempfile
import time
import unittest
from pathlib import Path

from biome.config import load_config
from biome.core.control import ControlThread
from biome.engine.engine import AudioEngine
from biome.hal.controllers import load_profiles
from biome.hal.midi import MidiManager
from biome.instance import AlreadyRunning, InstanceLock
from test_gui import wait_for
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_session import FakeEngine


class FakeServer:
    def __init__(self):
        self.running = True
        self.late_messages = 0
        self.sample_rate = 48000.0

    def stop(self):
        self.running = False


class ServerEngine(FakeEngine):
    """A fake engine whose audio server can 'crash'."""

    def __init__(self):
        super().__init__()
        self.server = FakeServer()
        self.dsp_avg, self.dsp_peak = 4.0, 9.0
        self.status_requests = 0

    def request_status(self):
        self.status_requests += 1


def make_control(factory, backend=None):
    c = ControlThread(load_config(), engine_factory=factory,
                      midi=MidiManager(backend=backend or FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                                       profiles=load_profiles()))
    c.RESTART_DELAY_S = 0.05
    return c


class AudioRestartTests(unittest.TestCase):
    def test_a_stopped_audio_server_is_restarted_with_settings_kept(self):
        engines = []

        def factory():
            engines.append(ServerEngine())
            return engines[-1]

        c = make_control(factory)
        c.start()
        try:
            self.assertTrue(wait_for(lambda: c.snapshot().audio == "running"))
            c.command("set", "master.volume", -24)
            c.command("mute", True)
            c.command("screen_note", True)
            self.assertTrue(wait_for(lambda: c.snapshot().voices == 1))
            engines[0].server.running = False                       # the server "crashes"
            self.assertTrue(wait_for(lambda: len(engines) == 2 and c.snapshot().audio == "running"))
            self.assertEqual(engines[1].master_db, -24, "master volume carried over")
            self.assertTrue(engines[1].muted, "mute carried over")
            self.assertEqual(c.snapshot().voices, 0, "old notes are gone with the old server")
            self.assertTrue(any("restarted" in m for m in c.snapshot().messages))
        finally:
            c.stop()

    def test_gives_up_after_repeated_failures_then_retries_on_request(self):
        calls = []

        def factory():
            calls.append(1)
            if len(calls) == 1:
                return ServerEngine()
            raise RuntimeError("device missing")

        c = make_control(factory)
        c.MAX_RESTARTS = 2
        c.start()
        try:
            self.assertTrue(wait_for(lambda: c.snapshot().audio == "running"))
            c.engine.server.running = False
            self.assertTrue(wait_for(lambda: c.snapshot().audio == "failed"))
            self.assertIn("device missing", c.snapshot().audio_detail)
            count = len(calls)
            c.command("restart_audio")
            self.assertTrue(wait_for(lambda: len(calls) == count + 1))
            self.assertTrue(c.alive)
        finally:
            c.stop()

    def test_no_audio_at_start_still_runs_controllers(self):
        backend = FakeBackend(ROY_INPUTS, ROY_OUTPUTS)

        def factory():
            raise RuntimeError("SuperCollider was not found")

        c = make_control(factory, backend)
        c.start()
        try:
            self.assertTrue(wait_for(lambda: c.snapshot().audio == "failed"))
            self.assertTrue(wait_for(lambda: len(c.snapshot().controllers) == 2))
            self.assertTrue(wait_for(lambda: any(
                m.type == "sysex" for m in backend.opened_out["Launchpad Pro MK3 LPProMK3 MIDI"].sent[1:])),
                "Launchpad LEDs are still sent")
        finally:
            c.stop()


class FaultToleranceTests(unittest.TestCase):
    def test_an_internal_error_is_reported_and_the_loop_carries_on(self):
        c = make_control(ServerEngine)
        c.start()
        try:
            self.assertTrue(wait_for(lambda: c.session is not None and c.snapshot().audio == "running"))
            original = c.session.tick
            state = {"n": 0}

            def faulty_tick():
                state["n"] += 1
                if state["n"] == 3:
                    raise ValueError("simulated fault")
                original()

            import contextlib
            import io
            c.session.tick = faulty_tick
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertTrue(wait_for(lambda: c.snapshot().internal_errors == 1))
            c.command("mute", True)
            self.assertTrue(wait_for(lambda: c.snapshot().muted), "still responding")
            self.assertTrue(any("simulated fault" in m for m in c.snapshot().messages))
        finally:
            c.stop()

    def test_shutdown_restores_controllers_even_if_engine_stop_fails(self):
        class BadStop(ServerEngine):
            def stop(self, fade_s=0.5):
                raise OSError("socket closed")

        backend = FakeBackend(ROY_INPUTS, ROY_OUTPUTS)
        c = make_control(BadStop, backend)
        c.start()
        self.assertTrue(wait_for(lambda: c.snapshot().audio == "running"))
        import contextlib
        import io
        with contextlib.redirect_stderr(io.StringIO()):
            c.stop()
        self.assertFalse(c.alive)
        self.assertEqual(backend.opened_out["LCXL3 2 DAW In"].sent[-1].bytes(), [0x9F, 0x0C, 0x00])


class MonitoringTests(unittest.TestCase):
    def test_status_is_requested_and_published(self):
        c = make_control(ServerEngine)
        c.start()
        try:
            self.assertTrue(wait_for(lambda: c.snapshot().dsp_peak == 9.0))
            self.assertTrue(wait_for(lambda: c.engine.status_requests >= 1, 2.5))
            self.assertGreaterEqual(c.snapshot().loop_ms, 0.0)
        finally:
            c.stop()

    def test_engine_reads_status_reply(self):
        engine = AudioEngine.__new__(AudioEngine)
        AudioEngine._on_status(engine, "/status.reply", [1, 40, 3, 2, 3, 2.5, 7.25, 48000.0, 48000.1])
        self.assertEqual((engine.synth_count, engine.dsp_avg, engine.dsp_peak), (3, 2.5, 7.25))


class NoteTimingTests(unittest.TestCase):
    def test_release_never_lands_in_the_start_block(self):
        """0F soak finding: a gate closed in the synth's first control block is never seen."""
        class Client:
            def __init__(self):
                self.bundles = []

            def send_bundle(self, delay, messages):
                self.bundles.append((time.time() + delay, messages))

        engine = AudioEngine.__new__(AudioEngine)
        engine.client, engine.latency, engine.mix_bus = Client(), 0.03, 4
        engine._note_starts = {}
        import itertools
        engine._node_ids = itertools.count(2000)
        node = engine.note_on({"freq": 100})
        engine.note_off(node, 1.0)
        (start, _), (stop, _) = engine.client.bundles
        self.assertGreaterEqual(stop - start, AudioEngine.MIN_NOTE_S - 1e-3)


class InstanceLockTests(unittest.TestCase):
    def test_second_copy_is_refused_until_the_first_ends(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "sub" / "biome.lock"
            first = InstanceLock(path).acquire()
            with self.assertRaises(AlreadyRunning):
                InstanceLock(path).acquire()
            first.release()
            InstanceLock(path).acquire().release()
            self.assertEqual(path.read_text(), str(os.getpid()))


if __name__ == "__main__":
    unittest.main()
