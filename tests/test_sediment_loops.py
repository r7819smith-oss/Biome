"""SEDIMENT SD-L1: loop handles (start and end nudged, gliding) and Hold this loop
(proposal /depth/sediment-sample-handling.md, stage 1). Fake engine and controllers."""

import unittest

from biome.hal.events import ControlEvent
from biome.instruments.sediment import MEMORY_S, MIN_LOOP_S
import test_sediment as ts

LC = "Launch Control XL 3"


class LoopEditTests(unittest.TestCase):
    setUp = ts.SedimentTests.setUp
    tick = ts.SedimentTests.tick
    pads = ts.SedimentTests.pads
    record = ts.PlayingTests.record
    press = ts.PlayingTests.press
    release = ts.PlayingTests.release
    layers_on = ts.PlayingTests.layers_on
    button = ts.FossilAndLoopTests.button
    keeps = ts.FossilAndLoopTests.keeps

    def lc(self, control, strip, pressed=True):
        self.s.handle(ControlEvent(LC, "press" if pressed else "release", control,
                                   127 if pressed else 0, strip - 1))

    def sets(self):
        return [c[2] for c in self.engine.calls if c[0] == "synth_set"]

    def glide(self, seconds=2.0):
        for _ in range(int(seconds / 0.02)):
            self.clock.t += 0.02
            self.s.tick()

    def loop_layer(self):
        self.record(60)
        self.press(6, 1)
        self.press(2, 1)                        # a loop between two pads (9.4 s)
        self.release(2, 1)
        return self.m.layers[0]

    def test_start_handle_moves_earlier_and_glides_without_jumping(self):
        layer = self.loop_layer()
        span0 = layer.span_s
        n0 = len(self.sets())
        self.lc("button_upper", 5)              # start earlier
        self.assertEqual(len(self.sets()), n0, "nothing jumps at once")
        self.glide()
        sent = self.sets()[n0:]
        self.assertGreater(len(sent), 5, "arrives in many small steps")
        spans = [s["span"] for s in sent]
        self.assertEqual(spans, sorted(spans), "grows steadily")
        self.assertAlmostEqual(spans[-1] * MEMORY_S, span0 * 1.08, delta=0.01)
        self.assertLess(max(b - a for a, b in zip(spans, spans[1:])) * MEMORY_S, 0.2,
                        "no step is bigger than a fraction of a second")
        self.assertAlmostEqual(layer.span_s, span0 * 1.08, places=3)

    def test_end_handle_moves_the_newer_edge(self):
        layer = self.loop_layer()
        newer0, span0 = layer.ago, layer.span_s
        self.lc("button_upper", 6)              # end earlier: the newer edge goes back in time
        self.assertAlmostEqual(layer.ago, newer0 + span0 * 0.08, places=3)
        self.assertAlmostEqual(layer.ago + layer.span_s, newer0 + span0, places=3,
                               msg="the start stays where it was")
        self.lc("button_lower", 6)
        self.lc("button_lower", 6)
        self.assertLess(layer.ago, newer0 + span0 * 0.08)

    def test_fine_step_with_shift_and_a_shortest_loop(self):
        layer = self.loop_layer()
        span0 = layer.span_s
        self.lc("shift", 1)
        self.lc("button_upper", 5)
        self.lc("shift", 1, False)
        self.assertAlmostEqual(layer.span_s, span0 * 1.02, places=3)
        for _ in range(60):
            self.lc("button_lower", 5)          # start later, again and again
            self.glide(0.1)
        self.assertGreaterEqual(layer.span_s, MIN_LOOP_S - 1e-6)
        self.assertTrue(any("cannot be shorter" in m for m in self.logged))

    def test_a_handle_never_goes_through_the_memorys_wrap_point(self):
        self.record(120)
        self.press(0, 7)                        # the oldest pad: near the wrap point
        self.press(7, 7)
        layer = self.m.layers[0]
        for _ in range(30):
            self.lc("button_upper", 5)          # start earlier, as far as it will go
        self.assertLessEqual(layer.ago + layer.span_s, MEMORY_S - 1.0 + 1e-6)

    def test_nothing_playing_says_so(self):
        self.lc("button_upper", 5)
        self.assertTrue(any("Nothing is playing" in m for m in self.logged))

    def test_hold_copies_the_loop_then_moves_the_layer_onto_the_copy(self):
        layer = self.loop_layer()
        span = layer.span_s
        self.lc("button_upper", 7)              # Hold this loop
        (keep,) = self.keeps()
        _, pairs, start, frames, total, paths = keep
        lead = layer.hold_lead
        self.assertAlmostEqual(lead, span / 2, delta=0.01, msg="half a loop of lead-in for the crossfade")
        self.assertAlmostEqual(frames / 48000, span + lead, delta=0.01, msg="the whole loop and its lead-in")
        self.assertIn(0, self.m.fossils)
        self.assertTrue(layer.latched, "keeps going without the pad")
        self.assertFalse(layer.held)
        self.glide(1.0)
        self.assertTrue(layer.held)
        switch = [s for s in self.sets() if "bufl" in s][-1]
        total = span + lead
        self.assertEqual((switch["bufl"], switch["bufr"]), (80, 81))
        self.assertAlmostEqual(switch["start"], lead / total, places=4, msg="starts after the lead-in")
        self.assertAlmostEqual(switch["span"] * total, span, delta=0.01, msg="the loop itself")
        self.assertEqual(self.m.sounding, 1)
        self.assertEqual(self.m.visual_state()["marks"][0][4], 0, "shown on its fossil")

    def test_a_held_loop_survives_and_its_handles_work_inside_the_copy(self):
        layer = self.loop_layer()
        self.lc("button_upper", 7)
        self.glide(1.0)
        self.record(120)                        # the memory wraps over the original
        self.assertEqual(self.m.sounding, 1)
        n0 = len(self.sets())
        self.lc("button_upper", 6)              # end earlier: inside the copy, trims it
        self.glide()
        last = self.sets()[-1]
        self.assertEqual(len(self.keeps()), 1, "no second copy")
        self.assertLess(last["span"], 0.67)
        self.assertGreater(last["span"], 0.55)
        self.assertGreater(len(self.sets()), n0 + 3)

    def test_hold_refuses_a_loop_over_30_seconds(self):
        layer = self.loop_layer()
        self.record(55)                         # more memory, so the loop can grow
        for _ in range(20):
            self.lc("button_upper", 5)          # start earlier, again and again: over 30 s
        self.assertGreater(layer.span_s, 30.0)
        self.lc("button_upper", 7)
        self.assertEqual(self.keeps(), [])
        self.assertTrue(any("at most 30 s" in m for m in self.logged))

    def test_shift_then_hold_reuses_the_fossil_shift_made(self):
        self.loop_layer()
        self.button("corner_top_left")          # Shift alone while a loop plays keeps it
        self.button("corner_top_left", False)
        self.assertEqual(len(self.keeps()), 1)
        self.lc("button_upper", 7)              # Hold this loop: reuses that fossil
        self.assertEqual(len(self.keeps()), 1)
        self.assertEqual(self.m.layers[0].hold_slot, 0)

    def test_launchpad_shift_and_arrows_edit_the_loop(self):
        layer = self.loop_layer()
        span0 = layer.span_s
        self.button("corner_top_left")          # Shift held
        self.button("top_1")                    # Shift + left arrow: start earlier
        self.assertAlmostEqual(layer.span_s, span0 * 1.08, places=3)
        self.button("top_2")                    # Shift + right arrow: start later
        self.assertAlmostEqual(layer.span_s, span0 * 1.08 * 0.92, places=3)
        newer = layer.ago
        self.button("left_2")                   # Shift + down arrow: shorter
        self.assertLess(layer.span_s, span0)
        self.assertGreater(layer.ago, newer, "the end (newer edge) moved back")
        shorter = layer.span_s
        self.button("left_1")                   # Shift + up arrow: longer
        self.assertGreater(layer.span_s, shorter)
        self.button("top_3")                    # Shift + OK: Hold this loop
        self.button("corner_top_left", False)
        self.assertEqual(len(self.keeps()), 1, "one copy, and Shift itself kept nothing more")
        self.assertIsNotNone(layer.hold_slot)
        self.assertTrue(any("Shift held" in m for m in self.logged))

    def test_arrows_without_shift_still_navigate(self):
        layer = self.loop_layer()
        span0 = layer.span_s
        self.button("top_1")
        self.button("left_1")
        self.assertEqual(layer.span_s, span0)

    def test_shift_clear_chooses_which_loop_is_edited(self):
        self.record(90)
        self.button("left_4")                   # Latch on, so the loops keep playing
        for y in (1, 3):
            self.press(2, y)
            self.press(5, y)
            self.release(5, y)
            self.release(2, y)
            self.clock.t += 1.0
        self.assertEqual(sorted(self.m.layers), [0, 1])
        newest = self.m.layers[1]
        first = self.m.layers[0]
        spans = (first.span_s, newest.span_s)
        self.button("corner_top_left")
        self.button("top_1")                    # edits the newest by default
        self.assertGreater(newest.span_s, spans[1])
        self.assertEqual(first.span_s, spans[0])
        self.button("left_3")                   # Shift + Clear: the next layer (wraps to 1)
        self.assertTrue(any("Editing layer 1" in m for m in self.logged))
        self.assertFalse(self.m.clearing)
        self.button("top_1")
        self.assertGreater(first.span_s, spans[0])
        self.button("left_3")                   # and back to layer 2
        self.button("corner_top_left", False)
        self.assertEqual(self.m.edit_layer, 1)
        self.press(2, 5)                        # a new layer is edited from then on
        self.release(2, 5)
        self.assertIsNone(self.m.edit_layer)

    def test_half_and_double_with_shift_on_the_left_column(self):
        layer = self.loop_layer()
        span0, older0 = layer.span_s, layer.ago + layer.span_s
        self.button("corner_top_left")
        self.button("left_6")                   # Shift + Loop length: Half
        self.assertAlmostEqual(layer.span_s, span0 / 2, places=3)
        self.assertAlmostEqual(layer.ago + layer.span_s, older0, places=3, msg="the start stays")
        self.button("left_7")                   # Shift + Hold still: Double
        self.button("left_7")
        self.assertAlmostEqual(layer.span_s, span0 * 2, places=3)
        self.button("corner_top_left", False)
        self.assertIsNone(self.m.still, "Hold still itself did not change")
        self.assertEqual(self.m.loop_beats, 0)

    def test_snap_puts_handles_and_lengths_on_quarter_beats(self):
        layer = self.loop_layer()
        self.s.set_from_screen("sediment.snap", 1.0)
        q = 60 / 90 / 4
        self.lc("button_upper", 5)              # start earlier: by a quarter beat, length on the grid
        self.assertAlmostEqual(layer.span_s / q, round(layer.span_s / q), places=3)
        before = layer.span_s
        self.lc("button_upper", 5)
        self.assertAlmostEqual(layer.span_s - before, q, places=3)
        self.button("corner_top_left")
        self.button("left_6")
        self.button("corner_top_left", False)
        self.assertAlmostEqual(layer.span_s / q, round(layer.span_s / q), places=3)

    def test_musical_loop_lengths_cycle_and_return_to_free(self):
        from biome.instruments.sediment import LOOP_BEATS
        seen = []
        for _ in range(len(LOOP_BEATS)):
            self.button("left_6")
            seen.append(self.m.loop_beats)
        self.assertEqual(seen, list(LOOP_BEATS[1:]) + [0])
        self.assertIn(0.25, seen)
        self.assertIn(8, seen)

    def test_crossfade_is_sent_to_layers_and_saved_as_a_setting(self):
        self.record(60)
        self.press(3, 1)
        self.assertEqual(self.layers_on()[-1][3]["xfade"], 0.2, "on by default")
        self.s.set_from_screen("sediment.crossfade", 0.4)
        self.assertEqual(self.sets()[-1]["xfade"], 0.4)
        self.s.set_from_screen("sediment.crossfade", 0.0)
        self.assertEqual(self.sets()[-1]["xfade"], 0.0, "0 is the old hard seam")

    def test_shift_reverse_cycles_how_the_loop_moves(self):
        layer = self.loop_layer()
        self.assertEqual(layer.mode, 0)
        self.button("corner_top_left")
        self.button("left_5")                   # Shift + Reverse: ping-pong
        self.assertEqual((layer.mode, self.sets()[-1]["mode"]), (1, 1))
        self.button("left_5")                   # wander
        self.assertEqual(layer.mode, 2)
        self.button("left_5")                   # and round to forward
        self.assertEqual(layer.mode, 0)
        self.button("left_5")
        self.button("corner_top_left", False)
        self.assertFalse(self.m.reverse, "Reverse itself did not change")
        self.assertTrue(any("ping-pong" in m for m in self.logged))
        self.press(2, 3)                        # the next loop starts in the mode last chosen
        self.release(2, 3)
        self.assertEqual(self.layers_on()[-1][3]["mode"], 1)

    def test_loop_speed_and_drift_reach_the_layers_and_default_to_the_old_sound(self):
        self.record(60)
        self.press(3, 1)
        args = self.layers_on()[-1][3]
        self.assertEqual((args["tspeed"], args["ldrift"], args["mode"]), (1.0, 0.0, 0))
        self.s.set_from_screen("sediment.loop_speed", 0.1)
        self.s.set_from_screen("sediment.loop_drift", 0.6)
        last = self.sets()[-1]
        self.assertAlmostEqual(last["tspeed"], 0.1, places=2)
        self.assertEqual(last["ldrift"], 0.6)

    def test_shift_latch_then_a_pad_morphs_the_chosen_layer(self):
        layer = self.loop_layer()
        layer.latched = True
        self.button("corner_top_left")
        self.button("left_4")                   # Shift + Latch: arm Morph
        self.button("corner_top_left", False)
        self.assertTrue(self.m.morph_armed)
        self.assertFalse(self.m.latch, "Latch itself did not change")
        n_on = len(self.layers_on())
        self.press(3, 2)                        # the next pad
        self.assertFalse(self.m.morph_armed, "one pad only")
        self.assertEqual(len(self.layers_on()), n_on + 1)
        new = self.layers_on()[-1][3]
        self.assertEqual(new["attack"], 3.0, "fades in over Morph time")
        rel = [c for c in self.engine.calls if c[0] == "synth_release"][-1]
        self.assertEqual(rel[2], 3.0, "the old one fades out over the same time")
        self.assertEqual(self.m.sounding, 1, "still one layer")
        self.assertEqual(self.m.layers[0].pad[1:], (3, 2))
        self.assertTrue(self.m.layers[0].latched, "it stays after the pad is let go")
        self.release(3, 2)
        self.assertEqual(self.m.sounding, 1)
        self.assertEqual(self.m.edit_layer, 0)

    def test_morph_with_nothing_playing_cancels_and_arming_again_disarms(self):
        self.record(60)
        self.button("corner_top_left")
        self.button("left_4")
        self.button("corner_top_left", False)
        self.press(3, 4)
        self.assertTrue(any("Morph cancelled" in m for m in self.logged))
        self.assertEqual(self.m.sounding, 0)
        self.button("corner_top_left")
        self.button("left_4")
        self.button("left_4")
        self.button("corner_top_left", False)
        self.assertFalse(self.m.morph_armed)

    def test_a_held_loop_is_a_fossil_that_replays_its_loop(self):
        layer = self.loop_layer()
        self.lc("button_upper", 7)
        self.glide(1.0)
        fossil = self.m.fossils[0]
        self.assertIsNotNone(fossil.loop)
        self.m.release_all()
        self.button("track_select_1")           # play the fossil from its gold button
        on = self.layers_on()[-1][3]
        self.assertAlmostEqual(on["start"], fossil.loop[0], places=4)
        self.assertAlmostEqual(on["span"], fossil.loop[1], places=4)
        self.assertLess(on["span"], 1.0, "the loop, not the whole copy with its lead-in")

    def test_shift_ok_on_a_fossil_stores_its_loop_points(self):
        self.loop_layer()
        self.lc("button_upper", 7)
        self.glide(1.0)
        self.m.release_all()
        self.button("track_select_1")
        self.button("corner_top_left")
        self.button("top_2")                    # start later (inside the fossil)
        self.glide(2.0)
        self.button("top_3")                    # Shift + OK: store the loop points
        self.button("corner_top_left", False)
        fossil = self.m.fossils[0]
        layer = self.m.layers[0]
        self.assertAlmostEqual(fossil.loop[0], layer.cur_start, places=3)
        self.assertTrue(any("will replay this loop" in m for m in self.logged))
        choices = {}
        fossil.rel = "Fossils/a.wav"
        choices = self.m.sample_choices()
        self.assertIn("fossil_1_loop", choices)

    def test_loop_points_come_back_from_a_preset_or_scene(self):
        from biome.instruments.sediment_fossils import Fossil
        class Lib:
            user_folder = "/x"
            def find(self, rel):
                return type("S", (), {"seconds": 12.0, "path": f"/x/{rel}", "channels": 2})()
        self.m.host.sample_library = Lib()
        self.m.use_samples({"fossil_3": "Fossils/a.wav", "fossil_3_loop": "0.25000,0.50000",
                            "fossil_4": "Fossils/b.wav", "fossil_4_loop": "nonsense"})
        self.assertEqual(self.m.fossils[2].loop, (0.25, 0.5))
        self.assertIsNone(self.m.fossils[3].loop, "a bad value is ignored")
        self.assertEqual(self.m.sample_choices()["fossil_3_loop"], "0.25000,0.50000")

    def test_scene_state_brings_back_a_held_loop(self):
        layer = self.loop_layer()
        self.lc("button_upper", 7)
        self.glide(1.0)
        state = self.m.save_state()
        self.assertEqual(len(state["layers"]), 1)
        import json
        json.dumps(state)
        self.m.release_all()
        self.assertEqual(self.m.sounding, 0)
        self.m.restore_state(state)
        self.tick()
        self.assertEqual(self.m.sounding, 1)
        on = self.layers_on()[-1][3]
        self.assertEqual((on["bufl"], on["bufr"]), (80, 81))
        self.assertAlmostEqual(on["start"], state["layers"][0]["start"], places=4)
        self.assertTrue(self.m.layers[0].latched)

    def test_scene_state_waits_for_its_fossil_then_gives_up(self):
        self.m.restore_state({"layers": [{"layer": 0, "slot": 5, "start": 0.1, "span": 0.5}]})
        self.tick()
        self.assertEqual(self.m.sounding, 0)
        self.assertEqual(len(self.m._restore), 1, "still waiting")
        self.clock.t += 7.0
        self.tick()
        self.assertEqual(self.m._restore, [])
        self.m.restore_state({"layers": [{"nonsense": True}, "x"]})
        self.tick()

    def test_a_fossil_loaded_again_is_not_freed_after_it(self):
        """0.10.3a10 (Roy: a scene's fossil showed on the buttons but did not play): forgetting a
        fossil sends a delayed free of its buffers; a replacement loaded straight into the same
        buffers was freed by it. A slot about to be loaded again must not be freed."""
        class Lib:
            user_folder = "/x"
            def find(self, rel):
                return type("S", (), {"seconds": 6.0, "path": f"/x/{rel}", "channels": 2})()
        self.m.host.sample_library = Lib()
        self.m.use_samples({"fossil_1": "Fossils/a.wav", "fossil_2": "Fossils/b.wav"})
        self.engine.memory.clear()
        self.m.use_samples({"fossil_1": "Fossils/a.wav", "fossil_1_loop": "0.1,0.5"})
        frees = [m for m in self.engine.memory if m[0] == "free"]
        self.assertEqual(frees, [("free", 82, 83)], "only the slot that is gone is freed")
        self.assertEqual(self.m.fossils[0].loop, (0.1, 0.5))

    def test_a_reload_keeps_the_loop_points(self):
        class Lib:
            user_folder = "/x"
            def find(self, rel):
                return type("S", (), {"seconds": 6.0, "path": f"/x/{rel}", "channels": 2})()
        self.m.host.sample_library = Lib()
        self.m.use_samples({"fossil_1": "Fossils/a.wav", "fossil_1_loop": "0.2,0.4"})
        self.m._reload = True
        self.tick()
        self.assertEqual(self.m.fossils[0].loop, (0.2, 0.4))

    def test_a_scene_saved_before_the_fossil_file_exists_says_so(self):
        self.loop_layer()
        self.lc("button_upper", 7)
        self.glide(1.0)
        self.assertIsNone(self.m.fossils[0].rel)
        self.m.save_state()
        self.assertTrue(any("still being saved" in m for m in self.logged))

    def test_latch_starts_on_and_the_button_turns_it_off(self):
        """0.10.3a12 (Roy: Latch is more likely wanted than not)."""
        from biome.instruments.sediment import LATCH_DEFAULT
        self.assertTrue(LATCH_DEFAULT)
        self.m.latch = LATCH_DEFAULT            # as a new session starts
        self.record(60)
        self.press(4, 1)
        self.release(4, 1)
        self.assertTrue(len(self.m.layers) == 1 and self.m.latch, "keeps playing after the pad is let go")
        self.button("left_4")                   # Latch off
        self.assertFalse(self.m.latch)

    def test_shift_arrow_with_nothing_playing_says_why(self):
        self.button("corner_top_left")
        self.button("top_1")
        self.button("corner_top_left", False)
        self.assertTrue(any("did not edit a loop" in m and "Latch" in m for m in self.logged))

    def test_shift_arrows_also_work_on_the_controls_view(self):
        layer = self.loop_layer()
        self.s.nav.view = "controls"
        span0 = layer.span_s
        self.button("corner_top_left")
        self.button("top_1")
        self.button("corner_top_left", False)
        self.assertGreater(layer.span_s, span0)

    def test_a_loop_lights_its_whole_stretch_and_travels_as_one(self):
        layer = self.loop_layer()
        before = dict(self.m._loop_pads(layer, self.clock()))
        roles = list(before.values())
        self.assertEqual(roles.count("start"), 1)
        self.assertEqual(roles.count("end"), 1)
        self.assertGreater(roles.count("inside"), 1)
        self.clock.t += 15.0                    # fifteen seconds on: one row down, as one piece
        after = dict(self.m._loop_pads(layer, self.clock()))
        self.assertEqual(after, {(x, y + 1): r for (x, y), r in before.items()})

    def test_buttons_still_mean_themselves_without_shift(self):
        self.loop_layer()
        self.button("left_4")
        self.assertTrue(self.m.latch)
        self.button("left_5")
        self.assertTrue(self.m.reverse)

    def test_forgetting_the_fossil_stops_the_held_layer(self):
        self.loop_layer()
        self.lc("button_upper", 7)
        self.glide(1.0)
        self.button("left_3")                   # Clear + fossil forgets it
        self.button("track_select_1")
        self.button("left_3", False)
        self.assertEqual(self.m.sounding, 0)


if __name__ == "__main__":
    unittest.main()
