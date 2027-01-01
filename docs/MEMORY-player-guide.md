# BIOME musical memory: a player's guide (0.12.70)

BIOME can quietly remember what you played and, now and then, bring a changed echo of it back. It keeps short
summaries (not audio), so it costs almost nothing, and it never takes over: rare, soft, calm moments only.

## Switching it on
System page (or iPad Climate tab):
- **Musical memory**: Off or On. Off by default.
- **Memory strength**: how loud the echoes are and how often they come (about 7 to 13 minutes apart at 0, 5 to 10 at 50%, 3.5 to 7 at full).
- **Scenes keep the memory**: Off by default (see below).
- **TEST ONLY: fast memory**: for trying it out, a moment every 6 to 10 seconds and a replay every 1 to 2 minutes. Leave it Off when you play. It is not saved and is Off after a restart.

The status line shows "Memory: remembering 37 moments." and, when an echo is playing, what was done to it.

## What it remembers
Every 20 to 30 seconds, while something plays: the climate dials, Tempo, Key, Scale, which instruments are playing, and the recent notes of MYCELIUM (its strongest organisms), ORBITAL (its last notes) and RESONANCE (its last strikes). Up to 200 moments are kept, the older ones thinning out. It is gone when BIOME restarts.

## How a memory comes back
Only when: the climate is calm (Energy, Density and Rate not high), no weather is running, no scene change is going on, the computer is not busy (DSP under 40%), and nothing else is echoing. One at a time, on one instrument that is playing and not muted (MYCELIUM needs organisms in its field; ORBITAL needs objects). It picks a moment at least 5 minutes old (10 to 40 minutes old favoured), then changes it so it is not a repeat:
- moved up or down a fifth, an octave or a third, within your current Key and Scale;
- thinned to 30 to 60% of its notes (at most three);
- slowed to half to two thirds speed.

MYCELIUM echoes are quiet Bloom voices; ORBITAL plays soft long notes in the objects' own voices; RESONANCE plays soft strikes (in Rhythm mode with the kit's sounds). No new synths, and echoes do not change your field, your objects or your loops.

Settle, a scene recall, switching Memory Off or switching instrument ends an echo. If a replay is due but cannot play, the log and status line say why ("due but waiting: the computer is busy (DSP 47%)").

## Scenes
A scene always saves a copy of the scrapbook (up to 60 moments spread over the whole past). With **Scenes keep the memory** On, recalling a scene brings its scrapbook back in place of the current one, so a scene can carry the feel of an earlier session. With it Off (the default), recalls leave the scrapbook alone. A scene saved before this update has no memory and leaves it alone either way.

## Good to know
- Memory does nothing to the sound until a replay starts, and it never adds a sound you cannot stop (Settle).
- SEDIMENT and PRISM do not replay (SEDIMENT already has its own sound memory).
- The manual PDF has not been rebuilt for 0.12.70; this guide is the current description.
