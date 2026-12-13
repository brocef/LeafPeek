"""Level-ups, EXP progress, deaths and rates, with made-up readings."""

from __future__ import annotations

import runpy
from pathlib import Path

import pytest

from leafpeek.engine.helping import Running
from leafpeek.helpers import Deaths, ExpProgress, Helper, LevelUps, RateTracker
from leafpeek.platform.base import CaptureReason
from test_state import Player, kinds


class Played(Player):
    """A Player whose events also go through helpers. A value that should be accepted takes two frames."""

    def __init__(self, *helpers, **values):
        super().__init__(**values)
        self.running = Running(self.state, helpers)

    def see(self, **values):
        events = super().see(**values)
        made = self.running.run(self.time, events)
        self.events += made
        return events + made

    def settle(self, **values):
        return [e for events in (self.see(**values), self.see(), self.see()) for e in events]


def of(events, *wanted):
    return [e for e in events if e.kind in wanted]


def test_exp_gains_and_losses_within_a_level():
    p = Played("exp_progress")
    assert of(p.see(), "exp_progress") == []
    gain, = of(p.see(exp=1050, exp_percent=52.5), "exp_progress")
    assert (gain.data["amount"], gain.data["estimated"], gain.data["gained"], gain.frequent) == (50, False, 50, True)
    loss, = of(p.settle(exp=950, exp_percent=47.5), "exp_progress")
    assert (loss.data["amount"], loss.data["gained"], loss.data["lost"], loss.data["net"]) == (-100, 50, 100, -50)


def test_a_level_up_uses_the_percentage_for_the_rest_of_the_old_level():
    p = Played("exp_progress", "level_ups", exp=248_525, exp_percent=76.65)  # the level needs about 324,234
    p.see()
    events = of(p.settle(level=42, exp=500, exp_percent=0.14), "level_up", "exp_progress")
    assert kinds(events) == ["level_up", "exp_progress"]
    assert (events[0].data["old"], events[0].data["new"]) == (41, 42)
    assert events[1].data["estimated"] and events[1].data["amount"] == pytest.approx(324_234 - 248_525 + 500, abs=324)


@pytest.mark.parametrize("start, after", [(dict(exp=0, exp_percent=0.0), 42), (dict(), 43)])
def test_an_amount_that_cannot_be_worked_out_is_unknown(start, after):
    p = Played("exp_progress", **start)
    p.see()
    e, = of(p.settle(level=after, exp=5, exp_percent=0.1), "exp_progress")
    assert (e.data["amount"], e.data["reason"], e.data["gained"]) == (None, "table_missing", 0)


def test_totals_start_again_with_a_new_stint():
    p = Played("exp_progress")
    p.see()
    p.see(exp=1100, exp_percent=55.0)
    p.running.run(p.time, p.fail(CaptureReason.WINDOW_GONE))
    p.see()
    e, = of(p.see(exp=1110, exp_percent=55.5), "exp_progress")
    assert (e.data["gained"], e.data["net"]) == (10, 10)


def die(p, loss=100, **values):
    return p.settle(hp=0, exp=p.values["exp"] - loss, exp_percent=p.values["exp_percent"] - 5, **values)


DEATHS = ("died", "death_updated", "revived")


def test_a_death_while_nothing_was_seen_does_not_hide_the_next_one():
    p = Played("deaths")
    p.see()
    for _ in range(20):
        p.running.run(p.time, p.fail())
    events = p.settle(exp=900, exp_percent=45.0)  # revived with the same HP as before
    assert kinds(of(events, *DEATHS)) == ["died", "revived"]
    assert [(e.kind, e.data["exp_lost"]) for e in of(die(p), *DEATHS)] == [("died", 100)]


@pytest.mark.parametrize("while_dead", [dict(), dict(exp=None)])
def test_an_exp_loss_seen_only_after_the_revival_belongs_to_the_same_death(while_dead):
    p = Played("deaths")
    p.see()
    events = [e for _ in range(6) for e in p.see(hp=0, **while_dead)]
    events += p.settle(hp=50, exp=900, exp_percent=45.0)
    assert [(e.kind, e.data.get("exp_lost")) for e in of(events, *DEATHS)] == [("died", None), ("revived", None), ("death_updated", 100)]


def test_an_exp_fall_with_hp_above_zero_all_the_time_is_no_death():
    p = Played("deaths")
    p.see()
    p.see(hp=None)
    p.see(hp=100, exp=1010, exp_percent=50.5)  # HP was covered, but not since this gain
    p.see(exp=1080, exp_percent=54.0)  # one misread frame
    assert of(p.settle(exp=1001, exp_percent=50.05), *DEATHS) == []


def test_an_exp_fall_while_hp_is_covered_is_a_death():
    p = Played("deaths")
    p.see()
    assert kinds(of(p.settle(hp=None, exp=900, exp_percent=45.0), *DEATHS)) == ["died"]
    assert kinds(of(p.settle(hp=100), *DEATHS)) == ["revived"]


def test_two_deaths_with_a_revival_between_them():
    p = Played("deaths")
    p.see()
    died, = of(die(p), "died", "death_updated", "revived")
    assert (died.kind, died.data["exp_lost"], died.data["across_gap"]) == ("died", 100, False)
    assert kinds(of(p.settle(hp=50), "died", "death_updated", "revived")) == ["revived"]
    assert kinds(of(die(p), "died", "death_updated", "revived")) == ["died"]


def test_a_death_without_an_exp_loss_is_announced_and_a_later_loss_updates_it():
    p = Played("deaths")
    p.see()
    events = [e for _ in range(5) for e in p.see(hp=0)]
    died, = of(events, "died")
    assert died.data["exp_lost"] is None
    updated, = of(p.settle(exp=900, exp_percent=45.0), "died", "death_updated")
    assert (updated.kind, updated.data["exp_lost"]) == ("death_updated", 100)


def test_one_frame_of_zero_hp_is_no_death():
    p = Played("deaths")
    p.see()
    p.see(hp=0)
    assert of(p.settle(hp=80), "died", "revived") == []


def test_a_character_already_dead_at_the_start_is_not_announced():
    p = Played("deaths", hp=0)
    assert of([*p.settle(), *p.settle(), *p.settle(hp=50)], "died", "revived") == []
    assert kinds(of(die(p), "died")) == ["died"]


@pytest.mark.parametrize("asked", [("deaths",), ("deaths", "exp_progress", "level_ups"), (LevelUps, Deaths, ExpProgress)])
def test_order_and_numbers(asked):
    p = Played(*asked)
    p.see()
    events = [*die(p), *p.settle(level=42, exp=1, exp_percent=0.1)]
    numbers = [e.sequence for e in events]
    assert numbers == sorted(set(numbers))
    made = kinds(of(events, "exp_progress", "died"))
    assert made[:2] == ["exp_progress", "died"]


def test_a_failing_helper_is_reported_once_and_the_others_carry_on():
    class Broken(Helper):
        name, produces = "broken", {"never": False}

        def on_observation(self, events, state, emit):
            raise ValueError("a mistake in a helper")

    p = Played(Broken, "exp_progress")
    p.see()
    events = [e for n in range(5) for e in p.see(exp=1001 + n)]
    assert len(of(p.events, "problem")) == 1 and "a mistake in a helper" in of(p.events, "problem")[0].data["text"]
    assert len(of(events, "exp_progress")) == 5


def test_an_unknown_helper_is_refused():
    with pytest.raises(ValueError, match="exp_progres"):
        Played("exp_progres")


def test_rates():
    rate = RateTracker(window_minutes=10)
    assert rate.per_hour(0) is None
    for minute in range(0, 6):
        rate.add(minute * 60, 100)
    assert rate.per_hour(300) == pytest.approx(6000)  # 500 in 5 minutes; the first 100 came before counting started
    for minute in range(6, 31):
        rate.add(minute * 60, 200)
    assert rate.per_hour(1800) == pytest.approx(12000)
    assert rate.per_hour(2100) == pytest.approx(6000)  # 5 minutes without any


def test_rates_leave_out_skipped_time():
    rate = RateTracker(window_minutes=60)
    rate.add(0, 0)
    rate.add(600, 1000)
    rate.skip(600, 1200)
    rate.add(1800, 1000)
    assert rate.per_hour(1800) == pytest.approx(2000 / (1200 / 3600))


def test_what_the_exp_tracker_shows():
    path = Path(__file__).parent.parent / "examples/exp_tracker.py"
    example = runpy.run_path(str(path))
    tracker, p = example["Tracker"](), Played("exp_progress", "level_ups", "deaths")
    assert tracker.text({}) == "Waiting for the status bar"
    for e in p.see():
        tracker.handle(e)
    for n in range(1, 41):  # 10 EXP a second for 40 seconds, at 1000 EXP and 50%
        for _ in range(4):
            events = p.see(exp=1000 + 10 * n, exp_percent=50 + n / 2)
            for e in events:
                tracker.handle(e)
    text = tracker.text(p.state.snapshot())
    assert "Level 41   1,400 EXP (70.0%)" in text
    assert "EXP per hour   next level in 0 h 01 min" in text and "Gained 400   lost 0   level-ups 0   deaths 0" in text


@pytest.mark.parametrize("minutes_away", [5, 30])
def test_the_exp_tracker_rate_is_right_after_a_gap(minutes_away):
    tracker, p = runpy.run_path(str(Path(__file__).parent.parent / "examples/exp_tracker.py"))["Tracker"](), Played("exp_progress")
    exp = 1000
    for part in range(2):
        for _ in range(300):  # 5 minutes with 10 EXP a second
            exp += 10
            for e in p.see(exp=exp, exp_percent=50.0, seconds=1.0):
                tracker.handle(e)
        if part == 0:
            for e in p.running.run(p.time, p.fail()) + p.fail(seconds=minutes_away * 60):
                tracker.handle(e)
            exp += minutes_away * 600
    assert tracker.rate.per_hour(p.time) == pytest.approx(36_000, rel=0.02)
