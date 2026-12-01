"""BIOME entry point.

  python -m biome --check            check this computer's setup
  python -m biome audio [--device X]  interactive audio engine check (milestone 0B)
  python -m biome --save-device X     remember an audio device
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

    from .engine.engine import SYNTHDEF_DIR
    missing = [p.name for p in SYNTHDEF_DIR.glob("*.scd") if not p.with_suffix(".scsyndef").exists()]
    if missing:
        ok = False
        print(f"  Sound definitions: missing compiled files for {', '.join(missing)}")
    else:
        print("  Sound definitions: OK")

    print("Ready for the audio check." if ok else "Not ready yet: see the items above.")
    return 0 if ok else 1


def main() -> int:
    parser = argparse.ArgumentParser(prog="biome", description="BIOME instrument")
    parser.add_argument("command", nargs="?", choices=["audio"], help="audio: audio engine check")
    parser.add_argument("--check", action="store_true", help="check this computer's setup")
    parser.add_argument("--device", help="audio device name for this run (default: the system default devices)")
    parser.add_argument("--save-device", metavar="NAME",
                        help="remember an audio device for future runs ('default' to forget it)")
    parser.add_argument("--version", action="version", version=f"BIOME {__version__}")
    args = parser.parse_args()
    if args.save_device:
        from .config import save_user_settings
        device = None if args.save_device.lower() == "default" else args.save_device
        path = save_user_settings({"audio": {"device": device}})
        print(f"Saved audio device {device or '(system default)'} in {path}")
        return 0
    if args.check:
        return check()
    if args.command == "audio":
        from .audio_check import run
        try:
            config = load_config()
        except (OSError, ValueError) as exc:
            print(exc)
            return 1
        return run(config, args.device)
    print(f"BIOME {__version__}: there is no instrument to play yet.")
    print("Try:  ./run_mac.sh audio   (audio engine check)")
    print("      ./run_mac.sh --check (setup check)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
