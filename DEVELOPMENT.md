# DEVELOPMENT.md: BIOME development status

## Current milestone

**0B: Audio engine.** Implemented and tested on Roy's Mac, awaiting Roy's approval.
Next recommended milestone: **0C: MIDI input** (not yet authorised).

0A (repository and architecture) was completed on 2026-12-01; its PR is #1.

## Completed in 0B

- `scsynth` start-up and shutdown with stale-server cleanup and clear error messages
  (`biome/engine/server.py`).
- Python to SuperCollider OSC client with replies and timestamped bundles
  (`biome/engine/osc.py`).
- Audio engine: node tree, master volume, emergency mute, test voice, level meters
  (`biome/engine/engine.py`).
- SynthDefs: safety master, test voice, input meter (`sc/synthdefs/`), compiled with
  `sclang` 3.13 and committed.
- Audio device choice: system default, `--device`, or saved with `--save-device`.
- Interactive audio check: `./run_mac.sh audio` (`biome/audio_check.py`).

## Test status for 0B

| Feature | Status |
|---------|--------|
| Unit tests (22: config, settings, command line, OSC encoding, engine messages, clamping) | Tested (cloud) |
| Server start, `/status`, SynthDef loading, voice, parameter changes, mute, quit, no leftover process | Tested (cloud), real `scsynth` 3.13 on Linux with JACK's dummy driver |
| Stale server on BIOME's port is shut down before start | Tested (cloud) |
| Limiter: a +18 dB noise source with DC offset produced a peak of 0.890 against a 0.891 ceiling | Tested (cloud) |
| Mute: output fell to about -200 dB | Tested (cloud) |
| Audio server failing to start gives a clear message and exits cleanly | Tested (cloud), JACK not running |
| First Mac run (Roy, 2026-12-01) | **Failed**: `scsynth` could not set 48 kHz on the UMC22. Fixed in 0.0.3 (AD-13) |
| Sound through the UMC22 after the fix (Roy, 2026-12-01) | **Tested (Mac)**: tone heard, with `amp 0.5`, `vol 0` and monitors raised |
| Smooth changes, no clicks or crackles, mute, quit cleanup, TESTING.md steps 1–12 | **Tested (Mac)**, Roy, 2026-12-01 |
| Unknown device name (step 13) | **Tested (Mac)**: SuperCollider falls back to the system default devices and runs at 48 kHz; no crash | (TESTING.md, "Audio engine test on the Mac") |
| `setup_mac.sh`, `run_mac.sh` on macOS | **Needs Roy's test on the Mac** |

## Outstanding decisions for Roy

1. Approve or amend proposed spec revisions R2–R7 (DESIGN_SPEC.md).

## Known issues and limitations

- With an unknown `--device` name, SuperCollider silently uses the system default
  devices, but BIOME's start-up line still names the requested device. Improve the
  message in a later milestone.
- On macOS, BIOME relies on the interface already being set to 48 kHz in Audio MIDI
  Setup (AD-13). It warns if not.
- Nothing has been heard yet: the cloud has no sound card.
- The Mac's SuperCollider may be 3.14 while SynthDefs were compiled with 3.13. The file
  format is shared, so this should work; Roy's test confirms it.
- If BIOME is killed forcibly (not Ctrl-C or closing the window), `scsynth` keeps running
  until the next BIOME start shuts it down. Automatic crash recovery belongs to 0F.
- Pad-to-sound timing will include the fixed 30 ms event latency (AD-4). To be judged by
  playing in 0D.
- `python-rtmidi` has had no release since 2023-11 and has no wheels for Python 3.13+.
  Watch this at 0C.
- The Launch Control XL 3 CC table is an image in its manual. Numbers will be confirmed
  from real messages in 0C.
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
