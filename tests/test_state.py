"""The running state: accepting changes, visibility, gaps, stints and the identity check, with made-up readings."""

from __future__ import annotations

from dataclasses import replace

import pytest

from conftest import make_window
from leafpeek.builtin.status_bar import EXTENSION
from leafpeek.engine.state import UNDECIDED, GameState
from leafpeek.extend import Extension, GroupCheck, Reader, Reading, ValueDefinition
from leafpeek.platform.base import CaptureReason

WINDOW = make_window(1366, 768)
OTHER_WINDOW = replace(WINDOW, id=WINDOW.id + 1)
START = {"level": 41, "exp": 1000, "exp_percent": 50.0, "exp_format": "number_and_percent", "hp": 100, "hp_max": 200, "mp": 10, "mp_max": 20,
         "character_name": "Snow", "job": "Bandit"}


class Player:
    """Feeds a GameState four frames a second. A value of None means that it could not be read. The folded name is the one
    `character_name` gives, as the reader does for a name without I or l, unless a test gives its own."""

    def __init__(self, **values):
        self.state, self.time, self.events = GameState([EXTENSION]), 0.0, []
        self.values = {**START, **values}

    def readings(self):
        values = {"character_name_folded": self.values["character_name"], **self.values}
        return {n: Reading.none("covered") if v is None else Reading.of(v) for n, v in values.items()}

    def see(self, window=WINDOW, seconds=0.25, **values):
        self.time += seconds
        self.values.update(values)
        new = self.state.observe(self.time, window, self.readings())
        self.events += new
        return new

    def again(self, seconds=1.0):
        """The last picture once more, as the browser share sends it while the game stands still: the same readings."""
        self.time += seconds
        new = self.state.observe(self.time, WINDOW, self.readings(), again=True)
        self.events += new
        return new

    def hide(self, seconds=0.25):
        """A frame without a status bar."""
        self.time += seconds
        new = self.state.observe(self.time, WINDOW, {n: Reading.none("unsupported_display_mode") for n in self.values})
        self.events += new
        return new

    def fail(self, reason=CaptureReason.MINIMIZED, seconds=0.25):
        self.time += seconds
        new = self.state.no_picture(self.time, reason)
        self.events += new
        return new


def kinds(events):
    return [e.kind for e in events]


def changes(events):
    return [(e.data["old"], e.data["new"]) for e in events if e.kind == "value_changed"]


def test_the_first_values_have_no_old_value():
    events = Player().see()
    assert kinds(events)[:2] == ["stint_started", "game_window_found"]
    values = [e for e in events if e.kind == "value_changed"]
    assert all(e.data["first"] and e.data["old"] is None for e in values)
    assert [tuple(e.data["new"]) for e in values] == [("level", "exp", "exp_percent", "exp_format"), ("hp", "hp_max"), ("mp", "mp_max"),
                                                     ("character_name",), ("job",)]


def test_an_ordinary_change_is_accepted_at_once_and_nothing_else_is_reported():
    p = Player()
    p.see()
    assert p.see() == []
    event, = p.see(hp=90)
    assert (event.data["old"], event.data["new"]) == ({"hp": 100, "hp_max": 200}, {"hp": 90, "hp_max": 200})
    assert not event.data["first"] and not event.data["across_gap"]


@pytest.mark.parametrize("held, later, accepted", [
    (dict(exp=900, exp_percent=45.0), dict(exp=910, exp_percent=45.5), [900, 910]),  # EXP falls: still below the old EXP
    (dict(exp=900, exp_percent=45.0), dict(exp=1010, exp_percent=50.5), [1010]),  # the fall was a misread
    (dict(exp=1400, exp_percent=70.0), dict(exp=1410, exp_percent=70.5), [1400, 1410]),  # EXP jumps by more than 15%
    (dict(exp=1400, exp_percent=70.0), dict(exp=1010, exp_percent=50.5), [1010]),
    (dict(level=42, exp=5, exp_percent=0.1), dict(level=42, exp=9, exp_percent=0.2), [5, 9]),  # the level rises
    (dict(level=42, exp=5, exp_percent=0.1), dict(level=41, exp=1010, exp_percent=50.5), [1010]),
    (dict(level=40, exp=5, exp_percent=0.1), dict(level=41, exp=1010, exp_percent=50.5), [1010]),  # levels never fall
])
def test_unusual_changes_wait_for_a_later_reading(held, later, accepted):
    p = Player()
    p.see()
    assert p.see(**held) == []
    assert [new["exp"] for _, new in changes(p.see(**later))] == accepted


@pytest.mark.parametrize("held, later", [
    (dict(level=42, exp=5, exp_percent=0.1), dict(exp=9, exp_percent=0.2)),  # the level rises
    (dict(exp=900, exp_percent=45.0), dict(exp=910, exp_percent=45.5)),  # EXP falls
])
def test_a_value_read_but_held_back_is_visible_with_its_old_value_and_time(held, later):
    """Design 7.3, "Whether a value is current": `visible` says that a value was read, and `read_at` when it was accepted."""
    p = Player()
    p.see()
    before = p.time
    p.see(**held)
    now = p.state.snapshot()
    for name in held:
        assert (now[name].value, now[name].read_at, now[name].visible) == (START[name], before, True)
    p.see(**later)  # confirms it
    now = p.state.snapshot()
    for name, value in {**held, **later}.items():
        assert (now[name].value, now[name].read_at, now[name].visible) == (value, p.time, True)


def test_a_lower_level_is_never_accepted_while_the_name_is_the_same():
    p = Player()
    p.see()
    for _ in range(10):
        assert p.see(level=40) == []
    assert p.state.snapshot()["level"].value == 41


def test_a_held_change_is_thrown_away_after_three_undecided_observations():
    p = Player()
    p.see()
    p.see(level=42, exp=50, exp_percent=1.0)
    for exp in (40, 30, 20):  # a level above, but with less EXP than was held: neither confirmed nor back
        assert p.see(exp=exp) == []
    assert p.state.snapshot()["level"].value == 41
    assert p.see(exp=60) == []  # a new held change, not the old one confirmed
    assert changes(p.see(exp=60))[0][1]["exp"] == 60


# A picture sent again (the repeated-picture item): it neither confirms a held change nor counts against it.

@pytest.mark.parametrize("held, later", [
    (dict(exp=900, exp_percent=45.0), dict(exp=910, exp_percent=45.5)),  # EXP falls
    (dict(level=42, exp=5, exp_percent=0.1), dict(level=42, exp=9, exp_percent=0.2)),  # the level rises
])
def test_a_picture_sent_again_never_confirms_a_held_change(held, later):
    p = Player()
    p.see()
    assert p.see(**held) == []
    for _ in range(5):
        assert p.again() == []  # the misread, sent again, is not a second reading
    assert p.state.snapshot()["exp"].value == 1000
    assert [new["exp"] for _, new in changes(p.see(**later))] == [held["exp"], later["exp"]]  # a new picture still confirms


def test_pictures_sent_again_do_not_count_as_undecided():
    p = Player()
    p.see()
    p.see(level=42, exp=50, exp_percent=1.0)
    for _ in range(UNDECIDED + 2):
        p.again()
    assert changes(p.see(level=42, exp=60, exp_percent=1.2))[0][1]["exp"] == 50  # still held, and now confirmed


def test_a_picture_sent_again_keeps_the_values_current():
    p = Player()
    p.see()
    p.again(seconds=3.0)
    assert p.state.snapshot()["exp"].read_at == p.time and p.state.snapshot()["exp"].visible


def test_a_different_name_sent_again_is_not_read_twice():
    p = Player()
    p.see()
    p.see(character_name="Snaw")
    for _ in range(3):
        assert "stint_started" not in kinds(p.again())
    assert p.state.snapshot()["character_name"].value == "Snow"
    assert "stint_started" in kinds(p.see(character_name="Snaw"))  # a new picture with the same name is a second reading


def test_a_group_is_accepted_whole_or_not_at_all():
    p = Player()
    p.see()
    assert p.see(exp_percent=None, exp=1500) == []
    assert p.state.snapshot()["exp"].value == 1000


def test_a_level_up_to_a_level_that_cannot_be_read():
    """As at the first level with a digit that LeafPeek never saw."""
    p = Player(level=42, exp=353_364, exp_percent=99.0)
    p.see()
    p.see(level=None, exp=356_898, exp_percent=99.99)
    assert p.state.snapshot()["exp"].value == 356_898  # the mouse pointer on the level does not stop the EXP
    p.see(exp=92, exp_percent=0.02)
    assert p.state.snapshot()["exp"].value == 356_898  # too little to tell which level it is
    for exp, percent in ((2000, 0.51), (2100, 0.54), (15_384, 3.93)):
        p.see(exp=exp, exp_percent=percent)
    now = p.state.snapshot()
    assert (now["level"].value, now["level"].visible, now["exp"].value) == (43, False, 15_384)
    p.see(level=43, exp=15_666, exp_percent=4.0)
    assert p.state.snapshot()["exp"].value == 15_666 and p.state.snapshot()["level"].visible


@pytest.mark.parametrize("exp, percent, level", [(107_080, 30.0, 42), (142_774, 40.0, 42), (156_580, 40.0, 43), (39_145, 10.0, 43), (500_000, 60.0, 42)])
def test_after_a_gap_the_needed_exp_tells_the_level(exp, percent, level):
    """Two deaths, a gain, two level-ups with more or less EXP than before, and a level that cannot be told."""
    p = Player(level=42, exp=178_467, exp_percent=50.0)
    p.see()
    for more in (0, 1, 2):
        p.see(level=None, exp=exp + more, exp_percent=percent, seconds=20 if not more else 0.25)
    p.see(level=level, exp=exp + 3)
    p.see()
    assert p.state.snapshot()["level"].value == level


@pytest.mark.parametrize("more", [1.055, 1.17, 1.29])
def test_a_level_can_need_much_or_little_more_than_the_last(more):
    p = Player(level=14, exp=99_000, exp_percent=99.0)
    p.see()
    for percent in (0.6, 0.8, 1.0):
        p.see(level=None, exp=round(1000 * percent * more), exp_percent=percent)
    now = p.state.snapshot()
    assert (now["level"].value, now["exp"].value) == (15, round(1000 * more))


def test_a_level_that_is_covered_just_after_a_level_up():
    p = Player(level=42, exp=1_000, exp_percent=0.28)
    p.see()
    for exp in (10_000, 40_900):
        p.see(level=None, exp=exp, exp_percent=round(exp / 3569.13, 2))
    now = p.state.snapshot()
    assert (now["level"].value, now["exp"].value) == (42, 40_900)


def test_a_covered_value_keeps_its_last_value_and_the_next_change_crosses_a_gap():
    p = Player()
    p.see()
    for _ in range(8):
        p.see(hp=None, hp_max=None)
    hp = p.state.snapshot()["hp"]
    assert (hp.value, hp.read_at, hp.visible) == (100, 0.25, False)
    event, = p.see(hp=80, hp_max=200)
    assert event.data["across_gap"]
    event, = p.see(hp=70)
    assert not event.data["across_gap"]


def test_failed_captures_pause_the_stint_and_do_not_end_it():
    p = Player()
    p.see()
    paused, = p.fail()
    assert (paused.kind, paused.data["reason"]) == ("capture_paused", "minimized")
    assert p.fail() == []
    assert not p.state.snapshot()["hp"].visible
    assert kinds(p.see()) == ["capture_resumed"]
    assert {e.stint for e in p.events} == {1}


def test_a_lost_or_different_window_ends_the_stint():
    p = Player()
    p.see()
    assert kinds(p.fail(CaptureReason.WINDOW_GONE)) == ["stint_ended", "game_window_lost"]
    assert p.fail(CaptureReason.WINDOW_GONE) == []
    assert kinds(p.see())[:2] == ["stint_started", "game_window_found"]
    events = p.see(window=OTHER_WINDOW, exp=5, exp_percent=0.1)
    assert kinds(events)[:4] == ["stint_ended", "stint_started", "game_window_lost", "game_window_found"]
    assert all(e.data["first"] for e in events if e.kind == "value_changed")


def away_by_capture(p):
    for _ in range(50):
        p.fail()


def away_by_panel(p):
    for _ in range(50):
        p.hide()


@pytest.mark.parametrize("away", [away_by_capture, away_by_panel])
def test_after_ten_seconds_away_nothing_is_announced_until_the_name_is_read(away):
    p = Player()
    p.see()
    away(p)
    assert "identity_check_started" in kinds(p.see(character_name=None, exp=1100, exp_percent=55.0, hp=50))
    assert p.see(hp=40) == []
    events = p.see(character_name="Snow")
    assert kinds(events)[0] == "identity_check_ended" and events[0].data["outcome"] == "same_character"
    assert changes(events)[0][1]["exp"] == 1100
    assert {e.stint for e in p.events} == {1}


def test_a_lower_level_without_a_name_starts_an_identity_check():
    p = Player()
    p.see()
    assert kinds(p.see(character_name=None, level=14)) == ["identity_check_started"]


def test_a_different_name_read_twice_starts_a_new_stint():
    p = Player()
    p.see()
    assert kinds(p.see(character_name="Frost", level=14, exp=7, exp_percent=1.0)) == ["identity_check_started"]
    events = p.see()
    assert kinds(events)[:3] == ["stint_ended", "stint_started", "identity_check_ended"]
    assert events[2].data["outcome"] == "different_character"
    assert all(e.data["first"] for e in events if e.kind == "value_changed")
    assert p.state.snapshot()["level"].value == 14


def test_a_name_misread_once_changes_nothing():
    p = Player()
    p.see()
    p.see(character_name="Frost")
    assert kinds(p.see(character_name="Snow")) == ["identity_check_ended"]
    assert {e.stint for e in p.events} == {1}


@pytest.mark.parametrize("back, same", [(dict(exp=1100, exp_percent=55.0), True), (dict(exp=5, exp_percent=0.1), False), (dict(level=14), False)])
def test_without_a_name_the_level_and_exp_decide_after_thirty_seconds(back, same):
    p = Player()
    p.see()
    away_by_panel(p)
    p.see(character_name=None, **back)
    for _ in range(118):
        assert p.see() == []
    events = []
    while not events:
        events = p.see()
    assert "problem" in kinds(events)
    assert (events[-1].stint == 1) is same
    assert ("stint_ended" in kinds(events)) is not same


def test_a_falling_need_starts_an_identity_check():
    """Criterion 6 of 2026-12-16-count-exp-gained-without-an-accepted-level-…: a level that needs less EXP is a lower level."""
    p = Player(level=None, exp=100_000, exp_percent=20.0)
    p.see()
    assert kinds(p.see(character_name=None, exp=50_000, exp_percent=20.0)) == ["identity_check_started"]
    assert p.state.snapshot()["exp"].value == 100_000
    p = Player(level=None, exp=100_000, exp_percent=20.0)
    p.see()
    for _ in range(5):
        assert p.see(exp=50_000, exp_percent=20.0) == []  # with the name read and the same, no check, and nothing accepted
    assert p.state.snapshot()["exp"].value == 100_000


@pytest.mark.parametrize("back, same", [(dict(exp=100_000, exp_percent=20.0), True), (dict(exp=100_000, exp_percent=10.0), False)])
def test_without_a_name_or_level_the_need_decides_after_thirty_seconds(back, same):
    """Criterion 7 of the same item."""
    p = Player(level=None, exp=100_000, exp_percent=20.0)
    p.see()
    away_by_panel(p)
    p.see(character_name=None, **back)
    for _ in range(118):
        assert p.see() == []
    events = []
    while not events:
        events = p.see()
    assert "problem" in kinds(events)
    ended = [e.data["reason"] for e in events if e.kind == "stint_ended"]
    if same:
        assert events[-1].stint == 1 and ended == []
        assert [e.data["outcome"] for e in events if e.kind == "identity_check_ended"] == ["same_character"]
    else:
        assert ended == ["character_unknown"]


def test_just_after_a_level_up_the_need_cannot_tell_the_same_character():
    """Review round 1, finding 2: at 0.01% the old need is not exact, so a much lower level's character is not taken for
    the same one. With neither name nor level read, the check ends with a new stint, as before the item."""
    p = Player(level=50, exp=50, exp_percent=0.01)
    p.see()
    away_by_panel(p)
    p.see(character_name=None, level=None, exp=1_000, exp_percent=10.0)  # a level that needs 10,000, not about 500,000
    events = []
    for _ in range(200):
        events += p.see()
    assert [e.data["reason"] for e in events if e.kind == "stint_ended"] == ["character_unknown"]


def test_readings_without_a_level_do_not_throw_away_a_read_level_up():
    """Review round 1, finding 3: at levels 1 to 9 a level can need twice the one before, so with the badge covered the
    need cannot tell the next level. Those readings are not judged, as before the item, and the read level-up stays held."""
    p = Player(level=8, exp=990, exp_percent=99.0)  # level 8 needs 1,000
    p.see()
    p.see(level=9, exp=20, exp_percent=1.0)  # level 9 needs 2,000
    for exp in (40, 42, 44):
        p.see(level=None, exp=exp, exp_percent=exp / 20)
    p.see(level=9, exp=60, exp_percent=3.0)
    now = p.state.snapshot()
    assert (now["level"].value, now["exp"].value) == (9, 60)


def test_readings_whose_need_fell_do_not_throw_away_a_read_level_up():
    """The same for readings without a level that need less than the accepted level does: they are not judged either."""
    p = Player(level=49, exp=499_000, exp_percent=99.8)  # level 49 needs 500,000
    p.see()
    p.see(level=50, exp=5_500, exp_percent=1.0)  # level 50 needs 550,000
    for _ in range(3):
        p.see(level=None, exp=600, exp_percent=1.1)  # a misread: 6,050 cut short
    p.see(level=50, exp=6_600, exp_percent=1.2)
    now = p.state.snapshot()
    assert (now["level"].value, now["exp"].value) == (50, 6_600)


def test_the_first_name_of_a_stint_needs_no_check():
    p = Player(character_name=None)
    p.see()
    event, = p.see(character_name="Snow")
    assert event.data["new"] == {"character_name": "Snow"} and event.data["first"]


def test_no_change_compares_two_stints_and_events_are_numbered_without_gaps():
    p = Player()
    p.see()
    p.see(hp=90)
    p.fail(CaptureReason.WINDOW_GONE)
    p.see(hp=10)
    p.see(hp=20)
    assert [e.sequence for e in p.events] == list(range(1, len(p.events) + 1))
    seen = {}
    for e in (e for e in p.events if e.kind == "value_changed"):
        key = (e.stint, tuple(e.data["new"]))
        assert e.data["old"] == seen.get(key)
        seen[key] = e.data["new"]


def test_a_held_change_remembers_that_it_crossed_a_gap():
    p = Player()
    p.see()
    for _ in range(8):
        p.see(exp=None)
    p.see(exp=900, exp_percent=45.0)
    first, second = p.see(exp=910, exp_percent=45.5)
    assert first.data["across_gap"] and not second.data["across_gap"]


def test_a_rule_that_fails_accepts_nothing_new():
    def broken(*values):
        raise RuntimeError("a mistake in an extension")

    rules = ValueDefinition("job", is_unusual=broken, resolve=broken)
    p = Player()
    p.state = GameState([replace(EXTENSION, values=[*EXTENSION.values, rules])])
    p.see()
    for _ in range(10):
        assert p.see(job="Rogue") == []
    assert p.state.snapshot()["job"].value == "Bandit"
    assert changes(p.see(hp=90)) != []


def test_the_wait_for_the_name_counts_only_time_with_a_visible_status_bar():
    p = Player()
    p.see()
    p.see(character_name=None, level=14)  # starts a check
    for _ in range(160):
        p.fail()
    assert kinds(p.see(level=41, exp=1500, exp_percent=60.0, hp=5)) == ["capture_resumed"]
    for _ in range(160):
        assert p.hide() == []
    assert p.see() == []
    assert {e.stint for e in p.events} == {1}


def test_a_thrown_away_reading_does_not_end_a_gap():
    p = Player()
    p.see()
    for _ in range(20):
        p.fail()
    p.see(exp=900, exp_percent=45.0)  # misread
    event, = p.see(exp=1010, exp_percent=50.5)
    assert event.data["across_gap"]


def patch_extension():
    class Patch(Reader):
        name, panel, area, produces = "x.patch", "status_bar", "level", ("x.patch",)

        def read(self, area):
            return {}

    return Extension("x", readers=[Patch()])


def test_programs_and_rules_cannot_change_the_accepted_values():
    def meddle(old, new):
        new["hp"] = old["hp"] = 1
        return False

    p = Player()
    p.see()
    event, = p.see(hp=90)
    with pytest.raises(TypeError):
        event.data["new"]["hp"] = 1
    hp = next(u for u in p.state._units if "hp" in u.names)
    hp.rules = type("Meddler", (GroupCheck,), {"values": ("hp", "hp_max"), "agrees": lambda s, v: True, "is_unusual": lambda s, o, n: meddle(o, n)})()
    assert changes(p.see(hp=80)) == [({"hp": 90, "hp_max": 200}, {"hp": 80, "hp_max": 200})]


def test_a_name_read_for_the_first_time_waits_for_the_level_and_exp():
    p = Player(character_name=None)
    p.see()
    away_by_panel(p)
    assert kinds(p.see(exp=None)) == ["identity_check_started"]
    assert p.see(character_name="Snow") == []
    events = p.see(exp=1100, exp_percent=55.0)
    assert kinds(events)[0] == "identity_check_ended" and events[0].data["outcome"] == "same_character"


def test_names_that_keep_changing_do_not_stop_everything():
    p = Player()
    p.see()
    events = []
    for i in range(130):
        events += p.see(character_name=("Frost", "Hail")[i % 2])
    assert "identity_check_ended" in kinds(events)
    assert all(e.data["first"] for e in events if e.kind == "value_changed" and "character_name" in e.data["new"])


def test_built_in_values_are_announced_before_those_of_other_extensions():
    class Pair(GroupCheck):
        values = ("x.patch",)

        def agrees(self, values):
            return True

    p = Player()
    p.state = GameState([EXTENSION, replace(patch_extension(), checks=[Pair()])])
    assert list(changes(p.see(**{"x.patch": 1}))[-1][1]) == ["x.patch"]


def pair_extension(asked):
    """A group of two values, x.a and x.b, whose completion rule leaves x.b unknown. Its identity rule records what it is given."""
    class Pair(Reader):
        name, panel, area, produces = "x.pair", "status_bar", "level", ("x.a", "x.b")

        def read(self, area):
            return {}

    class Unknown(GroupCheck):
        values = ("x.a", "x.b")

        def agrees(self, values):
            return True

        def complete(self, old, read):
            return {**read, "x.b": None}

        def identity_signal(self, old, new):
            asked.append(dict(new))
            return False

    return Extension("x", readers=[Pair()], checks=[Unknown()])


def test_a_group_can_be_accepted_with_a_value_not_known():
    p = Player()
    p.state = GameState([EXTENSION, pair_extension([])])
    p.values["x.a"] = 1
    event, = [e for e in p.see() if e.kind == "value_changed" and "x.a" in e.data["new"]]
    assert event.data["first"] and dict(event.data["new"]) == {"x.a": 1, "x.b": None}
    assert "x.a" in p.state.snapshot() and "x.b" not in p.state.snapshot()


def test_identity_rules_get_none_for_a_value_not_read():
    asked = []
    p = Player()
    p.state = GameState([EXTENSION, pair_extension(asked)])
    p.values["x.a"] = 1
    p.see()
    p.see(character_name=None, **{"x.a": 2})  # with the name read and the same, no identity rule is asked
    assert asked[-1] == {"x.a": 2, "x.b": None}


def test_a_value_that_two_extensions_read_is_announced_once():
    p = Player()
    p.state = GameState([EXTENSION, patch_extension(), patch_extension()])
    assert [tuple(new) for _, new in changes(p.see(**{"x.patch": 1}))].count(("x.patch",)) == 1


def test_a_gap_ends_when_the_same_value_is_read_again():
    p = Player()
    p.see()
    for _ in range(8):
        p.see(hp=None)
    assert p.see(hp=100) == []
    event, = p.see(hp=90)
    assert not event.data["across_gap"]


def test_short_interruptions_do_not_restart_the_wait_for_the_name():
    p = Player()
    p.see()
    events = list(p.see(character_name=None, level=14))
    p.values["level"] = 41
    for _ in range(5):
        for _ in range(40):
            events += p.see()
        events += p.hide()
    assert "identity_check_ended" in kinds(events)


def test_one_unreadable_frame_at_the_end_of_the_wait_does_not_end_the_stint():
    p = Player()
    p.see()
    away_by_panel(p)
    p.see(character_name=None)
    for _ in range(119):
        assert p.see() == []
    assert "identity_check_ended" in kinds(p.see(exp=None))
    assert {e.stint for e in p.events} == {1}


def test_a_different_name_at_the_end_of_the_wait_keeps_the_characters_apart():
    p = Player()
    p.see()
    away_by_panel(p)
    p.see(character_name=None)
    for _ in range(119):
        assert p.see() == []
    events = p.see(character_name="Frost", exp=1100, exp_percent=55.0, hp=5)
    assert all(e.data["first"] for e in events if e.kind == "value_changed")


def test_a_rule_with_an_answer_that_is_not_true_or_false_does_not_stop_the_others():
    class Odd:
        def __bool__(self):
            raise ValueError("neither")

    p = Player()
    p.state = GameState([replace(EXTENSION, values=[*EXTENSION.values, ValueDefinition("job", is_unusual=lambda old, new: Odd())])])
    p.see()
    assert changes(p.see(job="Rogue", hp=90))[0][1]["hp"] == 90


def test_one_misread_name_before_the_name_is_covered_does_not_end_the_stint():
    p = Player()
    p.see()
    p.see(character_name="Snov")
    p.values["character_name"] = None
    while "identity_check_ended" not in kinds(p.events) and p.time < 60:
        p.see()
    assert {e.stint for e in p.events} == {1}


@pytest.mark.parametrize("level", [60, 14])
def test_an_old_answer_does_not_decide_about_a_character_seen_later(level):
    p = Player(character_name=None)
    p.see()
    away_by_panel(p)
    for _ in range(20):
        p.see()
    away_by_panel(p)
    p.see(character_name="Frost", level=level, exp=None)
    for _ in range(8):
        p.see(exp=7, exp_percent=1.0)
    assert p.state.snapshot()["level"].value == level
    assert all(e.data["first"] for e in p.events if e.kind == "value_changed")


@pytest.mark.parametrize("gone", ["hide", "fail"])
def test_time_out_of_sight_does_not_count_towards_the_wait(gone):
    p = Player()
    p.see()
    p.see(character_name=None, level=14)
    p.values["level"] = 41
    for _ in range(8):  # 64 seconds, nearly all out of sight, but never 10 at once
        for _ in range(32):
            getattr(p, gone)()
        p.see()
    assert "identity_check_ended" not in kinds(p.events)


def test_a_check_starts_over_when_the_status_bar_goes_away_again():
    p = Player()
    p.see()
    away_by_panel(p)
    p.see(character_name=None)
    for _ in range(80):
        p.see()
    away_by_panel(p)
    for _ in range(60):  # another 15 seconds: 35 in all
        assert p.see(exp=None) == []


def test_before_the_wait_is_over_only_the_current_frame_decides():
    p = Player(character_name=None)
    p.see()
    away_by_panel(p)
    for _ in range(20):
        p.see()
    assert p.see(character_name="Snow", exp=None) == []
    assert "identity_check_ended" in kinds(p.see(exp=1000))


def test_during_an_identity_check_no_old_value_is_shown_as_visible():
    p = Player()
    p.see()
    assert kinds(p.see(character_name=None, level=14)) == ["identity_check_started"]
    now = p.state.snapshot()
    assert now["level"].value == 41  # the old character's, kept until the check ends
    assert not any(value.visible for value in now.values())  # read in this picture, but not accepted: not current
    events = p.see(character_name="Snow", level=41)
    assert kinds(events)[0] == "identity_check_ended" and p.state.snapshot()["level"].visible


# Characters are told apart by the folded name (item 2026-12-03-notice-a-quick-change-…). The numbers are that item's criteria.

UNNAMED = {"character_name_folded": None, "job": None}  # a picture of a fade: `character_name` is not read in these tests anyway
LVY = {"character_name": None, "character_name_folded": "lvy", "hp": 900, "hp_max": 1000, "mp": 400, "mp_max": 500, "job": "Magician"}
SNOW = {"character_name": "Snow", "character_name_folded": "Snow"}
HIGHER = {"level": 60, "exp": 90_000, "exp_percent": 30.0}


def folded(name="Wlllow", **values):
    """A character whose name has an I or an l, so that only its folded name is read, seen once."""
    p = Player(character_name=None, character_name_folded=name, **values)
    p.see()
    return p


def value(p, name):
    return p.state.snapshot()[name].value


def ended(p):
    return [(e.data["reason"], e.data["character_name"]) for e in p.events if e.kind == "stint_ended"]


def assert_a_switch_is_noticed(p, **new):
    """The first picture of the new character only starts a check; the second starts its stint, with no value from before."""
    assert kinds(p.see(**new)) == ["identity_check_started"]
    assert not any(v.visible for v in p.state.snapshot().values())
    events = p.see()
    assert kinds(events)[:3] == ["stint_ended", "stint_started", "identity_check_ended"]
    assert (events[0].data["reason"], events[2].data["outcome"]) == ("character_changed", "different_character")
    assert all(e.data["first"] and e.stint == 2 for e in events if e.kind == "value_changed")
    assert value(p, "hp") == p.values["hp"] and value(p, "exp") == p.values["exp"]


@pytest.mark.parametrize("away", [0, 20], ids=["at once", "after 5 s away"])
@pytest.mark.parametrize("old, new", [
    ({}, HIGHER),
    ({}, dict(level=42, exp=90, exp_percent=3.0)),
    ({}, dict(exp=1100, exp_percent=55.0)),
    (dict(level=None, exp=100_000, exp_percent=20.0), dict(exp=110_000, exp_percent=20.0)),
], ids=["level 60", "level 42", "the same level", "no level, a higher need"])
def test_a_switch_to_a_name_with_i_or_l_is_noticed_whatever_the_level(away, old, new):
    """Criterion 1."""
    p = folded(**old)
    for _ in range(away):
        p.hide()
    assert_a_switch_is_noticed(p, **LVY, **new)


def test_a_switch_between_a_name_with_i_or_l_and_one_without_is_noticed():
    """Criteria 2 and 8."""
    p = Player()
    p.see()
    assert_a_switch_is_noticed(p, **LVY, **HIGHER)
    assert ended(p) == [("character_changed", "Snow")]
    assert "character_name" not in p.state.snapshot()
    p = folded("lvy")
    assert_a_switch_is_noticed(p, **{**LVY, **SNOW}, **HIGHER)
    assert ended(p) == [("character_changed", None)]  # the folded name would be a guess
    assert value(p, "character_name") == "Snow"
    assert not any("character_name_folded" in e.data["new"] for e in p.events if e.kind == "value_changed")


def test_one_misread_folded_name_changes_nothing():
    """Criterion 3."""
    p = folded()
    assert kinds(p.see(character_name_folded="lvy")) == ["identity_check_started"]
    assert p.again() == []
    event, = p.see(character_name_folded="Wlllow")
    assert (event.kind, event.data["outcome"], event.stint) == ("identity_check_ended", "same_character", 1)


def test_one_misread_lower_level_beside_a_folded_name_causes_no_silence():
    """Criterion 4."""
    p = folded()
    assert p.see(level=14) == []
    event, = p.see(level=41, exp=1100, exp_percent=55.0)
    assert event.data["new"]["exp"] == 1100


@pytest.mark.parametrize("exp, percent, first, second", [
    (110_000, 22.0, 110_000, 110_000),
    (90_000, 18.0, 100_000, 90_000),
    (1_000, 0.2, 100_000, 100_000),
], ids=["more EXP", "less EXP", "below 0.5%"])
def test_a_long_time_away_beside_a_folded_name_causes_no_silence(exp, percent, first, second):
    """Criterion 5."""
    p = folded(level=None, exp=100_000, exp_percent=20.0)
    for _ in range(48):
        p.hide()
    p.see(exp=exp, exp_percent=percent)
    assert value(p, "exp") == first
    p.see()
    assert value(p, "exp") == second
    assert not {"identity_check_started", "stint_ended"} & set(kinds(p.events))


def test_an_unnamed_picture_of_a_fade_lets_hp_and_mp_into_the_old_stint():
    """Criterion 6, a limit: nothing yet says that this is another character."""
    p = folded()
    for _ in range(20):
        p.hide()
    assert kinds(p.see(**{**LVY, **UNNAMED}, **HIGHER)) == ["value_changed"] * 2
    assert (value(p, "level"), value(p, "exp"), value(p, "hp"), value(p, "mp")) == (41, 1000, 900, 400)
    assert_a_switch_is_noticed(p, **LVY)
    assert (value(p, "level"), [e.stint for e in p.events if e.kind == "value_changed" and e.data["new"].get("level") == 60]) == (60, [2])


def test_an_unnamed_picture_without_an_absence_is_judged_at_once():
    """Criterion 13, a limit."""
    p = folded()
    p.see(**UNNAMED, hp=90, exp=1010, exp_percent=50.5)
    assert (value(p, "hp"), value(p, "exp"), p.state.snapshot()["hp"].visible) == (90, 1010, True)
    assert_a_switch_is_noticed(p, **LVY)


def test_without_any_name_a_lower_level_or_a_long_time_away_causes_silence_and_a_higher_level_does_not():
    """Criterion 7: as before."""
    p = folded(None)
    assert kinds(p.see(level=14)) == ["identity_check_started"]
    p.values["level"] = 41
    for _ in range(118):
        assert p.see() == []
    p = folded(None)
    for _ in range(48):
        p.hide()
    assert kinds(p.see()) == ["identity_check_started"]
    p = folded(None)
    for _ in range(20):
        p.hide()
    p.see(**HIGHER)
    p.see()
    assert value(p, "level") == 60 and "identity_check_started" not in kinds(p.events)


def test_the_status_bar_going_away_during_a_check_does_not_start_it_afresh():
    """Criterion 14, first part."""
    p = folded()
    assert kinds(p.see(**LVY, **HIGHER)) == ["identity_check_started"]
    assert p.hide() == []
    assert p.see(**UNNAMED) == []
    p.see(character_name_folded="lvy")
    assert ended(p) == [("character_changed", None)]


def test_a_check_without_a_name_ends_after_thirty_seconds_with_the_bar_in_view():
    """Criterion 14, second part: 20 pictures, 1 second without a bar, then pictures until the check ends."""
    p = folded()
    p.see(character_name_folded="lvy")
    for _ in range(20):
        assert p.see(**UNNAMED) == []
    for _ in range(4):
        assert p.hide() == []
    for _ in range(100):  # the first has no picture with the bar before it, so 5 and 24.75 seconds in view
        assert p.see() == []
    assert "identity_check_ended" in kinds(p.see())


def test_two_names_that_differ_only_in_i_and_l_count_as_one_character():
    """Criterion 15, a limit: the folded names are the same, so the lower level is taken for a misread, for the whole stint."""
    p = folded()
    for _ in range(48):
        p.hide()
    for _ in range(200):
        p.see(**{**LVY, "character_name_folded": "Wlllow"}, level=14, exp=7, exp_percent=1.0)
    assert (value(p, "hp"), value(p, "job"), value(p, "level"), value(p, "exp")) == (900, "Magician", 41, 1000)
    assert not {"identity_check_started", "stint_ended"} & set(kinds(p.events))


def test_of_two_values_marked_as_the_identity_the_first_counts():
    """Criterion 16. The engine puts the built-in extensions first."""
    other = replace(patch_extension(), values=[ValueDefinition("x.patch", identity=True)])
    p = Player(**{"x.patch": "one"})
    p.state = GameState([EXTENSION, other])
    p.see()
    assert "identity_check_started" not in kinds(p.see(**{"x.patch": "two"}))
    assert kinds(p.see(character_name="Frost")) == ["identity_check_started"]
    p = Player(**{"x.patch": "one"})
    p.state = GameState([other])
    p.see()
    assert kinds(p.see(**{"x.patch": "two"})) == ["identity_check_started"]
