"""The sample grid (SP-A; Roy, 2026-12-05: "it would be much better to move to the grid
based saving ... I do not mind the 64 file limit").

64 slots, one per Launchpad pad, each holding one sound from the sample library (a
path under its sample folder) and a colour. The files stay where they are; the grid is
only a small list, kept in `sample-grid.json` next to the user settings. Presets keep
naming sounds by file, so moving a sound between slots never breaks one.

The first time (no grid file yet) the grid fills itself from the library once it has
been scanned: demo sounds first, then the user's sounds in library order, up to 64.
Owned by the control thread.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

from .samples import DEMO

SLOTS = 64
COLS = 8
#: Slot colours, RGB 0-255: sixteen that stay distinct on the Launchpad and the screen.
PALETTE = ((230, 80, 70), (240, 140, 50), (235, 200, 60), (170, 220, 70),
           (80, 200, 90), (60, 200, 160), (60, 190, 230), (70, 130, 240),
           (130, 100, 240), (190, 90, 230), (235, 90, 180), (240, 150, 150),
           (200, 170, 120), (150, 200, 190), (160, 170, 230), (220, 220, 220))


@dataclass(frozen=True)
class Slot:
    rel: str
    colour: int                 # index into PALETTE


@dataclass(frozen=True)
class SlotView:
    """What the screen and the web page show for one slot."""
    index: int
    rel: str                    # "" when empty
    name: str
    colour: tuple               # RGB 0-255
    seconds: float
    missing: bool               # its file is no longer in the library


def grid_path(settings_path: Path) -> Path:
    override = os.environ.get("BIOME_SAMPLE_GRID")
    return Path(override).expanduser() if override else Path(settings_path).parent / "sample-grid.json"


class SampleGrid:
    def __init__(self, path: Path | None, log=None):
        self.path = Path(path) if path else None
        self.log = log or (lambda text: None)
        self.slots: list[Slot | None] = [None] * SLOTS
        self.filled = False          # loaded from a file, or filled once from the library
        self.serial = 0              # bumps on every change, so views can be cached
        self._load()

    # Storage -------------------------------------------------------------------

    def _load(self) -> None:
        if self.path is None or not self.path.exists():
            return
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            for item in data.get("slots", []):
                i, rel = int(item["slot"]), str(item["rel"])
                if 0 <= i < SLOTS and rel:
                    self.slots[i] = Slot(rel, int(item.get("colour", i)) % len(PALETTE))
            self.filled = True
        except (OSError, ValueError, KeyError, TypeError) as exc:
            self.log(f"The sample grid could not be read ({exc}); starting a new one.")

    def save(self) -> None:
        if self.path is None:
            return
        data = {"version": 1, "slots": [{"slot": i, "rel": s.rel, "colour": s.colour}
                                        for i, s in enumerate(self.slots) if s is not None]}
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_name(self.path.name + ".tmp")
            tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
            tmp.replace(self.path)
        except OSError as exc:
            self.log(f"The sample grid could not be saved ({exc}).")

    # Changes -------------------------------------------------------------------

    def first_fill(self, samples) -> None:
        """Once, when there is no grid file yet: fill from the library (demo sounds
        first, then the user's own, in library order)."""
        if self.filled:
            return
        ordered = [s for s in samples if s.category == DEMO] + \
                  [s for s in samples if s.category != DEMO]
        for i, s in enumerate(ordered[:SLOTS]):
            self.slots[i] = Slot(s.rel, i % len(PALETTE))
        self.filled = True
        self.serial += 1
        self.save()
        if ordered:
            extra = len(ordered) - SLOTS
            self.log(f"Sample grid: {min(SLOTS, len(ordered))} sounds placed"
                     + (f"; {extra} more stay in the folder." if extra > 0 else "."))

    def assign(self, index: int, rel: str, colour: int | None = None) -> None:
        if not 0 <= index < SLOTS:
            return
        if colour is None:
            old = self.slots[index]
            colour = old.colour if old else self._next_colour()
        self.slots[index] = Slot(rel, colour % len(PALETTE))
        self.serial += 1
        self.save()

    def clear(self, index: int) -> None:
        if 0 <= index < SLOTS and self.slots[index] is not None:
            self.slots[index] = None
            self.serial += 1
            self.save()

    def rename(self, old_rel: str, new_rel: str) -> None:
        """A sound was renamed on disk: its slots follow it."""
        changed = False
        for i, s in enumerate(self.slots):
            if s is not None and s.rel == old_rel:
                self.slots[i] = Slot(new_rel, s.colour)
                changed = True
        if changed:
            self.serial += 1
            self.save()

    def free_slot(self, start: int = 0) -> int | None:
        for k in range(SLOTS):
            i = (start + k) % SLOTS
            if self.slots[i] is None:
                return i
        return None

    def _next_colour(self) -> int:
        used = [s.colour for s in self.slots if s is not None]
        return min(range(len(PALETTE)), key=lambda c: (used.count(c), c))

    # Reading -------------------------------------------------------------------

    def rel(self, index: int) -> str:
        s = self.slots[index] if 0 <= index < SLOTS else None
        return s.rel if s else ""

    def colour(self, index: int) -> tuple | None:
        s = self.slots[index] if 0 <= index < SLOTS else None
        return PALETTE[s.colour] if s else None

    def views(self, library) -> tuple:
        out = []
        for i, s in enumerate(self.slots):
            if s is None:
                out.append(SlotView(i, "", "", (0, 0, 0), 0.0, False))
                continue
            sample = library.find(s.rel) if library is not None else None
            out.append(SlotView(i, s.rel, Path(s.rel).stem, PALETTE[s.colour],
                                sample.seconds if sample else 0.0, sample is None))
        return tuple(out)
