"""From BIOME's /state to a few soft shapes. Pure logic, no Qt: easy to test.

Gentle by design (Roy's tone principle): slow constant movement, nothing erratic, warm
colours, no flashes. One glowing orb per sounding instrument, sized by its mixer level and
breathing with the master output level; a slow ring spreads when the scene changes."""

from __future__ import annotations

import math
from dataclasses import dataclass

MAX_ORBS = 5
DEFAULT_COLOUR = (200, 160, 110)


@dataclass
class Orb:
    id: str
    name: str
    colour: tuple
    size: float         # 0..1 of the picture's short side, smoothed
    x: float            # 0..1
    y: float            # 0..1
    alpha: float        # 0..1, falls to 0 when muted or removed


@dataclass
class Ring:
    born: float
    x: float = 0.5
    y: float = 0.5


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else hi if v > hi else v


def db_to_size(db: float) -> float:
    """-48 dB (off) to +6 dB (loud) -> 0.05 .. 0.30 of the short side."""
    return 0.05 + 0.25 * _clamp((db + 48.0) / 54.0)


class Model:
    def __init__(self):
        self.orbs: dict[str, Orb] = {}
        self.rings: list[Ring] = []
        self.level = 0.0                # smoothed master output, 0..1
        self._scene = None
        self._targets: dict[str, tuple] = {}     # id -> (name, colour, size, alpha)
        self._last = None
        self.have_state = False

    def feed(self, now: float, state: dict) -> None:
        """Take a new /state reply (at most a few times a second)."""
        self.have_state = True
        colours = {row[0]: tuple(row[2]) for row in state.get("instruments", []) if len(row) >= 3}
        targets = {}
        for row in list(state.get("mix", []))[:MAX_ORBS]:
            try:
                iid, name, _role, db, mute, solo = row[:6]
                db = float(db)
            except (ValueError, TypeError):
                continue
            quiet = bool(mute) or db <= -47.0
            targets[str(iid)] = (str(name), colours.get(iid, DEFAULT_COLOUR), db_to_size(db), 0.0 if quiet else 1.0)
        self._targets = targets
        levels = state.get("levels") or []
        try:
            out = max(float(levels[2]), float(levels[3])) if len(levels) >= 4 else 0.0
        except (ValueError, TypeError):
            out = 0.0
        self._out = _clamp(out)
        scene = state.get("scene_now")
        if self._scene is not None and scene != self._scene:
            self.rings.append(Ring(now))
            del self.rings[:-3]
        self._scene = scene

    _out = 0.0

    def step(self, now: float) -> None:
        """Move everything a little towards its target. Call every frame."""
        dt = 0.033 if self._last is None else _clamp(now - self._last, 0.0, 0.2)
        self._last = now
        ease = 1.0 - math.exp(-dt / 1.2)                 # about a second and a half to settle
        self.level += (self._out - self.level) * (1.0 - math.exp(-dt / 0.35))
        for iid, (name, colour, size, alpha) in self._targets.items():
            orb = self.orbs.get(iid)
            if orb is None:
                orb = self.orbs[iid] = Orb(iid, name, colour, 0.0, 0.5, 0.5, 0.0)
            orb.name, orb.colour = name, colour
            orb.size += (size - orb.size) * ease
            orb.alpha += (alpha - orb.alpha) * ease
        for iid, orb in list(self.orbs.items()):
            if iid not in self._targets:
                orb.alpha += (0.0 - orb.alpha) * ease
                if orb.alpha < 0.01:
                    del self.orbs[iid]
        ids = sorted(self.orbs)
        for k, iid in enumerate(ids):
            orb = self.orbs[iid]
            # each orb has its own slow, fixed orbit: nothing random
            phase = 2 * math.pi * (k / max(1, len(ids)))
            t = now * 0.05
            orb.x = 0.5 + 0.22 * math.cos(t * (1.0 + 0.13 * k) + phase) + 0.05 * math.sin(t * 0.7 + k)
            orb.y = 0.5 + 0.18 * math.sin(t * (0.8 + 0.11 * k) + phase)
        self.rings = [r for r in self.rings if now - r.born < 8.0]

    def breath(self, orb: Orb) -> float:
        """Size multiplier: the master level swells the orb slightly (at most 12%)."""
        return 1.0 + 0.12 * self.level * orb.alpha
