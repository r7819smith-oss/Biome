"""SEDIMENT's fossils (Stage 3, SD-C; proposal doc "SEDIMENT: stage proposal", agreed by
Roy 2026-12-04).

Shift + pad keeps that moment as a fossil: the audio server copies it out of the memory
into its own pair of mono buffers (left and right, 80-95), so the memory can wrap over
the original and the fossil stays. Eight slots, on the Launchpad Pro's row under the
grid. The server also writes each buffer to a mono 24-bit file in a temporary folder;
a worker thread then joins the two into one stereo WAV in the sample library's
"Fossils" folder. That file is what presets remember (as a library path), and it can
be played by any instrument like any other sound.

Python never touches the sound while playing: the worker only joins two finished files.
"""

from __future__ import annotations

import queue
import tempfile
import threading
import time
import wave
from dataclasses import dataclass, field
from pathlib import Path

FOSSILS = 8
FIRST_BUFFER = 80              # fossil n (0-7) reads buffers 80 + 2n (left) and 81 + 2n
FOLDER = "Fossils"             # under the user's sample folder
FOSSIL_GOLD = (127, 92, 18)    # 0-127, a kept fossil on its button (the proposal's gold)
FOSSIL_EMPTY = (10, 6, 2)      # 0-127, an empty slot: a faint earth glow


def buffers(slot: int) -> tuple:
    return FIRST_BUFFER + 2 * slot, FIRST_BUFFER + 2 * slot + 1


@dataclass
class Fossil:
    slot: int                  # 0-7
    seconds: float
    rel: str | None = None     # its file under the sample folder, once saved
    parts: tuple = ()          # the server's two mono files, until joined
    written: set = field(default_factory=set)
    state: str = "ready"       # ready, saving, failed
    loop: tuple | None = None  # SD-L4: (start, span) as fractions of the fossil: the loop it replays

    @property
    def bufs(self) -> tuple:
        return buffers(self.slot)


def join_parts(left: Path, right: Path, dest: Path) -> None:
    """Join two mono WAV files of the same length and format into one stereo WAV."""
    with wave.open(str(left), "rb") as a, wave.open(str(right), "rb") as b:
        width, rate = a.getsampwidth(), a.getframerate()
        if a.getnchannels() != 1 or b.getnchannels() != 1 or b.getsampwidth() != width:
            raise ValueError("the parts are not matching mono files")
        frames = min(a.getnframes(), b.getnframes())
        la, lb = a.readframes(frames), b.readframes(frames)
    out = bytearray(len(la) * 2)
    step = width * 2
    for k in range(width):
        out[k::step] = la[k::width]
        out[width + k::step] = lb[k::width]
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name("." + dest.name + ".part")
    with wave.open(str(tmp), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(width)
        w.setframerate(rate)
        w.writeframes(bytes(out))
    tmp.replace(dest)


def free_name(folder: Path, name: str) -> Path:
    path = folder / name
    n = 2
    while path.exists():
        path = folder / f"{Path(name).stem} {n}{Path(name).suffix}"
        n += 1
    return path


def parts_folder() -> Path:
    folder = Path(tempfile.gettempdir()) / "biome-fossils"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


class Joiner:
    """Joins a fossil's two parts on a worker thread; `poll()` (control thread) hands
    back (slot, parts, rel or None, problem)."""

    def __init__(self):
        self._results: queue.Queue = queue.Queue()

    def start(self, slot: int, parts: tuple, folder: Path, root: Path) -> None:
        stamp = time.strftime("%Y-%m-%d %H-%M-%S")
        threading.Thread(target=self._join, args=(slot, parts, folder, root, stamp),
                         name="biome-fossil", daemon=True).start()

    def _join(self, slot, parts, folder, root, stamp) -> None:
        # Worker thread: reads the two parts, writes one file, touches nothing else.
        try:
            dest = free_name(folder, f"Fossil {stamp}.wav")
            join_parts(Path(parts[0]), Path(parts[1]), dest)
            self._results.put((slot, parts, dest.relative_to(root).as_posix(), ""))
        except (OSError, ValueError, EOFError, wave.Error) as exc:
            self._results.put((slot, parts, None, str(exc) or exc.__class__.__name__))
        finally:
            for p in parts:
                try:
                    Path(p).unlink()
                except OSError:
                    pass

    def poll(self) -> list:
        out = []
        while not self._results.empty():
            out.append(self._results.get_nowait())
        return out
