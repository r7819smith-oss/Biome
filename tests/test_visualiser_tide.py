"""The Living tide (V2): one field the five instruments act on; safe with odd data; sheds work."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from biome.config import load_config
from biome.core.control import ControlThread
from biome.hal.controllers import load_profiles
from biome.hal.midi import MidiManager
from biome.visualiser.launcher import VisualiserLauncher
from biome.visualiser.model import Model
from biome.visualiser.tide import ASPECT, BUSY_COUNTS, INTENSITY_GAIN, MAX_THREADS, MIN_THREADS, Tide
from biome.web.server import VISUAL_KEYS, WebRemote
from test_gui import wait_for
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_session import FakeEngine


def nodes(hot=()):
    return [[o, o % 4, o // 4, 0, 0.9 if o in hot else 0.0, False] for o in range(16)]


def mix(hot=(), bodies=True):
    return {
        "orbital": {"bodies": [[0, 1, 6.0, 4.0, 0.5, False], [1, 2, 2.0, 3.0, 0.2, False]] if bodies else [],
                    "flashes": []},
        "resonance": {"nodes": nodes(hot)},
        "mycelium": {"field": [[0, 1, 2.0, 2.0, 0.5, 0.8, False, False]], "palette": [["a", [100, 200, 100]]] * 8,
                     "limit": 12},
        "sediment": {"wave": [[0.2 + 0.1 * c for c in range(8)] for _ in range(8)], "listening": True,
                     "erosion": 0.4, "marks": [[0, 2, 0.2, 0.4, -1, 0.7]]},
        "prism": {"prism": True, "bands": [[i, 0.1 * i, 0.5, False, False, 0, 0, 0, 0] for i in range(8)], "keep": False},
    }


def run(t, seconds, start=0.0, fps=30, settle=True):
    if settle:
        t.settle()
    now = start
    for _ in range(int(seconds * fps)):
        now += 1.0 / fps
        t.step(now)
    return now


class TideJobs(unittest.TestCase):
    def test_each_instrument_does_its_own_job(self):
        t = Tide()
        t.feed(0.0, mix(), 0.4)
        t.step(0.033)
        self.assertEqual(len(t.wells), 3)                       # the sun and two bodies bend the flow
        self.assertEqual(len(t.nodes), 1)                       # mycelium gathers
        self.assertEqual(len(t.ribbons), 8)                     # sediment's memory
        self.assertTrue(t.recording)
        self.assertEqual(t.playheads[0][0], 2)
        self.assertTrue(t.have_prism)
        self.assertAlmostEqual(t.band_levels[3], 0.5)            # the louder of input (0.3) and output (0.5)

    def test_a_strike_is_one_wave_and_changes_the_standing_pattern(self):
        t = Tide()
        t.feed(0.0, mix(), 0.0)
        before = list(t.modes)
        t.feed(1.0, mix(hot={5}), 0.0)
        self.assertEqual(len(t.waves), 1)
        t.feed(1.2, mix(hot={5}), 0.0)                          # still ringing: no second wave
        self.assertEqual(len(t.waves), 1)
        self.assertNotEqual(t.modes, before)
        run(t, 1.0, start=1.2)
        self.assertGreater(len(t.dots), 0)                      # sand-like dots on the nodal lines
        run(t, 6.0, start=2.2)
        self.assertEqual(t.waves, [])

    def test_threads_stay_in_the_picture_and_move_gently(self):
        t = Tide()
        t.feed(0.0, mix(hot={3}), 0.5)
        run(t, 20)
        for th in t.threads:
            self.assertTrue(0 <= th.x <= ASPECT and 0 <= th.y <= 1)
            self.assertLessEqual((th.vx ** 2 + th.vy ** 2) ** 0.5, 0.0036)

    def test_wells_swirl_the_flow(self):
        t = Tide()
        t.feed(0.0, {"orbital": {"bodies": [[0, 0, 6.0, 4.0, 0.5, False]]}}, 0.0)
        for th in t.threads:
            th.x, th.y, th.vx, th.vy = 1.5, 0.5, 0.0, 0.0
        t.step(0.033)
        # a thread west of the well at (x, 0.5) is pushed up or down (round it), not just towards it
        moved = [abs(th.vy) for th in t.threads[:20]]
        self.assertGreater(max(moved), 0.00005)

    def test_prism_is_the_spectrum_across_the_picture(self):
        t = Tide()
        t.feed(0.0, mix(), 0.0)
        run(t, 3)
        left, right = t.palette(0.0), t.palette(1.0)
        self.assertNotEqual(left, right)                        # columns, lowest band on the left
        a = t.palette(0.5)
        run(t, 30, start=3.0)
        self.assertTrue(all(abs(x - y) <= 2 for x, y in zip(t.palette(0.5), a)))   # fixed by place, not drifting
        v = mix()
        for row in v["prism"]["bands"]:                         # the top band is quiet next to the others
            row[1] = row[2] = 0.9
        v["prism"]["bands"][7][1] = v["prism"]["bands"][7][2] = 0.1
        t.feed(40.0, v, 0.0)
        run(t, 90, start=40.0)
        dim = sum(t.palette(1.0))
        v["prism"]["bands"][7][1] = 0.9                         # the top band gets as loud as the rest
        t.feed(80.0, v, 0.0)
        run(t, 90, start=80.0)
        self.assertGreater(sum(t.palette(1.0)), dim)            # that column shines brighter
        quiet = Tide()
        quiet.feed(0.0, {"orbital": {"bodies": []}}, 0.0)       # no PRISM: a slow warm drift instead
        first = quiet.palette(0.3)
        run(quiet, 60)
        self.assertNotEqual(quiet.palette(0.3), first)

    def test_orbital_wells_glide_between_polls(self):
        t = Tide()
        pos = []
        now = 0.0
        for frame in range(300):                                # 10 s, body moving at a steady 1 pad/s, polled 5 a second
            now = frame / 30.0
            if frame % 6 == 0:
                t.feed(now, {"orbital": {"bodies": [[0, 0, 1.0 + now, 4.0, 0.3, False]]}}, 0.0)
            t.step(now)
            if frame > 60:
                pos.append(t.wells[-1][0])
        steps = [b - a for a, b in zip(pos, pos[1:])]
        mean = sum(steps) / len(steps)
        self.assertGreater(mean, 0.0)
        self.assertLess(max(steps), 1.8 * mean)                 # no stepping: every frame moves about the same

    def test_sediment_is_the_fields_own_layers(self):
        t = Tide()
        v = mix()
        v["sediment"]["wave"] = [[1.0] * 8 for _ in range(8)]
        v["sediment"]["marks"] = [[0, 3, 0.5, 0.5, -1, 1.0]]
        t.feed(0.0, v, 0.0)
        run(t, 4)                                               # the layers fade in
        for th in t.threads[:60]:
            th.x, th.y = ASPECT * 0.5, 0.14 + 0.72 * 3 / 7 + 0.01       # in the middle of layer 3, at the playhead
        t.step(4.1)
        self.assertGreater(max(th.lit for th in t.threads[:60]), 0.5)
        far = Tide()
        far.feed(0.0, mix(), 0.0)
        for th in far.threads[:60]:
            th.y = 0.02                                          # above every layer
        far.step(0.033)
        self.assertEqual(max(th.lit for th in far.threads[:60]), 0.0)
        # threads in a layer are pulled in towards its centre
        ys = [0.14 + 0.72 * 3 / 7 + 0.03] * 40
        for th, y in zip(t.threads, ys):
            th.x, th.y, th.vx, th.vy = 0.3, y, 0.0, 0.0
        t.step(4.2)
        self.assertLess(sum(th.vy for th in t.threads[:40]) / 40, 0.0)

    def test_junk_is_safe(self):
        t = Tide()
        t.feed(0.0, {"orbital": {"bodies": "no"}, "resonance": {"nodes": [[1]]}, "mycelium": {"field": [["x"]]},
                     "sediment": {"wave": [["a"]], "marks": [[1]]}, "prism": {"bands": [[9, 1]]}}, 0.2)
        t.feed(0.1, {"orbital": 5, "sediment": None}, 0.2)
        run(t, 1)

    def test_it_sheds_threads_then_frames_when_slow_and_wins_back(self):
        t = Tide()
        t.t = 0.0
        for _ in range(200):
            t.timed(40.0)
        self.assertEqual(t.count, MIN_THREADS)
        self.assertEqual(t.fps_scale, 0.5)
        for i in range(2000):
            t.t = i * 0.1
            t.timed(5.0)
        self.assertEqual(t.fps_scale, 1.0)
        self.assertGreater(t.count, MIN_THREADS)
        self.assertLessEqual(t.count, t.cap)

    def test_tempo_sets_the_beat_and_the_currents_clock(self):
        def run(bpm):
            t = Tide()
            t.set_tempo(bpm)
            t.bpm = t.want_bpm
            for i in range(60):
                t.step(i / 30.0)
            return t
        slow, fast = run(60), run(120)
        self.assertGreater(fast.flow_t, slow.flow_t * 1.8)
        self.assertAlmostEqual(slow.beats, 2.0, delta=0.1)           # 2 s at 60 bpm = 2 beats
        self.assertAlmostEqual(fast.beats, 4.0, delta=0.15)
        t = Tide()
        t.set_tempo("junk")
        self.assertEqual(t.want_bpm, 90.0)
        t.set_tempo(999)
        self.assertEqual(t.want_bpm, 200.0)
        t.beat = 0.0
        top = t.pulse()
        t.beat = 0.5
        self.assertGreater(top, t.pulse())

    def test_idle_orbs_drift_with_tempo(self):
        from biome.visualiser.model import Model
        def travelled(bpm):
            m = Model()
            m.feed(0.0, {"instruments": [["a", "A", [200, 150, 90]]], "mix": [["a", "A", "front", -6.0, False, False]],
                         "tempo": bpm})
            m.tide.bpm = m.tide.want_bpm
            m.step(0.0)
            for i in range(1, 301):
                m.step(i / 30.0)
            o = m.orbs["a"]
            return m.tide.beats, (o.x, o.y)
        slow, fast = travelled(60), travelled(120)
        self.assertGreater(fast[0], slow[0] * 1.9)
        self.assertNotEqual(slow[1], fast[1])

    def test_prism_bands_lift_threads_and_follow_the_louder_level(self):
        def run(row):
            t = Tide()
            t.feed(0.0, {"prism": {"prism": True, "bands": [[i] + row for i in range(8)]}}, 0.0)
            t.band_shown = list(t.band_levels)
            for th in t.threads:
                th.x, th.y, th.vx, th.vy, th.age = 0.8, 0.5, 0.0, 0.0, 0
            t.step(0.0)
            t.step(0.033)
            return t, sum(th.vy for th in t.threads[:t.count]) / t.count
        quiet_in, v_quiet = run([0.0, 0.0])
        out_only, v_out = run([0.0, 0.8])
        self.assertAlmostEqual(out_only.band_levels[0], 0.8)        # output counts, not only input
        self.assertLess(v_out, v_quiet - 1e-5)                      # and it lifts (y falls) the threads
        loud, v_loud = run([0.9, 0.9])
        self.assertLess(v_loud, v_out)

    def test_orbital_wells_glide_smoothly_with_the_true_velocity(self):
        t = Tide()
        pos = lambda tt: (2.0 + 1.5 * tt, 4.0)                       # pads; 1.5 pads/s to the right

        def sample(tt):
            x, y = pos(tt)
            return {"orbital": {"bodies": [[0, 0, round(x, 3), y, 0.5, False]], "body_v": [[0, 1.5, 0.0]]}}
        steps = []
        last = None
        for i in range(1, 181):                                       # 30 fps frames, a sample 8 times a second
            now = i / 30.0
            if i % 4 == 0:
                t.feed(now, sample(now), 0.0)
            t.step(now)
            if not t.wells:
                continue
            x = t.wells[-1][0]
            if last is not None and now > 1.0:
                steps.append(x - last)
            last = x
        self.assertLess(max(steps) - min(steps), 0.35 * (sum(steps) / len(steps)))   # near-constant stride, no stepping
        self.assertGreater(min(steps), 0.0)

    def test_prism_tints_other_elements_by_place_and_loudness(self):
        t = Tide()
        grey = (200, 200, 200)
        self.assertEqual(t.spectrum(0.1, grey), grey)               # no PRISM: untouched
        t.feed(0.0, {"prism": {"prism": True, "bands": [[i, 0.0, 0.0] for i in range(8)]}}, 0.0)
        t.settle()
        quiet = t.spectrum(0.0, grey)
        t.band_shown = [1.0] * 8
        left, right = t.spectrum(0.0, grey), t.spectrum(1.0, grey)
        self.assertNotEqual(left, right)                            # the colour depends on the place
        self.assertGreater(sum(abs(a - b) for a, b in zip(left, grey)), sum(abs(a - b) for a, b in zip(quiet, grey)))

    def test_quiet_prism_still_shows_its_spectrum(self):
        t = Tide()
        t.feed(0.0, {"prism": {"prism": True, "bands": [[i, 0.03, 0.02] for i in range(8)]}}, 0.0)
        run(t, 5)
        self.assertGreaterEqual(min(t.band_shown), 0.3)             # a floor, so PRISM never looks switched off
        t.feed(10.0, {"prism": {"prism": True, "bands": [[i, 0.03 if i else 0.04, 0.02] for i in range(8)]}}, 0.0)
        t.band_levels[7] = 0.06
        run(t, 90, start=10.0)
        self.assertGreater(t.band_shown[7], 0.6)                    # scaled to its own loudest band

    def test_each_prism_operation_has_its_own_signature(self):
        def run_op(op, it=1.0):
            t = Tide()
            t.feed(0.0, {"prism": {"prism": True, "bands": [[i, 0.5, 0.5, False, False, 0, 0, op, it] for i in range(8)]}}, 0.0)
            t.band_shown = [0.8] * 8
            for k in range(120):
                t.step(k / 30.0)
            th = t.threads[:t.count]
            return (sum(abs(x.vx) + abs(x.vy) for x in th) / len(th),
                    sum(abs(x.vx) for x in th) / len(th), sum(abs(x.vy) for x in th) / len(th),
                    sum(1 for x in th if x.y > 0.9) / len(th), sum(x.vy for x in th) / len(th))
        base = run_op(0)
        freeze, stretch, pitch = run_op(1), run_op(2), run_op(3)
        scatter, regen = run_op(6), run_op(7)
        self.assertLess(freeze[0], base[0] * 0.5)                   # Freeze: held almost still
        self.assertGreater(stretch[1], base[1] * 1.15)              # Stretch: quicker sideways streaks
        down = run_op(3, 0.0)                                        # Pitch below the middle goes down, above goes up
        self.assertLess(pitch[4], down[4] - 0.0002)
        self.assertGreater(scatter[0], base[0] * 0.95)              # Scatter: not calmer
        self.assertGreater(regen[3], base[3])                       # Regenerate: threads re-grow from the bottom
        none = run_op(1, 0.0)                                       # not pressed: no effect
        self.assertAlmostEqual(none[0], base[0], delta=base[0] * 0.15)

    def test_sediment_shows_even_with_an_empty_memory(self):
        t = Tide()
        empty = {"sediment": {"wave": [[0.0] * 16 for _ in range(8)], "memory_filled": 0.0, "memory_length": 120.0,
                              "listening": False, "marks": []}}
        t.feed(0.0, empty, 0.0)
        run(t, 90)
        self.assertGreater(t.rib_alpha, 0.9)                        # on, as after a scene load
        self.assertGreater(min(min(r) for r in t.ribbons), 0.15)
        t2 = Tide()
        t2.feed(0.0, {"sediment": {"memory_filled": 0.0}}, 0.0)    # no wave at all
        self.assertEqual(len(t2.ribbons), 8)
        t3 = Tide()
        t3.feed(0.0, {"orbital": {"bodies": []}}, 0.0)             # SEDIMENT not playing: nothing of it
        self.assertEqual(t3.ribbons, [])

    def test_a_busy_dsp_makes_the_picture_do_less(self):
        t = Tide()
        full = t.live_count()
        t.set_dsp(50)
        self.assertEqual(t.live_count(), 250)
        t.set_dsp(42)                                               # between the limits: stays shed
        self.assertEqual(t.live_count(), 250)
        t.set_dsp(30)
        self.assertEqual(t.live_count(), full)
        t.set_dsp("junk")
        self.assertEqual(t.live_count(), full)

    def test_instruments_fade_in_and_out_over_about_five_seconds(self):
        t = Tide()
        t.feed(0.0, mix(), 0.0)
        now = run(t, 1.0, settle=False)
        early = t.pres["orbital"]
        self.assertTrue(0.05 < early < 0.6)                          # not there at once
        now = run(t, 5.0, start=now, settle=False)
        self.assertGreater(t.pres["orbital"], 0.9)                   # about there after 6 s
        self.assertGreater(t.life, 0.85)
        quiet = {k: v for k, v in mix().items() if k != "orbital"}
        t.feed(now, quiet, 0.0)                                      # ORBITAL leaves
        now = run(t, 1.0, start=now, settle=False)
        self.assertGreater(t.wells[0][2], 0.2) if t.wells else None  # still there, fading
        self.assertTrue(0.1 < t.pres["orbital"] < 0.95)
        now = run(t, 6.0, start=now, settle=False)
        self.assertLess(t.pres["orbital"], 0.05)
        t.feed(now, quiet, 0.0)
        self.assertEqual(t.bodies, {})                               # gone once faded

    def test_when_everything_goes_silent_the_picture_dims_and_slows_but_stays_ready(self):
        from biome.visualiser.tide import IDLE_LIFE, IDLE_SPEED
        t = Tide()
        t.feed(0.0, mix(), 0.0)
        now = run(t, 8.0)
        t.feed(now, {}, 0.0)                                         # everything stops
        fades = []
        for k in range(9):
            now = run(t, 1.0, start=now, settle=False)
            fades.append(t.life)
        self.assertGreater(fades[0], 0.6)                            # not sudden
        self.assertLess(fades[-1], 0.05)                             # the instruments are gone...
        self.assertAlmostEqual(t.fade(), IDLE_LIFE, delta=0.06)      # ...and a faint picture stays
        self.assertTrue(all(a >= b - 1e-9 for a, b in zip(fades, fades[1:])))   # only ever falls
        self.assertGreater(IDLE_LIFE, 0.1)
        before = [(x.x, x.y) for x in t.threads[:t.count]]
        run(t, 1.0, start=now, settle=False)
        after = [(x.x, x.y) for x in t.threads[:t.count]]
        moves = sorted(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in zip(before, after))
        self.assertGreater(moves[len(moves) // 2], 0.0003)          # still drifting
        self.assertLess(moves[len(moves) // 2], 0.02 + 0.2 * IDLE_SPEED)   # but slowly

    def test_the_picture_eases_its_brightness_as_instruments_join(self):
        one = Tide()
        one.feed(0.0, {"orbital": mix()["orbital"]}, 0.0)
        run(one, 12)
        five = Tide()
        five.feed(0.0, mix(), 0.0)
        run(five, 12)
        self.assertAlmostEqual(one.auto, 1.0, delta=0.02)
        self.assertLess(five.auto, 0.7)
        self.assertGreaterEqual(five.auto, 0.6)
        self.assertLess(five.fade(), one.fade())

    def test_mycelium_blooms_start_small_and_grow_while_they_fade(self):
        t = Tide()
        t.feed(0.0, mix(), 0.0)
        self.assertEqual(len(t.blooms), 1)
        oid, x, y, rgb = t.blooms[0]
        self.assertEqual(rgb, (100, 200, 100))                       # the organism's own colour
        sizes, opac = [], []
        for beats in (1.0, 16.0, 32.0, 48.0, 63.0):
            t.beats = beats + (0 if oid else 0)
            t.beats = beats - ((oid * 0.6180339887) % 1.0) * 64.0   # phase counted from this organism's start
            ph, size, op = t.bloom_state(oid)
            sizes.append(size)
            opac.append(op)
        self.assertEqual(sizes, sorted(sizes))                       # only grows
        self.assertGreater(sizes[-1], 1.0)                           # nearly the whole picture
        self.assertLess(opac[-1], 0.05)                              # almost transparent
        self.assertGreater(max(opac), 0.3)
        t.beats = 10.0
        self.assertNotEqual(t.bloom_state(0)[0], t.bloom_state(1)[0])    # organisms are offset in time

    def test_busy_and_intensity_settings(self):
        t = Tide()
        self.assertEqual((t.cap, t.gain), (BUSY_COUNTS["normal"], INTENSITY_GAIN["normal"]))
        t.set_levels("high", "strong")
        self.assertEqual((t.cap, t.count), (BUSY_COUNTS["high"], BUSY_COUNTS["high"]))
        self.assertGreater(t.gain, INTENSITY_GAIN["normal"])
        self.assertLessEqual(t.cap, MAX_THREADS)
        t.set_levels("low", "soft")
        self.assertEqual(t.count, BUSY_COUNTS["low"])
        self.assertLess(t.gain, INTENSITY_GAIN["normal"])
        t.set_levels("nonsense", "nonsense")              # an unknown word changes nothing
        self.assertEqual(t.cap, BUSY_COUNTS["low"])
        t.feed(0.0, mix(), 0.0)
        run(t, 2)                                         # fewer threads really are the ones that move
        moved = sum(1 for th in t.threads if th.px != th.x)
        self.assertLessEqual(moved, BUSY_COUNTS["low"])
        for _ in range(300):                              # a slow machine on low still never goes under its own cap's floor
            t.timed(40.0)
        self.assertGreaterEqual(t.count, min(MIN_THREADS, t.cap))


class TheModelLooks(unittest.TestCase):
    def state(self, look):
        return {"instrument_id": "orbital", "visual": mix()["orbital"], "dsp": [10, 10], "levels": [0, 0, 0.3, 0.3],
                "instruments": [], "mix": [], "mix_visual": mix(), "visuals_look": look}

    def test_look_follows_biome_and_the_local_key(self):
        m = Model()
        m.feed(0.0, self.state("tide"))
        self.assertEqual(m.active_look, "tide")
        m.feed(0.1, self.state("characters"))
        self.assertEqual(m.active_look, "characters")
        m.local_look = "tide"
        self.assertEqual(m.active_look, "tide")
        m2 = Model()
        s = self.state("tide")
        del s["visuals_look"]
        m2.feed(0.0, s)
        self.assertEqual(m2.active_look, "characters")          # an older BIOME: today's look

    def test_a_tide_frame_paints_and_is_quick_enough(self):
        import time
        from PySide6.QtGui import QImage
        from biome.visualiser.render import paint
        m = Model()
        m.feed(0.0, self.state("tide"))
        img = QImage(960, 540, QImage.Format.Format_RGB32)
        t0 = time.perf_counter()
        for i in range(60):
            m.step(i / 30)
            paint(img, m, i / 30)
        per_frame = (time.perf_counter() - t0) * 1000 / 60
        self.assertLess(per_frame, 80.0)                        # very loose: only catches a runaway cost
        self.assertGreater(max(img.pixelColor(x, 270).red() + img.pixelColor(x, 270).green() for x in range(0, 960, 6)), 20)

    def test_characters_still_paint(self):
        from PySide6.QtGui import QImage
        from biome.visualiser.render import paint
        m = Model()
        m.feed(0.0, self.state("characters"))
        for i in range(30):
            m.step(i / 30)
        paint(QImage(480, 270, QImage.Format.Format_RGB32), m, 1.0)


class BiomeSide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = ControlThread(load_config(use_user_settings=False), engine=FakeEngine(),
                              midi=MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                                               profiles=load_profiles()))
        cls.c.start()
        cls.c.command("select_instrument", "mycelium")
        assert wait_for(lambda: cls.c.snapshot().instrument_id == "mycelium" and not cls.c.snapshot().switching, 4)

    @classmethod
    def tearDownClass(cls):
        cls.c.stop()

    def test_every_playing_instrument_is_summarised_read_only(self):
        self.assertTrue(wait_for(lambda: "mycelium" in self.c.snapshot().mix_visual, 3))
        mv = self.c.snapshot().mix_visual
        self.assertIn("field", mv["mycelium"])

    def test_the_page_state_carries_it_and_the_look(self):
        saved = []
        launcher = VisualiserLauncher(look="tide", save=lambda k, v: saved.append((k, v)), log=lambda t: None)
        r = WebRemote(self.c, port=0, code="246810", log=lambda t: None, visuals=launcher)
        s = r.state()
        self.assertIn("mycelium", s["mix_visual"])
        self.assertEqual(s["visuals_look"], "tide")
        self.assertTrue(r.command("visuals_look", ["characters"]))
        self.assertEqual(r.state()["visuals_look"], "characters")
        self.assertEqual(saved, [("look", "characters")])
        self.assertFalse(r.command("visuals_look", ["rain"]))
        self.assertTrue(r.command("visuals_busy", ["high"]))
        self.assertTrue(r.command("visuals_intensity", ["soft"]))
        s2 = r.state()
        self.assertEqual((s2["visuals_busy"], s2["visuals_intensity"]), ("high", "soft"))
        self.assertIn("tempo", s2)
        self.assertEqual(saved[-2:], [("busy", "high"), ("intensity", "soft")])
        self.assertFalse(r.command("visuals_busy", ["huge"]))
        self.assertFalse(r.command("visuals_intensity", []))
        self.assertFalse(r.command("visuals_look", []))
        bare = WebRemote(self.c, port=0, code="246810", log=lambda t: None)
        self.assertFalse(bare.command("visuals_look", ["tide"]))

    def test_sediment_keys_are_published_for_the_picture(self):
        for k in ("wave", "erosion", "marks", "listening", "strata"):
            self.assertIn(k, VISUAL_KEYS)


class EffectsShow(unittest.TestCase):
    def test_reverb_and_delay_ease_in_and_out(self):
        t = Tide()
        t.tick(0.0)
        t.set_fx({"reverb": 1.0, "delay": 1.0, "size": 1.0, "time": 1.0, "feedback": 0.85})
        t.tick(0.1)
        self.assertLess(t.haze, 0.2)                 # not a jump
        for i in range(1, 80):
            t.tick(0.1 + i * 0.1)
        self.assertGreater(t.haze, 0.95)
        self.assertGreater(t.echo, 0.95)
        t.set_fx({"reverb": 0.0, "delay": 0.0})
        for i in range(80, 110):                      # 3 s after turning down it still lingers
            t.tick(0.1 + i * 0.1)
        self.assertGreater(t.haze, 0.4)
        self.assertGreater(t.echo, 0.3)
        for i in range(110, 500):                     # and is gone well within a minute
            t.tick(0.1 + i * 0.1)
        self.assertLess(t.haze, 0.02)
        self.assertLess(t.echo, 0.02)
        t.set_fx("junk")                              # odd data never breaks it
        t.set_fx({"reverb": "x"})

    def test_state_carries_the_effect_settings_and_the_picture_paints_with_them(self):
        from PySide6.QtGui import QImage
        from biome.visualiser.model import Model
        from biome.visualiser.render import paint
        for look in ("tide", "light"):
            m = Model()
            m.look = look
            m.tide.set_fx({"reverb": 0.8, "delay": 0.8, "size": 0.5, "time": 0.5, "feedback": 0.8})
            m.tide.wells = [(0.8, 0.5, 1.0)]
            m.tide.dots = [(0.5, 0.5, 0.9)]
            m.tide.res_amount = 1.0
            for i in range(30):
                m.tide.tick(i * 0.1)
            img = QImage(640, 360, QImage.Format.Format_RGB32)
            paint(img, m, 3.0)


class SedimentEffects(unittest.TestCase):
    def test_it_paints_with_reverb_and_delay_in_both_looks(self):
        import math
        from PySide6.QtGui import QImage
        from biome.visualiser.model import Model
        from biome.visualiser.render import paint
        state = {"wave": [[0.4 + 0.3 * math.sin(i + r) for i in range(16)] for r in range(4)], "memory_filled": 60,
                 "memory_length": 120, "marks": [[0, 1, 0.3, 0.4, 0, 1.0]], "listening": False, "erosion": 0.1}
        for look in ("tide", "light"):
            m = Model()
            m.look = look
            m.tide.set_fx({"reverb": 0.8, "size": 0.8, "delay": 0.7, "time": 0.5, "feedback": 0.8})
            m.tide.pres["sediment"] = 1.0
            m.tide.want["sediment"] = True
            for i in range(60):
                m.tide._feed_sediment(i * 0.1, state)
                m.tide.tick(i * 0.1)
                m.tide.step(i * 0.1)
            img = QImage(640, 360, QImage.Format.Format_RGB32)
            paint(img, m, 6.0)
            self.assertGreater(m.tide.haze, 0.3)


class DelayTimeTurn(unittest.TestCase):
    def test_delay_wave_phase_is_smooth_and_settles_after_turning_time(self):
        from biome.visualiser.model import Model
        m = Model()
        T = m.tide
        t = 0.0
        steps = []
        for i in range(400):                                  # 40 s: time knob swept in the first 5 s, then held
            t += 0.1
            T.set_fx({"delay": 0.7, "time": 0.2 + 0.7 * min(1.0, i / 50.0) * (1 + 0.3 * (i % 7 == 0)) if i < 50 else 0.9,
                      "feedback": 0.5})
            before = T.echo_phase
            T.tick(t)
            steps.append(T.echo_phase - before)
        self.assertTrue(all(0 <= d <= 0.1 / 0.5 + 1e-9 for d in steps))     # never faster than the shortest spacing
        tail = steps[-100:]
        self.assertLess(max(tail) - min(tail), 1e-3)                        # settled: constant rate, nothing jumps


class ProjectorBrightness(unittest.TestCase):
    def test_boost_follows_the_setting(self):
        from biome.visualiser.model import Model
        m = Model()
        self.assertEqual(m.boost, 0.0)
        for level, want in (("bright", 0.5), ("brighter", 1.0), ("normal", 0.0), ("nonsense", 0.0)):
            m.feed(0.0, {"visuals_brightness": level})
            self.assertEqual(m.boost, want)
        m.feed(0.0, {})
        self.assertEqual(m.boost, 0.0)                      # an older BIOME that does not send it

    def test_plus_composition_lifts_mid_tones_and_clips_highlights(self):
        from PySide6.QtGui import QColor, QImage, QPainter
        src = QImage(2, 1, QImage.Format.Format_RGB32)
        src.setPixelColor(0, 0, QColor(60, 60, 60))
        src.setPixelColor(1, 0, QColor(200, 200, 200))
        out = QImage(2, 1, QImage.Format.Format_RGB32)
        p = QPainter(out)
        p.drawImage(0, 0, src)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
        p.setOpacity(1.0)
        p.drawImage(0, 0, src)
        p.end()
        self.assertEqual(out.pixelColor(0, 0).red(), 120)
        self.assertEqual(out.pixelColor(1, 0).red(), 255)


class MixerWeight(unittest.TestCase):
    def test_quiet_instruments_get_a_smaller_picture_and_muted_ones_fade(self):
        from biome.visualiser.model import Model
        m = Model()
        T = m.tide
        T.set_mix([["mycelium", "MYCELIUM", "front", -6.0, False, False],
                   ["sediment", "SEDIMENT", "bed", -30.0, False, False],
                   ["orbital", "ORBITAL", "bed", -12.0, False, False],
                   ["prism", "PRISM", "bed", -20.0, True, False]])
        self.assertEqual(T.weight["mycelium"], 1.0)
        self.assertEqual(T.weight["orbital"], 1.0)           # typical levels keep the full picture
        self.assertAlmostEqual(T.weight["sediment"], 0.55, places=2)
        self.assertEqual(T.weight["prism"], 0.0)
        self.assertEqual(T.weight["resonance"], 1.0)         # not in the mix rows: unchanged
        T.feed(0.0, {"mycelium": {"field": ()}, "sediment": {}, "prism": {}}, 0.2)
        self.assertTrue(T.want["sediment"])
        self.assertFalse(T.want["prism"])
        T.settle()
        self.assertAlmostEqual(T.pres["sediment"], 0.55, places=2)
        T.set_mix(None)
        self.assertTrue(all(v == 1.0 for v in T.weight.values()))

    def test_light_look_ignores_the_mixer(self):
        from biome.visualiser.model import Model
        m = Model()
        m.look = "light"
        m.feed(0.0, {"visuals_look": "light", "mix": [["sediment", "SEDIMENT", "bed", -30.0, False, False]], "mix_visual": {}})
        self.assertEqual(m.tide.weight["sediment"], 1.0)


class MyceliumEffects(unittest.TestCase):
    def _field(self, ids):
        return {"palette": [["a", [200, 150, 90]]], "field": [[i, 0, i, i] for i in ids]}

    def test_a_planting_keeps_reverb_and_delay_tails_but_a_whole_field_does_not(self):
        t = Tide()
        t.set_fx({"reverb": 0.8, "size": 0.8, "delay": 0.6, "time": 0.4, "feedback": 0.7})
        t._feed_mycelium(1.0, self._field([1, 2, 3, 4, 5]))        # first look: not events
        self.assertEqual(t.myc_hits, [])
        t._feed_mycelium(2.0, self._field([1, 2, 3, 4, 5, 6]))     # one new organism
        self.assertEqual(len(t.myc_hits), 1)
        h = t.myc_hits[0]
        self.assertEqual(h.rgb, (200, 150, 90))
        self.assertGreater(h.bleed_dur, 3.0)
        self.assertTrue(h.echo_amps)
        t._feed_mycelium(3.0, self._field(range(10, 20)))          # a whole new field (a scene recall)
        self.assertEqual(len(t.myc_hits), 1)

    def test_it_paints(self):
        from PySide6.QtGui import QImage
        from biome.visualiser.model import Model
        from biome.visualiser.render import paint
        for look in ("tide", "light"):
            m = Model()
            m.look = look
            m.tide.set_fx({"reverb": 0.8, "size": 0.8, "delay": 0.6, "time": 0.4, "feedback": 0.7})
            m.tide.pres["mycelium"] = 1.0
            m.tide._feed_mycelium(1.0, self._field([1]))
            m.tide._feed_mycelium(2.0, self._field([1, 2]))
            m.tide.tick(2.1)
            img = QImage(640, 360, QImage.Format.Format_RGB32)
            paint(img, m, 2.2)


class PrismEffects(unittest.TestCase):
    def _run(self, fx):
        t = Tide()
        t.set_fx(fx)
        t.have_prism = True
        t.pres["prism"] = 1.0
        t.want["prism"] = True
        now = 10.0
        t.step(now)
        t.band_levels = [0, 0, 0.9, 0, 0, 0, 0, 0]
        for i in range(1, 11):
            now += 0.05
            t.step(now)
        t.band_levels = [0.0] * 8                              # the sound stops
        for i in range(1, 41):                                 # two seconds later
            now += 0.05
            t.step(now)
        return t

    def test_reverb_makes_a_band_hang_after_the_sound_stops(self):
        dry = self._run({"reverb": 0.0, "delay": 0.0})
        wet = self._run({"reverb": 0.9, "size": 0.9, "delay": 0.0})
        self.assertGreater(wet.band_shown[2], dry.band_shown[2] + 0.15)

    def test_delay_gives_a_coming_in_band_echoes(self):
        none = self._run({"reverb": 0.0, "delay": 0.0})
        self.assertEqual(none.band_hits, [])
        t = Tide()
        t.set_fx({"delay": 0.7, "time": 0.5, "feedback": 0.8})
        t.have_prism = True
        t.pres["prism"] = 1.0
        t.want["prism"] = True
        t.step(10.0)
        t.band_levels = [0, 0, 0.9, 0, 0, 0, 0, 0]
        t.step(10.05)
        self.assertEqual(len(t.band_hits), 1)
        self.assertEqual(int(t.band_hits[0].x), 2)
        self.assertGreater(len(t.band_hits[0].echo_amps), 1)


class HitTails(unittest.TestCase):
    def test_delay_echoes_follow_the_delay_time_and_feedback(self):
        t = Tide()
        t.set_fx({"reverb": 0.0, "delay": 0.7, "time": 0.9, "feedback": 0.95, "size": 0.5})     # slow, high feedback
        t._add_hit(1.0, 0.5, 10.0, 1.0)
        slow = t.hits[-1]
        t.set_fx({"time": 0.1, "feedback": 0.2})                                                 # short, low feedback
        t._add_hit(1.0, 0.5, 10.0, 1.0)
        short = t.hits[-1]
        self.assertGreater(slow.echo_gap, 1.0)
        self.assertLess(short.echo_gap, 0.2)
        self.assertGreater(len(slow.echo_amps), 5)                 # a long trail
        self.assertLessEqual(len(short.echo_amps), 2)              # a brief copy
        self.assertGreater(slow.life, 5.0)
        self.assertLess(short.life, 3.0)

    def test_reverb_bleed_hangs_for_seconds_and_none_without_reverb(self):
        t = Tide()
        t.set_fx({"reverb": 0.9, "size": 0.9, "delay": 0.0})
        t._add_hit(1.0, 0.5, 0.0, 1.0)
        self.assertGreater(t.hits[-1].bleed_dur, 4.0)
        self.assertEqual(t.hits[-1].echo_amps, [])                 # no Delay send, no echoes
        t.set_fx({"reverb": 0.0})
        t._add_hit(1.0, 0.5, 0.0, 1.0)
        self.assertEqual(t.hits[-1].bleed, 0.0)
        t.tick(0.0)
        t.step(30.0) if hasattr(t, "step") else None
        self.assertLessEqual(len(t.hits), 6)

    def test_a_strike_in_the_state_makes_a_hit(self):
        t = Tide()
        t.set_fx({"reverb": 0.8, "delay": 0.5})
        state = {"resonance": {"nodes": [[0, 1, 1, 0, 0.9]]}}
        t._feed_resonance(1.0, state["resonance"])
        self.assertEqual(len(t.hits), 1)


class Squiggles(unittest.TestCase):
    def test_threads_fade_out_and_cost_nothing_when_off(self):
        t = Tide()
        t.tick(0.0)
        self.assertGreater(t.live_count(), 0)
        t.threads_on = False
        for i in range(1, 80):
            t.tick(i * 0.1)
        self.assertEqual(t.live_count(), 0)           # nothing to move or draw
        t.threads_on = True
        for i in range(80, 120):
            t.tick(i * 0.1)
        self.assertGreater(t.live_count(), 0)

    def test_setting_reaches_the_launcher_and_the_picture(self):
        from biome.visualiser.model import Model
        saved = []
        launcher = VisualiserLauncher(save=lambda k, v: saved.append((k, v)), log=lambda t: None)
        self.assertEqual(launcher.threads, "on")
        launcher.toggle_threads()
        self.assertEqual((launcher.threads, saved), ("off", [("threads", "off")]))
        launcher.set_threads("nonsense")
        self.assertEqual(launcher.threads, "off")
        m = Model()
        m.feed(1.0, {"visuals_threads": "off"})
        self.assertFalse(m.tide.threads_on)
        m.local_threads = "on"
        m.feed(2.0, {"visuals_threads": "off"})
        self.assertTrue(m.tide.threads_on)


class LightLook(unittest.TestCase):
    def test_light_is_the_tide_drawn_cheaply(self):
        from biome.visualiser.model import Model
        m = Model()
        m.look = "light"
        self.assertTrue(m.light)
        self.assertEqual(m.active_look, "tide")
        m.look = "tide"
        self.assertFalse(m.light)
        self.assertEqual(VisualiserLauncher().look, "light")      # the default on the mini
        self.assertEqual(VisualiserLauncher(look="nonsense").look, "light")

    def test_light_and_full_both_paint(self):
        from PySide6.QtGui import QImage
        from biome.visualiser.render import paint
        from biome.visualiser.model import Model
        for look in ("light", "tide"):
            m = Model()
            m.look = look
            img = QImage(640, 360, QImage.Format.Format_RGB32)
            m.step(1.0)
            paint(img, m, 1.0)


class LookButton(unittest.TestCase):
    def test_system_page_look_button(self):
        from PySide6.QtWidgets import QApplication
        from biome.ui.system import SystemPage
        QApplication.instance() or QApplication([])
        saved = []
        launcher = VisualiserLauncher(look="tide", save=lambda k, v: saved.append((k, v)), log=lambda t: None)
        c = type("C", (), {"command": lambda *a: None,
                           "snapshot": lambda self: type("S", (), {"params": ()})()})()
        page = SystemPage(c, visuals=launcher)
        self.assertEqual(page.look_button.text, "Visuals look: Tide")
        page._look_tapped()
        self.assertEqual(page.look_button.text, "Visuals look: Characters")
        self.assertEqual(saved, [("look", "characters")])
        page._look_tapped()
        self.assertEqual(page.look_button.text, "Visuals look: Light")     # Characters, then round to Light
        bare = SystemPage(c)
        self.assertTrue(bare.look_button.isHidden() and bare.busy_button.isHidden() and bare.intensity_button.isHidden())


if __name__ == "__main__":
    unittest.main()
