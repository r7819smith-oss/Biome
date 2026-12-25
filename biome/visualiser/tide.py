"""The Living tide (V2): ONE picture that all five instruments act on. Pure logic, no Qt.

A field of fine light threads flows across the whole picture. Each instrument does a different
job on that same field (Roy, 2026-12-20: "one cohesive visual, the instruments doing something
different as part of it"):

    ORBITAL    vortex wells: each body bends the flow around it as it orbits
    RESONANCE  waves: each strike sends a ripple through the threads, and a standing-wave dot
               pattern (like sand on a plate) shows which modes are ringing
    MYCELIUM   growth: nodes gather threads and join with filaments; the spores keep today's look
    SEDIMENT   memory: ribbons ride the recorded sound, trails last longer while it records,
               loops show a slow playhead, erosion lifts grains
    PRISM      colour: its eight band levels shape the hue across the field, and each band gently lifts the threads in its column

Everything is slow and never erratic. World units: x runs 0..ASPECT, y runs 0..1 (height).
It times itself and sheds threads, then frame rate, if the machine is struggling.
"""

from __future__ import annotations

import colorsys
import math
import random

from .characters import Mycelium, approach, clamp

ASPECT = 16.0 / 9.0
SQ = 0.92                       # the instruments' 8x8 space, as a square of this height, centred
MAX_THREADS = 900               # the most ever made; "high" busyness uses them all
MIN_THREADS = 150
BUSY_COUNTS = {"low": 250, "normal": 600, "high": 900}              # Roy: a setting for how busy it is
PLAYERS = ("orbital", "resonance", "mycelium", "sediment", "prism")
FX_RISE, FX_FALL_HAZE, FX_FALL_ECHO = 0.8, 5.0, 3.5     # seconds: Reverb and Delay show quickly and fade slowly
BLOOMS_MAX = 8                  # MYCELIUM organisms that send blooms at once
BLOOM_BEATS = 64.0              # one bloom takes 16 bars (64 beats) to grow and fade
FADE_TAU = 1.7                  # seconds: about 5 s for a change to be 95% done (Roy: 4 to 6 s)
IDLE_LIFE = 0.30                # how bright the picture stays when nothing plays (Roy: faint, not dark)
IDLE_SPEED = 0.15               # and how fast it keeps moving: slow, ready for new movement
INTENSITY_GAIN = {"soft": 0.75, "normal": 1.15, "strong": 1.5}       # ... and how intense (brightness)
BAND_RGB = ((150, 70, 215), (85, 100, 235), (60, 170, 235), (55, 210, 170),
            (160, 220, 70), (240, 195, 60), (240, 125, 70), (245, 150, 195))
WARM_RGB = ((235, 170, 110), (225, 130, 120), (200, 120, 170), (150, 130, 210))     # no PRISM: a quiet warm sweep


def pad_to_world(px: float, py: float, size: float = 8.0) -> tuple:
    return (ASPECT - SQ) / 2 + SQ * px / size, (1.0 - SQ) / 2 + SQ * py / size


class Wave:
    __slots__ = ("x", "y", "born", "power")

    def __init__(self, x, y, born, power):
        self.x, self.y, self.born, self.power = x, y, born, power


class Hit:
    """One RESONANCE strike and the tails the effects give it (0.10.72a1, Roy): Reverb leaves a slow colour bleed
    that hangs for a few seconds; Delay repeats a faint, slightly offset copy of the hit's dots at the real Delay time,
    as many times as the feedback allows. Both are fixed when the hit happens, from the settings then."""
    __slots__ = ("x", "y", "born", "power", "bleed", "bleed_dur", "echo_gap", "echo_amps", "snap", "life", "rgb", "size")

    def __init__(self, x, y, born, power, rev, send, gap, fb):
        self.x, self.y, self.born, self.power = x, y, born, power
        self.bleed = rev if rev > 0.05 else 0.0
        self.bleed_dur = 2.0 + 5.0 * rev                       # a few seconds, longer for more Reverb
        self.echo_gap = gap                                    # seconds between echoes: the Delay time setting
        amps, a = [], send                                     # the first echo is the send; each next is times feedback
        while send > 0.04 and a > 0.06 and len(amps) < 8 and (len(amps) + 1) * gap < 14.0:
            amps.append(a)
            a *= fb
        self.echo_amps = amps
        self.size = 1.0                                        # bigger tails for MYCELIUM, whose picture is large and soft
        self.rgb = None                                        # a colour of its own (MYCELIUM plantings); None = by position
        self.snap = None                                       # the hit's picture: nearby dots, filled in with the next pattern
        self.life = max(self.bleed_dur if self.bleed else 0.0, (len(amps) * gap + 0.8) if amps else 0.0)


class Thread:
    __slots__ = ("x", "y", "vx", "vy", "px", "py", "u", "age", "lit")

    def __init__(self, rnd):
        self.x, self.y = rnd.random() * ASPECT, rnd.random()
        self.px, self.py = self.x, self.y
        self.vx = self.vy = 0.0
        self.u = rnd.random()                # a fixed position in the palette, so colours stay put
        self.age = rnd.random() * 400
        self.lit = 0.0                       # 0..1: SEDIMENT's strata and playheads warm and brighten the thread


class Tide:
    def __init__(self, seed: int = 11):
        self.rnd = random.Random(seed)
        self.cap = BUSY_COUNTS["normal"]        # how many threads the busyness setting allows
        self.count = self.cap
        self.climate_want = [0.0, 0.0]       # 0.11.2a1: Energy and Rate of change from BIOME (-1..1)
        self.climate_energy = 0.0            # eased, slowly, so a turn of the dial never makes the picture jump
        self.climate_rate = 0.0
        self.gain = INTENSITY_GAIN["normal"]                     # the intensity setting: a brightness factor
        self.threads = [Thread(self.rnd) for _ in range(MAX_THREADS)]
        self.myc = Mycelium()
        self.myc.zoom = 1.0
        self.wells: list = []                # (x, y, strength)
        self.bodies: dict = {}               # ORBITAL slot -> {x, y, vx, vy, t, dx, dy, st} (dead-reckoned, eased)
        self.nodes: list = []                # mycelium (x, y)
        self.waves: list[Wave] = []
        self.myc_hits: list[Hit] = []        # MYCELIUM plantings with their Reverb bleed and Delay echoes
        self._myc_ids = None                 # organism ids seen last time (None before the first look)
        self.band_hits: list[Hit] = []       # PRISM band onsets with their Delay echoes (x = the band, power = its level)
        self._band_onset = [-9.0] * 8
        self.hits: list[Hit] = []            # RESONANCE strikes with their Reverb bleed and Delay echoes (see Hit)
        self.ribbons: list = []              # per row of SEDIMENT's memory: list of 0..1 heights
        self.playheads: list = []            # (row, 0..1 along)
        self.r_shown: list = []              # the ribbons as drawn (eased)
        self.rib_alpha = 0.0
        self.want_bpm = 90.0                 # global Tempo from BIOME
        self.bpm = 90.0                      # eased
        self.flow_t = 0.0                    # time that runs faster or slower with Tempo
        self._tick_last = None
        self.beats = 0.0
        self.beat = 0.0                      # 0..1 phase of the beat, free-running at Tempo
        self.erosion = 0.0
        self.recording = False
        self.band_levels = [0.0] * 8
        self.band_shown = [0.0] * 8          # eased copy used for drawing
        self.have_prism = False
        self.band_op = [0] * 8               # PRISM operation per band (0 original, 1 Freeze .. 7 Regenerate)
        self.band_it = [0.0] * 8             # how hard that operation is pressed, 0..1
        self.pres = {k: 0.0 for k in PLAYERS}        # each instrument's fade (0 gone .. 1 fully there), about 5 s either way
        self.want = {k: False for k in PLAYERS}
        self.weight = {k: 1.0 for k in PLAYERS}      # 0.10.87a1: how much of its full picture each instrument gets (mixer level; 0 = muted)
        self._ghost: dict = {}               # the last picture state of each instrument, kept while it fades out
        self.life = 0.0                      # 0..1: how much of anything is playing (everything fades and stills as it falls)
        self.auto = 1.0                      # eases the brightness down as more instruments play (busy pictures wash to white)
        self.blooms: list = []               # MYCELIUM organisms as (id, x, y, rgb): each sends slow growing blooms
        self.dsp_shed = False                # BIOME's DSP is busy: the picture does less
        self.band_peak = 0.06                # slowly falling loudest band, for auto-scaling
        self.frozen = False
        self.hue_phase = 0.0
        self.persistence = 0.0               # 0..1: longer trails while SEDIMENT listens
        self.level = 0.0
        self.res_energy: dict = {}
        self.modes = [(3, 5, 1.0), (4, 7, 0.7), (2, 6, 0.5)]
        self._res_raw = 0.0
        self.fx_want = {"reverb": 0.0, "delay": 0.0, "size": 0.75, "time": 0.4, "feedback": 0.4}   # BIOME's effect settings (0..1)
        self.clock = 0.0                     # the last tick's time (hits are aged against it)
        self.threads_on = True               # Roy (0.10.71a1): the squiggles (threads) can be switched off
        self.threads_vis = 1.0               # eased 0..1: they fade in and out, and cost nothing at 0
        self.haze = 0.0                      # eased Reverb: a softer, deeper picture (0..1)
        self.echo = 0.0                      # eased Delay send (0..1)
        self.echo_fb = 0.0                   # eased Delay feedback (0..1): how many echoes
        self.echo_phase = 0.0                # Delay waves counted so far (integrated, so turning Delay time bends it smoothly)
        self.echo_time = 0.4                 # eased Delay time (0..1): how far apart they sit
        self.res_amount = 0.0                # how much RESONANCE is ringing (0..1)
        self.dots: list = []                 # cached standing-wave dots (x, y, strength)
        self._dots_at = -1.0
        self._myc_playing = False
        self._last = None
        self._ms_avg = 0.0
        self._calm_since = None
        self.fps_scale = 1.0
        self.playing: set = set()
        self.t = 0.0
        self._phase = {}                     # hue phase per palette (kept when frozen)

    def op_amount(self, c: int) -> tuple:
        """(operation, how hard 0..1, direction +1/-1) for band column c. Pitch is centred on 0.5 (no shift):
        up is above it, down below it."""
        op = self.band_op[c]
        it = self.band_it[c]
        if op == 3:
            return op, clamp(abs(it - 0.5) * 2.0), (1.0 if it >= 0.5 else -1.0)
        return op, clamp(it), 1.0

    def tick(self, now: float) -> None:
        """Advance the Tempo clocks (safe to call more than once per frame, and in either look)."""
        last = self._tick_last
        self._tick_last = now
        dt = 0.033 if last is None else clamp(now - last, 0.0, 0.2)
        if dt <= 0.0:
            return
        for k in PLAYERS:
            self.pres[k] = approach(self.pres[k], self.weight[k] if self.want[k] else 0.0, dt, FADE_TAU)
        self.life = approach(self.life, max(self.pres.values()), dt, 0.4)      # follows the loudest presence
        self.res_amount = self._res_raw * self.pres["resonance"]
        crowd = max(0.0, sum(self.pres.values()) - 1.0)
        self.auto = approach(self.auto, clamp(1.0 - 0.1 * crowd, 0.6, 1.0), dt, 2.0)
        self.threads_vis = approach(self.threads_vis, 1.0 if self.threads_on else 0.0, dt, 1.5)
        w = self.fx_want
        # they rise in about a second and linger when turned down, like a real tail (Roy, 0.10.69a1)
        want_haze = w["reverb"] * (0.6 + 0.4 * w["size"])
        self.clock = now
        self.haze = approach(self.haze, want_haze, dt, FX_RISE if want_haze > self.haze else FX_FALL_HAZE)
        self.echo = approach(self.echo, w["delay"], dt, FX_RISE if w["delay"] > self.echo else FX_FALL_ECHO)
        self.echo_fb = approach(self.echo_fb, w["feedback"], dt, FX_RISE if w["feedback"] > self.echo_fb else FX_FALL_ECHO)
        self.echo_time = approach(self.echo_time, w["time"], dt, 1.0)
        self.echo_phase += dt / min(2.0, max(0.5, 0.05 * 40.0 ** self.echo_time))
        self.bpm = approach(self.bpm, self.want_bpm, dt, 1.5)                  # Tempo changes glide
        self.climate_energy = approach(self.climate_energy, self.climate_want[0], dt, 12.0)
        self.climate_rate = approach(self.climate_rate, self.climate_want[1], dt, 12.0)
        self.flow_t += dt * self.bpm / 90.0 * (1.0 + 0.3 * self.climate_rate)                                    # the currents' clock follows Tempo
        self.beat = (self.beat + dt * self.bpm / 60.0) % 1.0                  # one beat = one full phase
        self.beats += dt * self.bpm / 60.0                                     # beats since start (never wraps)

    DSP_SHED_ON, DSP_SHED_OFF, DSP_SHED_THREADS = 45.0, 38.0, 250

    def set_climate(self, dials) -> None:
        """0.11.2a1: Energy brightens the picture a little and Rate quickens its currents a little (never by more than a
        fifth and a third); Density and Stability are left to the sound."""
        try:
            self.climate_want = [clamp(float(dials[0]), -1.0, 1.0), clamp(float(dials[3]), -1.0, 1.0)]
        except (TypeError, ValueError, IndexError, KeyError):
            self.climate_want = [0.0, 0.0]

    def set_dsp(self, avg) -> None:
        """BIOME's average DSP load (%). Above 45% the picture sheds to 250 threads and a lower frame rate (back
        below 38%): the sound always comes first on a busy mini."""
        try:
            avg = float(avg)
        except (TypeError, ValueError):
            return
        if avg > self.DSP_SHED_ON:
            self.dsp_shed = True
        elif avg < self.DSP_SHED_OFF:
            self.dsp_shed = False

    def live_count(self) -> int:
        if self.threads_vis < 0.02:
            return 0                                  # squiggles off: nothing to move or draw
        return min(self.count, self.DSP_SHED_THREADS) if self.dsp_shed else self.count

    def set_fx(self, fx) -> None:
        """0.10.68a1 (Roy): Reverb and Delay settings, as BIOME's positions 0..1. Eased in tick(), so sweeps never flicker."""
        if isinstance(fx, dict):
            for k in self.fx_want:
                try:
                    self.fx_want[k] = clamp(float(fx[k]), 0.0, 1.0)
                except (KeyError, TypeError, ValueError):
                    pass

    def set_tempo(self, bpm) -> None:
        try:
            self.want_bpm = clamp(float(bpm), 40.0, 200.0)
        except (TypeError, ValueError):
            self.want_bpm = 90.0

    def pulse(self) -> float:
        """A soft once-per-beat swell, 0..1 (a raised cosine, so it breathes rather than flashes)."""
        return (0.5 + 0.5 * math.cos(6.283 * self.beat)) ** 2

    def set_mix(self, rows) -> None:
        """0.10.87a1 (background-instrument detail): a quieter instrument gets a smaller, fainter version of its own
        picture (all its detail still there), a muted one fades away. Full strength down to -12 dB, then easing to 40%
        at -36 dB. rows are BIOME's /state `mix` rows: [id, name, role, db, mute, solo]; None means all full."""
        w = {k: 1.0 for k in PLAYERS}
        for row in rows or ():
            try:
                iid, db, mute = str(row[0]), float(row[3]), bool(row[4])
            except (TypeError, ValueError, IndexError):
                continue
            if iid in w:
                w[iid] = 0.0 if mute else clamp(0.4 + 0.6 * (db + 36.0) / 24.0, 0.4, 1.0)
        self.weight = w

    def set_levels(self, busy: str, intensity: str) -> None:
        cap = BUSY_COUNTS.get(busy, self.cap)
        if cap != self.cap:
            self.cap = cap
            self.count = cap                 # a new setting starts from it; the self-throttle may lower it again
            self.fps_scale = 1.0
        self.gain = INTENSITY_GAIN.get(intensity, self.gain)

    # Taking in the instruments ------------------------------------------------

    def feed(self, now: float, mix: dict, level: float, master_out: float = 0.0) -> None:
        self.level = clamp(level)
        eff = {}
        for k in PLAYERS:
            v = mix.get(k)
            self.want[k] = isinstance(v, dict) and self.weight[k] > 0.0
            if self.want[k]:
                self._ghost[k] = v
                eff[k] = v
            elif self.pres[k] > 0.04 and k in self._ghost:       # gone from the mix: keep drawing it while it fades
                eff[k] = self._ghost[k]
            else:
                self._ghost.pop(k, None)
        self.playing = set(eff)
        mix = eff
        self._feed_orbital(now, mix.get("orbital"))
        self._feed_resonance(now, mix.get("resonance"))
        self._feed_mycelium(now, mix.get("mycelium"))
        self._feed_sediment(now, mix.get("sediment"))
        self._feed_prism(now, mix.get("prism"))

    def bloom_state(self, oid: int) -> tuple:
        """(phase 0..1, size in picture heights, opacity 0..1) of organism oid's current bloom. Starts small,
        grows towards the whole picture while it fades to almost nothing; organisms are offset in time."""
        phase = (self.beats / BLOOM_BEATS + (oid * 0.6180339887) % 1.0) % 1.0
        size = 0.04 + 1.3 * phase ** 0.85
        opacity = min(1.0, phase / 0.08) * (1.0 - phase) ** 1.6
        return phase, size, opacity

    def settle(self) -> None:
        """Jump every fade to where it is heading (for tests and a first frame)."""
        for k in PLAYERS:
            self.pres[k] = self.weight[k] if self.want[k] else 0.0
        self.life = max(self.pres.values())

    def fade(self) -> float:
        """Overall brightness of the picture: it dims as instruments leave and is dark when nothing plays."""
        return (IDLE_LIFE + (1.0 - IDLE_LIFE) * self.life) * self.auto

    def _feed_orbital(self, now, v):
        """Body positions arrive a few times a second; each body keeps a velocity so the well can glide
        between samples (dead reckoning) instead of stepping."""
        if not isinstance(v, dict):
            self.bodies = {}
            return
        try:
            seen = set()
            vel = {int(r[0]): (float(r[1]), float(r[2])) for r in v.get("body_v", [])[:8]}
            for row in v.get("bodies", [])[:8]:
                slot = row[0]
                x, y = pad_to_world(float(row[2]), float(row[3]))
                st = 0.55 + 0.6 * clamp(float(row[4]))
                seen.add(slot)
                b = self.bodies.get(slot)
                if b is None:
                    self.bodies[slot] = {"x": x, "y": y, "vx": 0.0, "vy": 0.0, "t": now, "dx": x, "dy": y, "st": st}
                    continue
                dt = now - b["t"]
                if slot in vel:                                    # BIOME sends the true velocity (pads/s)
                    vx, vy = vel[slot][0] * SQ / 8.0, vel[slot][1] * SQ / 8.0
                    b["vx"], b["vy"], b["real"] = vx, vy, True
                    b["x"], b["y"], b["t"] = x, y, now
                elif dt > 0.02:                                    # an older BIOME: estimate it from the samples
                    vx, vy = (x - b["x"]) / dt, (y - b["y"]) / dt
                    sp = math.hypot(vx, vy)
                    if sp > 0.8:                                   # a jump (a throw, a restore): no runaway
                        vx, vy = vx * 0.8 / sp, vy * 0.8 / sp
                    b["vx"], b["vy"] = 0.5 * b["vx"] + 0.5 * vx, 0.5 * b["vy"] + 0.5 * vy
                    b["x"], b["y"], b["t"] = x, y, now
                b["st"] = st
            for slot in list(self.bodies):
                if slot not in seen:
                    del self.bodies[slot]
            for f in v.get("flashes", [])[:6]:                      # a collision: one soft wave
                if float(f[2]) < 0.15:
                    fx, fy = pad_to_world(float(f[0]), float(f[1]))
                    self._add_wave(fx, fy, now, 0.6)
        except (TypeError, ValueError, IndexError):
            self.bodies = {}

    def _move_wells(self, now: float, dt: float) -> None:
        po = self.pres["orbital"]
        wells = [(*pad_to_world(4.0, 4.0), 0.5 * po)] if "orbital" in self.playing else []      # the sun
        for b in self.bodies.values():
            # every frame the well moves by its own velocity (so it never waits for the next sample), and is
            # nudged gently toward where the last sample says it should be by now
            ahead = min(now - b["t"], 0.4)
            tx, ty = b["x"] + b["vx"] * ahead, b["y"] + b["vy"] * ahead
            if math.hypot(tx - b["dx"], ty - b["dy"]) > 0.25:      # a jump (throw, restore): follow at once
                b["dx"], b["dy"] = tx, ty
            else:
                b["dx"] += b["vx"] * dt * po                   # a leaving instrument slows to a stop
                b["dy"] += b["vy"] * dt * po
                k = 1.0 - math.exp(-dt / 0.3)
                b["dx"] += (tx - b["dx"]) * k
                b["dy"] += (ty - b["dy"]) * k
            wells.append((b["dx"], b["dy"], b["st"] * po))
        self.wells = wells

    def _add_wave(self, x, y, now, power):
        for w in self.waves:
            if abs(w.x - x) < 0.02 and abs(w.y - y) < 0.02 and now - w.born < 0.6:
                return
        self.waves.append(Wave(x, y, now, power))
        del self.waves[:-10]

    def _add_hit(self, x: float, y: float, now: float, power: float) -> None:
        w = self.fx_want
        gap = 0.05 * 40.0 ** w["time"]                         # Delay time: 0.05 to 2 s, the setting's own scale
        self.hits.append(Hit(x, y, now, power, w["reverb"] * (0.5 + 0.5 * w["size"]), w["delay"], gap, 0.85 * w["feedback"]))
        del self.hits[:-6]

    def _feed_resonance(self, now, v):
        if not isinstance(v, dict):
            self._res_raw = approach(self._res_raw, 0.0, 0.2, 2.0)
            return
        try:
            total = 0.0
            for row in v.get("nodes", [])[:16]:
                o, col, rw, _mat, energy = row[:5]
                o, energy = int(o), clamp(float(energy))
                total += energy
                last = self.res_energy.get(o, 0.0)
                if energy > last + 0.25:                                        # a strike: a wave, a new mode
                    x = (ASPECT - SQ) / 2 + SQ * (int(col) + 0.5) / 4
                    y = (1.0 - SQ) / 2 + SQ * (int(rw) + 0.5) / 4
                    self._add_wave(x, y, now, 0.5 + 0.5 * energy)
                    self._add_hit(x, y, now, 0.5 + 0.5 * energy)
                    self.modes = [(2 + (o % 4), 3 + (o // 4) * 2, 1.0)] + [(n, m, a * 0.75) for n, m, a in self.modes[:2]]
                self.res_energy[o] = energy
            self._res_raw = clamp(total / 3.0)
        except (TypeError, ValueError, IndexError):
            pass

    def _myc_planted(self, now: float, blooms: list) -> None:
        """0.10.77a1: a new organism is MYCELIUM's event. It keeps its own Reverb bleed and Delay echoes, like a RESONANCE hit.
        The first look, and a whole field arriving at once (a scene recall), are not events."""
        ids = {b[0] for b in blooms}
        known = self._myc_ids
        self._myc_ids = ids
        if known is None or not known and len(ids) > 2:
            return
        new = [b for b in blooms if b[0] not in known]
        if len(new) > 3:
            return
        w = self.fx_want
        for _oid, x, y, rgb in new[:2]:
            h = Hit(x, y, now, 1.1, w["reverb"] * (0.5 + 0.5 * w["size"]), w["delay"], 0.05 * 40.0 ** w["time"], 0.85 * w["feedback"])
            h.rgb = rgb
            h.size = 1.7
            h.snap = ([(0.07 * math.cos(a * 0.5236), 0.07 * math.sin(a * 0.5236), 0.55) for a in range(12)]      # an outer ring of spores,
                      + [(0.035 * math.cos(a * 1.0472 + 0.5), 0.035 * math.sin(a * 1.0472 + 0.5), 0.8) for a in range(6)]   # an inner ring
                      + [(0.0, 0.0, 1.0)])
            self.myc_hits.append(h)
        del self.myc_hits[:-6]

    def _feed_mycelium(self, now, v):
        self._myc_playing = isinstance(v, dict)
        self.nodes = []
        if not self._myc_playing:
            self.myc.wanted = 0.0
            self._myc_ids = None
            return
        self.myc.wanted = self.pres["mycelium"] if not self.want["mycelium"] else 1.0
        try:
            self.myc.feed(now, v)
            pal = v.get("palette") or []
            blooms = []
            for row in v.get("field", [])[:30]:
                self.nodes.append(pad_to_world(float(row[2]) + 0.5, float(row[3]) + 0.5))
                if len(blooms) < BLOOMS_MAX:
                    try:
                        rgb = tuple(int(c) for c in pal[int(row[1]) % len(pal)][1][:3])
                    except (TypeError, ValueError, IndexError):
                        rgb = (150, 215, 140)
                    x, y = self.nodes[-1]
                    blooms.append((int(row[0]), x, y, rgb))
            self.blooms = blooms
            self._myc_planted(now, blooms)
        except (TypeError, ValueError, IndexError):
            pass

    def stream(self, r: int, nrows: int, xn: float, t: float) -> tuple:
        """Centre y and slope (dy/dx in world units) of SEDIMENT's r-th current: a slow meander
        that drifts and swells, never a fixed horizontal line."""
        base = 0.16 + 0.68 * (r + 0.5) / max(1, nrows)
        p1 = 6.283 * (0.9 * xn + 0.021 * t + 0.37 * r)
        p2 = 6.283 * (1.7 * xn - 0.016 * t + 0.61 * r)
        y = base + 0.13 * math.sin(p1) + 0.05 * math.sin(p2)
        dydxn = 6.283 * (0.13 * 0.9 * math.cos(p1) + 0.05 * 1.7 * math.cos(p2))
        return y, dydxn / ASPECT

    def _feed_sediment(self, now, v):
        if not isinstance(v, dict):
            self.ribbons, self.playheads, self.recording = [], [], False
            self.erosion = approach(self.erosion, 0.0, 0.2, 2.0)
            return
        try:
            wave = v.get("wave") or []
            # SEDIMENT is on even when its memory holds nothing yet (after a scene load the memory starts empty,
            # or the input was silent): a gentle floor keeps its currents visible, recorded sound adds to it
            floor = 0.38 + 0.2 * clamp(float(v.get("memory_filled") or 0.0) / max(1.0, float(v.get("memory_length") or 120.0)))
            rows = [[clamp(float(c)) for c in row] for row in wave[:8]]
            rows += [[0.0] * 16 for _ in range(8 - len(rows))]
            self.ribbons = [[max(c, floor) for c in row] for row in rows]
            self.recording = bool(v.get("listening"))
            self.erosion = clamp(float(v.get("erosion") or 0.0))
            self.playheads = [(int(m[1]), (float(m[2]) + float(m[3])) / 2, float(m[5]))
                              for m in v.get("marks", [])[:8] if int(m[1]) >= 0]
        except (TypeError, ValueError, IndexError):
            self.ribbons = []

    def _feed_prism(self, now, v):
        self.have_prism = isinstance(v, dict)
        if not self.have_prism:
            self.band_levels = [approach(b, 0.0, 0.2, 2.0) for b in self.band_levels]
            self.frozen = False
            self.band_op = [0] * 8
            return
        try:
            for row in v.get("bands", [])[:8]:
                self.band_levels[int(row[0])] = clamp(max(float(row[1]), float(row[2])))   # what it takes in OR what you hear
                if len(row) >= 9:
                    self.band_op[int(row[0])] = max(0, min(7, int(row[7])))
                    self.band_it[int(row[0])] = clamp(float(row[8]))
            self.frozen = bool(v.get("keep"))
        except (TypeError, ValueError, IndexError):
            pass

    def myc_prims(self) -> list:
        return self._myc_prims

    _myc_prims: list = []

    # Colour ---------------------------------------------------------------

    def spectrum(self, u: float, rgb: tuple) -> tuple:
        """PRISM's say over everything else: an element at place u (0 left .. 1 right) takes on the colour of
        the band there, more strongly the louder that band is. Without PRISM the colour is left as it is."""
        if not self.have_prism:
            return rgb
        n = len(BAND_RGB)
        x = clamp(u) * (n - 1)
        i = min(n - 2, int(x))
        f = x - i
        a, b = BAND_RGB[i], BAND_RGB[i + 1]
        lv = self.band_shown[i] * (1 - f) + self.band_shown[i + 1] * f
        k = (0.35 + 0.45 * lv) * self.pres["prism"]
        return tuple(int(rgb[c] * (1 - k) + (a[c] + (b[c] - a[c]) * f) * k) for c in range(3))

    def palette(self, u: float) -> tuple:
        pp = self.pres["prism"] if self.have_prism else 0.0
        if 0.0 < pp < 1.0:                              # PRISM arriving or leaving: the colours cross-fade
            a, b = self._palette(u, True), self._palette(u, False)
            return tuple(int(b[i] + (a[i] - b[i]) * pp) for i in range(3))
        return self._palette(u, pp >= 1.0)

    def _palette(self, u: float, prism: bool) -> tuple:
        """The colour at a place across the picture (u: 0 left .. 1 right).

        With PRISM playing, the picture IS its spectrum: eight fixed columns, lowest band on the left,
        each in its band colour and as bright as that band is loud right now. Without PRISM it is a
        quiet warm sweep that drifts slowly."""
        if prism:
            n = len(BAND_RGB)
            x = clamp(u) * (n - 1)
            i = min(n - 2, int(x))
            f = x - i
            a, b = BAND_RGB[i], BAND_RGB[i + 1]
            r, g, bl = (a[k] + (b[k] - a[k]) * f for k in range(3))
            lv = 0.65 + 0.35 * (self.band_shown[i] * (1 - f) + self.band_shown[i + 1] * f)
            return int(r * lv), int(g * lv), int(bl * lv)
        cols = WARM_RGB
        n = len(cols)
        x = ((u + self.hue_phase) % 1.0) * n
        i = int(x) % n
        f = x - int(x)
        a, b = cols[i], cols[(i + 1) % n]
        return tuple(int((a[k] + (b[k] - a[k]) * f) * 1.0) for k in range(3))

    # Moving -----------------------------------------------------------------

    def step(self, now: float) -> None:
        dt = 0.033 if self._last is None else clamp(now - self._last, 0.0, 0.2)
        self._last = now
        self.t = now
        self.tick(now)
        if not self.have_prism:
            self.hue_phase = (self.hue_phase + dt * 0.012) % 1.0                # no PRISM: a quiet warm drift
        # PRISM is scaled to its own loudest band of the last few seconds (a quiet source still shows full
        # colour), with a floor so that a PRISM that is playing always shows its spectrum
        loud = max(self.band_levels)
        self.band_peak = max(0.06, loud, self.band_peak - dt * 0.05 * self.band_peak)
        pp = self.pres["prism"]
        want = [clamp(0.3 + 0.55 * b / self.band_peak) * pp for b in self.band_levels]
        w = self.fx_want
        rev = w["reverb"] * (0.5 + 0.5 * w["size"])
        for c in range(8):                                  # Delay: a band that comes in leaves echoes at the Delay time
            if want[c] > self.band_shown[c] + 0.2 and want[c] > 0.35 and now - self._band_onset[c] > 0.4 and w["delay"] > 0.04:
                self._band_onset[c] = now
                h = Hit(float(c), want[c], now, want[c], 0.0, w["delay"], 0.05 * 40.0 ** w["time"], 0.85 * w["feedback"])
                if h.echo_amps:
                    self.band_hits.append(h)
        del self.band_hits[:-8]
        self.band_hits = [h for h in self.band_hits if now - h.born < h.life]
        # Reverb: a band's light hangs after the sound stops (a few seconds for a lot of Reverb), rises as quickly as before
        self.band_shown = [approach(a, b, dt, 0.25 if b >= a else 0.25 + 3.5 * rev) for a, b in zip(self.band_shown, want)]
        self._move_wells(now, dt)
        self.persistence = approach(self.persistence, 1.0 if self.recording else 0.0, dt, 1.5)
        self.waves = [w for w in self.waves if now - w.born < 5.0]
        self.hits = [h for h in self.hits if now - h.born < h.life]
        self.myc_hits = [h for h in self.myc_hits if now - h.born < h.life]
        self._myc_prims = self.myc.step(now) if self._myc_playing or self.myc.presence > 0.01 else []
        want = self.ribbons
        if len(self.r_shown) != len(want):
            self.r_shown = [list(r) for r in want]
        for shown, row in zip(self.r_shown, want):
            for k in range(min(len(shown), len(row))):
                shown[k] = approach(shown[k], row[k], dt, 0.5)
        self.rib_alpha = approach(self.rib_alpha, self.pres["sediment"] if want else 0.0, dt, 0.5)
        wells, waves, nodes = self.wells, self.waves, self.nodes[:12]
        rows = self.r_shown if self.rib_alpha > 0.02 else []
        nrows = len(rows)
        heads = self.playheads
        eros = self.erosion
        sl = IDLE_SPEED + (1.0 - IDLE_SPEED) * self.life
        rnd = self.rnd.random
        for th in self.threads[:self.live_count()]:
            ax = 0.00016 * math.sin(6.28 * th.y * 1.3 + self.flow_t * 0.15)             # the slow general current
            ay = 0.00016 * math.cos(6.28 * th.x * 0.62 + self.flow_t * 0.11)
            for wx, wy, st in wells:
                dx, dy = th.x - wx, th.y - wy
                d2 = dx * dx + dy * dy + 0.01
                k = 0.00045 * st / d2
                ax += -dy * k
                ay += dx * k
                ax -= dx * 0.00006 * st / d2
                ay -= dy * 0.00006 * st / d2
            for w in waves:
                dx, dy = th.x - w.x, th.y - w.y
                age = now - w.born
                d = math.hypot(dx, dy) + 1e-4
                ring = abs(d - 0.08 * age)
                if ring < 0.05:
                    k = (1.0 - ring / 0.05) * math.exp(-age / 2.0) * 0.004 * w.power / d
                    ax += dx * k
                    ay += dy * k
            for nx, ny in nodes:
                dx, dy = nx - th.x, ny - th.y
                if dx * dx + dy * dy < 0.03:
                    ax += dx * 0.0025 * self.pres["mycelium"]
                    ay += dy * 0.0025
            if self.have_prism:                              # each band lifts the threads in its column
                u = th.x / ASPECT * 7.0
                i = min(6, int(u))
                f = u - i
                bl = self.band_shown[i] * (1.0 - f) + self.band_shown[i + 1] * f
                if bl > 0.02:
                    ay -= 0.0014 * bl * (1.15 - 0.5 * th.x / ASPECT) * (0.7 + 0.3 * math.sin(6.283 * th.y * 1.5 - self.flow_t * 0.7))
            lit = 0.0
            cap = 0.0035
            if self.have_prism and self.band_op[min(7, int(th.x / ASPECT * 8.0))]:
                c = min(7, int(th.x / ASPECT * 8.0))
                op = self.band_op[c]
                _op, am, way = self.op_amount(c)
                am *= 0.5 + 0.5 * self.band_shown[c]
                if am > 0.03:
                    if op == 1:                                   # Freeze: the threads hold still, like crystal
                        ax *= 1.0 - 0.85 * am                     # the currents lose their grip here
                        ay *= 1.0 - 0.85 * am
                        th.vx *= 1.0 - 0.30 * am
                        th.vy *= 1.0 - 0.30 * am
                        lit = max(lit, 0.5 * am)
                    elif op == 2:                                 # Stretch: long, quick, straight streaks
                        ax += 0.0016 * am * math.cos(self.flow_t * 0.25 + th.y * 3.0)
                        ay *= 1.0 - 0.6 * am
                        th.vy *= 1.0 - 0.08 * am
                        cap = 0.0035 * (1.0 + 1.4 * am)
                    elif op == 3:                                 # Pitch: a slow glissando up and down
                        ay -= 0.0014 * am * way * (0.6 + 0.4 * math.sin(self.flow_t * 0.6 + th.x / ASPECT * 6.283))   # up or down
                    elif op == 4:                                 # Smear: a wide lazy sideways wash
                        ax += 0.0009 * am * math.sin(self.flow_t * 0.35 + th.y * 4.0)
                        ay += 0.0004 * am * math.cos(self.flow_t * 0.3 + th.x * 5.0)
                        th.vx *= 1.0 - 0.02 * am
                    elif op == 5:                                 # Pulse: a swell on every beat (Tempo)
                        kick = max(0.0, math.cos(6.283 * self.beat)) ** 3
                        cx = (c + 0.5) / 8.0 * ASPECT
                        ax += (th.x - cx) * 0.012 * am * kick
                        ay += (th.y - 0.5) * 0.008 * am * kick
                        lit = max(lit, kick * am)
                    elif op == 6:                                 # Scatter: gentle random sparkle
                        ax += (rnd() - 0.5) * 0.0026 * am
                        ay += (rnd() - 0.5) * 0.0026 * am
                        if rnd() < 0.04 * am:
                            lit = max(lit, 0.9)                    # sparks
                    elif op == 7 and rnd() < 0.006 * am:          # Regenerate: threads re-grow from the bottom
                        th.x = (c + rnd()) / 8.0 * ASPECT
                        th.y = 0.98
                        th.px, th.py = th.x, th.y
                        th.vx, th.vy = 0.0, -0.002
                        th.age = 0
            if nrows:                                        # SEDIMENT: slow meandering currents (below)
                xn = th.x / ASPECT
                for r in range(nrows):
                    row = rows[r]
                    if not row:
                        continue
                    yr, slope = self.stream(r, nrows, xn, self.flow_t)
                    dy = (th.y - yr) / 0.16
                    gate = 1.0 - dy * dy
                    if gate <= 0.0:
                        continue
                    d = gate * row[min(len(row) - 1, int(xn * (len(row) - 1)))] ** 0.7 * self.rib_alpha
                    if d < 0.02:
                        continue
                    k = 0.0007 * d * (1.0 - 0.5 * eros)
                    ax += k                                   # the thread rides the current...
                    ay += k * slope
                    ay += (yr - th.y) * 0.0004 * d            # ...and is only gently drawn into it
                    ay += (rnd() - 0.5) * 0.0006 * eros * d
                    lit = max(lit, d)
                    for hr, along, pressure in heads:         # a loop's playhead brightens it as it travels
                        if hr == r:
                            ddx = abs(xn - along)
                            if ddx < 0.07:
                                lit = max(lit, (1.0 - ddx / 0.07) * (0.6 + 0.4 * pressure))
            th.lit = lit
            th.vx = (th.vx + ax) * 0.96
            th.vy = (th.vy + ay) * 0.96
            sp = math.hypot(th.vx, th.vy)
            if sp > cap:
                th.vx *= cap / sp
                th.vy *= cap / sp
            th.px, th.py = th.x, th.y
            th.x += th.vx * sl                              # as the last instrument fades, the flow slows to a stop
            th.y += th.vy * sl
            th.age += 1
            if not (0 < th.x < ASPECT and 0 < th.y < 1) or th.age > 500:
                th.x, th.y = self.rnd.random() * ASPECT, self.rnd.random()
                th.px, th.py = th.x, th.y
                th.vx = th.vy = 0.0
                th.age = 0
        if self.res_amount > 0.03 and now - self._dots_at > 0.1:
            self._dots_at = now
            self._standing_waves(now)
        elif self.res_amount <= 0.03:
            self.dots = []

    COLS, ROWS = 60, 34

    def _standing_waves(self, now: float) -> None:
        """RESONANCE as a pattern: dots gather on the nodal lines of the ringing modes."""
        dots = []
        cols, rows = self.COLS, self.ROWS
        cx = {n: [math.cos(n * math.pi * (i + 0.5) / cols) for i in range(cols)] for n, _m, _a in self.modes}
        cy = {n: [math.cos(n * math.pi * (j + 0.5) / rows) for j in range(rows)] for n, _m, _a in self.modes}
        for _n, m, _a in self.modes:
            cx.setdefault(m, [math.cos(m * math.pi * (i + 0.5) / cols) for i in range(cols)])
            cy.setdefault(m, [math.cos(m * math.pi * (j + 0.5) / rows) for j in range(rows)])
        phases = [(n, m, a * math.cos(0.18 * now * (n + m))) for n, m, a in self.modes]
        for i in range(cols):
            for j in range(rows):
                f = 0.0
                for n, m, a in phases:
                    f += a * (cx[n][i] * cy[m][j] - cx[m][i] * cy[n][j])
                v = math.exp(-(f / 0.10) ** 2)
                if v > 0.2:
                    dots.append(((i + 0.5) / cols * ASPECT, (j + 0.5) / rows, v))
        self.dots = dots
        for h in self.hits:                                       # a new hit keeps a copy of the dots round it
            if h.snap is None and h.echo_amps:
                near = sorted(dots, key=lambda d: (d[0] - h.x) ** 2 + (d[1] - h.y) ** 2)[:24]
                h.snap = [(d[0] - h.x, d[1] - h.y, d[2]) for d in near]

    # Keeping up ---------------------------------------------------------------

    def timed(self, ms: float) -> None:
        """Called with how long a whole frame (moving and painting) took. Sheds work when slow."""
        self._ms_avg = ms if self._ms_avg == 0.0 else 0.9 * self._ms_avg + 0.1 * ms
        if self._ms_avg > 25.0:
            self._calm_since = None
            floor = min(MIN_THREADS, self.cap)
            if self.count > floor:
                self.count = max(floor, int(self.count * 0.85))
                self._ms_avg *= 0.85
            elif self.fps_scale > 0.5:
                self.fps_scale = 0.5
        elif self._ms_avg < 12.0:
            if self._calm_since is None:
                self._calm_since = self.t
            elif self.t - self._calm_since > 15.0:           # calm for a while: slowly win back
                self._calm_since = self.t
                if self.fps_scale < 1.0:
                    self.fps_scale = 1.0
                elif self.count < self.cap:
                    self.count = min(self.cap, int(self.count * 1.15) + 1)
