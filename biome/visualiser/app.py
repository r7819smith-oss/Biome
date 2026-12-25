"""The visualiser window (PySide6) and its command line. See __init__.py."""

from __future__ import annotations

import argparse
import getpass
import math
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from .. import __version__
from .feed import DEFAULT_PORT, Feed
from .characters import approach
from .guard import Guard
from .model import Model

FPS = 30
LIGHT_FPS = 20              # the Light look never asks for more
CPU_CAP = 0.50              # of one core, averaged over CPU_WINDOW_S: above it the frame rate steps down
CPU_WINDOW_S = 10.0
FPS_STEPS = (30, 20, 15)    # never below 15: slower looks jerky (0.10.66a1)
CPU_STEP_DOWN = 0.55        # two windows in a row above this before stepping down
CALM_FPS = 10               # while a scene change is being made (the heavy moment for the sound)
CANVAS = (640, 360)         # 0.10.65a1 (was 960x540: the Late 2014 mini could not keep up); drawn here, then scaled to the window: cost does not grow with the screen
PIDFILE = Path(os.environ.get("BIOME_HOME", Path.home() / "BIOME")) / "run" / "visuals.pid"


def parse(argv=None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="python -m biome.visualiser",
                                description="Optional audience picture; reads BIOME's phone page, changes nothing.")
    p.add_argument("--host", default="127.0.0.1", help="where BIOME runs (default: this computer)")
    p.add_argument("--port", type=int, default=DEFAULT_PORT)
    p.add_argument("--code", default="", help="BIOME's access code (default on the same computer: read from BIOME's settings; or BIOME_VIS_CODE; or typed)")
    p.add_argument("--fullscreen", action="store_true", help="fill the screen (Esc or Q quits)")
    p.add_argument("--auto", action="store_true",
                   help="used by BIOME's Show visuals button: full screen on a second screen if there is one, else a window")
    p.add_argument("--no-top", action="store_true", help="do not keep the window above other windows")
    p.add_argument("--screen", type=int, default=-1, help="screen number for --fullscreen (default: the last one)")
    p.add_argument("--fps", type=int, default=FPS, help=f"frame cap (default {FPS})")
    p.add_argument("--dsp-limit", type=float, default=60.0, help="quit when BIOME's DSP stays above this %% for 5 s")
    p.add_argument("--save-frame", default="", metavar="FILE", help="testing: save one picture to FILE after 4 s")
    p.add_argument("--stop", action="store_true", help="stop a running visualiser and exit")
    return p.parse_args(argv)


def local_code(host: str) -> str:
    """With BIOME on this same computer, read the access code from BIOME's own settings file
    (read only), so a gig needs no typing. Another computer: the code must be given."""
    if host not in ("127.0.0.1", "localhost", "::1"):
        return ""
    try:
        import json

        from ..config import user_settings_path
        data = json.loads(user_settings_path("macos" if sys.platform == "darwin" else "linux").read_text())
        return str(data.get("web", {}).get("code") or "")
    except (OSError, ValueError, AttributeError):
        return ""


def stop_running() -> int:
    """The kill switch from outside: `python -m biome.visualiser --stop`."""
    try:
        pid = int(PIDFILE.read_text().strip())
    except (OSError, ValueError):
        print("No visualiser is running.")
        return 0
    cmd = subprocess.run(["ps", "-p", str(pid), "-o", "command="], capture_output=True, text=True).stdout
    if "biome.visualiser" not in cmd:
        PIDFILE.unlink(missing_ok=True)
        print("No visualiser is running.")
        return 0
    os.kill(pid, signal.SIGTERM)
    print(f"Asked the visualiser (PID {pid}) to quit.")
    return 0


def main(argv=None) -> int:
    args = parse(argv)
    if args.stop:
        return stop_running()

    code = args.code or os.environ.get("BIOME_VIS_CODE", "") or local_code(args.host)
    if not code:
        code = getpass.getpass("BIOME access code (System page): ")
    feed = Feed(code, args.host, args.port, interval=0.125)
    if not feed.login():
        print(feed.problem or f"Cannot reach BIOME at {args.host}:{args.port}. Is BIOME running with the phone page on?",
              file=sys.stderr)
        return 1

    try:
        os.nice(19)                       # lowest CPU priority: the sound comes first
    except OSError:
        pass

    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtGui import QColor, QImage, QPainter
    from .render import paint
    from PySide6.QtWidgets import QApplication, QWidget

    guard = Guard(dsp_limit=args.dsp_limit)
    model = Model()
    box = {"state": None}                 # latest reply, handed to the GUI thread

    def on_state(state):
        box["state"] = (time.monotonic(), state)

    feed.on_state = on_state
    feed.start()

    app = QApplication.instance() or QApplication(sys.argv[:1])
    canvas = QImage(*CANVAS, QImage.Format.Format_RGB32)
    shown = QImage(*CANVAS, QImage.Format.Format_RGB32)      # 0.10.89a1: the canvas lifted for a projector (the canvas itself keeps the trails)
    stopping = {"flag": False, "why": ""}

    def request_stop(why: str):
        if not stopping["flag"]:
            stopping.update(flag=True, why=why)

    class View(QWidget):
        def __init__(self):
            super().__init__()
            self.setWindowTitle("BIOME visualiser")
            self.setStyleSheet("background:black")
            self.setCursor(Qt.CursorShape.BlankCursor)

        def keyPressEvent(self, event):
            if event.key() in (Qt.Key.Key_Escape, Qt.Key.Key_Q):
                request_stop("closed from the keyboard")
            elif event.key() == Qt.Key.Key_T:           # squiggles on or off, this window only
                model.local_threads = "off" if model.tide.threads_on else "on"
                print(f"Squiggles (this window only): {model.local_threads}", flush=True)
            elif event.key() == Qt.Key.Key_L:          # a local look change; BIOME's buttons set the shared one
                model.local_look = "characters" if model.active_look == "tide" else "tide"
                print(f"Look (this window only): {model.local_look}", flush=True)

        def closeEvent(self, event):
            request_stop("window closed")

        def paintEvent(self, _event):
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)    # no pixel stepping when scaled up
            p.fillRect(self.rect(), Qt.GlobalColor.black)
            if model.have_state:
                w, h = self.width(), self.height()
                scale = min(w / CANVAS[0], h / CANVAS[1])
                tw, th = int(CANVAS[0] * scale), int(CANVAS[1] * scale)
                p.drawImage(self.rect().adjusted((w - tw) // 2, (h - th) // 2, -(w - tw) // 2, -(h - th) // 2), shown if model.boost > 0.0 else canvas)
            if seen["stale"] and not guard.waiting:             # BIOME was updated: say so, small, until it is restarted
                p.setPen(QColor(200, 170, 110))
                f = p.font()
                f.setPixelSize(max(12, self.height() // 45))
                p.setFont(f)
                p.drawText(self.rect().adjusted(0, 0, 0, -self.height() // 20), Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom,
                           f"old picture ({__version__}), BIOME is {seen['version']}: tap Stop visuals, then Show visuals")
            if guard.waiting:                       # 0.10.73a1: BIOME went quiet (a restart?): say so, small and quiet
                p.setPen(QColor(150, 150, 160))
                f = p.font()
                f.setPixelSize(max(12, self.height() // 40))
                p.setFont(f)
                p.drawText(self.rect().adjusted(0, 0, 0, -self.height() // 20), Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom,
                           "waiting for BIOME")
            p.end()

    view = View()
    started = time.monotonic()
    timer = QTimer()
    timer.setTimerType(Qt.TimerType.PreciseTimer)      # steady frame spacing: motion looks even
    interval = {"ms": 0}

    gov = {"over": 0, "wait": False, "step": 0, "t": time.monotonic(), "cpu": time.process_time(), "below": 0.0}

    def govern(now: float) -> None:
        """Keep the visualiser's own CPU under CPU_CAP of one core by stepping the frame rate down; step back up
        only if that would still be comfortably under the cap (the cost scales with the frame rate)."""
        if now - gov["t"] < CPU_WINDOW_S:
            return
        used = (time.process_time() - gov["cpu"]) / (now - gov["t"])
        gov.update(t=now, cpu=time.process_time())
        if gov["wait"]:                    # a step needs one whole window to show its effect
            gov["wait"] = False
            return
        if used > CPU_STEP_DOWN and gov["step"] < len(FPS_STEPS) - 1:
            gov["over"] += 1
            gov["below"] = 0.0
            if gov["over"] >= 2:
                gov.update(step=gov["step"] + 1, over=0, wait=True)
                print(f"Visualiser using {used * 100:.0f}% of a core: frame cap now {FPS_STEPS[gov['step']]}", flush=True)
        elif gov["step"] > 0 and used * FPS_STEPS[gov["step"] - 1] / FPS_STEPS[gov["step"]] < 0.8 * CPU_CAP:
            gov["over"] = 0
            gov["below"] += CPU_WINDOW_S
            if gov["below"] >= 60.0:
                gov["step"] -= 1
                gov["below"] = 0.0
                print(f"Visualiser CPU is low: frame cap now {FPS_STEPS[gov['step']]}", flush=True)
        else:
            gov["over"] = 0
            gov["below"] = 0.0

    dim = {"v": 1.0}
    seen = {"version": "", "stale": False}      # 0.10.79a1: a visualiser left open across a deploy keeps its old code
    stats = {"last": None, "gaps": [], "ms": [], "report": time.monotonic(), "cpu": time.process_time()}

    def frame():
        now = time.monotonic()
        if stats["last"] is not None:
            stats["gaps"].append((now - stats["last"]) * 1000.0)
        stats["last"] = now
        if now - stats["report"] > 60.0 and stats["gaps"]:         # one line a minute in visuals.log: is it even?
            gaps, ms = sorted(stats["gaps"]), sorted(stats["ms"] or [0.0])
            print("frames %d: spacing median %.0f ms, p95 %.0f ms, max %.0f ms; draw median %.1f ms, p95 %.1f ms; "
                  "threads %d, fps scale %.2f, BIOME DSP %s, cpu %.0f%% of one core, look %s, frame cap %d, visualiser %s" % (
                      len(gaps), gaps[len(gaps) // 2], gaps[int(len(gaps) * .95)], gaps[-1],
                      ms[len(ms) // 2], ms[int(len(ms) * .95)], model.tide.live_count(),
                      model.tide.fps_scale, "shed" if model.tide.dsp_shed else "ok",
                      100.0 * (time.process_time() - stats["cpu"]) / max(1e-3, now - stats["report"]),
                      "light" if model.light else model.active_look, FPS_STEPS[gov["step"]], __version__), flush=True)
            stats.update(gaps=[], ms=[], report=now, cpu=time.process_time())
        got = box["state"]
        if got is not None:
            box["state"] = None
            guard.update(got[0], got[1])
            if got[1] is not None:
                model.feed(now, got[1])
                theirs = str(got[1].get("version") or "")
                if theirs and theirs != seen["version"]:
                    seen["version"] = theirs
                    seen["stale"] = theirs != __version__
                    if seen["stale"]:
                        print(f"This visualiser is {__version__} but BIOME is {theirs}: tap Stop visuals, then Show visuals "
                              "to get the new picture.", flush=True)
        if feed.problem:
            request_stop(feed.problem)
        guard.tick(now)
        if guard.reason:
            request_stop(guard.reason)
        if stopping["flag"]:
            timer.stop()
            app.quit()
            return
        slow = model.tide.fps_scale * (0.67 if model.tide.dsp_shed else 1.0) if model.active_look == "tide" else 1.0     # the tide sheds frames if it struggles
        govern(now)
        # the lowest of: the frame cap (CPU governor, Light look) and what the self-throttle allows; they do not multiply
        cap = min(60, args.fps) * slow
        cap = min(cap, FPS_STEPS[gov["step"]], LIGHT_FPS if model.light else 60)
        want = int(1000 / (CALM_FPS if guard.calm(now) else max(1.0, cap)))
        if want != interval["ms"]:
            interval["ms"] = want
            timer.setInterval(want)
        model.step(now)
        paint(canvas, model, now)
        dim["v"] = approach(dim["v"], 0.3 if guard.waiting else 1.0, 1.0 / max(1.0, 1000.0 / max(1, interval["ms"])),
                            4.0 if guard.waiting else 1.5)         # fades down slowly while BIOME is away, back up when it returns
        if dim["v"] < 0.995:
            dp = QPainter(canvas)
            dp.fillRect(canvas.rect(), QColor(0, 0, 0, int(255 * (1.0 - dim["v"]))))
            dp.end()
        if model.boost > 0.0:
            lp = QPainter(shown)
            lp.drawImage(0, 0, canvas)
            lp.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
            lp.setOpacity(model.boost)
            lp.drawImage(0, 0, canvas)
            lp.end()
        if model.active_look == "tide":
            model.tide.timed((time.monotonic() - now) * 1000.0)
            stats["ms"].append((time.monotonic() - now) * 1000.0)
        if args.save_frame and now - started > 4.0 and not stopping.get("saved"):
            stopping["saved"] = True
            canvas.save(args.save_frame)
        view.update()

    timer.timeout.connect(frame)
    signal.signal(signal.SIGINT, lambda *_: request_stop("Ctrl-C"))
    signal.signal(signal.SIGTERM, lambda *_: request_stop("asked to stop"))
    PIDFILE.parent.mkdir(parents=True, exist_ok=True)
    keep_awake = None
    if sys.platform == "darwin":                      # 0.10.73a1 (gig): the screen must not sleep while the picture runs
        try:
            keep_awake = subprocess.Popen(["caffeinate", "-d", "-i", "-w", str(os.getpid())],
                                          stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            keep_awake = None
    PIDFILE.write_text(str(os.getpid()))

    if not args.no_top:
        # 0.10.75a1 (Roy): always the front window, so BIOME's own window coming up after a restart never covers it.
        # "Stays on top" lifts it above other programs' windows without taking the keyboard from them.
        view.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        lift = QTimer()
        lift.setInterval(3000)
        lift.timeout.connect(view.raise_)             # raise only: it never calls activateWindow, so no focus is taken
        lift.start()
    screens = app.screens()
    if args.auto and len(screens) > 1:
        args.fullscreen = True
    if args.fullscreen:
        screen = screens[args.screen] if 0 <= args.screen < len(screens) else screens[-1]
        view.setScreen(screen)
        view.setGeometry(screen.geometry())
        view.showFullScreen()
    else:
        view.resize(1280, 720)
        view.show()
    frame()
    timer.start()
    print(f"BIOME visualiser {__version__} running. Esc or Q in its window, Ctrl-C here, or `python -m biome.visualiser --stop` quits it.")
    try:
        app.exec()
    finally:
        feed.stop()
        if keep_awake is not None:
            keep_awake.terminate()
        try:
            if PIDFILE.read_text().strip() == str(os.getpid()):
                PIDFILE.unlink()
        except OSError:
            pass
    print(f"Visualiser stopped: {stopping['why'] or 'finished'}.")
    return 0 if not guard.reason and not feed.problem else 2
