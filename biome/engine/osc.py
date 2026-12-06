"""Minimal OSC client for scsynth over UDP on localhost.

One UDP socket is used for sending and receiving, because scsynth replies to the
address a message came from. A background thread receives replies and passes them to
registered handlers. Message encoding uses python-osc's builders and parser.
"""

import socket
import threading
import time
from collections.abc import Callable

from pythonosc.osc_bundle_builder import OscBundleBuilder
from pythonosc.osc_message_builder import OscMessageBuilder
from pythonosc.osc_packet import OscPacket, ParseError

Handler = Callable[[str, list], None]


def build_message(address: str, *args) -> bytes:
    builder = OscMessageBuilder(address)
    for arg in args:
        builder.add_arg(arg)
    return builder.build().dgram


def build_bundle(timestamp: float, messages: list[tuple]) -> bytes:
    """Bundle (address, *args) tuples, to be executed at a Unix timestamp."""
    bundle = OscBundleBuilder(timestamp)
    for address, *args in messages:
        builder = OscMessageBuilder(address)
        for arg in args:
            builder.add_arg(arg)
        bundle.add_content(builder.build())
    return bundle.build().dgram


class OscClient:
    def __init__(self, host: str, port: int):
        self.target = (host, port)
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._sock.bind(("127.0.0.1", 0))
        self._sock.settimeout(0.2)
        self._handlers: dict[str, list[Handler]] = {}
        self._lock = threading.Lock()
        self._running = True
        self._thread = threading.Thread(target=self._receive_loop, name="osc-receive", daemon=True)
        self._thread.start()

    # Sending ---------------------------------------------------------------

    def send(self, address: str, *args) -> None:
        self._sock.sendto(build_message(address, *args), self.target)

    def send_bundle(self, delay_s: float, messages: list[tuple]) -> None:
        """Send messages to be executed together, delay_s seconds from now."""
        self._sock.sendto(build_bundle(time.time() + delay_s, messages), self.target)

    # Receiving -------------------------------------------------------------

    def add_handler(self, address: str, handler: Handler) -> None:
        with self._lock:
            self._handlers.setdefault(address, []).append(handler)

    def remove_handler(self, address: str, handler: Handler) -> None:
        with self._lock:
            if handler in self._handlers.get(address, []):
                self._handlers[address].remove(handler)

    def request(self, address: str, args: tuple, reply_address: str, timeout: float,
                match: Callable[[list], bool] = lambda params: True) -> list | None:
        """Send a message and wait for a matching reply. Returns its params, or None."""
        done = threading.Event()
        result: list = []

        def on_reply(_address: str, params: list) -> None:
            if not done.is_set() and match(params):
                result.extend(params)
                done.set()

        self.add_handler(reply_address, on_reply)
        try:
            self.send(address, *args)
            return result if done.wait(timeout) else None
        finally:
            self.remove_handler(reply_address, on_reply)

    def _receive_loop(self) -> None:
        while self._running:
            try:
                data, _ = self._sock.recvfrom(65536)
            except (socket.timeout, TimeoutError):
                continue
            except OSError:
                break
            try:
                packet = OscPacket(data)
            except ParseError:
                continue
            for timed in packet.messages:
                message = timed.message
                with self._lock:
                    handlers = list(self._handlers.get(message.address, []))
                for handler in handlers:
                    try:
                        handler(message.address, list(message.params))
                    except Exception as exc:  # a faulty handler must not stop receiving
                        print(f"OSC handler error for {message.address}: {exc}")

    def close(self) -> None:
        self._running = False
        self._thread.join(timeout=1.0)
        self._sock.close()
