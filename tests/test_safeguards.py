"""Coexistence safeguards (0.6.0a4, AD-51): status file, log file and crash trace,
scsynth watchdog, controller lights cleared on connect, updates off for gigs."""

import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

from biome.config import load_config
from biome.core.parameters import build_parameters
from biome.core.session import PlaySession, load_mapping
from biome.engine.watchdog import alive
from biome.hal.controllers import load_profiles
from biome.hal.midi import MidiManager
from biome.hal.updates import Updater
from biome.instruments.test_voice import TestVoice
from biome.runtime import LogFile, StatusFile, read_status, run_dir
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_session import FakeEngine

WATCHDOG = Path(__file__).resolve().parents[1] / "biome" / "engine" / "watchdog.py"


def snap(audio="running", controllers=(), detail="", midi_error=""):
    return SimpleNamespace(audio=audio, audio_detail=detail, controllers=controllers,
                           midi_error=midi_error)


class StatusFileTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.path = self.dir / "run" / "biome.status"
        self.status = StatusFile(self.path, log=lambda _t: None)

    def read(self):
        return json.loads(self.path.read_text())

    def test_starting_then_ready_then_stopping_then_gone(self):
        self.status.update()
        data = self.read()
        self.assertEqual(data["state"], "starting")
        self.assertEqual(data["pid"], os.getpid())
        self.assertTrue(data["version"])
        self.status.follow(snap("running", ("Launchpad Pro MK3",)), web_port=8765)
        data = self.read()
        self.assertEqual((data["state"], data["audio"]), ("ready", "running"))
        self.assertEqual(data["controllers"], ["Launchpad Pro MK3"])
        self.assertEqual(data["web_port"], 8765)
        self.status.update(state="stopping")
        self.assertEqual(self.read()["state"], "stopping")
        self.status.follow(snap("running"))
        self.assertEqual(self.read()["state"], "stopping", "stays stopping")
        self.status.remove()
        self.assertFalse(self.path.exists())
        self.assertEqual(list(self.path.parent.iterdir()), [], "no temporary file left")

    def test_written_only_when_something_changes(self):
        self.assertTrue(self.status.follow(snap()))
        self.assertFalse(self.status.follow(snap()))
        self.assertTrue(self.status.follow(snap(controllers=("Launch Control XL 3",))))

    def test_audio_failure_is_a_problem_with_the_reason(self):
        self.status.follow(snap("failed", detail="no audio device"))
        data = self.read()
        self.assertEqual(data["state"], "problem")
        self.assertIn("no audio device", data["last_error"])

    def test_a_crashed_biome_leaves_a_file_with_a_dead_pid(self):
        self.status.update()
        self.assertTrue(read_status(self.path)["alive"])
        data = self.read()
        dead = subprocess.Popen([sys.executable, "-c", "pass"])
        dead.wait()
        data["pid"] = dead.pid
        self.path.write_text(json.dumps(data))
        self.assertFalse(read_status(self.path)["alive"])
        self.status.remove()
        self.assertTrue(self.path.exists(), "another process's file is left alone")

    def test_folder_comes_from_config_or_environment(self):
        config = load_config(use_user_settings=False)
        os.environ.pop("BIOME_RUN_DIR", None)
        self.assertEqual(run_dir(config), Path(os.path.expanduser("~/BIOME/run")))
        os.environ["BIOME_RUN_DIR"] = str(self.dir)
        try:
            self.assertEqual(run_dir(config), self.dir)
        finally:
            del os.environ["BIOME_RUN_DIR"]


class LogFileTests(unittest.TestCase):
    def test_prints_go_to_the_log_and_old_logs_rotate(self):
        d = Path(tempfile.mkdtemp())
        saved = sys.stdout
        log = LogFile(d, max_bytes=2000, keep=2).open()
        try:
            self.assertIsNot(sys.stdout, saved)
            for i in range(200):
                print(f"line {i} " + "x" * 40)
        finally:
            log.close()
        self.assertIs(sys.stdout, saved, "Terminal output put back")
        text = (d / "biome.log").read_text()
        self.assertIn("line 199", text)
        self.assertTrue((d / "biome.log.1").exists())
        self.assertTrue((d / "biome.log.2").exists())
        self.assertFalse((d / "biome.log.3").exists(), "only two old logs kept")
        self.assertLessEqual((d / "biome.log").stat().st_size, 2000)
        self.assertIn("started", (d / "crash.log").read_text())

    def test_a_hard_crash_leaves_a_trace(self):
        d = Path(tempfile.mkdtemp())
        code = ("import sys, faulthandler; sys.path.insert(0, %r)\n"
                "from biome.runtime import LogFile\n"
                "LogFile(%r).open()\n"
                "faulthandler._sigsegv()\n") % (str(Path(__file__).resolve().parents[1]), str(d))
        subprocess.run([sys.executable, "-c", code], capture_output=True, timeout=30)
        self.assertIn("Fatal Python error", (d / "crash.log").read_text())


class WatchdogTests(unittest.TestCase):
    def start_biome(self):
        """A stand-in for BIOME: starts a long 'scsynth' (sleep) and the watchdog, prints
        the 'scsynth' process id, then waits."""
        code = ("import subprocess, sys, os, time\n"
                "s = subprocess.Popen(['sleep', '60'])\n"
                "subprocess.Popen([sys.executable, %r, str(os.getpid()), str(s.pid)])\n"
                "print(s.pid, flush=True)\n"
                "time.sleep(60)\n") % str(WATCHDOG)
        biome = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True)
        scsynth = int(biome.stdout.readline())
        return biome, scsynth

    def wait_gone(self, pid, timeout=5.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                os.waitpid(pid, os.WNOHANG)
            except ChildProcessError:
                pass
            if not alive(pid) or Path(f"/proc/{pid}/stat").exists() and \
                    Path(f"/proc/{pid}/stat").read_text().split()[2] == "Z":
                return True
            time.sleep(0.1)
        return False

    def test_scsynth_stops_when_biome_is_force_killed(self):
        biome, scsynth = self.start_biome()
        time.sleep(1.0)
        self.assertTrue(alive(scsynth))
        biome.send_signal(signal.SIGKILL)
        biome.wait()
        self.assertTrue(self.wait_gone(scsynth), "orphaned scsynth kept running")

    def test_scsynth_is_left_alone_while_biome_runs(self):
        biome, scsynth = self.start_biome()
        try:
            time.sleep(1.5)
            self.assertTrue(alive(scsynth))
        finally:
            os.kill(scsynth, signal.SIGKILL)
            biome.kill()
            biome.wait()

    def test_engine_config_turns_it_on(self):
        self.assertTrue(load_config(use_user_settings=False)["engine"]["watchdog"])


class LightsClearedOnConnectTests(unittest.TestCase):
    def test_every_light_is_set_on_connect_unlit_ones_to_off(self):
        backend = FakeBackend(ROY_INPUTS, ROY_OUTPUTS)
        midi = MidiManager(backend=backend, profiles=load_profiles())
        midi.poll(force=True)
        s = PlaySession(FakeEngine(), midi, build_parameters(TestVoice, -18.0),
                        load_mapping("test_voice"), TestVoice)
        for e in midi.drain():
            s.handle(e)
        s.flush_leds()
        for device, port in (("Launchpad Pro MK3", "Launchpad Pro MK3 LPProMK3 MIDI"),
                             ("Launch Control XL 3", "LCXL3 2 DAW In")):
            driver = midi.driver(device)
            every = set(driver.all_led_indices())
            self.assertGreater(len(every), 20)
            sent = s._led_sent[device]
            self.assertEqual(set(sent) & every, every, f"{device}: every light set")
            self.assertTrue(all(v is not None for v in sent.values()))
            self.assertIn((0, 0, 0), sent.values(), f"{device}: unlit ones cleared")

    def test_launchpad_indices_are_its_pads_and_buttons(self):
        midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        midi.poll(force=True)
        lpp = set(midi.driver("Launchpad Pro MK3").all_led_indices())
        self.assertTrue({11, 18, 81, 88} <= lpp, "the four corner pads")
        self.assertIn(90, lpp, "Shift")


class GigModeTests(unittest.TestCase):
    def test_updates_off_means_no_check(self):
        d = Path(tempfile.mkdtemp())
        config = load_config(use_user_settings=False)
        config["updates"]["enabled"] = False
        u = Updater(config, d / "settings.json", code_dir=d)
        self.assertFalse(u.enabled)
        self.assertFalse(u.check())
        self.assertFalse(u.go_back())

    def test_on_by_default(self):
        config = load_config(use_user_settings=False)
        self.assertTrue(config["updates"]["enabled"])


if __name__ == "__main__":
    unittest.main()
