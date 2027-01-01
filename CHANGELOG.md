# CHANGELOG

## 0.12.70a1: Musical memory, stage E4: scenes may keep the scrapbook, player guide (Roy said yes 2027-01-01; waiting for his mini test)
- A scene now saves a copy of the scrapbook (up to 60 moments spread over the whole past, about 20 KB). New setting **Scenes keep the memory** (`memory.scenes`, Off by default; System page and iPad Climate tab; not stored in scenes). On, a scene recall replaces the scrapbook with the scene's (old moments keep their age); a scene with no memory leaves it alone. Damaged entries in a scene file are skipped. Scenes saved before this have none.
- New docs/MEMORY-player-guide.md describing the whole of musical memory (switches, what is kept, how a memory comes back, scenes, test-only fast switch). The manual PDF is not rebuilt for 0.12.70 yet.
- Tests: tests/test_memory_scenes.py (7 new).

## 0.12.60a1: Musical memory, stage E3: ORBITAL and RESONANCE replay (Roy said go 2026-12-31; waiting for his listening test)
- The scrapbook now also writes down ORBITAL's recent notes (family, scale step, octave, pan) and RESONANCE's recent strikes (object, velocity, place), from the last 40 s of each moment. Strikes from loops and Rain count; memory replays and sympathetic strikes do not.
- A replay picks one instrument at random from those that are playing, not muted, have remembered notes and pass their own check (MYCELIUM: field not empty; ORBITAL: has objects), then changes the memory as before (moved by a fifth, octave or third in the current Scale, thinned to 30 to 60%, at most 3 notes, slowed). Only one replay at a time. All the other gates are as in E2 (calm climate, no weather, DSP under 40%, no scene change, Settle ends it).
- ORBITAL: up to three soft notes in the families' own voices, with longer decay (1.5x, slower), 3 to 7 s apart, kept within the note-voice budget (it leaves 4 voices free for the real notes).
- RESONANCE: up to three soft strikes (never above half velocity), 2 to 5 s apart, through the instrument's own strike path (so Rhythm-mode kits are used when Rhythm is on). Marked as replay: no Struck or Remembering signal, not recorded into a loop.
- Log and status line name the instrument and what was changed; when it waits, the reason covers all three instruments.
- Tests: tests/test_replay_e3.py (11) and the E2 tests adapted. Not tested: how it sounds and DSP on the mini (a 45 to 60 minute soak is step 7 of the test).

## 0.12.52a1: a replay that is due but cannot play now says why (Roy 2026-12-30: no replay seen in 20 minutes)
Log line "Memory: a replay is due but waiting: <reason>." when the first or next replay is due and a gate stops it, said when the reason changes and again at most every 2 minutes, plus the same text on the status line. Gates are unchanged. Reasons: MYCELIUM not playing or muted, empty field, a replay still sounding, scene change, DSP at 40% or more (shows the value), weather running, lively climate, or no old enough moment with MYCELIUM notes (shows counts).

## 0.12.51a1: TEST ONLY fast memory switch (Roy 2026-12-30: "is there any way so it doesn't need to wait so long")
New setting **TEST ONLY: fast memory** (`memory.fast`, Off by default, System page and iPad Climate tab). On: a moment is kept every 6 to 10 s, the first replay comes 30 to 50 s after Musical memory is switched On, replays are 1 to 2 minutes apart, and a memory only 45 s old can be used. Every safety rule is unchanged. Not stored in scenes or presets.

## 0.12.50a1: Musical memory, stage E2: MYCELIUM replay (Roy said yes 2026-12-30 after testing E1; waiting for his listening test)
E1 (0.12.40a1) is merged to main as PR 52. Now the scrapbook can bring a memory back, on MYCELIUM only, when Musical memory is On.
- The scrapbook now also writes down MYCELIUM's up to 8 strongest grown organisms (square and energy) in each moment.
- Rare: first replay 5 to 10 minutes after switching On, then 5 to 10 minutes apart (7 to 13 at Strength 0, 3.5 to 7 at full). Only when MYCELIUM is playing and not muted, no weather is running, no scene change is going on, DSP is under 40% and the climate is calm (Energy, Density, Rate not high). Otherwise it tries again soon.
- It picks a moment at least 5 minutes old (10 to 40 minutes old and calm ones favoured), moves it by a fifth, an octave or a third (up or down) in steps of the current Scale, so it is in your current Key and Scale, thins it to 30 to 60% of the notes (at most 3), and slows it to half to two thirds speed.
- The notes play as quiet slow Bloom voices (the ordinary lite or warm Bloom synth, no new synth), a few seconds apart, fading in over about 10 seconds, held for about a minute, released over 12 seconds. They are not organisms: no spreading, fighting, pad lights or saving. Strength sets their loudness and how often.
- Shown on screen: the log and the status line say what was done ("playing back a moment from 14 min ago: moved up a fifth, kept 2 of 5 notes, slowed to 60% speed"), and afterwards "Last replay: ...".
- Settle, a scene recall, switching Off, switching instrument and a server restart all end any echo.
- Tests: tests/test_replay.py (10). Not tested: how it sounds and DSP on the mini.

## 0.12.40a1: Musical memory, stage E1: the silent scrapbook (Roy said go 2026-12-29; waiting for his mini test)
Plan: /mnt/project-files/ecosystem/musical-memory-plan.md. This build only keeps notes; it plays nothing.
- New settings **Musical memory** (`memory.on`, Off or On, default **Off**) and **Memory strength** (`memory.strength`, 0 to 1, default 50%; not used until the replay builds) on the System page and the iPad Climate tab. Shared settings, not stored in scenes or presets.
- When On, every 20 to 30 seconds BIOME writes down one small "moment" if something is playing: the four climate dials, Tempo, Key, Scale, which instruments were playing and a calm score (for later replays to favour calm moments). No audio, no notes yet (note summaries come with E2).
- Never during or just after a scene change, nor while the computer is busy (DSP 55% or more). Bounded at 200 moments: when full, every other one of the older half is dropped, so older times get sparser. Kept in memory for this run only, gone after a restart (Roy's default). Settle and scenes leave it alone; switching Off stops adding but keeps what is there.
- Status line: "Memory: remembering 37 moments." (System page and iPad Climate tab). It sends nothing to the sound engine and adds no synths.
- Tests: tests/test_scrapbook.py (9). Not measured: the mini.

## 0.12.30a2: Combined test build; recordings now default to ~/Music/BIOME/recordings (Roy 2026-12-29; old takes not moved)
(a1 was the same merge with the old folder.) (not tested on the mini)
Merges 0.12.0a5 (Warmth 50%, Gig Bright), 0.12.20a1 (stems, LCXL Record) and 0.12.1a1 (autonomous weather) on one branch for a single mini test. No new features. Architecture note numbers: stems AD-59, autonomous weather renumbered AD-60.

## 0.12.1a1: Autonomous weather (D2) (waiting for Roy's mini test)
Roy asked for the outstanding Living Ecosystems tasks overnight. New setting **Autonomous weather** (`weather.auto`, Off or On, default **Off**; System page and iPad Climate tab). On, BIOME now and then starts a weather by itself, always the ordinary Weather (same swell, hold and recede):
- Rare: first one 10 to 20 minutes after switching on, then 15 to 30 minutes after each ends. Only Bloom, Stillness or Frost; never Storm. Its Intensity is 70% of the Weather intensity setting.
- Never during or within a minute of a scene change or an instrument swap, never while the computer is busy (DSP 55% or more; it waits 30 s and tries again), never while you have a weather running (it keeps out of your way).
- Settle or a scene recall ends it and restarts the quiet time. Switching it Off lets the running weather finish. It does not set any dial of yours and adds no synths. Not stored in scenes.

## 0.12.20a1: Stem recording, stage 1 (Roy approved 2026-12-28; not tested on the mini)
Roy asked for one recorded file per instrument instead of one combined file. Proposal: /mnt/project-files/stems/stem-recording-proposal.md. Roy chose pre-fader, 24-bit, off by default behind a System-page switch; the FX return stem (stage 2) waits.
- New System-page switch **Record stems** (setting `recordings.stems`, off by default). When on, the next REC take is a folder, `~/Music/BIOME Recordings/BIOME <date> <time>/`, holding `Master.wav` (as before) plus one 24-bit stereo WAV per instrument (MYCELIUM, SEDIMENT, ORBITAL, RESONANCE, PRISM), all started on the same sample so they line up in a DAW. A stem that never sounded is deleted at the end; `take.txt` lists each stem's highest level. A stem that reached full scale is reported in the log.
- Stems are taken before the mixer level, mute and solo (so you can rebalance in the DAW), before the shared reverb and delay, and before the safety limiter. The master file is what you heard.
- Background and extra instruments get their own stem like the front one. A scene recall that moves an instrument to another lane, or two copies of one instrument overlapping while a scene blends, still land in one stem (the stem is per instrument, not per lane).
- Launch Control XL 3: the Record button now starts and stops the master recording (and stems), lit red while recording. (Roy 2026-12-28; the Launchpad has no free button, so none is mapped.) Its MIDI number comes from the device file and has not been confirmed on Roy's unit.
- Safety: stems start only with 8 GB free; the take (master and stems together) stops below 2 GB free, at the 2-hour limit, or if the master ends for any reason. A server restart ends the take as before.
- Engine: `biome_lane` also writes to a stem bus (`stem_out`; the spare bus nothing reads while stems are not recorded, so the sound is unchanged with the switch off); new `biome_stem_rec` (DiskOut and a running peak report). Five stem buffers (900 to 904), 1 MB each, not in scsynth's real-time memory.
- Tests: tests/test_stems.py (9, including one against a real scsynth). Not measured: DSP and disk behaviour on the mini.

## 0.12.0a5: Warmth 50% everywhere, Gig preset also Bright (not tested on the mini)
Roy, after trying 0.12.0a4: "lets have warmth at 50% everywhere as a starting point", and yes to the Gig preset also setting the projector Brightness.
- MYCELIUM Warmth now defaults to **50%** (a4 made it 100%), and all seven factory MYCELIUM presets name Warmth 50% (they said 0%). Saved scenes and your own saved presets keep what they stored. Any preset you load gives Warmth 50% if it is a factory one.
- The **Gig preset** (System page and iPad) now also sets the visuals **Brightness to Bright**, and tapping it again puts back the Brightness you had, along with the other visuals settings.

## 0.12.0a4: Climate reach defaults to 2x
Roy tested 0.12.0a3 and chose 2x. The default of `climate.reach` is now 2x (it was 1x), so the climate and weather lean the instruments twice as far as in 0.12.0a2 unless you turn it down; 1x gives the old strength. Scenes still do not store it. **MYCELIUM Warmth now defaults to 100%** (it was 0%). Saved scenes and presets keep their own value (every factory preset names Warmth 0, so loading one still sets it to 0): only a fresh start, and a MYCELIUM with no scene or preset loaded, begins at full Warmth. Full Warmth uses MYCELIUM's fuller drone, mist and bloom voices, which cost a little more DSP than the plain ones.

## 0.12.0a3: Climate reach and a readout of what the climate is doing (tested by Roy on the mini, 2026-12-28)
Roy tested Weather 0.12.0a2 (merged, PR 46, main = 0.12.0a2; the clicks he heard earlier were the sound device, the BRIO fallback) and asked for the climate to be easier to hear.
- New setting **Climate reach** (`climate.reach`, 0.5x to 2x, default 1x = as before; System page and iPad Climate tab): how far the climate and weather lean every instrument's settings. At 2x the leans, and the climate's cap, are doubled. It is a listening aid and is not stored in scenes.
- A line under the Connections status (System page and iPad) says what the climate is doing to the instrument in front: its three biggest leans, for example "Climate is leaning MYCELIUM: Population +12%, Spread +9%, Buildup +8%." (percent of each setting's range). It says so if nothing is being leaned.

## 0.12.0a2: Weather stronger, Intensity pads (tested by Roy on the mini, 2026-12-27)
Roy's test of 0.12.0a1: works, subtle, Storm clearly livelier than Stillness, Intensity was already at the top. He asked for four Intensity levels as pads on the Climate page's bottom row, next to the four weather pads.
- Weather is 1.5 times stronger at the same Intensity (`WEATHER_GAIN`), and while weather blows every lean is up to 1.5 times larger (`WEATHER_BOOST`) and a setting may be leaned 0.15 further than the climate's own 0.35 cap (to 0.5 at most; `WEATHER_CAP_EXTRA`). Both ease in and out with the weather. Your own dials are unchanged.
- Launchpad Climate page, bottom row: pads 1 to 4 are still Bloom, Stillness, Frost, Storm; pads 5 to 8 are Intensity at a quarter, half, three quarters and full (lit up to the current level). Because they replace the old Settle pads, **Settle is now a hold of 1.5 seconds on any bottom-row pad** (a short tap does the pad's own job). Dials can still be set to the centre by pressing the middle row.
- Launch Control fader 5 and the sliders on the System page and iPad still set Intensity continuously.

## 0.12.0a1: Living Ecosystems Stage D: Weather (tested by Roy on the mini, 2026-12-27)
Roy approved the plan ("follow your suggestions") and tested Remembering (merged, main = 0.11.6a1).
- **Weather** = slow excursions on top of the climate. Four: **Bloom** (livelier, fuller), **Stillness** (thinner, softer, steadier), **Frost** (slow and holding: Rate and Energy down, a little steadier), **Storm** (the liveliest: Energy and Rate up, Stability down, still within the climate's own caps). Each swells over 60 s, holds 90 s and recedes over 60 s by itself, then the selector returns to Clear.
- It adds a small offset to the four climate dials (never to your own dials), so every instrument answers through its own climate response at its own pace (MYCELIUM slowly, RESONANCE faster). No per-instrument code. One weather at a time: asking for another lets the first go over 20 s while the new one swells.
- Controls: setting **Weather** (Clear, Bloom, Stillness, Frost, Storm) and **Weather intensity** (0 to 1, default 0.5) on the System page and the iPad Climate tab. Launchpad Climate page: the first four pads of the bottom row are Bloom, Stillness, Frost, Storm (tap again to let go); **Settle** is now the other four pads of that row and also lets weather go. Launch Control, Climate page: fader 5 is Intensity.
- Rests when the computer is busy (DSP 55% or more), eased over a few seconds. Connections off does not stop it. A scene stores Intensity, never a weather in progress, and a recall lets any weather go over 8 s.
- The status line (System page, iPad) says what the weather is doing ("Weather: Bloom, 40% of Intensity 50%, easing in").

## 0.11.6a1: Remembering replay: fragments of the memory (tested by Roy on the mini, 2026-12-26)
Roy tested 0.11.5a2 ("can hear it now ... fairly quiet, but it's doing something") and asked that Remembering also bring back fragments of the external sample, not only act on itself. He chose: strikes play fragments of the memory (no fossils), from anywhere in it.
- New setting `connect.replay` ("Remembering replay", 0 to 1, default 0 = off; System page, iPad Climate tab, scenes). A strong hand strike on RESONANCE makes SEDIMENT play one soft fragment of its memory, 0.5 to 2 s long, from anywhere in what it has kept (so line in or whatever its source holds), fading in over 0.35 s and out over 0.9 s, at a low level, panned a little. Above 0.6 a second fragment follows about 1.5 s later.
- It works without the gate: it needs only RESONANCE and SEDIMENT playing, not SEDIMENT listening to RESONANCE, and it shares the same limits (once in 8 s, strike strength threshold, Connections, busy computer, mute). At most two fragments at once; nothing plays until about 3 s have been kept.
- A fragment is not a layer: it takes no layer button, moves no selection and edits no loop.
- The status line counts fragments replayed.

## 0.11.5a2: Remembering made visible (tested by Roy on the mini, 2026-12-26)
Roy's test of 0.11.5a1: hard RESONANCE hits did not seem to trigger SEDIMENT, with the source on the instrument and Remembering on. The cause could not be reproduced here (the tests pass with a stubbed audio server), so this build shows what Remembering sees instead of guessing.
- The status line now counts strikes heard, how many opened SEDIMENT's memory, how many were too soft or too soon, the last strike's force against what it needs, and says "gate OPEN now" while open.
- If SEDIMENT is not listening to RESONANCE it now says why: its source is the input, there is no other instrument, or it is hearing another instrument (SEDIMENT hears only the first other instrument playing, so with ORBITAL or MYCELIUM also playing it may not be hearing RESONANCE).
- Each opening is written to the log ("Remembering opened SEDIMENT's memory").

## 0.11.5a1: Living Ecosystems Stage C3: Remembering, RESONANCE and SEDIMENT (tested by Roy on the mini, 2026-12-26)
Roy tested Shelter 0.11.4a1 ("all working well, quite subtle, but think this is ok"; diagnostics clean); it is merged (PR 44, main = 0.11.4a1).
- **Remembering** (new setting `connect.remember`, 0 to 1, default 0 = off; System page and the iPad Climate tab): SEDIMENT's memory normally records its source all the time at its "Memory in" level. With Remembering up it rests lower (down to 15% of that level at full Strength) and a strong hand strike on RESONANCE opens it back to the full level for 1.5 to 3 seconds, so what SEDIMENT keeps is mostly the strikes and their ring.
- Bounded: a window opens at most once in 8 seconds (the gate is open at most about a third of the time); strikes caused by other instruments (Struck) and looped replays never open it; only a strong strike counts (velocity 0.7 at Strength 0, 0.4 at full); it rests when Connections are Off, the computer is busy (DSP 55% or more), either instrument is not playing or is muted. Only SEDIMENT's record level moves (its own 0.2 s lag, no clicks) and it is put back to the player's setting whenever Remembering rests or is switched off.
- It needs SEDIMENT's Memory source set to the other instrument, and that to be RESONANCE; otherwise the status line says "SEDIMENT is not listening to RESONANCE".
- RESONANCE now tells the signals board about each hand strike (not replays, not caused strikes). Scenes store the Strength.

## 0.11.4a1: Living Ecosystems Stage C2: Shelter, MYCELIUM and ORBITAL (not tested on the mini)
Roy tested 0.11.3a2 ("working now and sounds good"); it is merged (PR 43, main = 0.11.3a2). Branch claude/project-thread-9j02et restarted from main.
- **Shelter** (new setting `connect.shelter`, -1 to +1, default 0 = off; System page and the iPad Climate tab): how lively MYCELIUM's colony is (its organisms' energy, about 6 full ones is 100%, averaged over about 20 s) leans ORBITAL's own climate. **Positive = symbiosis**: a lively colony makes livelier orbits (Energy up, a little Density). **Negative = competition**: a lively colony calms the orbits (Energy down, steadier). One mechanism, two behaviours.
- It is a slow lean (eased over about 4 s) added to ORBITAL's climate after ORBITAL has followed the dials, so it works through the same ORBITAL settings the climate dials do (Activity, Collision, Pull, Attraction, Friction) and never beyond the climate's own 0.35 cap on a setting. Off, Strength 0, the master switch or either instrument stopping lets it go within a few seconds. It rests above 55% DSP.
- The status line says how it is doing ("Shelter is on (lively colony, livelier orbits): the colony is 62% lively") or why not.
- MYCELIUM now publishes its liveliness to the signals board (`Signals.set_level`); `Climate.step` takes a `local` lean from relationships. Scenes store the Strength (-1..1).
- Tests: 1411 pass.

## 0.11.3a2: Struck made clear (Roy's test of 0.11.3a1) (not tested on the mini)
Roy: ORBITAL's drone and occasional chimes played whatever the Struck fader and Connections switch were set to; Connections should be clearly on or off, and scenes should remember them.
- **Where the chimes came from:** almost certainly ORBITAL's own notes (its drone plus notes at close passes and orbits), not Struck. Struck can only ring RESONANCE, and 0.11.3a1 gave no sign when RESONANCE was not playing, nor when Struck had nothing to answer.
- **A status line says what is happening**, on the System page (above Scenes keep what's alive) and at the foot of the iPad Climate tab: "Struck is on: 12 strikes so far", "Struck is off (Strength 0)", "Struck waits: RESONANCE is not playing...", "...is muted in the mixer", "...is resting: the computer is busy", or "Connections are Off". The log also says so once a minute when Strength is up but RESONANCE is not there.
- **Clearly audible:** force is up to 0.8 of a full strike (was 0.5) and rises faster with Strength (Strength 1 is more than twice as strong as 0.25). Struck now also answers ORBITAL's own notes (a close pass, a whole orbit) at 60% of a collision's force, so it follows what you hear and not only the rarer collisions. Still at most about 2.5 strikes a second.
- **Scenes:** tested that Strength and Connections On/Off are saved and recalled. A scene saved before Connections existed now leaves them as they are (it used to switch Struck off, which would have looked like the setting not being remembered).
- Tests: 1394 pass.

## 0.11.3a1: Living Ecosystems Stage C1: signals board and the first relationship, Struck (not tested on the mini)
Roy approved Stages A and B (PR 42 merged, main = 0.11.2a1) and said "do the first idea first". Branch claude/project-thread-9j02et, restarted from main.
- New `biome/core/signals.py`: a short board where instruments post events, and a `Relationships` runner in the session tick. Every relationship obeys the same rules: Strength 0 is off (default), a master switch, a token-bucket rate limit, events older than 1.5 s dropped, at most two hops, nothing while DSP is over 55%, and nothing while either instrument is not playing or is muted.
- **Struck (ORBITAL to RESONANCE):** an ORBITAL collision (the same one that sounds) strikes RESONANCE where it happened: the two spaces are both 8 x 8 pads, so the collision's pad picks the object and the place on it. Force is at most half of a full strike times Strength, and a harder collision strikes a little harder. At most about two a second (a burst of three). The strike is a caused one: it is not recorded into a Rhythm loop and does not change the selected object, and it sets no sympathetic coupling going.
- Settings `connect.master` (Connections On/Off, default On) and `connect.struck` (Strength, default 0 = off): on the System page and the Climate tab of the iPad page. Scenes store them (`connect`); an older scene switches Struck off.
- Not built yet (one build each, after Roy's test): Shelter/Crowding (MYCELIUM to ORBITAL) and Remembering (RESONANCE to SEDIMENT).
- Tests: 1390 pass (tests/test_signals.py new). Audio and feel not tested.

## 0.11.2a1: Living Ecosystems Stage B: all five instruments, Launchpad Climate page, Launch Control, scenes (not tested on the mini)
Roy tested Stage A ("they seem to work") and said go for Stage B on 2026-12-25. Same branch, builds 0.11.1a1 (responses, scenes) and 0.11.2a1 (controllers, visuals).
- **RESONANCE, SEDIMENT, PRISM respond.** RESONANCE: global Energy, Ring (longer with Stability and Mass), Rain density, Development, Displacement and Random (only while you have them switched on), Energy movement. SEDIMENT: layer Scatter, Erosion (only if you use it), Loop drift, Loop speed, Fossil level, Morph time. PRISM: Lens amount, Freeze time, Blend time (only ever slower, never faster than your own), band amounts. Left out on purpose: RESONANCE Coupling, Rain and Evolve (they are switched by Rhythm mode or off by default), SEDIMENT Memory in (it is a level, not a capture rate), PRISM Speed (it changes pitch).
- **Climate never switches a feature on** (`WHEN_ON`) and never speeds up the smooth PRISM settings (`UP_ONLY`). PRISM is not told about leans (`climate_silent`): it reads its settings every pass, and telling it would un-silence it after All off.
- **Busy computer:** a Density above centre fades out between 50% and 60% DSP.
- **Scenes** store the four dials (`climate`) and recall them over the Swap fade; a scene saved before climate eases back to neutral.
- **Launchpad Climate page:** on the Instruments page a new pad after the last instrument opens it (the arrows and OK reach it too). Columns 1, 3, 5, 7 set Energy, Density, Stability, Rate (seven rows, the middle one neutral); columns 2, 4, 6, 8 show where the climate actually is (the instruments' own slow average). The bottom row settles everything. Pressing harder on a held pad pushes the dial towards its end and it eases back by itself on release (3 s at Rate 0, 6 s at -1, 1.5 s at +1); needs pressure switched on in the Launchpad's Setup (HARDWARE.md). Back returns to the Instruments page; the screen shows the System page.
- **Launch Control:** on the Climate page faders 1 to 4 are the dials (soft takeover, small detent at the centre); while playing, Shift plus the top knobs of strips 5 to 8.
- **Visuals:** `/state` has `climate`; the Tide gets up to a fifth brighter with Energy and its currents up to a third quicker with Rate (eased over about 12 s).
- Tests: 1380 pass (new: test_climate_page.py, scene and Stage B tests). Audio, pad feel and pressure on the real Launchpad are not tested.

## 0.11.0a1: Living Ecosystems, Stage A: climate dials, MYCELIUM and ORBITAL (not tested on the mini)
Roy approved the proposal's Stage A (/mnt/project-files/ecosystem/ecosystem-proposal.md) on 2026-12-25. Branch claude/project-thread-9j02et, off main 0.10.89a1. No controller work yet (the Launchpad Climate page is Stage B).
- Four shared dials, `climate.energy`, `climate.density`, `climate.stability`, `climate.rate` (-1 to +1, centre 0 = neutral). They are in no preset or scene (neutral at every start). New `biome/core/climate.py`.
- Climate never changes a setting you made. `ParameterRegistry.value()` (what instruments read) adds a small lean, kept inside the setting's range; the screen, presets and scenes read the unleaned value. With every dial at centre all leans are zero (tested).
- The dials glide in about 1 s, then each instrument follows at its own pace (MYCELIUM 60 s, SEDIMENT 45, PRISM 30, ORBITAL 25, RESONANCE 12). Unstable climates add a slow wander (two slow sines, never noise) whose speed follows Rate. Leans are capped at 0.35 of a setting's range and update 20 times a second; an instrument is told (`parameter_changed`) only when a lean moves by 2%.
- MYCELIUM leans Build-up, Pluck activity, Population, Spread, Resources, Mutation, Lifespan, Harmony, Growth, Grain drift, Movement. ORBITAL leans Activity, Collision, Pull, Attraction, Friction, Gravity (wander), Simulation speed. Nothing brightens (no Warmth, Haze, Grit). The other three instruments ignore the dials until Stage B.
- Where to find the dials: System page (below Tempo, Key, Scale) and a Climate tab on the iPad/phone page.
- Tests: tests/test_climate.py (13); full suite 1361 pass. Audio, feel and the sliders on the real screen are not tested.

## 0.10.89a1: Brightness setting for a projector (not tested on the mini)
0.10.88a1 (Gig preset) was approved and merged (PR 39, main = 0.10.88a1). Now Roy's last visualiser item, projector brightness.
- New "Brightness: Normal / Bright / Brighter" button (System page beside Squiggles, iPad page; setting `visuals.brightness`). It lifts the whole picture just before it is shown: the finished frame is added back on top of itself at 50% (Bright) or 100% (Brighter), so mid-tones rise and the brightest parts clip to white while true darks stay dark. Intensity is separate: it changes how strong the elements are drawn, Brightness lifts the finished picture.
- The trail buffer is untouched (the lift is applied to a second 640x360 image), so trails and fades behave as before. Cost is one extra small image draw a frame, only when Bright or Brighter.
- Not part of the Gig preset (its four settings are unchanged); an older visualiser that does not know the setting ignores it. Command `visuals_brightness`, `/state` `visuals_brightness`. Still: [brightness-normal-bright-brighter.png](/mnt/project-files/visualiser/v2-demo/brightness-normal-bright-brighter.png).
- **Manual rebuilt for 0.10.89a1 (docs only, no code change; Roy 2026-12-25).** Merges the open 0.10.0 manual (PR 6) and brings it up to date: sparse Launch Control layout and global Tempo, Key and Scale (chapter 6), what each instrument gained since 0.10.0 (chapter 19), the visualiser (20), gig readiness (21), refreshed status, what comes next and development log. The version table now reads headings of the form `version: title`. Screenshots are older renders except PRISM and the iPad Instruments view (no PySide6 in the cloud session).

## 0.10.88a1: one-tap Gig preset for the visuals (not tested on the mini)
0.10.87a1 (quieter instruments draw a smaller picture) was approved and merged (PR 38, main = 0.10.87a1). Now Roy's item 3.
- New "Gig preset" button (System page, iPad/phone page): one tap sets Look Tide, Busy Normal, Intensity Strong, Squiggles On. The running visualiser follows within a second, as with the separate buttons.
- It remembers what was set before (`visuals.before`, also kept across restarts); while the four settings match the preset the button reads "Gig preset: On (tap to undo)", and tapping again puts the old settings back (defaults Light/Normal/Normal/On if nothing was remembered).
- The preset values are the `GIG` constant in `biome/visualiser/launcher.py`: Tide for the full picture, Normal busy because the heavy runs were clean there, Strong for a projector. Changing a single setting afterwards simply leaves the preset.
- System page rows below the visuals buttons moved down one. Web: command `visuals_gig`, `/state` `visuals_gig`.

## 0.10.87a1: quieter instruments draw a smaller, fainter picture (not tested on the mini)
0.10.86a1 (MYCELIUM Delay smooth) was approved and merged (PR 37, main = 0.10.86a1). Now Roy's item 2, background-instrument detail.
- The Tide already drew every playing instrument in full from its own state, whatever its mixer level. Now each instrument's picture follows its mixer level: full strength down to -12 dB, easing to 40% at -36 dB, so a background instrument shows a quieter version of its own character (all its detail still there). A muted instrument fades away over the usual few seconds.
- Off in the Light look (everything at full, as before). The weights come from the `mix` rows already in /state, so BIOME is unchanged.
- This is one reading of "background-instrument detail"; the other would be extra detail only for the front instrument. Roy can say if he meant that.

## 0.10.86a1: MYCELIUM Delay mist smooth when Delay time turns (not tested on the mini)
0.10.85a1 (SEDIMENT Reverb, Delay comets, smooth Delay time) was approved and merged (PR 36, main = 0.10.85a1).
- MYCELIUM's Delay mist waves now use the same counted wave phase (`Tide.echo_phase`) as SEDIMENT, so turning Delay time bends them smoothly instead of re-dating every cloud. The uneven clump jitter is unchanged, so a little liveliness remains while the knob turns.

## 0.10.85a1: SEDIMENT Delay glows stay smooth when the Delay time knob turns (not tested on the mini)
Roy: 0.10.84a1 works well, but turning Delay time made the glows jump around (he liked the liveliness) and he wanted them smooth again after he stops.
- Cause: glow positions were worked out from the clock divided by the Delay time, so any change of time re-dated every glow in flight by a large amount. The eased time settles within a few seconds, so it did calm down, but with big jumps on the way.
- Fix: the visualiser now counts Delay waves as it goes (`Tide.echo_phase`), so turning the knob speeds up or slows the waves smoothly instead of re-dating them. Some liveliness remains while turning; once still it is steady. New test checks the wave count never runs backwards or too fast and settles to a constant rate.

## 0.10.84a1: SEDIMENT Delay as coloured comets on every ribbon (not tested on the mini)
Roy tested 0.10.83a1: Reverb works well; Delay still looked like orbs and only rode two or three ribbons.
- Delay: every SEDIMENT layer (up to 8 ribbons) now sends its own differently coloured soft comet (a streak of fading glow, not a ball) along its own current. Neighbouring ribbons run opposite ways. A glow leaves the layer's playhead (or an edge) every Delay time, a run of up to four fainter by the feedback, then a rest; more feedback means a longer trip (4 to 8 s).
- Reverb unchanged. Cost: at most 190 small sprites a frame (40 in Light).

## 0.10.83a1: Reverb and Delay on SEDIMENT (not tested on the mini)
0.10.82a1 (MYCELIUM misty Delay waves) was approved and merged (PR 35, main = 0.10.82a1). Now SEDIMENT, the next of Roy's four visualiser items.
- Reverb: each current is wider and a little brighter, with a much wider, softer halo round it, growing with Reverb send and size (fades in about 1 s, out in about 5 s).
- Delay: soft mist leaves each current's playhead (or its middle when nothing loops), travels both ways along the current and fades, as a small uneven clump. Timing as for MYCELIUM: a wave every Delay time (0.5 to 2 s apart), a run of up to four fainter by the feedback, then a rest; higher feedback travels longer (3 to 7 s).
- Cost: soft clouds are the shared pre-drawn sprite; at most 70 per frame (24 in Light), only while Delay is up and SEDIMENT is on. Light look has no currents, so shows only the mist.

## 0.10.82a1: MYCELIUM Delay as a misty wave spreading from each seed (not tested on the mini; not to be merged until Roy OKs it)
Roy (0.10.81a1): Reverb is great; Delay still looks like a bunch of grapes trailing diagonally from the seed. He wants irregular mist that scatters in all directions and gradually moves outwards across the whole picture until it meets the edge and fades, like a secondary wave, following the Delay time and feedback.
- Each organism now sends Delay waves in all directions: a loose, uneven ring of large soft mist clouds that expands from the seed to the edge of the picture while fading. No more offset copies, no single direction.
- Time: a wave leaves every Delay time (never closer than 0.5 s, so they stay distinct, and never wider apart than 2 s). Feedback: a run of up to four waves, each fainter by the feedback, then a rest; a higher feedback also lets each wave travel for longer (3 to 8 s to the edge).
- The planting echoes for MYCELIUM are removed (the Reverb bleed at planting stays); RESONANCE and PRISM Delay looks are unchanged.
- Cost: soft clouds are one pre-drawn sprite per colour, drawn scaled; at most 130 clouds per frame (40 in Light, with 4 organisms and 7 clouds a wave), and only while Delay is up.

## 0.10.81a1: MYCELIUM Delay as mist, not balls (not tested on the mini; not to be merged until Roy OKs it)
Roy tested 0.10.80a1 (the effects work now) and asked for the Delay artifacts to be more subtle and irregular, like mist rather than balls.
- Delay ghost copies of each organism are now a few soft, edgeless wisps (radial clouds with no hard edge) at uneven distances, sizes and brightness that drift slowly and shimmer at the Delay time, instead of a ring of hard dots. Light look: two faint wisps.
- The planting echoes (0.10.78a1) are mist too: a third of the old cluster's points as larger soft clouds with a slow wobble.
- RESONANCE and PRISM Delay looks are unchanged.

## 0.10.80a1: the visualiser says when it is out of date (not tested on the mini)
Roy (after 0.10.79a1): not sure the MYCELIUM Reverb and Delay do anything. Checked the chain in the cloud with a real control thread and web page: the effect values do reach the visualiser (`/state` carries `fx`, and the picture's model reads them). The likely cause is the visualiser itself: since 0.10.74a1 it survives a BIOME stop and restart, so a visualiser left open across a deploy keeps showing the OLD code until you tap Stop visuals and then Show visuals.
- The visualiser compares its own version with BIOME's (`/state` has `version`). If they differ it prints a line to visuals.log and shows a small amber note at the bottom of the picture: "old picture (X), BIOME is Y: tap Stop visuals, then Show visuals".
- visuals.log: the start line and the per-minute line now give the visualiser's own version.
- Light look: the Reverb aura is brighter (flat disc alpha 110, was 70).
- Check from the MacBook which release the open visualiser runs: `ssh biome-mini 'lsof -a -d cwd -p $(cat ~/BIOME/run/visuals.pid) | tail -1'` (the release folder name ends in the version).

## 0.10.79a1: MYCELIUM Reverb and Delay: always-on looks (not tested on the mini)
Roy tested 0.10.78a1: it looks cool, but is hard to tell when Reverb and Delay are on or off. The tails only appeared when an organism was planted, so turning a knob showed nothing until the next planting.
- Reverb now always puts a soft aura round every organism (it grows with Reverb send and size and fades in about 1 s, out in about 5 s).
- Delay now always shows crisp ghost copies of each organism's spore ring, up to three, offset down and to the right, shimmering at the Delay time; feedback sets how many and how strong.
- Distinct looks: Reverb is soft and edgeless, Delay is dots with edges. The 0.10.78a1 planting tails stay on top of these.
- Cost: at most 8 organisms, each up to 3 x 7 small discs and one soft glow. Light look: a flat disc for Reverb and one ghost copy.

## 0.10.78a1: MYCELIUM Reverb and Delay clearly visible (not tested on the mini)
Roy tested 0.10.77a1: very subtle. MYCELIUM's picture is big and soft, so its tails now have their own scale (`Hit.size` 1.7).
- Reverb bleed: 70% wider and a little brighter. Delay echoes: a bigger, two-ring cluster of 19 spore dots (was 7 small ones), 1.7 times bigger dots, further offset, a little softer in colour so they do not flash.
- Same cost as before (at most 6 plantings, flat discs).

## 0.10.77a1: Reverb and Delay on MYCELIUM (not tested on the mini)
Roy's order for the visualiser: (1) Reverb and Delay on MYCELIUM and SEDIMENT, one build each, then background-instrument detail, a Gig preset, a projector brightness setting. This is MYCELIUM; SEDIMENT is next.
- A new organism is MYCELIUM's event (the first look at a field, and a whole field arriving with a scene recall, are not). Like a RESONANCE hit it keeps tails fixed from the settings at that moment, in its own colour.
- Reverb: a soft bleed in the organism's colour that hangs for several seconds; the existing slow blooms are also up to 40% larger and 50% brighter with Reverb.
- Delay: a faint cluster of spore-dots repeats at its place at the real Delay time, as many times as feedback allows, each a little offset.
- The tail drawing is now one shared function for RESONANCE and MYCELIUM. Cost as for RESONANCE: at most 6 plantings at once; Light draws flat discs and one echo.

## 0.10.76a1: Reverb and Delay on PRISM (not tested on the mini)
Roy approved the order "Reconnect, then PRISM" (reconnect, restart and stay-in-front are in main as 0.10.75a1).
- Reverb: a band's curtain of light hangs after its sound stops (the release time grows from 0.25 s up to about 3.5 s with Reverb and Reverb size), the mounds widen up to 50%, and each band bleeds into its neighbours. It still rises as fast as before.
- Delay: when a band comes in loudly, it leaves up to 8 fainter copies of its curtain, one every Delay time (0.05 to 2 s), each a little to the right and fainter by the feedback, as with RESONANCE hits. No echoes with the Delay send off. Light look: one echo.
- Cost: no new passes; at most 8 band hits at once, each at most a couple of soft mounds on screen.

## 0.10.75a1: the visualiser window stays in front (not tested on the mini)
Roy tested 0.10.74a1: the restart works, but BIOME's own window coming up after a restart partly covered the visualiser.
- The window has Qt's stay-on-top flag, and is raised every 3 s. It only raises; it never activates itself, so keyboard focus stays where it was (Esc and Q still work when you click the visualiser). `--no-top` turns it off.
- Cloud tests can't show window stacking on macOS; this is for Roy's mini test.

## 0.10.74a1: the visualiser survives a BIOME stop and restart (not tested on the mini)
Roy tested 0.10.73a1: it closed when he restarted BIOME. Cause: when BIOME quits, its launcher ended the visualiser it had started (`VisualiserLauncher.close`), and `macmini.sh stop --force` ended BIOME's child processes, which included it. The waiting and reconnecting from 0.10.73a1 therefore never got to run.
- BIOME quitting no longer ends the visualiser, and the visualiser is started in its own session so it is not tied to BIOME's process group.
- `macmini.sh stop --force` (used between deploys) now skips the visualiser.
- Explicit stops still work: Stop visuals, Esc or Q, Ctrl-C, `--stop`, `macmini.sh visuals-stop`, and SIGTERM.
- Note: a visualiser left running keeps the code of the release it started from; stop and show it again after a deploy to get the new picture.

## 0.10.73a1: the visualiser rides out a BIOME restart (gig reliability; not tested on the mini)
Roy chose "Reconnect, then PRISM". Before, the visualiser quit 5 s after BIOME stopped answering, leaving a black window on a gig projector.
- If BIOME goes quiet for 2.5 s after it had answered, the picture keeps its last state, dims slowly to about 30% and shows a small "waiting for BIOME" note; it reconnects by itself and brightens again. It gives up only after 10 minutes. A first start with no BIOME still quits after 5 s.
- While waiting, old DSP readings can no longer stop it.
- Kill switches (Esc/Q, Ctrl-C, SIGTERM, --stop, the buttons), a wrong access code, and BIOME's DSP above 60% for 5 s still quit it as before.
- On macOS it runs `caffeinate -d -i` for as long as it lives, so the screen does not sleep during a gig.
- Checked with a stand-in BIOME that went away for 10 s and came back: the visualiser stayed up.

## 0.10.72a1: RESONANCE keeps a tail for every hit (includes 0.10.71a1 Squiggles on/off; not tested on the mini)
Roy tested 0.10.70a1: the effect happens but too quickly. He wants Reverb to be a slow colour bleed hanging after a hit for a few seconds, and Delay to follow the real Delay time and feedback (slow delay + high feedback = a long trail; short delay + low feedback = a brief, slightly offset copy).
- Each RESONANCE strike is now a Hit that fixes its tails from the settings at that moment.
- Reverb: a soft coloured bleed from the hit that swells quickly, grows and thins over 2 to 7 s (more Reverb and size = longer). Light look: a flat faint disc.
- Delay: echoes of the dots round the hit (24 nearest), each a little further offset, at the real Delay time (0.05 to 2 s) and Delay send, fading by the feedback each time (up to 8 echoes, up to 14 s). A slow delay with high feedback leaves a long trail; a short delay with low feedback only a brief copy.
- Removed for RESONANCE: the 0.10.70a1 instant halos and global dot echoes (ORBITAL is unchanged).
- Cost: at most 6 hits at once, at most about 300 flat dots plus up to 6 soft discs per frame.

## 0.10.71a1: Squiggles on or off (not tested on the mini)
Roy: a way to switch the permanent squiggles on and off. Reading used: the Tide's ever-present thin wavy lines (the threads that drift along the currents and leave trails). If he meant something else, say so.
- New setting `visuals.threads` (on by default), button "Squiggles: On/Off" on the System page, the iPad/phone page, and the T key in the visualiser window (this window only).
- Off fades them out over about 5 s and then they cost nothing (no moving, no drawing). Everything else stays: PRISM, ORBITAL, RESONANCE, MYCELIUM blooms, Reverb and Delay, the faint idle picture (without squiggles the idle picture is only a few soft glows and dots).
- `/state` carries `visuals_threads`; the command is `visuals_threads` on/off.

## 0.10.70a1: Reverb and Delay clearer on RESONANCE (not tested on the mini)
Roy tested 0.10.69a1: good on ORBITAL, not so obvious on RESONANCE. ORBITAL is unchanged.
- Reverb: the brighter RESONANCE dots (up to 90 of them) get two soft halo discs that grow with Reverb (up to about 6 times the dot radius).
- Delay: the echoes of dots are bigger (growing with each echo), brighter (alpha 230 vs 190) and further apart. Flat discs only, no gradients, so the cost stays low.

## 0.10.69a1: Reverb and Delay show more and linger (not tested on the mini)
Roy tested 0.10.68a1: works, but very subtle, and these effects should linger for a little while.
- Tails: they rise in about 0.8 s and fade out slowly after you turn them down, Reverb haze with a 5 s time constant (mostly gone in about 15 s), Delay echoes 3.5 s.
- Stronger: ORBITAL glows widen up to 130% (was 70%) and brighten 50%, RESONANCE dots grow up to 110% (was 60%), trails last longer, echoes are brighter (alpha 190 vs 140 on dots, 130 vs 90 on glows), sit further apart, and appear on dimmer dots too. Same cost as before: no new passes.

## 0.10.68a1: Reverb and Delay show in the visualiser (not tested on the mini)
Roy: what should the Reverb and Delay settings contribute to the visuals? He approved the proposal.
- `/state` carries `fx` (reverb, delay, size, time, feedback as 0..1 positions); the visualiser reads it and eases it over about a second.
- Reverb send (scaled a little by Reverb size): ORBITAL's glows grow up to 70% wider, RESONANCE's dots up to 60% larger, and the trails last a little longer. No new full-picture pass.
- Delay send and feedback: up to three faint echoes trail behind ORBITAL's glows and RESONANCE's brighter dots; feedback sets how many and how strong, Delay time how far apart. None while the send is off. Light look: one echo, on dots only.
- Only ORBITAL and RESONANCE for now; the other instruments are unchanged.

## 0.10.67a1: hands-off heavy run for the visualiser (includes 0.10.66a1; not tested on the mini)
Roy wants to start the heavy visualiser test and leave. New `scripts/heavy_run.py` drives the RUNNING BIOME through the phone-page commands the iPad already uses (no engine access, no new install): switches Look, starts the visualiser, recalls scenes about every 3 min, makes sure all instruments play, puts PRISM on Freeze on all eight bands, and sweeps Reverb send and Delay feedback fast. Tide for 15 min, then Light for 15 min. It records the diagnostics "Last 15 min" lines, peaks and the visuals.log tail in ~/BIOME/logs/heavy-run.txt, stops early if the DSP average stays above 90% for 30 s, and puts Look, Reverb, Delay feedback and PRISM settings back (scene recalls stay). `macmini.sh heavy [MIN]` starts it in the background on the mini; `macmini.sh heavy-report` shows the results.

## 0.10.66a1: gentler CPU self-cap (not tested on the mini)
Roy's 0.10.65a1 log: the cap cut the visualiser from 80-87% to 24-51% of one core with no peaks over 100%, but it stacked with the picture's own self-throttle (cap 10 x scale 0.5 = about 5 fps) and stepped down on two readings of 51%.
- The frame cap and the self-throttle no longer multiply: the picture uses the lower of the two.
- Steps down only after two windows in a row above 55%, then waits one window to see the effect.
- The lowest frame cap is 15 (was 10).

## 0.10.65a1: lighter visualiser: CPU self-cap, 640x360 picture, Light look (not tested on the mini)
Roy's mini log (0.10.64a1): the visualiser used 80 to 87% of one core and still only reached about 15 frames a second. Roy chose to build all three lighter settings, and said the picture and sound were running well, so the Tide's look is kept.
- Self-cap: every 10 s the visualiser measures its own CPU. Above 50% of one core it steps its frame cap down 30, 20, 15, 10. It steps back up only after a minute where the higher rate would still be under 40%. visuals.log says when it steps, and the minute line now ends "look X, frame cap N".
- The picture is drawn at 640x360 (was 960x540) and scaled to the screen. Thread widths and orbital glows scale with it, so the look stays the same shape.
- Light look (Look button now cycles Light, Tide, Characters; web page too): the Tide with 250 threads at most, 20 frames a second at most, and no full-picture PRISM wash, no SEDIMENT wide strokes, no MYCELIUM blooms, and ORBITAL wells as flat faint discs. It is the default for new settings. Roy's saved look is untouched, so he stays on Tide until he taps Look.
- Idle picture, fades and tempo are unchanged.

## 0.10.64a1: the visualiser logs its own CPU use (not tested on the mini; includes 0.10.63a1)
Roy's 1 h 6 min diagnostics of 0.10.63a1: 4 DSP peaks over 100% (worst 110%; 10 readings over), highest average 48%, 7 scene recalls, all with five instruments and PRISM, 47 to 66 synths. Peaks followed PRISM Freeze on all eight bands, a scene recall and fast Reverb send and Delay feedback sweeps.
- Assessment (see the thread): this alone cannot show the visualiser is to blame. Same-shaped peaks (five instruments, PRISM in front, all eight bands on Freeze, 101 to 112%) were recorded in 0.10.2a1, before any visualiser existed, and led to the Freeze cap in `prism.py`. Three of the four peaks happened at an average DSP of 33 to 40%, below the visualiser's 45% back-off, and the other at 48%.
- To measure rather than guess, each minute's `frames ...` line in visuals.log now also says whether the back-off is active and how much CPU the visualiser itself used (percent of one core). Hold the same scene sequence with Show visuals off and on and compare `diagnostics`' Last 15 min lines.
- No hard cap added: with no evidence the visualiser causes peaks, a cap would only make the picture worse.

## 0.10.63a1: automatic brightness level, MYCELIUM growing blooms, diagnostics for the last minutes (not tested on the mini; includes 0.10.62a1)
Roy (after his 13 screenshots): all five plus PRISM is busy with many near-white threads; seeds could start small and grow into huge faint blooms; and "is there no way to look back at the log over the past 10-15 minutes".
- **Automatic brightness:** the picture eases its brightness down as more instruments are present (about 10% per extra instrument, never below 60%), glidingly (about 2 s), so busy scenes stop washing to white while one or two instruments look as before.
- **MYCELIUM blooms:** every MYCELIUM organism (up to 8) sends slow blooms of its own colour. A bloom starts small, grows towards the whole picture, and fades to almost transparent as it grows; each takes 16 bars of Tempo (64 beats) and organisms are offset so there is always one mid-growth. They fade with MYCELIUM, are tinted by PRISM's spectrum, follow the brightness level and are included in the DSP back-off.
- **Diagnostics look-back:** `diagnostics.txt` now has a line for each of the last 5, 15, 30 and 60 minutes (the longer ones appear once BIOME has run half that long): highest average, typical (median) average, highest peak, readings over 100%, and scene recalls. The file is rewritten every 30 seconds. Command: `~/Biome-vis/deploy/macmini/macmini.sh diagnostics` (or `ssh biome-mini cat ~/BIOME/logs/diagnostics.txt`). Nothing like this existed before: `diagnostics` showed totals since the last restart, `perf` samples forward, and `logs` has no DSP readings.
- Tests: window lines, brightness easing, bloom growth and fade (1324 tests pass). Preview: /mnt/project-files/visualiser/v2-demo/tide-mycelium-blooms.png.

## 0.10.62a1: a faint, slow idle picture when nothing plays (not tested on the mini; includes 0.10.61a1)
Roy: not completely dark when nothing plays; keep a faint, slow idle image ready for new movement.
- When the last instrument fades out, the picture now settles to about 30% brightness (`IDLE_LIFE`) and drifts at about 15% of its normal speed (`IDLE_SPEED`) instead of going dark and still. The first instrument fades in from that idle picture. Both are constants at the top of tide.py.
- Preview (full picture, then 17 seconds after everything stopped): /mnt/project-files/visualiser/v2-demo/tide-idle-before-after.png.
- Tests: the fade settles at the idle level and keeps drifting slowly.

## 0.10.61a1: instruments fade in and out slowly; silence dims and stills the picture (not tested on the mini; includes 0.10.60a1)
Roy: when instruments are added, changed or removed the visuals should fade gradually (4 to 6 seconds) instead of stepping; when everything goes silent, what remains should fade and its movement slow to nothing.
- Each instrument now has its own fade (`FADE_TAU` 1.7 s: about 95% of the way in 5 s, in or out). While an instrument is leaving, its last picture is kept and fades; ORBITAL's wells weaken and slow to a stop, RESONANCE's waves and dots fade, MYCELIUM fades through its own presence, SEDIMENT's currents fade, and PRISM's colours cross-fade to the plain warm colours (its tint, mounds and lift fade). An arriving instrument fades in the same way.
- **Silence:** the whole picture's brightness follows the most present instrument, so when the last one goes the picture dims to dark over about 5 to 6 seconds, and the threads' motion slows in step to a stop (nothing moves in the dark). `IDLE_LIFE` in tide.py sets how much stays when nothing plays (0 now); say if you want a faint, slow idle picture instead.
- Hence at the start, with nothing playing, the Tide is dark until the first instrument starts and fades in.
- Tests: fade in over about 5 s, an instrument leaving fades and is then cleared, silence dims monotonically to dark and the flow stands still. 1321 tests pass.

## 0.10.60a1: SEDIMENT shows after a scene load, the visualiser backs off when BIOME is busy (not tested on the mini; includes 0.10.59a1)
Roy's tests of 0.10.59a1: much clearer; SEDIMENT did not show after a scene load but did when built from scratch. Diagnostics clean but a DSP peak of 95% (average 52%) with 5 scene recalls.
- **SEDIMENT after a scene load, cause:** the Tide drew SEDIMENT only from what its memory holds (the cross-section of recorded sound). A scene brings SEDIMENT back with an empty memory (it has to listen again), and a silent input also leaves it empty, so there was nothing to draw even though SEDIMENT was playing (your photo shows "0 layers sounding" and an empty grid). Built from scratch you had recorded sound into it. Not a feed or start-order fault. **Fix:** while SEDIMENT is playing its currents always show at a gentle floor (a little brighter as its memory fills); recorded sound and loops add to it as before.
- **CPU back-off:** the visualiser now reads BIOME's average DSP; above 45% it sheds to 250 threads and two thirds of the frame rate, and returns below 38%. (It already quit above 60% for 5 s and refused to start above 50%.) The `frames ...` line in visuals.log now shows the thread count in use.
- **Softer lines:** Stretch's streaks and Pitch's travelling line now fade out at both ends instead of ending hard; Pitch adds two fainter ghosts behind its line.
- Tests: an empty or missing memory still shows SEDIMENT (and a missing instrument shows nothing); DSP shedding with hysteresis.

## 0.10.59a1: clearer PRISM operations, edge texture fixed (not tested on the mini; includes 0.10.58a1)
Roy's eight photos of 0.10.58a1: better, Freeze and Smear clear, others still subtle; he also noticed Pitch was not always labelled "Pitch". Diagnostics clean, but a DSP peak of 91% (earlier builds 56-58%).
- **Clearer signatures** (still gentle):
  - Stretch: faint long horizontal streaks of light across the column, and the threads run faster and flatter.
  - Pitch: now follows direction (Pitch is centred, up above the middle, down below it, Shift for down): threads slide up or down accordingly and a bright line travels up or down the column.
  - Pulse: a ring leaves the mound on every beat (Tempo), and the threads swell outward more.
  - Scatter: more and larger dots thrown off the mound, a few threads spark.
  - Regenerate: sparks rise from the bottom of the column.
  - Freeze and Smear unchanged.
- **Scratchy texture fixed:** the dark scratchy texture at the edges of your photos was a fault of mine: the picture's trails are 8 bit and stopped fading a few levels above black, so old trails stayed as ghost lines (made visible by the longer trails and brighter picture). Every fourth frame two levels are now taken off everything and black put back, so trails clear completely. No measurable cost in the cloud.
- **Pitch label:** I read the screen drawing and the PRISM code and found no path that labels Pitch differently from the others (the screen shows "Pch" and the shift in semitones). I made every place that shows an operation name round the stored value instead of cutting it (cannot matter if it is exact, but harmless). If it happens again please photograph the PRISM screen at that moment and note what you pressed; that would show whether it is the screen, the pad or the setting.
- **DSP peak 91%:** the visualiser is a separate low-priority process, but on a shared Mac mini its CPU use can still delay the sound. This build adds no per-frame work worth measuring in the cloud. If peaks persist, set Busy to Low (250 threads), or stop the visuals; I can add a hard CPU cap if wanted.
- Cloud contact sheet: /mnt/project-files/visualiser/v2-demo/prism-operations-sheet-2.png.

## 0.10.58a1: each PRISM operation leaves its own mark in the Tide (not tested on the mini; includes 0.10.57a1)
Roy's seven photos (PRISM on hard, one operation each): much better, but the seven pictures looked alike, so the colour read but the operation did not.
- BIOME already sends each band's operation and how hard it is pressed; the Tide now uses both. In each band's column, the threads behave according to that band's operation, scaled by how hard it is pressed and how loud the band is, and the band's light mound is shaped to match:
  - **Freeze:** the currents lose their grip and the threads hold almost still; the light is a narrow, crisp crystal.
  - **Stretch:** long quick straight streaks; the light spreads very wide and low.
  - **Pitch:** a slow glissando, threads sliding up and down; the light mound rides up and down.
  - **Smear:** a wide lazy sideways wash; a soft ghost of the light drifts beside the mound.
  - **Pulse:** on every beat (Tempo) the threads swell outward and brighten; the mound swells with the beat.
  - **Scatter:** gentle random sparkle in the threads; a few dots are thrown off the mound.
  - **Regenerate:** threads re-grow from the bottom of the column; the mound grows again and again.
- Unpressed (Original or zero intensity) bands behave as in 0.10.57a1. Brightness unchanged.
- Cloud contact sheet of all seven: /mnt/project-files/visualiser/v2-demo/prism-operations-sheet.png. Motion cannot be judged from stills; it needs the mini. Tests: each operation changes the threads' motion measurably, and a zero-intensity operation does nothing.

## 0.10.57a1: brighter Tide, PRISM scaled to its own loudest band (not tested on the mini; on main 0.10.54a1, includes 0.10.56a1)
Roy's photos of 0.10.56a1 (ORBITAL, RESONANCE and PRISM playing): the picture was very dark, threads thin, short and dim, and PRISM's colour was not visible at all.
- **Cause (from the photos and the code):** everything PRISM adds scaled with raw band level, and real band levels are low, so with a normal source the colours, washes and tints stayed near zero. Base brightness was also low for a screen seen at a distance or a projector.
- **PRISM auto-scaled:** band levels are now scaled to the loudest band of the last few seconds (it falls back slowly), with a floor, so even a quiet source shows its full spectrum and a playing PRISM never looks switched off. Louder bands still glow more and bring up more of their colour.
- **Stronger PRISM:** tint of the other elements 35% to 80% (was 20% to 85%), whole-field wash and rising mounds of light stronger, threads brighter in quiet bands.
- **Brighter overall (projector):** the Intensity setting's Normal is 1.15 (was 1.0), Soft 0.75, Strong 1.5; threads 1.8 px and longer-lasting trails. Palette unchanged. Soft is there if it is now too bright for a dark room.
- Cloud preview with a very quiet PRISM: /mnt/project-files/visualiser/v2-demo/tide-prism-quiet-source.png. Tests: a quiet PRISM still shows (floor), and scales to its loudest band. Not judged on the mini or a projector.

## 0.10.56a1: smoother ORBITAL, PRISM rethought, projector check (not tested on the mini; on main 0.10.54a1, includes 0.10.55a1)
Roy: PRISM still not obviously doing much, ORBITAL still a bit jerky, and the picture will probably be on a projector.
- **ORBITAL, what was wrong:** the wells only moved when a new position arrived (8 a second) and estimated their speed from the gaps between samples, which jitter. BIOME now also sends each body's true velocity (`body_v` in the visual state, read only, separate from `bodies` so nothing that reads `bodies` changes). Each well moves by that real velocity every frame and is nudged gently (0.3 s) toward the latest position, so it never waits for a sample. Also: the frame timer is now a precise timer (even spacing instead of coarse), and the picture is scaled up with smoothing (it was pixel-stepped when scaled). The visualiser logs one line a minute to visuals.log with frame spacing (median, 95th percentile, max), draw time, threads and frame-rate scale, so a stutter on the mini can be measured rather than guessed.
- **PRISM, rethought:** the bottom bars are gone. Previously PRISM only coloured the threads (dimly) by position. Now the spectrum tints the other instruments' own elements: MYCELIUM's spores and filaments and ORBITAL's well glows take the colour of the band where they sit, more strongly as that band gets louder (about 20% at silence up to about 85% at full). Threads are brighter in quiet bands (floor 0.4 instead of 0.25). On top of that: a whole-field wash and soft mounds of light rising from the bottom, one per band, as high as the band is loud, and each band lifts the threads in its column (twice as strongly as 0.10.55a1). PRISM also follows the louder of input and output.
- **Projector:** projectors lift black and lose dim detail, so faint layers were made stronger and threads a touch bolder: threads 1.6 px (was 1.3), SEDIMENT current strokes alpha 34 (was 22), RESONANCE dots 140 (was 115). Palette unchanged. If it still looks dim in a bright room, set Intensity to Strong.
- Tests: true-velocity wells step evenly, PRISM tints by place and loudness, orbital `body_v`, PRISM lift. 1315 tests pass.

## 0.10.55a1: PRISM in the Tide made visible (not tested on the mini; on main 0.10.54a1)
Roy: PRISM still wasn't clearly doing much, only flat coloured bars at the bottom.
- **Level fixed:** the Tide used only each band's input (source) level, so a quiet source or a lowered band left the picture dark and the bars flat. It now follows the louder of input and output, i.e. what you hear.
- **Currents:** each band gently lifts the threads in its column (stronger for lower bands, with a slow wave along the height so it flows rather than drains). A loud band is visible as a rising current, not just a tint. Smooth: band levels already ease over about half a second.
- Tests: output level counts; a loud band lifts threads more than a quiet one. 1313 tests pass.

## 0.10.54a1: the Tide follows the global Tempo (not tested on the mini; includes 0.10.53a1)
Roy: better tempo matching with the background visuals. The sound is unchanged.
- `/state` now reports `tempo` (the global Tempo in bpm, read only; 90 if unreadable). The visualiser eases it (changes glide over about 1.5 s).
- Tied to Tempo: (1) the clock of all flow: SEDIMENT's meandering currents and the general slow current run faster or slower with Tempo (90 bpm = the old speed); (2) a soft once-per-beat breathing of brightness (about 7%, a raised cosine, no flashes), free-running at Tempo.
- **Background visuals (Roy: the basic visuals that show when no instrument plays; he likes how they look, only the constant movement should follow Tempo):** the slow orbs now travel on the Tempo clock (one lap = 48 bars, about the old speed at 90 bpm) and breathe by 3% on each beat; the Tide's idle flow, warm drift and currents run on the same clock. Look unchanged, only timing. Speed changes glide, so nothing jumps, and the breath is a soft cosine, so it is never mechanical-looking.
- Not tied: ORBITAL bodies (they move with their real positions), RESONANCE strikes and MYCELIUM growth (they follow what BIOME plays). The beat phase is not locked to the actual beat position (BIOME does not send it); it matches the speed, not the downbeat.
- Tests: tempo drives the flow clock and beat, junk and out-of-range Tempo, `/state` has tempo.

## 0.10.53a1: SEDIMENT flows with the Tide (not tested on the mini; includes 0.10.52a1)
Roy: SEDIMENT still felt static and horizontal, distracting from the flow of everything else.
- The fixed horizontal layers are gone. Each of SEDIMENT's memory rows is now a slow meandering current that drifts and swells across the picture (two slow sine bends per current, moving in different directions, so the shape never settles).
- Threads in a current are carried along it (following its bend) and only gently drawn into it, so they stream instead of pooling and stopping. They still warm toward amber and brighten; loop playheads travel along their current; erosion loosens it; recording still lengthens trails.
- The marker is a very soft wide curved stroke following each current, replacing the horizontal glow bands.
- Tests: 17 tide tests pass; full suite run before commit. Preview: /mnt/project-files/visualiser/v2-demo/tide-sediment-flow.png.

## 0.10.52a1: Busy and Intensity settings for the Tide (not tested on the mini; includes 0.10.51a1)
Roy: "a setting to change its business and intensity".
- **Busy** (Low / Normal / High) sets how many light threads flow: 250 / 600 / 900. **Intensity** (Soft / Normal / Strong) scales how bright everything is: threads, glows, PRISM haze and bars, RESONANCE dots, ORBITAL wells, MYCELIUM. Normal/Normal is exactly the 0.10.51a1 picture.
- Buttons: System page "Busy: ..." and "Intensity: ..." beside the Look button; iPad page "Busy" and "Intensity" beside Look. Each tap steps to the next level. Saved in settings.json as `visuals.busy` and `visuals.intensity`; the running visualiser follows within a second (`/state` `visuals_busy`, `visuals_intensity`; commands `visuals_busy`, `visuals_intensity`).
- The self-throttle still applies: it never goes below the chosen Busy's own count, and recovers up to it.
- Cloud timing (960x540, not the mini): Low/Soft 7.0 ms median, Normal 8.5 ms, High/Strong 10.3 ms. Preview of the three: /mnt/project-files/visualiser/v2-demo/busy-intensity-low-normal-high.png.
- Tests: launcher steppers and saving, state and commands, both buttons on both pages, tide thread counts and gain. 1310 tests pass.

## 0.10.51a1: Living tide, second pass (not tested on the mini; includes 0.10.50a1)
Roy's feedback on the Tide look: SEDIMENT does not fit, ORBITAL is a little stepped next to the swirls, PRISM is unclear; RESONANCE behind MYCELIUM and ORBITAL is liked. RESONANCE and MYCELIUM are unchanged. Characters look untouched.
- **ORBITAL smoother:** the bodies were drawn from a state that arrives 5 times a second, so the wells stepped. Now (1) BIOME always passes the front instrument's fresh state between its 5 a second summaries, (2) the visualiser polls 8 times a second instead of 5, and (3) each body keeps a velocity and its well glides ahead of the last sample (dead reckoning, capped at 0.3 s and at a sane speed) and is eased, so the swirl moves every frame. A test checks that a body moving at a steady speed moves by nearly the same amount each frame.
- **SEDIMENT now part of the field:** the ribbons and grains are gone. Its eight memory rows become eight layers of the flow itself: threads drift into a layer where its recorded sound is strong and slow down there, warm toward amber and shine a little more; erosion loosens the layers; a loop's playhead brightens the threads it passes; recording still makes all trails last longer. A very soft warm glow along each layer's centre shows where the strata are.
- **PRISM clearer, and honest about what it is:** the picture is now PRISM's spectrum across its width. Eight fixed columns, lowest band on the left, each in its band colour; a thread takes the colour of the place it is in, and a column shines as loud as that band is (a soft haze behind the field, and eight small bars along the bottom that rise and fall). Colours no longer drift while PRISM plays. Without PRISM the picture keeps a quiet warm sweep. (The last note said "Freeze holds the colours"; the code actually used PRISM's Keep switch and it did nothing useful, so that is removed.)
- Tests: wells glide, sediment lights and pools threads in its layers and leaves others alone, PRISM spectrum fixed by place and brighter when loud, warm drift without PRISM. 1309 tests pass. Cloud frame time about 9 ms median, 12 ms at the 95th percentile. Not measured on the mini.
- Demo (real code, simulated data): /mnt/project-files/visualiser/v2-demo/living-tide-v2-real-code.mp4 and .png.


## 0.10.50a1: visualiser V2, the Living tide and a Look switch (not tested on the mini; includes 0.10.41a1)
- **Roy (2026-12-20): one cohesive picture from all five instruments, SEDIMENT more reactive, RESONANCE more abstract, MYCELIUM kept.** Proposal: /mnt/project-files/visualiser/visualiser-cohesive-proposal.md; he chose "Living tide with a Look switch".
- **BIOME side (read only):** the snapshot now carries `mix_visual`, the visual state of EVERY playing instrument, built 5 times a second and skipped (last copy kept) when the control pass is already over 150 ms. It goes into the phone page's `/state` as `mix_visual`, filtered to the same allowed keys, with SEDIMENT's memory keys added (`wave`, `erosion`, `marks`, `listening`, `strata`, ...), plus `visuals_look`. No change to sound, scenes or controls. Diagnostics' "slowest control pass" shows any cost.
- **Look switch:** "Tide" (new, default) or "Characters" (0.10.41a1). Buttons: System page "Visuals look: Tide/Characters" and the iPad page "Look: ..." (saved in settings.json as `visuals.look`); the running visualiser follows within a second. The L key in the picture changes it for that window only.
- **The Living tide** (`biome/visualiser/tide.py`): about 600 fine light threads flow across the whole picture, and each instrument does a different job on that one field: ORBITAL bodies (and the sun) are vortex wells that bend the flow; RESONANCE strikes send expanding waves through the threads and a standing-wave dot pattern shows the ringing modes (a new mode per strike); MYCELIUM keeps its spores, budding and filaments and gathers threads near its nodes; SEDIMENT draws ribbons that ride its recorded memory, lengthens the threads' trails while it records, shows a playhead per loop and lifts grains with erosion; PRISM's eight band levels shape the colour across the field and Freeze holds it. The picture swells slightly with the master level. Slow, no flashes.
- **Keeps up:** the visualiser times each frame; above 25 ms on average it drops threads (to 150), then halves the frame rate, and wins them back after 15 s of calm. All the earlier guards stay (lowest priority, quits above 60% DSP for 5 s, refuses to start above 50%, rests around scene recalls).
- Tests: tests/test_visualiser_tide.py (jobs per instrument, one wave per strike, threads in bounds and speed-capped, wells swirl, Prism colour and Freeze, junk data, shedding and recovery, look following BIOME and the L key, a tide frame paints, characters still paint, BIOME publishes `mix_visual`, state and `visuals_look` command, sediment keys, System page look button). 1307 tests pass. Cloud measure: a tide frame (moving 600 threads plus painting at 960x540) takes about 10 ms median, 13 ms at the 95th percentile on the cloud machine; the real visualiser process ran about 18% of one core including start-up. Not measured on the mini.
- Demo made with the real code and simulated data: /mnt/project-files/visualiser/v2-demo/living-tide-real-code.mp4 and .png.


## 0.10.40a2: Show visuals button on the System page and the iPad page (not tested on the mini; includes 0.10.40a1, V1 characters)
- **Roy: "a load visuals button on the System page on the mini and on the iPad".** One tap starts the visualiser, one tap stops it, no Terminal.
  - System page: "Show visuals" / "Stop visuals", under Restart BIOME. iPad page: a small button beside the sound-reopen one, same text; hidden if BIOME has no launcher.
  - **How it stays safe (AD-55 amended):** BIOME starts it only on a tap, never at start-up and never again by itself. `Popen` returns at once and BIOME never waits for it; its output goes to visuals.log beside settings.json. It stays a separate program with its own guard (quits at DSP above 60% for 5 s, or within 5 s of BIOME disappearing), so a crash of either cannot hurt the other. A start is refused when DSP is already above 50% and a second tap within 5 s is ignored. Stop sends SIGTERM only to its own child, or to the pid in the visualiser's pid file after checking the process really is `biome.visualiser`; no other program is touched. BIOME ends its child when it quits. The iPad button needs the access code like every other command; the commands are `visuals_start` and `visuals_stop`.
  - **Screen:** started this way it fills the last screen if the mini has a second one (the HDMI picture), otherwise it opens as a window, so it never covers BIOME's own window on a single screen.
  - Terminal commands (`macmini.sh visuals`, `visuals-stop`) still work.
- Tests: launcher (starts once with --auto, cooldown and busy refusal, nothing at start-up, stop, close, dead one never restarted, spawn failure, stops a hand-started visualiser but not another program), System page button, phone page state and commands. 1290 tests pass. Cloud end to end: the launcher started the real visualiser against a real phone page, it ran, and stopped on the button. Not tested: the mini, the iPad button on a real iPad, full screen on a second screen.


## 0.10.40a1: visualiser V1, a character for MYCELIUM, ORBITAL and RESONANCE (not tested on the mini; includes 0.10.30a1, which Roy tested: DSP 20-30%, no peaks over 100%)
- **Roy's feedback on 0.10.30a1** ("slow, suggests ambient; wants each instrument to react differently; size, movement and other qualities too"). Python in `biome/visualiser/` only; BIOME, its web page and the sound are unchanged. Proposal: /mnt/project-files/visualiser/visualiser-per-instrument-proposal.md.
- The instrument at the front now draws its own character from the visual state the iPad page already gets; its plain orb dims to a faint halo. Background instruments keep the plain orb. A change of front instrument cross-fades over about 3 s.
  - **MYCELIUM:** spores in their species colours. A new organism buds out of its nearest relative and drifts to its place over a few seconds; a gone one shrinks back. Size follows energy, each breathes slowly; faint threads join related organisms; a soft haze behind grows with the population. Fills the picture (zoom 1.15) and rocks very slightly, like a field in a breeze.
  - **ORBITAL:** a pale sun in the middle; each body circles on its real orbit (eased between polls), with a long soft arc behind it; a collision sends one slow ripple. Big and open, no extra turn: the orbits are the movement.
  - **RESONANCE:** sixteen soft points in a ring (compact, zoom 0.9) tinted by material. A strike lights its point quickly and lets it fade slowly, and sends one ring spreading for about 5 s (2 s while Damp is on); coupling pulses draw a faint line between points. The whole ring turns once in about 26 minutes.
  - **All:** movement follows polls eased over 0.3-2.5 s, no flashes, the whole picture swells at most 5% with the master level, polls are 5 a second. Odd data is skipped, never fatal.
- Tests: tests/test_visualiser_characters.py (budding and fading, bodies eased, one ring per strike, Damp shorter, quick light and slow fade, cross-fade and dimmed orb, junk data, slow zoom and turn, painting a frame without a window). Cloud: demo frames rendered for all three, 1281 tests pass. Not tested: the mini (CPU, DSP, look on the real screen), live data from the real instruments.
- Still to come only with Roy's OK: V2 PRISM and SEDIMENT (SEDIMENT needs a read-only key added to the phone page), V3 other instruments in the background.


## 0.10.30a1: visualiser experiment, VIS-A (not tested on the mini; main 0.10.22a1 merged in)
- Works with auto-start on: `visuals` and `visuals-stop` never start or stop BIOME. Checked in the cloud with the gig watch running: the visualiser is not mistaken for BIOME (the watch's process patterns do not match it), appearing and ending changed nothing, and the watch started BIOME once. A leftover audio server holding the lock is ended by the merged start fix (checked with a stand-in scsynth).
- **An optional audience picture (DESIGN_SPEC R14, Roy's OK 2026-12-19).** A separate program, `python -m biome.visualiser`, in `biome/visualiser/`. BIOME never starts it, and BIOME's audio, control and web code are unchanged.
  - **Read only:** it signs in to the phone page like the iPad (POST /login) and polls GET /state 4 times a second. It never posts to /command (a test checks this). With BIOME on the same computer it reads the access code from BIOME's own settings file; otherwise give `--code`.
  - **Picture:** one soft glowing orb per playing instrument (instrument colour, size from its mixer level, slow fixed orbit, swells at most 12% with the master output level), a slow ring when the scene changes. Warm, no flashes. Drawn at 960x540 and scaled, so a big screen costs no more. 30 fps cap, 10 fps for 2 s around a scene change.
  - **Gives way to the sound:** runs at nice 19; quits if BIOME's average DSP stays above 60% for 5 s, or BIOME stops answering for 5 s, or the page is off or the code is wrong. Kill switches: Esc or Q, Ctrl-C, SIGTERM, `python -m biome.visualiser --stop`, `macmini.sh visuals-stop`.
  - **Mini:** `macmini.sh visuals [--fullscreen] [--screen N]` opens it on the mini's screen; the BIOME window still shows on the same display unless moved.
  - New dependencies: none (PySide6 and the standard library).
- Tests: guard rules (DSP above limit for 5 s, spikes forgiven, feed lost, scene calm), model (slow, settles, fades, bad rows), the real phone page feed (login, wrong code, nobody home, only GET /state and POST /login). Cloud smoke run offscreen: nice 19, about 9% of one core, 62 MB, quits on --stop and within 5 s of BIOME ending. Not tested: the mini's CPU, heat and DSP effect, the picture on HDMI.

## 0.10.35a1
- **Fix: the orange All off button (Launchpad Pro right_7, Launchpad X scene_7, the screen's All notes off) did not stop Rain (Roy, 2026-12-20).** 0.10.34a1 put the Rain stop on RESONANCE's own silence button, but the shared All off goes through the session and a plain `release_all`, which is also used when an instrument stops, so Rain is stopped by a new `on_all_off` hook instead. Test added.

## 0.10.34a1
- **Roy 2026-12-20, 0.10.33a1: Rain follows Tempo now, but his Clear never reached the loop-clear (no "Clear (build ...)" line).** Likely he pressed a control that is not Clear loop: in RESONANCE, Launchpad Clear is Clear loop only in Rhythm mode with Shift not held (otherwise it is Silence one object). New: pressing Clear any other way logs what it did and the Rhythm and Shift state; All off (silence all) also switches Rain off, with a log line. Waiting for Roy to say which control he pressed.

## 0.10.33a1
- **Rain diagnostics (Roy, 2026-12-20: on the mini 0.10.32a1 Rain did not switch off on Clear and did not follow Tempo, though the cloud tests pass).** Every code path for Clear (Launchpad, Launch Control, screen, iPad) reaches the same function, and Tempo is the same object as the global Tempo, so the likely cause is that the old build was still running (see the deploy note: use `stop --force` and check the release name). New log lines name the build: one at every Clear ("Clear (build ...): Rain is ..., tempo ...") and one every 10 s while Rain falls ("Rain (build ...): level, density, tempo, chance per sixteenth, drops in the last 10 s"). No change to behaviour.

## 0.10.32a1
- **Rain follows Tempo (Roy, 2026-12-20: it was Rain; it should respond to tempo).** Drops now fall on the sixteenth-note grid of the beat clock, each with a chance set by Rain density, so a faster Tempo gives more drops a second and they sit in time. At 100 bpm the rate is the same as before. Includes the 0.10.31a1 Clear fix (Clear switches Rain off). Test added. Not heard on the mini.

## 0.10.31a1
- **Fix: RESONANCE kept playing slow notes after Clear (Roy, 2026-12-20).** Cause: Rain (tiny random hits under everything in Rhythm mode, on by the Spiders preset or any saved Rain setting). It needs no pattern, ignores tempo and follows Key and Scale, which matches what Roy heard. Now Clear (any way of clearing the loop) also sets Rain to 0 and says so in the log; raise Rain to bring it back. Test added (tests/test_resonance_rhythm.py). Not heard on the mini.

## 0.10.22a1
- **The 0.10.21a1 experiment (Live mode, pause, Programmer mode for the Launchpad Pro MK3) is taken out again; it did not help (Roy, 2026-12-20).** After a power-on the Launchpad Pro MK3 can stay in its default mode until it is unplugged and replugged; BIOME's Programmer-mode message goes to the right port (see 0.10.19a1's log) and is ignored. Roy accepts replugging, so this is now a known limit, written into TESTING.md and the gig checklist. Kept: the extra logging (0.10.19a1), one start at a time (0.10.20a1), the late output search and the five resends in the first minute (harmless; they do not cure it).

## 0.10.20a1
- **Fix: two starts at once with start-at-login on (Roy, 2026-12-20: `restart` said "did not start within 20 seconds" while BIOME was playing, and `latest.log` showed none of the MIDI lines).** Cause (found by reading the scripts, matches both symptoms): `restart` clears the stop marker and opens `start.command`; within a second the gig watch (run by the login agent) sees the marker gone and BIOME not yet up, and opens `start.command` too. The second BIOME refuses to run (one-instance guard), but its `start.command` had already pointed `latest.log` at its own empty log, and on exit it deleted the PID file of the BIOME that was playing. Now `start.command` takes a one-start-at-a-time lock (`~/BIOME/run/starting`, released when that BIOME ends, after 30 s, or if stale after a minute), a second one does nothing, and the watch waits while a start is in progress. Scripts only. Tested with stand-ins (cloud): the second start does nothing and the first keeps its PID file and log. Not tried on the mini. Version 0.10.19a1's logging for the Launchpad is unchanged; its lines are in `~/BIOME/logs/biome.log`.

## 0.10.19a1
- **Launchpad at boot, step 2: find out why (Roy, 2026-12-20: 0.10.18a1 did not cure it).** Roy's log shows the Launchpad Pro MK3's set-up was resent on schedule (six "connected" lines: the first and five resends), so the messages go out and the Launchpad still stays in its default mode. The Launch Control repeated "connected" far more because 0.10.18a1 also resent a controller's set-up every 4 s for 90 s while it had not confirmed (the Launch Control never does); that part is removed again (it only resent once, as before 0.10.18a1). The Launchpad resends and the late-output search stay, and a resend no longer adds a "connected" log line. New in the log (`~/BIOME/logs/latest.log`): the full MIDI port list at start, the bytes of every set-up message and the port it went to, and the first 25 messages (not clock) each controller sends in its first minute. The MIDI manager's log lines were switched off inside the app until now, which is why the log showed nothing about ports. No change to what BIOME sends. Tests: tests/test_midi.py.

## 0.10.18a1
- **Controllers after an automatic start at boot (Roy, 2026-12-20: after the start-at-login test both controllers showed as connected, but the Launchpad kept its own default lights until he unplugged and replugged it; the Launch Control XL 3 was fine).** Likely cause (not proven, no boot log yet): the Launchpad Pro MK3 has no mode readback, so BIOME sent its Programmer-mode switch once and never knew if it was ignored while the Launchpad was still starting up. The Launch Control and Launchpad X confirm their mode and were already resent. Changes in `biome/hal/midi.py`: (1) a controller that cannot confirm gets the set-up again 3, 8, 15, 30 and 60 s after it connects, and the play session repaints all its lights each time; (2) a controller that does confirm keeps being resent every 4 s for the first 90 s until it does (before: twice, then only a warning); (3) if a controller's output port is listed after its input port, the output is found at a later poll and the set-up sent then (before: it was never sent). Each resend is logged as "set-up sent again". Tests: tests/test_midi.py. Not tried on a real boot.

## 0.10.16a2
- Roy 2026-12-19: the agent only concerns BIOME; the extra process check is removed.

## 0.10.16a1
- **Optional start-at-login for gigs (Roy chose option A, 2026-12-19; proposal gig/auto-start-proposal.md).** New `deploy/macmini/mini/autostart.sh`, reached as `macmini.sh autostart on|off|status`. OFF unless you run `on`. `on` installs a per-user LaunchAgent (`com.biome.autostart`, desktop session only). At login it waits for the desktop session (up to 2 min) and the UMC22 (up to 1 min, then goes on anyway), then runs the gig watch, which starts BIOME through Terminal as `start` always has. A deliberate `stop` ends the watch and launchd does not restart it. Pause one boot: create `~/BIOME/run/no-autostart`. `off` removes the agent and leaves BIOME playing. Log: `~/BIOME/logs/autostart.log`. Scripts only; no BIOME code changed (version bump only). Includes the 0.10.13a1 to 0.10.15a1 gig watch commits.
- Tested in the cloud with stand-ins for launchctl, who and system_profiler: plist is valid, on/off/status, pause file, and `run` ends in the watch. NOT tried on the mini: login, power cycle, headless.

## 0.10.15a1
- **`start` ends an audio server left behind by a BIOME that is gone (Roy, 2026-12-19: after deploying 0.10.14a1, status showed "BIOME: not running" with an orphan scsynth at 37% CPU).** `biomectl.sh start` (so also `restart` and `watch`) now ends a scsynth on BIOME's own port (57510) before launching, since it holds the port and can stop the new BIOME sounding. Other apps' audio servers are never touched. Cause of that BIOME not running is not yet known (needs the log). Scripts only. Tested with a stand-in (cloud).

## 0.10.14a1 (0.10.13a1 plus the stuck-stop fix)
- **A BIOME that would not quit no longer blocks deploy and start (Roy, 2026-12-19: deploy of 0.10.13a1 stopped with "BIOME is still running after 15 s", `stop --force` missed it, two restarts said "did not start within 20 seconds").** The new build never got to run: the old BIOME was stuck while quitting and its single-instance guard refused the new one. Changes in `biomectl.sh` only: `stop` ends a BIOME that has not quit after 15 s (it used to give up and abort the deploy); `stop --force` also ends the PID-file process and its children and waits until they are gone; BIOME's Python is now found case-insensitively (macOS shows `Python.app`); a start that fails prints the last 15 log lines. Tested with a stand-in that ignores the quit signal (cloud). The 0.10.13a1 notes below still apply.

## 0.10.13a1
- **Gig watch (Roy, 2026-12-19, gig readiness review).** `macmini.sh watch` (or `~/BIOME/bin/biomectl.sh watch` in a Terminal on the mini) starts BIOME if it is not running and starts it again within about 3 s if it ends by any means (crash, kill, window closed). Ctrl-C ends the watch and leaves BIOME playing. `stop` and `stop --force` end the watch too (they write `~/BIOME/run/stop-requested`; `restart`/`start` clear it, and the watch waits 20 s for that). After 5 endings in 2 minutes it waits 30 s between tries. A left-over scsynth is cleared first. Only one watch at a time. Log: `~/BIOME/logs/watch.log`. No auto-start at login, no kiosk, nothing runs unless started. Shell scripts only, no BIOME code changed (version bump only). Does not detect a frozen but running BIOME.
- Tested with a stand-in BIOME (cloud): starts it, restarts after kill -9, refuses a second watch, ends on stop. Not tried on the mini.

## 0.10.12a1 (was 0.10.10a3 before the merge with the Line in fix 0.10.11a1)
- **ORBITAL OR-I3: links, scenes, restore, player guide (Roy: "do last stage", 2026-12-19).** Python only, no extra DSP. Version bumped past the Line in fix that is also labelled 0.10.10a2 on main.
  - **Links:** a soft spring between two objects (resting length = their distance when linked, 1 to 3.5 pads; strength 0.6, light damping, pull capped at 1 pad/s^2, speed eased above 4 pads/s; the lighter object moves more; locked objects stay on their circle). At most 4. Launchpad Pro: Shift + one object, then another (again to unlink; the same one twice cancels). Screen and iPad: a Link chip, then two objects. A line is drawn between linked objects. A link goes when either object goes. A ripple goes to a linked object before the nearest one.
  - **Scenes and living state** keep links (old scenes load with none; bad entries are skipped). Chains and Calm are transient and are not saved; Pull, Touch and chain settings are ordinary settings and are saved as before.
  - The screen's side chips are now eight, sized to fit the grid's height.
  - New player guide: docs/ORBITAL-interaction-guide.md. The manual PDF waits until 0.10.x testing ends.
- Tests: link, unlink, cancel, limit, spring pulls and stays bounded, lighter moves more, removal drops links, save/restore (old and bad states), picture state and chip, ripple prefers a linked object. Offline soak: 8 objects, four links, full Pull, chain length 4, 240 s: max speed 4.0 pads/s. Not run here: the Qt picture test (this container has no libEGL), so the screen chips and link line are untested in the cloud.

## 0.10.11a1
- (Numbered 0.10.11a1 so it cannot clash with the ORBITAL builds, which are also named 0.10.10aN; the deploy skips a build whose name the mini already has.)
- **Fix: Shift + Fixed Length (PRISM Line in on and off) did nothing useful with the Instruments page open** (Roy). Cause: with that page open, Launchpad Shift belongs to the page (keep an instrument in the background), and the press was swallowed there, so the instrument never knew Shift was held and Fixed Length switched the Instrument source instead. The instrument now hears Shift's press on that page too. With the page closed it already worked. RESONANCE's Shift + Fixed Length (Evolve shape, Rhythm mode only) is a different instrument and does not clash.
- Test: Shift + Fixed Length on the Instruments page switches Line in (tests/test_lcxl_sparse.py).

## 0.10.10a2
- **ORBITAL OR-I2: Touch behaviours and chains (Roy approved 2026-12-19; proposal depth/orbital-interaction-v3.md).** Python only: no new synth and no extra DSP. Everything defaults to today's behaviour.
  - **Touch** (Bounce default, Stick, Split). *Stick*: a sounding collision (not locked objects) joins the lighter object into the heavier one, which keeps the momentum of both (capped at 6 pads/s) and plays the soft low absorb note; the lighter slot is free again. *Split*: a gentle new object (at most 3 pads/s) leaves the touch if a slot is free, at most once every 6 s, never next to the sun.
  - **Chains:** **Chain length** (0 to 4, default 0 = off), **Chain delay** (1 to 4 beats at the Tempo, never under 1 s, wandering by at most 12% slowly), **Chain fade** (how much quieter each link is, default 0.5 = x0.65). A collision or close pass hands a soft glow to the nearest object not yet in the ripple; it sounds later as a soft "chain" note (60% brightness, 0.8 level). At most 3 ripples at once, one ripple per object every 3 s, and chain notes use the same notes-per-second budget and 16-note cap as every other note (dropped notes just end the ripple).
  - Controls: Launch Control strip 6 top = Chain length, strip 7 top = Touch, strip 7 middle = Chain delay (Chain fade on the Controls page and iPad); Launchpad Pro MK3 Shift + Duplicate (left_4) steps Touch (left_1, left_2 and left_8 are shared buttons, so the proposal's left_2 is not used); a Touch chip on the screen and iPad. The existing white flash on a pad shows each ripple note (no new drawing).
- Tests: defaults change nothing, Stick keeps the heavier and respects locks, Split is gentle, rate-limited and needs a slot, ripple timing, level and bounds, no object twice, budget, Shift + Duplicate, chip, mapping, presets. Offline soak (cloud, 240 s, 8 objects, full Pull, chain length 4, each Touch): at most 3 ripples, at most 16 ringing notes, max speed 4.8 pads/s, chain notes about 1.4 a second at most.

## 0.10.10a1
- **ORBITAL OR-I1: slow pull between objects, Calm, softer collision touch (Roy approved 2026-12-19; proposal depth/orbital-interaction-v3.md).** Python only: no new synth, no extra voices, no extra DSP.
  - **Pull between objects** (0 to 1, default 0 = exactly as before). Each object is pulled towards the others, heavier families harder (Low 4, Glass 2, Bell 1, Pluck 0.5, scaled by the Mass knob). Softened at close range, capped at 1 pad/s^2, low-pass smoothed (0.6 s per object, 2 s for the knob itself), with a soft speed ceiling at 4 pads/s so orbits lean and wobble but settle. Locked orbits are not pulled.
  - **Calm:** for 10 s, fading in and out, speeds ease towards the quiet circular orbit at each object's distance (same direction of travel) and the pull loosens. Nothing is removed. Launchpad Pro MK3: Shift + Play (left_7). The proposal said a free left button, but left_1, left_2 and left_8 are shared (arrows, Record). Screen and iPad: a Calm chip.
  - **Softer collisions:** collision notes keep 60% of their brightness and a level of 1.15 (was 1.4). The attack itself is unchanged (it needs a SynthDef change; offered for a later stage if wanted).
  - Controls: Launch Control strip 5 bottom knob = Pull (the one bottom-row knob on strips 1 to 5; the sparse-layout test allows it for ORBITAL); an Interaction group on the Controls page and iPad; ORBITAL factory presets name Pull 0.
- Tests: Pull 0 changes nothing, pull direction and weight, cap and bounds over 20 s of close contact, knob glide, Calm fades in and out, Shift + Play, soft touch, mapping, controls group. Offline soak (cloud, 120 s, 8 circular starts, 3 seeds): max speed 4.4 pads/s at full Pull, energy not growing.

## 0.10.9a4
- **RESONANCE RS-K3: Evolve and Follow (Roy approved 2026-12-19).** Python only, no DSP, no new synth. Rhythm mode.
  - **Evolve** (0 is off, default off) adds a slow arc to the loop's development on top of the Development knob. **Shape** (Hold, Build, Break, Return) and **Evolve length** (4, 8 or 16 bars) pick the arc. The arc is read from the beat clock, so it stays on tempo, and every shape is continuous and joins its own start, so a cycle never steps (a test scans every shape for steps). *Hold*: nothing. *Build*: more ratchets and glitches rising for three quarters of the cycle, then easing back to the loop as played. *Break*: more dropouts, the loop thins and fills back in. *Return*: starts developed, settles to the loop as played in the middle, swells again. **A change from the proposal:** it listed the Return shape as "comes back"; every shape comes back, so Return is the one that starts developed.
  - **Gentle chaos:** a slow bounded drift (low-pass noise steered back to the middle, time constant 8 beats) leans the arc by at most 10%; changes of setting glide over about a beat. Glitch keeps its existing default (gaps and stutters; Roy had approved them in RS-E); nothing is made harsher.
  - **Follow** (Off, every 2, 4 or 8 bars): at the bar line, roll on to the next pattern that holds a loop; empty patterns are skipped; nothing happens with fewer than two. Not while recording or while a switch is waiting.
  - Controls: Launch Control strip 6 top = Evolve, strip 7 middle = Evolve length; Launchpad Pro MK3 Shift + Fixed Length steps the shape (Fixed Length alone still steps the loop length); Shape, length and Follow are also on the Rhythm tab of the Controls page. **Changes from the proposal:** the Launchpad shape step is on Shift + Fixed Length, not Shift + Quantise, because Shift + Quantise already brings Development back to 0 (approved earlier), and Kit tone took strip 7 top so Evolve length is strip 7 middle. The info panel shows the arc's position while Evolve is on.
- Tests: shapes bounded and continuous, drift slow and bounded, glide, Evolve off changes nothing, busy adds hits and sparse removes them, it moves with the clock without steps, Follow skips empty patterns and does nothing with one, controls and mapping.

## 0.10.9a3
- **RESONANCE RS-K2: patterns (Roy approved 2026-12-19; proposal depth/resonance-rhythm-v2.md).** In Rhythm mode there are now four patterns, A to D, each its own loop with its own length. Python only, no DSP and no new synth.
  - Choosing a pattern **waits for the bar line** (the switch happens inside the clock step, on the beat, so it never drifts). Choosing the playing one again cancels the wait. An empty pattern is silent and the clock keeps running; with nothing playing a choice is immediate. Record, Clear, Quantise and the rest act on the pattern playing; **Clear clears only that pattern**.
  - **Copy to next** copies the playing pattern over the next one (D wraps to A). **Variation** makes a gentle copy in the next slot and queues it: each hit may sit one sixteenth either side of where the *root* pattern had it (so a chain of Variations never wanders further than that), about 1 in 12 hits drops (never below three real hits), velocities stay within about 12% of the root's, and up to three quiet ghost hits (velocity 0.18 to 0.3) are added; last time's ghosts mostly fade. It replaces what was in that slot.
  - Patterns are in scenes (old scenes load as pattern A). A pattern holds at most **128** hits (it was 256 for the one loop; the proposal said 128).
  - Controls: Launchpad Pro MK3, Shift + the row under the grid: pads 1 to 4 = patterns A to D, pad 7 = Variation, pad 8 = Copy to next (the pads show playing, waiting and filled). Launch Control upper buttons 5 to 8 = patterns A to D (lit the same way). Screen and iPad chips: Pattern (steps to the next), Variation, Copy to next; the info panel shows "Patterns: [A] B . ., next B". The Launchpad X has no RESONANCE buttons, so it uses the screen.
- Tests: bar-line landing, cancel, empty pattern, Clear, Copy, a 40-step Variation chain stays within a sixteenth of the root, save and restore (and old scenes), the hit cap, Launchpad, Launch Control, chips and the web page.

## 0.10.9a2
- **RESONANCE kits louder (Roy: "all kits seem a little quiet even at max").** The synth's `amp` stops at 0.25 and Classic hits already reach it, so there was no room in Python. New `gain` input on the three biome_res_modal SynthDefs (0 to 4, default 1 = the earlier sound; rebuilt with sclang, the engine lists it), used only in Rhythm mode: Classic 1.7 (+4.6 dB), Wood, Soft glass and Skins 2.0 (+6 dB), Sub 2.2 (+6.8 dB). Outside Rhythm mode nothing changed.
- Checked in an offline render of every kit row at full velocity (my cloud check, the mini will differ): RMS over the first half second was Classic -44 to -38 dB, new kits -45 to -36 before; now Classic -42 to -34, Wood -41 to -33, Soft glass -35 to -31, Skins -36 to -31, Sub about -30. Worst peak 0.22 (-13 dBFS), so no clipping from one hit; the safety synth still sits after it. Sub at 2.5 was 3 dB hotter than the rest, so it is 2.2. Classic is Roy's old sound brought up by 4.6 dB, not left as it was, because its top rows were the quietest.
- Tests: gain per kit, none outside Rhythm mode, the engine accepts it.

## 0.10.9a1
- **RESONANCE RS-K1: kits, row levels and mutes, Kit tone (Roy approved 2026-12-19; proposal depth/resonance-rhythm-v2.md).** In Rhythm mode the four rows of the sculpture now take their sound from a **kit**:
  - **Classic** (default; exactly the earlier sound), **Wood**, **Soft glass**, **Skins**, **Sub**. All five reuse the existing modal synth, so there is no new SynthDef and no new DSP; the new kits use no metal, hardness at most 0.5, and the Sub kit never goes below 35 Hz.
  - **Kit row 1 to 4 level** and **mute** (screen, iPad, presets and scenes carry them; a mute only counts in Rhythm mode).
  - **Kit tone** (Soft to Normal, default Normal = the kit as written): Soft makes the strike duller, takes away the noise tick and limits the upper modes. It only ever takes top end away.
  - Controls: Launchpad Pro MK3, Shift + the row under the grid pad 5 or 6 steps the kit back or forward, and Shift + Duplicate steps it forward. Launch Control XL: strip 7 top knob = Kit tone; upper buttons 1 to 4 mute the four kit rows (Rhythm mode). **A change from the proposal:** it put Kit tone on strip 5 bottom, but the sparse layout keeps that row dark, so it is on strip 7 top (free). The Launchpad X has no RESONANCE buttons, so kits there are chosen on the screen or iPad.
- Tests: Classic equals the old table, every kit is valid and soft, a new kit changes the voicing, Sub floor, row level and mute, Soft tone only takes away, Launchpad Shift pads, and the shipped Launch Control mapping.
- The kit numbers are first guesses; how they sound is Roy's to judge. Not tested on the mini.

## 0.10.8a1
- **MYCELIUM stage 3b (MY-T3b; Roy approved 2026-12-19): Shared bloom and Texture.** Two new settings at the end of the Layers tab, both 0 by default (the earlier sound):
  - **Shared bloom** (0 to 1): a faint common wash under each cluster of **3 or more touching organisms** (the same neighbouring cells the ecosystem uses): a low hum (the cluster's average pitch, folded under 220 Hz, with a soft fifth and octave) and a soft wide band of mist above it, swelling on its own 20 to 40 s cycles, drifting slowly across the stereo field. Level follows the setting and the cluster's average energy. **At most 2 washes**, none start while the DSP average is above 50%, a wash follows its cluster as it grows or shrinks, and it fades in and out over 8 s. At 0 there is no wash voice at all.
  - **Texture** (0 to 1): one macro that lifts Warmth, Hum, Mist body, Haze, Grit, Grain shape and Grain drift together (factors 1, 0.5, 0.6, 0.3, 0.15, 0.7 and 0.6). The voice uses the larger of each setting and Texture times its factor. **A small difference from the proposal:** it does not move the other knobs (they stay where you set them), which avoids a flood of changes and lets you fine-tune on top. It adds no cost of its own beyond what those settings cost; turning it up swaps voices to the fuller versions with the usual crossfade.
- Offline check on a real scsynth (my own, mini numbers will differ): a wash costs about as much as one or two Mist voices (run time with 30 s render: none 0.08, one wash 0.11, two 0.15 s); nothing above 3.5 kHz or below 35 Hz; level about -41 dB RMS at full setting and energy, quieter than a single Drone at the same amp.
- Tests: no wash while off, clusters of 3 or more get one (cap 2, low, quiet), loners none, fade-out when set to 0, none while busy, Texture lifts the voices without moving the knobs; range test covers the new settings and the wash voice; presets carry the two settings at 0.

## 0.10.7a2
- **MYCELIUM: step a strip's voice type from the Launchpad (Roy).** Hold a species button (the row under the grid, buttons 1 to 5) and press the Launchpad's **up** or **down** arrow (left column, the top two buttons, `nav_up` and `nav_down`; the Launchpad X's up and down arrows work the same way): that strip steps to the next or previous of the eight species, and the strip that had that species takes the old one, so none is ever doubled (the same swap as hold-and-seed). **Up = next species in the list, down = previous**; it wraps round. Keep holding the button to keep stepping. The pads then plant that species. Strips are saved in presets already. Without a species button held the arrows do what they did before.
- Hints updated: the Launchpad controls text on the MYCELIUM screen, the mapping note, and the manual source (Strip slots section; the PDF is rebuilt later).
- Tests: test_strip_slots (stepping up and down, swap, wrap, pads plant it, arrows free when not held).

## 0.10.7a1
- **MYCELIUM stage 3a (MY-T3a; Roy approved 2026-12-19): grain shape, Hold, Drift, Pair.** Four new settings on the Layers tab of the MYCELIUM Controls page, all off by default (the earlier grain sound). They act on every voice that plays grains (Spore cloud and any species set to Grains); this is global rather than per voice because per-voice controls would overfill the species tabs (small decision, easy to change):
  - **Grain shape** (0 to 1): longer, softer grains, up to 2.5 times as long; the level stays even.
  - **Grain hold** (Off/On): freezes the wander of the play spot where it is (the spray still blurs it a little); releasing eases back over about 3 s.
  - **Grain drift** (0 to 1): the play spot drifts slowly and smoothly (cycles of 20 to 60 s, bounded) instead of jumping.
  - **Grain pair** (Off/On): a second layer of the **same** sound, an octave lower, read from another spot, slowly swelling and fading. This is not a true second sample (that needs a sample picker; proposed later if wanted). At most 4 organisms carry a Pair at once, and none start one above 50% DSP.
- **Two grain voices (the lesson from 0.10.5a2):** the plain `biome_myc_spore` is used while all four are off; the full `biome_myc_spore_full` is used when any is on, swapped with the usual crossfade.
- Offline check on a real scsynth (my own, 12 grain voices, 30 s; mini numbers will differ): run time plain 0.30, full voice with everything off 0.37, Shape and Drift on 0.44, Hold 0.37, Pair on all 12 0.41 (4 at most in play). Level within 0.1 dB of plain for Shape, Hold and the full voice at zero; Pair adds about 1.4 dB at 12 pairs; no added energy above 2 kHz.
- Tests: grain voice choice, defaults, swaps and the Pair cap (test_grain_mode); range test covers the new settings; presets carry the four settings at 0.

## 0.10.6a4
**Global Tempo, Key and Scale** (Roy chose "always follow, scenes store them" on the proposal lcxl/global-music-proposal.md).
- One Tempo, Key and Scale for the whole of BIOME (`music.tempo`, `music.key`, `music.scale`; defaults Tempo 90, Key A, Minor pentatonic). Every instrument that has them uses the same value: Tempo in MYCELIUM (Pulse), SEDIMENT, ORBITAL, RESONANCE and PRISM (Pulse); Key and Scale in MYCELIUM, ORBITAL and RESONANCE. An instrument's own Tempo, Key and Scale controls (Controls page, track buttons, knobs) now set the global one: they are the same parameter object, so nothing can disagree. They are also on the System page next to Input gain.
- MYCELIUM's Pulse tempo now runs to 200 (was 160).
- **Presets** save nothing for them and ignore what older presets hold (loading a preset never changes your global key or tempo). The factory preset files still contain the old values; they are not used.
- **Scenes** store the global Tempo, Key and Scale and bring them back at the start of a recall (they jump, they do not glide). A scene saved before this build has none and leaves them alone.
- Instruments are told when they change (MYCELIUM's Pulse clock, for example), including ones playing in the background.
- The Instruments page knobs (strip 2: Tempo, Key, Scale) now turn the global values directly; Key and Scale stop at the ends of their lists instead of wrapping.
- Tests: tests/test_global_music.py (7); older tests adjusted (RESONANCE tempo default 90, shared parameter lists).

## 0.10.6a3
- **Tempo, Key and Scale knobs on the Instruments page** (Roy): strip 2 top Tempo, middle Key, bottom Scale. They set the value in every playing instrument that has it (front, background and extras), all landing on the same value (the front instrument's value is the starting point). Tempo moves 1 bpm a tick; Key and Scale one step every 6 ticks, wrapping round. Tempo is in MYCELIUM (Pulse), SEDIMENT, ORBITAL, RESONANCE and PRISM (Pulse); Key and Scale in MYCELIUM, ORBITAL and RESONANCE. An instrument that is not playing keeps its own values. The true global setting (instruments always following one value) is a proposal waiting for Roy: /mnt/project-files/lcxl/global-music-proposal.md.
- Tests: tempo, key and scale knobs (tests/test_lcxl_sparse.py).

## 0.10.6a2
Roy's notes from the 0.10.6a1 mini test (it passed):
- **PRISM Delay feedback is back** on strip 6 middle, with Delay time on strip 6 bottom and Reverb size on strip 7 bottom: the same places as in every other instrument.
- **Instruments (mixer) page: the Launch Control knobs are now global settings** instead of the last instrument's. Strip 1 top Input gain, middle Dry monitoring; strip 6 middle Delay feedback, bottom Delay time; strip 7 bottom Reverb size; strip 8 top Master volume, middle Background level, bottom Swap fade. Every other knob does nothing there and goes dark; the page's faders are still the instrument levels. Closing the page gives the knobs back to the instrument. (My choice of settings; say if you want others. Master volume on a knob is the one to watch for a sudden change: it glides like every knob.)
- **PRISM, Launchpad Pro: Shift + Fixed Length switches Line in** on and off; Fixed Length alone switches only the Instrument source. The button's light shows Line in while Shift is held.
- Tests: 4 new in tests/test_lcxl_sparse.py.

## 0.10.6a1
- **Sparse Launch Control XL 3 layout** (Roy approved the proposal lcxl/lcxl-sparse-proposal.md on 2026-12-19, PRISM option A). One pattern in all five instruments: faders 1-5 voice levels, 6 delay, 7 reverb, 8 master; Delay time and Reverb size on the bottom knobs of strips 6 and 7 (Delay feedback strip 6 middle); strips 1-5 get a top and a middle knob (the voice's two main controls); strip 8 has three slow macros, Life / Feel / Drift (MYCELIUM Growth, Warmth, Movement; SEDIMENT Memory length, Saturation, Pitch drift; ORBITAL Simulation speed, Activity, Friction; RESONANCE Global energy, Random variation, Development). About 22 live controls per instrument instead of about 50.
- **No Shift knob layer.** `KNOB_LAYER = False` in each instrument; a Shift tap no longer latches anything and Shift held does not change what a knob does. Shift still steps Tempo by 10 and still works with the upper buttons where the instrument uses it (Sound choice). Every setting that was only on a removed knob is still on the Controls page and the iPad, and in presets and scenes.
- **Buttons.** No lower row except lower 8, Mute (the one panic button). Upper 1-4 (5 in MYCELIUM) mute a voice, or fade a species in MYCELIUM; none in RESONANCE (the Launchpad mutes materials) and PRISM. Track left/right stay (Tempo; Scale in MYCELIUM), Page up/down stay (previous/next preset). Removed: All off and Record (Launchpad has them), Play (Freeze, Hold still, Pause), seed, latch, lock, loop start/end/hold, Rhythm, loop record and clear, PRISM Sound, Line in, Keep, Lens, Replace.
- **PRISM:** top knobs stay each band's intensity. New live faders `prism.zone_1` to `zone_4` turn band pairs (1-2, 3-4, 5-6, 7-8) down (never above unity), fader 5 is Source level; per-band levels stay on the Controls page. Delay time and Reverb size sit on the middle knobs of strips 6 and 7. Zone faders are not stored in presets.
- Tests: new tests/test_lcxl_sparse.py (10). The older tests that exercise behaviour the old layout put on the Launch Control (loop handles, locks, knob layers, rhythm buttons) now load the old mapping files from tests/legacy_lcxl/ (tests/legacy_lcxl.py). Old layout is also in git history for rollback.

## 0.10.5a2
- **Lighter MYCELIUM synths (Roy's diagnostics for 0.10.5a1: 3 DSP peaks over 100%, worst 106%, five instruments).** I found that the new Warmth and Layers filters and oscillators ran even when the settings were 0, so the layer budget saved no DSP. Drone, Mist and Bloom now have **three voices** and each organism uses the cheapest one that fits: **plain** (`_lite`, exactly the pre-Warmth voice) while Warmth and all four Layers are 0; **warm** (`_warm`, the 0.10.4a2 voice) while Warmth is up and the Layers are 0; **full** while any of Hum, Mist body, Haze or Grit is up. Turning a setting up or down fades the old voice out and the new one in over about a second (the same crossfade as the Sound switch). The sound at each setting is unchanged.
- Offline timing (my own check: 24 voices rendered on a real scsynth, seconds; mini numbers will differ): Mist plain 0.81, warm 1.05, full 2.05; Drone 0.70, 1.05, 1.27; Bloom 0.68, 1.4, 1.6. The plain voices match the original pre-Warmth cost.
- Tests: the voice-name tests use the plain voices; the Warmth test now covers plain, warm and full, the swaps and the return to plain.

## 0.10.5a1
- **MYCELIUM stage 2 (MY-T2; Roy approved 2026-12-19): Hum layers and Mist body.** Four new settings on a new **Layers** tab of the MYCELIUM Controls page (all default 0 = exactly the 0.10.4a2 sound, in all seven factory presets):
  - **Hum:** a very quiet low undertone (an octave below, folded under about 300 Hz, with a soft fifth above it) under Drone, Bloom and Mist organisms, breathing on a slow 10 to 40 s cycle.
  - **Mist body:** a second, wider Mist band that drifts slowly a little below or above the first.
  - **Haze:** softens Mist's top (blends in a 2.5 kHz low-pass). **Grit:** a little soft dust in Mist, kept under about 3.5 kHz.
- **Layer budget** (so a busy field cannot crackle): at most 6 organisms carry a Hum layer (the loudest keep it, with a lead so it does not flicker); a new organism that starts while the DSP average is above 50% gets no new layers (those already sounding keep theirs); dropped layers fade over 2 s.
- New synth settings are also listed in the engine (`INSTRUMENT_SYNTHS`), which 0.10.4a1 missed; the range test now covers Hum, Mist body, Haze and Grit.
- Offline check (my own, not how it sounds): with the new settings at 0 the level and spectrum match 0.10.4a2 within about 0.5 dB; Hum adds a little low energy (for example Mist at 1.76 kHz: 0% to 15% below 300 Hz); at full Haze Mist at 1.76 kHz is about 5 dB quieter with far less above 2 kHz.
- Tests: test_mycelium (settings start at 0, Hum budget holds at 6 of 9, a busy computer blocks new Mist bands, range test), tab lists in test_web and test_controls_tabs now include Layers.

## 0.10.4a2
- **Fix: 0.10.4a1 left MYCELIUM silent on the mini** (Roy; diagnostics showed 411 x KeyError 'warm'). Cause: I added the `warm` synth setting to the three voices and the sound code but not to the engine's list of settings each synth accepts (`INSTRUMENT_SYNTHS`), so every Drone, Mist and Bloom failed to start. My tests used a fake engine that does not check names, and the real-server tests do not run in the cloud, so it slipped through. Fixed: `warm` added for those three synths only.
- New test: every setting MYCELIUM sends to any synth (all species, synth and grain mode, Warmth on) must be in the real engine's list and pass its real argument check; confirmed it fails without the fix.

## 0.10.4a1
- **MYCELIUM warmth, stage 1 (MY-T1; Roy approved the proposal depth/mycelium-warmth-stage1.md).** New **Warmth** setting (0 to 1, MYCELIUM Controls, Sound tab; saved in MYCELIUM presets, 0 in all seven factory presets). **At 0 the sound is the same as before** (offline check: Mist identical, Bloom and Drone within about 0.5 dB on average). At 1:
  - **Bloom:** partials fade out above about 5 kHz (the top ones weigh less), the three close notes of the dense cluster beat at no more than about 0.35, 0.7 and 1 Hz whatever the note, a quiet sub-octave and soft fifth below sit under it, then a soft low-pass (5 kHz) and 35 Hz high-pass.
  - **Drone:** the two-octave-up shimmer partial gives way to a soft octave, the beating partner never beats faster than 0.5 Hz, a quiet detuned low hum is added, a 10 to 30 s swell is added, same soft low-pass and high-pass.
  - **Mist:** the band cannot narrow below a floor that rises with pitch (less whistle), same soft low-pass and high-pass (Air becomes haze).
  - Changes glide over 2 s. No new voices; sine count rises by two or three in Bloom and one or two in Drone.
- Offline check (my own, not how it sounds): at Warmth 1, energy above 2 kHz fell, for example Bloom at 880 Hz from 20% to 1.6%, nothing above 5 kHz in Bloom or Drone, Mist above 5 kHz from 21% to 0.2% at 1.76 kHz. Level is 0.5 to 3 dB lower at Warmth 1.
- Tests: test_mycelium (Warmth default 0, reaches Drone, Mist and Bloom only, changes reach playing synths); presets include the new setting.

## 0.10.3a12
- SEDIMENT: Latch now starts on (Roy: more likely wanted than not). Press the Latch (Duplicate) button to turn it off.

## 0.10.3a11
- Roy's a10 test (confirmed running a10): the saved loop still did not come back on scene recall. **Cause found and reproduced in a test:** when SEDIMENT is one of the *extra* instruments (not the front or background one) and the scene keeps it playing, the scene player only glided its settings and loaded its sounds; it never gave it its living state, so the held loops saved in the scene were never restarted (MYCELIUM, ORBITAL and the others never hit this because a scene with something alive restarts them fresh, but SEDIMENT cannot run twice, so it is kept). A kept extra that cannot run twice is now given its saved state (with "Scenes keep what's alive" on). The a10 fix (a fossil loaded again was freed by the old one's delayed free) was a real second bug, and stays. The new test fails on a10 (0 layers back) and passes now.
- **Log lines you asked for.** On save: "Scene saves SEDIMENT: layer 1 on fossil 1. Fossils in the scene: 1." (or which layers play the live memory and cannot be kept, or that a fossil is still being saved to the library). On recall: "Loading fossils 1 from the sample library.", "Scene recall: 1 SEDIMENT layer(s) to bring back (fossils 1); fossils now loaded: 1.", then "Scene recall: layer 1 plays fossil 1 again (loop 9.4 s)." or why not.
- Tests: tests/test_sediment_scene.py (3, through a real session and the scene file's JSON), tests/test_sediment_loops.py (33).

## 0.10.3a10
- Roy's a9 test: tests 1 to 3 work; **a scene did not bring the saved loop back as playing, and the fossil did not come back consistently.** Two causes found. (1) **A real bug, confirmed on a real audio server:** recalling a scene (or preset) forgets the fossils that are there and loads the saved ones; forgetting a fossil sends a delayed "free the buffers" (a quarter of a second later, so layers can fade), and a saved fossil loaded straight into the same slot was freed by it, leaving the fossil on its button but with no sound in it (the layer then played silence). A slot that is about to be loaded again is no longer freed. In a real-server check the buffer ended up with 0 frames before the fix. (2) A fossil made by Hold is saved to the sample library on a worker thread, which takes a moment; a scene saved in that moment cannot remember it (it has no file yet), which looks like the fossil sometimes coming back and sometimes not. The log now says "Fossil N is still being saved to the sample library... save the scene again in a few seconds." when a scene is saved while a layer plays such a fossil. Also fixed: a fossil reloaded after an audio restart or instrument switch lost its loop points.
- Tests: tests/test_sediment_loops.py (33).

## 0.10.3a9
- SD-L4, second piece: **fossils loop** and **loops in presets and scenes**. A held loop (Shift + OK) now leaves a fossil that **remembers its loop** (start and length inside the copy), and pressing that fossil's gold button replays the loop, not the whole copy with its lead-in. **Shift + OK on a layer already playing a fossil stores its current loop points** in that fossil, so any fossil can be given a loop and reshaped with the same Shift + arrow controls. The loop points are saved with the fossil in presets and scenes, as an extra entry beside the file (`fossil_N_loop`, "start,span"); an old preset without it plays the whole fossil as before, and a bad value is ignored. **Scenes** (with "Scenes keep what's alive" on) now bring back the layers that were playing a fossil or a held loop, with their loop points, way of moving (forward, ping-pong, wander) and direction, once the fossils have loaded (it waits up to 6 s, then gives up on a missing one). Loops over the live memory are not saved: the sound they point into is gone, so Hold them first.
- **Manual notes:** docs/SEDIMENT-loops-guide.md, a player guide for everything in stages 1 to 4 (the PDF manual is not rebuilt, as before, until the 0.10.x testing ends).
- Tests: tests/test_sediment_loops.py (30).

## 0.10.3a8
- SD-L4, first piece: **Morph** (Roy: "yes and yes"). The proposal's glide from the old loop to the new one. Trigger chosen to clash with nothing: **Shift + Latch** arms it (the Latch button pulses white; press again to cancel), and the **next single pad** you press glides the chosen layer (Shift + Clear picks which) to that moment. A morph is a crossfade, not a slide through the memory (a slide would scrub through everything in between, like winding tape): the old layer fades out over **Morph time** (Controls > Loops, 1 to 5 s, default 3, saved in presets) while a new layer on the same layer number (same colour, level and knobs, same way of moving) fades in over the same time at the new moment; both sound together while it happens, and the morphed layer stays after the pad is let go. It works whatever the old layer was playing (a loop, a held loop or a fossil), and a pad pressed while Loop length is on gives a loop of that length. Cost: one extra layer for a few seconds; the fading layers are bounded as before.
- Tests: tests/test_sediment_loops.py (24). No synth change.
- Still to come in stage 4: fossils that remember and replay their loop, loops in scenes and presets, the manual notes.

## 0.10.3a7
- SD-L3, stage 3 of the SEDIMENT loop-control proposal (Roy: "yes"). All of it is slow and smoothed; nothing steps. **How a loop moves:** Shift + Reverse (left column) cycles the chosen loop (the one picked with Shift + Clear) through **forward**, **ping-pong** (the play point goes to the end and back, so there is no seam to hear) and **wander** (the play point drifts about the loop on slow noise, a cycle of about 20 s, never leaving it). Loops made afterwards start in the last mode chosen. Reverse (without Shift) still makes the next presses play backwards. **Loop speed** (Controls > Loops, 0.02 to 2, default 1): how fast the play point travels through the loop, separate from the Speed knob (which is pitch and travel together), so a loop can crawl and smear into a drone without changing pitch; it glides over a second. **Loop drift** (0 to 1, default 0): the read position wanders slowly inside the loop (a cycle of about 25 s, up to 15% of the loop at 1), so a held loop evolves instead of repeating exactly. Defaults give exactly the old sound. The crossfade seam follows the final read position, so it still works with drift. Changing the mode moves where new grains read from; grains already sounding finish, so it does not click.
- The Controls tabs: **Loops** is a new tab holding Loop crossfade and Snap to tempo (moved from Memory) with Loop speed and Loop drift.
- Cost: none measured in the cloud (four looping layers 7.1% with mode, speed and drift against 7.2% without). Real-server test now also runs ping-pong and wander with the slowest speed, full drift and full crossfade (peaks within the ceiling).
- **Not in this stage:** Morph between loops (a pad press gliding from the old loop to the new): it needs a decision on which layer a press replaces, so I left it out for Roy to decide. Stage 4 (fossil loops, loops in scenes and presets, manual) waits.
- Branch: claude/sediment-loops-s3-179760403320085 (the old branch was merged; the project never rewrites history, so a new one).

## 0.10.3a6
- SD-L2, stage 2 of the SEDIMENT loop-control proposal (Roy: "yes"). **Seamless loops.** New setting **Loop crossfade** (Controls > Memory, 0 to 50% of the loop, default 20%, saved in presets; 0 is the old hard seam). The layer synth (`biome_sed_layer`, recompiled) now shares each grain that starts in the last part of the loop (the first part when playing backwards) between two readers by chance, in equal power: one reads the loop as it is and fades out, the other reads the sound just before the loop's start and fades in, so the loop is already reading what leads into its start when it wraps. The grain count and the level stay the same. Cloud, JACK dummy, four looping layers: 7.1% with the crossfade against 7.2% without, i.e. no measurable extra cost; a real-server test covers it. A **held loop** now keeps up to half a loop of lead-in in its copy (the copy is that much longer, up to the 30 s limit) so the crossfade has sound to blend with; a fossil played from its button has none, so its seam stays hard.
- **Musical loop lengths.** The Loop length button now cycles free, 1, 2, 4, 8, 1/2 and 1/4 beat (before: free, 1, 2, 4), at the Tempo. **Half and Double:** Shift + Loop length halves the chosen loop, Shift + Hold still doubles it (the start stays, glided like the handle edits). **Snap to tempo** (Controls > Memory, Off by default): arrow edits move a quarter beat at a time and Half/Double land on quarter beats.
- Not in this stage: the screen's loop bar, loop direction, speed, drift, morph (SD-L3), fossil loops and loops in scenes and presets (SD-L4). Tests: tests/test_sediment_loops.py (22), one more real-server case in tests/test_sediment.py.

## 0.10.3a5
- Roy's a4 test: Shift + arrows work (log shows edits on layers 1 to 3); but there was no way to choose which loop is edited (it was always the one played last). **Shift + Clear chooses the next playing layer** (layer 1, 2, 3, 4, then round again). The chosen loop's pads are drawn brighter (the other loops dim) whenever more than one layer plays, and the log says "Editing layer 2 (pink)". A newly started layer becomes the edited one again until you choose another. Only the Shift + Clear combination changed; Clear alone (hold + pad stops a layer) is unchanged.
- Tests: tests/test_sediment_loops.py (17).

## 0.10.3a4
- Roy's a3 test: the loop picture is clear, but Shift + arrows "just navigated". Cause not confirmed from the cloud (the tests pass with the real button path), so this build does two things. **Every Shift + arrow press now says in the log what happened:** when it cannot edit, the line says why: no layer playing (a loop stops when the pads are let go unless Latch / Duplicate is on, the most likely cause), or a page open. And the Shift hint is logged the first time Shift is held, whether or not a layer is playing, so the log proves Shift is seen. **Shift + arrows now also work while the screen is on its Controls view** (a3 refused there; the Shift arrows had no other job on that view).
- Tests: tests/test_sediment_loops.py (16).

## 0.10.3a3
- Roy's test of a2 (he actually ran 0.10.2a3: the deploy said the old BIOME was "still running after 15 s" and the restart started the old release; stop --force first). His feedback: the left-column Shift buttons were confusing and the two loop pads looked wrong (one still, one moving).
- **Loop editing moved to the arrows.** Hold **Shift** while a loop plays: **left arrow** = loop start earlier (longer), **right arrow** = start later (shorter), **up arrow** = loop longer (end later), **down arrow** = shorter (end earlier), **OK** (Session) = Hold this loop. Done through `Sediment.intercept_shared`; only while Shift is held, a layer is playing and the Launchpad shows the playing view (not the Controls, Samples or Instruments pages). Without Shift the arrows navigate as before. The left column is back to its old jobs (the a2 Shift meanings are gone). The Launch Control buttons stay.
- **A loop now lights its whole stretch.** Before, the held pad (older edge) drifted down with the sound while the second pad stayed fixed where it was pressed, which looked like a pad moving "continuously" and a pad standing still. Now every pad in the loop is lit dim in the layer's colour, its **start** (older end, left in the row) at full colour and its **end** (newer end) paler, and the whole thing travels down the grid as one piece as the sound ages.
- Shift: a one-line hint is logged the first time Shift is held with a layer playing. Shift + pad (keep a fossil) is unchanged and covered by tests; it refuses a silent pad with a log line.
- Tests: tests/test_sediment_loops.py (14).

## 0.10.3a2
- Roy: loop editing on the Launchpad rather than the Launch Control. Every Launchpad Pro MK3 button was already taken, so the left column gets a second meaning while **Shift** (top-left corner) is held: Clear = **Hold this loop**, Latch = loop **start earlier**, Reverse = start **later**, Loop length = **end earlier**, Hold still = end **later**. Without Shift they do what they always did. The Launch Control buttons stay as well. Same step (8% of the loop) and glide as before; the finer step (2%) is still on the Launch Control Shift only, since the Launchpad's Shift is busy being the layer key.
- Change: Shift used to keep the playing layer as a fossil the moment it was pressed. That would have made a fossil every time you used Shift to edit, so it now happens when Shift is let go **without** having been used for anything (Shift tapped alone). Shift + pad and Shift + fossil button are unchanged.
- Tests: tests/test_sediment_loops.py (12).

## 0.10.3a1
- SD-L1, stage 1 of the SEDIMENT loop-control proposal (/mnt/project-files/depth/sediment-sample-handling.md; Roy: "yes"). **Loop handles:** once a layer loops (two pads in a row, or a Loop length), its start and end can be nudged without losing it. Launch Control XL 3 buttons on strips 5 and 6: upper 5 / lower 5 move the loop **start** earlier / later, upper 6 / lower 6 the **end** earlier / later. A press moves the handle by 8% of the loop (at least 0.05 s); with the Launch Control Shift held, by 2%. They act on the layer played last. A loop never gets shorter than 0.25 s, and its older handle stops 1 s short of the memory's wrap point. Every edit **glides**: Python sends the new start and length in small steps about every 0.05 s (time constant 0.3 s, so the move is 95% done in 0.9 s) instead of a jump, and never swings through the memory's wrap point. No SynthDef change.
- **Hold this loop:** Launch Control upper button of strip 7, or Shift + Latch on the Launchpad Pro. The loop is copied out of the memory into a free fossil slot (so it is also a fossil, saved to the sample library like the others; at most 30 s, 8 slots), the layer is latched so it keeps playing after the pad is let go, and about 0.4 s later it is moved onto the copy, where the memory can no longer wrap over it. The layer then lights its fossil button, and its handles work inside the copy. Forgetting that fossil stops the layer. If Shift just kept that same loop as a fossil, Hold reuses that fossil instead of making a second one.
- Same grain engine, no new voices: DSP is unchanged in the cloud tests (a copy is server memory, not processing).
- Not in this stage: the loop bar on the screen, crossfade, musical lengths (SD-L2); direction, speed and drift (SD-L3); loops in scenes and presets (SD-L4). Tests: tests/test_sediment_loops.py (10).

## 0.10.1a28
- Flatter scene recalls (Roy: scene changes are what push the DSP). The new instruments of a scene now start in a planned order: the first one waits a gap (before, it began in the very moment the front/background changed and the old extras started fading), the cheapest start first and the heaviest (PRISM) last, and the gap between two starts follows what the two instruments cost, so PRISM has a quiet beat before and after it. Never more than 3 s between starts, and the last start comes before 90% of the Swap fade has run. The sound is unchanged; only when things start. The log shows the plan for each recall: "Start order: mycelium +1.2 s, prism +4.8 s (Swap fade 8 s)." to compare with the diagnostics report.

## 0.10.1a27
- On the Mac mini BIOME no longer sets the audio device's buffer by default (`hardware_buffer_size` 0 in config/macos.json, so no `-Z`). Roy's a26 test: with "card's own" the UMC22 line in was clean, while `-Z 256` left it distorted after every start until the format was re-applied in Audio MIDI Setup. The Audio buffer button on System > Advanced still offers 256, 512 and 1024 (and a saved choice is kept); the Linux and default config still use 256. Latency is now whatever the card uses (not measured here); the DSP load is unchanged, since only the device's buffer differs.

## 0.10.1a26
- Experiment for the distorted line in (Roy: clean after he re-applies the UMC22's format in Audio MIDI Setup, distorted again after every BIOME Reopen audio, so BIOME's own start of the server puts the card in the bad state). BIOME starts scsynth with `-Z 256`, which makes it set the card's hardware buffer size, and a USB card can reconfigure its stream for that. System > Advanced "Audio buffer" now has a fourth choice, "card's own (BIOME sets none)", which leaves out `-Z` (the channel counts are already 2 and 2, and the rate is already left to the card). The log now also shows the exact options the audio server was started with ("Audio server started as: ..."). Not a fix until Roy confirms it on the mini; the default stays 256.

## 0.10.1a25
- Line in distorted when first switched on (Roy: changing the format in Audio MIDI Setup and back cures it). Cause not confirmed; a rate mismatch between the input and the audio server is the first suspect. Each time PRISM's Line in is switched on, the log now says "Line in on: input X is set to N kHz; the audio server runs at M kHz; input mode ...", and if the two differ the System page shows a WARNING (tap Reopen audio, or set 48 kHz in Audio MIDI Setup). No automatic reopen yet. The input's channel count is not logged (no safe Core Audio call in place for it).

## 0.10.2a3
- PRISM-G3, stage 3 of the PRISM proposal (Roy: "start stage 3"). **Lens amount** (Controls > Operations, saved in presets, default 1): one master control that scales every band's operation together, including Pulse depth, Regenerate feedback and the Freeze weight; glides over half a second. 0 is the untouched sound. **Instrument heard direct** (Controls > Source, a routing setting, not in presets, default 1): when PRISM listens to another instrument, how much of that instrument's own lane is still heard beside PRISM; 1 is Blend as before, 0 is the same as Replace (Replace still works and wins). Implemented as `Instrument.direct_share` read by the session's lane levels. New factory preset **Soft lens** (light Smear and Stretch, Gentle, Blend time 4 s, Lens amount 0.7); all presets name Lens amount. Player guide (docs/PRISM-player-guide.md) updated. The full manual PDF is not rebuilt (waits for the 0.10.x merges, as noted before).
- Not merged in this build: a23/a24 (Clear on PRISM) from claude/project-thread-k4px0j.
- Tests: Lens amount reaches every band and Freeze synth, ranges, Instrument heard direct on the lane level (between Blend and Replace).

## 0.10.2a2
- Roy's a1 test: smooth Freeze "much better", but "mini dropouts" (DSP peaks 101-112% with five instruments and all eight bands frozen). **Cap:** at most four bands use the full smooth Freeze synth at once; the fifth and later use a lite one (`biome_prism_frzl`: 4 grains instead of 8, one read for both sides, so the same warm sound but less wide and about half the cost), made the first time it is needed. `FREEZE_FULL_MAX` in `biome/instruments/prism.py`. Cloud, eight bands frozen: 21.4% (a1: 23%), level with the classic Freeze (21.2%). The mini's own figure is still to be read.
- PRISM-G2, stage 2 of the PRISM proposal (Roy: "go ahead"). **Gentler blends:** new setting **Blend** (Gentle / Classic, default Gentle) and **Blend time** (0.5 to 8 s, default 2 s), in Controls > Operations, saved in presets. Gentle mixes Stretch, Pitch, Smear, Scatter and Freeze in as a share that follows the knob as intensity^1.5 (a quarter of the knob is about an eighth of the effect; before, 12% of the knob was already all of it), the untouched band is what is left (so "a little Smear" is a real place on the knob, and the pad's lowest velocity is a light touch), and every share glides over Blend time, so an operation fades in and out instead of jumping and a change of operation on a band is a slow cross-dissolve. Pitch: its distance from the middle follows the same curve. Pulse and Regenerate keep their own meaning of the knob. Classic is the old mix (full effect from a light touch, 0.1 s glide).
- Existing factory presets name Blend: Classic, so they sound as before; Warm halo is Gentle. Presets you saved earlier have no Blend setting and load as Gentle (a lighter touch than before): set Blend to Classic and save again to keep the old feel. A band back on Original keeps its band synth awake for Blend time + 0.5 s so the fade finishes. Cost: none to speak of (a few arithmetic operations per band synth).
- Not yet (stage 3): Lens amount and the instrument Blend balance.
- Tests: settings reach the synths, ranges, the cap (four full, four lite), pause timing; real-server test runs eight frozen bands with four lite.

## 0.10.2a1
- PRISM-G1, stage 1 of the PRISM depth proposal (/mnt/project-files/depth/prism-gentler-blends.md; Roy's tone direction: warm, slow, no whine). **A smoother, slower Freeze.** The old Freeze (a held FFT frame with scrambled phases, which can sound like a steady thin tone) is still there as **Freeze: Classic**. The new default, **Freeze: Smooth**, holds the last one to two seconds of the band, not one instant, and plays them back as long (0.8 s) overlapping grains; the left and right sides read different places that drift slowly (cycles of about 15 to 25 s, never stepping), so a frozen band is wide and gently moving; a soft low-pass at 5 kHz (12 dB per octave) keeps an upper band's Freeze from whistling (the top band, 5 to 20 kHz, becomes a soft shimmer; low bands are unchanged); the level breathes slowly (about 20 s); a measured level match keeps it near the band's own loudness. It fades in and out over **Freeze time** (0.5 to 8 s, default 3 s). The freeze takes hold about 1.3 s after the band wakes (so it has a second or more of sound to hold), then fades in.
- Two new settings, both in Controls > Operations and saved in presets: `prism.freeze_classic` (Smooth / Classic) and `prism.freeze_time`. No new controller assignments. Factory presets name both; **Frozen halo keeps Classic** so it sounds as before, and a new **Warm halo** is the same preset with the smooth Freeze. Presets saved by Roy before this have neither setting and load as Smooth.
- DSP: the smooth Freeze is its own small synth per band (`biome_prism_frz`) that is paused unless that band is on Freeze (and for its fade-out), so a band that is not frozen costs nothing for it. (A first version inside the band synth made every running band 30-40% dearer, so it was moved out.) It reports its fade to the band synth on control buses 100-123 (8 a PRISM copy), which fades the band's own sound out. Cloud, JACK dummy, all eight bands frozen at once: 23% against 17.7% for the classic Freeze; with none frozen the same as before. Needs about 3 MB more real-time memory for the eight buffers (98304 frames each).
- Tests: Python (the settings reach the synths; the Freeze synth runs only while frozen and fading, is paused with its bus cleared, the band stays awake for the fade; classic does not wake it; ranges) and the real-server test now runs Freeze both ways. Offline renders (not a listening test): steady, rhythmic and tonal sources; the smooth Freeze keeps the level within a few dB of the band, left and right nearly uncorrelated, and very little energy above 5 kHz.

## 0.10.1a24
- Clear did nothing on PRISM on the mini (Roy, a22), while it worked on ORBITAL. a22 made Clear act when let go, so Clear + a scene button could clear a scene without wiping PRISM's bands. The cause on the hardware is not confirmed (the tests did pass). Now a Clear held for half a second with no scene button acts by itself, so it works even if the release is not seen; a quick tap still acts on release; Clear + scene button still clears only the scene. Test: `test_clear_still_resets_every_band_with_the_scene_chord_wired_in`.

## 0.10.1a23
- When audio will not start on the chosen devices, BIOME now also checks the sample rate each device is set to in Audio MIDI Setup and, if it is not 48 kHz (or input and output differ), shows it as the System page WARNING line and in the log ("The audio runs at 44.1 kHz, not 48 kHz (USB Audio CODEC 44.1 kHz). Set it to 48 kHz in Audio MIDI Setup."). Before, that warning appeared only after a start that worked (Roy's UMC22 had moved to 44.1 kHz).

## 0.10.1a22
- Clear scenes from the controllers and the iPad (Roy: "clear and scene buttons to clear scenes"). Hold Clear (Launchpad Pro left_3, or the instrument's Clear button) and tap a scene button: the first tap says "Scene N (name) will be cleared: do it again to confirm" in the log, the second tap within 4 s clears it. On the iPad page the Scenes view has a Clear button (two taps, like replacing). The mini screen already had one. On ORBITAL and PRISM, where Clear is a one-shot, Clear now acts when it is let go (and not at all if a scene button was pressed meanwhile); on MYCELIUM, SEDIMENT and RESONANCE, where Clear is a held modifier, it acts at once as before.

## 0.10.1a21
- USB Audio CODEC would not start on the mini (Roy's a20 logs, also at 48 kHz): every attempt with the codec named explicitly failed, while the fallback (no names, the Mac's own setting, the same card) ran fine. Changes: (1) when the chosen input and output are what the Mac's setting already uses, BIOME opens the Mac's setting directly ("The chosen sound devices are the Mac's own setting: opening it directly"); (2) a failed start now logs everything scsynth said and the exact command it was started with (before, only the first generic line); (3) after a fallback the chosen devices are tried again once (`FALLBACK_TRIES`, was 3, every 30 s), because each failed try cut the working sound; Reopen audio or choosing a device tries again; (4) the report's `fallback:` text now says it is running on the Mac setting. Cause of the failure with explicit names is not confirmed: the new log lines should show it.

## 0.10.1a20
- A flapping USB device no longer sends BIOME into reopen after reopen (Roy, 2026-12-17: at start-up the UMC22 kept dropping out and switching, giving cut-outs, then DSP cut-outs later). Every automatic reopen (the Mac's default changed, a device came back, a device changed rate, the chosen devices tried again) is itself a cut-out. After three of them in 3 minutes BIOME stops doing it by itself for 5 minutes and says so in the log ("The sound has been reopened 3 times ... tap Reopen audio when the device is steady"). Reopen audio, the panic hold and the buffer change always work. Limits: `AUTO_REOPEN_MAX`, `AUTO_REOPEN_WINDOW_S`, `AUTO_REOPEN_PAUSE_S` in `ControlThread`.
- The diagnostics report now lists every audio reopen with its reason ("Audio reopens: n", latest 12) and a line with the audio buffer, the devices in use, the chosen devices and whether BIOME is on the fallback, so the first minutes of a start can be read from it.

## 0.10.1a19
- Restart button on the System page (Roy). "Restart BIOME" sits under "Sound stopped? Reopen audio"; the first tap changes it to "Tap again to restart BIOME" (four seconds to confirm), so it cannot fire by accident. It relaunches the whole app through the same script as `macmini.sh restart`: BIOME quits cleanly (voices fade, audio server and controllers released) and starts again from the current release. Scenes, presets and settings are on disk and come back; what was playing does not (it starts as at a fresh start). Only shown on the mini (where BIOME runs from ~/BIOME/releases); it is the same restart the updater uses, logged in ~/BIOME/logs/update-restart.log. Reopen audio is the quick one for lost sound; Restart is for when something else has gone wrong.

## 0.10.1a18
- Fewer cut-outs at big scene recalls (Roy's mini diagnostics: peaks of 103-119% at recalls of five-instrument scenes, with 36-63 synths while the old five and the new five all sounded; the Late 2014 mini has little headroom). Three changes:
  1. A recall whose old and new instruments together would cost more than 45% of the mini (by each instrument's declared cost: PRISM 14, the others 4, test voice 2; a five-instrument scene with PRISM is about 60) no longer overlaps old and new. The old extras leave in about a second, the new ones start one after another, and the front and background change one after the other instead of blending. The log says "A big scene (about N% if old and new overlapped, limit 45%): the old sound leaves first". Smaller scenes still crossfade as before. The limit is `BLEND_MAX_OVERLAP_DSP` in `biome/core/scenes.py`.
  2. A new Advanced setting on the System page, "Audio buffer": 256 (least delay), 512, 1024. A bigger buffer gives the audio thread more room to absorb a short burst of work (a start of PRISM, a recall) at the cost of delay: 512 frames is 10.7 ms against 5.3 ms. It is saved and the sound reopens when you change it. Worth trying 512 on the mini and listening for both the cut-outs and the feel of the pads.
  3. The Launch Control's previous/next scene buttons from 0.10.1a12 are removed (Roy: the Launchpad handles scenes, and those two buttons acted as mutes).
- The test that wants five instruments to overlap five others still passes because it has no PRISM (cost 18 + 16 = 34); a new test covers the PRISM case and fails without the change.

## 0.10.1a17
- The panic control is easy to find (Roy saw none on the System page). The System page now starts with a full-width "Sound stopped? Reopen audio" button, above the sound devices. One tap on that page is enough (it is a deliberate page); it does the same as the holds: the audio restarts on the chosen devices and everything keeps playing. Where the others are: Launchpad Pro and X, hold the All off button for 2 s (Pro: the right-hand column, second from the bottom; X: the second button from the bottom of its right-hand column); iPad and phone page, the "Sound stopped? Hold to reopen the sound" button under the status line at the bottom of the page, held for 2 s.

## 0.10.1a16
- Panic reopen for gigs (Roy: "sound stops" is the worry). One deliberate action restarts the audio server on the chosen devices, and the instruments, scene, mixer and controllers carry on and start their sound again on the new server: hold the All off button (Launchpad Pro right_7, Launchpad X scene_7) for two seconds; on the phone/iPad page hold "Sound stopped? Hold to reopen the sound" for two seconds; the System page's "Reopen audio" tap is still there. A normal tap of All off is unchanged. Also fixed while doing it: after the audio server restarted, extra instruments (the 3rd to 5th playing) were not told, so their sound did not come back; they are now (`engine_replaced` reaches the extras). Tests: the hold on the Launchpad, the command through the page and the control thread, and the extras. Checked in the cloud with a real server: five instruments playing, panic restart, five still playing and the same number of synths (23), no errors. Not tried with a real USB device dropping out.

## 0.10.1a15
- A scene recall that comes in before the last one has finished fading is held (Roy's decision), not run on top of it. The log and the on-screen message line say "Scene change in progress: scene N follows when it ends"; if you tap another scene meanwhile, only the latest is kept ("scene N follows instead"). When the fade (and the fading-out instruments) have ended, the held scene is recalled. This stops the "Not blending: no lane is free" fallback in quick succession. Taps on the Launchpad, Launch Control, screen and iPad all go the same way. Reversible: remove the hold check at the top of `ControlThread._scene_recall`.

## 0.10.1a14
- USB interface at start-up (Roy: he sometimes clicks through the Sound in/out choices a few times to wake the USB codec). If the chosen devices do not start, BIOME now tries them three times in all, 2.5 s apart, and the top bar says "Audio starting: waiting for USB Audio CODEC (try 2 of 3)". If all three fail it falls back to the Mac's setting as before, and then tries the chosen devices again every 30 s, up to three more times ("Trying the chosen sound devices again (1 of 3)"), so the sound comes back to the USB interface by itself once it has woken. The chosen devices were already remembered between runs (settings.json) and still are. Reversible: `START_TRIES = 1` restores the old behaviour.
- Level trims (SEDIMENT +4 dB, ORBITAL and RESONANCE +1.5 dB) measured in the cloud and left as they are. Recording each instrument alone for a minute with the soak test's simulated hands gave very different, mostly silent stretches (MYCELIUM sounded for 19 of 61 s; SEDIMENT, which needs real input to sample, sounded at about -72 dB; ORBITAL and RESONANCE steadily at -59 and -61 dB, against -48 for MYCELIUM when it sounded), so a loudness comparison from them would be a guess dressed as a measurement. Better to set them by ear on the mini: the mixer faders are there for it, and tell me the offsets you settle on. `scripts/soak_test.py --solo` (with `--resonance`) now plays RESONANCE without MYCELIUM behind it, for such measurements.

## 0.10.1a13
- System page tidy (Roy's yes). The Picture and Screen-rate buttons are one "Screen" button that steps through picture at 30 a second, picture at 15 a second, and bars only (what you chose is still remembered between runs; a saved "bars at 30" now shows as bars). Sound in/out, the four sliders, Scenes keep what's alive, Screen and Reopen audio stay on the page; the rarely used ones sit behind "Advanced settings" (hidden at start): the line-in mode, the Screen explanation, the Phone and iPad page with its access code, and updates (each only where it applies). The right-hand column (status and log) is unchanged. Tests: the old Picture/Rate tests now use the Screen button; a new test covers Advanced.

## 0.10.1a12
- Scenes on the Launch Control (Roy's yes). Two buttons that no instrument used, Solo (`solo_arm`) and Mute (`mute_select`), now step to the previous and the next saved scene (wrapping round; nothing happens, and the log says so, with no scene saved). Recall only: saving stays on the Launchpad Pro (Shift + button) and the screen's Scenes page. The two buttons light blue when any scene is saved. Their MIDI numbers (65 and 66, from the Programmer's Reference) have not been tried on Roy's controller.
- Not done, and why: the Launchpad X has no spare button. Its six right-hand buttons are SEDIMENT's fossil slots and the other two are Mute and All off, and the X has no Shift to save with. Giving scenes those buttons would take the fossils off the X, which is a bigger change, so it is left for Roy to decide (the iPad page and the screen already recall scenes).

## 0.10.1a11
- PRISM's "Hear" ticks on the Launchpad (Roy's yes). With PRISM playing, on the Instruments page, Shift + tap on the top pad of an instrument's column (the row that selects the front instrument) ticks or unticks that instrument for PRISM; the pad turns violet while PRISM hears it. Without Shift the top row still brings the instrument to the front. Nothing else moves: the page's rows were all used, so a gesture was chosen over a new row.

## 0.10.1a10
- The diagnostics report now refreshes every 30 s even when nothing is wrong, and starts with a "Running ..." line: uptime, scene recalls seen, number of DSP readings and the time of the latest, and the highest average and peak seen at all (not only over 100%). A clean run now shows what it saw, and a stale file is obvious (the "written" time and the reading count stop moving). The audio server is asked for its load twice a second (was once a second), because its peak figure is held for about a second and could slip between two readings.

## 0.10.1a9
- DSP peaks when PRISM starts (Roy's report: 132% and 140% at PRISM starts in scene recalls, with 8-34% average). Each of PRISM's eight band synths builds a ring buffer (about 1 MB) and two FFT buffers inside the audio thread when it is created, and all eight arrived in the same audio block. They now start 60 ms apart (`PRISM_BAND_GAP_S`); messages to a band that does not exist yet wait for it. Not measured on the mini (the cloud machine never showed this peak), so it needs Roy's report file.
- USB interface busy at start (Roy's log: "Audio did not start on the chosen devices", then a good start). Before giving the chosen devices up for the Mac's sound setting, BIOME now waits 1.5 s and tries them once more.
- "Not blending: no lane is free" was checked and is by design: 5 instruments playing plus 5 more lanes for the fade-out; a recall within 8 s of another still has the old lanes busy and falls back to fade-out-then-in.

## 0.10.1a8
- Tools only: `macmini.sh` hands any command it does not know to the mini's own script (which every command syncs first), so an older checkout on the MacBook still reaches `diagnostics`. A deploy now prints the one-line command to update the MacBook checkout. Without the script at all: `ssh biome-mini '~/BIOME/bin/biomectl.sh diagnostics'`.

## 0.10.1a7
- Fixed the internal error that remained in 0.10.1a5 (KeyError 'resonance.coupling' from session.tick, seen during a scene recall with ORBITAL in front and RESONANCE behind). The session's "recently changed settings" list and its glide list could hold a setting of the instrument that had just left the front; the tick then looked it up on the new front instrument. Both are now skipped for ids the front instrument does not have. Regression test added.

## 0.10.1a6
- The diagnostics report is easy to reach (Roy could not find it: it was in ~/Library, which Finder hides). On the Mac mini it is now ~/BIOME/logs/diagnostics.txt (beside the logs; elsewhere beside settings.json), always shown as a full absolute path, written once at start (so you can check it exists) and then whenever something new happens; a write failure is shown on the System page. Three ways to read it: `macmini.sh diagnostics` (prints it from the MacBook; new command in the deploy tools), "problems report" at the bottom of the iPad/phone page (opens /diagnostics, needs the access code), and the System page's "Problems seen" lines. Also merged main (the 0.10.0 merge and the Mac mini documents) into this branch.

## 0.10.1a5
- iPad and phone instrument selector (Roy). Tapping the instrument's name at the top of the page opens the Instruments view (the old Mixer tab, now called Instruments): a tile for every instrument, a tap starts it (it comes to the front) or stops it, as on the Mac's Instruments page, and below the tiles the mixer rows (level, M, S, F, x). The same rules apply: the computer refuses a start above its DSP limit and says so in the page's message line, and the page needs the access code as before. This reverses 0.7.0's decision to keep instrument switching off the page.

## 0.10.1a4
- Fixed the internal error Roy saw 92 times (KeyError 'resonance.coupling'). An instrument playing behind the front one (RESONANCE as the background or an extra) set its own settings through the session, which looked them up on the front instrument and failed. It happened when RESONANCE started (the Rhythm-mode default from 0.10.1a2 set Coupling at start) and for any later setting from that instrument (Rhythm, Tempo, loop length). Each instrument on its own lane now sets its own parameters. Regression test added.
- Diagnostics (Roy: something that picks these issues up). A light recorder (biome/core/diagnostics.py) keeps every internal error grouped by kind and place with a count, the first-time context (instruments playing, DSP, scene changing) and the last few log lines before it, and every DSP peak over 100% (at most one a 10 s) with the same context. The System page lists the most frequent problems ("Problems seen") and the path of a plain-text report, diagnostics.txt next to settings.json (on the Mac: ~/Library/Application Support/BIOME/), written when something new happens. A new kind of error or a new peak also leaves one line in the log (`macmini.sh logs`). Nothing in it touches audio.

## 0.10.1a3
- PRISM costs far less when its bands are not doing anything (Roy: PRISM, RESONANCE, MYCELIUM and ORBITAL together reached 67% DSP, peaked at 128% and crackled). Every band's operations (Freeze, Stretch, Pitch, Smear, Pulse, Scatter, Regenerate) now run in their own small synth, `biome_prism_band`, which BIOME pauses while the band is on Original and wakes when you press an operation. Cloud figures: PRISM with all bands paused costs about a sixth of what it did (6.6% against 16.7% on the cloud machine, where an empty server reads 4.7%); with every band busy it costs the same as before. Cost of the change: the first time a band is given an operation after it has been idle, the operation is heard about half a second after the press (its short history has to fill first); a band back on Original keeps working for 1.5 s so the operation fades out. The processing itself is the 0.10.0 code; on a steady tone every operation measured the same level as before (Freeze exactly, the others within a few per cent).
- PRISM's planning cost for the scene and DSP budget checks is 14% (was 24%).
- The System page shows the text and place of the latest internal error (Roy's screen showed 62 and the log was not at hand).

## 0.10.1a2
- RESONANCE starts in Rhythm mode (Roy), with Coupling off as when Rhythm is switched on (it returns when Rhythm is switched off). The five non-kit factory presets now say Rhythm off, so they still play the sculpture.
- Sound device watchdog (Roy: the USB interface went quiet after the mini sat idle and a restart; choosing Sound in/out again fixed it). Every 2 seconds BIOME checks the Mac's device list: if the sound input or output it uses is missing, the top bar says "Audio: device missing" and the log and System page say which; when it comes back the sound reopens by itself. If a device's sample rate changes behind BIOME's back, the sound reopens (at most once a minute). New "Reopen audio" button on the System page and in the top bar (while a device is missing): the same as choosing the Sound in/out buttons again, in one tap. Cause of the original loss is not proven; this covers a device that went away, came back or changed rate.

## 0.10.1a1
- Top bar fits at 800x480 with a background instrument: below 1000 px wide the controller lights say LC, LP and LPX (colour unchanged; the mini's window is unchanged). The top-bar test now covers 800x480 with a background instrument.
- A duplicated line in the scene player removed (no change in behaviour).

## 0.10.0
- Final build of the mixer stage: same code as 0.10.0a12, approved by Roy on the mini. Docs refreshed (DEVELOPMENT, TESTING, docs/MIXER-player-guide.md). Known: one MYCELIUM voice may drop briefly at DSP peaks during a scene change and returns by itself.

## 0.10.0a12
- SEDIMENT keeps its held samples and its ability to sample through scene changes. A scene recall used to stop an extra SEDIMENT and start a new one when the scene wanted it in the front or background, losing its held samples and memory; it now comes up into its new role as the same instrument (also when the scene bleeds in). And an old SEDIMENT memory ending after a new one had started no longer frees the new one's recording buffers.
- The scene's new instruments start one after another across the Swap fade, not all in one moment, to flatten the DSP peak during a scene change.

## 0.10.0a11
- Scene recalls really crossfade with five instruments (Roy: it still faded out and in). The engine has 10 lanes (was 6), so the old five can keep sounding, frozen, while their lanes fade out over the Swap fade and the scene's five start straight away on other lanes. Extras that leave used to fade out in about a second.
- An instrument that cannot run twice (SEDIMENT, Test voice) no longer stops a scene from blending: if it plays in both, it stays and its settings glide; only an instrument that would sound twice blocks the blend.
- The log says which way each recall goes ("Recall path: ...": keep and glide, fade out, start fresh, blend or dip) and why a blend was not possible.

## 0.10.0a10
- Scene recalls crossfade again with five instruments. An extra instrument that the next scene also has now keeps playing on its own lane and only its settings glide over the Swap fade (and its level glides); only the extras that differ fade out and the scene's new ones start as lanes free up. Before, every extra faded out first, held its lane, and the new ones came in after. An instrument whose living things the scene brings back (keep what's alive) is still started fresh.

## 0.10.0a9
- Scenes now save and bring back the living state of the other instruments playing (extras), not only the front and background ones: MYCELIUM's organisms, ORBITAL's objects. Before, an extra MYCELIUM restarted with no organisms and was silent (with "Scenes keep what's alive" on).

## 0.10.0a8 (five instruments survive a scene with a long fade, 2026-12-14)

- Roy: still losing the setup when changing scenes (20 s Swap fade, "Scenes keep what's alive" on). Second cause, found by checking
  every path: the scene bleed keeps the OLD front and background on their lanes for the whole fade while the new ones start on others,
  so a scene with three extras needs 2 + 2 + 3 = 7 lanes and there are 6. The extras waited 6 s for a lane, then gave up. Fixes:
  a scene that has extras bleeds only if the lanes for them are free too (otherwise it uses the ordinary fade, and the log says "Not
  blending: ..."); an extra now waits for its lane for the whole fade; the bleed waits for the old extras to leave first;
  and at the end of every recall the log says "Scene N: 5 of 5 instruments playing" or which ones could not start and why.
- Checked and not the cause: the whole-scene cost check (PRISM 24 + four others at 4 is 40, under the 60% limit) and the live-load guard
  (fixed in 0.10.0a7).


## 0.10.0a7 (scene recalls no longer drop extras, 2026-12-14)

- Roy: recalling scenes often took five instruments down to two. Cause: a recall starts new instruments through the same DSP guard as the
  Instruments page, but the load meter still counts the sound that is fading out, so the guard refused the scene's extras (and,
  by the same check, sometimes its front or background change), after the old extras had already been stopped. Reproduced in a test
  (load 58% while recalling). Now: the scene as a whole is checked first, from the instruments' costs, and refused (with a message)
  before anything is stopped if it would pass the 60% limit; while a scene runs, its instruments are started without the live-load check,
  and its extras come back with their saved settings and level.


## 0.10.0a6 (MX-D: scenes remember the whole rig, 2026-12-14)

- A scene now holds the **extra instruments** (settings, chosen sounds and level of each, up to four) and the **mixer**
  (level, mute and solo of every instrument playing; the background one's level is still `bed.level`). Settings only: an extra's living things
  (organisms, objects) are not kept, as before for settings-only instruments.
- Recalling a scene sets the whole rig: the instruments playing as extras fade out, the front and background pair changes as before,
  then the scene's extras start (fading in over the Swap fade, waiting briefly for a free lane) and the mixer glides to its saved state.
  A scene saved without extras therefore stops the extras. While a scene changes the rig, the old background fades out instead of becoming an extra.
- The Instruments-page DSP guard applies when a scene starts extras too (an extra that would pass the 60% limit is skipped with a message).
- Old scenes load as before (no extras, no mixer state).
- Soak: `--mixer` also saves and recalls scenes.


## 0.10.0a5 (MX-C: the DSP budget, 2026-12-14)

- Every instrument declares what one more copy costs on the Mac mini (`dsp_cost`, % of the computer): PRISM 24 (worst case; 18-23% measured), MYCELIUM,
  SEDIMENT, ORBITAL, RESONANCE 4 each, Test voice 2 (before, anything without a figure counted as 8). Roy measured all five at once,
  no line in, at about 26%.
- A new instrument is **not started** if the load plus its cost would pass **60%** (was 70%); the log says why. Five instruments at most.
- Above **50%** with more than one playing, the log says once that the computer is getting busy and that muting does not save any
  (a muted instrument still runs). The old safety stays: above **80%** (was 85%) for 5 s the newest extra fades out.
- The Instruments page heading and the iPad Mixer view show how many are playing, the load, and the limit.
- Scene bleeds keep their own 45% guard, using the same costs.


## 0.10.0a4 (a selector row, 2026-12-14)

- Roy: a selector is still needed next to the on/off toggle. The free top row of the Instruments page is now the selector: tap
  a playing instrument's pad there to make it the one in front (the one you play and edit); nothing stops. White = in front, dim
  colour = playing behind. Final Launchpad layout, top to bottom: **1 selector, 2 solo (yellow), 3-6 level bars (0, -6, -12, -24 dB from the top), 7 mute (red), 8 on/off (the instrument pads)**.


## 0.10.0a3 (a single input plays on both sides, 2026-12-14)

- Roy: the UMC22 line in sounded mono because only one input was plugged in (BIOME read input 1 as left and input 2 as right,
  so the other side was silent). The input stage now has a mode (System page button, remembered): **automatic** (the new
  default: if only one input has a signal it plays on both sides, otherwise stereo), inputs 1+2 as stereo (as before),
  input 1 on both sides, input 2 on both sides, or both mixed on both sides. Checked offline with a file that has a
  tone on the left only: both sides carry it in automatic mode. Needs the rebuilt biome_input synthdef.


## 0.10.0a2 (Roy's mixer feedback, 2026-12-14)

- **A tap toggles an instrument (no Shift).** On the Instruments page (pads, screen tiles, cursor + OK) choosing an
  instrument that is not playing starts it (it comes to the front, everything else keeps playing); choosing one that plays
  stops it (if it was the front one the next one comes to the front). The only instrument playing cannot be stopped.
  Shift + a playing instrument's pad brings it to the front without stopping anything (the screen tile has an F box for the same).
  The page now stays open so you can mix. "Keep current playing" is gone from the screen.
- **Mixer on the Launchpad, bottom-up (Roy's layout).** The instruments are on the bottom row (the selector row moved from
  row 1 to row 8 in global.json). Above them: mutes (red), then four rows of level in green (lowest row = -24 dB, then -12, -6, 0 dB; a bar
  is as tall as the level), then solos (yellow). Tap a level row to set that level, the same row again goes one step down (the
  lowest one: off). Only playing instruments show bars. Launch Control: faders = level (soft takeover), upper = mute, lower = solo.
- **Level trim** (`Instrument.level_trim_db`, applied while more than one instrument plays): SEDIMENT +4 dB, ORBITAL and
  RESONANCE +1.5 dB against MYCELIUM, as a first guess from Roy's report (not measured); move the faders from there.
- **Input clip warning:** if the line-in peak (after the input gain) touches full scale a few times, the log says so
  (at most every 20 s) and what to turn down.


## 0.10.0a1 (the mixer: five instruments at once, 2026-12-14, overnight build for Roy's test)

- **Five instruments at once.** The engine has six lanes (five playing, one spare for scene bleeds). Shift + another
  instrument on the Instruments page now keeps the old background instrument playing as an extra instead of fading it
  out, up to five in all (front, background, extras: `PlaySession.extras`, `players()`). Clear, then an instrument's pad stops it
  (stopping the background promotes the next extra). Choosing a playing instrument's pad brings it to the front.
  A sixth, or one that would take the computer past 70% (instruments declare `dsp_cost`), is not started and the log says why.
  If the computer stays above 85% for 5 s the newest extra fades out first.
- **The mixer (Instruments page).** Each playing instrument has a level (-48 dB = off to +6 dB; the background one is still
  `bed.level`), Mute and Solo.
  - Launchpad: under each instrument's pad, the next row mutes and the one after solos (red = muted, yellow = solo).
  - Launch Control: strip n belongs to the instrument in column n (fader = level with soft takeover, upper button = mute,
    lower button = solo; strips 7-8 as before).
  - Screen: each instrument tile shows a level bar, M, S and x (stop a background one) while it plays.
  - iPad/phone: a Mixer view next to Scenes.
  Mutes only silence; a muted instrument still uses DSP.
- **PRISM hears chosen instruments (Roy).** A tick for each of the other instruments (Hear MYCELIUM, SEDIMENT, ORBITAL,
  RESONANCE, Test voice; all ticked by default): PRISM splits the sum of the ticked ones that are playing, up to four. They are
  switches on the Controls page and chips on the iPad. Instrument on/off stays the master switch; with Line in alone,
  untick all or switch Instrument off. Replace now mutes only the instruments PRISM takes in.
  The synthdef has three more inputs (`lens_bus2-4`, `s_lens2-4`).
- **PRISM defaults to instruments (Roy):** Sound is off and Instrument is on at the start; Line in stays off. If nothing is
  there to hear, the log says what to do.
- Soak: `scripts/soak_test.py --mixer`.
- Not in this build: scenes remember only the front and one background instrument; extras keep playing through a scene change.
  Mixer levels, mutes and solos are not saved in scenes yet.


## 0.9.0 (PRISM final, 2026-12-13; same code as rc3 plus the sample-rate warning)

### Sample-rate warning

- Roy: crackle on the line in with DSP under 20% went away after changing the Mac mini input from 44.1 kHz (32 bit) to
  16 bit. BIOME now asks Core Audio what rate the input and output devices are set to (`audio_devices.nominal_rates`)
  and the rate the audio server runs at; if they differ from each other or from 48 kHz, the System page shows a
  "WARNING:" line under the version line and the log says the same. Nothing is changed automatically.
  Advice added to the PRISM guide: set input and output to 48 kHz in Audio MIDI Setup. (macOS only; unverified on the mini.)

## 0.9.0rc3 (operations glide, save from the pads, 2026-12-13)

- Roy: some scene changes were instant even with a 20 s Swap fade. Cause: stepped parameters jump, and PRISM's per-band
  **operation** (Original/Freeze/Stretch/...) is stepped. Now a recall or scene that changes a band's operation fades: the
  old operation's amount fades to neutral over the first half of the fade, the operation switches there (inaudible), and
  the new one's amount rises over the second half (to or from Original the whole fade is used). Works for PRISM as front
  and as background (`take_step_glide`, `smooth_steps`); Tempo now glides too. A hand on the band's operation or amount
  ends that band's glide. Still instant, on purpose: Sound/Line in/Instrument/Blend-Replace/Keep (routing, not part of
  presets or scenes), mutes/solo (only restored with "keep what's alive"), and other instruments' stepped settings such
  as transpose or choices (no meaningful in-between).
- **Save from the pads:** on the Presets page, hold Shift and tap a dark pad to save the current settings as a new user
  preset (it takes the next free slot, auto-named). Shift-tap one of your own presets: the pad turns red, Shift-tap it
  again within 4 s to replace it. Factory presets are never overwritten. All instruments.

## 0.9.0rc2 (PRISM: a cheap bleed, 2026-12-13)

- Roy: presets brilliant; scene shifts stayed at 18% with no glitch, but scenes no longer bled (the 45% limit counted a
  second PRISM at 24%). Now a scene never starts a second PRISM when one is already playing: the instrument that is already
  there is **kept** (in the same role or moved to the other role), its lane is not dipped, and its settings
  (operations, amounts, levels, positions) **glide over the Swap fade**; only the instruments that are genuinely new start
  and fade in while the old ones fade out. PRISM's scene state is only settings (`Instrument.has_living_state = False`),
  so it also skips the "dip to swap living things" step. The 45% guard stays as a backstop and counts only instruments that
  would really start (`PlaySession._blend_reuse`, `blend_block`).
- **Presets from the pads (all instruments):** open the Presets page (Pro MK3 Sequencer, Launchpad X Capture MIDI, the
  same button that opens the page on screen); the 8x8 pad grid becomes a preset chooser. Pad 1 (top left, row by row) is the
  first preset (factory first, then your own); tap a pad to recall it with the usual glide. Factory presets glow dim in the
  instrument's colour, your own presets dim blue, the current one white, empty pads dark. Press the page button again to go
  back to playing. Launch Control page up/down still steps through presets.
- Tests: PRISM over PRISM keeps the copy and morphs; PRISM changing role is the same copy moved.

## 0.9.0rc1 (PRISM PR-F: presets, soak, guide, and a safer bleed, 2026-12-13)

- **Safer bleed** (Roy: with "Scenes keep what's alive" on, DSP rose to 53% while switching and the sound glitched;
  with it off nothing happened). A scene now bleeds only if the load plus the new instruments' cost stays under
  45% (was: load under 68%). Each instrument may state `dsp_cost` (% of the mini; PRISM 24, others 8). When it would pass,
  the log says "Not blending: the computer would reach about 52% (now 20%, limit 45%). The old sound fades out, then
  the new." and the fade-out-then-in is used. (`PlaySession.blend_block`, `BLEED_MAX_DSP`.) Cloud measurement: DSP returns to
  idle within seconds after instances are released; no start-up spike found. A cheaper bleed (pausing idle PRISM bands)
  needs the PRISM trim, which still waits for Roy's yes.
- **Eight factory presets** (presets/prism): Clean split, Stretched bed, Frozen halo, Pitch ladder, Smear cloud, Pulse grid,
  Scatter dust, Echo bloom. A preset never changes the sources (Sound, Line in, Instrument, Blend/Replace, Keep amount are
  `not_in_presets`, which scenes also leave alone, as for SEDIMENT's source). This corrects 0.9.0a7's note: scenes keep PRISM's bands,
  not its source switches.
- `scripts/soak_test.py --prism`: PRISM in front with MYCELIUM, then ORBITAL swapping in and out every 90 s, pads, presets, source
  chips and knobs by the screen.
- docs/PRISM-player-guide.md updated.

## 0.9.0a10 (iPad Line in, switches on the mini screen, 2026-12-13)

- Roy's test of 0.9.0a9. PRISM's **Line in** switch is on the iPad/iPhone page again (chip and Controls entry);
  switching it on shows the feedback warning in the page's message line. Input gain, Dry monitoring, RESONANCE's
  Input strikes and the hidden ringing switch stay off the page.
- **Switches on the mini**: a control with exactly two choices (Off/On, Blend/Replace, Synth/Grains...) is drawn as a
  switch on the Controls page and a tap flips it, instead of a bar to drag (`ParamView.labels`,
  `ParamSlider.switch`).
- Line-in noise (Roy, all instruments, built-in line in): no change to the shared input stage since 0.8.1;
  the checks sent to Roy are in TESTING.md.

## 0.9.0a9 (scenes blend, readable labels, no iPad zoom, 2026-12-13)

- Roy's test of 0.9.0a8. **Scenes bleed**: PRISM and RESONANCE were never marked as able to run twice
  (`can_blend`), so a scene that involved them fell back to fade out then in. Both can now; with "Scenes keep
  what's alive" on, the old sound keeps going while the new one fades in (needs a free lane and DSP under the busy
  limit; the log says why when it does not blend).
- **Readable labels**: on the mini, slider and button labels and the chips shrink to fit (down to 68%) and are cut
  with an ellipsis instead of running over; slider names drop their bracketed explanation; slightly smaller font.
  On the page, the same names, 13 px, up to two lines.
- **No page zoom** on the iPad page: maximum-scale 1, `touch-action: manipulation`, pinch and double tap blocked.
- Line-in options, mini against iPad (checked in the code, `LEFT_OUT` in web/server.py): the page leaves out Line in
  (PRISM), Input strikes (RESONANCE), Input gain and Dry monitoring on purpose (feedback). It does show PRISM
  Source level, RESONANCE Strike with (including Input) and Input level.

## 0.9.0a8 (RESONANCE: Strike with Input, 2026-12-13)

- Roy found the ringing live input carried on, muffled and metallic, and the setup confusing, and chose option 3.
  **Strike with** is now Click, Sample or **Input** (`resonance.exciter` 0-2; Launch Control lower 2 steps through
  them). With Input each strike (pad, loop or Input strikes) lets a slice of the live input through for Sample slice
  length (new synthdef `biome_res_modal_i`), heard as it comes (Sample heard in the strike) and ringing the object;
  Input level (`resonance.input_level`) is how much. The input stops again when the slice ends.
- "Live input rings objects" (`resonance.input`, lower button 1) is off the controls and the Controls page; the
  parameter and its synth path remain (hidden). Input strikes stays as one switch.
- Real-server test `test_resonance_input_strike_lets_a_slice_of_the_input_through_and_ends`.

## 0.9.0a7 (PRISM PR-E: the phone and iPad page, scenes, 2026-12-13)

- Roy approved 0.9.0a6 (PR-D). The phone/iPad page draws PRISM: eight rows (bands, top = highest) by eight
  columns (operations), the chosen operation lit with its name and amount, every row brightening with that
  band's output; tapping a pad is the same as a Launchpad pad (hold the first pad for a momentary solo).
  Chips: Sound, Instrument, Blend/Replace, Keep amount, Clear. Line in stays off the page (feedback).
  Mute, levels and positions stay on the controllers and the BIOME screen.
- Scenes: a scene keeps PRISM's settings (operations, amounts, levels, positions, sources, Instrument,
  Blend/Replace, Keep amount) and the source sound; recalling one with PRISM in front and Replace on silences the
  other instrument again. Mutes and solos are living state and follow the existing "Scenes keep what's alive" switch.
- The Shift layer (Source level, Output level, Band shift, Sound speed, Tempo, fader 7/8) was built in PR-B and 0.9.0a5.

## 0.9.0a6 (PRISM PR-D: the Instrument source, with the RESONANCE live input fix, 2026-12-13)

- Roy approved 0.9.0a5. PR-D: **Instrument** is a third source switch (Pro MK3 left_6, Launch Control lower 5,
  screen chip; off at start): PRISM splits the other instrument playing, read from its lane bus (the
  background one when PRISM is in front, the front one when PRISM is the background) with
  `InFeedback`. Source level scales it like the others. **Replace** (left_7, lower 6, chip; default Blend):
  the session mutes that instrument's lane (`Instrument.silences_other`, `PlaySession._apply_lanes`), so it
  is heard only through the bands; Blend keeps it as well. With nothing else playing it says so.
- Real-server test `test_prism_splits_another_instruments_lane`; session tests in test_bed.py.
- Mini DSP (Roy): PRISM 18% with every band Original, 20-23% Scatter 100% on all, 22-25% with ORBITAL or
  MYCELIUM behind. Baseline is structural (every band runs its whole chain); a trim awaits Roy's yes.

- RESONANCE live input fix: `biome_res_modal` (and `_s`) read the input bus with `In.ar`, which is silent
  because the input stage runs after the sources (the same bug PRISM had in 0.9.0a1); now `InFeedback.ar`.
  Real-server test `test_resonance_objects_hear_the_live_input` (fails with the old synthdef).

## 0.9.0a5 (PRISM: faders, solo, keep amount, guide, 2026-12-13)

- From Roy's PR-C test. Band faders use a decibel taper (80% travel = unity, 100% = +12 dB, bottom
  silent; the synth's band gain range is 0-4) so the whole travel is useful; default level 80%.
- Launch Control faders 1-8 are bands 1-8: PRISM's mapping assigns fader 8 with `"override": true`, which
  `load_mapping` now accepts to take over a control global.json assigns (nothing else may double-assign).
  With Shift, fader 7 is Output level and fader 8 Master volume. Band 8's knob on layer 2 is gone.
- Keep amount (`prism.keep`, default on; Pro MK3 left_5, Launch Control lower 4, screen chip): a pad keeps
  the hardest press (velocity or pressure) instead of falling to the lowest as the finger lifts.
- Holding a row's first (Original) pad for 0.35 s solos the band while held; a tap sets Original (on release).
  Solo (left_4) + row pad still latches. The screen text explains both.
- docs/PRISM-player-guide.md: one-page player's guide.

## 0.9.0a4 (PRISM PR-C: Smear, Pulse, Scatter, Regenerate, 2026-12-13)

- Roy approved PR-B (0.9.0a3). Pad columns 5-8 are now Smear, Pulse, Scatter, Regenerate (all eight
  columns are operations). Each band has a Movement knob (Launch Control middle row, strips 1-8,
  `prism.mv_N`) and the shared Tempo (`prism.tempo`, Launch Control Shift layer, strip 5).
- Smear: the band's spectrum blurred across neighbouring frequencies (up to 48 bins), levelled back to the
  band's own level. Pulse: the band gated in time with the tempo, depth = intensity, Movement picks
  1, 2, 3, 4, 6 or 8 pulses a beat, each band a little later than the one below so the gates cascade.
  Scatter: short grains read from anywhere in the last two seconds, each with its own pitch (Movement:
  up to a fifth either way) and a separate left and right reader, so the grains land in different
  places in the stereo picture. Regenerate: the band fed back through a delay (Movement: 20 ms to 600 ms),
  intensity up to 0.9, softly clipped and made up so a steady tone does not get louder.
- Checked in offline renders: Pulse at 120 bpm gates at 7.99 Hz with full depth; levels within 3 dB of the
  original except a pure tone fully smeared (-6 dB); Scatter's left and right are uncorrelated; Regenerate
  stays bounded.
- CPU (cloud, JACK dummy, a rough guide): about 12-14% for PRISM with every band on Original, Freeze, Stretch,
  Pitch, Smear, Pulse or Regenerate, 17% on Scatter, about three times 0.9.0a3 (5%) because every band now
  always runs the seven-operation chain. The mini is the real check (System page DSP).
- Screen: tapping under a band steps through all eight operations.

## 0.9.0a3 (PRISM PR-B: Freeze, Stretch, Pitch shift, 2026-12-13)

- Roy approved PR-A (0.9.0a2). New: each band has an operation, chosen by the Launchpad pad
  column (1 Original, 2 Freeze, 3 Stretch, 4 Pitch; 5-8 wait for PR-C). Velocity sets the
  intensity, pressure changes it while the pad is held, and the operation stays on after you let go
  (Original undoes it; Freeze pressed on a frozen band takes a new picture). Pitch: the middle
  intensity is no shift, pressure goes up to an octave, Shift (Pro MK3 top left) held goes down.
- Freeze: an FFT whose magnitudes are held, phases re-scrambled each frame so it is a steady tone.
  Stretch: the band is played back from a ring buffer more slowly (up to sixteen times; the reader
  starts again near live after three seconds). Pitch shift: the same granular reader, plus or
  minus an octave. Every band always runs the same chain, so the cost does not depend on the
  settings. Wet levels are matched to the dry (within about 3 dB; offline render), pitch is accurate
  (440 Hz becomes 879 and 221 Hz).
- Launch Control: top knobs of strips 1-8 are the bands' intensity. Shift (held, or a quick tap
  latches it) gives the top knobs Source level, Output level, Band shift, Sound speed (strips 1-4) and
  band 8's level (strip 8). These moved from the top knobs of 0.9.0a1. Solo is now Pro MK3 left_4 held +
  a row pad (the left pad is Original now).
- Picture: the operation and its intensity at the top of each band; tap under a band to step its
  operation (Original, Freeze, Stretch, Pitch). Pad lights: each row shows its chosen operation.
- Each PRISM synth uses about 9 MB of the server's real-time memory (a ring buffer per band;
  BIOME starts scsynth with 64 MB).
- CPU in the cloud (JACK dummy, a rough guide): about 5% with every band on Original, Freeze,
  Stretch or Pitch alike. The mini is the real check: read DSP on the System page.

## 0.9.0a2 (PRISM PR-A fix: the line in goes through the bands, 2026-12-13)

- Roy tested 0.9.0a1: the line in was heard only through dry monitoring and did not reach the
  bands. Cause: BIOME's input stage writes the input bus after the sources group in the server's
  node order, and `In.ar` returns silence for a bus not yet written in the current block, so PRISM
  (a source-group synth) read silence. PRISM now reads the input bus (and the coming lens bus)
  with `InFeedback.ar` (one block, about 1.3 ms, later). New real-server test: a tone written where
  the input stage writes is heard through the bands and each band's mute removes it (it failed
  before the fix); test SynthDef `biome_test_tone_in`.
- The screen says that an instrument playing in the background is heard as it is and is not
  split until the Instrument source (PR-D).
- Same pattern to check elsewhere: RESONANCE's live-input excitation (`biome_res_modal` reads
  `in_bus` with `In.ar` from the sources group) may be silent for the same reason. Not changed.

## 0.9.0a1 (PRISM PR-A: separation, 2026-12-12)

- Roy approved the PRISM proposal (DESIGN_SPEC R17) and added: PRISM can run on the line in as
  well as, or instead of, the instruments. Each source is its own switch (Sound, Line in, and
  Instrument from PR-D). Line in is off at every start and warns about feedback when switched on;
  it stays off the phone page.
- PRISM is a real instrument (it was a placeholder): eight bands from a looped library sound or
  the line in, each with its own level, mute, solo and stereo position, a Band shift that moves
  every band edge an octave either way, Source and Output level, Sound speed, shared reverb and delay.
- Launchpad Pro MK3: rows are bands (top row highest), lit by each band's output; the left pad of a
  row is Solo while held; the row under the grid mutes; Clear (left_3) resets. Launch Control XL 3:
  faders 1-7 band levels (fader 8 stays master volume), strip 8 top knob band 8, bottom knobs
  positions, top knobs 1-4 Source level, Output level, Band shift, Sound speed, upper buttons
  mute, lower 1 Sound, 2 Line in, 3 Clear.
- Picture: eight bars with the source outlined and the output filled, edges in Hz, position dots,
  M and S marks; tap a band to mute it; chips Sound, Line in, Solo, Clear.
- New SynthDef `biome_prism` (Linkwitz-Riley crossovers with all-pass phase alignment; flat sum
  checked in an offline render) and engine hooks (`/biome/prism` meters).
- The placeholder instruments are gone (tests that used PRISM as a placeholder now test PRISM).
- Not built yet: the operations (PR-B to PR-C), the Instrument source (PR-D), scenes and the
  phone page (PR-E).


## 0.8.1 (RESONANCE: Rain and Silence all, 2026-12-12)

- Rain and Rain density for Rhythm mode (knob layer 2, strip 8 top and middle). Off by default.
- Silence all (Launch Control upper 7, screen and phone chip) also silences the background
  instrument, and says so.

## 0.8.0 (RESONANCE finished, 2026-12-12)

- Roy approved 0.8.0rc1 on the mac mini (DSP about 8-10% with two instruments). Same code as rc1.
- Open: the master recorder's node was still on the server after a one-hour master recording in
  the cloud soak (not seen in short runs); front Clear does not stop the background instrument
  (Roy has not decided).
## 0.8.0rc1 (RESONANCE RS-F: presets, soak, guide, 2026-12-12)

- Roy approved RS-E.
- Eight factory presets for RESONANCE (two of them Rhythm kits).
- Launch Control knob LEDs match the voice they control (the selected object's material) and change
  with knob layer 2.
- Soak test mode `--resonance` (RESONANCE with MYCELIUM and ORBITAL behind it).
- Engine: a synth that ended by itself (silence) is no longer sent releases or settings.
- docs/RESONANCE-player-guide.md.
## 0.8.0a10 (RESONANCE RS-E: the loop develops, 2026-12-12)

- Roy approved RS-D (0.8.0a9).
- **Development** knob (strip 8 bottom) and five effects on the loop's playback: Ratchet,
  Dropout, Displacement, Glitch, Crawl. The recorded loop is never changed; Development 0 plays
  it as recorded. Knob layer 2 (Launch Control Shift, held or tapped) holds the five amounts.
  Shift + Quantise on the Launchpad, or the Develop chip, resets Development to 0.
- Knob layer 2 now has 12 knobs (strips 1-4: Ratchet, Dropout, Displacement, Glitch; Crawl, Sample
  slice length and start, Tempo; Stone level, Key, Scale, Loop level). Launch Control upper 7
  Silence all, upper 8 Reset Development. Launchpad row under the grid: Development steps in
  Rhythm mode, else mute materials 1-6.
- The Rhythm loop never records strikes made by the live input (the microphone can hear the other instrument); only pads and the screen are recorded.
- Background level goes up to +6 dB (was 0 dB) so the second instrument can match or beat the
  front one. Default unchanged (-6 dB).
## 0.8.0a9 (RESONANCE RS-D: Rhythm buttons match their labels, 2026-12-12)

- Roy: the labels on the Launchpad Pro left column did not match the jobs. Shift + Record
  turns Rhythm mode on and off; Record records the loop; Clear clears the loop (Shift + Clear
  silences one object); Duplicate turns Coupling off and on (Rhythm mode starts with Coupling
  off and restores it after); Quantise steps Free, 1/16, 1/8, 1/4, 1 bar (replaces Loop timing);
  Fixed Length steps 1, 2, 4 bars. Screen and phone: Quantise, Length and Double loop chips;
  the info text shows the settings.
## 0.8.0a8 (RESONANCE RS-D fix: Record buttons, 2026-12-12)

- Roy: Record made no loop. He pressed the buttons labelled Record on the Launchpad and the
  Launch Control; those start the master recording. In Rhythm mode they now record the loop
  instead (the master recording stays on the screen's REC and the phone's Rec; Rhythm off:
  unchanged; Samples page: still records a sound).

## 0.8.0a7 (RESONANCE RS-D: Rhythm mode loop, 2026-12-11)

- Roy approved RS-C.
- **Rhythm mode:** the sculpture becomes a kit (top row ticks, then snaps, blocks, kicks),
  short, damped and crisp. Pro MK3 left_5, Launch Control lower button 4, screen and phone
  buttons, Controls > Rhythm.
- **Loop recording:** Record, play pads, Record again: the hits loop on the Tempo (1, 2 or 4
  bars). Record again to overdub; Clear loop empties it. Loop timing (strip 7 bottom) keeps
  your timing or snaps it to sixteenths; Loop level (strip 7 middle). Tempo on the Launch
  Control's track left/right. Scenes keep the loop. A progress line shows where the loop is.
- Next, RS-E: the loop develops by itself (ratchets, dropout, drift, glitch, crawling energy).
- Not hearing-tested.

## 0.8.0a6 (RESONANCE: hear the sample, input strike sensitivity, 2026-12-11)

- Roy heard no sample on the mini and found Input strikes pad patterns random. The sample
  only excited the resonators, so it sounded like the material. Now the slice is also heard
  as recorded: Sample heard in the strike (default 0.7), Sample slice length (0.3 s) and
  Sample slice start (0 = the beginning of the clip), on Controls > Sources; strip 5 bottom
  is the level. Pad, neighbour and input strikes all use it.
- Input strike sensitivity (strip 5 middle, default 0.4) replaces the fixed threshold; the
  default needs a clearer sound than before, so room noise strikes less often.

## 0.8.0a5 (RESONANCE: clearer strike sample choice, 2026-12-11)

- Roy: not clear how to select the sample for Strike with Sample. RESONANCE's picture now
  says "Struck with: click" or "sample <name> (change: Samples page)"; the switch is named
  "Strike with (Sample: choose it on the Samples page)"; the message says "Samples page, tap a
  sound, then Use for Strike". No change in behaviour.

## 0.8.0a4 (RESONANCE RS-C follow-up: Input strikes, 2026-12-11)

- Roy: not clear how to make live input a strike. Live input only excites objects that already
  ring; the new **Input strikes the selected object** switch (Launch Control lower button 3,
  Controls, Sources; off at start) makes a clap or any sudden sound strike the object last
  chosen, harder when louder (at most about 6 a second). Tap a pad to choose the object.
- Live input is labelled "Live input: rings objects that sound". Neither is on the phone page.

## 0.8.0a3 (RESONANCE RS-C: more sources, 2026-12-11)

- Roy approved RS-B.
- **Six materials:** Membrane (drum-skin modes), String (near harmonic, long) and Stone
  (dense, dark, short) join Wood, Glass and Metal. Upper buttons 1-6 mute one; faders 1-5
  set the first five levels (Stone's level is on the Controls page).
- **Strike with Sample:** a short slice of a library sound strikes the objects instead of the
  click (Samples page slot "Strike sound"; Launch Control lower button 2 switches Click or
  Sample). Until the sound is loaded the click plays.
- **Live input:** the input excites objects that are ringing, frozen or bowed, so a frozen
  object sings along with what comes in. Off at every start; lower button 1 or the Controls
  page; level on strip 5 top; high-pass filter and limiter in the synth; not switchable from
  the phone page.
- **Phone and iPad page:** draws the sculpture and plays it (tap; hold to bow); Material,
  Silence and Freeze buttons.
- New SynthDef `biome_res_modal_s`; `build_synthdefs.scd` accepts Arrays of SynthDefs.
- Not hearing- or iPad-tested.

## 0.8.0a2 (RESONANCE RS-B: coupling, bowing, Freeze, 2026-12-11)

- Roy approved RS-A and asked what "damp" does. Clearer names: the screen button and Clear
  + pad **silence one object** (stop its ring); the Damping knob is separate (how fast and
  how dark new strikes fade, now named "Damping (shorter, darker ring)").
- **Coupling:** a strike moves its four neighbours a little later, which pass it on,
  weaker, to theirs. Knobs: Coupling (strip 2 middle), Energy transfer (strip 3 middle),
  Energy movement (strip 1 middle, how fast it travels). Bounded: 4 hops, no ping-pong,
  16 sympathetic strikes a second. White pulses travel along the picture's links.
- **Bowing:** hold a pad and press harder (Pro MK3 pressure) and the object keeps singing
  (friction-like noise through its modes); on the screen, holding a pad bows it gently.
- **Freeze:** Pro MK3 left_7, Launch Control Play or the screen button: everything ringing
  (and every new strike) rings on until you freeze again.
- **Knobs:** Modulation depth (strip 4 middle: slow wobble of pitch and level), Global
  energy (strip 8 top), Random variation (strip 8 middle: small pitch, place and
  velocity variations).
- SynthDef `biome_res_modal` gained `bow`, `hold`, `mod`. The Shift knob layer moves to RS-D.
- Not hearing-tested; 828 tests including the real server.

## 0.8.0a1 (RESONANCE RS-A: the sculpture, 2026-12-11)

- Roy approved the RESONANCE proposal (sixteen-object sculpture, Rhythm mode later) and RS-A.
- **RESONANCE is now an instrument** (it was a placeholder): 16 objects as 2 x 2 pad
  blocks. A pad strikes its object: lower pads near the centre (warm), upper pads near the
  edge (bright), velocity is strength. Pitch from Key and Scale, rising to the right and
  upward. Wood, Glass or Metal per object (Shift + pad changes it); Clear then a pad damps.
- New SynthDef `biome_res_modal`: six ringing modes per object (modal synthesis, DynKlank),
  material sets the mode ratios and decay times; Damping, Stiffness, Harmonicity,
  Excitation, Brightness, Ring and Noise shape it. Soft-limited, bounded by `amp`, frees
  itself; at most one voice per object (a new strike fades the last) and 24 strikes a second.
- Launch Control XL 3: strips 1-4 Tension, Damping, Stiffness, Excitation (top) and
  Brightness, Ring, Harmonicity, Noise (bottom); strip 6 Delay time, Feedback, Spatial
  spread; strip 7 Reverb size; faders 1-3 the Wood, Glass and Metal levels, 6 delay,
  7 reverb; upper buttons 1-3 mute a material.
- Screen picture: nodes in material colours that grow and brighten while they ring, links
  between neighbours, Material and Damp buttons. Scenes keep the materials.
- Not hearing-tested. Cloud: 817 tests, plus the real-server check that every material is
  heard, stays under the ceiling and frees itself.

## 0.7.0 (Performance stage finished, 2026-12-11)

- Roy approved every milestone of the gig stage on the Mac mini: GIG-A to GIG-D (0.7.0a1 to 0.7.0a7). Same code as 0.7.0a7; only the version number changed.

## 0.7.0a7 (GIG-D: the iPad as a second player, 2026-12-11)

- Roy approved GIG-C (0.7.0a6, the bleed) and the next step in the plan, GIG-D.
- **ORBITAL on the phone and iPad page.** The page drew only MYCELIUM; it now draws
  ORBITAL's space (sun, objects with trails, attractors and repulsors, locked orbits,
  closest-pass rings, note flashes), like the screen. Tap places or selects an object;
  a drag that starts on an object throws it (dashed line while dragging). Buttons under
  the picture: Attractor, Clear, Freeze/Unfreeze, Lock orbit, Duplicate. A line shows the
  selected object's details.
- **Scenes on the page:** tapping a saved scene recalls it; "Save here" stores what is
  playing in the highlighted slot. A saved slot is replaced only by a second tap within
  4 s (the same rule as the screen and the Launchpad). Rename and Clear stay on the screen.
- Server: new touch commands `throw` (four numbers in 0 to 9) and `force`, `clear`, `lock`,
  `duplicate` (True only); `scene_save` (slot 0 to 7, optional name up to 30 letters).
  Everything stays behind the access code, local network only. Still left out: switching
  instruments, input gain, deleting, files.
- Not hearing- or touch-tested on a real iPad: checked in a desktop browser (offscreen
  Chromium) and 800+ tests.

## 0.7.0a6 (GIG-C: scenes bleed into each other, 2026-12-11)

- Roy tested 0.7.0a5: it still took one scene down and then brought the other up; he
  wants the old and new to overlap and bleed, between two MYCELIUM arrangements and
  between MYCELIUM and ORBITAL either way (he chose "full overlap, both instruments").
- **Bleed:** with "Scenes keep what's alive" on, a recall starts new instances of the
  scene's instruments on free lanes and fades them in over the Swap fade, while the
  instruments playing now keep sounding (frozen at their own settings, still evolving)
  and fade out over the same time. Then they are released. Works for MYCELIUM and ORBITAL
  (`can_blend`), front and background together.
- Costs: the audio engine has a 4th lane, and for one Swap fade up to four instruments run
  at once. It does not bleed (it falls back to the 0.7.0a5 quiet dip, with a message) if
  an instrument cannot run twice (SEDIMENT, test voice), no lane is free (a recall during
  a bleed), or audio load is above 68%.
- Fixed: the after-check message crashed when another recall had changed the rig.
- The soak script switches the new global switch on. 796 tests (real server), 8 min
  scenes soak passed. Not hearing-tested.

## 0.7.0a5 (GIG-C: fade the living things, one global switch, 2026-12-10)

- Roy tested 0.7.0a4: keeping what is alive works ("this is great"), but the swap of
  seeds and objects was nearly a jump, and he asked for one switch on the System page
  instead of one per scene.
- **Fade:** when a recall brings living things back into an instrument that stays in its
  role, that instrument's lane fades down over half the Swap fade, the things are swapped
  while it is quiet (its settings jump then too), and it fades back up over the other half.
  An instrument that has just arrived is already fading in with the Swap fade. A newer
  recall, or a stopped one, lets a silent lane come straight back.
- **One switch:** "Scenes keep what's alive" on the System page, under the Swap fade. It
  applies to every scene, including recalls from the Launchpad (Shift + scene button save,
  scene button recall). It is kept between runs (`scenes.keep_alive` in the user settings,
  off by default). The per-scene switch is gone from the Scenes page.
- Old scenes still load: the per-scene `keep_alive` field is kept in the file but ignored;
  every scene already stores what was alive when it was saved (scenes saved before
  0.7.0a3 say "(alive: save again)" while the switch is on).
- Not hearing-tested: only the lane levels and timings are checked (fake engine).

## 0.7.0a4 (GIG-C fixes: living things not reliably coming back, 2026-12-10)

- Roy tested 0.7.0a3: the living things did not come back consistently, sometimes not at
  all, and once lost after leaving the Scenes screen even with the switch on.
- **Saving a scene again no longer turns its switch off** (it did: a new save started
  with the switch off). Name and switch are kept.
- **Scenes saved before 0.7.0a3 hold nothing alive**, so turning the switch on for them
  did nothing, silently. Their row now says "(alive: save again)", and recalling one
  says so in the message line.
- **Settings first:** when a scene brings living things back, that instrument's
  settings are now set at once and the things return afterwards. Before, the settings
  glided over the Swap fade while the things were already back, so the old settings
  (a short "sun absorbs after", heavy friction, a low population limit) acted on them
  first.
- **It says what happened:** "Scene 2 brought back ORBITAL: 3 objects, MYCELIUM: 4
  organisms." appears when the scene is recalled, and "After the scene: fewer alive
  than saved ..." if the number has dropped two seconds and again near the end of the
  fade. These messages are also in `macmini.sh logs`.
- Not changed: ORBITAL objects that are about to fall into the sun are absorbed after
  the recall, as they would have been anyway.

## 0.7.0a3 (Performance stage GIG-C: what is alive, 2026-12-10)

- Roy approved GIG-B (0.7.0a2) and asked that keeping what is alive be an optional
  scene behaviour, switched on and off in the Scenes screen.
- **Keep what's alive**, per scene, **off by default**: a button on the Scenes page
  (and "(alive)" on the row). Every scene now records what is alive when it is saved;
  the switch decides whether recalling it brings that back. Turning it on or off needs
  no new save.
- MYCELIUM: the organisms (species, place, energy, age, tuning) come back; the old
  ones fade out as the new ones start. ORBITAL: the objects (place, speed, locked
  orbits), the attractors and repulsors, the pause and the muted families come back.
  Not kept: the fading trails and residues, note history, SEDIMENT's sound memory
  (it is audio, not settings), and anything on instruments with no living state.
- Older scene files load as before, with the switch off.
- `scripts/soak_test.py --scenes` plants things first and turns the switch on for three
  of the four scenes.

## 0.7.0a2 (Performance stage GIG-B: scenes, and a tidy, 2026-12-10)

- Roy approved GIG-A (0.7.0a1): "approved", files land in Music. He also reported
  that the System page is very crowded and the status lights overlap.
- **Tidy:** the top bar was wider than the window (the lights were drawn over each
  other). MUTE and REC are narrower, the Launch Control light says "Control", and the
  bar with a background instrument is shorter. The System page has two even columns:
  the sound devices on their own rows, the sliders and the two screen buttons two to
  a row, and it scrolls (with a bar) instead of drawing rows over each other.
  "Screen updates: 30 a second" is now "Screen: 30 a second".
- **Scenes:** eight scenes, each a whole-rig setting: the front instrument, the
  background instrument (or none), every parameter of both, their chosen sounds and the
  background level. Recalling one changes the rig over the Swap fade (System page):
  instruments change places the way the Instruments page does, settings and levels
  glide. Master volume and Mute are never in a scene; what is alive (objects,
  organisms, the sound memory) is not kept yet (GIG-C).
- **Scenes page** on the screen (button "Scenes" under Presets): tap a saved scene to
  recall it, Save what is playing into the selected slot (a saved one asks for a second
  tap), Rename, Clear (second tap).
- **Launchpad Pro:** right-hand buttons 1 to 6 are scenes 1 to 6: tap recalls, Shift +
  tap saves (a second Shift + tap within 4 s replaces a saved one). Dim: empty; blue:
  saved; white: the last one recalled.
- **Phone and iPad page:** a Scenes tab recalls scenes 1 to 8 (saving from the phone
  comes with the iPad as a second player, GIG-D).
- Scenes are kept in `scenes.json` beside the settings, written safely (temporary file,
  then replace); a damaged file is left alone and the slots start empty.
- `scripts/soak_test.py --scenes` saves four scenes and recalls them at random.

## 0.7.0a1 (Performance stage GIG-A: master recording, 2026-12-10)

- Roy approved ORBITAL 0.6.0rc1 on the mini and the four-milestone gig plan (GIG-A
  recording, GIG-B scenes, GIG-C living state, GIG-D iPad second player).
- **REC button** beside MUTE on the main window and on the phone and iPad page: records
  what BIOME sends to the speakers, as a 24-bit stereo WAV, with the running time on the
  button. Press again to stop. Files go to `~/Music/BIOME Recordings` (config
  `recordings.folder`), named `BIOME 2026-12-10 21-04-42.wav`, apart from the sample
  library. Stops by itself after 2 hours, or when the disk is nearly full; it refuses
  to start below 500 MB free.
- The take is made after the safety master, so it holds exactly what is heard,
  including the master volume and Mute.
- The line-in recorder on the Samples page is unchanged.
- `scripts/soak_test.py --record` records the whole soak and checks the file.

## 0.6.0 (ORBITAL final, 2026-12-10)

- Roy approved 0.6.0rc1 on the mini ("yes working well approved"). 0.6.0 is the same code with the final version number. ORBITAL is finished.

## 0.6.0rc1 (ORBITAL release candidate, 2026-12-10)

- Roy approved 0.6.0a10 (picture and touch): "yes all working".
- **Seven factory presets** for ORBITAL: Still orbit, Slow bells, Pluck lattice, Glass
  storm, Deep marimba, Drift fog and Sample walk (every family plays a sample).
- The one-hour ORBITAL soak ran in the cloud and passed (0 late messages, 0 errors, no leaked synths). This is not a hearing test.
- Playing checklist for the Mac mini in TESTING.md "ORBITAL release candidate".

## 0.6.0a10 (ORBITAL OR-E: picture and touch, 2026-12-07)

- Roy approved 0.6.0a9 (a sound for each voice): "Go".
- **Throw by touch:** on the screen, press an object (or empty space to place one), drag
  and let go: it flies off that way, faster the longer the drag. A dashed line shows
  the throw while you drag.
- **Buttons beside the picture:** Attractor (the next tap places an attractor, or turns
  one into a repulsor, as Shift does on the Launchpad), Clear, Freeze, Lock orbit and
  Duplicate.
- **Details beside the picture:** how many objects and forces, Frozen, Quantise and
  tempo, and the selected object's family, speed, distance from the sun and sound.
- A faint ring in the object's colour stays for a few seconds where it last passed
  closest to the sun (where its note played).

## 0.6.0a9 (choosing a sound for each voice, 2026-12-07)

- Roy: switching families to their sample works, but it was not clear how to give each
  voice its own sound.
- **Samples page, new "Sound for:" row:** one button per voice (Bell, Pluck, Glass, Low
  in ORBITAL; the species in MYCELIUM), each showing the sound it plays (♪ when it
  plays it now). The lit one is where "Use for" sends a sound. Tap another to change.
- **Launchpad:** in ORBITAL the row under the grid now chooses the family too, even an
  empty slot and on the Samples page, where only that family's two buttons stay lit.
  Then press a sound's pad and OK (or Use for on the screen) to give it to that family.

## 0.6.0a8 (ORBITAL OR-D: shaping, 2026-12-07)

- Roy approved 0.6.0a7 (forces): "Force works well".
- **Second knob layer** (tap Shift on the Launch Control; tap again to go back),
  strips 1-4 for each family: **Eccentricity** (round or stretched orbits for new
  objects; 0 is a perfect circle), **Drift** (objects wander slowly) and **Envelope**
  (short or long notes).
- Strip 6 bottom: **Spatial movement** (how far objects move across left and right).
  Strip 7 middle: **Diffusion** (each note becomes a soft, slightly detuned cluster);
  bottom: **Pitch range** (how far notes rise near the sun).
- **Upper buttons 1-4** mute a family (it keeps moving, silently); **Shift + upper**
  switches the family between its synth and its **sample**. **Lower buttons 1-4** lock
  all of a family's orbits, or free them. The Launch Control's **Play** freezes.
- **Samples as notes:** the Samples page now has Bell, Pluck, Glass and Low. Choose a
  sound for a family and switch it to Sample: its notes play that sound, pitched to the
  scale. Sounds that start straight away work best (Pulse and Pluck rain to start).

## 0.6.0a7 (ORBITAL OR-C: forces, 2026-12-07)

- Roy approved 0.6.0a6 (the sun absorbs): "Orbit updates working".
- **Attractors and repulsors:** hold Shift (Pro MK3, top left) and press an empty pad
  for an attractor (white) that pulls objects towards it. Shift + it again makes it a
  repulsor (red) that pushes them away, and again back. Clear, then its pad, removes
  it. Up to four. Strip 5's middle knob (Attraction) sets how strong they are.
- **Push:** press an object's pad and press harder: it speeds up along its path.
- **Slot row** (the row under the grid): the eight objects in their family colours.
  Press one to select its object; press an empty one to choose the slot (and so the
  sound family) of the next object you place.
- **Fixed Length = Orbit lock:** the selected object moves round a perfect circle, so it
  repeats like a loop (great with Quantise). Press again to free it.
- **Play = Freeze:** the space stands still and the hums hold. Press again to go on.
- **Duplicate,** then an empty pad: a copy of the selected object there.
- On the screen, attractors and repulsors are white and red rings, and a locked orbit
  shows as a faint dashed circle.

## 0.6.0a6 (ORBITAL: the sun absorbs settled objects, 2026-12-06)

- Roy approved 0.6.0a5 (notes): "ok that is working, collisions are great".
- **Objects no longer get stuck at the sun** (Roy's request). Bouncing off the edges and
  the sun slowly takes their energy, so objects end up circling the sun. Now an object
  that stays at the sun (the four middle pads) for 5 seconds sinks into it: a soft,
  low note, the sun glows white, its hum fades and its slot is free for a new object.
  Objects that only swing past the sun are kept.
- New setting **Sun absorbs after** (Controls, Space tab; 1-30 s, 5 s to start).

## 0.6.0a5 (ORBITAL OR-B: notes, 2026-12-06)

- Roy approved 0.6.0a4 (smoother swaps and safeguards): "test passed".
- **Objects play notes** as well as humming, each family in its own voice: **Bell**
  (objects 1-2), **Pluck** (3-4), **Glass** (5-6) and a low, marimba-like **Low** (7-8).
  - At its **closest pass** to the sun (orbits that swing in and out; a near circle or
    skimming the sun plays no pass note). The closer to the sun, the higher the note.
  - A soft note each time it **completes an orbit**: the orbit's "downbeat".
  - A louder note when **two objects collide**; they now bounce apart. Gentle touches
    bounce without a note. Fader 5 sets the collision level (down = silent).
  - The pad flashes white where a note plays; on the screen a white ripple spreads.
- **Scale and Key** (Controls, new Notes tab), as in MYCELIUM; A minor pentatonic to
  start. The hums follow them too.
- **Keeping it musical:** Global activity (strip 8, middle knob) is the most notes a
  second (8 to start, 1-16). Each object waits at least 120 ms between notes, and at
  most 16 notes ring at once. Mass (top knobs) also sets how long a note rings.
- **Quantise** (Pro MK3 left column, fifth button; lit when on): notes snap to
  sixteenths of the **Tempo** (90 bpm to start). The Launch Control's track ◄ ► step
  the tempo by 1 bpm, or 10 with Shift held. Off at the start (free and ambient).
- **Hum level** (Notes tab) turns the hums down relative to the notes.
- **Choosing MYCELIUM's sounds on the phone and iPad** (Roy's request): on the Controls
  page, the Spore, Wanderer and Resonator tabs (and any species that can play a sound)
  start with a "Sound: <name> · Choose sound ›" button that opens the Sounds page for
  that species. On the Sounds page the species that play a sound now come first, marked
  ♪; the others are dimmed and the page says to switch their Grains on to hear one.
- Fixed: in a long ORBITAL run the notes could push hums out of BIOME's list of playing
  synths, so 26 hums were left sounding. Notes are now never added to that list.

## 0.6.0a4 (smoother swaps and safeguards for living alongside other apps, 2026-12-06)

- Roy approved ORBITAL OR-A (0.6.0a3) and SEDIMENT recording the background (0.6.0a2)
  on 2026-12-06 ("that works and so does ... Sediment").
- **Smoother swaps** (Roy: "a noticeable volume jump / slight glitch" when MYCELIUM and
  SEDIMENT change places). When the front and background instruments change places, or
  one goes to the background, their levels now glide over the **Swap fade** (8 seconds
  to start; System page, 0.5 to 20 s), and so do the delay and reverb as they move to
  the new front instrument's settings. The Background level control and the effect
  knobs still respond quickly.
- **Lights cleared on connect:** when BIOME takes the Launchpad and Launch Control it
  sets every light, turning off any left on by another app.
- **Audio server watchdog:** if BIOME is ever force-quit, its audio server now stops
  within about a second instead of carrying on sounding.
- **BIOME's own log:** everything BIOME prints also goes to `~/BIOME/logs/biome.log`
  (kept to about 1 MB, with the 5 before it), and a hard crash leaves a trace in
  `~/BIOME/logs/crash.log`.
- **Status file:** `~/BIOME/run/biome.status` says whether BIOME is starting, ready,
  has a problem or is stopping, with its version, audio, controllers and phone page
  port. It is removed when BIOME quits; one left behind means BIOME crashed.
- **Gig mode:** `./run_mac.sh --no-update` (this time) or `python -m biome --gig-mode on`
  (remembered) turns off the update check at start and the update buttons.
- On the Mac mini scripts (PR 2 branch): `stop --force` now ends only BIOME's own audio
  server, never another app's.

## 0.6.0a3 (ORBITAL OR-A: the space, the sun and humming objects, 2026-12-06)

- **ORBITAL is playable** (Stage 4, first milestone). Choose it on the Instruments page.
- **The pads are the space**, dark blue, with a glowing **sun** in the four centre pads.
- **Press an empty pad** to add an object. It starts already orbiting the sun
  (anticlockwise); press harder to throw it faster. Up to **eight objects**: objects
  1-2 are Bells, 3-4 Plucks, 5-6 Glass, 7-8 Low, each family in its own colour.
- **Press an object** to select it (it blinks). **Clear** (left column, third button),
  then an object's pad removes it; press Clear again to cancel. The sun pads do nothing.
- Objects leave **fading trails** on the pads and the screen. They bounce softly off
  the edges and off the sun.
- **Each object hums**: a soft tone that moves left and right with it, gets brighter and
  a little louder when it moves fast, and duller when it is far from the sun.
- **Launch Control:** strips 1-4 are the four families (Mass = register, Energy = how
  fast they move, Brightness), faders 1-4 their levels. Strip 5: Gravity and Friction.
  Strip 6: delay time and feedback, fader 6 the delay. Strip 7: reverb size, fader 7
  the reverb. Strip 8: Simulation speed and Release.
- The screen shows the space from above; tapping it works like the pads.
- Not yet (later milestones OR-B to OR-F): notes when objects pass each other or the
  sun, scale and key, presets, CHRONOS. For now each hum uses a fixed pentatonic note.

## 0.6.0a2 (SEDIMENT records the background, BG-B, 2026-12-06)

- Roy tested 0.6.0a1 on the mini: "all working well", audio load 7-12% with both
  instruments.
- SEDIMENT has a new **Memory source** (Controls, Memory tab): **Input** (as before),
  **Other instrument** or **Both**. "Other instrument" is whichever other instrument
  is playing: the background one when SEDIMENT is in front, the front one when SEDIMENT
  is in the background. So with a MYCELIUM seed bed behind it, SEDIMENT's pads fill with
  what MYCELIUM grows, ready to loop and keep as fossils.
- The memory hears the other instrument before the Background level, so turning the
  background down (or off) does not change what SEDIMENT records.
- Presets leave Memory source as it is: it is a setup choice, not part of the sound.
- With no other instrument playing, "Other instrument" records silence (the screen
  says so) and "Both" records the input.

## 0.6.0a1 (two instruments at once: the background bed, BG-A, 2026-12-05)

- Roy: "set up a mycelium seed bed and then move to sediment to add some sampled loops
  over what it develops". One instrument can now **keep playing in the background**
  while you play another.
- **On the Launchpad:** open the Instruments page (Projects), hold **Shift** (top left)
  and press another instrument's pad (or OK). The one you were playing carries on by
  itself, a little quieter; the new one is in front with the pads, knobs and lights.
- **Background level:** -6 dB to start. Hold Shift and move fader 8, or use the System
  page. At the bottom it is off.
- **Back and forth:** on the Instruments page the background instrument's pad is
  brighter. Press it to bring it to the front (the other fades out); with Shift the two
  change places.
- **Stop it:** on the Instruments page press **Clear**, then the background
  instrument's pad. On the screen: "Stop background".
- **On the screen:** the Instruments page has "Keep current playing" (for the next tile
  you tap) and "Stop background"; the top button shows both names, and the background
  tile says "Playing in the background".
- One background instrument at a time. If the computer stays too busy (audio load over
  85% for 5 seconds) the background fades out and a message says why. Mute and All off
  act on both. The delay and reverb follow the instrument in front.
- Under the hood: each instrument plays into its own audio lane, mixed in before the
  effects, the recorder and the master safety stage (AD-49).

## 0.5.0 (SEDIMENT finished, 2026-12-05)

- Roy approved the release candidate on 2026-12-05 ("all approved"). No changes from
  0.5.0rc1.

## 0.5.0rc1 (SEDIMENT release candidate, 2026-12-05)

- **Seven factory presets** for SEDIMENT: Clear water, Slow strata, Crumbling, Reverse
  tide, Dust and echo, Deep layers, Short memory (Sequencer, or page up/down).
- **Fewer voices at once:** at most 8 released layers fade out together. One more cuts the
  oldest fade short (0.1 s), so fast playing with a long Release cannot pile up voices. A
  fade about to end on its own is left alone. After an audio-server restart, fades from the
  old server are forgotten, so a new layer is never cut by mistake.
- **SEDIMENT soak test:** `soak 60 --window --sediment` plays SEDIMENT by itself for an hour
  (pads, loops, fossils, presets, screen touches) with a changing tone on the input.
- **Playing checklist** for the whole instrument: TESTING.md, "SEDIMENT release candidate
  on the Mac mini (0.5.0rc1)".

## 0.5.0b11 (SEDIMENT SD-E: the picture, 2026-12-05)

- The screen's picture is now a **cross-section of earth**: eight bands, newest at the top,
  laid out like the pads. Each band draws the sound's waveform in earth to ochre (brighter
  sound is more ochre). With **Erosion** up, older bands go paler and crumble into specks.
- **Playing layers glow** in their colours over the moment they read, with a line in the
  middle; it settles down the bands as it ages, like the pad lights.
- **Fossils** are gold stones down the left with their length; a playing one is ringed in
  its layer's colour; empty slots are dark.
- **Touch to play:** touch a band to bring that moment back (as the pad under it; hold to
  keep it, let go to release), or a gold stone to play that fossil. Two fingers in the same
  band loop between them if the screen passes both touches.
- The message under the picture says when Hold still has stopped the map.

## 0.5.0b10 (sample grid SP-C: trimming a sound's start and end, 2026-12-05)

- Roy: "a way to slightly edit the samples ... adjustments to start and end points ...
  clicking Fixed length and then that opening the wave as a set of boxes ... play it in
  loop and use the boxes as a timeline".
- On the Samples page, select a sound and press **Fixed Length** (or **Trim** on the
  screen). The 64 pads become the sound from start (top left) to end (bottom right), lit
  by how loud each part is; the kept part is bright. The sound loops between the start
  (green pad) and the end (red pad) while you change them.
- **Press a pad**: the nearer of start or end moves there. **Shift + pad** always moves
  the end. **◄ ►** fine-tune the blinking one (an eighth of a box; with Shift a whole
  box), **▲ ▼** switch between start and end.
- **Session** saves a trimmed copy, "<name> trim.wav", in the sample folder's Trimmed
  folder, and it takes the slot; the original file stays in the sample folder.
  **Note** (or Fixed Length again) cancels and leaves everything as it was.
- On the screen the same sound is drawn as bars with a green start and red end line to
  drag; Save trimmed copy and Cancel underneath.
- Sounds up to 5 minutes can be trimmed (they are loaded whole while trimming).

## 0.5.0b9 (your own access code for the phone and iPad page, 2026-12-05)

- Roy wants one fixed code that is easy to type on his phone. The System page button is now
  **Choose access code**: type 4 to 8 digits and it stays until you change it (it is kept
  in BIOME's settings on the computer, not in the code on GitHub, which anyone can read).
  Leave it empty for a new random code. A changed code asks each phone once more.

## 0.5.0b8 (SEDIMENT: Launch Control layout 2, 2026-12-05)

- Roy: "Group the delay and reverb settings above the relevant sliders ... Tempo can be
  moved ... Think about the best layout for the shaping controls." The strips now read:

  | Strip | Top | Middle | Bottom | Fader |
  |---|---|---|---|---|
  | 1-4 | Speed | Grain size | Scatter | Layer level |
  | 5 | Erosion | Resample | Saturation | Fossil level |
  | 6 | Delay time | Delay feedback | Movement | Delay send |
  | 7 | Reverb size | Diffusion | Pitch drift | Reverb send |
  | 8 | Memory length | Memory in | Release | Master |

  Top and middle of strips 6 and 7 shape the effect on that fader; the bottom row of
  5-7 holds the sound's character (Saturation, Movement, Drift).
- **Tempo** moved to the Launch Control's **track ◄ ►**: 1 bpm a press, 10 with Shift
  held. Page up/down stay as presets, as in every instrument.
- The **Shift layer** now only changes strips 1-4 (Direction, Tone, Width), so strips 5-8
  never change meaning.

## 0.5.0b7 (sample grid: hear what you are about to record, 2026-12-05)

- Roy: the Record flow worked, "but there was not audio preview". While a slot is armed
  or recording, the line input is now heard at -12 dB (or at your Dry monitoring level if
  that is higher). It goes off again when you cancel with Note or stop recording. The Dry
  monitoring setting itself is not changed. Use headphones if a microphone is near the
  speakers.

## 0.5.0b6 (sample grid: Record and Clear without holding, 2026-12-05)

- Roy: recording still did not work with Shift + pad, and he asked for no holding. On the
  Samples page (Custom) it now works with the selected pad and one button at a time:
- **Record** (bottom left): the first press **arms** the selected slot. The whole grid
  becomes an input level meter (green rising from the bottom, amber, red at the top) and
  the slot blinks. Press a different pad to move the target. **Record** again starts
  recording (the slot blinks fast red); a third press stops it and the take stays in that
  slot. **Note** cancels while armed. Recording over a slot that has a sound keeps the old
  file in the sample folder.
- **Clear**: asks "Delete ...?" for the selected sound (the pad blinks orange). **Clear**
  again (or Session) deletes it; **Note** cancels.
- Shift + pad and Clear + pad no longer do anything on the grid. Shift + ◄ ► still choose
  the voice.
- The log now records each button that reaches the grid page (up to 30 a session), so a
  press that does nothing can be traced.

## 0.5.0b5 (sample grid SP-B: record, import and delete in slots, 2026-12-05)

- Roy found Clear + pad and Shift + pad did nothing on the grid: they had not been built
  yet. Now, on the Samples page (Custom):
- **Shift + an empty pad** records line in into that slot at once; the pad blinks red.
  **Press it again to stop**: the take is saved in the Recorded folder and stays in the slot.
  Shift + a pad that holds a sound asks first (**Session** records, **Note** cancels); the
  old sound stays in the sample folder.
- **Clear + a pad** asks "Delete ...?": **Session** deletes it, **Note** cancels. The slot
  blinks while it asks. Your own sounds go to the Trash as before; a demo sound only leaves
  its slot (demo sounds stay in BIOME).
- On the grid, Shift and Clear are the grid's own: they no longer reach the instrument.
- **Import** (the button, or files dropped on the window) puts the first file into the
  selected slot if it is empty, and the rest into the next empty slots. A full slot is
  never overwritten. The screen's Record button puts the take into the next empty slot.
- **iPad and phone:** the Sounds panel shows the same 64 tiles in their colours with names.
  Tap a tile to hear it (again to stop), then "Use for ..." to give it to the chosen voice.
  The full list stays underneath, for sounds not on the grid.

## 0.5.0b4 (SEDIMENT SD-D: shaping, 2026-12-05)

- **Strip 5:** top **Erosion** (older moments wear: grains drop out, the sound darkens and
  crumbles, and the older pad rows dim; fossils never wear), middle **Resample** (what you
  play is written back into the memory, so it builds up layers; it is capped well below
  feedback and limited), bottom **Pitch drift** (a slow wander, up to a semitone).
- **Strip 6:** **Movement** (layers drift slowly around the stereo field), **Tempo** (for
  Loop length), **Delay time**. **Strip 7:** **Reverb size**, **Delay feedback**.
  **Faders 6 and 7:** delay and reverb sends (at zero to start). Strip 8 as you set it.
- **Shift layer** on the Launch Control (hold Shift, or tap it to latch, as in MYCELIUM):
  strips 1-4 become each layer's **Direction** (forwards through slow to backwards),
  **Tone** (dark to thin) and **Width**; strip 5 becomes **Saturation** and **Diffusion**.
  The knob lights go paler on the second layer.
- **Launch Control buttons 1-4:** upper mutes that layer, lower latches the one playing
  (it keeps going when you let go of its pad; press again to let it go).
- Controls page: new **Shaping** and **Space** tabs; each Layer tab has Direction, Tone and
  Width. The phone and iPad page show the same.
- While SEDIMENT's layers are loud, the input is recorded a little quieter, so speakers
  playing into a microphone cannot build up.

## 0.5.0b3 (sample grid SP-A: the grid and choosing, 2026-12-05)

- Roy: the Samples page was "a mess to look at and not helpful for navigation"; he asked
  for grid-based slots instead. **The Samples page is now a grid of 64 slots**, the same
  on the Launchpad's pads and on the screen. Each sound has its own colour and its name
  on its tile.
- The first time, the grid fills itself from the sample library: demo sounds first, then
  your recordings and imports (up to 64). Your files stay where they are; the grid is a
  small list kept beside BIOME's settings (`sample-grid.json`).
- **Custom** (Samples) opens it on the Launchpad: the pads show the slots in their colours
  and the selected one pulses. Press a pad to select it and hear it, again to stop.
  The arrows move around the grid; **Session** plays the selected slot, and pressed while
  it plays gives it to the voice the screen names ("Use for"). **Shift + ◄ ►** choose that
  voice. Note or Custom returns to playing; the instrument keeps sounding meanwhile.
- On the screen: tap a tile to select and hear it, hold it to rename or delete the sound.
  Renaming keeps its slot; deleting empties it.
- Next (SP-B): record into a slot (Shift + pad), import into a slot, Clear + pad to delete
  with Session/Note to confirm, and the grid on the iPad page.

## 0.5.0b2 (keep what you're hearing as a fossil, 2026-12-05)

- Roy: "much better if heard something cool while playing and then save it as a
  fossil". **While a pad is playing, press Shift**: what it plays is kept as a fossil (the
  whole loop if you are looping between two pads, up to 30 s). It keeps playing. With
  several pads playing, the one pressed last is kept. Shift + pad still works too.
- Roy found some fossils gave no sound. A silent moment (a dark pad) is no longer kept:
  the message line says "Nothing kept: ... is silent there". It also says so when the
  moment is not recorded yet.
- A new fossil's button flashes white, and the message says where it came from and to
  press its gold button to play it.

## 0.5.0b1 (SEDIMENT SD-C: fossils and loops, 2026-12-05)

- **Fossils.** Hold Shift (Launchpad Pro, top-left) and press a pad: that moment is kept
  as a fossil and is never recorded over. The row under the grid holds eight, lit gold.
  Press one to play it like a pad (it takes a layer and its strip); Shift or Clear +
  a fossil button clears it. Fader 5 is the fossil level. On the Launchpad X the side
  buttons 1-6 play fossils.
- Each fossil is also saved as a stereo WAV in the sample library's **Fossils** folder,
  so any instrument can use it. Presets remember the fossils: loading a preset with
  fossils brings its set back; a preset without any leaves the current ones alone.
- **Loops between two pads.** Hold a pad and press another in the same row: that layer
  loops the stretch between them. Its other end glows in the layer's colour.
- **The left column** (printed labels): **Clear** (hold + pad stops that layer),
  **Duplicate = Latch** (pads keep playing after you let go; press again to stop),
  **Quantise = Reverse** (the next presses play backwards), **Fixed Length = Loop length**
  (free, 1, 2 or 4 beats at the Tempo, brighter for longer), **Play = Hold still** (the
  map stops moving so you can find a sound; recording carries on underneath). The
  Launch Control's Play button is Hold still too.
- Two new settings on the Controls page's Memory tab: **Fossil level** and **Tempo**
  (for Loop length; 90 bpm to start, a knob comes in SD-D).

## 0.5.0a5 (SEDIMENT's memory knobs together on strip 8, 2026-12-05)

- Roy asked whether Memory in, Release and Memory length would be better together on
  strip 8. They now are: top **Memory length**, middle **Memory in**, bottom **Release**,
  with master volume on fader 8 as before. This matches MYCELIUM, where strips 6-8 hold
  the settings for the whole instrument. Strips 5-7 stay free for SD-C and SD-D.

## 0.5.0a4 (audio start in the log, 2026-12-05)

- Roy heard the input fuzzy on SD-B until he restarted BIOME; after the restart it was
  clean. The cause is not known yet (the input path did not change). Every audio start
  now logs the devices and the rate it really runs at, and warns when that is not
  48 kHz, so if it happens again the log shows what the audio was running on.

## 0.5.0a3 (SEDIMENT SD-B: playing the memory, 2026-12-05)

- **The pads play.** Press a lit pad and that moment of the memory comes back as a
  cloud of small grains, looping a short stretch around it. Hold to keep it going;
  let go and it fades out (Release, strip 5 bottom). Press harder for a denser,
  slightly louder cloud. A gentle press is quieter than a firm one.
- Up to four layers at once, each with its own colour (teal, rose, violet, green). The
  held pad pulses in its layer's colour and the light follows that moment down the grid
  as it gets older. A fifth press takes over the quietest layer.
- Launch Control: strips 1-4 are layers 1-4 (top: speed, middle: grain size, bottom:
  scatter), faders 1-4 are their levels. Strip 5 bottom is Release.
- The screen outlines each playing layer on the bands.
- The memory is now two mono buffers (left and right), so playback can read it in grains.
  Nothing changes in what it records.

## 0.5.0a2 (changing Sound in/out can no longer leave BIOME silent, 2026-12-05)

- Roy: BIOME "crashed when I changed the audio input/output settings and audio went off".
  If the chosen input and output cannot run together (for example at different sample
  rates, or the UMC22's input with the Mac mini's built-in output, as in Roy's log),
  BIOME goes back to the last pair that worked (or the Mac's own setting) and says so.
- If the sound is off, choosing a device on the System page now always tries again.
  Before, it was ignored once the audio server had failed, so the only way back was to
  quit.
- Any fault while starting the audio server leaves BIOME running with the sound off,
  instead of stopping its control thread.

## 0.5.0a1 (SEDIMENT SD-A: the memory, 2026-12-04)

- **SEDIMENT is no longer a placeholder.** It listens to the input and keeps the last
  two minutes. The Launchpad shows them: the top row is the newest 15 seconds, each
  row below is 15 seconds older, and sound enters at the top right and settles down
  the grid. A pad lights by how loud that moment was, from dark earth for low sound to
  ochre for bright sound. Silence is dark. Nothing plays yet (SD-B).
- The screen shows the same map as eight bands, each labelled with the time it covers.
- Two knobs: **Memory in** (Launch Control strip 5, middle) and **Memory length**
  (strip 7, top: 30-120 s, the grid rescales).
- **Sound in** on the System page: the Mac's setting, or a chosen input such as the
  UMC22 ("USB Audio CODEC") or the Mac mini's own line in. Tap to step, as with Sound out.

## 0.4.4rc1 (updates from GitHub, 2026-12-04)

- On the Mac mini, the System page can update BIOME from GitHub:
  - **Check for update**, then **Download** (copies and prepares the new version
    beside the current one; playing is not touched).
  - **Restart into** the new version (tap twice; it fades out first).
  - If the new version does not start properly within about 90 seconds, the mini goes
    back to the one that was playing by itself. **Go back** returns to the previous
    version at any time.
- A little after BIOME starts it checks by itself. When a newer build is waiting, the
  System button reads **Update**.
- Needs a read-only GitHub key once: `python -m biome --github-key` on the mini (steps
  in TESTING.md). The MacBook deploy works as before.

## 0.4.3rc1 (calmer growth and Launchpad page buttons, 2026-12-04)

- Roy: "even at the slowest growth speed, the sound comes in a bit too quick". Growth now
  goes down to 0.05 (was 0.25). At slow growth new organisms fade in more slowly (up
  to 30 seconds), and energy and spreading slow down with it. The usual speed is unchanged.
- **Build-up** (Field tab, 0 to 10 minutes, off by default): after a preset, the
  defaults or an empty field, MYCELIUM starts calm. It spreads to a quarter of the
  population at first, moves and fights less, and plays more gently. It reaches full
  activity over the time you set. Organisms you plant yourself are never removed by it.
- Launchpad Pro page buttons (Roy's layout):
  - Session = OK.
  - Note = Back.
  - Chord = picture or controls on the main screen.
  - Custom = Samples.
  - Sequencer = Presets.
  - Projects = Instruments.
  - Each page button pressed again goes back to the instrument.
- The arrows move whatever the screen shows:
  - **Picture:** a white square on the field. OK taps that square (plants, or selects an
    organism). Back clears it. It hides after 10 seconds.
  - **Controls:** a highlighted bar. ▲ ▼ move between bars and ◄ ► change tab. OK grabs
    the bar, then ◄ ► change its value. Back lets go.
  - **Samples page:** ▲ ▼ move through the sounds and ◄ ► choose the voice for "Use
    for". OK plays the sound, and OK again while it plays uses it.
- The phone and iPad page shows the field square too.

## 0.4.2rc1 (each voice its own knobs, 2026-12-04)

- Roy found the strip knobs the same for every voice and "not the most inspiring". Each
  synth voice now has six knobs of its own (tap Shift for the second three):
  - **Drone**: Motion, Shimmer (a glow of a fifth and two octaves up), Sub (an octave
    below) / Drift (the note wanders slowly), Width, Fade.
  - **Mist**: Breath, Air (airy hiss above), Focus (wide wash to almost a whistle) /
    Width, Swell, Detune.
  - **Pluck**: Activity, Ring (how long it rings), Body (dark to bright string) / Echo
    (a soft repeat), Width, Detune.
  - **Pulse**: Chaos, Gate (ticks to long notes), Swing / Accent (some pulses louder and
    brighter), Width, Tone.
  - **Bloom**: Motion, Chord (open fifths, the glassy chord, a beating cluster), Unfold
    (how slowly it opens) / Width, Fade, Detune.
  - **Wanderer**: Drift, Smear (short grains to long washes), Reach (how far around its
    point it reads) / Pitch scatter, Reverse (some grains backwards), Width.
  - **Resonator**: Strikes, Ring, Metal (in tune, the small bar, a clanging bell) /
    Damping (upper partials die sooner, darker), Width, Detune.
- Tone and Octave are on each voice's Controls tab (screen and phone). Grain mode keeps
  its knobs (Density, Size, Octave / Spray, Position, Pitch scatter).
- At their middle or zero settings the new knobs leave each voice as it was, so presets
  sound the same. Width, Fade or Detune a voice no longer has were at their defaults in
  every factory preset; in your own presets they are ignored.

## 0.4.1rc2 (phone and iPad page fits the screen, sounds, 2026-12-04)

- Roy's test: "layout should fit to screen size" and "no sample choice options". The
  page now fits the screen without scrolling: field on top (phone upright) or on the
  left (iPad, phone on its side), and below or beside it three panels: **Controls**
  (a tab's bars share the height, two columns when needed), **Presets** and **Sounds**.
- **Sounds**: pick a species, then tap a sound from the library to use it (as "Use
  for" on the Samples page); ▶ plays it to listen first, ■ stops.
- Meters are now four small bars in the top line.

## 0.4.1rc1 (phone and iPad page, 2026-12-04)

- **Phone and iPad page.** Switch it on on the System page; it shows an address (for
  example http://mini.local:8765) and a six-digit access code. Open the address in
  Safari on an iPhone or iPad on the same Wi-Fi and type the code once. The page shows
  the field (tap a square to plant, as on the screen), the species to plant, Freeze,
  the meters, the presets (recall, defaults, save, save as new), Mute and the same
  settings tabs as the Controls page, plus a Main tab for the volume.
- It only answers devices on your home network, and only after the code. "New access
  code" signs every phone out. Off until you switch it on; BIOME remembers the choice.
- Input gain and dry monitoring stay on the screen only (feedback risk).

## 0.4.0rc1 (MYCELIUM second growth release candidate, 2026-12-04)

- Two more species that play your sound files. **Wanderer** (pale stone) walks slowly
  through a recording, up to 5 minutes long; its top knob sets how fast. **Resonator**
  (gold) strikes tuned resonators with short slices of a sound; its top knob sets how
  often. Choose their sounds on the Samples page.
- Two new factory presets: Field walk and Grain garden.
- The Controls page puts the species tabs on a second row.
- Everything from 0.3.6 to 0.3.16: Movement, Contest, the output chooser, navigation,
  the new Launchpad layout, strip slots, Spore cloud, grain mode, Controls tabs and the
  second knob layer.

## 0.3.16 (second knob layer for every strip, 2026-12-04)

- Roy found Shift + knob did nothing: the Launch Control keeps Shift + turn for its own
  screen, so it sends BIOME nothing. Now a quick **tap** of Shift switches the knobs to
  their second layer (lights paler) and taps back. On the second layer the upper buttons
  switch Synth/Grains. Holding Shift + page still steps a strip's species.
- Six controls per strip for every voice. Synth voices' second layer: **Width** (how far
  across the stereo field), **Fade** (fade-in, and the fade-out when it dies), **Detune**
  (each organism slightly off its note, up to a semitone, for a chorus). Grains: Spray,
  Position, Pitch scatter as before. They are also on each species' Controls tab.
- The log now notes what the Launch Control sends while Shift is held, and any message
  BIOME does not recognise, once each.

## 0.3.15 (grain mode on any strip, Controls page tabs, 2026-12-04)

- Any MYCELIUM species can play grains: each has a Sound switch (Synth or Grains) and
  its own sample. Hold Shift on the Launch Control and press a strip's upper button to
  switch it, or use the species' tab on the Controls page.
- In Grains, a strip's knobs are Density, Grain size and Octave. Hold Shift for Spray,
  Position and Pitch scatter (the knob lights turn paler). Tone stays on the Controls
  page. Spore cloud's "Spore spread" became its Spray.
- Neighbours in grain mode nudge each other's grain position at random, so clouds of
  the same sound read different parts of it.
- The Samples page's button chooses for the strip you touched last ("Use for Mist").
  Presets remember a sound for every species.
- The Controls page is in tabs: Field, Moves, Sound, Strips, and one per species.

## 0.3.14 (milestone SG-D, Spore cloud, 2026-12-04)

- MYCELIUM has a sixth species, Spore cloud (violet). It plays tiny grains of a sound
  from your sample library, pitched by where it grows. More energy, more grains; older
  spores make longer grains; its knob "Spore spread" scatters them through the sound and
  across the stereo field.
- Choose its sound on the Samples page: tap a sound, then "Use for Spore". Presets
  remember the choice; factory presets use the demo sound Bloom chord.wav.
- Spore isn't on a strip by default. Put it on one with Shift + page on the Launch
  Control, or with the "Strip N species" bars on the Controls page. The screen's Spore
  button plants it either way.

## 0.3.13 (milestone SG-C, strip slots, 2026-12-04)

- Each of MYCELIUM's five strips now plays a species you choose, saved in presets. The
  factory presets keep Drone, Mist, Pluck, Pulse, Bloom. The knobs, fader, buttons and
  lights of a strip follow its species and take its colour.
- To change a strip: hold a species button (row under the Launchpad grid) and press
  another strip's seed button: the two strips swap species. Or on the Launch Control,
  hold Shift and press page up/down to step the species on the strip you touched last.
  Or use the "Strip 1-5 species" bars on the Controls page.
- A species is never on two strips: choosing one that another strip has swaps them.

## 0.3.12 (layout v2 follow-up, 2026-12-04)

- The seed buttons on the Launchpad's bottom row are lit brighter when idle. The Bloom
  seed button (under the fifth species button) looked empty on Roy's Launchpad; it was
  there, but too dim. They still flash bright when they seed.

## 0.3.11 (Launchpad layout v2 for MYCELIUM, 2026-12-04)

Roy's layout: the species move to the row under the grid, so the left column keeps its
printed meanings.
- Row under the grid: buttons 1-5 choose the species to plant, button 6 fades the whole
  field out and in. Fading single species stays on the Launch Control.
- Left column: Clear (hold + press an organism: remove it at once), Duplicate (hold +
  press an organism: a copy appears beside it), Quantise (step the scale; with Shift,
  the key), Fixed Length (thin out the weakest), Play (pause or resume the field),
  Record (record line in). ▲ ▼ stay navigation, Shift stays freeze.

## 0.3.10 (SG-B follow-up, group fights and contest readout, 2026-12-04)

- Contests are now group fights (Roy: "if multiple seeds are next to each other this
  should contribute to the fight"). A fight breaks out around an organism and takes in
  all its neighbours; each species there is one side and rolls a d20, plus a little for
  energy, plus 3 for every extra member. Two Plucks against one Drone win more often,
  but not always. With three species touching, all three roll: the highest wins, the
  lowest loses and its organisms next to a winner turn, the middle one is left alone.

- MYCELIUM shows its contests (Roy: "adding detail to the text readout would make it
  clearer when a fight is happening"). Each roll is reported in the status line ("Contest:
  Pulse 19 vs Pluck 9. 1 Pluck becomes Pulse.", or a tie). Beside the field: every
  conversion under way with its rolls and how far it has turned, a tie for five seconds,
  and how many contests so far and how many were won.

## 0.3.9 (milestone NAV-A, controller navigation, 2026-12-04)

- The Launchpad Pro's top row is now navigation in every instrument: ◄ ► move, Session
  is OK, Note is Back, Chord opens the Instruments page, Custom the Samples page and
  Projects the Presets page (press again to close). ▲ ▼ are the two top left-column
  buttons. Buttons are bright when they do something.
- Instruments page on the pads: the instruments on the top row, a pulsing cursor; move
  with ◄ ► and press OK to switch, or press a pad. OK while playing reopens the page used
  last. The screen follows, with a white frame on the instrument under the cursor.
- MYCELIUM: freeze is now Shift + pad; the species buttons moved down two (Clear to
  Play); the Record button records line in, as on the Launch Control.
- Launchpad X: the arrows, Session = OK, Note = Back, Custom = Samples, Capture MIDI =
  Presets.

## 0.3.8 (milestone AO-A, audio output chooser, 2026-12-04)

- BIOME now follows the Mac's sound output: plug in headphones or change the output in
  the Mac's Sound settings and BIOME moves its sound there within a few seconds (a
  short gap while the audio server restarts; the music carries on).
- New "Sound out" button at the top of the System page: tap to step through the Mac's
  outputs, or back to "the Mac's setting". BIOME remembers the choice. If that output
  is unplugged, BIOME uses the Mac's setting and says so.

## 0.3.7 (milestone SG-B, Contest, 2026-12-04)

- MYCELIUM organisms of different species that sit next to each other now and then
  roll dice. The loser slowly turns into the winner's species: its colour blends over
  15 seconds and its sound crossfades into the new voice. One species may come to rule
  the field for a while, but never predictably.
- New Contest setting on the Controls page (how often they roll), and Off/On switches
  for Movement and Contest. All are saved in presets.

## 0.3.6 (milestone SG-A, Movement, 2026-12-03)

- MYCELIUM organisms now move now and then: one glides to a free square next to it over
  three seconds, and its sound moves across the stereo field with it. Its note changes
  when it arrives.
- New Movement knob on the Launch Control (strip 8, bottom), where Key was: turn it
  down to 0 to keep everything still, up for more wandering.
- Key is on the Controls page, and Shift + track left/right steps it.
- Each factory preset has its own amount of movement.
- Fix: a very short recording could occasionally come out empty.

## 0.3.5 (SL-D follow-up, rename and delete sounds, 2026-12-03)

- Hold a sound on the Samples page to rename it or delete it. Delete asks you to tap
  again and moves the file to the Trash, so you can put it back. Demo sounds stay as
  they are.
- Starting a recording with dry monitoring off reminds you that you will not hear
  line in.

## 0.3.4 (milestone SL-D, record and import, 2026-12-03)

- Record: the Record button on the Samples page, or Record on the Launch Control,
  records what comes in on line in to a new file in `BIOME Samples/Recorded`. The
  button shows how long; press again to stop. The recording appears in the list.
- Import: press Import to choose WAV or AIFF files on the computer, or drag files or
  folders onto the BIOME window. They are copied (your originals stay where they are)
  into `BIOME Samples/Imported`.
- Demo sounds: five short sounds made by BIOME itself, under "Demo".

## 0.3.3 (milestone SL-C, Samples page, 2026-12-03)

- New Samples page (button at the bottom of the screen): your sounds by category, each
  with its length, and "mono" or "streamed" where that applies. Tap a sound to hear
  it; tap it again or Stop to fade it out.
- Audition level on the Samples page, from 18 dB quieter to 6 dB louder than before;
  a playing sound follows it, and BIOME remembers it.
- "Play next sound" has moved from the System page to the Samples page.

## 0.3.2 (milestone SL-B, load, stream and audition sounds, 2026-12-03)

- The System page has "Play next sound" and "Stop": BIOME plays the sounds in your
  sample library in turn, quietly, through the master volume and safety stage. Short
  sounds are loaded whole; long ones (over 20 seconds) stream from disk. Each sound is
  freed from memory when it stops.
- Sounds at any sample rate play at their right pitch; files with more than two
  channels play their first two.
- Fix: a controller reconnecting while BIOME listed the MIDI ports showed "Could not
  list MIDI ports" and briefly dropped the controllers. BIOME now tries again and keeps
  them connected.
- The System page's diagnostics are more compact, to make room.

## 0.3.1 (milestone SL-A, sample library index, 2026-12-03)

- BIOME looks through your sample folder (`~/Music/BIOME Samples`, created by
  `./setup_mac.sh`) and its own demo folder for WAV and AIFF files, in the background.
  Subfolders become categories.
- The System page shows how many sounds were found, their categories and total length,
  which files cannot be used and why, and the sample memory limit (256 MB on the Mac).
  Opening the System page looks again, so new sounds appear without restarting.
- Nothing is loaded or played yet: that is SL-B.

## 0.3.0 (Stage 2 MYCELIUM approved by Roy, 2026-12-03)

- Release candidate 0.3.0rc1 approved unchanged: Roy's hour-long run on the Mac passed
  and he reported the Stage 2 release candidate checklist "all checked and working
  well".

## 0.3.0rc1 (milestone 2F, Stage 2 release candidate, 2026-12-02)

- MYCELIUM release candidate: five species, spreading and spores, neighbour reactions,
  shared reverb and delay, the performance layout, factory presets.
- Select an organism to see what its neighbours do to it ("Neighbours: brighter,
  fed").
- Stage 2 release candidate checklist in TESTING.md.

## 0.2.9 (milestone 2G follow-up, Motion and neighbour reactions, 2026-12-02)

- The top knob on the Drone, Mist and Bloom strips is now Motion: how much the sound
  moves (Drone wobbles and swells, Mist breathes and sweeps, Bloom opens, closes and
  shimmers). Pluck keeps activity, Pulse keeps chaos.
- Neighbours of different species react subtly: Drones feed, Mists darken, Blooms
  brighten, Plucks and Pulses excite. Faint lines on the screen show who reacts.

## 0.2.8 (milestone 2G, MYCELIUM performance layout, 2026-12-02)

- The Launch Control now has one strip per MYCELIUM species, lit in its colour: top
  knob activity, middle tone, bottom octave, fader level. Under each fader, the upper
  button fades that species out (and back in) over 4 seconds; the lower one prompts a
  seed of it. Strips 6-8 control the ecosystem; faders 6 and 7 are delay and reverb.
- Spare buttons: Play pauses the ecosystem; the track arrows change the scale; the
  page arrows step through presets; under strip 6, fade the whole field or thin it
  out. On the Launchpad Pro the row under the grid fades each species and the bottom
  row seeds it.
- A field left alone no longer dies out: natural deaths leave spores that regrow
  while few organisms live (more with more resources).
- While you move a knob or fader, the picture shows its name and value in its colour
  and rings the organisms it affects.
- The Controls page scrolls; MYCELIUM's controls are grouped by species.
- New endurance test that leaves MYCELIUM growing on its own (`--autonomous`), for the
  release candidate.
- Fixed: the Controls page text said three species buttons; there are five.

## 0.2.7 (milestone 2E, shared effects, finished picture, presets, 2026-12-02)

- Shared reverb and delay with sends for each instrument, kept in presets. MYCELIUM:
  Launch Control middle row 6-8 (reverb size, delay time, delay feedback) and bottom
  row 7-8 (delay and reverb sends). The test voice and the input monitor stay dry.
- The MYCELIUM field's ground follows the resources setting; a soft halo shows the
  reverb.
- Five MYCELIUM factory presets: Sparse dew, Dense mat, Pulse colony, Glass garden,
  Still pond.

## 0.2.6 (milestone 2D follow-up, bouncing Pulses, 2026-12-02)

- Pulse chaos (Launch Control middle row, knob 4): at zero the Pulses stay in time
  with each other; turned up they bounce like dropped balls, with shrinking gaps,
  pauses and looser timing, so colonies make shifting patterns.

## 0.2.5 (milestone 2D, two more MYCELIUM species, 2026-12-02)

- New species Pulse (rose): soft rhythmic pulses of the organism's note, all in time
  with each other; Pulse tempo on the Launch Control middle row, knob 3.
- New species Bloom (pale teal): slowly evolving glassy harmonics.
- The left column of the Launchpad Pro now chooses five species; faders 1-5 set their
  levels.

## 0.2.4 (milestone 2C fix, 2026-12-02)

- Fixed: knobs for whole-number settings (population limit, key, scale, and the test
  voice's transpose) did nothing when turned slowly. Since 2C each small turn was
  rounded back to the same value; small turns now add up, one step per six clicks.

## 0.2.3 (milestone 2C, MYCELIUM spreads and interacts, 2026-12-02)

- Fungal spreading: grown organisms sometimes infect neighbouring squares with weaker,
  mutated copies; some take hold, others wither. The field slowly plays and changes
  itself; prune it by removing organisms.
- Neighbours pull each other into tune; crowded organisms weaken.
- New controls on the Launch Control top row: spread, mutation, resources, harmonic
  attraction and Pluck density (Plucks are sparser by default). Key and scale on the
  middle row.
- All encoders are smoother: finer steps, and values glide instead of jumping.

## 0.2.2 (milestone 2B, MYCELIUM's species make sound, 2026-12-02)

- MYCELIUM sounds: Drone (soft growing tones), Mist (breathing filtered noise) and Pluck
  (resonant plucks now and then). Each organism plays the note of its pad (column =
  scale note, rows go up in register) and sits left to right in the stereo field.
- Organisms fade in as they grow and fade out as they weaken; a dying one leaves a
  four-second fading tail.
- Launch Control faders 1-3 set the Drone, Mist and Pluck levels. Key and scale (minor
  pentatonic, major pentatonic, Dorian, harmonic series) are on the screen.

## 0.2.1 (milestone 2A, MYCELIUM's ecosystem without sound, 2026-12-02)

- MYCELIUM is no longer a placeholder: plant organisms on the Launchpad or the screen
  and watch them grow, age and die. No sound yet.
- Press an empty pad to plant, press an organism to select it, hold it to remove it,
  press harder on it to feed it. Hold the top-left side button and press an organism to
  freeze it; the next three side buttons choose Drone, Mist or Pluck.
- The screen shows the living field, with species and Freeze buttons.
- Encoders: growth rate, population limit and lifespan.

## 0.2.0 (Stage 1 approved by Roy, 2026-12-02)

- Release candidate 0.2.0rc1 approved unchanged after Roy reported the Stage 1 release
  candidate checklist passed on his Mac.

## 0.2.0rc1 (milestone 1E, Stage 1 release candidate, 2026-12-02)

- The System page explains Picture and Screen updates, and BIOME remembers both.
- The endurance test now also switches instruments, recalls presets and uses the
  screen controls.
- Stage 1 release candidate checklist in TESTING.md.

## 0.1.4 (milestone 1D, performance screen, System page and audio input, 2026-12-02)

- The play screen now shows the instrument's picture (the test voice shows the pads you
  hold); Controls shows the bars.
- New System page: input gain, dry monitoring (off at first), picture on/off, screen
  update rate and diagnostics.
- The input meter now shows the level after the input gain.

## 0.1.3 (milestone 1C, presets, 2026-12-02)

- Presets: tap Presets to recall, save, save as new, rename, duplicate or delete an
  instrument's settings, or go back to the default settings. Three factory examples for
  the test voice. Your presets are kept outside the repository.
- Recalling a preset glides the sound to its new settings instead of jumping. Master
  volume is never part of a preset.
- Fixed: the home screen could occasionally open without its tiles.

## 0.1.2 (milestone 1B, home screen and instrument switching, 2026-12-02)

- Home screen with six instruments: the test voice and placeholders for MYCELIUM,
  SEDIMENT, ORBITAL, PRISM and RESONANCE (not built yet, no sound). Tap the instrument
  name at the top of the window to open it.
- Instrument selector on the Launchpad: the leftmost button above the Pro's grid shows
  the instruments on the top pad row; press one to switch.
- Switching fades the current instrument out within about a second, then starts the
  next; each instrument keeps its own settings.

## 0.1.1 (milestone 1A, instrument contract, 2026-12-02)

- The Stage 0 test voice is now BIOME's first instrument module
  (`biome/instruments/test_voice.py`). Sound and controls are unchanged.
- New instrument contract (`biome/instruments/base.py`) that all five instruments will
  use, and a registry of instruments.
- Controller mappings are split: `global.json` for mute, all off and master volume, and
  one file per instrument (`test_voice.json`, formerly `stage0.json`).
- `./run_mac.sh play` names the active instrument.

## 0.1.0 (Stage 0 approved by Roy, 2026-12-02)

- Release candidate 0.1.0rc1 approved unchanged after Roy reported every line of the
  release candidate checklist passed on his Mac.

## 0.1.0rc1 (milestone 0F, Stage 0 release candidate, 2026-12-01)

- Only one BIOME runs at a time; a second copy explains and stops.
- If the audio server stops, BIOME restarts it within about 2 seconds with master volume
  and mute kept, and offers "Retry audio" after repeated failures.
- Faults inside the control loop are reported and no longer stop BIOME.
- Notes fading out are limited (24 sounding in all), so fast playing cannot pile up
  synths; found with the new soak test.
- Fixed a stuck note after an extremely fast tap (found by the soak test).
- The window shows the audio server's load ("DSP 3%") and late messages.
- `./run_mac.sh play` uses the same control thread as the window.
- Setup installs the window library separately and checks the macOS version, so older
  Macs still get sound, MIDI and `play`; download failures give clear messages.
- `scripts/soak_test.py` endurance test; Stage 0 release candidate checklist in TESTING.md.

## 0.0.12 (milestone 0E, 2026-12-01)

- BIOME's first window (`./run_mac.sh`, or `./run_mac.sh gui`; `--fullscreen`): a dark,
  restrained layout with one drag bar per sound parameter, live values that follow the
  controllers, input and output level meters, audio and controller status lights, a
  large mute button, a hold-to-play test note and an all-notes-off button.
- Touch-sized controls (at least 44 pixels high on an 800 x 480 screen) that scale with
  the window. Bars move only by the distance dragged, so a touch never makes a jump.
- Keyboard: M mute, F full screen, Esc leave full screen.
- Control thread (`biome/core/control.py`): the window only reads state snapshots and
  sends requests, so it cannot disturb sound or controllers (AD-3).
- If the audio server cannot start, the window and controllers still run and say why.
- `PySide6-Essentials` 6.12.1 added.

## 0.0.11 (milestone 0D, 2026-12-01)

- `./run_mac.sh play`: the controllers play the Stage 0 test voice.
- Launchpad pads start one voice each: pitch from the pad position (rows in fourths),
  level from velocity, filter from pressure; release fades out; at most 8 voices.
- Launch Control XL 3: top-row encoders change filter cutoff, width, movement rate and
  depth, attack, release, pressure amount and transpose; fader 1 voice level, fader 8
  master volume, both with soft takeover; buttons for mute and all notes off.
- RGB LED feedback on both controllers, sent as changes only, at most 30 times a second.
- Mapping file `config/controllers/mappings/stage0.json`.
- Unplugging a controller during play releases its notes; replugging restores its LEDs.
- Parameter registry (`biome/core/parameters.py`).

## 0.0.10 (milestone 0C fix, 2026-12-01)

- macOS: unplugging and replugging a controller while BIOME ran went unnoticed (Roy's
  test). CoreMIDI only updates a program's port list when the program lets it deliver
  its notifications; BIOME now does this before each port check. The monitor also prints
  a line whenever the MIDI port list changes.

## 0.0.9 (milestone 0C, 2026-12-01)

- Launchpad Pro MK3: all 41 buttons around the grid are now recognised, using the numbers
  from Roy's monitor run. They are named by position (`top 1-8`, `right 1-8`, `left 1-8`,
  `track select 1-8`, `bottom 1-8`, `corner top left`).
- Milestone 0C documentation finalised.

## 0.0.8 (milestone 0C fix, 2026-12-01)

- The Launchpad Pro MK3 sends MIDI clock all the time, which flooded the monitor with
  "unrecognised: clock" lines. BIOME now ignores MIDI clock, transport (start, stop,
  continue) and active sensing. `./run_mac.sh midi --show-clock` shows them.
- Confirmed on Roy's Mac with 0.0.7: the Pro MK3 connects in Programmer mode, and pads,
  velocity, release and channel pressure all report.

## 0.0.7 (milestone 0C fix, 2026-12-01)

- On Roy's Mac the 0.0.6 monitor stopped after sending the Launchpad Pro set-up and
  printed nothing more. BIOME now opens every port before sending any set-up, sends the
  Pro only its Programmer-mode message (no layout query), and prints each connection
  step as it happens, so a stuck step is visible.
- `./run_mac.sh midi --debug` listens on every port of every device.

## 0.0.6 (milestone 0C fix, 2026-12-01)

- Launchpad Pro MK3 support (Roy's Launchpad): detection, Programmer mode, pads,
  velocity, pressure, Live mode on exit, layout confirmation. Launchpad X kept as optional.
- Launch Control XL 3: its echo of the DAW mode message is shown as "DAW mode confirmed"
  instead of "unrecognised".
- Proposed spec revision R8 (Launchpad Pro MK3 as the primary Launchpad).

## 0.0.5 (milestone 0C fix, 2026-12-01)

- Launchpad X: BIOME asks the Launchpad to confirm Programmer mode, resends the set-up
  once if it does not, and warns with the output port name if it still does not.
- The MIDI monitor shows which input and output port each controller uses, and names any
  controller it could not find.

## 0.0.4 (milestone 0C, 2026-12-01)

- MIDI input foundation (`biome/hal/`): port discovery, hot-plug, normalised controller
  events, graceful handling when MIDI is unavailable.
- Launchpad X: Programmer mode, pads with velocity, polyphonic pressure, buttons; returns
  to Live mode on exit.
- Launch Control XL 3: DAW mode with relative encoders, faders, all buttons; returns to
  standalone mode on exit.
- Control numbering in `config/controllers/*.json`.
- `./run_mac.sh midi` diagnostic monitor.
- `mido` 1.3.3 and `python-rtmidi` 1.5.8 added. Spec revisions R2–R7 agreed.

## 0.0.3 (milestone 0B fix, 2026-12-01)

- macOS: start `scsynth` at the interface's own sample rate instead of forcing 48 kHz,
  which failed with the UMC22 (AD-13). The sample rate in use is reported, with advice if
  it is not 48 kHz.
- Clearer start-up failure messages with advice for sample-rate and device problems.
- Test voice is about 10 dB louder by default (still under the -18 dB master and limiter).

## 0.0.2 (milestone 0B, 2026-12-01)

- Audio engine: BIOME starts its own `scsynth` (localhost, port 57510), waits until it
  answers, cleans up a stale server, and fades out and stops it on quit, Ctrl-C or window
  close.
- Safety master synth: NaN removal, DC blocking, smoothed master volume (-18 dB start),
  10 ms emergency mute, fade-in, limiter and hard clip at -1 dBFS, output metering.
- Stage 0 test voice: sustained stereo filtered tone with pitch, filter cutoff and width,
  amplitude and slow filter modulation, all clamped and smoothed.
- Input level meter (no input monitoring).
- `./run_mac.sh audio` interactive audio check; `--device` and `--save-device` for audio
  device choice, stored outside the repository.
- `python-osc` 1.10.3 added. 22 unit tests plus an optional real-server integration test.

## 0.0.1 (milestone 0A, 2026-12-01)

- Repository foundation: `biome/` package layout, platform configuration files,
  `setup_mac.sh`, `run_mac.sh`, `update_mac.sh`, and `python -m biome --check`.
- Permanent documents: README, CLAUDE, DESIGN_SPEC (spec v0.1 with revision log),
  ARCHITECTURE, DEVELOPMENT, HARDWARE, TESTING.
- Architecture decision AD-1 agreed: Python drives `scsynth` directly.
- No audio, MIDI or GUI functionality yet.
