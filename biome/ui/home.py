"""The home screen (Stage 1, milestone 1B): one large tile per instrument.

Tiles are static in Stage 1: a band in the instrument's own colour, its name and its
concept. Animated previews arrive with each instrument, because a preview should show
that instrument's real behaviour (agreed with Roy, 2026-12-02). Instruments not built
yet are marked and make no sound when chosen.
"""

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from . import theme
from .widgets import TouchButton, _font


def rgb(colour: tuple) -> QColor:
    return QColor(*[max(0, min(255, int(c))) for c in colour[:3]])


class InstrumentTile(QWidget):
    """A tap (mouse or finger) anywhere on the tile chooses the instrument."""

    chosen = Signal(str)

    def __init__(self, view, parent=None):
        super().__init__(parent)
        self.view = view
        self.current = False
        self.cursor = False             # the Launchpad's cursor is on this tile (NAV-A)
        self.background = False         # BG-A: playing in the background
        self.pressed = False
        self.scale = 1.0
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.set_scale(1.0)

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setMinimumHeight(int(theme.MIN_TOUCH * 2 * scale))
        self.update()

    def set_current(self, current: bool) -> None:
        if current != self.current:
            self.current = current
            self.update()

    def set_cursor(self, cursor: bool) -> None:
        if cursor != self.cursor:
            self.cursor = cursor
            self.update()

    def set_background(self, background: bool) -> None:
        if background != self.background:
            self.background = background
            self.update()

    def mousePressEvent(self, e):
        self.pressed = True
        self.update()

    def mouseReleaseEvent(self, e):
        self.pressed = False
        self.update()
        if self.rect().contains(e.position().toPoint()):
            self.chosen.emit(self.view.id)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        s = self.scale
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        colour = rgb(self.view.colour)
        if not self.view.available:
            colour = colour.darker(160)
        p.setPen(QColor(colour if (self.current or self.pressed) else theme.BORDER))
        p.setBrush(QColor(theme.TRACK if self.pressed else theme.PANEL))
        radius = 8 * s
        p.drawRoundedRect(r, radius, radius)
        if self.cursor:                 # white frame, like the white pad on the Launchpad
            pen = QPen(QColor(theme.TEXT))
            pen.setWidthF(3 * s)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(r.adjusted(2 * s, 2 * s, -2 * s, -2 * s), radius, radius)
        band = QRectF(r.left(), r.top(), r.width(), 8 * s)
        p.setPen(Qt.NoPen)
        p.setBrush(colour)
        p.drawRoundedRect(band, radius, radius)
        pad = 12 * s
        text_rect = r.adjusted(pad, 8 * s + pad * 0.6, -pad, -pad * 0.6)
        p.setPen(QColor(theme.TEXT if self.view.available else theme.TEXT_DIM))
        p.setFont(_font(theme.BASE_FONT * 1.45 * s, bold=True))
        p.drawText(text_rect, Qt.AlignLeft | Qt.AlignTop, self.view.name)
        p.setPen(QColor(theme.TEXT_DIM))
        p.setFont(_font(theme.BASE_FONT * 0.95 * s))
        line = self.view.concept
        if not self.view.available:
            line += "\nNot built yet: no sound"
        elif self.current:
            line += "\nPlaying now"
        elif self.background:
            line += "\nPlaying in the background"
        p.drawText(text_rect, Qt.AlignLeft | Qt.AlignBottom | Qt.TextWordWrap, line)
        p.end()


class HomePage(QWidget):
    """Choose an instrument. `chosen(id)` when a tile is tapped, `back()` to return."""

    chosen = Signal(str)
    back = Signal()
    stop_background = Signal()

    COLUMNS = 3

    def __init__(self, views, parent=None):
        super().__init__(parent)
        self.heading = QLabel("Choose an instrument  (Launchpad: ◄ ►, then OK)")
        self.back_button = TouchButton("Back", theme.ACCENT)
        self.back_button.clicked.connect(self.back.emit)
        # BG-A: keep the current instrument playing behind the next one (Shift on the
        # Launchpad), and stop the one in the background (Clear, then its pad)
        self.keep_button = TouchButton("Keep current playing", theme.ACCENT, checkable=True,
                                       on_text="Keeps current playing")
        self.stop_button = TouchButton("Stop background", theme.ACCENT)
        self.stop_button.clicked.connect(self.stop_background.emit)
        self.stop_button.hide()
        head = QHBoxLayout()
        head.addWidget(self.heading, 1)
        head.addWidget(self.keep_button, 0)
        head.addWidget(self.stop_button, 0)
        head.addWidget(self.back_button, 0)
        self.grid = QGridLayout()
        self.tiles: dict[str, InstrumentTile] = {}
        for i, view in enumerate(views):
            tile = InstrumentTile(view)
            tile.chosen.connect(self.chosen.emit)
            self.tiles[view.id] = tile
            self.grid.addWidget(tile, i // self.COLUMNS, i % self.COLUMNS)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addLayout(head)
        outer.addLayout(self.grid, 1)
        self.head, self.outer = head, outer

    def set_scale(self, scale: float) -> None:
        gap = int(8 * scale)
        for layout in (self.head, self.grid, self.outer):
            layout.setSpacing(gap)
        self.heading.setFont(_font(theme.BASE_FONT * 1.2 * scale))
        self.heading.setStyleSheet(f"color: {theme.TEXT_DIM};")
        self.back_button.set_scale(scale)
        self.back_button.setFixedWidth(int(120 * scale))
        for b in (self.keep_button, self.stop_button):
            b.set_scale(scale)
            b.setFixedWidth(int(230 * scale))
        for tile in self.tiles.values():
            tile.set_scale(scale)

    def set_current(self, instrument_id: str) -> None:
        for iid, tile in self.tiles.items():
            tile.set_current(iid == instrument_id)

    def set_cursor(self, instrument_id: str) -> None:
        """Frame the tile under the Launchpad's cursor ("" for none)."""
        for iid, tile in self.tiles.items():
            tile.set_cursor(iid == instrument_id)

    @property
    def keep(self) -> bool:
        return self.keep_button.checked

    def chose(self) -> None:
        """A tile was chosen: "Keep current playing" is for one choice only."""
        self.keep_button.set_checked(False)

    def set_background(self, instrument_id: str) -> None:
        for iid, tile in self.tiles.items():
            tile.set_background(iid == instrument_id)
        self.stop_button.setVisible(bool(instrument_id))
