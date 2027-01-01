"""0.12.50a1 (Living Ecosystems Stage E2): choosing and changing a memory for MYCELIUM to bring back.

Pure functions and one small scheduler; no sound here. The session asks `Replayer.step` now and then; it returns a
`Plan` (what to play and how it was changed) only when everything is calm. MYCELIUM plays the plan softly through its
own Bloom voice (instruments/mycelium_memory.py). Plan: /mnt/project-files/ecosystem/musical-memory-plan.md.

How a memory is changed so it is not a repeat: moved to another note of the CURRENT Key and Scale (by scale steps),
thinned to 30-60% of its notes (at most MAX_NOTES), and slowed to half to two thirds speed.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

MIN_AGE_S = 300.0                 # a memory must be at least 5 minutes old
FAVOUR_S = (600.0, 2400.0)        # ... and is favoured between 10 and 40 minutes old
GAP_S = (300.0, 600.0)            # 5 to 10 minutes between replays (scaled by Strength)
MAX_NOTES = 3                     # voices at once
KEEP = (0.3, 0.6)                 # share of the notes kept
SLOW = (0.5, 0.67)                # speed
FAST_MIN_AGE_S, FAST_FIRST_S, FAST_GAP_S = 45.0, (30.0, 50.0), (60.0, 120.0)   # TEST ONLY (memory.fast)
MIN_CALM = 0.35                   # the climate must be at least this calm
MAX_DSP = 40.0                    # and the computer this idle (%)
ROW_DEGREES = 2                   # as MYCELIUM: degree = x + 2 * (7 - y)
TOP_DEGREE = 7 + ROW_DEGREES * 7


def scale_len(steps) -> int:
    return len(steps) if steps else 7           # the harmonic series has no scale steps: treat it as seven


def shifts(n: int) -> list:
    """(words, scale steps, weight): a fifth or an octave most often, a third sometimes."""
    fifth, third = max(1, round(n * 7 / 12)), max(1, round(n * 4 / 12))
    return [("up a fifth", fifth, 3), ("down a fifth", -fifth, 3), ("up an octave", n, 2),
            ("down an octave", -n, 2), ("up a third", third, 1), ("down a third", -third, 1)]


def degree_of(x: int, y: int) -> int:
    return x + ROW_DEGREES * (7 - y)


def cell_of(degree: int, prefer_x: int = 3) -> tuple[int, int]:
    """A field square with this scale degree (0 to TOP_DEGREE), as near column prefer_x as it can be."""
    degree = max(0, min(TOP_DEGREE, degree))
    xs = sorted((x for x in range(8) if (degree - x) % ROW_DEGREES == 0 and 0 <= (degree - x) // ROW_DEGREES <= 7),
                key=lambda x: abs(x - prefer_x))
    x = xs[0]
    return x, 7 - (degree - x) // ROW_DEGREES


INSTRUMENTS = ("mycelium", "orbital", "resonance")
NAMES = {"mycelium": "MYCELIUM", "orbital": "ORBITAL", "resonance": "RESONANCE"}
ORBITAL_FAMILY_START = (7, 5, 9, 5)       # as instruments/orbital.py FAMILY_START (a note's lowest scale step)
RESONANCE_OBJECTS = 16                    # objects 0-15, degree = column + 4 * (3 - row)


@dataclass
class Plan:
    instrument: str
    age_s: float                   # how old the memory was
    source: int                    # notes it held
    shift_words: str
    slow: float
    notes: list                    # [(x, y, energy)] to play, already moved
    text: str                      # the on-screen description


def pick_moment(moments, now: float, rng: random.Random, instrument: str = "mycelium", min_age: float = MIN_AGE_S):
    """A moment at least MIN_AGE_S old that kept notes for this instrument; older-than-5-minutes ones in the
    10-40 minute range and calm ones are favoured. None if there is none."""
    best, weights = [], []
    for m in moments:
        age = now - m.t
        if age < min_age or not m.notes.get(instrument):
            continue
        w = 0.3 + 1.0 * m.calm
        if FAVOUR_S[0] <= age <= FAVOUR_S[1]:
            w *= 3.0
        best.append(m)
        weights.append(w)
    return rng.choices(best, weights)[0] if best else None


def _fold(d: int, step: int, top: int) -> int:
    """Move degree d by step; off the top or bottom, go the other way (an octave-ish fold), else clamp."""
    out = d + step
    if not 0 <= out <= top:
        other = d - step
        out = other if 0 <= other <= top else max(0, min(top, out))
    return out


def move_note(instrument: str, note: tuple, step: int, n: int) -> tuple:
    """One remembered note, moved `step` scale steps. Notes: MYCELIUM (x, y, energy), ORBITAL (family, degree,
    octave, pan, energy), RESONANCE (object, velocity, place)."""
    if instrument == "mycelium":
        x, y, energy = note
        cx, cy = cell_of(_fold(degree_of(int(x), int(y)), step, TOP_DEGREE), int(x))
        return (cx, cy, float(energy))
    if instrument == "orbital":
        family, degree, octave, pan, energy = note
        d = int(degree) + step
        if ORBITAL_FAMILY_START[int(family) % 4] + d < 0:
            d += n                                      # below the bottom: up an octave's worth of steps
        return (int(family), d, int(octave), float(pan), float(energy))
    obj, vel, place = note                              # resonance
    d = _fold((int(obj) % 4) + 4 * (3 - int(obj) // 4), step, RESONANCE_OBJECTS - 1)
    return ((3 - d // 4) * 4 + d % 4, float(vel), float(place))


def make_plan(moment, now: float, steps, rng: random.Random, instrument: str = "mycelium") -> Plan | None:
    notes = [tuple(n) for n in moment.notes.get(instrument, ())]
    if not notes:
        return None
    n = scale_len(steps)
    choice = rng.choices(shifts(n), [s[2] for s in shifts(n)])[0]
    words, step = choice[0], choice[1]
    keep = max(1, min(MAX_NOTES, round(len(notes) * rng.uniform(*KEEP))))
    kept = rng.sample(notes, keep)
    moved = [move_note(instrument, note, step, n) for note in kept]
    slow = rng.uniform(*SLOW)
    age = now - moment.t
    text = (f"playing back a moment from {age / 60:.0f} min ago on {NAMES.get(instrument, instrument)}: moved {words}, "
            f"kept {keep} of {len(notes)} note{'s' if len(notes) != 1 else ''}, slowed to {slow * 100:.0f}% speed.")
    return Plan(instrument, age, len(notes), words, slow, moved, text)


class Replayer:
    """Decides when. Rare (5 to 10 minutes apart, a little sooner at high Strength), calm moments only."""

    def __init__(self, rng: random.Random | None = None):
        self.rng = rng or random.Random()
        self.due: float | None = None
        self.was_on = False
        self.count = 0
        self.last_text = ""
        self.playing_until = 0.0
        self.block = ""                  # why a due replay found nothing to play (for the log)

    def is_due(self, now: float) -> bool:
        return self.was_on and self.due is not None and now >= self.due and now >= self.playing_until

    def _wait(self, now: float, strength: float, span=GAP_S, fast: bool = False) -> None:
        if fast:
            self.due = now + self.rng.uniform(*span)
        else:
            self.due = now + self.rng.uniform(*span) * (1.3 - 0.6 * max(0.0, min(1.0, strength)))

    def reset(self, now: float, strength: float = 0.5) -> None:
        """Settle or a scene recall: a fresh quiet time."""
        self.playing_until = 0.0
        self._wait(now, strength)

    def step(self, now: float, on: bool, strength: float, ready, moments, steps, fast: bool = False) -> Plan | None:
        """`fast` is the TEST ONLY switch: first replay in under a minute, then 1 to 2 minutes apart, memories 45 s old
        allowed. Every other rule is unchanged."""
        if not on:
            self.was_on, self.due = False, None
            return None
        if not self.was_on:
            self.was_on = True
            self._wait(now, strength, FAST_FIRST_S if fast else GAP_S, fast)
            return None
        if self.due is None:
            self._wait(now, strength, FAST_GAP_S if fast else GAP_S, fast)
        if now < self.due or now < self.playing_until:
            return None
        targets = ["mycelium"] if ready is True else [] if ready is False else list(ready)   # instruments ready now
        if not targets:
            self.due = now + 20.0
            return None
        self.rng.shuffle(targets)
        min_age = FAST_MIN_AGE_S if fast else MIN_AGE_S
        moment, instrument = None, None
        for instrument in targets:
            moment = pick_moment(moments, now, self.rng, instrument, min_age)
            if moment is not None:
                break
        if moment is None:
            self.due = now + 30.0           # nothing old enough to remember yet
            old = [m for m in moments if now - m.t >= min_age]
            named = "/".join(NAMES[i] for i in targets)
            self.block = (f"no moment old enough with {named} notes yet ({len(moments)} kept, {len(old)} old enough, "
                          f"{sum(1 for m in moments if any(m.notes.get(i) for i in targets))} with notes for it)")
            return None
        plan = make_plan(moment, now, steps, self.rng, instrument)
        if plan is None:
            self.due = now + 30.0
            return None
        self.count += 1
        self.block = ""
        self.last_text = plan.text
        self._wait(now, strength, FAST_GAP_S if fast else GAP_S, fast)
        return plan
