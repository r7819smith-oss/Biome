"""Ecosystem signals and relationships (Living Ecosystems, Stage C; proposal
/mnt/project-files/ecosystem/ecosystem-proposal.md section 2 and 4).

Instruments tell the session what they are doing as small events ("an ORBITAL collision here, this hard")
and a relationship decides, gently and within limits, whether another instrument hears of it. No audio is
routed; everything runs on the control thread (AD-3).

Rules every relationship obeys (enforced here, not left to each one):

- Strength 0 is off (the default). A master switch bypasses them all.
- An event is only ever acted on for a few seconds, and the waiting list is short (EVENT_KEEP).
- Each relationship has its own rate limit (a token bucket) and a hard ceiling per second.
- An event made by a relationship (hops 1) is never acted on by a relationship that makes events again
  beyond MAX_HOPS, so a chain cannot loop.
- Nothing happens while the computer is busy (DSP over BUSY_DSP) or while either instrument is not playing
  or is muted in the mixer.
"""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, field

EVENT_KEEP = 32            # events waiting at most
EVENT_LIFE_S = 1.5         # an older event is dropped, never acted on late
MAX_HOPS = 2               # an event may pass through at most two relationships
BUSY_DSP = 55.0            # relationships rest above this DSP load (%)


@dataclass
class Event:
    kind: str                       # "collision"
    source: str                     # instrument id
    t: float
    hops: int = 0                   # 0: from an instrument itself; 1: caused by a relationship
    data: dict = field(default_factory=dict)


class Signals:
    """The board instruments write events to. `emit` is cheap and never blocks."""

    def __init__(self, clock):
        self.clock = clock
        self.events: deque = deque(maxlen=EVENT_KEEP)

    def emit(self, kind: str, source: str, hops: int = 0, **data) -> None:
        self.events.append(Event(kind, source, self.clock(), hops, data))

    def take(self, now: float) -> list:
        """Everything waiting that is still fresh; the board is emptied."""
        out = [e for e in self.events if now - e.t <= EVENT_LIFE_S]
        self.events.clear()
        return out


class Bucket:
    """A token bucket: `rate` events a second on average, at most `burst` at once."""

    def __init__(self, rate: float, burst: float):
        self.rate, self.burst, self.tokens, self.at = rate, burst, burst, None

    def allow(self, now: float) -> bool:
        if self.at is not None:
            self.tokens = min(self.burst, self.tokens + (now - self.at) * self.rate)
        self.at = now
        if self.tokens >= 1.0:
            self.tokens -= 1.0
            return True
        return False


class Struck:
    """ORBITAL to RESONANCE: a collision (and, softer, each of ORBITAL's own notes: a close pass, a whole orbit)
    strikes the sculpture where it happened.

    The orbit space and the sculpture are both 8 x 8 pads, so a collision at a pad strikes the object that pad
    belongs to, at that pad's place on it. The strike is softer than a hand's: at most `CAP` of full force,
    scaled by Strength, with a rate limit of about two a second."""

    id = "struck"
    name = "Struck"
    source, dest = "orbital", "resonance"
    param = "connect.struck"
    CAP = 0.8                       # the greatest force, of a full strike (0.11.3a2: was 0.5, too quiet to tell)
    NOTE_SHARE = 0.6                # ORBITAL's own notes (a close pass, a whole orbit) strike this share as hard as a collision
    RATE, BURST = 2.5, 3.0          # strikes a second on average, and at most this many at once
    POWER_FULL = 2.0                # a collision closing at this speed (pads a second) is "hard"

    def __init__(self):
        self.bucket = Bucket(self.RATE, self.BURST)
        self.fired = 0
        self.last = None

    def handle(self, event: Event, strength: float, session, now: float) -> bool:
        if event.kind not in ("collision", "note") or event.source != self.source or event.hops >= MAX_HOPS:
            return False
        dest = session.player(self.dest)
        if dest is None or session.mix_of(self.dest)["mute"]:
            return False
        if not self.bucket.allow(now):
            return False
        from ..instruments.resonance import object_of_pad, place_of_pad
        x = int(max(0, min(7, event.data.get("x", 4))))
        y = int(max(0, min(7, event.data.get("y", 4))))
        power = max(0.0, min(1.0, float(event.data.get("power", 0.3)) / self.POWER_FULL))
        velocity = self.CAP * strength ** 0.7 * (0.5 + 0.5 * power) * (1.0 if event.kind == "collision" else self.NOTE_SHARE)
        if velocity < 0.04:
            return False
        ok = dest.strike(object_of_pad(x, y), place_of_pad(x, y), velocity, hops=event.hops + 1)
        if ok:
            self.fired += 1
            self.last = now
        return ok


class Relationships:
    """The relationships that exist, run from the session's tick."""

    def __init__(self, session):
        self.session = session
        self.signals = Signals(session.clock)
        self.all = [Struck()]
        self.logged: set = set()
        self._told_at: dict = {}

    def step(self, now: float) -> None:
        events = self.signals.take(now)
        if not events:
            return
        s = self.session
        params = s.params
        self.warn_if_stranded(now)
        if "connect.master" not in params or int(params.value("connect.master")) == 0:
            return
        if float(getattr(s.engine, "dsp_avg", 0.0) or 0.0) >= BUSY_DSP:
            return
        for rel in self.all:
            if rel.param not in params:
                continue
            strength = float(params[rel.param].value)
            if strength <= 0.0:
                continue
            for event in events:
                if rel.handle(event, strength, s, now) and rel.id not in self.logged:
                    self.logged.add(rel.id)
                    s.log(f"Connections: {rel.name} has begun ({rel.source} to {rel.dest}).")

    def status(self) -> dict:
        return {r.id: {"fired": r.fired} for r in self.all}

    def status_text(self) -> str:
        """One plain line for the System page and the iPad: is Struck working, and if not, why not."""
        s, p = self.session, self.session.params
        if "connect.master" not in p:
            return ""
        if int(p.value("connect.master")) == 0:
            return "Connections are Off: nothing passes between instruments."
        lines = []
        for rel in self.all:
            if rel.param not in p:
                continue
            if float(p[rel.param].value) <= 0.0:
                lines.append(f"{rel.name} is off (Strength 0).")
            elif s.player(rel.source) is None:
                lines.append(f"{rel.name} waits: {rel.source.upper()} is not playing.")
            elif s.player(rel.dest) is None:
                lines.append(f"{rel.name} waits: {rel.dest.upper()} is not playing. Start it from the Instruments page "
                             f"(Shift + its pad) so it can answer.")
            elif s.mix_of(rel.dest)["mute"]:
                lines.append(f"{rel.name} waits: {rel.dest.upper()} is muted in the mixer.")
            elif float(getattr(s.engine, "dsp_avg", 0.0) or 0.0) >= BUSY_DSP:
                lines.append(f"{rel.name} is resting: the computer is busy.")
            else:
                lines.append(f"{rel.name} is on: {rel.fired} strike{'s' if rel.fired != 1 else ''} so far.")
        return " ".join(lines)

    def warn_if_stranded(self, now: float) -> None:
        """A Strength is up but the other instrument is not there: say so in the log now and then."""
        s = self.session
        for rel in self.all:
            if rel.param in s.params and float(s.params[rel.param].value) > 0 and s.player(rel.source) is not None \
                    and s.player(rel.dest) is None and now - self._told_at.get(rel.id, -1e9) > 60.0:
                self._told_at[rel.id] = now
                s.log(f"Connections: {rel.name} is up but {rel.dest.upper()} is not playing, so nothing answers. "
                      f"Start it from the Instruments page.")


__all__ = ["Signals", "Relationships", "Struck", "Bucket", "Event"]
