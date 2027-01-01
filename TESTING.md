# TESTING

## 0.12.52a1: replay says why it is waiting (WAITING FOR ROY'S TEST)
Roy's test of 0.12.51a1 showed no replay in the log. This build names the reason. Branch claude/memory-replay-e2-why-0001; deploy one command per line, `stop --force` between deploy and restart; release name ends 0.12.52a1. [ ]
1. Musical memory On and TEST ONLY: fast memory On. Plant a few organisms in the MYCELIUM field itself (the Test voice is not part of the field). [ ]
2. After about a minute the log says either "Memory: playing back a moment from ..." or "Memory: a replay is due but waiting: <reason>." (once, repeated at most every 2 minutes). The same text is on the status line (System page, iPad Climate tab). [ ]
3. Reasons you may see: MYCELIUM not playing, muted, the field is empty, DSP over 40%, a weather running, a scene change, the climate is lively, or "no moment old enough with MYCELIUM notes yet (N kept, N old enough, N with notes)". Send me the line you see. [ ]

## 0.12.70a1: Musical memory E4, scenes keep the scrapbook (WAITING FOR ROY'S MINI TEST)
Branch claude/memory-scenes-e4-0001, off main 0.12.60a1. Deploy: one command per line, `stop --force` between deploy and restart; release name ends 0.12.70a1. A new setting "Scenes keep the memory" (System page, iPad Climate tab), Off by default. [ ]
1. Musical memory On with "TEST ONLY: fast memory" On, play for 3 minutes so the status line counts about 20 moments. Save a scene (it quietly keeps a copy of the scrapbook). [ ]
2. Restart BIOME (the scrapbook starts at 0), then recall that scene with "Scenes keep the memory" Off: the count stays at 0 and nothing changes. [ ]
3. Turn "Scenes keep the memory" On and recall it again: the log says "Memory: the scene's scrapbook is back (N moments)" and the status line counts them. With memory On, a replay can come from those old moments (it needs no waiting for 5-minute-old ones). [ ]
4. Recall a scene saved before this build: the scrapbook is left alone. [ ]
5. Scenes still recall as before (timing, sound), and the scene file does not grow much (about 20 KB per scene with a full scrapbook). [ ]

## 0.12.60a1: Musical memory E3, ORBITAL and RESONANCE replay (WAITING FOR ROY'S LISTENING TEST)
Branch claude/memory-replay-e3-0001, off main 0.12.52a1. Deploy: one command per line, `stop --force` between deploy and restart; release name ends 0.12.60a1. Use "TEST ONLY: fast memory" for a short test, Off for the real feel (5 to 10 minutes apart). [ ]
1. Musical memory On (and fast On for a quick test). Play ORBITAL (several objects, with notes sounding) as front or background, or RESONANCE (strike or loop some objects). The status line counts moments as before. [ ]
2. A replay may now come back on MYCELIUM, ORBITAL or RESONANCE: the log and status line name the instrument ("playing back a moment from N min ago on ORBITAL: moved up a fifth, kept 2 of 5 notes, slowed to 60% speed."). Only one replay at a time, one instrument; it picks among those playing with remembered notes. [ ]
3. ORBITAL: one to three soft, long notes in the objects' own voices, 3 to 7 seconds apart, never loud. [ ]
4. RESONANCE: one to three soft strikes of objects in your current Key and Scale, 2 to 5 seconds apart. In Rhythm mode they use the kit's sounds, so tell me if that sounds wrong (I can make it use the sculpture's tones). Memory strikes do not trigger Struck or Remembering, and are not recorded into a loop. [ ]
5. If it does not play, the log says why ("due but waiting: ..." including each instrument's own reason). [ ]
6. Settle, a scene recall, switching Off, or switching instrument stop any waiting memory notes (a note already ringing finishes). [ ]
7. Soak (this is E3's soak test): leave Musical memory On (fast Off) with all three instruments playing for 45 to 60 minutes. Then `macmini.sh diagnostics`: tell me worst DSP, internal errors and any crackle. [ ]

## 0.12.51a1: E2 plus a TEST ONLY fast switch (WAITING FOR ROY'S LISTENING TEST)
Same as 0.12.50a1 (below) with one extra setting, **TEST ONLY: fast memory** (System page and iPad Climate tab, Off by default, never in scenes or presets, back to Off after a restart). Branch claude/memory-replay-e2-fast-0001. Deploy: one command per line, `stop --force` between deploy and restart; the release name ends 0.12.51a1. [ ]
1. Turn Musical memory On, then TEST ONLY: fast memory On, with a gentle MYCELIUM field playing. Moments are kept every 6 to 10 seconds. [ ]
2. The first replay comes within about 1 to 1.5 minutes, then every 1 to 2 minutes. Memories only 45 seconds old can be used, so expect them to sound close to the present. [ ]
3. All the safety rules still apply: no replay during a weather, a scene change, high Energy/Density/Rate or DSP of 40% or more; Settle ends it. [ ]
4. Turn fast Off again before judging how it feels in real use (5 to 10 minutes apart). In fast mode the scrapbook fills quickly, so it reaches its 200 limit in about 25 minutes. [ ]

## 0.12.50a1: Musical memory E2, MYCELIUM replay (WAITING FOR ROY'S LISTENING TEST)
Branch claude/memory-replay-e2-0001, off main 0.12.40a1 (E1 merged as PR 52). Deploy from ~/Biome on the MacBook, one command per line, `stop --force` between deploy and restart. Pass: the release name ends 0.12.50a1. This is a listening test: about 45 to 60 minutes with MYCELIUM playing a gentle field. [ ]
1. Musical memory is Off by default. With it Off, MYCELIUM sounds exactly as in 0.12.40a1. [ ]
2. Start MYCELIUM with a gentle field of a few organisms (Bloom, Drone, Mist, Pluck; no Storm weather). Turn Musical memory On at the start, Strength 50%. The status line counts moments as before. [ ]
3. The first memory can come after 5 to 10 minutes (it needs a moment at least 5 minutes old). The log says "Memory: playing back a moment from N min ago: moved up a fifth, kept 2 of 5 notes, slowed to 60% speed." and the status line (System page, iPad Climate tab) says "Now playing back ..." while it sounds. [ ]
4. Listen: one to three soft, slow Bloom notes, a few seconds apart, fading in over about 10 seconds, held for about a minute, fading out. They should sit gently under the field, in your current Key and Scale, never shrill or busy, and not obviously a repeat of what you played. Tell me if they are too quiet, too loud, too long or the wrong colour. [ ]
5. The next one comes 5 to 10 minutes later (a little sooner at high Strength, later at low). Strength 0 is quieter and rarer, 100% louder and a bit more often. [ ]
6. Settle (hold a Climate page bottom pad 1.5 s): any playing memory fades within seconds, and the quiet time restarts. A scene recall does the same. [ ]
7. Turn Musical memory Off while one sounds: it fades out (about 12 s). [ ]
8. No replay while a weather runs, during a scene change, or when DSP is 40% or more. With Climate Energy, Density and Rate turned up high it should not replay. [ ]
9. After the test run `macmini.sh diagnostics` and tell me the worst DSP. Echoes add at most three Bloom voices at a time. Not tested in the cloud: how it sounds, and DSP on the mini. [ ]

## 0.12.40a1: Musical memory E1, the silent scrapbook (WAITING FOR ROY'S MINI TEST)
Branch claude/memory-scrapbook-e1-0001, off main 0.12.30a2 (one command per line, `stop --force` between deploy and restart). Pass: the release name ends 0.12.40a1. Nothing is played in this build: it only keeps notes about the session. [ ]
1. System page (or iPad Climate tab): "Musical memory" reads Off and "Memory strength" reads 50%. The status line (System page, iPad Climate tab) says "Memory: off." Play 5 minutes: nothing different from 0.12.30a2. [ ]
2. Set Musical memory to On with something playing. The status line says "Memory: on, nothing kept yet". Within 20 to 30 seconds it says "Memory: remembering 1 moment", then the count grows by one about every 20 to 30 seconds (about 2 to 3 a minute). [ ]
3. Play a different instrument or two, move Energy, Density, Key. Nothing changes in the sound; the count keeps growing. [ ]
4. Recall a scene: the count pauses during the fade and for a minute after, then carries on. Settle does not clear it. [ ]
5. Set it Off: the count stays ("Memory: off (still keeping N moments)") and stops growing. On again carries on from N. [ ]
6. Leave it On for 70 minutes or more (a long play or overnight with a drone): the count rises to about 200 and then stays at or under 200 (older moments thin out, never above 200). [ ]
7. Restart BIOME: the count starts again at 0 (by design, it does not survive a restart). [ ]
8. Memory strength does nothing yet (the line says so). Not tested in the cloud: the mini's DSP (it adds no synths and sends nothing to the sound engine). Tell me if the count behaves differently, and the DSP in `macmini.sh diagnostics`. [ ]

## 0.12.30a2: Combined test (warmth/Gig Bright 0.12.0a5 + stems 0.12.20a1 + autonomous weather 0.12.1a1) (not tested on the mini)
One branch, claude/project-thread-b3688f, holds all three builds so they can be tested together. Deploy from ~/Biome on the MacBook, one command per line, `stop --force` between deploy and restart. Pass: the release name ends 0.12.30a2. [ ]
1. Warmth: start MYCELIUM fresh; Warmth reads 50%. Load a factory MYCELIUM preset: Warmth is 50%. [ ]
2. Gig preset (visuals on): tap it, Brightness goes to Bright with Tide, strong, squiggles on; tap again and your earlier Brightness returns. [ ]
3. System page shows both "Record stems" and "Autonomous weather" (both Off by default). With both off, play five minutes: nothing different from 0.12.0a4 apart from Warmth 50%. [ ]
4. Press REC with stems off: one BIOME .wav as before. Launch Control XL 3 Record button starts and stops it, red while recording; tell me if it does nothing. [ ]
5. Turn Record stems on, play MYCELIUM front and ORBITAL background about 5 minutes, REC, stop. The folder in ~/Music/BIOME/recordings has Master.wav, MYCELIUM.wav, ORBITAL.wav and take.txt only. They line up in a DAW. [ ]
6. Recall a scene during a stem take: each stem stays one instrument, no gaps. [ ]
7. Turn Autonomous weather On, leave a gentle sound playing. After 10 to 20 minutes the log says "Weather: it begins by itself (Bloom / Stillness / Frost)", it eases in, never Storm, ends by itself after about 3.5 minutes. [ ]
8. Settle, a scene recall, or picking a weather yourself behave as in the 0.12.1a1 section below. [ ]
9. Together: with Record stems on AND Autonomous weather On, run a take of 30 minutes or more. Then `macmini.sh diagnostics`: tell me worst DSP and any crackle. [ ]

Where recordings go (Roy asked 2026-12-29): the default folder is now `~/Music/BIOME/recordings` (setting `recordings.folder`). Each stem take is one folder there, `BIOME <date> <time>/`, with Master.wav and the stems. Takes already in `~/Music/BIOME Recordings` stay where they are and are not moved.

The three sections below are the detail for each build. This combined branch is only for testing; the three originals stay open.

## 0.12.1a1: Autonomous weather (D2) (WAITING FOR ROY'S MINI TEST)
Deploy from ~/Biome on the MacBook (branch claude/weather-auto-0001, one command per line, `stop --force` between deploy and restart). Pass: the release name ends 0.12.1a1. [ ]
1. System page (or iPad Climate tab): "Autonomous weather" reads Off. Play MYCELIUM for a few minutes: nothing different from 0.12.0a4, and the log has no "begins by itself" line. [ ]
2. Set it to On. Nothing happens straight away (quiet time of 10 to 20 minutes first). Leave a gentle sound playing. [ ]
3. When it comes (10 to 20 minutes), the log says "Weather: it begins by itself (Bloom / Stillness / Frost)" and the Weather setting shows that weather; the status line says it is easing in. It never picks Storm. It should feel gentler than a weather you pick (70% of Weather intensity). [ ]
4. It ends by itself (about 3.5 minutes in all) and Weather returns to Clear. The next one is 15 to 30 minutes later. [ ]
5. Settle (hold a Climate page bottom pad 1.5 s, or Shift on the dials as before): any weather lets go within seconds and the quiet time starts again. [ ]
6. Recall a scene while it is On: no autonomous weather starts during the scene's fade or for a minute after; the weather stops as before. [ ]
7. Pick a weather yourself while it is On: yours runs as before and nothing is added or replaced. [ ]
8. Switch it Off mid-weather: that weather finishes by itself (use Settle to end it at once). [ ]
9. Not tested in the cloud: how it sounds and the DSP (it adds no synths, only the same slow dial offsets as Weather). Tell me if 10 to 20 minutes is too long a wait, and whether you want Storm allowed.

## 0.12.20a1: Stem recording, stage 1 (not tested on the mini)
Deploy from the branch named in my message, one command per line. Pass: the release name ends 0.12.20a1. [ ]
1. System page: "Record stems: off" is there. Press REC (or the Launch Control Record button) for a few seconds with it off: one BIOME .wav file as before. [ ]
2. Launch Control XL 3 Record button: starts and stops the master recording, red while recording. Tell me if it does nothing (the MIDI number is unconfirmed). [ ]
3. Turn Record stems on. Play MYCELIUM in front and ORBITAL in the background for about 5 minutes. Start with REC. [ ]
4. Stop. In ~/Music/BIOME Recordings there is a folder "BIOME <date> <time>" with Master.wav, MYCELIUM.wav, ORBITAL.wav and take.txt. The other three stems are not there (never played). [ ]
5. Drop all the files into a DAW at the same start: they line up, and MYCELIUM + ORBITAL stems sound like the master without the reverb and delay. [ ]
6. Change an instrument's mixer level or mute it during a take: its stem is unchanged (pre-fader). [ ]
7. Recall a scene during a take that moves instruments around: each stem stays one instrument, no gaps at the recall. [ ]
8. Run `macmini.sh diagnostics` after a longer take (about 30 minutes, five instruments if you can): DSP peaks no higher than without stems. The file sizes are about 17 MB a minute each. Tell me the DSP numbers and whether anything crackled. [ ]
9. A take with a stem at full scale logs "<NAME> stem reached full scale": tell me if you see it. [ ]

## 0.12.0a5: Warmth 50% and Gig brightness (not tested on the mini)
Deploy as before (new branch name in my message), one command per line. Pass: the release name ends 0.12.0a5. [ ]
1. Start MYCELIUM fresh (no scene or preset): Warmth reads 50%. [ ]
2. Load each factory MYCELIUM preset: Warmth is 50% in all of them and they still sound like themselves. Is half Warmth right as a starting point? [ ]
3. Visuals on, Brightness at Normal. Tap Gig preset: Tide, normal busy, strong, squiggles on and Brightness Bright; the button says "Gig preset: On". [ ]
4. Tap it again: your previous look, busyness, intensity, squiggles and Brightness come back. [ ]
5. Set Brightness to Brighter yourself before the Gig preset, then tap it twice: Brighter returns. [ ]

## 0.12.0a3: Climate reach and readout (tested by Roy on the mini, 2026-12-28; the default is now 2x, 0.12.0a4)
Deploy as before (new branch name in my message), one command per line. Pass: the release name ends 0.12.0a3. [ ]
1. System page: Climate reach reads 1x. Everything sounds as in 0.12.0a2. [ ]
2. Play one instrument (MYCELIUM is good). Move Energy or Density to the top. The line under the status shows "Climate is leaning MYCELIUM: ..." with three settings and percentages that grow over a minute or so. [ ]
3. Put the dials back to the centre: the line says the instrument is not being leaned, once it has followed. [ ]
4. Set Climate reach to 2x with a dial at the top. The percentages roughly double and the change should be easier to hear. Is it better, and still warm and gentle? [ ]
5. Set it to 0.5x: clearly subtler. [ ]
6. Try it on another instrument in front (ORBITAL, RESONANCE): the readout names that instrument. [ ]
7. iPad Climate tab shows the reach slider and the same line. [ ]
Tell me what reach you like best, and whether the readout is useful.

## 0.12.0a2: Weather stronger, Intensity pads (tested by Roy on the mini, 2026-12-27)
Deploy as before (same branch), one command per line. Pass: the release name ends 0.12.0a2. [ ]
1. Climate page, Launchpad: bottom row pads 5 to 8 should show four white steps lit up to the current Intensity. Tap each: the Intensity slider on the System page should read about 25%, 50%, 75%, 100%. [ ]
2. With Intensity at full, run Bloom and then Storm. Is it now clearly stronger, and still warm and gentle (never shrill or erratic)? Tell me if it is too much or still too little. [ ]
3. Tap the four weather pads: each starts its weather, a second tap on the lit one lets it go. [ ]
4. Settle: hold any bottom-row pad for about 1.5 seconds. The dials return to centre and any weather lets go. A short tap must not Settle. [ ]
(Steps of 0.12.0a1 below still apply.)

## 0.12.0a1: Weather (tested by Roy on the mini, 2026-12-27)
Deploy as before (new branch name in my message), one command per line. Pass: the release name ends 0.12.0a1. [ ]
Weather is slow: give each step a minute or two. Play two or three instruments. Intensity starts at 0.5.
1. System page: Weather = Clear and the status line says "Weather: clear". Nothing changes. [ ]
2. Choose Bloom. Over about a minute the instruments should grow slowly livelier and fuller. The status line shows it easing in, then at its height. Is it gentle? [ ]
3. After about three and a half minutes in total it should fade by itself and the selector go back to Clear. [ ]
4. Try Stillness (thinner, softer), Frost (slower, holding) and Storm (liveliest). Does each sound different from the others? Is Storm still gentle enough? [ ]
5. Choose one while another is running: the first should melt away over about 20 s while the new one arrives, with no jump. [ ]
6. Launchpad: Instruments page, Climate pad. The first four pads of the bottom row are Bloom, Stillness, Frost, Storm; the lit one is the weather asked for. A second tap on it lets it go. The other four bottom pads still Settle (and also let weather go). [ ]
7. Launch Control, Climate page: fader 5 changes Intensity. Do high and low Intensity feel right? [ ]
8. Struck, Shelter and Remembering up as well: Bloom should feed the chain (livelier MYCELIUM, more ORBITAL, more strikes). Too much or good? [ ]
9. Scenes: set Intensity 0.8, save a scene, change Intensity, recall: it returns. Start a weather, recall a scene: the weather lets go within seconds. [ ]
Tell me if any weather is too strong or too slow, or if a different set would suit better.

## 0.11.6a1: Remembering replay (tested by Roy on the mini, 2026-12-26)
Deploy as before (branch claude/remembering-17982796989600), one command per line. Pass: the release name ends 0.11.6a1. [ ]
Play RESONANCE and SEDIMENT. Put some sound into SEDIMENT's memory first (line in or the instrument, as you like, a minute or more).
1. Remembering replay at 0 (and Remembering as you like): no fragments, the status line shows no fragment count. [ ]
2. Raise Remembering replay to about half, Remembering itself at 0. Firm strikes on RESONANCE (about 8 s apart) should each bring one soft fragment of what SEDIMENT has kept, from anywhere in the memory. The status line counts "fragments replayed". Is it audible without being intrusive? [ ]
3. This should work even with SEDIMENT's source on Input (line in), so the external sound comes back. [ ]
4. Replay above 0.6: two fragments per strike, the second about a second and a half later. [ ]
5. Soft taps bring nothing; strikes closer than 8 s apart bring nothing extra. [ ]
6. Your SEDIMENT layers, loop selection and held loops are untouched while fragments play. [ ]
7. Replay and Remembering together: the memory opens and fragments return. Too much, or good? [ ]
8. Connections Off stops fragments. Scenes: save with replay 0.7, set to 0, recall: it returns. [ ]
Tell me if fragments are too quiet, too long or too frequent.

## 0.11.5a2: Remembering made visible (tested by Roy on the mini, 2026-12-26)
Deploy as for 0.11.5a1 (branch claude/remembering-17982796989600). Pass: the release name ends 0.11.5a2. [ ]
1. Remembering up, SEDIMENT's source on Other instrument, RESONANCE and SEDIMENT the only two playing. Read the status line on the System page: it should say "Remembering is on" with a strike count. Play some soft taps and some firm strikes (about 8 seconds apart). Do "strikes heard" and "opened" climb? Please send me the line as it reads. [ ]
2. If it says "waits", it names the reason (for example "hearing ORBITAL"). Tell me what it says. [ ]
3. Remember the memory only changes what SEDIMENT records, not what you hear straight away: after a firm strike, look at the memory pads or hold a loop a few seconds later to hear what was kept. [ ]
(The 0.11.5a1 steps below still apply.)

## 0.11.5a1: Remembering, RESONANCE and SEDIMENT (tested by Roy on the mini, 2026-12-26)
Deploy as before (same branch), one command per line. Pass: the release name ends 0.11.5a1. [ ]
Play RESONANCE and SEDIMENT together (SEDIMENT in the background is fine). On SEDIMENT set Memory source to the other instrument (not Line in) so it records RESONANCE. Watch the status line on the System page.
1. Remembering at 0: the status line says it is off. SEDIMENT's memory behaves exactly as before. [ ]
2. Raise Remembering to full with SEDIMENT's Memory source on Line in: the line says "SEDIMENT is not listening to RESONANCE". Set the source to the other instrument: it says "Remembering is on". [ ]
3. Play RESONANCE with a few soft taps and a few firm strikes, about ten seconds apart. The count in the status line should climb only for the firm ones, and never more than about once in 8 seconds. [ ]
4. Play a minute of mixed taps and strikes, then look at SEDIMENT's memory pads (or capture a loop): the memory should hold mostly the strikes and their ring, not the whole minute. Is it clearly different from Remembering at 0? [ ]
5. Lower Remembering to about a third: a more complete memory with the strikes only a little favoured. [ ]
6. Connections Off: SEDIMENT's memory goes back to recording everything. On again: the selectivity returns. [ ]
7. Set SEDIMENT's Memory in to half with Remembering up and then back to full: it still follows your setting. [ ]
8. Stop RESONANCE or mute it: the status line says it waits, and SEDIMENT records normally. [ ]
9. Scenes: save a scene with Remembering at 0.7, set it to 0, recall: it returns. [ ]
10. With Struck, Shelter and Remembering all up: does it feel like one ecosystem, or too much? [ ]

## 0.11.4a1: Shelter, MYCELIUM and ORBITAL (not tested on the mini)
Deploy as before (same branch), one command per line. Pass: the release name ends 0.11.4a1. [ ]
Play MYCELIUM and ORBITAL together (RESONANCE too if you like). Shelter works slowly, so give each step a minute or two. Watch the status line on the System page.
1. Shelter at 0: the status line says it is off. ORBITAL behaves as before. [ ]
2. Plant a good number of organisms in MYCELIUM, then raise Shelter to the top (+1). The status line should say "lively colony, livelier orbits" and show the colony's percentage. Over a minute or so ORBITAL should become a bit livelier (more notes, stronger collisions, objects pulling together a little). Is it audible and pleasant? [ ]
3. Shelter to the bottom (-1): "lively colony calms the orbits". ORBITAL should settle: fewer notes, softer collisions. Is that audible? [ ]
4. Clear MYCELIUM's organisms: the colony goes quiet and the effect fades away on its own. [ ]
5. Connections Off: the lean lets go within a few seconds. On again: it returns. [ ]
6. With both Struck and Shelter up: a lively colony, livelier orbits, more strikes on RESONANCE. Does it feel like an ecosystem, or too much? [ ]
7. Scenes: save a scene with Shelter at -0.5, set it to 0, recall: it returns. [ ]
8. If it is too subtle at full Strength, tell me how much stronger it should be. [ ]

## 0.11.3a2: Struck made clear (not tested on the mini)
Deploy as for 0.11.3a1 (same branch). Pass: the release name ends 0.11.3a2. [ ]
1. System page: read the new status line above "Scenes keep what's alive". With ORBITAL alone playing it should say Struck waits because RESONANCE is not playing. [ ]
2. Start RESONANCE too (Instruments page, Shift + its pad) with Struck at 0: "Struck is off (Strength 0)". RESONANCE stays silent apart from what you play. [ ]
3. Raise Struck to about half: the line says "Struck is on" with a count that climbs, and RESONANCE should ring along with ORBITAL's notes and collisions. Is the difference clear? [ ]
4. Raise it to full: clearly stronger and still gentle? Lower to a quarter: much softer? [ ]
5. Connections Off: the line says so and RESONANCE goes quiet at once. On: it returns. [ ]
6. iPad Climate tab: the same line at the foot, and the same controls. [ ]
7. Scenes: save a scene with Struck at half, change Struck, recall the scene: back at half (and On/Off as saved). Recall a scene saved earlier: Struck stays as you left it. [ ]
8. Muted RESONANCE in the mixer: the line says so and nothing rings. [ ]

## 0.11.3a1: Living Ecosystems Stage C1, Struck (not tested on the mini)
Branch claude/project-thread-9j02et. Deploy, each command on its own line, from ~/Biome on the MacBook:

    cd ~/Biome

    deploy/macmini/macmini.sh deploy origin/claude/project-thread-9j02et

    deploy/macmini/macmini.sh stop --force

    deploy/macmini/macmini.sh start

Pass: the release name ends 0.11.3a1. [ ]
Start ORBITAL and RESONANCE together (one in front, one in the background), several objects in ORBITAL so they meet now and then.
1. System page: Connections is On and "Struck: ORBITAL strikes RESONANCE" is at 0. With Strength 0, RESONANCE should stay silent unless you play it. [ ]
2. Raise Struck slowly to about half. When ORBITAL objects collide, RESONANCE should ring softly. Does it feel like the orbits are playing the sculpture, and gentle rather than busy? [ ]
3. Look at where it strikes: a collision on the left of the orbit space should strike the left of the sculpture. Does that sound and feel connected? [ ]
4. Raise Struck to full: stronger, but never harsh, and never more than a couple of strikes a second even with many collisions. [ ]
5. Turn Connections Off: the strikes stop at once. On again: they return. Struck back to 0: off. [ ]
6. Mute RESONANCE in the mixer: no strikes (and no extra load). [ ]
7. Play RESONANCE by hand while Struck is on: your own strikes should be unchanged, and a Rhythm loop should not record the caused strikes. [ ]
8. Save a scene with Struck at half, set it to 0, recall the scene: Strength comes back. Recall an older scene: Struck is 0. [ ]
9. DSP with both playing and Struck full: look at diagnostics. Anything over about 55% pauses it. [ ]
10. Climate still works (Energy up makes ORBITAL collide more, so Struck rings more). [ ]

## 0.11.2a1: Living Ecosystems Stage B (not tested on the mini)
Branch claude/project-thread-9j02et. Deploy, each command on its own line, from ~/Biome on the MacBook:

    cd ~/Biome

    deploy/macmini/macmini.sh deploy origin/claude/project-thread-9j02et

    deploy/macmini/macmini.sh stop --force

    deploy/macmini/macmini.sh start

Pass: the release name ends 0.11.2a1. [ ]
Before the Launchpad part: Launchpad Setup, AFT page, choose polyphonic pressure (HARDWARE.md), or Disturb will do nothing.
1. Play MYCELIUM with ORBITAL, RESONANCE, SEDIMENT and PRISM in the background (as many as the mini carries). System page: Energy up, then Density up, then Stability down, then Rate up, a couple of minutes each. Does each of the five instruments change in its own way, and stay warm? [ ]
2. All four dials at centre: does everything sound as before? [ ]
3. Instruments page on the Launchpad: is there a new pad after the last instrument (soft teal)? Arrows to it and OK, or press it: the Climate page opens. [ ]
4. Climate page: press a pad in column 1 (Energy) high up, then low down. The column next to it should slowly follow. Middle row = neutral. Bottom row = Settle: all four glide back to neutral. [ ]
5. Disturb (needs pressure): hold a pad above the middle in column 3 and press harder. The dial pushes while you hold; let go and it eases back on its own. Does that feel like a gesture, not a switch? [ ]
6. Back button: returns to the Instruments page. Back again: playing. [ ]
7. Launch Control, Climate page open: faders 1 to 4 = the four dials (move each past its current value first). Near the middle they snap to neutral. [ ]
8. Launch Control while playing: hold Shift and turn the top knob of strips 5, 6, 7, 8 = Energy, Density, Stability, Rate. Does it get in the way of any knob you use? Tell me if you'd rather drop it. [ ]
9. Scenes: set a stormy climate (Energy up, Stability down), save a scene, settle, recall the scene: the dials come back over the Swap fade. Recall an older scene: climate eases to neutral. [ ]
10. Visuals: with Show visuals on, Energy up should lift the picture a little and Rate up should quicken the currents, slowly. [ ]
11. Load: with all five playing and Density up, DSP should not climb past about 55% (it fades Density out). Look at diagnostics afterwards. [ ]
12. Hands-off run: `deploy/macmini/macmini.sh heavy` (35 minutes), then `heavy-report`, with the dials at a lively setting. Any DSP peaks over 100%? [ ]
13. Restart BIOME: dials start at 0. [ ]

## 0.11.0a1: Living Ecosystems Stage A, climate dials (not tested on the mini)
Branch claude/project-thread-9j02et. Deploy it, each command on its own line, from ~/Biome on the MacBook:

    cd ~/Biome

    deploy/macmini/macmini.sh deploy origin/claude/project-thread-9j02et

    deploy/macmini/macmini.sh stop --force

    deploy/macmini/macmini.sh start

Pass: the release name ends 0.11.0a1. [ ]
Play MYCELIUM with a few organisms, ORBITAL in the background (or the other way round). Changes take 30 to 90 seconds to build, so give each step a minute or two.
1. System page: four new sliders Energy, Density, Stability, Rate of change, all at 0 (centre). With all four at centre, does everything sound exactly as before? [ ]
2. Energy to the top. ORBITAL should become more active and its collisions more present; MYCELIUM more plucks and a shorter build-up. Fuller, never shriller? Then back to 0: does it settle back by itself? [ ]
3. Density to the top: more organisms, more spreading, ORBITAL objects pulling together. Check DSP stays under about 45% (diagnostics). [ ]
4. Stability to the bottom: MYCELIUM mutates more; ORBITAL's gravity slowly wanders. Is the change slow and natural, never jittery? Stability to the top: does everything settle? [ ]
5. Rate to the top: MYCELIUM life cycle and grain drift quicken, ORBITAL runs faster. Rate to the bottom: slower, calmer. Still warm at both ends? [ ]
6. Energy high with Stability low (turbulent) for two minutes. Is it lively and collision-rich but still gentle? Tell me if anything turns harsh, shrill or too busy. [ ]
7. iPad page: a Climate tab with the same four sliders. Does moving one there match the System page? [ ]
8. Your own settings: after turning Energy up and back to 0, the Controls page values (Collision, Population and so on) should show exactly what you set. [ ]
9. Restart BIOME: the dials start at 0 again. [ ]

## 0.10.89a1: projector Brightness (not tested on the mini)
Deploy as before, then Stop visuals and Show visuals. Pass: release name ends 0.10.89a1. [ ]
1. On the System page tap Brightness (beside Squiggles): Normal, Bright, Brighter, back to Normal. The picture on the screen should lift in steps within a second. Same button on the iPad page. [ ]
2. On the projector: is Bright or Brighter enough in the room? Do the blacks stay dark enough, or do whites clip too much? Tell me what to change. [ ]
3. Restart BIOME: the setting should be kept. [ ]
4. After 10 minutes on Brighter, `ssh biome-mini 'tail -5 "$HOME/Library/Application Support/BIOME/visuals.log"'`: the 'cpu X% of one core' figure should be about the same as on Normal. [ ]

## 0.10.88a1: Gig preset (not tested on the mini)
Deploy as before, then Stop visuals and Show visuals. Pass: release name ends 0.10.88a1. [ ]
1. Set the visuals to something else (e.g. Look Light, Busy Low, Intensity Soft, Squiggles Off). Tap Gig preset on the System page: Look Tide, Busy Normal, Intensity Strong, Squiggles On, and the picture follows. The button reads "Gig preset: On (tap to undo)". [ ]
2. Tap it again: your earlier four settings come back. [ ]
3. Same on the iPad page. Change one setting while the preset is on: the button goes back to "Gig preset". [ ]
4. Press the preset, then restart BIOME and open the System page: it should still read "Gig preset: On", and tapping undoes to your earlier settings. [ ]
5. Is Tide / Normal / Strong what you want on the projector? Tell me what to change. [ ]

## 0.10.87a1: quieter instruments draw a smaller picture (not tested on the mini)
Deploy as before, then Stop visuals and Show visuals. Pass: release name ends 0.10.87a1. [ ]
1. Two instruments playing (e.g. MYCELIUM front, SEDIMENT behind). Pull the background instrument's mixer level well down (about -30 dB): its picture should shrink and fade but keep its character, over a few seconds. Raise it again: it returns. [ ]
2. Mute it on the mixer: it fades out. Unmute: it fades back. [ ]
3. At normal levels (about -12 dB or louder) nothing should look different from 0.10.86a1. [ ]
4. Light look: no change with level. [ ]

## 0.10.86a1: MYCELIUM Delay mist smooth after turning Delay time (not tested on the mini)
Deploy as before, then Stop visuals and Show visuals. Pass: release name ends 0.10.86a1. [ ]
1. MYCELIUM organisms planted, Delay up. Turn Delay time back and forth: the mist waves speed and slow, a little lively but without big jumps. [ ]
2. Stop turning: smooth and steady within a few seconds. [ ]

## 0.10.85a1: SEDIMENT Delay glows smooth after turning Delay time (not tested on the mini)
Deploy as before, then Stop visuals and Show visuals. Pass: release name ends 0.10.85a1. [ ]
1. SEDIMENT layers playing, Delay up. Turn the Delay time knob back and forth: glows should speed and slow, still a little lively, but less jumpy than 0.10.84a1. [ ]
2. Stop turning: within a few seconds everything should be smooth and steady again. [ ]

## 0.10.84a1: SEDIMENT Delay comets (not tested on the mini)
Deploy as for 0.10.83a1, then Stop visuals and Show visuals. Pass: release name ends 0.10.84a1. [ ]
1. SEDIMENT with several layers playing, Delay send up: each ribbon should carry its own coloured streak, not ball shapes. [ ]
2. Shorter Delay time: more often. More feedback: more fading repeats and longer trips. [ ]
3. Colours distinct enough but still soft and warm? Too strong or faint? [ ]
4. Reverb as before. 10 minutes later `macmini.sh diagnostics`: any peaks over 100%? [ ]

## 0.10.83a1: Reverb and Delay on SEDIMENT (not tested on the mini)
Deploy as in 0.10.51a1 below, then tap Stop visuals and Show visuals. Pass: release name ends 0.10.83a1. [ ]
1. SEDIMENT playing (record something so its currents are bright). Raise Reverb send and size: the currents widen and a soft halo spreads round each; down to zero and it fades over a few seconds. [ ]
2. Raise Delay send and feedback: soft mist should leave each current's playhead (or its middle) and travel along it both ways, fading. Longer Delay time: further apart. More feedback: more waves in a run, travelling longer. [ ]
3. Too strong or too faint? In the Tide look and in Light? [ ]
4. After about 10 minutes, `macmini.sh diagnostics`: any peaks over 100%? [ ]

## 0.10.82a1: MYCELIUM Delay as a misty wave (not tested on the mini)
Deploy as in 0.10.51a1 below, then tap Stop visuals and Show visuals. Pass: release name ends 0.10.82a1. [ ]
1. MYCELIUM with a few organisms. Raise Delay send and feedback: soft mist should spread outwards from each seed in all directions, across the picture to the edge, and fade. [ ]
2. Longer Delay time: waves further apart in time. Higher feedback: more waves in a run, and they travel longer. [ ]
3. Delay send to zero: the waves stop. [ ]
4. Is the mist the right strength and shape (not blobs, not one direction)? [ ]
5. After about 10 minutes of this, `macmini.sh diagnostics`: any peaks over 100%? [ ]

## 0.10.81a1: MYCELIUM Delay as mist (not tested on the mini)
Deploy as in 0.10.51a1 below, then tap Stop visuals and Show visuals. Pass: release name ends 0.10.81a1. [ ]
1. MYCELIUM, Delay send up, feedback up: the ghost copies should look like soft drifting mist, irregular, no hard round dots. [ ]
2. Plant an organism with Delay on: the echo should also be mist-like. [ ]
3. Is it now subtle enough, or still too strong or too faint? [ ]

## 0.10.80a1: out-of-date note, then the MYCELIUM effects again (not tested on the mini)
1. Before deploying, find which release your open visualiser runs: `ssh biome-mini 'lsof -a -d cwd -p $(cat ~/BIOME/run/visuals.pid) | tail -1'` and send me the line. [ ]
2. Deploy (lines in the message). The open visualiser should now show a small amber "old picture ... tap Stop visuals, then Show visuals" note only if it is an 0.10.80a1-or-newer visualiser; older ones do not know how to, so tap Stop visuals, then Show visuals once now. [ ]
3. Then repeat the 0.10.79a1 test (Reverb aura and Delay ghost copies on MYCELIUM organisms). [ ]

## 0.10.79a1: MYCELIUM Reverb and Delay, always visible (not tested on the mini)
Deploy as in 0.10.51a1 below (tap Stop visuals, then Show visuals after the new BIOME is up). Pass: release name ends 0.10.79a1. [ ]
1. MYCELIUM with a few organisms. Reverb send from zero up to full, slowly: each organism gets a soft glowing aura that grows. Back to zero: it fades over a few seconds. [ ]
2. Delay send up (Reverb at zero), feedback up: crisp ghost copies of each organism's spore ring appear down and to the right, more of them with more feedback. Send to zero: they go. [ ]
3. Both on together: both looks can be seen and told apart. [ ]

## 0.10.78a1: MYCELIUM Reverb and Delay, stronger (not tested on the mini)
Deploy as in 0.10.51a1 below (tap Stop visuals, then Show visuals after the new BIOME is up). Pass: release name ends 0.10.78a1. [ ]
1. MYCELIUM, Reverb send at about half or more. Plant an organism: a clearly visible colour bleed around it for several seconds. [ ]
2. Delay send about half, any time, feedback up: a ring-shaped cluster of spores should repeat at the Delay time, and you should see it without looking hard. [ ]
3. Too much anywhere? Say which. [ ]

## 0.10.77a1: Reverb and Delay on MYCELIUM (not tested on the mini)
Deploy as in 0.10.51a1 below (tap Stop visuals, then Show visuals after the new BIOME is up). Pass: release name ends 0.10.77a1. [ ]
1. MYCELIUM playing, Reverb send high. Plant a new organism (press a pad): a soft bleed in its colour should spread from its place and hang for several seconds. With Reverb at zero there is none. [ ]
2. The slow blooms look larger and softer with Reverb up. [ ]
3. Delay send up, long Delay time, high feedback: planting should repeat a faint cluster of dots at the Delay time. Short time, low feedback: one brief copy. [ ]
4. Recalling a scene with MYCELIUM in it should not set off a burst of tails. [ ]
5. After about 10 minutes, `macmini.sh diagnostics`: any peaks over 100%? [ ]

## 0.10.76a1: Reverb and Delay on PRISM (not tested on the mini)
Deploy as in 0.10.51a1 below (tap Stop visuals, then Show visuals after the new BIOME is up). Pass: release name ends 0.10.76a1. [ ]
1. PRISM with a steady sound in. Raise Reverb send and Reverb size, then stop the sound or mute the input: the coloured curtains should hang and fade over a few seconds. With Reverb at zero they go quickly. [ ]
2. With Reverb up the curtains should also be a little wider and bleed into their neighbours. [ ]
3. Raise Delay send with a long Delay time and high feedback, and play a short sound in: each band that comes in should repeat as fainter curtains, to the right, at the Delay time. [ ]
4. A short Delay time and low feedback: just one brief extra copy. [ ]
5. After about 10 minutes, `macmini.sh diagnostics`: any peaks over 100%? [ ]

## 0.10.75a1: the visualiser stays in front (not tested on the mini)
Deploy as in 0.10.51a1 below (tap Stop visuals, then Show visuals after the new BIOME is up). Pass: release name ends 0.10.75a1. [ ]
1. Show visuals. Restart BIOME with `~/Biome-vis/deploy/macmini/macmini.sh restart`. When BIOME's window comes back it should not cover the visualiser. [ ]
2. Click BIOME's window or the Terminal: the visualiser stays in front (on its screen). [ ]
3. Typing in BIOME or Terminal still works (the visualiser should not take the keyboard). [ ]
4. Esc or Q after clicking the visualiser still closes it. [ ]

## 0.10.74a1: the visualiser stays up through a BIOME restart (not tested on the mini)
Deploy as in 0.10.51a1 below (deploy stops and restarts BIOME; if a visualiser is still open from before, tap Stop visuals, then Show visuals once the new BIOME is up). Pass: release name ends 0.10.74a1. [ ]
1. Show visuals with something playing (use the Show visuals button, as before). [ ]
2. `~/Biome-vis/deploy/macmini/macmini.sh restart`. The picture should stay up, dim and say "waiting for BIOME". [ ]
3. When BIOME is back it brightens by itself. [ ]
4. Also try `~/Biome-vis/deploy/macmini/macmini.sh stop --force` and `~/Biome-vis/deploy/macmini/macmini.sh start`: same result. [ ]
5. Stop visuals (button), Esc/Q and `macmini.sh visuals-stop` still close it. [ ]

## 0.10.73a1: reconnect after a BIOME restart (not tested on the mini)
Deploy as in 0.10.51a1 below. Pass: release name ends 0.10.73a1. [ ]
1. Show visuals with something playing. In Terminal: `~/Biome-vis/deploy/macmini/macmini.sh restart`. [ ]
2. The picture should stay up, dim slowly and show "waiting for BIOME" in small grey text at the bottom, never go black or close. [ ]
3. When BIOME is back (30 to 60 s), the note goes and it brightens by itself. You may need to tap Show visuals only if it was closed before. [ ]
4. Esc or Q still closes it at once, also while waiting. [ ]
5. The mini's screen does not go to sleep while the visualiser is up (`pmset -g assertions` on the mini lists caffeinate). [ ]

## 0.10.72a1: RESONANCE tails per hit, and Squiggles on/off (not tested on the mini)
Deploy as in 0.10.51a1 below. Pass: release name ends 0.10.72a1. [ ]
1. RESONANCE, Reverb send high: strike one pad. A soft colour bleed should spread from it and hang for several seconds. With Reverb at zero there is none. [ ]
2. Delay send up, Delay time long, feedback high: one hit should leave repeated faint offset copies, one per delay time, fading over several seconds. [ ]
3. Delay time short, feedback low: just a brief slightly offset copy. [ ]
4. ORBITAL should look as in 0.10.69a1. [ ]
5. Squiggles: System page button "Squiggles: On/Off" (and on the iPad page) fades the thin wavy lines out and in; T key in the window. [ ]
6. After about 10 minutes, `macmini.sh diagnostics`: any peaks over 100%? [ ]

## 0.10.71a1: Squiggles on or off (not tested on the mini)
Deploy as in 0.10.51a1 below. Pass: release name ends 0.10.71a1. [ ]
1. Show visuals (Tide). System page: tap "Squiggles: On". The thin wavy lines should fade out over a few seconds and the rest (PRISM, ORBITAL, RESONANCE, blooms) stays. [ ]
2. Tap again: they fade back in. [ ]
3. The same button on the iPad/phone page works, and the setting is still there after restarting BIOME. [ ]
4. In the visualiser window, the T key switches them for that window only. [ ]
5. Is "squiggles" the thing you meant? [ ]

## 0.10.70a1: Reverb and Delay on RESONANCE (not tested on the mini)
Deploy as in 0.10.51a1 below. Pass: release name ends 0.10.70a1. [ ]
1. Play RESONANCE (strike a few pads). Raise Reverb send to half, then full: the dots should gain soft halos and grow. Turn it down: they fade slowly. [ ]
2. Raise Delay send and feedback: bigger, fainter copies should trail behind the dots. [ ]
3. ORBITAL should look as it did in 0.10.69a1. [ ]
4. Too strong or still too subtle on RESONANCE? Say which. After 10 minutes, `macmini.sh diagnostics`: any peaks over 100%? [ ]

## 0.10.69a1: stronger, lingering Reverb and Delay in the picture (not tested on the mini)
Deploy as in 0.10.51a1 below. Pass: release name ends 0.10.69a1. [ ]
1. Show visuals (Tide), ORBITAL and RESONANCE playing. Raise Reverb send to about half, then full: the glow growth should be clearly visible. [ ]
2. Turn Reverb to zero: the glows should shrink back slowly over about 10 to 15 seconds, not at once. [ ]
3. Raise Delay send and Delay feedback: the echoes are clearly visible. Turn the send to zero: they fade over a few seconds. [ ]
4. Is it too strong anywhere, or still too subtle? Say which. [ ]
5. After about 10 minutes, `macmini.sh diagnostics`: any peaks over 100%? [ ]

## 0.10.68a1: Reverb and Delay in the picture (not tested on the mini)
Deploy as in 0.10.51a1 below. Pass: release name ends 0.10.68a1. [ ]
1. Show visuals (Tide), play ORBITAL with a few objects. Raise Reverb send slowly: the glows should widen and soften over about a second; lower it and they return. [ ]
2. Raise Delay send, then Delay feedback: faint copies should trail behind the glows, more of them with more feedback. Delay time changes how far apart. [ ]
3. Play RESONANCE: brighter dots get faint copies with Delay on. [ ]
4. Sweep both quickly: no flicker or jumps. [ ]
5. `macmini.sh diagnostics` after 10 minutes of this: any peaks over 100%? [ ]

## 0.10.67a1: hands-off heavy run (not tested on the mini)
Deploy as in 0.10.51a1 below, restart BIOME, make sure at least two scenes are saved and Show visuals can start. Pass: release name ends 0.10.67a1. [ ]
1. `~/Biome-vis/deploy/macmini/macmini.sh heavy` starts it and returns. You can close Terminal and leave for about 35 minutes. [ ]
2. `~/Biome-vis/deploy/macmini/macmini.sh heavy-report` shows progress and results (Tide, then Light). [ ]
3. At the end your Look, Reverb, Delay feedback and PRISM bands are as before. [ ]

## 0.10.66a1: heavy run with the gentler cap (not tested on the mini)
Deploy as in 0.10.51a1 below. Pass: release name ends 0.10.66a1. [ ]
1. Show visuals, Look: Tide. Five instruments, PRISM Freeze on all eight bands, the fast Reverb send and Delay feedback sweeps, 5 scene recalls, about 15 minutes. [ ]
2. Run `~/Biome-vis/deploy/macmini/macmini.sh diagnostics` and keep the Last 15 min line and any peaks over 100%. [ ]
3. Run `ssh biome-mini 'tail -20 "$HOME/Library/Application Support/BIOME/visuals.log"'`. Frame spacing should not go beyond 67 ms (15 fps); "frame cap" lines should be fewer than before. [ ]
4. If it still peaks over 100%, repeat on Look: Light and compare. [ ]

## 0.10.65a1: lighter visualiser (not tested on the mini)
Deploy as in 0.10.51a1 below. Pass: release name ends 0.10.65a1. [ ]
1. Show visuals with Look: Tide. Does it look much as before, a little softer? [ ]
2. Wait 2 minutes with all five instruments. In visuals.log, find "frame cap" lines and the minute "cpu ... of one core" figure (it should settle below about 50%). [ ]
3. Tap Look until it says Light. Does it still feel like the same picture, calmer and a little plainer? Is the frame rate smoother? [ ]
4. Run the 15 minute scene sequence with Light, then `~/Biome-vis/deploy/macmini/macmini.sh diagnostics` and compare the Last 15 min with the earlier run. [ ]

## 0.10.64a1: is the visualiser adding to DSP peaks? (A/B, not tested on the mini)
Deploy as in 0.10.51a1 below. Pass: release name ends 0.10.64a1. [ ]
Use the same five scenes, the same PRISM Freeze on all eight bands and the same Reverb send and Delay feedback sweeps each time, 15 minutes each.
A. Show visuals OFF (stop visuals first). At the end run `~/Biome-vis/deploy/macmini/macmini.sh diagnostics` and keep the "Last 15 min" line and any peaks. [ ]
B. Show visuals ON, Tide look. At the end run the same command, and also `ssh biome-mini 'tail -20 "$HOME/Library/Application Support/BIOME/visuals.log"'` (visuals.log sits beside settings.json). Keep the "Last 15 min" line, the peaks, and the last `frames ...` lines. [ ]
Compare the two: similar peaks with and without visuals means the sound engine is the limit; clearly more peaks with visuals means the visualiser adds to it. [ ]

## 0.10.63a1: brightness level, MYCELIUM blooms, diagnostics look-back (not tested on the mini)
Deploy as in 0.10.51a1 below. Pass: release name ends 0.10.63a1. [ ]
1. Build up to all five with PRISM. Pass: fewer near-white threads than before, colours still clear. [ ]
2. Play MYCELIUM. Pass: slow faint blooms in the organisms' colours grow toward full screen while they fade; they do not flash. [ ]
3. After about 15 minutes of use with scene recalls, run `~/Biome-vis/deploy/macmini/macmini.sh diagnostics`. Pass: lines "Last 5 min", "Last 15 min" (and 30 later) with highest average, highest peak and scene recalls. Send me those lines. [ ]

## 0.10.62a1: faint idle picture (not tested on the mini)
Deploy as in 0.10.51a1 below. Pass: release name ends 0.10.62a1. [ ]
Stop everything with the Tide look showing. Pass: over about 5 to 6 seconds the picture dims to a faint, slowly drifting field, and does not go black; starting an instrument fades it in from there. Tell me if it is too faint or too lively. [ ]

## 0.10.61a1: gradual fades (not tested on the mini)
Deploy as in 0.10.51a1 below. Pass: release name ends 0.10.61a1. [ ]
1. With the five scenes you built (nothing, then one more instrument each time up to all five), recall them in order with the Tide look. Pass: each added instrument fades in over about 5 seconds, with no sudden change. [ ]
2. Recall them back down, removing instruments. Pass: each one fades away over about 5 seconds. [ ]
3. Stop everything. Pass: the remaining picture dims and its movement slows to nothing over about 5 to 6 seconds, ending dark and still. [ ]
4. Is the dark, still picture when nothing plays what you want, or should a faint slow one stay? [ ]

## 0.10.60a1: SEDIMENT after a scene load, CPU back-off (not tested on the mini)
Deploy as in 0.10.51a1 below. Pass: release name ends 0.10.60a1. [ ]
1. Load a scene that includes SEDIMENT (no recording yet) with the Tide look. Pass: SEDIMENT's warm currents show at once, gently. Then record into it: they get richer. [ ]
2. Recall scenes five or six times while the visuals run, then read diagnostics. Pass: no DSP peaks over 100%, and ideally a lower highest peak than 95%. Tell me the numbers. [ ]
3. Look at Stretch and Pitch. Pass: their lines fade at the ends. [ ]

## 0.10.59a1: clearer PRISM operations (not tested on the mini)
Deploy as in 0.10.51a1 below. Pass: release name ends 0.10.59a1. [ ]
1. Press each operation hard on one band, one at a time. Pass: Stretch shows long horizontal streaks, Pitch slides threads up (or down with Shift) with a travelling line, Pulse sends a ring on every beat, Scatter throws dots, Regenerate sends sparks up. [ ]
2. Watch the left and right edges of the picture for a few minutes. Pass: no dark scratchy texture left behind. [ ]
3. If Pitch is again labelled wrongly, photograph the PRISM screen at that moment and tell me what you pressed. [ ]

## 0.10.58a1: PRISM operations show in the Tide (not tested on the mini)
Deploy as in 0.10.51a1 below. Pass: release name ends 0.10.58a1. [ ]
Play PRISM (with ORBITAL or RESONANCE) and press each operation hard on a band or two, one at a time. Pass: Freeze holds the threads in that band still; Stretch makes long quick streaks; Pitch slides them up and down; Smear washes them sideways; Pulse swells with the beat; Scatter sparkles; Regenerate regrows them from the bottom. Tell me which are clear and which are not. [ ]

## 0.10.57a1: brighter Tide, PRISM auto-scaled (not tested on the mini)
Deploy as in 0.10.51a1 below. Pass: release name ends 0.10.57a1. [ ]
1. Play ORBITAL, RESONANCE and PRISM again with the Tide look. Pass: the picture is clearly brighter, and PRISM's colour shows across the threads and blobs; changing a band changes the colour in that part of the picture. [ ]
2. If it is too bright for the room, set Intensity to Soft; if the projector still looks dim, Strong. Tell me which feels right. [ ]

## 0.10.56a1: ORBITAL smoothness, PRISM tints everything, projector (not tested on the mini)
Deploy as in 0.10.51a1 below. Pass: release name ends 0.10.56a1. [ ]
1. Play ORBITAL (Tide look) with a few moving bodies. Pass: the swirls glide with no stepping. [ ]
2. Play PRISM with ORBITAL, MYCELIUM and RESONANCE. Pass: the colours of the spores, filaments, orbital glows and threads change with the spectrum; raising or lowering a band changes the colours in that part of the picture. [ ]
3. On the projector, in the room you will use. Pass: faint parts still read; if not, set Intensity to Strong and tell me. [ ]
4. After a few minutes, read the visuals log: `ssh biome-mini tail -5 ~/BIOME/visuals.log` (beside settings.json; the path may differ). Send me the "frames ..." lines. [ ]

## 0.10.55a1: PRISM in the Tide (not tested on the mini)
Deploy as in 0.10.51a1 below. Pass: release name ends 0.10.55a1. [ ]
Play PRISM with a source, with the Tide look. Pass: the bars at the bottom move even with a quiet source; threads in the columns of loud bands drift upward in a gentle current and the colours glow with the bands. [ ]
Lower one band's level. Pass: its column's current and glow fall and the others stay. [ ]

## 0.10.54a1: Tide follows Tempo (not tested on the mini)
Deploy as in 0.10.51a1 below. Pass: release name ends 0.10.54a1. [ ] This build also has 0.10.53a1 (SEDIMENT flows; see below).
Show visuals with nothing playing (the quiet background), then change Tempo on the Instruments page between about 60 and 140. Pass: the background drift and the soft breath speed up and slow down with Tempo, glide rather than jump, and the look is the same as before. [ ]

## 0.10.53a1: SEDIMENT flows (not tested on the mini)
Deploy as in 0.10.51a1 below. Pass: release name ends 0.10.53a1. [ ]
Play SEDIMENT (record or play loops) with the Tide look. Pass: its threads move along slowly bending, drifting currents, no fixed horizontal bands, and it feels part of the flow. [ ]

## 0.10.52a1: Tide Busy and Intensity settings (not tested on the mini)
Auto-start can stay ON. Everything in 0.10.51a1 below still applies; this build adds two settings.

1. Deploy (the four commands in the 0.10.51a1 section below). Pass: release name ends 0.10.52a1. [ ]
2. Show visuals. On the System page tap "Busy: Normal" repeatedly. Pass: it steps Low, Normal, High; Low is sparser, High is denser, within about a second. [ ]
3. Tap "Intensity: Normal". Pass: it steps Soft, Normal, Strong; Soft is dimmer, Strong brighter. [ ]
4. Do the same on the iPad page (Busy and Intensity buttons beside Look). Pass: the same changes, and both pages show the same level. [ ]
5. Quit and restart BIOME. Pass: your chosen levels are remembered. [ ]
6. Run High and Strong for a few minutes with all five playing, then read diagnostics. Pass: no DSP peaks over 100% and the picture stays smooth. [ ]

## 0.10.51a1: visualiser V2, the Living tide, second pass (not tested on the mini)
Auto-start can stay ON. Commands on the MacBook, one per line. This build includes everything from 0.10.41a1 (Rain fixes, characters, Show visuals button).

1. Deploy.

`git -C ~/Biome-vis fetch origin claude/project-thread-bw11qa`

`git -C ~/Biome-vis checkout --detach origin/claude/project-thread-bw11qa`

`~/Biome-vis/deploy/macmini/macmini.sh deploy origin/claude/project-thread-bw11qa`

`~/Biome-vis/deploy/macmini/macmini.sh status`

Pass: release name ends 0.10.51a1. [ ]

2. Play with all five instruments (scene recalls help). On the System page tap Show visuals. Pass: a flowing field of fine light threads fills the picture. [ ]
3. What changed since 0.10.50a1: ORBITAL's swirls should move smoothly (no stepping); SEDIMENT is now layers inside the flow (threads pool and warm in horizontal bands; loops brighten threads as they play; recording lengthens trails); PRISM is the spectrum across the width (eight colour columns, lowest band left, bars along the bottom rise and fall with each band). Watch each job. ORBITAL bends the flow round its bodies. RESONANCE strikes send a ripple through the threads and dot patterns appear and change. MYCELIUM spores bud and gather threads. SEDIMENT ribbons move with the recorded sound; trails last longer while it records. PRISM changes the colours; Freeze holds them. Tell me which are clear and which are not. [ ]
4. Tap "Visuals look" on the System page (or "Look" on the iPad page). Pass: it changes to the old Characters look within about a second and back again. [ ]
5. Check the sound. Play 10 minutes with scene recalls.

`~/Biome-vis/deploy/macmini/macmini.sh diagnostics`

Pass: no DSP peaks over 100%, "slowest control pass" not worse than before (the 5 a second summary is the only change inside BIOME). [ ]
6. If the picture ever looks slow or choppy, tell me. It should lower its own thread count and frame rate by itself. [ ]
7. Tell me what to change: speed, brightness, busy-ness, colours, how clear each instrument is. [ ]

Stop: tap Stop visuals, or

`~/Biome-vis/deploy/macmini/macmini.sh visuals-stop`

Rollback:

`~/Biome-vis/deploy/macmini/macmini.sh rollback`


## 0.10.41a1: visualiser V1 characters and the Show visuals button (not tested on the mini)
Same safety as 0.10.30a1 (tested: DSP 20-30%). Auto-start can stay ON. Commands on the MacBook, one per line.

1. Deploy this build.

`git -C ~/Biome-vis fetch origin claude/project-thread-bw11qa`

`git -C ~/Biome-vis checkout --detach origin/claude/project-thread-bw11qa`

`~/Biome-vis/deploy/macmini/macmini.sh deploy origin/claude/project-thread-bw11qa`

`~/Biome-vis/deploy/macmini/macmini.sh status`

Pass: BIOME running, release name ends 0.10.41a1. [ ]

2. Start the picture (add `--fullscreen` for the HDMI screen).

`~/Biome-vis/deploy/macmini/macmini.sh visuals`

3. MYCELIUM at the front, plant a few organisms. Pass: each new one buds out of a neighbour and drifts to its place; they breathe; related ones show faint threads. Does it read as spores multiplying? [ ]
4. ORBITAL at the front, throw a few objects. Pass: a pale sun, each object circling with a soft arc behind it, one slow ripple at collisions. Does the orbit match what you hear? [ ]
5. RESONANCE at the front, strike objects (Rhythm mode too). Pass: a ring of 16 points; a strike lights a point and sends one slow ring; Damp makes the rings short. [ ]
6. Switch instrument at the front. Pass: the picture changes over about 3 s, no jump. Run a second instrument in the background: it stays a plain orb. [ ]
7. Play 10 minutes with scene recalls. Check DSP the same way as before.

`~/Biome-vis/deploy/macmini/macmini.sh diagnostics`

Pass: no peaks over 100%. [ ]
8. Tell me what to change: sizes, speeds, colours, how clear each instrument is. [ ]
9. The button (new in 0.10.41a1). Stop the picture first. Then on the mini's System page tap "Show visuals". Pass: the picture opens (full screen on a second screen if there is one, else a window), the button now says "Stop visuals"; tap it again and the picture closes. [ ]
10. Same from the iPad page: the small "Show visuals" button next to "Sound stopped?". Pass: it starts and stops it, and the text follows within a second or two. [ ]
11. With it showing, tap Restart BIOME (or restart from the MacBook). Pass: the picture closes with BIOME and does not come back by itself. [ ]
12. If DSP is above 50%, tapping Show visuals should refuse (message on the log line): optional. [ ]

Stop it: Esc in the picture, or

`~/Biome-vis/deploy/macmini/macmini.sh visuals-stop`

Rollback:

`~/Biome-vis/deploy/macmini/macmini.sh rollback`

## 0.10.13a1 to 0.10.15a1: gig watch, stuck-stop fix (not tested on the mini)

Deploy (each line separately, on the MacBook, `cd ~/Biome` first):

    deploy/macmini/macmini.sh deploy origin/claude/project-thread-ydppgx

    deploy/macmini/macmini.sh stop --force

    deploy/macmini/macmini.sh restart

Check the System page says 0.10.15a1.

1. In Terminal on the MacBook: `deploy/macmini/macmini.sh watch`. It says "Watch started" (BIOME is already running, so nothing else).
2. On the mini, quit BIOME with `pkill -f "python -m biome"` in a second Terminal. Within about 5 s the watch window says "starting it" and BIOME's window comes back with sound.
3. Press the All off hold panic once: unaffected by the watch.
4. Ctrl-C in the watch window: it says "Watch ended" and BIOME keeps playing.
5. Start the watch again, then `deploy/macmini/macmini.sh stop`: BIOME stops and the watch says it ends (within 20 s).
6. 2 hour soak: stop BIOME, then `deploy/macmini/macmini.sh soak 120 --window --scenes`, then `ssh biome-mini cat ~/BIOME/logs/diagnostics.txt`.
7. 10 minute drill (see /mnt/project-files/gig/gig-readiness.md): UMC22 unplug and replug, Launchpad unplug and replug, `pkill scsynth`, panic hold, iPad Wi-Fi off and on. Note what the top bar says each time.

## 0.10.11a1: Shift + Fixed Length on the Instruments page (not tested on the mini)
1. PRISM at the front, Line in off (headphones). Open the Instruments page, hold Shift (Launchpad Pro, top left) and press Fixed Length (left_6): Line in switches on. Again: off. The Instrument source does not change. Pass: [ ]
2. Same with the page closed. Pass: [ ]
3. RESONANCE in Rhythm mode: Shift + Fixed Length still steps the Evolve shape. Pass: [ ]
4. On the Instruments page, Shift + an instrument pad still keeps the current one in the background. Pass: [ ]
Deploy, stop, restart:
`cd ~/Biome`
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-aolxea`
`.worktrees/macmini/deploy/macmini/macmini.sh stop --force`
`.worktrees/macmini/deploy/macmini/macmini.sh restart`
Check the release name says 0.10.11a1.

## Morning list, 0.10.1a10 to a16 (overnight 2026-12-14)

Deploy the last build, a16 (it contains all of them), then test in this order. Each line says what to listen for or look at; the sections below have details.

1. a10 diagnostics: after a few minutes of play, `ssh biome-mini cat ~/BIOME/logs/diagnostics.txt`. The "Running ..." line should show recalls, readings and the highest average/peak; "written" moves every 30 s.
2. a14 USB start: restart BIOME with the UMC22 chosen; if it is slow to wake the top bar says "waiting for ... (try 2 of 3)". Needs no clicking through.
3. a13 System page: one Screen button (picture 30 / picture 15 / bars), Advanced settings hidden until tapped.
4. a11 PRISM Hear: Instruments page, Shift + the top pad of an instrument's column ticks it for PRISM (violet).
5. a12 Launch Control: Solo-arm and Mute-select step to the previous/next saved scene (button numbers unconfirmed). Launchpad X not done (no spare button).
6. a15 scenes: tap two scenes quickly; the second waits ("Scene change in progress") and plays after the fade.
7. a16 panic: hold All off two seconds (or the iPad button): the sound reopens with everything still playing.

Not changed: level trims (see a14), the Launchpad X scenes. Nothing merged into main; after you approve, I merge through a pull request.

## 0.10.12a1: ORBITAL links, scenes, restore, OR-I3 (not tested on the mini; includes 0.10.10a2, approved)
Cloud: 1247 tests run, the same 5 libEGL errors as before plus the Qt picture test that also needs libEGL; nothing new fails. The screen picture (eight chips, link line) could not be drawn here, so look at it first.
Roy to check: Shift + one object, then another on the Launchpad Pro: do they link, with a line on the screen? Shift + both again unlinks. Do linked objects drift together softly, never jerk or race? Link chip on the screen and iPad. Save a scene with links and recall it: do the links come back? Chains prefer a linked neighbour. With no links, Pull 0, Touch Bounce, Chain 0 it must sound as before. DSP in a five-instrument scene.

## 0.10.10a2: ORBITAL Touch and chains, OR-I2 (not tested on the mini; includes 0.10.10a1, approved)
Cloud: 1211 tests run, the same 5 libEGL errors as before, nothing new. Physics and note-count soak only, no audio.
Roy to listen for: with Chain length 0 and Touch Bounce it must sound exactly as 0.10.10a1. Then Chain length 2 to 4 (Launch Control strip 6 top) with 4 to 8 objects: do collisions and close passes pass on soft, slower, quieter echoes to neighbours, like ripples? Any roar, pile-up or anything that jumps? Chain delay (strip 7 middle) and Chain fade (Controls page). Touch Stick (strip 7 top, or Shift + Duplicate): do objects join into the heavier one with a soft low note, and does the space thin out too fast? Touch Split: does a gentle new object appear, never too many? DSP in a five-instrument scene.

## 0.10.10a1: ORBITAL pull, Calm and soft touch, OR-I1 (not tested on the mini)
Cloud: 1172 tests run, the same 5 errors as before this build (this container lacks libEGL for the Qt picture tests), nothing new. Offline soak of the physics only, no audio: at full Pull, 8 objects on circular orbits for 120 s, max speed 4.4 pads/s, energy steady. Nothing about how it sounds is tested.
Roy to listen for (tone rule: warm, slow, never erratic): turn Pull (Launch Control strip 5 bottom, or Interaction on the Controls page) from 0 up slowly with 4 to 8 objects. Do orbits lean and wobble gently and settle? Anything that jumps, races, or builds into a roar? Press Shift + Play on the Launchpad Pro (or Calm on the screen/iPad): do things settle within about ten seconds? Are collisions softer but still clear? Pull 0 must sound as before. DSP in a five-instrument scene.

## 0.10.9a4: RESONANCE Evolve and Follow, RS-K3 (not tested on the mini; includes 0.10.9a3 below, already approved)
Rhythm mode with a recorded loop (two patterns for Follow). Ratchet, Dropout and Glitch on the Controls page set how much each effect can do.
1. Turn **Evolve** up (Launch Control strip 6 top knob) to about 0.6 with shape **Build** and length 8 bars. Over the 8 bars the loop should slowly get busier and then settle back to what you played. Is it gentle, with no sudden burst, no shrill moment, nothing that jumps?
2. Step the shape (Launchpad Pro: Shift + Fixed Length): **Break** should thin the loop out and fill it back in, **Return** should start busy and settle, **Hold** should do nothing. Try 4 and 16 bars (strip 7 middle knob).
3. Move the Evolve knob while it runs: the change should glide, not step.
4. **Follow** (Controls page, Rhythm tab): with patterns A and B filled, set every 2 or 4 bars: it should roll A to B and back exactly on the bar line, skipping empty patterns.
5. Evolve at 0 should sound exactly like before.
6. DSP should be unchanged (Python only), but extra ratchets add some hits at the busiest point: check the diagnostics report after a long run.
Deploy lines are under 0.10.9a1 below; the release name should say 0.10.9a4.

## 0.10.9a3: RESONANCE patterns, RS-K2 (not tested on the mini; includes 0.10.9a2 and 0.10.9a1 below)
Rhythm mode. Record a loop (pattern A), then:
1. **Copy to next** (Launchpad Pro: Shift + row pad 8; or the Copy chip). Record or change B (Shift + pad 2, wait for the bar line, then Record to overdub, or Clear to start it empty). Switch A and B with Shift + pads 1 and 2 (or Launch Control upper 5 to 8). Does it always change **exactly on the bar line**, never off the beat? Do the pads blink while waiting?
2. **Variation** (Shift + pad 7): it should arrive in the next slot at the bar line and sound like a relative of the loop, a little loosened. Press it several times in a row, moving through B, C, D: does it stay recognisably the same loop, never erratic?
3. Switch while Development, Ratchet and Rain are up. Switch to an empty pattern: silence, clock still on, then back.
4. Save a scene with two patterns filled, change them, recall: both patterns should come back.
5. DSP should be unchanged (Python only).
Deploy lines are under 0.10.9a1 below; the release name should say 0.10.9a3.

## 0.10.9a2: RESONANCE kits louder (not tested on the mini; includes 0.10.9a1 below)
Kits were quiet at max. Rhythm mode kits now have an output gain (Classic +4.6 dB, Wood, Soft glass, Skins +6 dB, Sub +6.8 dB). Is each kit loud enough at the same fader and master as the other instruments, and does Classic now feel balanced with the rest? Listen for clipping or a harsh peak when a busy loop plays with Ratchet and Development up, and watch the diagnostics report for DSP peaks (it should be unchanged: gain adds no DSP). Deploy lines are under 0.10.9a1 below; the release name should say 0.10.9a2.

## 0.10.9a1: RESONANCE kits, RS-K1 (not tested on the mini)
Rhythm mode, with the Controls page's Rhythm tab (or the Launchpad Pro: Shift + row-under-grid pads 5 and 6). Classic should sound exactly like 0.10.8a1.
1. Step through **Wood, Soft glass, Skins, Sub** and play each row of pads, then record a short loop and listen to it in each kit. Are they warm, soft and distinct? Is **Classic** unchanged?
2. Listen for any shrill moment, any click that is too sharp, any whine, and any rumble in Sub that is more felt than heard.
3. **Kit tone** (Launch Control strip 7 top knob, or the screen): Soft should be duller and quieter at the top. Normal is the kit as written.
4. **Kit row levels** and **mutes** (Launch Control upper buttons 1 to 4 in Rhythm mode; the levels on the screen). A muted row should be silent both live and in the loop.
5. Save a scene or preset with a kit, change the kit, and recall: the kit should come back.
6. DSP: should be what RESONANCE costs now (about 4%); check your five-instrument scene.
Deploy, stop, restart:
`cd ~/Biome`
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-0myr99`
`.worktrees/macmini/deploy/macmini/macmini.sh stop --force`
`.worktrees/macmini/deploy/macmini/macmini.sh restart`
Check the release name says 0.10.9a1.

## 0.10.8a1: MYCELIUM Shared bloom and Texture (not tested on the mini)
Both are at the end of the **Layers** tab on the MYCELIUM Controls page and start at 0, which should sound exactly like 0.10.7a2.
1. Plant 8 or more organisms with some touching. Raise **Shared bloom** to about 0.4 to 0.7: a faint warm wash should fade in under each cluster over several seconds (at most two). Is it one soft place, or too much wash? Break a cluster up (remove a pad) and it should fade away; set to 0 and it all fades out.
2. **Texture** from 0 to 1 on each voice type: it should glide, getting richer, softer and fuller and staying warm. The other knobs do not move.
3. Listen for any shrill moment, any whine, anything that jumps, and any dip when Texture swaps the voices (about a second of crossfade).
4. DSP in your five-instrument scene with these off and then on. Above 50% no new wash should start.
Deploy, stop, restart:
`cd ~/Biome`
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/mycelium-bloom-3b-0001`
`.worktrees/macmini/deploy/macmini/macmini.sh stop --force`
`.worktrees/macmini/deploy/macmini/macmini.sh restart`
Check the release name says 0.10.8a1.

## 0.10.7a2: Launchpad strip voice stepping (not tested on the mini; includes 0.10.7a1 below)
1. On MYCELIUM, hold a species button (row under the grid, button 2 for example) and press the **up** arrow (left column, top button). The strip should step to the next species and the strip that had it takes the old one; the log reads "Strip 2: Pluck, strip 3: Mist". Keep holding and press again to keep stepping; **down** steps back; it wraps round.
2. Let go: the arrows should do what they did before (move the cursor). Species are never doubled; save a preset and reload it to check the strips come back.
Same deploy lines as below; the release name should say 0.10.7a2.

## 0.10.7a1: MYCELIUM grain shape, Hold, Drift, Pair (not tested on the mini)
New controls at the end of the **Layers** tab on the MYCELIUM Controls page. All start off, which should sound exactly like before. They act on every voice that plays grains.
1. Set a Spore cloud (or any species to Grains). Raise **Grain shape** slowly: grains should get longer and softer, the cloud melting into a pad, with no change in loudness.
2. **Grain drift** up: the spot in the sound should wander slowly and smoothly. **Grain hold** On: the texture should stay put and still feel alive; Off should ease back.
3. **Grain pair** On: a second, lower layer swelling slowly underneath, on up to 4 organisms.
4. Listen for any shrill moment, any whine, anything that jumps, and any dip when a setting swaps the voice (about a second of crossfade).
5. DSP: your five-instrument scene with these off and then on.
Deploy, stop, restart:
`cd ~/Biome`
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/mycelium-grains-3a-0001`
`.worktrees/macmini/deploy/macmini/macmini.sh stop --force`
`.worktrees/macmini/deploy/macmini/macmini.sh restart`
Check the release name says 0.10.7a2.

## 0.10.6a4: global Tempo, Key and Scale (not tested on the mini)
1. System page: Tempo, Key and Scale sliders sit with the input settings. Set Tempo 100, Key D. Pass: [ ]
2. Open MYCELIUM, ORBITAL and RESONANCE in turn (and with two playing together): each Controls page shows the same Tempo, Key and Scale, and the notes are in that key. Change the key on one: the others change too, including one playing in the background. Pass: [ ]
3. MYCELIUM with a Pulse organism: changing Tempo changes the pulse speed. SEDIMENT and ORBITAL Quantise follow it. Pass: [ ]
4. Instruments page knobs, strip 2: Tempo, Key, Scale turn the same global values. Track left/right Tempo buttons (SEDIMENT, ORBITAL, RESONANCE) still step it. Pass: [ ]
5. Presets: load a preset on each instrument. Tempo, Key and Scale do not change. Pass: [ ]
6. Scenes: save a scene at one tempo and key, change them, recall the scene. They come back (they jump). A scene saved earlier leaves them alone. Pass: [ ]
Deploy, stop, restart:
`cd ~/Biome`
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-aolxea`
`.worktrees/macmini/deploy/macmini/macmini.sh stop --force`
`.worktrees/macmini/deploy/macmini/macmini.sh restart`
Check the release name says 0.10.6a4. Rollback: deploy origin/main (0.10.5a2) or the a3 commit.

## 0.10.6a3: Tempo, Key and Scale on the Instruments page (not tested on the mini)
1. Play two instruments that have a key (for example MYCELIUM front, ORBITAL in the background). Open the Instruments page. Strip 2 top knob: Tempo, middle: Key, bottom: Scale. Turn each; the log says what changed and in which instruments, and both instruments follow. Pass: [ ]
2. SEDIMENT or PRISM playing with MYCELIUM: the Tempo knob moves both; Key and Scale move only MYCELIUM. Pass: [ ]
3. An instrument that is not playing keeps its own values. Pass: [ ]
Deploy, stop, restart:
`cd ~/Biome`
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-aolxea`
`.worktrees/macmini/deploy/macmini/macmini.sh stop --force`
`.worktrees/macmini/deploy/macmini/macmini.sh restart`
Check the release name says 0.10.6a3.

## 0.10.6a2: three fixes after the sparse layout (not tested on the mini)
1. PRISM: strip 6 middle knob is Delay feedback, bottom Delay time; strip 7 bottom Reverb size. Pass: [ ]
2. Open the Instruments (mixer) page on the Launchpad. Faders 1-8 still set each instrument's level. Turn: strip 1 top (Input gain), strip 1 middle (Dry monitoring), strip 8 top (Master volume), middle (Background level), bottom (Swap fade), strip 6 and 7 effect knobs. They change the global setting, nothing in the last instrument moves, and the other knobs are dark and do nothing. Close the page: the knobs are the instrument's again. Pass: [ ]  Notes: ____
3. PRISM, Launchpad Pro: Fixed Length alone switches the Instrument source only; Shift + Fixed Length switches Line in only (headphones). Pass: [ ]
4. Say which other settings you would like on the mixer page knobs.
Deploy, stop, restart:
`cd ~/Biome`
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-aolxea`
`.worktrees/macmini/deploy/macmini/macmini.sh stop --force`
`.worktrees/macmini/deploy/macmini/macmini.sh restart`
Check the release name says 0.10.6a2.

## 0.10.6a1: sparse Launch Control layout (not tested on the mini)
Cheat sheets to print: /mnt/project-files/lcxl/lcxl-cheat-sheets.md. Cloud tests check the mapping files and the PRISM pair faders only; whether the knobs, faders, lights and soft takeover feel right on your unit is not tested.
1. Every instrument: faders 6 and 7 are delay and reverb sends, fader 8 is master. Bottom knobs of strips 6 and 7 are Delay time and Reverb size. Pass: [ ]  Notes: ____
2. Every instrument: the bottom knobs of strips 1-5 are dark and do nothing; pressing Shift on the Launch Control changes nothing about what the knobs do. Pass: [ ]
3. MYCELIUM: strips 1-5 top and middle knobs move the voice; strip 8 is Growth, Warmth, Movement; upper buttons 1-5 fade a species; track left/right change scale. Pass: [ ]
4. SEDIMENT: strips 1-4 Speed and Scatter, strip 5 Erosion (fader 5 fossil level), strip 8 Memory length, Saturation, Drift; upper 1-4 mute layers. Loop edits are on the Launchpad Pro only (Shift + arrows). Pass: [ ]
5. ORBITAL: strips 1-4 Mass and Energy, strip 5 Gravity and Attraction (fader 5 collision level), strip 8 Sim speed, Activity, Friction. Pass: [ ]
6. RESONANCE: top row Tension, Damping, Brightness, Excitation, Coupling; middle row Movement, Ring, Energy transfer, Modulation, Harmonicity; strip 8 Energy, Random variation, Development. Pass: [ ]
7. PRISM: top knobs 1-8 band intensity; faders 1-4 turn band pairs down (80% is full, above that no louder), fader 5 Source level; middle knobs 6 and 7 Delay time and Reverb size. Pass: [ ]
8. Mute on lower 8 still mutes and lights; page up/down still change presets. Pass: [ ]
9. Tell me what you reach for and cannot find, and which knob feels unused.
Deploy, stop, restart:
`cd ~/Biome`
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-aolxea`
`.worktrees/macmini/deploy/macmini/macmini.sh stop --force`
`.worktrees/macmini/deploy/macmini/macmini.sh restart`
Check the release name says 0.10.6a1. Rollback: deploy origin/main (0.10.5a2).

## 0.10.5a2: lighter MYCELIUM synths (not tested on the mini)
Same sounds as 0.10.5a1, less DSP. Drone, Mist and Bloom use a plain voice while Warmth and the Layers are all 0, a warm voice while only Warmth is up, and the full voice while any Layer is up.
1. With Warmth 0 and the Layers 0, MYCELIUM should sound like 0.10.4a2 before Warmth. Turn Warmth up and then Hum up slowly: each step should swap smoothly (about a second of crossfade) with no click or gap. Listen for any dip in sound at the swap.
2. DSP: the same five-instrument scene and scene recalls you used last time. Compare the System page DSP percentages and the diagnostics file (peaks over 100%) with Warmth at your usual amount and Layers at 0, and then with a Layer on.
3. The listening test for 0.10.5a1 below still applies.
Deploy, stop, restart:
`cd ~/Biome`
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/mycelium-hum-stage2-0001`
`.worktrees/macmini/deploy/macmini/macmini.sh stop --force`
`.worktrees/macmini/deploy/macmini/macmini.sh restart`
Check the release name says 0.10.5a2.

## 0.10.5a1: MYCELIUM Hum, Mist body, Haze, Grit (tested by Roy: sounds great; DSP concern fixed in a2)
New **Layers** tab (after Sound) on the MYCELIUM Controls page. All four start at 0, which should sound exactly like 0.10.4a2.
1. With Warmth at your usual amount and 8 to 12 organisms, raise **Hum** slowly to about 0.3 to 0.6. Listen for a fuller, softer floor that surrounds you without getting muddy. Hum is quiet by design, so try 1.0 too.
2. Plant a few Mist organisms and raise **Mist body**: a soft cloud, or too busy? Then **Haze** (softer top) and **Grit** (a little dust).
3. Listen for any shrill moment, any whine, anything that jumps.
4. DSP: the System page percentage in a MYCELIUM and PRISM scene with these at 0 and then at 0.6. Above 50% new organisms should simply get no extra layers.
Not tested: how it sounds, and DSP on the mini. Only an offline render check was possible in the cloud.
Deploy, stop, restart:
`cd ~/Biome`
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/mycelium-hum-stage2-0001`
`.worktrees/macmini/deploy/macmini/macmini.sh stop --force`
`.worktrees/macmini/deploy/macmini/macmini.sh restart`
Check the release name says 0.10.5a1.

## 0.10.4a2: MYCELIUM Warmth, with the silent-MYCELIUM fix (not tested on the mini)
0.10.4a1 made MYCELIUM silent (fixed here). First check: MYCELIUM makes sound and the diagnostics report shows no KeyError 'warm'. Then the Warmth test below.
Warmth is on the MYCELIUM Controls page, Sound tab. It starts at 0, which should sound exactly like before.
1. Plant a Bloom (dense Chord up), a Drone (Shimmer up) and a Mist (Focus and Air up) on a few high pads. Slowly turn Warmth from 0 to 1 over about 5 seconds. Listen for: any shrill moment, any whine, anything that jumps. It should glide, getting rounder and darker, not duller and dead.
2. Try 0.5 as well, and tell me which amount you like.
3. Check Warmth 0 against your memory of the old sound.
4. DSP: the System page percentage in a MYCELIUM and PRISM scene, at Warmth 0 and at 1.
Not tested: how it sounds, and DSP on the mini. Only an offline render check was possible in the cloud.
Deploy, stop, restart:
`cd ~/Biome`
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-pxexdn`
`.worktrees/macmini/deploy/macmini/macmini.sh stop --force`
`.worktrees/macmini/deploy/macmini/macmini.sh restart`
Check the release name says 0.10.4a2.

## 0.10.3a12: Latch starts on (not tested on the mini)
Start SEDIMENT: pads keep playing after release. Press Duplicate (Latch): it turns off and pads stop on release.

## 0.10.3a11: scene recall of held loops when SEDIMENT is an extra (not tested on the mini)

As 0.10.3a10 below. Whichever role SEDIMENT has (front, background or one of the extras), a scene saved with a held loop should bring the loop back playing, with "Scenes keep what's alive" on. Check the log after saving and after recalling (`macmini.sh logs`): save should say "Scene saves SEDIMENT: layer 1 on fossil 1", recall "Scene recall: layer 1 plays fossil 1 again". If it still fails, send me those log lines.
Deploy, stop, restart:
`cd ~/Biome`
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/sediment-loops-s4-17976214675026`
`.worktrees/macmini/deploy/macmini/macmini.sh stop --force`
`.worktrees/macmini/deploy/macmini/macmini.sh restart`

## 0.10.3a10: scene recall of fossils and held loops (not tested on the mini)

Repeat step 4 of 0.10.3a9: hold a loop (Shift + OK) and play a fossil on a second layer. **Wait about 10 seconds** (the fossil is being saved to the sample library) and watch the log for "still being saved": if it appears, wait and save the scene again. System page: "Scenes keep what's alive" on. Save the scene (Shift + a right-hand scene button), stop everything, recall it: the fossils should be on their buttons **and sound**, and the layers should be playing again. Do it a few times, and also after switching to another instrument and back to SEDIMENT.
Deploy, stop, restart:
`cd ~/Biome`
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/sediment-loops-s4-17976214675026`
`.worktrees/macmini/deploy/macmini/macmini.sh stop --force`
`.worktrees/macmini/deploy/macmini/macmini.sh restart`

## 0.10.3a9: fossils loop; loops in presets and scenes (not tested on the mini)

1. Make a loop, then **Shift + OK** to hold it. A gold fossil button lights. Press Latch off or use Clear to stop the layer, then press the gold fossil button: it should replay the **loop** (not the longer copy), with its seam crossfaded.
2. With the fossil playing, hold Shift and press the **left/right/up/down arrows** to reshape it, then **Shift + OK**: the log says "Fossil 1 will replay this loop". Stop it and press its gold button again: it should play the reshaped loop.
3. Save a preset (Presets page) with those fossils. Change something, then recall the preset: the fossils should replay the same loops.
4. Scene: play a held loop and a fossil on two layers, set the System page's "Scenes keep what's alive" on, and save a scene (Shift + a right-hand scene button). Stop everything, then recall it: the two layers should come back with the same loops and way of moving. (Loops over the live memory do not come back: Hold them first.)
5. Listen for any click or jump when layers come back, and check the DSP in the diagnostics report after scene recalls.
Deploy, stop, restart:
`cd ~/Biome`
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/sediment-loops-s4-17976214675026`
`.worktrees/macmini/deploy/macmini/macmini.sh stop --force`
`.worktrees/macmini/deploy/macmini/macmini.sh restart`

## 0.10.3a8: Morph (not tested on the mini)

1. Make a loop on layer 1 and let it play (Latch on). Hold **Shift** and press **Latch** (left column): the Latch button pulses white and the log says "Morph armed".
2. Press a single pad in another row that has sound. The old loop should fade out and the new moment fade in together over about 3 seconds, on the same layer colour, and stay after you let go.
3. Controls > Loops > **Morph time**: try 1 and 5 seconds. Try morphing a held loop (Shift + OK first) and a fossil.
4. Press Shift + Latch twice to cancel. Latch on its own still works as before.
5. Listen for a click, a dip in level during the morph, or anything shrill. DSP: `ssh biome-mini cat ~/BIOME/logs/diagnostics.txt`.
Deploy, stop, restart (new branch):
`cd ~/Biome`
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/sediment-loops-s4-17976214675026`
`.worktrees/macmini/deploy/macmini/macmini.sh stop --force`
`.worktrees/macmini/deploy/macmini/macmini.sh restart`

## 0.10.3a7: moving loops (not tested on the mini)

1. Make a loop (Latch on, hold a pad, tap another in the same row). Hold **Shift** and press **Reverse** (the left-column button): the log says "Layer 1 moves ping-pong". It should now run to the end and back with no seam. Press again for **wander** (the position drifts slowly about the loop), and again for forward.
2. **Loop speed** (Controls > Loops): turn it down to 0.1 or lower. The same sound should crawl and smear into a drone while the pitch stays. Back to 1 is the old speed. Listen for anything shrill or thin at slow speeds; if so, turn the layer's Tone down.
3. **Loop drift** (Controls > Loops): turn it up slowly with a held loop. The loop should slowly evolve, a cycle of tens of seconds, never jump.
4. Try the combination: wander, loop speed 0.2, drift 0.5, crossfade 0.3 on a held loop (Shift + OK) and leave it for a few minutes.
5. Listen for any shrill moment, whine, click or jump, and check the DSP: `ssh biome-mini cat ~/BIOME/logs/diagnostics.txt` with four layers moving.
Deploy, stop, restart (new branch name):
`cd ~/Biome`
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/sediment-loops-s3-179760403320085`
`.worktrees/macmini/deploy/macmini/macmini.sh stop --force`
`.worktrees/macmini/deploy/macmini/macmini.sh restart`

## 0.10.3a6: seamless loops, musical lengths, Half/Double, Snap (not tested on the mini)

1. Make a loop (Latch on, hold a pad, tap another in the same row). On Controls > Memory set **Loop crossfade** to 0 (old hard seam), then to 0.2 and 0.5. Listen at the point where the loop wraps: it should get smoother, with no bump or tick, at the cost of a slightly blurred seam. Try it with something rhythmic and with a held note.
2. **Loop length** (left column, Fixed Length): each press steps free, 1, 2, 4, 8, 1/2, 1/4 beat at the Tempo. Set the Tempo to a beat you can tap along to and check the loops are in time.
3. **Half / Double:** hold Shift and press Fixed Length (half) or Play (double). It acts on the loop chosen with Shift + Clear and glides, no click.
4. **Snap to tempo** (Controls > Memory, Snap to tempo On): Shift + arrows now move a quarter beat per press and lengths land on the grid.
5. **Hold this loop** (Shift + OK), then listen to the held loop's seam with the crossfade up. The copy is a little longer than before (lead-in).
6. Listen for anything shrill, any whine, click or jump. DSP: `ssh biome-mini cat ~/BIOME/logs/diagnostics.txt` with four layers looping.
Deploy, stop, restart:
`cd ~/Biome`
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-2b3zst`
`.worktrees/macmini/deploy/macmini/macmini.sh stop --force`
`.worktrees/macmini/deploy/macmini/macmini.sh restart`

## 0.10.3a5: choose which loop to edit (not tested on the mini)

Latch on, make two or three loops in different rows. Hold Shift and press Clear: the log says which layer is now edited and that loop's pads brighten while the others dim. Shift + arrows then edit that one. Press Shift + Clear again for the next.
Deploy:
`cd ~/Biome`
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-2b3zst`
`.worktrees/macmini/deploy/macmini/macmini.sh stop --force`
`.worktrees/macmini/deploy/macmini/macmini.sh restart`

## 0.10.3a4: Shift + arrows, with log lines saying what happened (not tested on the mini)

Turn **Latch (Duplicate)** on first, make a loop, then hold **Shift** and press the arrows. Then run `.worktrees/macmini/deploy/macmini/macmini.sh logs` and send the last lines containing "Shift".
Deploy:
`cd ~/Biome`
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-2b3zst`
`.worktrees/macmini/deploy/macmini/macmini.sh stop --force`
`.worktrees/macmini/deploy/macmini/macmini.sh restart`

## 0.10.3a3: SEDIMENT loop editing with Shift + arrows (not tested on the mini)

See the posted guide: make a loop (Duplicate on, hold a pad, tap another in the same row); the whole stretch lights (start full colour, end paler, between dim) and drifts down as one. Hold Shift: left/right arrow = start earlier/later, up/down = longer/shorter, OK = Hold this loop.
Get it running (the mini kept the old release last time):
`cd ~/Biome`
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-2b3zst`
`.worktrees/macmini/deploy/macmini/macmini.sh stop --force`
`.worktrees/macmini/deploy/macmini/macmini.sh restart`
It must say "release ...v0.10.3a3-..." when it starts.

## 0.10.3a2: SEDIMENT loop editing on the Launchpad Pro, left column (replaced by a3)

Hold Shift (top-left corner) and use the left column: Clear = Hold this loop, Latch = start earlier, Reverse = start later, Loop length = end earlier, Hold still = end later. Shift tapped alone while a layer plays still keeps it as a fossil, now on release. Otherwise as 0.10.3a1 below (the Launch Control buttons still work).
Deploy:
`cd ~/Biome`
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-2b3zst`
`.worktrees/macmini/deploy/macmini/macmini.sh restart`

## 0.10.3a1: SEDIMENT loop handles and Hold this loop (not tested on the mini; Roy's listening test)

1. Record some sound for a minute or so. Hold one pad and press another in the same row: a loop. On the Launch Control press upper 5 (start earlier) and lower 5 (start later) a few times, and upper 6 / lower 6 for the end. Listen: each press should glide in over about a second, never click, jump or squeak. Hold Shift on the Launch Control for finer steps. Try to make the loop very short: it stops at 0.25 s.
2. Hold this loop: while a loop plays, press upper 7 on the Launch Control (on the Launchpad Pro, see 0.10.3a2). Let go of the pad: the loop keeps playing. Wait two minutes; it should not change or vanish as the memory moves on. A gold fossil button lights and pulses in the layer's colour. Nudge the handles inside the held loop.
3. Listen for: any shrill moment, whine, click, or anything that jumps. Also play with all four layers looping, and recall a scene with SEDIMENT: read the DSP peaks in `ssh biome-mini cat ~/BIOME/logs/diagnostics.txt`.
4. Tell me if the Launch Control buttons feel like the right place, or if you would rather have the Launchpad pads for editing.
Deploy:
`cd ~/Biome`
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-2b3zst`
`.worktrees/macmini/deploy/macmini/macmini.sh restart`

## 0.10.2a3: PRISM Lens amount, Instrument heard direct, Soft lens (not tested on the mini)

1. Lens amount (Controls > Operations): with several bands on Smear, Stretch, Freeze, move it from 1 down to 0: the effects fade away together to the plain sound, and back, smoothly.
2. Instrument heard direct (Controls > Source), with PRISM in front of another instrument (Instrument source on, Blend): at 1 you hear both as before; move down and the instrument's own sound fades while PRISM's version stays; 0 sounds like Replace.
3. Preset Soft lens: a gentle, airy change to a sound.
Deploy:
`cd ~/Biome`
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-6e8nf0`
`.worktrees/macmini/deploy/macmini/macmini.sh restart`

## 0.10.2a2: PRISM Freeze cap and gentler blends (not tested on the mini)

1. Dropouts: the scene where a1 gave 101-112% peaks (five instruments, PRISM in front, all eight bands on Freeze). Read the DSP peaks in `ssh biome-mini cat ~/BIOME/logs/diagnostics.txt`. Bands 5-8 frozen after the first four now use a lighter, slightly less wide Freeze.
2. Gentle blends: on a band with Smear, then Stretch, then Scatter, turn its top knob slowly from 0 up. At the bottom you should hear almost only the band itself, the effect growing smoothly and never jumping. Press a pad very softly: a light touch only.
3. Blend time: Controls > Operations > Blend time at 0.5 and 8 s; change a band's operation and listen to the cross-dissolve. Blend: Classic is the old behaviour (try it against Gentle). Presets: Frozen halo and Clean split are Classic, Warm halo Gentle.
Deploy:
`cd ~/Biome`
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-6e8nf0`
`.worktrees/macmini/deploy/macmini/macmini.sh restart`

## 0.10.2a1: PRISM smooth Freeze (not tested on the mini; Roy's listening test)

1. Use PRISM with a sound you know (Pluck rain or a held instrument behind it). Freeze a low band (Freeze pad, press firmly). Listen: the freeze arrives slowly (a second or so, then about three seconds), is warm and wide, moves very gently, and has no whine. Press Original: it fades back slowly.
2. Freeze the upper bands (6, 7, 8). Listen for any shrill moment: the top should be soft, never a whistle.
3. System > Controls > Operations: Freeze: Classic switches to the old sound; Freeze time changes the fade (try 0.5 and 8). Presets: Frozen halo (classic) against Warm halo (smooth).
4. Watch DSP on the System page with several bands frozen (smooth Freeze costs a little per frozen band, nothing otherwise) and listen for anything that jumps or steps.
Deploy:
`.worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-6e8nf0`
then, on its own line:
`.worktrees/macmini/deploy/macmini/macmini.sh restart`

## 0.10.1a28: scene recall start order (not tested on the mini)
- Recall your busiest scenes several times, then read the diagnostics report and `macmini.sh logs 300` ("Start order:" lines). Compare peaks with the a27 numbers.

## 0.10.1a25: line in rate (not tested on the mini)
- Switch PRISM Line in on right after a restart; `macmini.sh logs 300` should show a "Line in on:" line with both rates. Say whether it was distorted.

## 0.10.1a22: clearing scenes (not tested on the mini)
- Launchpad Pro: hold Clear (left_3), tap a saved scene button (right_1-6): the log asks, tap again to clear. Tap Clear alone on ORBITAL/PRISM: it should still work (now on release). iPad: Scenes view, pick a slot, Clear, tap again.

## 0.10.1a21: USB start (not tested on the mini)
- Deploy and restart; with the UMC22 set as Sound in and out, look in `macmini.sh logs 300` for "opening it directly". Failed starts now show "scsynth said:" lines and "Started as:". No more repeated reopens every 30 s.

## 0.10.1a20: flapping devices, reopens in the report

Start BIOME as usual and read `ssh biome-mini cat ~/BIOME/logs/diagnostics.txt` after the first minutes: the "Audio reopens" list shows each reopen with its reason, and the line above it shows the buffer and devices. If the USB card keeps changing, after three reopens in 3 minutes the log says BIOME leaves it alone; tap Reopen audio when it is steady. Cloud: a test that flaps a fake device five times (three reopens, then none).

## 0.10.1a19: Restart BIOME button

System page: tap "Restart BIOME" once (it asks "Tap again to restart BIOME"), wait more than four seconds and it goes back to normal; tap twice quickly and BIOME quits, then starts again by itself in about ten seconds, with scenes and settings as they were. Check `macmini.sh status` shows a new PID and the same release. Cloud: unit test with a fake launcher; the real relaunch is only tested on the mini.

## 0.10.1a18: lighter big recalls, audio buffer

1. Recall a scene with five instruments including PRISM, from another five-instrument scene. The log says "A big scene ... the old sound leaves first". Listen: the change is less of a smooth crossfade (the old sound leaves within about a second), and the report's peaks (`ssh biome-mini cat ~/BIOME/logs/diagnostics.txt`) should stay under 100%.
2. System > Advanced settings > Audio buffer: tap to 512 (the sound reopens). Repeat the same recalls and listen for cut-outs, and for any delay on the pads. Tell me which buffer you want as the default.
3. The Launch Control's previous/next scene buttons are gone (buttons 1-4 act as mutes only).

## 0.10.1a17: Reopen audio at the top of the System page

Open System: the first button is "Sound stopped? Reopen audio". Tap it with something playing: the top bar shows Audio restarting, then everything sounds again.

## 0.10.1a16: panic reopen

With several instruments and a scene playing: hold All off (right-hand column, second from the bottom on the Pro; the X's scene_7) for two seconds. The log says "All off held: reopening the sound." and "Reopening the sound (panic button).", the top bar shows Audio restarting, and every instrument (including the third to fifth) should sound again within a couple of seconds, with the mixer levels as they were. On the iPad: hold the button under the message line for two seconds. Hard to test the real failure: try unplugging the USB interface for a few seconds, plug it back, then use it. Cloud: unit tests only.

## 0.10.1a15: scene recalls wait for the fade

Recall a scene, then tap another straight away: the log says "Scene change in progress: scene N follows when it ends", and the second scene starts once the first fade has finished (about the Swap fade). Tap two others quickly: only the last one is played. Listen for the old "no lane is free" fade-out-then-in no longer appearing between quick recalls. Cloud: a control-thread test and a 2-minute scene soak.

## 0.10.1a14: USB start-up tries

Start BIOME with the UMC22 (or USB codec) chosen as before, ideally just after plugging it in or waking the mini. If it is slow to wake, the top bar should say "Audio starting: waiting for USB Audio CODEC (try 2 of 3)" instead of leaving you to click through the choices. If it still does not start it falls back to the Mac's setting, and about 30 s later moves back to the USB interface by itself. Levels: SEDIMENT, ORBITAL and RESONANCE trims are unchanged; please judge them by ear with the mixer (CHANGELOG says why). Cloud: tests with a fake device that wakes on the third try.

## 0.10.1a13: System page tidy

Open the System page. You should see Sound out and in, the four sliders, Scenes keep what's alive, then Screen and Reopen audio side by side, then "Advanced settings: hidden". Tap Screen: it steps picture 30, picture 15, bars only (try each on the play screen). Tap Advanced: the line-in mode, the Phone and iPad page switch and access code, and (on the mini) the update buttons appear. The access-code and updater behaviour are unchanged, just behind that button. Cloud: tests and a screenshot at 800x480; not looked at on the mini.

## 0.10.1a12: scenes on the Launch Control

With two or more scenes saved: the Launch Control's Mute-select (`mute_select`) and Solo-arm (`solo_arm`) buttons step to the next and the previous saved scene. If nothing happens, the button numbers need confirming with the MIDI monitor (65 and 66 are from the manual). Cloud: unit test only. The Launchpad X is not changed (no spare button; see CHANGELOG).

## 0.10.1a11: PRISM Hear on the Launchpad

With PRISM and one or two other instruments playing, open the Instruments page. Hold Shift and tap the top pad (the front-selector row) of, say, MYCELIUM's column: the pad turns violet or loses the violet, and PRISM stops or starts hearing that instrument (the log says so). Without Shift the same pad still brings MYCELIUM to the front. Cloud: unit test with the pads; not tried on a Launchpad.

## 0.10.1a10: the report refreshes and says what it saw

Roy: after deploy and restart, run a few scene recalls for a minute or two, then `ssh biome-mini cat ~/BIOME/logs/diagnostics.txt`. The third line starts "Running ..." and gives uptime, scene recalls, DSP readings with the latest time, highest average and peak. "written" moves on every 30 s. Cloud: 1005 tests. Not checked on the mini.

## 0.10.1a5: instrument selector on the iPad

Cloud: 997 tests (a web test starts and stops an instrument through the page's command and refuses unknown ids); the page was loaded in a headless browser at iPad size, the tiles appear and a tap starts the instrument. Not tried on a real iPad. Screenshot: /mnt/project-files/milestone-0.10.1a5/ipad-instruments.png.

1. On the iPad, open the page, sign in with the access code, and tap the instrument's name at the top: the Instruments view opens.
2. Tap an instrument tile that is not playing: it starts and comes to the front; tap it again: it stops. Playing tiles are lit; the front one is bold.
3. Start instruments until the computer is busy: a start above the DSP limit is refused with a message at the bottom of the page, as on the Mac.
4. The level slider, M, S, F and x rows below still work.

## 0.10.1a4: the Coupling error is fixed; diagnostics

Cloud: 995 tests, including a RESONANCE-behind-ORBITAL test that failed before the fix with the same KeyError, and tests of the recorder and its report file. Not a hearing test.

1. Run your heavy scene (with RESONANCE in it, front or behind). The "internal errors" count on the System page should stay at 0.
2. The System page now has a "Problems seen" line if anything goes wrong (errors grouped with a count, and "DSP over 100%: n times, worst x%"), and "Full report:" with the path of diagnostics.txt. If anything shows there, please photograph the System page, or send the file (on the mini, Library/Application Support/BIOME/diagnostics.txt), or send `macmini.sh logs 200`: the log has one line for each new kind of problem.
3. DSP peaks over 100% are recorded with what was playing at the time. Tell me if you hear crackle but nothing is listed: then the cause is not the load.

## 0.10.1a3: PRISM's idle bands are paused; the latest internal error is shown

Cloud: 989 tests; real-server test of every operation through the band synths (all heard, under the limiter ceiling); PRISM 8 and 6 minute soaks with the mixer and scenes, no errors, no leftover synths. Not a hearing test.

1. Run your heavy scene again (PRISM, RESONANCE, MYCELIUM, ORBITAL). Please read the DSP on the System page with PRISM's bands all on Original, and again with a few bands on operations. It was 67% average with a 128% peak before.
2. Press an operation on a band that has been on Original for a while: it should come in about half a second after the press (a short delay is expected); pressing another operation on a band that is already working should be immediate, as before.
3. Put a band back on Original: the operation fades out as before.
4. Listen for clicks or level steps when a band wakes or goes back to sleep (it goes back to sleep 1.5 s after Original).
5. If "internal errors" is not 0 on the System page, it now says what the latest one was and where. Please photograph it, or send `macmini.sh logs 200`.

## 0.10.1a2: RESONANCE starts in Rhythm mode; sound device watchdog

Cloud: 985 tests pass, including a fake Mac whose USB device vanishes and returns, changes rate, and a one-tap reopen. Real USB behaviour is not tested in the cloud.

1. Choose RESONANCE: it starts in Rhythm mode (kit colours, Coupling 0). Switch Rhythm off: the sculpture and Coupling come back. The sculpture presets (Glass garden and others) still open as the sculpture; Kit tight and Kit developing as the kit.
2. System page: "Reopen audio" sits beside the line-in mode button. Tap it: sound stops for a moment and comes back on the same devices.
3. With the USB interface chosen on Sound in/out, pull its USB lead: within a couple of seconds the top bar says "Audio: device missing" with a "Reopen audio" button, and the System page shows a WARNING. Plug it back: the sound reopens by itself. Please tell me if it does not, or if it reopens when nothing changed.
4. If the sound goes quiet again with no warning, tap Reopen audio and send me the log (`macmini.sh logs 150`).

## 0.10.1a1: top bar at 800x480

Cloud: the top-bar test passes at 1340x735 and 800x480 with a background instrument (needed 820 px before, 739 now of 768). Not a hearing test and not seen on Roy's screens.

1. Open BIOME in a window 800 wide (or the small screen) with a background instrument running: the lights should not overlap; the controllers say LC and LP.
2. On the mini's big window the lights still say Control and Launchpad.

## 0.10.0 final (same code as 0.10.0a12)

System should say 0.10.0. Roy approved 0.10.0a12 on the mini on 2026-12-14: five instruments at once, the Launchpad mixer, a single input on both sides, the DSP budget, scenes that remember extras and the mixer, and scene changes that crossfade. Checks to repeat after a deploy:
1. Instruments page: tap pads to start and stop instruments; the load in the heading stays under about 60%. Level bars, solo, mute.
2. Save a scene with five instruments (Shift + scene button), change the rig, recall it: all five come back, MYCELIUM with its organisms (needs "Scenes keep what's alive" on), SEDIMENT with its held samples, and it still samples.
3. Recall between two five-instrument scenes with a long Swap fade: the sound crossfades; the System log shows a "Recall path" line for each recall and "Not blending: why" if it could not bleed.
4. A single source in one input of an interface plays on both sides (System page input mode: automatic).
Known: during a scene change at DSP peaks (up to about 60%) one MYCELIUM voice is usually lost for a short time; it returns by itself. Roy accepted this given the computer's limits.


## 0.10.0a6: scenes and the mixer

System should say 0.10.0a6. Start four or five instruments, set the mixer (levels, a mute), save a scene (Shift + scene button). Change the rig (stop some, move levels), then recall the scene: the missing instruments should fade in over the Swap fade and the levels and mutes glide back. A scene saved with only two instruments should stop the extra ones. Old scenes should still work (without extras).

## 0.10.0a5: DSP budget

System should say 0.10.0a5. Instruments page: the heading shows how many instruments play and the computer load. Start instruments one by one and watch the load; at the limit (60%) the next one should be refused with a message instead of glitching. If five fit comfortably (about 26% for you), nothing should change. Tell me if 60% is too low or too high on the mini.

## 0.10.0a4: selector row

System should say 0.10.0a4. Instruments page: the top Launchpad row now selects which playing instrument is in front (white = in front). Bottom row still starts and stops instruments.

## 0.10.0a3: a single input on both sides

System should say 0.10.0a3. With one source in one UMC22 input, the line in (PRISM, SEDIMENT, the meters) should now be on both sides without touching anything (System page button "Line in: automatic ..."). If it behaves oddly, press that button to choose input 1 or input 2 on both sides, or stereo.

## 0.10.0a2: Launchpad mixer, toggle instruments, level trim

System should say 0.10.0a2.
1. Instruments page (Launchpad): the instruments are on the bottom row now. Tap one that is not playing: it starts and the others keep playing. Tap a playing one: it stops. No Shift needed. Shift + a playing one's pad brings it to the front.
2. Above the instruments: red = mute, four green rows = level (tap a row for that level; the same row again goes down a step; the lowest row again = off), top yellow row = solo. Bars show each instrument's level.
3. Balance: with MYCELIUM, SEDIMENT, ORBITAL and RESONANCE playing together, is SEDIMENT now level with the others? (+4 dB SEDIMENT, +1.5 ORBITAL/RESONANCE were guesses.) Tell me which way to move them.
4. Line in on in PRISM: if the input touches full scale you now get a message in the log. Keep the input meter peaks below the top.

## 0.10.0a1: the mixer and PRISM's instrument ticks (overnight build)

System should say 0.10.0a1.
1. Instruments page: with MYCELIUM playing, hold Shift and tap SEDIMENT, then Shift + ORBITAL, Shift + RESONANCE, Shift + PRISM. All five should sound (watch DSP; a sixth, or too much DSP, is refused with a message).
2. Launchpad Instruments page: the rows below the instrument pads: first row mutes, second row solos, in each instrument's column. Red = muted, yellow = solo.
3. Launch Control on the Instruments page: faders 1-6 set the level of the instrument in that column (move a fader to its level first: soft takeover), upper buttons mute, lower buttons solo.
4. Screen: tiles of playing instruments show a level bar, M, S, and x (stops a background one). iPad: Mixer view.
5. PRISM in front with the others behind: Controls page has Hear ... switches; untick MYCELIUM and PRISM should stop splitting it. Replace should mute only the instruments it hears.
6. PRISM starts with Sound off and Instrument on; Line in off. If it starts alone, the log tells you to start another instrument.
7. Clear then an instrument's pad stops it; stopping the background one promotes the next.
.md: BIOME testing procedures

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

Tests against a real `scsynth` (skipped by default):

```
BIOME_SCSYNTH_TESTS=1 .venv/bin/python -m unittest discover -s tests
```

On a Mac this plays a test tone at the current device, so turn monitoring down first.
On Linux it needs a JACK server (in the cloud: `jackd -d dummy -r 48000 -p 256`).

## Stage 1 release candidate checklist (1E)

This checklist decides whether Stage 1 (the shared framework) is finished. Part A is
automated and needs no hardware; part B needs Roy, the Mac, the UMC22, headphones and
both controllers. Part A proves nothing about sound, real-time behaviour on the Mac,
MIDI hardware, LEDs or touch. Allow about 45 minutes, plus the 30-minute endurance run.

### A. Automated tests (Claude runs them in the cloud; Roy may on the Mac)

| Command | Covers |
|---------|--------|
| `.venv/bin/python -m unittest discover -s tests` | Everything from Stage 0, plus the instrument contract, placeholders, switching, the Launchpad selector, presets (files, recall, glide), the home screen, presets page, performance screen and System page (headless) |
| `BIOME_SCSYNTH_TESTS=1 .venv/bin/python -m unittest discover -s tests` | The same plus 7 tests against a real audio server, including switching with long notes sounding and the input stage. **Makes sound on a Mac: monitoring right down** |
| `.venv/bin/python scripts/soak_test.py --minutes 30 --window` | Half an hour of simulated playing, switching, preset recalls and screen actions against the real audio server; ends with PASSED or FAILED. **Quiet sound (-30 dB)** |
| `./run_mac.sh --check` | Python, macOS, SuperCollider, libraries, sound files |

### B. Physical tests on the Mac (Roy)

Start with `cd ~/Biome`. Keep the volume low. Tick each line, or say what happened.

**Install and start**
- [ ] `./update_mac.sh` ends with "Setup finished"; `./run_mac.sh --check` ends "Ready".
- [ ] `./run_mac.sh` opens on the test voice; "Audio 48 kHz" green; the picture shows
      the pads. A second `./run_mac.sh` says BIOME is already running.
- [ ] Close the window: controllers return to normal, `pgrep -l scsynth` prints nothing.

**Playing (as in Stage 0)**
- [ ] Pads, velocity, pressure, encoders, faders (soft takeover), mute and all off on
      both controllers; held pads light on the Launchpad and in the picture.

**Instruments**
- [ ] Home screen (tap the instrument name) and the Launchpad selector (leftmost button
      above the grid) both switch; the switch fades without clicks; the placeholders are
      silent and glow in their colour; back to the test voice, the settings are as left.
- [ ] Switch several times quickly, including while holding pads: nothing sticks.

**Presets**
- [ ] Recall each factory preset while holding a pad: it glides, no clicks.
- [ ] Save as new, change, Save, Rename, Duplicate, Delete (two taps), Default settings.
- [ ] Quit and restart: your presets are still there.

**Screen and System page**
- [ ] Controls and Picture swap; the System page diagnostics look sensible (DSP load,
      controllers, memory).
- [ ] Picture off and Screen updates 15: quit and restart, both are remembered. Put them
      back as you like them.

**Input (headphones)**
- [ ] Input gain moves the In meters smoothly; dry monitoring starts "off" and, turned
      up, mixes the input in; mute silences it.

**Connections and errors**
- [ ] Unplug and replug each controller while playing: notes fade, it reconnects, LEDs
      come back (including the selector button).
- [ ] Start with both controllers unplugged: the screen works alone; plug them in.
- [ ] `pkill scsynth` while a note sounds: audio restarts within about 3 seconds with
      master volume, mute, input gain and dry level kept.

**Endurance**
- [ ] 30 minutes: play now and then, switch instruments, recall presets, leave it
      idle for a while. No crackle, the window stays responsive, the DSP figure stays
      about the same; quitting is clean.

Report the results (or just the lines that failed). Stage 1 is complete when part B
passes and Roy approves.

## Milestone 2G follow-up test (Motion and neighbour reactions, 0.2.9)

`cd ~/Biome`, `./update_mac.sh`, `./run_mac.sh`, choose MYCELIUM. Volume low.

- [ ] Plant one Drone and leave it alone. Turn the top knob of strip 1 (Drone motion)
      from zero to full: from a still tone to a clear wobble and slow swell.
- [ ] The same on strip 2 with a Mist (breathing deepens, the hiss sweeps up and down)
      and strip 5 with a Bloom (the chord opens and closes faster and shimmers, moving
      left and right).
- [ ] Plant a Mist right next to a Bloom: a faint line joins them on the screen. Plant
      a few different species side by side and listen: neighbours colour each other a
      little (darker next to Mist, brighter next to Bloom, livelier next to Pluck or
      Pulse). Subtle on purpose: is it too little, too much, or right?

## Milestone 2G test on the Mac (performance layout)

`cd ~/Biome`, `./update_mac.sh`, `./run_mac.sh`, choose MYCELIUM, both controllers
plugged in. Volume low to start.

- [ ] Launch Control knob lights: strips 1-5 green, blue, amber, rose, pale teal (Drone,
      Mist, Pluck, Pulse, Bloom, as on the Launchpad); strips 6-8 earth-brown, except
      bottom 7 rose (Pulse tempo) and bottom 8 white (key). Are the colours clear?
- [ ] Upper buttons 1-5 (under the faders): press one while its species sounds, it
      fades out over about 4 seconds (no click), the button dims and the organisms
      look faded on the screen but keep living; press again, it fades back in.
- [ ] Lower buttons 1-5: each press grows a new seedling of that species next to its
      strongest organism (or a new one somewhere, if there is none); the button
      flashes. Does this feel useful in performance?
- [ ] On a species strip: top knob activity (Drone, Mist, Bloom move faster or slower;
      Pluck fires more or less often; Pulse gets more chaotic), middle knob tone
      (darker to brighter), bottom knob octave (down two to up two), fader level.
- [ ] Strips 6-8: growth, spread, lifespan; population, mutation, harmony; resources,
      Pulse tempo, key. Fader 6 delay, fader 7 reverb, fader 8 master.
- [ ] Play button: the field pauses (nothing grows or dies, "Paused" on screen, sound
      goes on); press again to resume. Track arrows: previous and next scale. Page
      arrows: previous and next preset (also on the test voice).
- [ ] Under strip 6: the upper button fades the whole field out and back in; the
      lower one removes the weakest organism.
- [ ] Launchpad Pro: the row directly under the grid fades each species, the outer
      bottom row seeds it, lit in the species colours.
- [ ] Leave the field alone for 20 minutes or more: when it gets sparse, seedlings
      sometimes sprout where organisms died, so it does not simply die out.
- [ ] Stay on the picture and move any knob or fader: its name and value appear over
      the field in its colour, the organisms it affects are ringed, and it fades
      after a couple of seconds. A fader far from its value says "move to take over".
- [ ] Controls page: scrolls, controls grouped by species.
- [ ] Load a preset you saved before this update: it loads, the new controls at their
      middle settings.
- [ ] Your impression: is the layout easy to follow in performance? Anything to move?

## SEDIMENT SD-A: the memory (0.5.0a1)

Deploy (or use the System page's Update), headphones on, something going into the line
input (the UMC22 or the mini's own line in).

1. System page: tap **Sound in** to pick the input you're using (or leave it on the
   Mac's setting). The input meter should move.
2. Choose SEDIMENT. Make a sound: the top-right pad lights at once, and the light moves
   left along the top row, then down a row every 15 seconds.
3. Loud sounds are brighter pads. Bright sounds (hiss, cymbals, high notes) look more
   ochre than low ones (bass, hum). Silence is dark.
4. Turn **Memory in** (strip 8, middle) down to zero: new pads stay dark. Turn it up again.
5. Turn **Memory length** (strip 8, top) down to 30 s: everything moves faster and the
   map covers 30 s.
6. The screen shows the same map, each band labelled ("now to 15 s ago" and so on).
7. Switch to MYCELIUM and back: SEDIMENT starts listening again (a new memory).

## PRISM bleed without a second copy on the Mac mini (0.9.0rc2)

Deploy (each on its own line):

    .worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-k4px0j
    .worktrees/macmini/deploy/macmini/macmini.sh restart
    .worktrees/macmini/deploy/macmini/macmini.sh status

1. "Scenes keep what's alive" on. Save two scenes with PRISM (different operations, amounts, levels) and recall one after the other:
   PRISM should not dip; its settings should move over the Swap fade (operations switch at their moment, amounts and levels
   glide). The DSP should stay near the 18% baseline.
2. A scene where the background instrument changes (PRISM stays in front): the old background fades out while the new one fades in.
3. A scene that swaps PRISM and another instrument between front and background: PRISM keeps playing and changes role.
4. If you still see "Not blending", send me the log line.

## 0.9.0rc3: slow operation changes, save from the pads

1. With a long Swap fade (20 s), recall PRISM scenes that differ in band operations: each band's effect should fade down then the new one fade up across the fade, not switch at the start.
2. Presets page: hold Shift and tap a dark pad: a new preset appears (next free pad, lit). Shift-tap one of yours: it turns red; Shift-tap again within 4 s: replaced. Shift-tap a factory preset: refused with a message.

## 0.9.0rc2: bleed that keeps PRISM, presets on the pads

1. Scenes keep what's alive ON: recall a scene with PRISM to a scene with PRISM: DSP stays near 18-25%, PRISM does not dip, its settings glide over the Swap fade, other instruments crossfade. A refused bleed logs "Not blending: ...".
2. Presets from the pads: open the Presets page (Pro MK3 Sequencer). The pads show the presets (dim colour = factory, blue = yours, white = current). Tap pads: each recalls with a glide. Press Sequencer again: pads play again. Try it in PRISM and one other instrument.

## PRISM PR-F: presets, and the safer bleed on the Mac mini (0.9.0rc1)

Deploy (each on its own line):

    .worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-k4px0j
    .worktrees/macmini/deploy/macmini/macmini.sh restart
    .worktrees/macmini/deploy/macmini/macmini.sh status

1. PRISM, Presets page: eight factory presets (Clean split ... Echo bloom). Recall each; none should switch Line in on.
2. "Scenes keep what's alive" on. Switch between scenes with PRISM in them while the DSP figure is above about 20%:
   the log should say "Not blending: the computer would reach about N%" and use the old fade out then in. With the DSP lower
   it bleeds as before. Watch for the glitch: it should no longer appear.
3. If Scatter dust or Echo bloom push DSP too far, tell me the figure.

## iPad Line in, switches on the mini, and the line-in noise (0.9.0a10)

Deploy (each on its own line):

    .worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-k4px0j
    .worktrees/macmini/deploy/macmini/macmini.sh restart
    .worktrees/macmini/deploy/macmini/macmini.sh status

1. PRISM on the iPad: the Line in chip and the Line in control work; the page's message line shows the feedback warning.
2. Mini Controls pages: every two-choice control is a switch (tap to flip).
3. Line-in noise on the built-in input (all instruments, so not the code): with BIOME stopped, open Audio MIDI Setup or a
   recorder on the same input: still noisy = macOS or the jack. Check System Settings > Sound > Input: which device is
   selected (BIOME follows the Mac's default; a USB or Bluetooth device, an iPad or a display can take the default after a
   restart), its Input volume (turn it down), the Input source if offered, and whether the output into the jack/speakers
   is leaking back (headphone or speaker near the input, or a cable loop; try with the output unplugged). Audio MIDI Setup:
   built-in at 48 kHz. BIOME System page: Input gain at 0 dB and the input meter reading low with no source.

## Scenes blend, labels, iPad zoom on the Mac mini and iPad (0.9.0a9)

Deploy (each on its own line):

    .worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-k4px0j
    .worktrees/macmini/deploy/macmini/macmini.sh restart
    .worktrees/macmini/deploy/macmini/macmini.sh status

1. System page: "Scenes keep what's alive" on. Save two scenes that use PRISM and/or RESONANCE (with a background
   instrument), recall one then the other: the old sound should keep going while the new one comes in over the
   Swap fade. If it still dips, the log line says why (no free lane, or DSP busy).
2. Controls pages on the mini and the iPad: names should be short and fully readable; chips and buttons shrink their
   text rather than overflow.
3. iPad: double tap in a wrong place, or pinch: no zoom.

## RESONANCE Strike with Input on the Mac mini (0.9.0a8)

Deploy (each on its own line):

    .worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-k4px0j
    .worktrees/macmini/deploy/macmini/macmini.sh restart
    .worktrees/macmini/deploy/macmini/macmini.sh status

1. RESONANCE, headphones on, dry monitoring down. Play a texture into the line in (rain, a field recording).
2. Launch Control lower 2: press until the screen says Struck with: the live input. Strike pads: each hit lets a
   slice of the texture through, coloured by the object. Sample slice length (layer 2) sets the slice, Input level
   (strip 5 top) how much, Sample heard in the strike (strip 5 bottom) how much is heard as it is.
3. Rhythm mode: record a loop; the texture now comes out in the loop's rhythm.
4. The old Live input switch (lower button 1) is gone; nothing should ring on its own or carry on after a strike.

## PR-E PRISM phone/iPad page and scenes on the Mac mini (0.9.0a7)

Deploy (each on its own line):

    .worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-k4px0j
    .worktrees/macmini/deploy/macmini/macmini.sh restart
    .worktrees/macmini/deploy/macmini/macmini.sh status

1. Open the phone/iPad page with PRISM in front: you should see an 8 x 8 grid of coloured rows. Tap pads: operations
   switch on the mini and the pad shows the name and amount. Hold a row's first pad: momentary solo.
2. Chips under the grid: Sound, Instrument, Blend/Replace, Keep amount, Clear. There is no Line in on the page.
3. Scenes: set PRISM up (operations, Instrument source, Replace) with an instrument behind, save a scene (Shift + a
   scene button, or the Scenes page), change things, recall it: it comes back, including Replace silencing the other one.

## PR-D PRISM Instrument source, and the RESONANCE live input fix on the Mac mini (0.9.0a6)

Deploy (each on its own line):

    .worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-k4px0j
    .worktrees/macmini/deploy/macmini/macmini.sh restart
    .worktrees/macmini/deploy/macmini/macmini.sh status

1. Play MYCELIUM (or ORBITAL, SEDIMENT, RESONANCE), then choose PRISM and keep the first one behind it. In PRISM press Instrument
   (Pro MK3 left_6, Launch Control lower 5, or the screen chip). Sound off: you hear the other instrument split into bands;
   try Stretch or Freeze on a band, mute bands. Source level changes how hard PRISM is fed.
2. Replace (left_7, lower 6): the other instrument is heard only through the bands (mute every band: silence).
   Blend: as well. 3. Swap roles (PRISM behind, other in front): Instrument still follows the other one.
4. Mini DSP with Instrument on and Scatter on all bands.
5. RESONANCE live input (fix): RESONANCE Live input on, sound into the line in, dry monitoring down, strike an object:
   the input should now ring it (before, silent).

## PR-C follow-up (0.9.0a5): faders, solo, Keep amount

Deploy (each on its own line):

    .worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-k4px0j
    .worktrees/macmini/deploy/macmini/macmini.sh restart
    .worktrees/macmini/deploy/macmini/macmini.sh status

Listen for: (1) hold a row's first pad: that band solos while held, tap sets Original; (2) all eight Launch
Control faders move one band each, whole travel useful (80% unchanged, top boost); (3) Shift + fader 8
Master, Shift + fader 7 Output level; (4) a hit on Stretch stays at the hardness you played after you let
go (Keep amount on), and falls with the pressure when Keep is off (left_5, lower 4); (5) docs/PRISM-player-guide.md
matches what you find. Not tested on your hardware by me.

## PR-C PRISM Smear, Pulse, Scatter, Regenerate on the Mac mini (0.9.0a4)

Deploy on the MacBook, each on its own line:

    .worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-k4px0j

    .worktrees/macmini/deploy/macmini/macmini.sh restart

    .worktrees/macmini/deploy/macmini/macmini.sh status

System should say 0.9.0a4. Choose PRISM. (Please also send the PR-B DSP numbers if you have them.)

1. Pad columns 5-8 in a row are Smear, Pulse, Scatter, Regenerate. Press harder for more, the operation stays on, Original undoes it. Launch Control top knob = intensity, middle knob = Movement.
2. Smear: the band's tone blurs into a wash. Try it on a low band and a high band.
3. Pulse: the band chops in time. Movement picks the rate (1, 2, 3, 4, 6, 8 pulses a beat), Tempo is Shift + strip 5 top knob (or the Controls page). Adjacent bands start a little apart, so all eight gives a cascade. Is it in time and click-free?
4. Scatter: short grains of the last two seconds, spread in the stereo picture. Movement: how far the pitches stray. Is it a nice cloud or too harsh?
5. Regenerate: the band feeds back through a delay (Movement is the time). Try a high intensity on a tone: it should ring and fade, never run away.
6. Combine: different operations on different bands. Anything that clicks or drops out when you change operations quickly?
7. CPU: System page DSP with all eight bands on Scatter (the heaviest in the cloud), then Regenerate, with MYCELIUM behind. Please send the numbers. Cloud figures are 12-17% for PRISM alone, which is three times PR-B; if the mini shows too much I will trim it.

Not built yet (by plan): the Instrument source (PR-D), scenes and the phone page for PRISM (PR-E).

## PR-B PRISM operations on the Mac mini (0.9.0a3)

Deploy on the MacBook, each on its own line:

    .worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-k4px0j

    .worktrees/macmini/deploy/macmini/macmini.sh restart

    .worktrees/macmini/deploy/macmini/macmini.sh status

System should say 0.9.0a3. Choose PRISM. Use the looped sound first, then the line in (headphones).

1. Launchpad: each row is a band (bottom lowest). Columns 1-4 are Original, Freeze, Stretch, Pitch; the chosen one is bright. Press Freeze on a row: that band's sound holds as a steady tone. Hit harder: more of it (velocity), then press harder while holding (pressure). Let go: it stays. Original in that row undoes it. Press Freeze again on a frozen band: it takes a new picture.
2. Stretch: the band slows (up to sixteen times). Does it sound like slow motion, not just a delay? Do not worry about the restart every few seconds at high intensity, tell me if it bothers you.
3. Pitch: pressure shifts up, up to an octave; hold Shift (top left corner) while pressing for down. Does it follow cleanly? Is the delay (about a third of a second) a problem with the line in?
4. Launch Control: top knobs of strips 1-8 trim each band's intensity (the middle of Pitch is no shift). Hold Shift (or tap it to latch): strips 1-4 are Source level, Output level, Band shift, Sound speed; strip 8 band 8's level. Faders 1-7 levels, bottom knobs positions.
5. Solo is now Pro MK3 left_4 held + a row pad (latches); the row under the grid mutes; Clear resets everything including operations.
6. Screen: tap a bar to mute, tap under a bar to step its operation. The picture shows the operation and its intensity.
7. CPU: System page DSP with all eight bands on Freeze, then Stretch, then Pitch, plus MYCELIUM in the background. Please tell me the numbers (cloud shows about 5% for PRISM alone, the same for every operation).
8. Look for: clicks or dropouts when changing operations, harshness (Freeze on the top band), level jumps between Original and an operation, anything unstable with the line in.

Not built yet (by plan): Smear, Pulse, Scatter, Regenerate (PR-C), the Instrument source (PR-D), scenes and the phone page for PRISM (PR-E).

## PR-A PRISM separation on the Mac mini (0.9.0a1, line-in fix 0.9.0a2)

Deploy on the MacBook, each on its own line:

    .worktrees/macmini/deploy/macmini/macmini.sh deploy origin/claude/project-thread-k4px0j

    .worktrees/macmini/deploy/macmini/macmini.sh restart

    .worktrees/macmini/deploy/macmini/macmini.sh status

System should say 0.9.0a2. Choose PRISM (instrument selector or the screen). Line in is OFF at start.

1. PRISM plays a looped sound (Pluck rain from the sample library) through eight bands. On the screen you see eight bars, low to high, each with the source's level as an outline and the output filled. All bands open should sound like the original sound itself.
2. Launchpad: eight rows of light, bottom row lowest. Hold the left pad of a row: you hear only that band (solo). Release: all back. The other columns do nothing yet (they say so once).
3. The row under the Launchpad grid, and Launch Control upper buttons 1-8, mute bands. Clear (Pro MK3 left_3, Launch Control lower 3) brings everything back.
4. Launch Control faders 1-7 are the levels of bands 1-7 (fader 8 is still master volume); strip 8 top knob is band 8. Bottom knobs 1-8 place each band in the stereo picture. Can you pull the sound apart and put it back together? Do the faders feel right (a level of one half is a quarter of the amplitude)?
5. Top knobs 1-4: Source level, Output level, Band shift (moves every band edge up or down an octave; the screen shows the new edges in Hz), Sound speed (changes pitch as well).
6. Samples page: tap another sound, Use for Source. Does PRISM change to it? Does a long or a loud sound stay safe?
7. Line in (Launch Control lower 2, or the screen chip): the screen warns about feedback. Headphones first. Speak or play into the line in: do the bands follow? Try it with the Sound switched off (lower 1) and with it on.
7b. 0.9.0a2: with Dry monitoring off, the line in should now be heard only through the bands: mute all bands (or Clear then mute) and it goes quiet; hold one row and you hear only that part of what you play or sing. If you still hear it with every band muted, that is dry monitoring (System page): turn it down.
7c. To tell the library sound from a background instrument: switch Sound off (Launch Control lower 1). If sound continues, it is an instrument still playing in the background (it is not processed until PR-D). Stop it from the Instruments page, or all-off (Launch Control lower 7).
8. Look for: clicks at the loop point, harshness in the top band, bands that do not add back to the original, anything too quiet or loud next to MYCELIUM or ORBITAL, the picture lagging behind the sound.

Not built yet (by plan): the operations (PR-B onwards), listening to another instrument (PR-D, the Instrument source), scenes and the phone page for PRISM (PR-E).

## RESONANCE 0.8.1: Rain and Silence all

Deploy on the MacBook, each on its own line:

    deploy/macmini/macmini.sh deploy origin/claude/project-thread-o4asuv

    deploy/macmini/macmini.sh restart

    deploy/macmini/macmini.sh status

System should say 0.8.1.

1. Rhythm mode on. Tap or hold Launch Control Shift: strip 8 top is now Rain, middle Rain density (the screen says so). Raise Rain: tiny random ticks should fall under everything; Density sets how often. Rain is off at 0 and works with or without a recorded loop. Does it sound like rain, not a metronome? Too loud or too sparse at the ends?
2. Play MYCELIUM (or ORBITAL) behind RESONANCE, then press Launch Control upper 7 (or the screen's Silence all): both should fall silent, and the screen log says the background instrument was silenced. The Pro MK3 Clear button keeps its old jobs.


## RS-F RESONANCE release candidate on the Mac mini (0.8.0rc1)

Deploy on the MacBook, each on its own line:

    deploy/macmini/macmini.sh deploy origin/claude/project-thread-o4asuv

    deploy/macmini/macmini.sh restart

    deploy/macmini/macmini.sh status

System should say 0.8.0rc1. Choose RESONANCE.

1. Presets (Pro MK3 Sequencer button, or the Presets page): try each of the eight. Are they good starting points? The two Kit presets and Spiders turn Rhythm mode on: press Record, play a bar, press Record, then raise Development.
2. Launch Control knob colours: strips 1-4 should wear the colour of the selected object's material (tap an object, Shift + pad to change its material: the knobs change colour). Hold or tap Shift: the knobs change to rhythm orange, silver, violet and Stone grey.
3. Two instruments: hold Shift in the instrument chooser to keep RESONANCE playing behind MYCELIUM or ORBITAL, and the other way round. Turn Background level up to +6 dB. Run it for a while: any dropouts, clicks, or the mini getting hot? Note the DSP percentage on the System page with both running.
4. Cloud soak results (not a hearing test): see CHANGELOG / DEVELOPMENT.

## RS-E RESONANCE the loop develops by itself (0.8.0a10)

Deploy on the MacBook, each on its own line:

    deploy/macmini/macmini.sh deploy origin/claude/project-thread-o4asuv

    deploy/macmini/macmini.sh restart

    deploy/macmini/macmini.sh status

System should say 0.8.0a10. Choose RESONANCE, Rhythm mode (Shift + Record), record a bar or two.

1. Development (Launch Control strip 8 bottom knob) at 0: the loop plays exactly as you played it. Raise it slowly: does it stray musically, and does it stay in time with the tempo?
2. Tap the Launch Control Shift (or hold it while turning): knob layer 2. Strips 1-4 top knobs are Ratchet, Dropout, Displacement, Glitch; strip 1 middle is Crawl. Turn each to full with Development up: ratchets (fast repeats), missing hits, hits arriving late then back on the beat, stutters and gaps, runs of quieter hits across neighbouring objects ("spiders").
3. Reset: Pro MK3 Shift + Quantise, or the screen chip "Develop N% (reset)". The loop should be as recorded again.
4. Listen for: too many hits at once, anything harsh or overloading, effects that are too weak or too wild at the knob's ends, Coupling stacking with Crawl (try Coupling off with Duplicate).
5. Layer 2 (Launch Control Shift): strips 1-4 middle: Crawl, Sample slice length, Sample slice start, Tempo; bottom: Stone level, Key, Scale, Loop level. The screen's info says KNOB LAYER 2 while it is on. Upper button 7 silences everything; upper button 8 resets Development.
6. Launchpad row under the grid: in Rhythm mode eight Development steps (left 0, right 100%); with Rhythm off, buttons 1-6 mute materials.
7. Background level (Shift + fader 8, or System page): now reaches +6 dB. With two instruments playing, can the second one match or beat the front? Listen for harshness or limiter pumping at the top.
8. Not built yet: Rain and Density. Say if you want them.

## RS-D RESONANCE Rhythm mode loop on the Mac mini (0.8.0a7)

Deploy on the MacBook, each on its own line:

    deploy/macmini/macmini.sh deploy origin/claude/project-thread-o4asuv

    deploy/macmini/macmini.sh restart

    deploy/macmini/macmini.sh status

System should say 0.8.0a9 (layout fix: items 1, 2, 4, 5 below describe it). Choose RESONANCE.

0.8.0a9 layout on the Pro MK3 left column: Shift + Record turns Rhythm mode on/off; Record records the loop; Clear clears the loop (Shift + Clear silences one object); Duplicate turns Coupling off/on (Rhythm mode starts with it off); Quantise steps Free, 1/16, 1/8, 1/4, 1 bar; Fixed Length steps 1, 2, 4 bars. The screen shows the current Quantise and Length.

1. Rhythm mode: Shift + Record on the Launchpad (or Launch Control lower button 4, or the screen's Rhythm button). The pads recolour. Press pads: bottom row should be kick-like thumps, the next row woody blocks, then glassy snaps, the top row metal ticks. Are they crisp and clicky enough, and loud enough?
2. Record (0.8.0a8): in Rhythm mode the Launchpad's own Record button (labelled Record, bottom of the left column) and the Launch Control's Record button record the loop; the master recording is the screen's top-bar REC. Launch Control lower button 5 and the screen Record button also work. The screen's Record button turns red and the line above the grid runs red while recording. Play a pattern for a bar or two, then press Record again: it should loop on the tempo.
3. Tempo: Launch Control track left/right (1 bpm; hold Pro MK3 Shift for 10), or Controls > Rhythm. Loop length 1, 2 or 4 bars.
4. Overdub: press Record again while it loops and add hits; press it again to stop. Clear loop: Clear on the Launchpad, or lower button 6.
5. Quantise (Launchpad Quantise button, or strip 7 bottom): Free keeps your own timing, then 1/16, 1/8, 1/4, 1 bar. Which feels right? Fixed Length steps the loop length; the screen chip Double loop copies the loop into a second half. Loop level is strip 7 middle.
6. Coupling still applies: a loop hit moves its neighbours. Try Coupling at 0 and higher. Try a sample strike (Strike with = Sample) in Rhythm mode.
7. Turn Rhythm off: the loop pauses; on again: it resumes. Save a scene with a loop and recall it.
8. Listen for: timing that feels late or uneven, hits that double, anything that clicks or overloads, a loop that drifts from the beat.

## RS-C re-test, 0.8.0a6 (samples audible, input sensitivity)

Deploy on the MacBook, each on its own line:

    deploy/macmini/macmini.sh deploy origin/claude/project-thread-o4asuv

    deploy/macmini/macmini.sh restart

    deploy/macmini/macmini.sh status

System should say 0.8.0a6.

1. Samples page: tap a sound, then "Use for Strike". Back on RESONANCE set Strike with = Sample (Launch Control lower button 2). Tap a pad: you should now hear the start of the sound itself with the object ringing under it. Strip 5 bottom (Sample heard in the strike) from 0 (only the object rings) to full. Controls > Sources: Sample slice length and start.
2. Input strikes with a quiet room: strip 5 middle (Input strike sensitivity). With it low, only a clap strikes; high, a whisper does. Find a setting where the room does not play by itself.
3. The older checklist below still applies.

## RS-C RESONANCE more sources on the Mac mini (0.8.0a3)

Deploy on the MacBook, each on its own line:

    deploy/macmini/macmini.sh deploy origin/claude/project-thread-o4asuv

    deploy/macmini/macmini.sh restart

    deploy/macmini/macmini.sh status

System should say 0.8.0a3. Choose RESONANCE.

1. Materials: Shift + a pad now cycles through six: Wood, Glass, Metal, Membrane (rose), String (green), Stone (grey). Do Membrane, String and Stone sound distinct from the first three, and are they about as loud?
2. Strike with Sample (0.8.0a5): Samples button (bottom right of the screen) > tap a sound in the grid (it plays) > the button "Use for Strike" appears in the controls row: tap it (it then says "In use"). The "Sound for:" row shows "Strike: <sound>". Back on RESONANCE the picture says what it is struck with. Original steps: on the Samples page choose a sound for "Strike sound" (a short percussive sound works best), then Launch Control lower button 2 (or Controls, Sources, Strike with = Sample). Each strike should now carry a slice of that sound. Try a few sounds.
3. Input strikes (0.8.0a4, headphones first): Launch Control lower button 3 (or Controls, Sources, Input strikes). Tap a pad to choose an object, then clap or tap the microphone: the chosen object should be struck, harder when louder. Is it too jumpy or too slow (the level is read 20 times a second)? Then Live input (below) is the other way in.
3b. Live input (use headphones first): lower button 1 (or Controls, Sources, Live input). Strike an object, Freeze, then make sound into the input: frozen objects should sing along. Level on strip 5 top. Anything that feels unsafe or feeds back?
4. iPad/phone: open the page, choose RESONANCE on the mini: the sculpture is drawn; tap pads to strike, hold a pad for a moment to bow; Material, Silence, Freeze buttons. Live input is not on the page by design.
5. Save a scene with different materials, change them, recall it: the materials come back.
6. Listen for: strike sounds that click or distort, input that is too loud or too quiet, anything laggy on the iPad.

## RS-B RESONANCE coupling, bowing, Freeze on the Mac mini (0.8.0a2)

Deploy on the MacBook, each on its own line:

    deploy/macmini/macmini.sh deploy origin/claude/project-thread-o4asuv

    deploy/macmini/macmini.sh restart

    deploy/macmini/macmini.sh status

System should say 0.8.0a2. Choose RESONANCE.

1. Strike one pad. Its neighbours should answer softly a moment later and the answer should die out after two or three steps. White dots travel along the lines on the screen. Is the ripple pleasant or too much? Coupling (strip 2 middle) from 0 to full, Energy transfer (strip 3 middle) for how far it goes, Energy movement (strip 1 middle) for how fast.
2. Hold a pad and press harder: the object should keep singing while you press and fade when you lift. Does a resting finger stay quiet? Which materials bow best?
3. Freeze (Pro MK3 left column, or Launch Control Play, or the screen button): everything ringing should keep ringing, new strikes too. Freeze again: it fades away. While frozen, Clear then a pad silences one object.
4. "Silence" (the old "Damp"): Clear then a pad (or the screen's Silence button then a tap) stops that one object's ring. The Damping knob is different: it makes new strikes fade faster and darker.
5. Modulation depth (strip 4 middle) adds a slow wobble; Global energy (strip 8 top) is overall strike level; Random variation (strip 8 middle) varies pitch, place and strength a little.
6. Listen for: level when several neighbours ring together (too loud next to ORBITAL?), bowing noise that sounds harsh, any clicks when freezing or unfreezing, anything that keeps ringing by itself when it should not.

## RS-A RESONANCE sculpture on the Mac mini (0.8.0a1)

Deploy on the MacBook, each on its own line:

    deploy/macmini/macmini.sh deploy origin/claude/project-thread-o4asuv

    deploy/macmini/macmini.sh restart

    deploy/macmini/macmini.sh status

System should say 0.8.0a1. Choose RESONANCE (instrument selector or the screen).

1. The 8 x 8 pads show sixteen blocks: amber wood (bottom two rows), blue-grey metal, pale glass (top row). Press a pad: that block's object rings and lights up.
2. Within one block, press the four pads: the lower pads should sound warmer and rounder, the upper pads brighter and thinner. Is the difference big enough to play with?
3. Play across the grid: pitch should rise to the right and upwards. Press hard and soft: loudness follows.
4. Shift (Pro MK3 top left) + a pad: the object changes material (wood, glass, metal) with no sound; strike it to hear. Compare the three materials.
5. Clear (Pro MK3 left column), then a pad: the ringing stops quickly.
6. Launch Control: strips 1-4 top (Tension, Damping, Stiffness, Excitation) and bottom (Brightness, Ring, Harmonicity, Noise). Faders 1-3 level per material; 6 and 7 the delay and reverb. Which knobs do something you can hear, and which are too subtle?
7. On the screen: tap pads, and try the Material and Damp buttons then a tap. Switch to ORBITAL or MYCELIUM and back; save and recall a scene.
8. Listen for: harsh or clicky strikes, anything too quiet or too loud next to ORBITAL, glass or metal that rings too long or too short, any glitch when many pads are played quickly.

## GIG-D iPad second player on the Mac mini (0.7.0a7)

Deploy on the MacBook, each on its own line:

    deploy/macmini/macmini.sh deploy origin/claude/project-thread-7bx2rk

    deploy/macmini/macmini.sh restart

    deploy/macmini/macmini.sh status

System should say 0.7.0a7. On the System page switch on "Phone and iPad page", open the address on the iPad (Safari), enter the access code.

1. Choose ORBITAL on the mini. The iPad shows the space with sun and objects. Tap pads: objects appear and play, on the mini's screen and the iPad together.
2. Put a finger on an object and drag: a dashed line follows, lift to throw it. A short tap on an object only selects it.
3. Attractor (then tap empty space), Clear (then tap an object), Freeze, Lock orbit and Duplicate (select an object first) work from the iPad buttons.
4. Scenes tab: tap a saved scene to recall it. Pick an empty slot and "Save here" saves. On a saved slot the button says "Tap again to replace": only the second tap replaces.
5. Rec starts and stops the master recording from the iPad.
6. Try the iPad and the Launchpad together; note anything that lags, misses a tap, or feels wrong with fingers.

## GIG-C bleed on the Mac mini (0.7.0a6)

Deploy on the MacBook, each on its own line:

    deploy/macmini/macmini.sh deploy origin/claude/project-thread-7bx2rk

    deploy/macmini/macmini.sh restart

    deploy/macmini/macmini.sh status

System should say 0.7.0a6, with "Scenes keep what's alive" on.

1. Two MYCELIUM arrangements: recall one, then the other. The old organisms should keep sounding and fade away while the new ones fade in, over the Swap fade.
2. MYCELIUM to ORBITAL (with MYCELIUM behind) and back, from the Launchpad alone.
3. Watch the DSP light on the mini: it may rise for one Swap fade. If it goes red, or the message line says "Not blending", note what was playing.
4. Switch off: only settings come back (no bleed).

## GIG-C fade and global switch on the Mac mini (0.7.0a5)

Deploy naming the branch (each command on its own line):

    deploy/macmini/macmini.sh deploy origin/claude/project-thread-7bx2rk

    deploy/macmini/macmini.sh restart

    deploy/macmini/macmini.sh status

System should say 0.7.0a5. **Run these on the MacBook** (the script lives there, not on the mini).

1. System page: tick **Scenes keep what's alive** (under Swap fade). Leave and come back: still ticked. Restart BIOME: still ticked.
2. Plant seeds / objects, Shift + scene button to save (twice to replace a saved one), change everything, then tap the scene on the Launchpad alone: the old things should fade out over about half the Swap fade, the saved ones fade in over the other half. Try Swap fade at 4 s and at 12 s.
3. Switch off: only settings come back, as before. Scenes you saved earlier still work; ones from before 0.7.0a3 say "(alive: save again)".
4. If it still jumps, say which instrument and the Swap fade, and run `deploy/macmini/macmini.sh logs 200`.

## GIG-C fixes on the Mac mini (0.7.0a4)

Deploy as for GIG-C (below), naming the branch; the System page should say 0.7.0a4. Scenes saved before GIG-C hold nothing alive: save them again (their row says "(alive: save again)" if the switch is on). Saving again now keeps the switch.

1. Plant things, **Save** into a free scene, tick **Keep what's alive**, change everything, tap the scene. The message line says "Scene N brought back MYCELIUM: 4 organisms ..." and the things are there.
2. Leave the Scenes page (Back), swap Picture and Controls a few times: they stay.
3. If anything is missing at any point, note the exact steps and run `deploy/macmini/macmini.sh logs 200` straight after: the log now says what was brought back and whether it dropped ("After the scene: fewer alive than saved ...", "too busy for two instruments ...").

## GIG-C: keeping what is alive in a scene on the Mac mini (0.7.0a3)

Deploy from the MacBook, one command at a time, naming the branch:

    cd ~/Biome

    deploy/macmini/macmini.sh deploy origin/claude/project-thread-7bx2rk

    deploy/macmini/macmini.sh restart

    deploy/macmini/macmini.sh status

`status` and the System page should say 0.7.0a3. Your scenes from GIG-B stay as they are (the switch is off for them).

1. MYCELIUM in front: plant a handful of organisms. Open **Scenes**, pick an empty slot, **Save what is playing here**. Select it again: the button reads **Keep what's alive: off**.
2. Clear the field (Clear, or All notes off), or plant something different. Tap the scene: the settings come back over the Swap fade, the field stays as you left it (the switch is off).
3. Tap **Keep what's alive** so it reads **on** (the row now ends "(alive)"). Tap the scene again: the organisms you saved are back where they were, the others fade out. Does it feel like a cut or acceptable?
4. ORBITAL in front with MYCELIUM behind: place a few objects and an attractor, plant a few organisms, save into another slot, switch Keep what's alive on. Change everything, then recall: objects, forces, the pause and the muted families come back, and the background's organisms too.
5. Saving over a scene keeps its switch as it was; Clear removes it.
6. Quit and start BIOME: the scenes and their switches are still there, and recalling an "alive" scene still brings its things back.
7. Anything odd: whether the cut when the living things swap is too abrupt (a crossfade is possible), whether you want the switch on the Launchpad too, and SEDIMENT (its sound memory is not kept; only its settings).

Tested in the cloud only: save, recall and switch logic, bad data, and an eight-minute random soak.

## GIG-B: scenes on the Mac mini (0.7.0a2)

Deploy from the MacBook, one command at a time, naming the branch:

    cd ~/Biome

    deploy/macmini/macmini.sh deploy origin/claude/project-thread-7bx2rk

    deploy/macmini/macmini.sh restart

    deploy/macmini/macmini.sh status

`status` and the System page should say 0.7.0a2. Headphones or speakers.

First the tidy (your screenshot):

1. The top bar: the lights (Audio, Control, Launchpad, DSP) are separate, with no overlap, also with a background instrument playing.
2. System page: sound out and sound in on their own rows, the four sliders two to a row, "Picture" and "Screen" side by side, the notes below; the page scrolls (drag the bar) if it is taller than the window. Nothing is drawn over anything else.

Scenes:

3. Play ORBITAL with a MYCELIUM background (Instruments page, Shift + pick). Set a few things you like, then open **Scenes** (button under Presets). Tap row 1, type a name, press "Save what is playing here". The row now reads "1 name: ORBITAL + MYCELIUM".
4. Change things a lot (move controls, swap the instruments, even stop the background). Tap row 1: over the Swap fade the instruments change places, and the settings and levels glide back. Listen for clicks or jumps; the fade length is the System page's Swap fade.
5. Save a second scene with different instruments (for example SEDIMENT in front, ORBITAL behind) in row 2. Tap between 1 and 2 a few times, also quickly: the second tap takes over from the first.
6. Saving over a saved scene needs a second tap ("Tap again to replace"). Clear needs a second tap too.
7. Launchpad Pro, right-hand buttons 1 to 6: dim when empty, blue when saved, white for the one last recalled. Tap recalls. Shift + tap saves what is playing into it (Shift + tap again within 4 seconds to replace a saved one). The message line says what happened.
8. Master volume and Mute are not part of a scene: a recall does not change them.
9. Phone or iPad page: the **Scenes** tab recalls scenes (saving is on the screen or Launchpad for now).
10. Quit BIOME, start it again: the scenes are still there.
11. Anything odd: the message line wording, how long the change takes, whether Cut would be better than a fade, whether you want scenes on the Launchpad X or Launch Control too.

Tested in the cloud only: saving, recalling, role changes between every pair of instruments, and a nine-minute random soak (110 recalls) with no leaked synths.

## GIG-A: master recording on the Mac mini (0.7.0a1)

Deploy from the MacBook, one command at a time. `deploy` sends the branch named in `deploy/macmini/deploy.env` (the ORBITAL line, 0.6.0) unless you name a branch, and it ignores what ~/Biome has checked out, so name this build's branch:

    cd ~/Biome

    deploy/macmini/macmini.sh deploy origin/claude/project-thread-7bx2rk

    deploy/macmini/macmini.sh restart

    deploy/macmini/macmini.sh status

The deploy line should say "Deploying BIOME 0.7.0a1 (588e54c ...)" (or a later commit, same version); `status` and the System page should say 0.7.0a1.

Headphones or speakers.

1. A red-when-on **REC** button sits left of MUTE. Play a little (any instrument), press REC: it turns red and counts the time (REC 0:07). The message line names the file.
2. Press REC again. The message line says "Recording stopped ... (0:xx)".
3. In Finder open Music > BIOME Recordings. The file "BIOME <date time>.wav" is there. Play it: it should sound as you heard it, with no clicks at the start or end.
4. Record again with MUTE pressed for a few seconds in the middle: the take is silent while muted (it records what is heard). Tell me if you would rather it kept playing.
5. Move master volume down and up while recording: the take follows it. Tell me if you would rather it ignored the volume.
6. Record a minute of ORBITAL or MYCELIUM with the bed running: listen for dropouts or crackle in the file, and watch the DSP light while recording (should rise very little).
7. Phone or iPad page (System page, access code): a **Rec** button beside Mute starts and stops the same recording; the time shows on it.
8. Samples page > Record (line in) still records a line-in sound into the sample library, not into BIOME Recordings.
9. Optional: record for 30 minutes during a normal play session and check the file plays to the end.

Tested in the cloud only: files written, length right, a played note is in the file, no extra synths left behind.

## ORBITAL release candidate on the Mac mini (0.6.0rc1)

Deploy from the MacBook, one command at a time:

    cd ~/Biome && deploy/macmini/macmini.sh deploy

    deploy/macmini/macmini.sh restart

Headphones or speakers. One list for ORBITAL as a whole: note anything odd; nothing needs doing in order.

**A. The space**
1. Choose ORBITAL. Press empty pads (harder = faster): objects orbit the sun, each
   humming, with trails on the pads and the screen. Up to eight, in four colour families.
2. Select an object (press it); the details show on the screen. Clear, then its pad,
   removes it.
3. Objects that settle at the sun sink in after about 5 s (Sun absorbs after, Space tab).

**B. Notes**
4. Notes at the closest pass, each orbit and each collision; Scale and Key (Notes tab);
   Global activity (strip 8 middle); Quantise (left column, fifth button) and Tempo
   (Launch Control track ◄ ►).

**C. Forces and the Launchpad**
5. Shift + empty pad: attractor; Shift + it: repulsor; Clear + pad removes it. Press an
   object's pad harder to push it. Slot row: choose a family or select an object.
6. Fixed Length locks an orbit into a circle; Play freezes; Duplicate copies.

**D. Shaping (Launch Control)**
7. Tap Shift: strips 1-4 become Eccentricity, Drift and Envelope. Strip 6 bottom Spatial
   movement; strip 7 Diffusion and Pitch range. Upper buttons mute a family, Shift +
   upper switches it to its sample, lower buttons lock a family's orbits.
8. Samples page: "Sound for:" row; choose Bell, Pluck, Glass or Low, then a sound.

**E. Screen and touch**
9. Tap to place or select, drag to throw; the side buttons; the closest-pass rings.

**F. Presets (new in rc1)**
10. Seven factory presets (Sequencer, or page up/down): Still orbit, Slow bells, Pluck
    lattice, Glass storm, Deep marimba, Drift fog, Sample walk. Add a few objects in each:
    does each have its own character? Any too loud, too quiet or too busy?

**G. With another instrument**
11. Shift + MYCELIUM or SEDIMENT in the Projects chooser keeps ORBITAL going in the
    background (or the other way round). Swap a few times: no jumps.

**H. Endurance**
12. If you have time: the hour-long soak from the MacBook, BIOME stopped first
    (`deploy/macmini/macmini.sh soak 60 --window --orbital`). It plays
    ORBITAL by itself and prints PASSED or FAILED.
13. Play for a while as you would: anything that sounds wrong, clicks, or that you would
    change before calling ORBITAL finished?

## ORBITAL OR-E: picture and touch (0.6.0a10)

Deploy from the MacBook, one command at a time:

    cd ~/Biome && deploy/macmini/macmini.sh deploy

    deploy/macmini/macmini.sh restart

1. ORBITAL, on the mini's screen. Tap empty space: an object appears, as with a pad.
   Tap an object: it is selected and the details on the right show it.
2. Press an object, drag a little way and let go: it flies off in that direction (a
   longer drag is faster). Press empty space and drag: a new object is thrown.
3. Left-hand buttons: Attractor, then tap empty space (an attractor); Attractor, then
   tap it (a repulsor). Clear, then tap an object. Freeze. Lock orbit and Duplicate with
   an object selected.
4. Watch an object swing past the sun: a faint ring in its colour marks where its note
   played, and fades.

## Choosing a sound for each voice (0.6.0a9)

Deploy from the MacBook, one command at a time:

    cd ~/Biome && deploy/macmini/macmini.sh deploy

    deploy/macmini/macmini.sh restart

1. ORBITAL, Samples page on the screen. Under the grid, "Sound for:" shows Bell, Pluck,
   Glass and Low, each with its sound. Tap Glass: it lights.
2. Tap a sound in the grid (it plays), then Use for Glass. The Glass button now shows
   that sound. Do the same for the other families.
3. On the Launchpad, open the Samples page (Custom). Press the row under the grid: the
   buttons 5-6 light for Glass, 7-8 for Low, and so on. Press a sound's pad, then OK
   twice (listen, then use): that family gets it.
4. Back to playing: with each family set to Sample (Shift + upper button), each plays
   its own sound.

## ORBITAL OR-D: shaping (0.6.0a8)

Deploy from the MacBook, one command at a time:

    cd ~/Biome && deploy/macmini/macmini.sh deploy

    deploy/macmini/macmini.sh restart

1. ORBITAL. Tap Shift on the Launch Control (its knobs turn paler): strips 1-4 are now
   Eccentricity, Drift and Envelope. Eccentricity right down, then add a Bell object:
   it circles perfectly. Up: stretched orbits. Drift up: objects wander. Envelope:
   short or long notes. Tap Shift again to go back.
2. Strip 6 bottom (Spatial movement) down: everything moves to the middle.
   Strip 7 middle (Diffusion) up: notes become soft clusters. Strip 7 bottom (Pitch
   range): notes near the sun rise further, or stay close together.
3. Upper button 1: Bell objects go silent (they still move, their pads dim). Again:
   back. Lower button 1: all Bell orbits lock into circles. Again: free.
4. Samples page: choose a sound for Pluck. Then hold Shift and press upper button 2:
   Pluck notes now play that sound, in the scale. Shift + upper 2 again: back to the
   synth.
5. Launch Control Play: freeze, as on the Launchpad.

## ORBITAL OR-C: forces (0.6.0a7)

Deploy from the MacBook, one command at a time:

    cd ~/Biome && deploy/macmini/macmini.sh deploy

    deploy/macmini/macmini.sh restart

1. ORBITAL. Hold Shift (top left) and press an empty pad: a white attractor. Objects
   bend towards it. Strip 5 middle knob (Attraction): weaker or stronger.
2. Shift + the attractor: it turns red (repulsor) and pushes objects away. Again: white.
   Clear, then its pad: it is gone.
3. Press an object's pad and press harder: it speeds up.
4. The row under the grid shows the eight slots in family colours. Press a lit one: that
   object blinks (selected). Press an unlit one, then an empty pad: the new object takes
   that slot (and its sound).
5. Select an object, press Fixed Length: it moves in a perfect circle and repeats. Try
   Quantise on. Fixed Length again frees it.
6. Play: everything stops, the hums hold. Play again: it moves on.
7. Select an object, press Duplicate, then an empty pad: a copy appears there.

## ORBITAL: the sun absorbs (0.6.0a6)

Deploy from the MacBook, one command at a time:

    cd ~/Biome && deploy/macmini/macmini.sh deploy

    deploy/macmini/macmini.sh restart

1. ORBITAL, add a few objects and let them play. When one settles at the sun (circling
   the four middle pads), after about 5 seconds it sinks in: a soft, low note, the sun
   glows white, its hum fades and the object is gone.
2. Its slot is free: press an empty pad and a new object appears in that colour family.
3. Objects that swing past the sun and out again stay.
4. Controls, Space tab: Sun absorbs after. Try 1 s (quick) and 30 s (lets them circle
   the sun for a while).

## ORBITAL OR-B: notes (0.6.0a5)

Deploy from the MacBook, one command at a time:

    cd ~/Biome && deploy/macmini/macmini.sh deploy

    deploy/macmini/macmini.sh restart

1. ORBITAL, press an empty pad hard: the object swings in and out. Each time it swings
   closest to the sun it plays a bell note (higher the closer it gets), and a softer
   note each time round. The pad flashes white.
2. Add objects in other slots: 3-4 pluck, 5-6 glass, 7-8 low. Each sounds different.
3. Let two objects meet: they bounce apart with a louder note. Fader 5 down: silent
   collisions.
4. Controls, Notes tab: change Key and Scale; notes and hums follow.
5. Strip 8 middle knob (Global activity): down to 1, eight objects get sparse; up to 16,
   busier. Nothing ever floods.
6. Quantise (left column, fifth button; lit when on): notes lock to a grid. Track ◄ ►
   change the tempo (Shift held: 10 bpm).
7. Mass (top knobs): heavier rings longer and lower. Hum level (Notes tab) turns the
   hums down.
8. Phone or iPad, MYCELIUM, Controls, Spore tab: the top button reads "Sound: …
   Choose sound ›". Press it: the Sounds page opens on Spore cloud. Pick a sound (▶
   listens first) and listen. Do the same for Wanderer and Resonator.
9. Sounds page: Spore cloud, Wanderer and Resonator come first with ♪; the dimmed ones
   (Drone and others) play their synth until their Grains are switched on.

## Safeguards and smoother swaps (0.6.0a4)

Deploy from the MacBook, one command at a time:

    cd ~/Biome && deploy/macmini/macmini.sh deploy

    deploy/macmini/macmini.sh restart

1. Start MYCELIUM, then Projects, Shift + SEDIMENT's pad. MYCELIUM should settle to
   the background level over about 8 seconds, with no jump.
2. Swap back and forth (Projects, Shift + the other's pad) a few times. Levels and the
   delay and reverb should move smoothly, no glitch.
3. System page: Swap fade. Try 3 s and 15 s; the swap follows it.
4. Background level (System page or Shift + fader 8) still responds straight away.
5. Before starting BIOME, light some Launchpad pads in another app if you like; when
   BIOME starts, only BIOME's lights should show.
6. On the mini, in Terminal: `cat ~/BIOME/run/biome.status` while BIOME runs (state
   "ready"), and again after quitting (the file is gone). `tail ~/BIOME/logs/biome.log`
   shows what BIOME printed.
7. Optional: `python -m biome --gig-mode on` (in the release folder), restart: the
   System page shows no update buttons. `--gig-mode off` brings them back.

## ORBITAL OR-A (0.6.0a3)

Deploy from the MacBook, one command at a time:

    cd ~/Biome && deploy/macmini/macmini.sh deploy

    deploy/macmini/macmini.sh restart

1. Projects, ORBITAL's pad. The pads go dark blue with a softly glowing sun in the
   middle four; the screen shows the same space.
2. Press an empty pad a few pads from the sun: an object appears and circles the sun,
   leaving a fading trail, with a soft hum that moves left and right as it goes.
3. Add more (up to eight). Objects 1-2 pale blue, 3-4 orange, 5-6 violet, 7-8 green.
   A ninth press says all eight are in.
4. Press hard and softly: harder starts faster. Press a sun pad: nothing happens.
5. Press an object: it blinks (selected). Press Clear (left column, third), then an
   object: it fades out. Clear twice cancels.
6. Launch Control: strip 1-4 Energy (middle) speeds up or slows that family; Mass
   (top) moves its register; Brightness (bottom); faders 1-4 their levels.
7. Strip 5 top Gravity (stronger: tighter, faster orbits), bottom Friction (objects
   spiral in and settle against the sun). Strip 8 top Simulation speed, bottom Release.
8. Tap the screen's space: it places and selects like the pads.
9. Leave for another instrument and come back: the hums fade, the space is empty.
10. Optional: ORBITAL in the background (Shift + another instrument) keeps orbiting.

## SEDIMENT records the background (0.6.0a2)

Deploy from the MacBook, one command at a time:

    cd ~/Biome && deploy/macmini/macmini.sh deploy

    deploy/macmini/macmini.sh restart

1. Start a MYCELIUM seed bed. Projects, Shift + SEDIMENT's pad.
2. Controls, Memory tab: set Memory source to "Other instrument". Within a few seconds
   the top right pads light with MYCELIUM's sound, and it moves down the grid.
3. Play pads, loop two pads in a row, keep a fossil (Shift + pad): it is MYCELIUM.
4. Turn the background down with Shift + fader 8, even to off: SEDIMENT still records
   it (the pads keep lighting).
5. "Both": the line input and MYCELIUM together.
6. Recall a SEDIMENT preset: Memory source stays as you set it.
7. Swap them (Projects, Shift + MYCELIUM's pad): now SEDIMENT is in the background and
   records MYCELIUM in front.
8. Stop the background (Projects, Clear, its pad) with "Other instrument" set: the
   screen says only silence is recorded now.

## Two instruments at once: the background bed (0.6.0a1)

Deploy from the MacBook, one command at a time:

    cd ~/Biome && deploy/macmini/macmini.sh deploy

    deploy/macmini/macmini.sh restart

1. Choose MYCELIUM and plant a seed bed. Let it grow for a minute.
2. Projects (Instruments page). Hold Shift (Launchpad top left) and press SEDIMENT's
   pad. SEDIMENT is in front at once; MYCELIUM carries on, a little quieter. The top
   button on the screen says "SEDIMENT + MYCELIUM".
3. Play SEDIMENT: pads, knobs and lights act only on SEDIMENT.
4. Hold the Launchpad's Shift and move fader 8: the background level (the master stays
   where it was). The System page shows it as "Background level". (Launch Control Shift
   + fader 8 should work too, if the Launch Control sends the fader while its Shift is
   held: please tell me.)
5. Projects again: MYCELIUM's pad is brighter than the others. Press it: MYCELIUM is in
   front, SEDIMENT fades out. Repeat step 2, then Shift + MYCELIUM's pad: the two change
   places.
6. Projects, press Clear, then the background instrument's pad: it fades out.
7. On the screen: Instruments page, "Keep current playing", then a tile; "Stop
   background" stops it.
8. With both playing, look at the audio load (System page, or the line at the bottom).
   What does the mini show? If it stays over 85% for 5 seconds, the background fades
   out with a message.
9. Mute and All off: both instruments.

## SEDIMENT release candidate on the Mac mini (0.5.0rc1)

Deploy from the MacBook, one command at a time:

    cd ~/Biome && deploy/macmini/macmini.sh deploy

    deploy/macmini/macmini.sh restart

Headphones, something into the line input. One list for SEDIMENT as a whole: note anything odd; nothing needs doing in order.

**A. Listening and the map**
1. Choose SEDIMENT. Sound enters at the top right of the pads and settles down; the
   screen's earth bands show the same, with the times beside them.
2. Memory length (strip 8 top) 30 s and back to 120 s; Memory in (strip 8 middle) to 0
   stops new sound coming in.
3. Hold still (Play): the map stops, recording carries on. Press again: it moves.

**B. Playing**
4. Press, hold and press harder on pads: grain clouds from that moment, up to four
   layers in their colours, a fifth press takes the quietest.
5. Two pads in one row: a loop between them. Loop length (Fixed Length) 1, 2, 4 beats
   with Tempo on the Launch Control's track ◄ ►.
6. Latch (Duplicate), Reverse (Quantise), Clear + pad stops a layer.
7. Touch the bands on the screen: they play like the pads.

**C. Fossils**
8. Shift while a pad plays keeps it: a gold button under the grid and a gold stone on the
   screen. Press either to play it. Shift + fossil button forgets it.
9. Save a preset with fossils, change them, recall the preset: they come back.

**D. Shaping (Launch Control)**
10. Strips 1-4 speed, size, scatter, faders 1-4 levels; Shift layer Direction, Tone,
    Width. Strip 5 Erosion (bands crumble on the screen), Resample (bounded), Saturation;
    strip 6 delay, strip 7 reverb; faders 6 and 7 the sends.
11. Upper buttons 1-4 mute a layer, lower buttons 1-4 latch it.

**E. Presets (new in rc1)**
12. Seven factory presets (Sequencer, or page up/down): Clear water, Slow strata,
    Crumbling, Reverse tide, Dust and echo, Deep layers, Short memory. Play a few pads in
    each: does each have its own character? Any too loud or too quiet?

**F. Samples grid (with any instrument)**
13. Custom: record into a slot (Record arms, Record records, Record stops), Clear twice
    deletes, Fixed Length trims, Import goes to the selected slot.

**G. Endurance**
14. If you have time: the hour-long soak from the MacBook, BIOME stopped first
    (`deploy/macmini/macmini.sh soak 60 --window --sediment`). It
    plays SEDIMENT quietly by itself with a tone on the input and prints PASSED or FAILED.
15. Play for a while as you would: anything that sounds wrong, clicks, or that you would
    change before calling SEDIMENT finished?

Then: approve 0.5.0 (SEDIMENT finished), or list what to change.

## SEDIMENT Launch Control layout 2 (0.5.0b8)

1. Strip 6: top Delay time, middle Delay feedback, bottom Movement; fader 6 the delay.
2. Strip 7: top Reverb size, middle Diffusion, bottom Pitch drift; fader 7 the reverb.
3. Strip 5: Erosion, Resample, Saturation; fader 5 fossil level.
4. Track ◄ ►: Tempo down/up by 1 (message line shows it). Hold Shift: by 10 (tell me if
   nothing happens with Shift held).
5. Tap Shift: only strips 1-4 change (Direction, Tone, Width).

## Grid preview (0.5.0b7)

Headphones on. Select a pad, press **Record**: you hear the line input (and see the meter).
**Note**: it goes quiet again (unless Dry monitoring is up on the System page). Record,
Record, Record: heard while recording, quiet after.

## SEDIMENT SD-E: the picture (0.5.0b11)

1. Choose SEDIMENT and let it listen for a minute: the top band fills with a waveform from
   the right and the bands settle downwards, matching the pad lights.
2. Turn **Erosion** up: lower bands go paler and grainy. Down: solid again.
3. Play a pad: its moment glows in the layer's colour and moves down with time.
4. Keep a fossil (Shift while a pad plays): a gold stone appears on the left with its
   length. Touch the stone: the fossil plays (ringed in its layer colour).
5. Touch a band: that moment plays; let go to release.
6. Hold still (Play): the note under the picture says the map has stopped.

## Sample grid SP-C: trimming (0.5.0b10)

Headphones, volume low. Press **Custom**.

1. Select a sound and press **Fixed Length**: the pads show the sound left to right, top
   to bottom, bright where it is loud. It loops.
2. Press a pad near the beginning: the start (green) moves there and the loop starts
   later. Press one near the end: the end (red) moves. Shift + pad always moves the end.
3. ◄ ► fine-tune the blinking one; ▲ ▼ switch start and end. Listen for clicks at the
   loop point.
4. **Session**: a "... trim" copy takes the slot (its pad plays the trimmed sound). The
   original is still in the sample folder.
5. Again on another sound, then **Note**: nothing changes.
6. On the screen: the Trim button, drag the green and red lines, Save trimmed copy.

## Sample grid SP-B2: Record and Clear without holding (0.5.0b6)

Deploy, press **Custom** (the Samples grid), something plugged into the line input.

1. Press an **empty** pad to select it, then press **Record** (bottom left). The pads
   turn into a level meter that rises with the input; the selected slot blinks.
2. Make a sound and watch the meter. Press **Note**: it cancels, the grid returns.
3. Press **Record** again to arm, then **Record** again: the slot blinks fast red, it is
   recording. Press **Record** a third time: it stops and the pad lights in its new colour.
4. Select a pad with a sound and press **Clear**: it blinks orange and the screen asks.
   **Note** cancels. **Clear**, then **Clear** again: the slot empties.
5. If anything does nothing, send me `logs 100`: lines starting "Grid page:" show what
   the Launchpad sent.

## Sample grid SP-B: record, import and delete in slots (0.5.0b5)

Deploy, then press **Custom** on the Launchpad (the Samples grid).

1. Hold **Shift** and press an **empty** (dark) pad: it blinks red and the message line
   says "Recording into slot N". Make a sound into the line input. Press the same pad
   again: it stops, and a moment later the pad lights in a new colour with the recording.
2. Hold **Shift** and press a pad that has a sound: the message asks first. **Note**
   cancels; try again and **Session** starts recording over that slot (the old sound stays
   in the sample folder).
3. Hold **Clear** and press a pad: the pad blinks and the message asks "Delete ...?".
   **Note** cancels (nothing changes). Again, then **Session**: the slot empties.
4. On the screen, select an empty slot and press **Import** (or drop a WAV on the window):
   the sound lands in that slot.
5. iPad: Sounds panel. The same grid of coloured tiles with names. Tap one to hear it,
   then **Use for ...** to give it to the voice chosen above.

## SEDIMENT SD-D: shaping (0.5.0b4)

Deploy, headphones, volume low, let it listen for 30 s, then hold a pad or two (or latch
them with the Launch Control's lower buttons 1-4).

1. **Erosion** (strip 5 top): turn it up. Older moments (lower rows) sound darker, sparser
   and grittier, and the lower rows of lights dim. A fossil sounds the same as before.
2. **Resample** (strip 5 middle): turn it up while a layer plays: the memory starts to
   take in what you play (the top row lights while you play). It should build up gently,
   never run away. Turn it down again.
3. **Pitch drift** (strip 5 bottom) and **Movement** (strip 6 top): slow pitch and stereo
   wandering.
4. **Delay** and **Reverb**: faders 6 and 7 send to them; strip 6 bottom is delay time,
   strip 7 top reverb size, strip 7 middle delay feedback.
5. **Shift layer:** hold Shift and turn strip 1's knobs: Direction (turn left past the
   middle: backwards), Tone, Width. Tap Shift once to latch the layer (knob lights paler),
   tap again to go back. Strip 5 on the Shift layer: Saturation and Diffusion.
6. **Upper buttons 1-4** mute a layer; **lower buttons 1-4** latch it.
7. Controls page: the Shaping and Space tabs; the same on the iPad.
8. Anything too loud, harsh or runaway?

## Sample grid SP-A: the grid and choosing (0.5.0b3)

1. Press **Custom** on the Launchpad: the pads show your sounds in colours, the screen the
   same grid with names. The first time it fills itself from your library.
2. Press a coloured pad: it plays, the tile is outlined on the screen and its name, slot and
   length show underneath. Press it again: it stops.
3. Move with the arrows: the pulsing pad follows. **Session** plays the selected sound;
   **Session** again while it plays gives it to the voice the screen names (Use for).
   Hold **Shift** and press ◄ ► to choose which voice.
4. On the screen, tap tiles to hear them; hold one to rename it (it stays in its slot) or
   delete it (the slot empties).
5. **Note** (or Custom again) goes back to playing. Restart BIOME: the grid is the same.

## SEDIMENT: keep what you're hearing (0.5.0b2)

1. Play a pad (or a loop between two pads). When it sounds good, press Shift (top-left)
   while still holding it: the next gold button flashes white and the message line says
   "Fossil N kept from layer N". The sound keeps playing.
2. Let go, then press the new gold button: you hear what you kept.
3. Hold Shift and press a dark pad: nothing is kept, and the message line says it is silent.

## SEDIMENT SD-C: fossils and loops (0.5.0b1)

Deploy, headphones on, something going into the line input; let it listen for 30 s.

1. **Keep a fossil:** hold Shift (Launchpad Pro, top-left) and press a lit pad. The
   first button in the row under the grid turns gold. A few seconds later the message
   line says it was saved to the sample library (Samples page, Fossils folder).
2. Wait until that moment has moved off the grid (or turn Memory in down and back up),
   then press the gold button: the fossil plays like a pad, held and with pressure.
   Fader 5 sets the fossil level.
3. **Loop:** hold a pad and press another in the same row: the sound loops between
   them and both ends glow. Let go of the first pad to stop.
4. **Latch** (Duplicate): press it, tap a pad, let go: it keeps playing. Tap the same
   pad again to stop it. Press Latch again to turn it off.
5. **Reverse** (Quantise): the next presses play backwards.
6. **Loop length** (Fixed Length): each press steps free, 1, 2, 4 beats (brighter each
   time). A pad then plays exactly that length. Tempo is on the Controls page.
7. **Hold still** (Play, or Play on the Launch Control): the lights stop moving. Press a
   pad you can see: you get the sound it shows. Press Play again to let it move.
8. **Clear:** hold it and press a playing pad to stop that layer; hold it and press a
   gold fossil button to clear the slot (its file stays in the sample library).
9. **Presets:** save a preset with fossils, clear them, load the preset: they come back.
10. Any clicks, stuck layers or loud surprises?

## SEDIMENT SD-B: playing the memory (0.5.0a3)

Deploy, headphones on, the volume low to start, something going into the line input.
Let it listen for about 30 seconds first.

1. Press a lit pad a few rows down: that moment comes back as a soft cloud. Let go: it
   fades out over about a second and a half.
2. Hold a pad and press harder: the cloud gets denser and a little louder.
3. Hold four pads at once: four layers, each pad pulsing in its own colour. Keep holding
   one: its light slowly moves down the grid as the moment gets older.
4. Press a fifth pad: the quietest layer moves to it.
5. Launch Control strips 1-4 change layers 1-4: top is speed (slower and lower, or
   faster and higher), middle is grain size, bottom is scatter. Faders 1-4 are levels.
6. Strip 8 bottom is Release: turn it up and let go of a pad for a long fade.
7. The screen outlines each playing layer on its band.
8. Any clicks, sudden loud sounds or stuck layers? Switch to MYCELIUM and back: all quiet.

## Updates from GitHub (0.4.4rc1)

Once, the read-only key (about 5 minutes). It can only read BIOME, not change it, and
stays on the mini:

1. On github.com: your picture (top right) > Settings > Developer settings > Personal
   access tokens > Fine-grained tokens > Generate new token.
2. Name: BIOME mini updates. Expiration: the longest offered (GitHub emails you before
   it runs out; then make a new one the same way).
3. Repository access: Only select repositories > Biome.
4. Permissions > Repository permissions > Contents: Read-only (GitHub adds Metadata:
   Read-only by itself). Nothing else.
5. Generate token, then Copy it.
6. On the MacBook in Terminal (after deploying 0.4.4rc1 as usual), paste the key when
   asked and press Return:
   `ssh -t biome-mini 'cd ~/BIOME/current && .venv/bin/python -m biome --github-key'`
   It says "Key works and is saved" (or why not; nothing is saved then).

Then on the mini:

1. Restart BIOME. About 15 seconds later the System page should say "This is the newest
   build on GitHub" (nothing newer yet).
2. When I push a new build: within 15 seconds of starting, the System button at the
   bottom says **Update**. On the System page: Download, then Restart into the new
   version (tap twice). BIOME fades out and comes back on the new version.
3. Go back (tap twice): back to the version before.
4. Everything should carry on as before: samples, presets and settings are outside the
   release folders.

## Calmer growth and Launchpad page buttons (0.4.3rc1)

Deploy from the MacBook as usual, then MYCELIUM on the Launchpad Pro.

1. Growth all the way down: new organisms should fade in slowly and spread slowly.
2. Field tab, Build-up at 3 minutes, then recall a preset: it should start sparse and
   gentle and grow busier over about 3 minutes. Plant a few by hand early on: they stay.
3. Chord: the screen swaps between picture and controls. Press it again: it swaps back.
4. Custom: Samples page. Custom again: back. Sequencer: Presets, and again: back.
   Projects: Instruments, and again: back.
5. On the picture, press an arrow: a white square appears in the middle. Move it, then
   press Session (OK): it plants or selects there. Note (Back) clears it.
6. On the controls: ▲ ▼ move the highlighted bar and ◄ ► change tab. Session grabs the
   bar (it fills brighter) and ◄ ► then change its value. Note lets go.
7. On the Samples page: ▲ ▼ move the outlined sound and ◄ ► change "Use for". Session plays
   the sound, and Session again while it plays uses it for that voice.
8. Anything that feels wrong in the hand? Any button you would rather swap?

## Each voice its own knobs (0.4.2rc1)

Deploy from the MacBook as usual. MYCELIUM, a few organisms of the voice on a strip.
For each voice, turn its three knobs, then tap Shift and turn the next three (the knob
names show in the message line and on the phone):

1. Drone: Motion, Shimmer, Sub / Drift, Width, Fade.
2. Mist: Breath, Air, Focus / Width, Swell, Detune.
3. Pluck: Activity, Ring, Body / Echo, Width, Detune.
4. Pulse: Chaos, Gate, Swing (swing shows with chaos at 0) / Accent, Width, Tone.
5. Bloom: Motion, Chord, Unfold / Width, Fade, Detune.
6. Wanderer: Drift, Smear, Reach / Pitch scatter, Reverse, Width.
7. Resonator: Strikes, Ring, Metal / Damping, Width, Detune.
8. Does each knob do something you can hear? Any that jump in level, click, or that you
   would swap for something else?
9. Recall a factory preset and one of your own: they should sound as before.

## Phone and iPad page (0.4.1rc1, after the 0.4.0rc1 test)

Deploy from the MacBook as usual once Claude has pushed it. Phone or iPad on the same
Wi-Fi as the mini.

1. On the mini: System page, tap "Phone and iPad page: off" so it says on. Under it:
   "In Safari on the same Wi-Fi: http://...:8765" and an access code. If macOS asks
   whether Python may accept incoming network connections, choose Allow.
2. On the iPhone, open that address in Safari (if the name does not work, try the
   address in brackets). Type the code. Expected: the field as on the screen, species
   buttons, meters, presets and the tabs.
3. Plant a few organisms from the phone (choose a species, tap a square): they appear on
   the mini's screen and sound. Freeze one.
4. Slide a bar (for example a species' level): it moves by how far you slide, never
   jumps; the mini's screen follows. Pluck sound: tap Synth / Grains.
5. Recall a preset from the phone; Mute and unmute.
6. Same on the iPad (two columns in landscape). Optional: Share > Add to Home Screen.
7. Leave the phone page open while playing for a while: does the sound stay clean?
   Turn the phone's Wi-Fi off and on: the page says "Not connected" and comes back.
8. "New access code" on the mini: the phone asks for the code again.
9. Switch it off on the System page: the phone page stops updating.
10. (0.4.1rc2) Nothing is off screen, upright or on its side, phone and iPad. Controls,
    Presets and Sounds along the panel's top.
11. (0.4.1rc2) Sounds: choose Wanderer, tap ▶ beside a sound to hear it, tap the sound's
    name to use it. The mini's Samples page agrees.

## MYCELIUM second growth release candidate on the Mac mini (0.4.0rc1, tonight)

Deploy from the MacBook: `cd ~/Biome && deploy/macmini/macmini.sh deploy`.
One list for everything since 0.3.15. Note anything odd; nothing here needs doing in order.

**A. Second knob layer (0.3.16)**
1. Tap Shift on the Launch Control: "Knob layer 2" in the message line, knob lights
   paler. Synth strips: Width, Fade, Detune. Grain strips: Spray, Position, Pitch
   scatter. Upper buttons switch Synth/Grains. Tap again to return.
2. Hold Shift + page up/down: still steps a strip's species.

**B. Wanderer and Resonator (SG-E)**
3. Screen: eight species buttons, Wanderer (pale stone) and Resonator (gold) at the end.
   Plant some of each: Wanderer is a slowly moving texture from the Mist demo sound,
   Resonator a ringing, bell-like strike now and then.
4. Put Wanderer on a strip (Controls page, Strips tab, or Shift + page). Top knob
   "Wanderer drift": at 0 it lingers in one spot, turned up it travels through the
   recording. Then the Samples page: "Use for Wanderer" with one of your field
   recordings (up to 5 minutes).
5. Resonator on a strip: top knob "Resonator strikes" (how often). Give it one of your
   sounds: each strike is a short slice of it, ringing at the organism's note.
6. Both on layer 2 (tap Shift): Width, Fade, Detune; their upper buttons switch them to
   grains of the same sound.

**C. Release candidate (SG-F)**
7. Factory presets "Field walk" and "Grain garden": recall each, plant a few, listen.
8. Levels: is any species clearly too loud or too quiet next to the others?
9. The Controls page: two rows of tabs, everything readable, nothing scrolls.
10. Play for a while as you would: anything that sounds wrong, clicks, or that you
    would change before calling MYCELIUM finished?
11. If you have time: the hour-long soak with the window, from the MacBook
    (`deploy/macmini/macmini.sh soak 60 --window --autonomous`, BIOME
    stopped first; it plays quietly by itself and prints PASSED or FAILED at the end).

Then: approve 0.4.0 (MYCELIUM finished) and decide on Stage 3 (SEDIMENT).

## SG-D2 follow-up test on the Mac mini (second knob layer, 0.3.16)

1. Tap Shift on the Launch Control (press and let go): the message line says "Knob
   layer 2" and strips 1-5's knob lights turn paler. Tap again: back to layer 1.
2. On layer 2, a synth strip's knobs are Width, Fade and Detune; a grain strip's (Spore,
   or a species switched to Grains) are Spray, Position and Pitch scatter.
3. On layer 2, a strip's upper button switches its species between Synth and Grains
   (lit pale when on grains).
4. Width: 0 puts that species in the middle, full spreads it wide. Fade: longer swells
   in and longer tails when organisms die. Detune: a chorus as organisms drift apart.
5. Hold Shift and press page up/down: still steps the strip's species (no layer change).

## Milestone SG-D2 test on the Mac mini (grain mode and Controls tabs, 0.3.15)

Deploy from the MacBook (`deploy/macmini/macmini.sh deploy`). MYCELIUM.

1. Controls page: tabs along the top (Field, Moves, Sound, Strips, then one per
   species in its colour). Each tab fits without scrolling.
2. Plant a few Mists. Hold Shift on the Launch Control and press strip 2's upper button:
   the Mists crossfade from their synth to grains of the Mist demo sound. The fade
   button does not fade while Shift is held. Press again: back to the synth.
   (If nothing happens, the Launch Control may send something else while Shift is held:
   use the Mist tab's "Mist sound" bar instead and tell me.)
3. With Mist in grains, strip 2's knobs: top Density, middle Grain size, bottom Octave.
   Hold Shift: the knob lights turn paler, and the knobs are Spray, Position and Pitch
   scatter. Turn each and listen. (Again, tell me if Shift + knob does nothing.)
4. Mist tab: the grain controls appear while Mist plays grains, and go when it is back
   to Synth.
5. Turn a strip 2 knob, then open the Samples page: the button reads "Use for Mist". Tap
   one of your sounds and use it: the Mist grains change to it.
6. Put two grain organisms next to each other: each reads a different part of its
   sound (it changes when one moves away or dies).
7. Save a preset with grain Mists and your sound, load a factory preset, then yours:
   the Sound switch and sound come back.
8. A full field with several species in grains: does the mini keep up (DSP figure at the
   top), and are the levels right?

## Milestone SG-D test on the Mac mini (Spore cloud, 0.3.14)

Deploy from the MacBook (`deploy/macmini/macmini.sh deploy`). MYCELIUM.

1. The screen's species list has a sixth button, Spore (violet). Choose it and plant a
   few on the grid (pads or screen): after a moment you hear soft grains of the Bloom
   chord sound, higher or lower depending on the square. Pads light violet.
2. Press harder or let them grow: more grains. Older spores: longer, smoother grains.
3. Put Spore on a strip: Controls page "Strip 5 species" to Spore, or on the Launch
   Control turn a strip 5 knob, hold Shift and press page down until it is Spore.
   That strip's knobs now light violet: top knob "Spore spread" (narrow and steady, to
   wide and scattered), then tone and octave; its fader sets the Spore level.
4. Samples page: tap one of your own sounds, then "Use for Spore": it reads "In use", the
   message line says "Spore cloud plays ...". The grains fade and come back with the
   new sound within a few seconds.
5. Save a preset, load a factory preset (back to Bloom chord), then yours: your sound
   comes back.
6. Try a long recording (over 2 minutes): the message line says it is too long, and the
   Spores go quiet until you choose another.
7. Your impression: is the Spore level right beside the other species? Too busy, too
   quiet, too similar to Mist?

## Milestone SG-C test on the Mac mini (strip slots, 0.3.13)

Deploy from the MacBook (`deploy/macmini/macmini.sh deploy`). MYCELIUM.

1. Controls page: five new bars "Strip 1 species" to "Strip 5 species" read Drone, Mist,
   Pluck, Pulse, Bloom. Drag Strip 1 to Pulse: Strip 4 becomes Drone (they swap).
2. On the Launch Control, strip 1's knobs are now rose and turn Pulse's chaos, tone and
   octave; its fader is Pulse's level (move it to the current level to take over); its
   upper button fades Pulse, its lower button seeds Pulse.
3. Launchpad: the row under the grid now reads Pulse first (choosing it plants Pulse);
   the bottom row seeds in the same order.
4. Hold a species button (row under the grid) and press another strip's seed button
   (bottom row or Launch Control lower row): those two strips swap, nothing is seeded.
5. Launch Control: turn a knob on strip 3, hold Shift and press page down: strip 3 steps
   to the next species (swapping with the strip that had it). Without Shift, page
   up/down still change presets. (If Shift + page does nothing, tell me: the Launch
   Control may keep those buttons for itself while Shift is held.)
6. Save a preset with a changed order, load a factory preset (back to normal), then
   yours again: the order comes back.

## Launchpad layout v2 test on the Mac mini (MYCELIUM, 0.3.11)

1. Row under the grid: buttons 1-5 choose the species (the current one bright); button 6
   fades the whole field out, press again to bring it back.
2. Hold Clear and press an organism: it goes at once. Hold Duplicate and press one: a
   copy of the same species appears on a free square beside it.
3. Quantise steps the scale; hold Shift and press Quantise: the key steps.
4. Fixed Length removes the weakest organism. Play pauses the field (dim) and resumes it.
5. Record still records; Shift + pad still freezes; the bottom row still seeds.
6. Launch Control unchanged: its upper buttons still fade single species.

## Milestone NAV-A test on the Mac mini (controller navigation, 0.3.9)

Already deployed to the mini by Claude. Labels are the ones printed on the Launchpad Pro.

1. Top row while playing: the buttons are dim, except Session (OK), lit green.
2. Press Chord: the top pad row shows the instruments in their colours and the screen
   shows the home screen. The current instrument's pad pulses (white and its colour),
   and its tile on the screen has a white frame.
3. ◄ ►: the pulsing cursor moves along the row and the frame on the screen follows;
   nothing switches yet. At the ends it stops.
4. Session (OK): switches to the instrument under the cursor; the page closes.
5. Press Session (OK) while playing: the Instruments page opens again. Note (Back), or
   Chord again: closes it without switching. Pressing a lit pad still switches at once.
6. Custom: the screen shows the Samples page, the pads keep playing. Projects: the
   Presets page. Press it again (or Note): back to playing. The screen's own buttons
   still work, and the Launchpad's page button lights while its page is open.
7. MYCELIUM: hold **Shift** (top-left corner) and press an organism: it freezes (Shift
   lights while held). Species: see "Launchpad layout v2" (0.3.11). The two top left
   buttons (▲ ▼) do nothing yet.
8. Record (bottom of the left column): starts and stops a recording, lit while
   recording, like the Launch Control's Record.

## Milestone AO-A test on the Mac mini (audio output chooser, 0.3.8)

Already deployed to the mini by Claude. Volume low to start. Play something on MYCELIUM.

1. System page: the top-left button reads "Sound out: the Mac's setting (...)" with the
   output the Mac uses now.
2. Plug in headphones (or choose another output in the Mac's Sound settings): within a
   few seconds the sound moves there, after a short gap. The music carries on.
3. Unplug them: the sound goes back to the speaker in the same way.
   (On the mini the speaker and the headphone socket are one device, "Built-in
   Output"; the monitor is "HDMI". Plugging headphones into the socket is switched by
   macOS itself; choosing HDMI or Built-in Output in Sound settings is what BIOME follows.)
4. Tap "Sound out" to step to a named output (UMC22 = "USB Audio CODEC"). Stop tapping:
   after a moment the sound moves there. Change the Mac's setting now: BIOME stays on
   your choice.
5. Quit and start BIOME again: it remembers the choice.
6. With the UMC22 chosen, unplug it, then restart BIOME: it says the output is not
   connected and uses the Mac's setting. Step back to "the Mac's setting" at the end.
7. Line in (recording, dry monitoring) still works after a change.

## Milestone SG-B test on the Mac mini (Contest, 0.3.7)

Already deployed to the mini by Claude (or deploy as below). Choose MYCELIUM.

1. Plant organisms of two or three species next to each other and let them grow.
2. Watch for a contest: one organism slowly changes colour to its neighbour's, over
   about 15 seconds, on the screen and the Launchpad. Listen: its sound crossfades
   into the new species' voice. (At the default Contest, each touching pair rolls
   about once every 30 seconds, and about one roll in 20 is a tie.)
3. Controls page: set Contest to 1 for many contests, then the Contest switch to Off:
   no more changes. Movement switch Off: nothing moves, whatever the Movement knob says.
4. Freeze an organism: it never loses a contest.
5. Save a preset with the switches Off, load another, then load yours again: they come
   back Off.
6. Leave it for twenty minutes: does one species take over? Does it feel like a fight
   worth hearing, too fast, or too slow?

## Milestone SG-A test on the Mac mini (Movement, 0.3.6)

Deploy from the MacBook (`deploy/macmini/macmini.sh deploy`). Choose MYCELIUM. Volume low to start.

1. Plant five or six organisms spread over the field and let them grow for a minute.
2. Watch the screen and the Launchpad: now and then an organism glides to a square next
   to it (about once every one to two minutes each at the default Movement). Listen:
   its sound moves left or right with it, and its note changes when it arrives.
3. Turn the Movement knob (Launch Control strip 8, bottom row, where Key was) fully up:
   moves come every 20 seconds or so. Fully down: nothing moves.
4. Freeze an organism (hold the top-left side button and press it): it stays put.
5. Key: on the Controls page the Key bar still changes the key. On the Launch Control,
   hold Shift and press track right or left: the key steps (the screen shows "Key").
   Without Shift, track left/right still step the scale. (If Shift + track does
   nothing, tell me: the Launch Control may keep those for itself while Shift is held.)
6. Load each factory preset: Still pond hardly moves, Sparse dew wanders most.
7. Leave it for ten minutes or more: is the movement pleasant, too much or too little?

## SL-D follow-up test on the Mac mini (rename and delete sounds, 0.3.5)

Deploy as below (`deploy/macmini/macmini.sh deploy` from the MacBook).

1. Samples page: hold a sound for about half a second. A panel replaces the controls,
   with its name ready to type over. A short tap still plays sounds as before.
2. Type a new name and press Rename (or Return): the list shows the new name, and so
   does Finder. The ".wav" stays.
3. Try a name that another sound in that folder already has: BIOME says it is taken.
4. Hold a sound, press Delete: it asks "Sure? Tap again". Tap again. The first time,
   macOS may ask whether Terminal may control Finder: allow it. The sound leaves the
   list and is in the Trash; in Finder, "Put Back" returns it (it reappears in BIOME
   when you next open the Samples page).
5. Hold a demo sound: BIOME says demo sounds cannot be changed.
6. With dry monitoring all the way down, press Record: BIOME reminds you.

## Milestone SL-D test on the Mac mini (record and import, 0.3.4)

On the MacBook, in `~/Biome`: `deploy/macmini/macmini.sh deploy` (until the Mac mini
deploy work is merged into this branch: `deploy/macmini/macmini.sh
deploy`). It copies this branch to the mini and restarts BIOME there; then test on the
mini. Audio input and output must share one sample rate (48 kHz). Monitoring low to
start.

1. Samples page, category "Demo": play the five demo sounds. Are they pleasant, and at
   a sensible level next to your own?
2. Plug a source into the UMC22's line input and play something. Press Record on the
   Samples page: it turns red and counts the time. Press it again after about 20
   seconds. The new "Recording ..." sound appears under "Recorded"; play it. (If it is
   silent, check System Settings > Privacy & Security > Microphone allows Terminal.)
3. Do the same with Record on the Launch Control: it lights brighter while recording
   and dims when you press it again.
4. In Finder, open `Music/BIOME Samples/Recorded`: the files are there, by date and time.
5. Press Import, choose two or three WAV or AIFF files: they appear under "Imported",
   and the originals are still where they were.
6. Drag a file, then a folder of sounds, from Finder onto the BIOME window: the Samples
   page opens and they appear under "Imported". Drag a non-sound file: BIOME says it
   was not imported, and why.
7. Import the same file twice: the second copy is named "... 2".

## Milestone SL-C test on the Mac (Samples page, 0.3.3)

`cd ~/Biome`, `./update_mac.sh`, `./run_mac.sh`. Monitoring low to start.

1. Press Samples at the bottom of the screen. Your categories are on the left with how
   many sounds each holds; "All" lists everything.
2. Tap a category: only its sounds are listed, each with its length (and "mono" or
   "streamed" where that applies).
3. Tap a sound: it plays and its row lights. Tap it again: it fades out. Tap another
   while one plays: the first fades, then the new one starts. Stop also fades it out.
4. Drag Audition level while a sound plays: it gets louder or quieter smoothly. Leave it
   where you like it, quit and restart: it is remembered.
5. With many sounds, drag the list up and down (or use the trackpad) to scroll.
6. Add a new file to the folder in Finder, go Back and open Samples again: it appears.
7. The System page still shows the library summary, without the play buttons.

## Milestone SL-B test on the Mac (load, stream and audition sounds, 0.3.2)

`cd ~/Biome`, `./update_mac.sh`, `./run_mac.sh`. Monitoring low to start: auditions
play at about -12 dB before the master volume.

1. Open the System page. Press "Play next sound". The line above the buttons says
   which sound is playing and whether it is "loaded" (short sounds) or "streamed from
   disk" (over 20 seconds). You should hear it.
2. Press it again a few times: each press fades the current sound out and plays the
   next one in the list. Check sounds recorded at 44.1 kHz and 48 kHz both play at
   their normal pitch and speed.
3. Play one of the long recordings for a minute or so: it should play smoothly, with
   no gaps or crackles. Press Stop: it fades out over a moment, no click.
4. Let a short sound play to its end: the line clears by itself.
5. While a sound plays, try MYCELIUM or the test voice: both should still sound.
6. Rename or move a sound in Finder, then (without reopening the System page) play
   your way to it: BIOME should say it cannot play it because the file could not be
   opened, and carry on.
7. Unplug and replug the Launch Control while BIOME runs: it reconnects, and no "Could
   not list MIDI ports" message stays on the System page (the fix in this version).

## Milestone SL-A test on the Mac (sample library index, 0.3.1)

`cd ~/Biome`, `./update_mac.sh` (this also creates `~/Music/BIOME Samples`), then
`./run_mac.sh`. Nothing plays from samples yet; this only checks BIOME finds them.

1. Open the System page. It should say "Sample library: 0 sounds" and show the folder
   `~/Music/BIOME Samples`.
2. In Finder, open Music, then BIOME Samples. Make two folders, for example
   `Field recordings` and `Textures`, and copy a few WAV or AIFF files into each, plus
   one loose file directly in BIOME Samples. Long recordings are fine: nothing is
   loaded.
3. Go back to the play screen, then open the System page again. The count, total
   length and categories (yours, plus "Unsorted" for the loose file) should appear
   within a second or two. macOS may ask whether Python may use files in your Music
   folder: allow it.
4. Copy in something that is not a WAV or AIFF but rename it to end in `.wav`. The
   System page should say the file cannot be used and why.
5. Quit and start BIOME again: the same count appears straight away.
6. Tell me anything listed wrongly, and any file you expected to see that is missing.



This checklist decides whether Stage 2 (MYCELIUM) is finished. Part A is automated;
part B is Roy's playing session with the Mac, the UMC22, headphones or monitors and both
controllers. The spec says Stage 3 waits until MYCELIUM is enjoyable to play, so your
impression matters as much as the ticks. Allow about an hour, plus the endurance run.

### A. Automated tests

| Command | Covers |
|---------|--------|
| `.venv/bin/python -m unittest discover -s tests` | Everything from Stages 0 and 1, plus the ecosystem, spreading, MYCELIUM's sound, controls, effects, presets and screen (headless) |
| `BIOME_SCSYNTH_TESTS=1 .venv/bin/python -m unittest discover -s tests` | The same plus tests against a real audio server, including all five species and the effects. **Makes sound: monitoring right down** |
| `.venv/bin/python scripts/soak_test.py --minutes 60 --window --autonomous` | An hour of MYCELIUM growing on its own; ends with PASSED or FAILED. **Roy runs this one in Terminal on the Mac** (audio started remotely does not start there). Controllers may be unplugged. **Quiet sound (-30 dB)** |
| `.venv/bin/python scripts/soak_test.py --minutes 30 --window` | Half an hour of simulated playing and switching |

### B. Playing session on the Mac (Roy)

`cd ~/Biome`, `./update_mac.sh`, `./run_mac.sh`, choose MYCELIUM. Volume low to start.
Tick each line, or say what happened.

**Building an ecosystem**
- [ ] Plant a few organisms of different species, from the Launchpad and from the
      screen. Pressure feeds them; holding removes them; the modifier freezes them.
- [ ] Leave it for ten minutes without touching anything: it keeps living, spreading,
      changing and sounding, and never runs away (no build-up, no crackle).
- [ ] Prune it: remove organisms and watch the field change direction.

**Neighbour reactions (A/B, subtle on purpose)**
- [ ] Turn Mist motion (strip 2 top) to zero and plant one Mist on its own; select it:
      no "Neighbours" line. Listen for a few seconds.
- [ ] Plant a Bloom right next to it and select the Mist again: "Neighbours: brighter,
      more motion" and a faint line joins them. The Mist should sound a touch brighter
      and livelier. Hold the Bloom's pad to remove it: the line goes, the Mist settles
      back. Plant a Drone next to it instead: "fed".

**Sparse and dense**
- [ ] A sparse, almost silent field (for example Sparse dew or Still pond, a few
      organisms) and a dense, evolving texture (Dense mat or Pulse colony).

**Controls**
- [ ] Every knob, fader and the buttons under strips 1-5 do what the Controls page says,
      smoothly (layout: "Milestone 2G test on the Mac").
- [ ] Key and scale changes glide every organism to its new note.

**Presets and switching**
- [ ] Recall each factory preset; save one of your own, quit and restart, load it.
- [ ] Switch to another instrument and back while MYCELIUM sounds: it fades out
      cleanly, nothing keeps sounding. (The field starts empty again: known.)

**Connections**
- [ ] Unplug and replug a controller while the field plays: it carries on; LEDs come
      back.

**Endurance and feel**
- [ ] Leave it running for an hour, playing now and then: no crackle, the window stays
      responsive, quitting is clean.
- [ ] Your verdict: is MYCELIUM enjoyable enough to call Stage 2 finished? What would you
      change first?

Report the results (or just the lines that failed). Stage 2 is complete when part B
passes and Roy approves.

## Milestone 2E test on the Mac (reverb, delay, picture, presets)

`cd ~/Biome`, `./update_mac.sh`, `./run_mac.sh`, choose MYCELIUM. Volume low to start.

- [ ] MYCELIUM now has reverb and a little delay from the start. Plant a few Plucks:
      each has a tail and soft echoes.
- [ ] Launch Control bottom row, knob 8 (reverb send) and knob 7 (delay send): from
      dry to wet. The halo round each organism on the screen grows with the reverb.
- [ ] Middle row 6 (reverb size), 7 (delay time, glides rather than clicks) and 8
      (delay feedback): even at full feedback the echoes die away and never build up.
- [ ] Top-row knob 6 (resources): the field's ground turns from dry brown to deep
      green.
- [ ] Presets: load each factory preset (Sparse dew, Dense mat, Pulse colony, Glass
      garden, Still pond), plant a few organisms, listen. Save one of your own with
      changed effects and load it again: the effects come back.
- [ ] Switch to the test voice: it is dry (no reverb or delay). Switch back: MYCELIUM's
      space returns. The microphone/line monitor is dry too.
- [ ] Your impression: is the space right for MYCELIUM? Are the presets useful starting
      points?

## Milestone 2D test on the Mac (Pulse and Bloom)

`cd ~/Biome`, `./update_mac.sh`, `./run_mac.sh`, choose MYCELIUM. Volume low to start.

- [ ] The Launchpad's left column, under the freeze button: green, blue, amber, rose
      and pale teal (Drone, Mist, Pluck, Pulse, Bloom). The screen shows five species
      buttons.
- [ ] Plant a Pulse (rose): soft rhythmic pulses of its note. Plant three or four
      more: they pulse in time with each other, in interlocking patterns.
- [ ] Middle-row knob 3 (Pulse tempo): all Pulses speed up or slow down together and
      stay in time.
- [ ] Plant a Bloom (pale teal): a glassy chord inside the note that slowly opens and
      closes. Higher energy lets more upper partials through.
- [ ] Faders 4 and 5 set the Pulse and Bloom levels (soft takeover); 1-3 as before.
- [ ] With spreading on, Pulse and Bloom colonies spread and mutate like the others.
- [ ] When the last Pulse dies, nothing keeps ticking; switching instruments leaves
      nothing sounding.
- [ ] Your impression: do Pulse and Bloom fit with Drone, Mist and Pluck? Balance?
- [ ] (0.2.6) Middle-row knob 4, Pulse chaos: at zero all Pulses are in time; turning
      it up, each Pulse bounces (a few quickening pulses, then a pause), more irregular
      the higher it goes. Is the default (halfway) a good starting point?

## Milestone 2C test on the Mac (MYCELIUM spreads and interacts)

`cd ~/Biome`, `./update_mac.sh`, `./run_mac.sh`, choose MYCELIUM. Volume low to start.
Top row of the Launch Control, left to right: growth, population limit, spread,
mutation, lifespan, resources, harmonic attraction, Pluck density. Middle row 1 and 2:
key and scale.

- [ ] Plant three or four organisms and leave them. After a minute or so, hollow rings
      appear next to grown ones on the screen (dotted line to the parent) and dim pads
      on the Launchpad: seedlings. Some grow into full organisms, some fade away.
- [ ] Over several minutes the field changes by itself. Turn spread up: it spreads
      faster; down to zero: no new seedlings.
- [ ] Prune: hold an organism's pad to remove it. Lower the population limit: the
      weakest go, one a second.
- [ ] Mutation up: seedlings are more varied (slightly out of tune, brighter or duller,
      sometimes another species). Harmonic attraction up: they come into tune over time.
- [ ] Resources down: crowded clusters weaken and thin out.
- [ ] Pluck density: from sparse single plucks to busy. Is the default (0.5) right?
- [ ] Turn every encoder slowly and quickly: values move smoothly, no jumps (lifespan
      especially). Too slow or too sluggish? Say which.
- [ ] Key and scale from the middle-row encoders 1 and 2.
- [ ] Leave it running ten minutes: nothing stuck, no build-up of sound, audio load
      steady (System page).
- [ ] Your impression of the spreading: too fast, too slow, too regular, too random?

## Milestone 2B test on the Mac (MYCELIUM's species make sound)

`cd ~/Biome`, `./update_mac.sh`, `./run_mac.sh`, choose MYCELIUM. **Start with the
monitoring or headphones low**: this is the first time these sounds are heard. Tick each
line, or say what happened (and what you would like different: this is a first sound).

- [ ] Plant one Drone (green) low on the grid: a soft tone fades in over a few seconds
      and grows richer as the organism grows. Then a Mist (blue): breathing noise around
      its note. Then a Pluck (amber): plucked notes at random moments.
- [ ] Higher pads sound higher; pads to the left are heard on the left, to the right on
      the right.
- [ ] An organism that dies (or that you remove by holding its pad) fades away over a
      few seconds, with no click.
- [ ] Faders 1, 2 and 3 change the Drone, Mist and Pluck levels (move each to its
      current position first: soft takeover). Fader 8 is still master volume.
- [ ] On the screen (Controls), change Key and Scale while organisms sound: every note
      glides to its new pitch, still consonant.
- [ ] Fill the field (population limit up to 16): no distortion, no clicks or dropouts;
      the System page's audio load stays moderate (say what it shows).
- [ ] Mute and All notes off work; switching to the test voice fades MYCELIUM out
      within about a second; nothing keeps sounding.
- [ ] Leave a few organisms living for five minutes: nothing stuck or growing louder.
- [ ] Your impression: which species work, which need changing, the balance between
      them, and the overall level.

## Milestone 2A test on the Mac (MYCELIUM's ecosystem, no sound yet)

Start with `cd ~/Biome`, `./update_mac.sh`, then `./run_mac.sh`. Tap the instrument name
at the top and choose MYCELIUM (or use the Launchpad selector). There is no sound in 2A:
this test is about the pads, lights and screen. Tick each line, or say what happened.

- [ ] The pads go dark. The four top buttons of the left column light: the top one dim
      white (freeze), then green (Drone, bright), blue (Mist, dim) and amber (Pluck, dim).
- [ ] Press an empty pad: a green organism appears on the pad and on the screen, and
      pulses gently. A hard press starts it brighter than a soft press.
- [ ] Press the blue and amber side buttons: the species changes (the button lights
      bright, the screen's species button too), and new organisms take that colour.
- [ ] Over the first half minute organisms grow brighter and larger; after a minute or
      two they fade and die, leaving a faint ring for a few seconds.
- [ ] Press and hold an organism's pad with pressure: it brightens (it is fed). Release:
      it carries on normally.
- [ ] Press an organism briefly: it is selected (dashed square; details on the right of
      the screen). Hold it for just over half a second: it disappears.
- [ ] Hold the top-left side button, press an organism: it turns pale and steady, and
      has a white ring on the screen. It does not age. Do the same again to unfreeze.
- [ ] Turn the Launch Control top-row encoders 1, 2 and 5: Growth rate, Population limit
      and Lifespan change on the screen. Turn the population limit down below the number
      alive: the weakest disappear one per second.
- [ ] Try to plant more than the limit: the screen says the field is full.
- [ ] On the screen: tap an empty cell to plant, tap an organism to select, hold to
      remove, tap Freeze to freeze the selected one, tap the species buttons.
- [ ] All notes off clears the field. Switch to the test voice and back: it plays as
      before, and MYCELIUM starts with an empty field.
- [ ] The colours on the Launchpad are easy to tell apart (if not, say which look alike).

## Milestone 1D test on the Mac (performance screen, System page, input)

Start with `cd ~/Biome`, then `./update_mac.sh`. Keep the volume low. Plug a sound
source (or a microphone, **with headphones**) into UMC22 input 1 or 2.

**Performance screen**
1. `./run_mac.sh`: the large area shows an 8 x 8 grid; C pads are outlined. Hold pads on
   the Launchpad: the same squares light on screen.
2. Tap **Controls** (bottom right): the bars appear; the button now says **Picture**.
   Tap it to go back. Everything plays as before in both views.
3. Choose ORBITAL: the picture shows ORBITAL in blue, "not built yet".

**System page**
4. Tap **System**: the right side shows the BIOME version, audio state and load, late
   messages, the slowest control pass, synths, memory and the controllers. Unplug a
   controller: it is listed as not found; plug it back in.
5. Play into the input: the In meters move. Drag **Input gain** up and down: the In
   meters follow smoothly, without clicks.
6. **Dry monitoring** shows "off". With headphones, drag it up: you hear the input,
   smoothly, mixed with BIOME; mute silences it too; master volume changes it. Drag it
   back to the far left: "off", silent.
7. Tap **Picture: on** to turn it off, then Back: the bars are shown and Controls has
   gone. Turn it on again.
8. Tap **Screen updates**: 15 a second, then 30 again. The screen still follows the
   controllers (a little less smoothly at 15).

**Things that must still work**
9. Presets, switching, mute, all off and the Launchpad selector as in 1B and 1C. Input
   gain and dry monitoring are not changed by recalling a preset.
10. `pkill scsynth` while dry monitoring is on: after the restart the input gain and dry
    level are as you left them.

Report anything odd, including how dry monitoring sounds (latency is that of the
audio buffer, about 5 ms at 256 samples, plus the UMC22's own).

## Milestone 1C test on the Mac (presets)

Start with `cd ~/Biome`, then `./update_mac.sh`. Keep the volume low. Your presets are
saved in `~/Library/Application Support/BIOME/presets/test_voice/`.

1. `./run_mac.sh`. Under the meters it says "No preset". Tap **Presets**: three factory
   presets are listed (Bright pluck, Low drone, Soft swell).
2. Hold a pad and tap **Low drone**: the sound glides (about a third of a second) to the
   new settings without clicks; the bars follow. Transpose changes at once (one octave
   down, for the next notes). Master volume does not change.
3. Turn an encoder: the status line says "changed, not saved". Save is greyed out for a
   factory preset.
4. Type a name in the field (for example "My drone") and tap **Save as new**: it appears
   in the list, highlighted. Change something, tap **Save**: "changed" disappears.
5. **Rename** (type a new name first), **Duplicate** ("... copy" appears) and **Delete**
   (tap twice: the first tap asks "Tap again to delete") all work on your presets.
6. **Default settings** returns every bar to its Stage 0 value.
7. Quit and start again: your presets are still listed; tap one and it sounds as saved.
8. A fader that was picked up before a recall must be picked up again afterwards: it
   never jumps.
9. Switch to MYCELIUM and back: the preset you had is still shown and the bars are as
   you left them.

Report anything odd, including how the glide sounds.

## Milestone 1B test on the Mac (home screen and switching)

Start with `cd ~/Biome`, then `./update_mac.sh`. Keep the volume low.

**Screen**
1. `./run_mac.sh`: the window opens on the test voice as before. The button at the top
   left (after BIOME) shows "Test voice".
2. Tap it: the home screen shows six tiles (Test voice, MYCELIUM, SEDIMENT, ORBITAL,
   PRISM, RESONANCE), each with its own colour band; the five instruments say "Not built
   yet". "Back" (or Esc) returns without changing anything.
3. Hold a few pads, then choose MYCELIUM on the screen: the notes fade out within about
   a second, without a click; the Launchpad goes dark briefly, then all pads glow dimly
   green. The screen shows only Master volume and says MYCELIUM is not built yet. Pads
   make no sound.
4. Choose Test voice again: the bars come back with the values you left them at; pads
   play and light as before.

**Launchpad selector**
5. Press the leftmost button in the row above the Launchpad Pro's grid: it lights up,
   the screen shows the home screen, and the top row of pads shows six colours (the
   current instrument brightest). Other pads are dark and silent.
6. Press it again: the selector closes and the pads play the test voice again.
7. Open it and press the 3rd pad (SEDIMENT): the instrument changes as in step 3, pads
   glow dimly ochre. Open it again and press the 1st pad to return to the test voice.
8. A pad held while you open the selector still stops when you let go.

**Things that must still work**
9. Mute, all off and master volume (fader 8) work in every instrument.
10. Switch while the Launch Control faders are away from their values: faders need
    picking up again (soft takeover), they never jump.
11. Close the window during a switch: everything stops cleanly, `pgrep -l scsynth`
    prints nothing.

Report anything odd, including how the switch sounds.

## Milestone 1A test on the Mac (instrument contract)

1A changes how the code is organised, not what you hear or see: the test voice is now
BIOME's first instrument module. So the test is "everything works exactly as before".
Start with `cd ~/Biome`, then `./update_mac.sh`. Keep the volume low.

1. `./run_mac.sh --check` ends with "Ready".
2. `./run_mac.sh play`: the list of controls now starts with "Instrument: Test voice";
   the assignments are the same as before. Ctrl-C stops cleanly.
3. `./run_mac.sh`: the window opens; pads, velocity, pressure, encoders, faders (soft
   takeover), mute and all off on both controllers, "Hold to play", and the bars all
   behave as in Stage 0. Held pads light white, C notes brighter.
4. Unplug and replug the Launchpad while holding pads: notes fade, LEDs come back.
5. Close the window: controllers return to normal, `pgrep -l scsynth` prints nothing.

Report anything that differs from Stage 0.

## Technical tests on the Mac (per milestone)

Each milestone in DEVELOPMENT.md lists its own short manual checks. General rules:
- Start with monitoring at low volume, preferably headphones at a safe level.
- Check that quitting BIOME leaves no `scsynth` process running
  (`pgrep -l scsynth` prints nothing).
- Report what you heard, any clicks or dropouts, and any error text in the terminal.

## Audio engine test on the Mac (0B)

Before starting, connect the UMC22, set both input and output to it in System Settings >
Sound, and turn the UMC22's output knob and your headphones or monitors low. In Audio
MIDI Setup, set both "USB Audio CODEC" entries to 48,000 Hz.

1. `./run_mac.sh --check` reports every line as OK.
2. `./run_mac.sh audio` starts and prints the sample rate (should be 48000 Hz) and
   "Audio running". If it fails, copy the text.
3. `log` lists the device in use. Note its name.
4. `on`: a low drone fades in over about 2 seconds, in both left and right. The tone is
   deliberately quiet at first (master -18 dB, output peaks around -30 dBFS). If you hear
   nothing, raise your monitors or headphones gradually, or try `amp 0.5` and `vol 0`.
5. Try `freq 220`, `freq 55`, `cutoff 400`, `cutoff 4000`, `rq 0.1`, `amp 0.3`,
   `mod 0.05 2`, `mod 3 0.5`. Each change should glide, with no clicks or jumps.
6. `vol -30`, then `vol -6`: smooth level changes. `vol 10` must stop at 0 dB.
7. `mute`: silence almost instantly, without a loud click. `unmute`: sound returns.
8. `levels` while speaking into a microphone or playing into input 2: the input bars move.
   (macOS may first ask to let Terminal use the microphone.)
9. `off`: the drone fades out over about 3 seconds.
10. Loudness check: `amp 0.5`, `rq 0.05`, `cutoff 200`, `vol 0`. It may be loud, so turn
    the monitors down first. `levels` should never show the output above -1.0 dB.
11. `quit`: fades out. Then `pgrep -l scsynth` in Terminal prints nothing.
12. Start again, then close the Terminal window while sound plays. Open a new Terminal
    and check `pgrep -l scsynth` prints nothing. If it shows a process, report it. The
    next start will clean it up anyway.
13. Run `./run_mac.sh audio --device "No Such Device"`. Report what happens: either a
    clear "Audio did not start" message, or SuperCollider falling back to another device
    (the `log` command shows which). It must not crash or hang.

Also listen for any crackles or dropouts over a few minutes of sound.

## MIDI input test on the Mac (0C)

Always start with `cd ~/Biome`. After updating, run `./setup_mac.sh` once (it installs
the MIDI libraries) and `./run_mac.sh --check` (all lines OK).

1. Connect both controllers by USB. Run `./run_mac.sh midi`. It lists the MIDI ports and
   prints `*** Launchpad X CONNECTED` and `*** Launch Control XL 3 CONNECTED`.
   If a controller is not found, copy the port list it printed.
2. Launchpad Pro MK3: it switches to Programmer mode (the grid goes dark). The monitor
   may also print `Programmer mode confirmed`. For pressure, first choose Polyphonic
   aftertouch on the Launchpad (with BIOME not running: hold Setup, press the third track select button under the grid for the AFT page, and choose Polyphonic; the chosen option lights brightly). Press the bottom-left
   pad (`pad x=0 y=7`), then top-right (`x=7 y=0`). Hit softly and hard: velocity changes.
   Hold a pad and press harder: `pressure` lines appear. Release: `release`.
3. Press every button around the grid. Each prints its position, for example
   `button top 1 press` and `button top 1 release`: `top 1-8`, `corner top left`,
   `right 1-8` and `left 1-8` (counted from the top), `track select 1-8` (the row
   under the grid) and `bottom 1-8` (the outer row), counted from the left. Nothing
   should show as `unrecognised`.
4. Launch Control XL 3: the monitor prints `DAW mode confirmed`. Turn each encoder both ways. Lines say `turned +1` or `-1`
   (bigger numbers when turning fast), with the right row and strip.
5. Move each fader end to end: `fader N at 0` to `127`.
6. Press each button in the two rows below the faders, and the side buttons (page,
   track, record, play, shift, solo/arm, mute/select). The Mode button prints nothing;
   that is expected (the device handles it itself).
7. Write down anything shown as `unrecognised`, especially the track buttons, with the
   bytes in brackets.
8. Unplug the Launch Control XL 3: `DISCONNECTED (unplugged)` appears within about a
   second. Plug it back in: `CONNECTED` again, and it works. Repeat with the Launchpad.
9. Start the monitor with no controllers connected: it runs normally. Then plug one in.
10. Ctrl-C: both controllers return to normal (Launchpad lights its usual layout; Launch
    Control leaves DAW mode).
11. Optional: `./run_mac.sh midi --all` also shows any other MIDI device you play.
12. Regression: `./run_mac.sh audio` still plays the test tone (0B).

`--quiet-pressure` hides pressure lines; `--no-raw` hides the bytes; `--debug` listens on
every port of every device, to find where a controller's messages arrive. MIDI clock,
transport and active sensing are hidden; `--show-clock` shows them.

## Stage 0 release candidate checklist (0F)

This checklist decides whether Stage 0 is finished. Part A is automated and needs no
hardware; part B needs Roy, the Mac, the UMC22 and both controllers. Results in part A
do **not** prove anything about sound quality, real-time stability on the Mac, MIDI
hardware, LEDs or touch.

### A. Automated tests (no hardware; Claude runs them in the cloud, Roy may on the Mac)

| Command | Covers |
|---------|--------|
| `.venv/bin/python -m unittest discover -s tests` | Configuration, parameters, mappings, MIDI parsing and LED bytes against the manuals (simulated MIDI), play session, control thread, window (headless), restart and fault handling, single instance |
| `BIOME_SCSYNTH_TESTS=1 .venv/bin/python -m unittest discover -s tests` | The same plus 5 tests against a real audio server: output limit, notes freeing themselves, a simulated controller playing, the server being killed and restarted. **On a Mac this makes sound: turn monitoring right down** |
| `.venv/bin/python scripts/soak_test.py --minutes 30 --window` | Half an hour of simulated playing against the real audio server: prints load, late messages, memory and leftover synths, and ends with PASSED or FAILED. **Makes quiet sound (-30 dB)** |
| `./run_mac.sh --check` | Python, macOS version, SuperCollider, libraries, sound files |

### B. Physical tests on the Mac (Roy)

Start each session with `cd ~/Biome`. Keep the volume low. Tick each line or note what
happened instead, with any Terminal text.

**Install and update**
- [ ] `./update_mac.sh` finishes with "Setup finished"; `./run_mac.sh --check` ends with
      "Ready" and lists PySide6 (window): OK.

**Start-up and shutdown**
- [ ] `./run_mac.sh` opens the window within a few seconds; "Audio 48 kHz" is green.
- [ ] With BIOME open, run `./run_mac.sh play` in a second Terminal window: it says BIOME
      is already running and does nothing else; the first copy keeps sounding.
- [ ] Close the window: controllers return to normal, Terminal prints "Stopped",
      `pgrep -l scsynth` prints nothing. Repeat with Ctrl-C in Terminal.
- [ ] Start and quit five times in a row: every start works.

**Audio**
- [ ] Hold "Hold to play" and play pads: clean sound, no crackle, meters move.
- [ ] Drag the bars and turn encoders while notes sound: smooth, no clicks.
- [ ] Play fast and with many pads for a minute: no crackle; "DSP" stays grey or amber,
      not red. Note the highest DSP figure you see.
- [ ] Mute (screen, M key, controller buttons) silences at once; unmute restores.
- [ ] Audio restart: while a note sounds, run `pkill scsynth` in a second Terminal window.
      Sound stops, the window shows "Audio restarting", then green again within about
      3 seconds at the same volume (and still muted if it was). Playing works again.

**MIDI input and Launchpad LEDs**
- [ ] All pads play; velocity and pressure work; held pads light white; C notes brighter.
- [ ] Mute and all-off buttons work on both controllers; the mute lights turn bright red.
- [ ] Encoders and faders as in the 0D test; faders pick up without jumps.

**Window**
- [ ] Bars follow the controllers; screen changes reach the sound; the voice count is right.
- [ ] Resize, full screen (F) and back (Esc) while notes play: no clicks or dropouts.

**Controller connection and disconnection**
- [ ] Unplug each controller while playing: held notes fade, its status dot goes grey, sound
      from the other controller carries on. Replug: green again, LEDs back, playing works.
- [ ] Unplug and replug both several times quickly: BIOME keeps working.

**Without controllers**
- [ ] Quit, unplug both controllers, start `./run_mac.sh`: the window works with the screen
      controls only. Plug them in while it runs: they connect and work.

**Error handling**
- [ ] Unplug the UMC22 while a note plays. What macOS and SuperCollider do then is not
      known yet: BIOME should either carry on silently or show "Audio restarting" and come
      back (perhaps on the Mac's own speakers). Either way the window stays responsive and
      quitting is clean. Write down what happened; plug the UMC22 back in and restart
      BIOME afterwards.
- [ ] If the window ever shows "Audio off" with "Retry audio", press Retry audio: BIOME
      tries again and says why if it still cannot start.

**Endurance**
- [ ] Leave BIOME running for 30 minutes with a held note now and then and some playing:
      no crackle, the window stays responsive, the DSP figure stays about the same, and
      quitting is clean afterwards.

Report the results (or just the lines that failed). Stage 0 is complete when part B
passes and Roy approves.

## Window test on the Mac (0E)

Keep the speaker or headphone level low. In Terminal:

```
cd ~/Biome
./update_mac.sh
./run_mac.sh
```

`update_mac.sh` installs the window library (PySide6, about 100 MB) the first time.
Write down anything that does not match, with any text Terminal printed.

1. A dark window titled BIOME opens. At the top: "Audio 48 kHz" with a green dot, then
   "Launch Control" and "Launchpad" with green dots if they are plugged in (grey if not),
   and a MUTE button on the right.
2. Hold "Hold to play": a note sounds while you hold it and fades when you let go. The
   "Out" meters move; "1 voice sounding" appears.
3. Drag any bar left or right while the note sounds: the value changes smoothly and the
   sound follows without clicks. Pressing a bar without dragging changes nothing.
4. Play the Launchpad and turn the Launch Control encoders: the bars on screen follow
   the encoders, and the voice count follows the pads.
5. Move fader 8 (master volume): the "Master volume" bar follows once the fader has
   picked up. Then drag the bar on screen: the fader has to be picked up again, so the
   volume never jumps.
6. Press MUTE (or the M key, or a controller mute button): it turns red, says MUTED, and
   sound stops. Press it again to unmute. Screen and controller mute stay in step.
7. Speak or play into the UMC22 input: the "In" meters move (if they stay empty, allow
   microphone access for Terminal in System Settings > Privacy & Security > Microphone).
8. Resize the window, smaller and larger: everything scales with it and stays readable.
   Press F for full screen and Esc to leave it. Dragging or resizing the window while a
   note plays must not cause clicks or dropouts.
9. Unplug and replug a controller: its status dot turns grey, then green again.
10. Close the window: Terminal prints "Stopped", the controllers return to their normal
    modes, and `pgrep -l scsynth` prints nothing. Ctrl-C in Terminal does the same.
11. If you have a touchscreen (or later on the 7-inch screen): steps 2, 3 and 6 by finger.
12. Regression: `./run_mac.sh play`, `./run_mac.sh audio` and `./run_mac.sh midi` still work.

## Controllers play the test voice (0D)

Use headphones or speakers at a low level: up to eight voices can sound at once.
In Terminal:

```
cd ~/Biome
./update_mac.sh
./run_mac.sh play
```

BIOME starts the audio server, connects both controllers and prints the list of
controls. Leave it running for all the steps below. Write down anything that does
not match, with any text the terminal printed.

**Launchpad Pro MK3**
1. The grid lights dim blue, with brighter blue on every C (the root notes). The
   bottom two buttons of the right-hand column light dim red (mute) and orange (all off).
2. Press the bottom-left pad: a low note sounds and the pad lights white. Release it:
   the note fades out over about 1.5 seconds and the pad goes back to its colour.
3. Each pad to the right is a semitone higher; each row up is five semitones (a fourth)
   higher. The top-right pad is the highest note.
4. Hit softly and hard: soft notes are quieter.
5. Hold a pad and press harder: the sound gets brighter (the filter opens). With
   Polyphonic aftertouch on, each pad is brightened on its own.
6. Hold more than eight pads: the first one you pressed fades out, so no more than
   eight sound at once.
7. Hold a few pads and press the orange button (right column, second from bottom):
   all notes fade out.

**Launch Control XL 3**
8. The eight top-row encoders light up: 1-2 blue, 3-4 purple, 5-6 green, 7 orange, 8 white. The
   two right-most buttons of the lower button row light dim red and orange.
9. Hold a pad and turn the top-row encoders, one at a time. The terminal prints each
   new value. Changes are smooth, with no clicks or jumps:
   1 filter cutoff, 2 filter width (resonance), 3 movement rate, 4 movement depth,
   5 attack (next notes), 6 release (on letting go), 7 how much pressure opens the
   filter, 8 transpose in semitones (next notes).
10. Fader 8 is master volume, fader 1 is voice level. Soft takeover: if a fader is not
    at the current value, moving it does nothing at first, and the terminal says
    where to move it. Move it past that point and it takes over without a jump.
11. Mute: press the lower-row button 8 (or the red Launchpad button). Sound stops
    within a moment and the button lights bright red. Press again to unmute.

**Connections and safety**
12. While a pad is held, unplug the Launchpad: the note fades out; nothing sticks.
    Plug it back in: the grid lights again and playing works.
13. Unplug and replug the Launch Control: the encoder lights return; the faders must
    be picked up again (step 10).
14. Ctrl-C: sound fades out, both controllers return to their normal modes, and
    `pgrep -l scsynth` prints nothing.
15. Regression: `./run_mac.sh audio` and `./run_mac.sh midi` still work as before.

Every control assignment is in `config/controllers/mappings/test_voice.json` and
`global.json` (since 1A); change those files, not code, to move a control.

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

## 0.10.16a2: start at login (not tested on the mini; nothing is on until you turn it on)

Each command on its own line, from the MacBook, in the BIOME folder.
1. Deploy, then check the System page says 0.10.16a2.
2. `deploy/macmini/macmini.sh autostart status` says "not installed".
3. `deploy/macmini/macmini.sh autostart on`, then `deploy/macmini/macmini.sh autostart status` says installed and loaded, and BIOME is running (it starts the watch now).
4. `deploy/macmini/macmini.sh stop`: BIOME stays stopped (the watch ends; launchd does not restart it).
5. On the mini: restart it from the Apple menu. After login (automatic login is on), BIOME starts by itself in about a minute. Look at `~/BIOME/logs/autostart.log`.
6. `touch ~/BIOME/run/no-autostart` over SSH, restart the mini: BIOME does not start. Remove the file again.
7. `deploy/macmini/macmini.sh autostart off`, restart the mini: BIOME does not start.
8. Only if 1 to 7 are good: power-cycle test with the screen unplugged, then the hotspot test (gig/auto-start-proposal.md).

## 0.10.18a1: Launchpad at boot (not tested on the mini)

1. Deploy, then check the System page says 0.10.18a1.
2. With auto-start on, restart the mini with the Launchpad and Launch Control plugged in. Do not touch either.
3. Within about a minute the Launchpad should show BIOME's lights, with no replug. Tell me if it took longer or if it still shows its own lights.
4. Read what happened: `ssh biome-mini grep -n -i "set-up\|opening\|MIDI ports" ~/BIOME/logs/latest.log`. Lines saying "set-up sent again" are the new resends. Send me those lines either way.
5. While playing, nothing should flicker after the first minute.

## 0.10.20a1: one start at a time

1. Deploy, check 0.10.20a1, `macmini.sh stop --force`, then `macmini.sh restart`: it should now say "BIOME started" (not "did not start") and `macmini.sh logs` should show the new run.
2. The Launchpad logging from 0.10.19a1 is read from the rotating log: `ssh biome-mini 'grep -h -E "MIDI ports|sending to|sent:|Launchpad" ~/BIOME/logs/biome.log | tail -50'`

## Known limit (2026-12-20): Launchpad Pro MK3 after a power-on

If the Launchpad shows its own lights after the mini has booted, unplug and replug its USB lead. It then switches to BIOME's screen at once. BIOME sends the right message to the right port, repeatedly, and the Launchpad ignores it until it has been freshly connected (tried: resends over the first minute, Live then Programmer mode; neither helped). The Launch Control XL 3 does not have this problem.
