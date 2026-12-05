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
"""

from __future__ import annotations

import collections
import math

from dataclasses import dataclass

from ..core.parameters import Parameter
from .base import Instrument

MEMORY_BUFFER = 98             # left; 97 right. Below the recorder's 99 and the samples
LAYERS = 4                     # spec §7.2 minimum viable version: four playback layers
LAYER_COLOURS = ((64, 200, 190), (236, 96, 128), (150, 120, 245), (150, 225, 90))  # 0-255
NEWEST_S = 0.5                 # the newest stretch never played (no instant feedback)
LAYER_AMP = 0.12               # a layer's level at full fader, velocity and pressure
MEMORY_S = 120.0               # the memory's full length (spec §7.2: about 120 seconds)
REPORTS_PER_S = 4              # biome_sed_memory's report_rate
ROWS = COLS = 8
QUIET_DB, LOUD_DB = -54.0, -6.0  # the pad brightness scale
EARTH = (60, 34, 16)           # 0-255: dark, low sound
OCHRE = (236, 170, 64)         # 0-255: bright sound
MIN_LIT = 0.12                 # any sound above QUIET_DB lights at least this much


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


class Sediment(Instrument):
    id = "sediment"
    name = "SEDIMENT"
    concept = "Audio memory and erosion"
    palette = ((184, 138, 64), (140, 128, 116))          # ochre, warm grey (spec §8)
    sounding_word = "layer"

    def __init__(self, host):
        super().__init__(host)
        self.node: int | None = None
        self.reports: collections.deque = collections.deque(
            maxlen=int(MEMORY_S * REPORTS_PER_S) + REPORTS_PER_S)
        self.slices = [(0.0, 0.0)] * (ROWS * COLS)        # (level, bright), row by row
        self._started_at: float | None = None
        self._active = False
        self.layers: dict[int, Layer] = {}             # by layer index
        self._frame: tuple | None = None               # (write frame, clock when reported)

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
                    Parameter(f"sediment.level_{n}", f"Layer {n} level", 0.0, 1.0, 0.8)]
        return out + [
            Parameter("sediment.memory_in", "Memory in", 0.0, 1.0, 1.0),
            Parameter("sediment.length", "Memory length", 30.0, MEMORY_S, MEMORY_S,
                      unit="s", step=15.0),
            Parameter("sediment.release", "Release", 0.05, 8.0, 1.5, curve="exp", unit="s"),
        ]

    @classmethod
    def describe_controls(cls, mapping: dict) -> str:
        return ("SEDIMENT: the pads show the last two minutes of the input, newest at the "
                "top right. Press a pad to bring that moment back; hold and press harder "
                "for more.")

    def control_groups(self) -> tuple:
        groups = [("Memory", None, ("sediment.memory_in", "sediment.length", "sediment.release"))]
        for n in range(1, LAYERS + 1):
            groups.append((f"Layer {n}", LAYER_COLOURS[n - 1],
                           tuple(f"sediment.{k}_{n}" for k in ("level", "speed", "size", "scatter"))))
        return tuple(groups)

    def control_species(self, pid: str) -> int | None:
        tail = pid.rsplit("_", 1)[-1]
        return int(tail) - 1 if pid.startswith("sediment.") and tail.isdigit() else None

    # Life cycle ---------------------------------------------------------------

    def activate(self) -> None:
        self._active = True
        self._start_memory()

    def deactivate(self) -> None:
        self._active = False
        self.release_all()

    def release_resources(self) -> None:
        self._stop_memory()

    def engine_replaced(self) -> None:
        self.node = None                     # the new server has no memory: start again
        self.reports.clear()
        self.layers.clear()                  # their synths went with the old server
        self._frame = None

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
        self.node = self.engine.memory_start(MEMORY_BUFFER, MEMORY_S,
                                             self.params.value("sediment.memory_in"))
        self._started_at = self.clock()
        self.reports.clear()
        self.log("SEDIMENT is listening: the last two minutes of the input show on the pads.")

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
        e = self.engine
        events = getattr(e, "memory_events", None) if e is not None else None
        fresh = False
        while events is not None and not events.empty():
            frame, peak, bright, _at = events.get_nowait()
            self.reports.append((peak, bright))
            self._frame = (frame, now)
            fresh = True
        if fresh:
            self._refresh()

    def _refresh(self) -> None:
        """Group the reports into the 64 pads. Report i from the end is i quarter seconds
        old; Memory length spreads the grid over 30-120 s."""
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

    def parameter_changed(self, pid: str) -> None:
        if pid.startswith(("sediment.speed_", "sediment.size_", "sediment.scatter_",
                           "sediment.level_")):
            n = int(pid.rsplit("_", 1)[1]) - 1
            layer = self.layers.get(n)
            if layer is not None:
                self.engine.synth_set(layer.node, self._layer_args(layer))
        elif pid == "sediment.memory_in" and self.node is not None and self.engine is not None:
            self.engine.memory_set(self.node, {"rec": self.params.value(pid)})
        elif pid == "sediment.length":
            self._refresh()

    # Playing (SD-B) -----------------------------------------------------------

    def _pad_slice(self, x: int, y: int) -> tuple:
        """(seconds ago of the pad's newest edge, its length) for the current length."""
        length = self.params.value("sediment.length")
        per_pad = length / ROWS / COLS
        return y * length / ROWS + (COLS - 1 - x) * per_pad, per_pad

    def _sr(self) -> float:
        e = self.engine
        return float(e.memory_frames_per_second()) if hasattr(e, "memory_frames_per_second") else 48000.0

    def _layer_args(self, layer: Layer) -> dict:
        n = layer.index + 1
        v = self.params.value
        p = layer.pressure
        return {"speed": v(f"sediment.speed_{n}"), "grain": v(f"sediment.size_{n}"),
                "scatter": v(f"sediment.scatter_{n}"), "density": 8 + 28 * p,
                "amp": LAYER_AMP * v(f"sediment.level_{n}") * (0.3 + 0.7 * layer.velocity)
                * (0.75 + 0.25 * p)}

    def handle_pad(self, event) -> None:
        if event.x is None or event.y is None:
            return
        key = (event.device, event.x, event.y)
        if event.kind == "press":
            self._press(key, event.x, event.y, max(1, event.value) / 127)
        elif event.kind == "release":
            for layer in list(self.layers.values()):
                if layer.pad == key:
                    self._release(layer)

    def _press(self, key: tuple, x: int, y: int, velocity: float) -> None:
        if self.node is None or self._frame is None:
            return                            # nothing recorded yet
        ago, span = self._pad_slice(x, y)
        ago = max(ago, NEWEST_S)
        filled = len(self.reports) / REPORTS_PER_S
        if ago >= filled:
            return                            # nothing recorded that long ago yet
        free = [i for i in range(LAYERS) if i not in self.layers]
        if free:
            index = free[0]
        else:                                 # a fifth press takes the quietest layer
            quietest = min(self.layers.values(), key=lambda l: (
                self.params.value(f"sediment.level_{l.index + 1}") * l.velocity, -l.at))
            index = quietest.index
            self._release(quietest, quick=True)
        sr = self._sr()
        frames = MEMORY_S * sr
        frame, at = self._frame
        now_frame = frame + (self.clock() - at) * sr
        start = ((now_frame - (ago + span) * sr) / frames) % 1.0
        layer = Layer(index, None, key, ago, self.clock(), span, velocity)
        args = self._layer_args(layer)
        args.update({"bufl": MEMORY_BUFFER, "bufr": MEMORY_BUFFER - 1, "start": start,
                     "span": span * sr / frames, "pan": (index - 1.5) * 0.25,
                     "attack": 0.02, "release": self.params.value("sediment.release")})
        layer.node = self.engine.synth_on("biome_sed_layer", args)
        self.layers[index] = layer

    def _release(self, layer: Layer, quick: bool = False) -> None:
        if self.layers.get(layer.index) is layer:
            del self.layers[layer.index]
        if layer.node is not None and self.engine is not None:
            if quick:
                self.engine.synth_kill(layer.node, 0.1)
            else:
                self.engine.synth_release(layer.node, self.params.value("sediment.release"))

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

    def device_disconnected(self, device: str) -> None:
        for layer in list(self.layers.values()):
            if layer.pad[0] == device:
                self._release(layer)

    @property
    def sounding(self) -> int:
        return len(self.layers)

    def _layer_pad(self, layer: Layer, now: float) -> tuple | None:
        """Where that moment is on the grid now (it settles down as it ages)."""
        length = self.params.value("sediment.length")
        age = layer.ago + (now - layer.at)
        if age >= length:
            return None
        per_row = length / ROWS
        y = int(age // per_row)
        x = COLS - 1 - int((age - y * per_row) // (per_row / COLS))
        return max(0, min(COLS - 1, x)), y

    # Output -------------------------------------------------------------------

    def led_state(self, device: str, driver) -> dict:
        leds = {}
        for y in range(ROWS):
            for x in range(COLS):
                level, bright = self.slices[y * COLS + x]
                r, g, b = colour_of(level, bright)
                leds[driver.led_index("pad", x, y)] = (r // 2, g // 2, b // 2)   # 0-127
        now = self.clock()
        pulse = 0.65 + 0.35 * math.sin(now * 2 * math.pi * 2)   # BIOME's own pulse (R4)
        for layer in self.layers.values():
            where = self._layer_pad(layer, now)
            if where is not None:
                k = pulse * (0.7 + 0.3 * layer.pressure)
                leds[driver.led_index("pad", *where)] = tuple(
                    int(c * k) // 2 for c in LAYER_COLOURS[layer.index])
        return leds

    def visual_state(self) -> dict:
        length = self.params.value("sediment.length")
        return {
            "strata": tuple((round(l, 3), round(b, 3)) for l, b in self.slices),
            "memory_length": length,
            "memory_filled": min(MEMORY_S, len(self.reports) / REPORTS_PER_S),
            "listening": self.node is not None,
            "layers": tuple((l.index, self._layer_pad(l, self.clock())) for l in self.layers.values()),
        }
