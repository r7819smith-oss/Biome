# BIOME

A standalone experimental electronic musical instrument for ambient music,
electroacoustic composition, sound exploration and collective improvisation. It holds
five sound environments: MYCELIUM, SEDIMENT, ORBITAL, PRISM and RESONANCE.

BIOME is developed on macOS. Its current deployment and listening-test computer is a Mac
mini (a Raspberry Pi 5 with a Pisound was an earlier plan; see HARDWARE.md for the comparison). A Novation Launchpad (Pro MK3, or X) and the Launch Control XL 3 are optional
controllers.

**Status (12 December 2026):** the shared framework, MYCELIUM (0.4.3), SEDIMENT (0.5.0), the background bed, ORBITAL (0.6.0), the performance stage (recording, scenes, iPad second player, 0.7.0) and RESONANCE (0.8.0, with 0.8.1 Rain) are approved by Roy on the Mac mini. PRISM is in progress on its own branch. The full history is in [CHANGELOG.md](CHANGELOG.md) and the current milestone in [DEVELOPMENT.md](DEVELOPMENT.md). A player's manual is in `docs/manual/`. BIOME opens a window with the
test voice (a simple tone the Launchpad plays and the Launch Control shapes) and
MYCELIUM, whose sounding organisms you plant, prune and watch spread. The Samples page lists the sounds in `~/Music/BIOME Samples` (subfolders become categories) and plays them; Record captures line in, and Import (or dragging files onto the window) copies sounds in. There is also an audio engine check and a MIDI monitor. See [DEVELOPMENT.md](DEVELOPMENT.md).

## Install on a Mac

You need:

1. **Python 3.12** from [python.org](https://www.python.org/downloads/macos/): choose
   the latest 3.12.x "macOS 64-bit universal2 installer". Newer Python versions (3.13
   and later) will not work yet, because one MIDI library has no build for them.
2. **SuperCollider** (current stable release) from
   [supercollider.github.io](https://supercollider.github.io/downloads). Drag it into
   `Applications`, then **open it once** by double-clicking, so macOS approves it, and
   quit it again. BIOME starts SuperCollider's audio server by itself.
   BIOME's window needs macOS 14 or later with the newest PySide6; the Mac mini (macOS 12) uses PySide6 6.9.3 instead. On older macOS, sound, MIDI and
   `./run_mac.sh play` still work.
3. **Git.** Type `git --version` in Terminal. If macOS offers to install the command line
   developer tools, accept.

Then, in Terminal:

```
git clone https://github.com/r7819smith-oss/Biome.git
cd Biome
./setup_mac.sh
```

`setup_mac.sh` creates a private Python environment in the `.venv` folder. It installs
nothing system-wide and is safe to run again.

## Launch

```
./run_mac.sh            # open BIOME's window (add --fullscreen for full screen)
./run_mac.sh --check    # check that Python, SuperCollider and the sound files are found
./run_mac.sh audio      # audio engine check: a test tone you control by typing commands
./run_mac.sh midi       # MIDI monitor: shows every pad, encoder, fader and button you touch
./run_mac.sh play       # the same sound and controllers, without the window
```

In the window, drag a bar left or right to change it (mouse or finger). Hold the play
button for a note, or play the Launchpad. `M` toggles mute, `F` toggles full screen,
`Esc` leaves full screen. Closing the window stops everything safely.

In `play`, the terminal lists which control does what. Assignments are in
`config/controllers/mappings/test_voice.json` (the test voice) and `global.json` (mute,
all off, master volume, presets, recording and navigation). Ctrl-C stops.

To choose an instrument, tap its name at the top of the window, or press Chord (or
Session = OK) above the Launchpad Pro's grid, move along the top pad row with ◄ ► and
press Session (OK), or press a lit pad. Note is Back. The Launchpad Pro's top row is
navigation in every instrument: ◄ ► move, Session = OK, Note = Back, Chord =
Instruments, Custom = Samples, Projects = Presets (NAV-A).

Presets: tap Presets (right of the bars) to recall, save, rename, duplicate or delete
the instrument's settings. Your presets are saved in
`~/Library/Application Support/BIOME/presets/` on the Mac, never in the repository.

The play screen shows the instrument's picture (for the test voice, the pads you hold);
tap Controls for the bars. System (bottom right) has input gain, dry monitoring (off
at first; use headphones, it can feed back with speakers), picture on/off and
diagnostics.

Always `cd ~/Biome` first in a new Terminal window.

In the audio check, type `help` for the commands and `quit` to stop. `Ctrl-C` also
stops safely. BIOME always fades out and shuts its audio server down when it exits.

### Choosing the audio device

By default BIOME uses the input and output chosen in **System Settings > Sound**. Set
both to your interface there, which is the simplest option. Otherwise:

```
./run_mac.sh audio --device "Device Name"   # use a device for this run only
./run_mac.sh --save-device "Device Name"    # remember it for future runs
./run_mac.sh --save-device default          # go back to the System Settings choice
```

Some interfaces, including the Behringer UMC22, appear as two devices with the same name
(one input, one output). For those, choose the interface in System Settings > Sound
rather than with `--device`. Type `log` in the audio check to see the device names
SuperCollider found. Saved settings
are kept in `~/Library/Application Support/BIOME/settings.json`, outside the BIOME folder,
so updates never change them.

### Audio safety

Every sound passes a protection stage before the outputs. It removes DC offset, applies
master volume, fades in at start, and limits output to -1 dBFS. The master volume starts
at -18 dB. `mute` silences the output within about 10 ms. BIOME does not pass the audio
input to the outputs, so a microphone cannot cause feedback.

## Update

```
./update_mac.sh
```

This fetches the latest version and refreshes dependencies. If you have changed any
BIOME files it stops without touching them.

## Troubleshooting

| Problem | What to do |
|---------|-----------|
| "Python 3.12 was not found" | Install Python 3.12 from python.org, then rerun `./setup_mac.sh` |
| "scsynth NOT FOUND" | Make sure `SuperCollider.app` is in `/Applications` |
| macOS says scsynth "cannot be opened" | Open SuperCollider.app once from Finder, then try again |
| "could not run at the requested sample rate" | Open **Audio MIDI Setup** (in Applications > Utilities), select the interface in the list (with the UMC22, select both "USB Audio CODEC" entries in turn), set **Format** to 48,000 Hz, and try again |
| "Audio did not start" | Read the scsynth messages it prints. Check the interface is connected and set to 48 kHz in **Audio MIDI Setup**, and close other apps using it exclusively |
| No sound | Type `status` and `levels`. If output shows a level, check the interface's output knob and System Settings > Sound |
| Input level stays at -inf | Allow microphone access for Terminal in **System Settings > Privacy & Security > Microphone**, then restart the check |
| A device name is not found | Type `log` to see the names SuperCollider uses, and copy one exactly |
| MIDI monitor shows no controller | Check the USB cables, then compare the port list it prints with the names in `config/controllers/*.json` |
| "python-rtmidi: MISSING" or "PySide6 (window): MISSING" | Run `./setup_mac.sh` again |
| "BIOME is already running" | Another BIOME is open (perhaps in another Terminal window). Quit it first |
| The window says "Audio restarting" | The audio server stopped; BIOME restarts it within a few seconds. If it keeps happening, report it with the Terminal text |
| The DSP figure turns amber or red | The computer is working hard: play fewer notes at once, or close other apps |
| The window says "Audio off" | Read the reason beside it and in Terminal; the controllers and window still work, without sound |
| A fader does nothing in `play` | Soft takeover: move it past the current value (the terminal says where) |
| A controller stays in an odd mode after a crash | Run `./run_mac.sh midi` and quit with Ctrl-C, or unplug and replug the controller |
| "settings file is damaged" | Delete `~/Library/Application Support/BIOME/settings.json` |
| "The existing .venv is not Python 3.12" | Delete the `.venv` folder and rerun `./setup_mac.sh` |
| "permission denied" running a script | Run `chmod +x *.sh` in the BIOME folder |
| Update refuses because of local changes | Run `git status` to see them, and ask before discarding anything |

## Documentation

| File | Contents |
|------|----------|
| [DESIGN_SPEC.md](DESIGN_SPEC.md) | Master design specification and agreed revisions |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Technical architecture and decisions |
| [DEVELOPMENT.md](DEVELOPMENT.md) | Current milestone, plan and known issues |
| [HARDWARE.md](HARDWARE.md) | Hardware and compatibility |
| [TESTING.md](TESTING.md) | Testing procedures |
| [CHANGELOG.md](CHANGELOG.md) | Changes between versions |
| [CLAUDE.md](CLAUDE.md) | Development rules for Claude |
