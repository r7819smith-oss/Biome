"""Living alongside other apps (coexistence safeguards, 0.6.0a4, AD-51).

- A status file, `~/BIOME/run/biome.status`: JSON with BIOME's state (starting, ready,
  problem, stopping), process id, version, audio state, the controllers it has, the
  phone page port and the last problem. Updated when something changes, removed on a clean exit.
  A file left behind whose process id is gone means BIOME crashed. A future launcher
  (or Roy, in Terminal) can read it instead of guessing.
- BIOME's own log file, `~/BIOME/logs/biome.log`, kept to a few files of about 1 MB
  (biome.log.1 ... .5, oldest dropped), so there is a log however BIOME is started,
  not only through Terminal. Everything BIOME prints still goes to Terminal as well.
- A crash trace: Python's `faulthandler` writes every thread's stack to
  `~/BIOME/logs/crash.log` if BIOME dies hard (a crash in Qt or rtmidi), which a plain
  log cannot catch.

The folders come from `runtime` in config/defaults.json (platform files may change
them); BIOME_RUN_DIR and BIOME_LOG_DIR override them (tests, soaks).
"""

from __future__ import annotations

import faulthandler
import json
import os
import sys
import threading
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

from . import __version__

STATUS_NAME = "biome.status"


def _dir(config: dict, key: str, env: str, default: str) -> Path:
    value = os.environ.get(env) or config.get("runtime", {}).get(key, default)
    return Path(os.path.expanduser(value))


def run_dir(config: dict) -> Path:
    return _dir(config, "run_dir", "BIOME_RUN_DIR", "~/BIOME/run")


def log_dir(config: dict) -> Path:
    return _dir(config, "log_dir", "BIOME_LOG_DIR", "~/BIOME/logs")


# Status file -----------------------------------------------------------------

class StatusFile:
    """Written whole each time (a temporary file, then renamed), so a reader never sees
    half a file. Problems writing it are reported once and never stop BIOME."""

    def __init__(self, path: Path, log=print, clock=time.time):
        self.path = Path(path)
        self.log, self.clock = log, clock
        self.fields: dict = {"state": "starting", "pid": os.getpid(), "version": __version__,
                             "audio": "starting", "controllers": [], "web_port": None,
                             "last_error": ""}
        self._written: dict | None = None
        self._warned = False

    def update(self, **fields) -> bool:
        """Change some fields; writes only when something changed. True if written."""
        self.fields.update(fields)
        if self.fields == self._written:
            return False
        return self._write()

    def _write(self) -> bool:
        data = dict(self.fields, updated=round(self.clock(), 1))
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_name(self.path.name + ".tmp")
            tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            tmp.replace(self.path)
        except OSError as exc:
            if not self._warned:
                self._warned = True
                self.log(f"Could not write the status file {self.path} ({exc}); carrying on.")
            return False
        self._written = dict(self.fields)
        return True

    def remove(self) -> None:
        try:
            if self.path.exists() and json.loads(self.path.read_text()).get("pid") == os.getpid():
                self.path.unlink()
        except (OSError, ValueError):
            pass

    def follow(self, snapshot, web_port=None) -> bool:
        """Bring the file up to date with a control-thread snapshot."""
        audio = snapshot.audio
        state = {"running": "ready", "failed": "problem"}.get(audio, self.fields["state"])
        if self.fields["state"] == "stopping":
            state = "stopping"
        error = snapshot.audio_detail if audio == "failed" else (snapshot.midi_error or "")
        return self.update(state=state, audio=audio, controllers=list(snapshot.controllers),
                           web_port=web_port, last_error=error or self.fields["last_error"])


def read_status(path: Path) -> dict | None:
    """The status file, with `alive` added (is its process still running?)."""
    try:
        data = json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None
    pid = data.get("pid")
    try:
        os.kill(int(pid), 0)
        data["alive"] = True
    except (OSError, TypeError, ValueError):
        data["alive"] = False
    return data


# Log file and crash trace -------------------------------------------------------

class _Tee:
    """A stream that writes to the original one (Terminal) and to the log file."""

    def __init__(self, stream, handler: RotatingFileHandler, lock: threading.Lock):
        self.stream, self.handler, self.lock = stream, handler, lock
        self._line = ""

    def write(self, text: str) -> int:
        try:
            self.stream.write(text)
        except (OSError, ValueError):
            pass
        with self.lock:
            self._line += text
            while "\n" in self._line:
                line, self._line = self._line.split("\n", 1)
                self._emit(line)
        return len(text)

    def _emit(self, line: str) -> None:
        stamp = time.strftime("%Y-%m-%d %H:%M:%S")
        try:
            text = f"{stamp}  {line}\n"
            if self.handler.stream.tell() + len(text) > self.handler.maxBytes:
                self.handler.doRollover()
            self.handler.stream.write(text)
            self.handler.stream.flush()
        except (OSError, ValueError):
            pass

    def flush(self) -> None:
        try:
            self.stream.flush()
        except (OSError, ValueError):
            pass

    def isatty(self) -> bool:
        return False

    def fileno(self) -> int:
        return self.stream.fileno()

    def __getattr__(self, name):
        return getattr(self.stream, name)


class LogFile:
    """Copies everything BIOME prints into a rotating log file, and turns on the crash
    trace. `close()` puts the streams back."""

    def __init__(self, directory: Path, max_bytes: int = 1024 * 1024, keep: int = 5):
        self.directory = Path(directory)
        self.path = self.directory / "biome.log"
        self.crash_path = self.directory / "crash.log"
        self.max_bytes, self.keep = max_bytes, keep
        self.handler: RotatingFileHandler | None = None
        self._crash = None
        self._saved = None

    def open(self) -> "LogFile":
        try:
            self.directory.mkdir(parents=True, exist_ok=True)
            self.handler = RotatingFileHandler(self.path, maxBytes=self.max_bytes,
                                               backupCount=self.keep, encoding="utf-8")
            self._crash = open(self.crash_path, "a", encoding="utf-8")
        except OSError as exc:
            print(f"Could not open BIOME's log file in {self.directory} ({exc}); "
                  "printing to Terminal only.", flush=True)
            return self
        lock = threading.Lock()
        self._saved = (sys.stdout, sys.stderr)
        sys.stdout = _Tee(sys.stdout, self.handler, lock)
        sys.stderr = _Tee(sys.stderr, self.handler, lock)
        self._crash.write(f"--- BIOME {__version__} started {time.strftime('%Y-%m-%d %H:%M:%S')} "
                          f"(pid {os.getpid()}) ---\n")
        self._crash.flush()
        faulthandler.enable(file=self._crash, all_threads=True)
        print(f"BIOME {__version__}: log in {self.path}", flush=True)
        return self

    def close(self) -> None:
        if self._saved:
            sys.stdout.flush()
            sys.stdout, sys.stderr = self._saved
            self._saved = None
        if self._crash is not None:
            faulthandler.disable()
            self._crash.close()
            self._crash = None
        if self.handler is not None:
            self.handler.close()
            self.handler = None


def open_log(config: dict) -> LogFile:
    r = config.get("runtime", {})
    return LogFile(log_dir(config), int(r.get("log_max_kb", 1024)) * 1024,
                   int(r.get("log_keep", 5))).open()
