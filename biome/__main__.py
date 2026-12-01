"""BIOME entry point.

Milestone 0A has no instrument yet. `python -m biome --check` reports whether this
computer is ready for milestone 0B.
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

    print("Ready for milestone 0B." if ok else "Not ready yet: see the items above.")
    return 0 if ok else 1


def main() -> int:
    parser = argparse.ArgumentParser(prog="biome", description="BIOME instrument")
    parser.add_argument("--check", action="store_true", help="check this computer's setup")
    parser.add_argument("--version", action="version", version=f"BIOME {__version__}")
    args = parser.parse_args()
    if args.check:
        return check()
    print(f"BIOME {__version__}: milestone 0A foundation. There is no instrument to run yet.")
    print("Run with --check to verify your setup for milestone 0B.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
