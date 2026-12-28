"""A button's way to start and stop the visualiser (System page and iPad page). No Qt.

Safety, in short (ARCHITECTURE.md AD-55):
- Only on a tap. Never at start-up, never again by itself, never restarted when it ends.
- BIOME does not wait for it: `Popen` returns at once, nothing here blocks, and the child's
  output goes to a log file. If it dies, crashes or is killed, BIOME notices nothing.
- It stays a separate program with its own guard (it quits when DSP stays above 60% or BIOME
  stops answering), so even if BIOME is killed it closes itself within seconds.
- Refuses to start when DSP is already above 50%, and ignores a second start within 5 s.
- Stops only a visualiser: its own child, or the one named in the visualiser's pid file after
  checking the process really is `biome.visualiser`. It never touches any other process.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

from .app import PIDFILE

START_DSP_LIMIT = 50.0
COOLDOWN_S = 5.0
LOOKS = ("light", "tide", "characters")   # 0.10.65a1: Light is the cheap Tide, the default
BUSY_LEVELS = ("low", "normal", "high")
INTENSITY_LEVELS = ("soft", "normal", "strong")
BRIGHTNESS_LEVELS = ("normal", "bright", "brighter")   # 0.10.89a1 (Roy): lift the whole picture for a projector
# 0.10.88a1 (Roy): the one-tap Gig preset: look, busyness, intensity, squiggles. Tide for the full picture, Normal busyness
# (the heavy runs were clean there), Strong for a projector, squiggles on. Change here to change the preset.
GIG = ("tide", "normal", "strong", "on")
GIG_BRIGHTNESS = "bright"       # 0.12.0a5 (Roy): the Gig preset also lifts the picture for a projector
STATUS_CACHE_S = 1.5


def _is_visualiser(pid: int) -> bool:
    try:
        out = subprocess.run(["ps", "-p", str(pid), "-o", "command="], capture_output=True,
                             text=True, timeout=3).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    return "biome.visualiser" in out


def running_pid(pidfile: Path = PIDFILE) -> int | None:
    """The pid of a running visualiser (started by a button or by hand), else None."""
    try:
        pid = int(Path(pidfile).read_text().strip())
    except (OSError, ValueError):
        return None
    return pid if _is_visualiser(pid) else None


class VisualiserLauncher:
    def __init__(self, dsp=lambda: 0.0, log_path: Path | None = None, log=print,
                 clock=time.monotonic, spawn=subprocess.Popen, pidfile: Path = PIDFILE,
                 code_dir: Path | None = None, look: str = "light", save=None,
                 busy: str = "normal", intensity: str = "normal", threads: str = "on",
                 before: str = "", brightness: str = "normal"):
        self.dsp = dsp                      # returns BIOME's average DSP percent
        self.log_path = log_path
        self.log = log
        self.clock = clock
        self.spawn = spawn
        self.pidfile = pidfile
        self.code_dir = Path(code_dir) if code_dir else Path(__file__).resolve().parents[2]
        self.look = look if look in LOOKS else "light"     # which picture: the combined "tide" or per-instrument "characters"
        self.busy = busy if busy in BUSY_LEVELS else "normal"             # how many threads: low, normal or high
        self.intensity = intensity if intensity in INTENSITY_LEVELS else "normal"   # how bright: soft, normal or strong
        self.brightness = brightness if brightness in BRIGHTNESS_LEVELS else "normal"
        self.threads = threads if threads in ("on", "off") else "on"   # 0.10.71a1 (Roy): the squiggles on or off
        self.save = save                    # save(key, value): remembers a choice in the settings
        self.before = tuple(before.split("|")) if before.count("|") in (3, 4) else ()   # settings from before the Gig preset (the fifth is the brightness, from 0.12.0a5)
        self._proc = None
        self._last_start = -1e9
        self._lock = threading.Lock()
        self._checked = (-1e9, "off")
        self.message = ""                   # the last thing worth telling the player

    # Reading ----------------------------------------------------------------

    def status(self) -> str:
        """"on" while a visualiser is running (ours or one started by hand), else "off"."""
        with self._lock:
            if self._proc is not None and self._proc.poll() is None:
                return "on"
            self._proc = None
            now = self.clock()
            if now - self._checked[0] < STATUS_CACHE_S:      # the screens ask often; `ps` is not free
                return self._checked[1]
        value = "on" if running_pid(self.pidfile) else "off"
        with self._lock:
            self._checked = (self.clock(), value)
        return value

    # Doing ------------------------------------------------------------------

    def start(self) -> str:
        """Start it if it is not running. Returns a short message for the player."""
        with self._lock:
            now = self.clock()
            if now - self._last_start < COOLDOWN_S:
                return self._say("Visuals: wait a moment.")
            self._last_start = now
        if self.status() == "on":
            return self._say("Visuals are already showing.")
        try:
            if float(self.dsp()) > START_DSP_LIMIT:
                return self._say(f"Visuals not started: audio load is above {START_DSP_LIMIT:.0f}%.")
        except (TypeError, ValueError):
            pass
        out = subprocess.DEVNULL
        try:
            if self.log_path is not None:
                Path(self.log_path).parent.mkdir(parents=True, exist_ok=True)
                out = open(self.log_path, "a")
            self._proc = self.spawn([sys.executable, "-m", "biome.visualiser", "--auto"],
                                    cwd=str(self.code_dir), stdin=subprocess.DEVNULL,
                                    stdout=out, stderr=subprocess.STDOUT,
                                    start_new_session=True)         # not tied to BIOME's terminal or process group
        except OSError as exc:
            return self._say(f"Visuals could not start: {exc.strerror or exc}.")
        finally:
            if out is not subprocess.DEVNULL:
                out.close()                 # the child keeps its own copy
        self._checked = (-1e9, "off")
        return self._say("Starting the visuals.")

    def stop(self) -> str:
        """Ask a running visualiser to quit (SIGTERM). Never waits."""
        with self._lock:
            proc, self._proc = self._proc, None
        if proc is not None and proc.poll() is None:
            proc.terminate()
            self._checked = (-1e9, "off")
            return self._say("Stopping the visuals.")
        pid = running_pid(self.pidfile)
        if pid is not None:
            try:
                os.kill(pid, signal.SIGTERM)
            except OSError:
                return self._say("Visuals could not be stopped.")
            self._checked = (-1e9, "off")
            return self._say("Stopping the visuals.")
        return self._say("Visuals are not running.")

    def set_look(self, look: str) -> str:
        """Choose the picture. The running visualiser follows within a second (it reads it from BIOME)."""
        if look not in LOOKS:
            return self._say("Unknown look.")
        self.look = look
        if self.save is not None:
            try:
                self.save("look", look)
            except Exception:
                pass
        return self._say(f"Visuals look: {look}.")

    def toggle_look(self) -> str:
        return self.set_look(LOOKS[(LOOKS.index(self.look) + 1) % len(LOOKS)])

    def set_busy(self, level: str) -> str:
        if level not in BUSY_LEVELS:
            return self._say("Unknown busyness.")
        self.busy = level
        self._remember("busy", level)
        return self._say(f"Visuals busyness: {level}.")

    def set_intensity(self, level: str) -> str:
        if level not in INTENSITY_LEVELS:
            return self._say("Unknown intensity.")
        self.intensity = level
        self._remember("intensity", level)
        return self._say(f"Visuals intensity: {level}.")

    def set_brightness(self, level: str) -> str:
        if level not in BRIGHTNESS_LEVELS:
            return self._say("Unknown brightness.")
        self.brightness = level
        self._remember("brightness", level)
        return self._say(f"Visuals brightness: {level}.")

    def step_brightness(self) -> str:
        return self.set_brightness(BRIGHTNESS_LEVELS[(BRIGHTNESS_LEVELS.index(self.brightness) + 1) % 3])

    def set_threads(self, value: str) -> str:
        if value not in ("on", "off"):
            return self._say("Unknown squiggles setting.")
        self.threads = value
        self._remember("threads", value)
        return self._say(f"Visuals squiggles: {value}.")

    def toggle_threads(self) -> str:
        return self.set_threads("off" if self.threads == "on" else "on")

    def settings(self) -> tuple:
        return (self.look, self.busy, self.intensity, self.threads)

    @property
    def gig(self) -> bool:
        """True while the visuals are set exactly as the Gig preset."""
        return self.settings() == GIG and self.brightness == GIG_BRIGHTNESS

    def toggle_gig(self) -> str:
        """One tap: the Gig settings, remembering what was set; another tap puts it back (0.10.88a1)."""
        if self.gig:
            ok = len(self.before) in (4, 5) and tuple(self.before[:4]) != GIG
            back = tuple(self.before[:4]) if ok else ("light", "normal", "normal", "on")
            look, busy, intensity, threads = back
            bright = self.before[4] if ok and len(self.before) == 5 and self.before[4] in BRIGHTNESS_LEVELS else "normal"
            self.set_brightness(bright)
            self.set_look(look)
            self.set_busy(busy)
            self.set_intensity(intensity)
            self.set_threads(threads)
            return self._say("Gig preset off: your visuals settings are back.")
        self.before = self.settings() + (self.brightness,)
        self._remember("before", "|".join(self.before))
        self.set_brightness(GIG_BRIGHTNESS)
        self.set_look(GIG[0])
        self.set_busy(GIG[1])
        self.set_intensity(GIG[2])
        self.set_threads(GIG[3])
        return self._say("Gig preset on: Tide, normal busy, strong, squiggles on, bright.")

    def step_busy(self) -> str:
        return self.set_busy(BUSY_LEVELS[(BUSY_LEVELS.index(self.busy) + 1) % 3])

    def step_intensity(self) -> str:
        return self.set_intensity(INTENSITY_LEVELS[(INTENSITY_LEVELS.index(self.intensity) + 1) % 3])

    def _remember(self, key: str, value: str) -> None:
        if self.save is not None:
            try:
                self.save(key, value)
            except Exception:
                pass

    def toggle(self) -> str:
        return self.stop() if self.status() == "on" else self.start()

    def close(self) -> None:
        """When BIOME quits: 0.10.74a1 (gig): leave the visualiser running. It waits for BIOME and reconnects when it
        is back (0.10.73a1), so a BIOME restart no longer blacks out the projector. Stop it with its own buttons,
        Esc or Q, `--stop` or `macmini.sh visuals-stop`."""
        with self._lock:
            self._proc = None

    def _say(self, text: str) -> str:
        self.message = text
        try:
            self.log(text)
        except Exception:
            pass
        return text
