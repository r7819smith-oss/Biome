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

## Technical tests on the Mac (per milestone)

Each milestone in DEVELOPMENT.md lists its own short manual checks. General rules:
- Start with monitoring at low volume, preferably headphones at a safe level.
- Check that quitting BIOME leaves no `scsynth` process running
  (`pgrep -l scsynth` prints nothing).
- Report what you heard, any clicks or dropouts, and any error text in the terminal.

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
