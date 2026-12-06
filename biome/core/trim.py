"""Trimming a sound's start and end (SP-C; Roy, 2026-12-05: "a way to slightly edit the
samples ... adjustments to start and end points ... clicking Fixed length and then that
opening the wave as a set of boxes ... play it in loop and use the boxes as a timeline").

- `overview()` reads a WAV or AIFF file's loudness as 64 boxes, on a worker thread (it
  only reads: a few short stretches of each box, enough to see where the sound is).
- `Trimmer` (control thread) loads the sound whole into the audio server, loops the part
  between start and end with biome_trim_loop1/2 while the ends move, and saves the part
  as a new WAV with the server's own /b_write: Python never handles the audio.
  The original file is never changed.
"""

from __future__ import annotations

import queue
import struct
import threading
import time
from pathlib import Path

from .samples import SampleError, _chunks

BOXES = 64
FINE = 8                       # ◄ ► move a point by 1/8 of a box
MIN_REGION = 1 / (BOXES * FINE)
MAX_SECONDS = 300.0            # longer sounds are not loaded whole for trimming
TRIM_DB = -12.0                # loop level, as the audition's default
RELEASE_S = 0.1
SAVE_TIMEOUT_S = 15.0
FOLDER = "Trimmed"             # under the user's sample folder
CHUNKS_PER_BOX = 16
CHUNK_FRAMES = 256


# Reading the loudness -----------------------------------------------------------------

def _layout(path: Path) -> dict:
    """Where a file's sample data starts, and how to read it."""
    size = path.stat().st_size
    with path.open("rb") as f:
        head = f.read(12)
        if head[:4] == b"RIFF" and head[8:12] == b"WAVE":
            fmt = None
            for cid, csize, offset in _chunks(f, "<I", size):
                f.seek(offset)
                if cid == b"fmt ":
                    data = f.read(min(csize, 64))
                    tag, channels, _, _, block, bits = struct.unpack("<HHIIHH", data[:16])
                    if tag == 0xFFFE and len(data) >= 26:
                        tag = struct.unpack("<H", data[24:26])[0]
                    fmt = dict(channels=channels, width=block // max(1, channels),
                               float=tag == 3, little=True, unsigned8=True,
                               supported=tag in (1, 3))
                elif cid == b"data" and fmt is not None:
                    frames = min(csize, size - offset) // max(1, fmt["width"] * fmt["channels"])
                    return {**fmt, "offset": offset, "frames": frames}
        elif head[:4] == b"FORM" and head[8:12] in (b"AIFF", b"AIFC"):
            comm = None
            for cid, csize, offset in _chunks(f, ">I", size):
                f.seek(offset)
                if cid == b"COMM":
                    data = f.read(min(csize, 64))
                    channels, frames, bits = struct.unpack(">hIh", data[:8])
                    kind = data[18:22] if head[8:12] == b"AIFC" else b"NONE"
                    little = kind == b"sowt"
                    is_float = kind in (b"fl32", b"FL32", b"fl64", b"FL64")
                    comm = dict(channels=channels, frames=frames, width=(bits + 7) // 8,
                                float=is_float, little=little, unsigned8=False,
                                supported=kind in (b"NONE", b"twos", b"sowt", b"in24",
                                                   b"in32", b"fl32", b"FL32", b"fl64",
                                                   b"FL64", b"raw "))
                elif cid == b"SSND" and comm is not None:
                    pad = struct.unpack(">I", f.read(4))[0]
                    return {**comm, "offset": offset + 8 + pad}
    raise SampleError("not a WAV or AIFF file this can read")


def _peak(raw: bytes, width: int, is_float: bool, little: bool, unsigned8: bool) -> float:
    """The largest absolute value in raw samples, 0-1."""
    order = "<" if little else ">"
    n = len(raw) // width
    if n == 0:
        return 0.0
    if is_float:
        code = "f" if width == 4 else "d"
        values = struct.unpack(f"{order}{n}{code}", raw[:n * width])
        return min(1.0, max(abs(v) for v in values))
    if width == 1:
        values = [(b - 128) if unsigned8 else (b - 256 if b > 127 else b) for b in raw]
        return max(abs(v) for v in values) / 128.0
    if width == 2:
        values = struct.unpack(f"{order}{n}h", raw[:n * 2])
        return max(abs(v) for v in values) / 32768.0
    if width == 4:
        values = struct.unpack(f"{order}{n}i", raw[:n * 4])
        return max(abs(v) for v in values) / 2147483648.0
    big = 0
    end = "little" if little else "big"
    for k in range(0, n * width, width):
        big = max(big, abs(int.from_bytes(raw[k:k + width], end, signed=True)))
    return big / float(1 << (8 * width - 1))


def overview(path, boxes: int = BOXES) -> tuple:
    """Loudness of each of `boxes` equal parts of the file, 0-1 (the loudest part 1).
    Reads CHUNKS_PER_BOX short stretches of each part, not the whole file."""
    layout = _layout(Path(path))
    if not layout["supported"]:
        return tuple([0.5] * boxes)              # a-law or mu-law: no picture, still usable
    frames, block = layout["frames"], layout["width"] * layout["channels"]
    peaks = []
    with Path(path).open("rb") as f:
        for b in range(boxes):
            lo, hi = frames * b // boxes, frames * (b + 1) // boxes
            peak = 0.0
            span = max(1, hi - lo)
            for c in range(CHUNKS_PER_BOX):
                at = lo + span * c // CHUNKS_PER_BOX
                count = min(CHUNK_FRAMES, max(0, hi - at))
                if count <= 0:
                    continue
                f.seek(layout["offset"] + at * block)
                raw = f.read(count * block)
                peak = max(peak, _peak(raw, layout["width"], layout["float"],
                                       layout["little"], layout["unsigned8"]))
            peaks.append(peak)
    top = max(peaks) if peaks else 0.0
    return tuple(p / top if top > 0 else 0.0 for p in peaks)


def free_name(folder: Path, stem: str) -> Path:
    path = folder / f"{stem}.wav"
    n = 2
    while path.exists():
        path = folder / f"{stem} {n}.wav"
        n += 1
    return path


# The trimmer ----------------------------------------------------------------------------

class Trimmer:
    """One sound at a time, opened from a grid slot. Owned by the control thread."""

    def __init__(self, bank, user_folder, log=None, on_saved=None):
        self.bank = bank
        self.user_folder = Path(user_folder) if user_folder else None
        self.log = log or (lambda text: None)
        self.on_saved = on_saved or (lambda slot, path: None)
        self.slot: int | None = None
        self.sample = None
        self.loaded = None
        self.node: int | None = None
        self.start, self.end = 0.0, 1.0      # 0-1 of the sound
        self.point = "start"                 # which end ◄ ► move
        self.peaks: tuple = ()
        self.saving: tuple | None = None     # (path, time) while the server writes
        self.serial = 0
        self._results: queue.Queue = queue.Queue()
        self._closing: list = []             # (loaded, node, time) fading out
        bank.listeners.append(self._on_event)

    @property
    def active(self) -> bool:
        return self.sample is not None

    def changed(self) -> None:
        self.serial += 1

    # Opening and closing ----------------------------------------------------------------

    def open(self, slot: int, sample) -> bool:
        if self.active:
            self.close()
        if sample is None:
            self.log("Nothing to trim: the slot is empty.")
            return False
        if sample.seconds > MAX_SECONDS:
            self.log(f"{sample.name} is too long to trim here (up to "
                     f"{MAX_SECONDS / 60:.0f} minutes).")
            return False
        loaded = self.bank.acquire(sample, stream=False)
        if loaded is None:
            self.log(f"Cannot trim {sample.name}: {self.bank.problem}.")
            return False
        self.slot, self.sample, self.loaded, self.node = slot, sample, loaded, None
        self.start, self.end, self.point, self.peaks = 0.0, 1.0, "start", ()
        threading.Thread(target=self._read, args=(sample.path,),
                         name="biome-trim", daemon=True).start()
        self.changed()
        self.log(f"Trimming {sample.name}: press a box to move the nearer end there, "
                 "◄ ► to fine-tune, Session saves a trimmed copy, Note cancels.")
        return True

    def _read(self, path) -> None:
        # Worker thread: reads the file only.
        try:
            self._results.put((path, overview(path), ""))
        except (OSError, SampleError, struct.error, ValueError) as exc:
            self._results.put((path, (), str(exc) or exc.__class__.__name__))

    def close(self) -> None:
        """Stop the loop and let the sound go (Note, or after saving)."""
        if not self.active:
            return
        if self.node is not None and self.bank.engine is not None:
            self.bank.engine.sample_release(self.node, RELEASE_S)
        self._closing.append((self.loaded, self.node, time.monotonic()))
        self.slot = self.sample = self.loaded = self.node = None
        self.saving = None
        self.peaks = ()
        self.changed()

    def reset(self) -> None:
        """The audio server was replaced: its players and buffers are gone."""
        self.slot = self.sample = self.loaded = self.node = None
        self.saving, self._closing = None, []
        self.changed()

    # Moving the ends ---------------------------------------------------------------------

    def box(self, index: int, end: bool | None = None) -> None:
        """A box pressed: the nearer end moves there (the start to the box's left edge,
        the end to its right edge). `end` True or False forces which."""
        if not self.active or self.saving:
            return
        left, right = index / BOXES, (index + 1) / BOXES
        if end is None:
            centre = (left + right) / 2
            if right <= self.start:
                end = False
            elif left >= self.end:
                end = True
            else:
                end = abs(centre - self.end) < abs(centre - self.start)
        if end:
            self.set(self.start, right, "end")
        else:
            self.set(left, self.end, "start")

    def nudge(self, steps: int) -> None:
        if not self.active or self.saving:
            return
        d = steps * MIN_REGION
        if self.point == "end":
            self.set(self.start, self.end + d, "end")
        else:
            self.set(self.start + d, self.end, "start")

    def toggle_point(self) -> None:
        if self.active:
            self.point = "end" if self.point == "start" else "start"
            self.changed()

    def set(self, start: float, end: float, point: str | None = None) -> None:
        if not self.active:
            return
        start = max(0.0, min(1.0 - MIN_REGION, float(start)))
        end = max(start + MIN_REGION, min(1.0, float(end)))
        self.start, self.end = start, end
        if point in ("start", "end"):
            self.point = point
        if self.node is not None and self.bank.engine is not None:
            self.bank.engine.sample_set(self.node, self._frames())
        self.changed()

    def _frames(self) -> dict:
        frames = self.sample.frames
        return {"start": round(self.start * frames), "end": round(self.end * frames)}

    def seconds(self) -> tuple:
        s = self.sample.seconds if self.sample else 0.0
        return (self.start * s, self.end * s)

    # Saving --------------------------------------------------------------------------------

    def save(self) -> None:
        if not self.active or self.saving:
            return
        if self.loaded is None or self.loaded.state != "ready" or self.bank.engine is None:
            self.log("Still loading the sound; try again in a moment.")
            return
        if self.user_folder is None:
            self.log("Cannot save: no sample folder is set.")
            return
        if self.start <= 0.0 and self.end >= 1.0:
            self.log("Nothing trimmed yet: move the start or the end first.")
            return
        folder = self.user_folder / FOLDER
        try:
            folder.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            self.log(f"Cannot save: {folder} cannot be made ({exc.strerror}).")
            return
        path = free_name(folder, f"{self.sample.name} trim")
        frames = self._frames()
        fmt = "float" if self.sample.encoding == "float" else "int24"
        self.bank.engine.buffer_write(self.loaded.buf, str(path), fmt,
                                      frames["end"] - frames["start"], frames["start"])
        self.saving = (path, time.monotonic())
        self.changed()
        self.log(f"Saving {path.name}...")

    # Each pass of the control loop ------------------------------------------------------

    def tick(self) -> None:
        while not self._results.empty():
            path, peaks, problem = self._results.get_nowait()
            if self.sample is not None and self.sample.path == path:
                self.peaks = peaks or tuple([0.5] * BOXES)
                self.changed()
                if problem:
                    self.log(f"The sound's picture could not be read ({problem}).")
        loaded = self.loaded
        if loaded is not None and self.node is None and self.bank.engine is not None:
            if loaded.state == "ready":
                self.node = self.bank.engine.sample_on(
                    f"biome_trim_loop{loaded.channels}", loaded.buf,
                    {"amp": 10 ** (TRIM_DB / 20), "release": RELEASE_S, **self._frames()})
            elif loaded.state == "failed":
                self.log(f"Cannot trim {self.sample.name}: {loaded.problem}.")
                self.close()
        if self.saving and time.monotonic() - self.saving[1] > SAVE_TIMEOUT_S:
            self.log("Saving the trimmed sound did not finish; nothing was changed.")
            self.saving = None
            self.changed()
        now = time.monotonic()
        for item in list(self._closing):
            loaded, node, at = item
            if now - at > RELEASE_S + 0.5:      # the loop has faded: the sound can go
                self._closing.remove(item)
                self.bank.release(loaded)

    def _on_event(self, event) -> None:
        if not self.saving or self.loaded is None or len(event) < 3:
            return
        if event[1] == "/b_write" and event[2] in (self.loaded.buf, -1):
            path = self.saving[0]
            slot = self.slot
            if event[0] == "done":
                self.saving = None
                self.log(f"Saved {path.name}; it is now in slot {slot + 1} "
                         f"(the original stays in the sample folder).")
                self.close()
                self.on_saved(slot, path)
            elif event[0] == "fail":
                why = event[3] if len(event) > 3 and event[3] else "the file could not be written"
                self.saving = None
                self.changed()
                self.log(f"Saving the trimmed sound failed: {why}.")

    def view(self) -> tuple:
        """For the snapshot: (slot, name, peaks, start, end, point, seconds, saving)
        or () when not trimming."""
        if not self.active:
            return ()
        return (self.slot, self.sample.name, self.peaks, self.start, self.end, self.point,
                self.sample.seconds, bool(self.saving))
