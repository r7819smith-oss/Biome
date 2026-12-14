"""Touch-friendly controls, drawn directly with QPainter (no decorative animation)."""

import math

from PySide6.QtCore import QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from . import theme


def _font(px: float, bold: bool = False) -> QFont:
    f = QFont()
    f.setPixelSize(max(8, int(px)))
    f.setBold(bold)
    return f


def short_name(name: str) -> str:
    """A control's name without its explanation in brackets ("Damping (shorter, darker ring)" is
    "Damping"): the label stays short enough to read at any size (0.9.0a9)."""
    return name.split(" (")[0].strip() or name


def fit_text(p: QPainter, text: str, width: float, px: float, bold: bool = False,
             smallest: float = 0.68) -> str:
    """Set the painter's font so `text` fits `width`: the size shrinks as far as `smallest` of `px`,
    and what still does not fit is cut with an ellipsis (0.9.0a9, Roy: labels ran over each other).
    Returns the text to draw."""
    font = _font(px, bold)
    p.setFont(font)
    metrics = QFontMetrics(font)
    low = max(8, int(px * smallest))
    while font.pixelSize() > low and metrics.horizontalAdvance(text) > width:
        font.setPixelSize(font.pixelSize() - 1)
        metrics = QFontMetrics(font)
    p.setFont(font)
    return metrics.elidedText(text, Qt.ElideRight, max(1, int(width)))


class ParamSlider(QWidget):
    """A wide bar for one parameter. Drag left or right (mouse or finger) to change it.

    Pressing does not jump to the touched point: the value moves only by the distance
    dragged, so a touch can never cause a sudden change. While it is being dragged, the
    slider ignores updates from the control thread, then follows them again.
    """

    moved = Signal(str, float)          # parameter id, new position 0-1
    released = Signal(str)              # parameter id: the drag ended (SL-C)

    def __init__(self, pid: str, name: str, parent=None):
        super().__init__(parent)
        self.pid, self.name = pid, short_name(name)
        self.position, self.text = 0.0, ""
        self.dragging = False
        self._grab_x = 0.0
        self._grab_pos = 0.0
        self.scale = 1.0
        self.switch = False             # 0.9.0a10: an Off/On control is drawn and works as a switch
        self.focus = ""                 # NAV-B: "selected" or "grabbed" by the Launchpad arrows
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setAttribute(Qt.WA_AcceptTouchEvents, False)   # Qt turns touches into mouse events
        self.set_scale(1.0)

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setFixedHeight(int(theme.MIN_TOUCH * scale))
        self.update()

    def show_value(self, position: float, text: str) -> None:
        if self.dragging:
            return
        if abs(position - self.position) > 1e-4 or text != self.text:
            self.position, self.text = position, text
            self.update()

    def set_focus(self, focus: str) -> None:
        """NAV-B: outlined while the Launchpad arrows are on it, filled brighter while
        OK has grabbed it (◄ ► then change it)."""
        if focus != self.focus:
            self.focus = focus
            self.update()

    def _paint_switch(self, p: QPainter, r: QRectF, radius: float, active: bool) -> None:
        """The name on the left, the state's name and a switch on the right (on: knob at the right)."""
        on = self.position >= 0.5
        pad = 10 * self.scale
        sw_h = r.height() * 0.5
        sw = QRectF(r.right() - pad - sw_h * 1.9, r.center().y() - sw_h / 2, sw_h * 1.9, sw_h)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(theme.ACCENT if on else theme.BORDER))
        p.drawRoundedRect(sw, sw_h / 2, sw_h / 2)
        knob = sw_h * 0.78
        kx = sw.right() - knob - sw_h * 0.11 if on else sw.left() + sw_h * 0.11
        p.setBrush(QColor(theme.TEXT))
        p.drawEllipse(QRectF(kx, sw.center().y() - knob / 2, knob, knob))
        if self.focus:
            pen = QPen(QColor(theme.TEXT if self.focus == "grabbed" else theme.ACCENT))
            pen.setWidthF(3 * self.scale)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(r.adjusted(1.5 * self.scale, 1.5 * self.scale,
                                         -1.5 * self.scale, -1.5 * self.scale), radius, radius)
        px = theme.BASE_FONT * 0.92 * self.scale
        p.setPen(QColor(theme.TEXT if on else theme.TEXT_DIM))
        value = fit_text(p, self.text, r.width() * 0.22, px, bold=on)
        value_w = QFontMetrics(p.font()).horizontalAdvance(value)
        right = sw.left() - 8 * self.scale
        p.drawText(QRectF(right - value_w - 2, r.y(), value_w + 4, r.height()), Qt.AlignVCenter | Qt.AlignRight, value)
        p.setPen(QColor(theme.TEXT))
        name = fit_text(p, self.name, max(10.0, right - value_w - r.x() - pad - 10 * self.scale), px)
        p.drawText(QRectF(r.x() + pad, r.y(), right - value_w - r.x() - pad, r.height()),
                   Qt.AlignVCenter | Qt.AlignLeft, name)
        p.end()

    def mousePressEvent(self, e):
        if self.switch:                                 # a tap flips it; there is nothing to drag
            self.position = 0.0 if self.position >= 0.5 else 1.0
            self.moved.emit(self.pid, self.position)
            self.update()
            return
        self.dragging = True
        self._grab_x, self._grab_pos = e.position().x(), self.position
        self.update()

    def mouseMoveEvent(self, e):
        if not self.dragging:
            return
        width = max(1.0, self.width() * 0.9)
        new = max(0.0, min(1.0, self._grab_pos + (e.position().x() - self._grab_x) / width))
        if new != self.position:
            self.position = new
            self.moved.emit(self.pid, new)
            self.update()

    def mouseReleaseEvent(self, e):
        was = self.dragging
        self.dragging = False
        self.update()
        if was:
            self.released.emit(self.pid)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        radius = 6 * self.scale
        active = self.dragging or self.focus == "grabbed"
        p.setPen(QColor(theme.BORDER if not (active or self.focus) else theme.ACCENT))
        p.setBrush(QColor(theme.TRACK))
        p.drawRoundedRect(r, radius, radius)
        if self.switch:
            self._paint_switch(p, r, radius, active)
            return
        fill = QRectF(r.x(), r.y(), r.width() * self.position, r.height())
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(theme.ACCENT_DIM if not active else theme.ACCENT))
        p.drawRoundedRect(fill, radius, radius)
        if self.focus:                                  # NAV-B: a thick outline on top
            pen = QPen(QColor(theme.TEXT if self.focus == "grabbed" else theme.ACCENT))
            pen.setWidthF(3 * self.scale)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(r.adjusted(1.5 * self.scale, 1.5 * self.scale,
                                         -1.5 * self.scale, -1.5 * self.scale), radius, radius)
        p.setPen(QColor(theme.TEXT))
        pad = 10 * self.scale
        text_rect = r.adjusted(pad, 0, -pad, 0)
        px = theme.BASE_FONT * 0.92 * self.scale           # a little smaller, so names and values fit
        value = fit_text(p, self.text, text_rect.width() * 0.4, px)
        value_w = QFontMetrics(p.font()).horizontalAdvance(value)
        p.drawText(text_rect, Qt.AlignVCenter | Qt.AlignRight, value)
        name = fit_text(p, self.name, max(10.0, text_rect.width() - value_w - 10 * self.scale), px)
        p.drawText(text_rect, Qt.AlignVCenter | Qt.AlignLeft, name)
        p.end()


class LevelMeter(QWidget):
    """Vertical peak meter, -60 to 0 dBFS, with the label underneath."""

    def __init__(self, label: str, parent=None):
        super().__init__(parent)
        self.label, self.level, self.scale = label, 0.0, 1.0
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)
        self.set_scale(1.0)

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setFixedWidth(int(32 * scale))
        self.setMinimumHeight(int(80 * scale))
        self.update()

    def set_level(self, level: float) -> None:
        if abs(level - self.level) > 1e-4:
            self.level = level
            self.update()

    @staticmethod
    def fraction(level: float) -> float:
        if level <= 1e-6:
            return 0.0
        return max(0.0, min(1.0, (20 * math.log10(level) + 60) / 60))

    def paintEvent(self, _e):
        p = QPainter(self)
        label_h = theme.BASE_FONT * 1.4 * self.scale
        r = QRectF(self.rect()).adjusted(2, 2, -2, -label_h)
        p.setPen(QColor(theme.BORDER))
        p.setBrush(QColor(theme.TRACK))
        p.drawRect(r)
        frac = self.fraction(self.level)
        h = r.height() * frac
        colour = theme.OK if self.level < 0.5 else (theme.WARN if self.level < 0.89 else theme.BAD)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(colour))
        p.drawRect(QRectF(r.x() + 1, r.bottom() - h, r.width() - 2, h))
        p.setPen(QColor(theme.TEXT_DIM))
        p.setFont(_font(theme.BASE_FONT * 0.75 * self.scale))
        p.drawText(QRectF(0, r.bottom(), self.width(), label_h), Qt.AlignCenter, self.label)
        p.end()


class StatusLight(QWidget):
    """A coloured dot and a short text, e.g. 'Audio 48 kHz' or 'Launch Control XL 3'."""

    def __init__(self, text: str = "", parent=None):
        super().__init__(parent)
        self.text, self.colour, self.scale = text, theme.TEXT_DIM, 1.0
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self.set_scale(1.0)

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setFixedHeight(int(theme.BASE_FONT * 2 * scale))
        text_width = QFontMetrics(_font(theme.BASE_FONT * scale)).horizontalAdvance(self.text)
        self.setFixedWidth(int(text_width + theme.BASE_FONT * 1.6 * scale + 4))
        self.updateGeometry()           # the layout must notice a new width, or lights overlap
        self.update()

    def set_state(self, text: str, colour: str) -> None:
        if text != self.text or colour != self.colour:
            self.text, self.colour = text, colour
            self.set_scale(self.scale)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        d = theme.BASE_FONT * 0.7 * self.scale
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(self.colour))
        p.drawEllipse(QRectF(2, (self.height() - d) / 2, d, d))
        p.setPen(QColor(theme.TEXT))
        p.setFont(_font(theme.BASE_FONT * self.scale))
        p.drawText(QRectF(d + 8 * self.scale, 0, self.width(), self.height()),
                   Qt.AlignVCenter | Qt.AlignLeft, self.text)
        p.end()


class TouchButton(QWidget):
    """A large button. `checkable` buttons stay on until pressed again.

    `hold` buttons are on only while pressed (used for the test note). With
    `long_press_ms` set, holding the button that long emits `long_pressed` instead of
    `clicked` (a sound's rename and delete panel, SL-D follow-up); moving the finger
    (scrolling) cancels it."""

    clicked = Signal()
    toggled = Signal(bool)
    long_pressed = Signal()

    def __init__(self, text: str, on_colour: str = theme.ACCENT, checkable: bool = False,
                 hold: bool = False, on_text: str | None = None, parent=None):
        super().__init__(parent)
        self.text, self.on_text, self.on_colour = text, on_text or text, on_colour
        self.checkable, self.hold = checkable, hold
        self.checked, self.pressed, self.scale = False, False, 1.0
        self.long_press_ms = 0
        self.outlined = False               # NAV-B: the Launchpad arrows are on it
        self.font_factor = 1.1              # text size, as a share of the base font
        self._long_timer: QTimer | None = None
        self._long_fired, self._press_at = False, None
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.set_scale(1.0)

    def set_scale(self, scale: float, height_factor: float = 1.0) -> None:
        self.scale = scale
        self.setFixedHeight(int(theme.MIN_TOUCH * scale * height_factor))
        self.update()

    def set_checked(self, checked: bool) -> None:
        if checked != self.checked:
            self.checked = checked
            self.update()

    def _long_fire(self) -> None:
        if self.pressed:
            self._long_fired = True
            self.pressed = False
            self.update()
            self.long_pressed.emit()

    def mouseMoveEvent(self, e):
        if self._press_at is not None and self._long_timer is not None:
            if (e.position() - self._press_at).manhattanLength() > 12 * self.scale:
                self._long_timer.stop()             # a drag to scroll, not a hold

    def mousePressEvent(self, e):
        self.pressed = True
        self._long_fired, self._press_at = False, e.position()
        if self.long_press_ms:
            if self._long_timer is None:
                self._long_timer = QTimer(self)
                self._long_timer.setSingleShot(True)
                self._long_timer.timeout.connect(self._long_fire)
            self._long_timer.start(self.long_press_ms)
        if self.hold:
            self.set_checked(True)
            self.toggled.emit(True)
        self.update()

    def mouseReleaseEvent(self, e):
        inside = self.rect().contains(e.position().toPoint())
        self.pressed = False
        self._press_at = None
        if self._long_timer is not None:
            self._long_timer.stop()
        if self._long_fired:                         # the hold already did its job
            self._long_fired = False
            self.update()
            return
        if self.hold:
            self.set_checked(False)
            self.toggled.emit(False)
        elif inside:
            if self.checkable:
                self.set_checked(not self.checked)
                self.toggled.emit(self.checked)
            self.clicked.emit()
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        radius = 6 * self.scale
        on = self.checked
        p.setPen(QColor(self.on_colour if on or self.pressed else theme.BORDER))
        p.setBrush(QColor(self.on_colour if on else theme.PANEL))
        p.drawRoundedRect(r, radius, radius)
        p.setPen(QColor("#ffffff" if on else theme.TEXT if self.isEnabled() else theme.BORDER))
        label = fit_text(p, self.on_text if on else self.text, r.width() - 8 * self.scale,
                         theme.BASE_FONT * self.font_factor * self.scale, bold=on)
        p.drawText(r, Qt.AlignCenter, label)
        if self.outlined:
            pen = QPen(QColor(theme.TEXT))
            pen.setWidthF(3 * self.scale)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            m = 1.5 * self.scale
            p.drawRoundedRect(r.adjusted(m, m, -m, -m), radius, radius)
        p.end()

    def set_outlined(self, outlined: bool) -> None:
        if outlined != self.outlined:
            self.outlined = outlined
            self.update()
