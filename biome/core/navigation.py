"""Where BIOME is: the page that is open and the cursor on it (milestone NAV-A).

Plan: `/mnt/project-files/overnight/controller-navigation-proposal.md`, all defaults
approved by Roy on 2026-12-04 ("Happy with your default answers"). The controllers and
the screen share one "where am I", kept here and changed only by the control thread
(ARCHITECTURE.md AD-3), so the Launchpad, the screen and later a phone always show the
same place.

Pages:
- None: playing the instrument (pads play it).
- "instruments": the Launchpad's top pad row shows the instruments (in place of the old
  selector) and the screen shows the home screen. ◄ ► move the cursor, OK switches.
- "samples", "presets": the screen shows that page. Their pad versions come in NAV-D and
  NAV-C; until then the pads keep playing the instrument underneath.
- "system": the screen only.

OK while playing reopens the page used last (the Instruments page at first). Back, or
the same page button again, returns to playing.
"""

from __future__ import annotations

PAD_PAGES = ("instruments",)                       # pages the pads show (NAV-A)
CONTROLLER_PAGES = ("instruments", "samples", "presets")
PAGES = CONTROLLER_PAGES + ("system",)


class Navigation:
    def __init__(self):
        self.page: str | None = None
        self.cursor = 0                 # position on the page (Instruments: column 0-7)
        self.last = "instruments"       # what OK reopens
        self.serial = 0                 # counts page changes, so the screen sees each one

    def open(self, page: str | None, cursor: int | None = None) -> None:
        """Open `page` (None: back to playing). Unknown names are ignored."""
        if page is not None and page not in PAGES:
            return
        self.page = page
        self.serial += 1
        if page in CONTROLLER_PAGES:
            self.last = page
        if cursor is not None:
            self.cursor = int(cursor)

    def toggle(self, page: str, cursor: int | None = None) -> None:
        """A page button: opens its page, or closes it if it is already open."""
        self.open(None if self.page == page else page, cursor)

    def move(self, step: int, length: int) -> bool:
        """Move the cursor by `step` within `length` places, stopping at the ends.
        Returns True if it moved."""
        new = max(0, min(length - 1, self.cursor + step))
        moved, self.cursor = new != self.cursor, new
        return moved
