"""Fetches the items' icons and keeps them (design section 2, "The one exception: item icons").

This is the only part of LeafPeek that asks a web site for something by itself while it runs. It asks one address, `ADDRESS`, for the
icon of an item in LeafPeek's own table that a display shows, and keeps the picture in a folder. The icons are the game's artwork,
© Nexon.

- **Every download ends in time,** whatever the other side does: see `_within_the_limit`.
- **Nothing waits for it.** `want`, `versions`, `png` and `pixels` look only in memory. One thread reads the folder and two download, and
  no lock is held meanwhile, so an icon kept earlier shows without waiting for the network.
- **What arrives is a stranger's file.** `written_again` checks it before OpenCV sees it, and only the picture it writes itself is kept
  or given out.
- **A failure pauses every download,** for 1 minute at first and 1 hour at most. After a pause one download is tried alone."""

from __future__ import annotations

import hashlib
import logging
import os
import re
import secrets
import stat
import threading
import time
import zlib
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from leafpeek.tables import items

log = logging.getLogger("leafpeek")

ADDRESS = "https://osmsdataexplorer.com/data/current/images/items/{:08d}.png"  # design section 2: no other without the owner's decision
HEADERS = {"User-Agent": "LeafPeek", "Accept": "image/png"}  # nothing of the player, and no version
AT_ONCE = 2  # downloads
ANSWER = 5.0  # seconds without anything arriving before a download is given up
WHOLE = 10.0  # seconds a whole download may take, from looking up the site's name to the last byte
MOST = 64 * 1024  # bytes a picture file may have; the largest icon of 2026-12-22 has 3,646
LARGEST = 128  # pixels on a side; the largest icon of 2026-12-22 is 46 x 48
PAUSES = (60.0, 3600.0)  # seconds: after a first failure, and the longest
RENEWED = 30 * 24 * 3600.0  # seconds after which a kept icon is downloaded again
UNFINISHED = 3600.0  # seconds after which a half-written file is one that a crash left, not one being written

SIGNATURE = b"\x89PNG\r\n\x1a\n"
CHANNELS = {2: 3, 6: 4}  # PNG's kinds with full colour: without and with opacity


class BadPicture(ValueError):
    """Why a file is not used. The text is LeafPeek's own and holds nothing from the file."""


def _blocks(data: bytes) -> list[tuple[bytes, bytes]]:
    """The kind and content of every block of a PNG file, each with a correct check sum, and nothing after the last."""
    if not data.startswith(SIGNATURE):
        raise BadPicture("it is not a PNG picture")
    found, at = [], len(SIGNATURE)
    while not found or found[-1][0] != b"IEND":
        length = int.from_bytes(data[at:at + 4], "big")
        end = at + 12 + length
        if at + 12 > len(data) or end > len(data):
            raise BadPicture("the picture is cut short")
        kind, content = data[at + 4:at + 8], data[at + 8:end - 4]
        if zlib.crc32(kind + content) != int.from_bytes(data[end - 4:end], "big"):
            raise BadPicture("the picture is damaged")
        found.append((kind, content))
        at = end
    if at != len(data):
        raise BadPicture("something follows the picture")
    return found


def _block(kind: bytes, content: bytes) -> bytes:
    return len(content).to_bytes(4, "big") + kind + content + zlib.crc32(kind + content).to_bytes(4, "big")


def _checked(data: bytes) -> tuple[int, int, bytes]:
    """The picture's width and height, and a PNG file with only the blocks that hold its pixels: no text, colour profile or animation.
    Everything is checked here first, sizes before anything is unpacked. BadPicture for any other file."""
    if len(data) > MOST:
        raise BadPicture("the file is too large")
    blocks = _blocks(data)
    kinds = [kind for kind, _ in blocks]
    head = blocks[0][1]
    if kinds[0] != b"IHDR" or len(head) != 13 or kinds.count(b"IHDR") != 1:
        raise BadPicture("the picture has no proper head")
    if any(kind[0] & 0x20 == 0 and kind not in (b"IHDR", b"PLTE", b"IDAT", b"IEND") for kind in kinds):  # a capital: it may not be passed over
        raise BadPicture("the picture has a part that is not known")
    across, down = int.from_bytes(head[:4], "big"), int.from_bytes(head[4:8], "big")
    if not (0 < across <= LARGEST and 0 < down <= LARGEST):
        raise BadPicture("the picture's size is not an icon's")
    channels = CHANNELS.get(head[9])
    if head[8] != 8 or channels is None or head[10:] != b"\0\0\0":  # packed and filtered in PNG's one way each, and not interlaced
        raise BadPicture("the picture is not 8-bit colour, line by line")
    packed = b"".join(content for kind, content in blocks if kind == b"IDAT")
    line = 1 + across * channels
    unpacking = zlib.decompressobj()
    try:
        rows = unpacking.decompress(packed, line * down + 1)  # never unpacks more than the picture needs, and one byte
    except zlib.error:
        raise BadPicture("the picture cannot be unpacked") from None
    if len(rows) != line * down or not unpacking.eof or unpacking.unused_data or max(rows[::line]) > 4:
        raise BadPicture("the picture does not hold what its head says")
    clear = [_block(kind, content) for kind, content in blocks if kind == b"tRNS" and channels == 3 and len(content) == 6][:1]
    return across, down, SIGNATURE + _block(b"IHDR", head) + b"".join(clear) + _block(b"IDAT", packed) + _block(b"IEND", b"")


def decoded(data: bytes) -> np.ndarray | None:
    """A picture's pixels as rows of blue, green, red and opacity, with no colour where nothing can be seen."""
    found = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_UNCHANGED)
    if found is None or found.dtype != np.uint8 or found.ndim != 3 or found.shape[2] not in (3, 4):
        return None
    if found.shape[2] == 3:
        found = cv2.cvtColor(found, cv2.COLOR_BGR2BGRA)
    found[found[..., 3] == 0] = 0
    return found


def written_again(data: bytes) -> bytes:
    """The same picture as a new PNG file, written here from its pixels. BadPicture for a file that is not a whole, small one."""
    across, down, plain = _checked(data)
    pixels = decoded(plain)
    if pixels is None or pixels.shape != (down, across, 4):
        raise BadPicture("the picture cannot be read")
    done, png = cv2.imencode(".png", pixels)
    if not done:
        raise BadPicture("the picture cannot be written")
    return png.tobytes()


@dataclass(frozen=True)
class _Icon:
    png: bytes
    version: str  # the first 8 hex digits of its sha256: a changed picture has another

    @classmethod
    def of(cls, png: bytes) -> _Icon:
        return cls(png, hashlib.sha256(png).hexdigest()[:8])


class Clock:
    """The time, and waiting for it. A test gives one of its own, which it moves by hand."""

    def now(self) -> float:
        return time.monotonic()

    def today(self) -> float:
        return time.time()

    def wait(self, changed: threading.Condition, seconds: float | None) -> None:
        """Until `changed` is notified, or for `seconds` at most."""
        changed.wait(seconds)


class _Failed(Exception):
    """Why a download did not work, for the log."""


class _Missing(Exception):
    """The site has no icon for this item."""


class ItemIcons:
    """The icons of LeafPeek's items, kept in `folder`. Every method can be called from any thread, and none waits for the disk or the
    network. It needs no `Host`, so one can serve several players."""

    def __init__(self, folder: str | Path, *, address: str = ADDRESS, clock: Clock | None = None) -> None:
        self.folder = Path(folder)
        self._address, self._clock = address, clock or Clock()
        self._changed = threading.Condition()  # guards everything below, and is told of every change
        self._icons: dict[int, _Icon] = {}
        self._pixels: dict[int, tuple[str, np.ndarray]] = {}  # with the version they are of
        self._look: dict[int, None] = {}  # IDs to look for in the folder; a dict keeps the order asked
        self._fetch: dict[int, None] = {}  # IDs to download
        self._busy: set[int] = set()  # IDs being looked for or downloaded
        self._given_up: set[int] = set()  # IDs not asked for again until LeafPeek starts again
        self._downloads = 0
        self._pause, self._until = 0.0, 0.0  # the last pause's length, 0 once a download has worked, and when it ends
        self._failures = 0  # counts the pauses, to tell a failure that began before the last one
        self._failing = False  # whether the log last said that downloads fail
        self._on, self._closed = True, False
        self._threads: list[threading.Thread] = []
        self._unwritten = False  # whether the log has said that the folder cannot be written

    # -------------------------------------------------------------------------------------------------- what the host asks

    def want(self, ids: Iterable[int]) -> None:
        """A display shows these items and has no icon for them."""
        known = [i for i in ids if items.by_id(i) is not None]
        with self._changed:
            if not self._on or self._closed:
                return
            for item_id in known:
                if not any(item_id in there for there in (self._icons, self._look, self._fetch, self._busy, self._given_up)):
                    self._look[item_id] = None
            if self._look and not self._threads:
                self._threads = [threading.Thread(target=run, name=name, daemon=True) for run, name in
                                 [(self._run_looking, "item icons, folder"), *[(self._run_fetching, "item icons, download")] * AT_ONCE]]
                for thread in self._threads:
                    thread.start()
            self._changed.notify_all()

    def versions(self, ids: Iterable[int]) -> dict[str, str] | None:
        """The version of each of these icons that is ready, by ID, for the view's `icons`. None while icons are off."""
        with self._changed:
            return {str(i): self._icons[i].version for i in ids if i in self._icons} if self._on else None

    def png(self, item_id: int, version: str) -> bytes | None:
        """The icon's file, or None when this version of it is not here or icons are off."""
        with self._changed:
            icon = self._icons.get(item_id) if self._on else None
        return icon.png if icon is not None and icon.version == version else None

    def pixels(self, item_id: int) -> np.ndarray | None:
        """The icon's pixels as `decoded` gives them, not to be changed, or None when it is not here or icons are off."""
        with self._changed:
            icon, kept = self._icons.get(item_id) if self._on else None, self._pixels.get(item_id)
        if icon is None:
            return None
        if kept is not None and kept[0] == icon.version:
            return kept[1]
        found = decoded(icon.png)
        if found is not None:
            found.flags.writeable = False
            with self._changed:
                self._pixels[item_id] = (icon.version, found)
        return found

    def turn(self, on: bool) -> None:
        """The setting `item_icons`. Off empties the queues at once; what is kept stays. A pause goes on, so that turning icons off and
        on asks the site no sooner."""
        with self._changed:
            self._on = on
            if not on:
                self._look.clear()
                self._fetch.clear()
            self._changed.notify_all()

    def close(self) -> None:
        """Ends the threads, without waiting for a download still going on: its thread ends with it, or with the program."""
        with self._changed:
            self._closed = True
            self._look.clear()
            self._fetch.clear()
            self._changed.notify_all()

    # -------------------------------------------------------------------------------------------------- the folder

    def _run_looking(self) -> None:
        self._remove_unfinished()
        while True:
            with self._changed:
                while not self._look:
                    if self._closed:
                        return
                    self._clock.wait(self._changed, None)
                item_id = self._first(self._look)
            icon, old = None, False
            try:
                icon, old = self._kept(item_id)
            except (OSError, BadPicture):  # none yet, or one that cannot be used
                pass
            except Exception as error:  # nothing may end this thread
                log.warning("a kept item icon could not be read: %s", type(error).__name__)
            with self._changed:
                self._busy.discard(item_id)
                if icon is not None:
                    self._icons[item_id] = icon
                if (icon is None or old) and self._on and not self._closed:
                    self._fetch[item_id] = None
                self._changed.notify_all()

    def _first(self, queue: dict[int, None]) -> int:
        """Takes the first ID of a queue in hand. With the lock held."""
        item_id = next(iter(queue))
        del queue[item_id]
        self._busy.add(item_id)
        return item_id

    def _remove_unfinished(self) -> None:
        """Removes the files that `_keep` had not moved into place when LeafPeek crashed. A new one may be another LeafPeek's."""
        try:
            for path in list(self.folder.iterdir()):
                if re.fullmatch(r"[0-9]+-[0-9a-f]{8}\.new", path.name) and self._clock.today() - path.lstat().st_mtime > UNFINISHED:
                    path.unlink()
        except OSError:  # no folder yet, or one that cannot be changed: they do no harm
            pass

    def _path(self, item_id: int) -> Path:
        return self.folder / f"{item_id}.png"

    def _kept(self, item_id: int) -> tuple[_Icon, bool]:
        """The icon in the folder, checked as a downloaded one is, and whether it is old enough to download again."""
        path = self._path(item_id)
        about = path.stat()
        if not stat.S_ISREG(about.st_mode):
            raise BadPicture("it is not a file")
        with open(path, "rb") as file:
            data = file.read(MOST + 1)
        return _Icon.of(written_again(data)), abs(self._clock.today() - about.st_mtime) > RENEWED  # abs: a date far ahead is no date

    def _keep(self, item_id: int, png: bytes) -> None:
        """Writes the file under a name of its own first and moves it in, so that two LeafPeeks never leave half of one."""
        path = self._path(item_id)
        new = path.with_name(f"{item_id}-{secrets.token_hex(4)}.new")
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            new.write_bytes(png)
            try:
                os.replace(new, path)
            except PermissionError:
                if not path.exists():
                    raise
                new.unlink(missing_ok=True)  # Windows, while another LeafPeek reads its own copy: that one does as well
        except OSError as error:
            try:
                new.unlink(missing_ok=True)
            except OSError:
                pass
            with self._changed:
                told, self._unwritten = self._unwritten, True
            if not told:
                log.warning("item icons cannot be kept in their folder, so they are downloaded again at the next start: %s", type(error).__name__)

    # -------------------------------------------------------------------------------------------------- the downloads

    def _ready(self) -> bool:
        """Whether a download may begin now. With the lock held. After a failure only one goes at a time until one works."""
        return (bool(self._fetch) and self._clock.now() >= self._until and not (self._pause and self._downloads))

    def _run_fetching(self) -> None:
        while True:
            with self._changed:
                while not self._ready():
                    if self._closed:
                        return
                    left = self._until - self._clock.now()
                    self._clock.wait(self._changed, left if self._fetch and left > 0 else None)
                item_id = self._first(self._fetch)
                self._downloads += 1
                failures = self._failures
            icon, why, again = None, None, False
            try:
                icon = _Icon.of(written_again(self._within_the_limit(item_id)))
            except _Missing:
                pass
            except BadPicture as error:
                why = str(error)
            except _Failed as error:
                why, again = str(error), True
            except Exception as error:  # nothing may end this thread, whatever a stranger's server sends
                why, again = type(error).__name__, True
            if icon is not None and not self._closed:
                self._keep(item_id, icon.png)
            self._finished(item_id, icon, why, again, failures)

    def _finished(self, item_id: int, icon: _Icon | None, why: str | None, again: bool, failures: int) -> None:
        """Takes in how a download ended. `why` is the reason it failed, None for one that worked or an item without an icon; `again` says
        that the item may be asked for later; `failures` is the count of pauses when it began."""
        with self._changed:
            self._busy.discard(item_id)
            worked, fails = False, False
            if icon is not None:
                self._icons[item_id] = icon
                if failures == self._failures:  # begun since the last failure, so the site works again
                    worked, self._failing, self._pause = self._failing, False, 0.0
            elif again:
                if self._on and not self._closed:
                    self._fetch[item_id] = None  # last in the queue
            else:
                self._given_up.add(item_id)
            if why is not None:
                fails, self._failing = not self._failing, True
                if failures == self._failures:  # the other download, begun before the pause, does not make it longer
                    self._pause = min(max(2 * self._pause, PAUSES[0]), PAUSES[1])
                    self._until = self._clock.now() + self._pause
                    self._failures += 1
            closed = self._closed
            self._changed.notify_all()
        if fails and not closed:
            log.warning("item icons cannot be downloaded now, so new ones show as names alone; LeafPeek tries again later: %s", why)
        elif worked:
            log.info("item icons can be downloaded again")
        with self._changed:  # only now, so that a download counts as over once the log has said how it ended
            self._downloads -= 1
            self._changed.notify_all()

    def _within_the_limit(self, item_id: int) -> bytes:
        """What `_download` gives or raises, or `_Failed` once `WHOLE` seconds are over or LeafPeek ends.

        Each download has a thread of its own. Whatever it does with a connection ends by itself at the limit, since no wait is longer than
        what is left (`_opener`). Looking up the site's name cannot be ended: the system does it, and says when it is done. A thread that
        hangs there is left alone. It starts no connection afterwards, and does not keep the program from ending."""
        until = self._clock.now() + WHOLE
        came: list[bytes | BaseException] = []

        def run() -> None:
            try:
                got: bytes | BaseException = self._download(item_id, until)
            except BaseException as error:  # raised again below, in the thread that waits
                got = error
            with self._changed:
                came.append(got)
                self._changed.notify_all()

        threading.Thread(target=run, name="item icon, one download", daemon=True).start()
        with self._changed:
            while True:
                left = self._left(until, WHOLE)  # first, so that what comes too late is not used
                if came:
                    break
                self._clock.wait(self._changed, left)
        got = came.pop()
        if isinstance(got, BaseException):
            raise got
        return got

    def _left(self, until: float, most: float) -> float:
        """The seconds that a download which ends at `until` may wait now, `most` at most. `_Failed` when there are none."""
        left = until - self._clock.now()
        if left <= 0 or self._closed:
            raise _Failed("the download took too long")
        return min(left, most)

    def _download(self, item_id: int, until: float) -> bytes:
        """The file at the item's address, which may be anything. Raises `_Missing`, `_Failed` or `BadPicture`."""
        import http.client
        import ssl
        import urllib.error

        try:
            with _opener(lambda: self._left(until, ANSWER)).open(self._request(item_id)) as response:
                if response.status != 200:
                    raise _Failed(f"the answer was {response.status}")
                if response.length is not None and response.length > MOST:
                    raise BadPicture("the file is too large")
                data = b""
                while part := response.read1(MOST + 1 - len(data)):
                    data += part
                    if len(data) > MOST:
                        raise BadPicture("the file is too large")
                if response.length:
                    raise _Failed("the connection ended early")
                return data
        except urllib.error.HTTPError as error:
            error.close()
            if error.code == 404:
                raise _Missing from None
            raise _Failed(f"the answer was {error.code}") from None
        except urllib.error.URLError as error:
            why = error.reason  # its text may be a proxy's, of any length
            if isinstance(why, TimeoutError):
                raise _Failed("no answer in time") from None
            if isinstance(why, ssl.SSLCertVerificationError):
                raise _Failed(f"the site's certificate is not accepted: {why.verify_message}") from None  # OpenSSL's own words
            raise _Failed(type(why if isinstance(why, Exception) else error).__name__) from None
        except TimeoutError:
            raise _Failed("no answer in time") from None
        except (OSError, http.client.HTTPException) as error:  # the text of the second may be the server's
            raise _Failed(type(error).__name__) from None

    def _request(self, item_id: int) -> Any:
        import urllib.request

        return urllib.request.Request(self._address.format(item_id), headers=HEADERS)


def _opener(left: Callable[[], float]) -> Any:
    """What asks: with certificates checked and the system's proxy used, as Python does by itself, and no redirect followed. Made for
    each download, so that a changed proxy is seen.

    `left` gives the seconds that the download may wait now, or raises. It is asked before every wait for the other side: a connection to each
    address of the name, a proxy's answer, the certificate exchange, and each part of the head and the picture. A socket's own time limit
    begins again with every part that arrives, so it alone would let a slow server go on without end."""
    import http.client
    import socket
    import ssl
    import urllib.request

    class Limited:
        def recv_into(self, *given: Any, **named: Any) -> int:
            self.settimeout(left())  # type: ignore[attr-defined]
            return super().recv_into(*given, **named)  # type: ignore[misc]

        def sendall(self, *given: Any, **named: Any) -> None:
            self.settimeout(left())  # type: ignore[attr-defined]
            super().sendall(*given, **named)  # type: ignore[misc]

    class Plain(Limited, socket.socket):
        def gettimeout(self) -> float:
            return left()  # what `ssl` gives the whole certificate exchange

    class Secure(Limited, ssl.SSLSocket):
        pass

    def connected(address: tuple[str, int], *_: Any) -> Plain:
        """As `socket.create_connection`, which would wait as long for each address of a name."""
        failed = OSError("the name has no address")
        for family, kind, protocol, _, where in socket.getaddrinfo(*address, 0, socket.SOCK_STREAM):
            made = Plain(family, kind, protocol)
            try:
                made.settimeout(left())
                made.connect(where)
                return made
            except OSError as error:
                made.close()
                failed = error
            except BaseException:
                made.close()
                raise
        raise failed

    def limited(kind: type[http.client.HTTPConnection]) -> Callable[..., http.client.HTTPConnection]:
        def make(*given: Any, **named: Any) -> http.client.HTTPConnection:
            connection = kind(*given, **named)
            connection._create_connection = connected  # type: ignore[attr-defined]  # kept by Python for its own tests to replace
            return connection
        return make

    context = ssl.create_default_context()
    context.sslsocket_class = Secure
    context.set_alpn_protocols(["http/1.1"])  # as Python does for a context of its own

    class Http(urllib.request.HTTPHandler):
        def http_open(self, request: Any) -> Any:
            return self.do_open(limited(http.client.HTTPConnection), request)

    class Https(urllib.request.HTTPSHandler):
        def https_open(self, request: Any) -> Any:
            return self.do_open(limited(http.client.HTTPSConnection), request, context=context)

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def _refuse(self, *_: Any) -> None:
            return None  # urllib then raises the answer as an HTTPError

        http_error_301 = http_error_302 = http_error_303 = http_error_307 = http_error_308 = _refuse

    return urllib.request.build_opener(NoRedirect, Http, Https(context=context))
