"""The instrument picture (Stage 1, milestone 1D): the large area of the performance
screen (DESIGN_SPEC.md §8, about three quarters of the screen).

It draws the active instrument's `visual_state()` from the snapshot and redraws only
when that state changes, so it costs nothing while nothing happens. Each instrument
will get its own picture in its own stage; in Stage 1:
- the test voice shows the 8 x 8 pads, held pads lit, C notes outlined;
- a placeholder shows the instrument's name in its colour and says it is not built yet;
- MYCELIUM (2A) shows its living field: each organism a circle in its species colour,
  larger with more energy, fading in old age, ringed when frozen, outlined when
  selected; residues are faint rings. Tapping the field plants, selects and (held)
  removes, like the pads; buttons at the side choose the species and freeze.
  From 2C, seedlings spread from a parent show as hollow rings joined to it by a
  dotted line until they take hold. From 2E the ground colour follows the resources
  setting and a soft halo round each organism shows the reverb send.
- From the 2G follow-up, neighbours of different species that react to each other
  are joined by a faint solid line in their mixed colours.
- ORBITAL (OR-A) shows its space: the sun in the middle, each object a dot in its
  family colour with a fading trail, the selected one ringed. Tapping works like a pad.
  From OR-B a white ripple spreads where a note plays.
- From 2G, for every instrument: while a knob or fader is moved, a band along the
  bottom of the picture names it and shows its value, in its species' colour when it
  belongs to one species; in MYCELIUM the organisms of that species are ringed.

No decorative animation (spec §8). It can be turned off on the System page.
"""

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from . import theme
from .home import rgb
from .widgets import _font, fit_text




class InstrumentPicture(QWidget):
    #: (name, value) for the instrument: ("pad", (x, y, pressed)), ("freeze", True),
    #: ("species", index). The window passes them on to the control thread.
    touched = Signal(str, object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.scale = 1.0
        self.name = ""
        self.colour = (120, 120, 120)
        self.visual: dict = {}
        self.adjusting: tuple = ()
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumHeight(int(theme.MIN_TOUCH * 3))
        self._pressed_cell = None
        self._drag = None                   # OR-E: ((x0, y0), (x1, y1)) in grid units
        self._chips: dict = {}              # name -> QRectF, from the last drawing

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.update()

    def show_state(self, name: str, colour: tuple, visual: dict, adjusting: tuple = ()) -> None:
        adjusting = tuple(adjusting)
        if (name, colour, visual, adjusting) != (self.name, self.colour, self.visual, self.adjusting):
            self.name, self.colour, self.visual = name, colour, dict(visual)
            self.adjusting = adjusting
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
        elif "field" in self.visual:
            self._field(p, r)
        elif "strata" in self.visual:
            self._strata(p, r)
        elif "space" in self.visual:
            self._space(p, r)
        elif "sculpt" in self.visual:
            self._sculpt(p, r)
        elif "prism" in self.visual:
            self._prism(p, r)
        elif "held" in self.visual:
            self._pads(p, r)
        else:
            p.setPen(QColor(theme.TEXT_DIM))
            p.setFont(_font(theme.BASE_FONT * 1.2 * self.scale))
            p.drawText(r, Qt.AlignCenter, self.name)
        if self.adjusting:
            self._cue(p, r)
        p.end()

    LAYER_COLOURS = ((64, 200, 190), (236, 96, 128), (150, 120, 245), (150, 225, 90))

    def _strata_areas(self, r: QRectF) -> tuple:
        """(fossil column, bands, labels) rectangles for SEDIMENT's picture."""
        pad = 12 * self.scale
        stone_w = 78 * self.scale
        label_w = 104 * self.scale
        inner = r.adjusted(pad, pad, -pad, -pad * 3)
        stones = QRectF(inner.left(), inner.top(), stone_w, inner.height())
        bands = QRectF(stones.right() + pad, inner.top(),
                       inner.width() - stone_w - label_w - 2 * pad, inner.height())
        labels = QRectF(bands.right() + pad, inner.top(), label_w, inner.height())
        return stones, bands, labels

    def _strata(self, p: QPainter, r: QRectF) -> None:
        """SEDIMENT (SD-E): a cross-section of earth. Eight bands, newest at the top, laid
        out as the pads are (oldest at the left of each band); each draws its waveform in
        earth to ochre, paler and grainier with Erosion the older it is. Playing layers
        glow in their colours where they read; fossils sit as gold stones down the left
        with their length. Touching a band plays it like the pad under it; touching a
        stone plays that fossil. The time each band covers is written beside it."""
        v = self.visual
        slices = v.get("strata", ())
        wave = v.get("wave", ())
        erosion = float(v.get("erosion", 0.0))
        length = float(v.get("memory_length", 120.0))
        stones, area, labels = self._strata_areas(r)
        band_h = area.height() / 8
        cell_w = area.width() / 8
        p.setFont(_font(theme.BASE_FONT * 0.9 * self.scale))
        marks = v.get("marks", ())
        for y in range(8):
            top = area.top() + y * band_h
            band = QRectF(area.left(), top, area.width(), band_h - 2)
            depth = y / 7
            wear = erosion * depth                        # older bands wear more
            ground = QColor(int(34 - 12 * depth), int(25 - 9 * depth), int(18 - 6 * depth))
            p.setPen(Qt.NoPen)
            p.setBrush(ground)
            p.drawRect(band)
            # each pad's brightness as a faint wash, so the pads can be found by eye
            for x in range(8):
                level, bright = slices[y * 8 + x] if y * 8 + x < len(slices) else (0.0, 0.0)
                b = max(0.0, min(1.0, bright))
                c = QColor(int(60 + 176 * b), int(34 + 136 * b), int(16 + 48 * b), int(70 * level))
                p.setBrush(c)
                p.drawRect(QRectF(area.left() + x * cell_w, top, cell_w, band_h - 2))
            # the waveform
            row = wave[y] if y < len(wave) else ()
            n = len(row) or 1
            col_w = area.width() / n
            mid = top + (band_h - 2) / 2
            for c_i, level in enumerate(row):
                if level <= 0:
                    continue
                pad_bright = slices[y * 8 + min(7, c_i * 8 // n)][1] if slices else 0.5
                b = max(0.0, min(1.0, pad_bright))
                base = (60 + 176 * b, 34 + 136 * b, 16 + 48 * b)
                pale = (196, 184, 160)
                colour = QColor(*[int(cc + (pc - cc) * wear * 0.7) for cc, pc in zip(base, pale)])
                h = level * (band_h - 6) / 2
                x0 = area.left() + c_i * col_w
                p.setBrush(colour)
                if wear < 0.05:
                    p.drawRect(QRectF(x0 + 0.5, mid - h, max(1.0, col_w - 1), 2 * h))
                else:                                      # grainy: crumbled into specks
                    step = max(2.0, 3 * self.scale)
                    k = 0
                    yy = mid - h
                    while yy < mid + h:
                        if ((c_i * 7919 + k * 104729 + y * 31) % 100) >= wear * 70:
                            p.drawRect(QRectF(x0 + 0.5, yy, max(1.0, col_w - 1), step - 1))
                        yy += step
                        k += 1
            # pad edges, faint, as touch targets
            p.setPen(QPen(QColor(255, 255, 255, 14), 1))
            for x in range(1, 8):
                xx = area.left() + x * cell_w
                p.drawLine(QPointF(xx, top), QPointF(xx, top + band_h - 2))
            # the layers playing in this band
            for index, by, a, b, fossil, pressure in marks:
                if by != y:
                    continue
                c = self.LAYER_COLOURS[index % 4]
                x0 = area.left() + a * area.width()
                x1 = area.left() + b * area.width()
                glow = QColor(*c, int(60 + 60 * pressure))
                p.setPen(Qt.NoPen)
                p.setBrush(glow)
                p.drawRect(QRectF(x0, top, max(3.0, x1 - x0), band_h - 2))
                p.setPen(QPen(QColor(*c), max(2.0, 3 * self.scale)))
                xm = (x0 + x1) / 2
                p.drawLine(QPointF(xm, top + 2), QPointF(xm, top + band_h - 4))
            newest, oldest = y * length / 8, (y + 1) * length / 8
            text = "now to %.0f s ago" % oldest if y == 0 else "%.0f to %.0f s ago" % (newest, oldest)
            p.setPen(QColor(theme.TEXT_DIM))
            p.drawText(QRectF(labels.left(), top, labels.width(), band_h),
                       Qt.AlignVCenter | Qt.AlignLeft, text)
        # fossils: eight stones down the left
        kept = dict(v.get("fossils", ()))
        playing = {f: i for i, by, a, b, f, pr in marks if f >= 0}
        stone_h = stones.height() / 8
        p.setFont(_font(theme.BASE_FONT * 0.8 * self.scale))
        for slot in range(8):
            rect = QRectF(stones.left(), stones.top() + slot * stone_h, stones.width(),
                          stone_h - 4 * self.scale)
            radius = rect.height() / 2
            if slot in kept:
                p.setBrush(QColor(214, 160, 40))
                p.setPen(QPen(QColor(*self.LAYER_COLOURS[playing[slot] % 4]), 3 * self.scale)
                         if slot in playing else Qt.NoPen)
                p.drawRoundedRect(rect, radius, radius)
                p.setPen(QColor("#1a1408"))
                p.drawText(rect, Qt.AlignCenter, f"{slot + 1}  {kept[slot]:.1f} s")
            else:
                p.setBrush(QColor(28, 22, 14))
                p.setPen(QPen(QColor(70, 56, 30), 1))
                p.drawRoundedRect(rect, radius, radius)
                p.setPen(QColor(90, 76, 50))
                p.drawText(rect, Qt.AlignCenter, str(slot + 1))
        filled = float(v.get("memory_filled", 0.0))
        if not v.get("listening"):
            note = "Not listening: no audio input yet."
        elif v.get("still"):
            note = "Holding still: the map has stopped; the memory keeps recording."
        else:
            note = ("Touch a band to bring that moment back, a gold stone to play a fossil. "
                    f"{filled:.0f} of 120 s recorded.")
        p.setPen(QColor(theme.TEXT_DIM))
        p.setFont(_font(theme.BASE_FONT * 0.9 * self.scale))
        p.drawText(QRectF(stones.left(), area.bottom() + 4, r.width(), 12 * self.scale * 2.5),
                   Qt.AlignLeft | Qt.AlignVCenter, note)

    def _strata_hit(self, pos) -> tuple | None:
        """("pad", x, y) or ("fossil", slot) under a touch on SEDIMENT's picture."""
        stones, area, _ = self._strata_areas(QRectF(self.rect()).adjusted(1, 1, -1, -1))
        if area.contains(pos):
            x = int((pos.x() - area.left()) / (area.width() / 8))
            y = int((pos.y() - area.top()) / (area.height() / 8))
            return ("pad", max(0, min(7, x)), max(0, min(7, y)))
        if stones.contains(pos):
            return ("fossil", max(0, min(7, int((pos.y() - stones.top()) / (stones.height() / 8)))))
        return None

    def adjusting_colour(self) -> QColor:
        species = self.adjusting[2] if len(self.adjusting) > 2 else None
        palette = self.visual.get("palette", ())
        if species is not None and 0 <= species < len(palette):
            return QColor(*palette[species][1])
        return QColor(theme.TEXT)

    def _cue(self, p: QPainter, r: QRectF) -> None:
        """The control being moved (2G): its name and value, in its colour."""
        name, value = self.adjusting[0], self.adjusting[1]
        waiting = len(self.adjusting) > 3 and self.adjusting[3]
        colour = self.adjusting_colour()
        h = theme.BASE_FONT * 2.6 * self.scale
        if "field" in self.visual:              # over the bottom of the field, clear of the buttons
            left, top, cell = self._grid(r)
            band = QRectF(left + cell * 0.25, top + cell * 8 - h - cell * 0.25, cell * 7.5, h)
        else:
            band = QRectF(r.left() + r.width() * 0.2, r.bottom() - h - 10 * self.scale,
                          r.width() * 0.6, h)
        back = QColor(theme.PANEL)
        back.setAlpha(230)
        p.setPen(QPen(colour, max(1.0, 2 * self.scale)))
        p.setBrush(back)
        p.drawRoundedRect(band, 8 * self.scale, 8 * self.scale)
        p.setPen(colour)
        p.setFont(_font(theme.BASE_FONT * 1.25 * self.scale, bold=True))
        text = f"{name}   {value}" + ("   (move to take over)" if waiting else "")
        p.drawText(band, Qt.AlignCenter, text)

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

    # ORBITAL (OR-A) -----------------------------------------------------------------

    def _space(self, p: QPainter, r: QRectF) -> None:
        """ORBITAL: the 8 x 8 space seen from above, the sun in the middle, each object
        a dot in its family colour (larger when faster) with a fading trail; the
        selected object is ringed. Tapping places, selects and (after Clear) removes,
        like the pads."""
        v = self.visual
        size = v.get("space", 8)
        colours = v.get("family_colours", ())
        left, top, cell = self._grid(r)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(6, 10, 26))
        p.drawRoundedRect(QRectF(left, top, cell * size, cell * size), cell * 0.2, cell * 0.2)
        p.setPen(QPen(QColor(18, 26, 52), max(1.0, self.scale)))
        for i in range(size + 1):
            p.drawLine(QPointF(left + i * cell, top), QPointF(left + i * cell, top + size * cell))
            p.drawLine(QPointF(left, top + i * cell), QPointF(left + size * cell, top + i * cell))
        if v.get("clearing"):                   # Clear is armed: a red edge
            p.setPen(QPen(QColor(220, 60, 60), max(2.0, 3 * self.scale)))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(QRectF(left, top, cell * size, cell * size), cell * 0.2, cell * 0.2)

        def at(x, y):
            return QPointF(left + x * cell, top + y * cell)

        sx, sy = v.get("sun", (size / 2, size / 2))
        for k, alpha in ((1.1, 40), (0.8, 90), (0.55, 255)):
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(150, 215, 225, alpha))
            p.drawEllipse(at(sx, sy), cell * k, cell * k)
        for slot, radius in v.get("locked", ()):          # OR-C: a locked orbit's circle
            family = slot // 2
            c = colours[family] if family < len(colours) else (200, 200, 200)
            pen = QPen(QColor(c[0], c[1], c[2], 70), max(1.0, self.scale))
            pen.setStyle(Qt.DashLine)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(at(sx, sy), cell * radius, cell * radius)
        for fx, fy, repel in v.get("forces", ()):        # OR-C: attractors white, repulsors red
            colour = QColor(235, 60, 50) if repel else QColor(235, 235, 235)
            p.setPen(QPen(colour, max(1.5, 2.5 * self.scale)))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(at(fx, fy), cell * 0.32, cell * 0.32)
            colour.setAlpha(60)
            p.setPen(QPen(colour, max(1.0, self.scale)))
            p.drawEllipse(at(fx, fy), cell * 0.55, cell * 0.55)
        for (ax, ay), (bx, by) in v.get("links", ()):     # OR-I3: a soft line between linked objects
            p.setPen(QPen(QColor(220, 220, 235, 115), max(1.5, 2 * self.scale)))
            p.drawLine(at(ax, ay), at(bx, by))
        p.setPen(Qt.NoPen)
        for family, points in v.get("trails", ()):
            c = colours[family] if family < len(colours) else (200, 200, 200)
            for x, y, age in points:
                fade = max(0.0, 1.0 - age)
                p.setBrush(QColor(c[0], c[1], c[2], int(140 * fade)))
                p.drawEllipse(at(x, y), cell * 0.08, cell * 0.08)
        for family, px, py, age in v.get("passes", ()):   # OR-E: where it last passed closest
            c = colours[family] if family < len(colours) else (200, 200, 200)
            k = max(0.0, 1.0 - age / 6.0)
            p.setPen(QPen(QColor(c[0], c[1], c[2], int(110 * k)), max(1.0, self.scale)))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(at(px, py), cell * 0.22, cell * 0.22)
        for fx, fy, age in v.get("flashes", ()):          # OR-B: a note plays here
            k = max(0.0, 1.0 - age / 0.45)
            p.setPen(QPen(QColor(255, 255, 255, int(200 * k)), max(1.5, 2 * self.scale)))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(at(fx + 0.5, fy + 0.5), cell * (0.3 + 0.5 * (1 - k)), cell * (0.3 + 0.5 * (1 - k)))
        for _slot, family, x, y, speed, selected in v.get("bodies", ()):
            c = colours[family] if family < len(colours) else (200, 200, 200)
            radius = cell * (0.16 + 0.12 * speed)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(c[0], c[1], c[2]))
            p.drawEllipse(at(x, y), radius, radius)
            if selected:
                p.setPen(QPen(QColor(theme.TEXT), max(1.5, 2 * self.scale)))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(at(x, y), radius + cell * 0.1, radius + cell * 0.1)
        if self._drag is not None:                        # OR-E: the throw, as you drag
            (x0, y0), (x1, y1) = self._drag
            p.setPen(QPen(QColor(255, 255, 255, 170), max(1.5, 2 * self.scale), Qt.DashLine))
            p.drawLine(at(x0, y0), at(x1, y1))
        self._space_side(p, r, left, top, cell)

    def _space_side(self, p: QPainter, r: QRectF, left: float, top: float, cell: float) -> None:
        """OR-E: buttons on the left (Attractor, Clear, Freeze, Lock, Duplicate) and the
        selected object's details on the right, where the screen has room."""
        v = self.visual
        self._chips = {}
        width = min(left - r.left() - 12 * self.scale, 150 * self.scale)
        if width > 60 * self.scale:
            sel = [b[0] for b in v.get("bodies", ()) if b[5]]
            body = bool(sel)
            locked = body and sel[0] in {slot for slot, _r in v.get("locked", ())}
            chips = (("Attractor", "force", v.get("armed"), True),
                     ("Clear", "clear", v.get("clearing"), True),
                     ("Unfreeze" if v.get("frozen") else "Freeze", "freeze", v.get("frozen"), True),
                     ("Unlock orbit" if locked else "Lock orbit", "lock", locked, body),
                     ("Duplicate", "duplicate", v.get("duplicating"), body),
                     ("Calm", "calm", v.get("calm"), True),
                     ("Touch: " + ("Bounce", "Stick", "Split")[int(v.get("touch", 0))], "touch", bool(v.get("touch")), True),
                     ("Link", "link", v.get("link_armed"), True))
            gap = 6 * self.scale
            height = min(cell * 1.1, 52 * self.scale, (cell * 8 - gap * (len(chips) - 1)) / len(chips))   # eight chips fit the grid's height
            p.setFont(_font(theme.BASE_FONT * 0.95 * self.scale))
            for i, (label, name, on, enabled) in enumerate(chips):
                rect = QRectF(r.left() + 8 * self.scale, top + i * (height + gap), width, height)
                p.setPen(QPen(QColor(theme.TEXT if enabled else theme.BORDER), max(1.0, 2 * self.scale)))
                p.setBrush(QColor(theme.ACCENT) if on else QColor(theme.TRACK))
                p.drawRoundedRect(rect, 6 * self.scale, 6 * self.scale)
                p.setPen(QColor(theme.PANEL) if on else QColor(theme.TEXT if enabled else theme.TEXT_DIM))
                p.drawText(rect, Qt.AlignCenter, fit_text(p, label, rect.width() - 8 * self.scale, theme.BASE_FONT * 0.9 * self.scale))
                if enabled:
                    self._chips[(name, True)] = rect
        info_left = left + 8 * cell + 12 * self.scale
        if r.right() - info_left > 60 * self.scale and v.get("info"):
            p.setPen(QColor(theme.TEXT_DIM))
            p.setFont(_font(theme.BASE_FONT * 0.95 * self.scale))
            p.drawText(QRectF(info_left, top, r.right() - info_left - 8 * self.scale, cell * 8),
                       Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap, "\n".join(v["info"]))

    # RESONANCE (RS-A) ---------------------------------------------------------------

    def _sculpt(self, p: QPainter, r: QRectF) -> None:
        """RESONANCE: the sculpture, sixteen objects in a 4 x 4 layout over the 8 x 8 pads.
        Each object is a node in its material's colour, brighter and larger while it rings;
        faint links join neighbours. Tapping a pad's square strikes its object (the lower
        squares near the centre, the upper near the edge)."""
        v = self.visual
        n = v.get("sculpt", 4)
        colours = v.get("colours", ())
        left, top, cell = self._grid(r)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(14, 14, 16))
        p.drawRoundedRect(QRectF(left, top, cell * 8, cell * 8), cell * 0.2, cell * 0.2)
        p.setPen(QPen(QColor(30, 30, 34), max(1.0, self.scale)))
        for i in range(9):
            p.drawLine(QPointF(left + i * cell, top), QPointF(left + i * cell, top + 8 * cell))
            p.drawLine(QPointF(left, top + i * cell), QPointF(left + 8 * cell, top + i * cell))
        if v.get("damp") or v.get("material"):        # an armed tap: a coloured edge
            p.setPen(QPen(QColor(220, 60, 60) if v.get("damp") else QColor(theme.ACCENT),
                          max(2.0, 3 * self.scale)))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(QRectF(left, top, cell * 8, cell * 8), cell * 0.2, cell * 0.2)

        def at(bx, by):
            return QPointF(left + (bx * 2 + 1) * cell, top + (by * 2 + 1) * cell)

        nodes = {o: (bx, by, m, e, sel) for o, bx, by, m, e, sel in v.get("nodes", ())}
        for o, (bx, by, m, e, _sel) in nodes.items():       # links, brighter with energy
            for dx, dy in ((1, 0), (0, 1)):
                other = nodes.get((by + dy) * n + bx + dx) if bx + dx < n and by + dy < n else None
                if other is None:
                    continue
                k = max(e, other[3])
                p.setPen(QPen(QColor(150, 155, 165, int(40 + 150 * min(1.0, k))), max(1.0, 1.5 * self.scale)))
                p.drawLine(at(bx, by), at(other[0], other[1]))
        for a, b, prog in v.get("pulses", ()):            # RS-B: energy travelling along a link
            if a in nodes and b in nodes:
                pa, pb = at(nodes[a][0], nodes[a][1]), at(nodes[b][0], nodes[b][1])
                point = QPointF(pa.x() + (pb.x() - pa.x()) * prog, pa.y() + (pb.y() - pa.y()) * prog)
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, 255, 255, int(220 * (1 - prog * 0.6))))
                p.drawEllipse(point, cell * 0.1, cell * 0.1)
        muted = set(v.get("muted", ()))
        for o, (bx, by, m, e, sel) in nodes.items():
            c = colours[m] if m < len(colours) else (200, 200, 200)
            k = 0.3 + 0.7 * min(1.0, e)
            if m in muted:
                k *= 0.3
            radius = cell * (0.28 + 0.3 * min(1.0, e))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(c[0], c[1], c[2], int(60 * min(1.0, e) + 10)))
            p.drawEllipse(at(bx, by), radius * 1.5, radius * 1.5)
            p.setBrush(QColor(int(c[0] * k), int(c[1] * k), int(c[2] * k)))
            p.drawEllipse(at(bx, by), radius, radius)
            if sel:
                p.setPen(QPen(QColor(theme.TEXT), max(1.5, 2 * self.scale)))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(at(bx, by), radius + cell * 0.12, radius + cell * 0.12)
        for fx, fy, age in v.get("flashes", ()):          # the pad that was struck
            k = max(0.0, 1.0 - age / 0.45)
            p.setPen(QPen(QColor(255, 255, 255, int(200 * k)), max(1.5, 2 * self.scale)))
            p.setBrush(Qt.NoBrush)
            p.drawRect(QRectF(left + fx * cell, top + fy * cell, cell, cell).adjusted(3, 3, -3, -3))
        rhythm = v.get("rhythm", (False, False, False, 0.0, 0, 2))
        if rhythm[0]:                                    # RS-D: where the loop is, along the top
            bar = QRectF(left, top - cell * 0.22, cell * 8, cell * 0.1)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(40, 40, 46))
            p.drawRoundedRect(bar, bar.height() / 2, bar.height() / 2)
            if rhythm[2]:
                p.setBrush(QColor(220, 60, 60) if rhythm[1] else QColor(theme.ACCENT))
                p.drawRoundedRect(QRectF(left, bar.top(), max(bar.height(), cell * 8 * rhythm[3]), bar.height()),
                                  bar.height() / 2, bar.height() / 2)
        self._chips = {}
        width = min(left - r.left() - 12 * self.scale, 150 * self.scale)
        if width > 60 * self.scale:
            chips = [("Material", "material", v.get("material")), ("Silence", "damp", v.get("damp")),
                     ("Silence all", "silence_all", False),
                     ("Unfreeze" if v.get("frozen") else "Freeze", "freeze", v.get("frozen")),
                     ("Rhythm", "rhythm", rhythm[0]),
                     ("Stop rec" if rhythm[1] else "Record", "loop_record", rhythm[1]),
                     ("Clear loop", "loop_clear", False)]
            if rhythm[0] and len(rhythm) > 6:            # 0.8.0a9: what the loop buttons are set to
                chips += [(f"Quantise {rhythm[6]}", "loop_quantise", False),
                          (f"Length {rhythm[5]} bar{'s' if rhythm[5] > 1 else ''}", "loop_length", False),
                          ("Double loop", "loop_duplicate", False)]
                if len(rhythm) > 7:
                    chips.append((f"Develop {rhythm[7]:.0%} (reset)", "develop_reset", rhythm[7] > 0))
                if len(rhythm) > 9:                       # 0.10.9a3 RS-K2: patterns A to D
                    chips += [(f"Pattern {rhythm[8]}" + (f" > {rhythm[9]}" if rhythm[9] else ""), "pattern_next", bool(rhythm[9])),
                              ("Variation", "pattern_variation", False),
                              ("Copy to next", "pattern_copy", False)]
            gap = 6 * self.scale
            height = min(cell * 0.78, 40 * self.scale, (cell * 8 - gap * (len(chips) - 1)) / len(chips))
            p.setFont(_font(theme.BASE_FONT * 0.95 * self.scale))
            for i, (label, name, on) in enumerate(chips):
                rect = QRectF(r.left() + 8 * self.scale, top + i * (height + 6 * self.scale), width, height)
                p.setPen(QPen(QColor(theme.TEXT), max(1.0, 2 * self.scale)))
                p.setBrush(QColor(theme.ACCENT) if on else QColor(theme.TRACK))
                p.drawRoundedRect(rect, 6 * self.scale, 6 * self.scale)
                p.setPen(QColor(theme.PANEL) if on else QColor(theme.TEXT))
                p.drawText(rect, Qt.AlignCenter, fit_text(p, label, rect.width() - 8 * self.scale, theme.BASE_FONT * 0.9 * self.scale))
                self._chips[(name, True)] = rect
        info_left = left + 8 * cell + 12 * self.scale
        if r.right() - info_left > 60 * self.scale and v.get("info"):
            p.setPen(QColor(theme.TEXT_DIM))
            p.setFont(_font(theme.BASE_FONT * 0.95 * self.scale))
            p.drawText(QRectF(info_left, top, r.right() - info_left - 8 * self.scale, cell * 8),
                       Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap, "\n".join(v["info"]))

    def _prism_areas(self, r: QRectF) -> tuple:
        """(left, top, band width, bar height, label height) of PRISM's eight bands."""
        left, top, cell = self._grid(r)
        return left, top, cell, cell * 6.9, cell * 1.1

    def _prism(self, p: QPainter, r: QRectF) -> None:
        """PRISM: eight bands side by side, low to high. Behind each, the level of the
        source in that band (an outline); in front, what comes out (filled, in the band's
        colour); muted bands are grey, solo bands carry an S, a band with an operation shows it
        and its intensity at the top. Under each: its number and the edges in Hz, with its stereo
        position as a dot on a line. Tap a band to mute it; tap under it to step its operation."""
        v = self.visual
        left, top, w, h, label_h = self._prism_areas(r)
        colours = v.get("colours", ())
        edges = v.get("edges", ())
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(14, 14, 16))
        p.drawRoundedRect(QRectF(left, top, w * 8, h + label_h), w * 0.2, w * 0.2)
        if v.get("armed"):
            p.setPen(QPen(QColor(theme.ACCENT), max(2.0, 3 * self.scale)))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(QRectF(left, top, w * 8, h + label_h), w * 0.2, w * 0.2)
        p.setFont(_font(theme.BASE_FONT * 0.8 * self.scale))
        ops = v.get("ops", ())
        for i, src, out, muted, solo, pos, level, op, it in v.get("bands", ()):
            c = colours[i] if i < len(colours) else (200, 200, 200)
            x = left + i * w
            bar = QRectF(x + w * 0.14, top + w * 0.1, w * 0.72, h - w * 0.1)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(26, 26, 30))
            p.drawRoundedRect(bar, w * 0.08, w * 0.08)
            base = (110, 110, 118) if muted else c
            k = 0.35 if muted else 1.0
            # the source: an outline at its level (always a thin line, so a quiet source shows)
            top_src = bar.bottom() - max(2.0, bar.height() * src)
            p.setPen(QPen(QColor(base[0], base[1], base[2], 170), max(1.0, 1.5 * self.scale)))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(QRectF(bar.left(), top_src, bar.width(), bar.bottom() - top_src), w * 0.06, w * 0.06)
            # what comes out
            top_out = bar.bottom() - bar.height() * out
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(int(base[0] * k), int(base[1] * k), int(base[2] * k)))
            if out > 0.005:
                p.drawRoundedRect(QRectF(bar.left() + 3, top_out, bar.width() - 6, bar.bottom() - top_out - 1),
                                  w * 0.05, w * 0.05)
            # this band's level setting, a short line across the bar
            y_level = bar.bottom() - bar.height() * level
            p.setPen(QPen(QColor(theme.TEXT), max(1.0, 1.5 * self.scale)))
            p.drawLine(QPointF(bar.left() - 2, y_level), QPointF(bar.left() + w * 0.1, y_level))
            if solo or muted:
                p.setPen(QColor(theme.ACCENT) if solo else QColor(220, 80, 80))
                p.drawText(QRectF(bar.left(), bar.top(), bar.width(), w * 0.4), Qt.AlignCenter,
                           "S" if solo else "M")
            if op and op < len(ops):                   # PR-B: the operation, and how much, at the top
                p.setPen(QColor(theme.ACCENT))
                p.drawText(QRectF(bar.left(), bar.top() + w * 0.3, bar.width(), w * 0.3), Qt.AlignCenter, ops[op])
                p.drawText(QRectF(bar.left(), bar.top() + w * 0.58, bar.width(), w * 0.3), Qt.AlignCenter,
                           f"{it * 24 - 12:+.0f} st" if op == 3 else f"{it:.0%}")
                p.setPen(QPen(QColor(base[0], base[1], base[2]), max(2.0, 3 * self.scale)))
                p.setBrush(Qt.NoBrush)
                p.drawRoundedRect(bar, w * 0.08, w * 0.08)
            # labels: number, edges, position
            y0 = top + h + w * 0.02
            p.setPen(QColor(theme.TEXT))
            p.drawText(QRectF(x, y0, w, w * 0.34), Qt.AlignCenter, str(i + 1))
            if len(edges) == 9:
                lo, hi = edges[i], edges[i + 1]
                fmt = (lambda f: f"{f / 1000:.3g}k" if f >= 1000 else f"{f}")
                p.setPen(QColor(theme.TEXT_DIM))
                p.setFont(_font(theme.BASE_FONT * 0.62 * self.scale))
                p.drawText(QRectF(x, y0 + w * 0.3, w, w * 0.3), Qt.AlignCenter, f"{fmt(lo)}-{fmt(hi)}")
                p.setFont(_font(theme.BASE_FONT * 0.8 * self.scale))
            line_y = y0 + w * 0.82
            p.setPen(QPen(QColor(60, 60, 68), max(1.0, 1.5 * self.scale)))
            p.drawLine(QPointF(x + w * 0.2, line_y), QPointF(x + w * 0.8, line_y))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(c[0], c[1], c[2]))
            p.drawEllipse(QPointF(x + w * (0.5 + 0.3 * pos), line_y), w * 0.06, w * 0.06)
        self._chips = {}
        width = min(left - r.left() - 12 * self.scale, 150 * self.scale)
        sample_on, live_on, lens_on, replace_on = (tuple(v.get("sources", (True, False))) + (False, False))[:4]
        if width > 60 * self.scale:
            chips = [("Sound", "sample", sample_on), ("Line in", "live", live_on),
                     ("Instrument", "lens", lens_on), ("Replace" if replace_on else "Blend", "replace", replace_on),
                     ("Solo", "solo", v.get("armed")), ("Keep amount", "keep", v.get("keep")),
                     ("Clear", "clear", False)]
            gap = 6 * self.scale
            height = min(w * 0.78, 40 * self.scale)
            p.setFont(_font(theme.BASE_FONT * 0.95 * self.scale))
            for n, (label, name, on) in enumerate(chips):
                rect = QRectF(r.left() + 8 * self.scale, top + n * (height + gap), width, height)
                p.setPen(QPen(QColor(theme.TEXT), max(1.0, 2 * self.scale)))
                p.setBrush(QColor(theme.ACCENT) if on else QColor(theme.TRACK))
                p.drawRoundedRect(rect, 6 * self.scale, 6 * self.scale)
                p.setPen(QColor(theme.PANEL) if on else QColor(theme.TEXT))
                p.drawText(rect, Qt.AlignCenter, fit_text(p, label, rect.width() - 8 * self.scale, theme.BASE_FONT * 0.9 * self.scale))
                self._chips[(name, True)] = rect
        info_left = left + 8 * w + 12 * self.scale
        if r.right() - info_left > 60 * self.scale and v.get("info"):
            p.setPen(QColor(theme.TEXT_DIM))
            p.setFont(_font(theme.BASE_FONT * 0.95 * self.scale))
            p.drawText(QRectF(info_left, top, r.right() - info_left - 8 * self.scale, w * 8),
                       Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap, "\n".join(v["info"]))

    # MYCELIUM (2A) ------------------------------------------------------------------

    def _grid(self, r: QRectF) -> tuple[float, float, float]:
        side = min(r.width(), r.height()) * 0.9
        return r.center().x() - side / 2, r.center().y() - side / 2, side / 8

    def _field(self, p: QPainter, r: QRectF) -> None:
        v = self.visual
        palette = v.get("palette", ())          # (name, (r, g, b)) per species
        names = [n for n, _ in palette]
        colours = [c for _, c in palette]
        left, top, cell = self._grid(r)
        population, limit = v.get("population", 0), max(1, v.get("limit", 16))
        # Background (environmental conditions, 2E): rich resources give a deep green
        # ground, scarce ones a dry brown; the field darkens a little as it fills.
        res = max(0.0, min(1.0, v.get("resources", 0.5)))
        dark = 1.0 - 0.25 * population / 16
        ground = QColor(int((30 - 16 * res) * dark), int((22 + 12 * res) * dark),
                        int((14 + 4 * res) * dark))
        p.setPen(Qt.NoPen)
        p.setBrush(ground)
        p.drawRoundedRect(QRectF(left, top, cell * 8, cell * 8), cell * 0.2, cell * 0.2)
        p.setPen(QPen(QColor(40, 52, 38), max(1.0, self.scale)))
        for i in range(9):
            p.drawLine(QPointF(left + i * cell, top), QPointF(left + i * cell, top + 8 * cell))
            p.drawLine(QPointF(left, top + i * cell), QPointF(left + 8 * cell, top + i * cell))
        def centre(x, y):
            return QPointF(left + (x + 0.5) * cell, top + (y + 0.5) * cell)
        for x, y, species, strength in v.get("residues", ()):
            c = QColor(*colours[species])
            c.setAlpha(int(140 * strength))
            p.setPen(QPen(c, max(1.0, 2 * self.scale)))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(centre(x, y), cell * 0.3, cell * 0.3)
        for ax, ay, bx, by, sa, sb in v.get("relations", ()):  # neighbour reactions (2G)
            ca, cb = QColor(*colours[sa]), QColor(*colours[sb])
            c = QColor((ca.red() + cb.red()) // 2, (ca.green() + cb.green()) // 2,
                       (ca.blue() + cb.blue()) // 2, 70)
            p.setPen(QPen(c, max(1.0, 1.2 * self.scale)))
            p.drawLine(centre(ax, ay), centre(bx, by))
        for ax, ay, bx, by, species in v.get("links", ()):     # spreading (2C)
            c = QColor(*colours[species])
            c.setAlpha(110)
            p.setPen(QPen(c, max(1.0, 1.5 * self.scale), Qt.DotLine))
            p.drawLine(centre(ax, ay), centre(bx, by))
        space = max(0.0, min(1.0, v.get("space", 0.0)))
        if space > 0.02:                     # reverb send: a soft halo round each organism
            for oid, species, x, y, energy, life, frozen, seedling in v.get("field", ()):
                c = QColor(*colours[species])
                c.setAlpha(int(45 * space * energy))
                p.setPen(Qt.NoPen)
                p.setBrush(c)
                p.drawEllipse(centre(x, y), cell * (0.45 + 0.5 * space), cell * (0.45 + 0.5 * space))
        cue_species = self.adjusting[2] if len(self.adjusting) > 2 else None
        if cue_species is not None:              # the species being adjusted (2G)
            for oid, species, x, y, energy, life, frozen, seedling in v.get("field", ()):
                if species == cue_species:
                    p.setPen(QPen(QColor(*colours[species]), max(1.5, 2.5 * self.scale)))
                    p.setBrush(Qt.NoBrush)
                    p.drawEllipse(centre(x, y), cell * 0.47, cell * 0.47)
        converting = v.get("converting", {})
        for oid, species, x, y, energy, life, frozen, seedling in v.get("field", ()):
            c = QColor(*colours[species])
            if oid in converting:                # losing a contest (SG-B): blends over
                was, k = converting[oid]
                o_ = QColor(*colours[was])
                c = QColor(int(o_.red() + (c.red() - o_.red()) * k),
                           int(o_.green() + (c.green() - o_.green()) * k),
                           int(o_.blue() + (c.blue() - o_.blue()) * k))
            fade = 1.0 if life < 0.8 else max(0.25, 1.0 - (life - 0.8) / 0.2 * 0.75)
            gains = v.get("gain", ())                # a species faded from its button (2G)
            if species < len(gains):
                fade *= 0.25 + 0.75 * gains[species]
            c.setAlpha(int(255 * fade))
            radius = cell * (0.14 + 0.3 * energy)
            if seedling:                     # spread, not yet taken hold: a hollow ring
                p.setPen(QPen(c, max(1.0, 2 * self.scale)))
                p.setBrush(Qt.NoBrush)
            else:
                p.setPen(Qt.NoPen)
                p.setBrush(c)
            p.drawEllipse(centre(x, y), radius, radius)
            if frozen:
                p.setPen(QPen(QColor(230, 235, 255), max(1.5, 2.5 * self.scale)))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(centre(x, y), cell * 0.44, cell * 0.44)
            if oid == v.get("selected"):
                p.setPen(QPen(QColor(theme.TEXT), max(1.0, 1.5 * self.scale), Qt.DashLine))
                p.setBrush(Qt.NoBrush)
                p.drawRect(QRectF(left + round(x) * cell, top + round(y) * cell, cell, cell)
                           .adjusted(2, 2, -2, -2))
        cursor = v.get("cursor")
        if cursor is not None:                   # NAV-B: the square the Launchpad arrows are on
            cx, cy = cursor
            p.setPen(QPen(QColor(255, 255, 255), max(2.0, 3 * self.scale)))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(QRectF(left + cx * cell, top + cy * cell, cell, cell)
                              .adjusted(1, 1, -1, -1), cell * 0.12, cell * 0.12)
        # Side buttons: species to plant, and freeze; information on the right.
        self._chips = {}
        width = min(left - r.left() - 12 * self.scale, 150 * self.scale)
        if width > 60 * self.scale:
            height = min(cell * 1.1, 52 * self.scale, (cell * 8 - 16 * self.scale) / (len(names) + 1) - 6 * self.scale)
            y0 = top
            p.setFont(_font(theme.BASE_FONT * 0.95 * self.scale))
            for i, name in enumerate(names):
                rect = QRectF(r.left() + 8 * self.scale, y0 + i * (height + 6 * self.scale), width, height)
                on = i == v.get("species")
                colour = QColor(*colours[i])
                p.setPen(QPen(colour, max(1.0, 2 * self.scale)))
                p.setBrush(colour if on else QColor(theme.TRACK))
                p.drawRoundedRect(rect, 6 * self.scale, 6 * self.scale)
                p.setPen(QColor(theme.PANEL) if on else colour)
                p.drawText(rect, Qt.AlignCenter, fit_text(p, name, rect.width() - 8 * self.scale, theme.BASE_FONT * 0.9 * self.scale))
                self._chips[("species", i)] = rect
            rect = QRectF(r.left() + 8 * self.scale, y0 + len(names) * (height + 6 * self.scale) + 10 * self.scale,
                          width, height)
            enabled = v.get("info") is not None
            p.setPen(QPen(QColor(theme.TEXT if enabled else theme.BORDER), max(1.0, 2 * self.scale)))
            p.setBrush(QColor(theme.TRACK))
            p.drawRoundedRect(rect, 6 * self.scale, 6 * self.scale)
            p.setPen(QColor(theme.TEXT if enabled else theme.TEXT_DIM))
            frozen = enabled and v["info"][4]
            p.drawText(rect, Qt.AlignCenter, "Unfreeze" if frozen else "Freeze")
            if enabled:
                self._chips[("freeze", True)] = rect
        info_left = left + 8 * cell + 12 * self.scale
        if r.right() - info_left > 60 * self.scale:
            lines = [f"{population} of {limit} organisms"]
            if v.get("paused"):
                lines.append("Paused (Play to resume)")
            if v.get("fights"):                      # contests (SG-B follow-up)
                lines += ["", *v["fights"]]
            if v.get("info"):
                name, energy, age, lifespan, frozen = v["info"]
                lines += ["", name, f"Energy {energy * 100:.0f}%", f"Age {age} of {lifespan} s"]
                if frozen:
                    lines.append("Frozen")
                if v.get("near"):                    # what its neighbours do to it (2F)
                    lines.append(f"Neighbours: {v['near']}")
            p.setPen(QColor(theme.TEXT_DIM))
            p.setFont(_font(theme.BASE_FONT * 0.95 * self.scale))
            p.drawText(QRectF(info_left, top, r.right() - info_left - 8 * self.scale, cell * 8),
                       Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap, "\n".join(lines))

    def _cell_at(self, pos) -> tuple[int, int] | None:
        left, top, cell = self._grid(QRectF(self.rect()).adjusted(1, 1, -1, -1))
        x, y = int((pos.x() - left) // cell), int((pos.y() - top) // cell)
        return (x, y) if 0 <= x < 8 and 0 <= y < 8 else None

    def mousePressEvent(self, e):
        if "strata" in self.visual:                   # SD-E: SEDIMENT plays by touch
            hit = self._strata_hit(e.position())
            if hit is not None:
                self._pressed_cell = hit
                if hit[0] == "pad":
                    self.touched.emit("pad", (hit[1], hit[2], True))
                else:
                    self.touched.emit("fossil", (hit[1], True))
            return
        if "field" not in self.visual and "space" not in self.visual and "sculpt" not in self.visual \
                and "prism" not in self.visual:
            return super().mousePressEvent(e)
        pos = e.position()
        for (name, value), rect in self._chips.items():
            if rect.contains(pos):
                self.touched.emit(name, value)
                return
        if "prism" in self.visual:                    # PR-A: a tap on a band
            left, top, w, h, label_h = self._prism_areas(QRectF(self.rect()).adjusted(1, 1, -1, -1))
            i = int((pos.x() - left) // w)
            if 0 <= i < 8 and top <= pos.y() <= top + h:
                self.touched.emit("band", i)                 # a tap on the bar mutes it
            elif 0 <= i < 8 and top + h < pos.y() <= top + h + label_h:
                self.touched.emit("operation", i)            # a tap under it: its next operation
            return
        cell = self._cell_at(pos)
        if cell is not None:
            self._pressed_cell = cell
            self.touched.emit("pad", (cell[0], cell[1], True))
            if "space" in self.visual:                # OR-E: a drag may follow (a throw)
                g = self._grid_pos(pos)
                self._drag_start, self._drag = g, None

    def _grid_pos(self, pos) -> tuple:
        left, top, cell = self._grid(QRectF(self.rect()).adjusted(1, 1, -1, -1))
        return ((pos.x() - left) / cell, (pos.y() - top) / cell)

    def mouseMoveEvent(self, e):
        start = getattr(self, "_drag_start", None)
        if start is not None and "space" in self.visual:
            end = self._grid_pos(e.position())
            moved = ((end[0] - start[0]) ** 2 + (end[1] - start[1]) ** 2) ** 0.5
            self._drag = (start, end) if moved > 0.4 else None
            self.update()
            return
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        if self._pressed_cell is not None and self._pressed_cell[0] in ("pad", "fossil"):
            hit, self._pressed_cell = self._pressed_cell, None
            if hit[0] == "pad":
                self.touched.emit("pad", (hit[1], hit[2], False))
            else:
                self.touched.emit("fossil", (hit[1], False))
        elif self._pressed_cell is not None:
            x, y = self._pressed_cell
            self._pressed_cell = None
            self.touched.emit("pad", (x, y, False))
            drag, self._drag, self._drag_start = self._drag, None, None
            if drag is not None:                      # OR-E: throw it that way
                (x0, y0), (x1, y1) = drag
                self.touched.emit("throw", (x0, y0, x1, y1))
                self.update()
        else:
            super().mouseReleaseEvent(e)
