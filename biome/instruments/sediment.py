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

Nothing plays yet: pads, fossils and layers come in SD-B and SD-C. Which input is
recorded is chosen on the System page ("Sound in"), the UMC22 or the Mac's own line in.
"""

from __future__ import annotations

import collections
import math

from ..core.parameters import Parameter
from .base import Instrument

MEMORY_BUFFER = 98             # below the recorder's 99 and the sample bank's 100-899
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

    # Description --------------------------------------------------------------

    @classmethod
    def parameters(cls) -> list:
        return [
            Parameter("sediment.memory_in", "Memory in", 0.0, 1.0, 1.0),
            Parameter("sediment.length", "Memory length", 30.0, MEMORY_S, MEMORY_S,
                      unit="s", step=15.0),
        ]

    @classmethod
    def describe_controls(cls, mapping: dict) -> str:
        return ("SEDIMENT (SD-A): the pads show the last two minutes of the line input, "
                "newest at the top right. Nothing plays yet.")

    def control_groups(self) -> tuple:
        return (("Memory", None, ("sediment.memory_in", "sediment.length")),)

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
            _frame, peak, bright, _at = events.get_nowait()
            self.reports.append((peak, bright))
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
        if pid == "sediment.memory_in" and self.node is not None and self.engine is not None:
            self.engine.memory_set(self.node, {"rec": self.params.value(pid)})
        elif pid == "sediment.length":
            self._refresh()

    # Output -------------------------------------------------------------------

    def led_state(self, device: str, driver) -> dict:
        leds = {}
        for y in range(ROWS):
            for x in range(COLS):
                level, bright = self.slices[y * COLS + x]
                r, g, b = colour_of(level, bright)
                leds[driver.led_index("pad", x, y)] = (r // 2, g // 2, b // 2)   # 0-127
        return leds

    def visual_state(self) -> dict:
        length = self.params.value("sediment.length")
        return {
            "strata": tuple((round(l, 3), round(b, 3)) for l, b in self.slices),
            "memory_length": length,
            "memory_filled": min(MEMORY_S, len(self.reports) / REPORTS_PER_S),
            "listening": self.node is not None,
        }
