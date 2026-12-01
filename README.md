# BIOME

A standalone experimental electronic musical instrument for ambient music,
electroacoustic composition, sound exploration and collective improvisation. It holds
five sound environments: MYCELIUM, SEDIMENT, ORBITAL, PRISM and RESONANCE.

BIOME is developed on macOS and will later run on a Raspberry Pi 5 with a Pisound and a
touchscreen. The Novation Launchpad X and Launch Control XL 3 are optional controllers.

**Status:** milestone 0A (repository and architecture). There is no instrument to play
yet. See [DEVELOPMENT.md](DEVELOPMENT.md).

## Install on a Mac

You need:

1. **Python 3.12** from [python.org](https://www.python.org/downloads/macos/): choose
   the latest 3.12.x "macOS 64-bit universal2 installer". Newer Python versions (3.13
   and later) will not work yet, because one MIDI library has no build for them.
2. **SuperCollider** (current stable release) from
   [supercollider.github.io](https://supercollider.github.io/downloads). Drag it into
   `Applications`.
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
./run_mac.sh            # start BIOME
./run_mac.sh --check    # check that Python and SuperCollider are found
```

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
