"""The overlay's end of the connection with a page (leafpeek/host/page_link.py), above all what must not get in. The numbers of the criteria are those of
the spec of "The overlay beside the web app on the same computer".

Each test speaks with a real `PageLink` at a free port of 127.0.0.1. No browser is started and nothing is drawn: `Told` keeps what the overlay would hear."""

from __future__ import annotations

import contextlib
import errno
import json
import logging
import os
import queue
import select
import socket
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("websockets", reason="the package websockets (the extras mac and windows of pyproject.toml) is not installed: nothing of the overlay's connection is tested")

from websockets.exceptions import ConnectionClosed  # noqa: E402
from websockets.sync.client import connect  # noqa: E402

import leafpeek  # noqa: E402
import waiting  # noqa: E402
from fakes import FakeClock  # noqa: E402
from leafpeek import platform  # noqa: E402
from leafpeek.host import page_link  # noqa: E402
from leafpeek.host.page_link import CODE_LASTS, HERE, Code, Keys, PageLink, page_address, proof, written  # noqa: E402

PAGE = "https://example.org"
SOON = 10  # seconds within which what must happen happens; only a failing test takes that long
EXAMPLES = json.loads((Path(__file__).parent / "overlay_link" / "examples.json").read_text(encoding="utf-8"))["examples"]
FAILED = "a connection with a page failed"  # logged for a mistake of our own, never for what somebody sends
VIEW = {"scale": 2, "plugins": [], "note": "a view"}
modes = pytest.mark.skipif(os.name == "nt", reason="Windows has no such modes: the file lies in the player's own folder")


class Told:
    """What the overlay is told, in order."""

    def __init__(self):
        self._come = queue.Queue()

    def __call__(self, what, value):
        self._come.put((what, value))

    def next(self):
        return self._come.get(timeout=SOON)

    def rest(self):
        found = []
        while not self._come.empty():
            found.append(self._come.get())
        return found


class Page:
    """A page's end, or that of somebody who claims to be one."""

    def __init__(self, link, secret, by="key", number=1, port=None, address=PAGE):
        self.secret, self.address, self.port = secret, address, port or link.port
        self.socket = connect(f"ws://{HERE}:{link.port}/", origin=PAGE, compression=None, proxy=None, open_timeout=SOON, close_timeout=1).__enter__()
        self.n = written(os.urandom(32))
        self.hello = {"type": "hello", "link": number, "by": by, "n": self.n}

    def say(self, message):
        self.socket.send(message if isinstance(message, str | bytes) else json.dumps(message))

    def hear(self):
        return json.loads(self.socket.recv(timeout=SOON))

    def greet(self):
        self.say(self.hello)
        self.answer = self.hear()
        self.m = self.answer["m"]
        return self

    def made(self, word, **other):
        return proof(**{"secret": self.secret, "word": word, "address": self.address, "port": self.port, "n": self.n, "m": self.m, **other})

    def prove(self, given=None):
        self.say({"type": "proof", "proof": given or self.made("page")})
        return self

    def join(self):
        assert self.greet().answer["proof"] == self.made("overlay")
        assert self.prove().hear() == {"type": "joined", "leafpeek": leafpeek.__version__}
        return self

    def last_words(self):
        """All that still comes until the overlay ends the connection."""
        found = []
        with pytest.raises(ConnectionClosed):
            while True:
                found.append(self.hear())
        return found

    def leave(self):
        self.socket.close()


class Links:
    """Makes the links of a test, and closes them."""

    def __init__(self, folder):
        self.keys, self.clock, self.told, self.made = Keys(folder), FakeClock(), Told(), []
        self.file = folder / "overlay-page.json"

    def __call__(self, code=False, start=True):
        self.code = Code(self.clock()) if code else None
        link = PageLink(PAGE, self.keys, 0, self.clock, self.code)
        self.made.append(link)
        if start:
            link.start(self.told)
        return link

    def with_key(self):
        """A link whose page has joined before, and that page's key."""
        key = os.urandom(32)
        self.keys.put(PAGE, written(key))
        return self(), key


@pytest.fixture
def links(tmp_path):
    made = Links(tmp_path / "leafpeek")
    yield made
    for link in made.made:
        link.close()


def asked(lines, path="/"):
    """What a browser sends for a connection, with these lines."""
    return "\r\n".join([f"GET {path} HTTP/1.1", *lines, "Upgrade: websocket", "Connection: Upgrade", "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==", "Sec-WebSocket-Version: 13", "", ""]).encode()


def knock(port, lines, path="/"):
    """Asks for a connection with these lines of its own, and gives the whole answer."""
    with socket.create_connection((HERE, port), timeout=SOON) as sock:
        sock.sendall(asked(lines, path))
        found = b""
        while b"\r\n\r\n" not in found or b" 101 " not in found:
            more = sock.recv(4096)
            if not more:
                break
            found += more
    return found.decode()


# the proofs


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda e: f"{e['address']} {e['port']}")
def test_the_proofs_and_the_key_are_those_of_the_examples(example):
    """Criterion 4."""
    secret = page_link.base64.urlsafe_b64decode(example["secret"] + "=")
    for word in ("overlay", "page", "key"):
        assert proof(secret, word, example["address"], example["port"], example["n"], example["m"]) == example[word]
    assert len({example[word] for word in ("overlay", "page", "key")}) == 3


def test_a_proof_holds_the_port():
    """Criterion 23."""
    first, second = EXAMPLES[:2]
    assert {**first, "port": 0} | {w: 0 for w in ("overlay", "page", "key")} == {**second, "port": 0} | {w: 0 for w in ("overlay", "page", "key")}
    assert all(first[word] != second[word] for word in ("overlay", "page", "key"))


# before a connection is one


@pytest.mark.parametrize("host, origin, path", [
    (None, "Origin: https://evil.example", "/"),
    (None, "Origin: https://example.org.evil.example", "/"),
    (None, "Origin: http://example.org", "/"),
    (None, "Origin: https://example.org:8443", "/"),
    (None, "Origin: null", "/"),
    (None, "X-Origin: https://example.org", "/"),  # none
    (None, f"Origin: {PAGE}\r\nOrigin: https://evil.example", "/"),
    (None, f"Origin: https://evil.example\r\nOrigin: {PAGE}", "/"),
    ("Host: evil.example:{port}", f"Origin: {PAGE}", "/"),
    ("Host: localhost:{port}", f"Origin: {PAGE}", "/"),
    ("Host: 127.0.0.1", f"Origin: {PAGE}", "/"),
    ("Host: 127.0.0.1:1", f"Origin: {PAGE}", "/"),
    ("X-Host: 127.0.0.1:{port}", f"Origin: {PAGE}", "/"),  # none
    ("Host: 127.0.0.1:{port}\r\nHost: evil.example", f"Origin: {PAGE}", "/"),
    (None, f"Origin: {PAGE}", "/view"),
    (None, f"Origin: {PAGE}", "/?a=1"),
])
def test_only_the_page_itself_gets_a_connection(links, host, origin, path):
    """Criterion 1. The answer says nothing: not what listens there, nor for which page."""
    link, _ = links.with_key()
    answer = knock(link.port, [(host or "Host: 127.0.0.1:{port}").format(port=link.port), origin], path)
    assert answer.startswith("HTTP/1.1 403 ") and answer.endswith("\r\n\r\nNot allowed.\n")
    assert not [word for word in (PAGE, "example", "leafpeek", "websockets", "python", "server:") if word in answer.lower()]
    assert links.told.rest() == []


def test_the_page_itself_gets_one(links):
    """The other half of the test above: what differs there is why it is refused."""
    link, _ = links.with_key()
    assert knock(link.port, [f"Host: 127.0.0.1:{link.port}", f"Origin: {PAGE}"]).startswith("HTTP/1.1 101 ")


# joining


def test_a_page_joins_by_the_code_and_comes_back_by_the_key(links):
    link = links(code=True)
    page = Page(link, links.code.secret, "code").join()
    key = page.made("key")
    assert links.told.next() == ("joined", None) and written(links.keys.get(PAGE)) == key and links.code.used
    page.leave()
    assert links.told.next() == ("gone", None)
    Page(link, links.keys.get(PAGE)).join()
    assert links.told.next() == ("joined", None) and written(links.keys.get(PAGE)) == key  # the same from now on


def test_the_address_brings_the_code_behind_the_hash():
    code = Code(0)
    assert code.address(PAGE) == f"{PAGE}/#/overlay/{written(code.secret)}" and Code(0).secret != code.secret


def test_a_code_works_once(links):
    """Criterion 5."""
    link = links(code=True)
    code = links.code.secret
    Page(link, code, "code").join()
    links.told.next()
    kept = links.file.read_bytes()
    again = Page(link, code, "code").greet()
    assert again.answer["proof"] != again.made("overlay")  # the overlay does not show any more that it knew the code
    assert again.prove().last_words() == []
    assert links.told.rest() == [] and links.file.read_bytes() == kept


def test_of_two_that_greet_with_one_code_only_the_first_joins(links):
    link = links(code=True)
    first, second = (Page(link, links.code.secret, "code").greet() for _ in range(2))
    assert first.answer["proof"] == first.made("overlay") and second.answer["proof"] == second.made("overlay")
    assert first.prove().hear()["type"] == "joined"
    kept = links.file.read_bytes()
    assert second.prove().last_words() == [] and links.file.read_bytes() == kept
    assert links.told.rest() == [("joined", None)]


@pytest.mark.parametrize("greeted", [False, True], ids=["before the greeting", "after it"])
def test_a_code_is_too_old_after_10_minutes(links, greeted):
    """Criterion 5."""
    link = links(code=True)
    page = Page(link, links.code.secret, "code")
    if greeted:
        page.greet()
    links.clock.now += CODE_LASTS
    if not greeted:
        page.greet()
    assert page.prove().last_words() == [] and links.told.rest() == [] and not links.file.exists()


def test_a_code_still_works_just_before(links):
    link = links(code=True)
    links.clock.now += CODE_LASTS - 1
    Page(link, links.code.secret, "code").join()


def test_a_key_that_another_joining_replaced_while_its_page_greeted_is_refused(links):
    link, old = links.with_key()
    page = Page(link, old).greet()
    links.keys.put(PAGE, written(os.urandom(32)))
    assert page.prove().last_words() == [] and links.told.rest() == []


def test_a_key_that_cannot_be_saved_joins_nobody_and_leaves_the_code(links, monkeypatch, caplog):
    link = links(code=True)

    def full(*_):
        raise OSError(errno.ENOSPC, "No space left on device")

    with monkeypatch.context() as broken:
        broken.setattr(page_link, "write_private", full)
        assert Page(link, links.code.secret, "code").greet().prove().last_words() == []
    assert links.told.rest() == [("not saved", None)] and "No space left on device" in caplog.text
    Page(link, links.code.secret, "code").join()


# proofs that are wrong


@pytest.fixture
def earlier(links):
    """A page's key, a proof that was right once, and a link on which nobody is now."""
    link, key = links.with_key()
    page = Page(link, key).join()
    right = page.made("page")
    page.leave()
    assert [links.told.next()[0] for _ in range(2)] == ["joined", "gone"]
    return link, key, right


WRONG = {
    "of random bytes": lambda page, right: written(os.urandom(32)),
    "the overlay's own": lambda page, right: page.answer["proof"],
    "of an earlier connection": lambda page, right: right,
    "with the word overlay": lambda page, right: page.made("overlay"),
    "with the word key": lambda page, right: page.made("key"),
    "for another port": lambda page, right: page.made("page", port=8774),
    "for another page": lambda page, right: page.made("page", address="https://evil.example"),
    "with other random bytes of the page": lambda page, right: page.made("page", n=written(bytes(32))),
    "with other random bytes of the overlay": lambda page, right: page.made("page", m=written(bytes(32))),
    "with another secret": lambda page, right: page.made("page", secret=bytes(32)),
    "cut short": lambda page, right: page.made("page")[:-1],
    "with an =": lambda page, right: page.made("page") + "=",
    "that is empty": lambda page, right: " ",
    "that is no text": lambda page, right: 7,
    "that is no ASCII": lambda page, right: "\ud800" * 43,
}


@pytest.mark.parametrize("wrong", WRONG)
def test_a_wrong_proof_ends_the_connection_and_nothing_is_drawn(links, earlier, wrong, caplog):
    """Criteria 2 and 23. A view sent right behind the proof is not taken either."""
    link, key, right = earlier
    page = Page(link, key).greet()
    page.prove(WRONG[wrong](page, right))
    try:
        page.say({"type": "view", "view": VIEW})
    except ConnectionClosed:
        pass  # it had ended already
    assert page.last_words() == [] and links.told.rest() == [] and FAILED not in caplog.text
    Page(link, key).join()  # and the page itself still can


@pytest.mark.parametrize("instead", [{"type": "view", "view": VIEW}, {"type": "same"}, {"type": "proof"}, {"type": "hello"}, [], 7, "no JSON", "", b"{}", "[" * 1_000_000, {"type": "proof", "proof": ["a"]}],
                         ids=lambda given: repr(given)[:30])
def test_anything_else_than_a_proof_ends_the_connection(links, earlier, instead, caplog):
    link, key, _ = earlier
    page = Page(link, key).greet()
    page.say(instead)
    assert page.last_words() == [] and links.told.rest() == [] and FAILED not in caplog.text


@pytest.mark.parametrize("changed", [{"type": "proof"}, {"link": None}, {"link": "1"}, {"link": True}, {"by": "name"}, {"by": ["key"]}, {"n": None}, {"n": "short"}, {"n": "a" * 44},
                                     {"n": "a" * 42 + "\n"}, {"n": "a" * 43 + "\n"}, {"n": 7}], ids=repr)
def test_a_wrong_greeting_gets_no_answer(links, earlier, changed):
    link, key, _ = earlier
    page = Page(link, key)
    page.say({**page.hello, **changed})
    assert page.last_words() == [] and links.told.rest() == []


@pytest.mark.parametrize("by, code", [("key", False), ("code", False), ("key", True)])
def test_who_has_no_secret_cannot_tell_whether_the_overlay_has_one(links, by, code):
    """No page has ever joined, or no code waits: the greeting looks as ever, and its proof is one that nobody can make."""
    link = links(code=code)
    secret = bytes(32)
    page = Page(link, secret, by).greet()
    assert set(page.answer) == {"type", "link", "m", "proof"} and page_link.is_written(page.answer["proof"]) and page.answer["proof"] != page.made("overlay")
    assert page.prove().last_words() == [] and links.told.rest() == []


def test_a_failed_joining_leaves_the_old_key(links):
    """Criterion 5."""
    key = os.urandom(32)
    links.keys.put(PAGE, written(key))
    links.keys.put("https://other.example", written(bytes(32)))
    link = links(code=True)
    assert Page(link, bytes(32), "code").greet().prove().last_words() == []
    assert links.keys.get(PAGE) == key and not links.code.used
    Page(link, key).join()  # the old page can come while the code waits
    Page(link, links.code.secret, "code").join()
    assert links.keys.get(PAGE) != key and links.keys.get("https://other.example") == bytes(32)


@pytest.mark.parametrize("silent", ["from the start", "after the connection", "after the greeting"])
def test_who_proves_nothing_in_time_is_out(links, monkeypatch, silent):
    """Criterion 2. The time is made short here; that it is 5 seconds is what the constant says."""
    assert page_link.WITHIN == 5
    monkeypatch.setattr(page_link, "WITHIN", 0.3)
    link, key = links.with_key()
    if silent == "from the start":
        with socket.create_connection((HERE, link.port), timeout=SOON) as sock:
            assert sock.recv(100) == b""
    else:
        page = Page(link, key)
        if silent == "after the greeting":
            page.greet()
        assert page.last_words() == []
    assert links.told.rest() == []


@pytest.fixture
def moment(monkeypatch):
    """The time from which the link counts the seconds to prove oneself. It stands still until the test moves it."""
    clock = FakeClock()
    monkeypatch.setattr(page_link, "time", SimpleNamespace(monotonic=clock))
    return clock


def test_the_seconds_count_for_the_whole_joining_and_not_for_each_message(links, moment):
    link, key = links.with_key()
    slow = Page(link, key)
    moment.now += page_link.WITHIN - 1
    slow.greet()  # just in time, which gives it no new seconds
    moment.now += 1
    later = Page(link, key)  # its coming also makes the link look at the time
    assert slow.last_words() == [] and list(link._unproved.values()) == [moment.now + page_link.WITHIN]
    later.join()
    assert links.told.rest() == [("joined", None)]


def test_who_never_reads_the_answers_is_out_in_time_and_the_page_joins(links, moment, monkeypatch):
    """Pings without end, whose answers nobody reads: the package's thread then hangs while it sends, and holds the connection's lock."""
    monkeypatch.setattr(page_link, "WITHIN", 0.5)  # how long the link waits before it looks at the time again
    monkeypatch.setattr(page_link, "TAKING", 600)  # so that the threads hang until the cut
    link, key = links.with_key()
    ping = b"\x89\xfd" + bytes(4) + b"x" * 125
    held = []
    for _ in range(page_link.UNPROVED):
        sock = socket.create_connection((HERE, link.port), timeout=0.5)
        sock.sendall(asked([f"Host: {HERE}:{link.port}", f"Origin: {PAGE}"]))
        assert b" 101 " in sock.recv(4096)
        with pytest.raises(TimeoutError):
            while True:
                sock.sendall(ping * 500)
        held.append(sock)
    with socket.create_connection((HERE, link.port), timeout=SOON) as fifth:
        assert fifth.recv(100) == b""  # they hold all the places
    moment.now += page_link.WITHIN
    waiting.until(lambda: not link._open, SOON, "the four connections did not end, which nothing tells: they are held open and unread here")
    Page(link, key).join()
    assert links.told.rest() == [("joined", None)]
    for sock in held:
        sock.close()


def test_the_places_are_free_in_time_even_where_a_cut_ends_nothing(links, moment, monkeypatch, caplog):
    """And a proof that comes after its time joins nobody, though it is right."""
    monkeypatch.setattr(page_link, "WITHIN", 0.5)
    link, key = links.with_key()
    late = [Page(link, key).greet() for _ in range(page_link.UNPROVED)]
    with monkeypatch.context() as system:
        system.setattr(page_link, "cut", lambda connection: None)
        moment.now += page_link.WITHIN
        waiting.until(lambda: not link._unproved, SOON, "the places are not free, which nothing tells")
    assert len(link._open) == page_link.UNPROVED and late[0].prove().last_words() == [] and links.told.rest() == [] and FAILED not in caplog.text
    Page(link, key).join()


def silent(link):
    """Programs that hold a connection and say nothing more: one has sent nothing, one half a request, and one has a connection but no proof."""
    whole = asked([f"Host: {HERE}:{link.port}", f"Origin: {PAGE}"])
    held = [socket.create_connection((HERE, link.port), timeout=SOON) for _ in range(3)]
    held[1].sendall(whole[:20])
    held[2].sendall(whole)
    assert b" 101 " in held[2].recv(4096)
    waiting.until(lambda: len(link._open) == 3, SOON, "the connections are not there, which nothing tells")
    return held


def ends(link, seconds=SOON):
    """Closes the link, on a thread of its own so that a link that hangs fails the test and no more. Whether it was in time."""
    closing = threading.Thread(target=link.close, daemon=True)
    closing.start()
    closing.join(seconds)
    return not closing.is_alive() and not link._open


def test_the_overlay_ends_in_time_while_others_say_nothing(links):
    """On Windows a socket that is shut down wakes nobody who waits to read from it."""
    link, _ = links.with_key()
    held = silent(link)
    try:
        assert ends(link)
    finally:
        for sock in held:
            sock.close()


def test_no_thread_and_no_socket_is_left_of_who_says_nothing_once_the_time_is_over(links, moment, monkeypatch):
    """Else a program could pile them up, a few more every 5 seconds."""
    monkeypatch.setattr(page_link, "WITHIN", 0.5)  # how long the link waits before it looks at the time again
    link, _ = links.with_key()
    before, held, ours = threading.active_count(), [], []
    try:
        for _ in range(4):
            held += silent(link)
            ours += [connection.socket for connection in link._open]
            assert threading.active_count() > before
            moment.now += page_link.WITHIN
            waiting.until(lambda: not link._open and threading.active_count() <= before, SOON, "something of the connections is left, which nothing tells")
        assert len(ours) == 12 and all(sock.fileno() < 0 for sock in ours)
    finally:
        for sock in held:
            sock.close()


def test_the_package_still_has_what_cut_wakes_its_reading_thread_with(links):
    """For whoever raises the version of `websockets`. `shutdown_notifier` is an inner part of the package: its reading thread waits for what is written there, beside
    the socket. On Windows nothing else ends that thread while the other side says nothing. If this fails, look in the package's `sync/connection.py` for what
    `close_socket` wakes `recv_events` with now, use that in `cut`, and run this file on Windows: the tests of those who say nothing hold it."""
    link, key = links.with_key()
    page = Page(link, key).join()
    connection = link._current._connection
    assert isinstance(connection.shutdown_notifier, socket.socket)
    ours, theirs = socket.socketpair()
    with ours, theirs:
        theirs.settimeout(SOON)
        page_link.cut(SimpleNamespace(socket=ours))  # without that part it does what it can, and raises nothing
        assert theirs.recv(1) == b""
    page_link.cut(connection)
    page.last_words()
    waiting.until(lambda: not link._open, SOON, "the connection did not end, which nothing tells")
    page_link.cut(connection)  # nor once all of it is closed


def test_a_connection_that_is_cut_while_it_is_being_made_ends(links, monkeypatch):
    link, _ = links.with_key()
    making, go_on = threading.Event(), threading.Event()
    begin = link._library.ServerConnection.__init__

    def slowly(self, *given, **named):
        making.set()
        go_on.wait(SOON)
        begin(self, *given, **named)

    monkeypatch.setattr(link._library.ServerConnection, "__init__", slowly)
    with socket.create_connection((HERE, link.port), timeout=SOON):
        assert making.wait(SOON)
        closing = threading.Thread(target=link.close, daemon=True)
        closing.start()
        waiting.until(lambda: link._server.socket.fileno() < 0, SOON, "the link does not close, which nothing tells")  # after its cuts
        go_on.set()
        closing.join(SOON)
        assert not closing.is_alive() and not link._open


def test_only_four_at_once_may_have_proved_nothing(links, monkeypatch):
    monkeypatch.setattr(page_link, "WITHIN", 600)  # so that none of them ends for want of time
    link, key = links.with_key()
    joined = Page(link, key).join()  # does not count
    unproved = [Page(link, key).greet() for _ in range(4)]
    with socket.create_connection((HERE, link.port), timeout=SOON) as fifth:
        assert fifth.recv(100) == b""  # closed unanswered
    unproved[0].leave()
    joined.say({"type": "nothing"})
    assert [links.told.next()[0] for _ in range(2)] == ["joined", "nothing"]


# once a page has joined


def test_what_a_page_says_is_told_and_what_the_overlay_says_is_sent(links):
    link, key = links.with_key()
    link.send({"type": "text_size", "size": 1.0})  # no page is there: it goes nowhere, and is not kept
    page = Page(link, key).greet()
    link.send({"type": "text_size", "size": 1.1})  # nor does one that has not proved itself get it
    assert page.prove().hear()["type"] == "joined"
    for message in ({"type": "view", "view": VIEW}, {"type": "same"}, {"type": "of a later version", "more": 1}, {"type": "view", "view": "no view"}, {"no": "type"}, {"type": "nothing"}):
        page.say(message)
    assert [links.told.next() for _ in range(4)] == [("joined", None), ("view", VIEW), ("same", None), ("nothing", None)]
    link.send({"type": "text_size", "size": 1.2})
    assert page.hear() == {"type": "send", "message": {"type": "text_size", "size": 1.2}}
    page.leave()
    assert links.told.next() == ("gone", None)


@pytest.mark.parametrize("sent", ["no JSON", "[]", b'{"type": "same"}', json.dumps({"type": "view", "view": {"text": "x" * 2**20}})], ids=["no JSON", "a list", "bytes", "over 1 MB"])
def test_what_is_no_message_ends_the_connection(links, sent):
    link, key = links.with_key()
    page = Page(link, key).join()
    page.say(sent)
    assert page.last_words() == [] and [links.told.next()[0] for _ in range(2)] == ["joined", "gone"]


@pytest.mark.parametrize("word", ["NaN", "Infinity", "-Infinity", "1e999", "-1e999"])
@pytest.mark.parametrize("where", ['{"type": "view", "view": {"scale": %s, "plugins": []}}', '{"type": "view", "view": {"scale": 2, "plugins": [], "minimap_right": [%s]}}'], ids=["scale", "deep"])
def test_a_number_that_is_none_is_no_message(links, word, where):
    link, key = links.with_key()
    page = Page(link, key).join()
    page.say(where % word)
    assert page.last_words() == [] and [links.told.next()[0] for _ in range(2)] == ["joined", "gone"]


GOOD = {"scale": 2, "picture": [2732, 1592], "plugins": [{}] * 200}


@pytest.mark.parametrize("other", [{}, {"scale": 1.25}, {"scale": 1}, {"picture": None}, {"picture": [7680, 4320.5]}, {"plugins": []}], ids=repr)
def test_a_view_that_can_be_drawn_fits(other):
    assert page_link.fits({**GOOD, **other})
    assert page_link.fits({key: value for key, value in GOOD.items() if key != "picture"})


@pytest.mark.parametrize("other", [
    {"scale": 0}, {"scale": -1}, {"scale": 1e-9}, {"scale": 1e300}, {"scale": 10**4000}, {"scale": True}, {"scale": "2"}, {"scale": None}, {"scale": float("nan")}, {"scale": float("inf")},
    {"picture": [0, 0]}, {"picture": [-5, 5]}, {"picture": [1e9, 5]}, {"picture": [5, 10**4000]}, {"picture": [5]}, {"picture": [5, 5, 5]}, {"picture": 5}, {"picture": "55"}, {"picture": []},
    {"picture": [5, float("nan")]}, {"plugins": [{}] * 201}, {"plugins": None}, {"plugins": {}},
], ids=lambda other: repr(other)[:40])
def test_any_other_does_not(other):
    assert not page_link.fits({**GOOD, **other})
    assert not page_link.fits({key: value for key, value in GOOD.items() if key not in other}) or "picture" in other


def test_a_view_that_does_not_fit_is_passed_over_and_logged_once(links, caplog):
    link, key = links.with_key()
    page = Page(link, key).join()
    for view in ({**VIEW, "scale": 1e300}, {**VIEW, "plugins": [{}] * 201}, {}, "no view"):
        page.say({"type": "view", "view": view})
    page.say({"type": "view", "view": VIEW})
    assert [links.told.next() for _ in range(2)] == [("joined", None), ("view", VIEW)]
    assert caplog.text.count("a view was passed over") == 1


def test_a_view_of_nearly_one_megabyte_arrives(links):
    link, key = links.with_key()
    big = {**VIEW, "text": "x" * (2**20 - 200)}
    Page(link, key).join().say({"type": "view", "view": big})
    assert links.told.next()[0] == "joined" and links.told.next() == ("view", big)


def hanging(links):
    """A link whose page has joined and then reads nothing more, while the overlay's thread hangs in the middle of a message to it."""
    link, key = links.with_key()
    page = Page(link, key).join()
    assert links.told.next() == ("joined", None)
    ours = link._current._connection.socket
    page.socket.recv_flow_control.acquire()  # what the package itself holds while its page has too much to read
    for _ in range(2):  # far more than the system keeps for a page that does not read. Windows can take the first one whole, but no more after it
        link.send({"type": "send", "text": "x" * 2**24})
    theirs = page.socket.socket
    # Some of it has come, and the system takes no more of it. On a busy computer the overlay can have given up by then.
    waiting.until(lambda: ours.fileno() < 0 or select.select([theirs], [], [], 0)[0] and not select.select([], [ours], [], 0)[1], SOON, "the message does not hang, which nothing tells")
    return link, page


def released(page):
    """Ends the page's own threads."""
    page.socket.recv_flow_control.release()
    page.leave()


@pytest.mark.parametrize("more", [0, page_link.WAITING + 1], ids=["nothing more is sent", "too many messages wait"])
def test_a_page_that_reads_nothing_more_is_gone_in_time(links, more):
    """On Windows a cut wakes nobody who hangs while sending, so the sending has a time limit of its own."""
    link, page = hanging(links)
    try:
        for _ in range(more):
            link.send({"type": "text_size", "size": 1})
        assert links.told.next() == ("gone", None)
        waiting.until(lambda: not link._open, SOON, "the connection did not end, which nothing tells")
    finally:
        released(page)


def test_the_overlay_ends_in_time_while_a_page_reads_nothing(links):
    link, page = hanging(links)
    try:
        assert ends(link)
    finally:
        released(page)


def test_the_overlay_does_not_wait_long_for_a_page_that_does_not_answer(links):
    link, key = links.with_key()
    page = Page(link, key).join()
    page.socket.recv_flow_control.acquire()  # it reads nothing, so it does not agree to the end
    try:
        assert ends(link, 4)
    finally:
        released(page)


def test_the_page_that_joins_last_takes_over_and_the_first_is_told(links):
    """Criterion 10."""
    link, key = links.with_key()
    first = Page(link, key).join()
    second = Page(link, key).join()
    assert first.last_words() == [{"type": "replaced"}]
    waiting.until(lambda: len(link._open) == 1, SOON, "the overlay's side of the first connection did not end, which nothing tells")
    second.say({"type": "view", "view": VIEW})
    assert [links.told.next() for _ in range(3)] == [("joined", None), ("joined", None), ("view", VIEW)]  # and no "gone" of the first
    link.send({"type": "text_size", "size": 1})
    assert second.hear()["type"] == "send"


def test_nothing_of_a_page_counts_once_another_took_over(links, monkeypatch):
    """Its last messages can still arrive while it is being told."""
    link, key = links.with_key()
    put = page_link._Page.put
    monkeypatch.setattr(page_link._Page, "put", lambda self, message: message != {"type": "replaced"} and put(self, message))  # so the first is never told, and stays
    first, second = Page(link, key), Page(link, key)
    for page in (first, second):
        page.greet().prove()
        assert links.told.next() == ("joined", None)
    first.say({"type": "view", "view": {**VIEW, "of": "the first"}})
    first.leave()
    second.say({"type": "view", "view": VIEW})
    assert links.told.next() == ("view", VIEW) and links.told.rest() == []


def test_a_page_that_reads_nothing_is_cut_off_and_holds_nothing_up(links):
    """A click is handed over on the thread that draws, which never waits."""
    link, key = links.with_key()
    Page(link, key).join()  # it hears no more from here on
    assert links.told.next()[0] == "joined"
    click = {"type": "click", "text": "x" * 200_000}
    begun = time.monotonic()
    for _ in range(1000):
        link.send(click)
        if link._current is None:
            break
    assert links.told.next() == ("gone", None) and time.monotonic() - begun < SOON


@pytest.mark.parametrize("number, told", [(2, "overlay too old"), (0, "page too old")])
@pytest.mark.parametrize("by", ["code", "key"])
def test_another_number_of_the_connection_is_told_after_the_proof_and_joins_nobody(links, number, told, by):
    """Criterion 16."""
    key = os.urandom(32)
    links.keys.put(PAGE, written(key))
    link = links(code=True)
    secret = links.code.secret if by == "code" else key
    assert Page(link, bytes(32), by, number).greet().prove().last_words() == [] and links.told.rest() == []  # a stranger puts no notice on the game
    page = Page(link, secret, by, number).greet()
    assert page.answer["link"] == 1 and page.answer["proof"] == page.made("overlay")
    page.prove()
    page.say({"type": "view", "view": VIEW})
    assert page.last_words() == [] and links.told.rest() == [(told, None)]
    assert links.keys.get(PAGE) == key and not links.code.used


def test_another_number_says_nothing_while_a_fitting_page_is_there(links):
    link, key = links.with_key()
    page = Page(link, key).join()
    assert Page(link, key, number=2).greet().prove().last_words() == []
    page.say({"type": "same"})
    assert [links.told.next()[0] for _ in range(2)] == ["joined", "same"]


def test_closing_sends_what_waits_and_gives_the_port_back(links):
    link, key = links.with_key()
    page, silent = Page(link, key).join(), Page(link, key).greet()
    sent = [{"number": number, "text": "x" * 100_000} for number in range(50)]  # so many that they still wait when it closes
    for message in sent:
        link.send(message)
    reading = threading.Thread(target=lambda: heard.extend(page.last_words()), daemon=True)
    heard = []
    reading.start()
    link.close()
    reading.join(SOON)
    assert not reading.is_alive() and heard == [{"type": "send", "message": message} for message in sent] and silent.last_words() == []
    with pytest.raises(ConnectionRefusedError):
        socket.create_connection((HERE, link.port), timeout=SOON)


def test_an_overlay_whose_port_fails_says_so_and_keeps_the_page_that_is_there(links, caplog):
    """The package stops for good at the first error of `accept`, as when the system has no more open files to give."""
    link, key = links.with_key()
    page = Page(link, key).join()
    assert links.told.next() == ("joined", None)

    class Failing:
        close = link._sock.close

        def accept(self):
            raise OSError(errno.EMFILE, "Too many open files")

    link._server.socket = Failing()
    knocking = None
    with contextlib.suppress(ConnectionError):  # the port can close while it is being asked
        knocking = socket.create_connection((HERE, link.port), timeout=SOON)
    assert links.told.next() == ("deaf", None) and caplog.text.count("takes no connections any more") == 1
    if knocking is not None:
        knocking.close()
    with pytest.raises(ConnectionRefusedError):
        socket.create_connection((HERE, link.port), timeout=SOON)
    page.say({"type": "view", "view": VIEW})
    assert links.told.next() == ("view", VIEW)


def test_closing_is_no_failure_of_the_port(links, caplog):
    link = links()
    link.close()
    assert links.told.rest() == [] and "takes no connections" not in caplog.text


# what is written down


def test_neither_code_nor_key_is_logged_or_shown(links, caplog):
    """Also with everything logged that any package logs. A traceback shows no values, so the texts of what is logged and `repr` are all there is."""
    caplog.set_level(logging.DEBUG)
    logging.getLogger("websockets").setLevel(logging.DEBUG)
    try:
        link = links(code=True)
        code = links.code.secret
        assert Page(link, bytes(32), "code").greet().prove().last_words() == []
        page = Page(link, code, "code").join()
        key = links.keys.get(PAGE)
        page.say("no JSON")
        page.last_words()
        Page(link, key).join().leave()
    finally:
        logging.getLogger("websockets").setLevel(logging.NOTSET)
    mine = [record for record in caplog.records if not record.name.startswith("websockets.client")]  # the test's own end
    said = " ".join([*(record.getMessage() for record in mine), *map(repr, (link, links.code, links.keys, link._current)), str(vars(links.keys))])
    assert "the page has joined" in said and "its proof was wrong" in said
    for secret in (code, key):
        assert written(secret) not in said and repr(secret) not in said and secret.hex() not in said
    assert not [record for record in mine if record.name.startswith("websockets")]


def test_an_error_in_the_overlay_is_logged_by_its_name_alone(links, monkeypatch, caplog):
    link, key = links.with_key()

    def broken(self, *_):
        raise RuntimeError(f"it went wrong with {key!r}")

    monkeypatch.setattr(PageLink, "_join", broken)
    assert Page(link, key).greet().prove().last_words() == []
    assert "a connection with a page failed: RuntimeError" in caplog.text and "it went wrong" not in caplog.text


def test_whoever_knocks_again_and_again_does_not_fill_the_log(links, caplog):
    link, _ = links.with_key()
    for _ in range(3):
        knock(link.port, [f"Host: 127.0.0.1:{link.port}", "Origin: https://evil.example"])
    assert caplog.text.count("a connection was refused") == 1 and "evil" not in caplog.text


# the keys' file


@modes
def test_only_the_player_can_read_the_keys(links):
    links.file.parent.mkdir(parents=True)
    links.file.write_text("{}", encoding="utf-8")
    links.file.chmod(0o644)
    links.keys.put(PAGE, written(bytes(32)))
    assert links.file.stat().st_mode & 0o777 == 0o600
    assert [file.name for file in links.file.parent.iterdir()] == [links.file.name]


@pytest.mark.parametrize("damaged", ["", "{", "[]", "7", '{"https://example.org": 7}', '{"https://example.org": "short"}', "[" * 100_000, "\ufffe"], ids=lambda text: text[:20] or "empty")
def test_a_damaged_file_of_keys_knows_nobody_and_is_written_anew(links, damaged):
    links.file.parent.mkdir(parents=True)
    links.file.write_text(damaged, encoding="utf-8")
    assert links.keys.get(PAGE) is None
    links.keys.put(PAGE, written(bytes(32)))
    assert links.keys.get(PAGE) == bytes(32)


def test_a_damaged_file_of_keys_is_logged_once_in_a_run(links, caplog):
    links.file.parent.mkdir(parents=True)
    links.file.write_text("{", encoding="utf-8")
    link = links()
    for _ in range(3):
        assert Page(link, bytes(32)).greet().prove().last_words() == []
    assert caplog.text.count("overlay-page.json cannot be read") == 1


def test_what_an_overlay_that_was_stopped_while_writing_left_is_deleted_once_the_port_is_taken(links):
    links.keys.put(PAGE, written(bytes(32)))
    folder = links.file.parent
    left = ".overlay-page.json.0123456789abcdef.tmp"
    others = [".overlay-page.json.0123456789abcde.tmp", ".overlay-page.json.0123456789abcdeg.tmp", ".overlay-page.json.0123456789abcdef.tmp.old", "overlay-page.json.0123456789abcdef.tmp",
              ".overlay-page-json.0123456789abcdef.tmp", ".overlay.json.0123456789abcdef.tmp"]
    for name in (left, *others):
        (folder / name).write_text("a key", encoding="utf-8")
    first = links(start=False)
    with pytest.raises(OSError):
        PageLink(PAGE, links.keys, first.port)
    assert (folder / left).exists()  # whoever does not get the port deletes nothing: the other overlay may be writing
    first.start(links.told)
    assert sorted(file.name for file in folder.iterdir()) == sorted([*others, links.file.name]) and links.keys.get(PAGE) == bytes(32)


def test_what_is_deleted_has_the_name_that_writing_gives(links, monkeypatch):
    seen = []
    monkeypatch.setattr(page_link.os, "replace", lambda temporary, file: seen.append(temporary))  # as if it were stopped just before
    links.keys.put(PAGE, written(bytes(32)))
    assert seen[0].exists()
    links()
    assert not seen[0].exists()


def test_a_file_of_keys_that_cannot_be_read_is_not_written_over(links, monkeypatch):
    links.keys.put("https://other.example", written(bytes(32)))
    kept = links.file.read_bytes()

    def held(*_, **__):
        raise PermissionError(errno.EACCES, "Permission denied")

    with monkeypatch.context() as other_program:
        other_program.setattr(Path, "read_text", held)
        assert links.keys.get(PAGE) is None
        with pytest.raises(PermissionError):
            links.keys.put(PAGE, written(bytes(32)))
    assert links.file.read_bytes() == kept


# the port


def test_it_listens_on_this_computer_alone(links):
    assert links(start=False)._sock.getsockname()[0] == "127.0.0.1"


def test_a_second_overlay_does_not_get_the_port(links):
    """Criterion 11. On Windows this tries `platform.bind_alone`."""
    link, key = links.with_key()
    with pytest.raises(OSError):
        PageLink(PAGE, links.keys, link.port)
    Page(link, key).join()


@pytest.mark.parametrize("address", ["127.0.0.1", "0.0.0.0"])
def test_nor_does_an_overlay_get_the_port_of_another_program(links, address):
    if address == "0.0.0.0" and not platform.reuse_closing_ports():
        pytest.skip("Windows gives 127.0.0.1 alone to whoever asks for it alone, so all its connections come here")
    with socket.create_server((address, 0)) as other, pytest.raises(OSError):
        PageLink(PAGE, links.keys, other.getsockname()[1])


def test_no_other_program_gets_the_port_while_the_overlay_runs(links):
    """On Windows, `SO_REUSEADDR` would let another program in beside it; `platform.bind_alone` forbids that."""
    link, key = links.with_key()
    with socket.socket() as other:
        other.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        with pytest.raises(OSError):
            other.bind((HERE, link.port))
    Page(link, key).join()


# the page's address


@pytest.mark.parametrize("given, taken", [
    ("https://example.org", "https://example.org"),
    ("https://example.org/", "https://example.org"),
    ("HTTPS://Example.ORG:443/a/page?x=1#/overlay/secret", "https://example.org"),
    ("https://example.org:8443/x", "https://example.org:8443"),
    ("http://localhost:3000", "http://localhost:3000"),
    ("http://LOCALHOST:80/", "http://localhost"),
    ("http://127.0.0.1:3000/", "http://127.0.0.1:3000"),
    ("https://a-b.example.org.", "https://a-b.example.org."),
])
def test_an_address_is_cut_to_what_a_browser_writes_in_origin(given, taken):
    assert page_address(given) == taken


@pytest.mark.parametrize("given", [
    "", "example.org", "http://example.org", "http://example.com/#/overlay/secret", "http://localhost.example.org", "http://127.0.0.2", "ftp://example.org", "file:///secret", "javascript:secret",
    "https://", "https:///secret", "https://user:secret@example.org", "https://example.org@evil.example", "https://example.org\\@evil.example", "https://exa mple.org", "https://example.org\n",
    "https://exa\tmple.org", "https://ex\u00e4mple.org", "https://example.org:secret", "https://example.org:99999", "https://example.org:0", "https://[::1]", "https://[secret", "https://-a.org", "https://<b>.org",
])
def test_any_other_address_is_refused_in_one_line_that_does_not_repeat_it(given):
    """Criterion 12."""
    with pytest.raises(ValueError) as refused:
        page_address(given)
    line = str(refused.value)
    assert "\n" not in line and "https://" in line and "secret" not in line and "evil" not in line
