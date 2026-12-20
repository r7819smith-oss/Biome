"""RESONANCE Rhythm mode, RS-D: the kit voicing, the loop's bookkeeping, recording and
playing hits on the tempo, and the controls. Fake engine; the sound is judged by ear."""

import unittest

from biome.instruments.resonance import KIT, OBJECTS, Resonance
from biome.instruments.resonance_rhythm import GRID_BEATS, MAX_EVENTS, Loop
from biome.instruments.resonance import MATERIAL_COLOURS
from test_resonance import Base, LCX, LPP, ev


class LoopTests(unittest.TestCase):
    def test_nothing_runs_until_recording_starts(self):
        loop = Loop()
        self.assertEqual(loop.advance(1.0), [])
        self.assertFalse(loop.record(0, 1.0, 0.5, None))

    def test_a_hit_is_remembered_and_played_from_the_next_pass(self):
        loop = Loop()
        loop.start_recording(1)
        loop.advance(1.0)
        self.assertTrue(loop.record(3, 0.8, 0.5, None))
        self.assertEqual(loop.advance(1.0), [], "not played back in the pass it was played in")
        self.assertEqual(loop.advance(2.5), [], "the rest of the pass")
        got = loop.advance(1.0)                          # wraps into pass 1 and passes position 1.0
        self.assertEqual([h.obj for h in got], [3])
        self.assertEqual(len(loop.advance(4.0)), 1, "and once every pass")

    def test_timing_is_kept_or_snapped(self):
        for grid, expect in ((None, 1.1), (0.25, 1.0), (0.5, 1.0), (1.0, 1.0), (4.0, 0.0)):
            loop = Loop()
            loop.start_recording(1)
            loop.advance(1.1)
            loop.record(0, 1.0, 0.5, grid)
            self.assertAlmostEqual(loop.hits[0].pos, expect, places=2)

    def test_length_and_duplicate(self):
        loop = Loop()
        loop.start_recording(1)
        loop.advance(1.0)
        loop.record(0, 1.0, 0.5, 0.25)
        self.assertTrue(loop.duplicate())
        self.assertEqual((loop.bars, [h.pos for h in loop.hits]), (2, [1.0, 5.0]))
        self.assertTrue(loop.duplicate())
        self.assertEqual((loop.bars, len(loop)), (4, 4))
        self.assertFalse(loop.duplicate(), "4 bars is the longest")
        loop.set_bars(1)
        self.assertEqual({h.pos for h in loop.hits}, {1.0}, "shorter folds the hits back in")

    def test_overdub_keeps_going_and_adds(self):
        loop = Loop()
        loop.start_recording(1)
        loop.advance(0.5)
        loop.record(1, 1.0, 0.5, 0.25)
        loop.stop_recording()
        self.assertTrue(loop.running)
        loop.advance(4.0)
        loop.start_recording(1)                          # a loop going: it keeps its place
        self.assertTrue(loop.running and len(loop) == 1)
        loop.record(2, 1.0, 0.5, 0.25)
        self.assertEqual(len(loop), 2)

    def test_stopping_with_nothing_recorded_stops_the_clock(self):
        loop = Loop()
        loop.start_recording(2)
        loop.stop_recording()
        self.assertFalse(loop.running)

    def test_it_is_bounded_and_clear_empties_it(self):
        loop = Loop()
        loop.start_recording(1)
        for _ in range(MAX_EVENTS + 20):
            loop.record(0, 1.0, 0.5, 0.25)
        self.assertEqual(len(loop), MAX_EVENTS)
        loop.clear()
        self.assertEqual((len(loop), loop.running, loop.recording), (0, False, False))

    def test_a_long_stall_does_not_spin(self):
        loop = Loop()
        loop.start_recording(1)
        loop.record(0, 1.0, 0.5, 0.25)
        loop.advance(100.0)
        self.assertTrue(0 <= loop.phase < loop.length)

    def test_save_and_restore_ignore_bad_entries(self):
        loop = Loop()
        loop.restore({"bars": 4, "hits": [[1.0, 2, 0.5, 0.3], [1.0, 99, 0.5, 0.3], "x", [1, 2]]}, OBJECTS)
        self.assertEqual((loop.bars, len(loop)), (4, 1))
        loop.restore("rubbish", OBJECTS)
        self.assertEqual(len(loop), 0)


class RhythmTests(Base):
    def shift_record(self):
        self.s.handle(ev(LPP, "press", "corner_top_left", 127))
        self.s.handle(ev(LPP, "press", "left_8", 127))
        self.s.handle(ev(LPP, "release", "corner_top_left", 0))

    def rhythm_on(self):
        self.s.params["resonance.rhythm"].set(1)
        self.r.parameter_changed("resonance.rhythm")

    def test_clear_also_stops_rain(self):
        """Roy 2026-12-20: Rain kept playing after Clear. A cleared loop is silent."""
        self.rhythm_on()
        self.s.params["resonance.rain"].set(0.5)
        self.run_for(5.0)
        self.assertTrue(self.strikes(), "rain falls with no pattern")
        self.r.clear_loop()
        self.assertEqual(self.s.params.value("resonance.rain"), 0.0)
        n = len(self.strikes())
        self.run_for(10.0)
        self.assertEqual(len(self.strikes()), n)

    def test_all_off_also_stops_rain(self):
        self.rhythm_on()
        self.s.params["resonance.rain"].set(0.5)
        self.s.all_off()
        self.assertEqual(self.s.params.value("resonance.rain"), 0.0)

    def test_rain_follows_tempo(self):
        self.rhythm_on()
        self.s.params["resonance.rain"].set(0.5)
        self.s.params["resonance.density"].set(0.5)
        counts = []
        for bpm in (60, 200):
            self.s.params["resonance.tempo"].set(bpm)
            n = len(self.strikes())
            self.run_for(30.0)
            counts.append(len(self.strikes()) - n)
        self.assertGreater(counts[1], counts[0] * 1.8)

    def test_the_kit_is_crisp(self):
        self.press(0, 7)
        normal = self.strikes()[-1][3]
        self.rhythm_on()
        self.run_for(0.1)
        self.press(0, 7)
        kit = self.strikes()[-1][3]
        self.assertEqual(kit["material"], KIT[3][0], "the bottom row are kicks: membrane")
        self.assertLess(kit["decay"], normal["decay"])
        self.assertGreaterEqual(kit["damping"], KIT[3][3])
        self.assertLess(kit["freq"], normal["freq"], "an octave down")
        self.run_for(0.1)
        self.press(0, 0)
        self.assertEqual(self.strikes()[-1][3]["material"], KIT[0][0], "the top row are ticks: metal")
        self.assertGreater(self.strikes()[-1][3]["freq"], normal["freq"])

    def test_the_picture_shows_the_kit_and_materials_cannot_change_in_it(self):
        self.rhythm_on()
        mats = {n[3] for n in self.r.visual_state()["nodes"]}
        self.assertEqual(mats, {k[0] for k in KIT})
        before = list(self.r.materials)
        self.s.handle(ev(LPP, "press", "corner_top_left", 127))
        self.press(0, 7)
        self.s.handle(ev(LPP, "release", "corner_top_left", 0))
        self.assertEqual(self.r.materials, before)
        self.assertTrue(any("kit" in t for t in self.logged))

    def test_the_record_buttons_record_the_loop_in_rhythm_mode(self):
        """Roy pressed the buttons labelled Record and got the master recording."""
        master = []
        self.s.record_toggle = lambda: master.append(1)
        self.s.handle(ev(LPP, "press", "left_8", 127))              # Launchpad Pro Record
        self.assertEqual(master, [1], "Rhythm off: the master recording, as always")
        self.rhythm_on()
        self.s.handle(ev(LPP, "press", "left_8", 127))
        self.assertTrue(self.r.loop.recording)
        self.assertEqual(master, [1], "Rhythm on: the loop, not the master recording")
        self.s.handle(ev(LCX, "press", "record", 127))              # Launch Control Record
        self.assertFalse(self.r.loop.recording)
        self.assertEqual(master, [1])

    def test_on_the_samples_page_record_still_records_a_sound(self):
        master = []
        self.s.record_toggle = lambda: master.append(1)
        self.rhythm_on()
        self.s.nav.page = "samples"
        self.assertFalse(self.r.intercept_shared("record"))
        self.s.nav.page = "play"

    def test_record_needs_rhythm_mode_first(self):
        self.r.handle_touch("loop_record", True)
        self.assertFalse(self.r.loop.recording)
        self.assertTrue(any("Rhythm mode on first" in t for t in self.logged))

    def play_a_loop(self):
        self.s.params["resonance.tempo"].set(120)        # 2 beats a second
        self.s.params["resonance.loop_bars"].set(0)      # 1 bar = 2 seconds
        self.s.params["resonance.loop_quantise"].set(1)  # 1/16
        self.shift_record()                              # Rhythm on
        self.assertTrue(self.r.rhythm)
        self.s.handle(ev(LPP, "press", "left_8", 127))   # Record
        self.assertTrue(self.r.loop.recording)
        self.run_for(0.5)
        self.press(0, 7)                                 # a kick at beat 1
        self.run_for(1.0)
        self.press(2, 3)                                 # something at beat 3
        self.s.handle(ev(LPP, "press", "left_8", 127))   # stop; it keeps looping

    def test_recording_then_playing_back_on_the_tempo(self):
        self.play_a_loop()
        self.assertFalse(self.r.loop.recording)
        self.assertEqual(len(self.r.loop), 2)
        n = len(self.strikes())
        self.run_for(8.0)
        played = len(self.strikes()) - n
        self.assertGreaterEqual(played, 6, "two hits a bar over four bars (less the first pass)")
        self.assertLessEqual(played, 8)
        times = [c for c in self.engine.of("synth_on")][n:]
        self.assertTrue(all(c[3]["amp"] > 0 for c in times))

    def test_playback_follows_the_tempo(self):
        self.play_a_loop()
        self.s.params["resonance.tempo"].set(60)         # half the speed
        n = len(self.strikes())
        self.run_for(8.0)
        slow = len(self.strikes()) - n
        self.assertLessEqual(slow, 4)

    def test_rhythm_off_pauses_and_on_resumes_the_loop(self):
        self.play_a_loop()
        self.shift_record()                              # Rhythm off
        self.assertFalse(self.r.rhythm)
        self.run_for(0.1)
        n = len(self.strikes())
        self.run_for(4.0)
        self.assertEqual(len(self.strikes()), n)
        self.assertEqual(len(self.r.loop), 2, "kept")
        self.shift_record()
        self.run_for(4.0)
        self.assertGreater(len(self.strikes()), n)

    def test_clear_button_clears_the_loop_and_shift_clear_silences(self):
        self.play_a_loop()
        self.s.handle(ev(LPP, "press", "left_3", 127))   # Clear
        self.assertEqual(len(self.r.loop), 0)
        self.assertFalse(self.r.clearing)
        self.s.handle(ev(LPP, "press", "corner_top_left", 127))
        self.s.handle(ev(LPP, "press", "left_3", 127))   # Shift + Clear: silence one object
        self.s.handle(ev(LPP, "release", "corner_top_left", 0))
        self.assertTrue(self.r.clearing)

    def test_quantise_and_length_buttons_step_and_show(self):
        self.rhythm_on()
        names = []
        for _ in range(5):
            self.s.handle(ev(LPP, "press", "left_5", 127))
            names.append(self.r.quantise_name())
        self.assertEqual(names, ["1/8", "1/4", "1 bar", "Free", "1/16"])
        self.s.handle(ev(LPP, "press", "left_6", 127))
        self.assertEqual((self.r.loop.bars, self.r.visual_state()["rhythm"][5:7]), (4, (4, "1/16")))
        self.s.handle(ev(LPP, "press", "left_6", 127))
        self.assertEqual(self.r.loop.bars, 1)
        self.assertTrue(any("Quantise 1/16" in line for line in self.r._info()))

    def test_duplicate_chip_doubles_the_loop(self):
        self.play_a_loop()
        self.r.handle_touch("loop_duplicate", True)
        self.assertEqual((len(self.r.loop), self.r.loop.bars), (4, 2))
        self.assertEqual(int(self.s.params.value("resonance.loop_bars")), 1)

    def test_duplicate_button_toggles_coupling_and_rhythm_starts_with_it_off(self):
        self.s.params["resonance.coupling"].set(0.5)
        self.rhythm_on()
        self.assertEqual(self.s.params.value("resonance.coupling"), 0.0)
        self.s.handle(ev(LPP, "press", "left_4", 127))
        self.assertEqual(self.s.params.value("resonance.coupling"), 0.5)
        self.s.handle(ev(LPP, "press", "left_4", 127))
        self.assertEqual(self.s.params.value("resonance.coupling"), 0.0)
        self.s.params["resonance.rhythm"].set(0)
        self.r.parameter_changed("resonance.rhythm")
        self.assertEqual(self.s.params.value("resonance.coupling"), 0.5, "back when Rhythm ends")

    def test_shift_record_toggles_rhythm_and_plain_record_does_not(self):
        self.shift_record()
        self.assertTrue(self.r.rhythm)
        self.assertFalse(self.r.loop.recording)
        self.shift_record()
        self.assertFalse(self.r.rhythm)

    def test_tempo_buttons(self):
        self.s.handle(ev(LCX, "press", "track_right", 127))
        self.assertEqual(self.s.params.value("resonance.tempo"), 91)
        self.s.handle(ev(LPP, "press", "corner_top_left", 127))
        self.s.handle(ev(LCX, "press", "track_left", 127))
        self.s.handle(ev(LPP, "release", "corner_top_left", 0))
        self.assertEqual(self.s.params.value("resonance.tempo"), 81)

    def test_the_loop_is_in_the_scene_state_and_the_picture(self):
        self.play_a_loop()
        state = self.r.save_state()
        self.assertEqual(len(state["loop"]["hits"]), 2)
        v = self.r.visual_state()["rhythm"]
        self.assertEqual((v[0], v[1], v[2], v[4], v[5]), (True, False, True, 2, 1))
        self.r.loop.clear()
        self.r.restore_state(state)
        self.assertEqual(len(self.r.loop), 2)
        self.assertTrue(self.r.loop.running, "restored into Rhythm mode: it plays")

    def test_screen_buttons_work(self):
        self.r.handle_touch("rhythm", True)
        self.assertTrue(self.r.rhythm)
        self.r.handle_touch("loop_record", True)
        self.assertTrue(self.r.loop.recording)
        self.run_for(0.2)
        self.r.handle_touch("pad", (0, 7, True))
        self.r.handle_touch("pad", (0, 7, False))
        self.r.handle_touch("loop_record", True)
        self.assertEqual(len(self.r.loop), 1)
        self.r.handle_touch("loop_clear", True)
        self.assertEqual(len(self.r.loop), 0)

    def test_loop_hits_are_not_recorded_again(self):
        self.play_a_loop()
        self.s.handle(ev(LPP, "press", "left_8", 127))   # overdub on
        self.run_for(6.0)
        self.assertEqual(len(self.r.loop), 2, "replayed hits are not added again")


class DevelopTests(Base):
    def setUp(self):
        super().setUp()
        self.s.params["resonance.rhythm"].set(1)
        self.r.parameter_changed("resonance.rhythm")
        self.s.params["resonance.tempo"].set(120)
        self.s.params["resonance.loop_bars"].set(0)
        self.r.handle_touch("loop_record", True)
        self.run_for(0.5)
        for x, y in ((0, 7), (2, 5), (4, 3), (6, 1)):
            self.press(x, y)
            self.run_for(0.4)
        self.r.handle_touch("loop_record", True)
        self.assertEqual(len(self.r.loop), 4)

    def count(self, seconds, **params):
        for k, v in params.items():
            self.s.params["resonance." + k].set(v)
        n = len(self.strikes())
        self.run_for(seconds)
        return len(self.strikes()) - n

    def test_development_zero_plays_what_was_recorded(self):
        self.assertEqual(self.count(8.0), self.count(8.0), "steady, nothing extra")

    def test_dropout_removes_hits_and_ratchet_adds_them(self):
        base = self.count(16.0)
        dropped = self.count(16.0, development=1.0, dropout=1.0, ratchet=0.0, glitch=0.0, crawl=0.0,
                             displacement=0.0)
        self.assertLess(dropped, base)
        self.count(0.1, development=0.0)
        more = self.count(16.0, development=1.0, dropout=0.0, ratchet=1.0, glitch=0.0, crawl=0.0,
                          displacement=0.0)
        self.assertGreater(more, base)

    def test_crawl_strikes_other_objects_and_everything_is_bounded(self):
        self.s.params["resonance.coupling"].set(0.0)
        self.count(0.1, development=1.0, crawl=1.0, ratchet=1.0, glitch=1.0, displacement=1.0)
        self.run_for(20.0)
        self.assertLessEqual(len(self.r._pending), 24)
        objs = {c[3].get("freq") for c in self.strikes()}
        self.assertGreater(len(objs), 4)

    def test_the_loop_itself_is_untouched_and_reset_brings_it_back(self):
        before = [(h.pos, h.obj) for h in self.r.loop.hits]
        self.count(8.0, development=1.0)
        self.assertEqual([(h.pos, h.obj) for h in self.r.loop.hits], before)
        self.r.handle_touch("develop_reset", True)
        self.assertEqual(self.s.params.value("resonance.development"), 0.0)

    def test_shift_pad_launch_control_shift_gives_knob_layer_2(self):
        self.assertEqual(self.r.resolve("resonance.tension"), "resonance.tension")
        self.r.handle_button("shift", True)
        self.assertEqual(self.r.resolve("resonance.tension"), "resonance.ratchet")
        self.assertEqual(self.r.resolve("resonance.movement"), "resonance.crawl")
        self.r.handle_button("shift", False)                      # a quick tap latches it
        self.assertEqual(self.r.resolve("resonance.damping"), "resonance.dropout")
        self.r.handle_button("shift", True)
        self.r.handle_button("shift", False)
        self.assertEqual(self.r.resolve("resonance.damping"), "resonance.damping")

    def test_the_approved_layer_2_map_and_the_row_under_the_grid(self):
        self.r.handle_button("shift", True)
        got = {k: self.r.resolve("resonance." + k) for k in ("coupling", "transfer", "modulation", "bright",
                                                             "ring", "harmonic", "noise")}
        self.assertEqual(got, {"coupling": "resonance.sample_length", "transfer": "resonance.sample_start",
                               "modulation": "resonance.tempo", "bright": "resonance.level_6",
                               "ring": "resonance.key", "harmonic": "resonance.scale",
                               "noise": "resonance.loop_level"})
        self.assertTrue(any("KNOB LAYER 2" in t for t in self.r._info()))
        self.r.handle_button("shift", False)
        self.r.handle_button("shift", True)
        self.r.handle_button("shift", False)
        self.s.handle(ev(LPP, "press", "track_select_4", 127))
        self.assertAlmostEqual(self.s.params.value("resonance.development"), 0.45)
        self.s.handle(ev(LPP, "press", "track_select_1", 127))
        self.assertEqual(self.s.params.value("resonance.development"), 0.0)

    def test_input_strikes_and_coupled_strikes_are_never_recorded_into_the_loop(self):
        """Roy (12-12): the loop must not capture other instruments. The microphone can hear
        them, so a strike from the input is played but not remembered."""
        self.r.handle_touch("loop_clear", True)
        self.r.handle_touch("loop_record", True)
        self.run_for(0.3)
        self.r.strike(3, 0.5, 0.8, record=False)
        self.assertEqual(len(self.r.loop), 0)
        self.r.strike(3, 0.5, 0.8, hops=1)
        self.assertEqual(len(self.r.loop), 0)
        self.r.strike(3, 0.5, 0.8)
        self.assertEqual(len(self.r.loop), 1)

    def test_silence_all_and_the_row_under_the_grid_outside_rhythm_mode(self):
        self.press(0, 7)
        self.s.handle(ev(LCX, "press", "button_upper", 127, 6))
        self.assertTrue(all(e == 0 for e in self.r.energy))
        self.s.params["resonance.rhythm"].set(0)
        self.r.parameter_changed("resonance.rhythm")
        self.s.handle(ev(LPP, "press", "track_select_2", 127))
        self.assertIn(1, self.r.muted)


class RainAndSilenceTests(Base):
    def rhythm_on(self):
        self.s.params["resonance.rhythm"].set(1)
        self.r.parameter_changed("resonance.rhythm")

    def drops(self, seconds):
        n = len(self.strikes())
        self.run_for(seconds)
        return len(self.strikes()) - n

    def test_rain_is_off_by_default_and_needs_rhythm_mode(self):
        self.rhythm_on()
        self.assertEqual(self.drops(10.0), 0)
        self.s.params["resonance.rain"].set(0.8)
        self.s.params["resonance.rhythm"].set(0)
        self.r.parameter_changed("resonance.rhythm")
        self.assertEqual(self.drops(10.0), 0, "only in Rhythm mode")

    def test_rain_falls_quietly_denser_with_density_and_is_never_recorded(self):
        self.rhythm_on()
        self.s.params["resonance.rain"].set(0.6)
        self.s.params["resonance.density"].set(0.1)
        few = self.drops(20.0)
        self.s.params["resonance.density"].set(1.0)
        many = self.drops(20.0)
        self.assertGreater(few, 0)
        self.assertGreater(many, few * 3)
        self.assertLessEqual(many, 20 * 16, "bounded by the strike limit")
        self.r.handle_touch("loop_record", True)
        self.run_for(5.0)
        self.assertEqual(len(self.r.loop), 0, "rain is not remembered")

    def test_layer_2_strip_8_is_rain_and_density_and_silence_all_reaches_the_background(self):
        self.r.handle_button("shift", True)
        self.assertEqual(self.r.resolve("resonance.energy"), "resonance.rain")
        self.assertEqual(self.r.resolve("resonance.random"), "resonance.density")
        self.r.handle_button("shift", False)
        self.r.handle_button("shift", True)
        self.r.handle_button("shift", False)

        class Bed:
            cleared = 0
            name = "MYCELIUM"

            def release_all(self):
                Bed.cleared += 1
        self.r.host.bed = Bed()
        self.r.handle_touch("silence_all", True)
        self.assertEqual(Bed.cleared, 1)
        self.assertTrue(any("MYCELIUM" in t and "background" in t for t in self.logged))


class KnobColourTests(Base):
    def test_knobs_wear_the_selected_voice_and_follow_layer_2(self):
        r = self.r
        wood = r.control_colour("resonance.tension", (1, 1, 1))
        self.press(2, 0)                                 # an object made of something else
        obj = r.selected
        r.materials[obj] = 2
        self.assertEqual(r.control_colour("resonance.tension", (1, 1, 1)),
                         tuple(c // 2 for c in MATERIAL_COLOURS[2]))
        self.assertNotEqual(r.control_colour("resonance.ring", (1, 1, 1)), wood)
        self.assertEqual(r.control_colour("fx.reverb_size", (9, 9, 9)), (9, 9, 9), "other knobs unchanged")
        r.handle_button("shift", True)
        self.assertEqual(r.control_colour("resonance.bright", (1, 1, 1)),
                         tuple(c // 2 for c in MATERIAL_COLOURS[5]), "Stone level")
        self.assertEqual(r.control_colour("resonance.tension", (1, 1, 1)), (100, 45, 30), "rhythm")
        self.assertEqual(r.control_colour("resonance.modulation", (1, 1, 1)), (90, 60, 120), "tempo")


class FactoryPresetTests(Base):
    """RS-F: the factory presets recall, name only real parameters, stay in range and play safely."""

    def test_every_factory_preset_recalls_and_plays_safely(self):
        import tempfile
        from pathlib import Path
        from biome.core.presets import PresetStore
        store = PresetStore(Path(tempfile.mkdtemp()))
        names = [p.name for p in store.list("resonance") if p.kind == "factory"]
        self.assertGreaterEqual(len(names), 8)
        for name in names:
            info = store.find("resonance", name, "factory")
            values = store.load(info, "resonance")
            for pid, v in values.items():
                self.assertIn(pid, self.s.params, f"{name}: {pid}")
                p = self.s.params[pid]
                self.assertTrue(p.minimum <= v <= p.maximum, f"{name}: {pid}={v}")
            self.r.release_all()
            for pid, v in values.items():
                self.s.set_from_screen(pid, v)
            self.r.parameter_changed("resonance.rhythm")
            n = len(self.strikes())
            for x, y in ((0, 7), (2, 5), (4, 3), (6, 1), (7, 0), (1, 2)):
                self.press(x, y)
                self.run_for(0.3)
            self.run_for(6.0)
            self.assertGreater(len(self.strikes()), n, name)
            for c in self.strikes()[n:]:
                self.assertLessEqual(c[3]["amp"], 0.25, name)
            self.s.set_from_screen("resonance.rhythm", 0)
            self.r.parameter_changed("resonance.rhythm")


if __name__ == "__main__":
    unittest.main()


class KitTests(Base):
    """RS-K1: kits, row levels and mutes, Tone. Fake engine; how they sound is judged by ear."""

    def setUp(self):
        super().setUp()
        self.s.params["resonance.rhythm"].set(1)
        self.r.parameter_changed("resonance.rhythm")
        self.run_for(0.1)

    def strike_row(self, y):
        self.press(0, y)
        self.run_for(0.1)
        return self.strikes()[-1][3]

    def test_classic_is_the_default_and_matches_the_old_table(self):
        from biome.instruments.resonance import KITS
        self.assertEqual(KITS[0][2], KIT)
        self.assertEqual(int(self.s.params.value("resonance.kit")), 0)
        self.assertEqual(self.r.kit(0), KIT[0])

    def test_every_kit_is_four_rows_of_valid_voices(self):
        from biome.instruments.resonance import KITS
        for name, names, rows in KITS:
            self.assertEqual((len(names), len(rows)), (4, 4), name)
            for material, pitch, ring, damping, hard, noise in rows:
                self.assertIn(material, range(6))
                self.assertTrue(0.1 <= pitch <= 2.0 and 0 < ring <= 1 and 0 <= damping <= 1, name)
                self.assertTrue(0 <= hard <= 1 and 0 <= noise <= 1, name)
                if name != "Classic":
                    self.assertLessEqual(hard, 0.5, "the new kits stay soft")
                    self.assertNotEqual(material, 2, "and use no metal")

    def test_a_new_kit_changes_the_voicing(self):
        classic = self.strike_row(7)
        self.s.params["resonance.kit"].set(1)
        wood = self.strike_row(7)
        self.assertEqual(wood["material"], 0)
        self.assertNotEqual(classic["material"], wood["material"])
        self.assertLess(wood["hard"], classic["hard"])

    def test_sub_never_goes_below_its_floor(self):
        self.s.params["resonance.kit"].set(4)
        self.assertGreaterEqual(self.strike_row(7)["freq"], 35.0)

    def test_row_level_scales_and_zero_is_silent(self):
        full = self.strike_row(7)["amp"]
        self.s.params["resonance.voice_4"].set(0.5)
        self.assertAlmostEqual(self.strike_row(7)["amp"], full * 0.5, places=6)
        self.s.params["resonance.voice_4"].set(0.0)
        n = len(self.strikes())
        self.press(0, 7)
        self.assertEqual(len(self.strikes()), n)

    def test_row_mute_silences_only_that_row_and_only_in_rhythm_mode(self):
        self.s.params["resonance.voice_mute_4"].set(1)
        n = len(self.strikes())
        self.press(0, 7)
        self.assertEqual(len(self.strikes()), n, "bottom row muted")
        self.press(0, 0)
        self.assertEqual(len(self.strikes()), n + 1, "top row still sounds")
        self.s.params["resonance.rhythm"].set(0)
        self.r.parameter_changed("resonance.rhythm")
        self.press(0, 7)
        self.assertEqual(len(self.strikes()), n + 2, "outside Rhythm mode the mute is ignored")

    def test_soft_tone_only_takes_away_top_end(self):
        self.s.params["resonance.kit"].set(1)
        normal = self.strike_row(0)
        self.s.params["resonance.kit_tone"].set(0.0)
        soft = self.strike_row(0)
        self.assertLess(soft["hard"], normal["hard"])
        self.assertLess(soft["noise"], normal["noise"])
        self.assertLessEqual(soft["bright"], 0.5)
        self.assertEqual(soft["freq"], normal["freq"])

    def test_launchpad_shift_pads_step_the_kit(self):
        self.s.handle(ev(LPP, "press", "corner_top_left", 127))
        self.s.handle(ev(LPP, "press", "track_select_6", 127))
        self.s.handle(ev(LPP, "release", "track_select_6", 0))
        self.assertEqual(int(self.s.params.value("resonance.kit")), 1)
        self.s.handle(ev(LPP, "press", "track_select_5", 127))
        self.s.handle(ev(LPP, "release", "track_select_5", 0))
        self.s.handle(ev(LPP, "press", "track_select_5", 127))
        self.s.handle(ev(LPP, "release", "corner_top_left", 0))
        self.assertEqual(int(self.s.params.value("resonance.kit")), 4, "wraps round backwards")
        self.assertEqual(self.s.params.value("resonance.development"), 0.0, "Shift pads do not change Development")

    def test_launch_control_upper_buttons_mute_kit_rows(self):
        """The shipped (sparse) mapping, not the legacy one the other tests use."""
        from biome.core.session import load_mapping
        from biome.core.parameters import build_parameters
        from biome.core.session import PlaySession
        s = PlaySession(self.engine, self.midi, build_parameters(Resonance, -18.0),
                        load_mapping("resonance"), Resonance, clock=lambda: self.now, log=self.logged.append)
        s.params["resonance.rhythm"].set(1)
        s.tick()
        s.handle(ev(LCX, "press", "button_upper", 127, 1))
        self.assertEqual(int(s.params.value("resonance.voice_mute_2")), 1)
        s.handle(ev(LCX, "press", "button_upper", 127, 1))
        self.assertEqual(int(s.params.value("resonance.voice_mute_2")), 0)
        enc = {(a["row"], a["strip"]): a["parameter"] for a in s.mapping["encoders"]["assign"]
               if a["device"] == LCX}
        self.assertEqual(enc[(1, 7)], "resonance.kit_tone")

    def test_kits_are_lifted_by_a_synth_gain_and_the_sculpture_is_not(self):
        from biome.instruments.resonance import KIT_GAIN_OUT, KITS
        self.assertEqual(len(KIT_GAIN_OUT), len(KITS))
        self.assertTrue(all(1.0 <= g <= 3.0 for g in KIT_GAIN_OUT), "bounded lift, nowhere near the synth's 4")
        for k, g in enumerate(KIT_GAIN_OUT):
            self.s.params["resonance.kit"].set(k)
            self.assertEqual(self.strike_row(7)["gain"], g)
        self.s.params["resonance.rhythm"].set(0)
        self.r.parameter_changed("resonance.rhythm")
        self.press(0, 7)
        self.assertNotIn("gain", self.strikes()[-1][3], "outside Rhythm mode the sound is as before")

    def test_the_engine_accepts_gain(self):
        from biome.engine.engine import AudioEngine
        for name in ("biome_res_modal", "biome_res_modal_s", "biome_res_modal_i"):
            self.assertIn("gain", AudioEngine.INSTRUMENT_SYNTHS[name])


def _loop_with(bars=1, hits=((0.0, 0), (1.0, 1), (2.0, 2), (3.0, 3))):
    loop = Loop()
    loop.start_recording(bars)
    for pos, obj in hits:
        loop.phase = pos
        loop.record(obj, 0.8, 0.5, None)
    loop.stop_recording()
    loop.phase, loop.passes = 0.0, 1          # as if one pass is done: recorded hits can play
    return loop


class PatternTests(unittest.TestCase):
    """RS-K2: four patterns, switching at the bar line, Copy and Variation."""

    def test_a_switch_waits_for_the_bar_line_and_lands_on_it(self):
        loop = _loop_with(2, ((0.5, 0), (4.5, 1)))
        loop.copy_to_next()
        loop.bank[1]["hits"][0].obj = 5
        loop.bank[1]["hits"][1].obj = 6
        loop.phase = 1.0
        loop.request(1)
        self.assertEqual(loop.active, 0, "not yet")
        got = loop.advance(2.0)                         # to beat 3: still bar 1
        self.assertEqual((loop.active, loop.pending), (0, 1))
        got = loop.advance(2.0)                         # crosses the bar line at 4.0, then 1.0 beat on
        self.assertEqual((loop.active, loop.pending), (1, None))
        self.assertAlmostEqual(loop.phase, 5.0)
        got = loop.advance(8.0)
        self.assertIn(6, [h.obj for h in got], "the new pattern plays")

    def test_the_new_pattern_plays_from_its_first_hit_after_the_bar_line(self):
        loop = _loop_with(1, ((0.0, 0), (2.0, 1)))
        loop.copy_to_next()
        loop.bank[1]["hits"][0].obj, loop.bank[1]["hits"][1].obj = 7, 8
        loop.phase = 3.0
        loop.request(1)
        got = loop.advance(3.0)           # bar line at 4.0 = the loop end, then 2.0 beats of pattern B
        self.assertEqual(loop.active, 1)
        self.assertEqual([h.obj for h in got], [7], "old hits stop at the line, B's hit at 0.0 plays")

    def test_asking_for_the_playing_pattern_cancels_a_wait(self):
        loop = _loop_with()
        loop.request(2)
        self.assertEqual(loop.pending, 2)
        loop.request(0)
        self.assertIsNone(loop.pending)

    def test_an_empty_pattern_is_silent_but_the_clock_runs(self):
        loop = _loop_with()
        loop.request(3)
        loop.advance(4.0)
        self.assertEqual((loop.active, len(loop)), (3, 0))
        self.assertTrue(loop.running)
        self.assertEqual(loop.advance(4.0), [])
        loop.request(0)
        loop.advance(4.0)
        self.assertEqual(len(loop), 4, "pattern A is still there")

    def test_switching_when_nothing_plays_is_immediate(self):
        loop = Loop()
        loop.request(2)
        self.assertEqual(loop.active, 2)

    def test_clear_clears_only_the_playing_pattern(self):
        loop = _loop_with()
        loop.copy_to_next()
        loop.request(1)
        loop.advance(4.0)
        loop.clear()
        self.assertEqual(loop.filled(), [True, False, False, False])

    def test_copy_goes_to_the_next_slot_and_wraps(self):
        loop = _loop_with()
        self.assertEqual(loop.copy_to_next(), 1)
        loop.active = 3
        loop.sync()
        self.assertEqual(loop.copy_to_next(), 0)
        self.assertIsNone(Loop().copy_to_next())

    def test_variation_stays_close_to_its_root_however_often_it_is_made(self):
        import random
        rng = random.Random(7)
        root = [(i * 0.25, i % 4) for i in range(0, 16, 2)]
        loop = _loop_with(2, root)
        root_pos = {(h.obj, round(h.pos, 3)) for h in loop.hits}
        for _ in range(40):                                  # a long chain of Variations
            target = loop.vary(rng)
            self.assertEqual(target, (loop.active + 1) % 4)
            loop.request(target)
            loop.advance(8.0)
            self.assertEqual(loop.active, target)
            reals = [h for h in loop.hits if not h.ghost]
            ghosts = [h for h in loop.hits if h.ghost]
            self.assertLessEqual(len(ghosts), 3)
            self.assertLessEqual(len(loop), MAX_EVENTS)
            self.assertGreaterEqual(len(reals), 3, "never thinned out to nothing")
            for h in reals:
                near = [r for r in root_pos if r[0] == h.obj and min(abs(r[1] - h.pos), loop.length - abs(r[1] - h.pos)) <= 0.25 + 1e-6]
                self.assertTrue(near, f"{h.pos} strayed from the root")
                self.assertTrue(0.05 <= h.velocity <= 1.0)
            for h in ghosts:
                self.assertLessEqual(h.velocity, 0.3)

    def test_variation_does_nothing_to_an_empty_loop(self):
        import random
        self.assertIsNone(Loop().vary(random.Random(1)))

    def test_patterns_are_saved_and_restored_with_the_active_one(self):
        loop = _loop_with(2, ((0.5, 1), (5.0, 2)))
        loop.copy_to_next()
        loop.request(1)
        loop.advance(4.0)
        state = loop.save()
        other = Loop()
        other.restore(state, OBJECTS)
        self.assertEqual((other.active, other.filled()), (1, [True, True, False, False]))
        self.assertEqual(other.bars, 2)

    def test_a_scene_from_before_patterns_is_pattern_a(self):
        loop = Loop()
        loop.restore({"bars": 1, "hits": [[0.5, 1, 0.8, 0.5]]}, OBJECTS)
        self.assertEqual((loop.active, loop.filled()), (0, [True, False, False, False]))

    def test_a_pattern_holds_at_most_the_cap(self):
        loop = Loop()
        loop.restore({"bars": 4, "hits": [[0.0, 1, 0.8, 0.5]] * 400,
                      "patterns": [{"bars": 4, "hits": [[0.0, 1, 0.8, 0.5]] * 400}] * 4, "active": 0}, OBJECTS)
        self.assertTrue(all(len(p["hits"]) <= MAX_EVENTS for p in loop.bank))


class PatternControlTests(Base):
    def setUp(self):
        super().setUp()
        self.s.params["resonance.rhythm"].set(1)
        self.r.parameter_changed("resonance.rhythm")
        self.run_for(0.1)
        self.r.loop.start_recording(1)
        self.r.loop.record(2, 0.8, 0.5, None)
        self.r.loop.stop_recording()

    def shift_under(self, n):
        self.s.handle(ev(LPP, "press", "corner_top_left", 127))
        self.s.handle(ev(LPP, "press", f"track_select_{n}", 127))
        self.s.handle(ev(LPP, "release", f"track_select_{n}", 0))
        self.s.handle(ev(LPP, "release", "corner_top_left", 0))

    def test_shift_pads_choose_patterns_and_wait_for_the_bar(self):
        self.shift_under(3)
        self.assertEqual((self.r.loop.active, self.r.loop.pending), (0, 2))
        self.run_for(3.0, step=0.1)                         # 100 bpm: a bar is 2.4 s
        self.assertEqual(self.r.loop.active, 2)
        self.assertEqual(self.s.params.value("resonance.development"), 0.0, "Shift pads do not set Development")

    def test_variation_and_copy_fill_the_next_slot(self):
        self.shift_under(8)
        self.assertEqual(self.r.loop.filled()[:2], [True, True])
        self.shift_under(7)
        self.assertEqual(self.r.loop.pending, 1)
        self.assertIn("Variation", "".join(self.logged[-2:]))

    def test_chips_and_status_line(self):
        self.r.handle_touch("pattern_copy", None)
        self.r.handle_touch("pattern_next", None)
        self.assertEqual(self.r.loop.pending, 1)
        rh = self.r.visual_state()["rhythm"]
        self.assertEqual((rh[8], rh[9]), ("A", "B"))
        self.assertIn("Patterns: [A] B . ., next B", self.r._info())

    def test_the_web_page_may_send_the_new_chips(self):
        from biome.web.server import TOUCH_NAMES
        for n in ("pattern_next", "pattern_variation", "pattern_copy"):
            self.assertIn(n, TOUCH_NAMES)

    def test_launch_control_upper_buttons_5_to_8_are_patterns(self):
        from biome.core.session import load_mapping
        from biome.core.parameters import build_parameters
        from biome.core.session import PlaySession
        s = PlaySession(self.engine, self.midi, build_parameters(Resonance, -18.0),
                        load_mapping("resonance"), Resonance, clock=lambda: self.now, log=self.logged.append)
        s.params["resonance.rhythm"].set(1)
        s.tick()
        s.instrument.loop.start_recording(1)
        s.instrument.loop.record(1, 0.8, 0.5, None)
        s.handle(ev(LCX, "press", "button_upper", 127, 5))
        self.assertEqual(s.instrument.loop.pending, 1)


class EvolveModuleTests(unittest.TestCase):
    """RS-K3: the arc shapes, the drift and the glide."""

    def test_every_shape_is_bounded_continuous_and_joins_its_neighbour(self):
        from biome.instruments.resonance_evolve import SHAPES, arc
        for shape in range(len(SHAPES)):
            prev = arc(shape, 0.0)
            for i in range(1, 2001):
                cur = arc(shape, i / 2000)
                for a, b in zip(prev, cur):
                    self.assertTrue(0.0 <= b <= 1.0, (shape, i))
                    self.assertLess(abs(a - b), 0.01, f"{SHAPES[shape]} steps at {i / 2000}")
                prev = cur
            self.assertAlmostEqual(arc(shape, 0.0)[0], arc(shape, 1.0)[0], places=9)
            self.assertAlmostEqual(arc(shape, 0.0)[1], arc(shape, 1.0)[1], places=9)

    def test_hold_does_nothing_build_is_busy_break_is_sparse(self):
        from biome.instruments.resonance_evolve import arc
        self.assertEqual(arc(0, 0.4), (0.0, 0.0))
        busy, sparse = arc(1, 0.75)
        self.assertEqual((round(busy, 6), sparse), (1.0, 0.0))
        self.assertEqual(arc(1, 0.0)[0], 0.0)
        busy, sparse = arc(2, 0.5)
        self.assertEqual((busy, round(sparse, 6)), (0.0, 1.0))
        self.assertAlmostEqual(arc(3, 0.0)[0], 1.0)
        self.assertAlmostEqual(arc(3, 0.5)[0], 0.0)

    def test_the_drift_is_slow_bounded_and_not_stepped(self):
        import random
        from biome.instruments.resonance_evolve import Wander
        w = Wander(random.Random(3))
        vals = [w.step(0.05) for _ in range(20000)]              # 1000 beats in small steps
        self.assertTrue(all(-1.0 <= v <= 1.0 for v in vals))
        self.assertLess(max(abs(b - a) for a, b in zip(vals, vals[1:])), 0.1, "no jumps")
        self.assertGreater(max(vals) - min(vals), 0.3, "but it does wander")

    def test_the_glide_never_steps(self):
        from biome.instruments.resonance_evolve import Smooth
        s = Smooth()
        out = [s.step(1.0, 0.0, 0.05)[0] for _ in range(40)]
        self.assertLess(max(b - a for a, b in zip([0.0] + out, out)), 0.06)
        self.assertGreater(out[-1], 0.5)


class EvolveControlTests(Base):
    def setUp(self):
        super().setUp()
        self.s.params["resonance.rhythm"].set(1)
        self.r.parameter_changed("resonance.rhythm")
        self.run_for(0.1)

    def plays(self, n=400):
        """How many sounds n loop hits make, at the current settings."""
        r = self.r
        before = len(r._pending)
        count = 0
        r._pending.clear()
        for i in range(n):
            r._beat = 100.0 + i
            r._gap_until = 0.0
            class H: obj, velocity, place = 5, 0.8, 0.5
            calls = []
            orig = r._play_loop_hit
            r._play_loop_hit = lambda *a: calls.append(a)
            r._develop(H)
            r._play_loop_hit = orig
            count += len(calls) + len(r._pending)
            r._pending.clear()
        return count

    def test_it_is_off_by_default_and_changes_nothing(self):
        self.assertEqual(self.s.params.value("resonance.evolve"), 0.0)
        self.r._update_evolve(1.0)
        self.assertEqual(self.r._evolve, (0.0, 0.0))
        self.assertEqual(self.plays(50), 50, "the loop plays as recorded")

    def test_busy_adds_repeats_and_sparse_takes_hits_away(self):
        self.s.params["resonance.ratchet"].set(1.0)
        self.s.params["resonance.dropout"].set(1.0)
        base = self.plays()
        self.r._evolve = (1.0, 0.0)
        busy = self.plays()
        self.assertGreater(busy, base * 1.15, "ratchets and stutters add hits")
        self.r._evolve = (0.0, 1.0)
        sparse = self.plays()
        self.assertLess(sparse, base * 0.85, "dropouts thin the loop")

    def test_it_runs_with_the_clock_and_glides(self):
        self.s.params["resonance.evolve"].set(1.0)
        self.s.params["resonance.evolve_shape"].set(1)
        self.r.loop.start_recording(1)
        self.r.loop.record(1, 0.8, 0.5, None)
        self.r.loop.stop_recording()
        seen = []
        for _ in range(900):                       # 18 s at 100 bpm: 30 beats of an 8-bar cycle
            self.run_for(0.02)
            seen.append(self.r._evolve[0])
        self.assertGreater(max(seen), 0.2)
        self.assertLess(max(abs(b - a) for a, b in zip(seen, seen[1:])), 0.02, "no steps")

    def test_follow_rolls_on_to_filled_patterns_only(self):
        r = self.r
        r.loop.start_recording(1)
        r.loop.record(1, 0.8, 0.5, None)
        r.loop.stop_recording()
        r.loop.copy_to_next()                      # A and B filled, C and D empty
        self.s.params["resonance.follow"].set(1)   # every 2 bars
        for _ in range(int(2 * 2.4 / 0.02) + 150):  # a little over 2 bars at 100 bpm
            self.run_for(0.02)
        self.assertEqual(r.loop.active, 1)
        for _ in range(int(2 * 2.4 / 0.02) + 150):
            self.run_for(0.02)
        self.assertEqual(r.loop.active, 0, "back to A, never into an empty C or D")

    def test_follow_with_one_pattern_does_nothing(self):
        r = self.r
        r.loop.start_recording(1)
        r.loop.record(1, 0.8, 0.5, None)
        r.loop.stop_recording()
        self.s.params["resonance.follow"].set(1)
        for _ in range(int(6 * 2.4 / 0.02)):
            self.run_for(0.02)
        self.assertEqual((r.loop.active, r.loop.pending), (0, None))

    def test_shift_fixed_length_steps_the_shape_and_plain_press_the_length(self):
        self.s.handle(ev(LPP, "press", "corner_top_left", 127))
        self.s.handle(ev(LPP, "press", "left_6", 127))
        self.s.handle(ev(LPP, "release", "left_6", 0))
        self.s.handle(ev(LPP, "release", "corner_top_left", 0))
        self.assertEqual(int(self.s.params.value("resonance.evolve_shape")), 2)
        bars = self.s.params.value("resonance.loop_bars")
        self.s.handle(ev(LPP, "press", "left_6", 127))
        self.assertNotEqual(self.s.params.value("resonance.loop_bars"), bars)

    def test_the_shipped_launch_control_mapping_has_the_knobs(self):
        from biome.core.session import load_mapping
        enc = {(a["row"], a["strip"]): a["parameter"] for a in load_mapping("resonance")["encoders"]["assign"]
               if a["device"] == LCX}
        self.assertEqual(enc[(1, 6)], "resonance.evolve")
        self.assertEqual(enc[(2, 7)], "resonance.evolve_bars")
