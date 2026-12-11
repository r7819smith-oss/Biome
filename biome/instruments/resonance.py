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
from .mycelium_sound import KEY_NAMES, SCALE_NAMES, SCALES

BLOCKS = 4                       # objects per side
OBJECTS = BLOCKS * BLOCKS
SIZE = 8                         # pads per side
MATERIALS = ("Wood", "Glass", "Metal", "Membrane", "String", "Stone")
MATERIAL_COLOURS = ((205, 140, 70), (200, 235, 235), (140, 160, 210),     # 0-255
                    (215, 100, 110), (150, 205, 105), (165, 160, 150))
STRIKE_SOUND_DEFAULT = "Pulse.wav"   # RS-C: a library sound can strike the objects
STRIKE_SOUND_MAX_S = 60.0
EXCITER_NAMES = ("Click", "Sample")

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
        self.clearing = False                            # Clear pressed: the next pad damps
        self.material_armed = False                      # screen Material: the next tap changes it
        self.modifier = False                            # Shift (Pro MK3 top left) held
        self.muted: set = set()                          # materials muted (upper buttons)
        self._last: float | None = None
        self._strikes: collections.deque = collections.deque()
        # RS-B
        self.frozen = False                              # Freeze: everything rings until unfrozen
        self._queue: list = []                           # (time, object, velocity, hops) waiting
        self._sounded = [-1e9] * OBJECTS                 # when each object last sounded
        self._coupled_times: collections.deque = collections.deque()
        self.pulses: list = []                           # (from, to, start time) travelling energy
        self._held: dict = {}                            # (device, x, y) -> (object, time pressed)
        self.bow = [0.0] * OBJECTS                       # bowing level per object (0-1)
        self._rng = random.Random(11)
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
            Parameter("resonance.sample_level", "Sample heard in the strike", 0.0, 1.0, 0.7),
            Parameter("resonance.sample_length", "Sample slice length", 0.03, 1.5, 0.3, curve="exp",
                      unit="s"),
            Parameter("resonance.sample_start", "Sample slice start (random variation moves it)",
                      0.0, 1.0, 0.0),
            Parameter("resonance.exciter", "Strike with (Sample: choose it on the Samples page)", 0, 1, 0,
                      step=1, labels=EXCITER_NAMES),
            Parameter("resonance.input", "Live input: rings objects that sound", 0, 1, 0, step=1,
                      labels=("Off", "On")),
            Parameter("resonance.input_strike", "Input strikes the selected object", 0, 1, 0, step=1,
                      labels=("Off", "On")),
            Parameter("resonance.input_sensitivity", "Input strike sensitivity (higher: fainter sounds strike)",
                      0.0, 1.0, 0.4),
            Parameter("resonance.input_level", "Live input level", 0.0, 1.0, 0.3),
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
                ("Sources", None, ("resonance.exciter", "resonance.input", "resonance.input_strike",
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

    def deactivate(self) -> None:
        self.release_all()
        self.clearing = self.material_armed = self.modifier = self.frozen = False
        self._queue.clear()
        self._held.clear()
        self.pulses.clear()

    def release_all(self) -> None:
        for obj in range(OBJECTS):
            self._stop(obj, 0.4)
            self.energy[obj] = 0.0
            self.bow[obj] = 0.0
        self._queue.clear()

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
        self._run_queue(now)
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
        material = self.materials[obj]
        bx = obj % BLOCKS
        loud = 0.12 + 0.88 * velocity ** 1.6
        energy = 0.5 + v("resonance.energy")                 # Global energy: x0.5 to x1.5
        freq = self.hz(obj)
        spread = v("resonance.random")
        if spread > 0:                                       # Random variation
            freq *= 2 ** (self._rng.uniform(-1, 1) * spread * 15 / 1200)
            place = min(1.0, max(0.0, place + self._rng.uniform(-1, 1) * spread * 0.25))
            loud *= 1 + self._rng.uniform(-1, 1) * spread * 0.3
        return {"freq": freq,
                "amp": min(0.25, STRIKE_AMP * energy * v(f"resonance.level_{material + 1}") * loud),
                "pan": ((bx / (BLOCKS - 1)) * 2 - 1) * v("resonance.space"),
                "material": material, "place": place,
                "decay": 0.25 * 16 ** v("resonance.ring"),
                "bright": v("resonance.bright"), "damping": v("resonance.damping"),
                "hard": v("resonance.excitation") * (0.6 + 0.4 * velocity),
                "stiff": v("resonance.stiffness"), "harm": v("resonance.harmonic"),
                "noise": v("resonance.noise"), "mod": v("resonance.modulation"),
                "hold": 1.0 if self.frozen else 0.0, "in_amt": self.input_amount()}

    def input_amount(self) -> float:
        v = self.params.value
        return v("resonance.input_level") if int(v("resonance.input")) else 0.0

    def _voice(self, args: dict) -> tuple:
        """The synth that strikes: with Strike with = Sample, a slice of the chosen library
        sound once it is loaded (until then, or if it cannot be, the click)."""
        if int(self.params.value("resonance.exciter")):
            buf = self.sound.buffer()
            if buf is not None:
                v = self.params.value
                start = v("resonance.sample_start") + self._rng.uniform(-1, 1) * v("resonance.random") * 0.5
                return "biome_res_modal_s", dict(args, buf=buf, start=start % 1.0,
                                                 slen=v("resonance.sample_length"),
                                                 dry=v("resonance.sample_level"))
        return "biome_res_modal", args

    def strike(self, obj: int, place: float, velocity: float, pad: tuple | None = None,
               hops: int = 0) -> bool:
        """Strike an object (velocity 0-1). `hops` > 0: a sympathetic strike passed on from
        a neighbour (RS-B). Returns False if it made no sound (muted, or too many a
        second)."""
        now = self.clock()
        material = self.materials[obj]
        if hops == 0:
            self.selected = obj
        if material in self.muted:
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
        ring = MATERIAL_RING_S[material] * args["decay"] * (1 - 0.85 * args["damping"])
        self.energy[obj] = max(self.energy[obj] * 0.5, 0.35 + 0.65 * velocity)
        self._tau[obj] = max(0.15, ring * 0.45)
        self.bow[obj] = 0.0
        if hops == 0:
            self._pass_on(obj, velocity, 1, now)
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
            if self.strike(obj, 0.5, min(1.0, 0.25 + level * 3.0)):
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
        material = self.materials[obj]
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
        return {o for o in range(OBJECTS) if self.materials[o] in self.muted}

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
        self.materials[obj] = (self.materials[obj] + 1) % len(MATERIALS)
        self.selected = obj
        self.log(f"Object {obj + 1} is now {MATERIALS[self.materials[obj]]}.")

    def parameter_changed(self, pid: str) -> None:
        if pid in ("resonance.input", "resonance.input_level"):
            amount = self.input_amount()
            e = self.engine
            for node in self.nodes:
                if node is not None and e is not None and hasattr(e, "synth_set"):
                    e.synth_set(node, {"in_amt": amount})

    # Sounds from the sample library (RS-C) -----------------------------------------------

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
            self.log(f"Objects will be struck with {rel} once Strike with is Sample "
                     "(Launch Control: lower button 2).")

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
        if action == "modifier":
            self.modifier = pressed
        elif action == "clear" and pressed:
            self.clearing = not self.clearing
        elif action == "freeze" and pressed:
            self.set_frozen(not self.frozen)
        elif action == "input" and pressed:
            on = 1 - int(self.params.value("resonance.input"))
            self.host.set_from_screen("resonance.input", on)
            self.log("Live input on: ringing and frozen objects sing along with the input. Use "
                     "headphones, or keep the input away from the speakers (feedback)." if on
                     else "Live input off.")
        elif action == "input_strike" and pressed:
            on = 1 - int(self.params.value("resonance.input_strike"))
            self.host.set_from_screen("resonance.input_strike", on)
            self.log("Input strikes the selected object: a clap or sudden sound strikes it (tap a pad "
                     "to choose which). Use headphones, or keep the input away from the speakers."
                     if on else "Input strikes off.")
        elif action == "exciter" and pressed:
            on = 1 - int(self.params.value("resonance.exciter"))
            self.host.set_from_screen("resonance.exciter", on)
            self.log(f"Objects are struck with a slice of {self.sound.rel}. To change it: Samples "
                     "page, tap a sound, then Use for Strike." if on
                     else "Objects are struck with a click.")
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
        if action == "clear":
            return colour if self.clearing else dim
        if action == "freeze":
            return colour if self.frozen else dim
        if action == "input":
            return colour if int(self.params.value("resonance.input")) else dim
        if action == "input_strike":
            return colour if int(self.params.value("resonance.input_strike")) else dim
        if action == "exciter":
            return colour if int(self.params.value("resonance.exciter")) else dim
        if action.startswith("mute_"):
            m = int(action.rsplit("_", 1)[1]) - 1
            if 0 <= m < len(MATERIALS):
                return dim if m in self.muted else tuple(c // 2 for c in MATERIAL_COLOURS[m])
        return colour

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

    def device_disconnected(self, device: str) -> None:
        self.modifier = False
        for key in [k for k in self._held if k[0] == device]:
            self.release_pad(*key)

    # State (scenes) -----------------------------------------------------------------

    def save_state(self) -> dict:
        return {"materials": list(self.materials)}

    def restore_state(self, state: dict) -> None:
        mats = state.get("materials") if isinstance(state, dict) else None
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
                colour = MATERIAL_COLOURS[self.materials[obj]]
                k = 0.14 + 0.1 * place_of_pad(x, y) + 0.7 * min(1.0, self.energy[obj])
                if self.materials[obj] in self.muted:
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

    def _info(self) -> tuple:
        lines = [f"{self.sounding} of {OBJECTS} objects ringing"]
        lines.append("Struck with: " + (f"sample {self.sound.rel.rsplit('/', 1)[-1].rsplit('.', 1)[0]} "
                                        "(change: Samples page)" if int(self.params.value("resonance.exciter"))
                                        else "click (Sample: see Samples page)"))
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
            lines += ["", f"Object {o + 1}: {MATERIALS[self.materials[o]]}",
                      f"Pitch {self.hz(o):.0f} Hz"]
        return tuple(lines)

    def visual_state(self) -> dict:
        now = self.clock()
        return {
            "sculpt": BLOCKS,
            "nodes": tuple((o, o % BLOCKS, o // BLOCKS, self.materials[o],
                            round(self.energy[o], 3), o == self.selected) for o in range(OBJECTS)),
            "colours": MATERIAL_COLOURS,
            "muted": tuple(sorted(self.muted)),
            "damp": self.clearing,
            "frozen": self.frozen,
            "pulses": tuple((a, b, round(min(1.0, (now - t) / PULSE_S), 3)) for a, b, t in self.pulses),
            "material": self.material_armed or self.modifier,
            "info": self._info(),
            "flashes": tuple((x, y, round(now - t, 2)) for (x, y), t in self.flashes.items()
                             if 0 <= now - t < FLASH_S * 3),
        }
