"""Scenes (Performance stage, milestone GIG-B; DESIGN_SPEC.md R15, AD-54).

A scene is a whole-rig setting for a gig: which instrument is in front, which (if any)
plays in the background, every parameter of both, their chosen sounds and the
background level. Recalling one changes the rig over the Swap fade (System page):
levels and settings glide, instruments change places the way the Instruments page
does. A scene is settings, not a recording. GIG-C: it also holds what is alive in each
instrument (MYCELIUM's organisms, ORBITAL's objects and forces; SEDIMENT's sound memory
is audio and is not kept), and brings it back only while the scene's "keep what's alive"
switch is on (off by default). Master volume and Mute are never in a scene: they are
safety controls.

- `SceneStore` keeps eight slots in one small JSON file beside the settings.
- `plan_roles` finds the shortest list of the session's own role changes that turns
  the instruments now playing into the scene's pair.
- `ScenePlayer` runs a recall on the control thread, a little each pass, so it never
  blocks the audio or a controller.
"""

from __future__ import annotations

import json
import os
import tempfile
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

from .climate import GLIDE_S as GLIDE_S_MIN
from .parameters import SHARED_PARAMETER_IDS
from .session import PLAYERS_MAX_DSP

FORMAT = "biome-scenes"
VERSION = 1
SLOTS = 8
MAX_NAME = 30


class SceneError(Exception):
    """A scene operation that cannot be done; the message is for the player."""


@dataclass
class Scene:
    name: str
    front: str                                  # instrument id
    front_values: dict = field(default_factory=dict)
    front_samples: dict = field(default_factory=dict)
    bed: str | None = None                      # instrument id, or None: no background
    bed_values: dict = field(default_factory=dict)
    bed_samples: dict = field(default_factory=dict)
    bed_level: float = -6.0                     # dB
    saved: str = ""
    # GIG-C: what is alive in each instrument (its save_state()), always captured; it is
    # brought back on recall only while `keep_alive` is on (off by default, per scene).
    keep_alive: bool = False
    front_state: dict = field(default_factory=dict)
    bed_state: dict = field(default_factory=dict)
    # 0.10.0 (mixer): the other instruments playing, [{"id", "values", "samples", "state", "db"}], and every player's
    # mixer state {id: {"db", "mute", "solo"}}. Settings only: an extra's living state is not kept.
    extras: list = field(default_factory=list)
    mix: dict = field(default_factory=dict)
    climate: dict = field(default_factory=dict)  # 0.11.1a1: the four climate dials ({"energy": 0.3, ...}); an old scene has none (neutral)
    connect: dict | None = None                 # 0.11.3a1: the relationships' Strengths ({"struck": 0.5}) and master; None in a scene saved before them (0.11.3a2: left as they are)
    memory: list = field(default_factory=list)  # 0.12.70a1 (E4): the musical-memory scrapbook at save time (up to 60 moments); brought back only with "Scenes keep the memory"
    music: dict = field(default_factory=dict)   # 0.10.6a4: the global Tempo, Key and Scale ({"tempo": 90, ...}); empty in old scenes

    def to_json(self) -> dict:
        return {"name": self.name, "front": self.front, "front_values": self.front_values,
                "front_samples": self.front_samples, "bed": self.bed,
                "bed_values": self.bed_values, "bed_samples": self.bed_samples,
                "bed_level": self.bed_level, "saved": self.saved,
                "keep_alive": self.keep_alive, "front_state": self.front_state,
                "bed_state": self.bed_state, "extras": self.extras, "mix": self.mix, "music": self.music,
                "climate": self.climate, "connect": self.connect, "memory": self.memory}

    @staticmethod
    def from_json(data) -> "Scene | None":
        """A scene from the file, or None if it is not usable (damaged entries are
        skipped, never fatal)."""
        if not isinstance(data, dict) or not isinstance(data.get("front"), str):
            return None

        def numbers(d) -> dict:
            return {str(k): float(v) for k, v in (d if isinstance(d, dict) else {}).items()
                    if isinstance(v, (int, float)) and not isinstance(v, bool)}

        def sounds(d) -> dict:
            return {str(k): v for k, v in (d if isinstance(d, dict) else {}).items()
                    if isinstance(v, str) and v}

        bed = data.get("bed")
        level = data.get("bed_level", -6.0)
        return Scene(name=clean_name(data.get("name", "Scene"), fallback=True),
                     front=data["front"], front_values=numbers(data.get("front_values")),
                     front_samples=sounds(data.get("front_samples")),
                     bed=bed if isinstance(bed, str) and bed and bed != data["front"] else None,
                     bed_values=numbers(data.get("bed_values")),
                     bed_samples=sounds(data.get("bed_samples")),
                     bed_level=float(level) if isinstance(level, (int, float)) else -6.0,
                     saved=str(data.get("saved", "")),
                     keep_alive=data.get("keep_alive") is True,
                     front_state=data["front_state"] if isinstance(data.get("front_state"), dict) else {},
                     bed_state=data["bed_state"] if isinstance(data.get("bed_state"), dict) else {},
                     extras=_clean_extras(data.get("extras")), mix=_clean_mix(data.get("mix")),
                     music=numbers(data.get("music")), memory=_clean_memory(data.get("memory")),
                     climate={k: max(-1.0, min(1.0, v)) for k, v in numbers(data.get("climate")).items()
                              if k in ("energy", "density", "stability", "rate", "weather")},
                     connect=({k: max(-1.0, min(1.0, v)) for k, v in numbers(data.get("connect")).items()
                               if k in ("master", "struck", "shelter", "remember", "replay")} if isinstance(data.get("connect"), dict) else None))


def _clean_memory(raw) -> list:
    """The saved scrapbook: only well-formed moments, at most 60 (checked again when it is brought back)."""
    from .scrapbook import SCENE_MOMENTS, clean_moment
    out = []
    for d in raw[:SCENE_MOMENTS] if isinstance(raw, list) else []:
        if clean_moment(d, 0.0) is not None:
            out.append(d)
    return out


def _clean_extras(raw) -> list:
    out = []
    for item in raw if isinstance(raw, list) else []:
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            out.append({"id": item["id"],
                        "values": {str(k): float(v) for k, v in (item.get("values") or {}).items()
                                   if isinstance(v, (int, float)) and not isinstance(v, bool)},
                        "samples": {str(k): v for k, v in (item.get("samples") or {}).items()
                                    if isinstance(v, str) and v},
                        "state": item["state"] if isinstance(item.get("state"), dict) else {},
                        "db": float(item["db"]) if isinstance(item.get("db"), (int, float)) else 0.0})
    return out[:4]


def _clean_mix(raw) -> dict:
    out = {}
    for iid, m in (raw.items() if isinstance(raw, dict) else []):
        if isinstance(m, dict):
            db = m.get("db", 0.0)
            out[str(iid)] = {"db": float(db) if isinstance(db, (int, float)) and not isinstance(db, bool) else 0.0,
                             "mute": m.get("mute") is True, "solo": m.get("solo") is True}
    return out


def clean_name(name, fallback: bool = False) -> str:
    name = " ".join(str(name).split())[:MAX_NAME]
    if not name:
        if fallback:
            return "Scene"
        raise SceneError("A scene needs a name.")
    return name


class SceneStore:
    """Eight slots, each a Scene or None, in `scenes.json`. Written whole, to a temporary
    file first, so a crash never leaves half a file. A damaged or newer file is left
    alone and the slots start empty (the next save then replaces it)."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.slots: list[Scene | None] = [None] * SLOTS
        self.problem = ""
        self.load()

    def load(self) -> None:
        self.slots, self.problem = [None] * SLOTS, ""
        if not self.path.exists():
            return
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if data.get("format") != FORMAT or int(data.get("version", 0)) > VERSION:
                raise ValueError("not a scenes file this BIOME can read")
            for i, item in enumerate(list(data.get("scenes", []))[:SLOTS]):
                self.slots[i] = Scene.from_json(item)
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            self.slots = [None] * SLOTS
            self.problem = f"The scenes file could not be read ({exc}); starting empty."

    def _write(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = {"format": FORMAT, "version": VERSION,
                "scenes": [s.to_json() if s else None for s in self.slots]}
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".scenes-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=1)
            os.replace(tmp, self.path)
        except OSError:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise

    @staticmethod
    def _index(i: int) -> int:
        if not 0 <= int(i) < SLOTS:
            raise SceneError(f"There is no scene {int(i) + 1}.")
        return int(i)

    def put(self, i: int, scene: Scene) -> None:
        i = self._index(i)
        scene.saved = time.strftime("%Y-%m-%dT%H:%M:%S")
        old, self.slots[i] = self.slots[i], scene
        try:
            self._write()
        except OSError as exc:
            self.slots[i] = old
            raise SceneError(f"Scene not saved: {exc.strerror or exc}.") from exc

    def clear(self, i: int) -> None:
        i = self._index(i)
        old, self.slots[i] = self.slots[i], None
        try:
            self._write()
        except OSError as exc:
            self.slots[i] = old
            raise SceneError(f"Scene not cleared: {exc.strerror or exc}.") from exc

    def rename(self, i: int, name: str) -> None:
        i = self._index(i)
        scene = self.slots[i]
        if scene is None:
            raise SceneError(f"Scene {i + 1} is empty.")
        old, scene.name = scene.name, clean_name(name)
        try:
            self._write()
        except OSError as exc:
            scene.name = old
            raise SceneError(f"Scene not renamed: {exc.strerror or exc}.") from exc

    def set_alive(self, i: int, on: bool) -> None:
        i = self._index(i)
        scene = self.slots[i]
        if scene is None:
            raise SceneError(f"Scene {i + 1} is empty.")
        old, scene.keep_alive = scene.keep_alive, bool(on)
        try:
            self._write()
        except OSError as exc:
            scene.keep_alive = old
            raise SceneError(f"Scene not changed: {exc.strerror or exc}.") from exc

    def get(self, i: int) -> Scene | None:
        return self.slots[self._index(i)]


# Capture -----------------------------------------------------------------------------

def scene_mix(scene) -> dict:
    return scene.mix if isinstance(scene.mix, dict) else {}


def capture(session, name: str) -> Scene:
    """The rig as it is now. Refuses while instruments are changing over, because the
    pair is not settled."""
    if session.switching:
        raise SceneError("Wait for the instrument change to finish, then save the scene.")
    front = session.instrument
    bed = session.bed
    scene = Scene(name=clean_name(name), front=type(front).id,
                  front_values=session.instrument_values(),
                  front_samples=dict(front.sample_choices() or {}))
    scene.front_state = _state(front)
    if bed is not None:
        scene.bed_state = _state(bed)
        scene.bed = type(bed).id
        scene.bed_values = _registry_values(session, bed)
        scene.bed_samples = dict(bed.sample_choices() or {})
        scene.bed_level = float(session.params.value("bed.level"))
    for inst in session.extras:                       # 0.10.0: the other instruments playing
        scene.extras.append({"id": type(inst).id, "values": _registry_values(session, inst),
                             "samples": dict(inst.sample_choices() or {}),
                             "state": _state(inst),        # MYCELIUM's organisms, ORBITAL's objects: without them an extra is silent
                             "db": float(session.mix_of(type(inst).id)["db"])})
    scene.music = {k: float(session.params.value(f"music.{k}")) for k in ("tempo", "key", "scale")
                   if f"music.{k}" in session.params}
    scene.climate = {k: float(session.params[f"climate.{k}"].value) for k in ("energy", "density", "stability", "rate")
                     if f"climate.{k}" in session.params}
    if "weather.intensity" in session.params:               # 0.12.0a1: how strong weather is (never a weather in progress)
        scene.climate["weather"] = float(session.params["weather.intensity"].value)
    scene.connect = {k: float(session.params[f"connect.{k}"].value) for k in ("master", "struck", "shelter", "remember", "replay")
                     if f"connect.{k}" in session.params}
    if getattr(session, "scrapbook", None) is not None and session.scrapbook.moments:     # 0.12.70a1 (E4)
        scene.memory = session.scrapbook.export(session.clock())
    for inst in session.players():
        m = session.mix_of(type(inst).id)
        scene.mix[type(inst).id] = {"db": float(m["db"]), "mute": bool(m["mute"]), "solo": bool(m["solo"])}
    return scene


MAX_STATE_BYTES = 200_000


def _state(instrument) -> dict:
    """The instrument's living state as plain JSON values; {} if it has none, or if it
    is oddly large (a scene file must stay small)."""
    try:
        state = instrument.save_state() or {}
        text = json.dumps(state)
    except (TypeError, ValueError):
        return {}
    return state if len(text) <= MAX_STATE_BYTES else {}


def _registry_values(session, instrument) -> dict:
    reg = session.registry_for(type(instrument))
    keep = getattr(instrument, "not_in_presets", ())
    return {pid: reg.value(pid) for pid in reg.ids()
            if pid not in SHARED_PARAMETER_IDS and pid not in keep}


# Changing the rig --------------------------------------------------------------------

def _step(state: tuple, op: tuple) -> tuple:
    """What one of the session's role changes does to (front, bed) (Session.select with
    and without keep, and stop_bed)."""
    front, bed = state
    kind = op[0]
    if kind == "stop":
        return (front, None)
    target, keep = op[1], op[2]
    if target == front:
        return state
    if keep:
        return (target, front)                     # swap, or start it with the front behind
    if target == bed:
        return (target, None)                      # the background comes forward
    return (target, bed)                           # a plain switch: the background stays


def plan_roles(current: tuple, target: tuple, ids: list) -> list:
    """The shortest list of role changes, [("select", id, keep) | ("stop",)], from
    `current` = (front id, bed id or None) to `target`. Raises SceneError if the scene
    needs an instrument this BIOME does not have."""
    for needed in target:
        if needed is not None and needed not in ids:
            raise SceneError(f"This scene uses {needed}, which BIOME does not have.")
    if current == target:
        return []
    ops = [("stop",)] + [("select", i, k) for i in ids for k in (True, False)]
    seen = {current: []}
    queue = deque([current])
    while queue:
        state = queue.popleft()
        for op in ops:
            nxt = _step(state, op)
            if nxt not in seen:
                seen[nxt] = seen[state] + [op]
                if nxt == target:
                    return seen[nxt]
                queue.append(nxt)
    raise SceneError("This scene cannot be reached from the instruments playing now.")


# 0.10.1a18: old and new instruments may overlap in a recall only while their declared costs together stay
# under this (% of the Mac mini; a five-instrument scene with PRISM is about 60).
BLEND_MAX_OVERLAP_DSP = 45.0


class ScenePlayer:
    """Runs one recall. `tick(now)` is called every control pass; it returns True while
    a recall is under way. Order: change roles (waiting for each to finish), then apply
    the settings over `fade` seconds. A newer recall replaces an older one."""

    def __init__(self, session, log=None):
        self.session = session
        self.log = log or (lambda text: None)
        self.scene: Scene | None = None
        self.index = -1
        self.ops: list = []
        self.glides: dict = {}              # bed parameter id -> (param, start, target, exact)
        self.t0 = 0.0
        self.fade = 0.0
        self.phase = "idle"                 # idle, roles, dip, gliding
        self.keep_alive = False             # 0.7.0a5: the System-page switch, not per scene
        self.before: tuple = (None, None)   # the instruments playing when the recall began
        self.dipped: list = []              # lanes held silent while their things are swapped
        self.try_blend = False              # 0.7.0a6: bleed into the scene instead of a dip
        self.allow_blend = True             # (the quiet dip is the fallback, and tested alone)
        self.blended = False
        self.dip_until = 0.0
        self.expect: dict = {}              # how many living things the scene brought back
        self.checks: list = []              # when to look again
        self.pending_extras: list = []      # 0.10.0: the scene's extra instruments still to start
        self.skipped: list = []             # 0.10.0: extras the scene could not start
        self.kept_extras: list = []         # 0.10.0a10: (instrument, scene item) playing in both scenes
        self.extra_glides: dict = {}        # (instrument id, parameter id) -> (param, instrument, start, target, exact)
        self.extras_since = 0.0
        self.extras_started = 0
        self._due: dict = {}                # 0.10.1a28: extra id -> seconds after the start of the fade it begins
        self.light = False

    @property
    def busy(self) -> bool:
        return self.phase != "idle"

    def set_session(self, session) -> None:
        self.session = session
        self.cancel()

    def cancel(self) -> None:
        self.session._scene_roles = False
        self.pending_extras = []
        self._undip()
        self.phase, self.scene, self.ops, self.glides = "idle", None, [], {}
        self.kept_extras, self.extra_glides = [], {}

    def _undip(self) -> None:
        """Let any lane held silent for a fade come back (a recall was replaced or ended)."""
        if self.dipped:
            self.dipped = []
            try:
                self.session._apply_lanes()
            except Exception:
                pass

    def start(self, index: int, scene: Scene) -> bool:
        s = self.session
        ids = [c.id for c in s.choices]
        current = (type(s.instrument).id, type(s.bed).id if s.bed is not None else None)
        try:
            ops = plan_roles(current, (scene.front, scene.bed), ids)
        except SceneError as exc:
            self.log(str(exc))
            return False
        # 0.10.0: the scene as a whole must fit the computer. Checked before anything is stopped, from what the
        # instruments cost, because the load meter still counts instruments that are fading out.
        by_id = {c.id: c for c in s.choices}
        wanted = [scene.front] + ([scene.bed] if scene.bed else []) + [x["id"] for x in scene.extras]
        cost = sum(float(getattr(by_id[i], "dsp_cost", 8.0)) for i in wanted if i in by_id)
        if cost >= PLAYERS_MAX_DSP:
            self.log(f"Scene {index + 1} needs about {cost:.0f}% of the computer (limit {PLAYERS_MAX_DSP:.0f}%); "
                     "it was not recalled and nothing was stopped.")
            return False
        self._undip()
        # 0.10.0a10 (Roy: scenes should crossfade, not fade out then in): an extra the scene has too keeps its
        # lane and playing, and its settings glide (a lane is not needed twice). Only the others leave, and the
        # scene's other extras start as lanes free up. An instrument whose living things the scene restores
        # (keep what's alive) is started fresh, so its things can be put in.
        self.kept_extras = []
        for item in scene.extras:
            old = next((x for x in s.extras if type(x).id == item["id"]), None)
            restart = bool(self.keep_alive and item.get("state") and getattr(type(old), "has_living_state", True)
                           and getattr(type(old), "can_blend", False))     # (a copy that cannot run twice is kept)
            if old is not None and not restart:
                self.kept_extras.append((old, item))
        self.fade = max(0.5, float(s.swap_fade()))
        # An extra the scene wants in the front or background comes up into that role (it must not be stopped
        # and started again: SEDIMENT would lose its held samples and its memory), unless it is an instrument
        # that can run twice and has living things to put back.
        into_role = [x for x in s.extras if type(x).id in (scene.front, scene.bed)
                     and not (getattr(type(x), "can_blend", False) and getattr(type(x), "has_living_state", True))]
        leaving = [type(x).id for x in s.extras if x not in [o for o, _ in self.kept_extras] and x not in into_role]
        # 0.10.1a18 (Roy: cut-outs at big recalls on the Late 2014 mini; peaks of 103-119% while the old five
        # and the new five all sounded): when old and new together would cost more than the mini can take, the
        # old sound is not left to overlap: its extras leave in about a second and the new ones start one after
        # another, and the front and background change one after the other instead of blending.
        kept_now = {type(o).id for o, _ in self.kept_extras}
        cost = lambda cid: float(getattr(by_id.get(cid), "dsp_cost", 8.0)) if cid in by_id else 0.0
        overlap = sum(float(getattr(type(i), "dsp_cost", 8.0)) for i in s.players()) + \
            sum(cost(i) for i in wanted if i not in kept_now)
        self.light = overlap > BLEND_MAX_OVERLAP_DSP
        if s.extras and self.light:
            s.stop_extras(keep=[o for o, _ in self.kept_extras] + into_role)
        elif s.extras:                                # 0.10.0a11: the others sound on and fade out over the Swap fade
            s.crossfade_extras_out(keep=[o for o, _ in self.kept_extras] + into_role, fade=self.fade)
        for kind, value in scene.music.items():               # 0.10.6a4: the scene's Tempo, Key and Scale
            if f"music.{kind}" in s.params:
                s.params[f"music.{kind}"].set(value)
        if scene.music:
            s.music_changed()
        for kind in ("energy", "density", "stability", "rate"):     # 0.11.1a1: the scene's climate; an old one eases to neutral
            if f"climate.{kind}" in s.params:
                s.params[f"climate.{kind}"].set(float(scene.climate.get(kind, 0.0)))
        if "weather.intensity" in s.params and "weather" in scene.climate:
            s.params["weather.intensity"].set(max(0.0, min(1.0, float(scene.climate["weather"]))))
        s.note_scene_change(self.fade)
        s.clear_weather(8.0)                                      # 0.12.0a1: a recalled scene starts calm, never mid-storm
        if scene.connect is not None:                             # 0.11.3a1: the scene's Connections; one saved before them leaves them alone
            for kind in ("struck", "shelter", "remember", "replay"):
                if f"connect.{kind}" in s.params:
                    s.params[f"connect.{kind}"].set(float(scene.connect.get(kind, 0.0)))
            if "connect.master" in s.params:
                s.params["connect.master"].set(float(scene.connect.get("master", 1.0)))
        if scene.memory and "memory.scenes" in s.params and int(s.params["memory.scenes"].value):
            n = s.scrapbook.restore(scene.memory, s.clock())     # 0.12.70a1 (E4): the scene's own memory replaces the scrapbook
            s.log(f"Memory: the scene's scrapbook is back ({n} moments).")
        s.climate.glide_s = max(GLIDE_S_MIN, self.fade)          # the dials follow over the Swap fade
        s._scene_roles = True
        kept_ids = {type(o).id for o, _ in self.kept_extras}
        self.pending_extras = [x for x in scene.extras if x["id"] not in kept_ids]
        self._plan_extra_starts(by_id)
        self.skipped = []
        self.extras_since = 0.0
        self.extras_started = 0
        self.before = (s.instrument, s.bed)
        self.scene, self.index, self.ops, self.glides = scene, int(index), ops, {}
        self.blended = False
        self.try_blend = bool(self.allow_blend and self.keep_alive and (scene.front_state or scene.bed_state)
                              and not self.light)
        self.phase = "roles"
        self.log(f"Scene {index + 1}: {scene.name}" + (f" (over {self.fade:g} s)" if
                                                       ops or scene.front_values else ""))
        # 0.10.0a11: say which way each part goes, so a recall that does not crossfade can be understood.
        how = []
        if self.kept_extras:
            how.append("keep playing and glide: " + ", ".join(type(o).id for o, _ in self.kept_extras))
        if leaving:
            how.append("fade out over the Swap fade: " + ", ".join(leaving))
        if self.pending_extras:
            how.append("start fresh: " + ", ".join(x["id"] for x in self.pending_extras))
        how.append("front and background: " + (
            "blend (old and new overlap)" if self.try_blend else
            ("change instruments: " + ", ".join(" ".join(str(x) for x in o[:2]) for o in ops) if ops else
             "stay and glide" + (", then dip to bring back what was alive" if self.keep_alive and
                                 (scene.front_state or scene.bed_state) else ""))))
        if self.light:
            self.log(f"A big scene (about {overlap:.0f}% if old and new overlapped, limit {BLEND_MAX_OVERLAP_DSP:.0f}%): "
                     "the old sound leaves first, so the computer is not overloaded.")
        self.log("  Recall path: " + "; ".join(how) + ".")
        return True

    def tick(self, now: float) -> bool:
        if self.phase == "idle":
            return False
        s = self.session
        if self.phase == "roles":
            if s.switching:
                return True                          # a role change is still fading
            if self.try_blend and s._fading_out:
                return True                          # the old extras are still leaving: their lanes must be free first
            if self.try_blend:
                self.try_blend = False
                if s.blend_to(self.scene.front, self.scene.bed, self.fade, self.scene.bed_level,
                              extras=len(self.scene.extras)):
                    self.ops, self.blended = [], True
                else:
                    self.log(f"Not blending: {s.blend_refused or 'it could not be done'}. "
                             "The old sound fades out, then the new.")
            if self.ops:
                op = self.ops.pop(0)
                if op[0] == "stop":
                    s.stop_bed()
                elif not s.select(op[1], keep=op[2]):
                    self.log("The scene could not change the instruments.")
                    self.cancel()
                    return False
                return True
            if self._begin_dip(now):
                return True
            self._apply(now)
            return self.phase != "idle"
        if self.phase == "dip":
            if now >= self.dip_until:
                self._apply(now)
            return self.phase != "idle"
        if self.phase == "gliding":
            self._advance(now)
            while self.checks and now >= self.checks[0] and self.scene is not None:
                self.checks.pop(0)
                self._report(self.scene, "later")
        return self.phase != "idle"

    # 0.7.0a5 (Roy): living things fade instead of jumping. An instrument that stays in
    # its role and has things to bring back fades down over half the fade, the things are
    # swapped while it is quiet, and it fades back up over the other half. (An instrument
    # that has just arrived is already fading in with the Swap fade.)

    def _begin_dip(self, now: float) -> bool:
        s, scene = self.session, self.scene
        e = s.engine
        if not self.keep_alive or self.blended or not hasattr(e, "set_lane_amp"):
            return False
        todo = []
        if scene.front_state and s.instrument is self.before[0] and getattr(s.instrument, "has_living_state", True):
            todo.append(s.instrument)
        if scene.bed_state and s.bed is not None and s.bed is self.before[1] and \
                getattr(s.bed, "has_living_state", True):
            todo.append(s.bed)
        lanes = [i.host.lane for i in todo if hasattr(i.host, "lane")]
        if not lanes:
            return False
        for lane in lanes:
            e.set_lane_amp(lane, 0.0, lag=self.fade / 2)
        self.dipped = lanes
        self.dip_until = now + self.fade / 2
        self.phase = "dip"
        return True

    def _lanes_back(self) -> None:
        s = self.session
        if self.dipped:
            s._role_fade = self.fade / 2
            try:
                s._apply_lanes()
            finally:
                s._role_fade = None
            self.dipped = []

    def _apply(self, now: float) -> None:
        s, scene = self.session, self.scene
        s._scene_roles = False
        if type(s.instrument).id != scene.front or \
                (type(s.bed).id if s.bed is not None else None) != scene.bed:
            self.log("The instruments changed during the scene; the scene stopped.")
            self.cancel()
            return
        if self.keep_alive and not (scene.front_state or scene.bed_state):
            self.log(f"Scene {self.index + 1} was saved before 'Keep what's alive' existed, so "
                     "nothing alive is stored in it: save it again to capture what is alive now.")
        front_living = getattr(s.instrument, "has_living_state", True)    # PRISM: settings only, they glide
        bed_living = getattr(s.bed, "has_living_state", True) if s.bed is not None else True
        front_alive = bool(self.keep_alive and scene.front_state and front_living)
        bed_alive = bool(self.keep_alive and scene.bed_state and s.bed is not None and bed_living)
        # GIG-C (0.7.0a4): what comes back lives in the world it was saved in, so the
        # settings of an instrument whose living things return are set at once, before
        # they return; gliding them let the old settings (a low population limit, a
        # short "sun absorbs after") act on the returning things first.
        s.apply_values(scene.front_values, 0.0 if front_alive else self.fade)
        s.instrument.use_samples(scene.front_samples)
        if front_alive or (self.keep_alive and scene.front_state and not front_living):
            s.instrument.restore_state(scene.front_state)
        self.expect = {"front": self._alive_count(s.instrument) if front_alive else None,
                       "bed": None}
        if s.bed is not None:
            reg = s.registry_for(type(s.bed))
            keep = getattr(s.bed, "not_in_presets", ())
            take = getattr(s.bed, "take_step_glide", None)
            taken = take({pid: scene.bed_values.get(pid, reg[pid].default) for pid in reg.ids()},
                         0.0 if bed_alive else self.fade, now) if take else set()
            smooth = getattr(s.bed, "smooth_steps", ())
            for pid in reg.ids():
                if pid in SHARED_PARAMETER_IDS or pid in keep or pid in taken:
                    continue
                p = reg[pid]
                target = p._clean(float(scene.bed_values.get(pid, p.default)))
                if (p.step and pid not in smooth) or target == p.value or bed_alive:
                    if p.set(target):
                        s.bed.parameter_changed(pid)
                else:
                    self.glides[pid] = (p, p.normalized(), p.normalized(target), target)
            s.bed.use_samples(scene.bed_samples)
            if self.keep_alive and scene.bed_state and not bed_living:
                s.bed.restore_state(scene.bed_state)
            if bed_alive:
                s.bed.restore_state(scene.bed_state)
                self.expect["bed"] = self._alive_count(s.bed)
            lvl = s.params["bed.level"]
            target = lvl._clean(scene.bed_level)
            if target != lvl.value:
                if getattr(s.bed.host, "lane", None) in self.dipped:
                    lvl.set(target)          # the lane rises to it with the fade back up
                else:
                    s._glide["bed.level"] = (lvl.normalized(), lvl.normalized(target), now,
                                             self.fade, target)
        self._glide_kept_extras(now)
        self._apply_mix(scene)
        self._lanes_back()
        self.t0 = now
        self.phase = "gliding"
        self.checks = [now + 2.0, now + max(3.0, self.fade - 0.5)]
        self._report(scene, "back")

    # What came back, said out loud (GIG-C): a scene that should bring things back and
    # then has none is a bug worth seeing in the message line and the log.

    @staticmethod
    def _alive_count(instrument) -> int | None:
        if hasattr(instrument, "eco"):
            return len(instrument.eco.organisms)
        if hasattr(instrument, "bodies"):
            return len(instrument.bodies)
        return None

    @staticmethod
    def _noun(instrument, n) -> str:
        return ("organism" if hasattr(instrument, "eco") else "object") + ("" if n == 1 else "s")

    def _report(self, scene, when: str) -> None:
        s = self.session
        parts = []
        for role, inst in (("front", s.instrument), ("bed", s.bed)):
            want = (self.expect or {}).get(role)
            if want is None or inst is None:
                continue
            now_n = self._alive_count(inst)
            if now_n is None or type(inst).id != getattr(scene, role):
                continue                     # another recall changed the rig meanwhile
            parts.append((f"{type(inst).name}: {now_n} {self._noun(inst, now_n)}", want, now_n))
        if not parts:
            return
        if when == "back":
            self.log(f"Scene {self.index + 1} brought back " + ", ".join(p[0] for p in parts) + ".")
        else:
            lost = [p[0] for p in parts if p[2] < p[1]]
            if lost:
                self.log(f"After the scene: fewer alive than saved ({', '.join(lost)}; saved "
                         + ", ".join(str(p[1]) for p in parts) + ").")

    def _apply_mix(self, scene) -> None:
        """0.10.0: the mixer as it was saved; levels glide over the Swap fade (the background one is bed.level)."""
        s = self.session
        changed = False
        for iid, m in scene.mix.items():
            have = s.mix_of(iid)
            new = {"mute": bool(m["mute"]), "solo": bool(m["solo"])}
            if not (s.bed is not None and type(s.bed).id == iid):
                new["db"] = float(m["db"])
            if any(have[k] != v for k, v in new.items()):
                have.update(new)
                changed = True
        if changed and not self.dipped:                # (a dip brings the lanes back itself, over half the fade)
            s._role_fade = self.fade
            try:
                s._apply_lanes()
            finally:
                s._role_fade = None
        s.nav.changed()

    def _glide_kept_extras(self, now: float, pairs=None) -> None:
        """The scene's settings for an extra that was already playing: they glide over the Swap fade."""
        s = self.session
        for inst, item in (self.kept_extras if pairs is None else pairs):
            if inst not in s.extras:
                continue
            reg = s.registry_for(type(inst))
            keep = getattr(inst, "not_in_presets", ())
            targets = {pid: item["values"].get(pid, reg[pid].default) for pid in reg.ids()}
            take = getattr(inst, "take_step_glide", None)
            taken = take(targets, self.fade, now) if take else set()
            smooth = getattr(inst, "smooth_steps", ())
            for pid in reg.ids():
                if pid in SHARED_PARAMETER_IDS or pid in keep or pid in taken:
                    continue
                p = reg[pid]
                target = p._clean(float(targets[pid]))
                if (p.step and pid not in smooth) or target == p.value:
                    if p.set(target):
                        inst.parameter_changed(pid)
                else:
                    self.extra_glides[(type(inst).id, pid)] = (p, inst, p.normalized(), p.normalized(target), target)
            if item.get("samples"):
                inst.use_samples(item["samples"])
            # 0.10.3a11 (Roy: SEDIMENT's saved loop did not come back): an extra that stays playing and
            # cannot run twice (SEDIMENT) was never given its living state, only its settings and sounds
            if self.keep_alive and item.get("state") and getattr(type(inst), "has_living_state", True) \
                    and not getattr(type(inst), "can_blend", False):
                inst.restore_state(item["state"])

    def _plan_extra_starts(self, by_id: dict) -> None:
        """0.10.1a28 (Roy: scene recalls are what push the DSP): when each new extra starts. The first one
        waits a gap, so it does not start in the same moment as the front/background change and the old
        extras fading out; the cheapest start first and the heaviest (PRISM) last; the gap between two
        starts follows what the two cost, so the heavy one gets a quiet beat before and after it. Never more
        than 3 s between starts, and the last one is begun before 90% of the Swap fade is over."""
        self._due = {}
        items = sorted(self.pending_extras, key=lambda x: float(getattr(by_id.get(x["id"]), "dsp_cost", 8.0)))
        self.pending_extras = items
        if not items:
            return
        cost = [max(2.0, float(getattr(by_id.get(x["id"]), "dsp_cost", 8.0))) for x in items]
        raw = [cost[0]]
        for k in range(1, len(items)):
            raw.append(raw[-1] + (cost[k - 1] + cost[k]) / 2.0)
        longest_gap = max([raw[0]] + [raw[k] - raw[k - 1] for k in range(1, len(raw))])
        unit = min(3.0 / longest_gap, 0.9 * self.fade / raw[-1])
        for x, r in zip(items, raw):
            self._due[x["id"]] = r * unit
        self.log("Start order: " + ", ".join(f"{x['id']} +{self._due[x['id']]:.1f} s" for x in items) +
                 f" (Swap fade {self.fade:g} s).")

    def _start_extras(self, now: float) -> None:
        s = self.session
        by_id = {c.id: c for c in s.choices}
        # 0.10.0a12 (Roy: DSP peaks at 60% in a scene change): the scene's new instruments start one after
        # another across the Swap fade, not all in the same moment.
        gap = min(3.0, self.fade / (len(self.scene.extras) + 1))
        for item in list(self.pending_extras):
            cls = by_id.get(item["id"])
            playing = next((x for x in s.extras if type(x).id == item["id"]), None)
            if playing is not None:                  # already there (a role change left it as an extra)
                self.pending_extras.remove(item)
                self.kept_extras.append((playing, item))
                self._glide_kept_extras(now, [(playing, item)])
                continue
            if now - self.extras_since < self._due.get(item["id"], self.extras_started * gap):
                break
            why = None if cls is not None else f"{item['id']} is not here"
            if cls is not None:
                have = s.mix_of(cls.id)
                if cls.id in scene_mix(self.scene):
                    have["db"] = scene_mix(self.scene)[cls.id]["db"]
                else:
                    have["db"] = item["db"]
                why = s.add_extra(cls, item["values"], item["samples"], fade=self.fade, force=True)
                if why is None and self.keep_alive and item.get("state") and \
                        getattr(cls, "has_living_state", True):
                    s.extras[-1].restore_state(item["state"])    # the organisms / objects it had
            # a lane can be held by the old sound for the whole fade: wait for it, however long the fade is
            waiting = why is not None and "lane" in why and now - self.extras_since <= self.fade + 20.0
            if why is None:
                self.extras_started += 1
            if not waiting:
                self.pending_extras.remove(item)
                if why is not None:
                    self.skipped.append(item["id"])
                    self.log(f"The scene could not start {item['id']} as an extra: {why}.")

    def _advance(self, now: float) -> None:
        s = self.session
        if self.pending_extras:
            if not self.extras_since:
                self.extras_since = now
            self._start_extras(now)
        if s.bed is None or type(s.bed).id != self.scene.bed:
            self.glides = {}                         # the background changed: leave it be
        f = min(1.0, (now - self.t0) / self.fade)
        for pid, (p, start, target, exact) in list(self.glides.items()):
            if f >= 1.0:
                value = exact
                del self.glides[pid]
            else:
                value = p.from_normalized(start + (target - start) * f)
            if p.set(value) and s.bed is not None:
                s.bed.parameter_changed(pid)
        for key, (p, inst, start, target, exact) in list(self.extra_glides.items()):
            done = f >= 1.0 or inst not in s.extras
            if p.set(exact if done else p.from_normalized(start + (target - start) * f)) and inst in s.extras:
                inst.parameter_changed(key[1])
            if done:
                del self.extra_glides[key]
        if f >= 1.0 and not self.glides and not self.extra_glides and "bed.level" not in s._glide \
                and not self.pending_extras:
            wanted = 1 + (1 if self.scene.bed else 0) + len(self.scene.extras)
            have = len(s.players())
            self.log(f"Scene {self.index + 1}: {have} of {wanted} instruments playing" +
                     (f" (could not start: {', '.join(self.skipped)})" if self.skipped else "") + ".")
            self.phase = "idle"
            self.scene = None
