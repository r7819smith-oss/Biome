# DEVELOPMENT.md: BIOME development status

## Current milestone

**0.12.70a1 Musical memory E4: scenes keep the scrapbook, player guide (Roy: "yes" 2027-01-01; TESTED BY ROY 2027-01-01: scrapbook came back with 60 moments; merged to main).** Branch claude/memory-scenes-e4-0001, off main 0.12.60a1 (E3, PR 54). This finishes the musical memory plan (E1 to E4). Manual PDF rebuild still outstanding.

**0.12.60a1 Musical memory E3: ORBITAL and RESONANCE replay (Roy: "gp" read as go, 2026-12-31; TESTED BY ROY 2027-01-01: "sounded great"; merged to main).** Branch claude/memory-replay-e3-0001, off main 0.12.52a1. E4 (scenes may keep the scrapbook, manual) waits for his OK after this test.

**0.12.50a1 Musical memory E2: MYCELIUM replay (Roy tested E1 "seemed fine" and said yes 2026-12-30; E1 merged as PR 52; TESTED BY ROY 2026-12-31 on 0.12.52a1: "that worked", replay lines seen in the log; merged to main with the 0.12.51a1 fast switch and 0.12.52a1 wait reasons).** Branches claude/memory-replay-e2-0001, -fast-0001, -why-0001 (the last holds all three builds). E3 (ORBITAL and RESONANCE replay, soak) waits for his OK after this test.

**0.12.40a1 Musical memory, stage E1: silent scrapbook (Roy: "go" 2026-12-29; WAITING FOR ROY'S MINI TEST, TESTING.md "0.12.40a1").** Branch claude/memory-scrapbook-e1-0001, off main 0.12.30a2; not merged, not deployed. Plays nothing. Stage E2 (MYCELIUM replay) waits for his OK after this test. Defaults taken with his go: MYCELIUM replay first, scrapbook does not survive a restart. Plan: /mnt/project-files/ecosystem/musical-memory-plan.md.

**0.12.30a2 (a1 + recordings folder ~/Music/BIOME/recordings) Combined test build (Roy asked 2026-12-29): 0.12.0a5 + 0.12.20a1 + 0.12.1a1 merged on claude/project-thread-b3688f; WAITING FOR ROY'S MINI TEST, TESTING.md "0.12.30a2". Not merged to main; the three source branches stay open.**

**0.12.1a1 Autonomous weather, D2 (Roy: "work on these overnight" 2026-12-28; WAITING FOR ROY'S MINI TEST, TESTING.md "0.12.1a1").** Branch claude/weather-auto-0001, off main 0.12.0a4; not merged, not deployed. Small decisions taken (Roy: go with recommendations): off by default, 10 to 20 min first quiet time, 15 to 30 min between, no Storm, 70% Intensity, keeps out of manual weather. Plans: /mnt/project-files/ecosystem/autonomous-weather-plan.md and musical-memory-plan.md (Stage E is a plan only; needs Roy's OK).

**0.12.0a3 Climate reach and readout (Roy approved 2026-12-27; TESTED BY ROY 2026-12-28; default reach now 2x as 0.12.0a4; merged to main).** Main = 0.12.0a2 (PR 46). Earlier: **0.12.0a2 Weather stronger and Intensity pads (Roy tested 0.12.0a1: works, subtle; TESTED BY ROY 2026-12-27, merged to main).** Earlier: **0.12.0a1 Living Ecosystems Stage D: Weather (Roy approved the plan 2026-12-27).** Main = 0.11.6a1 (PR 45); new branch claude/weather-*. D2 (autonomous weather) is a later build. Earlier: **0.11.6a1 Remembering replay (Roy tested 0.11.5a2: works, subtle; asked for fragments of the memory; TESTED BY ROY 2026-12-26: "working well"; merged to main).** Earlier: **0.11.5a1/a2 Remembering (gate, status line).** Main = 0.11.4a1 (PR 44). Branch claude/project-thread-9j02et restarted from main. Next after this test: Stage D (Weather) needs Roy's go and a short plan. Earlier: **0.11.4a1 Shelter (tested, merged).** Earlier: **0.11.3a2 Struck made clear (Roy's test of 0.11.3a1: chimes unaffected, scenes; WAITING FOR ROY'S MINI TEST, TESTING.md "0.11.3a2").** Status line, louder Strength, Struck also answers ORBITAL's notes, scenes tested. Earlier: **0.11.3a1 Living Ecosystems Stage C1: signals board and Struck (Roy: "do the first idea first" 2026-12-25; WAITING FOR ROY'S MINI TEST, TESTING.md "0.11.3a1").** Main = 0.11.2a1 (PR 42, Stages A and B approved by Roy). Branch claude/project-thread-9j02et, restarted from main; not merged until Roy confirms. After this: Shelter/Crowding, then Remembering, one build each.

**0.12.20a1 Stem recording, stage 1 (Roy approved the proposal 2026-12-28: pre-fader, 24-bit, switch off by default; WAITING FOR ROY'S MINI TEST, TESTING.md "0.12.20a1").** Branch claude/project-thread-4b8fu8, off main 0.12.0a4; not merged until Roy confirms. Stage 2 (FX return stem, line-in stem, space estimate on screen) waits for his OK. Launch Control XL 3 Record button = master record (Roy 2026-12-28). Not tested: DSP and disk behaviour on the mini. Proposal: /mnt/project-files/stems/stem-recording-proposal.md.

Earlier: **0.12.0a3 Climate reach and readout (Roy approved 2026-12-27; TESTED BY ROY 2026-12-28; default reach now 2x as 0.12.0a4; merged to main).** Main = 0.12.0a2 (PR 46). Earlier: **0.12.0a2 Weather stronger and Intensity pads (Roy tested 0.12.0a1: works, subtle; TESTED BY ROY 2026-12-27, merged to main).** Earlier: **0.12.0a1 Living Ecosystems Stage D: Weather (Roy approved the plan 2026-12-27).** Main = 0.11.6a1 (PR 45); new branch claude/weather-*. D2 (autonomous weather) is a later build. Earlier: **0.11.6a1 Remembering replay (Roy tested 0.11.5a2: works, subtle; asked for fragments of the memory; TESTED BY ROY 2026-12-26: "working well"; merged to main).** Earlier: **0.11.5a1/a2 Remembering (gate, status line).** Main = 0.11.4a1 (PR 44). Branch claude/project-thread-9j02et restarted from main. Next after this test: Stage D (Weather) needs Roy's go and a short plan. Earlier: **0.11.4a1 Shelter (tested, merged).** Earlier: **0.11.3a2 Struck made clear (Roy's test of 0.11.3a1: chimes unaffected, scenes; WAITING FOR ROY'S MINI TEST, TESTING.md "0.11.3a2").** Status line, louder Strength, Struck also answers ORBITAL's notes, scenes tested. Earlier: **0.11.3a1 Living Ecosystems Stage C1: signals board and Struck (Roy: "do the first idea first" 2026-12-25; WAITING FOR ROY'S MINI TEST, TESTING.md "0.11.3a1").** Main = 0.11.2a1 (PR 42, Stages A and B approved by Roy). Branch claude/project-thread-9j02et, restarted from main; not merged until Roy confirms. After this: Shelter/Crowding, then Remembering, one build each.

**0.12.0a5 Warmth 50% everywhere and Gig preset Bright (Roy asked 2026-12-28; WAITING FOR ROY'S MINI TEST, TESTING.md "0.12.0a5").** Main = 0.12.0a4 (PR 47). Earlier: **0.12.0a3 Climate reach and readout (Roy approved 2026-12-27; TESTED BY ROY 2026-12-28; default reach now 2x as 0.12.0a4; merged to main).** Main = 0.12.0a2 (PR 46). Earlier: **0.12.0a2 Weather stronger and Intensity pads (Roy tested 0.12.0a1: works, subtle; TESTED BY ROY 2026-12-27, merged to main).** Earlier: **0.12.0a1 Living Ecosystems Stage D: Weather (Roy approved the plan 2026-12-27).** Main = 0.11.6a1 (PR 45); new branch claude/weather-*. D2 (autonomous weather) is a later build. Earlier: **0.11.6a1 Remembering replay (Roy tested 0.11.5a2: works, subtle; asked for fragments of the memory; TESTED BY ROY 2026-12-26: "working well"; merged to main).** Earlier: **0.11.5a1/a2 Remembering (gate, status line).** Main = 0.11.4a1 (PR 44). Branch claude/project-thread-9j02et restarted from main. Next after this test: Stage D (Weather) needs Roy's go and a short plan. Earlier: **0.11.4a1 Shelter (tested, merged).** Earlier: **0.11.3a2 Struck made clear (Roy's test of 0.11.3a1: chimes unaffected, scenes; WAITING FOR ROY'S MINI TEST, TESTING.md "0.11.3a2").** Status line, louder Strength, Struck also answers ORBITAL's notes, scenes tested. Earlier: **0.11.3a1 Living Ecosystems Stage C1: signals board and Struck (Roy: "do the first idea first" 2026-12-25; WAITING FOR ROY'S MINI TEST, TESTING.md "0.11.3a1").** Main = 0.11.2a1 (PR 42, Stages A and B approved by Roy). Branch claude/project-thread-9j02et, restarted from main; not merged until Roy confirms. After this: Shelter/Crowding, then Remembering, one build each.

**0.11.2a1 Living Ecosystems Stage B: all five instruments, Launchpad Climate page, Launch Control, scenes (Roy said go 2026-12-25; WAITING FOR ROY'S MINI TEST, TESTING.md "0.11.2a1").** Stage A (0.11.0a1) tested by Roy ("they seem to work"). Same branch claude/project-thread-9j02et; nothing merged; Roy is asked whether Stage A merges now or with Stage B. Stage C (relationships) needs his OK after this test.

**0.11.0a1 Living Ecosystems Stage A: climate dials, MYCELIUM and ORBITAL (Roy approved Stage A 2026-12-25; WAITING FOR ROY'S MINI TEST, TESTING.md "0.11.0a1").** Branch claude/project-thread-9j02et, off main 0.10.89a1; not merged until Roy confirms. Proposal: /mnt/project-files/ecosystem/ecosystem-proposal.md (section 5 revised: the Launchpad Climate page opens from the Instruments page, Stage B). Stage A stops here; Stage B (other three instruments, controllers, scenes) needs Roy's OK after his test.

**Manual rebuilt for 0.10.89a1 (Roy 2026-12-25: "start rebuilding the manual"; docs only; WAITING FOR ROY'S REVIEW).** Branch claude/project-thread-c84ts1 (includes the open PR 6 manual). PDF: /mnt/project-files/manual/BIOME-Manual-0.10.89.pdf. SEDIMENT stage 2 was already on main (SD-L2, PR 14), so nothing was built for it.

**0.10.89a1 projector Brightness setting (Roy's last visualiser item; WAITING FOR ROY'S TEST, TESTING.md "0.10.89a1").** Main = 0.10.88a1 (PR 39 merged). After this the visualiser list is finished (downbeat lock skipped by Roy's choice).

**0.10.88a1 one-tap Gig preset for the visuals (Roy's visualiser item 3; WAITING FOR ROY'S TEST, TESTING.md "0.10.88a1").** Main = 0.10.87a1 (PR 38 merged). Next, after his OK: projector brightness.

**0.10.87a1 quieter instruments draw a smaller, fainter picture (Roy's visualiser item 2; WAITING FOR ROY'S TEST, TESTING.md "0.10.87a1").** Main = 0.10.86a1 (PR 37 merged). Mixer level sets each instrument's strength in the Tide (muted fades out); off in Light. Next, after his OK: Gig preset, projector brightness.

**0.10.86a1 gives the MYCELIUM Delay mist the same smooth wave counting (Roy 2026-12-24; WAITING FOR ROY'S TEST, TESTING.md "0.10.86a1").** Main = 0.10.85a1 (PR 36 merged: SEDIMENT Reverb, Delay comets, smooth Delay time). Next, after his OK: background-instrument detail, Gig preset, projector brightness.

**0.10.85a1 makes the SEDIMENT Delay glows smooth when Delay time is turned (Roy 2026-12-24; WAITING FOR ROY'S TEST, TESTING.md "0.10.85a1"). Earlier: 0.10.84a1 reworks the SEDIMENT Delay as coloured comets on every ribbon (Roy: 0.10.83a1 Reverb approved, Delay too orby; WAITING FOR ROY'S TEST, TESTING.md "0.10.84a1"). Earlier: 0.10.83a1 Reverb and Delay on SEDIMENT in the visualiser (Roy's visualiser order, item 1b; WAITING FOR ROY'S TEST ON THE MINI, TESTING.md "0.10.83a1").** Main = 0.10.82a1 (PR 35 merged). Reverb widens and haloes the currents; Delay sends soft mist along each current. Next, after his OK: background-instrument detail, Gig preset, projector brightness. Not tested on the mini.

**0.10.55a1 makes PRISM visible in the Tide: louder-of-input-and-output level, bands lift threads (Roy 2026-12-21; WAITING FOR ROY'S TEST). Earlier: 0.10.54a1 ties the Tide's flow and breathing to the global Tempo (Roy 2026-12-21; WAITING FOR ROY'S TEST). Earlier: 0.10.53a1 makes SEDIMENT flow in meandering currents instead of horizontal layers (Roy 2026-12-21; WAITING FOR ROY'S TEST). Earlier: 0.10.52a1 adds Busy and Intensity settings for the Tide (Roy 2026-12-21; WAITING FOR ROY'S TEST, TESTING.md "0.10.52a1"). Earlier: 0.10.51a1 Visualiser V2, second pass on the Tide (SEDIMENT blended into the field, ORBITAL smoothed, PRISM as the spectrum; Roy 2026-12-21; WAITING FOR ROY'S TEST). Earlier: the Living tide and a Look switch (Roy chose it 2026-12-20; WAITING FOR ROY'S TEST ON THE MAC MINI, TESTING.md "0.10.51a1").** Branch claude/project-thread-bw11qa, on main 0.10.35a1 (Rain fixes) plus 0.10.41a1. One read-only addition inside BIOME (the 5 a second `mix_visual` summary); the rest is in biome/visualiser/. Not tested: CPU and look on the mini. Stop after the test.

**0.10.41a1 Visualiser V1 and a Show visuals button on the System page and iPad page (Roy 2026-12-20; see CHANGELOG) (characters for MYCELIUM, ORBITAL, RESONANCE; Roy approved 2026-12-20; WAITING FOR ROY'S TEST ON THE MAC MINI, TESTING.md "0.10.41a1"; builds on VIS-A 0.10.30a1, tested by Roy: DSP 20-30%). Visualiser experiment (VIS-A; Roy chose "Yes, simple shapes experiment" on 2026-12-19; WAITING FOR ROY'S TEST ON THE MAC MINI, TESTING.md "0.10.41a1").** Branch claude/project-thread-bw11qa, off main 0.10.12a1. A separate optional program, `python -m biome.visualiser`; BIOME's own audio and control code is not changed (only the version). Review: /mnt/project-files/visualiser/visualiser-feasibility.md. Not tested: CPU, heat and DSP effect on the mini, how it looks on the HDMI screen. Stop after the test: photo/video "Framed" and any wider use wait for Roy's OK.

**0.10.18a1 (Launchpad set-up resent in the first minute; Roy's boot test 2026-12-20; WAITING FOR ROY'S MINI TEST, TESTING.md "0.10.18a1").** **0.10.16a2 optional start-at-login agent (Roy chose A, 2026-12-19; WAITING FOR ROY'S MINI TEST, TESTING.md "0.10.16a2"). Branch claude/project-thread-kwokmi, on top of the gig watch branch.** Scripts only. Nothing is enabled until Roy runs `macmini.sh autostart on`.

**0.10.15a1 gig watch + stuck-stop fix (0.10.13a1 never started on the mini: a stuck old BIOME blocked it) (Roy chose "Both" on the gig readiness card, 2026-12-19; WAITING FOR ROY'S MINI TEST, TESTING.md "0.10.13a1").** Branch claude/project-thread-ydppgx, off main 0.10.12a1. Adds `biomectl.sh watch` / `macmini.sh watch` (keeps BIOME running, restarts it if it ends; Ctrl-C or `stop` ends it). Scripts only. Review and checklist: /mnt/project-files/gig/gig-readiness.md. Merge only after his test.

**0.10.12a1 ORBITAL OR-I3 (with the Line in fix 0.10.11a1) (links, scenes, restore, player guide; Roy: "do last stage" 2026-12-19; WAITING FOR ROY'S LISTENING TEST ON THE MAC MINI, TESTING.md "0.10.10a3").** Branch claude/project-thread-3d4l1x, off main (OR-I2 merged as PR #25 after Roy's test, plus the Line in fix). Python only, no extra DSP. This finishes the ORBITAL interaction plan.

**0.10.11a1 (fix: Shift + Fixed Length = PRISM Line in did not work with the Instruments page open; WAITING FOR ROY'S TEST, TESTING.md "0.10.11a1").**

**0.10.10a2 ORBITAL OR-I2 (Touch Stick/Split and chains; Roy approved 2026-12-19; WAITING FOR ROY'S LISTENING TEST ON THE MAC MINI, TESTING.md "0.10.10a2").** Branch claude/project-thread-3d4l1x, off main 25e851f (OR-I1 0.10.10a1 merged as PR #24 after Roy's mini test, "all good"). Python only, no extra DSP. OR-I3 (links, scenes, manual) needs a separate OK.

**0.10.10a1 ORBITAL OR-I1 (slow Pull between objects, Calm, softer collision touch; Roy approved OR-I1 and OR-I2 on 2026-12-19, one stage at a time; WAITING FOR ROY'S LISTENING TEST ON THE MAC MINI, TESTING.md "0.10.10a1").** Branch claude/project-thread-3d4l1x, off main (0.10.9a4). Python only, no extra DSP. Next after his OK: OR-I2 (Touch behaviours Stick/Split and chains). OR-I3 needs a separate OK. Note for OR-I2: the Launchpad Pro left_1, left_2 and left_8 are shared buttons, so Touch goes on a Shift combination, not left_2 as the proposal said.

**0.10.9a4 RESONANCE RS-K3 (Evolve and Follow; Roy approved all three stages 2026-12-19; WAITING FOR ROY'S LISTENING TEST ON THE MAC MINI, TESTING.md "0.10.9a4").** Branch claude/project-thread-0myr99, off main 5480f07 (kits and patterns 0.10.9a1 to a3 merged as PR #22 after Roy's mini test). Python only. This is the last stage of the Rhythm depth proposal (/mnt/project-files/depth/resonance-rhythm-v2.md); manual PDF rebuild waits. Not tested: how it sounds on the mini.

**0.10.9a3 (RS-K2 patterns; WAITING FOR ROY'S TEST, TESTING.md "0.10.9a3"). 0.10.9a2 (kits louder; waiting for his test). 0.10.9a1 RESONANCE RS-K1 (kits, row levels and mutes, Kit tone; Roy approved all three stages one at a time on 2026-12-19; WAITING FOR ROY'S LISTENING TEST ON THE MAC MINI, TESTING.md "0.10.9a1").** Branch claude/project-thread-0myr99, off main 0.10.8a1 (60dd8e4). Classic kit is the default and unchanged. No new DSP. Not tested: how the kits sound, on the mini. RS-K2 (patterns) and RS-K3 (Evolve) wait for Roy's OK after this test. Proposal: /mnt/project-files/depth/resonance-rhythm-v2.md.

**0.10.8a1 MYCELIUM stage 3b (MY-T3b: Shared bloom, Texture; Roy approved 2026-12-19; WAITING FOR ROY'S LISTENING TEST ON THE MAC MINI, TESTING.md "0.10.8a1").** Branch claude/mycelium-bloom-3b-0001, off main 0.10.7a2 (19e9859). Both settings default 0; a wash voice exists only while Shared bloom is above 0. Not tested: how it sounds and the DSP, on the mini. After this MYCELIUM is finished (player guide and manual notes remain; the PDF rebuild waits). Proposal: /mnt/project-files/depth/mycelium-stage3b.md.

**0.10.7a2 (Launchpad: hold a species button and press up or down to step that strip's species; WAITING FOR ROY'S TEST). 0.10.7a1 MYCELIUM stage 3a (MY-T3a: Grain shape, Hold, Drift, Pair; Roy approved 2026-12-19; WAITING FOR ROY'S LISTENING TEST ON THE MAC MINI, TESTING.md "0.10.7a1").** Branch claude/mycelium-grains-3a-0001, off main 0.10.5a2 (e4b6dfb). All four settings default off; a separate full grain voice is used only when one is on. Not tested: how it sounds and the DSP, on the mini. Stage 3b (shared bloom, Texture knob) waits for Roy's OK. Proposal: /mnt/project-files/depth/mycelium-stage3.md.

**0.10.6a4 (global Tempo, Key and Scale; Roy chose it 2026-12-19; WAITING FOR ROY'S TEST, TESTING.md "0.10.6a4"). 0.10.6a3 (Tempo, Key, Scale knobs on the Instruments page, strip 2; WAITING FOR ROY'S TEST, TESTING.md "0.10.6a3"). 0.10.6a2 (Roy's notes on a1, which passed: PRISM Delay feedback back, global knobs on the Instruments page, Shift + Fixed Length = PRISM Line in; WAITING FOR ROY'S TEST, TESTING.md "0.10.6a2"). 0.10.6a1 sparse Launch Control XL 3 layout (Roy approved 2026-12-19, PRISM option A; proposal /mnt/project-files/lcxl/lcxl-sparse-proposal.md; WAITING FOR ROY'S TEST ON THE MAC MINI, TESTING.md "0.10.6a1"). Mapping files plus a KNOB_LAYER switch; no sound change. Cheat sheets: /mnt/project-files/lcxl/lcxl-cheat-sheets.md. Branch claude/project-thread-aolxea (off main 0.10.5a2). Decisions I took where Roy had not answered the open questions: SEDIMENT middle knob = Scatter; RESONANCE has no Shift layer (Ratchet and Dropout on the screen); Mute stays on lower 8.**

**0.10.5a2 (lighter synths: plain/warm/full voices per organism, because the Warmth and Layers filters ran even at 0 and Roy saw 3 DSP peaks over 100%; WAITING FOR ROY'S MINI TEST, TESTING.md "0.10.5a2"; PR #18 stays open, not merged). 0.10.5a1 MYCELIUM stage 2 (MY-T2: Hum, Mist body, Haze, Grit, layer budget; Roy approved 2026-12-19; WAITING FOR ROY'S LISTENING TEST ON THE MAC MINI, TESTING.md "0.10.5a1").** Branch claude/mycelium-hum-stage2-0001, off main 0.10.4a2 (b44b119). All new settings default 0. Not tested: how it sounds and the DSP, on the mini. MY-T3 (grain shapes, shared bloom, Texture knob) waits for Roy's OK. Proposal: /mnt/project-files/depth/mycelium-hum-mist-stage2.md.

**0.10.4a2 (fix: 0.10.4a1 left MYCELIUM silent, the engine did not list the new `warm` setting; test added). 0.10.4a1 MYCELIUM warmth, stage 1 (MY-T1; Roy approved 2026-12-18; WAITING FOR ROY'S LISTENING TEST ON THE MAC MINI, TESTING.md "0.10.4a1").** Branch claude/project-thread-pxexdn, off main 0.10.3a12 (cba245b). Done: Warmth setting (default 0 = old sound) softening Bloom, Drone and Mist; synthdefs rebuilt; presets carry the setting; offline render check. Not tested: how it sounds and the DSP, on the mini. Stages MY-T2 (hum layers, Mist body) and MY-T3 (grain shapes, shared bloom, Texture knob) each wait for Roy's OK. Proposal: /mnt/project-files/depth/mycelium-warmth-stage1.md.

**0.10.3a12 (Latch starts on; WAITING FOR ROY'S TEST, TESTING.md "0.10.3a12"). 0.10.3a11 (scene recall: a kept extra that cannot run twice, SEDIMENT, now gets its living state; log lines on scene save and recall; WAITING FOR ROY'S TEST, TESTING.md "0.10.3a11"). 0.10.3a10 (scene recall fix: a fossil loaded again was freed by the delayed free of the old one; warning when a scene is saved before its fossil file exists; WAITING FOR ROY'S TEST, TESTING.md "0.10.3a10"). 0.10.3a9 SD-L4 part 2: fossils replay their loop, loops in presets and scenes, player guide docs/SEDIMENT-loops-guide.md (WAITING FOR ROY'S TEST, TESTING.md "0.10.3a9"). Stage 3 (PR #15) merged 2026-12-18; Morph (a8) approved by Roy. 0.10.3a8 SD-L4 part 1: Morph (Shift + Latch, then a pad; WAITING FOR ROY'S TEST, TESTING.md "0.10.3a8"). Stage 3 (0.10.3a7) tested by Roy, PR #15 open. Rest of stage 4 (fossils remember their loop, loops in scenes and presets, manual notes) next. 0.10.3a7 SD-L3 (loop modes ping-pong and wander, Loop speed, Loop drift; WAITING FOR ROY'S LISTENING TEST, TESTING.md "0.10.3a7"; Morph left out for his decision; SD-L4 waits). 0.10.3a6 SD-L2 (seam crossfade, musical lengths, Half/Double, Snap; WAITING FOR ROY'S LISTENING TEST, TESTING.md "0.10.3a6"; SD-L3 and SD-L4 wait for his OK). 0.10.3a5 (Shift + Clear chooses which loop is edited). 0.10.3a4 (Shift + arrow log lines; works on the Controls view). 0.10.3a3 (Roy: Shift + arrows edit the loop; the loop lights as one stretch). 0.10.3a2 (Roy: edit loops on the Launchpad: Shift + the left column). 0.10.3a1 SD-L1 (SEDIMENT loop handles and Hold this loop; Roy 2026-12-17: "yes" to the loop-control proposal, stage 1). WAITING FOR ROY'S LISTENING TEST ON THE MAC MINI (TESTING.md "0.10.3a1"). Stages SD-L2 (crossfade, musical lengths), SD-L3 (direction, speed, drift, morph) and SD-L4 (fossil loops, scenes, manual) each wait for his OK.** Branch claude/project-thread-2b3zst, off main 0.10.2a3. Done: start/end handles on Launch Control strips 5 and 6 with glided edits, Hold this loop (copy-out to a fossil slot), 10 new tests (1045 in all pass in the cloud). Not tested: how it sounds and the DSP, on the mini; no real audio server was available in this cloud session.

**0.10.2a3 PRISM-G3 (Lens amount, Instrument heard direct, Soft lens preset, guide). WAITING FOR ROY'S LISTENING TEST (TESTING.md "0.10.2a3"). Stage 3 is the last PRISM depth stage. 0.10.2a2 approved by Roy on the mini (PR #10 open to merge it).**

**0.10.2a2 (Roy 12-17: a1 smooth Freeze "much better", mini dropouts; "go ahead" on stage 2): Freeze cap (4 full, rest lite) and PRISM-G2 gentler blends (Blend Gentle/Classic, Blend time). WAITING FOR ROY'S LISTENING TEST (TESTING.md "0.10.2a2"). Stage 3 (Lens amount, instrument Blend balance, manual) waits for his OK.**

**0.10.2a1 PRISM-G1 (stage 1 of the PRISM depth proposal, approved by Roy 2026-12-17): smooth, slow Freeze with a "Freeze: Classic" switch and a Freeze time. WAITING FOR ROY'S LISTENING TEST ON THE MAC MINI (TESTING.md "0.10.2a1"). Stage 2 (wet/dry, softer curve, Blend time) and stage 3 (Lens amount, instrument Blend balance, manual) wait for his OK.** Branch claude/project-thread-6e8nf0, off main 0.10.1a21. Done: the smooth Freeze synth, two settings, presets (Warm halo new, Frozen halo kept classic), tests (1025 pass in the cloud), a real-server DSP check. Not tested: how it sounds, on the mini; DSP measured in the cloud only.

**0.10.1a21 (USB start: Mac setting opened directly when chosen, full scsynth output logged, one retry after fallback). 0.10.1a20 (automatic audio reopens limited; reopens listed in the report). 0.10.1a19 (Restart BIOME button on the System page; 0.10.1 merged into main as PR #7). 0.10.1a18 (big recalls do not overlap; Audio buffer setting; LC scene buttons removed). 0.10.1a17 (Reopen audio first on the System page). 0.10.1a16 (panic reopen: hold All off, iPad button; extras told after a restart). 0.10.1a15 (scene recall during a fade is held). 0.10.1a14 (USB start tries 3 times; level trims measured, unchanged). 0.10.1a13 (System page: one Screen button, Advanced settings hidden). 0.10.1a12 (scenes on the Launch Control: Solo and Mute buttons step previous/next). 0.10.1a11 (PRISM Hear on the Launchpad: Shift + top row). 0.10.1a10 (diagnostics report refreshes every 30 s with a running summary). 0.10.1a9 (PRISM band synths start 60 ms apart; USB start retried once). 0.10.1a7 (tick KeyError after scene recall fixed, stale ids skipped; test added). 0.10.1a6 (Roy could not find the diagnostics report): report in ~/BIOME/logs on the mini, `macmini.sh diagnostics`, /diagnostics on the iPad page; main merged in. WAITING FOR ROY'S TEST.** 

**0.10.1a22 (Clear + scene button clears a scene; iPad Clear). 0.10.1a21 (USB start: Mac setting opened directly when chosen, full scsynth output logged, one retry after fallback). 0.10.1a20 (automatic audio reopens limited; reopens listed in the report). 0.10.1a19 (Restart BIOME button on the System page; 0.10.1 merged into main as PR #7). 0.10.1a18 (big recalls do not overlap; Audio buffer setting; LC scene buttons removed). 0.10.1a17 (Reopen audio first on the System page). 0.10.1a16 (panic reopen: hold All off, iPad button; extras told after a restart). 0.10.1a15 (scene recall during a fade is held). 0.10.1a14 (USB start tries 3 times; level trims measured, unchanged). 0.10.1a13 (System page: one Screen button, Advanced settings hidden). 0.10.1a12 (scenes on the Launch Control: Solo and Mute buttons step previous/next). 0.10.1a11 (PRISM Hear on the Launchpad: Shift + top row). 0.10.1a10 (diagnostics report refreshes every 30 s with a running summary). 0.10.1a9 (PRISM band synths start 60 ms apart; USB start retried once). 0.10.1a7 (tick KeyError after scene recall fixed, stale ids skipped; test added). 0.10.1a6 (Roy could not find the diagnostics report): report in ~/BIOME/logs on the mini, `macmini.sh diagnostics`, /diagnostics on the iPad page; main merged in. WAITING FOR ROY'S TEST.** 

**0.10.1a28 (scene recalls start instruments in a planned order; WAITING FOR ROY'S TEST). 0.10.1a27 (macOS default: no device buffer set). 0.10.1a26 (Audio buffer 'card's own' experiment for the line-in distortion). 0.10.1a25 (Line in rate logged and checked when switched on). 0.10.1a24 (PRISM Clear works again). 0.10.1a23 (rate warning also when audio fails to start). 0.10.1a22 (Clear + scene button clears a scene; iPad Clear). 0.10.1a21 (USB start: Mac setting opened directly when chosen, full scsynth output logged, one retry after fallback). 0.10.1a20 (automatic audio reopens limited; reopens listed in the report). 0.10.1a19 (Restart BIOME button on the System page; 0.10.1 merged into main as PR #7). 0.10.1a18 (big recalls do not overlap; Audio buffer setting; LC scene buttons removed). 0.10.1a17 (Reopen audio first on the System page). 0.10.1a16 (panic reopen: hold All off, iPad button; extras told after a restart). 0.10.1a15 (scene recall during a fade is held). 0.10.1a14 (USB start tries 3 times; level trims measured, unchanged). 0.10.1a13 (System page: one Screen button, Advanced settings hidden). 0.10.1a12 (scenes on the Launch Control: Solo and Mute buttons step previous/next). 0.10.1a11 (PRISM Hear on the Launchpad: Shift + top row). 0.10.1a10 (diagnostics report refreshes every 30 s with a running summary). 0.10.1a9 (PRISM band synths start 60 ms apart; USB start retried once). 0.10.1a7 (tick KeyError after scene recall fixed, stale ids skipped; test added). 0.10.1a6 (Roy could not find the diagnostics report): report in ~/BIOME/logs on the mini, `macmini.sh diagnostics`, /diagnostics on the iPad page; main merged in. WAITING FOR ROY'S TEST.** 

**0.10.1a5 (Roy: an instrument selector on the iPad): tap the instrument name on the page to open it. WAITING FOR ROY'S TEST (TESTING.md "0.10.1a5"). 0.10.1a4 is waiting for Roy's check too.**

**0.10.1a4 (Roy: internal errors 92, KeyError 'resonance.coupling'; asked for a diagnostics recorder): fixed an instrument behind the front one setting the front one's parameters; flight recorder with System-page summary and report file. WAITING FOR ROY'S TEST (TESTING.md "0.10.1a4").** 0.10.1a3 was tested by Roy: better (DSP 37% average, 113% peak in a MYCELIUM + PRISM scene).

**0.10.1a3 (Roy's heavy scene crackled: DSP 67%, peak 128%, 62 internal errors): PRISM's operations run in pausable band synths; the System page shows the latest internal error. WAITING FOR ROY'S TEST (TESTING.md "0.10.1a3").** 0.10.1a2 below.

**0.10.1a2 (Roy: "all yes" to the proposal; RESONANCE defaults to Rhythm mode; USB audio dropout watchdog and Reopen audio button) WAITING FOR ROY'S TEST (TESTING.md "0.10.1a2"). Next, one build at a time: PRISM Hear on the Launchpad, PRISM trim, scenes on Launchpad X and Launch Control, System page tidy, level trims.**

**Tidy-up 0.10.1 (Roy, 2026-12-14): proposal /mnt/project-files/tidy/tidy-proposal.md. 0.10.1a1 (top bar fits at 800x480 with a background instrument) WAITING FOR ROY'S LOOK (TESTING.md "0.10.1a1"). Larger items wait for Roy's answers on the proposal.** Cloud: 981 tests (one PRISM CPU threshold read 40.8% against 40 on the slow cloud machine); 25-minute five-instrument mixer soak passed (598 screen actions, no errors, worst DSP peak 58.8%).

**Mixer stage 0.10.0 FINISHED (final build = 0.10.0a12, approved by Roy on the mini 2026-12-14).** Branch claude/project-thread-k4px0j, not merged (merged into main 2026-12-14 with Roy's approval). Built: five instruments at once (front, background and up to three extras, `MAX_PLAYERS` 5, engine 10 lanes), a mixer (level, mute, solo per instrument; Instruments page on the Launchpad, Launch Control strips 1-6, screen tiles, iPad Mixer view), tap to start or stop an instrument and a selector row, DSP budget (new instrument refused above 60%, warning above 50%, newest extra fades at 80% for 5 s, scene check before a recall), input mode (stereo, input 1, input 2, mixed, automatic default), PRISM per-instrument "Hear" ticks and default Instrument source, scenes that store extras, the mixer and living state of extras, scene recalls that keep extras present in both scenes and crossfade the rest, SEDIMENT held samples kept across role changes, a "Recall path" log line per recall, presets on the Launchpad, sample-rate warning.
Known items: during a scene change at DSP peaks (up to about 60%) one MYCELIUM voice is usually lost briefly and returns by itself (accepted by Roy; new instruments already start staggered). Level trims (SEDIMENT +4 dB, ORBITAL and RESONANCE +1.5 dB) are first guesses. PRISM tick boxes are on the screen and iPad only, not the Launchpad. PRISM baseline cost (about 18% on the mini) could be trimmed with per-band paused synths; not needed so far. Only one scene bleed at a time; with "Scenes keep what's alive" off the front and background pair uses the plain glide.

Earlier milestone notes follow.

**PRISM 0.9.0rc2 (bleed without a second PRISM copy: kept and morphed), WAITING FOR ROY'S TEST (TESTING.md "PRISM bleed without a second copy"). 0.9.0rc1 (presets, 45% guard): presets brilliant per Roy. 0.9.0a9 approved; 0.9.0a10 (iPad Line in, switches) reported fine. PR-E and RESONANCE Strike with Input approved/working per Roy. PR-D approved (0.9.0a6). PR-C approved (0.9.0a5). Open: PRISM trim (baseline 18% on the mini) awaits Roy's yes.**
Roy approved PR-B (0.9.0a3) on 2026-12-13 and will send the PR-B DSP numbers with this test. Built: pad
columns 5-8, Movement knobs (middle row), Tempo (Shift layer strip 5). Cloud checks: unit tests (941 or so),
offline renders per operation, a real-server test of all eight operations (bounded). CPU in the cloud is
about three times PR-B (12-17% against 5%): to watch on the mini; trimming ideas if needed (drop the
second FFT chain by sharing, fewer scatter grains, smaller ring buffers).

**PRISM PR-B: Freeze, Stretch, Pitch shift (0.9.0a3), WAITING FOR ROY'S TEST (TESTING.md "PR-B").**
Roy approved PR-A (0.9.0a2) on 2026-12-13. Built: per-band operations (pad columns 1-4), velocity and
pressure intensity, Shift knob layer (top knobs are intensity now; Source level, Output level, Band
shift, Sound speed, band 8 level moved to layer 2), Solo on Pro MK3 left_4. Cloud checks: unit tests,
offline renders (levels within 3 dB, pitch accurate), a real-server test of every operation (bounded)
and CPU (about 5% in the cloud for every operation; the mini is the real check). RESONANCE live-input
question (same In.ar ordering bug as PRISM PR-A) is still open with Roy.

**PRISM PR-A: separation (0.9.0a2; a1 had a silent line in, fixed with InFeedback), WAITING FOR ROY'S TEST (TESTING.md "PR-A").** Branch
claude/project-thread-k4px0j, off RESONANCE 0.8.0 (o4asuv). Roy approved the PRISM proposal on
2026-12-12 and added line-in running as well as, or instead of, the instruments (source switches:
Sound, Line in, Instrument; DESIGN_SPEC R17). Built: eight bands from a looped library sound or the
line in, with per-band level, mute, solo and position; the picture; the Launchpad and Launch Control
maps; engine meters. The Instrument source (PR-D) is wired in the SynthDef but not offered. Cloud
checks: unit tests, an offline render showing the bands sum flat and separate at 24 dB/octave, and a
real-server test of the SynthDef (heard, bounded, ends). Plan (PRISM proposal): PR-B Freeze, Stretch,
Pitch shift and a CPU check on the mini; PR-C Smear, Pulse, Scatter, Regenerate; PR-D the lens over
the background instrument (Blend, Replace); PR-E scenes, phone page, shift layer; PR-F presets, soak,
guide. After PRISM: the mixer stage (Instruments page level and mute per instrument, four or five
instruments at once; the engine has four lanes today).

**Earlier (merged from main):**

**RESONANCE 0.8.1: Rain, Rain density and Silence all reaches the background.** Roy (12-12) said yes to both
open items. **Rain** (Rhythm mode only): a sparse random scatter of tiny kit hits under everything,
never recorded into the loop, working with or without a loop; Rain is how loud the drops are (0 is
off, the default), **Rain density** how often they fall (about one every three seconds up to eight a
second, at most three per pass). Both are on knob layer 2, strip 8 top and middle (Launch Control
Shift: Global energy becomes Rain, Random variation becomes Rain density), in Controls > Rhythm and in
the Spiders preset. **Silence all** (Launch Control upper 7 and a new "Silence all" chip on the screen
and phone) now also silences the background instrument and says so on screen. The Pro MK3 Clear button
keeps its jobs (clear the loop in Rhythm mode; arm "silence one object"). WAITING FOR ROY'S TEST.


**RESONANCE is FINISHED (0.8.0, same code as 0.8.0rc1).** Roy approved RS-A to RS-F on the mini on
2026-12-12; DSP stays around 8-10% with two instruments running. Open items: a recorder node
left after the one-hour cloud soak: not a leak, the simulated hands had pressed Record and left a
line-in recording running (it sat before the master in the server's node tree; the master recorder
sits after it); the soak now stops it at the end; whether front Clear should stop
the background instrument; Rain and Density not built. Roy's next idea: use the Instruments page
to mix and mute all four engines at once (proposal needed; the engine has four lanes).

**RESONANCE RS-F: release candidate (0.8.0rc1).** Roy approved RS-E (0.8.0a10) on 2026-12-12.
Built: **eight factory presets** (presets/resonance: Glass garden, Dry wood, Bowed metal, Stone
hall, Strings and bells, Kit tight, Kit developing, Spiders; a test recalls each, checks every
value is in range and plays it safely); **Launch Control knob LEDs wear the voice colour** (strips
1-4 take the selected object's material colour; in layer 2 they show what they now control:
Stone, rhythm orange, sample silver, Tempo/Key/Scale violet); **soak mode `--resonance`**
(RESONANCE in front with MYCELIUM behind, swapping ORBITAL in and out every 90 s); engine fix:
a synth that freed itself on silence is forgotten on /n_end, so later sets and releases are no
longer sent to dead nodes (the soak showed "Node not found" errors); **player's guide**
docs/RESONANCE-player-guide.md (the full manual PDF is on PR 3's branch and is not rebuilt here:
RESONANCE, ORBITAL and the gig features still need adding to it). Cloud checks only: soak figures
in TESTING.md. Cloud one-hour soak (`--resonance --record`, JACK dummy, not a hearing test): 60 minutes, RESONANCE
in front with MYCELIUM, then ORBITAL, swapping every 90 s; 1028 screen actions; 0 late messages,
0 internal errors, no server errors; worst control pass 14.8 ms, worst DSP peak 54.9%; memory 31.9
to 36.0 MB; most synths 55 (limit 104); output peak 0.024 at master -30 dB; the master recording
file was the right size (1040 MB). One thing left over: the master recorder's node was still on
the server at the end of that hour-long recording (not seen in three-minute runs; ORBITAL
recording passes); worth watching, not RESONANCE. 44 sets arrived after a synth had freed
itself (harmless, now counted not failed). WAITING FOR ROY'S TEST (TESTING.md "RS-F"). Roy's question whether the front
Clear should also stop the background is still open (behaviour unchanged).

**RESONANCE RS-E: the loop develops by itself (0.8.0a10).** Roy approved RS-D (0.8.0a9) on
2026-12-12. Built (playback only, so the loop you played is never changed and Development 0
plays it exactly): **Development** (Launch Control strip 8 bottom, Controls > Rhythm) scales
five effects, each with its own amount: Ratchet (a hit splits into 2-4 fast repeats),
Dropout (hits sometimes missing), Displacement (hits arrive late by a slowly drifting amount,
off and back on the beat), Glitch (stutters, and sudden gaps of half a beat or a beat) and
Crawl (a hit sets off a short run across neighbouring objects, quieter each step). Extra hits
wait in a bounded queue (24). **Knob layer 2** (Launch Control Shift, held, or a quick tap
latches it, as in ORBITAL): strips 1-4 top Ratchet, Dropout, Displacement, Glitch; strip 1
middle Crawl. Bring it back: Pro MK3 Shift + Quantise, or the screen/phone "Develop N% (reset)"
chip. The screen's info shows Development. Not built: Rain and Density (left for RS-F if Roy
wants them). Roy then approved a control map (control-map-proposal.md) and asked for a louder background:
**knob layer 2** now covers strips 1-4: top Ratchet, Dropout, Displacement, Glitch; middle Crawl,
Sample slice length, Sample slice start, Tempo; bottom Stone level, Key, Scale, Loop level
(screen info shows "KNOB LAYER 2"); Launch Control upper 7 silences everything, upper 8 resets
Development; the Launchpad row under the grid sets Development 0-100% in eight steps in Rhythm
mode, and mutes materials 1-6 otherwise. **Background level** (bed.level) now goes up to +6 dB
(was 0): lane amp limit 2.0 in engine.py and biome_lane.scd (rebuilt); default stays -6 dB; the
master limiter still guards the ceiling. WAITING FOR ROY'S TEST (TESTING.md "RS-E").

**RESONANCE RS-D layout fix (0.8.0a9).** Roy tested the Pro MK3 loop buttons: labels did not
match jobs. New layout, matching the labels: Shift + Record (left_8) turns Rhythm mode on and
off; in Rhythm mode Record (left_8, Launch Control Record) records the loop; Clear (left_3)
clears the loop (Shift + Clear: silence one object); Duplicate (left_4) toggles Coupling off
and on (Roy: he starts rhythms with it off, so Rhythm mode now switches Coupling off when it
turns on and restores it when it ends); Quantise (left_5) steps Free / 1/16 / 1/8 / 1/4 /
1 bar (new `resonance.loop_quantise`, replaces Loop timing, default 1/16); Fixed Length
(left_6) steps the loop 1 / 2 / 4 bars (shorter folds hits back in). The screen and phone
show Quantise, Length and a Double loop chip (copies the loop into a second half, 1 to 2 to
4 bars), and the info text names the current settings. WAITING FOR ROY'S TEST (TESTING.md
"RS-D" item 2 onward).

**RESONANCE RS-D fix: the Record buttons record the loop (0.8.0a8).** Roy tested 0.8.0a7:
the kit pads "play and sound good", but Record made no loop. Cause: he pressed the buttons
*labelled* Record (Launchpad Pro MK3 left_8, Launch Control "Record"); those are the shared
master-recording buttons (global.json), while the loop's Record sat on left_4 (labelled
Duplicate on the Pro MK3) and lower button 5. The top-bar REC on the mini's screen is the same
master recording (it writes a WAV to BIOME Recordings), not the loop. Fix: in Rhythm mode
(and not on the Samples page) RESONANCE takes those two physical Record buttons for the loop
(`intercept_shared`); the master recording stays on the screen's REC and the phone's Rec;
with Rhythm off nothing changes. The old loop buttons still work. WAITING FOR ROY'S TEST
(TESTING.md "RS-D").

**RS-D (0.8.0a7)**: see below and CHANGELOG.

**RESONANCE RS-D: Rhythm mode, the loop (0.8.0a7).** Roy approved RS-C (0.8.0a6) on
2026-12-11 ("approved"). Built: **Rhythm mode** (Pro MK3 left_5, Launch Control lower
button 4, screen/phone button, Controls > Rhythm): the sculpture becomes a kit by row, top
to bottom ticks (metal, an octave up), snaps (glass), blocks (wood), kicks (membrane, an
octave down), all short and damped (`KIT` in resonance.py), levels lifted 1.6 times; the
objects show their kit colours and Shift + pad cannot change materials in it. **Loop**
(`biome/instruments/resonance_rhythm.py`, pure bookkeeping): Record (left_4, lower button 5,
screen) then play pads; the loop length is 1, 2 or 4 bars (Loop length) on BIOME's own
Tempo (40-200 bpm, track left/right on the Launch Control, Shift + them 10 bpm; Controls);
Record again stops and the loop keeps playing; Record while a loop plays adds to it (overdub,
a hit is not played back in the pass it was played); **Loop timing** (strip 7 bottom) keeps
your own timing (1) or snaps hits to sixteenths (0), default 0.4; Loop level (strip 7
middle); Clear loop (left_6, lower button 6, or Shift + Record). Replayed hits go through the
same strike path, so Coupling, the sample strike and Freeze apply. Rhythm off pauses the loop
(kept); on resumes. Scenes keep the loop. The picture shows a progress line above the grid
(red while recording) and Rhythm, Record, Clear loop buttons; the phone page too. Not in
RS-D: generative development (ratchets, dropout, drift, glitch, crawling energy, a
Development knob) is RS-E; the Shift knob layer arrives with it; no metronome click (the
Record button blinks while recording). Cloud: tests including a real-server render of the
four kit rows (short, bounded); no hearing test. WAITING FOR ROY'S LISTENING TEST
(TESTING.md "RS-D").

**RS-C (0.8.0a6)**, approved by Roy 2026-12-11: see CHANGELOG.

**RESONANCE RS-C follow-up 3: hear the sample, input sensitivity (0.8.0a6).** Roy on 0.8.0a4:
with Input strikes and Live input on the pads play themselves in a random pattern, still
wood and metal ("kind of cool"), and he never hears the sample. Findings: (1) the pattern is
the mic's room noise crossing the strike threshold, with Coupling passing each strike to
neighbours and Live input making ringing objects sing with the noise: intended in effect, but
the threshold was fixed (0.02 and 2.5 times the background); it is now **Input strike
sensitivity** (strip 5 middle; default 0.4: level 0.078 and 3 times the background, stricter
than before). (2) Sample strikes did use the sample (pad, neighbour and input strikes all go
through one path), but only as the *exciter* of the resonators: a random 20-140 ms slice
rang the wood or metal, and a speech slice then sounds like the material, never like the
speech. Now the slice is also heard as recorded: **Sample heard in the strike** (default
0.7, strip 5 bottom), **Sample slice length** (0.03-1.5 s, default 0.3) and **Sample slice
start** (default 0, the beginning of the clip; Random variation moves it). Cloud only: real
server renders show the dry slice adding to the strike; no hearing test. WAITING FOR ROY'S
TEST (TESTING.md "RS-C", items 2 and 3).

**RESONANCE RS-C follow-up 2: choosing the strike sample (0.8.0a5).** Roy: "Not clear how
you select which sample is selected". The mechanism already existed (Samples page: tap a
sound, then the "Use for Strike" button; the "Sound for:" row shows the chosen one) but
nothing on RESONANCE's own screens said so. Now the picture's side text always says what
strikes the objects ("Struck with: click" or "sample Pulse (change: Samples page)"), the
Strike with knob is named "Strike with (Sample: choose it on the Samples page)", and the
message when it is switched to Sample says how to change it. No behaviour change. WAITING
FOR ROY'S TEST (TESTING.md "RS-C", item 2).

**RESONANCE RS-C follow-up: Input strikes (0.8.0a4).** Roy tested RS-C ("most seems to
work, not clear on how to make live input a strike"). Live input as built only adds the
input to objects that are already ringing, frozen or bowed; it cannot strike. Added a
separate switch **Input strikes the selected object** (off at start; Launch Control lower
button 3 or Controls, Sources): a sudden rise in the input level (at least 0.02 and 2.5
times the recent background, polled at the input meter's 20 times a second, so up to about
50 ms late) strikes the object last chosen (tap any pad to choose), harder when louder, at
most about 6 a second. Labels clarified: "Live input: rings objects that sound". Not
switchable from the phone page. Cloud: tests; no hearing test. WAITING FOR ROY'S TEST
(TESTING.md "RS-C", item 3).

**RESONANCE RS-C: more sources (0.8.0a3).** Roy approved RS-B 2026-12-11 ("Passed and
Approved"). Built: three more materials (Membrane, String, Stone; six in all, the Shift +
pad press cycles through them; upper buttons 1-6 mute one; faders 1-5 the levels of the
first five, Stone's level is on the Controls page); **Strike with** Click or Sample (a
slice of a library sound strikes the object, chosen on the Samples page under the slot
"Strike sound", default Pulse.wav; Launch Control lower button 2; the click is used until
the sound is loaded); **Live input** (off at every start; lower button 1 or Controls page
"Sources"; level on strip 5 top; it also excites every object that is ringing, frozen or
bowed, so a frozen object sings along with what comes in; a message advises headphones;
limited by a high-pass filter and a limiter in the synth; the phone page cannot switch it);
**the phone and iPad page draws and plays the sculpture** (tap, hold to bow, Material,
Silence, Freeze) and scenes keep the materials as before. New SynthDef
`biome_res_modal_s` (sample strike); `sc/build_synthdefs.scd` now accepts a file that gives
an Array of SynthDefs. Not done: input excites only objects that already ring (no always-on
listeners: 16 live filter banks would cost CPU on the mini; a load check comes in RS-F).
Cloud: tests including the real server (all six materials, sample strike, bow, freeze);
the page was checked in a desktop browser; no hearing or iPad test. WAITING FOR ROY'S
LISTENING TEST (TESTING.md "RS-C").

**RS-B (0.8.0a2)**, approved by Roy 2026-12-11: see CHANGELOG.

**RESONANCE RS-B: coupling, bowing, Freeze (0.8.0a2).** Roy approved RS-A 2026-12-11
("that is passed, seems to work well") but did not understand the damp control: the screen
button "Damp" and Clear + pad stop ONE object's ring at once, while the "Damping" knob is
something else (how fast and how dark new strikes fade). Fixed in wording: the button is
now "Silence", the log says "silenced", the knob is "Damping (shorter, darker ring)".
Built: Coupling (a strike moves its four neighbours, passed on and dying out: first hop
Coupling, later hops Energy transfer, speed Energy movement; at most 4 hops, no ping-pong,
16 sympathetic strikes a second, 32 queued; default Coupling 0.35 so it is audible
straight away), bowing (hold a pad and press harder: Pro MK3 pressure, a resting finger
under 15 % does nothing; on the screen holding bows gently after 0.3 s), Freeze (Pro MK3
left_7, Launch Control Play, screen button: everything rings on, new strikes too), strip
middle row Energy movement, Coupling, Energy transfer, Modulation depth, strip 8 Global
energy and Random variation, travelling pulses on the picture. Deferred to RS-D: the Shift
knob layer (it is the natural home for the Rhythm controls). Cloud: 828 tests including the
real server (bow, hold, ceiling); no hearing test. WAITING FOR ROY'S LISTENING TEST
(TESTING.md "RS-B").

**RS-A (0.8.0a1)**, approved by Roy 2026-12-11: see CHANGELOG.

**RESONANCE RS-A: the sculpture (0.8.0a1).** Roy approved the RESONANCE proposal
(`/mnt/project-files/resonance/resonance-proposal.md`, six milestones RS-A to RS-F) on
2026-12-11 and chose to start RS-A; GIG-D (0.7.0a7) is the base, tested by Roy as "working
well". Built: `biome/instruments/resonance.py` (16 objects as 2 x 2 pad blocks; pitch from
Key and Scale, bottom-left lowest, each row up four notes higher; Wood, Glass or Metal per
object; strike place from which of the four pads, velocity = strength; Shift + pad changes
material; Clear then pad damps; Launch Control strips 1-4 and faders 1-3 as in the mapping
note; upper buttons 1-3 mute a material), SynthDef `biome_res_modal` (six-mode modal bank,
DynKlank, gated, frees itself), the screen picture (nodes and links, Material and Damp
buttons), the mapping file, scenes save and restore materials. Not in RS-A: coupling,
bowing, Freeze, phone page, external audio, Rhythm mode (RS-B to RS-E). Small decisions:
16 objects as 2 x 2 blocks (proposal default 1); default materials by row (glass, metal,
wood, wood from the top); RESONANCE stays between PRISM and the end of the selector as
before. Cloud: 817 tests plus the real-server tests; no hearing test. WAITING FOR ROY'S
LISTENING TEST (TESTING.md "RS-A").

**GIG-D iPad second player (0.7.0a7).** GIG-C approved by Roy 2026-12-11 00:21
("approved"). Built: ORBITAL drawn and playable on the phone/iPad page (tap, drag-throw,
Attractor/Clear/Freeze/Lock/Duplicate), scenes recall and save from the page (second tap to
replace), all behind the access code. Not done: switching instruments from the page (still
screen and Launchpad only), MYCELIUM unchanged, no SEDIMENT picture on the page. Cloud only:
tests plus a desktop-browser run; no real iPad touch test. WAITING FOR ROY'S TEST
(TESTING.md "GIG-D").

**GIG-C bleed (0.7.0a6).** Roy tested 0.7.0a5: still down-then-up; wants overlap
("bleeding"), chose full overlap for both instruments. Built: engine 4th lane,
`PlaySession.blend_to`/`can_blend`, `_blend_out` (old instruments frozen with a copy of
their parameters, lanes fade out), ScenePlayer blend path with dip fallback. Cloud: 796
tests with the real server, 8 min scenes soak; no hearing test. WAITING FOR ROY'S LISTENING
TEST (TESTING.md "GIG-C bleed").

**GIG-C fade and global switch (0.7.0a5).** Roy tested 0.7.0a4: keeping what is alive works;
asked for a fade instead of a jump, and one switch on the System page (next to the fades)
instead of one per scene, so Launchpad-only recalls bring things back. Built: lane fade
down/up around the swap (`ScenePlayer._begin_dip`), `scene_keep_alive` command and
snapshot field, System-page button, per-scene button removed, old files load. Cloud: 793
tests OK; no hearing test. WAITING FOR ROY'S LISTENING TEST (TESTING.md "GIG-C fade").

**GIG-C fixes (0.7.0a4).** Roy tested 0.7.0a3 (2026-12-10 22:41): "it doesn't seem to
consistently bring them back, sometimes not at all"; both instruments; "sometimes seemed
to have recalled when on the scenes screen, but then when switching from picture it
lost them all even when keep what's alive is ticked". Reproduced in the cloud? Not as
described: every pair of starting rig and scene (MYCELIUM, ORBITAL, SEDIMENT, test voice,
front and background) restored correctly, also through the real window with page and
picture/controls switches. Three real faults were found and fixed: (1) saving a scene
again built a new scene with the switch off; (2) scenes saved before 0.7.0a3 contain no
living state and said nothing; (3) settings glided while the state was already back, so
old settings could kill returning things. Added: a message of what came back and an
after-check (the log `macmini.sh logs` has it). **Not proven to be the whole cause**:
if it still fails on the mini, the message line and `macmini.sh logs` now say what was
restored and whether it dropped. Suspects left: the "too busy for two instruments" guard
fading the background out on the 2014 mini; objects falling into the sun.

| Test | Result |
|------|--------|
| `tests/test_scenes.py` (2 new), `test_gui.py`: settings meet returning things; saving again keeps the switch; old scenes explain | Tested (cloud) |
| Every rig pair x scene pair (81) with living things in MYCELIUM and ORBITAL, and the real window flow with page switches (scripts, not kept) | Tested (cloud) |
| Full suite without the server, 791 | Tested (cloud) |
| On the mini | Waiting for Roy |

**Performance stage GIG-C: what is alive (0.7.0a3).** **GIG-B (0.7.0a2) approved by Roy
2026-12-10 20:09** ("yes, approve"; scenes save and recall settings and swap gradually).
Roy's brief for GIG-C: an optional scene behaviour, turned on and off in the Scenes
screen. Built: the instrument contract already had `save_state` / `restore_state`
(MYCELIUM implemented them from the start, via `Ecosystem.save/restore`); ORBITAL now
implements them (bodies with place, speed and orbit lock; forces; frozen; muted
families; bad entries skipped, never fatal). `Scene` gained `keep_alive` (default off)
and `front_state` / `bed_state`, which `capture` always stores (a state over 200 KB is
dropped); `ScenePlayer._apply` restores them when `keep_alive` is on, after the roles are
in place and before the settings glide. Command `scene_alive` (slot, on); the Scenes
page has a "Keep what's alive" button and "(alive)" on the row; the phone page marks
it. Small decisions: the state is always captured, so the switch can be changed on an
old scene without saving again; the swap of a living population is a cut, not a
crossfade (the old organisms and objects fade by their own release times, the new ones
start at once); SEDIMENT's memory is audio and stays out (a scene with SEDIMENT keeps its
settings only).

| Test | Result |
|------|--------|
| `tests/test_scenes.py` (3 new): objects and organisms come back only with the switch on and exactly as saved; bad state never breaks ORBITAL; the switch is stored and old files load | Tested (cloud) |
| `tests/test_gui.py`: the switch through the control thread, refused on an empty slot | Tested (cloud) |
| Full suite without the server, 790 | Tested (cloud) |
| Soak `--scenes --record --window` 8 min: 101 recalls with living state in three of four scenes, PASSED, 6 synths left, worst pass 9.1 ms, 0 late, no errors | Tested (cloud), JACK dummy |
| On the mini: planting things, saving, changing, recalling with the switch on and off | Waiting for Roy |

**(Previous) Performance stage GIG-B: scenes (0.7.0a2).** **Approved by Roy 2026-12-10 20:09.** **GIG-A (0.7.0a1) approved by Roy
2026-12-10 18:47** ("approved"; recording works, files land in Music). With it he
reported the System page "very crowded" and the status lights overlapping, which was a
small fix done first (below), then GIG-B per the approved plan. Built: `biome/core/scenes.py`
(`SceneStore`: eight slots in `scenes.json` beside the settings, atomic write;
`capture`: the front and background instruments' parameter values (not master volume,
Mute, or `not_in_presets`), chosen sounds and the background level; `plan_roles`: a
breadth-first search over the session's own role changes, at most four steps for any
pair; `ScenePlayer`: runs a recall one step per control pass: role changes (waiting
for each fade), then front settings through `apply_values` over the Swap fade, the
background's settings glided by the player, `bed.level` through the session's own
glide). Control commands `scene_recall`, `scene_save` (asks again if the slot is
saved), `scene_save_now`, `scene_clear`, `scene_rename`; the snapshot has `scenes`,
`scene_now`, `scene_busy`. Screen: Scenes page (button under Presets). Launchpad Pro:
`scene_1`-`scene_6` on right_1-6 (global.json, shared actions): tap recalls, Shift +
tap saves. Phone page: Scenes tab, recall only.

Small decisions: a recall takes the Swap fade (System page, default 8 s); there is no
separate Cut yet (set Swap fade low). Hardware has six scene buttons, the screen eight;
the Launchpad X and Launch Control have none yet. Scenes keep settings, not living
state (GIG-C). Saving a saved scene needs a second tap (4 s) so a slip cannot replace
it. A scene that names an instrument BIOME does not have says so and does nothing.
The top bar with a background instrument is still too wide for the small 800x480
screen (it fits Roy's mini window); noted, not fixed.

| Test | Result |
|------|--------|
| `tests/test_scenes.py` (14): store (save, read, atomic, damaged, newer, bad entries, failed write), every pair reachable in at most four role changes, real PlaySession recalls (values, background level, no background, new pair, refusal mid-switch, unknown instrument), Launchpad button tap, Shift + tap and LEDs | Tested (cloud) |
| `tests/test_gui.py` (2 new), `test_web.py` (1 new): scenes through the control thread; the top bar fits at 1340x735 with a background and at 800x480 | Tested (cloud) |
| Full suite without the server, 786 | Tested (cloud) |
| Soak `--scenes --record --window` 9 min: 110 recalls, PASSED, 6 synths left, worst pass 8.7 ms, 0 late, no errors; recording 160.5 MB for 559 s | Tested (cloud), JACK dummy |
| Screens: top bar, System page, Scenes page (offscreen render at 1340x735 and 800x480) | Checked (cloud) |
| On the mini: scenes by ear and by hand | Waiting for Roy |

**(Previous) Performance stage GIG-A: master recording (0.7.0a1).** **Approved by Roy 2026-12-10 18:47.** Roy approved ORBITAL 0.6.0rc1
on the mini and said "start gig" (2026-12-10); he approved the four-milestone plan on
the decision card (14:59): GIG-A master recording, GIG-B scenes, GIG-C living state,
GIG-D iPad second player. Built (GIG-A only): `Recorder` takes a source, buffer, folder
and name, so a second instance records `source="master"`: `AudioEngine.record_start`
adds the existing `biome_record2` DiskOut synth right after the master synth (addAction
3) reading hardware bus 0, so the file holds what is heard (master volume and Mute
included; no new SynthDef). Own buffer 96, own folder `~/Music/BIOME Recordings`
(config `recordings.folder`), limit 2 hours (about 2 GB), refuses below 500 MB free. The
control command is `master_record` (toggle); the snapshot carries `master_rec`. A REC
button sits beside MUTE on the window and the phone page (time shown while recording).
Small decisions: no new Launch Control or Launchpad assignment yet (the LCXL3 Record
button stays line-in; a pad or button for master Record is a GIG-B question); no
keyboard shortcut (an accidental key must not start a take); a take stops if the audio
server restarts, and says so.

| Test | Result |
|------|--------|
| `tests/test_recorder.py` (2 new, 1 real-server): the master recorder's buffer, folder, name, 2-hour limit; with a real scsynth a played note is in the file | Tested (cloud) |
| `tests/test_engine.py`, `test_gui.py`, `test_web.py` (1 each): engine message after the master, REC command and snapshot, page state and command | Tested (cloud) |
| Full suite without the server, 767 | Tested (cloud) |
| Soak `--orbital --record --window` 8 min (new `--record` flag): PASSED, file 139.0 MB for 485 s (expected 139.7), most synths 32 (limit 42), 6 left, worst pass 16.2 ms, 0 late, no server errors | Tested (cloud), JACK dummy |
| On the mini: REC, the file and its sound | Waiting for Roy |
| First deploy to the mini (2026-12-10 18:36): Roy saw a crash while loading; after a relaunch 0.7.0a1 ran. Not reproduced, no log kept; if it recurs, run `macmini.sh logs 150` straight away | Unexplained, watch |

**ORBITAL finished: 0.6.0 (final), approved by Roy 2026-12-10 14:38 ("yes working well approved") after testing 0.6.0rc1 on the mini. 0.6.0 is rc1 with only the version number changed. No milestone is authorised now: next candidates are the gig/Performance stage, RESONANCE, PRISM (DESIGN_SPEC R11), waiting for Roy.**

**ORBITAL OR-F: release candidate 0.6.0rc1.** Roy approved OR-E (0.6.0a10) on
2026-12-10 10:00 ("yes all working") and the go for OR-F. Seven factory presets
(`presets/orbital/`, each naming every parameter, written by a small script from the
defaults and checked in range by `test_orbital_factory_presets`): Still orbit (the
defaults), Slow bells, Pluck lattice (circles, Quantise on, 110 bpm), Glass storm,
Deep marimba, Drift fog and Sample walk (all families Sample: Pulse and Pluck rain).
Small decisions: presets keep the hum and note levels conservative (every note at most
0.25 by the SynthDefs); Quantise and Tempo are saved in presets, objects and forces are
not (a preset is a character, not a snapshot); a recalled preset keeps the objects
already in the space. **Soak passed; Roy's playing checklist done**
(TESTING.md "ORBITAL release candidate").

| Test | Result |
|------|--------|
| `tests/test_presets.py` (1 new): seven presets, each parameter named and in range, the sample preset's sounds exist | Tested (cloud) |
| `tests/test_orbital.py` (2 new): every preset recalls and runs 15 s with eight objects, notes bounded; Sample walk sets every family to Sample | Tested (cloud) |
| Full suite without the server, 763 | Tested (cloud) |
| Soak `--orbital` 60 min (cloud) | PASSED: 8 objects max, 34 synths max (limit 42), 0 late messages, 0 internal errors, worst control pass 97.8 ms, no leaked synths |
| Roy's playing checklist on the mini | Approved by Roy 2026-12-10 14:38 |

**ORBITAL OR-E: picture and touch (0.6.0a10).** **Approved by Roy 2026-12-10 10:00.** Roy approved 0.6.0a9 (choosing a sound
for each voice) on 2026-12-07 16:46 ("Go"), the go for milestone 5 of the agreed plan
(proposal doc "ORBITAL: stage proposal"). Most of the picture came with OR-A to OR-C
(sun, objects, trails, note ripples, force rings, locked circles). Added: a faint ring
in the family colour where each object last passed closest to the sun (fades over 6 s);
drag to throw (press an object, or press empty space to place one, drag at least 0.4
of a pad and let go: it moves that way at 1.5 pads/s per pad dragged, at most 6, and an
Orbit lock is let go); a dashed guide line while dragging; side buttons where the
screen has room: Attractor (the next tap acts as Shift + pad), Clear, Freeze/Unfreeze,
Lock/Unlock orbit and Duplicate (the last two need a selected object); and the
details on the right: objects, forces, Frozen, Quantise and tempo, and the selected
object's family, speed, distance from the sun, sound (synth or its sample), locked and
muted. Small decisions: one tap of Attractor arms one tap only; the phone and iPad page
get the picture later, as with SEDIMENT (proposal). Next: OR-F, 0.6.0rc1 (factory
presets, the hour soak and Roy's playing checklist).

| Test | Result |
|------|--------|
| `tests/test_orbital.py` (5 new): a drag throws (and is limited; nothing without an object), Attractor button for one tap (and repulsor), side buttons, closest-pass rings and details, the picture draws and a drag sends press, release and throw | Tested (cloud) |
| Picture with forces, a locked orbit, a pass ring and details (off-screen render) | Checked (cloud) |
| Full suite without the server, 745 | Tested (cloud) |
| Soak `--orbital` 10 min with throws and side buttons among the screen actions: passed, most synths 33 (limit 42), 6 left, worst pass 64.4 ms, 0 late, no server errors | Tested (cloud), JACK dummy |
| On the mini: touch and the picture | Waiting for Roy |

**Choosing a sound for each voice (0.6.0a9).** **Approved by Roy 2026-12-07 16:46.** Roy tested 0.6.0a8 on 2026-12-07 16:12:
setting families to Sample works, but "it is not clear how to assign samples to each
voice ... it just has use for and a voice", and he expected the Launchpad's Track Select
row to choose the voice, which did nothing. Cause: "Use for" followed the selected
object, so an empty slot changed nothing, and on the screen only Shift + ◄ ► changed
it. Fix: ORBITAL keeps `sound_focus`, set by any slot button (Track Select, on any
page, also an empty slot), by selecting an object, by touching a family's knob, or
by Shift + ◄ ►; on the Samples page the Track Select row lights only that family's two
slots and the message line says "Sounds now go to <family>". The Samples page on the
screen has a new **Sound for:** row, one button per voice showing the sound it plays
(♪ when it plays it now), the lit one being the voice "Use for" chooses for; tapping
one chooses it (new control command `sample_focus`, `Instrument.set_sample_focus`, also
for MYCELIUM's voices). OR-E waits until Roy has tested this.

| Test | Result |
|------|--------|
| `tests/test_orbital.py` (3 new): the slot row chooses the family even when empty and on the Samples page (its lights show it), selecting an object and touching its knob follow, set and step | Tested (cloud) |
| `tests/test_samples_page.py` (1 new): the Sound for row, tapping a voice, Use for then shows that voice's new sound | Tested (cloud) |
| Full suite without the server, 714 | Tested (cloud) |
| Soak | Not re-run: no change to sound or timing since 0.6.0a8's passed soak |
| On the mini | Waiting for Roy |

**ORBITAL OR-D: shaping (0.6.0a8).** Roy tested it 2026-12-07 16:12: Sample works; the
sound choice was unclear (above). Roy approved OR-C (0.6.0a7) on 2026-12-07 15:16
("Force works well"), the go for milestone 4 of the agreed plan (proposal doc "ORBITAL:
stage proposal"). Built: the full Launch Control layout from the proposal. Knob layer 2
(tap Shift to latch, or hold it), strips 1-4: Eccentricity (`orbital.ecc_n`, how far
from a circle a new object starts: 0 a perfect circle, the default 0.3 exactly OR-A's
launch, 1 strongly stretched, capped below escape), Drift (`orbital.drift_n`, a slow
random wander, up to 0.8 pads/s per second) and Envelope (`orbital.env_n`, notes a
third as long to three times as long). Strip 6 bottom Spatial movement
(`orbital.space`, how far position moves hums and notes across the stereo field);
strip 7 middle Diffusion (`orbital.diffusion`: each note becomes a soft cluster of up
to three slightly detuned, staggered copies) and bottom Pitch range (`orbital.range`,
how many scale steps the notes rise near the sun, 1-13, 7 at the start as before).
Upper buttons 1-4 mute a family (it still moves; hums and notes silent, its pads dim);
Shift + upper switches its Sound between Synth and Sample; lower buttons 1-4 lock all
the family's orbits, or free them when all are locked; Launch Control Play = Freeze.
Sample voices: the Samples page now lists Bell, Pluck, Glass and Low; a family set to
Sample plays its sound as its notes through the new one-shot `biome_orb_sample`
(AD-52 addition). Small decisions: defaults Pulse (Bell, Low) and Pluck rain (Pluck,
Glass), because the other demo sounds fade in and a struck note hears only their
start; the hums stay synths; a sound not yet loaded plays the synth instead; the
Samples page's "Use for" follows the selected object's family; the new controls are on
the Space, Notes and family tabs of the screen and phone page.

| Test | Result |
|------|--------|
| `tests/test_orbital.py` (13 new): Shift tap latches layer 2 (strips 1-4 only), strips 6 and 7 knobs, Eccentricity 0 a circle, Drift wanders, Envelope, Pitch range, Spatial movement, Diffusion cluster, mute and family lock, Launch Control Play, Shift + upper to Sample, a sample note pitched and bounded, fallback to the synth, choosing a sound | Tested (cloud) |
| Real audio server: `biome_orb_sample` plays a library sound, bounded, and frees itself | Tested (cloud), JACK dummy |
| Full suite without the server, 695 | Tested (cloud) |
| Soak `--orbital` 10 min, with Sample voices, Diffusion, Drift, Envelope and Pitch range among the screen changes: passed, most synths 32 (limit 42), 6 left, worst pass 33.0 ms, 0 late, no server errors | Tested (cloud), JACK dummy |
| On the mini: how the Shift layer, buttons and sample voices feel and sound | Waiting for Roy |

**ORBITAL OR-C: forces (0.6.0a7).** **Approved by Roy 2026-12-07 15:16.** Roy approved 0.6.0a6 (the sun absorbs) on
2026-12-07 14:07 ("Orbit updates working"), the go for the next step of the agreed plan
(proposal doc "ORBITAL: stage proposal", milestone 3). Built: attractors and repulsors
(`Force`: Shift (Pro MK3 top left, "modifier") + an empty pad places an attractor,
Shift + it again turns it into a repulsor and back, Clear + its pad removes it; at most
4; softened inverse-square pull `FORCE_GM` 3 x Attraction, new `orbital.attraction`
0-2 on strip 5's middle knob); pressure on a held object's pad pushes it along its path
(up to 4 pads/s per second, never past 6 pads/s; Pro MK3 per pad, Launchpad X channel
pressure for all held); the row under the grid (`track_select_1-8`) as object slots
(an occupied slot selects its object, an empty one chooses where the next object goes;
lit in family colours, bright when occupied, the selected one blinks white);
Fixed Length = Orbit lock (`left_6`: the selected object moves round a perfect circle
at the speed gravity gives that radius, so it repeats like a loop; locked objects are
never absorbed and others bounce off them); Play = Freeze (`left_7`: the physics stops,
hums hold); Duplicate (`left_4`, then an empty pad: a copy in the same family where a
slot is free, moving the same way round the sun at the speed that suits its new
distance, locked if the original is). Picture: white and red rings for forces, a faint
dashed circle for a locked orbit. Small decisions: forces do not collide or absorb
(objects pass through them); a locked circle stays between 0.8 pads from the sun and
0.2 from the edges; Shift + an object's pad selects it as usual; the upper/lower Launch
Control buttons (family mute and lock) stay for OR-D with the rest of that layout.

| Test | Result |
|------|--------|
| `tests/test_orbital.py` (13 new): attractor pulls and is lit white, repulsor pushes and is lit red, toggling, Clear and the limit of 4, Attraction 0 is off, strip 5 middle knob, pressure push and its limit, slot row, Orbit lock keeps a perfect circle (and is not absorbed or knocked off), Freeze holds and hums stay, Duplicate (same family, locked copy), Duplicate without a selection | Tested (cloud) |
| Picture with forces and a locked orbit (off-screen render) | Checked (cloud) |
| Full suite without the server, 655 | Tested (cloud) |
| Soak `--orbital` 10 min with Shift + pads, pressure, slot row, Duplicate, Orbit lock and Play among the simulated presses: passed, most synths 33 (limit 42), 6 left, worst pass 49.5 ms, 0 late, no server errors | Tested (cloud), JACK dummy |
| On the mini: how forces, push and lock feel | Waiting for Roy |

**ORBITAL: the sun absorbs settled objects (0.6.0a6).** **Approved by Roy 2026-12-07 14:07.** Roy approved OR-B (0.6.0a5)
on 2026-12-06 17:20 ("ok that is working, collisions are great") and asked: "all balls
end up in the middle though and then get stuck. Perhaps after a short while they
should be absorbed or cleared so that more can be added." Cause, found in a
simulation: a press launches an object a little faster than a circle, it swings out to
the edge, and each edge or sun bounce loses energy and sideways motion, so within
about 15 s it falls in and circles the sun's surface. The physics stays as Roy
approved it; instead an object that spends long enough within 1 pad of the sun's
centre (the four sun pads) is absorbed: a soft, low note an octave under its family's
first note (twice as long, dark), the sun glows white for 0.8 s and the screen
ripples, its hum fades over Release, its slot is free, and the log says so. New
setting **Sun absorbs after** (`orbital.absorb`, Space tab, 1-30 s, default 5 s).
Small decisions: time at the sun drains twice as fast while away, so ellipses that only
swing past the sun are kept; the absorb note is not limited by Global activity (only by
the 16 ringing notes) so it is always heard; no knob for it yet (screen and phone).

| Test | Result |
|------|--------|
| `tests/test_orbital.py` (3 new): absorbed after 5 s at the sun with a low soft note, sun glow, hum released, slot reused; the time is a setting; a true circle 2 pads out is kept for 60 s | Tested (cloud) |
| Full suite without the server, 628 | Tested (cloud) |
| Soak `--orbital` 10 min (absorb time 1, 5 or 30 s among the screen changes): passed, most synths 34 (limit 42), 6 left, worst pass 38.9 ms, 0 late, no server errors | Tested (cloud), JACK dummy |
| On the mini: how absorbing sounds and feels | Waiting for Roy |

**ORBITAL OR-B: notes (0.6.0a5).** **Approved by Roy 2026-12-06 17:20.** Roy approved 0.6.0a4 on 2026-12-06 ("test passed")
and the coordinator relayed the go for OR-B (proposal doc "ORBITAL: stage proposal",
milestone 2). New SynthDefs `biome_orb_bell`, `_pluck`, `_glass`, `_low` (one-shot,
bounded, free themselves); `scale_hz()` (MYCELIUM's scales and keys; each family its own
register and starting step); events found in the physics step (closest pass with a
0.3-pad depth and hysteresis, whole turns round the sun, collisions with an equal-mass
bounce); a token budget (Global activity), 120 ms per object, 16 ringing notes;
Quantise uses the engine's timestamped bundles (`synth_on(..., at=)`), so quantised
notes start exactly on the grid. Small decisions: the pitch of a pass or collision
note rises the closer to the sun it plays; orbit notes are the family's first note
(a "downbeat"); collisions slower than 0.3 pads/s and repeats of the same pair within
1 s make no note; the grid is sixteenths; the hum moves an octave under the notes and
gets a Hum level; default key A (as OR-A's fixed notes); the Notes tab holds Key,
Scale, Global activity, Collision level, Hum level, Quantise and Tempo. In a 60 s
simulation one object played about 0.6 notes a second, three about 1.6, eight about
4.8.

| Test | Result |
|------|--------|
| `tests/test_orbital.py` (11 new): pass and orbit notes, four voices, collision bounce and notes, notes in Scale and Key (and the hum), closer is higher, activity limit, 120 ms and 16 voices, Quantise on the grid, Tempo buttons, white flash, Notes tab | Tested (cloud) |
| Real audio server: each voice heard, bounded and ends; a quantised start waits | Tested (cloud), JACK dummy |
| Full suite without the server, 595 | Tested (cloud) |
| Soak `--orbital` 10 min with notes: first run failed (26 hums left; notes pushed hums out of the engine's synth list, fixed with a regression test); re-run passed, most synths 33 (limit 42), 6 left, worst pass 21.3 ms, 0 late | Tested (cloud), JACK dummy |
| Phone/iPad page: "Choose sound ›" on species tabs, in-use voices first on Sounds (`test_web`, phone-size browser check) | Tested (cloud); on Roy's phone/iPad waiting |
| On the mini: how the notes sound and feel | Waiting for Roy |

**Safeguards and smoother swaps (0.6.0a4).** Roy approved OR-A and BG-B (2026-12-06
11:17) and the coexistence hardening milestone from the review doc "BIOME and Genvolve
Live: coexistence review" (Safeguards; coordinator relay 11:10). He then asked for the
front/background swap to fade over about 8 s instead of jumping (11:20), folded in
here. AD-51: `biome/runtime.py` (status file, own rotating log, faulthandler crash
trace), `biome/engine/watchdog.py` (stops BIOME's scsynth by PID if BIOME's process
disappears), `Driver.all_led_indices()` so every LED is set on connect,
`updates.enabled` with `--no-update` and `--gig-mode on|off`, `bed.fade` (Swap fade,
shared, System page) driving `biome_lane`'s new `lag` and `biome_fx`'s new `glide`.
Small decisions: the status file is written from the main thread (window timer or the
play loop) from the control snapshot; "ready" means the audio server is running
(controllers may be unplugged); the update helper's `update-ok` stays as it is (the
mini's restart helper depends on it) beside the new status file; `/run/` and `/logs/`
added to .gitignore because ~/BIOME and ~/Biome are the same folder on macOS; a fresh
instrument started in front also glides to full level over the Swap fade. The
`biomectl.sh` change was pushed to the PR 2 branch after Roy's yes (12:05). Earlier note: pushing to
that branch needs Roy's yes. No MIDI output exists yet; the rule stands that any clock
or Digitone output in ORBITAL (CHRONOS) is off by default and chosen per port.
**Approved by Roy 2026-12-06 11:39** ("test passed").

| Test | Result |
|------|--------|
| `tests/test_safeguards.py` (14): status file life cycle, dead PID, log rotation, crash trace from a real segfault, watchdog stops an orphaned "scsynth" after SIGKILL and leaves it alone otherwise, every light on connect, gig mode | Tested (cloud) |
| `tests/test_bed.py` (2 new): swaps glide over the Swap fade, the level control and knobs stay quick, setting shared and on the System page | Tested (cloud) |
| Real audio server: a lane fading over 4 s is still heard after 1 s and silent after; effects accept a glide | Tested (cloud), JACK dummy |
| Full suite 568 without the server; server suites (integration, bed, SEDIMENT) 125 | Tested (cloud) |
| On the mini: the swap sounds smooth; lights; log and status files; gig mode | Tested by Roy 2026-12-06: passed |

**ORBITAL OR-A: the space, the sun and humming objects (0.6.0a3).** Roy said "Start
orbital" on 2026-12-06 (plan: DESIGN_SPEC R10, proposal doc OR-A to OR-F). New
`biome/instruments/orbital.py` (fixed 240 Hz physics steps, softened gravity to a sun
at the centre corner of the 4 centre pads, soft walls and a sun bounce), new
`biome_orb_hum` SynthDef (one per object, updates limited to 15 a second, changes under
1% not sent), `config/controllers/mappings/orbital.json`, the "space" screen picture,
and `--orbital` in the soak. Small decisions: objects start on a circular orbit
(velocity 0.8-1.2x by pad velocity); slot decides the family (1-2 Bell, 3-4 Pluck, 5-6
Glass, 7-8 Low); Clear is a toggle then a pad (Roy prefers single presses); a fixed
pentatonic note per object until Scale and Key arrive in OR-B. **Approved by Roy
2026-12-06 11:17** ("that works"), together with BG-B 0.6.0a2.

| Test | Result |
|------|--------|
| `tests/test_orbital.py` (15): place, sun refused, a bounded orbit, update limit, select, Clear, eight at most, velocity, lights, picture, touch, leaving, restart | Tested (cloud) |
| Real audio server: eight hums are heard, stay below 0.5 and end after removal | Tested (cloud), JACK dummy |
| Soak `--orbital`, 10 min: 8 objects most of the time, 16 synths at most (limit 22), worst loop 15.7 ms, 6 synths left | Passed (cloud) |
| Soak `--bed`, 60 min (the earlier 2 leftover synths not seen again in 2 runs) | Passed (cloud) |
| On the mini: how it sounds, looks and feels | Tested by Roy 2026-12-06: works |

**Background bed BG-B: SEDIMENT records the background (0.6.0a2).** Roy approved BG-A
on 2026-12-05 ("all working well", DSP 7-12% on the mini with both) and the coordinator
relayed the go for BG-B. `sediment.source` (Input, Other instrument, Both) on the
Memory tab; `biome_sed_memory` gains `other_bus`, `src_in`, `src_other`; the session's
`other_bus(seat)` gives the other running instrument's lane bus, checked every pass.
Small decisions: "Other instrument" (not "Background"), so it also works with SEDIMENT
in the background; recorded before the Background level; Memory source is not saved in
presets (`not_in_presets`); the starting source goes in the memory synth's own start
message (an /n_set could arrive before the synth exists). **Approved by Roy 2026-12-06
11:17** (tested on the mini: works).

| Test | Result |
|------|--------|
| `tests/test_bed.py` (4 new): records the background, in the background it records the front one, presets leave it, Memory tab | Tested (cloud) |
| Real audio server: the memory hears a note on another lane and not the input, also with that lane's level at 0 | Tested (cloud), JACK dummy |
| Full suite with the audio server, 536 tests | Tested (cloud) |
| On the mini: how it sounds and feels | Tested by Roy 2026-12-06: works |

**Background bed BG-A (0.6.0a1).** Roy approved the ORBITAL proposal and the bed on
2026-12-05 ("go ahead as described and suggested"; DESIGN_SPEC R10): bed first (BG-A,
then BG-B), then ORBITAL OR-A to OR-F. Built in the cloud: AD-49 (instrument lanes,
`Seat`, `LaneEngine`, `biome_lane`), `bed.level` shared parameter, Instruments page
Shift / Clear, screen buttons, load guard, `soak_test.py --bed`. Small decisions: three
lanes; the background starts at -6 dB; the effects follow the front instrument; the
load guard is 85% for 5 s; the Background level sits on the System page (not on the
Controls tabs). **Waiting for Roy's test** (TESTING.md "Two instruments at once"). Next:
BG-B, SEDIMENT records the background. **Approved by Roy 2026-12-05** ("all working
well"; audio load 7-12% on the mini with both instruments).

| Test | Result |
|------|--------|
| `tests/test_bed.py` (10): keep playing, own lanes and parameters, level and Shift + fader 8, bring forward and swap, Clear + pad, one at a time, load guard, all off and restart, chooser lights, close | Tested (cloud) |
| Real audio server: a lane is heard, its level fades it out and back | Tested (cloud), JACK dummy |
| Full suite with the audio server, 531 tests | Tested (cloud) |
| Soak `--bed` (MYCELIUM seed bed under simulated SEDIMENT playing), 2-minute trial: most synths 29, worst pass 31 ms, 0 late, 6 synths left | Passed (cloud) |
| On the mini: how it feels, the levels, the audio load with two instruments | Roy, 2026-12-05: all working well, DSP 7-12% |

**SEDIMENT finished: 0.5.0.** Roy approved 0.5.0rc1 on 2026-12-05 ("all approved"),
along with SD-E, the presets, updates from GitHub and the Launch Control tempo step.
Stage 3 is complete.

**SEDIMENT SD-F: release candidate 0.5.0rc1.** Roy asked (2026-12-05, heading out) for
SD-E then SD-F, held back from deployment until he is back. Seven factory presets in
`presets/sediment/`; `scripts/soak_test.py --sediment` (simulated playing, test tone on the
input, SEDIMENT limits checked: 4 layers, 8 fossils, synths). The hour soaks found three
things, all fixed in `sediment.py`: released layers fading out were unbounded (25 synths,
now `MAX_FADING` = 8, the oldest cut in 0.1 s); after an audio-server restart the fading
list kept old nodes; a fade ending within half a second could be cut after it had gone
("node not found"). The cloud's JACK dummy server also dropped scsynth on two runs; BIOME
restarted it by itself each time. Small decisions: 8 fading layers; the soak re-creates its
tone after a restart. Approved by Roy 2026-12-05 as 0.5.0.

| Test | Result |
|------|--------|
| `tests/test_presets.py`: the seven presets load and belong to SEDIMENT | Tested (cloud) |
| `tests/test_sediment.py`: fading layers bounded, forgotten after a restart | Tested (cloud) |
| Full suite, 520 tests | Tested (cloud) |
| Hour soak `--sediment --window`, final run: worst pass 59.5 ms, DSP peak 64.7%, 0 late, most synths 19 (limit 21), 3 left, no server errors | Passed (cloud, JACK dummy) |
| Playing checklist on the mini | Roy, 2026-12-05: "all approved" |

**SEDIMENT SD-E: the picture (0.5.0b11).** Roy approved SP-C trimming and the b9 access
code on 2026-12-05 ("That works really well ... Please work on the next steps") and asked
to be bold with smaller ideas. Built in the cloud and **held back for Roy's test** (he
is out). The instrument's visual state adds `wave` (8 bands x 48 columns of level),
`erosion` and `marks` (where each layer reads); `handle_touch` plays "pad" and "fossil"
from the screen. Small decisions: the stones sit on the left so the bands line up with
the pads; touch velocity is fixed (100); the phone and iPad page do not draw the picture
yet. Next: SD-F, release candidate 0.5.0rc1.

| Test | Result |
|------|--------|
| `tests/test_sediment.py` (2 new): the cross-section draws (screenshot `screens/sediment-sd-e.png`), touching a band sends that pad and a stone its fossil; the instrument plays a touched pad and marks where it reads | Tested (cloud) |
| On the mini: how it looks and how touch plays | Roy, 2026-12-05: approved |

**Sample grid SP-C: trimming (0.5.0b10).** Roy approved 0.5.0b8 (layout 2) and the grid
Record/Clear flow on 2026-12-05 ("next step that is all working weel") and asked for the
next step: trimming, as planned. `biome/core/trim.py` (overview of loudness read on a
worker thread, `Trimmer`), SynthDefs `biome_trim_loop1/2` (BufRd looping between frames,
5 ms edge fades, through the master and safety stage), the server writes the trimmed
copy itself (/b_write with start frame and frame count). Fixed Length is a Samples-page
button (global.json `sample_page`). AD-48. Small decisions: the copy goes in a
"Trimmed" folder and takes the slot, the original stays; the loop plays at -12 dB; up to
5-minute sounds; the iPad page does not trim yet. **Waiting for Roy's test.**

| Test | Result |
|------|--------|
| `tests/test_trim.py` (9): loudness picture of 16- and 24-bit WAV and AIFF; the trimmer loops, moves ends, never crosses them, saves the right frames to a new file and keeps the original, cancels and frees; the Launchpad timeline (Fixed Length, pads, arrows, Session, Note); the screen's markers | Tested (cloud) |
| Real audio server: loops a region, writes the trimmed file (16000 frames, 24-bit, the loud part) | Tested (cloud), JACK dummy |
| Full suite with the audio server, 514 tests | Tested (cloud) |
| On the mini: how it looks, sounds and feels | Waiting for Roy |

**0.5.0b9: choose the phone page code.** Roy asked (2026-12-05) for a fixed standard code
he named. Decision: the code is typed once on the System page ("Choose access code") and
kept in the user settings, not written into `config/defaults.json`, because the
repository is public (CLAUDE.md: no secrets in commits). Tests: `tests/test_web.py`
(cloud). In progress after it: SP-C trimming.

**SEDIMENT Launch Control layout 2 (0.5.0b8).** Roy asked while testing 0.5.0b4 to group
delay and reverb above their faders, move Tempo off the knobs and rethink the shaping
knobs; plan posted 2026-12-05 and the coordinator relayed his go-ahead. Mapping in
`config/controllers/mappings/sediment.json` only, plus `tempo_down`/`tempo_up` actions
and a smaller Shift layer (strips 1-4). Small decision: Tempo went to track ◄ ► rather
than page up/down, because page up/down are presets in every instrument (as MYCELIUM
puts Scale on track ◄ ►). Roy confirmed 2026-12-05 ("all of this works well") whether the Launch Control sends
track ◄ ► while its Shift is held (the 10 bpm step). Tests: `tests/test_sediment.py`
mapping, Shift layer and new tempo test (cloud). **Waiting for Roy's test.** Next: SP-C
trimming.

**0.5.0b7: armed slot preview.** Roy tested 0.5.0b6: "that worked, but there was not
audio preview, though usefully the launchpad became a level meter". While a grid slot is
armed or recording, dry monitoring is raised to at least -12 dB (session `PREVIEW_DB`,
a reversible choice) without changing the setting; it returns when the arm ends. Test:
`tests/test_nav_b.py` test_armed_slot_is_heard (cloud). Waiting for Roy's ear. Next:
the SEDIMENT Launch Control layout, then SP-C trimming.

**Sample grid SP-B2: Record and Clear without holding (0.5.0b6).** Roy tested 0.5.0b5:
"that still isn't working. No record ... a pad needs to be selected, then pressing the
record button in bottom left arms it ..., giving a preview volume and then a second press
starts recording and a third stops recording ... press clear when a square is selected to
delete as. second time to confirm. IT may be a problem with hold behaviours." Built as
he described; **waiting for his test** (TESTING.md "Sample grid SP-B2"). Diagnosis of
0.5.0b5: feeding the exact messages a Pro MK3 sends (Shift CC 90, Clear CC 60, pad notes)
into BIOME in the cloud, Shift + pad and Clear + pad did reach the grid and asked their
question on the screen ("Session confirms"), so the likely cause was that the question
went unseen, not a hold problem; not confirmed on his unit. New grid-page log lines will
show what arrives. Small decisions: a pad pressed while armed moves the target; pads do
nothing while recording; Session also confirms a delete.

| Test | Result |
|------|--------|
| `tests/test_nav_b.py` (2 rewritten): Record arms (meter on the pads), moves with a pad, records, stops; Note cancels; Clear asks, Clear again or Session deletes, Note cancels; presses are logged | Tested (cloud) |
| The same flow fed as raw Pro MK3 MIDI (CC 10 Record, CC 60 Clear, notes) through the controller layer | Tested (cloud) |
| On the mini: arming, the meter, recording, deleting | Waiting for Roy |

**Sample grid SP-B: record, import and delete in slots (0.5.0b5).** Roy, testing 0.5.0b4:
"I am not able to delete by holding clear and then tapping a pad. Shift and button also
doesnt seem to start record." Those were SP-B, not yet built; the coordinator asked to
build it now. Shift + pad records into a slot (pad again stops), Clear + pad deletes
with Session to confirm and Note to cancel, imports land in the selected slot, and the
grid is on the iPad page. Built and tested in the cloud; **waiting for Roy's test on the
mini** (TESTING.md "Sample grid SP-B"). Small decisions (reversible, recorded here):
Shift + an empty pad records at once, a full slot asks first; an import never overwrites
a full slot; deleting a demo sound only empties its slot; the iPad tiles play through the
audition and do not open the Samples page on the mini. AD-47 SP-B addendum. Next, after
Roy confirms the plan posted 2026-12-05: the new Launch Control layout for SEDIMENT
(delay on strip 6, reverb on strip 7, tempo on track ◄ ►), then SP-C, trimming a sound's
start and end on the pads (Fixed Length).

| Test | Result |
|------|--------|
| `tests/test_nav_b.py` (4 new): Clear + pad asks, Note cancels, Session deletes; Shift + empty pad records, the pad again stops, a full slot asks first; imports go to the selected slot and never over a sound; recordings go to their slot | Tested (cloud) |
| `tests/test_web.py`: the iPad state carries the 64 tiles; the page drawn in a browser (screenshot `screens/sample-grid-ipad-sp-b.png`) | Tested (cloud) |
| On the mini: recording, deleting and importing from the Launchpad; the iPad grid | Waiting for Roy |

**SEDIMENT SD-D: shaping (0.5.0b4), Stage 3.** Roy: "Do sd-d" (2026-12-05), before
testing SP-A. Erosion, Resample (bounded), Pitch drift, Movement, the effects, a Shift
knob layer (Direction, Tone, Width; Saturation, Diffusion), and the Launch Control's
mute and latch buttons. Built and tested in the cloud; **waiting for Roy's test on the
mini** (TESTING.md "SEDIMENT SD-D"). Small decisions (reversible, recorded here): strip 8
stays as Roy set it, so the proposal's strips 5-8 became strips 5-7 (strip 5 Erosion,
Resample, Pitch drift; strip 6 Movement, Tempo, Delay time; strip 7 Reverb size, Delay
feedback); the effect sends start at zero, so nothing changes until turned up; Direction
never goes below a quarter speed. AD-46 SD-D addendum. Next: SD-E (picture) after Roy's
go; SP-B waits for his SP-A test.

| Test | Result |
|------|--------|
| Full suite 499 tests OK. `tests/test_sediment.py` (4 new): erosion by age and never on fossils, older rows dimmer, resample reaches the memory, the Shift layer (held and latched), Direction never stops, mute and latch buttons, the new mapping and tabs | Tested (cloud) |
| Real audio server: four layers with every shaping control at its extreme and Resample at its top for 8 s: output peak 0.049 (under the ceiling), memory peak 0.31 (under its limiter), no server errors | Tested (cloud), JACK dummy driver |
| On the mini: how it sounds and feels | Waiting for Roy |

**Sample grid SP-A: the grid and choosing (0.5.0b3).** Roy asked on 2026-12-05 to replace
the Samples list with grid-based slots; plan doc "BIOME: sample grid plan" (folds in the
NAV-G sample-slot idea). He chose "Sample grid first" (before SD-D), then "go for it then
build SD-D". Built and tested in the cloud; **waiting for Roy's test on the mini**
(TESTING.md "Sample grid SP-A"). AD-47. Next: SP-B (record, import and delete in slots,
the iPad grid), then SEDIMENT SD-D.

| Test | Result |
|------|--------|
| `tests/test_sample_grid.py` (4 new): first fill (demo first, once), more than 64, colours, rename, missing files, a damaged file | Tested (cloud) |
| Pads and arrows on the Samples page, Shift + ◄ ► voice, OK uses (`tests/test_nav_b.py`, 2); the screen grid, tap, hold to rename or delete (`test_samples_page.py`, `test_sample_files.py`, updated) | Tested (cloud) |
| On the mini: the Launchpad grid and colours, choosing, Use for | Waiting for Roy |

**SEDIMENT SD-C: fossils and loops (0.5.0b1), Stage 3.** Roy said "I want SD-C" on
2026-12-05 after approving SD-B. Shift + pad keeps a fossil (never recorded over, saved
as a stereo WAV in the sample library's Fossils folder, remembered by presets), the
row under the grid plays them, two pads in a row loop between them, and the left
column is Clear, Latch, Reverse, Loop length and Hold still. Built and tested in the
cloud. **Approved by Roy on 2026-12-05** with 0.5.0b2 ("Yes that is working well. Test
passed"). AD-46 SD-C
addendum. Small decisions made (reversible): fossils share the four layers rather than
adding eight more voices; a preset without fossils leaves the current ones; Tempo is a
Controls-page setting until its knob in SD-D; Shift + Quantise ("tune to the key") and
saving through the Record button wait for SD-D. Next: SD-D (shaping), after Roy's go.

| Test | Result |
|------|--------|
| Full suite 460 tests OK. `tests/test_sediment.py` (9 new): keeping a fossil (where, how long, which buffers), playing and clearing it, eight slots and the fossil level, loops between two pads, Latch, Reverse, Loop length, Clear, Hold still, presets, Launchpad X side buttons, joining the two halves into one file | Tested (cloud) |
| Real audio server: a fossil copied across the memory's wrap point, saved (file peak 0.37), and played backwards after the memory recorded silence over the original (0.054) | Tested (cloud), JACK dummy driver |
| On the mini: feel, lights, Launch Control, saving to the library | Roy, 2026-12-05: "This is working", with two asks (below) |
| 0.5.0b2, Roy's asks: Shift while a pad plays keeps what it plays (loops too, up to 30 s); silent or unrecorded moments are refused with a message; a new fossil's button flashes white (2 new tests) | Roy, 2026-12-05: "Test passed" |

**SEDIMENT SD-B: playing the memory (0.5.0a3), Stage 3.** Roy chose "Yes, build SD-B"
on 2026-12-05. Pads play a moment of the memory as a grain cloud (press, hold, pressure,
release), up to four coloured layers, knobs and faders per layer. Built and tested in
the cloud. **Approved by Roy on 2026-12-05** on the mini ("all looking very clear and
working well"). 0.5.0a5 moves Memory length, Memory in and Release to strip 8 at his
suggestion. AD-46 addendum. Next: SD-C (fossils and loops), after Roy's go.

| Test | Result |
|------|--------|
| Full suite 432 tests OK. `tests/test_sediment.py` (30 in all, 8 new): press needs a recorded moment, start position, four layers and taking the quietest, pressure, release, knobs, the pulsing pad that follows its moment, the screen outlines | Tested (cloud) |
| Real audio server: a layer plays back what was recorded (tone peaks: gentle 0.061, firm 0.108; silence 0.000) | Tested (cloud), JACK dummy driver |
| On the mini: how it sounds and feels, the lights, Launch Control | Roy, 2026-12-05: "all looking very clear and working well" |
| 0.5.0a4: Roy heard the input fuzzy (2026-12-05), clean again after a restart; cause unknown. Each audio start now logs devices and rate (1 new test) | Tested (cloud); watching for a repeat |

**SEDIMENT SD-A: the memory (0.5.0a1), Stage 3.** Roy agreed the stage plan on 2026-12-04
("Yes and happy with you suggestions"; DESIGN_SPEC R9, proposal doc "SEDIMENT: stage
proposal") and asked for a choice of input ("umc22 external interface or the Mac mini
line in"). Built and tested in the cloud. **Approved by Roy on 2026-12-05** on the mini
("sediment tests passed"). AD-46. Next: SD-B (playing), after Roy's go.

| Test | Result |
|------|--------|
| `tests/test_sediment.py` (12): the map (top right newest, a row per 15 s, colour by brightness), Memory in and length, restarts and switching, the knobs, the screen drawing | Tested (cloud) |
| Real audio server: the memory reports four times a second, a tone on the input bus is heard (peak 0.225), Memory in at 0 writes silence | Tested (cloud), JACK dummy driver |
| Sound in chooser: follows or overrides the Mac's input, saved; output still follows the Mac (`tests/test_audio_devices.py`, 2 new) | Tested (cloud, stand-in Core Audio) |
| On the mini with real sound, the Launchpad lights, Sound in | Roy, 2026-12-05: "sediment tests passed" |
| 0.5.0a2: Roy's mini went silent after changing Sound in/out (2026-12-05). Fixed: a device pair that fails falls back to the Mac's setting, choosing again always retries, start-up faults never stop the control thread. 1 new test. Cause from his log: the UMC22's input with the built-in output stops scsynth ("could not initialize audio"); now it goes back to the last working pair | Tested (cloud, stand-in devices) |

**UPD-A: updates from GitHub (0.4.4rc1).** Roy approved the plan and the startup
check on 2026-12-04 ("I like the startup option"). He chose to build it after his
0.4.3rc1 approval ("lets do git hub update then start sediment"). Built and tested in the
cloud; Roy, 2026-12-05: works well (TESTING.md "Updates from GitHub"),
after the one-time key. AD-45. One change from the plan: the key is a read-only GitHub
token pasted in one command, not an SSH key, because the mini has no git. Next:
the Stage 3 (SEDIMENT) proposal, for Roy's go before any building.

| Test | Result |
|------|--------|
| `tests/test_updates.py` (14): check, compare, download into a release, refused archives, failed install, the restart helper switching and going back (real shell, stand-in biomectl), the key file and command, the System page steps | Tested (cloud) |
| GitHub's real answers for this repository (commit, version file, compare, tarball unpacked the same files as the commit) | Checked (cloud) with the session's GitHub access, not with Roy's key |
| On the mini: key, check, download, restart, go back | Waiting for Roy |

**Calmer growth and Launchpad page buttons (NAV-B, 0.4.3rc1).** Asked for by Roy on
2026-12-04 after testing 0.4.2rc1 ("the sound comes in a bit too quick ... session = yes
... Projects = toggle between biome instrument choosing screen and the current instrument
... make sure that the left, right, up, and down keys ... are useable for navigation").
He said "Start now and hold push"; pushed on his "push the latest version" (23:09).
**Approved by Roy on 2026-12-04 at 23:15** on the mini ("im happy"). It is the new
stable build, covering MYCELIUM through 0.4.3rc1, so 0.4.0 to 0.4.2 are approved
with it. Next is Roy's choice: the GitHub update button (approved plan) or Stage 3
(SEDIMENT). Neither is started.

| Test | Result |
|------|--------|
| Whole suite with the real audio server: 384 tests pass, including `tests/test_buildup.py` (6) and `tests/test_nav_b.py` (10) | Tested (cloud), JACK dummy driver |
| How the slow growth and the build-up sound | Roy, 2026-12-04: "im happy" |
| Launchpad Pro buttons and arrows on the hardware | Roy, 2026-12-04: "everything seems to be working", "im happy" |
| Launchpad X: Session, Note, Custom, Capture MIDI and the arrows (it has no Chord, Sequencer or Projects buttons, so it gets no picture or controls toggle) | Not tested; Roy has not confirmed the X layout |

**Each voice its own knobs (0.4.2rc1).** Proposed after Roy's test of 0.4.1rc1 and
chosen by him on 2026-12-04 ("Yes, build that set"). Built and tested in the cloud;
**waiting for Roy's test** (TESTING.md "Each voice its own knobs"). AD-43. The 0.4.0
approval and the SEDIMENT decision are still Roy's to make.

| Test | Result |
|------|--------|
| Whole suite with the real audio server: 368 tests pass (5 new in `tests/test_voice_knobs.py`) | Tested (cloud), JACK dummy driver |
| Each voice, four organisms, real scsynth, peak output with its knobs at default / all 0 / all 1: Drone 0.22/0.31/0.16, Mist 0.23/0.20/0.20, Pluck 0.20/0.07/0.28, Pulse 0.20/0.24/0.29, Bloom 0.16/0.34/0.37, Wanderer 0.19/0.14/0.11, Resonator 0.17/0.05/0.25; all below the ceiling, none silent, no server errors | Measured (cloud). Bloom's fast settings peak higher in a short window (its swells open more often) |
| How each knob sounds, on Roy's controllers | Waiting for Roy |

**WEB-A: phone and iPad page (version 0.4.1rc1).** Asked for by Roy on 2026-12-04 ("would
you be able to also make the html interface that will let me see the visual feedback
and control settings etc from I phone or iPad without relying on screen sharing"),
passed on with the note to keep tonight's 0.4.0rc1 test undisturbed. Built and tested
in the cloud on top of 0.4.0rc1, **held back from the branch until Roy has tested
0.4.0rc1 or says to push it** (TESTING.md "Phone and iPad page"). 0.4.0rc1 (commit
2b7acb6) stays the fallback. Nothing of SEDIMENT or NAV-B onward is started.

**SG-E (Wanderer and Resonator) and SG-F (release candidate 0.4.0rc1).** Authorised by
Roy on 2026-12-04 ("Can you develop the rest of the mycelium so I can test tonight. I am
confident in the recent changes"), to be built without stopping between them. Built and
tested in the cloud; **waiting for Roy's test tonight** (TESTING.md "MYCELIUM second
growth release candidate, 0.4.0rc1"). After it Roy decides whether to move to Stage 3
(SEDIMENT); nothing of Stage 3 or NAV-B onward is started.

**SG-D2 follow-up: second knob layer for every strip (version 0.3.16).** Roy found 0.3.15
"works well and sound good" but Shift + knob did nothing on Spore; the mini's log showed
no second-layer changes, and the Launch Control's programmer's reference says Shift +
rotate is its own "touch" display. A tap of Shift now latches the layer; Roy asked for
six controls on every strip ("similar expanded for all the voices"), so synth voices get
Width, Fade and Detune. **Waiting for Roy's test** (TESTING.md "SG-D2 follow-up test").

**SG-D2: grain mode on any strip, and the Controls page in tabs (version 0.3.15).**
Asked for by Roy on 2026-12-04 after testing SG-D ("consider how any of the 5 voices
could be a spore"); he chose the proposal with Pitch scatter in place of Tone on the
Shift layer, and added neighbour effects in grain mode and tabs for the Controls page
("Go for it"). Built and tested in the cloud; **waiting for Roy's test on the mini**
(TESTING.md "Milestone SG-D2 test"). Next: SG-E (Wanderer and Resonator) after Roy's go.

**SG-D: Spore cloud (version 0.3.14).** Authorised by Roy on 2026-12-04 ("Start SG-D
now" on the decision card). Built and tested in the cloud. **Approved by Roy on 2026-12-04**
on the mini ("Spore is working well"). Next: Roy asked for a proposal for grain mode on
any strip (each strip its own sample, granular knobs, a Shift layer); waiting for his go.

**SG-C: strip slots (version 0.3.13).** Authorised by Roy on 2026-12-04 ("Approve all
and start SG-C" on the decision card). **Approved by Roy on 2026-12-04** on the mini
("yes that all works", including Shift + page on the Launch Control). Next: SG-D (Spore cloud, the first
sound-file species) after Roy's go.

Approved by Roy on 2026-12-04 on the same card, after his tests on the mini: SG-B
(Contest, with the 0.3.10 group fights), AO-A (sound output chooser, 0.3.8; the mini's
log showed it following HDMI and his System-page choice) and NAV-A (navigation, 0.3.9),
plus the Launchpad layout v2 (0.3.11/0.3.12).

**NAV-A: controller navigation core (version 0.3.9), approved.** Authorised by Roy on 2026-12-04
("Also the controller changes"), built to the plan with the defaults he approved ("Happy
with your default answers"). Built and tested in the cloud, deployed to the Mac mini;
**waiting for Roy's test** (TESTING.md "Milestone NAV-A test"). Next: SG-C (strip
slots, designed around the new left column) after Roy's go; NAV-B to NAV-G later.

**AO-A: audio output chooser (version 0.3.8).** Authorised by Roy on 2026-12-04 ("Do
the next stage as well", after "yes" to an output chooser on the System page). Built
and tested in the cloud, device listing and separate input/output checked on Roy's
MacBook, deployed to the Mac mini; **waiting for Roy's test** (TESTING.md "Milestone
AO-A test").

**SG-B: Contest (version 0.3.7).** Authorised by Roy on 2026-12-04 ("yes please. With
the fight and movement they should both have an on off switch in the settings"). Built
and tested in the cloud, deployed to the Mac mini; **waiting for Roy's test** (TESTING.md
"Milestone SG-B test").

**SG-A: Movement (version 0.3.6), the first step of MYCELIUM second growth.** Authorised
by Roy on 2026-12-03 ("Brilliant. Lets take the next step", to be worked on overnight).
Approved by Roy on 2026-12-04 on the Mac mini ("yes that all worked"). SG-B (Contest)
waits for Roy's go.

**SL-D follow-up: rename and delete sounds (version 0.3.5).** Asked for by Roy on
2026-12-03 while testing SL-D ("you should be able to delete and rename samples"; he
chose: all of his own sounds). Approved by Roy on 2026-12-03 on the Mac mini ("renaming and
deleting worked").

SL-D (record and import, 0.3.4) approved by Roy on 2026-12-03 on the Mac mini: "sample
record via line in and import working well", "5 demo sounds are great, LCXL record
button great ... Drag and drop from finder imported. inputting the same file twice
added a 2". Saving a chosen sample in a preset moved to the first sound-file
species in MYCELIUM second growth (proposed with SL-D, agreed by Roy's "yes start"),
since nothing chooses a sample for an instrument until then. This completes the shared
sample library; MYCELIUM second growth waits for Roy's go.

SL-C (Samples page, 0.3.3) approved by Roy on 2026-12-03 ("SL-C is great").

SL-B (load, stream and audition, 0.3.2) approved by Roy on 2026-12-03 ("they all play
fine. poss a little quiet"), hence the audition level in SL-C.

SL-A (sample library index, 0.3.1) approved by Roy on 2026-12-03: his folder, three
categories and a restart all gave the right count; he chose BIOME's own header reader
over `soundfile` (AD-31).

Stage 2 (MYCELIUM) is complete: version 0.3.0, approved by Roy on 2026-12-03 ("All
checked and working well") after his hour-long run on the Mac passed.

Stage 1 is complete: 0.2.0, approved 2026-12-02. Stage 0 is complete: 0.1.0. All work
so far is in PR #1.

Long runs go on Roy's Mac (Roy's choice, 2026-12-02), started by Roy in Terminal: audio
started remotely does not start there (see test status for 2F).

## WEB-A follow-up (0.4.1rc2)

Roy's test of 0.4.1rc1 (2026-12-04 evening): phone and iPad "connect well", but the
layout "should fit to screen size, there is still a lot off screen", and there was no
sample choice. Now: the page fits the screen (checked in emulated iPhone SE, iPhone 13
upright and on its side, iPad Pro 11 both ways: nothing off screen; on the smallest
phone a long tab scrolls a few pixels inside its panel), and a Sounds panel chooses
each species' sound and lets him listen first. 14 tests in `tests/test_web.py`.

## Completed in WEB-A (0.4.1rc1)

- `biome/web/server.py`: the page's web server (AD-42), started by the window and by
  `./run_mac.sh play` when switched on; `biome/web/page.html`: the page.
- System page: "Phone and iPad page: on/off", "New access code", the address and code.
- Settings: `"web": {"enabled": false, "port": 8765, "code": ""}` in
  `config/defaults.json`; the code is made on first start and kept.

## Test status for WEB-A

| Test | Result |
|------|--------|
| Whole suite: 362 tests pass, 13 new in `tests/test_web.py` (local-only check, codes and waiting, cookie, every allowed and refused command, planting and presets through the server, off by default, busy port, System page switch) | Tested (cloud) |
| The page in Chromium emulating an iPhone 13 and an iPad Pro 11 (landscape) against a running control thread: sign in (wrong code refused), field drawn, tabs, a bar dragged changed Pluck level, a species chosen and a square tapped planted it, no page errors (screenshots in project files, `milestone-WEB-A/`) | Tested (cloud, emulated) |
| Safari on Roy's iPhone and iPad, over his Wi-Fi to the mini; the Mac's firewall question | Waiting for Roy |

## Completed in SG-E and SG-F (0.4.0rc1)

- **Wanderer** (pale stone): plays a recording from a slowly drifting point, as long
  overlapping grains (4 a second, 1 s each) so it stays smooth; its top knob "Wanderer
  drift" sets how fast the point travels (0 lingers, 1 about real time). Pitched by its
  square within an octave either way. Recordings up to 5 minutes.
- **Resonator** (gold): short random slices of its sound strike five slightly
  inharmonic resonators tuned to its note; top knob "Resonator strikes" sets how often.
- Both have the synth second layer (width, fade, detune), a Sound switch to grains, a
  Controls tab, their own sample (demo: Mist and Pluck rain) and work on strips,
  presets, contests and mutation like the others. Levels matched in a real server to
  Spore cloud and Pluck.
- Controls tabs go to two rows when there are many (species on the second row).
- **SG-F**: two factory presets using the new species, "Field walk" (Wanderer,
  Resonator, Drone, Mist, Spore) and "Grain garden" (Mist, Bloom and Pluck on grains,
  Spore, Resonator); the autonomous soak plants all eight species, puts two on grains
  and flips switches and sounds once a minute; release candidate 0.4.0rc1.

## Test status for SG-E and SG-F

| Test | Result |
|------|--------|
| Whole suite with the real audio server: 349 tests pass | Tested (cloud), JACK dummy driver |
| Four Wanderers and four Resonators in a real scsynth: below the ceiling, no server errors, clean end | Tested (cloud) |
| Level of each species alone, four organisms, real scsynth (peaks): Drone 0.21, Mist 0.19, Pluck 0.14, Pulse 0.14, Bloom 0.25, Spore 0.08, Wanderer 0.10, Resonator 0.11 (test noise at about -12 dBFS; real sounds louder) | Measured (cloud) |
| 30-minute autonomous soak, all eight species, switches and sound changes | **Passed** (cloud, JACK dummy): field alive and sounding 100% of the time, at most 12 organisms and 25 synths (limit 36), never over a limit, at most 4 sounds loaded at once, no internal or server errors, 3 synths left as expected. Audio load 3-6% average; one peak of 52% at 19.5 minutes (a single 30-second report, likely the shared cloud machine; the mini's soak will show), 1 late message, worst control-loop pass 38 ms. Left alone the field became all Mist by the end, by chance |
| Screenshots: eight species buttons, two rows of tabs (project files, `milestone-SG-E/`) | Checked (cloud, offscreen) |
| Sound, levels, controllers, the hour-long soak on the mini, Roy's playing session | Waiting for Roy (tonight) |

## Completed in the SG-D2 follow-up (0.3.16)

- **Tap Shift** (under 0.5 s, nothing else touched) latches the second knob layer; tap
  again to return. Held Shift still works as before where the controller sends (Shift +
  page). On the second layer the upper buttons are the Sound switches (pale = grains).
- **Synth second layer**: `mycelium.width_<s>` (0-1, 0.8 = the old spread), `fade_<s>`
  (0.25-4x of the fade-in and the death fade-out, capped at 8 s and 10 s), `detune_<s>`
  (0-1, squared, up to 100 cents, a fixed random direction per organism). No SynthDef
  changes: they use the existing pan, attack, release and freq controls.
- **Diagnostics**: the log records each distinct control a controller sends while its
  Shift is held, and each unrecognised message (at most 40 lines a session).

| Test | Result |
|------|--------|
| Whole suite with the real audio server: 342 tests pass (4 new) | Tested (cloud), JACK dummy driver |
| Tap latches, a hold or Shift + page does not, width/fade/detune values, log lines | Tested (cloud, fake controllers) |
| Tap Shift on the real Launch Control, how the new controls sound | Waiting for Roy |

## Completed in SG-D2 (0.3.15)

- **Grain mode on any species**: a Sound switch per species (Synth or Grains; Spore is
  always grains). In Grains the species keeps its colour and life, and its voice plays
  grains of its own sample (demo sounds by default: Drone low, Mist, Pluck rain, Pulse,
  Bloom chord). Switching crossfades over 1.5 s. A Pulse in grains does not use the
  pulse clock.
- **Grain controls** per species: density (0.25-4x, energy still lifts it), grain size
  (20-500 ms, longer with age), spray (jumps through the sound, wander, stereo width),
  position (where in the sound), pitch scatter (random detune per grain, up to an
  octave at full). "Spore spread" became Spore's spray.
- **Launch Control**: a strip in grain mode has Density, Size, Octave on its knobs; with
  Shift held, Spray, Position, Pitch scatter, and its knob lights turn paler. Shift + a
  strip's upper button switches its species between Synth and Grains (no fade).
- **Neighbours** (Roy): a grain organism with neighbours reads from a randomly shifted
  place in its sound (up to 0.2 of the sound per neighbour, at most 0.45), rolled again
  when its neighbours change.
- **Samples page**: "Use for <species>" chooses for the species of the strip touched
  last (or the species chosen to plant). Presets save a sound per species.
- **Controls page in tabs** (AD-41): Field, Moves (movement and contest), Sound (key,
  scale, tempo, effects, master), Strips (species to plant and strips 1-5), and one tab
  per species in its colour. Grain controls show only while a species plays grains.

## Test status for SG-D2

| Test | Result |
|------|--------|
| Whole suite with the real audio server: 338 tests pass (14 new) | Tested (cloud), JACK dummy driver |
| Sound switch crossfade and sample freeing, knob layers with Shift, Shift + upper button, paler lights, Use for, neighbour position shift, presets with six sounds, tabs | Tested (cloud, fake engine and controllers) |
| Sixteen grain organisms of all six species, full level, density and size, 0 dB master, real scsynth: below the ceiling, no server errors, audio load about 7% (a full synth field: about 5.4%) | Tested (cloud, JACK dummy; the mini is slower) |
| Screenshots of the tabs (project files, `milestone-SG-D2/`) | Checked (cloud, offscreen) |
| Whether the Launch Control's knobs and upper buttons still send while Shift is held | Waiting for Roy |
| How grain mode sounds, the knob layout, the tabs on the mini | Waiting for Roy |

## Completed in SG-D (0.3.14)

- **Spore cloud**, MYCELIUM's sixth species (violet): each organism scatters tiny grains
  of a sound from the sample library, pitched by its square like the other species
  (the sound's own pitch counts as middle C). Energy sets how many grains, age makes
  them longer, "Spore spread" (its knob) scatters them through the sound and the
  stereo field. Up to 32 grains per organism, level compensated for overlap.
- **Choosing its sound**: on the Samples page tap a sound, then "Use for Spore" (it
  then reads "In use"). Saved in presets (`"samples"` section, AD-40); factory presets
  and Defaults use the demo sound Bloom chord.wav. A changed sound fades the old grains
  and frees the old sound 3 s later. Sounds over 2 minutes or missing are explained
  once in the message line, and Spores stay silent.
- **Not on a strip by default**: the factory presets keep the five familiar strips. Put
  Spore on a strip with Launch Control Shift + page or the "Strip N species" bars (hold
  species + seed only swaps strips); the screen's Spore button plants it; mutation can
  also make it.

## Test status for SG-D

| Test | Result |
|------|--------|
| Whole suite with the real audio server: 324 tests pass (10 new) | Tested (cloud), JACK dummy driver |
| Spore silent until loaded, grains read the right buffer, sound change and later free, missing and too-long sounds, presets save/recall/duplicate, Use for Spore command | Tested (cloud, fake engine) |
| Four Spores play grains of a real file in a real scsynth, below the ceiling, no server errors, all synths gone after all-off | Tested (cloud, JACK dummy; proves the control path, not how it sounds) |
| Screenshots of the field with Spores and the Samples page button (project files, `milestone-SG-D/`) | Checked (cloud, offscreen) |
| How Spore cloud sounds, its level beside the others, the controllers | Confirmed by Roy 2026-12-04 ("Spore is working well") |

## Completed in SG-C (0.3.13)

- **Strip parameters** `mycelium.strip_1` to `_5` (Controls page "Strip N species", saved
  in presets; factory presets keep the familiar order). Setting a species another strip
  has swaps them, so all five stay (AD-39).
- **Controls follow the strip**: the mapping names `mycelium.strip_N.top/tone/octave/level`
  and `species_N`/`fade_N`/`seed_N`; knobs, fader, fade, seed and species buttons act on
  the strip's species and light in its colour.
- **Changing a strip from the controllers**: hold a species button (Launchpad row under
  the grid) and press a strip's seed button (Launchpad bottom row or Launch Control lower
  row); or Launch Control Shift + page up/down for the strip touched last (without
  Shift, page up/down still step presets).

## Test status for SG-C

| Test | Result |
|------|--------|
| Whole suite with the real audio server: 314 tests pass (6 new) | Tested (cloud), JACK dummy driver |
| Swap rule, preset rearranging all five, controls and lights following, hold + seed, Shift + page | Tested (cloud, fake controllers) |
| Screenshot of the strip bars (project files, `milestone-SG-C/`) | Checked (cloud, offscreen) |
| All of the SG-C test on the mini, including Shift + page on the Launch Control | Confirmed by Roy 2026-12-04 |

## Launchpad layout v2 (0.3.11), approved; follow-up 0.3.12

**Approved by Roy on 2026-12-04** on the mini: "tried all new buttons and working well.
LAyout more logical." He asked that Record stay for recording samples only (it is: it
only records line in, and freeze is Shift + pad) and noted the fifth seed button looked
empty. It was mapped (Bloom) but lit at 20% of a pale teal, which reads as off on the
Pro, so 0.3.12 lights idle seed buttons at 40%.
0.3.12 approved by Roy on 2026-12-04: "all 5 have selects and seeds" (the button he first
pressed was Sends, the sixth, which BIOME leaves dark).

Roy, 2026-12-04: "I think the select seed could be moved to replace the mutes on the
launchpad. This frees up the space on the far left column ... keeping play/record as
their intended purpose ... Suggest logical purpose for the buttons freed up." Proposed
table approved on the decision card the same morning ("Build it as proposed"). Built in
`mycelium.json` (row under the grid: species 1-5, field fade 6; left column: Clear,
Duplicate, Quantise = scale (Shift: key), Fixed Length = thin out, Play = pause) and two
new held actions in MYCELIUM (`clear`, `duplicate`). Tests updated and one new; **waiting
for Roy's test** (TESTING.md "Launchpad layout v2 test").

## SG-B follow-up: group fights and contest readout (0.3.10)

Roy, 2026-12-04: "if multiple seeds are next to each other this should contribute to the
fight. Ie two orange vs one green, but perhaps more interesting, 1 orange, 1 green and 1
blue are all adjacent and fighting each other. Chance then plays its role". Now a fight
centres on an organism and its free neighbours; each species present is a side rolling
d20 + up to 3 for average energy + ALLY_BONUS 3 per extra member. Highest wins, a tie at
the top does nothing, the lowest side's members touching a winner convert (middle side
of a three-way fight untouched). Same average rate for a single pair as before. Tests:
two against one wins clearly more often; each species wins some three-way fights.
Simulation (8 one-hour runs per setting, as for SG-B): one species held 80% or more for
61% of the time at Contest 0.25 and 0.5 and 63% at 1 (43% at 0); longest reign 15 to 21
minutes; about 14 conversions an hour at 0.5 and 20 at 1. The ruling species still
changes between runs, so takeovers stay possible but not predictable.

Roy, 2026-12-04, testing SG-B on the mini: "noticed one seed change colour so think fight
is working, though adding detail to the text readout would make it clearer when a fight
is happening". Now each roll goes to the status line, and the text beside the field lists
conversions under way ("Pulse 19 beat Pluck 9: turning 41%"), a tie for 5 s, and
"Contests so far N, won M". Tested in the cloud (one new test, screenshot in
`milestone-SG-B-followup/`); **waiting for Roy's look on the mini**.

## Completed in NAV-A (0.3.9)

- **Navigation core** (AD-38): one open page and cursor in the control thread, shared
  with the screen through the snapshot. The screen follows the Launchpad and the
  Launchpad follows the screen's page buttons.
- **Launchpad Pro top row** (global.json): ◄ ► (top 1-2), Session = OK, Note = Back,
  Chord = Instruments, Custom = Samples, Projects = Presets; Sequencer spare. ▲ ▼ (left
  1-2) are mapped but have nothing to move yet. Record (left 8) records line in. Bright
  when they act, dim otherwise. Launchpad X: arrows, Session, Note, Custom, Capture MIDI.
- **Instruments page** replaces the selector: top pad row, own colours, the cursor
  pulses between white and the instrument's colour; ◄ ► move (stopping at the ends), OK
  switches, a pad switches at once, Back or Chord again closes. OK while playing reopens
  the last page. The home screen frames the cursor's tile in white.
- **Samples and Presets buttons** open those pages on the screen; the pads keep playing
  the instrument (pad versions are NAV-D and NAV-C, as planned).
- **MYCELIUM left column** (mycelium.json): freeze modifier on Shift (CC 90); Drone,
  Mist, Pluck, Pulse, Bloom on left 3-7.

## Test status for NAV-A

| Test | Result |
|------|--------|
| Whole suite with the real audio server: 304 tests pass (3 new, 5 updated for the new buttons) | Tested (cloud), JACK dummy driver |
| Arrows stop at the ends, the cursor pulses, OK switches, Back and page buttons, OK reopens the last page, pads still play on Samples, the screen follows the controller and the reverse | Tested (cloud, fake Launchpad) |
| All instrument mappings load with the new shared buttons (no clash) | Tested (cloud) |
| Screenshot of the Instruments page with the cursor (project files, `milestone-NAV-A/`) | Checked (cloud, offscreen) |
| The buttons and LEDs on Roy's Launchpad Pro, including Shift's LED and freeze on Shift | **Not yet tested** (needs Roy) |
| Soak test | Not run: nothing in the audio path changed |

## Completed in AO-A (0.3.8)

- **Follows the Mac's sound output** (AD-37): every 2 seconds BIOME asks macOS which
  output and input are the defaults; when either changes it restarts only the audio
  server, so headphones plugged in or a new choice in the Mac's Sound settings take
  over within a few seconds.
- **"Sound out" on the System page**: steps through "the Mac's setting" and each output
  the Mac has; the choice is sent 1.5 s after the last tap (so stepping past several
  outputs restarts once), saved in the user settings, and falls back to the Mac's
  setting if that output is missing.
- Device names come from Core Audio itself (ctypes, nothing new installed); the Pi and
  Linux keep the system default as before.

## Test status for AO-A

| Test | Result |
|------|--------|
| Whole suite with the real audio server: 301 tests pass (8 new) | Tested (cloud), JACK dummy driver |
| Device list, defaults, following the default, chosen output saved and kept, missing output falls back, both names always passed to scsynth | Tested (cloud, with a fake Core Audio) |
| Core Audio listing on Roy's MacBook: all 10 devices with the right input/output sides, defaults read | Tested (MacBook, by Claude, read-only) |
| scsynth with separate input and output names on the MacBook ("USB Audio CODEC" in, "MacBook Pro Speakers" out): server ready at 48 kHz | Tested (MacBook, by Claude, silent) |
| Screenshots of the System page (project files, `milestone-AO-A/`) | Checked (cloud, offscreen) |
| Sound actually moving to headphones, speakers or the UMC22 on the Mac mini | **Not yet tested** (needs Roy) |

## Completed in SG-B (0.3.7)

- **Contest** (AD-36; Roy's dice-roll idea): each pair of grown neighbours of different
  species rolls now and then (at Contest 0.5 about once every 30 seconds per pair). Each
  rolls a d20 plus up to 3 for its energy; the higher wins, a tie does nothing, and no
  species gets a better die. The loser keeps its square, energy and age and becomes the
  winner's species over 15 seconds: its colour blends on the screen and the Launchpad,
  and its old voice fades out over 8 s while the new species' voice fades in. Frozen
  organisms, seedlings and organisms already converting take no part; at most four
  conversions at once, so the synth count stays bounded.
- **Contest** setting (0-1, default 0.5) on the Controls page, and **Off/On switches**
  for Movement and Contest (Roy), all saved in presets. Factory presets: Still pond 0.2,
  Sparse dew 0.3, Glass garden 0.4, Pulse colony 0.5, Dense mat 0.6.
- **Simulation** (8 one-hour runs per setting, default ecosystem, Movement 0.5): one
  species held 80% or more of the field for 43% of the time with Contest 0, 60% at
  0.25, 55% at 0.5 and 62% at 1. The longest reign was 14 to 18 minutes at every
  setting, and the ruling species differed from run to run (every species led at some
  point). About 17 conversions an hour at 0.5 and 26 at 1. The field never died out.
  So Contest makes takeovers a little more common, but not permanent or predictable.

## Test status for SG-B

| Test | Result |
|------|--------|
| Whole suite with the real audio server: 293 tests pass (8 new) | Tested (cloud), JACK dummy driver |
| Contest: none at 0; about once per pair per 30 s at 0.5; slow conversion keeps its square; fair dice over 400 contests; frozen and seedlings left alone; at most four at once; crossfaded voice; switches stop movement and contests | Tested (cloud) |
| Five-minute autonomous soak with the window: passed, no late messages, at most 16 synths. One short audio-load peak near 50%, also seen with Contest off (see Known issues) | Tested (cloud) |
| Screenshots of a conversion and the switches (project files, `milestone-SG-B/`) | Checked (cloud, offscreen) |
| How contests look and sound on the Mac mini | **Not yet tested** (needs Roy) |

## Completed in SG-A (0.3.6)

- **Movement** (AD-35; Roy, 2026-12-02: "now and then"): a grown organism sometimes
  glides to a free square next to it, over 3 seconds, preferring squares with fewer
  neighbours. The new square is reserved as soon as it sets off; its pitch and its
  neighbour reactions change when it arrives, while its picture, its pad light and its
  stereo position move with it. Frozen organisms and seedlings stay put (a frozen one
  stops mid-glide). Rate: at Movement 0.5 about once every one to two minutes each
  (simulated: 110 moves in 30 minutes with about eight organisms), at 1 about every
  20 seconds, at 0 never.
- **Movement knob** (0-1, default 0.5) on Launch Control strip 8, bottom row, in place
  of Key (Roy). Key stays on the screen (Controls page), and Shift + track left/right
  now steps the key (track left/right alone still step the scale). Shift is channel 7
  CC 63 in DAW mode (programmer's reference); whether the unit sends track left/right
  while Shift is held is still to be confirmed on Roy's Launch Control.
- Factory presets each have a Movement: Still pond 0.2, Dense mat 0.3, Glass garden
  0.5, Pulse colony 0.6, Sparse dew 0.7. Older user presets load with 0.5.
- **Recording fix:** the file is closed half a second after a recording stops, so the
  last block written by the audio server cannot be lost (one empty test recording in
  about ten full test runs; not seen in 24 direct tries before or after).

## Test status for SG-A

| Test | Result |
|------|--------|
| Whole suite with the real audio server: 285 tests pass (8 new) | Tested (cloud), JACK dummy driver |
| Movement: never at 0; about once per one to two minutes at 0.5; never two organisms in one square over 200 s at Movement 1; glide keeps its square until arrival; saved where it is going | Tested (cloud) |
| Shift + track left/right steps the key; track alone steps the scale | Tested (cloud, simulated controller) |
| Five-minute autonomous soak with the window: passed, no late messages, at most 17 synths | Tested (cloud) |
| Screenshots of a glide and the Controls page (project files, `milestone-SG-A/`) | Checked (cloud, offscreen) |
| How movement sounds and looks on the Mac mini; Shift + track on Roy's Launch Control | **Passed** (Roy, 2026-12-04: "yes that all worked") |

## Completed in the SL-D follow-up (0.3.5)

- **Rename and delete** (AD-34 addendum): hold a sound on the Samples page for 0.6 s
  to open a panel in place of the controls: type a new name and Rename (the extension
  is kept; a taken name is refused), or Delete, which asks for a second tap and moves
  the file to the Trash (macOS: Finder, so "Put Back" works; Linux and Pi: the
  freedesktop Trash). Cancel or Esc closes it. Works on any of Roy's own sounds; demo
  sounds and a recording still being written cannot be changed. File work runs on a
  worker thread (`FileEditor` in `recorder.py`, `biome/hal/trash.py`).
- **Dry monitoring reminder**: starting a recording with dry monitoring off says so
  (Roy, 2026-12-03: he has to remember to turn it on). It is not turned on by itself,
  because with a microphone that could feed back through the speakers.

## Test status for the SL-D follow-up

| Test | Result |
|------|--------|
| Whole suite with the real audio server: 277 tests pass (15 new) | Tested (cloud), JACK dummy driver |
| Hold a row opens the panel and does not play; a tap still plays; delete needs two taps; demo sounds refused | Tested (cloud, offscreen) |
| Linux Trash with the `.trashinfo` record; macOS Finder call checked with a stand-in (the path is passed as an argument) | Tested (cloud) |
| Renaming and deleting on the Mac mini | **Passed** (Roy, 2026-12-03: "renaming and deleting worked") |

## Completed in SL-D (0.3.4)

- **Record line in** (AD-34, `biome/core/recorder.py`): the Record button on the Samples
  page, or Record on the Launch Control (lit bright while recording), records BIOME's
  line input after the input gain to a new 24-bit stereo WAV in
  `BIOME Samples/Recorded`, named by date and time. The audio server writes the file
  (DiskOut, `biome_record2`); no audio passes through Python. The button shows the
  time; the take stops by itself after 30 minutes or when the disk is nearly full
  (refuses to start below 500 MB free). The new sound appears in the library when the
  file is closed.
- **Import**: the Import button opens the computer's file picker; files or folders
  dropped anywhere on the window do the same and open the Samples page. WAV and AIFF
  files are checked and copied (never moved) into `BIOME Samples/Imported` on a worker
  thread, at most 200 at a time; a taken name gets " 2", " 3"; other files are listed
  as not imported, with the reason.
- **Demo folder**: five short sounds made by BIOME (Bloom chord, Pluck rain, Mist,
  Drone low, Pulse; 16-bit stereo, peak -6 dBFS, 5.1 MB in all), rendered on the real
  audio server by `scripts/render_demo.py`. They appear under "Demo".
- **Samples in presets**: deferred to MYCELIUM second growth (see above).

## Test status for SL-D

| Test | Result |
|------|--------|
| Whole suite with the real audio server: 262 tests pass (16 new) | Tested (cloud), JACK dummy driver |
| One-minute playing soak: passed, no late messages, 3 synths left | Tested (cloud) |
| Real server: two seconds recorded from the input bus give a readable stereo WAV of the right length, with no server errors | Tested (cloud), scsynth 3.13 |
| End to end with the real server: Record, stop, the take appears under "Recorded"; importing a file puts it under "Imported" | Tested (cloud) |
| Demo sounds rendered on the real server; levels checked by measurement, not by ear | Tested (cloud) |
| Samples page with Record and Import at 800x480 and 1280x800 (screenshots in project files, `milestone-SL-D/`) | Checked (cloud, offscreen) |
| Recording from line in and importing with the Import button, on the Mac mini | **Passed** (Roy, 2026-12-03: "sample record via line in and import working well") |
| Launch Control Record button and its light, drag-and-drop, importing the same file twice | **Passed** (Roy, 2026-12-03, Mac mini) |
| How the demo sounds sound | **Passed** (Roy: "5 demo sounds are great") |

## Completed in SL-C (0.3.3)

- **Samples page** (AD-33, `biome/ui/samples.py`), from a Samples button in the bottom
  bar: categories with counts, sounds with length, "mono" and "streamed"; tap to play,
  tap again or Stop to fade; the playing sound is lit; opening the page looks for new
  sounds; an empty library says where to put files.
- **Audition level** -30 to -6 dB (default -12, the SL-B level), changes a sound while
  it plays, saved in the user settings.
- System page: "Play next sound" and Stop removed (now on the Samples page).
- `ParamSlider` gained a `released` signal, so a setting is saved once per drag.

## Test status for SL-C

| Test | Result |
|------|--------|
| Whole suite with the real audio server: 246 tests pass (6 new) | Tested (cloud), JACK dummy driver |
| Real server: raising the audition level from -30 to -6 dB while a sound plays makes the output louder (more than 5 times) and it stays under the safety ceiling | Tested (cloud), scsynth 3.13 |
| Samples page at 800x480 (screenshots in project files, `milestone-SL-C/`) | Checked (cloud, offscreen) |
| One-minute playing soak: passed, no late messages, 3 synths left | Tested (cloud) |
| Choosing and hearing sounds by touch on the Mac | **Passed** (Roy, 2026-12-03: "SL-C is great") |

## Completed in SL-B (0.3.2)

- **Sample bank** (AD-32, `biome/core/sample_bank.py`): sounds loaded whole or
  streamed from disk (over 20 s, or too big for the memory left), shared between
  users, freed when the last lets go, counted against the 256 MB limit; a load that
  would pass it is refused with the reason. Missing or unreadable files are reported.
- **Players** `biome_sample_play1/2` (PlayBuf) and `biome_sample_stream1/2` (VDiskIn)
  in `sc/synthdefs`, writing to the mix bus only, with gated fades.
- **Audition:** "Play next sound" and "Stop" on the System page (until the Samples page
  in SL-C); one sound at a time at about -12 dB before the master; the line above the
  buttons says what is playing and whether it is loaded or streamed.
- **Fix** (Roy's screenshot, 2026-12-03): listing MIDI ports while a controller
  reconnects no longer drops the controllers or leaves an error on screen.
- Small decisions, recorded: the stream threshold (20 s), buffer numbers 100-899, the
  audition level (amp 0.25, about -12 dB), diagnostics on the System page in four
  lines instead of eight.

## Test status for SL-B

| Test | Result |
|------|--------|
| Whole suite with the real audio server: 240 tests pass (16 new for SL-B, 1 for the MIDI fix) | Tested (cloud), JACK dummy driver |
| Real server: a 0.6 s stereo file, a 0.6 s mono file at 44.1 kHz and a 21 s stereo file at 44.1 kHz (streamed) each load, reach the output meter, stop with a fade and are freed (the server reports the buffers empty); an AIFF and a four-channel WAV play to the end and free themselves; a missing file is reported, not a server error | Tested (cloud), scsynth 3.13 |
| Control thread with the real server: "play next" through three sounds and stop; synths back to 3, sample memory back to 0 | Tested (cloud) |
| One-minute playing soak: passed, no late messages, 3 synths left | Tested (cloud) |
| Hearing the sounds on the Mac, at the right pitch, with no clicks | **Passed** (Roy, 2026-12-03: "they all play fine"; possibly a little quiet) |

## Completed in SL-A (0.3.1)

- **Sample index** (AD-31, `biome/core/samples.py`): a background scan of
  `~/Music/BIOME Samples` and `samples/demo` for WAV and AIFF files (PCM, float,
  WAVE_FORMAT_EXTENSIBLE, A-law and mu-law WAV; AIFF and uncompressed AIFF-C). Hidden
  files, macOS `._` files and links to folders are skipped; at most 5000 files and 6
  folder levels. Subfolders become categories; loose files are "Unsorted"; the demo
  folder is "Demo".
- **Index file** `sample-index.json` beside the user settings: unchanged files are not
  read again.
- **Memory limit** per platform in config (`samples.memory_mb`: 256 MB Mac, 64 MB Pi)
  and `MemoryBudget`, which SL-B uses before loading.
- **System page:** count, length and categories, the folder, sample memory, and files
  that cannot be used with the reason. Opening the page looks through the folders
  again.
- `./setup_mac.sh` creates `~/Music/BIOME Samples` if it is missing (BIOME itself only
  reads the folder).
- Small decision, recorded: BIOME reads file headers itself instead of adding
  `soundfile`, which needs NumPy (AD-31); confirmed by Roy 2026-12-03.
- Measured on the real server (scsynth 3.13): a WAV whose data size is 0 (an unfinished
  recording) loads as empty, so BIOME lists it as unusable; a size that is too large
  or a RIFF size of 0 loads what is there, and BIOME counts it the same way.

## Test status for SL-A

| Test | Result |
|------|--------|
| Whole suite with the real audio server: 223 tests pass (15 new for the sample library) | Tested (cloud), JACK dummy driver |
| Header reader against the audio server: 8 files (16/24-bit PCM, 32-bit float, extensible, AIFF, AIFF-C sowt, unfinished recordings) loaded with `/b_allocRead`; `/b_info` frames, channels and rate match the index | Tested (cloud), scsynth 3.13 |
| System page layout at 800x480 with five sounds and one unusable file (screenshot in project files, `milestone-SL-A/`) | Checked (cloud, offscreen) |
| Your sample folder on the Mac | **Passed** (Roy, 2026-12-03): 5 sounds, 3 categories, same count after a restart |

## Next: shared sample library and MYCELIUM second growth (planned)

Full plan: the Claude Doc "BIOME plans: sample library and MYCELIUM second growth"
(link in the project thread). Roy's answers, 2026-12-02:

| Decision | Roy's answer | Default to build |
|----------|--------------|------------------|
| Reading WAV and AIFF | Add `soundfile` | Pinned, recorded in ARCHITECTURE.md |
| Sample folder | `~/Music/BIOME Samples` plus a demo folder | As planned |
| Where sounds come from | Recorded from line in, or imported from his computer | SL-D becomes "Record and import": Record captures line in to `Recorded/` (scsynth DiskOut); drag-and-drop or an Import button copies files into `Imported/` |
| Sample memory | 256 MB (Pi route unlikely) | 256 MB on the Mac; Pi value stays in its config |
| Movement | Now and then; Movement knob replaces Key | Occasional one-square glides (about 3 s); Key moves to the screen, stepped like Scale, also Shift + track left/right |
| Balance | Unpredictable contests | "Contest": neighbours of different species roll a d20 (plus a little for energy); the loser converts over about 15 s; equal odds; a Contest rate setting, 0 = off; simulated before Roy tries it |
| Strip species | Species button plus another button | Hold a Launchpad Pro left-column species button and press a strip's seed button; on the Launch Control, Shift + page up/down for the last-touched strip (what Shift sends to be confirmed). Species: Spore cloud, Wanderer, Resonator |

| Milestone | Content | Status |
|-----------|---------|--------|
| SL-A | Index: background folder scan, index cache, categories, memory cap | Approved 2026-12-03 (0.3.1) |
| SL-B | Load, stream, free and audition through the safety stage | Approved 2026-12-03 (0.3.2) |
| SL-C | Samples page on the touchscreen | Approved 2026-12-03 (0.3.3) |
| SL-D | Record and import; demo folder (samples in presets moved to second growth) | Approved 2026-12-03 (0.3.4); rename and delete follow-up 0.3.5 approved |
| SG-A | Movement | Approved 2026-12-04 (0.3.6) |
| SG-B | Contest | Approved 2026-12-04 (0.3.7; group fights 0.3.10) |
| AO-A | Audio output chooser on the System page, so BIOME follows headphones, speakers or the UMC22 without a restart (Roy, 2026-12-04, after the Mac mini kept playing through its speaker) | Approved 2026-12-04 (0.3.8) |
| NAV-A | Controller navigation core (plan: `/mnt/project-files/overnight/controller-navigation-proposal.md`, all defaults approved by Roy 2026-12-04, "Happy with your default answers"): Launchpad Pro top row as navigation; MYCELIUM left column changes (freeze on Shift CC 90, species on left_3-left_7, left_8 records, left_1/left_2 become up/down) | Approved 2026-12-04 (0.3.9) |
| SG-C | Strip slots: species per strip, saved in presets; hold species + seed to swap; Shift + page on the Launch Control | Approved 2026-12-04 (0.3.13) |
| SG-D | Spore cloud: grains of a chosen sound, saved in presets | Approved 2026-12-04 (0.3.14) |
| SG-D2 | Grain mode on any strip, Controls page tabs; second knob layer for every strip | 0.3.15 sounds good (Roy); 0.3.16 waiting for Roy |
| SG-E | Wanderer and Resonator | Built 2026-12-04 (0.4.0rc1), waiting for Roy |
| SG-F | Release candidate: new factory presets, soak, Roy's playing session | 0.4.0rc1 built 2026-12-04, waiting for Roy |

## Stage 2 plan (agreed with Roy 2026-12-02)

| Milestone | Content | Status |
|-----------|---------|--------|
| 2A | The ecosystem without sound: organisms live, grow, age and die; plant, select, pressure, long-press removal, freeze modifier; population limit; Launchpad lights and the screen picture | Approved 2026-12-02 |
| 2B | Three species make sound (Drone, Mist, Pluck): energy sets level and brightness, position sets pitch (column = scale note, row = register; D minor pentatonic default) and stereo; death residue; voice limits and audio load | Approved 2026-12-02 |
| 2C | Interactions: fungal spreading (Roy, 2B feedback) with mutation, harmonising, crowding; Pluck density; smoother encoders; Launch Control encoders | Approved 2026-12-02 |
| 2D | Two more species (Roy, 2B feedback): Pulse and Bloom, synthesis only; Pulse chaos | Approved 2026-12-02 |
| 2E | Shared reverb and delay with per-instrument sends; finished picture; factory presets | Approved 2026-12-02 |
| 2G | Performance layout (Roy, 2E feedback): one Launch Control strip per species, colour-matched; on-screen cue for the control being moved; follow-up 0.2.9 Motion and neighbour reactions. Done before 2F | Approved 2026-12-02 |
| 2F | Integration, 60-minute autonomous soak, release candidate 0.3.0rc1, Roy's playing session | Approved 2026-12-03 (0.3.0) |

Agreed decisions: species Drone, Mist and Pluck (synthesis only, R6); pitch from column
(scale note) and row (register), D minor pentatonic by default with key and scale
parameters; reverb and delay built as shared effects in 2D; about eight core encoders,
faders 1-3 for species levels, fader 8 stays master; freeze modifier on Pro MK3
`left_1`. Recorded small decisions: long press 0.6 s, 20 ecosystem steps a second, 4
residues, typical life 1-3 minutes at the default lifespan (120 s +/- 25%).

## Completed in the 2G follow-up (0.2.9)

- **Motion** replaces Activity on Drone, Mist and Bloom (top knob of strips 1, 2, 5;
  0-1, default 0.3). Measured on the real server, the activity knob changed these
  voices' movement too little to hear clearly. Motion works inside each sound:
  - Drone: deeper and faster pitch wobble, wider beating, a slow swell;
  - Mist: deeper, faster breathing and a filter that sweeps around the note (up to
    about an octave either way);
  - Bloom: the chord opens and closes faster, its partials shimmer and drift across
    the stereo field.
  Measured with no effects (level variation over 12 s, motion 0 then 1): Drone 18% to
  34%, Mist 28% to 46%, Bloom 16% to 43%. Bloom at full motion peaks higher (0.18 at
  0 dB master, the others about 0.1), still within the safety stage. Pluck keeps
  activity, Pulse keeps chaos. Presets saved with 0.2.8 lose their activity values
  for these three (they load at the default motion).
- **Neighbour reactions** (Roy's idea): each neighbour of another species touches an
  organism a little: a Drone feeds it (a slow trickle of energy), a Mist hazes it
  (darker), a Bloom makes it shimmer (brighter, more motion), a Pluck or Pulse excites
  it (more active). At most three of each kind count. On the screen, reacting
  neighbours are joined by a faint solid line in their mixed colours.

## Test status for the 2G follow-up

| Feature | Status |
|---------|--------|
| Motion reaches the three SynthDefs; reactions (darker, brighter, more active, more motion, Drone feeding), pairs counted once, shown in the picture (fake engine) | Tested (cloud) |
| Motion changes the movement of each sound (level-variation measurement above) | Tested (cloud), JACK dummy driver; how it sounds needs Roy |
| Whole suite with the real audio server: 208 tests pass | Tested (cloud), JACK dummy driver |
| How Motion and the reactions sound on the Mac | **Needs Roy's test** (TESTING.md, "Milestone 2G follow-up test") |

## Completed in 2G

- **One Launch Control strip per species** (chosen by Roy 2026-12-02). Strips 1-5 are
  Drone, Mist, Pluck, Pulse and Bloom, the order of the Launchpad side buttons, and
  their knob lights are the species colours (RGB SysEx, Programmer's Reference Guide
  p.12; already used since 0C). On each strip: top knob activity (how often it moves
  or fires; Pluck's is the former Pluck density, Pulse's is Pulse chaos), middle knob
  tone (-1 darker to +1 brighter), bottom knob octave (-2 to +2) and fader level.
- **Buttons under each species strip** (Roy's follow-up idea, 2026-12-02): the upper
  one fades the species out over 4 seconds, and a second press fades it back in;
  nothing is cut, the organisms live on silently and show faded on the screen, and
  the button dims as the species fades. The lower one prompts a seed: the strongest
  grown organism of that species spreads a mutated seedling (with a little extra
  mutation) into a free neighbouring square at once, or, with none, a young organism
  of the species appears in a random empty square; the button flashes when it seeds.
  The population limit still applies. Lower buttons 7 and 8 stay all off and mute.
- Strips 6-8, the ecosystem (earth-brown lights): top growth, spread, lifespan;
  middle population, mutation, harmonic attraction; bottom resources, Pulse tempo
  (rose), key (white). Fader 6 delay send, fader 7 reverb send, fader 8 master.
- Scale, reverb size, delay time and delay feedback are now only on the screen and in
  presets (set-and-forget).
- **On-screen cue:** while a knob or fader moves, the picture shows its name and value
  in a band over the field for 2.5 s, in the species' colour when it belongs to one,
  and rings that species' organisms; "move to take over" while a fader has not yet
  picked up the value. Works for every instrument.
- **Spare buttons** (Roy asked for clear uses, 2026-12-02; suggested and built
  together, see the card in the thread):
  - Launch Control Play: pauses or resumes the ecosystem. Nothing grows, spreads or
    dies, the sound goes on; the button is lit while the field grows and the picture
    says "Paused".
  - Track left and right: previous and next scale (wrapping round).
  - Page up and down: previous and next preset of the current instrument (factory,
    then user, wrapping round), gliding like a recall from the screen. For every
    instrument (global.json).
  - Upper button 6: fades the whole field out and back in (4 s). Lower button 6:
    thins out the weakest unfrozen organism.
  - Launchpad Pro: the row directly under the grid (track select 1-5) fades each
    species, the outer bottom row (1-5) seeds it, lit in the species colours, so the
    Launchpad alone can do everything.
  - Left dark on purpose: Launch Control upper 7-8, Record (kept for recording, spec
    §5.6), Solo/Arm, Mute/Select, the DAW button; Launchpad top row except the
    selector, right column 1-6, left 7-8.
- **Spores** (small decision, made and recorded here; easy to undo): simulating the
  default settings for an hour, ten times, the field always died out, after 7 to 39
  minutes. Now each natural death leaves a spore; while fewer than three organisms
  live, a spore sometimes sprouts a seedling of its species where it died (more often
  with more resources; never at resources 0). Pruned organisms leave no spores, and
  all notes off empties the field for good. With spores, 8 of 10 simulated hours never
  went silent and the other two had only short gaps.
- Octaves fold back into 40 Hz-2 kHz a whole octave at a time, so they stay in the
  scale.
- The Controls page scrolls (MYCELIUM now has 35 controls), and each species'
  controls are listed together. Centred values show a sign (+0.25).
- Factory presets name the new controls; presets saved before 2G load with the new
  controls at their defaults.

## Test status for 2G

| Feature | Status |
|---------|--------|
| Every species strip maps to that species and is lit in its colour; faders as above; activity, tone and octave reach the synths; octave folding; the cue (name, value, species, takeover, gone after 2.5 s); the fade button fades gradually to silence and back, organisms live on; the seed button seeds from the strongest of the species or plants one, within the limit; pause, scale arrows, field fade, thin out, the Launchpad's fade and seed rows, page buttons stepping through presets and wrapping (fake engine; page buttons through the simulated Launch Control) | Tested (cloud) |
| Whole suite with the real audio server: 207 tests pass | Tested (cloud), JACK dummy driver |
| 60-minute autonomous run with the final 2G code (MYCELIUM planted with one of each species, then left alone, window open) | **Passed** (cloud, JACK dummy driver): field alive 100% and sounding 99% of the time, 1-12 organisms, at most 17 synths (limit 36), memory steady at 64-66 MB, no errors, nothing left afterwards; 2 late messages and one slow control pass of 246 ms, most likely the shared cloud machine (not proven). Observation for Roy: left alone, the field tends to drift to one species (mostly Pluck by the end); the seed buttons bring others back |
| Screenshots of the cue and the scrolling Controls page | Taken (cloud, offscreen); project files `milestone-2G/` |
| Knob lights in species colours, the layout and the cue on the Mac | **Needs Roy's test** (TESTING.md, "Milestone 2G test on the Mac") |

## Completed in 2F

- Release candidate 0.3.0rc1: everything from 2A-2G and the 2G follow-up.
- Neighbour reactions made checkable without making them louder: select an organism
  and the screen says what its neighbours do to it ("Neighbours: darker, livelier,
  fed"). A/B check in the release candidate checklist.
- Ecosystem re-simulated with the neighbour reactions (ten one-hour runs at the
  default settings): nine never went silent, one had a short gap.

### Earlier 2F preparation (before 2G)


- Endurance test `scripts/soak_test.py --autonomous`: chooses MYCELIUM with its default
  settings, plants one organism of each species and leaves it alone, as a player might
  leave it growing. Besides the usual checks it follows the field every second and
  passes only if the population and synths stay within their limits, something is
  alive more than 95% of the time and sound is present more than 90% of the time.
- Fixed: the MYCELIUM help text on the Controls page still said three species buttons.
- Stage 2 release candidate checklist in TESTING.md (part A automated, part B Roy's
  playing session on the Mac).
- Review of Stage 2 against the spec (below).

### Stage 2 against the spec (DESIGN_SPEC.md §7.1 minimum viable version, §10 Stage 2)

| Spec item | State |
|-----------|-------|
| 8 x 8 spatial field | Built (2A) |
| Three organism species | Five built: Drone, Mist, Pluck (2B), Pulse, Bloom (2D) |
| Maximum 16 active organisms | Built; population limit 1-16 |
| Growth and decay | Built (2A, sound 2B), with a fading residue at death |
| Neighbour influence | Built (2C): harmonising, crowding |
| Basic reproduction and mutation | Built (2C) as fungal spreading, with mutated seedlings |
| Stereo spatialisation | Built (2B): from the column |
| Launchpad LED feedback | Built (2A): species colour, energy, selection, freeze |
| Launch Control parameter mapping | Built, with the layout agreed with Roy rather than the spec's table (below) |
| Touchscreen-equivalent interaction | Built (2A): plant, select, hold to remove, freeze, species |
| Visualisation: size, colour, connections, fading, background | Built (2A, 2C, 2E) |
| Shared reverb and delay (§5.4) | Built (2E) |
| Presets | Built (1C framework; 5 MYCELIUM factory presets, 2E) |
| Stable long-duration operation | 60-minute autonomous run: see the test status below |
| Sufficiently enjoyable to play | Roy's judgement in the playing session |

Planned for later, Roy wants these (2026-12-02): **organism movement** (attraction and
repulsion) and **species from sound files** (granular, field recording, sample-based;
needs the shared sample library, §5.2, first). The 2G layout does not rule them out:
movement needs one or two controls (a knob freed from the ecosystem strips, such as
key moving to the screen like scale, or a second layer on the Launch Control's Shift
button once its message is checked on Roy's unit), and sound-file species can take a
strip by choosing which five species the strips hold. Agreed with Roy (2026-12-02,
"let's do that"): finish Stage 2 first, then build the shared sample library, then a
"MYCELIUM, second growth" milestone with movement and sound-file species, each
planned with Roy before code.

Not built, by design or left for later (Roy can ask for any of these):
- Organism movement, attraction and repulsion; spread covers growth into new places.
- Species that need sound files (granular, field recording, sample-based): they wait
  for the sample library (§5.2), not part of Stage 2.
- The spec's middle and bottom encoder ideas (movement, attraction, brightness,
  resonance, grain size, noise, filtering and so on). Built instead: key, scale, Pulse
  tempo and chaos, effect size, time and feedback, delay and reverb sends.
- Shared filters and saturation (§5.4). The master limiter is the safety stage.
- Faders 6 and 7 do nothing in MYCELIUM (five species).

## Test status for 2F

| Feature | Status |
|---------|--------|
| Autonomous run, 1.5 minutes (cloud): field alive and sounding 100% of the time, at most 11 organisms and 15 synths, passed | Tested (cloud), JACK dummy driver |
| 60-minute autonomous run on Roy's Mac, started remotely by Claude | **Did not run:** the audio server stopped responding just after opening the MacBook microphone, even with no inputs requested; most likely macOS does not let a remotely started program use the microphone (not proven). BIOME started by Roy is not affected. Roy can run it in Terminal (TESTING.md part A) |
| 60-minute autonomous run on Roy's Mac, started by Roy, with the 2F code (0.2.7, before 2G), 2026-12-02 | Technically sound: no errors, nothing left afterwards, DSP load under 8%, memory steady at 132 MB, 4 late messages in the first minute. **Failed** on the field: it died out after 10.5 minutes and stayed silent, the problem the 2G spores fix. To be run again with 0.2.8 |
| 60-minute autonomous run in the cloud with the 2F code | Stopped by Claude at 22 minutes, when spores were added (it was thinning out to one species, as the simulation predicted); until then no errors, one late message, 2-10 organisms. Replaced by the 2G run |
| Release candidate code: 10-minute autonomous run and 10-minute playing run with switching and 150 screen actions | Both **passed** (cloud, JACK dummy driver): no errors, no late messages, slowest control pass 17 ms, field alive and sounding 100% of the time, nothing left afterwards |
| Release candidate code: whole suite with the real audio server: 208 tests pass | Tested (cloud), JACK dummy driver |
| 60-minute autonomous run on Roy's Mac with 0.3.0rc1, started by Roy, 2026-12-02 | **Passed** (real audio, UMC22, window open): field alive and sounding 100% of the time, at most 12 organisms and 17 synths (limit 36), never over a limit, no internal or server errors, 3 synths left as expected. Worst DSP peak 35.1%, worst control-loop pass 435.8 ms, 30 late messages over the hour (the count rose slowly through the run; nothing audible reported). Left alone, the field drifted to Bloom from about 32 minutes, by chance (simulation shows no species favoured) |
| Playing MYCELIUM on the Mac with both controllers (TESTING.md, "Stage 2 release candidate checklist") | **Passed** (Roy, 2026-12-03: "All checked and working well") |

## Completed in 2E

- **Shared reverb and delay** (spec §5.4, AD-29): one effects synth (`biome_fx`) for
  the whole instrument, on the mix just before the master and safety stage. Every
  instrument has its own send amounts and effect settings, which are saved in its
  presets. An instrument that does not ask for effects (the test voice) gets none, and
  the microphone/line monitor bypasses them, so both stay dry.
- Safety: delay feedback is limited to 0.85 and the feedback path is filtered, cleaned
  of DC and gently saturated, so it cannot build up; every effect value is clamped by
  the engine and smoothed in the synth (a delay time change glides). The safety synth
  still comes last.
- MYCELIUM controls on the Launch Control: middle row 6-8 reverb size, delay time and
  delay feedback; bottom row 7 delay send and 8 reverb send. Defaults: reverb 0.35,
  delay 0.15, size 0.8, time 0.6 s, feedback 0.45.
- **Finished picture:** the ground of the field follows the resources setting (deep
  green when rich, dry brown when scarce) and darkens as the field fills; a soft halo
  round each organism grows with the reverb send.
- **Five factory presets** for MYCELIUM: Sparse dew, Dense mat, Pulse colony, Glass
  garden and Still pond. A preset sets the controls, not the organisms.

## Test status for 2E

| Feature | Status |
|---------|--------|
| Effect parameters, sends per instrument, test voice dry, values reaching the engine, kept in presets, clamped (fake engine) | Tested (cloud) |
| Real server: effects add a tail after a note stops, output stays bounded with full feedback and sends | Tested (cloud), JACK dummy driver |
| Five factory presets load and set every MYCELIUM control | Tested (cloud) |
| Whole suite with the real audio server: 198 tests pass | Tested (cloud), JACK dummy driver |
| Two 10-minute soaks with the window, switching through every instrument: no errors, nothing left playing, 0 and 1 late messages. The first was marked failed only because the check still expected the old count of permanent synths (the effects synth is now one of them); check corrected | Tested (cloud), JACK dummy driver |
| How the reverb, delay and presets sound, and the picture, on the Mac | **Needs Roy's test** (TESTING.md, "Milestone 2E test on the Mac") |

## Completed in 2D

- **Pulse** (spec species 7, pulsing rhythmic organisms): soft rounded pulses of the
  organism's note. Pulses stay in time with each other through a silent shared clock
  synth (`biome_myc_clock`), so changing the tempo keeps them together. Each Pulse
  starts at a random sixteenth, so a colony makes interlocking patterns; energetic
  ones pulse more often (half notes to eighths). New parameter: Pulse tempo (40-160
  bpm, default 72), middle-row encoder 3. Chosen instead of the proposal's "Chime"
  because Pluck already covers struck sounds.
- **Bloom** (spec species 5, slowly evolving harmonic organisms): a glassy cluster of
  slightly stretched partials, each swelling and fading on its own slow cycle.
- Five species buttons on the Pro MK3 left column (`left_2`-`left_6`), five species
  faders (1-5; fader 8 stays master), five species buttons on the screen. Species
  mutation can now produce any of the five.
- Levels measured on the real server and balanced with the first three (each about 0.1
  peak at full energy, 0 dB master; Bloom a little quieter, by its nature).
- The clock stops itself after the last Pulse has faded.
- Follow-up (0.2.6, Roy): **Pulse chaos** (middle-row encoder 4, 0-1, default 0.5).
  At 0 every Pulse is locked to the shared clock, as before. Above 0 each Pulse bounces
  like a dropped ball: a few pulses with shrinking gaps, then a pause, and again; more
  chaos gives faster-shrinking gaps, more bounces, longer and more varied pauses and
  looser timing, and shorter gaps sound softer. The timing runs inside the audio
  server (demand-rate sequence in `biome_myc_pulse.scd`). Measured on the real server
  at tempo 72: chaos 0 gave a steady 0.85 s; chaos 1 gave gaps from 0.09 s to 4.4 s.

## Test status for 2D

| Feature | Status |
|---------|--------|
| Pulse and Bloom planted from buttons, one clock for all Pulses, tempo reaching the clock, clock fading with the Pulses and ending (fake engine) | Tested (cloud) |
| 16 organisms of all five species at full energy, 0 dB master, real server: sound present, below ceiling, every SynthDef found, nothing left afterwards (including the clock) | Tested (cloud), JACK dummy driver |
| Whole suite with the real audio server: 192 tests pass | Tested (cloud), JACK dummy driver |
| Two 10-minute soaks with the window, switching through every instrument. Both passed: 2 synths left, no errors. The first had **one burst of 47 late messages** at about 6 minutes, at the same time as the dummy audio driver reported stalls (xruns) of the cloud machine; the second (another random seed) had none, slowest pass 28 ms. Most likely the cloud machine, not proven | Tested (cloud), JACK dummy driver |
| Pulse chaos reaching the Pulses, chaos 0 locked (fake engine); bouncing gaps on the real server (rough measurement from the output meter) | Tested (cloud) |
| How Pulse and Bloom sound, in time and balanced, on the Mac | **Needs Roy's test** (TESTING.md, "Milestone 2D test on the Mac") |

## Completed in 2C

- **Fungal spreading** (Roy's idea): a grown, healthy organism sometimes infects an
  empty neighbouring square with a weaker, mutated copy. Seedlings show as hollow rings
  linked to their parent; some take hold and grow, others wither ("did not take").
  Spread (top encoder 3, default 0.7) sets how often; the population limit still caps
  the field, and removing organisms is how the player prunes. In a simulation with four
  starting organisms, spread 0.7 keeps a colony of about 5-12 alive for 15 minutes;
  0.3 lets it die out within about 7 minutes.
- **Mutation** (encoder 4): seedlings vary in vigour, tone, tuning (up to 40 cents) and
  lifespan, and now and then change species.
- **Harmonic attraction** (encoder 7): tuning offsets are pulled towards neighbours
  and exact pitch, so mutated seedlings come into tune with their colony.
- **Crowding / Resources** (encoder 6): each neighbour beyond two drains energy;
  more resources soften it.
- **Pluck density** (encoder 8, default 0.5 = half as busy as 2B; 0.1-2).
- **Smoother encoders** (all instruments): finer steps (128 for the full range instead
  of 96), each turn glides over 0.12 s instead of jumping, and a fast turn's step is
  limited (`config/controllers/mappings/global.json`, encoders section).
- Key and Scale on middle-row encoders 1 and 2.
- Fix (0.2.4, found by Roy): encoders for stepped settings (population, key, scale,
  transpose) did nothing when turned slowly, because the 2C step limit and finer
  steps made each turn smaller than half a value, which was rounded back. Small turns
  now add up: one value per six clicks (test added).
- The lifespan setting applies to newly planted organisms and seedlings (organisms
  already living keep their own lifespan).

## Test status for 2C

| Feature | Status |
|---------|--------|
| Spreading to neighbours, weaker seedlings, some failing, limit respected, frozen organisms not spreading, species mutation, harmonising, crowding and resources, pluck density, encoder glide and step limit (unit tests) | Tested (cloud) |
| Whole suite with the real audio server: 190 tests pass | Tested (cloud), JACK dummy driver |
| 10-minute soak with the window, switching through every instrument: passed, 2 synths left, no errors, 1 late message, one slowest pass of 152 ms (not explained; most likely the cloud machine, not proven). The soak only visits MYCELIUM briefly; a long MYCELIUM-only run is planned for 2F | Tested (cloud), JACK dummy driver |
| How the spreading feels and sounds, the encoders' feel on the Launch Control XL 3 | **Needs Roy's test** (TESTING.md, "Milestone 2C test on the Mac") |

## Completed in 2B

- Three new SynthDefs (`sc/synthdefs/biome_myc_drone/mist/pluck.scd`): Drone (soft
  sines whose upper partials grow with energy, slow drift), Mist (breathing filtered
  noise centred on the organism's pitch) and Pluck (resonant plucks at random moments,
  more often with energy). All clamped and smoothed; they write to the mix bus only.
- `biome/instruments/mycelium_sound.py`: one synth per living organism. Pitch from the
  cell (column = scale note, each row up = two scale notes higher; bottom-left = the
  key's note at C2-B2), energy sets level and brightness, column sets stereo, energy
  sets each species' movement rate. Death closes the gate with a 4-second release
  (the residue). Updates are sent only when a value changes, at most every 0.15 s.
- New parameters: Key (default D), Scale (minor pentatonic, major pentatonic, Dorian,
  harmonic series) and the three species levels (faders 1-3, default 70%). Key and
  scale are on the screen bars; changing them glides every organism to its new note.
- Engine: `synth_on`, `synth_set`, `synth_release` and `synth_kill` for instrument
  SynthDefs, limited to a list of known SynthDefs with clamped ranges (AD-26).
- Bounds: 16 living synths plus at most 16 fading ones; switching away fades every
  organism over 1 s; after an audio server restart the organisms sound again.
- Levels balanced by measurement: each species alone at full energy peaks around
  0.1 (-20 dB) at 0 dB master, similar to the test voice. A full field of 16 at 0 dB
  master stays below the ceiling.

## Test status for 2B

| Feature | Status |
|---------|--------|
| Pitch mapping, synth per organism, species SynthDefs, pan, energy updates and their rate limit, residue release, bounded tails, key change, switching fade, audio restart (fake engine) | Tested (cloud) |
| 16 organisms of all species at full energy and level, 0 dB master, real audio server: sound present, below the ceiling, no server errors, nothing left after all off; audio load about 5% | Tested (cloud), JACK dummy driver, not real-time hardware |
| Whole suite with the real audio server: 183 tests pass | Tested (cloud), JACK dummy driver |
| 10-minute soak with the window, switching through every instrument including MYCELIUM. The first run **failed**: switching away from MYCELIUM left its organisms' synths running (93 left at the end). Fixed (the field is emptied when MYCELIUM is switched away; test added). Second run passed: 2 synths left, no errors, 1 late message, slowest pass 56 ms | Tested (cloud), JACK dummy driver |
| How it sounds, levels, balance between species, clicks, audio load on the Mac | **Needs Roy's test** (TESTING.md, "Milestone 2B test on the Mac") |

## Completed in 2A

- MYCELIUM is a real instrument now (no longer a placeholder): `biome/instruments/
  mycelium.py` and the ecosystem simulation `biome/instruments/ecosystem.py` (AD-25).
- Organisms are planted with energy from the pad velocity, grow while young, slowly
  decline, fade in old age and die, leaving a 4-second residue. Frozen organisms stop
  ageing and changing. At most 16 alive (population limit 1-16, default 12).
- Pads: press empty = plant, press organism = select, hold 0.6 s = remove, pressure
  feeds, `left_1` + pad = freeze or unfreeze, `left_2`-`left_4` choose the species.
- Launchpad lights: species colour, brightness from energy, gentle pulsing; frozen ones
  steady and paler; residues glow dimly.
- Screen picture: the living field (size = energy, colour = species, fading = old age,
  ring = frozen, dashed square = selected, faint ring = residue), species and Freeze
  buttons, information on the selected organism. Tapping the field works like the pads.
- Parameters: Plant species, Growth rate, Population limit, Lifespan (encoders 1, 2 and
  5 of the top row, as in spec §7.1).
- Framework: instrument buttons, screen touches, choice parameters with labels, and the
  screen's "organisms alive" count (AD-25).

## Test status for 2A

| Feature | Status |
|---------|--------|
| Ecosystem: growth, ageing, death and residue; growth rate; feeding; freezing; bounds of 16 organisms and 4 residues; population limit withering; long stalls; saved state (unit tests) | Tested (cloud) |
| MYCELIUM with simulated controllers: planting, selecting, velocity, long press, pressure, modifier, species buttons, LEDs, screen touches, all off, a field living and dying on its own | Tested (cloud) |
| Tapping the picture plants and chooses species (headless window) | Tested (cloud) |
| Whole suite with the real audio server: 175 tests pass | Tested (cloud), JACK dummy driver |
| 4-minute soak with the window (switching, presets, screen actions): passed, 1 late message | Tested (cloud), JACK dummy driver |
| Pads, lights, buttons and touch on Roy's Launchpad Pro MK3 and Mac | **Needs Roy's test** (TESTING.md, "Milestone 2A test on the Mac") |

## Stage 1 against the spec (DESIGN_SPEC.md §10, Stage 1)

| Spec item | Where |
|-----------|-------|
| Repository structure | R2; `biome/` packages (ARCHITECTURE.md §2) |
| Application lifecycle | 0F (start, shutdown, single copy, audio restart) |
| Mode selector | 1B: home screen and Launchpad selector |
| Instrument base class | 1A: `biome/instruments/base.py` (AD-21) |
| Audio server management | 0B, 0F |
| MIDI management | 0C, hot-plug |
| Parameter registry | 0D, per instrument since 1A |
| Controller mapping system | 0D, `global.json` plus one file per instrument since 1A |
| Basic presets | 1C (AD-23) |
| Global volume and limiter | 0B safety master; input stage 1D (AD-24) |
| Basic diagnostics | 0F monitoring; System page 1D |
| Mouse and touchscreen interaction | 0E (touch not yet tried on a touchscreen) |
| Placeholder entries for all five instruments | 1B |

## Stage 1 plan (agreed with Roy 2026-12-02)

| Milestone | Content | Status |
|-----------|---------|--------|
| 1A | Instrument contract; the test voice becomes the first instrument; per-instrument parameters and mapping files | Approved 2026-12-02 |
| 1B | Home screen with five placeholder instruments and the test voice; switching with fade out and in (spec §5.8); selector from a Launchpad Pro MK3 button above the grid | Approved 2026-12-02 |
| 1C | Parameter presets: factory and user, versioned JSON, save, recall, restore defaults, rename, duplicate | Approved 2026-12-02 |
| 1D | Performance screen layout and status strip (spec §8), diagnostics page, picture on/off; input gain and dry monitoring (spec §5.1) | Approved 2026-12-02 |
| 1E | Integration, soak test with switching and presets, Stage 1 release candidate | Approved 2026-12-02 |

## Completed in 1E

- System page: each setting now explains itself (Roy asked what Picture and Screen
  updates do). Picture on/off and the screen update rate are remembered in the user
  settings file (`ui.show_picture`, `ui.max_fps`).
- The soak test also acts as the screen every few seconds: preset recalls, default
  settings, input gain, the hold-to-play note and switching from the home screen.
- Stage 1 release candidate checklist in TESTING.md (part A automated, part B on the
  Mac).
- Review of Stage 1 against the spec (table above) and of the known issues (below).

## Test status for 1E

| Feature | Status |
|---------|--------|
| Screen choices saved and used at the next start (headless window test) | Tested (cloud) |
| Whole suite with the real audio server: 158 tests pass | Tested (cloud), JACK dummy driver |
| 30-minute soak with the window: fast simulated playing, 451 screen actions (preset recalls, defaults, input gain, screen note, switching) and Launchpad-selector switches to every instrument. Passed: no internal or server errors, no synths left over, memory steady at 63-64 MB, typical DSP load 3-7%, control-loop passes mostly under 5 ms. **One late message** (at about 18 minutes; one event reached the audio server after its 30 ms deadline) and one slowest pass of 79 ms, most likely the shared cloud machine (not proven) | Tested (cloud), JACK dummy driver, not real-time hardware |
| Everything on the Mac with both controllers | **Needs Roy's test** (TESTING.md, "Stage 1 release candidate checklist") |

## Completed in 1D

- Audio input (AD-24): new `biome_input` SynthDef replaces the input meter. Input gain
  (-24 to +24 dB), the input meter after the gain, an input bus ready for instruments
  that listen, and dry monitoring (off by default, up to 0 dB) through the master
  safety chain. Shared settings: not in presets, kept through audio restarts.
- Performance screen: the instrument's picture fills most of the play page (test voice:
  the pads, held ones lit; placeholders: name in colour, "not built yet"). Controls
  swaps to the bars and back.
- System page: input gain and dry monitoring with a feedback warning, picture on/off,
  screen updates 30 or 15 a second, and diagnostics (version, audio state and load, late
  messages, slowest control pass, synths, peak memory, internal errors, controllers,
  recent messages).
- The status strip keeps the instrument, audio, controllers, load, mute, preset and
  level meters visible on every page.

## Test status for 1D (approved 2026-12-02)

| Feature | Status |
|---------|--------|
| 10 new tests: input settings reach the engine, start off, stay out of presets, are clamped, survive an audio restart; diagnostics in the snapshot; the picture fills over 45% of an 800 x 480 window and shows held pads; Controls swaps views; the System page input bar, picture off, update rate and diagnostics | Tested (cloud), simulated |
| The input synth on the real audio server accepts gain and dry level; off is silence | Tested (cloud), JACK dummy driver (no real input signal) |
| Whole suite with the real audio server: 157 tests pass | Tested (cloud) |
| 4-minute soak with the window: passed; one slowest pass of 57 ms. Timing switches alone: under 7 ms, so such spikes look like the shared cloud machine, not BIOME (not proven) | Tested (cloud), JACK dummy driver |
| Input gain and dry monitoring with a real signal, feedback behaviour, the picture and System page on the Mac | **Needs Roy's test** (TESTING.md, "Milestone 1D test on the Mac") |

## Completed in 1C

- Presets (AD-23, `biome/core/presets.py`): one JSON file per preset with a format
  version. Factory presets in the repository (`presets/test_voice/`: Soft swell, Bright
  pluck, Low drone; provisional examples, not a musical design), your presets beside the
  settings file, so updates never touch them.
- Recall glides continuous parameters over 0.3 s (`presets.glide_s`); transpose changes
  at once; touching a control ends its glide; faders pick up again afterwards. Master
  volume and mute are never saved or recalled.
- Save, Save as new (automatic name if none typed), Rename, Duplicate, Delete (two taps),
  Default settings. Factory presets cannot be changed, only duplicated.
- Presets page in the window; the current preset shows under the meters, with
  "(changed)" once anything differs. Each instrument keeps its current preset when
  switching.
- Damaged, newer-format or wrong-instrument files are listed as "cannot load" and never
  stop BIOME.
- Fixed: the home screen could open empty if the window started before the control
  thread's first update (found by a 1C test; never seen on Roy's Mac).

## Test status for 1C (approved 2026-12-02)

| Feature | Status |
|---------|--------|
| 14 new tests: factory presets load and stay in range, save and load, names (duplicates, empty, too long), overwrite, rename, duplicate, delete, factory read only, damaged and newer files, glide timing and exact landing, saving during a glide, master volume never recalled, a control ends a glide, faders pick up again, control thread commands and messages, presets kept per instrument across switches, presets page (tap to recall, save as new, two-tap delete) | Tested (cloud), simulated |
| Whole suite with the real audio server: 147 tests pass | Tested (cloud), JACK dummy driver |
| 3-minute soak with the window: passed | Tested (cloud), JACK dummy driver |
| How a recall sounds, typing names, files on the Mac surviving a restart | **Needs Roy's test** (TESTING.md, "Milestone 1C test on the Mac") |

## Completed in 1B

- Five placeholder instruments (MYCELIUM, SEDIMENT, ORBITAL, PRISM, RESONANCE) with
  the spec's names, concepts and colours (exact RGB values provisional). They can be
  chosen but make no sound; their pads glow dimly in their colour.
- Switching (AD-22): the old instrument's notes release, after 1 s anything still
  fading ends quickly, then the new instrument starts. Each instrument keeps its own
  parameter values; master volume and mute are shared.
- Launchpad selector: Launchpad Pro MK3 `top_1` (leftmost button above the grid) opens
  it; the top pad row shows the instruments; a press switches, the button again closes.
  Launchpad X: the Session button. Both in `global.json`.
- Home screen (`biome/ui/home.py`): six large static tiles; the instrument's name at the
  top of the window opens it. The parameter bars follow the active instrument; "Hold to
  play" appears only for the test voice.
- The soak test now switches instruments now and then.
- Screenshots at 800 x 480: project files, `milestone-1B/`.

## Test status for 1B (approved 2026-12-02)

| Feature | Status |
|---------|--------|
| 13 new tests: switching order and timing, pads ignored and dark during the fade, long tails ended after it, parameters kept per instrument, master volume shared, change of mind during a fade, unknown instrument, damaged mapping file, Launchpad selector (open, close, choose, held pad still releases), LEDs no longer used turned off, shutdown and audio restart during a switch, control thread commands, home screen and back | Tested (cloud), simulated |
| Switching with four 8-second notes sounding on the real audio server: silent and no synths left 2 s after choosing | Tested (cloud), JACK dummy driver |
| Whole suite with the real audio server: 133 tests pass | Tested (cloud) |
| 5-minute soak with switching and the window: passed, no errors, no synths left over (one slowest loop pass of 42 ms, otherwise under 3 ms) | Tested (cloud), JACK dummy driver |
| How a switch sounds, the selector on the real Launchpad, touch on the home screen | **Needs Roy's test** (TESTING.md, "Milestone 1B test on the Mac") |

## Completed in 1A

- `biome/instruments/base.py`: the instrument contract (AD-21), covering every item of
  the spec's module contract. Each method is documented in plain terms in the file.
- `biome/instruments/test_voice.py`: the Stage 0 test voice moved into an instrument,
  with the same sound, limits, LEDs and screen note.
- `biome/instruments/__init__.py`: the registry of instruments (one so far).
- The play session (`biome/core/session.py`) is now the shared framework around the
  active instrument: encoders, faders and soft takeover, mute, all off, master volume,
  LED sending, disconnects and audio restarts.
- Parameters: each instrument declares its own; master volume is shared
  (`build_parameters`).
- Mapping files split: `global.json` (mute, all off, master volume fader) and
  `test_voice.json` (pads, encoders, voice level fader). A control assigned in both is
  refused with a clear message.
- Screen snapshots name the active instrument and carry its screen state, ready for 1B
  and 1D. `play` prints the instrument's name.

## Test status for 1A (approved 2026-12-02)

| Feature | Status |
|---------|--------|
| All 105 earlier tests unchanged in what they check, adjusted only for the new code locations; they pass | Tested (cloud) |
| 14 new tests: every registered instrument keeps the contract, mapping files combine and refuse duplicates, the framework passes pads, pressure, touches, parameters, disconnects, audio restarts and shutdown to the instrument in the right order, master volume and shared buttons stay in the framework, pad LEDs come from the instrument, snapshots name the instrument | Tested (cloud) |
| Whole suite with the real audio server: 119 tests pass | Tested (cloud), JACK dummy driver |
| 5-minute soak test with the window: passed, slowest loop pass 9.2 ms, no errors, no synths left over | Tested (cloud), JACK dummy driver |
| `play` lists the same controls as before, starting with the instrument's name; stops cleanly | Tested (cloud) |
| Everything on the Mac with both controllers behaves as in Stage 0 | **Needs Roy's test** (TESTING.md, "Milestone 1A test on the Mac") |

## Completed in 0F

- **Start-up and shutdown:** only one BIOME runs at a time (a lock beside the user
  settings); a second copy says so instead of silencing the first. Window close, Ctrl-C,
  Terminal close and quit all release notes, fade out, stop the audio server and restore
  the controllers, even if one of those steps fails.
- **Audio stability:** if the audio server stops while BIOME runs, BIOME notices, shows
  "Audio restarting", starts a new server after 2 s with master volume and mute kept,
  and gives up after 3 failures in 2 minutes. The window then offers "Retry audio".
- **Bounded sound:** besides the 8 held notes, notes still fading out are limited to 24
  in all; beyond that the oldest fade ends within 0.25 s (found by the soak test).
- **Error handling:** an unexpected fault inside the control loop is reported once (in
  the window and Terminal) and the loop carries on; sound and controllers keep working.
- **Resource monitoring:** the window shows the audio server's CPU load ("DSP 3%"),
  counts late messages, and watches the control loop's slowest pass; the indicator
  turns amber or red when they are high.
- **One control loop:** `./run_mac.sh play` now uses the same control thread as the
  window, so both behave identically.
- **Operation without controllers or audio:** the window and controllers work without
  each other; without an audio server they still run and say why.
- **Install and update:** the window library is installed separately, so a Mac that
  cannot run it (macOS older than 14) still gets sound, MIDI and `play`; failed
  downloads give a clear message; `--check` reports the macOS version.
- **Soak test findings fixed:** a very fast tap (press and release within about 1 ms
  of the note starting) left a note sounding for ever, because the release arrived in
  the synth's first control block; releases now come at least 10 ms after the start.
  Ending a fading note early no longer addresses notes that have already ended.
- **Soak test tool:** `scripts/soak_test.py` plays simulated controllers against the
  real audio server for a set time and checks load, memory and leftover synths.

## Test status for 0F

| Feature | Status |
|---------|--------|
| 14 new tests: release timing, audio server restart with settings kept, giving up and retrying, no audio at start, internal fault survival, shutdown when a step fails, load monitoring, status parsing, single-instance lock, release-tail limit | Tested (cloud), simulated |
| Real audio server killed during a run: BIOME restarts it and plays again | Tested (cloud), Linux with JACK dummy driver |
| Second copy refused while one runs; `play` and window shut down cleanly on SIGTERM, no scsynth left | Tested (cloud) |
| Soak test, 10 minutes of fast simulated playing with the window running, real audio server: no internal or server errors, no late messages, slowest control-loop pass 10.9 ms, memory steady at about 60 MB, no synths left over afterwards (after fixing the two faults it found) | Tested (cloud), JACK dummy driver, not real-time hardware |
| Soak test, 60 minutes (seed 7) with the window running, real audio server: passed. No internal or server errors, no late messages, memory steady at 59.3–59.6 MB, no synths left over. Typical DSP load 3–6% and control-loop pass under 2 ms; two isolated spikes (a 50% DSP reading with no notes playing at 42.5 min, and a slowest loop pass of 87 ms) are most likely the shared cloud machine, not BIOME, but this is not proven | Tested (cloud), JACK dummy driver, not real-time hardware |
| Whole suite: 105 tests pass, including 5 against a real audio server | Tested (cloud) |
| Everything on the Mac with both controllers | **Needs Roy's test** (TESTING.md, "Stage 0 release candidate checklist") |

## Completed in 0E (approved 2026-12-01)

- Window (`biome/ui/`, `biome/gui.py`), opened by `./run_mac.sh` or `./run_mac.sh gui`,
  windowed or `--fullscreen`.
- Dark, restrained look (`biome/ui/theme.py`): near-black surfaces, grey text, one muted
  sea-green accent, red only for mute and faults. No animation.
- Ten parameter bars (drag to change, relative so a touch never jumps) with live values
  from any source; hold-to-play test note; all notes off; voice count.
- Input and output peak meters (-60 to 0 dBFS) from the engine's level replies.
- Status lights: audio (with sample rate, or the reason it is off) and each controller.
- Large MUTE button (also M key) in step with the controller mute buttons.
- Scaling from the 800 x 480 reference (7-inch screen): every size multiplies by the
  window's scale; touch targets are at least 44 pixels at the reference size.
- Control thread (`biome/core/control.py`): owns engine, controllers and session; the
  window only sends requests and reads snapshots (30 per second). If the audio server
  cannot start, the window and controllers keep working and show why.
- `./run_mac.sh play`, `audio` and `midi` are unchanged.

## Test status for 0E

| Feature | Status |
|---------|--------|
| 12 new tests: control thread requests and snapshots, mute, screen note, malformed requests ignored, clean stop restores controllers, no audio server; window touch sizes, scaling, drag without jump, mute button, hold-to-play, controller changes shown | Tested (cloud), headless Qt with simulated controllers and engine |
| Window with the real audio server: screen note sounds, meters move, mute silences, clean shutdown on close or SIGTERM (no scsynth left); screenshots at 800 x 480, 1024 x 600, 1600 x 960 | Tested (cloud), offscreen, no speakers |
| All earlier tests still pass (93 in total) | Tested (cloud) |
| Window on the Mac, sound while dragging and resizing, input meter, touch | **Needs Roy's test** (TESTING.md, "Window test on the Mac") |

## Completed in 0D (approved 2026-12-01)

- `./run_mac.sh play` (`biome/play.py`): starts the audio server and both controllers
  and runs the control loop on one thread (AD-3).
- Parameter registry (`biome/core/parameters.py`, AD-5): range, default, linear or
  exponential curve, unit, step; controllers work in normalised positions.
- Play session (`biome/core/session.py`): each pad press starts its own test voice
  (pitch from the pad position, level from velocity, filter from pressure, polyphonic or
  channel); release fades it; at most 8 voices, oldest released first.
- Launch Control XL 3: relative encoders change eight parameters in steps (no jumps);
  faders use software soft takeover (AD-14); mute and all-off buttons.
- RGB LED feedback: Launchpad pads (layout, root notes, held pads) and buttons; Launch
  Control encoder and button LEDs. Only changes are sent, at most 30 times a second.
- Mapping file `config/controllers/mappings/stage0.json`: every control assignment,
  pad layout, colours and voice limit.
- Safe disconnects: an unplugged Launchpad releases its sounding notes; a replugged
  controller gets its LEDs back; faders must be picked up again. Audio is unaffected.
- Engine: per-note start, change and release as timestamped bundles (AD-4).
- The `audio` check and `midi` monitor are unchanged.

## Test status for 0D

| Feature | Status |
|---------|--------|
| 24 new unit tests: parameter scaling, soft takeover, LED bytes against the guides, mapping file consistency, pad pitches, velocity, voice limit, pressure (poly and channel), encoders, master fader takeover, mute and all-off buttons, unplug releases notes, LED change-only sending, LED rate limit, LED refresh on reconnect | Tested (cloud), with simulated controllers |
| Real `scsynth` (Linux, JACK dummy driver): eight loud played notes at 0 dB master stay under the -1 dBFS ceiling and free themselves after release; simulated controller events play and stop a note through the session | Tested (cloud) |
| `./run_mac.sh play` starts, runs without MIDI and shuts down cleanly (no scsynth left) | Tested (cloud) |
| All 0A-0C tests still pass (81 tests in total) | Tested (cloud) |
| Sound from pads, LEDs, encoders, faders, buttons, unplugging during play | **Tested (Mac)**, Roy, 2026-12-01 ("all of this works well") |

## Completed in 0C (approved 2026-12-01)

- Port discovery and hot-plug polling with name fragments from config
  (`biome/hal/midi.py`).
- Launchpad X driver: Programmer mode, pads (x, y), velocity, polyphonic pressure,
  top and side buttons; Live mode restored on exit (`biome/hal/controllers.py`).
- Launch Control XL 3 driver: DAW mode, relative encoders (signed steps), faders, button
  rows, side buttons, shift, mode reports; standalone mode restored on exit.
- Hardware-independent `ControlEvent` (`biome/hal/events.py`).
- Control numbering in `config/controllers/launchpad_x.json` and `launch_control_xl3.json`.
- Diagnostic monitor: `./run_mac.sh midi` (`biome/midi_monitor.py`), with `--all`,
  `--no-raw`, `--quiet-pressure`, `--debug`, `--show-clock`. MIDI clock, transport and
  active sensing are dropped in the MIDI layer unless asked for.
- The audio engine is unchanged.

## Test status for 0C

| Feature | Status |
|---------|--------|
| 18 MIDI unit tests: set-up and exit bytes against the manuals, pad grid corners, velocity, release, pressure, buttons, relative and absolute encoders, faders, shift, mode report, port pairing (macOS and Linux names), connect, unplug, replug, shutdown, no controllers, unknown devices, faulty message, MIDI unavailable | Tested (cloud), with a simulated MIDI system |
| All 0A/0B tests (25, one needs a real scsynth) still pass | Tested (cloud) |
| MIDI unavailable gives a clear message (no ALSA in the cloud) | Tested (cloud) |
| Launch Control XL 3: detection, DAW mode, every encoder, fader and button (Mode sends nothing, as documented) | **Tested (Mac)**, Roy, 2026-12-01 |
| Launchpad Pro MK3: detection, Programmer mode, pads, velocity, release, channel pressure | **Tested (Mac)**, Roy, 2026-12-01 (0.0.7) |
| Launchpad Pro MK3: every pad corner to corner, all 41 surrounding buttons (CC numbers now in the config) | **Tested (Mac)**, Roy, 2026-12-01 (0.0.8) |
| Launchpad Pro MK3 polyphonic (per-pad) pressure, after switching the device to Polyphonic | **Tested (Mac)**, Roy, 2026-12-01 |
| MIDI clock from the Pro hidden by default | **Tested (Mac)**, Roy, 2026-12-01 (0.0.8) |
| Hot-plug: both controllers disconnect and reconnect in their BIOME modes (0.0.10) | **Tested (Mac)**, Roy, 2026-12-01 |
| Ctrl-C exit to normal modes, `audio` regression | **Tested (Mac)**, Roy, 2026-12-01 | (TESTING.md, "MIDI input test on the Mac") |

0B on the Mac: tone, smooth changes, no clicks, mute, quit cleanup and unknown device
fallback all confirmed by Roy on 2026-12-01 (after the AD-13 sample-rate fix).

## Outstanding decisions for Roy

- Performance computer: Raspberry Pi 5 or the 2014 Mac mini (HARDWARE.md). Not needed
  for Stage 0; needed before buying Stage 8 hardware.

## Agreed with Roy for Stage 1 (2026-12-02)

Roy approved the overnight recommendations (proposal in the project files,
`overnight/stage1-proposal.md`):
- Stage 1 is the shared framework (milestones 1A–1E); MYCELIUM follows as Stage 2.
- The instrument selector opens from a Launchpad Pro MK3 button above the grid, set in
  the mapping file.
- Input gain and dry monitoring are built in Stage 1; global effects wait for MYCELIUM.
- Home screen tiles are static in Stage 1; animated previews arrive with each instrument.
- Performance computer: test the Mac mini (after a Monterey upgrade) before deciding.
- Open idea from Roy: an iPhone or iPad as BIOME's screen (screen sharing or a browser
  page over Wi-Fi). Not decided; would be an architecture change. Works without internet
  or a venue network: a USB-C Ethernet adapter and cable to the computer, or a private
  Wi-Fi network from the Pi or a travel router (desk check, not tried).

## Known issues and limitations

- **Short audio-load peaks of about 50% (found 2026-12-04, SG-B):** in some cloud soak
  runs one status reading shows a peak near 50% (and once an average near 45%) for a
  moment, then back to 3-5%. No late messages, no errors. It follows the field's random
  path: it appears with Contest switched off too (seeds 3 and 4), and not with others.
  Engine calls around it are ordinary level and brightness changes. Not yet explained;
  to watch on the Mac mini. Likely the cloud machine, but not proven.

Stage 2 (2A-2F):
- The effects are one shared reverb and one delay (no per-instrument effect chains).
  Their sound is a first version, judged so far only from measurements.
- Organisms do not move (attraction and repulsion from the spec are not built; spreading
  covers most of what Roy asked for). Sound design and levels are first versions.
- The ecosystem starts empty again after switching to another instrument and back.
- "All notes off" clears the MYCELIUM field.
- The Launchpad X has no species or freeze buttons yet; use the screen.
- Launchpad colours are provisional until seen on Roy's Pro MK3.

Stage 1 (reviewed in 1E):
- The four remaining instruments are silent placeholders until their own stages.
- Preset names are typed with a keyboard; a touchscreen-only setup (Pi) will need an
  on-screen keyboard or automatic names (Save as new already names presets itself).
- Presets cannot yet be recalled from the controllers, only from the screen.
- No automatic feedback detection; dry monitoring starts off and the System page warns
  (AD-24). The input bus is ready but no instrument listens yet; wet and dry balance
  comes with the first one that does.
- BIOME always starts on the default instrument (test voice), not where it was left,
  and the home screen is not shown at start. Both are one-line changes if wanted.
- The switch fade (1 s) and preset glide (0.3 s) are set in `config/defaults.json`,
  not on screen.
- Cloud soak tests show occasional single slow control-loop passes (40-90 ms) that
  timing of the switch code alone does not reproduce; most likely the shared cloud
  machine. Roy's Mac runs show the real figure on the System page.

Stage 0:

- Roy's first 0C run (2026-12-01): his Launchpad is a Pro MK3, which BIOME did not yet
  know, so it was never set up. Fixed in 0.0.6. The Pro's surrounding buttons are named
  by position (0.0.9), not by their printed labels; musical roles are assigned later.
- The Launchpad Pro MK3 sends MIDI clock continuously. Since 0.0.8 BIOME ignores clock,
  transport and active sensing unless asked (`--show-clock`). Tempo sync, if wanted, is a
  later decision.
- Port names were inferred from the manuals and common macOS naming; Roy's port list
  will confirm them. If they differ, only the JSON files need changing.
- Hot-plug on macOS: with 0.0.9 Roy's replugged controllers were not noticed, because
  CoreMIDI only refreshes a program's port list while the program runs its CoreFoundation
  run loop. 0.0.10 runs that loop briefly before each port check (on the thread that
  first used MIDI, which must stay the control thread). Confirmed working by Roy with
  0.0.10 on 2026-12-01.
- The Launchpad's aftertouch setting may persist after BIOME exits (it is the same as
  the device's AFT setup page).
- Pressure messages are frequent; the monitor shows all of them unless
  `--quiet-pressure` is used. In play mode BIOME sends at most one filter
  update per voice per control-loop pass, however many pressure messages arrive.
- With an unknown `--device` name, SuperCollider silently uses the system default
  devices, but BIOME's start-up line still names the requested device.
- On macOS, BIOME relies on the interface being set to 48 kHz in Audio MIDI Setup
  (AD-13).
- If BIOME itself is killed forcibly (not quit), `scsynth` keeps running until the next
  BIOME start shuts it down, and the controllers stay in BIOME's modes until replugged.
  If only the audio server stops, BIOME restarts it (0F).
- No touchscreen has been tried yet. Qt turns touches into mouse presses, which the
  window uses; multi-touch (two bars at once) is not supported yet.
- Pad-to-sound timing includes the fixed 30 ms event latency (AD-4); Roy found 0D
  playing fine. It is configurable (`event_latency_s`).
- The pad layout (rows in fourths from C2) and all colours are a provisional test
  mapping, not a musical design decision. They live in the mapping file.
- Pressure changes the filter with the SynthDef's 0.3 s smoothing, so it responds gently
  rather than instantly.
- LED pulsing is not used yet; static RGB colours only.
- The Launch Control XL 3 guide does not state the RGB SysEx value range; BIOME sends
  0-127 (the limit for SysEx data bytes). Roy's 0D test showed the colours working.
- Audio dropouts are not detected directly (scsynth on macOS does not report them);
  late messages and DSP load are the available signs.
- The soak test simulates controllers; a long run with real controllers is part of
  Roy's checklist.
- `python-rtmidi` has had no release since 2023-11 and has no wheels for Python 3.13+.
- Raspberry Pi facts are desk-checked only.

## Plan for milestones 0B–0F

Each milestone builds code in its permanent package location, so Stage 1 extends it
rather than replacing it. Each ends with Roy's hands-on test and approval.

### 0B: Audio engine (implemented)
- Locate and launch `scsynth` with configured port, 48 kHz, buffer size, device and
  channels; wait for it to answer `/status`; shut it down cleanly; remove a stale BIOME
  server left by a crash. Clear messages for a missing app or audio device.
- OSC client (`python-osc`); simple node ID allocation.
- First SynthDefs: safety master (DC block, lagged gain, limiter, clip) and one sustained
  test voice with pitch, filter, amplitude and slow modulation, all smoothed. Input level
  meter reported back with `SendReply`.
- A small command-line audio check: start, tone on, change parameters, mute, quit.
- `sclang` script to compile SynthDefs; compiled files committed.
- **Roy tests:** hear the tone at a low level, smooth changes without clicks, mute acts
  immediately, input meter moves, no `scsynth` left after quitting.

### 0C: MIDI input (implemented)
- Port discovery by configurable name fragments; hot-plug polling.
- Launchpad X into Programmer mode with polyphonic aftertouch; Launch Control XL 3 into
  DAW mode with relative encoders. Both restored on exit.
- Raw MIDI converted to BIOME controller events (pad on, off, pressure; encoder delta;
  fader; button). A monitor command prints them.
- **Roy tests:** every control appears in the monitor; unplug and replug; start without
  controllers; controllers behave normally after quitting.

### 0D: Controller feedback and control path (implemented)
- Minimal parameter registry (range, curve, smoothing) and JSON mapping for the test voice.
- Pad toggles the voice; encoders change pitch, filter, amplitude, modulation; faders use
  soft takeover.
- Launchpad RGB LEDs (batched, rate-limited), BIOME-driven pulse; Launch Control LEDs.
- **Roy tests:** the spec's Stage 0 controller criteria; LED state matches sound.

### 0E: Graphical interface (implemented)
- PySide6 window: voice on/off, parameter sliders, level meters, engine and controller
  status, emergency mute. Finger-sized controls; windowed and fullscreen.
- GUI reads snapshots at up to 30 fps; never sends OSC itself.
- **Roy tests:** screen and controllers stay in step; dragging and resizing the window
  causes no audio glitches.

### 0F: Integration and stability (implemented)
- One launch command; ordered startup and shutdown; detect and recover from a `scsynth`
  crash with output kept silent until safe.
- 30-minute soak test; GUI stress test; hot-plug during sound.
- Desk check of Raspberry Pi ARM64 dependency availability.
- **Roy tests:** the full Stage 0 acceptance list in DESIGN_SPEC.md §10.

## Milestone completion report (use at the end of every milestone)

Changes, relevant files, tests performed, tests for Roy, known issues, decisions,
DEVELOPMENT.md updated, commits made, next milestone recommended, then stop.
