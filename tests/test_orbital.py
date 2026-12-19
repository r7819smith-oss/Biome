"""ORBITAL, OR-A: the space, the sun, objects placed, selected and cleared on the pads,
their lights and one hum per object (DESIGN_SPEC.md R10). Fake engine and controllers;
the hum SynthDef itself is checked in a real audio server in test_scsynth_integration."""

import math
import unittest

from biome.core.parameters import build_parameters
from biome.core.session import PlaySession
from legacy_lcxl import legacy_mapping as load_mapping
from biome.hal.controllers import load_profiles
from biome.hal.midi import ControlEvent, MidiManager
from biome.instruments import INSTRUMENTS
from biome.instruments.mycelium_sound import SCALES
from biome.instruments.orbital import (CALM_S, EDGE, FAMILY_VOICE, MAX_FORCES, MAX_SPEED, MAX_NOTE_VOICES, MAX_OBJECTS, SIZE,
                                       SPACE_COLOUR, SUN, SUN_PADS, Body, Orbital, scale_hz)
from biome.instruments.placeholders import PLACEHOLDERS
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_session import FakeEngine

LPP = "Launchpad Pro MK3"
LCX = "Launch Control XL 3"


def ev(device, kind, control, value=0, x=None, y=None):
    return ControlEvent(device, kind, control, value, x, y)


class OrbitalTests(unittest.TestCase):
    def setUp(self):
        self.now = 100.0
        self.midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        self.midi.poll(force=True)
        self.engine = FakeEngine()
        self.logged = []
        self.s = PlaySession(self.engine, self.midi, build_parameters(Orbital, -18.0),
                             load_mapping("orbital"), Orbital, clock=lambda: self.now,
                             log=self.logged.append)
        for e in self.midi.drain():
            self.s.handle(e)
        self.o = self.s.instrument
        self.s.tick()

    def run_for(self, seconds, step=0.02):
        for _ in range(int(round(seconds / step))):
            self.now += step
            self.s.tick()

    def press(self, x, y, velocity=100):
        self.s.handle(ev(LPP, "press", "pad", velocity, x, y))
        self.s.handle(ev(LPP, "release", "pad", 0, x, y))

    def clear(self):
        self.s.handle(ev(LPP, "press", "left_3", 127))
        self.s.handle(ev(LPP, "release", "left_3", 0))

    def hums(self):
        return [c for c in self.engine.of("synth_on") if c[2] == "biome_orb_hum"]

    def pads(self):
        driver = self.midi.driver(LPP)
        leds = self.s.desired_leds(LPP)
        return {(x, y): leds[driver.led_index("pad", x, y)] for y in range(8) for x in range(8)}

    def test_is_a_real_instrument_now(self):
        self.assertIs(INSTRUMENTS["orbital"], Orbital)
        self.assertTrue(Orbital.available)
        self.assertNotIn(Orbital, PLACEHOLDERS)

    def test_an_empty_pad_places_an_orbiting_object_with_a_hum(self):
        self.press(1, 4)
        self.assertEqual(len(self.o.bodies), 1)
        body = self.o.bodies[0]
        self.assertEqual(self.o.selected, 0, "the new object is selected")
        self.assertGreater(body.speed(), 0.5, "it starts already moving")
        self.run_for(0.1)
        self.assertEqual(len(self.hums()), 1)
        self.assertGreater(self.hums()[0][3]["amp"], 0)
        self.assertLessEqual(self.hums()[0][3]["amp"], 0.1, "a quiet hum")

    def test_the_sun_pads_are_refused(self):
        for pad in SUN_PADS:
            self.press(*pad)
        self.assertEqual(self.o.bodies, {})
        self.assertTrue(any("sun" in t for t in self.logged))

    def test_an_orbit_stays_in_the_space_and_keeps_going_round(self):
        self.press(1, 3)                               # about 2.5 pads from the sun
        angles = []
        for _ in range(40):                            # 20 s
            self.run_for(0.5)
            b = self.o.bodies[0]
            self.assertTrue(EDGE[0] <= b.x <= EDGE[1] and EDGE[0] <= b.y <= EDGE[1])
            self.assertGreater(b.distance(), 0.5, "never inside the sun")
            angles.append(math.atan2(b.y - SUN[1], b.x - SUN[0]))
        turned = sum((b - a + math.pi) % (2 * math.pi) - math.pi for a, b in zip(angles, angles[1:]))
        self.assertGreater(abs(turned), 2 * math.pi, "at least one full turn in 20 s")

    def test_hum_updates_are_limited(self):
        self.press(1, 3)
        self.run_for(10, step=0.005)                   # a fast control loop
        sets = self.engine.of("synth_set")
        self.assertGreater(len(sets), 20, "the hum follows the motion")
        self.assertLessEqual(len(sets), 10 * 15 + 2, "at most 15 updates a second")
        pans = [c[2]["pan"] for c in sets if "pan" in c[2]]
        self.assertLess(min(pans), -0.2)
        self.assertGreater(max(pans), 0.2, "the hum moves left and right as it orbits")
        self.assertTrue(all(-1 <= p <= 1 for p in pans))

    def test_pressing_an_object_selects_it_and_clear_removes_it(self):
        self.press(1, 1)
        self.press(6, 6)
        self.assertEqual(self.o.selected, 1)
        self.run_for(0.1)
        x, y = self.o.bodies[0].pad
        self.press(x, y)
        self.assertEqual(self.o.selected, 0)
        self.assertEqual(len(self.o.bodies), 2, "selecting adds nothing")
        self.clear()
        self.assertTrue(self.o.clearing)
        x, y = self.o.bodies[0].pad
        self.press(x, y)
        self.assertNotIn(0, self.o.bodies)
        self.assertFalse(self.o.clearing, "Clear is used once")
        self.assertEqual(len(self.engine.of("synth_release")), 1, "its hum fades out")
        self.clear()
        self.clear()
        self.assertFalse(self.o.clearing, "pressing Clear again cancels it")

    def test_at_most_eight_objects(self):
        free = [(x, y) for y in range(SIZE) for x in range(SIZE) if (x, y) not in SUN_PADS]
        for x, y in free[:MAX_OBJECTS + 2]:
            self.press(x, y)
        self.assertEqual(len(self.o.bodies), MAX_OBJECTS)
        self.assertEqual({b.family for b in self.o.bodies.values()}, {0, 1, 2, 3})
        self.assertTrue(any("eight" in t for t in self.logged))

    def test_harder_presses_throw_faster(self):
        self.press(1, 3, velocity=20)
        self.press(6, 4, velocity=127)                 # the same distance from the sun
        self.assertGreater(self.o.bodies[1].speed(), self.o.bodies[0].speed())

    def test_lights_show_space_sun_and_objects(self):
        pads = self.pads()
        self.assertTrue(all(pads[p] != (0, 0, 0) for p in SUN_PADS), "the sun glows")
        self.assertNotEqual(pads[(0, 0)], (0, 0, 0), "space is a dim blue, not off")
        self.press(0, 0)
        self.run_for(0.05)
        pad = self.o.bodies[0].pad
        self.assertGreater(sum(self.pads()[pad]), sum(pads[(0, 0)]), "the object is bright")

    def test_picture_state(self):
        self.press(1, 1)
        self.run_for(0.5)
        v = self.o.visual_state()
        self.assertEqual(v["space"], SIZE)
        self.assertEqual(len(v["bodies"]), 1)
        self.assertTrue(v["bodies"][0][5], "selected")
        self.assertTrue(v["trails"][0][1], "a trail behind it")

    def test_touch_places_like_a_pad(self):
        self.o.handle_touch("pad", (2, 6, True))
        self.assertEqual(len(self.o.bodies), 1)

    def test_simulation_speed_zero_point_one_nearly_stops(self):
        self.s.set_from_screen("orbital.sim_speed", 0.1)
        self.press(1, 3)
        start = (self.o.bodies[0].x, self.o.bodies[0].y)
        self.run_for(0.5)
        b = self.o.bodies[0]
        self.assertLess(math.hypot(b.x - start[0], b.y - start[1]), 0.3)

    def test_leaving_releases_every_hum(self):
        self.press(1, 1)
        self.press(6, 6)
        self.run_for(0.1)
        self.o.deactivate()
        self.assertEqual(self.o.bodies, {})
        self.assertEqual(len(self.engine.of("synth_release")), 2)

    def test_restart_starts_the_hums_again(self):
        self.press(1, 1)
        self.run_for(0.1)
        self.o.engine_replaced()
        self.run_for(0.1)
        self.assertEqual(len(self.hums()), 2)

    def test_space_colour_is_dark(self):
        self.assertLess(sum(SPACE_COLOUR), 60)



class OrbitalNoteTests(OrbitalTests):
    """OR-B: notes at the closest pass, each orbit and collisions; Scale and Key; the
    density limit; Quantise and Tempo."""

    def setUp(self):
        super().setUp()
        self.kinds = []
        play = self.o._play
        self.o._play = lambda body, kind, now: (self.kinds.append((body.slot, kind)),
                                                play(body, kind, now))

    def notes(self):
        return [c for c in self.engine.of("synth_on") if c[2] in FAMILY_VOICE]

    def test_an_elliptical_orbit_plays_at_its_closest_pass_and_each_orbit(self):
        self.s.set_from_screen("orbital.absorb", 30.0)  # 0.6.0a6: keep it, however it settles
        self.press(1, 3, velocity=127)                 # faster than circular: an ellipse
        self.run_for(30)
        kinds = [k for _, k in self.kinds]
        self.assertGreaterEqual(kinds.count("pass"), 2)
        self.assertGreaterEqual(kinds.count("orbit"), 2)
        notes = self.notes()
        self.assertEqual({c[2] for c in notes}, {"biome_orb_bell"}, "object 1 is a Bell")
        for c in notes:
            self.assertLessEqual(c[3]["amp"], 0.25)
            self.assertGreater(c[3]["decay"], 0.1)

    def test_each_family_has_its_own_voice(self):
        free = [(x, y) for y in range(SIZE) for x in range(SIZE) if (x, y) not in SUN_PADS]
        for x, y in free[::7][:8]:
            self.press(x, y, velocity=127)
        self.run_for(20)
        self.assertEqual({c[2] for c in self.notes()}, set(FAMILY_VOICE))

    def test_two_objects_collide_bounce_and_both_play(self):
        now = self.now
        self.o.bodies[0] = Body(0, 2.0, 1.0, 1.0, 0.0, now)
        self.o.bodies[2] = Body(2, 3.0, 1.0, -1.0, 0.0, now)
        self.s.set_from_screen("orbital.gravity", 0.25)
        self.run_for(0.6)
        self.assertIn((0, "collision"), self.kinds)
        self.assertIn((2, "collision"), self.kinds)
        self.assertLess(self.o.bodies[0].vx, 0.5, "bounced back")
        self.assertGreater(self.o.bodies[2].vx, -0.5)
        loud = [c for c in self.notes() if c[2] in ("biome_orb_bell", "biome_orb_pluck")]
        self.assertEqual(len(loud), 2)
        self.s.set_from_screen("orbital.collision", 0.0)  # fader 5 down: silent collisions
        self.assertEqual(self.o.note_args(self.o.bodies[0], "collision")["amp"], 0.0)

    def test_notes_are_in_the_scale_and_key(self):
        for key in (0, 2, 9):
            for scale in (0, 1, 2):
                steps = {(key + i) % 12 for i in SCALES[scale]}
                for family in range(4):
                    for degree in range(8):
                        for octave in (-1, 0, 1):
                            hz = scale_hz(family, degree, key, scale, octave)
                            self.assertTrue(40 <= hz <= 3000)
                            note = round(69 + 12 * math.log2(hz / 440))
                            self.assertIn(note % 12, steps, (key, scale, family, degree))
        self.s.set_from_screen("orbital.key", 2)
        self.press(1, 3)
        self.run_for(0.2)
        hz = self.hums()[-1][3]["freq"]
        self.assertIn(round(69 + 12 * math.log2(hz / 440)) % 12, {(2 + i) % 12 for i in SCALES[0]},
                      "the hum is in the key too")

    def test_closer_to_the_sun_is_higher(self):
        b = Body(0, 4.0, 1.0, 1.0, 0.0, self.now)
        far = self.o.note_args(b, "pass")["freq"]
        b.y = 3.0
        self.assertGreater(self.o.note_args(b, "pass")["freq"], far)

    def test_global_activity_limits_notes_a_second(self):
        self.s.set_from_screen("orbital.activity", 1.0)
        for i in range(MAX_OBJECTS):
            self.o._events += [(i, "pass")] * 3
            self.o.bodies[i] = Body(i, 1.0 + (i % 4), 1.0 + (i // 4) * 5, 0.0, 0.0, self.now)
        self.run_for(0.05)
        self.assertLessEqual(len(self.kinds), 1, "a budget of one note a second")
        self.assertGreater(self.o.notes_dropped, 10)

    def test_an_object_waits_between_notes_and_voices_are_bounded(self):
        self.o.bodies[0] = Body(0, 1.0, 1.0, 0.0, 0.0, self.now)
        self.o._events += [(0, "pass"), (0, "orbit")]
        self.run_for(0.02)
        self.assertEqual(len(self.kinds), 1, "120 ms between one object's notes")
        self.o._ringing = [self.now + 10] * MAX_NOTE_VOICES
        self.o.bodies[1] = Body(1, 6.0, 1.0, 0.0, 0.0, self.now)
        self.o._events.append((1, "pass"))
        self.run_for(0.02)
        self.assertEqual(len(self.kinds), 1, "no more than 16 notes ringing")

    def test_quantise_snaps_notes_to_sixteenths_of_the_tempo(self):
        self.s.handle(ev(LPP, "press", "left_5"))       # Quantise
        self.assertEqual(self.s.params.value("orbital.quantise"), 1)
        self.assertTrue(any("Quantise on" in t for t in self.logged))
        self.s.set_from_screen("orbital.tempo", 120.0)
        self.press(1, 3, velocity=127)
        self.run_for(20, step=0.013)
        grid = 60 / 120 / 4
        timed = [n for n in self.notes() if self.engine.starts_at[n[1]]]
        self.assertTrue(timed, "notes wait for the grid")
        for n in timed:
            self.assertLess(self.engine.starts_at[n[1]], grid + 1e-6)
        self.s.handle(ev(LPP, "press", "left_5"))
        self.assertEqual(self.s.params.value("orbital.quantise"), 0)

    def test_track_buttons_step_the_tempo(self):
        self.s.handle(ev(LCX, "press", "track_right"))
        self.assertEqual(self.s.params.value("orbital.tempo"), 91)
        self.s.handle(ev(LCX, "press", "track_left"))
        self.s.handle(ev(LCX, "press", "track_left"))
        self.assertEqual(self.s.params.value("orbital.tempo"), 89)

    def test_a_note_flashes_its_pad_white(self):
        self.o.bodies[0] = Body(0, 1.5, 1.5, 0.0, 0.0, self.now)
        self.o._events.append((0, "pass"))
        self.run_for(0.02)
        r, g, b = self.pads()[(1, 1)]
        self.assertGreater(min(r, g, b), 80, "white flash")
        self.run_for(0.3)
        self.assertLess(min(self.pads()[(1, 1)]), 80, "and it fades")

    def test_notes_tab_on_the_screen(self):
        groups = {name: ids for name, _c, ids in self.o.control_groups()}
        self.assertIn("orbital.scale", groups["Notes"])
        self.assertIn("orbital.quantise", groups["Notes"])


class OrbitalAbsorbTests(OrbitalNoteTests):
    """0.6.0a6 (Roy): objects that settle at the sun are absorbed after a while."""

    def test_an_object_resting_at_the_sun_is_absorbed_with_a_low_note_and_a_flash(self):
        self.o.bodies[0] = Body(0, SUN[0] + 0.7, SUN[1], 0.0, 0.0, self.now)
        self.run_for(4.0)
        self.assertIn(0, self.o.bodies, "not yet: 5 s to start")
        self.run_for(1.5)
        self.assertNotIn(0, self.o.bodies, "absorbed, slot free")
        self.assertIn((0, "absorb"), self.kinds)
        note = [c for c in self.notes()][-1]
        self.assertLessEqual(note[3]["amp"], 0.25)
        self.assertLess(note[3]["bright"], 0.3, "soft")
        self.assertTrue(any(c[1] for c in self.engine.of("synth_release")), "its hum fades out")
        self.assertTrue(any("absorbed" in t for t in self.logged))
        self.run_for(0.02)
        r, g, b = self.pads()[(3, 3)]
        self.assertGreater(min(r, g, b), 80, "the sun flashes")
        self.press(1, 1)
        self.assertIn(0, self.o.bodies, "a new object can take the slot")

    def test_the_time_is_a_setting(self):
        self.s.set_from_screen("orbital.absorb", 1.0)
        self.o.bodies[0] = Body(0, SUN[0] + 0.7, SUN[1], 0.0, 0.0, self.now)
        self.run_for(1.5)
        self.assertNotIn(0, self.o.bodies)
        groups = {name: ids for name, _c, ids in self.o.control_groups()}
        self.assertIn("orbital.absorb", groups["Space"])

    def test_orbits_that_only_pass_the_sun_are_kept(self):
        r, soft, gm = 2.0, 0.3, 5.0                    # a true circle 2 pads out
        v = math.sqrt(gm * r * r / (r * r + soft * soft) ** 1.5)
        self.o.bodies[0] = Body(0, SUN[0] + r, SUN[1], 0.0, v, self.now)
        self.run_for(60)
        self.assertEqual(set(self.o.bodies), {0})
        self.assertNotIn("absorb", [k for _, k in self.kinds])


class OrbitalForceTests(OrbitalTests):
    """OR-C: attractors and repulsors, pressure pushes, the slot row, Orbit lock,
    Freeze and Duplicate (proposal doc "ORBITAL: stage proposal")."""

    def button(self, control, device=LPP):
        self.s.handle(ev(device, "press", control, 127))
        self.s.handle(ev(device, "release", control, 0))

    def shift_press(self, x, y):
        self.s.handle(ev(LPP, "press", "corner_top_left", 127))
        self.press(x, y)
        self.s.handle(ev(LPP, "release", "corner_top_left", 0))

    def still(self, slot, x, y):
        self.o.bodies[slot] = Body(slot, x, y, 0.0, 0.0, self.now)
        return self.o.bodies[slot]

    def test_shift_and_a_pad_places_an_attractor_that_pulls(self):
        self.s.set_from_screen("orbital.gravity", 0.25)
        self.shift_press(0, 0)
        self.assertEqual([(f.x, f.y, f.repel) for f in self.o.forces], [(0.5, 0.5, False)])
        self.assertEqual(self.o.bodies, {}, "no object placed")
        b = self.still(0, 2.0, 0.5)
        self.run_for(0.3)
        self.assertLess(b.x, 2.0, "pulled towards the attractor at the left")
        r, g, bl = self.pads()[(0, 0)]
        self.assertGreater(min(r, g, bl), 20, "lit white")
        self.assertLess(abs(r - bl), 10)

    def test_shift_on_an_attractor_makes_it_a_repulsor_and_back(self):
        self.s.set_from_screen("orbital.gravity", 0.25)
        self.shift_press(0, 0)
        self.shift_press(0, 0)
        self.assertTrue(self.o.forces[0].repel)
        r, g, bl = self.pads()[(0, 0)]
        self.assertGreater(r, 3 * g, "lit red")
        b = self.still(0, 1.5, 0.5)
        self.run_for(0.3)
        self.assertGreater(b.x, 1.5, "pushed away")
        self.shift_press(0, 0)
        self.assertFalse(self.o.forces[0].repel)

    def test_clear_removes_a_force_and_there_is_a_limit(self):
        for x in range(MAX_FORCES + 1):
            self.shift_press(x, 0)
        self.assertEqual(len(self.o.forces), MAX_FORCES)
        self.clear()
        self.press(0, 0)
        self.assertEqual(len(self.o.forces), MAX_FORCES - 1)

    def test_attraction_zero_switches_forces_off(self):
        self.s.set_from_screen("orbital.gravity", 0.25)
        self.s.set_from_screen("orbital.attraction", 0.0)
        self.shift_press(0, 0)
        b = self.still(0, 1.5, 0.5)
        self.run_for(0.2)
        self.assertGreaterEqual(b.x, 1.5 - 1e-9)

    def test_attraction_knob_is_strip_5_middle(self):
        self.s.handle(ev(LCX, "turn", "encoder", 10, 4, 1))
        self.run_for(0.5)                              # knobs glide
        self.assertGreater(self.s.params.value("orbital.attraction"), 1.0)

    def test_pressing_harder_on_a_held_object_pushes_it(self):
        self.press(6, 3)
        b = self.o.bodies[0]
        x, y = b.pad
        self.s.handle(ev(LPP, "press", "pad", 100, x, y))
        before = b.speed()
        self.s.handle(ev(LPP, "pressure", "pad", 127, x, y))
        self.run_for(0.2)
        self.assertGreater(b.speed(), before + 0.3)
        self.s.handle(ev(LPP, "release", "pad", 0, x, y))
        self.assertEqual(b.push, 0.0)
        self.s.handle(ev(LPP, "press", "pad", 100, *b.pad))
        self.s.handle(ev(LPP, "pressure", "pad", 127, *b.pad))
        self.run_for(10)
        self.assertLessEqual(b.speed(), MAX_SPEED + 0.5, "never wild")

    def test_slot_row_selects_and_chooses_the_next_slot(self):
        self.button("track_select_6")
        self.press(1, 1)
        self.assertEqual(set(self.o.bodies), {5}, "the chosen slot: a Glass object")
        self.press(6, 6)
        self.assertEqual(set(self.o.bodies), {0, 5})
        self.button("track_select_6")
        self.assertEqual(self.o.selected, 5)
        colours = {a: self.o.button_colour(a, (100, 100, 100)) for a in ("slot_1", "slot_2")}
        self.assertGreater(sum(colours["slot_1"]), sum(colours["slot_2"]), "occupied slots are bright")

    def test_orbit_lock_keeps_a_perfect_circle(self):
        self.press(1, 3, velocity=127)                 # an ellipse
        b = self.o.bodies[0]
        self.button("left_6")
        self.assertTrue(b.locked)
        r = b.distance()
        self.run_for(40)
        self.assertIn(0, self.o.bodies, "a locked orbit is never absorbed")
        self.assertAlmostEqual(b.distance(), r, places=6)
        self.button("left_6")
        self.assertFalse(b.locked)

    def test_a_locked_object_holds_its_circle_when_hit(self):
        self.press(6, 3)
        a = self.o.bodies[0]
        self.button("left_6")
        r = a.distance()
        self.o.bodies[1] = Body(1, a.x - 0.3, a.y, 0.5, 0.0, self.now)
        self.run_for(0.5)
        self.assertAlmostEqual(a.distance(), r, places=6)

    def test_play_freezes_the_space_and_the_hums_hold(self):
        self.press(6, 3)
        self.run_for(0.2)
        b = self.o.bodies[0]
        self.button("left_7")
        x, y = b.x, b.y
        self.run_for(2)
        self.assertEqual((b.x, b.y), (x, y))
        self.assertTrue(self.hums(), "still humming")
        self.assertEqual(self.engine.of("synth_release"), [])
        self.button("left_7")
        self.run_for(0.2)
        self.assertNotEqual((b.x, b.y), (x, y))

    def test_duplicate_copies_the_selected_object_to_the_next_empty_pad(self):
        self.press(6, 3)
        self.button("left_6")                          # locked: the copy is locked too
        self.button("left_4")
        self.press(1, 4)
        self.assertEqual(set(self.o.bodies), {0, 1}, "same family (Bell) where free")
        copy = self.o.bodies[1]
        self.assertTrue(copy.locked)
        self.assertGreater(copy.speed(), 0.5)
        self.assertFalse(self.o.duplicating)

    def test_duplicate_without_a_selection_says_so(self):
        self.button("left_4")
        self.assertFalse(self.o.duplicating)
        self.assertTrue(any("Select an object" in t for t in self.logged))


class OrbitalShapingTests(OrbitalNoteTests):
    """OR-D: the full Launch Control layout, the Shift layer, family buttons, Diffusion,
    Pitch range, Spatial movement and sample-library voices."""

    def lcx(self, control, pressed=True, x=None):
        self.s.handle(ev(LCX, "press" if pressed else "release", control, 127 if pressed else 0, x))

    def tap_shift(self):
        self.lcx("shift")
        self.lcx("shift", False)

    def turn(self, strip, row, ticks=10):
        self.s.handle(ev(LCX, "turn", "encoder", ticks, strip - 1, row - 1))
        self.run_for(0.5)

    def test_a_shift_tap_latches_layer_two_on_strips_1_to_4(self):
        self.tap_shift()
        self.assertTrue(self.o.layer2)
        self.turn(1, 1)
        self.turn(1, 2)
        self.turn(1, 3)
        v = self.s.params.value
        self.assertGreater(v("orbital.ecc_1"), 0.3)
        self.assertGreater(v("orbital.drift_1"), 0.0)
        self.assertGreater(v("orbital.env_1"), 0.5)
        self.assertEqual(v("orbital.mass_1"), 0.5, "layer 1 untouched")
        self.turn(5, 1)
        self.assertGreater(v("orbital.gravity"), 1.0, "strips 5-8 keep their meaning")
        self.tap_shift()
        self.assertFalse(self.o.layer2)

    def test_strips_6_and_7_bottom_and_middle(self):
        self.turn(6, 3, -10)
        self.turn(7, 2)
        self.turn(7, 3)
        v = self.s.params.value
        self.assertLess(v("orbital.space"), 1.0)
        self.assertGreater(v("orbital.diffusion"), 0.0)
        self.assertGreater(v("orbital.range"), 0.5)

    def test_eccentricity_zero_starts_a_perfect_circle(self):
        self.s.set_from_screen("orbital.ecc_1", 0.0)
        self.press(6, 3, velocity=127)
        b = self.o.bodies[0]
        r = b.distance()
        self.run_for(6)
        self.assertAlmostEqual(b.distance(), r, delta=0.05)

    def test_drift_makes_objects_wander(self):
        r, soft, gm = 2.0, 0.3, 5.0
        v = math.sqrt(gm * r * r / (r * r + soft * soft) ** 1.5)
        self.o.bodies[0] = Body(0, SUN[0] + r, SUN[1], 0.0, v, self.now)
        self.s.set_from_screen("orbital.drift_1", 1.0)
        self.run_for(10)
        self.assertGreater(abs(self.o.bodies[0].distance() - r), 0.05)

    def test_envelope_sets_how_long_notes_ring(self):
        b = Body(0, 1.5, 1.5, 0.0, 0.0, self.now)
        mid = self.o.note_args(b, "pass")["decay"]
        self.s.set_from_screen("orbital.env_1", 1.0)
        self.assertAlmostEqual(self.o.note_args(b, "pass")["decay"], mid * 3, places=5)

    def test_pitch_range_and_spatial_movement(self):
        b = Body(0, 0.5, SUN[1], 0.0, 0.0, self.now)
        b.x = SUN[0] + 0.7                              # near the sun
        high = self.o.note_args(b, "pass")["freq"]
        self.s.set_from_screen("orbital.range", 1.0)
        self.assertGreater(self.o.note_args(b, "pass")["freq"], high)
        b.x = 0.5
        self.assertLess(self.o.note_args(b, "pass")["pan"], -0.5)
        self.s.set_from_screen("orbital.space", 0.0)
        self.assertEqual(self.o.note_args(b, "pass")["pan"], 0.0)

    def test_diffusion_plays_a_soft_cluster(self):
        self.o.bodies[0] = Body(0, 1.5, 1.5, 0.0, 0.0, self.now)
        self.o._events.append((0, "pass"))
        self.run_for(0.02)
        self.assertEqual(len(self.notes()), 1)
        self.s.set_from_screen("orbital.diffusion", 1.0)
        self.o.bodies[0].last_note = -1
        self.o._events.append((0, "pass"))
        self.run_for(0.02)
        cluster = self.notes()[1:]
        self.assertEqual(len(cluster), 3)
        self.assertEqual(len({round(c[3]["freq"], 3) for c in cluster}), 3, "detuned")
        self.assertLess(max(c[3]["amp"] for c in cluster[1:]), cluster[0][3]["amp"], "copies softer")

    def test_upper_button_mutes_a_family_and_lower_locks_it(self):
        self.press(6, 3)
        self.press(1, 4)                                # both Bell (slots 0, 1)
        self.run_for(0.2)
        self.lcx("button_upper", x=0)
        self.assertIn(0, self.o.muted)
        self.o._events.append((0, "pass"))
        self.run_for(0.2)
        self.assertEqual(self.notes(), [], "muted: no notes")
        self.assertEqual(self.o._hum_args(self.o.bodies[0])["amp"], 0.0)
        self.lcx("button_upper", x=0)
        self.assertNotIn(0, self.o.muted)
        self.lcx("button_lower", x=0)
        self.assertTrue(all(b.locked for b in self.o.bodies.values()))
        self.lcx("button_lower", x=0)
        self.assertFalse(any(b.locked for b in self.o.bodies.values()))

    def test_launch_control_play_freezes(self):
        self.lcx("play")
        self.assertTrue(self.o.frozen)

    def test_shift_and_upper_switches_a_family_to_its_sample(self):
        self.lcx("shift")
        self.lcx("button_upper", x=2)
        self.lcx("shift", False)
        self.assertEqual(self.s.params.value("orbital.sound_3"), 1)
        self.assertFalse(self.o.layer2, "a Shift used with a button is not a tap")
        self.assertTrue(self.o.sample_slot_in_use("glass"))
        self.assertFalse(self.o.sample_slot_in_use("bell"))
        self.assertEqual(set(self.o.sample_slots), {"bell", "pluck", "glass", "low"})

    def test_a_sample_family_plays_its_sound_pitched_by_the_note(self):
        self.s.set_from_screen("orbital.sound_1", 1)
        self.o.sounds[0].buffer = lambda: 123           # as if loaded by the sample bank
        b = Body(0, 1.5, 1.5, 0.0, 0.0, self.now)
        self.o.bodies[0] = b
        self.o._events.append((0, "orbit"))             # degree 0: the sound as recorded
        self.run_for(0.02)
        plays = [c for c in self.engine.of("synth_on") if c[2] == "biome_orb_sample"]
        self.assertEqual(len(plays), 1)
        args = plays[0][3]
        self.assertEqual(args["buf"], 123)
        self.assertLessEqual(args["amp"], 0.25)
        self.assertGreater(args["rate"], 0.2)

    def test_a_sample_not_loaded_falls_back_to_the_synth(self):
        self.s.set_from_screen("orbital.sound_1", 1)
        self.o.sounds[0].buffer = lambda: None
        self.o.bodies[0] = Body(0, 1.5, 1.5, 0.0, 0.0, self.now)
        self.o._events.append((0, "pass"))
        self.run_for(0.02)
        self.assertEqual([c[2] for c in self.notes()], ["biome_orb_bell"])

    def test_choosing_a_sound_on_the_samples_page(self):
        self.o.choose_sample("low", "Mist.wav")
        self.assertEqual(self.o.sample_choices()["low"], "Mist.wav")
        self.o.use_samples({})
        self.assertEqual(self.o.sample_choices()["low"], "Pulse.wav")


class OrbitalSoundChoiceTests(OrbitalTests):
    """0.6.0a9 (Roy): which family a sound goes to, from the Launchpad's slot row."""

    def button(self, control):
        self.s.handle(ev(LPP, "press", control, 127))
        self.s.handle(ev(LPP, "release", control, 0))

    def test_the_slot_row_chooses_the_family_even_when_empty(self):
        self.assertEqual(self.o.sample_focus(), "bell")
        self.button("track_select_5")                  # an empty Glass slot
        self.assertEqual(self.o.sample_focus(), "glass")
        self.s.open_page("samples")
        self.button("track_select_8")                  # on the Samples page too
        self.assertEqual(self.o.sample_focus(), "low")
        self.assertTrue(any("Sounds now go to Low" in t for t in self.logged))
        lit = {n: sum(self.o.button_colour(f"slot_{n}", (100, 100, 100))) for n in (1, 7, 8)}
        self.assertGreater(lit[7], 3 * lit[1], "the Low slots are lit, the others dim")
        self.assertEqual(lit[7], lit[8])

    def test_selecting_an_object_or_touching_its_knob_follows(self):
        self.press(6, 3)
        self.button("track_select_3")                  # empty Pluck slot
        self.press(*self.o.bodies[0].pad)              # select the Bell object again
        self.assertEqual(self.o.sample_focus(), "bell")
        self.s.handle(ev(LCX, "turn", "encoder", 1, 3, 0))   # strip 4: Low's mass
        self.assertEqual(self.o.sample_focus(), "low")

    def test_set_and_step_the_focus(self):
        self.o.set_sample_focus("pluck")
        self.assertEqual(self.o.sample_focus(), "pluck")
        self.o.step_sample_focus(-1)
        self.assertEqual(self.o.sample_focus(), "bell")
        self.o.step_sample_focus(-1)
        self.assertEqual(self.o.sample_focus(), "low")


class OrbitalTouchTests(OrbitalNoteTests):
    """OR-E: the screen picture and touch."""

    def touch(self, name, value):
        self.o.handle_touch(name, value)

    def test_a_drag_throws_an_object(self):
        self.touch("pad", (6, 3, True))
        b = self.o.bodies[0]
        x0, y0 = b.x, b.y
        self.touch("throw", (x0, y0, x0, y0 - 2.0))      # dragged two pads up
        self.assertAlmostEqual(b.vx, 0.0)
        self.assertAlmostEqual(b.vy, -3.0)
        self.touch("throw", (x0, y0, x0 + 20, y0))       # never wild
        self.assertLessEqual(b.speed(), MAX_SPEED + 1e-9)
        self.touch("throw", (0.2, 0.2, 3.0, 3.0))        # no object there: nothing
        self.assertLessEqual(b.speed(), MAX_SPEED + 1e-9)

    def test_attractor_button_works_like_shift_for_one_tap(self):
        self.touch("force", True)
        self.assertTrue(self.o.visual_state()["armed"])
        self.touch("pad", (0, 0, True))
        self.assertEqual(len(self.o.forces), 1)
        self.assertEqual(self.o.bodies, {})
        self.assertFalse(self.o.force_armed)
        self.touch("pad", (2, 0, True))
        self.assertEqual(len(self.o.bodies), 1, "the next tap places an object again")
        self.touch("force", True)
        self.touch("pad", (0, 0, True))
        self.assertTrue(self.o.forces[0].repel)

    def test_side_buttons(self):
        self.touch("pad", (6, 3, True))
        self.touch("lock", True)
        self.assertTrue(self.o.bodies[0].locked)
        self.touch("freeze", True)
        self.assertTrue(self.o.frozen)
        self.touch("duplicate", True)
        self.touch("pad", (1, 1, True))
        self.assertEqual(len(self.o.bodies), 2)
        self.touch("clear", True)
        self.touch("pad", (1, 1, True))
        self.assertEqual(len(self.o.bodies), 1)

    def test_the_picture_shows_passes_and_information(self):
        self.s.set_from_screen("orbital.absorb", 30.0)
        self.press(1, 3, velocity=127)
        self.run_for(20)
        v = self.o.visual_state()
        self.assertTrue(v["passes"], "a ring where it passed closest")
        self.assertIn("1 of 8 objects", v["info"])
        self.assertTrue(any(line.startswith("Object 1: Bell") for line in v["info"]))

    def test_the_picture_draws_and_a_drag_sends_a_throw(self):
        from PySide6.QtCore import QPointF, Qt
        from PySide6.QtGui import QMouseEvent
        from PySide6.QtCore import QEvent
        from PySide6.QtWidgets import QApplication
        from biome.ui.picture import InstrumentPicture
        app = QApplication.instance() or QApplication([])
        self.press(6, 3)
        self.o.handle_touch("force", True)
        self.run_for(1)
        w = InstrumentPicture()
        w.resize(900, 500)
        w.show_state("ORBITAL", (100, 100, 200), self.o.visual_state())
        self.assertFalse(w.grab().toImage().isNull())
        self.assertIn(("force", True), w._chips)
        sent = []
        w.touched.connect(lambda n, v: sent.append((n, v)))
        from PySide6.QtCore import QRectF
        left, top, cell = w._grid(QRectF(w.rect()).adjusted(1, 1, -1, -1))

        def mouse(kind, gx, gy):
            pos = QPointF(left + gx * cell, top + gy * cell)
            buttons = Qt.NoButton if kind == QEvent.MouseButtonRelease else Qt.LeftButton
            return QMouseEvent(kind, pos, pos, Qt.LeftButton, buttons, Qt.NoModifier)
        w.mousePressEvent(mouse(QEvent.MouseButtonPress, 6.5, 3.5))
        w.mouseMoveEvent(mouse(QEvent.MouseMove, 6.5, 1.5))
        w.mouseReleaseEvent(mouse(QEvent.MouseButtonRelease, 6.5, 1.5))
        names = [n for n, _ in sent]
        self.assertEqual(names, ["pad", "pad", "throw"])
        x0, y0, x1, y1 = sent[-1][1]
        self.assertAlmostEqual(y1 - y0, -2.0, places=3)


class OrbitalPresetTests(OrbitalTests):
    """OR-F: the factory presets recall and play."""

    def recall(self, name):
        import tempfile
        from pathlib import Path
        from biome.core.presets import PresetStore
        store = PresetStore(Path(tempfile.mkdtemp()))
        info = store.find("orbital", name, "factory")
        for pid, v in store.load(info, "orbital").items():
            self.s.set_from_screen(pid, v)
        self.o.use_samples(store.load_samples(info, "orbital"))

    def test_every_factory_preset_recalls_and_runs_safely(self):
        for name in ("Still orbit", "Slow bells", "Pluck lattice", "Glass storm", "Deep marimba",
                     "Drift fog", "Sample walk"):
            self.recall(name)
            self.o.release_all()
            for x, y in ((6, 3), (1, 4), (4, 6), (3, 1), (6, 6), (1, 1), (5, 1), (2, 6)):
                self.press(x, y, velocity=110)
            self.run_for(15)
            self.assertLessEqual(len(self.o.bodies), 8)
            for c in self.engine.of("synth_on"):
                if c[2] in FAMILY_VOICE or c[2] == "biome_orb_hum":
                    self.assertLessEqual(c[3]["amp"], 0.25, name)

    def test_sample_walk_sets_every_family_to_sample_with_its_sounds(self):
        self.recall("Sample walk")
        self.assertEqual([self.s.params.value(f"orbital.sound_{n}") for n in range(1, 5)], [1] * 4)
        self.assertEqual(self.o.sample_choices(),
                         {"bell": "Pulse.wav", "pluck": "Pluck rain.wav", "glass": "Pluck rain.wav",
                          "low": "Pulse.wav"})


class InteractionTests(OrbitalForceTests):
    """OR-I1 (0.10.10a1): slow pull between objects, Calm, softer collision touch."""

    def pair(self):
        now = self.now
        self.o.bodies[6] = Body(6, 1.0, 1.0, 0.0, 0.0, now)       # Low: the heaviest family
        self.o.bodies[0] = Body(0, 1.0, 3.0, 0.0, 0.0, now)       # Bell
        self.s.set_from_screen("orbital.gravity", 0.25)
        self.s.set_from_screen("orbital.attraction", 0.0)

    def test_pull_zero_is_exactly_the_old_physics(self):
        self.pair()
        a, b = self.o.bodies[6], self.o.bodies[0]
        self.run_for(1.0)
        self.assertEqual((a.pax, a.pay, b.pax, b.pay), (0.0, 0.0, 0.0, 0.0))

    def test_pull_draws_objects_together_and_heavy_pulls_harder(self):
        self.pair()
        self.s.set_from_screen("orbital.pull", 1.0)
        a, b = self.o.bodies[6], self.o.bodies[0]
        self.run_for(4.0)
        self.assertGreater(a.pay, 0.0, "the heavy one is pulled up a little")
        self.assertLess(b.pay, 0.0, "the light one is pulled down")
        self.assertGreater(abs(b.pay), abs(a.pay) * 2, "the light one moves more")

    def test_pull_is_capped_and_speed_stays_bounded(self):
        self.pair()
        self.o.bodies[6].x, self.o.bodies[6].y = 1.0, 2.9           # nearly touching
        self.s.set_from_screen("orbital.pull", 1.0)
        for _ in range(100):
            self.run_for(0.2)
            for b in self.o.bodies.values():
                self.assertLessEqual(math.hypot(b.pax, b.pay), 1.0 + 1e-6)
                self.assertLess(b.speed(), 12.0)
                self.assertTrue(0 <= b.x <= SIZE and 0 <= b.y <= SIZE)

    def test_the_pull_setting_glides(self):
        self.pair()
        self.s.set_from_screen("orbital.pull", 1.0)
        self.run_for(0.1)
        self.assertLess(self.o._pull_s, 0.2, "no step")
        self.run_for(8.0)
        self.assertGreater(self.o._pull_s, 0.95)

    def test_strip_5_bottom_knob_is_pull(self):
        from biome.core.session import load_mapping as real_mapping
        found = [e["parameter"] for e in real_mapping("orbital")["encoders"]["assign"]
                 if e["device"] == LCX and e["strip"] == 5 and e["row"] == 3]
        self.assertEqual(found, ["orbital.pull"])

    def test_calm_eases_a_wild_object_towards_a_circle_and_ends(self):
        now = self.now
        self.o.bodies[0] = Body(0, 6.0, 4.0, 0.0, 3.5, now)        # far too fast for a circle
        self.s.set_from_screen("orbital.attraction", 0.0)
        self.o._calm_now()
        self.run_for(1.0)
        self.assertGreater(self.o._calm, 0.1)
        self.run_for(CALM_S + 8)
        self.assertLess(self.o._calm, 0.05, "calm fades out by itself")
        self.assertIn("calm", self.o.visual_state())

    def test_shift_and_play_is_calm_not_freeze(self):
        self.s.handle(ev(LPP, "press", "corner_top_left", 127))
        self.button("left_7")
        self.s.handle(ev(LPP, "release", "corner_top_left", 0))
        self.assertFalse(self.o.frozen)
        self.assertGreater(self.o._calm_until, self.now)
        self.o.handle_touch("calm", True)

    def test_collisions_are_a_soft_touch(self):
        self.pair()
        args = self.o.note_args(self.o.bodies[0], "collision")
        self.o.bodies[0].vx = 1.0
        base = self.o.note_args(self.o.bodies[0], "pass")
        self.assertLess(args["bright"], base["bright"])

    def test_pull_is_a_control_on_the_screen(self):
        groups = {g[0]: g[2] for g in self.o.control_groups()}
        self.assertIn("orbital.pull", groups["Interaction"])


class ChainTests(OrbitalForceTests):
    """OR-I2 (0.10.10a2): Touch (Bounce, Stick, Split) and chains."""

    def hit(self, a=(0, 2.0), b=(2, 3.0)):
        self.s.set_from_screen("orbital.attraction", 0.0)
        self.s.set_from_screen("orbital.gravity", 0.25)
        self.s.set_from_screen("orbital.activity", 16)
        now = self.now
        self.o.bodies[a[0]] = Body(a[0], a[1], 1.0, 1.0, 0.0, now)
        self.o.bodies[b[0]] = Body(b[0], b[1], 1.0, -1.0, 0.0, now)

    def kinds(self):
        return [c[2] for c in self.engine.of("synth_on") if c[2].startswith("biome_orb_") and c[2] != "biome_orb_hum"]

    def test_defaults_change_nothing(self):
        self.assertEqual(self.s.params.value("orbital.touch"), 0)
        self.assertEqual(self.s.params.value("orbital.chain_len"), 0)
        self.hit()
        self.run_for(5.0)
        self.assertEqual(len(self.o.bodies), 2)
        self.assertEqual(self.o._chains, [])

    def test_stick_merges_into_the_heavier_and_frees_the_slot(self):
        self.s.set_from_screen("orbital.touch", 1)
        self.hit(a=(0, 2.0), b=(6, 3.0))             # Bell and Low
        self.run_for(0.6)
        self.assertEqual(sorted(self.o.bodies), [6], "the Low one stays")
        self.assertLessEqual(self.o.bodies[6].speed(), MAX_SPEED)

    def test_stick_leaves_locked_objects_alone(self):
        self.s.set_from_screen("orbital.touch", 1)
        self.hit()
        self.o._lock(self.o.bodies[0], True)
        self.run_for(0.6)
        self.assertEqual(len(self.o.bodies), 2)

    def test_split_makes_a_gentle_new_object_and_is_rate_limited(self):
        self.s.set_from_screen("orbital.touch", 2)
        self.hit()
        self.run_for(0.6)
        self.assertEqual(len(self.o.bodies), 3)
        new = [b for b in self.o.bodies.values() if b.slot not in (0, 2)][0]
        self.assertLessEqual(new.speed(), MAX_SPEED / 2 + 1e-9)
        self.o._collided.clear()
        self.o.bodies[0].x, self.o.bodies[0].vx, self.o.bodies[2].x, self.o.bodies[2].vx = 2.0, 1.0, 3.0, -1.0
        self.o.bodies[0].y = self.o.bodies[2].y = 1.0
        self.run_for(0.6)
        self.assertLessEqual(len(self.o.bodies), 3, "not again within six seconds")

    def test_split_needs_a_free_slot(self):
        self.s.set_from_screen("orbital.touch", 2)
        now = self.now
        for slot in range(8):
            self.o.bodies[slot] = Body(slot, 1.0 + slot * 0.1, 6.0 + (slot % 2) * 0.3, 0.0, 0.0, now)
        self.o._split(self.o.bodies[0], self.o.bodies[1], 1.0)
        self.assertEqual(len(self.o.bodies), 8)

    def test_a_collision_starts_a_slow_quieter_ripple(self):
        self.s.set_from_screen("orbital.chain_len", 3)
        self.o.bodies[4] = Body(4, 2.0, 6.0, 0.0, 0.0, self.now)
        self.o.bodies[7] = Body(7, 5.5, 6.5, 0.0, 0.0, self.now)
        self.hit()
        self.run_for(0.5)
        t0 = self.now
        self.assertTrue(self.o._chains, "a ripple is on its way")
        self.assertGreaterEqual(self.o._chains[0]["due"] - t0, 0.4)
        kinds = []
        real = self.o._play
        self.o._play = lambda body, kind, now: (kinds.append(kind), real(body, kind, now))
        self.run_for(8.0)
        self.assertGreaterEqual(kinds.count("chain"), 2, "the ripple reaches its neighbours")
        starts = kinds.count("collision") + kinds.count("pass") + 2
        self.assertLessEqual(kinds.count("chain"), 3 * starts, "at most three links for each note that starts one")

    def test_chain_notes_are_quieter_each_link_and_softer(self):
        self.s.set_from_screen("orbital.chain_len", 3)
        body = self.o.bodies[0] = Body(0, 2.0, 1.0, 1.0, 0.0, self.now)
        self.o._chain_gain = 1.0
        loud = self.o.note_args(body, "pass")["amp"]
        self.o._chain_gain = 0.5
        soft = self.o.note_args(body, "chain")["amp"]
        self.assertLess(soft, loud * 0.6)

    def test_ripples_are_bounded_and_within_the_note_budget(self):
        self.s.set_from_screen("orbital.chain_len", 4)
        self.s.set_from_screen("orbital.activity", 1)
        now = self.now
        for slot in range(8):
            self.o.bodies[slot] = Body(slot, 1.0 + slot * 0.7, 6.5, 0.0, 0.0, now)
        for slot in range(8):
            self.o._chain_start(self.o.bodies[slot], now)
        self.assertLessEqual(len(self.o._chains), 3)
        for _ in range(60):
            self.run_for(0.5)
            self.assertLessEqual(len(self.o._chains), 3)
            self.assertLessEqual(len(self.o._ringing), MAX_NOTE_VOICES)

    def test_a_chain_never_visits_an_object_twice_and_ends(self):
        self.s.set_from_screen("orbital.chain_len", 4)
        now = self.now
        for slot in (0, 2, 4):
            self.o.bodies[slot] = Body(slot, 1.0 + slot, 6.5, 0.0, 0.0, now)
        self.o._chain_start(self.o.bodies[0], now)
        self.run_for(20.0)
        self.assertEqual(self.o._chains, [])

    def test_shift_duplicate_steps_touch(self):
        self.s.handle(ev(LPP, "press", "corner_top_left", 127))
        self.button("left_4")
        self.s.handle(ev(LPP, "release", "corner_top_left", 0))
        self.assertEqual(self.s.params.value("orbital.touch"), 1)
        self.assertFalse(self.o.duplicating)

    def test_touch_chip_and_mapping(self):
        self.o.handle_touch("touch", True)
        self.assertEqual(self.s.params.value("orbital.touch"), 1)
        self.assertIn("touch", self.o.visual_state())
        from biome.core.session import load_mapping as real_mapping
        got = {(e["strip"], e["row"]): e["parameter"] for e in real_mapping("orbital")["encoders"]["assign"]
               if e["device"] == LCX}
        self.assertEqual(got[(6, 1)], "orbital.chain_len")
        self.assertEqual(got[(7, 1)], "orbital.touch")
        self.assertEqual(got[(7, 2)], "orbital.chain_delay")

    def test_restore_clears_ripples(self):
        self.o._chains.append({"due": 1e9, "slot": 0, "from": 0, "left": 1, "gain": 1.0, "seen": {0}})
        self.o.release_all()
        self.assertEqual(self.o._chains, [])


class LinkTests(OrbitalForceTests):
    """OR-I3 (0.10.10a3): links between two objects, scenes and restore."""

    def two(self, gap=3.0):
        self.s.set_from_screen("orbital.attraction", 0.0)
        self.s.set_from_screen("orbital.gravity", 0.25)
        now = self.now
        self.o.bodies[0] = Body(0, 1.0, 1.0, 0.0, 0.0, now)
        self.o.bodies[2] = Body(2, 1.0 + gap, 1.0, 0.0, 0.0, now)

    def shift_object(self, slot):
        b = self.o.bodies[slot]
        self.s.handle(ev(LPP, "press", "corner_top_left", 127))
        self.press(int(b.x), int(b.y))
        self.s.handle(ev(LPP, "release", "corner_top_left", 0))

    def test_shift_and_two_objects_link_and_again_unlink(self):
        self.two()
        self.shift_object(0)
        self.assertEqual(self.o.link_from, 0)
        self.shift_object(2)
        self.assertEqual(list(self.o.links), [(0, 2)])
        self.shift_object(0)
        self.shift_object(2)
        self.assertEqual(self.o.links, {})

    def test_the_same_object_twice_cancels(self):
        self.two()
        self.shift_object(0)
        self.shift_object(0)
        self.assertEqual((self.o.links, self.o.link_from), ({}, None))

    def test_there_is_a_limit(self):
        now = self.now
        for slot in range(8):
            self.o.bodies[slot] = Body(slot, 1.0 + slot * 0.8, 6.5, 0.0, 0.0, now)
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 4)):
            self.o.link_from = a
            self.o._link_pick(self.o.bodies[b])
        self.o.link_from = 5
        self.o._link_pick(self.o.bodies[6])
        self.assertEqual(len(self.o.links), 4)

    def test_a_link_pulls_stretched_objects_together_and_keeps_them_bounded(self):
        self.two(gap=3.0)
        self.o.links[(0, 2)] = 1.5
        self.s.set_from_screen("orbital.absorb", 30)
        d0 = math.hypot(self.o.bodies[2].x - self.o.bodies[0].x, self.o.bodies[2].y - self.o.bodies[0].y)
        for _ in range(50):
            self.run_for(0.2)
            for b in self.o.bodies.values():
                self.assertLess(b.speed(), 6.5)
                self.assertTrue(0 <= b.x <= SIZE and 0 <= b.y <= SIZE)
            if _ == 9:
                d1 = math.hypot(self.o.bodies[2].x - self.o.bodies[0].x, self.o.bodies[2].y - self.o.bodies[0].y)
        self.assertLess(d1, d0)

    def test_the_lighter_object_moves_more(self):
        self.two(gap=3.0)
        del self.o.bodies[2]
        self.o.bodies[6] = Body(6, 4.0, 1.0, 0.0, 0.0, self.now)       # Low is heavy
        self.s.set_from_screen("orbital.gravity", 0.25)
        self.o.links[(0, 6)] = 1.5
        self.run_for(1.0)
        self.assertGreater(abs(self.o.bodies[0].vx), abs(self.o.bodies[6].vx))

    def test_removing_an_object_drops_its_links(self):
        self.two()
        self.o.links[(0, 2)] = 2.0
        self.o._remove(0)
        self.assertEqual(self.o.links, {})

    def test_links_are_saved_and_restored_and_old_states_load(self):
        self.two()
        self.o.links[(0, 2)] = 2.0
        state = self.o.save_state()
        self.assertEqual(state["links"], [[0, 2, 2.0]])
        self.o.restore_state(state)
        self.assertEqual(self.o.links, {(0, 2): 2.0})
        old = dict(state)
        del old["links"]
        self.o.restore_state(old)
        self.assertEqual(self.o.links, {})
        bad = dict(state, links=[[0, 9, 1.0], "x", [0, 0, 1.0], [0, 2, "q"]])
        self.o.restore_state(bad)
        self.assertEqual(self.o.links, {})

    def test_the_picture_state_draws_links_and_the_chip_arms_linking(self):
        self.two()
        self.o.links[(0, 2)] = 2.0
        self.assertEqual(len(self.o.visual_state()["links"]), 1)
        self.o.handle_touch("link", True)
        self.assertTrue(self.o.visual_state()["link_armed"])
        self.o.handle_touch("pad", (1, 1, True))
        self.o.handle_touch("pad", (4, 1, True))
        self.assertEqual(self.o.links, {})              # they were linked already: unlinked
        self.assertFalse(self.o.link_armed)

    def test_a_ripple_goes_to_a_linked_object_first(self):
        self.s.set_from_screen("orbital.chain_len", 2)
        now = self.now
        self.o.bodies[0] = Body(0, 1.0, 6.0, 0.0, 0.0, now)
        self.o.bodies[2] = Body(2, 2.0, 6.0, 0.0, 0.0, now)       # nearest
        self.o.bodies[4] = Body(4, 6.0, 6.0, 0.0, 0.0, now)       # linked, further
        self.o.links[(0, 4)] = 3.5
        self.o._chain_start(self.o.bodies[0], now)
        self.assertEqual(self.o._chains[0]["slot"], 4)



if __name__ == "__main__":
    unittest.main()
