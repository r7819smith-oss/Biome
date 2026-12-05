# CLAUDE.md: rules for developing BIOME

BIOME is a standalone experimental electronic instrument (Python + SuperCollider +
PySide6). Roy is an experienced musician, not a professional developer: explain
significant decisions plainly.

## Documents

| File | Read when |
|------|-----------|
| DEVELOPMENT.md | Always first: current milestone, what is authorised |
| ARCHITECTURE.md | Before changing structure, threads, dependencies or the audio path |
| DESIGN_SPEC.md | Only the section for the feature in hand; check its revision log |
| HARDWARE.md | Controller, audio device or Pi work |
| TESTING.md | Before reporting test status |

Controller and Pi manuals are PDFs in the project files. Read them only for the feature
being built.

## Rules

- Work only on the milestone Roy has authorised. Stop at its end and wait.
- Independent project: never access, modify or depend on Slowmorph, GENVOLVE or any other
  repository.
- Do not invent MIDI messages, SysEx, library functions or hardware features. Cite the
  manual or API when adding protocol code.
- Audio happens only in `scsynth`. Python sends control messages. No audio work on the
  GUI thread. All state changes go through the control thread (ARCHITECTURE.md AD-3).
- Every output passes the safety synth. Conservative default levels, smoothed parameters,
  bounded voices and feedback.
- Platform differences belong in `config/*.json` or `biome/hal/`, not in shared code.
- No hard-coded MIDI assignments outside `config/controllers/`.
- Add dependencies only with a clear need; pin versions; record them in ARCHITECTURE.md.
- Python 3.12 (see AD-7). Tests use `unittest`.
- Small reversible decisions: make them and record them. Changes to architecture,
  musical identity or hardware: ask Roy first.
- Two failed repair attempts on the same problem: stop and explain.
- Never claim audio, MIDI or touch behaviour is tested unless Roy confirmed it.
- Before finishing a milestone: update DEVELOPMENT.md and CHANGELOG.md, commit in small
  descriptive commits, and give the completion report listed in DEVELOPMENT.md.
- Never force-push or rewrite history. Do not commit secrets or personal data.
