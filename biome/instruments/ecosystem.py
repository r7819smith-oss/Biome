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

Interactions (milestone 2C, with Roy's fungal spreading idea, 2026-12-02):

- **Spreading:** a healthy, grown organism sometimes infects an empty neighbouring cell
  (one of the eight around it) with a weaker, slightly mutated copy of itself, at a
  rate set by `spread`. The seedling starts weak and with its own vigour: some take hold
  and grow, others wither before they mature ("did not take"). The parent pays a little
  energy for each seedling. The population limit still applies, so the field can never
  fill beyond it; the player prunes by removing organisms.
- **Mutation:** a seedling's vigour, tone (brightness offset), tuning offset and
  lifespan vary from its parent's by an amount set by `mutation`; now and then (more
  with higher mutation) it turns into another species.
- **Harmonising:** an organism's tuning offset (in cents) is pulled towards its
  neighbours' and towards exact pitch at a rate set by `harmony`, so mutated seedlings
  slowly come into tune with the colony around them.
- **Crowding:** each neighbour beyond two drains energy; `resources` (0-1) softens it.
  Crowded colonies thin themselves out, leaving gaps that later spread fills again.

Neighbour reactions (2G follow-up, Roy: "subtle reactions to different seeds being next
to each other"). Each organism is touched by each neighbour of another species:

- a Drone feeds it a little (grounding: a slow trickle of energy);
- a Mist hazes it (a little darker);
- a Bloom makes it shimmer (a little brighter, and more motion);
- a Pluck or a Pulse excites it (a little more active).

The amounts are small and capped (REACTION_*), so they colour the field rather than
rule it. `reactions(o)` gives the sound side its share; `relations()` the pairs.

Spores (2G, found by the 60-minute autonomous test: at the default settings a field
left alone always died out, after 7 to 39 minutes in ten simulated hours):

- Each natural death leaves a spore where it died (the last SPORE_BANK are kept;
  organisms the player removes leave none, so pruning stays pruning).
- While fewer than SPORE_LOW organisms live, a spore sometimes sprouts into a young
  seedling of its species at its square (or next to it), at a rate set by
  `resources`; at resources 0 nothing sprouts and a field can still die out.
- All notes off, switching away and planting nothing leave no spores: an empty field
  stays empty until something is planted.

Contest (second growth, SG-B; Roy's dice-roll idea): neighbours of different species
now and then roll a d20 each (plus a little for energy); the loser turns into the
winner's species over CONVERT_S. Its `species` is the new one from the moment it loses
(so it reacts and spreads as the winner's kind), and `was` remembers the old one while
its colour and sound cross over. One species can come to rule the field, but not
predictably; mutation and spores can still bring others back.

Movement (second growth, SG-A; Roy, 2026-12-02: organisms move "now and then"): with
`movement` above 0 a grown organism sometimes glides to a free neighbouring square over
MOVE_S (at 0.5 about once every one to two minutes each; at 1 about every 20 s). It
keeps its old square (`cell`) until it arrives, and the new one is reserved, so its
pitch and neighbours change once it settles while its picture and pan glide.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

SPECIES = ("drone", "mist", "pluck", "pulse", "bloom", "spore",    # Pulse, Bloom: 2D
           "wanderer", "resonator")                                # Spore: SG-D; SG-E
SPECIES_NAMES = ("Drone", "Mist", "Pluck", "Pulse", "Bloom", "Spore", "Wanderer", "Resonator")

MAX_ORGANISMS = 16          # spec §7.1 minimum viable version
MAX_RESIDUES = 4
RESIDUE_S = 4.0             # how long a residue takes to fade away
CULL_INTERVAL = 1.0         # seconds between withering organisms over the limit
YOUTH = 0.25                # fraction of life spent growing
OLD_AGE = 0.8               # fraction of life after which old age drains energy
DEATH_ENERGY = 0.03         # below this an organism dies
LIFESPAN_SPREAD = 0.25      # each organism lives within +/- this fraction of the setting
SEED_ENERGY = 0.2           # a seedling starts with this fraction of its parent's energy
SEED_COST = 0.08            # energy the parent gives up for each seedling
SPREAD_PER_S = 0.06         # chance per second of spreading at spread 1 and full energy
TAKE_HOLD = 0.15            # a seedling below this energy when its youth ends withers
SPORE_BANK = 8              # natural deaths remembered as spores (2G)
SPORE_LOW = 3               # spores sprout only while fewer than this many organisms live
SPORE_PER_S = 0.1           # chance per second of a sprout at resources 1
SPORE_ENERGY = 0.15
DRONE_FEED = 0.004          # energy per second a Drone neighbour gives (2G follow-up)
REACTION_TONE = 0.1         # brightness offset per Mist (darker) or Bloom (brighter)
REACTION_RATE = 0.12        # activity added per Pluck or Pulse neighbour
REACTION_MOTION = 0.15      # motion added per Bloom neighbour
REACTION_CAP = 3            # at most this many neighbours count for each kind
WEAK_VIGOUR = 0.7          # a seedling less vigorous than this fades instead of growing
MAX_DETUNE = 40.0           # cents
LINK_S = 12.0               # how long a seedling is shown linked to its parent
CONTEST_PER_S = 1 / 15      # rolls per second per touching pair at Contest 1 (SG-B)
CONVERT_S = 15.0            # a loser becomes the winner's species over this long
ENERGY_BONUS = 3            # added to a d20 roll at full energy
ALLY_BONUS = 3              # added for each extra organism on the same side (Roy 2026-12-04)
MAX_CONVERTING = 4          # at most this many conversions at once
MOVE_PER_S = 0.044          # chance per second of a move at Movement 1 (SG-A)
MOVE_S = 3.0                # a move glides over this long
NEIGHBOURS = tuple((dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)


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
    vigour: float = 1.0     # how strongly it grows while young (seedlings vary, 2C)
    tone: float = 0.0       # brightness offset, -0.3 to 0.3 (mutation)
    detune: float = 0.0     # tuning offset in cents (mutation; harmonising pulls it to 0)
    parent: int | None = None   # the organism it spread from, if any
    seedling: bool = False  # spread rather than planted: may fail to take hold
    origin: tuple | None = None  # moving (SG-A): the square it left, until it arrives
    dest: tuple | None = None    # moving: the square it is gliding to (kept free for it)
    moved: float = 0.0           # seconds into the glide
    was: int | None = None       # converting (SG-B): the species it is turning from
    converted: float = 0.0       # seconds into the conversion
    rolls: tuple = ()            # (the winning roll, its side's roll) while converting

    @property
    def cell(self) -> tuple[int, int]:
        """Its square. While it glides to another (SG-A) this stays the square it left,
        so its pitch and its neighbours change only once it has settled."""
        if self.origin is not None:
            return self.origin
        return int(round(self.x)), int(round(self.y))

    @property
    def converting(self) -> float | None:
        """How far a conversion has gone, 0-1, or None (SG-B)."""
        return min(1.0, self.converted / CONVERT_S) if self.was is not None else None

    @property
    def home(self) -> tuple[int, int]:
        """Where it lives once any glide is over (saved in presets)."""
        return self.dest if self.dest is not None else self.cell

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
        self.spores: list[tuple[int, int, int]] = []   # (x, y, species) of natural deaths
        self.sprouted = 0
        self._next_id = 1
        self._cull_wait = 0.0
        self.born = 0           # counters, for diagnostics and tests
        self.died = 0
        self.spread_count = 0
        self.moved_count = 0
        self.contests = 0
        self.conversions = 0
        self.results: list = []         # (((species, roll, members), ... highest first),
                                        # ids that lost, None for a tie) since last emptied

    # Changes from the player ----------------------------------------------------

    def at(self, cell: tuple[int, int]) -> Organism | None:
        cell = tuple(cell)
        for o in self.organisms.values():
            if o.cell == cell or o.dest == cell:       # a glide's target is taken too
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
        self.spores.clear()                      # an emptied field stays empty

    # Time -------------------------------------------------------------------------

    def neighbours(self, o: Organism) -> list[Organism]:
        x, y = o.cell
        cells = {(x + dx, y + dy) for dx, dy in NEIGHBOURS}
        return [n for n in self.organisms.values() if n.cell in cells]

    def relations(self) -> list[tuple[Organism, Organism]]:
        """Neighbouring organisms of different species, each pair once (2G follow-up)."""
        out = []
        for o in self.organisms.values():
            for n in self.neighbours(o):
                if n.species != o.species and o.id < n.id and not (o.seedling or n.seedling):
                    out.append((o, n))
        return out

    def reactions(self, o: Organism) -> tuple[float, float, float]:
        """(tone offset, activity factor, motion added) from o's neighbours of other
        species: Mist darkens, Bloom brightens and adds motion, Pluck and Pulse excite."""
        count = [0] * len(SPECIES)
        for n in self.neighbours(o):
            if n.species != o.species and not n.seedling:
                count[n.species] += 1
        c = [min(REACTION_CAP, k) for k in count]
        tone = REACTION_TONE * (c[4] - c[1])
        rate = 1.0 + REACTION_RATE * (c[2] + c[3])
        motion = REACTION_MOTION * c[4]
        return tone, rate, motion

    def step(self, dt: float, growth: float = 1.0, limit: int = MAX_ORGANISMS,
             spread: float = 0.0, mutation: float = 0.0, resources: float = 1.0,
             harmony: float = 0.0, lifespan: float | None = None,
             movement: float = 0.0, contest: float = 0.0,
             spread_limit: int | None = None) -> list[int]:
        """Advance by `dt` seconds. `growth` scales how fast energy changes (1 = normal);
        `spread` (0-1+), `mutation` (0-1), `resources` (0-1) and `harmony` (0-1) shape the
        interactions (2C); `movement` (0-1) how often organisms move (SG-A); `contest`
        (0-1) how often neighbours of different species roll for each other (SG-B); `lifespan` is the setting seedlings start from;
        `spread_limit` (the build-up): spreading and sprouting stop at this many, while
        organisms over it are left alone (only `limit` thins them out). Returns the ids
        of organisms that died in this step."""
        dt = max(0.0, min(0.5, dt))       # a long stall must not age everything at once
        dead = []
        limit = max(1, min(MAX_ORGANISMS, int(limit)))
        crowd = {o.id: len(self.neighbours(o)) for o in self.organisms.values()}
        fed = {o.id: min(REACTION_CAP, sum(1 for n in self.neighbours(o)
                                           if n.species == 0 and o.species != 0 and not n.seedling))
               for o in self.organisms.values()}
        for o in self.organisms.values():
            o.phase = (o.phase + dt * (0.15 + 0.6 * o.energy)) % 1.0
            if o.frozen:
                continue
            o.age += dt
            life = o.life
            if life < YOUTH:
                # reaches about 95% of full energy by the end of youth at growth 1
                change = growth * o.vigour * 3.0 / (YOUTH * o.lifespan) * (1.0 - o.energy)
                if o.seedling and o.vigour < WEAK_VIGOUR:
                    change = -0.01 * growth      # a weak seedling fades instead
            elif life < OLD_AGE:
                change = -0.004 * growth
            else:
                change = -(0.02 + 0.2 * o.energy) * growth
            crowded = max(0, crowd[o.id] - 2)
            change -= crowded * 0.012 * (1.0 - 0.8 * max(0.0, min(1.0, resources)))
            change += 0.35 * o.feed
            change += DRONE_FEED * fed[o.id]          # a Drone neighbour grounds it
            o.energy = max(0.0, min(1.0, o.energy + change * dt))
            failed = o.seedling and life >= YOUTH and o.energy < TAKE_HOLD
            if o.age >= o.lifespan or failed or (life >= YOUTH and o.energy < DEATH_ENERGY):
                dead.append(o.id)
            elif life >= YOUTH:
                o.seedling = False               # it took hold
        for oid in dead:
            o = self.organisms[oid]
            self.spores.append((*o.cell, o.species))
            self.remove(oid)
        del self.spores[:-SPORE_BANK]
        grow_to = limit if spread_limit is None else max(1, min(limit, int(spread_limit)))
        if len(self.organisms) < min(SPORE_LOW, grow_to) and self.spores:
            self._sprout(dt, resources, lifespan)
        if harmony > 0:
            self._harmonise(dt, harmony)
        if spread > 0:
            self._spread(dt, spread, mutation, grow_to, lifespan)
        self._move(dt, movement)
        self._contest(dt, contest)
        # Over the population limit (it was turned down): the weakest withers.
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

    def _contest(self, dt: float, contest: float) -> None:
        """Contest (SG-B; Roy, 2026-12-02: "like a dnd dice roll, between Bloom and
        Mist, if Mist wins, then the Bloom gradually becomes another Mist"; group fights
        Roy, 2026-12-04: "if multiple seeds are next to each other this should contribute
        to the fight ... 1 orange, 1 green and 1 blue are all adjacent and fighting each
        other. Chance then plays its role").

        Now and then a fight breaks out around an organism that touches another species:
        it and its neighbours take part, each species present is one side. Every side
        rolls a d20, plus up to ENERGY_BONUS for its members' average energy, plus
        ALLY_BONUS for each member beyond the first. The highest roll wins (a tie at the
        top does nothing); the lowest side loses, and its members that touch a winner
        turn into the winner's species over CONVERT_S, keeping their squares, energy and
        age. In a three-way fight the middle side is left as it is. No species gets a
        better die. Frozen organisms, seedlings and organisms already converting take no
        part."""
        for o in self.organisms.values():              # conversions under way
            if o.was is not None and not o.frozen:
                o.converted += dt
                if o.converted >= CONVERT_S:
                    o.was, o.converted, o.rolls = None, 0.0, ()
                    self.conversions += 1
        c = max(0.0, min(1.0, contest))
        if c <= 0:
            return

        def free(o):
            return not (o.frozen or o.seedling or o.was is not None)

        busy = sum(1 for o in self.organisms.values() if o.was is not None)
        chance = CONTEST_PER_S * c * dt / 2            # two organisms per touching pair
        for x in list(self.organisms.values()):
            if busy >= MAX_CONVERTING:
                return
            if not free(x):
                continue
            group = [x] + [n for n in self.neighbours(x) if free(n)]
            kinds = sorted({o.species for o in group})
            if len(kinds) < 2 or self.rng.random() >= chance:
                continue
            self.contests += 1
            sides = []
            for sp in kinds:
                members = [o for o in group if o.species == sp]
                energy = sum(o.energy for o in members) / len(members)
                roll = self.rng.randint(1, 20) + int(round(ENERGY_BONUS * energy)) + \
                    ALLY_BONUS * (len(members) - 1)
                sides.append((sp, roll, members))
            sides.sort(key=lambda side: -side[1])
            summary = tuple((sp, roll, len(m)) for sp, roll, m in sides)
            if sides[0][1] == sides[1][1]:
                self.results.append((summary, None))       # a tie
                continue
            win_sp, win_roll, winners = sides[0]
            low = sides[-1][1]
            lost = []
            for sp, roll, members in sides[1:]:
                if roll != low:
                    continue
                for o in members:
                    if busy >= MAX_CONVERTING:
                        break
                    if any(self._touching(o, w) for w in winners):
                        o.rolls = (win_roll, roll)
                        o.was, o.converted = o.species, 0.0
                        o.species = win_sp
                        lost.append(o.id)
                        busy += 1
            self.results.append((summary, tuple(lost)))

    @staticmethod
    def _touching(a: Organism, b: Organism) -> bool:
        return (a.cell[0] - b.cell[0], a.cell[1] - b.cell[1]) in NEIGHBOURS

    def _move(self, dt: float, movement: float) -> None:
        """Movement (SG-A; Roy, 2026-12-02: "now and then"): a grown, unfrozen organism
        sometimes glides to a free square next to it, over MOVE_S, preferring squares
        with fewer neighbours. Frozen organisms and seedlings stay put; a frozen one
        stops mid-glide until it is unfrozen."""
        m = max(0.0, min(1.0, movement))
        for o in list(self.organisms.values()):
            if o.frozen:
                continue
            if o.dest is not None:
                o.moved += dt
                t = min(1.0, o.moved / MOVE_S)
                k = t * t * (3 - 2 * t)                 # eased: starts and ends gently
                (fx, fy), (tx, ty) = o.origin, o.dest
                o.x, o.y = fx + (tx - fx) * k, fy + (ty - fy) * k
                if t >= 1.0:
                    o.x, o.y = float(tx), float(ty)
                    o.origin = o.dest = None
                    o.moved = 0.0
                    self.moved_count += 1
                continue
            if m <= 0 or o.seedling or self.rng.random() >= MOVE_PER_S * m * m * dt:
                continue
            x, y = o.cell
            free = [(x + dx, y + dy) for dx, dy in NEIGHBOURS
                    if 0 <= x + dx < 8 and 0 <= y + dy < 8 and self.at((x + dx, y + dy)) is None]
            if not free:
                continue
            weights = [1.0 / (1 + sum(1 for n in self.organisms.values()
                                      if n is not o and max(abs(n.home[0] - c[0]),
                                                            abs(n.home[1] - c[1])) == 1))
                       for c in free]
            o.origin, o.dest, o.moved = (x, y), self.rng.choices(free, weights)[0], 0.0

    def _sprout(self, dt: float, resources: float, lifespan: float | None) -> None:
        if self.rng.random() >= SPORE_PER_S * max(0.0, min(1.0, resources)) * dt:
            return
        x, y, species = self.spores.pop(self.rng.randrange(len(self.spores)))
        cells = [(x, y)] + [(x + dx, y + dy) for dx, dy in NEIGHBOURS]
        free = [c for c in cells if 0 <= c[0] < 8 and 0 <= c[1] < 8 and self.at(c) is None]
        if not free:
            return
        o = self.plant(free[0], species, SPORE_ENERGY, lifespan or 120.0)
        if o is not None:
            o.seedling = True                    # shown as a hollow ring until it takes hold
            self.sprouted += 1

    def _harmonise(self, dt: float, harmony: float) -> None:
        targets = {}
        for o in self.organisms.values():
            near = self.neighbours(o)
            # towards the neighbours' average, which itself drifts towards exact pitch
            mean = sum(n.detune for n in near) / len(near) if near else 0.0
            targets[o.id] = 0.5 * mean
        rate = min(1.0, 0.15 * harmony * dt)
        for o in self.organisms.values():
            if not o.frozen:
                o.detune += (targets[o.id] - o.detune) * rate

    def _spread(self, dt: float, spread: float, mutation: float, limit: int,
                lifespan: float | None) -> None:
        for o in list(self.organisms.values()):
            if len(self.organisms) >= limit:
                return
            if o.frozen or o.seedling or not (YOUTH <= o.life < OLD_AGE) or o.energy < 0.5:
                continue
            if self.rng.random() >= SPREAD_PER_S * spread * o.energy * dt:
                continue
            x, y = o.cell
            free = [(x + dx, y + dy) for dx, dy in NEIGHBOURS
                    if 0 <= x + dx < 8 and 0 <= y + dy < 8 and self.at((x + dx, y + dy)) is None]
            if not free:
                continue
            self._seed(o, self.rng.choice(free), mutation, lifespan)

    def _seed(self, parent: Organism, cell: tuple[int, int], mutation: float,
              lifespan: float | None) -> Organism:
        m = max(0.0, min(1.0, mutation))
        r = self.rng
        species = parent.species
        if r.random() < 0.15 * m:
            species = r.randrange(len(SPECIES))
        base = (lifespan or parent.lifespan) * (1 + r.uniform(-LIFESPAN_SPREAD, LIFESPAN_SPREAD))
        child = Organism(self._next_id, species, float(cell[0]), float(cell[1]),
                         max(0.05, parent.energy * SEED_ENERGY), max(1.0, base),
                         phase=r.random(), parent=parent.id, seedling=True,
                         vigour=max(0.2, min(1.4, 0.85 + r.gauss(0, 0.15 + 0.35 * m))),
                         tone=max(-0.3, min(0.3, parent.tone + r.gauss(0, 0.12 * m))),
                         detune=max(-MAX_DETUNE, min(MAX_DETUNE,
                                                     parent.detune + r.gauss(0, 25 * m))))
        self._next_id += 1
        self.organisms[child.id] = child
        parent.energy = max(0.0, parent.energy - SEED_COST)
        self.born += 1
        self.spread_count += 1
        return child

    def seed_species(self, species: int, mutation: float, limit: int,
                     lifespan: float | None, energy: float = 0.3) -> Organism | None:
        """A seed on request (2G, Roy: a button "to prompt a seed or mutation"): the
        strongest grown organism of the species spreads a mutated seedling into a free
        neighbouring square at once; with none that can, a young organism of the
        species appears in a random empty square. None if the field is full."""
        if len(self.organisms) >= max(1, min(MAX_ORGANISMS, int(limit))):
            return None
        parents = sorted((o for o in self.organisms.values()
                          if o.species == species and not o.seedling),
                         key=lambda o: -o.energy)
        for o in parents:
            x, y = o.cell
            free = [(x + dx, y + dy) for dx, dy in NEIGHBOURS
                    if 0 <= x + dx < 8 and 0 <= y + dy < 8 and self.at((x + dx, y + dy)) is None]
            if free:
                return self._seed(o, self.rng.choice(free), mutation, lifespan)
        empty = [(x, y) for x in range(8) for y in range(8) if self.at((x, y)) is None]
        if not empty:
            return None
        return self.plant(self.rng.choice(empty), species, energy,
                          lifespan or 120.0, limit)

    def links(self) -> list[tuple[Organism, Organism]]:
        """Young seedlings and the organisms they spread from (for the picture)."""
        out = []
        for o in self.organisms.values():
            p = self.organisms.get(o.parent) if o.parent else None
            if p is not None and o.age < LINK_S:
                out.append((p, o))
        return out

    # State ------------------------------------------------------------------------

    def save(self) -> dict:
        return {"organisms": [{"species": o.species, "x": float(o.home[0]), "y": float(o.home[1]),
                               "energy": round(o.energy, 4), "lifespan": round(o.lifespan, 2),
                               "age": round(o.age, 2), "frozen": o.frozen,
                               "vigour": round(o.vigour, 3), "tone": round(o.tone, 3),
                               "detune": round(o.detune, 2)}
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
                             bool(item.get("frozen", False)), phase=self.rng.random(),
                             vigour=max(0.2, min(1.4, float(item.get("vigour", 1.0)))),
                             tone=max(-0.3, min(0.3, float(item.get("tone", 0.0)))),
                             detune=max(-MAX_DETUNE, min(MAX_DETUNE, float(item.get("detune", 0.0)))))
            except (KeyError, TypeError, ValueError):
                continue
            if self.at(o.cell) is None:
                self.organisms[o.id] = o
                self._next_id += 1
