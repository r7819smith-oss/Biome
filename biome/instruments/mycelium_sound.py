"""MYCELIUM's sound (Stage 2, milestone 2B; DESIGN_SPEC.md §7.1, agreed with Roy
2026-12-02).

Each living organism is one synth in the audio server, of its species' SynthDef
(sc/synthdefs/biome_myc_*.scd). Python only follows the ecosystem and sends gentle
changes; every value is smoothed in the SynthDef, so nothing clicks.

- **Pitch** comes from where the organism sits: its column chooses a note of the scale
  (left to right) and its row the register (each row up is two scale notes higher, so
  the bottom-left pad is lowest). The key and scale are parameters; the default is
  D minor pentatonic, which sounds consonant whatever grows where. A key or scale
  change glides every organism to its new note.
- **Energy** sets level and brightness: a young organism fades in as it grows, an old
  one fades out as it weakens.
- **Stereo** comes from the column (left to right, not quite to the edges).
- **Activity:** each species' movement rate rises with energy (a Drone drifts, a Mist
  breathes, a Pluck fires more often).
- **Death** closes the synth's gate with a RESIDUE_S release: the "fading sonic residue".
- **Pulse chaos** (2D follow-up): 0 keeps every Pulse locked to the shared clock;
  above 0 each Pulse bounces like a dropped ball, with irregular gaps and pauses.
- **Species levels** (faders 1-5) scale each species; **Pluck density** scales how
  often Plucks fire (2C, Roy found them busy).
- **Per-species strips** (2G, Roy): each species has a top knob (Drone, Mist and Bloom:
  motion, how much they move and swell, from the 2G follow-up; Pluck: activity, the 2C
  Pluck density; Pulse: chaos), a tone (darker
  or brighter) and an octave (-2 to +2; folded up if it would fall below 40 Hz).
- **Neighbour reactions** (2G follow-up): neighbours of other species shade an
  organism's brightness, activity and motion (ecosystem.py, `reactions`).
- **Contest** (SG-B): an organism that loses a dice roll changes species; its old
  synth fades out over CROSSFADE_S while one of the new species fades in.
- **Grain mode** (SG-D2): a species switched to Grains (Spore cloud always) plays the
  grain SynthDef on its own sample: Density scales grains a second (energy still lifts
  it), Size sets grain length (age lengthens it a little), Spray scatters grains through
  the sound and the stereo field, Position places the cloud in the sound, Pitch scatter
  detunes each grain at random. The pitch still comes from the square and Octave.
  Switching fades the old voice out and the new one in over MODE_FADE_S.
  Neighbours (Roy, SG-D2): a grain organism with neighbours reads from a randomly
  shifted place in its sound (up to NEAR_SHIFT per neighbour, rolled again whenever its
  neighbours change), so neighbouring clouds of one sample read different parts of it.
- **Synth second layer** (SG-D2, Roy: "6 controls for each strip"): Width scales how far
  the stereo position follows the column (0.8 = as before), Fade scales the fade-in and
  the fade-out at death (0.25-4x), Detune puts each organism up to DETUNE_CENTS off its
  note (squared, a fixed direction per organism) for a chorus.
- **Mutation** (2C): a seedling's tuning offset bends its pitch by up to 40 cents and
  its tone shifts its brightness; harmonic attraction pulls the tuning back in.

Bounds (spec §9): at most 16 living synths (one per organism), one silent pulse
clock while any Pulse lives (2D), plus at most MAX_RELEASING fading ones; beyond that the oldest fading synth is ended quickly.
Updates to a synth are sent only when a value has really changed, and at most
SET_INTERVAL_S apart per organism.
"""

from __future__ import annotations

import math
import random

from .ecosystem import MAX_ORGANISMS, NEIGHBOURS, RESIDUE_S, SPECIES

SYNTHDEFS = tuple(f"biome_myc_{s}" for s in SPECIES)
#: 0.10.5a2: Drone, Mist and Bloom have a plain "lite" voice (about half the DSP) used while Warmth
#: and the Layers are all 0, and a full voice used when any is on (the always-on filters and
#: oscillators of the full voice cost DSP even at 0).
LITE_SPECIES = ("drone", "mist", "bloom")
#: Voice tiers (0.10.5a2): 0 plain "_lite" (Warmth and Layers all 0), 1 "_warm" (Warmth only),
#: 2 full (any Layer on). The settings each tier knows:
TIER_SUFFIX = ("_lite", "_warm", "")
TIER_ARGS = ((), ("warm",), ("warm", "hum", "mbody", "haze", "grit"))
LAYER_ARGS = TIER_ARGS[2]
GRAINS = "biome_myc_spore"   # the grain SynthDef any species can play (SG-D2)
GRAINS_FULL = "biome_myc_spore_full"   # 0.10.6a1: with Grain shape, Hold, Grain drift and Pair (used while any is on)
GRAIN_ARGS = ("shape", "hold", "gdrift", "pair")
#: Texture (0.10.8a1 MY-T3b): one macro that lifts the existing settings together (the larger of
#: the setting and Texture times this factor is used; the knobs themselves do not move).
TEXTURE = {"mycelium.warmth": 1.0, "mycelium.hum": 0.5, "mycelium.mist_body": 0.6,
           "mycelium.haze": 0.3, "mycelium.grit": 0.15,
           "mycelium.grain_shape": 0.7, "mycelium.grain_drift": 0.6}
WASH = "biome_myc_wash"     # the shared bloom wash under a cluster (0.10.8a1)
WASH_MIN = 3                # organisms in a cluster before it gets a wash
WASH_MAX = 2                # washes at once
WASH_FADE_S = 8.0
PAIR_MAX = 4                # at most this many organisms carry a Pair layer at once
GRAIN_LEVEL = 0.2           # loudest grain level (Spore cloud's, which Roy found right)
GRAIN_ATTACK = 2.0
GRAIN_RATE = (4.0, 24.0)    # grains a second at no and full energy, before Density
NEAR_SHIFT = 0.2            # grain position offset per neighbour, at most NEAR_SHIFT_MAX
NEAR_SHIFT_MAX = 0.45
DETUNE_CENTS = 100.0        # Detune at full: each organism up to a semitone off, either way
MODE_FADE_S = 1.5           # Synth <-> Grains: the old voice fades out, the new one in
from ..core.parameters import KEY_NAMES, SCALE_NAMES          # one list for the whole of BIOME (0.10.6a4)
SCALES = ((0, 3, 5, 7, 10), (0, 2, 4, 7, 9), (0, 2, 3, 5, 7, 9, 10), None)
LOWEST_NOTE = 36            # C2: the bottom-left pad plays the key's note from here up
ROW_DEGREES = 2             # each row up is this many scale notes higher

#: Per species: loudest level (SynthDef amp at full energy and level 1), fade-in time,
#: and movement rate at no energy and at full energy.
LEVEL = (0.18, 0.2, 0.19, 0.17, 0.25, 0.2, 0.2, 0.18)
ATTACK = (3.0, 2.0, 0.3, 0.5, 4.0, 2.0, 3.0, 0.3)
#: Pulse's rate picks its gap between pulses (biome_myc_pulse.scd): about 2.4 = half
#: notes, 4 = quarter notes, 5.6 = eighths.
#: Spore cloud (SG-D): grains a second. Wanderer (SG-E): how fast its listening point
#: wanders around its drift. Resonator (SG-E): strikes a second.
RATE = ((0.2, 1.2), (0.15, 0.9), (0.12, 2.5), (2.4, 5.7), (0.15, 1.0), (4.0, 24.0),
        (0.05, 0.3), (0.1, 1.2))
SAMPLE_VOICES = ("wanderer", "resonator")   # their own voices read their sound (SG-E)
#: Each voice's own sound controls (Roy chose on 2026-12-04, after finding the shared
#: Tone/Octave and Width/Fade/Detune knobs uninspiring): (key, name, default). The
#: defaults leave each voice sounding as before, so older presets sound the same.
#: Parameter ids are "mycelium.<key>_<species>".
#: Knobs whose SynthDef argument has another name ("gate" and "drift" are taken).
SYNTH_ARG = {"gate": "gate_len", "drift": "wander"}
CHARACTER = {
    "drone": (("shimmer", "shimmer", 0.0), ("sub", "sub", 0.0), ("drift", "drift", 0.0)),
    "mist": (("air", "air", 0.0), ("focus", "focus", 0.5)),
    "pluck": (("ring", "ring", 0.5), ("body", "body", 0.5), ("echo", "echo", 0.0)),
    "pulse": (("gate", "gate", 0.5), ("swing", "swing", 0.0), ("accent", "accent", 0.0)),
    "bloom": (("chord", "chord", 0.5), ("unfold", "unfold", 0.5)),
    "wanderer": (("smear", "smear", 0.5), ("reach", "reach", 0.0), ("reverse", "reverse", 0.0)),
    "resonator": (("ring", "ring", 0.5), ("metal", "metal", 0.25), ("damping", "damping", 0.5)),
}
HUM_MAX = 6                 # 0.10.5 MY-T2 layer budget: most organisms that carry a Hum layer
LAYER_DSP_LIMIT = 50.0      # new organisms get no new layers while the computer is above this (%)
CLOCK = "biome_myc_clock"

MAX_RELEASING = MAX_ORGANISMS
SET_INTERVAL_S = 0.15
SWITCH_RELEASE_S = 1.0      # fade when switching away (matches the switch fade)
CROSSFADE_S = 8.0           # a converted organism's old voice fades out and its new one in (SG-B)


EXTRA_ARGS = LAYER_ARGS + GRAIN_ARGS


def _known(kind) -> tuple:
    """The extra settings the voice of this kind (species, grains, tier) understands."""
    return GRAIN_ARGS if kind[1] and kind[2] else () if kind[1] else TIER_ARGS[kind[2]]


def note_to_hz(note: float) -> float:
    return 440.0 * 2 ** ((note - 69) / 12)


def pitch_hz(x: int, y: int, key: int, scale: int) -> float:
    """The frequency for a field cell (x 0-7 left to right, y 0-7 top to bottom)."""
    degree = x + ROW_DEGREES * (7 - y)
    root = LOWEST_NOTE + key
    steps = SCALES[scale] if 0 <= scale < len(SCALES) else SCALES[0]
    if steps is None:                       # harmonic series of the root an octave down
        return min(2000.0, note_to_hz(root - 12) * (degree + 2))
    octave, index = divmod(degree, len(steps))
    return min(2000.0, note_to_hz(root + 12 * octave + steps[index]))


LOWEST_HZ, HIGHEST_HZ = 40.0, 2000.0


def octave_shift(freq: float, octaves: int) -> float:
    """Move a note by whole octaves, folding it back an octave at a time to stay within
    LOWEST_HZ-HIGHEST_HZ, so it stays in the scale."""
    freq *= 2.0 ** octaves
    while freq < LOWEST_HZ:
        freq *= 2.0
    while freq > HIGHEST_HZ:
        freq /= 2.0
    return freq


def pan_for(x: float) -> float:
    return max(-0.8, min(0.8, (x - 3.5) / 3.5 * 0.8))


class SpeciesVoices:
    """Keeps one synth per living organism in step with the ecosystem."""

    def __init__(self, instrument):
        self.inst = instrument
        self.nodes: dict[int, int] = {}              # organism id -> node
        self.sent: dict[int, tuple[float, dict]] = {}  # organism id -> (time, last values)
        self.kind: dict[int, tuple] = {}             # organism id -> (species, grains) it plays
        self.releasing: list[tuple[float, int]] = []  # (expected end, node), oldest first
        self.clock: int | None = None                # the shared pulse clock (2D)
        self.rng = random.Random()                   # its own, so the ecosystem's stays repeatable
        self.near: dict[int, tuple] = {}             # organism id -> (neighbour ids, position shift)
        self.hum_on: set[int] = set()                # organisms that carry a Hum layer (the budget, 0.10.5)
        self.washes: dict[int, dict] = {}            # shared bloom: cluster key -> node, ids, last sent (0.10.8a1)
        self.pair_on: set[int] = set()               # grain organisms allowed a Pair layer (the budget, 0.10.6a1)
        self.body_ok: set[int] = set()               # Mist organisms allowed a second band (0.10.5)

    @property
    def engine(self):
        return self.inst.engine

    def _gain(self, species: int) -> float:
        """The species' fade from its Launch Control button (2G); squared, so the fade
        sounds even."""
        gain = getattr(self.inst, "gain", None)
        return gain[species] ** 2 if gain else 1.0

    def _values(self, o) -> dict:
        p = self.inst.params.value
        level = p(f"mycelium.level_{SPECIES[o.species]}")
        low, high = RATE[o.species]
        x, y = o.cell
        name = SPECIES[o.species]
        tone_near, rate_near, motion_near = self.inst.eco.reactions(o)   # neighbours (2G)
        rate = (low + (high - low) * o.energy) * rate_near
        if name == "pluck":
            rate *= p("mycelium.pluck_density")          # Roy, 2B: Pluck can get too busy
        freq = pitch_hz(x, y, int(p("mycelium.key")), int(p("mycelium.scale")))
        freq *= 2 ** (o.detune / 1200)                    # mutation, pulled in by harmony (2C)
        grains = self._grains(o)
        if not grains:              # Detune (SG-D2 second layer): each organism its own offset
            freq *= 2 ** (_spread(o.id) * self._opt(f"mycelium.detune_{name}", 0.0) ** 2
                          * DETUNE_CENTS / 1200)
        freq = octave_shift(freq, int(p(f"mycelium.octave_{name}")))
        width = 1.0 if grains else self._opt(f"mycelium.width_{name}", 0.8) / 0.8
        bright = o.energy + o.tone + 0.5 * p(f"mycelium.tone_{name}") + tone_near
        values = {"freq": round(freq, 3),
                  "amp": round(LEVEL[o.species] * level * self._gain(o.species) * o.energy ** 1.3, 5),
                  "bright": round(max(0.0, min(1.0, bright)), 3),
                  "pan": round(max(-1.0, min(1.0, pan_for(o.x) * width)), 3),
                  "rate": round(max(0.05, rate * self._calm()), 3)}
        if grains:                                       # grains of a sound file (SG-D/D2)
            low, high = GRAIN_RATE
            values["amp"] = round(GRAIN_LEVEL * level * self._gain(o.species) * o.energy ** 1.3, 5)
            values["rate"] = round(max(1.0, (low + (high - low) * o.energy) * rate_near
                                       * p(f"mycelium.density_{name}")), 3)
            values["buf"] = self.inst.grain_buffer(o.species)
            values["grain"] = round(p(f"mycelium.size_{name}") * (0.6 + 0.8 * min(1.0, o.life)), 3)
            values["spray"] = round(min(1.0, p(f"mycelium.spray_{name}") + motion_near), 3)
            values["position"] = round((p(f"mycelium.position_{name}") + self._near_shift(o)) % 1.0, 3)
            values["scatter"] = round(p(f"mycelium.scatter_{name}"), 3)
            values["shape"] = round(self._eff("mycelium.grain_shape"), 3)
            values["hold"] = round(self._opt("mycelium.grain_hold", 0.0), 3)
            values["gdrift"] = round(self._eff("mycelium.grain_drift"), 3)
            values["pair"] = round(self._opt("mycelium.grain_pair", 0.0)
                                   if o.id in self.pair_on else 0.0, 3)
            return values
        if name in ("drone", "mist", "bloom", "wanderer"):   # Motion (2G); Wanderer drift (SG-E)
            values["motion"] = round(min(1.0, p(f"mycelium.motion_{name}") + motion_near), 3)
        if name in ("drone", "mist", "bloom"):           # Warmth (0.10.4 MY-T1), Hum (0.10.5 MY-T2)
            values["warm"] = round(self._eff("mycelium.warmth"), 3)
            values["hum"] = round(self._eff("mycelium.hum") if o.id in self.hum_on else 0.0, 3)
        if name == "mist":                               # Mist body, Haze, Grit (0.10.5 MY-T2)
            values["mbody"] = round(self._eff("mycelium.mist_body") if o.id in self.body_ok else 0.0, 3)
            values["haze"] = round(self._eff("mycelium.haze"), 3)
            values["grit"] = round(self._eff("mycelium.grit"), 3)
        for key, _, _ in CHARACTER.get(name, ()):        # each voice's own controls (0.4.2)
            values[SYNTH_ARG.get(key, key)] = round(p(f"mycelium.{key}_{name}"), 3)
        if name == "wanderer":                           # its pitch scatter, as in grains
            values["scatter"] = round(p("mycelium.scatter_wanderer"), 3)
        if name in SAMPLE_VOICES:                        # SG-E: their own voice reads the sound
            values["buf"] = self.inst.grain_buffer(o.species)
        if name == "resonator":                          # strike rate (its top knob)
            values["rate"] = round(max(0.05, rate * (0.25 + 2.0 * p("mycelium.motion_resonator"))), 3)
        if SPECIES[o.species] == "pulse":                # bouncing Pulses (Roy, 2D)
            values["tempo"] = p("mycelium.tempo")
            values["chaos"] = round(p("mycelium.pulse_chaos"), 3)
        return values

    def _grains(self, o) -> bool:
        grains = getattr(self.inst, "grains", None)
        return bool(grains(o.species)) if grains else SPECIES[o.species] == "spore"

    def _fade(self, kind) -> float:
        """The Fade setting (SG-D2 second layer) for a synth voice; grains: 1."""
        if not kind or kind[1]:
            return 1.0
        return self._opt(f"mycelium.fade_{SPECIES[kind[0]]}", 1.0)

    def _calm(self) -> float:
        """Activity during the build-up: half at the start, full once built up."""
        level = getattr(self.inst, "build_level", None)
        return 0.5 + 0.5 * level(getattr(self.inst, "_now", 0.0)) if level else 1.0

    def _slow_in(self) -> float:
        """Slow growth fades new organisms in more slowly (1 at growth 1 and above)."""
        params = self.inst.params
        if "mycelium.growth" not in params.ids():
            return 1.0
        return 1.0 / max(0.05, min(1.0, params.value("mycelium.growth"))) ** 0.5

    def _opt(self, pid: str, default: float) -> float:
        """A setting a voice may not have (0.4.2: Width, Fade and Detune only where they
        are on the voice's knobs); its neutral value otherwise."""
        params = self.inst.params
        return params.value(pid) if pid in params.ids() else default

    def _eff(self, pid: str) -> float:
        """A setting's value as the voices use it: the larger of the setting and Texture times
        its factor (0.10.8a1 MY-T3b), so Texture lifts several settings without moving them."""
        value = self._opt(pid, 0.0)
        factor = TEXTURE.get(pid)
        if factor:
            value = max(value, self._opt("mycelium.texture", 0.0) * factor)
        return value

    def _near_shift(self, o) -> float:
        """A random grain position offset from o's neighbours, kept until they change."""
        ids = frozenset(n.id for n in self.inst.eco.neighbours(o) if not n.seedling)
        known = self.near.get(o.id)
        if known is None or known[0] != ids:
            span = min(NEAR_SHIFT_MAX, NEAR_SHIFT * len(ids))
            known = (ids, self.rng.uniform(-span, span) if ids else 0.0)
            self.near[o.id] = known
        return known[1]

    def _layered(self, o) -> int:
        """The voice tier: 2 (full) if a Layer is above 0, else 1 (warm) if Warmth is, else 0."""
        name = SPECIES[o.species]
        if self._grains(o):             # grain voices: 1 = the full grain voice (any of its four on)
            return int(any(self._eff(f"mycelium.grain_{k}") > 0.0
                           for k in ("shape", "hold", "drift", "pair")))
        if name not in LITE_SPECIES:
            return 0
        layers = ("mycelium.hum", "mycelium.mist_body", "mycelium.haze", "mycelium.grit") \
            if name == "mist" else ("mycelium.hum",)
        if any(self._eff(pid) > 0.0 for pid in layers):
            return 2
        return 1 if self._eff("mycelium.warmth") > 0.0 else 0

    def _kind(self, o) -> tuple:
        """What the organism's voice plays: its species, grains or synth, and (Drone, Mist,
        Bloom) the plain or full voice. A change fades the old voice out and the new one in."""
        return (o.species, self._grains(o), self._layered(o))

    def sync(self, now: float, force: bool = False) -> None:
        """Start synths for new organisms, update changed ones, release the dead."""
        organisms = self.inst.eco.organisms
        self.releasing = [(end, node) for end, node in self.releasing if end > now]
        for oid in [oid for oid in self.nodes if oid not in organisms]:
            self._release(oid, min(10.0, RESIDUE_S * self._fade(self.kind.get(oid))), now)
        for oid in [oid for oid in self.near if oid not in organisms]:
            del self.near[oid]
        pulses = any(SPECIES[o.species] == "pulse" and not self._grains(o)
                     for o in organisms.values())
        if self.clock is None and pulses:
            self.clock = self.engine.synth_on(CLOCK, {"tempo": self.inst.params.value("mycelium.tempo")})
        elif self.clock is not None and not pulses:     # the last Pulse died: stop after its tail
            self._release_clock(RESIDUE_S, now)
        elif self.clock is not None and force:
            self.engine.synth_set(self.clock, {"tempo": self.inst.params.value("mycelium.tempo")})
        self._plan_layers(organisms)
        for oid, o in organisms.items():
            kind = self._kind(o)
            grains = kind[1]
            if (grains or SPECIES[o.species] in SAMPLE_VOICES) and \
                    self.inst.grain_buffer(o.species) is None:
                if oid in self.nodes:                    # its sound went away: fade out
                    self._release(oid, 2.0 if self.kind.get(oid) == kind else MODE_FADE_S, now)
                continue                                 # silent until its sound is loaded
            values = self._values(o)
            attack = min(30.0, (GRAIN_ATTACK if grains else ATTACK[o.species] * self._fade(kind))
                         * self._slow_in())
            if oid in self.nodes and self.kind.get(oid) != kind:
                if self.kind[oid][0] != o.species:
                    # Converted by a contest (SG-B): the old voice fades out while the
                    # new species' voice fades in, in the same place.
                    self._release(oid, CROSSFADE_S, now)
                    attack = CROSSFADE_S
                else:                                    # Synth <-> Grains (SG-D2)
                    self._release(oid, MODE_FADE_S, now)
                    attack = MODE_FADE_S
            if oid not in self.nodes:
                self.nodes[oid] = self.engine.synth_on(
                    self._synthdef(o, kind), self._args(values, kind, attack))
                self.kind[oid] = kind
                self.sent[oid] = (now, values)
                continue
            last_time, last = self.sent[oid]
            if not force and now - last_time < SET_INTERVAL_S:
                continue
            known = _known(self.kind[oid])               # a plainer voice does not know the layer settings
            changes = {k: v for k, v in values.items()
                       if (k not in EXTRA_ARGS or k in known) and _differs(k, v, last[k])}
            if changes:
                self.engine.synth_set(self.nodes[oid], changes)
                self.sent[oid] = (now, dict(last, **changes))
        self._plan_wash(organisms, now)

    @staticmethod
    def _synthdef(o, kind) -> str:
        if kind[1]:
            return GRAINS_FULL if kind[2] else GRAINS
        name = SYNTHDEFS[o.species]
        return name + TIER_SUFFIX[kind[2]] if SPECIES[o.species] in LITE_SPECIES else name

    @staticmethod
    def _args(values: dict, kind, attack: float) -> dict:
        """Start values; the plain voice does not know the Warmth and Layers settings."""
        values = {k: v for k, v in values.items() if k not in EXTRA_ARGS or k in _known(kind)}
        return dict(values, attack=attack)

    def _plan_layers(self, organisms) -> None:
        """The layer budget (0.10.5 MY-T2): at most HUM_MAX organisms carry a Hum layer (the
        loudest keep it, with a lead for those that already have one so it does not flicker),
        and an organism that starts while the computer is above LAYER_DSP_LIMIT gets no new
        layers (those already sounding keep theirs). A dropped layer fades over 2 s in the synth."""
        busy = float(getattr(self.engine, "dsp_avg", 0.0) or 0.0) > LAYER_DSP_LIMIT
        self.body_ok &= set(organisms)
        for oid, o in organisms.items():
            if oid not in self.nodes and not busy and SPECIES[o.species] == "mist":
                self.body_ok.add(oid)
        candidates = [(o.energy + (0.1 if oid in self.hum_on else 0.0), oid)
                      for oid, o in organisms.items()
                      if SPECIES[o.species] in ("drone", "bloom", "mist") and not self._grains(o)
                      and (oid in self.hum_on or oid in self.nodes or not busy)]
        candidates.sort(key=lambda c: (-c[0], c[1]))
        self.hum_on = {oid for _, oid in candidates[:HUM_MAX]}
        grain = [(o.energy + (0.1 if oid in self.pair_on else 0.0), oid)
                 for oid, o in organisms.items()
                 if self._grains(o) and self._opt("mycelium.grain_pair", 0.0) > 0.0
                 and (oid in self.pair_on or oid in self.nodes or not busy)]
        grain.sort(key=lambda c: (-c[0], c[1]))
        self.pair_on = {oid for _, oid in grain[:PAIR_MAX]}

    def _clusters(self, organisms) -> list[list]:
        """Groups of WASH_MIN or more touching grown organisms, the biggest first."""
        cells = {o.cell: o for o in organisms.values() if not o.seedling}
        seen: set[int] = set()
        groups = []
        for start in sorted(cells.values(), key=lambda o: o.id):
            if start.id in seen:
                continue
            group, todo = [], [start]
            seen.add(start.id)
            while todo:
                o = todo.pop()
                group.append(o)
                x, y = o.cell
                for dx, dy in NEIGHBOURS:
                    n = cells.get((x + dx, y + dy))
                    if n is not None and n.id not in seen:
                        seen.add(n.id)
                        todo.append(n)
            if len(group) >= WASH_MIN:
                groups.append(group)
        groups.sort(key=lambda g: (-len(g), min(o.id for o in g)))
        return groups[:WASH_MAX]

    def _wash_values(self, group, level: float) -> dict:
        """The wash under a cluster: the average pitch folded low, the average pan, and a level
        from the Shared bloom setting and the cluster's average energy."""
        hz = [self._values(o)["freq"] for o in group]
        pitch = 2 ** (sum(math.log2(max(30.0, f)) for f in hz) / len(hz))
        while pitch > 220.0:
            pitch /= 2
        while pitch < 40.0:
            pitch *= 2
        energy = sum(o.energy for o in group) / len(group)
        return {"freq": round(pitch, 3), "amp": round(0.05 * level * max(0.2, energy), 5),
                "pan": round(sum(pan_for(o.x) for o in group) / len(group), 3)}

    def _plan_wash(self, organisms, now: float) -> None:
        """Shared bloom (0.10.8a1 MY-T3b): one faint common wash under each of the biggest clusters
        (at most WASH_MAX); none while the setting is 0, and none start while the computer is busy."""
        level = self._opt("mycelium.shared_bloom", 0.0)
        groups = self._clusters(organisms) if level > 0 and organisms else []
        busy = float(getattr(self.engine, "dsp_avg", 0.0) or 0.0) > LAYER_DSP_LIMIT
        free = dict(self.washes)
        for group in groups:
            ids = {o.id for o in group}
            key = max(free, key=lambda k: len(free[k]["ids"] & ids), default=None)
            if key is not None and not (free[key]["ids"] & ids):
                key = None
            values = self._wash_values(group, level)
            if key is None:
                if busy or len(self.washes) >= WASH_MAX:
                    continue
                key = min(ids)
                while key in self.washes:
                    key += 100000
                node = self.engine.synth_on(WASH, dict(values, attack=WASH_FADE_S, release=WASH_FADE_S))
                self.washes[key] = {"node": node, "ids": ids, "sent": values, "time": now}
                continue
            wash = free.pop(key)
            wash["ids"] = ids
            if now - wash["time"] >= SET_INTERVAL_S * 4:
                changes = {k: v for k, v in values.items() if _differs(k, v, wash["sent"][k])}
                if changes:
                    self.engine.synth_set(wash["node"], changes)
                    wash["sent"] = dict(wash["sent"], **changes)
                wash["time"] = now
        for key, wash in free.items():            # clusters that are gone: fade out slowly
            self._release_wash(key, WASH_FADE_S, now)

    def _release_wash(self, key: int, release: float, now: float) -> None:
        wash = self.washes.pop(key)
        self.engine.synth_release(wash["node"], release)
        self._limit_tails(MAX_RELEASING - 1, now)
        self.releasing.append((now + release + 0.05, wash["node"]))

    def _release(self, oid: int, release: float, now: float) -> None:
        node = self.nodes.pop(oid)
        self.sent.pop(oid, None)
        self.kind.pop(oid, None)
        self.engine.synth_release(node, release)
        self._limit_tails(MAX_RELEASING - 1, now)
        self.releasing.append((now + release + 0.05, node))

    def release_all(self, release: float, now: float) -> None:
        for oid in list(self.nodes):
            self._release(oid, release, now)
        for key in list(self.washes):
            self._release_wash(key, release, now)
        if self.clock is not None:
            self._release_clock(release, now)

    def _release_clock(self, release: float, now: float) -> None:
        """The clock keeps ticking while the Pulses fade, then frees itself."""
        self.engine.synth_release(self.clock, release)
        self.releasing.append((now + release + 0.05, self.clock))
        self.clock = None

    def _limit_tails(self, allowed: int, now: float) -> None:
        self.releasing = [(end, node) for end, node in self.releasing if end > now]
        while len(self.releasing) > max(0, allowed):
            end, node = self.releasing.pop(0)
            if end - now > 0.5:
                self.engine.synth_kill(node)

    def end_tails(self, now: float) -> None:
        self._limit_tails(0, now)

    def forget(self) -> None:
        """The audio server restarted: every synth is gone."""
        self.clock = None
        self.washes.clear()
        self.nodes.clear()
        self.sent.clear()
        self.kind.clear()
        self.releasing.clear()

    @property
    def synths(self) -> int:
        return len(self.nodes) + len(self.washes) + len(self.releasing) + (self.clock is not None)


def _differs(name: str, new: float, old: float) -> bool:
    if name == "freq":
        return abs(new - old) > old * 0.001
    if name == "amp":                       # reaching silence is always sent (2G fades)
        return abs(new - old) > max(0.0005, old * 0.03) or (new == 0) != (old == 0)
    return abs(new - old) > 0.01


def _spread(oid: int) -> float:
    """A fixed random number in -1..1 for an organism (its Detune direction)."""
    return random.Random(oid * 7919).uniform(-1.0, 1.0)
