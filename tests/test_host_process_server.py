"""What a server says to `leafpeek host-process`, and what it answers (server part 1): a picture said again (`R`), checking and Start
(`S`), display messages that are answered (`D`), problems that say what they are about, and what the share page says of the browser (`B`)."""

from __future__ import annotations

import io
import itertools
import json
import logging
import os
import threading
import time
from pathlib import Path

import cv2
import numpy as np
import pytest

import waiting
from test_host_process import Running, buttons, end, start
from test_status_bar import frame_with
from unopenable import close_folder

import leafpeek
from leafpeek.builtin.status_bar import StatusBar
from leafpeek.engine.inputs import PushInput
from leafpeek.host import process
from leafpeek.host.process import Broken, Process, message, read_message

LARGEST_ASK = 2 ** 53 - 1
PLUGINS = Path(__file__).parent / "plugins"


def png(pixels):
    return cv2.imencode(".png", pixels)[1].tobytes()


def shade(value):
    return np.full((20, 30, 3), value, np.uint8)


class Talking:
    """`Process.handle` by itself, on a host that was never started. Each call gives the messages it wrote."""

    def __init__(self, folder, **more):
        self.frames, self.out = PushInput(), io.BytesIO()
        self.host = leafpeek.Host(self.frames, folder / "player", **more)
        self.process = Process(self.host, self.frames, self.out)

    def say(self, kind, content=b""):
        self.out.seek(0)
        self.out.truncate()
        self.process.handle(kind, content if isinstance(content, bytes) else json.dumps(content).encode())
        self.out.seek(0)
        written = []
        while (one := read_message(self.out)) is not None:
            written.append((one[0].decode(), json.loads(one[1])))
        return written


@pytest.fixture
def talking(tmp_path):
    found = Talking(tmp_path)
    yield found
    found.host._plugins.close()


CLICK = {"type": "click", "plugin": "debugger", "id": "x"}


@pytest.mark.parametrize("ask", [0, 7, LARGEST_ASK])
def test_an_asked_message_is_answered_whether_it_is_taken_or_refused(talking, ask):
    """C4."""
    assert talking.say(b"M", {"ask": ask, "message": CLICK}) == [("D", {"ask": ask, "taken": True})]
    assert talking.say(b"M", {"ask": ask, "message": {**CLICK, "plugin": "nobody"}}) == [("D", {"ask": ask, "taken": False, "reason": "there is no plugin 'nobody'"})]
    for refused in (None, [], 5, "x", {}, {"type": "start"}):
        assert talking.say(b"M", {"ask": ask, "message": refused}) == [("D", {"ask": ask, "taken": False, "reason": f"a display cannot send {refused!r}"})]
    assert talking.host._messages.qsize() == 1  # only what was taken reached the host


@pytest.mark.parametrize("ask", [True, False, None, 5.0, -1, "5", LARGEST_ASK + 1, [1], 10 ** 400])
def test_what_is_not_an_ask_number_gets_an_e_without_one(talking, ask):
    """C5."""
    (kind, content), = talking.say(b"M", {"ask": ask, "message": CLICK})
    assert kind == "E" and set(content) == {"problem", "about"} and content["about"] == "M" and "ask" in content["problem"]
    assert talking.say(b"M", {"ask": 1, "message": CLICK}) == [("D", {"ask": 1, "taken": True})]


@pytest.mark.parametrize("content, ask", [({"message": CLICK}, None), ({"ask": 3}, 3), ({"ask": 3, "message": CLICK, "more": 1}, 3), ({"ask": 3, "massage": CLICK}, 3),
                                          (b'{"ask": 3, "message": ', None), (b'{"ask": 3, "message": ' + b"[" * 101 + b"]" * 101 + b"}", None), (b'{"ask": 3, "message": NaN}', None),
                                          (b'{"ask": 1e3, "message": {}}', None), (b"\xff\xfe\xff", None), (b"", None)],
                         ids=["no ask", "no message", "a third key", "another key", "broken", "nested", "NaN", "1e3", "not text", "empty"])
def test_an_asked_message_that_is_itself_wrong_gets_an_e(talking, content, ask):
    """C5."""
    (kind, answer), = talking.say(b"M", content)
    assert kind == "E" and answer["about"] == "M" and answer.get("ask") == ask and ("ask" in answer) == (ask is not None)
    assert talking.host._messages.empty()


def test_two_messages_with_one_ask_get_an_answer_each(talking):
    """C6."""
    assert [talking.say(b"M", {"ask": 4, "message": CLICK}) for _ in range(2)] == [[("D", {"ask": 4, "taken": True})]] * 2


def test_a_refusal_that_quotes_a_long_message_is_cut(talking):
    """C6."""
    long = {**CLICK, "plugin": "é" * 2_000_000}
    (_, refused), = talking.say(b"M", {"ask": 4, "message": long})
    (_, problem), = talking.say(b"M", long)
    for text in (refused["reason"], problem["problem"]):
        assert text.startswith("there is no plugin 'é") and text.endswith(" … (cut)") and len(text) <= 1010


def test_the_messages_of_today_get_today_s_answers(talking):
    """C7: only `about` is new, and a message with a `type` is never an asked one."""
    assert talking.say(b"P", png(shade(1))) == [] and talking.say(b"M", CLICK) == [] and talking.say(b"M", {**CLICK, "ask": 5}) == []
    assert talking.say(b"M", {**CLICK, "ask": 5, "message": 1}) == []
    assert talking.say(b"P", b"GIF89a") == [("E", {"problem": "a picture must be a PNG; others blur the game's letters", "about": "P"})]
    assert talking.say(b"M", {**CLICK, "plugin": "nobody"}) == [("E", {"problem": "there is no plugin 'nobody'", "about": "M"})]
    assert talking.say(b"M", [1]) == [("E", {"problem": "a display cannot send [1]", "about": "M"})]
    assert talking.say(b"M", {}) == [("E", {"problem": "a display cannot send {}", "about": "M"})]
    (kind, page), = talking.say(b"G", {"plugin": "debugger", "id": 7})
    assert kind == "G" and set(page) == {"id", "plugin", "html"} and page["id"] == 7
    assert talking.say(b"G", {"plugin": "nobody", "id": 8}) == [("G", {"id": 8, "plugin": "nobody", "problem": "there is no such page: 'nobody'"})]


def test_a_page_of_a_plugin_that_does_not_exist_is_refused_in_a_few_words_without_cleaning(tmp_path, monkeypatch):
    """Review round 1, point 1: the name is the player's, of any length."""
    talking = Talking(tmp_path, hide_computer=True)
    try:
        cleaned = []
        monkeypatch.setattr(talking.host, "for_player", lambda text: cleaned.append(text) or text)
        for name in ("/a" * 1_000_000, ["/a"] * 100_000, {"/a": 1}, None):
            (kind, answer), = talking.say(b"G", {"plugin": name, "id": 1})
            assert kind == "G" and answer["id"] == 1 and answer["problem"].startswith("there is no such page: ") and len(answer["problem"]) <= 1010
        (_, answer), = talking.say(b"G", b'{"id": 1, "plugin": ' + b"9" * 400 + b"e999}")
        assert len(answer["problem"]) <= 1010 and not cleaned
    finally:
        talking.host._plugins.close()


@pytest.mark.parametrize("wrong, named", [("a folder", "Error: "), ("not text", "UnicodeDecodeError: ")])
def test_the_operator_learns_why_a_page_cannot_be_read(tmp_path, caplog, wrong, named):
    """Review round 1, point 4: the whole error, once for each reason and not for each time a page asks."""
    page = tmp_path / "more" / "own" / "web" / "index.html"
    page.parent.mkdir(parents=True)
    (tmp_path / "more" / "own" / "plugin.yaml").write_text("title: Own\ncommand: [python, main.py]\n", encoding="utf-8")
    page.mkdir() if wrong == "a folder" else page.write_bytes(b"\xff\xfe")
    talking = Talking(tmp_path, plugins=[tmp_path / "more"], hide_computer=True)
    try:
        def warnings():
            return [record.getMessage() for record in caplog.records if "own" in record.getMessage() and record.levelname == "WARNING"]

        for _ in range(3):
            (_, answer), = talking.say(b"G", {"plugin": "own", "id": 1})
            assert answer["problem"].startswith("there is no such page: ") and str(tmp_path) not in answer["problem"]
        (told,) = warnings()
        assert named in told and str(page) in told
        page.rmdir() if wrong == "a folder" else page.unlink()
        page.write_text("<p>here", encoding="utf-8")
        assert talking.say(b"G", {"plugin": "own", "id": 1})[0][1]["html"] == "<p>here"
        page.write_bytes(b"\xff")
        talking.say(b"G", {"plugin": "own", "id": 1})
        assert len(warnings()) == 2
    finally:
        talking.host._plugins.close()


@pytest.mark.parametrize("where", ["found", "read"])
@pytest.mark.parametrize("raised", [PermissionError, RuntimeError, KeyError, ValueError])
def test_whatever_goes_wrong_with_a_page_is_answered_and_told_to_the_operator_once(tmp_path, monkeypatch, caplog, where, raised):
    """Review round 2, point 1: on Python 3.13, finding the page in a `web` folder that cannot be opened raises. That ended the process."""
    talking, place = Talking(tmp_path, hide_computer=True), tmp_path / "player" / "web"

    def fail(*_):
        raise PermissionError(13, "Permission denied", str(place)) if raised is PermissionError else raised(f"wrong in '{place}'")

    try:
        if where == "found":
            monkeypatch.setattr(talking.host, "page", fail)
        else:
            monkeypatch.setattr(process, "standalone", fail)
        for _ in range(3):
            (kind, answer), = talking.say(b"G", {"plugin": "debugger", "id": 1})
            assert (kind, answer["id"], answer["plugin"]) == ("G", 1, "debugger")
            assert answer["problem"].startswith("there is no such page: ") and "<folder>" in answer["problem"] and str(tmp_path) not in answer["problem"]
        (told,) = [record.getMessage() for record in caplog.records if record.levelname == "WARNING"]
        assert "debugger" in told and f"{raised.__name__}: " in told and str(place) in told
        caplog.clear()
        assert talking.say(b"G", {"plugin": "nobody", "id": 2}) == [("G", {"id": 2, "plugin": "nobody", "problem": "there is no such page: 'nobody'"})]
        assert not caplog.records  # a wrong name is not the operator's concern
    finally:
        talking.host._plugins.close()


@pytest.fixture
def own(tmp_path):
    """A host in a process with the plugin `own`, which has a page of its own; gives it and the page."""
    page = tmp_path / "more" / "own" / "web" / "index.html"
    page.parent.mkdir(parents=True)
    page.write_text("<p>here", encoding="utf-8")
    (tmp_path / "more" / "own" / "plugin.yaml").write_text("title: Own\ncommand: [python, main.py]\n", encoding="utf-8")
    talking = Talking(tmp_path, plugins=[tmp_path / "more"], hide_computer=True)
    yield talking, page
    talking.host._plugins.close()


def _own_page(talking):
    return next(p["own_page"] for p in talking.host.view()["plugins"] if p["name"] == "own")


@pytest.mark.parametrize("first", ["the view", "the page"])
def test_a_web_folder_that_cannot_be_opened_is_told_once_by_the_views_and_the_page_together(own, monkeypatch, caplog, first):
    talking, page = own
    close_folder(monkeypatch, page.parent)
    if first == "the view":
        assert _own_page(talking) is False
    for _ in range(3):
        (_, answer), = talking.say(b"G", {"plugin": "own", "id": 1})
        assert answer["problem"].startswith("there is no such page: ") and "html" not in answer
        assert _own_page(talking) is False
    (told,) = [r.getMessage() for r in caplog.records if r.levelname == "WARNING"]
    assert "PermissionError: " in told and str(page) in told


def test_views_between_do_not_make_a_page_that_is_found_but_not_read_be_told_again(own, caplog):
    talking, page = own
    page.write_bytes(b"\xff")
    for _ in range(3):
        assert "problem" in talking.say(b"G", {"plugin": "own", "id": 1})[0][1]
        assert _own_page(talking) is True
    assert len([r for r in caplog.records if r.levelname == "WARNING"]) == 1


LARGEST = 64 * 1024 * 1024 - 2000  # bytes of content in the largest message, less a little: the answer to a `G` says the name back


def filled(start, end):
    """The largest message there can be, of the sign that takes the longest to clean."""
    return (start + "/" * (LARGEST - len(start) - len(end)) + end).encode()


LARGE = {"G": lambda: filled('{"id": 1, "plugin": "', '"}'), "G that is no JSON": lambda: filled('{"plugin": "', ""), "M": lambda: filled('{"type": "click", "id": "x", "plugin": "', '"}'),
         "M asked": lambda: filled('{"ask": 1, "message": {"type": "click", "id": "x", "plugin": "', '"}}'), "S": lambda: filled('{"ask": 1, "', '": 1}'),
         "B": lambda: filled('{"ask": 1, "browser": "', ' on Win32"}'), "B refused": lambda: filled('{"ask": 1, "browser": ["', '"]}'),
         "P": lambda: filled("", ""), "R": lambda: filled("", "")}


@pytest.mark.timing
@pytest.mark.parametrize("kind", [*LARGE, "an error in the logs", "a text of the view"])
def test_the_largest_message_of_each_kind_does_not_hold_up_the_views(tmp_path, kind):
    """Review round 1, point 1: no other thread runs while a text is cleaned. A name of 10 MB held every view up for 26 seconds."""
    talking, stop, gaps = Talking(tmp_path, hide_computer=True), threading.Event(), []
    log = talking.host._open_log()

    def views():
        last = time.monotonic()
        while not stop.is_set():
            talking.host.view()
            now = time.monotonic()
            gaps.append(now - last)
            last = now

    content = LARGE[kind]() if kind in LARGE else "/" * LARGEST
    viewer = threading.Thread(target=views, daemon=True)
    viewer.start()
    try:
        if kind in LARGE:
            assert talking.say(kind[0].encode(), content)[0][0] in "GDE"
        elif kind == "an error in the logs":
            log.handle(logging.LogRecord("leafpeek", logging.ERROR, __file__, 1, "%s", (content,), (ValueError, ValueError(content), None)))
        else:
            talking.host._notice = content
            assert talking.host.view()["notice"].endswith(" … (cut)")
    finally:
        stop.set()
        waiting.held(viewer, 60, "the views ended")
        log.close()
        talking.host._plugins.close()
    assert max(gaps) < 2


def test_an_unknown_kind_still_ends_the_process(talking):
    """C8."""
    for kind in (b"X", b"D", b"E", b"V", b"r"):
        with pytest.raises(Broken):
            talking.say(kind)


@pytest.mark.parametrize("sent", [(0).to_bytes(4, "big"), (9).to_bytes(4, "big") + b"M{}", message(b"X", b"")], ids=["length 0", "cut short", "unknown kind"])
def test_what_ends_the_process_today_still_does_and_its_e_is_about_nothing(tmp_path, sent):
    """C8, with a real process."""
    running = Running(tmp_path)
    try:
        running.program.stdin.write(sent)
        running.program.stdin.close()
        assert set(running.wait_for(b"E")) == {"problem"}
        assert running.program.wait(10) == 2
    finally:
        end(running.program)


# `R`: the last picture again.

def test_a_picture_said_again_reaches_the_engine_as_the_same_one(talking):
    """C1."""
    stopped, picture = threading.Event(), shade(1)
    assert talking.say(b"P", png(picture)) == []
    seen = [talking.frames.next(stopped)]
    for _ in range(3):
        assert talking.say(b"R") == []
        seen.append(talking.frames.next(stopped))
    assert [one.again for one in seen] == [False, True, True, True]
    assert all(np.array_equal(one.pixels, picture) for one in seen)
    assert all(before.time < after.time for before, after in zip(seen, seen[1:]))


def test_without_a_picture_that_was_taken_there_is_nothing_to_say_again(talking):
    """C2."""
    def refused(content=b""):
        (kind, answer), = talking.say(b"R", content)
        return kind == "E" and set(answer) == {"problem", "about"} and answer["about"] == "R"

    stopped = threading.Event()
    assert refused()
    talking.say(b"P", png(shade(1)))
    assert refused(b"x") and talking.say(b"R") == []
    assert [talking.frames.next(stopped).again for _ in range(2)] == [False, True]
    assert talking.say(b"P", b"GIF89a")[0][0] == "E" and refused() and refused()
    assert talking.frames._waiting.empty()  # nothing older was repeated
    talking.say(b"P", png(shade(2)))
    assert talking.say(b"R") == []
    assert [(talking.frames.next(stopped).again) for _ in range(2)] == [False, True]


def test_a_picture_that_a_newer_one_overtook_can_be_said_again(talking):
    """`R` hands over the pixels that `PushInput.submit` returned, and it returns them also for a picture that was not kept."""
    with talking.frames._lock:  # a newer picture, numbered after this one, was unpacked first
        talking.frames._taken = 2
    assert talking.say(b"P", png(shade(3))) == [] and talking.frames._waiting.empty()
    assert talking.say(b"R") == []
    seen = talking.frames.next(threading.Event())
    assert np.array_equal(seen.pixels, shade(3)) and not seen.again  # the engine's first look at it


class Read:
    """An engine fed by the process's input, one observation at a time, with everything it told."""

    def __init__(self, folder, **more):
        self.talking = Talking(folder)
        self.engine = leafpeek.Engine(frames=self.talking.frames, helpers=["gains"], **more)
        self.events = self.engine.subscribe(("exp_received", "item_gained", "mesos_gained"))
        self.stopped = threading.Event()

    def say(self, kind, content=b""):
        assert self.talking.say(kind, content) == []
        seen = self.talking.frames.next(self.stopped)
        self.engine.process(seen)
        return seen


def test_a_picture_said_again_confirms_nothing_and_keeps_the_values_current(tmp_path):
    """C3: a level that rises is held until a second reading agrees."""
    read = Read(tmp_path)
    read.say(b"P", png(frame_with("level-40").pixels))
    rise = read.say(b"P", png(frame_with("level-41").pixels))
    for _ in range(5):
        last = read.say(b"R")
    values = read.engine.state.snapshot()
    assert values["level"].value == 40 and values["hp"].read_at == last.time > rise.time
    assert (read.engine.state.picture_time, read.engine.state.new_picture_time) == (last.time, rise.time)
    read.say(b"P", png(frame_with("level-41").pixels))
    assert read.engine.state.snapshot()["level"].value == 41
    read.talking.host._plugins.close()


def test_a_gain_message_in_a_picture_said_again_is_told_once(tmp_path):
    """C3. The picture without the message comes first: a message in an engine's very first picture is never told."""
    from test_browser_share import gain_picture
    read = Read(tmp_path, browser=True, font_set="windows")
    before = frame_with("level-41").pixels
    read.say(b"P", png(np.repeat(np.repeat(before, 2, 0), 2, 1)))
    read.say(b"P", gain_picture())
    for _ in range(5):
        read.say(b"R")
    assert [(event.kind, event.data["amount"]) for event in read.events.poll()] == [("exp_received", 18)]
    read.talking.host._plugins.close()


# The letters change (`PushInput.pictures_from`, which `B` sets) while the same picture is said again.

def bandit(font_set):
    """A game picture whose job, Bandit, is in the letters of this font set: the Mac's, as recorded, or Windows', pasted in from there."""
    pixels = frame_with("level-41").pixels.copy()
    if font_set == "windows":
        place, area = StatusBar().locate(pixels), StatusBar.areas["job"]
        job = cv2.imread(str(Path(__file__).parent / "fixtures" / "windows" / "job-bandit.png"))
        pixels[place.y + area.y:, place.x + area.x:][:job.shape[0], :job.shape[1]] = job
    return pixels


def clocked(read):
    """Every picture arrives a second after the one before it, without waiting for it."""
    times = itertools.count(100.0)
    read.talking.frames._clock = lambda: next(times)


def test_letters_that_change_there_and_back_tell_no_message_twice(tmp_path):
    from test_browser_share import gain_picture
    read = Read(tmp_path, browser=True)
    clocked(read)
    read.talking.frames.pictures_from = "windows"
    read.say(b"P", png(np.repeat(np.repeat(frame_with("level-41").pixels, 2, 0), 2, 1)))
    read.say(b"P", gain_picture())
    for computer in (None, "windows", "mac", "windows"):
        read.talking.frames.pictures_from = computer
        for _ in range(4):
            read.say(b"R")
    assert [event.data["amount"] for event in read.events.poll()] == [18]
    read.talking.host._plugins.close()


def test_a_picture_said_again_keeps_the_letters_it_was_first_read_with(tmp_path):
    read = Read(tmp_path)
    read.say(b"P", png(bandit("windows")))
    read.talking.frames.pictures_from = "windows"
    read.say(b"R")
    assert "job" not in read.engine.state.snapshot()  # as when it was first read
    read.say(b"P", png(bandit("windows")))
    assert read.engine.state.snapshot()["job"].value == "Bandit"
    read.talking.frames.pictures_from = "mac"
    last = read.say(b"R")
    assert read.engine.state.snapshot()["job"].read_at == last.time  # still current
    read.talking.host._plugins.close()


def test_letters_that_change_confirm_no_held_level(tmp_path):
    read = Read(tmp_path)
    read.say(b"P", png(frame_with("level-40").pixels))
    read.say(b"P", png(frame_with("level-41").pixels))
    for computer in ("windows", None, "mac"):
        read.talking.frames.pictures_from = computer
        read.say(b"R")
        assert read.engine.state.snapshot()["level"].value == 40
    read.talking.host._plugins.close()


def test_a_picture_the_engine_never_read_is_read_with_the_new_letters_when_said_again(tmp_path):
    """The engine was too slow for the picture: its repeat is the first look at it."""
    read = Read(tmp_path)
    read.say(b"P", png(frame_with("level-41").pixels))
    assert read.talking.say(b"P", png(bandit("windows"))) == []
    read.talking.frames._waiting.get_nowait()
    read.talking.frames.pictures_from = "windows"
    repeat = read.say(b"R")
    assert repeat.again is False and read.engine.state.snapshot()["job"].read_at == repeat.time
    read.talking.host._plugins.close()


# `B`: what the share page says about the browser.

WINDOWS, MAC, LINUX = "Google Chrome 159 on Win32", "Google Chrome 158 on MacIntel", "Google Chrome 159 on Linux x86_64"


@pytest.mark.parametrize("content, computer", [({"browser": WINDOWS}, "windows"), ({"browser": MAC}, "mac"), ({"browser": LINUX}, None), ({"browser": ""}, None),
                                               ({}, None), ({"surface": "window"}, None), ({"browser": WINDOWS, "surface": 5, "more": [1]}, "windows")])
@pytest.mark.parametrize("before", [None, "mac", "windows"])
def test_what_is_said_about_the_browser_names_the_computer_and_gets_no_answer(talking, content, computer, before):
    talking.frames.pictures_from = before  # each `B` replaces the last one whole
    for _ in range(2):
        assert talking.say(b"B", content) == [] and talking.frames.pictures_from == computer
    assert talking.say(b"B", {**content, "ask": 0}) == [("D", {"ask": 0, "taken": True})] and talking.frames.pictures_from == computer


@pytest.mark.parametrize("content, ask", [(b"", None), (b"{", None), (b"\xff", None), (b'{"browser": NaN}', None), (b"[" * 101 + b"]" * 101, None), ([], None),
                                          (WINDOWS, None), (None, None), ({"browser": 5}, None), ({"browser": None}, None), ({"browser": [WINDOWS]}, None),
                                          ({"browser": 5, "ask": 3}, 3), ({"browser": WINDOWS, "ask": "3"}, None), ({"browser": WINDOWS, "ask": True}, None),
                                          ({"browser": WINDOWS, "ask": None}, None), ({"ask": -1}, None)])
def test_a_wrong_message_about_the_browser_gets_an_e_and_changes_nothing(talking, content, ask):
    talking.say(b"B", {"browser": MAC})
    (kind, answer), = talking.say(b"B", content)
    assert kind == "E" and answer["about"] == "B" and answer.get("ask") == ask and ("ask" in answer) == (ask is not None)
    assert talking.frames.pictures_from == "mac"
    assert talking.say(b"P", png(shade(1))) == [] and talking.say(b"R") == []  # and it goes on


def test_the_browser_s_text_is_never_quoted_or_logged(talking, caplog):
    caplog.set_level(logging.DEBUG)
    text = "Fernmoss" * 100_000
    for content in ({"browser": f"{text} on Win32"}, {"browser": f"Chrome on {text}"}, {"browser": [text]}, {"browser": {text: text}}, [text], text, {"browser": text, "ask": text},
                    ('{"browser": "' + text).encode()):
        assert "Fernmoss" not in json.dumps(talking.say(b"B", content))
    assert "Fernmoss" not in caplog.text


def test_the_letters_follow_the_browser_from_the_next_picture_on(tmp_path):
    read = Read(tmp_path)

    def job():
        return read.engine.state.snapshot()["job"]

    read.talking.say(b"B", {"browser": WINDOWS})  # before the first picture
    read.say(b"P", png(bandit("windows")))
    assert job().value == "Bandit" and job().visible
    read.talking.say(b"B", {"browser": MAC})  # in the middle
    assert read.say(b"R") and job().visible
    assert read.say(b"P", png(bandit("windows"))) and not job().visible
    assert read.say(b"P", png(bandit("crossover"))) and job().visible
    read.talking.host._plugins.close()


def job_in(running, picture):
    """The job in the first view of this picture, told by the level it shows as current; None when it has none."""
    def shown(view):
        running.send(b"P", picture)
        return "level" in view["values"] and view["values"]["level"]["age"] is None

    running.send(b"P", picture)
    return running.wait_for(b"V", shown)["values"].get("job")


@pytest.mark.parametrize("more", [(), ("--checking",)], ids=["plugins", "checking"])
def test_a_real_process_reads_each_computer_s_letters_without_a_restart(tmp_path, more):
    """Criteria 3 and 4."""
    running = checking(tmp_path, "--browser", *more, plugins=())
    try:
        assert job_in(running, png(bandit("windows"))) is None  # as today, without a `B`
        for browser, letters in ((WINDOWS, "windows"), (MAC, "crossover")):
            running.send(b"B", {"browser": browser, "ask": 1})
            assert running.wait_for(b"D") == {"ask": 1, "taken": True}
            picture = png(bandit(letters))
            running.send(b"P", picture)
            running.wait_for(b"V", lambda view: running.send(b"P", picture) or view["values"].get("job") == {"value": "Bandit", "age": None})
            # The letters of the other computer no longer read as current.
            other = png(bandit("crossover" if letters == "windows" else "windows"))
            running.wait_for(b"V", lambda view: running.send(b"P", other) or view["values"]["job"]["age"] is not None)
        running.program.stdin.close()
        assert running.program.wait(10) == 0
    finally:
        end(running.program)


def test_letters_chosen_by_hand_win_over_the_browser(tmp_path):
    """Criterion 3."""
    settings = tmp_path / "player" / "settings"
    settings.mkdir(parents=True)
    (settings / "core.yaml").write_text("font_set: crossover\n", encoding="utf-8")
    running = checking(tmp_path, "--browser", plugins=())
    try:
        running.send(b"B", {"browser": WINDOWS, "ask": 1})
        running.wait_for(b"D")
        assert job_in(running, png(bandit("windows"))) is None
        running.wait_for(b"V", lambda view: running.send(b"P", png(bandit("crossover"))) or view["values"].get("job") == {"value": "Bandit", "age": None})
    finally:
        end(running.program)


# Checking, and Start (`S`), with a real process.

OWN = ("debugger", "market_analyzer", "progression_tracker")
RECORDS = """
from leafpeek.plugin import Button, Plugin, Row
plugin, seen, levels = Plugin(), [], []
for kind in ("level_up", "stint_started", "game_window_found"):
    plugin.on(kind)(lambda event: seen.append(event.kind))
plugin.data(lambda: {"seen": seen, "level": levels[0] if levels else None})
@plugin.draw
def draw(state):
    if not levels:
        levels.append(state.values["level"].value if "level" in state.values else None)
    return [Row("here", Button("Press", lambda: seen.append("pressed")))]
plugin.run()
"""


def checking(folder, *more, plugins=("counter",)):
    """`host-process --checking`, with some of the tests' plugins and one that keeps what it was told; LeafPeek's own are off, so that few programs start."""
    import shutil
    for name in plugins:
        shutil.copytree(PLUGINS / name, folder / "more" / name)
    (folder / "more" / "records").mkdir(parents=True)
    (folder / "more" / "records" / "plugin.yaml").write_text("title: records\ncommand: [python, main.py]\nevents: [level_up, stint_started, game_window_found]\n", encoding="utf-8")
    (folder / "more" / "records" / "main.py").write_text(RECORDS, encoding="utf-8")
    settings = folder / "player" / "settings" / "plugins"
    settings.mkdir(parents=True)
    for own in OWN:
        (settings / f"{own}.yaml").write_text("started: false\n", encoding="utf-8")
    return Running(folder, more=["--plugins", str(folder / "more"), *more])


def on(view):
    return {plugin["name"] for plugin in view["plugins"] if plugin["on"]}


def drawing(view, name):
    return next(plugin for plugin in view["plugins"] if plugin["name"] == name)


def level(view):
    return view["values"].get("level", {}).get("value")


def test_checking_reads_pictures_and_runs_no_plugin_until_start(tmp_path):
    """C9, C10 and C11."""
    running = checking(tmp_path, "--checking")
    try:
        running.send(b"P", png(frame_with("level-41").pixels))
        assert on(running.wait_for(b"V", lambda view: level(view) == 41)) == set()
        running.send(b"M", {"ask": 1, "message": {"type": "turn", "plugin": "counter", "on": True}})
        assert running.wait_for(b"D") == {"ask": 1, "taken": True}
        running.send(b"M", {"ask": 2, "message": {"type": "turn", "plugin": "counter", "on": False}})
        running.send(b"M", {"ask": 3, "message": {"type": "setting", "owner": "core", "name": "text_size", "value": 1.5}})
        view = running.wait_for(b"V", lambda view: view["settings"]["text_size"] == 1.5 and not drawing(view, "counter")["started"])
        assert on(view) == set() and drawing(view, "records")["started"] is True and drawing(view, "records")["panel"] == []
        player = tmp_path / "player"
        assert "text_size: 1.5" in (player / "settings" / "core.yaml").read_text(encoding="utf-8")
        assert not (player / "plugin-data").exists() and not (player / "logs" / "plugins").exists()
        assert not any(" the plugin " in line and "started" in line for line in (player / "logs" / "core.log").read_text(encoding="utf-8").splitlines())

        running.send(b"S", {"ask": 4})
        assert running.wait_for(b"D", lambda answer: answer["ask"] == 4) == {"ask": 4, "taken": True}
        view = running.wait_for(b"V", lambda view: (drawing(view, "records")["data"] or {}).get("level") == 41)
        assert on(view) == {"records"} and drawing(view, "records")["data"]["seen"] == []  # its first state has the level; no event from before
        running.send(b"M", {"type": "click", "plugin": "records", "id": "Press"})  # once it has drawn: a click before that is lost, as ever
        running.wait_for(b"V", lambda view: drawing(view, "records")["data"]["seen"] == ["pressed"])
        running.program.stdin.close()
        assert running.program.wait(10) == 0
    finally:
        end(running.program)


def test_start_is_taken_once_and_only_while_checking(tmp_path):
    """C12 and C14."""
    running = checking(tmp_path, "--checking", plugins=())
    try:
        def problem(content):
            running.send(b"S", content)
            found = running.wait_for(b"E")
            assert found["about"] == "S"
            return found.get("ask")

        assert problem({"ask": 5, "more": 1}) == 5
        assert problem({}) is None and problem(b"{") is None and problem(b"") is None and problem([1]) is None and problem({"ask": "5"}) is None
        running.send(b"M", {"ask": 6, "message": {"type": "start"}})
        assert running.wait_for(b"D")["taken"] is False
        assert on(running.wait_for(b"V")) == set()
        running.send(b"S", {"ask": 7})
        assert running.wait_for(b"D") == {"ask": 7, "taken": True}
        running.wait_for(b"V", lambda view: on(view) == {"records"})
        assert problem({"ask": 8}) == 8
        assert on(running.wait_for(b"V")) == {"records"}
    finally:
        end(running.program)


def test_start_without_checking_is_refused_and_the_plugins_run_as_ever(tmp_path):
    """C12."""
    running = checking(tmp_path, plugins=())
    try:
        assert on(running.wait_for(b"V")) == {"records"}
        running.send(b"S", {"ask": 1})
        assert running.wait_for(b"E").items() >= {"about": "S", "ask": 1}.items()
        assert on(running.wait_for(b"V")) == {"records"}
    finally:
        end(running.program)


@pytest.mark.parametrize("once_started", [False, True], ids=["at once", "once one has started"])
def test_input_that_closes_right_after_start_leaves_no_plugin_running(tmp_path, once_started):
    """C13: each plugin that was started was also ended, as the core's log says. Closed at once, perhaps none was started."""
    running = checking(tmp_path, "--checking")
    try:
        running.wait_for(b"V")
        running.send(b"S", {"ask": 1})
        if once_started:
            running.wait_for(b"V", lambda view: drawing(view, "records")["panel"])
        running.program.stdin.close()
        assert running.program.wait(15) == 0
        log = (tmp_path / "player" / "logs" / "core.log").read_text(encoding="utf-8")
        for name in ("counter", "records"):
            assert log.count(f"the plugin {name} started") == log.count(f"the plugin {name} ended") + log.count(f"the plugin {name} was ended")
        assert "Traceback" not in log
        if once_started:
            assert "the plugin records started" in log
    finally:
        end(running.program)


# The time zone, `TZ` (section 7). On Windows `TZ` is not read by names like these.

not_on_windows = pytest.mark.skipif(os.name == "nt", reason="Windows does not document time zone names such as Asia/Tokyo in TZ")


@not_on_windows
@pytest.mark.parametrize("zone, offset", [("Asia/Tokyo", "+0900"), ("Nowhere/Bad", "+0000"), ("AAA-14:00", "+1400"), (None, None)])
def test_a_player_s_times_are_in_the_time_zone_the_process_was_given(tmp_path, monkeypatch, zone, offset):
    """C21 and C22."""
    if zone is None:
        monkeypatch.delenv("TZ", raising=False)
    else:
        monkeypatch.setenv("TZ", zone)
    running = Running(tmp_path)
    try:
        picture = png(frame_with("level-41").pixels)

        def ready(view):
            running.send(b"P", picture)
            return buttons(view) == ["Start session"]

        running.send(b"P", picture)
        running.wait_for(b"V", ready)
        running.send(b"M", {"type": "click", "plugin": "progression_tracker", "id": "Start session"})
        running.wait_for(b"V", lambda view: buttons(view) == ["Pause", "End"])
        running.program.stdin.close()
        assert running.program.wait(10) == 0
    finally:
        end(running.program)
    lines = (tmp_path / "player" / "logs" / "core.log").read_text(encoding="utf-8").splitlines()
    assert lines
    if zone is not None:
        assert all(line.split(" ")[2] == offset for line in lines)
        session = json.loads((tmp_path / "player" / "plugin-data" / "progression_tracker" / "current.json").read_text(encoding="utf-8"))
        assert session["started"].endswith(f"{offset[:3]}:{offset[3:]}")


@not_on_windows
@pytest.mark.parametrize("zone", ["XXX-24", "XXX+24:30", "AAA0BBB-24,M1.1.0,M12.5.0"], ids=["a day east", "a day west", "a day east in summer only"])
def test_a_time_zone_python_cannot_use_stops_the_start(tmp_path, monkeypatch, zone):
    """C22: such a process would run and write no log at all."""
    monkeypatch.setenv("TZ", zone)
    with (tmp_path / "errors").open("wb") as errors:
        program = start(tmp_path, errors)
        try:
            assert program.wait(15) == 2
            assert read_message(program.stdout) is None
        finally:
            end(program)
    told = (tmp_path / "errors").read_text(encoding="utf-8").splitlines()
    assert len(told) == 1 and "TZ" in told[0]
    assert not (tmp_path / "player").exists()
