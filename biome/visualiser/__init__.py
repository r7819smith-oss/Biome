"""BIOME visualiser (experiment, 0.10.40a2; DESIGN_SPEC R14, Roy's OK 2026-12-19).

An optional audience picture for the Mac mini's HDMI output. It is a SEPARATE program
(`python -m biome.visualiser`): BIOME never starts it and does not know it exists.

- It only reads. It signs in to BIOME's phone page like the iPad does and polls /state a few
  times a second. It sends no commands and touches no audio, MIDI, files or instruments.
- If BIOME is not running, the page is off, or the feed stops, it shows nothing new and quits.
- It stops itself when BIOME's DSP stays high (guard.py) and on Esc, Q, Ctrl-C, SIGTERM or
  `python -m biome.visualiser --stop`.
- It lowers its own priority (nice 19) and caps its frame rate.
"""
