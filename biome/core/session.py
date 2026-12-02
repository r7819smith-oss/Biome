"""The play session: the shared framework around the active instrument (0D, Stage 1 1A).

All state lives here and is changed only by the control thread (ARCHITECTURE.md AD-3):
the caller drains MIDI events, passes each to `handle()`, and calls `tick()` regularly.
The session never touches MIDI ports or the audio server directly except through the
`engine` and `midi` objects it is given, so tests can use fakes.

The session handles what is the same in every instrument (AD-21) and passes the rest to
the instrument (biome/instruments/base.py):
- Launch Control encoders change parameters in relative steps (no jumps).
- Faders use soft takeover: they act only once moved to the parameter's current value.
- Mute, all notes off and master volume (config/controllers/mappings/global.json).
- Pads and pressure go to the instrument; its parameters' changes are passed on to it.
- LEDs: the instrument's pad colours plus mapped encoders and buttons; sent as changes
  only, at most `led_max_rate_hz` times a second.
- A disconnected controller makes the instrument release what it held; a reconnected
  controller gets its LEDs again. Audio carries on either way.
"""

import json
import time
from pathlib import Path

from ..hal.events import ControlEvent
from .parameters import ParameterRegistry

MAPPING_DIR = Path(__file__).resolve().parent.parent.parent / "config" / "controllers" / "mappings"

OFF = (0, 0, 0)


def _read(name: str) -> dict:
    with (MAPPING_DIR / f"{name}.json").open(encoding="utf-8") as f:
        return json.load(f)


def load_mapping(instrument: str = "test_voice") -> dict:
    """The instrument's mapping file combined with the shared one (global.json).

    Encoder, fader and button assignments from both files are combined (the
    instrument's first); the same physical control may not be assigned twice."""
    shared, own = _read("global"), _read(instrument)
    merged = {"pads": own.get("pads", {"devices": []})}
    for section in ("encoders", "faders", "buttons"):
        combined = dict(shared.get(section, {}))
        combined.update({k: v for k, v in own.get(section, {}).items() if k != "assign"})
        combined["assign"] = list(own.get(section, {}).get("assign", [])) + \
            list(shared.get(section, {}).get("assign", []))
        merged[section] = combined
    seen = set()
    for section in ("encoders", "faders", "buttons"):
        for a in merged[section]["assign"]:
            where = (section, a["device"], a.get("control"), a.get("row"), a.get("strip"))
            if where in seen:
                raise ValueError(f"{instrument}.json assigns a control already used: "
                                 f"{a['device']} {section} {a.get('control') or ''} "
                                 f"{a.get('strip') or ''}".strip())
            seen.add(where)
    return merged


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
    def __init__(self, engine, midi, params: ParameterRegistry, mapping: dict, instrument,
                 led_max_rate_hz: float = 30.0, log=None, clock=time.monotonic):
        """`instrument` is an Instrument subclass; the session creates and activates it."""
        self.engine = engine
        self.midi = midi
        self.params = params
        self.mapping = mapping
        self.log = log or (lambda text: None)
        self.clock = clock
        self.pad_devices = set(mapping["pads"]["devices"])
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
        self._fader_hint: set[tuple] = set()
        self.instrument = instrument(self)
        self.instrument.activate()

    # Events -----------------------------------------------------------------

    def handle(self, e: ControlEvent) -> None:
        if e.kind == "connected":
            self._led_sent.pop(e.device, None)          # send the full LED state again
            return
        if e.kind == "disconnected":
            self._on_disconnect(e.device)
            return
        if e.device in self.pad_devices and e.control in ("pad", "pads"):
            if e.kind == "pressure":
                self.instrument.handle_pressure(e)
            elif e.kind in ("press", "release"):
                self.instrument.handle_pad(e)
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

    def set_mute(self, muted: bool) -> None:
        if muted != self.engine.muted:
            self.engine.set_mute(muted)
            self.log("MUTED" if muted else "Unmuted")

    def toggle_mute(self) -> None:
        self.set_mute(not self.engine.muted)

    def all_off(self) -> None:
        self.instrument.release_all()
        self.log("All voices released")

    def set_from_screen(self, pid: str, value: float) -> None:
        """A parameter set on the screen. Faders on that parameter must pick it up again."""
        self._set(pid, value)
        self.takeover.release_parameter(pid)

    def touch(self, name: str, value) -> None:
        """A screen request for the instrument (for example "note": hold to play)."""
        self.instrument.handle_touch(name, value)

    # Parameters ---------------------------------------------------------------

    def _set(self, pid: str, value: float) -> None:
        if not self.params[pid].set(value):
            return
        self._changed[pid] = self.clock()
        if pid == "master.volume":
            self.engine.set_master_db(self.params.value(pid))
        else:
            self.instrument.parameter_changed(pid)

    # Engine and controllers -----------------------------------------------------

    def engine_replaced(self, engine) -> None:
        """The audio server restarted (or stopped): the instrument's synths are gone."""
        self.engine = engine
        self.instrument.engine_replaced()

    def _on_disconnect(self, device: str) -> None:
        self.instrument.device_disconnected(device)
        self.takeover.reset(device)
        self._fader_hint = {k for k in self._fader_hint if device not in k}
        self._led_sent.pop(device, None)

    # Regular work -------------------------------------------------------------

    def tick(self) -> None:
        now = self.clock()
        self.instrument.update(now)
        if now - self._last_led_flush >= self.led_interval:
            self._last_led_flush = now
            self.flush_leds()
        if self._changed and now - self._last_report >= 0.25:
            self._last_report = now
            self.log("  " + ", ".join(self.params[pid].display() for pid in self._changed))
            self._changed.clear()

    def close(self) -> None:
        """Shutdown: the instrument fades out what it sounds and frees its resources."""
        try:
            self.instrument.deactivate()
        finally:
            self.instrument.release_resources()

    # LEDs ---------------------------------------------------------------------

    def desired_leds(self, device: str) -> dict[int, tuple]:
        driver = self.midi.driver(device)
        if driver is None:
            return {}
        leds: dict[int, tuple] = {}
        if device in self.pad_devices:
            leds.update(self.instrument.led_state(device, driver))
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
