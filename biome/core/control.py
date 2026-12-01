"""The control thread (ARCHITECTURE.md AD-3), shared by the window and `play`.

One thread owns the audio engine, the MIDI controllers and the play session. Anything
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

from ..config import find_scsynth
from ..engine.engine import AudioEngine
from ..engine.server import ScsynthServer, ServerError
from ..hal.midi import MidiManager
from .parameters import stage0_parameters
from .session import PlaySession, load_mapping


@dataclass(frozen=True)
class ParamView:
    id: str
    name: str
    value: float
    position: float     # 0-1
    text: str           # value with unit, e.g. "1200 Hz"


@dataclass(frozen=True)
class Snapshot:
    audio: str = "starting"            # starting, running, failed, stopped
    audio_detail: str = ""
    sample_rate: float | None = None
    muted: bool = False
    params: tuple = ()                 # ParamView, in registry order
    input_levels: tuple = (0.0, 0.0)
    output_levels: tuple = (0.0, 0.0)
    controllers: tuple = ()            # names of connected controllers
    expected: tuple = ()               # names of the controllers BIOME looks for
    midi_error: str = ""
    voices: int = 0
    screen_note: bool = False
    messages: tuple = field(default=())   # recent status lines, newest last


def _value_text(p) -> str:
    v = p.value
    text = f"{v:.0f}" if abs(v) >= 100 or p.step else f"{v:.3g}"
    return f"{text} {p.unit}".strip()


class ControlThread:
    def __init__(self, config: dict, device: str | None = None, engine=None, midi=None,
                 snapshot_hz: float = 30.0, log=None):
        self.config = config
        self.device = device
        self._engine = engine        # tests may pass fakes; otherwise built in the thread
        self._midi = midi
        self.mapping = load_mapping()
        self.params = stage0_parameters(config["audio"]["initial_master_db"])
        self.session: PlaySession | None = None
        self._commands: queue.Queue = queue.Queue()
        self._snapshot = Snapshot(params=self._param_views())
        self._snapshot_lock = threading.Lock()
        self._snapshot_interval = 1.0 / snapshot_hz
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._messages: list[str] = []
        self._log_extra = log
        self._audio = "starting"
        self._audio_detail = ""
        self._screen_note = False

    # Public API (any thread) --------------------------------------------------

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, name="biome-control", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 8.0) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout)

    @property
    def alive(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    def command(self, name: str, *args) -> None:
        self._commands.put((name, args))

    def snapshot(self) -> Snapshot:
        with self._snapshot_lock:
            return self._snapshot

    # Control thread -----------------------------------------------------------

    def log(self, text: str) -> None:
        self._messages = (self._messages + [text])[-6:]
        if self._log_extra:
            self._log_extra(text)

    def _start_audio(self):
        if self._engine is not None:
            self._audio = "running"
            return self._engine
        scsynth = find_scsynth(self.config)
        if scsynth is None:
            self._audio, self._audio_detail = "failed", "SuperCollider was not found"
            return None
        engine = AudioEngine(ScsynthServer(scsynth, self.config, self.device), self.config)
        try:
            engine.start()
        except (ServerError, RuntimeError) as exc:
            engine.server.stop()
            self._audio, self._audio_detail = "failed", str(exc).splitlines()[0] if str(exc) else "error"
            self.log(f"Audio did not start: {exc}")
            return None
        self._audio = "running"
        return engine

    def _run(self) -> None:
        engine = self._start_audio()
        midi = self._midi or MidiManager(poll_interval=self.config["midi"]["poll_interval_s"],
                                         log=lambda text: None)
        session = PlaySession(engine or _SilentEngine(), midi, self.params, self.mapping,
                              led_max_rate_hz=self.config["midi"]["led_max_rate_hz"],
                              log=self.log)
        self.session = session
        self._engine = engine
        last_snapshot = 0.0
        try:
            midi.poll(force=True)
            while not self._stop.is_set():
                if engine is not None and hasattr(engine, "server") and not engine.server.running:
                    self._audio, self._audio_detail = "failed", "the audio server stopped unexpectedly"
                    self.log("The audio server stopped unexpectedly.")
                    engine = None
                    session.engine = _SilentEngine(muted=session.engine.muted)
                midi.poll()
                for event in midi.drain():
                    if event.kind in ("connected", "disconnected"):
                        self.log(f"{event.device} {event.kind}")
                    session.handle(event)
                self._apply_commands(session)
                session.tick()
                now = time.monotonic()
                if now - last_snapshot >= self._snapshot_interval:
                    last_snapshot = now
                    self._publish(session, midi, engine)
                time.sleep(0.002)
        finally:
            try:
                session.release_all()
            except Exception:
                pass
            midi.close()
            if engine is not None:
                engine.stop()
            self._audio = "stopped"
            self._publish(session, midi, None)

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
                    session.screen_note(bool(args[0]))
                elif name == "all_off":
                    session.all_off()
            except (KeyError, IndexError, ValueError, TypeError):
                pass   # a malformed request from the GUI never stops the control thread

    def _param_views(self) -> tuple:
        return tuple(ParamView(p.id, p.name, p.value, p.normalized(), _value_text(p))
                     for p in (self.params[pid] for pid in self.params.ids()))

    def _publish(self, session, midi, engine) -> None:
        if session is not None:
            self._screen_note = session.screen_note_on
        snap = Snapshot(
            audio=self._audio,
            audio_detail=self._audio_detail,
            sample_rate=getattr(getattr(engine, "server", None), "sample_rate", None) if engine else None,
            muted=bool(session.engine.muted) if session else False,
            params=self._param_views(),
            input_levels=tuple(getattr(engine, "input_levels", (0.0, 0.0))) if engine else (0.0, 0.0),
            output_levels=tuple(getattr(engine, "output_levels", (0.0, 0.0))) if engine else (0.0, 0.0),
            controllers=tuple(sorted({c.driver.name for c in midi.connections.values()})),
            expected=tuple(p["name"] for p in midi.profiles if not p.get("optional")),
            midi_error=midi.error or "",
            voices=len(session.voices) if session else 0,
            screen_note=self._screen_note,
            messages=tuple(self._messages),
        )
        with self._snapshot_lock:
            self._snapshot = snap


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

    def set_mute(self, muted):
        self.muted = muted

    def set_master_db(self, db):
        return db
