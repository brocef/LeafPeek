"""LeafPeek's web app on this computer (docs/displays.md): used by `leafpeek run`, `leafpeek browser-app` and
`examples/web_page.py`. It serves the app built into `web/app/` (by `npm run build:app`, committed, so playing needs no Node),
the view at `/view`, what the app sends at `/send`, the look, the items' icons,
and each plugin's own page."""

from __future__ import annotations

import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePosixPath
from threading import Thread
from urllib.parse import unquote

from leafpeek import look
from leafpeek.host.host import PANEL, Host
from leafpeek.host.own_controls import OwnControls
from leafpeek.host import quiet_server
from leafpeek.host.quiet_server import own_host, own_post

APP = Path(__file__).with_name("web") / "app"  # the built app; a module name, so a test can point it at a copy
RECORD = "built-from.json"  # the build's list of its files, written last by the build
MISSING = "The web app is missing from this copy of LeafPeek; reinstall it, or rebuild it with npm run build:app."
CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-src 'self'; "
       "frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'none'")
TEXT = "text/plain; charset=utf-8"
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".svg": "image/svg+xml; charset=utf-8", ".json": "application/json; charset=utf-8", ".png": "image/png"}
OTHER = "application/octet-stream"
LOOK = {"/look.css": ("look.css", "text/css"), "/look.json": ("look.json", "application/json"), "/mark.svg": ("mark.svg", "image/svg+xml")}
ICON = re.compile(r"/item-icons/([1-9][0-9]{0,15})-([0-9a-f]{8})\.png")  # the one way to write an icon's address: its ID and its version


def _outputs() -> dict[str, str] | None:
    """The build's files, by path inside `APP`, read afresh on each call and kept nowhere (a rebuild shows on the next load); None
    when the list is missing, unreadable, or of the wrong shape (anything but an object whose `outputs` maps paths to text)."""
    try:
        record = json.loads((APP / RECORD).read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return None
    outputs = record.get("outputs") if isinstance(record, dict) else None
    if not isinstance(outputs, dict) or not all(isinstance(path, str) and isinstance(hashed, str) for path, hashed in outputs.items()):
        return None
    return outputs


def _plain(path: str) -> bool:
    """Whether a listed path names a file inside `APP`: relative, with no `..`, `.` or empty part, no backslash and no colon (on
    Windows `C:` names a drive and `name:stream` a file's hidden stream), and whose real place, links followed, is in `APP`."""
    if not path or "\\" in path or ":" in path or path.startswith("/") or any(part in ("", ".", "..") for part in path.split("/")):
        return False
    try:
        folder = APP.resolve()
        return (APP / path).resolve().is_relative_to(folder)
    except (OSError, RuntimeError):  # a link that cannot be followed, or loops
        return False


UNDERSTOOD = "Not a message LeafPeek understands."  # `/send`'s answer to a body it cannot read; never Python's own error text
LONGEST_BODY = 10_000  # bytes; `/send` refuses a longer body unread
_UNREADABLE = object()  # what `_message` answers for such a body (not None, since `null` is a message JSON can hold)


class Handler(BaseHTTPRequestHandler):
    """Only this computer can connect, and no other web site can use it through your browser: the page answers to
    `127.0.0.1` and `localhost` only (`own_host`). With a list of home-network computers (`browser-app --network`), those
    computers can connect too and get the whole page, at this computer's address that their connection arrived at as well;
    every other computer's connection is closed unanswered (`QuietServer.verify_request`). The host is the server's (`start`)."""

    def log_message(self, *_) -> None:
        pass

    def _answer(self, status: int, body: bytes = b"", kind: str = TEXT, **headers: str) -> None:
        self.send_response(status)
        named = {name.replace("_", "-"): value for name, value in headers.items()}
        for name, value in {"Content-Type": kind, "Content-Length": str(len(body)), "Cache-Control": "no-store", **named}.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def _allowed(self, post: bool) -> bool:
        """Whether the request's `Host` (and for a POST its `Origin`) is the server's own: one of this computer's names, or with
        a list the address the connection arrived at (the home-network item, D4)."""
        _, also = self.server.names(self)
        if post:
            return own_post(self.headers.get("Host"), self.headers.get("Origin"), self.server.server_port, also)
        return own_host(self.headers.get("Host"), self.server.server_port, also)

    def _here(self) -> bool:
        """Whether the request comes from this computer: from the connection's own address, never from a header."""
        return self.server.names(self)[0]

    def do_GET(self) -> None:
        """Answers by the path exactly as sent: nothing is decoded or joined, so `..` and `%2e%2e` cannot name a file. The one
        exception is a plugin's name in `/plugins/<name>`, decoded and only looked up among the host's plugins."""
        host: Host = self.server.host
        if not self._allowed(post=False):
            self._answer(403)
        elif self.path == "/view":
            view, controls = host.view(), self.server.controls
            if controls is not None:  # only here: `Host.view()` never has them, so no other program's page does
                view = {**view, "controls": controls.view(self._here())}
            self._answer(200, json.dumps(view).encode(), "application/json; charset=utf-8")
        elif self.path in LOOK:  # the shared look, for the app's marks (look.json), its styles and icon, and panel.html
            name, kind = LOOK[self.path]
            self._answer(200, look.text(name).encode("utf-8"), f"{kind}; charset=utf-8")
        elif self.path.startswith("/item-icons/"):
            self._icon(host)
        elif self.path.startswith("/plugins/"):
            self._own_page(host, self.path.removeprefix("/plugins/"))
        else:
            self._app_file("index.html" if self.path == "/" else self.path.removeprefix("/"), self.path == "/")

    def _icon(self, host: Host) -> None:
        """An item's icon, from memory, or 404 for anything but the address of one that is here. A changed icon has another address, so a
        browser may keep this one for good. Another web site is told nothing, or it could learn which icons are kept: a browser says
        in `Sec-Fetch-Site` which site asks, and `same-site` is another page on this computer."""
        found = ICON.fullmatch(self.path)
        own = self.headers.get("Sec-Fetch-Site", "none") in ("same-origin", "none")
        icon = host.icon(int(found[1]), found[2]) if found is not None and own else None
        only = {"Cross_Origin_Resource_Policy": "same-origin"}
        if icon is None:
            self._answer(404, **only)
        else:
            self._answer(200, icon, "image/png", Cache_Control="private, max-age=31536000, immutable", **only)

    def _app_file(self, path: str, needed: bool) -> None:
        """One of the build's files, or 404 for a path the build did not list; 500 with `MISSING` when the list or the file cannot
        be read (and for `/` when the list names no index.html)."""
        outputs = _outputs()
        if outputs is None or (needed and path not in outputs):
            self._answer(500, MISSING.encode())
            return
        if path not in outputs or not _plain(path):
            self._answer(404)
            return
        try:
            body = (APP / path).read_bytes()
        except OSError:
            self._answer(500, MISSING.encode())
            return
        self._answer(200, body, TYPES.get(PurePosixPath(path).suffix.lower(), OTHER), Content_Security_Policy=CSP)

    def _own_page(self, host: Host, sent: str) -> None:
        """A plugin's own `web/index.html`, sandboxed; 404 for a name that does not decode, an unknown plugin, one with no page
        of its own (its panel is drawn by the app), or a page that cannot be read."""
        try:
            page = host.page(unquote(sent, errors="strict"))
        except (KeyError, UnicodeDecodeError, OSError):  # OSError: the host cannot find out, and has told the operator
            page = PANEL
        if page == PANEL:
            self._answer(404)
            return
        try:
            body = page.read_bytes()
        except OSError:  # removed, or made unreadable, since the host looked
            self._answer(404)
            return
        self._answer(200, body, "text/html; charset=utf-8", Content_Security_Policy="sandbox allow-scripts")

    def do_POST(self) -> None:
        if not self._allowed(post=True):
            self._answer(403)
            return
        message = self._message()
        if message is _UNREADABLE:
            self._answer(400, UNDERSTOOD.encode())
            return
        try:
            self._take(message)
        except ValueError as refused:  # the host's own sentence; half a letter (a lone surrogate) is written as \ud800
            self._answer(400, str(refused).encode("utf-8", "backslashreplace"))
        except (TypeError, RecursionError):  # not expected from the host; its text is Python's, so it is not sent
            self._answer(400, UNDERSTOOD.encode())
        else:
            self._answer(204)

    def _take(self, message: object) -> None:
        """Gives a `control` message to LeafPeek's own controls, where the program has them, and every other to the host."""
        host, controls = self.server.host, self.server.controls
        if controls is None:
            host.send(message)
        elif isinstance(message, dict) and message.get("type") == "control":
            controls.ask(message, self._here())
        else:
            controls.pass_on(host.send, message)

    def _message(self) -> object:
        """The body as JSON, or `_UNREADABLE`. A length that is not plain digits (missing, below 0, or a form only `int()` takes,
        such as "+5") is refused without reading anything, so that no read waits for a body that will not come. So is a length
        above `LONGEST_BODY`: reading only its start would carry out a message padded past the limit. A length written with more
        digits than `LONGEST_BODY` has is refused before `int()` sees it, since `int()` raises on more than 4300 digits."""
        length = self.headers.get("Content-Length")
        if (length is None or not (length.isascii() and length.isdigit()) or len(length) > len(str(LONGEST_BODY))
                or int(length) > LONGEST_BODY):
            return _UNREADABLE
        try:
            return json.loads(self.rfile.read(int(length)))
        except (ValueError, RecursionError):  # ValueError covers JSON that is not JSON, and bytes that are not UTF-8
            return _UNREADABLE


def listen(port: int, peers: tuple[str, ...] = ()) -> ThreadingHTTPServer:
    """A server bound to `port`, which answers nothing until `start`: on this computer only, or with `peers` (home-network
    addresses, `quiet_server.network_list`) on every address, for those computers as well. Raises `OSError` when the port
    cannot be used, so that a command can say so before anything else starts."""
    return quiet_server.bound(port, Handler, peers)


def address(server: ThreadingHTTPServer) -> str:
    """Where a browser on this computer finds the page."""
    return f"http://127.0.0.1:{server.server_port}"


def start(server: ThreadingHTTPServer, host: Host, controls: OwnControls | None = None) -> None:
    """Starts answering for `host`, on a thread of its own, and says where the app is, and who else it is for. With `controls`, the
    page can also capture, open LeafPeek's files and shut it down (docs/displays.md, "LeafPeek's own controls")."""
    server.host, server.controls = host, controls
    Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_port
    print(f"The plugins are at {address(server)}")
    peers = getattr(server, "peers", ())
    if peers:
        found = quiet_server.network_address()
        where = f"http://{found}:{port}" if found else f"{quiet_server.NOT_FOUND} on port {port},"
        listed, them = quiet_server.who(peers)
        print(f"Also on the home network, with no password, at {where} for {listed} only: anyone using {them} can open the plugins' "
              "pages and use them, including turning plugins on or off and changing settings.")


def serve(host: Host, port: int = 8770, controls: OwnControls | None = None) -> ThreadingHTTPServer:
    """`listen` and `start` at once."""
    server = listen(port)
    start(server, host, controls)
    return server
