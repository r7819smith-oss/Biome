# RESONANCE: player's guide (0.8.0)

RESONANCE is a sculpture of sixteen struck objects. Press a pad and an object rings; it nudges its neighbours, and you can bow it, freeze it, and turn the whole thing into a rhythm kit that develops by itself.

## The pads

Sixteen objects, each a block of 2 x 2 pads. The pad inside the block says where you strike: the lower pads near the centre (warm), the upper pads near the edge (bright). Harder is louder. Pitch comes from Key and Scale: the bottom-left object is lowest and each row up is higher.

- **Shift + pad** changes the object's material: Wood, Glass, Metal, Membrane, String, Stone.
- **Clear, then a pad** silences that one object (the screen button is called Silence).
- **Hold a pad and press harder** to bow it: it keeps singing.
- **Freeze** (Pro MK3 left_7, Launch Control Play) keeps everything ringing until you press it again.

## Coupling, strike sources

- **Coupling** (strip 2 middle): a strike moves its neighbours a little. Energy transfer and Energy movement shape how far and how.
- **Strike with** Click, Sample or Input (Launch Control lower 2 steps through them). Sample: choose the sound on the Samples page (Use for Strike). **Input** (0.9.0a8): each strike lets a slice of the live input through, as long as Sample slice length, so a rain recording or field recording coming in is cut into the rhythm of your hits (or your Rhythm-mode loop) and coloured by the object. Input level (strip 5 top) sets how much; Sample heard in the strike sets how much is heard as it is. Use headphones, or keep the input away from the speakers.
- **Input strikes** (lower 3): a clap or sudden sound at the input strikes the selected object. Sensitivity is strip 5 middle. Input strikes are never recorded into the loop.
- The older "Live input rings objects" switch is off the controls (the sound turned muffled and carried on); it is still a hidden setting.

## Rhythm mode

Shift + Record (Pro MK3 left_8, or the Launch Control lower 4) turns it on. The sculpture becomes a kit: top row ticks, then snaps, blocks, kicks. Coupling is switched off when it starts and comes back when you leave.

- **Record** (left_8, Launch Control lower 5): play pads, then Record again to stop; it loops on the Tempo. Record again to add more.
- **Clear** clears the loop (Shift + Clear silences one object). **Duplicate** toggles Coupling. **Quantise** steps Free, 1/16, 1/8, 1/4, 1 bar. **Fixed Length** steps 1, 2, 4 bars.
- **Tempo**: Launch Control track left/right (Shift + them: 10 bpm).
- **Development** (strip 8 bottom) makes the loop develop by itself: ratchets, dropouts, late hits, glitches and crawling runs. At 0 the loop plays exactly as you played it. The row under the Launchpad grid sets Development in eight steps; Shift + Quantise or Launch Control upper 8 brings it back to 0.

## Launch Control XL

- Strips 1-4 top: Tension, Damping, Stiffness, Excitation. Middle: Energy movement, Coupling, Energy transfer, Modulation. Bottom: Brightness, Ring, Harmonicity, Noise. The LEDs wear the colour of the selected object's material.
- **Shift (hold, or tap to latch) gives layer 2**: top Ratchet, Dropout, Displacement, Glitch; middle Crawl, Sample slice length, Sample slice start, Tempo; bottom Stone level, Key, Scale, Loop level.
- Strip 5: Live input level, Input strike sensitivity, Sample heard. Strip 6: delay time, feedback, Spatial spread. Strip 7: reverb size, Loop level, Quantise. Strip 8: Global energy, Random variation, Development.
- Faders 1-5: levels of Wood, Glass, Metal, Membrane, String; 6 delay; 7 reverb; 8 master (Shift + fader 8: background level, up to +6 dB).
- Upper 1-6 mute a material; upper 7 silences everything; upper 8 resets Development.

## Presets

Factory presets: Glass garden, Dry wood, Bowed metal, Stone hall, Strings and bells, Kit tight, Kit developing, Spiders. Open the Presets page (Pro MK3 Sequencer button) to recall them; your own can be saved next to them.

## With other instruments

Hold Shift while picking another instrument and RESONANCE keeps playing behind it (and the other way round). The background has its own level (Shift + fader 8). Clear in the front instrument does not stop the background; All off (Launch Control lower 7), the stop-background control on the home screen, or recalling a scene does.

## Kits (0.10.9a1)
In Rhythm mode the four rows of the sculpture are a kit. **Classic** is the original Ticks, Snaps, Blocks and Kicks. **Wood**, **Soft glass**, **Skins** and **Sub** are warmer and softer. Step the kit with Shift + the row-under-grid pads 5 and 6 on the Launchpad Pro, or on the Controls page. **Kit tone** (Launch Control strip 7, top knob) goes from Soft to Normal; Soft takes top end away. Launch Control upper buttons 1 to 4 mute the four rows; their levels are on the Controls page.

## Patterns (0.10.9a3)
Rhythm mode holds four loops, A to D. On the Launchpad Pro hold Shift and press the row under the grid: pads 1 to 4 choose A to D (the change waits for the bar line, and the pad blinks until then), pad 7 makes a **Variation** in the next slot, pad 8 **copies** the pattern to the next slot. Launch Control upper buttons 5 to 8 also choose A to D. A Variation moves a few hits one sixteenth, drops the odd one and adds a quiet ghost hit or two, but never strays far from the pattern it began from. Clear clears only the pattern playing. Patterns are saved in scenes.

## Evolve and Follow (0.10.9a4)
**Evolve** (Launch Control strip 6, top knob; 0 is off) lets the loop develop by itself over 4, 8 or 16 bars (strip 7, middle knob) and come back. **Shape** (Launchpad Pro: Shift + Fixed Length): *Build* gets busier then settles, *Break* thins out and fills back in, *Return* starts busy and settles, *Hold* stays as it is. It adds to the Development knob and uses the Ratchet, Dropout and Glitch settings for how much. **Follow** (Controls page) rolls on to the next filled pattern every 2, 4 or 8 bars, on the bar line.
