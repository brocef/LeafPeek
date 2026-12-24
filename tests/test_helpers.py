"""Level-ups, EXP progress, deaths and rates, with made-up readings."""

from __future__ import annotations

import runpy
from pathlib import Path
from types import MappingProxyType

import pytest

from leafpeek.engine.helping import Running
from leafpeek.engine.state import Event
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


def changed(old, new):
    """A made-up value_changed event of the level-and-EXP group. Each value is (level, EXP, percentage)."""
    group = lambda v: MappingProxyType({"level": v[0], "exp": v[1], "exp_percent": v[2], "exp_format": "number_and_percent"})
    return Event("value_changed", 1, 0.0, 1, MappingProxyType({"old": group(old), "new": group(new), "first": False, "across_gap": False}))


def emitted(helper, *events):
    """What a helper emits for these events, as (kind, data)."""
    out = []
    helper.on_observation(list(events), None, lambda kind, **data: out.append((kind, data)))
    return out


def test_the_same_need_with_no_level_known_counts_exactly():
    (kind, data), = emitted(ExpProgress(), changed((None, 100_000, 20.0), (None, 101_000, 20.2)))
    assert (data["amount"], data["estimated"], data["reason"]) == (1_000, False, None)


def test_a_level_up_told_by_the_need_alone():
    up = changed((None, 499_500, 99.9), (None, 2_860, 0.52))
    (_, data), = emitted(ExpProgress(), up)
    assert (data["amount"], data["estimated"]) == (3_360, True)
    assert [(d["old"], d["new"]) for _, d in emitted(LevelUps(), up)] == [(None, None)]


@pytest.mark.parametrize("old, new, levels", [(48, None, (48, 49)), (None, 50, (49, 50))])
def test_a_level_up_with_one_level_known_names_both(old, new, levels):
    up = changed((old, 499_500, 99.9), (new, 2_860, 0.52))
    assert [(d["old"], d["new"]) for _, d in emitted(LevelUps(), up)] == [levels]


def test_an_unexplained_change_has_no_amount():
    helper = ExpProgress()
    (_, data), = emitted(helper, changed((None, 100_000, 20.0), (None, 300_000, 20.0)))
    assert (data["amount"], data["reason"], data["gained"]) == (None, "level_unknown", 0)


# Counting EXP while the level is never read (2026-12-16-count-exp-gained-without-an-accepted-level-…). Every reading has the
# level unread unless a level is named.

def group_changes(events):
    return [e for e in events if e.kind == "value_changed" and "exp" in e.data["new"]]


def amounts(p):
    return [e.data["amount"] for e in of(p.events, "exp_progress")]


def test_exp_is_counted_from_the_start_without_a_level():
    """Criterion 1."""
    p = Played("exp_progress", level=None, exp=100_000, exp_percent=20.0)
    first, = group_changes(p.see())
    assert first.data["first"] and first.data["new"]["level"] is None
    assert {"exp", "exp_percent"} <= set(p.state.snapshot()) and "level" not in p.state.snapshot()
    for n in range(1, 20):
        p.see(exp=100_000 + 1000 * n, exp_percent=round((100_000 + 1000 * n) / 5000, 2))
    progress = of(p.events, "exp_progress")
    assert progress[-1].data["gained"] == 19_000 and not any(e.data["estimated"] for e in progress)


def test_a_stint_that_starts_below_half_a_percent_waits_for_it():
    """Criterion 2."""
    p = Played("exp_progress", level=None, exp=1_000, exp_percent=0.2)
    p.see()
    assert not {"level", "exp", "exp_percent", "exp_format"} & set(p.state.snapshot())
    first, = group_changes(p.see(exp=2_500, exp_percent=0.5))
    assert first.data["first"]
    assert [e.data["amount"] for e in of(p.see(exp=3_000, exp_percent=0.6), "exp_progress")] == [500]


def test_a_level_up_with_no_level_known():
    """Criterion 3."""
    p = Played("exp_progress", "level_ups", level=None, exp=499_500, exp_percent=99.9)
    p.see()
    assert p.see(exp=100, exp_percent=0.02) == []
    assert p.state.snapshot()["exp"].value == 499_500
    assert of(p.see(exp=2_860, exp_percent=0.52), "value_changed", "level_up", "exp_progress") == []
    events = of(p.see(exp=3_300, exp_percent=0.6), "level_up", "exp_progress")
    assert kinds(events) == ["level_up", "exp_progress", "exp_progress"]
    assert (events[0].data["old"], events[0].data["new"]) == (None, None)
    assert [(e.data["amount"], e.data["estimated"]) for e in events[1:]] == [(3_360, True), (440, False)]
    assert events[-1].data["gained"] == 3_800


def test_a_death_and_a_misread_fall_with_no_level_known():
    """Criterion 4: the fall is confirmed by a reading still below the old EXP, which is then counted on its own."""
    p = Played("exp_progress", level=None, exp=100_000, exp_percent=20.0)
    p.see()
    p.see(exp=50_000, exp_percent=10.0)
    p.see(exp=50_100, exp_percent=10.02)
    assert amounts(p) == [-50_000, 100]
    p = Played("exp_progress", level=None, exp=100_000, exp_percent=20.0)
    p.see()
    p.see(exp=50_000, exp_percent=10.0)
    p.see(exp=100_500, exp_percent=20.1)
    assert amounts(p) == [500]


def test_an_unexplained_change_is_accepted_without_an_amount():
    """Criterion 5."""
    p = Played("exp_progress", level=None, exp=100_000, exp_percent=20.0)
    p.see()
    p.see(exp=300_000, exp_percent=20.0)
    p.see(exp=301_500, exp_percent=20.1)
    assert [(e.data["amount"], e.data["reason"]) for e in of(p.events, "exp_progress")] == [(None, "level_unknown"), (1_500, None)]
    assert of(p.events, "exp_progress")[-1].data["gained"] == 1_500
    p.see(exp=303_000, exp_percent=20.2)
    assert amounts(p)[-1] == 1_500
    p = Played("exp_progress", level=None, exp=100_000, exp_percent=20.0)
    p.see()
    p.see(exp=300_000, exp_percent=20.0)
    p.see(exp=100_500, exp_percent=20.1)
    assert amounts(p) == [500]


def test_the_first_level_read_is_held_until_read_again():
    """Criterion 8."""
    p = Played("exp_progress", "level_ups", level=None, exp=100_000, exp_percent=20.0)
    p.see()
    p.see(level=49, exp=100_500, exp_percent=20.1)
    p.see(level=49, exp=100_600, exp_percent=20.12)
    assert p.state.snapshot()["level"].value == 49
    assert amounts(p) == [500, 100] and of(p.events, "level_up") == []
    p = Played("exp_progress", "level_ups", level=None, exp=100_000, exp_percent=20.0)
    p.see()
    levels = []
    for n, level in enumerate([48, 49, 49, 49]):
        p.see(level=level, exp=100_500 + 100 * n, exp_percent=round((100_500 + 100 * n) / 5000, 2))
        levels.append(p.state.snapshot()["level"].value if "level" in p.state.snapshot() else None)
    assert 48 not in levels and levels[-1] == 49


@pytest.mark.parametrize("level", [None, 49])
def test_a_percentage_misread_twice_is_no_level_up(level):
    """Review round 1, finding 1: the same EXP read at 50.00% then twice at 40.00% gains nothing and levels nothing up."""
    p = Played("exp_progress", "level_ups", level=level, exp=100_000, exp_percent=50.0)
    p.see()
    for _ in range(2):
        p.see(level=None, exp=100_000, exp_percent=40.0)
    assert of(p.events, "level_up") == []
    assert [e.data["gained"] for e in of(p.events, "exp_progress")] in ([], [0])


def test_a_level_read_twice_replaces_a_value_accepted_without_one():
    """Review round 1, finding 4, in a stint whose level was never read: two misreads agree on a need that is too high and
    are accepted without a level. The level read twice then replaces them, and counting goes on."""
    p = Played("exp_progress", level=None, exp=100_000, exp_percent=20.0)
    p.see()
    p.see(level=None, exp=300_000, exp_percent=20.0)
    p.see(level=None, exp=300_100, exp_percent=20.0)
    for n in range(6):
        p.see(level=49, exp=100_500 + 100 * n, exp_percent=round((100_500 + 100 * n) / 5000, 2))
    now = p.state.snapshot()
    assert (now["level"].value, now["exp"].value) == (49, 101_000)
    assert amounts(p)[-4:] == [100, 100, 100, 100]


TRUE = [(100_000 + 100 * n, round((100_000 + 100 * n) / 5000, 2)) for n in range(203)]  # EXP and percentage, 100 more each time


@pytest.mark.parametrize("misreads, level_again, name", [
    ([300_000, 300_100], None, "Snow"),
    ([300_000, 300_000], None, "Snow"),
    ([300_000, 300_000], 100, "Snow"),
    ([300_000, 300_000], None, None),
], ids=["two agreeing misreads", "one misread, its picture sent again", "the level read again later", "the name never read"])
def test_a_misread_confirmed_with_the_level_covered_does_not_stop_the_count(misreads, level_again, name):
    """Review round 3, finding 1: the level was read in this stint, so a reading without one whose change the need cannot
    explain is not judged, however often it comes."""
    p = Played("exp_progress", level=49, character_name=name)
    for exp, percent in TRUE[:3]:
        p.see(exp=exp, exp_percent=percent)
    for exp in misreads:
        p.see(level=None, exp=exp, exp_percent=20.0)
    for n, (exp, percent) in enumerate(TRUE[3:], start=3):
        p.see(level=49 if level_again is not None and n >= level_again else None, exp=exp, exp_percent=percent)
    now = p.state.snapshot()
    assert (now["level"].value, now["exp"].value) == (49, 120_200)
    assert None not in amounts(p) and sum(amounts(p)) == 20_200


def test_a_level_up_while_the_game_was_hidden_is_counted_once_the_level_is_read():
    """Review round 3: level 49 is accepted, the game is hidden across a level-up, and the EXP is higher than before. The
    readings with the level covered wait; the new level, read twice, gives the level-up and its EXP as an estimate."""
    p = Played("exp_progress", "level_ups", level=49, exp=100_000, exp_percent=20.0)  # level 49 needs 500,000
    p.see()
    p.running.run(p.time, p.fail())
    for n in range(3):
        p.see(level=None, exp=120_000 + 100 * n, exp_percent=round((120_000 + 100 * n) / 5500, 2))  # level 50 needs 550,000
    assert amounts(p) == [] and p.state.snapshot()["level"].value == 49
    for n in range(3, 5):
        p.see(level=50, exp=120_000 + 100 * n, exp_percent=round((120_000 + 100 * n) / 5500, 2))
    assert [(e.data["old"], e.data["new"]) for e in of(p.events, "level_up")] == [(49, 50)]
    assert [(e.data["amount"], e.data["estimated"]) for e in of(p.events, "exp_progress")] == [(520_300, True), (100, False)]


def test_a_first_level_read_with_its_exp_misread_once_is_not_counted():
    """Review round 2, finding 1: a first level read whose EXP is misread once has a need below the accepted one's. The
    level read again does not confirm it unless that reading's need agrees too, so the true reading after it is counted
    against the accepted value, not against the misread."""
    p = Played("exp_progress", level=None, exp=100_000, exp_percent=20.0)
    p.see()
    p.running.run(p.time, p.fail())
    p.see(level=None, exp=220_000, exp_percent=40.0)
    p.see(level=None, exp=220_100, exp_percent=40.02)
    p.see(level=50, exp=22_000, exp_percent=40.04)  # the EXP misread
    p.see(level=50, exp=220_300, exp_percent=40.06)
    assert p.state.snapshot()["exp"].value != 22_000
    assert all(abs(amount) < 1_000 for amount in amounts(p) if amount is not None)


def test_a_first_level_read_with_its_exp_misread_once_is_not_counted_from_the_start():
    """Review round 2, finding 1, its second sequence: the value accepted without a level is the first one of the stint."""
    p = Played("exp_progress", level=None, exp=100_000, exp_percent=20.0)
    p.see()
    p.see(level=49, exp=10_000, exp_percent=20.0)  # the EXP misread
    p.see(level=49, exp=100_100, exp_percent=20.02)  # a first level read again: it waits to be read once more
    p.see(level=49, exp=100_200, exp_percent=20.04)
    assert (p.state.snapshot()["level"].value, p.state.snapshot()["exp"].value) == (49, 100_200)
    assert amounts(p) == [100, 100]  # never the misread's +90,100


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


# Deaths across an identity check (design 8.3). Each test reads the name wrong once, which starts a check.

def misread_name(p, **values):
    """One frame with a misread name, which starts a check; the next frame reads the stint's name again."""
    assert "identity_check_started" in kinds(p.see(character_name="Snov", **values))
    p.values["character_name"] = "Snow"


def deaths_of(p):
    return [(e.kind, e.data.get("exp_lost"), e.data.get("across_gap")) for e in of(p.events, *DEATHS)]


def fall(p):
    """EXP falls by 100, and a later reading confirms it."""
    p.settle(exp=900, exp_percent=45.0)
    p.settle()


def lose_hp_by_cover(p):
    p.see(hp=None)
    p.see(hp=100)


def lose_hp_by_no_pictures(p):
    for _ in range(12):
        p.running.run(p.time, p.fail())
    p.see()


@pytest.mark.parametrize("lose_hp", [lose_hp_by_cover, lose_hp_by_no_pictures])
def test_hp_out_of_sight_before_an_identity_check_still_counts(lose_hp):
    p = Played("deaths")
    p.see()
    lose_hp(p)
    misread_name(p)
    fall(p)
    assert [(kind, lost) for kind, lost, _ in deaths_of(p)] == [("died", 100), ("revived", None)]


def test_a_death_during_an_identity_check_with_hp_still_0_after_it():
    p = Played("deaths")
    p.see()
    misread_name(p, hp=0)
    fall(p)
    p.settle(hp=50)
    assert deaths_of(p) == [("died", 100, False), ("revived", None, None)]


def switch(p, **values):
    p.see(character_name="Frost", level=14, **values)
    p.settle()


def test_a_character_dead_when_switched_to_is_not_announced():
    p = Played("deaths")
    p.see()
    switch(p, exp=7, exp_percent=1.0, hp=0)
    p.settle(hp=30)
    assert deaths_of(p) == []
    assert [e.data["reason"] for e in of(p.events, "stint_ended")] == ["character_changed"]


def test_a_death_right_after_a_switch_is_announced_once_in_the_new_stint():
    p = Played("deaths")
    p.see()
    switch(p, exp=700, exp_percent=10.0, hp=150)
    p.settle(hp=0, exp=650, exp_percent=9.0)
    p.settle(hp=30)
    assert [(e.kind, e.data.get("exp_lost"), e.stint) for e in of(p.events, *DEATHS)] == [("died", 50, 2), ("revived", None, 2)]


def test_a_level_up_across_an_identity_check_is_no_death():
    p = Played("deaths", "level_ups")
    p.see()
    misread_name(p)
    p.settle(level=42, exp=5, exp_percent=0.1)
    p.settle(exp=3, exp_percent=0.05)
    assert [(e.data["old"], e.data["new"]) for e in of(p.events, "level_up")] == [(41, 42)]
    assert deaths_of(p) == []


def test_a_death_while_the_name_cannot_be_read_ends_the_stint_without_a_death():
    """A death missed on purpose: after 30 seconds without the name, the lower EXP says it may be another character."""
    p = Played("deaths")
    p.see()
    misread_name(p)
    p.values["character_name"] = None
    for _ in range(130):
        p.see(hp=0, exp=900, exp_percent=45.0)
    p.settle(hp=30)
    assert [e.data["reason"] for e in of(p.events, "stint_ended")] == ["character_unknown"]
    assert deaths_of(p) == []


def away_without_pictures(p):
    for _ in range(48):  # 12 seconds
        p.running.run(p.time, p.fail())


def away_without_the_status_bar(p):
    for _ in range(80):  # 20 seconds
        p.running.run(p.time, p.hide())


def name_unreadable(dead, alive):
    def unreadable(p):
        p.values["character_name"] = None
        for _ in range(dead):
            p.see(hp=0)
        for _ in range(alive):
            p.see(hp=100)
        p.values["character_name"] = "Snow"
    return unreadable


@pytest.mark.parametrize("hidden", [away_without_pictures, away_without_the_status_bar, name_unreadable(8, 8), name_unreadable(20, 8)],
                         ids=["u_pause", "u_hidden", "u_long", "u_long_probe"])
def test_a_death_hidden_in_a_long_identity_check_is_announced(hidden):
    p = Played("deaths")
    p.see()
    misread_name(p)
    hidden(p)
    fall(p)
    assert deaths_of(p) == [("died", 100, True), ("revived", None, None)]


def test_a_level_up_and_a_death_in_one_identity_check_show_only_the_level_up():
    """Given up on purpose: only the net change across the check is seen, and it is a gain (design 8.3)."""
    p = Played("deaths", "level_ups")
    p.see()
    misread_name(p)
    p.values["character_name"] = None
    for _ in range(8):
        p.see(level=42, exp=50, exp_percent=1.0)
    for _ in range(8):
        p.see(hp=0, exp=20, exp_percent=0.4)
    for _ in range(8):
        p.see(hp=100)
    p.settle(character_name="Snow")
    p.settle()
    assert len(of(p.events, "level_up")) == 1
    progress, = of(p.events, "exp_progress")
    assert progress.data["amount"] > 0
    assert deaths_of(p) == []


@pytest.mark.parametrize("frames_before_the_fall", [0, 480])
def test_an_exp_fall_after_a_misread_name_with_hp_shown_throughout_is_no_death(frames_before_the_fall):
    p = Played("deaths")
    p.see()
    misread_name(p)
    assert "identity_check_ended" in kinds(p.see())
    for _ in range(frames_before_the_fall):
        p.see()
    fall(p)
    assert [e.data["amount"] for e in of(p.events, "exp_progress")] == [-100]
    assert deaths_of(p) == []


@pytest.mark.parametrize("frames, length, died", [(6, 1.75, False), (7, 2.0, False), (8, 2.25, True)])
def test_an_identity_check_of_up_to_two_seconds_hides_no_death(frames, length, died):
    p = Played("deaths")
    p.see()
    misread_name(p)
    p.values["character_name"] = None
    for _ in range(frames):
        p.see()
    p.values["character_name"] = "Snow"
    fall(p)
    started, ended = of(p.events, "identity_check_started", "identity_check_ended")
    assert ended.time - started.time == pytest.approx(length)
    assert deaths_of(p) == ([("died", 100, True), ("revived", None, None)] if died else [])


@pytest.mark.parametrize("hp, expected", [(100, []), (0, [("died", 100, False), ("revived", None, None)])])
def test_an_exp_fall_held_before_a_check_and_confirmed_as_it_ends(hp, expected):
    p = Played("deaths")
    p.see()
    p.see(exp=900, exp_percent=45.0)  # held: an EXP fall waits for a later reading
    misread_name(p)
    ending = p.see(hp=hp)
    assert kinds(of(ending, "identity_check_ended", "exp_progress")) == ["identity_check_ended", "exp_progress"]
    p.settle(hp=100)
    assert deaths_of(p) == expected


def test_a_death_after_a_window_lost_during_a_check_is_announced_in_the_new_stint():
    """A regression pin: it cannot fail if the reset in `Deaths._start()` is removed, since every check's end follows its own
    start in the same stint."""
    p = Played("deaths")
    p.see()
    misread_name(p)
    p.running.run(p.time, p.fail(CaptureReason.WINDOW_GONE))
    p.see()
    p.see(hp=None)
    p.settle(hp=100, exp=900, exp_percent=45.0)
    p.settle()
    assert [(e.kind, e.data.get("exp_lost"), e.stint) for e in of(p.events, *DEATHS)] == [("died", 100, 2), ("revived", None, 2)]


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


def grind(rate, start, end, amount=900):
    """Gains every 10 seconds, after `start` up to `end`: with 900 each, 324,000 an hour."""
    for time in range(start + 10, end + 1, 10):
        rate.add(time, amount)


@pytest.mark.parametrize("away", [60, 570, 590, 720, 7200])
def test_a_rate_goes_on_after_a_break_as_it_stood_before(away):
    """The window is of ten minutes that count, so a break longer than that does not empty it."""
    rate, back = RateTracker(), 3600 + away
    grind(rate, -10, 3600)
    rate.skip(3600, back)
    assert rate.per_hour(back) == pytest.approx(324_000)
    for minute in range(12):
        grind(rate, back + minute * 60, back + minute * 60 + 60)
        assert rate.per_hour(back + minute * 60 + 60) == pytest.approx(324_000)


def test_a_rate_after_a_break_forgets_what_is_older_than_ten_minutes_that_count():
    rate = RateTracker()
    grind(rate, -10, 3600)
    rate.skip(3600, 5000)
    assert rate.per_hour(5300) == pytest.approx(162_000)  # five minutes with gains, five without
    assert rate.per_hour(5600) == 0


def test_a_rate_inside_a_break_stands_still():
    rate = RateTracker()
    grind(rate, -10, 3600)
    rate.skip(3600, 5000)
    assert {round(rate.per_hour(time)) for time in range(3600, 5001, 100)} == {324_000}


@pytest.mark.parametrize("breaks", [[(3600, 4000), (4000, 4500)], [(3600, 4200), (3900, 4500)], [(3600, 4500), (3700, 3800)], [(3700, 3800), (3600, 4500)],
                                    [(4000, 4500), (3600, 4000)], [(3600, 4500), (4600, 4600), (4700, 4650)]])
def test_breaks_that_touch_or_overlap_count_once(breaks):
    """In whichever order they are told; one without length is none."""
    rate = RateTracker()
    grind(rate, -10, 3600)
    for start, end in breaks:
        rate.skip(start, end)
    assert rate.per_hour(4500) == pytest.approx(324_000)
    assert rate.per_hour(4800) == pytest.approx(162_000)


def test_a_break_told_late_leaves_out_its_time_and_no_gain():
    """It is told after a gain that came at its end, or in it, as when a break is noticed only afterwards."""
    rate = RateTracker()
    grind(rate, -10, 3600)
    rate.add(4100, 450)
    rate.add(4200, 450)
    rate.skip(3600, 4200)
    assert rate.per_hour(4200) == pytest.approx((60 * 900 + 900) * 6, rel=0.02)
    assert rate.per_hour(4210) == pytest.approx(324_000, rel=0.03)


def test_a_short_break_before_a_long_one_is_not_forgotten():
    rate = RateTracker()
    grind(rate, -10, 3300)
    rate.skip(3300, 3500)
    grind(rate, 3500, 3600)
    rate.skip(3600, 6000)
    assert rate.per_hour(6000) == pytest.approx(324_000)


def test_breaks_before_the_first_gain_are_not_forgotten():
    rate = RateTracker()
    rate.add(0, 0)
    rate.skip(20, 1000)
    rate.add(5000, 100)
    rate.skip(1020, 5000)
    assert rate.per_hour(5000) == pytest.approx(9_000)  # 100 in 40 seconds


def test_a_long_break_can_be_told_after_the_gain_that_ends_it():
    rate = RateTracker()
    grind(rate, -10, 3600)
    rate.add(9000, 900)
    rate.skip(3600, 9000)
    assert rate.per_hour(9010) == pytest.approx(324_000, rel=0.02)


def test_a_rate_needs_half_a_minute_that_counts():
    rate = RateTracker()
    rate.add(0, 0)
    rate.add(10, 100)
    rate.skip(20, 2000)
    assert rate.per_hour(2005) is None  # 25 seconds
    assert rate.per_hour(2010) == pytest.approx(12_000)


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


def test_the_exp_tracker_shows_an_unknown_level():
    """Criterion 12: the EXP can be accepted without a level, which the snapshot then leaves out."""
    tracker = runpy.run_path(str(Path(__file__).parent.parent / "examples/exp_tracker.py"))["Tracker"]()
    p = Played()
    p.see()
    snapshot = {n: v for n, v in p.state.snapshot().items() if n != "level"}
    assert tracker.text(snapshot).startswith("Level ?   1,000 EXP (50.0%)")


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


# A level worked out from the EXP gives way (2026-12-18-a-level-worked-out-from-the-exp-is-given-up-…). The request's case:
# level 49 at 500,000 and 50.00% (it needs 1,000,000), then the EXP and percentage both misread twice as 400,000 and 32.00%
# (a need of 1,250,000: the next level, by the need), then the true readings.

def worked_out_level_up(level, misreads=2):
    p = Played("exp_progress", "level_ups", level=level, exp=500_000, exp_percent=50.0)
    for _ in range(3):
        p.see()
    for _ in range(misreads):
        p.see(level=None, exp=400_000, exp_percent=32.0)
    return p


def true_after(p, level, count, start=1):
    for n in range(start, start + count):
        p.see(level=level, exp=500_000 + 100 * n, exp_percent=round(50 + 0.01 * n, 2))


@pytest.mark.parametrize("level", [49, None], ids=["the level read", "the level never read"])
def test_a_level_worked_out_from_the_exp_gives_way_to_readings_that_agree_twice(level):
    p = worked_out_level_up(level)
    assert amounts(p) == [900_000]  # the false level-up, as on main
    true_after(p, level, 1)
    assert sum(amounts(p)) == 900_000  # one reading is not enough
    true_after(p, level, 5, start=2)
    now = p.state.snapshot()
    assert (now.get("level") and now["level"].value, now["exp"].value) == (level, 500_600)
    assert sum(amounts(p)) == 600  # the false gain is taken back; what was truly gained since is counted
    assert of(p.events, "exp_progress")[-1].data["net"] == 600


def test_the_false_gain_taken_back_is_no_death():
    p = Played("exp_progress", "deaths", level=49, exp=500_000, exp_percent=50.0)
    for _ in range(3):
        p.see()
    for _ in range(2):
        p.see(level=None, exp=400_000, exp_percent=32.0)
    true_after(p, 49, 4)
    assert of(p.events, "died") == []


def test_a_worked_out_level_read_afterwards_keeps_today_s_rule():
    """A level-up told from the EXP, then the new level read: it is a level that was read, and a lower one never replaces it."""
    p = worked_out_level_up(49)
    for n in range(2):
        p.see(level=50, exp=400_100 + 100 * n, exp_percent=32.01 + 0.01 * n)
    true_after(p, 49, 6)
    assert p.state.snapshot()["level"].value == 50


def test_a_level_read_once_does_not_unmake_a_worked_out_level():
    """The true reading must agree twice, as any held change: once, between readings of the worked-out level, changes nothing."""
    p = worked_out_level_up(49)
    true_after(p, 49, 1)
    for n in range(3):
        p.see(level=None, exp=400_100 + 100 * n, exp_percent=round(32.01 + 0.01 * n, 2))
    assert p.state.snapshot()["level"].value == 50 and sum(amounts(p)) == 900_300


def test_one_misread_sent_again_is_no_level_up():
    """The request's case with one misread whose picture is sent again (the repeated-picture item): nothing is counted."""
    p = worked_out_level_up(49, misreads=1)
    p.events += p.running.run(p.time, p.again())
    true_after(p, 49, 3)
    assert of(p.events, "level_up") == [] and sum(amounts(p)) == 300


# HP out of sight between frames that arrive far apart (2026-12-13-the-deaths-helper-measures-hp-out-of-sight-…).

@pytest.mark.parametrize("seconds, died", [(1.5, False), (2.0, False), (2.5, True), (6.0, True)])
def test_frames_far_apart_count_as_hp_out_of_sight_after_two_seconds(seconds, died):
    """Two frames with HP above 0 and nothing between them: a death and its revival take more than 2 seconds (8.3), so a
    longer gap may hide one, and the EXP fall in it is a death; a shorter one is still a misread."""
    p = Played("deaths")
    p.see()
    p.see(seconds=seconds, exp=900, exp_percent=45.0)
    p.settle()
    assert deaths_of(p) == ([("died", 100, True), ("revived", None, None)] if died else [])


@pytest.mark.parametrize("before, died", [(0.25, False), (1.5, True)])
def test_a_short_check_after_frames_far_apart_is_measured_from_the_last_frame_with_hp(before, died):
    """A check of 1 second that finds the same character: at the usual rate it hides no death (8.3); after a gap of 1.5
    seconds with no frame, HP was out of sight for 2.5 seconds, which may hide one."""
    p = Played("deaths")
    p.see()
    assert "identity_check_started" in kinds(p.see(seconds=before, character_name="Snov"))
    p.values["character_name"] = None
    for _ in range(3):
        p.see()
    p.values["character_name"] = "Snow"
    fall(p)
    assert deaths_of(p) == ([("died", 100, True), ("revived", None, None)] if died else [])


def test_a_level_up_confirmed_by_a_full_reading_is_not_undone():
    """Review round 1, finding 2: the level-up's first reading had the level unread, the confirming one read it. It is a
    level that was read, so two misreads of the old level after it change nothing."""
    p = Played("exp_progress", "level_ups", level=49, exp=500_000, exp_percent=50.0)
    for _ in range(3):
        p.see()
    p.see(level=None, exp=400_000, exp_percent=32.0)
    p.see(level=50, exp=400_100, exp_percent=32.01)
    assert p.state.snapshot()["level"].value == 50
    true_after(p, 49, 2)  # two misreads of the old level
    p.see(level=50, exp=400_200, exp_percent=32.02)
    assert p.state.snapshot()["level"].value == 50 and min(amounts(p)) > 0


@pytest.mark.parametrize("hide", ["covered", "far apart"])
def test_taking_back_a_false_level_up_while_hp_was_out_of_sight_is_no_death(hide):
    """Review round 1, finding 3: the correction's negative amount is no death, even with HP out of sight before it."""
    p = Played("exp_progress", "level_ups", "deaths", level=49, exp=500_000, exp_percent=50.0)
    for _ in range(3):
        p.see()
    for _ in range(2):
        p.see(level=None, exp=400_000, exp_percent=32.0)
    if hide == "covered":
        p.see(hp=None)
        p.values["hp"] = 100
    true_after(p, 49, 1)
    p.see(seconds=3.0 if hide == "far apart" else 0.25, level=49, exp=500_200, exp_percent=50.02)
    true_after(p, 49, 2, start=3)
    assert p.state.snapshot()["level"].value == 49 and sum(amounts(p)) == 400
    assert deaths_of(p) == []


def test_a_real_death_waiting_for_its_loss_keeps_waiting_through_a_correction():
    """Review round 1, finding 3: a death announced without its loss still gets it after a correction in between."""
    p = Played("exp_progress", "level_ups", "deaths", level=49, exp=500_000, exp_percent=50.0)
    for _ in range(3):
        p.see()
    for _ in range(2):
        p.see(level=None, exp=400_000, exp_percent=32.0)
    for _ in range(6):
        p.see(hp=0)  # dead, with no loss seen yet
    p.values["hp"] = 100
    for _ in range(2):  # revived; two true readings take the level-up back, with no gain (which would end the wait, 8.3)
        p.see(level=49, exp=500_100, exp_percent=50.01)
    assert p.state.snapshot()["level"].value == 49
    p.settle(exp=450_000, exp_percent=45.0)  # the death's loss, seen now
    assert [k for k, *_ in deaths_of(p)] == ["died", "revived", "death_updated"]
    assert deaths_of(p)[-1][1] == 50_100


def just_after_a_level_up(level, exp, percent, *readings):
    """The amounts counted from an accepted level, EXP and percentage, then readings with the level and the name not read."""
    p = Played("exp_progress", level=level, exp=exp, exp_percent=percent)
    p.see()
    for exp, percent in readings:
        p.see(level=None, character_name=None, exp=exp, exp_percent=percent)
    return p, [e.data["amount"] for e in of(p.events, "exp_progress")]


@pytest.mark.parametrize("level, exp, percent", [(50, 50, 0.01), (46, 2, 0.0)])
def test_another_level_s_exp_is_not_counted_just_after_a_level_up(level, exp, percent):
    """Criteria 1 and 2 of 2026-12-17-narrow-the-exp-need-check-…: the level of the new readings needs 10,000. 50 EXP shown as
    0.01% needs 333,333 or more, and 2 EXP shown as 0.00% needs 40,000 or more."""
    p, amounts = just_after_a_level_up(level, exp, percent, (1_000, 10.0), (1_010, 10.1))
    assert amounts == []
    now = p.state.snapshot()
    assert (now["level"].value, now["exp"].value) == (level, exp)


@pytest.mark.parametrize("exp, percent", [(18, 0.01), (8, 0.0)])
def test_the_same_level_s_exp_is_counted_just_after_a_level_up(exp, percent):
    """Criterion 3: level 42 needs 356,916, which both percentages allow."""
    p, amounts = just_after_a_level_up(42, exp, percent, (1_900, 0.53), (2_000, 0.56))
    assert amounts == [1_900 - exp, 100]
    assert p.state.snapshot()["level"].value == 42


def test_an_exp_of_0_after_a_level_up_tells_nothing_about_the_level():
    """Criterion 4, a limit: any reading without a level keeps the accepted one."""
    p, amounts = just_after_a_level_up(46, 0, 0.0, (1_000, 10.0))
    assert amounts == [1_000]
    assert p.state.snapshot()["level"].value == 46


def test_counting_goes_on_when_the_level_is_read_again():
    """Criterion 5: the readings that waited changed nothing."""
    p, _ = just_after_a_level_up(50, 50, 0.01, (1_000, 10.0), (1_010, 10.1))
    p.see(level=50, character_name="Snow", exp=60, exp_percent=0.01)
    assert [e.data["amount"] for e in of(p.events, "exp_progress")] == [10]
