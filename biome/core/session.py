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
- Switching instruments (1B, spec §5.8): the old instrument fades out for
  `switch_fade_s`, then frees its resources; the new one is created and activated with
  its own parameters (kept between switches) and mapping. The Instruments page on the
  Launchpad shows the instruments on one pad row.
- Navigation (NAV-A, biome/core/navigation.py): the Launchpad Pro's top row is ◄ ► OK
  Back and three page buttons, ▲ ▼ the top of its left column; the same actions on the
  Launchpad X. The page that is open is shared with the screen through the snapshot.
- Background bed (BG-A, AD-49): one more instrument may keep playing behind the one in
  front. Only the front one gets the pads, knobs and lights; the bed runs on by itself
  with its own parameters, on its own audio lane at the Background level.
"""

import copy
import math

import json
import time
from pathlib import Path

from ..hal.events import ControlEvent
from .navigation import Navigation
from .climate import LEAN_CAP, UP_ONLY, WHEN_ON, Climate
from .signals import Relationships
from .replay import MAX_DSP as REPLAY_MAX_DSP, MIN_CALM as REPLAY_MIN_CALM, Replayer
from .scrapbook import Scrapbook, calm_score
from .weather import AUTO_SCALE, LABELS, AUTO_SCENE_QUIET_S, WEATHER_BOOST, WEATHER_CAP_EXTRA, AutoWeather, Weather
from .parameters import CLIMATE_IDS, CONNECT_IDS, EFFECT_IDS, FOLLOWED_IDS, MUSIC_IDS, SHARED_PARAMETER_IDS, ParameterRegistry, effect_parameters

MAPPING_DIR = Path(__file__).resolve().parent.parent.parent / "config" / "controllers" / "mappings"

OFF = (0, 0, 0)

BLEED_MAX_DSP = 45.0     # 0.9.0a11: a scene may bleed only if the load would stay under this (%) (Roy's mini
                         # glitched at 53% with PRISM twice; the old limit was 68%)
DEFAULT_DSP_COST = 8.0   # what one more copy of an instrument adds, % of the mini, unless it says (`dsp_cost`)
BUSY_DSP = 80.0          # BG-A: average audio load (%) the background may not hold...
BUSY_S = 5.0             # ...for longer than this, or it fades out
MAX_PLAYERS = 5          # 0.10.0 (mixer): instruments playing at once (front, background and extras)
PLAYERS_MAX_DSP = 60.0   # 0.10.0: another instrument may start only while the load plus its cost stays under this (%)
PLAYERS_WARN_DSP = 50.0  # 0.10.0: above this the log says the computer is getting busy (once)
MIX_FLOOR_DB = -48.0     # a mixer level at the bottom of its travel is off
MIX_MAX_DB = 6.0         # the lane amp limit is 2.0 (+6 dB)


class Seat:
    """What one instrument sees of the session (BG-A): its own parameters, mapping and
    audio lane; everything else is the session's. The front instrument's parameters and
    mapping are the session's own objects, so nothing changes for it."""

    def __init__(self, session, params, mapping, lane: int):
        self.__dict__.update(session=session, params=params, mapping=mapping, lane=lane)

    @property
    def engine(self):
        return self.session.lane_engine(self.lane)

    def __getattr__(self, name):
        return getattr(self.session, name)

    def __setattr__(self, name, value):
        setattr(self.session, name, value)

    def set_from_screen(self, pid: str, value: float) -> None:
        """0.10.1a4: an instrument behind the front one sets its own parameters. It used to reach
        the session's (the front instrument's) and fail with a KeyError for any setting the front
        one does not have (Roy's System page: KeyError 'resonance.coupling', 92 times)."""
        own = self.__dict__["params"]
        session = self.__dict__["session"]
        if own is session.params or pid not in own:
            session.set_from_screen(pid, value)
            return
        if own[pid].set(value):
            for inst in (session.bed, *session.extras):
                if inst is not None and inst.host is self:
                    inst.parameter_changed(pid)
            if pid in FOLLOWED_IDS or pid in MUSIC_IDS:
                session.music_changed(pid.rsplit(".", 1)[1])


def _read(name: str) -> dict:
    with (MAPPING_DIR / f"{name}.json").open(encoding="utf-8") as f:
        return json.load(f)


def load_mapping(instrument: str = "test_voice") -> dict:
    """The instrument's mapping file combined with the shared one (global.json).

    Encoder, fader and button assignments from both files are combined (the
    instrument's first); the same physical control may not be assigned twice, unless
    the instrument's assignment says "override": true (PRISM's eighth fader)."""
    shared, own = _read("global"), _read(instrument)
    merged = {"pads": own.get("pads", {"devices": []}),
              "selector": shared.get("selector", {"devices": [], "row": 1}),
              "sample_page": shared.get("sample_page", {"assign": []}),
              "mixer_page": shared.get("mixer_page", {})}
    for section in ("encoders", "faders", "buttons"):
        combined = dict(shared.get(section, {}))
        combined.update({k: v for k, v in own.get(section, {}).items() if k != "assign"})
        mine = list(own.get(section, {}).get("assign", []))
        where = lambda a: (a["device"], a.get("control"), a.get("row"), a.get("strip"))
        taken = {where(a) for a in mine if a.get("override")}     # the instrument takes this control over
        combined["assign"] = mine + [a for a in shared.get(section, {}).get("assign", [])
                                     if where(a) not in taken]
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


#: Button actions handled by the framework; any other action in a mapping file belongs
#: to the instrument (Instrument.handle_button).
SCENE_ACTIONS = tuple(f"scene_{n}" for n in range(1, 7))     # GIG-B: Launchpad Pro right_1-6
SHARED_ACTIONS = SCENE_ACTIONS + ("mute", "all_off", "selector", "preset_next", "preset_previous", "record", "master_record",
                  "nav_left", "nav_right", "nav_up", "nav_down", "ok", "back",
                  "page_instruments", "page_samples", "page_presets", "page_controls")
NAV_ACTIONS = ("nav_left", "nav_right", "nav_up", "nav_down", "ok", "back", "page_controls")
PAGE_ACTIONS = {"page_instruments": "instruments", "page_samples": "samples",
                "page_presets": "presets"}
CELL_SHOW_S = 10.0          # the field square hides this long after the arrows were used
VALUE_STEPS = 50            # a grabbed bar: ◄ ► move it by 1/50 of its range (or one step)
CURSOR_PULSE_S = 1.2        # the cursor pad pulses white (white = selected, pulsing =
                            # changing: DESIGN_SPEC.md §6.2 LED language)


class PlaySession:
    _role_fade: float | None = None      # 0.6.0a4: the Swap fade while roles change
    _scene_roles = False                 # 0.10.0: a scene is changing the rig: the old background fades, extras are not shuffled

    def __init__(self, engine, midi, params: ParameterRegistry, mapping: dict, instrument,
                 led_max_rate_hz: float = 30.0, log=None, clock=time.monotonic,
                 choices=None, switch_fade_s: float = 1.0, mapping_loader=None):
        """`instrument` is an Instrument subclass; the session creates and activates it.
        `choices` are the instrument classes that can be switched to (home-screen order);
        `mapping_loader(id)` reads an instrument's mapping (default: load_mapping)."""
        self.engine = engine
        self.midi = midi
        self.log = log or (lambda text: None)
        self.clock = clock
        self.choices = list(choices or [instrument])
        if instrument not in self.choices:
            self.choices.insert(0, instrument)
        self.switch_fade_s = float(switch_fade_s)
        self._mapping_loader = mapping_loader or load_mapping
        self._registries: dict[str, ParameterRegistry] = {instrument.id: params}
        self._shared = list({params[pid].id: params[pid] for pid in params.ids() if pid in SHARED_PARAMETER_IDS}.values())
        self.nav = Navigation()
        self._bottom_held: dict = {}          # 0.12.0a2: Climate page bottom-row pads held down -> when pressed
        self._climate_push = [0.0] * 4        # 0.11.2a1: temporary pushes from pressed pads
        self._climate_push_at = 0.0
        self._climate_held: dict = {}
        self.relationships = Relationships(self)   # 0.11.3a1: Stage C, what instruments tell each other
        self.signals = self.relationships.signals
        self.climate = Climate()
        self._memory_wait, self._memory_wait_logged, self._memory_wait_at = "", "", -1e9
        self.replayer = Replayer()                 # 0.12.50a1 (E2): brings a changed memory back on MYCELIUM, rarely
        self.scrapbook = Scrapbook()               # 0.12.40a1 (Stage E1): silent musical-memory scrapbook, off by default
        self.auto_weather = AutoWeather()          # 0.12.1a1 (D2): rare weather of its own, off by default
        self._scene_change_until = 0.0
        self.weather = Weather()                   # 0.12.0a1: slow excursions on top of the climate (Stage D)             # 0.11.0a1: Living Ecosystems climate (neutral = no effect)
        self._leaving = None                 # (old instrument, time its fade ends)
        self._pending = None                 # instrument class waiting for the fade to end
        self.bed = None                      # BG-A: the instrument playing in the background
        self._warned_busy = False
        self.extras: list = []               # 0.10.0 (mixer): more background instruments, up to MAX_PLAYERS in all
        self.mix: dict[str, dict] = {}       # 0.10.0: instrument id -> {"db", "mute", "solo"} (the mixer)
        self._fading_out: list = []          # BG-A: (instrument, time its fade ends)
        self.blend_refused: str | None = None   # 0.9.0a11: why the last bleed did not happen
        self._blend_out: list = []           # 0.7.0a6: (instrument, end) still sounding while
                                             # a scene's new instruments fade in
        self._busy_since: float | None = None
        self._chooser_clear = False          # BG-A: Clear pressed on the Instruments page
        self.led_interval = 1.0 / max(1.0, led_max_rate_hz)
        self._led_sent: dict[str, dict[int, tuple]] = {}
        self._last_led_flush = 0.0
        self._changed: dict[str, float] = {}   # parameter id -> time changed, for the log
        self._shift_held: dict[str, bool] = {}  # controller diagnostics (SG-D2)
        self._diag_seen: set = set()
        self._adjusting: tuple | None = None   # (parameter id, time) last moved by hand (2G)
        self.preset_pad = None                 # set by the control thread: pad(index) recalls preset index
        self.preset_slots = lambda: ((), -1, -1)   # set by the control thread: (kinds of the usable presets, current index, index waiting for a second Shift-tap)
        self.preset_step = None                # set by the control thread: step(+1 / -1) (2G)
        self.record_toggle = None              # set by the control thread (SL-D)
        self.master_record_toggle = None       # 0.12.20a1: Launch Control Record starts the master recording
        self.master_recording = lambda: False
        self._panic_since = None               # when All off was pressed, while it is held (0.10.1a16)
        self.panic_audio = None                # the control thread reopens the audio (0.10.1a16)
        self.line_in_on = None                 # (): Line in was switched on (0.10.1a25)
        self.scene_clear_tap = None            # (index): Clear held + a scene button (0.10.1a22)
        self._clear_held = False
        self._clear_used = False
        self._clear_since = 0.0
        self.scene_tap = None                  # (index, shift held): the control thread (GIG-B)
        self.scene_led = lambda index: 0       # 0 empty, 1 saved, 2 the one playing (GIG-B)
        self.sample_ok = None                  # set by the control thread: OK on a sound (NAV-B)
        self.sample_tap = None                 # set by the control thread: a slot pad (SP-A)
        self.sample_grid = None                # set by the control thread: the 64 slots (SP-A)
        self.shift_held = False                # Shift (either controller) held: SP-A
        self.slot_arm: int | None = None       # SP-B2: the slot Record has armed
        self.input_level = lambda: 0.0         # set by the control thread: input peak 0-1
        self._grid_diag = 0                    # grid-page presses logged so far
        self._previewing = False               # line in raised for an armed slot
        self.trimmer = None                    # set by the control thread (SP-C)
        self.trim_open = None                  # set by the control thread: open(slot)
        self.slot_action = None                # set by the control thread: (kind, slot) SP-B
        self.record_slot = lambda: None        # set by the control thread: slot recording now
        self.slot_confirm: tuple | None = None # SP-B: ("delete", slot) awaiting a second Clear
        self.sample_bank = None                # set by the control thread: sounds for
        self.sample_library = None             # instruments that play them (SG-D)
        self.recording = lambda: False
        self._last_report = 0.0
        self._fader_hint: set[tuple] = set()
        self._glide: dict[str, tuple] = {}     # pid -> (start, target 0-1, start time, length, value)
        self._turning: set[str] = set()        # glides that come from encoder turns (2C)
        self._step_pos: dict[str, float] = {}   # unrounded encoder position of stepped parameters
        self.takeover = SoftTakeover(mapping["faders"].get("pickup_tolerance", 0.03))
        self._use(instrument, params, mapping)

    def _use(self, instrument_cls, params: ParameterRegistry, mapping: dict,
             instance=None) -> None:
        """Make `instrument_cls` the active instrument with this registry and mapping
        (`instance`: an instrument already playing in the background, BG-A)."""
        self.params = params
        self.mapping = mapping
        self.pad_devices = set(mapping["pads"]["devices"])
        self.selector_devices = set(mapping.get("selector", {}).get("devices", []))
        self.selector_row = int(mapping.get("selector", {}).get("row", 1)) - 1
        self.encoder_map = {(a["device"], a["row"] - 1, a["strip"] - 1): a
                            for a in mapping["encoders"]["assign"]}
        self.fader_map = {(a["device"], a["strip"] - 1): a for a in mapping["faders"]["assign"]}
        # 0.10.6a2: the knobs on the Instruments page (global settings; the faders are the mixer)
        self.mixer_encoders = {(a["device"], a["row"] - 1, a["strip"] - 1): a
                               for a in mapping.get("mixer_page", {}).get("encoders", {}).get("assign", [])}
        self.button_map = {(a["device"], a["control"], a.get("strip", 0) - 1 if "strip" in a else None): a
                           for a in mapping["buttons"]["assign"]}
        # SP-C: buttons with their own meaning on the Samples page (global.json)
        self.page_buttons = {(a["device"], a["control"]): a["action"]
                             for a in mapping.get("sample_page", {}).get("assign", [])}
        self.ticks_full = float(mapping["encoders"]["ticks_for_full_range"])
        self.encoder_glide_s = float(mapping["encoders"].get("glide_s", 0.0))
        self.max_ticks = int(mapping["encoders"].get("max_ticks_per_message", 64))
        if instance is None:
            instance = instrument_cls(Seat(self, params, mapping, self._free_lane()))
            fresh = True
        else:
            fresh = False                    # back from the background: still playing
        self.instrument = instance
        for a in list(self.encoder_map.values()) + list(self.fader_map.values()):
            if self.instrument.resolve(a["parameter"]) not in params:
                raise ValueError(f"mapping names an unknown parameter: {a['parameter']}")
        self.apply_effects()
        if fresh:
            self.instrument.activate()
        self._apply_lanes()

    # Switching instruments (1B) ---------------------------------------------------

    @property
    def switching(self) -> bool:
        return self._pending is not None

    def registry_for(self, instrument_cls) -> ParameterRegistry:
        """The instrument's parameters, kept between switches; shared ones (master volume)
        are the same objects in every registry."""
        reg = self._registries.get(instrument_cls.id)
        if reg is None:
            effects = getattr(instrument_cls, "effects", None)
            extra = effect_parameters(effects) if effects is not None else []
            reg = ParameterRegistry(list(instrument_cls.parameters()) + extra + self._shared)
            self._registries[instrument_cls.id] = reg
        return reg

    def select(self, instrument_id: str, keep: bool = False, close: bool = True) -> bool:
        """Switch to another instrument: fade the current one out, then start the new one.
        Returns False for an unknown id. Choosing the current instrument just closes the
        selector. BG-A: `keep` (Shift on the Instruments page) keeps the current one
        playing in the background; choosing the background instrument brings it to the
        front (with `keep`, the two change places)."""
        cls = next((c for c in self.choices if c.id == instrument_id), None)
        if cls is None:
            return False
        if self.selector_open and close:
            self.nav.open(None)
        if self._pending is None and cls is type(self.instrument):
            return True
        if self._pending is None and (keep or cls in self.background_classes()):
            return self._select_with_bed(cls, keep)
        if self._pending is not None and cls is type(self.instrument):
            mapping, registry = self.mapping, self.params     # back to the one leaving
        else:
            try:                                    # read before anything stops: a bad
                mapping = self._mapping_loader(cls.id)   # file leaves the current one playing
            except (OSError, ValueError, KeyError) as exc:
                self.log(f"Cannot switch to {cls.name}: its mapping file could not be read ({exc})")
                return False
            registry = self.registry_for(cls)
        if self._pending is not None:
            self._pending = cls                # a later choice during the fade wins
            self._next = (registry, mapping)
            return True
        self.log(f"Switching to {cls.name}...")
        self._land_glides()
        old = self.instrument
        old.deactivate()
        self._leaving = (old, self.clock() + self.switch_fade_s)
        self._pending = cls
        self._next = (registry, mapping)
        return True

    def _land_glides(self) -> None:
        for pid, glide in list(self._glide.items()):   # a recall still gliding lands now,
            if pid not in self.params:
                continue
            self._set(pid, glide[4], gliding=True)     # so the instrument's values are kept
        self._glide.clear()

    def _leave_controls(self) -> None:
        """The front instrument changes: faders must pick up the new parameters."""
        old_ids = [pid for pid in self.params.ids() if pid not in SHARED_PARAMETER_IDS]
        for pid in old_ids:
            self.takeover.release_parameter(pid)
        self._fader_hint.clear()
        self._changed = {pid: t for pid, t in self._changed.items() if pid in SHARED_PARAMETER_IDS}
        self._glide.clear()

    def _finish_switch(self) -> None:
        old, _ = self._leaving
        try:
            old.release_resources()
        finally:
            self._leaving = None
        cls, self._pending = self._pending, None
        registry, mapping = self._next
        self._leave_controls()
        self._use(cls, registry, mapping)
        self.log(f"{cls.name}" + ("" if cls.available else " (not built yet: no sound)"))

    # The background bed (BG-A, AD-49) ---------------------------------------------

    def lane_engine(self, lane: int):
        """The engine as an instrument on `lane` sees it (its own lane bus)."""
        e = self.engine
        return e.lane(lane) if hasattr(e, "lane_buses") else e

    def _seats(self) -> list:
        others = [self.bed, self._leaving[0] if self._leaving else None, *self.extras]
        others += [inst for inst, _ in self._fading_out]
        others += [inst for inst, _ in self._blend_out]
        return [i.host for i in others if i is not None and isinstance(i.host, Seat)]

    def _free_lane(self, taken=()) -> int:
        used = {seat.lane for seat in self._seats()} | set(taken)
        lanes = getattr(self.engine, "LANES", 3)
        return next((i for i in range(lanes) if i not in used), 0)

    # The mixer (0.10.0) -------------------------------------------------------------

    def background_classes(self) -> list:
        return [type(i) for i in ([self.bed] if self.bed is not None else []) + self.extras]

    def players(self) -> list:
        """Every instrument playing, in order: the front, the background, then the extras."""
        out = [self.instrument] if not self.switching else []
        if self.bed is not None:
            out.append(self.bed)
        return out + list(self.extras)

    def player(self, iid: str):
        return next((i for i in self.players() if type(i).id == iid), None)

    def mix_of(self, iid: str) -> dict:
        return self.mix.setdefault(iid, {"db": 0.0, "mute": False, "solo": False})

    def mix_db(self, inst) -> float:
        """The level the mixer gives an instrument, in dB (the background one is `bed.level`)."""
        if inst is self.bed and "bed.level" in self.params:
            return float(self.params.value("bed.level"))
        return self.mix_of(type(inst).id)["db"]

    def player_amp(self, inst) -> float:
        """The lane level for one instrument: its mixer level, silenced by Mute, or by Solo
        on another instrument."""
        iid = type(inst).id
        m = self.mix_of(iid)
        soloing = any(self.mix_of(type(i).id)["solo"] for i in self.players())
        if m["mute"] or (soloing and not m["solo"]):
            return 0.0
        trim = float(getattr(inst, "level_trim_db", 0.0)) if len(self.players()) > 1 else 0.0
        if inst is self.bed:
            return min(2.0, self.bed_amp() * 10 ** (trim / 20))
        db = m["db"]
        return 0.0 if db <= MIX_FLOOR_DB else min(2.0, 10 ** ((min(db, MIX_MAX_DB) + trim) / 20))

    def set_mix(self, iid: str, db: float | None = None, mute: bool | None = None,
                solo: bool | None = None) -> None:
        m = self.mix_of(iid)
        inst = self.player(iid)
        if db is not None:
            db = max(MIX_FLOOR_DB, min(MIX_MAX_DB, float(db)))
            if inst is not None and inst is self.bed and "bed.level" in self.params:
                self.params["bed.level"].set(db)
            m["db"] = db
        if mute is not None:
            m["mute"] = bool(mute)
        if solo is not None:
            m["solo"] = bool(solo)
        self.nav.changed()
        self._apply_lanes()

    def toggle_mix(self, iid: str, what: str) -> None:
        m = self.mix_of(iid)
        self.set_mix(iid, **{what: not m[what]})
        name = next((c.name for c in self.choices if c.id == iid), iid)
        self.log(f"{name} {'muted' if what == 'mute' and m['mute'] else 'unmuted' if what == 'mute' else ''}"
                 if what == "mute" else f"{name}: solo {'on' if m['solo'] else 'off'}")

    def mix_views(self) -> tuple:
        from .control import MixView
        out = []
        for inst in self.players():
            iid = type(inst).id
            role = "front" if inst is self.instrument else ("background" if inst is self.bed else "extra")
            m = self.mix_of(iid)
            out.append(MixView(iid, role, float(self.mix_db(inst)), bool(m["mute"]), bool(m["solo"])))
        return tuple(out)

    def mix_command(self, iid: str, what: str, value=None) -> None:
        """A mixer request from the screen or the page: level (dB), mute, solo or stop."""
        inst = self.player(iid)
        if inst is None:
            return
        if what == "db":
            self.set_mix(iid, db=float(value))
        elif what in ("mute", "solo"):
            self.toggle_mix(iid, what)
        elif what == "stop" and inst is not self.instrument:
            self.stop_player(type(inst))
        elif what == "front" and inst is not self.instrument:
            self.select(iid, keep=True)                 # the two change places

    @staticmethod
    def fader_to_db(position: float) -> float:
        """A mixer fader (0-1): the bottom 2% is off, then -48 dB up to +6 dB at the top, 0 dB at 89%."""
        if position < 0.02:
            return MIX_FLOOR_DB
        return MIX_FLOOR_DB + (MIX_MAX_DB - MIX_FLOOR_DB) * (position - 0.02) / 0.98

    @staticmethod
    def db_to_fader(db: float) -> float:
        return 0.0 if db <= MIX_FLOOR_DB else 0.02 + 0.98 * (db - MIX_FLOOR_DB) / (MIX_MAX_DB - MIX_FLOOR_DB)

    def bed_amp(self) -> float:
        p = self.params["bed.level"] if "bed.level" in self.params else None
        if p is None or p.is_off:
            return 0.0
        return 10 ** (p.value / 20)

    def swap_fade(self) -> float:
        """0.6.0a4 (Roy): seconds for levels and effects to settle when the front and
        background instruments change places."""
        return float(self.params.value("bed.fade")) if "bed.fade" in self.params else 8.0

    def _apply_lanes(self) -> None:
        e = self.engine
        if not hasattr(e, "set_lane_amp"):
            return
        lag = self._role_fade or 0.5
        quiet = set()                                # PRISM's Replace: what it takes in is heard only through it
        for inst in self.players():
            for other in self.players():
                if other is not inst and inst.silences(other):
                    quiet.add(id(other))
        for inst in self.players():
            if isinstance(inst.host, Seat):
                share = 1.0
                for other in self.players():
                    if other is not inst:
                        share = min(share, other.direct_share(inst))
                amp = 0.0 if id(inst) in quiet else self.player_amp(inst) * share
                e.set_lane_amp(inst.host.lane, amp, lag=lag)
        self._apply_stems()

    def _apply_stems(self) -> None:
        """0.12.20a1: tell the engine which instrument is playing on each lane (for stem recording),
        counting every instrument still sounding: the front, the background, extras, and any
        fading out or blending out."""
        e = self.engine
        if not hasattr(e, "set_lane_stem"):
            return
        every = [self.instrument, self.bed, *self.extras, *(i for i, _ in self._fading_out),
                 *(i for i, _ in self._blend_out)]
        if self._leaving:
            every.append(self._leaving[0])
        on_lane = {i.host.lane: type(i).id for i in every
                   if i is not None and isinstance(i.host, Seat)}
        for lane in range(len(e.lane_stems)):
            e.set_lane_stem(lane, on_lane.get(lane))

    def other_bus(self, seat) -> int | None:
        """BG-B: the lane bus of the other instrument playing (the background one for
        the one in front, and the other way round), or None."""
        e = self.engine
        if not hasattr(e, "lane_buses"):
            return None
        for inst in (self.instrument, self.bed, *self.extras):
            if inst is not None and isinstance(inst.host, Seat) and inst.host is not seat:
                if inst is self.instrument and self.switching:
                    continue
                return e.lane_buses[inst.host.lane]
        return None

    def other_buses(self, seat) -> list:
        """0.10.0: (instrument id, lane bus) of every other instrument playing."""
        e = self.engine
        if not hasattr(e, "lane_buses"):
            return []
        return [(type(inst).id, e.lane_buses[inst.host.lane]) for inst in self.players()
                if isinstance(inst.host, Seat) and inst.host is not seat]

    def _fade_out(self, inst) -> None:
        inst.deactivate()
        self._fading_out.append((inst, self.clock() + self.switch_fade_s))

    def _select_with_bed(self, cls, keep: bool) -> bool:
        """Roles change: levels and effects glide over the Swap fade (0.6.0a4)."""
        self._role_fade = self.swap_fade()
        try:
            return self._change_roles(cls, keep)
        finally:
            self._role_fade = None

    def _change_roles(self, cls, keep: bool) -> bool:
        front = self.instrument
        extra = next((x for x in self.extras if type(x) is cls), None)
        if extra is not None:                          # an extra comes to the front
            self.extras.remove(extra)
            self._land_glides()
            self._leave_controls()
            if keep:
                self.extras.append(front)
            else:
                self._fade_out(front)
            self._use(cls, extra.host.params, extra.host.mapping, instance=extra)
            self.log(f"{cls.name} back in front" + (f"; {type(front).name} plays in the "
                                                    "background." if keep else "."))
            return True
        if self.bed is not None and cls is type(self.bed):
            bed, self.bed = self.bed, None
            self._land_glides()
            self._leave_controls()
            if keep:
                self.bed = front                       # the two change places
            else:
                self._fade_out(front)
            self._use(cls, bed.host.params, bed.host.mapping, instance=bed)
            self.log(f"{cls.name} back in front" + (f"; {type(front).name} plays in the "
                                                    "background." if keep else "."))
            return True
        try:
            mapping = self._mapping_loader(cls.id)
        except (OSError, ValueError, KeyError) as exc:
            self.log(f"Cannot switch to {cls.name}: its mapping file could not be read ({exc})")
            return False
        registry = self.registry_for(cls)
        why = self.allow_new_player(cls)
        if why is not None:                            # 0.10.0: the mixer's limits
            self.log(f"{cls.name} was not started: {why}.")
            return False
        if self.bed is not None:                       # the old background becomes an extra
            if len(self.players()) < MAX_PLAYERS and not self._scene_roles:
                self.extras.insert(0, self.bed)
                self.log(f"{type(self.bed).name} keeps playing as well.")
            else:
                self.log(f"{type(self.bed).name} in the background fades out "
                         f"({MAX_PLAYERS} instruments play at most).")
                self._fade_out(self.bed)
        self._land_glides()
        self._leave_controls()
        self.bed = front
        self._use(cls, registry, mapping)
        self._apply_lanes()
        self.log(f"{type(front).name} keeps playing in the background; {cls.name} in front.")
        return True

    def stop_bed(self) -> bool:
        """Fade out the instrument playing in the background (Clear + its pad); the next
        extra, if any, becomes the background one."""
        if self.bed is None:
            return False
        bed, self.bed = self.bed, None
        self._fade_out(bed)
        self.log(f"{type(bed).name} in the background fades out.")
        if self.extras and not self._scene_roles:
            self.bed = self.extras.pop(0)
        self._apply_lanes()
        return True

    def stop_extras(self, keep=()) -> int:
        """Fade out every extra instrument (a scene recall starts from the front and background pair),
        except those in `keep` (0.10.0a10: a scene that has the same instrument keeps it playing)."""
        n = len(self.extras)
        for inst in [x for x in self.extras if x not in keep]:
            self.extras.remove(inst)
            self._fade_out(inst)
        if n:
            self._apply_lanes()
        return n

    def crossfade_extras_out(self, keep=(), fade: float = 1.0) -> int:
        """0.10.0a11 (Roy: scenes still fade out and in): the extras a scene recall leaves behind keep sounding
        as they are, frozen, while their lanes fade out over the Swap fade; the scene's new ones fade in over
        the same time on other lanes. (stop_extras fades an extra out in about a second.)"""
        e = self.engine
        if not hasattr(e, "set_lane_amp"):
            return self.stop_extras(keep)
        now, n = self.clock(), 0
        for inst in [x for x in self.extras if x not in keep]:
            self.extras.remove(inst)
            if isinstance(inst.host, Seat):
                inst.host.__dict__["params"] = copy.deepcopy(inst.host.params)    # later changes do not reach it
                e.set_lane_amp(inst.host.lane, 0.0, lag=fade)
                self._blend_out.append((inst, now + fade + 0.3))
            else:
                self._fade_out(inst)
            n += 1
        return n

    def add_extra(self, cls, values: dict | None = None, samples: dict | None = None,
                  fade: float | None = None, force: bool = False) -> str | None:
        """Start `cls` as an extra background instrument with the given settings, fading in over `fade`
        seconds, without touching the front or the background one. None if started, else why not."""
        why = None if force else self.allow_new_player(cls)
        if why is not None:
            return why
        if len(self.players()) >= MAX_PLAYERS:
            return f"{MAX_PLAYERS} instruments are playing, the most at once"
        if cls in [type(i) for i in self.players()]:
            return f"{cls.name} is already playing"
        if len(self._seats()) + 1 >= getattr(self.engine, "LANES", 3):      # the front has a lane too
            return "no lane is free yet"
        try:
            mapping = self._mapping_loader(cls.id)
        except (OSError, ValueError, KeyError) as exc:
            return f"its mapping file could not be read ({exc})"
        reg = self.registry_for(cls)
        keep = getattr(cls, "not_in_presets", ())
        for pid in reg.ids():
            if pid not in SHARED_PARAMETER_IDS and pid not in keep:
                reg[pid].set((values or {}).get(pid, reg[pid].default))
        lane = self._free_lane()
        e = self.engine
        if hasattr(e, "set_lane_amp"):
            e.set_lane_amp(lane, 0.0, lag=0.0)          # silent until the fade begins
        inst = cls(Seat(self, reg, mapping, lane))
        if samples:
            inst.use_samples(samples)
        self.extras.append(inst)
        inst.activate()
        self._role_fade = fade
        try:
            self._apply_lanes()
        finally:
            self._role_fade = None
        self.log(f"{cls.name} starts as an extra instrument.")
        return None

    def stop_player(self, cls) -> bool:
        """Clear + an instrument's pad: stop it if it plays behind the front one."""
        if self.bed is not None and cls is type(self.bed):
            return self.stop_bed()
        extra = next((x for x in self.extras if type(x) is cls), None)
        if extra is None:
            return False
        self.extras.remove(extra)
        self._fade_out(extra)
        self.log(f"{cls.name} in the background fades out.")
        return True

    def allow_new_player(self, cls) -> str | None:
        """None if another instrument may start now, else why not (the mixer's DSP budget)."""
        if len(self.players()) >= MAX_PLAYERS:
            return f"{MAX_PLAYERS} instruments are playing, the most at once"
        if self._scene_roles:                  # a scene was checked as a whole before it began (the load now
            return None                        # still counts instruments that are fading out)
        load = float(getattr(self.engine, "dsp_avg", 0.0) or 0.0)
        projected = load + float(getattr(cls, "dsp_cost", DEFAULT_DSP_COST))
        if projected >= PLAYERS_MAX_DSP:
            return f"the computer would reach about {projected:.0f}% (now {load:.0f}%, limit {PLAYERS_MAX_DSP:.0f}%)"
        return None

    def can_blend(self, front_id: str, bed_id) -> bool:
        return self.blend_block(front_id, bed_id) is None

    def blend_block(self, front_id: str, bed_id, extras: int = 0) -> str | None:
        """0.7.0a6: could a scene with these two instruments bleed into what plays now?
        Every instrument involved (now and then) must be able to run twice at once, a lane
        must be free for each new one, and the computer must stay under BLEED_MAX_DSP with
        the new ones added to what plays (0.9.0a11). None if it can; else why not."""
        e = self.engine
        if not hasattr(e, "set_lane_amp") or not hasattr(e, "lane_buses") or self.switching:
            return "the instruments are still changing"
        by_id = {c.id: c for c in self.choices}
        want = [by_id.get(front_id)] + ([by_id.get(bed_id)] if bed_id else [])
        have = [type(self.instrument)] + ([type(self.bed)] if self.bed is not None else [])
        if any(c is None for c in want):
            return "an instrument in it is not here"
        if any(not isinstance(i.host, Seat) for i in (self.instrument, self.bed) if i is not None):
            return "an instrument is not on its own lane"
        reuse = self._blend_reuse(want[0], want[1] if len(want) > 1 else None)
        kept = {type(k) for k in reuse if k is not None}       # a kept one is never run twice
        twice = [c for c in want if c in have and c not in kept]    # only an instrument that would sound twice
        if any(not getattr(c, "can_blend", False) for c in twice):
            names = ", ".join(c.name for c in twice if not getattr(c, "can_blend", False))
            return f"{names} cannot run twice at once"
        new = [c for c, kept in zip(want, reuse) if kept is None]   # a kept copy costs nothing more
        free = getattr(e, "LANES", 3) - len(self._seats()) - 1      # the front has a lane too
        if free + sum(1 for k in reuse if k is not None) < len(want) + extras:
            return ("no lane is free for the scene's extra instruments while the old sound fades out"
                    if extras and free + sum(1 for k in reuse if k is not None) >= len(want) else "no lane is free")
        want = new
        load = float(getattr(e, "dsp_avg", 0.0) or 0.0)
        projected = load + sum(float(getattr(c, "dsp_cost", DEFAULT_DSP_COST)) for c in want)
        if projected >= BLEED_MAX_DSP:
            return f"the computer would reach about {projected:.0f}% (now {load:.0f}%, limit {BLEED_MAX_DSP:.0f}%)"
        return None

    def _blend_reuse(self, front_cls, bed_cls) -> tuple:
        """0.9.0rc2: (front, bed): the copy already playing (in either role) that the scene's instrument
        there can simply be, or None. Only for an instrument whose scene state is settings (PRISM): it
        keeps playing, takes the new role, and its settings glide, instead of a second copy starting."""
        playing = [i for i in (self.instrument, self.bed, *self.extras) if i is not None]

        def find(cls):
            if cls is None or (getattr(cls, "has_living_state", True) and getattr(cls, "can_blend", False)):
                return None            # (an instrument that cannot run twice is kept too: it cannot overlap itself)
            return next((i for i in playing if type(i) is cls), None)
        return find(front_cls), find(bed_cls)

    def blend_to(self, front_id: str, bed_id, fade: float, bed_level=None, extras: int = 0) -> bool:
        """0.7.0a6 (Roy: "bleeding between the two"): the instruments playing now keep
        sounding, frozen at their present settings, while their lanes fade out over
        `fade`; new instances of the scene's instruments start on free lanes and fade in
        over the same time. The caller then puts the scene's settings and living things
        into the new ones. Returns False (nothing changed) if it cannot be done."""
        why = self.blend_block(front_id, bed_id, extras)
        self.blend_refused = why
        if why is not None:
            return False
        by_id = {c.id: c for c in self.choices}
        front_cls, bed_cls = by_id[front_id], by_id.get(bed_id) if bed_id else None
        try:
            front_map = self._mapping_loader(front_cls.id)
            bed_map = self._mapping_loader(bed_cls.id) if bed_cls else None
        except (OSError, ValueError, KeyError) as exc:
            self.log(f"Cannot blend: a mapping file could not be read ({exc})")
            return False
        e, now = self.engine, self.clock()
        kept_front, kept_bed = self._blend_reuse(front_cls, bed_cls)
        for kept in (kept_front, kept_bed):          # 0.10.0a12: one playing as an extra comes into its new role
            if kept in self.extras:
                self.extras.remove(kept)
        old = [i for i in (self.instrument, self.bed) if i is not None and i is not kept_front and i is not kept_bed]
        for inst in old:                      # frozen: later changes to the shared registry
            inst.host.__dict__["params"] = copy.deepcopy(inst.host.params)   # do not reach it
            e.set_lane_amp(inst.host.lane, 0.0, lag=fade)
            self._blend_out.append((inst, now + fade + 0.3))
        self.bed = kept_bed
        self._land_glides()
        self._leave_controls()
        used = {seat.lane for seat in self._seats()}
        if kept_front is not None:
            used.add(kept_front.host.lane)
        for lane in range(getattr(e, "LANES", 3)):
            if lane not in used:
                e.set_lane_amp(lane, 0.0, lag=0.0)     # silent before anything starts on it
        if bed_level is not None and "bed.level" in self.params:
            self.params["bed.level"].set(bed_level)
        self._role_fade = fade
        try:
            if bed_cls is not None and kept_bed is None:
                taken = (kept_front.host.lane,) if kept_front is not None else ()
                bed = bed_cls(Seat(self, self.registry_for(bed_cls), bed_map, self._free_lane(taken)))
                self.bed = bed
                bed.activate()
            self._use(front_cls, self.registry_for(front_cls), front_map, instance=kept_front)
        finally:
            self._role_fade = None
        self.log(f"{front_cls.name}" + (f" with {bed_cls.name} behind" if bed_cls else "")
                 + f" blends in over {fade:g} s while the old sound fades out.")
        return True

    def _tick_bed(self, now: float) -> None:
        for item in list(self._blend_out):
            inst, ends = item
            if now >= ends:
                self._blend_out.remove(item)
                try:
                    inst.deactivate()
                    inst.release_resources()
                except Exception as exc:
                    self.log(f"{type(inst).name} did not stop cleanly ({exc}).")
            else:
                inst.update(now)
        for item in list(self._fading_out):
            inst, ends = item
            if now >= ends:
                self._fading_out.remove(item)
                try:
                    inst.release_resources()
                except Exception as exc:               # never stop the front instrument
                    self.log(f"{type(inst).name} did not stop cleanly ({exc}).")
            else:
                inst.update(now)
        for inst in self.extras:
            inst.update(now)
        load = float(getattr(self.engine, "dsp_avg", 0.0) or 0.0)
        if load >= PLAYERS_WARN_DSP and len(self.players()) > 1:
            if not self._warned_busy:
                self._warned_busy = True
                self.log(f"The computer is getting busy ({load:.0f}%): stop an instrument before starting another "
                         "(muting only silences it, it still uses the computer).")
        elif load < PLAYERS_WARN_DSP - 8:
            self._warned_busy = False
        if self.bed is None:
            self._busy_since = None
            return
        self.bed.update(now)
        load = float(getattr(self.engine, "dsp_avg", 0.0) or 0.0)
        if load < BUSY_DSP:
            self._busy_since = None
        elif self._busy_since is None:
            self._busy_since = now
        elif now - self._busy_since >= BUSY_S:
            self._busy_since = None
            victim = self.extras[-1] if self.extras else self.bed
            name = type(victim).name
            self.stop_player(type(victim))
            self.log(f"The computer is too busy for all these instruments (audio load {load:.0f}%): "
                     f"{name} in the background faded out.")

    @property
    def selector_open(self) -> bool:
        """The Instruments page is open (it replaced the Stage 1 selector, NAV-A)."""
        return self.nav.page == "instruments"

    def open_selector(self, open_: bool = True) -> None:
        if open_:
            self.open_page("instruments")
        elif self.selector_open:
            self.open_page(None)

    def _current_index(self) -> int:
        current = self._pending or type(self.instrument)
        return self.choices.index(current) if current in self.choices else 0

    @property
    def trimming(self) -> bool:
        return self.trimmer is not None and self.trimmer.active

    def _end_trim(self) -> None:
        if self.trimming:
            self.trimmer.close()
            self.log("Trim cancelled: the sound is as it was.")

    def open_page(self, page: str | None) -> None:
        """Open a page (from a controller or the screen); None returns to playing."""
        self.slot_confirm = self.slot_arm = None
        self._chooser_clear = False
        if page != "samples":
            self._end_trim()
        self.nav.open(page, self._current_index() if page == "instruments" else None)

    def _navigate(self, action: str) -> None:
        nav = self.nav
        if action == "page_controls":                     # Chord: picture <-> controls (NAV-B)
            nav.page = None
            nav.view = "picture" if nav.view == "controls" else "controls"
            nav.grab = False
            nav.changed()
        elif action in PAGE_ACTIONS:
            page = PAGE_ACTIONS[action]
            self.slot_confirm = self.slot_arm = None
            self._end_trim()
            nav.toggle(page, self._current_index() if page == "instruments" else None)
        elif action == "back":
            self._back()
        elif action == "ok":
            self._ok()
        elif nav.page == "instruments":
            if action in ("nav_left", "nav_right"):
                nav.move(-1 if action == "nav_left" else 1, len(self.choices[:8]) + (1 if self.has_climate_pad else 0))
        elif nav.page == "samples":
            self._samples_arrow(action)
        elif nav.page is None and nav.view == "controls":
            self._controls_arrow(action)
        elif nav.page is None and self.instrument.field_nav:
            self._field_arrow(action)

    # NAV-B: what OK, Back and the arrows do while playing and on the Samples page.

    def _back(self) -> None:
        nav = self.nav
        if self.trimming:                                # SP-C: Note leaves the sound as it was
            self._end_trim()
            nav.changed()
            return
        if self.slot_confirm is not None or self.slot_arm is not None:   # SP-B: Note cancels
            self.slot_confirm = self.slot_arm = None
            self.log("Cancelled.")
            nav.changed()
            return
        if nav.page == "climate":                         # 0.11.2a1: back to the Instruments page it was opened from
            self.open_page("instruments")
        elif nav.page is not None:
            nav.open(None)
        elif nav.view == "controls":
            if nav.grab:
                nav.grab = False
            else:
                nav.view = "picture"
            nav.changed()
        elif self.instrument.field_nav:
            nav.cell = None
            self.instrument.nav_cell = None
            self.instrument.nav_cancel()
            nav.changed()

    def _ok(self) -> None:
        nav = self.nav
        if nav.page == "instruments":
            choices = self.choices[:8]
            if 0 <= nav.cursor < len(choices):
                self._choose(choices[nav.cursor])
            elif self.has_climate_pad and nav.cursor == len(choices):
                self.open_page("climate")
        elif nav.page == "samples" and self.trimming:                  # SP-C: save a copy
            self.trimmer.save()
        elif nav.page == "samples" and self.slot_confirm is not None:   # SP-B: confirmed
            kind, index = self.slot_confirm
            self.slot_confirm = None
            nav.changed()
            if self.slot_action:
                self.slot_action(kind, index)
        elif nav.page == "samples":
            rel = self.nav_sample_rel()
            if rel and self.sample_ok:
                self.sample_ok(rel)
        elif nav.page is not None:
            pass
        elif nav.view == "controls":
            if self.nav_controls():
                nav.grab = not nav.grab
                nav.changed()
        elif self.instrument.field_nav and not self.switching:
            if self._show_cell():
                x, y = nav.cell
                self.instrument.handle_touch("pad", (x, y, True))
                self.instrument.handle_touch("pad", (x, y, False))
        else:
            self.open_page(nav.last)                     # reopen the page used last

    def _show_cell(self) -> bool:
        """Show the field square (where it was, or the middle). True if it was showing."""
        nav, now = self.nav, self.clock()
        shown = nav.cell is not None and now - nav.cell_at < CELL_SHOW_S
        if nav.cell is None:
            nav.cell = (3, 3)
        nav.cell_at = now
        self.instrument.nav_cell = nav.cell
        nav.changed()
        return shown

    def _field_arrow(self, action: str) -> None:
        nav = self.nav
        if self._show_cell():
            dx, dy = {"nav_left": (-1, 0), "nav_right": (1, 0), "nav_up": (0, -1),
                      "nav_down": (0, 1)}[action]
            nav.cell = (max(0, min(7, nav.cell[0] + dx)), max(0, min(7, nav.cell[1] + dy)))
            self.instrument.nav_cell = nav.cell

    def nav_groups(self) -> list:
        """The Controls tabs: the instrument's groups, or one tab of all its controls."""
        groups = [(g[0], tuple(g[2])) for g in self.instrument.control_groups()]
        if not groups:
            groups = [("", tuple(pid for pid in self.params.ids()
                                 if not pid.startswith("input.")))]
        return groups

    def nav_controls(self) -> tuple:
        """The bars on the current Controls tab."""
        groups = dict(self.nav_groups())
        if self.nav.tab not in groups:
            self.nav.tab = self.nav_groups()[0][0]
        return tuple(pid for pid in groups[self.nav.tab] if pid in self.params.ids())

    def nav_control_id(self) -> str:
        pids = self.nav_controls()
        return pids[min(self.nav.control, len(pids) - 1)] if pids else ""

    def _controls_arrow(self, action: str) -> None:
        nav = self.nav
        pids = self.nav_controls()
        if not pids:
            return
        nav.control = min(nav.control, len(pids) - 1)
        if action in ("nav_up", "nav_down"):
            nav.grab = False
            nav.control = max(0, min(len(pids) - 1, nav.control + (1 if action == "nav_down" else -1)))
        elif nav.grab:                                   # ◄ ► change the grabbed value
            p = self.params[pids[nav.control]]
            sign = 1 if action == "nav_right" else -1
            if p.step:
                value = p.value + sign * p.step
            else:
                value = p.from_normalized(p.normalized() + sign / VALUE_STEPS)
            self.set_from_screen(p.id, value)
        else:                                            # ◄ ► change tab
            labels = [g[0] for g in self.nav_groups()]
            i = labels.index(nav.tab) if nav.tab in labels else 0
            nav.tab = labels[max(0, min(len(labels) - 1, i + (1 if action == "nav_right" else -1)))]
            nav.control = 0
        nav.changed()

    # The sample grid (SP-A) ---------------------------------------------------------

    def _on_slot_pad(self, index: int) -> None:
        """A pad on the Samples page: select that slot and play its sound; pressed again
        while it plays, stop it. SP-B2 (Roy, 2026-12-05: no holding): Record arms the
        selected slot, Record again records, Record a third time stops; Clear asks to
        delete the selected sound, Clear again (or Session) deletes, Note cancels."""
        if self.trimming:                               # SP-C: the pads are the timeline
            self.trimmer.box(index, end=True if self.shift_held else None)
            return
        recording = self.record_slot()
        if recording is not None:
            self.log(f"Recording into slot {recording + 1}: press Record to stop.")
            return
        self.slot_confirm = None                        # another pad: the question goes
        self.nav.sample = index
        self.nav.changed()
        rel = self.nav_sample_rel()
        if self.slot_arm is not None:                   # armed: the pad moves the target
            self._arm(index)
        elif rel and self.sample_tap:
            self.sample_tap(rel)

    def _arm(self, index: int) -> None:
        self.slot_arm = index
        rel = self.sample_grid.rel(index) if self.sample_grid is not None else ""
        over = f" (over {Path(rel).stem}, which stays in the sample folder)" if rel else ""
        self.log(f"Slot {index + 1} armed{over}: the pads show the input level. "
                 "Record starts, Note cancels.")
        self.nav.changed()

    def _grid_trim(self) -> None:
        """Fixed Length on the Samples page (SP-C): open the selected sound's timeline on
        the pads; pressed again, leave it as it was."""
        if self.trimming:
            self._end_trim()
        elif self.record_slot() is not None or self.slot_arm is not None:
            self.log("Finish recording first (Record stops, Note cancels).")
            return
        elif not self.nav_sample_rel():
            self.log(f"Slot {self.nav.sample + 1} is empty: nothing to trim.")
            return
        elif self.trim_open:
            self.slot_confirm = None
            self.trim_open(self.nav.sample)
        self.nav.changed()

    def _grid_record(self) -> None:
        """Record on the Samples page: arm, record, stop (SP-B2)."""
        if self.trimming:
            self.log("Trimming: Session saves, Note cancels.")
            return
        recording = self.record_slot()
        if recording is not None:
            if self.slot_action:
                self.slot_action("record_stop", recording)
        elif self.recording() and self.record_toggle:
            self.record_toggle()                        # a take started elsewhere: stop it
        elif self.slot_arm is not None:
            index, self.slot_arm = self.slot_arm, None
            if self.slot_action:
                self.slot_action("record", index)
            self.nav.changed()
        else:
            self.slot_confirm = None
            self._arm(self.nav.sample)

    def _grid_clear(self) -> None:
        """Clear on the Samples page: ask, then Clear again deletes (SP-B2)."""
        if self.trimming:
            self.log("Trimming: Session saves, Note cancels.")
            return
        index = self.nav.sample
        if self.slot_confirm == ("delete", index):
            self.slot_confirm = None
            self.nav.changed()
            if self.slot_action:
                self.slot_action("delete", index)
            return
        rel = self.nav_sample_rel()
        if not rel:
            self.log(f"Slot {index + 1} is already empty.")
            return
        self.slot_arm = None
        self.slot_confirm = ("delete", index)
        self.log(f"Delete {Path(rel).stem}? Press Clear again (or Session) to delete, "
                 "Note cancels.")
        self.nav.changed()

    GRID_DIAG_LINES = 30        # grid-page button presses logged per session (SP-B2)

    def _grid_diagnose(self, e: ControlEvent, action: str) -> None:
        """Log what reaches the grid page, so the log shows what the hardware sends
        (Roy, 2026-12-05: Shift + pad and Clear + pad seemed to do nothing)."""
        if self._grid_diag < self.GRID_DIAG_LINES:
            self._grid_diag += 1
            self.log(f"Grid page: {e.device} {e.control} {e.kind} ({action}), "
                     f"slot {self.nav.sample + 1} selected")

    def _samples_arrow(self, action: str) -> None:
        nav = self.nav
        if self.trimming:                               # SP-C: fine-tune; ▲ ▼ start or end
            if action in ("nav_left", "nav_right"):
                step = (8 if self.shift_held else 1) * (1 if action == "nav_right" else -1)
                self.trimmer.nudge(step)
            else:
                self.trimmer.toggle_point()
            nav.changed()
            return
        if action in ("nav_left", "nav_right") and self.shift_held:
            # Shift + ◄ ►: which voice "Use for" chooses for
            self.instrument.step_sample_focus(1 if action == "nav_right" else -1)
        else:
            dx, dy = {"nav_left": (-1, 0), "nav_right": (1, 0), "nav_up": (0, -1),
                      "nav_down": (0, 1)}[action]
            x, y = nav.sample % 8, nav.sample // 8
            nav.sample = max(0, min(7, y + dy)) * 8 + max(0, min(7, x + dx))
        nav.changed()

    def nav_sample_rel(self) -> str:
        grid = self.sample_grid
        return grid.rel(self.nav.sample) if grid is not None and self.nav.page == "samples" else ""

    def _preset_leds(self, driver) -> dict:
        """The Presets page on the pads: pad 1 (top left, row by row) is the first preset,
        factory ones dim in the instrument's colour, user ones dim white-blue, the
        current one bright white; pads with no preset are dark."""
        leds = {driver.led_index("pad", x, y): OFF for y in range(8) for x in range(8)}
        kinds, current, armed = self.preset_slots()
        base = tuple(c // 2 for c in type(self.instrument).palette[0])    # 0-255 to 0-127
        for i, kind in enumerate(kinds[:64]):
            colour = (0, 50, 80) if kind == "user" else tuple(max(8, c // 3) for c in base)
            if i == armed:
                colour = (127, 0, 0)                  # waiting for the second Shift-tap
            elif i == current:
                colour = (127, 127, 127)
            leds[driver.led_index("pad", i % 8, i // 8)] = colour
        return leds

    def _slot_leds(self, driver) -> dict:
        """The 64 slots in their colours, empty ones dark, the selected one pulsing
        white and its colour; a slot whose file has gone glows faintly."""
        grid = self.sample_grid
        leds = {driver.led_index("pad", x, y): OFF for y in range(8) for x in range(8)}
        if grid is None:
            return leds
        if self.trimming:
            return self._trim_leds(driver, leds)
        library = self.sample_library
        for i in range(64):
            colour = grid.colour(i)
            if colour is None:
                continue
            gone = library is not None and getattr(library, "result", None) is not None \
                and library.find(grid.rel(i)) is None
            div = 12 if gone else 2                         # 0-255 to 0-127, dim if gone
            leds[driver.led_index("pad", i % 8, i // 8)] = tuple(c // div for c in colour)
        now = self.clock()
        blink = int(now * 4) % 2 == 0
        recording = self.record_slot()
        target = recording if recording is not None else self.slot_arm
        if target is not None:                          # SP-B2: armed or recording
            self._meter_leds(driver, leds)
            on = (127, 0, 0) if recording is not None else (127, 20, 20)
            off = (40, 0, 0) if recording is not None else OFF
            fast = int(now * (6 if recording is not None else 2)) % 2 == 0
            leds[driver.led_index("pad", target % 8, target // 8)] = on if fast else off
            return leds
        if self.slot_confirm is not None:               # waiting for Clear, Session or Note
            j = self.slot_confirm[1]
            leds[driver.led_index("pad", j % 8, j // 8)] = (127, 10, 0) if blink else OFF
            return leds
        i = self.nav.sample
        if i == recording:
            return leds
        phase = (self.clock() % CURSOR_PULSE_S) / CURSOR_PULSE_S
        k = 0.5 + 0.5 * math.cos(2 * math.pi * phase)
        base = tuple(c // 2 for c in (grid.colour(i) or (40, 40, 40)))
        leds[driver.led_index("pad", i % 8, i // 8)] = tuple(
            int(b + (127 - b) * k * 0.7) for b in base)
        return leds

    def _trim_leds(self, driver, leds) -> dict:
        """SP-C: the 64 boxes left to right, top to bottom, lit by loudness in the slot's
        colour; inside the kept part bright, outside dim. The start box is green, the end
        box red; the one ◄ ► move blinks."""
        t = self.trimmer
        colour = (self.sample_grid.colour(t.slot) if self.sample_grid is not None else None) \
            or (200, 200, 200)
        peaks = t.peaks or (0.0,) * 64
        first = min(63, int(t.start * 64))
        last = max(first, min(63, int(math.ceil(t.end * 64)) - 1))
        for i in range(64):
            inside = first <= i <= last
            k = (0.25 + 0.75 * peaks[i]) if inside else (0.03 + 0.12 * peaks[i])
            leds[driver.led_index("pad", i % 8, i // 8)] = tuple(int(c / 2 * k) for c in colour)
        blink = int(self.clock() * 4) % 2 == 0
        for i, rgb, point in ((first, (0, 127, 20), "start"), (last, (127, 0, 0), "end")):
            if t.point == point and not blink:
                rgb = tuple(c // 4 for c in rgb)
            leds[driver.led_index("pad", i % 8, i // 8)] = rgb
        return leds

    METER_FLOOR_DB = -48.0
    PREVIEW_DB = -12.0          # SP-B2: line in heard while a slot is armed or recording

    def previewing(self) -> bool:
        return self.slot_arm is not None or self.record_slot() is not None

    def _apply_input(self) -> None:
        """Input gain and dry monitoring; while a grid slot is armed or recording, the
        line input is heard at PREVIEW_DB at least (Roy: "there was not audio preview").
        The Dry monitoring setting itself is not changed."""
        dry = self.params.value("input.dry")
        if self._previewing:
            dry = max(dry, self.PREVIEW_DB)
        self.engine.set_input(self.params.value("input.gain"), dry)

    def _update_preview(self) -> None:
        want = self.previewing()
        if want != self._previewing:
            self._previewing = want
            self._apply_input()

    def _meter_leds(self, driver, leds) -> None:
        """Armed or recording: the whole grid is an input level meter, rising from the
        bottom row (green, then amber, the top row red at 0 dB)."""
        level = max(0.0, float(self.input_level() or 0.0))
        db = 20 * math.log10(level) if level > 1e-6 else -120.0
        rows = max(0.0, min(8.0, 8 * (db - self.METER_FLOOR_DB) / -self.METER_FLOOR_DB))
        for k in range(8):                              # k = 0 is the bottom row
            y = 7 - k
            colour = (0, 110, 20) if k < 5 else (110, 80, 0) if k < 7 else (127, 0, 0)
            lit = rows > k
            for x in range(8):
                leds[driver.led_index("pad", x, y)] = colour if lit else \
                    tuple(c // 14 for c in colour)

    def nav_view(self, view: str) -> None:
        """The screen swapped picture and controls itself (NAV-B): follow it."""
        if view in ("picture", "controls") and view != self.nav.view:
            self.nav.view, self.nav.grab = view, False
            self.nav.changed()

    def nav_tab(self, label: str) -> None:
        """A tab chosen on the screen (NAV-B)."""
        if label in [g[0] for g in self.nav_groups()] and label != self.nav.tab:
            self.nav.tab, self.nav.control, self.nav.grab = label, 0, False
            self.nav.changed()

    def update_nav(self) -> None:
        """The field square hides a while after the arrows were last used."""
        nav = self.nav
        if nav.cell is not None and self.clock() - nav.cell_at > CELL_SHOW_S:
            self.instrument.nav_cell = None
            nav.cell = None
            nav.changed()

    MIX_STEPS = (-24.0, -12.0, -6.0, 0.0)          # the four level rows of the mixer on the pads, lowest first
    MIX_SHOWN = (-36.0, -18.0, -9.0, -3.0)         # a row lights when the level is above this

    def _mix_rows(self) -> dict:
        """0.10.0 (Roy): the mixer on the pads, above the instrument row: mutes, then four rows
        of level (lowest nearest the instruments), then solos. Row indexes (y) by role."""
        d = -1 if self.selector_row >= 4 else 1
        y = lambda n: self.selector_row + d * n
        rows = {"mute": y(1), "bars": [y(2 + k) for k in range(4)], "solo": y(6), "front": y(7)}
        return rows if all(0 <= v < 8 for v in [rows["mute"], rows["solo"], rows["front"], *rows["bars"]]) else {}

    def _on_selector_pad(self, e: ControlEvent) -> None:
        if e.kind != "press" or e.control != "pad" or e.x is None or e.y is None:
            return
        if e.y == self.selector_row and e.x < len(self.choices):
            self._choose(self.choices[e.x])
            return
        if e.y == self.selector_row and self.has_climate_pad and e.x == len(self.choices[:8]):
            self.open_page("climate")                        # 0.11.2a1: the Climate pad, next to the instruments
            return
        rows = self._mix_rows()
        if not rows or e.x >= len(self.choices):
            return
        cls = self.choices[e.x]
        inst = self.player(cls.id)
        if inst is None:
            return
        if e.y == rows["front"] and self.shift_held and self.toggle_hear(cls.id):
            return                                        # 0.10.1a11: Shift + top row = PRISM hears this one
        if e.y == rows["front"]:                          # the selector: this one is the one you play and edit
            if inst is not self.instrument:
                self.select(cls.id, keep=True, close=False)
        elif e.y == rows["mute"]:
            self.toggle_mix(cls.id, "mute")
        elif e.y == rows["solo"]:
            self.toggle_mix(cls.id, "solo")
        elif e.y in rows["bars"]:
            k = rows["bars"].index(e.y)                  # 0 = the lowest row
            now = self.mix_db(inst)
            same = abs(now - self.MIX_STEPS[k]) < 0.5
            if same:                                     # the same row again: one step down (or off)
                self.set_mix(cls.id, db=self.MIX_STEPS[k - 1] if k > 0 else MIX_FLOOR_DB)
            else:
                self.set_mix(cls.id, db=self.MIX_STEPS[k])

    def hear_ticked(self, iid: str) -> bool | None:
        """Does PRISM (playing) hear instrument `iid`? None when PRISM is not playing or has no tick for it."""
        prism = self.player("prism")
        pid = f"prism.from_{iid}"
        if prism is None or iid == "prism" or pid not in prism.params:
            return None
        return bool(int(prism.params.value(pid)))

    def toggle_hear(self, iid: str) -> bool:
        """0.10.1a11 (Roy: PRISM's tick boxes on the Launchpad): flip whether PRISM hears `iid`."""
        now = self.hear_ticked(iid)
        if now is None:
            return False
        prism = self.player("prism")
        prism.host.set_from_screen(f"prism.from_{iid}", 0 if now else 1)
        self.log(f"PRISM {'no longer hears' if now else 'now hears'} {next(c.name for c in self.choices if c.id == iid)}.")
        return True

    def toggle_player(self, cls) -> bool:
        """0.10.0 (Roy: "just a toggle with a press"): choosing an instrument that is not playing
        starts it (it comes to the front, the rest keep playing); choosing one that plays stops it.
        The only instrument playing cannot be stopped."""
        playing = self.players()
        if cls not in [type(i) for i in playing]:
            return self.select(cls.id, keep=True, close=False)
        if len(playing) <= 1:
            self.log(f"{cls.name} is the only instrument playing: start another one first.")
            return False
        if cls is type(self.instrument):                 # the front one stops: the next comes to the front
            nxt = self.bed if self.bed is not None else self.extras[0]
            return self.select(type(nxt).id, keep=False, close=False)
        return self.stop_player(cls)

    def _mixer_knobs(self, device: str) -> bool:
        """0.10.6a2: with the Instruments page open, a controller's knobs are the global settings."""
        return bool(self.selector_open and not self.switching and
                    any(k[0] == device for k in self.mixer_encoders))

    def _mixer_event(self, e: ControlEvent) -> bool:
        """0.10.0: on the Instruments page, Launch Control strip n belongs to the instrument in
        column n: its fader sets the level, the upper button mutes, the lower one solos."""
        x = e.x
        if x is None or x >= len(self.choices[:8]):
            return False
        cls = self.choices[x]
        inst = self.player(cls.id)
        if e.control == "fader":
            if inst is None:
                return True
            position = e.value / 127.0
            m = self.mix_of(cls.id)
            if self.takeover.move(("mix", e.device, x), position, self.db_to_fader(self.mix_db(inst))):
                self.set_mix(cls.id, db=self.fader_to_db(position))
            return True
        if e.control in ("button_upper", "button_lower") and e.kind == "press":
            if inst is not None:
                self.toggle_mix(cls.id, "mute" if e.control == "button_upper" else "solo")
            return True
        return e.control in ("button_upper", "button_lower")

    def _choose(self, cls) -> None:
        """An instrument chosen on the Instruments page (pad or OK). BG-A: with Shift
        held, the current one keeps playing in the background; after Clear, the
        background instrument fades out."""
        if self._chooser_clear:
            self._chooser_clear = False
            self.nav.changed()
            if self.stop_player(cls):
                pass
            else:
                self.log("Clear and then an instrument stops it only while it plays in "
                         "the background.")
            return
        if self.shift_held and cls in [type(i) for i in self.players()]:
            self.select(cls.id, keep=True, close=False)   # Shift: bring a playing one to the front
        else:
            self.toggle_player(cls)

    # Events -----------------------------------------------------------------

    DIAG_LINES = 40             # at most this many controller diagnostics per session

    def _diagnose(self, e: ControlEvent) -> None:
        """Log what a controller sends while its Shift is held, and messages BIOME does
        not recognise, each once (SG-D2: Roy found Shift + knob did nothing), so the
        log shows what the hardware really does."""
        if e.control == "shift" and e.kind in ("press", "release"):
            self._shift_held[e.device] = e.kind == "press"
            return
        if e.kind == "unmapped" and e.device != "MIDI":
            key, text = (e.device, "unmapped", e.control), f"{e.device} sent a message BIOME does not use: {e.control}"
        elif self._shift_held.get(e.device) and e.kind in ("press", "turn", "position"):
            key = (e.device, "shift", e.control, e.x, e.y, e.kind)
            where = "" if e.x is None else f" {e.x + 1}" + ("" if e.y is None else f", row {e.y + 1}")
            text = f"With Shift held, {e.device} sent: {e.control}{where} {e.kind}"
        else:
            return
        if key not in self._diag_seen and len(self._diag_seen) < self.DIAG_LINES:
            self._diag_seen.add(key)
            self.log(text)

    def handle(self, e: ControlEvent) -> None:
        self._diagnose(e)
        if e.kind == "connected":
            # Send the full LED state again, and clear every other LED too: another app
            # may have left lights on (coexistence safeguards, 0.6.0a4).
            driver = self.midi.driver(e.device)
            every = driver.all_led_indices() if driver is not None else []
            if every:
                self._led_sent[e.device] = {i: None for i in every}
            else:
                self._led_sent.pop(e.device, None)
            return
        if e.kind == "disconnected":
            self._on_disconnect(e.device)
            return
        if e.control in ("pad", "pads") and (self.selector_open or self.switching) \
                and e.device in (self.selector_devices | self.pad_devices):
            if e.kind == "press" and self.selector_open and e.device in self.selector_devices:
                self._on_selector_pad(e)
            elif e.kind == "release" and not self.switching and e.device in self.pad_devices:
                self.instrument.handle_pad(e)    # a pad held before the selector opened
            return
        if e.control in ("pad", "pads") and self.nav.page == "climate" and not self.switching \
                and e.device in self.pad_devices:
            self._climate_pad(e)
            return
        if e.control in ("pad", "pads") and self.nav.page == "presets" and not self.switching \
                and e.device in self.pad_devices:
            if e.kind == "press" and e.x is not None and e.y is not None:
                if self.preset_pad:
                    self.preset_pad(e.y * 8 + e.x, self.shift_held)
            elif e.kind == "release":
                self.instrument.handle_pad(e)    # a pad held before the page opened
            return
        if e.control in ("pad", "pads") and self.nav.page == "samples" and not self.switching \
                and e.device in self.pad_devices:
            if e.kind == "press" and e.x is not None and e.y is not None:
                self._on_slot_pad(e.y * 8 + e.x)
            elif e.kind == "release":
                self.instrument.handle_pad(e)    # a pad held before the page opened
            return
        if e.device in self.pad_devices and e.control in ("pad", "pads"):
            if e.kind == "pressure":
                self.instrument.handle_pressure(e)
            elif e.kind in ("press", "release"):
                self.instrument.handle_pad(e)
            return
        if self.selector_open and not self.switching and e.control in ("fader", "button_upper", "button_lower") \
                and self._mixer_event(e):
            return
        if "Launch Control" in e.device and not self.switching and self._climate_control(e):
            return
        if e.control == "encoder":
            if self._mixer_knobs(e.device):                # the Instruments page: global settings only
                a = self.mixer_encoders.get((e.device, e.y, e.x))
                pid = a["parameter"] if a else None
            else:
                a = self.encoder_map.get((e.device, e.y, e.x))
                pid = self.instrument.resolve(a["parameter"], touched=True) if a else None
            if a:
                self._adjusting = (pid, self.clock())
            if a and e.kind == "turn":
                self._turn(pid, e.value)
            elif a and e.kind == "position":     # encoder in absolute mode: treat as a fader
                self._absolute(("enc", e.device, pid, e.x, e.y), pid, e.value)
            return
        if e.control == "fader":
            a = self.fader_map.get((e.device, e.x))
            if a:
                pid = self.instrument.resolve(a["parameter"], touched=True)
                if pid == "master.volume" and self.shift_held and self.bed is not None:
                    pid = "bed.level"            # BG-A: Shift + fader 8
                self._adjusting = (pid, self.clock())
                self._absolute((e.device, e.x, pid), pid, e.value)
            return
        if e.kind in ("press", "release") and self.nav.page == "samples" and \
                (e.device, e.control) in self.page_buttons and not self.switching:
            if e.kind == "press":
                action = self.page_buttons[(e.device, e.control)]
                self._grid_diagnose(e, action)
                if action == "trim":
                    self._grid_trim()
            return
        if e.kind in ("press", "release"):
            a = (self.button_map.get((e.device, e.control, e.x))
                 or self.button_map.get((e.device, e.control, None)))
            if a and a["action"] == "all_off":        # 0.10.1a16: hold it for PANIC_HOLD_S: reopen the audio
                self._panic_since = self.clock() if e.kind == "press" else None
            if a and a["action"] in SHARED_ACTIONS:
                if e.kind == "press" and self.nav.page == "samples":
                    self._grid_diagnose(e, a["action"])
                if e.kind == "press" and not (not self.switching and
                                              self.instrument.intercept_shared(a["action"])):
                    self._action(a["action"])
            elif a and not self.switching:       # the instrument's own button (2A)
                if a["action"] in ("modifier", "shift"):
                    self.shift_held = e.kind == "press"
                if self.selector_open and a["action"] in ("modifier", "shift", "clear"):
                    if a["action"] == "clear" and e.kind == "press":
                        self._chooser_clear = not self._chooser_clear   # BG-A
                        self.nav.changed()
                    if e.kind == "press":
                        if a["action"] == "modifier":
                            # 0.10.6a5 (Roy): the instrument still knows Shift is held (the release always reached it),
                            # so Shift + a button works on this page too, for example PRISM's Shift + Fixed Length = Line in
                            self.instrument.handle_button("modifier", True)
                        return                   # on the Instruments page they are its own
                if self.nav.page == "samples" and e.kind == "press":
                    self._grid_diagnose(e, a["action"])
                    if a["action"] == "clear" and self.sample_grid is not None:
                        self._grid_clear()
                        return
                    if a["action"] in ("modifier", "shift", "clear"):
                        return                   # SP-B: on the sample grid these are its own
                if a["action"] == "clear" and self.scene_clear_tap and not self.switching:
                    # 0.10.1a22: Clear is also half of "Clear + scene button". Instruments where Clear is a
                    # one-shot or a toggle (ORBITAL, PRISM) get it when it is let go, and only if no scene
                    # button was pressed meanwhile; the others use Clear as a held modifier and get it at once.
                    if e.kind == "press":
                        self._clear_held, self._clear_used = True, False
                        self._clear_since = self.clock()
                    else:
                        self._clear_held = False
                    if getattr(self.instrument, "clear_on_release", False):
                        if e.kind == "release" and not self._clear_used:
                            self.instrument.handle_button("clear", True)
                            self.instrument.handle_button("clear", False)
                        return
                self.instrument.handle_button(a["action"], e.kind == "press")

    def _turn(self, pid: str, ticks: int) -> None:
        """A relative encoder step (2C, Roy: "all knobs could be smoothed a bit"). A
        fast turn's large steps are limited, and a continuous value glides to its new
        position over encoder_glide_s instead of jumping; further turns during the glide
        add to where it is heading."""
        p = self.params[pid]
        ticks = max(-self.max_ticks, min(self.max_ticks, int(ticks)))
        if p.step:
            self._turn_stepped(p, ticks)
            return
        glide = self._glide.get(pid) if pid in self._turning else None
        heading = glide[1] if glide else p.normalized()      # a preset glide is ended
        target = max(0.0, min(1.0, heading + ticks / self.ticks_full))
        if self.encoder_glide_s <= 0:
            self._set(pid, p.from_normalized(target))
            return
        self._glide[pid] = (p.normalized(), target, self.clock(), self.encoder_glide_s,
                            p._clean(p.from_normalized(target)))
        self._turning.add(pid)
        self._changed[pid] = self.clock()

    TICKS_PER_STEP = 6          # a stepped parameter moves one step per this many ticks

    def _turn_stepped(self, p, ticks: int) -> None:
        """Stepped parameters (key, scale, population, transpose): small turns add up
        until they make a whole step. Without this, a step smaller than half a value
        was rounded straight back and the knob seemed dead (Roy, 2C)."""
        steps = max(1, round((p.maximum - p.minimum) / p.step))
        per_full = min(self.ticks_full, steps * self.TICKS_PER_STEP)
        pos = self._step_pos.get(p.id)
        if pos is None or p._clean(p.from_normalized(pos)) != p.value:
            pos = p.normalized()                 # changed elsewhere: start from its value
        pos = max(0.0, min(1.0, pos + ticks / per_full))
        self._step_pos[p.id] = pos
        self._set(p.id, p.from_normalized(pos))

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

    ADJUST_SHOW_S = 2.5         # how long the screen shows the control last moved (2G)

    def adjusting(self) -> tuple:
        """(name, value text, species index or None, waiting for takeover) for the
        knob or fader last moved by hand, while it is recent; else (). The picture
        shows it, so Roy need not switch to the Controls page (2G)."""
        if not self._adjusting:
            return ()
        pid, t = self._adjusting
        if self.clock() - t > self.ADJUST_SHOW_S or pid not in self.params:
            return ()
        p = self.params[pid]
        waiting = any(k[-1] == pid or (len(k) > 2 and k[2] == pid) for k in self._fader_hint)
        return (p.name, p.value_text(), self.instrument.control_species(pid), waiting)

    def _action(self, action: str) -> None:
        if action == "mute":
            self.toggle_mute()
        elif action == "all_off":
            self.all_off()
        elif action == "selector":
            self.open_selector(not self.selector_open)
        elif action in ("preset_next", "preset_previous") and self.preset_step and not self.switching:
            self.preset_step(1 if action == "preset_next" else -1)
        elif action == "record" and self.nav.page == "samples" and self.sample_grid is not None:
            self._grid_record()
        elif action == "record" and self.record_toggle:
            self.record_toggle()
        elif action == "master_record" and self.master_record_toggle:
            self.master_record_toggle()
        elif action in SCENE_ACTIONS and self.scene_clear_tap and self._clear_held:
            self._clear_used = True              # 0.10.1a22 (Roy): Clear held + a scene button clears that scene
            self.scene_clear_tap(SCENE_ACTIONS.index(action))
        elif action in SCENE_ACTIONS and self.scene_tap:
            self.scene_tap(SCENE_ACTIONS.index(action), self.shift_held)
        elif action in NAV_ACTIONS or action in PAGE_ACTIONS:
            self._navigate(action)

    # Requests from the screen (via the control thread) --------------------------

    def set_mute(self, muted: bool) -> None:
        if muted != self.engine.muted:
            self.engine.set_mute(muted)
            self.log("MUTED" if muted else "Unmuted")

    def toggle_mute(self) -> None:
        self.set_mute(not self.engine.muted)

    def all_off(self) -> None:
        self.instrument.release_all()
        if self.bed is not None:
            self.bed.release_all()
        for inst in self.extras:
            inst.release_all()
        for inst in (self.instrument, self.bed, *self.extras):
            hook = getattr(inst, "on_all_off", None)       # 0.10.35a1: RESONANCE also stops Rain
            if hook is not None:
                hook()
        self.log("All voices released")

    def set_from_screen(self, pid: str, value: float) -> None:
        """A parameter set on the screen. Faders on that parameter must pick it up again."""
        self._set(pid, value)
        self.takeover.release_parameter(pid)

    def touch(self, name: str, value) -> None:
        """A screen request for the instrument (for example "note": hold to play)."""
        if not self.switching:
            self.instrument.handle_touch(name, value)

    # Parameters ---------------------------------------------------------------

    def instrument_values(self) -> dict[str, float]:
        """The active instrument's own parameter values (what a preset saves). A value
        still gliding after a recall counts as already at its target."""
        keep = getattr(self.instrument, "not_in_presets", ())
        return {pid: self._glide[pid][4] if pid in self._glide else self.params.value(pid)
                for pid in self.params.ids() if pid not in SHARED_PARAMETER_IDS and pid not in keep}

    def apply_values(self, values: dict[str, float], glide_s: float = 0.0) -> None:
        """Recall a preset (1C): every instrument parameter moves to its value in
        `values`, or to its default if the preset does not mention it. Values glide over
        `glide_s` seconds instead of jumping; stepped parameters (transpose) change at
        once. Shared parameters (master volume) are never touched. Faders must pick the
        new values up again (soft takeover)."""
        now = self.clock()
        keep = getattr(self.instrument, "not_in_presets", ())   # routing, not sound (BG-B)
        taken = set()
        take = getattr(self.instrument, "take_step_glide", None)
        if take is not None:
            targets = {pid: values.get(pid, self.params[pid].default) for pid in self.params.ids()}
            taken = take(targets, glide_s, now)
        smooth = getattr(self.instrument, "smooth_steps", ())
        for pid in self.params.ids():
            if pid in SHARED_PARAMETER_IDS or pid in keep:
                continue
            p = self.params[pid]
            target = p._clean(float(values.get(pid, p.default)))
            self.takeover.release_parameter(pid)
            self._glide.pop(pid, None)
            self._turning.discard(pid)
            if pid in taken:
                continue                                   # the instrument glides it itself
            if glide_s <= 0 or (p.step and pid not in smooth) or target == p.value:
                self._set(pid, target, gliding=True)
            else:
                self._glide[pid] = (p.normalized(), p.normalized(target), now, glide_s, target)

    def _advance_glides(self, now: float) -> None:
        for pid, (start, target, t0, length, exact) in list(self._glide.items()):
            if pid not in self.params:           # left over from another front instrument
                del self._glide[pid]
                self._turning.discard(pid)
                continue
            f = min(1.0, (now - t0) / length)
            p = self.params[pid]
            if f >= 1.0:
                del self._glide[pid]
                self._turning.discard(pid)
                self._set(pid, exact, gliding=True)
            else:
                self._set(pid, p.from_normalized(start + (target - start) * f), gliding=True)

    def _set(self, pid: str, value: float, gliding: bool = False) -> None:
        if not gliding:
            self._glide.pop(pid, None)           # a hand on the control ends a preset glide
            self._turning.discard(pid)
        if not self.params[pid].set(value):
            return
        self._changed[pid] = self.clock()
        if pid == "master.volume":
            self.engine.set_master_db(self.params.value(pid))
        elif pid in ("input.gain", "input.dry"):
            self._apply_input()
        elif pid == "bed.level":
            self._apply_lanes()
        elif pid in EFFECT_IDS:
            self.apply_effects()
        elif pid in FOLLOWED_IDS or pid in MUSIC_IDS:
            self.music_changed(pid.rsplit(".", 1)[1])
        elif pid in CLIMATE_IDS or pid in CONNECT_IDS:
            pass                                  # the climate glides towards it on the next passes (_tick_climate)
        else:
            self.instrument.parameter_changed(pid)

    # Climate page (0.11.2a1) ---------------------------------------------------------

    CLIMATE_ROWS = (1.0, 2 / 3, 1 / 3, 0.0, -1 / 3, -2 / 3, -1.0)    # pad rows 1-7 from the top; row 8 = Settle
    CLIMATE_COLOURS = ((127, 70, 0), (0, 110, 40), (0, 60, 127), (90, 30, 127))    # Energy, Density, Stability, Rate
    WEATHER_COLOURS = ((127, 60, 30), (30, 60, 127), (70, 110, 127), (110, 40, 127))    # Bloom, Stillness, Frost, Storm
    CLIMATE_PUSH_DEAD = 20           # pressure below this does not push
    CLIMATE_SPRING_S = 3.0           # the push eases away with this time constant at Rate 0 (6 s at -1, 1.5 s at +1)

    @property
    def has_climate_pad(self) -> bool:
        """Room for a Climate pad on the Instruments page row, after the last instrument."""
        return len(self.choices[:8]) < 8

    SETTLE_HOLD_S = 1.5              # hold a bottom-row pad this long to Settle everything
    INTENSITY_LEVELS = (0.25, 0.5, 0.75, 1.0)

    def _bottom_pad(self, x: int) -> None:
        """A short tap on the Climate page's bottom row: pads 1-4 start a weather (a second tap lets it go), 5-8 set the
        weather's Intensity to a quarter, half, three quarters or full."""
        if x < 4:
            if "weather.now" in self.params:
                p = self.params["weather.now"]
                p.set(0 if int(p.value) == x + 1 else x + 1)
                self._changed["weather.now"] = self.clock()
        elif "weather.intensity" in self.params:
            self.params["weather.intensity"].set(self.INTENSITY_LEVELS[x - 4])
            self._changed["weather.intensity"] = self.clock()

    def _settle(self) -> None:
        for pid in CLIMATE_IDS:
            if pid in self.params:
                self.params[pid].set(0.0)
        self._climate_push = [0.0] * 4
        self.climate.glide_s = max(self.climate.glide_s, 3.0)
        self.clear_weather()
        self.log("Climate: settling back to neutral.")

    def climate_readout(self) -> str:
        """0.12.0a3: what the climate is doing to the instrument in front right now: its three biggest leans."""
        inst = self.instrument
        reg = getattr(getattr(inst, "host", None), "params", None)
        if inst is None or reg is None:
            return ""
        name = type(inst).__name__.upper()
        leans = sorted(((pid, v) for pid, v in reg.lean.items() if abs(v) >= 0.02 and pid in reg),
                       key=lambda kv: -abs(kv[1]))[:3]
        if not leans:
            return f"Climate: {name} is not being leaned (the dials are near the centre, or it has not followed yet)."
        parts = [f"{reg[pid].name} {v * 100:+.0f}%" for pid, v in leans]
        return f"Climate is leaning {name}: " + ", ".join(parts) + "."

    def clear_weather(self, seconds: float = 6.0) -> None:
        """Settle or a scene recall: any weather lets go over a few seconds."""
        if "weather.now" in self.params:
            self.params["weather.now"].set(0)
        self.weather.cancel(seconds)
        self.auto_weather.reset(self.clock())
        self.replayer.reset(self.clock(), float(self.params["memory.strength"].value) if "memory.strength" in self.params else 0.5)
        for inst in self._memory_players().values():              # 0.12.50a1: Settle or a scene recall ends any echo
            inst.memory_stop(seconds)

    def note_scene_change(self, fade: float) -> None:
        """0.12.1a1: a scene recall is going on (autonomous weather keeps out of it)."""
        self._scene_change_until = self.clock() + max(0.0, float(fade)) + AUTO_SCENE_QUIET_S

    def scene_changing(self) -> bool:
        return bool(self.clock() < self._scene_change_until or self._leaving or self._pending or self._fading_out
                    or self._blend_out or self._role_fade)

    def _climate_pad(self, e: ControlEvent) -> None:
        """A pad on the Climate page. Columns 1, 3, 5, 7 set Energy, Density, Stability, Rate (a press at a
        height sets the dial; pressing harder while it is held pushes it further, and it springs back on
        release); the other columns only show where the climate is. The bottom row settles all four."""
        if e.kind == "pressure" and e.control == "pads":
            e = ControlEvent(e.device, "pressure", "pads", e.value, 0, 0)
        if e.x is None or e.y is None:
            return
        if e.kind == "press":
            if e.y == 7:                                  # the bottom row: four weathers, four Intensities; hold = Settle
                self._bottom_held[(e.device, e.x)] = self.clock()

            elif e.x % 2 == 0 and e.y < len(self.CLIMATE_ROWS):
                i = e.x // 2
                value = self.CLIMATE_ROWS[e.y]
                if CLIMATE_IDS[i] in self.params:
                    self.params[CLIMATE_IDS[i]].set(value)
                    self._changed[CLIMATE_IDS[i]] = self.clock()
                    self._climate_held[(e.device, e.x, e.y)] = (i, value)
        elif e.kind == "release":
            self._climate_held.pop((e.device, e.x, e.y), None)
            if e.y == 7:                                  # a short tap does the pad's own job; a long hold already settled
                at = self._bottom_held.pop((e.device, e.x), None)
                if at is not None and self.clock() - at < self.SETTLE_HOLD_S:
                    self._bottom_pad(e.x)
        elif e.kind == "pressure" and e.control in ("pad", "pads"):
            # polyphonic pressure names its pad; channel pressure (the whole device) goes to the pad held last
            held = self._climate_held.get((e.device, e.x, e.y)) if e.control == "pad" else \
                (list(self._climate_held.values())[-1] if self._climate_held else None)
            if held is not None and held[1] != 0.0:
                i, base = held
                p = max(0.0, (float(e.value) - self.CLIMATE_PUSH_DEAD) / (127.0 - self.CLIMATE_PUSH_DEAD))
                side = 1.0 if base > 0 else -1.0
                self._climate_push[i] = (side - base) * min(1.0, p)

    def _climate_control(self, e: ControlEvent) -> bool:
        """0.11.2a1: the Launch Control's way to the four climate dials. While the Climate page is open, faders 1 to 4
        are Energy, Density, Stability and Rate (the usual soft takeover; fader 5 does nothing there). While playing, Shift
        plus the top knobs of strips 5 to 8 turn them. True if the event was used."""
        if e.control == "fader" and self.nav.page == "climate":
            if e.x is not None and e.x < 4 and CLIMATE_IDS[e.x] in self.params:
                self._adjusting = (CLIMATE_IDS[e.x], self.clock())
                self._absolute((e.device, "climate", e.x), CLIMATE_IDS[e.x], e.value)
                p = self.params[CLIMATE_IDS[e.x]]
                if 0 < abs(p.value) < 0.04:                  # a small detent at the centre: neutral is easy to find
                    p.set(0.0)
                return True
            if e.x == 4 and "weather.intensity" in self.params:      # 0.12.0a1: fader 5 is the weather's Intensity
                self._adjusting = ("weather.intensity", self.clock())
                self._absolute((e.device, "climate", 4), "weather.intensity", e.value)
                return True
            return e.x == 4
        if e.control == "encoder" and e.kind == "turn" and e.y == 0 and e.x is not None and 4 <= e.x < 8 \
                and (self.shift_held or self._shift_held.get(e.device)) and self.nav.page is None \
                and CLIMATE_IDS[e.x - 4] in self.params:
            self._adjusting = (CLIMATE_IDS[e.x - 4], self.clock())
            self._turn(CLIMATE_IDS[e.x - 4], e.value)
            return True
        return False

    def _climate_leds(self, driver) -> dict[int, tuple]:
        leds = {driver.led_index("pad", x, y): OFF for y in range(8) for x in range(8)}
        shown = list(self.climate.following.values())
        feel = [sum(f[i] for f in shown) / len(shown) for i in range(4)] if shown else list(self.climate.dials)
        for i, colour in enumerate(self.CLIMATE_COLOURS):
            own = self.params[CLIMATE_IDS[i]].value if CLIMATE_IDS[i] in self.params else 0.0
            set_row = min(range(7), key=lambda r: abs(self.CLIMATE_ROWS[r] - own))
            feel_row = min(range(7), key=lambda r: abs(self.CLIMATE_ROWS[r] - feel[i]))
            for r in range(7):
                dim = tuple(c // 10 for c in colour)
                setc = tuple(c // 10 for c in colour) if r != 3 else (20, 20, 20)
                leds[driver.led_index("pad", 2 * i, r)] = colour if r == set_row else setc
                lo, hi = sorted((3, feel_row))
                lit = lo <= r <= hi and (feel_row != 3 or r == 3)
                leds[driver.led_index("pad", 2 * i + 1, r)] = \
                    tuple(c // 2 for c in colour) if lit and r != 3 else (24, 24, 24) if r == 3 else dim
        for x in range(8):                                   # the bottom row: four weathers, then Settle
            leds[driver.led_index("pad", x, 7)] = (30, 30, 30)
        asked = int(self.params["weather.now"].value) if "weather.now" in self.params else 0
        for x, colour in enumerate(self.WEATHER_COLOURS):
            on = asked == x + 1
            leds[driver.led_index("pad", x, 7)] = colour if on else tuple(c // 4 for c in colour)
        inten = float(self.params["weather.intensity"].value) if "weather.intensity" in self.params else 0.5
        for k, level in enumerate(self.INTENSITY_LEVELS):    # four steps, white, lit up to the Intensity
            lit = inten >= level - 0.13
            leds[driver.led_index("pad", 4 + k, 7)] = (30 + 25 * k,) * 3 if lit else (6, 6, 6)
        return leds

    def _tick_climate(self, now: float) -> None:
        """0.11.0a1: glide the climate and lean every playing instrument's settings (a few times a second).
        An instrument hears about a lean only when it has moved a little, through parameter_changed."""
        players = self.players()
        targets = [self.params[pid].value if pid in self.params else 0.0 for pid in CLIMATE_IDS]
        if any(self._climate_push):                    # a pad held down pushes a dial; it eases back on release
            dt = max(0.0, now - self._climate_push_at)
            if not self._climate_held:
                tau = self.CLIMATE_SPRING_S * 2.0 ** (-self.climate.dials[3])
                self._climate_push = [v * math.exp(-dt / tau) if abs(v) > 0.002 else 0.0 for v in self._climate_push]
            targets = [max(-1.0, min(1.0, v + k)) for v, k in zip(targets, self._climate_push)]
        self._climate_push_at = now
        for key, at in list(self._bottom_held.items()):     # a bottom-row pad held long enough Settles (once)
            if at is not None and now - at >= self.SETTLE_HOLD_S:
                self._bottom_held[key] = None
                self._settle()
        load = float(getattr(self.engine, "dsp_avg", 0.0) or 0.0)
        if "weather.now" in self.params:                # 0.12.0a1: the weather adds a slow offset to the four dials
            req = int(self.params["weather.now"].value)
            if "weather.auto" in self.params:           # 0.12.1a1 (D2): it may ask for a weather now and then, never during a change
                ask = self.auto_weather.step(now, bool(int(self.params["weather.auto"].value)), req, self.weather.active,
                                             self.scene_changing(), load)
                if ask:
                    self.params["weather.now"].set(ask)
                    req = ask
                    self.log(f"Weather: it begins by itself ({LABELS[ask]}).")
            inten = float(self.params["weather.intensity"].value) if "weather.intensity" in self.params else 0.5
            if self.auto_weather.mine:
                inten *= AUTO_SCALE
            offset = self.weather.step(now, req, inten, load)
            if self.weather.finished:                   # it ran its course: the selector goes back to Clear
                self.weather.finished = False
                self.weather.asked = 0
                self.params["weather.now"].set(0)
                self.log("Weather: it has passed.")
            if self.weather.active:
                targets = [max(-1.0, min(1.0, v + o)) for v, o in zip(targets, offset)]
        wx = self.weather.strength() if self.weather.active else 0.0
        reach = float(self.params["climate.reach"].value) if "climate.reach" in self.params else 1.0   # 0.12.0a3
        cap, boost = (LEAN_CAP + WEATHER_CAP_EXTRA * wx) * reach, (1.0 + WEATHER_BOOST * wx) * reach
        leans = self.climate.step(now, targets, [type(i).id for i in players], load,
                                  self.relationships.local_climate(now), cap=cap, boost=boost)
        if leans is None:
            return
        for inst in players:
            reg = getattr(inst.host, "params", None)
            if reg is None:
                continue
            told = reg.set_lean(leans.get(type(inst).id, {}), WHEN_ON, UP_ONLY)
            if not getattr(inst, "climate_silent", False):      # PRISM reads its settings every pass
                for pid in told:
                    inst.parameter_changed(pid)

    MEMORY_IDS = ("mycelium", "orbital", "resonance")      # instruments that can bring a memory back (E2, E3)

    def _memory_players(self) -> dict:
        return {iid: inst for iid in self.MEMORY_IDS
                if (inst := self.player(iid)) is not None and hasattr(inst, "memory_notes")}

    def _tick_scrapbook(self, now: float) -> None:
        """0.12.40a1 (E1): now and then write down a summary of the moment. 0.12.50a1 (E2) and 0.12.60a1 (E3): and
        rarely bring a changed one back on MYCELIUM, ORBITAL or RESONANCE. Reads settings; sounds only through the
        instrument's own path."""
        if "memory.on" not in self.params:
            return
        mine = self._memory_players()

        def snap() -> dict:
            g = lambda pid, d: float(self.params[pid].value) if pid in self.params else d
            return {"dials": [g(f"climate.{k}", 0.0) for k in ("energy", "density", "stability", "rate")],
                    "tempo": g("music.tempo", 90.0), "key": int(g("music.key", 9)), "scale": int(g("music.scale", 0)),
                    "players": [type(i).id for i in self.players()],
                    "notes": {iid: inst.memory_notes() for iid, inst in mine.items()}}
        load = float(getattr(self.engine, "dsp_avg", 0.0) or 0.0)
        on = bool(int(self.params["memory.on"].value))
        fast = "memory.fast" in self.params and bool(int(self.params["memory.fast"].value))   # TEST ONLY
        self.scrapbook.step(now, on, snap, self.scene_changing(), load, fast)
        strength = float(self.params["memory.strength"].value)
        if not on:
            for inst in mine.values():                           # switched Off: let any echo fade out
                if inst.memory_active:
                    inst.memory_stop(12.0)
        calm = calm_score([float(self.params[f"climate.{k}"].value) if f"climate.{k}" in self.params else 0.0
                           for k in ("energy", "density", "stability", "rate")]) if on else 1.0
        why = ""                                                  # 0.12.52a1: why a replay that is due is waiting
        ready = []
        if any(inst.memory_active for inst in mine.values()):
            why = "a replay is still sounding"
        elif self.scene_changing():
            why = "a scene or instrument change is going on"
        elif load >= REPLAY_MAX_DSP:
            why = f"the computer is busy (DSP {load:.0f}%, limit {REPLAY_MAX_DSP:.0f}%)"
        elif self.weather.active:
            why = "a weather is running"
        elif calm < REPLAY_MIN_CALM:
            why = f"the climate is lively (calm {calm:.2f}, needs {REPLAY_MIN_CALM})"
        else:
            reasons = []
            for iid in self.MEMORY_IDS:
                name = iid.upper()
                inst = mine.get(iid)
                if inst is None:
                    reasons.append(f"{name} is not playing")
                elif self.mix_of(iid).get("mute"):
                    reasons.append(f"{name} is muted in the mixer")
                elif inst.memory_playable():
                    reasons.append(inst.memory_playable())
                else:
                    ready.append(iid)
            if not ready:
                why = "; ".join(reasons)
        from ..instruments.mycelium_sound import SCALES as SCALE_STEPS
        steps = SCALE_STEPS[int(self.params["music.scale"].value)] if "music.scale" in self.params else None
        was_due = on and self.replayer.is_due(now)
        plan = self.replayer.step(now, on, strength, ready, self.scrapbook.moments, steps, fast)
        target = mine.get(plan.instrument) if plan is not None else None
        if plan is not None and target is not None:
            target.memory_echo(plan.notes, plan.slow, strength)
            self.replayer.playing_until = now + 60.0
            self.log(f"Memory: {plan.text}")
            self._memory_wait = ""
        else:
            reason = (why or self.replayer.block) if was_due else (self._memory_wait if on and self.replayer.due and now < self.replayer.due and self._memory_wait else "")
            self._memory_wait = reason
            if reason and (reason != self._memory_wait_logged or now - self._memory_wait_at >= 120.0):
                self._memory_wait_logged, self._memory_wait_at = reason, now      # said once, again at most every 2 minutes
                self.log(f"Memory: a replay is due but waiting: {reason}.")

    def memory_status(self) -> str:
        if "memory.on" not in self.params:
            return ""
        echoing = any(inst.memory_active for inst in self._memory_players().values())
        text = self.replayer.last_text
        replay = ("Now " + text) if echoing and text else (("Last replay: " + text) if text else "")
        if self._memory_wait and not echoing:
            replay = (replay + " " if replay else "") + f"A replay is due but waiting: {self._memory_wait}."
        return self.scrapbook.status_text(bool(int(self.params["memory.on"].value)),
                                          float(self.params["memory.strength"].value), replay)

    def music_changed(self, kind: str | None = None) -> None:
        """0.10.6a4: the global Tempo, Key or Scale changed (kind "tempo", "key", "scale"; None: all):
        every playing instrument that has it hears about it under its own name."""
        for inst in self.players():
            for k in ((kind,) if kind else ("tempo", "key", "scale")):
                pid = f"{type(inst).id}.{k}"
                if pid in inst.host.params and pid in FOLLOWED_IDS:
                    inst.parameter_changed(pid)

    # Engine and controllers -----------------------------------------------------

    def apply_effects(self) -> None:
        """Send the active instrument's effect settings to the engine (2E); an instrument
        without effects sets both sends to zero. A switch keeps the old instrument's
        effects until its fade has ended, so its tail is not cut."""
        if not hasattr(self.engine, "set_effects"):
            return
        values = {name: self.params.value(pid) for pid, name in EFFECT_IDS.items()
                  if pid in self.params}
        values = {"reverb": 0.0, "delay": 0.0, **values}
        if self._role_fade:                       # 0.6.0a4: glide when roles change
            self.engine.set_effects(values, glide=self._role_fade)
        else:
            self.engine.set_effects(values)

    def engine_replaced(self, engine) -> None:
        """The audio server restarted (or stopped): the instrument's synths are gone."""
        self.engine = engine
        self.apply_effects()
        self.instrument.engine_replaced()
        if self._leaving:
            self._leaving[0].engine_replaced()
        for inst in ([self.bed] if self.bed else []) + list(self.extras) + [i for i, _ in self._fading_out] + \
                [i for i, _ in self._blend_out]:      # (0.10.1a16: the extras too: their synths are gone as well)
            inst.engine_replaced()
        self._apply_lanes()

    def _on_disconnect(self, device: str) -> None:
        self.instrument.device_disconnected(device)
        self.takeover.reset(device)
        self._fader_hint = {k for k in self._fader_hint if device not in k}
        self._led_sent.pop(device, None)

    # Regular work -------------------------------------------------------------

    PANIC_HOLD_S = 2.0         # 0.10.1a16: hold All off this long to reopen the audio

    CLEAR_HOLD_S = 0.5                  # 0.10.1a24: a held Clear acts by itself (see _clear_held)

    def tick(self) -> None:
        now = self.clock()
        if (self._clear_held and not self._clear_used and now - self._clear_since >= self.CLEAR_HOLD_S
                and getattr(self.instrument, "clear_on_release", False)):
            # Roy, 2026-12-17: Clear did nothing on PRISM after a22 moved it to the release. Whatever
            # stops the release arriving, a Clear held this long (no scene button pressed) acts anyway.
            self._clear_used = True
            self.instrument.handle_button("clear", True)
            self.instrument.handle_button("clear", False)
        if self._panic_since is not None and now - self._panic_since >= self.PANIC_HOLD_S:
            self._panic_since = None
            self.log("All off held: reopening the sound.")
            if self.panic_audio:
                self.panic_audio()
        if self._leaving:
            old, ends = self._leaving
            if now >= ends:
                self._finish_switch()
            else:
                old.update(now)                  # it may still be fading itself out
        if self._glide and not self.switching:
            self._advance_glides(now)
        if not self.switching:
            self.instrument.update(now)
        if self.bed is not None or self._fading_out or self._blend_out:
            self._tick_bed(now)
        self._tick_climate(now)
        self._tick_scrapbook(now)
        self.relationships.step(now)
        self.update_nav()
        self._update_preview()
        if now - self._last_led_flush >= self.led_interval:
            self._last_led_flush = now
            self.flush_leds()
        if self._changed and now - self._last_report >= 0.25:
            self._last_report = now
            # An id can outlive a change of front instrument (a scene recall swaps the
            # roles): report only what the current instrument still has.
            names = [self.params[pid].display() for pid in list(self._changed)
                     if pid in self.params]
            self._changed.clear()
            if names:
                self.log("  " + ", ".join(names))

    def close(self) -> None:
        """Shutdown: the instrument fades out what it sounds and frees its resources."""
        try:
            if self._leaving:
                self._leaving[0].release_resources()
                self._leaving = None
            if self.bed is not None:
                self._fade_out(self.bed)
                self.bed = None
            while self.extras:
                self._fade_out(self.extras.pop())
            while self._fading_out:
                self._fading_out.pop()[0].release_resources()
            while self._blend_out:
                old = self._blend_out.pop()[0]
                old.deactivate()
                old.release_resources()
        finally:
            if not self.switching:
                try:
                    self.instrument.deactivate()
                finally:
                    self.instrument.release_resources()
            self._pending = None

    # LEDs ---------------------------------------------------------------------

    def desired_leds(self, device: str) -> dict[int, tuple]:
        driver = self.midi.driver(device)
        if driver is None:
            return {}
        leds: dict[int, tuple] = {}
        if self.selector_open and device in self.selector_devices:
            leds.update(self._selector_leds(driver))
        elif self.switching and device in self.pad_devices:   # dark while changing over
            leds.update({driver.led_index("pad", x, y): OFF for y in range(8) for x in range(8)})
        elif device in self.pad_devices and self.nav.page == "climate":
            leds.update(self._climate_leds(driver))
        elif device in self.pad_devices and self.nav.page == "samples":
            leds.update(self._slot_leds(driver))
        elif device in self.pad_devices and self.nav.page == "presets":
            leds.update(self._preset_leds(driver))
        elif device in self.pad_devices:
            leds.update(self.instrument.led_state(device, driver))
        mixer_knobs = self._mixer_knobs(device)
        for (dev, row, strip), a in (self.mixer_encoders if mixer_knobs else self.encoder_map).items():
            if dev == device:
                index = driver.led_index("encoder", strip, row)
                if index is not None:
                    colour = tuple(a.get("colour", OFF))
                    leds[index] = colour if mixer_knobs else tuple(
                        self.instrument.control_colour(a["parameter"], colour))
        if mixer_knobs:                                    # the instrument's own knobs go dark
            for (dev, row, strip) in self.encoder_map:
                if dev == device and (dev, row, strip) not in self.mixer_encoders:
                    index = driver.led_index("encoder", strip, row)
                    if index is not None:
                        leds[index] = OFF
        for (dev, control, strip), a in self.button_map.items():
            if dev == device:
                index = driver.led_index(control, strip, None)
                if index is not None:
                    colour = tuple(a.get("colour", OFF))
                    if a["action"] in SCENE_ACTIONS:      # GIG-B: dim empty, bright saved, white now
                        state = self.scene_led(SCENE_ACTIONS.index(a["action"]))
                        colour = (127, 127, 127) if state == 2 else tuple(
                            c // (1 if state == 1 else 12) for c in colour)
                        leds[index] = colour
                        continue
                    if (a["action"] == "mute" and not self.engine.muted) or \
                            (a["action"] == "selector" and not self.selector_open) or \
                            (a["action"] == "record" and not (self.recording() or self.slot_arm is not None)) or \
                            (a["action"] == "master_record" and not self.master_recording()) or \
                            not self._nav_button_lit(a["action"]):
                        colour = tuple(c // 6 for c in colour)    # dim until active
                    elif a["action"] not in SHARED_ACTIONS:
                        colour = (OFF if self.switching
                                  else tuple(self.instrument.button_colour(a["action"], colour)))
                    leds[index] = colour
        return leds

    def _nav_button_lit(self, action: str) -> bool:
        """Navigation buttons are bright when they do something now, dim otherwise."""
        page = self.nav.page
        if action in PAGE_ACTIONS:
            return page == PAGE_ACTIONS[action]
        view = self.nav.view
        playing_nav = page is None and (view == "controls" or self.instrument.field_nav)
        if action == "page_controls":
            return page is None and view == "controls"
        if action in ("nav_left", "nav_right"):
            return page in ("instruments", "samples") or playing_nav
        if action == "nav_up" or action == "nav_down":
            return page == "samples" or playing_nav
        if action == "back":
            return page is not None or (page is None and view == "controls") or \
                self.nav.cell is not None
        if action == "ok":
            return page in (None, "instruments", "samples")
        return True

    def _selector_leds(self, driver) -> dict[int, tuple]:
        """The selector: every instrument on one pad row in its own colour, the current
        (or the one being switched to) brightest, instruments not built yet dimmest."""
        current = self._pending or type(self.instrument)
        leds = {driver.led_index("pad", x, y): OFF for y in range(8) for x in range(8)}
        for x, cls in enumerate(self.choices[:8]):
            r, g, b = (c // 2 for c in cls.palette[0])       # 0-255 to 0-127
            div = 1 if cls is current else (2 if cls in self.background_classes()
                                            else (3 if cls.available else 6))
            leds[driver.led_index("pad", x, self.selector_row)] = (r // div, g // div, b // div)
        if self.has_climate_pad:                            # 0.11.2a1: the Climate pad after the last instrument
            n = len(self.choices[:8])
            leds[driver.led_index("pad", n, self.selector_row)] = (0, 55, 50)
        rows = self._mix_rows()
        for x, cls in enumerate(self.choices[:8]):         # 0.10.0: the mixer above the instrument row
            inst = self.player(cls.id)
            if inst is None or not rows:
                continue
            m = self.mix_of(cls.id)
            db = self.mix_db(inst)
            leds[driver.led_index("pad", x, rows["mute"])] = (127, 0, 0) if m["mute"] else (28, 0, 0)
            for k, y in enumerate(rows["bars"]):
                lit = db > self.MIX_SHOWN[k] and not m["mute"]
                leds[driver.led_index("pad", x, y)] = (0, 90 if k < 3 else 127, 10) if lit else (0, 6, 0)
            leds[driver.led_index("pad", x, rows["solo"])] = (127, 110, 0) if m["solo"] else (16, 16, 6)
            r, g, b = (c // 2 for c in cls.palette[0])
            leds[driver.led_index("pad", x, rows["front"])] = (127, 127, 127) if inst is self.instrument \
                else (r // 3, g // 3, b // 3)
            if self.hear_ticked(cls.id):                   # 0.10.1a11: PRISM hears it: a violet pad
                leds[driver.led_index("pad", x, rows["front"])] = (90, 0, 127) if inst is not self.instrument \
                    else (127, 70, 127)
        if not self.switching and self.has_climate_pad and self.nav.cursor == len(self.choices[:8]):
            phase = (self.clock() % CURSOR_PULSE_S) / CURSOR_PULSE_S
            t = 0.5 + 0.5 * math.cos(2 * math.pi * phase)
            leds[driver.led_index("pad", self.nav.cursor, self.selector_row)] = \
                tuple(int(c + (110 - c) * t) for c in (0, 55, 50))
        if not self.switching and 0 <= self.nav.cursor < min(8, len(self.choices)):
            # pulses between white and the instrument's own colour, so it stays recognisable
            phase = (self.clock() % CURSOR_PULSE_S) / CURSOR_PULSE_S
            t = 0.5 + 0.5 * math.cos(2 * math.pi * phase)
            own = [c // 2 for c in self.choices[self.nav.cursor].palette[0]]
            leds[driver.led_index("pad", self.nav.cursor, self.selector_row)] = \
                tuple(int(c + (110 - c) * t) for c in own)
        return leds

    def flush_leds(self) -> None:
        for device in {conn.driver.name for conn in self.midi.connections.values()}:
            driver = self.midi.driver(device)
            desired = self.desired_leds(device)
            sent = self._led_sent.get(device)
            if sent:                              # LEDs nobody wants any more go dark
                for index in sent:                # (after a switch or the selector)
                    desired.setdefault(index, OFF)
            if sent is None:
                changes = desired
            else:
                changes = {i: c for i, c in desired.items() if sent.get(i) != c}
            if changes and self.midi.send(device, driver.led_messages(changes)):
                self._led_sent.setdefault(device, {}).update(changes)
