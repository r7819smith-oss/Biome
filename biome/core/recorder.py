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

- `FileEditor` renames a sound or moves it to the Trash (SL-D follow-up).

These are the only places BIOME writes into the sample folder. Both belong to the
control thread; the importer's worker hands its result back through `poll()`.
"""

from __future__ import annotations

import math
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
    def __init__(self, folder: Path | None, log=None, on_saved=None, monitoring=None, *,
                 source: str = "input", buffer: int = RECORD_BUFFER, subfolder: str = RECORDED,
                 prefix: str = "Recording", what: str = "line in",
                 max_minutes: float = MAX_MINUTES):
        # GIG-A: the same recorder also takes BIOME's own output (source "master"), with
        # its own buffer, folder and name.
        self.source, self.buffer, self.prefix, self.what = source, buffer, prefix, what
        self.max_minutes = max_minutes
        self.subfolder = subfolder
        self.folder = (Path(folder).expanduser() / subfolder if subfolder else Path(folder).expanduser()) \
            if folder else None
        # True if line in can be heard (dry monitoring up); else a reminder on start
        # (Roy, 2026-12-03). Not switched on by itself: a microphone could feed back.
        self.monitoring = monitoring or (lambda: True)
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

    def start(self, path: Path | None = None) -> bool:
        """`path`: a file to write instead of the next free name in the folder (a stem take)."""
        if self.recording:
            return True
        if self.engine is None:
            self.log("Cannot record: the audio server is not running.")
            return False
        if self.folder is None:
            self.log(f"Cannot record: no folder is set for {self.what}.")
            return False
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            self.log(f"Cannot record: the folder {self.folder} cannot be made ({exc.strerror}).")
            return False
        if _free_mb(self.folder) < MIN_FREE_MB:
            self.log(f"Cannot record: less than {MIN_FREE_MB:.0f} MB free on the disk.")
            return False
        self.path = Path(path) if path else free_name(self.folder, time.strftime(f"{self.prefix} %Y-%m-%d %H-%M-%S.wav"))
        self.node = self.engine.record_start(self.buffer, str(self.path), source=self.source)
        self.started = time.monotonic()
        self.log(f"Recording {self.what} to {self.subfolder or self.folder.name}/{self.path.name}.")
        if self.source == "input" and not self.monitoring():
            self.log("Dry monitoring is off, so you will not hear line in while it records "
                     "(turn it up on the System page).")
        return True

    def stop(self, reason: str = "") -> None:
        if not self.recording:
            return
        self.engine.record_stop(self.node, self.buffer)
        seconds = self.seconds()
        self.node, self.closing = None, self.path
        m, s = divmod(int(seconds), 60)
        self.log(f"Recording stopped{reason}: {self.path.name} ({m}:{s:02d}).")

    def tick(self) -> None:
        if self.recording:
            if self.seconds() >= self.max_minutes * 60:
                self.stop(f" after {self.max_minutes:.0f} minutes, the most in one take")
            elif int(self.seconds()) % 10 == 0 and _free_mb(self.folder) < MIN_FREE_MB / 2:
                self.stop(", the disk is nearly full")

    def on_event(self, event) -> bool:
        """An engine event; True if it was the recorder's. The file is complete once
        /b_close is done."""
        ours = len(event) >= 3 and (event[2] == self.buffer or (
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
                    self.engine.record_stop(self.node, self.buffer)   # tidy the server side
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


# Rename and delete (SL-D follow-up; Roy, 2026-12-03: "you should be able to delete and
# rename samples", for all of his own sounds). Delete moves the file to the Trash
# (biome/hal/trash.py), never erases it. Demo sounds cannot be changed.

MAX_NAME = 120


def check_name(text: str) -> str:
    """A new sound name as typed (without the extension), or ValueError saying why."""
    name = " ".join(str(text).split())
    if not name:
        raise ValueError("the name is empty")
    if any(c in name for c in '/\\:') or name.startswith("."):
        raise ValueError("a name cannot contain / \\ : or start with a dot")
    if len(name) > MAX_NAME:
        raise ValueError(f"the name is longer than {MAX_NAME} characters")
    return name


class FileEditor:
    """Renames sounds and moves them to the Trash, on a worker thread (Finder can take a
    moment); `poll()` reports the result on the control thread."""

    def __init__(self, log=None, on_done=None, trash=None):
        from ..hal.trash import move_to_trash
        self.log = log or (lambda text: None)
        self.on_done = on_done or (lambda: None)
        self.trash = trash or move_to_trash
        self.busy = False
        self._results: queue.Queue = queue.Queue()

    def rename(self, path: Path, new_name: str) -> bool:
        path = Path(path)
        try:
            name = check_name(new_name)
        except ValueError as exc:
            self.log(f"Cannot rename {path.stem}: {exc}.")
            return False
        dest = path.with_name(name + path.suffix)
        if dest == path:
            return False
        if dest.exists() and dest.name.lower() != path.name.lower():
            self.log(f"Cannot rename {path.stem}: {dest.name} is already there.")
            return False
        return self._run(self._rename, path, dest)

    def delete(self, path: Path) -> bool:
        return self._run(self._delete, Path(path))

    def _run(self, job, *args) -> bool:
        if self.busy:
            self.log("Still busy with the last file; try again in a moment.")
            return False
        self.busy = True
        threading.Thread(target=job, args=args, name="biome-files", daemon=True).start()
        return True

    def _rename(self, path: Path, dest: Path) -> None:
        # Worker thread.
        try:
            if path.name.lower() == dest.name.lower():       # case only: macOS needs a step
                step = free_name(path.parent, path.stem + " renaming" + path.suffix)
                path.rename(step)
                step.rename(dest)
            else:
                path.rename(dest)
            self._results.put(f"Renamed {path.stem} to {dest.stem}.")
        except OSError as exc:
            self._results.put(f"Cannot rename {path.stem}: {exc.strerror or exc}.")

    def _delete(self, path: Path) -> None:
        # Worker thread.
        from ..hal.trash import TrashError
        try:
            self.trash(path)
            self._results.put(f"Moved {path.name} to the Trash.")
        except TrashError as exc:
            self._results.put(f"Cannot delete {path.stem}: {exc}.")

    def poll(self) -> None:
        try:
            line = self._results.get_nowait()
        except queue.Empty:
            return
        self.busy = False
        self.log(line)
        self.on_done()


# Stem recording (0.12.20a1; Roy approved 2026-12-28) -----------------------------------------

STEM_BUFFERS_BY_ID = {"mycelium": 900, "sediment": 901, "orbital": 902, "resonance": 903, "prism": 904}
MASTER_MINUTES = 120.0
STEM_NAMES = {"mycelium": "MYCELIUM", "sediment": "SEDIMENT", "orbital": "ORBITAL",
              "resonance": "RESONANCE", "prism": "PRISM"}
STEM_SILENT = 10 ** (-70 / 20)      # a stem that never rose above -70 dBFS is deleted at the end
STEM_MIN_FREE_MB = 8000.0           # stems start only with room for about an hour of all five
STEM_STOP_FREE_MB = 2000.0          # and the take stops, stems and master together, below this


def _dbfs(peak: float) -> str:
    return "silent" if peak <= 1e-6 else f"{20 * math.log10(peak):.1f} dBFS"


class StemTake:
    """One take of per-instrument stems beside the master recording. One folder holds
    Master.wav and a WAV per instrument (24-bit stereo, before the mixer level, mute and solo,
    before the shared reverb and delay and before the safety limiter). The audio server writes
    every file (DiskOut, as AD-34 and AD-53), all from the same moment, so they line up. When
    the take ends, a stem that stayed silent is deleted and take.txt says what is left.
    Owned by the control thread."""

    def __init__(self, master: Recorder, log=None):
        self.master = master
        self.log = log or (lambda text: None)
        self.engine = None
        self.ids = tuple(STEM_BUFFERS_BY_ID)
        self.recorders: dict[str, Recorder] = {}
        self.folder: Path | None = None
        self.active = False
        self.started = ""
        self.peaks: dict[str, float] = {}
        self._pending: set = set()        # stems whose file is not yet closed

    def attach(self, engine) -> None:
        self.engine = engine if hasattr(engine, "stems_begin") else None

    def _make(self, stem_id: str) -> Recorder:
        return Recorder(self.folder, log=None, source=f"stem:{stem_id}",
                        buffer=STEM_BUFFERS_BY_ID[stem_id], subfolder="", prefix=stem_id,
                        what=f"{STEM_NAMES[stem_id]} stem", max_minutes=MASTER_MINUTES,
                        on_saved=lambda path, s=stem_id: self._closed(s))

    def folder_for(self) -> Path | None:
        """A new take folder beside the master recordings, or None if stems cannot be made."""
        if self.engine is None or self.master.folder is None:
            return None
        if _free_mb(self.master.folder) < STEM_MIN_FREE_MB:
            self.log(f"Stems need {STEM_MIN_FREE_MB / 1000:.0f} GB free; recording the master only.")
            return None
        try:
            self.master.folder.mkdir(parents=True, exist_ok=True)
            self.folder = free_name(self.master.folder, time.strftime("BIOME %Y-%m-%d %H-%M-%S"))
            self.folder.mkdir()
        except OSError as exc:
            self.log(f"Cannot make the stems folder ({exc.strerror}); recording the master only.")
            self.folder = None
        return self.folder

    def start(self) -> bool:
        """Start every stem. Call right after the master started in `self.folder`."""
        if self.folder is None or self.engine is None:
            return False
        self.recorders = {s: self._make(s) for s in self.ids}
        self.peaks = {}
        self._pending = set(self.ids)
        self.started = time.strftime("%Y-%m-%d %H:%M:%S")
        self.engine.stems_begin()          # the buses fill first, so no stem misses the first moment
        for stem_id, rec in self.recorders.items():
            rec.attach(self.engine)
            if not rec.start(self.folder / f"{STEM_NAMES[stem_id]}.wav"):
                self._pending.discard(stem_id)
        self.active = True
        self.log(f"Recording stems to {self.folder.name}/ (one file per instrument, before the mixer and effects).")
        return True

    def on_event(self, event) -> bool:
        return any([rec.on_event(event) for rec in self.recorders.values()]) if self.recorders else False

    def tick(self) -> None:
        if not self.active:
            return
        if not self.master.recording:               # the master ended (a button, a limit, a failure)
            self.stop()
        elif _free_mb(self.folder) < STEM_STOP_FREE_MB:
            self.master.stop(", the disk is nearly full")
            self.stop()

    def stop(self) -> None:
        if not self.active:
            return
        self.active = False
        for rec in self.recorders.values():
            rec.stop()
        # the last peak reports come in while the files close; read them then
        if self.engine is not None:
            self.engine.stems_end()

    def _closed(self, stem_id: str) -> None:
        self._pending.discard(stem_id)
        if not self._pending and not self.active:
            self._finish()

    def tidy(self) -> None:
        """Called each pass: finishes the take once every file is closed."""
        if self.recorders and not self.active and not self._pending:
            self._finish()

    def _finish(self) -> None:
        recorders, self.recorders = self.recorders, {}
        peaks = getattr(self.engine, "stem_peaks", {}) if self.engine is not None else {}
        lines, kept, clipped = [], [], []
        for number, stem_id in enumerate(self.ids):
            peak = float(peaks.get(number, 0.0))
            path = self.folder / f"{STEM_NAMES[stem_id]}.wav"
            if peak < STEM_SILENT:
                try:
                    path.unlink(missing_ok=True)
                except OSError:
                    pass
                lines.append(f"{STEM_NAMES[stem_id]}: not played (file removed)")
                continue
            kept.append(STEM_NAMES[stem_id])
            lines.append(f"{STEM_NAMES[stem_id]}: highest level {_dbfs(peak)}")
            if peak >= 0.999:
                clipped.append(STEM_NAMES[stem_id])
        try:
            (self.folder / "take.txt").write_text(
                f"BIOME stems, started {self.started}\n"
                "Master.wav is what you heard (after the mixer, effects and safety limiter).\n"
                "Each stem is one instrument, 24-bit stereo, timed from the same start,\n"
                "recorded before the mixer level, mute and solo, and before the shared reverb and delay.\n"
                "Stems are also taken before the safety limiter, so their sum is not the master.\n\n"
                + "\n".join(lines) + "\n", encoding="utf-8")
        except OSError:
            pass
        said = ", ".join(kept) if kept else "no instrument played"
        self.log(f"Stems saved in {self.folder.name}/: {said}.")
        for name in clipped:
            self.log(f"{name} stem reached full scale and may be clipped: turn it down at the source next time.")
        self.folder = None
