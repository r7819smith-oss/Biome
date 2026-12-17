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

    LANES = 6
    lane = AudioEngine.lane

    def __init__(self):
        super().__init__()
        self.mix_bus = 4
        self.lane_buses = (10, 12, 14, 16, 18, 20)
        self.lane_amps = [1.0] * 6
        self._lane_views = {}
        self.dsp_avg = 0.0
        self.sources = []

    def memory_start(self, buf, seconds, rec=1.0, resample=0.0, **source):
        self.sources.append(dict(source))
        return MemoryEngine.memory_start(self, buf, seconds, rec, resample, **source)

    def memory_set(self, node, params):
        if "src_in" in params:
            self.sources.append(dict(params))
        MemoryEngine.memory_set(self, node, params)

    def set_lane_amp(self, index, amp, lag=0.5):
        self.lane_amps[index] = amp
        self.lane_lags = getattr(self, "lane_lags", {})
        self.lane_lags[index] = lag

    def synth_on(self, synthdef, params, at=0.0):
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
        self.assertAlmostEqual(self.engine.lane_amps[self.s.instrument.host.lane], 10 ** (4 / 20))   # SEDIMENT's trim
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
        self.assertEqual(self.s.params.value("bed.level"), 6.0)  # +6 dB: the background can be louder than the front
        self.assertEqual(self.s.params.value("master.volume"), master, "master untouched")

    def test_swapping_glides_levels_and_effects_over_the_swap_fade(self):
        """0.6.0a4 (Roy): no volume jump when the two change places; 8 s to start."""
        myc = self.s.instrument
        self.s.select("sediment", keep=True)
        sed = self.s.instrument
        self.assertEqual(self.engine.lane_lags[myc.host.lane], 8.0)
        self.assertEqual(self.engine.effects_glide, 8.0, "effects glide too")
        self.s.set_from_screen("bed.fade", 3.0)
        self.s.select("mycelium", keep=True)             # change places
        self.assertIs(self.s.bed, sed)
        self.assertEqual(self.engine.lane_lags[myc.host.lane], 3.0)
        self.assertEqual(self.engine.lane_lags[sed.host.lane], 3.0)
        self.assertEqual(self.engine.effects_glide, 3.0)
        self.s.set_from_screen("bed.level", -20.0)       # the level control stays quick
        self.assertEqual(self.engine.lane_lags[sed.host.lane], 0.5)
        self.s.set_from_screen("fx.reverb", 0.5)
        self.assertEqual(self.engine.effects_glide, 0.3, "knobs stay quick")

    def test_swap_fade_is_on_the_system_page_and_shared(self):
        from biome.ui.system import INPUT_IDS
        self.assertIn("bed.fade", INPUT_IDS)
        self.s.set_from_screen("bed.fade", 12.0)
        self.s.select("sediment", keep=True)
        self.assertEqual(self.s.params.value("bed.fade"), 12.0, "same value in every instrument")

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

    def test_a_second_keep_adds_another_player(self):
        """0.10.0 (mixer): Shift + another instrument keeps the old background playing too."""
        myc = self.s.instrument
        self.s.select("sediment", keep=True)
        sed = self.s.instrument
        self.s.select("test_voice", keep=True)
        self.assertIs(self.s.bed, sed)
        self.assertEqual(self.s.extras, [myc])
        self.assertEqual(self.s._fading_out, [])
        lanes = {self.s.instrument.host.lane, sed.host.lane, myc.host.lane}
        self.assertEqual(len(lanes), 3, "three lanes: front, background, extra")
        self.assertEqual(len(self.s.players()), 3)

    def test_five_players_at_most_and_a_sixth_is_refused_with_a_reason(self):
        for iid in ("sediment", "test_voice", "orbital", "resonance"):
            self.s.select(iid, keep=True)
        self.assertEqual(len(self.s.players()), 5)
        self.assertFalse(self.s.select("prism", keep=True))
        self.assertEqual(len(self.s.players()), 5, "never more than five")
        self.assertTrue(any("was not started" in l for l in self.log))

    def test_the_log_warns_once_when_the_computer_gets_busy(self):
        self.s.select("sediment", keep=True)
        self.engine.dsp_avg = 52.0
        self.advance(0.5)
        self.advance(0.5)
        self.assertEqual(sum("getting busy" in l for l in self.log), 1)

    def test_a_busy_computer_refuses_another_player(self):
        self.engine.dsp_avg = 62.0
        self.assertFalse(self.s.select("prism", keep=True))      # PRISM costs 24: 86% projected
        self.assertEqual(type(self.s.instrument).id, "mycelium")
        self.assertTrue(any("would reach" in l for l in self.log))

    def test_mixer_pads_and_launch_control_strips(self):
        myc = self.s.instrument
        self.s.select("sediment", keep=True)
        self.s.open_selector(True)
        row = self.s.selector_row                      # 7: the bottom row; the mixer is above it
        rows = self.s._mix_rows()
        col = [c.id for c in self.s.choices].index("mycelium")
        self.s.handle(ev(LPP, "press", "pad", 127, col, rows["mute"]))
        self.assertTrue(self.s.mix_of("mycelium")["mute"])
        self.assertEqual(self.engine.lane_amps[self.s.bed.host.lane], 0.0)
        self.s.handle(ev(LPP, "press", "pad", 127, col, rows["solo"]))
        self.assertTrue(self.s.mix_of("mycelium")["solo"])
        self.s.handle(ev(LCX, "press", "button_upper", 127, col))        # LC upper button 2... mutes again
        self.assertFalse(self.s.mix_of("mycelium")["mute"])
        self.s.handle(ev(LPP, "press", "pad", 127, 7, rows["mute"]))    # nothing playing there: ignored
        sed = [c.id for c in self.s.choices].index("sediment")
        self.s.handle(ev(LCX, "fader", "fader", 100, sed))
        self.assertEqual(self.s.mix_of("sediment")["db"], 0.0, "soft takeover: the fader must reach the level first")
        self.s.handle(ev(LCX, "fader", "fader", 113, sed))
        self.s.handle(ev(LCX, "fader", "fader", 100, sed))
        self.assertAlmostEqual(self.s.mix_of("sediment")["db"], self.s.fader_to_db(100 / 127), places=3)
        leds = self.s.desired_leds(LPP)
        driver = self.s.midi.driver(LPP)
        self.assertEqual(leds[driver.led_index("pad", col, rows["solo"])], (127, 110, 0))
        self.assertEqual(myc, self.s.bed)


    def test_clear_and_a_pad_stops_an_extra_and_an_extra_can_come_to_the_front(self):
        myc = self.s.instrument
        self.s.select("sediment", keep=True)
        self.s.select("test_voice", keep=True)
        self.assertEqual(self.s.extras, [myc])
        self.assertTrue(self.s.stop_player(type(myc)))
        self.assertEqual(self.s.extras, [])
        self.s.select("mycelium", keep=True)             # brought back as the background...
        self.s.select("sediment")                        # ...and the background one to the front
        self.assertEqual(type(self.s.instrument).id, "sediment")

    def test_mixer_level_mute_and_solo_set_the_lane_amps(self):
        myc = self.s.instrument
        self.s.select("sediment", keep=True)
        self.s.select("test_voice", keep=True)
        front, bed, extra = self.s.instrument, self.s.bed, myc
        lane = lambda i: self.engine.lane_amps[i.host.lane]
        self.s.set_mix("mycelium", db=-6.0)
        self.assertAlmostEqual(lane(extra), 10 ** (-6 / 20), places=4)
        self.s.set_mix("test_voice", mute=True)
        self.assertEqual(lane(front), 0.0)
        self.s.set_mix("test_voice", mute=False)
        self.s.set_mix("sediment", solo=True)
        self.assertEqual(lane(front), 0.0)
        self.assertEqual(lane(extra), 0.0)
        self.assertGreater(lane(bed), 0.0)
        self.s.set_mix("sediment", solo=False)
        self.assertGreater(lane(front), 0.0)
        self.assertEqual(self.s.allow_new_player(type(front)) is None, True)
        self.engine.dsp_avg = 65.0
        self.assertIn("would reach", self.s.allow_new_player(type(front)))

    def test_a_plain_tap_toggles_an_instrument_on_and_off(self):
        """0.10.0 (Roy): no Shift needed; a tap starts an instrument, a tap on a playing one stops it."""
        self.chooser()
        self.pick("sediment")
        self.pick("orbital")
        self.assertEqual({type(i).id for i in self.s.players()}, {"mycelium", "sediment", "orbital"})
        self.assertEqual(type(self.s.instrument).id, "orbital", "the newest is in front")
        self.assertTrue(self.s.selector_open, "the page stays open for mixing")
        self.pick("sediment")                           # playing in the background: stops
        self.assertEqual({type(i).id for i in self.s.players()}, {"mycelium", "orbital"})
        self.pick("orbital")                            # the front one stops: another comes to the front
        self.assertEqual([type(i).id for i in self.s.players()], ["mycelium"])
        self.pick("mycelium")                           # the only one: stays
        self.assertEqual(len(self.s.players()), 1)
        self.assertTrue(any("only instrument playing" in l for l in self.log))

    def test_holding_all_off_asks_for_the_audio_to_be_reopened(self):
        """0.10.1a16 (gig readiness): a deliberate hold, not a tap."""
        asked = []
        self.s.panic_audio = lambda: asked.append(1)
        self.s.handle(ev(LPP, "press", "right_7"))                 # All off
        self.advance(1.0)
        self.s.handle(ev(LPP, "release", "right_7"))
        self.advance(3.0)
        self.assertEqual(asked, [], "a short press does nothing more")
        self.s.handle(ev(LPP, "press", "right_7"))
        self.advance(2.5)
        self.assertEqual(asked, [1])
        self.advance(2.0)
        self.assertEqual(asked, [1], "once per hold")
        self.s.handle(ev(LPP, "release", "right_7"))

    def test_extra_instruments_hear_that_the_audio_server_was_replaced(self):
        self.s.select("sediment", keep=True)
        self.s.select("orbital", keep=True)
        extra = next(iter(self.s.extras))
        seen = []
        extra.engine_replaced = lambda: seen.append(1)
        self.s.engine_replaced(self.engine)
        self.assertEqual(seen, [1])

    def test_the_top_row_selects_the_instrument_in_front(self):
        self.s.select("sediment", keep=True)
        self.s.open_selector(True)
        rows = self.s._mix_rows()
        self.assertEqual(rows["front"], 0, "the free top row")
        col = [c.id for c in self.s.choices].index("mycelium")
        self.s.handle(ev(LPP, "press", "pad", 127, col, rows["front"]))
        self.assertEqual(type(self.s.instrument).id, "mycelium")
        self.assertEqual(type(self.s.bed).id, "sediment", "nothing stopped")
        self.assertTrue(self.s.selector_open)
        driver = self.midi.driver(LPP)
        leds = self.s.desired_leds(LPP)
        self.assertEqual(leds[driver.led_index("pad", col, rows["front"])], (127, 127, 127))
        other = [c.id for c in self.s.choices].index("sediment")
        self.assertNotEqual(leds[driver.led_index("pad", other, rows["front"])], (127, 127, 127))

    def test_level_bars_on_the_pads_and_the_trim(self):
        self.s.select("sediment", keep=True)
        self.s.open_selector(True)
        rows = self.s._mix_rows()
        self.assertEqual(rows["mute"], self.s.selector_row - 1)
        self.assertEqual(rows["bars"], [self.s.selector_row - k for k in (2, 3, 4, 5)])
        col = [c.id for c in self.s.choices].index("mycelium")
        self.s.handle(ev(LPP, "press", "pad", 127, col, rows["bars"][1]))    # second row: -12 dB
        self.assertEqual(self.s.mix_db(self.s.bed), -12.0)
        driver = self.midi.driver(LPP)
        leds = self.s.desired_leds(LPP)
        lit = [leds[driver.led_index("pad", col, y)][1] > 20 for y in rows["bars"]]
        self.assertEqual(lit, [True, True, False, False])
        self.s.handle(ev(LPP, "press", "pad", 127, col, rows["bars"][1]))    # the same row again: a step down
        self.assertEqual(self.s.mix_db(self.s.bed), -24.0)
        # the trim only applies while several instruments play
        sed = self.s.instrument
        self.assertAlmostEqual(self.engine.lane_amps[sed.host.lane], 10 ** (4 / 20))
        self.s.stop_player(type(self.s.bed))
        self.s.tick()
        self.assertAlmostEqual(self.engine.lane_amps[sed.host.lane], 1.0)

    def test_prism_hears_the_ticked_instruments_only(self):
        self.s.select("sediment", keep=True)             # sediment in front, mycelium behind
        self.s.select("orbital", keep=True)              # orbital front, sediment behind, mycelium extra
        self.s.select("prism", keep=True)
        prism = self.s.instrument
        self.s.set_from_screen("prism.lens", 1)
        self.s.set_from_screen("prism.from_sediment", 0)
        self.s.tick()
        ids = [i for i, _ in prism.lens_sources()]
        self.assertEqual(sorted(ids), ["mycelium", "orbital"])
        self.s.set_from_screen("prism.replace", 1)
        self.s.tick()
        quiet = [type(i).id for i in self.s.players() if prism.silences(i)]
        self.assertEqual(sorted(quiet), ["mycelium", "orbital"], "Replace only mutes what PRISM takes in")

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


class MemorySourceTests(unittest.TestCase):
    setUp = BedTests.setUp
    advance = BedTests.advance

    def sources(self):
        return self.engine.sources

    def test_sediment_records_mycelium_in_the_background(self):
        myc = self.s.instrument
        self.s.select("sediment", keep=True)
        self.advance(0.2)
        self.assertEqual(self.sources()[-1], {"src_in": 1.0, "src_other": 0.0},
                         "the input, as before")
        self.s.set_from_screen("sediment.source", 1)       # Other instrument
        last = self.sources()[-1]
        self.assertEqual(last["src_other"], 1.0)
        self.assertEqual(last["src_in"], 0.0)
        self.assertEqual(last["other_bus"], self.engine.lane_buses[myc.host.lane])
        self.s.set_from_screen("sediment.source", 2)       # Both
        self.assertEqual((self.sources()[-1]["src_in"], self.sources()[-1]["src_other"]), (1.0, 1.0))
        n = len(self.sources())
        self.advance(0.5)
        self.assertEqual(len(self.sources()), n, "sent only when something changes")
        self.s.stop_bed()                                   # nothing else plays now
        self.advance(0.1)
        self.assertEqual(self.sources()[-1], {"src_in": 1.0, "src_other": 0.0})
        self.assertTrue(any("no other instrument" in line for line in self.log))

    def test_in_the_background_it_records_the_front_one(self):
        self.s.select("sediment")
        self.advance(1.5)
        sed = self.s.instrument
        self.s.set_from_screen("sediment.source", 1)
        self.s.select("mycelium", keep=True)                # SEDIMENT now in the background
        self.advance(0.1)
        myc = self.s.instrument
        self.assertIs(self.s.bed, sed)
        self.assertEqual(self.sources()[-1]["other_bus"], self.engine.lane_buses[myc.host.lane])

    def test_a_preset_leaves_the_source_alone(self):
        self.s.select("sediment", keep=True)
        self.s.set_from_screen("sediment.source", 2)
        self.assertNotIn("sediment.source", self.s.instrument_values())
        self.s.apply_values({})                             # defaults
        self.assertEqual(self.s.params.value("sediment.source"), 2)

    def test_the_choice_is_on_the_memory_tab(self):
        self.s.select("sediment", keep=True)
        tabs = dict((g[0], g[2]) for g in self.s.instrument.control_groups())
        self.assertIn("sediment.source", tabs["Memory"])
        self.assertEqual(self.s.params["sediment.source"].labels,
                         ("Input", "Other instrument", "Both"))


class BackgroundSettingsTests(unittest.TestCase):
    """0.10.1a4 (Roy's System page: KeyError 'resonance.coupling' 92 times): an instrument
    behind the front one sets its own parameters, not the front instrument's."""

    def test_resonance_behind_the_front_one_starts_in_rhythm_mode_without_errors(self):
        from biome.instruments.resonance import Resonance
        midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        midi.poll(force=True)
        now = [100.0]
        log = []
        s = PlaySession(LaneFake(), midi, build_parameters(Mycelium, -18.0), load_mapping("mycelium"),
                        Mycelium, log=log.append, clock=lambda: now[0], choices=list(INSTRUMENTS.values()),
                        switch_fade_s=1.0)
        from biome.instruments.orbital import Orbital
        for cls in (Resonance, Orbital):               # RESONANCE ends up behind ORBITAL
            s.toggle_player(cls)
            for _ in range(60):
                now[0] += 0.1
                s.tick()
        (extra,) = [x for x in (s.bed, *s.extras) if isinstance(x, Resonance)]
        self.assertTrue(extra.rhythm)
        self.assertEqual(extra.params.value("resonance.coupling"), 0.0)
        extra.host.set_from_screen("resonance.tempo", 120)             # (this raised a KeyError)
        self.assertEqual(extra.params.value("resonance.tempo"), 120)
        extra.set_rhythm(False)
        self.assertGreater(extra.params.value("resonance.coupling"), 0.0, "Coupling comes back")

    def test_a_stale_changed_id_from_another_instrument_does_not_break_tick(self):
        midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        midi.poll(force=True)
        now = [100.0]
        log = []
        s = PlaySession(LaneFake(), midi, build_parameters(Mycelium, -18.0), load_mapping("mycelium"),
                        Mycelium, log=log.append, clock=lambda: now[0], choices=list(INSTRUMENTS.values()),
                        switch_fade_s=1.0)
        s._changed["resonance.coupling"] = now[0]               # left over from a role swap
        s._glide["resonance.coupling"] = (0.0, 1.0, now[0], 1.0, 0.5)
        for _ in range(10):
            now[0] += 0.3
            s.tick()                                            # raised KeyError before
        self.assertEqual(s._changed, {})
        self.assertNotIn("resonance.coupling", s._glide)


if __name__ == "__main__":
    unittest.main()


class PrismLensTests(unittest.TestCase):
    """PRISM PR-D (0.9.0a6): the Instrument source and Replace."""
    setUp = BedTests.setUp
    advance = BedTests.advance

    def test_shift_and_the_top_row_toggle_what_prism_hears(self):
        """0.10.1a11 (Roy: PRISM's Hear ticks on the Launchpad)."""
        myc, prism = self.start()                          # PRISM in front, MYCELIUM behind
        self.assertEqual(self.s.hear_ticked("mycelium"), True, "ticked by default")
        self.assertIsNone(self.s.hear_ticked("prism"))
        self.s.open_selector(True)
        rows = self.s._mix_rows()
        col = [c.id for c in self.s.choices].index("mycelium")
        driver = self.midi.driver(LPP)
        self.s.handle(ev(LPP, "press", "corner_top_left"))               # Shift
        self.s.handle(ev(LPP, "press", "pad", 127, col, rows["front"]))
        self.s.handle(ev(LPP, "release", "corner_top_left"))
        self.assertEqual(self.s.hear_ticked("mycelium"), False)
        self.assertIs(self.s.instrument, prism, "nothing came to the front")
        self.assertTrue(any("no longer hears" in l for l in self.log))
        self.s.handle(ev(LPP, "press", "corner_top_left"))
        self.s.handle(ev(LPP, "press", "pad", 127, col, rows["front"]))
        self.s.handle(ev(LPP, "release", "corner_top_left"))
        self.assertEqual(self.s.hear_ticked("mycelium"), True)
        self.assertEqual(self.s.desired_leds(LPP)[driver.led_index("pad", col, rows["front"])], (90, 0, 127))

    def prism_sets(self):
        return [c[2] for c in self.engine.calls if c[0] == "synth_set" and "s_lens" in c[2]]

    def start(self):
        myc = self.s.instrument
        self.s.select("prism", keep=True)         # MYCELIUM behind, PRISM in front
        self.advance(2.0)
        return myc, self.s.instrument

    def test_the_instrument_source_listens_to_the_other_lane(self):
        myc, prism = self.start()
        synth = [c for c in self.engine.of("synth_on") if c[2] == "biome_prism"][-1]
        self.assertEqual(synth[3]["s_lens"], 1.0, "on by default since 0.10.0 (it hears what plays)")
        self.s.set_from_screen("prism.lens", 0)
        self.s.set_from_screen("prism.lens", 1)
        self.advance(0.2)
        self.assertEqual(prism._sent["s_lens"], 1.0)
        self.assertEqual(prism._sent["lens_bus"], float(self.engine.lane_buses[myc.host.lane]))
        self.assertEqual(self.engine.lane_amps[myc.host.lane], self.s.bed_amp(), "Blend: still heard as well")

    def test_replace_silences_the_other_instrument_and_blend_brings_it_back(self):
        myc, prism = self.start()
        self.s.set_from_screen("prism.lens", 1)
        self.s.set_from_screen("prism.replace", 1)
        self.advance(0.2)
        self.assertEqual(self.engine.lane_amps[myc.host.lane], 0.0)
        self.s.set_from_screen("prism.replace", 0)
        self.advance(0.2)
        self.assertGreater(self.engine.lane_amps[myc.host.lane], 0.0)
        self.s.set_from_screen("prism.replace", 1)
        self.s.set_from_screen("prism.lens", 0)       # Replace without the source does nothing
        self.advance(0.2)
        self.assertGreater(self.engine.lane_amps[myc.host.lane], 0.0)

    def test_instrument_heard_direct_sets_how_much_of_the_other_lane_is_heard(self):
        """0.10.2a3: between Blend (1) and Replace (0)."""
        myc, prism = self.start()
        self.s.set_from_screen("prism.lens", 1)
        self.advance(0.2)
        full = self.engine.lane_amps[myc.host.lane]
        self.s.set_from_screen("prism.direct", 0.5)
        self.advance(0.2)
        self.assertAlmostEqual(self.engine.lane_amps[myc.host.lane], full * 0.5)
        self.s.set_from_screen("prism.replace", 1)
        self.advance(0.2)
        self.assertEqual(self.engine.lane_amps[myc.host.lane], 0.0, "Replace is still silent")
        self.s.set_from_screen("prism.replace", 0)
        self.s.set_from_screen("prism.lens", 0)
        self.advance(0.2)
        self.assertAlmostEqual(self.engine.lane_amps[myc.host.lane], full, msg="not taken in: untouched")

    def test_with_nothing_else_playing_it_says_so_and_stays_silent_on_that_source(self):
        self.s.select("prism")
        self.advance(2.0)
        prism = self.s.instrument
        self.advance(0.2)
        self.assertEqual(prism._sent["s_lens"], 0.0)
        self.assertTrue(any("start another instrument" in l for l in self.log))
        self.assertTrue(any("none playing" in l for l in prism.visual_state()["info"]))

    def test_prism_in_the_background_can_split_the_front_instrument(self):
        self.s.select("prism")
        self.advance(2.0)
        prism = self.s.instrument
        self.s.set_from_screen("prism.lens", 1)
        self.s.select("mycelium", keep=True)           # PRISM behind, MYCELIUM in front
        self.advance(2.0)
        front = self.s.instrument
        self.assertIs(self.s.bed, prism)
        self.assertEqual(prism._sent["lens_bus"], float(self.engine.lane_buses[front.host.lane]))

    def test_lens_buttons_and_chips(self):
        myc, prism = self.start()
        self.s.set_from_screen("prism.lens", 0)
        self.s.handle(ev(LPP, "press", "left_6", 127))
        self.s.handle(ev(LPP, "release", "left_6", 0))
        self.s.handle(ev(LPP, "press", "left_7", 127))
        self.s.handle(ev(LPP, "release", "left_7", 0))
        self.assertEqual((prism.params.value("prism.lens"), prism.params.value("prism.replace")), (1, 1))
        prism.handle_touch("replace", None)
        self.assertEqual(prism.params.value("prism.replace"), 0)
        self.assertEqual(prism.visual_state()["sources"][2], True)
