"""Hands-off heavy run for the visualiser (0.10.67a1): drives the RUNNING BIOME through its phone-page
web commands (the same ones the iPad page sends), so Roy can leave it.

    .venv/bin/python scripts/heavy_run.py --minutes 15 --looks tide,light

For each look it: switches the Look, starts the visualiser if it is not showing, recalls scenes (about
one every three minutes), makes sure every available instrument plays, sets PRISM's eight bands to
Freeze, and sweeps Reverb send and Delay feedback fast, again and again. At the end of each look it
waits for BIOME's diagnostics report to catch up and appends the "Last 15 min" lines, the DSP peaks and
the end of visuals.log to ~/BIOME/logs/heavy-run.txt. It then puts back the Look and the effect and PRISM
settings it changed, and stops the visualiser if it started it. Scene recalls are not undone.

It needs BIOME running with its phone page on, on this same computer (it reads the access code from
BIOME's own settings file, read only). It never touches the sound engine directly. Standard library only.
"""

from __future__ import annotations

import argparse
import http.client
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from biome.config import user_settings_path  # noqa: E402
from biome.visualiser.app import local_code  # noqa: E402

COOKIE = "biome_remote"
REPORT = Path.home() / "BIOME" / "logs" / "heavy-run.txt"
DIAGNOSTICS = Path.home() / "BIOME" / "logs" / "diagnostics.txt"
FREEZE = 1.0                     # PRISM operation index 1 = Freeze (see biome/instruments/prism.py)


class Remote:
    def __init__(self, code: str, host: str = "127.0.0.1", port: int = 8765):
        self.code, self.host, self.port, self.cookie = code, host, port, ""

    def _req(self, method: str, path: str, body=None):
        conn = http.client.HTTPConnection(self.host, self.port, timeout=4.0)
        try:
            headers = {"Content-Type": "application/json"}
            if self.cookie:
                headers["Cookie"] = f"{COOKIE}={self.cookie}"
            conn.request(method, path, body=json.dumps(body).encode() if body is not None else None,
                         headers=headers)
            r = conn.getresponse()
            return r.status, r.getheader("Set-Cookie") or "", r.read(3_000_000)
        finally:
            conn.close()

    def login(self) -> bool:
        status, cookie, _ = self._req("POST", "/login", {"code": self.code})
        if status == 200 and cookie.startswith(f"{COOKIE}="):
            self.cookie = cookie.split(";", 1)[0].split("=", 1)[1]
            return True
        return False

    def state(self) -> dict:
        status, _, raw = self._req("GET", "/state")
        if status == 401 and self.login():
            status, _, raw = self._req("GET", "/state")
        return json.loads(raw) if status == 200 else {}

    def command(self, name: str, *args) -> bool:
        try:
            status, _, _ = self._req("POST", "/command", {"name": name, "args": list(args)})
            return status == 200
        except (OSError, http.client.HTTPException):
            return False


def say(text: str) -> None:
    line = f"{time.strftime('%H:%M:%S')} {text}"
    print(line, flush=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    with open(REPORT, "a") as f:
        f.write(line + "\n")


def tail(path: Path, n: int) -> list[str]:
    try:
        return path.read_text(errors="replace").splitlines()[-n:]
    except OSError:
        return []


def positions(st: dict, ids) -> dict:
    return {p["id"]: p["pos"] for p in st.get("params", []) if isinstance(p, dict) and p.get("id") in ids}


def run_look(rem: Remote, look: str, minutes: float, abort_dsp: float, saved: dict) -> bool:
    """One look for `minutes`. False if it stopped early because the sound was in trouble."""
    say(f"== Look {look}: {minutes:g} minutes")
    rem.command("visuals_look", look)
    st = rem.state()
    if st.get("visuals") != "on":
        rem.command("visuals_start")
        time.sleep(8)
    scenes = [i for i, s in enumerate(st.get("scenes", [])) if len(s) > 3 and s[3]]
    if not scenes:
        say("No saved scenes with content: playing what is already running.")
    def prepare() -> None:
        """All instruments playing, PRISM in front with every band on Freeze, old values remembered."""
        st = rem.state()
        playing = {m[0] for m in st.get("mix", [])}
        for inst in st.get("instruments", []):            # all five playing, as in Roy's heavy case
            if inst[0] not in playing:
                rem.command("toggle_player", inst[0])
                time.sleep(3)
        ops = [f"prism.op_{band}" for band in range(1, 9)]
        st = rem.state()
        if not positions(st, ops):                        # PRISM's controls exist only while it is in front
            rem.command("mix", "prism", "front")
            time.sleep(3)
            st = rem.state()
        for pid, pos in positions(st, ops + ["fx.reverb", "fx.delay_feedback"]).items():
            saved.setdefault(pid, pos)                    # the first value seen is the one to put back
        for pid in ops:                                   # PRISM: Freeze on all eight bands
            rem.command("set", pid, FREEZE)

    prepare()
    end = time.monotonic() + minutes * 60.0
    next_scene, scene_i = time.monotonic(), 0
    next_sweep, sweep_i = time.monotonic() + 10.0, 0
    next_sample = time.monotonic()
    hot = 0
    peaks = []
    while time.monotonic() < end:
        now = time.monotonic()
        if scenes and now >= next_scene:
            rem.command("scene_recall", scenes[scene_i % len(scenes)])
            say(f"scene recall {scenes[scene_i % len(scenes)]}")
            scene_i += 1
            next_scene = now + 180.0
            time.sleep(25)                                    # let the fade and the instruments settle
            prepare()
            continue
        if now >= next_sweep:                                 # a fast sweep every ~20 s, alternating
            name, top = (("fx.reverb", 1.0), ("fx.delay_feedback", 0.85))[sweep_i % 2]
            sweep_i += 1
            saved.setdefault(name, positions(rem.state(), [name]).get(name, 0.0))
            for k in list(range(0, 11)) + list(range(10, -1, -1)):
                rem.command("set", name, top * k / 10.0)
                time.sleep(0.3)
            next_sweep = time.monotonic() + 14.0
            continue
        if now >= next_sample:
            next_sample = now + 5.0
            try:
                dsp = rem.state().get("dsp", [0, 0])
                peaks.append(dsp[1])
                hot = hot + 1 if dsp[0] > abort_dsp else 0
            except (OSError, http.client.HTTPException, ValueError):
                pass
            if hot >= 6:
                say(f"DSP average above {abort_dsp:.0f}% for 30 s: stopping this run early.")
                return False
        time.sleep(0.5)
    time.sleep(40)                                            # diagnostics.txt is rewritten every 30 s
    say(f"-- Results for Look {look} (my own 5 s samples: highest peak {max(peaks or [0]):.0f}%, "
        f"{sum(1 for p in peaks if p > 100)} over 100%)")
    for line in tail(DIAGNOSTICS, 12):
        if line.startswith(("BIOME diagnostics", "Internal", "Running", "Last 5", "Last 15", "Audio reopens")):
            say("   " + line)
    say("   visuals.log, last lines:")
    for line in tail(user_settings_path("macos" if sys.platform == "darwin" else "linux").parent / "visuals.log", 6):
        say("   " + line)
    return True


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--minutes", type=float, default=15.0, help="per look (default 15)")
    ap.add_argument("--looks", default="tide,light", help="comma separated (default tide,light)")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--abort-dsp", type=float, default=90.0, help="stop early if DSP average stays above this")
    args = ap.parse_args(argv)
    code = local_code("127.0.0.1")
    if not code:
        print("Could not read BIOME's access code from its settings. Is BIOME set up on this computer?")
        return 1
    rem = Remote(code, port=args.port)
    if not rem.login():
        print("BIOME's phone page did not accept the code, or BIOME is not running (and its page on).")
        return 1
    before = rem.state()
    if not before:
        print("BIOME did not answer.")
        return 1
    saved: dict = {}
    look0, was_on = before.get("visuals_look", "light"), before.get("visuals") == "on"
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    say(f"Heavy run starts: BIOME {before.get('version')}, looks {args.looks}, {args.minutes:g} min each")
    try:
        for look in [x.strip() for x in args.looks.split(",") if x.strip()]:
            if not run_look(rem, look, args.minutes, args.abort_dsp, saved):
                break
    finally:
        for pid, pos in saved.items():
            rem.command("set_position", pid, float(pos))
        rem.command("visuals_look", look0)
        if not was_on:
            rem.command("visuals_stop")
        say("Heavy run finished: Look and settings put back"
            + ("; visuals stopped." if not was_on else "."))
    return 0


if __name__ == "__main__":
    sys.exit(main())
