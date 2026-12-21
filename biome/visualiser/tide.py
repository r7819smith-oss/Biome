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
    PRISM      colour: its eight band levels shape the hue across the field; Freeze holds it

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
MAX_THREADS = 600
MIN_THREADS = 150
BAND_RGB = ((150, 70, 215), (85, 100, 235), (60, 170, 235), (55, 210, 170),
            (160, 220, 70), (240, 195, 60), (240, 125, 70), (245, 150, 195))
WARM_RGB = ((235, 170, 110), (225, 130, 120), (200, 120, 170), (150, 130, 210))     # no PRISM: a quiet warm sweep


def pad_to_world(px: float, py: float, size: float = 8.0) -> tuple:
    return (ASPECT - SQ) / 2 + SQ * px / size, (1.0 - SQ) / 2 + SQ * py / size


class Wave:
    __slots__ = ("x", "y", "born", "power")

    def __init__(self, x, y, born, power):
        self.x, self.y, self.born, self.power = x, y, born, power


class Thread:
    __slots__ = ("x", "y", "vx", "vy", "px", "py", "u", "age")

    def __init__(self, rnd):
        self.x, self.y = rnd.random() * ASPECT, rnd.random()
        self.px, self.py = self.x, self.y
        self.vx = self.vy = 0.0
        self.u = rnd.random()                # a fixed position in the palette, so colours stay put
        self.age = rnd.random() * 400


class Tide:
    def __init__(self, seed: int = 11):
        self.rnd = random.Random(seed)
        self.count = MAX_THREADS
        self.threads = [Thread(self.rnd) for _ in range(MAX_THREADS)]
        self.myc = Mycelium()
        self.myc.zoom = 1.0
        self.wells: list = []                # (x, y, strength)
        self.nodes: list = []                # mycelium (x, y)
        self.waves: list[Wave] = []
        self.ribbons: list = []              # per row of SEDIMENT's memory: list of 0..1 heights
        self.playheads: list = []            # (row, 0..1 along)
        self.r_shown: list = []              # the ribbons as drawn (eased)
        self.rib_alpha = 0.0
        self.erosion = 0.0
        self.recording = False
        self.band_levels = [0.0] * 8
        self.have_prism = False
        self.frozen = False
        self.hue_phase = 0.0
        self.persistence = 0.0               # 0..1: longer trails while SEDIMENT listens
        self.level = 0.0
        self.res_energy: dict = {}
        self.modes = [(3, 5, 1.0), (4, 7, 0.7), (2, 6, 0.5)]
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

    # Taking in the instruments ------------------------------------------------

    def feed(self, now: float, mix: dict, level: float, master_out: float = 0.0) -> None:
        self.level = clamp(level)
        self.playing = set(mix)
        self._feed_orbital(now, mix.get("orbital"))
        self._feed_resonance(now, mix.get("resonance"))
        self._feed_mycelium(now, mix.get("mycelium"))
        self._feed_sediment(now, mix.get("sediment"))
        self._feed_prism(now, mix.get("prism"))

    def _feed_orbital(self, now, v):
        self.wells = []
        if not isinstance(v, dict):
            return
        try:
            self.wells.append((*pad_to_world(4.0, 4.0), 0.5))                  # the sun
            for row in v.get("bodies", [])[:8]:
                x, y = pad_to_world(float(row[2]), float(row[3]))
                self.wells.append((x, y, 0.55 + 0.6 * clamp(float(row[4]))))
            for f in v.get("flashes", [])[:6]:                                  # a collision: one soft wave
                if float(f[2]) < 0.15:
                    x, y = pad_to_world(float(f[0]), float(f[1]))
                    self._add_wave(x, y, now, 0.6)
        except (TypeError, ValueError, IndexError):
            self.wells = self.wells[:1]

    def _add_wave(self, x, y, now, power):
        for w in self.waves:
            if abs(w.x - x) < 0.02 and abs(w.y - y) < 0.02 and now - w.born < 0.6:
                return
        self.waves.append(Wave(x, y, now, power))
        del self.waves[:-10]

    def _feed_resonance(self, now, v):
        if not isinstance(v, dict):
            self.res_amount = approach(self.res_amount, 0.0, 0.2, 2.0)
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
                    self.modes = [(2 + (o % 4), 3 + (o // 4) * 2, 1.0)] + [(n, m, a * 0.75) for n, m, a in self.modes[:2]]
                self.res_energy[o] = energy
            self.res_amount = clamp(total / 3.0)
        except (TypeError, ValueError, IndexError):
            pass

    def _feed_mycelium(self, now, v):
        self._myc_playing = isinstance(v, dict)
        self.nodes = []
        if not self._myc_playing:
            self.myc.wanted = 0.0
            return
        self.myc.wanted = 1.0
        try:
            self.myc.feed(now, v)
            for row in v.get("field", [])[:30]:
                self.nodes.append(pad_to_world(float(row[2]) + 0.5, float(row[3]) + 0.5))
        except (TypeError, ValueError, IndexError):
            pass

    def _feed_sediment(self, now, v):
        if not isinstance(v, dict):
            self.ribbons, self.playheads, self.recording = [], [], False
            self.erosion = approach(self.erosion, 0.0, 0.2, 2.0)
            return
        try:
            wave = v.get("wave") or []
            self.ribbons = [[clamp(float(c)) for c in row] for row in wave[:8]]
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
            return
        try:
            for row in v.get("bands", [])[:8]:
                self.band_levels[int(row[0])] = clamp(float(row[1]))
            self.frozen = bool(v.get("keep"))
        except (TypeError, ValueError, IndexError):
            pass

    def myc_prims(self) -> list:
        return self._myc_prims

    _myc_prims: list = []

    # Colour ---------------------------------------------------------------

    def palette(self, u: float) -> tuple:
        """Colour at position u (0..1) across the field: PRISM's bands when it plays, else a warm sweep."""
        cols = BAND_RGB if self.have_prism else WARM_RGB
        n = len(cols)
        x = ((u + self.hue_phase) % 1.0) * n
        i = int(x) % n
        f = x - int(x)
        a, b = cols[i], cols[(i + 1) % n]
        r, g, bl = (a[k] + (b[k] - a[k]) * f for k in range(3))
        if self.have_prism:                       # a band that is loud shines, a quiet one stays soft
            lv = 0.35 + 0.65 * (self.band_levels[i] * (1 - f) + self.band_levels[(i + 1) % n] * f)
            return int(r * lv), int(g * lv), int(bl * lv)
        return int(r * 0.8), int(g * 0.8), int(bl * 0.8)

    # Moving -----------------------------------------------------------------

    def step(self, now: float) -> None:
        dt = 0.033 if self._last is None else clamp(now - self._last, 0.0, 0.2)
        self._last = now
        self.t = now
        if not self.frozen:
            self.hue_phase = (self.hue_phase + dt * 0.012) % 1.0                # a slow drift through the colours
        self.persistence = approach(self.persistence, 1.0 if self.recording else 0.0, dt, 1.5)
        self.waves = [w for w in self.waves if now - w.born < 5.0]
        self._myc_prims = self.myc.step(now) if self._myc_playing or self.myc.presence > 0.01 else []
        want = self.ribbons
        if len(self.r_shown) != len(want):
            self.r_shown = [list(r) for r in want]
        for shown, row in zip(self.r_shown, want):
            for k in range(min(len(shown), len(row))):
                shown[k] = approach(shown[k], row[k], dt, 0.5)
        self.rib_alpha = approach(self.rib_alpha, 1.0 if want else 0.0, dt, 1.5)
        wells, waves, nodes = self.wells, self.waves, self.nodes[:12]
        for th in self.threads[:self.count]:
            ax = 0.00016 * math.sin(6.28 * th.y * 1.3 + now * 0.15)             # the slow general current
            ay = 0.00016 * math.cos(6.28 * th.x * 0.62 + now * 0.11)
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
                    ax += dx * 0.0025
                    ay += dy * 0.0025
            th.vx = (th.vx + ax) * 0.96
            th.vy = (th.vy + ay) * 0.96
            sp = math.hypot(th.vx, th.vy)
            if sp > 0.0035:
                th.vx *= 0.0035 / sp
                th.vy *= 0.0035 / sp
            th.px, th.py = th.x, th.y
            th.x += th.vx
            th.y += th.vy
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

    # Keeping up ---------------------------------------------------------------

    def timed(self, ms: float) -> None:
        """Called with how long a whole frame (moving and painting) took. Sheds work when slow."""
        self._ms_avg = ms if self._ms_avg == 0.0 else 0.9 * self._ms_avg + 0.1 * ms
        if self._ms_avg > 25.0:
            self._calm_since = None
            if self.count > MIN_THREADS:
                self.count = max(MIN_THREADS, int(self.count * 0.85))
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
                elif self.count < MAX_THREADS:
                    self.count = min(MAX_THREADS, int(self.count * 1.15) + 1)
