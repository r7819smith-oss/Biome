"""BIOME's main window (milestones 0E, 1B): sound controls, live feedback, status, mute,
and the home screen for choosing an instrument.

The window only reads `ControlThread.snapshot()` on a timer and sends requests with
`ControlThread.command()`. It never talks to the audio server or the controllers, so
dragging, resizing or a slow redraw cannot disturb sound (AD-3).
"""

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QKeySequence, QPalette, QShortcut
from PySide6.QtWidgets import (QGridLayout, QHBoxLayout, QLabel, QScrollArea, QStackedWidget,
                               QVBoxLayout, QWidget)

from . import theme
from .home import HomePage
from .picture import InstrumentPicture
from .presets import PresetPage
from .samples import SamplesPage
from .scenes import ScenesPage
from .system import INPUT_IDS, SystemPage
from .widgets import LevelMeter, ParamSlider, StatusLight, TouchButton, _font

# Test voice order on screen: two columns, sound shaping on the left, envelope and pitch
# on the right. Other instruments fill two columns in their parameter order.
LAYOUT = [
    ("voice.cutoff", 0, 0), ("voice.rq", 1, 0), ("voice.mod_rate", 2, 0),
    ("voice.mod_depth", 3, 0), ("voice.pressure_depth", 4, 0),
    ("voice.level", 0, 1), ("voice.attack", 1, 1), ("voice.release", 2, 1),
    ("voice.transpose", 3, 1), ("master.volume", 4, 1),
]

SHORT_NAMES = {"Launch Control XL 3": "Control", "Launchpad Pro MK3": "Launchpad",
               "Launchpad X": "Launchpad X"}
# 0.10.1: on a small screen (800x480) the bar is full with a background instrument, so the
# controller lights wear two-letter names there; the colour still says connected or not.
TINY_NAMES = {"Launch Control XL 3": "LC", "Launchpad Pro MK3": "LP", "Launchpad X": "LPX"}
NARROW_WINDOW = 1000


class MainWindow(QWidget):
    def __init__(self, control, max_fps: int = 30, show_picture: bool = True,
                 remember: bool = False, remote=None, updater=None, visuals=None):
        """`remember`: save picture and screen-update choices in the user settings (the
        real window does; tests do not). `remote`: the phone and iPad page's server
        (WEB-A), switched on and off on the System page."""
        super().__init__()
        self.control = control
        self.remember = remember
        self.scale = 1.0
        self._bed = ""                  # BG-A: the instrument in the background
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
        self.home_button.clicked.connect(lambda: self._show_page("instruments"))
        self.audio_light = StatusLight("Audio starting")
        self.retry = TouchButton("Retry audio", theme.WARN)
        self.retry.clicked.connect(lambda: self.control.command("restart_audio"))
        self.retry.hide()
        self.load_light = StatusLight("")
        self.midi_lights: dict[str, StatusLight] = {}
        self.midi_box = QHBoxLayout()
        self.mute = TouchButton("MUTE", theme.MUTE, checkable=True, on_text="MUTED")
        self.mute.toggled.connect(lambda on: self.control.command("mute", on))
        # GIG-A: records what BIOME sends to the speakers; shows the time while it runs.
        self.rec = TouchButton("REC", theme.MUTE, checkable=True, on_text="REC")
        self.rec.toggled.connect(lambda on: self.control.command("master_record"))
        top = QHBoxLayout()
        top.addWidget(self.title)
        top.addWidget(self.home_button)
        top.addSpacing(12)
        top.addWidget(self.audio_light)
        top.addWidget(self.retry)
        top.addLayout(self.midi_box)
        top.addWidget(self.load_light)
        top.addStretch(1)
        top.addWidget(self.rec, 0)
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
        # Tabs (Roy, 2026-12-04): an instrument that groups its controls shows one
        # group at a time, chosen by a row of buttons above the bars.
        self.tab_row = QVBoxLayout()             # general tabs, then species tabs below
        self.tab_rows = (QHBoxLayout(), QHBoxLayout())
        for row in self.tab_rows:
            self.tab_row.addLayout(row)
        self.tab_buttons: dict[str, TouchButton] = {}
        self._groups: tuple = ()
        self._tab: dict[str, str] = {}           # instrument id -> tab shown last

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
        self.presets_button.clicked.connect(lambda: self._show_page("presets"))
        side = QVBoxLayout()
        side.addLayout(meters, 1)
        side.addWidget(self.voices)
        side.addWidget(self.preset_label)
        side.addWidget(self.presets_button)
        self.scenes_button = TouchButton("Scenes", theme.ACCENT)
        self.scenes_button.clicked.connect(lambda: self._show_page("scenes"))
        side.addWidget(self.scenes_button)
        side.addWidget(self.note)
        side.addWidget(self.all_off)
        self.side = side

        params_box = QVBoxLayout()
        params_box.addWidget(self.notice)
        params_box.addLayout(self.tab_row)
        params_box.addLayout(self.grid)
        params_box.addStretch(1)
        inner = QWidget()
        inner.setLayout(params_box)
        # Scrolls when an instrument has more controls than fit (MYCELIUM from 2G); a
        # visible bar, so dragging a control never scrolls the page by mistake.
        self.controls_page = QScrollArea()
        self.controls_page.setWidget(inner)
        self.controls_page.setWidgetResizable(True)
        self.controls_page.setFrameShape(QScrollArea.NoFrame)
        self.controls_page.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        # Performance screen (1D): the instrument's picture takes most of the screen; the
        # bars are one tap away ("Controls"), or always shown with the picture off.
        self.picture = InstrumentPicture()
        self.picture.touched.connect(self._picture_touched)
        self.view = QStackedWidget()
        self.view.addWidget(self.picture)
        self.view.addWidget(self.controls_page)
        self.picture_enabled = bool(show_picture)
        self.show_controls = False
        middle = QHBoxLayout()
        middle.addWidget(self.view, 1)
        middle.addLayout(side, 0)
        self.middle = middle
        self.play_page = QWidget()
        self.play_page.setLayout(middle)

        # Home screen (1B): one tile per instrument.
        self.home = HomePage(control.snapshot().instruments or ())
        self.home.chosen.connect(self._choose_instrument)
        self.home.stop_background.connect(lambda: self.control.command("stop_bed"))
        self.home.mixer.connect(lambda iid, what, value: self.control.command("mix", iid, what, value))
        self.home.back.connect(lambda: self._show_page(None))
        # Presets page (1C) and System page (1D).
        self.presets = PresetPage(control)
        self.presets.back.connect(lambda: self._show_page(None))
        self.updater = updater                   # UPD-A: updates from GitHub (Mac mini)
        self.system = SystemPage(control, remote, updater=updater, visuals=visuals)
        self.system.back.connect(lambda: self._show_page(None))
        self.system.picture_changed.connect(self._picture_chosen)
        self.system.rate_changed.connect(self._rate_chosen)
        self.scenes = ScenesPage(control)        # GIG-B
        self.scenes.back.connect(lambda: self._show_page(None))
        self.samples = SamplesPage(control)      # SL-C
        self.samples.back.connect(lambda: self._show_page(None))
        self.setAcceptDrops(True)                # drop sound files on the window (SL-D)
        # The open page lives in the control thread (NAV-A), so the Launchpad and the
        # screen agree: None (performance), "instruments", "presets", "samples" or
        # "system". A tap here shows the page at once and tells the control thread;
        # a change from a controller arrives in the snapshot.
        self._page = None
        self._page_serial = 0
        self.pages = QStackedWidget()
        self.pages.addWidget(self.play_page)
        self.pages.addWidget(self.home)
        self.pages.addWidget(self.presets)
        self.pages.addWidget(self.system)
        self.pages.addWidget(self.samples)
        self.pages.addWidget(self.scenes)

        self.message = QLabel("")
        self.message.setTextInteractionFlags(Qt.NoTextInteraction)
        self.controls_button = TouchButton("Controls", theme.ACCENT)
        self.controls_button.clicked.connect(self.toggle_controls)
        self.system_button = TouchButton("System", theme.ACCENT)
        self.system_button.clicked.connect(lambda: self._show_page("system"))
        bottom = QHBoxLayout()
        bottom.addWidget(self.message, 1)
        self.samples_button = TouchButton("Samples", theme.ACCENT)
        self.samples_button.clicked.connect(lambda: self._show_page("samples"))
        bottom.addWidget(self.controls_button, 0)
        bottom.addWidget(self.samples_button, 0)
        bottom.addWidget(self.system_button, 0)
        self.bottom = bottom

        outer = QVBoxLayout(self)
        outer.addLayout(top)
        outer.addWidget(self.pages, 1)
        outer.addLayout(bottom)
        self.outer = outer

        # Keyboard: M mute, F fullscreen, Escape leaves fullscreen.
        QShortcut(QKeySequence("M"), self, activated=lambda: self.control.command("toggle_mute"))
        QShortcut(QKeySequence("F"), self, activated=self.toggle_fullscreen)
        QShortcut(QKeySequence("Escape"), self, activated=self._escape)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        fps = max(1, min(60, max_fps))
        self.timer.start(int(1000 / fps))
        self.system.show_settings(self.picture_enabled, fps)
        self._update_view()
        self.apply_scale(1.0)
        self.resize(*theme.REFERENCE_SIZE)
        self.refresh()

    # Layout ------------------------------------------------------------------

    def _show_page(self, page) -> None:
        self._page = page
        self.control.command("page", page)
        self.refresh()

    def _show_presets(self, show: bool) -> None:
        self._show_page("presets" if show else None)

    def toggle_controls(self) -> None:
        """Swap the picture and the bars (only while the picture is on)."""
        self.show_controls = not self.show_controls
        self._update_view()

    def _picture_touched(self, name: str, value) -> None:
        if name == "species":           # the species to plant is a parameter
            self.control.command("set", "mycelium.species", value)
        else:
            self.control.command("touch", name, value)

    def _picture_chosen(self, enabled: bool) -> None:
        self.set_picture_enabled(enabled)
        if self.remember:
            self.control.command("save_settings", {"ui": {"show_picture": bool(enabled)}})

    def _rate_chosen(self, fps: int) -> None:
        self.timer.setInterval(int(1000 / fps))
        if self.remember:
            self.control.command("save_settings", {"ui": {"max_fps": int(fps)}})

    def set_picture_enabled(self, enabled: bool) -> None:
        """Picture off: the bars are always shown and the picture is never drawn."""
        self.picture_enabled = bool(enabled)
        self._update_view()

    def _update_view(self) -> None:
        bars = self.show_controls or not self.picture_enabled
        self.view.setCurrentWidget(self.controls_page if bars else self.picture)
        self.control.command("nav_view", "controls" if bars else "picture")   # NAV-B
        self.controls_button.setVisible(self.picture_enabled)
        self.controls_button.text = self.controls_button.on_text = "Picture" if bars else "Controls"
        self.controls_button.update()

    def _choose_instrument(self, iid: str) -> None:
        self.control.command("toggle_player", iid)      # 0.10.0: a tap starts or stops it
        self.home.chose()

    def _escape(self) -> None:
        """Esc closes the home screen or presets page, otherwise leaves full screen."""
        if self.pages.currentWidget() is self.home:
            self._show_page(None)
        elif self.pages.currentWidget() is self.samples and self.samples.editing:
            self.samples.close_edit()                 # Esc cancels renaming first
        elif self.pages.currentWidget() in (self.presets, self.system, self.samples, self.scenes):
            self._show_page(None)
        elif self.isFullScreen():
            self.showNormal()

    def _build_sliders(self, snap) -> None:
        """One bar per parameter of the active instrument (and master volume)."""
        for slider in self.sliders.values():
            self.grid.removeWidget(slider)
            slider.hide()
            slider.setParent(None)
        self.sliders = {}
        ids = [v.id for v in snap.params if v.id not in INPUT_IDS]   # input: System page
        names = {v.id: v.name for v in snap.params}
        switches = {v.id for v in snap.params if len(getattr(v, "labels", ())) == 2}
        placed = [(pid, row, col) for pid, row, col in LAYOUT if pid in names]
        if len(placed) != len(ids):              # not the test voice: two columns in order
            half = (len(ids) + 1) // 2
            placed = [(pid, i % half, i // half) for i, pid in enumerate(ids)]
        self._placed = placed
        for pid, row, col in placed:
            slider = ParamSlider(pid, names[pid])
            slider.moved.connect(lambda p, pos: self.control.command("set_position", p, pos))
            slider.switch = pid in switches
            slider.set_scale(self.scale)
            self.sliders[pid] = slider
        self._param_ids = tuple(v.id for v in snap.params)
        self._groups = None                      # tabs and placement follow

    def _build_tabs(self, snap) -> None:
        for b in self.tab_buttons.values():
            for row in self.tab_rows:
                row.removeWidget(b)
            b.hide()
            b.setParent(None)
        self.tab_buttons = {}
        self._groups = snap.control_groups
        for label, rgb, _ in self._groups:
            colour = "#%02x%02x%02x" % tuple(rgb) if rgb else theme.ACCENT
            b = TouchButton(label, colour)
            b.font_factor = 0.9
            b.set_scale(self.scale, self.TAB_HEIGHT)
            b.clicked.connect(lambda label=label: self.show_tab(label))
            self.tab_buttons[label] = b
            # many tabs (MYCELIUM, SG-E): coloured ones (species) on a second row
            two_rows = len(self._groups) > 8
            self.tab_rows[1 if two_rows and rgb else 0].addWidget(b)
        self._place_sliders()

    TAB_HEIGHT = 0.68           # tab buttons, as a share of a full touch height

    def show_tab(self, label: str) -> None:
        if label in self.tab_buttons:
            self._tab[self._instrument_id] = label
            self._place_sliders()
            self.control.command("nav_tab", label)     # NAV-B: the arrows start here

    @property
    def current_tab(self) -> str:
        labels = [g[0] for g in self._groups or ()]
        tab = self._tab.get(self._instrument_id)
        return tab if tab in labels else (labels[0] if labels else "")

    def _place_sliders(self) -> None:
        """Only the current tab's bars, in two columns (top to bottom, then right)."""
        for slider in self.sliders.values():
            self.grid.removeWidget(slider)
            slider.hide()
        if not self._groups:
            placed = self._placed
        else:
            tab = self.current_tab
            pids = next(g[2] for g in self._groups if g[0] == tab)
            pids = [pid for pid in pids if pid in self.sliders]
            half = max(1, (len(pids) + 1) // 2)
            placed = [(pid, i % half, i // half) for i, pid in enumerate(pids)]
            for label, b in self.tab_buttons.items():
                b.set_checked(label == tab)
        for pid, row, col in placed:
            self.grid.addWidget(self.sliders[pid], row, col)
            self.sliders[pid].show()

    # Drag and drop (SL-D): sound files or folders dropped anywhere on the window are
    # copied into the library's Imported folder; the Samples page opens to show them.

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls() and any(u.isLocalFile() for u in e.mimeData().urls()):
            e.acceptProposedAction()
        else:
            e.ignore()

    def dropEvent(self, e):
        paths = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if paths:
            e.acceptProposedAction()
            self.control.command("samples_import", paths)
            self._show_page("samples")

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
        self.home_button.setFixedWidth(int((200 if self._bed else 130) * scale))
        self.notice.setFont(_font(theme.BASE_FONT * 1.1 * scale))
        self.notice.setStyleSheet(f"color: {theme.TEXT_DIM};")
        self.home.set_scale(scale)
        self.bottom.setSpacing(gap)
        for b in (self.controls_button, self.samples_button, self.system_button):
            b.set_scale(scale, 0.8)
            b.setFixedWidth(int(110 * scale))
        self.picture.set_scale(scale)
        self.system.set_scale(scale)
        self.samples.set_scale(scale)
        self.scenes.set_scale(scale)
        for label in (self.voices, self.message, self.preset_label):
            label.setFont(_font(theme.BASE_FONT * 0.95 * scale))
            label.setStyleSheet(f"color: {theme.TEXT_DIM};")
        self.mute.set_scale(scale, 1.1)
        self.mute.setFixedWidth(int(100 * scale))
        self.rec.set_scale(scale, 1.1)
        self.rec.font_factor = 0.95
        self.rec.setFixedWidth(int(76 * scale))
        for b in self.tab_buttons.values():
            b.set_scale(scale, self.TAB_HEIGHT)
        self.tab_row.setSpacing(int(4 * scale))
        for row in self.tab_rows:
            row.setSpacing(int(4 * scale))
        for w in list(self.sliders.values()) + self.meters + [self.audio_light, self.load_light,
                                                              *self.midi_lights.values()]:
            w.set_scale(scale)
        self.retry.set_scale(scale, 0.8)
        self.retry.setFixedWidth(int(110 * scale))
        self.note.set_scale(scale, 1.4)
        self.all_off.set_scale(scale)
        self.presets_button.set_scale(scale)
        self.presets_button.setFixedWidth(int(170 * scale))
        self.scenes_button.set_scale(scale)
        self.scenes_button.setFixedWidth(int(170 * scale))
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
        if snap.bed_id != self._bed or snap.instrument_id != getattr(self, "_bed_front", ""):
            self._bed, self._bed_front = snap.bed_id, snap.instrument_id   # BG-A
            self.home.set_background(snap.bed_id)
            name = snap.instrument or "Instruments"
            self.home_button.text = self.home_button.on_text = \
                f"{name} + {snap.bed}" if snap.bed else name
            self.home_button.setFixedWidth(int((200 if snap.bed_id else 130) * self.scale))
            self.home_button.update()
        if snap.control_groups != self._groups:     # an instrument or Sound switch changed
            self._build_tabs(snap)
        self.note.setVisible("screen_note" in snap.visual)
        if snap.page_serial != self._page_serial:   # changed by a controller (or our echo)
            self._page_serial, self._page = snap.page_serial, snap.page
            self._follow_nav(snap)
        self.home.set_cursor(snap.nav_cursor)
        self.home.set_mix(getattr(snap, "mix", ()))
        self.home.set_load(snap.dsp_avg, getattr(snap, "dsp_limit", 60.0), len(getattr(snap, "mix", ())))
        page = {"instruments": self.home, "presets": self.presets, "system": self.system,
                "samples": self.samples, "scenes": self.scenes,
                "climate": self.system}.get(self._page, self.play_page)
        if self.pages.currentWidget() is not page:
            self.pages.setCurrentWidget(page)
        if page is self.presets:
            self.presets.show_snapshot(snap)
        elif page is self.system:
            self.system.show_snapshot(snap)
        elif page is self.samples:
            self.samples.show_snapshot(snap)
        elif page is self.scenes:
            self.scenes.show_snapshot(snap)
        elif self.view.currentWidget() is self.picture:
            colour = next((v.colour for v in snap.instruments if v.id == snap.instrument_id),
                          (120, 120, 120))
            self.picture.show_state(snap.instrument, colour, snap.visual, snap.adjusting)
        placeholder_now = bool(snap.visual.get("placeholder"))
        self.presets_button.setVisible(not placeholder_now)
        self.preset_label.setText((snap.preset + (" (changed)" if snap.preset_modified else ""))
                                  if snap.preset else "No preset")
        for view in snap.params:
            slider = self.sliders.get(view.id)
            if slider:
                slider.show_value(view.position, view.text)
                slider.set_focus("" if view.id != snap.nav_control else
                                 "grabbed" if snap.nav_grab else "selected")
        self.mute.set_checked(snap.muted)
        on, seconds, _name = snap.master_rec
        if on:
            m, sec = divmod(int(seconds), 60)
            text = f"REC {m}:{sec:02d}"
            if self.rec.on_text != text:
                self.rec.on_text = text
                self.rec.update()
        elif self.rec.on_text != "REC":
            self.rec.on_text = "REC"
        self.rec.set_checked(on)
        if not self.note.pressed:
            self.note.set_checked(snap.screen_note)
        levels = list(snap.input_levels) + list(snap.output_levels)
        for meter, level in zip(self.meters, levels):
            meter.set_level(level)

        if snap.audio == "running":
            rate = f" {snap.sample_rate / 1000:.0f} kHz" if snap.sample_rate else ""
            self.audio_light.set_state(f"Audio{rate}", theme.OK)
        elif snap.audio in ("starting", "restarting"):
            self.audio_light.set_state(f"Audio {snap.audio}: {snap.audio_detail}" if snap.audio_detail
                                       else f"Audio {snap.audio}", theme.WARN)
        else:
            self.audio_light.set_state(f"Audio off: {snap.audio_detail}" if snap.audio_detail
                                       else "Audio off", theme.BAD)
        lost = bool(getattr(snap, "audio_lost", "")) and snap.audio == "running"
        if lost:                                    # 0.10.1a2: a device went away; one tap reopens
            self.audio_light.set_state("Audio: device missing", theme.WARN)
        retry_text = "Reopen audio" if lost else "Retry audio"
        if self.retry.text != retry_text:
            self.retry.text = self.retry.on_text = retry_text
            self.retry.update()
        self.retry.setVisible(snap.audio == "failed" or lost)
        self._update_load(snap)
        self._update_midi(snap)
        self._show_update_flag()
        word = snap.voices_word
        alive = "alive" if word == "organism" else "sounding"
        self.voices.setText(f"{snap.voices} {word}{'s' if snap.voices != 1 else ''} {alive}")
        self.message.setText("Switching instrument..." if snap.switching else
                             snap.messages[-1] if snap.messages else
                             snap.midi_error if snap.midi_error else
                             "Drag a bar to change it. Hold the play button, or play the Launchpad.")

    def _follow_nav(self, snap) -> None:
        """NAV-B: the Launchpad's Chord button swaps picture and controls, its arrows
        change the Controls tab; the screen follows (its own changes come back the same)."""
        if self.picture_enabled and (snap.nav_view == "controls") != self.show_controls:
            self.show_controls = snap.nav_view == "controls"
            self._update_view()
        if snap.nav_tab and snap.nav_tab != self.current_tab and snap.nav_tab in self.tab_buttons:
            self.show_tab(snap.nav_tab)

    def _show_update_flag(self) -> None:
        """UPD-A: the System button says when a newer build is waiting on GitHub."""
        u = self.updater
        state = u.view()[0] if u is not None and u.available else ""
        text = "Update" if state in ("available", "ready") else "System"
        if self.system_button.text != text:
            self.system_button.text = self.system_button.on_text = text
            self.system_button.update()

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
            short = (TINY_NAMES if self.width() < NARROW_WINDOW else SHORT_NAMES).get(name, name)
            if snap.midi_error and not connected:
                colour = theme.BAD          # MIDI itself is unavailable
            else:
                colour = theme.OK if connected else theme.TEXT_DIM
            self.midi_lights[name].set_state(short, colour)
        self.top.invalidate()              # lights changed width: lay the top bar out again
        self.midi_box.invalidate()
