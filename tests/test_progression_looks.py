"""From the game's pictures to looks at the inventory (`looks.py` of the Progression Tracker), as the host gives them to the plugin."""

from __future__ import annotations

import pytest

import leafpeek
from leafpeek.builtin.inventory import Inventory, Slot
from leafpeek.engine.inputs import Observation
from leafpeek.frames import data, recording, replay
from leafpeek.host.plugins import areas_for_plugins, plain
from leafpeek.plugin import Area, State, Value
from leafpeek.plugins.progression_tracker.bag import EMPTY, END, SLOTS, TOP, UNNAMED, WHOLE, Bag, Thing
from leafpeek.plugins.progression_tracker.looks import ALL, ALONE, NOT_ITS_END, NOTHING, PART, STILL_OPEN, Looks

CAP = "Horny Mushroom Cap"
PLAIN, UNDER_THE_HAND, UNSURE = Slot(covered=False), Slot(covered=True), Slot(covered=None)


def cap(count):
    return Slot(CAP, count, 4000019)


class Screen:
    """The game's pictures, each drawn once unless said otherwise. Times are those of the pictures."""

    def __init__(self):
        self.bags = {tab: Bag(tab) for tab in ("equip", "use", "etc")}
        self.looks, self.time, self.values = Looks(self.bags), 100.0, {}

    def picture(self, *slots, tab="etc", part=WHOLE, open=True, shop=None, again=False, seconds=0.5):
        """`again`: a browser's share sends the last picture once more. `shop`: the area that is found, or None."""
        self.time += seconds
        self.new = self.new if again else self.time
        if open:
            value = plain(Inventory(tab, slots + (Slot(empty=True),) * (SLOTS - len(slots)), 1000))
            self.values["inventory"] = Value(value, self.time, True)
            if part is not None:
                self.values["inventory_part"] = Value(part, self.time, True)
            elif "inventory_part" in self.values:
                self.values["inventory_part"] = Value(self.values["inventory_part"].value, self.values["inventory_part"].read_at, False)
        else:
            self.values = {name: Value(value.value, value.read_at, False) for name, value in self.values.items()}
        self.areas = {} if shop is None else {shop: Area(0, 0, 461, 376, "unreadable", 1)}
        return self.draw()

    def draw(self, after=0.05):
        self.looks.see(State(self.time + after, self.values, self.areas, picture_time=self.time, new_picture_time=self.new))
        return self

    def show(self, *slots, seconds=3.0, **how):
        for _ in range(round(seconds * 2)):
            self.picture(*slots, **how)
        return self

    def close(self):
        return self.picture(open=False)

    def gained(self, name=CAP, tab="etc"):
        return self.bags[tab].count(name)[0]


def test_the_bag_of_the_tab_in_sight_gets_the_look():
    screen = Screen().show(cap(5)).close().show(cap(9))
    assert screen.gained() == 4 and screen.gained(tab="use") == 0
    assert screen.bags["use"].names() == set()


def test_a_picture_counts_once_however_often_it_is_drawn():
    """Two pictures must agree, and one drawn twice is one."""
    screen = Screen().picture(cap(5)).draw().draw(0.3)
    assert screen.looks.seen("etc") == NOTHING
    assert screen.picture(cap(5)).looks.seen("etc") == ALL


def test_the_last_picture_sent_again_is_no_second_reading():
    screen = Screen().picture(cap(5)).picture(cap(5), again=True)
    assert screen.looks.seen("etc") == NOTHING
    assert screen.picture(cap(5)).looks.seen("etc") == ALL


def test_without_the_part_in_sight_no_look_is_made_and_nothing_breaks():
    """As with a LeafPeek whose reader does not tell it yet."""
    screen = Screen().show(cap(5), part=None).close().show(cap(9), part=None).show(cap(9), part=None, shop="shop").draw()
    assert screen.gained() == 0 and [screen.looks.seen(tab) for tab in screen.bags] == [NOTHING] * 3
    screen.bags["etc"].told(screen.time, CAP, 3)
    assert screen.gained() == 3


def test_a_part_that_was_read_before_this_picture_says_nothing():
    """The tab can have been scrolled since."""
    screen = Screen().show(cap(5))
    more = plain(Inventory("etc", (cap(9),) + (Slot(empty=True),) * (SLOTS - 1), 1000))
    for _ in range(4):
        screen.time = screen.new = screen.time + 0.5
        screen.values = screen.values | {"inventory": Value(more, screen.time, True)}
        screen.draw()
    assert screen.values["inventory_part"].visible and screen.gained() == 0


def test_nothing_breaks_before_the_inventory_was_ever_open():
    screen = Screen()
    screen.areas, screen.new = {}, None
    screen.draw()
    assert screen.looks.seen("etc") == NOTHING


def test_a_covered_scroll_bar_says_nothing_and_takes_nothing_back():
    screen = Screen().show(cap(5)).show(cap(50), part=None)
    assert screen.gained() == 0 and screen.looks.seen("etc") == ALL
    assert screen.show(cap(6)).gained() == 1


def test_a_closed_inventory_is_read_anew():
    """Two pictures in a row must agree, and the one from before is not in this row."""
    screen = Screen().picture(cap(5)).close().picture(cap(5))
    assert screen.looks.seen("etc") == NOTHING
    assert screen.picture(cap(5)).looks.seen("etc") == ALL


def test_another_tab_closes_the_one_before():
    screen = Screen().picture(cap(5)).picture(tab="setup").picture(cap(5))
    assert screen.looks.seen("etc") == NOTHING
    assert screen.picture(cap(5)).looks.seen("etc") == ALL


def test_a_tab_that_is_not_known_for_a_moment_is_no_look():
    screen = Screen().show(cap(5)).show(cap(9), tab=None)
    assert screen.gained() == 0
    assert screen.show(cap(6)).gained() == 1
    assert Screen().picture(cap(5)).picture(cap(5), tab=None).picture(cap(5)).looks.seen("etc") == ALL


# What lies in a place


def test_a_piece_of_equipment_counts_as_one():
    screen = Screen().show(tab="equip").close().show(Slot("Forked Dagger"), Slot("Forked Dagger"), tab="equip")
    assert screen.gained("Forked Dagger", "equip") == 2


@pytest.mark.parametrize("tab", ["use", "etc"])
def test_a_name_without_its_count_is_not_read(tab):
    """The hand hides the count."""
    screen = Screen().show(cap(5), tab=tab).close().show(cap(None), tab=tab)
    assert screen.bags[tab].count(CAP) == (0, 0)
    assert screen.looks.seen(tab, screen.time - 3.0) == NOTHING


def test_a_thing_in_plain_view_without_a_name():
    screen = Screen().show(cap(5), PLAIN, PLAIN)
    assert screen.looks.seen("etc") == ALL and screen.bags["etc"].unnamed() == 2


def test_a_thing_under_the_hand_is_not_read():
    assert Screen().show(cap(5), UNDER_THE_HAND, seconds=10).looks.seen("etc") == NOTHING


def test_one_thing_that_reaches_over_its_frame_does_not_keep_the_tab_from_being_whole():
    screen = Screen().show(cap(5), UNSURE, seconds=ALONE)
    assert screen.looks.seen("etc") == NOTHING
    screen.show(cap(5), UNSURE, seconds=1.0)
    assert screen.looks.seen("etc") == ALL and screen.bags["etc"].unnamed() == 1


@pytest.mark.parametrize("other", [UNSURE, UNDER_THE_HAND, cap(None)])
def test_a_thing_that_may_be_covered_is_not_taken_for_plain_beside_another(other):
    screen, given = Screen(), []
    screen.bags["etc"].look = lambda time, part, places: given.extend(places)
    screen.show(cap(5), UNSURE, other, seconds=10)
    assert None in given and UNNAMED not in given


def test_the_time_of_a_thing_that_may_be_covered_begins_anew_in_another_place():
    screen, given = Screen(), []
    screen.bags["etc"].look = lambda time, part, places: given.extend(places)
    for _ in range(4):
        screen.show(UNSURE, seconds=1.5).show(cap(5), UNSURE, seconds=1.5)
    assert None in given and UNNAMED not in given


# Shops


@pytest.mark.parametrize("shop", ["shop", "player_shop"])
def test_what_is_bought_and_sold_in_a_shop_is_no_gain_and_no_loss(shop):
    screen = Screen().show(cap(50)).show(cap(50), shop=shop).show(cap(20), shop=shop).show(cap(20), seconds=STILL_OPEN + 3)
    assert screen.gained() == 0
    assert screen.show(cap(22)).gained() == 2 and not screen.bags["etc"].checked(CAP)


def test_a_shop_whose_coin_is_covered_for_three_pictures():
    screen = Screen().show(cap(50), tab="use").show(cap(50), tab="use", shop="shop")
    screen.show(cap(170), tab="use", seconds=1.5).show(cap(170), tab="use", shop="shop").show(cap(170), tab="use", seconds=STILL_OPEN + 3)
    assert screen.bags["use"].count(CAP) == (0, 0)


def test_a_shop_counts_as_open_for_five_seconds_more():
    screen = Screen().show(cap(50)).show(shop="shop")
    screen.show(cap(50), seconds=STILL_OPEN - 0.5)
    assert screen.looks.seen("etc") == NOTHING
    assert screen.show(cap(50), seconds=2.0).looks.seen("etc") == ALL


# What was seen


def test_what_was_seen_of_a_tab():
    screen = Screen()
    assert screen.looks.seen("use") == NOTHING
    assert screen.show(tab="use", part=90).looks.seen("use") == PART
    assert screen.show(tab="use", part=TOP).looks.seen("use") == NOT_ITS_END
    assert screen.show(tab="use", part=END).looks.seen("use") == ALL
    at = screen.time
    assert screen.show(tab="use", part=END).looks.seen("use", at) == PART
    assert screen.show(tab="use", part=TOP).looks.seen("use", at) == ALL
    assert Screen().show(tab="use", part=WHOLE).looks.seen("use") == ALL


def test_places_are_what_the_rule_knows():
    screen, given = Screen(), []
    screen.bags["etc"].look = lambda time, part, places: given.append((time, part, places))
    screen.picture(cap(5), Slot(empty=True), PLAIN, UNSURE, UNDER_THE_HAND, cap(None), part=90)
    assert given == [(100.5, 90, [Thing(CAP, 5), EMPTY, UNNAMED, None, None, None] + [EMPTY] * 24)]


# The owner's recordings (private tests: they are skipped without them)


def play(name, until, part):
    """The tracker's bags after a stored recording, whose pictures go through the engine. `part`: what is in sight, where the reader does not tell."""
    path = data.recording_path(name)
    if not path.exists():
        pytest.skip("needs the project owner's recording")
    engine = leafpeek.Engine(frames=leafpeek.Replay(name), helpers=["gains"])
    bags = {tab: Bag(tab) for tab in ("equip", "use", "etc")}
    looks, told = Looks(bags), 0
    for entry in recording.read_entries(path):
        if entry["type"] != "frame" or entry["t"] > until:
            continue
        events = engine.process(Observation(entry["t"], replay.window_of(entry), replay.load_pixels(path, entry), None))
        state = engine.state
        values = {key: Value(plain(value.value), value.read_at, value.visible) for key, value in state.snapshot().items()}
        if "inventory" in values and "inventory_part" not in values:
            values["inventory_part"] = Value(part, values["inventory"].read_at, values["inventory"].visible)
        areas = {key: Area(**area) for key, area in areas_for_plugins(state.areas()).items()}
        looks.see(State(entry["t"], values, areas, picture_time=state.picture_time, new_picture_time=state.new_picture_time))
        for event in events:
            if event.kind == "item_gained" and (bag := bags.get(event.data["category"].lower())):
                bag.told(event.time, event.data["item"], event.data["count"])
                told += bag.tab == "equip"
    return bags, looks, told


@pytest.mark.owner_data  # reads the owner's recordings
def test_two_own_pieces_dropped_and_picked_up_again_are_no_gain():
    bags, looks, told = play("gains-bright-2", until=32.0, part=WHOLE)
    assert told == 2 and looks.seen("equip") == ALL
    assert {name: bags["equip"].count(name)[0] for name in ("Bronze Aroa Boots", "Forked Dagger")} == {"Bronze Aroa Boots": 0, "Forked Dagger": 0}
    assert all(bags["equip"].count(name) == (0, 0) for name in bags["equip"].names())
