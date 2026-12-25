"""From BIOME's /state to a few soft shapes. Pure logic, no Qt: easy to test.

Gentle by design (Roy's tone principle): slow constant movement, nothing erratic, warm
colours, no flashes. One glowing orb per sounding instrument, sized by its mixer level and
breathing with the master output level; a slow ring spreads when the scene changes."""

from __future__ import annotations

import math
from dataclasses import dataclass

from .characters import CHARACTERS, approach
from .tide import Tide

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
    dim: float = 1.0    # 0..1, the front instrument's plain orb gives way to its character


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
        self.chars: dict = {}           # instrument id -> Character (front one fades in, others out)
        self.front = ""
        self.prims: list = []           # this frame's character primitives, in the unit square
        self.look = "characters"        # what BIOME says: "tide" or "characters"
        self.local_threads = ""         # the T key in the window overrides BIOME's squiggles setting
        self.local_look = ""            # the L key in the window overrides it
        self.tide = Tide()
        self.brightness = "normal"      # 0.10.89a1: the whole picture lifted for a projector: normal, bright or brighter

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
        self.look = state.get("visuals_look") if state.get("visuals_look") in ("light", "tide", "characters") else "characters"
        mix = state.get("mix_visual")
        self.tide.set_tempo(state.get("tempo"))
        self.tide.set_fx(state.get("fx"))
        self.tide.set_climate(state.get("climate"))
        self.tide.threads_on = (self.local_threads or str(state.get("visuals_threads") or "on")) != "off"
        dsp = state.get("dsp")
        self.tide.set_dsp(dsp[0] if isinstance(dsp, (list, tuple)) and dsp else None)
        self.brightness = str(state.get("visuals_brightness") or "normal")
        self.tide.set_levels("low" if self.light else str(state.get("visuals_busy") or "normal"), str(state.get("visuals_intensity") or "normal"))
        self.tide.set_mix(None if self.light else state.get("mix"))
        if self.active_look == "tide":
            try:
                self.tide.feed(now, mix if isinstance(mix, dict) else {}, self._out)
            except Exception:                    # odd data must never stop the picture
                pass
        self.front = str(state.get("instrument_id") or "")
        visual = state.get("visual")
        cls = CHARACTERS.get(self.front)
        if cls is not None and isinstance(visual, dict):
            char = self.chars.get(self.front)
            if char is None:
                char = self.chars[self.front] = cls()
            char.wanted = 1.0
            try:
                char.feed(now, visual)
            except Exception:            # odd data must never stop the picture
                pass
        for iid, char in self.chars.items():
            if iid != self.front:
                char.wanted = 0.0
        scene = state.get("scene_now")
        if self._scene is not None and scene != self._scene:
            self.rings.append(Ring(now))
            del self.rings[:-3]
        self._scene = scene

    _out = 0.0

    @property
    def boost(self) -> float:
        """How much of the picture is added back on top of itself (0, 0.5 or 1.0), applied just before it is shown."""
        return {"bright": 0.5, "brighter": 1.0}.get(self.brightness, 0.0)

    @property
    def active_look(self) -> str:
        look = self.local_look or self.look
        return "tide" if look == "light" else look          # Light is the Tide, drawn more cheaply (see light)

    @property
    def light(self) -> bool:
        """0.10.65a1: the cheap Tide (Roy's Late 2014 mini): fewer threads, no glows or washes, 20 frames a second."""
        return (self.local_look or self.look) == "light"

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
        self.tide.tick(now)
        ids = sorted(self.orbs)
        for k, iid in enumerate(ids):
            orb = self.orbs[iid]
            # each orb has its own slow, fixed orbit: nothing random
            phase = 2 * math.pi * (k / max(1, len(ids)))
            t = self.tide.beats * 6.283 / 192.0 * 1.0       # one lap = 48 bars of Tempo (about 2 min at 90 bpm)
            orb.x = 0.5 + 0.22 * math.cos(t * (1.0 + 0.13 * k) + phase) + 0.05 * math.sin(t * 0.7 + k)
            orb.y = 0.5 + 0.18 * math.sin(t * (0.8 + 0.11 * k) + phase)
        self.rings = [r for r in self.rings if now - r.born < 8.0]
        self.prims = []
        if self.active_look == "tide":
            try:
                self.tide.step(now)
            except Exception:
                pass
            return
        for iid in list(self.chars):
            char = self.chars[iid]
            try:
                drawn = char.step(now)
            except Exception:
                drawn = []
            if char.wanted == 0.0 and char.presence < 0.01:
                del self.chars[iid]
                continue
            self.prims.extend(self._place(char, drawn, now))
        for iid, orb in self.orbs.items():
            char = self.chars.get(iid)
            orb.dim = approach(orb.dim, 1.0 - 0.85 * (char.presence if char else 0.0), dt, 1.0)

    def _place(self, char, prims: list, now: float) -> list:
        """Size and movement belong to the instrument: its own zoom, a very slow turn or sway of the
        whole picture, and a slight swell with the master level (at most 5%)."""
        zoom = char.zoom * (1.0 + 0.05 * self.level)
        ang = char.spin * now + char.sway * math.sin(now * 0.05)
        ca, sa = math.cos(ang), math.sin(ang)

        def pt(x, y):
            x, y = (x - 0.5) * zoom, (y - 0.5) * zoom
            return 0.5 + x * ca - y * sa, 0.5 + x * sa + y * ca

        out = []
        for p in prims:
            if p[0] == "line":
                (x1, y1), (x2, y2) = pt(p[1], p[2]), pt(p[3], p[4])
                out.append(("line", x1, y1, x2, y2) + p[5:])
            else:
                x, y = pt(p[1], p[2])
                out.append((p[0], x, y, p[3] * zoom) + p[4:])
        return out

    def breath(self, orb: Orb) -> float:
        """Size multiplier: the master level swells the orb slightly (at most 12%)."""
        return (1.0 + 0.12 * self.level * orb.alpha) * (0.97 + 0.03 * self.tide.pulse())   # a soft breath on each beat
