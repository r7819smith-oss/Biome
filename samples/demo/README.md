# BIOME demo sounds

BIOME's own demo folder. Sound files here (WAV or AIFF) appear in the sample library
under the category "Demo", so there is always something to try before you add your own.

The five sounds here (milestone SL-D) were made by BIOME itself: short phrases played on
MYCELIUM's organism sounds (Bloom, Pluck, Mist, Drone and Pulse) through the shared
reverb and delay, recorded by the audio server and saved as 16-bit stereo WAV with the
peak at -6 dBFS. To make them again: `PYTHONPATH=. .venv/bin/python scripts/render_demo.py`.

Your own sounds belong in your sample folder (`~/Music/BIOME Samples` by default), not
here, so updates never touch them. Recordings from line in go to its `Recorded` folder,
and sounds you import from the computer go to its `Imported` folder.
