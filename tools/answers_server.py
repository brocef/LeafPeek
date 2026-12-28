"""Writes Python's answers for the page's server, the overlay's connection with a page, the items' icons, the logs, what the view says is being read, a
report's readings and the diagnostics (leafpeek/host/web_page.py, quiet_server.py, page_link.py, item_icons.py, logs.py, now.py, readings_file.py,
diagnostics.py). Rust has to give the same (`leafpeek-dev server rust/books/server.jsonl`).

    python tools/answers_server.py write            the book: rust/books/server.jsonl
    python tools/answers_server.py check            whether Python still gives the answers of the book; writes nothing
    python tools/answers_server.py random N FILE    N more cases of each kind that a generator can make, into a file that is not kept

Nothing here uses the network: a request is handed to the server's own code as bytes. Bytes stand in the book as a text with one letter for each
byte, and a long run of one letter is written once with its length (`in_runs`). The names in it are made up."""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import logging
import os
import random
import re
import sys
import tempfile
import zlib
from collections.abc import Callable, Iterator
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]  # this tree's LeafPeek, and the tools beside this file

import cv2  # noqa: E402
import numpy as np  # noqa: E402
from websockets.server import ServerProtocol  # noqa: E402

import leafpeek  # noqa: E402
from leafpeek.builtin.descriptions import EquipmentNumbers, Stat  # noqa: E402
from leafpeek.builtin.player_shop import PlayerShop  # noqa: E402
from leafpeek.engine.analysis import ReadArea, UnreadPart  # noqa: E402
from leafpeek.engine.loop import Looked  # noqa: E402
from leafpeek.engine.state import Accepted, Event  # noqa: E402
from leafpeek.host import diagnostics, item_icons, logs, page_link, quiet_server, readings_file, web_page  # noqa: E402
from leafpeek.host import now as hosts_now  # noqa: E402

BOOK = ROOT / "rust" / "books" / "server.jsonl"
FORMAT = 1
PORT = 8770
Case = tuple[str, str, dict[str, Any]]  # the function, the case's name, and its arguments


def line(what: Any) -> str:
    """ASCII alone, since an answer can hold half a letter."""
    return json.dumps(what, separators=(",", ":")) + "\n"


def in_runs(what: Any) -> Any:
    """The same with each long text of few letters as `{"runs": [["GET /", 1], ["a", 65000]]}`, so that the book stays small."""
    if isinstance(what, dict):
        return {name: in_runs(value) for name, value in what.items()}
    if isinstance(what, list):
        return [in_runs(one) for one in what]
    if not isinstance(what, str) or len(what) < 200:
        return what
    pieces = [[letter, len(run)] if letter else [run, 1] for run, letter, _ in re.findall(r"(?s)((.)\2{49,}|(?:(?!(.)\3{49}).)+)", what)]
    return {"runs": pieces} if any(count > 1 for _, count in pieces) else what


def letters(data: bytes) -> str:
    return data.decode("latin-1")


def short(data: bytes) -> Any:
    """Long bytes by their checksum, so that the book stays small."""
    return letters(data) if len(data) <= 300 else {"sha256": hashlib.sha256(data).hexdigest(), "length": len(data)}


def filled(folder: Path, files: dict[str, str | None], links: dict[str, str] | None = None) -> None:
    """Makes these files below a folder; None is a folder."""
    for name, content in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.mkdir() if content is None else path.write_bytes(content.encode("latin-1"))
    for name, target in (links or {}).items():
        (folder / name).symlink_to(target)


# ------------------------------------------------------------------------------------------------------------- the page's server


def page(request: str, files: dict[str, str | None], links: dict[str, str] | None = None, here: bool = True, also: str | None = None, controls: bool = False, view: Any = None,
         pages: dict[str, str | None] | None = None, icons: dict[str, str] | None = None) -> Any:
    """What the server answers to these bytes, and what the host was given. `files` lie below a folder of which `app` is the built app; `pages` are the plugins, each with its
    own page below that folder or None."""
    taken: list[Any] = []

    class Host:
        def view(self) -> Any:
            return view

        def icon(self, item: int, version: str) -> bytes | None:
            found = (icons or {}).get(f"{item}-{version}")
            return None if found is None else found.encode("latin-1")

        def page(self, plugin: str) -> Path:
            own = (pages or {})[plugin]
            return web_page.PANEL if own is None else folder / own

        def send(self, message: Any, by: str = "send") -> None:
            what = message.get("type") if isinstance(message, dict) else None
            if what == "refuse":
                raise ValueError("core's sm\u00f8r must be 1")
            if what == "break":
                raise TypeError("not to be sent")
            taken.append([by, message])

    class Controls:
        def view(self, here: bool) -> Any:
            return {"here": here}

        def ask(self, message: Any, here: bool) -> None:
            taken.append(["ask", here, message])

        def pass_on(self, send: Callable, message: Any) -> None:
            send(message, "pass on")

    with tempfile.TemporaryDirectory() as made:
        folder = Path(made).resolve()
        filled(folder, files, links)
        handler = web_page.Handler.__new__(web_page.Handler)
        handler.server = SimpleNamespace(names=lambda _: (here, () if also is None else (also,)), host=Host(), controls=Controls() if controls else None, server_port=PORT)
        handler.client_address, handler.rfile, handler.wfile = ("127.0.0.1", 1), io.BytesIO(request.encode("latin-1")), io.BytesIO()
        with mock.patch.object(web_page, "APP", folder / "app"):
            handler.handle()
    return {**answer_of(handler.wfile.getvalue()), "taken": taken}


def answer_of(sent: bytes) -> dict[str, Any]:
    """An answer taken apart. Rust leaves out `Server` and `Date`, and of what http.server refuses by itself (it says `Connection: close`) only the number counts."""
    if not sent.startswith(b"HTTP/"):
        return {"bare": short(sent)}
    head, _, body = sent.partition(b"\r\n\r\n")
    first, *lines = letters(head).split("\r\n")
    if "Connection: close" in lines:
        return {"refused": int(first.split()[1])}
    return {"first": first, "headers": [one for one in lines if not one.startswith(("Server: ", "Date: "))], "body": short(body)}


APP = {
    "app/index.html": "<!doctype html>", "app/page.js": "let a = 1", "app/sub/Page.CSS": "a {}", "app/a.svg": "<svg/>", "app/a.json": "{}", "app/a.png": "\x89PNG", "app/a.woff2": "\x00\xff", "app/none": "none",
    "app/not-listed.html": "x", "secret.txt": "secret", "app/folder.js": None,
    "app/built-from.json": json.dumps({"outputs": dict.fromkeys(["index.html", "page.js", "sub/Page.CSS", "a.svg", "a.json", "a.png", "a.woff2", "none", "missing.js", "../secret.txt", "sub/../page.js", "./page.js",
                                                                 "a//b.js", "/etc/hosts", "c:page.js", "sub\\page.js", "link.txt", "inside.js", "folder.js", "", ".", "to-nothing-outside.js"], "hash")}),
}
LINKS = {"app/link.txt": "../secret.txt", "app/inside.js": "page.js", "app/to-nothing-outside.js": "../nowhere.js"}
ICONS = {"5-0123abcd": "\x89PNG 5", "2000000-89abcdef": "\x89PNG", "1234567890123456-01234567": "far"}
PAGES = {"own": "plugins/own.html", "a b": "plugins/own.html", "sm\u00f8r": "plugins/own.html", "panel": None, "gone": "plugins/gone.html", "folder": "plugins"}
HOST = f"Host: 127.0.0.1:{PORT}\r\n"
OWN = HOST + f"Origin: http://127.0.0.1:{PORT}\r\n"


def got(path: str, headers: str = HOST, version: str = " HTTP/1.1") -> str:
    return f"GET {path}{version}\r\n{headers}\r\n"


def sent(body: str, headers: str = OWN, length: Any = None, path: str = "/send") -> str:
    raw = letters(body.encode("utf-8", "surrogatepass"))
    return f"POST {path} HTTP/1.1\r\n{headers}Content-Length: {len(raw) if length is None else length}\r\n\r\n{raw}"


def page_cases() -> Iterator[Case]:
    files = APP | {"plugins/own.html": "<p>own</p>"}
    usual = {"files": files, "links": LINKS, "view": {"about": 1, "\u00e9": ["\ud83d\ude00", 1.0, None, True]}, "pages": PAGES, "icons": ICONS}
    small = {"files": {"app/index.html": "x"}, "view": {"a": 1}, "pages": {}, "icons": {}}

    def case(name: str, request: str, base: dict[str, Any] = small, **more: Any) -> Case:
        return "page", name, {"request": request, **base, **more}

    for path in ["/", "/view", "/look.css", "/look.json", "/mark.svg", "/index.html", "/page.js", "/sub/Page.CSS", "/a.svg", "/a.json", "/a.png", "/a.woff2", "/none", "/missing.js", "/not-listed.html", "/built-from.json",
                 "/../secret.txt", "/%2e%2e/secret.txt", "/..%2fsecret.txt", "/sub/../page.js", "/./page.js", "/a//b.js", "//etc/hosts", "///page.js", "/c:page.js", "/sub\\page.js", "/link.txt", "/inside.js", "/to-nothing-outside.js",
                 "/folder.js", "/.", "/page.js?x", "/page.js#x", "/page%2ejs", "/PAGE.JS", "/view/", "/View", "/view?x", "page.js", "view", "*", f"http://127.0.0.1:{PORT}/view", "/send",
                 "/item-icons/5-0123abcd.png", "/item-icons/2000000-89abcdef.png", "/item-icons/1234567890123456-01234567.png", "/item-icons/12345678901234567-01234567.png", "/item-icons/05-0123abcd.png",
                 "/item-icons/5-0123abce.png", "/item-icons/5-0123ABCD.png", "/item-icons/5-0123abcd.PNG", "/item-icons/5-0123abcd.png?x", "/item-icons/5-0123abc.png", "/item-icons/5-0123abcdd.png",
                 "/item-icons/+5-0123abcd.png", "/item-icons/-0123abcd.png", "/item-icons/0-0123abcd.png", "/item-icons/%35-0123abcd.png", "/item-icons/5-0123abcg.png", "/item-icons/", "/item-icons/5-0123abcd.png\u0085", "/item-icons/\u0665-0123abcd.png".encode().decode("latin-1"),
                 "/plugins/own", "/plugins/a%20b", "/plugins/a+b", "/plugins/panel", "/plugins/gone", "/plugins/folder", "/plugins/nobody", "/plugins/", "/plugins/own/", "/plugins/OWN", "/plugins/%6fwn", "/plugins/%61%20%62", "/plugins/%6Fwn",
                 "/plugins/sm%C3%B8r", "/plugins/sm%c3%b8r", "/plugins/sm%C3r", "/plugins/%ff", "/plugins/own%", "/plugins/own%2", "/plugins/ow%6", "/plugins/ow%6e%", "/plugins/../secret.txt", "/plugins/sm\xc3\xb8r"]:
        yield case(f"GET {path}", got(path), usual)
    for name, headers in {
        "localhost": f"Host: localhost:{PORT}\r\n", "in capitals": f"hOST: LocalHost:{PORT}\r\n", "no port": "Host: 127.0.0.1\r\n", "another port": "Host: 127.0.0.1:8771\r\n", "another name": f"Host: evil.example:{PORT}\r\n",
        "none": "", "empty": "Host:\r\n", "a port with a zero": f"Host: 127.0.0.1:0{PORT}\r\n", "another computer's address": f"Host: 192.168.1.9:{PORT}\r\n", "127.0.0.2": f"Host: 127.0.0.2:{PORT}\r\n",
        "twice, the first is right": HOST + "Host: evil.example\r\n", "twice, the second is right": "Host: evil.example\r\n" + HOST, "spaces": f"Host:   127.0.0.1:{PORT}  \r\n", "a tab": f"Host:\t127.0.0.1:{PORT}\t\r\n",
        "a space before the colon": f"Host : 127.0.0.1:{PORT}\r\n", "on two lines": f"Host:\r\n 127.0.0.1:{PORT}\r\n", "split in the middle": f"Host: 127.0.0.1:\r\n {PORT}\r\n", "a dot after the name": f"Host: localhost.:{PORT}\r\n",
        "ipv6": f"Host: [::1]:{PORT}\r\n", "with a user": f"Host: a@127.0.0.1:{PORT}\r\n", "a name before it": f"Host: evil.example:127.0.0.1:{PORT}\r\n", "line feeds alone": f"Host: 127.0.0.1:{PORT}\n",
        "after a line without a colon": "nonsense\r\n" + HOST, "a line that begins with a colon": ": x\r\n" + HOST, "first a line that begins with a space": " x\r\n" + HOST, "letters beyond ASCII": f"Host: 127.0.0.1:{PORT}\xe9\r\n",
    }.items():
        yield case(f"Host, {name}", got("/view", headers))
        yield case(f"Host, {name}, with an address of the home network", got("/view", headers), also="192.168.1.9", here=False)
    for name, headers in {
        "own": OWN, "localhost": f"Host: localhost:{PORT}\r\nOrigin: http://localhost:{PORT}\r\n", "in capitals": f"Host: LOCALHOST:{PORT}\r\norigin: http://localhost:{PORT}\r\n", "none": HOST, "empty": HOST + "Origin:\r\n",
        "null": HOST + "Origin: null\r\n", "https": HOST + f"Origin: https://127.0.0.1:{PORT}\r\n", "HTTP": HOST + f"Origin: HTTP://127.0.0.1:{PORT}\r\n", "another name of this computer": HOST + f"Origin: http://localhost:{PORT}\r\n",
        "another site": HOST + "Origin: http://evil.example\r\n", "both another site": f"Host: evil.example:{PORT}\r\nOrigin: http://evil.example:{PORT}\r\n", "another port": HOST + "Origin: http://127.0.0.1:8771\r\n",
        "a stroke after it": HOST + f"Origin: http://127.0.0.1:{PORT}/\r\n", "twice, the first is right": OWN + "Origin: http://evil.example\r\n", "twice, the second is right": HOST + f"Origin: http://evil.example\r\nOrigin: http://127.0.0.1:{PORT}\r\n",
        "from the home network": f"Host: 192.168.1.9:{PORT}\r\nOrigin: http://192.168.1.9:{PORT}\r\n",
    }.items():
        yield case(f"Origin, {name}", sent('{"type":"x"}', headers))
        yield case(f"Origin, {name}, from the home network", sent('{"type":"x"}', headers), also="192.168.1.9", here=False, controls=True)
    bodies = ['{"type":"refuse"}', '{"type":"break"}', "[]", "null", "1", '"x"', "[1", "", " ", '{"a":1}x', "NaN", "[Infinity, -Infinity, 1e999]", '"\\ud83d"', '{"a":1,"a":2}', '{"type":"control","do":"capture"}', '{"type":["control"]}',
              '["control"]', "1" * 5000, "\ufeff[]", '"\u00e9"', '"\ud83d"', "[" * 200 + "]" * 200, "[" + "1," * 4000 + "1]", " " * 9998 + "[]", " " * 9999 + "[]"]
    for body in bodies:
        yield case(f"a body {body[:30]!r}", sent(body))
        if len(body) < 100:
            yield case(f"a body {body[:30]!r}, with controls", sent(body), controls=True)
            yield case(f"a body {body[:30]!r}, with controls and from the home network", sent(body, f"Host: 192.168.1.9:{PORT}\r\nOrigin: http://192.168.1.9:{PORT}\r\n"), controls=True, here=False, also="192.168.1.9")
    for length in ["", " ", "2 ", "+2", "-2", "02", "00002", "000002", "0000000000000002", "010000", "0", "1", "3", "10000", "10001", "99999", "100000", "2.0", "0x2", "\xb2", "1_0", "2, 2", "9" * 5000]:
        yield case(f"a length {length[:20]!r}", sent("[]", length=length))
    yield case("no length", f"POST /send HTTP/1.1\r\n{OWN}\r\n[]")
    yield case("two lengths", f"POST /send HTTP/1.1\r\n{OWN}Content-Length: 2\r\nContent-Length: 10001\r\n\r\n[]")
    yield case("a message at another path", sent("[]", path="/view"))
    for controls in (False, True):
        for here in (False, True):
            yield case(f"the view, {'with' if controls else 'without'} controls, {'here' if here else 'elsewhere'}", got("/view"), controls=controls, here=here)
    yield case("a view that is no object, with controls", got("/view"), controls=True, view={"x": {"controls": 1}, "controls": 2})
    for site in ["same-origin", "none", "same-site", "cross-site", "", "None", " none ", "SAME-ORIGIN"]:
        yield case(f"an icon for {site!r}", got("/item-icons/5-0123abcd.png", HOST + f"Sec-Fetch-Site: {site}\r\n"), icons=ICONS)
    for name, made in {
        "none": None, "no JSON": "{", "a list": "[]", "no outputs": "{}", "outputs in a list": '{"outputs":["index.html"]}', "a number": '{"outputs":{"index.html":1}}', "without index.html": '{"outputs":{"a":"b"}}',
        "nothing": "", "null": "null", "with more": '{"x":1,"outputs":{"index.html":""}}', "not UTF-8": '{"outputs":{"index.html":"\xff"}}', "half a letter": '{"outputs":{"index.html":"\\ud83d"}}', "in a list": '[{"index.html":""}]',
        "a mark before it": '\xef\xbb\xbf{"outputs":{"index.html":""}}', "spaces before it": ' \n{"outputs":{"index.html":""}}',
    }.items():
        for path in ("/", "/index.html", "/other"):
            yield case(f"the build's list, {name}: {path}", got(path), files={"app/index.html": "x"} | ({} if made is None else {"app/built-from.json": made}))
    many = "X: y\r\n"
    for name, request in {
        "nothing": "", "an empty line": "\r\n\r\n", "spaces": "   \r\n\r\n", "one word": "GET\r\n\r\n", "HTTP/0.9": "GET /view\r\n", "HTTP/0.9 with headers": f"GET /view\r\n{HOST}\r\n", "HTTP/0.9 for the start": "GET /\r\n", "POST in HTTP/0.9": "POST /view\r\n\r\n",
        "four words": f"GET /view x HTTP/1.1\r\n{HOST}\r\n", "tabs between": f"GET\t/view\tHTTP/1.1\r\n{HOST}\r\n", "many spaces": f"  GET   /view   HTTP/1.1  \r\n{HOST}\r\n", "a letter between that counts as space": f"GET\xa0/view\x85HTTP/1.1\r\n{HOST}\r\n",
        "no line end": "GET /view HTTP/1.1", "no end of the headers": f"GET /view HTTP/1.1\r\n{HOST}", "HEAD": f"HEAD /view HTTP/1.1\r\n{HOST}\r\n", "PUT": f"PUT /view HTTP/1.1\r\n{HOST}\r\n", "OPTIONS": f"OPTIONS /send HTTP/1.1\r\n{OWN}\r\n",
        "get": f"get /view HTTP/1.1\r\n{HOST}\r\n", "a method with a stroke": f"a/b /view HTTP/1.1\r\n{HOST}\r\n",
        **{f"version {v}": got("/view", version=f" {v}") for v in ["HTTP/1.0", "HTTP/1.1", "HTTP/1.2", "HTTP/1.9999999999", "HTTP/1.99999999999", "HTTP/0.9", "HTTP/2.0", "HTTP/2", "HTTP/3.0", "HTTP/1", "HTTP/1.1.1", "HTTP/x.y", "HTTP/1.x", "HTTP/ 1.1",
                                                                "http/1.1", "HTTPS/1.1", "HTTP/01.01", "HTTP/+1.1", "HTTP/1.\xb2", "HTTP/-1.1", "HTTP/.1", "HTTP/1.", "HTTP/00000000002.0", "HTTP/10.0"]},
        **{f"{n} headers": f"GET /view HTTP/1.1\r\n{HOST}{many * n}\r\n" for n in (97, 98, 99, 100, 101)},
        **{f"a first line of {n} bytes": f"GET /{'a' * (n - 16)} HTTP/1.1\r\n{HOST}\r\n" for n in (65535, 65536, 65537, 65538)},
        **{f"a header of {n} bytes": f"GET /view HTTP/1.1\r\n{HOST}X: {'a' * (n - 5)}\r\n\r\n" for n in (65535, 65536, 65537, 65538)},
        "a carriage return alone": f"GET /view HTTP/1.1\r{HOST}\r\n\r\n", "a carriage return in a header": f"GET /view HTTP/1.1\r\nX: a\r{HOST}\r\n", "a null": f"GET /view\0 HTTP/1.1\r\n{HOST}\r\n",
        "other signs that end a line": f"GET /view HTTP/1.1\r\nX: a\x0b{HOST}\r\n", "a letter that ends a line elsewhere": f"GET /view HTTP/1.1\r\nX: a\x85{HOST}\r\n",
        "a bad header before the right ones": f"GET /view HTTP/1.1\r\nbad line\r\n{HOST}\r\n", "a header with a space in its name": f"GET /view HTTP/1.1\r\nbad name: x\r\n{HOST}\r\n", "From": f"GET /view HTTP/1.1\r\nFrom x\r\n{HOST}\r\n",
        "From in between": f"GET /view HTTP/1.1\r\nX: y\r\nFrom x\r\n{HOST}\r\n", "expects": f"POST /send HTTP/1.1\r\n{OWN}Expect: 100-continue\r\nContent-Length: 2\r\n\r\n[]", "keeps alive": got("/view", HOST + "Connection: keep-alive\r\n") * 2,
        "a request in the body": sent("[]") + got("/view"), "in pieces": f"POST /send HTTP/1.1\r\n{OWN}Transfer-Encoding: chunked\r\n\r\n2\r\n[]\r\n0\r\n\r\n",
    }.items():
        yield case(f"a request, {name}", request)


def random_pages(chance: random.Random) -> Iterator[Case]:
    pieces = ["GET", "POST", " ", "/view", "/send", "HTTP/1.1", "HTTP/1.0", "\r\n", "\n", "\r", "Host", ":", f"127.0.0.1:{PORT}", "localhost", "Origin", f"http://127.0.0.1:{PORT}", "Content-Length", "2", "[]", "\t", "x", "\xa0", "\x0b", "\x85", "\x1c", "-", "From "]
    while True:
        base = chance.choice([got("/view"), sent("[]"), got("/plugins/a%20b"), got("/item-icons/5-0123abcd.png")])
        for _ in range(chance.randrange(1, 4)):
            at = chance.randrange(len(base) + 1)
            base = base[:at] + chance.choice(pieces) + base[at + chance.choice([0, 0, 1, 3]):]
        yield "page", "random", {"request": base, "files": {}, "view": {}, "pages": {}, "icons": {}, "controls": False}


def names(host: str | None, origin: str | None, port: int, also: str | None) -> Any:
    others = () if also is None else (also,)
    return {"host": quiet_server.own_host(host, port, others), "post": quiet_server.own_post(host, origin, port, others)}


def names_cases() -> Iterator[Case]:
    for host in [None, "", ":", ":8770", "127.0.0.1:8770", "LOCALHOST:8770", "192.168.1.9:8770", "127.0.0.1:8770 ", " 127.0.0.1:8770", "127.0.0.1:08770", "127.0.0.1:\u0668770", "127.1:8770", "localhost:8770:8770", "a:127.0.0.1:8770", "\u212aocalhost:8770"]:
        for origin in [None, "", "http://", f"http://{host}", f"http://{(host or '').upper()}", f"https://{host}", f"http://http://{host}", f"http://{host}/"]:
            for also in (None, "192.168.1.9"):
                yield "names", f"{host!r}, {origin!r}", {"host": host, "origin": origin, "port": PORT, "also": also}


def network(given: list[str], share: str | None) -> Any:
    try:
        found = quiet_server.network_list(given, "leafpeek run", share)
    except ValueError as error:
        return {"error": str(error)}
    return {"listed": list(found), "who": list(quiet_server.who(found))}


ADDRESSES = ["10.0.0.0", "10.255.255.255", "9.255.255.255", "11.0.0.0", "172.15.255.255", "172.16.0.0", "172.31.255.255", "172.32.0.0", "192.167.255.255", "192.168.0.0", "192.168.255.255", "192.169.0.0", "169.253.255.255", "169.254.0.0",
             "169.254.255.255", "169.255.0.0", "100.64.0.1", "127.0.0.1", "127.255.255.255", "128.0.0.0", "0.0.0.0", "255.255.255.255", "192.168.1", "192.168.01.5", "192.168.1.5 ", " 192.168.1.5", "192.168.1.5\n", "192.168.1.256", "192.168.1.5.6",
             "192.168.1.05", "192.168.1.0", "0xc0.168.1.5", "192.168.1.5/32", "::1", "::ffff:192.168.1.5", "localhost", "", "\u066192.168.1.5", "192.168..5", "192.168.1.", "+192.168.1.5", "3232235777"]


def address(text: str) -> Any:
    return {"home": quiet_server.home_address(text), "here": quiet_server.this_computer(text)}


def network_cases() -> Iterator[Case]:
    for text in ADDRESSES:
        yield "address", repr(text), {"text": text}
        yield "network", f"{text!r} alone", {"given": [text], "share": None}
        yield "network", f"{text!r} shared", {"given": [], "share": f"{text}:8790"}
    for given, share in [([], None), (["192.168.1.5", "10.0.0.1", "192.168.1.5"], None), (["192.168.1.5", "nonsense"], None), (["192.168.1.5"], "192.168.1.5:8790"), (["10.0.0.1"], "192.168.1.5:8790"), ([], "192.168.1.5"), ([], "192.168.1.5:"),
                         ([], ":8790"), ([], ""), ([], "LocalHost:1"), (["10.0.0.1"], "localhost:1"), ([], "a:b:1"), ([], "[::1]:1"), (["8.8.8.8"], "192.168.1.5:1")]:
        yield "network", f"{given}, {share!r}", {"given": given, "share": share}


# ------------------------------------------------------------------------------------------------------------- the overlay's connection


PAGE = "https://example.org"
LINK_PORT = 8773
SAMPLE = "dGhlIHNhbXBsZSBub25jZQ=="


def link_request(sent: str, address: str, port: int) -> Any:
    """What becomes of these bytes: "more" has to come, it ends "silent", or the answer's number, with the answer to the key. The package has four numbers for a request that comes from the
    page and is none for such a connection; Rust has 400 for all of them."""
    protocol = ServerProtocol(origins=[address])
    protocol.receive_data(sent.encode("latin-1"))
    requests = protocol.events_received()
    if not requests:
        return {"became": "silent" if protocol.handshake_exc is not None or protocol.close_expected() else "more"}
    link = SimpleNamespace(port=port, address=address, _say=lambda text: None)
    answer = page_link.PageLink._request(link, SimpleNamespace(respond=protocol.reject), requests[0]) or protocol.accept(requests[0])
    if answer.status_code == 101:
        return {"became": 101, "accept": answer.headers["Sec-WebSocket-Accept"], "length": sent.index("\r\n\r\n") + 4}
    return {"became": 403 if answer.status_code == 403 else 400}


def asks(first: str = "GET / HTTP/1.1", more: str = "", **changed: Any) -> str:
    headers = {"Host": f"127.0.0.1:{LINK_PORT}", "Origin": PAGE, "Connection": "Upgrade", "Upgrade": "websocket", "Sec-WebSocket-Version": "13", "Sec-WebSocket-Key": SAMPLE}
    headers |= {name.replace("_", "-"): value for name, value in changed.items()}
    return first + "\r\n" + "".join(f"{name}: {value}\r\n" for name, value in headers.items() if value is not None) + more + "\r\n"


def link_cases() -> Iterator[Case]:
    def case(name: str, sent: str, address: str = PAGE) -> Case:
        return "link request", name, {"sent": sent, "address": address, "port": LINK_PORT}

    usual = asks()
    yield case("the page's", usual)
    yield case("with more behind it", usual + "more")
    for at in [0, 1, 10, len(usual) - 2, len(usual) - 1]:
        yield case(f"its first {at} bytes", usual[:at])
    for host in [f"localhost:{LINK_PORT}", "127.0.0.1", "127.0.0.1:8774", f"evil.example:{LINK_PORT}", f"127.0.0.1:0{LINK_PORT}", f"127.0.0.1:{LINK_PORT} ", f" \t127.0.0.1:{LINK_PORT}", f"127.0.0.1:{LINK_PORT}, x", "", None]:
        yield case(f"Host {host!r}", asks(Host=host))
    for origin in ["https://example.org/", "https://EXAMPLE.org", "http://example.org", "https://example.org:443", "https://evil.example", "https://example.org.evil.example", "null", "", None, f"{PAGE}, https://evil.example", f"{PAGE}\t", f"{PAGE}\xa0"]:
        yield case(f"Origin {origin!r}", asks(Origin=origin))
    yield case("two origins", asks(more=f"Origin: {PAGE}\r\n"))
    yield case("two origins, one of another site", asks(more="Origin: https://evil.example\r\n"))
    yield case("two origins in other letters", asks(more="ORIGIN: https://evil.example\r\n"))
    yield case("two hosts", asks(more=f"host: 127.0.0.1:{LINK_PORT}\r\n"))
    yield case("names in other letters", asks().replace("Origin", "oRIGIN").replace("Host", "HOST").replace("Upgrade:", "UPGRADE:"))
    for first in ["GET /x HTTP/1.1", "GET /? HTTP/1.1", "GET // HTTP/1.1", "GET  HTTP/1.1", "GET / HTTP/1.0", "GET / HTTP/2", "GET / http/1.1", "GET / HTTP/1.1 ", "GET /", "POST / HTTP/1.1", "get / HTTP/1.1", "HEAD / HTTP/1.1", "GET  / HTTP/1.1", " GET / HTTP/1.1", "",
                  "GET /\xe9 HTTP/1.1", "G\xc9T / HTTP/1.1", "GET\t/\tHTTP/1.1", "GET / HTTP/1.1\x00", f"GET http://127.0.0.1:{LINK_PORT}/ HTTP/1.1"]:
        yield case(f"first line {first!r}", asks(first))
    for name, values in {
        "Connection": ["upgrade", "keep-alive, Upgrade", "keep-alive", "Upgrade, Upgrade", ",Upgrade", "Upgrade,,", "", None, "Up grade", "Upgrade;x"], "Upgrade": ["WebSocket", "websocket, h2c", "h2c", "websocket/13", "", None, "websocket,", "websocket, websocket"],
        "Sec-WebSocket-Version": ["12", "13, 12", "013", "", None, " 13 "],
        "Sec-WebSocket-Key": ["", None, "x", SAMPLE[:-1], SAMPLE + "=", "dGhlIHNhbXBsZSBub25jZ===", "dGhlIHNhbXBsZSBub25j", "dGhlIHNhbXBsZSBub25jZR==", "dGhlIHNhbXBsZSBub25j!Q==", "dGhl/HNhbXBsZ+Bub25jZQ==", "dGhlIHNhbXBsZSBub25jdGhlZQ==", "dGhlZQ==", "dGhlIHNhbXBsZSBub25j_Q==", "AAAAAAAAAAAAAAAAAAAAAA=="],
        "Content-Length": ["0", "1", "00", "x", ""], "Transfer-Encoding": ["chunked", "identity", ""], "Sec-WebSocket-Protocol": ["x", "", "a b", "x, a/b", "x,, y", "\xe9"], "Sec-WebSocket-Extensions": ["permessage-deflate; client_max_window_bits"], "X": ["a\x00b", "a\x7fb", "a\tb", "\xe9", "a\rb", "a\x0bb"],
    }.items():
        for value in values:
            yield case(f"{name} {value!r}", asks(**{name.replace("-", "_"): value}))
    for name in ["Connection", "Upgrade", "Sec-WebSocket-Version", "Sec-WebSocket-Key", "Content-Length"]:
        yield case(f"{name} twice", asks(more=f"{name}: {dict(Connection='x', Upgrade='websocket').get(name, '13' if name.endswith('n') else '0' if name.endswith('h') else SAMPLE)}\r\n"))
    for extra in ["bad line\r\n", ": x\r\n", "a b: x\r\n", "X : y\r\n", " folded\r\n", "X\xe9: y\r\n", "X:y\r\n", "X:\r\n", "(X): y\r\n", "X: y\n", "\n"]:
        yield case(f"a line {extra!r}", asks(more=extra))
    yield case("a wrong first line, and the headers not at their end", "GET / HTTP/1.x\r\nHost: x\r\n")
    yield case("a wrong header, and the headers not at their end", usual[:-2].replace("Upgrade: w", "Upgrade w"))
    yield case("a body told of, and the headers not at their end", asks(Content_Length="5")[:-2])
    yield case("line feeds alone", usual.replace("\r\n", "\n"))
    yield case("an empty line first", "\r\n" + usual)
    for count in (121, 122, 123, 124):
        yield case(f"{6 + count} headers", asks(more="X: y\r\n" * count))
    for length in (8190, 8191, 8192, 8193, 8194):
        yield case(f"a line of {length} bytes", asks(more="X: " + "a" * (length - 5) + "\r\n"))
        yield case(f"a line of {length} bytes without its end", asks()[:-2] + "X: " + "a" * (length - 3))
        yield case(f"a first line of {length} bytes", asks("GET /" + "a" * (length - 16) + " HTTP/1.1"))
    yield case("another page", asks(Origin="http://localhost:3000"), "http://localhost:3000")
    yield case("a TLS greeting", "\x16\x03\x01\x02\x00\x01\x00\x01\xfc\x03\x03")


def random_links(chance: random.Random) -> Iterator[Case]:
    pieces = ["\r\n", "\n", "\r", ":", " ", "\t", ",", "Origin: https://example.org\r\n", "Host", "Upgrade", "websocket", "13", "=", "\x00", "\xe9", "GET", "/", "x", "HTTP/1.1", "Content-Length: 0\r\n", "A"]
    while True:
        base = asks()
        for _ in range(chance.randrange(1, 4)):
            at = chance.randrange(len(base) + 1)
            base = base[:at] + chance.choice(pieces) + base[at + chance.choice([0, 0, 1, 2, 5]):]
        yield "link request", "random", {"sent": base, "address": PAGE, "port": LINK_PORT}


def page_address(given: str) -> Any:
    try:
        return page_link.page_address(given)
    except ValueError as error:
        return {"error": str(error)}


def address_cases() -> Iterator[Case]:
    for given in ["https://example.org", "https://example.org/", "https://example.org/a?b#c", "https://example.org?x", "https://example.org#/overlay/x", "HTTPS://EXAMPLE.ORG", "https://example.org:443", "https://example.org:8443/x", "https://example.org:", "https://example.org:0",
                  "https://example.org:65535", "https://example.org:65536", "https://example.org:00443", "https://example.org:+443", "https://example.org:-1", "https://example.org:4 43", "https://example.org:x", "https://a:b:443", "http://example.org", "http://localhost",
                  "http://localhost:3000", "http://localhost:80", "http://127.0.0.1", "http://127.0.0.1:443", "https://localhost:80", "http://127.0.0.2", "http://localhost.", "http://LOCALHOST:3000/x", "https://example.org.", "https://example.org..", "https://.example.org",
                  "https://-a.org", "https://a-.org", "https://a.org-", "https://a", "https://a.", "https://", "https:///x", "https:example.org", "https:/example.org", "//example.org", "example.org", "", " https://example.org", "https://example.org ", "https://exa mple.org",
                  "https://example.org\n", "\thttps://example.org", "https://example.org/\u00e9", "https://ex\u00e4mple.org", "https://user@example.org", "https://user:x@example.org", "https://example.org/@", "https://example.org\\@evil.example", "https://[::1]", "https://[::1]:80",
                  "https://[", "https://a]b", "https://a_b.org", "https://a%2eorg", "https://xn--bcher-kva.example", "ftp://example.org", "wss://example.org", "https://https://example.org", "https://example.org:443:443", "https://1.2.3.4", "file:///etc/hosts", "https://a..b",
                  "https://a;b", "https://a/b:c", "https://a?b:c", "javascript:https://a", "https://a\x7f", "https://a:\u0664", "h\u017fttps://a", "https://EX.ORG:08443"]:
        yield "page address", repr(given), {"given": given}


def random_addresses(chance: random.Random) -> Iterator[Case]:
    pieces = ["https", "http", "HTTPS", ":", "//", "/", "?", "#", "@", ".", "-", "localhost", "127.0.0.1", "example.org", "a", "Z", "443", "80", "0", "65536", "[", "]", "%", "\\", "_", "é", " ", "\t"]
    while True:
        yield "page address", "random", {"given": chance.choice(["", "https://", "http://localhost", "https://a.b"]) + "".join(chance.choices(pieces, k=chance.randrange(1, 6)))}


def proofs(secret: str, address: str, port: int, n: str, m: str) -> Any:
    raw = base64.urlsafe_b64decode(secret + "=")
    made = {word: page_link.proof(raw, word, address, port, n, m) for word in ("overlay", "page", "key")}
    code = page_link.Code(0.0)
    code.secret = raw
    return {**made, "written": page_link.written(raw), "address": code.address(address)}


def written(given: Any) -> Any:
    return page_link.is_written(given)


def proof_cases() -> Iterator[Case]:
    for number, one in enumerate(json.loads((ROOT / "tests/overlay_link/examples.json").read_text(encoding="utf-8"))["examples"]):
        yield "proofs", f"tests/overlay_link/examples.json, {number}", {name: one[name] for name in ("secret", "address", "port", "n", "m")}
    yield from random_proofs(random.Random(3), 6)
    good = page_link.written(bytes(range(32)))
    for given in [good, good[:-1], good + "A", good + "=", good + "\n", "+" + good[1:], "/" + good[1:], " " + good[1:], "\u00e9" + good[1:], "\u0661" + good[1:], "-_" + good[2:], "", "A" * 43, "_" * 43, "B" * 43]:
        yield "written", repr(given), {"given": given}


def random_proofs(chance: random.Random, count: int = -1) -> Iterator[Case]:
    while count:
        count -= 1
        secret, n, m = (page_link.written(chance.randbytes(32)) for _ in range(3))
        yield "proofs", "random", {"secret": secret, "address": chance.choice([PAGE, "http://localhost:3000", "https://" + "a" * chance.randrange(1, 300) + ".org"]), "port": chance.randrange(1, 65536), "n": n, "m": m}


class _Connection:
    """In place of a page's: gives what it was made with, and keeps what is sent."""

    def __init__(self, *given: Any) -> None:
        self.given, self.sent = list(given), []

    def recv(self) -> Any:
        return self.given.pop(0)

    def send(self, text: str) -> None:
        self.sent.append(json.loads(text))


def _proving(connection: _Connection) -> tuple[list[Any], list[Any]]:
    """Runs the greetings: what came to the comparison of the proofs, and what then joined."""
    compared: list[Any] = []
    joined: list[Any] = []
    link = SimpleNamespace(address=PAGE, port=LINK_PORT, _secret=lambda by: b"s" * 32, _say=lambda text: None, _join=lambda connection, by, secret, number, key: joined.append([by, number]))
    link._message = lambda connection: page_link.PageLink._message(link, connection)

    def same(one: bytes, other: bytes) -> bool:
        compared.append(one.decode("ascii"))
        return True

    with mock.patch.object(page_link.hmac, "compare_digest", same):
        page_link.PageLink._proved(link, connection)
    return compared, joined


GOOD = page_link.written(b"n" * 32)


def message(text: str) -> Any:
    """What a page's text is worth as any message, as the greeting, and as the answer to the overlay's."""
    link = SimpleNamespace()
    found = page_link.PageLink._message(link, _Connection(text))
    greeted = _Connection(text, json.dumps({"type": "proof", "proof": GOOD}))
    _, joined = _proving(greeted)
    compared, _ = _proving(_Connection(json.dumps({"type": "hello", "link": 1, "by": "key", "n": GOOD}), text))
    hello = None
    if joined:
        [[by, number]] = joined
        hello = {"by": by, "n": found["n"], "link": (number > page_link.LINK) - (number < page_link.LINK)}
    return {"message": None if found is None else json.dumps(found), "hello": hello, "proof": compared[0] if compared else None, "fits": None if found is None else page_link.fits(found)}


def message_cases() -> Iterator[Case]:
    hello, proof = {"type": "hello", "link": 1, "by": "key", "n": GOOD}, {"type": "proof", "proof": GOOD}
    view = {"picture": [1920, 1080], "scale": 2, "plugins": []}
    objects = [hello, proof, view, *({**hello, "link": link} for link in (0, 2, -1, 1.0, True, "1", None, 10**30, -10**30)), *({**hello, "by": by} for by in ("code", "Key", "", None, 1, ["key"])),
               *({**hello, "n": n} for n in (GOOD[:-1], GOOD + "\n", None, 1, "", GOOD[:-1] + "=", GOOD[:-1] + "\u00e9")), {**hello, "type": "Hello"}, {**hello, "type": None}, {**hello, "more": [1]}, *({key: value for key, value in hello.items() if key != gone} for gone in hello),
               {**proof, "proof": GOOD[:-1]}, {**proof, "proof": None}, {**proof, "proof": GOOD + "="}, {**proof, "type": "hello"}, {"proof": GOOD}, {}, {**proof, "x": "\ud83d"},
               *({**view, "picture": picture} for picture in (None, [], [1], [1, 1], [1, 1, 1], [0, 1], [0.999, 5], [16384, 16384], [16384.5, 1], [16385, 1], [True, 1], ["1", 1], "11", {"0": 1, "1": 1}, 1, [1.5, 2.5], [None, 1], [-1, 5], [10**30, 1])),
               *({**view, "scale": scale} for scale in (0.25, 0.2499, 16, 16.0, 16.01, 1, None, "1", True, 0, -1, [1], 10**400)), *({**view, "plugins": plugins} for plugins in (None, {}, "x", [1] * 200, [1] * 201, 0)),
               *({key: value for key, value in view.items() if key != gone} for gone in view)]
    for one in objects:
        yield "message", json.dumps(one)[:100], {"text": json.dumps(one)}
    for coding in ("utf-16-le", "utf-16-be", "utf-32-le", "utf-32-be"):  # a text, whose letters are the bytes of one written so: Python's `json` guesses only for bytes
        yield "message", coding, {"text": json.dumps(hello).encode(coding).decode("latin-1")}
    for text in ["", "null", "[]", "1", '"x"', "{", "{}x", "{} ", '{"scale":NaN}', '{"a":Infinity}', '{"a":-Infinity}', '{"a":1e999}', '{"a":-1e999}', '{"a":1e308}', '{"a":1e-999}', '{"a":"\\ud83d"}', '{"a":1,"a":2}', "{'a':1}", '{"a":' + "1" * 4301 + "}", '\ufeff{}', "\u00a0{}",
                 '{"a":"\u00e9\U0001f341"}', '{"a":"\n"}', '{"a":' + "[" * 50 + "]" * 50 + "}"]:
        yield "message", text[:100], {"text": text}


# ------------------------------------------------------------------------------------------------------------- the items' icons


def picture(file: str) -> Any:
    """A picture's check: its pixels (blue, green, red, opacity) by their checksum, or why it is not used."""
    try:
        made = item_icons.written_again(file.encode("latin-1"))
    except item_icons.BadPicture as error:
        return {"error": str(error)}
    pixels = item_icons.decoded(made)
    return {"height": pixels.shape[0], "width": pixels.shape[1], "pixels": hashlib.sha256(pixels.tobytes()).hexdigest()}


def block(kind: bytes, content: bytes) -> bytes:
    return len(content).to_bytes(4, "big") + kind + content + zlib.crc32(kind + content).to_bytes(4, "big")


def built(rows: bytes, across: int = 2, down: int = 2, depth: int = 8, colour: int = 6, ways: bytes = b"\0\0\0", before: bytes = b"", after: bytes = b"", packed: bytes | None = None) -> bytes:
    head = across.to_bytes(4, "big") + down.to_bytes(4, "big") + bytes([depth, colour]) + ways
    return item_icons.SIGNATURE + block(b"IHDR", head) + before + block(b"IDAT", zlib.compress(rows) if packed is None else packed) + after + block(b"IEND", b"")


ROWS = (b"\0" + b"\x10\x20\x30\xff" * 2) * 2  # 2 x 2 pixels of one colour


def drawn(across: int = 6, down: int = 5, kind: type = np.uint8) -> bytes:
    pixels = np.full((down, across, 4), (7, 40, 200, 255), kind)
    pixels[:, 0] = 0
    pixels[:, 1:2, 3] = 128
    return cv2.imencode(".png", pixels)[1].tobytes()


def noise(chance: random.Random, across: int, down: int, channels: int) -> bytes:
    """Pixels of all kinds, with another filter for each row."""
    rows = b"".join(bytes([chance.randrange(5)]) + bytes(chance.choice((0, 0, 255, chance.randrange(256))) for _ in range(across * channels)) for _ in range(down))
    clear = block(b"tRNS", b"".join(bytes([chance.choice((0, 0, 1)), value]) for value in rows[1:4])) if channels == 3 and chance.random() < 0.7 else b""
    return built(rows, across, down, colour={3: 2, 4: 6}[channels], before=clear, packed=zlib.compress(rows, chance.choice((0, 1, 6, 9))))


def picture_cases() -> Iterator[Case]:
    good, plain = drawn(), (b"\0" + b"\x10\x20\x30" + b"\x40\x50\x60") * 2
    middle = good.index(b"IDAT") + 8
    packed = zlib.compress(ROWS)
    cases = {
        "good": good, "with other blocks": built(ROWS, before=block(b"tEXt", b"a\0b") + block(b"iCCP", b"x") + block(b"acTL", b"x"), after=block(b"tIME", b"x")), "no colour where nothing is seen": built((b"\0\1\2\3\0\x10\x20\x30\x80") * 2),
        "without opacity": built(plain, colour=2), "a see-through colour": built(plain, colour=2, before=block(b"tRNS", b"\0\x40\0\x50\0\x60")), "a see-through colour behind the pixels": built(plain, colour=2, after=block(b"tRNS", b"\0\x40\0\x50\0\x60")),
        "two see-through colours": built(plain, colour=2, before=block(b"tRNS", b"\0\x40\0\x50\0\x60") + block(b"tRNS", b"\0\x10\0\x20\0\x30")), "a see-through colour above 255": built(plain, colour=2, before=block(b"tRNS", b"\1\x40\0\x50\0\x60")),
        "a see-through colour that is too short": built(plain, colour=2, before=block(b"tRNS", b"\0\x40\0\x50\0")), "a see-through colour beside opacity": built(ROWS, before=block(b"tRNS", b"\0\x10\0\x20\0\x30")),
        "a see-through colour that is too long": built(plain, colour=2, before=block(b"tRNS", b"\0\x40\0\x50\0\x60\0")), "a head that is not the first": item_icons.SIGNATURE + block(b"tEXt", b"\0\0\0\2\0\0\0\2\x08\6\0\0\0") + built(ROWS)[8:],
        "a palette that is not needed": built(ROWS, before=block(b"PLTE", b"\1\2\3")), "a palette of a wrong length": built(plain, colour=2, before=block(b"PLTE", b"\1\2")),
        "empty": b"", "text": b"<html>no picture</html>", "the first bytes": item_icons.SIGNATURE, "cut": good[:-20], "without its last block": good[:-12], "one byte short": good[:-1], "one byte wrong": good[:middle] + bytes([good[middle] ^ 1]) + good[middle + 1:],
        "a wrong check sum": good[:-1] + b"x", "something behind it": good + b"x", "two pictures": good + good, "129 wide": drawn(129), "129 high": drawn(6, 129), "128 each way": drawn(128, 128), "1 by 1": drawn(1, 1), "no width": built(b"", across=0), "no height": built(b"", down=0),
        "far too wide": built(ROWS, across=2**31), "4 bits": built(ROWS, depth=4), "16 bits": drawn(kind=np.uint16), "grey": built(b"\0\1\2" * 2, colour=0), "a palette": built(b"\0\0\0" * 2, colour=3, before=block(b"PLTE", b"\1\2\3")), "grey and opacity": built(b"\0\1\2\3\4" * 2, colour=4),
        "interlaced": built(ROWS, ways=b"\0\0\1"), "packed in another way": built(ROWS, ways=b"\1\0\0"), "filtered in another way": built(ROWS, ways=b"\0\1\0"), "a head that is too short": item_icons.SIGNATURE + block(b"IHDR", b"x" * 12) + block(b"IEND", b""),
        "no head": item_icons.SIGNATURE + block(b"IDAT", packed) + block(b"IEND", b""), "only an end": item_icons.SIGNATURE + block(b"IEND", b""), "an end that holds something": built(ROWS)[:-12] + block(b"IEND", b"x"), "two heads": built(ROWS, before=block(b"IHDR", b"\0" * 13)),
        "no pixels": item_icons.SIGNATURE + built(ROWS)[8:33] + block(b"IEND", b""), "pixels in two blocks": built(ROWS, packed=packed[:5], after=block(b"IDAT", packed[5:])), "pixels in two blocks that are apart": built(ROWS, packed=packed[:5], after=block(b"tEXt", b"x") + block(b"IDAT", packed[5:])),
        "an empty block of pixels": built(ROWS, before=block(b"IDAT", b"")), "an unknown block that is needed": built(ROWS, before=block(b"NEED", b"")), "an unknown block that is not": built(ROWS, before=block(b"nEED", b"")),
        "a row less": built(ROWS[:9]), "a row more": built(ROWS + ROWS[:9]), "a byte less": built(ROWS[:-1]), "a byte more": built(ROWS + b"\0"), "filter 4": built(b"\4" + ROWS[1:]), "filter 5": built(b"\5" + ROWS[1:]), "filter 5 in the second row": built(ROWS[:9] + b"\5" + ROWS[10:]),
        "not packed": built(ROWS, packed=b"nothing packed"), "nothing packed": built(ROWS, packed=b""), "packed data cut": built(ROWS, packed=packed[:-3]), "without its checksum": built(ROWS, packed=packed[:-4]), "with a wrong checksum": built(ROWS, packed=packed[:-1] + b"x"),
        "with something behind the packed data": built(ROWS, packed=packed + b"x"), "packed without a head": built(ROWS, packed=packed[2:-4]), "packed with a dictionary": built(ROWS, packed=b"\x78\xbb" + b"\0" * 4 + packed[2:]),
        "50 MB": built(b"", packed=zlib.compress(b"\0" * 50_000_000)[:3000]), "one byte below the most": built(ROWS, before=block(b"tEXt", b"x" * (item_icons.MOST - len(built(ROWS)) - 12))), "one byte above the most": built(ROWS, before=block(b"tEXt", b"x" * (item_icons.MOST - len(built(ROWS)) - 11))),
        "a length past the end": item_icons.SIGNATURE + b"\xff\xff\xff\xffIHDR" + b"\0" * 20,
    }
    for name, file in cases.items():
        yield "picture", name, {"file": letters(file)}
    chance = random.Random(5)
    for number in range(24):
        yield "picture", f"noise {number}", {"file": letters(noise(chance, chance.randrange(1, 9), chance.randrange(1, 7), 3 + number % 2))}


def random_pictures(chance: random.Random) -> Iterator[Case]:
    while True:
        file = noise(chance, chance.randrange(1, 12), chance.randrange(1, 9), chance.choice((3, 4)))
        if chance.random() < 0.6:  # something wrong in the packed data, with a right check sum around it
            at = file.index(b"IDAT")
            length = int.from_bytes(file[at - 4:at], "big")
            data = bytearray(file[at + 4:at + 4 + length])
            for _ in range(chance.randrange(1, 3)):
                data[chance.randrange(len(data))] = chance.randrange(256)
            file = file[:at - 4] + block(b"IDAT", bytes(data[:chance.choice((len(data), len(data), chance.randrange(len(data) + 1)))])) + block(b"IEND", b"")
        yield "picture", "random", {"file": letters(file)}


def icon_address(item: int) -> Any:
    return item_icons.ADDRESS.format(item)


def icon_cases() -> Iterator[Case]:
    for item in (0, 5, 2000000, 99999999, 123456789):
        yield "icon address", str(item), {"item": item}


# ------------------------------------------------------------------------------------------------------------- the logs


def stamp(seconds: float, offset: int) -> Any:
    """The time in a log and in a report, on a clock that is `offset` minutes ahead of UTC."""
    zone = timezone(timedelta(minutes=offset))
    when = datetime.fromtimestamp(seconds, zone)
    return {"stamp": f"{when:%Y-%m-%d %H:%M:%S}.{when.microsecond // 1000:03d} {when:%z}", "iso": when.isoformat(timespec="seconds")}


def stamp_cases() -> Iterator[Case]:
    for seconds in [0.0, 0.0004, 0.9995, 0.9999996, 59.999, 951782399.5, 951782400.0, 951868800.0, 1709164800.25, 1735689599.999, 1735689600.0, 978220799.0, 978220800.0, 978307199.0, 1078012800.0, 1583020799.0, 4107455999.0, 4107456000.0, 4133980799.0, 4133980800.0, 13574563199.0, 13574563200.0, 13574649600.0, 13601087999.0, 13601088000.0, 1798383780.123, 4102444800.0, -1.5, -86400.25, 1798383780.0005, 1798383780.9999999]:
        for offset in (0, -300, 60, 330, -570, 840, -720):
            yield "stamp", f"{seconds}, {offset}", {"seconds": seconds, "offset": offset}


def random_stamps(chance: random.Random) -> Iterator[Case]:
    while True:
        yield "stamp", "random", {"seconds": chance.choice((chance.uniform(0, 4e9), round(chance.uniform(0, 4e9), 6), float(chance.randrange(4 * 10**9)))), "offset": 15 * chance.randrange(-48, 57)}


HOME, BEGAN = "/home/player", "1970-01-01 00:00:00.000 +0000"  # every line of a log is of this moment here


class _Hide:
    """In place of leafpeek.host.hide: it writes no `secret`."""

    def start(self, text: str, theirs: bool, longest: int, cut: bool) -> tuple[str, bool]:
        return text[:longest].replace("secret", "theirs" if theirs else "ours"), cut or len(text) > longest

    def __call__(self, text: str, longest: int) -> str:
        return text[:longest].replace("secret", "trace")


def _record(level: str, part: str, text: str, trace: str | None, theirs: bool, cut: bool, seconds: float) -> logging.LogRecord:
    record = logging.LogRecord("leafpeek", getattr(logging, level), str(logs.PACKAGE / (part.replace(".", "/") + ".py")), 0, text, None, None)
    record.theirs, record.cut, record.created, record.exc_text = theirs, cut, seconds, trace
    return record


def log_line(level: str = "INFO", part: str = "host.host", text: str = "", trace: str | None = None, theirs: bool = False, cut: bool = False, plain: bool = False, hide: bool = False, home: str = HOME) -> Any:
    with mock.patch.dict(os.environ, {"HOME": home}), mock.patch.object(logs, "stamp", lambda seconds: BEGAN):
        return short(logs.Lines(plain, _Hide() if hide else None).format(_record(level, part, text, trace, theirs, cut, 0.0)).encode("utf-8"))


def log_line_cases() -> Iterator[Case]:
    texts = ["", "x", "a\nb\r\nc\rd\n", "\n", "\n\n", "a\x0bb\x0cc\x1cd\x1de\x1ef\x85g\u2028h\u2029i\x1fj", f"{HOME}/a", HOME, f"{HOME}s/a", f"{HOME}-x", f"{HOME}.x", f"{HOME}_x {HOME}/b, {HOME}", f"{HOME}{HOME}", f"x{HOME}\u00e9 {HOME}\u00a0", "secret", "%s %d", "\u00e9\U0001f341",
             "a" * 1999, "a" * 2000, "a" * 2001, "\U0001f341" * 2001, "a" * 1999 + "\n" + "b", "a" * 1990 + HOME, "a" * 7999 + "secret", "\r\n" * 4000 + "b", "\n" * 7999 + "b", "a" * 8001, "a" * 1996 + "secret"]
    for text in texts:
        for more in ({}, {"plain": True}, {"hide": True}, {"hide": True, "theirs": True, "plain": True}, {"cut": True, "hide": True}, {"cut": True}, {"trace": f"Traceback\n  {HOME}/x.py secret\nError: {text[:50]}"}, {"trace": "secret\n" + "b" * 40_010, "hide": True}):
            yield "log line", f"{text[:30]!r}, {sorted(more)}", {"text": text, **more}
    for level in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"):
        yield "log line", level, {"text": "x", "level": level, "part": "engine.loop"}
    yield "log line", "a home of one letter", {"text": "/a/b", "home": "/"}
    yield "log line", "a home of two letters", {"text": "/a/b", "home": "/a"}
    yield "log line", "an empty trace", {"text": "x", "trace": ""}


def log_file(kb: int, kept: int, steps: list[list[Any]], files: dict[str, str | None] | None = None, plain: bool = True) -> Any:
    """A log called `logs/core.log` after some steps. ["write", at, text] writes a line at this second of the clock; ["folder", name] puts a folder that is not empty where a file is to go,
    ["free", name] takes it away again; ["close"]. The files that are there in the end, and what was said of failures."""
    said: list[str] = []
    with tempfile.TemporaryDirectory() as made:
        folder = Path(made).resolve()
        filled(folder, files or {})
        log = logs.LogFile(folder / "logs" / "core.log", kb, kept, plain)
        clock = [0.0]
        log.clock = lambda: clock[0]
        with mock.patch.object(logs, "_told", set()), mock.patch.object(logs, "stamp", lambda seconds: BEGAN), mock.patch.object(logs, "print", lambda text, **_: said.append(text), create=True), mock.patch.dict(os.environ, {"HOME": HOME}):
            for what, *given in steps:
                if what == "write":
                    clock[0] = given[0]
                    log.handle(logs.line(given[1]))
                elif what == "folder":
                    (folder / given[0] / "full").mkdir(parents=True)
                elif what == "free":
                    (folder / given[0] / "full").rmdir()
                    (folder / given[0]).rmdir()
                else:
                    log.close()
        log.close()
        there = {str(path.relative_to(folder)): short(path.read_bytes()) for path in sorted(folder.rglob("*")) if path.is_file()}
        return {"files": there, "said": [text.replace(str(folder), "<folder>") for text in said]}


def log_file_cases() -> Iterator[Case]:
    def case(name: str, steps: list[list[Any]], kb: int = 1, kept: int = 2, **more: Any) -> Case:
        return "log file", name, {"kb": kb, "kept": kept, "steps": steps, **more}

    def lines(count: int, length: int = 269, at: float = 0.0, step: float = 0.0) -> list[list[Any]]:
        return [["write", at + n * step, f"{n:03d}" + "x" * (length - 3)] for n in range(count)]  # with the time and the line's end, 300 bytes each

    yield case("one line", [["write", 0.0, "a \u00e9"]])
    yield case("nothing", [])
    yield case("written in another way", [["write", 0.0, "a"]], plain=False)
    yield case("lines that begin files", lines(20))
    for kept in (0, 1, 3):
        yield case(f"{kept} older files", lines(20), kept=kept)
    yield case("exactly full", [["write", 0.0, "a" * 481], ["write", 0.0, "b" * 481], ["write", 0.0, "c"]])
    yield case("one byte more than full", [["write", 0.0, "a" * 481], ["write", 0.0, "b" * 482]])
    yield case("letters of more bytes", [["write", 0.0, "\u00e9" * 240 + "a"], ["write", 0.0, "\u00e9" * 241]])
    yield case("a line longer than a file", [["write", 0.0, "a" * 1500], ["write", 0.0, "b" * 1500]])
    yield case("a file that is there", lines(3), files={"logs/core.log": "old\n" * 100, "logs/core.log.1": "older", "logs/core.log.2": "oldest", "logs/core.log.3": "beyond", "logs/core.log.20": "far beyond", "logs/core.log.21": "not known", "logs/other.log": "x"})
    yield case("a hole between the older files", lines(5), kept=4, files={"logs/core.log.1": "1", "logs/core.log.3": "3"})
    yield case("a move that stopped partway", lines(5), files={"logs/core.log.moving": "left", "logs/core.log.1": "1", "logs/core.log.2": "2"})
    yield case("closed", [["write", 0.0, "a"], ["close"], ["write", 1.0, "b"]])
    yield case("a file where the folder should be", [["write", 0.0, "a"], ["write", 59.0, "b"], ["write", 60.0, "c"]], files={"logs": "x"})
    yield case("a folder where the log should be, for a while", [["folder", "logs/core.log"], ["write", 0.0, "a"], ["write", 1.0, "b"], ["free", "logs/core.log"], ["write", 59.9, "c"], ["write", 60.0, "d"], ["write", 60.1, "e"]])
    stuck = [*lines(3), ["folder", "logs/core.log.1"], *lines(9, at=1.0, step=1.0)]
    yield case("it cannot be moved", stuck, kept=1)
    yield case("it cannot be moved, twice exactly full", [["write", 0.0, "a" * 900], ["folder", "logs/core.log.1"], ["write", 1.0, "b" * 900], ["write", 2.0, "c" * (2048 - 2 * 931 - 31)], ["write", 60.9, "d"], ["write", 61.0, "e"]], kept=1)
    yield case("it cannot be moved, then it can", [*stuck, ["free", "logs/core.log.1"], *lines(3, at=30.0), *lines(3, at=61.0)], kept=1)
    yield case("an older one cannot be moved", [["write", 0.0, "a" * 900], ["folder", "logs/core.log.2"], ["write", 1.0, "b" * 900], ["write", 2.0, "c" * 900], ["write", 3.0, "d" * 900], ["write", 70.0, "e" * 900]])
    yield case("one beyond those kept cannot be deleted", [["folder", "logs/core.log.7"], *lines(9)])
    yield case("a move that stopped cannot be finished", [["folder", "logs/core.log.1"], *lines(6)], kept=1, files={"logs/core.log.moving": "left"})


def place(owner: str, files: dict[str, str | None], away: bool = False) -> Any:
    with tempfile.TemporaryDirectory() as made:
        folder = Path(made).resolve()
        filled(folder, files)
        try:
            path, text = logs.where(owner, None if away else SimpleNamespace(folder=folder))
        except ValueError as error:
            return {"error": str(error)}
    return {"path": None if path is None else str(path.relative_to(folder)), "text": text}


def place_cases() -> Iterator[Case]:
    there = {"logs/core.log": "x", "logs/plugins/exp.log": "x", "logs/plugins/a b.log": "x", "logs/secret.log": "x"}
    for owner in ["core", "exp", "other", "a b", "", ".", "..", "../secret", "/etc/hosts", "a/b", "c:x", "x:y", "a\\b", "exp.log", "Core", "it's", "...", "\u00e9", "exp/"]:
        yield "place", repr(owner), {"owner": owner, "files": there}
    yield "place", "no log yet", {"owner": "core", "files": {}}
    yield "place", "somewhere else", {"owner": "core", "files": {}, "away": True}
    yield "place", "somewhere else, a wrong name", {"owner": "../x", "files": {}, "away": True}


def shown(path: str, home: str) -> Any:
    with mock.patch.dict(os.environ, {"HOME": home}):
        return logs.shown(path)


def shown_cases() -> Iterator[Case]:
    for path in [HOME, f"{HOME}/a", f"{HOME}/a/b c", f"{HOME}s", "/", "/a", "a", f"{HOME}/", "/home"]:
        yield "shown", repr(path), {"path": path, "home": HOME}


def started(what: str) -> Any:
    return logs.started_line(what, short=True).replace(leafpeek.__version__, "VERSION")


# ------------------------------------------------------------------------------------------------------------- what is being read


Facts = list[list[Any]]
PANEL_OF = {"level_badge": "status_bar", "exp_text": "status_bar", "minimap": "minimap", "inventory": "inventory", "player_shop": "player_shop", "descriptions": "descriptions", "somebody.names": "descriptions"}


def _part(given: list[Any]) -> UnreadPart:
    reader, part, code, facts = given
    return UnreadPart(reader, part, code, tuple((name, value) for name, value in facts), (0, 0, 1, 1))


def sentences(panel: str, parts: list[list[Any]]) -> Any:
    return [[one.panel, one.part, one.text, one.do, one.short, one.worn] for one in hosts_now.sentences(panel, [_part(part) for part in parts])]


def now(steps: list[dict[str, Any]], telling: dict[str, dict[str, Any]] | None = None) -> Any:
    """What is said after each look at the game. A step: `time`, `areas` (each reader's reason), `unread`, `perhaps`, `over`, `untaken`, `again` (the same look once more), `newest` (the time at which a
    value was read), `seller` (whether it was read; None without a shop), `item` ("name" or "stats"), `unseen` (the values are of an earlier picture)."""
    told = {plugin: {int(at): {(*one[:3], *([tuple((name, value) for name, value in one[3])] if len(one) > 3 else [])) for one in marks} for at, marks in its.items()} for plugin, its in (telling or {}).items()}
    say, looked, answers = hosts_now.Now(PANEL_OF), None, []
    for step in steps:
        if not step.get("again"):
            areas = {name: ReadArea(0, 0, 10, 10, reason) for name, reason in step.get("areas", [])}
            looked = Looked(areas, (9, 9), None, tuple(map(_part, step.get("unread", []))), step["time"], tuple(map(_part, step.get("perhaps", []))), not step.get("untaken", False), step.get("over", False))
        time, seen = step.get("newest", step["time"]), not step.get("unseen", False)
        values: dict[str, Any] = {"hp": 5} if "newest" in step else {}
        if step.get("seller") is not None:
            values["player_shop"] = PlayerShop("title", "somebody" if step["seller"] else None, ())
        if step.get("item") is not None:
            stats = (Stat("DEX", 4, 1),) if step["item"] == "stats" else None
            values["equipment_numbers"] = (EquipmentNumbers(stats, 5, "Hat", None if step["item"] == "unread" else "Hat", 0, None, (0, 0, 10, 10), False),)
        say.see(looked, {name: Accepted(value, time, seen) for name, value in values.items()})
        answers.append({"missed": say.missed, "entries": say.entries(told)})
    return answers


def _codes() -> Iterator[tuple[str, str, str, str | None]]:
    """Each kind of part that has words: the reader, the part, its code, and the fact that must be there."""
    for panel, its in hosts_now._words()["panels"].items():
        for words in its.get("parts", ()):
            for code in words["codes"]:
                yield its.get("reader", panel), words["part"], code, words.get("with")


def _facts(part: str, number: int = 1, box: int | None = 1) -> Facts:
    known = {"stat": [["line", number], ["stat", ["STR", "Knockback Chance", "DEX"][number % 3]]], "requirement": [["need", ["level", "str", "job"][number % 3]]], "row": [["row", number]]}
    return [*([["box", box]] if box is not None else []), *known.get(part, [])]


def now_cases() -> Iterator[Case]:
    for reader, part, code, _ in _codes():
        panel = PANEL_OF.get(reader, reader)
        for name, parts in {
            "one": [[reader, part, code, _facts(part)]], "without facts": [[reader, part, code, []]], "of the worn item": [[reader, part, code, _facts(part, 2, 2)]], "three": [[reader, part, code, _facts(part, n)] for n in (1, 2, 3)],
            "the same twice": [[reader, part, code, _facts(part)]] * 2, "of another reader": [["somebody.names", part, code, _facts(part)]],
        }.items():
            yield "sentences", f"{reader} {part} {code}, {name}", {"panel": panel, "parts": parts}
    for panel in ("the_log_of_all_the_quests_of_the_game", "quest_log", "x", "", "__", "\u00dcber_ALLES"):
        yield "sentences", f"the panel {panel!r}", {"panel": panel, "parts": [["a", "step", "torn", [["step", n]]] for n in range(2)]}
    odd = [["descriptions", "name", "covered", [["box", box]]] for box in ("1", 0, 3, -1)]
    yield "sentences", "odd boxes", {"panel": "descriptions", "parts": odd}
    yield "sentences", "a fact with braces", {"panel": "descriptions", "parts": [["descriptions", "stat", "value_unread", [["box", 1], ["stat", "{item}"], ["count", 9], ["item", "x"]]]]}
    yield "sentences", "none", {"panel": "minimap", "parts": []}

    row = lambda number, code="covered": ["player_shop", "row", code, [["row", number]]]  # noqa: E731
    pointer = ["descriptions", "name", "covered", [["box", 1]]]
    stat = lambda label, line=1, code="value_unread", box=1: ["descriptions", "stat", code, [["box", box], ["line", line], ["stat", label], ["read", line]]]  # noqa: E731
    shop, box = [["player_shop", ""]], [["descriptions", ""]]

    def steps(count: int, pace: float = 0.5, **what: Any) -> list[dict[str, Any]]:
        """`what`: each a value, or a function of the step's number."""
        return [{"time": 100 + n * pace, **{name: value(n) if callable(value) else value for name, value in what.items()}} for n in range(count)]

    cases: dict[str, list[dict[str, Any]]] = {
        "all is read": steps(4, areas=[["exp_text", ""], ["minimap", ""], ["inventory", ""], ["player_shop", ""], ["descriptions", ""]], seller=True, item="stats"), "an item without stats": steps(4, areas=box, item="name"), "an item without a name": steps(4, areas=box, item="unread"),
        "a small minimap": steps(4, areas=[["minimap", "no_name_shown"]]), "a map that is not known": steps(4, areas=[["minimap", "not_in_table"]]), "a map that does not read": steps(4, areas=[["minimap", "unreadable"]]), "a seller that does not read": steps(4, areas=shop, seller=False),
        "values of another picture": steps(4, areas=shop + box, seller=False, item="stats", unseen=True), "a part does not read beside what does": steps(4, areas=shop, seller=True, unread=[row(6, "in_view")]), "no place": steps(4, areas=[["exp_text", ""]], unread=[["descriptions", "box", "no_dot", [["box", 1]]]]),
        "too many places": steps(4, areas=[["exp_text", ""]], unread=[["descriptions", "box", "gave_up", []]]), "a panel that may be open": steps(4, areas=[["exp_text", ""]], perhaps=[pointer]), "too many places before": steps(4, areas=[["exp_text", ""]], perhaps=[["descriptions", "box", "gave_up", []]]),
        "the order": steps(4, areas=box + shop, seller=False, unread=[["descriptions", "name", "letters_unread", [["box", 2]]], stat("Knockback Chance"), pointer, row(1, "in_view")]), "it changes all the time": steps(8, areas=shop, seller=True, unread=lambda n: [row(1 + n % 5)]),
        "one comes and goes beside another": steps(9, areas=shop, seller=True, unread=lambda n: [*([row(3, "in_view")] if n % 2 else []), row(6, "in_view")]) + [{"time": 104.5, "areas": shop, "seller": True, "unread": [row(3, "in_view")]}],
        "covered rows": steps(14, areas=shop, seller=True, unread=lambda n: [row(k) for k in [(5, 6), (6,), (6, 7), (3, 4, 5, 6)][n % 4]]) + [{"time": 107.0, "areas": shop, "seller": True}], "covered rows beside another": steps(13, areas=shop, seller=True, unread=lambda n: [row(1 + n % 5), row(6, "in_view")]),
        "lines without a name": steps(8, areas=box, unread=lambda n: [["descriptions", "stat", "label_unread", [["box", 1], ["line", k]]] for k in ((2,) if n < 4 and n % 2 else (3, 4))]), "another reason each time": steps(6, areas=shop, unread=lambda n: [row(5, "covered" if n % 2 else "in_view")]),
        "how far it came": steps(5, areas=box, unread=lambda n: [stat("STR", 4 + n % 2)]), "of another item each time": steps(5, areas=box, unread=lambda n: [["descriptions", "name", "no_ink", [["box", 1 + n % 2]]]]),
        "almost a second": [{"time": at, "areas": box, "unread": [pointer]} for at in (10.0, 10.97)], "what is read, almost a second": [{"time": at, "areas": box, "item": "stats"} for at in (10.0, 10.97, 11.0)], "exactly a second": [{"time": at, "areas": box, "unread": [pointer]} for at in (10.0, 10.999, 11.0, 11.5)], "the clock goes back": [{"time": at, "areas": box, "unread": [pointer]} for at in (10.0, 11.0, 5.0, 5.5, 6.0)],
        "no areas": steps(3, areas=box, unread=[pointer]) + [{"time": 101.5}, *({"time": at, "areas": box, "unread": [pointer]} for at in (102.0, 103.0))], "without a time": [{"time": None}, {"time": None, "areas": box}, {"time": 1.0, "areas": box}],
        "the same look again": [{"time": 1.0, "areas": box, "unread": [pointer]}, *({"time": 1.0, "again": True} for _ in range(3)), {"time": 2.0, "areas": box, "unread": [pointer]}],
        "values of a newer picture": steps(3, areas=box, unread=[pointer]) + [{"time": 101.0, "areas": box, "newest": 101.5}, {"time": 101.0, "areas": box, "newest": 101.0}],
        "somebody's own reader": steps(4, areas=box, unread=[["somebody.names", "name", "covered", [["box", 2]]], pointer, ["quests", "step", "torn", []]]),
    }
    given = {"areas": box, "unread": [pointer]}
    for name, middle in {"one": [{}], "three": [{}, {}, {}], "minimised": [{"over": True}, {}], "over in the end": [{}, {"over": True}]}.items():
        for after in (0.5, 2.5, 3.0):
            cases[f"missed pictures, {name}, {after} seconds"] = steps(4, **given) + [{"time": 101.5, "untaken": True, **one} for one in middle] + [{"time": 101.5 + after + n * 0.5, **given} for n in range(4)]
    cases["missed pictures first"] = [{"time": None, "untaken": True}, *steps(4, **given)]
    for name, one in cases.items():
        yield "now", name, {"steps": one}
    said = steps(4, areas=box + shop, seller=True, unread=[stat("Knockback Chance", 4), stat("DEX", 2), ["descriptions", "box", "covered", [["box", 2]]], pointer, row(2, "in_view"), row(5, "in_view")])[2:] + [{"time": 109.0, "areas": box}]
    code, name = ["descriptions", "stat", "value_unread"], ["descriptions", "name", "covered"]
    dex, chance = [*code, [["box", 1], ["stat", "DEX"]]], [*code, [["box", 1], ["stat", "Knockback Chance"]]]
    for title, telling in {
        "nobody": {}, "nothing": {"one": {}}, "other codes": {"one": {"0": [["descriptions", "stat", "no_value"], ["shop", "stat", "value_unread"]]}}, "two plugins": {"one": {"3": [code]}, "two": {"4": [code], "1": [name, code]}}, "one of two stats": {"one": {"0": [dex]}, "two": {"0": [chance]}},
        "both stats": {"one": {"0": [chance, dex]}}, "in two places": {"one": {"0": [chance], "3": [dex]}}, "of the worn item": {"one": {"0": [["descriptions", "box", "covered"], [*code, [["box", 2], ["stat", "DEX"]]]]}}, "one row": {"one": {"0": [["player_shop", "row", "in_view", [["row", 2]]]]}},
        "both rows": {"one": {"10": [["player_shop", "row", "in_view", [["row", 2]]]], "9": [["player_shop", "row", "in_view", [["row", 5]]]]}}, "with odd facts": {"one": {"0": [[*code, [["stat", 1]]], [*code, []], [*name, [["box", "x"]]]]}},
    }.items():
        yield "now", f"told by {title}", {"steps": said, "telling": telling}


def random_nows(chance: random.Random) -> Iterator[Case]:
    codes = list(_codes())
    while True:
        pool = [[reader, part, code, _facts(part, chance.randrange(1, 4), chance.choice((1, 1, 2)))] for reader, part, code, _ in chance.choices(codes, k=4)] + [["somebody.names", "name", "covered", [["box", 2]]]]
        time, steps = 50.0, []
        for _ in range(chance.randrange(3, 14)):
            time += chance.choice((0.25, 0.5, 0.5, 1.0, 1.3, 2.5, -1.0))
            readers = chance.sample(sorted(PANEL_OF), chance.randrange(0, 4))
            areas = [[name, chance.choice(("", "", "unreadable", "not_in_table", "no_name_shown"))] for name in readers]
            steps.append({"time": time, "areas": areas, "unread": [one for one in pool if chance.random() < 0.7], "perhaps": [one for one in pool if chance.random() < 0.1], "seller": chance.choice((None, True, True, False)), "item": chance.choice((None, "name", "stats", "unread")),
                          "untaken": chance.random() < 0.1, "over": chance.random() < 0.05, "unseen": chance.random() < 0.1})
        telling = {name: {str(at): [chance.choice(([one[0], one[1], one[2]], [one[0], one[1], one[2], [fact for fact in one[3] if fact[0] in ("box", "stat", "need", "row")]])) for one in chance.sample(pool, 2)] for at in range(chance.randrange(3))} for name in ("one", "two")}
        yield "now", "random", {"steps": steps, "telling": telling}


# ------------------------------------------------------------------------------------------------------------- a report's readings


def readings(kept: dict[str, Any], about: str, readers: list[str], plugins: dict[str, Any]) -> Any:
    """`readings.json` as text, so that the order counts too, and how much of it was read. Values are as the view has them already."""
    made = SimpleNamespace(
        time=kept["time"], pixels=np.zeros((kept["height"], kept["width"], 3), np.uint8), font_set=kept["font_set"], pictures_from=kept["pictures_from"], readings={name: SimpleNamespace(value=value, reason=reason) for name, value, reason in kept["readings"]},
        completed={name: SimpleNamespace(value=value) for name, value in kept["completed"]}, areas={name: ReadArea(*numbers[:4], reason, numbers[4]) for name, numbers, reason in kept["areas"]},
        values={name: Accepted(value, read_at, visible) for name, value, read_at, visible in kept["values"]})
    dump = readings_file.readings_file(made, about, readers, plugins)
    counted = readings_file.counted(dump)
    return {"file": json.dumps({**dump, "created": "NOW", "leafpeek": "VERSION"}), "counted": list(counted)}


def readings_cases() -> Iterator[Case]:
    shop = {"title": "Cheap", "seller": "Somebody", "rows": [{"name": "Hat", "price": 5}, None]}
    kept = {"time": 100.0, "width": 1920, "height": 1080, "font_set": "crossover", "pictures_from": None,
            "readings": [["hp", 5, ""], ["exp", None, "covered"], ["player_shop", shop, ""], ["channel", None, "not_needed"], ["map", {"title": "Henesys", "seller": "x"}, "x"], ["fraction", 0.1, ""]], "completed": [["player_shop", {**shop, "title": None}]],
            "areas": [["hp", [1, 2, 3, 4, 2], ""], ["exp", [-5, 0, 10, 10, 1], "covered"]], "values": [["hp", 5, 99.994, True], ["player_shop", shop, 98.765, False], ["exp", 7, 100.005, True], ["x", None, 0.125, True]]}
    yield "readings", "usual", {"kept": kept, "about": "It read \u00e9 wrong", "readers": ["hp", "exp"], "plugins": {}}
    yield "readings", "from a browser", {"kept": {**kept, "pictures_from": "somebody's page"}, "about": "", "readers": [], "plugins": {}}
    for name, value in {"no shop": None, "a shop without a seller": {**shop, "seller": None}, "without the fields": {"rows": []}, "an empty title": {**shop, "title": ""}, "a list": ["Somebody"], "a text": "Somebody"}.items():
        yield "readings", name, {"kept": {**kept, "readings": [["player_shop", value, "r"]], "completed": [], "values": [["player_shop", value, 1.0, True]]}, "about": "x", "readers": [], "plugins": {}}
    fields = {"at": [1, 99.5, 100.005, -5, True, None, "1", 1e12, 999999999999, -1e12, 10**30], "reason": [*sorted(readings_file.REASONS), "Kept", "Somebody", "", None, 1], "stats_read": [True, False, 1, "true", None], "mouse": ["hand", "box", "edge", "Hand", None, 1],
              "page": [None, "top", "bottom", "1", "999", "1000", "", "0", "\u0661", "1\n", "Somebody", 1, "topx"], **{name: [[], [1], [1, 2, 3, 4, 5, 6], [1, 2, 3, 4, 5, 6, 1], [0], [7], [1.0], [True], ["1"], None, 1, "1", {}] for name in ("rows_in_question", "rows_not_read", "rows_with_text_in_view")},
              "somebody": ["Somebody"]}
    for field, values in fields.items():
        yield "readings", f"a plugin says {field}", {"kept": {**kept, "readings": [], "completed": [], "areas": [], "values": []}, "about": "x", "readers": [], "plugins": {f"p{number}": {field: value} for number, value in enumerate(values)}}
    yield "readings", "a plugin's order", {"kept": {**kept, "readings": []}, "about": "x", "readers": [], "plugins": {"a": {"page": "1", "mouse": "hand", "reason": "kept", "at": 5}, "b": [], "c": None, "d": "x"}}


# ------------------------------------------------------------------------------------------------------------- the diagnostics


def _event(kind: str, **data: Any) -> Event:
    return Event(kind, 1, 0.0, 1, data)


def watcher(steps: list[dict[str, Any]], record: bool = False) -> Any:
    """What is kept after each step. A step: `now`, `events` ([kind, what it tells]), `areas` ([reader, reason]), `gain_unread`, `unseen`, `before_play`, `not_played`, `no_picture`, `none_in_play`, `settings`, `recording` (one is being saved)."""
    kept: list[Any] = []
    clips = SimpleNamespace(saving="", failed="", captured=("", 0.0), latest=None, latest_in_play=None, save=lambda what, until_closed=False: kept.append({"recording": what, "all": until_closed}))
    engine = SimpleNamespace(state=SimpleNamespace(), subscribe=lambda kinds: SimpleNamespace(poll=lambda: events))
    settings: dict[str, Any] = {}
    events: list[Event] = []
    seen, answers = SimpleNamespace(pixels=1), []

    def save_picture(_: Any, failed: Any, area: Any = None, said: str = "", kept_most: Any = None, **more: Any) -> None:
        kept.append({"failed": [list(one) for one in failed.items()], "messages": area is not None, "said": said})

    with mock.patch.object(diagnostics, "save_picture", save_picture), mock.patch.object(diagnostics.time, "monotonic", lambda: step["now"]):
        one = diagnostics.Watcher(engine, clips, record, lambda: settings)
        for step in steps:
            kept.clear()
            events[:] = [_event(kind, **data) for kind, data in step.get("events", [])]
            areas = {name: ReadArea(0, 0, 1, 1, reason) for name, reason in step.get("areas", [])}
            settings.clear()
            settings.update(step.get("settings", {}))
            unread = step.get("gain_unread")
            engine.state._looked = Looked(areas, played=not step.get("not_played", False), before_play=step.get("before_play", False))
            engine.state.areas = lambda areas=areas: areas
            engine.state.snapshot = lambda unread=unread, step=step: {} if unread is None else {"gain_unread": Accepted(tuple(unread), 0.0, not step.get("unseen", False))}
            clips.latest = None if step.get("no_picture") else seen
            clips.latest_in_play = None if step.get("none_in_play") else seen
            clips.saving = "x" if step.get("recording") else ""
            one.step()
            answers.append(list(kept))
    return answers


def watcher_cases() -> Iterator[Case]:
    bar, bad = [["level_badge", ""], ["exp_text", ""]], [["level_badge", "unreadable"], ["exp_text", ""]]

    def steps(times: Any, **what: Any) -> list[dict[str, Any]]:
        return [{"now": float(at), **{name: value(at) if callable(value) else value for name, value in what.items()}} for at in times]

    def fails(at: float) -> list[list[str]]:
        return [*bar, ["minimap", "unreadable"]]

    cases = {
        "a level and a death": steps([0], areas=bar, events=[["level_up", {}], ["died", {}], ["new_item", {"seen_in": "inventory", "item": "Hat..."}]]), "events beside no areas": steps([0], events=[["died", {}]]),
        "a level that does not read": steps(range(0, 1300, 1), areas=bad)[:8] + steps([599, 604, 605, 606], areas=bad), "it reads again": steps(range(7), areas=bad) + steps([7], areas=bar) + steps([8, 13, 14, 604, 605, 606], areas=bad),
        "it reads for a moment": steps(range(4), areas=bad) + steps([4], areas=bar) + steps([5, 9, 10], areas=bad), "the status bar is away": steps(range(4), areas=bad) + steps([4], areas=[]) + steps([5, 9, 10], areas=bad), "the status bar is covered": steps(range(9), areas=[["level_badge", "unreadable"], ["exp_text", "covered"]]),
        "moments are not wanted": steps(range(8), areas=bad, events=[["died", {}]], settings={"record_moments": False}) + steps([8, 9], areas=bad), "a setting that is no truth": steps([0, 6], areas=bad, settings={"record_moments": 0, "debug_pictures": None}),
        "an item of another kind of event": steps([0], areas=bar, events=[["item_not_in_table", {"seen_in": "message", "item": "Blue Sna..."}]]), "almost five seconds": steps([0, 4.9], areas=fails) + steps([4.9], areas=bad) + steps([9.75, 9.95], areas=bad), "a new item": steps([0], areas=bar, events=[["new_item", {"seen_in": "message", "item": "Blue Sna..."}], ["new_item", {"seen_in": "message", "item": "Hat"}]]),
        "items not in the table": steps([0, 1], areas=[*bar, ["gain_lines", ""]], events=[["item_not_in_table", {"item": "Hat"}], ["item_not_in_table", {"item": "Cap"}]]), "without the messages' area": steps([0], areas=bar, events=[["item_not_in_table", {"item": "Hat"}]]),
        "lines that do not read": steps([0, 1, 59, 60, 61, 120], areas=[*bar, ["gain_lines", ""]], gain_unread=[1, 3]), "lines of an earlier picture": steps([0], areas=[*bar, ["gain_lines", ""]], gain_unread=[1], unseen=True), "no lines": steps([0], areas=[*bar, ["gain_lines", ""]], gain_unread=[]),
        "lines after an item": steps([0, 1, 60], areas=[*bar, ["gain_lines", ""]], gain_unread=[2], events=lambda at: [["item_not_in_table", {"item": "Hat"}]] if at == 0 else []), "lines without an area": steps([0], areas=bar, gain_unread=[1]) + steps([1], areas=[*bar, ["gain_lines", ""]], gain_unread=[1]),
        "nothing in play": steps(range(8), areas=fails, gain_unread=[1], none_in_play=True, events=[["new_item", {"seen_in": "message", "item": "a..."}]]) + steps([8, 66], areas=fails), "pictures are not wanted": steps(range(8), areas=fails, settings={"debug_pictures": False}) + steps([8, 65, 66], areas=fails),
        "a map that does not read": steps([*range(8), 64, 65, 66, 67, 200], areas=fails), "it reads in between": steps(range(7), areas=fails) + steps([7], areas=[*bar, ["minimap", ""]]) + steps([8, 13, 64, 65, 66], areas=fails), "exactly at the limits": steps([0, 4.999, 5, 5.001], areas=fails),
        "a panel that is closed for a while": steps(range(4), areas=fails) + steps([4, 5, 60], areas=bar) + steps([61, 62, 63, 64], areas=fails), "closed twice": steps([0, 2], areas=fails) + steps([3], areas=bar) + steps([10, 11], areas=fails) + steps([12], areas=bar) + steps([20, 21, 22, 23], areas=fails),
        "the status bar is gone": steps(range(8), areas=[["minimap", ""]]), "gone while a map fails": steps(range(3), areas=fails) + steps([3, 4, 5, 6], areas=[]) + steps([7, 8], areas=fails), "some reasons are none": steps(range(8), areas=[*bar, ["a", "ambiguous"], ["b", "off_screen"], ["c", "not_needed"]]),
        "not needed for a while": steps(range(4), areas=fails) + steps([4], areas=[*bar, ["minimap", "not_needed"]]) + steps([5, 9, 10], areas=fails), "ambiguous for a while": steps(range(4), areas=fails) + steps([4], areas=[*bar, ["minimap", "ambiguous"]]) + steps([5, 6], areas=fails),
        "two fail": steps([0, 1], areas=fails) + steps([*range(2, 9), 65, 66, 67, 68], areas=lambda at: [*fails(at), ["inventory", "covered"]]), "another reason": steps(range(8), areas=lambda at: [*bar, ["minimap", "covered" if at % 2 else "unreadable"]]), "a reader called as the bar": steps(range(7), areas=[["status_bar", "x"], *bar]),
        "a screen before play": steps(range(4), areas=fails) + steps([4], areas=fails, before_play=True) + steps([5, 9, 10], areas=fails), "not played yet": steps(range(8), areas=fails, not_played=True), "no picture": steps(range(8), areas=fails, no_picture=True),
    }
    for name, given in cases.items():
        yield "watcher", name, {"steps": given}
    yield "watcher", "all is recorded", {"steps": [{"now": 0.0, "areas": bar}, {"now": 1.0, "areas": bar, "recording": True}, {"now": 2.0, "areas": bar, "events": [["died", {}]]}], "record": True}


def random_watchers(chance: random.Random) -> Iterator[Case]:
    names, reasons = ["level_badge", "exp_text", "minimap", "inventory", "gain_lines"], ["", "", "", "unreadable", "covered", "ambiguous", "not_needed"]
    while True:
        at, steps, now = 0.0, [], {name: chance.choice(reasons) for name in names}
        for _ in range(chance.randrange(5, 30)):
            at += chance.choice((0.5, 1.0, 1.0, 2.0, 5.0, 60.0))
            for name in names:
                if chance.random() < 0.15:
                    now[name] = chance.choice([*reasons, None])
            steps.append({"now": at, "areas": [[name, reason] for name, reason in now.items() if reason is not None], "gain_unread": chance.choice((None, [1], [1, 2])), "none_in_play": chance.random() < 0.05, "before_play": chance.random() < 0.05,
                          "events": chance.choice(([], [], [["died", {}]], [["item_not_in_table", {"item": "Hat"}]]))})
        yield "watcher", "random", {"steps": steps, "record": False}


def notice(told: str, ago: float, saving: str, failed: str) -> Any:
    clips = SimpleNamespace(captured=(told, 100.0 - ago), saving=saving, failed=failed)
    with mock.patch.object(diagnostics.time, "monotonic", lambda: 100.0):
        return list(diagnostics.Watcher.notice.fget(SimpleNamespace(_clips=clips)))


def notice_cases() -> Iterator[Case]:
    for told in ("", "saved a.png", "saving a.png", "the disk is full", "saved"):
        for ago in (0.0, 4.75, 5.0):
            for saving, failed in (("", ""), ("level-up", ""), ("", "it failed"), ("died", "it failed")):
                yield "notice", f"{told!r}, {ago}, {saving!r}, {failed!r}", {"told": told, "ago": ago, "saving": saving, "failed": failed}


# ------------------------------------------------------------------------------------------------------------- the book


ASKED: dict[str, Callable[..., Any]] = {
    "page": page, "names": names, "address": address, "network": network, "link request": link_request, "page address": page_address, "proofs": proofs, "written": written, "message": message, "picture": picture, "icon address": icon_address, "stamp": stamp,
    "log line": log_line, "log file": log_file, "place": place, "shown": shown, "started": started, "sentences": sentences, "now": now, "readings": readings, "watcher": watcher, "notice": notice}
RANDOM = (random_pages, random_links, random_addresses, random_proofs, random_pictures, random_stamps, random_nows, random_watchers)


def cases() -> Iterator[Case]:
    for some in (page_cases, names_cases, network_cases, link_cases, address_cases, proof_cases, message_cases, picture_cases, icon_cases, stamp_cases, log_line_cases, log_file_cases, place_cases, shown_cases, now_cases, readings_cases, watcher_cases, notice_cases):
        yield from some()
    for what in ("LeafPeek", "leafpeek overlay"):
        yield "started", what, {"what": what}


def random_cases(count: int) -> Iterator[Case]:
    for number, made in enumerate(RANDOM):
        source = made(random.Random(number))
        for _ in range(count):
            yield next(source)


def lines(given: Iterator[Case]) -> Iterator[str]:
    yield line({"book": "server", "format": FORMAT, "leafpeek": leafpeek.__version__})
    for function, name, arguments in given:
        yield line({"function": function, "case": name, "arguments": in_runs(arguments), "answer": ASKED[function](**arguments)})


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=("write", "check", "random"))
    parser.add_argument("count", nargs="?", type=int)
    parser.add_argument("file", nargs="?", type=Path)
    given = parser.parse_args()
    if given.what == "random":
        if given.count is None or given.file is None:
            parser.error("random needs a number and a file")
        with given.file.open("w", encoding="ascii") as file:
            file.writelines(lines(random_cases(given.count)))
        return 0
    book = "".join(lines(cases()))
    if given.what == "write":
        BOOK.write_text(book, encoding="ascii", newline="\n")
        print(f"{book.count(chr(10)) - 1} cases, {len(book) / 1e6:.2f} MB")
        return 0
    different = [number for number, (one, other) in enumerate(zip(book.splitlines()[1:], BOOK.read_text(encoding="ascii").splitlines()[1:], strict=True), 1) if one != other]
    print(f"{len(different)} cases differ{': ' + ', '.join(map(str, different[:10])) if different else ''}")
    return 1 if different else 0


if __name__ == "__main__":
    raise SystemExit(main())
