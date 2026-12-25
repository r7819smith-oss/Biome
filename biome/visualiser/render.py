"""Draws one frame (PySide6). Kept apart from the window so a picture can be made without one."""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QImage, QLinearGradient, QPainter, QPen, QRadialGradient

from .tide import ASPECT


def _faded(x0, x1, r, g, b, a):
    """A horizontal brush that is clear at both ends and coloured in the middle: lines never end hard."""
    g_ = QLinearGradient(x0, 0, x1, 0)
    g_.setColorAt(0.0, QColor(r, g, b, 0))
    g_.setColorAt(0.5, QColor(r, g, b, min(255, max(0, a))))
    g_.setColorAt(1.0, QColor(r, g, b, 0))
    return g_


def _tinted(prim, spectrum, ox, sq, cw):
    kind = prim[0]
    if kind == "line":
        u = (ox + (prim[1] + prim[3]) / 2 * sq) / cw
        return prim[:5] + (spectrum(u, prim[5]),) + prim[6:]
    u = (ox + prim[1] * sq) / cw
    return prim[:4] + (spectrum(u, prim[4]),) + prim[5:]


def draw_prims(p, prims, short, cw, ch, gain: float = 1.0, spectrum=None) -> None:
    """The characters' primitives: a unit square, centred, a little smaller than the picture."""
    sq = short * 0.92
    ox, oy = (cw - sq) / 2, (ch - sq) / 2
    for prim in prims:
        kind = prim[0]
        if spectrum is not None:                    # PRISM tints the shape by where it is across the picture
            prim = _tinted(prim, spectrum, ox, sq, cw)
        if kind == "glow":
            _k, x, y, r, rgb, a = prim
            r *= sq
            if r < 1.5 or a < 0.01:
                continue
            cx, cy = ox + x * sq, oy + y * sq
            grad = QRadialGradient(cx, cy, r)
            a = min(1.0, a * gain)
            grad.setColorAt(0.0, QColor(rgb[0], rgb[1], rgb[2], int(255 * a)))
            grad.setColorAt(0.5, QColor(rgb[0], rgb[1], rgb[2], int(110 * a)))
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
            p.setPen(QPen(QColor(rgb[0], rgb[1], rgb[2], int(255 * min(1.0, a * gain))), w))
            p.drawEllipse(int(ox + x * sq - r), int(oy + y * sq - r), int(2 * r), int(2 * r))
        else:
            _k, x1, y1, x2, y2, rgb, a, w = prim
            if a < 0.01:
                continue
            p.setPen(QPen(QColor(rgb[0], rgb[1], rgb[2], int(255 * min(1.0, a * gain))), w))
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


_MIST = {}


# one colour per SEDIMENT layer (row), warm to cool, kept distinct but soft
_LAYER_RGB = ((255, 170, 110), (120, 210, 255), (255, 120, 170), (150, 255, 170),
              (255, 225, 120), (170, 140, 255), (120, 255, 230), (255, 150, 90))


def _mist_sprite(rgb):
    """A soft cloud, drawn once per colour (quantised) and then only scaled: cheaper than a gradient per puff."""
    key = (rgb[0] >> 4, rgb[1] >> 4, rgb[2] >> 4)
    img = _MIST.get(key)
    if img is None:
        img = QImage(48, 48, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(0)
        q = QPainter(img)
        g = QRadialGradient(24, 24, 24)
        c = QColor(key[0] * 16 + 8, key[1] * 16 + 8, key[2] * 16 + 8)
        g.setColorAt(0.0, QColor(c.red(), c.green(), c.blue(), 230))
        g.setColorAt(0.4, QColor(c.red(), c.green(), c.blue(), 80))
        g.setColorAt(1.0, QColor(c.red(), c.green(), c.blue(), 0))
        q.setPen(Qt.PenStyle.NoPen)
        q.setBrush(QBrush(g))
        q.drawEllipse(QPointF(24, 24), 24, 24)
        q.end()
        _MIST[key] = img
    return img


def oid_phase(oid) -> float:
    return (oid * 2.399) % 6.283


def _puff(p, x, y, rad, rgb, alpha) -> None:
    """One soft wisp: a faint cloud with no edge (0.10.81a1, Roy: Delay as mist, not balls)."""
    if alpha < 1.0:
        return
    g = QRadialGradient(x, y, rad)
    g.setColorAt(0.0, QColor(rgb[0], rgb[1], rgb[2], min(255, int(alpha))))
    g.setColorAt(0.5, QColor(rgb[0], rgb[1], rgb[2], min(255, int(alpha * 0.4))))
    g.setColorAt(1.0, QColor(rgb[0], rgb[1], rgb[2], 0))
    p.setBrush(QBrush(g))
    p.drawEllipse(QPointF(x, y), rad, rad)


def _paint_hits(p, tide, hits, pr, gain, light, ch, rgb_of) -> None:
    """Per-event tails (RESONANCE strikes, MYCELIUM plantings): Reverb is a slow colour bleed that hangs for a few
    seconds; Delay is faint, slightly offset copies of the event's dots at the real Delay time, as many as
    feedback allows (see tide.Hit)."""
    if hits and pr > 0.02:
        drawn = 0
        for h in hits:
            age = tide.clock - h.born
            r, g, b = rgb_of(h)
            if h.bleed and 0.0 <= age < h.bleed_dur:
                u = age / h.bleed_dur
                a = h.bleed * min(1.0, u / 0.12) * (1.0 - u) ** 1.5 * h.power * pr * gain      # rises fast, hangs, then thins out
                rad = ch * (0.10 + 0.32 * u) * h.size
                if a > 0.01:
                    if light:
                        p.setBrush(QColor(min(255, r + 40), min(255, g + 30), min(255, b + 30), min(255, int(60 * a))))
                    else:
                        g2 = QRadialGradient(h.x * ch, h.y * ch, rad)
                        g2.setColorAt(0.0, QColor(min(255, r + 40), min(255, g + 30), min(255, b + 30), min(255, int(210 * a))))
                        g2.setColorAt(0.6, QColor(r, g, b, min(255, int(110 * a))))
                        g2.setColorAt(1.0, QColor(r, g, b, 0))
                        p.setBrush(QBrush(g2))
                    p.drawEllipse(QPointF(h.x * ch, h.y * ch), rad, rad)
            if h.snap and h.echo_amps and drawn < 300 and h.size <= 1.0:    # MYCELIUM's Delay is the seed wave (see paint_tide)
                for kk, amp in enumerate(h.echo_amps, 1):
                    d = age - kk * h.echo_gap
                    if not 0.0 <= d < 0.9:
                        continue
                    ea = amp * min(1.0, d / 0.06) * (1.0 - d / 0.9) * h.power * pr * gain       # a quick appearance, then it thins out
                    ox, oy = kk * ch * 0.022 * h.size, kk * ch * 0.009 * h.size                    # each echo sits a little further along
                    p.setBrush(QColor(min(255, r + 70), min(255, g + 50), min(255, b + 40), min(255, int(230 * ea / h.size ** 0.7))))     # big tails a little softer
                    if h.size > 1.0:                                              # MYCELIUM: irregular mist, not dots
                        for j, (dx, dy, dv) in enumerate(h.snap):
                            if j % 3:
                                continue
                            jx = math.sin(j * 12.9 + kk * 4.1 + tide.clock * 0.35) * ch * 0.012
                            jy = math.cos(j * 7.7 + kk * 2.3 + tide.clock * 0.27) * ch * 0.012
                            _puff(p, (h.x + dx) * ch + ox + jx, (h.y + dy) * ch + oy + jy,
                                  ch * (0.028 + 0.016 * ((j * 7) % 5) / 4.0) * h.size, (r, g, b), 150 * ea / h.size ** 0.7 * (0.6 + 0.4 * dv))
                        drawn += 10
                        continue
                    for dx, dy, dv in h.snap:
                        er = (1.4 + 3.2 * dv) * h.size
                        p.drawEllipse(QPointF((h.x + dx) * ch + ox, (h.y + dy) * ch + oy), er, er)
                    drawn += len(h.snap)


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
    t.fillRect(trail.rect(), QColor(6, 5, 9, max(3, int(10 - 5 * tide.persistence - 5 * tide.haze))))      # fades; recording makes trails last
    model._trail_n = getattr(model, "_trail_n", 0) + 1
    if model._trail_n % 4 == 0:
        # an 8 bit picture stops fading a few levels above black and leaves a faint scratchy texture; every
        # fourth frame take two levels off everything (Difference) and put the black back (Lighten)
        t.setCompositionMode(QPainter.CompositionMode.CompositionMode_Difference)
        t.fillRect(trail.rect(), QColor(2, 2, 2))
        t.setCompositionMode(QPainter.CompositionMode.CompositionMode_Lighten)
        t.fillRect(trail.rect(), BG)
    t.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
    gain = tide.gain * tide.fade() * (1.0 + 0.2 * tide.climate_energy)                 # fades as instruments leave, dark when nothing plays
    swell = (0.75 + 0.25 * tide.level) * gain * (0.93 + 0.07 * tide.pulse()) * tide.threads_vis   # breathes with Tempo
    amber = (255, 205, 150)
    pens = []                               # [place across the picture][how lit by SEDIMENT's layers: 0..3]
    for i in range(32):
        r, g, b = tide.palette(i / 31.0)
        row = []
        for lv in range(4):
            k = 0.7 * lv / 3.0              # lit threads warm toward amber and shine a little more
            row.append(QPen(QColor(int(r + (amber[0] - r) * k), int(g + (amber[1] - g) * k), int(b + (amber[2] - b) * k),
                                   min(255, int((200 + 18 * lv) * swell))), (1.8 + 0.3 * lv) * ch / 540.0))
        pens.append(row)
    inv = 31.99 / ASPECT
    for th in tide.threads[:tide.live_count()]:
        t.setPen(pens[min(31, int(th.x * inv))][min(3, int(th.lit * 3.99))])     # colour follows where the thread is
        t.drawLine(int(th.px * ch), int(th.py * ch), int(th.x * ch), int(th.y * ch))
    t.end()

    p = QPainter(canvas)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.drawImage(0, 0, trail)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
    p.setPen(Qt.PenStyle.NoPen)
    # PRISM: its spectrum, lowest band on the left: a soft haze of the eight band colours behind the
    # field and a row of small bars along the bottom, each as tall as that band is loud
    light = model.light                    # the cheap look: no full-picture wash, no soft glows
    if tide.have_prism:
        from .tide import BAND_RGB
        # a whole-field wash of the band colours, then tall soft curtains of light that rise from the bottom,
        # one per band, as high as that band is loud and swaying slowly: the spectrum, unmistakable
        grad = QLinearGradient(0, 0, cw, 0)
        for c, (r, g, b) in enumerate(BAND_RGB):
            grad.setColorAt((c + 0.5) / 8.0, QColor(r, g, b, min(255, int(70 * gain * tide.band_shown[c]))))
        grad.setColorAt(0.0, QColor(*BAND_RGB[0], min(255, int(70 * gain * tide.band_shown[0]))))
        grad.setColorAt(1.0, QColor(*BAND_RGB[7], min(255, int(70 * gain * tide.band_shown[7]))))
        if not light:
            p.fillRect(0, 0, cw, ch, QBrush(grad))
        spread = 0.55 * tide.haze                                   # Reverb: each band bleeds into its neighbours
        bs = [max(v, spread * max(tide.band_shown[max(0, c - 1)], tide.band_shown[min(7, c + 1)]))
              for c, v in enumerate(tide.band_shown)]
        for c, (r, g, b) in enumerate(BAND_RGB):
            lv = bs[c]
            if lv < 0.03:
                continue
            sway = math.sin(tide.flow_t * 0.35 + c * 1.3) * cw * 0.015
            xc = cw * (c + 0.5) / 8.0 + sway
            op, am, way = tide.op_amount(c)
            wide, tall, crisp, dy = 1.15 * (1.0 + 0.5 * tide.haze), 0.35 + 0.65 * lv, 0.55, 0.0
            if op == 1:                                             # Freeze: narrow, hard-edged crystal
                wide, crisp = 0.8, 0.9
            elif op == 2:                                           # Stretch: very wide and low
                wide, tall = 1.15 + 0.9 * am, tall * (1.0 - 0.35 * am)
            elif op == 3:                                           # Pitch: the mound rides up and down
                dy = math.sin(tide.flow_t * 0.6 + c * 0.8) * ch * 0.12 * am - way * ch * 0.15 * am
            elif op == 4:                                           # Smear: a wide soft ghost beside it
                wide = 1.15 + 0.5 * am
            elif op == 5:                                           # Pulse: swells on every beat
                tall *= 1.0 + 0.35 * am * tide.pulse()
            elif op == 7:                                           # Regenerate: grows from the bottom, again and again
                tall *= 0.4 + 0.6 * ((tide.beats / 4.0 + c * 0.125) % 1.0) ** 0.7 if am > 0.05 else 1.0
            p.save()                                                # a soft mound of light rising from the bottom
            p.translate(xc, ch + dy)
            p.scale(cw / 8.0 * wide, ch * tall)
            cg = QRadialGradient(0, 0, 1.0)
            cg.setColorAt(0.0, QColor(r, g, b, min(255, int(130 * lv * gain))))
            cg.setColorAt(crisp, QColor(r, g, b, min(255, int((60 + 40 * (crisp - 0.55)) * lv * gain))))
            cg.setColorAt(1.0, QColor(r, g, b, 0))
            p.setBrush(QBrush(cg))
            p.drawEllipse(QPointF(0, 0), 1.0, 1.0)
            if op == 4:                                             # the smear's ghost
                p.drawEllipse(QPointF(0.45 * math.sin(tide.flow_t * 0.3 + c), -0.1), 1.0, 1.0)
            p.restore()
            if am > 0.05 and op in (2, 3, 5, 7):
                bx = cw * c / 8.0
                if op == 2:                                         # Stretch: long horizontal streaks of light
                    for k in range(4):
                        yy = ch * (0.25 + 0.5 * ((k * 0.27 + tide.flow_t * 0.03 + c * 0.1) % 1.0))
                        sx = (tide.flow_t * 40.0 + k * 90.0 + c * 30.0) % (cw * 0.25)
                        x0, x1 = bx - sx * 0.3, bx + cw / 8.0 * 1.6 + sx * 0.3
                        p.setPen(QPen(QBrush(_faded(x0, x1, r, g, b, int(130 * am * gain))), 1.4))
                        p.drawLine(QPointF(x0, yy), QPointF(x1, yy + math.sin(tide.flow_t * 0.3 + k) * ch * 0.01))
                elif op == 3:                                       # Pitch: a bright line sliding up (or down)
                    ph = (tide.flow_t * 0.12) % 1.0
                    yy = ch * (1.0 - ph) if way > 0 else ch * ph
                    for back in (0, 1, 2):                          # the line and two fainter ghosts behind it
                        yb = yy + (back * ch * 0.025 * (1 if way > 0 else -1))
                        p.setPen(QPen(QBrush(_faded(bx, bx + cw / 8.0, r, g, b, int((190 - 60 * back) * am * gain))), 2.6 - 0.6 * back))
                        p.drawLine(QPointF(bx, yb), QPointF(bx + cw / 8.0, yb))
                elif op == 5:                                       # Pulse: a ring leaves the mound on every beat
                    grow = tide.beat
                    p.setBrush(Qt.BrushStyle.NoBrush)
                    p.setPen(QPen(QColor(r, g, b, min(255, int(200 * am * (1.0 - grow) * gain))), 2.4))
                    rr = cw / 8.0 * (0.4 + 1.6 * grow)
                    p.drawEllipse(QPointF(xc, ch * 0.9), rr, rr * 0.7)
                elif op == 7:                                       # Regenerate: sparks rise from the bottom
                    for k in range(6):
                        ph = (tide.beats / 6.0 + k * 0.17 + c * 0.05) % 1.0
                        p.setPen(Qt.PenStyle.NoPen)
                        p.setBrush(QColor(r, g, b, min(255, int(200 * am * (1.0 - ph) * gain))))
                        p.drawEllipse(QPointF(xc + math.sin(k * 2.3 + c) * cw * 0.03, ch * (1.0 - 0.8 * ph)), 2.6, 2.6)
                p.setPen(Qt.PenStyle.NoPen)
            if op == 6 and am > 0.05:                               # Scatter: a few dots thrown off the mound
                for k in range(9):
                    ph = tide.flow_t * 0.4 + c * 1.7 + k * 1.3
                    p.setBrush(QColor(r, g, b, min(255, int(150 * lv * gain))))
                    p.drawEllipse(QPointF(xc + math.sin(ph * 1.3) * cw * 0.06, ch * (0.9 - 0.7 * lv * ((ph * 0.37) % 1.0))), 3.2, 3.2)
        for h in tide.band_hits:                                    # Delay: faint copies of a band's light, at the Delay time
            c = int(h.x)
            r, g, b = BAND_RGB[c]
            age = tide.clock - h.born
            for kk, amp in enumerate(h.echo_amps, 1):
                if light and kk > 1:
                    break
                d = age - kk * h.echo_gap
                if not 0.0 <= d < 0.9:
                    continue
                ea = amp * min(1.0, d / 0.06) * (1.0 - d / 0.9) * h.power * gain
                p.save()
                p.translate(cw * (c + 0.5) / 8.0 + kk * cw * 0.016, ch)
                p.scale(cw / 8.0 * 0.9, ch * (0.3 + 0.55 * h.power))
                eg = QRadialGradient(0, 0, 1.0)
                eg.setColorAt(0.0, QColor(r, g, b, min(255, int(190 * ea))))
                eg.setColorAt(0.6, QColor(r, g, b, min(255, int(80 * ea))))
                eg.setColorAt(1.0, QColor(r, g, b, 0))
                p.setBrush(QBrush(eg))
                p.drawEllipse(QPointF(0, 0), 1.0, 1.0)
                p.restore()
    # SEDIMENT: each memory row is a slow warm current that meanders across the picture; the threads
    # ride it (see Tide.step). A very soft wide stroke marks where it runs.
    if tide.rib_alpha > 0.02 and tide.r_shown and not light:
        rows = len(tide.r_shown)
        for r, row in enumerate(tide.r_shown):
            if not row:
                continue
            mean = sum(row) / len(row)
            a = min(255, int(34 * mean * tide.rib_alpha * gain * (1.0 + 0.4 * tide.haze)))     # Reverb: a little brighter
            if a < 2:
                continue
            pts = [QPointF(cw * i / 24, ch * tide.stream(r, rows, i / 24, tide.flow_t)[0]) for i in range(25)]
            p.setBrush(Qt.BrushStyle.NoBrush)
            if tide.haze > 0.05:                                       # Reverb (0.10.83a1): a much wider, softer halo round each current
                halo = QPen(QColor(255, 195, 140, min(255, int(a * 0.3 * tide.haze))))
                halo.setWidthF(ch * (0.16 + 0.12 * tide.haze))
                halo.setCapStyle(Qt.PenCapStyle.RoundCap)
                halo.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                p.setPen(halo)
                p.drawPolyline(pts)
            pen = QPen(QColor(255, 195, 140, a))
            pen.setWidthF(ch * 0.1 * (1.0 + 0.5 * tide.haze))
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            p.drawPolyline(pts)
            p.setPen(Qt.PenStyle.NoPen)
    # SEDIMENT and Delay (0.10.84a1, Roy: one differently coloured glow on EVERY ribbon, one per sound layer, not orbs):
    # each layer's ribbon sends a soft comet (a streak of fading glow, not a ball) along its own current in its own colour.
    # A glow leaves the layer's playhead (or the left edge) every Delay time (0.5 to 2 s), a run of up to four fainter by
    # the feedback, then a rest; more feedback means a longer, slower trip (4 to 8 s).
    if tide.rib_alpha > 0.02 and tide.r_shown and tide.echo >= 0.04:
        rows = len(tide.r_shown)
        spacing = min(2.0, max(0.5, 0.05 * 40.0 ** tide.echo_time))
        runlen = 1 + int(3.0 * tide.echo_fb)
        life = 4.0 + 4.0 * tide.echo_fb
        fb = 0.85 * tide.echo_fb
        heads = {}
        for hr, along, _amt in tide.playheads:
            heads.setdefault(hr, along)
        tail = 3 if light else 7                                          # pieces in a comet's streak
        budget = 40 if light else 190
        p.setPen(Qt.PenStyle.NoPen)
        for r, row in enumerate(tide.r_shown[:8]):
            if not row:
                continue
            mean = sum(row) / len(row)
            rgb = _LAYER_RGB[r % len(_LAYER_RGB)]
            sprite = _mist_sprite(rgb)
            x0 = heads.get(r)
            dirn = 1 if r % 2 == 0 else -1                                # neighbours run opposite ways
            start_x = clamp01(x0) if x0 is not None else (0.0 if dirn > 0 else 1.0)
            ph = tide.echo_phase - r * 0.29                          # waves counted, not clock time: Delay time turns bend it, no jumps
            newest = int(ph)
            for n in range(newest, newest - int(life / spacing) - 1, -1):
                rank = n % (runlen + 1)
                if rank == 0:
                    continue
                age = (ph - n) * spacing
                if not 0.0 <= age < life or budget <= 0:
                    continue
                amp = tide.echo * (fb ** (rank - 1) if rank > 1 else 1.0)
                u = age / life
                env = min(1.0, u / 0.1) * (1.0 - u) ** 1.2
                if amp * env < 0.02:
                    continue
                for k in range(tail):                                     # head first, then fainter, smaller pieces behind it
                    uk = u - k * 0.022
                    if uk < 0:
                        break
                    xn = start_x + dirn * uk * 1.1
                    if not 0.0 <= xn <= 1.0:
                        continue
                    yc = tide.stream(r, rows, xn, tide.flow_t)[0]
                    f = 1.0 - k / tail
                    sz = ch * (0.05 + 0.05 * u) * (0.55 + 0.45 * f)
                    p.setOpacity(min(1.0, 0.9 * amp * env * f * (0.5 + mean) * tide.rib_alpha * gain))
                    p.drawImage(QRectF(xn * cw - sz * 1.5, yc * ch - sz, 3 * sz, 2 * sz), sprite)
                    budget -= 1
        p.setOpacity(1.0)
    # MYCELIUM: each organism sends slow blooms of its own colour that grow towards the whole picture while they
    # fade to almost nothing (about 16 bars of Tempo each)
    pm = tide.pres["mycelium"]
    if tide.blooms and pm > 0.02 and not light:
        p.setPen(Qt.PenStyle.NoPen)
        for oid, bx, by, rgb in tide.blooms:
            phase, size, op_ = tide.bloom_state(oid)
            a = 120.0 * op_ * pm * gain * (1.0 + 0.5 * tide.haze)
            if a < 1.0:
                continue
            br, bg, bb = tide.spectrum(bx / ASPECT, rgb) if tide.have_prism else rgb
            rad = size * ch * (1.0 + 0.4 * tide.haze)                       # Reverb: softer, larger blooms
            g = QRadialGradient(bx * ch, by * ch, rad)
            g.setColorAt(0.0, QColor(br, bg, bb, int(min(255, a * 0.35))))
            g.setColorAt(0.8, QColor(br, bg, bb, int(min(255, a * 0.8))))
            g.setColorAt(1.0, QColor(br, bg, bb, 0))
            p.setBrush(QBrush(g))
            p.drawEllipse(QPointF(bx * ch, by * ch), rad, rad)
    # Delay (0.10.68a1): up to three faint echoes, as many as Delay feedback allows; none while the send is off
    echoes = 0 if tide.echo < 0.04 else 1 + int(2.0 * tide.echo_fb + 0.5)
    if light:
        echoes = min(echoes, 1)
    echo_a = 0.4 + 0.45 * tide.echo_fb * min(1.0, tide.echo * 1.5)
    echo_dx = ch * (0.012 + 0.04 * tide.echo_time)                      # further apart for a longer Delay time
    # MYCELIUM and the effects, always visible while they are on (0.10.79a1, Roy: hard to tell on from off): Reverb puts a
    # soft aura round every organism, Delay a few crisp ghost copies of its spore ring that shimmer at the Delay time.
    if tide.blooms and pm > 0.02:
        gap = 0.05 * 40.0 ** tide.echo_time
        for _oid, bx, by, rgb in tide.blooms:
            br, bg, bb = tide.spectrum(bx / ASPECT, rgb) if tide.have_prism else rgb
            if tide.haze > 0.03:                                              # Reverb: a soft aura, no edges
                arad = ch * (0.07 + 0.11 * tide.haze)
                if light:
                    p.setBrush(QColor(br, bg, bb, min(255, int(110 * tide.haze * pm * gain))))
                else:
                    ag = QRadialGradient(bx * ch, by * ch, arad)
                    ag.setColorAt(0.0, QColor(br, bg, bb, min(255, int(190 * tide.haze * pm * gain))))
                    ag.setColorAt(0.55, QColor(br, bg, bb, min(255, int(90 * tide.haze * pm * gain))))
                    ag.setColorAt(1.0, QColor(br, bg, bb, 0))
                    p.setBrush(QBrush(ag))
                p.drawEllipse(QPointF(bx * ch, by * ch), arad, arad)
        # Delay (0.10.82a1, Roy): a second, misty wave leaves every seed in all directions and spreads across the whole
        # picture until it meets the edge and fades. Waves leave every Delay time (at least half a second apart so they stay
        # distinct), a run of as many as Delay feedback allows, each fainter by the feedback, then a rest; higher
        # feedback also lets them travel longer.
        if tide.echo >= 0.04:
            fb = 0.85 * tide.echo_fb
            spacing = min(2.0, max(0.5, gap))
            runlen = 1 + int(3.0 * tide.echo_fb)
            life = 3.0 + 5.0 * tide.echo_fb
            edge = math.hypot(ASPECT, 1.0) * ch
            budget = 40 if light else 130
            p.setPen(Qt.PenStyle.NoPen)
            for oid, bx, by, rgb in tide.blooms[:4 if light else 6]:
                br, bg, bb = tide.spectrum(bx / ASPECT, rgb) if tide.have_prism else rgb
                sprite = _mist_sprite((min(255, br + 40), min(255, bg + 35), min(255, bb + 30)))
                phase = oid_phase(oid)
                ph = tide.echo_phase - phase / 2.0                           # waves counted, not clock time (0.10.86a1): Delay time turns bend it smoothly
                newest = int(ph)
                for n in range(newest, newest - int(life / spacing) - 1, -1):
                    rank = n % (runlen + 1)
                    if rank == 0:
                        continue                                              # the rest between runs
                    age = (ph - n) * spacing
                    if not 0.0 <= age < life or budget <= 0:
                        continue
                    amp = tide.echo * fb ** (rank - 1) if rank > 1 else tide.echo
                    u = age / life
                    env = min(1.0, u / 0.08) * (1.0 - u) ** 1.4
                    if amp * env < 0.02:
                        continue
                    m = 7 if light else 14
                    for i in range(m):
                        if math.sin(i * 5.3 + n * 2.9 + oid) > 0.5:          # gaps: never a tidy ring
                            continue
                        ang = i * 6.283 / m + math.sin(n * 1.7 + oid) * 0.6 + math.sin(i * 2.3 + n) * 0.18
                        rad = edge * u ** 0.85 * (1.0 + 0.12 * math.sin(i * 3.1 + n * 1.3 + tide.clock * 0.3))
                        sz = ch * (0.09 + 0.17 * u) * (0.8 + 0.4 * math.sin(i * 1.9 + n))
                        p.setOpacity(min(1.0, 0.30 * amp * env * pm * gain * (0.7 + 0.3 * math.sin(i * 2.1 + tide.clock * 0.4))))
                        p.drawImage(QRectF(bx * ch + rad * math.cos(ang) - sz, by * ch + rad * math.sin(ang) - sz, 2 * sz, 2 * sz), sprite)
                        budget -= 1
            p.setOpacity(1.0)
    # RESONANCE: dots on the nodal lines of the ringing modes
    if tide.dots:
        k = tide.res_amount
        n_halo = 0
        for x, y, v in tide.dots:
            r, g, b = tide.palette(x / ASPECT)
            p.setBrush(QColor(min(255, r + 70), min(255, g + 50), min(255, b + 40), min(255, int(140 * v * k * gain))))
            rad = (1.0 + 2.2 * v) * (1.0 + 0.5 * tide.haze)                 # Reverb: dots a little larger
            p.drawEllipse(QPointF(x * ch, y * ch), rad, rad)
    # RESONANCE hits (0.10.72a1, Roy): each strike keeps its own tails; MYCELIUM plantings do too (0.10.77a1)
    _paint_hits(p, tide, tide.hits, tide.pres["resonance"], gain, light, ch, lambda h: tide.palette(h.x / ASPECT))
    _paint_hits(p, tide, tide.myc_hits, tide.pres["mycelium"], gain, light, ch, lambda h: tide.spectrum(h.x / ASPECT, h.rgb) if tide.have_prism else h.rgb)
    # ORBITAL: a faint glow where each well sits, so you can see what bends the flow
    for x, y, st in tide.wells:
        wr, wg, wb = tide.spectrum(x / ASPECT, (150, 215, 235))
        wrad = (34 * st + 8) * ch / 540.0 * (1.0 + 1.3 * tide.haze)       # Reverb: wider, softer glows
        if light:                                   # a flat, faint disc instead of a soft glow
            p.setBrush(QColor(wr, wg, wb, min(255, int(45 * min(1.0, st) * gain))))
            p.drawEllipse(QPointF(x * ch, y * ch), wrad * 0.6, wrad * 0.6)
            continue
        g = QRadialGradient(x * ch, y * ch, wrad)
        g.setColorAt(0, QColor(wr, wg, wb, min(255, int(110 * (1.0 + 0.5 * tide.haze) * min(1.0, st) * gain))))
        g.setColorAt(1, QColor(wr, wg, wb, 0))
        p.setBrush(QBrush(g))
        p.drawEllipse(QPointF(x * ch, y * ch), wrad, wrad)
        for e in range(1, echoes + 1):                                     # Delay: fainter, smaller copies trail behind
            ea = echo_a ** e * min(1.0, st)
            g = QRadialGradient(x * ch + e * echo_dx * 3.0, y * ch + e * echo_dx * 1.2, wrad * (1.0 - 0.15 * e))
            g.setColorAt(0, QColor(wr, wg, wb, min(255, int(130 * ea * gain))))
            g.setColorAt(1, QColor(wr, wg, wb, 0))
            p.setBrush(QBrush(g))
            p.drawEllipse(QPointF(x * ch + e * echo_dx * 3.0, y * ch + e * echo_dx * 1.2), wrad * (1.0 - 0.15 * e), wrad * (1.0 - 0.15 * e))
    # MYCELIUM: the spores and filaments, as in the characters look (Roy likes it)
    draw_prims(p, tide.myc_prims(), min(cw, ch), cw, ch, gain, tide.spectrum if tide.have_prism else None)
    p.end()


def clamp01(v: float) -> float:
    return 0.0 if v < 0.0 else 1.0 if v > 1.0 else v
