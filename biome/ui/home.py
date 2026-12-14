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
    mixer = Signal(str, str, object)      # 0.10.0: (instrument id, "db"|"mute"|"solo"|"stop", value)

    def __init__(self, view, parent=None):
        super().__init__(parent)
        self.view = view
        self.mix = None                 # MixView while the instrument plays (the mixer strip)
        self._drag = False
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

    def set_mix(self, mix) -> None:
        if mix != self.mix:
            self.mix = mix
            self.update()

    # The strip: a level bar, Mute, Solo and (for a background instrument) F = bring to the front, bottom right.
    def _strip(self) -> dict:
        s, r = self.scale, QRectF(self.rect())
        h, pad = 30 * s, 10 * s
        top = r.bottom() - h - pad
        box = 34 * s
        x = r.right() - pad
        rects = {}
        if self.mix is not None and self.mix.role != "front":
            x -= box
            rects["front"] = QRectF(x, top, box, h)
            x -= 4 * s
        x -= box
        rects["solo"] = QRectF(x, top, box, h)
        x -= 4 * s
        x -= box
        rects["mute"] = QRectF(x, top, box, h)
        x -= 8 * s
        left = max(r.left() + r.width() * 0.45, r.left() + pad)
        rects["bar"] = QRectF(left, top, max(20 * s, x - left), h)
        return rects

    @staticmethod
    def _db_at(rect, px) -> float:
        from ..core.session import PlaySession
        pos = (px - rect.left()) / max(1.0, rect.width())
        return PlaySession.fader_to_db(max(0.0, min(1.0, pos)))

    def mousePressEvent(self, e):
        pt = e.position().toPoint()
        if self.mix is not None:
            for name, rect in self._strip().items():
                if rect.contains(pt.x(), pt.y()):
                    self._drag = name == "bar"
                    if name == "bar":
                        self.mixer.emit(self.view.id, "db", self._db_at(rect, pt.x()))
                    else:
                        self.mixer.emit(self.view.id, name, None)
                    return
        self.pressed = True
        self.update()

    def mouseMoveEvent(self, e):
        if self._drag and self.mix is not None:
            self.mixer.emit(self.view.id, "db", self._db_at(self._strip()["bar"], e.position().x()))

    def mouseReleaseEvent(self, e):
        if self._drag:
            self._drag = False
            return
        was = self.pressed
        self.pressed = False
        self.update()
        if was and self.rect().contains(e.position().toPoint()):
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
        p.drawText(text_rect.adjusted(0, 0, -r.width() * 0.55 if self.mix is not None else 0, 0),
                   Qt.AlignLeft | Qt.AlignBottom | Qt.TextWordWrap, line)
        if self.mix is not None:
            self._paint_strip(p, colour)
        p.end()

    def _paint_strip(self, p, colour) -> None:
        from ..core.session import PlaySession
        s, m = self.scale, self.mix
        rects = self._strip()
        bar = rects["bar"]
        p.setPen(QPen(QColor(theme.BORDER)))
        p.setBrush(QColor(theme.TRACK))
        p.drawRoundedRect(bar, 4 * s, 4 * s)
        fill = QRectF(bar.left(), bar.top(), bar.width() * PlaySession.db_to_fader(m.db), bar.height())
        p.setPen(Qt.NoPen)
        p.setBrush(colour.darker(150) if m.mute else colour)
        p.drawRoundedRect(fill, 4 * s, 4 * s)
        p.setPen(QColor(theme.TEXT))
        p.setFont(_font(theme.BASE_FONT * 0.8 * s))
        text = "off" if m.db <= -48 else f"{m.db:+.0f} dB"
        p.drawText(bar, Qt.AlignCenter, text)
        for name, label, on, on_colour in (("mute", "M", m.mute, QColor(200, 40, 40)),
                                           ("solo", "S", m.solo, QColor(220, 180, 0)),
                                           ("front", "F", False, QColor(theme.TRACK))):
            if name not in rects:
                continue
            p.setPen(QPen(QColor(theme.BORDER)))
            p.setBrush(on_colour if on else QColor(theme.TRACK))
            p.drawRoundedRect(rects[name], 4 * s, 4 * s)
            p.setPen(QColor(theme.TEXT))
            p.setFont(_font(theme.BASE_FONT * 1.0 * s, bold=True))
            p.drawText(rects[name], Qt.AlignCenter, label)


class HomePage(QWidget):
    """Choose an instrument. `chosen(id)` when a tile is tapped, `back()` to return."""

    chosen = Signal(str)
    back = Signal()
    stop_background = Signal()
    mixer = Signal(str, str, object)      # 0.10.0: forwarded from the tiles

    COLUMNS = 3

    def __init__(self, views, parent=None):
        super().__init__(parent)
        self.heading = QLabel("Tap an instrument to start or stop it  (Launchpad: bottom row; mixer above it)")
        self.back_button = TouchButton("Back", theme.ACCENT)
        self.back_button.clicked.connect(self.back.emit)
        # BG-A: keep the current instrument playing behind the next one (Shift on the
        # Launchpad), and stop the one in the background (Clear, then its pad)
        self.keep_button = TouchButton("Keep current playing", theme.ACCENT, checkable=True,
                                       on_text="Keeps current playing")
        self.keep_button.hide()               # 0.10.0: a tap now starts or stops an instrument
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
            tile.mixer.connect(self.mixer.emit)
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

    def set_load(self, load: float, limit: float, playing: int) -> None:
        """The computer's load, so the player can see how much room is left for another instrument."""
        text = (f"Tap an instrument to start or stop it  (Launchpad: bottom row)   ·   "
                f"{playing} playing, computer {load:.0f}%, a new one is refused above {limit:.0f}%")
        if self.heading.text() != text:
            self.heading.setText(text)

    def set_mix(self, views) -> None:
        by_id = {v.id: v for v in views}
        for iid, tile in self.tiles.items():
            tile.set_mix(by_id.get(iid))

    def set_background(self, instrument_id: str) -> None:
        for iid, tile in self.tiles.items():
            tile.set_background(iid == instrument_id)
        self.stop_button.setVisible(bool(instrument_id))
