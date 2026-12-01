# DEVELOPMENT.md: BIOME development status

## Current milestone

**0A: Repository and architecture.** Complete, awaiting Roy's approval.
Next recommended milestone: **0B: Audio engine** (not yet authorised).

## Completed in 0A

- Reviewed the permanent instructions and master specification.
- Architecture evaluated and documented (ARCHITECTURE.md), including stack feasibility
  and macOS and Raspberry Pi risks.
- AD-1 agreed with Roy: Python drives `scsynth` directly; `sclang` only compiles
  SynthDefs.
- Spec revisions R2–R7 proposed (DESIGN_SPEC.md revision log).
- Repository structure, configuration files, Mac scripts and environment check created.

Tested (cloud): 7 configuration unit tests pass; `python -m biome` and `--check` run;
script syntax checked; `update_mac.sh` refuses to run with local changes.
Not tested: the Mac scripts on a real Mac.

## Outstanding decisions for Roy

1. Approve or amend proposed spec revisions R2–R7 (DESIGN_SPEC.md).
2. Confirm your Mac's macOS version and chip, and which audio interface you'll use for
   0B. The macOS version decides the PySide6 release used in 0E.

## Known issues and limitations

- `python-rtmidi` has had no release since 2023-11 and has no wheels for Python 3.13+.
  BIOME pins Python 3.12. Watch for a new release or consider alternatives at 0C.
- The Launch Control XL 3 CC table is an image in its manual. Numbers will be confirmed
  from real messages in 0C.
- Raspberry Pi facts are desk-checked only.

## Plan for milestones 0B–0F

Each milestone builds code in its permanent package location, so Stage 1 extends it
rather than replacing it. Each ends with Roy's hands-on test and approval.

### 0B: Audio engine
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

### 0C: MIDI input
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
