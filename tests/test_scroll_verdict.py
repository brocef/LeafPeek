"""The verdict on a scrolled item's price, without pictures (the scrolled-item price item: spec decisions 1, 4, 6 and 7;
criteria 3, 5, 6 and 7, and the two-point check of criterion 8). Prices are invented, as the request's own figures."""

from __future__ import annotations

import pytest

from leafpeek.plugins.market_analyzer import verdict as v
from leafpeek.plugins.market_analyzer.prices import MarketValue
from leafpeek.plugins.market_analyzer.scrolling import Cost, Unreachable
from leafpeek.tables import equipment, items

PRICES = {"Overall Armor LUK Scroll: Greater": 49_000, "Overall Armor LUK Scroll: Intermediate": 675_700, "Overall Armor LUK Scroll: Lesser": 70_000,
          "Overall Armor DEX Scroll: Greater": 27_000, "Overall Armor DEX Scroll: Intermediate": 420_000, "Overall Armor DEX Scroll: Lesser": 65_000}
# The Blue Avenger (F) (+6) of the request, as its description gives it: DEX 9 (6 + 3), LUK 10 (0 + 10), MaxMP 5, Weapon Def. 83
AVENGER = [("DEX", 9, 3), ("LUK", 10, 10), ("MaxMP", 5, 0), ("Weapon Def.", 83, 0)]


def priced(prices=PRICES, clean=12_000):
    return (lambda name: MarketValue(prices[name], "sold") if name in prices else None,
            lambda name: MarketValue(clean, "lowest quarter of 5 shops") if clean is not None else None)


def avenger(asking=3_999_999, stats=AVENGER, prices=PRICES, clean=12_000, improved=6, enhancements=0, gender="F"):
    scroll_price, clean_price = priced(prices, clean)
    return v.judge("Blue Avenger", gender, "Outfit", improved, stats, enhancements, asking, scroll_price, clean_price, -10, 10)


def test_scrolled_amounts_for_the_figure_and_the_range():
    assert v.scrolled(3, 6, True) == (3, 2, 4)
    assert v.scrolled(10, 0, True) == (10, 10, 10)
    assert v.scrolled(-1, 6, True) == (0, 0, 0)
    assert v.scrolled(1, 5, False) == (0, 0, 0)
    assert v.scrolled(3, 5, False) is None
    assert [v.variation(s) for s in (0, 2, 10, 11, 50, 83)] == [0, 1, 1, 2, 5, 5]


def test_the_blue_avenger_s_verdict():
    found = avenger()
    assert isinstance(found, v.Priced)
    assert abs(found.figure.expected - 2_162_633) <= 1 and found.figure.first == "Overall Armor LUK Scroll: Greater"
    assert found.wanted == (("DEX", 3), ("LUK", 10)) and found.ends == ((2, 10), (4, 10))
    assert abs(found.lucky.expected - 1_230_000) <= 1 and abs(found.unlucky.expected - 3_572_119) <= 1
    assert (found.percent, found.judgement, found.chaos_left_out) == (85, "more", True)
    assert v.lines(found, 37) == ["Cost to make: 2.16M (clean 12k)", "Asking 4.00M: 85% more than making", "one: a bad deal"]
    assert v.lines(found, 60) == ["Cost to make: 2.16M (clean 12k)", "Asking 4.00M: 85% more than making one: a bad deal"]
    assert v.sentence("Blue Avenger", 6, found) == (
        "Blue Avenger (+6), DEX +3, LUK +10: costs 2.16M to make from a clean one of standard stats (clean 12k); asking 4.00M, "
        "85% more than making one: a bad deal. From a lucky to an unlucky clean one, if clean stats vary as assumed: 1.23M to "
        "3.57M. (Chaos scrolls not counted: no price seen)")
    assert all("1.23M" not in line for line in v.lines(found, 37))  # the range is on the panel only


def test_asking_prices_below_and_near_the_cost():
    below = avenger(1_900_000)
    assert below.judgement == "less" and v.lines(below, 60)[1] == "Asking 1.90M: 12% less than making one"
    text = " ".join(v.lines(below, 37)) + v.sentence("Blue Avenger", 6, below)
    assert "good deal" not in text
    near = avenger(2_300_000)
    assert near.judgement == "about" and v.lines(near, 60)[1] == "Asking 2.30M: about the cost to make"


def test_a_missing_price_gives_no_figure_and_names_it():
    prices = {k: p for k, p in PRICES.items() if k != "Overall Armor DEX Scroll: Lesser"}
    found = avenger(prices=prices)
    assert found == v.Missing(("Overall Armor DEX Scroll: Lesser",), found.used)
    assert v.lines(found, 37) == ["Cost to make: no price seen yet for 1", "item"] or v.lines(found, 40) == ["Cost to make: no price seen yet for 1 item"]
    assert v.sentence("Blue Avenger", 6, found) == "Blue Avenger (+6): no price seen yet for Overall Armor DEX Scroll: Lesser."
    none = avenger(prices={}, clean=None)
    assert len(none.names) == 7 and "Blue Avenger" in none.names
    assert v.lines(none, 60) == ["Cost to make: no price seen yet for 7 items"]
    assert v.sentence("Blue Avenger", 6, none).endswith(" and 4 more.")


def test_an_unpriced_chaos_scroll_is_left_out_and_said_so():
    without = avenger()
    chaos = dict(PRICES, **{"Overall Armor DEX Scroll: Chaos": 1_000_000_000, "Overall Armor LUK Scroll: Chaos": 1_000_000_000})
    counted = avenger(prices=chaos)  # priced so dear that it is never chosen: the same figure, and nothing left out
    assert abs(without.figure.expected - counted.figure.expected) < 1e-6 and without.chaos_left_out and not counted.chaos_left_out
    cheap = avenger(prices=dict(PRICES, **{"Overall Armor LUK Scroll: Chaos": 10_000}))
    assert cheap.figure.expected < without.figure.expected  # a choice added can only lower the cost


def test_a_stat_that_does_not_match_the_table_gives_no_verdict():
    found = avenger(stats=[("DEX", 10, 3), *AVENGER[1:]])
    assert found == v.Unmatched(v.NO_MATCH) and v.lines(found, 37) == []
    assert v.sentence("Blue Avenger", 6, found) == "Can't price Blue Avenger: its stats don't match the item table"


def test_blue_moon_needs_its_type():
    scroll_price, clean_price = priced()
    found = v.judge("Blue Moon", None, None, 2, [("Magic Def.", 36, 3)], 3, 1_000_000, scroll_price, clean_price, -10, 10)
    assert found == v.Unmatched(v.SEVERAL)
    assert v.sentence("Blue Moon", 2, found) == "Can't price Blue Moon: several items have this name"
    earring = v.judge("Blue Moon", None, "Earrings", 2, [("Magic Def.", 33, 0), ("Evasion", 7, 4)], 3, 1_000_000, scroll_price, clean_price, -10, 10)
    assert earring == v.CannotMake(v.SHARED_NAME)  # its type says which item it is, but not which the shops' listings are


# The shared-name item (2026-12-14-market-analyzer-the-clean-price-mixes-listings-of-different-items-that-share-one-name)

IDS: dict[str, set[int]] = {}  # every name's game IDs, over all categories
for _item in items.table():
    IDS.setdefault(_item.name, set()).update(_item.ids)
SHARED = sorted(name for name, ids in IDS.items() if len(ids) > 1 and equipment.of(name))


def scrolled_one(record, asked=None):
    """The verdict on this piece of equipment with one scroll's stat added and every price known; `asked` gets each name looked up."""
    def price(name):
        if asked is not None:
            asked.append(name)
        return MarketValue(50_000, "listed by 3 shops")

    scroll = next(s for s in equipment.scrolls_for(record.kind) if s.destroy == 0)
    stats = [(stat, record.stats.get(stat, 0) + scroll.adds.get(stat, 0), scroll.adds.get(stat, 0)) for stat in {**record.stats, **scroll.adds}]
    return v.judge(record.name, record.gender, None, 1, stats, record.slots - 1, 2_000_000, price, price, -10, 10, record=record)


def test_the_shared_names_are_of_each_kind():
    """Criterion 2: two different items, a male and a female version, a Cash Shop item beside it, and an item of another category."""
    assert len(SHARED) == 18
    assert {"Blue Moon", "Dark Shadow", "Red Cloth Vest", "Lollipop", "Black Cat Gloves", "Hero's Gladius"} <= set(SHARED)


@pytest.mark.parametrize("name", SHARED)
def test_equipment_whose_name_several_items_share_gets_no_figure(name):
    """Criteria 1, 2 and 8: a shop row does not say which of the items it is, so no price is even looked up."""
    for record in equipment.of(name):
        asked = []
        assert scrolled_one(record, asked) == v.CannotMake(v.SHARED_NAME)
        assert asked == []


def test_no_cost_is_worked_out_for_a_shared_name(monkeypatch):
    def never(*_):
        raise AssertionError("a cost was worked out")

    monkeypatch.setattr(v.scrolling, "cost", never)
    monkeypatch.setattr(v.scrolling, "reachable", never)
    assert scrolled_one(equipment.by_id(1032011)) == v.CannotMake(v.SHARED_NAME)


def test_a_shared_name_is_said_in_words():
    found = scrolled_one(equipment.by_id(1032011))
    assert " ".join(v.lines(found, 37)) == "Cost to make: can't be priced, since several items share its name"
    assert v.sentence("Blue Moon", 1, found) == "Blue Moon (+1): can't be priced, since several items share its name."


def test_a_clean_item_of_a_shared_name_is_still_clean():
    _, clean_price = priced()
    found = v.judge("Blue Moon", None, "Earrings", 0, [("Magic Def.", 33, 0), ("Evasion", 3, 0)], 5, 1_000_000, clean_price, clean_price, -10, 10)
    assert found == v.Clean()


def test_one_item_listed_twice_still_gets_a_figure(monkeypatch):
    """Criterion 7, through `judge`: the Blue Avenger entered twice with its one ID."""
    index = items._index()
    twice = {**index.by_name, "Blue Avenger": index.by_name["Blue Avenger"] * 2}
    monkeypatch.setattr(items, "_index", lambda: items._Index(index.by_key, twice, index.by_id, index.names))
    assert isinstance(avenger(), v.Priced)


def test_a_figure_out_of_reach_gives_the_lucky_end_alone():
    """DEX +5 and LUK +36 in 10 slots: 41 points, and Chaos (+4) gives at most 40; the lucky end (DEX +4) needs exactly 40."""
    stats = [("DEX", 11, 5), ("LUK", 36, 36), ("MaxMP", 5, 0), ("Weapon Def.", 83, 0)]
    found = avenger(stats=stats, prices=dict(PRICES, **{"Overall Armor LUK Scroll: Chaos": 300_000, "Overall Armor DEX Scroll: Chaos": 300_000}))
    assert isinstance(found, v.CannotMake) and found.why == v.NOT_STANDARD and isinstance(found.lucky, Cost)
    assert "from a lucky clean one, if clean stats vary as assumed, it would cost" in v.sentence("Blue Avenger", 6, found)
    stats = [("DEX", 13, 7), ("LUK", 38, 38), ("MaxMP", 5, 0), ("Weapon Def.", 83, 0)]
    found = avenger(stats=stats, prices=dict(PRICES, **{"Overall Armor LUK Scroll: Chaos": 300_000, "Overall Armor DEX Scroll: Chaos": 300_000}))
    assert isinstance(found, v.CannotMake) and found.lucky is None
    assert v.lines(found, 70) == ["Cost to make: can't be made from a clean one of standard stats"]


def test_a_target_only_an_unpriced_chaos_scroll_reaches_names_its_price_as_missing():
    """LUK +4 with one slot to use: an ordinary scroll adds at most +3, a Chaos one +4. With the Chaos scroll's price unseen
    the item can still be made, so the answer is its missing price, not "can't be made"; once it is priced, a figure. A
    target out of reach even with every scroll still can't be made."""
    stats = [("DEX", 6, 0), ("LUK", 4, 4), ("MaxMP", 5, 0), ("Weapon Def.", 83, 0)]
    found = avenger(stats=stats, enhancements=9)
    assert isinstance(found, v.Missing) and found.names == ("Overall Armor LUK Scroll: Chaos",)
    assert ("Overall Armor LUK Scroll: Chaos", None, True) in found.used
    assert v.sentence("Blue Avenger", 6, found) == "Blue Avenger (+6): no price seen yet for Overall Armor LUK Scroll: Chaos."
    assert v.lines(found, 60) == ["Cost to make: no price seen yet for 1 item"]
    assert isinstance(avenger(stats=stats, enhancements=9, prices=dict(PRICES, **{"Overall Armor LUK Scroll: Chaos": 300_000})), v.Priced)
    beyond = [("DEX", 6, 0), ("LUK", 5, 5), ("MaxMP", 5, 0), ("Weapon Def.", 83, 0)]  # +5 in one slot: no scroll gives it
    assert avenger(stats=beyond, enhancements=9) == v.CannotMake(v.NOT_STANDARD)
    # with an ordinary scroll's price missing too, both are named
    prices = {k: p for k, p in PRICES.items() if k != "Overall Armor LUK Scroll: Lesser"}
    assert avenger(stats=stats, enhancements=9, prices=prices).names == ("Overall Armor LUK Scroll: Chaos", "Overall Armor LUK Scroll: Lesser")
    # reachable with ordinary scrolls alone: the Chaos scroll is left out as before, and no price is asked for
    assert avenger(stats=stats, enhancements=8).chaos_left_out


def test_a_clean_item_gets_no_verdict():
    assert avenger(stats=[("DEX", 7, 1), ("MaxMP", 5, 0), ("Weapon Def.", 80, -3)], improved=0, enhancements=10) == v.Clean()
    assert v.lines(v.Clean(), 37) == [] and v.sentence("Blue Avenger", 0, v.Clean()) is None


def test_an_item_marked_plus_0_with_stats_beyond_the_variation_gets_no_verdict():
    """With (+0) no scroll worked, so stats beyond what a clean one can roll cannot be explained by scrolling: no figure
    (decision 4, settled in the Mac session after review). With (+1) the same stats are priced."""
    stats = [("DEX", 9, 3), ("LUK", 10, 10), ("MaxMP", 5, 0), ("Weapon Def.", 83, 0)]
    found = avenger(stats=stats, improved=0)
    assert found == v.CannotMake(v.NO_SCROLL_WORKED)
    assert v.lines(found, 100) == [f"Cost to make: {v.NO_SCROLL_WORKED}"]
    assert v.sentence("Blue Avenger", 0, found) == f"Blue Avenger: {v.NO_SCROLL_WORKED}."
    assert isinstance(avenger(stats=stats, improved=1), v.Priced)


def test_a_stat_no_scroll_can_add_beyond_the_variation_cannot_be_made():
    found = avenger(stats=[("DEX", 9, 3), ("LUK", 10, 10), ("MaxMP", 9, 4), ("Weapon Def.", 83, 0)])
    assert found == v.CannotMake(v.UNKNOWN_SCROLLS) and v.lines(found, 70) == ["Cost to make: can't be made from a clean one with known scrolls"]


def test_slots_left_shorten_the_slots_to_use():
    assert isinstance(avenger(enhancements=11), v.Unmatched)
    assert avenger(enhancements=1).figure.expected > avenger().figure.expected


@pytest.mark.parametrize("n, shown", [(9_500, "9,500"), (12_000, "12k"), (675_700, "676k"), (999_999, "1.00M"), (2_162_633, "2.16M"),
                                      (3_999_999, "4.00M"), (12_345_678, "12.3M"), (123_456_789, "123M"), (999_999_999, "1,000M"),
                                      ((10_000 + 1_000 * (1 - 0.1 ** 13) / 0.9) / 0.1 ** 13, "111,111,111,111M")])
def test_money_is_written_as_the_owner_writes_it(n, shown):
    assert v.money(n) == shown


# The two-point check of decision 1 (criterion 8, cases c to g, and the boundary check), on generated places

ROWS = [(5, 156 + 40 * k, 199, 36) for k in range(6)]


def places(*rows):
    """Six places, each given as (name, price, sold) or None for an unread one, or "" for an empty one past the list's end."""
    found = []
    for (x, y, w, h), row in zip(ROWS, rows + ("",) * (6 - len(rows))):
        if row is None:
            found.append(v.Place(x, y, w, h))
        elif row == "":
            found.append(v.Place(x, y, w, h, "", None, equip=False))
        else:
            name, price, *rest = row
            found.append(v.Place(x, y, w, h, name, price, sold=bool(rest and rest[0] == "sold"), equip=not (rest and rest[0] == "etc")))
    return found


def points(row, into, x=100):
    """The two points with the lower one `into` rows below row `row`'s top: (higher, lower)."""
    lower = ROWS[row][1] + into
    return [(x, lower - 24), (x, lower)]


ART = "Blue Arten"


def test_both_points_on_one_row_give_its_price():
    assert v.pair(points(0, 29), places((ART, 999_999), (ART, 269_999)), ART).price == 999_999  # (a)


def test_points_on_two_rows_of_the_name_at_different_prices_give_none():
    assert v.pair(points(1, 7 + 4), places((ART, 999_999), (ART, 269_999)), ART) is None  # (b): higher in row 0, lower in row 1
    assert v.pair(points(2, 10), places(("Other", 1), (ART, 100), (ART, 200)), ART) is None  # (c)


def test_points_on_two_rows_of_the_name_at_one_price_give_it():
    assert v.pair(points(2, 10), places(("Other", 1), (ART, 100), (ART, 100)), ART).price == 100  # (d)


def test_the_higher_point_on_another_name_gives_the_lower_row():
    assert v.pair(points(2, 10), places(("Other", 1), ("Other", 5), (ART, 200)), ART).price == 200  # (e)
    assert v.pair(points(2, 10), places(("Other", 1), (ART, 5, "etc"), (ART, 200)), ART).price == 200  # not Equip


def test_the_higher_point_on_an_unread_or_sold_row_gives_none():
    assert v.pair(points(2, 10), places(("Other", 1), None, (ART, 200)), ART) is None  # (f)
    assert v.pair(points(2, 10), places(("Other", 1), (ART, 100, "sold"), (ART, 200)), ART) is None  # (g)


def test_neither_point_on_a_matching_row_gives_none():
    assert v.pair(points(2, 30), places(("Other", 1), ("Other", 5), ("Other", 200)), ART) is None
    assert v.pair(points(2, 30), places(("Other", 1), ("Other", 5), (ART, 200, "sold")), ART) is None


def test_a_point_near_a_boundary_with_a_duplicate_or_an_unread_row_gives_none():
    hovered = places(("Other", 1), (ART, 100), (ART, 300))
    assert v.pair(points(1, 34), hovered, ART) is None  # the lower point 2 above row 1's bottom, row 2 the same name
    assert v.pair(points(1, 30), hovered, ART).price == 100  # 6 above: both points on row 1
    assert v.pair(points(1, 34), places(("Other", 1), (ART, 100), None), ART) is None
    assert v.pair(points(1, 34), places(("Other", 1), (ART, 100), ("Other", 5)), ART).price == 100
    assert v.pair(points(1, 38), hovered, ART) is None  # the lower point between rows 1 and 2
    assert v.pair(points(1, 34), places(("Other", 1), (ART, 100), (ART, 300, "sold")), ART) is None  # row 2 the same name, sold


def test_a_shortened_row_name_matches_its_beginning():
    assert v.pair(points(0, 29), places(("Blue Ar...", 999_999),), ART).price == 999_999


def _read_line(label, value):
    """One stat line as the description reader reads it, from a drawn line: the label in the plain letters, the value in the
    bold ones, as the game draws them."""
    import numpy as np
    from leafpeek.builtin import descriptions as d
    from leafpeek.builtin.gain_messages import font
    area = np.zeros((d.HEIGHT, d.WIDTH - 8, 3), np.uint8)
    label_ink, value_ink = font().draw(f"{label}:"), d._bold(12).draw(value)
    area[:label_ink.shape[0], :label_ink.shape[1]][label_ink] = d.CREAM
    x = label_ink.shape[1] + 4
    area[:value_ink.shape[0], x:x + value_ink.shape[1]][value_ink] = d.WHITE
    return d._line(area)


def test_a_bow_s_knockback_chance_does_not_stop_its_verdict():
    """A bow's description shows "Knockback Chance: 20%", which the equipment table leaves out (`NOT_STATS` in
    leafpeek/tools/tables.py): the reader takes it for a stat like any other, and the verdict must not then find the bow's
    stats unlike the table's."""
    knockback = _read_line("Knockback Chance", "20%")
    assert knockback == ("Knockback Chance", 20, 0)
    prices = {"Bow Attack Scroll: Lesser": 50_000, "Bow Attack Scroll: Intermediate": 400_000, "Bow Attack Scroll: Greater": 2_000_000}
    scroll_price, clean_price = priced(prices, 30_000)
    stats = [("Weapon Attack", 35, 5), knockback]  # a War Bow (Weapon Attack 30, 7 slots) with 5 added in 3 slots
    found = v.judge("War Bow", None, "Bow", 3, stats, 4, 1_000_000, scroll_price, clean_price, -10, 10)
    assert isinstance(found, v.Priced) and found.wanted == (("Weapon Attack", 5),)
    clean = v.judge("War Bow", None, "Bow", 0, [("Weapon Attack", 30, 0), knockback], 7, None, scroll_price, clean_price, -10, 10)
    assert clean == v.Clean()
    # The line is left out only as it shows on every bow: anything added to it is not explained by the table
    assert v.judge("War Bow", None, "Bow", 3, [("Weapon Attack", 35, 5), ("Knockback Chance", 25, 5)], 4, 1_000_000,
                   scroll_price, clean_price, -10, 10) == v.Unmatched(v.NO_MATCH)
