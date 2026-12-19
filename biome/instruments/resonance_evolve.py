"""RESONANCE Rhythm mode, RS-K3: Evolve, a slow arc over bars that moves the loop's
development up and back down by itself (proposal depth/resonance-rhythm-v2.md).

No audio and no clock: the instrument asks `arc(shape, u)` for where it is in the cycle
(u runs 0 to 1 over the cycle's bars) and `Wander` for a slow bounded drift, and
turns that into extra Ratchet and Glitch ("busy") or extra Dropout ("sparse"). Every
shape is continuous and comes back to where it started, so nothing ever steps.
"""

from __future__ import annotations

import math
import random

SHAPES = ("Hold", "Build", "Break", "Return")
CYCLE_BARS = (4, 8, 16)
FOLLOW_BARS = (0, 2, 4, 8)            # 0 = Follow off
WANDER_BEATS = 8.0                    # the drift's time constant
WANDER_DEPTH = 0.1                    # and how far it moves the arc (a tenth of full)
SMOOTH_BEATS = 1.0                    # a change of setting glides over about this long


def _ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def arc(shape: int, u: float) -> tuple[float, float]:
    """(busy, sparse), each 0 to 1, at cycle position u (0 to 1). Continuous, and equal at
    u = 0 and u = 1, so a cycle joins its neighbour without a step.
      Hold: nothing moves.
      Build: more ratchets and glitches, rising for three quarters of the cycle then easing
        back over the last quarter to the loop as played.
      Break: the loop thins (more dropouts) and fills back in.
      Return: starts developed, settles to the loop as played in the middle, and swells again."""
    u = u % 1.0
    if shape == 1:
        return (_ease(u / 0.75) if u < 0.75 else 1 - _ease((u - 0.75) / 0.25)), 0.0
    if shape == 2:
        return 0.0, math.sin(math.pi * u) ** 2
    if shape == 3:
        return 0.5 * (1 + math.cos(2 * math.pi * u)), 0.0
    return 0.0, 0.0


class Wander:
    """A slow, bounded drift in -1 to 1: low-pass filtered noise that is steered back to the
    middle, so it only ever leans a little, slowly. This is the "chaos of growth" of
    01-tone-and-movement.md, not stepped randomness."""

    def __init__(self, rng: random.Random) -> None:
        self.rng = rng
        self.value = 0.0

    def step(self, beats: float) -> float:
        if beats > 0:
            k = min(1.0, beats / WANDER_BEATS)
            self.value += (-self.value) * k + self.rng.uniform(-1, 1) * math.sqrt(k)   # steered back; steps scale with time
            self.value = max(-1.0, min(1.0, self.value))
        return self.value


class Smooth:
    """A one-pole glide, so Evolve's output never steps when a setting changes."""

    def __init__(self) -> None:
        self.busy = self.sparse = 0.0

    def step(self, busy: float, sparse: float, beats: float) -> tuple[float, float]:
        k = min(1.0, max(0.0, beats) / SMOOTH_BEATS)
        self.busy += (busy - self.busy) * k
        self.sparse += (sparse - self.sparse) * k
        return self.busy, self.sparse
