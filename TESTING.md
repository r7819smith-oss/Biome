# TESTING.md: BIOME testing procedures

## Reporting status

Every feature is reported with one of these labels:

| Label | Meaning |
|-------|---------|
| Implemented | Code exists |
| Tested (cloud) | Automated tests pass in the development container, without audio or MIDI hardware |
| Tested (Mac) | Roy has confirmed it on his Mac with real audio or controllers |
| Tested (Pi) | Confirmed on the Raspberry Pi |
| Experimental | Works but behaviour or stability is not settled |
| Planned | Not implemented |

The cloud container has no audio device, MIDI controllers or touchscreen. Audio, MIDI and
touch behaviour is only "tested" once Roy has confirmed it.

## Automated tests

Run from the repository root:

```
.venv/bin/python -m unittest discover -s tests
```

Tests cover framework logic that does not need hardware: configuration loading,
parameter ranges and scaling, mappings, OSC message formation, preset parsing.

Tests against a real `scsynth` (skipped by default):

```
BIOME_SCSYNTH_TESTS=1 .venv/bin/python -m unittest discover -s tests
```

On a Mac this plays a test tone at the current device, so turn monitoring down first.
On Linux it needs a JACK server (in the cloud: `jackd -d dummy -r 48000 -p 256`).

## Technical tests on the Mac (per milestone)

Each milestone in DEVELOPMENT.md lists its own short manual checks. General rules:
- Start with monitoring at low volume, preferably headphones at a safe level.
- Check that quitting BIOME leaves no `scsynth` process running
  (`pgrep -l scsynth` prints nothing).
- Report what you heard, any clicks or dropouts, and any error text in the terminal.

## Audio engine test on the Mac (0B)

Before starting, connect the UMC22, set both input and output to it in System Settings >
Sound, and turn the UMC22's output knob and your headphones or monitors low. In Audio
MIDI Setup, set both "USB Audio CODEC" entries to 48,000 Hz.

1. `./run_mac.sh --check` reports every line as OK.
2. `./run_mac.sh audio` starts and prints the sample rate (should be 48000 Hz) and
   "Audio running". If it fails, copy the text.
3. `log` lists the device in use. Note its name.
4. `on`: a low drone fades in over about 2 seconds, in both left and right. The tone is
   deliberately quiet at first (master -18 dB, output peaks around -30 dBFS). If you hear
   nothing, raise your monitors or headphones gradually, or try `amp 0.5` and `vol 0`.
5. Try `freq 220`, `freq 55`, `cutoff 400`, `cutoff 4000`, `rq 0.1`, `amp 0.3`,
   `mod 0.05 2`, `mod 3 0.5`. Each change should glide, with no clicks or jumps.
6. `vol -30`, then `vol -6`: smooth level changes. `vol 10` must stop at 0 dB.
7. `mute`: silence almost instantly, without a loud click. `unmute`: sound returns.
8. `levels` while speaking into a microphone or playing into input 2: the input bars move.
   (macOS may first ask to let Terminal use the microphone.)
9. `off`: the drone fades out over about 3 seconds.
10. Loudness check: `amp 0.5`, `rq 0.05`, `cutoff 200`, `vol 0`. It may be loud, so turn
    the monitors down first. `levels` should never show the output above -1.0 dB.
11. `quit`: fades out. Then `pgrep -l scsynth` in Terminal prints nothing.
12. Start again, then close the Terminal window while sound plays. Open a new Terminal
    and check `pgrep -l scsynth` prints nothing. If it shows a process, report it. The
    next start will clean it up anyway.
13. Run `./run_mac.sh audio --device "No Such Device"`. Report what happens: either a
    clear "Audio did not start" message, or SuperCollider falling back to another device
    (the `log` command shows which). It must not crash or hang.

Also listen for any crackles or dropouts over a few minutes of sound.

## Physical controller tests (from 0C)

- Each pad, button, encoder and fader produces the expected event in the monitor.
- Unplug and replug each controller while audio plays: audio must continue.
- Start BIOME with no controllers attached: it must run normally.
- After quitting, both controllers return to their normal standalone behaviour.

## Musical tests

Use the questions in DESIGN_SPEC.md §11 for each instrument from Stage 2 onward.
Musical readiness is judged by Roy through playing, not by automated tests.

## Stability tests (from 0F)

- 30-minute soak with sound running and the GUI open, then longer before any live use.
- GUI stress (resizing, rapid interaction) while listening for dropouts.

## Raspberry Pi deployment tests

To be written at Stage 8.
