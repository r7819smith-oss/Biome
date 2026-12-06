"""Hardware-independent controller events.

Every physical control produces a ControlEvent, so the rest of BIOME never has to know
which MIDI message a control sends.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ControlEvent:
    device: str            # e.g. "Launchpad X"
    kind: str              # see KINDS
    control: str           # e.g. "pad", "encoder", "fader", "button", or a button name
    value: float = 0       # velocity, pressure, delta, position, or 1/0 for buttons
    x: int | None = None   # column (pads) or channel strip (encoders, faders, button rows), from 0
    y: int | None = None   # row (pads, from the top) or encoder row, from 0
    raw: tuple = field(default=(), compare=False)   # MIDI bytes, for diagnostics

    def describe(self) -> str:
        where = ""
        if self.x is not None and self.y is not None:
            where = f" x={self.x} y={self.y}"
        elif self.x is not None:
            where = f" {self.x + 1}"
        return f"{self.control}{where} {self.kind} {self.value:g}"


KINDS = {
    "press",        # pad or button pressed; value = velocity (pads) or 1 (buttons)
    "release",      # pad or button released; value = 0
    "pressure",     # pad pressure (aftertouch) 0-127
    "turn",         # relative encoder movement; value = steps (+ clockwise, - anticlockwise)
    "position",     # absolute encoder or fader position 0-127
    "mode",         # controller reported a mode change; value = mode number
    "connected",    # controller appeared
    "disconnected", # controller disappeared
    "unmapped",     # a MIDI message BIOME does not recognise (shown in the monitor)
}
