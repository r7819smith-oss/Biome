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
flashes white where a note plays. Attractors, repulsors and pressure come in OR-C.

Pads (single presses, Roy's preference):
- an empty pad: a new object there, already orbiting the sun (harder = faster, wider);
- an object's pad: selects it (it blinks);
- Clear (Pro MK3 left column), then a pad: removes the object there;
- Quantise (Pro MK3 left column) turns Quantise on and off; the Launch Control's track
  left/right buttons step the Tempo (1 bpm, or 10 with Shift held).

The four families (objects 1-2, 3-4, 5-6, 7-8) have their colours, knobs and faders:
strips 1-4 top Mass (register), middle Energy (how fast they move), bottom Brightness;
faders 1-4 their levels. Strip 5 Gravity and Friction (fader 5: collision note level),
6 delay, 7 reverb, 8 Simulation speed, Global activity and Release.

The simulation runs on the control thread (AD-3), in grid units (a pad is 1), with a
fixed small step. Only control messages go to the audio server.
"""

from __future__ import annotations

import collections
import math
from dataclasses import dataclass, field
from types import SimpleNamespace

from ..core.parameters import Parameter
from .base import Instrument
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
KIND_GAIN = {"pass": 1.0, "orbit": 0.55, "collision": 1.4, "absorb": 0.7}
# 0.6.0a6 (Roy): objects that settle at the sun are absorbed after a while, freeing their slot
ABSORB_R = 1.0                 # pads from the sun's centre: "at the sun" (the four sun pads)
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
    id = "orbital"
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
        self.flashes: dict = {}                       # pad -> time it flashed
        self.shift = False
        self.notes_played = 0
        self.notes_dropped = 0
        self.absorbed = 0
        self.sun_flash = -1e9

    # Description --------------------------------------------------------------

    @classmethod
    def parameters(cls) -> list:
        out = []
        for n in range(1, FAMILIES + 1):
            name = FAMILY_NAMES[n - 1]
            out += [Parameter(f"orbital.mass_{n}", f"{name} mass", 0.0, 1.0, 0.5),
                    Parameter(f"orbital.energy_{n}", f"{name} energy", 0.25, 2.0, 1.0, curve="exp"),
                    Parameter(f"orbital.bright_{n}", f"{name} brightness", 0.0, 1.0, 0.5),
                    Parameter(f"orbital.level_{n}", f"{name} level", 0.0, 1.0, 0.8)]
        return out + [
            Parameter("orbital.gravity", "Gravity", 0.25, 3.0, 1.0, curve="exp"),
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
        ]

    @classmethod
    def describe_controls(cls, mapping: dict) -> str:
        return ("ORBITAL: the pads are the space, with a sun in the middle. Press an empty "
                "pad to add an object (it starts orbiting), press an object to select it, "
                "Clear and then a pad to remove one. Objects play notes when they pass "
                "closest to the sun, complete an orbit or collide; Quantise snaps them "
                "to the Tempo.")

    def control_groups(self) -> tuple:
        groups = [("Space", None, ("orbital.gravity", "orbital.friction", "orbital.sim_speed",
                                   "orbital.release", "orbital.absorb", "fx.reverb", "fx.reverb_size",
                                   "fx.delay", "fx.delay_time", "fx.delay_feedback",
                                   "master.volume")),
                  ("Notes", None, ("orbital.key", "orbital.scale", "orbital.activity",
                                   "orbital.collision", "orbital.hum", "orbital.quantise",
                                   "orbital.tempo"))]
        for n in range(1, FAMILIES + 1):
            groups.append((FAMILY_NAMES[n - 1], FAMILY_COLOURS[n - 1],
                           tuple(f"orbital.{k}_{n}" for k in ("mass", "energy", "bright", "level"))))
        return tuple(groups)

    def control_species(self, pid: str) -> int | None:
        tail = pid.rsplit("_", 1)[-1]
        return int(tail) - 1 if pid.startswith("orbital.") and tail.isdigit() else None

    # Life cycle ---------------------------------------------------------------

    def activate(self) -> None:
        self._last = None

    def deactivate(self) -> None:
        self.release_all()
        self.clearing = False
        self._events.clear()

    def release_all(self) -> None:
        for slot in list(self.bodies):
            self._remove(slot)

    def release_resources(self) -> None:
        for body in self.bodies.values():
            if body.node is not None and self.engine is not None:
                self.engine.synth_kill(body.node, 0.1)
                body.node = None
        self.bodies.clear()

    def engine_replaced(self) -> None:
        for body in self.bodies.values():
            body.node = None                          # update() starts them again
            body.sent = {}

    @property
    def sounding(self) -> int:
        return len(self.bodies)

    # The physics --------------------------------------------------------------

    def update(self, now: float) -> None:
        if self._last is None:
            self._last = now
            return
        dt = min(MAX_DT, max(0.0, now - self._last))
        self._last = now
        if self.bodies:
            self._acc += dt * self.params.value("orbital.sim_speed")
            while self._acc >= STEP_S:
                self._acc -= STEP_S
                self._step(STEP_S)
            if now - self._trail_at >= TRAIL_EVERY_S:
                self._trail_at = now
                for body in self.bodies.values():
                    body.trail.append((body.x, body.y, now))
        self._notes(now)
        self._send(now)

    def _step(self, h: float) -> None:
        gm = GM * self.params.value("orbital.gravity")
        friction = self.params.value("orbital.friction")
        for body in self.bodies.values():
            hb = h * self.params.value(f"orbital.energy_{body.family + 1}")
            dx, dy = SUN[0] - body.x, SUN[1] - body.y
            r2 = dx * dx + dy * dy + SOFTEN * SOFTEN
            a = gm / (r2 * math.sqrt(r2))
            body.vx += dx * a * hb
            body.vy += dy * a * hb
            if friction:
                k = max(0.0, 1.0 - friction * 0.5 * hb)
                body.vx *= k
                body.vy *= k
            body.x += body.vx * hb
            body.y += body.vy * hb
            self._edges(body)
            self._watch(body)
            if body.distance() < ABSORB_R:
                body.near += h
            else:
                body.near = max(0.0, body.near - ABSORB_LEAVE * h)
        self._collisions()
        limit = self.params.value("orbital.absorb")
        for body in [b for b in self.bodies.values() if b.near >= limit]:
            self._absorb(body)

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
        angle = math.atan2(dy, dx)
        if body.angle is not None:
            body.turned += (angle - body.angle + math.pi) % (2 * math.pi) - math.pi
            if abs(body.turned) >= 2 * math.pi:
                body.turned -= math.copysign(2 * math.pi, body.turned)
                self._events.append((body.slot, "orbit"))
        body.angle = angle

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
                # equal masses: swap the speed along the line between them, losing a little
                impulse = closing * (1 + BOUNCE) / 2
                a.vx -= impulse * nx
                a.vy -= impulse * ny
                b.vx += impulse * nx
                b.vy += impulse * ny
                push = (COLLIDE_R - d) / 2
                a.x, a.y = a.x - nx * push, a.y - ny * push
                b.x, b.y = b.x + nx * push, b.y + ny * push
                key = (min(a.slot, b.slot), max(a.slot, b.slot))
                now = self.clock()
                if closing >= COLLIDE_SOFT and now - self._collided.get(key, -1e9) >= COLLIDE_AGAIN_S:
                    self._collided[key] = now
                    self._events.append((a.slot, "collision"))
                    self._events.append((b.slot, "collision"))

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

    def note_args(self, body: Body, kind: str) -> dict:
        n = body.family + 1
        v = self.params.value
        mass = v(f"orbital.mass_{n}")
        octave = round((0.5 - mass) * 2)                     # heavier: lower
        if kind == "absorb":                                 # soft and low, an octave down
            degree, octave = 0, octave - 1
        elif kind == "orbit":
            degree = 0                                       # the orbit's "downbeat"
        else:                                                # closer to the sun: higher
            degree = round(max(0.0, min(1.0, (5.0 - body.distance()) / 4.4)) * 7)
        freq = scale_hz(body.family, degree, int(v("orbital.key")), int(v("orbital.scale")), octave)
        speed = min(1.0, body.speed() / 3.0)
        gain = KIND_GAIN[kind] * (v("orbital.collision") if kind == "collision" else 1.0)
        return {"freq": freq,
                "amp": min(0.25, NOTE_AMP[body.family] * v(f"orbital.level_{n}") * gain),
                "pan": (body.x / SIZE) * 2 - 1,
                "bright": (0.15 if kind == "absorb" else
                           min(1.0, 0.7 * v(f"orbital.bright_{n}") + 0.3 * speed)),
                "decay": FAMILY_DECAY[body.family] * (0.5 + mass) * (2.0 if kind == "absorb" else 1.0)}

    def _quantise_delay(self, now: float) -> float:
        if not int(self.params.value("orbital.quantise")):
            return 0.0
        grid = 60.0 / self.params.value("orbital.tempo") / QUANTISE_DIVISION
        wait = (-now) % grid
        return 0.0 if wait < 0.002 else wait

    def _play(self, body: Body, kind: str, now: float) -> None:
        args = self.note_args(body, kind)
        if args["amp"] <= 0:
            return
        self.notes_played += 1
        self.flashes[body.pad] = now
        self._ringing.append(now + args["decay"])
        e = self.engine
        if e is None or not hasattr(e, "synth_on"):
            return
        at = self._quantise_delay(now)
        voice = FAMILY_VOICE[body.family]
        if at:
            e.synth_on(voice, args, at=at)
        else:
            e.synth_on(voice, args)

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
        return {"freq": freq, "amp": amp, "pan": (body.x / SIZE) * 2 - 1,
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

    def handle_pad(self, event) -> None:
        if event.kind != "press" or event.x is None or event.y is None:
            return
        x, y = int(event.x), int(event.y)
        body = self._body_at(x, y)
        if self.clearing:
            self.clearing = False
            if body is not None:
                self._remove(body.slot)
                self.log(f"Object {body.slot + 1} removed.")
            return
        if body is not None:
            self.selected = body.slot
            return
        if (x, y) in SUN_PADS:
            self.log("That is the sun: place objects around it.")
            return
        self._place(x, y, max(1, int(event.value or 100)))

    def _place(self, x: int, y: int, velocity: int) -> None:
        slot = next((s for s in range(MAX_OBJECTS) if s not in self.bodies), None)
        if slot is None:
            self.log("All eight objects are in the space: Clear one first.")
            return
        px, py = x + 0.5, y + 0.5
        dx, dy = px - SUN[0], py - SUN[1]
        r = math.hypot(dx, dy)
        gm = GM * self.params.value("orbital.gravity")
        v = math.sqrt(gm / max(r, SUN_RADIUS)) * (0.8 + 0.4 * velocity / 127)   # harder: faster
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

    def handle_button(self, action: str, pressed: bool) -> None:
        if action == "shift":
            self.shift = pressed
        elif action == "clear" and pressed:
            self.clearing = not self.clearing          # press again to cancel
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

    def button_colour(self, action: str, colour: tuple) -> tuple:
        if action == "clear":
            return colour if self.clearing else tuple(c // 4 for c in colour)
        if action == "quantise":
            on = int(self.params.value("orbital.quantise"))
            return colour if on else tuple(c // 4 for c in colour)
        return colour

    def handle_touch(self, name: str, value) -> None:
        if name == "pad":
            x, y, pressed = value
            if pressed and 0 <= int(x) < SIZE and 0 <= int(y) < SIZE:
                self.handle_pad(SimpleNamespace(kind="press", x=int(x), y=int(y), value=100))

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
            cells[body.pad] = tuple(int(c * k) // 2 for c in colour)
        for pad, t in list(self.flashes.items()):           # OR-B: a note flashes white
            if now - t >= FLASH_S:
                del self.flashes[pad]
            elif now >= t:
                k = 1 - (now - t) / FLASH_S
                cells[pad] = tuple(int(a + (127 - a) * k) for a in cells[pad])
        return {driver.led_index("pad", x, y): rgb for (x, y), rgb in cells.items()}

    def visual_state(self) -> dict:
        now = self.clock()
        return {
            "space": SIZE,
            "sun": SUN,
            "bodies": tuple((b.slot, b.family, round(b.x, 3), round(b.y, 3),
                             round(min(1.0, b.speed() / 3.0), 3), b.slot == self.selected)
                            for b in sorted(self.bodies.values(), key=lambda b: b.slot)),
            "trails": tuple((b.family, tuple((round(x, 2), round(y, 2), round(now - t, 2))
                                             for x, y, t in b.trail if now - t < TRAIL_S))
                            for b in self.bodies.values()),
            "family_colours": FAMILY_COLOURS,
            "clearing": self.clearing,
            "flashes": tuple((x, y, round(now - t, 2)) for (x, y), t in self.flashes.items()
                             if 0 <= now - t < FLASH_S * 3),
        }
