"""Load BIOME configuration: config/defaults.json overlaid by a platform file.

User settings (for example the chosen audio device) live outside the repository, so
updates never overwrite them. They are overlaid last.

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


def user_settings_path(platform_name: str) -> Path:
    override = os.environ.get("BIOME_SETTINGS")
    if override:
        return Path(override).expanduser()
    if platform_name == "macos":
        return Path.home() / "Library" / "Application Support" / "BIOME" / "settings.json"
    return Path.home() / ".local" / "share" / "biome" / "settings.json"


def diagnostics_path(platform_name: str) -> Path:
    """0.10.1a6 (Roy could not find the report in Library, which Finder hides): on the Mac mini the
    report sits with BIOME's logs (~/BIOME/logs/diagnostics.txt, where `macmini.sh logs` reads);
    elsewhere, or when the settings file is moved (tests), beside the settings file. Always absolute."""
    override = os.environ.get("BIOME_DIAGNOSTICS")
    if override:
        return Path(override).expanduser().resolve()
    if not os.environ.get("BIOME_SETTINGS"):
        logs = Path.home() / "BIOME" / "logs"
        if logs.is_dir():
            return (logs / "diagnostics.txt").resolve()
    return (user_settings_path(platform_name).parent / "diagnostics.txt").resolve()


def load_config(platform_name: str | None = None, config_dir: Path = CONFIG_DIR,
                use_user_settings: bool = True) -> dict:
    platform_name = platform_name or detect_platform()
    config = _read(config_dir / "defaults.json")
    overlay_path = config_dir / PLATFORM_FILES[platform_name]
    if overlay_path.exists():
        config = merge(config, _read(overlay_path))
    if use_user_settings:
        settings = user_settings_path(platform_name)
        if settings.exists():
            try:
                config = merge(config, _read(settings))
            except (ValueError, json.JSONDecodeError) as exc:
                raise ValueError(f"Your settings file {settings} is damaged ({exc}). "
                                 "Rename or delete it to return to the defaults.") from exc
    config["platform"] = platform_name
    return config


def save_user_settings(updates: dict, platform_name: str | None = None) -> Path:
    """Merge updates into the user settings file, writing it safely. Returns its path."""
    path = user_settings_path(platform_name or detect_platform())
    current = _read(path) if path.exists() else {}
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(merge(current, updates), indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)
    return path


def find_scsynth(config: dict) -> Path | None:
    """Return the first configured scsynth path that exists, or None."""
    for candidate in config["engine"]["scsynth_paths"]:
        path = Path(candidate).expanduser()
        if path.is_file():
            return path
    return None
