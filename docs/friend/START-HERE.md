# BIOME: test copy

BIOME is an experimental electronic instrument for ambient music. It has five sound
environments (MYCELIUM, SEDIMENT, ORBITAL, RESONANCE, PRISM), runs on a Mac and makes its
sound in SuperCollider. Thank you for testing it. This is an early test copy, not a
finished product, so things may be rough.

## What you need

| Need | Notes |
|------|-------|
| A Mac | macOS 14 or later for the BIOME window. On older macOS the sound still works, but there is no window (see "Older Macs" below). Windows and Linux are not supported. |
| Python 3.12 | From python.org, a "3.12.x macOS 64-bit universal2 installer". **Not** 3.13 or newer. |
| SuperCollider | From supercollider.github.io/downloads. Drag it into Applications and **open it once**, then quit it. |
| Headphones or speakers | Headphones are best for first tries. |
| Internet | Only during setup, to download libraries (about 150 MB). |

Optional: an audio interface, a Novation Launchpad Pro MK3 or X, a Launch Control XL 3, an
iPhone or iPad. **None of these is needed.** Without controllers you play with the mouse
or touch pad in the window.

## Install (about 10 minutes)

1. Unzip the folder somewhere simple, for example your home folder.
2. Open **Terminal** and go into the folder (type `cd `, drag the folder into the
   Terminal window, press Return).
3. Run:

```
bash setup_mac.sh
```

It makes a private Python environment in `.venv` and installs libraries there. It
installs nothing else on your Mac. At the end it prints a check list. If it says Python
3.12 was not found, install it and run the line again.

4. Check the set-up:

```
bash run_mac.sh --check
```

You should see Python, SuperCollider (`scsynth`) and the sound files marked as found.

## Start BIOME

```
bash run_mac.sh --no-update
```

(`--no-update` keeps BIOME from looking for updates online. It is only for the author's
own computer; you do not need it, but it is harmless.)

A window opens. Always run these commands from inside the BIOME folder. If macOS asks for
microphone access, you can say No unless you want to test line in.

Sound comes out of whatever is chosen in **System Settings > Sound**. BIOME starts at a
quiet volume. Turn your volume up gently. Quit by closing the window.

## A first five minutes (no controllers)

1. Tap the instrument name at the top and choose **MYCELIUM**.
2. In the field, click to plant a few organisms. Listen to them grow and sing.
3. Tap **Controls** to change bars by dragging left or right.
4. Try the other instruments the same way: SEDIMENT (works with sounds it hears and with
   the sample library), ORBITAL (drag to throw objects that make sound as they orbit),
   RESONANCE (percussive, with kits and patterns), PRISM (splits sound into bands).
5. **Presets** (right of the bars) saves and recalls settings. **System** (bottom right)
   has the audio settings and the other features below.

Samples: five short demo sounds come with BIOME. To add your own, drag sound files onto the
window, or put them in `Music/BIOME Samples`.

## Phone or iPad page (optional, no hardware needed)

1. In BIOME, open **System** and switch on the phone and iPad page. Choose an access
   code (4 to 8 digits).
2. On a phone or tablet on the **same Wi-Fi**, open Safari at
   `http://<your Mac's name>.local:8765` (the System page shows the exact address).
3. Type the code. You can then see and play most of BIOME from the screen.

## Visualiser (optional)

With the phone page switched on, the **System** page has a **Show visuals** button. It
opens a moving picture that reacts to the sound, full screen on a second screen if you
have one. Esc or Q closes it.

## Launchpad and Launch Control (optional)

If you have a Launchpad Pro MK3, Launchpad X or Launch Control XL 3, plug it in before
starting BIOME. Other controllers are not set up. To see what a controller sends, run
`bash run_mac.sh midi`.

## Useful checks

```
bash run_mac.sh --check
bash run_mac.sh audio
bash run_mac.sh midi
```

`audio` is an engine test with a tone (type `help`, `quit` to stop). `midi` lists every
button you touch.

## If something goes wrong

| Problem | Try |
|---------|-----|
| "Python 3.12 was not found" | Install Python 3.12.x from python.org, then run `bash setup_mac.sh` again. |
| "scsynth NOT FOUND" or macOS will not open it | Put SuperCollider.app in Applications and open it once from Finder. |
| No sound | Check System Settings > Sound output and the volume. In BIOME's System page look for a message. |
| "could not run at the requested sample rate" or crackling | Open Audio MIDI Setup (Applications > Utilities), choose your device, and set Format to 48,000 Hz. |
| No window opens | Your macOS is probably older than 14. See below. |
| "BIOME is already running" | Quit the other BIOME window first. |

### Older Macs (before macOS 14)

The window library will not install, but sound and controllers work: run
`bash run_mac.sh play`. It plays the test voice from a controller and prints what each
control does, so it only makes sense with a Launchpad or Launch Control.

## What to tell the author

- Your Mac model, macOS version and audio device.
- What you tried, what you heard, what surprised you.
- Anything that sounded harsh, stopped, or crackled.
- If BIOME fails to start, the text in Terminal. Logs are in `~/BIOME/logs` if that
  folder exists.

## About this copy

- Version: see the title bar or `python -m biome --version`.
- BIOME stores your settings and presets outside this folder, in
  `~/Library/Application Support/BIOME`. To remove everything, delete this folder and that
  one, and `~/Music/BIOME Samples` if you want.
- It does not send anything anywhere. The phone page only answers devices on your own
  Wi-Fi and asks for your code.
- `docs/manual/BIOME-Manual.pdf` explains the instruments (some pictures may be older
  than the current version). Player guides are in `docs/`.
- Please do not pass this copy on without asking the author.
