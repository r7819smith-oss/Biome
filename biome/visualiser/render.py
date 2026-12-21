"""Draws one frame (PySide6). Kept apart from the window so a picture can be made without one."""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QBrush, QColor, QImage, QPainter, QPen, QPolygonF, QRadialGradient

from .tide import ASPECT


def draw_prims(p, prims, short, cw, ch) -> None:
    """The characters' primitives: a unit square, centred, a little smaller than the picture."""
    sq = short * 0.92
    ox, oy = (cw - sq) / 2, (ch - sq) / 2
    for prim in prims:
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


def paint(canvas, model, now: float) -> None:
    """Draw one frame of the model onto the (960x540) canvas."""
    if model.active_look == "tide":
        paint_tide(canvas, model, now)
        return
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
    draw_prims(p, model.prims, short, cw, ch)
    for ring in model.rings:
        age = (now - ring.born) / 8.0
        r = (0.1 + 0.8 * age) * short
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(220, 180, 130, int(70 * (1.0 - age))), 3))
        p.drawEllipse(int(ring.x * cw - r), int(ring.y * ch - r), int(2 * r), int(2 * r))
    p.end()


BG = QColor(6, 5, 9)


def paint_tide(canvas, model, now: float) -> None:
    """The Living tide. Threads leave soft trails by drawing only their newest step onto a picture
    that is slowly faded; the other layers are drawn fresh over a copy each frame."""
    tide = model.tide
    cw, ch = canvas.width(), canvas.height()
    trail = getattr(model, "_trail", None)
    if trail is None or trail.size() != canvas.size():
        trail = model._trail = QImage(canvas.size(), QImage.Format.Format_RGB32)
        trail.fill(BG)
    t = QPainter(trail)
    t.setRenderHint(QPainter.RenderHint.Antialiasing)
    t.fillRect(trail.rect(), QColor(6, 5, 9, int(14 - 7 * tide.persistence)))      # fades; recording makes trails last
    t.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
    swell = 0.75 + 0.25 * tide.level
    pens = []
    for i in range(32):
        r, g, b = tide.palette(i / 31.0)
        pens.append(QPen(QColor(r, g, b, int(200 * swell)), 1.3))
    for th in tide.threads[:tide.count]:
        t.setPen(pens[int(th.u * 31.99)])
        t.drawLine(int(th.px * ch), int(th.py * ch), int(th.x * ch), int(th.y * ch))
    t.end()

    p = QPainter(canvas)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.drawImage(0, 0, trail)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
    p.setPen(Qt.PenStyle.NoPen)
    # SEDIMENT: ribbons that ride the recorded sound, grains lifting off, a playhead on a loop
    if tide.rib_alpha > 0.02 and tide.r_shown:
        rows = len(tide.r_shown)
        for r, row in enumerate(tide.r_shown):
            base = ch * (0.14 + 0.72 * r / max(1, rows - 1))
            n = len(row)
            pts = [QPointF(cw * k / max(1, n - 1), base - ch * 0.07 * row[k] * (1.0 + 0.3 * math.sin(now * 0.4 + r))) for k in range(n)]
            poly = QPolygonF(pts + [QPointF(cw, base + ch * 0.03), QPointF(0, base + ch * 0.03)])
            tone = 90 + 14 * r
            p.setBrush(QBrush(QColor(tone, 100 + 6 * r, 150 - 6 * r, int(20 * tide.rib_alpha))))
            p.drawPolygon(poly)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(230, 200, 160, int(80 * tide.rib_alpha)), 1.2))
            p.drawPolyline(QPolygonF(pts))
            p.setPen(Qt.PenStyle.NoPen)
        for row_i, along, pressure in tide.playheads:
            if 0 <= row_i < rows:
                x = cw * clamp01(along)
                y = ch * (0.14 + 0.72 * row_i / max(1, rows - 1))
                g = QRadialGradient(x, y, 30)
                g.setColorAt(0, QColor(255, 230, 190, int(150 * tide.rib_alpha * (0.5 + 0.5 * pressure))))
                g.setColorAt(1, QColor(255, 230, 190, 0))
                p.setBrush(QBrush(g))
                p.drawEllipse(QPointF(x, y), 30, 30)
        if tide.erosion > 0.02:
            rnd = int(now * 3)
            for k in range(int(40 * tide.erosion)):
                gx = (hash((rnd, k)) % 1000) / 1000.0 * cw
                gy = (hash((k, rnd, 7)) % 1000) / 1000.0 * ch
                p.setPen(QPen(QColor(220, 190, 150, 70), 1.5))
                p.drawPoint(int(gx), int(gy))
            p.setPen(Qt.PenStyle.NoPen)
    # RESONANCE: dots on the nodal lines of the ringing modes
    if tide.dots:
        k = tide.res_amount
        for x, y, v in tide.dots:
            r, g, b = tide.palette(x / ASPECT)
            p.setBrush(QColor(min(255, r + 70), min(255, g + 50), min(255, b + 40), int(115 * v * k)))
            rad = 1.0 + 2.2 * v
            p.drawEllipse(QPointF(x * ch, y * ch), rad, rad)
    # ORBITAL: a faint glow where each well sits, so you can see what bends the flow
    for x, y, st in tide.wells:
        g = QRadialGradient(x * ch, y * ch, 34 * st + 8)
        g.setColorAt(0, QColor(150, 215, 235, int(110 * min(1.0, st))))
        g.setColorAt(1, QColor(150, 215, 235, 0))
        p.setBrush(QBrush(g))
        p.drawEllipse(QPointF(x * ch, y * ch), 34 * st + 8, 34 * st + 8)
    # MYCELIUM: the spores and filaments, as in the characters look (Roy likes it)
    draw_prims(p, tide.myc_prims(), min(cw, ch), cw, ch)
    p.end()


def clamp01(v: float) -> float:
    return 0.0 if v < 0.0 else 1.0 if v > 1.0 else v
