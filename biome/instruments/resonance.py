"""RESONANCE (Stage 5, DESIGN_SPEC §7.5; plan "RESONANCE: build proposal", approved by Roy
2026-12-11). RS-A: the sculpture.

A virtual acoustic sculpture: sixteen resonating objects in a 4 x 4 layout that you strike.
Each object is a block of 2 x 2 pads on the Launchpad (and on the screen). Its pitch comes
from the Key and Scale: the bottom-left object is the lowest note, each step right is the
next scale note, and each row up starts four notes higher. An object is made of Wood,
Glass or Metal (modal synthesis, `biome_res_modal`: a bank of six ringing modes whose
ratios and decay times follow the material; an artistic approximation, not a claim of
exact physics).

Which of the four pads you hit is where the object is struck: the lower pads strike near
the centre (warm, round), the upper pads near the edge (bright, thin); the left pad of
each row is a little nearer the centre than the right. Velocity is how hard.

Pads: a pad strikes its object; hold it and press harder to bow it (RS-B: it keeps
singing while you press; on the screen, holding a pad bows it gently). Shift (Pro MK3 top
left) + a pad changes that object's material (Wood, Glass, Metal, Wood...). Clear
(Pro MK3 left column), then a pad, SILENCES that object: it stops ringing at once (not to
be confused with the Damping knob, which only sets how fast and how dark new strikes fade).
Freeze (Pro MK3 left_7, Launch Control Play, or the screen button) keeps everything
ringing, and every new strike too, until you freeze again.

Coupling (RS-B): a strike also moves its four neighbours a little, which passes on to their
neighbours and dies out: Coupling is how much, Energy transfer how far, Energy movement how
fast. It is bounded (at most four hops, no ping-pong, 16 sympathetic strikes a second).

Launch Control XL 3: strips 1-4 top Tension (pitch, plus or minus a fifth), Damping,
Stiffness, Excitation; middle Energy movement, Coupling, Energy transfer, Modulation depth;
bottom Brightness, Ring (how long objects ring), Harmonicity, Noise. Strip 6 Delay time,
Delay feedback, and bottom Spatial spread; strip 7 Reverb size; strip 8 Global energy
top, and Random variation in the middle. Faders 1-3 the Wood, Glass and Metal levels; 6 the
delay, 7 the reverb. Upper buttons 1-3 mute a material.

External audio and Rhythm mode come in the next milestones (RS-C to RS-E). Every strike is
a control message to the audio server (AD-3): the simulation here is only the objects'
energy for the lights and the queue of sympathetic strikes.
"""

from __future__ import annotations

import collections
import math
import random
from types import SimpleNamespace

from ..core.parameters import Parameter
from .base import Instrument
from .mycelium_grains import GrainSound
from .resonance_evolve import CYCLE_BARS, FOLLOW_BARS, SHAPES, WANDER_DEPTH, Smooth, Wander, arc
from .resonance_rhythm import BEATS_PER_BAR, PATTERN_NAMES, PATTERNS, Loop
from .mycelium_sound import KEY_NAMES, SCALE_NAMES, SCALES

BLOCKS = 4                       # objects per side
OBJECTS = BLOCKS * BLOCKS
SIZE = 8                         # pads per side
MATERIALS = ("Wood", "Glass", "Metal", "Membrane", "String", "Stone")
MATERIAL_COLOURS = ((205, 140, 70), (200, 235, 235), (140, 160, 210),     # 0-255
                    (215, 100, 110), (150, 205, 105), (165, 160, 150))
STRIKE_SOUND_DEFAULT = "Pulse.wav"   # RS-C: a library sound can strike the objects
STRIKE_SOUND_MAX_S = 60.0
EXCITER_NAMES = ("Click", "Sample", "Input")

#: Starting material of each row of objects, top to bottom (the lowest notes are wood).
ROW_MATERIALS = (1, 2, 0, 0)
ROOT_MIDI = 36                   # C2 plus Key: the bottom-left object
#: Place of a strike (0 near the centre, 1 near the edge) for the pad within its block:
#: [row in block, column in block] with row 0 on top.
PLACES = ((0.65, 0.9), (0.1, 0.35))
STRIKE_AMP = 0.2                 # an object's level at full fader and full velocity
MATERIAL_RING_S = (0.5, 3.0, 5.0, 0.9, 2.5, 0.8)  # first-mode ring time at Ring 0.5 (as the SynthDef)
MAX_STRIKES_PER_S = 24           # a bound on the control messages and voices
FLASH_S = 0.15                   # a pad flashes white this long when struck
DAMP_RELEASE_S = 0.12
RETRIGGER_RELEASE_S = 0.06       # an object struck again fades its last ring this fast
MIN_ENERGY = 0.04                # below this an object is quiet for the lights and count
TENSION_SEMITONES = 7.0          # Tension at its ends: a fifth down or up
# RS-B: coupling, bowing and Freeze
MAX_HOPS = 4                     # a strike passes its energy on at most this far
MIN_COUPLED_VELOCITY = 0.06      # weaker than this, a passed-on strike is not made
COUPLED_REFRACTORY_S = 0.2       # an object that just sounded ignores sympathetic strikes
MAX_COUPLED_PER_S = 16           # a bound on sympathetic strikes a second (all together)
MAX_QUEUE = 32                   # and on strikes waiting their turn
BOW_DEADZONE = 0.15              # pressure below this (a resting finger) does not bow
# Input strikes: an onset must reach a level (post-gain peak, 0-1) and be a multiple of the
# recent background; "Input strike sensitivity" 0-1 sets both: 0 needs a loud clap (level
# 0.2, 4 times the background), 1 reacts to the faintest sound (0.01, 1.5 times).
INPUT_STRIKE_GAP_S = 0.15        # at most one input strike this often (about 6 a second)
SCREEN_BOW = 0.45                # holding a pad on the screen bows at this level after a moment
SCREEN_BOW_AFTER_S = 0.3
PULSE_S = 0.25                   # a travelling pulse on a link stays this long at most
NEIGHBOURS = ((1, 0), (-1, 0), (0, 1), (0, -1))
# RS-D Rhythm mode: the sculpture as a kit. By row of objects, top to bottom: ticks (metal,
# an octave up), snaps (glass), blocks (wood), kicks (membrane, an octave down). Each:
# (material, pitch multiplier, ring multiplier, damping, hardness, noise).
KIT = ((2, 2.0, 0.18, 0.6, 1.0, 0.5),
       (1, 1.0, 0.12, 0.7, 1.0, 0.3),
       (0, 1.0, 0.35, 0.5, 0.8, 0.1),
       (3, 0.5, 0.6, 0.4, 0.6, 0.1))
KIT_GAIN = 1.6                 # short hits sound quieter at the same peak: lift them
KIT_NAMES = ("Ticks", "Snaps", "Blocks", "Kicks")
# RS-K1 kits (proposal depth/resonance-rhythm-v2.md). Each: (name, row names, rows), rows as in KIT.
# Classic is the sound as it was before kits and stays the default. The others are built from
# the same modal synth (no new synthdef) and lean warm: lower hardness and noise, long-ish
# damping, no metal. Materials: 0 wood, 1 glass, 2 metal, 3 membrane, 4 string, 5 stone.
# These are first guesses for Roy's ears: the numbers are the thing to tune after listening.
KITS = (
    ("Classic", KIT_NAMES, KIT),
    ("Wood", ("Taps", "Knocks", "Blocks", "Logs"),
     ((0, 1.5, 0.25, 0.5, 0.45, 0.10), (0, 1.0, 0.30, 0.5, 0.40, 0.08),
      (0, 0.75, 0.40, 0.45, 0.40, 0.05), (0, 0.5, 0.50, 0.4, 0.35, 0.05))),
    ("Soft glass", ("Chimes", "Drops", "Bells", "Stones"),
     ((1, 1.0, 0.20, 0.75, 0.30, 0.05), (1, 0.75, 0.25, 0.7, 0.30, 0.05),
      (1, 0.5, 0.30, 0.7, 0.25, 0.03), (5, 0.5, 0.40, 0.6, 0.25, 0.03))),
    ("Skins", ("Slaps", "Hands", "Toms", "Drums"),
     ((3, 1.0, 0.25, 0.5, 0.40, 0.08), (3, 0.75, 0.35, 0.5, 0.40, 0.06),
      (3, 0.5, 0.45, 0.45, 0.35, 0.05), (3, 0.35, 0.60, 0.4, 0.30, 0.05))),
    ("Sub", ("Pulse", "Thump", "Boom", "Deep"),
     ((3, 0.5, 0.40, 0.5, 0.30, 0.05), (3, 0.35, 0.50, 0.45, 0.30, 0.04),
      (3, 0.25, 0.60, 0.4, 0.25, 0.03), (3, 0.18, 0.80, 0.35, 0.25, 0.02))),
)
# Output gain by kit (0.10.9a2, Roy: the kits were quiet even at max). The synth's `amp` stops at
# 0.25, which Classic's hits already reach, so the lift is a new synth `gain` multiplier. Measured in an
# offline render of every row at full velocity (my cloud check): Classic -44 to -38 dB RMS over the first
# half second, the new kits -45 to -36. With these gains: Classic -42 to -34, Wood -41 to -33, Soft glass -35 to -31, Skins -36 to -31, Sub about -30 (Sub 2.5 was too hot at -29), worst peak 0.22 (-13 dBFS), no clipping.
KIT_GAIN_OUT = (1.7, 2.0, 2.0, 2.0, 2.2)
KIT_MIN_HZ = 35.0              # the new kits never go below this (a rounded thump, not a rumble)
# Tone (resonance.kit_tone) 1 = the kit as written ("Normal"); 0 = "Soft": a duller strike, less
# noise tick and fewer upper modes. Soft only ever takes away top end.
TONE_HARD_CUT, TONE_NOISE_CUT, TONE_BRIGHT_CUT = 0.45, 0.8, 0.5
LOOP_BARS = (1, 2, 4)
SECOND = {"tension": "ratchet", "damping": "dropout", "stiffness": "displacement",
          "excitation": "glitch", "movement": "crawl", "coupling": "sample_length",
          "transfer": "sample_start", "modulation": "tempo", "bright": "level_6", "ring": "key",
          "harmonic": "scale", "noise": "loop_level",
          "energy": "rain", "random": "density"}          # strip 8 top and middle: Rain, Rain density      # knob layer 2 (Launch Control Shift)
DEVELOPMENT_STEPS = (0.0, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1.0)   # the row under the Launchpad grid
SOUND_KNOBS = ("tension", "damping", "stiffness", "excitation", "movement", "coupling", "transfer",
               "modulation", "bright", "ring", "harmonic", "noise")        # strips 1-4: LED = the voice
SHIFT_TAP_S = 0.5              # a Launch Control Shift press this short, alone, latches layer 2
KNOB_LAYER = False            # 0.10.6a1: no Shift knob layer on the Launch Control (sparse layout); True brings it back
DEV_MAX_PENDING = 24           # extra hits (ratchets, stutters, crawls) waiting to sound
DEV_GAP = 0.0625               # beats between the fast repeats of a ratchet or a crawl
QUANTISE_NAMES = ("Free", "1/16", "1/8", "1/4", "1 bar")
QUANTISE_BEATS = (None, 0.25, 0.5, 1.0, 4.0)
TEMPO_STEP, TEMPO_STEP_SHIFT = 1.0, 10.0


def midi_to_hz(note: float) -> float:
    return 440.0 * 2 ** ((note - 69) / 12)


def object_hz(degree: int, key: int, scale: int) -> float:
    """The pitch of scale step `degree` (0 = lowest) in the chosen Key and Scale."""
    steps = SCALES[scale] if 0 <= scale < len(SCALES) else SCALES[0]
    root = ROOT_MIDI + key
    if steps is None:                                  # harmonic series of the root
        hz = midi_to_hz(root) * (degree + 1)
    else:
        octave, i = divmod(degree, len(steps))
        hz = midi_to_hz(root + 12 * octave + steps[i])
    return min(hz, 2000.0)


def object_of_pad(x: int, y: int) -> int:
    """The object (0-15, left to right, top to bottom) a pad belongs to."""
    return (y // 2) * BLOCKS + (x // 2)


def degree_of(obj: int) -> int:
    bx, by = obj % BLOCKS, obj // BLOCKS
    return bx + BLOCKS * (BLOCKS - 1 - by)


def place_of_pad(x: int, y: int) -> float:
    return PLACES[y % 2][x % 2]


class Resonance(Instrument):
    dsp_cost = 4.0       # 0.10.0: % of the Mac mini one more copy adds (Roy: five instruments, PRISM 18%, about 26% in all)
    level_trim_db = 1.5      # 0.10.0: evened out against MYCELIUM when several instruments play
    id = "resonance"
    name = "RESONANCE"
    concept = "Virtual acoustic sculpture"
    palette = ((196, 188, 168), (170, 176, 180))           # stone, ivory, metal (spec §8)
    sounding_word = "object"
    effects = {"fx.reverb": 0.2, "fx.delay": 0.0, "fx.reverb_size": 0.7,
               "fx.delay_time": 0.45, "fx.delay_feedback": 0.3}

    def __init__(self, host):
        super().__init__(host)
        self.materials = [ROW_MATERIALS[o // BLOCKS] for o in range(OBJECTS)]
        self.nodes: list = [None] * OBJECTS              # the synth ringing now, per object
        self.energy = [0.0] * OBJECTS                    # 0-1, for the lights and picture
        self._tau = [1.0] * OBJECTS                      # seconds the energy fades over
        self.flashes: dict = {}                          # pad -> time it was struck
        self.selected: int | None = None
        self.shift = False                               # Launch Control Shift held (knob layer 2)
        self.layer2 = False                              # ... or latched by a quick tap
        self._shift_down: float | None = None
        self._shift_used = False
        self._rain_due = 0.0
        self._rain_log_t, self._rain_drops = 0.0, 0
        self._pending: list = []                         # RS-E: (due beat, obj, velocity, place)
        self._beat = 0.0                                 # beats since Rhythm mode started
        self._gap_until = 0.0                            # glitch: silence until this beat
        self._wander = Wander(random.Random(23))                 # RS-K3: Evolve's slow drift
        self._smooth = Smooth()                          # ... and its glide
        self._evolve = (0.0, 0.0)                        # (busy, sparse) now, as smoothed
        self._follow_beat = 0.0                          # beats since Follow last rolled on
        self._coupling_saved = None                      # coupling before Rhythm mode / the Duplicate toggle
        self.clearing = False                            # Clear pressed: the next pad damps
        self.material_armed = False                      # screen Material: the next tap changes it
        self.modifier = False                            # Shift (Pro MK3 top left) held
        self.muted: set = set()                          # materials muted (upper buttons)
        self._last: float | None = None
        self._strikes: collections.deque = collections.deque()
        self._memory_log: collections.deque = collections.deque(maxlen=32)   # 0.12.60a1 (E3): (time, object, velocity, place) of strikes
        self._memory_pending: list = []               # memory echoes waiting to sound: [at, object, velocity, place]
        self._memory_until = 0.0
        # RS-B
        self.frozen = False                              # Freeze: everything rings until unfrozen
        self._queue: list = []                           # (time, object, velocity, hops) waiting
        self._sounded = [-1e9] * OBJECTS                 # when each object last sounded
        self._coupled_times: collections.deque = collections.deque()
        self.pulses: list = []                           # (from, to, start time) travelling energy
        self._held: dict = {}                            # (device, x, y) -> (object, time pressed)
        self.bow = [0.0] * OBJECTS                       # bowing level per object (0-1)
        self._rng = random.Random(11)
        self.loop = Loop()
        self.loop_flash = -1e9                           # when the loop last played a hit
        self._beat_phase = 0.0
        self.sound = GrainSound(self, "RESONANCE strike", STRIKE_SOUND_DEFAULT, STRIKE_SOUND_MAX_S)
        self.coupled_played = 0
        self._in_floor = 0.0                             # the recent background input level
        self._in_last = 0.0
        self._in_strike_at = -1e9
        self.input_strikes = 0
        self.strikes_played = 0
        self.strikes_dropped = 0

    # Description --------------------------------------------------------------

    @classmethod
    def parameters(cls) -> list:
        return [
            Parameter("resonance.tension", "Tension", 0.0, 1.0, 0.5),
            Parameter("resonance.damping", "Damping (shorter, darker ring)", 0.0, 1.0, 0.3),
            Parameter("resonance.stiffness", "Stiffness", 0.0, 1.0, 0.3),
            Parameter("resonance.excitation", "Excitation", 0.0, 1.0, 0.6),
            Parameter("resonance.bright", "Brightness", 0.0, 1.0, 0.5),
            Parameter("resonance.ring", "Ring", 0.0, 1.0, 0.5),
            Parameter("resonance.harmonic", "Harmonicity", 0.0, 1.0, 0.0),
            Parameter("resonance.noise", "Noise", 0.0, 1.0, 0.2),
            Parameter("resonance.space", "Spatial spread", 0.0, 1.0, 0.6),
            # RS-B
            Parameter("resonance.coupling", "Coupling (how much a strike moves its neighbours)", 0.0, 1.0, 0.35),
            Parameter("resonance.transfer", "Energy transfer (how far it travels on)", 0.0, 1.0, 0.5),
            Parameter("resonance.movement", "Energy movement (how fast it travels)", 0.0, 1.0, 0.4),
            Parameter("resonance.modulation", "Modulation depth (wobble of pitch and level)", 0.0, 1.0, 0.0),
            Parameter("resonance.energy", "Global energy", 0.0, 1.0, 0.5),
            Parameter("resonance.random", "Random variation", 0.0, 1.0, 0.0),
            Parameter("resonance.level_1", "Wood level", 0.0, 1.0, 0.8),
            Parameter("resonance.level_2", "Glass level", 0.0, 1.0, 0.8),
            Parameter("resonance.level_3", "Metal level", 0.0, 1.0, 0.8),
            Parameter("resonance.level_4", "Membrane level", 0.0, 1.0, 0.8),
            Parameter("resonance.level_5", "String level", 0.0, 1.0, 0.8),
            Parameter("resonance.level_6", "Stone level", 0.0, 1.0, 0.8),
            # RS-C
            # RS-D: Rhythm mode
            Parameter("resonance.rhythm", "Rhythm mode (the sculpture as a kit)", 0, 1, 1, step=1,
                      labels=("Off", "On")),
            Parameter("resonance.tempo", "Tempo", 40.0, 200.0, 100.0, unit="bpm", step=1),
            # RS-K1: kits (Classic = the sound before kits)
            Parameter("resonance.kit", "Kit (the sounds of the four rows in Rhythm mode)", 0, len(KITS) - 1, 0,
                      step=1, labels=tuple(k[0] for k in KITS)),
            Parameter("resonance.kit_tone", "Kit tone (Soft: duller and quieter top end; Normal: as written)",
                      0.0, 1.0, 1.0),
            *[Parameter(f"resonance.voice_{i}", f"Kit row {i} level", 0.0, 1.0, 1.0) for i in range(1, 5)],
            *[Parameter(f"resonance.voice_mute_{i}", f"Kit row {i} mute", 0, 1, 0, step=1,
                        labels=("Sounds", "Muted")) for i in range(1, 5)],
            Parameter("resonance.loop_bars", "Loop length", 0, 2, 1, step=1,
                      labels=("1 bar", "2 bars", "4 bars")),
            Parameter("resonance.loop_quantise", "Quantise (how recorded hits snap)", 0, 4, 1, step=1,
                      labels=QUANTISE_NAMES),
            Parameter("resonance.loop_level", "Loop level", 0.0, 1.0, 0.8),
            # RS-E: the loop develops by itself (playback only: the loop you played is kept)
            Parameter("resonance.development", "Development (how far the loop strays from what you played)",
                      0.0, 1.0, 0.0),
            # RS-K3: Evolve, a slow arc that moves Development up and back by itself (0 = off)
            Parameter("resonance.evolve", "Evolve (how far the arc takes the loop; 0 is off)", 0.0, 1.0, 0.0),
            Parameter("resonance.evolve_shape", "Evolve shape (Hold, Build, Break, Return)", 0, len(SHAPES) - 1, 1,
                      step=1, labels=SHAPES),
            Parameter("resonance.evolve_bars", "Evolve length", 0, len(CYCLE_BARS) - 1, 1, step=1,
                      labels=tuple(f"{b} bars" for b in CYCLE_BARS)),
            Parameter("resonance.follow", "Follow (roll on to the next pattern that has a loop)", 0,
                      len(FOLLOW_BARS) - 1, 0, step=1,
                      labels=("Off",) + tuple(f"every {b} bars" for b in FOLLOW_BARS[1:])),
            Parameter("resonance.ratchet", "Ratchet (hits split into fast repeats)", 0.0, 1.0, 0.5),
            Parameter("resonance.dropout", "Dropout (hits sometimes missing)", 0.0, 1.0, 0.5),
            Parameter("resonance.displacement", "Displacement (hits drift off and back on the beat)",
                      0.0, 1.0, 0.5),
            Parameter("resonance.glitch", "Glitch (stutters and sudden gaps)", 0.0, 1.0, 0.5),
            Parameter("resonance.rain", "Rain (tiny random hits under everything; 0 is off)", 0.0, 1.0, 0.0),
            Parameter("resonance.density", "Rain density (how often the drops fall)", 0.0, 1.0, 0.35),
            Parameter("resonance.crawl", "Crawl (a hit sets off a run across the grid)", 0.0, 1.0, 0.5),
            Parameter("resonance.sample_level", "Sample heard in the strike", 0.0, 1.0, 0.7),
            Parameter("resonance.sample_length", "Sample slice length", 0.03, 1.5, 0.3, curve="exp",
                      unit="s"),
            Parameter("resonance.sample_start", "Sample slice start (random variation moves it)",
                      0.0, 1.0, 0.0),
            Parameter("resonance.exciter", "Strike with (Sample: choose it on the Samples page; Input: a slice of the "
                      "live sound comes through with each strike)", 0, 2, 0,
                      step=1, labels=EXCITER_NAMES),
            Parameter("resonance.input", "Live input rings objects that sound (older way; not on the controls)", 0, 1, 0, step=1,
                      labels=("Off", "On")),
            Parameter("resonance.input_strike", "Input strikes the selected object", 0, 1, 0, step=1,
                      labels=("Off", "On")),
            Parameter("resonance.input_sensitivity", "Input strike sensitivity (higher: fainter sounds strike)",
                      0.0, 1.0, 0.4),
            Parameter("resonance.input_level", "Input level (Strike with Input, Input strikes)", 0.0, 1.0, 0.3),
            Parameter("resonance.key", "Key", 0, 11, 9, step=1, labels=KEY_NAMES),
            Parameter("resonance.scale", "Scale", 0, len(SCALE_NAMES) - 1, 0, step=1,
                      labels=SCALE_NAMES),
        ]

    @classmethod
    def describe_controls(cls, mapping: dict) -> str:
        return ("RESONANCE: a sculpture of sixteen objects, each a block of four pads. Press a "
                "pad to strike its object (lower pads near the centre: warm; upper pads near "
                "the edge: bright; harder is louder). Shift + a pad changes the object's "
                "material (Wood, Glass, Metal). Clear and then a pad silences it. Hold a pad and press "
                "harder to bow it (it keeps singing); a strike moves its neighbours a little "
                "(Coupling). Freeze keeps everything ringing until you unfreeze.")

    def control_groups(self) -> tuple:
        return (("Sculpture", None, ("resonance.tension", "resonance.damping", "resonance.stiffness",
                                     "resonance.harmonic", "resonance.bright", "resonance.ring")),
                ("Strike", None, ("resonance.excitation", "resonance.noise", "resonance.space",
                                  "resonance.energy", "resonance.random", "resonance.modulation",
                                  "resonance.key", "resonance.scale")),
                ("Coupling", None, ("resonance.coupling", "resonance.transfer", "resonance.movement")),
                ("Rhythm", None, ("resonance.rhythm", "resonance.kit", "resonance.kit_tone",
                                  "resonance.voice_1", "resonance.voice_2", "resonance.voice_3",
                                  "resonance.voice_4", "resonance.tempo", "resonance.loop_bars",
                                  "resonance.loop_quantise", "resonance.loop_level", "resonance.development",
                                  "resonance.evolve", "resonance.evolve_shape", "resonance.evolve_bars", "resonance.follow",
                                  "resonance.ratchet", "resonance.dropout", "resonance.displacement",
                                  "resonance.glitch", "resonance.crawl", "resonance.rain", "resonance.density")),
                ("Sources", None, ("resonance.exciter", "resonance.input_strike",
                                   "resonance.input_sensitivity", "resonance.input_level",
                                   "resonance.sample_level", "resonance.sample_length",
                                   "resonance.sample_start")),
                ("Materials", None, ("resonance.level_1", "resonance.level_2", "resonance.level_3",
                                     "resonance.level_4", "resonance.level_5", "resonance.level_6",
                                     "fx.reverb", "fx.reverb_size", "fx.delay", "fx.delay_time",
                                     "fx.delay_feedback", "master.volume")))

    # Life cycle ---------------------------------------------------------------

    def activate(self) -> None:
        self._last = None
        # 0.10.1a2 (Roy): RESONANCE starts in Rhythm mode, so Coupling starts off as it does
        # when Rhythm is switched on (it comes back when Rhythm is switched off).
        c = self.params.value("resonance.coupling")
        if self.rhythm and c > 0 and self._coupling_saved is None:
            self._coupling_saved = c
            self.host.set_from_screen("resonance.coupling", 0.0)

    def deactivate(self) -> None:
        self.release_all()
        self.loop.stop()
        self.clearing = self.material_armed = self.modifier = self.frozen = False
        self._queue.clear()
        self._held.clear()
        self.pulses.clear()

    def release_all(self) -> None:
        self._memory_pending.clear()
        for obj in range(OBJECTS):
            self._stop(obj, 0.4)
            self.energy[obj] = 0.0
            self.bow[obj] = 0.0
        self._queue.clear()

    def on_all_off(self) -> None:
        """The All off button (Launchpad Pro right_7, Launchpad X scene_7, the screen's All notes off):
        Rain would go on dropping notes, so it is switched off too (Roy 2026-12-20)."""
        if self.params.value("resonance.rain") > 0.0:
            self.host.set_from_screen("resonance.rain", 0.0)
            self.log("Rain switched off too (raise Rain to bring it back).")

    def release_resources(self) -> None:
        self.sound.release()
        e = self.engine
        for obj, node in enumerate(self.nodes):
            if node is not None and e is not None and hasattr(e, "synth_kill"):
                e.synth_kill(node, 0.1)
            self.nodes[obj] = None

    def engine_replaced(self) -> None:
        self.sound.forget()
        self.nodes = [None] * OBJECTS
        self.bow = [0.0] * OBJECTS

    @property
    def sounding(self) -> int:
        return sum(1 for v in self.energy if v > MIN_ENERGY)

    def update(self, now: float) -> None:
        if self._last is None:
            self._last = now
            return
        dt = min(0.1, max(0.0, now - self._last))
        self._last = now
        self._run_loop(dt)
        self._run_rain(dt)
        self._run_queue(now)
        self._memory_update(now)
        self._input_strike(now)
        self._screen_bow(now)
        if self.sound.old:
            self.sound.free_old(now)
        self.pulses = [p for p in self.pulses if now - p[2] < PULSE_S]
        for obj in range(OBJECTS):
            if self.energy[obj] > 0.0:
                if self.frozen or self.bow[obj] > 0.0:
                    self.energy[obj] = max(self.energy[obj], 0.35 + 0.65 * self.bow[obj]
                                           if self.bow[obj] > 0.0 else self.energy[obj])
                    continue
                self.energy[obj] *= math.exp(-dt / self._tau[obj])
                if self.energy[obj] < 0.005:
                    self.energy[obj] = 0.0
                    self.nodes[obj] = None

    # Musical memory (0.12.60a1, Stage E3) ---------------------------------------------

    def memory_notes(self) -> list:
        """What the scrapbook writes down: the distinct objects struck in the last 40 s, up to 8,
        [(object, velocity, place)]. Read only."""
        now, seen, out = self.clock(), set(), []
        for t, obj, velocity, place in reversed(self._memory_log):
            if now - t > 40.0 or obj in seen:
                continue
            seen.add(obj)
            out.append((obj, round(velocity, 2), round(place, 2)))
            if len(out) >= 8:
                break
        return out

    def memory_playable(self) -> str:
        return ""

    @property
    def memory_active(self) -> bool:
        return bool(self._memory_pending) or self.clock() < self._memory_until

    def memory_echo(self, notes, slow: float, strength: float) -> int:
        """Play a changed memory: up to three soft strikes, seconds apart (an object may be a different
        material from the remembered one, since the rows are registers)."""
        at, n = self.clock(), 0
        for obj, velocity, place in notes[:3]:
            soft = min(0.5, (0.12 + 0.3 * float(velocity)) * (0.5 + max(0.0, min(1.0, strength))))
            self._memory_pending.append([at, int(obj), soft, float(place)])
            at += random.uniform(2.0, 5.0) / slow
            n += 1
        if n:
            self._memory_until = max(self._memory_until, at + 1.0)
        return n

    def memory_stop(self, seconds: float = 0.0) -> None:
        self._memory_pending.clear()
        self._memory_until = 0.0

    def _memory_update(self, now: float) -> None:
        while self._memory_pending and self._memory_pending[0][0] <= now:
            _, obj, velocity, place = self._memory_pending.pop(0)
            self.strike(obj, place, velocity, replay=True, memory=True)

    # Rhythm mode (RS-D) ---------------------------------------------------------------

    @property
    def rhythm(self) -> bool:
        return bool(int(self.params.value("resonance.rhythm")))

    def kit_index(self) -> int:
        return max(0, min(len(KITS) - 1, int(self.params.value("resonance.kit"))))

    def kit_names(self) -> tuple:
        return KITS[self.kit_index()][1]

    def kit(self, obj: int) -> tuple:
        return KITS[self.kit_index()][2][obj // BLOCKS]

    def voice_muted(self, obj: int) -> bool:
        """RS-K1: this object's kit row is muted (Rhythm mode only)."""
        return self.rhythm and bool(int(self.params.value(f"resonance.voice_mute_{obj // BLOCKS + 1}")))

    def step_kit(self, direction: int) -> None:
        n = (self.kit_index() + direction) % len(KITS)
        self.host.set_from_screen("resonance.kit", n)
        self.log(f"Kit: {KITS[n][0]} ({', '.join(KITS[n][1])}, top to bottom).")

    def toggle_voice_mute(self, n: int) -> None:
        pid = f"resonance.voice_mute_{n}"
        on = 1 - int(self.params.value(pid))
        self.host.set_from_screen(pid, on)
        self.log(f"Kit row {n} ({self.kit_names()[n - 1]}) {'muted' if on else 'sounds again'}.")

    def material_of(self, obj: int) -> int:
        """What the object is made of now: its own material, or its kit material in Rhythm mode."""
        return self.kit(obj)[0] if self.rhythm else self.materials[obj]

    def _run_loop(self, dt: float) -> None:
        if not self.loop.running:
            self._pending.clear()
            return
        if not self.rhythm:
            self.loop.stop()
            return
        beats = dt * self.params.value("resonance.tempo") / 60.0
        self._beat += beats
        self._update_evolve(beats)
        self._follow(beats)
        for hit in self.loop.advance(beats):
            self._develop(hit)
        if self.loop.bars in LOOP_BARS and LOOP_BARS[int(self.params.value("resonance.loop_bars"))] != self.loop.bars \
                and not self.loop.recording:             # RS-K2: a pattern of another length took over
            self.host.set_from_screen("resonance.loop_bars", LOOP_BARS.index(self.loop.bars))
        due = [p for p in self._pending if p[0] <= self._beat]
        if due:
            self._pending = [p for p in self._pending if p[0] > self._beat]
            for _, obj, velocity, place in due:
                self._play_loop_hit(obj, velocity, place)

    def _run_rain(self, dt: float) -> None:
        """RS-F follow-up (Roy): Rain, a sparse random scatter of tiny hits under everything in
        Rhythm mode. Rain is how loud the drops are (0 is off); Rain density is how often they
        fall (about one every three seconds up to eight a second at 100 bpm; Rain follows Tempo)."""
        rain = self.params.value("resonance.rain")
        if not self.rhythm or rain <= 0.0:
            self._rain_due = 0.0
            self._rain_log_t = 0.0
            return
        # 0.10.31a1 (Roy): Rain follows Tempo. Drops fall on the sixteenth-note grid of the beat
        # clock; each sixteenth has a chance, so a faster Tempo means more drops a second and they
        # sit in time. At 100 bpm the average rate is what it was (about 0.3 to 8 a second).
        per_second = 0.3 + self.params.value("resonance.density") ** 2 * 7.7
        p = min(1.0, per_second / (100.0 / 60.0 * 4.0))               # chance per sixteenth at 100 bpm
        tempo = self.params.value("resonance.tempo")
        self._rain_due += dt * tempo / 60.0 * 4.0                      # sixteenths passed
        self._rain_log_t += dt
        if self._rain_log_t >= 10.0:                                  # a line every 10 s while Rain falls
            from biome import __version__
            self.log(f"Rain (build {__version__}): level {rain:.2f}, density {self.params.value('resonance.density'):.2f}, "
                     f"tempo {tempo:.0f} bpm, chance {p:.2f} per sixteenth, {self._rain_drops} drops in the last 10 s.")
            self._rain_log_t, self._rain_drops = 0.0, 0
        for _ in range(min(3, int(self._rain_due))):
            self._rain_due -= 1.0
            if self._rng.random() >= p:
                continue
            self._rain_drops += 1
            obj = self._rng.randrange(OBJECTS)
            velocity = 0.06 + rain * self._rng.uniform(0.1, 0.4)
            self.strike(obj, self._rng.random(), velocity, replay=True, record=False)
        self._rain_due = min(self._rain_due, 3.0)

    def _play_loop_hit(self, obj: int, velocity: float, place: float) -> None:
        x, y = (obj % BLOCKS) * 2 + (1 if place >= 0.5 else 0), \
            (obj // BLOCKS) * 2 + (0 if place >= 0.5 else 1)
        level = self.params.value("resonance.loop_level")
        if self.strike(obj, place, max(0.05, min(1.0, velocity * level)), pad=(x, y), replay=True):
            self.loop_flash = self.clock()

    def _later(self, beats: float, obj: int, velocity: float, place: float) -> None:
        if len(self._pending) < DEV_MAX_PENDING and velocity > 0.04:
            self._pending.append((self._beat + beats, obj, min(1.0, velocity), place))

    def evolve_position(self) -> float:
        """Where Evolve is in its cycle, 0 to 1 (the cycle is 4, 8 or 16 bars of the beat clock)."""
        bars = CYCLE_BARS[int(self.params.value("resonance.evolve_bars"))]
        return (self._beat / (bars * BEATS_PER_BAR)) % 1.0

    def _update_evolve(self, beats: float) -> None:
        """RS-K3: the extra Development Evolve adds now, as (busy, sparse), glided and drifting a
        little. Both are 0 when Evolve is off, so the loop plays as Development alone says."""
        amount = self.params.value("resonance.evolve")
        busy, sparse = 0.0, 0.0
        if amount > 0:
            b, sp = arc(int(self.params.value("resonance.evolve_shape")), self.evolve_position())
            lean = 1 + WANDER_DEPTH * self._wander.step(beats)         # +-10%, slow
            busy, sparse = min(1.0, amount * b * lean), min(1.0, amount * sp * lean)
        self._evolve = self._smooth.step(busy, sparse, beats)

    def _follow(self, beats: float) -> None:
        """RS-K3 Follow: every 2, 4 or 8 bars, at the bar line, roll on to the next pattern that
        holds a loop (never an empty one). Nothing happens with fewer than two filled patterns."""
        every = FOLLOW_BARS[int(self.params.value("resonance.follow"))]
        if not every:
            self._follow_beat = 0.0
            return
        self._follow_beat += beats
        if self._follow_beat < every * BEATS_PER_BAR or self.loop.recording or self.loop.pending is not None:
            return
        self._follow_beat = 0.0
        filled = self.loop.filled()
        for step in range(1, PATTERNS):
            n = (self.loop.active + step) % PATTERNS
            if filled[n]:
                self.loop.request(n)
                self.log(f"Follow: on to pattern {PATTERN_NAMES[n]} at the bar line.")
                return

    def step_evolve_shape(self) -> None:
        i = (int(self.params.value("resonance.evolve_shape")) + 1) % len(SHAPES)
        self.host.set_from_screen("resonance.evolve_shape", i)
        self.log(f"Evolve shape: {SHAPES[i]}" + (" (the loop develops by itself over " if self.params.value("resonance.evolve") > 0
                 else " (raise Evolve to hear it; it would run over ")
                 + f"{CYCLE_BARS[int(self.params.value('resonance.evolve_bars'))]} bars).")

    def _develop(self, hit) -> None:
        """RS-E: what a loop hit does this pass. The loop itself is never changed, so
        Development back at 0 gives exactly what was played. Each effect is its own
        amount times Development."""
        v = self.params.value
        dev = v("resonance.development")
        busy, sparse = self._evolve                                        # RS-K3: Evolve's extra
        rng = self._rng
        if dev <= 0.0 and busy <= 0.0 and sparse <= 0.0:
            self._play_loop_hit(hit.obj, hit.velocity, hit.place)
            return
        if self._beat < self._gap_until:                                   # glitch: a gap
            return
        if rng.random() < min(1.0, dev + sparse) * v("resonance.dropout") * 0.8:   # dropout
            return
        glitch = min(1.0, dev + busy) * v("resonance.glitch")
        if rng.random() < glitch * 0.25:                                   # glitch: gap or stutter
            if rng.random() < 0.4:
                self._gap_until = self._beat + rng.choice((0.5, 1.0))
                return
            for i in range(1, 4):
                self._later(i * DEV_GAP * 1.5, hit.obj, hit.velocity * (1 - 0.18 * i), hit.place)
        delay = 0.0                                                        # displacement
        disp = dev * v("resonance.displacement")
        if disp > 0:
            delay = max(0.0, math.sin(self.loop.passes * 0.9 + hit.obj * 1.7)) * disp * 0.3 \
                + rng.random() * disp * 0.05
        if delay > 0.01:
            self._later(delay, hit.obj, hit.velocity, hit.place)
        else:
            self._play_loop_hit(hit.obj, hit.velocity, hit.place)
        if rng.random() < min(1.0, dev + busy) * v("resonance.ratchet") * 0.5:   # ratchet
            for i in range(1, rng.choice((2, 3, 4)) + 1):
                self._later(delay + i * DEV_GAP * 2, hit.obj, hit.velocity * (1 - 0.15 * i), hit.place)
        if rng.random() < dev * v("resonance.crawl") * 0.6:                # crawl: a run across the grid
            obj, vel = hit.obj, hit.velocity * 0.6
            for i in range(1, rng.choice((2, 3, 4)) + 1):
                x, y = obj % BLOCKS, obj // BLOCKS
                dx, dy = rng.choice(((1, 0), (-1, 0), (0, 1), (0, -1)))
                if 0 <= x + dx < BLOCKS and 0 <= y + dy < BLOCKS:
                    obj = (y + dy) * BLOCKS + x + dx
                vel *= 0.85
                self._later(delay + i * DEV_GAP, obj, vel, rng.random())

    def reset_development(self) -> None:
        self.host.set_from_screen("resonance.development", 0.0)
        self._pending.clear()
        self._gap_until = 0.0
        self.log("Development back to 0: the loop is as you played it.")

    def set_rhythm(self, on: bool) -> None:
        self.host.set_from_screen("resonance.rhythm", 1 if on else 0)

    def toggle_record(self) -> None:
        if not self.rhythm:
            self.log("Switch Rhythm mode on first: Rhythm, then Record, then play pads.")
            return
        if self.loop.recording:
            self.loop.stop_recording()
            self.log(f"Loop recorded: {len(self.loop)} hits, looping on {self.params.value('resonance.tempo'):.0f} bpm."
                     if len(self.loop) else "Nothing recorded.")
        else:
            self.loop.start_recording(LOOP_BARS[int(self.params.value("resonance.loop_bars"))])
            self.log(f"Recording: play pads now ({self.loop.bars} bar{'s' if self.loop.bars > 1 else ''} "
                     "round). Record again to stop; what you play keeps looping.")

    def intercept_shared(self, action: str) -> bool:
        """0.8.0a8 (Roy pressed the buttons labelled Record on the Launchpad and Launch
        Control, and got the master recording): in Rhythm mode those two Record buttons
        record the loop. The master recording stays on the screen's REC button and the
        phone page's Rec. On the Samples page Record still records a sound.
        0.8.0a9: Shift + Record turns Rhythm mode on or off."""
        if action != "record" or self.nav_page() == "samples":
            return False
        if self.modifier:
            self.set_rhythm(not self.rhythm)
            return True
        if self.rhythm:
            self.toggle_record()
            return True
        return False

    def _shift_button(self, pressed: bool) -> None:
        """As in ORBITAL: Launch Control Shift held, the knobs take their second meaning
        (Ratchet, Dropout, Displacement, Glitch, Crawl); a quick tap alone latches it."""
        self.shift = pressed
        now = self.clock()
        if pressed:
            self._shift_down, self._shift_used = now, False
        elif self._shift_down is not None:
            tap = not self._shift_used and now - self._shift_down < SHIFT_TAP_S
            self._shift_down = None
            if tap and KNOB_LAYER:
                self.layer2 = not self.layer2
                self.log("Knob layer 2 (strips 1-4): top Ratchet, Dropout, Displacement, Glitch; middle "
                         "Crawl, Sample slice length, Sample slice start, Tempo; bottom Stone level, "
                         "Key, Scale, Loop level; strip 8 top Rain, middle Rain density. Tap Shift to go back." if self.layer2 else "Knob layer 1")

    @property
    def second_layer(self) -> bool:
        return self.shift or self.layer2

    def resolve(self, pid: str, touched: bool = False) -> str:
        if touched and self._shift_down is not None:
            self._shift_used = True
        if not KNOB_LAYER or not self.second_layer or not pid.startswith("resonance."):
            return pid
        second = SECOND.get(pid[len("resonance."):])
        return f"resonance.{second}" if second else pid

    def control_colour(self, pid: str, colour: tuple) -> tuple:
        """0.8.0a11 (Roy): the Launch Control knobs take the colour of the voice they shape.
        The sound knobs (strips 1-4) wear the material of the selected object (or Wood's
        colour when none is selected); in knob layer 2 each knob wears the colour of what it
        now controls: Stone for the Stone level, orange for the rhythm effects, silver for the
        sample slice, violet for Tempo, Key and Scale. Other knobs keep their mapped colours."""
        name = pid[len("resonance."):] if pid.startswith("resonance.") else ""
        if name not in SECOND:
            return colour
        if self.second_layer and name in SECOND:
            target = SECOND[name]
            if target == "level_6":
                return tuple(c // 2 for c in MATERIAL_COLOURS[5])
            if target in ("sample_length", "sample_start"):
                return (85, 88, 90)
            if target in ("tempo", "key", "scale"):
                return (90, 60, 120)
            return (100, 45, 30)                     # ratchet, dropout, displacement, glitch, crawl, loop level
        if name not in SOUND_KNOBS:                  # strip 8 top and middle keep their own colours in layer 1
            return colour
        obj = self.selected if self.selected is not None else 0
        material = self.material_of(obj) if self.selected is not None else 0
        return tuple(c // 2 for c in MATERIAL_COLOURS[material])

    def toggle_coupling(self) -> None:
        """0.8.0a9 (Roy): the Duplicate button turns Coupling off and on."""
        now = self.params.value("resonance.coupling")
        if now > 0:
            self._coupling_saved = now
            self.host.set_from_screen("resonance.coupling", 0.0)
            self.log("Coupling off: a strike moves nothing else.")
        else:
            self.host.set_from_screen("resonance.coupling", self._coupling_saved or 0.35)
            self.log("Coupling on: a strike moves its neighbours.")

    def step_quantise(self) -> None:
        i = (int(self.params.value("resonance.loop_quantise")) + 1) % len(QUANTISE_NAMES)
        self.host.set_from_screen("resonance.loop_quantise", i)
        self.log(f"Quantise: {QUANTISE_NAMES[i]}" + (" (hits keep your own timing)." if i == 0
                                                     else " (new hits snap to it)."))

    def step_length(self) -> None:
        i = (int(self.params.value("resonance.loop_bars")) + 1) % len(LOOP_BARS)
        self.host.set_from_screen("resonance.loop_bars", i)
        self.log(f"Loop length: {LOOP_BARS[i]} bar{'s' if LOOP_BARS[i] > 1 else ''}.")

    def duplicate_loop(self) -> None:
        if not self.rhythm:
            self.log("Duplicate doubles a loop: switch Rhythm mode on first (Shift + Record).")
        elif self.loop.duplicate(LOOP_BARS[-1]):
            self.host.set_from_screen("resonance.loop_bars", LOOP_BARS.index(self.loop.bars))
            self.log(f"Loop doubled: {len(self.loop)} hits over {self.loop.bars} bars.")
        else:
            self.log("Nothing to double (no loop, or already the longest).")

    def nav_page(self) -> str:
        nav = getattr(self.host, "nav", None)
        return getattr(nav, "page", "") or ""

    def quantise_name(self) -> str:
        return QUANTISE_NAMES[int(self.params.value("resonance.loop_quantise"))]

    def clear_loop(self) -> None:
        self.loop.clear()
        self.log(f"Pattern {PATTERN_NAMES[self.loop.active]} cleared." if self.loop.active or
                 any(self.loop.filled()) else "Loop cleared.")
        from biome import __version__
        self.log(f"Clear (build {__version__}): Rain is {self.params.value('resonance.rain'):.2f}, "
                 f"tempo {self.params.value('resonance.tempo'):.0f} bpm.")
        if self.params.value("resonance.rain") > 0.0:
            # Roy 2026-12-20: Rain keeps dropping notes after a clear (it needs no pattern, ignores
            # tempo, follows Key and Scale). A cleared loop is meant to be silent, so Clear sets Rain to 0.
            self.host.set_from_screen("resonance.rain", 0.0)
            self.log("Rain switched off too, so the cleared loop is silent (raise Rain to bring it back).")

    # Patterns (RS-K2) -------------------------------------------------------------------

    def choose_pattern(self, n: int) -> None:
        if not self.rhythm:
            self.log("Patterns are for Rhythm mode: switch it on first (Shift + Record).")
            return
        name = PATTERN_NAMES[n]
        if n == self.loop.active and self.loop.pending is None:
            self.log(f"Pattern {name} is playing.")
            return
        self.loop.request(n)
        if self.loop.pending is None:
            self.log(f"Pattern {name}." if n == self.loop.active else "Stayed on the playing pattern.")
        else:
            self.log(f"Pattern {name} starts at the next bar line.")
        if n == self.loop.active and self.loop.bars in LOOP_BARS:
            self.host.set_from_screen("resonance.loop_bars", LOOP_BARS.index(self.loop.bars))

    def step_pattern(self) -> None:
        self.choose_pattern(((self.loop.pending if self.loop.pending is not None else self.loop.active) + 1) % PATTERNS)

    def copy_pattern(self) -> None:
        if not self.rhythm:
            self.log("Patterns are for Rhythm mode: switch it on first (Shift + Record).")
            return
        target = self.loop.copy_to_next()
        self.log(f"Pattern {PATTERN_NAMES[self.loop.active]} copied to {PATTERN_NAMES[target]}." if target is not None
                 else "Nothing to copy: record something first.")

    def vary_pattern(self) -> None:
        if not self.rhythm:
            self.log("Patterns are for Rhythm mode: switch it on first (Shift + Record).")
            return
        target = self.loop.vary(self._rng)
        if target is None:
            self.log("Nothing to vary: record something first.")
            return
        self.loop.request(target)
        self.log(f"Variation of {PATTERN_NAMES[self.loop.active]} made in {PATTERN_NAMES[target]} (it "
                 "replaced what was there); it starts at the next bar line.")

    # Sound ----------------------------------------------------------------------

    def hz(self, obj: int) -> float:
        v = self.params.value
        tension = (v("resonance.tension") - 0.5) * 2 * TENSION_SEMITONES
        return object_hz(degree_of(obj), int(v("resonance.key")), int(v("resonance.scale"))) \
            * 2 ** (tension / 12)

    def _stop(self, obj: int, release: float) -> None:
        node, self.nodes[obj] = self.nodes[obj], None
        e = self.engine
        if node is not None and e is not None and hasattr(e, "synth_release"):
            e.synth_release(node, release)

    def strike_args(self, obj: int, place: float, velocity: float) -> dict:
        v = self.params.value
        material = self.material_of(obj)
        bx = obj % BLOCKS
        loud = 0.12 + 0.88 * velocity ** 1.6
        energy = 0.5 + v("resonance.energy")                 # Global energy: x0.5 to x1.5
        freq = self.hz(obj)
        spread = v("resonance.random")
        if spread > 0:                                       # Random variation
            freq *= 2 ** (self._rng.uniform(-1, 1) * spread * 15 / 1200)
            place = min(1.0, max(0.0, place + self._rng.uniform(-1, 1) * spread * 0.25))
            loud *= 1 + self._rng.uniform(-1, 1) * spread * 0.3
        kit = self.kit(obj) if self.rhythm else None
        if kit:                                              # RS-D: short, damped, crisp
            freq *= kit[1]
        args = {"freq": freq,
                "amp": min(0.25, STRIKE_AMP * energy * v(f"resonance.level_{material + 1}") * loud),
                "pan": ((bx / (BLOCKS - 1)) * 2 - 1) * v("resonance.space"),
                "material": material, "place": place,
                "decay": 0.25 * 16 ** v("resonance.ring"),
                "bright": v("resonance.bright"), "damping": v("resonance.damping"),
                "hard": v("resonance.excitation") * (0.6 + 0.4 * velocity),
                "stiff": v("resonance.stiffness"), "harm": v("resonance.harmonic"),
                "noise": v("resonance.noise"), "mod": v("resonance.modulation"),
                "hold": 1.0 if self.frozen else 0.0, "in_amt": self.input_amount()}
        if kit:
            args["decay"] = max(0.1, kit[2] * args["decay"])
            args["damping"] = max(args["damping"], kit[3])
            args["hard"] = max(args["hard"], kit[4] * (0.7 + 0.3 * velocity))
            args["noise"] = max(args["noise"], kit[5])
            args["amp"] = min(0.25, args["amp"] * KIT_GAIN)
            args["amp"] *= v(f"resonance.voice_{obj // BLOCKS + 1}")      # RS-K1 row level
            args["gain"] = KIT_GAIN_OUT[self.kit_index()]
            if self.kit_index() > 0:
                args["freq"] = max(KIT_MIN_HZ, args["freq"])
            soft = 1.0 - v("resonance.kit_tone")                         # RS-K1 Tone
            if soft > 0:
                args["hard"] *= 1.0 - TONE_HARD_CUT * soft
                args["noise"] *= 1.0 - TONE_NOISE_CUT * soft
                args["bright"] = min(args["bright"], 1.0 - TONE_BRIGHT_CUT * soft)
        return args

    def input_amount(self) -> float:
        v = self.params.value
        return v("resonance.input_level") if int(v("resonance.input")) else 0.0

    def _voice(self, args: dict) -> tuple:
        """The synth that strikes: with Strike with = Sample, a slice of the chosen library
        sound once it is loaded (until then, or if it cannot be, the click)."""
        exciter = int(self.params.value("resonance.exciter"))
        if exciter == 2:                            # the live input, let in for the slice length
            v = self.params.value
            return "biome_res_modal_i", dict(args, in_amt=v("resonance.input_level"),
                                             slen=v("resonance.sample_length"),
                                             dry=v("resonance.sample_level"))
        if exciter == 1:
            buf = self.sound.buffer()
            if buf is not None:
                v = self.params.value
                start = v("resonance.sample_start") + self._rng.uniform(-1, 1) * v("resonance.random") * 0.5
                return "biome_res_modal_s", dict(args, buf=buf, start=start % 1.0,
                                                 slen=v("resonance.sample_length"),
                                                 dry=v("resonance.sample_level"))
        return "biome_res_modal", args

    def strike(self, obj: int, place: float, velocity: float, pad: tuple | None = None,
               hops: int = 0, replay: bool = False, record: bool = True, memory: bool = False) -> bool:
        """Strike an object (velocity 0-1). `hops` > 0: a sympathetic strike passed on from
        a neighbour (RS-B). Returns False if it made no sound (muted, or too many a
        second)."""
        now = self.clock()
        material = self.material_of(obj)
        if hops == 0 and not replay:
            self.selected = obj
        if material in self.muted or self.voice_muted(obj):
            return False
        times = self._strikes if hops == 0 else self._coupled_times
        limit = MAX_STRIKES_PER_S if hops == 0 else MAX_COUPLED_PER_S
        while times and now - times[0] > 1.0:
            times.popleft()
        if len(times) >= limit:
            if hops == 0:
                self.strikes_dropped += 1
            return False
        times.append(now)
        args = self.strike_args(obj, place, velocity)
        if args["amp"] <= 0:
            return False
        if hops == 0:
            self.strikes_played += 1
        else:
            self.coupled_played += 1
        if pad is not None:
            self.flashes[pad] = now
        self._sounded[obj] = now
        if hops == 0 and not memory:                           # 0.12.60a1 (E3): the scrapbook listens (loop hits too)
            self._memory_log.append((now, obj, velocity, place))
        if hops == 0 and not replay and record and self.loop.recording:     # RS-D: remembered for the loop
            self.loop.record(obj, velocity, place, QUANTISE_BEATS[int(self.params.value("resonance.loop_quantise"))])
        ring = MATERIAL_RING_S[material] * args["decay"] * (1 - 0.85 * args["damping"])
        self.energy[obj] = max(self.energy[obj] * 0.5, 0.35 + 0.65 * velocity)
        self._tau[obj] = max(0.15, ring * 0.45)
        self.bow[obj] = 0.0
        if hops == 0:
            self._pass_on(obj, velocity, 1, now)
            if not replay:                                   # 0.11.5a1: tell the ecosystem (Remembering listens)
                board = getattr(self.host, "signals", None)
                if board is not None:
                    board.emit("strike", "resonance", velocity=velocity)
        e = self.engine
        if e is None or not hasattr(e, "synth_on"):
            return True
        self._stop(obj, RETRIGGER_RELEASE_S)
        voice, args = self._voice(args)
        self.nodes[obj] = e.synth_on(voice, dict(args, release=DAMP_RELEASE_S))
        return True

    # Coupling (RS-B): energy passes to neighbours, bounded ----------------------------

    def _pass_on(self, obj: int, velocity: float, hop: int, now: float) -> None:
        """Queue sympathetic strikes on the four neighbours of an object that sounded.
        The first hop is `velocity x Coupling`; each further hop is weaker again by
        Energy transfer, so it always dies out: at most MAX_HOPS hops, an object that just
        sounded ignores it (no ping-pong), at most MAX_QUEUE waiting."""
        v = self.params.value
        coupling, transfer = v("resonance.coupling"), v("resonance.transfer")
        if hop > MAX_HOPS or coupling <= 0:
            return
        child = velocity * (coupling if hop == 1 else transfer) * 0.9
        if child < MIN_COUPLED_VELOCITY:
            return
        delay = 0.3 * 0.1 ** v("resonance.movement")        # 0.3 s a hop down to 0.03 s
        bx, by = obj % BLOCKS, obj // BLOCKS
        for dx, dy in NEIGHBOURS:
            nx, ny = bx + dx, by + dy
            if 0 <= nx < BLOCKS and 0 <= ny < BLOCKS and len(self._queue) < MAX_QUEUE:
                self._queue.append((now + delay, ny * BLOCKS + nx, child, hop, obj))

    def _run_queue(self, now: float) -> None:
        if not self._queue:
            return
        due = [q for q in self._queue if q[0] <= now]
        if not due:
            return
        self._queue = [q for q in self._queue if q[0] > now]
        for _t, obj, velocity, hop, source in due:
            if now - self._sounded[obj] < COUPLED_REFRACTORY_S:
                continue
            if self.strike(obj, 0.5, velocity, hops=hop):
                self.pulses.append((source, obj, now))
                self._pass_on(obj, velocity, hop + 1, now)

    # Input strikes (RS-C follow-up): a sudden sound at the input strikes the selected object --

    def _input_strike(self, now: float) -> None:
        """With "Input strikes the selected object" on, a sudden rise in the input level (a
        clap, a word, a tap on a microphone) strikes the object last chosen (tap any pad to
        choose it), harder the louder it is. Bounded: at least INPUT_STRIKE_GAP_S apart."""
        if not int(self.params.value("resonance.input_strike")):
            self._in_floor = self._in_last = 0.0
            return
        level = max(0.0, float(self.host.input_level() or 0.0)) if hasattr(self.host, "input_level") else 0.0
        floor, last = self._in_floor, self._in_last
        self._in_last = level
        self._in_floor = floor + (level - floor) * (0.5 if level < floor else 0.05)   # slow up, quick down
        sens = self.params.value("resonance.input_sensitivity")
        minimum = 0.01 + 0.19 * (1 - sens) ** 2
        ratio = 4.0 - 2.5 * sens
        if level >= minimum and level > max(floor * ratio, last * 1.3) \
                and now - self._in_strike_at >= INPUT_STRIKE_GAP_S:
            self._in_strike_at = now
            obj = self.selected if self.selected is not None else OBJECTS - BLOCKS
            if self.strike(obj, 0.5, min(1.0, 0.25 + level * 3.0), record=False):   # not into the loop: the microphone hears the room and the other instrument
                self.input_strikes += 1

    # Bowing (RS-B): pressure keeps an object singing ----------------------------------

    def _set_bow(self, obj: int, level: float) -> None:
        level = max(0.0, min(1.0, level))
        if abs(level - self.bow[obj]) < 0.02 and not (level == 0.0 and self.bow[obj] > 0.0):
            return
        self.bow[obj] = level
        node, e = self.nodes[obj], self.engine
        if node is None or e is None or not hasattr(e, "synth_set"):
            return
        material = self.material_of(obj)
        changes = {"bow": level}
        if level > 0:
            level_amp = self.params.value(f"resonance.level_{material + 1}")
            changes["amp"] = min(0.25, STRIKE_AMP * (0.5 + self.params.value("resonance.energy"))
                                 * level_amp * (0.35 + 0.65 * level))
        e.synth_set(node, changes)

    def handle_pressure(self, event) -> None:
        """Pressing harder on a held pad bows its object (the Pro MK3 sends pressure per pad;
        a Launchpad X in channel-pressure mode one value for all held pads)."""
        value = max(0, min(127, int(event.value or 0))) / 127
        level = max(0.0, (value - BOW_DEADZONE) / (1 - BOW_DEADZONE))
        if event.control == "pads":
            objs = {o for o, _t in self._held.values()}
        else:
            held = self._held.get((getattr(event, "device", "Screen"), event.x, event.y))
            objs = {held[0]} if held else set()
        for obj in objs:
            if self.nodes[obj] is not None and obj not in self.muted_objects():
                self._set_bow(obj, level)

    def muted_objects(self) -> set:
        return {o for o in range(OBJECTS) if self.material_of(o) in self.muted or self.voice_muted(o)}

    def _screen_bow(self, now: float) -> None:
        """A pad held on the screen (no pressure there) bows after a moment."""
        for (device, _x, _y), (obj, t) in self._held.items():
            if device == "Screen" and now - t >= SCREEN_BOW_AFTER_S and self.nodes[obj] is not None \
                    and self.bow[obj] == 0.0 and obj not in self.muted_objects():
                self._set_bow(obj, SCREEN_BOW)

    def release_pad(self, device: str, x: int, y: int) -> None:
        held = self._held.pop((device, x, y), None)
        if held is not None and not any(o == held[0] for o, _t in self._held.values()):
            self._set_bow(held[0], 0.0)

    # Freeze (RS-B) ---------------------------------------------------------------------

    def set_frozen(self, on: bool) -> None:
        """Freeze: everything ringing keeps ringing (decay stretched 200 times), and so does
        every new strike, until Freeze is released; Clear then a pad silences one object."""
        self.frozen = on
        e = self.engine
        for obj in range(OBJECTS):
            node = self.nodes[obj]
            if node is not None and e is not None and hasattr(e, "synth_set"):
                e.synth_set(node, {"hold": 1.0 if on else 0.0})
        self.log("Frozen: everything keeps ringing. Freeze again to let it fade; Clear then a pad "
                 "silences one object." if on else "Unfrozen: objects fade away again.")

    def damp(self, obj: int) -> None:
        self._stop(obj, DAMP_RELEASE_S)
        self.energy[obj] = 0.0
        self.bow[obj] = 0.0
        self.selected = obj
        self.log(f"Object {obj + 1} silenced.")

    def cycle_material(self, obj: int) -> None:
        if self.rhythm:
            self.selected = obj
            self.log(f"In Rhythm mode the objects are a kit ({', '.join(n.lower() for n in self.kit_names())}). Switch "
                     "Rhythm off to change their materials.")
            return
        self.materials[obj] = (self.materials[obj] + 1) % len(MATERIALS)
        self.selected = obj
        self.log(f"Object {obj + 1} is now {MATERIALS[self.materials[obj]]}.")

    def parameter_changed(self, pid: str) -> None:
        if pid == "resonance.loop_bars" and not self.loop.recording:
            self.loop.set_bars(LOOP_BARS[int(self.params.value("resonance.loop_bars"))])
        if pid == "resonance.rhythm":
            if self.rhythm:
                self._beat, self._gap_until = 0.0, 0.0
                self._evolve, self._follow_beat = (0.0, 0.0), 0.0
                self._smooth.busy = self._smooth.sparse = 0.0
                self._pending.clear()
                c = self.params.value("resonance.coupling")
                if c > 0:                              # Roy likes to start a rhythm with it off
                    self._coupling_saved = c
                    self.host.set_from_screen("resonance.coupling", 0.0)
                self.loop.resume()
                self.log(f"Rhythm mode: the sculpture is a kit, {KITS[self.kit_index()][0]} (top to bottom: "
                         f"{', '.join(n.lower() for n in self.kit_names())}). Press Record (the Launchpad's Record button), "
                         "then play pads; Record again to stop and let it loop. The master recording "
                         "is the screen's REC button now.")
            else:
                self.loop.stop()
                if self._coupling_saved and self.params.value("resonance.coupling") == 0:
                    self.host.set_from_screen("resonance.coupling", self._coupling_saved)
                self._coupling_saved = None
                self.log("Rhythm mode off (the loop is kept; Coupling is back).")
        if pid in ("resonance.input", "resonance.input_level"):
            amount = self.input_amount()
            e = self.engine
            for node in self.nodes:
                if node is not None and e is not None and hasattr(e, "synth_set"):
                    e.synth_set(node, {"in_amt": amount})

    # Sounds from the sample library (RS-C) -----------------------------------------------

    can_blend = True      # 0.9.0a9: two copies may sound at once (a scene bleeding in)
    sample_slots = {"strike": "Strike sound"}   # the button reads "Use for Strike"

    def sample_choices(self) -> dict:
        return {"strike": self.sound.rel}

    def use_samples(self, choices: dict) -> None:
        self.sound.choose(str(choices.get("strike") or self.sound.default))

    def choose_sample(self, slot: str, rel: str) -> None:
        if slot != "strike":
            return
        self.sound.choose(rel)
        if int(self.params.value("resonance.exciter")):
            self.log(f"Objects are struck with {rel}")
        else:
            self.log(f"Objects will be struck with {rel} once Strike with is Sample.")

    def sample_slot_in_use(self, slot: str) -> bool:
        return slot == "strike" and int(self.params.value("resonance.exciter")) == 1

    # Pads -----------------------------------------------------------------------

    def handle_pad(self, event) -> None:
        if event.x is None or event.y is None:
            return
        x, y = int(event.x), int(event.y)
        if not (0 <= x < SIZE and 0 <= y < SIZE):
            return
        device = getattr(event, "device", "Screen")
        if event.kind == "release":
            self.release_pad(device, x, y)
            return
        if event.kind != "press":
            return
        obj = object_of_pad(x, y)
        if self.clearing:
            self.clearing = False
            self.damp(obj)
        elif self.modifier or self.material_armed:
            self.material_armed = False
            self.cycle_material(obj)
        else:
            if self.strike(obj, place_of_pad(x, y), max(1, min(127, int(event.value or 100))) / 127,
                           pad=(x, y)):
                self._held[(device, x, y)] = (obj, self.clock())

    def handle_button(self, action: str, pressed: bool) -> None:
        if action != "shift" and pressed and self._shift_down is not None:
            self._shift_used = True
        if action == "shift":
            self._shift_button(pressed)
        elif action == "modifier":
            self.modifier = pressed
        elif action == "develop_reset" and pressed:
            self.reset_development()
        elif action == "silence_all" and pressed:
            for obj in range(OBJECTS):
                if self.energy[obj] > 0 or self.nodes[obj] is not None:
                    self._stop(obj, DAMP_RELEASE_S)
                    self.energy[obj] = 0.0
                    self.bow[obj] = 0.0
            if self.params.value("resonance.rain") > 0.0:       # 0.10.34a1: Rain is stopped by All off too
                self.host.set_from_screen("resonance.rain", 0.0)
                self.log("Rain switched off too (raise Rain to bring it back).")
            bed = getattr(self.host, "bed", None)           # Roy 12-12: it silences the background too
            if bed is not None and bed is not self:
                bed.release_all()
                self.log(f"Everything silenced, including {type(bed).name} playing in the background.")
            else:
                self.log("Everything silenced.")
        elif action.startswith("under_") and pressed:       # the row under the Launchpad grid
            n = int(action.rsplit("_", 1)[1])
            if self.rhythm and self.modifier:                # Shift + the row: patterns and kits
                if n <= PATTERNS:                            # RS-K2: pads 1-4 = patterns A-D
                    self.choose_pattern(n - 1)
                elif n in (5, 6):                            # RS-K1: pads 5 / 6 step the kit
                    self.step_kit(-1 if n == 5 else 1)
                elif n == 7:
                    self.vary_pattern()
                else:
                    self.copy_pattern()
            elif self.rhythm:
                level = DEVELOPMENT_STEPS[n - 1]
                self.host.set_from_screen("resonance.development", level)
                self.log(f"Development {level:.0%}." + (" The loop plays as recorded." if level == 0 else ""))
            elif 1 <= n <= len(MATERIALS):
                self.handle_button(f"mute_{n}", True)
        elif action == "clear" and pressed:
            if not (self.rhythm and not self.modifier):
                self.log(f"Clear pressed (rhythm mode {'on' if self.rhythm else 'off'}, Shift {'held' if self.modifier else 'not held'}): "
                         + ("it chooses a sound to silence, press the object." if not self.clearing else "silence-one mode is off again.")
                         + " Clear loop is Clear alone in Rhythm mode.")
            if self.rhythm and not self.modifier:     # 0.8.0a9: Clear clears the loop in Rhythm mode
                self.clear_loop()
            else:                                     # (Shift + Clear: silence one object)
                self.clearing = not self.clearing
        elif action == "freeze" and pressed:
            self.set_frozen(not self.frozen)
        elif action == "input" and pressed:
            on = 1 - int(self.params.value("resonance.input"))
            self.host.set_from_screen("resonance.input", on)
            self.log("Live input on: ringing and frozen objects sing along with the input. Use "
                     "headphones, or keep the input away from the speakers (feedback)." if on
                     else "Live input off.")
        elif action == "rhythm" and pressed:
            self.set_rhythm(not self.rhythm)
        elif action == "loop_record" and pressed:
            if self.modifier:
                self.clear_loop()
            else:
                self.toggle_record()
        elif action == "loop_clear" and pressed:
            self.clear_loop()
        elif action == "loop_quantise" and pressed:
            if self.modifier:                   # Shift + Quantise: bring the loop back
                self.reset_development()
            else:
                self.step_quantise()
        elif action == "loop_length" and pressed:
            if self.rhythm and self.modifier:      # RS-K3: Shift + Fixed Length steps the Evolve shape
                self.step_evolve_shape()
            else:
                self.step_length()
        elif action == "loop_duplicate" and pressed:
            self.duplicate_loop()
        elif action == "coupling" and pressed:
            if self.rhythm and self.modifier:       # RS-K1: Shift + Duplicate steps the kit
                self.step_kit(1)
            else:
                self.toggle_coupling()
        elif action.startswith("pattern_") and pressed:         # RS-K2: Launch Control upper buttons 5-8
            self.choose_pattern(int(action.rsplit("_", 1)[1]) - 1)
        elif action.startswith("voice_mute_") and pressed:
            if self.rhythm:                         # RS-K1: Launch Control upper buttons 1-4
                self.toggle_voice_mute(int(action.rsplit("_", 1)[1]))
            else:
                self.log("The kit row mutes work in Rhythm mode.")
        elif action in ("tempo_down", "tempo_up") and pressed:
            p = self.params["resonance.tempo"]
            step = (TEMPO_STEP_SHIFT if self.modifier else TEMPO_STEP) * (1 if action == "tempo_up" else -1)
            value = max(p.minimum, min(p.maximum, p.value + step))
            self.host.set_from_screen("resonance.tempo", value)
            self.log(f"Tempo {value:.0f} bpm.")
        elif action == "input_strike" and pressed:
            on = 1 - int(self.params.value("resonance.input_strike"))
            self.host.set_from_screen("resonance.input_strike", on)
            self.log("Input strikes the selected object: a clap or sudden sound strikes it (tap a pad "
                     "to choose which). Use headphones, or keep the input away from the speakers."
                     if on else "Input strikes off.")
        elif action == "exciter" and pressed:
            mode = (int(self.params.value("resonance.exciter")) + 1) % len(EXCITER_NAMES)
            self.host.set_from_screen("resonance.exciter", mode)
            self.log((f"Objects are struck with a slice of {self.sound.rel}. To change it: Samples "
                      "page, tap a sound, then Use for Strike.", "Each strike lets a slice of the live input "
                      "through, as long as Sample slice length: a texture shaped by your hits (Input level "
                      "sets how much). Use headphones, or keep the input away from the speakers.")[mode - 1]
                     if mode else "Objects are struck with a click.")
        elif action.startswith("mute_") and pressed:
            m = int(action.rsplit("_", 1)[1]) - 1
            if 0 <= m < len(MATERIALS):
                if m in self.muted:
                    self.muted.discard(m)
                    self.log(f"{MATERIALS[m]} sounds again.")
                else:
                    self.muted.add(m)
                    self.log(f"{MATERIALS[m]} muted.")

    def button_colour(self, action: str, colour: tuple) -> tuple:
        dim = tuple(c // 4 for c in colour)
        if action == "modifier":
            return colour if self.modifier else dim
        if action == "shift":
            return colour if self.second_layer else dim
        if action.startswith("pattern_"):
            return self._pattern_colour(int(action.rsplit("_", 1)[1]) - 1, colour)
        if action.startswith("under_"):
            n = int(action.rsplit("_", 1)[1])
            if self.rhythm and self.modifier:                # Shift held: the row shows patterns and kit
                if n <= PATTERNS:
                    return self._pattern_colour(n - 1, colour)
                return colour if n in (5, 6, 7, 8) else dim
            if self.rhythm:
                level = DEVELOPMENT_STEPS[n - 1]
                return colour if abs(self.params.value("resonance.development") - level) < 0.08 \
                    else tuple(c // 5 for c in colour)
            if 1 <= n <= len(MATERIALS):
                return dim if (n - 1) in self.muted else tuple(c // 2 for c in MATERIAL_COLOURS[n - 1])
            return tuple(c // 8 for c in colour)
        if action == "clear":
            return colour if self.clearing else dim
        if action == "freeze":
            return colour if self.frozen else dim
        if action == "input":
            return colour if int(self.params.value("resonance.input")) else dim
        if action == "rhythm":
            return colour if self.rhythm else dim
        if action == "coupling":
            return colour if self.params.value("resonance.coupling") > 0 else dim
        if action in ("loop_quantise", "loop_length", "loop_duplicate"):
            return colour if self.rhythm else dim
        if action == "loop_record":
            blink = (self.clock() * 3) % 1 < 0.5
            return colour if self.loop.recording and blink else (dim if not len(self.loop) else tuple(c // 2 for c in colour))
        if action == "input_strike":
            return colour if int(self.params.value("resonance.input_strike")) else dim
        if action == "exciter":
            return colour if int(self.params.value("resonance.exciter")) else dim
        if action.startswith("voice_mute_"):
            n = int(action.rsplit("_", 1)[1])
            if not self.rhythm:
                return tuple(c // 8 for c in colour)
            return dim if int(self.params.value(f"resonance.voice_mute_{n}")) else colour
        if action.startswith("mute_"):
            m = int(action.rsplit("_", 1)[1]) - 1
            if 0 <= m < len(MATERIALS):
                return dim if m in self.muted else tuple(c // 2 for c in MATERIAL_COLOURS[m])
        return colour

    def _pattern_colour(self, n: int, colour: tuple) -> tuple:
        """Pattern button n: bright = playing, blinking = waiting for the bar line, half = holds a loop."""
        if not self.rhythm:
            return tuple(c // 8 for c in colour)
        loop = self.loop
        if n == loop.pending:
            return colour if (self.clock() * 4) % 1 < 0.5 else tuple(c // 4 for c in colour)
        if n == loop.active:
            return colour
        return tuple(c // 3 for c in colour) if loop.filled()[n] else tuple(c // 10 for c in colour)

    def handle_touch(self, name: str, value) -> None:
        """From the screen picture: ("pad", (x, y, pressed)) like a pad at medium velocity;
        the side buttons "material" and "damp" arm the next tap."""
        if name == "pad":
            x, y, pressed = value
            self.handle_pad(SimpleNamespace(kind="press" if pressed else "release", x=int(x),
                                            y=int(y), value=100, device="Screen"))
        elif name == "material":
            self.material_armed = not self.material_armed
            self.clearing = False
        elif name == "damp":
            self.clearing = not self.clearing
            self.material_armed = False
        elif name == "freeze":
            self.set_frozen(not self.frozen)
        elif name == "rhythm":
            self.set_rhythm(not self.rhythm)
        elif name == "loop_record":
            self.toggle_record()
        elif name == "loop_clear":
            self.clear_loop()
        elif name == "silence_all":
            self.handle_button("silence_all", True)
        elif name == "develop_reset":
            self.reset_development()
        elif name == "loop_quantise":
            self.step_quantise()
        elif name == "loop_length":
            self.step_length()
        elif name == "loop_duplicate":
            self.duplicate_loop()
        elif name == "pattern_next":
            self.step_pattern()
        elif name == "pattern_variation":
            self.vary_pattern()
        elif name == "pattern_copy":
            self.copy_pattern()

    def device_disconnected(self, device: str) -> None:
        self.modifier = self.shift = self.layer2 = False
        self._shift_down = None
        for key in [k for k in self._held if k[0] == device]:
            self.release_pad(*key)

    # State (scenes) -----------------------------------------------------------------

    def save_state(self) -> dict:
        return {"materials": list(self.materials), "loop": self.loop.save()}

    def restore_state(self, state: dict) -> None:
        mats = state.get("materials") if isinstance(state, dict) else None
        if isinstance(state, dict) and "loop" in state:
            self.loop.restore(state["loop"], OBJECTS)
            if self.rhythm and len(self.loop):
                self.loop.resume()
        if isinstance(mats, list) and len(mats) == OBJECTS:
            self.materials = [m if isinstance(m, int) and 0 <= m < len(MATERIALS) else 0
                              for m in mats]

    # Lights and picture -------------------------------------------------------------

    def led_state(self, device: str, driver) -> dict:
        now = self.clock()
        cells = {}
        blink = (now * 3) % 1 < 0.5
        for y in range(SIZE):
            for x in range(SIZE):
                obj = object_of_pad(x, y)
                colour = MATERIAL_COLOURS[self.material_of(obj)]
                k = 0.14 + 0.1 * place_of_pad(x, y) + 0.7 * min(1.0, self.energy[obj])
                if self.material_of(obj) in self.muted:
                    k *= 0.3
                if obj == self.selected and blink and self.energy[obj] < MIN_ENERGY:
                    k += 0.15
                cells[(x, y)] = tuple(int(c * min(1.0, k)) // 2 for c in colour)
        for pad, t in list(self.flashes.items()):
            if now - t >= FLASH_S:
                del self.flashes[pad]
            elif now >= t:
                k = 1 - (now - t) / FLASH_S
                cells[pad] = tuple(int(a + (127 - a) * k) for a in cells[pad])
        return {driver.led_index("pad", x, y): rgb for (x, y), rgb in cells.items()}

    def pattern_line(self) -> str:
        """e.g. "Patterns: [A] B . D, next B": [ ] is playing, . is empty."""
        loop = self.loop
        filled = loop.filled()
        cells = [f"[{PATTERN_NAMES[i]}]" if i == loop.active else (PATTERN_NAMES[i] if filled[i] else ".")
                 for i in range(PATTERNS)]
        return "Patterns: " + " ".join(cells) + (f", next {PATTERN_NAMES[loop.pending]}" if loop.pending is not None else "")

    def _info(self) -> tuple:
        lines = [f"{self.sounding} of {OBJECTS} objects ringing"]
        exciter = int(self.params.value("resonance.exciter"))
        lines.append("Struck with: " + ("the live input (a slice per strike)" if exciter == 2 else
                                        f"sample {self.sound.rel.rsplit('/', 1)[-1].rsplit('.', 1)[0]} "
                                        "(change: Samples page)" if exciter == 1
                                        else "click (Sample or Input: Strike with button)"))
        if self.rhythm:
            loop = self.loop
            state = ("RECORDING" if loop.recording else "looping" if loop.running else
                     "loop ready" if len(loop) else "no loop yet")
            lines.append(f"Rhythm: {state}, {len(loop)} hits, {self.params.value('resonance.tempo'):.0f} bpm")
            lines.append(f"Length {loop.bars} bar{'s' if loop.bars > 1 else ''}, Quantise {self.quantise_name()}")
            lines.append(self.pattern_line())
            if self.params.value("resonance.rain") > 0:
                lines.append(f"Rain {self.params.value('resonance.rain'):.0%}, density "
                             f"{self.params.value('resonance.density'):.0%}")
            dev = self.params.value("resonance.development")
            lines.append(f"Development {dev:.0%}" + ("" if dev > 0 else " (the loop plays as recorded)"))
            if self.params.value("resonance.evolve") > 0:
                lines.append(f"Evolve {SHAPES[int(self.params.value('resonance.evolve_shape'))]} "
                             f"{self.params.value('resonance.evolve'):.0%}, {CYCLE_BARS[int(self.params.value('resonance.evolve_bars'))]} bars, "
                             f"now at {self.evolve_position():.0%} of the way (busy {self._evolve[0]:.0%}, thin {self._evolve[1]:.0%})")
            follow = int(self.params.value("resonance.follow"))
            if follow:
                lines.append(f"Follow: on to the next pattern every {FOLLOW_BARS[follow]} bars")
        if self.second_layer and KNOB_LAYER:
            lines.append("KNOB LAYER 2 (strips 1-4): Ratchet, Dropout, Displacement, Glitch / Crawl, "
                         "Slice length, Slice start, Tempo / Stone level, Key, Scale, Loop level; strip 8: Rain, Rain density")
        if self.frozen:
            lines.append("Frozen")
        if self.clearing:
            lines.append("Silence: tap an object to stop its ring")
        if self.material_armed or self.modifier:
            lines.append("Material: tap an object to change it")
        if self.muted:
            lines.append("Muted: " + ", ".join(MATERIALS[m] for m in sorted(self.muted)))
        if self.selected is not None:
            o = self.selected
            kit = f" ({self.kit_names()[o // BLOCKS]})" if self.rhythm else ""
            lines += ["", f"Object {o + 1}: {MATERIALS[self.material_of(o)]}{kit}",
                      f"Pitch {self.hz(o):.0f} Hz"]
        return tuple(lines)

    def visual_state(self) -> dict:
        now = self.clock()
        return {
            "sculpt": BLOCKS,
            "nodes": tuple((o, o % BLOCKS, o // BLOCKS, self.material_of(o),
                            round(self.energy[o], 3), o == self.selected) for o in range(OBJECTS)),
            "colours": MATERIAL_COLOURS,
            "muted": tuple(sorted(self.muted)),
            "damp": self.clearing,
            "frozen": self.frozen,
            "rhythm": (bool(self.rhythm), self.loop.recording, self.loop.running,
                       round(self.loop.progress(), 3), len(self.loop), self.loop.bars, self.quantise_name(),
                       round(self.params.value("resonance.development"), 2),
                       PATTERN_NAMES[self.loop.active],
                       PATTERN_NAMES[self.loop.pending] if self.loop.pending is not None else ""),
            "pulses": tuple((a, b, round(min(1.0, (now - t) / PULSE_S), 3)) for a, b, t in self.pulses),
            "material": self.material_armed or self.modifier,
            "info": self._info(),
            "flashes": tuple((x, y, round(now - t, 2)) for (x, y), t in self.flashes.items()
                             if 0 <= now - t < FLASH_S * 3),
        }
