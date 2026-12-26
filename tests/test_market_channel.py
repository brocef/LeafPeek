"""The channel of the Market Analyzer's visits (part B of work item
2026-12-06-detect-the-server-and-channel-from-the-change-channel-window-and-keep-them-for-the-session, criterion 23).
Every seller here is invented, never a real player's."""

from __future__ import annotations

import sqlite3

import pytest

from leafpeek.plugin import Value
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import GONE
from test_market_analyzer import Game, row, shop

OPAL, GARNET = shop([row("Opal", 800)], "Seller A"), shop([row("Garnet", 900)], "Seller B")


class Played(Game):
    """`channel` and `server` are out of sight, as during play."""

    channel = server = None

    def state(self, value, **more):
        state = super().state(value, **more)
        state.values.update({name: Value(known, 1.0, False) for name in ("channel", "server") if (known := getattr(self, name)) is not None})
        return state

    def learns(self, channel, since, server="Windia"):
        """The window is read: the event, and then a picture without a shop."""
        self.channel, self.server = channel, server
        self.analyzer.moved({"server": server, "channel": channel, "since": since})
        self.show(None)

    @property
    def stored(self):
        return self.store._db.execute("select seller, channel, server from visits order by id").fetchall()


@pytest.fixture
def game():
    return Played()


def looks_in(game, *shops):
    """One shop after another, each until its visit is over."""
    for one in shops:
        game.show(one)
        game.show(None, GONE + 1)
        game.show(None)


def test_a_visit_takes_the_channel_that_is_known(game):
    game.channel = 18
    looks_in(game, OPAL)
    assert game.stored == [("Seller A", 18, None)]


def test_a_channel_that_becomes_known_while_the_shop_is_in_sight(game):
    game.show(OPAL)
    game.channel = 18
    game.show(OPAL)
    game.channel = None  # lost, with the shop still in sight
    game.show(OPAL)
    assert game.analyzer.visits.open.channel == 18


@pytest.mark.parametrize("now", [35, None])
@pytest.mark.parametrize("away", [0.5, GONE + 1])
def test_a_shop_that_was_out_of_sight_has_the_channel_known_then(game, now, away):
    game.channel = 18
    game.show(OPAL)
    game.show(None, away)
    game.show(None)
    game.channel = now
    game.show(OPAL)
    assert game.analyzer.visits.open.channel == now and len(game.stored) == 1  # it is the same visit


def test_visits_since_the_last_possible_change_get_a_channel_read_later(game):
    looks_in(game, OPAL)
    since = game.now
    looks_in(game, GARNET)
    changes = game.store.changes
    game.learns(18, since)
    assert game.stored == [("Seller A", None, None), ("Seller B", 18, None)] and game.store.changes == changes + 1
    game.learns(35, 0.0)  # read again: what could not be told then never gets one
    assert game.stored == [("Seller A", None, None), ("Seller B", 18, None)]


def test_a_visit_that_began_before_the_last_possible_change_gets_none(game):
    """Though it went on after it."""
    game.show(OPAL)
    game.show(None)
    since = game.now
    looks_in(game, OPAL)
    game.learns(18, since)
    assert game.stored == [("Seller A", None, None)]


def test_a_visit_of_another_world_gets_none(game):
    game.server = "Zenith"
    looks_in(game, OPAL)
    game.learns(18, 0.0)
    assert game.stored == [("Seller A", None, "Zenith")]


def test_visits_from_before_a_restart_get_none(tmp_path):
    path = tmp_path / "scans.sqlite3"
    game = Played(Store(path))
    looks_in(game, OPAL)
    game.analyzer.close()
    again = Played(Store(path), now=game.now)
    again.learns(18, 0.0)
    assert again.stored == [("Seller A", None, None)]


def test_a_channel_that_was_lost_or_chosen_at_login_changes_no_visit(game):
    looks_in(game, OPAL)
    for channel, since in ((None, None), (27, None)):
        game.learns(channel, since)
    assert game.stored == [("Seller A", None, None)]


def test_a_visit_still_open_is_written_with_the_channel(game):
    game.show(OPAL)
    game.learns(18, 0.0)
    game.show(None, GONE + 1)
    game.show(None)
    assert game.stored == [("Seller A", 18, None)]


def own(game, *counts):
    """The player's own shop, which is cut into parts while it is open: a new one each time a row's count was seen twice."""
    for count in counts:
        for _ in range(2):
            game.show(shop([row("Opal", 800, count)], "Hero A", top=True), player="Hero A")


@pytest.mark.parametrize("since, channel", [(0.0, 18), (0.6, None)])
def test_each_part_of_the_player_s_own_shop_gets_a_channel_read_later(game, since, channel):
    """If the whole visit began since the last possible change; otherwise none does, also not a part that began after it."""
    begun = game.now
    own(game, 5, 4, 3)
    game.show(None, GONE + 1)
    game.show(None)
    game.learns(18, begun + since)
    assert game.stored == [("Hero A", channel, None)] * 3


def test_a_channel_that_is_stored_already_is_never_written_over(game):
    game.channel = 18
    game.show(OPAL)
    visit = game.analyzer.visits.open
    visit.channel = 35
    game.store.place([visit])
    assert game.stored == [("Seller A", 18, None)]


def test_the_channel_is_stored_later_when_the_database_refuses_it(game, monkeypatch):
    looks_in(game, OPAL)
    with monkeypatch.context() as patched:
        patched.setattr(game.store, "place", lambda visits: (_ for _ in ()).throw(sqlite3.OperationalError("database is locked")))
        with pytest.raises(sqlite3.OperationalError):
            game.analyzer.moved({"server": "Windia", "channel": 18, "since": 0.0})
            game.analyzer.step(game.state(None))
        game.analyzer.step(game.state(None))  # and is not asked again at once
    game.now += 60
    game.analyzer.step(game.state(None))
    game.analyzer.step(game.state(None))
    assert game.stored == [("Seller A", 18, None)]
