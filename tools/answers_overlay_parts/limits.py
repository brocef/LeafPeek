"""One case for each rule of the overlay that the cases by chance do not tell from a wrong one: mostly a limit, just at it and just past it. All are made by hand, and each says which rule it is for.
What has no case here has its reason in rust/books/tests-overlay.md."""

from __future__ import annotations

import json
import random
from collections.abc import Iterator
from typing import Any

from leafpeek.host import hide
from leafpeek.host import overlay_layout as layout

from . import hiding, made
from .hiding import AT_HOME, ODD, UNIX, Case

ASKED: dict[str, Any] = {}  # the functions are those of the other parts


# ---------------------------------------------------------------------------------------------------------------- what a player's logs hide


def _hiding() -> Iterator[Case]:
    def case(name: str, folders: hiding.Folders, text: str, theirs: bool = True, longest: int = hide.LONGEST, cut: bool = False) -> Case:
        return "hide", name, {"folders": folders, "text": text, "theirs": theirs, "longest": longest, "cut": cut}

    shared: hiding.Folders = [["/usr/local", "<folder>"]]
    yield case("only Python's folder may be a shared one", shared, "at /usr/local/logs/core.log now")
    yield case("the operator's home is known from the first folder", [["/home/op/lp", "<folder>"]], "at /home/op/letters now")
    yield case("a folder between the home and a known one", AT_HOME, "at ~/lp-secret now", theirs=False)
    yield case("a sign of an address in a folder's name, in plain letters", UNIX, "at /srv/my=plugins/x%20y now")
    yield case("a code of JSON at the very start", UNIX, "\\u002fdata/accounts/17/x")
    yield case("a folder that begins with a letter is on no disk", [["data", "<folder>"], ["lp\\x", "<plugins>"]], "at /data/x and /lp\\x/y now")
    yield case("a code of one byte between two letters", UNIX, "at /data/accounts\\x2f\\x31\\x37/x now")
    yield case("a code in base 8", UNIX, "at /data/accounts\\05717/x now")
    yield case("one letter of a name in two halves, the others plain", ODD, "at /srv/ops/日本語 \\ud83c\\udfae \"x\"/17/y now")
    room = hiding._made(json.dumps(UNIX)).longest
    whole = "at /data/accounts/17/x " + "z" * (100 + room - 23)
    for more in (0, 1):
        yield case(f"as long as is read, and {more} more", UNIX, whole + "z" * more, longest=100)


# ------------------------------------------------------------------------------------------------------- what is kept clear, and where things stand


def _card(name: str, units: int, **more: Any) -> dict[str, Any]:
    return {"name": name, "width": 360, "units": units, "bar": 24, "line": 16, "foot": 28, "folded": False, "more_open": False, "unfold": False, "dragged": None, **more}


def _step(now: float, areas: dict[str, Any], cards: list[Any], right: float | None = None, bottom: float | None = None, status_bar: float = 566, **more: Any) -> dict[str, Any]:
    """A picture of 800 x 600. The band begins at 542, and the first column, at 8, runs from 142 to 392."""
    return {"view": {"areas": areas, "status_bar": status_bar, "minimap_right": right, "minimap_bottom": bottom}, "now": now, "picture": [800, 600], "scale": 1, "text_size": 1, "dock": [200, 26],
            "dock_dragged": None, "notices": None, "cards": cards, "window": None, **more}


def _twice(areas: dict[str, Any], cards: list[Any], **more: Any) -> list[dict[str, Any]]:
    """The picture where the areas are new, and the one where they count."""
    return [_step(0, areas, cards, **more), _step(1, areas, cards, **more)]


def _keep_out() -> Iterator[Case]:
    def case(name: str, steps: list[dict[str, Any]]) -> Case:
        return "layout", name, {"steps": steps}

    yield case("a status bar below the picture", [_step(0, {}, [], status_bar=800)])
    for right in (120.8, 128.8):  # the second is the area's own right edge, and 128.8 - 8.1 has another last digit than 120.7
        area = [8.1, 0, 120.7, 90]
        yield case(f"the minimap's edge at {right}", _twice({"minimap": area}, [], right=right))
    wide = {"minimap": [300, 20, 190, 140]}
    yield case("the minimap ends left of where it was held", [*_twice(wide, [], right=490, bottom=160), _step(1.5, wide, [], 280, 160)])
    shop = {"shop": [400, 200, 100, 100]}
    yield case("an area that goes and comes back is new", [*_twice(shop, []), _step(2, {}, []), _step(2.5, shop, []), _step(3.1, shop, [])])
    for time in (0.49, 0.5):
        minimap = {"minimap": [8, 0, 190, 90]}
        yield case(f"a minimap for {time} s", [_step(0, minimap, [], 198), _step(time, minimap, [], 198), _step(time, {}, []), _step(time + 1, {}, [])])
    for by in (2, 2.05):
        moved = {"shop": [400 + by, 200, 100, 100]}
        yield case(f"an area moves by {by}", [*_twice(shop, []), _step(2, moved, []), _step(2.6, moved, [])])
    for bottom in (130, 130.1):  # with its margin and the gap it reaches 142, where the cards begin, or past it
        yield case(f"a minimap down to {bottom}", [_step(0, {"minimap": [8, 20, 190, 90]}, [], 198, bottom)])
    low = {"minimap": [8, 20, 250, 140]}
    for by in (2, 2.05):
        yield case(f"the minimap moves down by {by}", [_step(0, low, [], 258, 200), _step(1, {"minimap": [8, 20 + by, 190, 140]}, [], 198, 180)])
    for time in (60.9, 61):
        smaller = {"minimap": [8, 20, 190, 140]}
        yield case(f"a smaller minimap for {time - 1:g} s", [_step(0, low, [], 258, 200), _step(1, smaller, [], 198, 180), _step(time, smaller, [], 198, 180)])
    # The card's lines went from 226 pixels to 153, which end just above the shop: only the height that it had would reach that.
    tall, short, below = _card("alpha", 12), _card("alpha", 7, line=17), {"shop": [8, 304, 100, 50]}
    for time in (3.95, 4):
        yield case(f"a card's height is held for {time - 1:g} s", [_step(0, {}, [tall]), _step(1, {}, [short]), _step(3.4, below, [short]), _step(time, below, [short])])


def _placement() -> Iterator[Case]:
    def case(name: str, *steps: dict[str, Any]) -> Case:
        return "layout", name, {"steps": list(steps)}

    full, wide = _card("alpha", 14), {"picture": [1280, 600]}
    for width in (474, 484, 494):
        yield case(f"a second column at {width + 16}, beside the chat box or not", _step(0, {}, [{**full, "width": width}, _card("beta", 20)], **wide))
    for name, area in (("the left", [-50, 100, 54, 80]), ("the right", [372, 100, 100, 80])):
        yield case(f"an area that touches the column on {name}", *_twice({"shop": area}, [_card("alpha", 3)]))
    blocks = {"inventory": [0, 150, 300, 400]}
    for bottom in (140, 142, 145):
        yield case(f"what kept a card out of a column ends at {bottom}", *_twice({**blocks, "shop": [300, 50, 200, bottom - 54]}, [_card("alpha", 9)], **wide))
    yield case("what kept a card out of a column begins at its right edge", *_twice({**blocks, "shop": [372, 200, 100, 200]}, [_card("alpha", 9)], **wide))
    for width in (736, 735.9):
        yield case(f"a second column in a picture {width} wide", _step(0, {}, [full, _card("beta", 3)], picture=[width, 600]))
    for units in (14, 15):
        yield case(f"a dragged card with {units} lines", _step(0, {}, [_card("alpha", units, more_open=True, dragged=[100, 20])]))
    for width in (618, 618.1):
        yield case(f"a dock that is {width} wide", _step(0, {}, [], dock=[width, 26]))
    low = {"inventory": [0, 210, 800, 400]}  # leaves 56 above it, too little for four lines
    yield case("a folded card's lines get fewer meanwhile", *_twice(low, [_card("alpha", 4)]), *(_step(now, low, [_card("alpha", 1)]) for now in (1.5, 4.45, 4.5, 7.5)))
    first = _card("alpha", 13)  # it ends at 384, so that the next begins at the column's end
    yield case("a title bar at a column's end goes to the next column", _step(0, {}, [first, _card("beta", 3, folded=True)]))
    yield case("a title bar at a column's end, with no other column", *(_step(now, {}, [first, _card("beta", 3, folded=True, width=width)]) for now, width in ((0, 460), (1, 460), (5, 360), (6, 360))))
    whole = {"shop": [0, 0, 800, 600]}
    yield case("a folded card with no place at all", *_twice(whole, [_card("alpha", 20, folded=True, more_open=True)]))
    for units in (4, 5):
        yield case(f"an open card of {units} lines with no place at all", *_twice(whole, [_card("alpha", units, unfold=True, more_open=True)]))
    narrow = {"picture": [400, 600]}
    around = {"minimap": [0, 100, 400, 100], "shop": [0, 282, 400, 300]}  # 66 pixels between them, without the gaps
    yield case("a dimmed card's held height ends above what lies just below it", *_twice(around, [_card("alpha", 4, unfold=True)], **narrow), _step(1.5, around, [_card("alpha", 2, unfold=True)], **narrow))
    room = _card("alpha", 9)
    steps = [_step(0, blocks, [room], picture=[400, 600]), _step(1, blocks, [room], picture=[400, 600]), _step(1.5, {}, [room], picture=[400, 600])]
    for time in (7.45, 7.5):
        yield case(f"a card folded for want of room fits again for {time - 4.5:g} s", *steps, *(_step(now, {}, [room], picture=[400, 600]) for now in (4.5, time)))
    for past_it in (0, 0.98e-6, 1e-6, 1.02e-6):  # a sum of sizes may pass a limit by a millionth of a pixel
        yield case(f"a card's fewest lines reach {past_it} past the end", _step(0, {}, [_card("alpha", 4, line=(250 - 34 + past_it) / 4, width=460)]))
        yield case(f"a card's lines reach {past_it} past the end", _step(0, {}, [_card("alpha", 6, line=(250 - 34 + past_it) / 6, width=460)]))
        yield case(f"an open card reaches {past_it} past the band", _step(0, {}, [_card("alpha", 20, line=(400 - 34 - 28 + past_it) / 20, width=460, more_open=True)]))
        yield case(f"a card is {past_it} wider than its column", _step(0, {}, [_card("alpha", 14, width=200), _card("beta", 3, width=200), _card("gamma", 3, width=384 + past_it)], picture=[600, 600]))
        # Without a place it is drawn in the column that it had, unless that is now too narrow: then in that of the card before it.
        before = [_card("alpha", 14, width=200), _card("beta", 14, width=100), _card("delta", 3, width=100)]
        yield case(f"a dimmed card is {past_it} wider than its column", _step(0, {}, [before[0], _card("gamma", 20, width=100, unfold=True)], picture=[600, 600]), _step(0.1, {}, [*before, _card("gamma", 20, width=384 + past_it, unfold=True)], picture=[600, 600]))
    end = {"shop": [8, 392, 100, 50]}
    yield case("a card's lines end just at the column's end, on an area", _step(0, end, []), _step(1, end, [_card("alpha", 12, line=18)]))
    opened = _card("alpha", 30, more_open=True)
    for name, area in (("the left", [-50, 300, 54, 80]), ("the right", [372, 300, 100, 80])):
        yield case(f"an area that touches an open card on {name}", *_twice({"shop": area}, [opened]))
    for width in (618, 618.1):
        yield case(f"notices that are {width} wide", _step(0, {}, [], notices=[width, 40]))
    for height in (506, 506.1):
        yield case(f"notices that are {height} high", _step(0, {}, [], notices=[100, height]))
    for x, y in ((558, 300), (300, 358), (136, 300), (300, 272)):  # a title bar right of, below, left of and above an area that is kept clear from 496 to 558 and from 296 to 358
        yield case(f"a dragged card touches an area at {x}, {y}", *_twice({"shop": [500, 300, 54, 54]}, [_card("alpha", 3, folded=True, dragged=[x, y])], picture=[1280, 600]))


def _columns() -> Iterator[Case]:
    """The columns through several pictures: found by chance, and made as small as they tell their rule."""
    def case(name: str, picture: list[float], *steps: tuple[float, dict[str, Any], list[Any]]) -> Case:
        return "layout", name, {"steps": [_step(now, areas, cards, picture=picture) for now, areas, cards in steps]}

    usual, long, bar = [800, 600], _card("delta", 14), _card("delta", 14, folded=True)
    yield case("a card that goes back to an earlier column leaves the later one its cards", [600, 600],
               (1, {}, [_card("delta", 14, width=200), _card("gamma", 14), _card("alpha", 3, width=460), _card("beta", 14)]))
    before, shop, party, inventory = _card("alpha", 14, width=100), {"shop": [0, 150, 370, 220]}, {"party": [8, 142, 100, 60]}, {"inventory": [376, 160, 200, 300]}
    folded, few, last = {**before, "folded": True}, _card("beta", 3, width=460), [_card("delta", 14, width=460), _card("gamma", 14)]
    yield case("a column with only a dimmed card counts as one with a card", usual, (3, shop | party, [before, few, *last]), (4, party, [few, *last]), (6.9, {}, [folded, few, *last]), (7.9, inventory, [folded, few, *last]),
               (8.9, inventory, [folded, {**few, "unfold": True}, *last]))
    wide, narrow = _card("gamma", 13, width=460), _card("gamma", 13, width=100)
    yield case("an open card is not held like the title bar that it was", usual, (0, {}, [wide, long]), (0.5, {}, [narrow, bar]), (3.4, {}, [narrow, bar]), (4.4, {}, [narrow, long]))
    yield case("a title bar just at a column's end stays there as long as nothing else is free", usual, (0, {}, [wide, long]), *((now, {}, [narrow, long]) for now in (0.5, 3.4, 3.9)))
    others = [_card("delta", 9), _card("gamma", 14, width=460), _card("alpha", 3)]
    yield case("a title bar just at a column's end counts as past it", usual, (0, {}, [_card("beta", 14, folded=True), *others]), (2.9, {}, [_card("beta", 14), *others]))
    few, long = {**few, "name": "alpha"}, _card("beta", 14)
    yield case("a title bar past its column's end stays there though a later column is free", usual, (0.5, shop, [few, long]), (4, {"inventory": [0, 200, 370, 220]}, [few, long]), (5, inventory, [long]))
    before, long, last = _card("alpha", 14, width=200), _card("delta", 13), [_card("gamma", 3)]
    yield case("a title bar goes back to its column's top", usual, (3.4, {}, [before, long, *last]), (4.4, {}, [before, *last]))


# ----------------------------------------------------------------------------------------------------------------- what the player asks, and chooses


def _asked() -> Iterator[Case]:
    def controls(name: str, *steps: tuple[float, list[Any]], captured: Any = None) -> Case:
        return "own_controls", name, {"started_with": "leafpeek run", "attached": True, "clips": True, "steps": [{"now": now, "captured": captured or ["", -1.0], "do": do} for now, do in steps]}

    capture: dict[str, Any] = {"type": "control", "do": "capture", "delay": 0}
    yield controls("a capture is asked for while one is taken", (100, ["ask", capture, True]), (101, ["step", False, None, capture]), (102, ["ask", capture, True]))
    yield controls("the last moment before a capture", (100, ["ask", capture | {"delay": 3}, True]), (102.98, ["step", False, None]), (103, ["step", False, None]))
    yield controls("a message with another key in place of its own", (100, ["ask", {"kind": "control", "do": "shut_down"}, True]), (100, ["ask", {"type": "control", "do": "capture", "wait": 0}, True]))
    logs = {"type": "control", "do": "open", "what": "logs", "owner": "core"}
    yield controls("what opening a place reported is told for 10 s", (100, ["ask", logs, True]), (100, ["step", False, "a report"]), (109.9, ["pass_on"]), (110, ["pass_on"]))
    yield "holds", "the mouse at each edge of an area", {"area": [10, 20, 30, 40], "points": [None, [10, 20], [9.9, 30], [39.9, 59.9], [40, 30], [15, 19.9], [15, 60], [15, 30], [50, 30], [15, 70], [0, 30], [15, 0]]}

    window = {"screen": [0, 0, 1000, 700], "drawing": [1000, 700], "frame": [0, 0, 1000, 730]}
    view = {"scale": 13, "plugins": [], "share": {"surface": "window"}}
    for across, down in ((2, 2), (2.05, 0), (0, 2.05), (5, 0), (0, 5)):
        yield "shared_place", f"a shared picture {across} wider and {down} higher than the window", {"window": window | {"frame": [0, 0, 1000 - across, 730 - down]}, "scale": 1, "view": view | {"picture": [1000, 730]}}
    yield "shared_place", "the screen's scale is not known", {"window": window, "scale": None, "view": view}

    def over(name: str, *times: float, draws: Any = ("well",)) -> Case:
        return "over_the_game", name, {"log_words": True, "placed": False, "steps": [{"now": now, "window": None if draws == ("well",) else [10, 20, 1024, 768, 1024, 768], "backing": 1, "pointer": None, "draws": list(draws)} for now in times]}

    yield over("the game is looked for at the start and each 2 s", 0, 1.95, 2)
    yield over("before the clock's start nothing is looked for", -0.02, 0)
    yield over("a dialog alone is drawn", 0, draws=("one dialog",))


def _chosen() -> Iterator[Case]:
    def settings(name: str, content: Any, *steps: Any) -> Case:
        return "overlay_settings", name, {"content": json.dumps(content).encode().hex(), "beside": [], "steps": [{"do": ["read"], "refused": []}, *({"do": step, "refused": refused} for step, refused in steps)]}

    for delay in (-1, 0, 30, 31):
        yield settings(f"a delay of {delay}", {"places": {}, "settings": {"capture_delay": delay}})
    yield settings("what an older LeafPeek kept at the top of the file", {"places": {}, "text_size": 1.15, "capture_delay": 5}, (["take_over", {"plugins": [], "earlier": {}}], []))
    yield settings("a file is written again after a second", {"places": {}}, (["fold", "alpha"], []), (["save", 10], ["write"]), (["keep_trying", 10.98], []), (["keep_trying", 11], []))
    groups = {f"show_{number}": True for number in range(1002)}
    yield settings("no more than a thousand choices are taken over", {"places": {}}, (["take_over", {"plugins": [{"name": "alpha"}], "earlier": {"alpha": groups}}], []))
    names = {"show_" + "g" * more: True for more in (194, 195, 196)}
    yield settings("the longest name of a group", {"places": {}}, (["take_over", {"plugins": [{"name": "alpha"}], "earlier": {"alpha": names}}], []))

    def window(name: str, *steps: tuple[list[Any], int], notice: str = "", groups: Any = (), problem: str = "") -> Case:
        given = {"text_size": 1.0, "delay": 0, "capture": True, "page": True, "capture_text": "Capture", "shut_down_text": "Shut down", "notice": notice}
        listed = [{"name": f"plugin-{number}", "title": f"Plugin {number}", "on": not problem, "problem": problem, "shown": True, "groups": [{"name": group, "description": "", "shown": True} for group in groups]} for number in range(11)]
        return "settings_window", name, {"steps": [{"before": before, "plugins": listed[:count], "controls": given, "left": 10, "top": 40, "scale": 1, "press": None} for before, count in steps]}

    for count in (4, 5, 6):
        yield window(f"a list of {count} plugins", (["toggle"], count))
    yield window("the list gets shorter", (["open_at", "plugin-10"], 11), ([], 10), ([], 9))
    yield window("the last plugin in view is chosen", (["open_at", "plugin-4"], 7), (["open_at", "plugin-5"], 7))
    yield window("the names of groups at their longest", (["toggle"], 1), groups=["a" * letters for letters in (14, 15, 16, 17)])
    for letters in range(17, 36, 2):  # of "off: …", beside the plugin's title
        yield window(f"a problem of {letters} letters", (["toggle"], 2), (["toggle"], 0), (["toggle"], 6), problem="p" * letters)
    for name, notice in (("a word as long as a row, after another", "ab " + "c" * 42), ("a word longer than a row, after a full one", "a" * 42 + " " + "c" * 45), ("a word longer than a row, after a row that is full with its space", "a" * 41 + " " + "c" * 45),
                         ("a word longer than a row, after a short one", "ab " + "c" * 45)):
        yield window(name, (["toggle"], 0), notice=notice)


# ------------------------------------------------------------------------------------------------------------------------------ what is drawn


def _drawn() -> Iterator[Case]:
    def card(name: str, *parts: dict[str, Any], **more: Any) -> Case:
        return "card", name, {"parts": list(parts), "title": "a", "scale": 1, "text_size": 1, "icons": True, "place": [8, 142, 1], "cap": 14, "folded": False, "more_open": False, "at": None, "budget": 30, "dragged": False, **more}

    def stat(part: str = "neutral", label: str = "a", **value: Any) -> dict[str, Any]:
        return {"type": "stat", "label": label, "tone": part, "value": {"number": 7, **value}}

    yield card("five stats stand two by two", *(stat(number=number) for number in range(5)))
    yield card("a stat's mark is for its own tone", stat("good", tone="bad"), stat(label="a much longer label"))
    yield card("a stat's tone that has no mark", stat("info"), stat(label="a much longer label"))
    yield card("a stat's own mark in its part's tone", stat("good", mark="up"), stat(label="a much longer label"))
    yield card("a stat's mark in its part's tone", stat("good"), stat(label="a much longer label"))
    for strength in (0, 1):
        yield card(f"a value of strength {strength}", stat(tone="good", strength=strength))
    for letters in (30, 44):  # some letters of the unit fit, or not even its sign
        yield card(f"a unit beside a figure of {letters // 2} letters", stat("good", text="m" * (letters // 2), number=None, unit="mesos per hour and more"), stat("good"))
    for mark in ("auto", "up"):
        yield card(f"toned pairs whose value has the mark {mark}", {"type": "pairs", "tone": "good", "pairs": [{"label": "a", "value": {"number": 7, "mark": mark}}]})
    yield card("a long notice on a card", {"type": "notice", "tone": "bad", "text": "the party quester's timer runs " * 12})
    yield card("an empty notice on a card", {"type": "notice", "tone": "bad", "text": ""})
    for fraction in (0, 0.02):
        yield card(f"progress of {fraction}", {"type": "progress", "label": "a", "fraction": fraction, "text": "b"})
    yield card("progress whose text leaves its empty label no room", {"type": "progress", "label": "", "fraction": 1, "text": "m" * 90})
    yield card("an open card without lines", more_open=True)
    yield card("a table without rows, and nothing to say of it", {"type": "table", "columns": ["a"], "rows": [], "empty": ""})
    for tone in ("neutral", "good"):
        yield card(f"so many columns that a {tone} table is too wide", {"type": "table", "tone": tone, "columns": ["title"] * 24, "rows": [{"cells": [{"text": "cell"}] * 24}]})
    yield card("icons one pixel wide and one pixel high", {"type": "table", "columns": ["a", "b"], "rows": [{"cells": [{"text": "a", "item": 9001}, {"text": "b", "item": 9002}]}]})

    def notices(name: str, *given: list[Any]) -> Case:
        return "notices", name, {"notices": list(given), "scale": 1, "text_size": 1, "x": 30.5, "y": 44}

    yield notices("a notice without words", ["", "bad", None])

    def texts(name: str, text: str, most: float, step: str = "small", lines: int = 2) -> Case:
        return "texts", name, {"text": text, "step": step, "scale": 1, "text_size": 1, "most": most, "lines": lines, "short_title": None}

    font = layout.Sizes(1, 1).font("small")
    wide = lambda text: made.measure(text, font.size, face=font.face, weight=font.weight)  # noqa: E731
    for less in (0, 0.98e-6, 1.02e-6):
        yield texts(f"a text {less} wider than its room", "Orange", wide("Orange") - less)
        yield texts(f"a cut text {less} wider than its room", "Orange Mushroom", wide("Orange…") - less)
    for less in (0, 0.01):
        yield texts(f"two words {less} wider than a line", "Orange Mushroom", wide("Orange Mushroom") - less)

    # The letters below are of no meaning: they were found by chance, and are just as wide as it takes to tell one limit from the next
    def row(name: str, *pieces: str | dict[str, Any], wrap: bool = False, mark: str | None = None) -> Case:
        """A row of plain texts, and of buttons, which are written in brackets."""
        made_of = [{"button": piece[1:-1], "id": "b"} if piece.startswith("[") else {"text": piece} for piece in pieces]
        return card(name, {"type": "row", "pieces": made_of, **({"wrap": True} if wrap else {}), **({"mark": mark} if mark else {})}, icons=False)

    yield row("a button that is too wide beside a mark", "[ejfbdaalkjdbkekhlehbifbeadkfeehgkbgfhiigdkache]", mark="up")
    yield row("a short button is dropped after a long one", "[fabfeffibilielefifaijgalkdlkajleakdilijjcbecijlceheeg]", "j", "[chi]")
    yield row("a sign for what was dropped, where nothing was cut", "[lhhhgaffbckichkidiilba lcgdkjgljealbhd]", "haailhjb", "[gfildjl ccdgaja]")
    yield row("a button that just has no room", "[dkgejfj jhbgkclhckeeihckglcilhladfhkjkgjfigikcelalefk]")
    yield row("a word that is cut where a line has just no room for it", "[ieaif]", "dicabbia", "bijgfeeaibgecdjkfgkcdjacfdjgkbagjfabihfhlbbjdlkehliclkbdbfdbjeaeakdbgdicjki", wrap=True)
    yield row("a word too long for a line, after a button", "[egcjfjckifaadagkagifilfcabblggkabbabhdcedhcackcljc]", "kfifdjffibklfbdcheeljablceddaekhekaciiahlaallidhddkiiijhfkjlibkeeihkeljjlfd", wrap=True)
    yield row("a word too long for a line, after another", "bibjjefillfacjlckdihfeiajibfceheeihdchdlijcdkdklg iklacijbfhkjkbdfadlkalkfjlekllcfbclbfabbkaiefghkaheabcii", wrap=True)
    yield row("a word that just has a line of its own", "glefehhabiejibdcfjajhbhkhl abighghaiaiaijcdagaeadchibafflekkciicccijcidcjlljehkllehaiiejca", wrap=True)
    yield row("two words too long for a line", "fhlkcbejcaflgggfcefgiibcekfildfgbbkgijgbkifffgbafghcde fajbbdkdllfihlbgkgdadfihdjdacbcggjlhbdbhelbkcijaclblkgakh", wrap=True)
    yield row("two buttons and a text in lines", "[hdgbegakfk]", "[bdkacfjbjlgbjdffdeifakfbfjgfhgddahhbji]", "i kd cd ke", wrap=True)
    yield card("an empty button that is pressed", {"type": "row", "pieces": [{"text": "seller's price a b"}, {"button": "", "id": "r4"}]}, text_size=1.3225, place=[300, 60.25, 0.8], cap=4, budget=1)
    yield card("a pair whose value is just too wide", {"type": "pairs", "tone": "warning", "pairs": [{"label": "exit", "value": "i" * 30}]}, scale=2, text_size=1.3225, place=[300, 142, 0.8], cap=30)
    yield card("a pair whose value is far too wide", {"type": "pairs", "pairs": [{"label": "é", "value": {"text": "Supercalifragilisticexpialidocious-and-more-of-it"}}]}, text_size=2.5, place=[8, 142, 0.8])
    buttons = [{"button": {"text": text, "id": f"b{at}"}} for at, text in enumerate(("a", "price", "1,234", "é"))]
    cells = [{**buttons[0], "item": 288}, "W" * 74, {"text": "a b"}, buttons[1], {"price_range": [1234, 2469]}, {"time": 1779818087.5}, buttons[2], {}, {"text": "min", "item": 228}, buttons[3], {"price_range": [0.125, 1.25]}]
    headings = ["", "of", "", "Item", "Item", "Price", "Item", "Item", "×", "EXP", ""]
    yield card("a table so full that a text has no room", {"type": "table", "columns": headings, "rows": [{"cells": cells}], "title": "hour"}, scale=2, text_size=0.6, place=[12.5, 60.25, 1.3], title="the", budget=0, dragged=True)
    yield row("two words, of which the second begins no line", "dgjgjjcdgfjedklilkbkgbgeicfbe l", "dj", "[lcd]", "d e bi", "jieldkeebalebgfdkbdkhhhihjbedhjgcdhhaligbihijlgfcikeeaegfa", wrap=True)
    yield card("a table whose last row has fewer cells", {"type": "table", "columns": ["", "dhkb"], "rows": [
        {"cells": [{"text": "ekjedlglhcideehd"}, {"button": {"text": "cdcdf geekccihclgfghigijl", "id": "b"}}]}, {"tone": "bad", "cells": [{"button": {"text": "lfhefgjheakdgjfbelgfj", "id": "b"}}]},
    ]}, title="bidddf", icons=False)
    yield card("an icon in the middle of a high row", {"type": "table", "columns": ["日本語のとても長い名前"], "rows": [{"cells": [{"text": "1,234", "item": 1666}], "id": "t0"}]}, scale=3, text_size=2.5, place=[12.5, 142, 1], cap=6, more_open=True, budget=0)
    yield card("an icon in the middle of a row", {"type": "progress", "label": "min", "text": "a b"}, {"type": "table", "columns": ["Price"], "rows": [{"cells": [{"text": "of", "item": 3197}]}]}, title="EXP", scale=1.5, text_size=0.8696, place=[300, 60.25, 1], more_open=True, at=3, budget=2)
    yield card("a title that is cut just before the arrow", title="khccagcfkkfjblkfkdldlkliadhkiaeeccgedelhjlakbcijhfifccballee", scale=2, text_size=2.19, icons=False, place=[8, 142, 0.75])
    yield notices("a notice of one long word", ["W" * 74, "neutral", 0.01])
    yield "now_line", "a long quiet line in a small picture", {"text": "the Gloves (scroll for ATT 60%) — the seller's price Orange Mushroom", "scale": 1.5, "text_size": 1.3225, "dock": [182, 6, 200, 26], "notices": [182, 36, 300, 60], "keep": [], "taken": [], "picture": [400, 200]}

    line = "now_line", {"text": "The shop does not read now", "scale": 1, "text_size": 1, "dock": [182, 60, 200, 40], "notices": None, "keep": [[[180, 100, 300, 60], "shop", False]], "taken": [], "picture": [1280, 720]}
    yield line[0], "the quiet line stands right of the dock", line[1]


def cases() -> Iterator[Case]:
    for part in (_hiding, _keep_out, _placement, _columns, _asked, _chosen, _drawn):
        yield from part()


def random_cases(chance: random.Random, count: int) -> Iterator[Case]:
    """Some of the same cases: more by chance are the other parts' to give."""
    yield from chance.choices(list(cases()), k=count)
