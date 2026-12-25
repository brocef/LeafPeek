"""The place of a player shop's thumb is read through a description's box, with the mouse on it, and never wrongly (work item
2026-12-25-player-shops-read-the-scroll-bar-through-an-item-description-that-lies-over-it; "criterion" is its spec's)."""

from __future__ import annotations

import fakes
import numpy as np
import pytest
from shop_bar import BOXES, BROWSER, DIALOG, OWN, TOP, WAYS, bar, piece, place, sent, under

from leafpeek.builtin import shop_bar

PLACES = range(shop_bar.PLACES)
every_way = pytest.mark.parametrize("way", WAYS, ids=["exact", *[f"{system}-{down}{across}" for system, (down, across) in WAYS[1:]]])
COVER = (30, 60, 90)  # a solid window's colour, which neither the track nor the thumb has, plain or through a box


def test_all_places_are_187():
    assert shop_bar.PLACES == 187


@pytest.mark.parametrize("picture", OWN)
def test_the_four_page_shop_s_bars(picture):
    assert place(piece(picture)) == (OWN[picture]["place"] if OWN[picture]["read"] else None)


@pytest.mark.parametrize("picture", BROWSER)
def test_a_browser_s_bars(picture):
    assert place(piece(picture), shared=True) == (BROWSER[picture]["place"] if BROWSER[picture]["read"] else None)


def test_every_place_under_every_box():
    """Criterion 3, in the game's own pixels, each box where it lay."""
    seen = {(at, box): place(under(bar(at), box)) for at in PLACES for box in BOXES}
    assert [(key, found) for key, found in seen.items() if found not in (None, key[0])] == []
    assert sum(found is not None for found in seen.values()) >= 2080  # of 2,244


@every_way
def test_every_place_as_a_browser_sends_it(way):
    """Criterion 3: each place under one of the boxes, another one in each way."""
    boxes, first = list(BOXES), WAYS.index(way)
    seen = {at: place(sent(under(bar(at), boxes[(at + first) % len(boxes)]), way, at), way is not None) for at in PLACES}
    assert [(at, found) for at, found in seen.items() if found not in (None, at)] == []
    assert sum(found is not None for found in seen.values()) >= 170


def of_another_window(at, narrow=False):
    """A bar with the same thumb and arrows, whose track differs in columns 23 and 24, or in 24 alone, as in two windows of the owner's recordings."""
    drawn = bar(at)
    for column, colour in [(24, (158, 123, 91))] if narrow else [(23, (154, 120, 89)), (24, (255, 255, 255))]:
        drawn[TOP:TOP + shop_bar.TRACK, column] = colour
    return drawn


# Where letters of the box have the track's colour just over the columns that differ: the hardest of 300,000 made-up bars
@pytest.mark.parametrize("at, box, where, way, seed, narrow", [
    (58, 254, (5, 5), ("windows", (0, 1)), 1369, False), (147, 102, (-3, 109), ("windows", (1, 1)), 20, True), (92, 157, (-75, 3), None, 579, False),
    (68, 449, (-79, -21), ("windows", (0, 1)), 1006, True), (124, 449, (-79, 32), ("windows", (1, 0)), 794, True), (33, 157, (-79, -57), None, 99, False)])
def test_another_window_s_bar_under_a_box_has_no_place(at, box, where, way, seed, narrow):
    assert place(sent(under(of_another_window(at, narrow), box, *where), way, seed), way is not None) is None
    assert place(sent(under(bar(at), box, *where), way, seed), way is not None) in (at, None)


@pytest.mark.parametrize("off", [-3, 3])
def test_a_box_that_lets_the_bar_through_a_little_otherwise_gives_no_place(off):
    """In the game's own pixels a colour through the box is worked out to within 1.6 (`NEAR_THROUGH`). One that is off by 3 is no such colour."""
    read = 0
    for box in BOXES:
        for at in (0, 62, 93, 124, 186):
            drawn = under(bar(at), box)
            behind = (drawn != bar(at)).any(-1)
            if behind[TOP + at:TOP + at + shop_bar.THUMB, shop_bar.MIDDLE].all() and place(drawn) == at:  # the whole thumb lies under the box
                read += 1
                drawn[behind] = np.clip(drawn[behind].astype(int) + off, 0, 255)
                assert place(drawn) is None, (box, at)
    assert read >= 20


@every_way
def test_the_middle_pages_are_never_taken_for_each_other(way):
    """Criterion 4: 62 and 124 with four pages, 93 with three."""
    for at in (62, 93, 124):
        seen = {place(sent(under(bar(at), box), way), way is not None) for box in BOXES}
        assert at in seen and seen <= {at, None}


@every_way
@pytest.mark.parametrize("look", [0, 1, 2], ids=["as drawn", "held", "under the mouse"])
def test_each_look_reads_in_plain_sight(look, way):
    """Criterion 8."""
    assert [at for at in range(0, 187, 6) if place(sent(bar(at, look), way), way is not None) != at] == []


@every_way
def test_the_hand_on_the_thumb(way):
    hand, where = fakes.hand("pointing")
    seen = [(at, place(sent(fakes.pasted(bar(at), hand, where, TOP + at + 12, 9), way, at), way is not None)) for at in range(0, 187, 6)]
    assert all(found in (None, at) for at, found in seen) and sum(found == at for at, found in seen) >= 28


def without_an_arrow():
    drawn = bar(93)
    drawn[:shop_bar.ARROW] = drawn[-shop_bar.ARROW:] = COVER
    return drawn


def with_a_part_of_an_arrow():
    drawn = without_an_arrow()
    drawn[:8] = bar(93)[:8]  # 91 of its 154 telling pixels
    return drawn


def with_one_grey_arrow():
    drawn = bar(93)
    drawn[-shop_bar.ARROW:] = bar(None, arrows="grey")[-shop_bar.ARROW:]
    return drawn


def with_half_a_grey_arrow():
    drawn = with_one_grey_arrow()
    drawn[-6:] = COVER
    return drawn


def with_an_arrow_of_two_colours():
    drawn = without_an_arrow()
    drawn[:shop_bar.ARROW] = bar(93)[:shop_bar.ARROW]
    drawn[10:13] = bar(None, arrows="grey")[10:13]
    return drawn


def with_two_thumbs():
    drawn = bar(20)
    drawn[TOP + 120:TOP + 145] = bar(120)[TOP + 120:TOP + 145]
    return drawn


def with_little_of_the_thumb():
    """Three rows from its top: 46 pixels that tell it."""
    drawn = bar(93)
    drawn[TOP + 97:TOP + 211] = COVER
    return drawn


def with_a_half_thumb_besides():
    drawn = bar(20)
    drawn[TOP + 120:TOP + 133] = bar(120)[TOP + 120:TOP + 133]
    return drawn


def with_three_rows_of_an_empty_track_across_the_thumb():
    drawn = bar(93)
    drawn[TOP + 104:TOP + 107] = shop_bar._empty()
    return drawn


def with_most_beside_the_thumb_covered():
    drawn = bar(93)
    drawn[TOP + 97:TOP + 118, shop_bar.SIDES] = COVER
    return drawn


def with_the_thumb_covered():
    drawn = bar(93)
    drawn[TOP + 90:TOP + 120] = COVER
    return drawn


@pytest.mark.parametrize("doubtful", [without_an_arrow, with_a_part_of_an_arrow, with_one_grey_arrow, with_half_a_grey_arrow, with_an_arrow_of_two_colours, with_two_thumbs,
                                      with_little_of_the_thumb, with_a_half_thumb_besides, with_three_rows_of_an_empty_track_across_the_thumb, with_most_beside_the_thumb_covered,
                                      with_the_thumb_covered])
def test_what_is_not_certain_is_not_read(doubtful):
    """Criterion 6."""
    for way in WAYS:
        assert place(sent(doubtful(), way), way is not None) is None, way


@every_way
@pytest.mark.parametrize("arrows", ["blue", "grey"])
def test_an_empty_track_says_nothing(arrows, way):
    """Criteria 6 and 7: neither a place nor a short list, whose grey arrow the reader looks for in plain sight."""
    assert {place(sent(under(bar(None, arrows=arrows), box), way), way is not None) for box in BOXES} == {None}


def on_another_track(at, columns):
    """A whole thumb on the track of another window: these columns have the colours of one in the owner's recordings, or another one's."""
    drawn = bar(at)
    for column in columns:
        drawn[TOP:TOP + shop_bar.TRACK, column] = {(23, 24): {23: (154, 120, 89), 24: (255, 255, 255)}}.get(tuple(columns), {}).get(column, (158, 123, 91))
    return drawn


@every_way
@pytest.mark.parametrize("columns", [(24,), (23, 24), *[(column,) for column in shop_bar.SIDES[:-1]]], ids=str)
def test_another_window_s_thumb_is_not_read(columns, way):
    """Criterion 11, in plain sight and then under each box."""
    for at in (27, 93, 148):  # at 148 a letter of one box stands along the first column
        other = on_another_track(at, columns)
        found = [place(sent(seen, way), way is not None) for seen in (other, *[under(other, box) for box in BOXES])]
        assert set(found) == {None}, at


def test_the_game_s_own_window_over_the_bar():
    """The "To sell" window over each place of the thumb: read where enough of it shows, and never wrongly."""
    dialog, alone, found = piece(DIALOG), bar(None, arrows="grey"), {}
    rows = [y for y in range(200) if (np.abs(dialog[y, 5:20].astype(int) - alone[y, 5:20]).max(-1) > 24).mean() > 0.5]
    first, last = min(rows), max(rows) + 1
    assert first < 14 and 140 < last < 160
    for at in PLACES:
        seen = sent(bar(at), WAYS[5], at)
        seen[first:last] = dialog[first:last]
        found[at] = place(seen, shared=True)
    assert [(at, one) for at, one in found.items() if one not in (None, at)] == []
    assert found[20] is None and all(found[at] == at for at in range(last - TOP, 187))


def test_a_bar_cut_off_at_the_picture_s_edge_is_not_read():
    assert place(bar(93)[:-1]) is None and place(bar(93)[:, :-1]) is None
