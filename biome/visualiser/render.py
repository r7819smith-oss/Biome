"""Draws one frame (PySide6). Kept apart from the window so a picture can be made without one."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QPainter, QPen, QRadialGradient


def paint(canvas, model, now: float) -> None:
    """Draw one frame of the model onto the (960x540) canvas."""
    p = QPainter(canvas)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.fillRect(canvas.rect(), QColor(8, 6, 10))
    cw, ch = canvas.width(), canvas.height()
    short = min(cw, ch)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
    for orb in model.orbs.values():
        r = orb.size * short * model.breath(orb) * 1.6
        if r < 2 or orb.alpha < 0.01:
            continue
        cx, cy = orb.x * cw, orb.y * ch
        red, green, blue = orb.colour
        fade = orb.alpha * orb.dim
        grad = QRadialGradient(cx, cy, r)
        grad.setColorAt(0.0, QColor(red, green, blue, int(220 * fade)))
        grad.setColorAt(0.45, QColor(red, green, blue, int(105 * fade)))
        grad.setColorAt(1.0, QColor(red, green, blue, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(grad))
        p.drawEllipse(int(cx - r), int(cy - r), int(2 * r), int(2 * r))
    sq = short * 0.92                      # the characters' unit square, centred
    ox, oy = (cw - sq) / 2, (ch - sq) / 2
    for prim in model.prims:
        kind = prim[0]
        if kind == "glow":
            _k, x, y, r, rgb, a = prim
            r *= sq
            if r < 1.5 or a < 0.01:
                continue
            cx, cy = ox + x * sq, oy + y * sq
            grad = QRadialGradient(cx, cy, r)
            grad.setColorAt(0.0, QColor(rgb[0], rgb[1], rgb[2], int(255 * min(1.0, a))))
            grad.setColorAt(0.5, QColor(rgb[0], rgb[1], rgb[2], int(110 * min(1.0, a))))
            grad.setColorAt(1.0, QColor(rgb[0], rgb[1], rgb[2], 0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(grad))
            p.drawEllipse(int(cx - r), int(cy - r), int(2 * r), int(2 * r))
        elif kind == "ring":
            _k, x, y, r, rgb, a, w = prim
            r *= sq
            if a < 0.01:
                continue
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(rgb[0], rgb[1], rgb[2], int(255 * min(1.0, a))), w))
            p.drawEllipse(int(ox + x * sq - r), int(oy + y * sq - r), int(2 * r), int(2 * r))
        else:
            _k, x1, y1, x2, y2, rgb, a, w = prim
            if a < 0.01:
                continue
            p.setPen(QPen(QColor(rgb[0], rgb[1], rgb[2], int(255 * min(1.0, a))), w))
            p.drawLine(int(ox + x1 * sq), int(oy + y1 * sq), int(ox + x2 * sq), int(oy + y2 * sq))
    for ring in model.rings:
        age = (now - ring.born) / 8.0
        r = (0.1 + 0.8 * age) * short
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(220, 180, 130, int(70 * (1.0 - age))), 3))
        p.drawEllipse(int(ring.x * cw - r), int(ring.y * ch - r), int(2 * r), int(2 * r))
    p.end()
