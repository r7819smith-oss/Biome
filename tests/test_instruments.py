"""Milestone 1A: the instrument contract, the instrument registry and per-instrument
mapping files."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from biome.config import load_config
from biome.core import session as session_module
from biome.core.control import ControlThread
from biome.core.parameters import Parameter, build_parameters
from biome.core.session import PlaySession, load_mapping
from biome.hal.controllers import load_profiles, make_driver
from biome.hal.events import ControlEvent
from biome.hal.midi import MidiManager
from biome.instruments import DEFAULT_INSTRUMENT, INSTRUMENTS, Instrument, instrument_class
from biome.instruments.test_voice import TestVoice
from test_gui import wait_for
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_session import FakeEngine

LPP = "Launchpad Pro MK3"
LCX = "Launch Control XL 3"


class Recorder(Instrument):
    """A minimal instrument that records every call the framework makes."""
    id = "test_voice"          # borrows the test voice's mapping file
    name = "Recorder"

    @classmethod
    def parameters(cls):
        return [Parameter("voice." + n, n, 0.0, 1.0, 0.5) for n in
                ("level", "cutoff", "rq", "mod_rate", "mod_depth", "attack", "release",
                 "pressure_depth", "transpose")]

    def __init__(self, host):
        super().__init__(host)
        self.calls = []

    def __getattribute__(self, name):
        attr = object.__getattribute__(self, name)
        if name in ("activate", "deactivate", "release_resources", "engine_replaced",
                    "handle_pad", "handle_pressure", "parameter_changed", "handle_touch",
                    "device_disconnected", "release_all"):
            def recorded(*args):
                object.__getattribute__(self, "calls").append((name,) + args)
                return attr(*args)
            return recorded
        return attr

    def names(self):
        return [c[0] for c in self.calls]

    def led_state(self, device, driver):
        return {driver.led_index("pad", 0, 0): (1, 2, 3)}


def make_session(instrument=TestVoice):
    midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
    midi.poll(force=True)
    s = PlaySession(FakeEngine(), midi, build_parameters(instrument, -18.0),
                    load_mapping(instrument.id), instrument)
    for e in midi.drain():
        s.handle(e)
    return s


class RegistryTests(unittest.TestCase):
    def test_every_instrument_keeps_the_contract(self):
        self.assertIn(DEFAULT_INSTRUMENT, INSTRUMENTS)
        profiles = {p["name"]: make_driver(p) for p in load_profiles()}
        for iid, cls in INSTRUMENTS.items():
            with self.subTest(iid):
                self.assertTrue(issubclass(cls, Instrument))
                self.assertEqual(cls.id, iid)
                self.assertTrue(cls.name)
                ids = [p.id for p in cls.parameters()]
                self.assertNotIn("master.volume", ids, "master volume is shared")
                self.assertEqual(len(ids), len(set(ids)))
                if ids:
                    self.assertIsNot(cls.parameters()[0], cls.parameters()[0], "fresh objects")
                mapping = load_mapping(iid)                 # its own file exists and merges
                params = build_parameters(cls)
                for section in ("encoders", "faders"):
                    for a in mapping[section]["assign"]:
                        self.assertIn(cls.default_resolve(a["parameter"]), params)
                for name in mapping["pads"]["devices"]:
                    self.assertIn(name, profiles)

    def test_default_lookup(self):
        self.assertIs(instrument_class(), TestVoice)
        self.assertIs(instrument_class("test_voice"), TestVoice)


class MappingMergeTests(unittest.TestCase):
    def test_shared_controls_come_from_global_json(self):
        mapping = load_mapping("test_voice")
        actions = {(a["device"], a["action"]) for a in mapping["buttons"]["assign"]}
        self.assertIn((LCX, "mute"), actions)
        self.assertIn((LPP, "all_off"), actions)
        faders = {a["parameter"] for a in mapping["faders"]["assign"]}
        self.assertEqual(faders, {"master.volume", "voice.level"})
        self.assertEqual(mapping["encoders"]["ticks_for_full_range"], 128)
        self.assertEqual(len(mapping["encoders"]["assign"]), 8)

    def test_a_control_assigned_twice_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ("global", "test_voice"):
                (Path(d) / f"{name}.json").write_text(
                    (session_module.MAPPING_DIR / f"{name}.json").read_text())
            own = json.loads((Path(d) / "test_voice.json").read_text())
            own["faders"]["assign"].append({"device": LCX, "strip": 8, "parameter": "voice.rq"})
            (Path(d) / "test_voice.json").write_text(json.dumps(own))
            with mock.patch.object(session_module, "MAPPING_DIR", Path(d)):
                with self.assertRaises(ValueError):
                    load_mapping("test_voice")


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.s = make_session(Recorder)
        self.s.encoder_glide_s = 0
        self.inst = self.s.instrument

    def test_activated_on_start(self):
        self.assertEqual(self.inst.names()[0], "activate")

    def test_pads_and_pressure_go_to_the_instrument(self):
        self.s.handle(ControlEvent(LPP, "press", "pad", 90, 2, 3))
        self.s.handle(ControlEvent(LPP, "pressure", "pad", 40, 2, 3))
        self.s.handle(ControlEvent(LPP, "pressure", "pads", 40))
        self.s.handle(ControlEvent(LPP, "release", "pad", 0, 2, 3))
        self.assertEqual(self.inst.names()[1:],
                         ["handle_pad", "handle_pressure", "handle_pressure", "handle_pad"])

    def test_parameters_reach_the_instrument_but_master_volume_does_not(self):
        self.s.handle(ControlEvent(LCX, "turn", "encoder", 5, 0, 0))     # voice.cutoff
        self.s.set_from_screen("master.volume", -30)
        self.assertEqual([c for c in self.inst.calls if c[0] == "parameter_changed"],
                         [("parameter_changed", "voice.cutoff")])
        self.assertEqual(self.s.engine.master_db, -30)

    def test_shared_buttons_stay_in_the_framework(self):
        self.s.handle(ControlEvent(LCX, "press", "button_lower", 1, 7))   # mute
        self.assertTrue(self.s.engine.muted)
        self.s.handle(ControlEvent(LPP, "press", "right_7", 1))           # all off (Launchpad only since 0.10.6a1)
        self.assertIn("release_all", self.inst.names())

    def test_touch_disconnect_engine_and_shutdown(self):
        self.s.touch("note", True)
        self.s.handle(ControlEvent(LPP, "disconnected", "device"))
        new = FakeEngine()
        self.s.engine_replaced(new)
        self.assertIs(self.inst.engine, new, "the instrument always sees the current engine")
        self.s.close()
        self.assertEqual(self.inst.names()[1:], ["handle_touch", "device_disconnected",
                                                 "engine_replaced", "deactivate",
                                                 "release_all", "release_resources"])

    def test_pad_leds_come_from_the_instrument(self):
        driver = self.s.midi.driver(LPP)
        leds = self.s.desired_leds(LPP)
        self.assertEqual(leds[driver.led_index("pad", 0, 0)], (1, 2, 3))
        self.assertIn(driver.led_index("right_8"), leds, "shared buttons added by the framework")


class TestVoiceInstrumentTests(unittest.TestCase):
    def test_visual_state_and_sounding(self):
        s = make_session()
        s.handle(ControlEvent(LPP, "press", "pad", 100, 0, 7))
        s.touch("note", True)
        self.assertEqual(s.instrument.sounding, 2)
        vs = s.instrument.visual_state()
        self.assertEqual((vs["held"], vs["screen_note"]), (((0, 7, 36),), True))
        self.assertIn((0, 7), vs["roots"])

    def test_engine_replaced_forgets_old_notes_without_sending(self):
        s = make_session()
        s.handle(ControlEvent(LPP, "press", "pad", 100, 0, 7))
        new = FakeEngine()
        s.engine_replaced(new)
        self.assertEqual(s.instrument.sounding, 0)
        self.assertEqual(new.calls, [])

    def test_state_round_trip(self):
        s = make_session()
        state = s.instrument.save_state()
        self.assertEqual(json.loads(json.dumps(state)), state)
        s.instrument.restore_state(state)


class ControlThreadInstrumentTests(unittest.TestCase):
    def test_snapshot_names_the_instrument_and_carries_its_visual_state(self):
        c = ControlThread(load_config(), engine=FakeEngine(),
                          midi=MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                                           profiles=load_profiles()))
        c.start()
        try:
            self.assertTrue(wait_for(lambda: c.snapshot().instrument == "Test voice"))
            c.command("screen_note", True)
            self.assertTrue(wait_for(lambda: c.snapshot().visual.get("screen_note") is True))
            self.assertEqual([p.id for p in c.snapshot().params][-25:],
                             ["master.volume", "input.gain", "input.dry", "bed.level", "bed.fade",
                              "music.tempo", "music.key", "music.scale",
                              "climate.energy", "climate.density", "climate.stability", "climate.rate",
                              "connect.master", "connect.struck", "connect.shelter", "connect.remember", "connect.replay",
                              "weather.now", "weather.intensity", "climate.reach", "weather.auto",
                              "memory.on", "memory.strength", "memory.fast", "memory.scenes"],
                             "shared ones last")
        finally:
            c.stop()


if __name__ == "__main__":
    unittest.main()
