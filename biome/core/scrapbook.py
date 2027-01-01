"""0.12.40a1 (Living Ecosystems Stage E1): the musical-memory scrapbook. SILENT: it only keeps small summaries.

Plan: /mnt/project-files/ecosystem/musical-memory-plan.md. Every 20 to 30 seconds, while the Memory switch is On and
something is playing, one "moment" is written down: the four climate dials, Tempo, Key and Scale, which instruments
were playing, and a calm score for later. No audio, no notes yet (the per-instrument note summaries arrive with the
replay builds, E2 onward). Nothing here ever makes a sound, sends a message to the engine, or touches a setting.

Bounded: at most MAX_MOMENTS are kept; when full, every other one of the older half is dropped, so the past gets
thinner the further back it goes. Kept in RAM for this run only (Roy chose: it does not survive a restart).
Runs on the control thread (AD-3), once per session tick, and costs nothing when Off.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

MAX_MOMENTS = 200
SCENE_MOMENTS = 60              # a scene keeps at most this many (spread over the whole past), to keep the file small
GAP_S = (20.0, 30.0)            # time between two moments
FAST_GAP_S = (6.0, 10.0)        # TEST ONLY (memory.fast): moments close together
BUSY_DSP = 55.0                 # no moment is taken while the computer is busy (same rule as Weather)


@dataclass
class Moment:
    t: float                    # session clock when it was kept
    dials: tuple                # Energy, Density, Stability, Rate (the dials you set, -1..+1)
    tempo: float
    key: int
    scale: int
    players: tuple              # instrument ids playing
    calm: float                 # 0 (lively) .. 1 (calm); later replays favour the calm ones
    notes: dict = field(default_factory=dict)   # filled by the replay builds (E2+); empty in E1


def calm_score(dials) -> float:
    """Low Energy, Density and Rate (and high Stability) read as calm. Always 0..1."""
    e, d, s, r = (max(-1.0, min(1.0, float(v))) for v in dials)
    return max(0.0, min(1.0, 0.5 - 0.25 * e - 0.15 * d + 0.1 * s - 0.1 * r))


def clean_moment(d, now: float) -> Moment | None:
    """A moment from a scene file, or None if it is not usable (never fatal)."""
    def num(v, default=0.0):
        return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else default
    if not isinstance(d, dict) or not isinstance(d.get("dials"), list) or len(d["dials"]) != 4:
        return None
    notes = {}
    for k, v in (d.get("notes") or {}).items() if isinstance(d.get("notes"), dict) else []:
        if k in ("mycelium", "orbital", "resonance") and isinstance(v, list):
            notes[k] = [tuple(num(x) for x in n) for n in v[:8] if isinstance(n, (list, tuple)) and 2 <= len(n) <= 5]
    return Moment(now - max(0.0, num(d.get("age"))), tuple(max(-1.0, min(1.0, num(x))) for x in d["dials"]),
                  num(d.get("tempo"), 90.0), int(num(d.get("key"), 9)), int(num(d.get("scale"))),
                  tuple(str(x) for x in (d.get("players") or []) if isinstance(x, str))[:5],
                  max(0.0, min(1.0, num(d.get("calm"), 0.5))), notes)


class Scrapbook:
    def __init__(self, rng: random.Random | None = None):
        self.rng = rng or random.Random()
        self.moments: list[Moment] = []
        self.due: float | None = None
        self.was_on = False
        self.taken = 0              # moments written since start (not the number kept)
        self.thinned = 0            # moments let go to stay within MAX_MOMENTS

    def clear(self) -> None:
        self.moments.clear()
        self.due = None

    def export(self, now: float, limit: int = SCENE_MOMENTS) -> list:
        """0.12.70a1 (E4): the scrapbook as plain data for a scene: at most `limit` moments, spread over the whole
        past (the newest always kept), each with its age instead of the session clock."""
        items = self.moments
        if len(items) > limit:
            stride = (len(items) - 1) / (limit - 1)
            items = [items[round(i * stride)] for i in range(limit)]
        return [{"age": round(max(0.0, now - m.t), 1), "dials": [round(v, 3) for v in m.dials], "tempo": m.tempo,
                 "key": m.key, "scale": m.scale, "players": list(m.players), "calm": round(m.calm, 3),
                 "notes": {k: [list(n) for n in v] for k, v in m.notes.items()}} for m in items]

    def restore(self, items, now: float) -> int:
        """Replace the scrapbook with a scene's (each moment as old as it was when the scene was saved, plus
        the time since: its age is kept relative to now). Returns how many came back."""
        out = []
        for d in items if isinstance(items, list) else []:
            m = clean_moment(d, now)
            if m is not None:
                out.append(m)
        out.sort(key=lambda m: m.t)
        self.moments = out[-MAX_MOMENTS:]
        self.due = None
        self.was_on = False               # the next step starts a fresh 20 to 30 s wait
        return len(self.moments)

    def _thin(self) -> None:
        """Full: drop every other moment of the older half (the newest are all kept)."""
        half = len(self.moments) // 2
        old, new = self.moments[:half], self.moments[half:]
        self.thinned += len(old) - len(old[::2])
        self.moments = old[::2] + new

    def add(self, moment: Moment) -> None:
        if len(self.moments) >= MAX_MOMENTS:
            self._thin()
        self.moments.append(moment)
        self.taken += 1

    def step(self, now: float, on: bool, snapshot, busy: bool, load: float, fast: bool = False) -> bool:
        """Called every tick. `snapshot()` returns a Moment-shaped dict (called only when one is due and allowed).
        Returns True if a moment was kept."""
        if not on:
            self.was_on, self.due = False, None
            return False
        if not self.was_on:
            self.was_on = True
            self.due = now + self.rng.uniform(*(FAST_GAP_S if fast else GAP_S))
            return False
        if self.due is None:
            self.due = now + self.rng.uniform(*(FAST_GAP_S if fast else GAP_S))
        if now < self.due:
            return False
        if busy or load >= BUSY_DSP:
            self.due = now + 5.0            # not during a change or when busy; look again soon
            return False
        snap = snapshot()
        self.due = now + self.rng.uniform(*(FAST_GAP_S if fast else GAP_S))
        if not snap or not snap.get("players"):
            return False                    # nothing playing: nothing to remember
        self.add(Moment(now, tuple(snap["dials"]), float(snap["tempo"]), int(snap["key"]), int(snap["scale"]),
                        tuple(snap["players"]), calm_score(snap["dials"]),
                        dict(snap.get("notes") or {})))
        return True

    def status_text(self, on: bool, strength: float, replay: str = "") -> str:
        n = len(self.moments)
        kept = "1 moment" if n == 1 else f"{n} moments"
        if not on:
            return f"Memory: off{f' (still keeping {kept})' if n else ''}."
        pct = f"Strength {strength * 100:.0f}%."
        if n == 0:
            return f"Memory: on, nothing kept yet (the first moment comes in 20 to 30 s). {pct}"
        return f"Memory: remembering {kept}. {pct}" + (f" {replay}" if replay else "")
