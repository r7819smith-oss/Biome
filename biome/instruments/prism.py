"""PRISM (Stage 6, DESIGN_SPEC §7.4; plan "PRISM: build proposal", approved by Roy 2026-12-12).
PR-A: separation.

A lens that splits a sound into eight frequency bands and lets you handle each one on its
own. In PR-A you can hear the bands apart and put them back together: each band has a
level, a mute, a solo and a place in the stereo picture, and the whole spectrum can be
moved up or down an octave. The processing of each band (freeze, stretch, pitch, smear,
pulse, scatter, regenerate) comes in the next milestones.

Sources (each its own switch, so they can be combined; Roy 2026-12-12: "the option to run
it on a line in as well or instead of the instruments"):
- Sound: a looped sound from the sample library (the Samples page, "Use for Source").
- Line in: BIOME's live input. OFF whenever BIOME starts. A microphone near the speakers
  can feed back, so the screen says so each time it is switched on; the output is limited.
- Instrument (PR-D): the instrument kept playing in the background. The SynthDef already
  has the switch; it is not offered until PR-D.

Bands (provisional, as the spec): 20-80, 80-160, 160-320, 320-640, 640-1250, 1250-2500,
2500-5000, 5000-20000 Hz. The audio is all in `biome_prism` (sc/synthdefs): Linkwitz-Riley
crossovers that add back to the source when every band is at full level. Python only sends
levels, positions and switches (AD-3).

Launchpad Pro MK3: rows are bands (the top row is the highest), each row a bar of light
that follows that band's output. The left pad of a row (Original, in the spec's layout) is
Solo while held: press it and you hear that band alone. The other columns are the
operations that arrive in PR-B and PR-C. The row under the grid (track_select_1-8) mutes
bands 1-8. Clear (left_3) brings every band back (unmuted, no solo, centred).
Launch Control XL 3: faders 1-7 the levels of bands 1-7 (fader 8 stays master volume); strip 8
top knob band 8's level; bottom knobs the bands' stereo positions; top knobs 1-4 Source
level, Output level, Band shift, Sound speed; upper buttons 1-8 mute bands; lower 1 Sound on/off,
lower 2 Line in on/off, lower 3 Clear.
"""

from __future__ import annotations

import time
from types import SimpleNamespace

from ..core.parameters import Parameter
from .base import Instrument
from .mycelium_grains import GrainSound

BANDS = 8
SIZE = 8
BAND_NAMES = ("20-80 Hz", "80-160 Hz", "160-320 Hz", "320-640 Hz", "640 Hz-1.25 kHz",
              "1.25-2.5 kHz", "2.5-5 kHz", "5-20 kHz")
BAND_EDGES = (20.0, 80.0, 160.0, 320.0, 640.0, 1250.0, 2500.0, 5000.0, 20000.0)
#: Low to high, violet through the spectrum (spec §8: "violet and spectral colours"), 0-255.
BAND_COLOURS = ((150, 70, 215), (85, 100, 235), (60, 170, 235), (55, 210, 170),
                (160, 220, 70), (240, 195, 60), (240, 125, 70), (245, 150, 195))
SOURCE_SOUND_DEFAULT = "Pluck rain.wav"
SOURCE_SOUND_MAX_S = 120.0
LEVEL_TAPER = 2.0               # a band's level 0-1 reaches the synth as level ** 2
ATTACK_S = 0.5
RELEASE_S = 0.6
FEEDBACK_WARNING = ("Line in is on. Use headphones, or keep the input away from the speakers: "
                    "a microphone near them can feed back. PRISM's output is limited, but turn "
                    "Source level down first.")
METER_STALE_S = 0.6             # without fresh meter replies the picture settles to silence
SYNTH_KEYS = ("s_sample", "s_live", "s_lens", "buf", "rate", "in_level", "amp", "shift")


def band_of_row(y: int) -> int:
    """The band (0 lowest) a Launchpad row shows: the top row is the highest."""
    return BANDS - 1 - y


def crossovers(shift: float) -> tuple:
    """The seven crossover frequencies for a Band shift position 0-1 (0.5 as the spec)."""
    mult = 2 ** ((shift - 0.5) * 2)
    return tuple(min(18000.0, max(30.0, f * mult)) for f in BAND_EDGES[1:-1])


class Prism(Instrument):
    id = "prism"
    name = "PRISM"
    concept = "Sound decomposition"
    palette = ((128, 80, 200), (200, 150, 230))             # violet, spectral (spec §8)
    sounding_word = "band"
    effects = {"fx.reverb": 0.15, "fx.delay": 0.0, "fx.reverb_size": 0.7,
               "fx.delay_time": 0.45, "fx.delay_feedback": 0.3}
    sample_slots = {"source": "Source sound"}               # the button reads "Use for Source"

    def __init__(self, host):
        super().__init__(host)
        self.node = None                    # the one synth that does everything
        self._sent: dict = {}               # what the synth was last given
        self._active = False
        self._off = False                   # all-off pressed: stay silent until touched again
        self.muted: set = set()
        self.solo: set = set()              # latched on the screen
        self.held: dict = {}                # (device, x, y) -> band, a Solo pad held down
        self.solo_armed = False             # screen Solo: the next band tap latches a solo
        self.sound = GrainSound(self, "PRISM source", SOURCE_SOUND_DEFAULT, SOURCE_SOUND_MAX_S)
        self.meters = (0.0,) * 16           # band levels: source 0-7, output 8-15
        self._told_ops = False
        self._buf = 100                     # the sound's buffer once it has loaded

    # Description --------------------------------------------------------------

    @classmethod
    def parameters(cls) -> list:
        params = [
            Parameter("prism.sample", "Sound (a looped library sound is a source)", 0, 1, 1, step=1,
                      labels=("Off", "On")),
            Parameter("prism.live", "Line in (a source: headphones advised)", 0, 1, 0, step=1,
                      labels=("Off", "On")),
            Parameter("prism.in_level", "Source level", 0.0, 1.0, 0.5),
            Parameter("prism.level", "Output level", 0.0, 1.0, 0.7),
            Parameter("prism.speed", "Sound speed", 0.25, 2.0, 1.0, curve="exp"),
            Parameter("prism.shift", "Band shift (moves every band edge, one octave down to up)",
                      0.0, 1.0, 0.5),
        ]
        for i in range(BANDS):
            params.append(Parameter(f"prism.band_{i + 1}", f"Band {i + 1} level ({BAND_NAMES[i]})",
                                    0.0, 1.0, 1.0))
        for i in range(BANDS):
            params.append(Parameter(f"prism.pos_{i + 1}", f"Band {i + 1} position ({BAND_NAMES[i]})",
                                    -1.0, 1.0, 0.0))
        return params

    @classmethod
    def describe_controls(cls, mapping: dict) -> str:
        return ("PRISM: eight bands, from the lowest at the bottom row of the Launchpad to the highest "
                "at the top. Hold the left pad of a row to hear that band alone. The row under the "
                "grid mutes bands, Clear brings everything back. Launch Control: faders 1-7 band "
                "levels, bottom knobs stereo positions, upper buttons mute. Sources: the looped sound "
                "(Samples page, Use for Source) and the line in (off at start; headphones advised).")

    def control_groups(self) -> tuple:
        return (("Source", None, ("prism.sample", "prism.live", "prism.in_level", "prism.speed",
                                  "prism.level", "prism.shift")),
                ("Levels", None, tuple(f"prism.band_{i + 1}" for i in range(BANDS))),
                ("Position", None, tuple(f"prism.pos_{i + 1}" for i in range(BANDS))),
                ("Space", None, ("fx.reverb", "fx.reverb_size", "fx.delay", "fx.delay_time",
                                 "fx.delay_feedback", "master.volume")))

    # Life cycle ---------------------------------------------------------------

    def activate(self) -> None:
        self._active, self._off = True, False

    def deactivate(self) -> None:
        self._active = False
        self.release_all()
        self.held.clear()
        self.solo_armed = False

    def release_all(self) -> None:
        node, self.node = self.node, None
        self._sent = {}
        self._off = True
        e = self.engine
        if node is not None and e is not None and hasattr(e, "synth_release"):
            e.synth_release(node, RELEASE_S)
        self.meters = (0.0,) * 16

    def release_resources(self) -> None:
        self.sound.release()
        node, self.node = self.node, None
        e = self.engine
        if node is not None and e is not None and hasattr(e, "synth_kill"):
            e.synth_kill(node, 0.1)

    def engine_replaced(self) -> None:
        self.sound.forget()
        self.node = None
        self._sent = {}

    @property
    def sounding(self) -> int:
        return sum(1 for i in range(BANDS) if self.band_gain(i) > 0 and self.meters[8 + i] > 0.01)

    # Sources and bands ---------------------------------------------------------

    @property
    def sample_on(self) -> bool:
        return bool(int(self.params.value("prism.sample")))

    @property
    def live_on(self) -> bool:
        return bool(int(self.params.value("prism.live")))

    def solos(self) -> set:
        return self.solo | set(self.held.values())

    def band_audible(self, i: int) -> bool:
        solos = self.solos()
        return i in solos if solos else i not in self.muted

    def band_gain(self, i: int) -> float:
        """What the synth is told for a band: its level (tapered) if it is audible, else 0.
        A solo overrides the mutes."""
        if not self.band_audible(i):
            return 0.0
        return self.params.value(f"prism.band_{i + 1}") ** LEVEL_TAPER

    def _wanted(self) -> dict:
        v = self.params.value
        buf = self.sound.buffer() if self.sample_on else None
        if buf is not None:
            self._buf = buf
        want = {"s_sample": 1.0 if buf is not None else 0.0,
                "s_live": 1.0 if self.live_on else 0.0,
                "s_lens": 0.0,                                # PR-D
                "buf": float(self._buf),
                "rate": v("prism.speed"), "in_level": v("prism.in_level"),
                "amp": v("prism.level"), "shift": v("prism.shift")}
        for i in range(BANDS):
            want[f"g{i + 1}"] = self.band_gain(i)
            want[f"p{i + 1}"] = v(f"prism.pos_{i + 1}")
        return want

    def _push(self) -> None:
        """Start the synth if it is not running; otherwise send only what changed."""
        e = self.engine
        if e is None or not hasattr(e, "synth_on"):
            return
        want = self._wanted()
        if self.node is None:
            self.node = e.synth_on("biome_prism", dict(want, attack=ATTACK_S))
            self._sent = dict(want)
            return
        changed = {k: x for k, x in want.items() if self._sent.get(k) != x}
        if changed:
            e.synth_set(self.node, changed)
            self._sent.update(changed)

    def update(self, now: float) -> None:
        if self.sound.old:
            self.sound.free_old(now)
        if self._active and not self._off:
            self._push()
        e = self.engine
        levels = getattr(e, "prism_levels", None) if e is not None else None
        fresh = time.monotonic() - getattr(e, "prism_time", 0.0) < METER_STALE_S if e is not None else False
        self.meters = tuple(levels) if levels is not None and fresh and self.node is not None \
            else tuple(m * 0.8 for m in self.meters)

    def parameter_changed(self, pid: str) -> None:
        if pid.startswith("prism."):
            self._off = False
        if pid == "prism.live" and self.live_on:
            self.log(FEEDBACK_WARNING)
        if pid == "prism.sample" and self.sample_on:
            self.log(f"PRISM plays {self.sound.rel} on a loop (change it: Samples page, tap a sound, "
                     "Use for Source).")

    # Sounds from the sample library -------------------------------------------------

    def sample_choices(self) -> dict:
        return {"source": self.sound.rel}

    def use_samples(self, choices: dict) -> None:
        self.sound.choose(str(choices.get("source") or self.sound.default))

    def choose_sample(self, slot: str, rel: str) -> None:
        if slot != "source":
            return
        self.sound.choose(rel)
        self._off = False
        self.log(f"PRISM source sound: {rel}" + ("" if self.sample_on else
                                                   " (switch Sound on to hear it)."))

    # Pads and buttons ---------------------------------------------------------------

    def handle_pad(self, event) -> None:
        if event.x is None or event.y is None:
            return
        x, y = int(event.x), int(event.y)
        if not (0 <= x < SIZE and 0 <= y < SIZE):
            return
        key = (getattr(event, "device", "Screen"), x, y)
        if event.kind == "release":
            self.held.pop(key, None)
            return
        if event.kind != "press":
            return
        self._off = False
        band = band_of_row(y)
        if x == 0:                                  # Original column: hold to hear this band alone
            self.held[key] = band
        elif not self._told_ops:
            self._told_ops = True
            self.log("The operation columns (Freeze, Stretch, Pitch, Smear, Pulse, Scatter, "
                     "Regenerate) arrive in the next milestones. For now hold the left pad of a "
                     "row to hear that band alone.")

    def toggle_mute(self, band: int) -> None:
        if not 0 <= band < BANDS:
            return
        self._off = False
        if band in self.muted:
            self.muted.discard(band)
            self.log(f"Band {band + 1} ({BAND_NAMES[band]}) sounds again.")
        else:
            self.muted.add(band)
            self.log(f"Band {band + 1} ({BAND_NAMES[band]}) muted.")

    def toggle_solo(self, band: int) -> None:
        self._off = False
        if band in self.solo:
            self.solo.discard(band)
        else:
            self.solo.add(band)
        self.log("Solo: " + (", ".join(str(b + 1) for b in sorted(self.solo)) or "none") + ".")

    def clear_bands(self) -> None:
        self.muted.clear()
        self.solo.clear()
        self.held.clear()
        self.solo_armed = False
        self._off = False
        for i in range(BANDS):
            self.host.set_from_screen(f"prism.pos_{i + 1}", 0.0)
        self.log("Every band back: unmuted, no solo, centred.")

    def handle_button(self, action: str, pressed: bool) -> None:
        if not pressed:
            return
        if action.startswith(("mute_", "under_")):
            self.toggle_mute(int(action.rsplit("_", 1)[1]) - 1)
        elif action == "clear":
            self.clear_bands()
        elif action == "sample":
            self.host.set_from_screen("prism.sample", 1 - int(self.sample_on))
        elif action == "live":
            self.host.set_from_screen("prism.live", 1 - int(self.live_on))
            if not self.live_on:
                self.log("Line in off.")

    def button_colour(self, action: str, colour: tuple) -> tuple:
        dim = tuple(c // 4 for c in colour)
        if action.startswith(("mute_", "under_")):
            i = int(action.rsplit("_", 1)[1]) - 1
            if 0 <= i < BANDS:
                lit = tuple(c // 2 for c in BAND_COLOURS[i])
                return lit if self.band_audible(i) else tuple(c // 10 for c in BAND_COLOURS[i])
        if action == "sample":
            return colour if self.sample_on else dim
        if action == "live":
            return colour if self.live_on else dim
        if action == "clear":
            return colour if (self.muted or self.solo or self.held) else dim
        return colour

    def handle_touch(self, name: str, value) -> None:
        """From the screen picture: ("band", index) taps a band (mutes it, or with Solo armed
        latches a solo); chips Solo, Clear, Sample, Line in."""
        if name == "band":
            band = int(value)
            if self.solo_armed:
                self.solo_armed = False
                self.toggle_solo(band)
            else:
                self.toggle_mute(band)
        elif name == "solo":
            self.solo_armed = not self.solo_armed
        elif name == "clear":
            self.clear_bands()
        elif name == "sample":
            self.handle_button("sample", True)
        elif name == "live":
            self.handle_button("live", True)
        elif name == "pad":
            x, y, pressed = value
            self.handle_pad(SimpleNamespace(kind="press" if pressed else "release", x=int(x),
                                            y=int(y), value=100, device="Screen"))

    def device_disconnected(self, device: str) -> None:
        for key in [k for k in self.held if k[0] == device]:
            self.held.pop(key, None)

    # State (scenes) -----------------------------------------------------------------

    def save_state(self) -> dict:
        return {"muted": sorted(self.muted), "solo": sorted(self.solo)}

    def restore_state(self, state: dict) -> None:
        if not isinstance(state, dict):
            return
        ok = lambda v: [b for b in v if isinstance(b, int) and 0 <= b < BANDS] \
            if isinstance(v, list) else []
        self.muted, self.solo = set(ok(state.get("muted"))), set(ok(state.get("solo")))

    # Lights and picture -------------------------------------------------------------

    @staticmethod
    def visible(level: float) -> float:
        """An amplitude (0-1) as it is drawn: a square root, so quiet bands still show."""
        return min(1.0, max(0.0, level) ** 0.5 * 1.3)

    def led_state(self, device: str, driver) -> dict:
        cells = {}
        for y in range(SIZE):
            band = band_of_row(y)
            colour = BAND_COLOURS[band]
            audible = self.band_audible(band)
            lit = self.visible(self.meters[8 + band]) * SIZE if audible else 0.0
            soloing = band in self.solos()
            for x in range(SIZE):
                k = 0.07 if audible else 0.02
                if x < lit:
                    k = 0.15 + 0.6 * min(1.0, lit - x)
                if x == 0:
                    k = max(k, 0.9 if soloing else 0.3)
                cells[(x, y)] = tuple(int(c * min(1.0, k)) // 2 for c in colour)
        return {driver.led_index("pad", x, y): rgb for (x, y), rgb in cells.items()}

    def _info(self) -> tuple:
        lines = []
        sources = []
        if self.sample_on:
            sources.append("sound " + self.sound.rel.rsplit("/", 1)[-1].rsplit(".", 1)[0])
        if self.live_on:
            sources.append("LINE IN")
        lines.append("Source: " + (" + ".join(sources) if sources else "none (switch Sound or Line in on)"))
        if self.live_on:
            lines.append("Line in is live: use headphones, or keep the input away from the speakers.")
        if self.sample_on and self.sound.problem:
            lines.append(f"The sound could not be used: {self.sound.problem}")
        if self.muted:
            lines.append("Muted: " + ", ".join(str(b + 1) for b in sorted(self.muted)))
        if self.solos():
            lines.append("Solo: " + ", ".join(str(b + 1) for b in sorted(self.solos())))
        if self.solo_armed:
            lines.append("Solo: tap a band to solo it")
        lines.append("")
        lines.append("An instrument playing in the background is heard as it is: PRISM only splits "
                     "its own sources (Sound, Line in) until the Instrument source arrives (PR-D).")
        return tuple(lines)

    def visual_state(self) -> dict:
        v = self.params.value
        edges = (BAND_EDGES[0],) + crossovers(v("prism.shift")) + (BAND_EDGES[-1],)
        solos = self.solos()
        return {
            "prism": True,
            "bands": tuple((i, round(self.visible(self.meters[i]), 2), round(self.visible(self.meters[8 + i]), 2),
                            i in self.muted, i in solos, round(v(f"prism.pos_{i + 1}"), 2),
                            round(v(f"prism.band_{i + 1}"), 2)) for i in range(BANDS)),
            "colours": BAND_COLOURS,
            "edges": tuple(round(e) for e in edges),
            "sources": (self.sample_on, self.live_on),
            "armed": self.solo_armed,
            "info": self._info(),
        }

