# HARDWARE.md: BIOME hardware

## Available now

| Item | Role | Status |
|------|------|--------|
| MacBook Pro 14-inch (2021), Apple M1 Pro, 16 GB, macOS Tahoe 26.7.1 | Development and testing | 0B audio check awaiting Roy's test |
| Behringer UMC22 USB audio interface (2 in, 2 out) | Audio input and output on the Mac | 0B audio check awaiting Roy's test |
| Novation Launchpad X | Spatial pad interface | 0C MIDI monitor awaiting Roy's test |
| Novation Launch Control XL 3 (Mk3) | Encoders, faders, buttons | 0C MIDI monitor awaiting Roy's test |
| Other external audio interfaces and instruments | Sound sources | Not yet tested with BIOME |

## Proposed final hardware (not purchased)

Raspberry Pi 5 (8 GB provisional), Pisound v1.2 or later, Pisound enclosure, Raspberry Pi
Active Cooler, about 7-inch touchscreen (provisionally HDMI with USB touch), mains and
portable power.

## Confirmed compatibility

Nothing is confirmed by physical testing yet. The facts below come from the supplied
manuals and package metadata only.

**Launchpad X** (Programmer's Reference Manual)
- Two USB MIDI interfaces: `LPX DAW` and `LPX MIDI`. BIOME uses `LPX MIDI` in
  Programmer mode.
- Programmer mode selected by SysEx (layout `7Fh`) or the Session-button setup menu.
- Aftertouch configurable by SysEx (`0Bh`): polyphonic, channel, or off.
- RGB LED lighting SysEx (`03h`) accepts many pads in one message, 0–127 per channel.
- Built-in flashing and pulsing follow MIDI clock (120 BPM without clock).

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
- Optional hardware fader pickup (feature CC 70) and touch events (CC 71).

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
| Raspberry Pi OS release | Stage 8 | Debian 13 based release recommended because of PySide6 wheel requirements (see ARCHITECTURE.md §4) |
| Linux audio server (PipeWire-JACK or JACK direct) | Stage 8 | Choose by latency and stability benchmark |
| Touchscreen model | Stage 8 | Needs Linux touch support and readable size for finger targets |
| Enclosure and cooling fit with Pisound | Before purchase | Check Active Cooler clearance |
| Power supply and portable power | Before purchase | Pi 5 plus touchscreen plus USB-powered controllers |
| Use of the Pisound button | Stage 8 | Candidate for safe shutdown or emergency mute |
