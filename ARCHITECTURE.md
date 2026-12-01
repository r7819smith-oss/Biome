# ARCHITECTURE.md: BIOME technical architecture

Current state: **milestone 0A**. The repository holds documentation, configuration
files and an empty package layout. No audio, MIDI or GUI code exists yet. This file
describes the architecture that milestones 0B–0F will build, and why.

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
| `config/` | Platform configuration | `defaults.json` plus a per-platform overlay | 0A |

Modules are added when a milestone needs them, not in advance.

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
- **Launchpad X:** Programmer mode, on the `LPX MIDI` port. Polyphonic aftertouch is
  enabled by SysEx. LEDs are set with the RGB lighting SysEx, batching many pads in one
  message. BIOME drives pulsing itself because the built-in pulse follows MIDI clock.
- **Launch Control XL 3:** DAW mode, on the `DAW` port. Encoder rows are switched to
  relative mode, so encoders never jump. Faders remain absolute and use soft takeover.
  Encoder and button LEDs are coloured by CC. The display is not used until tested.
- On exit BIOME returns both devices to their standalone modes.
- Ports are matched by configurable name fragments, because port names differ between
  macOS and Linux. Hot-plug is detected by polling the port list (about once a second),
  since `python-rtmidi` has no connection events.

### AD-7 Python 3.12. Adopted.
`python-rtmidi` 1.5.8 (released 2023-11) publishes wheels for Python 3.8–3.12 only.
Pinning 3.12 avoids compiling it from source on both Mac and Pi. Revisit if a new
release appears.

### AD-8 Minimal, pinned dependencies. Adopted.

| Need | Package | Added in | Notes |
|------|---------|----------|-------|
| OSC | `python-osc` | 0B | Pure Python |
| MIDI messages | `mido` | 0C | Pure Python |
| MIDI ports | `python-rtmidi` | 0C | CoreMIDI on Mac, ALSA on Linux |
| GUI | `PySide6-Essentials` | 0E | Smaller than full `PySide6`; Qt Widgets and QPainter suffice |
| Tests | `unittest` (standard library) | 0A | No test dependency |

No NumPy until a measured need appears; spectral analysis runs in `scsynth` and is sent
to Python as a few numbers per frame.

### AD-9 Configuration and user data. Adopted.
`config/defaults.json` is overlaid by `config/macos.json` or `config/raspberry_pi.json`
(selected automatically, or by the `BIOME_PLATFORM` environment variable). User presets,
settings and recordings will live outside the repository (`~/Library/Application
Support/BIOME` on Mac, `~/.local/share/biome` on Linux), so updates never touch them.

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
| Master volume, conservative start | Lagged gain in safety synth, low default | 0B |
| Emergency mute | Gain to zero in `scsynth`; GUI button, controller button | 0B, 0D, 0E |
| Output limiting, DC filtering | `LeakDC`, `Limiter`, final clip | 0B |
| Graceful server start and stop | Process supervision, `/status` checks, stale server cleanup | 0B, 0F |
| Missing audio device | Clear error, no crash | 0B |
| Missing or unplugged controllers | Polling discovery, audio unaffected | 0C |
| Bounded voices and feedback | Per-instrument limits in Python; bounded gains in SynthDefs | Stage 1+ |
| No audio work on GUI thread | AD-3 | 0E |
