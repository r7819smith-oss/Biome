import time
import unittest

import mido

from biome.hal.controllers import LaunchControlXL3, LaunchpadX, load_profiles, matches
from biome.hal.midi import MidiManager, _output_for

PROFILES = {p["driver"]: p for p in load_profiles()}
LPX, LCXL = PROFILES["launchpad_x"], PROFILES["launch_control_xl3"]


def cc(channel, control, value):  # channel 1-16, as in the manuals
    return mido.Message("control_change", channel=channel - 1, control=control, value=value)


class FakePort:
    def __init__(self, name, callback=None):
        self.name, self.callback, self.sent, self.closed = name, callback, [], False

    def send(self, msg):
        if self.closed:
            raise OSError("port closed")
        self.sent.append(msg)

    def close(self):
        self.closed = True


class FakeBackend:
    def __init__(self, inputs, outputs):
        self.inputs, self.outputs = list(inputs), list(outputs)
        self.opened_in, self.opened_out = {}, {}

    def input_names(self):
        return list(self.inputs)

    def output_names(self):
        return list(self.outputs)

    def open_input(self, name, callback):
        self.opened_in[name] = FakePort(name, callback)
        return self.opened_in[name]

    def open_output(self, name):
        self.opened_out[name] = FakePort(name)
        return self.opened_out[name]


MAC_INPUTS = ["Launchpad X LPX DAW Out", "Launchpad X LPX MIDI Out",
              "LCXL3 1 MIDI Out", "LCXL3 1 DAW Out", "IAC Driver Bus 1"]
MAC_OUTPUTS = ["Launchpad X LPX DAW In", "Launchpad X LPX MIDI In",
               "LCXL3 1 MIDI In", "LCXL3 1 DAW In", "LCXL3 1 DIN Out", "IAC Driver Bus 1"]


class PortMatchingTests(unittest.TestCase):
    def test_chooses_documented_interfaces(self):
        self.assertTrue(matches(LPX, "Launchpad X LPX MIDI Out"))
        self.assertFalse(matches(LPX, "Launchpad X LPX DAW Out"))
        self.assertTrue(matches(LCXL, "LCXL3 1 DAW Out"))
        self.assertFalse(matches(LCXL, "LCXL3 1 MIDI Out"))
        self.assertTrue(matches(LPX, "Launchpad X:Launchpad X LPX MIDI 20:1"))  # Linux style

    def test_pairs_output_with_input(self):
        self.assertEqual(_output_for("LCXL3 1 DAW Out", MAC_OUTPUTS, LCXL), "LCXL3 1 DAW In")
        self.assertEqual(_output_for("Launchpad X LPX MIDI Out", MAC_OUTPUTS, LPX),
                         "Launchpad X LPX MIDI In")
        same = "Launchpad X:Launchpad X LPX MIDI 20:1"
        self.assertEqual(_output_for(same, [same], LPX), same)


class LaunchpadXTests(unittest.TestCase):
    def setUp(self):
        self.d = LaunchpadX(LPX)

    def test_set_up_messages_match_manual(self):
        sent = [m.bytes() for m in self.d.init_messages()]
        self.assertEqual(sent[0], [0xF0, 0x00, 0x20, 0x29, 0x02, 0x0C, 0x0E, 0x01, 0xF7])
        self.assertEqual(sent[1], [0xF0, 0x00, 0x20, 0x29, 0x02, 0x0C, 0x0B, 0x00, 0x01, 0xF7])
        self.assertEqual(self.d.exit_messages()[0].bytes(),
                         [0xF0, 0x00, 0x20, 0x29, 0x02, 0x0C, 0x0E, 0x00, 0xF7])

    def test_pad_grid_corners(self):
        [bottom_left] = self.d.parse(mido.Message("note_on", note=11, velocity=90))
        self.assertEqual((bottom_left.kind, bottom_left.x, bottom_left.y, bottom_left.value), ("press", 0, 7, 90))
        [top_right] = self.d.parse(mido.Message("note_on", note=88, velocity=1))
        self.assertEqual((top_right.x, top_right.y), (7, 0))

    def test_release_and_pressure(self):
        [rel] = self.d.parse(mido.Message("note_on", note=54, velocity=0))
        self.assertEqual((rel.kind, rel.x, rel.y), ("release", 3, 3))
        [rel2] = self.d.parse(mido.Message("note_off", note=54))
        self.assertEqual(rel2.kind, "release")
        [pr] = self.d.parse(mido.Message("polytouch", note=54, value=70))
        self.assertEqual((pr.kind, pr.value, pr.x, pr.y), ("pressure", 70, 3, 3))

    def test_buttons(self):
        [up] = self.d.parse(cc(1, 91, 127))
        self.assertEqual((up.control, up.kind), ("up", "press"))
        [scene] = self.d.parse(cc(1, 19, 0))
        self.assertEqual((scene.control, scene.kind), ("scene_8", "release"))

    def test_programmer_mode_readback(self):
        self.assertEqual(self.d.query_messages()[0].bytes(),
                         [0xF0, 0x00, 0x20, 0x29, 0x02, 0x0C, 0x0E, 0xF7])
        self.assertFalse(self.d.confirmed)
        [e] = self.d.parse(mido.Message("sysex", data=[0x00, 0x20, 0x29, 0x02, 0x0C, 0x0E, 0x01]))
        self.assertEqual((e.control, e.value), ("programmer_mode", 1))
        self.assertTrue(self.d.confirmed)

    def test_unknown_message_is_reported_not_dropped(self):
        [e] = self.d.parse(cc(5, 1, 1))
        self.assertEqual(e.kind, "unmapped")


class LaunchControlXL3Tests(unittest.TestCase):
    def setUp(self):
        self.d = LaunchControlXL3(LCXL)

    def test_set_up_messages_match_guide(self):
        sent = [m.bytes() for m in self.d.init_messages()]
        self.assertEqual(sent[0], [0x9F, 0x0C, 0x7F])          # DAW mode on
        self.assertEqual(sent[1:], [[0xB6, 0x45, 0x7F], [0xB6, 0x48, 0x7F], [0xB6, 0x49, 0x7F]])
        self.assertEqual(self.d.exit_messages()[0].bytes(), [0x9F, 0x0C, 0x00])

    def test_relative_encoders(self):
        [e] = self.d.parse(cc(16, 77, 66))
        self.assertEqual((e.control, e.kind, e.value, e.x, e.y), ("encoder", "turn", 2, 0, 0))
        [e] = self.d.parse(cc(16, 100, 60))
        self.assertEqual((e.kind, e.value, e.x, e.y), ("turn", -4, 7, 2))

    def test_absolute_encoder_fader_and_buttons(self):
        [e] = self.d.parse(cc(16, 21, 40))
        self.assertEqual((e.kind, e.x, e.y, e.value), ("position", 0, 1, 40))
        [f] = self.d.parse(cc(16, 12, 127))
        self.assertEqual((f.control, f.x, f.value), ("fader", 7, 127))
        [b] = self.d.parse(cc(1, 46, 127))
        self.assertEqual((b.control, b.x, b.kind), ("button_lower", 1, "press"))
        [s] = self.d.parse(cc(7, 63, 127))
        self.assertEqual((s.control, s.kind), ("shift", "press"))
        [p] = self.d.parse(cc(1, 106, 0))
        self.assertEqual((p.control, p.kind), ("page_up", "release"))
        [m] = self.d.parse(cc(7, 30, 2))
        self.assertEqual((m.kind, m.value), ("mode", 2))


ROY_INPUTS = ["Launchpad Pro MK3 LPProMK3 MIDI", "Launchpad Pro MK3 LPProMK3 DIN",
              "Launchpad Pro MK3 LPProMK3 DAW", "IAC Driver Bus 1", "IAC Driver Bus 2",
              "LCXL3 2 MIDI Out", "LCXL3 2 DAW Out"]
ROY_OUTPUTS = ["Launchpad Pro MK3 LPProMK3 MIDI", "Launchpad Pro MK3 LPProMK3 DIN",
               "Launchpad Pro MK3 LPProMK3 DAW", "IAC Driver Bus 1", "IAC Driver Bus 2",
               "LCXL3 2 MIDI In", "LCXL3 2 DAW In", "LCXL3 2 To DIN Out", "LCXL3 2 To DIN Out 2"]
LPP = PROFILES["launchpad_pro_mk3"]


class RoysSetupTests(unittest.TestCase):
    """Port names as printed on Roy's Mac on 2026-12-01."""

    def setUp(self):
        self.backend = FakeBackend(ROY_INPUTS, ROY_OUTPUTS)
        self.manager = MidiManager(backend=self.backend, profiles=load_profiles())
        self.manager.poll(force=True)

    def test_connects_launchpad_pro_and_lcxl3_on_the_right_ports(self):
        self.assertEqual(sorted(self.manager.connections),
                         ["LCXL3 2 DAW Out", "Launchpad Pro MK3 LPProMK3 MIDI"])
        lpp_out = self.backend.opened_out["Launchpad Pro MK3 LPProMK3 MIDI"].sent
        self.assertEqual([m.bytes() for m in lpp_out],
                         [[0xF0, 0x00, 0x20, 0x29, 0x02, 0x0E, 0x0E, 0x01, 0xF7]])
        self.assertIn("LCXL3 2 DAW In", self.backend.opened_out)

    def test_ports_changing_while_listed_keeps_controllers(self):
        """Roy's Mac 2026-12-03: rtmidi raised "portNumber (2) is invalid" while a
        controller reconnected. A failed listing is retried; if it keeps failing the
        poll is skipped and nobody is dropped; the message clears once listing works."""
        self.manager.drain()
        real = self.backend.input_names
        failures = {"left": 1}

        def flaky():
            if failures["left"] > 0:
                failures["left"] -= 1
                raise RuntimeError("MidiInCore::getPortName: the 'portNumber' argument (2) is invalid.")
            return real()
        self.backend.input_names = flaky
        self.manager.poll(force=True)                     # one failure, retried at once
        self.assertIsNone(self.manager.error)
        self.assertEqual(len(self.manager.connections), 2)
        failures["left"] = 10
        self.manager.poll(force=True)                     # fails every try: skipped
        self.assertIn("Could not list MIDI ports", self.manager.error)
        self.assertEqual(len(self.manager.connections), 2)
        self.assertNotIn("disconnected", [e.kind for e in self.manager.drain()])
        failures["left"] = 0
        self.manager.poll(force=True)
        self.assertIsNone(self.manager.error)

    def test_pro_pads_and_layout_reply(self):
        self.manager.drain()
        cb = self.backend.opened_in["Launchpad Pro MK3 LPProMK3 MIDI"].callback
        cb(mido.Message("note_on", note=81, velocity=50))
        cb(mido.Message("sysex", data=[0x00, 0x20, 0x29, 0x02, 0x0E, 0x00, 0x11, 0x00, 0x00]))
        cb(cc(1, 95, 127))
        pad, mode, button = self.manager.drain()
        self.assertEqual((pad.device, pad.x, pad.y), ("Launchpad Pro MK3", 0, 0))
        self.assertEqual((mode.control, mode.value), ("programmer_mode", 1))
        self.assertEqual((button.kind, button.control), ("press", "top_5"))

    def test_pro_surrounding_buttons_from_roys_run(self):
        """All 41 numbers Roy's Pro MK3 sent, walking round the grid on 2026-12-01."""
        self.manager.drain()
        cb = self.backend.opened_in["Launchpad Pro MK3 LPProMK3 MIDI"].callback
        numbers = ([90] + list(range(91, 99)) + list(range(89, 18, -10)) + list(range(1, 9))
                   + list(range(10, 81, 10)) + list(range(101, 109)))
        for n in numbers:
            cb(cc(1, n, 127))
            cb(cc(1, n, 0))
        events = self.manager.drain()
        self.assertEqual(len(events), 82)
        self.assertEqual([e.kind for e in events if e.kind == "unmapped"], [])
        names = [e.control for e in events[::2]]
        self.assertEqual(len(set(names)), 41)
        self.assertEqual(names[:2], ["corner_top_left", "top_1"])
        self.assertIn("track_select_8", names)
        self.assertEqual(events[1].kind, "release")

    def test_pro_is_never_nagged_without_a_reply(self):
        conn = self.manager.connections["Launchpad Pro MK3 LPProMK3 MIDI"]
        conn.connected_at -= 10
        self.manager.poll(force=True)
        self.manager.poll(force=True)
        self.assertNotIn("Launchpad Pro", self.manager.error or "")

    def test_debug_opens_every_input(self):
        manager = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                              profiles=load_profiles(), open_everything=True)
        manager.poll(force=True)
        self.assertEqual(sorted(manager.connections), sorted(ROY_INPUTS))
        self.assertEqual(manager.connections["Launchpad Pro MK3 LPProMK3 MIDI"].driver.name,
                         "Launchpad Pro MK3")

    def test_lcxl3_daw_mode_echo_is_confirmation(self):
        self.manager.drain()
        self.backend.opened_in["LCXL3 2 DAW Out"].callback(
            mido.Message("note_on", channel=15, note=12, velocity=127))
        [e] = self.manager.drain()
        self.assertEqual((e.control, e.value), ("daw_mode", 1))
        self.assertTrue(self.manager.connections["LCXL3 2 DAW Out"].driver.confirmed)


class OrderingTests(unittest.TestCase):
    def test_all_ports_open_before_any_set_up_is_sent(self):
        steps = []
        manager = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                              profiles=load_profiles(), log=steps.append)
        manager.poll(force=True)
        first_send = next(i for i, s in enumerate(steps) if "sending" in s)
        last_open = max(i for i, s in enumerate(steps) if "opening" in s)
        self.assertLess(last_open, first_send)


class MidiManagerTests(unittest.TestCase):
    def setUp(self):
        self.backend = FakeBackend(MAC_INPUTS, MAC_OUTPUTS)
        self.manager = MidiManager(backend=self.backend, profiles=load_profiles())

    def kinds(self):
        return [(e.device, e.kind) for e in self.manager.drain()]

    def test_connects_both_controllers_and_sends_set_up(self):
        self.manager.poll(force=True)
        self.assertEqual(sorted(self.manager.connections),
                         ["LCXL3 1 DAW Out", "Launchpad X LPX MIDI Out"])
        self.assertEqual(self.backend.opened_out["LCXL3 1 DAW In"].sent[0].bytes(), [0x9F, 0x0C, 0x7F])
        self.assertIn(("Launchpad X", "connected"), self.kinds())

    def test_incoming_messages_become_events(self):
        self.manager.poll(force=True)
        self.manager.drain()
        self.backend.opened_in["Launchpad X LPX MIDI Out"].callback(
            mido.Message("note_on", note=45, velocity=100))
        [e] = self.manager.drain()
        self.assertEqual((e.device, e.control, e.kind, e.x, e.y), ("Launchpad X", "pad", "press", 4, 4))

    def test_clock_and_active_sensing_are_hidden_by_default(self):
        self.manager.poll(force=True)
        self.manager.drain()
        callback = self.backend.opened_in["Launchpad X LPX MIDI Out"].callback
        for kind in ("clock", "active_sensing", "start", "stop", "continue"):
            callback(mido.Message(kind))
        callback(mido.Message("note_on", note=45, velocity=100))
        self.assertEqual([e.control for e in self.manager.drain()], ["pad"])

    def test_clock_shown_when_asked(self):
        manager = MidiManager(backend=self.backend, profiles=load_profiles(), show_realtime=True)
        manager.poll(force=True)
        manager.drain()
        self.backend.opened_in["Launchpad X LPX MIDI Out"].callback(mido.Message("clock"))
        [e] = manager.drain()
        self.assertEqual(e.kind, "unmapped")

    def test_unplug_and_replug(self):
        self.manager.poll(force=True)
        self.manager.drain()
        self.backend.inputs.remove("LCXL3 1 DAW Out")
        self.backend.outputs.remove("LCXL3 1 DAW In")
        self.manager.poll(force=True)
        self.assertEqual(self.kinds(), [("Launch Control XL 3", "disconnected")])
        self.assertTrue(self.backend.opened_in["LCXL3 1 DAW Out"].closed)
        self.backend.inputs.append("LCXL3 1 DAW Out")
        self.backend.outputs.append("LCXL3 1 DAW In")
        self.manager.poll(force=True)
        self.assertEqual(self.kinds(), [("Launch Control XL 3", "connected")])

    def test_port_changes_are_logged(self):
        lines = []
        manager = MidiManager(backend=self.backend, profiles=load_profiles(), log=lines.append)
        manager.poll(force=True)
        self.backend.inputs.remove("LCXL3 1 DAW Out")
        manager.poll(force=True)
        self.assertIn("  MIDI ports changed: -'LCXL3 1 DAW Out'", lines)

    def test_close_restores_standalone_modes(self):
        self.manager.poll(force=True)
        self.manager.close()
        self.assertEqual(self.backend.opened_out["LCXL3 1 DAW In"].sent[-1].bytes(), [0x9F, 0x0C, 0x00])
        lpx_out = self.backend.opened_out["Launchpad X LPX MIDI In"]
        self.assertEqual(lpx_out.sent[-1].bytes()[6:8], [0x0E, 0x00])
        self.assertEqual(self.manager.connections, {})

    def test_no_controllers_is_fine(self):
        manager = MidiManager(backend=FakeBackend([], []), profiles=load_profiles())
        manager.poll(force=True)
        self.assertEqual(manager.connections, {})

    def test_unknown_devices_only_with_open_unknown(self):
        manager = MidiManager(backend=self.backend, profiles=load_profiles(), open_unknown=True)
        manager.poll(force=True)
        self.assertIn("IAC Driver Bus 1", manager.connections)
        self.assertNotIn("LCXL3 1 MIDI Out", manager.connections, "other halves of known devices skipped")

    def test_bad_message_does_not_break_callback(self):
        self.manager.poll(force=True)
        self.manager.drain()
        driver = self.manager.connections["Launchpad X LPX MIDI Out"].driver
        driver.parse = lambda msg: 1 / 0
        self.backend.opened_in["Launchpad X LPX MIDI Out"].callback(mido.Message("note_on"))
        [e] = self.manager.drain()
        self.assertEqual(e.kind, "unmapped")

    def test_unconfirmed_set_up_is_resent_once_then_reported(self):
        self.manager.poll(force=True)
        conn = self.manager.connections["Launchpad X LPX MIDI Out"]
        out = self.backend.opened_out["Launchpad X LPX MIDI In"]
        self.assertEqual(len(out.sent), 3)                      # mode, aftertouch, readback
        conn.connected_at -= 2
        self.manager.poll(force=True)
        self.assertEqual(len(out.sent), 6)                      # sent again once
        conn.connected_at -= 2
        self.manager.poll(force=True)
        self.assertEqual(len(out.sent), 6)
        self.assertIn("has not confirmed", self.manager.error)
        self.assertIn("Launchpad X LPX MIDI In", self.manager.error)

    def test_unconfirmed_set_up_keeps_being_resent_for_90_seconds(self):
        self.manager.poll(force=True)
        conn = self.manager.connections["Launchpad X LPX MIDI Out"]
        out = self.backend.opened_out["Launchpad X LPX MIDI In"]
        conn.connected_at -= 2
        self.manager.poll(force=True)
        self.assertEqual(len(out.sent), 6)
        conn.connected_at -= 10
        conn.last_setup_at -= 5                                # 5 s since the last one
        self.manager.poll(force=True)
        self.assertEqual(len(out.sent), 9)                      # sent again
        self.manager.poll(force=True)
        self.assertEqual(len(out.sent), 9)                      # not again within 4 s
        conn.connected_at -= 100                                # past the 90 s window
        conn.last_setup_at -= 10
        self.manager.poll(force=True)
        self.assertEqual(len(out.sent), 9)

    def test_output_listed_after_the_input_still_gets_set_up(self):
        backend = FakeBackend(["Launchpad X LPX MIDI Out"], [])   # input first, output not there yet
        manager = MidiManager(backend=backend, profiles=load_profiles())
        manager.poll(force=True)
        conn = manager.connections["Launchpad X LPX MIDI Out"]
        self.assertIsNone(conn.outport)
        backend.outputs.append("Launchpad X LPX MIDI In")         # the output comes up a little later
        manager.poll(force=True)
        self.assertIsNotNone(conn.outport)
        self.assertEqual(len(backend.opened_out["Launchpad X LPX MIDI In"].sent), 3)

    def test_a_controller_that_cannot_confirm_gets_set_up_again_in_the_first_minute(self):
        backend = FakeBackend(["LPProMK3 MIDI Out"], ["LPProMK3 MIDI In"])
        manager = MidiManager(backend=backend, profiles=load_profiles())
        manager.poll(force=True)
        conn = manager.connections["LPProMK3 MIDI Out"]
        self.assertIsNone(conn.driver.confirmed)
        out = backend.opened_out["LPProMK3 MIDI In"]
        first = len(out.sent)
        manager.drain()
        for age, expected_sends in ((2, 1), (4, 2), (9, 3), (16, 4), (31, 5), (61, 6), (200, 6)):
            conn.connected_at = time.monotonic() - age
            manager.poll(force=True)
            self.assertEqual(len(out.sent), first * expected_sends, f"age {age}")
        kinds = [e.kind for e in manager.drain()]
        self.assertEqual(kinds.count("connected"), 5)            # the session repaints the lights each time

    def test_confirmed_set_up_is_not_resent(self):
        self.manager.poll(force=True)
        conn = self.manager.connections["Launchpad X LPX MIDI Out"]
        self.backend.opened_in["Launchpad X LPX MIDI Out"].callback(
            mido.Message("sysex", data=[0x00, 0x20, 0x29, 0x02, 0x0C, 0x0E, 0x01]))
        conn.connected_at -= 5
        self.manager.poll(force=True)
        self.assertEqual(len(self.backend.opened_out["Launchpad X LPX MIDI In"].sent), 3)

    def test_midi_system_unavailable_is_reported(self):
        class Broken(FakeBackend):
            def input_names(self):
                raise OSError("no MIDI")
        manager = MidiManager(backend=Broken([], []), profiles=load_profiles())
        manager.poll(force=True)
        self.assertIn("no MIDI", manager.error)


if __name__ == "__main__":
    unittest.main()
