"""What the host process asks a program that feeds it pictures to send, `leafpeek.engine.asking` (work item
2026-12-20-server-part-6a-sending-less-the-python, criteria 3, 11, 14 and 15): on the class alone, with the clock moved by the test."""

from __future__ import annotations

import threading

import pytest

from chrome_like import SENDERS, moved
from leafpeek.builtin.status_bar import StatusBar
from leafpeek.engine.analysis import corner
from leafpeek.engine.asking import Asking
from leafpeek.frames.parts import Parts
from parts_pictures import READERS, SIZE, WITH_A_DESCRIPTION, WITH_A_PLAYER_SHOP, places_of, scene
from parts_sender import Reads
from test_parts_reading import doubled, read

PANEL_OF = {reader.name: reader.panel for reader in READERS}
FIXED = {"every": 2, "at_most": 5, "under": 0.4, "strip_every": 30}
BASE = ("status_bar", "gain_messages", "minimap")
OPEN, LOADING = read(scene(BASE))[1], {}  # the areas of a picture with a status bar, and of one without any panel
SMALL = (640, 480)
START = {"status_bar": (0, 0)}


class Asked:
    """An `Asking` with a clock, and the last thing it asked for."""

    def __init__(self):
        self.asking, self.now, self.said, self.count = Asking(), 0.0, None, 0
        self.look()

    def look(self):
        """What it asks for now, or None when that is what it asked for last."""
        found = self.asking.current(self.now)
        if found is not None:
            self.said, self.count = found, self.count + 1
        return found

    def at(self, now):
        """Lets the time pass to `now`, looked at ten times a second as the host process does."""
        while self.now < now - 1e-9:
            self.now = min(now, round(self.now + 0.1, 6))
            self.look()

    @property
    def wish(self):
        return self.said["wish"]

    def picture(self, areas, size=SIZE):
        """A `P`, taken and read."""
        self.asking.taken("P", size)
        self.asking.seen(self.now, size, None, areas, PANEL_OF, set())
        return self.look()

    def whole(self, areas, size=SIZE, kind="whole"):
        self.asking.taken(kind)
        self.asking.seen(self.now, size, Parts(None, False, None), areas, PANEL_OF, set())
        return self.look()

    def part(self, areas, lost=(), places=None):
        """A part with the places asked for last."""
        self.asking.taken("part")
        places = self.asking.named(self.said["number"]) if places is None else places
        self.asking.seen(self.now, SIZE, Parts(None, False, places), areas, PANEL_OF, set(lost))
        return self.look()


# --- What it says of the picture (criterion 14)

def test_before_any_picture_it_knows_nothing_and_says_it_once():
    asked = Asked()
    assert asked.said == {"number": 1, "full": None, "scale": None, "bar": None, "places": [], "wish": None} | FIXED
    asked.at(30)
    assert asked.count == 1


def test_a_picture_without_a_status_bar_tells_its_size_only():
    asked = Asked()
    asked.picture(LOADING)
    assert asked.said == {"number": 2, "full": list(SIZE), "scale": None, "bar": None, "places": [], "wish": None} | FIXED
    asked.at(30)
    assert asked.count == 2  # with no scale only full-size pictures are sent, so no whole is wished


def test_a_picture_at_normal_size_gives_its_places_and_no_bar():
    asked = Asked()
    asked.picture(OPEN)
    assert (asked.said["scale"], asked.said["bar"]) == (1, None)
    assert sorted(asked.said["places"]) == sorted(map(list, places_of(OPEN, SIZE).values()))
    asked.picture(LOADING)
    assert (asked.said["full"], asked.said["scale"]) == (list(SIZE), 1) and asked.said["places"] == []


@pytest.mark.parametrize("start, browser", [((0, 0), False), ((0, 0), True), ((1, 1), True)], ids=["exact", "from a browser", "moved"])
def test_a_doubled_picture_gives_the_bar_and_the_places_in_halved_pixels(start, browser):
    full = doubled(scene(WITH_A_PLAYER_SHOP))
    if browser:
        full = SENDERS["windows"](moved(full, *start))
    size, asked = (full.shape[1], full.shape[0]), Asked()
    areas = read(full, browser=browser)[1]
    asked.picture(areas, size)
    halved = ((size[0] - start[1]) // 2, (size[1] - start[0]) // 2)
    left, top = corner(read(scene(WITH_A_PLAYER_SHOP))[1]["level_badge"])
    bar = [top - StatusBar.areas["level"].y, left - StatusBar.areas["level"].x]
    assert asked.said["scale"] == 2 and asked.said["bar"] == bar
    assert sorted(asked.said["places"]) == sorted(map(list, places_of(areas, halved).values()))
    for left, top, width, height in asked.said["places"]:
        assert left >= 0 and top >= 0 and width > 0 and height > 0 and left + width <= halved[0] and top + height <= halved[1]
    asked.picture(LOADING, size)
    assert (asked.said["scale"], asked.said["bar"], asked.said["places"]) == (2, bar, [])


def test_the_places_are_known_by_the_number_they_were_asked_with_for_eight_numbers():
    asked = Asked()
    asked.picture(OPEN)
    first, places = asked.said["number"], places_of(OPEN, SIZE)
    assert asked.asking.named(first) == places and asked.asking.named(first + 1) is None and asked.asking.named(1) is None
    described = read(scene(WITH_A_DESCRIPTION))[1]
    for number in range(7):
        assert asked.whole(OPEN if number % 2 else described)["number"] == first + 1 + number
    assert asked.asking.named(first) == places
    asked.whole(OPEN)
    assert asked.asking.named(first) is None and asked.asking.named(first + 1) is not None


def test_another_size_knows_no_scale_until_it_showed_a_status_bar():
    """Criterion 15. The places asked for with the size before are not for this one."""
    asked = Asked()
    asked.picture(OPEN)
    number = asked.said["number"]
    asked.asking.taken("P", SMALL)
    asked.look()
    assert (asked.said["full"], asked.said["scale"], asked.said["places"]) == (list(SMALL), None, []) and asked.asking.scale is None
    assert asked.asking.named(number) is None
    asked.asking.seen(asked.now, SIZE, Parts(None, False, None), OPEN, PANEL_OF, set())  # one of the old size that still waited
    assert asked.look() is None
    asked.picture(LOADING, SMALL)
    assert asked.said["scale"] is None
    asked.picture(LOADING)  # the first size again, which showed one before
    assert asked.said["scale"] == 1


def test_a_picture_that_waited_since_before_another_size_or_scale_says_nothing():
    asked = Asked()
    asked.picture(OPEN, SMALL)
    asked.picture(OPEN)
    shop = read(scene(WITH_A_PLAYER_SHOP))[1]
    asked.asking.seen(asked.now, SMALL, Parts(None, False, None), shop, PANEL_OF, set())
    assert asked.look() is None  # of the size before, whose interface is known as well
    asked.asking.seen(asked.now, SIZE, Parts((0, 0), True, None), shop, PANEL_OF, set())
    assert asked.look() is None  # halved, though the last full-size picture showed an interface at normal size


def test_a_full_size_picture_that_is_read_at_another_size_gives_no_places():
    """Without a status bar, a doubled picture is looked at as if its interface had its normal size."""
    full = doubled(scene(BASE))
    asked, size = Asked(), (full.shape[1], full.shape[0])
    asked.picture(read(full)[1], size)
    assert asked.said["scale"] == 2 and len(asked.said["places"]) == 3
    asked.picture({name: area for name, area in OPEN.items() if PANEL_OF[name] == "minimap"}, size)
    assert (asked.said["scale"], asked.said["places"]) == (2, [])


def test_only_the_last_sizes_are_kept():
    asked = Asked()
    for width in range(600, 700):
        asked.picture(OPEN, (width, 720))
    assert len(asked.asking._known) <= 8


def test_a_status_bar_that_is_read_before_the_picture_is_said_to_be_taken_waits():
    """The engine's thread can be faster than the one that hands the picture over: `still` holds it back."""
    asking = Asking()
    begun, read_it = threading.Event(), threading.Event()

    def engine():
        begun.set()
        asking.seen(0.0, SIZE, None, OPEN, PANEL_OF, set())
        read_it.set()

    thread = threading.Thread(target=engine)
    with asking.still():
        thread.start()
        assert begun.wait(10) and not read_it.is_set()
        asking.taken("P", SIZE)
    assert read_it.wait(10)
    thread.join()
    assert asking.scale == 1 and asking.current(0.0)["places"]


# --- Which panels it names (criteria 9 and 11)

def test_a_panel_is_named_until_it_is_lost_or_a_whole_is_without_it():
    asked, shop = Asked(), read(scene(WITH_A_PLAYER_SHOP))[1]
    asked.picture(shop)
    places = asked.asking.named(asked.said["number"])
    assert set(places) == set(WITH_A_PLAYER_SHOP)
    assert asked.part(shop) is None
    without = {name: area for name, area in shop.items() if PANEL_OF[name] != "inventory"}
    asked.part(without, {"inventory"})
    assert set(asked.asking.named(asked.said["number"])) == set(WITH_A_PLAYER_SHOP) - {"inventory"}
    asked.whole(shop)
    assert asked.asking.named(asked.said["number"]) == places
    asked.whole(OPEN)
    assert set(asked.asking.named(asked.said["number"])) == set(BASE)


def test_a_part_with_an_older_place_does_not_unname_a_panel_that_a_whole_has_shown_elsewhere():
    """A part can be on its way with the old place when the whole that shows the new one is read."""
    asked = Asked()
    shop, there = (read(scene(WITH_A_PLAYER_SHOP, **more))[1] for more in ({}, {"inventory_at": (1000, 200)}))
    asked.picture(shop)
    old = asked.asking.named(asked.said["number"])
    asked.whole(there)
    asked.part({name: area for name, area in shop.items() if PANEL_OF[name] != "inventory"}, {"inventory"}, old)
    assert asked.asking.named(asked.said["number"]) == places_of(there, SIZE) and asked.wish is None


def test_at_most_sixteen_panels_are_named():
    area = OPEN["level_badge"]
    areas = OPEN | {f"reader {n}": area for n in range(30)}
    asking = Asking()
    asking.taken("P", SIZE)
    asking.seen(0.0, SIZE, None, areas, PANEL_OF | {f"reader {n}": f"panel {n}" for n in range(30)}, set())
    places = asking.current(0.0)["places"]
    assert len(places) == 16 and all(list(place) in places for place in places_of(OPEN, SIZE).values())


# --- Wishes (criteria 3, 11 and 14)

def test_a_lost_panel_wishes_a_whole_once_in_two_seconds_however_often_it_is_lost():
    asked, shop = Asked(), read(scene(WITH_A_PLAYER_SHOP))[1]
    without = {name: area for name, area in shop.items() if PANEL_OF[name] != "inventory"}
    asked.picture(shop)
    numbers = []
    for step in range(60):  # it moves in every second picture, 0.1 seconds apart, and a whole follows at once
        asked.at(10 + step / 10)
        if step % 2:
            asked.whole(shop)
        else:
            asked.part(without, {"inventory"})
        if asked.wish and asked.wish["number"] not in numbers:
            assert asked.wish["for"] == "whole"
            numbers.append(asked.wish["number"])
    assert numbers == [1, 2, 3]  # in 6 seconds


def test_a_loss_soon_after_a_wish_is_wished_for_later_unless_a_whole_came():
    shop = read(scene(WITH_A_PLAYER_SHOP))[1]
    without = {name: area for name, area in shop.items() if PANEL_OF[name] != "inventory"}
    for came in (True, False):
        asked = Asked()
        asked.picture(shop)
        asked.part(without, {"inventory"})
        asked.at(0.5)
        asked.whole(shop)
        assert asked.wish is None
        asked.at(1)
        asked.part(without, {"inventory"})
        assert asked.wish is None
        if came:
            asked.whole(shop)
        asked.at(1.9)
        assert asked.wish is None
        asked.at(2)
        assert asked.wish == (None if came else {"number": 2, "for": "whole"})


def test_a_loss_that_is_read_after_the_next_whole_was_taken_is_met_by_it():
    asked, shop = Asked(), read(scene(WITH_A_PLAYER_SHOP))[1]
    without = {name: area for name, area in shop.items() if PANEL_OF[name] != "inventory"}
    asked.picture(shop)
    asked.part(without, {"inventory"})
    asked.whole(shop)
    asked.at(1)
    places = asked.asking.named(asked.said["number"])
    asked.asking.taken("part")
    asked.asking.taken("whole")
    asked.asking.seen(1, SIZE, Parts(None, False, places), without, PANEL_OF, {"inventory"})
    asked.asking.seen(1, SIZE, Parts(None, False, None), shop, PANEL_OF, set())
    asked.at(5)
    assert asked.wish is None


@pytest.mark.parametrize("met, by, not_by", [("whole", ("whole", "first", "P"), ("part",)), ("first", ("first", "P"), ("part", "whole")),
                                             ("P", ("P",), ("part", "whole", "first"))])
def test_a_wish_stands_until_it_is_met_with_a_new_number_every_ten_seconds(met, by, not_by):
    def wished():
        asked = Asked()
        asked.picture(OPEN)
        if met == "whole":
            asked.part({name: area for name, area in OPEN.items() if PANEL_OF[name] != "minimap"}, {"minimap"})
        else:
            asked.asking.refused("H" if met == "first" else "P", asked.now)
            asked.look()
        assert asked.wish == {"number": 1, "for": met}
        return asked

    asked = wished()
    for number in (1, 2, 3):
        asked.at(10 * number - 0.1)
        assert asked.wish == {"number": number, "for": met}
        for kind in not_by:
            asked.asking.taken(kind)
        if met != "whole":
            for _ in range(5):  # however many are refused meanwhile, a first whole among them
                asked.asking.refused("H", asked.now)
        asked.look()
        assert asked.wish == {"number": number, "for": met}
        asked.at(10 * number)
        assert asked.wish == {"number": number + 1, "for": met}
    for kind in by:
        asked = wished()
        asked.asking.taken(kind, SIZE if kind == "P" else None)
        asked.look()
        assert asked.wish is None


def test_a_stronger_wish_takes_the_place_of_a_weaker_one_and_never_the_other_way():
    asked = Asked()
    asked.picture(OPEN)
    without = {name: area for name, area in OPEN.items() if PANEL_OF[name] != "minimap"}
    asked.part(without, {"minimap"})
    assert asked.wish == {"number": 1, "for": "whole"}
    asked.asking.refused("H", asked.now)
    asked.look()
    assert asked.wish == {"number": 2, "for": "first"}
    asked.asking.refused("P", asked.now)
    asked.look()
    assert asked.wish == {"number": 3, "for": "P"}
    asked.asking.refused("H", asked.now)
    asked.at(5)
    assert asked.wish == {"number": 3, "for": "P"}


def test_a_refused_message_wishes_a_full_size_picture_while_no_scale_is_known():
    asked = Asked()
    asked.asking.refused("H", 0.0)
    asked.look()
    assert asked.wish == {"number": 1, "for": "P"}
    asked.picture(LOADING)
    assert asked.wish is None


def test_a_status_bar_that_stays_away_wishes_wholes_and_later_full_size_pictures():
    """Criterion 14: last seen at 0 seconds, wholes without it at 1, 3 and 5; then a `P` each time one is wished."""
    asked = Asked()
    asked.picture(OPEN)
    for now in (1, 3):
        asked.at(now)
        assert asked.wish is None or now == 3
        asked.whole(LOADING)
        assert asked.wish["for"] == "whole"
    asked.at(4.9)
    assert asked.wish["for"] == "whole"
    asked.at(5)
    asked.whole(LOADING)
    assert asked.wish["for"] == "P"
    for wait in (10, 20, 40, 60, 60):
        asked.picture(LOADING)
        began = asked.now
        while asked.now < began + wait - 0.15:
            asked.at(asked.now + 0.1)
            if asked.wish:
                assert asked.wish["for"] == "whole"
                asked.whole(LOADING)
        asked.at(began + wait)
        assert asked.wish["for"] == "P", wait
    asked.picture(OPEN)
    asked.at(asked.now + 100)
    assert asked.wish is None


def test_a_status_bar_that_comes_back_in_time_wishes_no_full_size_picture():
    asked = Asked()
    asked.picture(OPEN)
    for now, areas in ((1, LOADING), (3, LOADING), (4, OPEN), (5, LOADING), (8, LOADING)):
        asked.at(now)
        asked.whole(areas)
        assert asked.wish is None if areas is OPEN else asked.wish is None or asked.wish["for"] == "whole"
    asked.at(9)
    asked.whole(LOADING)
    assert asked.wish["for"] == "P"


def test_a_status_bar_that_came_back_starts_the_waiting_anew():
    asked = Asked()
    asked.picture(OPEN)
    asked.at(5)
    asked.whole(LOADING)
    assert asked.wish["for"] == "P"
    asked.picture(OPEN)
    for now in (8, 9.9):
        asked.at(now)
        asked.whole(LOADING)
        assert asked.wish is None or asked.wish["for"] == "whole"
    asked.at(10)
    asked.whole(LOADING)
    assert asked.wish["for"] == "P"  # 5 seconds after it was seen last, as the first time


def test_a_full_size_picture_without_a_status_bar_wishes_no_other_at_once():
    asked = Asked()
    asked.picture(OPEN)
    asked.at(6)
    asked.picture(LOADING)
    assert asked.wish["for"] == "whole"


def test_a_wish_for_a_full_size_picture_that_is_met_late_does_not_lengthen_the_wait_for_the_next():
    asked = Asked()
    asked.picture(OPEN)
    asked.at(5)
    asked.whole(LOADING)
    for now in range(6, 30, 2):
        asked.at(now)
        asked.whole(LOADING)
        assert asked.wish["for"] == "P"
    asked.picture(LOADING)
    asked.at(asked.now + 9.9)
    assert asked.wish["for"] == "whole"
    asked.at(asked.now + 0.1)
    assert asked.wish["for"] == "P"


def test_a_whole_that_was_still_waiting_when_the_full_size_picture_was_taken_wishes_no_second_one():
    asked = Asked()
    asked.picture(OPEN)
    asked.at(5)
    asked.whole(LOADING)
    number = asked.wish["number"]
    asked.asking.taken("P", SIZE)
    for areas, parts in ((LOADING, Parts(None, False, None)), (LOADING, None)):  # read only now, the older one first
        asked.asking.seen(asked.now, SIZE, parts, areas, PANEL_OF, set())
        asked.look()
        assert asked.wish is None or asked.wish["for"] == "whole" and asked.wish["number"] == number + 1


def test_a_full_size_picture_that_was_taken_and_never_read_does_not_end_the_wishes():
    """The engine drops the oldest of the pictures that wait."""
    asked = Asked()
    asked.picture(OPEN)
    asked.at(5)
    asked.whole(LOADING)
    asked.asking.taken("P", SIZE)
    asked.at(6)
    asked.whole(LOADING)
    asked.at(15.9)
    assert asked.wish["for"] == "whole"
    asked.at(16)
    assert asked.wish["for"] == "P"


# --- A check strip that disagreed (criterion 7)

def test_after_a_disagreement_only_full_size_pictures_are_asked_for_until_the_process_ends():
    asked = Asked()
    asked.picture(OPEN)
    number = asked.said["number"]
    asked.asking.disagreed(asked.now)
    asked.look()
    assert (asked.said["scale"], asked.said["bar"], asked.said["places"], asked.wish["for"]) == (None, None, [], "P")
    assert asked.asking.named(number) is None and asked.asking.scale is None
    for size in (SIZE, SMALL):
        asked.picture(OPEN, size)
        assert (asked.said["scale"], asked.said["places"], asked.wish) == (None, [], None)


# --- A check strip that showed the interface at normal size (criterion 7)

def test_a_changed_interface_forgets_that_window_size_alone_and_wishes_a_full_size_picture():
    asked = Asked()
    asked.picture(OPEN, SMALL)
    asked.picture(OPEN)
    number = asked.said["number"]
    assert asked.asking.resized(asked.now)
    asked.look()
    assert (asked.said["scale"], asked.said["places"], asked.wish["for"]) == (None, [], "P") and asked.asking.named(number) is None
    asked.picture(LOADING)
    assert (asked.said["scale"], asked.wish) == (None, None)  # it waits for one that shows a status bar
    asked.at(60)
    assert asked.wish is None
    asked.picture(LOADING, SMALL)
    assert asked.said["scale"] == 1
    asked.picture(OPEN)
    assert asked.said["scale"] == 1


def test_the_interface_may_change_again_after_a_full_size_picture_at_normal_size_of_that_window():
    double, large = read(doubled(scene(BASE)))[1], (2 * SIZE[0], 2 * SIZE[1])
    normal = read(scene(BASE, size=large))[1]
    asked = Asked()
    asked.picture(double, large)
    for _ in range(3):
        assert asked.asking.resized(asked.now)
        asked.picture(normal, large)
        asked.picture(double, large)
        assert asked.said["scale"] == 2
    assert asked.asking.resized(asked.now)
    asked.picture(OPEN)  # one of another window size settles nothing
    asked.picture(double, large)
    assert not asked.asking.resized(asked.now)


def test_each_window_size_has_its_own_change():
    double, large = read(doubled(scene(BASE)))[1], (2 * SIZE[0], 2 * SIZE[1])
    asked = Asked()
    asked.picture(double, large)
    assert asked.asking.resized(asked.now)
    asked.picture(OPEN)
    assert asked.asking.resized(asked.now)


def test_a_changed_interface_ends_the_wait_for_a_status_bar_that_was_away():
    """A halved picture of an interface at normal size shows no status bar, so it is often away before the strip comes. The full-size picture that
    is then taken and still waits for the engine must not be followed by wishes that belong to the old size."""
    asked = Asked()
    asked.picture(OPEN)
    asked.at(5)
    asked.whole(LOADING)
    asked.picture(LOADING)
    assert asked.asking._away and asked.asking._tries == 1 and asked.asking._due == 15
    asked.at(8)
    assert asked.asking.resized(asked.now)
    assert asked.asking._tries == 0  # nothing that is asked for shows this one: the next status bar sets it to 0 too
    asked.look()
    assert asked.wish["for"] == "P"
    asked.asking.taken("P", SIZE)
    for now in (9, 14, 20):  # a `whole` would be wished at once, and a `P` at 15
        asked.at(now)
        assert asked.wish is None, now


def test_a_changed_interface_forgets_a_whole_that_was_still_to_be_wished():
    """Only the field shows it: the full-size picture that is wished instead would end this wish too, when it is taken."""
    asked = Asked()
    asked.picture(OPEN)
    for now in (1, 1.5):  # the second loss comes too soon after the first one's wish
        asked.at(now)
        asked.whole(OPEN)
        asked.part(OPEN, lost=[next(iter(asked.asking.named(asked.said["number"])))])
    assert asked.asking._want_whole
    assert asked.asking.resized(asked.now) and not asked.asking._want_whole


def test_before_any_picture_no_interface_can_have_changed():
    assert not Asking().resized(0.0)


# --- The engine tells it

def test_an_engine_says_what_it_found_and_what_it_lost_in_each_picture():
    asking = Asking()
    reads = Reads(asking=asking)
    asking.taken("P", SIZE)
    reads.show(scene(WITH_A_PLAYER_SHOP), "P")
    first = asking.current(reads.now)
    assert asking.named(first["number"]) == reads.named() and first["wish"] is None
    reads.show(scene(BASE), "part")
    then = asking.current(reads.now)
    assert set(asking.named(then["number"])) == set(BASE) and then["wish"] == {"number": 1, "for": "whole"}
