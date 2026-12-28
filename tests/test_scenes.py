"""Scenes (milestone GIG-B): the store, the role planner, capture and recall."""

import json
import tempfile
import unittest
from pathlib import Path

from biome.core.parameters import SHARED_PARAMETER_IDS, build_parameters
from biome.core.session import PlaySession
from legacy_lcxl import legacy_mapping as load_mapping
from biome.hal.controllers import load_profiles
from biome.hal.midi import MidiManager
from biome.instruments import INSTRUMENTS
from biome.instruments.mycelium import Mycelium
from test_bed import LaneFake
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend

from biome.core.scenes import (SLOTS, Scene, SceneError, ScenePlayer, SceneStore, capture,
                               plan_roles)

IDS = ["test_voice", "mycelium", "sediment", "orbital", "resonance"]


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.path = Path(tempfile.mkdtemp()) / "settings" / "scenes.json"

    def test_saves_and_reads_back_and_is_atomic(self):
        store = SceneStore(self.path)
        self.assertEqual(store.slots, [None] * SLOTS)
        store.put(2, Scene("Dusk", "orbital", {"a": 1.0}, {"x": "A/b.wav"}, "mycelium", {"b": 2.0}, {}, -9.0))
        again = SceneStore(self.path)
        scene = again.get(2)
        self.assertEqual((scene.name, scene.front, scene.bed, scene.bed_level), ("Dusk", "orbital", "mycelium", -9.0))
        self.assertEqual(scene.front_samples, {"x": "A/b.wav"})
        self.assertIsNone(again.get(0))
        self.assertEqual([p.name for p in self.path.parent.iterdir()], ["scenes.json"], "no temp files left")

    def test_rename_clear_and_bounds(self):
        store = SceneStore(self.path)
        store.put(0, Scene("A", "orbital"))
        store.rename(0, "  New   name ")
        self.assertEqual(store.get(0).name, "New name")
        store.clear(0)
        self.assertIsNone(store.get(0))
        with self.assertRaises(SceneError):
            store.rename(0, "x")                         # empty slot
        with self.assertRaises(SceneError):
            store.get(8)

    def test_a_damaged_or_newer_file_is_left_alone(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text("{ not json")
        store = SceneStore(self.path)
        self.assertEqual(store.slots, [None] * SLOTS)
        self.assertIn("could not be read", store.problem)
        self.path.write_text(json.dumps({"format": "biome-scenes", "version": 99, "scenes": []}))
        self.assertIn("could not be read", SceneStore(self.path).problem)

    def test_unusable_entries_are_skipped_and_values_checked(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text(json.dumps({"format": "biome-scenes", "version": 1, "scenes": [
            {"name": "ok", "front": "orbital", "front_values": {"a": 1, "b": "x", "c": True},
             "bed": "orbital"}, "junk", {"front": 5}, None]}))
        store = SceneStore(self.path)
        self.assertEqual(store.get(0).front_values, {"a": 1.0})
        self.assertIsNone(store.get(0).bed, "a scene cannot hold the same instrument twice")
        self.assertEqual(store.slots[1:4], [None, None, None])

    def test_a_failed_write_keeps_the_old_scene(self):
        store = SceneStore(self.path)
        store.put(0, Scene("A", "orbital"))
        self.path.unlink()
        self.path.mkdir()                                # a folder where the file should go
        with self.assertRaises(SceneError):
            store.put(0, Scene("B", "orbital"))
        self.assertEqual(store.get(0).name, "A")


class PlannerTests(unittest.TestCase):
    def test_every_pair_is_reachable_from_every_pair(self):
        states = [(f, b) for f in IDS for b in [None] + [i for i in IDS if i != f]]
        for start in states:
            for goal in states:
                ops = plan_roles(start, goal, IDS)
                self.assertLessEqual(len(ops), 4, (start, goal, ops))

    def test_known_plans(self):
        self.assertEqual(plan_roles(("orbital", None), ("orbital", None), IDS), [])
        self.assertEqual(plan_roles(("orbital", "mycelium"), ("mycelium", "orbital"), IDS),
                         [("select", "mycelium", True)])
        self.assertEqual(plan_roles(("orbital", "mycelium"), ("orbital", None), IDS), [("stop",)])
        self.assertEqual(plan_roles(("orbital", None), ("orbital", "mycelium"), IDS),
                         [("select", "mycelium", True), ("select", "orbital", True)])

    def test_unknown_instrument(self):
        with self.assertRaises(SceneError):
            plan_roles(("orbital", None), ("ghost", None), IDS)


class RecallTests(unittest.TestCase):
    """A real PlaySession with two lanes, fake hardware."""

    def setUp(self):
        self.now = 100.0
        midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        midi.poll(force=True)
        self.log = []
        self.s = PlaySession(LaneFake(), midi, build_parameters(Mycelium, -18.0),
                             load_mapping("mycelium"), Mycelium, log=self.log.append,
                             clock=lambda: self.now, choices=list(INSTRUMENTS.values()),
                             switch_fade_s=1.0)
        for e in midi.drain():
            self.s.handle(e)
        self.player = ScenePlayer(self.s, log=self.log.append)

    def run_until_done(self, limit=60.0):
        end = self.now + limit
        while self.player.busy and self.now < end:
            self.now += 0.1
            self.s.tick()
            self.player.tick(self.now)
        self.assertFalse(self.player.busy, "the scene finished")

    def settle(self, seconds=2.0):
        for _ in range(int(seconds / 0.1)):
            self.now += 0.1
            self.s.tick()

    def roles(self):
        return type(self.s.instrument).id, type(self.s.bed).id if self.s.bed else None

    def test_a_scene_recalls_its_climate_and_an_old_one_eases_to_neutral(self):
        """0.11.1a1: the four dials are part of a scene; a scene saved before climate sets them to centre."""
        self.s.set_from_screen("climate.energy", 0.7)
        self.s.set_from_screen("climate.rate", -0.5)
        storm = capture(self.s, "Storm")
        self.assertEqual((storm.climate["energy"], storm.climate["rate"]), (0.7, -0.5))
        self.s.set_from_screen("climate.energy", 0.0)
        self.s.set_from_screen("climate.rate", 0.0)
        self.assertTrue(self.player.start(0, storm))
        self.run_until_done()
        self.assertEqual((self.s.params["climate.energy"].value, self.s.params["climate.rate"].value), (0.7, -0.5))
        old = capture(self.s, "Old")
        old.climate = {}
        self.assertTrue(self.player.start(1, old))
        self.run_until_done()
        self.assertEqual(self.s.params["climate.energy"].value, 0.0)

    def test_a_scene_recalls_its_connections(self):
        """0.11.3a2: Strength and the On/Off switch are saved with a scene and come back; an old scene has Struck off."""
        self.s.set_from_screen("connect.struck", 0.7)
        self.s.set_from_screen("connect.master", 0)
        keep = capture(self.s, "Connected")
        self.s.set_from_screen("connect.struck", 0.0)
        self.s.set_from_screen("connect.master", 1)
        self.assertTrue(self.player.start(0, keep))
        self.run_until_done()
        self.assertEqual((self.s.params["connect.struck"].value, self.s.params["connect.master"].value), (0.7, 0))
        old = capture(self.s, "Old")
        old.connect = None
        self.s.set_from_screen("connect.struck", 0.3)
        self.assertTrue(self.player.start(1, old))
        self.run_until_done()
        self.assertEqual(self.s.params["connect.struck"].value, 0.3)       # an older scene leaves it alone

    def test_a_scene_remembers_extras_and_the_mixer(self):
        """0.10.0 (mixer): extras and the mixer come back; a scene without them stops them."""
        self.s.select("sediment", keep=True)
        self.s.select("orbital", keep=True)
        self.s.select("resonance", keep=True)
        self.settle(3)
        self.assertEqual(len(self.s.players()), 4)
        self.s.set_mix("resonance", db=-9.0)
        self.s.set_mix("mycelium", mute=True)
        scene = capture(self.s, "Four")
        self.assertEqual([x["id"] for x in scene.extras], ["sediment", "mycelium"])
        self.assertEqual(scene.mix["resonance"]["db"], -9.0)
        self.assertTrue(scene.mix["mycelium"]["mute"])
        again = Scene.from_json(json.loads(json.dumps(scene.to_json())))
        self.assertEqual([x["id"] for x in again.extras], ["sediment", "mycelium"])
        # a different rig, then back
        for iid in ("sediment", "mycelium"):
            self.s.stop_player(INSTRUMENTS[iid])
        self.s.set_mix("resonance", db=0.0)
        self.s.set_mix("mycelium", mute=False)
        self.settle(3)
        self.assertTrue(self.player.start(0, again))
        self.run_until_done()
        self.settle(2)
        self.assertEqual({type(i).id for i in self.s.players()}, {"resonance", "orbital", "sediment", "mycelium"})
        self.assertEqual(self.roles(), ("resonance", "orbital"))
        self.assertEqual(self.s.mix_of("resonance")["db"], -9.0)
        self.assertTrue(self.s.mix_of("mycelium")["mute"])
        self.assertFalse(self.s._scene_roles)
        # a scene with no extras stops the extras
        plain = Scene("Plain", "resonance", bed="orbital")
        self.assertTrue(self.player.start(1, plain))
        self.run_until_done()
        self.settle(3)
        self.assertEqual({type(i).id for i in self.s.players()}, {"resonance", "orbital"})

    def test_extras_come_back_as_saved_even_when_the_load_meter_is_high(self):
        """0.10.0a7 (Roy: five instruments often dropped to two): the load meter still counts what is fading out,
        so the guard must not skip a scene's extras; their settings come back as saved."""
        self.s.select("sediment", keep=True)
        self.s.select("orbital", keep=True)
        self.s.select("resonance", keep=True)
        self.settle(3)
        pid = next(p for p in self.s.registry_for(INSTRUMENTS["sediment"]).ids() if p.startswith("sediment."))
        reg = self.s.registry_for(INSTRUMENTS["sediment"])
        reg[pid].set(reg[pid].from_normalized(0.8))
        saved_value = reg[pid].value
        scene = capture(self.s, "Four")
        self.assertEqual({x["id"] for x in scene.extras}, {"sediment", "mycelium"})
        self.assertEqual(next(x for x in scene.extras if x["id"] == "sediment")["values"][pid], saved_value)
        plain = Scene("Plain", "resonance", bed="orbital")
        self.assertTrue(self.player.start(1, plain))
        self.run_until_done()
        self.settle(3)
        self.assertEqual(len(self.s.players()), 2)
        reg[pid].set(reg[pid].default)
        self.s.engine.dsp_avg = 58.0                      # the meter still counts the old sound
        self.assertTrue(self.player.start(0, scene))
        self.run_until_done()
        self.s.engine.dsp_avg = 0.0
        self.settle(2)
        self.assertEqual({type(i).id for i in self.s.players()}, {"resonance", "orbital", "sediment", "mycelium"})
        self.assertEqual(reg[pid].value, saved_value, "settings as saved")
        sed = next(i for i in self.s.extras if type(i).id == "sediment")
        self.assertGreater(self.s.engine.lane_amps[sed.host.lane], 0.0, "and audible")

    def test_five_instruments_come_back_with_a_long_fade_and_keep_alive_on(self):
        """0.10.0a8 (Roy: still losing the setup): the bleed holds the old pair's lanes for the whole fade, so
        the scene's extras used to give up after 6 s. Now a scene with extras that cannot bleed fades the ordinary way,
        and an extra waits for its lane."""
        for iid in ("sediment", "orbital", "resonance", "test_voice"):
            self.s.select(iid, keep=True)
        self.settle(3)
        scene = capture(self.s, "Five")
        scene.front_state = {"x": 1}                      # something alive to bring back: the bleed is tried
        plain = Scene("Plain", "mycelium", bed="resonance")
        self.assertTrue(self.player.start(1, plain))
        self.run_until_done()
        self.settle(2)
        self.assertEqual(len(self.s.players()), 2)
        self.player.keep_alive = True
        self.s.params["bed.fade"].set(20.0)
        self.assertTrue(self.player.start(0, scene))
        self.run_until_done(limit=120.0)
        self.settle(2)
        self.assertEqual({type(i).id for i in self.s.players()}, {i["id"] for i in scene.extras} | {scene.front, scene.bed})
        self.assertTrue(any("5 of 5 instruments playing" in l for l in self.log), self.log[-6:])

    def test_extras_in_both_scenes_keep_playing_and_glide_instead_of_fading_out_and_in(self):
        """0.10.0a10 (Roy: scenes should crossfade): an extra the next scene also has keeps its lane and plays on;
        only its settings move over the Swap fade, so five instruments never need seven lanes."""
        for iid in ("sediment", "orbital", "resonance", "test_voice"):
            self.s.select(iid, keep=True)
        self.settle(3)
        a = capture(self.s, "A")
        b = Scene.from_json(json.loads(json.dumps(a.to_json())))
        extra = next(x for x in self.s.extras)
        reg = self.s.registry_for(type(extra))
        pid = next(i for i in reg.ids() if i not in SHARED_PARAMETER_IDS and not reg[i].step
                   and i not in getattr(type(extra), "not_in_presets", ()) and reg[i].maximum > reg[i].minimum)
        item = next(x for x in b.extras if x["id"] == type(extra).id)
        item["values"][pid] = reg[pid].maximum if reg[pid].value < reg[pid].maximum else reg[pid].minimum
        before = list(self.s.extras)
        self.s.params["bed.fade"].set(10.0)
        self.assertTrue(self.player.start(0, b))
        lowest = 99
        for _ in range(600):
            self.now += 0.1
            self.s.tick()
            self.player.tick(self.now)
            lowest = min(lowest, len(self.s.players()))
            if not self.player.busy:
                break
        self.assertEqual(lowest, 5, "no instrument went quiet while the scene changed")
        self.assertEqual([id(x) for x in self.s.extras], [id(x) for x in before], "the same instruments played on")
        self.assertAlmostEqual(reg[pid].value, item["values"][pid], places=3)

    def test_five_instruments_overlap_with_five_others_while_the_old_ones_fade_out(self):
        """0.10.0a11 (Roy: still fades out and in): with ten lanes the old five keep sounding, frozen, while the
        scene's five start straight away on other lanes; nobody waits for the old ones to leave."""
        e = self.s.engine
        e.LANES, e.lane_buses, e.lane_amps = 10, tuple(10 + 2 * i for i in range(10)), [1.0] * 10
        for iid in ("sediment", "orbital", "resonance", "test_voice"):
            self.s.select(iid, keep=True)
        self.settle(3)
        x = capture(self.s, "X")
        x.front_state = {"x": 1}
        self.s.select("mycelium", keep=True)           # another arrangement of the same five (SEDIMENT and the test voice cannot run twice: they stay)
        self.settle(3)
        self.assertEqual(len(self.s.players()), 5)
        self.player.keep_alive = True
        self.s.params["bed.fade"].set(20.0)
        self.assertTrue(self.player.start(0, x))
        most, five_at = 0, None
        for _ in range(300):                           # 30 s
            self.now += 0.1
            self.s.tick()
            self.player.tick(self.now)
            most = max(most, len(self.s.players()) + len(self.s._blend_out))
            if five_at is None and len(self.s.players()) == 5 and self.player.pending_extras == []:
                five_at = self.now
            if not self.player.busy:
                break
        self.assertGreater(most, 5, "old and new sounded together")
        self.assertIsNotNone(five_at)
        self.assertTrue(any("Recall path" in l for l in self.log))
        self.assertTrue(any("5 of 5 instruments playing" in l for l in self.log), self.log[-8:])
        self.assertFalse(any("Not blending" in l for l in self.log), self.log[-8:])

    def test_a_big_scene_with_prism_does_not_overlap_old_and_new(self):
        """0.10.1a18 (Roy: cut-outs at five-instrument recalls, peaks 103-119%): old and new would cost about 60% of
        the mini, so the old extras leave first (no blend, no long overlap)."""
        e = self.s.engine
        e.LANES, e.lane_buses, e.lane_amps = 10, tuple(10 + 2 * i for i in range(10)), [1.0] * 10
        for iid in ("sediment", "orbital", "resonance", "prism"):
            self.s.select(iid, keep=True)
        self.settle(3)
        x = capture(self.s, "X")
        x.front_state = {"x": 1}
        self.s.select("mycelium", keep=True)
        self.settle(3)
        self.assertEqual(len(self.s.players()), 5)
        self.player.keep_alive = True
        self.s.params["bed.fade"].set(8.0)
        self.assertTrue(self.player.start(0, x))
        most = 0
        for _ in range(300):
            self.now += 0.1
            self.s.tick()
            self.player.tick(self.now)
            most = max(most, len(self.s.players()) + len(self.s._blend_out))
            if not self.player.busy:
                break
        self.assertTrue(any("A big scene" in l for l in self.log), self.log[-8:])
        self.assertLessEqual(most, 6, "the old and new sounds never all played together")
        self.assertTrue(any("5 of 5 instruments playing" in l for l in self.log), self.log[-8:])

    def _sediment_extra_comes_up(self, keep_alive):
        self.s.select("sediment", keep=True)
        self.s.select("orbital", keep=True)
        self.s.select("resonance", keep=True)             # sediment is now an extra
        self.settle(3)
        sed = next(i for i in self.s.extras if type(i).id == "sediment")
        sed.fossils[0] = "a held sample"                  # something it holds
        scene = Scene("Sediment behind", "orbital", bed="sediment")
        if keep_alive:
            scene.front_state = {"x": 1}                  # something alive: the bleed is tried
        self.player.keep_alive = keep_alive
        self.assertTrue(self.player.start(0, scene))
        self.run_until_done(limit=120.0)
        self.settle(2)
        self.assertIs(self.s.bed, sed, "the same SEDIMENT is now the background")
        self.assertEqual(sed.fossils.get(0), "a held sample")
        self.assertEqual([i for i in self.s.players() if type(i).id == "sediment"], [sed])

    def test_sediment_keeps_its_held_samples_when_a_scene_moves_it_between_roles(self):
        """0.10.0a12 (Roy: SEDIMENT lost its held samples and its ability to sample): an extra the scene wants in
        the front or background is the same instrument coming up, not stopped and started again."""
        self._sediment_extra_comes_up(False)

    def test_sediment_keeps_its_held_samples_when_the_scene_bleeds_in(self):
        self._sediment_extra_comes_up(True)

    def test_new_extras_start_one_after_another_not_together(self):
        """0.10.0a12 (Roy: DSP peaks about 60% in a scene change): the scene's new instruments are spread out."""
        e = self.s.engine
        e.LANES, e.lane_buses, e.lane_amps = 10, tuple(10 + 2 * i for i in range(10)), [1.0] * 10
        for iid in ("sediment", "orbital", "resonance", "test_voice"):
            self.s.select(iid, keep=True)
        self.settle(3)
        five = capture(self.s, "Five")
        plain = Scene("Plain", "mycelium", bed="resonance")
        self.assertTrue(self.player.start(1, plain))
        self.run_until_done()
        self.settle(2)
        self.s.params["bed.fade"].set(20.0)
        self.assertTrue(self.player.start(0, five))
        starts = []
        seen = len(self.s.extras)
        for _ in range(400):
            self.now += 0.1
            self.s.tick()
            self.player.tick(self.now)
            if len(self.s.extras) > seen:
                starts.append(self.now)
            seen = len(self.s.extras)
            if not self.player.busy:
                break
        self.assertGreaterEqual(len(starts), 2)
        self.assertGreater(starts[-1] - starts[0], 2.0, "spread over time, not in one moment")

    def test_the_start_order_is_cheapest_first_with_the_first_one_delayed(self):
        """0.10.1a28 (Roy: recalls push the DSP): the first extra waits, PRISM starts last, gaps are capped."""
        by_id = {c.id: c for c in self.s.choices}
        self.player.fade = 20.0
        self.player.pending_extras = [{"id": i} for i in ("prism", "sediment", "orbital")]
        self.player._plan_extra_starts(by_id)
        order = [x["id"] for x in self.player.pending_extras]
        self.assertEqual(order[-1], "prism")
        due = [self.player._due[i] for i in order]
        self.assertGreater(due[0], 0.5, "not in the moment the fade starts")
        self.assertTrue(all(b > a for a, b in zip(due, due[1:])))
        self.assertTrue(all(b - a <= 3.0 + 1e-9 for a, b in zip([0.0] + due, due)))
        self.assertLessEqual(due[-1], 0.9 * 20.0)
        self.assertTrue(any("Start order:" in m for m in self.log))

    def test_mycelium_as_an_extra_comes_back_with_its_organisms(self):
        """0.10.0a9 (Roy: it is MYCELIUM that keeps being lost): an extra MYCELIUM with no organisms is silent,
        so a scene keeps and restores an extra's living state when "keep what's alive" is on."""
        self.s.select("sediment", keep=True)
        self.s.select("orbital", keep=True)               # mycelium is now an extra
        self.settle(3)
        myc = next(i for i in self.s.extras if type(i).id == "mycelium")
        myc.eco.plant((2, 2), 0, 0.8, 600.0)
        myc.eco.plant((5, 5), 1, 0.6, 600.0)
        scene = capture(self.s, "With a field")
        saved = next(x for x in scene.extras if x["id"] == "mycelium")
        self.assertEqual(len(saved["state"]["organisms"]), 2)
        again = Scene.from_json(json.loads(json.dumps(scene.to_json())))
        plain = Scene("Plain", "orbital", bed="sediment")
        self.player.keep_alive = True
        self.assertTrue(self.player.start(1, plain))
        self.run_until_done()
        self.settle(2)
        self.assertEqual(len(self.s.players()), 2)
        self.assertTrue(self.player.start(0, again))
        self.run_until_done(limit=120.0)
        self.settle(2)
        back = next(i for i in self.s.extras if type(i).id == "mycelium")
        self.assertEqual(len(back.eco.organisms), 2, "the field is back")
        self.assertTrue(any("3 of 3 instruments playing" in l for l in self.log))

    def test_a_scene_too_big_for_the_computer_is_refused_before_anything_stops(self):
        self.s.select("sediment", keep=True)
        self.s.select("orbital", keep=True)
        self.settle(3)
        before = {type(i).id for i in self.s.players()}
        huge = Scene("Huge", "prism", bed="resonance", extras=[{"id": i, "values": {}, "samples": {}, "db": 0.0}
                                                              for i in ("sediment", "orbital", "mycelium")])
        INSTRUMENTS["prism"].dsp_cost, old = 50.0, INSTRUMENTS["prism"].dsp_cost
        try:
            self.assertFalse(self.player.start(2, huge))
        finally:
            INSTRUMENTS["prism"].dsp_cost = old
        self.assertEqual({type(i).id for i in self.s.players()}, before)
        self.assertTrue(any("was not recalled" in l for l in self.log))

    def test_capture_then_recall_restores_pair_values_and_level(self):
        self.s.set_from_screen("mycelium.density", 0.2) if "mycelium.density" in self.s.params else None
        self.s.select("orbital", keep=True)
        self.settle(3)
        self.assertEqual(self.roles(), ("orbital", "mycelium"))
        front_pid = next(p for p in self.s.instrument_values() if p.startswith("orbital."))
        low = self.s.params[front_pid]
        self.s.set_from_screen(front_pid, low.from_normalized(0.25))
        self.s.set_from_screen("bed.level", -20.0)
        scene = capture(self.s, "Test")
        self.assertEqual((scene.front, scene.bed, scene.bed_level), ("orbital", "mycelium", -20.0))
        self.assertIn(front_pid, scene.front_values)
        self.assertTrue(scene.bed_values and all(k.startswith("mycelium.") or "." in k
                                                 for k in scene.bed_values))
        # change everything, then recall
        self.s.set_from_screen(front_pid, low.from_normalized(0.9))
        self.s.set_from_screen("bed.level", -3.0)
        self.s.select("mycelium", keep=True)          # swap: front is mycelium now
        self.settle(3)
        self.assertEqual(self.roles(), ("mycelium", "orbital"))
        self.assertTrue(self.player.start(0, scene))
        self.run_until_done()
        self.settle(1)
        self.assertEqual(self.roles(), ("orbital", "mycelium"))
        self.assertAlmostEqual(self.s.params.value(front_pid), scene.front_values[front_pid], places=3)
        self.assertAlmostEqual(self.s.params.value("bed.level"), -20.0, places=3)
        bed_reg = self.s.registry_for(type(self.s.bed))
        for pid, value in scene.bed_values.items():
            self.assertAlmostEqual(bed_reg.value(pid), value, places=3, msg=pid)

    def test_a_scene_brings_back_prism_with_its_bands_and_leaves_the_sources(self):
        self.s.select("prism", keep=True)
        self.settle(3)
        self.assertEqual(self.roles(), ("prism", "mycelium"))
        prism = self.s.instrument
        self.s.set_from_screen("prism.op_3", 2)
        self.s.set_from_screen("prism.it_3", 0.8)
        self.s.set_from_screen("prism.lens", 1)
        self.s.set_from_screen("prism.replace", 1)
        self.s.set_from_screen("prism.keep", 0)
        prism.muted = {5}
        scene = capture(self.s, "Prism")
        self.s.set_from_screen("prism.op_3", 0)
        self.s.set_from_screen("prism.lens", 0)
        self.s.set_from_screen("prism.replace", 0)
        self.s.set_from_screen("prism.keep", 1)
        prism.muted = set()
        self.assertTrue(self.player.start(3, scene))
        self.run_until_done()
        self.settle(1)
        prism = self.s.instrument
        self.assertEqual(self.roles(), ("prism", "mycelium"))
        v = self.s.params.value
        self.assertEqual(v("prism.op_3"), 2)
        self.assertEqual((v("prism.lens"), v("prism.replace"), v("prism.keep")), (0, 0, 1),
                         "the sources are routing, like SEDIMENT's: scenes and presets leave them as they are")
        self.assertAlmostEqual(v("prism.it_3"), 0.8, places=2)

    def test_a_scene_without_a_background_stops_it(self):
        self.s.select("orbital", keep=True)
        self.settle(3)
        scene = Scene("Solo", "orbital", dict(self.s.instrument_values()))
        self.assertTrue(self.player.start(1, scene))
        self.run_until_done()
        self.settle(2)
        self.assertEqual(self.roles(), ("orbital", None))

    def test_a_scene_can_bring_in_a_new_pair(self):
        scene = Scene("Pair", "sediment", {}, {}, "orbital", {}, {}, -12.0)
        self.assertTrue(self.player.start(2, scene))
        self.run_until_done()
        self.settle(2)
        self.assertEqual(self.roles(), ("sediment", "orbital"))
        self.assertAlmostEqual(self.s.params.value("bed.level"), -12.0, places=3)

    def test_capture_refuses_in_the_middle_of_a_switch(self):
        self.s.select("orbital")                     # a plain switch: fading
        self.assertTrue(self.s.switching)
        with self.assertRaises(SceneError):
            capture(self.s, "x")

    def test_clear_held_and_a_scene_button_clears_that_scene(self):
        """0.10.1a22 (Roy): Clear + a scene button; an instrument's Clear (ORBITAL, PRISM) waits for the release."""
        from biome.hal.events import ControlEvent
        LPP = "Launchpad Pro MK3"
        cleared, taps, pressed = [], [], []
        self.s.scene_tap = lambda i, shift: taps.append(i)
        self.s.scene_clear_tap = lambda i: cleared.append(i)
        self.s.instrument.handle_button = lambda a, p: pressed.append((a, p))
        self.s.instrument.clear_on_release = True
        self.s.handle(ControlEvent(LPP, "press", "left_3", 127))            # Clear
        self.s.handle(ControlEvent(LPP, "press", "right_2", 127))           # scene 2
        self.s.handle(ControlEvent(LPP, "release", "left_3", 0))
        self.assertEqual((cleared, taps, pressed), ([1], [], []), "the instrument did not clear")
        self.s.handle(ControlEvent(LPP, "press", "left_3", 127))            # a plain Clear tap still clears
        self.s.handle(ControlEvent(LPP, "release", "left_3", 0))
        self.assertEqual(pressed, [("clear", True), ("clear", False)])
        self.s.handle(ControlEvent(LPP, "press", "right_1", 127))           # no Clear held: a recall
        self.assertEqual(taps, [0])

    def test_launchpad_scene_buttons_tap_and_shift_tap(self):
        from biome.hal.events import ControlEvent
        taps = []
        self.s.scene_tap = lambda i, shift: taps.append((i, shift))
        self.s.scene_led = lambda i: (2 if i == 0 else 1 if i == 1 else 0)
        LPP = "Launchpad Pro MK3"
        self.s.handle(ControlEvent(LPP, "press", "right_1", 127))
        self.s.handle(ControlEvent(LPP, "release", "right_1", 0))
        self.s.handle(ControlEvent(LPP, "press", "corner_top_left", 127))     # Shift
        self.s.handle(ControlEvent(LPP, "press", "right_6", 127))
        self.s.handle(ControlEvent(LPP, "release", "corner_top_left", 0))
        self.assertEqual(taps, [(0, False), (5, True)])
        leds = self.s.desired_leds(LPP)
        driver = self.s.midi.driver(LPP)
        white = leds[driver.led_index("right_1", None, None)]
        saved = leds[driver.led_index("right_2", None, None)]
        empty = leds[driver.led_index("right_3", None, None)]
        self.assertEqual(white, (127, 127, 127))
        self.assertGreater(sum(saved), sum(empty))

    def _press(self, x, y):
        from biome.hal.events import ControlEvent
        self.s.handle(ControlEvent("Launchpad Pro MK3", "press", "pad", 100, x, y))
        self.s.handle(ControlEvent("Launchpad Pro MK3", "release", "pad", 0, x, y))

    def test_living_state_comes_back_only_when_kept(self):
        """GIG-C: ORBITAL's objects and MYCELIUM's organisms, per scene, off by default."""
        eco = self.s.instrument.eco
        eco.plant((2, 2), 0, 0.8, 600.0)
        eco.plant((5, 5), 1, 0.6, 600.0)
        self.s.select("orbital", keep=True)
        self.settle(3)
        self.assertEqual(self.roles(), ("orbital", "mycelium"))
        for pad in ((1, 1), (6, 2), (2, 6)):
            self._press(*pad)
        self.settle(1)
        orb = self.s.instrument
        self.assertEqual(len(orb.bodies), 3)
        scene = capture(self.s, "Alive")
        self.assertFalse(self.player.keep_alive, "off by default")
        self.assertEqual(len(scene.front_state["bodies"]), 3)
        self.assertEqual(len(scene.bed_state["organisms"]), 2)
        json.dumps(scene.to_json())                               # plain JSON values
        # a different rig: no objects, no organisms
        orb.release_all()
        self.s.bed.eco.clear(residue=False)
        self.settle(2)
        # off: only the settings return, nothing alive comes back
        self.assertTrue(self.player.start(0, scene))
        self.run_until_done()
        self.settle(1)
        self.assertEqual((len(self.s.instrument.bodies), len(self.s.bed.eco.organisms)), (0, 0))
        # on: both come back
        self.player.keep_alive = True
        self.assertTrue(self.player.start(0, scene))
        self.run_until_done()
        self.settle(1)
        self.assertEqual(len(self.s.instrument.bodies), 3)
        self.assertEqual(len(self.s.bed.eco.organisms), 2)
        self.assertEqual(sorted(self.s.instrument.bodies),
                         sorted(b["slot"] for b in scene.front_state["bodies"]))
        # and the very state comes back exactly when restored on its own
        self.s.instrument.restore_state(scene.front_state)
        got = sorted((b.slot, round(b.x, 3), round(b.y, 3)) for b in self.s.instrument.bodies.values())
        want = sorted((b["slot"], round(b["x"], 3), round(b["y"], 3)) for b in scene.front_state["bodies"])
        self.assertEqual(got, want)

    def test_returning_things_meet_the_settings_they_were_saved_with(self):
        """0.7.0a4: with the old settings gliding, a short 'sun absorbs after' and heavy
        friction ate the returning objects; the settings now come first, at once."""
        self.s.select("orbital")
        self.settle(3)
        for pad in ((1, 1), (6, 2), (2, 6)):
            self._press(*pad)
        self.settle(1)
        scene = capture(self.s, "Safe")
        self.player.keep_alive = True
        self.s.instrument.release_all()
        self.s.set_from_screen("orbital.absorb", 1.0)           # hostile settings now
        self.s.set_from_screen("orbital.friction", 1.0)
        self.s.set_from_screen("orbital.gravity", 3.0)
        self.settle(1)
        self.assertTrue(self.player.start(0, scene))
        self.run_until_done()
        self.assertAlmostEqual(self.s.params.value("orbital.friction"),
                               scene.front_values["orbital.friction"], places=3)   # at once
        self.settle(3)
        self.assertEqual(len(self.s.instrument.bodies), 3, self.log[-3:])
        self.assertTrue(any("brought back" in m for m in self.log))

    def test_saving_again_keeps_the_switch_and_old_scenes_say_why_nothing_returns(self):
        from biome.core.control import ControlThread
        old = Scene("Old", "orbital", {}, {}, None, {}, {}, -6.0, keep_alive=True)    # no state
        self.player.keep_alive = True
        self.assertTrue(self.player.start(0, old))
        self.run_until_done()
        self.assertTrue(any("save it again" in m for m in self.log), self.log[-3:])

    def test_living_things_fade_down_and_up_instead_of_jumping(self):
        """0.7.0a5 (Roy): the instrument that stays in its role fades down over half the
        fade, the things are swapped while it is quiet, and it fades back over the rest."""
        self.s.select("orbital")
        self.settle(3)
        for pad in ((1, 1), (6, 2)):
            self._press(*pad)
        self.settle(1)
        scene = capture(self.s, "Fade")
        self.s.instrument.release_all()
        self.settle(1)
        e, lane = self.s.engine, self.s.instrument.host.lane
        self.player.keep_alive, self.player.allow_blend = True, False
        self.assertTrue(self.player.start(0, scene))
        fade = self.player.fade
        for _ in range(3):
            self.now += 0.1
            self.s.tick()
            self.player.tick(self.now)
        self.assertEqual(e.lane_amps[lane], 0.0, "held silent first")
        self.assertAlmostEqual(e.lane_lags[lane], fade / 2)
        self.assertEqual(len(self.s.instrument.bodies), 0, "nothing swapped while it is loud")
        self.run_until_done()
        self.assertEqual(e.lane_amps[lane], 1.0, "and back up")
        self.assertAlmostEqual(e.lane_lags[lane], fade / 2)
        self.assertEqual(len(self.s.instrument.bodies), 2)
        # without the switch there is no dip
        self.player.keep_alive = False
        e.lane_amps[lane] = 1.0
        self.assertTrue(self.player.start(0, scene))
        self.now += 0.1
        self.s.tick()
        self.player.tick(self.now)
        self.assertEqual(e.lane_amps[lane], 1.0)

    def test_scene_bleeds_in_while_the_old_sound_keeps_playing(self):
        """0.7.0a6 (Roy: "bleeding between the two"): the old instruments keep sounding
        (their lanes fade out) while new ones fade in; nothing goes quiet first."""
        self.s.select("orbital", keep=True)
        self.settle(3)
        for pad in ((1, 1), (6, 2), (2, 6)):
            self._press(*pad)
        self.s.bed.eco.plant((2, 2), 0, 0.8, 600.0)
        self.settle(1)
        scene = capture(self.s, "Bleed")
        old_front, old_bed = self.s.instrument, self.s.bed
        old_front.release_all()
        self.settle(1)
        e = self.s.engine
        self.player.keep_alive = True
        self.assertTrue(self.player.start(0, scene))
        for _ in range(5):
            self.now += 0.1
            self.s.tick()
            self.player.tick(self.now)
        fade = self.player.fade
        self.assertTrue(self.player.blended, self.log[-3:])
        new_front, new_bed = self.s.instrument, self.s.bed
        self.assertIsNot(new_front, old_front)
        self.assertIsNot(new_bed, old_bed)
        lanes = {old_front.host.lane, old_bed.host.lane, new_front.host.lane, new_bed.host.lane}
        self.assertEqual(len(lanes), 4, "four different lanes")
        self.assertEqual(e.lane_amps[old_front.host.lane], 0.0)       # fading out...
        self.assertEqual(e.lane_lags[old_front.host.lane], fade)
        self.assertAlmostEqual(e.lane_amps[new_front.host.lane],
                               10 ** (float(getattr(new_front, "level_trim_db", 0.0)) / 20))   # ...while these fade in
        self.assertEqual(e.lane_lags[new_front.host.lane], fade)
        self.assertEqual(e.lane_lags[new_bed.host.lane], fade)
        self.assertEqual(len(self.s._blend_out), 2, "the old ones still sound")
        self.assertEqual(len(new_front.bodies), 3)
        self.assertEqual(len(new_bed.eco.organisms), 1)
        # the old ones are frozen at their own settings, not the scene's
        self.assertIsNot(old_front.params, new_front.params)
        self.run_until_done()
        self.settle(fade + 1)
        self.assertEqual(self.s._blend_out, [], "and are released when the fade is over")
        self.assertEqual(self.roles(), ("orbital", "mycelium"))

    def test_blending_between_two_different_rigs_and_back(self):
        self.s.select("mycelium")
        self.settle(3)
        self.s.instrument.eco.plant((2, 2), 0, 0.8, 600.0)
        a = capture(self.s, "M")
        self.s.select("orbital", keep=True)
        self.settle(3)
        for pad in ((1, 1), (6, 2)):
            self._press(*pad)
        self.settle(1)
        b = capture(self.s, "O+M")
        self.player.keep_alive = True
        for scene, want in ((a, ("mycelium", None)), (b, ("orbital", "mycelium")),
                            (a, ("mycelium", None)), (b, ("orbital", "mycelium"))):
            self.assertTrue(self.player.start(0, scene))
            self.run_until_done(limit=120)
            self.settle(self.player.fade + 1)
            self.assertEqual(self.roles(), want, self.log[-4:])
            self.assertEqual(self.s._blend_out, [])
        self.assertEqual(len(self.s.instrument.bodies), 2)

    def test_prism_and_resonance_scenes_blend_too(self):
        """0.9.0a9 (Roy: the scenes faded out and in, they should bleed): PRISM and RESONANCE can run twice."""
        self.s.select("resonance")
        self.settle(3)
        self.s.select("prism", keep=True)
        self.settle(3)
        self.assertEqual(self.roles(), ("prism", "resonance"))
        scene = capture(self.s, "Bleed")
        self.player.keep_alive = True
        self.assertTrue(self.player.start(0, scene))
        for _ in range(5):
            self.now += 0.1
            self.s.tick()
            self.player.tick(self.now)
        self.assertTrue(self.player.blended, self.log[-3:])
        self.assertEqual(self.roles(), ("prism", "resonance"))
        self.assertEqual(len(self.s._blend_out), 1, "the old RESONANCE keeps sounding while it fades out; PRISM is kept")

    def test_it_does_not_blend_when_the_load_would_pass_the_bleed_limit_and_says_why(self):
        """0.9.0a11 (Roy: DSP 53% with two PRISMs, then a glitch): the new instruments' cost is added first."""
        self.s.select("resonance")
        self.settle(3)
        self.s.select("prism", keep=True)
        self.settle(3)
        scene = capture(self.s, "Bleed")
        self.player.keep_alive = True
        self.s.engine.dsp_avg = 44.0            # PRISM is kept (no cost), but a new RESONANCE (4) would make 48
        self.assertTrue(self.player.start(0, scene))
        self.run_until_done()
        self.assertFalse(self.player.blended)
        self.assertTrue(any("Not blending: the computer would reach about 48%" in m for m in self.log), self.log[-4:])
        self.s.engine.dsp_avg = 4.0             # 8 in all: blends
        self.assertTrue(self.player.start(0, scene))
        self.run_until_done()
        self.assertTrue(self.player.blended)
        self.s.engine.dsp_avg = 0.0

    def test_a_prism_scene_over_prism_keeps_the_one_copy_and_morphs_its_settings(self):
        """0.9.0rc2 (Roy: the bleed is blocked by PRISM's cost): the PRISM already playing is kept in its role,
        no second copy starts, its lane is never dipped, and its settings glide over the Swap fade."""
        self.s.select("mycelium")
        self.settle(3)
        self.s.select("prism")
        self.settle(3)
        prism = self.s.instrument
        self.s.set_from_screen("prism.it_3", 0.2)
        self.s.set_from_screen("prism.op_3", 2)
        scene = capture(self.s, "Morph")
        self.s.set_from_screen("prism.it_3", 0.9)
        self.s.set_from_screen("prism.op_3", 0)
        self.s.engine.dsp_avg = 30.0                 # a second PRISM would not fit, one copy costs nothing
        self.player.keep_alive = True
        starts = len([c for c in self.s.engine.of("synth_on") if c[2] == "biome_prism"])
        self.assertTrue(self.player.start(0, scene))
        lane = prism.host.lane
        for _ in range(3):
            self.now += 0.1
            self.s.tick()
            self.player.tick(self.now)
        self.assertTrue(self.player.blended, self.log[-3:])
        self.assertIs(self.s.instrument, prism, "the same copy")
        self.assertEqual(len([c for c in self.s.engine.of("synth_on") if c[2] == "biome_prism"]), starts)
        self.assertEqual(self.s._blend_out, [])
        self.assertEqual(self.s.engine.lane_amps[lane], 1.0, "never dipped")
        self.assertEqual(self.s.params.value("prism.op_3"), 2)
        self.run_until_done()
        self.settle(1)
        self.assertAlmostEqual(self.s.params.value("prism.it_3"), 0.2, places=2, msg="glided to the scene's value")
        self.s.engine.dsp_avg = 0.0

    def test_prism_changing_role_in_a_scene_is_the_same_copy_moved(self):
        """0.9.0rc2: PRISM in front in the scene, in the background now: it moves, no second PRISM starts."""
        self.s.select("prism")
        self.settle(3)
        self.s.select("mycelium", keep=True)           # MYCELIUM in front, PRISM behind
        self.settle(3)
        self.s.select("prism", keep=True)              # PRISM in front, MYCELIUM behind
        self.settle(3)
        scene = capture(self.s, "Swap")
        self.s.select("mycelium", keep=True)           # now the other way round
        self.settle(3)
        prism = self.s.bed
        self.assertEqual(type(prism).id, "prism")
        starts = len([c for c in self.s.engine.of("synth_on") if c[2] == "biome_prism"])
        self.s.engine.dsp_avg = 30.0
        self.player.keep_alive = True
        self.assertTrue(self.player.start(0, scene))
        self.run_until_done()
        self.settle(2)
        self.assertTrue(self.player.blended, self.log[-3:])
        self.assertEqual(self.roles(), ("prism", "mycelium"))
        self.assertIs(self.s.instrument, prism, "the same PRISM, now in front")
        self.assertEqual(len([c for c in self.s.engine.of("synth_on") if c[2] == "biome_prism"]), starts)
        self.assertEqual(self.s.engine.lane_amps[prism.host.lane], 1.0)
        self.s.engine.dsp_avg = 0.0

    def test_it_does_not_blend_when_the_computer_is_busy_or_lanes_are_short(self):
        self.s.select("orbital")
        self.settle(3)
        self._press(1, 1)
        self.settle(1)
        scene = capture(self.s, "x")
        self.player.keep_alive = True
        self.s.engine.dsp_avg = 90.0
        self.assertTrue(self.player.start(0, scene))
        self.run_until_done()
        self.assertFalse(self.player.blended)
        self.assertTrue(any("Not blending" in m for m in self.log))
        self.s.engine.dsp_avg = 0.0

    def test_a_replaced_recall_never_leaves_a_lane_silent(self):
        self.s.select("orbital")
        self.settle(3)
        self._press(1, 1)
        self.settle(1)
        scene = capture(self.s, "Fade")
        lane = self.s.instrument.host.lane
        self.player.keep_alive, self.player.allow_blend = True, False
        self.player.start(0, scene)
        for _ in range(3):
            self.now += 0.1
            self.player.tick(self.now)
        self.assertEqual(self.s.engine.lane_amps[lane], 0.0)
        self.player.cancel()
        self.assertEqual(self.s.engine.lane_amps[lane], 1.0)

    def test_restoring_bad_state_never_breaks_the_instrument(self):
        orb = Scene("x", "orbital")
        self.s.select("orbital")
        self.settle(3)
        self.s.instrument.restore_state({"bodies": [{"slot": 99}, {"slot": "a"}, "junk",
                                                    {"slot": 1, "x": 3, "y": 3, "vx": 0.1, "vy": 0.1}],
                                         "forces": [{"x": "no"}, {"x": 1, "y": 1, "repel": True}],
                                         "muted": [9, "z", 1]})
        self.assertEqual(list(self.s.instrument.bodies), [1])
        self.assertEqual(len(self.s.instrument.forces), 1)
        self.assertEqual(self.s.instrument.muted, {1})
        self.s.instrument.restore_state({})
        self.assertEqual(self.s.instrument.bodies, {})

    def test_the_switch_is_stored_and_old_files_still_load(self):
        path = Path(tempfile.mkdtemp()) / "scenes.json"
        store = SceneStore(path)
        store.put(0, Scene("A", "orbital", front_state={"bodies": []}))
        store.set_alive(0, True)
        self.assertTrue(SceneStore(path).get(0).keep_alive)
        self.assertEqual(SceneStore(path).get(0).front_state, {"bodies": []})
        path.write_text(json.dumps({"format": "biome-scenes", "version": 1,
                                    "scenes": [{"name": "old", "front": "orbital"}]}))
        old = SceneStore(path).get(0)
        self.assertEqual((old.keep_alive, old.front_state, old.bed_state), (False, {}, {}))
        with self.assertRaises(SceneError):
            store.set_alive(3, True)                           # empty slot

    def test_an_unknown_instrument_is_refused_with_a_message(self):
        self.assertFalse(self.player.start(0, Scene("Ghost", "ghost")))
        self.assertIn("does not have", self.log[-1])
        self.assertFalse(self.player.busy)


if __name__ == "__main__":
    unittest.main()
