"""The phone and tablet page (WEB-A, 0.4.1; ARCHITECTURE.md AD-42).

Roy, 2026-12-04: "make the html interface that will let me see the visual feedback and
control settings etc from iPhone or iPad without relying on screen sharing".

BIOME serves one page on the home network. Safari on the phone or iPad opens it
(http://<the Mac's name>.local:8765), shows the field, the meters, the presets and the
same settings tabs as the screen, and sends what is touched back to BIOME.

How it stays safe and out of the way of the sound:

- Off until it is switched on (System page, or "web": {"enabled": true} in the
  settings). It uses Python's own small web server: no new dependency.
- It answers only devices on the local network (private, link-local and loopback
  addresses); anything else gets "403" and nothing more.
- A six-digit access code, shown on BIOME's System page, is asked once on each
  phone; the phone then keeps a cookie made from the code. A new code (System page)
  signs every phone out. Five wrong codes from one device: it waits a minute.
- The cookie is SameSite=Strict and commands must be JSON, so another web site open
  on the phone cannot send commands to BIOME.
- It only reads the control thread's published snapshot and sends the same commands
  the screen sends, from a short list (AD-3): it never touches the audio server, the
  instruments or files itself. The input monitoring level is left out on purpose
  (with speakers it can feed back; it stays on the System page).
- Its threads are daemon threads with nothing in the audio path; a slow phone or a
  dropped Wi-Fi connection cannot hold up the sound.
"""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
import json
import secrets
import socket
import threading
import time
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .. import __version__
from ..core.parameters import CLIMATE_IDS, CONNECT_IDS, EFFECT_IDS, WEATHER_IDS

PAGE = Path(__file__).with_name("page.html")
DEFAULT_PORT = 8765
COOKIE = "biome_remote"
MAX_BODY = 4096
WRONG_LIMIT = 5             # wrong codes from one device before it must wait
WRONG_WAIT_S = 60.0
LEFT_OUT = ("input.gain", "input.dry", "resonance.input", "resonance.input_strike")   # stay off the page
# (feedback risk). PRISM's Line in switch is on the page since 0.9.0a10 (Roy asked); switching it on
# shows the feedback warning in the page's message line.

# Visual state the page draws (picture.py's field and pads); anything else stays home.
VISUAL_KEYS = ("palette", "field", "residues", "relations", "links", "space", "gain",
               "converting", "selected", "species", "info", "near", "population", "limit",
               "resources", "paused", "fights", "held", "roots", "placeholder", "stage",
               "cursor",
               # ORBITAL (GIG-D): the second player draws the space and its objects too
               "sun", "bodies", "body_v", "trails", "family_colours", "clearing", "forces", "locked",
               "frozen", "passes", "armed", "duplicating", "flashes", "calm", "touch", "link_armed",
               # RESONANCE (RS-C): the sculpture of sixteen objects
               "sculpt", "nodes", "colours", "muted", "damp", "material", "pulses", "rhythm",
               # PRISM (PR-E): eight bands by eight operations
               "prism", "bands", "ops", "edges", "sources", "keep", "hear",
               # SEDIMENT (0.10.50a1, visualiser; the page ignores them): the memory picture
               "strata", "memory_length", "memory_filled", "listening", "layers", "fossils",
               "still", "wave", "erosion", "marks")
TOUCH_NAMES = ("pad", "freeze", "calm", "touch", "link", "throw", "force", "clear", "lock", "duplicate", "material", "damp",
               "rhythm", "loop_record", "loop_clear", "loop_quantise", "loop_length",
               "loop_duplicate", "pattern_next", "pattern_variation", "pattern_copy", "develop_reset", "keep", "lens", "replace", "sample", "live", "silence_all")
SCENE_NAME_MAX = 30
PRESET_ACTIONS = ("preset_recall", "preset_defaults", "preset_save", "preset_save_new")


def new_code() -> str:
    return f"{secrets.randbelow(10 ** 6):06d}"


def token_for(code: str) -> str:
    """The cookie a phone keeps: made from the code, so it outlasts a restart of BIOME
    and a new code signs every phone out."""
    return hmac.new(code.encode(), b"biome-remote", hashlib.sha256).hexdigest()


def local_client(address: str) -> bool:
    try:
        ip = ipaddress.ip_address(address.split("%")[0])
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return ip.is_private or ip.is_loopback or ip.is_link_local


def addresses(port: int) -> list[str]:
    """What to type on the phone: the Mac's network name, then its address."""
    found = []
    name = socket.gethostname()
    if name:
        found.append(f"http://{name if '.' in name else name + '.local'}:{port}")
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))        # chooses the route; sends nothing
            ip = s.getsockname()[0]
        if ip and not ip.startswith("127."):
            found.append(f"http://{ip}:{port}")
    except OSError:
        pass
    return found


def _plain(value, digits: int = 3):
    """Snapshot pieces as JSON: tuples become lists, floats are rounded."""
    if isinstance(value, float):
        return round(value, digits)
    if isinstance(value, (list, tuple)):
        return [_plain(v, digits) for v in value]
    if isinstance(value, dict):
        return {str(k): _plain(v, digits) for k, v in value.items()}
    if value is None or isinstance(value, (bool, int, str)):
        return value
    return str(value)


class WebRemote:
    """The page's web server. start() and stop() may be called from any thread."""

    def __init__(self, control, port: int = DEFAULT_PORT, code: str = "",
                 host: str = "0.0.0.0", clock=time.monotonic, log=None, visuals=None):
        self.control = control
        self.visuals = visuals            # the visualiser launcher (button on the page), or None
        self.log = log or (lambda text: print(text, flush=True))   # Terminal only (AD-3)
        self.port = int(port)
        self.host = host
        self.code = code or new_code()
        self.clock = clock
        self.problem = ""
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self._wrong: dict[str, tuple[int, float]] = {}   # device -> (count, wait until)
        self._choices: dict[str, tuple] = {}             # instrument id -> {pid: labels}
        self._lock = threading.Lock()
        self._addresses: list[str] | None = None
        self._sounds_cache = None

    @property
    def running(self) -> bool:
        return self._server is not None

    def start(self) -> bool:
        """Start serving; False (with `problem` set) if the port cannot be used."""
        if self._server is not None:
            return True
        remote = self

        class Handler(_Handler):
            pass
        Handler.remote = remote
        try:
            server = ThreadingHTTPServer((self.host, self.port), Handler)
        except OSError as exc:
            self.problem = f"port {self.port} cannot be used ({exc.strerror or exc})"
            return False
        server.daemon_threads = True
        self.port = server.server_address[1]          # port 0 in tests: the one chosen
        self.problem = ""
        self._addresses = None
        self._server = server
        self._thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.5},
                                        name="biome-web", daemon=True)
        self._thread.start()
        return True

    def stop(self) -> None:
        server, self._server = self._server, None
        if server is not None:
            server.shutdown()
            server.server_close()

    # Switching on and off (System page, or the settings) ------------------------------

    @classmethod
    def from_config(cls, control, config: dict, visuals=None) -> "WebRemote":
        """Built from the "web" settings; started if they say it is on. Choices are
        remembered through the control thread's save_settings command."""
        web = config.get("web", {})
        remote = cls(control, port=int(web.get("port", DEFAULT_PORT)), code=str(web.get("code") or ""),
                     visuals=visuals)
        if not web.get("code"):
            remote._save({"code": remote.code})
        if web.get("enabled"):
            remote.switch(True, remember=False)
        return remote

    def _save(self, web: dict) -> None:
        try:
            self.control.command("save_settings", {"web": web})
        except Exception:
            pass

    def switch(self, on: bool, remember: bool = True) -> bool:
        """Turn the page on or off. Returns whether it is now on."""
        if on:
            ok = self.start()
            if ok:
                self.log("Phone and iPad page on: " + " or ".join(self.addresses()) +
                                 f" (access code {self.code})")
            else:
                self.log(f"The phone and iPad page could not start: {self.problem}.")
        else:
            self.stop()
            ok = False
        if remember:
            self._save({"enabled": bool(on)})
        return ok

    def new_code(self) -> str:
        """A new access code: every phone must type it again."""
        self.code = new_code()
        self._save({"code": self.code})
        return self.code

    def set_code(self, code: str) -> bool:
        """A code of the player's own choosing (Roy, 2026-12-05: one fixed code that is
        easy to type on his phone), 4 to 8 digits, kept in the user settings and never
        in the repository. A changed code signs every phone out. False: not accepted."""
        code = str(code).strip()
        if not (code.isdigit() and code.isascii() and 4 <= len(code) <= 8):
            return False
        if code != self.code:
            self.code = code
            self._save({"code": self.code})
        return True

    def addresses(self) -> list[str]:
        """Looked up when the page is switched on (the screen asks often)."""
        if self._addresses is None:
            self._addresses = addresses(self.port)
        return self._addresses

    # Signing in ------------------------------------------------------------------------

    def signed_in(self, cookie_header: str | None) -> bool:
        if not cookie_header:
            return False
        jar = SimpleCookie()
        try:
            jar.load(cookie_header)
        except Exception:
            return False
        morsel = jar.get(COOKIE)
        return morsel is not None and hmac.compare_digest(morsel.value, token_for(self.code))

    def try_code(self, device: str, code: str) -> str:
        """'ok', 'wrong' or 'wait'."""
        now = self.clock()
        with self._lock:
            count, until = self._wrong.get(device, (0, 0.0))
            if until > now:
                return "wait"
            if hmac.compare_digest(str(code).strip(), self.code):
                self._wrong.pop(device, None)
                return "ok"
            count += 1
            self._wrong[device] = (0, now + WRONG_WAIT_S) if count >= WRONG_LIMIT else (count, 0.0)
            return "wait" if count >= WRONG_LIMIT else "wrong"

    # What the page sees ----------------------------------------------------------------

    def _labels(self, iid: str, params) -> dict:
        """Names for stepped choices (e.g. Synth / Grains), so the page shows buttons.
        Read from the parameter registry: names only, fixed once it is built. Kept per
        instrument once the registry and the snapshot agree (not mid-switch)."""
        found = self._choices.get(iid)
        if found is not None:
            return found
        found = {}
        try:
            registry = self.control.params
            ids = set(registry.ids())
            for v in params:
                if v.id in ids and registry[v.id].labels:
                    found[v.id] = list(registry[v.id].labels)
            if all(v.id in ids for v in params):
                self._choices[iid] = found
        except Exception:
            pass
        return found

    def _tempo(self) -> float:
        """The global Tempo (bpm), read only, for the visualiser's pulses. 90 if it cannot be read."""
        try:
            return round(float(self.control.params.value("music.tempo")), 1)
        except Exception:
            return 90.0

    def state(self) -> dict:
        snap = self.control.snapshot()
        labels = self._labels(snap.instrument_id, snap.params)
        params = [{"id": v.id, "name": v.name, "pos": round(v.position, 4), "text": v.text,
                   **({"labels": labels[v.id]} if v.id in labels else {})}
                  for v in snap.params if v.id not in LEFT_OUT]
        known = {p["id"] for p in params}
        groups = [[label, list(rgb) if rgb else None, [pid for pid in pids if pid in known]]
                  for label, rgb, pids in snap.control_groups]
        if groups:
            groups.insert(0, ["Main", None, ["master.volume"]])
        else:
            groups = [["Controls", None, [p["id"] for p in params]]]
        climate = [pid for pid in CLIMATE_IDS + WEATHER_IDS + CONNECT_IDS if pid in known]
        if climate:                                         # 0.11.0a1: the four climate dials, one tab
            groups.append(["Climate", None, climate])
        visual = {k: _plain(snap.visual[k]) for k in VISUAL_KEYS if k in snap.visual}
        # 0.10.50a1: every playing instrument's picture state, for the visualiser's combined look (read only)
        mix_visual = {iid: {k: _plain(v[k]) for k in VISUAL_KEYS if k in v}
                      for iid, v in snap.mix_visual.items()}
        return {
            "version": __version__,
            "audio": snap.audio, "audio_detail": snap.audio_detail,
            "muted": snap.muted,
            "rec": [bool(snap.master_rec[0]), int(snap.master_rec[1])],
            "scenes": [[v.name, v.front, v.bed, v.alive and v.has_state] for v in snap.scenes],
            "scene_now": snap.scene_now, "scene_busy": snap.scene_busy,
            "mix": [[m.id, next((i.name for i in snap.instruments if i.id == m.id), m.id), m.role,
                     round(m.db, 1), m.mute, m.solo] for m in snap.mix],
            # 0.10.1a5 (Roy: the iPad needs an instrument selector): every instrument that can start
            "instruments": [[i.id, i.name, list(i.colour)] for i in snap.instruments if i.available],
            "instrument": snap.instrument, "instrument_id": snap.instrument_id,
            "switching": snap.switching,
            "params": params, "groups": groups,
            "presets": [[p.name, p.kind, p.problem] for p in snap.presets],
            "preset": snap.preset, "preset_kind": snap.preset_kind,
            "preset_modified": snap.preset_modified,
            "levels": _plain(list(snap.input_levels) + list(snap.output_levels), 4),
            "visual": visual,
            "mix_visual": mix_visual,
            "tempo": self._tempo(),
            "connect_status": snap.connect_status,              # 0.11.3a2: is Struck working, and if not, why not
            # 0.11.2a1: the four climate dials (-1..1) for the visualiser, which eases them in slowly
            "climate": [round(v.position * 2 - 1, 3) for pid in CLIMATE_IDS for v in snap.params if v.id == pid],
            "fx": {EFFECT_IDS[v.id]: round(v.position, 3) for v in snap.params if v.id in EFFECT_IDS},   # 0.10.68a1: for the visualiser
            "visuals_look": self.visuals.look if self.visuals is not None else "light",
            "visuals_busy": self.visuals.busy if self.visuals is not None else "normal",
            "visuals_intensity": self.visuals.intensity if self.visuals is not None else "normal",
            "visuals_threads": self.visuals.threads if self.visuals is not None else "on",
            "visuals_brightness": self.visuals.brightness if self.visuals is not None else "normal",
            "visuals_gig": bool(self.visuals.gig) if self.visuals is not None else False,
            "adjusting": _plain(snap.adjusting),
            "voices": snap.voices, "voices_word": snap.voices_word,
            "messages": list(snap.messages[-3:]),
            "visuals": self.visuals.status() if self.visuals is not None else "unavailable",
            "dsp": [round(snap.dsp_avg, 1), round(snap.dsp_peak, 1)],
            "dsp_limit": snap.dsp_limit,
            "controllers": list(snap.controllers),
            # Sounds (Roy, 2026-12-04: "no sample choice options for phone or iPad")
            "slots": [[slot, label, rel] for slot, label, rel in snap.sample_slots],
            "slot_focus": snap.sample_focus,
            "slots_in_use": list(snap.sample_in_use),       # 0.6.0a5 (Roy): which use a sound
            "sounds_key": self._sounds(snap)[0],
            "audition": list(snap.audition[:2]),
            # The sample grid (SP-B): 64 tiles, row by row; None = empty
            "grid": [[v.name, list(v.colour), v.rel, v.missing] if v.rel else None
                     for v in snap.sample_grid],
            "grid_sel": snap.nav_slot,
        }

    def _sounds(self, snap) -> tuple[str, list]:
        """The library list, sent only when the page asks (/sounds): it can be long.
        Its key changes when the library does, so the page knows to ask again."""
        sounds = snap.samples.sounds if snap.samples else ()
        if self._sounds_cache is None or self._sounds_cache[0] is not sounds:
            listed = [[v.rel, v.name, v.category, round(v.seconds, 1)] for v in sounds]
            key = hashlib.sha1(json.dumps(listed).encode()).hexdigest()[:12]
            self._sounds_cache = (sounds, key, listed)
        return self._sounds_cache[1], self._sounds_cache[2]

    def sounds(self) -> dict:
        key, listed = self._sounds(self.control.snapshot())
        return {"key": key, "sounds": listed}

    # What the page may do --------------------------------------------------------------

    def command(self, name: str, args: list) -> bool:
        """Pass one of the screen's own commands to the control thread, after checking it.
        False: not allowed, or malformed."""
        if not isinstance(name, str) or not isinstance(args, list):
            return False
        snap = self.control.snapshot()
        known = {v.id for v in snap.params} - set(LEFT_OUT)

        def number(v, lo=None, hi=None) -> bool:
            ok = isinstance(v, (int, float)) and not isinstance(v, bool) and v == v
            return ok and (lo is None or v >= lo) and (hi is None or v <= hi)

        if name == "set_position" and len(args) == 2 and args[0] in known and number(args[1], 0, 1):
            self.control.command(name, args[0], float(args[1]))
        elif name == "set" and len(args) == 2 and args[0] in known and number(args[1]):
            self.control.command(name, args[0], float(args[1]))
        elif name in ("visuals_start", "visuals_stop") and not args and self.visuals is not None:
            # 0.10.40a2: the visualiser button; the launcher never blocks and starts nothing by itself
            (self.visuals.start if name == "visuals_start" else self.visuals.stop)()
        elif name == "visuals_look" and len(args) == 1 and args[0] in ("light", "tide", "characters") \
                and self.visuals is not None:
            self.visuals.set_look(args[0])
        elif name == "visuals_busy" and len(args) == 1 and args[0] in ("low", "normal", "high") \
                and self.visuals is not None:
            self.visuals.set_busy(args[0])
        elif name == "visuals_brightness" and len(args) == 1 and args[0] in ("normal", "bright", "brighter") \
                and self.visuals is not None:
            self.visuals.set_brightness(args[0])
        elif name == "visuals_gig" and not args and self.visuals is not None:
            self.visuals.toggle_gig()
        elif name == "visuals_threads" and len(args) == 1 and args[0] in ("on", "off") \
                and self.visuals is not None:
            self.visuals.set_threads(args[0])
        elif name == "visuals_intensity" and len(args) == 1 and args[0] in ("soft", "normal", "strong") \
                and self.visuals is not None:
            self.visuals.set_intensity(args[0])
        elif name == "mute" and len(args) == 1 and isinstance(args[0], bool):
            self.control.command(name, args[0])
        elif name in ("toggle_mute", "master_record", "all_off", "panic_audio", "preset_defaults", "preset_save") and not args:
            self.control.command(name)
        elif name == "mix" and len(args) in (2, 3) and args[0] in {m.id for m in snap.mix} and \
                args[1] in ("db", "mute", "solo", "stop", "front") and \
                (len(args) == 2 if args[1] != "db" else (len(args) == 3 and number(args[2], -48, 6))):
            self.control.command(name, *args)
        elif name == "toggle_player" and len(args) == 1 and \
                args[0] in {i.id for i in snap.instruments if i.available}:
            # 0.10.1a5: the iPad starts or stops an instrument as the Instruments page does; the
            # session still refuses a start that would pass the computer's limit, and the page
            # needs the same access code as everything else
            self.control.command(name, args[0])
        elif name == "scene_recall" and len(args) == 1 and isinstance(args[0], int) and \
                not isinstance(args[0], bool) and 0 <= args[0] < len(snap.scenes) and \
                snap.scenes[args[0]].name:
            self.control.command(name, args[0])
        elif name == "scene_clear_tap" and len(args) == 1 and isinstance(args[0], int) and \
                not isinstance(args[0], bool) and 0 <= args[0] < len(snap.scenes):
            self.control.command(name, args[0])      # 0.10.1a22: asks again, like replacing a scene
        elif name == "scene_save" and 1 <= len(args) <= 2 and isinstance(args[0], int) and \
                not isinstance(args[0], bool) and 0 <= args[0] < max(8, len(snap.scenes)) and \
                (len(args) == 1 or (isinstance(args[1], str) and len(args[1]) <= SCENE_NAME_MAX)):
            # GIG-D: saving from the phone. A saved slot is only replaced by a second
            # save within a few seconds (the control thread asks again), never by one tap.
            self.control.command(name, args[0], *(a.strip() for a in args[1:]))
        elif name == "preset_save_new" and len(args) <= 1 and \
                all(isinstance(a, str) and len(a) <= 60 for a in args):
            self.control.command(name, *(a.strip() for a in args))
        elif name == "preset_recall" and len(args) == 2 and \
                [args[0], args[1]] in [[p.name, p.kind] for p in snap.presets]:
            self.control.command(name, args[0], args[1])
        elif name in ("use_sample", "audition") and \
                len(args) == (2 if name == "use_sample" else 1) and \
                (name == "audition" or args[0] in {slot for slot, _, _ in snap.sample_slots}) and \
                args[-1] in {v.rel for v in (snap.samples.sounds if snap.samples else ())}:
            self.control.command(name, *args)
        elif name == "audition_stop" and not args:
            self.control.command(name)
        elif name == "touch" and len(args) == 2 and (args[0] in TOUCH_NAMES or str(args[0]).startswith("from_")):
            value = args[1]
            if args[0] == "pad":
                if not (isinstance(value, list) and len(value) == 3 and
                        all(isinstance(v, int) and not isinstance(v, bool) and 0 <= v < 8
                            for v in value[:2]) and isinstance(value[2], bool)):
                    return False
                value = tuple(value)
            elif args[0] == "throw":          # GIG-D: a drag from an object, in pads
                if not (isinstance(value, list) and len(value) == 4 and
                        all(number(v, -1, 9) for v in value)):
                    return False
                value = tuple(float(v) for v in value)
            elif value is not True:
                return False
            self.control.command(name, args[0], value)
        else:
            return False
        return True


class _Handler(BaseHTTPRequestHandler):
    remote: WebRemote = None
    protocol_version = "HTTP/1.1"
    server_version = "BIOME"
    sys_version = ""

    def log_message(self, *_):            # quiet: the Terminal is for BIOME's messages
        pass

    def _send(self, status: int, body: bytes = b"", kind: str = "application/json",
              extra: dict | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, status: int, data, extra: dict | None = None) -> None:
        self._send(status, json.dumps(data, separators=(",", ":")).encode(), extra=extra)

    def _allowed(self) -> bool:
        if not local_client(self.client_address[0]):
            self._send(HTTPStatus.FORBIDDEN, b"", "text/plain")
            return False
        return True

    def _body(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return None
        if length <= 0 or length > MAX_BODY:
            return None
        if not (self.headers.get("Content-Type", "").split(";")[0].strip() == "application/json"):
            return None
        try:
            return json.loads(self.rfile.read(length))
        except (ValueError, UnicodeDecodeError):
            return None

    def do_GET(self):
        if not self._allowed():
            return
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            self._send(HTTPStatus.OK, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif path == "/diagnostics":
            # 0.10.1a6: the flight recorder's report as plain text (needs the access code like the rest)
            if not self.remote.signed_in(self.headers.get("Cookie")):
                self._json(HTTPStatus.UNAUTHORIZED, {"signed_in": False})
            else:
                try:
                    text = self.remote.control.diag.report()
                except Exception as exc:                  # never let a report break the page
                    text = f"The report could not be made: {exc}\n"
                self._send(HTTPStatus.OK, text.encode("utf-8"), "text/plain; charset=utf-8")
        elif path in ("/state", "/sounds"):
            if not self.remote.signed_in(self.headers.get("Cookie")):
                self._json(HTTPStatus.UNAUTHORIZED, {"signed_in": False})
            else:
                self._json(HTTPStatus.OK, self.remote.state() if path == "/state"
                           else self.remote.sounds())
        else:
            self._send(HTTPStatus.NOT_FOUND, b"", "text/plain")

    def do_HEAD(self):
        self.do_GET()

    def do_POST(self):
        if not self._allowed():
            return
        path = self.path.split("?")[0]
        data = self._body()
        if not isinstance(data, dict):
            self._json(HTTPStatus.BAD_REQUEST, {"ok": False})
            return
        if path == "/login":
            result = self.remote.try_code(self.client_address[0], str(data.get("code", "")))
            if result == "ok":
                cookie = (f"{COOKIE}={token_for(self.remote.code)}; Path=/; Max-Age=31536000; "
                          "HttpOnly; SameSite=Strict")
                self._json(HTTPStatus.OK, {"ok": True}, {"Set-Cookie": cookie})
            else:
                self._json(HTTPStatus.FORBIDDEN, {"ok": False, "why": result})
        elif path == "/command":
            if not self.remote.signed_in(self.headers.get("Cookie")):
                self._json(HTTPStatus.UNAUTHORIZED, {"signed_in": False})
                return
            ok = self.remote.command(data.get("name"), data.get("args", []))
            self._json(HTTPStatus.OK if ok else HTTPStatus.BAD_REQUEST, {"ok": ok})
        else:
            self._send(HTTPStatus.NOT_FOUND, b"", "text/plain")
