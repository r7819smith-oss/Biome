"""The computer's audio devices (milestone AO-A: the audio output chooser).

Roy, 2026-12-04: the Mac mini kept playing through the monitor's speaker after he chose
headphones in the Mac's Sound settings, because the audio server stays on the device it
opened when it started. BIOME now asks macOS which devices exist and which are the
current default input and output, so it can restart only its audio server when the
default changes, or open the output Roy chooses on the System page.

macOS only, through Apple's Core Audio hardware API (CoreAudio.framework,
AudioHardware.h and AudioHardwareBase.h), called with ctypes, so nothing new is
installed:

- AudioObjectGetPropertyDataSize / AudioObjectGetPropertyData on the system object
  (kAudioObjectSystemObject = 1) for kAudioHardwarePropertyDevices ('dev#'),
  kAudioHardwarePropertyDefaultOutputDevice ('dOut') and ...DefaultInputDevice ('dIn ');
- per device, kAudioDevicePropertyDeviceName ('name', a C string). This is the name
  scsynth matches for `-H` (SuperCollider's SC_CoreAudio.cpp reads the same property),
  so it keeps details such as the trailing space in "USB Audio CODEC ";
- kAudioDevicePropertyStreams ('stm#') in the input ('inpt') and output ('outp')
  scopes: a device with streams in a scope can record or play.

Elsewhere (Linux, the Raspberry Pi) the functions return nothing and BIOME keeps
using the system's default devices, as before.
"""

from __future__ import annotations

import ctypes
import struct
import sys
from dataclasses import dataclass


def _code(text: str) -> int:
    return struct.unpack(">I", text.encode("ascii"))[0]


SYSTEM_OBJECT = 1
DEVICES, DEFAULT_OUT, DEFAULT_IN = _code("dev#"), _code("dOut"), _code("dIn ")
NAME, STREAMS = _code("name"), _code("stm#")
NOMINAL_RATE = _code("nsrt")        # kAudioDevicePropertyNominalSampleRate, a Float64
GLOBAL, INPUT, OUTPUT = _code("glob"), _code("inpt"), _code("outp")
ELEMENT_MAIN = 0


@dataclass(frozen=True)
class AudioDevice:
    name: str           # exactly as Core Audio (and scsynth) names it
    inputs: bool
    outputs: bool

    @property
    def label(self) -> str:
        return self.name.strip()


class _Address(ctypes.Structure):
    _fields_ = [("selector", ctypes.c_uint32), ("scope", ctypes.c_uint32),
                ("element", ctypes.c_uint32)]


class CoreAudio:
    """A thin ctypes binding to the four calls BIOME needs. Raises OSError if the
    framework cannot be loaded."""

    def __init__(self):
        lib = ctypes.cdll.LoadLibrary("/System/Library/Frameworks/CoreAudio.framework/CoreAudio")
        self._size = lib.AudioObjectGetPropertyDataSize
        self._size.argtypes = [ctypes.c_uint32, ctypes.POINTER(_Address), ctypes.c_uint32,
                               ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
        self._size.restype = ctypes.c_int32
        self._get = lib.AudioObjectGetPropertyData
        self._get.argtypes = [ctypes.c_uint32, ctypes.POINTER(_Address), ctypes.c_uint32,
                              ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32), ctypes.c_void_p]
        self._get.restype = ctypes.c_int32

    def size(self, obj: int, selector: int, scope: int = GLOBAL) -> int:
        addr, n = _Address(selector, scope, ELEMENT_MAIN), ctypes.c_uint32(0)
        if self._size(obj, ctypes.byref(addr), 0, None, ctypes.byref(n)) != 0:
            return 0
        return n.value

    def data(self, obj: int, selector: int, scope: int = GLOBAL) -> bytes:
        n = self.size(obj, selector, scope)
        if n == 0:
            return b""
        addr, size, buf = _Address(selector, scope, ELEMENT_MAIN), ctypes.c_uint32(n), \
            ctypes.create_string_buffer(n)
        if self._get(obj, ctypes.byref(addr), 0, None, ctypes.byref(size), buf) != 0:
            return b""
        return buf.raw[:size.value]


_core = None


def _api():
    global _core
    if sys.platform != "darwin":
        return None
    if _core is None:
        try:
            _core = CoreAudio()
        except OSError:
            _core = False
    return _core or None


def _ids(raw: bytes) -> list[int]:
    return list(struct.unpack(f"<{len(raw) // 4}I", raw[:len(raw) // 4 * 4]))


def _name(api, device: int) -> str:
    return api.data(device, NAME).split(b"\0", 1)[0].decode("utf-8", "replace")


def devices(api=None) -> list[AudioDevice]:
    """Every audio device, in Core Audio's order."""
    api = api or _api()
    if api is None:
        return []
    out = []
    for d in _ids(api.data(SYSTEM_OBJECT, DEVICES)):
        name = _name(api, d)
        if name:
            out.append(AudioDevice(name, api.size(d, STREAMS, INPUT) > 0,
                                   api.size(d, STREAMS, OUTPUT) > 0))
    return out


def defaults(api=None) -> tuple[str | None, str | None]:
    """(default input name, default output name), or (None, None) if unknown."""
    api = api or _api()
    if api is None:
        return None, None
    names = []
    for selector in (DEFAULT_IN, DEFAULT_OUT):
        ids = _ids(api.data(SYSTEM_OBJECT, selector))
        names.append(_name(api, ids[0]) if ids and ids[0] else None)
    return names[0], names[1]


def nominal_rates(names, api=None) -> dict[str, float]:
    """The sample rate each named device is set to in Audio MIDI Setup (Core Audio's
    kAudioDevicePropertyNominalSampleRate, 'nsrt', a Float64); a device it cannot read is
    left out. Empty away from macOS."""
    api = api or _api()
    if api is None:
        return {}
    wanted = {n.strip(): n for n in names if n}
    out = {}
    for d in _ids(api.data(SYSTEM_OBJECT, DEVICES)):
        label = _name(api, d).strip()
        raw = api.data(d, NOMINAL_RATE)
        if label in wanted and len(raw) >= 8:
            out[wanted[label]] = struct.unpack("<d", raw[:8])[0]
    return out


def rate_warning(rates: dict[str, float], target: float, running: float | None = None) -> str:
    """A plain sentence when the input and output devices are set to different rates, or
    not to `target` (BIOME is built for 48 kHz); "" when all is well or unknown."""
    if not rates:
        return ""
    shown = {n.strip(): r for n, r in rates.items()}
    parts = ", ".join(f"{n} {r / 1000:g} kHz" for n, r in shown.items())
    values = set(round(r) for r in shown.values())
    if len(values) > 1:
        return f"The input and output are set to different rates ({parts}). Set both to {target / 1000:g} kHz in Audio MIDI Setup."
    if any(abs(r - target) > 1 for r in shown.values()):
        return f"The audio runs at {next(iter(shown.values())) / 1000:g} kHz, not {target / 1000:g} kHz ({parts}). Set it to {target / 1000:g} kHz in Audio MIDI Setup."
    return ""
