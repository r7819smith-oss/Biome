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


def _seven_bit(value) -> int:
    """SysEx data bytes are 7-bit: clamp a colour level to 0-127."""
    return max(0, min(127, int(round(value))))


class Driver:
    """Base driver: no set-up, every message reported as unmapped."""

    def __init__(self, profile: dict):
        self.profile = profile
        self.name = profile.get("name", "MIDI device")
        # True once the device has confirmed its set-up; None if it cannot confirm.
        self.confirmed: bool | None = None

    def init_messages(self) -> list[mido.Message]:
        return []

    def pre_init_messages(self) -> list[mido.Message]:
        """Sent, then a short pause, before init_messages (0.10.21a1 experiment; empty for most)."""
        return []

    def query_messages(self) -> list[mido.Message]:
        """Messages asking the device to confirm its set-up (sent after init)."""
        return []

    def exit_messages(self) -> list[mido.Message]:
        return []

    def parse(self, msg: mido.Message) -> list[ControlEvent]:
        return [self.event("unmapped", describe_message(msg), msg=msg)]

    # LED output (milestone 0D) ------------------------------------------------

    def led_index(self, control: str, x=None, y=None) -> int | None:
        """The device's LED number for a control, or None if it has no LED BIOME can set."""
        return None

    def led_messages(self, colours: dict) -> list[mido.Message]:
        """Messages setting LEDs: {led index: (red, green, blue)}, each 0-127."""
        return []

    def all_led_indices(self) -> list[int]:
        """Every LED BIOME can set on this device, so they can all be cleared when it
        connects (another app may have left some lit). Uses only the LED messages above."""
        return []

    def event(self, kind, control, value=0, x=None, y=None, msg=None) -> ControlEvent:
        raw = tuple(msg.bytes()) if msg is not None else ()
        return ControlEvent(self.name, kind, control, value, x, y, raw)


class GenericDriver(Driver):
    """Any other MIDI input, shown raw in the monitor."""


# Launchpads ----------------------------------------------------------------

AFTERTOUCH_TYPES = {"polyphonic": 0, "channel": 1, "off": 2}
AFTERTOUCH_THRESHOLDS = {"low": 0, "medium": 1, "high": 2}


class Launchpad(Driver):
    """Shared Programmer-mode handling: 8x8 pads on notes 11-88, named CC buttons."""

    HEADER: tuple = ()

    def init_messages(self):
        # Programmer / Live mode switch, 0Eh <mode>, 1 = Programmer.
        return [sysex(*self.HEADER, 0x0E, 0x01)]

    def exit_messages(self):
        # Back to Live mode so the Launchpad behaves normally after BIOME.
        return [sysex(*self.HEADER, 0x0E, 0x00)]

    def _pad(self, note: int):
        """Programmer-mode note to (x, y), y counted from the top; None if not a grid pad."""
        first = self.profile["pads"]["first_row_note"]
        row, col = divmod(note - first, 10)
        if 0 <= row < 8 and 0 <= col < 8:
            return col, 7 - row
        return None

    def parse_reply(self, data: tuple) -> list[ControlEvent]:
        return []

    # LEDs: LED indices are the Programmer-mode note and CC numbers (Pro MK3 guide p.13,
    # Launchpad X manual "LED lighting SysEx"). Lighting SysEx: <header> 03h, then one
    # colourspec per LED: lighting type 03h (RGB), LED index, red, green, blue (0-127).
    # The Pro MK3 accepts up to 106 colourspecs per message (p.14).
    LEDS_PER_MESSAGE = 64

    def led_index(self, control, x=None, y=None):
        if control == "pad" and x is not None and y is not None:
            return self.profile["pads"]["first_row_note"] + (7 - y) * 10 + x
        for number, name in self.profile["buttons"]["cc"].items():
            if name == control:
                return int(number)
        return None

    def all_led_indices(self):
        pads = [self.led_index("pad", x, y) for y in range(8) for x in range(8)]
        return sorted(set(pads) | {int(n) for n in self.profile["buttons"]["cc"]})

    def led_messages(self, colours):
        items = sorted(colours.items())
        msgs = []
        for start in range(0, len(items), self.LEDS_PER_MESSAGE):
            data = []
            for index, (r, g, b) in items[start:start + self.LEDS_PER_MESSAGE]:
                data += [0x03, index, _seven_bit(r), _seven_bit(g), _seven_bit(b)]
            msgs.append(sysex(*self.HEADER, 0x03, *data))
        return msgs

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
            if data[:len(self.HEADER)] == self.HEADER:
                return self.parse_reply(data[len(self.HEADER):])
            return []
        return super().parse(msg)


class LaunchpadX(Launchpad):
    """Launchpad X Programmer's Reference Manual."""

    HEADER = (0x00, 0x20, 0x29, 0x02, 0x0C)   # p.6

    def __init__(self, profile):
        super().__init__(profile)
        self.confirmed = False

    def init_messages(self):
        at = self.profile.get("aftertouch", {})
        return super().init_messages() + [   # mode switch: p.7-8
            # Aftertouch configuration, 0Bh <type> <threshold> (p.26).
            sysex(*self.HEADER, 0x0B,
                  AFTERTOUCH_TYPES[at.get("type", "polyphonic")],
                  AFTERTOUCH_THRESHOLDS[at.get("threshold", "medium")]),
        ]

    def query_messages(self):
        # Programmer / Live mode readback: 0Eh with no data (p.8).
        return [sysex(*self.HEADER, 0x0E)]

    def parse_reply(self, data):
        # Readback reply: 0Eh <mode>, 1 = Programmer mode (p.8).
        if len(data) == 2 and data[0] == 0x0E:
            self.confirmed = data[1] == 1
            return [self.event("mode", "programmer_mode", data[1])]
        return []


class LaunchpadProMK3(Launchpad):
    """Launchpad Pro [MK3] Programmer's Reference Guide (Novation, LPP3_prog_ref_guide_200415).

    The guide has no SysEx for aftertouch, so pressure type (polyphonic or channel) is
    set on the device itself (Setup > Aftertouch page). It has no Programmer-mode
    readback, so BIOME does not ask for one; if the device sends a layout message
    (00h, p.7) naming layout 11h, that is shown as confirmation.
    """

    HEADER = (0x00, 0x20, 0x29, 0x02, 0x0E)   # p.6; mode switch 0Eh <mode>: p.19

    def pre_init_messages(self):
        # 0.10.21a1 experiment (Roy, 2026-12-20: after a power-on the Programmer-mode message was
        # sent, logged and ignored, while the same message after a replug works). Go to Live mode
        # first (the documented exit message), pause, then Programmer mode, in case the device
        # takes "Programmer" as already done and does not redraw.
        return self.exit_messages()


    def parse_reply(self, data):
        # Layout message: 00h <layout> <page> 00h; layout 11h = Programmer mode (p.7).
        if len(data) >= 2 and data[0] == 0x00:
            is_programmer = data[1] == 0x11
            self.confirmed = is_programmer
            return [self.event("mode", "programmer_mode", 1 if is_programmer else 0)]
        return []


# Launch Control XL 3 -------------------------------------------------------

class LaunchControlXL3(Driver):
    # Relative mode feature controls on channel 7: CC 69, 72, 73 for rows 1-3 (guide p.10, p.17).
    RELATIVE_ROW_CCS = (69, 72, 73)

    def __init__(self, profile):
        super().__init__(profile)
        self.confirmed = False   # the device echoes the DAW mode message back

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

    # LEDs: the control's absolute-mode CC number is its LED index ("Colouring the
    # surface", p.11; encoders use their absolute index in relative mode too, p.12).
    # RGB SysEx (p.12): F0 00 20 29 02 15 01 53 <index> <R> <G> <B> F7, one per LED.
    RGB_HEADER = (0x00, 0x20, 0x29, 0x02, 0x15, 0x01, 0x53)

    def led_index(self, control, x=None, y=None):
        p = self.profile
        if control == "encoder" and x is not None and y is not None and y < len(p["encoders"]["rows"]):
            return p["encoders"]["rows"][y]["first_cc"] + x
        for row in p["button_rows"]["rows"]:
            if control == f"button_{row['name']}" and x is not None:
                return row["first_cc"] + x
        for number, name in p["buttons"]["cc"].items():
            if name == control:
                return int(number)
        return None

    def all_led_indices(self):
        p = self.profile
        out = {row["first_cc"] + x for row in p["encoders"]["rows"] for x in range(8)}
        out |= {row["first_cc"] + x for row in p["button_rows"]["rows"] for x in range(8)}
        out |= {int(n) for n in p["buttons"]["cc"]}
        return sorted(out)

    def led_messages(self, colours):
        return [sysex(*self.RGB_HEADER, index, _seven_bit(r), _seven_bit(g), _seven_bit(b))
                for index, (r, g, b) in sorted(colours.items())]

    def parse(self, msg):
        p = self.profile
        if msg.type == "note_on" and msg.channel == 15 and msg.note == 12:
            # The device echoes the DAW mode message (seen on Roy's unit, 2026-12-01).
            self.confirmed = msg.velocity > 0
            return [self.event("mode", "daw_mode", 1 if msg.velocity > 0 else 0, msg=msg)]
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


DRIVERS = {"launchpad_x": LaunchpadX, "launchpad_pro_mk3": LaunchpadProMK3,
           "launch_control_xl3": LaunchControlXL3}


def make_driver(profile: dict) -> Driver:
    return DRIVERS.get(profile.get("driver"), GenericDriver)(profile)
