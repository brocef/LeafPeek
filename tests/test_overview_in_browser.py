"""The look of the Overview's cards (criteria 19 to 23 and 25 of the item "The web page's Overview shows each plugin's key facts"), measured in a real browser: LeafPeek's own
page server gives out the built page, a stand-in for the host shows one kept state of both cards after the other (tests/data/overview-cards.json), and a page of the test's own
(tests/overview_page/) holds the page in frames of three widths and says where everything stands.

This needs a Chromium and fetches none: without one it is skipped. On Windows Edge is always there, so there it fails."""

from __future__ import annotations

import json
import queue
import sys
import threading
import time
from pathlib import Path

import pytest

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "tools"))

from browser_reading import chromium  # noqa: E402
from leafpeek.host import quiet_server, web_page  # noqa: E402

LIMIT = 60  # seconds for one word of the browser; the first waits for it to start
WIDTHS = (1280, 1000, 700)
HIGH = 800
KEPT = json.loads((HERE / "data" / "overview-cards.json").read_text(encoding="utf-8"))
MARKET, TRACKER = KEPT["market_analyzer"], KEPT["progression_tracker"]
LONG = "long names"  # how the states begin that may be higher
FAILED = "the drawing failed"
TITLES = ("Market Analyzer", "Progression Tracker")
SHORT = "Row 5 of the shop does not read"
LONGEST = "The pointer is where the name begins: move it up"  # 48 letters, the most of a `short`
WARNING = "No picture of the game for 5 seconds. Is its window minimised?"


def browser_or_skip():
    if (found := chromium.program()) is None:
        (pytest.fail if sys.platform == "win32" else pytest.skip)("there is no Chromium, Chrome or Edge on this computer. LEAFPEEK_CHROMIUM can name one.")
    return found


def plugin(name, title, on=True, **more):
    return {"name": name, "title": title, "short_title": title, "on": on, "problem": "", "started": on, "settings": {"started": on}, "own_page": False, "groups": [], "shapes": [],
            "panel": [], "web_panel": None, "overview": None, "data": None, "explains": [], **more}


def row(text):
    return {"type": "row", "pieces": [{"text": text}]}


def view(number, market, tracker, short="", others=True, warning=False, problems=("", "")):
    """The whole page: both cards, "What is read" with a fault or without, and the Debugger and one more plugin, on or off. The state's number stands in the Debugger's title."""
    fault = [{"text": "Row 5 from the top does not read, though nothing covers it.", "do": "", "short": short, "told_by": []}] if short else []
    return {"picture": [1366, 768], "scale": 1, "status_bar": None, "areas": {"hp_text": [0, 0, 1, 1], "minimap": [0, 0, 1, 1], "player_shop": [0, 0, 1, 1]}, "minimap_right": None,
            "notices": [{"text": WARNING, "tone": "warning"}] if warning else [], "notice": "", "settings": {}, "declarations": {"core": []},
            "reading": {"state": "reading", "reason": None, "per_second": 4}, "icons": {},
            "now": [{"panel": "player_shop", "title": "Player shop", "reads": None if fault else "The seller's name and every row in sight are read.", "unread": fault}],
            "values": {"level": {"value": 41, "age": None}, "exp": {"value": 244913, "age": None}, "exp_percent": {"value": 75.53, "age": None}, "hp": {"value": 1381, "age": None},
                       "hp_max": {"value": 1381, "age": None}, "mp": {"value": 985, "age": None}, "mp_max": {"value": 1140, "age": None}, "job": {"value": "Hunter", "age": None},
                       "character_name": {"value": "Madeup", "age": None}},
            "plugins": [plugin("debugger", f"Debugger {number}", others, panel=[row("Stint 1, 24 min"), row("level_up 12 min ago"), row("mesos_gained 8 s ago")] if others else []),
                        plugin("development", "Development", others, panel=[row("No collection task waits"), row("0 reports today")] if others else []),
                        plugin("market_analyzer", TITLES[0], overview=market, problem=problems[0]),
                        plugin("progression_tracker", TITLES[1], overview=tracker, problem=problems[1])]}


class Page:
    """LeafPeek's page in a browser: `look` shows a view there and gives what each frame measured, by its width."""

    def __init__(self, folder, letters=0.0):
        self._shown, self._numbers, self._next, self._told = view(0, None, None), 0, queue.SimpleQueue(), queue.SimpleQueue()
        self._asked = {}  # when the browser last asked for each address, for the message when it says nothing more
        page, given = self, {"/measure/measure.html": "text/html; charset=utf-8", "/measure/measure.js": "text/javascript; charset=utf-8"}

        class Handler(web_page.Handler):
            def do_GET(self):
                page._asked[self.path] = time.monotonic()
                if self.path in given:
                    self._answer(200, (HERE / "overview_page" / self.path.rsplit("/", 1)[1]).read_bytes(), given[self.path])
                elif self.path == "/measure/how":
                    self._answer(200, json.dumps({"widths": WIDTHS, "letters": letters}).encode(), "application/json")
                elif self.path == "/measure/next":
                    number = page._next.get()
                    self._answer(204) if number is None else self._answer(200, json.dumps(number).encode(), "application/json")
                else:
                    super().do_GET()

            def do_POST(self):
                page._asked[self.path] = time.monotonic()
                body = self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8")
                if self.path.startswith("/measure/"):
                    page._told.put((self.path == "/measure/told", body))
                self._answer(204)

        class Host:
            def view(self):
                return page._shown

        self._server = quiet_server.bound(0, Handler)
        self._server.host = Host()
        self._server.controls = None
        self._serving = threading.Thread(target=self._server.serve_forever)
        self._serving.start()
        self._browser = chromium.start(browser_or_skip(), folder / "profile", f"http://127.0.0.1:{self._server.server_port}/measure/measure.html")
        self._watching = threading.Thread(target=lambda: self._told.put((False, f"the browser ended with exit code {self._browser.wait()}")))
        self._watching.start()

    def look(self, market, tracker, **more):
        self._numbers += 1
        self._shown = view(self._numbers, market, tracker, **more)
        self._next.put(self._numbers)
        try:
            well, said = self._told.get(timeout=LIMIT)
        except queue.Empty:
            now, asked = time.monotonic(), sorted(self._asked.copy().items(), key=lambda one: one[1])
            pytest.fail(f"The browser did not say within {LIMIT} seconds how state {self._numbers} looks. Last it asked for "
                        + (", ".join(f"{path} {now - when:.1f} s ago" for path, when in asked[-6:]) or "nothing"))
        assert well, said
        return {frame["width"]: frame for frame in json.loads(said)}

    def close(self):
        self._next.put(None)
        self._browser.kill()
        self._watching.join()
        self._server.shutdown()
        self._serving.join()
        self._server.server_close()


def states():
    """Each state of either card once, beside one of the other: the shorter list begins again."""
    markets, trackers = list(MARKET), list(TRACKER)
    return [(markets[n % len(markets)], trackers[n % len(trackers)]) for n in range(max(len(markets), len(trackers)))]


def with_numbers(number):
    """The running tracker's card with this much gained of both."""
    tracker = json.loads(json.dumps(TRACKER["running"]))
    for part in tracker:
        if part["type"] == "stat" and "number" in part["value"]:
            part["value"]["number"] = number
    return tracker


FULL, RUNNING = MARKET["a shop with deals"], TRACKER["running"]
WHOLE_PAGES = [{"short": SHORT}, {"short": SHORT, "others": False}, {"short": SHORT, "warning": True}, {"short": LONGEST, "warning": True, "others": False}]
EIGHT, SEVEN = 98_765_432, 9_876_543
CRASH = "It stopped (exit code 1), and is started again in 10 seconds."
WITHOUT = {  # a card or both without a drawing, after the page has seen them: what is given for each, and its problem
    "the Market Analyzer crashed": ((None, RUNNING), (CRASH, "")), "the Progression Tracker crashed": ((FULL, None), ("", CRASH)), "both crashed": ((None, None), (CRASH, CRASH)),
    "LeafPeek was started again": ((None, None), ("", ""))}


@pytest.fixture(scope="module", params=[0.0, 0.03], ids=["as it is", "letters 3% further apart"])
def measured(request, tmp_path_factory):
    """All that is measured, from one browser, which has ended before the first test looks at it. In the states the line beside the heading comes and goes."""
    browser_or_skip()
    with pytest.MonkeyPatch.context() as changes:
        changes.setattr(web_page, "CSP", web_page.CSP.replace("frame-ancestors 'none'", "frame-ancestors 'self'"))  # only so that the test's own page can hold it
        page = Page(tmp_path_factory.mktemp("overview"), request.param)
        try:
            return {"letters": request.param,
                    "states": {pair: page.look(MARKET[pair[0]], TRACKER[pair[1]], short=("", SHORT, LONGEST)[n % 3]) for n, pair in enumerate(states())},
                    "whole": [page.look(FULL, RUNNING, **more) for more in WHOLE_PAGES],
                    "lines": {short: page.look(FULL, RUNNING, short=short) for short in (SHORT, LONGEST, "")},
                    "without": {name: page.look(*given, problems=problems) for name, (given, problems) in WITHOUT.items()},
                    "numbers": {number: page.look(FULL, with_numbers(number)) for number in (EIGHT, SEVEN)}}
        finally:
            page.close()


def cards(frame):
    return {card["name"]: card for card in frame["cards"]}


def test_the_rows_and_the_figures_are_in_sight_without_scrolling(measured):
    assert len(FULL[1]["rows"]) == 6
    for more, frames in zip(WHOLE_PAGES, measured["whole"], strict=True):
        for width in (1280, 1000):
            found = cards(frames[width])
            places = found[TITLES[0]]["rows"] + found[TITLES[1]]["figures"]
            assert len(places) == 10 and all(0 <= one["top"] and one["bottom"] <= HIGH for one in places), (width, more, max(one["bottom"] for one in places))


def test_no_card_moves_or_grows_in_any_state(measured):
    """But for a shop with long names. "What is read" may grow with its own sentences, below the plugins' cards."""
    frames = {pair: found for pair, found in measured["states"].items() if not pair[0].startswith(LONG)}
    for width in WIDTHS:
        for name, sides in ((TITLES[0], ("top", "bottom")), (TITLES[1], ("top", "bottom")), ("Status bar", ("top",)), ("What is read", ("top",))):
            found = {pair: [cards(one[width])[name][side] for side in sides] for pair, one in frames.items()}
            assert len({tuple(places) for places in found.values()}) == 1, (width, name, found)


def test_no_card_moves_or_shrinks_while_one_has_no_drawing(measured):
    """After a crash, with its problem above, and before the first drawing."""
    for width in WIDTHS:
        usual = cards(measured["lines"][""][width])
        for state, frames in measured["without"].items():
            found = cards(frames[width])
            for title in TITLES:
                assert [found[title][side] for side in ("top", "bottom")] == [usual[title][side] for side in ("top", "bottom")], (width, state, title)
            assert found["Status bar"]["top"] == usual["Status bar"]["top"], (width, state)


def test_every_column_begins_at_the_same_place_in_every_state(measured):
    for width in WIDTHS:
        found = [cards(frames[width])[TITLES[0]] for pair, frames in measured["states"].items() if pair[0] != FAILED]
        assert all(len(card["columns"]) == 3 for card in found)
        places = {tuple(columns) for card in found for columns in (card["columns"], *card["cells"])}
        assert len(places) == 1, (width, places)


def test_the_line_beside_the_heading_is_in_sight_and_there_only_with_a_fault(measured):
    assert len(LONGEST) == 48
    for short, frames in measured["lines"].items():
        for width, frame in frames.items():
            if not short:
                assert frame["line"] is None
                continue
            assert frame["line"]["text"] == f"! {short}"
            for line in frame["line"]["lines"]:
                assert 0 <= line["left"] and line["right"] <= width and frame["heading"]["top"] <= line["top"] and line["bottom"] <= frame["heading"]["bottom"], (width, short)


def test_the_two_cards_stand_side_by_side_or_one_below_the_other_and_none_is_too_wide(measured):
    for pair, frames in measured["states"].items():
        for width, frame in frames.items():
            market, tracker = (cards(frame)[title] for title in TITLES)
            assert (market["top"] == tracker["top"]) is (width == 1280) and (market["left"] == tracker["left"]) is (width != 1280), (pair, width)
            assert (market["right"] < tracker["left"]) is (width == 1280)
            assert frame["wide"] <= width and all(card["right"] <= width for card in frame["cards"]), (pair, width)
            if width != 700 or measured["letters"] == 0:  # at 700 a tile has room for the page's own letters alone
                assert not market["spilling"] and not tracker["spilling"], (pair, width)


def test_a_large_number_stays_within_its_tile(measured):
    for number, widths in ((EIGHT, (1280, 1000)), (SEVEN, WIDTHS if measured["letters"] == 0 else (1280, 1000))):
        for width in widths:
            assert cards(measured["numbers"][number][width])[TITLES[1]]["spilling"] == [], (number, width)


def test_each_request_stands_on_one_line_with_its_button(measured):
    asked = set()
    for (_, state), frames in measured["states"].items():
        last = cards(frames[1280])[TITLES[1]]["last"]
        if last is not None and last["button"]:
            asked.add(state)
            assert max(line["top"] for line in last["lines"]) < min(line["bottom"] for line in last["lines"]), (state, last)
    assert len(asked) == 3
