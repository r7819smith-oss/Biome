"""RESONANCE Rhythm mode, RS-D: the loop (DESIGN_SPEC 7.5 "Rhythm mode", R12).

In Rhythm mode the sculpture becomes a kit (see resonance.py `KIT`), and the hits you play
while recording are remembered as a loop on BIOME's own tempo (not hard-quantised: how much
of your timing stays is `Quantise`). This module is only the loop's bookkeeping, with no
audio and no clock of its own: the instrument feeds it elapsed beats and plays what comes
back. Generative development of the loop (ratchets, dropout, drift, glitch, crawling
energy) is RS-E.

Positions are in beats from the start of the loop (4 beats = 1 bar). While recording, the
loop keeps going round; a hit played in a pass is not played back until the next pass (it
would sound twice), and every pass adds to what is there (overdub).
"""

from __future__ import annotations

from dataclasses import dataclass

MAX_EVENTS = 256
GRID_BEATS = 0.25              # sixteenth notes: what "snapped" means
BEATS_PER_BAR = 4.0


@dataclass
class Hit:
    pos: float                 # beats from the start of the loop
    obj: int                   # which object
    velocity: float            # 0-1
    place: float               # 0-1, where it was struck
    born: int                  # the pass it was played in: it plays back from the next one


class Loop:
    def __init__(self) -> None:
        self.hits: list[Hit] = []
        self.bars = 2
        self.phase = 0.0       # beats into the loop
        self.passes = 0        # completed passes since it started
        self.running = False
        self.recording = False

    @property
    def length(self) -> float:
        return self.bars * BEATS_PER_BAR

    def __len__(self) -> int:
        return len(self.hits)

    def progress(self) -> float:
        return min(1.0, self.phase / self.length) if self.length else 0.0

    def start_recording(self, bars: int) -> None:
        """Start recording. With nothing in the loop it starts from the top; with a loop
        already going, it keeps going and the new hits are added (overdub)."""
        if not self.running or not self.hits:
            self.bars = max(1, int(bars))
            self.phase, self.passes = 0.0, 0
        self.running = True
        self.recording = True

    def stop_recording(self) -> None:
        self.recording = False
        if not self.hits:
            self.running = False

    def stop(self) -> None:
        """Pause: the loop is kept, the clock stops."""
        self.recording = False
        self.running = False

    def resume(self) -> None:
        if self.hits:
            self.running = True
            self.phase, self.passes = 0.0, 0
            for h in self.hits:
                h.born = -1

    def clear(self) -> None:
        self.hits.clear()
        self.recording = self.running = False
        self.phase, self.passes = 0.0, 0

    def record(self, obj: int, velocity: float, place: float, grid: float | None) -> bool:
        """Remember a hit played now. `grid` is the quantise step in beats (0.25 = sixteenth,
        4 = one bar), or None to keep the hit's own timing. False if the loop is full or not
        recording."""
        if not (self.recording and self.running) or len(self.hits) >= MAX_EVENTS:
            return False
        pos = round(self.phase / grid) * grid if grid else self.phase
        self.hits.append(Hit(pos % self.length, obj, max(0.05, min(1.0, velocity)), place, self.passes))
        return True

    def set_bars(self, bars: int) -> None:
        """Change the loop length. Shorter folds the hits that fall past the end back in."""
        bars = max(1, int(bars))
        if bars == self.bars:
            return
        self.bars = bars
        for h in self.hits:
            h.pos %= self.length
        if self.phase >= self.length:
            self.phase = 0.0

    def duplicate(self, max_bars: int = 4) -> bool:
        """Double the loop: the hits are copied into a second half, and the length doubles
        (1 to 2 to 4 bars). False at the longest length or when there is no room."""
        new_bars = self.bars * 2
        if not self.hits or new_bars > max_bars or len(self.hits) * 2 > MAX_EVENTS:
            return False
        shift = self.length
        copies = [Hit(h.pos + shift, h.obj, h.velocity, h.place, h.born) for h in self.hits]
        self.bars = new_bars
        self.hits += copies
        return True

    def advance(self, beats: float) -> list[Hit]:
        """Move on by `beats`; the hits passed over, in order, that may be played now."""
        if not self.running or beats <= 0:
            return []
        old, new = self.phase, self.phase + beats
        due: list[Hit] = []
        length = self.length
        if new < length:
            due = [h for h in self.hits if old <= h.pos < new and h.born < self.passes]
            self.phase = new
        else:
            due = [h for h in self.hits if h.pos >= old and h.born < self.passes]
            self.passes += 1
            self.phase = new - length
            if self.phase >= length:                  # a very long stall: do not spin
                self.phase = 0.0
            due += [h for h in self.hits if h.pos < self.phase and h.born < self.passes]
        due.sort(key=lambda h: h.pos)
        return due

    # State (scenes) ------------------------------------------------------------------

    def save(self) -> dict:
        return {"bars": self.bars, "hits": [[round(h.pos, 4), h.obj, round(h.velocity, 3),
                                             round(h.place, 3)] for h in self.hits]}

    def restore(self, state: dict, objects: int) -> None:
        self.clear()
        if not isinstance(state, dict):
            return
        bars = state.get("bars")
        self.bars = bars if isinstance(bars, int) and 1 <= bars <= 8 else 2
        for item in (state.get("hits") or [])[:MAX_EVENTS]:
            try:
                pos, obj, vel, place = item
                if isinstance(obj, int) and 0 <= obj < objects:
                    self.hits.append(Hit(float(pos) % self.length, obj,
                                         max(0.05, min(1.0, float(vel))),
                                         max(0.0, min(1.0, float(place))), -1))
            except (TypeError, ValueError):
                continue
