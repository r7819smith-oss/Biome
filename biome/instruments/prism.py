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

Operations (PR-B, PR-C): each band has one operation at a time, chosen by the pad column: 1
Original, 2 Freeze (hold the band's last second or two: by default a slow, soft, wide hum that fades in and out over the Freeze time; "Classic" is the older held tone), 3 Stretch (the band slowed
down, up to sixteen times), 4 Pitch shift (up to an octave either way), 5 Smear (the spectrum
blurred across neighbouring frequencies), 6 Pulse (gated in time with the tempo), 7 Scatter (short
grains from the last two seconds, each with its own pitch and place in the stereo picture), 8
Regenerate (the band fed back through a delay). Each has a Movement knob (the Launch Control's
middle knob of that strip): Pulse rate, Scatter pitch stray, Regenerate delay time. The pad's velocity sets the intensity, pressure
changes it while the pad is held, and the operation stays on when you let go (press Original to
undo it). Pitch shift: the pad's pressure shifts up; hold the Launchpad's Shift (top left) for down.

Launchpad Pro MK3: rows are bands (the top row is the highest), each row a bar of light that
follows that band's output with the chosen operation lit. The row under the grid
(track_select_1-8) mutes bands 1-8. Solo (left_4): hold it and press a row's pad to latch a solo
on that band, again to release. Clear (left_3) brings every band back (Original, unmuted, no
solo, centred).
Launch Control XL 3 (0.10.6a1, sparse layout): faders 1-4 turn the band pairs (1-2, 3-4, 5-6, 7-8)
down, fader 5 Source level, 6 delay, 7 reverb, 8 master; the top knobs of strips 1-8 are each band's
operation intensity; strip 6 middle Delay feedback, bottom Delay time; strip 7 bottom Reverb size.
Pro MK3: Fixed Length (left_6) switches the Instrument source on and off, Shift + Fixed Length switches Line in. Output level, Band
shift, Sound speed, Tempo, Movement and stereo positions are on the Controls page; the buttons
(mute, Sound, Line in, Clear, Keep ...) are on the Launchpad and the screen.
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
FADER_UNITY = 0.8               # a band fader at 80% of its travel is unity gain (0 dB)
FADER_FLOOR_DB = -48.0          # ... and at the bottom -48 dB, then silence; 100% is +12 dB
FADER_OFF = 0.02                # the lowest part of the travel is silent
SOLO_HOLD_S = 0.35              # holding a row's first (Original) pad this long solos the band
ATTACK_S = 0.5
RELEASE_S = 0.6
FEEDBACK_WARNING = ("Line in is on. Use headphones, or keep the input away from the speakers: "
                    "a microphone near them can feed back. PRISM's output is limited, but turn "
                    "Source level down first.")
BAND_WARM_S = 0.45              # a band's synth runs this long before its result is heard (its ring
                                # buffer fills with the live sound, as at a fresh start)
FREEZE_FULL_MAX = 4             # smooth Freezes that use the full synth at once; more use the lite one
FREEZE_TAIL_S = 0.7             # a smooth Freeze synth keeps running this long after its fade (Freeze time) ends
BAND_IDLE_S = 1.5               # a band back on Original keeps its synth this long, then it is paused
METER_STALE_S = 0.6             # without fresh meter replies the picture settles to silence
OPERATIONS = ("Original", "Freeze", "Stretch", "Pitch", "Smear", "Pulse", "Scatter", "Regenerate")
OPERATIONS_BUILT = 8            # PR-B built columns 1-4 (Original, Freeze, Stretch, Pitch), PR-C 5-8
OP_SHORT = ("", "Frz", "Str", "Pch", "Sme", "Pul", "Sca", "Reg")
MIN_INTENSITY = 0.2             # a soft press still does something
REFREEZE_GAP_S = 0.15           # pressing Freeze on a frozen band takes a new picture after this gap
SHIFT_TAP_S = 0.5               # a Launch Control Shift press this short, alone, latches layer 2
KNOB_LAYER = False            # 0.10.6a1: no Shift knob layer on the Launch Control (sparse layout); True brings it back
#: Knob layer 2 (Launch Control Shift): the top knobs' second meaning.
SECOND = {"it_1": "in_level", "it_2": "level", "it_3": "shift", "it_4": "speed", "it_5": "tempo",
          "band_7": "prism.level", "band_8": "master.volume"}    # a value with a dot is a whole id


def fader_gain(position: float) -> float:
    """A band fader's travel 0-1 as a gain: decibels, so the whole travel is useful. 80% is unity,
    100% is +12 dB, 0% silence (the lowest 2% fade out, the rest runs from -48 dB)."""
    if position <= FADER_OFF:
        return 0.0
    db = FADER_FLOOR_DB + position * (-FADER_FLOOR_DB / FADER_UNITY)
    return 10 ** (db / 20) * min(1.0, (position - FADER_OFF) / 0.06)


def band_of_row(y: int) -> int:
    """The band (0 lowest) a Launchpad row shows: the top row is the highest."""
    return BANDS - 1 - y


def crossovers(shift: float) -> tuple:
    """The seven crossover frequencies for a Band shift position 0-1 (0.5 as the spec)."""
    mult = 2 ** ((shift - 0.5) * 2)
    return tuple(min(18000.0, max(30.0, f * mult)) for f in BAND_EDGES[1:-1])


# 0.10.0 (Roy: "choose which instruments it affects: one, several, all or just the line in"): a tick
# for every other instrument that can play. PRISM hears the ticked ones that are playing (up to four).
FROM_INSTRUMENTS = (("test_voice", "Test voice"), ("mycelium", "MYCELIUM"), ("sediment", "SEDIMENT"),
                    ("orbital", "ORBITAL"), ("resonance", "RESONANCE"))
LENS_SLOTS = 4


class Prism(Instrument):
    clear_on_release = True        # 0.10.1a22: Clear + a scene button clears a scene, so Clear acts on release
    id = "prism"
    name = "PRISM"
    concept = "Sound decomposition"
    palette = ((128, 80, 200), (200, 150, 230))             # violet, spectral (spec §8)
    sounding_word = "band"
    effects = {"fx.reverb": 0.15, "fx.delay": 0.0, "fx.reverb_size": 0.7,
               "fx.delay_time": 0.45, "fx.delay_feedback": 0.3}
    has_living_state = False   # a scene only changes its settings: they glide over the Swap fade
    dsp_cost = 14.0       # % of the Mac mini one copy adds (0.10.1a3: bands on Original are paused; every band busy is still about 20%)
    can_blend = True      # 0.9.0a9: two copies may sound at once (a scene bleeding in)
    climate_silent = True        # 0.11.1a1: its pass re-reads every setting; parameter_changed would un-silence it after All off
    not_in_presets = ("prism.sample", "prism.live", "prism.lens", "prism.replace", "prism.keep", "prism.direct") \
        + tuple(f"prism.from_{i}" for i, _ in FROM_INSTRUMENTS) \
        + tuple(f"prism.zone_{z + 1}" for z in range(4))      # routing, and the Launch Control's live mixer faders
    sample_slots = {"source": "Source sound"}               # the button reads "Use for Source"

    def __init__(self, host):
        super().__init__(host)
        self.node = None                    # the one synth that does everything
        self._opg: dict = {}                # band -> an operation change gliding in (see take_step_glide)
        self._own = False
        self._sent: dict = {}               # what the synth was last given
        # 0.10.1a3: one synth per band does its operations; it is paused while the band is on
        # Original (state per band: node, running, heard, since when it was idle / warming)
        self._slot = None
        self._bands: list = []
        self._active = False
        self._off = False                   # all-off pressed: stay silent until touched again
        self.muted: set = set()
        self.solo: set = set()              # latched on the screen
        self.pressing: dict = {}            # (device, x, y) -> (band, operation) of a pad held down
        self.peak: dict = {}                # (device, x, y) -> the hardest amount of that pad's press
        self.original_down: dict = {}       # (device, x, y) -> (band, time) of a held Original pad
        self.momentary: set = set()         # bands soloed while their Original pad is held
        self.solo_hold = False              # Pro MK3 Solo held: a row pad latches a solo
        self.modifier = False               # Pro MK3 Shift held: Pitch goes down
        self.shift = False                  # Launch Control Shift held (knob layer 2)
        self.layer2 = False                 # ... or latched by a quick tap
        self._shift_down: float | None = None
        self._shift_used = False
        self._refreeze: dict = {}           # band -> time to switch Freeze back on
        self.solo_armed = False             # screen Solo: the next band tap latches a solo
        self.sound = GrainSound(self, "PRISM source", SOURCE_SOUND_DEFAULT, SOURCE_SOUND_MAX_S)
        self.meters = (0.0,) * 16           # band levels: source 0-7, output 8-15
        self._told_hold = False
        self._told_empty = False
        self._buf = 100                     # the sound's buffer once it has loaded

    # Description --------------------------------------------------------------

    @classmethod
    def parameters(cls) -> list:
        params = [
            Parameter("prism.sample", "Sound", 0, 1, 0, step=1,
                      labels=("Off", "On")),
            Parameter("prism.live", "Line in", 0, 1, 0, step=1,
                      labels=("Off", "On")),
            Parameter("prism.lens", "Instrument",
                      0, 1, 1, step=1, labels=("Off", "On")),
            Parameter("prism.replace", "Instrument heard", 0, 1, 0, step=1, labels=("Blend", "Replace")),
            *[Parameter(f"prism.from_{i}", f"Hear {n}", 0, 1, 1, step=1, labels=("Off", "On"))
              for i, n in FROM_INSTRUMENTS],
            Parameter("prism.in_level", "Source level", 0.0, 1.0, 0.5),
            Parameter("prism.level", "Output level", 0.0, 1.0, 0.7),
            Parameter("prism.speed", "Sound speed", 0.25, 2.0, 1.0, curve="exp"),
            Parameter("prism.shift", "Band shift",
                      0.0, 1.0, 0.5),
        ]
        for i in range(BANDS):
            params.append(Parameter(f"prism.band_{i + 1}", f"Band {i + 1} level ({BAND_NAMES[i]})",
                                    0.0, 1.0, FADER_UNITY))
        for z in range(BANDS // 2):                  # 0.10.6a1: Launch Control faders 1-4 move band pairs
            params.append(Parameter(f"prism.zone_{z + 1}", f"Bands {2 * z + 1}-{2 * z + 2} level",
                                    0.0, 1.0, FADER_UNITY))
        for i in range(BANDS):
            params.append(Parameter(f"prism.pos_{i + 1}", f"Band {i + 1} position ({BAND_NAMES[i]})",
                                    -1.0, 1.0, 0.0))
        for i in range(BANDS):                       # PR-B
            params.append(Parameter(f"prism.op_{i + 1}", f"Band {i + 1} operation ({BAND_NAMES[i]})",
                                    0, OPERATIONS_BUILT - 1, 0, step=1, labels=OPERATIONS))
        for i in range(BANDS):                       # PR-C: what the middle knob does depends on the operation
            params.append(Parameter(f"prism.mv_{i + 1}", f"Band {i + 1} movement", 0.0, 1.0, 0.5))
        for i in range(BANDS):
            params.append(Parameter(f"prism.it_{i + 1}", f"Band {i + 1} amount", 0.0, 1.0, 0.5))
        params.append(Parameter("prism.keep", "Keep amount", 0, 1, 1, step=1, labels=("Off", "On")))
        params.append(Parameter("prism.tempo", "Tempo (Pulse)", 40.0, 200.0, 100.0, unit="bpm", step=1))
        # 0.10.2a1 (PRISM-G1, Roy's tone direction): Freeze is smooth by default; "Classic" is the
        # old held, scrambled frame (the factory preset Frozen halo keeps it).
        params.append(Parameter("prism.freeze_classic", "Freeze", 0, 1, 0, step=1,
                                labels=("Smooth", "Classic")))
        params.append(Parameter("prism.freeze_time", "Freeze time", 0.5, 8.0, 3.0, unit="s"))
        # 0.10.2a2 (PRISM-G2): gentler blends. Gentle mixes an operation in as a share that follows the
        # knob softly (the lower half is a little of the effect) and glides over Blend time; Classic is
        # the older mix (nearly all effect from a light touch, a 0.1 s glide), kept by the older factory presets.
        params.append(Parameter("prism.gentle", "Blend", 0, 1, 1, step=1, labels=("Classic", "Gentle")))
        params.append(Parameter("prism.blend_time", "Blend time", 0.5, 8.0, 2.0, unit="s"))
        # 0.10.2a3 (PRISM-G3): one master amount for every band's operation, and how much of the
        # instrument PRISM listens to is still heard directly beside PRISM's own sound.
        params.append(Parameter("prism.lens_amount", "Lens amount", 0.0, 1.0, 1.0))
        params.append(Parameter("prism.direct", "Instrument heard direct", 0.0, 1.0, 1.0))
        return params

    @classmethod
    def describe_controls(cls, mapping: dict) -> str:
        return ("PRISM: eight bands, the lowest on the bottom row of the Launchpad, the highest on the "
                "top. Pad columns: Original, Freeze, Stretch, Pitch (more come later); press harder for "
                "more, the operation stays on until you press Original. The row under the grid mutes "
                "bands, hold a row's first pad to solo it, or Solo plus a row pad latches a solo, Clear brings everything back. Launch "
                "Control: faders 1-4 turn the band pairs (1-2, 3-4, 5-6, 7-8) down, fader 5 is Source level, 6 delay, 7 reverb, 8 master; "
                "the top knobs are each band's intensity. Output level, Band shift, Sound speed, movement and stereo positions are on the Controls page. Sources: the looped sound (Samples page, Use for Source) and the line "
                "in (off at start; headphones advised).")

    def control_groups(self) -> tuple:
        return (("Source", None, ("prism.sample", "prism.live", "prism.lens", "prism.replace", "prism.direct",
                                  *(f"prism.from_{i}" for i, _ in FROM_INSTRUMENTS), "prism.in_level", "prism.speed",
                                  "prism.level", "prism.shift")),
                ("Levels", None, tuple(f"prism.zone_{z + 1}" for z in range(BANDS // 2))
                 + tuple(f"prism.band_{i + 1}" for i in range(BANDS))),
                ("Position", None, tuple(f"prism.pos_{i + 1}" for i in range(BANDS))),
                ("Operations", None, tuple(f"prism.op_{i + 1}" for i in range(BANDS))
                 + tuple(f"prism.it_{i + 1}" for i in range(BANDS))
                 + tuple(f"prism.mv_{i + 1}" for i in range(BANDS))
                 + ("prism.tempo", "prism.freeze_classic", "prism.freeze_time", "prism.gentle", "prism.blend_time", "prism.lens_amount")),
                ("Space", None, ("fx.reverb", "fx.reverb_size", "fx.delay", "fx.delay_time",
                                 "fx.delay_feedback", "master.volume")))

    # Life cycle ---------------------------------------------------------------

    def activate(self) -> None:
        self._active, self._off = True, False

    def deactivate(self) -> None:
        self._active = False
        self.release_all()
        self.pressing.clear()
        self.peak.clear()
        self.original_down.clear()
        self.momentary.clear()
        self.solo_hold = self.modifier = self.shift = self.layer2 = False
        self.solo_armed = False

    def release_all(self) -> None:
        node, self.node = self.node, None
        self._sent = {}
        self._off = True
        e = self.engine
        self._free_bands(RELEASE_S + 0.3)
        if node is not None and e is not None and hasattr(e, "synth_release"):
            e.synth_release(node, RELEASE_S)
        self.meters = (0.0,) * 16

    def release_resources(self) -> None:
        self.sound.release()
        node, self.node = self.node, None
        e = self.engine
        self._free_bands(0.3)
        if node is not None and e is not None and hasattr(e, "synth_kill"):
            e.synth_kill(node, 0.1)

    def engine_replaced(self) -> None:
        self.sound.forget()
        self.node = None
        self._sent = {}
        self._slot, self._bands = None, []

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

    @property
    def lens_on(self) -> bool:
        return bool(int(self.params.value("prism.lens")))

    @property
    def replace_on(self) -> bool:
        return bool(int(self.params.value("prism.replace")))

    def lens_sources(self) -> list:
        """(instrument id, lane bus) of the ticked instruments that are playing now, up to four."""
        find = getattr(self.host, "other_buses", None)
        found = find(self.host) if callable(find) else []
        return [(iid, bus) for iid, bus in found
                if iid in dict(FROM_INSTRUMENTS) and int(self.params.value(f"prism.from_{iid}"))][:LENS_SLOTS]

    def lens_bus(self):
        """The lane bus of the first ticked instrument that is playing, or None."""
        found = self.lens_sources()
        return found[0][1] if found else None

    def hear_state(self) -> tuple:
        """(id, name, ticked, playing) for each instrument PRISM can hear."""
        find = getattr(self.host, "other_buses", None)
        playing = {i for i, _ in (find(self.host) if callable(find) else [])}
        return tuple((i, n, bool(int(self.params.value(f"prism.from_{i}"))), i in playing)
                     for i, n in FROM_INSTRUMENTS)

    def silences_other(self) -> bool:
        return self.lens_on and self.replace_on and self.lens_bus() is not None

    def direct_share(self, other) -> float:
        """0.10.2a3: how much of `other`'s own lane is still heard beside PRISM: 0 on Replace, else the
        Instrument heard direct setting (1 is as before), for an instrument PRISM takes in."""
        if not (self.lens_on and type(other).id in {i for i, _ in self.lens_sources()}):
            return 1.0
        return 0.0 if self.replace_on else float(self.params.value("prism.direct"))

    def silences(self, other) -> bool:
        """Replace: an instrument PRISM takes in is heard only through PRISM."""
        return self.lens_on and self.replace_on and type(other).id in {i for i, _ in self.lens_sources()}

    @property
    def keep_on(self) -> bool:
        return bool(int(self.params.value("prism.keep")))

    def solos(self) -> set:
        return self.solo | self.momentary

    def band_audible(self, i: int) -> bool:
        solos = self.solos()
        return i in solos if solos else i not in self.muted

    def band_gain(self, i: int) -> float:
        """What the synth is told for a band: its level (tapered) if it is audible, else 0.
        A solo overrides the mutes."""
        if not self.band_audible(i):
            return 0.0
        # 0.10.6a1: a Launch Control fader moves a pair of bands (zone 1 = bands 1-2 ...); it only
        # turns them down (at most unity), so a band's own level stays the ceiling.
        zone = min(1.0, fader_gain(self.params.value(f"prism.zone_{i // 2 + 1}")))
        return fader_gain(self.params.value(f"prism.band_{i + 1}")) * zone

    def _wanted(self) -> dict:
        v = self.params.value
        buf = self.sound.buffer() if self.sample_on else None
        sources = self.lens_sources() if self.lens_on else []
        lens_bus = sources[0][1] if sources else None
        if buf is not None:
            self._buf = buf
        want = {"s_sample": 1.0 if buf is not None else 0.0,
                "s_live": 1.0 if self.live_on else 0.0,
                "s_lens": 1.0 if lens_bus is not None else 0.0,
                "lens_bus": float(lens_bus if lens_bus is not None else 0),
                "buf": float(self._buf),
                "rate": v("prism.speed"), "in_level": v("prism.in_level"),
                "amp": v("prism.level"), "shift": v("prism.shift")}
        for i in range(BANDS):
            want[f"g{i + 1}"] = self.band_gain(i)
            want[f"p{i + 1}"] = v(f"prism.pos_{i + 1}")
        want["tempo"] = v("prism.tempo")
        for k in range(1, LENS_SLOTS):                  # the 2nd to 4th ticked instrument
            have = k < len(sources)
            want[f"s_lens{k + 1}"] = 1.0 if have else 0.0
            want[f"lens_bus{k + 1}"] = float(sources[k][1] if have else 0)
        return want

    def _push(self) -> None:
        """Start the synth if it is not running; otherwise send only what changed."""
        e = self.engine
        if e is None or not hasattr(e, "synth_on"):
            return
        want = self._wanted()
        if self.node is None:
            self._start_bands(e)
            want.update(self._band_main_values(time.monotonic()))
            self.node = e.synth_on("biome_prism", dict(want, attack=ATTACK_S, **self._bus_values()))
            self._sent = dict(want)
            self._push_bands(e)
            return
        want.update(self._band_main_values(time.monotonic()))
        self._push_bands(e)
        changed = {k: x for k, x in want.items() if self._sent.get(k) != x}
        if changed:
            e.synth_set(self.node, changed)
            self._sent.update(changed)

    # The band synths (0.10.1a3) ------------------------------------------------

    def _bus_values(self) -> dict:
        e = self.engine
        if self._slot is None or not hasattr(e, "prism_slot_buses"):
            return {}
        base, beat = e.prism_slot_buses(self._slot)
        return {"bus_base": base, "beat_bus": beat}

    def _start_bands(self, e) -> None:
        """Eight band synths, started paused. Without them (a test engine, or no free copy)
        every band simply passes straight through."""
        self._slot, self._bands = None, []
        if not hasattr(e, "prism_band_on"):
            return
        slot = e.prism_slot_take()
        if slot is None:
            self.log("PRISM: no free band buses; the operations are off for this copy.")
            return
        self._slot = slot
        for i in range(BANDS):
            node = e.prism_band_on(slot, i, self._band_values(i))
            band = {"node": node, "run": False, "heard": False, "warm": 0.0,
                    "idle": 0.0, "sent": dict(self._band_values(i))}
            if hasattr(e, "prism_frz_on"):            # 0.10.2a1: the smooth Freeze's own synth, paused
                band["frz"] = {"node": e.prism_frz_on(slot, i, self._frz_values(i)), "run": False,
                               "off_at": 0.0, "sent": dict(self._frz_values(i))}
            self._bands.append(band)

    def _band_values(self, i: int) -> dict:
        v = self.params.value
        return {"opIn": float(int(v(f"prism.op_{i + 1}"))), "itIn": v(f"prism.it_{i + 1}"),
                "mvIn": v(f"prism.mv_{i + 1}"), "frzClassic": float(int(v("prism.freeze_classic"))),
                "gentle": float(int(v("prism.gentle"))), "blendT": v("prism.blend_time"),
                "lensAmt": v("prism.lens_amount")}

    def _frz_values(self, i: int) -> dict:
        """What a band's smooth Freeze synth is told (0.10.2a1)."""
        v = self.params.value
        return {"opIn": float(int(v(f"prism.op_{i + 1}"))), "itIn": v(f"prism.it_{i + 1}"),
                "frzClassic": float(int(v("prism.freeze_classic"))), "frzT": v("prism.freeze_time"),
                "gentle": float(int(v("prism.gentle"))), "lensAmt": v("prism.lens_amount")}

    def _band_main_values(self, now: float) -> dict:
        """Which bands the main synth takes from their band synths. A band is heard once its
        synth has run for BAND_WARM_S, and stays heard for BAND_IDLE_S after it is back on
        Original, so its operation can fade out first."""
        out = {}
        for i in range(BANDS):
            b = self._bands[i] if i < len(self._bands) else None
            out[f"act{i + 1}"] = 1.0 if b is not None and b["heard"] else 0.0
        return out

    def _push_bands(self, e) -> None:
        """Run, pause and feed the band synths. A band whose operation is Original has its
        synth paused, which costs nothing. When a band is asked to do something its synth
        wakes first and is heard BAND_WARM_S later (its ring buffer fills with the live sound
        meanwhile, so nothing stale is heard); when it goes back to Original it is paused
        after BAND_IDLE_S, once the operation has faded out."""
        now = time.monotonic()
        for i, b in enumerate(self._bands):
            vals = self._band_values(i)
            changed = {k: x for k, x in vals.items() if b["sent"].get(k) != x}
            if changed:
                e.prism_band_set(b["node"], changed)
                b["sent"].update(vals)
            wanted = vals["opIn"] != 0
            frz_busy = self._push_frz(e, i, b, now)
            if frz_busy and not wanted and b["run"]:
                b["idle"] = 0.0                    # the band's synth stays awake while its Freeze fades out
            elif wanted:
                b["idle"] = 0.0
                if not b["run"]:
                    e.prism_band_set(b["node"], {"t_reset": 1})     # its history starts now
                    e.prism_band_run(b["node"], True)
                    b["run"], b["warm"] = True, now + BAND_WARM_S
                if not b["heard"] and now >= b["warm"]:
                    b["heard"] = True
            elif b["run"]:
                if not b["heard"]:                 # never got to be heard: stop at once
                    e.prism_band_run(b["node"], False)
                    b["run"] = False
                elif not b["idle"]:
                    # long enough for the operation to fade out over Blend time (0.10.2a2)
                    b["idle"] = now + max(BAND_IDLE_S, vals["blendT"] * vals["gentle"] + 0.5)
                elif now >= b["idle"]:
                    b["heard"] = False             # the main synth crossfades back to its own path
                    b["idle"] = now + 0.3          # ... and the band synth is paused after that
                    b["pausing"] = True
            if b.get("pausing") and not b["heard"] and b["idle"] and now >= b["idle"]:
                e.prism_band_run(b["node"], False)
                b["run"], b["pausing"], b["idle"] = False, False, 0.0

    def _push_frz(self, e, i: int, b: dict, now: float) -> bool:
        """Run, feed and pause a band's smooth Freeze synth (0.10.2a1). It runs while the band is
        on Freeze (smooth) and for the fade-out after, then is paused, so a band that is not frozen
        costs nothing for it. Returns True while it is running.
        0.10.2a2 (Roy's mini dropped out with many bands frozen): at most FREEZE_FULL_MAX bands use
        the full Freeze synth at once; further ones use a lite one (4 grains, one read for both
        sides: the same soft sound, less wide, about half the cost), made when first needed."""
        full = b.get("frz")
        if full is None:
            return False
        vals = self._frz_values(i)
        want = vals["opIn"] == 1 and not vals["frzClassic"]
        variants = [f for f in (full, b.get("frzl")) if f is not None]
        active = next((f for f in variants if f["run"]), None)
        if want and active is None:
            full_running = sum(1 for o in self._bands if o.get("frz", {}).get("run"))
            if full_running >= FREEZE_FULL_MAX:
                if b.get("frzl") is None and hasattr(e, "prism_frz_on") and self._slot is not None:
                    b["frzl"] = {"node": e.prism_frz_on(self._slot, i, vals, lite=True), "run": False,
                                 "off_at": 0.0, "sent": dict(vals)}
                active = b.get("frzl")
            else:
                active = full
        use = active if active is not None else full
        changed = {k: x for k, x in vals.items() if use["sent"].get(k) != x}
        if changed:
            e.prism_frz_set(use["node"], changed)
            use["sent"].update(vals)
        if want:
            use["off_at"] = 0.0
            if not use["run"]:
                e.prism_frz_set(use["node"], {"t_reset": 1})       # its history starts now
                e.prism_frz_run(use["node"], True)
                use["run"] = True
        elif use["run"]:
            if not use["off_at"]:
                use["off_at"] = now + vals["frzT"] + FREEZE_TAIL_S      # it fades out over the Freeze time
            elif now >= use["off_at"]:
                e.prism_frz_run(use["node"], False)
                e.prism_frz_clear(self._slot, i)                  # a paused synth would leave its weight on the bus
                use["run"], use["off_at"] = False, 0.0
        return use["run"]

    def _free_bands(self, delay: float) -> None:
        e = self.engine
        bands, slot = self._bands, self._slot
        self._bands, self._slot = [], None
        if slot is not None and e is not None and hasattr(e, "prism_release"):
            nodes = [b["node"] for b in bands] + [b["frz"]["node"] for b in bands if "frz" in b] \
                + [b["frzl"]["node"] for b in bands if b.get("frzl")]
            e.prism_release(slot, nodes, delay)

    # A recall or scene that changes a band's operation does not jump (0.9.0): the old
    # operation's amount fades to its neutral point over the first half of the fade, the
    # operation switches there (nothing is heard of it), and the new one's amount rises
    # to its value over the second half. Original has no amount, so to or from it the
    # whole fade is used for the other side.
    smooth_steps = ("prism.tempo",)         # a whole-number value that still glides

    @staticmethod
    def _neutral(op: int) -> float:
        return 0.5 if op == 3 else 0.0      # Pitch: 0.5 is no shift

    def take_step_glide(self, targets: dict, length: float, now: float) -> set:
        """Called when a recall/scene sets `targets` (pid -> value) over `length` seconds.
        Takes over the bands whose operation changes; returns the ids it now drives."""
        taken = set()
        if length <= 0:
            self._opg.clear()
            return taken
        for i in range(BANDS):
            op_id, it_id = f"prism.op_{i + 1}", f"prism.it_{i + 1}"
            if op_id not in targets:
                continue
            old = int(self.params.value(op_id))
            new = int(self.params[op_id]._clean(float(targets[op_id])))
            self._opg.pop(i, None)
            if new == old:
                continue
            it_target = self.params[it_id]._clean(float(targets.get(it_id, self.params[it_id].default)))
            self._opg[i] = {"t0": now, "len": length, "old": old, "new": new,
                            "a0": self.params.value(it_id), "a1": it_target}
            taken.update((op_id, it_id))
        return taken

    def _advance_ops(self, now: float) -> None:
        for i, g in list(self._opg.items()):
            op_id, it_id = f"prism.op_{i + 1}", f"prism.it_{i + 1}"
            el = now - g["t0"]
            length, old, new = g["len"], g["old"], g["new"]
            t_out = 0.0 if old == 0 else (length if new == 0 else length / 2)
            t_in = 0.0 if new == 0 else length - t_out
            if el >= length:
                self._own_set(it_id, g["a1"])
                self._own_set(op_id, new)
                del self._opg[i]
                continue
            if el < t_out:
                f = el / t_out
                self._own_set(it_id, g["a0"] + (self._neutral(old) - g["a0"]) * f)
            else:
                if not g.get("switched"):
                    g["switched"] = True
                    self._own_set(it_id, self._neutral(new))
                    self._own_set(op_id, new)
                if t_in > 0:
                    f = (el - t_out) / t_in
                    self._own_set(it_id, self._neutral(new) + (g["a1"] - self._neutral(new)) * f)

    def _own_set(self, pid: str, value: float) -> None:
        self._own = True
        try:
            host_set = getattr(self.host, "_set", None)
            if callable(host_set) and getattr(self.host, "instrument", None) is self:
                host_set(pid, value, gliding=True)
                self.parameter_changed(pid)
            elif self.params[pid].set(value):
                self.parameter_changed(pid)
        finally:
            self._own = False

    def update(self, now: float) -> None:
        if self._opg:
            self._advance_ops(now)
        if self.sound.old:
            self.sound.free_old(now)
        for band, due in list(self._refreeze.items()):
            if now >= due:
                del self._refreeze[band]
                self.host.set_from_screen(f"prism.op_{band + 1}", 1)
        for key, (band, since) in list(self.original_down.items()):
            if band not in self.momentary and now - since >= SOLO_HOLD_S:
                self.momentary.add(band)
                self.log(f"Band {band + 1} ({BAND_NAMES[band]}) solo while you hold the pad.")
        if self._active and not self._off:
            empty = not (self.sample_on or self.live_on or (self.lens_on and self.lens_sources()))
            if empty and not self._told_empty:
                self.log("PRISM has nothing to listen to yet: start another instrument in the background "
                         "(Instruments page, Shift + its pad), or switch on Line in or Sound.")
            self._told_empty = empty
            self._push()
        e = self.engine
        levels = getattr(e, "prism_levels", None) if e is not None else None
        fresh = time.monotonic() - getattr(e, "prism_time", 0.0) < METER_STALE_S if e is not None else False
        self.meters = tuple(levels) if levels is not None and fresh and self.node is not None \
            else tuple(m * 0.8 for m in self.meters)

    def parameter_changed(self, pid: str) -> None:
        if pid.startswith("prism."):
            self._off = False
        if self._opg and not self._own and pid.startswith(("prism.op_", "prism.it_")):
            self._opg.pop(int(pid.rsplit("_", 1)[1]) - 1, None)     # a hand on it ends its glide
        if pid in ("prism.lens", "prism.replace", "prism.direct"):
            apply = getattr(self.host, "_apply_lanes", None)
            if callable(apply):
                apply()
            if pid == "prism.lens" and self.lens_on:
                self.log("PRISM splits the other instrument playing" if self.lens_bus() is not None else
                         "Instrument source on: start another instrument in the background (Instruments "
                         "page) and PRISM will split it.")
        if pid == "prism.live" and self.live_on:
            self.log(FEEDBACK_WARNING)
            hook = getattr(self.host, "line_in_on", None)
            if callable(hook):
                hook()                      # 0.10.1a25: the control thread logs the input's rate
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
            self.pressing.pop(key, None)
            self.peak.pop(key, None)
            down = self.original_down.pop(key, None)
            if down is not None:
                band, since = down
                if band in self.momentary:          # it was a solo: let go of it
                    self.momentary.discard(band)
                else:                               # a tap: the band goes back to Original
                    self.apply_operation(band, 0, 0.0)
            return
        if event.kind != "press":
            return
        self._off = False
        band = band_of_row(y)
        if self.solo_hold:                          # Solo (left_4) held: a row pad latches a solo
            self.toggle_solo(band)
            return
        if x == 0:                                  # Original: a tap undoes, a hold solos (update)
            self.original_down[key] = (band, self.clock())
            return
        velocity = max(1, min(127, int(event.value or 100))) / 127
        self.peak[key] = velocity
        self.apply_operation(band, x, velocity)
        self.pressing[key] = (band, x)

    def intensity_for(self, op: int, amount: float) -> float:
        """The intensity a press of `amount` (0-1, velocity or pressure) means. Pitch: the middle
        (0.5) is no shift, pressure goes up from there, or down with Shift held."""
        amount = max(MIN_INTENSITY, min(1.0, amount))
        if op == 3:
            return 0.5 - 0.5 * amount if self.modifier else 0.5 + 0.5 * amount
        return amount

    def apply_operation(self, band: int, op: int, amount: float) -> None:
        """Give a band an operation at the intensity a press of `amount` means."""
        n = band + 1
        if op == 0:
            self._refreeze.pop(band, None)
            self.host.set_from_screen(f"prism.op_{n}", 0)
            return
        again = round(self.params.value(f"prism.op_{n}")) == 1 and op == 1
        self.host.set_from_screen(f"prism.it_{n}", self.intensity_for(op, amount))
        if again:                                   # Freeze on a frozen band: take a new picture
            self.host.set_from_screen(f"prism.op_{n}", 0)
            self._refreeze[band] = self.clock() + REFREEZE_GAP_S
        else:
            self._refreeze.pop(band, None)
            self.host.set_from_screen(f"prism.op_{n}", op)
        if not self._told_hold and op > 0:
            self._told_hold = True
            self.log(f"Band {n} ({BAND_NAMES[band]}): {OPERATIONS[op]}. Press harder for more; it stays on "
                     "when you let go. Press Original in that row to undo it.")

    def handle_pressure(self, event) -> None:
        """Pad pressure changes the intensity of the operation on the band being held."""
        if event.control == "pad" and event.x is not None and event.y is not None:
            held = self.pressing.get((getattr(event, "device", "Screen"), int(event.x), int(event.y)))
        else:                                       # channel pressure: the pad pressed last
            held = list(self.pressing.values())[-1] if self.pressing else None
        if held is None or held[1] == 0:
            return
        band, op = held
        amount = event.value / 127
        if self.keep_on:                            # the hardest press so far is the amount
            key = (getattr(event, "device", "Screen"), int(event.x), int(event.y)) \
                if event.control == "pad" and event.x is not None else None
            if key is None or key not in self.peak:
                key = next(reversed(self.peak), None)
            if key is not None:
                amount = self.peak[key] = max(self.peak[key], amount)
        self.host.set_from_screen(f"prism.it_{band + 1}", self.intensity_for(op, amount))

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
        self.momentary.clear()
        self.pressing.clear()
        self.peak.clear()
        self.original_down.clear()
        self._refreeze.clear()
        self.solo_armed = False
        self._off = False
        for i in range(BANDS):
            self.host.set_from_screen(f"prism.pos_{i + 1}", 0.0)
            self.host.set_from_screen(f"prism.op_{i + 1}", 0)
        self.log("Every band back: Original, unmuted, no solo, centred.")

    def _shift_button(self, pressed: bool) -> None:
        """As in RESONANCE and ORBITAL: Launch Control Shift held gives the top knobs their
        second meaning; a quick tap alone latches it."""
        self.shift = pressed
        now = self.clock()
        if pressed:
            self._shift_down, self._shift_used = now, False
        elif self._shift_down is not None:
            tap = not self._shift_used and now - self._shift_down < SHIFT_TAP_S
            self._shift_down = None
            if tap and KNOB_LAYER:
                self.layer2 = not self.layer2
                self.log("Layer 2: top knobs 1-4 Source level, Output level, Band shift, Sound speed; "
                         "knob 5 Tempo; fader 7 Output level, fader 8 Master volume. Tap Shift to go back." if self.layer2
                         else "Knob layer 1: the top knobs are each band's intensity.")

    @property
    def second_layer(self) -> bool:
        return self.shift or self.layer2

    def resolve(self, pid: str, touched: bool = False) -> str:
        if touched and self._shift_down is not None:
            self._shift_used = True
        if not KNOB_LAYER or not self.second_layer or not pid.startswith("prism."):
            return pid
        second = SECOND.get(pid[len("prism."):])
        if not second:
            return pid
        return second if "." in second else f"prism.{second}"

    def handle_button(self, action: str, pressed: bool) -> None:
        if action != "shift" and pressed and self._shift_down is not None:
            self._shift_used = True
        if action == "shift":
            self._shift_button(pressed)
            return
        if action == "modifier":
            self.modifier = pressed
            return
        if action == "solo":
            self.solo_hold = pressed
            return
        if not pressed:
            return
        if action == "keep":
            self.host.set_from_screen("prism.keep", 1 - int(self.keep_on))
            self.log("Keep amount on: a pad keeps the hardest press you gave it." if self.keep_on else
                     "Keep amount off: the amount follows the pressure; lift and it falls to the lowest.")
            return
        if action.startswith(("mute_", "under_")):
            self.toggle_mute(int(action.rsplit("_", 1)[1]) - 1)
        elif action == "clear":
            self.clear_bands()
        elif action == "sample":
            self.host.set_from_screen("prism.sample", 1 - int(self.sample_on))
        elif action == "lens" and self.modifier:       # 0.10.6a2 (Roy): Shift + Fixed Length is Line in
            self.handle_button("live", True)
        elif action == "lens":
            self.host.set_from_screen("prism.lens", 1 - int(self.lens_on))
        elif action == "replace":
            self.host.set_from_screen("prism.replace", 1 - int(self.replace_on))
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
        if action == "lens":
            return colour if (self.live_on if self.modifier else self.lens_on) else dim   # Shift: it is Line in
        if action == "replace":
            return colour if self.replace_on else dim
        if action == "clear":
            return colour if (self.muted or self.solo) else dim
        if action == "modifier":
            return colour if self.modifier else dim
        if action == "shift":
            return colour if self.second_layer else dim
        if action == "keep":
            return colour if self.keep_on else dim
        if action == "solo":
            return colour if (self.solo_hold or self.solo) else dim
        return colour

    def handle_touch(self, name: str, value) -> None:
        """From the screen picture: ("band", index) taps a band (mutes it, or with Solo armed
        latches a solo); ("operation", index) a tap under a band steps its operation (Original,
        Freeze, Stretch, Pitch); chips Solo, Clear, Sound, Line in."""
        if name == "band":
            band = int(value)
            if self.solo_armed:
                self.solo_armed = False
                self.toggle_solo(band)
            else:
                self.toggle_mute(band)
        elif name == "operation":                   # a tap under a band: its next operation
            band = int(value)
            n = band + 1
            nxt = (round(self.params.value(f"prism.op_{n}")) + 1) % OPERATIONS_BUILT
            self.apply_operation(band, nxt, 0.7)
        elif name == "solo":
            self.solo_armed = not self.solo_armed
        elif name == "clear":
            self.clear_bands()
        elif name == "keep":
            self.handle_button("keep", True)
        elif name == "sample":
            self.handle_button("sample", True)
        elif name == "live":
            self.handle_button("live", True)
        elif name == "lens":
            self.handle_button("lens", True)
        elif name.startswith("from_") and f"prism.{name}" in self.params:
            pid = f"prism.{name}"                       # 0.10.0: a tick for one instrument
            self.host.set_from_screen(pid, 1 - int(self.params.value(pid)))
        elif name == "replace":
            self.handle_button("replace", True)
        elif name == "pad":
            x, y, pressed = value
            self.handle_pad(SimpleNamespace(kind="press" if pressed else "release", x=int(x),
                                            y=int(y), value=100, device="Screen"))

    def device_disconnected(self, device: str) -> None:
        for key in [k for k in list(self.pressing) + list(self.original_down) if k[0] == device]:
            self.pressing.pop(key, None)
            self.peak.pop(key, None)
            self.original_down.pop(key, None)
        self.modifier = self.shift = self.layer2 = self.solo_hold = False
        self._shift_down = None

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
        """Each row is a band: the columns are the operations, the chosen one bright, the ones
        still to come very dim; the whole row brightens with the band's output."""
        cells = {}
        for y in range(SIZE):
            band = band_of_row(y)
            colour = BAND_COLOURS[band]
            audible = self.band_audible(band)
            energy = self.visible(self.meters[8 + band]) if audible else 0.0
            chosen = round(self.params.value(f"prism.op_{band + 1}"))
            for x in range(SIZE):
                if x >= OPERATIONS_BUILT:
                    k = 0.03
                elif x == chosen:
                    k = 0.55 + 0.45 * energy
                else:
                    k = 0.08 + 0.25 * energy
                if not audible:
                    k *= 0.3
                if band in self.solos() and x == 0:
                    k = max(k, 0.9)
                cells[(x, y)] = tuple(int(c * min(1.0, k)) // 2 for c in colour)
        return {driver.led_index("pad", x, y): rgb for (x, y), rgb in cells.items()}

    def _info(self) -> tuple:
        lines = []
        sources = []
        if self.sample_on:
            sources.append("sound " + self.sound.rel.rsplit("/", 1)[-1].rsplit(".", 1)[0])
        if self.live_on:
            sources.append("LINE IN")
        if self.lens_on:
            other = self.lens_bus() is not None
            sources.append(("the other instrument" + (" (replaced)" if self.replace_on else ""))
                           if other else "instrument (none playing)")
        lines.append("Source: " + (" + ".join(sources) if sources else "none (switch Sound or Line in on)"))
        if self.live_on:
            lines.append("Line in is live: use headphones, or keep the input away from the speakers.")
        if self.sample_on and self.sound.problem:
            lines.append(f"The sound could not be used: {self.sound.problem}")
        if self.muted:
            lines.append("Muted: " + ", ".join(str(b + 1) for b in sorted(self.muted)))
        if self.solos():
            lines.append("Solo: " + ", ".join(str(b + 1) for b in sorted(self.solos())))
        ops = [f"{i + 1} {OPERATIONS[round(self.params.value(f'prism.op_{i + 1}'))]}" for i in range(BANDS)
               if round(self.params.value(f"prism.op_{i + 1}"))]
        if ops:
            lines.append("Operations: " + ", ".join(ops))
        if self.second_layer and KNOB_LAYER:
            lines.append("LAYER 2: top knobs Source level, Output level, Band shift, Sound speed, Tempo; "
                         "fader 7 Output level, fader 8 Master volume")
        if self.solo_armed:
            lines.append("Solo: tap a band to solo it")
        lines.append("")
        lines.append("Solo a band: hold its first pad (Original), or hold Solo and press its row; "
                     "tap the first pad to undo an operation.")
        lines.append("Keep amount is " + ("ON: a pad keeps the hardest press you gave it (Keep button)."
                                          if self.keep_on else
                                          "OFF: the amount follows the pressure live (Keep button)."))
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
                            round(v(f"prism.band_{i + 1}"), 2), round(v(f"prism.op_{i + 1}")),
                            round(v(f"prism.it_{i + 1}"), 2)) for i in range(BANDS)),
            "ops": OP_SHORT,
            "colours": BAND_COLOURS,
            "edges": tuple(round(e) for e in edges),
            "sources": (self.sample_on, self.live_on, self.lens_on, self.replace_on),
            "armed": self.solo_armed, "keep": self.keep_on,
            "hear": self.hear_state(),
            "info": self._info(),
        }

