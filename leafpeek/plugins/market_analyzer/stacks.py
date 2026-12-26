"""What is sold as a whole stack: throwing stars. A row can say "700 for 644,444", but nobody can buy one star of it, so its price is the price of the
stack, however many stars it holds (the owner, 2026-12-25). Everything that works out a price for one, or counts what is in stock or was sold, asks here.
Work item: 2026-12-25-market-analyzer-a-stack-of-throwing-stars-counts-as-one-item-in-prices-however-many-stars-it-holds."""

from __future__ import annotations

FIRST, LAST = 2_070_000, 2_079_999  # the game's numbers for them, and for what is thrown like them: knives, snowballs, tops and icicles


def whole_stack(item: int | None) -> bool:
    """Whether an item is only sold as a whole stack. Not known of a row whose item has no number: it counts as any other."""
    # Asked for every row read from the records, where a damaged one can hold a text. `in` a range would compare what is no number with each number in it
    return isinstance(item, int) and FIRST <= item <= LAST


def priced_as(item: int | None, per_bundle: int) -> int:
    """How many a row's price is divided by, for the price of one: its bundle, or 1 where the whole stack is the one."""
    return 1 if whole_stack(item) else per_bundle
