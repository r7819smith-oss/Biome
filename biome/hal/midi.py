"""MIDI port discovery, controller connection and hot-plug (ARCHITECTURE.md AD-6).

Ports are found by name fragments from config/controllers/*.json, because names differ
between macOS and Linux. python-rtmidi gives no connection events, so `poll()` compares
the port list about once a second. Incoming messages arrive on rtmidi's own threads; they
are translated and put on a queue for the control thread, never handled in place.
A missing or failing MIDI system never stops BIOME: it reports the problem and carries on.
"""

import queue
import sys
import time

from .controllers import Driver, GenericDriver, load_profiles, make_driver, matches, same_device
from .events import ControlEvent


def _corefoundation_pump():
    """macOS only: a function that lets CoreMIDI deliver its pending notifications.

    CoreMIDI updates a program's list of MIDI ports only when that program runs the
    CoreFoundation run loop of the thread that first used MIDI. A Python program never
    does this by itself, so plugged and unplugged controllers went unnoticed. Running the
    loop once without waiting (CFRunLoopRunInMode with a 0 s timeout, Apple
    CoreFoundation API) before each port listing fixes that. Returns None elsewhere.
    """
    if sys.platform != "darwin":
        return None
    try:
        import ctypes
        cf = ctypes.cdll.LoadLibrary(
            "/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
        mode = ctypes.c_void_p.in_dll(cf, "kCFRunLoopDefaultMode")
        cf.CFRunLoopRunInMode.restype = ctypes.c_int32
        cf.CFRunLoopRunInMode.argtypes = [ctypes.c_void_p, ctypes.c_double, ctypes.c_bool]
        return lambda: cf.CFRunLoopRunInMode(mode, 0.0, True)
    except Exception:
        return None


class MidoBackend:
    """Thin wrapper over mido + python-rtmidi, so tests can swap in a fake."""

    def __init__(self):
        import mido
        self._mido = mido
        self._pump = _corefoundation_pump()

    def refresh(self) -> None:
        if self._pump is not None:
            try:
                self._pump()
            except Exception:
                self._pump = None

    def input_names(self) -> list[str]:
        self.refresh()
        return self._mido.get_input_names()

    def output_names(self) -> list[str]:
        return self._mido.get_output_names()

    def open_input(self, name, callback):
        return self._mido.open_input(name, callback=callback)

    def open_output(self, name):
        return self._mido.open_output(name)


class Connection:
    def __init__(self, driver: Driver, input_name: str, inport, output_name=None, outport=None):
        self.connected_at = time.monotonic()
        self.setup_attempts = 1
        self.heard = 0
        self.last_setup_at = self.connected_at
        self.warned = False
        self.driver = driver
        self.input_name = input_name
        self.inport = inport
        self.output_name = output_name
        self.outport = outport

    def send_all(self, messages) -> None:
        if self.outport is None:
            return
        for msg in messages:
            self.outport.send(msg)

    def close(self) -> None:
        for port in (self.inport, self.outport):
            if port is not None:
                try:
                    port.close()
                except Exception:
                    pass


def _output_for(input_name: str, output_names: list[str], profile: dict) -> str | None:
    """The output port of the same interface: identical name, else 'In'/'Out' swapped."""
    candidates = [n for n in output_names if matches(profile, n)]
    if input_name in candidates:
        return input_name
    for old, new in (("Out", "In"), ("out", "in"), ("Output", "Input")):
        swapped = input_name.replace(old, new)
        if swapped in candidates:
            return swapped
    return candidates[0] if len(candidates) == 1 else None


# MIDI system realtime message types (mido names): clock, transport and active sensing.
REALTIME_TYPES = frozenset({"clock", "start", "continue", "stop", "active_sensing", "reset"})


class MidiManager:
    def __init__(self, backend=None, profiles=None, open_unknown: bool = False,
                 poll_interval: float = 1.0, open_everything: bool = False,
                 log=None, show_realtime: bool = False):
        self.backend = backend
        # MIDI clock, active sensing and transport messages are dropped unless asked for:
        # the Launchpad Pro MK3 sends clock continuously, which would flood every consumer.
        self.show_realtime = show_realtime
        self.profiles = profiles if profiles is not None else load_profiles()
        self.open_unknown = open_unknown or open_everything
        self.open_everything = open_everything   # also the unused ports of known controllers
        # Step-by-step progress, printed straight away (so a stuck step is visible).
        self.log = log or (lambda text: None)
        self.poll_interval = poll_interval
        self.events: queue.Queue[ControlEvent] = queue.Queue()
        self.connections: dict[str, Connection] = {}   # keyed by input port name
        self.error: str | None = None
        self._last_poll = 0.0
        self._last_inputs: set[str] | None = None

    # Discovery -------------------------------------------------------------

    def _ensure_backend(self) -> bool:
        if self.backend is not None:
            return True
        try:
            self.backend = MidoBackend()
            self.backend.input_names()
            return True
        except Exception as exc:
            self.backend = None
            self._report_error(f"MIDI is unavailable on this computer ({exc}).")
            return False

    def _report_error(self, text: str) -> None:
        if text != self.error:
            self.error = text
            self.events.put(ControlEvent("MIDI", "unmapped", "error", raw=(text,)))

    LIST_TRIES = 3
    # A controller that cannot confirm its mode (Launchpad Pro MK3) gets the set-up again at these
    # ages in seconds after connecting (0.10.19a1).
    BLIND_RESEND_AGES = (3.0, 8.0, 15.0, 30.0, 60.0)

    def ports(self) -> tuple[list[str], list[str]] | None:
        """Input and output port names, or None if they could not be listed.

        A controller plugged in or out while the ports are being listed can make the
        list change size mid-way (rtmidi then reports "portNumber ... is invalid", seen
        on Roy's Mac 2026-12-03). That is retried at once, and if it still fails this
        poll is skipped: connected controllers are kept, never dropped as unplugged."""
        if not self._ensure_backend():
            return [], []
        for attempt in range(self.LIST_TRIES):
            try:
                ports = self.backend.input_names(), self.backend.output_names()
            except Exception as exc:
                if attempt + 1 < self.LIST_TRIES:
                    time.sleep(0.02)
                    continue
                self._report_error(f"Could not list MIDI ports ({exc}).")
                return None
            if self.error and self.error.startswith("Could not list MIDI ports"):
                self.error = None              # it worked again: clear the message
            return ports
        return None

    def poll(self, force: bool = False) -> None:
        """Connect new controllers and drop vanished ones. Call from the control thread."""
        now = time.monotonic()
        if not force and now - self._last_poll < self.poll_interval:
            return
        self._last_poll = now
        self._check_setup()
        listed = self.ports()
        if listed is None:
            return                              # try again at the next poll
        inputs, outputs = listed
        if self._last_inputs is None:
            self.log(f"  MIDI ports at start: in {inputs}; out {outputs}")
        if self._last_inputs is not None and set(inputs) != self._last_inputs:
            added = sorted(set(inputs) - self._last_inputs)
            removed = sorted(self._last_inputs - set(inputs))
            self.log("  MIDI ports changed:" + "".join(f" +'{n}'" for n in added)
                     + "".join(f" -'{n}'" for n in removed))
        self._last_inputs = set(inputs)

        for name in list(self.connections):
            if name not in inputs:
                self._disconnect(name, reason="unplugged")

        # Open every new port first and send set-up messages afterwards, so no
        # controller is replying while other ports are still being opened.
        claimed_profiles = {id(c.driver.profile) for c in self.connections.values()}
        new_connections = []
        for name in inputs:
            if name in self.connections:
                continue
            profile = next((p for p in self.profiles
                            if id(p) not in claimed_profiles and matches(p, name)), None)
            if profile is not None:
                conn = self._connect(name, make_driver(profile), _output_for(name, outputs, profile))
                if conn:
                    claimed_profiles.add(id(profile))
                    new_connections.append(conn)
            elif self.open_unknown and (self.open_everything
                                        or not any(same_device(p, name) for p in self.profiles)):
                self._connect(name, GenericDriver({"name": name}), None)
        for conn in new_connections:
            self._send_setup(conn)
        self._bind_late_outputs(outputs)

    # 0.10.19a1 (Roy, 2026-12-20: after an automatic start at boot the Launchpad was not recognised until
    # he unplugged and replugged it). A controller's input port can be listed before its output port
    # (USB devices come up in steps, most likely right after a power-on). The connection then had no
    # output, so no set-up was ever sent and nothing retried. Now the output is looked for at every poll.
    def _bind_late_outputs(self, outputs: list[str]) -> None:
        for conn in self.connections.values():
            if conn.outport is not None or "port_match" not in conn.driver.profile:
                continue                       # has an output already, or a generic port (never has one)
            name = _output_for(conn.input_name, outputs, conn.driver.profile)
            if not name:
                continue
            try:
                conn.outport = self.backend.open_output(name)
            except Exception:
                continue                       # not ready yet: the next poll tries again
            conn.output_name = name
            conn.connected_at = time.monotonic()
            conn.setup_attempts = 1
            self.log(f"  {conn.driver.name}: output '{name}' appeared late; sending set-up")
            self._send_setup(conn)

    # Connections -----------------------------------------------------------

    def _connect(self, input_name: str, driver: Driver, output_name: str | None):
        def on_message(msg, driver=driver):
            if msg.type in REALTIME_TYPES and not self.show_realtime:
                return
            # 0.10.19a1: what a controller sends in the first minute after it connects (at most 25
            # messages), so the log shows whether it answers the set-up. Not clock or active sensing.
            conn_ = self.connections.get(input_name)
            if conn_ is not None and conn_.heard < 25 and time.monotonic() - conn_.connected_at < 60:
                conn_.heard += 1
                self.log(f"  {driver.name} sent: {msg.hex()}")
            try:
                for event in driver.parse(msg):
                    self.events.put(event)
            except Exception as exc:  # never let a bad message kill rtmidi's thread
                self.events.put(driver.event("unmapped", f"parse error: {exc}", msg=msg))

        outport = None
        if output_name:
            self.log(f"  {driver.name}: opening output '{output_name}'")
            try:
                outport = self.backend.open_output(output_name)
            except Exception as exc:
                self._report_error(f"Could not open {output_name} ({exc}); no set-up sent.")
        self.log(f"  {driver.name}: opening input '{input_name}'")
        try:
            inport = self.backend.open_input(input_name, on_message)
        except Exception as exc:
            self._report_error(f"Could not open {input_name} ({exc}).")
            if outport is not None:
                outport.close()
            return None
        conn = Connection(driver, input_name, inport, output_name, outport)
        self.connections[input_name] = conn
        detail = f"in: {input_name}, out: {output_name if outport else 'NONE, so no set-up was sent'}"
        self.events.put(ControlEvent(driver.name, "connected", "device", raw=(detail,)))
        return conn

    def _send_setup(self, conn: Connection) -> None:
        messages = conn.driver.init_messages() + conn.driver.query_messages()
        if not messages or conn.outport is None:
            return
        pre = conn.driver.pre_init_messages()
        if pre:
            self.log(f"  {conn.driver.name}: first {', '.join(m.hex() for m in pre)}, then a pause")
            try:
                conn.send_all(pre)
                if isinstance(self.backend, MidoBackend):
                    time.sleep(0.25)            # (not with the fake ports of the tests)
            except Exception as exc:
                self._report_error(f"Could not set up {conn.driver.name} ({exc}).")
                return
        conn.last_setup_at = time.monotonic()
        for m in messages:
            self.log(f"  {conn.driver.name}: sending to '{conn.output_name}': {m.hex()}")
        self.log(f"  {conn.driver.name}: sending {len(messages)} set-up message(s)")
        try:
            conn.send_all(messages)
            self.log(f"  {conn.driver.name}: set-up sent")
        except Exception as exc:
            self._report_error(f"Could not set up {conn.driver.name} ({exc}).")

    def _resend_setup(self, conn: Connection) -> None:
        self._send_setup(conn)
        self.log(f"  {conn.driver.name}: set-up sent again (attempt {conn.setup_attempts})")
        # Tell the play session to paint every light again, as it does when a controller connects.
        self.events.put(ControlEvent(conn.driver.name, "connected", "device", raw=("set-up sent again",)))

    def _check_setup(self) -> None:
        """Resend set-up once if a device has not confirmed it; warn if it still has not."""
        now = time.monotonic()
        for conn in self.connections.values():
            if conn.outport is None:
                continue
            age = now - conn.connected_at
            if conn.driver.confirmed is None:
                # 0.10.19a1 (Roy, 2026-12-20: after a power-on the Launchpad Pro MK3 showed its own
                # lights until he replugged it). It cannot say whether it switched to Programmer
                # mode, so a set-up sent while it was still starting up was never noticed as lost.
                # Send it again a few times in the first minute.
                i = conn.setup_attempts - 1
                if i < len(self.BLIND_RESEND_AGES) and age > self.BLIND_RESEND_AGES[i]:
                    conn.setup_attempts += 1
                    self._resend_setup(conn)
                continue
            if conn.driver.confirmed is not False:
                continue
            if conn.setup_attempts == 1 and age > 1.5:
                conn.setup_attempts = 2
                self._resend_setup(conn)
            elif conn.setup_attempts >= 2 and age > 3.5 and not conn.warned:
                conn.warned = True
                self._report_error(
                    f"{conn.driver.name} has not confirmed its set-up. Set-up was sent to "
                    f"'{conn.output_name}'. Check that this is the right port.")


    def _disconnect(self, input_name: str, reason: str) -> None:
        conn = self.connections.pop(input_name)
        if reason == "shutdown":
            try:
                conn.send_all(conn.driver.exit_messages())
            except Exception:
                pass   # device already gone
        conn.close()
        self.events.put(ControlEvent(conn.driver.name, "disconnected", "device", raw=(reason,)))

    # Output (milestone 0D) ------------------------------------------------

    def driver(self, device: str) -> Driver | None:
        """The driver of a connected controller, by its name, e.g. "Launchpad Pro MK3"."""
        for conn in self.connections.values():
            if conn.driver.name == device:
                return conn.driver
        return None

    def send(self, device: str, messages) -> bool:
        """Send messages to a connected controller. Returns False if it is not connected.
        A failing send (device just unplugged) is ignored; the next poll notices."""
        for conn in self.connections.values():
            if conn.driver.name == device and conn.outport is not None:
                try:
                    conn.send_all(messages)
                    return True
                except Exception:
                    return False
        return False

    def close(self) -> None:
        """Return controllers to their normal modes and close every port."""
        for name in list(self.connections):
            self._disconnect(name, reason="shutdown")

    # Reading ---------------------------------------------------------------

    def drain(self, limit: int = 1000) -> list[ControlEvent]:
        out = []
        while len(out) < limit:
            try:
                out.append(self.events.get_nowait())
            except queue.Empty:
                break
        return out
