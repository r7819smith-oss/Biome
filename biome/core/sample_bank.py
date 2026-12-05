"""The shared sample library, part 2: sounds in the audio server (milestone SL-B).

Owned by the control thread (AD-3); nothing here waits for the disk or the server.

- `SampleBank` gives out the audio server's buffer numbers (a fixed range), loads a
  sound whole or prepares it for streaming, counts who uses it, and frees it when the
  last user lets go. It keeps the sample memory account (`MemoryBudget`, SL-A) and
  refuses a load that would pass the limit, saying why.
  - Short sounds are loaded whole (`/b_allocRead`; the first two channels only, or one
    for mono, with `/b_allocReadChannel`).
  - Long sounds (over STREAM_SECONDS, or too big to load whole) are streamed from
    disk: a 131072-frame cue buffer per sound, refilled by the server as it plays.
- `Audition` plays one sound at a time from the library at a low level, through the
  mix bus and so through the master and safety stage like every other sound. Starting
  another sound or stopping fades the current one out first.

Replies from the server arrive as engine events ("done", "fail", "end") that `poll()`
takes in on every pass of the control loop.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from .samples import BYTES_PER_SAMPLE_IN_SERVER, MemoryBudget, SampleInfo

FIRST_BUFFER = 100              # buffer numbers BIOME's samples use: 100-899 of scsynth's
BUFFER_COUNT = 800              # default 1024 (`-b`); below 100 is left for later uses
STREAM_SECONDS = 20.0           # longer sounds are streamed from disk
STREAM_FRAMES = 131072          # must match AudioEngine.STREAM_FRAMES
LOAD_TIMEOUT_S = 10.0           # a load with no reply by then counts as failed
AUDITION_DB = -12.0             # default audition level, dB before the master volume
AUDITION_DB_RANGE = (-30.0, -6.0)   # Roy, SL-B: "a little quiet"; up to 6 dB louder (SL-C)
AUDITION_RELEASE_S = 0.3
END_TIMEOUT_S = 3.0             # a stopped player that does not report its end is freed
REUSE_AFTER_S = 1.0             # a freed buffer number rests this long before reuse, so its
                                # delayed /b_free (AudioEngine.buffer_free) cannot hit a new load


@dataclass
class Loaded:
    """A sound in the audio server."""
    sample: SampleInfo
    buf: int
    channels: int               # channels in the buffer (1 or 2)
    stream: bool
    nbytes: int
    state: str = "loading"      # loading, ready, failed
    problem: str = ""
    users: int = 0
    began: float = field(default_factory=time.monotonic)

    @property
    def key(self) -> tuple:
        return (self.sample.path, self.channels, self.stream)

    @property
    def player(self) -> str:
        return f"biome_sample_{'stream' if self.stream else 'play'}{self.channels}"


class SampleBank:
    def __init__(self, budget: MemoryBudget, on_change=None):
        self.budget = budget
        self.engine = None
        self._on_change = on_change or (lambda: None)
        self._by_key: dict[tuple, Loaded] = {}
        self._by_buf: dict[int, Loaded] = {}
        self._free = list(range(FIRST_BUFFER, FIRST_BUFFER + BUFFER_COUNT))
        self._resting: list = []             # (buffer, time it may be reused)
        self.problem = ""                    # why the last acquire was refused
        self.listeners: list = []            # called with every engine event

    # Engine ------------------------------------------------------------------

    def attach(self, engine) -> None:
        """A new (or no) audio server: everything loaded before is gone with the old one."""
        for loaded in list(self._by_buf.values()):
            loaded.state, loaded.problem = "failed", "the audio server restarted"
            self._forget(loaded)
        self._free += [buf for buf, _ in self._resting]
        self._resting.clear()
        self.engine = engine if hasattr(engine, "buffer_load") else None

    @property
    def ready(self) -> bool:
        return self.engine is not None

    # Loading -----------------------------------------------------------------

    def acquire(self, sample: SampleInfo, mono: bool = False,
                stream: bool | None = None) -> Loaded | None:
        """Load (or share) a sound. Returns None and sets `problem` if it cannot be.
        `stream` None chooses: long sounds and ones too big to load whole stream."""
        self.problem = ""
        if self.engine is None:
            self.problem = "the audio server is not running"
            return None
        if sample.problem:
            self.problem = sample.problem
            return None
        channels = 1 if mono or sample.channels == 1 else 2
        whole = sample.frames * channels * BYTES_PER_SAMPLE_IN_SERVER
        if stream is None:
            stream = sample.seconds > STREAM_SECONDS or not self.budget.fits(whole)
        nbytes = STREAM_FRAMES * channels * BYTES_PER_SAMPLE_IN_SERVER if stream else whole
        key = (sample.path, channels, stream)
        loaded = self._by_key.get(key)
        if loaded is None or loaded.state == "failed":
            if not self._free:
                self.problem = "too many sounds loaded at once"
                return None
            buf = self._free[0]
            if not self.budget.reserve(buf, nbytes):
                limit = self.budget.limit / 1048576
                self.problem = (f"not enough sample memory ({nbytes / 1048576:.0f} MB needed, "
                                f"limit {limit:.0f} MB)")
                return None
            self._free.pop(0)
            loaded = Loaded(sample, buf, channels, stream, nbytes)
            self._by_key[key] = loaded
            self._by_buf[buf] = loaded
            pick = None
            if sample.channels > 2 or channels < sample.channels:
                pick = list(range(channels))           # first one or two channels
            if stream:
                self.engine.buffer_cue(buf, sample.path, channels, pick)
            else:
                self.engine.buffer_load(buf, sample.path, pick)
            self._on_change()
        loaded.users += 1
        return loaded

    def release(self, loaded: Loaded) -> None:
        """One user is done with the sound (its players have ended). The last frees it."""
        if loaded is None or self._by_buf.get(loaded.buf) is not loaded:
            return
        loaded.users = max(0, loaded.users - 1)
        if loaded.users == 0:
            if self.engine is not None and loaded.state != "failed":
                self.engine.buffer_free(loaded.buf, close=loaded.stream)
            self._forget(loaded)

    def _forget(self, loaded: Loaded) -> None:
        self._by_buf.pop(loaded.buf, None)
        if self._by_key.get(loaded.key) is loaded:
            del self._by_key[loaded.key]
        self.budget.release(loaded.buf)
        if loaded.buf not in self._free:
            self._resting.append((loaded.buf, time.monotonic() + REUSE_AFTER_S))
        self._on_change()

    def loaded(self) -> tuple:
        return tuple(self._by_buf.values())

    # Replies -----------------------------------------------------------------

    def poll(self) -> None:
        """Take in the server's replies (control thread)."""
        engine = self.engine
        if engine is not None:
            events = engine.sample_events
            while not events.empty():
                event = events.get()
                for listener in self.listeners:      # the audition, the recorder (SL-D)
                    listener(event)
                if event[0] == "end":
                    continue
                kind, command, buf = event[:3]
                loaded = self._by_buf.get(buf)
                if loaded is None or loaded.state != "loading":
                    continue
                if kind == "fail":
                    loaded.state = "failed"
                    loaded.problem = _short(event[3] if len(event) > 3 else "")
                elif command in ("/b_allocRead", "/b_allocReadChannel", "/b_read",
                                 "/b_readChannel"):
                    loaded.state = "ready"
        now = time.monotonic()
        while self._resting and self._resting[0][1] <= now:
            self._free.append(self._resting.pop(0)[0])
        for loaded in list(self._by_buf.values()):
            if loaded.state == "loading" and now - loaded.began > LOAD_TIMEOUT_S:
                loaded.state, loaded.problem = "failed", "the audio server did not load it in time"


def _short(text: str) -> str:
    text = " ".join(str(text).split())
    if "could not be opened" in text:
        return "the file could not be opened (moved or deleted?)"
    return text[:120] or "the audio server could not read it"


class Audition:
    """Plays one library sound at a time, quietly, so it can be heard before use."""

    def __init__(self, bank: SampleBank, log=None):
        self.bank = bank
        self.log = log or (lambda text: None)
        self.loaded: Loaded | None = None
        self.node: int | None = None
        self.stopping_at: float | None = None
        self._queued: SampleInfo | None = None
        self.level_db = AUDITION_DB
        bank.listeners.append(self._on_event)

    @property
    def amp(self) -> float:
        return 10 ** (self.level_db / 20)

    def set_level(self, db: float) -> float:
        """Audition level in dB (clamped); a sound playing follows it smoothly."""
        low, high = AUDITION_DB_RANGE
        self.level_db = max(low, min(high, float(db)))
        if self.node is not None and self.stopping_at is None and self.bank.engine is not None \
                and hasattr(self.bank.engine, "sample_set"):
            self.bank.engine.sample_set(self.node, {"amp": self.amp})
        return self.level_db

    def will_stream(self, seconds: float) -> bool:
        return seconds > STREAM_SECONDS

    @property
    def state(self) -> str:
        if self.loaded is None:
            return "idle"
        if self.stopping_at is not None:
            return "stopping"
        return "playing" if self.node is not None else "loading"

    def view(self) -> tuple:
        """(state, relative path, how) for the screen."""
        if self.loaded is None:
            return ("idle", "", "")
        how = "streamed from disk" if self.loaded.stream else "loaded"
        return (self.state, self.loaded.sample.rel, how)

    def play(self, sample: SampleInfo) -> None:
        if self.loaded is not None:
            self._queued = sample                 # after the current one has faded
            self.stop()
            return
        loaded = self.bank.acquire(sample)
        if loaded is None:
            self.log(f"Cannot play {sample.rel}: {self.bank.problem}.")
            return
        self.loaded, self.node, self.stopping_at = loaded, None, None

    def reset(self) -> None:
        """The audio server was replaced: its players and buffers are gone already."""
        self.loaded = self.node = self.stopping_at = self._queued = None

    def stop(self) -> None:
        if self.loaded is None:
            self._queued = None
            return
        if self.node is None:                     # still loading: nothing sounds yet
            self._finish()
            return
        if self.stopping_at is None:
            self.stopping_at = time.monotonic()
            if self.bank.engine is not None:
                self.bank.engine.sample_release(self.node, AUDITION_RELEASE_S)

    def tick(self) -> None:
        loaded = self.loaded
        if loaded is None:
            return
        if self.node is None and self.stopping_at is None:
            if loaded.state == "ready" and self.bank.engine is not None:
                rate = 1.0
                if loaded.stream:
                    server = getattr(getattr(self.bank.engine, "server", None), "sample_rate", None)
                    if server and loaded.sample.sample_rate:
                        rate = loaded.sample.sample_rate / float(server)
                self.node = self.bank.engine.sample_on(
                    loaded.player, loaded.buf, {"amp": self.amp, "rate": rate,
                                                "release": AUDITION_RELEASE_S})
            elif loaded.state == "failed":
                self.log(f"Cannot play {loaded.sample.rel}: {loaded.problem}.")
                self._finish()
        elif self.stopping_at is not None and time.monotonic() - self.stopping_at > END_TIMEOUT_S:
            if self.bank.engine is not None and self.node is not None:
                self.bank.engine.sample_kill(self.node)     # it did not report its end
            self._finish()

    def _on_event(self, event) -> None:
        if event[0] == "end" and self.node is not None and event[1] == self.node:
            self._finish()

    def _finish(self) -> None:
        loaded, self.loaded, self.node, self.stopping_at = self.loaded, None, None, None
        if loaded is not None:
            self.bank.release(loaded)
        queued, self._queued = self._queued, None
        if queued is not None:
            self.play(queued)
