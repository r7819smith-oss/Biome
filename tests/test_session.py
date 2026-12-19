"""Milestones 0D and 1A: parameters, mappings, play session with the test voice instrument
and LED output, with fake hardware. The 0D behaviour tests are unchanged in 1A."""

import unittest

import mido

from biome.core.parameters import Parameter, build_parameters
from biome.core.session import SHARED_ACTIONS, PlaySession, SoftTakeover
from legacy_lcxl import legacy_mapping as load_mapping
from biome.instruments.test_voice import TestVoice, note_to_hz
from biome.hal.controllers import load_profiles, make_driver
from biome.hal.events import ControlEvent
from biome.hal.midi import MidiManager
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend

LPP = "Launchpad Pro MK3"
LCX = "Launch Control XL 3"
LPP_PORT = "Launchpad Pro MK3 LPProMK3 MIDI"
LCX_OUT = "LCXL3 2 DAW In"


class FakeEngine:
    def __init__(self):
        self.calls = []
        self.muted = False
        self.master_db = -18.0
        self._next = 1000

    def note_on(self, params):
        self._next += 1
        self.calls.append(("on", self._next, dict(params)))
        return self._next

    def note_set(self, node, params):
        self.calls.append(("set", node, dict(params)))

    def note_off(self, node, release):
        self.calls.append(("off", node, release))

    def note_kill(self, node):
        self.calls.append(("kill", node))

    def synth_on(self, synthdef, params, at=0.0):
        self._next += 1
        self.calls.append(("synth_on", self._next, synthdef, dict(params)))
        self.starts_at = getattr(self, "starts_at", {})
        self.starts_at[self._next] = at
        return self._next

    def synth_set(self, node, params):
        self.calls.append(("synth_set", node, dict(params)))

    def synth_release(self, node, release):
        self.calls.append(("synth_release", node, release))

    # PRISM's band synths (0.10.1a3)
    def prism_slot_take(self):
        return 0

    def prism_slot_buses(self, slot):
        return 100 + 32 * slot, 66 + slot

    def prism_band_on(self, slot, band, params):
        self._next += 1
        self.calls.append(("prism_band_on", self._next, band, dict(params)))
        return self._next

    def prism_band_set(self, node, params):
        self.calls.append(("prism_band_set", node, dict(params)))

    def prism_band_run(self, node, run):
        self.calls.append(("prism_band_run", node, bool(run)))

    def prism_frz_on(self, slot, band, params, lite=False):
        self._next += 1
        self.calls.append(("prism_frz_on", self._next, band, dict(params), lite))
        return self._next

    def prism_frz_set(self, node, params):
        self.calls.append(("prism_frz_set", node, dict(params)))

    def prism_frz_run(self, node, run):
        self.calls.append(("prism_frz_run", node, bool(run)))

    def prism_frz_clear(self, slot, band):
        self.calls.append(("prism_frz_clear", slot, band))

    def prism_release(self, slot, nodes, delay):
        self.calls.append(("prism_release", slot, tuple(nodes), delay))

    def synth_kill(self, node, fade_s=0.25):
        self.calls.append(("synth_kill", node))

    def set_mute(self, muted):
        self.muted = muted

    def set_master_db(self, db):
        self.master_db = db
        return db

    def set_effects(self, values, glide=0.3):
        self.effects = dict(values)
        self.effects_glide = glide

    def set_input(self, gain_db, dry_db):
        self.input = (gain_db, dry_db)

    def stop(self, fade_s=0.5):
        self.calls.append(("stop",))

    def of(self, kind):
        return [c for c in self.calls if c[0] == kind]


def ev(device, kind, control, value=0, x=None, y=None):
    return ControlEvent(device, kind, control, value, x, y)


class ParameterTests(unittest.TestCase):
    def test_exponential_round_trip_and_clamp(self):
        p = Parameter("c", "Cutoff", 40.0, 12000.0, 1200.0, "exp", "Hz")
        self.assertAlmostEqual(p.from_normalized(p.normalized()), 1200.0)
        self.assertAlmostEqual(p.from_normalized(0.5), (40 * 12000) ** 0.5)
        p.set(99999)
        self.assertEqual(p.value, 12000.0)
        p.set(float("nan"))
        self.assertEqual(p.value, 1200.0)

    def test_step(self):
        p = Parameter("t", "Transpose", -24, 24, 0, step=1)
        p.set(3.4)
        self.assertEqual(p.value, 3)

    def test_test_voice_parameters_start_at_safe_defaults(self):
        reg = build_parameters(TestVoice, -18.0)
        self.assertEqual(reg.value("master.volume"), -18.0)
        self.assertLessEqual(reg.value("voice.level"), 0.2)


class SoftTakeoverTests(unittest.TestCase):
    def test_fader_acts_only_after_reaching_the_value(self):
        t = SoftTakeover(0.03)
        key = ("dev", 0, "p")
        self.assertFalse(t.move(key, 1.0, 0.5))     # fader at top, value in the middle
        self.assertFalse(t.move(key, 0.8, 0.5))
        self.assertTrue(t.move(key, 0.45, 0.5))     # crossed the value
        self.assertTrue(t.move(key, 0.9, 0.5))

    def test_close_enough_picks_up(self):
        t = SoftTakeover(0.03)
        self.assertTrue(t.move(("d", 0, "p"), 0.52, 0.5))

    def test_reset_on_disconnect(self):
        t = SoftTakeover(0.03)
        t.move(("d", 0, "p"), 0.5, 0.5)
        t.reset("d")
        self.assertFalse(t.move(("d", 0, "p"), 0.9, 0.5))


class LedProtocolTests(unittest.TestCase):
    def setUp(self):
        profiles = {p["name"]: p for p in load_profiles()}
        self.lpp = make_driver(profiles[LPP])
        self.lcx = make_driver(profiles[LCX])

    def test_launchpad_pro_indices(self):
        self.assertEqual(self.lpp.led_index("pad", 0, 7), 11)     # bottom-left
        self.assertEqual(self.lpp.led_index("pad", 7, 0), 88)     # top-right
        self.assertEqual(self.lpp.led_index("right_8"), 19)
        self.assertIsNone(self.lpp.led_index("nonexistent"))

    def test_launchpad_pro_rgb_sysex(self):
        [msg] = self.lpp.led_messages({11: (127, 0, 200)})
        # F0 00 20 29 02 0E 03 <type 03 = RGB> <index> <R> <G> <B> F7 (guide p.13-14)
        self.assertEqual(msg.bytes(), [0xF0, 0x00, 0x20, 0x29, 0x02, 0x0E, 0x03,
                                       0x03, 11, 127, 0, 127, 0xF7])

    def test_launchpad_splits_large_updates(self):
        msgs = self.lpp.led_messages({i: (1, 2, 3) for i in range(11, 89)})
        self.assertEqual(len(msgs), 2)

    def test_launch_control_indices_and_rgb_sysex(self):
        self.assertEqual(self.lcx.led_index("encoder", 0, 0), 13)
        self.assertEqual(self.lcx.led_index("encoder", 7, 2), 36)
        self.assertEqual(self.lcx.led_index("button_lower", 7), 52)
        [msg] = self.lcx.led_messages({13: (10, 20, 30)})
        # F0 00 20 29 02 15 01 53 <index> <R> <G> <B> F7 (guide p.12)
        self.assertEqual(msg.bytes(), [0xF0, 0x00, 0x20, 0x29, 0x02, 0x15, 0x01, 0x53,
                                       13, 10, 20, 30, 0xF7])


class MappingFileTests(unittest.TestCase):
    def test_every_mapped_control_exists(self):
        mapping = load_mapping()
        profiles = {p["name"]: make_driver(p) for p in load_profiles()}
        params = build_parameters(TestVoice)
        for a in mapping["encoders"]["assign"]:
            self.assertIn(a["parameter"], params)
            self.assertIsNotNone(profiles[a["device"]].led_index("encoder", a["strip"] - 1, a["row"] - 1))
        for a in mapping["faders"]["assign"]:
            self.assertIn(a["parameter"], params)
        for a in mapping["buttons"]["assign"]:
            self.assertIn(a["action"], SHARED_ACTIONS)
            strip = a["strip"] - 1 if "strip" in a else None
            self.assertIsNotNone(profiles[a["device"]].led_index(a["control"], strip), a)
        for name in mapping["pads"]["devices"]:
            self.assertIn(name, profiles)


class PlaySessionTests(unittest.TestCase):
    def setUp(self):
        self.now = 100.0
        self.backend = FakeBackend(ROY_INPUTS, ROY_OUTPUTS)
        self.midi = MidiManager(backend=self.backend, profiles=load_profiles())
        self.midi.poll(force=True)
        self.engine = FakeEngine()
        self.log = []
        self.s = PlaySession(self.engine, self.midi, build_parameters(TestVoice, -18.0), load_mapping(),
                             TestVoice, log=self.log.append, clock=lambda: self.now)
        self.s.encoder_glide_s = 0        # values change at once here; glides: test_mycelium
        self.voice = self.s.instrument
        for e in self.midi.drain():
            self.s.handle(e)

    def press(self, x, y, velocity=100):
        self.s.handle(ev(LPP, "press", "pad", velocity, x, y))

    def test_pad_plays_its_pitch_and_release_fades(self):
        self.press(0, 7, 127)                       # bottom-left = base note 36
        [(_, node, params)] = self.engine.of("on")
        self.assertAlmostEqual(params["freq"], note_to_hz(36))
        self.assertAlmostEqual(params["amp"], 0.12)
        self.press(1, 6)                             # one right, one up: 36 + 1 + 5
        self.assertAlmostEqual(self.engine.of("on")[1][2]["freq"], note_to_hz(42))
        self.s.handle(ev(LPP, "release", "pad", 0, 0, 7))
        self.assertEqual(self.engine.of("off"), [("off", node, 1.5)])

    def test_velocity_sets_level(self):
        self.press(0, 0, 1)
        self.assertLess(self.engine.of("on")[0][2]["amp"], 0.05)

    def test_voices_are_bounded(self):
        for x in range(8):
            self.now += 1
            self.press(x, 0)
        self.now += 1
        self.press(0, 1)
        self.assertEqual(len(self.voice.voices), 8)
        first_node = self.engine.of("on")[0][1]
        self.assertEqual(self.engine.of("off")[0][1], first_node, "oldest voice released")

    def test_release_tails_are_bounded_too(self):
        for i in range(40):                       # fast playing, long release tails
            self.now += 0.01
            self.press(i % 8, i // 8 % 8)
            self.s.handle(ev(LPP, "release", "pad", 0, i % 8, i // 8 % 8))
        sounding = len(self.voice.voices) + len(self.voice.releasing)
        self.assertLessEqual(sounding, self.voice.max_sounding)
        self.assertEqual(len(self.engine.of("kill")), 40 - self.voice.max_sounding)

    def test_finished_tails_are_not_killed(self):
        self.press(0, 0)
        self.s.handle(ev(LPP, "release", "pad", 0, 0, 0))
        self.now += 10                            # its release has long finished
        for x in range(8):
            self.press(x, 1)
        self.assertEqual(self.engine.of("kill"), [])

    def test_polyphonic_pressure_opens_one_filter_per_tick(self):
        self.press(2, 2)
        self.press(3, 3)
        for value in (20, 60, 127):
            self.s.handle(ev(LPP, "pressure", "pad", value, 2, 2))
        self.s.tick()
        sets = self.engine.of("set")
        self.assertEqual(len(sets), 1)
        self.assertAlmostEqual(sets[0][2]["cutoff"], 1200 * 2 ** 1.5)

    def test_channel_pressure_reaches_every_held_pad(self):
        self.press(2, 2)
        self.press(3, 3)
        self.s.handle(ev(LPP, "pressure", "pads", 64))
        self.s.tick()
        self.assertEqual(len(self.engine.of("set")), 2)

    def test_encoder_turn_changes_parameter_and_sounding_voices(self):
        self.press(0, 0)
        before = self.s.params.value("voice.cutoff")
        self.s.handle(ev(LCX, "turn", "encoder", 3, 0, 0))
        after = self.s.params.value("voice.cutoff")
        self.assertGreater(after, before)
        self.assertEqual(self.engine.of("set")[-1][2], {"cutoff": after})
        self.s.handle(ev(LCX, "turn", "encoder", -1000, 0, 0))
        self.assertGreater(self.s.params.value("voice.cutoff"), 1000, "a huge step is limited (2C)")
        for _ in range(200):
            self.s.handle(ev(LCX, "turn", "encoder", -63, 0, 0))
        self.assertEqual(self.s.params.value("voice.cutoff"), 40.0, "clamped, never beyond range")

    def test_master_fader_soft_takeover(self):
        self.s.handle(ev(LCX, "position", "fader", 127, 7))      # fader at top on start-up
        self.assertEqual(self.engine.master_db, -18.0, "no jump to 0 dB")
        self.assertTrue(any("take over" in line for line in self.log))
        target = round(self.s.params["master.volume"].normalized() * 127)
        self.s.handle(ev(LCX, "position", "fader", target - 2, 7))   # crosses -18 dB
        self.s.handle(ev(LCX, "position", "fader", 20, 7))
        self.assertLess(self.engine.master_db, -40)

    def test_mute_and_all_off_buttons(self):
        self.s.handle(ev(LCX, "press", "button_lower", 1, 7))
        self.assertTrue(self.engine.muted)
        self.s.handle(ev(LPP, "press", "right_8", 1))
        self.assertFalse(self.engine.muted)
        self.press(0, 0)
        self.press(1, 0)
        self.s.handle(ev(LCX, "press", "button_lower", 1, 6))
        self.assertEqual(len(self.voice.voices), 0)
        self.assertEqual(len(self.engine.of("off")), 2)

    def test_unplugging_the_launchpad_releases_its_voices(self):
        self.press(0, 0)
        self.press(1, 0)
        self.backend.inputs.remove(LPP_PORT)
        self.backend.outputs.remove(LPP_PORT)
        self.midi.poll(force=True)
        for e in self.midi.drain():
            self.s.handle(e)
        self.assertEqual(self.voice.voices, {})
        self.assertEqual(len(self.engine.of("off")), 2)
        self.s.tick()                                 # no LED sends to a missing device

    def test_leds_full_then_changes_only(self):
        out = self.backend.opened_out[LPP_PORT]
        start = len(out.sent)
        self.s.tick()
        first = out.sent[start:]
        self.assertTrue(first and all(m.type == "sysex" for m in first))
        specs = sum((len(m.data) - 6) // 5 for m in first)
        self.assertEqual(specs, 64 + 41, "since 0.6.0a4 every light on connect: the 64 pads and "
                         "41 buttons, those BIOME does not use set to off (AD-51)")
        self.now += 1
        self.s.tick()
        self.assertEqual(len(out.sent), start + len(first), "nothing changed, nothing sent")
        self.press(0, 7)
        self.now += 1
        self.s.tick()
        [msg] = out.sent[start + len(first):]
        self.assertEqual(list(msg.data[6:]), [0x03, 11, 127, 127, 110])
        lcx_sent = [m for m in self.backend.opened_out[LCX_OUT].sent if m.type == "sysex"]
        self.assertEqual(len(lcx_sent), 49, "every Launch Control light once on connect (AD-51): "
                         "24 encoders, 16 strip buttons and 9 others")
        lit = [m for m in lcx_sent if any(m.data[-3:])]
        self.assertEqual(len(lit), 8 + 5, "8 mapped encoders plus 5 buttons (2 preset 2G, record SL-D)")

    def test_launch_control_record_button_toggles_recording_and_lights(self):
        recording = []
        self.s.record_toggle = lambda: recording.append(not (recording and recording[-1]))
        self.s.recording = lambda: bool(recording and recording[-1])
        dim = self.s.desired_leds(LCX)
        self.s.handle(ev(LCX, "press", "record", 127))
        self.s.handle(ev(LCX, "release", "record", 0))
        self.assertEqual(recording, [True])
        lit = self.s.desired_leds(LCX)
        changed = [k for k in lit if lit[k] != dim[k]]
        self.assertEqual(len(changed), 1, "only the Record button brightens")
        self.assertGreater(sum(lit[changed[0]]), sum(dim[changed[0]]))
        self.s.handle(ev(LCX, "press", "record", 127))
        self.assertEqual(recording, [True, False])

    def test_led_rate_limit(self):
        self.s.tick()
        out = self.backend.opened_out[LPP_PORT]
        count = len(out.sent)
        self.press(0, 7)
        self.now += 0.001                             # far less than 1/30 s later
        self.s.tick()
        self.assertEqual(len(out.sent), count)

    def test_reconnected_controller_gets_all_leds_again(self):
        self.s.tick()
        self.backend.inputs.remove(LPP_PORT)
        self.backend.outputs.remove(LPP_PORT)
        self.midi.poll(force=True)
        for e in self.midi.drain():
            self.s.handle(e)
        self.backend.inputs.append(LPP_PORT)
        self.backend.outputs.append(LPP_PORT)
        self.midi.poll(force=True)
        for e in self.midi.drain():
            self.s.handle(e)
        self.now += 1
        self.s.tick()
        sent = [m for m in self.backend.opened_out[LPP_PORT].sent if m.type == "sysex"
                and m.data[5] == 0x03]
        self.assertEqual(sum((len(m.data) - 6) // 5 for m in sent), 105)


if __name__ == "__main__":
    unittest.main()
