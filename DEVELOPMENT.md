# DEVELOPMENT.md: BIOME development status

## Current milestone

**0C: MIDI input.** Complete. Both controllers tested on Roy's Mac on 2026-12-01; hot-plug,
exit to normal modes and the audio regression check remain for Roy (TESTING.md steps
8-10 and 12). Awaiting Roy's approval.
Next recommended milestone: **0D: Controller feedback and control path** (not yet
authorised).

Completed: 0A (repository and architecture) and 0B (audio engine, tested on Roy's Mac on
2026-12-01). All work so far is in PR #1.

## Completed in 0C

- Port discovery and hot-plug polling with name fragments from config
  (`biome/hal/midi.py`).
- Launchpad X driver: Programmer mode, pads (x, y), velocity, polyphonic pressure,
  top and side buttons; Live mode restored on exit (`biome/hal/controllers.py`).
- Launch Control XL 3 driver: DAW mode, relative encoders (signed steps), faders, button
  rows, side buttons, shift, mode reports; standalone mode restored on exit.
- Hardware-independent `ControlEvent` (`biome/hal/events.py`).
- Control numbering in `config/controllers/launchpad_x.json` and `launch_control_xl3.json`.
- Diagnostic monitor: `./run_mac.sh midi` (`biome/midi_monitor.py`), with `--all`,
  `--no-raw`, `--quiet-pressure`, `--debug`, `--show-clock`. MIDI clock, transport and
  active sensing are dropped in the MIDI layer unless asked for.
- The audio engine is unchanged.

## Test status for 0C

| Feature | Status |
|---------|--------|
| 18 MIDI unit tests: set-up and exit bytes against the manuals, pad grid corners, velocity, release, pressure, buttons, relative and absolute encoders, faders, shift, mode report, port pairing (macOS and Linux names), connect, unplug, replug, shutdown, no controllers, unknown devices, faulty message, MIDI unavailable | Tested (cloud), with a simulated MIDI system |
| All 0A/0B tests (25, one needs a real scsynth) still pass | Tested (cloud) |
| MIDI unavailable gives a clear message (no ALSA in the cloud) | Tested (cloud) |
| Launch Control XL 3: detection, DAW mode, every encoder, fader and button (Mode sends nothing, as documented) | **Tested (Mac)**, Roy, 2026-12-01 |
| Launchpad Pro MK3: detection, Programmer mode, pads, velocity, release, channel pressure | **Tested (Mac)**, Roy, 2026-12-01 (0.0.7) |
| Launchpad Pro MK3: every pad corner to corner, all 41 surrounding buttons (CC numbers now in the config) | **Tested (Mac)**, Roy, 2026-12-01 (0.0.8) |
| Launchpad Pro MK3 polyphonic (per-pad) pressure, after switching the device to Polyphonic | **Tested (Mac)**, Roy, 2026-12-01 |
| MIDI clock from the Pro hidden by default | **Tested (Mac)**, Roy, 2026-12-01 (0.0.8) |
| Hot-plug: both controllers disconnect and reconnect in their BIOME modes (0.0.10) | **Tested (Mac)**, Roy, 2026-12-01 |
| Ctrl-C exit to normal modes, `audio` regression | **Needs Roy's test** (TESTING.md, "MIDI input test on the Mac") |

0B on the Mac: tone, smooth changes, no clicks, mute, quit cleanup and unknown device
fallback all confirmed by Roy on 2026-12-01 (after the AD-13 sample-rate fix).

## Outstanding decisions for Roy

None. Spec revisions R1–R8 agreed on 2026-12-01.

## Known issues and limitations

- Roy's first 0C run (2026-12-01): his Launchpad is a Pro MK3, which BIOME did not yet
  know, so it was never set up. Fixed in 0.0.6. The Pro's surrounding buttons are named
  by position (0.0.9), not by their printed labels; musical roles are assigned later.
- The Launchpad Pro MK3 sends MIDI clock continuously. Since 0.0.8 BIOME ignores clock,
  transport and active sensing unless asked (`--show-clock`). Tempo sync, if wanted, is a
  later decision.
- Port names were inferred from the manuals and common macOS naming; Roy's port list
  will confirm them. If they differ, only the JSON files need changing.
- Hot-plug on macOS: with 0.0.9 Roy's replugged controllers were not noticed, because
  CoreMIDI only refreshes a program's port list while the program runs its CoreFoundation
  run loop. 0.0.10 runs that loop briefly before each port check (on the thread that
  first used MIDI, which must stay the control thread). Confirmed working by Roy with
  0.0.10 on 2026-12-01.
- The Launchpad's aftertouch setting may persist after BIOME exits (it is the same as
  the device's AFT setup page).
- Pressure messages are frequent; the monitor shows all of them unless
  `--quiet-pressure` is used. Rate handling belongs to 0D.
- With an unknown `--device` name, SuperCollider silently uses the system default
  devices, but BIOME's start-up line still names the requested device.
- On macOS, BIOME relies on the interface being set to 48 kHz in Audio MIDI Setup
  (AD-13).
- If BIOME is killed forcibly, `scsynth` keeps running until the next BIOME start shuts
  it down. Automatic crash recovery belongs to 0F.
- Pad-to-sound timing will include the fixed 30 ms event latency (AD-4), judged in 0D.
- `python-rtmidi` has had no release since 2023-11 and has no wheels for Python 3.13+.
- Raspberry Pi facts are desk-checked only.

## Plan for milestones 0B–0F

Each milestone builds code in its permanent package location, so Stage 1 extends it
rather than replacing it. Each ends with Roy's hands-on test and approval.

### 0B: Audio engine (implemented)
- Locate and launch `scsynth` with configured port, 48 kHz, buffer size, device and
  channels; wait for it to answer `/status`; shut it down cleanly; remove a stale BIOME
  server left by a crash. Clear messages for a missing app or audio device.
- OSC client (`python-osc`); simple node ID allocation.
- First SynthDefs: safety master (DC block, lagged gain, limiter, clip) and one sustained
  test voice with pitch, filter, amplitude and slow modulation, all smoothed. Input level
  meter reported back with `SendReply`.
- A small command-line audio check: start, tone on, change parameters, mute, quit.
- `sclang` script to compile SynthDefs; compiled files committed.
- **Roy tests:** hear the tone at a low level, smooth changes without clicks, mute acts
  immediately, input meter moves, no `scsynth` left after quitting.

### 0C: MIDI input (implemented)
- Port discovery by configurable name fragments; hot-plug polling.
- Launchpad X into Programmer mode with polyphonic aftertouch; Launch Control XL 3 into
  DAW mode with relative encoders. Both restored on exit.
- Raw MIDI converted to BIOME controller events (pad on, off, pressure; encoder delta;
  fader; button). A monitor command prints them.
- **Roy tests:** every control appears in the monitor; unplug and replug; start without
  controllers; controllers behave normally after quitting.

### 0D: Controller feedback and control path
- Minimal parameter registry (range, curve, smoothing) and JSON mapping for the test voice.
- Pad toggles the voice; encoders change pitch, filter, amplitude, modulation; faders use
  soft takeover.
- Launchpad RGB LEDs (batched, rate-limited), BIOME-driven pulse; Launch Control LEDs.
- **Roy tests:** the spec's Stage 0 controller criteria; LED state matches sound.

### 0E: Graphical interface
- PySide6 window: voice on/off, parameter sliders, level meters, engine and controller
  status, emergency mute. Finger-sized controls; windowed and fullscreen.
- GUI reads snapshots at up to 30 fps; never sends OSC itself.
- **Roy tests:** screen and controllers stay in step; dragging and resizing the window
  causes no audio glitches.

### 0F: Integration and stability
- One launch command; ordered startup and shutdown; detect and recover from a `scsynth`
  crash with output kept silent until safe.
- 30-minute soak test; GUI stress test; hot-plug during sound.
- Desk check of Raspberry Pi ARM64 dependency availability.
- **Roy tests:** the full Stage 0 acceptance list in DESIGN_SPEC.md §10.

## Milestone completion report (use at the end of every milestone)

Changes, relevant files, tests performed, tests for Roy, known issues, decisions,
DEVELOPMENT.md updated, commits made, next milestone recommended, then stop.
