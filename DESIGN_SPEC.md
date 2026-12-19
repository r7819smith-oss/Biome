# DESIGN_SPEC.md: BIOME master design specification

This file preserves the founding design specification (version 0.1) as Roy wrote it.
It is the primary design reference. Do not edit the specification text below to match
the implementation. Instead, record agreed changes in the revision log, so the original
intent and every deliberate departure from it stay visible.

## Revision log

Status values: **Proposed** (recommended, awaiting Roy), **Agreed** (Roy approved),
**Rejected**.

| ID | Date | Status | Section | Revision |
|----|------|--------|---------|----------|
| R1 | 2026-12-01 | Agreed | 4 | Python controls `scsynth` directly over OSC; `sclang` is used only to compile SynthDefs ahead of time. See ARCHITECTURE.md AD-1. |
| R2 | 2026-12-01 | Agreed | 4 | Repository uses a `biome/` Python package with a trimmed module list; shared-framework modules (event bus, modulation, transport, sample library, recording) are created only when an instrument first needs them. |
| R3 | 2026-12-01 | Agreed | 6.3, 7 | Launch Control XL Mk3 encoders run in relative mode (documented DAW-mode feature), so encoders never jump; soft takeover is needed only for faders. |
| R4 | 2026-12-01 | Agreed | 6.2 | "Pulsing" LEDs are driven by BIOME's own brightness updates, because the Launchpad X hardware pulse is locked to MIDI clock (two-beat period). |
| R5 | 2026-12-01 | Agreed | 7 | Each instrument starts with roughly eight core parameters. The 24-encoder tables are treated as a map of possibilities, filled in only when playing shows a parameter is needed. |
| R6 | 2026-12-01 | Agreed | 7.1 | MYCELIUM's minimum viable version uses synthesised species only (for example drones, filtered noise, resonant plucks); sample-based species wait for the shared sample library. |
| R8 | 2026-12-01 | Agreed | 3, 6.2 | Roy's pad controller is a **Launchpad Pro MK3**, not a Launchpad X. The Pro MK3 becomes the primary supported Launchpad; Launchpad X support stays as an option. Same 8x8 Programmer-mode grid (notes 11–88), velocity and pressure; the Pro has more surrounding buttons (extra rows and a left column) available for modifiers. Its pressure type is set on the device (Setup > Aftertouch), as its reference guide has no SysEx for it. |
| R7 | 2026-12-01 | Agreed | 3 | Provisional Pi target is the Debian 13 (Trixie) based Raspberry Pi OS, because current PySide6 ARM64 wheels need glibc 2.39. Confirm at Stage 8. |
| R9 | 2026-12-04 | Agreed | 7.2 | SEDIMENT plan (proposal doc "SEDIMENT: stage proposal", Roy: "Yes and happy with you suggestions"). Navigation and the Launch Control layout follow MYCELIUM (strips 1-4 the four layers, 5-8 the memory, Shift layer); the Launchpad is the difference: 8x8 grid = the last 120 s, top row newest, oldest at the left of each row, pads lit by loudness and brightness; press plays a grain cloud locked to its moment, pressure = density, two pads in a row loop between them, Shift + pad keeps a fossil; the row under the grid holds 8 fossils. Milestones SD-A to SD-F, versions 0.5.x. The input is chosen on the System page (UMC22 or the Mac's line in). |
| R10 | 2026-12-05 | Agreed | 5.8, 7.3 | Proposal doc "ORBITAL: stage proposal" (Roy: "go ahead as described and suggested"). Two instruments at once in a simple form first: one in front, one more kept playing in the background (BG-A: Shift + instrument on the Instruments page; Clear then its pad stops it; Background level; the background fades out if the computer is too busy), then BG-B: SEDIMENT can record the background. Then ORBITAL (OR-A to OR-F, 0.6.x): the pads are the space with a sun in the middle, up to 8 objects in four families, hums plus notes at closest pass, orbit and collision; Shift + pad attractor, again repulsor; Clear then pad removes; soft bouncing edges; new objects start in orbit; Quantise off at start; regions after 0.6.0. |
| R11 | 2026-12-05 | Agreed | 7, 10 | Roadmap after ORBITAL (review doc "BIOME roadmap review: after ORBITAL"; Roy: "I like this, please go with these as we develop", with its suggested defaults). Order stays: background bed (BG-A, BG-B), then ORBITAL (with CHRONOS's ideas inside it), then a short gig-focused stage (scenes, recording BIOME's own output, bringing back a living MYCELIUM field), then RESONANCE (RIPPLE and LATTICE folded in), then PRISM reshaped to transform sound BIOME is already making, last and after a load check on the mini. TERRAIN, ENTANGLE and WEATHER become shared features every instrument can use; GHOST and RELAY later. |
| R12 | 2026-12-06 | Agreed (fit); details in the RESONANCE proposal | 7.5 | Roy's idea for RESONANCE: a percussion side that is not a conventional drum machine but can fill that role. Crisp hits, clicks, snaps and beats to contrast the washy, blurred sounds elsewhere; it takes his hits and touches on the Launchpad and grows them into complex, evolving, generative patterns (IDM: Aphex Twin, Autechre, Four Tet, Burial, Boards of Canada; ratchets, glitches, "spiders crawling across a drum skin in the rain"). Fit agreed by Roy 2026-12-06 ("Agree this is a mode within Resonance rather than a separate instrument"): a Rhythm mode inside RESONANCE (see 7.5 "Rhythm mode"). |
| R13 | 2026-12-06 | Agreed requirement | 5.8, 7.5 | Roy: "It's important that Resonance can play with the other instruments, ideally all instruments could play at the same time eventually or at least three." Requirement: at least three instruments sounding at once (one in front, two or more in the background), all instruments eventually if the computer allows. RESONANCE must work in front and in the background. Planned as a later step that turns the single background slot (AD-49) into a list, each with its own level, under the load guard; new instruments must not assume there is only one other instrument. |
| R14 | 2026-12-06 | Deferred (later item; do not build yet) | 10 (Stage 9) | Roy's brief "BIOME / FRAMED: a behavioural visual instrument" (Dec 2026, 5 pages, in the project files): a later audiovisual add-on, started only when all instruments are ready and Roy asks. A separate, optional renderer process shows a clean full-screen image on the mini's HDMI output (generative, Framed photo/video, or hybrid), driven mainly by BIOME's behavioural state and events, with audio analysis only as a supplement. BIOME publishes read-only data (versioned contract: instrument, timestamps, normalised state, discrete events; bounded rate, latest state, local OSC or similar); BIOME must run normally with no renderer, and a renderer crash must never stop audio. First step when Roy returns to it: a feasibility review, not an implementation. Until then: no visual work and no refactoring of stable audio code for it; keep instrument state and events readable from outside the control thread (as the web page already does via the snapshot). |
| R15 | 2026-12-10 | Agreed | 5.5, 5.6, 7, 10 | Roy approved the Performance (gig) stage as four milestones, one listening test each (decision card, 2026-12-10): GIG-A master recording (WAV of BIOME's own output after the safety master; REC on screen and phone page; folder apart from the sample library); GIG-B scenes (whole-rig parameter settings, Launchpad scene pads and touch, fade or cut); GIG-C living state (optional "keep what is alive" in a scene: MYCELIUM organisms and ORBITAL objects; the living MYCELIUM field returns); GIG-D iPad second player (playable surfaces, scenes and Record on the phone and iPad page, behind the access code). |
| R16 | 2026-12-11 | Agreed | 7.5, 10 | Roy approved the RESONANCE build proposal and RS-A (decision card): sixteen objects as 2 x 2 pad blocks (strike place from the pad), Wood, Glass, Metal first, bounded control-side coupling later, live input off by default, Rhythm mode on BIOME's own tempo, milestones RS-A to RS-F with a listening test each. |
| R17 | 2026-12-12 | Agreed | 7.4, 10 | Roy approved the PRISM build proposal (/mnt/project-files/prism/prism-proposal.md): a lens that splits a source into the spec's eight bands and processes each on its own; milestones PR-A (separation) to PR-F with a listening test each. Roy's addition (2026-12-12): PRISM must run on the line in as well as, or instead of, the instruments, so each source is its own switch: Sound (a looped library sound), Line in, and Instrument (the background instrument, PR-D); any combination. Line in is off at every start and the screen warns about feedback each time it is switched on. After PRISM comes the mixer stage (level and mute per instrument on the Instruments page, four or five instruments at once). |
| R18 | 2026-12-17 | Agreed | 7.4 | Roy started the PRISM sound-depth work (/mnt/project-files/depth/prism-gentler-blends.md, stage 1): PRISM's Freeze becomes smooth and slow by default (last 1-2 s held, slow drift, soft 5 kHz ceiling, wide, fades over a Freeze time), with a "Freeze: Classic" switch that keeps the old sound; presets Frozen halo (classic) and Warm halo (smooth). Stages 2 and 3 need his listening test and OK first. |
| R19 | 2026-12-17 | Agreed | 7.4 | Roy approved PRISM stage 2 (after the stage 1 test): gentler blends (wet share follows the knob softly, Blend time glide; Blend: Gentle default, Classic keeps the old mix) and a cap on simultaneous full smooth Freezes (4, the rest lite) because the mini dropped out with eight frozen. |
| R20 | 2026-12-19 | Experiment approved (VIS-A) | 10 | Roy approved a first visualiser experiment: simple generative shapes, separate read-only process, kill switches (ARCHITECTURE.md AD-55). Photo/video Framed and anything wider still wait for his OK. |

---

# BIOME

## Master instrument design specification

Version 0.1 \| Founding design document

## 1. Project overview

BIOME is a standalone experimental electronic musical instrument designed for ambient music, electroacoustic composition, sound exploration and collective improvisation.

It combines five distinct musical environments within a common software and hardware framework. Each environment explores a different relationship between sound, time, space, movement and interaction.

The instrument should be developed and tested on macOS before being deployed to a dedicated Raspberry Pi-based hardware system.

#### The five instruments

| **Instrument** | **Concept**                | **Primary sound process**            |
|----------------|----------------------------|--------------------------------------|
| MYCELIUM       | Living sound ecosystems    | Generative synthesis and sampling    |
| SEDIMENT       | Audio memory and erosion   | Granular synthesis and live sampling |
| ORBITAL        | Gravitational composition  | Physics-driven musical events        |
| PRISM          | Sound decomposition        | Spectral processing                  |
| RESONANCE      | Virtual acoustic sculpture | Physical modelling and resonators    |

These are not simply five presets for the same synthesiser. Each should have a distinct musical identity, interaction model and visual language.

## 2. Design philosophy

BIOME should feel like an instrument that can be explored, rather than software that needs to be operated.

The following principles should guide all development:

- Encourage listening, curiosity and experimentation.

- Allow complex musical behaviour to emerge from simple interventions.

- Prioritise evolving textures, drones, unusual rhythms and organic movement.

- Support both intentional control and unpredictable outcomes.

- Make silence, space and inactivity legitimate musical states.

- Avoid unnecessary quantisation and rigid musical structures.

- Allow the performer to intervene, withdraw and observe.

- Make visual feedback meaningful to the sound being generated.

- Minimise menu diving during performance.

- Support extended performances without requiring constant interaction.

- Allow other musicians and environmental sounds to become part of the instrument.

- Maintain sufficient control to prevent generative processes becoming musically incoherent.

BIOME should not attempt to replicate a DAW, conventional synthesiser, groovebox or standard multi-effects processor.

Its distinctive quality should be the relationship between the performer and evolving musical systems.

## 3. Target hardware

#### Development environment

- Apple Mac, including Apple Silicon.

- macOS.

- Existing Mac audio input and output or external audio interface.

- Novation Launchpad X.

- Novation Launch Control XL Mk3.

- Optional Launchpad Pro support.

- Mouse and keyboard as substitutes for touchscreen interaction.

#### Final hardware environment

- Raspberry Pi 5, provisionally 8GB RAM.

- Raspberry Pi OS 64-bit.

- Pisound or equivalent compatible low-latency audio interface.

- Approximately 7-inch external touchscreen.

- Suitable protective enclosure and cooling.

- USB MIDI connectivity.

- Stereo audio input and output.

- External MIDI connectivity where supported.

- Reliable removable or solid-state storage.

- Mains or suitable portable power supply.

Final hardware selection remains subject to compatibility, performance and power consumption testing.

#### Supported performance configurations

BIOME must support:

1.  Screen only.

2.  Screen and Launchpad.

3.  Screen and Launch Control XL.

4.  Screen and both controllers.

5.  Headless performance with previously configured settings, as a later development objective.

Neither MIDI controller should be essential for accessing the instrument’s core functions.

Controllers should be detected automatically where possible. Connecting or disconnecting a controller must not interrupt audio playback.

## 4. Software architecture

Use a modular, cross-platform architecture with clear separation between audio processing, instrument behaviour, controller management and visual presentation.

#### Proposed technology stack

| **Component**          | **Technology**                            |
|------------------------|-------------------------------------------|
| Application logic      | Python 3                                  |
| Audio DSP              | SuperCollider                             |
| Audio server           | scsynth                                   |
| Graphical interface    | PySide6 / Qt                              |
| MIDI communication     | Mido and python-rtmidi                    |
| Internal communication | OSC                                       |
| Configuration          | JSON                                      |
| Version control        | Git                                       |
| Mac audio              | CoreAudio                                 |
| Raspberry Pi audio     | Appropriate supported Linux audio backend |
| Raspberry Pi startup   | systemd or equivalent                     |

This stack is provisional. Confirm dependency compatibility on macOS ARM64 and Linux ARM64 before committing to it.

Avoid introducing additional frameworks unless there is a clear technical benefit.

#### Architectural layers

#### Hardware abstraction layer

Responsible for:

- Audio device discovery.

- MIDI device discovery.

- MIDI input and output.

- Controller LED feedback.

- Touch and pointer input.

- Platform-specific configuration.

#### Application framework

Responsible for:

- Application lifecycle.

- Mode management.

- Parameter management.

- Presets.

- Sample libraries.

- Audio routing.

- Modulation.

- Global transport.

- Recording.

- Error handling.

#### Instrument modules

Each instrument contains:

- Musical behaviour.

- Internal state.

- Parameter definitions.

- Event handling.

- Audio engine definitions.

- Visualisation.

- Controller mappings.

- Preset configuration.

#### Audio engine

Responsible for:

- Synthesis.

- Sampling.

- Granular processing.

- Spectral processing.

- Resonators.

- Audio effects.

- Mixing.

- Recording.

- Output protection.

Audio processing must remain independent of the graphical interface.

#### Visual engine

Responsible for:

- Instrument selection.

- Real-time instrument visualisation.

- Parameter feedback.

- Touchscreen interaction.

- Configuration screens.

- System monitoring.

A slow graphical interface must not cause audio interruptions.

#### Proposed repository structure

```
BIOME/
README.md
DESIGN_SPEC.md
DEVELOPMENT.md
CHANGELOG.md
requirements.txt
app/
main.py
lifecycle.py
core/
mode_manager.py
parameters.py
event_bus.py
modulation.py
presets.py
transport.py
sample_library.py
recording.py
audio/
server.py
osc_bridge.py
routing.py
synthdefs/
effects/
midi/
manager.py
mappings.py
launchpad.py
launchcontrol.py
led_feedback.py
instruments/
base.py
mycelium/
sediment/
orbital/
prism/
resonance/
ui/
main_window.py
mode_selector.py
widgets/
visualisations/
settings/
assets/
samples/
fonts/
graphics/
presets/
mycelium/
sediment/
orbital/
prism/
resonance/
config/
defaults.json
macos.json
raspberry_pi.json
controllers/
tests/
scripts/
setup_mac.sh
setup_pi.sh
run.sh
```

The exact structure may be refined during development, but maintain the separation of responsibilities.

#### Instrument module contract

All instruments should implement a common interface covering:

- Initialise.

- Activate.

- Deactivate.

- Reset.

- Update simulation.

- Handle pad events.

- Handle pressure events.

- Handle parameter changes.

- Handle touch events.

- Handle incoming audio where relevant.

- Return visualisation state.

- Return controller LED state.

- Save state.

- Restore state.

- Release audio and system resources.

New instruments should be addable without substantial changes to the core application.

## 5. Shared instrument framework

### 5.1 Audio routing

Provide a common stereo audio architecture.

```
External audio input
|
+---- Dry monitoring
|
+---- Active instrument
|
Internal mixer
|
Global effects
|
Output protection
|
Stereo output
|
WAV recording
```

Requirements:

- Adjustable input gain.

- Input level monitoring.

- Optional dry monitoring.

- Independent wet and dry levels.

- Internal stereo mixing.

- Smooth parameter changes.

- Master volume.

- DC filtering where required.

- Feedback protection.

- Master limiter.

- Emergency silence function.

Begin with a 48kHz sample rate and configurable audio buffer size. Optimise through testing rather than assuming a particular buffer size will be reliable.

### 5.2 Sample library

All relevant instruments should access a common sample library.

Support:

- WAV and AIFF files.

- Mono and stereo samples.

- User-created folders.

- Field recordings.

- Instrument recordings.

- Environmental sounds.

- Spoken word.

- Noise and textures.

- Samples recorded internally by BIOME.

Sample selection should be possible using the touchscreen.

Avoid loading an entire large sample library into memory. Use appropriate streaming, caching or selective loading.

Include a small collection of original or appropriately licensed demonstration samples.

### 5.3 Modulation system

Develop a shared modulation matrix.

Initial target:

- Four modulation sources.

- Expandable to eight or more.

- Multiple destinations per source.

- Adjustable modulation depth.

- Bipolar and unipolar modulation.

- Smooth parameter interpolation.

- Optional tempo synchronisation.

Modulation sources:

- Sine.

- Triangle.

- Ramp.

- Random.

- Sample and hold.

- Smooth random drift.

- Audio envelope follower.

- Instrument-generated behavioural values.

Modulation should support very slow changes, including cycles lasting several minutes.

Parameters must remain within safe and musically useful ranges when modulated.

### 5.4 Global effects

Provide a limited set of shared effects:

- Stereo reverb.

- Stereo delay.

- Low-pass and high-pass filtering.

- Saturation.

- Master limiter.

Effects should support subtle ambient processing as well as more pronounced transformation.

Avoid duplicating specialist processes already provided by individual instruments.

### 5.5 Presets and snapshots

Support:

- Factory presets.

- User presets.

- Save and recall.

- Duplicate and rename.

- Restore defaults.

- Performance snapshots.

- Versioned preset formats.

Distinguish between parameter presets and full instrument state.

For example, a MYCELIUM parameter preset may define the conditions for an ecosystem, while a state snapshot preserves the organisms currently living within it.

Where live audio is involved, clearly distinguish between saving parameter settings and saving actual recorded audio.

### 5.6 Recording

Provide:

- Stereo WAV recording of the master output.

- Start and stop recording.

- Recording duration display.

- Automatic timestamped filenames.

- Available storage monitoring.

- Optional recording of external audio input.

- Export of selected captured fragments in relevant modes.

Recording must not introduce audio interruptions.

### 5.7 Clock and timing

BIOME should operate without a fixed tempo by default.

Optional timing features:

- Internal BPM.

- External MIDI clock.

- MIDI start and stop.

- Tempo-synchronised modulation.

- Quantised events where appropriate.

- Free-running processes.

Do not force every instrument to follow the same clock.

### 5.8 Instrument transitions

Initially, support one active instrument at a time.

Mode switching should:

- Fade the current instrument out.

- Release or suspend its resources.

- Initialise the next instrument.

- Fade the next instrument in.

- Preserve parameter settings where appropriate.

Later development may introduce overlapping transitions, shared audio memory or running multiple instruments simultaneously.

These are not initial requirements.

Since R10 one instrument can keep playing in the background (AD-49). R13 (Roy,
2026-12-06): at least three instruments should be able to play at once, ideally all of
them eventually, and RESONANCE must be able to play with the others. The background
becomes a list of instruments, each with its own level, kept in check by the load
guard (the most recently added background instrument fades first when the computer is
too busy). Built as its own step, after ORBITAL and before or with RESONANCE.

## 6. Controller framework

### 6.1 General requirements

Create a hardware-independent parameter system.

Every controllable parameter should have:

- Unique identifier.

- Display name.

- Minimum and maximum.

- Default value.

- Scaling curve.

- Current value.

- Unit where applicable.

- Smoothing behaviour.

- MIDI assignment.

- Modulation eligibility.

Controller mappings should be stored externally in configuration files rather than hard-coded throughout the application.

Provide MIDI learn.

Use relative encoder handling where supported and soft takeover for absolute controls, particularly faders.

Prevent sudden parameter jumps when changing presets or instruments.

### 6.2 Launchpad X

Use the 8 × 8 pad matrix as a spatial musical interface.

Support:

- Pad press.

- Pad release.

- Velocity.

- Pressure where available.

- Long press.

- Modifier buttons.

- RGB LED feedback.

Use the appropriate documented controller mode and MIDI implementation.

The Launchpad should communicate instrument state, not simply illuminate when a note is played.

Suggested common LED language:

| **LED behaviour** | **Meaning**                   |
|-------------------|-------------------------------|
| Off               | Empty or inactive             |
| Dim               | Available or dormant          |
| Bright            | Active                        |
| Pulsing           | Evolving or changing          |
| White             | Selected                      |
| Amber             | Frozen or protected           |
| Red               | Destructive action or warning |

Individual instruments may have their own colour palettes.

Limit LED refresh rates to avoid unnecessary MIDI traffic.

### 6.3 Launch Control XL Mk3

Use a consistent physical control language across instruments.

| **Control**        | **General purpose**                |
|--------------------|------------------------------------|
| Top encoder row    | Core musical behaviour             |
| Middle encoder row | Movement and modulation            |
| Bottom encoder row | Timbre and spatial processing      |
| Eight faders       | Voice, layer or band levels        |
| Upper button row   | Selection and activation           |
| Lower button row   | Mute, freeze or contextual actions |

Each instrument defines its own mapping within this structure.

Provide a touchscreen mapping reference showing the current function of every control.

Avoid relying on the controller’s display or proprietary features until their implementation has been verified.

### 6.4 Touchscreen

The touchscreen should provide:

- Instrument selection.

- Visual interaction.

- Parameter access.

- Sample selection.

- Preset management.

- Audio configuration.

- MIDI configuration.

- Recording controls.

- System monitoring.

All core instrument functions must be accessible without external controllers.

Design for finger-sized controls and approximately 7-inch displays.

Avoid interfaces requiring precise mouse movements.

## 7. Instrument specifications

### 7.1 MYCELIUM

#### Concept

A living ecosystem of sound-producing organisms.

The performer introduces organisms into an environment. They grow, interact, reproduce, mutate and eventually die.

The resulting music emerges from the relationships between organisms and their environment.

#### Musical behaviour

Each organism has:

- Position.

- Age.

- Energy.

- Lifespan.

- Sound source.

- Pitch.

- Amplitude.

- Timbre.

- Movement.

- Mutation probability.

- Reproductive probability.

- Relationships with neighbouring organisms.

Possible sound-producing species:

1.  Sine and additive drones.

2.  Granular sample organisms.

3.  Noise and filtered textures.

4.  Resonant plucked organisms.

5.  Slowly evolving harmonic organisms.

6.  Field recording organisms.

7.  Pulsing rhythmic organisms.

8.  Sample-based harmonic organisms.

Begin with three species rather than implementing all eight immediately.

Organisms should influence one another through musically meaningful interactions.

Examples:

- Nearby organisms gradually harmonise.

- High population density reduces individual energy.

- An organism’s death leaves a fading sonic residue.

- Reproduction introduces small variations in pitch and timbre.

- Attraction changes stereo position.

- Competition creates gaps and changes in activity.

Avoid uncontrolled exponential population growth.

#### Launchpad interaction

The 8 × 8 matrix represents the ecosystem.

- Press an empty pad to introduce an organism.

- Press an occupied pad to select it.

- Pressure increases energy or excitation.

- Long press removes an organism.

- Modifier plus pad protects or freezes an organism.

- LEDs show species, energy and activity.

Organisms may move continuously within the visual environment while retaining an understandable relationship with the grid.

#### Launch Control mapping

| **Channel** | **Top encoder**       | **Middle encoder**   | **Bottom encoder** |
|-------------|-----------------------|----------------------|--------------------|
| 1           | Growth rate           | Movement             | Brightness         |
| 2           | Population limit      | Attraction           | Resonance          |
| 3           | Reproduction          | Repulsion            | Grain size         |
| 4           | Mutation              | Interaction strength | Pitch drift        |
| 5           | Lifespan              | Energy transfer      | Noise              |
| 6           | Resource availability | Environmental drift  | Filtering          |
| 7           | Harmonic attraction   | Spatial movement     | Delay send         |
| 8           | Activity              | Randomness           | Reverb send        |

Faders control the relative levels of eight species groups.

Unused species groups remain inactive until implemented.

#### Visualisation

Display a living field of organisms.

- Size represents energy.

- Colour represents species.

- Movement represents spatial behaviour.

- Connections represent active relationships.

- Fading represents ageing or death.

- Background changes represent environmental conditions.

Visual relationships must correspond to actual musical behaviour.

#### Performance objective

The performer should be able to create an ecosystem, influence its development and then listen while it evolves autonomously.

The instrument should support both sparse, almost silent environments and dense, evolving ambient textures.

#### Minimum viable version

- 8 × 8 spatial field.

- Three organism species.

- Maximum 16 active organisms.

- Growth and decay.

- Neighbour influence.

- Basic reproduction and mutation.

- Stereo spatialisation.

- Launchpad LED feedback.

- Launch Control parameter mapping.

- Touchscreen-equivalent interaction.

### 7.2 SEDIMENT

#### Concept

An instrument that treats recorded sound as accumulated memory.

Incoming audio is continuously captured. The performer excavates, preserves, transforms and reintroduces fragments of the past.

Older recordings may gradually degrade, become fragmented or change character.

#### Musical behaviour

Maintain a rolling audio buffer.

Provide:

- Continuous recording.

- Time-based navigation.

- Fragment extraction.

- Granular playback.

- Reverse playback.

- Variable playback speed.

- Looping.

- Time stretching through granular processes.

- Pitch transformation.

- Fragment preservation.

- Layering.

- Controlled resampling.

Initially use a configurable rolling buffer of approximately 120 seconds.

Longer recording durations can be introduced after memory and storage testing.

Preserved fragments must not be overwritten when the rolling buffer wraps.

#### Launchpad interaction

The grid represents layers of recorded history.

- Top row represents the most recent material.

- Lower rows represent progressively older material.

- Columns select subdivisions of each time region.

- Press a pad to activate a fragment.

- Hold a pad to sustain playback.

- Pressure changes prominence or grain density.

- Modifier plus pad preserves a fragment.

- Multiple pads activate multiple layers.

The screen must clearly communicate the time range represented by each pad.

#### Launch Control mapping

| **Channel** | **Top encoder**   | **Middle encoder** | **Bottom encoder** |
|-------------|-------------------|--------------------|--------------------|
| 1           | Age offset        | Playback movement  | Grain size         |
| 2           | Fragment duration | Position drift     | Grain density      |
| 3           | Playback speed    | Pitch drift        | Filtering          |
| 4           | Direction         | Timing randomness  | Saturation         |
| 5           | Erosion           | Grain scatter      | Diffusion          |
| 6           | Resampling amount | Stereo movement    | Feedback           |
| 7           | Layer persistence | Modulation depth   | Delay send         |
| 8           | Memory activity   | Modulation speed   | Reverb send        |

Faders control eight independent fragment layers.

#### Visualisation

Display recorded sound as geological layers.

- New audio enters the top of the display.

- Older audio gradually moves downward.

- Waveform or spectral information represents recorded material.

- Active fragments are highlighted.

- Preserved fragments remain visibly distinct.

- Erosion changes the visual character of material.

The geological metaphor should reflect actual buffer age and processing rather than decorative animation.

#### Performance objective

Allow a performer to capture the sounds of a live environment and transform them into a new musical layer.

A performer should be able to retrieve sounds from earlier in a performance without interrupting current recording.

#### Minimum viable version

- Stereo rolling audio buffer.

- Four simultaneous playback layers.

- Fragment selection through Launchpad and screen.

- Variable playback speed.

- Reverse.

- Granular playback.

- Preservation of fragments.

- Visual timeline.

- Input and output monitoring.

### 7.3 ORBITAL

#### Concept

A musical environment governed by simulated physical movement.

Sound-producing objects move through a virtual space. Their trajectories, relationships and encounters create musical events.

#### Musical behaviour

Each object may have:

- Position.

- Velocity.

- Mass.

- Attraction.

- Repulsion.

- Orbit.

- Sound source.

- Pitch.

- Energy.

- Event probability.

Musical events can be generated through:

- Crossing defined regions.

- Approaching another object.

- Collisions.

- Completing an orbit.

- Passing near a gravitational centre.

- Changes in velocity.

- Changes in distance between objects.

Continuous sound parameters may also respond to movement.

Examples:

- Horizontal position controls panning.

- Velocity influences amplitude or brightness.

- Distance influences filtering.

- Orbital period determines event frequency.

- Mass influences pitch register or sound duration.

Provide mechanisms to prevent excessive event density.

#### Launchpad interaction

The grid represents physical space.

- Press an empty location to introduce an object.

- Press an occupied location to select an object.

- Pressure changes force or energy.

- Modifier plus pad creates an attractor.

- Alternative modifier creates a repulsor.

- Long press removes an object or force.

- LEDs indicate object locations and active regions.

#### Launch Control mapping

| **Channel** | **Top encoder**     | **Middle encoder**    | **Bottom encoder** |
|-------------|---------------------|-----------------------|--------------------|
| 1           | Gravity             | Object speed          | Brightness         |
| 2           | Attraction          | Orbital eccentricity  | Resonance          |
| 3           | Repulsion           | Trajectory drift      | Pitch range        |
| 4           | Friction            | Directional variation | Envelope           |
| 5           | Collision strength  | Event probability     | Filtering          |
| 6           | Object mass         | Event density         | Texture            |
| 7           | Harmonic constraint | Spatial movement      | Delay send         |
| 8           | Global activity     | Simulation speed      | Reverb send        |

Faders control eight sound-producing objects or object groups.

#### Visualisation

Display:

- Objects.

- Trajectories.

- Orbital paths.

- Attractors.

- Repulsors.

- Collision events.

- Energy and movement.

Provide a visually clear distinction between objects and forces.

#### Performance objective

Allow the performer to construct a moving musical system and influence its behaviour without directly sequencing every note.

Support slow ambient movement and more rhythmically active experimental electronic music.

#### Minimum viable version

- Eight moving objects.

- One gravitational centre.

- Attraction and repulsion.

- Boundary handling.

- Collision or proximity events.

- Two sound-producing voice types.

- Stereo spatialisation.

- Real-time trajectory visualisation.

External MIDI output can be introduced later.

### 7.4 PRISM

#### Concept

An instrument that decomposes incoming sound into frequency regions and allows each region to be transformed independently.

Rather than processing a complete sound uniformly, the performer interacts with its spectral components.

#### Musical behaviour

Support:

- Live audio input.

- Sample playback as an alternative input.

- Frequency analysis.

- Independent frequency-band processing.

- Spectral freezing.

- Spectral smearing.

- Pitch transformation.

- Rhythmic gating.

- Band-specific feedback.

- Stereo redistribution.

Use eight frequency regions, provisionally:

| **Band** | **Approximate range** |
|----------|-----------------------|
| 1        | 20–80 Hz              |
| 2        | 80–160 Hz             |
| 3        | 160–320 Hz            |
| 4        | 320–640 Hz            |
| 5        | 640 Hz–1.25 kHz       |
| 6        | 1.25–2.5 kHz          |
| 7        | 2.5–5 kHz             |
| 8        | 5–20 kHz              |

These are initial musical divisions, not mandatory fixed crossover values.

Choose appropriate filter-bank and FFT-based processing techniques for individual operations.

#### Launchpad interaction

Rows represent frequency bands.

Columns represent processing operations:

| **Column** | **Operation** |
|------------|---------------|
| 1          | Original      |
| 2          | Freeze        |
| 3          | Stretch       |
| 4          | Pitch shift   |
| 5          | Smear         |
| 6          | Pulse         |
| 7          | Scatter       |
| 8          | Regenerate    |

Initially, each frequency band supports one selected processing operation at a time.

More complex combinations may be introduced later.

Pressure adjusts the intensity of the selected process.

LED brightness indicates spectral energy.

#### Launch Control mapping

Each channel corresponds to one frequency band.

| **Control**    | **Function**               |
|----------------|----------------------------|
| Top encoder    | Processing intensity       |
| Middle encoder | Movement or modulation     |
| Bottom encoder | Timbre or spatial position |
| Fader          | Band output level          |
| Upper button   | Select band                |
| Lower button   | Mute band                  |

Detailed operation-specific parameters should be accessible through the touchscreen.

#### Visualisation

Display:

- Real-time spectrum.

- Eight frequency regions.

- Input energy.

- Output energy.

- Frozen spectral material.

- Active processing operations.

- Spatial distribution.

Provide meaningful feedback even when the incoming sound is quiet.

#### Performance objective

Allow the performer to separate, reshape and recombine the internal structure of sound.

A voice, guitar, field recording or another performer’s instrument should become material for an evolving spectral composition.

#### Minimum viable version

- Eight-band audio analysis and separation.

- Independent band levels.

- Band muting.

- Band filtering.

- Stereo positioning.

- Spectral freeze proof of concept.

- Real-time spectrum display.

Introduce advanced FFT transformations individually after profiling CPU usage and latency.

### 7.5 RESONANCE

#### Concept

A virtual acoustic sculpture consisting of interconnected resonating objects.

The performer excites the sculpture through touch, sound or external audio. Energy travels through the structure and produces evolving acoustic responses.

#### Musical behaviour

Use physical modelling and modal synthesis to create resonant materials.

Possible materials:

- Wood.

- Glass.

- Metal.

- Strings.

- Membranes.

- Ceramic.

- Stone-like structures.

- Imaginary acoustic materials.

These are artistic approximations rather than claims of scientifically exact physical simulation.

Each resonating point may have:

- Fundamental frequency.

- Harmonic or inharmonic modes.

- Damping.

- Excitation level.

- Coupling strength.

- Material.

- Stereo position.

Excitation sources:

- Impulse.

- Pluck.

- Noise burst.

- Continuous friction-like excitation.

- External audio.

- Energy transferred from neighbouring resonators.

Feedback and coupling must be bounded to maintain stability.

#### Launchpad interaction

The 8 × 8 matrix represents the resonating sculpture.

- Press a pad to excite a point.

- Velocity controls initial excitation.

- Pressure sustains or changes excitation.

- Adjacent pads influence neighbouring resonators.

- Modifier plus pad changes material.

- Long press damps or silences a point.

LEDs show the movement and decay of resonant energy.

#### Launch Control mapping

| **Channel** | **Top encoder**    | **Middle encoder**   | **Bottom encoder** |
|-------------|--------------------|----------------------|--------------------|
| 1           | Tension            | Energy movement      | Brightness         |
| 2           | Damping            | Coupling             | Resonance          |
| 3           | Stiffness          | Energy transfer      | Harmonicity        |
| 4           | Excitation         | Modulation depth     | Noise              |
| 5           | Material character | Frequency drift      | Filtering          |
| 6           | Decay              | Spatial movement     | Saturation         |
| 7           | Pitch structure    | Interaction strength | Delay send         |
| 8           | Global energy      | Random variation     | Reverb send        |

Faders control eight material groups or regions.

#### Visualisation

Display an interconnected acoustic structure.

- Nodes represent resonating points.

- Connections represent coupling.

- Brightness represents energy.

- Pulsation represents excitation.

- Fading represents damping.

- Colour represents material.

The visualisation should make it possible to observe how energy travels through the sculpture.

#### Performance objective

Create the experience of playing an acoustic object that could not exist physically.

The instrument should respond to delicate interventions and support sustained, complex resonances.

#### Minimum viable version

- Sixteen active resonating points within the grid.

- Three material types.

- Impulse and noise excitation.

- Adjustable damping.

- Limited neighbour coupling.

- External audio excitation.

- Stereo positioning.

- Visual energy feedback.

Expand towards 64 points only if performance and stability allow.

#### Rhythm mode (Roy's idea, R12; a mode of RESONANCE, agreed; details in the RESONANCE proposal)

Roy (2026-12-06): "not a conventional drum machine, but something that can fill that
role ... takes human interactions, hits and touches on the launchpad and builds them
into complex and evolving patterns that have a generative and developmental nature.
Think idm, aphex twin, autechre, four tet, burial, boards of Canada etc. ratchets,
glitches, spiders crawling across a drum skin in the rain." It should lean towards
crisp hits, clicks, snaps and beats, in contrast to the washy, ambient, diffused sounds
of the other instruments, while RESONANCE still acts as described above.

Agreed fit (Roy, 2026-12-06: "Agree this is a mode within Resonance rather than a separate instrument"): a **mode of RESONANCE**, not a separate
instrument. Roy prefers growing existing instruments over adding samey new ones, and
the two halves share their core: struck membranes, wood, metal and glass resonators are
already percussion; the difference is very short excitations, high damping and time.
In Rhythm mode:

- **The sculpture becomes the kit.** Each point is a small resonator tuned and damped
  for a crisp hit (skin, click, snap, tick, metal), so it sounds like percussion
  without being a drum sample.
- **Your hits are the seed.** Pads played in time are remembered as a loop (on the
  shared clock, 5.7). It is not quantised hard: a little of your timing stays.
- **It develops by itself.** Generative rules act on the loop: ratchets (a hit splits
  into fast repeats), probability and dropout, displacement (hits drift off and back on
  the beat), glitch (stutters, reversed tails, sudden gaps), and energy crawling to
  neighbouring points through the coupling, so a hit sets off small runs across the
  grid ("spiders on a drum skin"). A Development knob sets how far it strays from what
  you played; a press brings it back.
- **Rain**: an optional sparse, random scatter of tiny hits under everything.
- **Shared sample library (5.2):** short sounds from the library can be the exciter
  (their attack strikes the resonator) or be cut into micro-hits; Roy's own recordings
  become clicks and snaps with the same patterns.
- **With other instruments:** it suits the background bed (AD-49), e.g. a pattern
  developing behind ORBITAL or SEDIMENT, and SEDIMENT can record it.

Open for the proposal: how much of the grid is the pattern versus the sculpture, how
loops are cleared and kept, and whether the clock follows tap tempo or an external
clock.

## 8. User interface design

#### Home screen

Display five selectable instruments.

Each instrument should have a distinct animated preview and visual identity.

Suggested colour palettes:

| **Instrument** | **Palette**                       |
|----------------|-----------------------------------|
| MYCELIUM       | Moss green, muted organic colours |
| SEDIMENT       | Earth, ochre and warm grey        |
| ORBITAL        | Deep blue and pale cyan           |
| PRISM          | Violet and spectral colours       |
| RESONANCE      | Stone, ivory and metallic tones   |

#### Performance screen

Prioritise the instrument visualisation.

Approximate layout:

- 70–80% instrument visualisation.

- 10–20% contextual controls.

- Remaining space for system status and navigation.

Persistent information should include:

- Active instrument.

- Current preset.

- Input level.

- Output level.

- Recording status.

- Connected controllers.

- Audio engine status.

Additional controls should appear contextually rather than occupying permanent screen space.

#### Interface principles

- Dark, restrained visual design.

- High contrast where readability requires it.

- Minimal text during performance.

- Large touchscreen targets.

- No decorative animation unrelated to instrument behaviour.

- Smooth visual feedback.

- Adjustable visual refresh rate.

- Fullscreen operation on Raspberry Pi.

- Windowed and fullscreen operation on Mac.

- Responsive scaling for different display resolutions.

- Mouse and touch compatibility.

The application should remain usable if the visualisation is disabled to conserve processing power.

## 9. Performance and reliability

BIOME is intended for live performance. Reliability takes priority over adding features.

#### Audio requirements

- No audio processing on the GUI thread.

- Bounded voice counts.

- Bounded feedback.

- Smoothed parameter changes.

- Safe audio server startup and shutdown.

- Audio dropout monitoring where supported.

- No uncontrolled volume increases.

- No clicks during ordinary parameter changes.

- Graceful handling of missing audio devices.

- Emergency mute available at all times.

#### System requirements

- Monitor CPU and memory usage.

- Monitor available storage.

- Monitor temperature on Raspberry Pi where supported.

- Limit graphical workload independently of audio workload.

- Avoid excessive MIDI messages.

- Release resources when switching instruments.

- Handle corrupted or incompatible presets gracefully.

- Recover safely from audio server failure.

- Avoid requiring internet access during performance.

#### Performance profiles

Provide configurable quality profiles:

| **Profile**  | **Purpose**                                  |
|--------------|----------------------------------------------|
| Development  | Debugging and detailed diagnostics           |
| Standard     | Normal performance                           |
| High quality | More voices and higher processing complexity |
| Low power    | Reduced processing and visual workload       |

The Raspberry Pi should use a profile established through benchmarking, not assumptions about its processing capacity.

## 10. Development stages

Development must be incremental. Each stage should produce a usable, testable application.

Do not implement all five instruments simultaneously.

#### Stage 0: Technical validation

Objectives:

- Confirm macOS compatibility.

- Install and launch SuperCollider.

- Establish Python-to-SuperCollider OSC communication.

- Generate and control a basic synthesiser.

- Test audio input and output.

- Detect both Novation controllers.

- Receive pad, encoder and fader messages.

- Send LED feedback to Launchpad.

- Establish a basic Qt interface.

- Confirm the proposed dependencies are available for Raspberry Pi OS ARM64.

Deliverable:

A small technical demonstration proving that the architecture works.

Acceptance criteria:

- Audio plays reliably.

- A Launchpad pad triggers a sound.

- A Launch Control encoder changes a sound parameter.

- The application sends visual feedback to the Launchpad.

- The screen displays relevant parameter changes.

- Audio remains stable during GUI interaction.

#### Stage 1: Common framework

Implement:

- Repository structure.

- Application lifecycle.

- Mode selector.

- Instrument base class.

- Audio server management.

- MIDI management.

- Parameter registry.

- Controller mapping system.

- Basic presets.

- Global volume and limiter.

- Basic diagnostics.

- Mouse and touchscreen interaction.

- Placeholder entries for all five instruments.

Deliverable:

BIOME launches as a coherent application with a functional shared framework.

#### Stage 2: MYCELIUM

Implement the minimum viable MYCELIUM instrument.

Focus on:

- Musically interesting organism behaviour.

- Distinct sound species.

- Meaningful visualisation.

- Controller integration.

- Stable long-duration operation.

- Preset saving and recall.

Deliverable:

The first complete BIOME instrument.

Do not move to Stage 3 until MYCELIUM is sufficiently enjoyable to play.

#### Stage 3: SEDIMENT

Implement:

- Audio capture.

- Rolling buffers.

- Fragment management.

- Granular playback.

- Fragment preservation.

- Layer mixing.

- Time-based visualisation.

Extend the shared framework where necessary.

Deliverable:

A second complete instrument that can interact with external audio.

#### Stage 4: ORBITAL

Implement:

- Physics simulation.

- Object management.

- Musical event generation.

- Spatialisation.

- Trajectory visualisation.

- Controller interaction.

Deliverable:

A playable physics-driven generative instrument.

#### Stage 5: RESONANCE

Implement:

- Modal resonators.

- Material models.

- Excitation.

- Controlled coupling.

- External audio interaction.

- Energy visualisation.

Deliverable:

A playable virtual acoustic sculpture.

#### Stage 6: PRISM

Implement:

- Frequency-band analysis.

- Independent band processing.

- Spectral freeze.

- Additional spectral transformations.

- Real-time visualisation.

Introduce complex processing incrementally.

Deliverable:

A playable spectral transformation instrument.

#### Stage 7: Performance refinement

Implement and refine:

- Global modulation matrix.

- Shared effects.

- Recording and export.

- Controller soft takeover.

- Preset management.

- Instrument transitions.

- Sample library.

- Touchscreen workflows.

- Error recovery.

- Performance profiles.

Conduct extended improvisation sessions and address usability problems.

#### Stage 8: Raspberry Pi deployment

Only begin once the Mac version is stable and the target hardware has been selected.

Tasks:

- Install Raspberry Pi OS.

- Validate audio interface compatibility.

- Configure audio devices.

- Configure touchscreen.

- Install application dependencies.

- Benchmark each instrument.

- Adjust voice counts and processing quality.

- Test cooling and power requirements.

- Configure automatic startup.

- Test controller hot-plugging.

- Test safe shutdown.

- Test offline operation.

- Test extended live performance.

Deliverable:

A self-contained hardware instrument that boots directly into BIOME.

#### Stage 9: Optional future development

Potential additions:

- Multiple simultaneous instruments.

- Shared audio memory between modes.

- Cross-instrument modulation.

- External MIDI generation.

- MIDI input from external sequencers.

- Additional instrument modules.

- Networked performance.

- OSC control from external applications.

- Multichannel audio output.

- Generative preset morphing.

- Long-form autonomous composition.

- Headless performance.

- Export of visual performance data. Now planned as BIOME / FRAMED (R14): an optional
  audience visualiser, after all instruments are ready and only when Roy asks.

These are possibilities, not requirements for the initial release.

## 11. Testing strategy

Each development stage should include technical and musical testing.

#### Technical tests

- Application startup and shutdown.

- Audio server startup and shutdown.

- MIDI device connection and disconnection.

- Parameter range validation.

- Preset save and recall.

- Instrument activation and deactivation.

- Resource cleanup.

- Audio recording.

- Missing sample handling.

- Missing controller handling.

- Sustained operation.

- CPU and memory monitoring.

#### Musical tests

For each instrument, assess:

- Can it produce interesting sounds within 30 seconds?

- Can it produce sparse and dense musical textures?

- Can the performer understand the relationship between action and sound?

- Does it reward gradual intervention?

- Can it sustain interest for 20 minutes?

- Can it be played without constant screen interaction?

- Can it respond sensitively to another musician?

- Can the performer recover from an undesirable sonic state?

- Does it have a distinctive identity compared with the other instruments?

- Does its generative behaviour remain musically useful?

Conduct at least one extended stability test before considering a mode ready for live performance.

Do not confuse technical functionality with musical usefulness.

## 12. Instructions for Claude

Act as an experienced creative audio software engineer, electronic instrument designer and technical collaborator.

Use this specification as the primary design reference for BIOME.

#### Development rules

1.  Do not attempt to implement the entire specification in one development session.

2.  Begin with Stage 0.

3.  Identify technical assumptions before implementation.

4.  Verify relevant hardware protocols and software APIs against documentation.

5.  Do not invent unsupported MIDI messages, hardware capabilities or library functions.

6.  Keep platform-specific code separate.

7.  Avoid hard-coded MIDI assignments outside controller configuration files.

8.  Keep the audio engine independent of the graphical interface.

9.  Prioritise stable audio and musical interaction over decorative features.

10. Maintain backwards compatibility with existing presets where practical.

11. Avoid unnecessary rewrites of working components.

12. Preserve the modular architecture.

13. Include clear comments where behaviour is not obvious.

14. Provide reproducible installation instructions.

15. Add tests for important framework behaviour.

16. Update DEVELOPMENT.md and CHANGELOG.md after each stage.

17. Report limitations and incomplete functionality explicitly.

18. Do not mark a feature as tested unless it has actually been tested.

19. Request user testing at meaningful milestones.

20. Obtain agreement before making substantial changes to the instrument’s design philosophy.

#### Working method

For each development stage:

- Review the current repository.

- Explain the proposed implementation.

- Identify dependencies and risks.

- Implement the smallest coherent working version.

- Provide installation and launch instructions.

- Provide a short manual testing procedure.

- Document what works and what remains incomplete.

- Stop for evaluation before expanding the scope.

Maintain a distinction between implemented, experimentally implemented, planned and deferred features.

#### Initial assignment

Begin by reviewing this specification.

Do not build all five instruments.

First:

1.  Evaluate the proposed technology stack.

2.  Identify macOS and Raspberry Pi compatibility risks.

3.  Propose any necessary architectural revisions.

4.  Define the Stage 0 technical demonstration.

5.  Create the initial repository structure.

6.  Provide Mac installation instructions.

7.  Implement the smallest working audio, MIDI and visual integration test.

The initial demonstration should allow the user to:

- Launch BIOME on a Mac.

- Hear a simple sustained synthesiser voice.

- Trigger or release the voice using a Launchpad pad or on-screen control.

- Change pitch, filter, amplitude and modulation using Launch Control XL.

- See corresponding changes on screen.

- Receive appropriate LED feedback on Launchpad.

- Exit the application cleanly.

Once this is working reliably, proceed to the common framework and subsequently MYCELIUM.

The long-term goal is not simply to complete a software project. It is to create a distinctive, reliable and musically rewarding physical instrument.

