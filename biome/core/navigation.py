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
- "climate" (0.11.2a1, Roy: climate gets its own Launchpad page, reached from the Instruments page): the pads
  show the four climate dials; the screen shows the System page (which has the sliders). Back returns to
  the Instruments page.

OK while playing reopens the page used last (the Instruments page at first). Back, or
the same page button again, returns to playing.

NAV-B (Roy, 2026-12-04: "make sure that the left, right, up, and down keys ... are
useable for navigation of whatever main object is selected"): while playing, the main
screen shows the picture or the controls (`view`, the Chord button swaps them). The
arrows move what that view shows: a square on the field (`cell`, instruments with a
field), or the highlighted bar on the Controls tab (`control`; ◄ ► change tab, and
change the value once OK has grabbed the bar). Every change bumps `serial` so the screen
follows.

SP-A (Roy, 2026-12-05: "move to the grid based saving"): the Samples page shows the 64
sample slots on the pads too. `sample` is the selected slot (0-63, row by row); the
arrows move it on the 8x8 grid.
"""

from __future__ import annotations

PAD_PAGES = ("instruments", "samples", "climate")             # pages the pads show (NAV-A, SP-A)
CONTROLLER_PAGES = ("instruments", "samples", "presets")
PAGES = CONTROLLER_PAGES + ("system", "scenes", "climate")        # scenes: the screen only (GIG-B)


class Navigation:
    def __init__(self):
        self.page: str | None = None
        self.cursor = 0                 # position on the page (Instruments: column 0-7)
        self.last = "instruments"       # what OK reopens
        self.serial = 0                 # counts page changes, so the screen sees each one
        self.view = "picture"           # NAV-B: "picture" or "controls" while playing
        self.cell: tuple | None = None  # the field square the arrows move (None: hidden)
        self.cell_at = 0.0              # when it last moved (it hides after a while)
        self.tab = ""                   # the Controls tab
        self.control = 0                # the highlighted bar on it
        self.grab = False               # OK grabbed it: ◄ ► change its value
        self.sample = 0                 # the highlighted slot on the Samples page (0-63, SP-A)

    def changed(self) -> None:
        self.serial += 1

    def open(self, page: str | None, cursor: int | None = None) -> None:
        """Open `page` (None: back to playing). Unknown names are ignored."""
        if page is not None and page not in PAGES:
            return
        self.page = page
        self.grab = False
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
