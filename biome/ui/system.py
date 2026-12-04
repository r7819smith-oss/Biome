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
- The sample library (SL-A): how many sounds were found, in which categories, which
  files cannot be used. Opening the page looks through the folders again, so new
  sounds appear without restarting BIOME.
"""

from pathlib import Path

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from .. import __version__
from . import theme
from .widgets import ParamSlider, TouchButton, _font

INPUT_IDS = ("input.gain", "input.dry")


class SystemPage(QWidget):
    back = Signal()
    picture_changed = Signal(bool)
    rate_changed = Signal(int)

    def __init__(self, control, remote=None, parent=None):
        super().__init__(parent)
        self.control = control
        self.remote = remote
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
        self.input_note = QLabel("Dry monitoring sends the inputs straight to the outputs. "
                                 "With speakers this can feed back: use headphones.")
        self.input_note.setWordWrap(True)

        self.picture = TouchButton("Picture: on", theme.ACCENT, checkable=True, on_text="Picture: on")
        self.picture.text = "Picture: off"
        self.picture.set_checked(True)
        self.picture.toggled.connect(self.picture_changed.emit)
        self.picture_note = QLabel("The picture is the large instrument display on the play "
                                   "screen. Off shows the bars instead and saves processing.")
        self.rate = TouchButton("Screen updates: 30 a second", theme.ACCENT)
        self._rate = 30
        self.rate.clicked.connect(self._toggle_rate)
        self.rate_note = QLabel("How often the screen redraws. 15 a second uses less "
                                "processing; the sound is not affected either way.")
        for note in (self.picture_note, self.rate_note):
            note.setWordWrap(True)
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

        left = QVBoxLayout()
        left.addWidget(self.output)
        for slider in self.sliders.values():
            left.addWidget(slider)
        left.addWidget(self.input_note)
        left.addWidget(self.picture)
        left.addWidget(self.picture_note)
        left.addWidget(self.rate)
        left.addWidget(self.rate_note)
        # The phone and iPad page (WEB-A, AD-42).
        self.web = TouchButton("Phone and iPad page: off", theme.ACCENT, checkable=True,
                               on_text="Phone and iPad page: on")
        self.web.toggled.connect(self._web_switched)
        self.web_code = TouchButton("New access code", theme.ACCENT)
        self.web_code.clicked.connect(self._web_new_code)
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
        left.addStretch(1)

        self.info = QLabel("")
        self.info.setWordWrap(True)
        self.log = QLabel("")
        self.log.setWordWrap(True)
        right = QVBoxLayout()
        right.addWidget(self.info)
        right.addLayout(self.web_row)
        right.addWidget(self.web_note)
        right.addWidget(self.samples)
        right.addWidget(self.log)
        right.addStretch(1)

        body = QGridLayout()
        body.addLayout(left, 0, 0)
        body.addLayout(right, 0, 1)
        body.setColumnStretch(0, 1)
        body.setColumnStretch(1, 1)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addLayout(head)
        outer.addLayout(body, 1)
        self.head, self.left, self.right, self.body, self.outer = head, left, right, body, outer

    def _web_switched(self, on: bool) -> None:
        self.web.set_checked(self.remote.switch(on))
        self._show_web()

    def _web_new_code(self) -> None:
        self.remote.new_code()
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

    def show_settings(self, picture: bool, fps: int) -> None:
        """Show the settings the window started with (without emitting changes)."""
        self.picture.set_checked(bool(picture))
        self._rate = 15 if fps <= 15 else 30
        self.rate.text = self.rate.on_text = f"Screen updates: {self._rate} a second"
        self.rate.update()

    def _toggle_rate(self) -> None:
        self._rate = 15 if self._rate == 30 else 30
        self.rate.text = self.rate.on_text = f"Screen updates: {self._rate} a second"
        self.rate.update()
        self.rate_changed.emit(self._rate)

    def set_scale(self, scale: float) -> None:
        gap = int(8 * scale)
        for layout in (self.head, self.left, self.right, self.body, self.outer):
            layout.setSpacing(gap)
        self.heading.setFont(_font(theme.BASE_FONT * 1.2 * scale))
        self.heading.setStyleSheet(f"color: {theme.TEXT_DIM};")
        self.web_row.setSpacing(gap)
        for label in (self.input_note, self.picture_note, self.rate_note, self.info, self.log,
                      self.samples, self.web_note):
            label.setFont(_font(theme.BASE_FONT * 0.95 * scale))
            label.setStyleSheet(f"color: {theme.TEXT_DIM};")
        self.info.setStyleSheet(f"color: {theme.TEXT};")
        self.back_button.set_scale(scale)
        self.back_button.setFixedWidth(int(120 * scale))
        for w in (*self.sliders.values(),):
            w.set_scale(scale)
        self.picture.set_scale(scale)
        self.rate.set_scale(scale)
        self.output.set_scale(scale)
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

    def _show_output(self, pick, now: str) -> None:
        if pick is None:
            self.output.text = "Sound out: the Mac's setting" + (f" ({now})" if now else "")
        else:
            self.output.text = f"Sound out: {pick.strip()}"
        self.output.update()

    def show_snapshot(self, snap) -> None:
        self._show_web()
        self._outputs = tuple(getattr(snap, "outputs", ()))
        if not self._output_timer.isActive():        # not in the middle of choosing
            self._output_pick = getattr(snap, "output_choice", None)
            self._show_output(self._output_pick, getattr(snap, "output_now", ""))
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
