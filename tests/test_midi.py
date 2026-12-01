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
