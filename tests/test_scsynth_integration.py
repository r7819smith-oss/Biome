"""Tests against a real scsynth. Skipped unless BIOME_SCSYNTH_TESTS=1.

They need a working audio backend (on Linux, a running JACK server; in the cloud
container `jackd -d dummy -r 48000` is enough). They prove the control path works;
they do not prove anything about sound quality or real-time stability.
"""

import os
import time
import unittest

from biome.config import find_scsynth, load_config
from biome.engine.engine import AudioEngine
from biome.engine.server import ScsynthServer

ENABLED = os.environ.get("BIOME_SCSYNTH_TESTS") == "1"


@unittest.skipUnless(ENABLED, "set BIOME_SCSYNTH_TESTS=1 to run against a real scsynth")
class ScsynthIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.config = load_config()
        scsynth = find_scsynth(self.config)
        self.assertIsNotNone(scsynth, "scsynth not found")
        self.engine = AudioEngine(ScsynthServer(scsynth, self.config), self.config)
        self.engine.start()

    def tearDown(self):
        self.engine.stop(fade_s=0.1)
        self.assertFalse(self.engine.server.running)

    def wait_for_output(self, predicate, timeout=4.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if predicate(max(self.engine.output_levels)):
                return True
            time.sleep(0.1)
        return False

    def test_voice_sounds_mutes_and_stays_below_ceiling(self):
        ceiling = 10 ** (self.config["audio"]["limiter_ceiling_db"] / 20)
        self.engine.set_master_db(0)
        self.engine.set_voice("amp", 0.5)
        self.engine.voice_on()
        self.assertTrue(self.wait_for_output(lambda level: level > 0.05), "no output")
        self.assertLessEqual(max(self.engine.output_levels), ceiling + 1e-3)
        self.engine.set_mute(True)
        self.assertTrue(self.wait_for_output(lambda level: level < 1e-4), "mute failed")
        self.assertEqual(self.engine.failures, [])

    def test_eight_played_notes_stay_below_ceiling_and_free_themselves(self):
        """0D: the play session's worst case, 8 loud pads with full pressure, at 0 dB master."""
        ceiling = 10 ** (self.config["audio"]["limiter_ceiling_db"] / 20)
        self.engine.set_master_db(0)
        nodes = [self.engine.note_on({"freq": 65.4 * 2 ** (i * 5 / 12), "amp": 0.5,
                                      "cutoff": 12000, "attack": 0.005}) for i in range(8)]
        for node in nodes:
            self.engine.note_set(node, {"cutoff": 12000, "rq": 0.05})
        self.assertTrue(self.wait_for_output(lambda level: level > 0.1), "no output")
        time.sleep(0.5)
        self.assertLessEqual(max(self.engine.output_levels), ceiling + 1e-3)
        for node in nodes:
            self.engine.note_off(node, 0.05)
        self.assertTrue(self.wait_for_output(lambda level: level < 1e-4), "notes did not end")
        reply = self.engine.client.request("/g_queryTree", (100, 0), "/g_queryTree.reply", 2.0)
        self.assertIsNotNone(reply)
        self.assertEqual(reply[2], 0, "released voices freed themselves")
        self.assertEqual(self.engine.failures, [])

    def test_each_lane_is_heard_at_its_own_level(self):
        """BG-A: a note on a lane is heard through the lane synth; the lane's level
        fades it out and back without touching the note."""
        self.engine.set_master_db(0)
        lane = self.engine.lane(1)
        node = lane.note_on({"freq": 220.0, "amp": 0.3, "cutoff": 4000})
        self.assertTrue(self.wait_for_output(lambda level: level > 0.05), "lane not heard")
        self.engine.set_lane_amp(1, 0.0)
        self.assertTrue(self.wait_for_output(lambda level: level < 1e-3), "lane level ignored")
        self.engine.set_lane_amp(1, 1.0)
        self.assertTrue(self.wait_for_output(lambda level: level > 0.05), "lane did not return")
        lane.note_off(node, 0.05)
        self.assertTrue(self.wait_for_output(lambda level: level < 1e-4), "note did not end")
        self.assertEqual(self.engine.failures, [])

    def test_a_swap_fade_glides_instead_of_jumping(self):
        """0.6.0a4: with the Swap fade a lane's level takes seconds to change, and the
        effects accept a glide time."""
        self.engine.set_master_db(0)
        lane = self.engine.lane(1)
        node = lane.note_on({"freq": 220.0, "amp": 0.3, "cutoff": 4000})
        self.assertTrue(self.wait_for_output(lambda level: level > 0.05), "lane not heard")
        self.engine.set_effects({"reverb": 0.3}, glide=4.0)
        self.engine.set_lane_amp(1, 0.0, lag=4.0)
        time.sleep(1.0)
        self.assertGreater(max(self.engine.output_levels), 0.02, "still fading after 1 s")
        self.assertTrue(self.wait_for_output(lambda level: level < 1e-3, timeout=6), "did not fade")
        self.engine.set_lane_amp(1, 1.0)                 # quick again
        self.assertTrue(self.wait_for_output(lambda level: level > 0.05, timeout=2))
        lane.note_off(node, 0.05)
        self.engine.set_effects({"reverb": 0.0})
        self.assertEqual(self.engine.failures, [])

    def test_simulated_controllers_play_through_the_session(self):
        """0D: simulated Launchpad and Launch Control events drive the real server."""
        from biome.core.parameters import build_parameters
        from biome.core.session import PlaySession, load_mapping
        from biome.instruments.test_voice import TestVoice
        from biome.hal.controllers import load_profiles
        from biome.hal.events import ControlEvent
        from biome.hal.midi import MidiManager
        from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
        midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        midi.poll(force=True)
        session = PlaySession(self.engine, midi, build_parameters(TestVoice, -18), load_mapping(), TestVoice)
        for e in midi.drain():
            session.handle(e)
        session.handle(ControlEvent("Launchpad Pro MK3", "press", "pad", 120, 0, 7))
        session.handle(ControlEvent("Launch Control XL 3", "turn", "encoder", 10, 0, 0))
        session.tick()
        self.assertTrue(self.wait_for_output(lambda level: level > 0.01), "pad made no sound")
        session.handle(ControlEvent("Launchpad Pro MK3", "release", "pad", 0, 0, 7))
        self.assertTrue(self.wait_for_output(lambda level: level < 1e-4, timeout=6), "did not stop")
        self.assertEqual(self.engine.failures, [])


    def test_orbital_objects_hum_stay_quiet_and_fade_when_cleared(self):
        """OR-A: eight orbiting objects each start a biome_orb_hum that is heard, stays
        well below the ceiling, follows the motion and fades out when removed."""
        import time as _time
        from biome.core.parameters import build_parameters
        from biome.core.session import PlaySession, load_mapping
        from biome.hal.controllers import load_profiles
        from biome.hal.events import ControlEvent
        from biome.hal.midi import MidiManager
        from biome.instruments.orbital import SUN_PADS, Orbital
        from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
        self.engine.set_master_db(0)
        midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        midi.poll(force=True)
        session = PlaySession(self.engine, midi, build_parameters(Orbital, -18),
                              load_mapping("orbital"), Orbital)
        for e in midi.drain():
            session.handle(e)
        free = [(x, y) for y in range(8) for x in range(8) if (x, y) not in SUN_PADS]
        for x, y in free[::7][:8]:
            session.handle(ControlEvent("Launchpad Pro MK3", "press", "pad", 127, x, y))
        peak = 0.0
        end = _time.monotonic() + 4.0
        while _time.monotonic() < end:
            session.tick()
            _time.sleep(0.02)
            peak = max(peak, max(self.engine.output_levels))
        self.assertGreater(peak, 0.005, "objects not heard")
        self.assertLess(peak, 0.5, "eight hums too loud")
        session.instrument.deactivate()
        self.assertTrue(self.wait_for_output(lambda level: level < 1e-4, timeout=12), "hums did not end")
        self.assertEqual(self.engine.failures, [])

    def test_orbital_note_voices_sound_stay_bounded_and_free_themselves(self):
        """OR-B: each family's struck note is heard, stays well under the ceiling, and
        frees itself; a quantised start waits."""
        from biome.instruments.orbital import FAMILY_VOICE
        self.engine.set_master_db(0)
        for voice in FAMILY_VOICE:
            self.engine.synth_on(voice, {"freq": 330.0, "amp": 0.25, "pan": 0.0,
                                         "bright": 1.0, "decay": 0.6})
            self.assertTrue(self.wait_for_output(lambda level: level > 0.005), f"{voice} not heard")
            self.assertTrue(self.wait_for_output(lambda level: level < 1e-4, timeout=4),
                            f"{voice} did not end")
        self.engine.synth_on(FAMILY_VOICE[0], {"freq": 440.0, "amp": 0.1, "decay": 0.3}, at=1.0)
        time.sleep(0.5)
        self.assertLess(max(self.engine.output_levels), 1e-4, "a quantised note waits")
        self.assertTrue(self.wait_for_output(lambda level: level > 0.003, timeout=2))
        self.assertTrue(self.wait_for_output(lambda level: level < 1e-4, timeout=4))
        self.assertEqual(self.engine.failures, [])

    def test_orbital_sample_voice_sounds_and_frees_itself(self):
        """OR-D: a family set to Sample plays its library sound as a struck note,
        bounded, and frees itself (even from a long sound) when its envelope ends."""
        from pathlib import Path
        path = Path(__file__).resolve().parent.parent / "samples" / "demo" / "Pluck rain.wav"
        self.engine.set_master_db(0)
        self.engine.buffer_load(800, str(path), [0])
        time.sleep(0.5)
        self.engine.synth_on("biome_orb_sample", {"buf": 800, "rate": 1.5, "amp": 0.25,
                                                  "pan": 0.0, "bright": 1.0, "decay": 0.5})
        self.assertTrue(self.wait_for_output(lambda level: level > 0.003), "sample note not heard")
        self.assertLess(max(self.engine.output_levels), 0.9)
        self.assertTrue(self.wait_for_output(lambda level: level < 1e-4, timeout=4),
                        "sample note did not end")
        self.engine.client.send("/b_free", 800)
        self.assertEqual(self.engine.failures, [])

    def test_resonance_objects_sound_stay_bounded_and_free_themselves(self):
        """RS-A: every material is heard, stays under the ceiling at the extreme settings,
        frees itself when its ring has died, and a closed gate ends it quickly."""
        ceiling = 10 ** (self.config["audio"]["limiter_ceiling_db"] / 20)
        self.engine.set_master_db(0)
        for material in range(6):
            self.engine.synth_on("biome_res_modal", {
                "freq": 330.0, "amp": 0.25, "material": material, "place": 1.0, "decay": 0.6,
                "bright": 1.0, "hard": 1.0, "noise": 1.0, "stiff": 1.0})
            peak, end = 0.0, time.monotonic() + 1.0       # a short wood strike is quick: poll fast
            while time.monotonic() < end:
                peak = max(peak, max(self.engine.output_levels))
                time.sleep(0.005)
            self.assertGreater(peak, 0.001, f"material {material} not heard")
            self.assertTrue(self.wait_for_output(lambda level: level < 1e-4, timeout=9),
                            f"material {material} did not end")
        self.assertLessEqual(max(self.engine.output_levels), ceiling + 1e-3)
        node = self.engine.synth_on("biome_res_modal", {"freq": 220.0, "amp": 0.2, "material": 2,
                                                         "decay": 4.0})
        self.assertTrue(self.wait_for_output(lambda level: level > 0.005))
        time.sleep(0.3)
        self.engine.synth_release(node, 0.1)
        self.assertTrue(self.wait_for_output(lambda level: level < 1e-4, timeout=2), "damping did not end it")
        # RS-C: a library sound as the strike, and Live input switched on (silent input here)
        from pathlib import Path
        path = Path(__file__).resolve().parent.parent / "samples" / "demo" / "Pluck rain.wav"
        self.engine.buffer_load(801, str(path), [0])
        time.sleep(0.5)
        self.engine.synth_on("biome_res_modal_s", {"freq": 330.0, "amp": 0.25, "material": 3, "buf": 801,
                                                    "start": 0.0, "slen": 0.5, "dry": 1.0, "hard": 0.6,
                                                    "in_amt": 1.0})
        peak, end = 0.0, time.monotonic() + 1.0
        while time.monotonic() < end:
            peak = max(peak, max(self.engine.output_levels))
            time.sleep(0.005)
        self.assertGreater(peak, 0.001, "a sample-struck object is heard")
        self.assertTrue(self.wait_for_output(lambda level: level < 1e-4, timeout=9), "it ends")
        self.engine.client.send("/b_free", 801)
        # RS-B: bowing keeps it singing and is bounded; Freeze holds it; both end on release
        node = self.engine.synth_on("biome_res_modal", {"freq": 220.0, "amp": 0.25, "material": 2})
        self.engine.synth_set(node, {"bow": 1.0, "mod": 1.0})
        time.sleep(2.5)
        self.assertGreater(max(self.engine.output_levels), 0.005, "bowing keeps it sounding")
        self.assertLessEqual(max(self.engine.output_levels), ceiling + 1e-3)
        self.engine.synth_set(node, {"bow": 0.0, "hold": 1.0})
        time.sleep(3.0)
        self.assertGreater(max(self.engine.output_levels), 0.005, "frozen: still ringing")
        self.engine.synth_release(node, 0.1)
        self.assertTrue(self.wait_for_output(lambda level: level < 1e-4, timeout=3), "release did not end it")
        self.assertEqual(self.engine.failures, [])

    def test_resonance_objects_hear_the_live_input(self):
        """0.9.0a6: like PRISM (0.9.0a2), RESONANCE read the input bus with In.ar, which is
        silent because the input stage runs after the sources; now InFeedback. A tone at the
        object's pitch rings it when in_amt is up, and does nothing when in_amt is 0."""
        from biome.engine.engine import OUTPUT_GROUP

        def sustained(in_amt):
            node = self.engine.synth_on("biome_res_modal", {"freq": 440.0, "amp": 0.25, "material": 1,
                                                            "in_amt": in_amt, "damping": 1.0})
            time.sleep(3.0)                     # the strike itself has died away by now
            peak = 0.0
            end = time.monotonic() + 1.0
            while time.monotonic() < end:
                peak = max(peak, max(self.engine.output_levels))
                time.sleep(0.01)
            self.engine.synth_release(node, 0.05)
            time.sleep(0.5)
            return peak

        self.engine.set_master_db(0)
        self.engine.client.send("/s_new", "biome_test_tone_in", 4998, 1, OUTPUT_GROUP,
                                "out", self.engine.input_bus, "freq", 440.0, "amp", 0.3)
        off, on = sustained(0.0), sustained(1.0)
        self.engine.client.send("/n_free", 4998)
        time.sleep(0.4)
        self.assertGreater(on, max(0.003, off * 3), f"the live input rings the object ({on} vs {off})")
        self.assertEqual(self.engine.failures, [])

    def test_resonance_input_strike_lets_a_slice_of_the_input_through_and_ends(self):
        """0.9.0a8: Strike with Input. A tone in the input is heard through a strike for about the
        slice length and not after; with Input level 0 nothing comes through."""
        from biome.engine.engine import OUTPUT_GROUP
        self.engine.set_master_db(0)
        self.engine.client.send("/s_new", "biome_test_tone_in", 4996, 1, OUTPUT_GROUP,
                                "out", self.engine.input_bus, "freq", 440.0, "amp", 0.3)
        time.sleep(0.3)
        base = {"freq": 220.0, "amp": 0.25, "material": 2, "slen": 0.3, "dry": 1.0, "damping": 1.0}
        self.engine.synth_on("biome_res_modal_i", dict(base, in_amt=0.0))
        time.sleep(0.15)
        self.assertLess(max(self.engine.output_levels), 0.003, "Input level 0: nothing through")
        time.sleep(1.0)
        self.engine.synth_on("biome_res_modal_i", dict(base, in_amt=0.6))
        peak = 0.0
        end = time.monotonic() + 0.4
        while time.monotonic() < end:
            peak = max(peak, max(self.engine.output_levels))
            time.sleep(0.01)
        self.assertGreater(peak, 0.01, "the slice of the input is heard")
        self.assertTrue(self.wait_for_output(lambda level: level < 1e-3, timeout=6), "and it ends")
        self.engine.client.send("/n_free", 4996)
        time.sleep(0.3)
        self.assertEqual(self.engine.failures, [])

    def test_prism_splits_another_instruments_lane(self):
        """0.9.0a6 (PR-D): the Instrument source reads another lane's bus. With that lane's own
        level at 0 (Replace) the tone is heard only through PRISM's bands."""
        from biome.engine.engine import SOURCES_GROUP
        self.engine.set_master_db(0)
        bus = self.engine.lane_buses[1]
        self.engine.set_lane_amp(1, 0.0, lag=0.0)
        self.engine.client.send("/s_new", "biome_test_tone_in", 4997, 0, SOURCES_GROUP,
                                "out", bus, "freq", 440.0, "amp", 0.2)
        time.sleep(0.5)
        self.assertLess(max(self.engine.output_levels), 1e-3, "the lane is muted: silence")
        node = self.engine.synth_on("biome_prism", {"s_sample": 0, "s_live": 0, "s_lens": 1,
                                                    "lens_bus": bus, "in_level": 0.5, "amp": 1.0,
                                                    "attack": 0.05})
        self.assertTrue(self.wait_for_output(lambda level: level > 0.01), "PRISM hears the lane")
        self.engine.synth_set(node, {"s_lens": 0.0})
        self.assertTrue(self.wait_for_output(lambda level: level < 1e-3, timeout=3), "source off: silent")
        self.engine.synth_release(node, 0.1)
        self.engine.client.send("/n_free", 4997)
        self.engine.set_lane_amp(1, 1.0, lag=0.0)
        time.sleep(0.4)
        self.assertEqual(self.engine.failures, [])

    def test_prism_splits_a_sound_into_bands_and_stays_bounded(self):
        """PR-A: a looped library sound is heard through the eight bands, the band meters
        report, a muted band (level 0) lowers its output meter, Line in runs alone on the
        (silent) input, and release ends the synth."""
        from pathlib import Path
        path = Path(__file__).resolve().parent.parent / "samples" / "demo" / "Pluck rain.wav"
        ceiling = 10 ** (self.config["audio"]["limiter_ceiling_db"] / 20)
        self.engine.set_master_db(0)
        self.engine.buffer_load(802, str(path), [0])
        time.sleep(0.5)
        node = self.engine.synth_on("biome_prism", {"buf": 802, "s_sample": 1, "in_level": 1.0,
                                                    "amp": 1.0, "attack": 0.05})
        self.assertTrue(self.wait_for_output(lambda level: level > 0.003), "the sound is heard")
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline and not any(self.engine.prism_levels):
            time.sleep(0.05)
        self.assertTrue(any(self.engine.prism_levels), "band meters report")
        self.assertEqual(len(self.engine.prism_levels), 16)
        self.assertLessEqual(max(self.engine.output_levels), ceiling + 1e-3)
        # bands 1-8 all closed: silence; one open again: heard
        self.engine.synth_set(node, {f"g{i}": 0.0 for i in range(1, 9)})
        self.assertTrue(self.wait_for_output(lambda level: level < 1e-3, timeout=3), "all bands muted is silent")
        self.engine.synth_set(node, {"g5": 1.0})
        self.assertTrue(self.wait_for_output(lambda level: level > 0.001, timeout=3), "one band alone is heard")
        # Line in alone (the silent input here), then the sound off: nothing, and no errors
        self.engine.synth_set(node, {"s_live": 1.0, "s_sample": 0.0, **{f"g{i}": 1.0 for i in range(1, 9)}})
        self.assertTrue(self.wait_for_output(lambda level: level < 1e-3, timeout=3), "silent line in is silent")
        self.engine.synth_release(node, 0.1)
        time.sleep(0.5)
        self.engine.client.send("/b_free", 802)
        self.assertEqual(self.engine.failures, [])

    def dsp(self, seconds=3.0):
        """The server's average CPU use over a few seconds (/status.reply, every half second)."""
        readings, end = [], time.monotonic() + seconds
        while time.monotonic() < end:
            self.engine.request_status()
            time.sleep(0.5)
            readings.append(self.engine.dsp_avg)
        return max(readings[1:] or readings)

    def prism_with_bands(self, params):
        """PRISM as the instrument runs it (0.10.1a3): the main synth, and one paused band
        synth for each of its eight bands, over a slot's buses."""
        slot = self.engine.prism_slot_take()
        base, beat = self.engine.prism_slot_buses(slot)
        bands = [self.engine.prism_band_on(slot, i, {"opIn": 0, "itIn": 0.5, "mvIn": 0.5}) for i in range(8)]
        self.frz_nodes = [self.engine.prism_frz_on(slot, i, {"opIn": 0, "itIn": 0.5}, lite=i >= 4) for i in range(8)]   # 4 full, 4 lite as PRISM does
        node = self.engine.synth_on("biome_prism", dict(params, bus_base=base, beat_bus=beat))
        time.sleep(1.0)
        return slot, node, bands

    def test_prism_operations_sound_stay_bounded_and_idle_bands_are_paused(self):
        """PR-B, PR-C, 0.10.1a3: every operation on every band is heard and stays under the
        ceiling; with the band synths paused (every band on Original) PRISM costs clearly less than
        with them all running. The CPU figures are the cloud's (JACK dummy), only a rough guide."""
        from pathlib import Path
        path = Path(__file__).resolve().parent.parent / "samples" / "demo" / "Pluck rain.wav"
        ceiling = 10 ** (self.config["audio"]["limiter_ceiling_db"] / 20)
        self.engine.set_master_db(0)
        self.engine.buffer_load(803, str(path), [0])
        time.sleep(0.5)
        slot, node, bands = self.prism_with_bands({"buf": 803, "s_sample": 1, "in_level": 1.0,
                                                   "amp": 1.0, "attack": 0.05, "tempo": 120})
        time.sleep(1.5)
        paused = self.dsp()
        figures = {"Original (bands paused)": paused}
        for n in bands:
            self.engine.prism_band_run(n, True)
        self.engine.synth_set(node, {f"act{i}": 1.0 for i in range(1, 9)})
        time.sleep(1.5)
        figures["Original (bands running)"] = self.dsp()
        for name, op, it in (("Freeze (smooth)", 1, 1.0), ("Freeze (classic)", 1, 1.0), ("Stretch", 2, 0.6), ("Pitch up", 3, 1.0), ("Pitch down", 3, 0.0),
                             ("Smear", 4, 0.8), ("Pulse", 5, 1.0), ("Scatter", 6, 0.8), ("Regenerate", 7, 1.0)):
            smooth = "smooth" in name
            for n in bands:
                self.engine.prism_band_set(n, {"opIn": op, "itIn": it, "mvIn": 0.5,
                                               "frzClassic": 0.0 if smooth or op != 1 else 1.0,
                                               "gentle": 1.0, "blendT": 0.5})
            for n in self.frz_nodes:                  # the smooth Freeze synths run only for it
                self.engine.prism_frz_set(n, {"opIn": op, "itIn": it, "frzClassic": 0.0, "frzT": 1.0, "t_reset": 1})
                self.engine.prism_frz_run(n, smooth)
            if not smooth:
                for i in range(8):
                    self.engine.prism_frz_clear(slot, i)
            time.sleep(4.0 if smooth else 1.5)
            self.assertTrue(self.wait_for_output(lambda level: level > 0.001, timeout=4), f"{name} is heard")
            peak = 0.0
            for _ in range(60):
                peak = max(peak, max(self.engine.output_levels))
                time.sleep(0.03)
            self.assertLessEqual(peak, ceiling + 1e-3, f"{name} stays under the ceiling")
            figures[name] = self.dsp()
        print("PRISM DSP % (cloud, JACK dummy):", {k: round(v, 1) for k, v in figures.items()})
        steady = sorted(figures.values())[len(figures) // 2]      # the median: one reading can spike on a shared machine
        self.assertLess(steady, 30.0, "eight bands of operations stay well inside the budget")
        self.assertLess(paused, figures["Original (bands running)"] - 3.0, "paused bands cost clearly less")
        for n in bands:
            self.engine.prism_band_set(n, {"opIn": 0})
        self.engine.synth_set(node, {f"act{i}": 0.0 for i in range(1, 9)})
        time.sleep(0.5)
        self.engine.synth_release(node, 0.1)
        self.engine.prism_release(slot, bands + self.frz_nodes, 0.3)
        time.sleep(0.8)
        self.engine.client.send("/b_free", 803)
        self.assertEqual(self.engine.failures, [])

    def test_prism_hears_the_line_in_through_its_bands(self):
        """0.9.0a2: the input stage runs after the sources, so PRISM must read the input bus
        with InFeedback; with In.ar it heard silence (Roy: the line in only played through
        dry monitoring). A tone written where the input stage writes is heard through the
        bands, and muting every band silences it."""
        from biome.engine.engine import OUTPUT_GROUP
        self.engine.set_master_db(0)
        self.engine.client.send("/s_new", "biome_test_tone_in", 4999, 1, OUTPUT_GROUP,
                                "out", self.engine.input_bus, "freq", 440.0, "amp", 0.2)
        node = self.engine.synth_on("biome_prism", {"s_sample": 0, "s_live": 1, "in_level": 0.5,
                                                    "amp": 1.0, "attack": 0.05})
        self.assertTrue(self.wait_for_output(lambda level: level > 0.01), "the line in goes through PRISM")
        self.engine.synth_set(node, {f"g{i}": 0.0 for i in range(1, 9)})
        self.assertTrue(self.wait_for_output(lambda level: level < 1e-3, timeout=3), "all bands muted: silent")
        self.engine.synth_set(node, {"g3": 1.0})
        self.assertTrue(self.wait_for_output(lambda level: level > 0.005, timeout=3), "440 Hz is in band 4 or 3")
        self.engine.synth_set(node, {"g3": 0.0, "g4": 0.0, "g5": 0.0})
        self.assertTrue(self.wait_for_output(lambda level: level < 1e-3, timeout=3), "outside its band it is gone")
        self.engine.synth_release(node, 0.1)
        self.engine.client.send("/n_free", 4999)
        time.sleep(0.4)
        self.assertEqual(self.engine.failures, [])

    def test_input_stage_takes_gain_and_dry_level(self):
        """1D: biome_input runs in the output group and accepts its controls."""
        self.engine.set_input(12, -6)
        reply = self.engine.client.request("/s_get", (self.engine.meter_node, "gain", "dry"),
                                           "/n_set", 2.0)
        self.assertIsNotNone(reply, "input synth missing")
        values = dict(zip(reply[1::2], reply[2::2]))
        self.assertAlmostEqual(values["gain"], 10 ** (12 / 20), places=3)
        self.assertAlmostEqual(values["dry"], 10 ** (-6 / 20), places=3)
        self.engine.set_input(0, -60)
        reply = self.engine.client.request("/s_get", (self.engine.meter_node, "dry"), "/n_set", 2.0)
        self.assertEqual(reply[2], 0.0, "dry monitoring off")
        self.assertEqual(self.engine.failures, [])

    def test_switching_instrument_ends_every_note_within_the_fade(self):
        """1B: notes with 8-second release tails are gone soon after switching away."""
        from biome.core.parameters import build_parameters
        from biome.core.session import PlaySession, load_mapping
        from biome.hal.controllers import load_profiles
        from biome.hal.events import ControlEvent
        from biome.hal.midi import MidiManager
        from biome.instruments import INSTRUMENTS
        from biome.instruments.test_voice import TestVoice
        from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
        midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        midi.poll(force=True)
        session = PlaySession(self.engine, midi, build_parameters(TestVoice, -18), load_mapping(),
                              TestVoice, choices=list(INSTRUMENTS.values()), switch_fade_s=1.0)
        for e in midi.drain():
            session.handle(e)
        session.set_from_screen("voice.release", 8.0)
        for x in range(4):
            session.handle(ControlEvent("Launchpad Pro MK3", "press", "pad", 110, x, 7))
        session.tick()
        self.assertTrue(self.wait_for_output(lambda level: level > 0.01), "no sound")
        session.select("sediment")
        end = time.monotonic() + 2.0
        while time.monotonic() < end:
            session.tick()
            time.sleep(0.01)
        self.assertEqual(session.instrument.id, "sediment")
        self.assertTrue(self.wait_for_output(lambda level: level < 1e-4, timeout=2), "still sounding")
        reply = self.engine.client.request("/g_queryTree", (100, 0), "/g_queryTree.reply", 2.0)
        self.assertEqual(reply[2], 0, "no synths left in the sources group")
        self.assertEqual(self.engine.failures, [])


    def test_mycelium_full_field_sounds_stays_safe_and_ends_cleanly(self):
        """2B/2D: sixteen organisms of all five species at full energy and full species
        levels, at 0 dB master: they sound, stay below the ceiling, raise no server
        errors, and all synths are gone after "all off" and the residues."""
        from biome.core.parameters import build_parameters
        from biome.core.session import PlaySession, load_mapping
        from biome.hal.controllers import load_profiles
        from biome.hal.events import ControlEvent
        from biome.hal.midi import MidiManager
        from biome.instruments.ecosystem import RESIDUE_S
        from biome.instruments.mycelium import Mycelium
        from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
        ceiling = 10 ** (self.config["audio"]["limiter_ceiling_db"] / 20)
        self.engine.set_master_db(0)
        midi = MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles())
        midi.poll(force=True)
        session = PlaySession(self.engine, midi, build_parameters(Mycelium, 0), load_mapping("mycelium"),
                              Mycelium)
        for e in midi.drain():
            session.handle(e)
        for s in ("drone", "mist", "pluck", "pulse", "bloom"):
            session.set_from_screen(f"mycelium.level_{s}", 1.0)
        session.set_from_screen("mycelium.population", 16)
        for i in range(16):
            session.set_from_screen("mycelium.species", i % 5)
            x, y = i % 8, 2 + 3 * (i // 8)
            session.handle(ControlEvent("Launchpad Pro MK3", "press", "pad", 127, x, y))
            session.handle(ControlEvent("Launchpad Pro MK3", "release", "pad", 0, x, y))
        for o in session.instrument.eco.organisms.values():
            o.energy, o.frozen = 1.0, True
        loudest, end = 0.0, time.monotonic() + 6.0
        while time.monotonic() < end:
            session.tick()
            loudest = max(loudest, *self.engine.output_levels)
            time.sleep(0.01)
        self.assertEqual(len(session.instrument.eco.organisms), 16)
        self.assertGreater(loudest, 0.01, "no sound")
        self.assertLessEqual(loudest, ceiling + 1e-3)
        self.engine.request_status()
        time.sleep(0.3)
        self.assertGreaterEqual(self.engine.synth_count, 18, "16 organisms plus master and input")
        self.assertEqual(self.engine.failures, [], "every SynthDef found and started")
        print(f"\n  MYCELIUM, 16 organisms: peak output {loudest:.3f}, "
              f"audio load {self.engine.dsp_avg:.1f}% average, {self.engine.dsp_peak:.1f}% peak")
        session.all_off()
        end = time.monotonic() + RESIDUE_S + 1.0
        while time.monotonic() < end:
            session.tick()
            time.sleep(0.01)
        reply = self.engine.client.request("/g_queryTree", (100, 0), "/g_queryTree.reply", 2.0)
        self.assertEqual(reply[2], 0, "no synths left in the sources group")
        self.assertEqual(self.engine.failures, [])


    def test_shared_effects_add_a_tail_and_stay_bounded(self):
        """2E: with reverb and delay up, a short sound leaves a tail; with maximum delay
        feedback the echoes die away instead of building up; dry is unchanged at zero."""
        ceiling = 10 ** (self.config["audio"]["limiter_ceiling_db"] / 20)
        self.engine.set_master_db(0)

        def tail_after_short_note():
            node = self.engine.synth_on("biome_myc_pluck", {"freq": 330, "amp": 0.2, "bright": 1,
                                                            "rate": 8, "attack": 0.05})
            time.sleep(0.5)
            self.engine.synth_kill(node, fade_s=0.05)
            time.sleep(0.6)
            return max(self.engine.output_levels)

        self.engine.set_effects({"reverb": 0, "delay": 0})
        time.sleep(0.5)
        dry_tail = tail_after_short_note()
        time.sleep(3)
        self.engine.set_effects({"reverb": 1, "delay": 1, "feedback": 0.85, "time": 0.3, "size": 1})
        time.sleep(0.5)
        wet_tail = tail_after_short_note()
        self.assertGreater(wet_tail, dry_tail + 0.005, "effects leave a tail")
        loudest, end = 0.0, time.monotonic() + 3
        while time.monotonic() < end:
            loudest = max(loudest, *self.engine.output_levels)
            time.sleep(0.05)
        self.assertLessEqual(loudest, ceiling + 1e-3)
        time.sleep(12)
        self.assertLess(max(self.engine.output_levels), max(0.01, wet_tail),
                        "maximum feedback dies away")
        self.assertEqual(self.engine.failures, [])


@unittest.skipUnless(ENABLED, "set BIOME_SCSYNTH_TESTS=1 to run against a real scsynth")
class ControlThreadRecoveryTests(unittest.TestCase):
    """0F: the real audio server is killed while BIOME runs; BIOME restarts it."""

    def test_killed_server_is_restarted_and_plays_again(self):
        from biome.core.control import ControlThread
        from biome.hal.controllers import load_profiles
        from biome.hal.midi import MidiManager
        from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
        config = load_config()
        c = ControlThread(config, midi=MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                                                   profiles=load_profiles()))
        c.start()
        try:
            def wait(pred, timeout=15.0):
                end = time.monotonic() + timeout
                while time.monotonic() < end:
                    if pred():
                        return True
                    time.sleep(0.05)
                return False
            self.assertTrue(wait(lambda: c.snapshot().audio == "running"))
            first = c.engine
            first.server.process.kill()                     # simulate a crash
            self.assertTrue(wait(lambda: c.engine is not None and c.engine is not first
                                 and c.snapshot().audio == "running"))
            c.command("screen_note", True)
            self.assertTrue(wait(lambda: max(c.snapshot().output_levels) > 0.005), "no sound after restart")
            self.assertTrue(wait(lambda: c.snapshot().dsp_avg > 0 or c.engine.status_time > 0, 4))
        finally:
            c.stop()
        self.assertFalse(c.alive)


if __name__ == "__main__":
    unittest.main()
