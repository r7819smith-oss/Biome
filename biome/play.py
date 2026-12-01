"""Play the Stage 0 test voice from the controllers (milestone 0D, `./run_mac.sh play`).

Starts the audio server and the MIDI controllers, then runs the control loop on this
thread (AD-3): poll for controllers, apply their events to the play session, update
LEDs. Ctrl-C releases every voice, fades out, stops the server and returns the
controllers to their normal modes.
"""

import signal
import time

from .config import find_scsynth
from .core.parameters import stage0_parameters
from .core.session import PlaySession, load_mapping
from .engine.engine import AudioEngine
from .engine.server import ScsynthServer, ServerError
from .hal.midi import MidiManager
from .midi_monitor import format_event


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
    scsynth = find_scsynth(config)
    if scsynth is None:
        print("SuperCollider was not found. Install SuperCollider.app into /Applications.")
        return 1
    try:
        mapping = load_mapping()
        params = stage0_parameters(config["audio"]["initial_master_db"])
    except (OSError, ValueError, KeyError) as exc:
        print(f"The controller mapping file could not be read ({exc}). "
              "See config/controllers/mappings/stage0.json.")
        return 1

    server = ScsynthServer(scsynth, config, device)
    engine = AudioEngine(server, config)
    print("Starting the audio server...")
    try:
        engine.start()
    except (ServerError, RuntimeError) as exc:
        print(f"Audio did not start.\n{exc}")
        server.stop()
        return 1
    if server.sample_rate:
        print(f"Sample rate: {server.sample_rate:.0f} Hz")
    print(f"Audio running at master volume {engine.master_db:g} dB. Start with low monitor volume.")

    def say(text):
        print(text, flush=True)

    midi = MidiManager(poll_interval=config["midi"]["poll_interval_s"])
    session = PlaySession(engine, midi, params, mapping,
                          led_max_rate_hz=config["midi"]["led_max_rate_hz"], log=say)
    print(describe_mapping(mapping, params))
    print("Ctrl-C to quit.\n", flush=True)
    try:
        midi.poll(force=True)
        while True:
            if not server.running:
                print("The audio server stopped unexpectedly.\n" + server.recent_output())
                return 1
            midi.poll()
            for event in midi.drain():
                if event.kind in ("connected", "disconnected") or event.control == "error":
                    say(format_event(event))
                session.handle(event)
            session.tick()
            time.sleep(0.002)
    except KeyboardInterrupt:
        print()
    finally:
        print("Releasing voices, fading out and stopping...")
        try:
            session.release_all()
        except Exception:
            pass
        midi.close()
        engine.stop()
        print("Stopped. Controllers are back in their normal modes.")
    return 0
