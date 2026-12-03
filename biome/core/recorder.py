"""The shared sample library, part 3: new sounds from line in and from the computer
(milestone SL-D; Roy, 2026-12-02: "Recorded from line in or uploaded into the app
from my computer").

- `Recorder` records BIOME's line input (after the input gain) to a new 24-bit stereo
  WAV in `<sample folder>/Recorded`. The audio server writes the file itself (DiskOut,
  AD-34), so no audio passes through Python. It stops by itself at MAX_MINUTES, or
  when the disk is nearly full.
- `Importer` copies WAV and AIFF files chosen on the computer (dropped on the window or
  picked with the Import button) into `<sample folder>/Imported`, on a worker thread.
  The originals are never moved or changed, and nothing is overwritten: a name that is
  taken gets " 2", " 3" and so on.

These are the only places BIOME writes into the sample folder. Both belong to the
control thread; the importer's worker hands its result back through `poll()`.
"""

from __future__ import annotations

import queue
import shutil
import threading
import time
from pathlib import Path

from .samples import AUDIO_EXTENSIONS, SampleError, read_header

RECORD_BUFFER = 99              # below the sample bank's range (100-899)
RECORDED = "Recorded"
IMPORTED = "Imported"
MAX_MINUTES = 30.0              # a recording stops by itself after this
MIN_FREE_MB = 500.0             # refuse to start, or stop, below this much free disk
BYTES_PER_SECOND = 48000 * 2 * 3   # 24-bit stereo at 48 kHz, for the disk check
MAX_IMPORT_FILES = 200


def free_name(folder: Path, name: str) -> Path:
    """`folder/name`, or `name 2`, `name 3`... if that is taken."""
    path = folder / name
    stem, suffix = Path(name).stem, Path(name).suffix
    n = 2
    while path.exists():
        path = folder / f"{stem} {n}{suffix}"
        n += 1
    return path


def _free_mb(folder: Path) -> float:
    try:
        return shutil.disk_usage(folder).free / 1048576
    except OSError:
        return float("inf")         # cannot tell: do not block recording on it


class Recorder:
    def __init__(self, folder: Path | None, log=None, on_saved=None):
        self.folder = Path(folder).expanduser() / RECORDED if folder else None
        self.log = log or (lambda text: None)
        self.on_saved = on_saved or (lambda path: None)
        self.engine = None
        self.node: int | None = None
        self.path: Path | None = None
        self.started = 0.0
        self.closing: Path | None = None     # stopped; waiting for the header to be written

    def attach(self, engine) -> None:
        if self.node is not None:
            self.log(f"Recording stopped: the audio server restarted. {self._name()} may be "
                     "incomplete.")
        self.node, self.closing = None, None
        self.engine = engine if hasattr(engine, "record_start") else None

    @property
    def recording(self) -> bool:
        return self.node is not None

    def seconds(self) -> float:
        return time.monotonic() - self.started if self.recording else 0.0

    def view(self) -> tuple:
        """(recording, seconds, file name) for the screen."""
        return (self.recording, round(self.seconds(), 1), self.path.name if self.path else "")

    def _name(self) -> str:
        return self.path.name if self.path else "the recording"

    def toggle(self) -> None:
        self.stop() if self.recording else self.start()

    def start(self) -> bool:
        if self.recording:
            return True
        if self.engine is None:
            self.log("Cannot record: the audio server is not running.")
            return False
        if self.folder is None:
            self.log("Cannot record: no sample folder is set.")
            return False
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            self.log(f"Cannot record: the folder {self.folder} cannot be made ({exc.strerror}).")
            return False
        if _free_mb(self.folder) < MIN_FREE_MB:
            self.log(f"Cannot record: less than {MIN_FREE_MB:.0f} MB free on the disk.")
            return False
        self.path = free_name(self.folder, time.strftime("Recording %Y-%m-%d %H-%M-%S.wav"))
        self.node = self.engine.record_start(RECORD_BUFFER, str(self.path))
        self.started = time.monotonic()
        self.log(f"Recording line in to {RECORDED}/{self.path.name}.")
        return True

    def stop(self, reason: str = "") -> None:
        if not self.recording:
            return
        self.engine.record_stop(self.node, RECORD_BUFFER)
        seconds = self.seconds()
        self.node, self.closing = None, self.path
        m, s = divmod(int(seconds), 60)
        self.log(f"Recording stopped{reason}: {self.path.name} ({m}:{s:02d}).")

    def tick(self) -> None:
        if self.recording:
            if self.seconds() >= MAX_MINUTES * 60:
                self.stop(f" after {MAX_MINUTES:.0f} minutes, the most in one take")
            elif int(self.seconds()) % 10 == 0 and _free_mb(self.folder) < MIN_FREE_MB / 2:
                self.stop(", the disk is nearly full")

    def on_event(self, event) -> bool:
        """An engine event; True if it was the recorder's. The file is complete once
        /b_close is done."""
        ours = len(event) >= 3 and (event[2] == RECORD_BUFFER or (
            event[0] == "fail" and event[1] == "/b_write" and event[2] == -1
            and self.recording))           # scsynth does not always name the buffer
        if ours:
            if event[0] == "done" and event[1] == "/b_close" and self.closing is not None:
                path, self.closing = self.closing, None
                self.on_saved(path)
            elif event[0] == "fail":
                why = event[3] if len(event) > 3 and event[3] else "the file could not be written"
                if self.recording or self.closing is not None:
                    self.log(f"Recording failed: {why}.")
                if self.recording and self.engine is not None:
                    self.engine.record_stop(self.node, RECORD_BUFFER)   # tidy the server side
                self.node, self.closing = None, None
            return True
        return False


class Importer:
    def __init__(self, folder: Path | None, log=None, on_saved=None):
        self.folder = Path(folder).expanduser() / IMPORTED if folder else None
        self.log = log or (lambda text: None)
        self.on_saved = on_saved or (lambda paths: None)
        self.busy = False
        self._results: queue.Queue = queue.Queue()

    def start(self, paths) -> None:
        if self.folder is None:
            self.log("Cannot import: no sample folder is set.")
            return
        if self.busy:
            self.log("Still copying the last files; try again in a moment.")
            return
        paths = [Path(p) for p in list(paths)[:MAX_IMPORT_FILES]]
        if not paths:
            return
        self.busy = True
        threading.Thread(target=self._copy, args=(paths,), name="biome-import", daemon=True).start()

    def _copy(self, paths) -> None:
        # Worker thread: checks and copies files, touches nothing else.
        copied, skipped = [], []
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            for src in paths:
                if src.is_dir():
                    files = sorted(p for p in src.rglob("*") if p.is_file()
                                   and not p.name.startswith(".")
                                   and p.suffix.lower() in AUDIO_EXTENSIONS)
                else:
                    files = [src]
                for f in files:
                    if f.suffix.lower() not in AUDIO_EXTENSIONS:
                        skipped.append((f.name, "not a WAV or AIFF file"))
                        continue
                    try:
                        read_header(f)
                    except (SampleError, OSError) as exc:
                        skipped.append((f.name, str(exc) if isinstance(exc, SampleError)
                                        else "cannot be read"))
                        continue
                    # Resolve both sides: on macOS /var is really /private/var.
                    if self.folder.resolve() in f.resolve().parents:
                        skipped.append((f.name, "already in the library"))
                        continue
                    dest = free_name(self.folder, f.name)
                    shutil.copy2(f, dest)
                    copied.append(dest)
            self._results.put((copied, skipped, None))
        except OSError as exc:
            self._results.put((copied, skipped, exc))

    def poll(self) -> None:
        try:
            copied, skipped, error = self._results.get_nowait()
        except queue.Empty:
            return
        self.busy = False
        if copied:
            n = len(copied)
            self.log(f"Imported {n} sound{'s' if n != 1 else ''} into {IMPORTED}.")
            self.on_saved(copied)
        if skipped:
            shown = "; ".join(f"{name} ({why})" for name, why in skipped[:3])
            more = f" and {len(skipped) - 3} more" if len(skipped) > 3 else ""
            self.log(f"Not imported: {shown}{more}.")
        if error is not None:
            self.log(f"Importing stopped: {error.strerror or error}.")
        if not copied and not skipped and error is None:
            self.log("Nothing to import.")
