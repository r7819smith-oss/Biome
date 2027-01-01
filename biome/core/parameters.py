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
        if abs(v) >= 100 or self.step:
            text = f"{v:.0f}"
        elif self.minimum < 0 < self.maximum and not self.unit:   # centred (tone, 2G): +0.25
            text = f"{v:+.2f}" if abs(v) >= 0.005 else "0"
        else:
            text = f"{v:.3g}"
        return f"{text} {self.unit}".strip()

    def display(self) -> str:
        if self.is_off:
            return f"{self.name} off"
        return f"{self.name} {self.value_text()}"


NOTIFY_STEP = 0.02       # 0.11.0a1: an instrument hears of a climate lean only when it has moved this much


class ParameterRegistry:
    def __init__(self, parameters=()):
        self._params: dict[str, Parameter] = {}
        self.lean: dict[str, float] = {}       # 0.11.0a1: climate leans (normalised), see set_lean
        self._told: dict[str, float] = {}
        for p in parameters:
            self.add(p)
        for own, shared in FOLLOWED_IDS.items():        # 0.10.6a4: the instrument's own is the global one
            if own in self._params and shared in self._params:
                self._params[own] = self._params[shared]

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
        """The setting as the instrument should use it: the player's own value plus the climate's
        small lean (0.11.0a1), kept inside the setting's own range. Screens, presets and scenes
        read `Parameter.value` and so always see the player's own setting."""
        p = self._params[pid]
        lean = self.lean.get(pid)
        if not lean:
            return p.value
        return p.from_normalized(p.normalized() + lean) if not p.step else \
            p._clean(p.from_normalized(p.normalized() + lean))

    def set_lean(self, lean: dict, when_on=(), up_only=()) -> list:
        """Replace the climate's leans ({id: change in normalised position}). Returns the ids whose lean
        moved by at least NOTIFY_STEP since the instrument was last told (so it is told at most a few times
        a second, only about what really changed). `when_on`: settings leaned only while the player's own
        value is above its minimum (a feature the player has switched on is shaped, never switched on).
        `up_only`: settings that may only be leaned upwards (never faster than the player's own)."""
        lean = {pid: v for pid, v in lean.items() if pid in self._params
                and not (pid in when_on and self._params[pid].value <= self._params[pid].minimum)
                and not (pid in up_only and v < 0)}
        self.lean = {pid: v for pid, v in lean.items() if abs(v) > 1e-4}
        told = []
        for pid in set(self.lean) | set(self._told):
            now, then = self.lean.get(pid, 0.0), self._told.get(pid, 0.0)
            if abs(now - then) >= NOTIFY_STEP:
                told.append(pid)
                self._told[pid] = now
        self._told = {pid: v for pid, v in self._told.items() if abs(v) > 1e-4}
        return told


KEY_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
SCALE_NAMES = ("Minor pentatonic", "Major pentatonic", "Dorian", "Harmonic series")

#: 0.10.6a4 (Roy): one Tempo, Key and Scale for the whole of BIOME. An instrument's own tempo, key and
#: scale are the very same Parameter object as the global one (the registry aliases them), so every
#: instrument that has them follows it, in presets nothing is saved for them and a scene stores them once.
MUSIC_IDS = ("music.tempo", "music.key", "music.scale")
FOLLOWED_IDS = {f"{inst}.{kind}": f"music.{kind}"
                for inst, kinds in (("mycelium", ("tempo", "key", "scale")), ("orbital", ("tempo", "key", "scale")),
                                    ("resonance", ("tempo", "key", "scale")), ("sediment", ("tempo",)),
                                    ("prism", ("tempo",)))
                for kind in kinds}
#: 0.11.0a1 (Living Ecosystems, Stage A): the four climate dials, -1 to +1, centre = neutral (no effect).
CLIMATE_IDS = ("climate.energy", "climate.density", "climate.stability", "climate.rate")
#: 0.11.3a1 (Stage C): the instruments' relationships. Each Strength is 0 (off, the default) to 1; the master switch bypasses all.
CONNECT_IDS = ("connect.master", "connect.struck", "connect.shelter", "connect.remember", "connect.replay")
#: 0.12.0a1 (Stage D): weather.now picks the weather (0 none, 1 Bloom, 2 Stillness, 3 Frost, 4 Storm); Intensity is how strong
WEATHER_IDS = ("weather.now", "weather.intensity", "climate.reach", "weather.auto",
               "memory.on", "memory.strength", "memory.fast", "memory.scenes")   # 0.12.40a1 (Stage E1): musical memory, silent scrapbook. 0.12.0a3: climate.reach, how far the climate leans every instrument (0.5x to 2x)
SHARED_PARAMETER_IDS = ("master.volume", "input.gain", "input.dry", "bed.level", "bed.fade") + MUSIC_IDS + CLIMATE_IDS + CONNECT_IDS \
    + WEATHER_IDS \
    + tuple(FOLLOWED_IDS)


def global_parameters(initial_master_db: float = -18.0) -> list[Parameter]:
    """Parameters shared by every instrument (Stage 1)."""
    return [Parameter("master.volume", "Master volume", -60.0, 0.0, initial_master_db, "lin", "dB"),
            Parameter("input.gain", "Input gain", -24.0, 24.0, 0.0, "lin", "dB"),
            Parameter("input.dry", "Dry monitoring", -60.0, 0.0, -60.0, "lin", "dB",
                      off_at_minimum=True),
            # BG-A: the instrument kept playing in the background (Shift + fader 8)
            Parameter("bed.level", "Background level", -40.0, 6.0, -6.0, "lin", "dB",
                      off_at_minimum=True),
            # 0.6.0a4 (Roy): how long levels and effects take to change when the front
            # and background instruments change places
            Parameter("bed.fade", "Swap fade", 0.5, 20.0, 8.0, "lin", "s"),
            Parameter("music.tempo", "Tempo", 40.0, 200.0, 90.0, unit="bpm", step=1),
            Parameter("music.key", "Key", 0, 11, 9, step=1, labels=KEY_NAMES),
            Parameter("music.scale", "Scale", 0, len(SCALE_NAMES) - 1, 0, step=1, labels=SCALE_NAMES),
            Parameter("climate.energy", "Energy", -1.0, 1.0, 0.0),
            Parameter("climate.density", "Density", -1.0, 1.0, 0.0),
            Parameter("climate.stability", "Stability", -1.0, 1.0, 0.0),
            Parameter("climate.rate", "Rate of change", -1.0, 1.0, 0.0),
            Parameter("connect.master", "Connections", 0, 1, 1, step=1, labels=("Off", "On")),
            Parameter("connect.struck", "Struck: ORBITAL strikes RESONANCE", 0.0, 1.0, 0.0),
            Parameter("connect.shelter", "Shelter: MYCELIUM and ORBITAL (- compete, + help)", -1.0, 1.0, 0.0),
            Parameter("connect.remember", "Remembering: RESONANCE and SEDIMENT", 0.0, 1.0, 0.0),
            Parameter("connect.replay", "Remembering replay: strikes bring back fragments", 0.0, 1.0, 0.0),
            Parameter("weather.now", "Weather", 0, 4, 0, step=1, labels=("Clear", "Bloom", "Stillness", "Frost", "Storm")),
            Parameter("weather.intensity", "Weather intensity", 0.0, 1.0, 0.5),
            Parameter("climate.reach", "Climate reach", 0.5, 2.0, 2.0, "exp", "x"),
            Parameter("weather.auto", "Autonomous weather", 0, 1, 0, step=1, labels=("Off", "On")),
            Parameter("memory.on", "Musical memory", 0, 1, 0, step=1, labels=("Off", "On")),
            Parameter("memory.strength", "Memory strength", 0.0, 1.0, 0.5),
            Parameter("memory.fast", "TEST ONLY: fast memory", 0, 1, 0, step=1, labels=("Off", "On")),
            Parameter("memory.scenes", "Scenes keep the memory", 0, 1, 0, step=1, labels=("Off", "On"))]


#: Shared effects (2E): framework parameters an instrument gets when it sets
#: `Instrument.effects` (its default values). They belong to that instrument, so they are
#: saved in its presets and kept when switching, unlike master volume.
EFFECT_IDS = {"fx.reverb": "reverb", "fx.delay": "delay", "fx.reverb_size": "size",
              "fx.delay_time": "time", "fx.delay_feedback": "feedback"}


def effect_parameters(defaults: dict) -> list[Parameter]:
    d = {"fx.reverb": 0.0, "fx.delay": 0.0, "fx.reverb_size": 0.75, "fx.delay_time": 0.45,
         "fx.delay_feedback": 0.4, **defaults}
    return [Parameter("fx.reverb", "Reverb send", 0.0, 1.0, d["fx.reverb"]),
            Parameter("fx.delay", "Delay send", 0.0, 1.0, d["fx.delay"]),
            Parameter("fx.reverb_size", "Reverb size", 0.0, 1.0, d["fx.reverb_size"]),
            Parameter("fx.delay_time", "Delay time", 0.05, 2.0, d["fx.delay_time"], "exp", "s"),
            Parameter("fx.delay_feedback", "Delay feedback", 0.0, 0.85, d["fx.delay_feedback"])]


def build_parameters(instrument_cls, initial_master_db: float = -18.0) -> ParameterRegistry:
    """The registry the framework uses while `instrument_cls` is played: the instrument's
    own parameters first (in its order), its shared-effect sends if it uses them (2E),
    then the shared ones."""
    effects = getattr(instrument_cls, "effects", None)
    extra = effect_parameters(effects) if effects is not None else []
    return ParameterRegistry(list(instrument_cls.parameters()) + extra +
                             global_parameters(initial_master_db))
