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
import random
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
        self.levels: dict = {}          # (source, name) -> latest 0..1 value, with the time it was set

    def set_level(self, source: str, name: str, value: float) -> None:
        self.levels[(source, name)] = (max(0.0, min(1.0, float(value))), self.clock())

    def level(self, source: str, name: str, now: float, max_age: float = 3.0) -> float | None:
        """The latest value, or None if the source has not said anything lately (it stopped playing)."""
        got = self.levels.get((source, name))
        return got[0] if got is not None and now - got[1] <= max_age else None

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


class Shelter:
    """MYCELIUM to ORBITAL, slowly (a level, not events). How lively the colony is (organisms and their energy,
    averaged over about 20 s) leans ORBITAL's own local climate.

    Strength goes both ways, so one mechanism gives two ecological behaviours: above 0, symbiosis (a lively colony makes
    livelier orbits); below 0, competition (a lively colony calms the orbits). The lean is added to ORBITAL's climate
    after its own slow following, eased in over a few seconds, and never beyond +-NUDGE_MAX of a dial."""

    id = "shelter"
    name = "Shelter"
    source, dest = "mycelium", "orbital"
    param = "connect.shelter"
    NUDGE_MAX = 0.6                  # Energy, at full Strength and a full colony
    VITALITY_TAU_S = 20.0            # the colony's liveliness is averaged over about this long
    EASE_S = 4.0                     # the nudge arrives and leaves over about this long
    bipolar = True

    def __init__(self):
        self.vitality = 0.0
        self.nudge = 0.0
        self.at = None
        self.fired = 0

    def step(self, session, board, strength: float, now: float, active: bool) -> list | None:
        """Advance; returns ORBITAL's local climate lean [energy, density, stability, rate], or None if it is zero."""
        dt = 0.0 if self.at is None else min(1.0, now - self.at)
        self.at = now
        seen = board.level(self.source, "vitality", now)
        if seen is not None:
            self.vitality += (seen - self.vitality) * (1.0 - math.exp(-dt / self.VITALITY_TAU_S))
        else:
            self.vitality += (0.0 - self.vitality) * (1.0 - math.exp(-dt / self.VITALITY_TAU_S))
        playing = session.player(self.source) is not None and session.player(self.dest) is not None
        want = strength * self.vitality * self.NUDGE_MAX if active and playing and seen is not None else 0.0
        self.nudge += (want - self.nudge) * (1.0 - math.exp(-dt / self.EASE_S))
        if abs(self.nudge) < 0.002:
            self.nudge = 0.0
            return None
        # symbiosis lifts Energy and, a little, Density (the orbits gather); competition calms Energy and steadies it
        return [self.nudge, 0.5 * self.nudge, -0.4 * self.nudge, 0.0]


class Remembering:
    """RESONANCE to SEDIMENT: SEDIMENT's memory listens mostly for the moments that follow a strong strike.

    SEDIMENT's memory records its source all the time, at the level of its "Memory in" setting. With Remembering up, the
    memory rests at a lower level (down to 15% of that setting at full Strength) and a strong hand strike on RESONANCE
    opens it back to the full setting for 1.5 to 3 seconds, so what is kept is mostly the strikes and their ring. It
    never opens more than once in about 8 seconds, so the gate is open at most a third of the time. It needs SEDIMENT's
    Memory source to be the other instrument (and that to be RESONANCE): otherwise there is nothing to remember and the
    status line says so. Only the record level moves, smoothly (SEDIMENT's own 0.2 s lag), and it is put back to the
    player's setting whenever Remembering rests, is switched off, or SEDIMENT stops."""

    id = "remember"
    name = "Remembering"
    source, dest = "resonance", "sediment"
    param = "connect.remember"
    REST_CUT = 0.85                  # at full Strength the closed memory records this much less
    MIN_GAP_S = 8.0                  # a window opens at most this often
    WINDOW_S = (1.5, 3.0)            # how long it stays open: a soft strike, a hard one
    STRONG = (0.7, 0.4)              # the velocity that opens it: at Strength 0, at Strength 1
    STEP = 0.02                      # a change of level smaller than this is not sent

    def __init__(self):
        self.open_until = -1e9
        self.opened_at = -1e9
        self.opened = 0
        self.pending: list = []      # times at which a replayed fragment is due
        self.fragments = 0           # fragments played so far
        self.rng = random.Random()
        self.seen = self.soft = self.soon = self.deaf = 0   # strikes heard, too soft, too soon after the last, not heard by SEDIMENT
        self.last_v = self.need = None
        self.last = None
        self.fired = 0
        self._sent = None            # (node, player's setting, level) last sent to the memory
        self._moved = False          # have we ever moved the memory's level (so must put it back)

    def hearing(self, session) -> str | None:
        """Which instrument SEDIMENT's memory is taking as its source: "line" (the input), the id of the other instrument
        it hears (SEDIMENT hears only one: the first other that is playing), or None (nothing to hear)."""
        sed = session.player(self.dest)
        if sed is None or "sediment.source" not in sed.params:
            return None
        choice = int(sed.params.value("sediment.source"))
        try:
            bus = sed._other_bus() if choice else None
            if bus is not None:
                for inst in session.players():
                    host = inst.host
                    if inst is not sed and hasattr(host, "lane") and session.engine.lane_buses[host.lane] == bus:
                        return type(inst).id
        except Exception:
            pass
        return "line" if choice != 1 else None

    def listening(self, session) -> bool:
        """Is SEDIMENT's memory taking RESONANCE as its source?"""
        sed = session.player(self.dest)
        if sed is None or session.player(self.source) is None or "sediment.source" not in sed.params:
            return False
        return int(sed.params.value("sediment.source")) != 0 and self.hearing(session) == self.source

    def handle(self, event: Event, strength: float, session, now: float, replay: float = 0.0) -> bool:
        if event.kind != "strike" or event.source != self.source or event.hops >= 1:
            return False
        need = self.STRONG[0] + (self.STRONG[1] - self.STRONG[0]) * max(strength, replay)
        v = float(event.data.get("velocity", 0.0))
        self.seen += 1
        self.last_v, self.need = v, need
        if v < need:
            self.soft += 1
            return False
        if now - self.opened_at < self.MIN_GAP_S:
            self.soon += 1
            return False
        opens = strength > 0.0 and self.listening(session)
        if not opens and replay <= 0.0:
            self.deaf += 1
            return False
        self.opened_at = now
        if opens:
            lo, hi = self.WINDOW_S
            self.open_until = now + lo + (hi - lo) * max(0.0, min(1.0, (v - need) / max(0.01, 1.0 - need)))
            self.opened += 1
        if replay > 0.0:                       # 0.11.6a1: bring back fragments of the memory, whatever it is hearing
            self.pending += [now + 0.25] + ([now + 1.8] if replay > 0.6 else [])
        self.fired += 1
        self.last = now
        return True

    def step(self, session, strength: float, now: float, active: bool, replay: float = 0.0) -> None:
        """Every pass: play any fragment that is due, and set the memory's record level (the player's setting, or
        lower while it rests)."""
        sed = session.player(self.dest)
        if self.pending:
            if not active or replay <= 0.0 or sed is None:
                self.pending.clear()
            else:
                due = [t for t in self.pending if t <= now]
                self.pending = [t for t in self.pending if t > now]
                for _ in due:
                    if sed.play_fragment(replay, float(self.last_v or 0.7), self.rng):
                        self.fragments += 1
        engine = getattr(sed, "engine", None)
        node = getattr(sed, "node", None)
        if sed is None or engine is None or node is None or not hasattr(engine, "memory_set"):
            self._sent, self._moved = None, False
            return
        if "sediment.memory_in" not in sed.params:
            return
        setting = float(sed.params.value("sediment.memory_in"))
        gated = active and strength > 0.0 and self.listening(session)
        if gated:
            gate = 1.0 if now < self.open_until else 1.0 - self.REST_CUT * strength
            level = setting * gate
        else:
            level = setting
            if not self._moved:
                return                    # never touched it: SEDIMENT's own setting stands
        key = (node, setting)
        if self._sent is not None and self._sent[:2] == key and abs(self._sent[2] - level) < self.STEP \
                and not (level == setting and self._sent[2] != setting):
            return
        engine.memory_set(node, {"rec": level})
        self._sent = (node, setting, level)
        self._moved = gated or level != setting


class Relationships:
    """The relationships that exist, run from the session's tick."""

    def __init__(self, session):
        self.session = session
        self.signals = Signals(session.clock)
        self.all = [Struck()]
        self.shelter = Shelter()
        self.remembering = Remembering()
        self.logged: set = set()
        self._told_at: dict = {}

    def local_climate(self, now: float) -> dict:
        """{instrument id: [energy, density, stability, rate]} leans from the level relationships (Shelter), for the
        Climate to add after an instrument's own slow following."""
        s, p = self.session, self.session.params
        on = "connect.master" in p and int(p.value("connect.master")) == 1 \
            and float(getattr(s.engine, "dsp_avg", 0.0) or 0.0) < BUSY_DSP
        strength = float(p["connect.shelter"].value) if "connect.shelter" in p else 0.0
        lean = self.shelter.step(s, self.signals, strength, now, on and strength != 0.0)
        return {self.shelter.dest: lean} if lean else {}

    def step(self, now: float) -> None:
        events = self.signals.take(now)
        s = self.session
        params = s.params
        if events:
            self.warn_if_stranded(now)
        on = "connect.master" in params and int(params.value("connect.master")) == 1 \
            and float(getattr(s.engine, "dsp_avg", 0.0) or 0.0) < BUSY_DSP
        rem = self.remembering
        r_strength = float(params[rem.param].value) if rem.param in params else 0.0
        r_replay = float(params["connect.replay"].value) if "connect.replay" in params else 0.0
        if on and events:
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
            if (r_strength > 0.0 or r_replay > 0.0) and not s.mix_of(rem.source)["mute"] and not s.mix_of(rem.dest)["mute"]:
                for event in events:
                    if rem.handle(event, r_strength, s, now, r_replay):
                        s.log(f"Connections: Remembering answered a strike ({rem.opened} opened the memory, "
                              f"{rem.fragments} fragments so far, strike {rem.last_v:.2f}).")
        muted = s.mix_of(rem.source)["mute"] or s.mix_of(rem.dest)["mute"]
        rem.step(s, r_strength, now, on and not muted, r_replay)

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
        if "connect.shelter" in p:
            sh = self.shelter
            strength = float(p["connect.shelter"].value)
            if strength == 0.0:
                lines.append("Shelter is off (Strength 0).")
            elif s.player(sh.source) is None or s.player(sh.dest) is None:
                gone = sh.source if s.player(sh.source) is None else sh.dest
                lines.append(f"Shelter waits: {gone.upper()} is not playing.")
            else:
                how = "lively colony, livelier orbits" if strength > 0 else "lively colony calms the orbits"
                lines.append(f"Shelter is on ({how}): the colony is {sh.vitality * 100:.0f}% lively.")
        if "connect.remember" in p:
            rem = self.remembering
            on_now = int(p.value("connect.master")) == 1 and float(getattr(s.engine, "dsp_avg", 0.0) or 0.0) < BUSY_DSP \
                and not s.mix_of(rem.source)["mute"] and not s.mix_of(rem.dest)["mute"]
            st = float(p["connect.remember"].value)
            rp = float(p["connect.replay"].value) if "connect.replay" in p else 0.0
            deaf = st > 0.0 and not rem.listening(s)
            if st <= 0.0 and rp <= 0.0:
                lines.append("Remembering is off (Strength 0).")
            elif s.player(rem.source) is None or s.player(rem.dest) is None:
                gone = rem.source if s.player(rem.source) is None else rem.dest
                lines.append(f"Remembering waits: {gone.upper()} is not playing.")
            elif not on_now:
                lines.append("Remembering is resting (Connections off, the computer busy, or an instrument muted).")
            else:
                h = rem.hearing(s)
                if h in (None, "line"):
                    why = "its Memory source is the input, not an instrument" if h == "line" else "it has no other instrument to hear"
                else:
                    why = f"it is hearing {h.upper()}, the first other instrument playing"
                sed = s.player(rem.dest)
                last = "" if rem.last_v is None else f" Last strike {rem.last_v:.2f}, needs {rem.need:.2f}."
                text = "Remembering is on"
                if deaf:
                    text = (f"Remembering waits: SEDIMENT is not listening to RESONANCE ({why}). Set its Memory source to "
                            f"Other instrument, with RESONANCE the only other one playing."
                            + (" Replay still works." if rp > 0.0 else ""))
                    if rp <= 0.0:
                        lines.append(text)
                        text = None
                if text is not None:
                    gate = " (gate OPEN now)" if s.clock() < rem.open_until else ""
                    parts = [f"{rem.seen} strike{'s' if rem.seen != 1 else ''} heard"]
                    if st > 0.0:
                        parts.append(f"{rem.opened} opened SEDIMENT's memory")
                    if rp > 0.0:
                        parts.append(f"{rem.fragments} fragment{'s' if rem.fragments != 1 else ''} replayed")
                    parts += [f"{rem.soft} too soft", f"{rem.soon} too soon"]
                    lines.append(f"{text}{gate}: " + ", ".join(parts) + f".{last}" if not deaf else
                                 f"{text}{gate} " + ", ".join(parts) + f".{last}")
                    if getattr(sed, "node", None) is None:
                        lines.append("SEDIMENT's memory is not recording yet.")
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
