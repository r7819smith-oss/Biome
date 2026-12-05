"""Moving a file to the computer's Trash (rename and delete samples, SL-D follow-up).

BIOME never erases a sound: Delete moves it to the Trash, where it can be put back.

- macOS: asks Finder to do it (AppleScript, Finder dictionary: `delete` "Move an item
  from its container to the trash"), so Finder's "Put Back" works. The path is passed as
  an argument (`on run argv`), never pasted into the script. The first time, macOS asks
  whether Terminal may control Finder; if that is refused, deleting says so.
- Linux and the Raspberry Pi: the freedesktop.org Trash specification 1.0: the file goes
  to `~/.local/share/Trash/files/` with a `.trashinfo` file in `info/` that remembers
  where it came from, so the desktop's Trash can restore it.

Slow (Finder takes a moment), so it runs on a worker thread, never the control loop.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import quote

_SCRIPT = ["-e", "on run argv",
           "-e", 'tell application "Finder" to delete (POSIX file (item 1 of argv))',
           "-e", "end run"]


class TrashError(Exception):
    """The file could not be moved to the Trash; the text says why, for the screen."""


def move_to_trash(path: Path, platform: str | None = None, home: Path | None = None) -> None:
    path = Path(path)
    if not path.exists():
        raise TrashError("the file is no longer there")
    if (platform or sys.platform) == "darwin":
        _mac(path)
    else:
        _freedesktop(path, Path(home) if home else Path.home())


def _mac(path: Path) -> None:
    try:
        done = subprocess.run(["osascript", *_SCRIPT, str(path.resolve())],
                              capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise TrashError(f"Finder did not answer ({exc})") from exc
    if done.returncode != 0:
        why = done.stderr.strip().splitlines()[-1] if done.stderr.strip() else "unknown"
        if "-1743" in why or "not allowed" in why.lower():
            why = ("macOS did not allow BIOME to ask Finder; allow it in System Settings > "
                   "Privacy & Security > Automation")
        raise TrashError(why)


def _freedesktop(path: Path, home: Path) -> None:
    data = Path(os.environ.get("XDG_DATA_HOME") or home / ".local" / "share")
    files, info = data / "Trash" / "files", data / "Trash" / "info"
    try:
        files.mkdir(parents=True, exist_ok=True)
        info.mkdir(parents=True, exist_ok=True)
        name, n = path.name, 2
        while (files / name).exists() or (info / f"{name}.trashinfo").exists():
            name = f"{path.stem} {n}{path.suffix}"
            n += 1
        (info / f"{name}.trashinfo").write_text(
            "[Trash Info]\n"
            f"Path={quote(str(path.resolve()))}\n"
            f"DeletionDate={time.strftime('%Y-%m-%dT%H:%M:%S')}\n")
        shutil.move(str(path), str(files / name))
    except OSError as exc:
        raise TrashError(exc.strerror or str(exc)) from exc
