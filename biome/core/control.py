"""The control thread (ARCHITECTURE.md AD-3), shared by the window and `play`.

One thread owns the audio engine, the MIDI controllers and the play session with its
active instrument (Stage 1: the test voice; AD-21). Anything
else (the window, later other front ends) talks to it only through:

- `command(name, *args)`: put a request on a queue; the control thread applies it.
- `snapshot()`: the latest immutable `Snapshot`, published at most `snapshot_hz` times
  a second.

So the GUI never sends OSC, never touches MIDI, and never waits for the audio server.
If the GUI stalls, sound and controllers carry on.

The control thread is also the thread that first uses MIDI, which on macOS is where
CoreMIDI delivers its port notifications (see biome/hal/midi.py).
"""

import queue
import threading
import time
from dataclasses import dataclass, field

import os
from pathlib import Path

from ..config import CONFIG_DIR, diagnostics_path, find_scsynth, user_settings_path
from ..engine.engine import AudioEngine
from ..engine.server import ScsynthServer, ServerError
from ..hal.midi import MidiManager
from ..instruments import INSTRUMENTS, instrument_class
from .parameters import build_parameters
from .presets import PresetError, PresetStore, user_preset_dir
from .sample_grid import SampleGrid, grid_path
from .trim import Trimmer
from .recorder import StemTake, FileEditor, Importer, Recorder
from .scenes import SLOTS as SCENE_SLOTS, SceneError, ScenePlayer, SceneStore, capture
from .sample_bank import Audition, SampleBank
from .samples import SampleLibrary, SamplesView
from .session import PLAYERS_MAX_DSP, PlaySession, load_mapping

MASTER_BUFFER = 96             # the master recording's buffer (80-95 fossils, 97-98 memory, 99 line in)
MASTER_MAX_MINUTES = 120.0     # 24-bit 48 kHz stereo: about 2 GB, far below WAV's 4 GB limit


@dataclass(frozen=True)
class SceneView:
    """One scene slot for the screens (GIG-B)."""
    name: str = ""                       # empty: nothing saved here
    front: str = ""                      # instrument names
    bed: str = ""
    alive: bool = False                  # GIG-C: the System-page "keep what's alive" switch is on
    has_state: bool = False              # it holds something alive to bring back


SCENE_CONFIRM_S = 4.0                    # a second save within this replaces a saved scene


@dataclass(frozen=True)
class ParamView:
    id: str
    name: str
    value: float
    position: float     # 0-1
    text: str           # value with unit, e.g. "1200 Hz"
    labels: tuple = ()  # the names of a stepped control's choices ("Off", "On"); empty for a bar


INPUT_MODES = ("inputs 1 and 2 as left and right", "input 1 on both sides", "input 2 on both sides",
               "inputs 1 and 2 mixed on both sides", "automatic: one input alone plays on both sides")


@dataclass(frozen=True)
class InstrumentView:
    id: str
    name: str
    concept: str
    colour: tuple       # main palette colour, RGB 0-255
    available: bool     # False: placeholder, not built yet


@dataclass(frozen=True)
class MixView:
    """0.10.0: one instrument's strip on the Instruments page (only instruments playing)."""
    id: str
    role: str           # "front", "background" or "extra"
    db: float           # mixer level, -48 (off) to +6
    mute: bool
    solo: bool


@dataclass(frozen=True)
class PresetView:
    name: str
    kind: str           # "factory" or "user"
    problem: str = ""   # why it cannot be loaded, else ""


@dataclass(frozen=True)
class Snapshot:
    audio: str = "starting"            # starting, running, failed, stopped
    audio_detail: str = ""
    audio_buffer: int = 256          # 0.10.1a18: the hardware buffer in frames (bigger = fewer drop-outs, more delay)
    audio_warning: str = ""          # e.g. the devices run at different or wrong sample rates
    audio_lost: str = ""             # 0.10.1a2: a sound device BIOME uses is missing or changed rate
    sample_rate: float | None = None
    muted: bool = False
    params: tuple = ()                 # ParamView, in registry order
    input_levels: tuple = (0.0, 0.0)
    output_levels: tuple = (0.0, 0.0)
    instrument: str = ""               # name of the active instrument
    instrument_id: str = ""
    instruments: tuple = ()            # InstrumentView, home-screen order
    selector_open: bool = False        # the Instruments page is showing
    page: str | None = None            # (NAV-A) the open page: None (playing), "instruments",
                                       # "samples", "presets" or "system"
    page_serial: int = 0               # changes whenever the page is opened or closed
                                       # (and, NAV-B, whenever the controllers move a focus)
    nav_view: str = "picture"          # NAV-B: the main screen shows "picture" or "controls"
    nav_tab: str = ""                  # the Controls tab the controllers are on
    nav_control: str = ""              # the bar highlighted on it
    nav_grab: bool = False             # ◄ ► change that bar's value
    nav_sample: str = ""               # the sound in the selected slot on the Samples page
    nav_slot: int = 0                  # SP-A: the selected slot, 0-63 row by row
    sample_grid: tuple = ()            # SP-A: SlotView for each of the 64 slots
    trim: tuple = ()                   # SP-C: Trimmer.view() while a sound is trimmed
    nav_cursor: str = ""               # the instrument under the pad cursor (Instruments page)
    sample_slots: tuple = ()           # (slot, label, chosen path) the instrument plays (SG-D)
    sample_in_use: tuple = ()          # the slots whose sound plays right now (0.6.0a5)
    sample_focus: str = ""             # the slot "Use for" chooses for now (SG-D2)
    control_groups: tuple = ()         # Controls page tabs: (label, RGB or None, ids)
    switching: bool = False            # fading from one instrument to another
    presets: tuple = ()                # PresetView for the active instrument
    preset: str = ""                   # name of the preset last recalled or saved, or ""
    preset_kind: str = ""              # its kind
    preset_modified: bool = False      # parameters changed since then
    visual: dict = field(default_factory=dict)   # the instrument's visual_state(); read only
    mix_visual: dict = field(default_factory=dict)   # 0.10.50a1: id -> visual_state() of EVERY playing instrument, 5 times a second (the visualiser)
    controllers: tuple = ()            # names of connected controllers
    expected: tuple = ()               # names of the controllers BIOME looks for
    midi_error: str = ""
    voices: int = 0
    voices_word: str = "voice"   # what the instrument counts ("organism" for MYCELIUM)
    adjusting: tuple = ()        # the control last moved by hand: (name, value, species, waiting)
    screen_note: bool = False
    bed: str = ""                      # BG-A: the instrument playing in the background
    bed_id: str = ""
    mix: tuple = ()                    # 0.10.0: MixView for every instrument playing
    messages: tuple = field(default=())   # recent status lines, newest last
    # Resource monitoring (0F)
    connect_status: str = ""           # 0.11.3a2: is Struck working, and if not, why not
    dsp_avg: float = 0.0               # scsynth average CPU load, %
    dsp_peak: float = 0.0              # scsynth peak CPU load, %
    dsp_limit: float = 60.0            # 0.10.0: another instrument is refused above this (%)
    late_messages: int = 0             # bundles scsynth received too late
    loop_ms: float = 0.0               # slowest control-loop pass in the last second
    internal_errors: int = 0
    diag_lines: tuple = ()            # 0.10.1a4: grouped errors and DSP peaks, for the System page
    diag_path: str = ""
    diag_problem: str = ""            # why the report could not be written, if it could not
    last_error: str = ""              # 0.10.1a3: the text of the latest one, shown on the System page
    synths: int = 0                    # synths running in the audio server
    memory_mb: float = 0.0             # BIOME's peak memory use
    samples: SamplesView = field(default_factory=SamplesView)   # the sample library (SL-A)
    audition: tuple = ("idle", "", "")   # (state, relative path, how) of the sound playing (SL-B)
    audition_db: float = -12.0           # audition level before the master (SL-C)
    recording: tuple = (False, 0.0, "")  # (recording, seconds, file name) (SL-D)
    master_rec: tuple = (False, 0.0, "")  # the same for the master recording (GIG-A)
    scenes: tuple = ()                   # (GIG-B) eight SceneView, saved or empty
    scene_now: int = -1                  # the scene last recalled (0-7), or -1
    scene_busy: bool = False             # a scene is still changing the rig
    scene_keep_alive: bool = False       # recalls bring back what was alive (System page)
    record_stems: bool = False           # 0.12.20a1: recordings also save one stem per instrument (System page)
    input_mode: int = 4                  # 0.10.0: 0 stereo (1+2), 1 input 1 both sides, 2 input 2, 3 mixed, 4 automatic
    importing: bool = False              # files are being copied into the library (SL-D)
    outputs: tuple = ()                  # (AO-A) the computer's output devices, by name
    output_choice: str | None = None     # the chosen output, or None: follow the Mac's setting
    output_now: str = ""                 # the output the audio server is using
    inputs: tuple = ()                   # (SD-A) the computer's input devices, by name
    input_choice: str | None = None      # the chosen input, or None: follow the Mac's setting
    input_now: str = ""                  # the input the audio server is using


def _value_text(p) -> str:
    return p.value_text()


class ControlThread:
    RESTART_DELAY_S = 2.0
    MAX_RESTARTS = 3            # within RESTART_WINDOW_S; then BIOME stops trying
    RESTART_WINDOW_S = 120.0
    START_RETRY_WAIT_S = 2.5    # 0.10.1a15: between tries of the chosen devices
    START_TRIES = 3             # in all, before they are given up for the Mac's setting
    FALLBACK_RETRY_S = 30.0     # after a fallback: try the chosen devices again once, after this long
    FALLBACK_TRIES = 1          # 0.10.1a21 (was 3): each failed try cuts the working sound

    def __init__(self, config: dict, device: str | None = None, engine=None, midi=None,
                 snapshot_hz: float = 30.0, log=None, engine_factory=None):
        self.config = config
        self.device = device
        self.output_choice = config.get("audio", {}).get("output_device") or None   # AO-A
        self._outputs: tuple = ()
        self._output_now = ""
        self.input_choice = config.get("audio", {}).get("input_device") or None     # SD-A
        self._start_tries = 0
        self._auto_reopens: list[float] = []
        self._auto_pause_until = 0.0
        self._scene_held = None            # 0.10.1a15: a recall waiting for the running fade to end
        self._fallback_retry_at = 0.0
        self._fallback_tries = 0
        self._pub_midi = None
        self._diag_stamp = 0.0
        self._diag_phase = "idle"
        self._device_fallback = False    # the chosen devices failed: the last good pair for now
        self._last_good = None           # (input, output) the audio server last started on
        self._last_device = None
        self._inputs: tuple = ()
        self._input_now = ""
        self._devices_at = -1e9
        self._started_defaults = (None, None)
        self._given_engine_used = engine is not None    # a test's engine: never moved
        self._given_engine = engine     # tests may pass a fake engine
        self._engine_factory = engine_factory or self._real_engine
        self._midi = midi
        settings = config.get("instruments", {})
        self._choices = list(INSTRUMENTS.values())
        self._switch_fade_s = float(settings.get("switch_fade_s", 1.0))
        self._start_cls = instrument_class(settings.get("default"))
        self._start_mapping = load_mapping(self._start_cls.id)
        self._start_params = build_parameters(self._start_cls, config["audio"]["initial_master_db"])
        presets = config.get("presets", {})
        self._glide_s = float(presets.get("glide_s", 0.3))
        user_dir = presets.get("user_dir") or user_preset_dir(
            user_settings_path(config.get("platform", "macos")))
        self.presets = PresetStore(user_dir)
        self.scenes = SceneStore(user_settings_path(config.get("platform", "macos")).parent
                                 / "scenes.json")                      # GIG-B
        self.scene_player: ScenePlayer | None = None
        self._scene_now = -1
        self._scene_confirm = (-1, 0.0)          # (slot, when) waiting for a second save
        self._current: dict[str, tuple] = {}     # instrument id -> (PresetInfo, values)
        self._preset_views: tuple = ()
        self._presets_for = None
        self._instrument_views = tuple(
            InstrumentView(c.id, c.name, c.concept, tuple(c.palette[0]), c.available)
            for c in self._choices)
        self.session: PlaySession | None = None
        self.engine = None
        self._commands: queue.Queue = queue.Queue()
        self._snapshot = Snapshot(params=self._param_views(), instruments=self._instrument_views,
                                  instrument=self._start_cls.name, instrument_id=self._start_cls.id)
        self._snapshot_lock = threading.Lock()
        self._snapshot_interval = 1.0 / snapshot_hz
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._messages: list[str] = []
        self._log_extra = log
        self._audio = "starting"
        self._audio_detail = ""
        self._audio_warning = ""
        self._audio_lost = ""            # 0.10.1a2: devices missing from the Mac (unplugged, asleep)
        self._rates_seen: dict = {}      # device -> the rate it ran at when BIOME last looked
        self._auto_reopen_at = -1e9
        self._screen_note = False
        self._restart_at: float | None = None
        self._restarts: list[float] = []
        self._errors = 0
        self._last_error = ""
        self._last_where = ""
        from .diagnostics import Diagnostics
        from .. import __version__ as _version
        self.diag = Diagnostics(diagnostics_path(config.get("platform", "macos")), _version)
        self._loop_ms = 0.0
        self.samples = sample_library(config)
        self._samples_line = ""
        self.bank = SampleBank(self.samples.memory, on_change=self.samples.changed)
        self.audition = Audition(self.bank, log=self.log)
        self.trimmer = Trimmer(self.bank, self.samples.user_folder, log=self.log,
                               on_saved=self._trimmed)          # SP-C
        self.audition.set_level(config.get("samples", {}).get("audition_db", self.audition.level_db))
        self._audition_index = -1
        # 0.7.0a5 (Roy): one switch for all scenes (System page), kept between runs.
        self.scene_keep_alive = bool(config.get("scenes", {}).get("keep_alive", False))
        self.input_mode = int(config.get("audio", {}).get("input_mode", 4))   # 0.10.0: how the inputs become stereo
        # Recording and importing (SL-D): new sounds appear once the library looks again.
        self._record_slot: int | None = None     # SP-B: the slot a recording goes into
        self._import_slot: int | None = None     # SP-B: where the next import starts
        self.recorder = Recorder(self.samples.user_folder, log=self.log,
                                 on_saved=self._recorded,
                                 monitoring=lambda: self.params.value("input.dry") > -59.0
                                 or self._record_slot is not None)   # grid: preview on
        self.bank.listeners.append(self.recorder.on_event)
        # GIG-A: the master recording takes what leaves BIOME for the speakers. Its own
        # folder (not the sample library), its own buffer (96).
        self.master_recorder = Recorder(
            self._recordings_folder(config), log=self.log, source="master", buffer=MASTER_BUFFER,
            subfolder="", prefix="BIOME", what="BIOME's output", max_minutes=MASTER_MAX_MINUTES)
        self.bank.listeners.append(self.master_recorder.on_event)
        # 0.12.20a1: one stem per instrument beside the master, if the System-page switch is on
        self.record_stems = bool(config.get("recordings", {}).get("stems", False))
        self.stem_take = StemTake(self.master_recorder, log=self.log)
        self.bank.listeners.append(self.stem_take.on_event)
        self.importer = Importer(self.samples.user_folder, log=self.log,
                                 on_saved=self._imported)
        self.files = FileEditor(log=self.log, on_done=self.samples.rescan)   # rename, delete
        # SP-A: the 64 sample slots, kept beside the user settings.
        self.grid = SampleGrid(grid_path(user_settings_path(config.get("platform", "macos"))),
                               log=self.log)

    def _edit_sample(self, command: str, rel: str, new_name: str = "") -> None:
        """Rename a sound or move it to the Trash: only the user's own sounds (Roy's
        choice, 2026-12-03), never the demo sounds or a recording still being written."""
        sample = next((s for s in (self.samples.result.samples if self.samples.result else ())
                       if s.rel == rel), None)
        if sample is None:
            self.log(f"Cannot change {rel}: it is no longer in the library.")
            return
        user = {str(Path(p).resolve()) for p, kind in self.samples.folders if kind == "user"}
        if str(Path(sample.folder).resolve()) not in user:
            self.log(f"{sample.name} is a demo sound; demo sounds cannot be changed.")
            return
        path = Path(sample.path)
        busy = self.recorder.path if (self.recorder.recording or self.recorder.closing) else None
        if busy is not None and Path(busy) == path:
            self.log(f"Cannot change {sample.name} while it is being recorded.")
            return
        if self.audition.view()[1] == rel:
            self.audition.stop()                    # fades; the file can still move
        if command == "sample_rename":
            if self.files.rename(path, str(new_name)):
                new_rel = Path(rel).with_name(" ".join(str(new_name).split()) + path.suffix).as_posix()
                self.grid.rename(rel, new_rel)          # its slots follow it (SP-A)
        else:
            if self.files.delete(path):
                for i in range(64):
                    if self.grid.rel(i) == rel:
                        self.grid.clear(i)

    # The active instrument's class, parameters and mapping. Before the control thread
    # has started they are the starting instrument's; afterwards they change only on the
    # control thread (read them elsewhere only for display, e.g. `play`'s control list).

    @property
    def instrument_cls(self):
        return type(self.session.instrument) if self.session else self._start_cls

    @property
    def params(self):
        return self.session.params if self.session else self._start_params

    @property
    def mapping(self) -> dict:
        return self.session.mapping if self.session else self._start_mapping

    # Public API (any thread) --------------------------------------------------

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, name="biome-control", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 8.0) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout)
        try:
            self.diag.write(time.monotonic(), force=bool(self.diag.groups or self.diag.peaks))
        except Exception:
            pass

    @property
    def alive(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    def command(self, name: str, *args) -> None:
        self._commands.put((name, args))

    def snapshot(self) -> Snapshot:
        with self._snapshot_lock:
            return self._snapshot

    # Control thread -----------------------------------------------------------

    @staticmethod
    def _recordings_folder(config) -> Path:
        """Where master recordings go (GIG-A): config recordings.folder, default
        ~/Music/BIOME/recordings. Not the sample library, so a take is never mistaken for
        a sound."""
        return Path(config.get("recordings", {}).get("folder") or "~/Music/BIOME/recordings")

    def log(self, text: str) -> None:
        diag = getattr(self, "diag", None)
        if diag is not None:
            diag.note(text)                        # 0.10.1a4: the lead-up to any problem
        self._messages = (self._messages + [text])[-6:]
        if self._log_extra:
            self._log_extra(text)

    def _real_engine(self):
        """Start the real audio server. Raises ServerError or RuntimeError with advice."""
        scsynth = find_scsynth(self.config)
        if scsynth is None:
            raise RuntimeError("SuperCollider was not found")
        engine = AudioEngine(ScsynthServer(scsynth, self.config, self._device_for_start()),
                             self.config)
        try:
            engine.start()
        except Exception:
            engine.server.stop()
            raise
        return engine

    # Audio devices (AO-A) ----------------------------------------------------

    DEVICE_POLL_S = 2.0

    def _device_for_start(self):
        """What the audio server opens: a device named when BIOME was started, else the
        input and output chosen on the System page (each one not chosen is the Mac's
        default), else the Mac's defaults (no -H, as before)."""
        from ..hal import audio_devices
        self._started_defaults = audio_devices.defaults()
        if self.device:
            self._output_now = self._input_now = str(self.device).strip()
            return self.device
        if self._device_fallback:                # the chosen devices did not start:
            good = self._last_good               # the last pair that worked, else the Mac's
            self._input_now = ((good[0] if good else self._started_defaults[0]) or "").strip()
            self._output_now = ((good[1] if good else self._started_defaults[1]) or "").strip()
            return good
        found = audio_devices.devices()
        mac_in, mac_out = self._started_defaults
        picked = {}
        for kind, choice, names in (("input", self.input_choice, [d.name for d in found if d.inputs]),
                                    ("output", self.output_choice, [d.name for d in found if d.outputs])):
            if choice and choice not in names:
                self.log(f"The {kind} {choice.strip()} is not connected: using the Mac's "
                         "sound setting instead.")
            elif choice:
                picked[kind] = choice
        inp, out = picked.get("input"), picked.get("output")
        self._input_now = (inp or mac_in or "").strip()
        self._output_now = (out or mac_out or "").strip()
        if (inp or out) and (inp or mac_in) and (out or mac_out):
            if inp:
                self.log(f"Sound in: {self._input_now} (chosen on the System page)")
            if out:
                self.log(f"Sound out: {self._output_now} (chosen on the System page)")
            pair = (inp or mac_in, out or mac_out)
            if pair[0].strip() == (mac_in or "").strip() and pair[1].strip() == (mac_out or "").strip():
                # 0.10.1a21 (Roy's a20 log): naming the devices explicitly failed on the UMC22 every
                # time, while no names (the Mac's own setting, the same card) ran fine. When the choice
                # is what the Mac already uses, open it the Mac's way.
                self.log("The chosen sound devices are the Mac's own setting: opening it directly.")
                return None
            return pair
        if inp or out:
            self.log("The Mac has no sound input or output set, so BIOME uses the Mac's "
                     "sound setting.")
            self._input_now, self._output_now = (mac_in or "").strip(), (mac_out or "").strip()
        if self._output_now:
            self.log(f"Sound out: {self._output_now} (the Mac's setting)")
        return None

    def _follow_devices(self, session: PlaySession, now: float) -> None:
        """Every DEVICE_POLL_S: refresh the device list, and when following the Mac's
        setting, move the sound if the Mac's default output or input changed."""
        if now - self._devices_at < self.DEVICE_POLL_S:
            return
        self._devices_at = now
        from ..hal import audio_devices
        found = audio_devices.devices()
        self._outputs = tuple(d.name for d in found if d.outputs)
        self._inputs = tuple(d.name for d in found if d.inputs)
        if self.engine is None or self.device or self._given_engine_used or \
                not hasattr(self.engine, "server"):
            return
        if self._watch_devices(session, found, now):
            return
        current = audio_devices.defaults()
        if current == (None, None) or current == self._started_defaults:
            return
        out_moved = self.output_choice is None and current[1] != self._started_defaults[1]
        in_moved = self.input_choice is None and current[0] != self._started_defaults[0]
        if out_moved:
            out = (current[1] or "").strip()
            self._auto_move(session, f"The Mac's sound output is now {out}: moving "
                                     "BIOME's sound there.")
        elif in_moved:
            self._auto_move(session, f"The Mac's sound input is now {(current[0] or '').strip()}: "
                                     "listening there.")
        else:
            self._started_defaults = current       # changes BIOME does not follow

    def _watch_devices(self, session: PlaySession, found, now: float) -> bool:
        """0.10.1a2 (Roy, 2026-12-14: sound on the USB interface was lost after the mini sat
        idle, and came back only after choosing the Sound in/out buttons again). The audio
        server can go on running against a device that went away or changed its rate, and
        says nothing. So every poll: (1) if a device BIOME uses is missing from the Mac, say
        so, and reopen the sound the moment it is back; (2) if a device's rate changed since
        BIOME last looked, reopen so the server takes up the new rate (at most once a minute).
        Returns True when it reopened the audio."""
        from ..hal import audio_devices
        if (self._device_fallback and (self.input_choice or self.output_choice) and not self.device
                and self.engine is not None and now >= self._fallback_retry_at):
            self._fallback_retry_at = now + self.FALLBACK_RETRY_S
            if self._fallback_tries < self.FALLBACK_TRIES:   # 0.10.1a21: once only (a working fallback is not cut again and again)
                self._fallback_tries += 1
                self._device_fallback = False
                if self._auto_move(session, "Trying the chosen sound devices again "
                                            f"({self._fallback_tries} of {self.FALLBACK_TRIES}). If this fails, BIOME stays on the "
                                            "Mac's sound setting until you tap Reopen audio or choose a device."):
                    return True
                self._device_fallback = True
        watched = {n.strip() for n in (self._input_now, self._output_now) if n and n.strip()}
        if not watched:
            return False
        missing = set()                       # an output must still have outputs, an input inputs
        if self._output_now and self._output_now.strip() not in \
                {d.name.strip() for d in found if d.outputs}:
            missing.add(self._output_now.strip())
        if self._input_now and self._input_now.strip() not in \
                {d.name.strip() for d in found if d.inputs}:
            missing.add(self._input_now.strip())
        missing = sorted(missing)
        if missing:
            text = f"{', '.join(missing)} is not on this Mac right now"
            if text != self._audio_lost:
                self.log(f"{text} (unplugged, asleep or restarting?). BIOME will reopen the "
                         "sound when it returns, or tap Reopen audio.")
            self._audio_lost = text
            return False
        if self._audio_lost:                    # it was missing and is back
            self._audio_lost = ""
            self._rates_seen = {}
            return self._auto_move(session, "The sound device is back: reopening the sound on it.")
        rates = audio_devices.nominal_rates(sorted(watched))
        seen, self._rates_seen = self._rates_seen, dict(rates)
        changed = [n for n, r in rates.items() if n in seen and abs(seen[n] - r) > 1]
        if changed and now - self._auto_reopen_at > 60.0:
            self._auto_reopen_at = now
            return self._auto_move(session, f"{changed[0].strip()} changed its sample rate to "
                                            f"{rates[changed[0]] / 1000:g} kHz: reopening the sound.")
        return False

    AUTO_REOPEN_MAX = 3         # 0.10.1a20: automatic reopens allowed within AUTO_REOPEN_WINDOW_S ...
    AUTO_REOPEN_WINDOW_S = 180.0
    AUTO_REOPEN_PAUSE_S = 300.0  # ... then none for this long (a device that keeps changing is left alone)

    def _auto_move(self, session: PlaySession, message: str) -> bool:
        """An automatic reopen (the Mac's default changed, a device came back or changed rate, the chosen
        devices tried again). Roy, 2026-12-17: the UMC22 kept dropping out and switching at start-up and
        each reopen is itself a cut-out. After AUTO_REOPEN_MAX in AUTO_REOPEN_WINDOW_S BIOME stops doing it
        by itself for AUTO_REOPEN_PAUSE_S and says so; Reopen audio still works. Returns True if it reopened."""
        now = time.monotonic()
        if now < self._auto_pause_until:
            return False
        self._auto_reopens = [t for t in self._auto_reopens if now - t < self.AUTO_REOPEN_WINDOW_S]
        if len(self._auto_reopens) >= self.AUTO_REOPEN_MAX:
            self._auto_pause_until = now + self.AUTO_REOPEN_PAUSE_S
            self.log(f"The sound has been reopened {len(self._auto_reopens)} times in {self.AUTO_REOPEN_WINDOW_S:.0f} s "
                     "because the audio devices keep changing. BIOME leaves it as it is for a few minutes; "
                     "tap Reopen audio when the device is steady.")
            return False
        self._auto_reopens.append(now)
        self._move_audio(session, message)
        return True

    def _move_audio(self, session: PlaySession, message: str) -> None:
        """Restart only the audio server, on another device. Notes stop; the
        instruments, presets and controllers carry on."""
        self.log(message)
        self.diag.reopen(message)
        self._rates_seen = {}
        engine = self.engine
        self._use_engine(session, None)
        try:
            engine.stop(fade_s=0.3)
        except Exception:
            pass
        self._audio, self._audio_detail = "restarting", ""
        self._restart_at = time.monotonic()

    def _apply_device_choice(self, session: PlaySession, message: str) -> None:
        """Restart the audio server on the chosen devices. If audio is off (it failed to
        start, for example on a device pair that cannot run together), try again now
        rather than leaving it off: choosing a device must always be able to bring the
        sound back (Roy, 2026-12-05: audio went off after changing Sound in/out)."""
        if self.device or self._given_engine_used:
            return
        if self.engine is not None and hasattr(self.engine, "server"):
            self._move_audio(session, message)
        elif self.engine is None:
            self.log(message)
            self._restarts = []
            self._audio, self._audio_detail = "restarting", ""
            self._restart_at = time.monotonic()

    def _choose_input(self, session: PlaySession, name) -> None:
        """SD-A (Roy, 2026-12-04: choose "between umc22 external interface or the Mac
        mini line in"): the input the audio server listens to."""
        choice = str(name) if name else None
        if choice == self.input_choice:
            return
        self.input_choice = choice
        self._save_settings({"audio": {"input_device": choice}})
        self._device_fallback = False            # try the new choice
        self._fallback_tries = 0
        label = choice.strip() if choice else "the Mac's sound setting"
        self._apply_device_choice(session, f"Sound in: {label}.")

    def _choose_output(self, session: PlaySession, name) -> None:
        choice = str(name) if name else None
        if choice == self.output_choice:
            return
        self.output_choice = choice
        self._save_settings({"audio": {"output_device": choice}})
        self._device_fallback = False            # try the new choice
        self._fallback_tries = 0
        label = choice.strip() if choice else "the Mac's sound setting"
        self._apply_device_choice(session, f"Sound output: {label}.")

    BUFFER_CHOICES = (0, 128, 256, 512, 1024)       # 0 (0.10.1a26): the card's own buffer; BIOME does not set it (no -Z)

    def _set_buffer(self, session: PlaySession, frames: int) -> None:
        """0.10.1a18 (Roy: cut-outs at scene recalls with five instruments; DSP peaks over 100%): the
        audio buffer is the room the audio thread has to absorb a short burst of work. Doubling it
        doubles that room for 256 frames (5 ms at 48 kHz) more delay. Saved, and the audio reopens on it."""
        if frames == int(self.config["audio"].get("hardware_buffer_size") or 0):
            return
        self.config["audio"]["hardware_buffer_size"] = frames
        self._save_settings({"audio": {"hardware_buffer_size": frames}})
        self.log((f"Audio buffer {frames} frames ({frames / 48:.1f} ms)" if frames else
                  "Audio buffer: the card's own (BIOME sets none)") + ": reopening the sound.")
        self._device_fallback = False
        if self.engine is not None and hasattr(self.engine, "server"):
            self._move_audio(session, f"Reopening the sound with a {frames}-frame buffer.")
        elif self.engine is None:
            self._restarts.clear()
            self._restart_at = time.monotonic()
            self._audio, self._audio_detail = "restarting", ""

    def _panic_audio(self, session: PlaySession) -> None:
        """0.10.1a16 (Roy, gig readiness: "sound stops" is the worry): one deliberate action
        restarts the audio server on the chosen devices; the instruments, the scene and the
        mixer carry on and start their sound again on the new server."""
        self._device_fallback = False            # the chosen devices first
        self._fallback_tries = 0
        if self.engine is not None and hasattr(self.engine, "server"):
            self._move_audio(session, "Reopening the sound (panic button).")
        elif self.engine is None:
            self.log("Reopening the sound (panic button).")
            self._restarts.clear()
            self._restart_at = time.monotonic()
            self._audio, self._audio_detail = "restarting", ""
        else:
            self.log("Reopen audio is not available with this audio engine.")

    def _say_audio(self) -> None:
        """Show the audio status now, while the control thread waits inside a start."""
        try:
            if self.session is not None:
                self._publish(self.session, self._pub_midi, self.engine)
        except Exception:
            pass

    def _log_start_failure(self, text: str) -> None:
        """0.10.1a21: the log used to keep only the first line of a failed start, which hides
        scsynth's own reason. Log the rest too (what scsynth said, and how it was started)."""
        for line in text.splitlines()[1:]:
            if line.strip():
                self.log("  " + line.strip())
        # 0.10.1a23: a card left at another rate (Roy's UMC22 had moved to 44.1 kHz) is the usual cause: say so
        # on the System page too, not only after a start that worked.
        warn = self._check_device_rates(self.config["audio"].get("sample_rate") or 48000, 0)
        if warn:
            self._audio_warning = warn
            self.log(warn)

    def _start_audio(self):
        if self._given_engine is not None:
            engine, self._given_engine = self._given_engine, None
            self._audio, self._audio_detail = "running", ""
            return engine
        self._audio = "starting"
        try:
            engine = self._engine_factory()
        except Exception as exc:     # any start-up fault leaves BIOME running, sound off
            text = str(exc) or exc.__class__.__name__
            chosen = (self.input_choice or self.output_choice) and not self.device
            if chosen and not self._device_fallback and self._start_tries < self.START_TRIES - 1:
                # 0.10.1a9/a15: a USB interface that has just come back (or is waking up) can still be
                # busy or not ready (Roy: he sometimes had to click through the Sound in/out choices a
                # few times). Wait a moment and try the chosen devices again, a few times in all,
                # before giving them up for the Mac's sound setting. The top bar says what is going on.
                self._start_tries += 1
                name = (self.input_choice or self.output_choice or "the chosen device").strip()
                self._log_start_failure(text)
                self.log(f"Audio did not start on the chosen devices ({text.splitlines()[0]}). "
                         f"Waiting for {name}: try {self._start_tries + 1} of {self.START_TRIES}.")
                self._audio, self._audio_detail = "starting", f"waiting for {name} (try {self._start_tries + 1} of {self.START_TRIES})"
                self._say_audio()
                time.sleep(self.START_RETRY_WAIT_S)
                try:
                    return self._start_audio()
                finally:
                    self._start_tries = 0
            if chosen and not self._device_fallback:
                # A chosen input and output that cannot run together (for example at
                # different sample rates) must not leave BIOME silent: start on the
                # Mac's own setting instead, and say so. The choice is kept, so it is
                # tried again next time or when chosen again.
                back = (f"{self._last_good[0].strip()} and {self._last_good[1].strip()}"
                        if self._last_good else "the Mac's sound setting")
                self._log_start_failure(text)
                self.log(f"Audio did not start on the chosen devices ({text.splitlines()[0]}). "
                         f"Back to {back}. Some pairs, such as the UMC22's input with the "
                         "built-in output, do not work together.")
                self._device_fallback = True
                return self._start_audio()
            self._audio, self._audio_detail = "failed", text.splitlines()[0]
            self.log(f"Audio did not start: {text}")
            return None
        self._audio, self._audio_detail = "running", ""
        if not self._device_fallback:
            self._fallback_tries = 0
        device = getattr(engine, "device", None) or getattr(getattr(engine, "server", None), "device", None)
        if isinstance(device, (tuple, list)) and len(device) == 2:
            self._last_good = tuple(device)
        # Roy, 2026-12-05: the input sounded fuzzy until BIOME was restarted. Each start
        # now leaves a line in the log (devices and the rate scsynth really runs at), so
        # if it happens again the log shows what the audio was running on.
        rate = getattr(getattr(engine, "server", None), "sample_rate", None)
        if isinstance(rate, (int, float)) and rate:
            pair = (f"{device[0].strip()} in, {device[1].strip()} out"
                    if isinstance(device, (tuple, list)) and len(device) == 2
                    else "the Mac's sound setting")
            self.log(f"Audio running: {pair}, {rate / 1000:g} kHz.")
            cmd = getattr(getattr(engine, "server", None), "command", None)
            if cmd:
                self.log("  Audio server started as: " + " ".join(f"'{c}'" if " " in str(c) else str(c) for c in cmd[1:]))
            want = self.config["audio"].get("sample_rate")
            self._audio_warning = self._check_device_rates(want or 48000, rate)
            if self._audio_warning:
                self.log(self._audio_warning)
            if want and abs(rate - want) > 1:
                self.log(f"The audio devices run at {rate / 1000:g} kHz, not {want / 1000:g} kHz. "
                         "If the sound is gritty, set both to the same rate in Audio MIDI Setup.")
        return engine

    def _line_in_on(self) -> None:
        """0.10.1a25 (Roy: the line in is distorted when first switched on; changing the format in Audio
        MIDI Setup and back cures it). Each time Line in is switched on, log the rate the input is set to
        and the rate the audio server runs at, and show the System page warning if they differ."""
        try:
            from ..hal import audio_devices
            name = (self._input_now or "").strip() or (audio_devices.defaults()[0] or "").strip()
            rates = audio_devices.nominal_rates([name]) if name else {}
            running = getattr(getattr(self.engine, "server", None), "sample_rate", None)
            rate = next(iter(rates.values()), None)
            self.log(f"Line in on: input {name or 'unknown'} is set to "
                     f"{f'{rate / 1000:g} kHz' if rate else 'an unknown rate'}; the audio server runs at "
                     f"{f'{running / 1000:g} kHz' if running else 'an unknown rate'}; input mode "
                     f"{INPUT_MODES[self.input_mode]}.")
            if rate and running and abs(rate - running) > 1:
                self._audio_warning = (f"{name} is set to {rate / 1000:g} kHz but the audio runs at "
                                       f"{running / 1000:g} kHz, so the line in will sound distorted. Tap "
                                       "Reopen audio, or set it to 48 kHz in Audio MIDI Setup.")
                self.log(self._audio_warning)
        except Exception:                               # never stop the sound for a log line
            pass

    def _check_device_rates(self, target: float, running: float) -> str:
        """Roy, 2026-12-13: crackle on the line in went away when the Mac mini's input was
        set from 44.1 kHz to another format. Compare what Audio MIDI Setup says the input
        and output run at, and the rate the audio server really runs at."""
        try:
            from ..hal import audio_devices
            names = [self._input_now, self._output_now]
            if not any(names):
                names = [n for n in audio_devices.defaults() if n]
            rates = audio_devices.nominal_rates(names)
            text = audio_devices.rate_warning(rates, target)
            if not text and running and abs(running - target) > 1:
                text = (f"The audio server runs at {running / 1000:g} kHz, not {target / 1000:g} kHz. "
                        f"Set the input and output to {target / 1000:g} kHz in Audio MIDI Setup.")
            return text
        except Exception:                               # never stop the audio for a warning
            return ""

    def _use_engine(self, session: PlaySession, engine) -> None:
        """Connect the session to a (new) engine, carrying over master volume and mute."""
        muted = session.engine.muted
        self.engine = engine
        self.audition.reset()
        self.trimmer.reset()
        self.bank.attach(engine)
        self.master_recorder.attach(engine)
        self.stem_take.attach(engine)
        self.recorder.attach(engine)              # sounds loaded before went with the old server
        # Old notes died with the old server (or there is no server): the instrument
        # forgets them.
        session.engine_replaced(engine if engine is not None else _SilentEngine(muted=muted))
        if engine is None:
            return
        engine.set_master_db(self.params.value("master.volume"))
        if hasattr(engine, "set_input"):
            engine.set_input(self.params.value("input.gain"), self.params.value("input.dry"))
        if hasattr(engine, "set_input_mode"):
            engine.set_input_mode(self.input_mode)
        if muted:
            engine.set_mute(True)

    def _server_died(self, engine) -> bool:
        server = getattr(engine, "server", None)
        return engine is not None and server is not None and not server.running

    def _check_audio(self, session: PlaySession, now: float) -> None:
        if self._server_died(self.engine):
            self.log("The audio server stopped unexpectedly. Sound is off; restarting it...")
            try:
                self.engine.server.stop()
            except Exception:
                pass
            self._use_engine(session, None)
            self._restarts = [t for t in self._restarts if now - t < self.RESTART_WINDOW_S]
            if len(self._restarts) >= self.MAX_RESTARTS:
                self._audio = "failed"
                self._audio_detail = "the audio server keeps stopping; quit and restart BIOME"
                self.log("The audio server stopped repeatedly. Not restarting it again.")
            else:
                self._audio, self._audio_detail = "restarting", ""
                self._restart_at = now + self.RESTART_DELAY_S
        if self._restart_at is not None and now >= self._restart_at:
            self._restart_at = None
            self._restarts.append(now)
            engine = self._start_audio()
            self._use_engine(session, engine)
            if engine is not None:
                self.log("Audio server restarted.")

    def _run(self) -> None:
        midi = self._midi or MidiManager(poll_interval=self.config["midi"]["poll_interval_s"],
                                         log=self.log)       # 0.10.19a1: port list, set-up sent, replies
        session = PlaySession(_SilentEngine(), midi, self._start_params, self._start_mapping,
                              self._start_cls, led_max_rate_hz=self.config["midi"]["led_max_rate_hz"],
                              log=self.log, choices=self._choices,
                              switch_fade_s=self._switch_fade_s)
        self.session = session
        self._pub_midi = midi
        session.preset_step = lambda step: self._preset_step(session, step)
        session.preset_pad = lambda index, save=False: self._preset_pad(session, index, save)
        session.preset_slots = lambda: self._preset_slots(session)
        session.record_toggle = self.recorder.toggle              # Launch Control Record (SL-D)
        session.master_record_toggle = self._master_record_toggle  # 0.12.20a1: Launch Control Record
        session.master_recording = lambda: self.master_recorder.recording
        self.scene_player = ScenePlayer(session, log=self.log)    # GIG-B
        session.scene_tap = self._scene_tap
        session.scene_clear_tap = self._scene_clear_tap
        session.line_in_on = self._line_in_on
        session.panic_audio = lambda: self._panic_audio(session)
        session.scene_led = self._scene_led
        if self.scenes.problem:
            self.log(self.scenes.problem)
        session.sample_ok = lambda rel: self._sample_ok(session, rel)   # NAV-B
        session.sample_tap = self._sample_tap                            # SP-A
        session.slot_action = lambda kind, i: self._slot_action(session, kind, i)   # SP-B
        session.trimmer = self.trimmer                                              # SP-C
        session.trim_open = self._trim_open
        session.record_slot = lambda: self._record_slot if (
            self.recorder.recording and self._record_slot is not None) else None
        session.sample_grid = self.grid
        session.sample_bank, session.sample_library = self.bank, self.samples   # SG-D
        session.recording = lambda: self.recorder.recording
        session.input_level = lambda: max(getattr(self.engine, "input_levels", (0.0,)) or (0.0,)) \
            if self.engine is not None else 0.0
        self._use_engine(session, self._start_audio())
        self.diag.write(time.monotonic(), force=True)   # exists from the start, so its place can be checked
        self.samples.rescan()                  # on a worker thread; poll() takes it in
        last_snapshot = last_status = 0.0
        slowest = 0.0
        try:
            midi.poll(force=True)
            while not self._stop.is_set():
                began = time.monotonic()
                try:
                    self._step(session, midi, began)
                except Exception as exc:     # never let one fault stop sound or controllers
                    self._internal_error(exc)
                    time.sleep(0.05)
                slowest = max(slowest, time.monotonic() - began)
                now = time.monotonic()
                if now - last_status >= 0.5:
                    last_status = now
                    self._loop_ms, slowest = slowest * 1000, 0.0
                    if self.engine is not None and hasattr(self.engine, "request_status"):
                        self.engine.request_status()
                if now - last_snapshot >= self._snapshot_interval:
                    last_snapshot = now
                    self._publish(session, midi, self.engine)
                time.sleep(0.002)
        finally:
            for step in (session.close, midi.close,
                         lambda: self.engine is not None and self.engine.stop()):
                try:
                    step()
                except Exception as exc:
                    self._internal_error(exc)
            self.engine = None
            self._audio = "stopped"
            self._publish(session, midi, None)

    def _step(self, session: PlaySession, midi, now: float) -> None:
        self._check_audio(session, now)
        self._follow_devices(session, now)
        midi.poll()
        for event in midi.drain():
            if event.kind in ("connected", "disconnected") and event.raw != ("set-up sent again",):
                self.log(f"{event.device} {event.kind}")
            session.handle(event)
        self._apply_commands(session)
        self.bank.poll()
        self.audition.tick()
        self.trimmer.tick()
        self.recorder.tick()
        self.master_recorder.tick()
        self.stem_take.tick()
        self.stem_take.tidy()
        self.importer.poll()
        self.files.poll()
        line = self.samples.poll()
        if not self.grid.filled and self.samples.result is not None and not self.samples.scanning:
            self.grid.first_fill(self.samples.samples)     # once: the grid from the library
        if line and line != self._samples_line:     # say it once, not on every look
            self._samples_line = line
            self.log(line)
        session.tick()
        self._watch_input_clip(session.clock())
        self._watch_diagnostics(time.monotonic())
        if self.scene_player is not None:
            self.scene_player.tick(session.clock())
            if self._scene_held is not None and not self.scene_player.busy \
                    and not session._blend_out and not session._fading_out:
                index, self._scene_held = self._scene_held, None
                self._scene_recall(index)

    def _diag_context(self) -> str:
        """One line on what was going on, for the diagnostics report."""
        s = self.session
        e = self.engine
        try:
            names = [f"{type(i).name}{' (front)' if i is s.instrument else ''}" for i in s.players()]
        except Exception:
            names = ["?"]
        dsp = (f"DSP {float(getattr(e, 'dsp_avg', 0.0)):.0f}% avg, {float(getattr(e, 'dsp_peak', 0.0)):.0f}% peak, "
               f"{getattr(e, 'synth_count', '?')} synths") if e is not None else "no audio"
        scene = ", a scene is changing" if (self.scene_player is not None and
                                            getattr(self.scene_player, "phase", "idle") != "idle") else ""
        return f"playing {', '.join(names)}; {dsp}{scene}"

    def _watch_diagnostics(self, now: float) -> None:
        """Note DSP peaks over 100% (with what was playing) and keep the report file up to date."""
        e = self.engine
        if e is not None:
            avg, peak = float(getattr(e, "dsp_avg", 0.0)), float(getattr(e, "dsp_peak", 0.0))
            stamp = getattr(e, "status_time", 0.0)
            if stamp != self._diag_stamp:                  # a new reading from the audio server
                self._diag_stamp = stamp
                self.diag.reading(avg, peak)
            phase = getattr(self.scene_player, "phase", "idle") if self.scene_player is not None else "idle"
            if phase != "idle" and self._diag_phase == "idle":
                self.diag.recall()
            self._diag_phase = phase
            if self.diag.peak(avg, peak, now, self._diag_context()):
                self.log(f"Diagnostics: DSP peak {peak:.0f}% (average {avg:.0f}%): "
                         f"{self._diag_context()}. Report: {self.diag.path}")
        a = self.config.get("audio", {})
        self.diag.info = (f"Audio buffer {a.get('hardware_buffer_size') or 'the device own'} frames; in: {self._input_now or 'Mac setting'}; "
                          f"out: {self._output_now or 'Mac setting'}; chosen in: {self.input_choice or '-'}, "
                          f"out: {self.output_choice or '-'}; fallback: {'yes: the chosen devices did not start, running on the Mac setting' if self._device_fallback else 'no'}.")
        self.diag.write(now)

    CLIP_LEVEL = 0.98           # input peak (after the gain, 1.0 = full scale)

    def _watch_input_clip(self, now: float) -> None:
        """Roy, 2026-12-14: crackle on the line in; was the input too hot? The meter is after the
        input gain, so a peak at full scale means the converter is (nearly) clipping. Say so, at
        most every 20 s, after the peak has touched full scale a few times."""
        peak = max(getattr(self.engine, "input_levels", (0.0, 0.0)) or (0.0,)) if self.engine else 0.0
        if peak < self.CLIP_LEVEL:
            return
        if now - getattr(self, "_clip_hit", -1.0) >= 0.2:
            self._clip_hit = now
            self._clip_count = getattr(self, "_clip_count", 0) + 1
        if self._clip_count >= 3 and now - getattr(self, "_clip_said", -100.0) >= 20.0:
            self._clip_said, self._clip_count = now, 0
            self.log("The line in is peaking at full scale and will distort: turn the input volume down "
                     "(Mac Sound settings, or the gain knob on the interface), or lower Input gain on the System page.")

    # Scenes (GIG-B) -------------------------------------------------------------

    def _scene_tap(self, index: int, shift: bool) -> None:
        """A scene button: tap recalls, Shift + tap saves."""
        if shift:
            self._scene_save(index)
        else:
            self._scene_recall(index)

    def _scene_led(self, index: int) -> int:
        if not 0 <= index < SCENE_SLOTS or self.scenes.slots[index] is None:
            return 0
        return 2 if index == self._scene_now else 1

    def _scene_recall(self, index: int) -> None:
        try:
            scene = self.scenes.get(index)
        except SceneError as exc:
            self.log(str(exc))
            return
        if scene is None:
            self.log(f"Scene {index + 1} is empty: Shift + tap saves what is playing into it.")
            return
        session = self.session
        if self.scene_player.busy or (session is not None and (session._blend_out or session._fading_out)):
            # 0.10.1a15 (Roy: a recall that comes in before the last fade has ended is held): only the
            # latest request is kept, and it is applied when the fade is over, so the blend never has to
            # fall back to fade-out-then-in.
            first = self._scene_held is None
            self._scene_held = index
            self.log(f"Scene change in progress: scene {index + 1} follows when it ends." if first else
                     f"Scene change in progress: scene {index + 1} follows instead.")
            return
        self.scene_player.keep_alive = self.scene_keep_alive
        if self.scene_player.start(index, scene):
            self._scene_now = index

    def _scene_save(self, index: int, name: str = "", force: bool = False) -> None:
        """Save what is playing into a slot; a saved scene needs a second tap within
        SCENE_CONFIRM_S, so it is not replaced by a slip."""
        try:
            old = self.scenes.get(index)
            now = time.monotonic()
            armed = self._scene_confirm[0] == index and now - self._scene_confirm[1] <= SCENE_CONFIRM_S
            if old is not None and not armed and not force:
                self._scene_confirm = (index, now)
                self.log(f"Scene {index + 1} ({old.name}) is saved: save again to replace it.")
                return
            self._scene_confirm = (-1, 0.0)
            scene = capture(self.session, name or (old.name if old else f"Scene {index + 1}"))
            self.scenes.put(index, scene)
            self._scene_now = index
            self.log(f"Saved scene {index + 1}: {scene.name}.")
        except SceneError as exc:
            self.log(str(exc))

    def _scene_clear_tap(self, index: int) -> None:
        self._scene_clear(index)

    def _scene_clear(self, index: int, force: bool = False) -> None:
        """0.10.1a22 (Roy: clear and scene buttons to clear scenes). Clear held + a scene button, or Clear on
        the iPad page: a saved scene needs a second tap within SCENE_CONFIRM_S, like replacing one."""
        try:
            old = self.scenes.get(index)
            if old is None:
                self.log(f"Scene {index + 1} is already empty.")
                return
            now = time.monotonic()
            armed = self._scene_confirm[0] == -2 - index and now - self._scene_confirm[1] <= SCENE_CONFIRM_S
            if not armed and not force:
                self._scene_confirm = (-2 - index, now)
                self.log(f"Scene {index + 1} ({old.name}) will be cleared: do it again to confirm.")
                return
            self._scene_confirm = (-1, 0.0)
            self.scenes.clear(index)
            self._scene_now = -1 if self._scene_now == index else self._scene_now
            self.log(f"Scene {index + 1} cleared.")
        except SceneError as exc:
            self.log(str(exc))

    def _scene_view(self) -> tuple:
        names = {c.id: c.name for c in self._choices}
        return tuple(SceneView(s.name, names.get(s.front, s.front),
                               names.get(s.bed, s.bed) if s.bed else "", self.scene_keep_alive,
                               bool(s.front_state or s.bed_state)) if s else SceneView()
                     for s in self.scenes.slots)

    def _internal_error(self, exc: Exception) -> None:
        import sys
        import traceback
        self._errors += 1
        text = f"{exc.__class__.__name__}: {exc}"
        try:
            new = self.diag.error(exc, self._diag_context())
        except Exception:                      # the recorder must never add to the trouble
            new = False
        if new:
            self.log(f"Diagnostics: a new kind of internal error, {text}. Report: {self.diag.path}")
        if text != self._last_error:          # report each distinct fault once
            self._last_error = text
            tb = traceback.extract_tb(exc.__traceback__)
            self._last_where = f"{Path(tb[-1].filename).name}:{tb[-1].lineno}" if tb else ""
            self.log(f"Internal error (BIOME carries on): {text}")
            traceback.print_exception(exc, file=sys.stderr)

    def _apply_commands(self, session: PlaySession) -> None:
        while True:
            try:
                name, args = self._commands.get_nowait()
            except queue.Empty:
                return
            try:
                if name == "set":                       # parameter id, value
                    session.set_from_screen(args[0], args[1])
                elif name == "set_position":            # parameter id, 0-1
                    p = self.params[args[0]]
                    session.set_from_screen(args[0], p.from_normalized(args[1]))
                elif name == "mute":                    # True / False
                    session.set_mute(bool(args[0]))
                elif name == "toggle_mute":
                    session.toggle_mute()
                elif name == "screen_note":             # True / False
                    session.touch("note", bool(args[0]))
                elif name == "touch":                   # name, value: for the instrument
                    session.touch(str(args[0]), args[1])
                elif name == "all_off":
                    session.all_off()
                elif name == "select_instrument":       # instrument id (, keep: BG-A)
                    session.select(str(args[0]), keep=bool(args[1]) if len(args) > 1 else False)
                elif name == "scene_recall":            # GIG-B: slot
                    self._scene_recall(int(args[0]))
                elif name == "scene_save":              # slot (, name): asks again if it is saved
                    self._scene_save(int(args[0]), str(args[1]) if len(args) > 1 else "")
                elif name == "scene_save_now":          # slot (, name): the screen has asked already
                    self._scene_save(int(args[0]), str(args[1]) if len(args) > 1 else "", force=True)
                elif name == "scene_clear":             # the screen has asked already
                    self._scene_clear(int(args[0]), force=True)
                elif name == "scene_clear_tap":         # the iPad page: asks again if it is saved
                    self._scene_clear(int(args[0]))
                elif name == "input_mode":              # 0.10.0: 0 stereo, 1 input 1, 2 input 2, 3 mixed
                    self.input_mode = max(0, min(4, int(args[0])))
                    if hasattr(self.engine, "set_input_mode"):
                        self.engine.set_input_mode(self.input_mode)
                    self._save_settings({"audio": {"input_mode": self.input_mode}})
                    self.log("Line in: " + INPUT_MODES[self.input_mode])
                elif name == "scene_keep_alive":        # on (0.7.0a5: one switch for all)
                    self.scene_keep_alive = bool(args[0])
                    self._save_settings({"scenes": {"keep_alive": self.scene_keep_alive}})
                    self.log("Scenes bring back what was alive, fading it in." if
                             self.scene_keep_alive else "Scenes bring back settings only.")
                elif name == "scene_rename":            # slot, name
                    try:
                        self.scenes.rename(int(args[0]), str(args[1]))
                    except SceneError as exc:
                        self.log(str(exc))
                elif name == "toggle_player":           # 0.10.0: a tap starts or stops an instrument
                    cls = next((c for c in session.choices if c.id == args[0]), None)
                    if cls is not None:
                        session.toggle_player(cls)
                elif name == "stop_bed":                # BG-A: fade the background out
                    session.stop_bed()
                elif name == "mix":                     # 0.10.0: (id, "db"|"mute"|"solo"|"stop", value)
                    session.mix_command(str(args[0]), str(args[1]), args[2] if len(args) > 2 else None)
                elif name == "selector":                # True / False: open or close it
                    session.open_selector(bool(args[0]))
                elif name == "page":                    # a page name, or None: playing (NAV-A)
                    session.open_page(args[0] if args else None)
                elif name == "nav_view":                # NAV-B: the screen swapped its view
                    session.nav_view(str(args[0]))
                elif name == "nav_tab":                 # NAV-B: a tab chosen on the screen
                    session.nav_tab(str(args[0]))
                elif name == "save_settings":           # nested dict for the user settings
                    self._save_settings(args[0])
                elif name.startswith("preset_"):
                    self._preset_command(session, name[7:], args)
                elif name == "samples_rescan":          # look through the sample folders again
                    self.samples.rescan()
                elif name == "audition_next":           # play the next sound in the library
                    self._audition_step(+1)
                elif name == "audition":                # play one sound, by relative path
                    sample = self.samples.find(str(args[0]))
                    if sample is not None:
                        self.audition.play(sample)
                elif name == "sample_slot":             # SP-A: a tile tapped on the screen
                    if session.nav.page != "samples":
                        session.open_page("samples")
                    session._on_slot_pad(int(args[0]) % 64)
                elif name == "sample_focus":            # 0.6.0a9: a voice button, Samples page
                    session.instrument.set_sample_focus(str(args[0]))
                elif name == "use_sample":              # slot, path under the sample folder
                    session.instrument.choose_sample(str(args[0]), str(args[1]))
                elif name == "trim_open":               # SP-C: a slot, from the screen
                    if session.nav.page != "samples":
                        session.open_page("samples")
                    session.nav.sample = int(args[0]) % 64
                    if not session.trimming:
                        session._grid_trim()
                elif name == "trim_set" and self.trimmer.active:     # start, end 0-1
                    self.trimmer.set(float(args[0]), float(args[1]), str(args[2]) if len(args) > 2 else None)
                elif name == "trim_save":
                    self.trimmer.save()
                elif name == "trim_cancel":
                    session._end_trim()
                elif name == "audition_stop":
                    self.audition.stop()
                elif name == "record":                  # start or stop recording line in
                    self.recorder.toggle()
                elif name == "record_stop":
                    self.recorder.stop()
                elif name == "master_record":            # GIG-A: start or stop recording BIOME's output
                    self._master_record_toggle()
                elif name == "record_stems":             # 0.12.20a1: the System-page switch (next take)
                    self.record_stems = bool(args[0])
                    self._save_settings({"recordings": {"stems": self.record_stems}})
                    self.log("Recordings will also save one stem per instrument." if self.record_stems
                             else "Recordings save the master only.")
                elif name == "samples_import":          # list of file or folder paths
                    # SP-B: into the slot selected on the Samples page, then the next empty
                    self._import_slot = session.nav.sample
                    self.importer.start([str(p) for p in args[0]])
                elif name in ("sample_rename", "sample_delete"):   # rel (, new name)
                    self._edit_sample(name, str(args[0]), *args[1:])
                elif name == "audition_level":          # dB; remembered in the settings
                    db = self.audition.set_level(float(args[0]))
                    if len(args) > 1 and args[1]:       # the drag ended: save it once
                        self._save_settings({"samples": {"audition_db": round(db, 1)}})
                elif name == "audio_output":            # a device name, or None: the Mac's
                    self._choose_output(session, args[0] if args else None)
                elif name == "audio_input":             # SD-A: the same for the input
                    self._choose_input(session, args[0] if args else None)
                elif name == "audio_buffer" and args and int(args[0]) in self.BUFFER_CHOICES:
                    self._set_buffer(session, int(args[0]))
                elif name == "panic_audio":             # 0.10.1a16: held All off, the iPad page
                    self._panic_audio(session)
                elif name == "restart_audio":           # retry after a failed start
                    if self.engine is not None and hasattr(self.engine, "server"):
                        self._move_audio(session, "Reopening the sound (asked on the screen).")
                    elif self.engine is None and self._restart_at is None:
                        self._restarts.clear()
                        self._restart_at = time.monotonic()
                        self._audio = "restarting"
            except (KeyError, IndexError, ValueError, TypeError):
                pass   # a malformed request from the GUI never stops the control thread

    def _sample_ok(self, session: PlaySession, rel: str) -> None:
        """OK on the Samples page (NAV-B): the first press plays the sound; pressed again
        while it plays, the sound is used for the voice "Use for" names."""
        state, playing, _ = self.audition.view()
        slot = session.instrument.sample_focus()
        if playing == rel and state in ("loading", "playing") and slot:
            session.instrument.choose_sample(slot, rel)
            self.log(f"{dict(session.instrument.sample_slots).get(slot, slot)}: {rel}")
            return
        sample = self.samples.find(rel)
        if sample is not None:
            self.audition.play(sample)

    # The sample grid's own actions (SP-B) ----------------------------------------------

    def _slot_action(self, session: PlaySession, kind: str, index: int) -> None:
        rel = self.grid.rel(index)
        if kind == "record":
            if self.recorder.recording:
                self.recorder.stop()
            self._record_slot = index
            if not self.recorder.start():
                self._record_slot = None
            else:
                self.log(f"Recording into slot {index + 1}: press its pad again to stop.")
        elif kind == "record_stop":
            self.recorder.stop()
        elif kind == "delete" and rel:
            sample = self.samples.find(rel)
            user = {str(Path(p).resolve()) for p, k in self.samples.folders if k == "user"}
            if sample is None or str(Path(sample.folder).resolve()) not in user:
                self.grid.clear(index)          # a demo sound or a missing file: slot only
                self.log(f"Slot {index + 1} cleared" + (" (demo sounds stay in BIOME)."
                                                       if sample is not None else "."))
            else:
                self._edit_sample("sample_delete", rel)

    def _trim_open(self, index: int) -> None:
        sample = self.samples.find(self.grid.rel(index))
        if sample is None:
            self.log(f"Slot {index + 1}: its file is missing, nothing to trim.")
            return
        self.audition.stop()
        self.trimmer.open(index, sample)

    def _trimmed(self, slot: int, path) -> None:
        """A trimmed copy was saved: it takes the slot (the original stays in the folder)."""
        self._place(path, slot)
        self.samples.rescan()

    def _place(self, path, first: int | None, start: int = 0) -> int | None:
        """Put a new sound (a file in the user's sample folder) into the grid: `first` if
        given, else the next empty slot. Returns the slot, or None if the grid is full."""
        root = self.samples.user_folder
        try:
            rel = Path(path).resolve().relative_to(Path(root).resolve()).as_posix()
        except (ValueError, TypeError, OSError):
            return None
        index = first if first is not None else self.grid.free_slot(start)
        if index is None:
            self.log(f"The sample grid is full: {Path(rel).stem} stays in the sample folder.")
            return None
        self.grid.assign(index, rel)
        return index

    def _recorded(self, path) -> None:
        slot, self._record_slot = self._record_slot, None
        index = self._place(path, slot)
        if index is not None:
            self.log(f"{Path(path).stem} is in slot {index + 1}.")
        self.samples.rescan()

    def _imported(self, paths) -> None:
        first, self._import_slot = self._import_slot, None
        placed = []
        for k, p in enumerate(paths):
            # the selected slot if it is empty, else the next empty one: never over a sound
            target = first if k == 0 and first is not None and not self.grid.rel(first) else None
            index = self._place(p, target, first or 0)
            if index is not None:
                placed.append(index + 1)
        if placed:
            self.log("Imported into slot" + ("s " if len(placed) > 1 else " ")
                     + ", ".join(map(str, placed)) + ".")
        self.samples.rescan()

    def _grid_views(self) -> tuple:
        key = (self.grid.serial, id(self.samples.result))
        if getattr(self, "_grid_key", None) != key:
            self._grid_key, self._grid_cache = key, self.grid.views(self.samples)
        return self._grid_cache

    def _sample_tap(self, rel: str) -> None:
        """A slot pad (SP-A): play its sound, or stop it if it is the one playing."""
        state, playing, _ = self.audition.view()
        if playing == rel and state in ("loading", "playing"):
            self.audition.stop()
            return
        sample = self.samples.find(rel)
        if sample is None:
            self.log(f"{Path(rel).stem} is no longer in the sample folder.")
            return
        self.audition.play(sample)

    def _audition_step(self, step: int) -> None:
        sounds = self.samples.samples
        if not sounds:
            self.log("No sounds in the sample library to play.")
            return
        self._audition_index = (self._audition_index + step) % len(sounds)
        self.audition.play(sounds[self._audition_index])

    def _master_record_toggle(self) -> None:
        """The REC button, the iPad and the Launch Control Record button. With stems on, a take is
        a folder holding Master.wav and one WAV per instrument (0.12.20a1)."""
        if self.master_recorder.recording:
            self.master_recorder.stop()
            self.stem_take.stop()
            return
        folder = self.stem_take.folder_for() if self.record_stems else None
        if folder is None:
            self.master_recorder.start()
            return
        if self.master_recorder.start(folder / "Master.wav"):
            self.stem_take.start()
        else:
            try:
                folder.rmdir()
            except OSError:
                pass

    def _save_settings(self, updates: dict) -> None:
        """Remember a screen choice in the user settings file (1E)."""
        from ..config import save_user_settings
        try:
            save_user_settings(updates, self.config.get("platform"))
        except (OSError, ValueError) as exc:
            self.log(f"The setting could not be saved ({exc}); it lasts until BIOME quits.")

    # Presets (1C) ----------------------------------------------------------------

    def _preset_command(self, session: PlaySession, action: str, args: tuple) -> None:
        iid = type(session.instrument).id
        current = self._current.get(iid)
        try:
            if action == "recall":                      # name, kind
                info = self.presets.find(iid, args[0], args[1] if len(args) > 1 else None)
                if info.problem:
                    raise PresetError(f"{info.name} cannot be loaded: {info.problem}.")
                self._recall(session, info, self.presets.load(info, iid))
                session.instrument.use_samples(self.presets.load_samples(info, iid))
                self.log(f"Preset: {info.name}")
            elif action == "defaults":
                self._recall(session, None, {})
                session.instrument.use_samples({})
                self.log("Default settings")
            elif action == "save_new":                  # optional name
                name = args[0] if args and args[0] else \
                    self.presets.next_name(iid, type(session.instrument).name)
                info = self.presets.save(iid, name, session.instrument_values(),
                                         samples=session.instrument.sample_choices())
                self._remember(session, info)
                self.log(f"Saved as {info.name}")
            elif action == "save":                      # overwrite the current user preset
                if current is None:
                    raise PresetError("No preset is selected: use Save as new.")
                info = self.presets.save(iid, current[0].name, session.instrument_values(),
                                         replace=current[0],
                                         samples=session.instrument.sample_choices())
                self._remember(session, info)
                self.log(f"Saved {info.name}")
            elif action == "rename":                    # new name
                if current is None:
                    raise PresetError("Choose a preset to rename first.")
                info = self.presets.rename(current[0], iid, args[0])
                self._current[iid] = (info, current[1])
                self.log(f"Renamed to {info.name}")
            elif action == "duplicate":
                if current is None:
                    raise PresetError("Choose a preset to duplicate first.")
                info = self.presets.duplicate(current[0], iid)
                self._remember(session, info)
                self.log(f"Duplicated as {info.name}")
            elif action == "delete":
                if current is None:
                    raise PresetError("Choose a preset to delete first.")
                self.presets.delete(current[0])
                self._current.pop(iid, None)
                self.log(f"Deleted {current[0].name}")
        except PresetError as exc:
            self.log(str(exc))
        self._presets_for = None                        # re-read the list

    PRESET_CONFIRM_S = 4.0

    def _preset_pad(self, session: PlaySession, index: int, save: bool = False) -> None:
        """A pad on the Presets page recalls that preset (like a recall from the screen).
        With Shift held (`save`): a dark pad saves the current settings as a new user
        preset; a pad holding one of your own presets replaces it, but only on a second
        Shift-tap within a few seconds; factory presets are never overwritten."""
        iid = type(session.instrument).id
        usable = [p for p in self.presets.list(iid) if not p.problem]
        if not save:
            self._preset_armed = None
            if 0 <= index < len(usable):
                self._preset_command(session, "recall", (usable[index].name, usable[index].kind))
            return
        now = session.clock()
        if index >= len(usable):                                # a dark pad: save as new
            self._preset_armed = None
            self._preset_command(session, "save_new", ())
            return
        info = usable[index]
        if info.kind != "user":
            self._preset_armed = None
            self.log(f"{info.name} is a factory preset and stays as it is: Shift-tap a dark pad to save a new one.")
            return
        armed = getattr(self, "_preset_armed", None)
        if armed and armed[0] == (iid, info.name) and now - armed[1] <= self.PRESET_CONFIRM_S:
            self._preset_armed = None
            try:
                new = self.presets.save(iid, info.name, session.instrument_values(), replace=info,
                                        samples=session.instrument.sample_choices())
                self._remember(session, new)
                self.log(f"Replaced {new.name}")
            except PresetError as exc:
                self.log(str(exc))
            self._presets_for = None
        else:
            self._preset_armed = ((iid, info.name), now)
            self.log(f"Shift-tap {info.name} again within {int(self.PRESET_CONFIRM_S)} s to replace it with the current settings.")

    def _preset_slots(self, session: PlaySession) -> tuple:
        iid = type(session.instrument).id
        usable = [p for p in self.presets.list(iid) if not p.problem]
        current = self._current.get(iid)
        here = (current[0].name, current[0].kind) if current else None
        names = [(p.name, p.kind) for p in usable]
        armed = getattr(self, "_preset_armed", None)
        armed_at = -1
        if armed and armed[0][0] == iid and session.clock() - armed[1] <= self.PRESET_CONFIRM_S:
            armed_at = next((i for i, p in enumerate(usable) if p.name == armed[0][1]), -1)
        return tuple(p.kind for p in usable), (names.index(here) if here in names else -1), armed_at

    def _preset_step(self, session: PlaySession, step: int) -> None:
        """A controller button steps through the instrument's presets (2G): factory
        first, then user, wrapping round; it glides like a recall from the screen."""
        iid = type(session.instrument).id
        usable = [p for p in self.presets.list(iid) if not p.problem]
        if not usable:
            self.log("No presets for this instrument yet")
            return
        current = self._current.get(iid)
        names = [(p.name, p.kind) for p in usable]
        here = (current[0].name, current[0].kind) if current else None
        index = names.index(here) + step if here in names else (0 if step > 0 else -1)
        name, kind = names[index % len(names)]
        self._preset_command(session, "recall", (name, kind))

    def _recall(self, session: PlaySession, info, values: dict) -> None:
        session.apply_values(values, self._glide_s)
        iid = type(session.instrument).id
        if info is None:
            self._current.pop(iid, None)
        else:
            self._current[iid] = (info, self._targets(session, values))

    def _remember(self, session: PlaySession, info) -> None:
        self._current[type(session.instrument).id] = (info, session.instrument_values())

    @staticmethod
    def _targets(session: PlaySession, values: dict) -> dict:
        out = {}
        for pid in session.instrument_values():
            p = session.params[pid]
            out[pid] = p._clean(float(values.get(pid, p.default)))
        return out

    def _preset_state(self, session) -> tuple:
        if session is None:
            return (), "", "", False
        iid = type(session.instrument).id
        if self._presets_for != iid:
            self._presets_for = iid
            self._preset_views = tuple(PresetView(p.name, p.kind, p.problem)
                                       for p in self.presets.list(iid))
        current = self._current.get(iid)
        if current is None:
            return self._preset_views, "", "", False
        info, values = current
        modified = not session._glide and any(
            abs(session.params.value(pid) - v) > 1e-6 * max(1.0, abs(v)) for pid, v in values.items())
        return self._preset_views, info.name, info.kind, modified

    @staticmethod
    def _cursor_id(session) -> str:
        if session is None or not session.selector_open:
            return ""
        choices = session.choices[:8]
        return choices[session.nav.cursor].id if 0 <= session.nav.cursor < len(choices) else ""

    def _param_views(self) -> tuple:
        # (an instrument's own Tempo, Key and Scale are the global Parameter: shown under the id asked for)
        return tuple(ParamView(pid, p.name, p.value, p.normalized(), _value_text(p),
                     tuple(p.labels) if getattr(p, "labels", None) else ())
                     for pid, p in ((pid, self.params[pid]) for pid in self.params.ids()))

    MIX_VISUAL_EVERY_S = 0.2        # 5 a second is plenty for a picture
    MIX_VISUAL_SKIP_MS = 150        # a control pass this slow: keep the last summary, do no extra work

    def _mix_visual(self, session, front_visual: dict) -> dict:
        """0.10.50a1 (visualiser): the visual state of every playing instrument, read only, at a low
        rate and skipped when the control loop is already late. Never raises."""
        now = time.monotonic()
        last = getattr(self, "_mixvis", None)
        if session is None:
            return {}
        if last is not None and (now - last[0] < self.MIX_VISUAL_EVERY_S or self._loop_ms > self.MIX_VISUAL_SKIP_MS):
            # between summaries the front instrument's own state is always fresh (it is built anyway), so a
            # fast mover like ORBITAL is not stepped at 5 a second when it is in front
            out = dict(last[1])
            try:
                out[type(session.instrument).id] = front_visual
            except Exception:
                pass
            return out
        out = {}
        try:
            front = type(session.instrument).id
            for inst in session.players():
                iid = type(inst).id
                out[iid] = front_visual if iid == front else dict(inst.visual_state())
        except Exception:
            out = last[1] if last is not None else {}
        self._mixvis = (now, out)
        return out

    def _publish(self, session, midi, engine) -> None:
        presets, preset, preset_kind, modified = self._preset_state(session)
        visual = {}
        if session is not None:
            visual = dict(session.instrument.visual_state())
            self._screen_note = bool(visual.get("screen_note"))
        mix_visual = self._mix_visual(session, visual)
        snap = Snapshot(
            audio=self._audio,
            audio_detail=self._audio_detail,
            audio_buffer=int(self.config["audio"].get("hardware_buffer_size") or 0),
            audio_warning=self._audio_warning,
            audio_lost=self._audio_lost,
            sample_rate=getattr(getattr(engine, "server", None), "sample_rate", None) if engine else None,
            muted=bool(session.engine.muted) if session else False,
            params=self._param_views(),
            input_levels=tuple(getattr(engine, "input_levels", (0.0, 0.0))) if engine else (0.0, 0.0),
            output_levels=tuple(getattr(engine, "output_levels", (0.0, 0.0))) if engine else (0.0, 0.0),
            instrument=self.instrument_cls.name,
            instrument_id=self.instrument_cls.id,
            instruments=self._instrument_views,
            selector_open=bool(session.selector_open) if session else False,
            page=session.nav.page if session else None,
            page_serial=session.nav.serial if session else 0,
            nav_cursor=self._cursor_id(session),
            nav_view=session.nav.view if session else "picture",
            nav_tab=session.nav.tab if session else "",
            nav_control=session.nav_control_id() if session and session.nav.view == "controls" else "",
            nav_grab=bool(session.nav.grab) if session else False,
            nav_sample=session.nav_sample_rel() if session else "",
            nav_slot=session.nav.sample if session else 0,
            sample_grid=self._grid_views(),
            trim=self.trimmer.view(),
            sample_slots=tuple((slot, label, session.instrument.sample_choices().get(slot, ""))
                               for slot, label in session.instrument.sample_slots.items())
            if session else (),
            sample_focus=session.instrument.sample_focus() if session else "",
            sample_in_use=tuple(slot for slot in session.instrument.sample_slots
                                if session.instrument.sample_slot_in_use(slot)) if session else (),
            control_groups=session.instrument.control_groups() if session else (),
            switching=bool(session.switching) if session else False,
            presets=presets, preset=preset, preset_kind=preset_kind, preset_modified=modified,
            visual=visual,
            mix_visual=mix_visual,
            controllers=tuple(sorted({c.driver.name for c in midi.connections.values()})),
            expected=tuple(p["name"] for p in midi.profiles if not p.get("optional")),
            midi_error=midi.error or "",
            voices=session.instrument.sounding if session else 0,
            voices_word=session.instrument.sounding_word if session else "voice",
            adjusting=session.adjusting() if session else (),
            screen_note=self._screen_note,
            bed=type(session.bed).name if session and session.bed is not None else "",
            bed_id=type(session.bed).id if session and session.bed is not None else "",
            mix=session.mix_views() if session else (),
            messages=tuple(self._messages),
            connect_status=((session.relationships.status_text() + " " + session.weather.status_text(
                float(session.params["weather.intensity"].value) if "weather.intensity" in session.params else 0.5)
                + " " + session.climate_readout() + " " + session.memory_status()).strip()) if session else "",
            dsp_avg=float(getattr(engine, "dsp_avg", 0.0)) if engine else 0.0,
            dsp_limit=PLAYERS_MAX_DSP,
            dsp_peak=float(getattr(engine, "dsp_peak", 0.0)) if engine else 0.0,
            late_messages=int(getattr(getattr(engine, "server", None), "late_messages", 0)) if engine else 0,
            loop_ms=self._loop_ms,
            internal_errors=self._errors,
            diag_lines=tuple(self.diag.summary_lines()),
            diag_path=str(self.diag.path or ""),
            diag_problem=self.diag.write_problem,
            last_error=(f"{self._last_error} at {self._last_where}" if self._last_error else ""),
            synths=int(getattr(engine, "synth_count", 0)) if engine else 0,
            memory_mb=_peak_memory_mb(),
            samples=self.samples.view(),
            audition=self.audition.view(),
            audition_db=self.audition.level_db,
            recording=self.recorder.view(),
            master_rec=self.master_recorder.view(),
            scenes=self._scene_view(), scene_now=self._scene_now,
            scene_busy=bool(self.scene_player and self.scene_player.busy),
            scene_keep_alive=self.scene_keep_alive,
            record_stems=self.record_stems,
            input_mode=self.input_mode,
            importing=self.importer.busy,
            inputs=self._inputs, input_choice=self.input_choice,
            input_now=self._input_now if self.engine is not None else "",
            outputs=self._outputs, output_choice=self.output_choice,
            output_now=self._output_now if self.engine is not None else "",
        )
        with self._snapshot_lock:
            self._snapshot = snap


def sample_library(config: dict) -> SampleLibrary:
    """The sample library as configured (SL-A): the user's folders, then BIOME's demo
    folder. BIOME_SAMPLES replaces the first folder (tests, or trying another folder)."""
    s = config.get("samples", {})
    folders = [str(f) for f in s.get("folders", [])]
    override = os.environ.get("BIOME_SAMPLES")
    if override:
        folders = [override] + folders[1:]
    pairs = [(f, "user") for f in folders]
    demo = s.get("demo_folder")
    if demo:
        demo_path = Path(demo).expanduser()
        if not demo_path.is_absolute():
            demo_path = CONFIG_DIR.parent / demo_path
        pairs.append((str(demo_path), "demo"))
    index = user_settings_path(config.get("platform", "macos")).parent / "sample-index.json"
    return SampleLibrary(pairs, index, s.get("memory_mb", 256), s.get("max_files", 5000),
                         s.get("max_depth", 6))


def _peak_memory_mb() -> float:
    try:
        import resource
        import sys
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return rss / (1024 * 1024) if sys.platform == "darwin" else rss / 1024
    except (ImportError, OSError, ValueError):
        return 0.0


class _SilentEngine:
    """Stands in when the audio server is not running, so controllers and the window
    still work (and show that audio is off) instead of failing."""

    def __init__(self, muted: bool = False):
        self.muted = muted
        self._next = 0

    def note_on(self, params):
        self._next += 1
        return self._next

    def note_set(self, node, params):
        pass

    def note_off(self, node, release):
        pass

    def note_kill(self, node):
        pass

    def synth_on(self, synthdef, params, at=0.0):
        self._next += 1
        return self._next

    def synth_set(self, node, params):
        pass

    def synth_release(self, node, release):
        pass

    def synth_kill(self, node, fade_s=0.25):
        pass

    def set_mute(self, muted):
        self.muted = muted

    def set_master_db(self, db):
        return db

    def set_effects(self, values):
        pass

    def set_input(self, gain_db, dry_db):
        pass
