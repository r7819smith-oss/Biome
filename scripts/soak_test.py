"""Developer soak test (0F): BIOME's control thread and real audio server under steady,
simulated playing for a number of minutes.

    .venv/bin/python scripts/soak_test.py --minutes 30 [--window]

Simulated Launchpad and Launch Control messages arrive from a separate thread, as real
MIDI does, and press pads, apply pressure, turn encoders, move faders, toggle mute and
(since 1B) now and then switch instrument with the Launchpad selector, mostly back to the
test voice. Since 1E the "screen" also acts every few seconds, as the window would:
recalling presets, default settings, input gain, the hold-to-play note and switching
instrument from the home screen.
Every 30 seconds it prints the audio load, late messages, control-loop delay, memory
and the number of synths in the server. At the end it releases everything and checks
that no synths are left over and the server reported no errors.

Since 2F, `--autonomous` instead chooses MYCELIUM, plants one organism of each species
and then leaves it alone (no MIDI, no screen), as Roy might leave it growing for an
hour. It also reports the population and output level, and checks that the field stays
within its limits, keeps living and keeps sounding.

Since SG-F, `--autonomous` plants all eight species with Mist and Bloom on grains, and
once a minute flips a species' Synth/Grains switch or gives a species another demo
sound, so sounds are loaded and freed all along; it checks the number of sounds in the
server stays bounded.

Since SD-F, `--sediment` plays SEDIMENT instead: a slowly changing tone is written into
the input (the cloud has no microphone), and the simulated hands press and hold pads,
loop between two pads, keep and forget fossils, play fossil buttons, turn every knob,
move the faders, tap Shift and latch layers, while the "screen" recalls SEDIMENT's
factory presets and touches the picture. Its sample folder, settings and presets are
in a temporary folder. It checks the layers, fossils and synths stay bounded.

Since OR-A, `--orbital` plays ORBITAL: the simulated hands place objects, select
them, Clear and remove them, turn every knob and move the faders, while the "screen"
taps the picture and changes gravity and simulation speed. It checks there are never
more than eight objects and the synths stay bounded.

Since RS-F, `--resonance` plays RESONANCE in front with MYCELIUM in the background, and
every 90 seconds swaps in ORBITAL (RESONANCE becomes the background) and back: the simulated
hands strike, change materials, silence, toggle Coupling, Quantise, loop length, Rhythm mode
(Shift + Record), Record the loop and turn every knob; the "screen" taps the chips and sets
Development. It checks the synths stay bounded and nothing is left over.

Plays sound at a low level (master -30 dB): turn monitoring down. Real controllers are
not used, so it can run while they are unplugged.
"""

import argparse
import random
import resource
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import mido  # noqa: E402

from biome.config import load_config  # noqa: E402
from biome.core.control import ControlThread  # noqa: E402
from biome.hal.controllers import load_profiles  # noqa: E402
from biome.hal.midi import MidiManager  # noqa: E402
from biome.engine.engine import AudioEngine  # noqa: E402

LPP = "Launchpad Pro MK3 LPProMK3 MIDI"
LCX_IN, LCX_OUT = "LCXL3 9 DAW Out", "LCXL3 9 DAW In"


class Port:
    def __init__(self, callback=None):
        self.callback = callback
        self.sent = 0

    def send(self, msg):
        self.sent += 1

    def close(self):
        self.callback = None


class SimulatedBackend:
    def __init__(self):
        self.inputs = {}

    def input_names(self):
        return [LPP, LCX_IN]

    def output_names(self):
        return [LPP, LCX_OUT]

    def open_input(self, name, callback):
        self.inputs[name] = Port(callback)
        return self.inputs[name]

    def open_output(self, name):
        return Port()


def player(backend, stop, rng):
    held = []
    while not stop.is_set():
        lpp, lcx = backend.inputs.get(LPP), backend.inputs.get(LCX_IN)
        if not (lpp and lpp.callback and lcx and lcx.callback):
            time.sleep(0.1)
            continue
        r = rng.random()
        if r < 0.25 or not held:
            note = 11 + 10 * rng.randrange(8) + rng.randrange(8)
            lpp.callback(mido.Message("note_on", note=note, velocity=rng.randrange(1, 128)))
            held.append(note)
        elif r < 0.45:
            note = held.pop(rng.randrange(len(held)))
            lpp.callback(mido.Message("note_on", note=note, velocity=0))
        elif r < 0.75:
            lpp.callback(mido.Message("polytouch", note=rng.choice(held), value=rng.randrange(128)))
        elif r < 0.9:
            cc = 77 + rng.randrange(8)                      # relative top-row encoders
            lcx.callback(mido.Message("control_change", channel=15, control=cc,
                                      value=64 + rng.choice((-3, -1, 1, 3))))
        elif r < 0.993:
            lcx.callback(mido.Message("control_change", channel=15, control=5,   # fader 1
                                      value=rng.randrange(128)))
        elif r < 0.996:
            for value in (127, 0):                           # mute button press and release
                lcx.callback(mido.Message("control_change", channel=0, control=52, value=value))
        else:                                                # selector (top_1, CC 91), then
            for note in held:                                # a top-row pad
                lpp.callback(mido.Message("note_on", note=note, velocity=0))
            held.clear()
            lpp.callback(mido.Message("control_change", control=91, value=127))
            lpp.callback(mido.Message("control_change", control=91, value=0))
            x = 0 if rng.random() < 0.6 else rng.randrange(6)
            lpp.callback(mido.Message("note_on", note=81 + x, velocity=100))
            lpp.callback(mido.Message("note_on", note=81 + x, velocity=0))
        while len(held) > 10:
            lpp.callback(mido.Message("note_on", note=held.pop(0), velocity=0))
        time.sleep(rng.uniform(0.005, 0.05))
    for note in held:
        backend.inputs[LPP].callback(mido.Message("note_on", note=note, velocity=0))


def sediment_player(backend, stop, rng):
    """SD-F: simulated hands on SEDIMENT (Pro MK3 programmer-mode notes and CCs, Launch
    Control XL 3 DAW mode, as in config/controllers)."""
    held = []
    while not stop.is_set():
        lpp, lcx = backend.inputs.get(LPP), backend.inputs.get(LCX_IN)
        if not (lpp and lpp.callback and lcx and lcx.callback):
            time.sleep(0.1)
            continue
        cc = lambda port, n, v, ch=0: port.callback(
            mido.Message("control_change", channel=ch, control=n, value=v))
        r = rng.random()
        if r < 0.2 or not held:
            note = 11 + 10 * rng.randrange(8) + rng.randrange(8)
            lpp.callback(mido.Message("note_on", note=note, velocity=rng.randrange(20, 128)))
            held.append(note)
        elif r < 0.27:                                   # a second pad in the same row: loop
            row = held[-1] // 10
            note = row * 10 + 1 + rng.randrange(8)
            lpp.callback(mido.Message("note_on", note=note, velocity=90))
            held.append(note)
        elif r < 0.45:
            note = held.pop(rng.randrange(len(held)))
            lpp.callback(mido.Message("note_on", note=note, velocity=0))
        elif r < 0.6:
            lpp.callback(mido.Message("polytouch", note=rng.choice(held), value=rng.randrange(128)))
        elif r < 0.63:                                   # Shift while a pad plays: a fossil
            cc(lpp, 90, 127)
            cc(lpp, 90, 0)
        elif r < 0.66:                                   # a fossil button
            n = 101 + rng.randrange(8)
            cc(lpp, n, 127)
            time.sleep(rng.uniform(0.1, 1.0))
            cc(lpp, n, 0)
        elif r < 0.68:                                   # Shift + fossil button: forget it
            cc(lpp, 90, 127)
            n = 101 + rng.randrange(8)
            cc(lpp, n, 127)
            cc(lpp, n, 0)
            cc(lpp, 90, 0)
        elif r < 0.88:                                   # any of the 24 knobs
            lcx.callback(mido.Message("control_change", channel=15, control=77 + rng.randrange(24),
                                      value=64 + rng.choice((-4, -1, 1, 4))))
        elif r < 0.95:                                   # faders 1-7
            lcx.callback(mido.Message("control_change", channel=15, control=5 + rng.randrange(7),
                                      value=rng.randrange(128)))
        elif r < 0.97:                                   # Launch Control Shift tap
            cc(lcx, 63, 127, 6)
            cc(lcx, 63, 0, 6)
        elif r < 0.99:                                   # lower button: latch a layer
            n = 45 + rng.randrange(4)
            cc(lcx, n, 127)
            cc(lcx, n, 0)
        else:                                            # upper button: mute a layer
            n = 37 + rng.randrange(4)
            cc(lcx, n, 127)
            cc(lcx, n, 0)
        while len(held) > 6:
            lpp.callback(mido.Message("note_on", note=held.pop(0), velocity=0))
        time.sleep(rng.uniform(0.02, 0.15))
    for note in held:
        backend.inputs[LPP].callback(mido.Message("note_on", note=note, velocity=0))


def orbital_player(backend, stop, rng):
    """OR-A: simulated hands on ORBITAL (Pro MK3 programmer-mode notes, left_3 = CC 60
    for Clear; Launch Control XL 3 DAW mode, as in config/controllers)."""
    while not stop.is_set():
        lpp, lcx = backend.inputs.get(LPP), backend.inputs.get(LCX_IN)
        if not (lpp and lpp.callback and lcx and lcx.callback):
            time.sleep(0.1)
            continue
        r = rng.random()
        if r < 0.35:                                     # a pad: place or select
            note = 11 + 10 * rng.randrange(8) + rng.randrange(8)
            lpp.callback(mido.Message("note_on", note=note, velocity=rng.randrange(20, 128)))
            lpp.callback(mido.Message("note_on", note=note, velocity=0))
        elif r < 0.5:                                    # Clear, then a pad
            lpp.callback(mido.Message("control_change", control=60, value=127))
            lpp.callback(mido.Message("control_change", control=60, value=0))
            note = 11 + 10 * rng.randrange(8) + rng.randrange(8)
            lpp.callback(mido.Message("note_on", note=note, velocity=100))
            lpp.callback(mido.Message("note_on", note=note, velocity=0))
        elif r < 0.53:                                   # OR-B: Quantise (left_5 = CC 40)
            lpp.callback(mido.Message("control_change", control=40, value=127))
            lpp.callback(mido.Message("control_change", control=40, value=0))
        elif r < 0.6:                                    # OR-C: Shift (CC 90) + pad: forces
            note = 11 + 10 * rng.randrange(8) + rng.randrange(8)
            lpp.callback(mido.Message("control_change", control=90, value=127))
            lpp.callback(mido.Message("note_on", note=note, velocity=100))
            lpp.callback(mido.Message("note_on", note=note, velocity=0))
            lpp.callback(mido.Message("control_change", control=90, value=0))
        elif r < 0.66:                                   # OR-C: press harder (poly pressure)
            note = 11 + 10 * rng.randrange(8) + rng.randrange(8)
            lpp.callback(mido.Message("note_on", note=note, velocity=90))
            for value in (40, 90, 127, 60):
                lpp.callback(mido.Message("polytouch", note=note, value=value))
                time.sleep(0.05)
            lpp.callback(mido.Message("note_on", note=note, velocity=0))
        elif r < 0.72:                                   # OR-C: slot row, Duplicate, Orbit
            control = rng.choice((101, 102, 103, 104, 105, 106, 107, 108, 50, 30, 20))  # lock, Play
            lpp.callback(mido.Message("control_change", control=control, value=127))
            lpp.callback(mido.Message("control_change", control=control, value=0))
        elif r < 0.85:                                   # any of the 24 knobs
            lcx.callback(mido.Message("control_change", channel=15, control=77 + rng.randrange(24),
                                      value=64 + rng.choice((-4, -1, 1, 4))))
        else:                                            # faders 1-7
            lcx.callback(mido.Message("control_change", channel=15, control=5 + rng.randrange(7),
                                      value=rng.randrange(128)))
        time.sleep(rng.uniform(0.05, 0.6))


def resonance_player(backend, stop, rng):
    """RS-F: simulated hands on RESONANCE (Pro MK3 programmer-mode notes; left_3 Clear = CC 60,
    left_4 Duplicate = 50, left_5 Quantise = 40, left_6 Fixed Length = 30, left_7 Play/Freeze = 20,
    left_8 Record = 10, Shift = CC 90; Launch Control XL 3 knobs 77-100 and faders 5-11)."""
    cc = lambda dev, c, v: dev.callback(mido.Message("control_change", control=c, value=v))
    while not stop.is_set():
        lpp, lcx = backend.inputs.get(LPP), backend.inputs.get(LCX_IN)
        if not (lpp and lpp.callback and lcx and lcx.callback):
            time.sleep(0.1)
            continue
        r = rng.random()
        note = 11 + 10 * rng.randrange(8) + rng.randrange(8)
        if r < 0.5:                                      # strikes, some hard, some in quick runs
            for _ in range(rng.choice((1, 1, 1, 4))):
                lpp.callback(mido.Message("note_on", note=note, velocity=rng.randrange(20, 128)))
                lpp.callback(mido.Message("note_on", note=note, velocity=0))
                time.sleep(0.06)
        elif r < 0.56:                                   # Shift + pad: material
            cc(lpp, 90, 127)
            lpp.callback(mido.Message("note_on", note=note, velocity=100))
            lpp.callback(mido.Message("note_on", note=note, velocity=0))
            cc(lpp, 90, 0)
        elif r < 0.62:                                   # Clear, then a pad
            cc(lpp, 60, 127); cc(lpp, 60, 0)
            lpp.callback(mido.Message("note_on", note=note, velocity=100))
            lpp.callback(mido.Message("note_on", note=note, velocity=0))
        elif r < 0.68:                                   # press harder: bowing
            lpp.callback(mido.Message("note_on", note=note, velocity=90))
            for value in (40, 90, 127, 60):
                lpp.callback(mido.Message("polytouch", note=note, value=value))
                time.sleep(0.05)
            lpp.callback(mido.Message("note_on", note=note, velocity=0))
        elif r < 0.76:                                   # the left column buttons
            control = rng.choice((50, 40, 30, 20, 20, 10))
            cc(lpp, control, 127); cc(lpp, control, 0)
        elif r < 0.79:                                   # Shift + Record: Rhythm mode on/off
            cc(lpp, 90, 127); cc(lpp, 10, 127); cc(lpp, 10, 0); cc(lpp, 90, 0)
        elif r < 0.9:                                    # any of the 24 knobs
            cc(lcx, 77 + rng.randrange(24), 64 + rng.choice((-4, -1, 1, 4)))
        else:                                            # faders 1-7
            lcx.callback(mido.Message("control_change", channel=15, control=5 + rng.randrange(7),
                                      value=rng.randrange(128)))
        time.sleep(rng.uniform(0.05, 0.5))


class ResonanceWatch:
    """Follows the synths while RESONANCE, MYCELIUM and ORBITAL come and go (RS-F)."""

    # the output group, 16 objects and 16 more ending, MYCELIUM's field and ORBITAL's objects
    MAX_SYNTHS = 3 + 4 + 16 + 16 + 16 + 16 + 1 + 8 + 16 + 8

    def __init__(self):
        self.samples = self.over = 0
        self.most_synths = 0
        self.peak = 0.0
        self.last = 0.0
        self.seen = set()

    def watch(self, s, synths: int) -> None:
        now = time.monotonic()
        if now - self.last < 1.0:
            return
        self.last = now
        self.samples += 1
        self.most_synths = max(self.most_synths, synths)
        self.peak = max(self.peak, max(s.output_levels))
        self.over += synths > self.MAX_SYNTHS
        self.seen.add((s.instrument_id, s.bed_id))
        if self.samples % 60 == 0:
            print(f"      resonance: {synths} synths, front {s.instrument_id}, background {s.bed_id}, "
                  f"output peak {max(s.output_levels):.4f}", flush=True)

    def report(self) -> bool:
        print(f"RESONANCE soak: most synths {self.most_synths} (limit {self.MAX_SYNTHS}), output peak "
              f"{self.peak:.3f}, over the limit {self.over} times, pairs seen {sorted(map(str, self.seen))}.")
        return self.over == 0 and self.samples > 0 and self.peak <= 1.0


class PrismWatch(ResonanceWatch):
    """PR-F: follows the synths while PRISM, MYCELIUM and ORBITAL come and go. PRISM is one long-lived
    synth, so the limit is small."""

    MAX_SYNTHS = 3 + 4 + 2 + 16 + 1 + 8 + 16 + 8

    def watch(self, s, synths: int) -> None:
        super().watch(s, synths)

    def report(self) -> bool:
        print(f"PRISM soak: most synths {self.most_synths} (limit {self.MAX_SYNTHS}), output peak "
              f"{self.peak:.3f}, over the limit {self.over} times, pairs seen {sorted(map(str, self.seen))}.")
        return self.over == 0 and self.samples > 0 and self.peak <= 1.0


class MixerWatch(ResonanceWatch):
    """0.10.0: follows the synths while up to five instruments play and the mixer is played with.
    The limit is generous (five instruments at their busiest); what matters is that it stays level."""

    MAX_SYNTHS = 140

    def report(self) -> bool:
        print(f"Mixer soak: most synths {self.most_synths} (limit {self.MAX_SYNTHS}), output peak "
              f"{self.peak:.3f}, over the limit {self.over} times, pairs seen {len(self.seen)}.")
        return self.over == 0 and self.samples > 0 and self.peak <= 1.0


class OrbitalWatch:
    """Follows ORBITAL's objects and synths (OR-A)."""

    # output group, lanes, hums, hums fading out, and (OR-B) 16 notes plus a few ending
    MAX_SYNTHS = 3 + 3 + 8 + 8 + 16 + 4

    def __init__(self):
        self.samples = self.over = 0
        self.most_objects = self.most_synths = 0
        self.peak = 0.0
        self.last = 0.0

    def watch(self, s, synths: int) -> None:
        now = time.monotonic()
        if now - self.last < 1.0 or s.instrument_id != "orbital":
            return
        self.last = now
        bodies = len((s.visual or {}).get("bodies", ()))
        self.samples += 1
        self.most_objects = max(self.most_objects, bodies)
        self.most_synths = max(self.most_synths, synths)
        self.peak = max(self.peak, max(s.output_levels))
        self.over += bodies > 8 or synths > self.MAX_SYNTHS
        if self.samples % 60 == 0:
            print(f"      orbital: {bodies} objects, output peak {max(s.output_levels):.4f}",
                  flush=True)

    def report(self) -> bool:
        print(f"ORBITAL: most objects {self.most_objects}, most synths {self.most_synths} "
              f"(limit {self.MAX_SYNTHS}), output peak {self.peak:.3f}, over a limit "
              f"{self.over} times.")
        return self.over == 0 and self.samples > 0 and self.peak <= 1.0 and self.most_objects > 0


# The output group's own synths: effects, input stage, master and the instrument lanes
# (BG-A, AD-49).
OUTPUT_SYNTHS = 3 + AudioEngine.LANES


class SedimentWatch:
    """Follows SEDIMENT's layers, fossils and synths (SD-F)."""

    MAX_SYNTHS = OUTPUT_SYNTHS + 1 + 1 + 4 + 8 + 4  # memory, test tone, layers, fading (MAX_FADING),
                                        # and up to 4 quick 0.1 s cuts still ending

    def __init__(self, bed: bool = False):
        if bed:                         # BG-A: MYCELIUM in the background as well
            self.MAX_SYNTHS += FieldWatch.MAX_SYNTHS - OUTPUT_SYNTHS
        self.samples = self.sounding = self.over = 0
        self.most_layers = self.most_synths = self.most_fossils = 0
        self.peak = 0.0
        self.last = 0.0

    def watch(self, s, synths: int) -> None:
        now = time.monotonic()
        if now - self.last < 1.0 or s.instrument_id != "sediment":
            return
        self.last = now
        v = s.visual or {}
        layers, fossils = len(v.get("layers", ())), len(v.get("fossils", ()))
        self.samples += 1
        self.sounding += max(s.output_levels) > 10 ** (-90 / 20)
        self.most_layers = max(self.most_layers, layers)
        self.most_fossils = max(self.most_fossils, fossils)
        self.most_synths = max(self.most_synths, synths)
        self.peak = max(self.peak, max(s.output_levels))
        self.over += layers > 4 or fossils > 8 or synths > self.MAX_SYNTHS
        if self.samples % 60 == 0:
            print(f"      sediment: {layers} layers, {fossils} fossils, "
                  f"output peak {max(s.output_levels):.4f}", flush=True)

    def report(self) -> bool:
        sounding = self.sounding / max(1, self.samples)
        print(f"SEDIMENT: sounding {sounding:.0%} of the time, most layers {self.most_layers}, "
              f"most fossils {self.most_fossils}, most synths {self.most_synths} (limit "
              f"{self.MAX_SYNTHS}), output peak {self.peak:.3f}, over a limit {self.over} times.")
        return self.over == 0 and self.samples > 0 and self.peak <= 1.0 and sounding > 0.3


def plant_mycelium(control) -> None:
    """Choose MYCELIUM with its default settings and plant one organism of each species,
    spread over the field, as from the screen (short presses)."""
    control.command("select_instrument", "mycelium")
    time.sleep(2.0)                                   # the switching fade
    control.command("preset_defaults")
    # Second growth (SG-F): all eight species, Mist and Bloom on grains.
    control.command("set", "mycelium.grains_mist", 1)
    control.command("set", "mycelium.grains_bloom", 1)
    for species, (x, y) in enumerate(((1, 6), (3, 4), (5, 5), (6, 2), (2, 1), (0, 3),
                                      (7, 7), (4, 0))):
        control.command("set", "mycelium.species", species)
        control.command("touch", "pad", (x, y, True))
        control.command("touch", "pad", (x, y, False))
        time.sleep(0.2)


class FieldWatch:
    """Follows MYCELIUM while it plays itself (2F)."""

    MAX_SYNTHS = OUTPUT_SYNTHS + 16 + 16 + 1   # living, fading, the pulse clock

    def __init__(self):
        self.samples = 0
        self.alive = 0                  # samples with at least one organism
        self.sounding = 0               # samples with output above -90 dB
        self.most = self.most_synths = 0
        self.over_limit = 0
        self.last_report = 0.0
        self.first_rss = None

    def watch(self, s, synths: int) -> None:
        now = time.monotonic()
        if now - self.last_report < 1.0:
            return
        self.last_report = now
        v = s.visual or {}
        population = len(v.get("field", ()))
        limit = int({p.id: p.value for p in s.params}.get("mycelium.population", 16))
        self.samples += 1
        self.alive += population > 0
        self.sounding += max(s.output_levels) > 10 ** (-90 / 20)
        self.most = max(self.most, population)
        self.most_synths = max(self.most_synths, synths)
        self.over_limit += population > limit or synths > self.MAX_SYNTHS
        if self.samples % 30 == 0:
            species = sorted({f[1] for f in v.get("field", ())})
            print(f"      field: {population} organisms, species {species}, "
                  f"output peak {max(s.output_levels):.4f}", flush=True)

    def report(self) -> bool:
        alive = self.alive / max(1, self.samples)
        sounding = self.sounding / max(1, self.samples)
        print(f"Field: alive {alive:.0%} of the time, sounding {sounding:.0%}, most organisms "
              f"{self.most}, most synths {self.most_synths} (limit {self.MAX_SYNTHS}), "
              f"over a limit {self.over_limit} times.")
        return self.over_limit == 0 and alive > 0.95 and sounding > 0.9


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=float, default=5)
    ap.add_argument("--window", action="store_true", help="also run the window (offscreen is fine)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--autonomous", action="store_true",
                    help="MYCELIUM left alone after planting (2F) instead of simulated playing")
    ap.add_argument("--sediment", action="store_true",
                    help="simulated playing of SEDIMENT with a tone on the input (SD-F)")
    ap.add_argument("--bed", action="store_true",
                    help="--sediment with MYCELIUM playing in the background (BG-A)")
    ap.add_argument("--orbital", action="store_true",
                    help="simulated playing of ORBITAL (OR-A)")
    ap.add_argument("--resonance", action="store_true",
                    help="RESONANCE in front, MYCELIUM then ORBITAL in the background (RS-F)")
    ap.add_argument("--prism", action="store_true",
                    help="PRISM in front, MYCELIUM then ORBITAL in the background; pads, presets, sources (PR-F)")
    ap.add_argument("--mixer", action="store_true",
                    help="five instruments at once; levels, mutes, solos, stops and restarts at random (0.10.0)")
    ap.add_argument("--scenes", action="store_true",
                    help="four saved scenes (different pairs of instruments), recalled at random (GIG-B)")
    ap.add_argument("--solo", action="store_true",
                    help="with --resonance: no MYCELIUM behind (for measuring its level alone)")
    ap.add_argument("--record", action="store_true",
                    help="record the master output for the whole run and check the file (GIG-A)")
    args = ap.parse_args()
    args.sediment = args.sediment or args.bed
    if args.resonance:                  # the simulated hands press Record: keep recordings out of the real folders
        import os
        import tempfile
        tmp = Path(tempfile.mkdtemp(prefix="biome-soak-"))
        os.environ["BIOME_SAMPLES"] = str(tmp / "BIOME Samples")
        os.environ["BIOME_SETTINGS"] = str(tmp / "settings" / "settings.json")
        os.environ["BIOME_PRESETS"] = str(tmp / "presets")
        os.environ["BIOME_SAMPLE_GRID"] = str(tmp / "sample-grid.json")
    if args.scenes or args.mixer:       # scenes and settings in a temporary folder
        import os
        import tempfile
        os.environ["BIOME_SETTINGS"] = str(Path(tempfile.mkdtemp(prefix="biome-soak-")) / "settings.json")
    if args.sediment:                   # keep fossils and settings out of the real folders
        import os
        import tempfile
        tmp = Path(tempfile.mkdtemp(prefix="biome-soak-"))
        os.environ["BIOME_SAMPLES"] = str(tmp / "BIOME Samples")
        os.environ["BIOME_SETTINGS"] = str(tmp / "settings" / "settings.json")
        os.environ["BIOME_PRESETS"] = str(tmp / "presets")
        os.environ["BIOME_SAMPLE_GRID"] = str(tmp / "sample-grid.json")
        print(f"SEDIMENT soak: files in {tmp}")

    config = load_config()
    config["audio"]["initial_master_db"] = -30.0
    rec_dir = None
    if args.record:
        import tempfile
        rec_dir = Path(tempfile.mkdtemp(prefix="biome-soak-rec-"))
        config["recordings"] = {"folder": str(rec_dir)}
    backend = SimulatedBackend()
    control = ControlThread(config, midi=MidiManager(backend=backend, profiles=load_profiles()))
    control.start()
    while control.snapshot().audio == "starting":
        time.sleep(0.05)
    if control.snapshot().audio != "running":
        print("Audio did not start:", control.snapshot().audio_detail)
        control.stop()
        return 1

    if args.record:
        control.command("master_record")
        time.sleep(0.5)
        print("Master recording started:", control.snapshot().master_rec)
    started_at = time.monotonic()
    stop = threading.Event()
    tone = None
    if args.autonomous:
        random.seed(args.seed)
        plant_mycelium(control)
    elif args.resonance:
        random.seed(args.seed)
        if not args.solo:
            plant_mycelium(control)
            time.sleep(5)
        control.command("select_instrument", "resonance", not args.solo)   # MYCELIUM plays on behind
        time.sleep(2.5)
        threading.Thread(target=resonance_player, args=(backend, stop, random.Random(args.seed)),
                         daemon=True).start()
    elif args.prism:
        random.seed(args.seed)
        plant_mycelium(control)
        time.sleep(5)
        control.command("select_instrument", "prism", True)           # MYCELIUM plays on behind
        time.sleep(2.5)
    elif args.mixer:
        random.seed(args.seed)
        plant_mycelium(control)
        time.sleep(5)
        for iid in ("sediment", "orbital", "resonance", "prism"):    # five playing, PRISM in front
            control.command("select_instrument", iid, True)
            time.sleep(3)
    elif args.orbital:
        control.command("select_instrument", "orbital")
        time.sleep(2.5)
        threading.Thread(target=orbital_player, args=(backend, stop, random.Random(args.seed)),
                         daemon=True).start()
    elif args.sediment:
        if args.bed:                                  # BG-A: a seed bed first, kept playing
            random.seed(args.seed)
            plant_mycelium(control)
            time.sleep(5)
            control.command("select_instrument", "sediment", True)
            time.sleep(0.5)
            control.command("set", "sediment.source", 2)    # BG-B: input and MYCELIUM
        else:
            control.command("select_instrument", "sediment")
        time.sleep(2.5)
        from biome.engine.engine import SOURCES_GROUP
        tone = 990000
        threading.Thread(target=sediment_player, args=(backend, stop, random.Random(args.seed)),
                         daemon=True).start()
    else:
        threading.Thread(target=player, args=(backend, stop, random.Random(args.seed)),
                         daemon=True).start()

    app = window = None
    if args.window:
        from PySide6.QtWidgets import QApplication
        from biome.ui.window import MainWindow
        app = QApplication([])
        window = MainWindow(control)
        window.show()

    screen_rng = random.Random(args.seed + 1000)
    factory = [p.name for p in control.presets.list("test_voice") if p.kind == "factory"]
    sed_factory = [p.name for p in control.presets.list("sediment") if p.kind == "factory"]
    next_screen = time.monotonic() + 3
    screen_actions = 0

    scene_count = 0
    if args.scenes:
        for slot, (front, bed) in enumerate((("orbital", "mycelium"), ("sediment", "orbital"),
                                              ("mycelium", None), ("test_voice", "sediment"),
                                              ("prism", "mycelium"), ("resonance", "prism"))):
            control.command("stop_bed")
            time.sleep(0.3)
            control.command("select_instrument", bed or front)
            time.sleep(2.5)
            if bed:
                control.command("select_instrument", front, True)
                time.sleep(1.0)
            control.command("set", "bed.level", -6.0 - 3 * slot)
            if front in ("orbital", "mycelium"):         # something alive to keep (GIG-C)
                for pad in ((1, 1), (6, 2), (2, 6), (5, 5)):
                    control.command("touch", "pad", [pad[0], pad[1], True])
                    time.sleep(0.05)
                    control.command("touch", "pad", [pad[0], pad[1], False])
                time.sleep(1.0)
            control.command("scene_save_now", slot, f"Soak {slot + 1}")
            time.sleep(0.5)
        control.command("scene_keep_alive", True)        # the System-page switch (0.7.0a5)
        print("Scenes saved:", [v.name for v in control.snapshot().scenes if v.name])

    def screen_action():
        nonlocal scene_count
        r = screen_rng.random()
        if args.scenes:
            if r < 0.85:
                control.command("scene_recall", screen_rng.randrange(6))
                scene_count += 1
            elif r < 0.93:
                control.command("screen_note", True)
                control.command("screen_note", False)
            else:
                control.command("all_off")
            return
        if r < 0.45:
            control.command("preset_recall", screen_rng.choice(factory), "factory")
        elif r < 0.55:
            control.command("preset_defaults")
        elif r < 0.7:
            control.command("set", "input.gain", screen_rng.uniform(-12, 12))
        elif r < 0.85:
            control.command("screen_note", True)
            control.command("screen_note", False)
        elif r < 0.95:
            control.command("select_instrument", screen_rng.choice(["mycelium", "prism"]))
        else:
            control.command("select_instrument", "test_voice")

    end = time.monotonic() + args.minutes * 60
    next_report = 0.0
    worst_loop = worst_peak = 0.0
    print(" min   DSP avg/peak  late  loop ms  voices  synths  RSS MB  errors  instrument")
    field = FieldWatch() if args.autonomous else None
    sed = SedimentWatch(args.bed) if args.sediment else None
    orb = OrbitalWatch() if args.orbital else None
    res = ResonanceWatch() if args.resonance else PrismWatch() if args.prism else \
        MixerWatch() if args.mixer else None
    next_swap, swapped = time.monotonic() + 90, False
    next_tone = time.monotonic() + 4
    tone_engine, tone_started, restarts = None, 0, 0
    growth_rng = random.Random(args.seed + 2000)
    next_growth = time.monotonic() + 60
    most_sounds = 0
    while time.monotonic() < end:
        if app:
            app.processEvents()
        s = control.snapshot()
        worst_loop, worst_peak = max(worst_loop, s.loop_ms), max(worst_peak, s.dsp_peak)
        if time.monotonic() >= next_report:
            next_report = time.monotonic() + 30
            rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            rss_mb = rss / (1024 * 1024) if sys.platform == "darwin" else rss / 1024
            synths = control.engine.synth_count if control.engine else -1
            elapsed = args.minutes - (end - time.monotonic()) / 60
            print(f"{elapsed:4.1f}  {s.dsp_avg:5.1f}/{s.dsp_peak:5.1f}  {s.late_messages:4d}  "
                  f"{s.loop_ms:7.1f}  {s.voices:6d}  {synths:6d}  {rss_mb:6.1f}  {s.internal_errors:6d}  "
                  f"{s.instrument}",
                  flush=True)
        if s.audio != "running":
            print("Audio state changed to", s.audio, s.audio_detail)
        if sed:
            sed.watch(s, control.engine.synth_count if control.engine else -1)
            now = time.monotonic()
            if control.engine is not None and control.engine is not tone_engine:
                tone_engine = control.engine                         # (again after a restart)
                restarts += tone_started
                tone_started = 1
                control.engine.client.send("/s_new", "biome_test_voice", tone, 0, SOURCES_GROUP,
                                           "out", control.engine.input_bus, "amp", 0.25,
                                           "attack", 0.5, "mod_rate", 0.3, "mod_depth", 1.5)
            if now >= next_tone and control.engine is not None:     # the input changes
                next_tone = now + screen_rng.uniform(1, 5)
                control.engine.client.send("/n_set", tone, "freq", screen_rng.choice(
                    (55, 82, 110, 147, 220, 330, 440, 660)), "cutoff", screen_rng.uniform(300, 6000),
                    "amp", screen_rng.choice((0.0, 0.05, 0.25, 0.4)))
            if now >= next_screen:
                next_screen = now + screen_rng.uniform(2, 8)
                screen_actions += 1
                r = screen_rng.random()
                if r < 0.4 and sed_factory:
                    control.command("preset_recall", screen_rng.choice(sed_factory), "factory")
                elif r < 0.8:
                    x, y = screen_rng.randrange(8), screen_rng.randrange(8)
                    control.command("touch", "pad", (x, y, True))
                    control.command("touch", "pad", (x, y, False))
                elif r < 0.9:
                    control.command("touch", "fossil", (screen_rng.randrange(8), True))
                    control.command("touch", "fossil", (screen_rng.randrange(8), False))
                else:
                    control.command("set", "sediment.length", screen_rng.choice((30, 60, 120)))
            time.sleep(0.02)
            continue
        if res and args.mixer:
            res.watch(s, control.engine.synth_count if control.engine else -1)
            now = time.monotonic()
            if now >= next_screen:
                next_screen = now + screen_rng.uniform(1, 4)
                screen_actions += 1
                playing = [m.id for m in s.mix]
                r = screen_rng.random()
                if r < 0.35 and playing:
                    control.command("mix", screen_rng.choice(playing), "db", screen_rng.uniform(-30, 6))
                elif r < 0.55 and playing:
                    control.command("mix", screen_rng.choice(playing), screen_rng.choice(("mute", "solo")))
                elif r < 0.65 and len(playing) > 2:
                    control.command("mix", screen_rng.choice(playing), "stop")
                elif r < 0.8:                          # start one that is not playing, behind the front one
                    gone = [i for i in ("mycelium", "sediment", "orbital", "resonance", "test_voice") if i not in playing]
                    if gone:
                        control.command("select_instrument", screen_rng.choice(gone), True)
                elif r < 0.9:
                    control.command("touch", "from_" + screen_rng.choice(
                        ("mycelium", "sediment", "orbital", "resonance")), True)
                elif r < 0.95:                          # scenes now remember extras and the mixer
                    slot = screen_rng.randrange(3)
                    control.command("scene_save_now" if screen_rng.random() < 0.5 else "scene_recall", slot)
                elif s.instrument_id == "prism":
                    x, y = screen_rng.randrange(8), screen_rng.randrange(8)
                    control.command("touch", "pad", (x, y, True))
                    control.command("touch", "pad", (x, y, False))
            time.sleep(0.02)
            continue
        if res:
            res.watch(s, control.engine.synth_count if control.engine else -1)
            now = time.monotonic()
            if now >= next_swap:                         # RESONANCE and ORBITAL change places
                next_swap = now + 90
                swapped = not swapped
                control.command("select_instrument", "orbital" if swapped else ("prism" if args.prism else "resonance"), True)
            if now >= next_screen:
                next_screen = now + screen_rng.uniform(1, 6)
                screen_actions += 1
                if s.instrument_id == "prism":
                    r = screen_rng.random()
                    if r < 0.5:                          # operations by pad, or a tap on a band
                        x, y = screen_rng.randrange(8), screen_rng.randrange(8)
                        control.command("touch", "pad", (x, y, True))
                        control.command("touch", "pad", (x, y, False))
                    elif r < 0.62:
                        control.command("preset_recall", screen_rng.choice(
                            ("Clean split", "Stretched bed", "Frozen halo", "Pitch ladder", "Smear cloud",
                             "Pulse grid", "Scatter dust", "Echo bloom")), "factory")
                    elif r < 0.75:
                        control.command("touch", screen_rng.choice(("sample", "lens", "replace", "keep", "clear")), True)
                    else:
                        pid = screen_rng.choice(("prism.in_level", "prism.level", "prism.shift", "prism.speed",
                                                 "prism.tempo", "prism.band_1", "prism.band_4", "prism.band_8"))
                        control.command("set", pid, screen_rng.uniform(60, 180) if pid == "prism.tempo"
                                        else screen_rng.uniform(0.1, 1.0))
                elif s.instrument_id == "resonance":
                    r = screen_rng.random()
                    if r < 0.45:
                        x, y = screen_rng.randrange(8), screen_rng.randrange(8)
                        control.command("touch", "pad", (x, y, True))
                        control.command("touch", "pad", (x, y, False))
                    elif r < 0.7:
                        control.command("touch", screen_rng.choice((
                            "material", "damp", "freeze", "rhythm", "loop_record", "loop_clear",
                            "loop_quantise", "loop_length", "loop_duplicate", "develop_reset")), True)
                    else:
                        pid = screen_rng.choice(("resonance.development", "resonance.ratchet",
                                                 "resonance.crawl", "resonance.glitch", "resonance.tempo",
                                                 "resonance.coupling", "resonance.energy"))
                        control.command("set", pid, screen_rng.choice((0.0, 0.5, 1.0)) if pid != "resonance.tempo"
                                        else screen_rng.uniform(60, 180))
            time.sleep(0.02)
            continue
        if orb:
            orb.watch(s, control.engine.synth_count if control.engine else -1)
            now = time.monotonic()
            if now >= next_screen:
                next_screen = now + screen_rng.uniform(2, 8)
                screen_actions += 1
                r = screen_rng.random()
                if r < 0.4:
                    x, y = screen_rng.randrange(8), screen_rng.randrange(8)
                    control.command("touch", "pad", (x, y, True))
                    control.command("touch", "pad", (x, y, False))
                elif r < 0.5:                            # OR-E: a throw, or a side button
                    x, y = screen_rng.randrange(8), screen_rng.randrange(8)
                    control.command("touch", "pad", (x, y, True))
                    control.command("touch", "pad", (x, y, False))
                    if screen_rng.random() < 0.6:
                        control.command("touch", "throw", (x + 0.5, y + 0.5, screen_rng.uniform(0, 8),
                                                           screen_rng.uniform(0, 8)))
                    else:
                        control.command("touch", screen_rng.choice(("force", "clear", "freeze", "lock",
                                                                    "duplicate")), True)
                elif r < 0.6:
                    control.command("set", "orbital.gravity", screen_rng.uniform(0.25, 3.0))
                elif r < 0.68:
                    control.command("set", "orbital.sim_speed", screen_rng.uniform(0.1, 3.0))
                elif r < 0.72:
                    control.command("set", "orbital.friction", screen_rng.choice((0.0, 0.0, 0.3, 1.0)))
                elif r < 0.97:                           # OR-B, OR-D
                    pid = screen_rng.choice(("orbital.key", "orbital.scale", "orbital.activity",
                                             "orbital.tempo", "orbital.absorb", "orbital.sound_1",
                                             "orbital.sound_3", "orbital.diffusion", "orbital.drift_2",
                                             "orbital.env_4", "orbital.range"))
                    value = {"orbital.key": screen_rng.randrange(12), "orbital.scale": screen_rng.randrange(4),
                             "orbital.activity": screen_rng.choice((1, 8, 16)),
                             "orbital.tempo": screen_rng.uniform(40, 200),
                             "orbital.absorb": screen_rng.choice((1, 5, 30)),
                             "orbital.sound_1": screen_rng.randrange(2),     # OR-D: Sample voices
                             "orbital.sound_3": screen_rng.randrange(2),
                             "orbital.diffusion": screen_rng.choice((0.0, 0.4, 1.0)),
                             "orbital.drift_2": screen_rng.choice((0.0, 1.0)),
                             "orbital.env_4": screen_rng.random(),
                             "orbital.range": screen_rng.random()}[pid]
                    control.command("set", pid, value)
                else:
                    control.command("preset_defaults")
            time.sleep(0.02)
            continue
        if field:
            field.watch(s, control.engine.synth_count if control.engine else -1)
            most_sounds = max(most_sounds, len(control.bank.loaded()))
            if time.monotonic() >= next_growth:         # SG-F: switches and sound changes
                next_growth = time.monotonic() + 60
                from biome.instruments.ecosystem import SPECIES
                name = growth_rng.choice([n for n in SPECIES if n != "spore"])
                if growth_rng.random() < 0.5:
                    on = int({p.id: p.value for p in s.params}.get(f"mycelium.grains_{name}", 0))
                    control.command("set", f"mycelium.grains_{name}", 1 - on)
                else:
                    sounds = [x.rel for x in control.samples.samples]
                    if sounds:
                        control.command("use_sample", name, growth_rng.choice(sounds))
            time.sleep(0.02)
            continue
        if time.monotonic() >= next_screen:
            next_screen = time.monotonic() + screen_rng.uniform(2, 6)
            screen_action()
            screen_actions += 1
            if s.instrument_id != "test_voice" and screen_rng.random() < 0.5:
                control.command("select_instrument", "test_voice")
        time.sleep(0.02)

    stop.set()
    time.sleep(0.3)
    control.command("record_stop")     # the simulated hands may have left a line-in recording running
    time.sleep(0.5)
    record_ok = True
    if args.record:
        control.command("master_record")
        time.sleep(2.0)
        files = sorted(rec_dir.glob("*.wav"))
        seconds = time.monotonic() - started_at
        size = files[0].stat().st_size if files else 0
        expected = seconds * 48000 * 2 * 3
        record_ok = len(files) == 1 and not control.snapshot().master_rec[0] \
            and 0.9 * expected <= size <= 1.1 * expected
        print(f"Master recording: {len(files)} file, {size / 1e6:.1f} MB for {seconds:.0f} s "
              f"(expected about {expected / 1e6:.1f} MB): {'ok' if record_ok else 'WRONG'}.")
    if tone is not None and control.engine is not None:
        control.engine.client.send("/n_set", tone, "gate", 0)
        time.sleep(3.5)
    if args.scenes:
        snap = control.snapshot()
        print(f"Scene recalls: {scene_count}. In the end: {snap.instrument}"
              f" + {snap.bed or 'nothing'}.")
        # 0.10.16a1: a scene can leave a third, fourth or fifth instrument playing behind (extras).
        # They are real, playing instruments, not leaks: stop every one that is not in front before
        # the leftover-synth count (before, only the background one was stopped, so a run could end
        # with a whole PRISM or ORBITAL still sounding and report SOAK TEST FAILED).
        for m in snap.mix:
            if m.role != "front":
                control.command("mix", m.id, "stop")
        print("Playing behind at the end:", [(m.id, m.role) for m in snap.mix if m.role != "front"])
        control.command("stop_bed")
    if args.bed:
        bed_seen = control.snapshot().bed
        print(f"In the background at the end: {bed_seen or 'nothing'}.")
        control.command("stop_bed")
    if args.mixer:                                    # stop everything that plays behind the front one
        for m in control.snapshot().mix:
            if m.role != "front":
                control.command("mix", m.id, "stop")
        print("Playing at the end:", [(m.id, m.role) for m in control.snapshot().mix])
    control.command("select_instrument", "test_voice")
    control.command("mute", False)
    control.command("all_off")
    time.sleep(8 + 2.5)              # the longest possible release (8 s), then a fresh count
    engine = control.engine
    synths = engine.synth_count if engine else -1
    if engine is not None and synths != OUTPUT_SYNTHS:      # which ones are left over?
        reply = engine.client.request("/g_queryTree", (0, 1), "/g_queryTree.reply", 2.0)
        print("Node tree at the end:", reply)
    failures = list(engine.failures) if engine else ["no engine"]
    s = control.snapshot()
    if window:
        window.close()
    control.stop()
    print(f"\nScreen actions: {screen_actions}.")
    if sed:
        print(f"Audio server restarts during the run: {restarts}.")
    print(f"Worst control-loop pass {worst_loop:.1f} ms, worst DSP peak {worst_peak:.1f}%, "
          f"late messages {s.late_messages}, internal errors {s.internal_errors}.")
    # Every played synth must have freed itself: only the output group's own synths
    # remain (shared effects, input stage and master since 2E, so 3 is the clean figure).
    ok = synths == OUTPUT_SYNTHS and not failures and s.internal_errors == 0 and record_ok
    if sed:
        ok = sed.report() and ok
    if orb:
        ok = orb.report() and ok
    if res:
        ok = res.report() and ok
    if field:
        ok = field.report() and ok
        print(f"Most sounds loaded at once: {most_sounds} (at most 8, one per species).")
        ok = ok and most_sounds <= 8 + 2           # plus ones fading out after a change
    print(f"Sets that arrived after a synth had freed itself (harmless): {getattr(engine, 'late_sets', 0)}.")
    print(f"Synths left: {synths} (expected {OUTPUT_SYNTHS}: effects, input stage, master, "
          f"lanes). Server errors: {failures or 'none'}.")
    print("SOAK TEST PASSED" if ok else "SOAK TEST FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
