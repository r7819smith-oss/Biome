"""Fresh screenshots of BIOME's window for the manual, without sound or hardware.

Runs the real window offscreen with a fake audio engine and fake controllers (from the
tests), plays a little MYCELIUM and SEDIMENT, and saves pages to /tmp/shots/out:
    python3.12 -I docs/manual/screenshots.py 1280 800
Uses a throwaway HOME (/tmp/shots/home) so real settings and samples are never touched.
"""
import os, sys, time, random
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["HOME"] = "/tmp/shots/home"
os.makedirs("/tmp/shots/home/Music/BIOME Samples", exist_ok=True)
from pathlib import Path
REPO = str(Path(__file__).resolve().parents[2])
sys.path[:0] = [REPO, REPO + "/tests"]
os.chdir(REPO)
from PySide6.QtWidgets import QApplication
from biome.config import load_config
from biome.core.control import ControlThread
from biome.hal.controllers import load_profiles
from biome.hal.events import ControlEvent
from biome.hal.midi import MidiManager
from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
from test_bed import LaneFake
from biome.ui.window import MainWindow

OUT = "/tmp/shots/out"
os.makedirs(OUT, exist_ok=True)
W, H = int(sys.argv[1]) if len(sys.argv) > 1 else 1000, int(sys.argv[2]) if len(sys.argv) > 2 else 600
app = QApplication([])
engine = LaneFake()
control = ControlThread(load_config(), engine=engine,
                        midi=MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS), profiles=load_profiles()))
control.start()
from biome.web.server import WebRemote
from biome.hal.updates import Updater
from biome.config import user_settings_path, detect_platform
cfg = load_config()
remote = WebRemote.from_config(control, cfg)
updater = Updater(cfg, user_settings_path(detect_platform()))
win = MainWindow(control, remote=remote, updater=updater)
win.resize(W, H); win.show()

def pump(s=0.3):
    end = time.monotonic() + s
    while time.monotonic() < end:
        app.processEvents(); time.sleep(0.01)
    win.refresh(); app.processEvents()

def shot(name):
    pump(0.4)
    win.grab().save(f"{OUT}/{name}.png"); print("saved", name)

def ev(device, kind, control_, value=0, x=None, y=None):
    control.session.handle(ControlEvent(device, kind, control_, value, x, y))

LPP = "Launchpad Pro MK3"
pump(1)
win._show_page("instruments"); shot("home")
win._show_page(None)
control.command("select_instrument", "mycelium", False); pump(2.5)
control.command("preset_recall", "Glass garden"); pump(1)
random.seed(3)
for sp in range(5):
    ev(LPP, "press", f"track_select_{sp+1}"); pump(0.05)
    for _ in range(3):
        x, y = random.randrange(8), random.randrange(8)
        control.command("touch", "pad", (x, y, True)); pump(0.05)
        control.command("touch", "pad", (x, y, False)); pump(0.05)
    ev(LPP, "release", f"track_select_{sp+1}")
pump(14)
shot("mycelium-field")
win.toggle_controls(); pump(0.5)
shot("mycelium-controls")
win.show_tab("Drone") if "Drone" in win.tab_buttons else None
shot("mycelium-controls-drone")
win.toggle_controls()
win._show_page("presets"); shot("mycelium-presets"); win._show_page(None)
# SEDIMENT in front, MYCELIUM in the background
control.command("select_instrument", "sediment", True); pump(2.5)
for i in range(400):
    engine.report(abs(random.gauss(0.3, 0.2)), random.random())
    if i % 40 == 0: pump(0.05)
pump(3)
for (x, y) in ((2, 1), (5, 3)):
    ev(LPP, "press", "pad", 100, x, y); pump(0.1)
pump(2)
shot("sediment-picture")
win.toggle_controls(); pump(0.5); shot("sediment-controls"); win.toggle_controls()
win._show_page("instruments"); shot("instruments-bed"); win._show_page(None)
win._show_page("system"); shot("system"); win._show_page(None)
win._show_page("samples"); pump(2); shot("samples-grid"); win._show_page(None)

# ORBITAL and RESONANCE pictures (0.8.1 manual)
control.command("select_instrument", "orbital", False); pump(2.5)
random.seed(5)
for _ in range(6):
    x, y = random.randrange(8), random.randrange(8)
    ev(LPP, "press", "pad", 90, x, y); pump(0.1); ev(LPP, "release", "pad", 0, x, y); pump(0.1)
pump(6)
shot("orbital-picture")
control.command("select_instrument", "resonance", False); pump(2.5)
for (x, y) in ((1, 1), (3, 5), (5, 2), (6, 6), (2, 4)):
    ev(LPP, "press", "pad", 100, x, y); pump(0.1); ev(LPP, "release", "pad", 0, x, y); pump(0.2)
shot("resonance-picture")
win.close(); control.stop()
