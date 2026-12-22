"""Values that were not looked for in a picture sent in parts stay as they are, `GameState.observe(…, unseen=…)` (work item
2026-12-20-server-part-6a-sending-less-the-python, the spec's section 5)."""

from __future__ import annotations

from conftest import make_window
from leafpeek.engine.helping import Running
from leafpeek.engine.state import UNDECIDED, GameState
from leafpeek.extend import Extension, GroupCheck, Reader, Reading, ValueDefinition
from leafpeek.helpers import BUILT_IN
from leafpeek.helpers.deaths import PATIENCE
from test_state import Player


class Gives(Reader):
    def __init__(self, panel, *produces):
        self.name, self.panel, self.area, self.produces = panel, panel, "all", produces

    def read(self, area):
        raise NotImplementedError


class Pair(GroupCheck):
    """Two values of two panels. With one of them, the group works the other out as it was."""

    values = ("left", "right")

    def agrees(self, values):
        return True

    def complete(self, old, read):
        return None if old is None else {**old, **read}


COIN = ValueDefinition("coins", is_unusual=lambda old, new: new < old)  # a fall waits for a second reading
EXTENSION = Extension("made", readers=(Gives("purse", "coins"), Gives("sign", "map"), Gives("one", "left"), Gives("two", "right")),
                      checks=(Pair(),), values=(COIN, ValueDefinition("map")))


class Game:
    def __init__(self):
        self.state, self.time = GameState([EXTENSION]), 0.0

    def look(self, unseen=(), again=False, **values):
        """The next picture, half a second later: its events of values, by name."""
        self.time += 0.5
        readings = {n: Reading.none("not_looked_for") for n in unseen}
        readings |= {n: Reading.none("not_open") if v is None else Reading.of(v) for n, v in values.items()}
        events = self.state.observe(self.time, make_window(), readings, again, frozenset(unseen))
        return [dict(e.data["new"]) for e in events if e.kind == "value_changed"]

    def value(self, name):
        found = self.state.snapshot().get(name)
        return found and (found.value, found.read_at, found.visible)


def test_a_value_that_was_not_looked_for_keeps_its_value_its_time_and_whether_it_is_visible():
    game = Game()
    game.look(coins=5, map="Henesys")
    for _ in range(3):
        assert game.look(unseen=("map",), coins=5) == []
        assert game.value("map") == ("Henesys", 0.5, True) and game.value("coins") == (5, game.time, True)
    game.look(coins=5, map=None)  # looked for, and not there
    assert game.value("map") == ("Henesys", 0.5, False)
    game.look(unseen=("map",), coins=5)  # it does not come back by not being looked for
    assert game.value("map") == ("Henesys", 0.5, False)


def test_a_value_that_was_looked_for_and_not_read_is_not_visible_as_today():
    game = Game()
    game.look(coins=5, map="Henesys")
    game.look(unseen=("coins",), map=None)
    assert game.value("map") == ("Henesys", 0.5, False) and game.value("coins") == (5, 0.5, True)


def test_a_value_never_read_is_not_made_by_not_being_looked_for():
    game = Game()
    game.look(unseen=("map",), coins=5)
    assert game.value("map") is None


def test_a_held_change_is_neither_confirmed_nor_dropped_while_it_is_not_looked_for():
    game = Game()
    game.look(coins=5, map="Henesys")
    assert game.look(coins=3, map="Henesys") == [] and game.value("coins") == (5, 0.5, True)  # held
    for _ in range(UNDECIDED + 2):
        assert game.look(unseen=("coins",), map="Henesys") == []
    assert game.value("coins") == (5, 0.5, True)
    assert game.look(coins=3, map="Henesys") == [{"coins": 3}]  # its second reading


def test_a_group_of_which_a_part_was_not_looked_for_is_not_judged():
    """Else the rest would be worked out, and the value that nobody looked for told as read now."""
    game = Game()
    game.look(left=1, right=1)
    assert game.look(unseen=("right",), left=2) == []
    assert game.value("right") == (1, 0.5, True) and game.value("left") == (1, 0.5, True)
    assert game.look(left=2, right=None) == [{"left": 2, "right": 1}]  # as today, when it was looked for


def test_after_a_time_without_pictures_nothing_is_visible_by_not_being_looked_for():
    from leafpeek.platform.base import CaptureReason
    game = Game()
    game.look(coins=5, map="Henesys")
    game.state.no_picture(1.0, CaptureReason.STREAM_LOST)
    game.look(unseen=("map",), coins=5)
    assert game.value("map") == ("Henesys", 0.5, False)


# --- The helpers that come with LeafPeek

class Told:
    """The status bar's values and all helpers, given pictures that name the status bar or do not."""

    def __init__(self):
        self.player = Player()
        self.running, self.time, self.events = Running(self.player.state, BUILT_IN), 0.0, []

    def look(self, named=True, **values):
        self.time += 0.5
        self.player.values.update(values)
        readings = self.player.readings() if named else {name: Reading.none("not_looked_for") for name in self.player.readings()}
        events = self.player.state.observe(self.time, make_window(), readings, False, frozenset() if named else frozenset(readings))
        new = self.running.run(self.time, events)
        self.events += new
        return [e.kind for e in new]


def test_an_hp_of_0_counts_once_however_many_pictures_do_not_look_for_it():
    """A death without an EXP loss is told when HP was read as 0 in more than `PATIENCE` pictures."""
    told = Told()
    told.look()
    told.look(hp=0)
    for _ in range(2 * PATIENCE):
        assert told.look(named=False) == []
    for _ in range(PATIENCE - 1):
        assert told.look() == []
    assert told.look() == ["died"]


def test_an_hp_misread_as_0_is_no_death_after_pictures_that_do_not_look_for_it():
    told = Told()
    told.look()
    told.look(hp=0)
    for _ in range(2 * PATIENCE):
        told.look(named=False)
    told.look(hp=100)
    assert told.events == []
