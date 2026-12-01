"""Controller drivers: set-up messages and translation of MIDI into ControlEvents.

Protocol messages are taken from the Novation programmer's reference documents (cited
next to each one). Control numbering comes from config/controllers/*.json.
"""

import json
from pathlib import Path

import mido

from .events import ControlEvent

CONTROLLER_DIR = Path(__file__).resolve().parent.parent.parent / "config" / "controllers"


def load_profiles(directory: Path = CONTROLLER_DIR) -> list[dict]:
    profiles = []
    for path in sorted(directory.glob("*.json")):
        with path.open(encoding="utf-8") as f:
            profile = json.load(f)
        profile["_file"] = path.name
        profiles.append(profile)
    return profiles


def matches(profile: dict, port_name: str) -> bool:
    """True if a port name belongs to this controller's chosen interface."""
    match = profile["port_match"]
    lowered = port_name.lower()
    return (any(d.lower() in lowered for d in match["device"])
            and any(p.lower() in lowered for p in match["port"]))


def same_device(profile: dict, port_name: str) -> bool:
    """True if a port belongs to this controller, whichever of its interfaces it is."""
    lowered = port_name.lower()
    return any(d.lower() in lowered for d in profile["port_match"]["device"])


def sysex(*data: int) -> mido.Message:
    """A SysEx message; data excludes the F0/F7 framing bytes."""
    return mido.Message("sysex", data=data)


def describe_message(msg: mido.Message) -> str:
    """Readable MIDI message with channels numbered 1-16, as in the manuals."""
    if msg.type == "sysex":
        return f"sysex ({len(msg.data)} bytes)"
    parts = [msg.type.replace("_", " ")]
    if hasattr(msg, "channel"):
        parts.append(f"channel {msg.channel + 1}")
    for name in ("note", "control", "velocity", "value", "pitch", "program"):
        if hasattr(msg, name):
            parts.append(f"{name} {getattr(msg, name)}")
    return ", ".join(parts)


class Driver:
    """Base driver: no set-up, every message reported as unmapped."""

    def __init__(self, profile: dict):
        self.profile = profile
        self.name = profile.get("name", "MIDI device")
        # True once the device has confirmed its set-up; None if it cannot confirm.
        self.confirmed: bool | None = None

    def init_messages(self) -> list[mido.Message]:
        return []

    def query_messages(self) -> list[mido.Message]:
        """Messages asking the device to confirm its set-up (sent after init)."""
        return []

    def exit_messages(self) -> list[mido.Message]:
        return []

    def parse(self, msg: mido.Message) -> list[ControlEvent]:
        return [self.event("unmapped", describe_message(msg), msg=msg)]

    def event(self, kind, control, value=0, x=None, y=None, msg=None) -> ControlEvent:
        raw = tuple(msg.bytes()) if msg is not None else ()
        return ControlEvent(self.name, kind, control, value, x, y, raw)


class GenericDriver(Driver):
    """Any other MIDI input, shown raw in the monitor."""


# Launchpad X ---------------------------------------------------------------

LPX_HEADER = (0x00, 0x20, 0x29, 0x02, 0x0C)
AFTERTOUCH_TYPES = {"polyphonic": 0, "channel": 1, "off": 2}
AFTERTOUCH_THRESHOLDS = {"low": 0, "medium": 1, "high": 2}


class LaunchpadX(Driver):
    def __init__(self, profile):
        super().__init__(profile)
        self.confirmed = False

    def query_messages(self):
        # Programmer / Live mode readback: 0Eh with no data (manual p.8).
        return [sysex(*LPX_HEADER, 0x0E)]

    def init_messages(self):
        at = self.profile.get("aftertouch", {})
        return [
            # Programmer / Live mode switch, <mode> 1 = Programmer (manual p.7-8).
            sysex(*LPX_HEADER, 0x0E, 0x01),
            # Aftertouch configuration, 0Bh <type> <threshold> (manual p.26).
            sysex(*LPX_HEADER, 0x0B,
                  AFTERTOUCH_TYPES[at.get("type", "polyphonic")],
                  AFTERTOUCH_THRESHOLDS[at.get("threshold", "medium")]),
        ]

    def exit_messages(self):
        # Back to Live mode so the Launchpad behaves normally after BIOME (manual p.8).
        return [sysex(*LPX_HEADER, 0x0E, 0x00)]

    def _pad(self, note: int):
        """Programmer-mode note to (x, y), y counted from the top; None if not a grid pad."""
        first = self.profile["pads"]["first_row_note"]
        row, col = divmod(note - first, 10)
        if 0 <= row < 8 and 0 <= col < 8:
            return col, 7 - row
        return None

    def parse(self, msg):
        pad_ch = self.profile["pads"]["channel"] - 1
        btn = self.profile["buttons"]
        if msg.type in ("note_on", "note_off") and msg.channel == pad_ch:
            xy = self._pad(msg.note)
            if xy:
                if msg.type == "note_on" and msg.velocity > 0:
                    return [self.event("press", "pad", msg.velocity, *xy, msg=msg)]
                return [self.event("release", "pad", 0, *xy, msg=msg)]
        if msg.type == "polytouch" and msg.channel == pad_ch:
            xy = self._pad(msg.note)
            if xy:
                return [self.event("pressure", "pad", msg.value, *xy, msg=msg)]
        if msg.type == "aftertouch" and msg.channel == pad_ch:
            # Channel aftertouch has no pad position.
            return [self.event("pressure", "pads", msg.value, msg=msg)]
        if msg.type == "control_change" and msg.channel == btn["channel"] - 1:
            name = btn["cc"].get(str(msg.control))
            if name:
                kind = "press" if msg.value > 0 else "release"
                return [self.event(kind, name, 1 if msg.value > 0 else 0, msg=msg)]
        if msg.type == "sysex":
            data = tuple(msg.data)
            # Readback reply: header, 0Eh, <mode> (manual p.8). 1 = Programmer mode.
            if data[:6] == (*LPX_HEADER, 0x0E) and len(data) == 7:
                self.confirmed = data[6] == 1
                return [self.event("mode", "programmer_mode", data[6], msg=msg)]
            return []   # other replies to set-up messages
        return super().parse(msg)


# Launch Control XL 3 -------------------------------------------------------

class LaunchControlXL3(Driver):
    # Relative mode feature controls on channel 7: CC 69, 72, 73 for rows 1-3 (guide p.10, p.17).
    RELATIVE_ROW_CCS = (69, 72, 73)

    def init_messages(self):
        # Enable DAW mode: note on, channel 16, note 12, velocity 127 (guide p.8).
        msgs = [mido.Message("note_on", channel=15, note=12, velocity=127)]
        if self.profile.get("relative_encoders", True):
            msgs += [mido.Message("control_change", channel=6, control=cc, value=127)
                     for cc in self.RELATIVE_ROW_CCS]
        return msgs

    def exit_messages(self):
        # Disable DAW mode, returning to standalone mode (guide p.8-9).
        return [mido.Message("note_on", channel=15, note=12, velocity=0)]

    def parse(self, msg):
        p = self.profile
        if msg.type != "control_change":
            return [] if msg.type == "sysex" else super().parse(msg)
        ch, cc, value = msg.channel + 1, msg.control, msg.value
        enc = p["encoders"]
        if ch == enc["channel"]:
            for row_index, row in enumerate(enc["rows"]):
                if row["first_cc"] <= cc < row["first_cc"] + 8:
                    return [self.event("position", "encoder", value, cc - row["first_cc"], row_index, msg)]
                rel = row["first_cc"] + enc["relative_offset"]
                if rel <= cc < rel + 8:
                    return [self.event("turn", "encoder", value - 64, cc - rel, row_index, msg)]
            fad = p["faders"]
            if ch == fad["channel"] and fad["first_cc"] <= cc < fad["first_cc"] + 8:
                return [self.event("position", "fader", value, cc - fad["first_cc"], msg=msg)]
        rows = p["button_rows"]
        if ch == rows["channel"]:
            for row_index, row in enumerate(rows["rows"]):
                if row["first_cc"] <= cc < row["first_cc"] + 8:
                    kind = "press" if value > 0 else "release"
                    return [self.event(kind, f"button_{row['name']}", 1 if value > 0 else 0,
                                       cc - row["first_cc"], msg=msg)]
        btn = p["buttons"]
        if ch == btn["channel"] and str(cc) in btn["cc"]:
            kind = "press" if value > 0 else "release"
            return [self.event(kind, btn["cc"][str(cc)], 1 if value > 0 else 0, msg=msg)]
        if ch == p["shift"]["channel"] and cc == p["shift"]["cc"]:
            kind = "press" if value > 0 else "release"
            return [self.event(kind, "shift", 1 if value > 0 else 0, msg=msg)]
        if ch == p["mode_report"]["channel"] and cc == p["mode_report"]["cc"]:
            return [self.event("mode", "surface_mode", value, msg=msg)]
        return super().parse(msg)


DRIVERS = {"launchpad_x": LaunchpadX, "launch_control_xl3": LaunchControlXL3}


def make_driver(profile: dict) -> Driver:
    return DRIVERS.get(profile.get("driver"), GenericDriver)(profile)
