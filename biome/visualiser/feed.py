"""Read-only feed from BIOME's phone page (AD-42). Standard library only.

Signs in once with the access code (POST /login), then GET /state. It never posts to
/command. All work is in its own thread; the drawing code only reads `latest`."""

from __future__ import annotations

import http.client
import json
import threading
import time

DEFAULT_PORT = 8765
COOKIE = "biome_remote"


class Feed:
    def __init__(self, code: str, host: str = "127.0.0.1", port: int = DEFAULT_PORT,
                 interval: float = 0.25, on_state=None):
        self.code = code
        self.host = host
        self.port = port
        self.interval = max(0.1, interval)
        self.on_state = on_state            # called in the feed thread with a state dict or None
        self.latest: dict | None = None
        self.problem = ""                   # set when it can never work (wrong code, page off)
        self._cookie = ""
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="visualiser-feed", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def _request(self, method: str, path: str, body: dict | None = None):
        conn = http.client.HTTPConnection(self.host, self.port, timeout=2.0)
        try:
            headers = {}
            data = None
            if body is not None:
                data = json.dumps(body).encode()
                headers["Content-Type"] = "application/json"
            if self._cookie:
                headers["Cookie"] = f"{COOKIE}={self._cookie}"
            conn.request(method, path, body=data, headers=headers)
            resp = conn.getresponse()
            raw = resp.read(2_000_000)
            return resp.status, resp.getheader("Set-Cookie") or "", raw
        finally:
            conn.close()

    def login(self) -> bool:
        """True on success. Sets `problem` for a wrong code (it does not retry: five wrong
        codes make BIOME make the device wait)."""
        try:
            status, cookie, _ = self._request("POST", "/login", {"code": self.code})
        except (OSError, http.client.HTTPException):
            return False
        if status == 200 and cookie.startswith(f"{COOKIE}="):
            self._cookie = cookie.split(";", 1)[0].split("=", 1)[1]
            return True
        if status == 403:
            self.problem = "BIOME did not accept the access code (System page shows it)"
        return False

    def poll(self) -> dict | None:
        try:
            status, _, raw = self._request("GET", "/state")
            if status == 401:
                self._cookie = ""
                return None
            if status != 200:
                return None
            state = json.loads(raw)
            return state if isinstance(state, dict) else None
        except (OSError, http.client.HTTPException, ValueError):
            return None

    def _run(self) -> None:
        while not self._stop.is_set() and not self.problem:
            started = time.monotonic()
            state = self.poll() if self._cookie or self.login() else None
            if state is not None:
                self.latest = state
            if self.on_state is not None and not self.problem:
                self.on_state(state)
            self._stop.wait(max(0.0, self.interval - (time.monotonic() - started)))
