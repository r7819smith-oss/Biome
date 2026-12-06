"""Parameter presets (Stage 1, milestone 1C; DESIGN_SPEC.md §5.5; ARCHITECTURE.md AD-23).

A preset stores the values of one instrument's own parameters. It never stores master
volume (shared and safety-related) and never stores an instrument's living state:
that is a separate "snapshot", which arrives with MYCELIUM in Stage 2.

Two kinds:
- factory presets ship with BIOME in `presets/<instrument id>/` and cannot be changed;
- user presets are saved beside the settings file, in `presets/<instrument id>/`
  (macOS: ~/Library/Application Support/BIOME/presets/). `BIOME_PRESETS` overrides it.

Each preset is one small JSON file:

    {"format": "biome-preset", "version": 1, "instrument": "test_voice",
     "name": "Soft swell", "saved": "2026-12-02T10:40:00Z",
     "parameters": {"voice.cutoff": 800.0, ...}}

Reading is forgiving: unknown parameters are ignored, missing ones take their default,
values are clamped to their ranges by the registry, and a damaged file is listed as
damaged instead of stopping BIOME. A file from a newer BIOME (higher version) is not
loaded, so it is never misread.
"""

from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path

FORMAT = "biome-preset"
VERSION = 1
MAX_NAME = 40
FACTORY_DIR = Path(__file__).resolve().parent.parent.parent / "presets"


class PresetError(Exception):
    """A preset operation that cannot be done; the message is meant for the player."""


@dataclass(frozen=True)
class PresetInfo:
    name: str
    kind: str            # "factory" or "user"
    path: Path
    problem: str = ""    # why it cannot be loaded (damaged, newer version), else ""

    @property
    def editable(self) -> bool:
        return self.kind == "user"


def user_preset_dir(settings_path: Path) -> Path:
    override = os.environ.get("BIOME_PRESETS")
    return Path(override).expanduser() if override else settings_path.parent / "presets"


def clean_name(name: str) -> str:
    name = " ".join(str(name).split())
    if not name:
        raise PresetError("A preset needs a name.")
    if len(name) > MAX_NAME:
        raise PresetError(f"Preset names can be at most {MAX_NAME} characters.")
    return name


def _file_stem(name: str) -> str:
    stem = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return stem or "preset"


class PresetStore:
    def __init__(self, user_dir: Path, factory_dir: Path = FACTORY_DIR):
        self.user_dir = Path(user_dir)
        self.factory_dir = Path(factory_dir)

    # Reading ------------------------------------------------------------------

    def list(self, instrument_id: str) -> list[PresetInfo]:
        """Factory presets first, then user presets, each sorted by name."""
        found = []
        for kind, root in (("factory", self.factory_dir), ("user", self.user_dir)):
            folder = root / instrument_id
            items = []
            for path in sorted(folder.glob("*.json")) if folder.is_dir() else []:
                name, problem = path.stem, ""
                try:
                    data = self._read(path, instrument_id)
                    name = data["name"]
                except PresetError as exc:
                    problem = str(exc)
                items.append(PresetInfo(name, kind, path, problem))
            found += sorted(items, key=lambda p: p.name.lower())
        return found

    def find(self, instrument_id: str, name: str, kind: str | None = None) -> PresetInfo:
        for info in self.list(instrument_id):
            if info.name == name and (kind is None or info.kind == kind):
                return info
        raise PresetError(f"There is no preset called {name!r}.")

    def load(self, info: PresetInfo, instrument_id: str) -> dict[str, float]:
        """The preset's parameter values (unchecked: the registry clamps them)."""
        data = self._read(info.path, instrument_id)
        return {str(k): float(v) for k, v in data["parameters"].items()
                if isinstance(v, (int, float)) and not isinstance(v, bool)}

    def load_samples(self, info: PresetInfo, instrument_id: str) -> dict[str, str]:
        """The preset's chosen sounds, {slot: path under the sample folder} (SG-D)."""
        data = self._read(info.path, instrument_id)
        samples = data.get("samples")
        if not isinstance(samples, dict):
            return {}
        return {str(k): v for k, v in samples.items() if isinstance(v, str) and v}

    @staticmethod
    def _read(path: Path, instrument_id: str) -> dict:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise PresetError(f"damaged file ({exc.__class__.__name__})") from exc
        if not isinstance(data, dict) or data.get("format") != FORMAT:
            raise PresetError("not a BIOME preset")
        version = data.get("version")
        if not isinstance(version, int) or version < 1:
            raise PresetError("no format version")
        if version > VERSION:
            raise PresetError(f"made by a newer BIOME (format {version})")
        if data.get("instrument") != instrument_id:
            raise PresetError(f"belongs to another instrument ({data.get('instrument')})")
        if not isinstance(data.get("parameters"), dict) or not isinstance(data.get("name"), str):
            raise PresetError("incomplete preset")
        return data

    # Writing (user presets only) ------------------------------------------------

    def save(self, instrument_id: str, name: str, values: dict[str, float],
             replace: PresetInfo | None = None, samples: dict | None = None) -> PresetInfo:
        """Save a user preset. With `replace` (a user preset) its file is overwritten,
        otherwise the name must be new."""
        name = clean_name(name)
        if replace is not None:
            if not replace.editable:
                raise PresetError("Factory presets cannot be changed: use Save as new.")
            path = replace.path
        else:
            if any(p.name.lower() == name.lower() for p in self.list(instrument_id)):
                raise PresetError(f"A preset called {name!r} already exists.")
            path = self._free_path(instrument_id, name)
        data = {"format": FORMAT, "version": VERSION, "instrument": instrument_id,
                "name": name, "saved": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "parameters": {k: float(v) for k, v in values.items()}}
        if samples:
            data["samples"] = {str(k): str(v) for k, v in samples.items()}
        self._write(path, data)
        return PresetInfo(name, "user", path)

    def rename(self, info: PresetInfo, instrument_id: str, new_name: str) -> PresetInfo:
        if not info.editable:
            raise PresetError("Factory presets cannot be renamed: duplicate it first.")
        new_name = clean_name(new_name)
        if new_name == info.name:
            return info
        if any(p.name.lower() == new_name.lower() and p.path != info.path
               for p in self.list(instrument_id)):
            raise PresetError(f"A preset called {new_name!r} already exists.")
        values = self.load(info, instrument_id)
        new = self.save(instrument_id, new_name, values, replace=info)
        target = self._free_path(instrument_id, new_name, ignore=info.path)
        if target != info.path:
            info.path.replace(target)
            new = PresetInfo(new_name, "user", target)
        return new

    def duplicate(self, info: PresetInfo, instrument_id: str) -> PresetInfo:
        values = self.load(info, instrument_id)
        existing = {p.name.lower() for p in self.list(instrument_id)}
        base = info.name[:MAX_NAME - 7].rstrip()
        name, n = f"{base} copy", 2
        while name.lower() in existing:
            name, n = f"{base} copy {n}", n + 1
        return self.save(instrument_id, name, values,
                         samples=self.load_samples(info, instrument_id))

    def delete(self, info: PresetInfo) -> None:
        if not info.editable:
            raise PresetError("Factory presets cannot be deleted.")
        try:
            info.path.unlink()
        except FileNotFoundError:
            pass

    def next_name(self, instrument_id: str, base: str) -> str:
        """A free name such as "Test voice 3", for Save as new."""
        existing = {p.name.lower() for p in self.list(instrument_id)}
        n = 1
        while f"{base} {n}".lower() in existing:
            n += 1
        return f"{base} {n}"

    def _free_path(self, instrument_id: str, name: str, ignore: Path | None = None) -> Path:
        folder = self.user_dir / instrument_id
        stem, n = _file_stem(name), 2
        path = folder / f"{stem}.json"
        while path.exists() and path != ignore:
            path, n = folder / f"{stem}-{n}.json", n + 1
        return path

    @staticmethod
    def _write(path: Path, data: dict) -> None:
        """Write safely: a crash mid-write never leaves a half-written preset."""
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            tmp.replace(path)
        except OSError as exc:
            raise PresetError(f"The preset could not be saved ({exc.strerror or exc}).") from exc
