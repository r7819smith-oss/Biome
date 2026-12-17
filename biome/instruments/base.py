"""The instrument contract (Stage 1, milestone 1A; DESIGN_SPEC.md §4 "Instrument module
contract"; ARCHITECTURE.md AD-21).

Every BIOME instrument is a subclass of `Instrument`. The shared framework (the play
session in biome/core/session.py, run by the control thread) owns everything that works
the same in every instrument:

- the audio engine, MIDI ports and LED sending,
- encoders and faders (relative steps, soft takeover), mapped to parameters by the
  instrument's mapping file plus config/controllers/mappings/global.json,
- emergency mute, all notes off and master volume,
- controller connection and disconnection, and audio server restarts.

The instrument only decides what its pads, pressure, parameters and touches *do*, and
what its pads and screen should *show*. It never opens ports, never starts the audio
server and never runs on the GUI thread: every method below is called on the control
thread (AD-3), so an instrument needs no locks.

Methods with a default here are optional; the rest must be provided.
"""

from __future__ import annotations

from ..hal.events import ControlEvent


class Instrument:
    #: Short identifier, also the name of the instrument's mapping file
    #: (config/controllers/mappings/<id>.json).
    id: str = ""
    #: Name shown to the player.
    name: str = ""
    #: One line on what the instrument is (DESIGN_SPEC.md §1), shown on the home screen.
    concept: str = ""
    #: Colours for this instrument's screens and selector pad (DESIGN_SPEC.md §8), as RGB
    #: 0-255; the first is its main colour.
    palette: tuple = ((120, 120, 120),)
    #: False for instruments not built yet: they can be chosen but make no sound.
    available: bool = True
    #: What `sounding` counts, for the screen ("3 voices sounding").
    sounding_word: str = "voice"
    #: Shared reverb and delay (2E): None = not used (sends stay at zero); otherwise the
    #: default values of the effect parameters, e.g. {"fx.reverb": 0.3}.
    effects: dict | None = None

    def __init__(self, host):
        """`host` is the play session. Use `self.engine`, `self.params`, `self.mapping`,
        `self.clock()` and `self.log()`; do not keep your own copy of the engine, because
        the framework replaces it when the audio server restarts."""
        self.host = host

    # Shared services, provided by the host ------------------------------------

    @property
    def engine(self):
        return self.host.engine

    @property
    def params(self):
        return self.host.params

    @property
    def mapping(self) -> dict:
        return self.host.mapping

    def clock(self) -> float:
        return self.host.clock()

    def log(self, text: str) -> None:
        self.host.log(text)

    # Description ----------------------------------------------------------------

    @classmethod
    def parameters(cls) -> list:
        """This instrument's parameters (biome.core.parameters.Parameter), fresh objects
        at their default values. Master volume is shared and must not be included."""
        raise NotImplementedError

    @classmethod
    def describe_controls(cls, mapping: dict) -> str:
        """One or two lines for `./run_mac.sh play` about what the pads do."""
        return ""

    # Life cycle -------------------------------------------------------------------

    def activate(self) -> None:
        """The instrument becomes the one being played. Sound may start from here on.
        An instrument that sounds by itself (for example MYCELIUM) should bring its
        sound in gradually here: the framework does not fade the new instrument in."""

    def deactivate(self) -> None:
        """The instrument stops being played: release (fade out) everything it sounds."""
        self.release_all()

    def reset(self) -> None:
        """Return to a fresh start: no sound, no living state. Parameters are kept."""
        self.release_all()

    def release_resources(self) -> None:
        """Free anything still held (buffers, synths, files). Called after deactivate(),
        once the switch fade time has passed: anything still sounding must end now,
        quickly but without a click."""

    def engine_replaced(self) -> None:
        """The audio server restarted: every synth the instrument had is gone. Forget
        them without sending anything to the new server."""

    # Regular work -------------------------------------------------------------------

    def update(self, now: float) -> None:
        """Called on every control-loop pass (several hundred times a second). Advance
        any simulation here; keep it short."""

    # Input ----------------------------------------------------------------------

    def handle_pad(self, event: ControlEvent) -> None:
        """A pad press or release on a pad device of this instrument's mapping.
        event.kind is "press" (value = velocity 1-127) or "release"; x, y count from the
        top-left pad (0, 0)."""

    def handle_pressure(self, event: ControlEvent) -> None:
        """Pad pressure: event.control "pad" (polyphonic, one pad at x, y) or "pads"
        (channel pressure, the whole device). value 0-127."""

    def parameter_changed(self, pid: str) -> None:
        """One of this instrument's parameters has a new value (from a controller, the
        screen or a preset). Apply it to what is sounding, if relevant."""

    def handle_button(self, action: str, pressed: bool) -> None:
        """A button that this instrument's mapping file gives an action of its own (any
        action except the shared mute, all_off and selector), pressed or released."""

    # Sounds from the sample library (SG-D) -------------------------------------------

    #: Sound slots this instrument plays from the library: {slot: label}, e.g.
    #: {"spore": "Spore cloud"}. Presets save the chosen sound for each slot.
    sample_slots: dict = {}

    def sample_choices(self) -> dict:
        """{slot: library path} of the sounds in use (what a preset saves)."""
        return {}

    def use_samples(self, choices: dict) -> None:
        """A preset was recalled: use its sounds ({slot: library path}); a slot it does
        not mention goes back to its default sound."""

    def choose_sample(self, slot: str, rel: str) -> None:
        """The person chose a sound for a slot (Samples page)."""

    def control_groups(self) -> tuple:
        """Tabs for the Controls page (Roy, 2026-12-04: "group and use a more economical
        presentation"): ((label, RGB colour or None, (parameter ids...)), ...). Empty:
        one page of every control, as before."""
        return ()

    def sample_focus(self) -> str:
        """The slot the Samples page's "Use for" button chooses for (SG-D2): by default
        the first."""
        return next(iter(self.sample_slots), "")

    def sample_slot_in_use(self, slot: str) -> bool:
        """True if that slot's sound is what it plays right now (0.6.0a5, the phone and
        iPad page marks the others). By default every slot is."""
        return True

    @classmethod
    def default_resolve(cls, pid: str) -> str:
        """What `resolve` gives with the default settings (for checking mapping files)."""
        return pid

    def resolve(self, pid: str, touched: bool = False) -> str:
        """The parameter a mapping's `pid` stands for now. Lets an instrument give
        controls a meaning that changes (MYCELIUM's strip slots, SG-C: "strip_1.tone"
        is the tone of whichever species sits on strip 1). `touched`: a control was
        just moved by hand. Default: the id itself."""
        return pid

    def control_colour(self, pid: str, colour: tuple) -> tuple:
        """The LED colour for an encoder mapped to `pid` (as the mapping names it)."""
        return colour

    def intercept_shared(self, action: str) -> bool:
        """A shared button (preset arrows, ...) was pressed. Return True to use it for
        the instrument instead (for example with a modifier held)."""
        return False

    def control_species(self, pid: str) -> int | None:
        """Which of the instrument's voices or species a parameter belongs to, for the
        screen's cue and colour (2G); None if it is not one voice's."""
        return None

    def button_colour(self, action: str, colour: tuple) -> tuple:
        """The LED colour for this instrument's button `action`; `colour` is the one in
        the mapping file. Return it changed to show a state (for example dimmed)."""
        return colour

    #: NAV-B: the instrument has a field the Launchpad's arrows can move a square on
    #: (OK then touches it as a pad tap would). `nav_cell` is that square, or None.
    field_nav = False
    nav_cell = None

    def nav_cancel(self) -> None:
        """Back while playing, with the field square showing: clear a selection."""

    def step_sample_focus(self, step: int) -> None:
        """◄ ► on the Samples page: which sound slot "Use for" chooses for."""

    def set_sample_focus(self, slot: str) -> None:
        """A voice button on the Samples page (0.6.0a9, Roy): "Use for" chooses for
        that sound slot from now on."""

    def handle_touch(self, name: str, value) -> None:
        """A request from the screen meant for the instrument (for example the test
        voice's "hold to play" note)."""

    def handle_audio(self, levels: tuple) -> None:
        """Incoming audio information, for instruments that listen (SEDIMENT, PRISM).
        Not used before Stage 3."""

    def device_disconnected(self, device: str) -> None:
        """A controller was unplugged: release whatever it was holding."""

    #: 0.9.0rc2: False for an instrument whose scene state is only settings (PRISM): a scene recall does
    #: not dip its lane to swap living things, and a bleeding scene keeps the copy that is already
    #: playing in the same role and morphs its settings over the Swap fade instead of starting a second copy.
    has_living_state = True

    def silences_other(self) -> bool:
        """PRISM's Replace (PR-D): True while this instrument takes the other playing instrument
        over, so the session mutes that instrument's lane (it is heard only through this one)."""
        return False

    #: 0.10.0 (Roy: SEDIMENT sits well below MYCELIUM, ORBITAL and RESONANCE a little below): dB added to
    #: this instrument's lane while more than one instrument plays, so they start out about even. A first guess
    #: by ear from Roy's report, not measured; the mixer fader moves from it.
    level_trim_db = 0.0

    def direct_share(self, other) -> float:
        """0.10.2a3: the share (0-1) of `other`'s lane that is still heard directly while this
        instrument takes it in (PRISM's Instrument heard direct); 1 for every other instrument."""
        return 1.0

    def silences(self, other) -> bool:
        """0.10.0: True while this instrument takes `other` (a playing instrument) over, so its
        lane is muted (PRISM's Replace); `other` is heard only through this one."""
        return False

    def release_all(self) -> None:
        """Release (fade out) every sounding note. Used by "all off" and shutdown."""

    # Output -----------------------------------------------------------------------

    @property
    def sounding(self) -> int:
        """How many notes or voices are currently held (shown on the screen)."""
        return 0

    def led_state(self, device: str, driver) -> dict:
        """The colours this instrument wants on `device`'s pads: {led index: (r, g, b)},
        0-127 each. Use driver.led_index("pad", x, y) for indices. The framework adds the
        shared buttons and encoders, and sends only changes."""
        return {}

    def visual_state(self) -> dict:
        """What the screen needs to draw this instrument, as plain values (numbers,
        strings, tuples). It is copied into each screen snapshot, so keep it small."""
        return {}

    # State ------------------------------------------------------------------------

    def save_state(self) -> dict:
        """The instrument's living state (not its parameters, which the framework saves),
        as JSON-compatible values. Empty if it has none."""
        return {}

    def restore_state(self, state: dict) -> None:
        """Bring back a state from save_state()."""
