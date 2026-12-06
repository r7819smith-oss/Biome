"""BIOME entry point.

  python -m biome                    BIOME's window (milestone 0E)
  python -m biome play               controllers play the test voice, no window (0D)
  python -m biome --check            check this computer's setup
  python -m biome audio [--device X]  interactive audio engine check (milestone 0B)
  python -m biome --save-device X     remember an audio device
  python -m biome --github-key        save the read-only GitHub key for updates (UPD-A)
  python -m biome midi [--all]        MIDI monitor (milestone 0C)
  python -m biome --no-update         no update check or buttons this time (AD-51)
  python -m biome --gig-mode on|off   remember: no update check or buttons (AD-51)
"""

import argparse
import sys

from . import __version__
from .config import find_scsynth, load_config


def check() -> int:
    ok = True
    print(f"BIOME {__version__}: environment check")

    py = sys.version_info
    py_ok = (py.major, py.minor) == (3, 12)
    ok &= py_ok
    print(f"  Python {py.major}.{py.minor}.{py.micro}: {'OK' if py_ok else 'needs Python 3.12'}")

    import platform
    mac = platform.mac_ver()[0]
    if mac:
        major = int(mac.split(".")[0])
        note = "OK" if major >= 14 else "the window needs macOS 14 or later; sound, MIDI and play work"
        print(f"  macOS {mac} ({platform.machine()}): {note}")

    try:
        config = load_config()
        print(f"  Configuration: OK (platform '{config['platform']}')")
    except (OSError, ValueError) as exc:
        print(f"  Configuration: FAILED ({exc})")
        return 1

    scsynth = find_scsynth(config)
    if scsynth:
        print(f"  SuperCollider scsynth: found at {scsynth}")
    else:
        ok = False
        print("  SuperCollider scsynth: NOT FOUND (needed from milestone 0B)")
        for path in config["engine"]["scsynth_paths"]:
            print(f"    looked in {path}")

    try:
        import pythonosc  # noqa: F401
        print("  python-osc: OK")
    except ImportError:
        ok = False
        print("  python-osc: MISSING (run ./setup_mac.sh)")

    try:
        import PySide6  # noqa: F401
        print(f"  PySide6 (window): OK ({PySide6.__version__})")
    except ImportError:
        print("  PySide6 (window): not installed; the window will not open "
              "(sound, MIDI and play still work)")

    for module, label in (("mido", "mido"), ("rtmidi", "python-rtmidi")):
        try:
            __import__(module)
            print(f"  {label}: OK")
        except ImportError:
            ok = False
            print(f"  {label}: MISSING (run ./setup_mac.sh)")

    from .engine.engine import SYNTHDEF_DIR
    missing = [p.name for p in SYNTHDEF_DIR.glob("*.scd") if not p.with_suffix(".scsyndef").exists()]
    if missing:
        ok = False
        print(f"  Sound definitions: missing compiled files for {', '.join(missing)}")
    else:
        print("  Sound definitions: OK")

    print("Ready for the audio and MIDI checks." if ok else "Not ready yet: see the items above.")
    return 0 if ok else 1


def main() -> int:
    parser = argparse.ArgumentParser(prog="biome", description="BIOME instrument")
    parser.add_argument("command", nargs="?", choices=["gui", "audio", "midi", "play"],
                        help="gui (default): BIOME's window; audio: audio engine check; midi: MIDI monitor; "
                             "play: play the test voice from the controllers without the window")
    parser.add_argument("--check", action="store_true", help="check this computer's setup")
    parser.add_argument("--device", help="audio device name for this run (default: the system default devices)")
    parser.add_argument("--save-device", metavar="NAME",
                        help="remember an audio device for future runs ('default' to forget it)")
    parser.add_argument("--github-key", action="store_true",
                        help="save the read-only GitHub key used for updates (asks for it)")
    parser.add_argument("--all", action="store_true", help="midi: also show other MIDI devices")
    parser.add_argument("--debug", action="store_true",
                        help="midi: listen on every port, to find where messages arrive")
    parser.add_argument("--no-raw", action="store_true", help="midi: hide raw MIDI bytes")
    parser.add_argument("--quiet-pressure", action="store_true", help="midi: hide pad pressure")
    parser.add_argument("--show-clock", action="store_true",
                        help="midi: also show MIDI clock, transport and active sensing")
    parser.add_argument("--fullscreen", action="store_true", help="gui: start fullscreen")
    parser.add_argument("--no-update", action="store_true",
                        help="no update check at start and no update buttons, this time only "
                             "(for gigs and a launcher)")
    parser.add_argument("--gig-mode", choices=["on", "off"],
                        help="remember gig mode: on turns off the update check and buttons")
    parser.add_argument("--version", action="version", version=f"BIOME {__version__}")
    args = parser.parse_args()
    if args.save_device:
        from .config import save_user_settings
        device = None if args.save_device.lower() == "default" else args.save_device
        path = save_user_settings({"audio": {"device": device}})
        print(f"Saved audio device {device or '(system default)'} in {path}")
        return 0
    if args.gig_mode:
        from .config import save_user_settings
        path = save_user_settings({"updates": {"enabled": args.gig_mode == "off"}})
        print(f"Gig mode {args.gig_mode}: updates {'off' if args.gig_mode == 'on' else 'on'} "
              f"(saved in {path}).")
        return 0
    if args.check:
        return check()
    if args.github_key:
        from .config import detect_platform, user_settings_path
        from .hal.updates import save_key_interactive
        return save_key_interactive(load_config(), user_settings_path(detect_platform()))
    from .config import detect_platform, user_settings_path
    from .instance import AlreadyRunning, InstanceLock, lock_path
    try:
        lock = InstanceLock(lock_path(user_settings_path(detect_platform()))).acquire()
    except AlreadyRunning as exc:
        print(exc)
        return 1
    except OSError as exc:
        print(f"Could not create BIOME's lock file ({exc}); continuing without it.")
        lock = None
    try:
        return _run_command(args)
    finally:
        if lock:
            lock.release()


def _run_command(args) -> int:
    if args.command == "midi":
        from .midi_monitor import run as run_midi
        return run_midi(show_all=args.all, show_raw=not args.no_raw,
                        quiet_pressure=args.quiet_pressure, debug=args.debug,
                        show_clock=args.show_clock)
    try:
        config = load_config()
    except (OSError, ValueError) as exc:
        print(exc)
        return 1
    if args.command == "audio":
        from .audio_check import run
        return run(config, args.device)
    if args.no_update:
        config.setdefault("updates", {})["enabled"] = False
    from .runtime import open_log
    log = open_log(config)                      # AD-51: BIOME's own log and crash trace
    try:
        if not config.get("updates", {}).get("enabled", True):
            print("Updates are off (gig mode or --no-update).", flush=True)
        if args.command == "play":
            from .play import run
            return run(config, args.device)
        from .gui import run as run_gui
        return run_gui(config, args.device, fullscreen=True if args.fullscreen else None)
    finally:
        log.close()


if __name__ == "__main__":
    sys.exit(main())
