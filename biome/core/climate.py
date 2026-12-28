"""Climate (Living Ecosystems, Stage A; proposal /mnt/project-files/ecosystem/ecosystem-proposal.md).

Four dials, -1 to +1, centre 0 = neutral: Energy, Density, Stability and Rate of change. Climate
never overwrites a setting. Each playing instrument gets a small "lean" on some of its own settings,
added when the instrument reads them (ParameterRegistry.value), so presets, scenes and the screen keep
showing the player's own setting, and with every dial at centre the leans are all zero.

Rules (Roy's tone principle: warm, gentle, slow, never erratic):

- The dials glide (GLIDE_S), then each instrument follows at its own pace (RESPONSE_S): MYCELIUM is the
  slowest, RESONANCE the quickest.
- The four dials make a few combined qualities (turbulence, fragility, mass, gestures, structure).
- Instability is a slow wander (two slow sines, never noise), and its speed follows Rate.
- No lean is ever larger than LEAN_CAP, and none touches brightness, noise or grit.

Everything here runs on the control thread (AD-3) and makes no sound. The maths is a few dozen numbers
at CLIMATE_HZ.
"""

from __future__ import annotations

import math

from .parameters import CLIMATE_IDS

CLIMATE_HZ = 20.0
GLIDE_S = 1.0           # how long the dials themselves take to settle (a gesture feels immediate)
LEAN_CAP = 0.35         # the most any setting is leaned, as a fraction of its range
WANDER_PERIODS = (47.0, 113.0)   # seconds, at Rate 0
BUSY_FROM = 50.0        # % DSP where the upward Density lean starts to fade away (0.11.1a1)
BUSY_TO = 60.0          # ...and where it has gone (the mixer refuses new instruments from here)

#: seconds each instrument takes to follow a change (one-pole time constant)
RESPONSE_S = {"mycelium": 60.0, "sediment": 45.0, "prism": 30.0, "orbital": 25.0, "resonance": 12.0}
DEFAULT_RESPONSE_S = 30.0


def _pos(x: float) -> float:
    return max(0.0, x)


def _neg(x: float) -> float:
    return max(0.0, -x)


def qualities(e: float, d: float, s: float, r: float, wander: float = 0.0) -> dict:
    """The four dials and what they make together (all -1..1 or 0..1)."""
    return {
        "energy": e, "density": d, "stability": s, "rate": r,
        "turbulence": _pos(e) * _neg(s),      # energetic and unstable: collisions, mutation
        "fragility": _neg(e) * _neg(s),       # quiet and unstable: thin, sparse, irregular
        "mass": _pos(d) * _neg(r),            # dense and slow: sound masses
        "gestures": _neg(d) * _pos(r),        # sparse and fast: few, quickly changing
        "structure": _pos(e) * _pos(s),       # energetic and stable: ordered
        "wander": wander * _neg(s),           # slow drift, only while unstable
    }


#: instrument id -> [(setting id, {quality: gain})]. The lean is the sum of quality x gain, in
#: normalised position (so on a log-scaled setting it is a multiplying change). Only the settings
#: that already exist; nothing brightens (warmth, haze, grit and the like are left alone).
RESPONSES = {
    "mycelium": [
        ("mycelium.buildup", {"energy": 0.25}),
        ("mycelium.pluck_density", {"energy": 0.25}),
        ("mycelium.population", {"density": 0.30}),
        ("mycelium.spread", {"density": 0.30, "turbulence": 0.10}),
        ("mycelium.resources", {"density": 0.20}),
        ("mycelium.mutation", {"stability": -0.30, "turbulence": 0.15}),
        ("mycelium.lifespan", {"stability": 0.25, "rate": -0.15, "fragility": -0.15}),
        ("mycelium.harmony", {"stability": 0.20}),
        ("mycelium.growth", {"rate": 0.25, "energy": 0.10}),
        ("mycelium.grain_drift", {"rate": 0.30}),
        ("mycelium.movement", {"rate": 0.20}),
    ],
    "resonance": [
        ("resonance.energy", {"energy": 0.25}),
        ("resonance.ring", {"stability": 0.20, "mass": 0.20}),
        ("resonance.density", {"density": 0.30}),
        ("resonance.development", {"stability": -0.25, "turbulence": 0.10}),
        ("resonance.displacement", {"stability": -0.20}),
        ("resonance.random", {"turbulence": 0.20}),
        ("resonance.movement", {"rate": 0.25}),
    ],
    "sediment": [
        *((f"sediment.scatter_{n}", {"energy": 0.20, "density": 0.15}) for n in range(1, 5)),
        ("sediment.erosion", {"stability": -0.30}),
        ("sediment.loop_drift", {"rate": 0.30}),
        ("sediment.loop_speed", {"rate": 0.15}),
        ("sediment.fossil_level", {"stability": -0.15}),
        ("sediment.morph_time", {"rate": -0.20}),
    ],
    "prism": [
        ("prism.lens_amount", {"density": 0.25}),
        ("prism.freeze_time", {"stability": 0.20, "rate": -0.25}),
        ("prism.blend_time", {"stability": 0.15, "rate": -0.20}),
        *((f"prism.it_{n}", {"energy": 0.20}) for n in range(1, 9)),
    ],
    "orbital": [
        ("orbital.activity", {"energy": 0.30}),
        ("orbital.collision", {"energy": 0.25}),
        ("orbital.pull", {"density": 0.30}),
        ("orbital.attraction", {"density": 0.20}),
        ("orbital.friction", {"stability": 0.10}),
        ("orbital.gravity", {"wander": 0.25}),
        ("orbital.sim_speed", {"rate": 0.30}),
    ],
}


#: leaned only while the player has the feature switched on (their own value above its minimum), so
#: climate shapes Evolve, Erosion and the like but never switches them on
WHEN_ON = frozenset({"resonance.development", "resonance.displacement", "resonance.random", "sediment.erosion"})
#: leaned only upwards: climate may slow these (smoother) but never makes them faster than the player's own
UP_ONLY = frozenset({"prism.freeze_time", "prism.blend_time"})


class Climate:
    """The dials, and what each playing instrument's settings lean by. `step` is called often; it only
    does work CLIMATE_HZ times a second."""

    def __init__(self, phases: tuple = (0.7, 2.9)):
        self.dials = [0.0, 0.0, 0.0, 0.0]            # glided energy, density, stability, rate
        self.following: dict[str, list] = {}          # instrument id -> its own glided copy
        self._phase = list(phases)
        self._last: float | None = None
        self.glide_s = GLIDE_S                       # a scene recall slows the dials to its Swap fade

    @property
    def neutral(self) -> bool:
        return all(abs(v) < 1e-3 for v in self.dials) and \
            all(abs(v) < 1e-3 for f in self.following.values() for v in f)

    def _wander(self, rate: float, dt: float) -> float:
        for i, period in enumerate(WANDER_PERIODS):
            self._phase[i] += 2 * math.pi * dt * (1.0 + 0.5 * rate) / period
        return 0.5 * (math.sin(self._phase[0]) + math.sin(self._phase[1]))

    def step(self, now: float, targets, instrument_ids, load: float = 0.0, local: dict | None = None,
             cap: float = LEAN_CAP, boost: float = 1.0) -> dict | None:
        """Advance to `now`. `targets` are the four dials as set (-1..1), `instrument_ids` those playing.
        `load` is the audio server's average DSP in %: a Density above centre fades out between BUSY_FROM and
        BUSY_TO, so climate never asks a busy computer for more. Returns {instrument id: {setting id:
        lean}} or None if it is not time yet. `local` ({instrument id: [energy, density, stability, rate]}) is a lean
        from the instruments' relationships (Stage C), added after the instrument has followed the dials."""
        if self._last is not None and now - self._last < 1.0 / CLIMATE_HZ:
            return None
        dt = 0.0 if self._last is None else min(1.0, now - self._last)
        self._last = now
        a = 1.0 - math.exp(-dt / self.glide_s)
        self.dials = [d + (t - d) * a for d, t in zip(self.dials, targets)]
        if self.glide_s > GLIDE_S and max(abs(d - t) for d, t in zip(self.dials, targets)) < 0.01:
            self.glide_s = GLIDE_S                    # arrived
        wander = self._wander(self.dials[3], dt)
        aim = list(self.dials)
        if aim[1] > 0:
            aim[1] *= max(0.0, min(1.0, (BUSY_TO - load) / (BUSY_TO - BUSY_FROM)))
        out = {}
        for iid in instrument_ids:
            own = self.following.setdefault(iid, [0.0] * 4)
            k = 1.0 - math.exp(-dt / RESPONSE_S.get(iid, DEFAULT_RESPONSE_S))
            for i in range(4):
                own[i] += (aim[i] - own[i]) * k
            mine = [max(-1.0, min(1.0, own[i] + (local[iid][i] if local and iid in local else 0.0))) for i in range(4)]
            q = qualities(*mine, wander=wander)
            lean = {}
            for pid, gains in RESPONSES.get(iid, ()):
                v = sum(q[name] * g for name, g in gains.items()) * boost
                if abs(v) > 1e-4:
                    lean[pid] = max(-cap, min(cap, v))
            out[iid] = lean
        for iid in list(self.following):                # an instrument that stopped starts fresh next time
            if iid not in instrument_ids:
                del self.following[iid]
        return out


__all__ = ["Climate", "WHEN_ON", "UP_ONLY", "CLIMATE_IDS", "qualities", "RESPONSES", "RESPONSE_S", "LEAN_CAP"]
