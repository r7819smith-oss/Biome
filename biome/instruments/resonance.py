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

Pads: a pad strikes its object. Shift (Pro MK3 top left) + a pad changes that object's
material (Wood, Glass, Metal, Wood...). Clear (Pro MK3 left column), then a pad, damps
that object: it stops ringing at once. On the screen the side buttons Material and Damp
do the same for the next tap.

Launch Control XL 3: strips 1-4 top Tension (pitch, plus or minus a fifth), Damping,
Stiffness, Excitation; bottom Brightness, Ring (how long objects ring), Harmonicity,
Noise. Strip 6 Delay time, Delay feedback, and bottom Spatial spread; strip 7 Reverb size.
Faders 1-3 the Wood, Glass and Metal levels; 6 the delay, 7 the reverb. Upper buttons 1-3
mute a material.

Coupling between objects, bowing with pressure, Freeze, external audio and Rhythm mode
come in the next milestones (RS-B to RS-E). Every strike is a control message to the audio
server (AD-3): the simulation here is only the objects' energy for the lights.
"""

from __future__ import annotations

import collections
import math
from types import SimpleNamespace

from ..core.parameters import Parameter
from .base import Instrument
from .mycelium_sound import KEY_NAMES, SCALE_NAMES, SCALES

BLOCKS = 4                       # objects per side
OBJECTS = BLOCKS * BLOCKS
SIZE = 8                         # pads per side
MATERIALS = ("Wood", "Glass", "Metal")
MATERIAL_COLOURS = ((205, 140, 70), (200, 235, 235), (140, 160, 210))     # 0-255
#: Starting material of each row of objects, top to bottom (the lowest notes are wood).
ROW_MATERIALS = (1, 2, 0, 0)
ROOT_MIDI = 36                   # C2 plus Key: the bottom-left object
#: Place of a strike (0 near the centre, 1 near the edge) for the pad within its block:
#: [row in block, column in block] with row 0 on top.
PLACES = ((0.65, 0.9), (0.1, 0.35))
STRIKE_AMP = 0.2                 # an object's level at full fader and full velocity
MATERIAL_RING_S = (0.5, 3.0, 5.0)  # first-mode ring time at Ring 0.5 (as the SynthDef)
MAX_STRIKES_PER_S = 24           # a bound on the control messages and voices
FLASH_S = 0.15                   # a pad flashes white this long when struck
DAMP_RELEASE_S = 0.12
RETRIGGER_RELEASE_S = 0.06       # an object struck again fades its last ring this fast
MIN_ENERGY = 0.04                # below this an object is quiet for the lights and count
TENSION_SEMITONES = 7.0          # Tension at its ends: a fifth down or up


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
        self.strikes_played = 0
        self.strikes_dropped = 0

    # Description --------------------------------------------------------------

    @classmethod
    def parameters(cls) -> list:
        return [
            Parameter("resonance.tension", "Tension", 0.0, 1.0, 0.5),
            Parameter("resonance.damping", "Damping", 0.0, 1.0, 0.3),
            Parameter("resonance.stiffness", "Stiffness", 0.0, 1.0, 0.3),
            Parameter("resonance.excitation", "Excitation", 0.0, 1.0, 0.6),
            Parameter("resonance.bright", "Brightness", 0.0, 1.0, 0.5),
            Parameter("resonance.ring", "Ring", 0.0, 1.0, 0.5),
            Parameter("resonance.harmonic", "Harmonicity", 0.0, 1.0, 0.0),
            Parameter("resonance.noise", "Noise", 0.0, 1.0, 0.2),
            Parameter("resonance.space", "Spatial spread", 0.0, 1.0, 0.6),
            Parameter("resonance.level_1", "Wood level", 0.0, 1.0, 0.8),
            Parameter("resonance.level_2", "Glass level", 0.0, 1.0, 0.8),
            Parameter("resonance.level_3", "Metal level", 0.0, 1.0, 0.8),
            Parameter("resonance.key", "Key", 0, 11, 9, step=1, labels=KEY_NAMES),
            Parameter("resonance.scale", "Scale", 0, len(SCALE_NAMES) - 1, 0, step=1,
                      labels=SCALE_NAMES),
        ]

    @classmethod
    def describe_controls(cls, mapping: dict) -> str:
        return ("RESONANCE: a sculpture of sixteen objects, each a block of four pads. Press a "
                "pad to strike its object (lower pads near the centre: warm; upper pads near "
                "the edge: bright; harder is louder). Shift + a pad changes the object's "
                "material (Wood, Glass, Metal). Clear and then a pad damps it.")

    def control_groups(self) -> tuple:
        return (("Sculpture", None, ("resonance.tension", "resonance.damping", "resonance.stiffness",
                                     "resonance.harmonic", "resonance.bright", "resonance.ring")),
                ("Strike", None, ("resonance.excitation", "resonance.noise", "resonance.space",
                                  "resonance.key", "resonance.scale")),
                ("Materials", None, ("resonance.level_1", "resonance.level_2", "resonance.level_3",
                                     "fx.reverb", "fx.reverb_size", "fx.delay", "fx.delay_time",
                                     "fx.delay_feedback", "master.volume")))

    # Life cycle ---------------------------------------------------------------

    def activate(self) -> None:
        self._last = None

    def deactivate(self) -> None:
        self.release_all()
        self.clearing = self.material_armed = self.modifier = False

    def release_all(self) -> None:
        for obj in range(OBJECTS):
            self._stop(obj, 0.4)
            self.energy[obj] = 0.0

    def release_resources(self) -> None:
        e = self.engine
        for obj, node in enumerate(self.nodes):
            if node is not None and e is not None and hasattr(e, "synth_kill"):
                e.synth_kill(node, 0.1)
            self.nodes[obj] = None

    def engine_replaced(self) -> None:
        self.nodes = [None] * OBJECTS

    @property
    def sounding(self) -> int:
        return sum(1 for v in self.energy if v > MIN_ENERGY)

    def update(self, now: float) -> None:
        if self._last is None:
            self._last = now
            return
        dt = min(0.1, max(0.0, now - self._last))
        self._last = now
        for obj in range(OBJECTS):
            if self.energy[obj] > 0.0:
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
        return {"freq": self.hz(obj),
                "amp": STRIKE_AMP * v(f"resonance.level_{material + 1}") * loud,
                "pan": ((bx / (BLOCKS - 1)) * 2 - 1) * v("resonance.space"),
                "material": material, "place": place,
                "decay": 0.25 * 16 ** v("resonance.ring"),
                "bright": v("resonance.bright"), "damping": v("resonance.damping"),
                "hard": v("resonance.excitation") * (0.6 + 0.4 * velocity),
                "stiff": v("resonance.stiffness"), "harm": v("resonance.harmonic"),
                "noise": v("resonance.noise")}

    def strike(self, obj: int, place: float, velocity: float, pad: tuple | None = None) -> bool:
        """Strike an object (velocity 0-1). Returns False if it made no sound (muted, or
        too many strikes a second)."""
        now = self.clock()
        material = self.materials[obj]
        self.selected = obj
        if material in self.muted:
            return False
        while self._strikes and now - self._strikes[0] > 1.0:
            self._strikes.popleft()
        if len(self._strikes) >= MAX_STRIKES_PER_S:
            self.strikes_dropped += 1
            return False
        self._strikes.append(now)
        args = self.strike_args(obj, place, velocity)
        if args["amp"] <= 0:
            return False
        self.strikes_played += 1
        if pad is not None:
            self.flashes[pad] = now
        ring = MATERIAL_RING_S[material] * args["decay"] * (1 - 0.85 * args["damping"])
        self.energy[obj] = max(self.energy[obj] * 0.5, 0.35 + 0.65 * velocity)
        self._tau[obj] = max(0.15, ring * 0.45)
        e = self.engine
        if e is None or not hasattr(e, "synth_on"):
            return True
        self._stop(obj, RETRIGGER_RELEASE_S)
        self.nodes[obj] = e.synth_on("biome_res_modal", dict(args, release=DAMP_RELEASE_S))
        return True

    def damp(self, obj: int) -> None:
        self._stop(obj, DAMP_RELEASE_S)
        self.energy[obj] = 0.0
        self.selected = obj
        self.log(f"Object {obj + 1} damped.")

    def cycle_material(self, obj: int) -> None:
        self.materials[obj] = (self.materials[obj] + 1) % len(MATERIALS)
        self.selected = obj
        self.log(f"Object {obj + 1} is now {MATERIALS[self.materials[obj]]}.")

    # Pads -----------------------------------------------------------------------

    def handle_pad(self, event) -> None:
        if event.kind != "press" or event.x is None or event.y is None:
            return
        x, y = int(event.x), int(event.y)
        if not (0 <= x < SIZE and 0 <= y < SIZE):
            return
        obj = object_of_pad(x, y)
        if self.clearing:
            self.clearing = False
            self.damp(obj)
        elif self.modifier or self.material_armed:
            self.material_armed = False
            self.cycle_material(obj)
        else:
            self.strike(obj, place_of_pad(x, y), max(1, min(127, int(event.value or 100))) / 127,
                        pad=(x, y))

    def handle_button(self, action: str, pressed: bool) -> None:
        if action == "modifier":
            self.modifier = pressed
        elif action == "clear" and pressed:
            self.clearing = not self.clearing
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
            if pressed:
                self.handle_pad(SimpleNamespace(kind="press", x=int(x), y=int(y), value=100,
                                                device="Screen"))
        elif name == "material":
            self.material_armed = not self.material_armed
            self.clearing = False
        elif name == "damp":
            self.clearing = not self.clearing
            self.material_armed = False

    def device_disconnected(self, device: str) -> None:
        self.modifier = False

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
        if self.clearing:
            lines.append("Damp: tap an object")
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
            "material": self.material_armed or self.modifier,
            "info": self._info(),
            "flashes": tuple((x, y, round(now - t, 2)) for (x, y), t in self.flashes.items()
                             if 0 <= now - t < FLASH_S * 3),
        }
