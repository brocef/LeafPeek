"""Signs of the player, and what is none (the item "The Progression Tracker pauses by itself while the player is away", decisions 1, 2 and 5). Every value is made up."""

from __future__ import annotations

from dataclasses import replace

import pytest

from leafpeek.helpers.presence import AWAY_AFTER, GAP, Presence
from leafpeek.plugin import Area, Event, State, Value

HERE = Area(0, 0, 10, 10, "", 1)
RING = {"name": "Ring", "equipment": {"stats": [["STR", 1]]}, "place": [1, 2, 3, 4]}
VALUES = {"exp": 100, "hp": 50, "mp": 50, "map": "A Field", "player_shop": {"scroll_position": 0, "rows": [1, 2]}, "descriptions": [RING],
          "shop": {"own": [1], "mesos": 5}, "level": 10}


class Seen:
    def __init__(self, **more):
        self.time, self.values, self.windows, self.presence = 1000.0, dict(VALUES), {"exp_text", "player_shop", "descriptions"}, Presence(1000.0, **more)
        self.silences = []

    def picture(self, seconds=1.0, unread=(), **values):
        self.time += seconds
        self.values |= values
        return self._keep(self.presence.see(self.state(unread)))

    def state(self, unread=()):
        return State(self.time + 0.3, {name: Value(value, self.time, name not in unread) for name, value in self.values.items()},
                     dict.fromkeys(self.windows, HERE), picture_time=self.time, new_picture_time=1000.0)

    def quiet(self, seconds, every=1.0):
        for _ in range(round(seconds / every)):
            self.picture(every)
        return self

    def tell(self, kind, **data):
        return self._keep(self.presence.hear(Event(kind, 1, self.time, 1, data)))

    def _keep(self, silence):
        self.silences += [silence] if silence is not None else []
        return silence


@pytest.fixture
def away():
    seen = Seen().quiet(130)
    assert seen.presence.away_since == 1000.0 and not seen.silences
    return seen


def test_two_minutes_without_a_sign():
    seen = Seen().quiet(AWAY_AFTER - 1)
    assert seen.presence.away_since is None
    assert seen.quiet(1).presence.away_since == 1000.0  # from the last sign on


@pytest.mark.parametrize("name, value", [("player_shop", {"scroll_position": 9, "rows": [1, 2]}), ("descriptions", [RING | {"name": "Hat"}])])
def test_what_changed_while_nobody_needed_the_panel_is_no_sign(away, name, value):
    """A plugin that needs it was turned on again: the picture of now says nothing against one from before it was off."""
    def seen(reason):
        away.time += 1
        state = away.state(() if not reason else (name,))
        return away.presence.see(replace(state, areas=state.areas | {name: replace(HERE, reason=reason)}))

    assert seen("not_needed") is None
    away.values[name] = value
    assert seen("") is None and away.presence.away_since == 1000.0
    away.values[name] = VALUES[name]
    assert seen("unreadable") is None  # a moment in which it does not read
    assert seen("") is not None  # and from then on a change is a sign, as before


@pytest.mark.parametrize("values, sign", [({"exp": 101}, "EXP"), ({"hp": 49}, "HP"), ({"mp": 49}, "MP"), ({"map": "A Town"}, "another map"),
                                          ({"player_shop": {"scroll_position": 9, "rows": [1, 2]}}, "another page of a shop"),
                                          ({"descriptions": [RING | {"name": "Hat"}]}, "another item"),
                                          ({"descriptions": [RING | {"equipment": {"stats": [["STR", 2]]}}]}, "another item")])
def test_what_is_a_sign_in_a_picture(away, values, sign):
    silence = away.picture(**values)
    assert silence == (1000.0, away.time, sign, True) and away.presence.away_since is None


@pytest.mark.parametrize("values", [{"exp": 1}, {"hp": 51}, {"mp": 51}, {"level": 9}, {"player_shop": {"scroll_position": 0, "rows": [1]}}, {"shop": {"own": [], "mesos": 9}},
                                    {"player_shop": {"scroll_position": None, "rows": [1]}}, {"descriptions": []}, {"descriptions": [RING | {"equipment": None}]},
                                    {"descriptions": [RING | {"place": [9, 9, 3, 4]}]}])
def test_what_is_none(away, values):
    assert away.picture(**values) is None and away.presence.away_since == 1000.0
    if None not in (values.get("player_shop") or {"": 0}).values() and values.get("descriptions") != []:
        return
    assert away.picture(**{name: VALUES[name] for name in values}) is None  # it reads again, as it was


def test_a_value_that_does_not_read_is_no_sign(away):
    assert away.picture(unread=("mp",), mp=3) is None
    assert away.picture(mp=50) is None
    assert away.picture(mp=49).sign == "MP"


@pytest.mark.parametrize("window, sign", [("player_shop", "a shop"), ("shop", "a shop"), ("inventory", "the inventory"), ("descriptions", "an item's details")])
def test_a_window_that_opens_or_closes(away, window, sign):
    away.windows ^= {window}
    assert away.picture().sign == sign
    away.quiet(130).windows ^= {window}
    assert away.picture().sign == sign


def test_a_capture_that_fails_for_a_moment_closes_no_window(away):
    """The engine then has no areas and no value is visible, and the picture's time stays the last one's for 3 seconds. The picture after it has the windows again."""
    windows, last = set(away.windows), away.time
    away.windows.clear()
    for later in (0.1, 0.2, 2.9):
        state = away.state(unread=VALUES)
        assert state.picture_time == last and away.presence.see(replace(state, time=last + later)) is None
    away.windows |= windows
    assert away.picture(4) is None and away.presence.away_since == 1000.0
    away.windows -= {"player_shop"}
    assert away.picture().sign == "a shop"


def test_other_areas_come_and_go(away):
    away.windows ^= {"exp_text", "gain_lines", "minimap"}
    assert away.picture() is None


@pytest.mark.parametrize("kind, data, sign", [("exp_progress", {"amount": 5}, "EXP"), ("exp_received", {"amount": 5}, "a gain message"), ("mesos_gained", {"amount": 5}, "a gain message"),
                                              ("item_gained", {"item": "x"}, "a gain message"), ("item_not_in_table", {"item": "x"}, "a gain message"),
                                              ("stint_started", {}, "a new character"), ("game_window_found", {}, "the game is back"),
                                              ("capture_resumed", {"reason": "minimized"}, "the game is back")])
def test_what_is_a_sign_among_the_events(away, kind, data, sign):
    assert away.tell(kind, **data).sign == sign and away.presence.away_since is None


@pytest.mark.parametrize("kind, data", [("exp_progress", {"amount": -5}), ("exp_progress", {"amount": None}), ("died", {"exp_lost": 5}), ("death_updated", {"exp_lost": 5}),
                                        ("capture_paused", {"reason": "minimized"}), ("capture_resumed", {"reason": "failed"}), ("capture_resumed", {"reason": "timed_out"}),
                                        ("game_window_lost", {})])
def test_what_is_none_among_the_events(away, kind, data):
    assert away.tell(kind, **data) is None and away.presence.away_since == 1000.0


def test_pictures_far_apart_say_nothing():
    """Criterion 5."""
    seen = Seen().quiet(3600, every=10.0)
    assert seen.presence.away_since is None
    last = seen.time
    assert seen.quiet(119).presence.away_since is None
    assert seen.quiet(1).presence.away_since == last
    assert seen.picture(60) is None and seen.presence.away_since == last  # an absence that was found goes on over a gap
    assert seen.quiet(3 * GAP, every=GAP).presence.away_since == last


def test_no_picture_for_longer_than_the_time():
    """As when the computer slept, whose clock runs on, or a browser's page in the background. The first picture after it tells."""
    seen = Seen().quiet(90)
    assert seen.picture(3 * 3600) is None and seen.presence.away_since == 1000.0  # nothing happened: they were away since the last sign
    seen = Seen().quiet(90)
    silence = seen.picture(3 * 3600, exp=5000)
    assert silence.sign == "EXP" and not silence.away and seen.presence.away_since is None  # they played, and nobody saw it


def test_without_a_picture_nothing_is_said():
    seen = Seen()
    for _ in range(300):
        seen.time += 1
        assert seen.presence.see(State(seen.time, {}, {})) is None
    assert seen.presence.away_since is None


def test_a_sign_told_late():
    """The event of a picture can come after the state of the next one, which found the player away."""
    seen = Seen().quiet(119)
    late = seen.time
    assert seen.quiet(1).presence.away_since == 1000.0
    assert seen.presence.hear(Event("mesos_gained", 1, late, 1, {"amount": 5})) == (1000.0, late, "a gain message", False)
    assert seen.presence.away_since is None
    assert seen.presence.sign(late - 5, "EXP") is None
    assert seen.quiet(118).presence.away_since is None and seen.quiet(1).presence.away_since == late


def test_a_sign_in_the_picture_that_ends_the_time():
    """The same whether its state or its event comes first."""
    first, second = Seen().quiet(119), Seen().quiet(120)
    first.time += 1
    assert first.tell("mesos_gained", amount=5) == second.tell("mesos_gained", amount=5) == (1000.0, 1120.0, "a gain message", False)


def test_another_time():
    assert Seen(away_after=60).quiet(60).presence.away_since == 1000.0
