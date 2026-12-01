"""Load BIOME configuration: config/defaults.json overlaid by a platform file.

The platform is detected automatically (macOS or Raspberry Pi / Linux) and can be
forced with the BIOME_PLATFORM environment variable ("macos" or "raspberry_pi").
"""

import json
import os
import platform
from pathlib import Path

CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"

PLATFORM_FILES = {
    "macos": "macos.json",
    "raspberry_pi": "raspberry_pi.json",
}


def detect_platform() -> str:
    forced = os.environ.get("BIOME_PLATFORM")
    if forced:
        if forced not in PLATFORM_FILES:
            raise ValueError(
                f"BIOME_PLATFORM must be one of {sorted(PLATFORM_FILES)}, not {forced!r}"
            )
        return forced
    if platform.system() == "Darwin":
        return "macos"
    # Linux (including the eventual Raspberry Pi) uses the Pi overlay for now.
    return "raspberry_pi"


def merge(base: dict, overlay: dict) -> dict:
    """Return a copy of base with overlay applied. Nested dicts merge; other values replace.

    Keys starting with "_" in the overlay are comments and are ignored.
    """
    result = dict(base)
    for key, value in overlay.items():
        if key.startswith("_"):
            continue
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = merge(result[key], value)
        else:
            result[key] = value
    return result


def _read(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return data


def load_config(platform_name: str | None = None, config_dir: Path = CONFIG_DIR) -> dict:
    platform_name = platform_name or detect_platform()
    config = _read(config_dir / "defaults.json")
    overlay_path = config_dir / PLATFORM_FILES[platform_name]
    if overlay_path.exists():
        config = merge(config, _read(overlay_path))
    config["platform"] = platform_name
    return config


def find_scsynth(config: dict) -> Path | None:
    """Return the first configured scsynth path that exists, or None."""
    for candidate in config["engine"]["scsynth_paths"]:
        path = Path(candidate).expanduser()
        if path.is_file():
            return path
    return None
