# CHANGELOG

## 0.0.2 (milestone 0B, 2026-12-01)

- Audio engine: BIOME starts its own `scsynth` (localhost, port 57510), waits until it
  answers, cleans up a stale server, and fades out and stops it on quit, Ctrl-C or window
  close.
- Safety master synth: NaN removal, DC blocking, smoothed master volume (-18 dB start),
  10 ms emergency mute, fade-in, limiter and hard clip at -1 dBFS, output metering.
- Stage 0 test voice: sustained stereo filtered tone with pitch, filter cutoff and width,
  amplitude and slow filter modulation, all clamped and smoothed.
- Input level meter (no input monitoring).
- `./run_mac.sh audio` interactive audio check; `--device` and `--save-device` for audio
  device choice, stored outside the repository.
- `python-osc` 1.10.3 added. 22 unit tests plus an optional real-server integration test.

## 0.0.1 (milestone 0A, 2026-12-01)

- Repository foundation: `biome/` package layout, platform configuration files,
  `setup_mac.sh`, `run_mac.sh`, `update_mac.sh`, and `python -m biome --check`.
- Permanent documents: README, CLAUDE, DESIGN_SPEC (spec v0.1 with revision log),
  ARCHITECTURE, DEVELOPMENT, HARDWARE, TESTING.
- Architecture decision AD-1 agreed: Python drives `scsynth` directly.
- No audio, MIDI or GUI functionality yet.
