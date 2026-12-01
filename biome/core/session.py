"""The play session: controllers play and shape the Stage 0 test voice (milestone 0D).

All state lives here and is changed only by the control thread (ARCHITECTURE.md AD-3):
the caller drains MIDI events, passes each to `handle()`, and calls `tick()` regularly.
The session never touches MIDI ports or the audio server directly except through the
`engine` and `midi` objects it is given, so tests can use fakes.

Behaviour, deliberately simple:
- Each Launchpad pad press starts one voice; release fades it out. Velocity sets its
  level, pad pressure opens its filter. Voices are bounded (oldest is released first).
- Launch Control encoders change parameters in relative steps (no jumps).
- Faders use soft takeover: they act only once moved to the parameter's current value.
- LEDs show the pad layout, held pads, mapped encoders and the mute state; they are sent
  as changes only, at most `led_max_rate_hz` times a second.
- A disconnected Launchpad releases its sounding voices; a reconnected controller gets
  its LEDs again. Audio carries on either way.
"""

import json
import time
from dataclasses import dataclass
from pathlib import Path

from ..hal.events import ControlEvent
from .parameters import ParameterRegistry

MAPPING_DIR = Path(__file__).resolve().parent.parent.parent / "config" / "controllers" / "mappings"

VOICE_PARAMS = ("voice.rq", "voice.mod_rate", "voice.mod_depth")
OFF = (0, 0, 0)


def load_mapping(name: str = "stage0") -> dict:
    with (MAPPING_DIR / f"{name}.json").open(encoding="utf-8") as f:
        return json.load(f)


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


class SoftTakeover:
    """Absolute controls (faders) act only after reaching the parameter's value."""

    def __init__(self, tolerance: float = 0.03):
        self.tolerance = tolerance
        self.picked: dict = {}
        self.last: dict = {}

    def reset(self, device: str | None = None) -> None:
        for store in (self.picked, self.last):
            for key in [k for k in store if device is None or k[0] == device]:
                del store[key]

    def release_parameter(self, pid: str) -> None:
        """Call when something else changed the parameter: faders must pick it up again."""
        for key in [k for k in self.picked if k[2] == pid]:
            del self.picked[key]

    def move(self, key: tuple, position: float, target: float) -> bool:
        """Fader `key` moved to `position` (0-1); the parameter is at `target` (0-1).
        Returns True once the fader controls the parameter."""
        last = self.last.get(key)
        self.last[key] = position
        if self.picked.get(key):
            return True
        crossed = last is not None and (last - target) * (position - target) <= 0
        if crossed or abs(position - target) <= self.tolerance:
            self.picked[key] = True
        return bool(self.picked.get(key))


class PlaySession:
    def __init__(self, engine, midi, params: ParameterRegistry, mapping: dict,
                 led_max_rate_hz: float = 30.0, log=None, clock=time.monotonic):
        self.engine = engine
        self.midi = midi
        self.params = params
        self.mapping = mapping
        self.log = log or (lambda text: None)
        self.clock = clock
        self.voices: dict[tuple, Voice] = {}          # (device, x, y) -> Voice
        pads = mapping["pads"]
        self.pad_devices = set(pads["devices"])
        self.max_voices = int(pads["max_voices"])
        # Held voices are limited by max_voices; releasing tails (up to 8 s each) are
        # limited too, so fast playing cannot pile up synths (0F soak test finding).
        self.max_sounding = int(pads.get("max_sounding", 3 * self.max_voices))
        self.releasing: list[tuple[float, int]] = []    # (expected end time, node), oldest first
        self.takeover = SoftTakeover(mapping["faders"].get("pickup_tolerance", 0.03))
        self.encoder_map = {(a["device"], a["row"] - 1, a["strip"] - 1): a
                            for a in mapping["encoders"]["assign"]}
        self.fader_map = {(a["device"], a["strip"] - 1): a for a in mapping["faders"]["assign"]}
        self.button_map = {(a["device"], a["control"], a.get("strip", 0) - 1 if "strip" in a else None): a
                           for a in mapping["buttons"]["assign"]}
        for a in list(self.encoder_map.values()) + list(self.fader_map.values()):
            if a["parameter"] not in params:
                raise ValueError(f"mapping names an unknown parameter: {a['parameter']}")
        self.ticks_full = float(mapping["encoders"]["ticks_for_full_range"])
        self.led_interval = 1.0 / max(1.0, led_max_rate_hz)
        self._led_sent: dict[str, dict[int, tuple]] = {}
        self._last_led_flush = 0.0
        self._changed: dict[str, float] = {}   # parameter id -> time changed, for the log
        self._last_report = 0.0
        self._pressure_dirty: set[tuple] = set()
        self._fader_hint: set[tuple] = set()

    # Events -----------------------------------------------------------------

    def handle(self, e: ControlEvent) -> None:
        if e.kind == "connected":
            self._led_sent.pop(e.device, None)          # send the full LED state again
            return
        if e.kind == "disconnected":
            self._on_disconnect(e.device)
            return
        if e.device in self.pad_devices and e.control in ("pad", "pads"):
            self._on_pad(e)
            return
        if e.control == "encoder":
            a = self.encoder_map.get((e.device, e.y, e.x))
            if a and e.kind == "turn":
                p = self.params[a["parameter"]]
                self._set(p.id, p.from_normalized(p.normalized() + e.value / self.ticks_full))
            elif a and e.kind == "position":     # encoder in absolute mode: treat as a fader
                self._absolute(("enc", e.device, a["parameter"], e.x, e.y), a["parameter"], e.value)
            return
        if e.control == "fader":
            a = self.fader_map.get((e.device, e.x))
            if a:
                self._absolute((e.device, e.x, a["parameter"]), a["parameter"], e.value)
            return
        if e.kind == "press":
            a = (self.button_map.get((e.device, e.control, e.x))
                 or self.button_map.get((e.device, e.control, None)))
            if a:
                self._action(a["action"])

    def _absolute(self, key: tuple, pid: str, value: float) -> None:
        p = self.params[pid]
        position = value / 127.0
        if self.takeover.move(key, position, p.normalized()):
            self._fader_hint.discard(key)
            self._set(pid, p.from_normalized(position))
        elif key not in self._fader_hint:
            self._fader_hint.add(key)
            self.log(f"{p.display()}: move the control to about {p.normalized() * 100:.0f}% "
                     f"of its travel to take over")

    def _action(self, action: str) -> None:
        if action == "mute":
            self.toggle_mute()
        elif action == "all_off":
            self.all_off()

    # Requests from the screen (via the control thread) --------------------------

    SCREEN_KEY = ("Screen", 3, 4)     # a held "pad" for the window's test-note button

    def set_mute(self, muted: bool) -> None:
        if muted != self.engine.muted:
            self.engine.set_mute(muted)
            self.log("MUTED" if muted else "Unmuted")

    def toggle_mute(self) -> None:
        self.set_mute(not self.engine.muted)

    def all_off(self) -> None:
        for key in list(self.voices):
            self._release(key)
        self.log("All voices released")

    def set_from_screen(self, pid: str, value: float) -> None:
        """A parameter set on the screen. Faders on that parameter must pick it up again."""
        self._set(pid, value)
        self.takeover.release_parameter(pid)

    @property
    def screen_note_on(self) -> bool:
        return self.SCREEN_KEY in self.voices

    def screen_note(self, on: bool) -> None:
        """Hold or release one test note from the window, for playing without a Launchpad."""
        if on and not self.screen_note_on:
            self._start_voice(self.SCREEN_KEY, 100)
        elif not on and self.screen_note_on:
            self._release(self.SCREEN_KEY)

    # Parameters ---------------------------------------------------------------

    def _set(self, pid: str, value: float) -> None:
        if not self.params[pid].set(value):
            return
        self._changed[pid] = self.clock()
        v = self.params.value
        if pid == "master.volume":
            self.engine.set_master_db(v(pid))
        elif pid in ("voice.cutoff", "voice.pressure_depth"):
            for voice in self.voices.values():
                self.engine.note_set(voice.node, {"cutoff": self._cutoff(voice)})
        elif pid == "voice.level":
            for voice in self.voices.values():
                self.engine.note_set(voice.node, {"amp": self._amp(voice.velocity)})
        elif pid in VOICE_PARAMS:
            for voice in self.voices.values():
                self.engine.note_set(voice.node, {pid.split(".", 1)[1]: v(pid)})
        # attack, transpose: next notes; release: applied when a pad is released.

    def _amp(self, velocity: int) -> float:
        floor = self.mapping["pads"]["velocity_floor"]
        return self.params.value("voice.level") * (floor + (1 - floor) * velocity / 127.0)

    def _cutoff(self, voice: Voice) -> float:
        depth = self.params.value("voice.pressure_depth")
        return self.params.value("voice.cutoff") * 2 ** (depth * voice.pressure / 127.0)

    # Pads ---------------------------------------------------------------------

    def pad_note(self, x: int, y: int) -> int:
        pads = self.mapping["pads"]
        return int(pads["base_note"] + x * pads["column_step"] + (7 - y) * pads["row_step"])

    def _on_pad(self, e: ControlEvent) -> None:
        key = (e.device, e.x, e.y)
        if e.kind == "press":
            self._start_voice(key, int(e.value))
        elif e.kind == "release":
            if key in self.voices:
                self._release(key)
        elif e.kind == "pressure":
            if e.control == "pad":                  # polyphonic: one pad
                targets = [key] if key in self.voices else []
            else:                                    # channel pressure: every pad of the device
                targets = [k for k in self.voices if k[0] == e.device]
            for k in targets:
                self.voices[k].pressure = float(e.value)
                self._pressure_dirty.add(k)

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

    KILL_LATENCY = 0.03     # matches the engine's event latency
    KILL_MARGIN = 0.5       # a note ending sooner than this is left to end by itself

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

    def _on_disconnect(self, device: str) -> None:
        released = [k for k in self.voices if k[0] == device]
        for key in released:
            self._release(key)
        if released:
            self.log(f"{device} disconnected: released {len(released)} sounding pad(s)")
        self.takeover.reset(device)
        self._fader_hint = {k for k in self._fader_hint if device not in k}
        self._led_sent.pop(device, None)

    # Regular work -------------------------------------------------------------

    def tick(self) -> None:
        now = self.clock()
        # Pressure: at most one filter update per voice per tick, however many arrived.
        for key in self._pressure_dirty:
            voice = self.voices.get(key)
            if voice:
                self.engine.note_set(voice.node, {"cutoff": self._cutoff(voice)})
        self._pressure_dirty.clear()
        if now - self._last_led_flush >= self.led_interval:
            self._last_led_flush = now
            self.flush_leds()
        if self._changed and now - self._last_report >= 0.25:
            self._last_report = now
            self.log("  " + ", ".join(self.params[pid].display() for pid in self._changed))
            self._changed.clear()

    def release_all(self) -> None:
        for key in list(self.voices):
            self._release(key)

    # LEDs ---------------------------------------------------------------------

    def desired_leds(self, device: str) -> dict[int, tuple]:
        driver = self.midi.driver(device)
        if driver is None:
            return {}
        leds: dict[int, tuple] = {}
        if device in self.pad_devices:
            colours = self.mapping["pads"]["colours"]
            root = self.mapping["pads"]["base_note"] % 12
            held = {(k[1], k[2]) for k in self.voices if k[0] == device}
            for y in range(8):
                for x in range(8):
                    index = driver.led_index("pad", x, y)
                    if (x, y) in held:
                        colour = colours["held"]
                    elif self.pad_note(x, y) % 12 == root:
                        colour = colours["root"]
                    else:
                        colour = colours["idle"]
                    leds[index] = tuple(colour)
        for (dev, row, strip), a in self.encoder_map.items():
            if dev == device:
                index = driver.led_index("encoder", strip, row)
                if index is not None:
                    leds[index] = tuple(a.get("colour", OFF))
        for (dev, control, strip), a in self.button_map.items():
            if dev == device:
                index = driver.led_index(control, strip, None)
                if index is not None:
                    colour = tuple(a.get("colour", OFF))
                    if a["action"] == "mute" and not self.engine.muted:
                        colour = tuple(c // 6 for c in colour)    # dim until muted
                    leds[index] = colour
        return leds

    def flush_leds(self) -> None:
        for device in {conn.driver.name for conn in self.midi.connections.values()}:
            driver = self.midi.driver(device)
            desired = self.desired_leds(device)
            sent = self._led_sent.get(device)
            if sent is None:
                changes = desired
            else:
                changes = {i: c for i, c in desired.items() if sent.get(i) != c}
            if changes and self.midi.send(device, driver.led_messages(changes)):
                self._led_sent.setdefault(device, {}).update(changes)
