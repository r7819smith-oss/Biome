"""The System page (Stage 1, milestone 1D): audio input, screen settings and
diagnostics, so problems can be looked at without the Terminal.

- Input gain and dry monitoring (DESIGN_SPEC.md §5.1). Dry monitoring is off by
  default: with speakers it can feed back, so use headphones when turning it up.
- Picture on or off (spec §8: BIOME stays usable without the visualisation), and the
  screen update rate (30 or 15 times a second).
- Diagnostics: version, audio server state and load, late messages, the slowest
  control-loop pass, synths, memory, controllers and recent messages.
- Trying sounds: on the Samples page (SL-C; SL-B had buttons here).
- The phone and iPad page (WEB-A): on or off, where to find it and its access code.
- Updates from GitHub (UPD-A, Mac mini only): check, download, restart into the new
  version (a second tap confirms), or go back to the previous one.
- The sample library (SL-A): how many sounds were found, in which categories, which
  files cannot be used. Opening the page looks through the folders again, so new
  sounds appear without restarting BIOME.
"""

from pathlib import Path

import time

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (QGridLayout, QHBoxLayout, QLabel, QScrollArea,
                               QSizePolicy, QVBoxLayout, QWidget)

from .. import __version__
from . import theme
from .widgets import ParamSlider, TouchButton, _font

INPUT_IDS = ("input.gain", "input.dry", "bed.level", "bed.fade",
             "music.tempo", "music.key", "music.scale",
             "climate.energy", "climate.density", "climate.stability", "climate.rate",
             "connect.master", "connect.struck", "connect.shelter", "connect.remember", "connect.replay",
             "weather.now", "weather.intensity", "climate.reach", "weather.auto",
             "memory.on", "memory.strength", "memory.fast", "memory.scenes")   # 0.11.0a1: climate dials; 0.11.3a1: Connections


class SystemPage(QWidget):
    back = Signal()
    picture_changed = Signal(bool)
    rate_changed = Signal(int)

    CONFIRM_S = 4.0             # a second tap within this time confirms a restart

    def __init__(self, control, remote=None, parent=None, updater=None, visuals=None):
        super().__init__(parent)
        self.control = control
        self.remote = remote
        self.updater = updater
        self.visuals = visuals                  # 0.10.40a2: Show visuals button (visualiser launcher)
        self.heading = QLabel("System")
        self.back_button = TouchButton("Back", theme.ACCENT)
        self.back_button.clicked.connect(self.back.emit)
        head = QHBoxLayout()
        head.addWidget(self.heading, 1)
        head.addWidget(self.back_button, 0)

        names = {v.id: v.name for v in control.snapshot().params}
        self.sliders = {}
        for pid in INPUT_IDS:
            slider = ParamSlider(pid, names.get(pid, pid))
            slider.moved.connect(lambda p, pos: self.control.command("set_position", p, pos))
            self.sliders[pid] = slider
        # 0.7.0a5 (Roy): one switch for every scene, next to the Swap fade it uses.
        self.keep_alive = TouchButton("Scenes keep what's alive: off", theme.ACCENT,
                                      checkable=True, on_text="Scenes keep what's alive: on")
        self.keep_alive.toggled.connect(lambda on: self.control.command("scene_keep_alive", on))
        # 0.12.20a1 (Roy 2026-12-28): recordings also save one stem per instrument, in a folder
        self.record_stems = TouchButton("Record stems: off", theme.ACCENT, checkable=True,
                                        on_text="Record stems: on")
        self.record_stems.toggled.connect(lambda on: self.control.command("record_stems", on))
        # 0.10.0 (Roy: the UMC22 with one source sounded mono): how the two inputs become stereo
        self.input_mode = TouchButton("Line in: automatic", theme.ACCENT)
        self.input_mode.clicked.connect(self._next_input_mode)
        self._input_mode_now = 4
        # 0.10.1a2 (Roy): the same as choosing the sound in and out again, in one tap.
        self.reopen = TouchButton("Sound stopped? Reopen audio", theme.WARN)
        self.reopen.clicked.connect(lambda: self.control.command("panic_audio"))
        # 0.10.1a19 (Roy: a Restart button in the System area): relaunches the whole app; two taps, so it
        # cannot fire by accident on stage. Only where BIOME runs from the mini's release folders.
        self.restart_app = TouchButton("Restart BIOME", theme.ACCENT)
        self.restart_app.clicked.connect(self._restart_app_tapped)
        if updater is None or not updater.available:
            self.restart_app.hide()
        # 0.10.40a2 (Roy): a button instead of Terminal. One tap starts or stops the separate visualiser.
        self.visuals_button = TouchButton("Show visuals", theme.ACCENT)
        self.visuals_button.clicked.connect(self._visuals_tapped)
        self.look_button = TouchButton("Visuals look: Light", theme.ACCENT)     # 0.10.65a1: Light, Tide or Characters
        self.look_button.clicked.connect(self._look_tapped)
        # 0.10.52a1 (Roy: a setting for how busy and how intense the Tide is)
        self.busy_button = TouchButton("Busy: Normal", theme.ACCENT)
        self.busy_button.clicked.connect(self._busy_tapped)
        self.intensity_button = TouchButton("Intensity: Normal", theme.ACCENT)
        self.intensity_button.clicked.connect(self._intensity_tapped)
        self.threads_button = TouchButton("Squiggles: On", theme.ACCENT)       # 0.10.71a1 (Roy): the threads on or off
        self.threads_button.clicked.connect(self._threads_tapped)
        self.brightness_button = TouchButton("Brightness: Normal", theme.ACCENT)   # 0.10.89a1 (Roy): lift the picture for a projector
        self.brightness_button.clicked.connect(self._brightness_tapped)
        self.gig_button = TouchButton("Gig preset", theme.ACCENT)               # 0.10.88a1 (Roy): one tap for the performance settings
        self.gig_button.clicked.connect(self._gig_tapped)
        if visuals is not None:
            self.look_button.text = "Visuals look: " + {"tide": "Tide", "light": "Light"}.get(visuals.look, "Characters")
        if visuals is None:
            self.visuals_button.hide()
            self.look_button.hide()
            self.busy_button.hide()
            self.intensity_button.hide()
            self.threads_button.hide()
            self.gig_button.hide()
            self.brightness_button.hide()
        # 0.10.1a18 (Roy: cut-outs): a bigger audio buffer rides out short bursts of work.
        self.buffer = TouchButton("Audio buffer: 256 (least delay)", theme.ACCENT)
        self.buffer.clicked.connect(self._next_buffer)
        self._buffer_now = 256
        self.input_note = QLabel("Dry monitoring sends the inputs straight to the outputs. "
                                 "With speakers this can feed back: use headphones.")
        self.input_note.setWordWrap(True)

        # 0.10.1a13 (Roy: "one Screen setting"): the picture on or off and the redraw rate were two
        # buttons; one button now steps through the three useful combinations.
        self.screen = TouchButton(self.SCREEN_MODES[0][0], theme.ACCENT)
        self._screen_mode = 0
        self.screen.clicked.connect(self._step_screen)
        self.screen_note = QLabel("The large instrument display on the play screen and how often "
                                  "the screen redraws. The lower settings use less processing; "
                                  "the sound is not affected.")
        self.screen_note.setWordWrap(True)
        self.samples = QLabel("")
        self.samples.setWordWrap(True)

        # Sound output (AO-A): tap to step through the Mac's setting and each output;
        # the choice is used a moment after the last tap, so stepping past a device
        # does not restart the sound for it.
        self.output = TouchButton("Sound out: the Mac's setting", theme.ACCENT)
        self.output.clicked.connect(self._step_output)
        self._outputs: tuple = ()
        self._output_pick = None            # what the button shows; None = the Mac's setting
        self._output_sent = None
        self._output_timer = QTimer(self)
        self._output_timer.setSingleShot(True)
        self._output_timer.timeout.connect(self._send_output)

        # Sound input (SD-A), the same way: Roy, 2026-12-04, "choose between umc22
        # external interface or the Mac mini line in".
        self.input_dev = TouchButton("Sound in: the Mac's setting", theme.ACCENT)
        self.input_dev.clicked.connect(self._step_input)
        self._inputs: tuple = ()
        self._input_pick = None
        self._input_timer = QTimer(self)
        self._input_timer.setSingleShot(True)
        self._input_timer.timeout.connect(self._send_input)

        # 0.7.0a2 tidy (Roy, 2026-12-10: "the system page is very crowded"): the two
        # sound devices keep a full row each, the sliders and the two screen buttons sit
        # two to a row, and the notes follow below them.
        left = QGridLayout()
        left.addWidget(self.reopen, 0, 0, 1, 2)       # 0.10.1a17: first and full width, so it is found at once
        left.addWidget(self.restart_app, 1, 0, 1, 2)
        left.addWidget(self.visuals_button, 2, 0, 1, 2)
        left.addWidget(self.look_button, 3, 0, 1, 2)
        left.addWidget(self.busy_button, 4, 0)
        left.addWidget(self.intensity_button, 4, 1)
        left.addWidget(self.threads_button, 5, 0)
        left.addWidget(self.brightness_button, 5, 1)
        left.addWidget(self.gig_button, 6, 0, 1, 2)
        left.addWidget(self.output, 7, 0, 1, 2)
        left.addWidget(self.input_dev, 8, 0, 1, 2)
        sliders = list(self.sliders.values())
        for i, slider in enumerate(sliders):
            left.addWidget(slider, 9 + i // 2, i % 2)
        row = 9 + (len(sliders) + 1) // 2
        self.connect_note = QLabel("")                       # 0.11.3a2: is Struck working, and if not, why not
        self.connect_note.setWordWrap(True)
        self.connect_note.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        left.addWidget(self.connect_note, row, 0, 1, 2)
        row += 1
        left.addWidget(self.keep_alive, row, 0, 1, 2)
        row += 1
        left.addWidget(self.record_stems, row, 0, 1, 2)
        row += 1
        left.addWidget(self.screen, row, 0, 1, 2)
        # 0.10.1a13 (Roy: Everyday and Advanced): the rarely used settings hide until asked for.
        self.advanced = TouchButton("Advanced settings: hidden", theme.ACCENT, checkable=True,
                                    on_text="Advanced settings: shown")
        self.advanced.toggled.connect(self._show_advanced)
        left.addWidget(self.advanced, row + 1, 0, 1, 2)
        left.addWidget(self.buffer, row + 2, 0, 1, 2)
        left.addWidget(self.input_mode, row + 3, 0, 1, 2)
        left.addWidget(self.input_note, row + 4, 0, 1, 2)
        left.addWidget(self.screen_note, row + 5, 0, 1, 2)
        left.setColumnStretch(0, 1)
        left.setColumnStretch(1, 1)
        left.setRowStretch(row + 6, 1)
        # The phone and iPad page (WEB-A, AD-42).
        self.web = TouchButton("Phone and iPad page: off", theme.ACCENT, checkable=True,
                               on_text="Phone and iPad page: on")
        self.web.toggled.connect(self._web_switched)
        self.web_code = TouchButton("Choose access code", theme.ACCENT)
        self.web_code.clicked.connect(self._web_choose_code)
        self.web_note = QLabel("")
        self.web_note.setWordWrap(True)
        web_row = QHBoxLayout()
        web_row.addWidget(self.web, 2)
        web_row.addWidget(self.web_code, 1)
        if remote is None:
            self.web.hide()
            self.web_code.hide()
            self.web_note.hide()
        else:
            self.web.set_checked(remote.running)
            self._show_web()
        self.web_row = web_row             # placed on the right, under the diagnostics
        # Updates from GitHub (UPD-A, AD-45): only on the Mac mini's release folders.
        self.update = TouchButton("Check for update", theme.ACCENT)
        self.update.clicked.connect(self._update_tapped)
        self.go_back = TouchButton("Go back", theme.ACCENT)
        self.go_back.clicked.connect(self._go_back_tapped)
        self.update_note = QLabel("")
        self.update_note.setWordWrap(True)
        update_row = QHBoxLayout()
        update_row.addWidget(self.update, 2)
        update_row.addWidget(self.go_back, 1)
        self.update_row = update_row
        self._confirm = ("", 0.0)          # (which button, when) waiting for a second tap
        if updater is None or not updater.available or not updater.enabled:
            for w in (self.update, self.go_back, self.update_note):
                w.hide()
        # Long wrapped text must not set a column's width: both columns share the page
        # evenly, and the text wraps to whatever it gets.
        for label in (self.input_note, self.screen_note, self.samples):
            label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.info = QLabel("")
        self.info.setWordWrap(True)
        self.log = QLabel("")
        self.log.setWordWrap(True)
        for label in (self.info, self.log, self.web_note, self.update_note):
            label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        right = QVBoxLayout()
        right.addWidget(self.info)
        right.addLayout(self.web_row)
        right.addWidget(self.web_note)
        right.addLayout(self.update_row)
        right.addWidget(self.update_note)
        right.addWidget(self.samples)
        right.addWidget(self.log)
        right.addStretch(1)
        # Advanced: the line-in mode, the phone and iPad page and updates (each only where it applies).
        self._advanced_widgets = [self.buffer, self.input_mode, self.input_note, self.screen_note]
        if remote is not None:
            self._advanced_widgets += [self.web, self.web_code, self.web_note]
        if updater is not None and updater.available and updater.enabled:
            self._advanced_widgets += [self.update, self.go_back, self.update_note]

        # Two equal columns. Each sits in a widget that ignores its contents' preferred
        # width, so a long line in one column cannot squeeze the other.
        left_box, right_box = QWidget(), QWidget()
        left_box.setLayout(left)
        right_box.setLayout(right)
        for box in (left_box, right_box):
            box.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            box.layout().setContentsMargins(0, 0, 0, 0)
        body = QHBoxLayout()
        body.addWidget(left_box, 1)
        body.addWidget(right_box, 1)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addLayout(head)
        # Scrolls (with a bar, as the Controls page does) when the page is taller than the
        # window, so rows never draw over each other.
        inner = QWidget()
        inner.setLayout(body)
        self.scroll = QScrollArea()
        self.scroll.setWidget(inner)
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        outer.addWidget(self.scroll, 1)
        self._show_advanced(False)           # after the layouts have adopted the widgets
        self.head, self.left, self.right, self.body, self.outer = head, left, right, body, outer

    def _show_advanced(self, on: bool) -> None:
        for w in self._advanced_widgets:
            w.setVisible(bool(on) and (w is not self.go_back or getattr(self, "_previous", True)))

    def _web_switched(self, on: bool) -> None:
        self.web.set_checked(self.remote.switch(on))
        self._show_web()

    def _web_choose_code(self) -> None:
        """Type a code (4-8 digits) that stays until changed; leave it empty for a new
        random one."""
        from PySide6.QtWidgets import QInputDialog
        text, ok = QInputDialog.getText(self, "Access code",
                                        "Access code for the phone and iPad page (4-8 digits).\n"
                                        "Leave empty for a new random code.",
                                        text=self.remote.code)
        if ok:
            self._web_set_code(text)

    def _web_set_code(self, text: str) -> None:
        if not text.strip():
            self.remote.new_code()
        elif not self.remote.set_code(text):
            self.web_note.setText("The access code must be 4 to 8 digits.")
            return
        self._show_web()

    def _show_web(self) -> None:
        r = self.remote
        if r is None:
            return
        if r.running:
            where = r.addresses()
            text = (f"In Safari on the same Wi-Fi: {where[0] if where else '(no address)'}"
                    + (f"  (or {where[1].removeprefix('http://')})" if len(where) > 1 else "")
                    + f"\nAccess code: {r.code}")
        elif r.problem:
            text = f"Could not start: {r.problem}."
        else:
            text = "Field, meters, presets and settings on an iPhone or iPad on your home Wi-Fi."
        if self.web_note.text() != text:
            self.web_note.setText(text)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.control.command("samples_rescan")      # pick up sounds added since

    SCREEN_MODES = (("Screen: picture, 30 a second", True, 30),
                    ("Screen: picture, 15 a second", True, 15),
                    ("Screen: bars only (saves most)", False, 15))

    def show_settings(self, picture: bool, fps: int) -> None:
        """Show the settings the window started with (without emitting changes)."""
        self._screen_mode = 2 if not picture else (1 if fps <= 15 else 0)
        self.screen.text = self.SCREEN_MODES[self._screen_mode][0]
        self.screen.update()

    def _step_screen(self) -> None:
        self._screen_mode = (self._screen_mode + 1) % len(self.SCREEN_MODES)
        text, picture, fps = self.SCREEN_MODES[self._screen_mode]
        self.screen.text = text
        self.screen.update()
        self.rate_changed.emit(fps)
        self.picture_changed.emit(picture)

    def set_scale(self, scale: float) -> None:
        gap = int(8 * scale)
        for layout in (self.head, self.left, self.right, self.body, self.outer):
            layout.setSpacing(gap)
        self.heading.setFont(_font(theme.BASE_FONT * 1.2 * scale))
        self.heading.setStyleSheet(f"color: {theme.TEXT_DIM};")
        self.web_row.setSpacing(gap)
        self.update_row.setSpacing(gap)
        self.update.set_scale(scale)
        self.go_back.set_scale(scale)
        for label in (self.input_note, self.connect_note, self.screen_note, self.info, self.log,
                      self.samples, self.web_note, self.update_note):
            label.setFont(_font(theme.BASE_FONT * 0.95 * scale))
            label.setStyleSheet(f"color: {theme.TEXT_DIM};")
        self.info.setStyleSheet(f"color: {theme.TEXT};")
        self.back_button.set_scale(scale)
        self.back_button.setFixedWidth(int(120 * scale))
        for w in (*self.sliders.values(),):
            w.set_scale(scale)
        self.advanced.set_scale(scale)
        self.restart_app.set_scale(scale)
        self.visuals_button.set_scale(scale)
        self.look_button.set_scale(scale)
        self.busy_button.set_scale(scale)
        self.threads_button.set_scale(scale)
        self.gig_button.set_scale(scale)
        self.brightness_button.set_scale(scale)
        self.intensity_button.set_scale(scale)
        self.buffer.set_scale(scale)
        self.keep_alive.set_scale(scale)
        self.record_stems.set_scale(scale)
        self.input_mode.set_scale(scale)
        self.reopen.set_scale(scale)
        self.screen.set_scale(scale)
        self.output.set_scale(scale)
        self.input_dev.set_scale(scale)
        self.web.set_scale(scale)
        self.web_code.set_scale(scale)

    OUTPUT_APPLY_MS = 1500

    def _step_output(self) -> None:
        choices = [None, *self._outputs]
        i = choices.index(self._output_pick) if self._output_pick in choices else 0
        self._output_pick = choices[(i + 1) % len(choices)]
        self._show_output(self._output_pick, "")
        self._output_timer.start(self.OUTPUT_APPLY_MS)

    def _send_output(self) -> None:
        self._output_sent = self._output_pick
        self.control.command("audio_output", self._output_pick)

    def _step_input(self) -> None:
        choices = [None, *self._inputs]
        i = choices.index(self._input_pick) if self._input_pick in choices else 0
        self._input_pick = choices[(i + 1) % len(choices)]
        self._show_input(self._input_pick, "")
        self._input_timer.start(self.OUTPUT_APPLY_MS)

    def _send_input(self) -> None:
        self.control.command("audio_input", self._input_pick)

    def _show_input(self, pick, now: str) -> None:
        if pick is None:
            self.input_dev.text = "Sound in: the Mac's setting" + (f" ({now.strip()})" if now else "")
        else:
            self.input_dev.text = f"Sound in: {pick.strip()}"
        self.input_dev.update()

    def _show_output(self, pick, now: str) -> None:
        if pick is None:
            self.output.text = "Sound out: the Mac's setting" + (f" ({now})" if now else "")
        else:
            self.output.text = f"Sound out: {pick.strip()}"
        self.output.update()

    # Updates (UPD-A) ---------------------------------------------------------

    def _confirmed(self, which: str) -> bool:
        """True on the second tap of `which` within CONFIRM_S; the first only asks."""
        name, at = self._confirm
        if name == which and time.monotonic() - at < self.CONFIRM_S:
            self._confirm = ("", 0.0)
            return True
        self._confirm = (which, time.monotonic())
        self.show_update()
        return False

    def _update_tapped(self) -> None:
        u = self.updater
        state = u.view()[0]
        if state in ("idle", "latest", "problem"):
            u.check()
        elif state == "available":
            u.download()
        elif state == "ready" and self._confirmed("restart"):
            u.restart()
        self.show_update()

    def _visuals_tapped(self) -> None:
        if self.visuals is not None:
            self.visuals.toggle()
            self._show_visuals()

    def _busy_tapped(self) -> None:
        if self.visuals is not None:
            self.visuals.step_busy()
            self._show_visuals()

    def _intensity_tapped(self) -> None:
        if self.visuals is not None:
            self.visuals.step_intensity()
            self._show_visuals()

    def _threads_tapped(self) -> None:
        if self.visuals is not None:
            self.visuals.toggle_threads()
            self._show_visuals()

    def _look_tapped(self) -> None:
        if self.visuals is not None:
            self.visuals.toggle_look()
            self._show_visuals()

    def _brightness_tapped(self) -> None:
        if self.visuals is not None:
            self.visuals.step_brightness()
            self._show_visuals()

    def _gig_tapped(self) -> None:
        if self.visuals is not None:
            self.visuals.toggle_gig()
            self._show_visuals()

    def _show_visuals(self) -> None:
        if self.visuals is None:
            return
        look = "Visuals look: " + {"tide": "Tide", "light": "Light"}.get(self.visuals.look, "Characters")
        if self.look_button.text != look:
            self.look_button.text = look
            self.look_button.update()
        for button, text in ((self.busy_button, f"Busy: {self.visuals.busy.capitalize()}"),
                             (self.intensity_button, f"Intensity: {self.visuals.intensity.capitalize()}"),
                             (self.threads_button, f"Squiggles: {self.visuals.threads.capitalize()}"),
                             (self.brightness_button, f"Brightness: {self.visuals.brightness.capitalize()}")):
            if button.text != text:
                button.text = text
                button.update()
        gig = "Gig preset: On (tap to undo)" if self.visuals.gig else "Gig preset"
        if self.gig_button.text != gig:
            self.gig_button.text = gig
            self.gig_button.update()
        text = "Stop visuals" if self.visuals.status() == "on" else "Show visuals"
        if self.visuals_button.text != text:
            self.visuals_button.text = text
            self.visuals_button.update()

    def _restart_app_tapped(self) -> None:
        if self._confirmed("app"):
            self.updater.restart_app()
        self.show_update()

    def _go_back_tapped(self) -> None:
        if self._confirmed("back"):
            self.updater.go_back()
        self.show_update()

    def show_update(self) -> None:
        u = self.updater
        if u is None or not u.available:
            return
        state, problem, latest, ready = u.view()
        asking, at = self._confirm
        if asking and time.monotonic() - at >= self.CONFIRM_S:
            self._confirm, asking = ("", 0.0), ""
        self.restart_app.text = "Tap again to restart BIOME" if asking == "app" else "Restart BIOME"
        self.restart_app.update()
        here = u.running()
        lines = [f"Playing {here['version'] or '?'}"
                 + (f" ({here['commit'][:7]})" if here["commit"] else "") + "."]
        new = latest.get("version", "")
        if not u.has_key:
            text = "Check for update"
            lines.append("Updates need the read-only GitHub key once: "
                         "python -m biome --github-key on the mini.")
        else:
            text = {"idle": "Check for update", "checking": "Checking...",
                    "latest": "Check for update", "problem": "Check again",
                    "available": f"Download {new}", "downloading": "Downloading...",
                    "ready": f"Restart into {new}", "restarting": "Restarting..."}.get(state, "Check for update")
            if state == "ready" and asking == "restart":
                text = "Tap again to restart"
            if state == "latest":
                lines.append("This is the newest build on GitHub.")
            elif state in ("available", "downloading", "ready") and latest:
                lines.append(f"Update available: {new} ({latest['sha'][:7]}), "
                             f"\"{latest['subject']}\".")
            if state == "downloading":
                lines.append("Copying and preparing it; what is playing is not touched.")
            elif state == "ready":
                lines.append("Ready. Restarting fades out first; if the new version does not "
                             "start properly, BIOME goes back to this one by itself.")
            elif state == "problem":
                lines.append(problem + ".")
        failed = u.failed_update()
        if failed and failed != here["name"]:
            lines.append(f"The last update ({failed}) did not start properly, so BIOME "
                         "went back to this version.")
        previous = u.previous()
        self._previous = bool(previous)
        self.go_back.setVisible(bool(previous) and self.advanced.checked)
        self.go_back.text = "Tap again to go back" if asking == "back" else "Go back"
        if previous:
            lines.append(f"Go back: returns to {previous}.")
        self.update.text = self.update.on_text = text
        self.update.setEnabled(state not in ("checking", "downloading", "restarting"))
        self.update.update()
        self.go_back.update()
        joined = "\n".join(lines)
        if self.update_note.text() != joined:
            self.update_note.setText(joined)

    INPUT_MODE_TEXT = ("Line in: inputs 1+2 as stereo", "Line in: input 1 on both sides",
                       "Line in: input 2 on both sides", "Line in: inputs 1+2 mixed",
                       "Line in: automatic (one input plays on both sides)")

    BUFFERS = (256, 512, 1024, 0)               # 0: the card's own buffer (0.10.1a26)

    def _next_buffer(self) -> None:
        now = self._buffer_now if self._buffer_now in self.BUFFERS else 256
        self.control.command("audio_buffer", self.BUFFERS[(self.BUFFERS.index(now) + 1) % len(self.BUFFERS)])

    def _next_input_mode(self) -> None:
        self.control.command("input_mode", (self._input_mode_now + 1) % 5)

    def show_snapshot(self, snap) -> None:
        self._show_web()
        frames = int(getattr(snap, "audio_buffer", 256) or 0)
        if frames != self._buffer_now or not self.buffer.text.endswith(")"):
            self._buffer_now = frames
            hint = "the card's own" if frames == 0 else "least delay" if frames <= 256 else ("steadier" if frames == 512 else "steadiest, most delay")
            self.buffer.text = self.buffer.on_text = (f"Audio buffer: {frames} ({hint})" if frames else
                                                      "Audio buffer: card's own (BIOME sets none)")
            self.buffer.update()
        self.show_update()
        self.connect_note.setText(getattr(snap, "connect_status", ""))
        self.keep_alive.set_checked(bool(getattr(snap, "scene_keep_alive", False)))
        self.record_stems.set_checked(bool(getattr(snap, "record_stems", False)))
        self._input_mode_now = int(getattr(snap, "input_mode", 4))
        text = self.INPUT_MODE_TEXT[self._input_mode_now]
        if self.input_mode.text != text:
            self.input_mode.text = self.input_mode.on_text = text
            self.input_mode.update()
        self._show_visuals()
        self._outputs = tuple(getattr(snap, "outputs", ()))
        if not self._output_timer.isActive():        # not in the middle of choosing
            self._output_pick = getattr(snap, "output_choice", None)
            self._show_output(self._output_pick, getattr(snap, "output_now", ""))
        self._inputs = tuple(getattr(snap, "inputs", ()))
        if not self._input_timer.isActive():
            self._input_pick = getattr(snap, "input_choice", None)
            self._show_input(self._input_pick, getattr(snap, "input_now", ""))
        for view in snap.params:
            if view.id in self.sliders:
                self.sliders[view.id].show_value(view.position, view.text)
        rate = f"{snap.sample_rate / 1000:.1f} kHz" if snap.sample_rate else "no sample rate"
        audio = snap.audio + (f" ({snap.audio_detail})" if snap.audio_detail else "")
        connected = ", ".join(snap.controllers) or "none"
        missing = [n for n in snap.expected if n not in snap.controllers]
        lines = [
            f"BIOME {__version__}. Audio: {audio}, {rate}",
            f"Audio load: {snap.dsp_avg:.1f}% average, {snap.dsp_peak:.1f}% peak; "
            f"late messages: {snap.late_messages}",
            f"Slowest control pass: {snap.loop_ms:.1f} ms; synths running: {snap.synths}",
            f"Memory (peak): {snap.memory_mb:.0f} MB; internal errors: {snap.internal_errors}",
            f"Controllers: {connected}" + (f"; not found: {', '.join(missing)}" if missing else ""),
        ]
        diag = getattr(snap, "diag_lines", ())
        if diag:                                    # 0.10.1a4: what went wrong, grouped (report file below)
            lines.append("Problems seen: " + " | ".join(diag))
            lines.append(f"Full report: {snap.diag_path}" + (f" (could not be written: {snap.diag_problem})"
                                                         if getattr(snap, "diag_problem", "") else
                                                         ". On the iPad page: /diagnostics, or macmini.sh diagnostics"))
        if getattr(snap, "audio_lost", ""):
            lines.insert(1, "WARNING: " + snap.audio_lost + ". Tap Reopen audio when it is back.")
        if getattr(snap, "audio_warning", ""):
            lines.insert(1, "WARNING: " + snap.audio_warning)
        if snap.midi_error:
            lines.append(f"MIDI: {snap.midi_error}")
        self.info.setText("\n".join(lines))
        self.samples.setText(samples_text(snap.samples, snap.audition))
        self.log.setText("Recent:\n" + "\n".join(snap.messages[-4:]) if snap.messages else "")


def _home(path: str) -> str:
    home = str(Path.home())
    return "~" + path[len(home):] if path.startswith(home + "/") else path


def samples_text(v, audition=None) -> str:
    """The sample library in a few lines for the System page (SL-A)."""
    if v is None:
        return ""
    lines = []
    memory = f"sample memory {v.memory_used_mb:.0f} of {v.memory_limit_mb:.0f} MB in use"
    if v.state == "not scanned" or (v.state == "scanning" and not v.count and not v.folders):
        lines.append("Sample library: looking through the folders...")
    else:
        sounds = "sound" if v.count == 1 else "sounds"
        head = f"Sample library: {v.count} {sounds}"
        if v.count:
            head += f", {v.minutes:.0f} min" if v.minutes >= 1 else ", under a minute"
        if v.categories:
            head += " (" + ", ".join(f"{name} {n}" for name, n in v.categories) + ")"
        lines.append(head + (", looking again..." if v.state == "scanning" else ""))
    for f in v.folders:
        if f.kind != "user":
            continue
        if f.found:
            lines.append(f"Folder {_home(f.path)}; {memory}")
        else:
            lines.append(f"Folder {_home(f.path)} not found: create it and put WAV or AIFF "
                         "files in it (subfolders become categories).")
    if v.truncated:
        lines.append("Stopped at the most files BIOME looks through; some are not listed.")
    if v.problems:
        shown = "; ".join(f"{rel} ({why})" for rel, why in v.problems[:2])
        more = f" and {len(v.problems) - 2} more" if len(v.problems) > 2 else ""
        n = len(v.problems)
        lines.append(f"{n} file{'s' if n != 1 else ''} cannot be used: {shown}{more}")
    if audition and audition[0] != "idle":
        state, rel, how = audition
        word = {"loading": "Loading", "playing": "Playing", "stopping": "Stopping"}.get(state, state)
        lines.append(f"{word}: {rel} ({how})")
    return "\n".join(lines)
