"""Sessions of the progression tracker."""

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
    return [json.loads(line) for line in (folder / "sessions.jsonl").read_text().splitlines()]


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
    asked = yaml.safe_load((Path(main.__file__).parent / "plugin.yaml").read_text())["events"]
    assert set(asked) == set(main.plugin._functions)


def test_a_session_saved_with_meowdbs_numbers_keeps_its_counts_and_drops_the_numbers(tmp_path):
    (tmp_path / "current.json").write_text(json.dumps({"started": 1.0, "seconds": 60, "exp": 100, "exp_lost": 0, "mesos": 5,
                                                        "items": [{"name": "Charm of the Undead", "id": 367, "count": 2}]}))
    again = Player(tmp_path)
    assert "2 × Charm of the Undead" in again.text()
    again.press("End")
    again.tracker.close()
    assert saved(tmp_path)[0]["items"] == [{"name": "Charm of the Undead", "game_id": None, "count": 2}]
