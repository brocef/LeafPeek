"""How many pages a shop has can be known too low: the scroll bar's place 93 is page 2 of 3, and page 3 of 5 too. A check made there may not go to a piece in
another slot. Work item 2026-12-25-market-analyzer-a-check-made-on-the-middle-page-of-a-five-page-shop-is-not-given-to-another-slot."""

from __future__ import annotations

import sqlite3

import pytest

from leafpeek.plugins.market_analyzer.checks import Checks
from leafpeek.plugins.market_analyzer.later import Earlier, Shown, taken_over
from leafpeek.plugins.market_analyzer.store import Store
from test_market_checks import DAY, Shop, blue, check, letters, numbers, on, pointed
from test_market_later import slots

FIVE = ["ABCDEF", "GZHIJK", "LZMNOP", "QRSTUV", "WXY"]  # the second rows of pages 2 and 3 are alike


def turn(shop, page, hover=None, pages=FIVE):
    """Looks at one page of the shop, from 1, and gives what each row's check read, None for a row that asks. `hover`: the row to hover there, from 1, which reads
    its true slot as its numbers."""
    last = len(pages) - 1
    bar, rows = (page == 1, page == last + 1, round(186 * (page - 1) / last)), letters(pages[page - 1])
    shop.look(rows, bar=bar)
    if hover:
        shop.hover(rows, pointed(hover - 1, 10, stats=numbers(6 * (page - 1) + hover)), bar=bar)
    shop.look(rows, bar=bar)
    held = [shop.analyzer.visits.open.checks.held(shop.analyzer.visits.open.checks._rows[spot][0], spot) for spot in map(shop.analyzer.slots.spot, range(len(rows)))]
    return [one and one.stats[0][2] for one in held]


def hovered(*hovers, pages=FIVE):
    """A shop whose first visit saw these pages, each with the row hovered there."""
    shop = Shop()
    shop.now = DAY
    for page, row in hovers:
        turn(shop, page, row, pages)
    shop.leave()
    shop.now = 2 * DAY
    return shop


def test_a_check_of_page_3_of_5_that_was_taken_for_page_2_of_3_goes_to_no_piece_of_page_2():
    shop = hovered((1, 1), (3, 2))
    assert shop.rows_of("select slot from checks order by slot") == [(1,), (8,)] and shop.rows_of("select pages from visits") == [(3,)]
    assert turn(shop, 1)[0] == 1
    assert turn(shop, 2) == [None] * 6 and turn(shop, 3) == [None] * 6


def test_the_same_the_other_way_round():
    """The first visit knew that there are five pages, and the second takes page 3 for page 2."""
    shop = hovered((1, 1), (2, 2))
    assert turn(shop, 1)[0] == 1 and turn(shop, 3) == [None] * 6


@pytest.mark.parametrize("seen", [(1, 3), (1, 3, 5), (1, 2, 3)])
def test_two_visits_that_count_alike_keep_the_check(seen):
    shop = hovered(*((page, 2 if page == 3 else None) for page in seen))
    assert [turn(shop, page) for page in seen][seen.index(3)] == [None, 14, None, None, None, None]


def test_a_list_that_became_a_page_longer_asks_again_past_the_first_page():
    """From three pages to four. Nothing in the bar says that it is not a shop of seven, of which each visit saw another page."""
    three = ["ABCDEF", "GHIJKL", "MNOPQR"]
    shop, four = hovered((1, 1), (2, 2), (3, 2), pages=three), [*three, "S"]
    assert [turn(shop, page, None, four) for page in (1, 2, 3)] == [[1, *[None] * 5], [None] * 6, [None] * 6]


def test_a_visit_in_between_that_counts_fewer_pages_speaks_against_the_checks_past_the_first_page():
    """Nobody can say which rows it saw."""
    shop = hovered((1, 1), (2, 2))
    turn(shop, 1), turn(shop, 3)
    shop.leave()
    shop.now = 3 * DAY
    assert turn(shop, 1)[0] == 1 and turn(shop, 2) == [None] * 6


def test_a_check_keeps_its_place_when_another_page_shows_that_there_are_more():
    shop = Shop()
    shop.now = DAY
    turn(shop, 1)
    assert turn(shop, 3, 2)[1] == 14
    assert turn(shop, 2) == [None] * 6 and turn(shop, 3)[1] == 14
    shop.leave()
    assert shop.rows_of("select slot, ended from checks") == [(14, None)] and shop.rows_of("select pages from visits") == [(5,)]
    assert [slot for slot, in shop.rows_of("select slot from slots order by slot")] == [*range(1, 19)]


def test_what_the_visit_itself_showed_under_a_lower_number_of_pages_still_speaks_against_a_check():
    """The second row of page 3 goes and one alike is put up in its place, before page 2 shows that there are five pages."""
    pages, other = (["ABCDEF", "GZHIJK", third, "QRSTUV", "WXY"] for third in ("GZHMNO", "GLHMNO"))
    shop = hovered((1, 1), (2, None), (3, 2), pages=pages)
    assert turn(shop, 1, None, pages)[0] == 1
    for shown in (pages, other, pages):
        turn(shop, 3, None, shown)
    assert turn(shop, 2, None, pages) == [None] * 6 and turn(shop, 3, None, pages) == [None] * 6


def test_fewer_pages_than_thought_leave_no_check_at_its_place():
    checks = Checks()
    checks.see([blue()], False, on("93", 1), 1.0, "93", 5)
    checks.add(check(blue(), spot=("93", 0)))
    checks.see([blue()], False, on("93", 1), 2.0, "93", 3)
    assert [held.spot for held in checks] == [None]


def test_a_shop_that_really_has_another_number_of_pages_now_keeps_no_place():
    """From three pages to four: the bar's place 93 is no page any more."""
    shop, three = Shop(), ["ABCDEF", "GHIJKL", "MNOPQR"]
    shop.now = DAY
    for page, row in ((1, 1), (2, 2), (3, 2)):
        turn(shop, page, row, three)
    turn(shop, 2, None, [*three, "S"])
    assert [held.spot for held in shop.holding] == [("top", 0), None, None]


# What the review of the first build found (review round 1)

def paged(rows):
    return [rows[at:at + 6] for at in range(0, len(rows), 6)]


OTHER_ROWS = "BCDFGHIJLMNOPQRSTUVWXYZ"


@pytest.mark.parametrize("rows, gone, hovers, seen", [
    ("ABCDEKK" + OTHER_ROWS[4:16], 6, [(1, 6), (2, 1)], (1, 2, 3)),  # four pages, then three: slot 7 is slot 6 now
    ("K" * 7 + OTHER_ROWS[:12], 1, [*((1, row) for row in range(1, 7)), (2, 1)], (1, 2, 3)),
    ("ABCDEKK" + OTHER_ROWS[4:22], 6, [(1, 6), (2, 1)], (1, 3)),  # five pages, of which the second visit sees two and counts three
])
def test_a_row_that_moved_up_onto_the_first_page_does_not_get_the_check_of_the_one_before_it(rows, gone, hovers, seen):
    before, now = paged(rows), paged(rows[:gone - 1] + rows[gone:])
    shop = hovered(*((page, None) for page in range(1, len(before) + 1)), *hovers, pages=before)
    for page in seen:
        turn(shop, page, None, now)
    assert turn(shop, 1, None, now) == [None] * 6


def test_where_the_pages_under_wrong_numbers_say_nothing_only_a_row_without_an_alike_one_keeps_its_check():
    pages = ["ABCDEF", "GHIJKL", "MNOPQA", "STUVWX", "YZ"]
    shop = hovered((1, 1), (1, 2), *((page, None) for page in (2, 3, 4, 5)), pages=pages)
    turn(shop, 1, None, pages), turn(shop, 3, None, pages)
    assert turn(shop, 1, None, pages) == [None, 2, None, None, None, None]


GREW = ["ABCDEF", "KKKKKK", "KKKKKK", "LMNOPQ", "WX"]  # from ABCDEF KKKKKK LMN: place 93 was page 2 and is page 3


@pytest.mark.parametrize("seen", [(2,), (1, 3, 2)])
@pytest.mark.parametrize("away", ["closed", "one picture without it", "a shop without a name", "another shop", "no picture"])
def test_a_shop_that_was_out_of_sight_keeps_no_check_at_its_place_when_it_has_more_pages_after(away, seen):
    shop, three = Shop(), ["ABCDEF", "KKKKKK", "LMN"]
    shop.now = DAY
    for page, row in ((1, None), (2, 2), (3, None)):
        turn(shop, page, row, three)
    visit = shop.analyzer.visits.open
    if away == "closed":
        shop.show(None, 1), shop.show(None, 30), shop.show(None)
    elif away == "one picture without it":
        shop.show(None)
    elif away == "a shop without a name":
        shop.look(letters("ABCDEF"), bar=(True, False, 0), seller=None, title="Other wares")
    elif away == "another shop":
        shop.look(letters("AB"), seller="Seller F")
    else:
        shop.now += 30
    for page in seen:
        turn(shop, page, None, GREW)
    assert shop.analyzer.visits.open is visit
    assert turn(shop, 2, None, GREW) == turn(shop, 3, None, GREW) == [None] * 6


def test_once_its_places_were_given_up_a_shop_that_was_out_of_sight_keeps_new_ones_again():
    checks = Checks()

    def see(place, pages, followed=True):
        checks.see([blue()], False, on(place, 1), float(pages), place, pages, followed=followed)
        checks.add(check(blue(), read=float(pages), spot=(place, 0)))

    see("93", 3)
    see("62", 4, followed=False)
    checks.see([blue()], False, on("31", 1), 9.0, "31", 7)
    assert [held.spot for held in checks if held.ended is None and held.spot] == [("62", 0)]


def test_what_the_visit_showed_under_a_lower_number_of_pages_speaks_of_its_places_and_not_of_its_old_numbers():
    """The last row of page 1 changes while the count is three. The rows of the other pages did not, so their checks stay."""
    pages = ["ABCDEF", "GHIJKL", "MNOPQR", "STUVWX", "YZ"]
    other = ["ABCDEZ", *pages[1:]]
    shop = hovered(*((page, 1) for page in (1, 2, 3, 4)), (5, None), pages=pages)
    for page, shown in ((1, pages), (3, pages), (1, other)):
        turn(shop, page, None, shown)
    assert [turn(shop, page, None, other)[0] for page in (2, 3, 4)] == [7, 13, 19]
    assert not any(held.ended for held in shop.checks)


def test_what_it_showed_of_another_list_keeps_its_old_numbers():
    checks = Checks()
    old = {("93", 0): Shown(None)}, Earlier({7: Shown(None)}, pages=3, gives=False)
    checks.see([blue()], False, on("93", 1), 1.0, "93", 3)
    checks.sights.append(old)
    checks.see([blue()], False, on("62", 1), 2.0, "62", 4)  # the list has another length
    checks.see([blue()], False, on("93", 1), 3.0, "93", 3)
    early = {("bottom", 0): Shown(None)}, Earlier({7: Shown(None, False)}, gives=False)  # from before the number of pages was known
    checks.sights += [old, early]
    checks.see([blue()], False, on("46", 1), 4.0, "46", 5)
    assert checks.sights == [old, old, early]


def test_a_first_page_not_seen_in_a_visit_that_counted_otherwise_asks():
    shop = hovered((3, 2))
    assert turn(shop, 1) == [None] * 6 and turn(shop, 2) == [None] * 6


def test_a_visit_stored_without_its_number_of_pages_gives_only_the_checks_of_the_first_page():
    """An older LeafPeek wrote it, so its numbers past the first page can be too low."""
    shop = hovered((1, 1), (2, 2))
    shop.store._db.execute("update visits set pages = null")
    assert turn(shop, 1)[0] == 1 and turn(shop, 2) == [None] * 6


def test_nor_does_it_while_only_the_first_and_the_last_page_were_seen_now():
    pages = ["ABCDEF", "GHIJKL", "WXYZGH", "QRSTUV", "WXYZGH"]
    shop = hovered((1, 1), (3, 1), pages=pages)
    shop.store._db.execute("update visits set pages = null")
    assert turn(shop, 1, None, pages)[0] == 1 and turn(shop, 5, None, pages) == [None] * 6


def test_two_visits_that_showed_the_same_under_other_numbers_of_pages_are_not_the_same():
    """The newest counted as the shop does now and says nothing against the check. The one before it did not, so nobody knows what stood in that slot."""
    rows = "ABCDEFGHIJKL"
    seen, checked = slots(rows), slots(rows, (8,))
    for middle, found in ((5, [8]), (3, [])):
        assert list(taken_over([Earlier(seen, pages=5), Earlier(seen, pages=middle), Earlier(checked, pages=5)], seen, None, frozenset(), 5)) == found


def test_an_older_database_gets_the_column_and_an_older_leafpeek_can_write_into_a_new_one(tmp_path):
    path = tmp_path / "market.sqlite3"
    Store(path).close()
    db = sqlite3.connect(path)
    db.execute("alter table visits drop column pages")
    db.close()
    store = Store(path)
    # as an older one writes: it names the columns it knows
    store._db.execute("insert into visits (seller, server, channel, map, title, started, seen, finished, own) values ('Seller E', null, 1, null, 'Wares', 1, 1, 1, 0)")
    assert store._db.execute("select pages from visits").fetchall() == [(None,)]
    store.close()
