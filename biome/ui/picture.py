"""The instrument picture (Stage 1, milestone 1D): the large area of the performance
screen (DESIGN_SPEC.md §8, about three quarters of the screen).

It draws the active instrument's `visual_state()` from the snapshot and redraws only
when that state changes, so it costs nothing while nothing happens. Each instrument
will get its own picture in its own stage; in Stage 1:
- the test voice shows the 8 x 8 pads, held pads lit, C notes outlined;
- a placeholder shows the instrument's name in its colour and says it is not built yet.

No decorative animation (spec §8). It can be turned off on the System page.
"""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from . import theme
from .home import rgb
from .widgets import _font


class InstrumentPicture(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.scale = 1.0
        self.name = ""
        self.colour = (120, 120, 120)
        self.visual: dict = {}
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumHeight(int(theme.MIN_TOUCH * 3))

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.update()

    def show_state(self, name: str, colour: tuple, visual: dict) -> None:
        if (name, colour, visual) != (self.name, self.colour, self.visual):
            self.name, self.colour, self.visual = name, colour, dict(visual)
            self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        p.setPen(QColor(theme.BORDER))
        p.setBrush(QColor(theme.PANEL))
        p.drawRoundedRect(r, 8 * self.scale, 8 * self.scale)
        if self.visual.get("placeholder"):
            self._placeholder(p, r)
        elif "held" in self.visual:
            self._pads(p, r)
        else:
            p.setPen(QColor(theme.TEXT_DIM))
            p.setFont(_font(theme.BASE_FONT * 1.2 * self.scale))
            p.drawText(r, Qt.AlignCenter, self.name)
        p.end()

    def _placeholder(self, p: QPainter, r: QRectF) -> None:
        colour = rgb(self.colour)
        p.setPen(colour)
        p.setFont(_font(theme.BASE_FONT * 2.6 * self.scale, bold=True))
        p.drawText(r.adjusted(0, -r.height() * 0.12, 0, 0), Qt.AlignCenter, self.name)
        p.setPen(QColor(theme.TEXT_DIM))
        p.setFont(_font(theme.BASE_FONT * 1.0 * self.scale))
        stage = self.visual.get("stage")
        p.drawText(r.adjusted(0, r.height() * 0.22, 0, 0), Qt.AlignCenter,
                   f"Not built yet{f' (Stage {stage})' if stage else ''}: no sound")

    def _pads(self, p: QPainter, r: QRectF) -> None:
        """The test voice: the Launchpad grid as seen from above."""
        held = {(x, y) for x, y, _note in self.visual.get("held", ())}
        roots = set(self.visual.get("roots", ()))
        side = min(r.width(), r.height()) * 0.86
        cell = side / 8
        left = r.center().x() - side / 2
        top = r.center().y() - side / 2
        lit = rgb(self.colour)
        for y in range(8):
            for x in range(8):
                c = QRectF(left + x * cell, top + y * cell, cell, cell).adjusted(
                    cell * 0.08, cell * 0.08, -cell * 0.08, -cell * 0.08)
                if (x, y) in held:
                    p.setPen(Qt.NoPen)
                    p.setBrush(lit)
                else:
                    p.setPen(QPen(QColor(theme.TEXT_DIM if (x, y) in roots else theme.BORDER),
                                  max(1.0, 1.5 * self.scale)))
                    p.setBrush(QColor(theme.TRACK))
                p.drawRoundedRect(c, cell * 0.12, cell * 0.12)
