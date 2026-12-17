# PRISM: player's guide, one page (0.9.0rc2)

PRISM splits a sound into eight frequency bands, lowest at the bottom of the Launchpad, highest at the top. Each band can be turned down, muted, soloed, placed in the stereo picture, and given one operation that changes what it does. All eight are heard together again at the end.

## Sources (what gets split)
- **Sound**: a looped library sound (default Pluck rain). Choose another: Samples page, tap a sound, Use for Source. Launch Control lower 1, or the Sound chip on the screen.
- **Line in**: whatever comes into the audio input (lower 2). Off at every start. Use headphones: a microphone near the speakers can feed back.
- **Instrument**: the other instrument that is playing (the one behind PRISM, or the one in front if PRISM is behind). Pro MK3 left_6, Launch Control lower 5. Off at start.
  - **Blend** (default) keeps hearing that instrument as well. **Replace** (Pro MK3 left_7, lower 6) lets you hear it only through the bands.
- Any mix of the three sources.

## Pads (Launchpad Pro MK3 or X)
Each row is a band. Each column is an operation. Press a pad, the operation stays on until you press Original in that row.

| Column | Operation | What you hear |
|---|---|---|
| 1 | Original | the band as it is |
| 2 | Freeze | the last second or two of the band held as a slow, soft, wide hum that drifts gently and fades in and out over Freeze time (0.10.2). Press again for a new picture. Controls > Operations > Freeze: Classic brings back the older held tone |
| 3 | Stretch | the band slowed down into a long smear, without changing pitch |
| 4 | Pitch | the band moved up or down. Hold Shift (Pro MK3 top left corner) to go down |
| 5 | Smear | the band's colours blurred together |
| 6 | Pulse | the band chopped in time with Tempo |
| 7 | Scatter | tiny grains from the last two seconds, each a little different in pitch |
| 8 | Regenerate | the band fed back on itself into a growing echo |

**How much:** how hard you hit the pad. With **Keep amount** on (the default) the pad keeps the hardest press you gave it, including pressing harder while holding it, so the amount does not fall when you let go. With it off, the amount follows the pressure live and ends low. Switch it with Pro MK3 left_5, Launch Control lower 4, or the Keep amount chip on the screen. You can always change the amount afterwards with the band's top knob (below).

**Tap Original** to undo an operation. **Hold Original** (about a third of a second) to solo that band while you hold it.

## Mute and solo
- **Mute**: the row of pads under the grid, or the Launch Control upper buttons 1-8. Tap again to bring it back.
- **Solo, momentary**: hold the first (Original) pad of a row.
- **Solo, stays**: hold Solo (Pro MK3 left_4) and press a row pad. Press again to release. Several bands can be soloed.
- **Clear** (Pro MK3 left_3, Launch Control lower 3): every band back to Original, unmuted, centred, no solo.

## Launch Control XL
- **Faders 1-8**: the level of bands 1-8. The whole travel is useful: 80% is unchanged, 100% is a boost of 12 dB, the bottom is silent.
- **Top knobs 1-8**: amount of the band's operation (Pitch: the middle is no change).
- **Middle knobs 1-8**: Movement, which depends on the operation. Pulse: how fast (1 to 8 pulses a beat). Scatter: how far the grains stray in pitch. Regenerate: the delay time, short to long. Others: nothing.
- **Bottom knobs 1-8**: stereo position of each band.
- **Upper buttons**: mute bands. **Lower 1** Sound, **2** Line in, **3** Clear, **4** Keep amount, **5** Instrument, **6** Blend/Replace.

## Shift layer (Launch Control Shift: hold it, or tap once to latch, tap again to leave)
- Top knobs: **1** Source level, **2** Output level, **3** Band shift (moves every crossover an octave down to up), **4** Sound speed, **5** Tempo (for Pulse).
- **Fader 7** Output level, **fader 8** Master volume (with a background instrument playing, Shift + fader 8 is the background level, as on every instrument; Master volume is then also on the screen's Controls page).
- A fader needs to be moved to the value it has before it takes over, the screen says so.

## Screen
Eight bars: outline is what goes in, the filled bar what comes out. Under each bar the operation and amount. Tap a bar to mute, tap under it to step through the operations. M and S mark mute and solo. The text on the right says what is on and how Solo and Keep amount work.

## Phone and iPad
The page draws the same 8 x 8 grid (rows are bands, columns are operations) and you play it by touch: tap a pad, hold the first pad for a momentary solo. Chips: Sound, Instrument, Blend/Replace, Keep amount, Clear. Line in is not on the page, because of feedback. Mute, levels and stereo positions stay on the controllers and the BIOME screen.

## Scenes
A scene remembers PRISM's operations, amounts, levels, positions and the sound it plays. The source switches (Sound, Line in, Instrument, Blend/Replace, Keep amount) are left as you have them. Mutes and solos come back when "Scenes keep what's alive" is on.

## Presets
Eight factory presets on the Presets page: Clean split, Stretched bed, Frozen halo, Pitch ladder, Smear cloud, Pulse grid, Scatter dust, Echo bloom. A preset sets the bands (operations, amounts, levels, positions) and the effects, never the sources: Sound, Line in, Instrument, Blend/Replace and Keep amount stay as you have them.

## Gentler blends (0.10.2)
In Controls > Operations:
- **Blend: Gentle** (default) makes the top knob and the pad's strength follow the effect softly, so a little Smear, Stretch, Pitch or Scatter is a real place on the knob; **Classic** is the older mix (nearly all effect from a light touch). The older factory presets are set to Classic; Warm halo and Soft lens are Gentle.
- **Blend time** (0.5 to 8 s): how long an operation takes to fade in or out. Changing a band's operation is a slow cross-dissolve.
- **Freeze time** (0.5 to 8 s): how long a Freeze takes to arrive and to leave. At most four bands use the full Freeze at once; others use a lighter one that is a little less wide.
- **Lens amount**: one master control that scales every band's operation together (0 is the untouched sound, 1 as set).
- **Instrument heard direct** (Source group): when PRISM listens to another instrument, how much of that instrument is still heard as itself beside PRISM (1 is Blend as before, 0 is the same as Replace).

## Computer load
PRISM costs about 18% of the Mac mini when idle, and 20 to 25% with Scatter on every band. A scene never starts a second PRISM: the one playing stays, and its settings glide to the scene's over the Swap fade, while any other instrument in the scene fades in and the old one fades out. BIOME only bleeds when the total load would stay under 45%; otherwise it fades out and then in, and the log says why.

## Good starting points
1. Sound on, press Stretch (column 3) on a middle row, hard: a long cloud under the rest.
2. Freeze the top two rows, hold Original on the bottom row: bright held pad over a moving low end.
3. Pulse on rows 3 and 4, Tempo on layer 2, Movement up for faster.
4. Line in on, Regenerate on one band, and play or speak: that band rings after you stop.


## Line in: set 48 kHz

Set the Mac's input and output to **48 kHz** (Audio MIDI Setup) and make both the same. The bit depth (16, 24 or 32) does not matter to BIOME: the audio server works in its own floating-point format; only the rate counts. A different rate (for example 44.1 kHz) can crackle on the line in even when the DSP load is low. The System page shows a WARNING line if BIOME sees different or non-48 kHz rates.

## 0.10.0: what PRISM hears

- PRISM now **starts on Instrument** (Sound off, Line in off). Start other instruments behind it (Instruments page, Shift + the instrument's pad) and PRISM splits what they play.
- **Choose which instruments:** the Controls page (and the iPad chips) has a "Hear ..." tick for MYCELIUM, SEDIMENT, ORBITAL, RESONANCE and Test voice, all ticked at first. Untick any you don't want it to split; PRISM hears the sum of the ticked ones that are playing (up to four). For Line in alone: Instrument off (or all unticked), Line in on. On a Launchpad: on the Instruments page, hold Shift and tap the top pad of an instrument's column (the row that shows which one is in front) to tick or untick it for PRISM; a violet pad means PRISM hears it.
- **Replace** mutes only the instruments PRISM is hearing (the ticked ones); Blend lets them sound as well.
- The Sound loop is still there: switch Sound on.
