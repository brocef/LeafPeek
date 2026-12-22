"""What a server says to `leafpeek host-process`, and what it answers (server part 1): a picture said again (`R`), checking and Start
(`S`), display messages that are answered (`D`), and problems that say what they are about."""

from __future__ import annotations

import io
import json
import threading
from pathlib import Path

import cv2
import numpy as np
import pytest

import waiting
from test_host_process import Running, end
from test_status_bar import frame_with

import leafpeek
from leafpeek.engine.inputs import PushInput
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
