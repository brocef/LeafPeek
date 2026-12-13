"""Sessions of the progression tracker."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from leafpeek.plugin import Button, Event, State, Value
from leafpeek.plugins.progression_tracker import main
from leafpeek.plugins.progression_tracker.main import Tracker


class Player:
    def __init__(self, folder):
        self.tracker, self.time = Tracker(), 1000.0
        self.tracker.open(folder)
        self.values = {"exp": Value(20_000, 0.0, True), "exp_percent": Value(20.0, 0.0, True)}

    def rows(self):
        return self.tracker.rows(State(self.time, self.values, {}))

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


def test_a_session_saved_with_meowdbs_numbers_keeps_its_counts_and_drops_the_numbers(tmp_path):
    (tmp_path / "current.json").write_text(json.dumps({"started": "2026-01-01T10:00:00+00:00", "seconds": 60, "exp": 100, "exp_lost": 0, "mesos": 5,
                                                        "items": [{"name": "Charm of the Undead", "id": 367, "count": 2}]}), encoding="utf-8")
    again = Player(tmp_path)
    assert "2 × Charm of the Undead" in again.text()
    again.press("End")
    again.tracker.close()
    assert saved(tmp_path)[0]["items"] == [{"name": "Charm of the Undead", "game_id": None, "count": 2}]


def test_its_only_settings_are_started_and_shown(tmp_path):
    """The overlay clean-up's Progression Tracker item, criterion 1: `shown` is its only overlay setting, with none of its own."""
    import leafpeek
    from leafpeek.engine.inputs import PushInput

    assert "settings" not in yaml.safe_load((Path(main.__file__).parent / "plugin.yaml").read_text(encoding="utf-8"))
    leafpeek.Host(PushInput(), tmp_path)  # made, not started: it writes the settings files at once
    assert yaml.safe_load((tmp_path / "settings/plugins/progression_tracker.yaml").read_text(encoding="utf-8")) == {"started": True, "shown": True}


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
    session.resume(100.0, True)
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
