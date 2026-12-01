"""Interactive audio engine check for milestone 0B (`./run_mac.sh audio`).

Starts BIOME's audio server, then accepts simple typed commands to play and shape the
Stage 0 test voice. Quitting (or Ctrl-C) fades out and stops the server.
"""

import math
import shlex
import signal

from .config import find_scsynth
from .engine.engine import TEST_VOICE_RANGES, AudioEngine
from .engine.server import ScsynthServer, ServerError

HELP = """Commands:
  on / off              start or release the test voice
  freq <Hz>             pitch            (20 to 2000)
  cutoff <Hz>           filter cutoff    (40 to 12000)
  rq <0.05-1>           filter width (lower = more resonant)
  amp <0-0.5>           voice level
  mod <rate Hz> <depth> slow filter movement (rate 0.01-10, depth 0-3 octaves)
  vol <dB>              master volume    (-60 to 0)
  mute / unmute         emergency mute
  levels                show input and output peak levels
  status                show engine state
  log                   show the audio server's start-up messages (device names)
  help                  show this list
  quit                  fade out and stop"""


def bar(level: float, width: int = 30) -> str:
    filled = int(max(0.0, min(1.0, level)) * width)
    db = 20 * math.log10(level) if level > 1e-6 else float("-inf")
    return f"[{'#' * filled}{'.' * (width - filled)}] {db:6.1f} dB"


def handle(engine: AudioEngine, words: list[str]) -> bool:
    """Run one command. Returns False when the user asked to quit."""
    cmd, args = words[0].lower(), words[1:]
    if cmd in ("quit", "exit", "q"):
        return False
    if cmd == "help":
        print(HELP)
    elif cmd == "on":
        print("Voice on (fades in over 2 s)." if engine.voice_on() else "Voice is already on.")
    elif cmd == "off":
        print("Voice released (fades out over 3 s)." if engine.voice_off() else "Voice is already off.")
    elif cmd in TEST_VOICE_RANGES and len(args) == 1:
        print(f"{cmd} = {engine.set_voice(cmd, float(args[0])):g}")
    elif cmd == "mod" and len(args) == 2:
        rate = engine.set_voice("mod_rate", float(args[0]))
        depth = engine.set_voice("mod_depth", float(args[1]))
        print(f"modulation rate = {rate:g} Hz, depth = {depth:g} octaves")
    elif cmd == "vol" and len(args) == 1:
        print(f"master volume = {engine.set_master_db(float(args[0])):g} dB")
    elif cmd == "mute":
        engine.set_mute(True)
        print("MUTED")
    elif cmd == "unmute":
        engine.set_mute(False)
        print("Unmuted")
    elif cmd == "levels":
        for i, level in enumerate(engine.input_levels):
            print(f"  input {i + 1}  {bar(level)}")
        for i, level in enumerate(engine.output_levels):
            print(f"  output {'LR'[i]} {bar(level)}")
    elif cmd == "status":
        voice = "on" if engine.voice_node is not None else "off"
        print(f"  server running: {engine.server.running}, voice: {voice}, "
              f"master: {engine.master_db:g} dB, muted: {engine.muted}")
        print("  voice settings: " + ", ".join(f"{k}={v:g}" for k, v in engine.voice_params.items()))
        if engine.failures:
            print("  server errors: " + "; ".join(engine.failures[-3:]))
    elif cmd == "log":
        print(engine.server.recent_output(lines=60))
    else:
        print("Not understood. Type 'help' for the list of commands.")
    return True


def _interrupt(_signum, _frame):
    raise KeyboardInterrupt


def run(config: dict, device: str | None = None) -> int:
    # Closing the Terminal window or a kill request still fades out and stops scsynth.
    signal.signal(signal.SIGTERM, _interrupt)
    signal.signal(signal.SIGHUP, _interrupt)
    scsynth = find_scsynth(config)
    if scsynth is None:
        print("SuperCollider was not found. Install SuperCollider.app into /Applications.")
        return 1
    server = ScsynthServer(scsynth, config, device)
    engine = AudioEngine(server, config)
    chosen = device or config["audio"]["device"] or "the system default audio devices"
    print(f"Starting the audio server ({scsynth}) using {chosen}...")
    try:
        engine.start()
    except (ServerError, RuntimeError) as exc:
        print(f"Audio did not start.\n{exc}")
        server.stop()
        return 1
    target, rate = config["audio"]["sample_rate"], server.sample_rate
    if rate:
        print(f"Sample rate: {rate:.0f} Hz")
        if abs(rate - target) > 50:
            print(f"  Note: BIOME is designed for {target} Hz. The test tone works at this rate, but "
                  f"please set your interface to {target} Hz in Audio MIDI Setup.")
    print(f"Audio running at master volume {engine.master_db:g} dB. Start with low monitor volume.")
    print(HELP)
    try:
        while True:
            if not server.running:
                print("The audio server stopped unexpectedly.\n" + server.recent_output())
                return 1
            try:
                line = input("biome> ").strip()
            except EOFError:
                break
            if not line:
                continue
            try:
                if not handle(engine, shlex.split(line)):
                    break
            except ValueError:
                print("Please give a number, for example: freq 220")
    except KeyboardInterrupt:
        print()
    finally:
        print("Fading out and stopping the audio server...")
        engine.stop()
        print("Stopped.")
    return 0
