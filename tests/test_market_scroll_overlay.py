"""The Market Analyzer's verdict on a hovered scrolled item (the scrolled-item price item: spec decisions 1, 6 and 7; criteria 6,
7, 8 and 10), with invented shops and sellers, and on the crops of the owner's Mac capture scrolled-item-hover-4 (criterion 8,
cases a and b)."""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import asdict, replace

import pytest

from leafpeek.host.plugins import areas_for_plugins, plain
from leafpeek.plugin import Area, Row, State, Text, Value
from leafpeek.plugins.market_analyzer import prices
from leafpeek.plugins.market_analyzer.main import BAD_FULL, BLACK, LETTER, LINE, LINE_GREY, TALL, Analyzer, _boxes, wide
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import Row as ShopRow
from leafpeek.plugins.market_analyzer.visits import Visit
from on_overlay import on_display
from test_market_analyzer import AGAIN, Messages, listed, row, shop, sold

NOW = 1_000_000.0
SELLER = "Seller X"
REQUEST = {"Overall Armor LUK Scroll: Greater": 49_000, "Overall Armor LUK Scroll: Intermediate": 675_700, "Overall Armor LUK Scroll: Lesser": 70_000,
           "Overall Armor DEX Scroll: Greater": 27_000, "Overall Armor DEX Scroll: Intermediate": 420_000, "Overall Armor DEX Scroll: Lesser": 65_000}
SHOP_AREA = Area(100, 50, 300, 400, "", 1)
TOP = 206  # row 0's top in the frame: the area's y and player_shop.ROW_PLACE's
PITCH = 40
AVENGER_STATS = [{"name": "DEX", "total": 9, "added": 3}, {"name": "LUK", "total": 10, "added": 10}, {"name": "MaxMP", "total": 5, "added": 0},
                 {"name": "Weapon Def.", "total": 83, "added": 0}]


def store_with(prices=REQUEST, clean=(11_000, 12_000, 13_000, 500_000, 2_000_000)):
    """Invented shops: three listing each scroll at its price, and one Blue Avenger in each of five shops."""
    store = Store(":memory:")
    for seller in ("Shop A", "Shop B", "Shop C"):
        for name, each in prices.items():
            listed(store, seller, name, each, NOW - 100)
    for i, each in enumerate(clean):
        listed(store, f"Shop {i}", "Blue Avenger", each, NOW - 100)
    return store


def described(name="Blue Avenger", improved=6, gender="F", stats=AVENGER_STATS, enhancements=0, type="Outfit", at_edge=False, height=250,
              equipment=True):
    kit = {"type": type, "attack_speed": None, "requirements": [], "jobs": [], "stats": stats, "enhancements": enhancements} if equipment else None
    return {"name": name, "improved": improved, "gender": gender, "id": None, "equipment": kit, "place": [0, 0, 224, height], "at_edge": at_edge}


def box_area(k, into, height=380):
    """The descriptions area placed so that the lower point (from the name alone) is `into` rows below row k's top."""
    return Area(250, TOP + PITCH * k + into + 36, 480, height, "", 1)


class Hover:
    def __init__(self, store=None):
        self.now = NOW
        self.analyzer = Analyzer(clock=lambda: self.now)
        self.analyzer.open(store or store_with())

    def draw(self, rows, description=None, place=None, settings=None, seller=SELLER, value=None):
        value = value or shop(rows, seller)
        values = {"player_shop": Value(value, self.now, True)}
        areas = {"player_shop": SHOP_AREA}
        if description is not None:
            values["descriptions"] = Value([description], self.now, True)
            areas["descriptions"] = place
        drawn = on_display(self.analyzer.rows(State(self.now, values, areas), settings or {}))
        self.now += 0.2
        return drawn

    def twice(self, *args, **kwargs):
        first = self.draw(*args, **kwargs)
        return first, self.draw(*args, **kwargs)


def at(k, name, price, **kwargs):
    return row(name, price, category=kwargs.pop("category", "Equip"), place=(5, 156 + PITCH * k, 199, 36), **kwargs)


def avenger_rows(price=3_999_999):
    return [at(0, "Work Gloves", 50_000), at(1, "Blue Avenger", price), at(2, "Red Potion", 50, category="Use")]


def texts(drawn):
    return [d for d in drawn if isinstance(d, Text) and d.background == "#ffffff" and d.text.startswith(("Cost", "Asking", "one", "a bad"))]


def verdict_lines(drawn, place):
    return [d for d in drawn if isinstance(d, Text) and d.y >= place.y]


def panel(drawn):
    return [" ".join(p for p in d.parts if isinstance(p, str)) for d in drawn if isinstance(d, Row)]


def test_the_verdict_shows_to_the_right_of_the_description_on_the_second_picture():
    place = box_area(1, 30)
    first, second = Hover().twice(avenger_rows(), described(), place)
    assert verdict_lines(first, place) == [] and not any("costs" in line for line in panel(first))
    lines = verdict_lines(second, place)
    assert [t.text for t in lines] == ["Cost to make: 2.16M (clean 12k)", "Asking 4.00M: 85% more than making", "one: a bad deal"]
    assert [t.colour for t in lines] == [BLACK, BAD_FULL, BAD_FULL]
    assert lines[0].y == place.y and all(t.x == place.x + 232 and len(t.text) * LETTER * t.size <= 224 for t in lines)
    hovered = (105, TOP + PITCH, 199, 36)
    assert not any(t.y < hovered[1] + hovered[3] and t.y + LINE * t.size > hovered[1] for t in lines)  # nothing over the hovered row
    assert any(line.startswith("Blue Avenger (+6), DEX +3, LUK +10: costs 2.16M to make from a clean one of standard stats (clean 12k); "
                               "asking 4.00M, 85% more than making one: a bad deal. From a lucky to an unlucky clean one, if clean stats "
                               "vary as assumed: 1.23M to 3.57M.") for line in panel(second))


@pytest.mark.parametrize("text_size", [1.0, 1.32, 2.0])
@pytest.mark.parametrize("x", [8, 20, 60])
def test_no_label_beside_a_row_lies_under_the_verdict(x, text_size):
    """With the mouse at a row's left end the verdict's lines begin where the labels of the rows below stand, their percents too."""
    store = store_with()
    for n in range(12):
        sold(store, f"Shop {n % 4}", "Opal", 1000, NOW - 100 - n)
    game, window = Hover(store), Area(100, 50, 512, 400, "", 1)
    rows = [at(0, "Blue Avenger", 3_999_999), *(at(n, "Opal", 900 + n) for n in range(1, 6))]
    for _ in range(2):
        values = {"player_shop": Value(shop(rows, SELLER), game.now, True), "descriptions": Value([{**described(), "place": [x + 6, 212, 224, 250]}], game.now, True)}
        state = State(game.now, values, {"player_shop": window, "descriptions": Area(100, 50, 900, 700, "", 1)}, text_size=text_size)
        drawn = [d for d in on_display(game.analyzer.rows(state, {})) if isinstance(d, Text)]
        game.now += 0.2
    left = next(d.x for d in drawn if d.text.startswith("Cost"))
    lines = [d for d in drawn if d.x == left]
    assert len(lines) > 1 and any(d.text.endswith("%") for d in drawn if d not in lines)
    for line in lines:
        for one in drawn:
            assert one in lines or one.y + TALL * one.size <= line.y or one.y >= line.y + TALL * line.size \
                or one.x >= line.x + len(line.text) * LETTER * line.size or one.x + wide_of(one) <= line.x, (line, one)


@pytest.mark.parametrize("text_size", [1.0, 1.32, 2.0])
@pytest.mark.parametrize("x", [8, 20, 60])
def test_a_deal_counts_though_its_percent_gave_way_to_the_verdict(x, text_size):
    store = store_with()
    for n in range(12):
        sold(store, f"Shop {n % 4}", "Opal", 1000, NOW - 100 - n)
    game, window = Hover(store), Area(100, 50, 512, 400, "", 1)
    rows, said = [at(0, "Blue Avenger", 3_999_999), *(at(n, "Opal", 700 if n < 4 else 1300) for n in range(1, 6))], []
    for _ in range(2):  # the verdict's lines are drawn from the second picture on
        values = {"player_shop": Value(shop(rows, SELLER), game.now, True), "descriptions": Value([{**described(), "place": [x + 6, 212, 224, 250]}], game.now, True)}
        state = State(game.now, values, {"player_shop": window, "descriptions": Area(100, 50, 900, 700, "", 1)}, text_size=text_size)
        drawn = on_display(game.analyzer.rows(state, {}))
        said.append(next(line for line in panel(drawn) if "on screen" in line))
        game.now += 0.2
    assert any(d.text.startswith("Cost") for d in drawn if isinstance(d, Text))
    assert said == [f"{SELLER}'s shop: 3 good deals, 2 bad deals on screen"] * 2


def test_a_percent_that_has_no_room_of_its_own_counts_no_deal():
    """As before the percent gave way to the verdict: no label fits in so narrow a window."""
    store = store_with()
    for n in range(4):
        sold(store, f"Shop {n}", "Opal", 1000, NOW - 100)
    game = Hover(store)
    state = State(game.now, {"player_shop": Value(shop([at(0, "Opal", 700)], SELLER), game.now, True)}, {"player_shop": Area(100, 50, 250, 400, "", 1)})
    drawn = on_display(game.analyzer.rows(state, {}))
    assert not any(isinstance(d, Text) for d in drawn) and panel(drawn)[-1] == f"{SELLER}'s shop: 0 good deals, 0 bad deals on screen"


def wide_of(label):
    return wide(label.text, label.text.endswith("%")) * label.size


@pytest.mark.parametrize("price, second", [(1_900_000, "Asking 1.90M: 12% less than making"), (2_300_000, "Asking 2.30M: about the cost to make")])
def test_a_price_below_or_near_the_cost_is_in_black_and_never_a_good_deal(price, second):
    place = box_area(1, 30)
    _, drawn = Hover().twice(avenger_rows(price), described(), place)
    lines = verdict_lines(drawn, place)
    assert lines[1].text == second and all(t.colour == BLACK for t in lines)
    assert not any("good deal" in text for text in [line for line in panel(drawn) if "costs" in line] + [t.text for t in lines])


def test_a_missing_price_gives_one_grey_line_and_the_names_on_the_panel():
    place = box_area(1, 30)
    store = store_with({k: p for k, p in REQUEST.items() if not k.startswith("Overall Armor DEX")})
    _, drawn = Hover(store).twice(avenger_rows(), described(), place)
    lines = verdict_lines(drawn, place)
    assert [t.text for t in lines] == ["Cost to make: no price seen yet for 3", "items"] and all(t.colour == LINE_GREY for t in lines)
    assert "Blue Avenger (+6): no price seen yet for Overall Armor DEX Scroll: Greater, Overall Armor DEX Scroll: Intermediate and " \
           "Overall Armor DEX Scroll: Lesser." in panel(drawn)


def test_an_unpriced_chaos_scroll_is_said_on_the_panel_and_the_clean_price_is_the_lower_quartile():
    place = box_area(1, 30)
    _, drawn = Hover().twice(avenger_rows(), described(), place)
    assert verdict_lines(drawn, place)[0].text == "Cost to make: 2.16M (clean 12k)"  # 11k, 12k, 13k, 500k and 2M: 12k
    assert any(line.endswith("(Chaos scrolls not counted: no price seen)") for line in panel(drawn))


LESSER = "Overall Armor DEX Scroll: Lesser"


def _bought(store, name=LESSER, each=5):
    """What buyers paid for a scroll: 10 sales noticed in one shop, and a sold row in each of three others."""
    for n in range(10):
        sold(store, "Shop S", name, each, NOW - 90 + n)
    for seller in ("Shop T", "Shop U", "Shop V"):
        store.write(Visit(seller, "t", None, None, None, NOW - 80, NOW - 80, Counter({ShopRow(name, None, "Use", each, 1, 0, True): 1})), True, [], {})
    return store


def test_what_buyers_paid_for_a_scroll_does_not_change_the_cost_to_make():
    """One buys from the rows for sale, though a shop's rows are compared with the sold value (the two market values' item, criterion 9)."""
    place, store = box_area(1, 30), _bought(store_with())
    _, drawn = Hover(store).twice(avenger_rows(), described(), place)
    assert prices.values(store, LESSER, NOW).sold.price == 5
    assert [t.text for t in verdict_lines(drawn, place)] == ["Cost to make: 2.16M (clean 12k)", "Asking 4.00M: 85% more than making", "one: a bad deal"]


def test_a_scroll_seen_sold_and_never_for_sale_has_no_price():
    place, store = box_area(1, 30), _bought(store_with({k: p for k, p in REQUEST.items() if k != LESSER}))
    _, drawn = Hover(store).twice(avenger_rows(), described(), place)
    assert f"Blue Avenger (+6): no price seen yet for {LESSER}." in panel(drawn)


def _nothing(drawn, place):
    return verdict_lines(drawn, place) == [] and not any("costs" in line or "Cost to make" in line for line in panel(drawn))


def test_no_verdict_without_stats_and_the_panel_says_so_once():
    hover = Hover()
    place = box_area(1, 30)
    first, second = hover.twice(avenger_rows(), described(equipment=False), place)
    assert _nothing(first, place) and _nothing(second, place)
    assert panel(first).count("Can't price Blue Avenger: its stats were not read") == 1
    assert "Can't price Blue Avenger: its stats were not read" not in panel(second)
    potion = hover.draw(avenger_rows(), described(name="Red Potion", equipment=False), box_area(2, 30))
    assert not any("Can't price" in line for line in panel(potion))  # not equipment


@pytest.mark.parametrize("case", ["at_edge", "mismatch", "other_name", "sold", "not_equip", "no_row", "clean", "own"])
def test_no_verdict_is_drawn(case):
    place, description, rows, player = box_area(1, 30), described(), avenger_rows(), None
    if case == "at_edge":
        description = described(at_edge=True)
    elif case == "mismatch":
        description = described(stats=[{"name": "DEX", "total": 10, "added": 3}, *AVENGER_STATS[1:]])
    elif case == "other_name":
        rows = [at(0, "Work Gloves", 50_000), at(1, "Purple Avenger", 3_999_999)]
    elif case == "sold":
        rows = [at(0, "Work Gloves", 50_000), at(1, "Blue Avenger", 3_999_999, sold=True)]
    elif case == "not_equip":
        rows = [at(0, "Work Gloves", 50_000), at(1, "Blue Avenger", 3_999_999, category="Etc")]
    elif case == "no_row":
        rows = [at(0, "Work Gloves", 50_000)]
    elif case == "clean":
        description = described(improved=0, enhancements=10, stats=[{"name": "DEX", "total": 7, "added": 1}, {"name": "MaxMP", "total": 5, "added": 0},
                                                                     {"name": "Weapon Def.", "total": 80, "added": -3}])
    hover = Hover()
    if case == "own":
        drawn = []
        for at_time in (hover.now, hover.now + 0.2):  # two pictures
            own_state = State(at_time, {"player_shop": Value(shop(rows, SELLER), at_time, True), "descriptions": Value([description], at_time, True),
                                        "character_name_folded": Value(SELLER, at_time, True)}, {"player_shop": SHOP_AREA, "descriptions": place})
            drawn += on_display(hover.analyzer.rows(own_state, {}))
        assert "Your shop" in panel(drawn)
    else:
        drawn = hover.twice(rows, description, place)[1]
    assert _nothing(drawn, place)


def test_a_duplicate_name_in_the_next_row_refuses_only_near_the_boundary():
    """The row above sells another name, so only the lower point's distance from the boundary decides."""
    rows = [at(0, "Work Gloves", 50_000), at(1, "Blue Avenger", 3_999_999), at(2, "Blue Avenger", 1_000_000)]
    near = box_area(1, 34)  # 2 rows above row 1's bottom
    assert _nothing(Hover().twice(rows, described(), near)[1], near)
    middle = box_area(1, 30)
    lines = verdict_lines(Hover().twice(rows, described(), middle)[1], middle)
    assert lines[1].text.startswith("Asking 4.00M")  # the hovered row's price, not the other's


def test_the_verdict_shows_below_the_description_where_the_right_has_no_room():
    """The picture ends there, or the worn item's box stands there."""
    longest = len("Asking 4.00M: 85% more than making")
    for room, left in ((longest * LETTER * 10 - 1, 0), (longest * LETTER * 10 + 1, 232)):
        place = replace(box_area(1, 30), width=232 + room)
        lines = verdict_lines(Hover().twice(avenger_rows(), described(), place)[1], place)
        assert [t.text for t in lines][0] == "Cost to make: 2.16M (clean 12k)" and all(t.x == place.x + left for t in lines)
        assert lines[0].y == place.y + (0 if left else 252)
    place, hover = box_area(1, 30), Hover()
    worn = {**described(name="Blue Sauna Robe"), "place": [228, 0, 224, 250]}
    for _ in range(2):
        values = {"player_shop": Value(shop(avenger_rows(), SELLER), hover.now, True), "descriptions": Value([described(), worn], hover.now, True)}
        drawn = on_display(hover.analyzer.rows(State(hover.now, values, {"player_shop": SHOP_AREA, "descriptions": place}), {}))
        hover.now += 0.2
    lines = [t for t in texts(drawn) if t.y >= place.y]
    assert lines and all(t.x == place.x and t.y >= place.y + 252 for t in lines)


def test_the_lines_do_not_touch_the_description_s_box():
    place, hover = box_area(1, 30), Hover()
    _, drawn = hover.twice(avenger_rows(), described(), place)
    state = State(hover.now, {"descriptions": Value([described()], hover.now, True)}, {"descriptions": place})
    (_, _, right, _), = _boxes(state, SHOP_AREA, [])
    assert all(t.x >= right + 2 for t in verdict_lines(drawn, place))


def test_the_lines_are_dropped_when_there_is_no_room_at_the_right_nor_below():
    place = replace(box_area(1, 30, height=255), width=300)
    _, drawn = Hover().twice(avenger_rows(), described(), place)
    assert verdict_lines(drawn, place) == [] and any("costs 2.16M" in line for line in panel(drawn))


def test_the_other_rows_labels_are_unchanged():
    store = store_with()
    for seller in ("Shop A", "Shop B", "Shop C"):
        sold(store, seller, "Red Potion", 50, NOW - 100)
    place = box_area(1, 30)
    _, drawn = Hover(store).twice(avenger_rows(), described(), place)
    labels = [d for d in drawn if isinstance(d, Text) and d.text == "0%"]
    assert len(labels) == 1 and labels[0].y < place.y  # the potion's, level with its row


# The two-point check through the plugin, on generated rows (criterion 8, c to g): the lower point 10 rows below row 2's top,
# the higher one 26 rows below row 1's top.

@pytest.mark.parametrize("above, priced", [(("Blue Avenger", 1_000_000), None), (("Blue Avenger", 3_999_999), "4.00M"),
                                           (("Purple Avenger", 1_000_000), "4.00M"), (None, None), (("Blue Avenger", 1_000_000, "sold"), None)])
def test_the_two_points_through_the_plugin(above, priced):
    rows = [at(0, "Work Gloves", 50_000)]
    if above is None:
        rows.append(None)
    else:
        rows.append(at(1, above[0], above[1], sold=len(above) > 2))
    rows.append(at(2, "Blue Avenger", 3_999_999))
    place = box_area(2, 10)
    drawn = Hover().twice(rows, described(), place)[1]
    if priced is None:
        assert _nothing(drawn, place)
    else:
        assert verdict_lines(drawn, place)[1].text.startswith(f"Asking {priced}")


# The verdict waits for two pictures, however often the plugin draws each: the host sends its state every 0.1 seconds, more often
# than a new picture is taken, and the plugin draws again after each click, typed text and table page.

OTHER_STATS = [{"name": "DEX", "total": 6, "added": 0}, AVENGER_STATS[1], *AVENGER_STATS[2:]]  # another Blue Avenger, without the DEX


class Hovered(Messages):
    """The plugin given the host's messages while the mouse is on an item of another player's shop."""

    def __init__(self, monkeypatch, **kwargs):
        super().__init__(monkeypatch, **kwargs)
        self.game.analyzer.open(store_with())

    def hovering(self, rows, description, place):
        """The message after a new picture; `description` None is the mouse on nothing, and `rows` None no shop."""
        values, areas = {}, {}
        for name, value, area in (("player_shop", rows and shop(rows, SELLER), SHOP_AREA), ("descriptions", description and [description], place)):
            if value is not None:
                values[name], areas[name] = {"value": value, "read_at": self.game.now, "visible": True}, asdict(area)
        return self.message(None, values=values, areas=areas)

    def show(self, message, again=()):
        """What the verdict said in each drawing: of this message, and then of each kind `again` names. None where there was no verdict."""
        before = len(self.drawn())
        self.send(message)
        for kind in again:
            self.send(AGAIN[kind] or message)
        return [self._verdict(drawing) for drawing in self.drawn()[before:]]

    @staticmethod
    def _verdict(drawing):
        said = [line for line in (json.dumps(row) for row in drawing["panel"]) if "to make from a clean one" in line]
        shown = [shape["text"] for shape in drawing["shapes"] if shape.get("text", "").startswith("Asking")]
        assert len(said) == len(shown) <= 1  # the panel and the game say it together
        return (shown[0].split(":")[0], "DEX +3" in said[0]) if said else None


FIRST, OTHER = ("Asking 4.00M", True), ("Asking 1.00M", False)  # the price, and whether the description is the first Avenger's


def two_avengers():
    return [at(0, "Work Gloves", 50_000), at(1, "Blue Avenger", 3_999_999), at(2, "Red Potion", 50, category="Use"), at(3, "Blue Avenger", 1_000_000)]


@pytest.mark.parametrize("picture_times", [True, False])  # False: an older LeafPeek, whose messages have no picture's time
@pytest.mark.parametrize("again", list(AGAIN))
def test_one_picture_drawn_again_gives_no_verdict(monkeypatch, again, picture_times):
    host = Hovered(monkeypatch, picture_times=picture_times)
    message = host.hovering(two_avengers(), described(), box_area(1, 30))
    assert host.show(message, again=[again] * 3) == [None] * 4


def test_the_second_picture_gives_the_verdict_and_it_stays_in_every_drawing(monkeypatch):
    host = Hovered(monkeypatch)
    again = [*AGAIN, *AGAIN]
    assert set(host.show(host.hovering(two_avengers(), described(), box_area(1, 30)), again)) == {None}
    for _ in range(3):
        assert set(host.show(host.hovering(two_avengers(), described(), box_area(1, 30)), again)) == {FIRST}


def test_a_description_one_picture_late_gives_no_verdict_at_the_wrong_row(monkeypatch):
    """The mouse moves from the first Avenger to the other: one picture still has the first one's description, at the other's row."""
    host = Hovered(monkeypatch)
    again = list(AGAIN)
    for _ in range(2):
        shown = host.show(host.hovering(two_avengers(), described(), box_area(1, 30)), again)
    assert set(shown) == {FIRST}
    assert set(host.show(host.hovering(two_avengers(), described(), box_area(3, 30)), again)) == {None}  # late
    other = described(improved=5, stats=OTHER_STATS)
    assert set(host.show(host.hovering(two_avengers(), other, box_area(3, 30)), again)) == {None}
    assert set(host.show(host.hovering(two_avengers(), other, box_area(3, 30)), again)) == {OTHER}


def test_a_picture_the_browser_share_sends_again_gives_no_verdict(monkeypatch):
    """It is read again, at its own new time, but it is the same look at the game (`State.new_picture_time`)."""
    host = Hovered(monkeypatch)
    rows, place, first = two_avengers(), box_area(1, 30), host.game.now
    for _ in range(3):
        assert host.show({**host.hovering(rows, described(), place), "new_picture_time": first}) == [None]
    new = host.hovering(rows, described(), place)
    assert host.show({**new, "new_picture_time": new["picture_time"]}) == [FIRST]


@pytest.mark.parametrize("old", ["player_shop", "descriptions"])
def test_both_the_shop_and_the_description_must_come_from_the_new_picture(monkeypatch, old):
    host = Hovered(monkeypatch)
    first = host.hovering(two_avengers(), described(), box_area(1, 30))
    assert host.show(first) == [None]
    second = host.hovering(two_avengers(), described(), box_area(1, 30))
    assert host.show({**second, "values": {**second["values"], old: first["values"][old]}}) == [None]
    assert host.show(second) == [FIRST]


@pytest.mark.parametrize("between", ["no description", "no shop", "the mouse on another row"])
def test_a_picture_without_the_pairing_ends_the_wait(monkeypatch, between):
    host = Hovered(monkeypatch)
    rows, place = two_avengers(), box_area(1, 30)
    assert host.show(host.hovering(rows, described(), place)) == [None]
    assert host.show({"no description": host.hovering(rows, None, place), "no shop": host.hovering(None, described(), place),
                      "the mouse on another row": host.hovering(rows, described(), box_area(2, 30))}[between]) == [None]
    assert host.show(host.hovering(rows, described(), place)) == [None]
    assert host.show(host.hovering(rows, described(), place)) == [FIRST]


# Codex's case: a remembered row is used only when the whole key was read and unchanged

def _scrolled(rows, scroll):
    value = shop(rows, SELLER)
    value.update(first_row_visible=None if scroll is None else scroll == 0, last_row_visible=None if scroll is None else scroll == 186,
                 scroll_position=scroll)
    return value


def test_a_remembered_row_is_used_only_under_a_wholly_read_key():
    s, t = ("Blue Avenger", 100_000), ("Blue Avenger", 4_000_000)
    before = [at(k, *r) for k, r in enumerate((s, s, s, s, s, t))]
    after = [None, None, None, None, None, at(5, *t)]  # scrolled by one: S, S, S, S, T, T, with rows 1 to 5 covered
    place = box_area(4, 30)  # both points on row 5 (index 4)
    hover = Hover()
    hover.draw(before, value=_scrolled(before, None))
    hover.draw(after, described(), place, value=_scrolled(after, None))
    assert _nothing(hover.draw(after, described(), place, value=_scrolled(after, None)), place)

    hover = Hover()
    covered = [None, None, None, None, None, at(5, *t)]  # not scrolled; the bar read and the same in both pictures
    hover.draw(before, value=_scrolled(before, 93))
    hover.draw(covered, described(), place, value=_scrolled(covered, 93))
    drawn = hover.draw(covered, described(), place, value=_scrolled(covered, 93))
    assert verdict_lines(drawn, place)[1].text.startswith("Asking 100k")


def test_a_point_on_an_unread_row_gives_none():
    rows = [at(0, "Work Gloves", 50_000), None, at(2, "Red Potion", 50, category="Use")]
    place = box_area(1, 30)
    assert _nothing(Hover().twice(rows, described(), place)[1], place)


# Prices expire after a minute (criterion 10)

def test_a_kept_price_is_worked_out_again_after_a_minute_with_no_write():
    hover = Hover()
    analyzer = hover.analyzer
    first = analyzer.values("Overall Armor DEX Scroll: Lesser", SELLER)
    assert first.listed.price == 65_000
    for seller in ("Shop D", "Shop E", "Shop F", "Shop G"):  # written past the store's count of writes
        analyzer.store._db.execute("insert into visits (seller, started, seen, finished) values (?, ?, ?, 1)", (seller, NOW - 50, NOW - 50))
        analyzer.store._db.execute("insert into listings values (last_insert_rowid(), 'Overall Armor DEX Scroll: Lesser', null, 'Use', 1000, 1, 1, 0, 1, null)")
    hover.now += 59
    assert analyzer.values("Overall Armor DEX Scroll: Lesser", SELLER) == first
    hover.now += 2
    assert analyzer.values("Overall Armor DEX Scroll: Lesser", SELLER).listed.price != first.listed.price


def test_a_clock_stepping_back_does_not_keep_a_price_longer(monkeypatch):
    """The minute is measured either way: a clock set back by an hour begins the kept prices again, rather than keeping them
    until it has caught up (review)."""
    hover = Hover()
    analyzer = hover.analyzer
    worked = []
    real = prices.values
    monkeypatch.setattr(prices, "values", lambda *args, **kwargs: worked.append(args[1]) or real(*args, **kwargs))
    analyzer.values("Overall Armor DEX Scroll: Lesser", SELLER)
    analyzer.values("Overall Armor DEX Scroll: Lesser", SELLER)
    assert len(worked) == 1
    hover.now -= 3600
    analyzer.values("Overall Armor DEX Scroll: Lesser", SELLER)
    assert len(worked) == 2


# The owner's Mac capture (criterion 8, cases a and b): read from the committed crops, a seller supplied (the crops have none)

ARTEN = {"Gloves Magic Attack Scroll: Lesser": 300_000, "Gloves Magic Attack Scroll: Intermediate": 900_000,
         "Gloves Magic Attack Scroll: Greater": 150_000}


def _capture(moved=0):
    import test_scroll_price_hover as crops

    _, readings, areas = crops.read()
    value = plain(readings["player_shop"].value)
    value["seller"] = SELLER
    description = plain(readings["descriptions"].value[0])
    description["place"][1] += moved  # as if the box had been 18 rows lower; the rows crop already holds the box's left edge
    found = {name: Area(**area) for name, area in areas_for_plugins(areas).items()}
    store = Store(":memory:")
    for seller in ("Shop A", "Shop B", "Shop C"):
        for name, each in {**ARTEN, "Blue Arten": 20_000}.items():
            listed(store, seller, name, each, NOW - 100)
    return Hover(store), value, description, found


def _drawn(hover, value, description, areas):
    """The second of two pictures that show the same."""
    for at_time in (hover.now, hover.now + 0.2):
        values = {"player_shop": Value(value, at_time, True), "descriptions": Value([description], at_time, True)}
        state = State(at_time, values, {"player_shop": areas["player_shop"], "descriptions": areas["descriptions"]})
        drawn = on_display(hover.analyzer.rows(state, {}))
    return drawn


def test_the_captured_blue_arten_is_priced_at_its_own_row():
    hover, value, description, areas = _capture()
    drawn = _drawn(hover, value, description, areas)
    assert any(line.startswith("Blue Arten (+2), Magic Attack +8: costs") and "asking 1.00M" in line for line in panel(drawn))


def test_the_captured_blue_arten_18_rows_lower_gets_no_verdict():
    hover, value, description, areas = _capture(18)
    drawn = _drawn(hover, value, description, areas)
    assert not any("costs" in line for line in panel(drawn)) and not any(isinstance(d, Text) and d.text.startswith("Cost to make") for d in drawn)
