"""High-level control of the audio engine for milestone 0B.

Node tree inside scsynth (root node 0):

    group 100  sources   test voice (later: the active instrument)
    group 200  output    biome_fx (shared reverb and delay, 2E), biome_input (gain,
                         meter, dry monitoring), then biome_master
                         (always last)

Sources write to a private stereo mix bus. Only biome_master writes to the hardware
outputs, so every sound passes the safety chain (ARCHITECTURE.md AD-2). Hardware inputs
1-2 pass the input gain into a second private stereo bus, the input bus, for instruments
that listen (Stage 3 onwards); dry monitoring (off by default) adds them to the mix bus.
"""

import itertools
import math
import queue
import threading
import time
import types
from pathlib import Path

from .osc import build_message
from .server import ScsynthServer

SYNTHDEF_DIR = Path(__file__).resolve().parent.parent.parent / "sc" / "synthdefs"

SOURCES_GROUP = 100
OUTPUT_GROUP = 200
MASTER_DB_RANGE = (-60.0, 0.0)
INPUT_GAIN_DB_RANGE = (-24.0, 24.0)
DRY_DB_RANGE = (-60.0, 0.0)          # the minimum means off (silent)

# Safe ranges for the Stage 0 test voice. The SynthDef clamps the same ranges again.
TEST_VOICE_RANGES = {
    "freq": (20.0, 2000.0),
    "cutoff": (40.0, 12000.0),
    "rq": (0.05, 1.0),
    "amp": (0.0, 0.5),
    "mod_rate": (0.01, 10.0),
    "mod_depth": (0.0, 3.0),
}


def db_to_amp(db: float) -> float:
    return 10 ** (db / 20)


def clamp(value: float, low: float, high: float) -> float:
    if math.isnan(value):
        return low
    return max(low, min(high, value))


class AudioEngine:
    def __init__(self, server: ScsynthServer, config: dict):
        self.server = server
        self.config = config
        self.client = None
        self._node_ids = itertools.count(1000)
        self.master_node: int | None = None
        self.meter_node: int | None = None      # the biome_input synth
        self.voice_node: int | None = None
        self.fx_node: int | None = None
        self.fx = {"reverb": 0.0, "delay": 0.0, "size": 0.75, "time": 0.45, "feedback": 0.4}
        self.voice_params = {"freq": 110.0, "cutoff": 1200.0, "rq": 0.5, "amp": 0.2,
                             "mod_rate": 0.1, "mod_depth": 0.5}
        self.master_db = config["audio"]["initial_master_db"]
        self.muted = False
        self.input_gain_db = 0.0
        self.input_mode = 4                 # 0.10.0: 0 inputs 1+2 stereo, 1 input 1 on both sides, 2 input 2, 3 mixed, 4 automatic
        self.dry_db = DRY_DB_RANGE[0]
        self.input_levels = [0.0, 0.0]
        self.output_levels = [0.0, 0.0]
        self.failures: list[str] = []
        self.late_sets = 0
        # Resource monitoring (0F), from scsynth's /status.reply:
        # 1, UGens, synths, groups, SynthDefs, average CPU %, peak CPU %, rates.
        self.dsp_avg = 0.0
        self.dsp_peak = 0.0
        self.synth_count = 0
        self.status_time = 0.0       # time.monotonic() of the last reply
        self._note_starts: dict[int, float] = {}   # node -> scheduled start (time.time())
        self._synth_defs: dict[int, str] = {}      # instrument synth node -> SynthDef (2B)
        # Sample buffers and players (SL-B): replies from the server, in arrival order,
        # for the control thread to take in (SampleBank.poll). Filled by the OSC thread.
        self.sample_events: queue.SimpleQueue = queue.SimpleQueue()
        # SEDIMENT's memory reports (SD-A): (write frame, peak, brightness, arrival time).
        self.memory_events: queue.SimpleQueue = queue.SimpleQueue()
        self.fossil_events: queue.SimpleQueue = queue.SimpleQueue()   # SD-C
        self.memory_node: int | None = None
        # PRISM's band meters (PR-A): eight source levels then eight output levels, 0-1.
        self.prism_levels: tuple = (0.0,) * 16
        self.prism_time = 0.0
        self._sample_nodes: set[int] = set()
        audio = config["audio"]
        # First private audio bus comes after the hardware output and input buses.
        self.mix_bus = audio["output_channels"] + audio["input_channels"]
        self.input_bus = self.mix_bus + 2
        self.resample_bus = self.input_bus + 2      # SEDIMENT's layers, fed back (SD-D)
        # BG-A (AD-49): one stereo lane bus per running instrument, mixed in at its level
        self.lane_buses = tuple(self.resample_bus + 2 + 2 * i for i in range(self.LANES))
        # 0.10.1a3: PRISM's band buses, 32 channels a copy: eight stereo bands to its band synths,
        # then eight stereo results back
        self.prism_bus_base = self.lane_buses[-1] + 2
        # 0.12.20a1 (stem recording): one stereo stem bus per instrument, after PRISM's buses, then a
        # spare one that nothing reads (where a lane's copy goes while stems are not recorded)
        self.stem_bus_base = self.prism_bus_base + 32 * self.PRISM_SLOTS
        self.stem_trash_bus = self.stem_bus_base + 2 * len(self.STEM_IDS)
        self.lane_stems: list = [None] * self.LANES      # the instrument id playing on each lane
        self.stems_active = False
        self.stem_peaks: dict[int, float] = {}           # stem number -> highest level seen this take
        self._prism_free_at = [0.0] * self.PRISM_SLOTS
        self._prism_taken = [False] * self.PRISM_SLOTS
        self._prism_nodes: set = set()
        self._prism_defs: dict = {}              # node -> its SynthDef (band or Freeze synth)
        self._prism_ready: dict[int, float] = {}   # band synth node -> when it exists (0.10.1a9)
        self.lane_amps = [1.0] * self.LANES
        self.lane_nodes: list = [None] * self.LANES
        self._lane_views: dict = {}
        self.latency = audio["event_latency_s"]

    # Lifecycle -------------------------------------------------------------

    def start(self) -> None:
        self.client = self.server.start()
        self.client.add_handler("/biome/input", self._on_input_level)
        self.client.add_handler("/biome/output", self._on_output_level)
        self.client.add_handler("/fail", self._on_fail)
        self.client.add_handler("/status.reply", self._on_status)
        self.client.add_handler("/done", self._on_done)
        self.client.add_handler("/n_end", self._on_node_end)
        self.client.add_handler("/biome/sed", self._on_memory)
        self.client.add_handler("/biome/prism", self._on_prism)
        self.client.add_handler("/biome/stem", self._on_stem)
        if self.client.request("/notify", (1,), "/done", 2.0,
                               match=lambda p: p and p[0] == "/notify") is None:
            raise RuntimeError("The audio server did not accept BIOME as a client.")
        reply = self.client.request("/d_loadDir", (str(SYNTHDEF_DIR),), "/done", 5.0,
                                    match=lambda p: p and p[0] == "/d_loadDir")
        if reply is None:
            raise RuntimeError(f"Could not load sound definitions from {SYNTHDEF_DIR}.")
        self.client.send("/g_new", SOURCES_GROUP, 0, 0)        # head of root
        self.client.send("/g_new", OUTPUT_GROUP, 3, SOURCES_GROUP)  # after sources
        self.meter_node = next(self._node_ids)
        self.client.send("/s_new", "biome_input", self.meter_node, 0, OUTPUT_GROUP,
                         "input_bus", self.input_bus, "mix_bus", self.mix_bus,
                         "gain", db_to_amp(self.input_gain_db), "dry", self._dry_amp(),
                         "mode", self.input_mode)
        # Shared effects (2E): at the head of the output group, before the input stage,
        # so dry monitoring stays dry; master stays last.
        self.fx_node = next(self._node_ids)
        self.client.send("/s_new", "biome_fx", self.fx_node, 0, OUTPUT_GROUP,
                         "bus", self.mix_bus, *self._fx_args())
        for i, bus in enumerate(self.lane_buses):   # BG-A: at the head, before the effects
            self.lane_nodes[i] = next(self._node_ids)
            self.client.send("/s_new", "biome_lane", self.lane_nodes[i], 0, OUTPUT_GROUP,
                             "in_bus", bus, "out", self.mix_bus, "amp", self.lane_amps[i],
                             "stem_out", self._stem_out_for(i))
        self.master_node = next(self._node_ids)
        audio = self.config["audio"]
        self.client.send("/s_new", "biome_master", self.master_node, 1, OUTPUT_GROUP,
                         "in_bus", self.mix_bus, "out", 0,
                         "gain", db_to_amp(self.master_db),
                         "ceiling", db_to_amp(audio["limiter_ceiling_db"]),
                         "fade_in", 1.0)
        # Confirm the nodes exist before reporting success.
        if self.client.request("/sync", (1,), "/synced", 2.0) is None:
            raise RuntimeError("The audio server did not confirm start-up.")

    def stop(self, fade_s: float = 0.5) -> None:
        """Fade out, then shut the server down."""
        if self.client and self.master_node is not None:
            try:
                self.client.send("/n_set", self.master_node, "gain", 0.0)
                threading.Event().wait(fade_s)
            except OSError:
                pass
        self.server.stop()
        self.client = None

    # Instrument lanes (BG-A, AD-49) --------------------------------------------

    LANES = 10     # 0.10.0a11: five instruments at once, and five more lanes so a scene can crossfade into five others

    def lane(self, index: int) -> "LaneEngine":
        """The engine as instrument `index`'s lane sees it: the same in every way, except
        that what it plays goes to its own lane bus, which the lane synth mixes in."""
        view = self._lane_views.get(index)
        if view is None:
            view = self._lane_views[index] = LaneEngine(self, index)
        return view

    def set_lane_amp(self, index: int, amp: float, lag: float = 0.5) -> None:
        """A lane's level; `lag` (s) is how long the change takes (the Swap fade when the
        front and background instruments change places, 0.6.0a4)."""
        amp = clamp(float(amp), 0.0, 2.0)
        if self.lane_amps[index] == amp:
            return
        self.lane_amps[index] = amp
        if self.client and self.lane_nodes[index] is not None:
            self.client.send("/n_set", self.lane_nodes[index], "lag", float(lag), "amp", amp)

    # Master ----------------------------------------------------------------

    def set_master_db(self, db: float) -> float:
        self.master_db = clamp(db, *MASTER_DB_RANGE)
        self.client.send("/n_set", self.master_node, "gain", db_to_amp(self.master_db))
        return self.master_db

    def _dry_amp(self) -> float:
        return 0.0 if self.dry_db <= DRY_DB_RANGE[0] else db_to_amp(self.dry_db)

    def set_input(self, gain_db: float, dry_db: float) -> None:
        """Input gain (-24 to +24 dB) and dry monitoring level (-60 dB = off, up to 0 dB)."""
        self.input_gain_db = clamp(gain_db, *INPUT_GAIN_DB_RANGE)
        self.dry_db = clamp(dry_db, *DRY_DB_RANGE)
        if self.client and self.meter_node is not None:
            self.client.send("/n_set", self.meter_node, "gain", db_to_amp(self.input_gain_db),
                             "dry", self._dry_amp())

    def set_input_mode(self, mode: int) -> None:
        """How the two hardware inputs become the stereo input: 0 as stereo (1 left, 2 right), 1 input 1 on
        both sides, 2 input 2 on both sides, 3 both mixed on both sides, 4 automatic (one input alone plays on both)."""
        self.input_mode = int(clamp(int(mode), 0, 4))
        if self.client and self.meter_node is not None:
            self.client.send("/n_set", self.meter_node, "mode", self.input_mode)

    FX_RANGES = {"reverb": (0.0, 1.0), "delay": (0.0, 1.0), "size": (0.0, 1.0),
                 "time": (0.05, 2.0), "feedback": (0.0, 0.85)}

    def _fx_args(self) -> list:
        args = []
        for name, value in self.fx.items():
            low, high = self.FX_RANGES[name]
            args += [name, clamp(float(value), low, high)]
        return args

    def set_effects(self, values: dict, glide: float = 0.3) -> None:
        """Shared reverb and delay (2E): any of reverb, delay (send levels 0-1), size,
        time (s) and feedback. Values are clamped; the SynthDef smooths them over
        `glide` seconds (the Swap fade when two instruments change places, 0.6.0a4)."""
        self.fx.update({k: float(v) for k, v in values.items() if k in self.FX_RANGES})
        if self.client and self.fx_node is not None:
            self.client.send("/n_set", self.fx_node, "glide", float(glide), *self._fx_args())

    def set_mute(self, muted: bool) -> None:
        self.muted = muted
        self.client.send("/n_set", self.master_node, "mute", 1 if muted else 0)

    # Test voice ------------------------------------------------------------

    def voice_on(self) -> bool:
        if self.voice_node is not None:
            return False
        self.voice_node = next(self._node_ids)
        args = [item for kv in self.voice_params.items() for item in kv]
        # Timestamped bundle: scsynth starts the voice exactly `latency` from now.
        self.client.send_bundle(self.latency, [
            ("/s_new", "biome_test_voice", self.voice_node, 0, SOURCES_GROUP,
             "out", self.mix_bus, *args)])
        return True

    def voice_off(self) -> bool:
        if self.voice_node is None:
            return False
        # Releasing the gate lets the envelope fade; the synth then frees itself.
        self.client.send_bundle(self.latency, [("/n_set", self.voice_node, "gate", 0)])
        self.voice_node = None
        return True

    def set_voice(self, name: str, value: float) -> float:
        if name not in TEST_VOICE_RANGES:
            raise KeyError(name)
        value = clamp(value, *TEST_VOICE_RANGES[name])
        self.voice_params[name] = value
        if self.voice_node is not None:
            self.client.send("/n_set", self.voice_node, name, value)
        return value

    # Played notes (milestone 0D) -------------------------------------------
    # Each pad press starts its own biome_test_voice synth. Every note message is a
    # timestamped bundle with the same latency (AD-4), so scsynth applies them in order
    # even when a pressure change follows the start within the latency window.

    NOTE_RANGES = dict(TEST_VOICE_RANGES, attack=(0.005, 4.0), release=(0.05, 8.0))

    def _note_args(self, params: dict) -> list:
        args = []
        for name, value in params.items():
            low, high = self.NOTE_RANGES[name]
            args += [name, clamp(float(value), low, high)]
        return args

    # A gate that closes in the same control block as the synth starts is never seen by
    # its envelope, so the synth would never end (found by the 0F soak test with very
    # fast taps). A release is therefore scheduled at least MIN_NOTE_S after its start.
    MIN_NOTE_S = 0.01

    def note_on(self, params: dict) -> int:
        node = next(self._node_ids)
        self._note_starts[node] = time.time() + self.latency
        if len(self._note_starts) > 256:          # forget the oldest entries
            for old in list(self._note_starts)[:128]:
                del self._note_starts[old]
        self.client.send_bundle(self.latency, [
            ("/s_new", "biome_test_voice", node, 0, SOURCES_GROUP, "out", self.mix_bus,
             *self._note_args(params))])
        return node

    def note_set(self, node: int, params: dict) -> None:
        self.client.send_bundle(self.latency, [("/n_set", node, *self._note_args(params))])

    def note_off(self, node: int, release: float) -> None:
        # The release time is set just before the gate closes; the synth then frees itself.
        start = self._note_starts.pop(node, 0.0)
        delay = max(self.latency, start + self.MIN_NOTE_S - time.time())
        self.client.send_bundle(delay, [
            ("/n_set", node, *self._note_args({"release": release}), "gate", 0)])

    def note_kill(self, node: int, fade_s: float = 0.25) -> None:
        """End a releasing note early without a click: its level control is smoothed
        (0.2 s lag in the SynthDef), so set it to zero, then free the synth."""
        self.client.send_bundle(self.latency, [("/n_set", node, "amp", 0.0)])
        self.client.send_bundle(self.latency + fade_s, [("/n_free", node)])

    # Instrument synths (2B) ----------------------------------------------------
    # Instruments other than the test voice start their own SynthDefs through these
    # methods. Only SynthDefs listed in INSTRUMENT_SYNTHS can be started, and every value
    # is clamped here to the range that SynthDef accepts (the SynthDef clamps again).

    INSTRUMENT_SYNTHS = {
        name: {"freq": (30.0, 2000.0), "amp": (0.0, 0.25), "bright": (0.0, 1.0),
               "pan": (-1.0, 1.0), "rate": (0.05, 8.0), "attack": (0.05, 30.0),
               "release": (0.1, 10.0)}
        for name in ("biome_myc_drone", "biome_myc_mist", "biome_myc_pluck",
                     "biome_myc_pulse", "biome_myc_bloom")
    }
    for _name in ("biome_myc_drone", "biome_myc_mist", "biome_myc_bloom"):   # 2G follow-up
        INSTRUMENT_SYNTHS[_name] = dict(INSTRUMENT_SYNTHS[_name], motion=(0.0, 1.0))
    INSTRUMENT_SYNTHS["biome_myc_pulse"] = dict(INSTRUMENT_SYNTHS["biome_myc_pulse"],
                                                tempo=(30.0, 200.0), chaos=(0.0, 1.0))
    # Grain voice (SG-D, SG-D2): grains of a sound-bank buffer; `rate` is grains a second.
    INSTRUMENT_SYNTHS["biome_myc_spore"] = dict(INSTRUMENT_SYNTHS["biome_myc_drone"],
                                                rate=(1.0, 40.0), grain=(0.02, 0.5),
                                                buf=(100, 899), spray=(0.0, 1.0),
                                                position=(0.0, 1.0), scatter=(0.0, 1.0))
    # Wanderer and Resonator (SG-E): their own voices read a sound-bank buffer.
    INSTRUMENT_SYNTHS["biome_myc_wanderer"] = dict(INSTRUMENT_SYNTHS["biome_myc_drone"],
                                                   buf=(100, 899))
    INSTRUMENT_SYNTHS["biome_myc_resonator"] = dict(INSTRUMENT_SYNTHS["biome_myc_pluck"],
                                                    buf=(100, 899))
    # MYCELIUM Warmth (0.10.4): only on the three voices it softens (0.10.4a1 forgot this entry)
    for _name in ("biome_myc_drone", "biome_myc_mist", "biome_myc_bloom"):
        INSTRUMENT_SYNTHS[_name] = dict(INSTRUMENT_SYNTHS[_name], warm=(0.0, 1.0), hum=(0.0, 1.0))
    # MYCELIUM Mist body, Haze and Grit (0.10.5 MY-T2): only on Mist
    INSTRUMENT_SYNTHS["biome_myc_mist"] = dict(INSTRUMENT_SYNTHS["biome_myc_mist"],
                                               mbody=(0.0, 1.0), haze=(0.0, 1.0), grit=(0.0, 1.0))
    # Each voice's own sound controls (0.4.2, Roy's choice): all 0-1.
    for _name, _keys in {"drone": ("shimmer", "sub", "wander"), "mist": ("air", "focus"),
                         "pluck": ("ring", "body", "echo"), "pulse": ("gate_len", "swing", "accent"),
                         "bloom": ("chord", "unfold"),
                         "wanderer": ("smear", "reach", "reverse", "scatter"),
                         "resonator": ("ring", "metal", "damping")}.items():
        INSTRUMENT_SYNTHS[f"biome_myc_{_name}"] = dict(INSTRUMENT_SYNTHS[f"biome_myc_{_name}"],
                                                       **{k: (0.0, 1.0) for k in _keys})
    # 0.10.5a2: the plain "lite" voices (as before Warmth and the Layers): no such settings
    for _name in ("drone", "mist", "bloom"):
        _full = INSTRUMENT_SYNTHS[f"biome_myc_{_name}"]
        INSTRUMENT_SYNTHS[f"biome_myc_{_name}_warm"] = {
            k: v for k, v in _full.items() if k not in ("hum", "mbody", "haze", "grit")}
        INSTRUMENT_SYNTHS[f"biome_myc_{_name}_lite"] = {
            k: v for k, v in _full.items() if k not in ("warm", "hum", "mbody", "haze", "grit")}
    # 0.10.6a1 MY-T3a: the full grain voice (Grain shape, Hold, Grain drift, Pair)
    INSTRUMENT_SYNTHS["biome_myc_spore_full"] = dict(
        INSTRUMENT_SYNTHS["biome_myc_spore"], shape=(0.0, 1.0), hold=(0.0, 1.0),
        gdrift=(0.0, 1.0), pair=(0.0, 1.0))
    # 0.10.8a1 MY-T3b: the shared bloom wash under a cluster of organisms
    INSTRUMENT_SYNTHS["biome_myc_wash"] = {
        "freq": (30.0, 600.0), "amp": (0.0, 0.25), "pan": (-1.0, 1.0),
        "attack": (0.05, 30.0), "release": (0.1, 10.0)}
    # SEDIMENT's playing layers (SD-B): grains of the memory buffers (97 right, 98 left)
    # or of a fossil's pair (SD-C, 80-95). `dir` -1 plays backwards (Reverse).
    INSTRUMENT_SYNTHS["biome_sed_layer"] = {
        "bufl": (80, 98), "bufr": (80, 98), "dir": (-1.0, 1.0), "start": (0.0, 1.0), "span": (0.0001, 1.0),
        "speed": (0.25, 2.0), "grain": (0.02, 1.0), "scatter": (0.0, 1.0),
        "density": (2.0, 40.0), "amp": (0.0, 0.25), "pan": (-1.0, 1.0),
        "attack": (0.005, 5.0), "release": (0.05, 8.0),
        "xfade": (0.0, 0.5), "mode": (0.0, 2.0), "tspeed": (0.02, 2.0), "ldrift": (0.0, 1.0),
        **{k: (0.0, 1.0) for k in ("erode", "tone", "width", "move", "drift", "sat", "diffuse")}}
    # ORBITAL's hum (OR-A): one per moving object.
    INSTRUMENT_SYNTHS["biome_orb_hum"] = {
        "freq": (30.0, 2000.0), "amp": (0.0, 0.12), "pan": (-1.0, 1.0), "cutoff": (80.0, 8000.0),
        "tone": (0.0, 1.0), "attack": (0.01, 5.0), "release": (0.05, 8.0)}
    # ORBITAL's struck notes (OR-B): one-shot, they free themselves.
    for _name in ("biome_orb_bell", "biome_orb_pluck", "biome_orb_glass", "biome_orb_low"):
        INSTRUMENT_SYNTHS[_name] = {"freq": (30.0, 4000.0), "amp": (0.0, 0.25), "pan": (-1.0, 1.0),
                                    "bright": (0.0, 1.0), "decay": (0.05, 8.0)}
    # OR-D: a family's note from the sample library (mono buffer from the sample bank).
    INSTRUMENT_SYNTHS["biome_orb_sample"] = {"buf": (100, 899), "rate": (0.25, 4.0),
                                             "amp": (0.0, 0.25), "pan": (-1.0, 1.0),
                                             "bright": (0.0, 1.0), "decay": (0.05, 8.0)}
    ONE_SHOT_SYNTHS = frozenset(("biome_orb_bell", "biome_orb_pluck", "biome_orb_glass", "biome_orb_low",
                                 "biome_orb_sample"))
    # RESONANCE's struck objects (RS-A to RS-C): gated, they free themselves when the ring
    # ends. The second reads a sample-bank buffer for its strike instead of a click.
    INSTRUMENT_SYNTHS["biome_res_modal"] = {
        "freq": (30.0, 4000.0), "amp": (0.0, 0.25), "pan": (-1.0, 1.0), "material": (0.0, 5.0),
        "place": (0.0, 1.0), "decay": (0.1, 4.0), "bright": (0.0, 1.0), "damping": (0.0, 1.0),
        "hard": (0.0, 1.0), "stiff": (0.0, 1.0), "harm": (0.0, 1.0), "noise": (0.0, 1.0),
        "release": (0.02, 4.0), "bow": (0.0, 1.0), "hold": (0.0, 1.0), "mod": (0.0, 1.0),
        "in_amt": (0.0, 1.0), "gain": (0.0, 4.0)}
    INSTRUMENT_SYNTHS["biome_res_modal_s"] = dict(INSTRUMENT_SYNTHS["biome_res_modal"],
                                                  buf=(100, 899), start=(0.0, 1.0),
                                                  slen=(0.03, 1.5), dry=(0.0, 1.0))
    INSTRUMENT_SYNTHS["biome_res_modal_i"] = dict(INSTRUMENT_SYNTHS["biome_res_modal"],
                                                  slen=(0.03, 1.5), dry=(0.0, 1.0))   # the live input as the strike
    RESONANCE_SYNTHS = ("biome_res_modal", "biome_res_modal_s", "biome_res_modal_i")
    # PRISM (PR-A): a source split into eight bands. Switches 0/1, levels 0-1 (the instrument
    # combines level, mute and solo), positions -1 to 1; the SynthDef clamps the same ranges.
    INSTRUMENT_SYNTHS["biome_prism"] = {
        "s_sample": (0.0, 1.0), "s_live": (0.0, 1.0), "s_lens": (0.0, 1.0),
        "lens_bus": (0, 4096),
        **{f"s_lens{k}": (0.0, 1.0) for k in (2, 3, 4)}, **{f"lens_bus{k}": (0, 4096) for k in (2, 3, 4)}, "buf": (100, 899), "rate": (0.25, 2.0), "in_level": (0.0, 1.0),
        "amp": (0.0, 1.0), "shift": (0.0, 1.0), "attack": (0.05, 30.0), "release": (0.05, 30.0),
        **{f"g{i}": (0.0, 4.0) for i in range(1, 9)}, **{f"p{i}": (-1.0, 1.0) for i in range(1, 9)},
        # 0.10.1a3: which bands are being processed by their own synth (see biome_prism_band), the
        # buses they talk over, and the tempo
        **{f"act{i}": (0.0, 1.0) for i in range(1, 9)}, "bus_base": (0, 4000), "beat_bus": (0, 4000),
        "tempo": (30.0, 240.0)}
    # 0.10.1a3: each band's operations run in their own synth, paused while the band is on Original
    INSTRUMENT_SYNTHS["biome_prism_band"] = {
        "band_in": (0, 4000), "band_out": (0, 4000), "beat_bus": (0, 4000), "band": (0, 7),
        "opIn": (0, 7), "itIn": (0.0, 1.0), "mvIn": (0.0, 1.0), "t_reset": (0.0, 1.0),
        "frzClassic": (0, 1), "frzBus": (0, 4000), "gentle": (0, 1), "blendT": (0.5, 8.0), "lensAmt": (0.0, 1.0)}
    # 0.10.2a1: the smooth Freeze of a band, a small synth paused unless the band is frozen
    INSTRUMENT_SYNTHS["biome_prism_frz"] = {
        "band_in": (0, 4000), "band_out": (0, 4000), "frzBus": (0, 4000), "opIn": (0, 7),
        "itIn": (0.0, 1.0), "frzClassic": (0, 1), "frzT": (0.5, 8.0), "t_reset": (0.0, 1.0),
        "gentle": (0, 1), "lensAmt": (0.0, 1.0)}
    INSTRUMENT_SYNTHS["biome_prism_frzl"] = INSTRUMENT_SYNTHS["biome_prism_frz"]
    PRISM_FRZ_BUS = 100             # control buses 100-123: each copy's eight Freeze weights (8 a copy)
    PRISM_BAND_GAP_S = 0.06         # 0.10.1a9: gap between the eight band synths of a starting PRISM
    PRISM_SLOTS = 3                 # copies of PRISM that can sound at once (a scene bleeding in)
    PRISM_BEAT_BUS = 66             # control buses 66-68: each copy's shared beat
    # MYCELIUM's silent pulse clock (2D): writes ticks to CLOCK_BUS, read by Pulse synths.
    INSTRUMENT_SYNTHS["biome_myc_clock"] = {"tempo": (30.0, 200.0), "release": (0.1, 10.0)}
    CLOCK_BUS = 64          # a control bus no other BIOME synth uses

    def _synth_args(self, synthdef: str, params: dict) -> list:
        ranges = self.INSTRUMENT_SYNTHS[synthdef]
        args = []
        for name, value in params.items():
            low, high = ranges[name]
            args += [name, clamp(float(value), low, high)]
        return args

    def synth_on(self, synthdef: str, params: dict, at: float = 0.0) -> int:
        """Start one of the instrument SynthDefs in the sources group, writing to the mix
        bus. Returns its node id. `at` (OR-B): start this many seconds later than now
        (0-2 s), exactly, by the server's clock (ORBITAL's Quantise)."""
        args = self._synth_args(synthdef, params)
        node = next(self._node_ids)
        at = clamp(float(at), 0.0, 2.0)
        if synthdef in self.ONE_SHOT_SYNTHS:
            # OR-B: struck notes free themselves and are never changed or released, so
            # they are not remembered: remembering them pushed long-running synths
            # (ORBITAL's hums) out of this bounded list, and those could then never be
            # released (found by the --orbital soak).
            self.client.send_bundle(self.latency + at, [
                ("/s_new", synthdef, node, 0, SOURCES_GROUP, "out", self.mix_bus, *args)])
            return node
        self._note_starts[node] = time.time() + self.latency + at
        if len(self._note_starts) > 256:
            for old in list(self._note_starts)[:128]:
                del self._note_starts[old]
        self._synth_defs[node] = synthdef
        if len(self._synth_defs) > 256:
            for old in list(self._synth_defs)[:128]:
                del self._synth_defs[old]
        if synthdef == "biome_sed_layer":          # SD-D: also onto the resample bus
            args += ["fb_bus", self.resample_bus]
        elif synthdef in self.RESONANCE_SYNTHS or synthdef == "biome_prism":
            args += ["in_bus", self.input_bus]      # RS-C, PR-A: it may listen to the live input
        self.client.send_bundle(self.latency + at, [
            ("/s_new", synthdef, node, 0, SOURCES_GROUP, "out", self.mix_bus,
             "clock_bus", self.CLOCK_BUS, *args)])
        return node

    def synth_set(self, node: int, params: dict) -> None:
        synthdef = self._synth_defs.get(node)
        if synthdef:
            self.client.send_bundle(self.latency, [("/n_set", node, *self._synth_args(synthdef, params))])

    # PRISM's band synths (0.10.1a3) --------------------------------------------

    def prism_slot_take(self):
        """The number of a free PRISM copy (its buses), or None. A slot given back is kept for
        a moment so a copy still fading out is never talked over."""
        now = time.time()
        for i in range(self.PRISM_SLOTS):
            if not self._prism_taken[i] and self._prism_free_at[i] <= now:
                self._prism_taken[i] = True
                return i
        return None

    def prism_slot_buses(self, slot: int) -> tuple:
        """(bus_base, beat_bus) of a PRISM copy."""
        return self.prism_bus_base + 32 * slot, self.PRISM_BEAT_BUS + slot

    def prism_frz_bus(self, slot: int, band: int) -> int:
        """The control bus that carries band `band`'s Freeze weight (0.10.2a1)."""
        return self.PRISM_FRZ_BUS + 8 * slot + band

    def prism_band_on(self, slot: int, band: int, params: dict) -> int:
        """A band's processing synth, started paused (nothing is spent until it is run)."""
        base, beat = self.prism_slot_buses(slot)
        args = self._synth_args("biome_prism_band", params)
        node = next(self._node_ids)
        # 0.10.1a9 (Roy: DSP peaks of 130-140% each time PRISM started): every band synth sets up
        # its own ring buffer and FFT buffers inside the audio thread, and eight of them in the
        # same audio block took longer than the block. They now start 60 ms apart.
        offset = self.PRISM_BAND_GAP_S * band
        self._prism_ready[node] = time.monotonic() + offset
        self.client.send_bundle(self.latency + offset, [
            ("/s_new", "biome_prism_band", node, 0, SOURCES_GROUP, "band_in", base + 2 * band,
             "band_out", base + 16 + 2 * band, "beat_bus", beat, "band", band,
             "frzBus", self.prism_frz_bus(slot, band), *args),
            ("/n_run", node, 0)])
        self._prism_nodes.add(node)
        self._prism_defs[node] = "biome_prism_band"
        return node

    def prism_frz_on(self, slot: int, band: int, params: dict, lite: bool = False) -> int:
        """A band's smooth Freeze synth (0.10.2a1), started paused and a little after the band
        synths (it sets up its own buffer, like them)."""
        base, _ = self.prism_slot_buses(slot)
        name = "biome_prism_frzl" if lite else "biome_prism_frz"
        args = self._synth_args(name, params)
        node = next(self._node_ids)
        offset = self.PRISM_BAND_GAP_S * (band + 0.5) + self.PRISM_BAND_GAP_S * 8
        self._prism_ready[node] = time.monotonic() + offset
        self.client.send_bundle(self.latency + offset, [
            ("/s_new", name, node, 0, SOURCES_GROUP, "band_in", base + 2 * band,
             "band_out", base + 16 + 2 * band, "frzBus", self.prism_frz_bus(slot, band), *args),
            ("/n_run", node, 0)])
        self._prism_nodes.add(node)
        self._prism_defs[node] = name
        return node

    def prism_frz_set(self, node: int, params: dict) -> None:
        self.prism_band_set(node, params)

    def prism_frz_run(self, node: int, run: bool) -> None:
        self.prism_band_run(node, run)

    def prism_frz_clear(self, slot: int, band: int) -> None:
        """Set a band's Freeze weight to 0 (a paused Freeze synth leaves its last value on the bus)."""
        self.client.send_bundle(self.latency + 0.05, [("/c_set", self.prism_frz_bus(slot, band), 0.0)])

    def _prism_wait(self, node: int) -> float:
        """Seconds until a staggered band synth exists (later messages to it wait that long)."""
        return max(0.0, self._prism_ready.get(node, 0.0) - time.monotonic())

    def prism_band_set(self, node: int, params: dict) -> None:
        if node in self._prism_nodes:
            self.client.send_bundle(self.latency + self._prism_wait(node), [
                ("/n_set", node, *self._synth_args(self._prism_defs.get(node, "biome_prism_band"), params))])

    def prism_band_run(self, node: int, run: bool) -> None:
        if node in self._prism_nodes:
            # a little later than the bundle that made the synth (and paused it): the two
            # arrived within microseconds of each other and the run was lost
            self.client.send_bundle(self.latency + 0.03 + self._prism_wait(node),
                                    [("/n_run", node, 1 if run else 0)])

    def prism_release(self, slot: int, nodes, delay: float) -> None:
        """A PRISM copy has been told to fade out: free its band synths once it has faded and
        give the slot back."""
        for node in nodes:
            if node in self._prism_nodes:
                self._prism_nodes.discard(node)
                self._prism_ready.pop(node, None)
                self._prism_defs.pop(node, None)
                self.client.send_bundle(self.latency + delay, [("/n_free", node)])
        self.client.send_bundle(self.latency + delay + 0.1, [
            ("/c_setn", self.PRISM_FRZ_BUS + 8 * slot, 8, *([0.0] * 8))])
        self._prism_taken[slot] = False
        self._prism_free_at[slot] = time.time() + delay + 0.2

    def synth_release(self, node: int, release: float) -> None:
        """Close the gate: the synth fades over `release` seconds, then frees itself."""
        synthdef = self._synth_defs.pop(node, None)
        if synthdef is None:
            return
        start = self._note_starts.pop(node, 0.0)
        delay = max(self.latency, start + self.MIN_NOTE_S - time.time())
        self.client.send_bundle(delay, [
            ("/n_set", node, *self._synth_args(synthdef, {"release": release}), "gate", 0)])

    def synth_kill(self, node: int, fade_s: float = 0.25) -> None:
        """End a synth (usually one already releasing) quickly without a click."""
        self._synth_defs.pop(node, None)
        self._note_starts.pop(node, None)
        self.client.send_bundle(self.latency, [("/n_set", node, "amp", 0.0)])
        self.client.send_bundle(self.latency + fade_s, [("/n_free", node)])

    # Sample buffers and players (SL-B) -----------------------------------------
    # Buffer numbers are chosen by the control thread's SampleBank. Every command here
    # is asynchronous in scsynth: its result arrives as an event in `sample_events`
    # ("done", command, buffer), ("fail", command, buffer, text) or ("end", node), so the
    # control thread never waits for a disk. Commands: SuperCollider Server Command
    # Reference (/b_allocRead, /b_allocReadChannel, /b_alloc, /b_read, /b_readChannel,
    # /b_close, /b_free); the players are biome_sample_play1/2 (PlayBuf) and
    # biome_sample_stream1/2 (VDiskIn).

    STREAM_FRAMES = 131072          # VDiskIn cue buffer: a power of two, as its help asks
    SAMPLE_SYNTHS = ("biome_sample_play1", "biome_sample_play2",
                     "biome_sample_stream1", "biome_sample_stream2",
                     "biome_trim_loop1", "biome_trim_loop2")          # SP-C: trimming
    SAMPLE_RANGES = {"amp": (0.0, 0.5), "rate": (0.125, 8.0), "pan": (-1.0, 1.0),
                     "loop": (0.0, 1.0), "attack": (0.005, 8.0), "release": (0.02, 10.0),
                     "start": (0.0, 2.0 ** 31), "end": (0.0, 2.0 ** 31)}   # frames (SP-C)

    def buffer_load(self, buf: int, path: str, channels: list | None = None) -> None:
        """Read a whole file into buffer `buf`; `channels` picks file channels (e.g. [0]
        for mono, [0, 1] for the first two), None reads them all."""
        if channels is None:
            self.client.send("/b_allocRead", int(buf), str(path), 0, 0)
        else:
            self.client.send("/b_allocReadChannel", int(buf), str(path), 0, 0,
                             *[int(c) for c in channels])

    def buffer_cue(self, buf: int, path: str, channels: int, file_channels: list | None = None,
                   start: int = 0) -> None:
        """Prepare buffer `buf` to stream a file from disk: allocate a cue buffer and read
        its first part, leaving the file open (DiskIn/VDiskIn help). The server runs
        these in the order sent, so the read follows the allocation."""
        frames = self.STREAM_FRAMES
        self.client.send("/b_alloc", int(buf), frames, int(channels))
        if file_channels is None:
            self.client.send("/b_read", int(buf), str(path), int(start), frames, 0, 1)
        else:
            self.client.send("/b_readChannel", int(buf), str(path), int(start), frames, 0, 1,
                             *[int(c) for c in file_channels])

    def buffer_write(self, buf: int, path: str, sample_format: str, frames: int,
                     start: int) -> None:
        """Write `frames` frames of buffer `buf` from frame `start` to a new WAV file
        (SP-C trimming). Server Command Reference, /b_write: path, header format, sample
        format, number of frames, starting frame, leave file open (0: written and
        closed). ("done", "/b_write", buf) follows when the file is complete."""
        if sample_format not in ("int16", "int24", "float"):
            raise ValueError(sample_format)
        self.client.send("/b_write", int(buf), str(path), "wav", sample_format,
                         int(frames), int(start), 0)

    def buffer_free(self, buf: int, close: bool = False) -> None:
        """Release a buffer; `close` first closes the file a streaming buffer holds open.
        Sent a little after any player stop already scheduled (`latency` + 0.25 s), so a
        buffer is never freed under a player that is still fading out."""
        messages = [("/b_close", int(buf))] if close else []
        messages.append(("/b_free", int(buf)))
        self.client.send_bundle(self.latency + 0.25, messages)

    def sample_on(self, synthdef: str, buf: int, params: dict) -> int:
        """Start a sample player on a loaded buffer, writing to the mix bus."""
        if synthdef not in self.SAMPLE_SYNTHS:
            raise ValueError(f"not a sample player: {synthdef}")
        args = []
        for name, value in params.items():
            low, high = self.SAMPLE_RANGES[name]
            args += [name, clamp(float(value), low, high)]
        node = next(self._node_ids)
        self._sample_nodes.add(node)
        self.client.send_bundle(self.latency, [
            ("/s_new", synthdef, node, 0, SOURCES_GROUP, "out", self.mix_bus, "buf", int(buf),
             *args)])
        return node

    def sample_set(self, node: int, params: dict) -> None:
        """Change a playing sample player (level, pan, rate), clamped; it smooths them."""
        if node in self._sample_nodes:
            args = []
            for name, value in params.items():
                low, high = self.SAMPLE_RANGES[name]
                args += [name, clamp(float(value), low, high)]
            self.client.send_bundle(self.latency, [("/n_set", node, *args)])

    def sample_release(self, node: int, release: float = 0.3) -> None:
        """Fade a sample player out; it frees itself and an ("end", node) event follows."""
        if node in self._sample_nodes:
            low, high = self.SAMPLE_RANGES["release"]
            self.client.send_bundle(self.latency, [
                ("/n_set", node, "release", clamp(float(release), low, high), "gate", 0)])

    def sample_kill(self, node: int, fade_s: float = 0.1) -> None:
        """End a sample player now (quick fade, then free)."""
        if node in self._sample_nodes:
            self.client.send_bundle(self.latency, [("/n_set", node, "amp", 0.0)])
            self.client.send_bundle(self.latency + fade_s, [("/n_free", node)])

    # Stems (0.12.20a1) --------------------------------------------------------------
    # Each lane synth also writes its signal, before the level, mute and solo, to the stem bus of
    # the instrument playing on it, so one instrument's stem stays whole when a scene moves it to
    # another lane or two copies of it overlap during a blend. A stem recorder reads that bus.

    STEM_IDS = ("mycelium", "sediment", "orbital", "resonance", "prism")
    STEM_FRAMES = 131072            # DiskOut buffer for a stem: a power of two, about 2.7 s of cushion
    STEM_BUFFERS = (900, 901, 902, 903, 904)   # above the sample bank's 100-899, below the default 1024

    def stem_bus(self, stem_id: str) -> int:
        return self.stem_bus_base + 2 * self.STEM_IDS.index(stem_id)

    def _stem_out_for(self, lane: int) -> int:
        stem_id = self.lane_stems[lane]
        if self.stems_active and stem_id in self.STEM_IDS:
            return self.stem_bus(stem_id)
        return self.stem_trash_bus

    def _send_lane_stem(self, lane: int) -> None:
        if self.client and self.lane_nodes[lane] is not None:
            self.client.send("/n_set", self.lane_nodes[lane], "stem_out", self._stem_out_for(lane))

    def set_lane_stem(self, lane: int, stem_id: str | None) -> None:
        """Say which instrument is playing on a lane (None: nothing)."""
        if self.lane_stems[lane] == stem_id:
            return
        self.lane_stems[lane] = stem_id
        if self.stems_active:
            self._send_lane_stem(lane)

    def stems_begin(self) -> None:
        """Start filling the stem buses (and forget the last take's peaks)."""
        self.stem_peaks = {}
        self.stems_active = True
        for lane in range(self.LANES):
            self._send_lane_stem(lane)

    def stems_end(self) -> None:
        self.stems_active = False
        for lane in range(self.LANES):
            self._send_lane_stem(lane)

    def _on_stem(self, _address: str, params: list) -> None:
        # /biome/stem: node, reply id (the stem's number), peak left, peak right
        if len(params) >= 4:
            try:
                number = int(params[1])
                self.stem_peaks[number] = max(self.stem_peaks.get(number, 0.0),
                                              abs(float(params[2])), abs(float(params[3])))
            except (TypeError, ValueError):
                pass

    def _stem_record_start(self, stem_id: str, buf: int, path: str, sample_format: str) -> int:
        node = next(self._node_ids)
        start = build_message("/s_new", "biome_stem_rec", node, 3, int(self.fx_node),
                              "in_bus", self.stem_bus(stem_id), "buf", int(buf),
                              "id", self.STEM_IDS.index(stem_id))
        self.client.send("/b_alloc", int(buf), self.STEM_FRAMES, 2)
        self.client.send("/b_write", int(buf), str(path), "wav", sample_format, 0, 0, 1, start)
        return node

    # Recording (SL-D) ------------------------------------------------------------
    # DiskOut help: allocate a power-of-two buffer, open the file with /b_write and
    # "leave file open", run the DiskOut synth, then stop it, /b_close (writes the
    # header) and /b_free. The recorder starts as /b_write's completion message, so it
    # runs only once the file is open.

    RECORD_FRAMES = 262144          # DiskOut buffer: a power of two, as its help asks

    def record_start(self, buf: int, path: str, sample_format: str = "int24",
                     source: str = "input") -> int:
        """Record two channels to a new WAV file. `source` is "input" (line in, after the
        input gain), "mix" (everything BIOME plays, before the master) or "master" (what
        leaves BIOME for the speakers: after the safety master, its volume and mute;
        GIG-A). Returns the recorder's node id."""
        if sample_format not in ("int16", "int24", "float"):
            raise ValueError(sample_format)
        if source.startswith("stem:"):                  # 0.12.20a1: one instrument's stem
            return self._stem_record_start(source[5:], buf, path, sample_format)
        if source not in ("input", "mix", "master"):
            raise ValueError(source)
        node = next(self._node_ids)
        # "master" reads the hardware output bus the master wrote, so its recorder runs
        # right after the master synth (addAction 3 = after); the others keep their place.
        bus = {"input": self.input_bus, "mix": self.mix_bus, "master": 0}[source]
        after = {"input": self.meter_node, "mix": self.fx_node, "master": self.master_node}[source]
        start = build_message("/s_new", "biome_record2", node, 3, int(after),
                              "in_bus", bus, "buf", int(buf))
        self.client.send("/b_alloc", int(buf), self.RECORD_FRAMES, 2)
        self.client.send("/b_write", int(buf), str(path), "wav", sample_format, 0, 0, 1, start)
        return node

    def record_stop(self, node: int, buf: int) -> None:
        """Stop recording; the file's header is written and the buffer freed. A
        ("done", "/b_close", buf) event follows when the file is complete."""
        self.client.send("/n_free", int(node))
        # The recorder's last block reaches the disk on the server's disk thread after
        # the node ends; closing at once could race it and leave an empty file (seen
        # once in ten test runs). Close and free half a second later.
        self.client.send_bundle(self.latency + 0.5, [("/b_close", int(buf)), ("/b_free", int(buf))])

    def _on_done(self, _address: str, params: list) -> None:
        if len(params) >= 2 and str(params[0]).startswith("/b_"):
            buf = int(params[1])
            if self.FOSSIL_BUFFERS[0] <= buf <= self.FOSSIL_BUFFERS[1]:
                self.fossil_events.put(("done", str(params[0]), buf))
                return
            self.sample_events.put(("done", str(params[0]), buf))

    def _on_node_end(self, _address: str, params: list) -> None:
        if params:       # RS-F: a synth that freed itself (silence) is forgotten: later sets are skipped
            self._synth_defs.pop(int(params[0]), None)
            self._note_starts.pop(int(params[0]), None)
        if params and int(params[0]) in self._sample_nodes:
            self._sample_nodes.discard(int(params[0]))
            self.sample_events.put(("end", int(params[0])))

    # SEDIMENT's memory (SD-A, AD-46) ---------------------------------------------
    # One stereo buffer that the line input is written into continuously, round and
    # round (biome_sed_memory: Phasor + BufWr). /b_alloc runs on the server's own thread;
    # the writer starts as its completion message, so it never writes to a buffer that
    # is not there yet (Server Command Reference: /b_alloc's completion message).

    MEMORY_RANGES = {"rec": (0.0, 1.0), "resample": (0.0, 0.7), "src_in": (0.0, 1.0),
                     "src_other": (0.0, 1.0), "other_bus": (0.0, 4095.0)}   # BG-B

    def memory_start(self, buf: int, seconds: float, rec: float = 1.0, resample: float = 0.0,
                     **source) -> int:
        """Allocate the memory (`seconds` long, as two mono buffers: `buf` left and
        `buf - 1` right) and start writing the input into it. Returns the writer's node."""
        rate = self.server.sample_rate or self.config["audio"]["sample_rate"]
        frames = int(round(float(rate) * max(1.0, float(seconds))))
        node = next(self._node_ids)
        start = build_message("/s_new", "biome_sed_memory", node, 3, int(self.meter_node),
                              "in_bus", self.input_bus, "bufl", int(buf), "bufr", int(buf) - 1,
                              "rec", clamp(float(rec), *self.MEMORY_RANGES["rec"]),
                              "fb_bus", self.resample_bus,
                              "resample", clamp(float(resample), *self.MEMORY_RANGES["resample"]),
                              *[x for k, v in source.items() if k in self.MEMORY_RANGES
                                for x in (k, clamp(float(v), *self.MEMORY_RANGES[k]))])
        self.client.send("/b_alloc", int(buf) - 1, frames, 1)
        self.client.send("/b_alloc", int(buf), frames, 1, start)
        self.memory_node = node
        return node

    def memory_set(self, node: int, params: dict) -> None:
        if node == self.memory_node:
            args = []
            for name, value in params.items():
                args += [name, clamp(float(value), *self.MEMORY_RANGES[name])]
            self.client.send("/n_set", int(node), *args)

    def memory_stop(self, node: int, buf: int) -> None:
        """Stop writing and free the memory (the buffer a moment later, so nothing that
        reads it is cut off mid-block)."""
        current = node == self.memory_node
        if current:
            self.memory_node = None
        self.client.send("/n_free", int(node))
        if current or self.memory_node is None:
            self.client.send_bundle(self.latency + 0.25, [("/b_free", int(buf)), ("/b_free", int(buf) - 1)])
        # 0.10.0a12: an old memory ending after a newer one started must not free the buffers the new one writes
        # (both use the same pair): that left SEDIMENT unable to sample after a scene change.

    def memory_frames_per_second(self) -> float:
        return float(self.server.sample_rate or self.config["audio"]["sample_rate"])

    # Fossils (SD-C): a moment copied out of the memory into its own pair of mono buffers
    # (80-95), so the memory can wrap over the original. /b_gen "copy" (Server Command
    # Reference, buffer fill commands: destination frame, source buffer, source frame,
    # frames) runs on the server's own thread after /b_alloc, in the order sent; /b_write
    # then saves each buffer to a file (24-bit WAV) for the sample library and presets.
    # Replies for these buffers go to `fossil_events`, not to the sample bank.

    FOSSIL_BUFFERS = (80, 95)

    def fossil_keep(self, pairs, start: int, frames: int, total: int, paths=None) -> None:
        """Copy `frames` frames from `start` of each (fossil buffer, memory buffer) in
        `pairs`, wrapping at `total`; then write each to its path in `paths` if given."""
        start, frames, total = int(start) % int(total), int(frames), int(total)
        for i, (dst, src) in enumerate(pairs):
            self._check_fossil(dst)
            self.client.send("/b_alloc", int(dst), frames, 1)
            first = min(frames, total - start)
            self.client.send("/b_gen", int(dst), "copy", 0, int(src), start, first)
            if first < frames:
                self.client.send("/b_gen", int(dst), "copy", first, int(src), 0, frames - first)
            if paths:
                self.client.send("/b_write", int(dst), str(paths[i]), "wav", "int24", -1, 0, 0)

    def fossil_load(self, bufl: int, bufr: int, path: str, channels: int) -> None:
        """Read a fossil (or any sound) file into a pair of mono buffers."""
        self._check_fossil(bufl)
        self._check_fossil(bufr)
        self.client.send("/b_allocReadChannel", int(bufl), str(path), 0, 0, 0)
        self.client.send("/b_allocReadChannel", int(bufr), str(path), 0, 0,
                         1 if channels > 1 else 0)

    def fossil_free(self, bufl: int, bufr: int) -> None:
        """Free a fossil's buffers, after any layer reading them has had time to fade."""
        self._check_fossil(bufl)
        self._check_fossil(bufr)
        self.client.send_bundle(self.latency + 0.25, [("/b_free", int(bufl)), ("/b_free", int(bufr))])

    def _check_fossil(self, buf: int) -> None:
        if not self.FOSSIL_BUFFERS[0] <= int(buf) <= self.FOSSIL_BUFFERS[1]:
            raise ValueError(f"not a fossil buffer: {buf}")

    def _on_memory(self, _address: str, params: list) -> None:
        # SendReply params: node id, reply id, then write position, peak, brightness.
        if len(params) >= 5 and self.memory_node is not None and int(params[0]) == self.memory_node:
            self.memory_events.put((float(params[2]), float(params[3]), float(params[4]),
                                    time.monotonic()))

    def _on_prism(self, _address: str, params: list) -> None:
        # SendReply params: node id, reply id, then 8 source and 8 output band levels.
        if len(params) >= 18:
            self.prism_levels = tuple(max(0.0, min(1.0, float(v))) for v in params[2:18])
            self.prism_time = time.monotonic()

    # Replies from scsynth --------------------------------------------------

    def _on_input_level(self, _address: str, params: list) -> None:
        # SendReply params: node id, reply id, then the values.
        self.input_levels = [float(v) for v in params[2:4]]

    def _on_output_level(self, _address: str, params: list) -> None:
        self.output_levels = [float(v) for v in params[2:4]]

    def request_status(self) -> None:
        """Ask scsynth for its load; the reply arrives later (no waiting)."""
        if self.client:
            try:
                self.client.send("/status")
            except OSError:
                pass

    def _on_status(self, _address: str, params: list) -> None:
        if len(params) >= 7:
            self.synth_count = int(params[2])
            self.dsp_avg, self.dsp_peak = float(params[5]), float(params[6])
            self.status_time = time.monotonic()

    def _on_fail(self, _address: str, params: list) -> None:
        if params and str(params[0]).startswith("/b_"):
            # A buffer command that failed (a missing or unreadable file): the sample
            # bank reports it on screen. Not an engine failure.
            buf = next((int(p) for p in params[2:] if isinstance(p, int)), -1)
            if self.FOSSIL_BUFFERS[0] <= buf <= self.FOSSIL_BUFFERS[1]:
                self.fossil_events.put(("fail", str(params[0]), buf,
                                        str(params[1]) if len(params) > 1 else ""))
                return
            self.sample_events.put(("fail", str(params[0]), buf,
                                    str(params[1]) if len(params) > 1 else ""))
            return
        if params and str(params[0]) == "/n_set" and "not found" in " ".join(str(p) for p in params):
            self.late_sets += 1       # RS-F: a set that crossed a synth freeing itself: harmless
            return
        self.failures.append(" ".join(str(p) for p in params))


class LaneEngine:
    """One instrument's view of the engine (BG-A, AD-49). Every method and value is the
    engine's own, except `mix_bus`: an instrument's synths, sample players and grains
    write to its lane bus, so its level can change as a whole (in front: 1; in the
    background: the Bed level) without touching each synth. Anything set on the view is
    set on the engine itself."""

    def __init__(self, engine: AudioEngine, index: int):
        object.__setattr__(self, "_engine", engine)
        object.__setattr__(self, "lane_index", index)

    @property
    def mix_bus(self) -> int:
        return self._engine.lane_buses[self.lane_index]

    def __getattr__(self, name):
        engine = object.__getattribute__(self, "_engine")
        for klass in type(engine).__mro__:
            if name in klass.__dict__:
                attr = klass.__dict__[name]
                if isinstance(attr, types.FunctionType):
                    return types.MethodType(attr, self)     # runs with this view's mix_bus
                if isinstance(attr, property):
                    return attr.fget(self)
                break
        return getattr(engine, name)

    def __setattr__(self, name, value):
        setattr(self._engine, name, value)
