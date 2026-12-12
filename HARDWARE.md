# HARDWARE.md: BIOME hardware

## Available now

| Item | Role | Status |
|------|------|--------|
| MacBook Pro 14-inch (2021), Apple M1 Pro, 16 GB, macOS Tahoe 26.7.1 | Development and testing | 0B audio check tested by Roy, 2026-12-01 |
| Behringer UMC22 USB audio interface (2 in, 2 out) | Audio input and output on the Mac | 0B audio check tested by Roy, 2026-12-01 |
| Novation Launchpad Pro MK3 | Spatial pad interface (Roy's actual Launchpad; DESIGN_SPEC.md R8, agreed) | Tested on Roy's Mac 2026-12-01: Programmer mode, all pads, velocity, channel pressure, all surrounding buttons |
| Novation Launchpad X | Optional alternative (Roy later said he has one; not yet tested on it) | Supported in code, untested on hardware |
| Novation Launch Control XL 3 (Mk3) | Encoders, faders, buttons | Tested on Roy's Mac 2026-12-01: all controls |
| Other external audio interfaces and instruments | Sound sources | Not yet tested with BIOME |

## 2014 Mac mini: now the deployment and listening-test computer (chosen over the Pi after this desk check, 2026-12-01)

*Update 2026-12-12:* the mini runs macOS Monterey 12.7.6 with PySide6 6.9.3 and is where every milestone is tested; Raspberry Pi 5 and Pisound are a historical plan. The desk check below is kept as written.

Roy is considering a Mac mini (Late 2014, A1347), Intel Core i5 (4th generation),
8 GB RAM, 250 GB SSD, macOS Mojave (10.14), instead of the Raspberry Pi 5. It has its
own line input and output and four USB ports. Desk check only, nothing tried:

| Item | On Mojave 10.14 | After upgrading to Monterey 12 (newest macOS this model supports) |
|------|-----------------|------------------------------|
| Python 3.12 (python.org universal2 installer) | Expected to work; to confirm | Works |
| python-rtmidi 1.5.8, mido, python-osc | Work (x86_64 wheel for macOS 10.9 and later) | Work |
| SuperCollider | Current release's minimum macOS to be checked | Expected to work; to confirm |
| BIOME window (PySide6) | **Not possible**: PySide6 6.5 and later need macOS 11 or later | PySide6 6.9.3 (needs macOS 12) instead of 6.12.1; a pin change for this computer |
| Touchscreen | macOS has no built-in touchscreen support: many screens act only as a single-point mouse, or need a third-party driver | Same |

Conclusion so far: workable for sound, MIDI and the window only after upgrading to
Monterey and pinning PySide6 6.9.3 for it. The touchscreen is the larger question and
must be checked for any screen chosen. Stage 0 work does not change either way.

## Proposed final hardware (not purchased)

Raspberry Pi 5 (8 GB provisional), Pisound v1.2 or later, Pisound enclosure, Raspberry Pi
Active Cooler, about 7-inch touchscreen (provisionally HDMI with USB touch), mains and
portable power.

## Confirmed compatibility

The facts below come from the manuals and package metadata, except where a line says it
was tested by Roy. Roy's tests so far: the 0B audio check on the Mac and UMC22, and both
controllers with the 0C MIDI monitor (2026-12-01).

**Launchpad X** (Programmer's Reference Manual)
- Two USB MIDI interfaces: `LPX DAW` and `LPX MIDI`. BIOME uses `LPX MIDI` in
  Programmer mode.
- Programmer mode selected by SysEx (layout `7Fh`) or the Session-button setup menu.
- Aftertouch configurable by SysEx (`0Bh`): polyphonic, channel, or off.
- RGB LED lighting SysEx (`03h`) accepts many pads in one message, 0–127 per channel.
- Built-in flashing and pulsing follow MIDI clock (120 BPM without clock).

**Launchpad Pro MK3** (Programmer's Reference Guide, Novation `LPP3_prog_ref_guide_200415`,
https://fael-downloads-prod.focusrite.com/customer/prod/s3fs-public/downloads/LPP3_prog_ref_guide_200415.pdf;
not in the project files)
- Three USB interfaces: `LPProMK3 MIDI` (Programmer mode), `LPProMK3 DIN`, `LPProMK3 DAW`.
- SysEx header F0 00 20 29 02 0E. Programmer mode: command 0Eh with 01 (Live: 00).
- Pads in Programmer mode: notes 11–88, same as the Launchpad X.
- Surrounding buttons (confirmed on Roy's device, 2026-12-01): CC on channel 1, 127/0.
  Top row 91-98, top-left corner 90, right column 89-19 and left column 80-10 (top to
  bottom), track select row under the grid 101-108, outer bottom row 1-8 (left to right).
- Printed labels (user guide, "Hardware Overview" p.11): top-left corner Shift; top row
  ◄ ► Session Note Chord Custom Sequencer Projects; left column ▲ ▼ then Clear,
  Duplicate, Quantise, Fixed Length, Play, Record. BIOME's use since NAV-A: top row and
  ▲ ▼ are navigation (global.json), Record records line in, Shift is MYCELIUM's freeze
  modifier; since 0.3.11 the row under the grid chooses its species and Clear, Duplicate,
  Quantise, Fixed Length and Play keep jobs close to their labels (mycelium.json). Programmer mode addresses the full 9x9 of
  buttons and pads, so these LEDs are BIOME's to set (user guide A.1.9, p.63).
- Sends MIDI clock continuously; BIOME ignores it by default.
- AFT page (Roy's device, 2026-12-01): the pressure-mode row reads red = off, then
  channel, then polyphonic; the lit one is selected. Polyphonic tested by Roy: per-pad
  pressure (A0) arrives correctly.
- No aftertouch SysEx in the guide: choose polyphonic aftertouch on the device
  (hold Setup; track select 3 opens the AFT page; Novation online user guide, "Using the Launchpad Pro MK3's Setup page").
- Layout readback (00h) reports layout 11h in Programmer mode; BIOME uses it as a
  confirmation when it arrives.
- RGB LED SysEx: F0 00 20 29 02 0E 03 <colourspec>... F7; colourspec = type (00 static
  palette, 01 flashing, 02 pulsing, 03 RGB), LED index, data (RGB: three bytes 0-127).
  Up to 106 colourspecs per message (p.13-14). LED indices are the Programmer-mode
  numbers. Flashing and pulsing follow MIDI clock (p.11). BIOME uses RGB (0D).

**Launch Control XL 3** (Programmer's Reference Guide)
- USB interfaces: `MIDI`, `DAW`, and two `To DIN` outputs. BIOME uses `DAW` in DAW mode.
- DAW mode enabled and disabled by note or SysEx; BIOME must disable it on exit.
- Each encoder row can be switched to relative mode (pivot 64); CC numbers then shift.
- Button and encoder LEDs coloured by CC (palette) or by RGB SysEx.
- Optional touch events for continuous controls. Display is programmable but unused for now.
- DAW-mode CC numbers, read from the guide's picture (p.9): encoders 13–20, 21–28, 29–36
  (channel 16; relative 77–84, 85–92, 93–100); faders 5–12 (channel 16); button rows
  37–44 and 45–52 (channel 1); page up/down 106/107; track 103/102; record 118; play 116;
  solo/arm 65; mute/select 66; button 104; shift 63 (channel 7). To be confirmed on the
  real device with the MIDI monitor (0C test).
- Optional hardware fader pickup (feature CC 70) and touch events (CC 71). BIOME uses
  its own soft takeover instead (ARCHITECTURE.md AD-14).
- LEDs (p.11-12): a control's DAW-mode CC number is its LED index (encoders use their
  absolute numbers even in relative mode). RGB SysEx: F0 00 20 29 02 15 01 53 <index>
  <R> <G> <B> F7. The value range is not stated; BIOME sends 0-127.
- Tested by Roy on 2026-12-01 with the MIDI monitor: every encoder, fader and button
  reports correctly, so the CC numbers above (including track 103/102) are confirmed.
  The Mode button sends nothing, as expected: the guide's DAW-mode picture marks it
  "n/a", because the device handles it itself.
- On Roy's Mac its ports are `LCXL3 2 DAW Out/In` (device ID 2). It echoes the DAW mode
  message (9F 0C 7F) back, which BIOME treats as confirmation.

**Pisound** (vendor documentation)
- Driver is in the mainline Linux kernel (ALSA audio and MIDI).
- Raspberry Pi 5 supported. The Active Cooler fits between Pisound and Pi 5 from Pisound
  hardware v1.2.
- Vendor offers Patchbox OS (Raspberry Pi OS Lite with audio tools) as an alternative.

**Mac and UMC22** (not yet physically confirmed)
- macOS Tahoe satisfies the current PySide6 requirement (macOS 14 or later).
- The UMC22 is a class-compliant USB interface and supports 48 kHz. Its macOS device name
  may be generic (often "USB Audio CODEC"); the `log` command in the audio check shows the
  real name.
- Its two inputs are a microphone input and an instrument input, so BIOME's stereo input
  is two mono sources for now.

## Outstanding hardware decisions

| Decision | Needed by | Notes |
|----------|-----------|-------|
| Raspberry Pi 5 or 2014 Mac mini as the performance computer | Before Stage 8 purchases | See "Candidate alternative" above; Mac mini needs Monterey, PySide6 6.9 and a touchscreen that works on macOS |
| Raspberry Pi OS release | Stage 8 | Debian 13 based release recommended because of PySide6 wheel requirements (see ARCHITECTURE.md §4) |
| Linux audio server (PipeWire-JACK or JACK direct) | Stage 8 | Choose by latency and stability benchmark |
| Touchscreen model | Stage 8 | Needs Linux touch support and readable size for finger targets |
| Enclosure and cooling fit with Pisound | Before purchase | Check Active Cooler clearance |
| Power supply and portable power | Before purchase | Pi 5 plus touchscreen plus USB-powered controllers |
| Use of the Pisound button | Stage 8 | Candidate for safe shutdown or emergency mute |
