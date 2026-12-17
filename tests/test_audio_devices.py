"""The audio output chooser and following the Mac's sound setting (milestone AO-A)."""

import os
import struct
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from biome.engine.server import build_command
from biome.hal import audio_devices as ad
from test_session import FakeEngine


class FakeCoreAudio:
    """Answers like Core Audio for a Mac mini: built-in input and output, HDMI, and
    the UMC22 as two devices with a trailing space in the name."""

    def __init__(self):
        self.devs = {10: ("Built-in Input", 1, 0), 11: ("Built-in Output", 0, 1),
                     12: ("HDMI", 0, 1), 13: ("USB Audio CODEC ", 1, 0),
                     14: ("USB Audio CODEC ", 0, 1)}
        self.default_in, self.default_out = 10, 12
        self.rates = {}                      # device id -> nominal rate, when a test sets one

    def data(self, obj, selector, scope=ad.GLOBAL):
        if selector == ad.NOMINAL_RATE and obj in self.rates:
            return struct.pack("<d", self.rates[obj])
        if obj == ad.SYSTEM_OBJECT:
            ids = {ad.DEVICES: list(self.devs), ad.DEFAULT_IN: [self.default_in],
                   ad.DEFAULT_OUT: [self.default_out]}[selector]
            return struct.pack(f"<{len(ids)}I", *ids)
        if selector == ad.NAME:
            return self.devs[obj][0].encode() + b"\0"
        return b""

    def size(self, obj, selector, scope=ad.GLOBAL):
        if selector == ad.STREAMS:
            name, ins, outs = self.devs[obj]
            return 8 * (ins if scope == ad.INPUT else outs)
        return len(self.data(obj, selector, scope))


class DeviceListTests(unittest.TestCase):
    def test_lists_devices_and_defaults_with_exact_names(self):
        api = FakeCoreAudio()
        devs = ad.devices(api)
        self.assertEqual([d.name for d in devs if d.outputs],
                         ["Built-in Output", "HDMI", "USB Audio CODEC "])
        self.assertEqual([d.name for d in devs if d.inputs], ["Built-in Input", "USB Audio CODEC "])
        self.assertEqual(devs[3].label, "USB Audio CODEC")
        self.assertEqual(ad.defaults(api), ("Built-in Input", "HDMI"))

    def test_nothing_off_the_mac(self):
        with mock.patch.object(ad.sys, "platform", "linux"):
            self.assertEqual(ad.devices(), [])
            self.assertEqual(ad.defaults(), (None, None))

    def test_four_character_codes(self):
        self.assertEqual(ad.DEFAULT_OUT, 0x644F7574)          # 'dOut'
        self.assertEqual(ad.DEVICES, 0x64657623)              # 'dev#'


class CommandTests(unittest.TestCase):
    def setUp(self):
        from biome.config import load_config
        self.config = load_config(use_user_settings=False)

    def test_separate_input_and_output(self):
        cmd = build_command(Path("scsynth"), self.config, ("USB Audio CODEC ", "Built-in Output"))
        i = cmd.index("-H")
        self.assertEqual(cmd[i + 1:i + 3], ["USB Audio CODEC ", "Built-in Output"])

    def test_both_names_even_when_the_same_and_none_by_default(self):
        # A USB interface shows up as two devices with one name (input half, output half)
        cmd = build_command(Path("scsynth"), self.config, ("USB Audio CODEC", "USB Audio CODEC"))
        self.assertEqual(cmd[cmd.index("-H") + 1:], ["USB Audio CODEC", "USB Audio CODEC"])
        self.assertNotIn("-H", build_command(Path("scsynth"), self.config, None))


class ServerEngine(FakeEngine):
    def __init__(self, device):
        super().__init__()
        self.device = device
        self.server = type("S", (), {"running": True, "stop": lambda s: None,
                                     "sample_rate": 48000.0})()
        self.stopped = False

    def stop(self, fade_s=0.5):
        self.stopped = True


class FollowTests(unittest.TestCase):
    def setUp(self):
        from biome.config import load_config
        from biome.core.control import ControlThread
        from biome.hal.midi import MidiManager
        from test_midi import FakeBackend
        self.api = FakeCoreAudio()
        self.patch = mock.patch.object(ad, "_api", lambda: self.api)
        self.patch.start()
        tmp = Path(tempfile.mkdtemp())
        self.env = mock.patch.dict(os.environ, {"BIOME_SETTINGS": str(tmp / "s.json"),
                                                "BIOME_SAMPLES": str(tmp / "samples")})
        self.env.start()
        self.engines = []
        config = load_config()
        config["presets"]["user_dir"] = str(tmp / "presets")

        self.fail_with = None
        self.fail_once = None
        self.fail_times = 0                                 # a device still waking up: the first n tries fail
        self.tries = 0

        def factory():
            device = self.c._device_for_start()
            if self.fail_times and device == self.fail_for:
                self.tries += 1
                if self.tries <= self.fail_times:
                    raise RuntimeError("audio server stopped while starting")
            if self.fail_once and device == self.fail_once:
                self.fail_once = None                       # a busy device: only the first try fails
                raise RuntimeError("audio server stopped while starting")
            if self.fail_with == "everything" or (self.fail_with and device == self.fail_with):
                raise RuntimeError("could not initialize audio")
            engine = ServerEngine(device)
            self.engines.append(engine)
            return engine
        self.c = ControlThread(config, midi=MidiManager(backend=FakeBackend([], []),
                                                        poll_interval=60),
                               engine_factory=factory)
        self.c.DEVICE_POLL_S = 0.05
        self.c.START_RETRY_WAIT_S = 0.0
        self.c.start()
        self.assertTrue(self.until(lambda: self.engines))

    def tearDown(self):
        self.c.stop()
        self.patch.stop()
        self.env.stop()

    def until(self, predicate, timeout=3.0):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            if predicate():
                return True
            time.sleep(0.02)
        return False

    def test_follows_the_macs_default_output(self):
        self.assertIsNone(self.engines[0].device)               # the Mac's defaults
        self.assertTrue(self.until(lambda: self.c.snapshot().outputs ==
                                   ("Built-in Output", "HDMI", "USB Audio CODEC ")))
        self.assertEqual(self.c.snapshot().output_now, "HDMI")
        self.api.default_out = 11                                # headphones chosen on the Mac
        self.assertTrue(self.until(lambda: len(self.engines) == 2))
        self.assertTrue(self.engines[0].stopped)
        self.assertTrue(self.until(lambda: self.c.snapshot().output_now == "Built-in Output"))
        self.assertTrue(any("now Built-in Output" in m for m in self.c.snapshot().messages))

    def test_chosen_output_is_used_saved_and_kept(self):
        self.c.command("audio_output", "USB Audio CODEC ")
        self.assertTrue(self.until(lambda: len(self.engines) == 2))
        self.assertEqual(self.engines[1].device, ("Built-in Input", "USB Audio CODEC "))
        settings = Path(os.environ["BIOME_SETTINGS"])
        self.assertTrue(self.until(lambda: settings.exists() and
                                   '"output_device": "USB Audio CODEC "' in settings.read_text()))
        self.api.default_out = 11                                # the Mac changes: BIOME stays
        time.sleep(0.4)
        self.assertEqual(len(self.engines), 2)
        self.c.command("audio_output", None)                     # back to the Mac's setting
        self.assertTrue(self.until(lambda: len(self.engines) == 3))
        self.assertIsNone(self.engines[2].device)

    def test_a_device_that_goes_away_is_reported_and_reopened_when_it_returns(self):
        """0.10.1a2 (Roy: the USB interface went quiet after idling): a device BIOME uses
        that vanishes from the Mac is flagged, and the sound reopens when it is back."""
        self.c.command("audio_output", "USB Audio CODEC ")
        self.assertTrue(self.until(lambda: len(self.engines) == 2))
        gone = self.api.devs.pop(14)
        self.assertTrue(self.until(lambda: "not on this Mac" in self.c.snapshot().audio_lost))
        self.assertEqual(len(self.engines), 2)                  # not restarted while it is gone
        self.api.devs[14] = gone
        self.assertTrue(self.until(lambda: len(self.engines) == 3))
        self.assertTrue(self.until(lambda: self.c.snapshot().audio_lost == ""))
        self.assertTrue(any("device is back" in m for m in self.c.snapshot().messages))

    def test_a_changed_sample_rate_reopens_the_sound_once(self):
        self.c.command("audio_output", "USB Audio CODEC ")
        self.assertTrue(self.until(lambda: len(self.engines) == 2))
        self.api.rates[14] = 48000.0
        time.sleep(0.3)
        self.assertEqual(len(self.engines), 2)                  # steady: nothing happens
        self.api.rates[14] = 44100.0                            # the interface changed its rate
        self.assertTrue(self.until(lambda: len(self.engines) == 3))
        time.sleep(0.3)
        self.assertEqual(len(self.engines), 3)                  # and only once

    def test_reopen_audio_restarts_the_server_in_one_tap(self):
        self.c.command("restart_audio")
        self.assertTrue(self.until(lambda: len(self.engines) == 2))
        self.assertTrue(self.engines[0].stopped)

    def test_a_missing_chosen_output_falls_back(self):
        self.c.command("audio_output", "Studio Monitor")
        self.assertTrue(self.until(lambda: len(self.engines) == 2))
        self.assertIsNone(self.engines[1].device)
        self.assertTrue(self.until(lambda: any("not connected" in m
                                               for m in self.c.snapshot().messages)))

    def test_chosen_input_with_the_macs_output(self):
        """SD-A: the UMC22 or the mini's own line in, whichever the Mac's setting says."""
        self.assertTrue(self.until(lambda: self.c.snapshot().inputs ==
                                   ("Built-in Input", "USB Audio CODEC ")))
        self.assertEqual(self.c.snapshot().input_now, "Built-in Input")
        self.c.command("audio_input", "USB Audio CODEC ")
        self.assertTrue(self.until(lambda: len(self.engines) == 2))
        self.assertEqual(self.engines[1].device, ("USB Audio CODEC ", "HDMI"))
        self.assertTrue(self.until(lambda: self.c.snapshot().input_now == "USB Audio CODEC"))
        self.api.default_out = 11                                # output still follows the Mac
        self.assertTrue(self.until(lambda: len(self.engines) == 3))
        self.assertEqual(self.engines[2].device, ("USB Audio CODEC ", "Built-in Output"))
        self.api.default_in = 13                                 # input chosen: not followed
        time.sleep(0.4)
        self.assertEqual(len(self.engines), 3)
        self.c.command("audio_input", None)
        self.assertTrue(self.until(lambda: len(self.engines) == 4))
        self.assertIsNone(self.engines[3].device)

    def test_follows_the_macs_default_input(self):
        self.api.default_in = 13
        self.assertTrue(self.until(lambda: len(self.engines) == 2))
        self.assertTrue(self.until(lambda: any("input is now USB Audio CODEC" in m
                                               for m in self.c.snapshot().messages)))

    def test_devices_that_cannot_start_fall_back_and_can_be_changed_back(self):
        """Roy, 2026-12-05: audio went off after changing Sound in/out on the mini."""
        self.fail_with = ("USB Audio CODEC ", "HDMI")
        self.c.command("audio_input", "USB Audio CODEC ")
        self.assertTrue(self.until(lambda: self.c.snapshot().audio == "running"
                                   and len(self.engines) >= 2))
        self.assertIsNone(self.engines[-1].device, "nothing worked before: the Mac's setting")
        self.assertTrue(self.until(lambda: any("Back to the Mac's sound setting" in m
                                               for m in self.c.snapshot().messages)))
        self.assertEqual(self.c.input_choice, "USB Audio CODEC ", "the choice is kept")
        self.fail_with = "everything"
        self.c.command("audio_output", "Built-in Output")
        self.assertTrue(self.until(lambda: self.c.snapshot().audio == "failed"))
        self.fail_with = None
        self.c.command("audio_output", None)                     # choosing again brings it back
        self.assertTrue(self.until(lambda: self.c.snapshot().audio == "running"))
        self.assertEqual(self.engines[-1].device, ("USB Audio CODEC ", "HDMI"))

    def test_a_busy_device_is_tried_once_more_before_falling_back(self):
        """0.10.1a9 (Roy's log): the USB interface failed the first start, then worked."""
        self.fail_once = ("USB Audio CODEC ", "HDMI")
        self.c.command("audio_input", "USB Audio CODEC ")
        self.assertTrue(self.until(lambda: self.engines[-1].device == ("USB Audio CODEC ", "HDMI")))
        self.assertFalse(any("Back to" in m for m in self.c.snapshot().messages), "no fall back")
        self.assertTrue(self.until(lambda: any("try 2 of 3" in m
                                               for m in self.c.snapshot().messages)))

    def test_a_waking_device_gets_three_tries_then_the_fallback_then_tries_again(self):
        """0.10.1a15 (Roy: he clicked through the Sound in/out choices a few times to wake the USB codec)."""
        self.fail_for = ("USB Audio CODEC ", "HDMI")
        self.fail_times = 2                                          # the third try works
        self.c.command("audio_input", "USB Audio CODEC ")
        self.assertTrue(self.until(lambda: self.engines[-1].device == self.fail_for))
        self.assertFalse(any("Back to" in m for m in self.c.snapshot().messages))
        self.assertTrue(any("try 3 of 3" in m for m in self.c.snapshot().messages))
        self.c._last_good = None                                     # (the Mac's own setting is the way back)
        self.tries, self.fail_times = 0, 99                          # now it never wakes: three tries, then the Mac's setting
        self.c.command("audio_input", None)
        self.c.command("audio_input", "USB Audio CODEC ")
        self.assertTrue(self.until(lambda: any("Back to" in m for m in self.c.snapshot().messages)))
        self.assertTrue(self.until(lambda: self.engines[-1].device is None))
        self.c.FALLBACK_RETRY_S = 0.0                                # the chosen devices are tried again later
        self.fail_times = 0
        self.assertTrue(self.until(lambda: self.engines[-1].device == self.fail_for, 6.0))
        self.assertTrue(self.until(lambda: any("Trying the chosen sound devices again" in m
                                               for m in self.c.snapshot().messages)))

    def test_the_panic_command_reopens_the_audio_on_the_chosen_devices(self):
        """0.10.1a16: one deliberate action restarts the server, even from the Mac's fallback setting."""
        self.c.command("audio_output", "USB Audio CODEC ")
        self.assertTrue(self.until(lambda: len(self.engines) == 2))
        self.c.command("panic_audio")
        self.assertTrue(self.until(lambda: len(self.engines) == 3))
        self.assertTrue(self.engines[1].stopped)
        self.assertEqual(self.engines[2].device, ("Built-in Input", "USB Audio CODEC "))
        self.assertTrue(self.until(lambda: any("panic button" in m for m in self.c.snapshot().messages)))

    def test_a_bigger_audio_buffer_is_saved_and_reopens_the_audio(self):
        """0.10.1a18 (Roy: cut-outs): the hardware buffer can be raised from the System page."""
        self.assertEqual(self.c.snapshot().audio_buffer, 256)
        self.c.command("audio_buffer", 512)
        self.assertTrue(self.until(lambda: len(self.engines) == 2))
        self.assertEqual(self.c.config["audio"]["hardware_buffer_size"], 512, "the next start uses it")
        self.assertEqual(self.c.snapshot().audio_buffer, 512)
        settings = Path(os.environ["BIOME_SETTINGS"])
        self.assertTrue(self.until(lambda: settings.exists() and '"hardware_buffer_size": 512' in settings.read_text()))
        self.c.command("audio_buffer", 512)                      # the same again: nothing happens
        self.c.command("audio_buffer", 77)                       # not a choice: ignored
        time.sleep(0.4)
        self.assertEqual(len(self.engines), 2)
        self.c.command("audio_buffer", 0)                        # 0.10.1a26: the card's own buffer (no -Z)
        self.assertTrue(self.until(lambda: self.c.snapshot().audio_buffer == 0))
        from biome.engine.server import build_command
        self.assertNotIn("-Z", build_command(Path("scsynth"), self.c.config))

    def test_choosing_what_the_mac_already_uses_opens_it_the_macs_way(self):
        """0.10.1a21 (Roy's a20 log): naming the UMC22 failed every time, the Mac's own setting ran fine."""
        self.api.default_in, self.api.default_out = 13, 14
        self.c.command("audio_input", "USB Audio CODEC ")
        self.c.command("audio_output", "USB Audio CODEC ")
        self.assertTrue(self.until(lambda: any("opening it directly" in m for m in self.c.snapshot().messages)))
        self.assertTrue(self.until(lambda: self.engines[-1].device is None))

    def test_the_chosen_devices_are_retried_once_after_a_fallback(self):
        """0.10.1a21: a working fallback is not cut again and again by retries."""
        self.assertEqual(self.c.FALLBACK_TRIES, 1)

    def test_a_failed_start_names_a_card_left_at_the_wrong_rate(self):
        """0.10.1a23 (Roy: the UMC22 had moved to 44.1 kHz and the start failed with no hint)."""
        self.api.rates[13] = self.api.rates[14] = 44100.0
        self.fail_with = ("USB Audio CODEC ", "HDMI")
        self.c.command("audio_input", "USB Audio CODEC ")
        self.assertTrue(self.until(lambda: "44.1 kHz" in self.c.snapshot().audio_warning))

    def test_switching_line_in_on_logs_the_inputs_rate_and_warns_on_a_mismatch(self):
        """0.10.1a25 (Roy: the line in is distorted when first switched on)."""
        self.api.rates[13] = 44100.0
        self.c.command("audio_input", "USB Audio CODEC ")
        self.assertTrue(self.until(lambda: len(self.engines) == 2))
        self.c.session.line_in_on()
        self.assertTrue(self.until(lambda: any("Line in on: input USB Audio CODEC is set to 44.1 kHz" in m
                                               for m in self.c.snapshot().messages)))

    def test_a_flapping_device_is_not_reopened_forever(self):
        """0.10.1a20 (Roy: the UMC22 kept dropping out and switching at start-up): three automatic reopens, then
        BIOME leaves it alone and says so; Reopen audio still works. Every reopen is in the diagnostics."""
        self.c.command("audio_output", "USB Audio CODEC ")
        self.assertTrue(self.until(lambda: len(self.engines) == 2))
        before = len(self.engines)
        for _ in range(5):
            gone = self.api.devs.pop(14)
            self.assertTrue(self.until(lambda: "not on this Mac" in self.c.snapshot().audio_lost))
            self.api.devs[14] = gone
            time.sleep(0.4)
        self.assertTrue(self.until(lambda: any("keep changing" in m for m in self.c.snapshot().messages)))
        self.assertEqual(len(self.engines) - before, 3, "three automatic reopens, then it stopped")
        self.c.command("panic_audio")                            # a deliberate one still works
        self.assertTrue(self.until(lambda: len(self.engines) - before == 4))
        report = self.c.diag.report()
        self.assertIn("Audio reopens:", report)
        self.assertIn("device is back", report)
        self.assertIn("Audio buffer", report)

    def test_a_failing_pair_goes_back_to_the_last_one_that_worked(self):
        """Roy's mini, 2026-12-05: Built-in Input + Built-in Output worked, then the
        UMC22's input with the built-in output stopped scsynth ("could not initialize
        audio")."""
        self.c.command("audio_output", "Built-in Output")
        self.c.command("audio_input", "Built-in Input")
        self.assertTrue(self.until(lambda: self.engines[-1].device == ("Built-in Input", "Built-in Output")))
        self.fail_with = ("USB Audio CODEC ", "Built-in Output")
        self.c.command("audio_input", "USB Audio CODEC ")
        self.assertTrue(self.until(lambda: any("Back to Built-in Input and Built-in Output" in m
                                               for m in self.c.snapshot().messages)))
        self.assertEqual(self.engines[-1].device, ("Built-in Input", "Built-in Output"))
        self.assertEqual(self.c.snapshot().audio, "running")

    def test_each_start_logs_the_devices_and_rate(self):
        """Roy, 2026-12-05: the input was fuzzy until a restart; the log now shows
        what the audio ran on."""
        self.assertTrue(self.until(lambda: any("Audio running: the Mac's sound setting, 48 kHz"
                                               in m for m in self.c.snapshot().messages)))
        self.c.command("audio_output", "Built-in Output")
        self.assertTrue(self.until(lambda: any(
            "Audio running: Built-in Input in, Built-in Output out, 48 kHz" in m
            for m in self.c.snapshot().messages)))


if __name__ == "__main__":
    unittest.main()


class RateWarningTests(unittest.TestCase):
    def test_warns_on_mismatch_or_wrong_rate(self):
        from biome.hal.audio_devices import rate_warning
        self.assertEqual(rate_warning({"A": 48000.0, "B": 48000.0}, 48000), "")
        self.assertEqual(rate_warning({}, 48000), "")
        self.assertIn("different rates", rate_warning({"A": 44100.0, "B": 48000.0}, 48000))
        self.assertIn("44.1 kHz, not 48 kHz", rate_warning({"A": 44100.0, "B": 44100.0}, 48000))
