"""ORBITAL (Stage 4, DESIGN_SPEC §7.3, plan agreed by Roy 2026-12-05 as R10).

A small solar system you play. The 8x8 pads are the space and a sun sits in the middle
(the four centre pads). Up to eight objects orbit it; each hums while it moves: the hum
pans with its left-right position, gets louder and brighter as it speeds up and darker
as it drifts away from the sun.

OR-A: the physics, the sun, placing, selecting and removing objects, the pad lights
with trails, and one hum per object.
OR-B: each object also plays a struck note, in its family's voice (Bell, Pluck, Glass,
Low), when something happens: at its closest pass to the sun, softly each time it
completes an orbit, and louder when two objects collide (they bounce apart). Pitches
come from Scale and Key; a note's pitch rises the closer to the sun it plays. Global
activity limits the notes per second (and each object waits 120 ms between notes, at
most 16 notes ring at once); Quantise snaps notes to sixteenths of the Tempo. The pad
flashes white where a note plays.
OR-C (forces): Shift + an empty pad places an attractor (white) that pulls objects
towards it; Shift + it again turns it into a repulsor (red) and back. Pressing harder
on an object you hold pushes it along its path. The row under the grid holds the eight
object slots; Fixed Length locks the selected object into a perfect circle, so it
repeats like a loop; Play freezes the space (the hums hold); Duplicate copies the
selected object to the next empty pad you press.
OR-D (shaping): the full Launch Control layout. Tap Shift to latch knob layer 2:
strips 1-4 become Eccentricity (round or stretched orbits for new objects), Drift (a
slow wander) and Envelope (short or long notes). Strip 5 Gravity, Attraction,
Friction; strip 6 Delay time, feedback and Spatial movement (how far objects move
across the stereo field); strip 7 Reverb size, Diffusion (notes smear into soft
clusters) and Pitch range (how far notes rise near the sun). Upper buttons 1-4 mute a
family (Shift + upper: its Sound, Synth or Sample); lower buttons 1-4 lock or free a
family's orbits; Play freezes. A family set to Sample plays its sound from the sample
library (Samples page) as its notes; the hums stay synths.
OR-E (picture and touch): on the screen, tap places and selects like a pad; drag from
an object (or from where you place one) and let go to throw it that way. Side buttons:
Attractor (the next tap places or turns one, like Shift), Clear, Freeze, Lock and
Duplicate. A faint ring stays where each object last passed closest to the sun.

Pads (single presses, Roy's preference):
- an empty pad: a new object there, already orbiting the sun (harder = faster, wider);
- an object's pad: selects it (it blinks);
- Clear (Pro MK3 left column), then a pad: removes the object there;
- Shift (Pro MK3 top left) + an empty pad: an attractor; + an attractor: a repulsor
  (and back); Clear, then a force's pad, removes it;
- an object's pad, then press harder: pushes it on (pressure, not a hold gesture);
- the row under the grid: press a slot to select its object, or an empty slot to choose
  where the next object goes;
- Duplicate, Fixed Length (Orbit lock) and Play (Freeze) in the left column;
- Quantise (Pro MK3 left column) turns Quantise on and off; the Launch Control's track
  left/right buttons step the Tempo (1 bpm, or 10 with Shift held).

The four families (objects 1-2, 3-4, 5-6, 7-8) have their colours, knobs and faders:
strips 1-4 top Mass (register), middle Energy (how fast they move), bottom Brightness;
faders 1-4 their levels. Strip 5 Gravity, Attraction and Friction (fader 5: collision note level),
6 delay, 7 reverb, 8 Simulation speed, Global activity and Release.

The simulation runs on the control thread (AD-3), in grid units (a pad is 1), with a
fixed small step. Only control messages go to the audio server.
"""

from __future__ import annotations

import collections
import math
import random
from dataclasses import dataclass, field
from types import SimpleNamespace

from ..core.parameters import Parameter
from .base import Instrument
from .mycelium_grains import GrainSound
from .mycelium_sound import KEY_NAMES, SCALE_NAMES, SCALES

SIZE = 8                       # the space is 8 x 8 pads
SUN = (4.0, 4.0)               # between the four centre pads
SUN_PADS = {(3, 3), (4, 3), (3, 4), (4, 4)}
SUN_RADIUS = 0.6               # objects bounce off the sun inside this distance
GM = 5.0                       # gravity x the sun's mass: an orbit 2 pads out takes ~8 s
SOFTEN = 0.3                   # keeps the pull finite close to the sun
EDGE = (0.15, SIZE - 0.15)     # soft walls: objects bounce back off the edges
BOUNCE = 0.85                  # speed kept after bouncing off an edge or the sun
STEP_S = 1 / 240               # simulation step
MAX_DT = 0.1                   # never catch up more than this after a stall
MAX_OBJECTS = 8
FAMILIES = 4
FAMILY_NAMES = ("Bell", "Pluck", "Glass", "Low")
FAMILY_COLOURS = ((150, 215, 235), (240, 170, 70), (205, 140, 240), (120, 215, 130))  # 0-255
FAMILY_TONE = (0.6, 0.3, 0.9, 0.1)             # the hum's overtone for each family
FAMILY_BASE = (60, 48, 60, 36)  # MIDI: each family's lowest note before Key (C4, C3, C4, C2)
FAMILY_START = (7, 5, 9, 5)     # scale steps up from there: where each family's notes start
FAMILY_VOICE = ("biome_orb_bell", "biome_orb_pluck", "biome_orb_glass", "biome_orb_low")
FAMILY_DECAY = (3.0, 1.6, 2.2, 1.2)            # seconds at medium mass
NOTE_AMP = (0.10, 0.12, 0.08, 0.16)            # a note's level at full fader, per family
LOWEST_HZ, HIGHEST_HZ = 40.0, 3000.0
# OR-B: events and the density limit (proposal: at most 16 notes a second, 120 ms per
# object, 16 note voices).
PASS_EPS = 0.05                # pads/s of radial speed: hysteresis for the closest pass
PASS_DEPTH = 0.3               # pads it must have fallen in by: skimming the sun is no pass
COLLIDE_SOFT = 0.3             # pads/s: gentler touches bounce without a note
COLLIDE_R = 0.45               # two objects this close (pads) collide
COLLIDE_AGAIN_S = 1.0          # the same two cannot sound a collision again sooner
OBJECT_GAP_S = 0.12
MAX_NOTE_VOICES = 16
KIND_GAIN = {"pass": 1.0, "orbit": 0.55, "collision": 1.4, "absorb": 0.7, "chain": 0.8}
# 0.6.0a6 (Roy): objects that settle at the sun are absorbed after a while, freeing their slot
ABSORB_R = 1.0                 # pads from the sun's centre: "at the sun" (the four sun pads)
# OR-C: forces
MAX_FORCES = 4                 # attractors and repulsors at once
FORCE_GM = 3.0                 # a force's pull (x Attraction), a little gentler than the sun
FORCE_SOFT = 0.5               # keeps a force's pull finite as objects pass through it
FORCE_COLOUR = (230, 230, 230) # attractor: white
REPEL_COLOUR = (235, 50, 40)   # repulsor: red
PUSH_ACCEL = 4.0               # pads/s per second at full pressure
MAX_SPEED = 6.0                # pads/s: pushing never sends an object faster than this
LOCK_R = (SUN_RADIUS + 0.2, SIZE / 2 - 0.2)
# OR-D: shaping
SECOND = {"mass": "ecc", "energy": "drift", "bright": "env"}   # knob layer 2, strips 1-4
SHIFT_TAP_S = 0.5              # a Launch Control Shift press this short, alone, latches layer 2
KNOB_LAYER = False            # 0.10.6a1: no Shift knob layer on the Launch Control (sparse layout); True brings it back
DRIFT_ACCEL = 0.8              # pads/s per second at full Drift: a slow wander
DIFFUSE_SPREAD_S = 0.12        # at full Diffusion a note's copies spread over this long
DIFFUSE_CENTS = 9.0            # and are this far out of tune, either way
# OR-I1 (0.10.10a1): slow pull between objects, Calm, softer collision touch
FAMILY_WEIGHT = (1.0, 0.5, 2.0, 4.0)   # how hard each family pulls on the others: Low heaviest, Pluck lightest
PULL_G = 0.6                   # pull of a weight-1 object at full Pull, before softening, in pads^3/s^2
PULL_SOFT = 0.8                # keeps the pull finite when two objects are close
PULL_SPEED = 4.0               # pads/s: above this the pull's extra speed is gently eased away
PULL_MAX_ACC = 1.0             # pads/s^2: the most any object is pulled by the others
PULL_SMOOTH_S = 0.6            # each object's pull is low-pass smoothed over about this long
PULL_PARAM_S = 2.0             # and so is the Pull setting itself, so turning the knob glides
CALM_S = 10.0                  # Calm lasts this long, fading in and out
CALM_RATE = 0.35               # per second: how fast speeds ease towards a quiet circle
COLLIDE_BRIGHT = 0.6           # collision notes keep this much of their brightness: a soft touch
COLLIDE_GAIN = 1.15            # was 1.4
# OR-I2 (0.10.10a2): touch behaviours and chains
TOUCH_NAMES = ("Bounce", "Stick", "Split")
SPLIT_COOLDOWN_S = 6.0         # Split makes at most one new object this often
SPLIT_SPEED = 1.2              # pads/s: the new object leaves gently
MAX_CHAIN = 4                  # links after the first note
MAX_CHAINS = 3                 # ripples travelling at once
CHAIN_MIN_S = 1.0              # a link sounds at least this long after the one before
CHAIN_COOLDOWN_S = 3.0         # the same object starts a ripple at most this often
CHAIN_SPREAD = 0.12            # each link's time wanders by up to this fraction, slowly
CHAIN_BRIGHT = 0.6             # chain notes are soft, like collisions
# OR-I3 (0.10.10a3): links (springs) between two objects
MAX_LINKS = 4
LINK_K = 0.6                   # spring strength (1/s^2): a slow, soft tug
LINK_DAMP = 0.5                # eases the two objects' speed along the link (1/s)
LINK_MAX_ACC = 1.0             # pads/s^2: the most a link ever pulls
LINK_REST = (1.0, 3.5)         # pads: the resting length is how far apart they were, kept in this range
SAMPLE_SLOTS = ("bell", "pluck", "glass", "low")
SAMPLE_DEFAULTS = ("Pulse.wav", "Pluck rain.wav", "Pluck rain.wav", "Pulse.wav")   # sounds that start at once
SAMPLE_MAX_S = 60.0            # a family's sound is loaded whole: at most a minute
SOUND_NAMES = ("Synth", "Sample")   # a locked circle stays clear of the sun and edges
THROW_PER_PAD = 1.5            # OR-E: pads/s of speed per pad dragged on the screen
PASS_MARK_S = 6.0              # OR-E: a closest-pass ring fades over this long
ABSORB_GLOW_S = 0.8             # the sun glows white this long when it absorbs one
ABSORB_LEAVE = 2.0             # time near the sun drains this much faster while away
QUANTISE_DIVISION = 4          # Quantise grid: sixteenths (4 per beat)
TEMPO_STEP, TEMPO_STEP_SHIFT = 1.0, 10.0
FLASH_S = 0.15                 # a pad flashes white this long when a note plays there
TRAIL_S = 1.0                  # trails fade over this long
TRAIL_EVERY_S = 0.05
HUM_AMP = 0.06                 # one hum's level at full fader and speed
SEND_EVERY_S = 1 / 15          # hum updates at most this often per object
SPACE_COLOUR = (6, 10, 26)     # 0-255: the dark blue of empty space on the pads
SUN_COLOUR = (150, 215, 225)   # pale cyan (spec §8)


@dataclass
class Body:
    slot: int                  # 0-7: family = slot // 2
    x: float
    y: float
    vx: float
    vy: float
    born: float
    node: int | None = None
    trail: collections.deque = field(default_factory=lambda: collections.deque(maxlen=40))
    sent: dict = field(default_factory=dict)
    sent_at: float = 0.0
    # OR-B
    approaching: bool = False  # moving towards the sun (armed for a closest-pass note)
    peak: float = 0.0          # furthest from the sun since it started falling in
    turned: float = 0.0        # radians round the sun since the last whole orbit
    angle: float | None = None
    last_note: float = -1.0
    near: float = 0.0          # 0.6.0a6: seconds spent at the sun (drains while away)
    # OR-C
    locked: bool = False       # Orbit lock: a perfect circle round the sun
    lock_r: float = 0.0
    lock_dir: float = 1.0      # +1 anticlockwise, -1 clockwise
    push: float = 0.0          # 0-1: pressure on its pad pushes it on
    drift_a: float = 0.0       # OR-D: the direction it is wandering (radians)
    pass_at: tuple | None = None   # OR-E: (x, y, time) of its last closest pass
    pax: float = 0.0           # OR-I1: smoothed pull from the other objects (pads/s^2)
    pay: float = 0.0

    @property
    def family(self) -> int:
        return self.slot // 2

    @property
    def pad(self) -> tuple:
        return (min(SIZE - 1, max(0, int(self.x))), min(SIZE - 1, max(0, int(self.y))))

    def distance(self) -> float:
        return math.hypot(self.x - SUN[0], self.y - SUN[1])

    def speed(self) -> float:
        return math.hypot(self.vx, self.vy)


@dataclass
class Force:
    x: float                   # pad centre
    y: float
    repel: bool = False

    @property
    def pad(self) -> tuple:
        return (int(self.x), int(self.y))


def midi_to_hz(note: float) -> float:
    return 440.0 * 2 ** ((note - 69) / 12)


def scale_hz(family: int, degree: int, key: int, scale: int, octave: int = 0) -> float:
    """The frequency of scale step `degree` (0 = the family's first note) for a family,
    in the chosen Key and Scale, moved by whole octaves and kept in range."""
    steps = SCALES[scale] if 0 <= scale < len(SCALES) else SCALES[0]
    root = FAMILY_BASE[family] + key + 12 * octave
    d = max(0, FAMILY_START[family] + degree)
    if steps is None:                                  # harmonic series of the root
        hz = midi_to_hz(root - 12) * (d // 2 + 2)
    else:
        o, i = divmod(d, len(steps))
        hz = midi_to_hz(root - 12 + 12 * o + steps[i])
    while hz < LOWEST_HZ:
        hz *= 2
    while hz > HIGHEST_HZ:
        hz /= 2
    return hz


class Orbital(Instrument):
    clear_on_release = True        # 0.10.1a22: Clear + a scene button clears a scene, so Clear acts on release
    dsp_cost = 4.0       # 0.10.0: % of the Mac mini one more copy adds (Roy: five instruments, PRISM 18%, about 26% in all)
    level_trim_db = 1.5      # 0.10.0: evened out against MYCELIUM when several instruments play
    id = "orbital"
    can_blend = True      # 0.7.0a6: two copies may sound at once (a scene bleeding in)
    name = "ORBITAL"
    concept = "Gravitational composition"
    palette = ((40, 70, 150), (150, 215, 225))            # deep blue, pale cyan (spec §8)
    sounding_word = "object"
    effects = {"fx.reverb": 0.25, "fx.delay": 0.0, "fx.reverb_size": 0.8,
               "fx.delay_time": 0.5, "fx.delay_feedback": 0.35}

    def __init__(self, host):
        super().__init__(host)
        self.bodies: dict[int, Body] = {}             # by slot
        self.selected: int | None = None
        self.clearing = False                         # Clear pressed: the next pad removes
        self._last: float | None = None
        self._acc = 0.0
        self._trail_at = 0.0
        # OR-B
        self._events: list = []                       # (body slot, kind) from the physics
        self._collided: dict = {}                     # (slot, slot) -> time
        self._tokens = 8.0                            # the notes-per-second budget
        self._token_at: float | None = None
        self._ringing: list = []                      # end times of notes still sounding
        self._memory_log: collections.deque = collections.deque(maxlen=24)   # 0.12.60a1 (E3): (time, family, degree, octave, pan) of notes sounded
        self._memory_pending: list = []               # memory echoes waiting to sound: [at, family, degree, octave, pan, amp, decay]
        self._memory_until = 0.0
        self.flashes: dict = {}                       # pad -> time it flashed
        self.shift = False
        self.notes_played = 0
        self.notes_dropped = 0
        self.absorbed = 0
        # OR-C
        self.forces: list[Force] = []
        self.modifier = False                         # Shift (Pro MK3 top left) held
        self.frozen = False                           # Play: the space stands still
        self.duplicating = False                      # Duplicate: the next empty pad copies
        self.next_slot: int | None = None             # slot row: where the next object goes
        self._held: dict = {}                         # (device, x, y) -> slot pressed there
        # OR-D
        self.muted: set = set()                       # families muted (upper buttons)
        self.layer2 = False                           # knob layer 2 latched by a Shift tap
        self._shift_down: float | None = None
        self._shift_used = False
        self._rng = random.Random(7)
        self.force_armed = False                      # OR-E: screen Attractor button
        self.sound_focus = 0                          # 0.6.0a9: the family "Use for" chooses for
        self.sounds = [GrainSound(self, f"{FAMILY_NAMES[f]} sample", SAMPLE_DEFAULTS[f], SAMPLE_MAX_S)
                       for f in range(FAMILIES)]
        self.sun_flash = -1e9
        self.links: dict = {}                         # OR-I3: (slot, slot) -> resting length in pads
        self.link_from: int | None = None             # Shift + an object: waiting for the second one
        self.link_armed = False                       # screen Link chip: the next two object taps link
        self._chains: list = []                       # OR-I2: ripples: dicts with due, slot, left, gain, seen
        self._chain_gain = 1.0                        # the level of the chain note being played
        self._chain_from: dict = {}                   # slot -> time it last started a ripple
        self._split_at = -1e9
        self._pull_s = 0.0                            # OR-I1: the Pull setting, smoothed
        self._calm_until = -1e9                       # OR-I1: Calm lasts until then
        self._calm = 0.0                              # 0-1, smoothed

    # Description --------------------------------------------------------------

    @classmethod
    def parameters(cls) -> list:
        out = []
        for n in range(1, FAMILIES + 1):
            name = FAMILY_NAMES[n - 1]
            out += [Parameter(f"orbital.mass_{n}", f"{name} mass", 0.0, 1.0, 0.5),
                    Parameter(f"orbital.energy_{n}", f"{name} energy", 0.25, 2.0, 1.0, curve="exp"),
                    Parameter(f"orbital.bright_{n}", f"{name} brightness", 0.0, 1.0, 0.5),
                    Parameter(f"orbital.level_{n}", f"{name} level", 0.0, 1.0, 0.8),
                    # OR-D: knob layer 2, and the Sound switch
                    Parameter(f"orbital.ecc_{n}", f"{name} eccentricity", 0.0, 1.0, 0.3),
                    Parameter(f"orbital.drift_{n}", f"{name} drift", 0.0, 1.0, 0.0),
                    Parameter(f"orbital.env_{n}", f"{name} envelope", 0.0, 1.0, 0.5),
                    Parameter(f"orbital.sound_{n}", f"{name} sound", 0, 1, 0, step=1,
                              labels=SOUND_NAMES)]
        return out + [
            Parameter("orbital.gravity", "Gravity", 0.25, 3.0, 1.0, curve="exp"),
            Parameter("orbital.attraction", "Attraction", 0.0, 2.0, 1.0),
            Parameter("orbital.friction", "Friction", 0.0, 1.0, 0.0),
            Parameter("orbital.sim_speed", "Simulation speed", 0.1, 3.0, 1.0, curve="exp"),
            Parameter("orbital.release", "Release", 0.1, 8.0, 2.0, curve="exp", unit="s"),
            Parameter("orbital.absorb", "Sun absorbs after", 1.0, 30.0, 5.0, unit="s", step=1),
            # OR-B: notes
            Parameter("orbital.key", "Key", 0, 11, 9, step=1, labels=KEY_NAMES),
            Parameter("orbital.scale", "Scale", 0, len(SCALE_NAMES) - 1, 0, step=1,
                      labels=SCALE_NAMES),
            Parameter("orbital.activity", "Global activity", 1.0, 16.0, 8.0, step=1,
                      unit="notes/s"),
            Parameter("orbital.collision", "Collision level", 0.0, 1.0, 0.7),
            Parameter("orbital.hum", "Hum level", 0.0, 1.0, 1.0),
            Parameter("orbital.quantise", "Quantise", 0, 1, 0, step=1, labels=("Off", "On")),
            Parameter("orbital.tempo", "Tempo", 40.0, 200.0, 90.0, unit="bpm", step=1),
            # OR-D
            Parameter("orbital.space", "Spatial movement", 0.0, 1.0, 1.0),
            Parameter("orbital.diffusion", "Diffusion", 0.0, 1.0, 0.0),
            Parameter("orbital.range", "Pitch range", 0.0, 1.0, 0.5),
            # OR-I1: objects pull on each other, slowly (0 = off, exactly as before)
            Parameter("orbital.pull", "Pull between objects", 0.0, 1.0, 0.0),
            # OR-I2: what a collision does, and ripples passed on to neighbours (0 = off)
            Parameter("orbital.touch", "Touch", 0, 2, 0, step=1, labels=TOUCH_NAMES),
            Parameter("orbital.chain_len", "Chain length", 0, MAX_CHAIN, 0, step=1),
            Parameter("orbital.chain_delay", "Chain delay", 1.0, 4.0, 1.0, unit="beats"),
            Parameter("orbital.chain_fade", "Chain fade", 0.0, 1.0, 0.5),
        ]

    @classmethod
    def describe_controls(cls, mapping: dict) -> str:
        return ("ORBITAL: the pads are the space, with a sun in the middle. Press an empty "
                "pad to add an object (it starts orbiting), press an object to select it, "
                "Clear and then a pad to remove one. Shift + an empty pad adds an "
                "attractor; Shift + it again makes it a repulsor. Press harder on an "
                "object to push it. Objects play notes when they pass closest to the sun, "
                "complete an orbit or collide; Quantise snaps them to the Tempo. "
                "Fixed Length locks the selected orbit, Play freezes, Duplicate copies.")

    def control_groups(self) -> tuple:
        groups = [("Space", None, ("orbital.gravity", "orbital.attraction", "orbital.friction", "orbital.sim_speed",
                                   "orbital.release", "orbital.absorb", "orbital.space", "fx.reverb", "fx.reverb_size",
                                   "fx.delay", "fx.delay_time", "fx.delay_feedback",
                                   "master.volume")),
                  ("Interaction", None, ("orbital.pull", "orbital.touch", "orbital.chain_len",
                                         "orbital.chain_delay", "orbital.chain_fade")),
                  ("Notes", None, ("orbital.key", "orbital.scale", "orbital.activity",
                                   "orbital.collision", "orbital.hum", "orbital.quantise",
                                   "orbital.tempo", "orbital.diffusion", "orbital.range"))]
        for n in range(1, FAMILIES + 1):
            groups.append((FAMILY_NAMES[n - 1], FAMILY_COLOURS[n - 1],
                           tuple(f"orbital.{k}_{n}" for k in ("mass", "energy", "bright", "level",
                                                               "ecc", "drift", "env", "sound"))))
        return tuple(groups)

    def control_species(self, pid: str) -> int | None:
        tail = pid.rsplit("_", 1)[-1]
        return int(tail) - 1 if pid.startswith("orbital.") and tail.isdigit() else None

    # Life cycle ---------------------------------------------------------------

    def activate(self) -> None:
        self._last = None

    def deactivate(self) -> None:
        self.release_all()
        self.forces.clear()
        self.clearing = self.modifier = self.frozen = self.duplicating = self.force_armed = False
        self.link_armed, self.link_from = False, None
        self.next_slot = None
        self._held.clear()
        self._events.clear()
        self.shift = self.layer2 = False
        self._shift_down = None

    def release_all(self) -> None:
        self._memory_pending.clear()
        self._chains.clear()
        for slot in list(self.bodies):
            self._remove(slot)

    def release_resources(self) -> None:
        for sound in self.sounds:
            sound.release()
        for body in self.bodies.values():
            if body.node is not None and self.engine is not None:
                self.engine.synth_kill(body.node, 0.1)
                body.node = None
        self.bodies.clear()

    def engine_replaced(self) -> None:
        for sound in self.sounds:
            sound.forget()
        for body in self.bodies.values():
            body.node = None                          # update() starts them again
            body.sent = {}

    @property
    def sounding(self) -> int:
        return len(self.bodies)

    # Musical memory (0.12.60a1, Stage E3) ---------------------------------------------

    def memory_notes(self) -> list:
        """What the scrapbook writes down: the distinct notes sounded in the last 40 s, up to 8,
        [(family, degree, octave, pan, energy)]. Read only."""
        now, seen, out = self.clock(), set(), []
        for t, family, degree, octave, pan in reversed(self._memory_log):
            if now - t > 40.0 or (family, degree, octave) in seen:
                continue
            seen.add((family, degree, octave))
            out.append((family, degree, octave, round(pan, 2), 0.5))
            if len(out) >= 8:
                break
        return out

    def memory_playable(self) -> str:
        return "" if self.bodies else "ORBITAL has no objects"

    @property
    def memory_active(self) -> bool:
        return bool(self._memory_pending) or self.clock() < self._memory_until

    def memory_echo(self, notes, slow: float, strength: float) -> int:
        """Play a changed memory: a few soft, long notes in the families' own voices, seconds apart."""
        now, at, n = self.clock(), self.clock(), 0
        k = 0.35 * (0.4 + 1.2 * max(0.0, min(1.0, strength)))
        for family, degree, octave, pan, _ in notes[:3]:
            if family in self.muted:
                continue
            amp = min(0.12, NOTE_AMP[family] * self.params.value(f"orbital.level_{family + 1}") * k)
            decay = FAMILY_DECAY[family] * 1.5 / slow
            self._memory_pending.append([at, family, degree, octave, pan * 0.8, amp, decay])
            at += random.uniform(3.0, 7.0) / slow
            n += 1
        if self._memory_pending:
            self._memory_until = max(self._memory_until, at + 1.0)
        return n

    def memory_stop(self, seconds: float = 0.0) -> None:
        self._memory_pending.clear()
        self._memory_until = 0.0

    def _memory_update(self, now: float) -> None:
        while self._memory_pending and self._memory_pending[0][0] <= now:
            _, family, degree, octave, pan, amp, decay = self._memory_pending.pop(0)
            self._ringing = [t for t in self._ringing if t > now]
            e = self.engine
            if e is None or not hasattr(e, "synth_on") or len(self._ringing) >= MAX_NOTE_VOICES - 4:
                continue
            v = self.params.value
            freq = scale_hz(family, degree, int(v("orbital.key")), int(v("orbital.scale")), octave)
            self._ringing.append(now + decay)
            self._memory_until = max(self._memory_until, now + decay)
            e.synth_on(FAMILY_VOICE[family], {"freq": freq, "amp": amp, "pan": max(-1.0, min(1.0, pan)),
                                              "bright": 0.3, "decay": decay})

    # The physics --------------------------------------------------------------

    def update(self, now: float) -> None:
        if self._last is None:
            self._last = now
            return
        dt = min(MAX_DT, max(0.0, now - self._last))
        self._last = now
        if self.bodies and not self.frozen:
            self._acc += dt * self.params.value("orbital.sim_speed")
            while self._acc >= STEP_S:
                self._acc -= STEP_S
                self._step(STEP_S)
            if now - self._trail_at >= TRAIL_EVERY_S:
                self._trail_at = now
                for body in self.bodies.values():
                    body.trail.append((body.x, body.y, now))
        self._notes(now)
        self._memory_update(now)
        self._send(now)
        for sound in self.sounds:
            if sound.old:
                sound.free_old(now)

    def _step(self, h: float) -> None:
        gm = GM * self.params.value("orbital.gravity")
        friction = self.params.value("orbital.friction")
        pull = self._pull_step(h)
        calm = self._calm
        pulls = self._pulls(h, pull) if pull > 1e-4 else None
        if self.links:
            self._link_forces(h)
        fgm = FORCE_GM * self.params.value("orbital.attraction")
        for body in self.bodies.values():
            hb = h * self.params.value(f"orbital.energy_{body.family + 1}")
            if body.locked:
                self._circle(body, gm, hb)
                self._watch(body)
                continue
            for f in self.forces if fgm else ():           # OR-C: attractors and repulsors
                fx, fy = f.x - body.x, f.y - body.y
                q2 = fx * fx + fy * fy + FORCE_SOFT * FORCE_SOFT
                k = fgm / (q2 * math.sqrt(q2)) * (-1.0 if f.repel else 1.0)
                body.vx += fx * k * hb
                body.vy += fy * k * hb
            drift = self.params.value(f"orbital.drift_{body.family + 1}")
            if drift:                                      # OR-D: a slow wander
                body.drift_a += self._rng.gauss(0.0, 1.0) * math.sqrt(hb) * 1.5
                body.vx += math.cos(body.drift_a) * DRIFT_ACCEL * drift * hb
                body.vy += math.sin(body.drift_a) * DRIFT_ACCEL * drift * hb
            if body.push:                                  # OR-C: pressure pushes it on
                speed = body.speed()
                if speed > 1e-6:
                    new = min(MAX_SPEED, max(speed, speed + PUSH_ACCEL * body.push * hb))
                    body.vx *= new / speed
                    body.vy *= new / speed
            dx, dy = SUN[0] - body.x, SUN[1] - body.y
            r2 = dx * dx + dy * dy + SOFTEN * SOFTEN
            a = gm / (r2 * math.sqrt(r2))
            body.vx += dx * a * hb
            body.vy += dy * a * hb
            if pulls is not None:                          # OR-I1: the others pull on it
                body.vx += body.pax * hb
                body.vy += body.pay * hb
                speed = body.speed()
                if speed > PULL_SPEED:                     # a soft ceiling: it settles, never races
                    k = max(0.0, 1.0 - 0.8 * hb * (speed - PULL_SPEED) / speed)
                    body.vx *= k
                    body.vy *= k
            if calm > 1e-3:                                # OR-I1: ease towards a quiet circle
                self._calm_body(body, gm, calm, hb)
            if friction:
                k = max(0.0, 1.0 - friction * 0.5 * hb)
                body.vx *= k
                body.vy *= k
            body.x += body.vx * hb
            body.y += body.vy * hb
            self._edges(body)
            self._watch(body)
            if body.distance() < ABSORB_R and not body.locked:
                body.near += h
            else:
                body.near = max(0.0, body.near - ABSORB_LEAVE * h)
        self._collisions()
        limit = self.params.value("orbital.absorb")
        for body in [b for b in self.bodies.values() if b.near >= limit]:
            self._absorb(body)

    def _pull_step(self, h: float) -> float:
        """The Pull setting, smoothed so turning the knob glides rather than steps."""
        target = self.params.value("orbital.pull")
        self._pull_s += (target - self._pull_s) * min(1.0, h / PULL_PARAM_S)
        now = self.clock()
        goal = 1.0 if now < self._calm_until else 0.0
        self._calm += (goal - self._calm) * min(1.0, h / 1.5)      # Calm fades in and out over seconds
        return self._pull_s * (1.0 - 0.8 * self._calm)            # Calm also loosens the pull

    def _pulls(self, h: float, pull: float) -> bool:
        """OR-I1: each object is pulled towards the others, heavier ones pulling harder.
        The pull is softened at close range, capped, and low-pass smoothed so orbits lean
        and wobble slowly instead of jumping."""
        bodies = list(self.bodies.values())
        k = min(1.0, h / PULL_SMOOTH_S)
        for b in bodies:
            ax = ay = 0.0
            if not b.locked:
                for o in bodies:
                    if o is b:
                        continue
                    dx, dy = o.x - b.x, o.y - b.y
                    q2 = dx * dx + dy * dy + PULL_SOFT * PULL_SOFT
                    w = FAMILY_WEIGHT[o.family] * (0.5 + self.params.value(f"orbital.mass_{o.family + 1}"))
                    f = PULL_G * pull * w / (q2 * math.sqrt(q2))
                    ax += dx * f
                    ay += dy * f
                m = math.hypot(ax, ay)
                if m > PULL_MAX_ACC:
                    ax, ay = ax * PULL_MAX_ACC / m, ay * PULL_MAX_ACC / m
            b.pax += (ax - b.pax) * k
            b.pay += (ay - b.pay) * k
        return True

    def _link_forces(self, h: float) -> None:
        """OR-I3: each link is a soft spring with a little damping, so two linked objects
        drift together at their resting distance. The lighter one moves more; locked ones
        stay on their circle. The pull is capped and the speed eased above the ceiling."""
        v = self.params.value
        for (i, j), rest in self.links.items():
            a, b = self.bodies.get(i), self.bodies.get(j)
            if a is None or b is None:
                continue
            dx, dy = b.x - a.x, b.y - a.y
            d = math.hypot(dx, dy)
            if d < 1e-6:
                continue
            nx, ny = dx / d, dy / d
            closing = (b.vx - a.vx) * nx + (b.vy - a.vy) * ny
            acc = max(-LINK_MAX_ACC, min(LINK_MAX_ACC, LINK_K * (d - rest) + LINK_DAMP * closing))
            ha = self._heft(a, v(f"orbital.mass_{a.family + 1}"))
            hb_ = self._heft(b, v(f"orbital.mass_{b.family + 1}"))
            wa, wb = 2 * hb_ / (ha + hb_), 2 * ha / (ha + hb_)
            for body, w, sign in ((a, wa, 1.0), (b, wb, -1.0)):
                if body.locked:
                    continue
                body.vx += sign * nx * acc * w * h
                body.vy += sign * ny * acc * w * h
                speed = body.speed()
                if speed > PULL_SPEED:
                    k = max(0.0, 1.0 - 0.8 * h * (speed - PULL_SPEED) / speed)
                    body.vx *= k
                    body.vy *= k

    def _link_pick(self, body: Body) -> None:
        """OR-I3: the first object, then the second one: a link between them, or none if
        they were linked already."""
        if self.link_from is None or self.link_from not in self.bodies:
            self.link_from = body.slot
            self.log(f"Link: now press the object to link object {body.slot + 1} to.")
            return
        first, self.link_from = self.link_from, None
        if first == body.slot:
            self.log("Link cancelled.")
            return
        key = (min(first, body.slot), max(first, body.slot))
        if key in self.links:
            del self.links[key]
            self.log(f"Objects {key[0] + 1} and {key[1] + 1} are free of each other.")
        elif len(self.links) >= MAX_LINKS:
            self.log(f"There are already {MAX_LINKS} links: unlink one first.")
        else:
            a, b = self.bodies[key[0]], self.bodies[key[1]]
            self.links[key] = max(LINK_REST[0], min(LINK_REST[1], math.hypot(a.x - b.x, a.y - b.y)))
            self.log(f"Objects {key[0] + 1} and {key[1] + 1} are linked: they drift together.")

    def _calm_body(self, body: Body, gm: float, calm: float, hb: float) -> None:
        """OR-I1: ease the velocity towards the circular orbit at its distance, in the
        direction it already goes round the sun."""
        dx, dy = body.x - SUN[0], body.y - SUN[1]
        r = math.hypot(dx, dy)
        if r < SUN_RADIUS + 0.2:
            return
        sense = 1.0 if dx * body.vy - dy * body.vx >= 0 else -1.0
        v = self.circular_speed(gm, r)
        tx, ty = -dy / r * sense * v, dx / r * sense * v
        k = min(1.0, CALM_RATE * calm * hb)
        body.vx += (tx - body.vx) * k
        body.vy += (ty - body.vy) * k

    @staticmethod
    def circular_speed(gm: float, r: float) -> float:
        """The speed of a circular orbit r pads out (the sun's pull is softened)."""
        return math.sqrt(gm * r * r / (r * r + SOFTEN * SOFTEN) ** 1.5)

    def _circle(self, body: Body, gm: float, hb: float) -> None:
        """OR-C Orbit lock: move round a perfect circle at the speed gravity gives it, so
        it repeats like a loop (Gravity, Energy and Simulation speed still set its pace)."""
        r = body.lock_r
        w = body.lock_dir * self.circular_speed(gm, r) / r
        angle = math.atan2(body.y - SUN[1], body.x - SUN[0]) + w * hb
        c, s = math.cos(angle), math.sin(angle)
        body.x, body.y = SUN[0] + r * c, SUN[1] + r * s
        body.vx, body.vy = -s * r * w, c * r * w

    def _lock(self, body: Body, on: bool) -> None:
        body.locked = on
        if on:
            dx, dy = body.x - SUN[0], body.y - SUN[1]
            body.lock_r = min(LOCK_R[1], max(LOCK_R[0], math.hypot(dx, dy)))
            body.lock_dir = 1.0 if dx * body.vy - dy * body.vx >= 0 else -1.0
            body.near = 0.0

    def _absorb(self, body: Body) -> None:
        """0.6.0a6 (Roy): an object that has settled at the sun sinks into it with a soft,
        low note and a flash of the sun, and its slot is free for a new object."""
        now = self.clock()
        if len(self._ringing) < MAX_NOTE_VOICES:
            self._play(body, "absorb", now)
        self.sun_flash = now
        for pad in SUN_PADS:
            self.flashes[pad] = now
        self._remove(body.slot)
        self.absorbed += 1
        self.log(f"Object {body.slot + 1} was absorbed by the sun.")

    # Events (OR-B) ------------------------------------------------------------------

    def _watch(self, body: Body) -> None:
        """Closest pass: moving in, then out again (with a little hysteresis, so a near
        circle does not chatter). An orbit: a whole turn round the sun."""
        dx, dy = body.x - SUN[0], body.y - SUN[1]
        r = math.hypot(dx, dy) or 1e-6
        radial = (dx * body.vx + dy * body.vy) / r
        if radial < -PASS_EPS:
            if not body.approaching:
                body.approaching, body.peak = True, r
            body.peak = max(body.peak, r)
        elif radial > PASS_EPS and body.approaching:
            body.approaching = False
            if body.peak - r >= PASS_DEPTH:
                self._events.append((body.slot, "pass"))
                body.pass_at = (body.x, body.y, self.clock())
                self._tell("note", body.x, body.y)
        angle = math.atan2(dy, dx)
        if body.angle is not None:
            body.turned += (angle - body.angle + math.pi) % (2 * math.pi) - math.pi
            if abs(body.turned) >= 2 * math.pi:
                body.turned -= math.copysign(2 * math.pi, body.turned)
                self._events.append((body.slot, "orbit"))
                self._tell("note", body.x, body.y)
        body.angle = angle

    def _tell(self, kind: str, x: float, y: float, power: float = 0.7) -> None:
        """0.11.3a2: tell the ecosystem (Stage C) about a note ORBITAL sounds: a close pass or a whole orbit."""
        board = getattr(self.host, "signals", None)
        if board is not None:
            board.emit(kind, "orbital", x=x, y=y, power=power)

    def _collisions(self) -> None:
        bodies = list(self.bodies.values())
        for i, a in enumerate(bodies):
            for b in bodies[i + 1:]:
                dx, dy = b.x - a.x, b.y - a.y
                d = math.hypot(dx, dy)
                if d >= COLLIDE_R or d < 1e-6:
                    continue
                nx, ny = dx / d, dy / d
                closing = (a.vx - b.vx) * nx + (a.vy - b.vy) * ny
                if closing <= 0:                       # already moving apart
                    continue
                if (closing >= COLLIDE_SOFT and not a.locked and not b.locked
                        and int(self.params.value("orbital.touch")) == 1):
                    self._merge(a, b)                  # OR-I2 Stick
                    return
                # equal masses: swap the speed along the line between them, losing a little.
                # OR-C: a locked object holds its circle, and the other bounces off it.
                if a.locked and b.locked:
                    continue
                wa = 0.0 if a.locked else (1.0 if b.locked else 0.5)
                wb = 1.0 - wa
                impulse = closing * (1 + BOUNCE)
                a.vx -= wa * impulse * nx
                a.vy -= wa * impulse * ny
                b.vx += wb * impulse * nx
                b.vy += wb * impulse * ny
                gap = COLLIDE_R - d
                a.x, a.y = a.x - nx * gap * wa, a.y - ny * gap * wa
                b.x, b.y = b.x + nx * gap * wb, b.y + ny * gap * wb
                key = (min(a.slot, b.slot), max(a.slot, b.slot))
                now = self.clock()
                if closing >= COLLIDE_SOFT and now - self._collided.get(key, -1e9) >= COLLIDE_AGAIN_S:
                    self._collided[key] = now
                    self._events.append((a.slot, "collision"))
                    self._events.append((b.slot, "collision"))
                    board = getattr(self.host, "signals", None)      # 0.11.3a1: tell the ecosystem (Stage C)
                    if board is not None:
                        board.emit("collision", "orbital", x=(a.x + b.x) / 2, y=(a.y + b.y) / 2, power=closing)
                    if int(self.params.value("orbital.touch")) == 2:
                        self._split(a, b, closing)     # OR-I2 Split

    @staticmethod
    def _heft(b: Body, mass: float) -> float:
        return FAMILY_WEIGHT[b.family] * (0.5 + mass)

    def _merge(self, a: Body, b: Body) -> None:
        """OR-I2 Stick: the lighter object joins the heavier one, which keeps the
        momentum of both and sounds a soft low note. The lighter one's slot is free."""
        v = self.params.value
        ha = self._heft(a, v(f"orbital.mass_{a.family + 1}"))
        hb_ = self._heft(b, v(f"orbital.mass_{b.family + 1}"))
        keep, gone = (a, b) if (ha, -a.slot) >= (hb_, -b.slot) else (b, a)
        wk, wg = (ha, hb_) if keep is a else (hb_, ha)
        vx = (keep.vx * wk + gone.vx * wg) / (wk + wg)
        vy = (keep.vy * wk + gone.vy * wg) / (wk + wg)
        speed = math.hypot(vx, vy)
        if speed > MAX_SPEED:
            vx, vy = vx * MAX_SPEED / speed, vy * MAX_SPEED / speed
        keep.vx, keep.vy = vx, vy
        self._events.append((keep.slot, "absorb"))
        self._remove(gone.slot)
        self.log(f"Object {gone.slot + 1} joined object {keep.slot + 1}.")

    def _split(self, a: Body, b: Body, closing: float) -> None:
        """OR-I2 Split: a gentle new object leaves the touch, if a slot is free and the
        last split was a while ago."""
        now = self.clock()
        if now - self._split_at < SPLIT_COOLDOWN_S:
            return
        light = a if self._heft(a, 0.5) <= self._heft(b, 0.5) else b
        free = [s for s in tuple(light.family * 2 + k for k in (0, 1)) + tuple(range(MAX_OBJECTS))
                if s not in self.bodies]
        mx, my = (a.x + b.x) / 2, (a.y + b.y) / 2
        if not free or math.hypot(mx - SUN[0], my - SUN[1]) < SUN_RADIUS + 0.5:
            return
        dx, dy = b.x - a.x, b.y - a.y
        d = math.hypot(dx, dy) or 1.0
        mid = ((a.vx + b.vx) / 2 * 0.6 - dy / d * SPLIT_SPEED, (a.vy + b.vy) / 2 * 0.6 + dx / d * SPLIT_SPEED)
        speed = math.hypot(*mid)
        if speed > MAX_SPEED / 2:
            mid = (mid[0] * MAX_SPEED / 2 / speed, mid[1] * MAX_SPEED / 2 / speed)
        low, high = EDGE
        self.bodies[free[0]] = Body(free[0], min(high, max(low, mx)), min(high, max(low, my)),
                                    mid[0], mid[1], now)
        self._split_at = now
        self.log(f"A new object, {free[0] + 1}, leaves the touch.")

    def _chain_start(self, body: Body, now: float) -> None:
        """OR-I2: a collision or close pass passes a soft glow to the nearest neighbour."""
        length = int(self.params.value("orbital.chain_len"))
        if (length <= 0 or len(self._chains) >= MAX_CHAINS
                or now - self._chain_from.get(body.slot, -1e9) < CHAIN_COOLDOWN_S):
            return
        self._chain_from[body.slot] = now
        item = {"due": now, "from": body.slot, "left": length, "gain": 1.0, "seen": {body.slot}}
        self._chain_next(item, now)

    def _chain_next(self, item: dict, now: float) -> None:
        src = self.bodies.get(item["from"])
        others = [o for o in self.bodies.values() if o.slot not in item["seen"]]
        if src is None or not others or item["left"] <= 0:
            return
        linked = [o for o in others if (min(src.slot, o.slot), max(src.slot, o.slot)) in self.links]
        target = min(linked or others, key=lambda o: math.hypot(o.x - src.x, o.y - src.y))   # OR-I3: links first
        v = self.params.value
        beat = 60.0 / v("orbital.tempo") * v("orbital.chain_delay")
        wander = 1.0 + CHAIN_SPREAD * math.sin(now * 0.7 + len(item["seen"]))      # slow, bounded
        item["due"] = now + max(CHAIN_MIN_S, beat) * wander
        item["slot"] = target.slot
        item["gain"] *= max(0.2, 1.0 - 0.7 * v("orbital.chain_fade"))
        item["left"] -= 1
        item["seen"].add(target.slot)
        self._chains.append(item)

    def _chain_due(self, now: float) -> list:
        due = [c for c in self._chains if c["due"] <= now]
        self._chains = [c for c in self._chains if c["due"] > now]
        return due

    def _notes(self, now: float) -> None:
        """Play the events as notes, within the density limit."""
        rate = self.params.value("orbital.activity")
        if self._token_at is None:
            self._token_at = now
        self._tokens = min(rate, self._tokens + (now - self._token_at) * rate)
        self._token_at = now
        self._ringing = [t for t in self._ringing if t > now]
        events, self._events = self._events, []
        for slot, kind in events:
            body = self.bodies.get(slot)
            if body is None:
                continue
            if (now - body.last_note < OBJECT_GAP_S or self._tokens < 1.0
                    or len(self._ringing) >= MAX_NOTE_VOICES):
                self.notes_dropped += 1
                continue
            self._tokens -= 1.0
            body.last_note = now
            self._play(body, kind, now)
            if kind in ("collision", "pass"):
                self._chain_start(body, now)
        for item in self._chain_due(now):              # OR-I2: ripples arrive, within the same budget
            body = self.bodies.get(item["slot"])
            if body is None:
                continue
            if (now - body.last_note < OBJECT_GAP_S or self._tokens < 1.0
                    or len(self._ringing) >= MAX_NOTE_VOICES):
                self.notes_dropped += 1
                continue
            self._tokens -= 1.0
            body.last_note = now
            self._chain_gain = item["gain"]
            self._play(body, "chain", now)
            item["from"] = body.slot
            self._chain_next(item, now)

    def note_args(self, body: Body, kind: str) -> dict:
        n = body.family + 1
        v = self.params.value
        mass = v(f"orbital.mass_{n}")
        octave = round((0.5 - mass) * 2)                     # heavier: lower
        if kind == "absorb":                                 # soft and low, an octave down
            degree, octave = 0, octave - 1
        elif kind == "orbit":
            degree = 0                                       # the orbit's "downbeat"
        else:                                                # closer to the sun: higher (pass, collision, chain)
            span = 1 + 12 * v("orbital.range")             # OR-D: Pitch range (7 at the start)
            degree = round(max(0.0, min(1.0, (5.0 - body.distance()) / 4.4)) * span)
        self._meta = (degree, octave)                        # for the scrapbook (E3)
        freq = scale_hz(body.family, degree, int(v("orbital.key")), int(v("orbital.scale")), octave)
        speed = min(1.0, body.speed() / 3.0)
        gain = KIND_GAIN[kind] * (v("orbital.collision") if kind == "collision" else 1.0)
        if kind == "chain":
            gain *= self._chain_gain
        if kind == "collision":                              # OR-I1: a soft touch, not a strike
            gain *= COLLIDE_GAIN / KIND_GAIN["collision"]
        return {"freq": freq,
                "amp": min(0.25, NOTE_AMP[body.family] * v(f"orbital.level_{n}") * gain),
                "pan": ((body.x / SIZE) * 2 - 1) * v("orbital.space"),
                "bright": (0.15 if kind == "absorb" else
                           min(1.0, 0.7 * v(f"orbital.bright_{n}") + 0.3 * speed)
                           * (COLLIDE_BRIGHT if kind == "collision" else CHAIN_BRIGHT if kind == "chain" else 1.0)),
                "decay": (FAMILY_DECAY[body.family] * (0.5 + mass) * (2.0 if kind == "absorb" else 1.0)
                          * 3.0 ** ((v(f"orbital.env_{n}") - 0.5) * 2))}   # OR-D: Envelope

    def _quantise_delay(self, now: float) -> float:
        if not int(self.params.value("orbital.quantise")):
            return 0.0
        grid = 60.0 / self.params.value("orbital.tempo") / QUANTISE_DIVISION
        wait = (-now) % grid
        return 0.0 if wait < 0.002 else wait

    def _play(self, body: Body, kind: str, now: float) -> None:
        args = self.note_args(body, kind)
        if args["amp"] <= 0 or body.family in self.muted:
            return
        self.notes_played += 1
        meta = getattr(self, "_meta", None)
        if meta is not None:
            self._memory_log.append((now, body.family, meta[0], meta[1], args["pan"]))
        self.flashes[body.pad] = now
        self._ringing.append(now + args["decay"])
        e = self.engine
        if e is None or not hasattr(e, "synth_on"):
            return
        at = self._quantise_delay(now)
        voice, args = self._voice(body.family, args)
        self._start(voice, args, at)
        diffusion = self.params.value("orbital.diffusion")       # OR-D: soft clusters
        copies = 0 if diffusion < 0.05 else (1 if diffusion < 0.5 else 2)
        for i in range(copies):
            if len(self._ringing) >= MAX_NOTE_VOICES:
                break
            side = -1 if i % 2 else 1
            copy = dict(args, amp=args["amp"] * (0.35 + 0.25 * diffusion),
                        pan=max(-1.0, min(1.0, args["pan"] + side * 0.35 * diffusion)))
            cents = side * DIFFUSE_CENTS * diffusion * (i + 1) / 2
            key = "rate" if "rate" in copy else "freq"
            copy[key] = copy[key] * 2 ** (cents / 1200)
            self._ringing.append(now + args["decay"])
            self._start(voice, copy, at + DIFFUSE_SPREAD_S * diffusion * (i + 1) / copies)

    def _start(self, voice: str, args: dict, at: float) -> None:
        if at:
            self.engine.synth_on(voice, args, at=at)
        else:
            self.engine.synth_on(voice, args)

    def _voice(self, family: int, args: dict) -> tuple:
        """OR-D: the family's own synth, or its sound from the sample library (pitched so
        the family's first note plays it as recorded). Until the sound is loaded, or if
        it cannot be, the synth plays instead."""
        if int(self.params.value(f"orbital.sound_{family + 1}")):
            buf = self.sounds[family].buffer()
            if buf is not None:
                v = self.params.value
                root = scale_hz(family, 0, int(v("orbital.key")), int(v("orbital.scale")), 0)
                out = {k: args[k] for k in ("amp", "pan", "bright", "decay")}
                return "biome_orb_sample", dict(out, buf=buf, rate=args["freq"] / root)
        return FAMILY_VOICE[family], args

    @staticmethod
    def _edges(body: Body) -> None:
        low, high = EDGE
        if body.x < low or body.x > high:
            body.x = min(high, max(low, body.x))
            body.vx = -body.vx * BOUNCE
        if body.y < low or body.y > high:
            body.y = min(high, max(low, body.y))
            body.vy = -body.vy * BOUNCE
        dx, dy = body.x - SUN[0], body.y - SUN[1]
        r = math.hypot(dx, dy)
        if r < SUN_RADIUS:                            # bounce off the sun's surface
            nx, ny = (dx / r, dy / r) if r > 1e-6 else (1.0, 0.0)
            body.x, body.y = SUN[0] + nx * SUN_RADIUS, SUN[1] + ny * SUN_RADIUS
            towards = body.vx * nx + body.vy * ny
            if towards < 0:
                body.vx -= (1 + BOUNCE) * towards * nx
                body.vy -= (1 + BOUNCE) * towards * ny

    # Sound: one hum per object --------------------------------------------------

    def _hum_args(self, body: Body) -> dict:
        n = body.family + 1
        v = self.params.value
        octave = round((0.5 - v(f"orbital.mass_{n}")) * 2) - 1      # heavier: lower; under the notes
        freq = scale_hz(body.family, (body.slot % 2) * 2, int(v("orbital.key")),
                        int(v("orbital.scale")), octave)
        speed = min(1.0, body.speed() / 3.0)
        far = min(1.0, body.distance() / 4.0)
        bright = v(f"orbital.bright_{n}")
        cutoff = 250 + (bright * 3000 + speed * 1500) * (1 - 0.65 * far)
        amp = HUM_AMP * v(f"orbital.level_{n}") * v("orbital.hum") * (0.35 + 0.65 * speed)
        if body.family in self.muted:                                  # OR-D
            amp = 0.0
        return {"freq": freq, "amp": amp, "pan": ((body.x / SIZE) * 2 - 1) * v("orbital.space"),
                "cutoff": cutoff, "tone": FAMILY_TONE[body.family]}

    def _send(self, now: float) -> None:
        e = self.engine
        if e is None or not hasattr(e, "synth_on"):
            return
        for body in self.bodies.values():
            args = self._hum_args(body)
            if body.node is None:
                body.node = e.synth_on("biome_orb_hum", dict(args, attack=0.8,
                                       release=self.params.value("orbital.release")))
                body.sent, body.sent_at = args, now
            elif now - body.sent_at >= SEND_EVERY_S:
                changes = {k: x for k, x in args.items()
                           if abs(x - body.sent.get(k, 0.0)) > 0.01 * max(1.0, abs(x))}
                if changes:
                    e.synth_set(body.node, changes)
                    body.sent = dict(body.sent, **changes)
                body.sent_at = now

    def parameter_changed(self, pid: str) -> None:
        for body in self.bodies.values():
            body.sent_at = 0.0                        # send the change on the next pass

    # Pads -----------------------------------------------------------------------

    def _body_at(self, x: int, y: int) -> Body | None:
        near = [b for b in self.bodies.values()
                if math.hypot(b.x - (x + 0.5), b.y - (y + 0.5)) < 0.8]
        return min(near, key=lambda b: math.hypot(b.x - (x + 0.5), b.y - (y + 0.5)),
                   default=None)

    def _force_at(self, x: int, y: int) -> Force | None:
        return next((f for f in self.forces if f.pad == (x, y)), None)

    def handle_pad(self, event) -> None:
        if event.x is None or event.y is None:
            return
        x, y = int(event.x), int(event.y)
        key = (getattr(event, "device", "Screen"), x, y)
        if event.kind == "release":
            slot = self._held.pop(key, None)
            if slot in self.bodies:
                self.bodies[slot].push = 0.0
            return
        if event.kind != "press":
            return
        body = self._body_at(x, y)
        force = self._force_at(x, y)
        if self.clearing:
            self.clearing = False
            if body is not None:
                self._remove(body.slot)
                self.log(f"Object {body.slot + 1} removed.")
            elif force is not None:
                self.forces.remove(force)
                self.log(f"{'Repulsor' if force.repel else 'Attractor'} removed.")
            return
        if self.modifier and force is not None:                # OR-C: attractor <-> repulsor
            force.repel = not force.repel
            self.log("Repulsor: it pushes objects away." if force.repel else
                     "Attractor: it pulls objects in.")
            return
        if body is not None and (self.modifier or self.link_armed):   # OR-I3: link two objects
            self._link_pick(body)
            if self.link_from is None:
                self.link_armed = False
            return
        if body is not None:
            self.selected = body.slot
            self._held[key] = body.slot
            self._focus_family(body.family)
            return
        if (x, y) in SUN_PADS:
            self.log("That is the sun: place objects around it.")
            return
        if self.modifier:                                      # OR-C: a new attractor
            if len(self.forces) >= MAX_FORCES:
                self.log(f"There are already {MAX_FORCES} attractors and repulsors: Clear one first.")
                return
            self.forces.append(Force(x + 0.5, y + 0.5))
            self.log("Attractor placed: Shift + it again makes it a repulsor.")
            return
        if self.duplicating:
            self.duplicating = False
            self._duplicate(x, y)
            return
        self._place(x, y, max(1, int(event.value or 100)))

    def handle_pressure(self, event) -> None:
        """OR-C: pressing harder on a held object pushes it along its path. The Pro MK3
        sends pressure per pad; a Launchpad X in channel-pressure mode sends one value
        for all held pads ("pads")."""
        value = max(0, min(127, int(event.value or 0))) / 127
        if event.control == "pads":
            slots = set(self._held.values())
        else:
            slots = {self._held.get((getattr(event, "device", "Screen"), event.x, event.y))}
        for slot in slots:
            if slot in self.bodies:
                self.bodies[slot].push = value

    def _free_slot(self, prefer: tuple = ()) -> int | None:
        if self.next_slot is not None and self.next_slot not in self.bodies:
            slot, self.next_slot = self.next_slot, None
            return slot
        self.next_slot = None
        for s in tuple(prefer) + tuple(range(MAX_OBJECTS)):
            if s not in self.bodies:
                return s
        return None

    def _duplicate(self, x: int, y: int) -> None:
        """OR-C: copy the selected object to (x, y): the same family where a slot is
        free, moving the same way round the sun at the speed that suits the new place."""
        src = self.bodies.get(self.selected) if self.selected is not None else None
        if src is None:
            self.log("Select an object first, then Duplicate and an empty pad.")
            return
        fam = src.family
        slot = self._free_slot(prefer=(fam * 2, fam * 2 + 1))
        if slot is None:
            self.log("All eight objects are in the space: Clear one first.")
            return
        px, py = x + 0.5, y + 0.5
        a0 = math.atan2(src.y - SUN[1], src.x - SUN[0])
        a1 = math.atan2(py - SUN[1], px - SUN[0])
        c, s_ = math.cos(a1 - a0), math.sin(a1 - a0)
        k = math.sqrt(max(src.distance(), SUN_RADIUS) / max(math.hypot(px - SUN[0], py - SUN[1]), SUN_RADIUS))
        body = Body(slot, px, py, (src.vx * c - src.vy * s_) * k, (src.vx * s_ + src.vy * c) * k,
                    self.clock())
        self.bodies[slot] = body
        if src.locked:
            self._lock(body, True)
        self.selected = slot
        self.log(f"Object {src.slot + 1} copied as object {slot + 1}.")

    def _place(self, x: int, y: int, velocity: int) -> None:
        slot = self._free_slot()
        if slot is None:
            self.log("All eight objects are in the space: Clear one first.")
            return
        px, py = x + 0.5, y + 0.5
        dx, dy = px - SUN[0], py - SUN[1]
        r = math.hypot(dx, dy)
        gm = GM * self.params.value("orbital.gravity")
        # OR-D: Eccentricity scales how far from a circle the launch is: 0 a perfect
        # circle, the default 0.3 as in OR-A (harder = faster and wider, softer = falls
        # in), 1 strongly stretched (never fast enough to escape)
        ecc = self.params.value(f"orbital.ecc_{slot // 2 + 1}")
        off = (0.8 + 0.4 * velocity / 127 - 1.0) * ecc / 0.3
        v = self.circular_speed(gm, max(r, SUN_RADIUS)) * min(1.38, max(0.5, 1.0 + off))
        body = Body(slot, px, py, -dy / r * v, dx / r * v, self.clock())   # anticlockwise
        self.bodies[slot] = body
        self.selected = slot

    def _remove(self, slot: int) -> None:
        body = self.bodies.pop(slot, None)
        if body is None:
            return
        if body.node is not None and self.engine is not None:
            self.engine.synth_release(body.node, self.params.value("orbital.release"))
        if self.selected == slot:
            self.selected = None
        for key in [k for k in self.links if slot in k]:
            del self.links[key]
        if self.link_from == slot:
            self.link_from = None
        for key in [k for k, s in self._held.items() if s == slot]:
            del self._held[key]

    # Living state (GIG-C) -----------------------------------------------------------

    def save_state(self) -> dict:
        """The objects, forces and the pause, for a scene that keeps what is alive. The
        sun's absorb timers, trails and note history are not kept."""
        return {"bodies": [{"slot": b.slot, "x": round(b.x, 4), "y": round(b.y, 4),
                            "vx": round(b.vx, 4), "vy": round(b.vy, 4), "locked": b.locked,
                            "lock_r": round(b.lock_r, 4), "lock_dir": b.lock_dir,
                            "drift_a": round(b.drift_a, 4)} for b in self.bodies.values()],
                "forces": [{"x": f.x, "y": f.y, "repel": f.repel} for f in self.forces],
                "frozen": bool(self.frozen), "muted": sorted(self.muted),
                "links": [[a, b, round(r, 3)] for (a, b), r in sorted(self.links.items())]}

    def restore_state(self, state: dict) -> None:
        """Replace the objects and forces with a saved set (the old objects fade out
        with their release time; the new ones start at once). Bad entries are skipped."""
        self.release_all()
        self.forces = []
        now = self.clock()
        low, high = 0.0, float(SIZE)
        for item in list((state or {}).get("bodies", []))[:MAX_OBJECTS]:
            try:
                slot = int(item["slot"])
                if not 0 <= slot < MAX_OBJECTS or slot in self.bodies:
                    continue
                body = Body(slot, min(high, max(low, float(item["x"]))),
                            min(high, max(low, float(item["y"]))),
                            max(-9.0, min(9.0, float(item["vx"]))),
                            max(-9.0, min(9.0, float(item["vy"]))), now)
                body.drift_a = float(item.get("drift_a", 0.0))
            except (KeyError, TypeError, ValueError):
                continue
            self.bodies[slot] = body
            if item.get("locked"):
                self._lock(body, True)
                try:
                    body.lock_r = min(LOCK_R[1], max(LOCK_R[0], float(item.get("lock_r", body.lock_r))))
                    body.lock_dir = 1.0 if float(item.get("lock_dir", 1.0)) >= 0 else -1.0
                except (TypeError, ValueError):
                    pass
        for item in list((state or {}).get("forces", []))[:MAX_FORCES]:
            try:
                self.forces.append(Force(min(high, max(low, float(item["x"]))),
                                         min(high, max(low, float(item["y"]))),
                                         bool(item.get("repel", False))))
            except (KeyError, TypeError, ValueError):
                continue
        self.links = {}
        for item in list((state or {}).get("links", []))[:MAX_LINKS]:      # OR-I3: old scenes have none
            try:
                a, b, r = int(item[0]), int(item[1]), float(item[2])
            except (IndexError, KeyError, TypeError, ValueError):
                continue
            if a != b and a in self.bodies and b in self.bodies:
                self.links[(min(a, b), max(a, b))] = max(LINK_REST[0], min(LINK_REST[1], r))
        self.link_from, self.link_armed = None, False
        self.frozen = bool((state or {}).get("frozen", False))
        self.muted = {int(f) for f in (state or {}).get("muted", []) if isinstance(f, int)
                      and 0 <= f < FAMILIES}
        self.selected = None
        self._events.clear()
        self._held.clear()

    def handle_button(self, action: str, pressed: bool) -> None:
        if action != "shift" and pressed and self._shift_down is not None:
            self._shift_used = True
        if action == "shift":
            self._shift_button(pressed)
        elif action.startswith(("mute_", "lock_")) and pressed:
            self._family_button(action)
        elif action == "modifier":
            self.modifier = pressed
        elif action == "clear" and pressed:
            self.clearing = not self.clearing          # press again to cancel
        elif action == "freeze" and pressed and self.modifier:      # OR-I1: Shift + Play = Calm
            self._calm_now()
        elif action == "freeze" and pressed:
            self.frozen = not self.frozen
            self.log("Frozen: the space stands still (Play again to go on)." if self.frozen
                     else "The space moves again.")
        elif action == "duplicate" and pressed and self.modifier:   # OR-I2: Shift + Duplicate steps Touch
            self.host.set_from_screen("orbital.touch", (int(self.params.value("orbital.touch")) + 1) % len(TOUCH_NAMES))
            self.log(f"Touch: {TOUCH_NAMES[int(self.params.value('orbital.touch'))]}.")
        elif action == "duplicate" and pressed:
            if self.duplicating:
                self.duplicating = False
            elif self.selected not in self.bodies:
                self.log("Select an object first, then Duplicate and an empty pad.")
            else:
                self.duplicating = True
                self.log(f"Duplicate: press an empty pad for a copy of object {self.selected + 1}.")
        elif action == "orbit_lock" and pressed:
            body = self.bodies.get(self.selected) if self.selected is not None else None
            if body is None:
                self.log("Select an object first, then Fixed Length locks its orbit.")
            else:
                self._lock(body, not body.locked)
                self.log(f"Object {body.slot + 1}: " + ("orbit locked, a perfect circle." if body.locked
                                                        else "orbit free again."))
        elif action.startswith("slot_") and pressed:
            slot = int(action.rsplit("_", 1)[1]) - 1
            if not 0 <= slot < MAX_OBJECTS:
                return
            self._focus_family(slot // 2)                # 0.6.0a9: its family's sound
            if slot in self.bodies:
                self.selected = slot
                self.next_slot = None
            else:
                self.next_slot = None if self.next_slot == slot else slot
                if self.next_slot is not None:
                    self.log(f"The next object goes in slot {slot + 1} ({FAMILY_NAMES[slot // 2]}).")
        elif action == "quantise" and pressed:
            on = 1 - int(self.params.value("orbital.quantise"))
            self.host.set_from_screen("orbital.quantise", on)
            self.log(f"Quantise {'on: notes snap to sixteenths of the tempo' if on else 'off'}.")
        elif action in ("tempo_down", "tempo_up") and pressed:
            p = self.params["orbital.tempo"]
            step = (TEMPO_STEP_SHIFT if self.shift else TEMPO_STEP) * (1 if action == "tempo_up" else -1)
            value = max(p.minimum, min(p.maximum, p.value + step))
            self.host.set_from_screen("orbital.tempo", value)
            self.log(f"Tempo {value:.0f} bpm.")

    def _calm_now(self) -> None:
        """OR-I1: Calm. For ten seconds the objects ease towards quiet circles and the pull
        between them loosens, fading in and out. Nothing is removed."""
        self._calm_until = self.clock() + CALM_S
        self.log("Calm: the objects settle towards quiet orbits for a few seconds.")

    # Launch Control (OR-D) --------------------------------------------------------

    def _shift_button(self, pressed: bool) -> None:
        """As in MYCELIUM and SEDIMENT: held, the knobs take their second meaning; a quick
        tap alone latches that layer until tapped again."""
        self.shift = pressed
        now = self.clock()
        if pressed:
            self._shift_down, self._shift_used = now, False
        elif self._shift_down is not None:
            tap = not self._shift_used and now - self._shift_down < SHIFT_TAP_S
            self._shift_down = None
            if tap and KNOB_LAYER:
                self.layer2 = not self.layer2
                self.log("Knob layer 2: eccentricity, drift and envelope. Tap Shift to go back."
                         if self.layer2 else "Knob layer 1")

    @property
    def second_layer(self) -> bool:
        return self.shift or self.layer2

    def resolve(self, pid: str, touched: bool = False) -> str:
        if touched and self._shift_down is not None:
            self._shift_used = True
        if touched:
            family = self.control_species(pid)
            if family is not None:
                self._focus_family(family)
        if not KNOB_LAYER or not self.second_layer or not pid.startswith("orbital."):
            return pid
        base, _, n = pid[len("orbital."):].rpartition("_")
        second = SECOND.get(base)
        return f"orbital.{second}_{n}" if second and n.isdigit() else pid

    def control_colour(self, pid: str, colour: tuple) -> tuple:
        if self.second_layer and self.resolve(pid) != pid:
            return tuple(min(127, int(c * 0.5 + 60)) for c in colour)   # paler: layer 2
        return colour

    def _family_button(self, action: str) -> None:
        """Upper buttons 1-4 mute a family (with Shift: its Sound, Synth or Sample);
        lower buttons 1-4 lock all its orbits, or free them if all are locked."""
        kind, n = action.split("_")
        family = int(n) - 1
        if not 0 <= family < FAMILIES:
            return
        name = FAMILY_NAMES[family]
        if kind == "mute" and self.shift:
            on = 1 - int(self.params.value(f"orbital.sound_{family + 1}"))
            self.host.set_from_screen(f"orbital.sound_{family + 1}", on)
            self.log(f"{name} plays its sample: {self.sounds[family].rel} (Samples page to change)."
                     if on else f"{name} plays its synth.")
        elif kind == "mute":
            if family in self.muted:
                self.muted.discard(family)
                self.log(f"{name} sounds again.")
            else:
                self.muted.add(family)
                self.log(f"{name} muted (it still moves).")
            for body in self.bodies.values():
                body.sent_at = 0.0
        else:
            bodies = [b for b in self.bodies.values() if b.family == family]
            if not bodies:
                self.log(f"No {name} objects in the space.")
                return
            lock = not all(b.locked for b in bodies)
            for b in bodies:
                self._lock(b, lock)
            self.log(f"{name} orbits {'locked' if lock else 'free again'}.")

    # Sounds from the sample library (OR-D) ---------------------------------------------

    sample_slots = dict(zip(SAMPLE_SLOTS, FAMILY_NAMES))

    def sample_choices(self) -> dict:
        return {s: sound.rel for s, sound in zip(SAMPLE_SLOTS, self.sounds)}

    def use_samples(self, choices: dict) -> None:
        for s, sound in zip(SAMPLE_SLOTS, self.sounds):
            sound.choose(str(choices.get(s) or sound.default))

    def choose_sample(self, slot: str, rel: str) -> None:
        if slot not in SAMPLE_SLOTS:
            return
        family = SAMPLE_SLOTS.index(slot)
        self.sounds[family].choose(rel)
        name = FAMILY_NAMES[family]
        if int(self.params.value(f"orbital.sound_{family + 1}")):
            self.log(f"{name} plays {rel}")
        else:
            self.log(f"{name} will play {rel} once its Sound is Sample "
                     "(Launch Control: Shift + its upper button).")

    def sample_focus(self) -> str:
        """The family the Samples page's "Use for" (and OK on the Launchpad) chooses a
        sound for (0.6.0a9, Roy): the family of the slot button pressed last (on any
        page), the object selected last, a family knob touched last or the voice button
        tapped on the Samples page."""
        return SAMPLE_SLOTS[self.sound_focus]

    def _focus_family(self, family: int) -> None:
        if 0 <= family < FAMILIES and family != self.sound_focus:
            self.sound_focus = family
            if self.nav_page() == "samples":
                self.log(f"Sounds now go to {FAMILY_NAMES[family]} "
                         f"(it plays {self.sounds[family].rel}).")

    def nav_page(self) -> str:
        nav = getattr(self.host, "nav", None)
        return getattr(nav, "page", "") or ""

    def set_sample_focus(self, slot: str) -> None:
        if slot in SAMPLE_SLOTS:
            self._focus_family(SAMPLE_SLOTS.index(slot))

    def step_sample_focus(self, step: int) -> None:
        self._focus_family((self.sound_focus + step) % FAMILIES)

    def sample_slot_in_use(self, slot: str) -> bool:
        return slot in SAMPLE_SLOTS and int(
            self.params.value(f"orbital.sound_{SAMPLE_SLOTS.index(slot) + 1}")) == 1

    def button_colour(self, action: str, colour: tuple) -> tuple:
        dim = tuple(c // 4 for c in colour)
        if action.startswith(("mute_", "lock_")):
            family = int(action.rsplit("_", 1)[1]) - 1
            if not 0 <= family < FAMILIES:
                return colour
            if action.startswith("mute_"):
                return dim if family in self.muted else colour
            bodies = [b for b in self.bodies.values() if b.family == family]
            return colour if bodies and all(b.locked for b in bodies) else dim
        if action == "shift":
            return colour if self.second_layer else dim
        if action == "clear":
            return colour if self.clearing else dim
        if action == "modifier":
            return colour if self.modifier else dim
        if action == "freeze":
            return colour if self.frozen else dim
        if action == "duplicate":
            return colour if self.duplicating else dim
        if action == "orbit_lock":
            body = self.bodies.get(self.selected) if self.selected is not None else None
            return colour if body is not None and body.locked else dim
        if action.startswith("slot_"):
            slot = int(action.rsplit("_", 1)[1]) - 1
            if not 0 <= slot < MAX_OBJECTS:
                return colour
            fam = tuple(c // 2 for c in FAMILY_COLOURS[slot // 2])
            if self.nav_page() == "samples":            # 0.6.0a9: the family sounds go to
                return fam if slot // 2 == self.sound_focus else tuple(c // 8 for c in fam)
            blink = (self.clock() * 3) % 1 < 0.5
            if slot == self.selected and slot in self.bodies:
                return (127, 127, 127) if blink else fam
            if slot == self.next_slot:
                return fam if blink else tuple(c // 6 for c in fam)
            return fam if slot in self.bodies else tuple(c // 6 for c in fam)
        if action == "quantise":
            on = int(self.params.value("orbital.quantise"))
            return colour if on else tuple(c // 4 for c in colour)
        return colour

    def handle_touch(self, name: str, value) -> None:
        """From the screen picture (OR-E): ("pad", (x, y, pressed)) like a pad at medium
        velocity; ("throw", (x0, y0, x1, y1)) in pads, a drag from an object; and the
        side buttons ("force", "clear", "freeze", "lock", "duplicate")."""
        if name == "pad":
            x, y, pressed = value
            if pressed and 0 <= int(x) < SIZE and 0 <= int(y) < SIZE:
                event = SimpleNamespace(kind="press", x=int(x), y=int(y), value=100, device="Screen")
                if self.force_armed:                    # Attractor button: like Shift
                    self.force_armed, held = False, self.modifier
                    self.modifier = True
                    try:
                        self.handle_pad(event)
                    finally:
                        self.modifier = held
                else:
                    self.handle_pad(event)
        elif name == "throw":
            self._throw(*(float(v) for v in value))
        elif name == "force":
            self.force_armed = not self.force_armed
            if self.force_armed:
                self.log("Tap empty space for an attractor, or an attractor to turn it into a repulsor.")
        elif name in ("clear", "freeze", "duplicate"):
            self.handle_button(name, True)
        elif name == "calm":
            self._calm_now()
        elif name == "link":                           # OR-I3: the chip arms linking
            self.link_armed = not self.link_armed
            self.link_from = None
            if self.link_armed:
                self.log("Tap two objects to link them (or unlink them if they are linked).")
        elif name == "touch":                          # OR-I2: the chip steps Touch
            self.host.set_from_screen("orbital.touch", (int(self.params.value("orbital.touch")) + 1) % len(TOUCH_NAMES))
        elif name == "lock":
            self.handle_button("orbit_lock", True)

    def _throw(self, x0: float, y0: float, x1: float, y1: float) -> None:
        near = [b for b in self.bodies.values() if math.hypot(b.x - x0, b.y - y0) < 1.0]
        if not near:
            return
        body = min(near, key=lambda b: math.hypot(b.x - x0, b.y - y0))
        vx, vy = (x1 - x0) * THROW_PER_PAD, (y1 - y0) * THROW_PER_PAD
        speed = math.hypot(vx, vy)
        if speed < 0.2:
            return
        k = min(1.0, MAX_SPEED / speed)
        if body.locked:
            self._lock(body, False)
        body.vx, body.vy = vx * k, vy * k
        body.near = 0.0
        self.selected = body.slot
        self.log(f"Object {body.slot + 1} thrown.")

    def device_disconnected(self, device: str) -> None:
        pass                                           # nothing is held

    # Lights and picture -------------------------------------------------------------

    def led_state(self, device: str, driver) -> dict:
        now = self.clock()
        dark = tuple(c // 2 for c in SPACE_COLOUR)
        cells = {(x, y): dark for y in range(SIZE) for x in range(SIZE)}
        glow = 0.75 + 0.25 * math.sin(now * 2 * math.pi * 0.25)
        swallow = max(0.0, 1 - (now - self.sun_flash) / ABSORB_GLOW_S)   # 0.6.0a6
        for pad in SUN_PADS:
            base = tuple(int(c * glow) // 2 for c in SUN_COLOUR)
            cells[pad] = tuple(int(a + (127 - a) * swallow) for a in base)
        for f in self.forces:                                # OR-C: attractors and repulsors
            pulse = 0.6 + 0.4 * math.sin(now * 2 * math.pi * 0.5)
            colour = REPEL_COLOUR if f.repel else FORCE_COLOUR
            cells[f.pad] = tuple(int(c * pulse) // 2 for c in colour)
        for body in self.bodies.values():                  # trails first, dim and fading
            colour = FAMILY_COLOURS[body.family]
            for tx, ty, t in body.trail:
                age = (now - t) / TRAIL_S
                if 0 <= age < 1:
                    pad = (min(SIZE - 1, max(0, int(tx))), min(SIZE - 1, max(0, int(ty))))
                    k = 0.35 * (1 - age)
                    old = cells[pad]
                    new = tuple(int(c * k) // 2 for c in colour)
                    cells[pad] = tuple(max(a, b) for a, b in zip(old, new))
        blink = (now * 3) % 1 < 0.5
        for body in self.bodies.values():
            k = 0.55 + 0.45 * min(1.0, body.speed() / 3.0)
            if body.slot == self.selected and blink:
                k = 1.0
                colour = (255, 255, 255)
            else:
                colour = FAMILY_COLOURS[body.family]
            if body.family in self.muted:                      # OR-D: muted, dim
                k *= 0.3
            cells[body.pad] = tuple(int(c * k) // 2 for c in colour)
        for pad, t in list(self.flashes.items()):           # OR-B: a note flashes white
            if now - t >= FLASH_S:
                del self.flashes[pad]
            elif now >= t:
                k = 1 - (now - t) / FLASH_S
                cells[pad] = tuple(int(a + (127 - a) * k) for a in cells[pad])
        return {driver.led_index("pad", x, y): rgb for (x, y), rgb in cells.items()}

    def _info(self) -> tuple:
        """Lines for the picture's side (OR-E)."""
        lines = [f"{len(self.bodies)} of {MAX_OBJECTS} objects"]
        if self.forces:
            n = sum(1 for f in self.forces if f.repel)
            lines.append(f"{len(self.forces) - n} attractor(s), {n} repulsor(s)")
        if self.frozen:
            lines.append("Frozen")
        if self.clock() < self._calm_until:
            lines.append("Calm")
        if self.links:
            lines.append(f"{len(self.links)} link(s)")
        if int(self.params.value("orbital.touch")):
            lines.append(f"Touch: {TOUCH_NAMES[int(self.params.value('orbital.touch'))]}")
        if int(self.params.value("orbital.chain_len")):
            lines.append(f"Chains up to {int(self.params.value('orbital.chain_len'))} links")
        if int(self.params.value("orbital.quantise")):
            lines.append(f"Quantise on, {self.params.value('orbital.tempo'):.0f} bpm")
        body = self.bodies.get(self.selected) if self.selected is not None else None
        if body is not None:
            fam = body.family
            sound = (self.sounds[fam].rel.rsplit("/", 1)[-1].rsplit(".", 1)[0]
                     if int(self.params.value(f"orbital.sound_{fam + 1}")) else "synth")
            lines += ["", f"Object {body.slot + 1}: {FAMILY_NAMES[fam]}",
                      f"Speed {body.speed():.1f} pads/s, {body.distance():.1f} from the sun",
                      f"Sound: {sound}"]
            if body.locked:
                lines.append("Orbit locked")
            if fam in self.muted:
                lines.append("Muted")
        return tuple(lines)

    def visual_state(self) -> dict:
        now = self.clock()
        return {
            "space": SIZE,
            "sun": SUN,
            "bodies": tuple((b.slot, b.family, round(b.x, 3), round(b.y, 3),
                             round(min(1.0, b.speed() / 3.0), 3), b.slot == self.selected)
                            for b in sorted(self.bodies.values(), key=lambda b: b.slot)),
            # 0.10.56a1: each body's velocity in pads/s (slot, vx, vy), so the visualiser can glide between samples
            "body_v": tuple((b.slot, round(b.vx, 3), round(b.vy, 3)) for b in sorted(self.bodies.values(), key=lambda b: b.slot)),
            "trails": tuple((b.family, tuple((round(x, 2), round(y, 2), round(now - t, 2))
                                             for x, y, t in b.trail if now - t < TRAIL_S))
                            for b in self.bodies.values()),
            "family_colours": FAMILY_COLOURS,
            "clearing": self.clearing,
            "forces": tuple((f.x, f.y, f.repel) for f in self.forces),        # OR-C
            "locked": tuple((b.slot, round(b.lock_r, 3)) for b in self.bodies.values() if b.locked),
            "frozen": self.frozen,
            # OR-E
            "passes": tuple((b.family, round(b.pass_at[0], 2), round(b.pass_at[1], 2),
                             round(now - b.pass_at[2], 2))
                            for b in self.bodies.values()
                            if b.pass_at is not None and now - b.pass_at[2] < PASS_MARK_S),
            "armed": self.force_armed,
            "links": tuple(((round(self.bodies[a].x, 3), round(self.bodies[a].y, 3)),
                            (round(self.bodies[b].x, 3), round(self.bodies[b].y, 3)))
                           for (a, b) in self.links if a in self.bodies and b in self.bodies),
            "link_armed": self.link_armed or self.link_from is not None,
            "touch": int(self.params.value("orbital.touch")),
            "chains": len(self._chains),
            "calm": self._calm > 0.02 or self.clock() < self._calm_until,
            "duplicating": self.duplicating,
            "info": self._info(),
            "flashes": tuple((x, y, round(now - t, 2)) for (x, y), t in self.flashes.items()
                             if 0 <= now - t < FLASH_S * 3),
        }
