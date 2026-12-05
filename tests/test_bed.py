"""BG-A: one instrument keeps playing in the background (the "bed") while another is in
front. Fake hardware and engine; the lane routing uses the real LaneEngine view."""

import unittest

from biome.core.parameters import build_parameters
from biome.core.session import BUSY_S, PlaySession, Seat, load_mapping
from biome.engine.engine import AudioEngine, LaneEngine
from biome.hal.controllers import load_profiles
from biome.hal.events import ControlEvent
from biome.hal.midi import MidiManager
from biome.instruments import INSTRUMENTS
from biome.instruments.mycelium import Mycelium
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_sediment import MemoryEngine
from test_session import FakeEngine

LPP = "Launchpad Pro MK3"
LCX = "Launch Control XL 3"


class LaneFake(MemoryEngine):
    """A fake engine with lanes, like AudioEngine's (AD-49)."""

    LANES = 3
    lane = AudioEngine.lane

    def __init__(self):
        super().__init__()
        self.mix_bus = 4
        self.lane_buses = (10, 12, 14)
        self.lane_amps = [1.0, 1.0, 1.0]
        self._lane_views = {}
        self.dsp_avg = 0.0

    def set_lane_amp(self, index, amp):
        self.lane_amps[index] = amp

    def synth_on(self, synthdef, params):
        node = FakeEngine.synth_on(self, synthdef, params)     # (no super(): runs on views)
        self.calls.append(("bus", node, self.mix_bus))
        return node


def ev(device, kind, control, value=0, x=None, y=None):
    return ControlEvent(device, kind, control, value, x, y)


class BedTests(unittest.TestCase):
    def setUp(self):
        self.now = 100.0
        self.midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        self.midi.poll(force=True)
        self.engine = LaneFake()
        self.log = []
        self.s = PlaySession(self.engine, self.midi, build_parameters(Mycelium, -18.0),
                             load_mapping("mycelium"), Mycelium, log=self.log.append,
                             clock=lambda: self.now, choices=list(INSTRUMENTS.values()),
                             switch_fade_s=1.0)
        for e in self.midi.drain():
            self.s.handle(e)

    def advance(self, seconds, steps=10):
        for _ in range(steps):
            self.now += seconds / steps
            self.s.tick()

    def chooser(self):
        self.s.handle(ev(LPP, "press", "top_8"))         # Projects: the Instruments page
        self.assertTrue(self.s.selector_open)

    def pick(self, iid):
        x = [c.id for c in self.s.choices].index(iid)
        self.s.handle(ev(LPP, "press", "pad", 100, x, self.s.selector_row))

    def test_shift_keeps_the_current_instrument_playing(self):
        myc = self.s.instrument
        self.advance(2)
        self.chooser()
        self.s.handle(ev(LPP, "press", "corner_top_left"))   # Shift
        self.pick("sediment")
        self.s.handle(ev(LPP, "release", "corner_top_left"))
        self.assertIs(self.s.bed, myc, "MYCELIUM plays on in the background")
        self.assertEqual(type(self.s.instrument).id, "sediment")
        self.assertFalse(self.s.switching, "no fade: the new one starts at once")
        self.assertNotEqual(myc.host.lane, self.s.instrument.host.lane)
        self.assertEqual(self.engine.lane_amps[self.s.instrument.host.lane], 1.0)
        self.assertAlmostEqual(self.engine.lane_amps[myc.host.lane], 10 ** (-6 / 20))
        ticks = []
        myc.update = lambda now, f=myc.update: (ticks.append(now), f(now))
        self.advance(1)
        self.assertTrue(ticks, "the background instrument keeps living")
        self.assertIs(myc.params, self.s.registry_for(Mycelium), "with its own parameters")
        self.assertIsNot(myc.params, self.s.params)

    def test_each_instrument_plays_into_its_own_lane(self):
        view = self.engine.lane(1)
        self.assertIsInstance(view, LaneEngine)
        node = view.synth_on("biome_sed_layer", {})
        self.assertIn(("bus", node, 12), self.engine.calls)
        view.memory_node = 77                          # set on the view: set on the engine
        self.assertEqual(self.engine.memory_node, 77)
        self.assertEqual(self.engine.mix_bus, 4, "the engine's own mix bus is untouched")
        self.assertIsInstance(self.s.instrument.host, Seat)
        self.assertEqual(self.s.instrument.engine.mix_bus,
                         self.engine.lane_buses[self.s.instrument.host.lane])

    def test_background_level_and_shift_fader_8(self):
        self.s.select("sediment", keep=True)
        lane = self.s.bed.host.lane
        self.s.set_from_screen("bed.level", -20.0)
        self.assertAlmostEqual(self.engine.lane_amps[lane], 0.1)
        self.s.set_from_screen("bed.level", -40.0)      # the minimum is off
        self.assertEqual(self.engine.lane_amps[lane], 0.0)
        self.s.set_from_screen("bed.level", -6.0)
        master = self.s.params.value("master.volume")
        self.s.handle(ev(LCX, "press", "shift"))
        for v in (0, 64, 127, 127):                    # soft takeover: pick it up, then up
            self.s.handle(ev(LCX, "position", "fader", v, 7))
        self.s.handle(ev(LCX, "release", "shift"))
        self.assertEqual(self.s.params.value("bed.level"), 0.0)
        self.assertEqual(self.s.params.value("master.volume"), master, "master untouched")

    def test_choosing_the_background_brings_it_forward(self):
        myc = self.s.instrument
        self.s.select("sediment", keep=True)
        sed = self.s.instrument
        self.s.select("mycelium")                       # plain: SEDIMENT fades out
        self.assertIs(self.s.instrument, myc)
        self.assertIsNone(self.s.bed)
        self.assertEqual(self.engine.lane_amps[myc.host.lane], 1.0)
        self.assertFalse(sed._active, "the old front one fades out")
        self.advance(1.5)
        self.assertEqual(self.s._fading_out, [])
        self.s.select("sediment", keep=True)
        sed2 = self.s.instrument
        self.s.select("mycelium", keep=True)            # with Shift: they change places
        self.assertIs(self.s.instrument, myc)
        self.assertIs(self.s.bed, sed2)
        self.assertTrue(sed2._active, "still playing in the background")

    def test_clear_then_its_pad_stops_the_background(self):
        self.s.select("sediment", keep=True)
        sed = self.s.instrument
        self.s.select("mycelium")                        # MYCELIUM forward, SEDIMENT gone
        self.s.select("sediment", keep=True)
        self.chooser()
        self.s.handle(ev(LPP, "press", "left_3"))       # Clear
        self.pick("sediment")                           # the front one: not stopped
        self.assertIsNotNone(self.s.bed)
        self.assertTrue(self.s.selector_open, "the page stays open")
        self.s.handle(ev(LPP, "press", "left_3"))
        self.pick("mycelium")
        self.assertIsNone(self.s.bed)
        self.assertEqual(type(self.s.instrument).id, "sediment", "the front one carries on")
        self.advance(1.5)
        self.assertEqual(self.s._fading_out, [])
        del sed

    def test_one_background_at_a_time(self):
        myc = self.s.instrument
        self.s.select("sediment", keep=True)
        sed = self.s.instrument
        self.s.select("test_voice", keep=True)
        self.assertIs(self.s.bed, sed)
        self.assertIn(myc, [i for i, _ in self.s._fading_out])
        lanes = {self.s.instrument.host.lane, sed.host.lane, myc.host.lane}
        self.assertEqual(len(lanes), 3, "three lanes: front, background, fading")

    def test_too_busy_fades_the_background_out(self):
        self.s.select("sediment", keep=True)
        self.engine.dsp_avg = 95.0
        self.advance(BUSY_S + 0.5, steps=30)
        self.assertIsNone(self.s.bed)
        self.assertTrue(any("too busy" in line for line in self.log))
        self.assertEqual(type(self.s.instrument).id, "sediment", "the front one carries on")

    def test_all_off_and_audio_restart_reach_the_background(self):
        self.s.select("sediment", keep=True)
        bed = self.s.bed
        calls = []
        bed.release_all = lambda: calls.append("off")
        bed.engine_replaced = lambda: calls.append("replaced")
        self.s.all_off()
        engine = LaneFake()
        self.s.engine_replaced(engine)
        self.assertEqual(calls, ["off", "replaced"])
        self.assertAlmostEqual(engine.lane_amps[bed.host.lane], 10 ** (-6 / 20))

    def test_selector_shows_the_background_brighter(self):
        self.s.select("sediment", keep=True)
        self.chooser()
        driver = self.midi.driver(LPP)
        leds = self.s.desired_leds(LPP)
        row = self.s.selector_row
        ids = [c.id for c in self.s.choices]
        bed = leds[driver.led_index("pad", ids.index("mycelium"), row)]
        other = leds[driver.led_index("pad", ids.index("test_voice"), row)]
        self.assertGreater(sum(bed), sum(other))

    def test_close_stops_both(self):
        self.s.select("sediment", keep=True)
        bed = self.s.bed
        freed = []
        bed.release_resources = lambda f=bed.release_resources: (freed.append(1), f())
        self.s.close()
        self.assertEqual(freed, [1])
        self.assertIsNone(self.s.bed)


if __name__ == "__main__":
    unittest.main()
