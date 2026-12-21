"""One gentle character per instrument (V1: MYCELIUM, ORBITAL, RESONANCE). Pure logic, no Qt.

Each character turns the front instrument's published `visual` state (the same data the
iPad page draws) into drawing primitives in a unit square, and eases everything so the
4-5 polls a second look like slow, continuous movement. Nothing flashes; every change
takes a second or more.

Primitives (x, y and radii are fractions of the square; colours are 0-255 RGB):
    ("glow", x, y, r, rgb, alpha)            soft radial glow
    ("ring", x, y, r, rgb, alpha, width)     thin circle
    ("line", x1, y1, x2, y2, rgb, alpha, width)
"""

from __future__ import annotations

import math

SMOOTH = 0.35           # seconds: how softly a polled value is followed


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else hi if v > hi else v


def approach(cur: float, target: float, dt: float, tau: float) -> float:
    return target + (cur - target) * math.exp(-dt / tau) if tau > 0 else target


def _rgb(c, default=(200, 160, 110)):
    try:
        return (int(c[0]), int(c[1]), int(c[2]))
    except (TypeError, IndexError, ValueError):
        return default


class Character:
    """Base: `feed` takes a new visual dict (a few times a second), `step` returns primitives."""
    instrument = ""
    zoom = 1.0          # how much of the picture it fills
    spin = 0.0          # radians per second the whole picture turns (very slow)
    sway = 0.0          # radians the picture rocks to and fro over about two minutes

    def __init__(self):
        self.presence = 0.0         # fades in when this instrument comes to the front, out when it leaves
        self.wanted = 1.0
        self._last = None

    def feed(self, now: float, visual: dict) -> None:
        pass

    def draw(self, now: float) -> list:
        return []

    def step(self, now: float) -> list:
        dt = 0.033 if self._last is None else clamp(now - self._last, 0.0, 0.2)
        self._last = now
        self.presence = approach(self.presence, self.wanted, dt, 1.0)
        self.dt = dt
        if self.presence < 0.01:
            return []
        out = self.draw(now)
        if self.presence < 0.995:
            out = [_scaled(p, self.presence) for p in out]
        return out


def _scaled(p, k):
    if p[0] == "glow":
        return p[:5] + (p[5] * k,)
    if p[0] == "ring":
        return p[:5] + (p[5] * k, p[6])
    return p[:6] + (p[6] * k, p[7])


class Mycelium(Character):
    """Spores that bud off their nearest relative, drift, and fade back; faint threads between relations."""
    instrument = "mycelium"
    zoom = 1.15         # fills the picture: many small things, spread wide
    sway = 0.06         # a slow rocking, like a field in a breeze

    def __init__(self):
        super().__init__()
        self.spores: dict = {}      # id -> {x,y,size,alpha,tx,ty,tsize,talpha,rgb,phase}
        self.threads: list = []
        self.pop = 0.0

    def feed(self, now, visual):
        palette = [_rgb(p[1]) for p in visual.get("palette", []) if len(p) >= 2]
        seen = set()
        for row in visual.get("field", []):
            try:
                oid, sp, x, y, energy, life, frozen, seedling = row[:8]
                tx, ty = (float(x) + 0.5) / 8.0, (float(y) + 0.5) / 8.0
            except (ValueError, TypeError):
                continue
            seen.add(oid)
            size = 0.012 + 0.03 * clamp(float(energy)) if True else 0
            if seedling:
                size *= 0.5
            alpha = (0.3 + 0.5 * clamp(float(life))) * (0.6 if frozen else 1.0)
            rgb = palette[int(sp)] if 0 <= int(sp) < len(palette) else (150, 200, 110)
            s = self.spores.get(oid)
            if s is None:
                near = min(self.spores.values(), key=lambda o: (o["tx"] - tx) ** 2 + (o["ty"] - ty) ** 2, default=None)
                bx, by = (near["x"], near["y"]) if near and near["talpha"] > 0 else (tx, ty)
                s = self.spores[oid] = {"x": bx, "y": by, "size": 0.0, "alpha": 0.0,
                                        "phase": (hash(str(oid)) % 628) / 100.0}
            s.update(tx=tx, ty=ty, tsize=size, talpha=alpha, rgb=rgb)
        for oid, s in self.spores.items():
            if oid not in seen:
                s["tsize"], s["talpha"] = 0.0, 0.0
        self.threads = []
        for r in visual.get("relations", [])[:60]:
            try:
                self.threads.append(((float(r[0]) + 0.5) / 8, (float(r[1]) + 0.5) / 8,
                                     (float(r[2]) + 0.5) / 8, (float(r[3]) + 0.5) / 8))
            except (ValueError, TypeError, IndexError):
                pass
        limit = max(1, int(visual.get("limit") or 1))
        self.pop_target = clamp(len(seen) / limit)

    pop_target = 0.0

    def draw(self, now):
        dt = self.dt
        self.pop = approach(self.pop, self.pop_target, dt, 2.0)
        out = [("glow", 0.5, 0.5, 0.55, (110, 150, 100), 0.05 + 0.10 * self.pop)]
        for oid in list(self.spores):
            s = self.spores[oid]
            s["x"] = approach(s["x"], s["tx"], dt, 2.5)       # buds drift out slowly
            s["y"] = approach(s["y"], s["ty"], dt, 2.5)
            s["size"] = approach(s["size"], s["tsize"], dt, 1.5)
            s["alpha"] = approach(s["alpha"], s["talpha"], dt, 1.5)
            if s["talpha"] == 0.0 and s["alpha"] < 0.01:
                del self.spores[oid]
                continue
            breathe = 1.0 + 0.07 * math.sin(now * 0.4 + s["phase"])
            r = s["size"] * 3.0 * breathe
            if r > 0.004:
                out.append(("glow", s["x"] + 0.004 * math.sin(now * 0.11 + s["phase"]),
                            s["y"] + 0.004 * math.cos(now * 0.09 + s["phase"]), r, s["rgb"], s["alpha"]))
        for x1, y1, x2, y2 in self.threads:
            out.append(("line", x1, y1, x2, y2, (190, 210, 160), 0.09, 1.0))
        return out


class Orbital(Character):
    """The sun in the middle, each body circling on its real orbit with a long soft arc; slow ripples at collisions."""
    instrument = "orbital"
    zoom = 1.0          # big and open: the motion is the orbits themselves, so no extra turn
    SUN_RGB = (150, 215, 225)

    def __init__(self):
        super().__init__()
        self.bodies: dict = {}
        self.trails: list = []
        self.flashes: list = []
        self.colours = ((150, 215, 235), (240, 170, 70), (205, 140, 240), (120, 215, 130))

    def feed(self, now, visual):
        cols = visual.get("family_colours")
        if cols:
            self.colours = tuple(_rgb(c) for c in cols)
        seen = set()
        for row in visual.get("bodies", []):
            try:
                slot, fam, x, y, speed = row[:5]
                tx, ty = float(x) / 8.0, float(y) / 8.0
            except (ValueError, TypeError):
                continue
            seen.add(slot)
            b = self.bodies.get(slot)
            if b is None:
                b = self.bodies[slot] = {"x": tx, "y": ty, "alpha": 0.0}
            b.update(tx=tx, ty=ty, fam=int(fam) % len(self.colours), speed=clamp(float(speed)), talpha=1.0)
        for slot, b in self.bodies.items():
            if slot not in seen:
                b["talpha"] = 0.0
        self.trails = []
        for tr in visual.get("trails", [])[:12]:
            try:
                fam, pts = tr[0], tr[1]
                self.trails.append((int(fam) % len(self.colours), [(float(p[0]) / 8, float(p[1]) / 8, float(p[2])) for p in pts[-40:]]))
            except (ValueError, TypeError, IndexError):
                pass
        self.flashes = []
        for f in visual.get("flashes", [])[:8]:
            try:
                self.flashes.append((float(f[0]) / 8, float(f[1]) / 8, float(f[2])))
            except (ValueError, TypeError, IndexError):
                pass

    def draw(self, now):
        dt = self.dt
        out = [("glow", 0.5, 0.5, 0.10 + 0.01 * math.sin(now * 0.3), self.SUN_RGB, 0.55),
               ("glow", 0.5, 0.5, 0.28, self.SUN_RGB, 0.08)]
        for fam, pts in self.trails:
            rgb = self.colours[fam]
            for (x1, y1, a1), (x2, y2, _a2) in zip(pts, pts[1:]):
                out.append(("line", x1, y1, x2, y2, rgb, 0.35 * clamp(1.0 - a1 / 4.0), 2.0))
        for slot in list(self.bodies):
            b = self.bodies[slot]
            b["x"] = approach(b["x"], b["tx"], dt, 0.3)
            b["y"] = approach(b["y"], b["ty"], dt, 0.3)
            b["alpha"] = approach(b["alpha"], b["talpha"], dt, 1.0)
            if b["talpha"] == 0.0 and b["alpha"] < 0.01:
                del self.bodies[slot]
                continue
            out.append(("glow", b["x"], b["y"], 0.035 + 0.01 * b["speed"], self.colours[b["fam"]], 0.85 * b["alpha"]))
        for x, y, age in self.flashes:
            k = clamp(age / 3.0)
            out.append(("ring", x, y, 0.03 + 0.12 * k, (230, 220, 200), 0.35 * (1.0 - k), 2.0))
        return out


class Resonance(Character):
    """Sixteen soft points in a ring. A strike makes a point glow and a ring spread and fade slowly."""
    instrument = "resonance"
    zoom = 0.9          # compact, still: the only movement is the rings spreading from each strike
    spin = 0.004        # the whole ring turns once in about 26 minutes
    COLOURS = ((205, 140, 70), (200, 235, 235), (140, 160, 210), (215, 100, 110), (150, 205, 105), (165, 160, 150))

    def __init__(self):
        super().__init__()
        self.nodes: dict = {}
        self.rings: list = []       # [x, y, born, rgb]
        self.pulses: list = []
        self.damp = False

    @staticmethod
    def spot(o: int):
        a = 2 * math.pi * o / 16.0 - math.pi / 2
        return 0.5 + 0.30 * math.cos(a), 0.5 + 0.30 * math.sin(a)

    def feed(self, now, visual):
        colours = [_rgb(c) for c in visual.get("colours", [])] or list(self.COLOURS)
        muted = set(visual.get("muted", []))
        for row in visual.get("nodes", []):
            try:
                o, _c, _r, mat, energy = row[:5]
                o, energy = int(o), clamp(float(energy))
            except (ValueError, TypeError):
                continue
            n = self.nodes.setdefault(o, {"e": 0.0, "shown": 0.0, "last": 0.0})
            if energy > n["last"] + 0.25:                       # a new strike: one slow ring
                x, y = self.spot(o)
                self.rings.append([x, y, now, colours[int(mat) % len(colours)]])
                del self.rings[:-24]
            n.update(last=energy, e=energy, rgb=colours[int(mat) % len(colours)], muted=o in muted)
        self.damp = bool(visual.get("damp"))
        self.pulses = []
        for p in visual.get("pulses", [])[:20]:
            try:
                self.pulses.append((int(p[0]), int(p[1]), float(p[2])))
            except (ValueError, TypeError, IndexError):
                pass

    def draw(self, now):
        dt = self.dt
        life = 2.0 if self.damp else 5.0                       # Damp makes the ring-down short
        out = [("ring", 0.5, 0.5, 0.30, (200, 170, 130), 0.07, 1.5)]
        for a, b, prog in self.pulses:
            (x1, y1), (x2, y2) = self.spot(a % 16), self.spot(b % 16)
            out.append(("line", x1, y1, x2, y2, (220, 190, 150), 0.25 * (1.0 - prog), 1.5))
        for o, n in sorted(self.nodes.items()):
            tau = 0.15 if n["e"] > n["shown"] else 0.7          # quick to light, slow to fade
            n["shown"] = approach(n["shown"], n["e"], dt, tau)
            x, y = self.spot(o)
            base = 0.2 if not n.get("muted") else 0.07
            out.append(("glow", x, y, 0.025 + 0.05 * n["shown"], n["rgb"], clamp(base + 0.8 * n["shown"])))
        self.rings = [r for r in self.rings if now - r[2] < life]
        for x, y, born, rgb in self.rings:
            k = (now - born) / life
            out.append(("ring", x, y, 0.03 + 0.13 * k, rgb, 0.45 * (1.0 - k), 2.0))
        return out


CHARACTERS = {c.instrument: c for c in (Mycelium, Orbital, Resonance)}
