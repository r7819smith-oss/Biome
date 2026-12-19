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
import random

MAX_EVENTS = 128               # hits in one pattern (0.10.9a3 RS-K2: four patterns, so half of 0.10.9a2's 256)
PATTERNS = 4                   # A to D
PATTERN_NAMES = "ABCD"
VARIATION_MOVE = 0.25          # a varied hit sits at most one sixteenth from where the root pattern had it
GRID_BEATS = 0.25              # sixteenth notes: what "snapped" means
BEATS_PER_BAR = 4.0


@dataclass
class Hit:
    pos: float                 # beats from the start of the loop
    obj: int                   # which object
    velocity: float            # 0-1
    place: float               # 0-1, where it was struck
    born: int                  # the pass it was played in: it plays back from the next one
    ref_pos: float | None = None   # RS-K2 Variation: where the root pattern had it (None: not from a variation)
    ref_vel: float | None = None
    ghost: bool = False            # RS-K2 Variation: a quiet added hit


class Loop:
    def __init__(self) -> None:
        self.hits: list[Hit] = []
        self.bars = 2
        self.phase = 0.0       # beats into the loop
        self.passes = 0        # completed passes since it started
        self.running = False
        self.recording = False
        # RS-K2 patterns: the live pattern is self.hits/self.bars; the bank holds the others (and a
        # stale copy of the live one, refreshed by `sync`). A change waits for the bar line.
        self.bank: list[dict] = [{"bars": 2, "hits": []} for _ in range(PATTERNS)]
        self.active = 0
        self.pending: int | None = None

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
        """Clear the pattern being played (the other three stay)."""
        self.hits.clear()
        self.pending = None
        self.recording = self.running = False
        self.phase, self.passes = 0.0, 0

    def clear_all(self) -> None:
        self.clear()
        self.bank = [{"bars": 2, "hits": []} for _ in range(PATTERNS)]
        self.active = 0

    # Patterns (RS-K2) -----------------------------------------------------------------

    def sync(self) -> None:
        """Copy the live pattern into the bank (so the bank is whole when read or saved)."""
        self.bank[self.active] = {"bars": self.bars, "hits": [self._copy(h) for h in self.hits]}

    @staticmethod
    def _copy(h: Hit, born: int | None = None) -> Hit:
        return Hit(h.pos, h.obj, h.velocity, h.place, h.born if born is None else born,
                   h.ref_pos, h.ref_vel, h.ghost)

    def filled(self) -> list[bool]:
        self.sync()
        return [bool(p["hits"]) for p in self.bank]

    def request(self, n: int) -> bool:
        """Ask for pattern n (0-3); it starts at the next bar line. Asking for the one already
        playing cancels a waiting change. False if n is not a pattern."""
        if not 0 <= n < PATTERNS:
            return False
        if not self.running:
            self._switch(n)                    # nothing is playing: no bar line to wait for
            return True
        self.pending = None if n == self.active else n
        return True

    def _switch(self, n: int) -> None:
        self.sync()
        self.pending = None
        pat = self.bank[n]
        self.active = n
        self.hits = [self._copy(h, born=-1) for h in pat["hits"]]
        if pat["hits"]:
            self.bars = pat["bars"]
        self.phase = (round(self.phase / BEATS_PER_BAR) * BEATS_PER_BAR) % self.length

    def copy_to_next(self) -> int | None:
        """Copy the live pattern over the next one (D wraps to A). The target's number, or None."""
        if not self.hits:
            return None
        self.sync()
        target = (self.active + 1) % PATTERNS
        self.bank[target] = {"bars": self.bars, "hits": [self._copy(h) for h in self.hits]}
        return target

    def vary(self, rng: random.Random) -> int | None:
        """A gently changed copy of the live pattern in the next slot (D wraps to A). Each hit may
        sit one sixteenth either side of where the ROOT pattern had it, never further (so a chain of
        Variations stays close to the pattern it began from); about 1 in 12 hits drops out; velocities
        stay within about 12% of the root's; a few quiet ghost hits are added (at most about 10%).
        The target's number, or None when there is nothing to vary."""
        if not self.hits:
            return None
        self.sync()
        target = (self.active + 1) % PATTERNS
        length = self.length
        real = [h for h in self.hits if not h.ghost]
        new: list[Hit] = []
        for h in self.hits:
            if h.ghost:
                if rng.random() < 0.5:                  # last time's ghosts mostly fade away
                    continue
            elif len(real) > 3 and rng.random() < 0.08:
                continue
            ref_pos = h.ref_pos if h.ref_pos is not None else h.pos
            ref_vel = h.ref_vel if h.ref_vel is not None else h.velocity
            move = 0.0 if h.ghost else rng.choices((-VARIATION_MOVE, 0.0, VARIATION_MOVE), (15, 70, 15))[0]
            vel = max(0.05, min(1.0, ref_vel * (1 + rng.uniform(-0.12, 0.08))))
            new.append(Hit((ref_pos + move) % length, h.obj, vel, h.place, -1, ref_pos, ref_vel, h.ghost))
        ghosts = min(3, int(len(real) * 0.1 + rng.random()))
        taken = {(round(h.pos / GRID_BEATS), h.obj) for h in new}
        for _ in range(ghosts):
            src = rng.choice(real)
            slot = rng.randrange(int(length / GRID_BEATS))
            if (slot, src.obj) in taken or len(new) >= MAX_EVENTS:
                continue
            taken.add((slot, src.obj))
            vel = rng.uniform(0.18, 0.3)
            new.append(Hit(slot * GRID_BEATS, src.obj, vel, rng.random(), -1, slot * GRID_BEATS, vel, True))
        self.bank[target] = {"bars": self.bars, "hits": new}
        return target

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
        """Move on by `beats`; the hits passed over, in order, that may be played now. A waiting
        pattern change happens exactly at the next bar line, inside the step."""
        if not self.running or beats <= 0:
            return []
        if self.pending is None:
            return self._advance_raw(beats)
        to_bar = BEATS_PER_BAR - (self.phase % BEATS_PER_BAR)
        if to_bar <= 1e-9:
            to_bar = BEATS_PER_BAR
        if beats < to_bar - 1e-9:
            return self._advance_raw(beats)
        due = self._advance_raw(to_bar)
        self._switch(self.pending)
        if beats - to_bar > 1e-9:
            due += self._advance_raw(beats - to_bar)
        return due

    def _advance_raw(self, beats: float) -> list[Hit]:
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
        self.sync()
        enc = lambda hits: [[round(h.pos, 4), h.obj, round(h.velocity, 3), round(h.place, 3)] for h in hits]
        return {"bars": self.bars, "hits": enc(self.hits), "active": self.active,
                "patterns": [{"bars": p["bars"], "hits": enc(p["hits"])} for p in self.bank]}

    def _load_hits(self, items, bars: int, objects: int) -> list[Hit]:
        out: list[Hit] = []
        length = bars * BEATS_PER_BAR
        for item in (items or [])[:MAX_EVENTS]:
            try:
                pos, obj, vel, place = item
                if isinstance(obj, int) and 0 <= obj < objects:
                    out.append(Hit(float(pos) % length, obj, max(0.05, min(1.0, float(vel))),
                                   max(0.0, min(1.0, float(place))), -1))
            except (TypeError, ValueError):
                continue
        return out

    def restore(self, state: dict, objects: int) -> None:
        self.clear_all()
        if not isinstance(state, dict):
            return
        valid = lambda b: b if isinstance(b, int) and 1 <= b <= 8 else 2
        patterns = state.get("patterns")
        if isinstance(patterns, list) and len(patterns) == PATTERNS:
            for i, pat in enumerate(patterns):
                if isinstance(pat, dict):
                    bars = valid(pat.get("bars"))
                    self.bank[i] = {"bars": bars, "hits": self._load_hits(pat.get("hits"), bars, objects)}
            active = state.get("active")
            self.active = active if isinstance(active, int) and 0 <= active < PATTERNS else 0
            self.bars = self.bank[self.active]["bars"]
            self.hits = [self._copy(h) for h in self.bank[self.active]["hits"]]
        else:                                            # a scene saved before patterns: it is pattern A
            self.bars = valid(state.get("bars"))
            self.hits = self._load_hits(state.get("hits"), self.bars, objects)
            self.sync()
