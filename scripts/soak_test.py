"""Developer soak test (0F): BIOME's control thread and real audio server under steady,
simulated playing for a number of minutes.

    .venv/bin/python scripts/soak_test.py --minutes 30 [--window]

Simulated Launchpad and Launch Control messages arrive from a separate thread, as real
MIDI does, and press pads, apply pressure, turn encoders, move faders, toggle mute and
(since 1B) now and then switch instrument with the Launchpad selector, mostly back to the
test voice. Since 1E the "screen" also acts every few seconds, as the window would:
recalling presets, default settings, input gain, the hold-to-play note and switching
instrument from the home screen.
Every 30 seconds it prints the audio load, late messages, control-loop delay, memory
and the number of synths in the server. At the end it releases everything and checks
that no synths are left over and the server reported no errors.

Plays sound at a low level (master -30 dB): turn monitoring down. Real controllers are
not used, so it can run while they are unplugged.
"""

import argparse
import random
import resource
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import mido  # noqa: E402

from biome.config import load_config  # noqa: E402
from biome.core.control import ControlThread  # noqa: E402
from biome.hal.controllers import load_profiles  # noqa: E402
from biome.hal.midi import MidiManager  # noqa: E402

LPP = "Launchpad Pro MK3 LPProMK3 MIDI"
LCX_IN, LCX_OUT = "LCXL3 9 DAW Out", "LCXL3 9 DAW In"


class Port:
    def __init__(self, callback=None):
        self.callback = callback
        self.sent = 0

    def send(self, msg):
        self.sent += 1

    def close(self):
        self.callback = None


class SimulatedBackend:
    def __init__(self):
        self.inputs = {}

    def input_names(self):
        return [LPP, LCX_IN]

    def output_names(self):
        return [LPP, LCX_OUT]

    def open_input(self, name, callback):
        self.inputs[name] = Port(callback)
        return self.inputs[name]

    def open_output(self, name):
        return Port()


def player(backend, stop, rng):
    held = []
    while not stop.is_set():
        lpp, lcx = backend.inputs.get(LPP), backend.inputs.get(LCX_IN)
        if not (lpp and lpp.callback and lcx and lcx.callback):
            time.sleep(0.1)
            continue
        r = rng.random()
        if r < 0.25 or not held:
            note = 11 + 10 * rng.randrange(8) + rng.randrange(8)
            lpp.callback(mido.Message("note_on", note=note, velocity=rng.randrange(1, 128)))
            held.append(note)
        elif r < 0.45:
            note = held.pop(rng.randrange(len(held)))
            lpp.callback(mido.Message("note_on", note=note, velocity=0))
        elif r < 0.75:
            lpp.callback(mido.Message("polytouch", note=rng.choice(held), value=rng.randrange(128)))
        elif r < 0.9:
            cc = 77 + rng.randrange(8)                      # relative top-row encoders
            lcx.callback(mido.Message("control_change", channel=15, control=cc,
                                      value=64 + rng.choice((-3, -1, 1, 3))))
        elif r < 0.993:
            lcx.callback(mido.Message("control_change", channel=15, control=5,   # fader 1
                                      value=rng.randrange(128)))
        elif r < 0.996:
            for value in (127, 0):                           # mute button press and release
                lcx.callback(mido.Message("control_change", channel=0, control=52, value=value))
        else:                                                # selector (top_1, CC 91), then
            for note in held:                                # a top-row pad
                lpp.callback(mido.Message("note_on", note=note, velocity=0))
            held.clear()
            lpp.callback(mido.Message("control_change", control=91, value=127))
            lpp.callback(mido.Message("control_change", control=91, value=0))
            x = 0 if rng.random() < 0.6 else rng.randrange(6)
            lpp.callback(mido.Message("note_on", note=81 + x, velocity=100))
            lpp.callback(mido.Message("note_on", note=81 + x, velocity=0))
        while len(held) > 10:
            lpp.callback(mido.Message("note_on", note=held.pop(0), velocity=0))
        time.sleep(rng.uniform(0.005, 0.05))
    for note in held:
        backend.inputs[LPP].callback(mido.Message("note_on", note=note, velocity=0))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=float, default=5)
    ap.add_argument("--window", action="store_true", help="also run the window (offscreen is fine)")
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()

    config = load_config()
    config["audio"]["initial_master_db"] = -30.0
    backend = SimulatedBackend()
    control = ControlThread(config, midi=MidiManager(backend=backend, profiles=load_profiles()))
    control.start()
    while control.snapshot().audio == "starting":
        time.sleep(0.05)
    if control.snapshot().audio != "running":
        print("Audio did not start:", control.snapshot().audio_detail)
        control.stop()
        return 1

    stop = threading.Event()
    threading.Thread(target=player, args=(backend, stop, random.Random(args.seed)), daemon=True).start()

    app = window = None
    if args.window:
        from PySide6.QtWidgets import QApplication
        from biome.ui.window import MainWindow
        app = QApplication([])
        window = MainWindow(control)
        window.show()

    screen_rng = random.Random(args.seed + 1000)
    factory = [p.name for p in control.presets.list("test_voice") if p.kind == "factory"]
    next_screen = time.monotonic() + 3
    screen_actions = 0

    def screen_action():
        r = screen_rng.random()
        if r < 0.45:
            control.command("preset_recall", screen_rng.choice(factory), "factory")
        elif r < 0.55:
            control.command("preset_defaults")
        elif r < 0.7:
            control.command("set", "input.gain", screen_rng.uniform(-12, 12))
        elif r < 0.85:
            control.command("screen_note", True)
            control.command("screen_note", False)
        elif r < 0.95:
            control.command("select_instrument", screen_rng.choice(["mycelium", "prism"]))
        else:
            control.command("select_instrument", "test_voice")

    end = time.monotonic() + args.minutes * 60
    next_report = 0.0
    worst_loop = worst_peak = 0.0
    print(" min   DSP avg/peak  late  loop ms  voices  synths  RSS MB  errors  instrument")
    while time.monotonic() < end:
        if app:
            app.processEvents()
        s = control.snapshot()
        worst_loop, worst_peak = max(worst_loop, s.loop_ms), max(worst_peak, s.dsp_peak)
        if time.monotonic() >= next_report:
            next_report = time.monotonic() + 30
            rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            rss_mb = rss / (1024 * 1024) if sys.platform == "darwin" else rss / 1024
            synths = control.engine.synth_count if control.engine else -1
            elapsed = args.minutes - (end - time.monotonic()) / 60
            print(f"{elapsed:4.1f}  {s.dsp_avg:5.1f}/{s.dsp_peak:5.1f}  {s.late_messages:4d}  "
                  f"{s.loop_ms:7.1f}  {s.voices:6d}  {synths:6d}  {rss_mb:6.1f}  {s.internal_errors:6d}  "
                  f"{s.instrument}",
                  flush=True)
        if s.audio != "running":
            print("Audio state changed to", s.audio, s.audio_detail)
        if time.monotonic() >= next_screen:
            next_screen = time.monotonic() + screen_rng.uniform(2, 6)
            screen_action()
            screen_actions += 1
            if s.instrument_id != "test_voice" and screen_rng.random() < 0.5:
                control.command("select_instrument", "test_voice")
        time.sleep(0.02)

    stop.set()
    time.sleep(0.3)
    control.command("select_instrument", "test_voice")
    control.command("mute", False)
    control.command("all_off")
    time.sleep(8 + 2.5)              # the longest possible release (8 s), then a fresh count
    engine = control.engine
    synths = engine.synth_count if engine else -1
    failures = list(engine.failures) if engine else ["no engine"]
    s = control.snapshot()
    if window:
        window.close()
    control.stop()
    print(f"\nScreen actions: {screen_actions}.")
    print(f"Worst control-loop pass {worst_loop:.1f} ms, worst DSP peak {worst_peak:.1f}%, "
          f"late messages {s.late_messages}, internal errors {s.internal_errors}.")
    # Every played synth must have freed itself: only the output group's own synths
    # remain (shared effects, input stage and master since 2E, so 3 is the clean figure).
    ok = synths == 3 and not failures and s.internal_errors == 0
    print(f"Synths left: {synths} (expected 3: effects, input stage and master). Server errors: {failures or 'none'}.")
    print("SOAK TEST PASSED" if ok else "SOAK TEST FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
