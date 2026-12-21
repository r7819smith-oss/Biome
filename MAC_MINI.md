# MAC_MINI.md: BIOME on the dedicated Mac mini

The Mac mini is BIOME's instrument computer and, from 2026-12-03 (Roy's choice), the
computer every milestone is tested on. Code is built and committed elsewhere (the cloud
or the MacBook) and deployed to the mini with one command from the MacBook. The
mini never has its own version of the code; every release on it is an exact copy of a
commit.

Commands below say where they run: **MacBook** (in Terminal, in the BIOME folder) or
**mini** (on the mini itself; from the MacBook, `deploy/macmini/macmini.sh ssh`).

## The computer

Audited 2026-12-03 over SSH.

| Item | Value |
|------|-------|
| Model | Mac mini Late 2014 (Macmini7,1) |
| macOS | Monterey 12.7.6 (21H1320), the newest this model supports |
| Processor | Intel Core i5-4278U, 2 cores (4 threads), 2.6 GHz, Haswell, x86_64 |
| Memory | 8 GB |
| Storage | Apple SSD 251 GB, about 211 GB free |
| Graphics | Intel Iris (1.5 GB shared), Metal supported |
| Display | Dell U3419W 3440x1440 on HDMI, **30 Hz only** (the mini's HDMI 1.4). A Thunderbolt / mini DisplayPort cable gives 60 Hz |
| Audio | Built-in output (headphone socket), HDMI output; the built-in line input appears only when something is plugged into it |
| USB / MIDI | Nothing connected at the audit |
| Network | Wired Ethernet `en0`, home network only, name `mini.local`; Wi-Fi also on |
| User | `roysmith` (administrator), logged in on the mini's screen |
| Remote access | Remote Login (SSH) and Screen Sharing on; Remote Management off. Nothing is reachable from the internet |

Found as they are and **not changed** (Roy's decision, later): System Integrity
Protection is disabled, the firewall is off, FileVault is off. Turning SIP back on needs
the mini started in Recovery mode (`csrutil enable`), so it is a physical step.

Software before setup: Safari only. No Command Line Tools, no Homebrew. `git` and
`python3` in `/usr/bin` are only placeholders that open an "install developer tools"
dialog on the mini's screen; the scripts never call them.

## What is installed, and why these versions

| Component | Version | Why |
|-----------|---------|-----|
| SuperCollider | 3.14.1 (universal build) | Needs macOS 11 or later. Checked against GitHub's published SHA-256 and Apple's notarisation |
| Python | 3.12.10 (python.org installer, macOS 11+) | BIOME uses Python 3.12 (AD-7); 3.12.10 is the last 3.12 release with a macOS installer. Installed without IDLE, the docs or the shell-profile change |
| python-osc, mido, python-rtmidi | 1.10.3, 1.3.3, 1.5.8 (from `requirements.txt`) | Same as the MacBook; rtmidi has an Intel wheel for Python 3.12 |
| PySide6-Essentials, shiboken6 | **6.9.3** (`deploy/macmini/requirements-gui-monterey.txt`) | The MacBook's 6.12.1 needs macOS 14. 6.9.3 is the newest with a macOS 12 wheel. BIOME uses only basic Qt Widgets and QPainter |
| Power | system and disk sleep off, Power Nap off; screen sleep stays (10 min) | Before: the mini slept after 1 minute, which would cut off a playing session |

Versions and checksums are in `deploy/macmini/versions.env`; change them there only.
No Homebrew, Xcode tools, git or background services are installed on the mini.

## Folders on the mini

```
~/BIOME/
  releases/<date>-v<version>-<commit>/   one per deploy, never edited
  current  -> the release that starts
  previous -> the one before the last switch
  stable   -> the one marked as known good
  venvs/<key>/        Python environments, shared by releases with the same requirements
  logs/               biome-<date>.log per start, latest.log; task-*.log for tests
  bin/                the mini's scripts (copied from deploy/macmini on every command)
  downloads/          the SuperCollider and Python installers
~/Music/BIOME Samples/                   your sample and field-recording library
~/Library/Application Support/BIOME/     settings.json (this computer's audio device), presets
```

Samples, presets, recordings and settings are outside the release folders, so deploys,
switches and rollbacks never touch them. The mini's own settings (for example which
audio device it uses) live in its `settings.json`, not in the code.

## Testing a milestone on the mini

1. **MacBook**, in the BIOME folder: `deploy/macmini/macmini.sh deploy`
   This fetches the latest milestone build from GitHub (the branch in
   `deploy/macmini/deploy.env`), copies it to the mini, prepares it, makes it current
   and restarts BIOME if it was running.
2. `deploy/macmini/macmini.sh start` if BIOME is not running yet.
3. **On the mini** (sitting at it, or through Screen Sharing): follow the milestone's
   section in TESTING.md. Where it says `./update_mac.sh` and `./run_mac.sh`, step 1
   replaces both.
4. If something is wrong: `macmini.sh logs`, `macmini.sh diag`, and `macmini.sh
   rollback` to go back. `macmini.sh use stable` returns to the last approved build.
5. When Roy approves a milestone: `macmini.sh mark-stable`.

Claude can run step 1 and the automated tests (`macmini.sh test`, `test --scsynth`)
itself, then hand over for listening and playing.

## Everyday commands (MacBook)

All of them are `deploy/macmini/macmini.sh <command>`, from the BIOME folder.

| Command | Does |
|---------|------|
| `deploy [branch or commit]` | Copies that commit (default: the latest milestone build, fetched from GitHub; `HEAD` for this checkout's last commit) to a new release folder, prepares its Python environment, makes it current. If BIOME was playing it is stopped and restarted on the new release |
| `start [options]` | Starts BIOME in a Terminal window on the mini's screen. Options go to `run_mac.sh`, for example `start --fullscreen` |
| `stop` / `restart` | Asks BIOME to quit (it fades out and resets the controllers). `stop --force` ends it if it hangs |
| `status` | Which releases are current, stable and previous; whether BIOME runs, with its CPU and memory |
| `logs [lines]` | The end of the latest BIOME log |
| `perf [seconds]` | BIOME's and the audio server's CPU and memory every 5 seconds |
| `diag` | Everything useful for a problem report: macOS, load, power, audio and USB devices, `biome --check`, crash reports, the log |
| `list` | All releases on the mini |
| `rollback` | Back to the previous release |
| `use stable` / `use <part of a name>` | Switch to the stable release, or any release |
| `mark-stable` | Remember the current release as known good |
| `test` | BIOME's tests without sound |
| `test --scsynth` | The tests with the real audio server, on the mini's desktop (quiet sound) |
| `soak 60 --window --autonomous` | The hour-long soak test, on the mini's desktop |
| `audio-device [name]` | Lists the audio devices macOS sees, or saves one for BIOME in the mini's `settings.json` (not for the UMC22: see below) |
| `push-samples` | Copies the MacBook's `~/Music/BIOME Samples` to the mini, adding new files only (never deletes or overwrites) |
| `setup` | Installs or checks SuperCollider, Python and the power setting (asks for the mini's password) |
| `ssh` | A shell on the mini |

**Stable and experimental:** deploy anything to try it; when a release has been played
and approved, `mark-stable`. `use stable` always gets back to it.

### Why BIOME is started through a Terminal window on the mini

A program started straight from an SSH connection runs outside the mini's desktop
session, and macOS then refuses it audio and the screen (the same reason audio started
remotely did not start on the MacBook). `start` therefore opens
`~/BIOME/bin/start.command` with `open`, which runs it in a Terminal window on the mini's
screen, exactly as if it had been double-clicked there. So **someone must be logged in
on the mini's screen**; Screen Sharing shows it. Tests that need audio work the same way
(`task.command`).

The first time BIOME uses the audio input, macOS asks on the mini's screen whether
Terminal may use the microphone: click **OK** (via Screen Sharing).

## Visualiser (experiment, 0.10.41a1)
An optional picture for the HDMI screen, separate from BIOME (ARCHITECTURE.md AD-55). BIOME must be running with the phone page on. From the System page or the iPad page: tap Show visuals / Stop visuals (0.10.41a1). Or from the MacBook: `macmini.sh visuals [--fullscreen] [--screen N]` opens it on the mini's screen, `macmini.sh visuals-stop` ends it (also Esc or Q in the picture). It reads the access code from BIOME's settings on the mini. It quits itself if BIOME's DSP stays above 60% for 5 s. Not auto-started. Log: ~/BIOME/logs/visuals.log.

## Audio devices on the mini (measured 2026-12-03)

**Do not use HDMI audio.** The mini's default output is the monitor's HDMI audio. With it,
`scsynth` 3.14.1 starts and says "server ready" but never answers BIOME, because its
audio clock does not run on that device; BIOME then reports "The audio server did not
respond in time". Measured on the mini with scsynth started by hand:

| Device | Inputs asked | Result |
|--------|--------------|--------|
| HDMI (macOS default) | 2 or 0 | Starts, never answers |
| Built-in Output | 0 | Works (44.1 kHz) |
| Built-in Output | 2 | Stops at once: the built-in input does not exist while nothing is plugged into the line-in socket |

| USB Audio CODEC (UMC22) named with `-H` | 2 | Stops at once: macOS shows the UMC22 as two devices with the same name (`USB Audio CODEC `, with a trailing space), and scsynth takes the output half for both |

Input and output must run at the **same sample rate** (set both to 48 kHz in Audio MIDI
Setup). The built-in pair works too, once something is plugged into the line-in socket
(then "Built-in Input" appears).

BIOME needs two inputs (its input stage reads hardware inputs 1-2), so the mini plays
through the **Behringer UMC22**, as the MacBook does, and the same way: as the Mac's
**default input and output** (System Preferences > Sound, both set to USB Audio CODEC;
Audio MIDI Setup at 48 kHz). BIOME's `audio.device` setting stays empty on the mini.
`macmini.sh audio-device` lists what the mini sees. Setting `input_channels` to 0 to
use the built-in output is not safe: BIOME's input stage would then read its own mix
bus.

**Changing the output while BIOME plays does nothing until BIOME restarts.** The audio
server opens the macOS default devices when it starts and keeps them (SuperCollider does
not follow later changes). After plugging in headphones, choosing another output in
System Preferences > Sound or connecting the UMC22: `macmini.sh restart`. On the mini
the headphone socket and the internal speaker are one device ("Built-in Output") with two
sources; macOS switches the source when headphones go in.

## Test status on the mini

| Test | Result |
|------|--------|
| BIOME's automated tests without sound (0.3.3): 246 run, all pass (14 skipped, needing the audio server) | Tested on the mini 2026-12-03 |
| `biome --check` (0.3.0 and 0.3.3): Python, SuperCollider, PySide6 6.9.3, MIDI and OSC libraries, sound definitions all OK | Tested on the mini |
| Tests with the real audio server on the HDMI output: 11 fail, the server never answers (see above) | Tested on the mini |
| Tests with the real audio server on the UMC22 (default input and output, 48 kHz): 246 run, all pass, in 71 s | Tested on the mini 2026-12-03 (quiet sound; nobody listened) |
| Built-in output (44.1 kHz) with the UMC22 input (48 kHz): scsynth refuses to start ("Input sample rate is 48000, but output is 44100"); 11 tests fail | Tested on the mini 2026-12-03 |
| Built-in line-in (Roy's FM1 plugged in) and built-in output (internal speaker), both 48 kHz in Audio MIDI Setup: 246 run, all pass | Tested on the mini 2026-12-03 |
| 5-minute autonomous soak with the window (`soak 5 --window --autonomous`): PASSED. Audio load 3-5% average, worst peak 43%; 1 late message; worst control-loop pass 132 ms (at start-up, then 2-7 ms); up to 12 organisms and 16 synths; BIOME about 81 MB, scsynth 28 MB; whole computer about 37% busy with Screen Sharing on | Tested on the mini 2026-12-03 |
| BIOME playing on the mini's built-in line-in (FM1) and internal speaker, both 48 kHz: "working well from the mini even without the soundcard" | Roy, 2026-12-03 (first impression; full checklist to follow) |
| FM1 note into the line-in, measured by BIOME's input stage: both channels, peak about -31 dB with macOS input volume at 50% | Tested on the mini 2026-12-03 |
| 0.3.4 (SL-D) without sound: 262 run, 1 fails: `test_files_already_in_the_library_are_not_copied_again`. On macOS the temporary folder is reached through a link (`/var` is `/private/var`), so the importer's "already in the library" check compares a resolved path with an unresolved one. Reported to the stages thread | Tested on the mini 2026-12-03 |
| Hearing it, controllers and LEDs on the mini, window feel, latency, the hour-long soak, endurance | **Needs Roy** (TESTING.md Stage 2 checklist, part B, on the mini) |

`biome --check` on the mini says "the window needs macOS 14 or later" even though the
window works with 6.9.3: the check only looks at the macOS version. Harmless; to be
corrected in BIOME's own code later, not here.

## First-time setup (already done 2026-12-03)

1. **MacBook:** SSH key `~/.ssh/id_ed25519_biome_mini` (dedicated, made for the mini,
   no existing key touched) and the alias `biome-mini` in `~/.ssh/config`. The key was
   copied to the mini once with `ssh-copy-id -i ~/.ssh/id_ed25519_biome_mini.pub
   biome-mini` (asks for the mini's password). The mini's host key was checked against
   the one saved earlier (ED25519 `SHA256:4BNefiO0S8EjtPdz98q03R3SmYf0MMmKtdl1bdlTOb4`).
2. **MacBook:** `deploy/macmini/macmini.sh setup`.
3. **MacBook:** `deploy/macmini/macmini.sh deploy <branch>`.

To set up a replacement mini: enable Remote Login and Screen Sharing, repeat 1-3.
No password or private key is stored in this repository or in the scripts.

## Start at login (optional, off by default; 0.10.16a1, not yet tried on the mini)

`macmini.sh autostart on` installs a login agent that runs the gig watch (so BIOME starts and is kept running); `autostart off` removes it; `autostart status` shows it. Pause one boot with `touch ~/BIOME/run/no-autostart`. Still needed by hand: Energy Saver "Start up automatically after a power failure", Automatic login (Users & Groups), Wi-Fi order (home first, hotspot second). See /mnt/project-files/gig/auto-start-proposal.md.

## Not done yet (on purpose)

No automatic start at login and no kiosk mode (a crash restart now exists only as the Terminal `macmini.sh watch`, 0.10.13a1, which you start and stop yourself): these wait until
MYCELIUM has been played and approved on the mini (Roy, 2026-12-03). When they come,
they belong in `deploy/macmini/` too (a launchd agent in the desktop session), not in
BIOME's core.

## Opportunities for shared infrastructure (for later, not built)

- One audio and MIDI device profile per computer in `settings.json`, already the case
  for the audio device; controller choice and LED brightness could follow.
- The sample library is already shared by every instrument (`~/Music/BIOME Samples`);
  field recordings can live there as a category.
- The release and rollback scheme works for any instrument, since a release is the
  whole of BIOME.
- The same deploy scripts can later target the Raspberry Pi with a Linux `bin/`.

## Change record

| Date | Change |
|------|--------|
| 2026-12-03 | Mini becomes the test computer for every milestone (Roy); 0.3.4 deployed; Roy's six test sounds copied with `push-samples`; `~/Desktop/BIOME import test` made for the SL-D import test |
| 2026-12-03 | Mini's default sound input and output set to the UMC22 (Roy); Terminal allowed to use the microphone (Roy) |
| 2026-12-03 | SSH key access and `biome-mini` alias; audit; SuperCollider 3.14.1, Python 3.12.10, sleep off; deploy scripts |
