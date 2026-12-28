"""A shop that is looked at and hovered by chance, with rows that are misread in a picture now and then. All of these are in rust/books/market.jsonl.gz. Every seller here
is invented."""

from __future__ import annotations

import random

import pytest

from test_market_analyzer import row
from test_market_checks import CLEAN, SCROLLED, Play, mouse

SEEDS = (1, 4, 9, 14, 16, 47, 111, 235, 307)  # chosen from 400: each is told apart by the book when a rule in rows.rs or checks.rs of rust/market is left out
KINDS = [("Blue Avenger", price, bundle) for price in (900_000, 1_200_000) for bundle in (1, 1, 2)] + [("Work Gloves", 900_000, 1), ("Opal", 500, 1)]
NOT_ROWS = ({"per_bundle": 0}, {"price": 0}, {"count": -1}, {"per_bundle": -1})  # what no shop shows: such a row counts as not read


def some(chance):
    name, price, bundle = chance.choice(KINDS)
    left = chance.choice((1, 1, 1, 0))
    return row(name, price, left, sold=not left, per_bundle=bundle, category="Equip" if name != "Opal" else "Etc")


@pytest.mark.parametrize("seed", SEEDS)
def test_a_shop_looked_at_and_hovered_by_chance(seed):
    chance, game = random.Random(seed), Play()
    rows = [some(chance) for _ in range(chance.randint(1, 5))]
    for _ in range(chance.randint(6, 14)):
        k, what = chance.randrange(len(rows)), chance.random()
        if what < 0.45:
            stats, slots = chance.choice(((SCROLLED, 0), (CLEAN, 10)))
            game.hover(rows, mouse(k, stats=stats, slots=slots), pictures=chance.choice((1, 2, 2, 3)))
            game.look(rows)
        elif what < 0.6:  # one picture alone
            seen = list(rows)
            one = seen[k]
            seen[k] = chance.choice(({**one, "sold": not one["sold"], "count": int(one["sold"])}, some(chance), {**one, **chance.choice(NOT_ROWS)}, None))
            game.look(seen)
            game.look(rows)
        elif what < 0.67:  # sold in one picture alone, and another piece stands there in the next one
            seen = list(rows)
            seen[k] = {**seen[k], "sold": True, "count": 0}
            rows[k] = some(chance)
            game.look(seen)
            game.look(rows)
        elif what < 0.77:
            rows[k] = {**rows[k], "sold": True, "count": 0}
            game.look(rows)
        elif what < 0.85:
            rows[k] = some(chance)
            game.look(rows)
        elif what < 0.92 and len(rows) > 1:
            del rows[k]
            game.look(rows)
            game.look(rows)
        else:
            game.show(None, chance.choice((1, 30, 700)))
            game.show(None)
            game.look(rows)
    assert all(check.name in ("Blue Avenger", "Work Gloves") for check in (game.analyzer.visits.open.checks if game.analyzer.visits.open else ()))
