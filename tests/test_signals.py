"""Living Ecosystems Stage C1 (0.11.3a1): the signals board and the Struck relationship."""

import unittest

from biome.core.parameters import build_parameters
from biome.core.session import PlaySession, load_mapping
from biome.core.signals import BUSY_DSP, EVENT_LIFE_S, Bucket, Relationships, Signals, Struck
from biome.hal.controllers import load_profiles
from biome.hal.midi import MidiManager
from biome.instruments.mycelium import Mycelium
from biome.instruments.orbital import Orbital
from biome.instruments.resonance import Resonance
from biome.instruments.sediment import Sediment
from legacy_lcxl import set_knob_layers
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_session import FakeEngine


class Parts(unittest.TestCase):
    def test_bucket_allows_a_burst_then_the_rate(self):
        b = Bucket(2.0, 3.0)
        self.assertEqual([b.allow(0.0) for _ in range(5)], [True, True, True, False, False])
        self.assertTrue(b.allow(0.6))
        self.assertFalse(b.allow(0.6))

    def test_old_events_are_never_acted_on(self):
        t = [0.0]
        board = Signals(lambda: t[0])
        board.emit("collision", "orbital")
        t[0] = EVENT_LIFE_S + 0.1
        self.assertEqual(board.take(t[0]), [])

    def test_the_board_is_short(self):
        board = Signals(lambda: 0.0)
        for _ in range(500):
            board.emit("collision", "orbital")
        self.assertLessEqual(len(board.take(0.0)), 32)


class Live(unittest.TestCase):
    def setUp(self):
        set_knob_layers(False)
        midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        midi.poll(force=True)
        self.now = 100.0
        self.engine = FakeEngine()
        self.s = PlaySession(self.engine, midi, build_parameters(Orbital, -18.0), load_mapping("orbital"),
                             Orbital, clock=lambda: self.now, choices=[Orbital, Resonance, Mycelium])
        self.s.select("resonance", keep=True)
        self.res = self.s.player("resonance")
        self.struck = []
        self.res.strike = lambda *a, **k: self.struck.append((a, k)) or True
        self.assertIsNotNone(self.res)

    def tick(self, seconds=0.1):
        end = self.now + seconds
        while self.now < end:
            self.now += 0.05
            self.s.tick()

    def collide(self, n=1, x=2.2, y=5.1, power=1.5):
        for _ in range(n):
            self.s.signals.emit("collision", "orbital", x=x, y=y, power=power)

    def test_a_real_strike_is_made(self):
        del self.res.strike                           # the real thing
        self.s.params["connect.struck"].set(1.0)
        before = self.res.coupled_played
        self.collide()
        self.tick()
        self.assertEqual(self.res.coupled_played, before + 1)
        self.assertEqual(self.res.strikes_played, 0)  # not counted as a hand's strike

    def test_off_by_default(self):
        self.collide()
        self.tick()
        self.assertEqual(self.struck, [])

    def test_a_collision_strikes_the_object_under_it(self):
        from biome.instruments.resonance import object_of_pad, place_of_pad
        self.s.params["connect.struck"].set(0.8)
        self.collide()
        self.tick()
        self.assertEqual(len(self.struck), 1)
        (obj, place, velocity), kw = self.struck[0]
        self.assertEqual(obj, object_of_pad(2, 5))
        self.assertEqual(place, place_of_pad(2, 5))
        self.assertLessEqual(velocity, Struck.CAP * 0.8 + 1e-9)
        self.assertGreater(velocity, 0.1)
        self.assertEqual(kw["hops"], 1)             # a caused strike: not recorded, not selected, not a hand's

    def test_rate_is_limited(self):
        self.s.params["connect.struck"].set(1.0)
        self.collide(40)
        self.tick(0.2)
        self.assertLessEqual(len(self.struck), 3)

    def test_master_off_and_busy_and_mute_each_stop_it(self):
        self.s.params["connect.struck"].set(1.0)
        self.s.params["connect.master"].set(0)
        self.collide(); self.tick()
        self.assertEqual(self.struck, [])
        self.s.params["connect.master"].set(1)
        self.engine.dsp_avg = BUSY_DSP + 1
        self.collide(); self.tick()
        self.assertEqual(self.struck, [])
        self.engine.dsp_avg = 10.0
        self.s.mix_of("resonance")["mute"] = True
        self.collide(); self.tick()
        self.assertEqual(self.struck, [])
        self.s.mix_of("resonance")["mute"] = False
        self.collide(); self.tick()
        self.assertEqual(len(self.struck), 1)

    def test_a_passing_note_strikes_softer_than_a_collision(self):
        self.s.params["connect.struck"].set(1.0)
        self.collide()
        self.tick(0.3)
        hard = self.struck[-1][0][2]
        self.s.signals.emit("note", "orbital", x=2.2, y=5.1, power=0.7)
        self.tick(0.3)
        self.assertLess(self.struck[-1][0][2], hard)
        self.assertGreater(self.struck[-1][0][2], 0.1)

    def test_strength_is_clearly_audible(self):
        from biome.instruments.resonance import Resonance as R
        quiet, full = [], []
        for strength, out in ((0.25, quiet), (1.0, full)):
            self.struck.clear()
            self.s.params["connect.struck"].set(strength)
            self.now += 5
            self.collide()
            self.tick(0.2)
            out.append(self.struck[0][0][2])
        self.assertGreater(full[0], 2 * quiet[0])
        self.assertGreater(full[0], 0.5)

    def test_the_status_says_why_nothing_happens(self):
        rel = self.s.relationships
        self.assertIn("off", rel.status_text())
        self.s.params["connect.struck"].set(0.5)
        self.assertIn("is on", rel.status_text())
        self.s.stop_player(Orbital)
        self.tick(20)
        self.assertIn("ORBITAL is not playing", rel.status_text())
        self.s.params["connect.master"].set(0)
        self.assertIn("Off", rel.status_text())

    def test_a_scene_keeps_the_strengths_and_an_old_one_switches_them_off(self):
        from biome.core.scenes import Scene, capture
        self.s.params["connect.struck"].set(0.6)
        scene = capture(self.s, "Playful")
        self.assertEqual(scene.connect["struck"], 0.6)
        self.assertEqual(Scene.from_json(scene.to_json()).connect, scene.connect)
        data = scene.to_json()
        del data["connect"]
        self.assertIsNone(Scene.from_json(data).connect)         # an older scene leaves Connections as they are

    def test_orbital_tells_the_board_when_two_objects_collide(self):
        from biome.instruments.orbital import Body
        orb = self.s.player("orbital")
        orb.bodies.clear()
        orb.bodies[0] = Body(0, 2.0, 5.0, 1.0, 0.0, self.now)
        orb.bodies[1] = Body(1, 2.3, 5.0, -1.0, 0.0, self.now)
        self.s.signals.events.clear()
        orb._collisions()
        got = [e for e in self.s.signals.events if e.kind == "collision"]
        self.assertEqual(len(got), 1)
        self.assertAlmostEqual(got[0].data["x"], 2.15, places=1)
        self.assertGreater(got[0].data["power"], 1.0)


class ShelterTests(Live):
    """0.11.4a1: MYCELIUM's liveliness leans ORBITAL's own climate, both ways."""

    def setUp(self):
        super().setUp()
        self.s.select("mycelium", keep=True)           # ORBITAL, RESONANCE and MYCELIUM; the shelter needs MYCELIUM and ORBITAL
        self.tick(15)
        self.s.signals.set_level = lambda *a: None     # MYCELIUM's own reports are ignored in these tests

    def alive(self, level):
        # the real MYCELIUM (empty field) would keep saying 0: write the board directly
        self.s.signals.levels[("mycelium", "vitality")] = (level, self.now)

    def run_for(self, seconds, level=None):
        end = self.now + seconds
        while self.now < end:
            self.now += 0.05
            if level is not None:
                self.alive(level)
            self.s.tick()

    def lean(self, pid="orbital.activity"):
        orbital = self.s.player("orbital")
        return orbital.host.params.lean.get(pid, 0.0)

    def test_off_by_default_and_nothing_leans(self):
        self.run_for(60, 1.0)
        self.assertEqual(self.lean(), 0.0)

    def test_a_lively_colony_lifts_the_orbits_and_the_other_sign_calms_them(self):
        self.s.params["connect.shelter"].set(1.0)
        self.run_for(90, 1.0)
        up = self.lean()
        self.assertGreater(up, 0.05)
        self.s.params["connect.shelter"].set(-1.0)
        self.run_for(120, 1.0)
        self.assertLess(self.lean(), -0.03)
        self.assertLess(self.lean(), up)

    def test_a_quiet_colony_changes_nothing(self):
        self.s.params["connect.shelter"].set(1.0)
        self.run_for(90, 0.0)
        self.assertEqual(self.lean(), 0.0)

    def test_master_off_lets_it_go_within_seconds(self):
        self.s.params["connect.shelter"].set(1.0)
        self.run_for(90, 1.0)
        self.assertGreater(self.lean(), 0.05)
        self.s.params["connect.master"].set(0)
        self.run_for(30, 1.0)
        self.assertLess(abs(self.lean()), 0.02)

    def test_status_and_scene(self):
        from biome.core.scenes import Scene, capture
        rel = self.s.relationships
        self.s.params["connect.shelter"].set(-0.5)
        self.run_for(30, 0.8)
        self.assertIn("Shelter is on (lively colony calms the orbits)", rel.status_text())
        scene = capture(self.s, "Competing")
        self.assertEqual(Scene.from_json(scene.to_json()).connect["shelter"], -0.5)

    def test_the_real_colony_reports_its_liveliness(self):
        del self.s.signals.set_level                    # back to the real board
        m = self.s.player("mycelium")
        self.run_for(1.0)
        self.assertEqual(self.s.signals.level("mycelium", "vitality", self.now), 0.0)
        for i in range(8):
            m.eco.plant((i, 1), 0, 0.9, 200.0)
        self.run_for(1.0)
        self.assertGreater(self.s.signals.level("mycelium", "vitality", self.now), 0.9)

    def test_it_is_bounded(self):
        self.s.params["connect.shelter"].set(1.0)
        self.run_for(200, 1.0)
        for pid, v in self.s.player("orbital").host.params.lean.items():
            self.assertLessEqual(abs(v), 0.35 * float(self.s.params["climate.reach"].value) + 1e-9, pid)   # the cap scales with Climate reach (0.12.0a3)



class RememberingTests(Live):
    """0.11.5a1: a strong strike on RESONANCE briefly opens SEDIMENT's memory."""

    class Rec:
        def __init__(self):
            self.sent = []

        def memory_set(self, node, params):
            if "rec" in params:
                self.sent.append(params["rec"])

    def setUp(self):
        super().setUp()
        self.s.choices = [Orbital, Resonance, Sediment]
        self.s.select("sediment", keep=True)
        self.sed = self.s.player("sediment")
        self.rec = self.Rec()
        self.sed.node = 7
        self.engine.memory_set = self.rec.memory_set
        self.rem = self.s.relationships.remembering
        self.rem.listening = lambda s: True
        self.res.strike = type(self.res).strike.__get__(self.res)     # the real one: it tells the board
        self.sent_before = len(self.rec.sent)

    def hit(self, v=0.9):
        self.s.signals.emit("strike", "resonance", velocity=v)
        self.tick(0.1)

    def level(self):
        return self.rec.sent[-1] if self.rec.sent else None

    def test_off_by_default_leaves_the_memory_alone(self):
        self.hit()
        self.tick(2)
        self.assertEqual(len(self.rec.sent), self.sent_before)

    def test_resting_then_a_strong_strike_opens_it_then_it_closes(self):
        self.s.params["connect.remember"].set(1.0)
        self.tick(0.5)
        self.assertAlmostEqual(self.level(), 0.15, places=2)
        self.hit(0.9)
        self.assertAlmostEqual(self.level(), 1.0, places=2)
        self.tick(3.5)
        self.assertAlmostEqual(self.level(), 0.15, places=2)
        self.assertEqual(self.rem.opened, 1)

    def test_a_soft_strike_does_not_open_it(self):
        self.s.params["connect.remember"].set(1.0)
        self.hit(0.2)
        self.assertEqual(self.rem.opened, 0)

    def test_it_opens_at_most_once_in_eight_seconds(self):
        self.s.params["connect.remember"].set(1.0)
        self.hit()
        self.tick(4)
        self.hit()
        self.assertEqual(self.rem.opened, 1)
        self.tick(5)
        self.hit()
        self.assertEqual(self.rem.opened, 2)

    def test_caused_strikes_never_open_it(self):
        self.s.params["connect.remember"].set(1.0)
        self.s.signals.emit("strike", "resonance", hops=1, velocity=0.9)
        self.tick(0.1)
        self.assertEqual(self.rem.opened, 0)

    def test_switching_off_puts_the_player_setting_back(self):
        self.s.params["connect.remember"].set(1.0)
        self.tick(0.5)
        self.s.params["connect.remember"].set(0.0)
        self.tick(0.5)
        self.assertAlmostEqual(self.level(), float(self.sed.params.value("sediment.memory_in")), places=3)
        n = len(self.rec.sent)
        self.tick(2)
        self.assertEqual(len(self.rec.sent), n)            # and then it leaves the memory alone

    def test_master_off_and_not_listening_put_it_back(self):
        self.s.params["connect.remember"].set(1.0)
        self.tick(0.5)
        self.s.params["connect.master"].set(0)
        self.tick(0.5)
        self.assertAlmostEqual(self.level(), 1.0, places=2)
        self.s.params["connect.master"].set(1)
        self.tick(0.5)
        self.assertAlmostEqual(self.level(), 0.15, places=2)
        self.rem.listening = lambda s: False
        self.tick(0.5)
        self.assertAlmostEqual(self.level(), 1.0, places=2)

    def test_it_follows_the_players_memory_in_setting(self):
        self.s.params["connect.remember"].set(0.5)
        self.sed.params["sediment.memory_in"].set(0.6)
        self.tick(0.5)
        self.assertAlmostEqual(self.level(), 0.6 * (1 - 0.85 * 0.5), places=2)

    def test_resonance_tells_the_board_about_hand_strikes_only(self):
        seen = []
        self.s.signals.emit = lambda kind, source, hops=0, **d: seen.append((kind, hops, d.get("velocity")))
        self.res.strike(3, 0.5, 0.8)
        self.res.strike(3, 0.5, 0.8, hops=1)
        self.res.strike(4, 0.5, 0.8, replay=True)
        self.assertEqual(seen, [("strike", 0, 0.8)])

    def test_the_status_counts_strikes_and_says_what_it_hears(self):
        rel = self.s.relationships
        self.s.params["connect.remember"].set(0.5)
        self.hit(0.3)
        self.hit(0.9)
        text = rel.status_text()
        self.assertIn("2 strikes heard, 1 opened", text)
        self.assertIn("1 too soft", text)
        self.assertIn("gate OPEN now", text)
        self.assertIn("Last strike 0.90", text)
        # SEDIMENT hearing a different instrument is named
        self.rem.listening = lambda s: False
        self.rem.hearing = lambda s: "orbital"
        self.assertIn("hearing ORBITAL", rel.status_text())

    def test_hearing_finds_the_instrument_on_the_bus(self):
        self.engine.lane_buses = {0: 10, 1: 12, 2: 14}
        del self.rem.listening
        self.sed._other_bus = lambda: 12
        self.sed.params["sediment.source"].set(1)
        found = self.rem.hearing(self.s)
        self.assertEqual(found, next((type(i).id for i in self.s.players() if i is not self.sed
                                      and self.engine.lane_buses.get(i.host.lane) == 12), None))
        self.assertEqual(self.rem.listening(self.s), found == "resonance")

    def fragments(self):
        played = []
        self.sed.play_fragment = lambda strength, velocity, rng: played.append((strength, velocity)) or True
        return played

    def test_replay_brings_back_a_fragment_even_when_sediment_is_not_listening(self):
        played = self.fragments()
        self.rem.listening = lambda s: False
        self.s.params["connect.replay"].set(0.5)
        self.hit(0.9)
        self.tick(0.5)
        self.assertEqual(len(played), 1)
        self.assertEqual(self.rem.opened, 0)                  # no gate: it is not listening, and Strength is 0
        self.assertEqual(self.rem.fragments, 1)
        self.assertIn("1 fragment replayed", self.s.relationships.status_text())

    def test_full_replay_brings_two_fragments_and_is_still_rate_limited(self):
        played = self.fragments()
        self.s.params["connect.replay"].set(1.0)
        self.hit(0.9)
        self.tick(3)
        self.assertEqual(len(played), 2)
        self.hit(0.9)
        self.tick(3)
        self.assertEqual(len(played), 2)                      # within 8 s: nothing more
        self.tick(6)
        self.hit(0.9)
        self.tick(3)
        self.assertEqual(len(played), 4)

    def test_replay_stops_with_connections_off_and_for_soft_strikes(self):
        played = self.fragments()
        self.s.params["connect.replay"].set(1.0)
        self.hit(0.1)
        self.tick(3)
        self.assertEqual(played, [])
        self.s.params["connect.master"].set(0)
        self.hit(0.9)
        self.tick(3)
        self.assertEqual(played, [])

    def test_replay_and_the_gate_work_together(self):
        played = self.fragments()
        self.s.params["connect.remember"].set(1.0)
        self.s.params["connect.replay"].set(0.5)
        self.hit(0.9)
        self.tick(0.5)
        self.assertEqual((self.rem.opened, len(played)), (1, 1))

    def test_a_fragment_is_a_short_quiet_voice_that_is_no_layer(self):
        import random
        calls, released = [], []

        class Eng:
            def synth_on(_, name, args):
                calls.append((name, args))
                return 50 + len(calls)

            def synth_release(_, node, rel):
                released.append(node)

        sed = self.sed
        sed.host.engine if False else None
        sed._frame = (1000, self.now)
        sed._sr = lambda: 48000.0
        sed._memory_frames = lambda: 48000 * 120
        sed._now_frame = lambda: 48000 * 60.0
        sed.reports.extend([(0.1, 0.1)] * 480)                # two minutes kept
        type(sed).engine = property(lambda _: Eng())
        try:
            sed.clock = lambda: self.now
            before = dict(sed.layers)
            self.assertTrue(sed.play_fragment(1.0, 0.8, random.Random(3)))
            name, args = calls[0]
            self.assertEqual(name, "biome_sed_layer")
            self.assertTrue(0.5 <= args["span"] * 48000 * 120 / 48000 <= 2.0)
            self.assertLess(args["amp"], 0.06)
            self.assertEqual(dict(sed.layers), before)
            self.assertTrue(sed.play_fragment(1.0, 0.8, random.Random(4)))
            self.assertFalse(sed.play_fragment(1.0, 0.8, random.Random(5)))   # at most two at once
            self.now += 5
            sed._end_fragments(self.now)
            self.assertEqual(len(released), 2)
        finally:
            del type(sed).engine

    def test_nothing_is_replayed_before_enough_is_kept(self):
        import random
        sed = self.sed
        sed._frame = (1000, self.now)
        sed.reports.extend([(0.1, 0.1)] * 8)                  # two seconds only
        self.assertFalse(sed.play_fragment(1.0, 0.8, random.Random(1)))

    def test_status_and_scene(self):
        from biome.core.scenes import Scene, capture
        rel = self.s.relationships
        self.assertIn("Remembering is off", rel.status_text())
        self.s.params["connect.remember"].set(0.7)
        self.assertIn("Remembering is on", rel.status_text())
        self.rem.listening = lambda s: False
        self.assertIn("SEDIMENT is not listening to RESONANCE", rel.status_text())
        del self.rem.listening
        self.assertIn("SEDIMENT is not listening to RESONANCE", rel.status_text())     # the real check: no buses in the fake engine
        scene = capture(self.s, "Echoes")
        self.assertEqual(Scene.from_json(scene.to_json()).connect["remember"], 0.7)



for _name in [n for n in vars(Live) if n.startswith("test_")]:      # only the setup is shared, not Struck's own tests
    setattr(RememberingTests, _name, None)


if __name__ == "__main__":
    unittest.main()
