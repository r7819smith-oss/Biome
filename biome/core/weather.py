"""Living Ecosystems Stage D (0.12.0a1): Weather.

Climate is the standing conditions (four dials). Weather is a slow excursion on top of them: it swells over about a
minute, holds, and recedes by itself. It does not touch any instrument directly. It adds a small offset to the four
dials the Climate follows, so every instrument answers it through its own climate response and at its own pace
(MYCELIUM slowly, RESONANCE more quickly), and it arrives like weather, never as a switch. One weather is asked for
at a time (the stepped setting `weather.now`); asking for another lets the first go over about 20 seconds while the
new one swells; Settle or a scene recall lets everything go over a few seconds. Relationships (Struck, Shelter,
Remembering) are untouched: they only see what the instruments then do."""

from __future__ import annotations

import math
import random

from .signals import BUSY_DSP

KINDS = ("bloom", "stillness", "frost", "storm")
LABELS = ("None", "Bloom", "Stillness", "Frost", "Storm")      # weather.now 0 to 4
#: the offset to (Energy, Density, Stability, Rate) at full Intensity and full strength of the weather
VECTORS = {"bloom": (0.6, 0.5, 0.0, 0.2),          # livelier and fuller
           "stillness": (-0.5, -0.5, 0.5, -0.4),   # thinner, softer, steadier
           "frost": (-0.35, -0.15, 0.3, -0.8),     # slow, holding
           "storm": (0.7, 0.2, -0.6, 0.6)}         # the liveliest: still inside the climate's own caps
SWELL_S, HOLD_S, RECEDE_S = 60.0, 90.0, 60.0
REPLACED_S = 20.0           # a weather that another replaces lets go over this long
SETTLE_S = 6.0              # Settle, or a scene recall: over this long
WEATHER_GAIN = 1.5          # 0.12.0a2: weather's offset is this much stronger than Intensity alone (Roy: could go higher)
WEATHER_BOOST = 0.5         # ...and every lean is this much larger at full weather (the table's gains are at most 0.3, so the cap alone changes little)
WEATHER_CAP_EXTRA = 0.15    # and while weather blows, a setting may be leaned this much further than the climate's own cap
REST_TAU_S = 5.0            # weather rests (eases away) when the computer is busy, over about this long


def _smooth(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


class _Layer:
    def __init__(self, kind: str):
        self.kind = kind
        self.phase = "swell"
        self.t = 0.0
        self.level = 0.0
        self.from_level = 0.0
        self.dur = RECEDE_S

    def recede(self, dur: float) -> None:
        if self.phase != "recede":
            self.phase, self.t, self.from_level, self.dur = "recede", 0.0, self.level, dur
        elif dur < self.dur - self.t:                       # already going: only ever faster
            self.from_level, self.t, self.dur = self.level, 0.0, dur


class Weather:
    def __init__(self):
        self.layers: list[_Layer] = []
        self.asked = 0                  # the weather.now value last acted on
        self.finished = False           # a weather ran its course: the session sets weather.now back to 0
        self.rest = 1.0
        self._last: float | None = None
        self.started = 0                # weathers begun so far

    @property
    def active(self) -> bool:
        return bool(self.layers)

    def strength(self) -> float:
        """0 to 1: how much weather there is (for the extra room the settings may lean)."""
        return min(1.0, sum(l.level for l in self.layers)) * self.rest

    def cancel(self, seconds: float = SETTLE_S) -> None:
        """Settle or a scene recall: everything lets go."""
        for layer in self.layers:
            layer.recede(seconds)
        self.asked = 0

    def step(self, now: float, requested: int, intensity: float, load: float = 0.0) -> list:
        """Advance to `now`; `requested` is weather.now (0 none, 1 to 4). Returns the offset to the four dials."""
        dt = 0.0 if self._last is None else max(0.0, min(1.0, now - self._last))
        self._last = now
        if requested != self.asked:
            for layer in self.layers:
                layer.recede(REPLACED_S)
            self.asked = requested
            if 1 <= requested <= len(KINDS):
                self.layers.append(_Layer(KINDS[requested - 1]))
                self.started += 1
        for layer in list(self.layers):
            layer.t += dt
            if layer.phase == "swell":
                layer.level = _smooth(layer.t / SWELL_S)
                if layer.t >= SWELL_S:
                    layer.phase, layer.t = "hold", 0.0
            elif layer.phase == "hold":
                layer.level = 1.0
                if layer.t >= HOLD_S:
                    layer.recede(RECEDE_S)
            else:
                layer.level = layer.from_level * (1.0 - _smooth(layer.t / layer.dur))
                if layer.t >= layer.dur:
                    self.layers.remove(layer)
                    if not self.layers and self.asked != 0:
                        self.finished = True
        want = 0.0 if load >= BUSY_DSP else 1.0
        self.rest += (want - self.rest) * (1.0 - math.exp(-dt / REST_TAU_S))
        out = [0.0] * 4
        for layer in self.layers:
            for i, v in enumerate(VECTORS[layer.kind]):
                out[i] += v * layer.level * intensity * WEATHER_GAIN * self.rest
        return [max(-1.0, min(1.0, v)) for v in out]

    def status_text(self, intensity: float) -> str:
        """One plain line: what weather there is and what it is doing."""
        if not self.layers:
            return "Weather: clear."
        layer = max(self.layers, key=lambda l: (l.phase != "recede", l.level))
        name = layer.kind.capitalize()
        how = {"swell": "easing in", "hold": "at its height", "recede": "easing away"}[layer.phase]
        rest = " (resting: the computer is busy)" if self.rest < 0.5 else ""
        return f"Weather: {name}, {layer.level * 100:.0f}% of Intensity {intensity * 100:.0f}%, {how}{rest}."


#: 0.12.1a1 (D2): autonomous weather. Off by default (`weather.auto`). Rare, gentle, one at a time.
AUTO_KINDS = (1, 2, 3)          # Bloom, Stillness, Frost; never Storm on its own
AUTO_FIRST_GAP_S = (10 * 60.0, 20 * 60.0)    # quiet time after switching on, after Settle, a scene change or a weather ending
AUTO_GAP_S = (15 * 60.0, 30 * 60.0)
AUTO_SCALE = 0.7                # its Intensity is this much of the Weather intensity setting
AUTO_SCENE_QUIET_S = 60.0       # no autonomous weather this long after a scene change


class AutoWeather:
    """Now and then asks for a weather by itself, only when everything is calm. It never changes the weather
    you picked, never starts during a scene change or while the computer is busy, and Settle (or a scene recall)
    ends it and restarts its quiet time. It only ever sets `weather.now`, so everything else (swell, hold,
    recede, resting when busy) is the ordinary Weather."""

    def __init__(self, rng: random.Random | None = None):
        self.rng = rng or random.Random()
        self.due: float | None = None       # when it may next begin
        self.mine = False                   # the weather now running was begun by it
        self.begun = 0
        self.was_on = False

    def _wait(self, now: float, span=AUTO_GAP_S) -> None:
        self.due = now + self.rng.uniform(*span)

    def reset(self, now: float, span=AUTO_FIRST_GAP_S) -> None:
        """Settle, a scene recall, or a weather ending: a fresh quiet time."""
        self.mine = False
        self._wait(now, span)

    def step(self, now: float, on: bool, requested: int, active: bool, busy: bool, load: float) -> int | None:
        """Return a weather.now value to ask for, or None. `requested` is the setting now, `active` whether
        any weather is still in progress, `busy` whether a scene or role change is going on."""
        if not on:
            self.was_on, self.mine, self.due = False, False, None
            return None
        if not self.was_on:
            self.was_on = True
            self.reset(now)
            return None
        if requested == 0 and not active:
            if self.mine:                   # ours has passed
                self.mine = False
                self._wait(now)
            if self.due is None:
                self.reset(now)
            if now >= self.due:
                if busy or load >= BUSY_DSP:
                    self.due = now + 30.0   # try again soon, never during a change
                    return None
                self.mine = True
                self.begun += 1
                return self.rng.choice(AUTO_KINDS)
        elif requested != 0 and not self.mine:
            self._wait(now)                 # you are driving the weather: stay out of the way
        return None
