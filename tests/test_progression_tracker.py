"""Sessions of the progression tracker."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pytest
import yaml

from conftest import make_window
from leafpeek.builtin import status_bar
from leafpeek.engine.helping import Running
from leafpeek.engine.state import GameState
from leafpeek.extend import Reading
from leafpeek.plugin import Area, Button, Event, State, Value
from leafpeek.plugins.progression_tracker import main
from leafpeek.plugins.progression_tracker.main import Tracker


class Player:
    def __init__(self, folder):
        self.tracker, self.time = Tracker(), 1000.0
        self.tracker.open(folder)
        self.values = {"exp": Value(20_000, 0.0, True), "exp_percent": Value(20.0, 0.0, True)}
        self.areas = {}  # why each reader read nothing in the last picture, as the host sends it

    def rows(self):
        return self.tracker.rows(State(self.time, self.values, self.areas))

    def text(self):
        return "\n".join(" ".join(p.text if isinstance(p, Button) else p for p in row.parts) for row in self.rows())

    def press(self, text):
        next(p for row in self.rows() for p in row.parts if isinstance(p, Button) and p.text == text).action()

    def after(self, seconds, exp=0, mesos=0, item=None, id=None):
        self.time += seconds
        for kind, d in (("exp_progress", {"amount": exp, "across_gap": False}), ("mesos_gained", {"amount": mesos}), ("item_gained", {"item": item, "count": 1, "id": id})):
            if d.get("amount") or item and kind == "item_gained":
                self.tracker.add(Event(kind, 1, self.time, 1, d))


@pytest.fixture
def player(tmp_path):
    return Player(tmp_path)


def saved(folder):
    return [json.loads(line) for line in (folder / "sessions.jsonl").read_text(encoding="utf-8").splitlines()]


def test_nothing_counts_before_a_session_and_while_it_is_paused(player, tmp_path):
    player.after(5, exp=999, mesos=999, item="Firewood")
    player.press("Start session")
    player.after(60, exp=1000, mesos=50, item="Charm of the Undead", id=4000020)
    player.press("Pause")
    player.after(600, exp=999, mesos=999, item="Firewood")
    assert "paused" in player.text() and "1 min 00 s" in player.text()
    player.press("Resume")
    player.after(60, exp=1000, mesos=50, item="Charm of the Undead", id=4000020)
    shown = player.text()
    assert "2 min 00 s" in shown and "EXP gained              2,000" in shown and "mesos                   100" in shown and "2 × Charm of the Undead" in shown and "Firewood" not in shown
    player.press("End")
    player.after(60, exp=999)
    assert "ended" in player.text() and "2,000" in player.text() and "Start session" in player.text()
    (session,) = saved(tmp_path)
    assert (session["seconds"], session["exp"], session["mesos"]) == (120, 2000, 100)
    assert session["items"] == [{"name": "Charm of the Undead", "game_id": 4000020, "count": 2}]
    player.press("Start session")
    assert "EXP gained              0" in player.text()


def test_rates_leave_out_the_pause(player):
    player.press("Start session")
    player.after(1, exp=1000, mesos=50)  # the first only starts the clock
    player.after(60, exp=1000, mesos=50)
    player.press("Pause")
    player.after(300)
    player.press("Resume")
    player.after(60, exp=1000, mesos=50)  # 60,000 EXP and 3,000 mesos per hour; 80,000 EXP to go
    assert "EXP per hour            60,000" in player.text() and "mesos per hour          3,000" in player.text() and "1 h 20 min" in player.text()


def tell(player, kind, **data):
    player.tracker.add(Event(kind, 1, player.time, 1, data))


def test_deaths_are_shown_apart_and_a_corrected_misread_adds_nothing(player):
    player.press("Start session")
    for amount in (500, 90_000, -90_000, None):
        tell(player, "exp_progress", amount=amount, across_gap=False)
    tell(player, "exp_progress", amount=-200, across_gap=False)
    tell(player, "died", exp_lost=200, across_gap=False)
    tell(player, "exp_progress", amount=-50, across_gap=False)
    tell(player, "death_updated", exp_lost=250)
    assert "EXP gained              500   lost 250" in player.text()


def test_exp_gained_in_a_pause_is_not_counted_when_the_status_bar_was_covered(player):
    player.press("Start session")
    player.press("Pause")
    player.values["exp"] = Value(20_000, 0.0, False)
    player.press("Resume")
    for amount in (800, 30):
        player.time += 1
        tell(player, "exp_progress", amount=amount, across_gap=amount == 800)
    assert "EXP gained              30" in player.text()


def test_time_without_the_game_does_not_count(player):
    player.press("Start session")
    player.after(1, exp=1000)
    player.after(60, exp=1000)
    tell(player, "game_window_lost")
    player.after(300)
    assert "1 min 01 s" in player.text()
    tell(player, "game_window_found", size=(1, 1))
    player.after(60, exp=1000)
    assert "2 min 01 s" in player.text() and "EXP per hour            60,000" in player.text()


def test_the_host_stopping_keeps_the_session_for_the_next_time(player, tmp_path):
    player.press("Start session")
    player.after(30, exp=70)
    player.rows()
    player.tracker.close()
    again = Player(tmp_path)
    assert "paused" in again.text() and "EXP gained              70" in again.text() and not (tmp_path / "sessions.jsonl").exists()
    again.press("End")
    again.tracker.close()
    assert [s["exp"] for s in saved(tmp_path)] == [70] and "Start session" in Player(tmp_path).text()


def test_a_crash_keeps_the_session_and_pauses_it(player, tmp_path):
    player.press("Start session")
    player.after(30, exp=70, item="Firewood")
    player.rows()
    again = Player(tmp_path)
    assert "paused" in again.text() and "EXP gained              70" in again.text() and "1 × Firewood" in again.text()
    again.press("Resume")
    again.after(30, exp=30)
    assert "EXP gained              100" in again.text() and "1 min 00 s" in again.text()



def test_a_kept_session_nested_too_deep_is_ignored(tmp_path):
    (tmp_path / "current.json").write_text("[" * 200_000 + "]" * 200_000, encoding="utf-8")  # too deep for Python's JSON reader
    player = Player(tmp_path)
    assert "kept from before" not in player.tracker.notice and player.tracker.session is None

def test_an_event_from_before_the_click_still_counts(player):
    player.press("Start session")
    player.after(10, exp=5)
    player.rows()
    player.press("Pause")
    player.tracker.add(Event("exp_progress", 1, player.time - 0.1, 1, {"amount": 7, "across_gap": False}))
    assert "EXP gained              12" in player.text()


def test_a_death_in_a_pause_does_not_change_an_earlier_one(player):
    player.press("Start session")
    player.after(1, exp=5000)
    tell(player, "exp_progress", amount=-1000, across_gap=False)
    tell(player, "died", exp_lost=1000, across_gap=False)
    player.press("Pause")
    player.time += 5
    tell(player, "died", exp_lost=None, across_gap=False)
    player.rows()
    player.press("Resume")
    player.time += 5
    tell(player, "exp_progress", amount=-200, across_gap=False)
    tell(player, "death_updated", exp_lost=200)
    assert "EXP gained              5,000   lost 1,200" in player.text()


def test_what_was_gained_just_before_end_counts(player, tmp_path):
    player.press("Start session")
    player.after(10, exp=5)
    player.press("End")
    player.tracker.add(Event("exp_progress", 1, player.time - 0.1, 1, {"amount": 700, "across_gap": False}))
    player.time += 3
    assert "705" in player.text() and [s["exp"] for s in saved(tmp_path)] == [705] and not (tmp_path / "current.json").exists()


def test_minimised_time_does_not_count(player):
    player.press("Start session")
    player.after(60, exp=10)
    tell(player, "capture_paused", reason="minimized")
    player.after(600)
    tell(player, "capture_resumed", reason="minimized", length=600)
    player.after(40, exp=10)
    assert "1 min 40 s" in player.text()


def test_a_session_that_cannot_be_saved_is_not_lost(player, tmp_path):
    player.press("Start session")
    (tmp_path / "sessions.jsonl").mkdir()  # in the file's place, like a disk that is full
    (tmp_path / "current.json.new").mkdir()
    player.after(30, exp=5000)
    assert "could not save" in player.text() and "Pause" in player.text()
    player.press("End")
    player.after(5)
    player.press("Start session")
    assert "could not save" in player.text() and "5,000" in player.text()
    (tmp_path / "sessions.jsonl").rmdir()
    player.press("Start session")
    assert [s["exp"] for s in saved(tmp_path)] == [5000] and "EXP gained              0" in player.text()


def test_closing_another_copy_does_not_bring_back_an_ended_session(player, tmp_path):
    player.press("Start session")
    player.after(30, exp=70)
    player.rows()
    other = Player(tmp_path)
    player.press("End")
    player.tracker.close()
    other.tracker.close()
    assert not (tmp_path / "current.json").exists()


def test_an_ended_session_can_be_cleared_and_stays_saved(player, tmp_path):
    assert player.text() == "Start session"
    player.press("Start session")
    player.after(30, exp=70)
    assert "Clear" not in player.text()
    player.press("End")
    assert player.text().startswith("Start session Clear")
    player.press("Clear")
    assert player.text() == "Start session" and [s["exp"] for s in saved(tmp_path)] == [70]
    player.press("Start session")
    assert "EXP gained              0" in player.text()


def test_every_event_it_asks_for_reaches_the_session():
    asked = yaml.safe_load((Path(main.__file__).parent / "plugin.yaml").read_text(encoding="utf-8"))["events"]
    assert set(asked) == set(main.plugin._functions)


def test_a_session_saved_with_another_sites_numbers_keeps_its_counts_and_drops_the_numbers(tmp_path):
    (tmp_path / "current.json").write_text(json.dumps({"started": "2026-01-01T10:00:00+00:00", "seconds": 60, "exp": 100, "exp_lost": 0, "mesos": 5,
                                                        "items": [{"name": "Charm of the Undead", "id": 12, "count": 2}]}), encoding="utf-8")
    again = Player(tmp_path)
    assert "2 × Charm of the Undead" in again.text()
    again.press("End")
    again.tracker.close()
    assert saved(tmp_path)[0]["items"] == [{"name": "Charm of the Undead", "game_id": None, "count": 2}]


def test_its_settings(tmp_path):
    """Whether it is shown on the game is the overlay's own setting."""
    import leafpeek
    from leafpeek.engine.inputs import PushInput

    declared = yaml.safe_load((Path(main.__file__).parent / "plugin.yaml").read_text(encoding="utf-8"))["settings"]
    assert {name: given["default"] for name, given in declared.items()} == main.DEFAULTS
    leafpeek.Host(PushInput(), tmp_path)  # made, not started: it writes the settings files at once
    assert yaml.safe_load((tmp_path / "settings/plugins/progression_tracker.yaml").read_text(encoding="utf-8")) == {"started": True, **main.DEFAULTS}


def test_the_tracker_keeps_counting_and_saving_on_the_host_s_messages(tmp_path):
    """Criterion 3: the messages a plugin hidden with `shown: false` still gets keep it counting and saving, through `plugin.receive`
    as the host's messages arrive. It draws only panel rows, never shapes on the game (goal 1)."""
    import io
    import runpy

    copy = runpy.run_path(main.__file__, run_name="tracker_under_test")  # a fresh copy, sharing nothing with the other tests
    plugin, out = copy["plugin"], io.StringIO()
    plugin._out = out

    def state(t):
        plugin.receive({"type": "state", "time": t, "values": {"exp": {"value": 20_000, "read_at": t, "visible": True},
                                                                "exp_percent": {"value": 20.0, "read_at": t, "visible": True}},
                        "areas": {}, "scale": 1, "text_size": 1.0})

    def event(kind, t, data, sequence):
        plugin.receive({"type": "event", "event": {"kind": kind, "stint": 1, "time": t, "sequence": sequence, "data": data}})

    def current():
        return json.loads((tmp_path / "current.json").read_text(encoding="utf-8"))

    plugin.receive({"type": "hello", "data_folder": str(tmp_path), "settings": {}})
    state(1000)  # the kit learns which button does what only from a drawing
    plugin.receive({"type": "click", "id": "Start session"})  # the kit draws after a click, with the last state: the first save, at 1000
    state(1002)
    assert current()["exp"] == 0
    event("exp_progress", 1003, {"amount": 100, "across_gap": False}, 1)  # later than the click, as the Tracker drops earlier events
    event("mesos_gained", 1003, {"amount": 50}, 2)
    state(1006)  # less than SAVE_EVERY (10 seconds) since the last save
    assert current()["exp"] == 0
    state(1013)  # SAVE_EVERY has passed
    assert (current()["exp"], current()["mesos"]) == (100, 50)
    plugin.receive({"type": "click", "id": "End"})
    state(1016)  # more than LATE (2 seconds) after the click on End
    ended = [json.loads(line) for line in (tmp_path / "sessions.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [(s["exp"], s["mesos"]) for s in ended] == [(100, 50)] and not (tmp_path / "current.json").exists()
    drawings = [json.loads(line) for line in out.getvalue().splitlines()]
    assert len(drawings) == 7  # five states and two clicks, each drawn
    assert all(d["type"] == "draw" and d["shapes"] == [] and d["panel"] for d in drawings)


KEPT = {"started": "2026-12-10T10:00:00+00:00", "seconds": 60, "exp": 5, "exp_lost": 0, "mesos": 0,
        "items": [{"name": "Snail Shell", "game_id": 4000019, "count": 2}]}
ITEM = {"name": "Snail Shell", "game_id": 4000019, "count": 2}


@pytest.mark.parametrize("change", [
    {"seconds": 10**400}, {"seconds": float("inf")}, {"seconds": "5"}, {"exp": "5"}, {"exp": True}, {"mesos": 1.5},
    {"started": 5}, {"items": "x"}, {"items": [ITEM | {"name": 5}]}, {"items": [ITEM | {"count": "2"}]},
    {"items": [ITEM | {"game_id": "7"}]}])
def test_a_kept_session_with_a_wrong_value_is_set_aside(tmp_path, change):
    text = json.dumps(KEPT | change)  # writes infinity as Infinity, which Python's JSON reader takes, and 10**400 in full
    (tmp_path / "current.json").write_text(text, encoding="utf-8")
    player = Player(tmp_path)
    assert player.tracker.session is None
    assert "current-damaged.json" in player.tracker.notice
    assert (tmp_path / "current-damaged.json").read_text(encoding="utf-8") == text and not (tmp_path / "current.json").exists()


def test_a_kept_session_that_is_not_utf8_is_set_aside_and_not_written_over(tmp_path):
    damaged = b'{"started": "\xff"}'  # \xff never appears in UTF-8
    (tmp_path / "current.json").write_bytes(damaged)
    player = Player(tmp_path)  # opening must not raise
    assert player.tracker.session is None
    assert "could not be read" in player.tracker.notice and "current-damaged.json" in player.tracker.notice
    assert (tmp_path / "current-damaged.json").read_bytes() == damaged and not (tmp_path / "current.json").exists()
    player.press("Start session")
    player.after(20, exp=10)
    player.press("Pause")  # saves the new session in current.json
    assert json.loads((tmp_path / "current.json").read_text(encoding="utf-8"))["exp"] == 10
    assert (tmp_path / "current-damaged.json").read_bytes() == damaged


def test_a_second_damaged_kept_session_does_not_replace_the_first(tmp_path):
    (tmp_path / "current-damaged.json").write_text("first", encoding="utf-8")
    (tmp_path / "current.json").write_text('{"mesos": "x"}', encoding="utf-8")
    Player(tmp_path)
    assert (tmp_path / "current-damaged-2.json").read_text(encoding="utf-8") == '{"mesos": "x"}'
    assert (tmp_path / "current-damaged.json").read_text(encoding="utf-8") == "first"


def test_a_kept_session_that_cannot_be_moved_aside_is_not_written_over(tmp_path, monkeypatch):
    def refuse(path, companions=()):
        raise OSError("no")

    monkeypatch.setattr(main, "set_aside", refuse)
    (tmp_path / "current.json").write_text('{"mesos": "x"}', encoding="utf-8")
    player = Player(tmp_path)
    assert "not written over" in player.tracker.notice
    player.press("Start session")
    player.after(20, exp=10)
    player.press("Pause")
    player.press("End")
    player.after(5)
    player.rows()
    assert (tmp_path / "current.json").read_text(encoding="utf-8") == '{"mesos": "x"}'
    assert saved(tmp_path)[0]["exp"] == 10  # the ended session is still added to the file of sessions


def test_a_kept_session_that_cannot_be_opened_is_not_written_over(tmp_path):
    kept = tmp_path / "current.json"
    kept.write_text(json.dumps(KEPT), encoding="utf-8")
    before = kept.read_bytes()
    kept.chmod(0)
    try:
        kept.read_bytes()
    except PermissionError:
        pass
    else:
        kept.chmod(0o600)
        pytest.skip("this user can read a file with no permissions (root), so the error cannot be made")
    try:
        player = Player(tmp_path)
        assert player.tracker.session is None
        assert "could not be opened" in player.tracker.notice and "not written over" in player.tracker.notice
        player.press("Start session")
        player.after(20, exp=10)
        player.press("Pause")
        player.press("End")
        player.after(5)
        player.rows()
    finally:
        kept.chmod(0o600)
    assert kept.read_bytes() == before
    assert not list(tmp_path.glob("current-damaged*"))
    assert saved(tmp_path)[0]["exp"] == 10  # the ended session is still added to the file of sessions


def test_the_panel_says_why_before_a_session_is_started(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    player = Player(empty)
    assert player.tracker.notice == "" and player.text() == "Start session"
    (tmp_path / "current.json").write_bytes(b'{"started": "\xff"}')  # \xff never appears in UTF-8
    text = Player(tmp_path).text()
    assert "Start session" in text and "current-damaged.json" in text


def test_a_negative_length_is_saved_as_0_and_read_as_0(tmp_path):
    """The time away from the game is taken off with the event's own time, while Pause uses the time of the last drawing,
    which can be earlier, so a healthy session can measure a little less than nothing."""
    session = main.Session()
    session.resume(100.0)
    session.add(Event("game_window_lost", 1, 100.1, 1, {}))
    session.add(Event("game_window_found", 1, 103.0, 2, {}))
    assert session.to_json(102.0)["seconds"] == 0
    (tmp_path / "current.json").write_text(json.dumps(KEPT | {"seconds": -1}), encoding="utf-8")
    player = Player(tmp_path)
    assert player.tracker.session is not None and player.tracker.session.seconds == 0


def test_a_kept_session_from_before_game_ids_is_still_read(tmp_path):
    (tmp_path / "current.json").write_text(json.dumps(KEPT | {"items": [{"name": "Snail Shell", "id": 7, "count": 2}]}), encoding="utf-8")
    player = Player(tmp_path)
    assert player.tracker.session is not None and player.tracker.session.ids == {}
    assert player.tracker.session.items == {"Snail Shell": 2}


# The panel says why EXP is not counted while the level is not read
# (2026-12-14-progression-tracker-says-why-it-counts-no-exp-when-the-level-is-not-read-instead-of-showing-0-gained).

WAITS = "EXP waits: level not read"


def area(reason=""):
    return Area(0, 0, 1, 1, reason, 1)


def bar(exp="", level="unreadable"):
    """The two areas as the host sends them; a reason of None leaves that area out."""
    return {name: area(reason) for name, reason in (("exp_text", exp), ("level_badge", level)) if reason is not None}


def line(player):
    """The red line under EXP gained, or None. It must be the row right after EXP gained, and the only such row."""
    rows = [(" ".join(p.text if isinstance(p, Button) else p for p in row.parts), row.colour) for row in player.rows()]
    found = [n for n, (text, _) in enumerate(rows) if text == WAITS]
    if not found:
        return None
    assert len(found) == 1 and rows[found[0] - 1][0].startswith("EXP gained") and rows[found[0]][1] == "#ff5050"
    return rows[found[0]][0]


def begin(player, values=None, **areas):
    """Starts a session and makes the first drawing with these areas. Returns its time."""
    player.press("Start session")
    player.values, player.areas = {} if values is None else values, bar(**areas)
    start = player.time
    assert line(player) is None
    return start


ACCEPTED = {"level": Value(48, 500.0, False), "exp": Value(20_000, 500.0, True), "exp_percent": Value(20.0, 500.0, True)}


def test_the_level_never_read_says_exp_waits(player):
    """Criterion 1."""
    start = begin(player)
    player.time = start + 4.9
    assert line(player) is None
    player.time = start + 5.0
    assert line(player) == WAITS


def test_the_level_read_before_says_exp_waits(player):
    """Criterion 2: the accepted EXP is not refreshed, but it may be counted in one lump later."""
    start = begin(player, dict(ACCEPTED))
    player.time = start + 4.9
    assert line(player) is None
    for seconds in (5.0, 8.0, 20.0):
        player.time = start + seconds
        assert line(player) == WAITS


def test_no_line_while_the_level_is_worked_out_without_being_read(player):
    """Criterion 3: the completion rule refreshes the accepted EXP at every reading."""
    start = begin(player, dict(ACCEPTED))
    for n in range(41):
        player.time = start + n / 2
        player.values = {**ACCEPTED, "exp": Value(20_000 + n, player.time, True)}
        assert line(player) is None


@pytest.mark.parametrize("case", ["level_read", "no_badge", "no_exp", "exp_unread", "paused", "ended", "no_session"])
def test_no_line_when(player, case):
    """Criterion 4, each over 20 seconds with everything else as in criterion 1."""
    areas = {"level_read": bar(level=""), "no_badge": bar(level=None), "no_exp": bar(exp=None), "exp_unread": bar(exp="covered")}
    if case != "no_session":
        player.press("Start session")
    player.values, player.areas = {}, areas.get(case, bar())
    if case in ("paused", "ended"):
        player.press({"paused": "Pause", "ended": "End"}[case])
    start = player.time
    for n in range(41):
        player.time = start + n / 2
        assert line(player) is None


def test_the_line_goes_at_once_and_comes_back_after_another_five_seconds(player):
    """Criterion 5."""
    start = begin(player)
    player.time = start + 5.0
    assert line(player) == WAITS
    player.time, player.areas = start + 5.5, bar(level="")
    assert line(player) is None
    player.areas = bar()
    for seconds in (6.0, 10.9):
        player.time = start + seconds
        assert line(player) is None
    player.time = start + 11.0
    assert line(player) == WAITS


def draw_every_quarter(player, start, first, last, **areas):
    """Drawings four a second from `first` to `last` seconds after `start`, with these areas."""
    player.areas = bar(**areas)
    for quarter in range(int(first * 4), int(last * 4) + 1):
        player.time = start + quarter / 4
        line(player)


def test_one_picture_with_the_exp_unread_does_not_restart_or_hide_the_line(player):
    """Criterion 5a: the EXP may go unread for up to 1 second."""
    start = begin(player)
    draw_every_quarter(player, start, 0.25, 2.75)
    draw_every_quarter(player, start, 3.0, 3.0, exp="covered")
    draw_every_quarter(player, start, 3.25, 4.75)
    player.time = start + 4.9
    assert line(player) is None
    player.time = start + 5.0
    assert line(player) == WAITS
    for seconds in (5.5, 6.0):  # the EXP last read at 5.0
        player.time, player.areas = start + seconds, bar(exp="covered")
        assert line(player) == WAITS
    player.time = start + 6.1
    assert line(player) is None
    player.time, player.areas = start + 6.5, bar()
    assert line(player) is None
    player.time = start + 11.4
    assert line(player) is None
    player.time = start + 11.5
    assert line(player) == WAITS


def test_the_status_bar_out_of_sight_for_a_moment_keeps_the_line(player):
    """Criterion 5a: a picture in which the status bar is not found at all has neither area."""
    start = begin(player)
    player.time = start + 5.0
    assert line(player) == WAITS
    player.time, player.areas = start + 5.25, {}
    assert line(player) == WAITS
    player.time, player.areas = start + 5.5, bar()
    assert line(player) == WAITS


def test_a_refreshed_exp_or_a_level_read_hides_the_line_at_once(player):
    """Criterion 5a: only the EXP has the allowance."""
    start = begin(player, dict(ACCEPTED))
    player.time = start + 5.0
    assert line(player) == WAITS
    player.time, player.values = start + 5.25, {**ACCEPTED, "exp": Value(20_100, start + 5.25, True)}
    assert line(player) is None
    player.time = start + 10.25
    assert line(player) == WAITS
    player.time, player.areas = start + 10.5, bar(exp="covered", level="")
    assert line(player) is None


def test_a_stretch_begins_only_where_the_exp_reads(player):
    """Criterion 5a: EXP counted in a picture without the EXP ends the stretch, and the next begins at the next reading."""
    start = begin(player, dict(ACCEPTED))
    player.time = start + 5.0
    assert line(player) == WAITS
    refreshed = {**ACCEPTED, "exp": Value(20_100, start + 5.25, True)}
    player.time, player.areas, player.values = start + 5.25, bar(exp="covered"), refreshed
    assert line(player) is None
    player.time, player.areas = start + 5.5, bar()
    assert line(player) is None
    player.time = start + 10.4
    assert line(player) is None
    player.time = start + 10.5
    assert line(player) == WAITS


def test_the_line_changes_nothing_else(tmp_path, monkeypatch):
    """Criterion 6: in criteria 1 and 2 the EXP gained row and the data are as they would be without the line. The clock stands
    still: the data holds when the session started, and the two sessions are started one after the other."""
    class Fixed(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 12, 18, 22, 0, 39, tzinfo=tz)

    monkeypatch.setattr(main, "datetime", Fixed)
    for case, values in enumerate(({}, dict(ACCEPTED))):
        for name in ("shown", "plain"):
            (tmp_path / f"{name}{case}").mkdir()
        shown, plain = Player(tmp_path / f"shown{case}"), Player(tmp_path / f"plain{case}")
        shown.areas = bar()
        for one in (shown, plain):
            one.press("Start session")
            one.values = dict(values)
            one.rows()  # the stretch begins
            one.after(1, exp=300)
            one.time += 5
        assert line(shown) is not None and line(plain) is None
        gained = [next(t for t in one.text().splitlines() if t.startswith("EXP gained")) for one in (shown, plain)]
        assert gained[0] == gained[1] == "EXP gained              300"
        assert shown.tracker.data() == plain.tracker.data()


@pytest.mark.parametrize("level_read", ["never", "always", "first"])
def test_through_the_real_game_state(player, level_read):
    """Criterion 7: readings go through the real game state and the EXP progress helper. The EXP percentage rises with the
    EXP, so the EXP the level needs stays the same, as in play, and the completion rule can stand in for the level."""
    game, window = GameState([status_bar.EXTENSION]), make_window(1366, 768)
    helpers = Running(game, ["exp_progress"])
    player.press("Start session")
    start = player.time + 1
    shown = []
    for n, seconds in enumerate((0, 1, 2, 3, 4, 4.9, 5.0, 6, 7, 8, 9, 10, 11)):
        t = start + seconds
        read = level_read == "always" or level_read == "first" and n == 0
        readings = {"level": Reading.of(48) if read else Reading.none("unreadable"), "exp": Reading.of(100_000 + 1000 * n),
                    "exp_percent": Reading.of(round(10 + 0.1 * n, 2)), "exp_format": Reading.of("number_and_percent"),
                    "character_name": Reading.of("Snow"), "character_name_folded": Reading.of("Snow")}
        for e in helpers.run(t, game.observe(t, window, readings)):
            if e.kind == "exp_progress":
                player.tracker.add(Event(e.kind, e.stint, e.time, e.sequence, e.data))
        player.time, player.values = t, {n: Value(a.value, a.read_at, a.visible) for n, a in game.snapshot().items()}
        player.areas = bar(level="" if read else "unreadable")
        shown.append((seconds, line(player)))
    gained = player.tracker.session.exp
    assert all(text is None for _, text in shown) and gained == 12_000  # the EXP is counted with or without the level


def test_a_level_up_with_no_level_ever_read_waits_then_counts_the_lump(player):
    """Criterion 11 of 2026-12-16-count-exp-gained-without-an-accepted-level-…: below 0.5% the new level's need cannot be
    told, so the EXP waits and the panel says so; the second reading at or above 0.5% confirms the level-up."""
    game, window = GameState([status_bar.EXTENSION]), make_window(1366, 768)
    helpers = Running(game, ["exp_progress"])
    player.press("Start session")
    start = player.time + 1

    def draw(seconds, exp, percent):
        t = start + seconds
        readings = {"level": Reading.none("unreadable"), "exp": Reading.of(exp), "exp_percent": Reading.of(percent),
                    "exp_format": Reading.of("number_and_percent"), "character_name": Reading.of("Snow"), "character_name_folded": Reading.of("Snow")}
        for e in helpers.run(t, game.observe(t, window, readings)):
            if e.kind == "exp_progress":
                player.tracker.add(Event(e.kind, e.stint, e.time, e.sequence, e.data))
        player.time, player.values = t, {n: Value(a.value, a.read_at, a.visible) for n, a in game.snapshot().items()}
        player.areas = bar()
        return line(player)

    assert draw(0, 499_500, 99.9) is None
    for quarter in range(1, 25):  # 6 seconds below 0.5% of the next level, which needs 550,000
        exp = 100 + 10 * quarter
        assert draw(quarter / 4, exp, round(exp / 5500, 2)) == (WAITS if quarter >= 20 else None)
    assert player.tracker.session.exp == 0
    assert draw(6.25, 2_860, 0.52) == WAITS  # held
    assert draw(6.5, 3_300, 0.6) is None
    assert player.tracker.session.exp == 500 + 3_300


def test_the_area_names_are_the_readers_names():
    """Criterion 7a."""
    assert (main.LEVEL_AREA, main.EXP_AREA) == (status_bar.Level.name, status_bar.Exp.name)


@pytest.mark.parametrize("level", [49, None], ids=["the level read", "the level never read"])
def test_a_false_level_up_given_up_leaves_only_the_true_gain(player, level):
    """2026-12-18-a-level-worked-out-from-the-exp-is-given-up-…: the request's case, through the real game state and helper.
    The EXP and percentage misread twice look like the next level; the true readings after them take the gain back."""
    game, window = GameState([status_bar.EXTENSION]), make_window(1366, 768)
    helpers = Running(game, ["exp_progress"])
    player.press("Start session")
    readings = [(level, 500_000, 50.0)] * 3 + [(None, 400_000, 32.0)] * 2
    readings += [(level, 500_000 + 100 * n, round(50 + 0.01 * n, 2)) for n in range(1, 7)]
    for n, (read, exp, percent) in enumerate(readings):
        t = player.time + 1
        seen = {"level": Reading.none("unreadable") if read is None else Reading.of(read), "exp": Reading.of(exp),
                "exp_percent": Reading.of(percent), "exp_format": Reading.of("number_and_percent"), "character_name": Reading.of("Snow"), "character_name_folded": Reading.of("Snow")}
        for e in helpers.run(t, game.observe(t, window, seen)):
            if e.kind == "exp_progress":
                player.tracker.add(Event(e.kind, e.stint, e.time, e.sequence, e.data))
        player.time = t
        if n == 4:
            assert player.tracker.session.exp == 900_000  # the false level-up, counted as on main
    assert player.tracker.session.exp == 600 and player.tracker.session.lost == 0


# EXP gained while the session was paused is left out, also when it was read but not accepted before the click
# (2026-12-19-progression-tracker-do-not-count-exp-gained-while-the-session-was-paused-when-the-exp-was-read-but-not).


class Played(Player):
    """Pictures four a second through the real game state and the EXP and deaths helpers. After each, the tracker gets the events
    and then the state, as the host sends them. The state is drawn a moment after its picture was taken."""

    def __init__(self, folder):
        super().__init__(folder)
        self.game, self.window, self.values = GameState([status_bar.EXTENSION]), make_window(1366, 768), {}
        self.helpers = Running(self.game, ["exp_progress", "deaths"])
        self.taken, self.picture_time = 999.75, None  # when the last picture was taken, and the newest one of the last state

    def rows(self):
        return self.tracker.rows(State(self.time, self.values, self.areas, picture_time=self.picture_time))

    def events(self, level, exp, percent, hp=None, name="Snow"):
        """Takes a picture and returns its events, without telling the tracker. A value of None is covered."""
        self.taken += 0.25
        read = {"level": level, "exp": exp, "exp_percent": percent, "exp_format": None if exp is None else "number_and_percent",
                "hp": hp, "max_hp": None if hp is None else 500, "character_name": name, "character_name_folded": name}
        readings = {n: Reading.none("covered") if v is None else Reading.of(v) for n, v in read.items()}
        events = self.game.observe(self.taken, self.window, readings)
        return [*events, *self.helpers.run(self.taken, events)]

    def tell(self, events):
        for e in events:
            if e.kind in main.plugin._functions:
                self.tracker.add(Event(e.kind, e.stint, e.time, e.sequence, e.data))

    def see(self):
        self.time, self.picture_time = self.taken + 0.1, self.taken
        self.values = {n: Value(a.value, a.read_at, a.visible) for n, a in self.game.snapshot().items()}
        self.rows()

    def picture(self, *read, **more):
        self.tell(self.events(*read, **more))
        self.see()

    @property
    def exp(self):
        return self.tracker.session.exp


@pytest.fixture
def played(tmp_path):
    return Played(tmp_path)


def paused_at(played, *read, **more):
    """A session that was started and paused with this EXP accepted."""
    for _ in range(2):
        played.picture(*read, **more)
    played.press("Start session")
    played.press("Pause")


def test_a_level_up_in_a_pause_with_the_level_covered_is_left_out(played):
    """The request's first sequence: below 0.5% the EXP is read but not judged."""
    paused_at(played, 42, 353_364, 99.0)
    played.picture(None, 92, 0.02)
    for _ in range(8):
        played.picture(None, 1_500, 0.38)
    played.press("Resume")
    played.picture(None, 2_000, 0.51)
    played.picture(None, 2_100, 0.54)
    assert played.exp == 100  # from 2,000, the first EXP accepted after the click
    played.picture(None, 2_300, 0.59)
    assert played.exp == 300


def test_a_jump_in_a_pause_held_back_at_the_click_is_left_out(played):
    """The request's second sequence."""
    paused_at(played, 42, 1_000, 50.0)
    for _ in range(8):
        played.picture(42, None, None)
    played.picture(42, 1_400, 70.0)
    played.press("Resume")
    played.picture(42, 1_400, 70.0)
    played.picture(42, 1_410, 70.5)
    assert played.exp == 10


def test_a_gain_held_back_at_the_click_is_left_out_without_a_gap(played):
    """Everything was read all the time, so the gain does not cross a gap, and still began before the click."""
    paused_at(played, 42, 353_364, 99.0)
    played.picture(43, 92, 0.02)
    played.press("Resume")
    played.picture(43, 92, 0.02)
    played.picture(43, 100, 0.03)
    assert played.exp == 8


def test_a_death_in_a_pause_held_back_at_the_click_is_left_out(played):
    paused_at(played, 42, 100_000, 50.0, hp=300)
    played.picture(42, 90_000, 45.0, hp=0)
    played.press("Resume")
    played.picture(42, 90_000, 45.0, hp=0)
    played.picture(42, 90_010, 45.01, hp=0)
    assert (played.exp, played.tracker.session.lost) == (10, 0)


@pytest.mark.parametrize("button", ["Start session", "Resume"])
def test_with_an_up_to_date_exp_the_very_next_gain_counts_in_full(played, button):
    """The click is always a moment after the last picture, and the EXP is as new as that picture."""
    if button == "Resume":
        paused_at(played, 42, 1_000, 50.0)
    played.picture(42, 1_000, 50.0)
    played.press(button)
    played.picture(42, 1_020, 51.0)
    assert played.exp == 20


def test_with_an_up_to_date_exp_a_level_up_right_after_the_click_counts(played):
    paused_at(played, 42, 353_364, 99.0)
    played.press("Resume")
    played.picture(43, 92, 0.02)
    played.picture(43, 92, 0.02)
    assert played.exp == 3_569 + 92


def test_with_an_up_to_date_exp_a_death_right_after_the_click_counts(played):
    paused_at(played, 42, 100_000, 50.0, hp=300)
    played.press("Resume")
    played.picture(42, 90_000, 45.0, hp=0)
    played.picture(42, 90_000, 45.0, hp=0)
    assert (played.exp, played.tracker.session.lost) == (0, 10_000)


def test_started_before_any_exp_was_accepted_the_first_gain_counts(played):
    """The first EXP accepted is no gain, so every gain began after the click, also one that crosses a gap."""
    played.picture(None, None, None)
    played.press("Start session")
    played.picture(42, 1_000, 50.0)
    for _ in range(8):
        played.picture(42, None, None)
    played.picture(42, 1_020, 51.0)
    assert played.exp == 20


@pytest.mark.parametrize("covered_again", [0, 8], ids=["next picture", "after a gap"])
def test_an_old_exp_read_unchanged_after_the_click_counts_the_next_gain(played, covered_again):
    """Nothing was gained before that reading, so all of the next gain came after the click."""
    paused_at(played, 42, 1_000, 50.0)
    played.picture(42, None, None)
    played.press("Resume")
    played.picture(42, 1_000, 50.0)
    for _ in range(covered_again):
        played.picture(42, None, None)
    played.picture(42, 1_020, 51.0)
    assert played.exp == 20


def test_a_new_stint_after_the_click_counts_its_first_gain(played):
    """Another character's first EXP is no gain, so the old one's EXP no longer matters."""
    paused_at(played, 42, 1_000, 50.0)
    played.picture(42, None, None)
    played.press("Resume")
    for _ in range(3):
        played.picture(30, 500, 20.0, name="Rain")
    played.picture(30, 510, 20.4, name="Rain")
    assert played.exp == 10


def test_an_exp_accepted_just_before_the_click_whose_event_comes_after_it(played):
    """The last state drawn had the old EXP. The gain accepted before the click is not counted; the next one is, in full."""
    paused_at(played, 42, 1_000, 50.0)
    played.picture(42, 1_400, 70.0)  # held back
    late = played.events(42, 1_400, 70.0)
    played.time = played.taken + 0.05  # the next drawing comes after this picture was taken, and still has the state from before it
    played.press("Resume")
    played.tell(late)
    assert played.exp == 0
    played.picture(42, 1_410, 70.5)
    assert played.exp == 10


def test_a_state_that_comes_before_its_event_does_not_count_the_gain(played):
    """The host reads the values after it has passed on the events, so a state can be ahead of them by a picture."""
    paused_at(played, 42, 1_000, 50.0)
    played.picture(42, 1_400, 70.0)  # held back
    played.press("Resume")
    late = played.events(42, 1_400, 70.0)
    played.see()
    played.tell(late)
    assert played.exp == 0
    played.picture(42, 1_410, 70.5)
    assert played.exp == 10


@pytest.mark.parametrize("visible, counted", [(True, 800), (False, 0)])
def test_without_a_picture_time_the_exp_is_old_when_it_is_not_visible(player, visible, counted):
    """No picture arrives, or an older LeafPeek sends none: what is left is `visible`, as in the Debugger."""
    player.press("Start session")
    player.press("Pause")
    player.values["exp"] = Value(20_000, 0.0, visible)
    player.press("Resume")
    player.after(1, exp=800)
    assert player.tracker.session.exp == counted
    player.after(1, exp=30)
    assert player.tracker.session.exp == counted + 30


def test_an_event_the_state_at_the_click_already_held_does_not_use_up_the_old_exp():
    """The old EXP was read at 9.5; the event of that very reading arrives after the click, and the gain after it is the one left out."""
    session = main.Session()
    session.resume(10.0, Value(1_400, 9.5, True))
    for sequence, (time, amount) in enumerate(((9.5, 400), (10.25, 70), (10.5, 5)), 1):
        session.add(Event("exp_progress", 1, time, sequence, {"amount": amount, "across_gap": False}))
    assert session.exp == 5


# Turned on in the middle of play, by a host that reads only what the plugins that are on use (work item 2026-12-24-leafpeek-reads-only-…, criterion 7)

@pytest.mark.parametrize("shop, counted", [(True, False), (False, True)], ids=["a player's shop is open", "no shop is open"])
def test_what_is_bought_in_a_player_s_shop_that_is_not_read_counts_for_nothing(tmp_path, monkeypatch, shop, counted):
    """The Market Analyzer is off, so nobody needs the shop's contents. The Tracker, turned on beside it, still knows that one is open, by its place."""
    import time

    import cv2

    from leafpeek.engine.inputs import PushInput
    from leafpeek.host.driven import DrivenHost
    from parts_pictures import INVENTORY_AT, paste, scene
    from test_inventory import BAR, BARS, with_items

    now = [1000.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    frames = PushInput(clock=lambda: now[0])
    host = DrivenHost(frames, tmp_path, reads=())
    host.start()

    def play(potions, open=True, times=3):
        shown = scene(("status_bar", "gain_messages", "minimap", *["player_shop"] * (shop and open)), messages=())
        bag = with_items({3: ("Red Potion", potions)})
        bag[50 + BAR.y:50 + BAR.y + BAR.height, 100 + BAR.x:100 + BAR.x + BAR.width] = cv2.imread(str(BARS / "whole.png"))
        paste(shown, bag[50:326, 100:294], INVENTORY_AT)
        for _ in range(times):
            now[0] += 0.5
            frames.submit(shown)
            host.step()

    def do(**message):
        host.send(message)
        host.step(look=False)

    try:
        for name in ("market_analyzer", "party_quester", "progression_tracker"):
            do(type="turn", plugin=name, on=False)
        play("20")
        assert "inventory" not in host.engine.state.snapshot() and "inventory" in host.engine.state.areas()
        do(type="turn", plugin="progression_tracker", on=True)
        do(type="click", plugin="progression_tracker", id="Start session")
        play("20", times=8)
        play("63", times=8)  # 43 more
        play("63", open=False, times=20)
        state = host.engine.state
        assert "player_shop" not in state.snapshot() and state.snapshot()["inventory"].value.slots[3].count == 63
        (tracker,) = [plugin for plugin in host.view()["plugins"] if plugin["name"] == "progression_tracker"]
        assert tracker["problem"] == "" and ("Red Potion" in json.dumps(tracker["panel"])) == counted
    finally:
        host.stop()
