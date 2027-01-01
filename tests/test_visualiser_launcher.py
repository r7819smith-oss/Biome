"""The Show visuals button's launcher (0.10.40a2): starts only on request, never blocks, stops
only a visualiser, and the phone page can use it."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from biome.config import load_config
from biome.core.control import ControlThread
from biome.hal.controllers import load_profiles
from biome.hal.midi import MidiManager
from biome.visualiser.launcher import COOLDOWN_S, VisualiserLauncher
from biome.web.server import WebRemote
from test_gui import wait_for
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_session import FakeEngine


class FakeProc:
    def __init__(self):
        self.alive = True
        self.terminated = 0

    def poll(self):
        return None if self.alive else 0

    def terminate(self):
        self.terminated += 1
        self.alive = False


class Launcher(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pidfile = Path(self.tmp.name) / "visuals.pid"
        self.now = [100.0]
        self.dsp = [20.0]
        self.calls = []
        self.procs = []

        def spawn(cmd, **kw):
            self.calls.append((cmd, kw))
            p = FakeProc()
            self.procs.append(p)
            return p
        self.l = VisualiserLauncher(dsp=lambda: self.dsp[0], log_path=Path(self.tmp.name) / "v.log",
                                    log=lambda t: None, clock=lambda: self.now[0], spawn=spawn,
                                    pidfile=self.pidfile)

    def tearDown(self):
        self.tmp.cleanup()

    def test_brightness_steps_and_is_remembered(self):
        saved = {}
        self.l.save = lambda k, v: saved.__setitem__(k, v)
        self.assertEqual(self.l.brightness, "normal")
        self.l.step_brightness()
        self.assertEqual((self.l.brightness, saved["brightness"]), ("bright", "bright"))
        self.l.step_brightness()
        self.l.step_brightness()
        self.assertEqual(self.l.brightness, "normal")
        self.l.set_brightness("bogus")
        self.assertEqual(self.l.brightness, "normal")
        self.assertEqual(VisualiserLauncher(dsp=lambda: 1.0, log_path=Path(self.tmp.name) / "v.log", log=lambda t: None,
                                            brightness="brighter").brightness, "brighter")

    def test_gig_preset_sets_four_things_and_undoes(self):
        from biome.visualiser.launcher import GIG
        saved = {}
        self.l.save = lambda k, v: saved.__setitem__(k, v)
        self.l.set_look("characters")
        self.l.set_busy("low")
        self.l.set_intensity("soft")
        self.l.set_threads("off")
        self.assertFalse(self.l.gig)
        self.l.toggle_gig()
        self.assertTrue(self.l.gig)
        self.assertEqual(self.l.settings(), GIG)
        self.assertEqual((saved["look"], saved["busy"], saved["intensity"], saved["threads"]), GIG)
        self.assertEqual(saved["before"], "characters|low|soft|off|normal")
        self.assertEqual(self.l.brightness, "bright")                  # 0.12.0a5: the preset lifts the picture too
        self.l.toggle_gig()                                   # tap again: back to what it was
        self.assertEqual(self.l.settings(), ("characters", "low", "soft", "off"))
        self.assertEqual(self.l.brightness, "normal")                   # and puts it back
        self.assertFalse(self.l.gig)

    def test_gig_undo_after_restart_uses_the_remembered_settings(self):
        l2 = VisualiserLauncher(dsp=lambda: 10.0, log_path=Path(self.tmp.name) / "v.log", log=lambda t: None,
                                look="tide", busy="normal", intensity="strong", threads="on",
                                before="light|high|soft|off|brighter", brightness="bright")
        self.assertTrue(l2.gig)
        l2.toggle_gig()
        self.assertEqual(l2.settings(), ("light", "high", "soft", "off"))
        self.assertEqual(l2.brightness, "brighter")

    def test_gig_undo_without_a_memory_goes_to_the_defaults(self):
        self.l.toggle_gig()
        self.l.before = ()
        self.l.toggle_gig()
        self.assertEqual(self.l.settings(), ("light", "normal", "normal", "on"))

    def test_starts_once_with_auto_and_does_not_wait(self):
        self.assertEqual(self.l.status(), "off")
        self.l.start()
        cmd, kw = self.calls[0]
        self.assertEqual(cmd[1:], ["-m", "biome.visualiser", "--auto"])
        self.assertEqual(self.l.status(), "on")
        self.now[0] += COOLDOWN_S + 1
        self.assertIn("already", self.l.start())
        self.assertEqual(len(self.calls), 1)

    def test_nothing_starts_by_itself(self):
        self.l.status()
        self.l.close()
        self.assertEqual(self.calls, [])

    def test_cooldown_and_busy_refusal(self):
        self.dsp[0] = 55.0
        self.assertIn("above", self.l.start())
        self.assertEqual(self.calls, [])
        self.assertIn("wait", self.l.start())               # a second tap straight away
        self.now[0] += COOLDOWN_S + 1
        self.dsp[0] = 30.0
        self.l.start()
        self.assertEqual(len(self.calls), 1)

    def test_stop_and_toggle_and_close(self):
        self.l.start()
        self.l.toggle()                                      # it is on: stops
        self.assertEqual(self.procs[0].terminated, 1)
        self.assertEqual(self.l.status(), "off")
        self.now[0] += COOLDOWN_S + 1
        self.l.toggle()                                      # off: starts again
        self.assertEqual(len(self.calls), 2)
        self.l.close()                                       # BIOME quitting leaves it running (it waits and reconnects)
        self.assertEqual(self.procs[1].terminated, 0)
        self.assertTrue(self.procs[1].alive)
        self.assertTrue(self.calls[1][1].get("start_new_session"))

    def test_a_dead_visualiser_just_reads_off(self):
        self.l.start()
        self.procs[0].alive = False
        self.assertEqual(self.l.status(), "off")
        self.assertEqual(len(self.calls), 1)                 # never restarted by itself

    def test_spawn_failure_is_a_message_not_an_error(self):
        def boom(*a, **k):
            raise OSError(2, "no such file")
        self.l.spawn = boom
        self.assertIn("could not start", self.l.start())
        self.assertEqual(self.l.status(), "off")

    def test_stops_a_visualiser_started_by_hand_but_nothing_else(self):
        env = dict(os.environ)
        real = subprocess.Popen(["bash", "-c", 'exec -a "python -m biome.visualiser" sleep 30'], env=env)
        other = subprocess.Popen(["sleep", "30"])
        try:
            self.pidfile.write_text(str(real.pid))
            self.assertEqual(self.l.status(), "on")
            self.l.stop()
            real.wait(timeout=5)
            self.assertIsNotNone(real.poll())
            self.pidfile.write_text(str(other.pid))           # a stale pid file naming another program
            self.l._checked = (-1e9, "off")
            self.assertEqual(self.l.status(), "off")
            self.assertIn("not running", self.l.stop())
            self.assertIsNone(other.poll())                   # untouched
        finally:
            for p in (real, other):
                if p.poll() is None:
                    p.kill()


class OnTheSystemPage(unittest.TestCase):
    def test_button_starts_and_stops_and_reads_the_state(self):
        from PySide6.QtWidgets import QApplication
        from biome.ui.system import SystemPage
        QApplication.instance() or QApplication([])

        class Fake:
            on = False
            look = "tide"
            busy = "normal"
            intensity = "normal"
            threads = "on"
            gig = False
            brightness = "normal"

            def status(self):
                return "on" if self.on else "off"

            def toggle(self):
                self.on = not self.on
        fake = Fake()
        c = type("C", (), {"command": lambda *a: None,
                           "snapshot": lambda self: type("S", (), {"params": ()})()})()
        page = SystemPage(c, visuals=fake)
        self.assertFalse(page.visuals_button.isHidden())
        self.assertEqual(page.visuals_button.text, "Show visuals")
        page._visuals_tapped()
        self.assertEqual(page.visuals_button.text, "Stop visuals")
        page._visuals_tapped()
        self.assertEqual(page.visuals_button.text, "Show visuals")
        self.assertTrue(SystemPage(c).visuals_button.isHidden(), "no launcher: no button")


class OnThePage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = ControlThread(load_config(use_user_settings=False), engine=FakeEngine(),
                              midi=MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                                               profiles=load_profiles()))
        cls.c.start()
        assert wait_for(lambda: cls.c.snapshot().instrument_id, 4)

    @classmethod
    def tearDownClass(cls):
        cls.c.stop()

    def test_state_and_commands(self):
        class Fake:
            look = "tide"
            busy = "normal"
            intensity = "normal"
            threads = "on"
            gig = False
            brightness = "normal"

            def __init__(self):
                self.calls = []

            def status(self):
                return "off"

            def start(self):
                self.calls.append("start")

            def stop(self):
                self.calls.append("stop")

            def toggle_gig(self):
                self.calls.append("gig")
        fake = Fake()
        r = WebRemote(self.c, port=0, code="246810", log=lambda t: None, visuals=fake)
        self.assertEqual(r.state()["visuals"], "off")
        self.assertTrue(r.command("visuals_start", []))
        self.assertTrue(r.command("visuals_stop", []))
        self.assertFalse(r.command("visuals_start", ["x"]))
        self.assertTrue(r.command("visuals_gig", []))
        self.assertFalse(r.command("visuals_gig", ["x"]))
        self.assertIs(r.state()["visuals_gig"], False)
        self.assertEqual(r.state()["visuals_brightness"], "normal")
        self.assertFalse(r.command("visuals_brightness", ["dazzling"]))
        self.assertEqual(fake.calls, ["start", "stop", "gig"])
        bare = WebRemote(self.c, port=0, code="246810", log=lambda t: None)
        self.assertEqual(bare.state()["visuals"], "unavailable")
        self.assertFalse(bare.command("visuals_start", []))


if __name__ == "__main__":
    unittest.main()
