"""MIDI monitor for milestone 0C (`./run_mac.sh midi`).

Lists MIDI ports, connects the Launchpad X and Launch Control XL 3 when present, and
prints one line for every control you touch: what BIOME understood, plus the raw MIDI
bytes. Plug and unplug controllers while it runs. Ctrl-C returns both controllers to
their normal modes and quits.
"""

import signal
import time

from .hal.controllers import matches
from .hal.events import ControlEvent
from .hal.midi import MidiManager


def _interrupt(_signum, _frame):
    raise KeyboardInterrupt


def format_event(event: ControlEvent, show_raw: bool = True) -> str:
    if event.kind in ("connected", "disconnected"):
        detail = event.raw[0] if event.raw else ""
        return f"*** {event.device} {event.kind.upper()} ({detail})"
    if event.control == "error":
        return f"!!! {event.raw[0]}"
    raw = " ".join(f"{b:02X}" for b in event.raw) if event.raw else ""
    if event.kind == "unmapped":
        text = f"{event.device:<20} unrecognised: {event.control}"
    else:
        text = f"{event.device:<20} {_describe(event)}"
    return f"{text:<62} [{raw}]" if show_raw and raw else text


def _describe(e: ControlEvent) -> str:
    if e.control == "pad":
        where = f"pad x={e.x} y={e.y}"
        return {"press": f"{where} press, velocity {e.value:g}",
                "release": f"{where} release",
                "pressure": f"{where} pressure {e.value:g}"}[e.kind]
    if e.control == "encoder":
        rows = ("top", "middle", "bottom")
        where = f"encoder {rows[e.y] if e.y is not None and e.y < 3 else e.y} row, strip {e.x + 1}"
        if e.kind == "turn":
            return f"{where} turned {'+' if e.value > 0 else ''}{e.value:g}"
        return f"{where} at {e.value:g} (absolute)"
    if e.control == "fader":
        return f"fader {e.x + 1} at {e.value:g}"
    if e.control.startswith("button_"):
        return f"{e.control[7:]} button {e.x + 1} {e.kind}"
    if e.control == "programmer_mode":
        return ("Programmer mode confirmed" if e.value == 1
                else "reports it is NOT in Programmer mode")
    if e.control == "daw_mode":
        return "DAW mode confirmed" if e.value == 1 else "left DAW mode"
    if e.kind == "mode":
        return f"surface mode changed to {e.value:g}"
    if e.kind == "pressure":
        return f"channel pressure {e.value:g}"
    if e.kind in ("press", "release"):
        return f"button {e.control.replace('_', ' ')} {e.kind}"
    return f"{e.control} {e.kind}"


def run(show_all: bool = False, show_raw: bool = True, quiet_pressure: bool = False,
        debug: bool = False, show_clock: bool = False) -> int:
    signal.signal(signal.SIGTERM, _interrupt)
    signal.signal(signal.SIGHUP, _interrupt)
    manager = MidiManager(open_unknown=show_all, open_everything=debug,
                          log=lambda text: print(text, flush=True), show_realtime=show_clock)
    if debug:
        print("Debug: listening on every MIDI input, including each controller's other ports.")
    if not show_clock:
        print("MIDI clock and active sensing are hidden (show them with --show-clock).")
    inputs, outputs = manager.ports() or ([], [])
    if manager.error:
        print(manager.error)
        return 1
    print("MIDI inputs:  " + (", ".join(inputs) or "(none)"))
    print("MIDI outputs: " + (", ".join(outputs) or "(none)"))
    for profile in manager.profiles:
        if not profile.get("optional") and not any(matches(profile, name) for name in inputs):
            wanted = " or ".join(f"'{p}'" for p in profile["port_match"]["port"])
            print(f"Not found yet: {profile['name']} (looking for an input whose name contains "
                  f"{wanted}; see config/controllers/{profile['_file']})")
    print("Connecting...", flush=True)
    manager.poll(force=True)
    for event in manager.drain():
        print(format_event(event, show_raw), flush=True)
    if not manager.connections:
        print("No controllers connected yet.")
    print("Touch any control. Plug or unplug controllers at any time. Ctrl-C to quit.\n")
    try:
        while True:
            manager.poll()
            for event in manager.drain():
                if quiet_pressure and event.kind == "pressure":
                    continue
                print(format_event(event, show_raw), flush=True)
            time.sleep(0.01)
    except KeyboardInterrupt:
        print("\nReturning controllers to normal mode...")
    finally:
        manager.close()
        for event in manager.drain():
            if event.kind == "disconnected":
                print(format_event(event))
    return 0
