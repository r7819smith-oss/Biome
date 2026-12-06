"""The shared sample library, part 1: the index (milestone SL-A, DESIGN_SPEC.md §5.2).

BIOME finds the sound files in the sample folders and remembers what they are: length,
channels, sample rate and category. It does not load any audio here. Loading happens
later, and only in the audio server, `scsynth` (`/b_allocRead`, SL-B), which reads the
files itself with libsndfile. Python therefore only needs each file's header, which
this module reads directly (no extra package; see ARCHITECTURE.md AD-31).

- Folders: the user's sample folder (`~/Music/BIOME Samples` by default) and BIOME's
  own demo folder (`samples/demo`). A file's category is the first folder under its
  sample folder ("Field recordings/rain.wav" is in "Field recordings"); files directly
  in the sample folder are "Unsorted", and the demo folder is "Demo".
- Scanning runs on a worker thread, so a slow disk never holds up sound, controllers or
  the screen. Its finished result is handed to the control thread, which owns all state
  (AD-3): `SampleLibrary.poll()` is called from the control loop.
- An index file next to the user settings remembers each file's header. A rescan only
  reads headers of files that are new or changed (size or modification time).
- The memory limit for loaded samples is set per platform in `config/*.json`
  (`samples.memory_mb`). `MemoryBudget` keeps the account; SL-B uses it before loading.

Formats (headers read here; the audio itself is read by scsynth's libsndfile):
- WAV: RIFF/WAVE, Microsoft "Multimedia Programming Interface and Data Specifications
  1.0" (1991): chunks `fmt ` and `data`; format tags 1 (PCM), 3 (IEEE float), 6 (A-law),
  7 (mu-law) and 0xFFFE (WAVE_FORMAT_EXTENSIBLE, whose sub-format is the first two bytes
  of its GUID). RF64 (files over 4 GB) is reported as not supported yet.
- AIFF and AIFF-C: Apple "Audio Interchange File Format 1.3" (1989) and the AIFF-C
  draft (1991): chunk `COMM` (channels, sample frames, sample size, sample rate as an
  80-bit IEEE extended number); AIFF-C adds a compression type, of which the
  uncompressed ones (NONE, sowt, twos, fl32, fl64, in24, in32 and their capital forms)
  and ulaw/alaw are accepted.
"""

from __future__ import annotations

import json
import os
import queue
import struct
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

AUDIO_EXTENSIONS = (".wav", ".wave", ".aif", ".aiff", ".aifc")
BYTES_PER_SAMPLE_IN_SERVER = 4          # scsynth keeps buffers as 32-bit floats
INDEX_VERSION = 1
UNSORTED = "Unsorted"
DEMO = "Demo"

WAV_FORMATS = {1: "pcm", 3: "float", 6: "alaw", 7: "ulaw"}
AIFC_FORMATS = {b"NONE": "pcm", b"twos": "pcm", b"sowt": "pcm", b"in24": "pcm",
                b"in32": "pcm", b"fl32": "float", b"FL32": "float", b"fl64": "float",
                b"FL64": "float", b"ulaw": "ulaw", b"ULAW": "ulaw", b"alaw": "alaw",
                b"ALAW": "alaw", b"raw ": "pcm"}


class SampleError(Exception):
    """A file that is not a readable WAV or AIFF; the text says why, for the screen."""


@dataclass(frozen=True)
class SampleInfo:
    path: str                  # absolute path
    rel: str                   # path under its sample folder, with "/" separators
    category: str
    folder: str                # the sample folder it was found in
    frames: int = 0
    channels: int = 0
    sample_rate: float = 0.0
    bits: int = 0
    encoding: str = ""         # pcm, float, ulaw, alaw
    size: int = 0              # file size in bytes
    mtime_ns: int = 0
    problem: str = ""          # why it cannot be used, else ""

    @property
    def name(self) -> str:
        return Path(self.rel).stem

    @property
    def seconds(self) -> float:
        return self.frames / self.sample_rate if self.sample_rate else 0.0

    def server_bytes(self, mono: bool = False) -> int:
        """Memory it takes when loaded whole into scsynth (one channel if mono)."""
        return self.frames * (1 if mono else self.channels) * BYTES_PER_SAMPLE_IN_SERVER


# Headers ---------------------------------------------------------------------------

def _extended(b: bytes) -> float:
    """An 80-bit IEEE 754 extended number (AIFF sample rate)."""
    exponent = ((b[0] & 0x7F) << 8) | b[1]
    mantissa = int.from_bytes(b[2:10], "big")
    if exponent == 0 and mantissa == 0:
        return 0.0
    value = mantissa * 2.0 ** (exponent - 16383 - 63)
    return -value if b[0] & 0x80 else value


def _chunks(f, size_format: str, end: int):
    """Yield (id, size, data offset) for each chunk until `end`; chunks are padded to
    an even length in both formats."""
    pos = f.tell()
    while pos + 8 <= end:
        f.seek(pos)
        head = f.read(8)
        if len(head) < 8:
            return
        cid, size = head[:4], struct.unpack(size_format, head[4:])[0]
        yield cid, size, pos + 8
        pos += 8 + size + (size & 1)


def _check(info: dict) -> dict:
    if not 1 <= info["channels"] <= 32:
        raise SampleError(f"{info['channels']} channels")
    if not 1000 <= info["sample_rate"] <= 768000:
        raise SampleError(f"sample rate {info['sample_rate']:.0f} Hz")
    if info["frames"] <= 0:
        raise SampleError("no sound in the file")
    return info


def _read_wav(f, file_size: int) -> dict:
    fmt = None
    for cid, size, offset in _chunks(f, "<I", file_size):
        f.seek(offset)
        if cid == b"fmt ":
            data = f.read(min(size, 64))
            if len(data) < 16:
                raise SampleError("damaged WAV header")
            tag, channels, rate, _, block, bits = struct.unpack("<HHIIHH", data[:16])
            if tag == 0xFFFE and len(data) >= 26:
                tag = struct.unpack("<H", data[24:26])[0]
            if tag not in WAV_FORMATS:
                raise SampleError(f"compressed WAV (format {tag}), not supported")
            fmt = dict(channels=channels, sample_rate=float(rate), bits=bits,
                       encoding=WAV_FORMATS[tag], block=block)
        elif cid == b"data":
            if fmt is None:
                raise SampleError("damaged WAV header")
            # A recorder that stopped early can leave the size too large (0xFFFFFFFF):
            # use what is there, as the audio server does. A size of 0 means no sound
            # for the server too, so it stays 0 (checked on scsynth 3.13, SL-A).
            size = min(size, max(0, file_size - offset))
            if fmt["block"] <= 0:
                raise SampleError("damaged WAV header")
            fmt["frames"] = size // fmt.pop("block")
            return _check(fmt)
    raise SampleError("no sound data found")


def _read_aiff(f, file_size: int, compressed: bool) -> dict:
    info = None
    for cid, size, offset in _chunks(f, ">I", file_size):
        f.seek(offset)
        if cid == b"COMM":
            data = f.read(min(size, 64))
            if len(data) < 18:
                raise SampleError("damaged AIFF header")
            channels, frames, bits = struct.unpack(">hIh", data[:8])
            encoding = "pcm"
            if compressed:
                kind = data[18:22]
                if kind not in AIFC_FORMATS:
                    raise SampleError(f"compressed AIFF ({kind.decode('latin-1').strip()}), "
                                      "not supported")
                encoding = AIFC_FORMATS[kind]
            info = dict(channels=channels, frames=frames, bits=bits,
                        sample_rate=_extended(data[8:18]), encoding=encoding)
        elif cid == b"SSND" and info is not None:
            return _check(info)
    if info is not None:
        return _check(info)
    raise SampleError("damaged AIFF header")


def read_header(path: Path) -> dict:
    """Frames, channels, sample rate, bits and encoding of a WAV or AIFF file."""
    path = Path(path)
    size = path.stat().st_size
    with path.open("rb") as f:
        head = f.read(12)
        if len(head) < 12:
            raise SampleError("too short to be a sound file")
        if head[:4] == b"RIFF" and head[8:12] == b"WAVE":
            riff = struct.unpack("<I", head[4:8])[0]
            # A RIFF size left at 0 by a recorder: the server reads on; so do we.
            return _read_wav(f, min(size, 8 + riff) if riff >= 4 else size)
        if head[:4] == b"RF64":
            raise SampleError("very large WAV (RF64), not supported yet")
        if head[:4] == b"FORM" and head[8:12] in (b"AIFF", b"AIFC"):
            return _read_aiff(f, min(size, 8 + struct.unpack(">I", head[4:8])[0]),
                              head[8:12] == b"AIFC")
    raise SampleError("not a WAV or AIFF file")


# Scanning --------------------------------------------------------------------------

@dataclass(frozen=True)
class FolderStatus:
    path: str
    kind: str          # "user" or "demo"
    found: bool        # the folder exists
    files: int = 0     # sound files found in it


@dataclass(frozen=True)
class ScanResult:
    samples: tuple = ()          # SampleInfo, usable and not, sorted by category then name
    folders: tuple = ()          # FolderStatus
    read: int = 0                # headers read this time (the rest came from the index)
    truncated: bool = False      # stopped at max_files
    seconds: float = 0.0


def _category(rel_parts: tuple, kind: str) -> str:
    if kind == "demo":
        return DEMO
    return rel_parts[0] if len(rel_parts) > 1 else UNSORTED


def scan_folders(folders, index: dict | None = None, max_files: int = 5000,
                 max_depth: int = 6) -> ScanResult:
    """Walk the sample folders and describe every WAV and AIFF file in them.

    `folders` is a list of (path, kind). `index` maps absolute paths to earlier entries
    (as `index_entry` writes them); unchanged files are taken from it unread. Hidden
    files and folders (names starting with ".", including macOS "._" files) are skipped,
    links to folders are not followed, and nothing is ever written to the folders."""
    began = time.monotonic()
    index = index or {}
    samples, statuses = [], []
    read = 0
    truncated = False
    for folder, kind in folders:
        root = Path(folder).expanduser()
        if not root.is_dir():
            statuses.append(FolderStatus(str(root), kind, False))
            continue
        count = 0
        for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
            depth = len(Path(dirpath).relative_to(root).parts)
            dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
            if depth >= max_depth:
                dirnames[:] = []
            for name in sorted(filenames):
                if name.startswith(".") or not name.lower().endswith(AUDIO_EXTENSIONS):
                    continue
                if len(samples) >= max_files:
                    truncated = True
                    break
                path = Path(dirpath) / name
                rel_parts = path.relative_to(root).parts
                rel = "/".join(rel_parts)
                base = dict(path=str(path), rel=rel, category=_category(rel_parts, kind),
                            folder=str(root))
                try:
                    st = path.stat()
                except OSError as exc:
                    samples.append(SampleInfo(**base, problem=f"cannot be opened ({exc.strerror})"))
                    continue
                base.update(size=st.st_size, mtime_ns=st.st_mtime_ns)
                old = index.get(str(path))
                if old and old.get("size") == st.st_size and old.get("mtime_ns") == st.st_mtime_ns:
                    header = {k: old.get(k) for k in
                              ("frames", "channels", "sample_rate", "bits", "encoding", "problem")}
                    samples.append(SampleInfo(**base, **{k: v for k, v in header.items()
                                                         if v is not None}))
                    count += 1
                    continue
                read += 1
                try:
                    header = read_header(path)
                    samples.append(SampleInfo(**base, **header))
                except SampleError as exc:
                    samples.append(SampleInfo(**base, problem=str(exc)))
                except OSError as exc:
                    samples.append(SampleInfo(**base, problem=f"cannot be read ({exc.strerror})"))
                count += 1
            if truncated:
                break
        statuses.append(FolderStatus(str(root), kind, True, count))
        if truncated:
            break
    samples.sort(key=lambda s: (s.category == DEMO, s.category.lower(), s.rel.lower()))
    return ScanResult(tuple(samples), tuple(statuses), read, truncated,
                      time.monotonic() - began)


def index_entry(s: SampleInfo) -> dict:
    return {"size": s.size, "mtime_ns": s.mtime_ns, "frames": s.frames,
            "channels": s.channels, "sample_rate": s.sample_rate, "bits": s.bits,
            "encoding": s.encoding, "problem": s.problem}


def load_index(path: Path | None) -> dict:
    """The remembered headers, or {} if there is no usable index file."""
    if path is None:
        return {}
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict) or data.get("version") != INDEX_VERSION:
        return {}
    files = data.get("files")
    return files if isinstance(files, dict) else {}


def save_index(path: Path, result: ScanResult) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    data = {"version": INDEX_VERSION,
            "files": {s.path: index_entry(s) for s in result.samples if s.size}}
    tmp.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    tmp.replace(path)


# Memory ----------------------------------------------------------------------------

class MemoryBudget:
    """The account of sample memory in the audio server, against the configured limit.
    `reserve` before loading; it refuses rather than go over (SL-B)."""

    def __init__(self, limit_mb: float):
        self.limit = int(max(1.0, float(limit_mb)) * 1024 * 1024)
        self._used: dict = {}

    @property
    def used(self) -> int:
        return sum(self._used.values())

    def fits(self, nbytes: int) -> bool:
        return self.used + max(0, int(nbytes)) <= self.limit

    def reserve(self, key, nbytes: int) -> bool:
        nbytes = max(0, int(nbytes))
        if key in self._used:
            return True
        if not self.fits(nbytes):
            return False
        self._used[key] = nbytes
        return True

    def release(self, key) -> None:
        self._used.pop(key, None)


# The library -----------------------------------------------------------------------

@dataclass(frozen=True)
class SamplesView:
    """What the screen shows about the library (part of the control thread's Snapshot)."""
    state: str = "not scanned"        # not scanned, scanning, ready
    count: int = 0                    # usable sounds
    categories: tuple = ()            # (name, count), in order
    minutes: float = 0.0              # total length of the usable sounds
    problems: tuple = ()              # (relative path, reason) of files that cannot be used
    folders: tuple = ()               # FolderStatus
    truncated: bool = False
    memory_limit_mb: float = 0.0
    memory_used_mb: float = 0.0
    sounds: tuple = ()                # SoundView of every usable sound, in order (SL-C)


@dataclass(frozen=True)
class SoundView:
    """One usable sound, as the Samples page lists it (SL-C)."""
    rel: str
    name: str
    category: str
    seconds: float
    channels: int
    sample_rate: float
    whole_mb: float               # memory it would take loaded whole


class SampleLibrary:
    """Owned by the control thread. `rescan()` starts a scan on a worker thread;
    `poll()`, called from the control loop, takes its result in. Everything else reads
    the result the control thread has taken in, so no state is shared with the worker."""

    def __init__(self, folders, index_path: Path | None = None, memory_mb: float = 256.0,
                 max_files: int = 5000, max_depth: int = 6):
        self.folders = [(str(Path(p).expanduser()), kind) for p, kind in folders]
        self.index_path = Path(index_path) if index_path else None
        self.max_files = int(max_files)
        self.max_depth = int(max_depth)
        self.memory = MemoryBudget(memory_mb)
        self.result: ScanResult | None = None
        self.scanning = False
        self._again = False
        self._results: queue.Queue = queue.Queue()
        self._worker: threading.Thread | None = None
        self._view: SamplesView | None = None

    @property
    def user_folder(self) -> Path | None:
        """The first user sample folder: where recordings and imports go (SL-D)."""
        return next((Path(p) for p, kind in self.folders if kind == "user"), None)

    def changed(self) -> None:
        """Something the view shows changed (memory in use): rebuild it next time."""
        self._view = None

    def find(self, rel: str):
        """A usable sound by its path under its sample folder, or None."""
        return next((s for s in self.samples if s.rel == rel), None)

    @property
    def samples(self) -> tuple:
        """The usable sounds."""
        return tuple(s for s in self.result.samples if not s.problem) if self.result else ()

    def rescan(self) -> None:
        if self.scanning:
            self._again = True          # a change arrived mid-scan: scan once more after
            return
        self.scanning = True
        self._view = None
        self._worker = threading.Thread(target=self._scan, name="biome-samples", daemon=True)
        self._worker.start()

    def _scan(self) -> None:
        # Worker thread: reads the folders and the index file, writes the index file,
        # and hands the result over. It touches nothing else.
        try:
            index = load_index(self.index_path)
            result = scan_folders(self.folders, index, self.max_files, self.max_depth)
            if self.index_path and (result.samples or index):
                try:
                    save_index(self.index_path, result)
                except OSError:
                    pass                # the index only saves time; scanning still worked
            self._results.put(result)
        except Exception as exc:        # never lose the handover, whatever went wrong
            self._results.put(exc)

    def poll(self) -> str | None:
        """Control thread: take in a finished scan. Returns a line for the message log."""
        try:
            result = self._results.get_nowait()
        except queue.Empty:
            return None
        self.scanning = False
        self._view = None
        if isinstance(result, Exception):
            line = f"The sample folders could not be scanned ({result})."
        else:
            self.result = result
            line = self.describe()
        if self._again:
            self._again = False
            self.rescan()
        return line

    def wait(self, timeout: float = 10.0) -> str | None:
        """Tests and scripts: wait for the scan to finish and take it in."""
        end = time.monotonic() + timeout
        while self.scanning and time.monotonic() < end:
            line = self.poll()
            if line is not None:
                return line
            time.sleep(0.01)
        return None

    def describe(self) -> str:
        v = self.view()
        if not v.count:
            return "Sample library: no sounds found yet."
        cats = "category" if len(v.categories) == 1 else "categories"
        sounds = "sound" if v.count == 1 else "sounds"
        return f"Sample library: {v.count} {sounds} in {len(v.categories)} {cats}."

    def view(self) -> SamplesView:
        if self._view is not None:
            return self._view
        mem = dict(memory_limit_mb=self.memory.limit / 1048576,
                   memory_used_mb=self.memory.used / 1048576)
        r = self.result
        if r is None:
            self._view = SamplesView("scanning" if self.scanning else "not scanned", **mem,
                                     folders=tuple(FolderStatus(p, k, Path(p).is_dir())
                                                   for p, k in self.folders))
            return self._view
        usable = [s for s in r.samples if not s.problem]
        cats: dict = {}
        for s in usable:
            cats[s.category] = cats.get(s.category, 0) + 1
        self._view = SamplesView(
            "scanning" if self.scanning else "ready", len(usable), tuple(cats.items()),
            sum(s.seconds for s in usable) / 60.0,
            tuple((s.rel, s.problem) for s in r.samples if s.problem),
            r.folders, r.truncated, **mem,
            sounds=tuple(SoundView(s.rel, s.name, s.category, s.seconds, s.channels,
                                   s.sample_rate, s.server_bytes() / 1048576) for s in usable))
        return self._view
