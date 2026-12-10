"""The Scenes page (Performance stage, milestone GIG-B): eight scenes, each a whole-rig
setting (front and background instruments, their settings and sounds). Tap a saved
scene to recall it over the Swap fade; save what is playing into the selected slot,
rename it or clear it. Like the rest of the window it only reads snapshots and sends
requests; the control thread does the work (biome/core/scenes.py).
"""

import time

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QGridLayout, QHBoxLayout, QLabel, QLineEdit, QScrollArea,
                               QScroller, QVBoxLayout, QWidget)

from . import theme
from .widgets import TouchButton, _font

CONFIRM_S = 4.0


class ScenesPage(QWidget):
    back = Signal()

    def __init__(self, control, parent=None):
        super().__init__(parent)
        self.control = control
        self.scale = 1.0
        self.selected = 0
        self._followed = -1
        self.heading = QLabel("Scenes")
        self.back_button = TouchButton("Back", theme.ACCENT)
        self.back_button.clicked.connect(self.back.emit)
        head = QHBoxLayout()
        head.addWidget(self.heading, 1)
        head.addWidget(self.back_button, 0)

        self.rows: list[TouchButton] = []
        rows = QVBoxLayout()
        for i in range(8):
            row = TouchButton(f"{i + 1}  (empty)", theme.ACCENT_DIM, checkable=True,
                              on_text=f"{i + 1}  (empty)")
            row.clicked.connect(lambda i=i: self._tapped(i))
            self.rows.append(row)
            rows.addWidget(row)
        rows.addStretch(1)
        inner = QWidget()
        inner.setLayout(rows)
        # Eight rows may not fit the window: drag to scroll, as on the Presets page.
        self.scroll = QScrollArea()
        self.scroll.setWidget(inner)
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet(f"background: {theme.BACKGROUND};")
        QScroller.grabGesture(self.scroll.viewport(), QScroller.LeftMouseButtonGesture)

        self.name_field = QLineEdit()
        self.name_field.setPlaceholderText("Scene name")
        self.name_field.setMaxLength(30)
        self.save = TouchButton("Save what is playing here", theme.ACCENT)
        self.rename = TouchButton("Rename", theme.ACCENT)
        self.clear = TouchButton("Clear", theme.BAD)
        # GIG-C: per scene; off by default.
        self.alive = TouchButton("Keep what's alive: off", theme.ACCENT, checkable=True,
                                 on_text="Keep what's alive: on")
        self.alive.clicked.connect(self._alive)
        self.status = QLabel("")
        self.status.setWordWrap(True)
        self.help = QLabel("Tap a saved scene to bring it in over the Swap fade (System "
                           "page). A scene keeps the front and background instruments, "
                           "their settings and sounds, and (if 'Keep what\'s alive' is on for it) "
                           "MYCELIUM's organisms and ORBITAL's objects; never master volume or "
                           "Mute. On the Launchpad Pro: right buttons 1 to 6 "
                           "tap = recall, Shift + tap = save.")
        self.help.setWordWrap(True)
        self.save.clicked.connect(self._save)
        self.rename.clicked.connect(self._rename)
        self.clear.clicked.connect(self._clear)
        self._save_armed = self._clear_armed = 0.0
        actions = QGridLayout()
        actions.addWidget(self.name_field, 0, 0, 1, 2)
        actions.addWidget(self.save, 1, 0, 1, 2)
        actions.addWidget(self.alive, 2, 0, 1, 2)
        actions.addWidget(self.rename, 3, 0)
        actions.addWidget(self.clear, 3, 1)
        actions.addWidget(self.status, 4, 0, 1, 2)
        actions.addWidget(self.help, 5, 0, 1, 2)
        actions.setRowStretch(6, 1)

        body = QHBoxLayout()
        body.addWidget(self.scroll, 1)
        body.addLayout(actions, 1)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addLayout(head)
        outer.addLayout(body, 1)
        self.head, self.body, self.rows_box, self.actions, self.outer = head, body, rows, actions, outer
        self._views: tuple = ()

    # Actions ------------------------------------------------------------------

    def _tapped(self, i: int) -> None:
        self.selected = i
        self._disarm()
        view = self._views[i] if i < len(self._views) else None
        if view is not None and view.name:
            self.name_field.setText(view.name)
            self.control.command("scene_recall", i)
        else:
            self.name_field.clear()
        self._refresh_rows()

    def _filled(self) -> bool:
        return self.selected < len(self._views) and bool(self._views[self.selected].name)

    def _save(self) -> None:
        now = time.monotonic()
        if self._filled() and now - self._save_armed > CONFIRM_S:
            self._save_armed = now                     # a saved scene needs a second tap
            self.save.text = self.save.on_text = "Tap again to replace"
            self.save.update()
            return
        self._disarm()
        typed = self.name_field.text().strip()
        if typed:
            self.control.command("scene_save_now", self.selected, typed)
        else:
            self.control.command("scene_save_now", self.selected)

    def _alive(self) -> None:
        """On or off for the selected scene (the toggle already flipped itself)."""
        if self._filled():
            self.control.command("scene_alive", self.selected, self.alive.checked)
        else:
            self.alive.set_checked(False)

    def _rename(self) -> None:
        typed = self.name_field.text().strip()
        if self._filled() and typed:
            self.control.command("scene_rename", self.selected, typed)

    def _clear(self) -> None:
        now = time.monotonic()
        if not self._filled():
            return
        if now - self._clear_armed <= CONFIRM_S:
            self._disarm()
            self.control.command("scene_clear", self.selected)
        else:
            self._clear_armed = now
            self.clear.text = self.clear.on_text = "Tap again to clear"
            self.clear.update()

    def _disarm(self) -> None:
        self._save_armed = self._clear_armed = 0.0
        for button, text in ((self.save, "Save what is playing here"), (self.clear, "Clear")):
            if button.text != text:
                button.text = button.on_text = text
                button.update()

    # Layout -------------------------------------------------------------------

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        gap = int(8 * scale)
        for layout in (self.head, self.body, self.rows_box, self.actions, self.outer):
            layout.setSpacing(gap)
        self.heading.setFont(_font(theme.BASE_FONT * 1.2 * scale))
        self.heading.setStyleSheet(f"color: {theme.TEXT_DIM};")
        for label in (self.status, self.help):
            label.setFont(_font(theme.BASE_FONT * 0.95 * scale))
            label.setStyleSheet(f"color: {theme.TEXT_DIM};")
        self.name_field.setFont(_font(theme.BASE_FONT * 1.1 * scale))
        self.name_field.setMinimumHeight(int(theme.MIN_TOUCH * scale))
        self.name_field.setStyleSheet(
            f"color: {theme.TEXT}; background: {theme.PANEL}; border: 1px solid {theme.BORDER};"
            f" border-radius: {int(6 * scale)}px; padding: 0 {int(8 * scale)}px;")
        self.back_button.set_scale(scale)
        self.back_button.setFixedWidth(int(120 * scale))
        for b in (self.save, self.rename, self.clear, self.alive, *self.rows):
            b.set_scale(scale)

    # Feedback -----------------------------------------------------------------

    def _refresh_rows(self) -> None:
        for i, row in enumerate(self.rows):
            view = self._views[i] if i < len(self._views) else None
            if view is not None and view.name:
                pair = view.front + (f" + {view.bed}" if view.bed else "")
                label = f"{i + 1}  {view.name}: {pair}" + (
                    ("  (alive)" if view.has_state else "  (alive: save again)") if view.alive else "")
            else:
                label = f"{i + 1}  (empty)"
            if row.text != label:
                row.text = row.on_text = label
                row.update()
            row.set_checked(i == self.selected)

    def show_snapshot(self, snap) -> None:
        self._views = tuple(snap.scenes)
        if snap.scene_now != self._followed:           # a controller recalled or saved one
            self._followed = snap.scene_now
            if snap.scene_now >= 0:
                self.selected = snap.scene_now
                if not self.name_field.hasFocus() and snap.scene_now < len(self._views):
                    self.name_field.setText(self._views[snap.scene_now].name)
        self._refresh_rows()
        view = self._views[self.selected] if self.selected < len(self._views) else None
        self.alive.set_checked(bool(view and view.name and view.alive))
        self.alive.setEnabled(bool(view and view.name))
        busy = "Changing the rig over the Swap fade... " if snap.scene_busy else ""
        playing = f"Now: {snap.instrument}" + (f" in front, {snap.bed} behind." if snap.bed else ".")
        state = (f"Scene {snap.scene_now + 1} was the last recalled or saved. "
                 if snap.scene_now >= 0 else "")
        self.status.setText(busy + state + playing)
        now = time.monotonic()
        if (self._save_armed and now - self._save_armed > CONFIRM_S) or \
                (self._clear_armed and now - self._clear_armed > CONFIRM_S):
            self._disarm()
