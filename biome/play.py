"""Play the Stage 0 test voice from the controllers (milestone 0D, `./run_mac.sh play`).

The same control thread as the window (biome/core/control.py) runs the audio server,
controllers and play session; this command only prints what happens. Ctrl-C releases
every voice, fades out, stops the server and returns the controllers to normal.
"""

import signal
import time

from .core.control import ControlThread


def _interrupt(_signum, _frame):
    raise KeyboardInterrupt


def describe_mapping(mapping: dict, params) -> str:
    lines = ["Controls:"]
    pads = mapping["pads"]
    lines.append(f"  Launchpad pads: play notes (bottom-left = MIDI note {pads['base_note']}, "
                 f"+{pads['column_step']} semitone per pad to the right, +{pads['row_step']} per row up). "
                 f"Velocity sets the level, pressure opens the filter. Up to {pads['max_voices']} at once.")
    for a in mapping["encoders"]["assign"]:
        lines.append(f"  {a['device']} encoder row {a['row']} strip {a['strip']}: {params[a['parameter']].name}")
    for a in mapping["faders"]["assign"]:
        lines.append(f"  {a['device']} fader {a['strip']}: {params[a['parameter']].name} (soft takeover)")
    for a in mapping["buttons"]["assign"]:
        where = a["control"].replace("_", " ") + (f" {a['strip']}" if "strip" in a else "")
        lines.append(f"  {a['device']} {where}: {a['action'].replace('_', ' ')}")
    return "\n".join(lines)


def run(config: dict, device: str | None = None) -> int:
    signal.signal(signal.SIGTERM, _interrupt)
    signal.signal(signal.SIGHUP, _interrupt)
    try:
        control = ControlThread(config, device, log=lambda text: print(text, flush=True))
    except (OSError, ValueError, KeyError) as exc:
        print(f"The controller mapping file could not be read ({exc}). "
              "See config/controllers/mappings/stage0.json.")
        return 1
    print("Starting the audio server...", flush=True)
    control.start()
    try:
        while control.snapshot().audio == "starting" and control.alive:
            time.sleep(0.05)
        snap = control.snapshot()
        if snap.audio != "running":
            print("Audio did not start; see the message above.")
            return 1
        if snap.sample_rate:
            print(f"Sample rate: {snap.sample_rate:.0f} Hz")
        print(f"Audio running at master volume {control.params.value('master.volume'):g} dB. "
              "Start with low monitor volume.")
        print(describe_mapping(control.mapping, control.params))
        print("Ctrl-C to quit.\n", flush=True)
        while control.alive:
            time.sleep(0.1)
    except KeyboardInterrupt:
        print()
    finally:
        print("Releasing voices, fading out and stopping...", flush=True)
        control.stop()
        print("Stopped. Controllers are back in their normal modes.")
    return 0
