"""LeafPeek's three plugins show and keep the same as programs and in the host's own Python (criterion 2 of "host and shipped plugins
without threads or programs"), over one made-up sequence: every seller and title in it is invented."""

from __future__ import annotations

import datetime
import json
import sys
import time
from pathlib import Path

import pytest

from both_ways import Way
from leafpeek.engine.state import Event
from leafpeek.host.driven import SamePython
from leafpeek.plugins.market_analyzer.store import Store
from test_market_analyzer import row, shop, traded

CLOCK = Path(__file__).parent / "moved_clock"
WALL = 1_790_000_000.0  # the wall clock at the first step; it moves a second with each
STEPS = 50
AREA = {"x": 100, "y": 50, "width": 300, "height": 400, "reason": "", "scale": 1}
FIRST = [row("Opal", 800, 5), row("Garnet", 900, 3, place=(0, 40, 200, 36)), None]
SECOND = [row("Opal", 1200, 5), row("Topaz", 700, 2, place=(0, 40, 200, 36))]
SOLD = [row("Opal", 1200, 2), row("Topaz", 700, 0, sold=True, place=(0, 40, 200, 36))]


def shop_at(step):
    """Seller A's shop for 14 seconds, which ends by time; then Seller B's, twice, the second time with fewer things and still open at the end."""
    if 10 <= step < 24:
        return shop(FIRST, "Seller A")
    if 30 <= step < 33:
        return shop(SECOND, "Seller B")
    return shop(SOLD, "Seller B") if step >= 38 else None


def exp_at(step):
    return 1000 + 50 * max(0, min(step, 9) - 3) - (200 if step >= 27 else 0)


def state_at(step):
    now = 1000.0 + step
    value = lambda what: {"value": what, "read_at": now, "visible": True}  # noqa: E731
    values = {"level": value(41), "exp": value(exp_at(step)), "exp_percent": value(20.0), "map": value({"street": "Hidden Street", "name": "Free Market <1>", "id": None})}
    areas = {"exp_text": AREA, "level_badge": AREA}
    if (found := shop_at(step)) is not None:
        values["player_shop"], areas["player_shop"] = value(found), AREA
    return {"time": now, "picture_time": now, "new_picture_time": now, "values": values, "areas": areas, "scale": 1, "text_size": 1.0}


def events_at(step):
    def event(kind, **data):
        return Event(kind, 1, 1000.0 + step, 100 * step + len(found), data)

    found = []
    if step == 1:
        found.append(event("stint_started"))
    if 4 <= step <= 9:
        found.append(event("exp_progress", amount=50, across_gap=False))
        found.append(event("mesos_gained", amount=30))
    if step == 8:
        found.append(event("item_gained", item="Opal Ore", count=2, id=None))
    if step == 27:
        found.append(event("exp_progress", amount=-200, across_gap=False))
        found.append(event("died", exp_lost=200, across_gap=False))
    return found


MESSAGES = {3: {"type": "click", "plugin": "progression_tracker", "id": "Start session"},
            26: {"type": "input", "plugin": "market_analyzer", "id": "search", "text": "Opal"},
            31: {"type": "setting", "plugin": "market_analyzer", "name": "good_deal_percent", "value": 0},
            35: {"type": "turn", "plugin": "debugger", "on": False}, 37: {"type": "turn", "plugin": "debugger", "on": True}}


@pytest.fixture
def clock(tmp_path, monkeypatch):
    """The wall clock of this Python and of every program started from now on. Called with a time, it moves there."""
    path = tmp_path / "clock"
    path.write_text(repr(WALL), encoding="utf-8")
    monkeypatch.setenv("LEAFPEEK_TEST_CLOCK", "")  # for the import below, which must change nothing by itself
    monkeypatch.syspath_prepend(CLOCK)
    monkeypatch.delitem(sys.modules, "sitecustomize", raising=False)
    import sitecustomize
    now, moved = sitecustomize.moved(path)
    monkeypatch.delitem(sys.modules, "sitecustomize")
    import os
    monkeypatch.setenv("LEAFPEEK_TEST_CLOCK", str(path))
    monkeypatch.setenv("PYTHONPATH", os.pathsep.join([str(CLOCK), os.environ["PYTHONPATH"]]))
    monkeypatch.setattr(time, "time", now)
    monkeypatch.setattr(datetime, "datetime", moved)
    return lambda at: path.write_text(repr(at), encoding="utf-8")


def seeded(folder):
    """Shops seen before, so that the open ones have market prices beside their rows."""
    (folder / "market_analyzer").mkdir(parents=True)
    store = Store(folder / "market_analyzer" / "scans.sqlite3")
    for number, seller in enumerate(("Seller C", "Seller D", "Seller E", "Seller F")):
        for name, each in (("Opal", 1000), ("Garnet", 850), ("Topaz", 720)):
            traded(store, seller, name, each + 10 * number, WALL - 100)
    store.close()
    return folder


def compare(tmp_path, clock, left_out=()):
    """Both ways through the whole sequence, with equal drawings and problems after each step, and equal files at the end. What the second
    way showed at each step, the kept files, and what its database held while the shops were open. `left_out` are messages, by their step, that the second way does not get."""
    programs, same = Way(seeded(tmp_path / "programs"), None), Way(seeded(tmp_path / "same"), SamePython)
    shown, kept = [], []
    try:
        for step in range(STEPS):
            clock(WALL + step)
            for way in (programs, same):
                if step in MESSAGES and not (way is same and step in left_out):
                    way.send(MESSAGES[step])
            wanted, found = (way.step(state_at(step), events_at(step)) for way in (programs, same))
            assert found == wanted, f"at step {step}"
            assert same.journals() == []
            shown.append({name: (on, problem, drawing) for name, on, problem, drawing in found})
            kept.append(same.database("select seller, seen, finished from visits where seller in ('Seller A', 'Seller B') order by id"))
    finally:
        for way in (programs, same):
            way.plugins.close()
    assert same.files() == programs.files()
    return shown, same.files(), kept


def texts(drawing):
    """Every text of a drawing, in one."""
    return json.dumps(drawing, ensure_ascii=False)


def test_the_three_plugins_show_and_keep_the_same_both_ways(tmp_path, clock):
    shown, files, kept = compare(tmp_path, clock)
    assert STEPS >= 40 and all(problem == "" for step in shown for _, problem, _ in step.values())
    # Each part of the sequence did something: two empty drawings are equal too.
    tracker = [step["progression_tracker"][2] for step in shown]
    assert "Start session" in texts(tracker[2]) and tracker[2]["data"] is None and tracker[3]["data"]["status"] == "running"
    assert (tracker[9]["data"]["exp"], tracker[9]["data"]["mesos"]) == (300, 180) and "2 × Opal Ore" in texts(tracker[9])
    assert tracker[27]["data"]["exp_lost"] == 200 and "lost 200" in texts(tracker[27])
    debugger = [step["debugger"] for step in shown]
    assert "Seller A" in texts(debugger[12]) and "Seller A" not in texts(debugger[28]) and "died" in texts(debugger[28])
    assert [on for on, _, _ in debugger[34:38]] == [True, False, False, True] and debugger[36][2]["panel"] == [] and "Seller B" in texts(debugger[38])
    market = [step["market_analyzer"][2] for step in shown]
    assert "Seller A" in texts(market[12]["panel"]) and "%" in texts(market[30]["shapes"])
    assert "0 good deals" in texts(market[30]["panel"]) and "1 good deal," in texts(market[31]["panel"])
    assert "Seller A's shop" in texts(market[12]["overview"]) and "listings recorded" in texts(market[28]["overview"])
    assert "running, 0 min" in texts(tracker[9]["overview"]) and "lost 200" in texts(tracker[27]["overview"]) and debugger[12][2]["overview"] is None
    assert '"value": "Opal"' in texts(market[26]["web_panel"]) and '"value": "Opal"' not in texts(market[25]["web_panel"])
    # A visit is written at once, again after 10 seconds, and ends 2 seconds after its shop was last seen, here with the second picture without it,
    # since the pictures come one a second; the last one ends with the plugin.
    assert kept[10] == kept[19] == [("Seller A", WALL + 10, 0)] and kept[20] == kept[24] == [("Seller A", WALL + 20, 0)]
    assert kept[25] == [("Seller A", WALL + 23, 1)]
    assert kept[37][1:] == [("Seller B", WALL + 32, 1)] and kept[38][1:] == [("Seller B", WALL + 38, 0)]  # soon seen again, so the same visit goes on
    assert kept[-1][1:] == [("Seller B", WALL + 48, 0)]
    (last,) = [line for line in files["market_analyzer/scans.sqlite3"] if line.startswith('INSERT INTO "visits"') and "'Seller B'" in line]
    assert f",{WALL + 49!r},1," in last  # written as ended when the plugin ended, after 48
    assert files["progression_tracker/current.json"]["exp"] == 300 and files["progression_tracker/current.json"]["exp_lost"] == 200
    assert files["progression_tracker/current.json"]["started"].startswith(datetime.datetime.fromtimestamp(WALL + 3).strftime("%Y-%m-%dT%H:%M:%S"))


@pytest.mark.parametrize("step", sorted(MESSAGES), ids=lambda step: f"{MESSAGES[step]['type']} at {step}")
def test_the_comparison_notices_a_message_that_was_lost(tmp_path, clock, step):
    with pytest.raises(AssertionError, match=f"at step {step}"):
        compare(tmp_path, clock, left_out=[step])
