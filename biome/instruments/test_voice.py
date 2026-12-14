"""The test voice: Stage 0's playable sound, as BIOME's first instrument module (1A).

Its sound and behaviour are unchanged from Stage 0 (milestones 0D-0F); only its place in
the code moved, so it now uses the shared instrument contract (instruments/base.py):

- Each pad press starts one voice; release fades it out. Velocity sets its level, pad
  pressure opens its filter. Held voices are bounded (the oldest is released first), and
  so are notes still fading out (AD-20).
- Pads show the layout (C notes brighter) and light up while held.
- The screen's "hold to play" button holds one note, for playing without a Launchpad.
"""

from dataclasses import dataclass

from ..core.parameters import Parameter
from .base import Instrument

VOICE_PARAMS = ("voice.rq", "voice.mod_rate", "voice.mod_depth")


def note_to_hz(note: float) -> float:
    return 440.0 * 2 ** ((note - 69) / 12)


@dataclass
class Voice:
    node: int
    device: str
    x: int
    y: int
    note: int
    velocity: int
    pressure: float = 0.0
    started: float = 0.0


class TestVoice(Instrument):
    dsp_cost = 2.0       # 0.10.0: % of the Mac mini one more copy adds (Roy: five instruments, PRISM 18%, about 26% in all)
    id = "test_voice"
    name = "Test voice"
    concept = "The Stage 0 test sound"
    palette = ((95, 158, 150), (200, 210, 205))

    SCREEN_KEY = ("Screen", 3, 4)     # a held "pad" for the window's test-note button
    KILL_LATENCY = 0.03     # matches the engine's event latency
    KILL_MARGIN = 0.5       # a note ending sooner than this is left to end by itself

    @classmethod
    def parameters(cls) -> list:
        """Ranges match the engine's clamps (biome/engine/engine.py) and the SynthDef's."""
        return [
            Parameter("voice.level", "Voice level", 0.0, 0.5, 0.12),
            Parameter("voice.cutoff", "Filter cutoff", 40.0, 12000.0, 1200.0, "exp", "Hz"),
            Parameter("voice.rq", "Filter width", 0.05, 1.0, 0.5, "exp"),
            Parameter("voice.mod_rate", "Movement rate", 0.01, 10.0, 0.1, "exp", "Hz"),
            Parameter("voice.mod_depth", "Movement depth", 0.0, 3.0, 0.5, "lin", "oct"),
            Parameter("voice.attack", "Attack", 0.005, 4.0, 0.02, "exp", "s"),
            Parameter("voice.release", "Release", 0.05, 8.0, 1.5, "exp", "s"),
            Parameter("voice.pressure_depth", "Pressure to filter", 0.0, 3.0, 1.5, "lin", "oct"),
            Parameter("voice.transpose", "Transpose", -24.0, 24.0, 0.0, "lin", "st", step=1),
        ]

    @classmethod
    def describe_controls(cls, mapping: dict) -> str:
        pads = mapping["pads"]
        return (f"Launchpad pads: play notes (bottom-left = MIDI note {pads['base_note']}, "
                f"+{pads['column_step']} semitone per pad to the right, +{pads['row_step']} per row up). "
                f"Velocity sets the level, pressure opens the filter. Up to {pads['max_voices']} at once.")

    def __init__(self, host):
        super().__init__(host)
        pads = self.mapping["pads"]
        self.voices: dict[tuple, Voice] = {}          # (device, x, y) -> Voice
        self.max_voices = int(pads["max_voices"])
        # Held voices are limited by max_voices; releasing tails (up to 8 s each) are
        # limited too, so fast playing cannot pile up synths (0F soak test finding).
        self.max_sounding = int(pads.get("max_sounding", 3 * self.max_voices))
        self.releasing: list[tuple[float, int]] = []    # (expected end time, node), oldest first
        self._pressure_dirty: set[tuple] = set()

    # Input ----------------------------------------------------------------------

    def handle_pad(self, e) -> None:
        key = (e.device, e.x, e.y)
        if e.kind == "press":
            self._start_voice(key, int(e.value))
        elif e.kind == "release" and key in self.voices:
            self._release(key)

    def handle_pressure(self, e) -> None:
        if e.control == "pad":                  # polyphonic: one pad
            key = (e.device, e.x, e.y)
            targets = [key] if key in self.voices else []
        else:                                    # channel pressure: every pad of the device
            targets = [k for k in self.voices if k[0] == e.device]
        for k in targets:
            self.voices[k].pressure = float(e.value)
            self._pressure_dirty.add(k)

    def handle_touch(self, name: str, value) -> None:
        if name == "note":
            on = bool(value)
            if on and not self.screen_note_on:
                self._start_voice(self.SCREEN_KEY, 100)
            elif not on and self.screen_note_on:
                self._release(self.SCREEN_KEY)

    @property
    def screen_note_on(self) -> bool:
        return self.SCREEN_KEY in self.voices

    def parameter_changed(self, pid: str) -> None:
        v = self.params.value
        if pid in ("voice.cutoff", "voice.pressure_depth"):
            for voice in self.voices.values():
                self.engine.note_set(voice.node, {"cutoff": self._cutoff(voice)})
        elif pid == "voice.level":
            for voice in self.voices.values():
                self.engine.note_set(voice.node, {"amp": self._amp(voice.velocity)})
        elif pid in VOICE_PARAMS:
            for voice in self.voices.values():
                self.engine.note_set(voice.node, {pid.split(".", 1)[1]: v(pid)})
        # attack, transpose: next notes; release: applied when a pad is released.

    def device_disconnected(self, device: str) -> None:
        released = [k for k in self.voices if k[0] == device]
        for key in released:
            self._release(key)
        if released:
            self.log(f"{device} disconnected: released {len(released)} sounding pad(s)")

    def release_all(self) -> None:
        for key in list(self.voices):
            self._release(key)

    def release_resources(self) -> None:
        """End any note still fading out (0.25 s fade), for instrument switching."""
        self._limit_tails(0)

    def engine_replaced(self) -> None:
        self.voices.clear()            # old notes died with the old server
        self.releasing.clear()
        self._pressure_dirty.clear()

    # Sound ------------------------------------------------------------------------

    def _amp(self, velocity: int) -> float:
        floor = self.mapping["pads"]["velocity_floor"]
        return self.params.value("voice.level") * (floor + (1 - floor) * velocity / 127.0)

    def _cutoff(self, voice: Voice) -> float:
        depth = self.params.value("voice.pressure_depth")
        return self.params.value("voice.cutoff") * 2 ** (depth * voice.pressure / 127.0)

    def pad_note(self, x: int, y: int) -> int:
        pads = self.mapping["pads"]
        return int(pads["base_note"] + x * pads["column_step"] + (7 - y) * pads["row_step"])

    def _start_voice(self, key: tuple, velocity: int) -> None:
        device, x, y = key
        if key in self.voices:
            self._release(key)
        while len(self.voices) >= self.max_voices:
            oldest = min(self.voices, key=lambda k: self.voices[k].started)
            self._release(oldest)
        self._limit_tails(self.max_sounding - len(self.voices) - 1)
        note = self.pad_note(x, y) + int(self.params.value("voice.transpose"))
        voice = Voice(0, device, x, y, note, velocity, started=self.clock())
        v = self.params.value
        voice.node = self.engine.note_on({
            "freq": note_to_hz(note), "amp": self._amp(voice.velocity),
            "cutoff": self._cutoff(voice), "rq": v("voice.rq"),
            "mod_rate": v("voice.mod_rate"), "mod_depth": v("voice.mod_depth"),
            "attack": v("voice.attack")})
        self.voices[key] = voice

    def _release(self, key: tuple) -> None:
        voice = self.voices.pop(key)
        self._pressure_dirty.discard(key)
        release = self.params.value("voice.release")
        self.engine.note_off(voice.node, release)
        # Expected end: the release starts after the event latency (AD-4) and lasts `release`.
        self.releasing.append((self.clock() + self.KILL_LATENCY + release, voice.node))

    def _limit_tails(self, allowed: int) -> None:
        """Fade out the oldest releasing notes quickly so at most `allowed` remain.

        Only notes with clearly more than KILL_MARGIN left are ended early; a note that is
        about to end anyway is simply forgotten, so BIOME never addresses a synth that has
        already freed itself."""
        now = self.clock()
        self.releasing = [(end, node) for end, node in self.releasing if end > now]
        while len(self.releasing) > max(0, allowed):
            end, node = self.releasing.pop(0)
            if end - now > self.KILL_MARGIN:
                self.engine.note_kill(node)

    def update(self, now: float) -> None:
        # Pressure: at most one filter update per voice per pass, however many arrived.
        for key in self._pressure_dirty:
            voice = self.voices.get(key)
            if voice:
                self.engine.note_set(voice.node, {"cutoff": self._cutoff(voice)})
        self._pressure_dirty.clear()

    # Output -----------------------------------------------------------------------

    @property
    def sounding(self) -> int:
        return len(self.voices)

    def led_state(self, device: str, driver) -> dict:
        colours = self.mapping["pads"]["colours"]
        root = self.mapping["pads"]["base_note"] % 12
        held = {(k[1], k[2]) for k in self.voices if k[0] == device}
        leds = {}
        for y in range(8):
            for x in range(8):
                if (x, y) in held:
                    colour = colours["held"]
                elif self.pad_note(x, y) % 12 == root:
                    colour = colours["root"]
                else:
                    colour = colours["idle"]
                leds[driver.led_index("pad", x, y)] = tuple(colour)
        return leds

    def visual_state(self) -> dict:
        root = self.mapping["pads"]["base_note"] % 12
        if not hasattr(self, "_roots"):
            self._roots = tuple((x, y) for y in range(8) for x in range(8)
                                if self.pad_note(x, y) % 12 == root)
        return {"held": tuple(sorted((v.x, v.y, v.note) for v in self.voices.values()
                                     if v.device != "Screen")),
                "roots": self._roots,
                "screen_note": self.screen_note_on}
