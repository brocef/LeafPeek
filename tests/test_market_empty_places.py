"""A description over the empty places below a short list makes them look like rows that do not read. That is no longer list, and no check may end for it.
Seen by the owner on 26 December 2026, in a shop with 11 rows and in one with 4: each hover was read, and forgotten as soon as the mouse left. Every seller
and title here is invented."""

from __future__ import annotations

import pytest

from leafpeek.helpers.shop_slots import ShopSlots
from test_market_checks import OTHERS, SCROLLED, WHOLE, Play, avenger, mouse
from test_shop_slots import rows, shown

LAST = (False, True, 186)  # the scroll bar at the end of a longer list


def held(play, spot):
    return [(check.spot, check.ended) for check in play.checks if check.spot == spot and check.ended is None]


@pytest.mark.parametrize("bar, page", [(WHOLE, "top"), (LAST, "bottom")], ids=["a list in sight whole", "a last page"])
@pytest.mark.parametrize("many", [1, 3, 4])
@pytest.mark.parametrize("first", ["bare", "under the mouse"])
def test_a_check_stays_when_the_mouse_leaves(first, many, bar, page):
    """Where the description hides the empty places so far that they cannot be told from rows. A page first seen so can have lost a row that nobody read, so
    there the first hover is asked for once more, and only once."""
    play, there = Play(), [avenger(), *OTHERS[:many]]
    under = [*there, *[None] * (6 - len(there))]
    play.look(there if first == "bare" else under, bar=bar)
    if first != "bare":
        play.look(there, bar=bar)
    for _ in range(3):
        play.look(under, mouse(0), bar=bar)
    assert held(play, (page, 0))
    for _ in range(3):
        play.look(there, bar=bar)
    assert held(play, (page, 0)), [(c.spot, c.ended) for c in play.checks]
    play.look(under, mouse(0), bar=bar)
    play.look(there, bar=bar)
    assert len(held(play, (page, 0))) == 1


def test_covered_empty_places_are_no_longer_list():
    slots = ShopSlots()
    shown(slots, rows(7, 11), LAST)
    number = slots.number
    shown(slots, [*rows(7, 11), None], LAST)
    assert slots.number == number and slots.length == 5
    shown(slots, rows(7, 11), LAST)
    assert slots.number == number
    shown(slots, rows(7, 12), LAST)  # one that reads is there: the list is another
    assert slots.number != number and slots.length == 6


def test_a_page_first_seen_under_a_description_can_be_shorter():
    slots = ShopSlots()
    shown(slots, [*rows(7, 10), None, None], LAST)
    number = slots.number
    assert slots.length == 6
    shown(slots, [*rows(7, 10), None], LAST)
    shown(slots, rows(7, 10), LAST)
    assert slots.number == number and slots.length == 4
    shown(slots, rows(7, 9), LAST)  # a row that was read is gone
    assert slots.number != number


def test_a_row_that_was_read_and_is_gone_still_ends_its_check():
    play = Play()
    there = [*OTHERS[:3], avenger()]
    play.look(there)
    for _ in range(3):
        play.look([*there, None, None], mouse(3))
    assert held(play, ("top", 3))
    play.look(there[:3])
    play.look(there[:3])
    assert not held(play, ("top", 3))
