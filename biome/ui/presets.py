"""The presets page (Stage 1, milestone 1C): recall, save, rename, duplicate and delete
the active instrument's parameter presets, and go back to the default settings.

Like the rest of the window it only reads snapshots and sends requests: every file
operation happens on the control thread (biome/core/control.py).
"""

import time

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QGridLayout, QHBoxLayout, QLabel, QLineEdit, QScrollArea,
                               QScroller, QVBoxLayout, QWidget)

from . import theme
from .widgets import TouchButton, _font

CONFIRM_S = 3.0


class PresetPage(QWidget):
    back = Signal()

    def __init__(self, control, parent=None):
        super().__init__(parent)
        self.control = control
        self.scale = 1.0
        self.heading = QLabel("Presets")
        self.back_button = TouchButton("Back", theme.ACCENT)
        self.back_button.clicked.connect(self.back.emit)
        head = QHBoxLayout()
        head.addWidget(self.heading, 1)
        head.addWidget(self.back_button, 0)

        # Preset list: one large row per preset; tap to recall. Drag to scroll.
        self.rows: dict[tuple, TouchButton] = {}
        self._listed: tuple = ()
        self.list_box = QVBoxLayout()
        self.list_box.addStretch(1)
        inner = QWidget()
        inner.setLayout(self.list_box)
        self.scroll = QScrollArea()
        self.scroll.setWidget(inner)
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet(f"background: {theme.BACKGROUND};")
        QScroller.grabGesture(self.scroll.viewport(), QScroller.LeftMouseButtonGesture)

        # Actions on the current preset.
        self.name_field = QLineEdit()
        self.name_field.setPlaceholderText("Preset name")
        self.name_field.setMaxLength(40)
        self.save = TouchButton("Save", theme.ACCENT)
        self.save_new = TouchButton("Save as new", theme.ACCENT)
        self.rename = TouchButton("Rename", theme.ACCENT)
        self.duplicate = TouchButton("Duplicate", theme.ACCENT)
        self.delete = TouchButton("Delete", theme.BAD)
        self.defaults = TouchButton("Default settings", theme.WARN)
        self.status = QLabel("")
        self.status.setWordWrap(True)
        self.save.clicked.connect(lambda: self.control.command("preset_save"))
        self.save_new.clicked.connect(self._save_new)
        self.rename.clicked.connect(
            lambda: self.control.command("preset_rename", self.name_field.text()))
        self.duplicate.clicked.connect(lambda: self.control.command("preset_duplicate"))
        self.delete.clicked.connect(self._delete)
        self.defaults.clicked.connect(lambda: self.control.command("preset_defaults"))
        self._delete_armed = 0.0
        actions = QGridLayout()
        actions.addWidget(self.name_field, 0, 0, 1, 2)
        actions.addWidget(self.save, 1, 0)
        actions.addWidget(self.save_new, 1, 1)
        actions.addWidget(self.rename, 2, 0)
        actions.addWidget(self.duplicate, 2, 1)
        actions.addWidget(self.delete, 3, 0)
        actions.addWidget(self.defaults, 3, 1)
        actions.addWidget(self.status, 4, 0, 1, 2)
        actions.setRowStretch(5, 1)

        body = QHBoxLayout()
        body.addWidget(self.scroll, 1)
        body.addLayout(actions, 1)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addLayout(head)
        outer.addLayout(body, 1)
        self.head, self.body, self.actions, self.outer = head, body, actions, outer
        self._current = ("", "")

    # Actions ------------------------------------------------------------------

    def _save_new(self) -> None:
        typed = self.name_field.text().strip()
        name = typed if typed and typed != self._current[0] else ""
        self.control.command("preset_save_new", name)      # empty: BIOME picks a name

    def _delete(self) -> None:
        """Two taps: deleting a preset cannot be undone."""
        now = time.monotonic()
        if now - self._delete_armed <= CONFIRM_S:
            self._delete_armed = 0.0
            self.delete.text = self.delete.on_text = "Delete"
            self.control.command("preset_delete")
        else:
            self._delete_armed = now
            self.delete.text = self.delete.on_text = "Tap again to delete"
        self.delete.update()

    # Layout -------------------------------------------------------------------

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        gap = int(8 * scale)
        for layout in (self.head, self.body, self.actions, self.outer, self.list_box):
            layout.setSpacing(gap)
        self.heading.setFont(_font(theme.BASE_FONT * 1.2 * scale))
        self.heading.setStyleSheet(f"color: {theme.TEXT_DIM};")
        self.status.setFont(_font(theme.BASE_FONT * 0.95 * scale))
        self.status.setStyleSheet(f"color: {theme.TEXT_DIM};")
        self.name_field.setFont(_font(theme.BASE_FONT * 1.1 * scale))
        self.name_field.setMinimumHeight(int(theme.MIN_TOUCH * scale))
        self.name_field.setStyleSheet(
            f"color: {theme.TEXT}; background: {theme.PANEL}; border: 1px solid {theme.BORDER};"
            f" border-radius: {int(6 * scale)}px; padding: 0 {int(8 * scale)}px;")
        self.back_button.set_scale(scale)
        self.back_button.setFixedWidth(int(120 * scale))
        for b in (self.save, self.save_new, self.rename, self.duplicate, self.delete,
                  self.defaults, *self.rows.values()):
            b.set_scale(scale)

    # Feedback -----------------------------------------------------------------

    def show_snapshot(self, snap) -> None:
        if snap.presets != self._listed:
            self._rebuild(snap.presets)
        current = (snap.preset, snap.preset_kind)
        if current != self._current:
            self._current = current
            if not self.name_field.hasFocus():
                self.name_field.setText(snap.preset)
        for key, row in self.rows.items():
            row.set_checked(key == current)
        user = snap.preset_kind == "user"
        any_preset = bool(snap.preset)
        for button, enabled in ((self.save, user), (self.rename, user), (self.delete, user),
                                (self.duplicate, any_preset)):
            button.setEnabled(enabled)
        self.heading.setText(f"Presets: {snap.instrument}")
        if snap.preset:
            state = " (changed, not saved)" if snap.preset_modified else ""
            kind = "factory preset" if snap.preset_kind == "factory" else "your preset"
            self.status.setText(f"Current: {snap.preset}, {kind}{state}.")
        else:
            self.status.setText("No preset chosen. Tap one to hear it, or save the "
                                "current settings with Save as new.")
        if self._delete_armed and time.monotonic() - self._delete_armed > CONFIRM_S:
            self._delete_armed = 0.0
            self.delete.text = self.delete.on_text = "Delete"
            self.delete.update()

    def _rebuild(self, presets) -> None:
        for row in self.rows.values():
            self.list_box.removeWidget(row)
            row.hide()
            row.setParent(None)
        self.rows = {}
        for i, view in enumerate(presets):
            label = view.name + ("  (factory)" if view.kind == "factory" else "")
            if view.problem:
                label += "  (cannot load)"
            row = TouchButton(label, theme.ACCENT_DIM, on_text=label)
            row.clicked.connect(lambda v=view: self.control.command("preset_recall", v.name, v.kind))
            row.set_scale(self.scale)
            self.rows[(view.name, view.kind)] = row
            self.list_box.insertWidget(i, row)
        self._listed = presets
