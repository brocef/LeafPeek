"""The overlay's end of a connection with a page in a browser on this computer (`leafpeek overlay --page`; docs/displays.md, "The overlay
for a page in your browser").

**A person reviews each change to this file** (design section 2). It is the one place where something outside LeafPeek can reach the overlay.

Who may try to get in, and what stops them:

- **Another computer:** the port is open at 127.0.0.1 alone.
- **Another site in the same browser:** a browser names the page in `Origin`, which no page can change, and the name it was asked for in `Host`.
  Any other than the page's own address and `127.0.0.1:<port>` gets 403 (`_request`).
- **Another program on this computer** can write any `Origin`. So both ends prove that they know a secret, and neither says it (`_proved`).
  Before the page's proof is right, the overlay sends its greeting alone, and nothing that arrived is drawn or kept. Nor can such a program keep
  the page out by staying: its connection is cut 5 seconds after its beginning, whatever it does (`_watch`).
- **A program that took the port first,** or passes messages on from another port: the overlay's proof holds the port, and the page checks it
  before it sends anything but its greeting. That is the page's end (`@leafpeek/web/overlay`).

The secret is a one-time code at first, and from then on a key that both ends work out from it. Neither is ever logged, nor put into an error's text.
**Whoever has both the code and a recording of the joining in which it was used can work out the key,** since the random bytes in it are sent openly.
Either alone gives nothing.
"""

from __future__ import annotations

import base64
import contextlib
import errno
import hmac
import json
import logging
import math
import os
import queue
import re
import secrets
import socket
import threading
import time
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import leafpeek
from leafpeek import platform
from leafpeek.host.quiet_server import HERE, served

log = logging.getLogger("leafpeek")
PORT = 8773  # where the page looks for the overlay
LINK = 1  # the connection's number: it rises when an older overlay would draw something wrong (docs/displays.md says when)
MARK = "leafpeek-overlay-1"  # the first line under every proof. The greetings and the proofs stay the same for every number of the connection
WITHIN = 5.0  # seconds that a connection has to prove itself, from its beginning
CODE_LASTS = 600.0  # seconds
LARGEST = 2**20  # bytes in one message
UNPROVED = 4  # connections at once that have proved nothing; one more is closed unanswered
SCALES = (0.25, 16)  # the least and the largest `scale` of a view from a page. LeafPeek's own are 1 and 2
SIDES = (1, 16_384)  # the same for each side of its `picture`, in pixels
PLUGINS = 200  # the most plugins in one
WAITING = 100  # messages that wait to be sent to a page; one more ends its connection
TAKING = 2.0  # seconds that a page has to take one message; else its connection ends. On Windows a cut alone wakes nobody who hangs while sending
CLOSING = 1.0  # seconds that the other end has to agree to a connection's end
RANDOM = 32  # bytes of a code, a key and each side's random bytes
REFUSED = 1008  # the code for a connection ended because of what it sent (RFC 6455, 7.4.1)
AWAY = 1001  # the same for one ended because this end goes
_WRITTEN = re.compile("[A-Za-z0-9_-]{43}")  # 32 bytes in base64url without its "="
_HOST = re.compile(r"[a-z0-9]([a-z0-9.-]*[a-z0-9])?\.?")
NOT_A_PAGE = ("leafpeek overlay: --page takes the address of a page that starts with https:// (or http://localhost or http://127.0.0.1), "
              "for example https://example.org.")


def page_address(given: str) -> str:
    """The page's address as a browser writes it in `Origin`: scheme, name and port alone. Raises ValueError with the line to print, which
    does not repeat what was given: somebody may have pasted an address with a code in it."""
    try:
        parts = urlsplit(given)
        name, port = parts.hostname or "", parts.port
    except ValueError:
        raise ValueError(NOT_A_PAGE) from None
    usual = {"https": 443, "http": 80}.get(parts.scheme)
    if (usual is None or not given.isascii() or not given.isprintable() or " " in given or "@" in parts.netloc or not _HOST.fullmatch(name) or port == 0
            or parts.scheme == "http" and name not in ("localhost", HERE)):
        raise ValueError(NOT_A_PAGE)
    return f"{parts.scheme}://{name}" + (f":{port}" if port not in (None, usual) else "")


def written(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def is_written(given: object) -> bool:
    """Whether this is text that `written` could have made of 32 bytes. So nothing sent can put a line of its own under a proof."""
    return isinstance(given, str) and _WRITTEN.fullmatch(given) is not None


def proof(secret: bytes, word: str, address: str, port: int, n: str, m: str) -> str:
    """What shows that its maker knows the secret: an HMAC-SHA-256 over who made it (`word`, "overlay" or "page"), the page's address, the
    port, and both sides' random bytes. With the word "key" it is the lasting key, which is never sent."""
    text = "\n".join((MARK, word, address, str(port), n, m))
    return written(hmac.new(secret, text.encode("utf-8"), "sha256").digest())


def _number(text: str) -> float:
    """A number with a point or an exponent, and the words NaN and Infinity, which Python's `json` takes and JSON does not have. Raises ValueError
    for what is no finite number, as 1e999 is none."""
    number = float(text)
    if not math.isfinite(number):
        raise ValueError("no finite number")
    return number


def _between(given: object, limits: tuple[float, float]) -> bool:
    return type(given) in (int, float) and limits[0] <= given <= limits[1]


def fits(view: object) -> bool:
    """Whether a page's view has a size and a number of plugins that can be drawn. `picture` is None before the first one."""
    if not isinstance(view, dict):
        return False
    picture, plugins = view.get("picture"), view.get("plugins")
    return (_between(view.get("scale"), SCALES) and isinstance(plugins, list) and len(plugins) <= PLUGINS
            and (picture is None or isinstance(picture, list) and len(picture) == 2 and all(_between(side, SIDES) for side in picture)))


class _Once:
    """Logs each line once in a run: whoever knocks at the port again and again does not fill the log."""

    def __init__(self) -> None:
        self._said: set[str] = set()

    def __call__(self, text: str) -> None:
        if text not in self._said:
            self._said.add(text)
            log.warning("%s", text)


def write_private(file: Path, text: str) -> None:
    """Writes a file that only the player can read (where a system has such modes; on Windows it lies in the player's own folder). It is made
    under a random name and then renamed, so that nobody finds it half written, or with an older file's mode."""
    file.parent.mkdir(parents=True, exist_ok=True)
    temporary = file.with_name(f".{file.name}.{secrets.token_hex(8)}.tmp")
    try:
        with open(os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as out:
            out.write(text)
        os.replace(temporary, file)
    except BaseException:
        with contextlib.suppress(OSError):
            temporary.unlink(missing_ok=True)
        raise


class Keys:
    """The lasting keys in `overlay-page.json`, one for each page's address."""

    def __init__(self, folder: Path) -> None:
        self._file = folder / "overlay-page.json"
        self._say = _Once()

    def tidy(self) -> None:
        """Deletes what an overlay that was stopped while it wrote the file left beside it, since keys stand in that too. Only for whoever has the
        port, so that no other overlay is writing."""
        left = re.compile(re.escape(f".{self._file.name}.") + r"[0-9a-f]{16}\.tmp")  # as `write_private` names them
        with contextlib.suppress(OSError):
            for file in list(self._file.parent.iterdir()):
                if left.fullmatch(file.name):
                    with contextlib.suppress(OSError):
                        file.unlink()

    def _read(self) -> dict[str, str]:
        """Raises OSError for a file that is there and cannot be read, so that `put` never writes over the keys of other pages."""
        try:
            found = json.loads(self._file.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        except (ValueError, RecursionError):  # damaged: whoever joined before joins anew
            self._say(f"{self._file.name} cannot be read, so the pages in it are not known any more")
            return {}
        return {address: key for address, key in found.items() if is_written(key)} if isinstance(found, dict) else {}

    def get(self, address: str) -> bytes | None:
        try:
            key = self._read().get(address)
        except OSError as error:
            self._say(f"{self._file.name} cannot be read: {error.strerror}")
            return None
        return base64.urlsafe_b64decode(key + "=") if key is not None else None

    def put(self, address: str, key: str) -> None:
        """Raises OSError when it cannot be saved; the file is then as it was."""
        write_private(self._file, json.dumps({**self._read(), address: key}, indent=1))


class Code:
    """A one-time code: for one joining, and for 10 minutes."""

    def __init__(self, now: float) -> None:
        self.secret = secrets.token_bytes(RANDOM)
        self.used = False
        self._ends = now + CODE_LASTS

    def over(self, now: float) -> bool:
        return self.used or now >= self._ends

    def address(self, page: str) -> str:
        """The address that brings the code to the page. It stands behind "#", so no browser sends it to the page's server."""
        return f"{page}/#/overlay/{written(self.secret)}"


class _Page:
    """A page that has proved itself. What is sent to it waits in a queue for a thread of its own, so that sending never holds up a drawing."""

    def __init__(self, connection: Any, ended: type[Exception]) -> None:
        self._connection, self._ended = connection, ended
        self._messages: queue.Queue[dict[str, Any] | None] = queue.Queue(WAITING)
        self._thread = threading.Thread(target=self._run, name="leafpeek page", daemon=True)
        self._thread.start()

    def _run(self) -> None:
        with contextlib.suppress(self._ended, OSError):
            while (message := self._messages.get()) is not None:
                self._connection.send(json.dumps(message))
            self._connection.close(AWAY)

    def put(self, message: dict[str, Any] | None) -> bool:
        """Sends a message, or with None ends the connection after those that wait. False when too many wait already: the connection is then cut."""
        try:
            self._messages.put_nowait(message)
        except queue.Full:
            cut(self._connection)
            return False
        return True

    def sent(self, seconds: float) -> None:
        """Waits until all is sent and the connection has ended, at most this long."""
        self._thread.join(seconds)


def cut(connection: Any) -> None:
    """Ends a connection at once, from any thread. Whoever reads from it stops waiting, and whoever writes to it too, on Windows only after `TAKING`.
    The package's reading thread then closes the socket."""
    with contextlib.suppress(OSError):
        connection.socket.shutdown(socket.SHUT_RDWR)
    # On Windows that wakes nobody who waits to read. This does: it is what the package's thread waits for beside the socket (not in its documents).
    with contextlib.suppress(OSError, AttributeError):
        connection.shutdown_notifier.send(b"x")


def _listening(port: int) -> socket.socket:
    """A socket that listens on this port of 127.0.0.1 alone, taken as `QuietServer.server_bind` takes one. Raises OSError when it cannot."""
    if port != 0 and platform.reuse_closing_ports() and served(HERE, port):  # else a Mac shares it with a program on all addresses
        raise OSError(errno.EADDRINUSE, os.strerror(errno.EADDRINUSE))
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        platform.bind_alone(sock)
        if platform.reuse_closing_ports():
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((HERE, port))
        sock.listen()
    except BaseException:
        sock.close()
        raise
    return sock


class PageLink:
    """Listens for the page at `address` (as `page_address` gives it), from `start` until `close`. One page at a time is the overlay's: the one that
    proved itself last."""

    def __init__(self, address: str, keys: Keys, port: int = PORT, clock: Callable[[], float] = time.monotonic, code: Code | None = None) -> None:
        """Takes the port: raises OSError when that fails, and ImportError without the package `websockets`. `clock` is what `code` was made
        with. `self.port` is the port taken, also when 0 was given."""
        from websockets.exceptions import ConnectionClosed  # here, so that nothing but `--page` needs the package
        from websockets.sync import server

        self._library, self._ended = server, ConnectionClosed
        self.address, self._keys, self._clock, self._code = address, keys, clock, code
        self._tell: Callable[[str, Any], None] = lambda what, value: None
        self._lock = threading.Lock()  # around all below, and around each `tell`, so that nothing of a page is told after another one's joining
        self._current: _Page | None = None
        self._open: set[Any] = set()  # every connection
        self._unproved: dict[Any, float] = {}  # those that have proved nothing, with the moment at which each is cut
        self._changed = threading.Condition(self._lock)  # told of a new one, and of the end
        self._say = _Once()
        self._closing = False
        self._server: Any = None
        self._sock = _listening(port)
        self.port: int = self._sock.getsockname()[1]

    def start(self, tell: Callable[[str, Any], None]) -> None:
        """Lets connections in. `tell(what, value)` is called from other threads, one call at a time, and only about a page that has proved itself:

        - "joined": it is the overlay's page from now on, and has shown nothing yet. "gone": its connection has ended, and no other came.
        - "view" (with the view), "same" (the last one still holds), "nothing" (no game is shared there).
        - "overlay too old", "page too old": the page's connection has another number, so it did not join.
        - "not saved": it did not join, since its key could not be written.

        And about no page: "deaf", when no connection can come any more."""
        self._tell = tell
        self._keys.tidy()
        quiet = logging.Logger("websockets")
        quiet.disabled = True  # the package can log each message; nothing of a connection is written down but the lines of this file
        self._server = self._library.serve(self._handle, sock=self._sock, origins=[self.address], process_request=self._request, compression=None,
                                           server_header=None, open_timeout=None, ping_interval=None, close_timeout=CLOSING, max_size=LARGEST,
                                           logger=quiet, create_connection=self._connections())
        self._threads = [threading.Thread(target=run, name="leafpeek page link", daemon=True) for run in (self._serve, self._watch)]
        for thread in self._threads:
            thread.start()

    def close(self) -> None:
        """Sends what still waits, then ends every connection and gives the port back."""
        with self._lock:
            self._closing, page = True, self._current
            self._changed.notify()
        if self._server is None:
            self._sock.close()
            return
        if page is not None and page.put(None):
            page.sent(2 * CLOSING)
        with self._lock:
            left = list(self._open)
        for connection in left:
            cut(connection)
        self._server.shutdown()
        for thread in self._threads:
            thread.join()

    def send(self, message: Mapping[str, Any]) -> None:
        """Hands a display's message to the page, if there is one. Never waits."""
        page = self._current
        if page is not None and not page.put({"type": "send", "message": message}):
            self._say("the page takes no messages any more, so its connection ends")

    def _serve(self) -> None:
        """Takes connections until `close`. The package stops for good at the first error of the port, so that is told."""
        try:
            self._server.serve_forever()
        finally:
            with self._lock:
                if not self._closing:
                    self._sock.close()  # so that a page is refused at once, and an overlay started anew gets the port
                    self._say("the overlay takes no connections any more, since its port failed: it has to be started again")
                    self._tell("deaf", None)

    # who gets in

    def _watch(self) -> None:
        """Cuts each connection that has not proved itself in time. This is the only time limit before the proof. It ends the socket and asks nothing
        of the connection's own threads: they hang when they answer somebody who reads nothing."""
        with self._changed:
            while not self._closing:
                now = time.monotonic()
                for connection in [connection for connection, ends in self._unproved.items() if ends <= now]:
                    del self._unproved[connection]  # its place is free, however long its threads still need
                    cut(connection)
                self._changed.wait(min(self._unproved.values()) - now if self._unproved else None)

    def _connections(self) -> type:
        """The package's connection, counted from its beginning to its end."""
        link = self

        class Counted(self._library.ServerConnection):
            def __init__(self, sock: socket.socket, *given: Any, **named: Any) -> None:
                self.socket = sock  # as the package does later
                with link._lock:
                    if link._closing or len(link._unproved) >= UNPROVED:
                        raise ConnectionRefusedError  # the package closes it unanswered
                    link._open.add(self)
                    link._unproved[self] = time.monotonic() + WITHIN
                    link._changed.notify()
                try:
                    sock.settimeout(TAKING)  # for sending: the package reads only what has already come
                    super().__init__(sock, *given, **named)
                except BaseException:
                    link._forget(self)
                    raise
                with link._lock:
                    if link._closing or self not in link._unproved:  # it was cut before its thread waited for that
                        cut(self)

            def close_socket(self) -> None:  # the package calls it at the end of every connection, however it ended
                super().close_socket()
                link._forget(self)

        return Counted

    def _forget(self, connection: Any) -> None:
        with self._lock:
            self._open.discard(connection)
            self._unproved.pop(connection, None)

    def _request(self, connection: Any, request: Any) -> Any:
        """The first check, before a connection becomes one: 403 for all but the page itself, with nothing said about why."""
        headers = request.headers
        if headers.get_all("Host") == [f"{HERE}:{self.port}"] and headers.get_all("Origin") == [self.address] and request.path == "/":
            return None
        self._say("a connection was refused: it did not come from the page that this overlay serves")
        return connection.respond(403, "Not allowed.\n")

    def _handle(self, connection: Any) -> None:
        """One connection, on a thread of its own, from the end of the browser's handshake on."""
        try:
            page = self._proved(connection)
            if page is not None:
                self._listen(connection, page)
            connection.close(REFUSED)  # does nothing when it has ended already
        except self._ended:
            pass
        except Exception as error:  # its name alone: nothing that was sent goes into the log
            self._say(f"a connection with a page failed: {type(error).__name__}")
            cut(connection)

    def _message(self, connection: Any) -> dict[str, Any] | None:
        """The next message, or None for anything that is not one."""
        try:
            text = connection.recv()
            found = json.loads(text, parse_float=_number, parse_constant=_number) if isinstance(text, str) else None
        except (ValueError, RecursionError):
            return None
        return found if isinstance(found, dict) else None

    def _secret(self, by: str) -> bytes | None:
        if by == "key":
            return self._keys.get(self.address)
        return self._code.secret if self._code is not None and not self._code.over(self._clock()) else None

    def _proved(self, connection: Any) -> _Page | None:
        """The greetings and the proofs. None unless the page's proof is right and it has joined."""
        hello = self._message(connection)
        if hello is None or hello.get("type") != "hello" or type(hello.get("link")) is not int or hello.get("by") not in ("code", "key") or not is_written(hello.get("n")):
            return None
        by, n, m = hello["by"], hello["n"], written(secrets.token_bytes(RANDOM))
        # Without a secret the greeting looks the same, and no proof can be right: nobody learns whether a page ever joined, or a code waits.
        secret = self._secret(by) or secrets.token_bytes(RANDOM)
        connection.send(json.dumps({"type": "hello", "link": LINK, "m": m, "proof": proof(secret, "overlay", self.address, self.port, n, m)}))
        answer = self._message(connection)
        if answer is None or answer.get("type") != "proof" or not is_written(answer.get("proof")):
            return None
        if not hmac.compare_digest(answer["proof"].encode("ascii"), proof(secret, "page", self.address, self.port, n, m).encode("ascii")):
            self._say("a connection was refused: its proof was wrong")
            return None
        return self._join(connection, by, secret, hello["link"], proof(secret, "key", self.address, self.port, n, m))

    def _join(self, connection: Any, by: str, secret: bytes, number: int, key: str) -> _Page | None:
        """After the page's right proof."""
        with self._lock:
            if self._closing or connection not in self._unproved:  # its time is over
                return None
            if self._secret(by) != secret:  # since the greeting the code was used or became too old, or another key was made
                return None
            if number != LINK:
                if self._current is None:
                    self._tell("overlay too old" if number > LINK else "page too old", None)
                return None
            if by == "code":
                try:
                    self._keys.put(self.address, key)
                except OSError as error:
                    log.warning("the page has not joined: its key could not be saved (%s)", error.strerror)
                    self._tell("not saved", None)
                    return None
                self._code.used = True
            del self._unproved[connection]
            page, before = _Page(connection, self._ended), self._current
            page.put({"type": "joined", "leafpeek": leafpeek.__version__})
            if before is not None and before.put({"type": "replaced"}):
                before.put(None)
            self._current = page
            self._tell("joined", None)
        log.info("the page has joined")
        return page

    # what a page says

    def _listen(self, connection: Any, page: _Page) -> None:
        """Until the connection ends, or sends what is no message."""
        try:
            while (message := self._message(connection)) is not None:
                what, view = message.get("type"), message.get("view")
                with self._lock:
                    if self._current is not page:  # another page took over: this one is only being told so
                        continue
                    if what == "view":
                        if fits(view):
                            self._tell("view", view)
                        else:
                            self._say("a view was passed over: its size or its number of plugins cannot be right")
                    elif what in ("same", "nothing"):
                        self._tell(what, None)
        finally:
            with self._lock:
                if self._current is page:
                    self._current = None
                    self._tell("gone", None)
            page.put(None)
            log.info("the page's connection has ended")
