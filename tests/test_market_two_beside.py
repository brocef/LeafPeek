"""Two LeafPeeks on one database that look into one shop at overlapping times, by chance: which earlier record a visit is compared with. All of these are in
rust/books/market-together.jsonl.gz. Every seller here is invented."""

from __future__ import annotations

import random
import sqlite3

import pytest

from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import GONE
from test_market_analyzer import Game, row, shop
from test_market_own_opening import close, look
from test_market_two_writers import START, ready

# Chosen from 300. Each is told apart by the book when one of the rules in `_before_it` (rust/market/src/store/earlier.rs) is left out. In number 193 the two count
# a sale twice: each saw the shop for a moment and then for longer, in turns, and `_without_others` looks only for records of the same time.
SEEDS = (34, 98, 129, 185, 212, 214)


@pytest.mark.parametrize("seed", SEEDS)
def test_two_leafpeeks_look_into_one_shop(tmp_path, seed):
    """However their looks overlap, they count together no more than was sold. The opening of a shop of the player's own is seen in some, and in others not."""
    chance, path, now = random.Random(seed), tmp_path / "market.sqlite", START
    path.write_bytes(ready())
    own = chance.random() < 0.4
    stock, games, true = [["Opal", 800, 9], ["Garnet", 900, 9], ["Topaz", 700, 1]], {}, 0
    button = False if own and chance.random() < 0.7 else True
    for _ in range(chance.randint(8, 22)):
        what, who = chance.random(), chance.choice("ab")
        if what < 0.1 and who in games:
            game = games.pop(who)
            game.now = now
            (game.store if chance.random() < 0.5 else game.analyzer).close()
        elif what < 0.35:
            one = chance.choice(stock)
            if one[2] and button:
                many = chance.randint(1, one[2])
                one[2] -= many
                true += many
        elif what < 0.5:
            now += chance.choice((5, 30, 700))
        elif what < 0.6 and own:
            button = True
        elif what < 0.75:
            if who in games:
                games[who].now = now
                games[who].show(None, GONE + 1, player="Hero A")
                games[who].show(None, player="Hero A")
                now += GONE + 2
        else:
            if who not in games:
                games[who] = Game(Store(path), now=now)
                games[who].store._db.execute("pragma synchronous = off")
            rows = [row(name, price, left, sold=not left) for name, price, left in stock]
            if chance.random() < 0.15:
                rows = [None] * 3
            value = shop(rows, "Hero A" if own else "Seller D")
            if own:
                value["own_open"] = button
            for _ in range(chance.choice((1, 2, 3, 26))):
                games[who].now = now
                games[who].show(value, 0.5, player="Hero A")
                now += 0.5
    for game in games.values():
        game.now = now
        game.analyzer.close()
    db = sqlite3.connect(path)
    counted = db.execute("select coalesce(sum(items), 0) from sales").fetchone()[0]
    db.close()
    assert counted <= true


@pytest.mark.parametrize("first", ["a", "b"])
def test_a_visit_is_not_compared_with_one_that_began_after_it(tmp_path, first):
    """9 in stock, as one of them saw an hour ago. Then the first looks at 7 for a moment, the other at 5, and the other's record is written before the first one's."""
    path = tmp_path / "market.sqlite"
    path.write_bytes(ready())
    games = {name: Game(Store(path), now=START) for name in "ab"}

    def see(name, left, now):
        games[name].now = now
        look(games[name], [row("Opal", 800, left), row("Garnet", 900, 2)], "missing", 2, seller="Seller D")

    see(first, 9, START)
    close(games[first])
    see("a", 7, START + 4000)
    see("b", 5, START + 4002)
    for name, now in (("b", START + 4003), ("a", START + 4030)):
        games[name].now = now
        close(games[name])
    assert games["a"].store._db.execute("select sum(items) from sales").fetchone() == (4,)
