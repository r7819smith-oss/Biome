"""MYCELIUM's ecosystem (Stage 2, milestone 2A; DESIGN_SPEC.md §7.1).

A small simulation of organisms on the 8 x 8 field. It makes no sound and knows nothing
about MIDI, the screen or the audio server: the MYCELIUM instrument (mycelium.py) plants,
feeds and removes organisms and turns the result into lights, pictures and (from 2B)
sound. It is advanced in steps (about 20 a second) on the control thread.

The life of an organism, in 2A:

- It is planted with some energy (more for a harder pad press).
- While young it grows: its energy rises towards full, faster with a higher growth rate.
- In middle age its energy slowly falls; pressure on its pad feeds it.
- Old age (the last fifth of its lifespan) drains it faster, so it fades out gently.
- It dies when its lifespan is over or its energy runs out, leaving a short fading
  residue (spec: "an organism's death leaves a fading sonic residue").
- A frozen (protected) organism does not age, grow or lose energy until it is unfrozen.

Bounds (spec §7.1 "avoid uncontrolled exponential population growth", §9 bounded
voices): at most MAX_ORGANISMS living organisms, and at most MAX_RESIDUES residues. If
the population limit is turned down below the number alive, the weakest unfrozen
organism withers, one every CULL_INTERVAL seconds, so nothing vanishes all at once.

Interactions between organisms, movement, reproduction and mutation arrive in 2C.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

SPECIES = ("drone", "mist", "pluck")
SPECIES_NAMES = ("Drone", "Mist", "Pluck")

MAX_ORGANISMS = 16          # spec §7.1 minimum viable version
MAX_RESIDUES = 4
RESIDUE_S = 4.0             # how long a residue takes to fade away
CULL_INTERVAL = 1.0         # seconds between withering organisms over the limit
YOUTH = 0.25                # fraction of life spent growing
OLD_AGE = 0.8               # fraction of life after which old age drains energy
DEATH_ENERGY = 0.03         # below this an organism dies
LIFESPAN_SPREAD = 0.25      # each organism lives within +/- this fraction of the setting


@dataclass
class Organism:
    id: int
    species: int            # index into SPECIES
    x: float                # field position, 0-7 (centre of a cell is a whole number)
    y: float                # 0 = top row, as on the Launchpad
    energy: float           # 0-1
    lifespan: float         # seconds
    age: float = 0.0        # seconds lived (frozen time does not count)
    frozen: bool = False
    feed: float = 0.0       # pressure on its pad, 0-1, applied each step
    phase: float = field(default=0.0)   # for the pulsing of its lights, 0-1

    @property
    def cell(self) -> tuple[int, int]:
        return int(round(self.x)), int(round(self.y))

    @property
    def life(self) -> float:
        """How far through its life it is, 0-1."""
        return min(1.0, self.age / self.lifespan) if self.lifespan > 0 else 1.0


@dataclass
class Residue:
    x: float
    y: float
    species: int
    left: float = RESIDUE_S     # seconds until gone

    @property
    def strength(self) -> float:
        return max(0.0, self.left / RESIDUE_S)


class Ecosystem:
    def __init__(self, rng: random.Random | None = None):
        self.rng = rng or random.Random()
        self.organisms: dict[int, Organism] = {}
        self.residues: list[Residue] = []
        self._next_id = 1
        self._cull_wait = 0.0
        self.born = 0           # counters, for diagnostics and tests
        self.died = 0

    # Changes from the player ----------------------------------------------------

    def at(self, cell: tuple[int, int]) -> Organism | None:
        for o in self.organisms.values():
            if o.cell == tuple(cell):
                return o
        return None

    def plant(self, cell: tuple[int, int], species: int, energy: float, lifespan: float,
              limit: int = MAX_ORGANISMS) -> Organism | None:
        """A new organism in an empty cell; None if the cell is taken or the field full."""
        x, y = int(cell[0]), int(cell[1])
        if not (0 <= x < 8 and 0 <= y < 8) or self.at((x, y)) is not None:
            return None
        if len(self.organisms) >= max(1, min(MAX_ORGANISMS, int(limit))):
            return None
        spread = 1.0 + self.rng.uniform(-LIFESPAN_SPREAD, LIFESPAN_SPREAD)
        o = Organism(self._next_id, int(species) % len(SPECIES), float(x), float(y),
                     max(0.05, min(1.0, float(energy))), max(1.0, lifespan * spread),
                     phase=self.rng.random())
        self._next_id += 1
        self.organisms[o.id] = o
        self.born += 1
        return o

    def remove(self, oid: int, residue: bool = True) -> None:
        o = self.organisms.pop(oid, None)
        if o is None:
            return
        self.died += 1
        if residue:
            self.residues.append(Residue(o.x, o.y, o.species))
            del self.residues[:-MAX_RESIDUES]

    def clear(self, residue: bool = True) -> None:
        for oid in list(self.organisms):
            self.remove(oid, residue)
        if not residue:
            self.residues.clear()

    # Time -------------------------------------------------------------------------

    def step(self, dt: float, growth: float = 1.0, limit: int = MAX_ORGANISMS) -> list[int]:
        """Advance by `dt` seconds. `growth` scales how fast energy changes (1 = normal).
        Returns the ids of organisms that died in this step."""
        dt = max(0.0, min(0.5, dt))       # a long stall must not age everything at once
        dead = []
        for o in self.organisms.values():
            o.phase = (o.phase + dt * (0.15 + 0.6 * o.energy)) % 1.0
            if o.frozen:
                continue
            o.age += dt
            life = o.life
            if life < YOUTH:
                # reaches about 95% of full energy by the end of youth at growth 1
                change = growth * 3.0 / (YOUTH * o.lifespan) * (1.0 - o.energy)
            elif life < OLD_AGE:
                change = -0.004 * growth
            else:
                change = -(0.02 + 0.2 * o.energy) * growth
            change += 0.35 * o.feed
            o.energy = max(0.0, min(1.0, o.energy + change * dt))
            if o.age >= o.lifespan or (life >= YOUTH and o.energy < DEATH_ENERGY):
                dead.append(o.id)
        for oid in dead:
            self.remove(oid)
        # Over the population limit (it was turned down): the weakest withers.
        limit = max(1, min(MAX_ORGANISMS, int(limit)))
        self._cull_wait = max(0.0, self._cull_wait - dt)
        if len(self.organisms) > limit and self._cull_wait == 0.0:
            unfrozen = [o for o in self.organisms.values() if not o.frozen]
            if unfrozen:
                weakest = min(unfrozen, key=lambda o: (o.energy, -o.age))
                self.remove(weakest.id)
                dead.append(weakest.id)
                self._cull_wait = CULL_INTERVAL
        for r in self.residues:
            r.left -= dt
        self.residues = [r for r in self.residues if r.left > 0]
        return dead

    # State ------------------------------------------------------------------------

    def save(self) -> dict:
        return {"organisms": [{"species": o.species, "x": o.x, "y": o.y,
                               "energy": round(o.energy, 4), "lifespan": round(o.lifespan, 2),
                               "age": round(o.age, 2), "frozen": o.frozen}
                              for o in self.organisms.values()]}

    def restore(self, state: dict) -> None:
        self.clear(residue=False)
        for item in state.get("organisms", [])[:MAX_ORGANISMS]:
            try:
                o = Organism(self._next_id, int(item["species"]) % len(SPECIES),
                             max(0.0, min(7.0, float(item["x"]))),
                             max(0.0, min(7.0, float(item["y"]))),
                             max(0.0, min(1.0, float(item["energy"]))),
                             max(1.0, float(item["lifespan"])),
                             max(0.0, float(item.get("age", 0.0))),
                             bool(item.get("frozen", False)), phase=self.rng.random())
            except (KeyError, TypeError, ValueError):
                continue
            if self.at(o.cell) is None:
                self.organisms[o.id] = o
                self._next_id += 1
