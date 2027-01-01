"""0.12.50a1 (Living Ecosystems Stage E2): MYCELIUM's replay adapter for musical memory.

A remembered note comes back as a quiet, slow Bloom voice: the same lite or warm `biome_myc_bloom` SynthDef the
ecosystem already uses (no new synth), at most MAX_ECHOES at once, started a few seconds apart, held for a while
and released slowly. Echoes are not organisms: they do not spread, fight, age the field or show on the pads, and
they are never saved. They end when told to (Settle, a scene recall, switching away) and are counted among the
fading tails like any released voice.
"""

from __future__ import annotations

import random

from .ecosystem import SPECIES
from .mycelium_sound import LEVEL, MAX_RELEASING, SYNTHDEFS, TIER_SUFFIX, octave_shift, pan_for, pitch_hz

BLOOM = SPECIES.index("bloom")
MAX_ECHOES = 3
BASE_AMP = 0.3 ** 1.3            # as the amplitude of a bloom organism at 30% energy
ATTACK_S = 7.0                   # fade-in at full speed (slower when the memory is slowed)
HOLD_S = (25.0, 45.0)            # how long a note sounds, at full speed (longer when slowed)
RELEASE_S = 12.0
STAGGER_S = (4.0, 9.0)           # the notes begin this far apart


class Echoes:
    def __init__(self, instrument, rng: random.Random | None = None):
        self.inst = instrument
        self.rng = rng or random.Random()
        self.nodes: list = []                        # [node, ends_at]
        self.pending: list = []                      # [start_at, values, attack, hold]

    @property
    def active(self) -> bool:
        return bool(self.nodes or self.pending)

    def _tier(self) -> int:
        """Plain or warm voice only (never the full layered one: it costs more)."""
        return 1 if self.inst.voices._eff("mycelium.warmth") > 0.0 else 0

    def play(self, notes, slow: float, strength: float, now: float) -> int:
        """Schedule a plan's notes. Returns how many were scheduled."""
        p = self.inst.params
        key, scale = int(p.value("mycelium.key")), int(p.value("mycelium.scale"))
        level = float(p.value("mycelium.level_bloom"))
        amp = LEVEL[BLOOM] * level * BASE_AMP * (0.4 + 1.2 * max(0.0, min(1.0, strength)))
        start = now
        for x, y, energy in notes[:MAX_ECHOES]:
            freq = octave_shift(pitch_hz(int(x), int(y), key, scale), int(p.value("mycelium.octave_bloom")))
            values = {"freq": round(freq, 3), "amp": round(amp, 5), "bright": 0.35,
                      "pan": round(pan_for(float(x)) * 0.8, 3), "rate": round(0.2 * slow, 3), "motion": 0.3}
            self.pending.append([start, values, ATTACK_S / slow, self.rng.uniform(*HOLD_S) / slow])
            start += self.rng.uniform(*STAGGER_S) / slow
        return min(len(notes), MAX_ECHOES)

    def update(self, now: float) -> None:
        while self.pending and self.pending[0][0] <= now:
            _, values, attack, hold = self.pending.pop(0)
            if len(self.nodes) >= MAX_ECHOES:
                continue
            tier = self._tier()
            args = dict(values, attack=attack)
            if tier:
                args["warm"] = round(self.inst.voices._eff("mycelium.warmth"), 3)
            node = self.inst.engine.synth_on(SYNTHDEFS[BLOOM] + TIER_SUFFIX[tier], args)
            self.nodes.append([node, now + attack + hold])
        for item in [n for n in self.nodes if n[1] <= now]:
            self.nodes.remove(item)
            self._release(item[0], RELEASE_S, now)

    def _release(self, node, release: float, now: float) -> None:
        v = self.inst.voices
        v.engine.synth_release(node, release)
        v._limit_tails(MAX_RELEASING - 1, now)
        v.releasing.append((now + release + 0.05, node))

    def release_all(self, release: float, now: float) -> None:
        self.pending.clear()
        for node, _ in self.nodes:
            self._release(node, release, now)
        self.nodes.clear()

    def forget(self) -> None:
        """The audio server restarted: its synths are gone."""
        self.nodes.clear()
        self.pending.clear()

