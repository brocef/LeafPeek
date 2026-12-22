"""`leafpeek host-process --less`: a program that feeds it pictures sends only what changed, and is told what is needed (work item
2026-12-20-server-part-6a-sending-less-the-python, criteria 1 to 5, 8 to 11, 15, 16 and 18). The check strip has a file of its own."""

from __future__ import annotations

import io
import json
import time
import zlib
from pathlib import Path

import numpy as np
import pytest

import test_parts_engine as engine_tests
from test_host_process import Running, end
from test_host_process_server import CLICK, Talking, png
from test_market_scroll_overlay import SELLER, _capture, texts
from test_scroll_price_hover import frame as capture
from test_status_bar import frame_with
from leafpeek.engine.asking import Asking
from leafpeek.engine.inputs import MOST_WAITING
from leafpeek.frames.parts import Head, checksum
from leafpeek.host.plugins import areas_for_plugins, plain
from leafpeek.host.process import Broken, Process, read_message
from leafpeek.plugin import Area, State, Value
from parts_pictures import SIZE, WITH_A_PLAYER_SHOP, only, paste, scene
from parts_sender import Reads, Sender, halve, message, png_of

import leafpeek

BASE = ("status_bar", "gain_messages", "minimap")
FIRST_ASKED = {"number": 1, "full": None, "scale": None, "bar": None, "places": [], "wish": None, "every": 2, "at_most": 5, "under": 0.4, "strip_every": 30}
sizes = engine_tests.sizes


class Through(Reads):
    """As `Reads`, with each picture sent to a host process as a message: the sender knows only what `W` told it. The host is never started:
    its engine reads a picture when the test says so."""

    folder: Path  # set by the fixture
    made: list[Through] = []

    def __init__(self, browser: bool = False) -> None:
        super().__init__(browser)
        asking = Asking()
        self.out = io.BytesIO()
        self.host = leafpeek.Host(self.frames, self.folder / f"player {len(self.made)}", browser=browser, asking=asking)
        self.made.append(self)
        self.engine = self.host.engine
        self.process = Process(self.host, self.frames, self.out, asking)
        self.asked = None  # the last `W`
        self.look()

    def say(self, kind: bytes, content: bytes = b""):
        """The messages it answers with."""
        self.out.seek(0)
        self.out.truncate()
        self.process.handle(kind, content)
        return self._written()

    def _written(self):
        self.out.seek(0)
        found = []
        while (one := read_message(self.out)) is not None:
            found.append((one[0].decode(), json.loads(one[1])))
        return found

    def look(self):
        """What it asks for now, or None when that is what it asked for last."""
        self.out.seek(0)
        self.out.truncate()
        self.process.ask()
        found = self._written()
        assert [kind for kind, _ in found] in ([], ["W"])
        if found:
            self.asked = found[0][1]
        return found[0][1] if found else None

    def hand_over(self, full, way, places=None):
        assert places is None
        if way == "P":
            assert self.say(b"P", png_of(full)) == []
            self.sender = Sender(full)
            self.size = (full.shape[1], full.shape[0])
            return
        assert self.asked["full"] == [full.shape[1], full.shape[0]]
        start = None if self.asked["scale"] == 1 else (0, 0)
        small = halve(full, start, start is not None)
        first = self.sender.held is None or (self.sender.start, self.sender.exact) != (start, start is not None)
        self.sender.start, self.sender.exact = start, start is not None
        assert way == "whole" or not first
        if first:
            content = self.sender.first(small)
        else:
            content = self.sender.next(small, dict(enumerate(self.asked["places"])) if way == "part" else None, self.asked["number"])
        assert self.say(b"H", content) == []

    def named(self):
        return self.process.asking.named(self.asked["number"]) or {}

    def read(self):
        seen = super().read()
        self.look()
        return seen

    def again(self):
        self.now += 0.5
        assert self.say(b"R") == []
        return self.read()


@pytest.fixture(autouse=True)
def through(tmp_path, monkeypatch):
    monkeypatch.setattr(Through, "folder", tmp_path, raising=False)
    monkeypatch.setattr(Through, "made", [])
    yield
    for one in Through.made:
        one.host._plugins.close()


def problem(answers):
    """The text of the one `E` about an `H`, which is all there may be."""
    (kind, content), = answers
    assert kind == "E" and set(content) == {"problem", "about"} and content["about"] == "H"
    return content["problem"]


def head(**changed):
    return {"on": None, "start": None, "exact": False, "places": None, "strip": 0} | changed


def held_by(sender):
    return zlib.crc32(sender.held.tobytes())


# --- Without --less everything is as it was (criterion 16)

def test_without_less_a_session_of_every_kind_writes_no_w_and_an_h_ends_it(tmp_path):
    talking = Talking(tmp_path)
    picture = frame_with("level-41").pixels
    try:
        assert talking.process.asking is None
        said = [kind for one in ((b"P", png(picture)), (b"R",), (b"M", CLICK), (b"M", {"ask": 1, "message": CLICK}), (b"B", {"browser": "x on Win32", "ask": 2}),
                                 (b"G", {"plugin": "debugger", "id": 7}), (b"S", {"ask": 3})) for kind, _ in talking.say(*one)]
        assert said == ["D", "D", "G", "E"]  # `S`: it is not checking
        with pytest.raises(Broken, match="unknown kind b'H'"):
            talking.say(b"H", message(head(), png_of(picture)))
    finally:
        talking.host._plugins.close()


@pytest.mark.parametrize("more, code, kinds", [((), 2, {"V", "E"}), (("--less",), 0, {"V", "E", "W"})])
def test_a_program_that_was_not_started_with_less_ends_at_an_h(tmp_path, more, code, kinds):
    running = Running(tmp_path, more=more)
    try:
        running.wait_for(b"V")
        running.send(b"H", b"")
        said = running.wait_for(b"E")
        assert ("unknown kind" in said["problem"]) == (code == 2) and ("about" in said) == (code == 0)
        running.program.stdin.close()
        assert running.program.wait(15) == code
    finally:
        end(running.program)


# --- A session with the program itself

def test_a_session_of_the_program_itself(tmp_path):
    """The QA plan's points 2 and 3: values follow the differences, and one that was left out is noticed and mended."""
    running, seen = Running(tmp_path, more=("--less",)), []
    collect = running.messages.put
    running.messages.put = lambda one: (seen.append(one), collect(one))
    try:
        assert running.wait_for(b"W") == FIRST_ASKED
        assert seen[0][0] == b"W"  # before any view
        first, second, third = (scene(BASE, exp=exp) for exp in ("244,913[75.53%]", "245,013[75.56%]", "245,113[75.59%]"))
        running.send(b"P", png_of(first))
        asked = running.wait_for(b"W", lambda w: w["scale"] == 1)
        sender = Sender(first)

        def shows(exp):
            return lambda view: view["picture"] == list(SIZE) and view["values"].get("exp", {}).get("value") == exp

        running.wait_for(b"V", shows(244913))
        running.send(b"H", sender.next(second, dict(enumerate(asked["places"])), asked["number"]))
        running.wait_for(b"V", shows(245013))
        sender.next(first)  # made, and never sent
        running.send(b"H", sender.next(third))
        assert "not the one held" in running.wait_for(b"E")["problem"]
        assert running.wait_for(b"W", lambda w: w["wish"])["wish"] == {"number": 1, "for": "first"}
        running.send(b"H", sender.first(third))
        running.wait_for(b"V", shows(245113))
        running.send(b"H", sender.next(third, dict(enumerate(asked["places"])), asked["number"]))
        running.send(b"R", b"")
        running.program.stdin.close()
        assert running.program.wait(15) == 0
    finally:
        end(running.program)
    asked = [content for kind, content in seen if kind == b"W"]
    assert asked[-1]["wish"] is None and [w["number"] for w in asked] == list(range(1, len(asked) + 1))
    assert sum(kind == b"E" for kind, _ in seen) == 1


# --- What it asks for

def test_what_it_asks_for_is_written_before_the_view_and_only_when_it_changes():
    reads = Through()
    assert reads.asked == FIRST_ASKED and reads.look() is None
    reads.show(scene(WITH_A_PLAYER_SHOP), "P")
    assert reads.asked["number"] == 2 and reads.asked["scale"] == 1 and len(reads.asked["places"]) == len(WITH_A_PLAYER_SHOP)
    for way in ("whole", "part", "part"):
        reads.show(scene(WITH_A_PLAYER_SHOP), way)
    assert reads.look() is None and reads.asked["number"] == 2


def test_the_first_is_written_before_any_picture_is_read(monkeypatch):
    """The picture already waits in the input when the process starts."""
    reads = Through()
    asking = Asking()
    process = Process(reads.host, reads.frames, reads.out, asking)
    monkeypatch.setattr(process, "views", lambda: None)
    reads.out.seek(0)
    reads.out.truncate()
    picture = png_of(scene(BASE))
    assert process.run(io.BytesIO((len(picture) + 1).to_bytes(4, "big") + b"P" + picture)) == 0
    assert reads._written() == [("W", FIRST_ASKED)] and asking.current(0.0)["full"] == list(SIZE)


@pytest.mark.parametrize("wrong", [b"", b"GIF89a", png_of(scene(BASE))[:-40]], ids=["empty", "no PNG", "cut"])
def test_a_refused_full_size_picture_wishes_another_and_empties_what_is_held(wrong):
    reads = Through()
    reads.show(scene(BASE), "P")
    assert [kind for kind, _ in reads.say(b"P", wrong)] == ["E"]
    reads.look()
    assert reads.asked["wish"] == {"number": 1, "for": "P"}
    assert [kind for kind, _ in reads.say(b"R")] == ["E"]
    assert "not the one held" in problem(reads.say(b"H", reads.sender.next(scene(BASE))))


# --- Refusals (criteria 1 to 3 and 15)

def halved_first(reads, picture):
    """After this the process holds a picture that was sent halved."""
    reads.show(picture, "P")
    reads.show(picture, "whole")


BOTH = pytest.mark.parametrize("double", [False, True], ids=["normal size", "double size"])


@BOTH
def test_each_wrong_message_gets_one_e_and_the_next_first_whole_is_read(double):
    """Criterion 1, through the process: the view stays, and a first whole mends it."""
    picture = engine_tests.doubled(scene(BASE)) if double else scene(BASE)
    start = [0, 0] if double else None
    reads = Through()
    halved_first(reads, picture)
    small = halve(picture, None if start is None else (0, 0), double)
    nothing = png_of(np.zeros_like(small))
    right = head(on=zlib.crc32(small.tobytes()), start=start, exact=double)
    number = reads.asked["number"]
    wrongs = {
        "nothing": b"", "a long head": message(b" " * 1001, nothing), "a head beyond the content": b"\0\0\3\0{}", "broken JSON": message(b"{", nothing),
        "a key too many": message(right | {"more": 1}, nothing), "a key too few": message({k: v for k, v in right.items() if k != "strip"}, nothing),
        **{f"on {on!r}": message(right | {"on": on}, nothing) for on in (True, 5.0, -1, 2 ** 32, right["on"] ^ 1)},
        "a start of 2": message(right | {"start": [2, 0], "exact": False}, nothing), "exact from the second row": message(right | {"start": [1, 0], "exact": True}, nothing),
        "another start": message(right | {"start": [0, 1] if double else [0, 0], "exact": False}, nothing),
        "another exact": message(right | {"exact": not double}, nothing),
        "a first whole with places": message(right | {"on": None, "places": number}, nothing),
        "places never asked for": message(right | {"places": number + 1}, nothing), "places of no picture": message(right | {"places": 1}, nothing),
        "a strip in a part": message(right | {"places": number, "strip": 10}, nothing), "a long strip": message(right | {"strip": 10 ** 6}, nothing),
        "no PNG": message(right, b""), "another size": message(right, png_of(small[:-1])), "cut": message(right, nothing[:-13]),
    }
    before = reads.engine.state.snapshot()
    for name, content in wrongs.items():
        assert problem(reads.say(b"H", content)), name
        assert reads.frames._waiting.empty() and reads.engine.state.snapshot() == before
        assert "not the one held" in problem(reads.say(b"H", message(right, nothing))), name  # a right one is refused after it too
        reads.sender.held = None
        reads.show(picture, "whole")
        assert reads.value("exp")[1:] == (reads.now, True) and reads.asked["wish"] is None, name
        before = reads.engine.state.snapshot()


def test_before_a_full_size_picture_with_a_status_bar_nothing_else_is_taken():
    reads = Through()
    first = Sender().first(scene(BASE))
    assert "no full-size picture" in problem(reads.say(b"H", first))
    reads.look()
    assert reads.asked["wish"]["for"] == "P"
    reads.show(scene(("minimap",)), "P")
    assert "no full-size picture" in problem(reads.say(b"H", first))
    reads.show(scene(BASE), "P")
    assert reads.say(b"H", first) == []


def test_by_the_checksum_alone_a_lost_or_repeated_message_is_refused():
    """Criterion 1, second half."""
    one, two, three = (scene(BASE, exp=exp) for exp in ("244,913[75.53%]", "245,013[75.56%]", "245,113[75.59%]"))
    reads = Through()

    def after(picture=one):
        reads.show(picture, "P")
        return reads.sender

    changes = after().next(two)
    assert reads.say(b"H", changes) == [] and "not the one held" in problem(reads.say(b"H", changes))  # twice
    sender = after()
    sender.next(two)  # left out
    assert "not the one held" in problem(reads.say(b"H", sender.next(three)))
    after()
    taken, other = Sender(), Sender()
    assert reads.say(b"H", taken.first(one)) == []
    other.first(two)  # sent, and lost on the way
    assert "not the one held" in problem(reads.say(b"H", other.next(three)))
    after(one)
    assert "not the one held" in problem(reads.say(b"H", Sender(two).next(three)))  # the same with two full-size pictures


def test_places_asked_for_nine_times_ago_or_for_another_size_are_refused():
    """Criteria 1 and 15."""
    reads = Through()
    picture, shop = scene(BASE), scene(WITH_A_PLAYER_SHOP)
    reads.show(picture, "P")
    old = reads.asked
    for number in range(7):
        reads.show(shop if number % 2 == 0 else picture, "whole")
    assert reads.asked["number"] == old["number"] + 7
    assert reads.say(b"H", reads.sender.next(shop, dict(enumerate(old["places"])), old["number"])) == []
    reads.read()
    reads.show(shop, "whole")
    reads.show(picture, "whole")
    assert "not known" in problem(reads.say(b"H", reads.sender.next(shop, {}, old["number"])))
    newest = reads.asked
    small = scene(("minimap",), size=(1024, 768))
    reads.show(small, "P")
    assert (reads.asked["full"], reads.asked["scale"]) == ([1024, 768], None)
    assert problem(reads.say(b"H", reads.sender.next(small, {}, newest["number"])))
    reads.show(scene(BASE, size=(1024, 768)), "P")
    assert reads.asked["scale"] == 1 and "not known" in problem(reads.say(b"H", reads.sender.next(small, {}, newest["number"])))


def test_after_a_refusal_everything_but_a_first_whole_is_refused_and_one_is_wished():
    """Criterion 3: one new number, however many follow; another every 10 seconds; none once a first whole or a full-size picture is taken."""
    for ends in ("whole", "P"):
        reads, picture = Through(), scene(BASE)
        halved_first(reads, picture)
        good = reads.sender.next(picture)
        reads.say(b"H", b"")
        for _ in range(5):
            assert problem(reads.say(b"H", good)) and [kind for kind, _ in reads.say(b"R")] == ["E"]
            assert problem(reads.say(b"H", Sender().first(picture)[:-20]))  # a first whole that is refused as well
        assert reads.look()["wish"] == {"number": 1, "for": "first"}
        reads.now += 9.9
        assert reads.look() is None
        reads.now += 0.1
        assert reads.look()["wish"] == {"number": 2, "for": "first"}
        reads.sender.held = None
        reads.show(picture, ends)
        assert reads.asked["wish"] is None and reads.say(b"R") == []


# --- What `R` repeats, and the picture's size (criteria 4 and 5)

def test_a_picture_sent_again_is_the_same_with_its_start_and_places():
    for way in ("whole", "part"):
        reads = Through()
        for _ in range(2):
            reads.show(scene(BASE, bar="level-40"), "P")
        first = reads.show(scene(BASE, bar="level-41"), way)
        for _ in range(5):
            seen = reads.again()
            assert seen.again and seen.parts == first.parts and np.array_equal(seen.pixels, first.pixels)
        assert reads.value("level")[0] == 40 and reads.value("hp")[1] == reads.now
        reads.show(scene(BASE, bar="level-41"), way)
        assert reads.value("level")[0] == 41


def test_a_picture_sent_again_after_a_full_size_one_says_nothing_of_parts():
    reads = Through()
    reads.show(scene(BASE), "P")
    reads.show(scene(BASE), "whole")
    reads.show(scene(BASE), "P")
    assert reads.again().parts is None


# --- The engine tells the same (criteria 5 and 8 to 12): the tests of the engine by itself, with every picture sent through the process

@pytest.fixture
def through_the_process(monkeypatch):
    monkeypatch.setattr(engine_tests, "Reads", Through)


@sizes
@pytest.mark.parametrize("test", ["test_a_story_told_in_parts_is_the_one_told_in_wholes", "test_a_window_that_opens_after_a_whole_is_told_of_from_the_next_one",
                                  "test_the_picture_keeps_its_size_and_no_other_window_is_found"])
def test_through_the_process(test, drawn, through_the_process):
    getattr(engine_tests, test)(drawn)


@sizes
@engine_tests.each_panel
def test_a_panel_that_closes_is_gone_in_the_next_part(panel, drawn, through_the_process):
    engine_tests.test_a_panel_that_closes_is_gone_in_the_next_part_though_the_last_whole_showed_it(panel, drawn)


@sizes
def test_the_picture_of_a_part_is_black_outside_the_places_asked_for(drawn):
    reads = Through()
    picture = drawn(scene(WITH_A_PLAYER_SHOP))
    for way in ("P", "whole"):
        reads.show(picture, way)
    places = reads.asked["places"]
    seen = reads.show(np.maximum(picture, 60), "part")
    assert np.array_equal(seen.pixels, drawn(only(np.maximum(scene(WITH_A_PLAYER_SHOP), 60), places)))


def test_a_verdict_does_not_stay_when_the_description_it_was_drawn_for_closes():
    """Criterion 10, with the kept crops of a shop in which the mouse is on a scrolled item. Its seller is supplied, as the crops have none."""
    hover, _, _, _ = _capture()
    pixels = capture()
    bar = frame_with("level-41", pixels.shape[1], pixels.shape[0]).pixels
    paste(pixels, bar[-60:], (0, pixels.shape[0] - 60))
    reads = Through()

    def drawn():
        state = reads.engine.state
        values = {name: Value(plain(one.value), one.read_at, one.visible) for name, one in state.snapshot().items() if name in ("player_shop", "descriptions")}
        values["player_shop"].value["seller"] = SELLER
        areas = {name: Area(**area) for name, area in areas_for_plugins(state.areas()).items()}
        hover.now += 0.5
        return texts(list(hover.analyzer.rows(State(reads.now, values, areas, picture_time=state.picture_time, new_picture_time=state.new_picture_time), {})))

    for way in ("P", "whole", "part", "part"):
        reads.show(pixels, way)
        last = drawn()
    assert last and reads.value("descriptions")[2]
    left, top, width, height = reads.named()["descriptions"]
    closed = pixels.copy()
    closed[top:top + 380, left:left + 240] = 0
    reads.show(closed, "part")
    assert not reads.value("descriptions")[2] and drawn() == []
    assert reads.asked["wish"]["for"] == "whole"


def test_a_sale_is_in_one_picture_whatever_waits_or_is_dropped():
    """Criterion 12, and the first half of 18: more pictures than may wait arrive while the engine stands still."""
    reads = Through()
    before = scene(WITH_A_PLAYER_SHOP, rows=engine_tests.shop_rows(18), messages=())
    after = scene(WITH_A_PLAYER_SHOP, rows=engine_tests.shop_rows(16), messages=("You have gained mesos (+66666)",))
    reads.show(before, "P")
    for number in range(500):
        reads.hand_over(before if number < 498 else after, "part")
    assert reads.frames._waiting.qsize() == MOST_WAITING
    pairs = []
    for _ in range(MOST_WAITING):
        reads.now += 0.5
        reads.read()
        pairs.append((reads.value("player_shop")[0].rows[0].count, [line.amount for line in reads.value("gain_lines")[0] if line]))
    assert pairs == [(18, []), (18, []), (16, [66666]), (16, [66666])]


def test_what_a_part_does_not_name_stays_as_it_was_last_read():
    """Section 5: it was not looked for, which is neither read now nor gone. The part names what was asked for before the window opened."""
    reads, picture = Through(), scene((*BASE, "inventory"))
    reads.show(scene(BASE), "P")
    before = reads.asked
    reads.show(picture, "whole")
    assert reads.asked["number"] == before["number"] + 1
    last, area = reads.value("inventory"), reads.host.view()["areas"]["inventory"]
    assert last[1:] == (reads.now, True)
    for _ in range(2):
        reads.now += 0.5
        assert reads.say(b"H", reads.sender.next(picture, dict(enumerate(before["places"])), before["number"])) == []
        reads.read()
        view = reads.host.view()
        assert reads.value("inventory") == last and view["areas"]["inventory"] == area
        assert view["values"]["exp"]["age"] is None and reads.asked["wish"] is None
    reads.show(picture, "part")  # and one that names it
    assert reads.value("inventory") == (last[0], reads.now, True)


# --- Windows that move or lie over the edge (criterion 11)

def test_a_window_that_moves_out_of_its_place_waits_for_the_next_whole():
    reads = Through()
    reads.show(scene(WITH_A_PLAYER_SHOP), "P")
    wishes = []
    for step in range(12):  # half a second apart: it moves in each
        at = (1000, 60 + 20 * (step + 1))
        reads.show(scene(WITH_A_PLAYER_SHOP, inventory_at=at), "whole" if step % 4 == 3 else "part")
        assert reads.value("inventory")[2] == (step % 4 == 3) and reads.value("player_shop")[2]
        if reads.asked["wish"] and reads.asked["wish"]["number"] not in wishes:
            assert reads.asked["wish"]["for"] == "whole"
            wishes.append(reads.asked["wish"]["number"])
    assert wishes == [1, 2, 3]  # in 6 seconds


@pytest.mark.parametrize("given, name", [({"inventory_at": (SIZE[0] - 150, 60)}, "inventory"), ({"shop_at": (400, -90)}, "player_shop")])
def test_a_window_partly_off_the_picture_wishes_nothing(given, name):
    shown = ("status_bar", "minimap", name)
    whole, parts = Through(), Through()
    for way in ("P", "whole", "part", "part"):
        whole.show(scene(shown, **given), "P")
        parts.show(scene(shown, **given), way)
        assert parts.value(name) == whole.value(name) and parts.asked["wish"] is None
        assert parts.engine.state.areas() == whole.engine.state.areas()


# --- Time (criterion 18)

@pytest.mark.timing
def test_a_large_picture_is_taken_in_time():
    reads = Through()
    full = engine_tests.doubled(scene(WITH_A_PLAYER_SHOP))
    for way in ("P", "whole"):
        reads.show(full, way)
    took = []
    for _ in range(5):
        content = reads.sender.next(halve(full, (0, 0), True))
        began = time.perf_counter()
        assert reads.say(b"H", content) == []
        took.append(time.perf_counter() - began)
    assert min(took) < 0.06


# --- The guide

def test_the_guide_s_examples_are_true():
    """`docs/displays.md` ("Sending less") is all that whoever writes a sender has: its examples must be messages as they really are."""
    guide = (Path(__file__).parents[1] / "docs" / "displays.md").read_text(encoding="utf-8").split("### Sending less\n")[1].split("\n### ")[0]
    asked, heads = (block.split("```")[0] for block in guide.split("```json\n")[1:])
    asked = json.loads(asked)
    assert asked.keys() == FIRST_ASKED.keys()
    assert {name: asked[name] for name in ("every", "at_most", "under", "strip_every")} == {name: FIRST_ASKED[name] for name in ("every", "at_most", "under", "strip_every")}
    first, part, whole = (Head.read(message(line.encode(), b"", bytes(json.loads(line)["strip"])))[0] for line in heads.splitlines())
    assert first.on is None and first.strip and part.places == asked["number"] and whole.on is not None and whole.places is None
    assert str(checksum(np.array([[[10, 20, 30], [40, 50, 60]]], np.uint8))) in guide
