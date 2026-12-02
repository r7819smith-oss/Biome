"""BIOME's main window (milestones 0E, 1B): sound controls, live feedback, status, mute,
and the home screen for choosing an instrument.

The window only reads `ControlThread.snapshot()` on a timer and sends requests with
`ControlThread.command()`. It never talks to the audio server or the controllers, so
dragging, resizing or a slow redraw cannot disturb sound (AD-3).
"""

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QKeySequence, QPalette, QShortcut
from PySide6.QtWidgets import (QGridLayout, QHBoxLayout, QLabel, QStackedWidget, QVBoxLayout,
                               QWidget)

from . import theme
from .home import HomePage
from .presets import PresetPage
from .widgets import LevelMeter, ParamSlider, StatusLight, TouchButton, _font

# Test voice order on screen: two columns, sound shaping on the left, envelope and pitch
# on the right. Other instruments fill two columns in their parameter order.
LAYOUT = [
    ("voice.cutoff", 0, 0), ("voice.rq", 1, 0), ("voice.mod_rate", 2, 0),
    ("voice.mod_depth", 3, 0), ("voice.pressure_depth", 4, 0),
    ("voice.level", 0, 1), ("voice.attack", 1, 1), ("voice.release", 2, 1),
    ("voice.transpose", 3, 1), ("master.volume", 4, 1),
]

SHORT_NAMES = {"Launch Control XL 3": "Launch Control", "Launchpad Pro MK3": "Launchpad",
               "Launchpad X": "Launchpad X"}


class MainWindow(QWidget):
    def __init__(self, control, max_fps: int = 30):
        super().__init__()
        self.control = control
        self.scale = 1.0
        self.setWindowTitle("BIOME")
        self.setMinimumSize(int(theme.REFERENCE_SIZE[0] * 0.75), int(theme.REFERENCE_SIZE[1] * 0.75))
        pal = self.palette()
        pal.setColor(QPalette.Window, QColor(theme.BACKGROUND))
        pal.setColor(QPalette.WindowText, QColor(theme.TEXT))
        self.setPalette(pal)
        self.setAutoFillBackground(True)

        # Top bar: name, instrument, status lights, mute.
        self.title = QLabel("BIOME")
        # The current instrument's name; tapping it opens the home screen.
        self.home_button = TouchButton("Instruments", theme.ACCENT)
        self.home_button.clicked.connect(lambda: self.control.command("selector", True))
        self.audio_light = StatusLight("Audio starting")
        self.retry = TouchButton("Retry audio", theme.WARN)
        self.retry.clicked.connect(lambda: self.control.command("restart_audio"))
        self.retry.hide()
        self.load_light = StatusLight("")
        self.midi_lights: dict[str, StatusLight] = {}
        self.midi_box = QHBoxLayout()
        self.mute = TouchButton("MUTE", theme.MUTE, checkable=True, on_text="MUTED")
        self.mute.toggled.connect(lambda on: self.control.command("mute", on))
        top = QHBoxLayout()
        top.addWidget(self.title)
        top.addWidget(self.home_button)
        top.addSpacing(12)
        top.addWidget(self.audio_light)
        top.addWidget(self.retry)
        top.addLayout(self.midi_box)
        top.addWidget(self.load_light)
        top.addStretch(1)
        top.addWidget(self.mute, 0)
        self.top = top

        # Parameters: rebuilt whenever the instrument changes.
        self.sliders: dict[str, ParamSlider] = {}
        self.grid = QGridLayout()
        self.notice = QLabel("")
        self.notice.setWordWrap(True)
        self.notice.hide()
        self._instrument_id = None
        self._param_ids: tuple = ()

        # Right column: meters and play buttons.
        self.meters = [LevelMeter("In L"), LevelMeter("In R"), LevelMeter("Out L"), LevelMeter("Out R")]
        meters = QHBoxLayout()
        for m in self.meters:
            meters.addWidget(m)
        self.note = TouchButton("Hold to play", theme.ACCENT, hold=True, on_text="Playing")
        self.note.toggled.connect(lambda on: self.control.command("screen_note", on))
        self.all_off = TouchButton("All notes off", theme.WARN)
        self.all_off.clicked.connect(lambda: self.control.command("all_off"))
        self.voices = QLabel("")
        self.preset_label = QLabel("")
        self.presets_button = TouchButton("Presets", theme.ACCENT)
        self.presets_button.clicked.connect(lambda: self._show_presets(True))
        side = QVBoxLayout()
        side.addLayout(meters, 1)
        side.addWidget(self.voices)
        side.addWidget(self.preset_label)
        side.addWidget(self.presets_button)
        side.addWidget(self.note)
        side.addWidget(self.all_off)
        self.side = side

        params_box = QVBoxLayout()
        params_box.addWidget(self.notice)
        params_box.addLayout(self.grid)
        params_box.addStretch(1)
        middle = QHBoxLayout()
        middle.addLayout(params_box, 1)
        middle.addLayout(side, 0)
        self.middle = middle
        self.play_page = QWidget()
        self.play_page.setLayout(middle)

        # Home screen (1B): one tile per instrument.
        self.home = HomePage(control.snapshot().instruments or ())
        self.home.chosen.connect(lambda iid: self.control.command("select_instrument", iid))
        self.home.back.connect(lambda: self.control.command("selector", False))
        # Presets page (1C).
        self.presets = PresetPage(control)
        self.presets.back.connect(lambda: self._show_presets(False))
        self._presets_open = False
        self.pages = QStackedWidget()
        self.pages.addWidget(self.play_page)
        self.pages.addWidget(self.home)
        self.pages.addWidget(self.presets)

        self.message = QLabel("")
        self.message.setTextInteractionFlags(Qt.NoTextInteraction)

        outer = QVBoxLayout(self)
        outer.addLayout(top)
        outer.addWidget(self.pages, 1)
        outer.addWidget(self.message)
        self.outer = outer

        # Keyboard: M mute, F fullscreen, Escape leaves fullscreen.
        QShortcut(QKeySequence("M"), self, activated=lambda: self.control.command("toggle_mute"))
        QShortcut(QKeySequence("F"), self, activated=self.toggle_fullscreen)
        QShortcut(QKeySequence("Escape"), self, activated=self._escape)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(int(1000 / max(1, min(60, max_fps))))
        self.apply_scale(1.0)
        self.resize(*theme.REFERENCE_SIZE)
        self.refresh()

    # Layout ------------------------------------------------------------------

    def _show_presets(self, show: bool) -> None:
        self._presets_open = show
        self.refresh()

    def _escape(self) -> None:
        """Esc closes the home screen or presets page, otherwise leaves full screen."""
        if self.pages.currentWidget() is self.home:
            self.control.command("selector", False)
        elif self.pages.currentWidget() is self.presets:
            self._show_presets(False)
        elif self.isFullScreen():
            self.showNormal()

    def _build_sliders(self, snap) -> None:
        """One bar per parameter of the active instrument (and master volume)."""
        for slider in self.sliders.values():
            self.grid.removeWidget(slider)
            slider.hide()
            slider.setParent(None)
        self.sliders = {}
        ids = [v.id for v in snap.params]
        names = {v.id: v.name for v in snap.params}
        placed = [(pid, row, col) for pid, row, col in LAYOUT if pid in names]
        if len(placed) != len(ids):              # not the test voice: two columns in order
            half = (len(ids) + 1) // 2
            placed = [(pid, i % half, i // half) for i, pid in enumerate(ids)]
        for pid, row, col in placed:
            slider = ParamSlider(pid, names[pid])
            slider.moved.connect(lambda p, pos: self.control.command("set_position", p, pos))
            slider.set_scale(self.scale)
            self.sliders[pid] = slider
            self.grid.addWidget(slider, row, col)
        self._param_ids = tuple(ids)

    def toggle_fullscreen(self) -> None:
        self.showNormal() if self.isFullScreen() else self.showFullScreen()

    def resizeEvent(self, e):
        new = theme.scale_for(self.width(), self.height())
        if abs(new - self.scale) > 0.02:
            self.apply_scale(new)
        super().resizeEvent(e)

    def apply_scale(self, scale: float) -> None:
        self.scale = scale
        gap = int(8 * scale)
        for layout in (self.outer, self.top, self.middle, self.side, self.grid, self.midi_box):
            layout.setSpacing(gap)
        self.outer.setContentsMargins(gap * 2, gap * 2, gap * 2, gap)
        self.title.setFont(_font(theme.BASE_FONT * 1.6 * scale, bold=True))
        self.title.setStyleSheet(f"color: {theme.ACCENT}; letter-spacing: {int(3 * scale)}px;")
        self.home_button.set_scale(scale, 0.8)
        self.home_button.setFixedWidth(int(130 * scale))
        self.notice.setFont(_font(theme.BASE_FONT * 1.1 * scale))
        self.notice.setStyleSheet(f"color: {theme.TEXT_DIM};")
        self.home.set_scale(scale)
        for label in (self.voices, self.message, self.preset_label):
            label.setFont(_font(theme.BASE_FONT * 0.95 * scale))
            label.setStyleSheet(f"color: {theme.TEXT_DIM};")
        self.mute.set_scale(scale, 1.1)
        self.mute.setFixedWidth(int(150 * scale))
        for w in list(self.sliders.values()) + self.meters + [self.audio_light, self.load_light,
                                                              *self.midi_lights.values()]:
            w.set_scale(scale)
        self.retry.set_scale(scale, 0.8)
        self.retry.setFixedWidth(int(110 * scale))
        self.note.set_scale(scale, 1.4)
        self.all_off.set_scale(scale)
        self.presets_button.set_scale(scale)
        self.presets_button.setFixedWidth(int(170 * scale))
        self.presets.set_scale(scale)
        side_width = int(170 * scale)
        self.note.setFixedWidth(side_width)
        self.all_off.setFixedWidth(side_width)

    # Feedback ------------------------------------------------------------------

    def refresh(self) -> None:
        snap = self.control.snapshot()
        if snap.instrument_id != self._instrument_id or \
                tuple(v.id for v in snap.params) != self._param_ids:
            self._instrument_id = snap.instrument_id
            self._build_sliders(snap)
            self.home_button.text = self.home_button.on_text = snap.instrument or "Instruments"
            self.home_button.update()
            self.home.set_current(snap.instrument_id)
            placeholder = bool(snap.visual.get("placeholder"))
            self.notice.setText(f"{snap.instrument} is not built yet, so it makes no sound. "
                                "Tap its name at the top to choose another." if placeholder else "")
            self.notice.setVisible(placeholder)
        self.note.setVisible("screen_note" in snap.visual)
        page = self.home if snap.selector_open else \
            self.presets if self._presets_open else self.play_page
        if self.pages.currentWidget() is not page:
            self.pages.setCurrentWidget(page)
        if page is self.presets:
            self.presets.show_snapshot(snap)
        placeholder_now = bool(snap.visual.get("placeholder"))
        self.presets_button.setVisible(not placeholder_now)
        self.preset_label.setText((snap.preset + (" (changed)" if snap.preset_modified else ""))
                                  if snap.preset else "No preset")
        for view in snap.params:
            slider = self.sliders.get(view.id)
            if slider:
                slider.show_value(view.position, view.text)
        self.mute.set_checked(snap.muted)
        if not self.note.pressed:
            self.note.set_checked(snap.screen_note)
        levels = list(snap.input_levels) + list(snap.output_levels)
        for meter, level in zip(self.meters, levels):
            meter.set_level(level)

        if snap.audio == "running":
            rate = f" {snap.sample_rate / 1000:.0f} kHz" if snap.sample_rate else ""
            self.audio_light.set_state(f"Audio{rate}", theme.OK)
        elif snap.audio in ("starting", "restarting"):
            self.audio_light.set_state(f"Audio {snap.audio}", theme.WARN)
        else:
            self.audio_light.set_state(f"Audio off: {snap.audio_detail}" if snap.audio_detail
                                       else "Audio off", theme.BAD)
        self.retry.setVisible(snap.audio == "failed")
        self._update_load(snap)
        self._update_midi(snap)
        self.voices.setText(f"{snap.voices} voice{'s' if snap.voices != 1 else ''} sounding")
        self.message.setText("Switching instrument..." if snap.switching else
                             snap.messages[-1] if snap.messages else
                             snap.midi_error if snap.midi_error else
                             "Drag a bar to change it. Hold the play button, or play the Launchpad.")

    def _update_load(self, snap) -> None:
        """Audio server load (CPU %), late messages and control-loop delay (0F)."""
        if snap.audio != "running":
            self.load_light.set_state("", theme.TEXT_DIM)
            return
        text = f"DSP {snap.dsp_avg:.0f}%"
        colour = theme.TEXT_DIM
        if snap.dsp_peak >= 90 or snap.loop_ms >= 50:
            colour = theme.BAD
        elif snap.dsp_peak >= 70 or snap.loop_ms >= 20 or snap.late_messages:
            colour = theme.WARN
        if snap.late_messages:
            text += f", {snap.late_messages} late"
        self.load_light.set_state(text, colour)

    def _update_midi(self, snap) -> None:
        names = list(dict.fromkeys(list(snap.expected) + list(snap.controllers)))
        for name in names:
            if name not in self.midi_lights:
                light = StatusLight(name)
                light.set_scale(self.scale)
                self.midi_lights[name] = light
                self.midi_box.addWidget(light)
            connected = name in snap.controllers
            short = SHORT_NAMES.get(name, name)
            if snap.midi_error and not connected:
                colour = theme.BAD          # MIDI itself is unavailable
            else:
                colour = theme.OK if connected else theme.TEXT_DIM
            self.midi_lights[name].set_state(short, colour)
