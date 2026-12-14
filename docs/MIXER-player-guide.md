# BIOME mixer: playing five instruments at once (0.10.0)

## Starting and stopping instruments
Open the Instruments page. Tap an instrument's pad (bottom row of the grid) to start it; tap again to stop it. The only instrument playing cannot be stopped. Shift + the pad of a playing instrument brings it to the front. Up to five play at once. The heading shows how many play and the computer load. A new instrument is refused above 60% load, and above 80% for five seconds the newest background one fades out.

## Launchpad layout (Instruments page, rows from the top)
1. Selector: white is the front instrument; tap a playing one to bring it to the front (nothing stops).
2. Solo (yellow).
3-6. Level bars: 0, -6, -12, -24 dB. Tap the same row again to step down; the lowest row again turns it off.
7. Mute (red).
8. Instrument pads: tap to start or stop.

## Launch Control (Instruments page)
Strips 1-6 follow the instrument columns: fader = level (picks up where it is, no jumps), upper button = mute, lower button = solo.

## Screen and iPad
Each instrument tile shows a level bar and M (mute), S (solo), F (bring to front); a tap on the tile starts or stops it. The iPad has a Mixer view with the same controls and the load line.

## PRISM
PRISM starts with Instrument as its source (Sound off, Line in off). On the screen and iPad, tick the instruments it hears ("Hear MYCELIUM" ...): one, several, all, or none for line in only. Replace mutes only the instruments PRISM hears.

## Input
System page, input button: stereo, input 1 on both sides, input 2 on both sides, mixed, or automatic (default). With automatic, if only one input has a signal it plays on both sides. The System page warns if the input and output sample rates differ or are not 48 kHz.

## Scenes
A scene stores the front and background instruments, the other instruments playing, the mixer (levels, mutes, solos) and, with "Scenes keep what's alive" on, MYCELIUM organisms and ORBITAL objects. A recall checks first that the whole scene fits the computer (60%); if not, nothing stops. Instruments in both scenes keep playing and their settings glide; the others fade out over the Swap fade while the new ones start one after another. The log shows a "Recall path" line for each recall and "Not blending: why" when it could not overlap old and new.

## Known
At DSP peaks (about 60%) during a scene change one MYCELIUM voice may drop out briefly and return by itself.
