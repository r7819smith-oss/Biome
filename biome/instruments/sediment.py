"""SEDIMENT: audio memory and erosion (Stage 3; DESIGN_SPEC.md §7.2; ARCHITECTURE.md AD-46).

Plan agreed by Roy on 2026-12-04 ("Yes and happy with you suggestions"), proposal doc
"SEDIMENT: stage proposal". SEDIMENT keeps listening to the line input and holds the
last two minutes as layers of earth; the Launchpad grid is a map of that past.

SD-A (this milestone): the memory and the map. The audio server writes the input into
a 120-second stereo buffer that wraps round (biome_sed_memory) and reports four times a
second how loud and how bright the last quarter second was. Here those reports become
the grid:

- the top row is the newest stretch, each row below is older; across a row the oldest
  pad is on the left, so sound enters at the top right and settles down the grid;
- a pad's brightness is the loudest moment in its slice, its colour goes from earth
  (dark, low sound) to ochre (bright sound); silence is dark.

SD-B: playing. Press a pad and that moment comes back as a grain cloud (biome_sed_layer)
on one of four layers, each with its own colour, knobs (Launch Control strips 1-4:
speed, grain size, scatter) and fader. Velocity sets how loud it enters, pressure makes
it denser and more present, release fades it over the Release time. A pressed pad locks
on to its moment: the light follows that sound down the grid as it ages, and the sound
stays the same. A fifth press takes over the quietest layer. The newest half second is
never played, so a sound cannot instantly record itself again. Fossils, loops between
two pads and the left column come in SD-C. Which input is
recorded is chosen on the System page ("Sound in"), the UMC22 or the Mac's own line in.

SD-C: fossils and loops (sediment_fossils.py). Shift + pad keeps that moment as a fossil
that is never recorded over; the row under the grid holds eight, lit gold, and plays
them like pads (Shift or Clear + a fossil forgets it). Hold one pad and press another
in the same row: that layer loops the stretch between them. The left column: Clear
(hold + pad stops the layer there), Latch (pads keep playing after release until pressed
again), Reverse (the next presses play backwards), Loop length (free, 1, 2 or 4 beats at
the Tempo) and Hold still (the map stops moving so a sound can be found; recording
carries on underneath). Fossils are saved in presets, as files in the sample library.

SD-D: shaping. Strip 5: Erosion (older moments wear: grains drop out, the sound darkens
and crumbles, the older pad rows dim), Resample (what the layers play is written back
into the memory, bounded) and Saturation. Layout 2 (Roy, 2026-12-05: each effect above
its fader): strip 6 Delay time, Delay feedback, Movement; strip 7 Reverb size,
Diffusion, Pitch drift; faders 6 and 7 the delay and reverb sends; Tempo on track ◄ ►.
A Launch Control Shift layer (hold, or tap to latch) gives each layer strip Direction,
Tone and Width. The upper buttons 1-4 mute a layer, the lower ones latch it.
"""

from __future__ import annotations

import collections
import math
from types import SimpleNamespace

from dataclasses import dataclass

from ..core.parameters import Parameter
from .base import Instrument
from .sediment_fossils import (FOLDER, FOSSIL_EMPTY, FOSSIL_GOLD, FOSSILS, Fossil, Joiner,
                               buffers, parts_folder)

MEMORY_BUFFER = 98             # left; 97 right. Below the recorder's 99 and the samples
LAYERS = 4                     # spec §7.2 minimum viable version: four playback layers
LAYER_COLOURS = ((64, 200, 190), (236, 96, 128), (150, 120, 245), (150, 225, 90))  # 0-255
NEWEST_S = 0.5                 # the newest stretch never played (no instant feedback)
LAYER_AMP = 0.12               # a layer's level at full fader, velocity and pressure
FRAGMENT_S = (0.5, 2.0)        # 0.11.6a1: a replayed fragment's length (Remembering)
FRAGMENT_LEVEL = 0.4           # its level, of a layer's at full fader
FRAGMENT_ATTACK_S, FRAGMENT_RELEASE_S = 0.35, 0.9
MAX_FRAGMENTS = 2              # at once
MEMORY_S = 120.0               # the memory's full length (spec §7.2: about 120 seconds)
REPORTS_PER_S = 4              # biome_sed_memory's report_rate
ROWS = COLS = 8
WAVE_COLS = 48                 # SD-E: the picture's waveform columns per band
QUIET_DB, LOUD_DB = -54.0, -6.0  # the pad brightness scale
EARTH = (60, 34, 16)           # 0-255: dark, low sound
OCHRE = (236, 170, 64)         # 0-255: bright sound
MIN_LIT = 0.12                 # any sound above QUIET_DB lights at least this much
LOOP_BEATS = (0, 1, 2, 4, 8, 0.5, 0.25)   # Loop length: free (the pad's own stretch), or beats (SD-L2)
FOSSIL_VELOCITY = 0.8          # a fossil button has no velocity
MAX_FOSSIL_S = 30.0            # a fossil (for example a long loop) keeps at most this much
SOURCES = ("Input", "Other instrument", "Both")   # BG-B: Memory source
MAX_FADING = 8                 # released layers fading out at once; more cuts the oldest short
FLASH_S = 0.8                  # a newly kept fossil's button flashes white this long
SHIFT_TAP_S = 0.5              # a Launch Control Shift press this short, alone, latches layer 2
KNOB_LAYER = False            # 0.10.6a1: no Shift knob layer on the Launch Control (sparse layout); True brings it back
ERODE_EVERY_S = 1.0            # how often a playing layer's wear is brought up to date
MIN_DIRECTION = 0.25           # Direction never quite stops (a frozen grain would hum)
#: Launch Control Shift layer (SD-D): each knob's second meaning.
SECOND = {"speed": "direction", "size": "tone", "scatter": "width"}   # strips 1-4 only
TEMPO_STEP, TEMPO_STEP_SHIFT = 1.0, 10.0   # bpm per track ◄ ► press
# SD-L1 (proposal /depth/sediment-sample-handling.md): loop handles and Hold this loop
NUDGE, NUDGE_FINE = 0.08, 0.02  # a handle moves by this much of the loop (Shift: the smaller)
MIN_NUDGE_S = 0.05             # but never by less than this
MIN_LOOP_S = 0.25              # a nudged loop never gets shorter (a tiny loop buzzes into a whine)
EDGE_GAP_S = 1.0               # an older handle stops this far short of the memory's wrap point
GLIDE_TAU_S = 0.3              # a handle edit glides: 95% of the way in about 0.9 s
GLIDE_SEND_S = 0.05            # and is sent to the server at most this often
LATCH_DEFAULT = True           # Roy 2026-12-18: pads keep playing until pressed again, from the start
RESTORE_WAIT_S = 6.0           # a scene waits this long for its fossils to load before dropping a layer
HOLD_SWITCH_S = 0.4            # the copy is made on the server first; then the layer moves onto it
#: Launchpad Pro: with Shift held and a loop playing, the arrow buttons and OK edit it.
SHIFT_ARROWS = {"nav_left": "start_earlier", "nav_right": "start_later",
                "nav_up": "end_later", "nav_down": "end_earlier", "ok": "hold_loop"}
LOOP_MODES = ("forward", "ping-pong", "wander")
MODE_TEXT = ("the play point runs through the loop and starts again",
             "the play point goes to the end and back, with no seam",
             "the play point wanders about the loop on slow noise")
LOOP_EDITS = ("start_earlier", "start_later", "end_earlier", "end_later", "hold_loop")
SHAPING = ("sediment.erosion", "sediment.resample", "sediment.movement", "sediment.drift",
           "sediment.saturation", "sediment.diffusion")


def level_of(peak: float) -> float:
    """0-1 brightness for a peak amplitude, on a decibel scale."""
    if peak <= 0:
        return 0.0
    db = 20 * math.log10(peak)
    if db <= QUIET_DB:
        return 0.0
    return min(1.0, MIN_LIT + (1 - MIN_LIT) * (db - QUIET_DB) / (LOUD_DB - QUIET_DB))


def colour_of(level: float, bright: float) -> tuple:
    """RGB 0-255 for a slice: earth to ochre by brightness, scaled by level."""
    b = max(0.0, min(1.0, bright))
    base = [e + (o - e) * b for e, o in zip(EARTH, OCHRE)]
    return tuple(int(round(c * level)) for c in base)


@dataclass
class Layer:
    index: int                 # 0-3: colour, knobs and fader
    node: int | None
    pad: tuple                 # (device, x, y) that holds it
    ago: float                 # how old the moment was when pressed (seconds)
    at: float                  # when it was pressed (clock)
    span_s: float              # the moment's length
    velocity: float            # 0-1
    pressure: float = 0.0      # 0-1
    fossil: int | None = None  # the fossil slot it plays, or None for the memory
    reverse: bool = False
    end: tuple | None = None   # the second pad of a loop between two pads (SD-C)
    latched: bool = False      # SD-D: the Launch Control's lower button keeps it playing
    # SD-L1: loop handles and Hold this loop
    cur_start: float = 0.0     # the start last sent, unwrapped (fraction of the buffer it reads)
    cur_span: float = 0.0      # the span last sent (fraction of that buffer)
    goal: tuple | None = None  # (start, span) a handle edit is gliding towards
    hold_slot: int | None = None   # the fossil slot Hold this loop copied the loop into
    hold_at: float = 0.0       # when to switch the layer over to that copy
    held: bool = False         # the layer now reads the copy, not the memory
    kept: int | None = None    # a fossil Shift kept from this layer, if its loop is unchanged
    mode: int = 0              # SD-L3: 0 forward, 1 ping-pong, 2 wander (how the play point moves)
    hold_lead: float = 0.0     # seconds of the sound before the loop's start kept in the copy (crossfade)


class Sediment(Instrument):
    dsp_cost = 4.0       # 0.10.0: % of the Mac mini one more copy adds (Roy: five instruments, PRISM 18%, about 26% in all)
    level_trim_db = 4.0      # 0.10.0: evened out against MYCELIUM when several instruments play
    id = "sediment"
    name = "SEDIMENT"
    concept = "Audio memory and erosion"
    palette = ((184, 138, 64), (140, 128, 116))          # ochre, warm grey (spec §8)
    sounding_word = "layer"
    #: SD-D: the shared reverb and delay, sends at zero until turned up (faders 6 and 7).
    effects = {"fx.reverb": 0.0, "fx.delay": 0.0, "fx.reverb_size": 0.7,
               "fx.delay_time": 0.5, "fx.delay_feedback": 0.35}

    #: BG-B: where the memory listens is a setup choice, so a preset leaves it as it is
    not_in_presets = ("sediment.source", "sediment.snap")

    def __init__(self, host):
        super().__init__(host)
        self.node: int | None = None
        self._fragments: list = []       # 0.11.6a1: (node, ends at) of Remembering's replayed fragments
        self.reports: collections.deque = collections.deque(
            maxlen=int(MEMORY_S * REPORTS_PER_S) + REPORTS_PER_S)
        self.slices = [(0.0, 0.0)] * (ROWS * COLS)        # (level, bright), row by row
        self.wave = ((0.0,) * WAVE_COLS,) * ROWS             # SD-E: finer, for the picture
        self._started_at: float | None = None
        self._active = False
        self.layers: dict[int, Layer] = {}             # by layer index
        self._fading: collections.deque = collections.deque()  # (node, fades until), oldest first
        self._frame: tuple | None = None               # (write frame, clock when reported)
        self.fossils: dict[int, Fossil] = {}           # by slot (SD-C)
        self.modifier = False                          # Shift (Pro MK3 top-left) held
        self.clearing = False                          # Clear held
        self.latch = LATCH_DEFAULT                     # 0.10.3a12 (Roy): Latch starts on; the button turns it off
        self.reverse = False
        self.loop_beats = 0
        self.still: float | None = None                # Hold still: when the map stopped
        self._held: set = set()                        # pads and fossil buttons held now
        self._joiner = Joiner()
        self._reload = False                           # fossils to read back into the server
        self._flash: dict[int, float] = {}             # slot: flash until (just kept)
        self.muted: set = set()                        # SD-D: layer indices muted
        self.shift = False                             # Launch Control Shift held
        self.layer2 = False                            # its knob layer latched by a tap
        self._shift_down: float | None = None
        self._shift_used = False
        self._eroded_at = 0.0
        self._shift_told = False                       # the Shift hint is logged once
        self._restore: list = []                       # SD-L4: layers a scene is bringing back
        self._restore_until = 0.0
        self.morph_armed = False                       # SD-L4: Shift + Latch, then a pad
        self.default_mode = 0                          # SD-L3: new loops start in the last mode chosen
        self.edit_layer: int | None = None             # chosen with Shift + Clear; None = newest
        self._mod_used = False                         # Shift did something else while held
        self._glide_at = 0.0                           # SD-L1: when handle glides were last sent

    # Description --------------------------------------------------------------

    @classmethod
    def parameters(cls) -> list:
        out = []
        for n in range(1, LAYERS + 1):
            out += [Parameter(f"sediment.speed_{n}", f"Layer {n} speed", 0.25, 2.0, 1.0,
                              curve="exp", unit="x"),
                    Parameter(f"sediment.size_{n}", f"Layer {n} grain size", 0.02, 1.0, 0.15,
                              curve="exp", unit="s"),
                    Parameter(f"sediment.scatter_{n}", f"Layer {n} scatter", 0.0, 1.0, 0.2),
                    Parameter(f"sediment.level_{n}", f"Layer {n} level", 0.0, 1.0, 0.8),
                    Parameter(f"sediment.direction_{n}", f"Layer {n} direction", -1.0, 1.0, 1.0),
                    Parameter(f"sediment.tone_{n}", f"Layer {n} tone", 0.0, 1.0, 0.5),
                    Parameter(f"sediment.width_{n}", f"Layer {n} width", 0.0, 1.0, 1.0)]
        return out + [
            Parameter("sediment.memory_in", "Memory in", 0.0, 1.0, 1.0),
            # BG-B: what the memory records: the input, the other instrument playing
            # (MYCELIUM in the background, for example), or both
            Parameter("sediment.source", "Memory source", 0.0, 2.0, 0.0, step=1.0,
                      labels=SOURCES),
            Parameter("sediment.length", "Memory length", 30.0, MEMORY_S, MEMORY_S,
                      unit="s", step=15.0),
            Parameter("sediment.release", "Release", 0.05, 8.0, 1.5, curve="exp", unit="s"),
            Parameter("sediment.fossil_level", "Fossil level", 0.0, 1.0, 0.8),
            Parameter("sediment.tempo", "Tempo", 40.0, 200.0, 90.0, unit="bpm", step=1.0),
            # SD-L2: the seam of a loop blends into the sound just before its start; Snap puts
            # handle steps and Half/Double on quarter beats of the Tempo
            Parameter("sediment.crossfade", "Loop crossfade", 0.0, 0.5, 0.2),
            # SD-L3: how fast the play point travels through a loop (the pitch stays), and a
            # slow wandering of the read position inside it
            Parameter("sediment.loop_speed", "Loop speed", 0.02, 2.0, 1.0, curve="exp", unit="x"),
            Parameter("sediment.loop_drift", "Loop drift", 0.0, 1.0, 0.0),
            Parameter("sediment.morph_time", "Morph time", 1.0, 5.0, 3.0, curve="exp", unit="s"),
            Parameter("sediment.snap", "Snap to tempo", 0.0, 1.0, 0.0, step=1.0, labels=("Off", "On")),
            Parameter("sediment.erosion", "Erosion", 0.0, 1.0, 0.0),
            Parameter("sediment.resample", "Resample", 0.0, 0.7, 0.0),
            Parameter("sediment.movement", "Movement", 0.0, 1.0, 0.0),
            Parameter("sediment.drift", "Pitch drift", 0.0, 1.0, 0.0),
            Parameter("sediment.saturation", "Saturation", 0.0, 1.0, 0.0),
            Parameter("sediment.diffusion", "Diffusion", 0.0, 1.0, 0.0),
        ]

    @classmethod
    def describe_controls(cls, mapping: dict) -> str:
        return ("SEDIMENT: the pads show the last two minutes of the input, newest at the "
                "top right. Press a pad to bring that moment back; hold and press harder "
                "for more. Shift + pad keeps a fossil; the row under the grid plays them.")

    def control_groups(self) -> tuple:
        groups = [("Memory", None, ("sediment.memory_in", "sediment.source", "sediment.length",
                                    "sediment.release",
                                    "sediment.fossil_level", "sediment.tempo"))]
        groups.append(("Shaping", None, SHAPING))
        groups.append(("Loops", None, ("sediment.crossfade", "sediment.loop_speed",
                                       "sediment.loop_drift", "sediment.morph_time", "sediment.snap")))
        for n in range(1, LAYERS + 1):
            groups.append((f"Layer {n}", LAYER_COLOURS[n - 1],
                           tuple(f"sediment.{k}_{n}" for k in ("level", "speed", "size", "scatter",
                                                                "direction", "tone", "width"))))
        groups.append(("Space", None, ("fx.reverb", "fx.reverb_size", "fx.delay",
                                       "fx.delay_time", "fx.delay_feedback")))
        return tuple(groups)

    def control_species(self, pid: str) -> int | None:
        tail = pid.rsplit("_", 1)[-1]
        return int(tail) - 1 if pid.startswith("sediment.") and tail.isdigit() else None

    # Life cycle ---------------------------------------------------------------

    def play_fragment(self, strength: float, velocity: float, rng) -> bool:
        """0.11.6a1 (Remembering): one soft fragment of the memory, from anywhere in it, 0.5 to 2 s long, fading in and
        out. It is not a layer: it takes no layer button, moves no selection and edits none of your loops. At most
        MAX_FRAGMENTS at once; returns False if it could not play."""
        if self.node is None or self._frame is None or self.engine is None or not self._active:
            return False
        now = self.clock()
        self._fragments = [f for f in self._fragments if f[1] > now]
        if len(self._fragments) >= MAX_FRAGMENTS:
            return False
        filled = min(MEMORY_S, len(self.reports) / REPORTS_PER_S)
        lo, hi = FRAGMENT_S
        span = rng.uniform(lo, hi)
        if filled < NEWEST_S + span + 1.0:
            return False                      # not enough kept yet
        ago = rng.uniform(NEWEST_S, filled - span - 0.5)      # anywhere in what has been kept
        sr, frames = self._sr(), self._memory_frames()
        start = ((self._now_frame() - (ago + span) * sr) / frames) % 1.0
        layer = Layer(0, None, ("remember", 0, 0), ago, now, span, velocity)
        args = self._layer_args(layer)
        args.update({"speed": 1.0, "dir": 1.0, "mode": 0, "scatter": 0.05, "erode": 0.0,
                     "amp": LAYER_AMP * FRAGMENT_LEVEL * (0.4 + 0.6 * strength) * (0.5 + 0.5 * velocity),
                     "bufl": MEMORY_BUFFER, "bufr": MEMORY_BUFFER - 1, "start": start, "span": span * sr / frames,
                     "pan": rng.uniform(-0.5, 0.5), "attack": FRAGMENT_ATTACK_S, "release": FRAGMENT_RELEASE_S})
        node = self.engine.synth_on("biome_sed_layer", args)
        self._fragments.append((node, now + span))
        return True

    def _end_fragments(self, now: float, everything: bool = False) -> None:
        keep = []
        for node, end in self._fragments:
            if everything or end <= now:
                if self.engine is not None:
                    self.engine.synth_release(node, FRAGMENT_RELEASE_S)
            else:
                keep.append((node, end))
        self._fragments = keep

    def activate(self) -> None:
        self._active = True
        self._reload = True                  # fossils freed on the last switch come back
        self._start_memory()

    def deactivate(self) -> None:
        self._active = False
        self._end_fragments(self.clock(), everything=True)
        self.release_all()
        self.modifier = self.clearing = False
        self._held.clear()

    def release_resources(self) -> None:
        self._stop_memory()
        e = self.engine
        for fossil in self.fossils.values():
            if e is not None and hasattr(e, "fossil_free"):
                try:
                    e.fossil_free(*fossil.bufs)
                except OSError:
                    pass

    def engine_replaced(self) -> None:
        self.node = None                     # the new server has no memory: start again
        self.reports.clear()
        self.layers.clear()                  # their synths went with the old server
        self._fragments = []
        self._fading.clear()                 # so did the fading ones: never cut a new node
        self._frame = None
        self._reload = True                  # and the fossils' buffers went too

    def reset(self) -> None:
        self.reports.clear()
        self._refresh()

    def _can_record(self) -> bool:
        e = self.engine
        return e is not None and hasattr(e, "memory_start") and \
            getattr(e, "meter_node", None) is not None

    def _start_memory(self) -> None:
        if self.node is not None or not self._active or not self._can_record():
            return
        state, source = self._source()
        self.node = self.engine.memory_start(MEMORY_BUFFER, MEMORY_S,
                                             self.params.value("sediment.memory_in"),
                                             resample=self.params.value("sediment.resample"),
                                             **source)
        self._source_sent = state            # (in the start: a set could arrive too early)
        self._started_at = self.clock()
        self.reports.clear()
        self.log("SEDIMENT is listening: the last two minutes of the input show on the pads.")

    def _other_bus(self):
        find = getattr(self.host, "other_bus", None)
        return find(self.host) if callable(find) else None

    def _source(self) -> tuple:
        choice = int(self.params.value("sediment.source"))
        bus = self._other_bus() if choice else None
        args = {"src_in": 1.0 if choice in (0, 2) else 0.0,
                "src_other": 1.0 if choice in (1, 2) and bus is not None else 0.0}
        if bus is not None:
            args["other_bus"] = bus
        return (choice, bus), args

    def _send_source(self) -> None:
        """BG-B: tell the memory what to record. Checked on every pass, because the
        other instrument can start, stop or change place at any time."""
        if self.node is None or self.engine is None:
            return
        state, args = self._source()
        if state == getattr(self, "_source_sent", None):
            return
        self._source_sent = state
        self.engine.memory_set(self.node, args)
        choice, bus = state
        if choice and bus is None:
            self.log("Memory source: no other instrument is playing, so only "
                     + ("the input is recorded." if choice == 2 else "silence is recorded."))

    def _stop_memory(self) -> None:
        if self.node is not None and self.engine is not None and hasattr(self.engine, "memory_stop"):
            try:
                self.engine.memory_stop(self.node, MEMORY_BUFFER)
            except OSError:
                pass
        self.node = None

    # Regular work -------------------------------------------------------------

    def update(self, now: float) -> None:
        if self.node is None:
            self._start_memory()             # after an audio restart, or audio came back
        else:
            self._send_source()
        if self._reload and self._active and self._can_record():
            self._reload_fossils()
        self._fossil_events()
        if self._fragments:
            self._end_fragments(now)
        self._glide_and_hold(now)
        if self._restore and self._active and self._can_record():
            self._restore_layers(now)
        if self.layers and now - self._eroded_at >= ERODE_EVERY_S:
            self._eroded_at = now                # older and older: wear follows (SD-D)
            if self.params.value("sediment.erosion") > 0:
                for layer in self.layers.values():
                    if layer.fossil is None:
                        self.engine.synth_set(layer.node, {"erode": self._erode(layer)})
        e = self.engine
        events = getattr(e, "memory_events", None) if e is not None else None
        fresh = False
        while events is not None and not events.empty():
            frame, peak, bright, _at = events.get_nowait()
            self.reports.append((peak, bright))
            self._frame = (frame, now)
            fresh = True
        if fresh and self.still is None:
            self._refresh()

    def _refresh(self) -> None:
        """Group the reports into the 64 pads. Report i from the end is i quarter seconds
        old; Memory length spreads the grid over 30-120 s. Not while Hold still is on."""
        if self.still is not None:
            return
        length = self.params.value("sediment.length")
        per_row = length / ROWS
        per_pad = per_row / COLS
        n = len(self.reports)
        out = []
        for y in range(ROWS):
            for x in range(COLS):
                newest = y * per_row + (COLS - 1 - x) * per_pad        # seconds ago
                a = int(newest * REPORTS_PER_S)
                b = max(a + 1, int((newest + per_pad) * REPORTS_PER_S))
                window = [self.reports[n - 1 - i] for i in range(a, min(b, n))]
                if not window:
                    out.append((0.0, 0.0))
                    continue
                peak = max(p for p, _ in window)
                loud = [(p, br) for p, br in window if p > 0]
                bright = (sum(p * br for p, br in loud) / sum(p for p, _ in loud)) if loud else 0.0
                out.append((level_of(peak), bright))
        self.slices = out
        # SD-E: the picture's waveform, WAVE_COLS columns a band, oldest at the left
        per_col = per_row / WAVE_COLS
        wave = []
        for y in range(ROWS):
            row = []
            for c in range(WAVE_COLS):
                newest = y * per_row + (WAVE_COLS - 1 - c) * per_col
                a = int(newest * REPORTS_PER_S)
                b = max(a + 1, int((newest + per_col) * REPORTS_PER_S))
                peak = max((self.reports[n - 1 - i][0] for i in range(a, min(b, n))), default=0.0)
                row.append(round(level_of(peak), 3))
            wave.append(tuple(row))
        self.wave = tuple(wave)

    def parameter_changed(self, pid: str) -> None:
        if pid.startswith(("sediment.speed_", "sediment.size_", "sediment.scatter_",
                           "sediment.level_", "sediment.direction_", "sediment.tone_",
                           "sediment.width_")):
            n = int(pid.rsplit("_", 1)[1]) - 1
            layer = self.layers.get(n)
            if layer is not None:
                self.engine.synth_set(layer.node, self._layer_args(layer))
        elif pid == "sediment.resample" and self.node is not None and self.engine is not None:
            self.engine.memory_set(self.node, {"resample": self.params.value(pid)})
        elif pid in SHAPING or pid in ("sediment.crossfade", "sediment.loop_speed",
                                        "sediment.loop_drift"):
            for layer in self.layers.values():
                self.engine.synth_set(layer.node, self._layer_args(layer))
        elif pid == "sediment.fossil_level":
            for layer in self.layers.values():
                if layer.fossil is not None:
                    self.engine.synth_set(layer.node, self._layer_args(layer))
        elif pid == "sediment.source":
            self._send_source()
        elif pid == "sediment.memory_in" and self.node is not None and self.engine is not None:
            self.engine.memory_set(self.node, {"rec": self.params.value(pid)})
        elif pid == "sediment.length":
            self._refresh()

    # Playing (SD-B, SD-C) -------------------------------------------------------

    def _pad_slice(self, x: int, y: int) -> tuple:
        """(seconds ago of the pad's newest edge, its length) for the current length.
        With Hold still on, the map shows the moment it stopped, so a pad is that much
        older now."""
        length = self.params.value("sediment.length")
        per_pad = length / ROWS / COLS
        ago = y * length / ROWS + (COLS - 1 - x) * per_pad
        if self.still is not None:
            ago += self.clock() - self.still
        return ago, per_pad

    def _sr(self) -> float:
        e = self.engine
        return float(e.memory_frames_per_second()) if hasattr(e, "memory_frames_per_second") else 48000.0

    def _now_frame(self) -> float:
        frame, at = self._frame
        return frame + (self.clock() - at) * self._sr()

    def _memory_frames(self) -> int:
        return int(round(MEMORY_S * self._sr()))          # as AudioEngine.memory_start

    def _loop_s(self) -> float:
        """Loop length in seconds, or 0 for free."""
        if not self.loop_beats:
            return 0.0
        return self.loop_beats * 60.0 / self.params.value("sediment.tempo")

    def _layer_args(self, layer: Layer) -> dict:
        n = layer.index + 1
        v = self.params.value
        p = layer.pressure
        amp = LAYER_AMP * v(f"sediment.level_{n}") * (0.3 + 0.7 * layer.velocity) * (0.75 + 0.25 * p)
        if layer.fossil is not None:
            amp *= v("sediment.fossil_level")
        if layer.index in self.muted:
            amp = 0.0
        d = v(f"sediment.direction_{n}")
        d = math.copysign(max(MIN_DIRECTION, abs(d)), d if d != 0 else 1.0)
        return {"speed": v(f"sediment.speed_{n}"), "grain": v(f"sediment.size_{n}"),
                "scatter": v(f"sediment.scatter_{n}"), "density": 8 + 28 * p, "amp": amp,
                "dir": -d if layer.reverse else d, "tone": v(f"sediment.tone_{n}"),
                "width": v(f"sediment.width_{n}"), "erode": self._erode(layer),
                "move": v("sediment.movement"), "drift": v("sediment.drift"),
                "sat": v("sediment.saturation"), "diffuse": v("sediment.diffusion"),
                "xfade": v("sediment.crossfade"), "mode": layer.mode,
                "tspeed": v("sediment.loop_speed"), "ldrift": v("sediment.loop_drift")}

    def _erode(self, layer: Layer) -> float:
        """How worn a layer's moment is: Erosion times its age over Memory length.
        Fossils are preserved: never worn."""
        if layer.fossil is not None:
            return 0.0
        age = layer.ago + (self.clock() - layer.at)
        return self.params.value("sediment.erosion") * min(1.0, age / self.params.value("sediment.length"))

    def handle_pad(self, event) -> None:
        if event.x is None or event.y is None:
            return
        key = (event.device, event.x, event.y)
        if event.kind == "press":
            self._held.add(key)
            velocity = max(1, event.value) / 127
            if self.modifier:
                self._mod_used = True
                self._keep_fossil(event.x, event.y)
            elif self.clearing:
                self._clear_pad(key, event.x, event.y)
            elif self.latch and self._layer_at(key) is not None:
                self._release(self._layer_at(key))          # latched: press again to stop
            else:
                held = [l for l in self.layers.values() if l.fossil is None and l.end is None
                        and l.pad != key and l.pad in self._held and l.pad[0] == event.device
                        and l.pad[2] == event.y]
                if held:
                    self._loop(max(held, key=lambda l: l.at), key, event.x, event.y)
                elif self.morph_armed:
                    self.morph_armed = False
                    target = self._target()
                    if target is None:
                        self.log("Morph cancelled: nothing is playing to morph.")
                    else:
                        self._press(key, event.x, event.y, velocity, morph=target)
                else:
                    self._press(key, event.x, event.y, velocity)
        elif event.kind == "release":
            self._held.discard(key)
            if not self.latch:
                for layer in list(self.layers.values()):
                    if layer.pad == key and not layer.latched:
                        self._release(layer)

    def _layer_at(self, key) -> Layer | None:
        return next((l for l in self.layers.values() if l.pad == key), None)

    def _take_layer(self) -> int:
        free = [i for i in range(LAYERS) if i not in self.layers]
        if free:
            return free[0]
        quietest = min(self.layers.values(), key=lambda l: (   # a fifth press: the quietest
            self.params.value(f"sediment.level_{l.index + 1}") * l.velocity, -l.at))
        self._release(quietest, quick=True)
        return quietest.index

    def _press(self, key: tuple, x: int, y: int, velocity: float, morph: Layer | None = None) -> None:
        if self.node is None or self._frame is None:
            return                            # nothing recorded yet
        ago, span = self._pad_slice(x, y)
        ago = max(ago, NEWEST_S)
        filled = len(self.reports) / REPORTS_PER_S
        if ago >= filled or ago + span > MEMORY_S:
            return                            # nothing recorded that long ago (yet, or now)
        loop = self._loop_s()
        if loop:                              # Loop length: from the pad's older edge on
            oldest = ago + span
            span = max(0.05, min(loop, oldest - NEWEST_S))
            ago = oldest - span
        sr = self._sr()
        frames = self._memory_frames()
        start = ((self._now_frame() - (ago + span) * sr) / frames) % 1.0
        if morph is not None:                 # SD-L4 Morph: the new moment takes the old one's place
            self._morph_into(morph, key, ago, span, velocity, start, span * sr / frames)
            return
        index = self._take_layer()
        layer = Layer(index, None, key, ago, self.clock(), span, velocity, reverse=self.reverse)
        self._start(layer, MEMORY_BUFFER, MEMORY_BUFFER - 1, start, span * sr / frames)

    def _morph_into(self, old: Layer, key: tuple, ago: float, span: float, velocity: float,
                    start: float, span_frac: float) -> None:
        """Morph: the old layer fades out over Morph time while a new one, on the same layer
        number (so the same colour, level and knobs), fades in over the same time at the new
        moment. Two layers sound together while it happens; nothing is cut or stepped."""
        t = self.params.value("sediment.morph_time")
        index = old.index
        del self.layers[index]
        if old.node is not None and self.engine is not None:
            self.engine.synth_release(old.node, t)
            self._bound_fading(old.node, t)
        layer = Layer(index, None, key, ago, self.clock(), span, velocity, reverse=old.reverse,
                      latched=True)
        self._start(layer, MEMORY_BUFFER, MEMORY_BUFFER - 1, start, span_frac, attack=t)
        layer.mode = old.mode                  # it moves the way the old one did
        self.engine.synth_set(layer.node, {"mode": layer.mode})
        self.edit_layer = index                # and stays the chosen one
        self.log(f"Layer {index + 1} morphs to the new moment over {t:g} s.")

    def _press_fossil(self, slot: int) -> None:
        fossil = self.fossils.get(slot)
        if fossil is None:
            self.log(f"Fossil {slot + 1} is empty: hold Shift and press a pad to keep a moment.")
            return
        loop = self._loop_s()
        first = 0.0
        span = min(1.0, loop / fossil.seconds) if loop and fossil.seconds > 0 else 1.0
        if fossil.loop is not None and not loop:       # a fossil replays the loop it was stored with
            first, span = fossil.loop
        index = self._take_layer()
        layer = Layer(index, None, ("fossil", slot), 0.0, self.clock(), fossil.seconds * span,
                      FOSSIL_VELOCITY, fossil=slot, reverse=self.reverse)
        self._start(layer, *fossil.bufs, first, span)

    def _start(self, layer: Layer, bufl: int, bufr: int, start: float, span: float,
               attack: float = 0.02) -> None:
        layer.mode = self.default_mode
        args = self._layer_args(layer)
        args.update({"bufl": bufl, "bufr": bufr, "start": start, "span": span,
                     "pan": (layer.index - 1.5) * 0.25,
                     "attack": attack, "release": self.params.value("sediment.release")})
        layer.node = self.engine.synth_on("biome_sed_layer", args)
        layer.cur_start, layer.cur_span = start, span
        self.layers[layer.index] = layer
        self.edit_layer = None                   # a new layer is the one edited, until another is chosen

    def _loop(self, layer: Layer, key: tuple, x: int, y: int) -> None:
        """Hold one pad and press another in the same row: loop the stretch between them."""
        now = self.clock()
        age1 = layer.ago + (now - layer.at)               # the held moment, as old as it is now
        ago2, span2 = self._pad_slice(x, y)
        newer = max(NEWEST_S, min(age1, ago2))
        older = min(MEMORY_S, max(age1 + layer.span_s, ago2 + span2))
        if older - newer < 0.05:
            return
        sr, frames = self._sr(), self._memory_frames()
        start = ((self._now_frame() - older * sr) / frames) % 1.0
        layer.ago, layer.at, layer.span_s, layer.end = newer, now, older - newer, key
        layer.goal, layer.kept = None, None
        layer.cur_start, layer.cur_span = start, (older - newer) * sr / frames
        self.engine.synth_set(layer.node, {"start": start, "span": (older - newer) * sr / frames})

    def _release(self, layer: Layer, quick: bool = False) -> None:
        if self.layers.get(layer.index) is not layer:
            return                            # already released (a second call must not
        del self.layers[layer.index]          # count it twice among the fading layers)
        if layer.node is not None and self.engine is not None:
            if quick:
                self.engine.synth_kill(layer.node, 0.1)
            else:
                release = self.params.value("sediment.release")
                self.engine.synth_release(layer.node, release)
                self._bound_fading(layer.node, release)

    def _bound_fading(self, node: int, release: float) -> None:
        """Fast playing with a long Release must not pile up voices (SD-F soak)."""
        now = self.clock()
        while self._fading and self._fading[0][1] <= now + 0.5:
            self._fading.popleft()           # ending anyway: a cut would arrive after it is gone
        self._fading.append((node, now + release))
        while len(self._fading) > MAX_FADING:
            oldest, _ = self._fading.popleft()
            self.engine.synth_kill(oldest, 0.1)

    def _clear_pad(self, key: tuple, x: int, y: int) -> None:
        """Clear + pad: stop the layer held or latched there, or whose moment is there now."""
        now = self.clock()
        for layer in list(self.layers.values()):
            if layer.pad == key or layer.end == key or (
                    layer.fossil is None and self._layer_pad(layer, now) == (x, y)):
                self._release(layer)

    def handle_pressure(self, event) -> None:
        value = max(0, min(127, event.value)) / 127
        for layer in self.layers.values():
            if event.control == "pads" or layer.pad == (event.device, event.x, event.y):
                if abs(layer.pressure - value) > 0.02:
                    layer.pressure = value
                    self.engine.synth_set(layer.node, self._layer_args(layer))

    def release_all(self) -> None:
        for layer in list(self.layers.values()):
            self._release(layer)

    def handle_touch(self, name: str, value) -> None:
        """SD-E, from the screen picture: ("pad", (x, y, pressed)) plays like a pad (at a
        fixed velocity, no pressure); ("fossil", (slot, pressed)) like a fossil button."""
        if name == "pad":
            x, y, pressed = value
            event = SimpleNamespace(device="Screen", x=int(x), y=int(y),
                                    kind="press" if pressed else "release", value=100)
            if 0 <= event.x < COLS and 0 <= event.y < ROWS:
                self.handle_pad(event)
        elif name == "fossil":
            slot, pressed = value
            if 0 <= int(slot) < FOSSILS:
                self.handle_button(f"fossil_{int(slot) + 1}", bool(pressed))

    def device_disconnected(self, device: str) -> None:
        for layer in list(self.layers.values()):
            if layer.pad[0] == device:
                self._release(layer)
        self._held = {k for k in self._held if k[0] != device}

    @property
    def sounding(self) -> int:
        return len(self.layers)

    # Buttons (SD-C) -------------------------------------------------------------

    def handle_button(self, action: str, pressed: bool) -> None:
        if action != "shift" and pressed:
            self._used_with_shift()
        if action == "shift":
            self._shift_button(pressed)
            return
        if action.startswith(("mute_", "latch_")):
            if pressed:
                self._layer_button(action)
            return
        if action == "modifier":
            if pressed and not self.modifier:
                self._mod_used = False
                if not self._shift_told:
                    self._shift_told = True
                    self.log("Shift held: arrows edit the loop (left/right start, up/down "
                             "length), OK holds it, Clear chooses which loop, a pad keeps a fossil.")
            elif not pressed and self.modifier and not self._mod_used:
                playing = [l for l in self.layers.values() if l.fossil is None]
                if playing:                   # Shift tapped alone: keep what is sounding
                    self._keep_layer(max(playing, key=lambda l: l.at))
            self.modifier = pressed
        elif action == "clear" and pressed and self.modifier:
            self._mod_used = True                  # Shift + Clear: choose which loop is edited
            self._select_next()
        elif action == "clear":
            self.clearing = pressed
        elif action.startswith("fossil_"):
            slot = int(action.rsplit("_", 1)[1]) - 1
            if not 0 <= slot < FOSSILS:
                return
            key = ("fossil", slot)
            if pressed:
                self._held.add(key)
                if self.modifier or self.clearing:
                    self._mod_used = self._mod_used or self.modifier
                    self._forget_fossil(slot)
                elif self.latch and self._layer_at(key) is not None:
                    self._release(self._layer_at(key))
                else:
                    self._press_fossil(slot)
            else:
                self._held.discard(key)
                if not self.latch:
                    for layer in list(self.layers.values()):
                        if layer.pad == key and not layer.latched:
                            self._release(layer)
        elif not pressed:
            return
        elif action == "latch" and self.modifier:
            self._mod_used = True                  # Shift + Latch: arm Morph for the next pad
            self.morph_armed = not self.morph_armed
            self.log("Morph armed: press a pad and the chosen layer glides to that moment over "
                     f"{self.params.value('sediment.morph_time'):g} s." if self.morph_armed
                     else "Morph off.")
        elif action == "latch":
            self.latch = not self.latch
            if not self.latch:                 # let go of what no hand is holding
                for layer in list(self.layers.values()):
                    if layer.pad not in self._held and not layer.latched:
                        self._release(layer)
            self.log("Latch on: pads keep playing until pressed again." if self.latch
                     else "Latch off.")
        elif action == "reverse" and self.modifier:
            self._mod_used = True                  # Shift + Reverse: how the chosen loop moves
            self._cycle_mode()
        elif action == "reverse":
            self.reverse = not self.reverse
            self.log("Reverse: the next presses play backwards." if self.reverse
                     else "Reverse off: the next presses play forwards.")
        elif action in ("loop_length", "hold_still") and self.modifier:
            self._mod_used = True                  # Shift + Loop length: Half; Shift + Hold still: Double
            layer = self._target()
            if layer is None:
                self.log("Nothing is playing: no loop to halve or double.")
            else:
                self._resize(layer, 0.5 if action == "loop_length" else 2.0)
        elif action == "loop_length":
            self.loop_beats = LOOP_BEATS[(LOOP_BEATS.index(self.loop_beats) + 1) % len(LOOP_BEATS)]
            tempo = self.params.value("sediment.tempo")
            self.log("Loop length: free (each pad's own stretch)." if not self.loop_beats else
                     f"Loop length: {self.loop_beats:g} beat{'s' if self.loop_beats > 1 else ''}"
                     f" at {tempo:.0f} bpm.")
        elif action in ("tempo_down", "tempo_up"):
            # Launch Control track ◄ ► (layout 2): Tempo off the knobs; Shift held = 10 bpm
            p = self.params["sediment.tempo"]
            step = (TEMPO_STEP_SHIFT if self.shift else TEMPO_STEP) * (1 if action == "tempo_up" else -1)
            value = max(p.minimum, min(p.maximum, p.value + step))
            self.host.set_from_screen("sediment.tempo", value)
            self.log(f"Tempo {value:.0f} bpm.")
        elif action in LOOP_EDITS:
            self._edit_newest(action)
        elif action == "hold_still":
            if self.still is None:
                self.still = self.clock()
                self.log("Hold still: the map stops moving; the memory keeps recording.")
            else:
                self.still = None
                self._refresh()
                self.log("The map moves again.")


    # Loop handles and Hold this loop (SD-L1) -----------------------------------------

    def intercept_shared(self, action: str) -> bool:
        """Launchpad Pro, Shift held and a loop playing (Roy, 2026-12-18): Shift + the arrows
        edit the newest layer's loop (left: start earlier, right: start later, up: longer,
        down: shorter) and Shift + OK holds it. Not on the Samples, Presets or Instruments
        pages, where Shift + arrow has its own jobs. Every Shift + arrow press says in the
        log what it did, or why not (a3: Roy's Shift + arrows "just navigated")."""
        edit = SHIFT_ARROWS.get(action)
        if edit is None or not self.modifier:
            return False
        nav = getattr(self.host, "nav", None)
        page = getattr(nav, "page", None)
        if page is not None:
            why = f"the {page} page is open (press Back to return to playing)"
        elif not self.layers:
            why = ("no layer is playing: a loop stops when you let go of the pads unless "
                   "Latch (Duplicate) is on, so turn Latch on first")
        else:
            self._mod_used = True
            self._edit_newest(edit)
            return True
        self.log(f"Shift + {action.replace('nav_', '')} did not edit a loop: {why}.")
        return False

    def _target(self) -> Layer | None:
        """The layer loop edits act on: the one chosen with Shift + Clear, else the newest."""
        chosen = self.layers.get(self.edit_layer) if self.edit_layer is not None else None
        return chosen or (max(self.layers.values(), key=lambda l: l.at) if self.layers else None)

    def _select_next(self) -> None:
        """Shift + Clear: edit the next playing layer (by layer number, wrapping)."""
        if not self.layers:
            self.log("Nothing is playing: no loop to choose.")
            return
        order = sorted(self.layers)
        now = self._target().index
        nxt = order[(order.index(now) + 1) % len(order)]
        self.edit_layer = nxt
        names = ("teal", "pink", "violet", "green")
        self.log(f"Editing layer {nxt + 1} ({names[nxt]}): its loop is brighter on the pads."
                 if len(order) > 1 else f"Only layer {nxt + 1} is playing: Shift + arrows edit it.")

    def _cycle_mode(self) -> None:
        """Shift + Reverse: the chosen loop goes forward, then ping-pong, then wanders; loops
        made afterwards start in that mode."""
        layer = self._target()
        mode = ((layer.mode if layer is not None else self.default_mode) + 1) % len(LOOP_MODES)
        self.default_mode = mode
        if layer is None:
            self.log(f"New loops will move {LOOP_MODES[mode]}: {MODE_TEXT[mode]}.")
            return
        layer.mode = mode
        self.engine.synth_set(layer.node, {"mode": mode})
        self.log(f"Layer {layer.index + 1} moves {LOOP_MODES[mode]}: {MODE_TEXT[mode]}.")

    def _edit_newest(self, action: str) -> None:
        """Loop edits act on the chosen layer, or the one played last."""
        if not self.layers:
            self.log("Nothing is playing: press a pad, then edit its loop.")
            return
        layer = self._target()
        if action == "hold_loop":
            self._hold_loop(layer)
        else:
            edge, _, way = action.partition("_")
            self._nudge(layer, edge, 1 if way == "earlier" else -1)

    def _buffer_seconds(self, layer: Layer) -> float | None:
        """The length of the copy a layer reads (a fossil or a held loop), or None when
        it reads the memory."""
        slot = layer.fossil if layer.fossil is not None else (layer.hold_slot if layer.held else None)
        fossil = self.fossils.get(slot) if slot is not None else None
        return fossil.seconds if fossil is not None else None

    def _window(self, layer: Layer, now: float) -> tuple:
        """(newer, older, newest allowed, oldest allowed, buffer seconds or None): a loop's
        edges as ages in seconds. In the memory an age is how long ago; in a fossil or held
        copy it is the distance from the copy's end."""
        total = self._buffer_seconds(layer)
        if total is None:
            newer = layer.ago + (now - layer.at)
            return (newer, newer + layer.span_s, NEWEST_S,
                    min(MEMORY_S - EDGE_GAP_S, len(self.reports) / REPORTS_PER_S), None)
        start, span = (layer.goal or (layer.cur_start, layer.cur_span))
        return (total - (start + span) * total, total - start * total, 0.0, total, total)

    def _snap_s(self) -> float:
        """Snap to tempo: a quarter of a beat, in seconds, or 0 when Snap is off."""
        return 60.0 / self.params.value("sediment.tempo") / 4 if self.params.value("sediment.snap") else 0.0

    def _commit(self, layer: Layer, newer: float, older: float, total: float | None, now: float) -> bool:
        """Glide a loop to new edges (ages, see _window). False if it would be too short."""
        if older - newer < min(MIN_LOOP_S, total or MIN_LOOP_S):
            self.log(f"Layer {layer.index + 1}: the loop cannot be shorter than {MIN_LOOP_S:g} s "
                     "(or reach the edge of what it plays).")
            return False
        if total is None:
            sr, frames = self._sr(), self._memory_frames()
            goal = (((self._now_frame() - older * sr) / frames) % 1.0, (older - newer) * sr / frames)
            layer.ago, layer.at = newer, now
            # glide along the shortest way round the memory, never through its wrap point
            d = ((goal[0] - layer.cur_start + 0.5) % 1.0) - 0.5
            layer.goal = (layer.cur_start + d, goal[1])
        else:
            layer.goal = ((total - older) / total, (older - newer) / total)
        layer.span_s = older - newer
        layer.kept = None
        self._glide_at = now
        return True

    def _nudge(self, layer: Layer, edge: str, way: int) -> None:
        """Move a loop's start or end earlier (+1) or later (-1) by a small part of the
        loop (a quarter beat with Snap on); the change glides in (GLIDE_TAU_S), so it never
        clicks. In the memory the start is the older edge and the end the newer one; in a
        fossil or held copy they are positions in it."""
        if layer.hold_slot is not None and not layer.held:
            self.log("Hold is still copying the loop: try again in a moment.")
            return
        now = self.clock()
        newer, older, lo_age, hi_age, total = self._window(layer, now)
        snap = self._snap_s()
        step = (snap or max(MIN_NUDGE_S, (older - newer) * (NUDGE_FINE if self.shift else NUDGE))) * way
        if edge == "start":
            older = min(hi_age, older + step)
        else:
            newer = max(lo_age, newer + step)
        if snap:
            older = newer + max(snap, round((older - newer) / snap) * snap)
        if self._commit(layer, newer, older, total, now):
            self.log(f"Layer {layer.index + 1} loop {'start' if edge == 'start' else 'end'} moved "
                     f"{'earlier' if way > 0 else 'later'}: {layer.span_s:.2f} s long.")

    def _resize(self, layer: Layer, factor: float) -> None:
        """Half or Double: the loop's length times `factor`, its start (older edge) staying put.
        With Snap on the new length lands on a quarter beat."""
        if layer.hold_slot is not None and not layer.held:
            self.log("Hold is still copying the loop: try again in a moment.")
            return
        now = self.clock()
        newer, older, lo_age, hi_age, total = self._window(layer, now)
        length = (older - newer) * factor
        snap = self._snap_s()
        if snap:
            length = max(snap, round(length / snap) * snap)
        newer = max(lo_age, older - length)
        if factor > 1 and older - newer < length - 1e-6:       # no room at the end: move the start
            older = min(hi_age, newer + length)
        if self._commit(layer, newer, older, total, now):
            self.log(f"Layer {layer.index + 1} loop {'doubled' if factor > 1 else 'halved'}: "
                     f"{layer.span_s:.2f} s long.")

    def _glide_and_hold(self, now: float) -> None:
        """Bring handle edits in smoothly, and move a held loop onto its copy."""
        for layer in list(self.layers.values()):
            if layer.hold_slot is not None and not layer.held and now >= layer.hold_at:
                fossil = self.fossils.get(layer.hold_slot)
                if fossil is None:
                    layer.hold_slot = None
                    continue
                layer.held, layer.goal = True, None
                total = max(fossil.seconds, 0.01)
                lead = min(layer.hold_lead, total)
                layer.cur_start, layer.cur_span = lead / total, min(1.0 - lead / total, layer.span_s / total)
                layer.span_s = layer.cur_span * total
                fossil.loop = (layer.cur_start, layer.cur_span)       # the fossil replays this loop
                self.engine.synth_set(layer.node, {"bufl": fossil.bufs[0], "bufr": fossil.bufs[1],
                                                   "start": layer.cur_start, "span": layer.cur_span})
                self.log(f"Layer {layer.index + 1} now plays its own copy (fossil "
                         f"{layer.hold_slot + 1}): it stays after the memory has moved on.")
        last = self._glide_at
        if now - last < GLIDE_SEND_S or not any(l.goal for l in self.layers.values()):
            return
        self._glide_at = now
        k = 1.0 - math.exp(-(now - last) / GLIDE_TAU_S)
        for layer in self.layers.values():
            if layer.goal is None:
                continue
            gs, gp = layer.goal
            if abs(gs - layer.cur_start) < 1e-6 and abs(gp - layer.cur_span) < 1e-6:
                layer.cur_start, layer.cur_span, layer.goal = gs, gp, None
            else:
                layer.cur_start += (gs - layer.cur_start) * k
                layer.cur_span += (gp - layer.cur_span) * k
            self.engine.synth_set(layer.node, {"start": layer.cur_start % 1.0,
                                               "span": max(0.0001, layer.cur_span)})

    def _hold_loop(self, layer: Layer) -> None:
        """Hold this loop: copy it out of the memory into a fossil slot (at most 30 s), keep
        it playing after the pad is let go, and move the layer onto the copy once it is made.
        The memory can wrap over the original; the copy stays (and is saved like any fossil)."""
        if layer.fossil is not None or layer.held:
            slot = layer.fossil if layer.fossil is not None else layer.hold_slot
            fossil = self.fossils.get(slot)
            if fossil is not None:                 # Shift + OK on a fossil: store its loop points
                start, span = layer.goal or (layer.cur_start, layer.cur_span)
                fossil.loop = (round(start, 5), round(span, 5))
                self.log(f"Fossil {slot + 1} will replay this loop ({span * fossil.seconds:.2f} s) "
                         "whenever it is played.")
            return
        if layer.hold_slot is not None:
            self.log(f"Layer {layer.index + 1} is already held (fossil {layer.hold_slot + 1}).")
            return
        now = self.clock()
        newer = layer.ago + (now - layer.at)
        if layer.goal is not None:
            layer.goal = None                       # what is heard settles where it was going
            self.engine.synth_set(layer.node, {"start": layer.cur_start % 1.0, "span": layer.cur_span})
        if layer.span_s > MAX_FOSSIL_S:
            self.log(f"Layer {layer.index + 1}'s loop is {layer.span_s:.0f} s: a held loop can be at "
                     f"most {MAX_FOSSIL_S:.0f} s. Shorten it first.")
            return
        slot = layer.kept if layer.kept in self.fossils else None
        layer.hold_lead = 0.0
        if slot is None:
            # keep a little of the sound before the loop's start too, up to half the loop: the
            # copy has nothing before the start otherwise, and the seam crossfade needs it
            older = newer + layer.span_s
            lead = max(0.0, min(layer.span_s * 0.5, MAX_FOSSIL_S - layer.span_s,
                                MEMORY_S - EDGE_GAP_S - older, len(self.reports) / REPORTS_PER_S - older))
            slot = self._keep_moment(newer, layer.span_s + lead, f"layer {layer.index + 1}",
                                     allow_silent=True)
            layer.hold_lead = lead if slot is not None else 0.0
        if slot is None:
            return
        layer.hold_slot, layer.hold_at, layer.latched = slot, now + HOLD_SWITCH_S, True
        self.log(f"Layer {layer.index + 1} held: it keeps playing without the pad.")

    # Launch Control (SD-D) ------------------------------------------------------------

    def _shift_button(self, pressed: bool) -> None:
        """As in MYCELIUM: held, the knobs take their second meaning; a quick tap alone
        latches that layer until tapped again."""
        self.shift = pressed
        now = self.clock()
        if pressed:
            self._shift_down, self._shift_used = now, False
        elif self._shift_down is not None:
            tap = not self._shift_used and now - self._shift_down < SHIFT_TAP_S
            self._shift_down = None
            if tap and KNOB_LAYER:
                self.layer2 = not self.layer2
                self.log("Knob layer 2: layers' direction, tone and width. "
                         "Tap Shift to go back." if self.layer2 else "Knob layer 1")

    def _used_with_shift(self) -> None:
        if self._shift_down is not None:
            self._shift_used = True

    @property
    def second_layer(self) -> bool:
        return self.shift or self.layer2

    def resolve(self, pid: str, touched: bool = False) -> str:
        if touched:
            self._used_with_shift()
        if not KNOB_LAYER or not self.second_layer or not pid.startswith("sediment."):
            return pid
        name = pid[len("sediment."):]
        base, _, n = name.rpartition("_") if name[-1:].isdigit() else (name, "", "")
        second = SECOND.get(base)
        if second is None:
            return pid
        return f"sediment.{second}_{n}" if n else f"sediment.{second}"

    def control_colour(self, pid: str, colour: tuple) -> tuple:
        if self.second_layer and self.resolve(pid) != pid:
            return tuple(min(127, int(c * 0.5 + 60)) for c in colour)   # paler: layer 2
        return colour

    def _layer_button(self, action: str) -> None:
        """Upper buttons 1-4 mute a layer; lower buttons 1-4 latch the one playing (press
        again to let it go)."""
        kind, n = action.split("_")
        index = int(n) - 1
        if not 0 <= index < LAYERS:
            return
        layer = self.layers.get(index)
        if kind == "mute":
            if index in self.muted:
                self.muted.discard(index)
            else:
                self.muted.add(index)
            if layer is not None:
                self.engine.synth_set(layer.node, self._layer_args(layer))
            self.log(f"Layer {n} {'muted' if index in self.muted else 'on'}.")
        elif layer is not None:
            if layer.latched:
                self._release(layer)
            else:
                layer.latched = True
                self.log(f"Layer {n} latched: it keeps playing. Press again to let it go.")

    def button_colour(self, action: str, colour: tuple) -> tuple:
        def dim(c, k=0.22):
            return tuple(int(v * k) for v in c)
        if action in LOOP_EDITS:
            return colour if self.layers else dim(colour, 0.25)
        if action.startswith(("mute_", "latch_")):
            index = int(action.split("_")[1]) - 1
            own = tuple(c // 2 for c in LAYER_COLOURS[index % LAYERS])
            if action.startswith("mute_"):
                return dim(own, 0.12) if index in self.muted else own
            layer = self.layers.get(index)
            return own if layer is not None and layer.latched else dim(own, 0.15)
        if action == "modifier":
            return colour if self.modifier else dim(colour)
        if action == "clear":
            return colour if self.clearing else dim(colour)
        if action == "latch" and self.morph_armed:
            k = 0.65 + 0.35 * math.sin(self.clock() * 2 * math.pi * 3)
            return tuple(int(c * k) for c in (127, 127, 127))      # armed: pulses white
        if action in ("latch", "reverse", "hold_still"):
            on = {"latch": self.latch, "reverse": self.reverse,
                  "hold_still": self.still is not None}[action]
            return colour if on else dim(colour)
        if action == "loop_length":
            return dim(colour, (0.22, 0.4, 0.55, 0.7, 0.85, 1.0, 0.95)[LOOP_BEATS.index(self.loop_beats)])
        if action.startswith("fossil_"):
            slot = int(action.rsplit("_", 1)[1]) - 1
            if self._flash.get(slot, 0) > self.clock():
                return (127, 127, 110)        # just kept: a white flash
            playing = next((l for l in self.layers.values()
                            if l.fossil == slot or (l.held and l.hold_slot == slot)), None)
            if playing is not None:
                k = 0.65 + 0.35 * math.sin(self.clock() * 2 * math.pi * 2)
                return tuple(int(c * k) // 2 for c in LAYER_COLOURS[playing.index])
            return FOSSIL_GOLD if slot in self.fossils else FOSSIL_EMPTY
        return colour

    # Fossils (SD-C) ---------------------------------------------------------------

    def _library(self):
        library = getattr(self.host, "sample_library", None)
        return library if library is not None and library.user_folder is not None else None

    def _keep_fossil(self, x: int, y: int) -> None:
        """Shift + pad (nothing playing): keep that pad's moment."""
        ago, span = self._pad_slice(x, y)
        self._keep_moment(max(ago, NEWEST_S), span, f"pad {x + 1}, row {y + 1}")

    def _keep_layer(self, layer: Layer) -> None:
        """Shift while a pad plays (Roy, 2026-12-05: "much better if heard something cool
        while playing and then save it as a fossil"): keep what that layer is playing,
        the whole loop if it loops between two pads."""
        if layer.held or layer.hold_slot is not None:
            return                            # it already is a copy
        age = layer.ago + (self.clock() - layer.at)
        layer.kept = self._keep_moment(age, layer.span_s, f"layer {layer.index + 1}")

    def _moment_peak(self, ago: float, span: float) -> float:
        """The loudest report in a stretch `ago` to `ago + span` seconds back."""
        n = len(self.reports)
        a = int(ago * REPORTS_PER_S)
        b = max(a + 1, int(math.ceil((ago + span) * REPORTS_PER_S)))
        return max((self.reports[n - 1 - i][0] for i in range(a, min(b, n))), default=0.0)

    def _keep_moment(self, ago: float, span: float, what: str,
                     allow_silent: bool = False) -> int | None:
        """Copy a stretch of the memory into a free fossil slot; returns the slot, or None."""
        if self.node is None or self._frame is None or not hasattr(self.engine, "fossil_keep"):
            self.log("Nothing to keep yet: SEDIMENT has not recorded anything.")
            return None
        slot = next((i for i in range(FOSSILS) if i not in self.fossils), None)
        if slot is None:
            self.log("All 8 fossils are kept: hold Shift and press a fossil button to clear one.")
            return None
        span = min(span, MAX_FOSSIL_S)
        filled = len(self.reports) / REPORTS_PER_S
        if ago >= filled or ago + span > MEMORY_S:
            self.log("Nothing kept: that moment has not been recorded yet, or has gone.")
            return None
        if not allow_silent and level_of(self._moment_peak(ago, span)) == 0.0:
            self.log(f"Nothing kept: {what} is silent there. Keep a moment that lights up.")
            return None
        sr = self._sr()
        start = int(round(self._now_frame() - (ago + span) * sr))
        fossil = Fossil(slot, span)
        library = self._library()
        if library is not None:
            stamp = f"{slot}-{int(self.clock() * 1000)}"
            folder = parts_folder()
            fossil.parts = (str(folder / f"fossil-{stamp}-L.wav"), str(folder / f"fossil-{stamp}-R.wav"))
            fossil.state = "saving"
        bl, br = fossil.bufs
        self.engine.fossil_keep([(bl, MEMORY_BUFFER), (br, MEMORY_BUFFER - 1)], start,
                                int(round(span * sr)), self._memory_frames(),
                                fossil.parts or None)
        self.fossils[slot] = fossil
        self._flash[slot] = self.clock() + FLASH_S
        self.log(f"Fossil {slot + 1} kept from {what} ({span:.1f} s): press its gold button "
                 "under the grid to play it.")
        return slot

    def _forget_fossil(self, slot: int, quiet: bool = False, free: bool = True) -> None:
        fossil = self.fossils.pop(slot, None)
        if fossil is None:
            return
        for layer in list(self.layers.values()):
            if layer.fossil == slot or layer.hold_slot == slot:
                self._release(layer, quick=True)
            elif layer.kept == slot:
                layer.kept = None
        if free and self.engine is not None and hasattr(self.engine, "fossil_free"):
            self.engine.fossil_free(*fossil.bufs)
        if not quiet:
            self.log(f"Fossil {slot + 1} cleared." + (f" Its file stays in the sample library "
                                                      f"({fossil.rel})." if fossil.rel else ""))

    def _load_fossil(self, slot: int, rel: str) -> bool:
        library = getattr(self.host, "sample_library", None)
        sample = library.find(rel) if library is not None else None
        if sample is None:
            self.log(f"Fossil {slot + 1} ({rel}) is not in the sample library any more.")
            return False
        old = self.fossils.get(slot)
        self.fossils[slot] = Fossil(slot, sample.seconds, rel,
                                    loop=old.loop if old is not None and old.rel == rel else None)
        if self._can_record() and hasattr(self.engine, "fossil_load"):
            self.engine.fossil_load(*buffers(slot), str(sample.path), sample.channels)
        return True

    def _reload_fossils(self) -> None:
        self._reload = False
        lost = []
        for slot, fossil in sorted(self.fossils.items()):
            if fossil.rel:
                if not self._load_fossil(slot, fossil.rel):
                    del self.fossils[slot]
            else:
                lost.append(slot + 1)
                del self.fossils[slot]
        if lost:
            self.log(f"Fossil{'s' if len(lost) > 1 else ''} {', '.join(map(str, lost))} "
                     "had not been saved to the sample library and could not be kept.")

    def _fossil_events(self) -> None:
        e = self.engine
        events = getattr(e, "fossil_events", None) if e is not None else None
        while events is not None and not events.empty():
            event = events.get_nowait()
            kind, command, buf = event[:3]
            fossil = next((f for f in self.fossils.values() if buf in f.bufs), None)
            if fossil is None:
                continue
            if kind == "fail":
                why = event[3] if len(event) > 3 and event[3] else "the audio server refused it"
                if command == "/b_write":
                    fossil.state, fossil.parts = "ready", ()
                    self.log(f"Fossil {fossil.slot + 1} could not be saved ({why}); it plays "
                             "until BIOME stops.")
                elif command == "/b_allocReadChannel":
                    self.log(f"Fossil {fossil.slot + 1} could not be loaded ({why}).")
                    self.fossils.pop(fossil.slot, None)
            elif command == "/b_write" and fossil.state == "saving":
                fossil.written.add(buf)
                library = self._library()
                if len(fossil.written) == 2 and library is not None:
                    root = library.user_folder
                    self._joiner.start(fossil.slot, fossil.parts, root / FOLDER, root)
        for slot, parts, rel, problem in self._joiner.poll():
            fossil = self.fossils.get(slot)
            if fossil is None or fossil.parts != parts:
                continue                     # cleared meanwhile
            fossil.state, fossil.parts = "ready", ()
            if rel:
                fossil.rel = rel
                library = self._library()
                if library is not None:
                    library.rescan()
                self.log(f"Fossil {slot + 1} saved to the sample library: {rel}")
            else:
                self.log(f"Fossil {slot + 1} could not be saved ({problem}); it plays until "
                         "BIOME stops.")

    # Presets: fossils are files in the sample library, saved like chosen sounds ------

    def sample_choices(self) -> dict:
        out = {}
        for s, f in sorted(self.fossils.items()):
            if f.rel:
                out[f"fossil_{s + 1}"] = f.rel
                if f.loop is not None:               # SD-L4: and the loop it replays
                    out[f"fossil_{s + 1}_loop"] = f"{f.loop[0]:.5f},{f.loop[1]:.5f}"
        return out

    def use_samples(self, choices: dict) -> None:
        """A preset with fossils brings back its own set; one without leaves them as
        they are."""
        wanted, loops = {}, {}
        for k, v in (choices or {}).items():
            tail = str(k).rsplit("_", 1)[-1]
            if str(k).startswith("fossil_") and tail.isdigit() and 1 <= int(tail) <= FOSSILS and v:
                wanted[int(tail) - 1] = str(v)
            elif str(k).startswith("fossil_") and str(k).endswith("_loop") and v:
                n = str(k)[len("fossil_"):-len("_loop")]
                try:
                    a, b = (float(x) for x in str(v).split(","))
                except ValueError:
                    continue
                if n.isdigit() and 1 <= int(n) <= FOSSILS and 0 <= a < 1 and 0 < b <= 1:
                    loops[int(n) - 1] = (a, b)
        if not wanted:
            if choices and any(str(k).startswith("fossil_") for k in choices):
                self.log("Scene or preset fossils could not be read (bad entries ignored).")
            return
        self.log("Loading fossils " + ", ".join(str(s + 1) for s in sorted(wanted)) + " from the sample library.")
        for slot in list(self.fossils):
            # a slot that is about to be loaded again is not freed: the free is sent for a quarter
            # second later and would free the new sound too (0.10.3a10: a scene's fossil was silent)
            self._forget_fossil(slot, quiet=True, free=slot not in wanted)
        for slot, rel in sorted(wanted.items()):
            if self._load_fossil(slot, rel) and slot in loops:
                self.fossils[slot].loop = loops[slot]

    # Scenes (SD-L4): the layers playing a fossil or a held loop come back with their loop points

    def save_state(self) -> dict:
        """Layers reading a fossil or a held copy: their fossil, loop points, how they move.
        Loops over the live memory are not saved: the memory they read is gone by then."""
        out, live = [], []
        for layer in self.layers.values():
            slot = layer.fossil if layer.fossil is not None else (layer.hold_slot if layer.held else None)
            if slot is None:
                live.append(layer.index + 1)
                continue
            start, span = layer.goal or (layer.cur_start, layer.cur_span)
            fossil = self.fossils.get(slot)
            if fossil is not None and not fossil.rel:
                self.log(f"Fossil {slot + 1} is still being saved to the sample library, so this scene "
                         "cannot remember it yet: save the scene again in a few seconds.")
            out.append({"layer": layer.index, "slot": slot, "start": round(start, 5),
                        "span": round(span, 5), "mode": layer.mode, "reverse": layer.reverse})
        saved = ", ".join(f"layer {x['layer'] + 1} on fossil {x['slot'] + 1}" for x in out)
        self.log("Scene saves SEDIMENT: " + (saved or "no layer playing a fossil or a held loop") + "."
                 + (f" Layer{'s' if len(live) > 1 else ''} {', '.join(map(str, live))} "
                    "play the live memory, which a scene cannot keep: hold them first (Shift + OK)."
                    if live else "")
                 + f" Fossils in the scene: {', '.join(str(s + 1) for s, f in sorted(self.fossils.items()) if f.rel) or 'none'}.")
        return {"layers": out}

    def restore_state(self, state: dict) -> None:
        """Replace what is playing with the saved fossil layers, once the fossils are loaded."""
        self.release_all()
        self._restore = [dict(x) for x in (state or {}).get("layers", []) if isinstance(x, dict)]
        self._restore_until = self.clock() + RESTORE_WAIT_S
        self.log(f"Scene recall: {len(self._restore)} SEDIMENT layer(s) to bring back"
                 + (f" (fossils {', '.join(str(int(x.get('slot', -1)) + 1) for x in self._restore)})"
                    if self._restore else " (the scene holds none: it was saved with no layer playing a fossil or a held loop)")
                 + f"; fossils now loaded: {', '.join(str(s + 1) for s in sorted(self.fossils)) or 'none'}.")

    def _restore_layers(self, now: float) -> None:
        pending, self._restore = self._restore, []
        for item in pending:
            try:
                slot, index = int(item["slot"]), int(item.get("layer", 0))
                start, span = float(item["start"]), float(item["span"])
            except (KeyError, TypeError, ValueError):
                continue
            fossil = self.fossils.get(slot)
            if fossil is None:
                if now < self._restore_until:
                    self._restore.append(item)       # its file may still be loading
                else:
                    self.log(f"Scene recall: fossil {slot + 1} never loaded, so layer {index + 1} "
                             "was not brought back.")
                continue
            if not (0 <= index < LAYERS and 0 <= slot < FOSSILS) or index in self.layers \
                    or not (0 <= start < 1 and 0 < span <= 1):
                continue
            layer = Layer(index, None, ("fossil", slot), 0.0, now, fossil.seconds * span,
                          FOSSIL_VELOCITY, fossil=slot, reverse=bool(item.get("reverse")), latched=True)
            self._start(layer, *fossil.bufs, start, span)
            self.log(f"Scene recall: layer {index + 1} plays fossil {slot + 1} again "
                     f"(loop {span * fossil.seconds:.2f} s).")
            layer.mode = int(item.get("mode", 0)) % len(LOOP_MODES)
            self.engine.synth_set(layer.node, {"mode": layer.mode})
        self.edit_layer = None

    def _layer_pad(self, layer: Layer, now: float) -> tuple | None:
        """Where that moment is on the grid now (it settles down as it ages). With Hold
        still on, where it is on the stopped map."""
        if layer.fossil is not None or layer.held:
            return None
        length = self.params.value("sediment.length")
        t = self.still if self.still is not None else now
        age = layer.ago + (t - layer.at)
        return self._age_pad(age, length)

    @staticmethod
    def _age_pad(age: float, length: float) -> tuple | None:
        if age >= length or age < 0:
            return None
        per_row = length / ROWS
        y = int(age // per_row)
        x = COLS - 1 - int((age - y * per_row) // (per_row / COLS))
        return max(0, min(COLS - 1, x)), y

    # Output -------------------------------------------------------------------

    def led_state(self, device: str, driver) -> dict:
        leds = {}
        wear = self.params.value("sediment.erosion") * 0.6
        for y in range(ROWS):
            k = 1.0 - wear * y / (ROWS - 1)           # SD-D: older rows darken with erosion
            for x in range(COLS):
                level, bright = self.slices[y * COLS + x]
                r, g, b = colour_of(level * k, bright * k)
                leds[driver.led_index("pad", x, y)] = (r // 2, g // 2, b // 2)   # 0-127
        now = self.clock()
        pulse = 0.65 + 0.35 * math.sin(now * 2 * math.pi * 2)   # BIOME's own pulse (R4)
        target = self._target() if len(self.layers) > 1 else None
        for layer in self.layers.values():
            k = pulse * (0.7 + 0.3 * layer.pressure)
            colour = tuple(int(c * k) // 2 for c in LAYER_COLOURS[layer.index])
            inside = 0.75 if layer is target else (0.2 if target is not None else 0.35)
            for where, role in self._loop_pads(layer, now):
                if role == "inside":                       # the stretch between the two ends
                    leds[driver.led_index("pad", *where)] = tuple(int(c * inside) for c in colour)
                elif role == "end":                        # the newer end: paler
                    leds[driver.led_index("pad", *where)] = tuple(
                        min(127, c + (127 - c) // 2) for c in colour)
                else:                                      # a single moment, or the start
                    leds[driver.led_index("pad", *where)] = colour
        return leds

    def _loop_pads(self, layer: Layer, now: float) -> list:
        """The pads a layer lights, as ((x, y), role): a single moment is one pad; a loop
        lights the whole stretch it plays, dim inside, its start (the older end, left in
        the row) in the layer's colour and its end (the newer end) paler. All of it drifts
        down the grid as the sound ages, so the loop is seen travelling as one piece."""
        first = self._layer_pad(layer, now)
        if first is None:
            return []
        length = self.params.value("sediment.length")
        per_pad = length / ROWS / COLS
        if layer.span_s <= per_pad * 1.5:
            return [(first, "start")]
        t = self.still if self.still is not None else now
        newer = layer.ago + (t - layer.at)
        older = newer + layer.span_s
        out = {}
        age = newer
        while age < older:
            pad = self._age_pad(age, length)
            if pad is not None:
                out[pad] = "inside"
            age += per_pad / 2
        end, start = self._age_pad(newer, length), self._age_pad(older - 1e-6, length)
        if end is not None:
            out[end] = "end"
        if start is not None:
            out[start] = "start"
        return list(out.items())

    def visual_state(self) -> dict:
        length = self.params.value("sediment.length")
        return {
            "strata": tuple((round(l, 3), round(b, 3)) for l, b in self.slices),
            "memory_length": length,
            "memory_filled": min(MEMORY_S, len(self.reports) / REPORTS_PER_S),
            "listening": self.node is not None,
            "layers": tuple((l.index, self._layer_pad(l, self.clock())) for l in self.layers.values()),
            "fossils": tuple((s, round(f.seconds, 2)) for s, f in sorted(self.fossils.items())),
            "still": self.still is not None,
            # SD-E: the cross-section
            "wave": self.wave,
            "erosion": round(self.params.value("sediment.erosion"), 3),
            "marks": self._marks(),
        }

    def _marks(self) -> tuple:
        """Where each playing layer reads, for the picture: (layer, band, x from, x to as
        0-1 of the band, fossil slot or -1, pressure). A loop spans its two pads."""
        out = []
        now = self.clock()
        length = self.params.value("sediment.length")
        per_row = length / ROWS
        t = self.still if self.still is not None else now
        for l in self.layers.values():
            if l.fossil is not None or l.held:
                out.append((l.index, -1, 0.0, 1.0, l.fossil if l.fossil is not None else l.hold_slot,
                            round(l.pressure, 2)))
                continue
            age = l.ago + (t - l.at)
            if age < 0 or age + l.span_s > length + per_row:
                continue
            y = int(age // per_row)
            if y >= ROWS:
                continue
            newest = 1.0 - (age - y * per_row) / per_row          # 0-1, right = newer
            oldest = newest - l.span_s / per_row
            out.append((l.index, y, round(max(0.0, oldest), 3), round(min(1.0, newest), 3), -1,
                        round(l.pressure, 2)))
        return tuple(out)
