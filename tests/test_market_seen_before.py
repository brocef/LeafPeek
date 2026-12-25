"""What a visit itself showed before speaks against the check of an earlier one, and what the code review of the later visits found
(work item 2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover, the spec's review round 8). Each shop is played through the
analyzer and a store, as in `test_market_checks`. Every seller and title here is invented."""

from __future__ import annotations

import json

import pytest

from leafpeek.plugins.market_analyzer import later
from leafpeek.plugins.market_analyzer.checks import Checks
from leafpeek.plugins.market_analyzer.later import Shown, seen_then
from test_market_checks import DAY, END, HIDDEN, ME, MIDDLE, NOBODY, TOP, WHOLE, Shop, blue, kept, letters, numbers, on, pointed, visited


def watched(shop, *texts, bar=WHOLE, **given):
    """Each list in three pictures, so that also the own shop's visit goes into its next part."""
    for text in texts:
        for _ in range(3):
            shop.look(letters(text), bar=bar, **given)


def own_shop_hovered(text):
    shop = Shop()
    for hover in ((), (), True):
        shop.come(1, text, hover, stay=True, seller=ME)
    return shop


# What the visit itself showed before (finding 1)

@pytest.mark.parametrize("own", [False, True])
@pytest.mark.parametrize("between, expected", [
    ("ACB", [1, 2, 3]), ("AC", [1, 2, None]), ("ACX", [1, 2, None]), ("ACb", [1, 2, None]), ("", NOBODY * 3),
])
def test_what_the_visit_itself_showed_before_speaks_against_a_check_as_a_visit_in_between_does(between, expected, own):
    """B goes and one alike is put up in its place, all while the shop is open. The day after it does not come back either."""
    shop, seller = Shop(), {"seller": ME} if own else {}
    for hover in ((), (), True):
        shop.come(1, "ACB", hover, stay=True, **seller)
    shop.leave()
    shop.come(2, "ACB", stay=True, **seller)
    watched(shop, between, "ACB", **seller)
    assert shop.see("ACB", **seller) == expected
    shop.leave()
    assert shop.come(3, "ACB", **seller) == expected


def test_a_check_that_only_the_visit_itself_speaks_against_is_stored_as_ended():
    shop = Shop()
    shop.come(1, "ACB", True)
    shop.come(2, "ACB", stay=True)
    watched(shop, "AC", "ACB")
    shop.leave()
    assert shop.rows_of("select price, ended is not null from checks where visit = 2 order by price") == [(65000, 0), (66000, 1), (67000, 0)]


def test_a_row_put_up_while_the_shop_is_open_gets_no_check():
    shop = Shop()
    shop.come(1, "ACB", True)
    shop.now = 2 * DAY
    watched(shop, "AC", "ACB")
    assert shop.see("ACB") == [1, 2, None]


def test_on_the_last_page_of_the_own_shop_a_new_piece_gets_no_check_of_one_that_sold_there():
    shop = own_shop_hovered("ABCDEF GHI")
    shop.leave()
    shop.come(2, "ABCDEF GHI", stay=True, seller=ME)
    watched(shop, "GHi", "GH", "GHI", bar=END, seller=ME)
    assert shop.see("ABCDEF GHI", seller=ME) == [*range(1, 9), None]
    shop.leave()
    assert shop.come(3, "ABCDEF GHI", seller=ME) == [*range(1, 9), None]


def test_what_was_shown_before_the_earlier_visits_were_known_counts_too():
    """The title does not read until B went and one alike was put up."""
    shop = Shop()
    shop.come(1, "ACB", True)
    shop.now = 2 * DAY
    watched(shop, "ACB", "AC", "ACB", title="")
    watched(shop, "ACB")
    assert shop.see("ACB") == [1, 2, None]


def test_a_sale_first_seen_while_the_bar_was_hidden_counts_once_the_bar_is_read():
    shop = Shop()
    shop.come(1, "ACB", True)
    shop.come(2, "ACB", stay=True)
    watched(shop, "ACb", bar=HIDDEN)
    watched(shop, "ACb", "ACB")
    assert shop.see("ACB") == [1, 2, None]


def test_a_page_turned_while_the_bar_was_hidden_ends_no_check_of_an_earlier_visit():
    """The second page looks like the first but for the sold rows, so it is taken for that one until the bar is read again."""
    shop = Shop()
    shop.come(1, "BbBBBB BBBBBb", True)
    shop.come(2, "BbBBBB BBBBBb", stay=True)
    shop.look(letters("BbBBBB"), bar=TOP)
    for bar in (HIDDEN, HIDDEN, END):
        shop.look(letters("BBBBBb"), bar=bar)
    assert shop.see("BbBBBB BBBBBb") == [*range(1, 13)]
    shop.leave()
    assert shop.rows_of("select count(*) from checks where ended is not null") == [(0,)]


def test_once_a_newer_hover_s_check_ended_an_older_one_of_that_slot_does_not_come_back():
    """On day 2 the third row reads other numbers: it is another piece than on day 1. On day 3 that one goes too."""
    shop = Shop()
    shop.come(1, "ACB", True)
    shop.come(2, "ACB", stay=True)
    shop.see("ACB", hover=(3,), read=9)
    shop.leave()
    assert shop.come(3, "ACB", stay=True) == [1, 2, 9]
    watched(shop, "ACX", "ACB")
    assert shop.see("ACB") == [1, 2, None]
    shop.leave()
    assert shop.come(4, "ACB") == [1, 2, None]


def test_a_hover_whose_slot_became_unknown_is_not_replaced_by_the_older_check_of_that_slot():
    """On day 2 N reads other numbers. Then the shop gets a page more, so that N's new check has no slot for the moment."""
    shop = Shop()
    shop.come(1, "ABCDEF|GHIJKL|MN", True)
    shop.come(2, "ABCDEF|GHIJKL|MN", stay=True)
    shop.see("ABCDEF|GHIJKL|MN", hover=(14,), read=20)
    third = ((False, False, 124), "MNOPQR")
    for bar, text in ((TOP, "ABCDEF"), ((False, False, 62), "GHIJKL"), third, (END, "S"), third):
        shop.look(letters(text), bar=bar)
    assert [c.stats for c in shop.holding if c.price == ord("N") * 1000] == [numbers(20)]


def test_a_picture_in_which_no_slot_is_known_is_no_empty_shop():
    """The second page's rows moved up, so for one picture nobody knows how many pages there are, nor what the first one shows."""
    shop = Shop()
    shop.come(1, "ABCDEF|GHIJKL|MN", True)
    shop.come(2, "ABCDEF|GHIJKL|MN", stay=True)
    shop.look(letters("HIJKLM"), bar=MIDDLE)
    assert list(shop.analyzer.visits.open.checks.slots()) == []
    shop.look(letters("ABCDEF"), bar=TOP)
    assert shop.see("ABCDEF ") == [*range(1, 7)]


def test_only_what_the_slots_show_no_more_is_kept_and_each_once():
    """The third page of three is `7?` until the second is seen, which is no change. A bar read a pixel off gives a slot another place, each time again."""
    shop = Shop()
    shop.come(1, "ABCDEF GH", stay=True)
    shop.come(1, "ABCDEF|IJKLMN|GH", stay=True)
    checks = shop.analyzer.visits.open.checks
    assert checks.sights == [] and [slot for slot, *_ in checks.slots()] == [*range(1, 15)]
    for at in (94, 93) * 4:
        shop.look(letters("IJKLMN"), bar=(False, False, at))
    assert len(checks.sights) == 1


# A check without a slot (finding 2)

@pytest.mark.parametrize("slots", [True, False])
@pytest.mark.parametrize("now, expected", [("ABCDEF ", NOBODY * 6), ("ABCDEF GHBIJK", NOBODY * 12)])
def test_a_check_without_a_slot_goes_to_no_row_while_another_page_can_have_its_piece(now, expected, slots):
    """Both pages have a B. The page is turned while the bar is hidden, and the B hovered then is the second page's."""
    shop = Shop()
    shop.now = DAY
    shop.look(letters("ABCDEF"), bar=TOP)
    shop.look(letters("GHBIJK"), bar=HIDDEN)
    shop.hover(letters("GHBIJK"), pointed(2, 10, stats=numbers(9)), bar=HIDDEN)
    shop.leave()
    assert shop.rows_of("select slot from checks") == [(None,)]
    if not slots:  # as an older LeafPeek wrote it: nobody knows which pages it saw
        shop.store._db.execute("delete from slots")
    assert shop.come(2, now) == expected


# A page that was not looked at again (finding 3)

@pytest.mark.parametrize("last, now, expected, stored", [
    ("DEFG", "BBBBBC DEFG", [*NOBODY * 6, 8, 9, 10, 11], range(7, 11)),  # the third B went, and C moved to the first page
    ("CDFG", "BBBBBB CDFG", [*range(1, 9), 10, 11], range(1, 11)),  # E went: nothing on the first page moved
])
def test_a_page_not_looked_at_since_the_rows_of_a_later_one_moved_up_is_not_kept(last, now, expected, stored):
    shop = Shop()
    shop.come(1, "BBBBBB CDEFG", True, stay=True)
    watched(shop, last, bar=END)
    shop.leave()
    assert [slot for slot, in shop.rows_of("select slot from slots order by slot")] == list(stored)
    assert shop.come(2, now) == expected


@pytest.mark.parametrize("first_page_again, stored", [(False, range(7, 13)), (True, range(1, 13))])
def test_when_the_last_page_becomes_another_one_the_pages_before_it_are_kept_only_if_seen_since(first_page_again, stored):
    """Thirteen rows, and one of the first page goes: the last page shows the six before."""
    shop = Shop()
    shop.now = DAY
    for bar, text in ((TOP, "ABBBBB"), (MIDDLE, "CDEFGH"), (END, "I")):
        shop.look(letters(text), bar=bar)
    if first_page_again:
        shop.look(letters("BBBBBC"), bar=TOP)
    watched(shop, "DEFGHI", bar=END)
    shop.leave()
    assert [slot for slot, in shop.rows_of("select slot from slots order by slot")] == list(stored)


def test_a_page_seen_since_a_piece_was_taken_out_there_is_kept_when_the_next_one_shows_it_too():
    """G moved to the first page, so its check has no slot, and in a shop of two pages nobody knows that there is no other G."""
    shop = Shop()
    shop.come(1, "ABCDEF GHIJK", True, stay=True)
    shop.see("ACDEFG HIJK")
    shop.leave()
    assert shop.rows_of("select count(*) from slots") == [(10,)]
    assert shop.come(2, "ACDEFG HIJK") == [1, 3, 4, 5, 6, None, 8, 9, 10, 11]


def test_with_fewer_pages_the_first_one_is_kept_only_once_it_was_seen_again():
    """Of four pages, the bar's place says that three are left: a piece went, perhaps on the first page."""
    checks = Checks()
    for now, (page, count) in enumerate((("top", 4), ("62", 4), ("93", 3)), 1):
        checks.see([blue()] * 6, False, on(page, 6), now, page, count)
    assert [slot for slot, *_ in checks.slots()] == [*range(7, 13)]
    checks.see([blue()] * 6, False, on("top", 6), 4, "top", 3)
    assert [slot for slot, *_ in checks.slots()][:6] == [*range(1, 7)]


@pytest.mark.parametrize("first, then", [
    ((("top", 3), ("93", 3)), ("62", 4)),  # a page more: rows were put up at the end
    ((("top", 4), ("62", 4), ("top", 4)), ("93", 3)),  # a page fewer, and the first one shows by then what went
])
def test_with_a_page_more_or_a_first_page_seen_since_that_one_is_kept(first, then):
    checks, rows = Checks(), {"top": [blue(n) for n in range(1, 7)]}
    for now, (page, count) in enumerate((*first, then), 1):
        checks.see(rows.get(page, [blue(n) for n in range(7, 13)]), False, on(page, 6), now, page, count)
        if now == 1:
            rows["top"] = [blue(n) for n in (1, 3, 4, 5, 6, 7)] if len(first) == 3 else rows["top"]
    assert [slot for slot, *_ in checks.slots()][:6] == [*range(1, 7)]


# A shop seen empty (finding 4)

@pytest.mark.parametrize("between, expected", [("", NOBODY * 3), ("ABC", [1, 2, 3])])
def test_after_a_visit_that_saw_the_shop_empty_every_row_asks(between, expected):
    shop = Shop()
    shop.come(1, "ABC", True)
    shop.now = 2 * DAY
    watched(shop, between)
    shop.leave()
    assert shop.rows_of("select count(*) from visits") == [(2,)]
    assert shop.come(3, "ABC") == expected


# What the finished part of the own shop's visit says (finding 5)

SAID = """select distinct c.visit, c.sold, l.sold from checks c join listings l on l.visit = c.visit and l.name = c.name and l.price = c.price
          where c.price = {} order by c.visit"""


def test_a_sale_covered_in_the_next_picture_is_for_sale_in_the_part_that_ends_as_in_its_listing():
    shop = own_shop_hovered("ABC")
    shop.look(letters("aBC"), seller=ME)
    shop.look(letters(".BC"), seller=ME)
    watched(shop, "aBC", seller=ME)
    shop.leave()
    assert shop.rows_of(SAID.format(65000)) == [(1, 0, 0), (2, 1, 1)]


@pytest.mark.parametrize("hovered_since", [False, True])
def test_a_sale_on_the_last_page_is_for_sale_in_the_part_that_ends_later_as_in_its_listing(hovered_since):
    """The sale on the last page ends no part; the one on the first page does. `hovered_since`: the piece was hovered again once it had sold."""
    shop = own_shop_hovered("ABCDEF GHI")
    watched(shop, "GHi", bar=END, seller=ME)
    if hovered_since:
        shop.hover(letters("GHi"), pointed(2, 10, stats=numbers(12)), bar=END, seller=ME)
    watched(shop, "aBCDEF", bar=TOP, seller=ME)
    watched(shop, "GHi", bar=END, seller=ME)
    shop.leave()
    assert shop.rows_of(SAID.format(73000)) == [(1, 0, 0), (2, 1, 1)]


@pytest.mark.parametrize("taken_over", [False, True])
def test_of_alike_pieces_each_one_s_check_says_whether_it_sold_in_the_part_that_ends(taken_over):
    """Of the three I's the third sold before the part began, and the first sells in it. G sells after that, so what is taken over is worked out again."""
    shop = own_shop_hovered("ABCDEF GIIi")
    if taken_over:
        shop.leave()
        shop.come(2, "ABCDEF GIIi", stay=True, seller=ME)
    part = shop.rows_of("select max(id) from visits")[0][0]
    watched(shop, "GIIi", "GiIi", "giIi", bar=END, seller=ME)
    watched(shop, "aBCDEF", bar=TOP, seller=ME)
    watched(shop, "giIi", bar=END, seller=ME)
    watched(shop, "abCDEF", bar=TOP, seller=ME)
    shop.leave()
    sold = {(visit, stats): sold for visit, stats, sold in shop.rows_of("select visit, stats, sold from checks where price = 73000")}
    assert [[sold[visit, json.dumps(numbers(n))] for n in (8, 9, 10)] for visit in (part, part + 1)] == [[0, 0, 1], [1, 0, 1]]


def test_the_slot_of_another_sold_piece_stays_sold_when_the_part_ends():
    """I sells, and a second hover reads other numbers, which ends the first check. Then I is cleared, and X is put up in its place and sells."""
    shop = own_shop_hovered("ABCDEF GHI")
    watched(shop, "GHi", bar=END, seller=ME)
    shop.hover(letters("GHi"), pointed(2, 10, stats=numbers(12)), bar=END, seller=ME)
    watched(shop, "GH", "GHX", "GHx", bar=END, seller=ME)
    shop.hover(letters("GHx"), pointed(2, 10, stats=numbers(13)), bar=END, seller=ME)
    watched(shop, "aBCDEF", bar=TOP, seller=ME)
    shop.leave()
    said = dict(shop.rows_of("select stats, sold from checks where visit = 1 and price in (73000, 88000)"))
    assert said == {json.dumps(numbers(9)): 1, json.dumps(numbers(12)): 1, json.dumps(numbers(13)): 0}


@pytest.mark.parametrize("since", ["GHI", "GHi"])
def test_a_sold_piece_that_was_cleared_before_the_part_ends_stays_sold_and_names_no_slot(since):
    """I sells and is cleared, and one alike is put up in its place, which was never hovered and can sell too. No later part sees the first one sell."""
    shop = own_shop_hovered("ABCDEF GHI")
    watched(shop, "GHi", "GH", "GHI", since, bar=END, seller=ME)
    watched(shop, "aBCDEF", bar=TOP, seller=ME)
    shop.leave()
    assert shop.rows_of("select visit, sold from checks where price = 73000 order by visit") == [(1, 1), (2, 1)]
    assert shop.rows_of("select read from slots where price = 73000 and visit = 1") == [(None,)]
    assert shop.come(2, "aBCDEF " + since, seller=ME) == [*range(1, 9), None]


def test_a_check_taken_over_that_sold_on_the_last_page_is_for_sale_in_the_part_that_ends_later():
    """What is taken over is worked out again when H sells too, and I's check stays one that was for sale when the part began."""
    shop = own_shop_hovered("ABCDEF GHI")
    shop.leave()
    shop.come(2, "ABCDEF GHI", stay=True, seller=ME)
    watched(shop, "GHI", "GHi", "Ghi", bar=END, seller=ME)
    watched(shop, "aBCDEF", bar=TOP, seller=ME)
    watched(shop, "Ghi", bar=END, seller=ME)
    shop.leave()
    assert shop.rows_of(SAID.format(73000)) == [(1, 0, 0), (2, 0, 0), (3, 1, 1)]


def test_a_piece_that_the_part_lists_only_as_sold_has_a_check_that_says_sold():
    """The last page was seen for sale in one picture only, and the own shop lists what two pictures in a row showed."""
    shop = own_shop_hovered("ABCDEF GHI")
    shop.leave()
    shop.come(2, "ABCDEF GHI", stay=True, seller=ME)
    watched(shop, "GHi", bar=END, seller=ME)
    watched(shop, "aBCDEF", bar=TOP, seller=ME)
    shop.leave()
    assert shop.rows_of(SAID.format(73000))[1] == (2, 1, 1)


# Rules that no test noticed (finding 7)

def test_a_check_that_ended_in_this_part_of_the_visit_does_not_come_back_from_the_part_before():
    """A sells, which begins the second part. There H shows another price for a moment."""
    shop = own_shop_hovered("ABCDEF GHI")
    watched(shop, "aBCDEF", bar=TOP, seller=ME)
    watched(shop, "GHI", "GXI", "GHI", bar=END, seller=ME)
    assert shop.see("aBCDEF GHI", seller=ME) == [*range(1, 8), None, 9]
    shop.leave()
    assert shop.rows_of("select count(*) from checks where visit = 2 and price = 72000") == [(1,)]  # the one that ended, not taken over and ended again


def test_a_map_that_reads_otherwise_asks_for_the_earlier_visits_again():
    shop = Shop()
    shop.come(1, "ABC", True)
    assert shop.come(2, "ABC", stay=True) == [1, 2, 3]
    for place, expected in (("Free Market <2>", NOBODY * 3), (Shop.place, [1, 2, 3])):
        shop.place = place
        watched(shop, "ABC")
        assert shop.see("ABC") == expected


def test_nothing_is_worked_out_again_while_nothing_changes(monkeypatch):
    asked, real = [], later.taken_over
    monkeypatch.setattr(later, "taken_over", lambda *given: asked.append(1) or real(*given))
    shop = Shop()
    shop.come(1, "ABC", True)
    shop.come(2, "ABC", stay=True)
    asked.clear()
    watched(shop, "ABC")
    assert asked == []
    watched(shop, "ABc")
    assert len(asked) == 1
    watched(shop, "ABC")  # C is another piece now, which ends its check
    assert len(asked) == 2 and shop.see("ABC") == [1, 2, None]


def test_a_visit_in_which_no_slot_was_read_speaks_by_its_listings_with_their_rows_added_up():
    """Its bar was read only over a covered list. With one B for sale and one sold nobody can say which of them was hovered."""
    def seen(*rows):
        found, = kept(visited(1, ("top", [None] * 3, ()), (None, list(rows), (0,)))).earlier(visited(2))
        assert set(found.slots.values()) == {Shown(None)}
        return dict(found.listings)

    assert seen(blue(), blue(sold=True)) == {(blue().name, 5, 1): 2}
    assert seen(blue()) == {(blue().name, 5, 1): 1}


# What an earlier visit had of a piece whose row has not read in this one, which is only told (work item
# 2026-12-25-market-analyzer-hovering-a-shop-s-piece-that-was-checked-before-says-so-on-the-overlay-and-the-page-and-asks, section 2a of its spec)

def then(shop, text, slot, day=None):
    """What `seen_then` finds of a slot of the last page of `text`, which shows `.` there, and that it changes nothing."""
    if day is not None:
        shop.come(day, text, stay=True)
    checks = shop.analyzer.visits.open.checks

    def all_of_it():
        return list(checks), dict(checks.over), list(checks.sights), list(checks.spots())

    before = all_of_it()
    found = seen_then(checks, slot, lambda check: True)
    assert all_of_it() == before and seen_then(checks, slot, lambda check: False) is None
    return found and found.stats[0][2]


def test_an_unread_row_has_the_check_of_the_row_last_seen_there():
    for text, slot, expected in (("ABCDEF GH", None, None), ("ABCDEF G.", ("bottom", 1), 8), ("ABCDEF ..", ("bottom", 1), 8), ("ABCDEF .H", ("bottom", 0), 7), (" ..", ("bottom", 0), 7)):
        shop = Shop()
        shop.come(1, "ABCDEF GH", True)
        assert then(shop, text, slot or ("bottom", 0), 2) == expected


@pytest.mark.parametrize("between, expected", [
    ("ABCDEF GH", 8), ("ABCDEF G.", 8),  # it only looked
    ("ABCDEF GX", None), ("ABCDEF Gh", None), ("ABCDEF G", None), ("UVWXYZ QR", None), ("UVWXYZ HQ", None),  # another piece, sold, taken out, a shop set up anew
    ("ABCDEF GHI", None),  # H or I went since: what an older visit had there does not decide it
])
def test_a_visit_in_between_can_only_speak_against_it(between, expected):
    shop = Shop()
    shop.come(1, "ABCDEF GH", True)
    shop.come(2, between)
    assert then(shop, "ABCDEF G.", ("bottom", 1), 3) == expected


def test_a_visit_that_leaves_open_which_of_two_stands_there_is_not_decided_by_an_older_one():
    shop = Shop()
    shop.come(1, "ABCDEF GHJ", True)
    shop.come(2, "ABCDEF GHIJ")
    assert then(shop, "ABCDEF G.J", ("bottom", 1), 3) is None  # H or I went


def test_a_newer_hover_there_is_the_one_that_counts():
    shop = Shop()
    shop.come(1, "ABCDEF GH", True)
    shop.come(2, "ABCDEF GH", stay=True)
    shop.see("ABCDEF GH", hover=(8,), read=9)
    shop.leave()
    assert then(shop, "ABCDEF G.", ("bottom", 1), 3) == 9


def test_a_piece_that_moved_up_with_its_page_is_found_and_one_of_two_is_not():
    for text, slot, expected in (("BCDEFG HI.K", 2, 10), ("BCDEFG H.JK", 1, 9), ("ABCDEF G.J", 1, None), ("ABCDEF GH.", 2, None)):  # in the last two, nobody knows which row went
        shop = Shop()
        shop.come(1, "ABCDEF GHIJ" + "K" * ("K" in text), True)
        assert then(shop, text, ("bottom", slot), 2) == expected


def test_what_this_visit_showed_before_and_a_check_that_ended_speak_against_it():
    """B goes and one alike is put up in its place, which has not read yet."""
    for shown, expected in (((), 3), (("ACB", "AC"), None)):
        shop = Shop()
        shop.come(1, "ACB", True)
        shop.now = 2 * DAY
        watched(shop, *shown)
        assert then(shop, "AC.", ("top", 2), 2) == expected
    shop = Shop()
    shop.come(1, "ACB", True)
    shop.now = 2 * DAY
    watched(shop, "ACB", "AC", "ACB")
    shop.leave()
    assert shop.rows_of("select count(*) from checks where ended is not null") == [(1,)]
    assert then(shop, "AC.", ("top", 2), 3) is None
