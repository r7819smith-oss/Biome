"""The Samples page (shared sample library, milestone SL-C, DESIGN_SPEC.md §5.2).

Since SP-A (Roy, 2026-12-05: the list was "a mess to look at and not helpful for
navigation") the page is the sample grid: 64 tiles, the same as the Launchpad's pads,
each in its sound's colour with its name. Tap a tile to select it and hear it; tap it
again, or Stop, to fade it out. Hold a tile to rename or delete its sound. The audition level (Roy, SL-B: "a little
quiet") goes from 18 dB quieter to 6 dB louder than before, and is remembered.
Auditions always pass the master volume and safety stage.

Like every page, it only reads snapshots and sends requests to the control thread.
Opening it looks through the sample folders again, so new sounds appear.
"""

from pathlib import Path

from PySide6.QtCore import QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (QFileDialog, QLineEdit, QHBoxLayout, QLabel, QScrollArea, QScroller, QVBoxLayout,
                               QWidget)

from ..core.samples import DEMO
from ..core.sample_bank import AUDITION_DB_RANGE, STREAM_SECONDS
from . import theme
from .widgets import ParamSlider, TouchButton, _font

LEVEL_ID = "audition.level"
HOLD_MS = 600               # hold a sound this long to rename or delete it


def length_text(seconds: float) -> str:
    seconds = max(0.0, seconds)
    if seconds < 10:
        return f"{seconds:.1f} s"
    m, s = divmod(int(round(seconds)), 60)
    return f"{m}:{s:02d}"


def clock(seconds: float) -> str:
    """Recording time as m:ss."""
    m, s = divmod(int(max(0.0, seconds)), 60)
    return f"{m}:{s:02d}"


def row_text(sound) -> str:
    parts = [sound.name, length_text(sound.seconds)]
    if sound.channels == 1:
        parts.append("mono")
    if sound.seconds > STREAM_SECONDS:
        parts.append("streamed")
    return "   ".join(parts)


def level_position(db: float) -> float:
    low, high = AUDITION_DB_RANGE
    return (db - low) / (high - low)


def level_db(position: float) -> float:
    low, high = AUDITION_DB_RANGE
    return round(low + max(0.0, min(1.0, position)) * (high - low), 1)


def _scroll(inner: QWidget) -> QScrollArea:
    area = QScrollArea()
    area.setWidget(inner)
    area.setWidgetResizable(True)
    area.setFrameShape(QScrollArea.NoFrame)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    area.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)   # drag (or the mouse wheel) to scroll
    area.setStyleSheet(f"background: {theme.BACKGROUND};")
    QScroller.grabGesture(area.viewport(), QScroller.LeftMouseButtonGesture)
    return area


class SlotGrid(QWidget):
    """The 64 sample slots as tiles (SP-A). Emits `tapped(index)` and, held for
    HOLD_MS, `held(index)`."""
    tapped = Signal(int)
    held = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.slots: tuple = ()
        self.selected = 0
        self.playing = ""
        self.scale = 1.0
        self._press = None
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._long)
        self.setMinimumHeight(200)

    def show_slots(self, slots: tuple, selected: int, playing: str) -> None:
        if (slots, selected, playing) != (self.slots, self.selected, self.playing):
            self.slots, self.selected, self.playing = slots, selected, playing
            self.update()

    def _tile(self, i: int) -> QRectF:
        gap = 4 * self.scale
        w = (self.width() - 7 * gap) / 8
        h = (self.height() - 7 * gap) / 8
        return QRectF((i % 8) * (w + gap), (i // 8) * (h + gap), w, h)

    def _index_at(self, pos) -> int | None:
        for i in range(64):
            if self._tile(i).contains(pos):
                return i
        return None

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setFont(_font(theme.BASE_FONT * 0.78 * self.scale))
        radius = 5 * self.scale
        for i in range(64):
            r = self._tile(i)
            view = self.slots[i] if i < len(self.slots) else None
            if view is None or not view.rel:
                p.setPen(QPen(QColor(theme.BORDER), 1))
                p.setBrush(QColor(theme.PANEL))
                p.drawRoundedRect(r, radius, radius)
            else:
                c = QColor(*view.colour)
                lit = view.rel == self.playing
                fill = QColor(c) if lit else QColor(c.red() // 3, c.green() // 3, c.blue() // 3)
                if view.missing:
                    fill = QColor(c.red() // 8, c.green() // 8, c.blue() // 8)
                p.setPen(QPen(c, 1.5 * self.scale))
                p.setBrush(fill)
                p.drawRoundedRect(r, radius, radius)
                p.setPen(QColor("#0e1011") if lit else QColor(theme.TEXT))
                text = view.name + (" (gone)" if view.missing else "")
                p.drawText(r.adjusted(3 * self.scale, 2, -3 * self.scale, -2),
                           Qt.AlignCenter | Qt.TextWordWrap, text)
            if i == self.selected:
                p.setPen(QPen(QColor("#ffffff"), 2.5 * self.scale))
                p.setBrush(Qt.NoBrush)
                p.drawRoundedRect(r.adjusted(1, 1, -1, -1), radius, radius)
        p.end()

    def mousePressEvent(self, event) -> None:
        self._press = self._index_at(event.position())
        if self._press is not None:
            self._timer.start(HOLD_MS)

    def mouseReleaseEvent(self, event) -> None:
        if self._timer.isActive():
            self._timer.stop()
            if self._press is not None and self._press == self._index_at(event.position()):
                self.tapped.emit(self._press)
        self._press = None

    def _long(self) -> None:
        if self._press is not None:
            self.held.emit(self._press)


class TrimView(QWidget):
    """SP-C: the sound as 64 bars of loudness, the kept part bright, with a start
    (green) and end (red) marker to drag. Tapping elsewhere moves the nearer marker
    there. Emits `moved(start, end, point)`, 0-1."""
    moved = Signal(float, float, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.peaks: tuple = ()
        self.start, self.end, self.point = 0.0, 1.0, "start"
        self.colour = (200, 200, 200)
        self.scale = 1.0
        self._drag = None
        self.setMinimumHeight(160)

    def show_trim(self, peaks, start, end, point, colour) -> None:
        if self._drag is not None:
            return                                # the hand wins while dragging
        state = (tuple(peaks), start, end, point, colour)
        if state != (self.peaks, self.start, self.end, self.point, self.colour):
            self.peaks, self.start, self.end, self.point, self.colour = state
            self.update()

    def _x(self, f: float) -> float:
        return f * self.width()

    def _f(self, x: float) -> float:
        return max(0.0, min(1.0, x / max(1, self.width())))

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(0, 0, w, h, QColor(theme.PANEL))
        peaks = self.peaks or (0.0,) * 64
        n = len(peaks)
        c = QColor(*self.colour)
        bw = w / n
        for i, v in enumerate(peaks):
            inside = self.start <= (i + 0.5) / n <= self.end
            col = QColor(c) if inside else QColor(c.red() // 4, c.green() // 4, c.blue() // 4)
            bh = max(2.0, v * (h - 8))
            p.fillRect(QRectF(i * bw + 1, (h - bh) / 2, bw - 2, bh), col)
        shade = QColor(0, 0, 0, 120)
        p.fillRect(QRectF(0, 0, self._x(self.start), h), shade)
        p.fillRect(QRectF(self._x(self.end), 0, w - self._x(self.end), h), shade)
        for f, colour, point in ((self.start, "#20e050", "start"), (self.end, "#ff4040", "end")):
            pen = QPen(QColor(colour), (4 if self.point == point else 2.5) * self.scale)
            p.setPen(pen)
            p.drawLine(int(self._x(f)), 0, int(self._x(f)), h)
        p.end()

    def mousePressEvent(self, event) -> None:
        x = event.position().x()
        near = 24 * self.scale
        ds, de = abs(x - self._x(self.start)), abs(x - self._x(self.end))
        if min(ds, de) <= near:
            self._drag = "start" if ds < de else "end"
        else:
            self._drag = "start" if ds < de else "end"
        self._move(x)

    def mouseMoveEvent(self, event) -> None:
        if self._drag is not None:
            self._move(event.position().x())

    def mouseReleaseEvent(self, event) -> None:
        if self._drag is not None:
            self._move(event.position().x())
        self._drag = None

    def _move(self, x: float) -> None:
        f = self._f(x)
        gap = 1 / 512
        if self._drag == "start":
            self.start = min(f, self.end - gap)
        else:
            self.end = max(f, self.start + gap)
        self.point = self._drag
        self.update()
        self.moved.emit(self.start, self.end, self.point)


class SamplesPage(QWidget):
    back = Signal()

    def __init__(self, control, parent=None):
        super().__init__(parent)
        self.control = control
        self.scale = 1.0
        self.heading = QLabel("Samples")
        self.back_button = TouchButton("Back", theme.ACCENT)
        self.back_button.clicked.connect(self.back.emit)
        head = QHBoxLayout()
        head.addWidget(self.heading, 1)
        head.addWidget(self.back_button, 0)

        self.grid = SlotGrid()                       # SP-A: the 64 slots
        self.grid.tapped.connect(lambda i: self.control.command("sample_slot", i))
        self.grid.held.connect(self._hold_slot)
        self.empty = QLabel("")
        self.empty.setWordWrap(True)

        self.level = ParamSlider(LEVEL_ID, "Audition level")
        self.level.moved.connect(lambda _p, pos: self.control.command("audition_level", level_db(pos)))
        self.level.released.connect(
            lambda _p: self.control.command("audition_level", level_db(self.level.position), True))
        self.stop = TouchButton("Stop", theme.ACCENT)
        self.stop.clicked.connect(lambda: self.control.command("audition_stop"))
        # Record line in, and import from the computer (SL-D).
        self.record = TouchButton("Record", theme.MUTE, on_text="Stop recording")
        self.record.clicked.connect(lambda: self.control.command("record"))
        self.import_button = TouchButton("Import", theme.ACCENT)
        self.import_button.clicked.connect(self.choose_files)
        # SP-C: trim the selected sound (the Launchpad's Fixed Length does the same)
        self.trim_button = TouchButton("Trim", theme.ACCENT)
        self.trim_button.clicked.connect(lambda: self.control.command("trim_open", self._slot))
        self._slot = 0
        self.trim = TrimView()
        self.trim.moved.connect(lambda a, b, pt: self.control.command("trim_set", a, b, pt))
        self.trim.hide()
        self.trim_save = TouchButton("Save trimmed copy", theme.ACCENT)
        self.trim_save.clicked.connect(lambda: self.control.command("trim_save"))
        self.trim_cancel = TouchButton("Cancel", theme.ACCENT)
        self.trim_cancel.clicked.connect(lambda: self.control.command("trim_cancel"))
        self.trim_label = QLabel("")
        trim_row = QHBoxLayout()
        trim_row.setContentsMargins(0, 0, 0, 0)
        trim_row.addWidget(self.trim_label, 3)
        trim_row.addWidget(self.trim_save, 1)
        trim_row.addWidget(self.trim_cancel, 1)
        self.trim_box = QWidget()
        self.trim_box.setLayout(trim_row)
        self.trim_box.hide()
        self.trim_row = trim_row
        # SG-D: give the sound tapped last to an instrument's sound slot (Spore cloud).
        self.use_button = TouchButton("Use for Spore", theme.ACCENT)
        self.use_button.clicked.connect(self._use)
        self.use_button.hide()
        self._tapped = ""
        self._slots: tuple = ()
        self._focus = None               # (slot, label, chosen) "Use for" chooses for
        self.status = QLabel("")
        self.status.setWordWrap(True)
        # 0.6.0a9 (Roy: "it is not clear how to assign samples to each voice"): one button
        # per voice that uses sounds, with the sound it plays; the lit one is the voice
        # "Use for" (and OK on the Launchpad) chooses for. Tap another to change it.
        self.voice_label = QLabel("Sound for:")
        self.voice_row = QHBoxLayout()
        self.voice_row.setContentsMargins(0, 0, 0, 0)
        self.voice_row.addWidget(self.voice_label)
        self.voice_box = QWidget()
        self.voice_box.setLayout(self.voice_row)
        self.voice_box.hide()
        self.voice_buttons: dict = {}    # slot -> TouchButton
        controls = QHBoxLayout()
        controls.addWidget(self.level, 3)
        controls.addWidget(self.stop, 1)
        controls.addWidget(self.record, 1)
        controls.addWidget(self.import_button, 1)
        controls.addWidget(self.trim_button, 1)
        controls.addWidget(self.use_button, 1)
        self.controls_box = QWidget()
        self.controls_box.setLayout(controls)
        controls.setContentsMargins(0, 0, 0, 0)

        # Rename and delete (SL-D follow-up): hold a sound to open this in place of the
        # controls. Delete asks for a second tap and moves the file to the Trash.
        self.editing: str | None = None              # the sound's relative path
        self.name_edit = QLineEdit()
        self.name_edit.setMaxLength(120)
        self.name_edit.returnPressed.connect(self._rename)
        self.rename_button = TouchButton("Rename", theme.ACCENT)
        self.rename_button.clicked.connect(self._rename)
        self.delete_button = TouchButton("Delete", theme.MUTE, on_text="Sure? Tap again")
        self.delete_button.clicked.connect(self._delete)
        self.cancel_button = TouchButton("Cancel", theme.ACCENT)
        self.cancel_button.clicked.connect(self.close_edit)
        edit = QHBoxLayout()
        edit.setContentsMargins(0, 0, 0, 0)
        edit.addWidget(self.name_edit, 3)
        edit.addWidget(self.rename_button, 1)
        edit.addWidget(self.delete_button, 1)
        edit.addWidget(self.cancel_button, 1)
        self.edit_box = QWidget()
        self.edit_box.setLayout(edit)
        self.edit_box.hide()
        self.edit = edit

        body = QHBoxLayout()
        body.addWidget(self.grid, 1)
        body.addWidget(self.trim, 1)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addLayout(head)
        outer.addWidget(self.empty)
        outer.addLayout(body, 1)
        outer.addWidget(self.voice_box)
        outer.addWidget(self.controls_box)
        outer.addWidget(self.edit_box)
        outer.addWidget(self.trim_box)
        outer.addWidget(self.status)
        self.head, self.body, self.controls, self.outer = head, body, controls, outer
        self._sounds: tuple = ()
        self._grid: tuple = ()
        self._selected = ""

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        self.close_edit()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.control.command("samples_rescan")

    # Layout ------------------------------------------------------------------

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        gap = int(8 * scale)
        self.grid.scale = scale
        self.trim.scale = scale
        self.trim_label.setFont(_font(theme.BASE_FONT * 0.95 * scale))
        self.trim_label.setStyleSheet(f"color: {theme.TEXT};")
        for layout in (self.head, self.body, self.controls, self.outer, self.edit, self.trim_row):
            layout.setSpacing(gap)
        self.heading.setFont(_font(theme.BASE_FONT * 1.2 * scale))
        self.heading.setStyleSheet(f"color: {theme.TEXT_DIM};")
        for label in (self.status, self.empty, self.voice_label):
            label.setFont(_font(theme.BASE_FONT * 0.95 * scale))
            label.setStyleSheet(f"color: {theme.TEXT_DIM};")
        self.voice_row.setSpacing(gap)
        for b in self.voice_buttons.values():
            b.set_scale(scale)
        self.back_button.set_scale(scale)
        self.back_button.setFixedWidth(int(120 * scale))
        self.level.set_scale(scale)
        for b in (self.stop, self.record, self.import_button, self.rename_button,
                  self.delete_button, self.cancel_button, self.trim_button, self.trim_save,
                  self.trim_cancel):
            b.set_scale(scale)
        self.name_edit.setFont(_font(theme.BASE_FONT * scale))
        self.name_edit.setFixedHeight(int(theme.MIN_TOUCH * scale))
        self.name_edit.setStyleSheet(
            f"QLineEdit {{ background: {theme.PANEL}; color: {theme.TEXT}; "
            f"border: 1px solid {theme.BORDER}; border-radius: {int(6 * scale)}px; "
            f"padding: 0 {int(10 * scale)}px; }}")

    # Feedback ----------------------------------------------------------------

    def show_snapshot(self, snap) -> None:
        v = snap.samples
        self._sounds = v.sounds
        state, rel, how = snap.audition
        playing = rel if state in ("loading", "playing") else ""
        self._grid = snap.sample_grid
        if not v.count:
            folder = next((f.path for f in v.folders if f.kind == "user"), "")
            home = str(Path.home())
            folder = "~" + folder[len(home):] if folder.startswith(home + "/") else folder
            self.empty.setText("No sounds yet. Put WAV or AIFF files in " + (folder or
                               "your sample folder") + ", drag them onto this window, use "
                               "Import, or Record.")
        else:
            self.empty.setText("")
        self.empty.setVisible(bool(self.empty.text()))
        self.grid.show_slots(snap.sample_grid, snap.nav_slot, playing)
        self._slot = snap.nav_slot
        self._show_trim(snap)
        self._selected = snap.nav_sample
        self.level.show_value(level_position(snap.audition_db), f"{snap.audition_db:+.0f} dB"
                              if snap.audition_db else "0 dB")
        recording, seconds, name = snap.recording
        self.record.set_checked(recording)
        self.record.on_text = f"Stop {clock(seconds)}"
        self.record.update()
        self.import_button.text = "Copying..." if snap.importing else "Import"
        self.import_button.update()
        self._slots = snap.sample_slots
        self._focus = next((s for s in self._slots if s[0] == snap.sample_focus),
                           self._slots[0] if self._slots else None)
        self._tapped = self._selected
        self._show_voices(snap)
        if self._focus:                  # the species of the strip touched last (SG-D2)
            slot, label, chosen = self._focus
            self.use_button.text = self.use_button.on_text = \
                "In use" if self._tapped and self._tapped == chosen else f"Use for {label.split()[0]}"
            self.use_button.update()
        self.use_button.setVisible(bool(self._slots) and bool(self._tapped))
        if self.editing and not any(s.rel == self.editing for s in v.sounds):
            self.close_edit()                        # renamed, deleted or gone from Finder
        if self.editing:
            self.status.setText("Type a new name and press Rename, or Delete to move it "
                                "to the Trash (you can put it back from there).")
        else:
            self.status.setText(self._status(v, snap.audition, snap.recording, snap.importing,
                                             self._slot_line(snap)))

    def _show_trim(self, snap) -> None:
        """SP-C: while a sound is trimmed, its timeline replaces the grid."""
        trim = getattr(snap, "trim", ())
        on = bool(trim)
        self.grid.setVisible(not on)
        self.trim.setVisible(on)
        self.trim_box.setVisible(on)
        self.controls_box.setVisible(not on and not self.editing)
        if not on:
            view = snap.sample_grid[snap.nav_slot] if snap.nav_slot < len(snap.sample_grid) else None
            self.trim_button.setVisible(bool(view and view.rel and not view.missing))
            return
        slot, name, peaks, start, end, point, seconds, saving = trim
        view = snap.sample_grid[slot] if slot < len(snap.sample_grid) else None
        colour = tuple(view.colour) if view and view.rel else (200, 200, 200)
        self.trim.show_trim(peaks, start, end, point, colour)
        a, b = start * seconds, end * seconds
        self.trim_label.setText(f"Trim {name}: {a:.2f} s to {b:.2f} s ({b - a:.2f} s)"
                                + ("  Saving..." if saving else ""))

    @staticmethod
    def _slot_line(snap) -> str:
        """The selected slot, in words."""
        i = snap.nav_slot
        slots = snap.sample_grid
        view = slots[i] if i < len(slots) else None
        where = f"Slot {i + 1} (row {i // 8 + 1}, pad {i % 8 + 1})"
        if view is None or not view.rel:
            return f"{where} is empty."
        if view.missing:
            return f"{where}: {view.name} is no longer in the sample folder."
        return f"{where}: {view.name}, {length_text(view.seconds)}."

    def slot_of(self, rel: str) -> int | None:
        """The slot a sound is in (tests and the web page)."""
        return next((v.index for v in self._grid if v.rel == rel), None)

    def _hold_slot(self, index: int) -> None:
        slots = getattr(self, "_grid", ())
        if index < len(slots) and slots[index].rel:
            self.open_edit(slots[index].rel)

    def choose_files(self) -> None:
        """The computer's own file picker (GUI thread); the copying happens on the
        control thread's worker."""
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Import sounds into BIOME", str(Path.home()),
            "Sounds (*.wav *.wave *.aif *.aiff)")
        if paths:
            self.control.command("samples_import", list(paths))

    # Rename and delete ---------------------------------------------------------

    def open_edit(self, rel: str) -> None:
        sound = next((s for s in self._sounds if s.rel == rel), None)
        if sound is None:
            return
        if sound.category == DEMO:
            self.status.setText(f"{sound.name} is a demo sound; demo sounds cannot be changed.")
            return
        self.editing = rel
        self.name_edit.setText(sound.name)
        self.name_edit.selectAll()
        self.delete_button.set_checked(False)
        self.controls_box.hide()
        self.edit_box.show()
        self.name_edit.setFocus()

    def close_edit(self) -> None:
        self.editing = None
        self.delete_button.set_checked(False)
        self.edit_box.hide()
        self.controls_box.show()

    def _rename(self) -> None:
        if self.editing:
            self.control.command("sample_rename", self.editing, self.name_edit.text())
            self.close_edit()

    def _delete(self) -> None:
        if not self.editing:
            return
        if not self.delete_button.checked:           # first tap: ask
            self.delete_button.set_checked(True)
            return
        self.control.command("sample_delete", self.editing)
        self.close_edit()

    def _show_voices(self, snap) -> None:
        """The voice buttons (0.6.0a9): rebuilt when the instrument's voices change,
        otherwise only their text and which one is lit."""
        slots = tuple(snap.sample_slots)
        ids = [s[0] for s in slots]
        if ids != list(self.voice_buttons):
            for b in self.voice_buttons.values():
                self.voice_row.removeWidget(b)
                b.deleteLater()
            self.voice_buttons = {}
            for slot in ids:
                b = TouchButton(slot, theme.ACCENT)
                b.font_factor = 0.85
                b.set_scale(self.scale)
                b.clicked.connect(lambda slot=slot: self.control.command("sample_focus", slot))
                self.voice_row.addWidget(b, 1)
                self.voice_buttons[slot] = b
        in_use = set(getattr(snap, "sample_in_use", ()) or ())
        focus = self._focus[0] if self._focus else ""
        for slot, label, chosen in slots:
            b = self.voice_buttons[slot]
            name = (chosen or "").rsplit("/", 1)[-1].rsplit(".", 1)[0] or "its demo sound"
            text = f"{'♪ ' if slot in in_use else ''}{label.split()[0]}: {name}"
            if (b.text, b.checked) != (text, slot == focus):
                b.text = b.on_text = text
                b.set_checked(slot == focus)
        self.voice_box.setVisible(bool(slots) and not self.editing)

    def _use(self) -> None:
        if self._focus and self._tapped:
            self.control.command("use_sample", self._focus[0], self._tapped)

    @staticmethod
    def _status(v, audition, recording=(False, 0.0, ""), importing=False, slot="") -> str:
        state, rel, how = audition
        if recording[0]:
            return f"Recording line in: {recording[2]} ({clock(recording[1])})."
        if importing:
            return "Copying sounds into the Imported folder..."
        if state in ("loading", "playing"):
            return f"{'Loading' if state == 'loading' else 'Playing'}: {rel} ({how})."
        if state == "stopping":
            return f"Stopping {rel}."
        if v.state == "not scanned" or (v.state == "scanning" and not v.count):
            return "Looking through the sample folders..."
        text = (slot + " " if slot else "") + "Tap a slot (or press its pad) to hear it; " \
            "again or Stop to fade it out. Hold a slot to rename or delete it."
        if v.problems:
            n = len(v.problems)
            text += f" {n} file{'s' if n != 1 else ''} cannot be used (see the System page)."
        return text
