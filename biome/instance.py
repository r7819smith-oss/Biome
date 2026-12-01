"""Only one BIOME at a time (0F).

Each BIOME starts its own audio server on the same port and quits any server it finds
there, and each puts the controllers into its own mode. A second copy would therefore
silence the first. The window, `play`, `audio` and `midi` commands take this lock; a
second copy says so and stops. The lock is released automatically when BIOME exits,
even after a crash, because the operating system drops it with the process.
"""

import os
from pathlib import Path

try:
    import fcntl
except ImportError:          # not on macOS or Linux; no lock
    fcntl = None


class AlreadyRunning(RuntimeError):
    pass


class InstanceLock:
    def __init__(self, path: Path):
        self.path = path
        self._file = None

    def acquire(self) -> "InstanceLock":
        if fcntl is None:
            return self
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._file = open(self.path, "a+")
        try:
            fcntl.flock(self._file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self._file.close()
            self._file = None
            raise AlreadyRunning(
                "BIOME is already running (in another Terminal window or as the window). "
                "Quit that one first.") from None
        self._file.seek(0)
        self._file.truncate()
        self._file.write(str(os.getpid()))
        self._file.flush()
        return self

    def release(self) -> None:
        if self._file is not None:
            try:
                fcntl.flock(self._file.fileno(), fcntl.LOCK_UN)
            finally:
                self._file.close()
                self._file = None

    def __enter__(self):
        return self.acquire()

    def __exit__(self, *_exc):
        self.release()


def lock_path(settings_path: Path) -> Path:
    """The lock lives beside the user settings, outside the repository."""
    return Path(os.environ.get("BIOME_LOCK", settings_path.parent / "biome.lock"))
