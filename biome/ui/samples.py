"""The Samples page (shared sample library, milestone SL-C, DESIGN_SPEC.md §5.2).

Choose a category on the left; the sounds in it are listed on the right with their
length, channels, and "streamed" for long ones that play from disk. Tap a sound to hear
it; tap it again, or Stop, to fade it out. The audition level (Roy, SL-B: "a little
quiet") goes from 18 dB quieter to 6 dB louder than before, and is remembered.
Auditions always pass the master volume and safety stage.

Like every page, it only reads snapshots and sends requests to the control thread.
Opening it looks through the sample folders again, so new sounds appear.
"""

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QFileDialog, QLineEdit, QHBoxLayout, QLabel, QScrollArea, QScroller, QVBoxLayout,
                               QWidget)

from ..core.samples import DEMO
from ..core.sample_bank import AUDITION_DB_RANGE, STREAM_SECONDS
from . import theme
from .widgets import ParamSlider, TouchButton, _font

ALL = ""                    # the "All" category
MAX_ROWS = 200              # rows shown at once; more are listed by category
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


class SamplesPage(QWidget):
    back = Signal()

    def __init__(self, control, parent=None):
        super().__init__(parent)
        self.control = control
        self.scale = 1.0
        self.category = ALL
        self._nav_sample = ""            # NAV-B: the sound the Launchpad arrows are on
        self.heading = QLabel("Samples")
        self.back_button = TouchButton("Back", theme.ACCENT)
        self.back_button.clicked.connect(self.back.emit)
        head = QHBoxLayout()
        head.addWidget(self.heading, 1)
        head.addWidget(self.back_button, 0)

        self.cat_box = QVBoxLayout()
        self.cat_box.addStretch(1)
        cat_inner = QWidget()
        cat_inner.setLayout(self.cat_box)
        self.cat_scroll = _scroll(cat_inner)
        self.cat_rows: dict[str, TouchButton] = {}

        self.empty = QLabel("")
        self.empty.setWordWrap(True)
        self.sound_box = QVBoxLayout()
        self.sound_box.addWidget(self.empty)
        self.sound_box.addStretch(1)
        sound_inner = QWidget()
        sound_inner.setLayout(self.sound_box)
        self.sound_scroll = _scroll(sound_inner)
        self.sound_rows: dict[str, TouchButton] = {}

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
        # SG-D: give the sound tapped last to an instrument's sound slot (Spore cloud).
        self.use_button = TouchButton("Use for Spore", theme.ACCENT)
        self.use_button.clicked.connect(self._use)
        self.use_button.hide()
        self._tapped = ""
        self._slots: tuple = ()
        self._focus = None               # (slot, label, chosen) "Use for" chooses for
        self.status = QLabel("")
        self.status.setWordWrap(True)
        controls = QHBoxLayout()
        controls.addWidget(self.level, 3)
        controls.addWidget(self.stop, 1)
        controls.addWidget(self.record, 1)
        controls.addWidget(self.import_button, 1)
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
        body.addWidget(self.cat_scroll, 2)
        body.addWidget(self.sound_scroll, 5)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addLayout(head)
        outer.addLayout(body, 1)
        outer.addWidget(self.controls_box)
        outer.addWidget(self.edit_box)
        outer.addWidget(self.status)
        self.head, self.body, self.controls, self.outer = head, body, controls, outer
        self._sounds: tuple = ()
        self._shown: tuple = (None, None)       # (sounds, category) the rows were built for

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
        for layout in (self.head, self.body, self.controls, self.outer, self.cat_box,
                       self.sound_box, self.edit):
            layout.setSpacing(gap)
        self.heading.setFont(_font(theme.BASE_FONT * 1.2 * scale))
        self.heading.setStyleSheet(f"color: {theme.TEXT_DIM};")
        for label in (self.status, self.empty):
            label.setFont(_font(theme.BASE_FONT * 0.95 * scale))
            label.setStyleSheet(f"color: {theme.TEXT_DIM};")
        self.back_button.set_scale(scale)
        self.back_button.setFixedWidth(int(120 * scale))
        self.level.set_scale(scale)
        for b in (self.stop, self.record, self.import_button, self.rename_button,
                  self.delete_button, self.cancel_button):
            b.set_scale(scale)
        self.name_edit.setFont(_font(theme.BASE_FONT * scale))
        self.name_edit.setFixedHeight(int(theme.MIN_TOUCH * scale))
        self.name_edit.setStyleSheet(
            f"QLineEdit {{ background: {theme.PANEL}; color: {theme.TEXT}; "
            f"border: 1px solid {theme.BORDER}; border-radius: {int(6 * scale)}px; "
            f"padding: 0 {int(10 * scale)}px; }}")
        for b in (*self.cat_rows.values(), *self.sound_rows.values()):
            b.set_scale(scale)

    # Feedback ----------------------------------------------------------------

    def show_snapshot(self, snap) -> None:
        v = snap.samples
        if v.sounds != self._sounds or tuple(v.categories) != tuple(self._cats()):
            self._sounds = v.sounds
            self._rebuild_categories(v)
        nav = getattr(snap, "nav_sample", "")
        if nav and nav != self._nav_sample and nav not in self.sound_rows:
            self.category = ALL                  # NAV-B: the arrows walk the whole library
        if (self._sounds, self.category) != self._shown:
            self._rebuild_sounds(v)
        for name, row in self.cat_rows.items():
            row.set_checked(name == self.category)
        state, rel, how = snap.audition
        for key, row in self.sound_rows.items():
            row.set_checked((state in ("loading", "playing") and key == rel) or key == self.editing)
            row.set_outlined(key == nav)
        if nav != self._nav_sample:              # NAV-B: keep the highlighted sound in view
            self._nav_sample = nav
            if nav in self.sound_rows:
                self.sound_scroll.ensureWidgetVisible(self.sound_rows[nav])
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
            self.status.setText(self._status(v, snap.audition, snap.recording, snap.importing))

    def choose_files(self) -> None:
        """The computer's own file picker (GUI thread); the copying happens on the
        control thread's worker."""
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Import sounds into BIOME", str(Path.home()),
            "Sounds (*.wav *.wave *.aif *.aiff)")
        if paths:
            self.control.command("samples_import", list(paths))

    def _cats(self) -> list:
        return [(k, n) for k, n in getattr(self, "_cat_counts", ())]

    def _rebuild_categories(self, v) -> None:
        for row in self.cat_rows.values():
            self.cat_box.removeWidget(row)
            row.hide()
            row.setParent(None)
        self.cat_rows = {}
        self._cat_counts = tuple(v.categories)
        names = [(ALL, f"All ({v.count})")] + [(c, f"{c} ({n})") for c, n in v.categories]
        if self.category not in dict(names):
            self.category = ALL
        for i, (key, label) in enumerate(names):
            row = TouchButton(label, theme.ACCENT_DIM, on_text=label)
            row.clicked.connect(lambda k=key: self._choose(k))
            row.set_scale(self.scale)
            self.cat_rows[key] = row
            self.cat_box.insertWidget(i, row)
        self._shown = (None, None)

    def _choose(self, category: str) -> None:
        self.category = category

    def _rebuild_sounds(self, v) -> None:
        for row in self.sound_rows.values():
            self.sound_box.removeWidget(row)
            row.hide()
            row.setParent(None)
        self.sound_rows = {}
        sounds = [s for s in v.sounds if self.category in (ALL, s.category)]
        for i, sound in enumerate(sounds[:MAX_ROWS]):
            label = row_text(sound)
            row = TouchButton(label, theme.ACCENT_DIM, on_text=label)
            row.clicked.connect(lambda r=sound.rel: self._tap(r))
            row.long_press_ms = HOLD_MS
            row.long_pressed.connect(lambda r=sound.rel: self.open_edit(r))
            row.set_scale(self.scale)
            self.sound_rows[sound.rel] = row
            self.sound_box.insertWidget(i + 1, row)
        if not v.count:
            folder = next((f.path for f in v.folders if f.kind == "user"), "")
            home = str(Path.home())
            folder = "~" + folder[len(home):] if folder.startswith(home + "/") else folder
            self.empty.setText("No sounds yet. Put WAV or AIFF files in " + (folder or
                               "your sample folder") + " (its subfolders become categories), "
                               "drag them onto this window, use Import, or Record.")
        elif len(sounds) > MAX_ROWS:
            self.empty.setText(f"Showing the first {MAX_ROWS} of {len(sounds)}: choose a "
                               "category on the left to see the rest.")
        else:
            self.empty.setText("")
        self.empty.setVisible(bool(self.empty.text()))
        self._shown = (self._sounds, self.category)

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
        for key, row in self.sound_rows.items():
            row.set_checked(key == rel)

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

    def _use(self) -> None:
        if self._focus and self._tapped:
            self.control.command("use_sample", self._focus[0], self._tapped)

    def _tap(self, rel: str) -> None:
        self._tapped = rel
        row = self.sound_rows.get(rel)
        if row is not None and row.checked:
            self.control.command("audition_stop")        # tap the playing sound: stop
        else:
            self.control.command("audition", rel)

    @staticmethod
    def _status(v, audition, recording=(False, 0.0, ""), importing=False) -> str:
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
        text = "Tap a sound to hear it; tap it again or Stop to fade it out."
        if v.problems:
            n = len(v.problems)
            text += f" {n} file{'s' if n != 1 else ''} cannot be used (see the System page)."
        return text
