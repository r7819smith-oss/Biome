# ARCHITECTURE.md: BIOME technical architecture

Current state: see DEVELOPMENT.md and CHANGELOG.md (this file keeps the decisions, added as each milestone was built; the paragraph below is the Stage 0 and 1 starting point). The audio engine (`biome/engine/`, `sc/synthdefs/`),
MIDI input and LED output (`biome/hal/`), the application framework (`biome/core/`)
and the first window (`biome/ui/`) exist. `./run_mac.sh` opens the window; the
controllers and the screen play and shape the Stage 0 test voice. This
file describes the architecture that milestones 0B–0F build, and why.

For musical intent see DESIGN_SPEC.md. For milestone status see DEVELOPMENT.md.

## 1. Overview

BIOME runs as two operating-system processes:

```
┌──────────────────────── Python process (biome) ────────────────────────┐
│                                                                        │
│  Qt main thread            Control thread               MIDI threads   │
│  (ui/)                     (core/, instruments/,        (hal/midi,     │
│  draws snapshots,          engine/)                     rtmidi         │
│  sends user actions  ───►  owns all state, runs  ◄───   callbacks)     │
│  ◄─── state snapshots      simulation ticks,            queue events   │
│       (≤ 30 fps)           sends OSC, LED updates                      │
│                                   │  ▲                                 │
└───────────────────────────────────┼──┼─────────────────────────────────┘
                     OSC over UDP   │  │  replies, levels, analysis
                     (localhost)    ▼  │  (SendReply, rate-limited)
┌──────────────────────── scsynth process ───────────────────────────────┐
│  input ─► dry monitor ─┐                                               │
│        └► active instrument ─► mixer ─► global FX ─► SAFETY ─► output  │
│                                                       (always last)    │
└────────────────────────────────────────────────────────────────────────┘
```

Audio is generated only inside `scsynth`. Python never processes audio samples.

## 2. Layers and packages

| Package | Layer (spec §4) | Responsibility | First milestone |
|---------|-----------------|----------------|-----------------|
| `biome/engine/` | Audio engine (control side) | Start, monitor and stop `scsynth`; OSC client; node, bus and buffer allocation; safety chain control | 0B |
| `sc/synthdefs/` | Audio engine (DSP side) | SynthDef sources (`.scd`) and compiled `.scsyndef` files | 0B |
| `biome/hal/` | Hardware abstraction | MIDI port discovery and hot-plug, Launchpad X and Launch Control XL 3 protocol, platform detection | 0C |
| `biome/core/` | Application framework | Parameter registry, controller mappings, lifecycle, mode manager, presets | 0D onward |
| `biome/ui/` | Visual engine | PySide6 windows and visualisations; reads snapshots only | 0E |
| `biome/instruments/` | Instrument modules | One sub-package per instrument, implementing the module contract (spec §4) | Stage 1–2 |
| `biome/web/` | Remote page (WEB-A) | The phone and iPad page: a small local web server that reads snapshots and sends the screen's own commands (AD-42) | WEB-A |
| `config/` | Platform configuration | `defaults.json` plus a per-platform overlay | 0A |

Modules are added when a milestone needs them, not in advance.

### Engine as built in 0B

| File | Role |
|------|------|
| `biome/engine/server.py` | Builds the `scsynth` command line, starts it, waits for `/status`, quits a stale BIOME server, stops it (quit, then terminate, then kill), keeps its recent log |
| `biome/engine/osc.py` | One UDP socket for sending and receiving; receive thread; `request()` waits for a matching reply; timestamped bundles |
| `biome/engine/engine.py` | Registers for replies (`/notify`), loads SynthDefs (`/d_loadDir`), builds the node tree, master volume, mute, test voice, level meters |
| `biome/audio_check.py` | Interactive command-line test (`./run_mac.sh audio`) |
| `sc/synthdefs/biome_master.scd` | Safety chain: `Sanitize` → `LeakDC` → lagged gain → 10 ms mute ramp → 1 s fade-in → `Limiter` at -1 dBFS → hard clip at the same ceiling; output peak meter |
| `sc/synthdefs/biome_test_voice.scd` | Two slightly detuned saws plus a sub sine, through a resonant low-pass with slow sine modulation; every control clamped and smoothed; ASR envelope |
| `sc/synthdefs/biome_input.scd` (1D; replaced `biome_input_meter`) | Inputs 1–2: `Sanitize` → `LeakDC` → smoothed input gain → input bus (for instruments that listen), peak meter, and dry monitoring into the mix bus (off by default) (AD-24) |
| `scripts/build_synthdefs.sh` | Developer tool that compiles `.scd` to `.scsyndef` with `sclang` |

Node tree: group 100 (sources) at the head of the root; group 200 (output) after it,
holding `biome_input` and then `biome_master`. Sources write to a private stereo bus
(the first bus after the hardware outputs and inputs). `scsynth` runs with `-B 127.0.0.1`
on UDP port 57510, `-D 0` (BIOME loads its own SynthDefs) and `-R 0` (no network
advertising).

### MIDI input as built in 0C

| File | Role |
|------|------|
| `biome/hal/events.py` | `ControlEvent`: device, kind (press, release, pressure, turn, position, mode, connected, disconnected, unmapped), control, value, x, y, raw bytes |
| `biome/hal/controllers.py` | Loads `config/controllers/*.json`; drivers for Launchpad X and Launch Control XL 3 (set-up and exit messages, MIDI to events); generic driver for other devices |
| `biome/hal/midi.py` | `MidiManager`: port discovery by name fragments, output pairing, hot-plug polling, event queue; never lets a MIDI failure stop BIOME |
| `biome/midi_monitor.py` | `./run_mac.sh midi` diagnostic monitor |
| `config/controllers/launchpad_x.json`, `launch_control_xl3.json` | Port names and control numbering. Edit these, not code, if a number is wrong |

Pads report x 0–7 (left to right) and y 0–7 (top to bottom). Encoders report strip
x 0–7 and row y 0–2 (top, middle, bottom); in relative mode `turn` gives signed steps.
Musical meaning (which parameter a control changes) is not part of this layer; it
lives in the mapping file read by `biome/core/` (0D).

### Control path as built in 0D

| File | Role |
|------|------|
| `biome/core/parameters.py` | `Parameter` (range, default, lin/exp curve, unit, step, normalised position) and `ParameterRegistry`; the Stage 0 parameter set |
| `biome/core/session.py` | `PlaySession`: turns controller events into notes and parameter changes, soft takeover, LED state; owned by the control thread |
| `biome/play.py` | `./run_mac.sh play`: starts engine and MIDI, runs the control loop (poll, drain, handle, tick) on the main thread |
| `config/controllers/mappings/test_voice.json` and `global.json` | Pad layout, voice limit, colours, encoder, fader and button assignments (split in 1A, see below) |
| Drivers (`led_index`, `led_messages`) | LED numbers and the documented RGB SysEx for each controller |
| `biome/engine/engine.py` (`note_on`, `note_set`, `note_off`) | One `biome_test_voice` synth per pad, each message a timestamped bundle |

### Window and control thread as built in 0E

| File | Role |
|------|------|
| `biome/core/control.py` | `ControlThread`: a thread that owns the engine, `MidiManager` and `PlaySession`; takes requests from a queue (`command`) and publishes an immutable `Snapshot` 30 times a second |
| `biome/gui.py` | Starts the control thread and the Qt application on the main thread; Ctrl-C and window close both stop everything safely |
| `biome/ui/window.py` | `MainWindow`: top bar (title, status lights, MUTE), parameter bars, meters, play buttons, message line; redraws from the snapshot on a timer (`ui.max_fps`) |
| `biome/ui/widgets.py` | `ParamSlider`, `LevelMeter`, `StatusLight`, `TouchButton`, painted with QPainter |
| `biome/ui/theme.py` | Colours, the 800 x 480 reference size, minimum touch size, scale factor |

```
Qt main thread                         control thread ("biome-control")
MainWindow --- command("set", ...) --> queue --> PlaySession --> engine (OSC), LEDs
MainWindow <-- snapshot() (immutable, 30/s) <--- params, levels, status
```

The control loop runs on the thread that first used MIDI, because on macOS CoreMIDI
delivers port changes to that thread's run loop (0.0.10 fix). LED updates are diffed
against what each controller was last sent and flushed at most `led_max_rate_hz`
(30) times a second; a reconnected controller receives its full state again.

### Instruments as built in 1A

| File | Role |
|------|------|
| `biome/instruments/base.py` | `Instrument`: the module contract (AD-21). Life cycle, pads, pressure, parameters, touch, audio input (later), LED and screen state, save and restore, resources |
| `biome/instruments/test_voice.py` | `TestVoice`: the Stage 0 test voice as the first instrument, behaviour unchanged |
| `biome/instruments/__init__.py` | `INSTRUMENTS` registry and the default instrument; adding an instrument means adding it here |
| `biome/core/parameters.py` | `build_parameters(instrument)`: the instrument's parameters plus the shared ones (master volume) |
| `biome/core/session.py` | `PlaySession` is now the framework around the active instrument: encoders, faders and soft takeover, mute, all off, master volume, LED sending, disconnects |
| `config/controllers/mappings/global.json` | Shared controls: mute, all off, master volume fader, encoder and fader settings |
| `config/controllers/mappings/<instrument>.json` | The instrument's pads, encoders and faders. Combined with `global.json`; a control may not be assigned twice |
| `biome/instruments/placeholders.py` (1B) | MYCELIUM, SEDIMENT, ORBITAL, PRISM, RESONANCE as silent placeholders (none left since PRISM, 0.9.0a1; the class stays for a future instrument) with their spec colours; each has a near-empty mapping file |
| `PlaySession.select()` (1B) | Instrument switching (AD-22) and the Launchpad selector |
| `biome/ui/home.py` (1B) | Home screen: one static tile per instrument |
| `biome/core/presets.py` (1C) | `PresetStore`: factory presets (`presets/<instrument>/`, read only) and user presets (beside the settings file); versioned JSON; save, rename, duplicate, delete (AD-23) |
| `PlaySession.apply_values()` (1C) | Recall: parameters glide to the preset's values |
| `biome/ui/presets.py` (1C) | Presets page: list, recall, save, save as new, rename, duplicate, two-tap delete, default settings |
| `biome/ui/picture.py` (1D) | The instrument picture: draws the snapshot's `visual` only when it changes |
| `biome/ui/system.py` (1D) | System page: input gain, dry monitoring, picture on/off, screen update rate, diagnostics |

```
control thread:  MIDI events --> PlaySession --(pads, pressure, touch, parameter changes)--> Instrument
                                     |  encoders, faders, mute, all off, master volume        |
                                     +--> LEDs (shared buttons + instrument.led_state()) <-----+
                 Snapshot <-- instrument name, sounding count, instrument.visual_state()
```

## 3. Architectural decisions

Status: **Agreed** (Roy approved), **Adopted** (small reversible choice made by Claude,
open to review), **Proposed** (awaiting Roy).

### AD-1 Python drives `scsynth` directly. Agreed 2026-12-01.
Python launches `scsynth` as a child process with explicit arguments (port, sample rate,
hardware buffer size, device, channel counts) and talks to it with OSC. `sclang` is a
build tool only: a script compiles `sc/synthdefs/*.scd` to `.scsyndef` files, which are
committed so the Pi needs only `scsynth`.
*Why:* one place for instrument logic, one fewer runtime process, tighter timing, and
simpler crash recovery. *Cost:* Python must allocate node IDs, buses and buffers itself
(a small, well-documented part of the scsynth OSC protocol).

### AD-2 The safety chain lives in `scsynth`. Adopted.
A master synth at the tail of the node tree applies DC blocking, a lagged master gain,
a limiter, and a final hard clip. Startup gain is conservative and fades in. Emergency
mute sets the master gain to zero inside `scsynth`, so it works even if the GUI is busy.
*Why:* protection must not depend on Python responding in time.

### AD-3 One control thread owns all state. Adopted.
MIDI callbacks and GUI actions are put on a queue. A single control thread applies them,
runs instrument simulation ticks, sends OSC and LED updates, and publishes immutable
snapshots for the GUI. The GUI never calls the engine directly and never blocks it.
*Why:* avoids locking bugs; a slow GUI cannot delay musical events.

### AD-4 Timed events use OSC bundles with a small fixed latency. Adopted.
Note-like events are sent as timestamped bundles (initially about 30 ms ahead,
configurable). Continuous parameters are smoothed inside SynthDefs (`Lag`/`VarLag`).
*Why:* Python's timing jitter of a few milliseconds is then absorbed by `scsynth`, which
schedules sample-accurately. Pad-to-sound latency rises by that fixed amount; to be
judged by playing in 0F.

### AD-5 One parameter registry. Adopted.
Every controllable value is a parameter object (id, name, range, default, curve, unit,
smoothing, modulation eligibility). Controllers, touchscreen, presets and modulation
change parameters only through the registry. Controller-to-parameter mappings live in
JSON files under `config/controllers/`.

### AD-6 Controller protocol choices. Adopted (verified against the programmer's manuals).
- **Launchpad Pro MK3 (Roy's Launchpad, R8):** Programmer mode on the `LPProMK3 MIDI`
  port, same pad grid as the Launchpad X. Pressure type is set on the device.
- **Launchpad X (optional):** Programmer mode, on the `LPX MIDI` port. Polyphonic aftertouch is
  enabled by SysEx. LEDs are set with the RGB lighting SysEx, batching many pads in one
  message. BIOME drives pulsing itself because the built-in pulse follows MIDI clock.
- **Launch Control XL 3:** DAW mode, on the `DAW` port. Encoder rows are switched to
  relative mode, so encoders never jump. Faders remain absolute and use soft takeover.
  Encoder and button LEDs are coloured by CC. The display is not used until tested.
- On exit BIOME returns both devices to their standalone modes.
- Ports are matched by configurable name fragments, because port names differ between
  macOS and Linux. Hot-plug is detected by polling the port list (about once a second),
  since `python-rtmidi` has no connection events.
- Implemented in 0C: Launchpad X Programmer mode and polyphonic aftertouch (medium
  threshold, configurable); Launch Control XL 3 DAW mode with all three encoder rows
  relative. The Launch Control XL 3 also offers hardware "fader pickup" (feature CC 70);
  consider it in 0D instead of software soft takeover.
- Setting the Launchpad's aftertouch type uses the same setting as its own AFT setup
  page, so it may remain after BIOME exits.

### AD-7 Python 3.12. Adopted.
`python-rtmidi` 1.5.8 (released 2023-11) publishes wheels for Python 3.8–3.12 only.
Pinning 3.12 avoids compiling it from source on both Mac and Pi. Revisit if a new
release appears.

### AD-8 Minimal, pinned dependencies. Adopted.

| Need | Package | Added in | Notes |
|------|---------|----------|-------|
| OSC | `python-osc` 1.10.3 | 0B (installed) | Pure Python; used only for message encoding and parsing |
| MIDI messages | `mido` 1.3.3 | 0C (installed) | Pure Python |
| MIDI ports | `python-rtmidi` 1.5.8 | 0C (installed) | CoreMIDI on Mac, ALSA on Linux |
| GUI | `PySide6-Essentials` 6.12.1 (+ `shiboken6` 6.12.1) | 0E (installed) | Smaller than full `PySide6`; Qt Widgets and QPainter suffice. Needs macOS 14 or later, so it is in `requirements-gui.txt` and installed separately (0F) |
| Tests | `unittest` (standard library) | 0A | No test dependency |

No NumPy until a measured need appears; spectral analysis runs in `scsynth` and is sent
to Python as a few numbers per frame.

### AD-9 Configuration and user data. Adopted.
`config/defaults.json` is overlaid by `config/macos.json` or `config/raspberry_pi.json`
(selected automatically, or by the `BIOME_PLATFORM` environment variable). User presets,
settings and recordings will live outside the repository (`~/Library/Application
Support/BIOME` on Mac, `~/.local/share/biome` on Linux), so updates never touch them.

### AD-11 No input monitoring yet. Adopted.
In 0B the audio input is metered but never sent to the outputs. Dry monitoring arrives
with the first instrument that uses input, with its own level control defaulting to off.
*Why:* a microphone near speakers could otherwise feed back on first launch.

### AD-12 Real-server tests in the cloud. Adopted.
`tests/test_scsynth_integration.py` runs against a real `scsynth` when
`BIOME_SCSYNTH_TESTS=1`. In the cloud container it runs on Linux with JACK's dummy driver
(no sound card). This proves the control path and the safety chain's numbers, not sound
quality or real-time stability on the Mac.

### AD-13 macOS uses the interface's own sample rate. Adopted 2026-12-01.
On Roy's Mac, `scsynth -S 48000` failed with the UMC22: macOS lists it as two devices
(input and output, both named "USB Audio CODEC"), and SuperCollider's sample-rate
negotiation for separate input and output devices picked an invalid rate (16 kHz). On
macOS BIOME now starts `scsynth` with `-S 0`, uses whatever rate the interface is set to,
reports it, and asks for 48 kHz in Audio MIDI Setup if it differs. The Pi still requests
48 kHz. Naming the device with `-H` does not help, because both halves share one name.

### AD-14 Software soft takeover for faders. Adopted 2026-12-01.
Faders control a parameter only after they reach (or pass) its current value, within
a small tolerance. This is done in BIOME rather than with the Launch Control XL 3's own
"fader pickup" feature (feature CC 70), because BIOME knows each parameter's value,
including after a preset or instrument change, and the same code serves any controller.
Encoders need no takeover: they run in relative mode (R3).

### AD-15 LEDs by RGB SysEx, change-only, rate-limited. Adopted 2026-12-01.
Launchpads use the lighting SysEx (03h) with RGB colourspecs (Pro MK3 guide p.13-14,
up to 106 per message; BIOME sends at most 64). The Launch Control XL 3 uses its RGB
SysEx (guide p.12), one message per LED. Only changed LEDs are sent, at most 30 times
a second. RGB is used instead of palette numbers because the palettes are given only
as images in the guides.

### AD-16 Screen controls move by drag distance. Adopted 2026-12-01.
Pressing a parameter bar does not set it to the touched point; the value moves only as
far as the finger or mouse is dragged. *Why:* on a touchscreen an accidental touch must
never cause a jump (spec 6.1, "prevent sudden parameter jumps"). A value changed on
screen also releases fader pickup for that parameter, so a fader cannot jump it back.

### AD-17 Scaling from a 7-inch reference. Adopted 2026-12-01.
All sizes are defined for an 800 x 480 window and multiplied by
min(width / 800, height / 480), limited to 0.75-3. Touch targets are at least 44 px
at the reference size. Painted widgets (no stylesheets beyond colours) keep drawing
cheap on the Pi.

### AD-18 The control thread restarts a stopped audio server. Adopted 2026-12-01.
The control thread checks every pass whether `scsynth` is still running. If not, it
switches the session to a silent stand-in (controllers and window keep working), waits
2 s, starts a new server (which fades in from silence, AD-2), and reapplies master
volume and mute. Sounding notes are forgotten, not resumed. After 3 failures within
2 minutes it stops trying and the window offers "Retry audio". A fault inside one pass
of the loop is caught, reported once, and the loop continues.

### AD-19 One BIOME at a time. Adopted 2026-12-01.
`biome/instance.py` takes an exclusive `flock` on `biome.lock` beside the user settings
for every command that uses audio or MIDI. The operating system releases it when the
process ends, even after a crash, so a stale lock cannot block the next start.
*Why:* a second copy would quit the first copy's audio server (same port) and take over
the controllers.

### AD-20 Bounded release tails. Adopted 2026-12-01.
Held notes are limited by `max_voices` (8). Notes still fading out are limited too:
held plus fading at most `max_sounding` (24). Beyond that the oldest fading note is set
to zero level (smoothed by the SynthDef's 0.2 s level lag) and freed 0.25 s later.

### AD-21 Instrument contract and shared framework. Adopted 2026-12-02 (1A).
Each instrument is a subclass of `biome.instruments.base.Instrument` (DESIGN_SPEC.md §4
"Instrument module contract"). The play session keeps everything that is the same for
every instrument: the engine, MIDI and LED sending, encoders and faders with soft
takeover, mute, all off, master volume, disconnects and audio restarts. The instrument
receives pads, pressure, touches and its own parameter changes, and returns its pad
colours and screen state. Every instrument method runs on the control thread (AD-3).
The instrument reaches the engine through the session, never a copy, so an audio
server restart (AD-18) needs only `engine_replaced()`. Parameters are owned by the
framework's registry (instrument parameters first, then shared ones), which is what
presets (1C) will save; `save_state()` is for living state only, such as MYCELIUM's
organisms (spec §5.5). Mappings: shared controls in `global.json`, the rest in one file
per instrument. *Why:* new instruments are added without changing the core, and the
safety-related controls (mute, all off, master volume) cannot be lost by an instrument's
mapping.

### AD-22 Switching instruments. Adopted 2026-12-02 (1B).
One instrument plays at a time (spec §5.8). Choosing another, on the screen or with the
Launchpad selector, first reads the new instrument's mapping (a damaged file leaves the
current instrument playing), then calls the old instrument's `deactivate()` (its notes
release normally), waits `instruments.switch_fade_s` (1 s, `config/defaults.json`),
calls `release_resources()` (the test voice ends any tail still longer than 0.5 s with
its 0.25 s kill fade), and creates and activates the new one. During the fade pads are
dark and ignored, and the screen note is off. A later choice during the fade wins.
Each instrument's parameter values are kept for the session; master volume and mute
are shared. Faders must pick up the new parameters again. LEDs that the new state no
longer uses are turned off. The framework does not fade the new instrument in: an
instrument that sounds by itself brings its sound in from `activate()`, because only it
knows how (for the test voice there is nothing sounding to fade). The selector is a
button in `global.json` (Launchpad Pro MK3 `top_1`, the leftmost above the grid;
Launchpad X `session`); while open, the instruments appear on the top pad row in their
colours and a press switches. BIOME starts in `instruments.default` (the test voice).
*Why:* a fixed, short fade keeps switching predictable on stage, and no new SynthDef or
bus is needed until an instrument needs one.

### AD-23 Parameter presets. Adopted 2026-12-02 (1C).
A preset is one JSON file per preset holding one instrument's own parameter values,
with `"format": "biome-preset"` and an integer `"version"` (1). Factory presets live
in the repository (`presets/<instrument id>/`) and are read only; user presets live
beside the settings file (`presets/<instrument id>/`, or `presets.user_dir`, or
`BIOME_PRESETS`), outside the repository so updates never touch them. Master volume and
mute are never saved or recalled (safety), and instrument living state is not a preset:
it will be a separate snapshot (spec §5.5, Stage 2). Recall sets every instrument
parameter (missing ones to their defaults, values clamped) and glides continuous ones
over `presets.glide_s` (0.3 s); stepped ones (transpose) change at once; touching a
control ends its glide; faders must pick up again. Unknown parameters are ignored, a
damaged or newer-format file is listed with the reason and not loaded. Files are
written to a temporary file and renamed, so a crash never leaves half a preset. Every
file operation runs on the control thread; the window sends `preset_*` commands.
*Why:* plain files are easy to back up, copy between computers and read; versioning
lets later stages extend the format without misreading old presets.

### AD-24 Input stage and performance screen. Adopted 2026-12-02 (1D).
Audio input (spec §5.1): one `biome_input` synth at the head of the output group reads
hardware inputs 1–2, removes NaN and DC, applies the input gain (-24 to +24 dB, 0.1 s
smoothing) and writes to a private stereo **input bus** (the bus after the mix bus),
where instruments that listen will read it from Stage 3. It reports the input level
after the gain. **Dry monitoring** adds the inputs to the mix bus at a smoothed level
(-60 dB = off, the default; up to 0 dB), so it passes the master limiter and ceiling
like every other sound. Input gain and dry level are shared parameters like master
volume: never in presets, reapplied after an audio restart, not mapped to controllers
by default. A separate wet and dry balance waits for the first instrument that
processes input. Feedback: BIOME cannot tell a howl from music, so dry monitoring
starts off and the System page warns to use headphones; automatic feedback detection
is left for SEDIMENT (Stage 3).
Performance screen (spec §8): the instrument's picture fills most of the play page;
its parameter bars are one tap away (Controls). With the picture turned off (System
page) the bars are always shown and the picture is never drawn. The picture redraws
only when the instrument's visual state changes. Screen updates can be set to 30 or
15 a second. These screen settings last until BIOME quits (not saved yet).
*Why:* the spec puts the visualisation first, but the test voice is played with the
bars, so both are one tap apart.

### AD-25 MYCELIUM's ecosystem and instrument controls. Adopted 2026-12-02 (2A).
Stage 2 plan and its five musical decisions approved by Roy on 2026-12-02 (project
files, `stage2/stage2-proposal.md`). MYCELIUM (`biome/instruments/mycelium.py`) keeps
its organisms in a separate, plain simulation (`biome/instruments/ecosystem.py`) that
knows nothing about MIDI, screen or audio, so it can be tested on its own and driven
deterministically (seeded random numbers). It runs on the control thread, 20 steps a
second (a step never covers more than 0.5 s, so a stall cannot age everything at once).
Bounds: at most 16 living organisms and 4 fading residues. Turning the population limit
down withers the weakest unfrozen organism once a second.
Framework additions, usable by every later instrument:
- **Instrument buttons:** a mapping-file button whose action is not one of the shared
  ones (`mute`, `all_off`, `selector`) goes to the instrument as
  `handle_button(action, pressed)`, on press and release, and its LED colour comes from
  `button_colour(action, colour)`. MYCELIUM uses `modifier` (Pro MK3 `left_1`, hold and
  press an organism to freeze it) and `species_drone/mist/pluck` (`left_2`-`left_4`).
- **Screen touches:** the window can send `touch(name, value)` to the instrument (the
  MYCELIUM picture sends `pad` and `freeze`).
- **Choice parameters:** a stepped `Parameter` may have `labels` (MYCELIUM's "Plant
  species": Drone, Mist, Pluck), shown on bars and in messages.
- `Instrument.sounding_word` names what the screen counts ("organisms alive").
"All notes off" on MYCELIUM clears the field (each organism leaves its residue). The
ecosystem is not kept when switching to another instrument and back (as with the test
voice's notes); keeping it is left for 2E if Roy wants it.
*Why:* the separate simulation keeps the musical behaviour testable without sound or
hardware; the button and touch hooks avoid hard-coding any instrument in the framework.

### AD-26 Instrument synths and MYCELIUM's sound. Adopted 2026-12-02 (2B).
Instruments start their own SynthDefs through the engine's `synth_on`, `synth_set`,
`synth_release` and `synth_kill`. Only SynthDefs listed in
`AudioEngine.INSTRUMENT_SYNTHS` can be started, each with a table of allowed values
that the engine clamps before sending (the SynthDef clamps again), so an instrument
cannot start an unknown synth or send an unsafe value. Instrument synths go into the
sources group and write to the mix bus, so they pass the safety master like the test
voice (AD-2). Each control is smoothed inside the SynthDef.
MYCELIUM keeps one synth per living organism (`mycelium_sound.py`) and sends a change
only when a value really changed, at most every 0.15 s per organism (at most about 100
messages a second for a full field). A death closes the gate with a 4 s release; at
most 16 synths may be fading at once (the oldest is ended quickly beyond that), so the
worst case is 32 synths plus master and input. After an audio server restart the
organisms keep living and get new synths.
*Why:* the test voice's note methods are specific to its SynthDef; a checked list of
SynthDefs keeps the safety guarantee as more instruments arrive.

### AD-27 Spreading ecosystem and smoothed encoders. Adopted 2026-12-02 (2C).
MYCELIUM's reproduction is cell-based spreading (Roy's fungal idea after 2B) rather
than moving organisms: a seedling appears in one of the eight neighbouring cells, so
the grid stays the honest picture of where each sound is (spec §7.1). Interactions use
only neighbours, so a step stays cheap (16 organisms, 20 steps a second). The spread
probability is per second, scaled by energy, and the population limit applies to
seedlings too, so growth is bounded by construction.
Encoders, for every instrument: a relative turn moves the parameter's target by its
ticks (at most `max_ticks_per_message`), and the value glides there over `glide_s`
using the same glide as preset recall; a turn during a preset glide ends the preset
glide. Stepped parameters still change at once. Faders are unchanged (soft takeover).
*Why:* Roy found the knobs jumpy; gliding the control values (on top of the smoothing
inside the SynthDefs) makes the screen and the sound move smoothly.

### AD-28 Shared pulse clock for MYCELIUM. Adopted 2026-12-02 (2D).
Pulse organisms keep time with each other through one silent clock synth
(`biome_myc_clock`) that writes a trigger every sixteenth note to control bus 64
(`AudioEngine.CLOCK_BUS`, passed to every instrument synth as `clock_bus`). Each Pulse
divides those ticks itself (`PulseDivider`), so timing is sample-accurate inside the
audio server and never depends on Python's timing. The clock starts with the first
Pulse, follows the Pulse tempo parameter, and is released after the last Pulse fades
(it keeps ticking during the fade). It uses `ReplaceOut`, so a new clock and one still
fading never double the ticks. This is MYCELIUM's own clock, not the spec's shared
transport (§5.7), which waits for the first instrument that needs to share tempo.
*Why:* timing that matters musically must happen in scsynth (AD-1), not in the
control loop.

### AD-29 Shared effects with per-instrument sends. Adopted 2026-12-02 (2E).
One effects synth, `biome_fx`, runs for the whole life of the audio server at the head
of the output group (200): it reads the stereo mix bus and replaces it with dry plus
delay plus reverb (`ReplaceOut`). The input monitor (`biome_input`) is added after it,
so the microphone stays dry, and the master and safety synth stays last. Send amounts
and effect settings are ordinary parameters (`fx.reverb`, `fx.delay`,
`fx.reverb_size`, `fx.delay_time`, `fx.delay_feedback`) that an instrument gets only
if it declares `effects` defaults; an instrument without them gets zero sends. The
session sends the current instrument's values whenever it starts, changes, loads a
preset or the server restarts (`AudioEngine.set_effects`, which clamps each value).
Delay feedback is limited to 0.85 and its path is low-passed, DC-blocked and
saturated. *Why:* the spec asks for shared effects (§5.4) with bounded feedback (§9);
one synth keeps the load fixed, and per-instrument values mean switching instruments
also switches their space.

### AD-30 Screen cue for the control being moved. Adopted 2026-12-02 (2G).
The session remembers the parameter of the knob or fader last moved by hand and, for
2.5 s, puts (name, value, species, waiting for takeover) in the snapshot
(`Snapshot.adjusting`). An instrument says which of its voices a parameter belongs to
with `Instrument.control_species()`; the picture draws the cue in that colour and,
for MYCELIUM, rings that species. Screen changes and preset glides do not show it.
*Why:* Roy wants to see what he is adjusting without leaving the picture; the
information comes from the control thread like every other screen state (AD-3).

### AD-31 Shared sample library: the index. Adopted 2026-12-03 (SL-A).
`biome/core/samples.py`. A worker thread walks the sample folders (the user's,
`~/Music/BIOME Samples` by default, then BIOME's `samples/demo`) and reads each WAV or
AIFF file's header: frames, channels, sample rate, bits, encoding. It hands the
finished result to the control thread through a queue (`SampleLibrary.poll()` in the
control loop), so the library's state, like all state, changes only there (AD-3). A
file's category is its first folder under the sample folder. An index file next to the
user settings (`sample-index.json`) remembers headers by size and modification time,
so a rescan reads only new or changed files. Unusable files are listed with the
reason, never hidden. The memory limit for loaded samples is per platform
(`samples.memory_mb`: 256 MB on the Mac, 64 MB on the Pi); `MemoryBudget` refuses a
load that would pass it (used from SL-B). BIOME never writes into the sample folders.
*Why:* the audio server reads the sound itself (`/b_allocRead`, libsndfile), so Python
needs only the headers, and a slow or large folder must never hold up sound, controls
or the screen. The headers are read by BIOME's own code, following the WAV and AIFF
specifications, rather than by the `soundfile` package Roy agreed to: `soundfile`
needs NumPy, which BIOME would not otherwise use (AD-8), and Python's own AIFF reader
is removed in 3.13. Tests load the same files into the real server and check that it
reports the same frames, channels and rate. Roy confirmed this choice on 2026-12-03
("Skip it, use BIOME's reader"); if `soundfile` is ever needed, only `read_header`
changes.

### AD-32 Sounds in the audio server: sample bank and audition. Adopted 2026-12-03 (SL-B).
`biome/core/sample_bank.py`, on the control thread. `SampleBank` owns buffer numbers
100-899 (scsynth's default is 1024 buffers) and loads a sound whole (`/b_allocRead`, or
`/b_allocReadChannel` for one channel or the first two of a file with more) or, for
sounds over 20 s or too big for the memory left, streams it from disk (`/b_alloc` of a
131072-frame cue buffer, then `/b_read` with "leave file open", as the DiskIn and
VDiskIn help pages ask). Users are counted; the last one to let go frees the buffer
(`/b_close` first for a stream). The free is sent 0.25 s late, after any player stop
already scheduled, and a freed buffer number rests 1 s before reuse, so a buffer is
never freed under a player or after a new load. Every command is asynchronous: the
server's `/done`, `/fail` and `/n_end` replies become events that the bank takes in
each loop pass; nothing waits. Players: `biome_sample_play1/2` (PlayBuf at
BufRateScale, so any file rate plays at its pitch) and `biome_sample_stream1/2`
(VDiskIn, whose rate BIOME sets to file rate over server rate). Both write only to the
mix bus, so they pass the master and safety stage, with clamped, smoothed level and a
gated fade. `Audition` plays one sound at a time at about -12 dB before the master; a
new sound waits for the old one's 0.3 s fade. When the audio server restarts, the bank
forgets everything it held. *Why:* the spec forbids loading a large library into
memory (§5.2) and audio must never wait on the control thread (AD-3); asynchronous
replies keep a slow disk from stalling sound or controllers.

### AD-33 Samples page and audition level. Adopted 2026-12-03 (SL-C).
`biome/ui/samples.py`: categories on the left, the chosen category's sounds on the
right (name, length, "mono", "streamed" over 20 s), tap to audition, tap again or Stop
to fade out; at most 200 rows at once. The snapshot carries the usable sounds
(`SamplesView.sounds`) and the audition level (`Snapshot.audition_db`). The audition
level runs from -30 to -6 dB (default -12 dB, so up to 6 dB louder than SL-B, at
Roy's request); a playing sound follows it smoothly (`AudioEngine.sample_set`); the
value is saved in the user settings (`samples.audition_db`) when a drag ends. The
SynthDefs still cap the level at -6 dB, and the master and safety stage follow.
"Play next sound" and Stop leave the System page, which keeps the library summary.
*Why:* choosing sounds by touch is spec §5.2; the level stays a framework setting, not
an instrument parameter, so presets and controller mappings are unchanged.

### AD-34 Recording and importing sounds. Adopted 2026-12-03 (SL-D).
`biome/core/recorder.py`, both owned by the control thread. **Recorder**: scsynth
records with DiskOut (`biome_record2`, placed after the input meter so it hears the
line input after the input gain; the demo script uses the mix, after the effects).
Steps: `/b_alloc` buffer 99 (262144 frames, 2 channels; below the sample bank's
100-899), `/b_write` header "wav" "int24" with leave-open and an `/s_new` of the
recorder as its completion message; to stop, `/n_free`, `/b_close`, `/b_free`. The
`/b_close` done reply (engine `sample_events`) means the file is complete; then the
library looks again. A failed `/b_write` stops the take and says why. Limits: 30
minutes a take, 500 MB free to start, stops below 250 MB. **Importer**: copies WAV and
AIFF files (header-checked with BIOME's reader, AD-31) with `shutil.copy2` into
`Imported/` on a worker thread that touches nothing else; the result goes back through
`poll()`. The GUI thread only opens the file picker (`QFileDialog.getOpenFileNames`)
or takes the dropped paths, and sends `samples_import`. The Launch Control Record
button is a shared action (`global.json`, CC 118 in the LCX3 profile), dim until
recording. *Why:* the audio server writes the file in real time without audio in
Python (CLAUDE.md); recordings and imports are the only places BIOME writes into the
sample folder, each in its own subfolder, so Roy's own files are never changed.

**Addendum, 2026-12-03 (0.3.5): rename and delete.** Roy asked to rename and delete
sounds, for all of his own sounds (his choice). `FileEditor` (in `recorder.py`) renames
within the same folder (extension kept, never overwriting) or moves the file to the
Trash through `biome/hal/trash.py`: macOS asks Finder (`osascript`, Finder `delete`,
the path passed as an `on run argv` argument), others follow the freedesktop.org Trash
specification 1.0. BIOME never erases a sound. Runs on a worker thread; the control
thread refuses demo sounds and a recording still being written, and fades the sound
out first if it is playing.

### AD-35 MYCELIUM movement. Adopted 2026-12-03 (SG-A).
`Ecosystem._move` (ecosystem.py): each step a grown, unfrozen, non-seedling organism
starts a move with probability MOVE_PER_S x movement² x dt to a free neighbouring
square (weighted towards fewer neighbours). While gliding, `origin` and `dest` are set:
`cell` stays the origin (pitch, neighbours, reactions), `at()` reports the destination
as taken, and `x`/`y` ease between them over MOVE_S (3 s); `home` (the destination) is
what presets save. The Movement parameter replaces Key on the Launch Control (Roy);
Shift (instrument action `shift`) turns track left/right into key steps. *Why:* the
plan agreed with Roy (Claude Doc, 2026-12-02); moving only between whole squares keeps
pitches in the scale and the field readable on the Launchpad.

### AD-36 MYCELIUM contest. Adopted 2026-12-04 (SG-B).
`Ecosystem._contest`: for each pair from `relations()` (grown neighbours of different
species), with probability CONTEST_PER_S x contest x dt, both roll `randint(1, 20)` plus
`round(3 x energy)`; the loser's `species` becomes the winner's at once (it reacts and
spreads as its new kind) and `was` keeps the old one for CONVERT_S (15 s) so the
picture and LEDs can blend. `SpeciesVoices` notices a species change and crossfades:
the old synth is released over CROSSFADE_S (8 s) into the bounded releasing pool, the
new one starts with that attack. MAX_CONVERTING = 4. Movement and Contest each have an
Off/On parameter (Roy). *Why:* Roy's own design (2026-12-02) with the defaults he
approved in the plan; the simulation results are in DEVELOPMENT.md. **Revised
2026-12-04 (0.3.10, Roy): group fights.** For each free organism touching another
species, with probability CONTEST_PER_S x contest x dt / 2, it and its free neighbours
fight: one side per species, each rolling d20 + round(3 x mean energy) + ALLY_BONUS (3)
x (members - 1); a tie at the top does nothing, the lowest side's members that touch a
winner convert. `Ecosystem.results` lists each fight for MYCELIUM's readout.

### AD-37 Audio devices and the output chooser. Adopted 2026-12-04 (AO-A).
`biome/hal/audio_devices.py` asks macOS for its audio devices and its default input and
output through Core Audio (`AudioObjectGetPropertyDataSize` / `AudioObjectGetPropertyData`
from CoreAudio.framework, called with ctypes from the standard library: no new
dependency). Elsewhere it returns nothing and BIOME behaves as before. The control
thread polls every 2 s (`ControlLoop._follow_devices`). Following the Mac's setting
(the default, `audio.output_device` null): when the Mac's default output or input
changes, only `scsynth` is stopped (0.3 s fade) and started again with the usual
restart path; instruments, presets and the window carry on. Choosing an output on the
System page saves it in the user settings and starts `scsynth` with `-H <Mac's default
input> <chosen output>`; if the chosen device is missing, BIOME falls back to the Mac's
setting and says so. scsynth always gets both names: checked on Roy's MacBook on
2026-12-04, two names open separate devices (and the two halves of a USB interface that
share one name), while one name is used for input too and fails on a device that cannot
record. *Why:* Roy, 2026-12-04: the Mac mini kept playing through the monitor's speaker
after he chose headphones, because `scsynth` keeps the device it opened at start.

### AD-38 Shared navigation. Adopted 2026-12-04 (NAV-A).
`biome/core/navigation.py` holds the one "where am I": the open page (None = playing,
"instruments", "samples", "presets", "system"), the cursor and the page OK reopens.
`PlaySession` owns it and changes it only on the control thread, from controller actions
(`nav_left`/`right`/`up`/`down`, `ok`, `back`, `page_*`, all in `global.json`, so an
instrument file cannot reuse those buttons) or from the screen's `page` command. The
snapshot carries `page`, a `page_serial` that counts every change (so the window never
misses a quick open-and-close) and `nav_cursor`. The window shows a tapped page at once
and otherwise follows the snapshot. The Instruments page replaces the Stage 1 selector
(the old `selector` action still works); in NAV-A only it has a pad version, Samples and
Presets open on the screen while the pads keep playing (their pad pages are NAV-D and
NAV-C). *Why:* Roy's controller-first goal; plan and the seven defaults he approved in
`/mnt/project-files/overnight/controller-navigation-proposal.md`.

### AD-39 Strip slots: controls that follow a setting. Adopted 2026-12-04 (SG-C).
An instrument may give mapping parameters a meaning that changes: `Instrument.resolve(pid,
touched)` turns the mapping's id into the real parameter at the moment a knob or fader
moves (default: unchanged), `default_resolve` does the same with default settings for
checking mapping files, `control_colour` sets an encoder's light, and `intercept_shared`
lets a held modifier borrow a shared button. MYCELIUM's mapping names
`mycelium.strip_N.top/tone/octave/level` and the actions `species_N`, `fade_N`,
`seed_N`; the parameters `mycelium.strip_1` to `_5` (saved in presets) say which
species each strip plays. Setting one to a species another strip has swaps the two, so
the five stay different (a preset recall setting them in order lands exactly). Faders
must pick up a moved strip's new parameter (soft takeover keys include the parameter).
*Why:* the second-growth plan Roy approved ("strip slots chosen per preset"), so the
sound-file species (SG-D, SG-E) can take a strip without a new mapping file.

### AD-40 Sound-file species: instruments choose sounds. Adopted 2026-12-04 (SG-D).
An instrument may name sample slots (`Instrument.sample_slots`, e.g. MYCELIUM's
`{"spore": "Spore cloud"}`). The control thread gives the session the sample bank and
library (`session.sample_bank`, `session.sample_library`); the instrument acquires its
sound from the bank itself (Spore: mono, loaded whole, at most 2 minutes, so grains can
read anywhere) and plays nothing of it until the bank says it is ready. The command
`use_sample` (slot, path under the sample folder) sets a slot; the snapshot's
`sample_slots` shows (slot, label, chosen path). Presets save a `"samples"` section
({slot: path}); recalling a preset without one, or Defaults, picks the instrument's
default (Spore: the demo sound `Bloom chord.wav`). After a change the old sound is freed
3 s later, once its grains have faded. Sounds are named by path under the sample folder,
so a preset still works after the folder moves; a missing sound is explained once and
the species stays silent. The engine accepts `buf` only in BIOME's sample buffer range
(100-899). *Why:* the second-growth plan Roy approved (SG-D: Spore cloud, the first
sound-file species; saving a chosen sample in a preset moved here from SL-D).
*SG-D2 (Roy, 2026-12-04):* every MYCELIUM species has a slot (named by the species id,
`mycelium_grains.GrainSound`) and a Sound switch (`mycelium.grains_<species>`, Synth or
Grains); a species in Grains plays the grain SynthDef on its own sample, loaded only
while it plays grains and freed after the fade when switched back. Presets from SG-D,
with only a "spore" sound, give the other species their demo sounds. The snapshot's
`sample_focus` names the slot the Samples page's "Use for" button chooses for (the
species of the strip touched last, or the species chosen to plant).

*Follow-up (0.3.16):* the Launch Control XL 3 keeps Shift + rotate for its own "touch"
display (programmer's reference, display config bit 5), so BIOME latches the second
knob layer on a short tap of Shift instead; synth voices' second layer (width, fade,
detune) uses only controls their SynthDefs already have.

*SG-E:* Wanderer and Resonator (`SAMPLE_SPECIES`) are species whose own voices read
their sound (GrainBuf travelling through it; Klank struck by PlayBuf slices), so they
load it in Synth mode too, and Wanderer accepts recordings up to 5 minutes (loaded
whole, mono: about 58 MB at 48 kHz). Eight species in all; mutation and contests can
produce any of them.

### AD-41 Controls page tabs. Adopted 2026-12-04.
`Instrument.control_groups()` returns ((label, colour, parameter ids), ...); the
snapshot carries it and the window shows one group at a time under a row of tab
buttons, in two columns, remembering the tab per instrument. The groups may change
with the instrument's state (MYCELIUM shows grain controls only on a species in grain
mode); the window re-places its bars when they do. No groups: one page, as before.
*Why:* Roy found the Controls page "very messy and hard to navigate" and asked for tabs.

### AD-56 Climate: leans on settings, not overwritten settings. Adopted 2026-12-25 (Living Ecosystems Stage A, 0.11.0a1).
Four shared parameters (`climate.energy`, `.density`, `.stability`, `.rate`, -1 to +1, 0 = neutral; shared and in no preset or scene yet) are read by `biome/core/climate.py` on the control thread (AD-3), about 20 times a second from `PlaySession.tick`. For each playing instrument it computes a small lean per setting (a table of responses per instrument, capped at 0.35 of the range) and puts it in that instrument's own `ParameterRegistry` (`set_lean`). `ParameterRegistry.value()`, which every instrument already reads, returns the setting plus the lean inside its range; `Parameter.value` (screens, presets, scenes) stays the player's own. An instrument is told through `parameter_changed` only when a lean moves by 2%. Each instrument follows at its own pace (60 s MYCELIUM to 12 s RESONANCE). No audio and no new dependency. *Why:* no change to any instrument's sound code, neutral means identical values, and it survives presets and scenes. *Rejected:* writing the dials into the settings (would break presets and the player's knob positions). Connections and Weather (later stages) will add their nudges at the same place.
*Stage B (0.11.1a1, 0.11.2a1):* all five instruments have a response table; `WHEN_ON` leans a setting only while the player has it above its minimum, `UP_ONLY` never lowers PRISM's smooth times, and an instrument with `climate_silent` (PRISM) is not told. Density fades out between 50% and 60% DSP. Scenes carry `climate`. The Climate page is `nav.page == "climate"`, reached from a pad after the last instrument on the Instruments page (so a ninth instrument would remove the pad: `has_climate_pad`); a pad held on it can push a dial temporarily (`_climate_push`, added only to what the Climate object is aimed at, never to the stored dial).

### AD-57 Signals and relationships. Adopted 2026-12-25 (Living Ecosystems Stage C1, 0.11.3a1).
`biome/core/signals.py`: instruments tell the session what they are doing by `host.signals.emit(kind, source, **data)` (a short board, at most 32 waiting, dropped after 1.5 s). `Relationships.step` runs in the session tick (control thread, AD-3) and hands each event to every relationship whose Strength (`connect.<id>`, shared, 0 = off by default) is above 0 and while the master switch `connect.master` is On. Shared rules in one place: token-bucket rate limit per relationship, at most two hops (an event caused by a relationship has `hops` 1 and is never turned into more than two links), rest above 55% DSP, nothing for an instrument that is not playing or is muted. Instruments never touch each other: a relationship calls the destination's own public method (`strike` with `hops` > 0, which is not recorded, selected or counted as a hand's strike). No audio is routed and no new dependency. First relationship: Struck (ORBITAL collision to RESONANCE strike, same pad coordinates). *Why:* the proposal's rule that connections are bounded behaviours, not a modulation matrix; all limits are enforced by the runner, so a new relationship cannot forget them.
*Stage C2 (0.11.4a1):* a relationship can also be a slow level instead of events. Instruments publish `signals.set_level(source, name, value)`; Shelter reads MYCELIUM's `vitality` and returns a local climate lean for ORBITAL that `Climate.step(local=...)` adds after the instrument's own following (so it needs no new setting-writing path). Strength may be negative: positive is symbiosis, negative competition.
*Stage C3 (0.11.5a1):* Remembering is a relationship that moves a level, not an engine message per event: RESONANCE's hand strikes (`strike` events, hops 0, not replays) open a 1.5 to 3 s window (at most one in 8 s) in which SEDIMENT's memory records at the player's `sediment.memory_in`; outside it, with Strength up, it records at up to 85% less. It only calls `engine.memory_set(node, {"rec": ...})` (smoothed by the synth's 0.2 s Lag) and restores the player's value whenever it rests; its `step` runs every session tick, not only on events. It needs SEDIMENT's source to be RESONANCE's lane bus (`Remembering.listening`).

*Stage C3, replay (0.11.6a1):* `Remembering` can also ask SEDIMENT for a fragment (`Sediment.play_fragment`): a short granular voice (`biome_sed_layer`, normal speed) from a random place in the memory, outside the four layers and their selection, at most two at once, ended by `Sediment._end_fragments`. It shares Remembering's rate limit and rests. Setting `connect.replay`.

### AD-58 Weather is an offset on the climate dials. Adopted 2026-12-27 (Living Ecosystems Stage D, 0.12.0a1).
`biome/core/weather.py`: `Weather` holds up to a few layers (one per weather asked for, the old ones receding) with a swell, hold and recede curve, and returns an offset to (Energy, Density, Stability, Rate). `PlaySession._tick_climate` adds it to the dial targets before `Climate.step`, so instruments follow it through their own response times and nothing instrument-specific is needed. The player's own dial settings are never changed. The choice is the stepped setting `weather.now` (0 Clear, 1 to 4 the weathers), so the System page, the iPad, the Launchpad pads and scenes' recall all use one path; `Weather.finished` puts it back to 0 when a weather has passed. It rests above BUSY_DSP and never reads or changes the relationships. Autonomous weather (D2) is a later build.

### AD-55 The visualiser is a separate read-only program. Adopted 2026-12-19 (VIS-A, 0.10.41a1).
`biome/visualiser/` is a separate program (`python -m biome.visualiser`). Since 0.10.41a1 (Roy asked for a button) BIOME may start it, but only on a tap of Show visuals (System page or iPad), never by itself: `launcher.py` uses a non-blocking `Popen`, refuses above 50% DSP, rate-limits, stops only a process it verified is the visualiser, and ends its own child on exit. Before that it was started by hand only. It signs in to
the phone page (AD-42) and polls `/state`; it sends no commands and has no access to the audio server,
MIDI or the control thread. A crash or a stop of it cannot touch the sound, and BIOME runs the same
without it. It gives way to the sound: nice 19, a frame cap, a lower rate around scene changes, and it
quits when BIOME's average DSP stays above 60% for 5 s or the feed stops (`guard.py`). No new dependency.
Since 0.10.51a1 the control thread also builds `Snapshot.mix_visual` (every playing instrument's `visual_state()`, at most 5 a second, skipped while a control pass is over 150 ms); the phone page's `/state` exposes it filtered, so the visualiser can draw one combined picture. It is read only.
*Why:* DESIGN_SPEC R14 and Roy's OK for a first experiment; the feasibility review is
/mnt/project-files/visualiser/visualiser-feasibility.md. The contract is today's `/state` JSON; a
versioned events feed would be added only if Roy wants more than this.

### AD-54 Scenes. Adopted 2026-12-10 (GIG-B).
A scene is settings, not state: the two instruments' parameter values, sounds and the
background level (`biome/core/scenes.py`; master volume, Mute and `not_in_presets` are
never in one). Recall is a small state machine on the control thread (`ScenePlayer`):
the shortest list of the session's own role changes (`Session.select` with and without
`keep`, `stop_bed`), found by a breadth-first search over (front, background) pairs and
run one per control pass, each waiting for the last fade; then the front's values go
through `Session.apply_values` over the Swap fade, the background's through a glide in
the player (its registry is not the session's), and `bed.level` through the session's
own glide list. No new audio path: everything uses messages the instruments already
handle. `scenes.json` sits beside the settings and is replaced atomically. Launchpad
buttons are shared actions (`scene_1`-`scene_6`) so they work on every instrument.
GIG-C: a scene also stores each instrument's `save_state()` (plain JSON, at most 200 KB;
instruments without living state return {}), always, and brings it back with
`restore_state()` only when the System-page switch "Scenes keep what's alive" is on
(0.7.0a5: one global switch, setting `scenes.keep_alive`, default off; the per-scene
`keep_alive` field is legacy and ignored). SEDIMENT's memory is audio and is not part of
it. The swap is faded: an instrument that stays in its role has its lane dipped to 0
over half the Swap fade, its state replaced while quiet, and the lane raised again over
the other half (engine `set_lane_amp` lag; no audio in Python).

GIG-C bleed (0.7.0a6): `PlaySession.blend_to(front, bed, fade)` leaves the playing
instruments sounding in `_blend_out` (their Seat gets a frozen copy of the parameters, their
lanes fade to 0 over the Swap fade, `update()` keeps running, released afterwards) and starts
new instances on free lanes that fade in. The engine has 4 lanes. Only classes with
`can_blend = True` (MYCELIUM, ORBITAL; not SEDIMENT, whose memory buffers are single) run
twice. Fallback when not possible: the 0.7.0a5 dip. All audio stays in scsynth.

### AD-53 Master recording. Adopted 2026-12-10 (GIG-A).
BIOME's own output is recorded by the same DiskOut path as line-in recording (AD-34):
`AudioEngine.record_start(..., source="master")` adds `biome_record2` directly after
the master synth and reads hardware output bus 0, so the file holds the safety chain's
result (limiter, ceiling, volume, Mute) and no audio passes through Python. A second
`Recorder` instance on the control thread owns it (buffer 96, folder
`recordings.folder`, default `~/Music/BIOME/recordings`, 2-hour limit, 500 MB free-disk
guard). The file is closed by /b_close as for line in; a server restart ends the take
and says so.

### AD-52 ORBITAL's notes (OR-B). Adopted 2026-12-06.
Events are found inside the fixed physics step (AD-50), queued, and turned into notes
once per control-loop pass under a density limit: a token budget refilled at Global
activity notes a second, 120 ms between one object's notes, and at most 16 notes still
ringing (by their decay times). Each family has its own one-shot SynthDef
(`biome_orb_bell/pluck/glass/low`; freq, amp at most 0.25, pan, bright, decay at most
8 s) that frees itself. Quantise does not delay in Python: `AudioEngine.synth_on`
takes `at` (0-2 s), added to the timestamped bundle's latency, so scsynth starts the
note exactly on the sixteenth (the grid is counted from the control clock).
*Rejected:* a SuperCollider-side clock for ORBITAL (the events come from Python's
physics anyway); note-per-pad-crossing ("regions", left until after 0.6.0 by Roy's
agreed defaults).
*OR-D addition (2026-12-07):* a family whose Sound is Sample plays
`biome_orb_sample` instead (PlayBuf of a mono buffer from the sample bank, rate 0.25-4
so the family's first note plays it as recorded, a struck envelope, a low-pass opened
by bright; one-shot like the others and in `ONE_SHOT_SYNTHS`). Its sound is a
`GrainSound` (MYCELIUM's loader, at most 60 s, freed after a change once old notes
have faded); until it is loaded, or if it cannot be, the family's synth plays.
Diffusion's soft clusters are extra copies of the same one-shot note (up to two, later
by up to 0.12 s, a few cents apart, softer), counted against the 16 ringing notes.

### AD-51 Living alongside other apps, and smooth swaps. Adopted 2026-12-06 (0.6.0a4).
From the coexistence review (Roy approved its Safeguards milestone) so BIOME can share
the Mac mini with another performance app and a future launcher: (1) a status file
`~/BIOME/run/biome.status` (JSON: state starting/ready/problem/stopping, pid,
version, audio, controllers, web port, last error), written atomically from the main
thread when the snapshot changes and removed on a clean exit; (2) every controller LED
set on connect (`Driver.all_led_indices()`, using only the documented LED messages),
so lights left by another app go out; (3) `biome/engine/watchdog.py`, a plain script
started beside each scsynth, which stops that scsynth by PID (TERM, then KILL after
2 s) when it is re-parented because BIOME vanished, and ends when scsynth ends;
(4) BIOME's own rotating log (`~/BIOME/logs/biome.log`, stdout and stderr teed) and
`faulthandler` into `crash.log`; (5) `updates.enabled` (false with `--no-update` or
`--gig-mode on`) turns off the start-up check and the update buttons; (6) the mini's
`biomectl.sh` finds scsynth by BIOME's port, never by name alone. Folders in
`runtime` (config). Rules kept: no BIOME auto-start or LaunchAgent unless Roy turns it on (amended 2026-12-19, 0.10.16a1: an optional agent in `deploy/macmini/`, off by default, `macmini.sh autostart on|off`; a shared launcher, if one is ever built, replaces it); any MIDI output
(clock, Digitone) off by default and per port; SIGTERM stays the stop command.
Smooth swaps (Roy, 2026-12-06): `bed.fade` (Swap fade, 0.5-20 s, default 8, shared)
is the lag of `biome_lane` and the glide of `biome_fx` while the front and background
instruments change roles; other level and effect changes keep their short times.
*Rejected:* a separate watchdog daemon or LaunchAgent (another supervisor); killing
every scsynth.

### AD-50 ORBITAL's physics on the control thread. Adopted 2026-12-06 (OR-A).

ORBITAL moves its objects in `update()` on the control thread (AD-3), in fixed steps of
1/240 s whatever the loop rate, never catching up more than 0.1 s after a stall, so the
motion is the same on the mini and the MacBook. Up to 8 objects, so the cost is tiny.
Sound stays in scsynth: one `biome_orb_hum` per object, started on placing, released on
removal, and updated at most 15 times a second with only the values that changed by
more than 1%. Coordinates are in pad units (0 to 8, y down like the pads' rows), so
the lights, the picture and the physics share one space.

### AD-49 Two instruments at once: the background bed (BG-A). Adopted 2026-12-05.
One instrument plays in front (pads, knobs, lights, screen) and at most one more keeps
playing in the background with the parameters it had. Each instrument gets a `Seat`
(`biome/core/session.py`) as its host: its own parameter registry, mapping and audio
lane, everything else the session's. Each lane is a stereo bus (after the resample
bus); `biome_lane` at the head of the output group mixes it into the mix bus at the
lane's level (smoothed 0.5 s), before the shared effects, the recorder and the master
safety stage. The instrument sees the engine through `LaneEngine`, a view whose only
difference is `mix_bus`, so no instrument code changed. Three lanes: front, background,
and one fading out. The front lane plays at 1, the background at the shared
"Background level" (`bed.level`, -6 dB, System page or Shift + fader 8). If the
server's average load stays above 85% for 5 s, the background fades out. Effects
follow the front instrument's settings. *Why:* Roy, 2026-12-05, wants a MYCELIUM seed
bed under SEDIMENT; spec §5.8 names this as a later step, and he approved the plan
("go ahead as described and suggested"). *Rejected:* moving each synth's output when an
instrument changes role (many messages, and synths already started would be missed);
any number of instruments (CPU on the Mac mini and the Pi).
*Later (R13, Roy 2026-12-06: at least three at once, ideally all):* the design already
allows it. The engine's lane count (`LANES`) is one constant and each `Seat` is
independent, so more background instruments means a list of seats in the session
instead of one `_bed` slot, one level each (`bed.level` becomes per seat), and the load
guard fading the newest first. Rules until then, so nothing blocks it: instruments use
only their own host and lane (never the session's front or bed directly), and anything
that reads "the other instrument" (SEDIMENT's Memory source, `other_bus`) must be able
to become "the others" (a sum bus) later. ORBITAL follows these rules.

### AD-48 Trimming a sound (SP-C). Adopted 2026-12-05.
`biome/core/trim.py`. A worker thread reads a WAV or AIFF file's loudness as 64 boxes
(16 short stretches per box, never the whole file) and hands it back through a queue.
The control thread's `Trimmer` loads the sound whole into the sample bank (up to 5
minutes), loops the region with `biome_trim_loop1/2` (Phasor and BufRd between `start`
and `end` frames, which may change while it plays; 5 ms fades at each edge; mix bus, so
through master and safety), and saves with the server's /b_write (start frame, frame
count; int24, or float for float files) into `<sample folder>/Trimmed`. Python never
handles the audio. The finished file takes the slot; the original is not changed.
Buttons that mean something else on the Samples page are listed in global.json's
`sample_page` section (Fixed Length = `trim`), not in code. *Why:* Roy, 2026-12-05,
asked to adjust start and end on a timeline of boxes while it loops. *Rejected:* writing
the file in Python (it would need a decoder and encoder for every format the server
already reads and writes).

### AD-47 The sample grid (SP-A). Adopted 2026-12-05.
`biome/core/sample_grid.py` (`SampleGrid`) holds 64 slots, each a path under a sample
folder plus a colour (one of 16), in `sample-grid.json` beside the user settings
(`BIOME_SAMPLE_GRID` overrides it). The files themselves are not moved; presets still
name sounds by file. The control thread owns the grid; the first time (no file) it fills
it from the library once the first scan is in. The Samples page is a pad page: while it
is open the session sends pad presses to the grid (select, play or stop through the
audition) and draws the slot colours, and the instrument keeps sounding. The navigation's
`sample` is the selected slot (0-63) and the arrows move it on the 8x8 grid; Shift + ◄ ►
choose the "Use for" voice. The snapshot carries `sample_grid` (SlotView per slot) and
`nav_slot`, and the screen draws the same grid. *Why:* Roy, 2026-12-05: the list was "a
mess to look at and not helpful for navigation". *Rejected:* moving files into numbered
folders (it would break presets and other tools that use the files).
*SP-B addendum (2026-12-05):* on the Samples page the session tracks Shift and Clear
itself and does not pass their presses to the instrument. Shift + pad and Clear + pad
call the control thread's `slot_action(kind, slot)` ("record", "record_stop", "delete");
a slot that holds a sound first sets `slot_confirm`, which Session (OK) carries out and
Note (Back) cancels. Recording uses the existing Recorder (line in, AD-34); the control
thread remembers which slot it records into and places the finished file there.
Imports start at the selected slot and fill only empty slots. The web state carries the
64 tiles (`grid`, `grid_sel`); the iPad tiles use the existing `audition` and
`use_sample` commands, so the page gained no new command.
*SP-B2 (0.5.0b6):* Roy asked for no holding. On the Samples page the shared Record
action goes to the grid: `slot_arm` (first press; the pads show the engine's input
peak as an 8-row meter), then `slot_action("record")`, then `"record_stop"`. Clear
sets `slot_confirm` for the selected slot and a second Clear (or Session) deletes.
Shift + pad and Clear + pad were removed.

### AD-46 SEDIMENT's memory and map. Adopted 2026-12-04 (SD-A).
One stereo buffer (number 98, below the recorder's 99 and the sample bank) holds 120 s of
the input bus. `biome_sed_memory` writes it with Phasor and BufWr, placed after the input
stage, so it records what BIOME hears after the input gain. It starts as the completion
message of /b_alloc. Four times a second it reports its write position, the peak since
the last report and a brightness ratio (energy above 2.5 kHz over all). The engine
queues these (`memory_events`). Sediment keeps the last 120 s of reports and groups them
into the 64 pads (row = 1/8 of Memory length, newest at the top right). Pad brightness
is on a decibel scale from -54 to -6 dB, and colour runs from earth to ochre by
brightness. Python never touches audio. Playing (SD-B) will read the same buffer by
frame position. The input is chosen like the output (AD-37): `audio.input_device`, the
System page's "Sound in", and `-H <input> <output>`. An input not chosen follows the
Mac's default, which BIOME follows when it changes. *Why:* Roy agreed the plan on
2026-12-04 and asked to choose "between umc22 external interface or the Mac mini line in".
*SD-B addendum (2026-12-05):* the memory is two mono buffers, 98 (left) and 97 (right),
because SuperCollider's GrainBuf reads only mono buffers. `biome_sed_layer` plays one
layer: two GrainBuf readers (left and right) moving through a span of the memory with a
Phasor, panned together with Balance2, with an asr envelope that frees the synth. Python
works out the start from the newest reported frame, sends it once, and then only
changes speed, size, scatter, density and level. At most four layers (bounded voices),
each with an amp of at most 0.12 (a test tone peaked at about 0.1), and all go through
the safety synth.
*SD-D addendum (2026-12-05):* each layer also writes to a private resample bus (the bus
after the input bus); `biome_sed_memory`, which runs later in the same block (output
group), reads it with In.ar (silence when no layer wrote it), adds it times Resample
(at most 0.7) to the input, turns the input down a little while the layers are loud,
and writes the sum through a Limiter at 0.9. The layer synth's shaping (erode, tone,
width, move, drift, sat, diffuse) is all inside scsynth; Python sends erode as Erosion
x age / Memory length and refreshes it once a second while a layer plays. The Launch
Control's second knob layer uses `resolve` as in MYCELIUM.
*SD-C addendum (2026-12-05):* fossils are pairs of mono buffers 80-95 (fossil n: 80 + 2n
left, 81 + 2n right). `AudioEngine.fossil_keep` sends /b_alloc, then /b_gen "copy" from
the memory (two copies across the wrap point), then /b_write of each half (24-bit WAV)
to a temporary folder. These run in the order sent on the server's own thread, and
their replies go to `fossil_events`, not the sample bank. When both halves are written,
a worker thread (`sediment_fossils.Joiner`) joins them into one stereo WAV in
`<sample folder>/Fossils` with Python's `wave` module and the library rescans. Presets
store fossils like chosen sounds (`sample_choices`: `fossil_N` to a library path), so
no preset format change was needed. Fossils play through the same `biome_sed_layer`
(new `dir` argument for Reverse) and share the four layers, so at most four layers
sound. Loops between two pads re-send start and span to the playing layer. Hold still
stops the map and adds the time since to each press. *Why:* the agreed plan (R9).
*Rejected:* a stereo fossil buffer written directly (GrainBuf reads mono buffers only),
and storing sound inside preset files (they stay small text files).

### AD-45 Updates from GitHub on the Mac mini (UPD-A). Adopted 2026-12-04.
`biome/hal/updates.py` (`Updater`) uses GitHub's REST API over HTTPS with Python's own
`urllib` (no new dependency, no git on the mini). It reads the newest commit on
`updates.branch` (`config/defaults.json`), its version and the compare status, then
downloads the commit's tarball into a new `~/BIOME/releases/` folder, writes
DEPLOYED.txt and runs the mini's `install_release.sh`. This is the same layout and
preparation as `macmini.sh deploy`. Restarting hands over to a small shell helper
started in its own session (it survives BIOME stopping). The helper calls
`biomectl.sh use`, waits for `run/update-ok` (written by the new BIOME once its window
has been open 5 s), and otherwise switches back and starts the old release. It works
only when BIOME runs from `<home>/releases` next to `<home>/bin/biomectl.sh`. Elsewhere
the buttons are hidden. Network and file work run on the updater's own thread. The
GUI polls its state, and nothing touches the control thread or the audio path.
Access: a fine-grained personal access token, this repository only, Contents
read-only. It is kept in the user settings folder (mode 600), entered with
`python -m biome --github-key`, and never stored in the code or a release. TLS uses
`/etc/ssl/cert.pem` when python.org Python has no certificates installed.
*Why:* Roy asked for an update button with a startup check (approved plan). *Rejected:*
an SSH deploy key (needs git, which the mini does not have: setup installs no Xcode
tools), and restarting without a confirm (it must never cut off playing).

### AD-44 Launchpad navigation follows the screen (NAV-B). Adopted 2026-12-04.
`Navigation` (biome/core/navigation.py) holds what the arrows move: `view` (picture or
controls), the field square `cell`, the Controls `tab`, `control` and `grab`, and the
Samples-page `sample`. Only the control thread changes it (AD-3). Each change bumps
`serial`. The snapshot carries `nav_view`, `nav_tab`, `nav_control`, `nav_grab` and
`nav_sample`, and the window follows them when `page_serial` changes. The window reports
its own view and tab changes back with the commands `nav_view` and `nav_tab`, so the
screen and the Launchpad never disagree. OK on the field sends the same touch as a tap on
the screen, so planting stays one code path. The button assignments are in
`config/controllers/mappings/global.json` only.
*Why:* Roy asked for the page buttons as toggles and the arrows to move "whatever main
object is selected", without a second set of rules for the screen.
*Calmer growth (same release):* `Mycelium.build_level()` rises from 0 to 1 over the
Build-up time. It scales spreading (a separate `spread_limit` in `ecosystem.step`, so
hand-planted organisms are never culled), movement, contests and the voices' rate.
Slow growth lengthens the fade-in (attack bounded at 30 s in the SynthDefs).

### AD-43 Each voice its own knobs. Adopted 2026-12-04 (0.4.2rc1, Roy's choice).
`CHARACTER` (mycelium_sound.py) lists each synth voice's own sound controls, all 0-1,
parameters `mycelium.<key>_<species>`, sent to its SynthDef as new arguments
(`SYNTH_ARG` renames `gate` to `gate_len` and `drift` to `wander`, which the SynthDefs
already use); `VOICE_KNOBS` (mycelium.py) says which six a strip's knobs are, on the two
layers. Width, Fade and Detune exist only where they are on a voice's knobs. Defaults
reproduce the earlier sound; new UGens: BHiPass (Mist air), CombC (Pluck echo, bounded
4 s), PulseCount and DelayN.kr (Pulse swing), DynKlank (Resonator metal; SuperCollider
help "DynKlank"). Gains are evened so the extremes stay near the default level.
*Why:* Roy: the shared Tone/Octave and Width/Fade/Detune knobs were "not the most
inspiring or useful choices". Tone and Octave stay on the Controls page.

### AD-42 Phone and iPad page. Adopted 2026-12-04 (WEB-A, 0.4.1rc1).
Roy asked for "the html interface that will let me see the visual feedback and control
settings etc from iPhone or iPad without relying on screen sharing". `biome/web/`
serves one page (`page.html`, plain HTML and JavaScript, no outside files) with
Python's own `http.server` (`ThreadingHTTPServer`, daemon threads), on port 8765 by
default. The page asks `/state` about 8 times a second for a JSON copy of the
snapshot (field, meters, presets, parameters with their tabs, `control_groups`, plus a
"Main" tab for the master volume) and posts to `/command`. The server passes only the
screen's own commands to `ControlThread.command()` (AD-3): set a parameter it knows,
mute, all off, a planted pad or Freeze, recall a listed preset, defaults, save and save
as new; choose a library sound for a species (`use_sample`) and play or stop a sound
(`audition`, `audition_stop`), each checked against the snapshot's slots and library.
The library list is sent separately (`/sounds`) only when its key in `/state` changes.
0.4.1rc2: the page fits the screen (no page scrolling; long lists scroll in their
panel). Never: input gain or dry monitoring (feedback risk, System page only), deleting
or renaming, files, settings, switching instruments, restarting audio. It draws the
field itself in a canvas, following `picture.py`.

Safety on the network: off until switched on (System page; remembered as
`web.enabled`). It answers only private, link-local and loopback addresses. A six-digit
access code (made once, kept in the user settings, shown on the System page, "New
access code" changes it) gives the phone a cookie made from it (HMAC), HttpOnly and
SameSite=Strict, so another web site on the phone cannot send commands; commands must
also be JSON. Five wrong codes from one device: a minute's wait. Plain HTTP: anyone on
the home network can read the traffic, acceptable for a home instrument (the code is
against accidental or casual use, not a determined attacker on Roy's own Wi-Fi).
Bars on the page move by how far the finger slides, as on the screen, never jumping to
the touched point (safer for the volume); commands are sent one at a time in order.
*Why:* no new dependency, nothing in the audio path, and a slow phone or a dropped
connection cannot hold up the control thread. *Rejected:* WebSockets (would need a
dependency or a hand-written protocol; polling at 8 Hz is light), a native app.

GIG-D (0.7.0a7): the page also draws ORBITAL from the snapshot's `visual` (space, sun,
bodies, trails, forces, locked, passes, flashes) and sends `touch` `throw` (four numbers in
pads), `force`, `clear`, `lock`, `duplicate` (True), plus `scene_save` (slot, optional name),
each checked in `WebRemote.command`; the control thread applies the same confirm rule as
the screen. Instrument switching stays off the page.

### AD-10 `biome/` package instead of the spec's `app/`. Adopted.
A named package can be run as `python -m biome` and imported by tests. The spec's
module list is trimmed (see DESIGN_SPEC.md R2).

## 4. Stack feasibility (desk check, 2026-12-01)

Checked against PyPI metadata and the supplied manuals. Nothing has been run on Roy's
Mac or on a Pi yet.

| Component | macOS (Apple Silicon) | Raspberry Pi OS ARM64 | Risk |
|-----------|----------------------|------------------------|------|
| SuperCollider `scsynth` | Official app bundle, CoreAudio | Debian packages; Linux build uses JACK | Medium on Pi (audio server choice) |
| `python-osc` 1.10 | Pure Python | Pure Python | Low |
| `mido` 1.3 | Pure Python | Pure Python | Low |
| `python-rtmidi` 1.5.8 | arm64 wheels, Python ≤ 3.12 | aarch64 wheels, Python ≤ 3.12 | Medium: no release since 2023 |
| `PySide6-Essentials` 6.12 | Needs macOS 14 or later (6.9 supports macOS 12) | Wheels need glibc 2.39, so Debian 13 based Pi OS | Medium |
| Launchpad X, LCXL 3 | Class-compliant USB MIDI | Class-compliant USB MIDI | Low; port names differ |

Conclusion: the stack is feasible. The main risks are on the Pi side and are deferred to
Stage 8, with mitigations recorded in HARDWARE.md.

## 5. Compatibility risks

**macOS**
- PySide6 version depends on Roy's macOS version (see table above).
- Audio input needs microphone permission for the app that launches BIOME (Terminal at
  first). Without it, input is silent rather than failing.
- If the interface is not running at 48 kHz, `scsynth` may fail to boot or mismatch.
  BIOME will report the device's rate clearly.
- A SuperCollider IDE session may already use port 57110. BIOME uses its own port.
- The Python bundled with Apple's command-line tools is too old; Python 3.12 is needed.

**Raspberry Pi (not researched in depth yet)**
- `scsynth` on Linux expects JACK. Raspberry Pi OS uses PipeWire, which can provide a
  JACK-compatible server, or JACK can drive the Pisound directly. Choose by benchmark.
- Raspberry Pi OS on Debian 13 ships Python 3.13, so Python 3.12 must be provided
  separately, or `python-rtmidi` built from source.
- Qt fullscreen and touch under the Pi's Wayland desktop need testing.
- GUI and `scsynth` share four CPU cores. `scsynth` needs real-time priority and the GUI
  frame rate must be capped.
- Avoid `sc3-plugins` unless clearly needed, to keep the Pi install simple.

## 6. Audio safety requirements mapping

| Requirement | Mechanism | Milestone |
|-------------|-----------|-----------|
| Master volume, conservative start | Lagged gain in safety synth, -18 dB default, range -60 to 0 dB, 1 s fade-in | 0B (done) |
| Emergency mute | 10 ms ramp to zero in `scsynth`; controller buttons (0D); GUI later | 0B (done), 0D (done), 0E |
| Output limiting, DC filtering | `Sanitize`, `LeakDC`, `Limiter`, final clip at -1 dBFS | 0B (done) |
| Graceful server start and stop | Process supervision, `/status` checks, stale server cleanup, fade-out on quit, Ctrl-C and window close handled; single instance (AD-19) | 0B (done), 0F (done) |
| Audio server crash | Detected each loop pass; silent restart with settings kept (AD-18) | 0F (done) |
| Load monitoring | `/status` once a second (DSP average and peak), late-message count, control-loop timing, shown in the window | 0F (done) |
| Missing audio device | Clear error with `scsynth`'s own messages, no crash | 0B (done) |
| Missing or unplugged controllers | Polling discovery, audio unaffected | 0C |
| Bounded voices and feedback | 8 held voices, 24 sounding in all (AD-20); per-instrument limits later; bounded gains in SynthDefs | 0D, 0F (test voice), Stage 1+ |
| No stuck notes | Unplugged Launchpad releases its voices; Ctrl-C releases all before fading out | 0D |
| No audio work on GUI thread | AD-3: the window only reads snapshots and queues requests; the control thread does all OSC and MIDI | 0E (done) |
| Mute reachable at all times | Large MUTE button and M key on screen, plus controller buttons | 0E (done) |

RESONANCE (0.8.0a1, RS-A): `biome/instruments/resonance.py` holds 16 objects (2 x 2 pad
blocks); each strike is one `biome_res_modal` synth (gated, frees itself, six modes by
DynKlank), at most one per object (a new strike releases the last) and 24 strikes a second.
Only the objects' energy (for the lights) runs in Python; no audio feedback paths. Coupling
between objects, when it arrives (RS-B), is control-side bounded energy hand-offs.

PRISM (0.9.0a1, PR-A): `biome/instruments/prism.py` runs ONE long-lived synth, `biome_prism`
(sc/synthdefs), for as long as the instrument is active; Python only sends changed values
(`_push`: levels, positions, source switches) and never touches audio. The SynthDef adds three
sources (`s_sample`: a looped mono buffer from the sample bank; `s_live`: the engine's input bus,
off at every start; `s_lens`: another lane's bus, wired in PR-D), splits them into eight bands
with Linkwitz-Riley crossovers (two LPF/HPF in series) and phase-aligns the bands with all-pass
filters so they sum flat (checked in a non-real-time render: sum within 0.2 dB in every band, each
band 24 dB/octave), applies level and position per band, limits the sum, and reports 16 envelope
levels 20 times a second on `/biome/prism` (engine `prism_levels`, read by the control thread
for the lights and the picture). Lane use: PRISM uses one lane like every instrument; as a lens
(PR-D) it will only read another lane's bus (no change to that lane's level), which keeps the coming
mixer stage simple. The synth is a single, fixed-cost chain whatever the settings.
PRISM PR-B (0.9.0a3): each band runs a ring buffer (LocalBuf, 262144 frames, about 1 MB, 8 of them
plus 8 FFT buffers: about 9 MB of the 64 MB real-time memory; with scsynth's default 8 MB the
buffers fail to allocate), a Warp1 reader (Stretch: reader lags a growing amount up to 3 s;
Pitch: freqScale), levelled to the sound it reads (RMS of the ring buffer at the same place), and
an FFT freezer (PV_MagFreeze then PV_Diffuser); the operation only chooses the mix, so the cost is fixed.
PRISM-G1 (0.10.2a1): the smooth Freeze is a separate SynthDef, `biome_prism_frz`, one per band, started paused with the band synths and run only while that band is on Freeze (smooth) and for its fade-out (Freeze time plus 0.7 s). It reads the band's input bus (InFeedback), adds its sound to the band's result bus, and writes its fade weight (0 to 1) to control bus `PRISM_FRZ_BUS + 8*slot + band` (100-123), which the band synth reads with In.kr to fade its own sound out. A paused Freeze synth would leave its last weight on the bus, so the instrument clears it (`prism_frz_clear`) when it pauses it, and `prism_release` clears all eight. Each has a 98304-frame LocalBuf (about 0.4 MB, 3 MB for eight), in the 64 MB real-time memory. No new library: Warp1, BufWr, Latch, LFNoise2, LPF. 0.10.2a2: a second, lite def from the same file (`biome_prism_frzl`: 4 overlaps, one mono read for both sides) is made lazily for the fifth and later simultaneous smooth Freezes (`FREEZE_FULL_MAX` 4); both write to the same weight bus. The band synth also takes `gentle` and `blendT` (wet share intensity^1.5 and a Lag of Blend time, or the old mix); a band synth stays awake blendT+0.5 s after its band returns to Original.
PRISM PR-C (0.9.0a4): each band also has a second FFT (PV_MagSmear), two mono Warp1 scatter readers
(Warp1 needs a buffer with as many channels as its numChannels, so stereo scatter is two readers), a
tempo-synced gate from one shared Phasor, and a feedback delay: one LocalIn(16)/LocalOut(16) pair
carries the eight stereo delayed signals (a synth has a single local bus space).

RESONANCE RS-B (0.8.0a2): coupling runs on the control thread as a bounded queue of
sympathetic strikes (4 hops, 0.2 s refractory per object, 16 a second, 32 queued), never as
audio feedback. Bowing and Freeze are synth parameters (`bow`, `hold`) set with `synth_set`
on each object's one node; Freeze stretches decay times 200 times and ends on release.

RESONANCE RS-C (0.8.0a3): two SynthDefs from one file (`biome_res_modal`, click strike;
`biome_res_modal_s`, a slice of a sample-bank buffer), chosen per strike. The engine passes
`in_bus` (the post-gain input bus) to both; `in_amt` > 0 adds the live input through a
high-pass filter and a limiter, so Live input reaches only objects that already ring.
`resonance.input` is kept off the phone page (feedback risk, like the System page's input
controls). The page draws the sculpture from `visual` (`nodes`, `colours`, `pulses`, ...)
and sends the same `touch` commands as the screen (`pad`, `material`, `damp`, `freeze`).

### AD-61 Musical memory is a silent scrapbook first. Adopted 2026-12-29 (0.12.40a1, Stage E1).
`Scrapbook` (core/scrapbook.py) keeps up to 200 small `Moment`s (climate dials, Tempo/Key/Scale, instruments playing, calm score, a `notes` dict left empty until E2) in RAM, written every 20 to 30 s by `Session._tick_scrapbook` on the control thread (AD-3) when `memory.on` is 1, something is playing, no scene change is going on and DSP is under 55%. It reads settings only: no OSC, no synths, no audio. When full it drops every other moment of the older half (older times thin out). Not saved: gone on restart (Roy's default). Replay (E2+) will go through each instrument's own note path, so no new synths. *Why summaries:* cheap, bounded, no disk.

### AD-62 Musical memory replay goes through the instrument's own voice. Adopted 2026-12-30 (0.12.50a1, Stage E2).
`core/replay.py` (pure choice and change of a memory, plus `Replayer`, the rare calm-only scheduler) is asked each tick by `Session._tick_scrapbook` and returns a `Plan`; `Mycelium.memory_echo` hands it to `Echoes` (instruments/mycelium_memory.py), which starts at most three `biome_myc_bloom` voices (lite or warm tier, existing SynthDef) a few seconds apart and releases them slowly. Echoes are not organisms, so the ecosystem, pads, presets and scenes never see them; released echoes are counted in `SpeciesVoices.releasing` so the tail limit still holds. Settle and scene recalls (`Session.clear_weather`), Off, deactivate, reset and engine restart end them. *Why not ghost organisms:* organisms spread, fight and change their neighbours' tone; an echo must change nothing. Control thread only (AD-3).

### AD-63 Every replaying instrument has the same four-method memory interface. Adopted 2026-12-31 (0.12.60a1, Stage E3).
`memory_notes()` (read only, what the scrapbook stores), `memory_playable()` (empty string, or why not), `memory_echo(notes, slow, strength)` and `memory_stop(seconds)` plus the `memory_active` property. `Session._tick_scrapbook` finds the instruments that have it (`MEMORY_IDS`), applies the global gates (scene change, DSP under 40%, weather, calm climate, nothing already sounding) and the per-instrument ones, and `Replayer` picks one ready instrument that has a remembered moment old enough. `core/replay.py` moves each instrument's note shape in scale steps (`move_note`). ORBITAL echoes are scheduled and sounded in `update` through the family synths within the existing note-voice budget; RESONANCE echoes are `strike(..., replay=True, memory=True)`, so they emit no signals and are not recorded. Not added: any new synth. *Why one interface:* E4 and later instruments (SEDIMENT, PRISM) add only these methods.

### AD-64 Scenes carry the scrapbook as plain data, restored only by choice. Adopted 2027-01-01 (0.12.70a1, Stage E4).
`capture` writes `Scene.memory` = `Scrapbook.export` (at most 60 moments thinned evenly, each with its age, JSON only); `ScenePlayer` calls `Scrapbook.restore` only when `memory.scenes` is On and the scene has memory, replacing the current scrapbook (moments re-dated by age, validated by `clean_moment`; damaged ones skipped). Old scenes have `memory == []` and leave the scrapbook alone. *Why a separate switch, not "keep what's alive":* Roy may want a scene's organisms without its history, and the setting is reversible. Control thread only (AD-3).

### AD-60 Autonomous weather only asks for a weather. Adopted 2026-12-28 (0.12.1a1).
`AutoWeather` (core/weather.py) never touches climate directly: it sets `weather.now` when calm (no scene change, DSP under the busy limit, no weather running), so every limit of AD-58 still applies. Settle and scene recalls reset its timer via `Session.clear_weather`. Control thread only (inside `_tick_climate`).

### AD-59 Stem recording. Adopted 2026-12-28 (0.12.20a1).
`biome_lane` (one per lane, before the shared effects) also writes its signal, before the lane level, mute and solo, to `stem_out`: the stem bus of the instrument playing on that lane (`AudioEngine.set_lane_stem`, set from `PlaySession._apply_lanes` for the front, background, extras and any fading or blending out). Five stereo stem buses (one per instrument id) sit after PRISM's buses, plus a spare bus nothing reads; until a take starts every lane points at the spare, so the sound is unchanged. `StemTake` (`biome/core/recorder.py`, control thread) starts one `Recorder(source="stem:<id>")` per instrument, each a `biome_stem_rec` (DiskOut plus a running-peak `SendReply`) placed after the effects synth, together with the master recorder, which writes `Master.wav` in the same take folder. Buffers 900-904 (131072 frames each; buffers are not in scsynth's real-time memory). At the end, stems whose peak stayed under -70 dBFS are deleted and `take.txt` is written. No audio passes through Python. *Why:* Roy, 2026-12-28, wants stems per instrument for rebalancing in a DAW. *Per instrument, not per lane,* because scenes move instruments between lanes and blends overlap two copies of one. *Dry:* the reverb and delay are one shared send chain, so stems are taken before it (an FX return stem is stage 2). *Rejected:* post-fader taps (live mixer moves would be baked in; optional later), recording per lane.
