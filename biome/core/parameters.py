"""Parameter registry (ARCHITECTURE.md AD-5, DESIGN_SPEC.md 6.1).

Every controllable value is a Parameter with a range, default, scaling curve and unit.
Controllers change parameters only through the registry, using a normalised position
0-1, so an encoder or fader never needs to know a parameter's real range. Smoothing
happens inside the SynthDefs (Lag/VarLag), so a change never clicks.
"""

import math
from dataclasses import dataclass, field


@dataclass
class Parameter:
    id: str
    name: str
    minimum: float
    maximum: float
    default: float
    curve: str = "lin"          # "lin" or "exp" (exp needs minimum > 0)
    unit: str = ""
    step: float | None = None   # e.g. 1 for whole semitones
    off_at_minimum: bool = False  # the minimum means "off" (shown as "off")
    labels: tuple = ()          # names for a stepped choice, one per step (2A)
    value: float = field(init=False)

    def __post_init__(self):
        if self.curve == "exp" and self.minimum <= 0:
            raise ValueError(f"{self.id}: an exponential curve needs a minimum above 0")
        self.value = self._clean(self.default)

    def _clean(self, value: float) -> float:
        if math.isnan(value):
            value = self.default
        value = max(self.minimum, min(self.maximum, value))
        if self.step:
            value = self.minimum + round((value - self.minimum) / self.step) * self.step
            value = max(self.minimum, min(self.maximum, value))
        return value

    def set(self, value: float) -> bool:
        """Set the value (clamped). Returns True if it changed."""
        new = self._clean(float(value))
        changed = new != self.value
        self.value = new
        return changed

    def normalized(self, value: float | None = None) -> float:
        v = self.value if value is None else value
        if self.curve == "exp":
            return math.log(v / self.minimum) / math.log(self.maximum / self.minimum)
        return (v - self.minimum) / (self.maximum - self.minimum)

    def from_normalized(self, position: float) -> float:
        position = max(0.0, min(1.0, position))
        if self.curve == "exp":
            return self.minimum * (self.maximum / self.minimum) ** position
        return self.minimum + position * (self.maximum - self.minimum)

    def set_normalized(self, position: float) -> bool:
        return self.set(self.from_normalized(position))

    @property
    def is_off(self) -> bool:
        return self.off_at_minimum and self.value <= self.minimum

    def value_text(self) -> str:
        """The value alone, with its unit or its label, e.g. "1200 Hz", "Mist", "off"."""
        if self.is_off:
            return "off"
        v = self.value
        if self.labels:
            index = int(round((v - self.minimum) / (self.step or 1)))
            return self.labels[max(0, min(len(self.labels) - 1, index))]
        text = f"{v:.0f}" if abs(v) >= 100 or self.step else f"{v:.3g}"
        return f"{text} {self.unit}".strip()

    def display(self) -> str:
        if self.is_off:
            return f"{self.name} off"
        return f"{self.name} {self.value_text()}"


class ParameterRegistry:
    def __init__(self, parameters=()):
        self._params: dict[str, Parameter] = {}
        for p in parameters:
            self.add(p)

    def add(self, parameter: Parameter) -> None:
        if parameter.id in self._params:
            raise ValueError(f"duplicate parameter {parameter.id}")
        self._params[parameter.id] = parameter

    def __getitem__(self, pid: str) -> Parameter:
        return self._params[pid]

    def __contains__(self, pid: str) -> bool:
        return pid in self._params

    def ids(self) -> list[str]:
        return list(self._params)

    def value(self, pid: str) -> float:
        return self._params[pid].value


SHARED_PARAMETER_IDS = ("master.volume", "input.gain", "input.dry")


def global_parameters(initial_master_db: float = -18.0) -> list[Parameter]:
    """Parameters shared by every instrument (Stage 1)."""
    return [Parameter("master.volume", "Master volume", -60.0, 0.0, initial_master_db, "lin", "dB"),
            Parameter("input.gain", "Input gain", -24.0, 24.0, 0.0, "lin", "dB"),
            Parameter("input.dry", "Dry monitoring", -60.0, 0.0, -60.0, "lin", "dB",
                      off_at_minimum=True)]


def build_parameters(instrument_cls, initial_master_db: float = -18.0) -> ParameterRegistry:
    """The registry the framework uses while `instrument_cls` is played: the instrument's
    own parameters first (in its order), then the shared ones."""
    return ParameterRegistry(list(instrument_cls.parameters()) + global_parameters(initial_master_db))
