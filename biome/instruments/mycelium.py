"""MYCELIUM: a living ecosystem of sound organisms (Stage 2; DESIGN_SPEC.md §7.1).

Organisms are planted, live, grow, age and die (ecosystem.py, milestone 2A); this module
connects them to the Launchpad, the Launch Control and the screen, and (2B) to their
sound (mycelium_sound.py: one synth per organism, Drone, Mist or Pluck). Interactions
between organisms arrive in 2C.

Playing (spec §7.1 "Launchpad interaction", agreed with Roy 2026-12-02):
- Press an empty pad: plant an organism of the current species. A harder press gives it
  more energy to start with.
- Press an occupied pad: select it. Hold it (LONG_PRESS_S) to remove it.
- Pressure on an organism's pad feeds it energy.
- Hold the modifier button (Pro MK3 Shift, the top-left corner button, since NAV-A) and
  press an organism: freeze or unfreeze it. A frozen organism stops ageing and changing.
- The species buttons (the row under the grid since 0.3.11) choose what is planted: Drone, Mist, Pluck,
  Pulse or Bloom (the last two from 2D). The same choice is the "Plant species" parameter on the screen.
- On the screen picture: tap an empty cell to plant, tap an organism to select it, hold
  to remove; the Freeze button freezes the selected organism. (Touchscreen equivalents,
  spec §7.1 minimum viable version.)

Movement (second growth, SG-A): now and then an organism glides to a free square next
to it (ecosystem.py); the Movement knob sets how often.
Contest (SG-B): neighbours of different species now and then roll dice; the loser
slowly turns into the winner's species, its colour and sound crossing over. Contest
sets how often; Movement and Contest each have an Off/On switch (Roy, 2026-12-04).

Lights: each organism shows its species colour, brighter with more energy, gently
pulsing (faster with more energy; BIOME's own brightness updates, R4). A frozen
organism is steady and paler; the selected one is brightest. A residue glows dimly
while it fades. Empty cells are dark.
"""

from __future__ import annotations

import math
import random

from ..core.parameters import Parameter
from .base import Instrument
from .ecosystem import MAX_ORGANISMS, NEIGHBOURS, SPECIES, SPECIES_NAMES, Ecosystem
from .mycelium_grains import FREE_AFTER_S, MAX_S, GrainSound
from .mycelium_memory import Echoes
from .mycelium_sound import CHARACTER, KEY_NAMES, SCALE_NAMES, SWITCH_RELEASE_S, SpeciesVoices

ON_OFF = ("Off", "On")
STEP_S = 0.05               # the ecosystem advances 20 times a second
LONG_PRESS_S = 0.6          # holding an organism this long removes it

#: Launchpad colours, 0-127 (provisional, to be tuned by eye on Roy's Launchpad).
SPECIES_LED = ((60, 110, 20),    # Drone: moss green
               (40, 70, 120),    # Mist: blue-grey
               (127, 60, 8),     # Pluck: amber
               (120, 15, 60),    # Pulse: rose (2D)
               (70, 120, 110),   # Bloom: pale teal (2D)
               (95, 45, 125),    # Spore cloud: violet (SG-D)
               (75, 75, 68),     # Wanderer: pale stone (SG-E)
               (115, 100, 8))    # Resonator: gold (SG-E)
#: Screen colours, 0-255.
SPECIES_RGB = ((120, 200, 70), (110, 150, 220), (240, 140, 40), (230, 70, 130), (150, 225, 210),
               (185, 120, 235), (205, 200, 185), (235, 205, 60))
STRIPS = 5                  # species strips on the Launch Control (2G)
#: Strip slots (SG-C): button actions name a strip (1-5), not a species; the species on
#: each strip is a parameter saved in presets ("mycelium.strip_1" ... "_5").
#: species_N chooses the strip's species for planting (held + a seed button: put this
#: species on that strip); fade_N fades it out and back in (FADE_S, never sudden, 2G);
#: seed_N prompts a seed of it.
SPECIES_ACTIONS = {f"species_{k + 1}": k for k in range(STRIPS)}
FADE_ACTIONS = {f"fade_{k + 1}": k for k in range(STRIPS)}
SEED_ACTIONS = {f"seed_{k + 1}": k for k in range(STRIPS)}
#: What a strip's controls stand for, per species (mapping ids "mycelium.strip_N.<role>").
ROLES = ("top", "tone", "octave", "level")


#: The strip knobs, per voice: (layer 1, layer 2), each (top, middle, bottom knob), as
#: keys of "mycelium.<key>_<species>". Layer 1 starts with the voice's own activity
#: knob ("own"); Tone and Octave are on the Controls page (screen and phone).
VOICE_KNOBS = {
    "drone": (("own", "shimmer", "sub"), ("drift", "width", "fade")),
    "mist": (("own", "air", "focus"), ("width", "fade", "detune")),
    "pluck": (("own", "ring", "body"), ("echo", "width", "detune")),
    "pulse": (("own", "gate", "swing"), ("accent", "width", "tone")),
    "bloom": (("own", "chord", "unfold"), ("width", "fade", "detune")),
    "wanderer": (("own", "smear", "reach"), ("scatter", "reverse", "width")),
    "resonator": (("own", "ring", "metal"), ("damping", "width", "detune")),
}
#: Names that read better than the generic ones for a voice.
RENAMED = {"mycelium.motion_mist": "Mist breath", "mycelium.fade_mist": "Mist swell"}


def own_knob(s: str) -> str:
    """A voice's activity knob: Motion, Pluck activity, Pulse chaos, Wanderer drift or
    Resonator strikes."""
    return {"pluck": "mycelium.pluck_density", "pulse": "mycelium.pulse_chaos"}.get(
        s, f"mycelium.motion_{s}")


def voice_parameter(s: str, key: str) -> str:
    return own_knob(s) if key == "own" else f"mycelium.{key}_{s}"


def synth_extras(s: str) -> tuple:
    """Which of Width, Fade and Detune a voice has (only those on its knobs)."""
    keys = [k for layer in VOICE_KNOBS.get(s, ()) for k in layer]
    return tuple(k for k in ("width", "fade", "detune") if k in keys)


def strip_parameters(species: int, grains: bool = False, shift: bool = False) -> dict:
    """What a strip's controls change for `species` (the mapping's roles: top, middle
    ("tone"), bottom ("octave") knob, and fader). Synth: the voice's own knobs
    (VOICE_KNOBS; a tap of the Launch Control's Shift for the second layer). In grain
    mode (SG-D2, Roy's choice) the knobs are Density, Size and Octave; on the second
    layer Spray, Position and Pitch scatter."""
    s = SPECIES[species]
    level = f"mycelium.level_{s}"
    if grains or s == "spore":
        if shift:
            return {"top": f"mycelium.spray_{s}", "tone": f"mycelium.position_{s}",
                    "octave": f"mycelium.scatter_{s}", "level": level}
        return {"top": f"mycelium.density_{s}", "tone": f"mycelium.size_{s}",
                "octave": f"mycelium.octave_{s}", "level": level}
    keys = VOICE_KNOBS[s][1 if shift else 0]
    return dict(zip(("top", "tone", "octave"), (voice_parameter(s, k) for k in keys)),
                level=level)
FIELD_ACTIONS = ("pause", "scale_next", "scale_previous", "fade_all", "thin_out", "shift")
FADE_S = 4.0
#: Each species' grain sound (SG-D, SG-D2) until one is chosen: BIOME's demo sounds.
DEFAULT_SOUNDS = {"drone": "Drone low.wav", "mist": "Mist.wav", "pluck": "Pluck rain.wav",
                  "pulse": "Pulse.wav", "bloom": "Bloom chord.wav", "spore": "Bloom chord.wav",
                  "wanderer": "Mist.wav", "resonator": "Pluck rain.wav"}
DEFAULT_SPORE_SOUND = DEFAULT_SOUNDS["spore"]
SPORE_MAX_S = MAX_S
SPORE_FREE_AFTER_S = FREE_AFTER_S
SOUND_NAMES = ("Synth", "Grains")
#: Species whose own voice plays its sound file (SG-E); their Synth setting is that voice.
SAMPLE_SPECIES = ("wanderer", "resonator")
WANDERER_MAX_S = 300.0      # a field recording, loaded whole: at most 5 minutes
#: Names in sound messages and on the Samples page's "Use for" button.
SOUND_LABELS = tuple("Spore cloud" if s == "spore" else n for s, n in zip(SPECIES, SPECIES_NAMES))
SEED_FLASH_S = 0.4


SHIFT_TAP_S = 0.5           # a Shift press this short, alone, latches the knob layer
KNOB_LAYER = False            # 0.10.6a1: no Shift knob layer on the Launch Control (sparse layout); True brings it back


def _pale(colour):
    return tuple(int(c + (127 - c) * 0.55) for c in colour)


def _scale(colour, k):
    return tuple(max(0, min(127, int(round(c * k)))) for c in colour)


def _species_strip(s: str, n: str) -> list:
    strip = [Parameter(f"mycelium.level_{s}", f"{n} level", 0.0, 1.0, 0.7)]
    if s == "pluck":        # Pluck activity keeps its 2C id, so older presets still load
        strip.append(Parameter("mycelium.pluck_density", "Pluck activity", 0.1, 2.0, 0.5, "exp", "x"))
    elif s == "pulse":      # a Pulse's activity is its chaos (2D follow-up)
        strip.append(Parameter("mycelium.pulse_chaos", "Pulse chaos", 0.0, 1.0, 0.5))
    elif s == "spore":      # always grains (SG-D): its knobs are the grain controls
        pass
    elif s == "wanderer":   # SG-E: how fast its listening point travels through the sound
        strip.append(Parameter("mycelium.motion_wanderer", "Wanderer drift", 0.0, 1.0, 0.3))
    elif s == "resonator":  # SG-E: how often its sound strikes the resonators
        strip.append(Parameter("mycelium.motion_resonator", "Resonator strikes", 0.0, 1.0, 0.4))
    else:
        # Motion (2G follow-up, Roy: activity did little on the sustained voices)
        strip.append(Parameter(f"mycelium.motion_{s}", f"{n} motion", 0.0, 1.0, 0.3))
    strip += [Parameter(f"mycelium.tone_{s}", f"{n} tone", -1.0, 1.0, 0.0),
              Parameter(f"mycelium.octave_{s}", f"{n} octave", -2, 2, 0, step=1)]
    # Each voice's own sound controls (CHARACTER).
    strip += [Parameter(f"mycelium.{key}_{s}", f"{n} {name}", 0.0, 1.0, default)
              for key, name, default in CHARACTER.get(s, ())]
    # Grain mode (SG-D2): Sound switch (Spore always plays grains) and grain controls.
    if s != "spore":
        strip.append(Parameter(f"mycelium.grains_{s}", f"{n} sound", 0, 1, 0, step=1,
                               labels=SOUND_NAMES))
        # The synth's second knob layer (Roy, 2026-12-04: "6 controls for each strip").
        # Since 0.4.2 only the ones on the voice's knobs (synth_extras).
        extras = {"width": Parameter(f"mycelium.width_{s}", f"{n} width", 0.0, 1.0, 0.8),
                  "fade": Parameter(f"mycelium.fade_{s}", f"{n} fade", 0.25, 4.0, 1.0, "exp", "x"),
                  "detune": Parameter(f"mycelium.detune_{s}", f"{n} detune", 0.0, 1.0, 0.0)}
        strip += [extras[k] for k in synth_extras(s)]
    for p in strip:
        if p.id in RENAMED:
            p.name = RENAMED[p.id]
    strip += [Parameter(f"mycelium.density_{s}", f"{n} grain density", 0.25, 4.0, 1.0, "exp", "x"),
              Parameter(f"mycelium.size_{s}", f"{n} grain size", 0.02, 0.5, 0.15, "exp", "s"),
              Parameter(f"mycelium.spray_{s}", f"{n} grain spray", 0.0, 1.0, 0.4),
              Parameter(f"mycelium.position_{s}", f"{n} grain position", 0.0, 1.0, 0.5),
              Parameter(f"mycelium.scatter_{s}", f"{n} pitch scatter", 0.0, 1.0, 0.0)]
    return strip


class Mycelium(Instrument):
    dsp_cost = 4.0       # 0.10.0: % of the Mac mini one more copy adds (Roy: five instruments, PRISM 18%, about 26% in all)
    id = "mycelium"
    can_blend = True      # 0.7.0a6: two copies may sound at once (a scene bleeding in)
    name = "MYCELIUM"
    concept = "Living sound ecosystems"
    palette = ((96, 128, 72), (150, 160, 110))       # moss green, muted organic
    sounding_word = "organism"
    #: Shared reverb and delay (2E): a gentle space by default.
    effects = {"fx.reverb": 0.35, "fx.delay": 0.15, "fx.reverb_size": 0.8,
               "fx.delay_time": 0.6, "fx.delay_feedback": 0.45}

    @classmethod
    def parameters(cls) -> list:
        return [
            Parameter("mycelium.species", "Plant species", 0, len(SPECIES) - 1, 0,
                      step=1, labels=SPECIES_NAMES),
            # Roy, 2026-12-04: "even at the slowest growth speed, the sound comes in a bit
            # too quick": the slowest is now 0.05x (was 0.25x).
            Parameter("mycelium.growth", "Growth rate", 0.05, 4.0, 1.0, "exp", "x"),
            # Build-up (same evening, "a slower build up to more chaotic mixes"): minutes
            # from a start, a preset or an empty field until the field may be full and busy.
            Parameter("mycelium.buildup", "Build-up", 0.0, 10.0, 0.0, unit="min"),
            Parameter("mycelium.population", "Population limit", 1, MAX_ORGANISMS, 12, step=1),
            Parameter("mycelium.lifespan", "Lifespan", 20.0, 600.0, 120.0, "exp", "s"),
            # Sound (2B)
            Parameter("mycelium.key", "Key", 0, 11, 2, step=1, labels=KEY_NAMES),
            Parameter("mycelium.scale", "Scale", 0, len(SCALE_NAMES) - 1, 0, step=1,
                      labels=SCALE_NAMES),
            # Warmth (0.10.4 MY-T1, Roy's tone principle): softens Bloom, Drone and Mist;
            # 0 is exactly the earlier sound.
            Parameter("mycelium.warmth", "Warmth", 0.0, 1.0, 0.5),
            # Layers (0.10.5 MY-T2): all 0 = the earlier sound.
            Parameter("mycelium.hum", "Hum", 0.0, 1.0, 0.0),
            Parameter("mycelium.mist_body", "Mist body", 0.0, 1.0, 0.0),
            Parameter("mycelium.haze", "Haze", 0.0, 1.0, 0.0),
            Parameter("mycelium.grit", "Grit", 0.0, 1.0, 0.0),
            # Grain voices (0.10.6a1 MY-T3a): all off = the earlier grain sound; they act on every
            # voice that plays grains (a small choice: per voice would overfill the species tabs).
            # 0.10.8a1 MY-T3b: both 0 = the earlier sound
            Parameter("mycelium.shared_bloom", "Shared bloom", 0.0, 1.0, 0.0),
            Parameter("mycelium.texture", "Texture", 0.0, 1.0, 0.0),
            Parameter("mycelium.grain_shape", "Grain shape", 0.0, 1.0, 0.0),
            Parameter("mycelium.grain_hold", "Grain hold", 0, 1, 0, step=1, labels=ON_OFF),
            Parameter("mycelium.grain_drift", "Grain drift", 0.0, 1.0, 0.0),
            Parameter("mycelium.grain_pair", "Grain pair", 0, 1, 0, step=1, labels=ON_OFF),
            # Interactions (2C)
            Parameter("mycelium.spread", "Spread", 0.0, 1.0, 0.7),
            Parameter("mycelium.mutation", "Mutation", 0.0, 1.0, 0.3),
            Parameter("mycelium.resources", "Resources", 0.0, 1.0, 0.5),
            Parameter("mycelium.harmony", "Harmonic attraction", 0.0, 1.0, 0.5),
            Parameter("mycelium.tempo", "Pulse tempo", 40.0, 160.0, 72.0, unit="bpm", step=1),
            # Second growth (SG-A, Roy): organisms move now and then; 0 = still.
            Parameter("mycelium.movement", "Movement", 0.0, 1.0, 0.5),
            Parameter("mycelium.movement_on", "Movement switch", 0, 1, 1, step=1,
                      labels=ON_OFF),
            # SG-B (Roy's dice-roll contests); both switches at Roy's request, 2026-12-04.
            Parameter("mycelium.contest", "Contest", 0.0, 1.0, 0.5),
            Parameter("mycelium.contest_on", "Contest switch", 0, 1, 1, step=1, labels=ON_OFF),
            # SG-C strip slots: which species each Launch Control strip (and its
            # Launchpad buttons) plays; five different species, swapped, never doubled.
            *[Parameter(f"mycelium.strip_{k + 1}", f"Strip {k + 1} species", 0,
                        len(SPECIES) - 1, k, step=1, labels=SPECIES_NAMES)
              for k in range(STRIPS)],
            # One strip per species on the Launch Control (2G, Roy): level, activity,
            # tone and octave, listed together on the Controls page.
            *[p for s, n in zip(SPECIES, SPECIES_NAMES) for p in _species_strip(s, n)],
        ]

    @classmethod
    def describe_controls(cls, mapping: dict) -> str:
        return ("Launchpad pads: press an empty pad to plant an organism, press one to "
                "select it, hold to remove it, pressure feeds it. Shift + pad freezes it. "
                "The row under the grid chooses the species of strips 1-5 (hold one and "
                "press a strip's seed button to put that species on that strip, or press the "
                "up or down arrow to step that strip through the species); button 6 "
                "fades the whole field. Bottom row: seed each strip's species. Left column: "
                "Clear + pad removes, Duplicate + pad copies, Quantise steps the scale "
                "(Shift: key), Fixed Length thins out, Play pauses, Record records. Launch "
                "Control: strips 1-5 are the strips' species (each voice's own three knobs, "
                "e.g. Drone motion, shimmer, sub; fader level; upper button fades, lower "
                "seeds); strips 6-8 the ecosystem; faders 6 and 7 delay and reverb. Page "
                "arrows step presets, with Shift the species of the strip touched last. "
                "A tap of Shift switches the strip knobs to their second layer (three more of "
                "the voice's own; grains: spray, position, pitch scatter), where the upper "
                "buttons switch a species between Synth and Grains. Eight species: Drone, "
                "Mist, Pluck, Pulse, Bloom, and three that play sound files: Spore cloud "
                "(grains), Wanderer (walks through a recording), Resonator (a sound strikes "
                "tuned resonators); choose their sounds on the Samples page.")

    #: Parameters that belong to one species (2G): the screen's cue lights that species.
    SPECIES_PARAMETERS = {"mycelium.pluck_density": 2, "mycelium.tempo": 3,
                          "mycelium.pulse_chaos": 3}
    PER_SPECIES = ("mycelium.level_", "mycelium.motion_", "mycelium.tone_", "mycelium.octave_",
                   "mycelium.grains_", "mycelium.density_", "mycelium.size_", "mycelium.spray_",
                   "mycelium.position_", "mycelium.scatter_", "mycelium.width_",
                   
                   "mycelium.fade_", "mycelium.detune_",
                   *sorted({f"mycelium.{key}_" for v in CHARACTER.values() for key, _, _ in v}))

    def control_species(self, pid: str) -> int | None:
        for prefix in self.PER_SPECIES:
            if pid.startswith(prefix):
                name = pid[len(prefix):]
                return SPECIES.index(name) if name in SPECIES else None
        return self.SPECIES_PARAMETERS.get(pid)

    def __init__(self, host, rng: random.Random | None = None):
        super().__init__(host)
        self.eco = Ecosystem(rng)
        self.selected: int | None = None
        self.modifier = False
        self.clearing = False                   # Clear held: a pad removes (0.3.11)
        self.duplicating = False                # Duplicate held: a pad copies (0.3.11)
        self._held: dict[tuple, tuple] = {}     # (device, x, y) -> (press time, organism id, removable)
        self._last_step: float | None = None
        self.voices = SpeciesVoices(self)
        self.echoes = Echoes(self)              # 0.12.50a1 (E2): musical memory comes back as quiet Bloom voices
        self._resend = False
        self.gain = [1.0] * len(SPECIES)       # each species' fade (2G), 0-1
        self.gain_target = [1.0] * len(SPECIES)
        self._seed_flash = [-1.0] * len(SPECIES)
        self._now = 0.0
        self._build_from: float | None = None   # when the build-up began (None: not yet)
        self._wins = 0                # contests won (not ties), for the picture
        self.paused = False                     # the ecosystem's time stopped (2G)
        self.shift = False                      # Launch Control Shift held (SG-A)
        # The second knob layer (SG-D2): held Shift, or latched by a quick tap of Shift.
        # Roy found Shift + knob did nothing: the Launch Control keeps Shift + turn for
        # its own "touch" display (programmer's reference, display config bit 5).
        self.layer = False
        self._shift_down: float | None = None   # when Shift went down, while held
        self._shift_used = False                # another control was used meanwhile
        self.strips = [int(self.params.value(f"mycelium.strip_{k + 1}")) for k in range(STRIPS)]
        self._last_strip = 0                    # strip whose control was touched last
        self._species_held: list[int] = []      # species buttons held (strip numbers)
        self._fixing = False
        # Each species' grain sound (SG-D, SG-D2), and the species the Samples page's
        # "Use for" button chooses for: the strip touched last or the species chosen.
        self.sounds = [GrainSound(self, n, DEFAULT_SOUNDS[s], WANDERER_MAX_S if s == "wanderer" else MAX_S)
                       for s, n in zip(SPECIES, SOUND_LABELS)]
        self.sample_focus_species = self.species

    # Parameters -------------------------------------------------------------------

    @property
    def species(self) -> int:
        return int(self.params.value("mycelium.species"))

    def _plant(self, cell, velocity: int):
        o = self.eco.plant(cell, self.species, 0.3 + 0.4 * velocity / 127.0,
                           self.params.value("mycelium.lifespan"),
                           int(self.params.value("mycelium.population")))
        if o is None and self.eco.at(cell) is None:
            self.log(f"The field is full ({len(self.eco.organisms)} organisms): "
                     "raise the population limit or remove one")
        return o

    # Input ------------------------------------------------------------------------

    def handle_pad(self, e) -> None:
        self._pad((e.device, e.x, e.y), e.kind == "press", int(e.value))

    def _pad(self, key: tuple, pressed: bool, velocity: int = 100) -> None:
        cell = (key[1], key[2])
        if not pressed:
            held = self._held.pop(key, None)
            if held and held[1] in self.eco.organisms:
                self.eco.organisms[held[1]].feed = 0.0
            return
        o = self.eco.at(cell)
        if self.clearing:                        # Clear + organism: remove it at once
            if o is not None:
                self.eco.remove(o.id)
                if self.selected == o.id:
                    self.selected = None
            return
        if self.duplicating:                     # Duplicate + organism: a copy beside it
            if o is not None:
                self._duplicate(o)
            return
        if self.modifier:
            if o is not None:
                o.frozen = not o.frozen
                self.selected = o.id
            return
        planted = o is None
        if planted:
            o = self._plant(cell, velocity)
        if o is not None:
            # a newly planted organism is not removed by holding the same press
            self._held[key] = (self.clock(), o.id, not planted)
            self.selected = o.id

    def _duplicate(self, o) -> None:
        x, y = o.home
        free = [(x + dx, y + dy) for dx, dy in NEIGHBOURS
                if 0 <= x + dx < 8 and 0 <= y + dy < 8 and self.eco.at((x + dx, y + dy)) is None]
        if not free:
            self.log(f"No free square next to that {SPECIES_NAMES[o.species]} to copy it to.")
            return
        copy = self.eco.plant(self.eco.rng.choice(free), o.species, max(0.3, o.energy),
                              self.params.value("mycelium.lifespan"),
                              int(self.params.value("mycelium.population")))
        if copy is None:
            self.log(f"The field is full ({len(self.eco.organisms)} organisms): "
                     "raise the population limit or remove one")
        else:
            self.selected = copy.id

    def handle_pressure(self, e) -> None:
        amount = max(0.0, min(1.0, float(e.value) / 127.0))
        if e.control == "pad":
            keys = [(e.device, e.x, e.y)]
        else:                                  # channel pressure: every held pad of the device
            keys = [k for k in self._held if k[0] == e.device]
        for key in keys:
            held = self._held.get(key)
            o = self.eco.organisms.get(held[1]) if held else None
            if o is not None:
                o.feed = amount

    def handle_button(self, action: str, pressed: bool) -> None:
        if action != "shift" and pressed:
            self._used_with_shift()
        if action == "modifier":
            self.modifier = pressed
        elif action == "clear":
            self.clearing = pressed
        elif action == "duplicate":
            self.duplicating = pressed
        elif action in SPECIES_ACTIONS:
            k = SPECIES_ACTIONS[action]
            if pressed:
                self._species_held.append(k)
                self.host.set_from_screen("mycelium.species", self.strips[k])
            elif k in self._species_held:
                self._species_held.remove(k)
        elif action in SEED_ACTIONS and pressed and self._species_held:
            # SG-C: hold a species button and press a strip's seed button: that strip
            # takes the held species (the two strips swap, so all five stay).
            self.set_strip(SEED_ACTIONS[action], self.strips[self._species_held[-1]])
        elif action in FADE_ACTIONS and pressed and self.second_layer:   # Sound switch (SG-D2)
            self.toggle_grains(self.strips[FADE_ACTIONS[action]])
        elif action in FADE_ACTIONS and pressed:      # toggle: fade out, or back in
            i = self.strips[FADE_ACTIONS[action]]
            self.gain_target[i] = 0.0 if self.gain_target[i] > 0.5 else 1.0
        elif action == "pause" and pressed:
            self.paused = not self.paused
        elif action == "shift":
            self.shift = pressed
            now = self.clock()
            if pressed:
                self._shift_down, self._shift_used = now, False
            elif self._shift_down is not None:
                tap = not self._shift_used and now - self._shift_down < SHIFT_TAP_S
                self._shift_down = None
                if tap and KNOB_LAYER:                                  # a quick tap: latch the layer
                    self.layer = not self.layer
                    self.log("Knob layer 2 (synth: width, fade, detune; grains: spray, "
                             "position, pitch scatter); upper buttons switch Synth/Grains. "
                             "Tap Shift to go back." if self.layer
                             else "Knob layer 1")
        elif action in ("scale_next", "scale_previous") and pressed:
            # Track left/right step the scale; with Shift held, the key (SG-A).
            # Launchpad Pro Quantise (0.3.11): with its Shift, the key.
            pid = "mycelium.key" if (self.shift or self.modifier) else "mycelium.scale"
            p = self.params[pid]
            step = 1 if action == "scale_next" else -1
            self.host.set_from_screen(pid, (int(p.value) + step) % (int(p.maximum) + 1))
        elif action == "fade_all" and pressed:        # all out, or (any faded) all back in
            target = 1.0 if any(t < 0.5 for t in self.gain_target) else 0.0
            self.gain_target = [target] * len(SPECIES)
        elif action == "thin_out" and pressed:        # prune the weakest, gently
            candidates = [o for o in self.eco.organisms.values() if not o.frozen]
            if candidates:
                self.eco.remove(min(candidates, key=lambda o: (o.energy, -o.age)).id)
        elif action in SEED_ACTIONS and pressed:
            i = self.strips[SEED_ACTIONS[action]]
            v = self.params.value
            seeded = self.eco.seed_species(i, min(1.0, v("mycelium.mutation") + 0.3),
                                           int(v("mycelium.population")), v("mycelium.lifespan"))
            if seeded is not None:
                self._seed_flash[i] = self._now

    @property
    def second_layer(self) -> bool:
        return self.shift or self.layer

    def _used_with_shift(self) -> None:
        if self._shift_down is not None:
            self._shift_used = True

    def button_colour(self, action: str, colour: tuple) -> tuple:
        if action in ("modifier", "clear", "duplicate"):
            held = {"modifier": self.modifier, "clear": self.clearing,
                    "duplicate": self.duplicating}[action]
            return tuple(colour) if held else _scale(colour, 1 / 6)
        if action in SPECIES_ACTIONS:
            index = self.strips[SPECIES_ACTIONS[action]]
            return _scale(SPECIES_LED[index], 1.0 if index == self.species else 0.12)
        if action in FADE_ACTIONS and self.second_layer:   # Sound switch: pale = grains
            i = self.strips[FADE_ACTIONS[action]]
            return _pale(SPECIES_LED[i]) if self.grains(i) else _scale(SPECIES_LED[i], 0.15)
        if action in FADE_ACTIONS:                    # bright when sounding, dims as it fades
            i = self.strips[FADE_ACTIONS[action]]
            return _scale(SPECIES_LED[i], 0.08 + 0.92 * self.gain[i])
        if action == "pause":                         # lit while the field grows
            return _scale(colour, 0.15 if self.paused else 1.0)
        if action == "fade_all":                      # dims as the whole field fades
            return _scale(colour, 0.08 + 0.92 * max(self.gain))
        if action in SEED_ACTIONS:                    # dim; flashes bright when it seeds
            i = self.strips[SEED_ACTIONS[action]]
            return _scale(SPECIES_LED[i], 1.0 if self._now - self._seed_flash[i] < SEED_FLASH_S else 0.4)   # 0.2 looked off on the Pro (Roy)
        return colour

    def handle_touch(self, name: str, value) -> None:
        """From the screen picture: ("pad", (x, y, pressed)) and ("freeze", True)."""
        if name == "pad":
            x, y, pressed = value
            self._pad(("Screen", int(x), int(y)), bool(pressed))
        elif name == "freeze":
            o = self.eco.organisms.get(self.selected)
            if o is not None:
                o.frozen = not o.frozen

    def device_disconnected(self, device: str) -> None:
        for key in [k for k in self._held if k[0] == device]:
            self._pad(key, False)
        if device != "Screen":
            self.modifier = self.clearing = self.duplicating = False
            self._species_held.clear()
            self.shift, self._shift_down = False, None

    def release_all(self) -> None:
        """All off: every organism dies (each leaves its fading residue)."""
        self.eco.clear()
        self.selected = None
        self._held.clear()
        self.echoes.release_all(2.0, self.clock())
        self.voices.sync(self.clock())

    def reset(self) -> None:
        self.eco.clear(residue=False)
        self.selected = None
        self._held.clear()
        self.gain = [1.0] * len(SPECIES)
        self.gain_target = [1.0] * len(SPECIES)
        self.paused = False
        self.echoes.release_all(SWITCH_RELEASE_S, self.clock())
        self.voices.release_all(SWITCH_RELEASE_S, self.clock())

    def deactivate(self) -> None:
        """Switching away: fade every organism out over the switch fade. The field itself
        is not kept (AD-25), so it is emptied here: the framework keeps calling update()
        during the fade, and living organisms would otherwise get new synths."""
        self.echoes.release_all(SWITCH_RELEASE_S, self.clock())
        self.voices.release_all(SWITCH_RELEASE_S, self.clock())
        self.eco.clear(residue=False)
        self.selected = None
        self._held.clear()

    def release_resources(self) -> None:
        now = self.clock()
        self.echoes.release_all(0.1, now)
        self.voices.release_all(0.1, now)          # nothing should be left; be sure
        self.voices.end_tails(now)
        for sound in self.sounds:
            sound.release()

    # Controls page tabs (Roy, 2026-12-04) ----------------------------------------------

    FIELD_CONTROLS = ("mycelium.growth", "mycelium.population", "mycelium.lifespan",
                      "mycelium.spread", "mycelium.mutation", "mycelium.resources",
                      "mycelium.harmony", "mycelium.buildup")
    LAYER_CONTROLS = ("mycelium.hum", "mycelium.mist_body", "mycelium.haze", "mycelium.grit",
                      "mycelium.grain_shape", "mycelium.grain_hold", "mycelium.grain_drift",
                      "mycelium.grain_pair", "mycelium.shared_bloom", "mycelium.texture")
    MOVES_CONTROLS = ("mycelium.movement", "mycelium.movement_on", "mycelium.contest",
                      "mycelium.contest_on")
    SOUND_CONTROLS = ("mycelium.key", "mycelium.scale", "mycelium.warmth", "mycelium.tempo", "fx.delay",
                      "fx.delay_time", "fx.delay_feedback", "fx.reverb", "fx.reverb_size",
                      "master.volume")

    def control_groups(self) -> tuple:
        """Field, Moves (movement and contest), Sound, Layers (Hum, Mist body, Haze, Grit), Strips (and the species to plant),
        then one tab per species in its colour: level, its own
        knob, tone, octave and the Sound switch, plus the grain controls only while it
        plays grains."""
        groups = [("Field", None, self.FIELD_CONTROLS), ("Moves", None, self.MOVES_CONTROLS),
                  ("Sound", None, self.SOUND_CONTROLS), ("Layers", None, self.LAYER_CONTROLS),
                  ("Strips", None, ("mycelium.species",) +
                   tuple(f"mycelium.strip_{k + 1}" for k in range(STRIPS)))]
        for i, (s, n) in enumerate(zip(SPECIES, SPECIES_NAMES)):
            pids = [f"mycelium.level_{s}"]
            if s != "spore":
                pids += [own_knob(s), f"mycelium.grains_{s}"]
            if self.grains(i):
                pids += [f"mycelium.tone_{s}", f"mycelium.octave_{s}"]
                pids += [f"mycelium.{g}_{s}" for g in ("density", "size", "spray", "position",
                                                         "scatter")]
            else:                    # the voice's own knobs, in strip order, then Tone, Octave
                pids += [voice_parameter(s, k) for layer in VOICE_KNOBS[s] for k in layer]
                pids += [f"mycelium.tone_{s}", f"mycelium.octave_{s}"]
            groups.append((n, SPECIES_RGB[i], tuple(dict.fromkeys(pids))))
        return tuple(groups)

    # Grain mode (SG-D, SG-D2) ---------------------------------------------------------

    sample_slots = dict(zip(SPECIES, SOUND_LABELS))

    def grains(self, species: int) -> bool:
        """True if the species plays grains of its sound (Spore cloud always does)."""
        name = SPECIES[species]
        return name == "spore" or int(self.params.value(f"mycelium.grains_{name}")) == 1

    def needs_sound(self, species: int) -> bool:
        """True if the species' voice reads its sound file now (grains, or SG-E's own)."""
        return self.grains(species) or SPECIES[species] in SAMPLE_SPECIES

    def grain_buffer(self, species: int) -> int | None:
        return self.sounds[species].buffer()

    def spore_buffer(self) -> int | None:
        return self.grain_buffer(SPECIES.index("spore"))

    @property
    def spore_rel(self) -> str:
        return self.sounds[SPECIES.index("spore")].rel

    def toggle_grains(self, species: int) -> None:
        name = SPECIES[species]
        if name == "spore":
            self.log("Spore cloud always plays grains.")
            return
        on = not self.grains(species)
        self.host.set_from_screen(f"mycelium.grains_{name}", 1 if on else 0)

    def sample_choices(self) -> dict:
        return {s: sound.rel for s, sound in zip(SPECIES, self.sounds)}

    def sample_focus(self) -> str:
        return SPECIES[self.sample_focus_species]

    def sample_slot_in_use(self, slot: str) -> bool:
        """Spore cloud, Wanderer and Resonator always play their sound; the others only
        with their Grains switch on."""
        return slot in SPECIES and self.needs_sound(SPECIES.index(slot))

    def use_samples(self, choices: dict) -> None:
        self._build_from = None                 # a preset or the defaults: build up again
        for s, sound in zip(SPECIES, self.sounds):
            sound.choose(str(choices.get(s) or sound.default))
        self._resend = True

    def choose_sample(self, slot: str, rel: str) -> None:
        if slot not in SPECIES:
            return
        species = SPECIES.index(slot)
        self.sounds[species].choose(rel)
        self._resend = True
        name = SOUND_LABELS[species]
        if SPECIES[species] in SAMPLE_SPECIES:
            self.log(f"{name} plays {rel}")
        elif self.grains(species):
            self.log(f"{name} grains play {rel}")
        else:
            self.log(f"{name} grains will play {rel}: {name} is set to Synth "
                     "(Launch Control: Shift + its upper button switches it)")

    def _free_old_sounds(self, now: float) -> None:
        for sound in self.sounds:
            if sound.old:
                sound.free_old(now)

    def engine_replaced(self) -> None:
        # The organisms live on; their synths are started again on the new server.
        self.voices.forget()
        self.echoes.forget()
        for sound in self.sounds:                   # the bank forgot them with the server
            sound.forget()

    # Strip slots (SG-C) -------------------------------------------------------------

    def resolve(self, pid: str, touched: bool = False) -> str:
        if pid.startswith("mycelium.strip_") and pid.count(".") == 2:
            _, slot, role = pid.split(".")
            k = int(slot[len("strip_"):]) - 1
            species = self.strips[k]
            if touched:
                self._used_with_shift()
                self._last_strip = k
                self.sample_focus_species = species
            return strip_parameters(species, self.grains(species), self.second_layer and KNOB_LAYER)[role]
        if touched:
            s = self.control_species(pid)
            if s is not None and s in self.strips:
                self._last_strip = self.strips.index(s)
            if s is not None:
                self.sample_focus_species = s
        return pid

    @classmethod
    def default_resolve(cls, pid: str) -> str:
        if pid.startswith("mycelium.strip_") and pid.count(".") == 2:
            _, slot, role = pid.split(".")
            return strip_parameters(int(slot[len("strip_"):]) - 1)[role]
        return pid

    def control_colour(self, pid: str, colour: tuple) -> tuple:
        if pid.startswith("mycelium.strip_") and pid.count(".") == 2:
            species = self.strips[int(pid.split(".")[1][len("strip_"):]) - 1]
            colour = SPECIES_LED[species]
            if self.second_layer and KNOB_LAYER and not pid.endswith(".level"):
                # the second layer (SG-D2): paler, so the other knob meanings show
                colour = _pale(colour)
            return colour
        return colour

    def intercept_shared(self, action: str) -> bool:
        """Launch Control Shift + page up/down: step the species on the strip touched
        last (Roy's choice, 2026-12-02). Launchpad (0.10.7a2, Roy): hold a species button (row
        under the grid) and press the up or down arrow to step that strip's species: up goes to
        the next species in the list, down to the previous; the species is swapped with the
        strip that had it, so none is ever doubled."""
        self._used_with_shift()
        if action in ("nav_up", "nav_down") and self._species_held:
            k = self._species_held[-1]
            self.set_strip(k, (self.strips[k] + (1 if action == "nav_up" else -1)) % len(SPECIES))
            self.host.set_from_screen("mycelium.species", self.strips[k])   # pads plant it too
            return True
        if self.shift and action in ("preset_next", "preset_previous"):
            k = self._last_strip
            step = 1 if action == "preset_next" else -1
            self.set_strip(k, (self.strips[k] + step) % len(SPECIES))
            return True
        return False

    def set_strip(self, k: int, species: int) -> None:
        """Put `species` on strip k; the strip that had it takes strip k's old one."""
        self.host.set_from_screen(f"mycelium.strip_{k + 1}", species)

    def _strip_changed(self, k: int) -> None:
        new = int(self.params.value(f"mycelium.strip_{k + 1}"))
        old = self.strips[k]
        if new == old:
            return
        self.strips[k] = new
        if self._fixing:
            return
        other = next((j for j in range(STRIPS) if j != k and self.strips[j] == new), None)
        text = f"Strip {k + 1}: {SPECIES_NAMES[new]}"
        if other is not None:                        # swap, so no species is doubled
            self._fixing = True
            try:
                self.host.set_from_screen(f"mycelium.strip_{other + 1}", old)
                self.strips[other] = old
            finally:
                self._fixing = False
            text += f", strip {other + 1}: {SPECIES_NAMES[old]}"
        self.log(text)

    def parameter_changed(self, pid: str) -> None:
        if pid.startswith("mycelium.strip_"):
            self._strip_changed(int(pid[len("mycelium.strip_"):]) - 1)
            return
        if pid == "mycelium.species":
            self.sample_focus_species = self.species
        if pid.startswith("mycelium.grains_"):       # Sound switch (SG-D2)
            species = SPECIES.index(pid[len("mycelium.grains_"):])
            on = self.grains(species)
            if not self.needs_sound(species):        # freed once its grains have faded
                self.sounds[species].let_go()
            self.log(f"{SPECIES_NAMES[species]}: {'grains of ' + self.sounds[species].rel if on else 'synth'}")
        if pid in ("mycelium.key", "mycelium.scale", "mycelium.warmth", "mycelium.hum", "mycelium.mist_body",
                   "mycelium.haze", "mycelium.grit", "mycelium.shared_bloom", "mycelium.texture",
                   "mycelium.grain_shape", "mycelium.grain_hold",
                   "mycelium.grain_drift", "mycelium.grain_pair", "mycelium.pluck_density",
                   "mycelium.tempo", "mycelium.pulse_chaos") or \
                pid.startswith(self.PER_SPECIES):
            self._resend = True

    # Time -------------------------------------------------------------------------

    def build_level(self, now: float) -> float:
        """How far the build-up has come: 0 (calm, just begun) to 1 (full). Begins on the
        first step, after a preset or the defaults, and again whenever the field is empty."""
        minutes = self.params.value("mycelium.buildup")
        if self._build_from is None or not self.eco.organisms:
            self._build_from = now
        if minutes <= 0:
            return 1.0
        return max(0.0, min(1.0, (now - self._build_from) / (minutes * 60.0)))

    def update(self, now: float) -> None:
        for key, (since, oid, removable) in list(self._held.items()):
            if removable and now - since >= LONG_PRESS_S and oid in self.eco.organisms:
                self.eco.remove(oid)
                self._held[key] = (since, oid, False)
        self._free_old_sounds(now)
        self.echoes.update(now)
        if self._last_step is None:
            self._last_step = now
            return
        if now - self._last_step < STEP_S:
            return
        dt, self._last_step = now - self._last_step, now
        self._now = now
        board = getattr(self.host, "signals", None)       # 0.11.4a1: tell the ecosystem how lively the colony is (Stage C)
        if board is not None:
            board.set_level("mycelium", "vitality", min(1.0, sum(o.energy for o in self.eco.organisms.values()) / 6.0))
        for i, target in enumerate(self.gain_target):     # species fades (2G)
            g = self.gain[i]
            if g != target:
                step = dt / FADE_S
                self.gain[i] = min(target, g + step) if target > g else max(target, g - step)
        v = self.params.value
        if self.paused:                               # time stands still; the sound goes on
            self.voices.sync(now, force=self._resend)
            self._resend = False
            return
        growth = v("mycelium.growth")
        calm = self.build_level(now)
        limit = int(v("mycelium.population"))
        # Slow growth also slows spreading; during the build-up the field starts with
        # room for a quarter of its population to spread into (what is planted by hand
        # stays), and spreads, moves and contests less.
        self.eco.step(dt, growth, limit, spread_limit=max(1, round(limit * (0.25 + 0.75 * calm))),
                      spread=v("mycelium.spread") * min(1.0, growth) * (0.2 + 0.8 * calm),
                      mutation=v("mycelium.mutation"),
                      resources=v("mycelium.resources"), harmony=v("mycelium.harmony"),
                      lifespan=v("mycelium.lifespan"),
                      movement=(v("mycelium.movement") if v("mycelium.movement_on") else 0.0) * calm,
                      contest=(v("mycelium.contest") if v("mycelium.contest_on") else 0.0) * calm)
        self._report_contests(now)
        if self.selected not in self.eco.organisms:
            self.selected = None
        self.voices.sync(now, force=self._resend)
        self._resend = False

    # Output -----------------------------------------------------------------------

    @property
    def sounding(self) -> int:
        return len(self.eco.organisms)

    def _brightness(self, o) -> float:
        if o.frozen:
            return 0.35 + 0.5 * o.energy
        pulse = 0.82 + 0.18 * math.sin(2 * math.pi * o.phase)
        return (0.12 + 0.88 * o.energy) * pulse

    field_nav = True                         # NAV-B: the arrows move a square on the field

    def nav_cancel(self) -> None:
        self.selected = None

    def set_sample_focus(self, slot: str) -> None:
        if slot in SPECIES:
            self.sample_focus_species = SPECIES.index(slot)

    def step_sample_focus(self, step: int) -> None:
        self.sample_focus_species = (self.sample_focus_species + step) % len(SPECIES)

    def led_state(self, device: str, driver) -> dict:
        leds = self._field_leds(driver)
        if self.nav_cell is not None:            # NAV-B: the arrows' square pulses white
            x, y = self.nav_cell
            index = driver.led_index("pad", x, y)
            t = 0.5 + 0.5 * math.cos(2 * math.pi * (self.clock() % 1.2) / 1.2)
            base = leds.get(index, (0, 0, 0))
            leds[index] = tuple(int(c + (110 - c) * (0.35 + 0.65 * t)) for c in base)
        return leds

    def _field_leds(self, driver) -> dict:
        leds = {driver.led_index("pad", x, y): (0, 0, 0) for y in range(8) for x in range(8)}
        for r in self.eco.residues:
            k = 0.18 * r.strength
            if k > 0.02:
                leds[driver.led_index("pad", int(round(r.x)), int(round(r.y)))] = \
                    _scale(SPECIES_LED[r.species], k)
        for o in self.eco.organisms.values():
            colour = SPECIES_LED[o.species]
            k = o.converting
            if k is not None:                          # turning into the winner (SG-B)
                old = SPECIES_LED[o.was]
                colour = tuple(int(a + (b - a) * k) for a, b in zip(old, colour))
            if o.frozen:                               # paler: mixed towards white
                colour = tuple(int(c * 0.6 + 127 * 0.4) for c in colour)
            k = self._brightness(o)
            if o.id == self.selected:
                k = min(1.0, k * 1.25 + 0.1)
            x, y = int(round(o.x)), int(round(o.y))      # a gliding organism's light hops over
            leds[driver.led_index("pad", x, y)] = _scale(colour, k)
        return leds

    TIE_SHOW_S = 5.0

    def _report_contests(self, now: float) -> None:
        """Say what each contest did (Roy, 2026-12-04: make it clear when a fight is
        happening): one status line per roll, and the picture lists conversions under
        way. Dice: d20, plus up to 3 for energy, plus 3 for each extra member (AD-36)."""
        for sides, lost in self.eco.results:
            rolled = " vs ".join(f"{SPECIES_NAMES[sp]} {roll}" + (f" (x{n})" if n > 1 else "")
                                 for sp, roll, n in sides)
            winner = SPECIES_NAMES[sides[0][0]]
            if lost is None:
                self._tie = (f"{rolled}: tie", now)
                self.log(f"Contest: {rolled}. A tie at the top, nothing changes.")
                continue
            self._wins += 1
            if not lost:                               # the losers do not touch a winner
                self.log(f"Contest: {rolled}. {winner} wins, but the losers are out of "
                         "its reach: nothing changes.")
                continue
            losers = sorted({SPECIES_NAMES[self.eco.organisms[i].was]
                             for i in lost if i in self.eco.organisms})
            who = " and ".join(losers)
            self.log(f"Contest: {rolled}. {len(lost)} {who} "
                     f"{'becomes' if len(lost) == 1 else 'become'} {winner}.")
        self.eco.results.clear()

    def _fight_lines(self) -> tuple:
        lines = []
        for o in self.eco.organisms.values():
            if o.was is not None and o.rolls:
                lines.append(f"{SPECIES_NAMES[o.species]} {o.rolls[0]} beat "
                             f"{SPECIES_NAMES[o.was]} {o.rolls[1]}: turning "
                             f"{o.converting * 100:.0f}%")
        tie = getattr(self, "_tie", None)
        if tie and self._now - tie[1] < self.TIE_SHOW_S:
            lines.append(tie[0])
        if self.eco.contests:
            lines.append(f"Contests so far {self.eco.contests}, won {self._wins}")
        return tuple(lines)

    def visual_state(self) -> dict:
        field = tuple((o.id, o.species, round(o.x, 2), round(o.y, 2), round(o.energy, 2),
                       round(o.life, 2), o.frozen, o.seedling)
                      for o in self.eco.organisms.values())
        links = tuple((round(a.x, 2), round(a.y, 2), round(b.x, 2), round(b.y, 2), b.species)
                      for a, b in self.eco.links())
        relations = tuple((round(a.x, 2), round(a.y, 2), round(b.x, 2), round(b.y, 2),
                           a.species, b.species) for a, b in self.eco.relations())
        residues = tuple((round(r.x, 2), round(r.y, 2), r.species, round(r.strength, 2))
                         for r in self.eco.residues)
        selected = self.eco.organisms.get(self.selected)
        info = None
        if selected is not None:
            info = (SPECIES_NAMES[selected.species], round(selected.energy, 2),
                    int(selected.age), int(selected.lifespan), selected.frozen)
        near = ""
        if selected is not None:                  # neighbour reactions, named (2F)
            tone, rate, motion = self.eco.reactions(selected)
            words = (["darker"] if tone < -0.01 else ["brighter"] if tone > 0.01 else []) + \
                    (["livelier"] if rate > 1.01 else []) + (["more motion"] if motion > 0.01 else [])
            if any(n.species == 0 and n.species != selected.species and not n.seedling
                   for n in self.eco.neighbours(selected)):
                words.append("fed")
            near = ", ".join(words)
        converting = {o.id: (o.was, round(o.converting, 2))
                      for o in self.eco.organisms.values() if o.was is not None}
        return {"field": field, "converting": converting, "fights": self._fight_lines(), "residues": residues, "selected": self.selected,
                "info": info, "near": near, "species": self.species, "links": links, "relations": relations,
                "palette": tuple(zip(SPECIES_NAMES, SPECIES_RGB)),
                "gain": tuple(round(g, 2) for g in self.gain),
                "paused": self.paused,
                "resources": round(self.params.value("mycelium.resources"), 2),
                "space": round(self.params.value("fx.reverb"), 2),
                "population": len(self.eco.organisms),
                "cursor": self.nav_cell,
                "limit": int(self.params.value("mycelium.population"))}

    # State ------------------------------------------------------------------------

    def memory_notes(self) -> list:
        """0.12.50a1 (E2): what the scrapbook writes down for MYCELIUM: up to 8 of the strongest grown organisms'
        squares and energies, [(x, y, energy)]. Read only."""
        grown = [o for o in self.eco.organisms.values() if not o.seedling and o.energy >= 0.2]
        grown.sort(key=lambda o: -o.energy)
        return [(o.cell[0], o.cell[1], round(o.energy, 2)) for o in grown[:8]]

    def memory_playable(self) -> str:
        return "" if self.eco.organisms else "the MYCELIUM field is empty (the Test voice is not part of it: plant some organisms)"

    @property
    def memory_active(self) -> bool:
        return self.echoes.active

    def memory_stop(self, seconds: float = 2.0) -> None:
        self.echoes.release_all(max(2.0, seconds), self.clock())

    def memory_echo(self, notes, slow: float, strength: float) -> int:
        """Play a changed memory softly; returns how many notes were scheduled."""
        return self.echoes.play(notes, slow, strength, self.clock())

    def save_state(self) -> dict:
        return self.eco.save()

    def restore_state(self, state: dict) -> None:
        self.eco.restore(state)
        self.selected = None
