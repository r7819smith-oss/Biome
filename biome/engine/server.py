"""Start, supervise and stop the scsynth audio server (ARCHITECTURE.md AD-1).

BIOME runs its own scsynth on a dedicated UDP port, bound to localhost only, so it
never collides with a SuperCollider IDE session. A server left behind on that port by
a previous crash is asked to quit before a new one starts.
"""

import collections
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

from .osc import OscClient

HOST = "127.0.0.1"
WATCHDOG = Path(__file__).with_name("watchdog.py")   # AD-51


class ServerError(RuntimeError):
    """scsynth could not be started; the message explains why in plain language."""


def build_command(scsynth: Path, config: dict, device=None) -> list[str]:
    """`device` is one name (input and output), or an (input, output) pair (AO-A):
    scsynth's -H takes a second name for a separate output device on macOS, as
    SuperCollider's ServerOptions does for inDevice and outDevice."""
    audio, engine = config["audio"], config["engine"]
    cmd = [
        str(scsynth),
        "-u", str(engine["scsynth_port"]),
        "-B", HOST,
        # Only request a sample rate where that is reliable. On macOS, scsynth's rate
        # negotiation fails for interfaces that appear as separate input and output
        # devices (for example the UMC22), so BIOME uses the device's own rate there
        # and checks it after start-up.
        "-S", str(audio["sample_rate"] if audio["force_sample_rate"] else 0),
        "-i", str(audio["input_channels"]),
        "-o", str(audio["output_channels"]),
        "-m", str(engine["realtime_memory_kb"]),
        "-R", "0",   # no network advertising
        "-D", "0",   # BIOME loads its own SynthDefs
        "-l", "4",
    ]
    if audio["hardware_buffer_size"]:
        cmd += ["-Z", str(audio["hardware_buffer_size"])]
    device = device or audio["device"]
    if isinstance(device, (tuple, list)):
        # Always both names (input, output), even when equal: checked on Roy's MacBook
        # 2026-12-04, scsynth matches the input name among devices that can record and
        # the output name among those that can play, so "USB Audio CODEC" twice opens its
        # two halves; one name alone is used for both and fails ("could not initialize
        # audio") when that device cannot record, such as the built-in speakers.
        names = [str(n) for n in device if n]
        if names:
            cmd += ["-H", *names]
    elif device:
        cmd += ["-H", device]
    return cmd


def status(client: OscClient, timeout: float = 0.5) -> list | None:
    """Ask a server for /status. Returns the reply params, or None if no answer."""
    return client.request("/status", (), "/status.reply", timeout)


def actual_sample_rate(status_reply: list) -> float | None:
    """Sample rate from a /status.reply: measured (9th value), else nominal (8th)."""
    for index in (8, 7):
        try:
            rate = float(status_reply[index])
        except (IndexError, TypeError, ValueError):
            continue
        if rate > 0:
            return rate
    return None


def diagnose(log_lines: list[str]) -> str | None:
    """Turn known scsynth start-up failures into plain advice."""
    text = "\n".join(log_lines).lower()
    if "sample rate" in text:
        return ("The audio interface could not run at the requested sample rate. Open "
                "Audio MIDI Setup, select your interface (input and output), set Format to "
                "48,000 Hz, then try again.")
    if "could not initialize audio" in text or "no such device" in text:
        return ("Check the interface is connected, selected in System Settings > Sound for "
                "both output and input, and not in use exclusively by another app.")
    return None


class ScsynthServer:
    def __init__(self, scsynth: Path, config: dict, device=None):
        self.device = device                       # what -H names (None: the Mac's defaults)
        self.command = build_command(scsynth, config, device)
        self.port = config["engine"]["scsynth_port"]
        self.boot_timeout = config["engine"]["boot_timeout_s"]
        self.process: subprocess.Popen | None = None
        self.use_watchdog = bool(config["engine"].get("watchdog", True))
        self.watchdog: subprocess.Popen | None = None
        self.client: OscClient | None = None
        self.output = collections.deque(maxlen=200)   # recent scsynth log lines
        self._reader: threading.Thread | None = None
        self.sample_rate: float | None = None
        # scsynth prints "late <seconds>" when a timestamped bundle arrives after its
        # time: a sign the computer or the event latency (AD-4) cannot keep up.
        self.late_messages = 0

    # Lifecycle -------------------------------------------------------------

    def start(self) -> OscClient:
        self.client = OscClient(HOST, self.port)
        self._quit_stale_server()
        try:
            self.process = subprocess.Popen(
                self.command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL, text=True, bufsize=1,
            )
        except OSError as exc:
            self._close_client()
            raise ServerError(f"Could not run scsynth ({exc}).") from exc
        self._reader = threading.Thread(target=self._read_output, name="scsynth-log", daemon=True)
        self._reader.start()
        self._start_watchdog()

        deadline = time.monotonic() + self.boot_timeout
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                self._reader.join(timeout=1.0)
                self._close_client()
                advice = diagnose(list(self.output))
                raise ServerError(
                    "The audio server stopped while starting. This usually means the audio "
                    "device is missing, busy, or does not support the requested settings.\n"
                    + self.recent_output(lines=40)
                    + "\nStarted as: " + " ".join(repr(c) if " " in c else c for c in self.command[1:])
                    + (f"\nWhat to try: {advice}" if advice else ""))
            reply = status(self.client, timeout=0.25)
            if reply is not None:
                self.sample_rate = actual_sample_rate(reply)
                return self.client
        self.stop()
        raise ServerError("The audio server did not respond in time.\n" + self.recent_output())

    def stop(self, timeout: float = 3.0) -> None:
        """Ask scsynth to quit; terminate, then kill, if it does not."""
        if self.process and self.process.poll() is None:
            if self.client:
                try:
                    self.client.send("/quit")
                except OSError:
                    pass
            try:
                self.process.wait(timeout)
            except subprocess.TimeoutExpired:
                self.process.terminate()
                try:
                    self.process.wait(timeout)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait()
        self._stop_watchdog()
        self._close_client()

    @property
    def running(self) -> bool:
        return self.process is not None and self.process.poll() is None

    def recent_output(self, lines: int = 15) -> str:
        tail = list(self.output)[-lines:]
        return "scsynth said:\n  " + "\n  ".join(tail) if tail else "(scsynth printed nothing)"

    # Internals -------------------------------------------------------------

    def _quit_stale_server(self) -> None:
        if status(self.client, timeout=0.3) is None:
            return
        self.client.send("/quit")
        deadline = time.monotonic() + 3.0
        while time.monotonic() < deadline:
            time.sleep(0.2)
            if status(self.client, timeout=0.2) is None:
                return
        raise ServerError(
            f"Another audio server is using BIOME's port {self.port} and would not quit.")

    def _start_watchdog(self) -> None:
        """AD-51: a tiny process that stops this scsynth if BIOME is force-killed."""
        if not self.use_watchdog or self.process is None:
            return
        try:
            self.watchdog = subprocess.Popen(
                [sys.executable, str(WATCHDOG), str(os.getpid()), str(self.process.pid)],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, close_fds=True)
        except OSError as exc:
            self.watchdog = None
            self.output.append(f"(BIOME could not start its scsynth watchdog: {exc})")

    def _stop_watchdog(self) -> None:
        if self.watchdog is not None:
            if self.watchdog.poll() is None:
                self.watchdog.terminate()
            try:
                self.watchdog.wait(1.0)
            except subprocess.TimeoutExpired:
                self.watchdog.kill()
            self.watchdog = None

    def _read_output(self) -> None:
        assert self.process and self.process.stdout
        for line in self.process.stdout:
            line = line.rstrip()
            if line:
                self.output.append(line)
                if line.startswith("late "):
                    self.late_messages += 1

    def _close_client(self) -> None:
        if self.client:
            self.client.close()
            self.client = None
