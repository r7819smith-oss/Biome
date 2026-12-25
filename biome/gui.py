"""Start BIOME with its window (milestone 0E): `./run_mac.sh` or `./run_mac.sh gui`.

The Qt main thread runs the window. A separate control thread (biome/core/control.py)
runs the audio engine and controllers. Closing the window, Ctrl-C in Terminal or a
quit request all release the voices, fade out, stop the audio server and return the
controllers to their normal modes.
"""

import signal
import sys


def run(config: dict, device: str | None = None, fullscreen: bool | None = None) -> int:
    try:
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QApplication
    except ImportError:
        print("The window needs PySide6, which is not installed (it needs macOS 14 or "
              "later). Run ./setup_mac.sh to install it, or use './run_mac.sh play' to play "
              "BIOME without the window.")
        return 1
    from .core.control import ControlThread
    from .ui.window import MainWindow
    from .config import detect_platform, user_settings_path
    from .hal.updates import OK_AFTER_S, Updater
    from .web.server import WebRemote
    from .runtime import STATUS_NAME, StatusFile, run_dir

    status = StatusFile(run_dir(config) / STATUS_NAME, log=lambda text: print(text, flush=True))
    status.update()                                       # AD-51: "starting"
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setApplicationName("BIOME")
    control = ControlThread(config, device, log=lambda text: print(text, flush=True))
    control.start()
    from .visualiser.launcher import VisualiserLauncher
    visuals = VisualiserLauncher(dsp=lambda: control.snapshot().dsp_avg,          # Show visuals button
                                 log_path=user_settings_path(detect_platform()).parent / "visuals.log",
                                 log=lambda text: print(text, flush=True),
                                 look=str(config.get("visuals", {}).get("look", "light")),
                                 busy=str(config.get("visuals", {}).get("busy", "normal")),
                                 intensity=str(config.get("visuals", {}).get("intensity", "normal")),
                                 threads=str(config.get("visuals", {}).get("threads", "on")),
                                 brightness=str(config.get("visuals", {}).get("brightness", "normal")),
                                 before=str(config.get("visuals", {}).get("before", "")),
                                 save=lambda key, value: control.command("save_settings", {"visuals": {key: value}}))
    remote = WebRemote.from_config(control, config, visuals=visuals)      # phone and iPad page (WEB-A)
    updater = Updater(config, user_settings_path(detect_platform()),     # UPD-A
                      log=lambda text: print(text, flush=True))
    window = MainWindow(control, max_fps=config["ui"]["max_fps"],
                        show_picture=config["ui"].get("show_picture", True), remember=True,
                        remote=remote, updater=updater, visuals=visuals)
    if fullscreen if fullscreen is not None else config["ui"]["fullscreen"]:
        window.showFullScreen()
    else:
        window.show()

    # Ctrl-C in Terminal: Qt's event loop does not see Python signals by itself, so a
    # short timer lets Python run its handler, which asks Qt to quit.
    def ask_quit(*_):
        app.quit()
    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, ask_quit)
    tick = QTimer()
    tick.timeout.connect(lambda: status.follow(
        control.snapshot(), remote.port if remote is not None and remote.running else None))
    tick.start(200)
    if updater.available:
        # The window has been open a few seconds: this release started properly (the
        # update helper waits for this), then the startup check for a newer build.
        QTimer.singleShot(int(OK_AFTER_S * 1000), updater.confirm_started)
        if updater.check_at_start and updater.enabled and updater.has_key:
            QTimer.singleShot(15000, updater.check)

    print("BIOME window open. Close it (or press Ctrl-C here) to quit.", flush=True)
    try:
        app.exec()
    finally:
        visuals.close()                  # a visualiser BIOME started closes with it
        tick.stop()
        status.update(state="stopping")
        window.timer.stop()
        remote.stop()
        print("Releasing voices, fading out and stopping...", flush=True)
        control.stop()
        status.remove()
        print("Stopped. Controllers are back in their normal modes.", flush=True)
    return 0
