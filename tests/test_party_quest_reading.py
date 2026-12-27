"""What the inventory says of an item that looks like others, and how the mouse on it names it: Party Quester's items (docs/items.md, "Pictures
that several items share"), on the owner's captures and on made pictures."""

from __future__ import annotations

import json

import numpy as np
import pytest
from chrome_like import STARTS, analysed, starts, systems, through_browser
from kept_pictures import cleared
from conftest import make_window
from party_quest import CUTS, DUST, DUST_LIKE, LAST, OWNER, bare, captured, described_at, dust, put, shown, slot_at, with_hand
from test_descriptions_browser import long_name
from test_inventory import write_count
from test_learning import made, taught

from leafpeek import extend
from leafpeek.builtin import descriptions, inventory, slots
from leafpeek.builtin.descriptions import Description
from leafpeek.engine.analysis import ReadArea, analyse
from leafpeek.engine.learning import Learner, Pointing, name_learned
from leafpeek.extend import Reading
from leafpeek.tables import icons, items
from leafpeek.tables.seen import SeenItems


def read(pixels, start=None, system="mac"):
    if start is None:
        return analyse(pixels, [inventory.EXTENSION])["inventory"].value.slots
    return analysed(through_browser(pixels, *start, system=system), [inventory.EXTENSION], start)[1]["inventory"].value.slots


def said(slot):
    return slot.name, slot.count, slot.could_be


# ------------------------------------------------------------------------------------------------------------- which names


@pytest.mark.parametrize("name, tab, names", [
    (DUST, "etc", DUST_LIKE), ("Fairy Dust", "etc", DUST_LIKE), (DUST, "use", ("Blessing of the Shining Flower",)),
    ("Coupon", "etc", ("Coupon", "Ticket to Ellinia (Basic)")),
    ("Pass", "etc", ("Pass", "Ticket to Construction Site B1", "Ticket to Construction Site B2", "Ticket to Construction Site B3")),
    ("Iron Ore", "etc", ()), ("Odd Leaf", "etc", ())])
def test_the_names_that_an_item_with_a_shared_picture_can_have(name, tab, names):
    assert icons.could_be(name, tab) == names


# --------------------------------------------------------------------------------------------------------------- the captures


@pytest.mark.parametrize("cut, found", [("174125", (None, None, ())), ("174133", (None, 2, DUST_LIKE)), ("174140", (None, 2, DUST_LIKE))])
def test_the_captured_dust(cut, found):
    slot = read(captured(cut))[LAST]
    assert said(slot) == found and not slot.empty


@systems
@pytest.mark.parametrize("cut, found", [("174125", (None, None, ())), ("174133", (None, 2, DUST_LIKE)), ("174140", (None, 2, DUST_LIKE))])
def test_the_captured_dust_from_a_browser(cut, found, system):
    assert said(read(captured(cut), STARTS[0], system)[LAST]) == found


@starts
def test_the_dust_from_a_browser_wherever_the_picture_begins(start):
    assert said(read(captured("174140"), start)[LAST]) == (None, 2, DUST_LIKE)


@pytest.mark.parametrize("cut", CUTS)
def test_nothing_else_there_is_taken_for_the_dust(cut):
    assert not any(slot.could_be for slot in read(captured(cut))[20:LAST])
    assert not any(slot.could_be for slot in read(captured(cut), STARTS[0])[20:LAST])


def test_the_shipped_picture_of_the_dust_has_no_number():
    assert slots.fingerprint(shown(DUST)) == slots.fingerprint(dust())
    assert np.array_equal(shown(DUST), cleared(shown(DUST)))


def test_a_slot_says_whether_it_is_covered_as_before():
    """A name that it can have is not its name, so what was said of a slot without one still holds."""
    pixels = put(bare(), 12, shown(DUST))
    slot = read(pixels)[12]
    assert slot.covered is False and slot.could_be == DUST_LIKE and slot.count is None


def test_a_named_slot_and_an_empty_one_have_no_other_names():
    found = read(put(bare(), 12, shown("Iron Ore")))
    assert (found[12].name, found[12].could_be) == ("Iron Ore", ()) and found[0].empty and found[0].could_be == ()


# ------------------------------------------------------------------------------------------- pictures at several places in the slot


PLACES = [(down, across) for down in range(-2, 2) for across in range(-1, 2)]


@pytest.fixture
def tickets(monkeypatch):
    """Two made pictures in place of the Coupon's and the Pass's, each at every place in the range."""
    prints, kept, named = list(items._kept()[0]), list(items._kept()[1]), dict(items._pictures())
    for seed, name in ((21, "Coupon"), (22, "Pass")):
        for down, across in PLACES:
            picture = moved(made(seed), down, across)
            named[slots.fingerprint(picture)] = name
            prints.append(slots.fingerprint(picture))
            kept.append(picture)
    caches = (items._kept_cooled, items._kept_sent, items.picture_known)
    monkeypatch.setattr(items, "_kept", lambda table=(tuple(prints), np.array(kept, np.uint8)): table)
    monkeypatch.setattr(items, "_pictures", lambda: named)
    for cache in caches:
        cache.cache_clear()
    yield
    monkeypatch.undo()
    for cache in caches:
        cache.cache_clear()


def moved(picture, down, across):
    out = np.full_like(picture, slots.EMPTY)
    inside = picture[4:24, 8:28]
    out[4 + down:24 + down, 8 + across:28 + across] = inside
    return out


@pytest.mark.usefixtures("tickets")
@pytest.mark.parametrize("seed, name", [(21, "Coupon"), (22, "Pass")])
def test_an_item_is_known_at_each_place_where_its_picture_can_lie(seed, name):
    """In a browser's pictures the same item a pixel further is no other item that would leave the slot in doubt."""
    for at in PLACES:
        picture = moved(made(seed), *at)
        write_count(picture, "15")
        pixels = put(bare(), 12, picture)
        assert said(read(pixels)[12]) == (None, 15, icons.could_be(name, "etc")), at
        assert said(read(pixels, STARTS[0])[12]) == (None, 15, icons.could_be(name, "etc")), at


def test_without_its_picture_an_item_gets_neither_names_nor_a_number():
    assert items.picture_known(DUST) and not items.picture_known("Coupon") and not items.picture_known("Pass")
    slot = read(put(bare(), 12, made(21)))[12]
    assert said(slot) == (None, None, ()) and not slot.empty


# --------------------------------------------------------------------------------------------------------------- learned pictures


@starts
def test_a_learned_coupon_says_what_it_can_be_in_a_browser_s_picture(tmp_path, start):
    picture = made(21)
    write_count(picture, "15")
    learned = taught(tmp_path, (made(21), "Coupon"))
    pixels, readings, areas = analysed(through_browser(put(bare(), 12, picture), *start), [inventory.EXTENSION], start)
    slot = name_learned(pixels, readings, areas, learned)["inventory"].value.slots[12]
    assert said(slot) == (None, 15, icons.could_be("Coupon", "etc")) and slot.covered is False


def test_a_picture_that_another_item_was_seen_to_have_says_no_more_what_it_can_be(tmp_path):
    """The list of shared pictures is then not whole, so its names are not either."""
    from leafpeek.tables.seen import LearnedPictures, SeenItems

    seen = SeenItems(tmp_path)
    seen.picture(slots.fingerprint(shown(DUST)), None, "Iron Ore")
    seen.save()
    assert json.loads((tmp_path / "seen.json").read_text(encoding="utf-8"))["pictures"][slots.fingerprint(shown(DUST))]["other"] == "Iron Ore"
    learned = LearnedPictures(tmp_path)
    learned.refresh()
    pixels, readings, areas = analysed(through_browser(put(bare(), 12, dust())), [inventory.EXTENSION], STARTS[0])
    assert readings["inventory"].value.slots[12].could_be == DUST_LIKE
    assert said(name_learned(pixels, readings, areas, learned)["inventory"].value.slots[12]) == (None, None, ())


def test_a_picture_in_doubt_says_no_more_what_it_can_be_in_the_game_s_own_pictures_either(tmp_path):
    seen = SeenItems(tmp_path)
    seen.picture(slots.fingerprint(shown(DUST)), None, "Iron Ore")
    areas, pixels = {}, put(bare(), 12, dust())
    readings = analyse(pixels, [inventory.EXTENSION], areas)
    assert readings["inventory"].value.slots[12].could_be == DUST_LIKE
    slot = Learner(seen).complete(pixels, readings, areas)[0]["inventory"].value.slots[12]
    assert said(slot) == (None, None, ()) and not slot.empty


def nearly(picture, pixels):
    """The picture with so many pixels changed in the part by which items are told apart."""
    out, part = picture.copy(), np.argwhere((picture[4:18, 12:28] != slots.EMPTY).any(-1))[:pixels]
    for row, column in part:
        out[4 + row, 12 + column] = (out[4 + row, 12 + column].astype(int) + 128) % 256
    return out


def test_a_learned_picture_as_near_as_the_shipped_one_leaves_a_browser_s_slot_in_doubt(tmp_path):
    learned = taught(tmp_path, (nearly(shown(DUST), 8), "Odd Leaf"))
    pixels, readings, areas = analysed(through_browser(put(bare(), 12, dust())), [inventory.EXTENSION], STARTS[0])
    assert readings["inventory"].value.slots[12].could_be == DUST_LIKE
    assert said(name_learned(pixels, readings, areas, learned)["inventory"].value.slots[12]) == (None, None, ())


def test_two_pictures_that_nobody_has_a_name_for_are_not_one_item():
    """Learned pictures have no name in the shipped table: two of them that are near each other are two items."""
    one, two = made(21), nearly(made(21), 8)
    for pictures, found in (((one, two), None), ((one, made(22)), "a")):
        sets = [(("a", "b"), np.array(pictures), np.array(pictures))]
        nearest = items._clearly_nearest([items._off(sets[0][1], one)], items.SAME, sets)
        assert (nearest and nearest[0]) == found


# ------------------------------------------------------------------------------------------------- the mouse on it, from a browser


class Share:
    """A browser's pictures of the inventory, one after another, with what the engine makes of them."""

    def __init__(self, start=STARTS[0], system="mac"):
        self.pointing, self.start, self.system, self.seeds = Pointing(), start, system, 0

    def look(self, pixels, mouse=None, name=DUST, at_edge=False, again=False, again_not_looked_for=()):
        """The slots. `mouse`: where it points in the picture, with the description of this name beside it."""
        self.seeds += 1
        seen, readings, areas = analysed(through_browser(pixels, *self.start, system=self.system, seed=self.seeds), [inventory.EXTENSION], self.start)
        readings["descriptions"] = Reading.none("not_open")
        if mouse is not None:
            (x, y), (down, across) = described_at(mouse), self.start
            readings["descriptions"] = Reading.of((Description(name, place=(0, 0, 90, 14), at_edge=at_edge),))
            areas["descriptions"] = ReadArea(2 * x + across, 2 * y + down, 960, 760, "", 2, down, across, True)
        for left_out in again_not_looked_for:
            readings[left_out] = Reading.none("not_looked_for")
            areas.pop(left_out, None)
        return self.pointing.name(seen, readings, areas, again)["inventory"].value

    def slots(self, *args, **more):
        return self.look(*args, **more).slots


def on(number, across=16, down=12):
    """A place in this slot at which the higher one of the mouse's two points lies in the slot above."""
    x, y = slot_at(number)
    return x + across, y + down


def bag(**things):
    """`bag(s12=(DUST, "12"))`: an inventory with these pictures and numbers."""
    pixels = bare()
    for place, (name, count) in things.items():
        picture = cleared(shown(name))
        write_count(picture, count)
        pixels = put(pixels, int(place[1:]), picture)
    return pixels


@systems
@starts
def test_the_mouse_on_the_dust_names_it_from_the_second_new_picture_on(system, start):
    share, pixels = Share(start, system), bag(s12=(DUST, "12"), s13=("Iron Ore", "5"))
    assert said(share.slots(pixels)[12]) == (None, 12, DUST_LIKE)
    pointed = with_hand(pixels, on(12))
    assert share.slots(pointed, on(12))[12].name is None
    found = share.slots(pointed, on(12))
    assert (found[12].name, found[12].id, found[12].could_be, found[12].covered) == (DUST, 4001024, (), None)
    assert found[13].name == "Iron Ore" and share.slots(pointed, on(12))[12].name == DUST
    assert said(share.slots(pixels)[12]) == (None, 12, DUST_LIKE)  # the description has gone


def test_a_picture_sent_again_is_no_second_look():
    share, pixels = Share(), bag(s12=(DUST, "12"))
    share.look(pixels)
    assert [share.slots(pixels, on(12), again=again)[12].name for again in (False, True, True, False, True)] == [None, None, None, DUST, DUST]


@systems
def test_the_captured_dust_under_the_hand_is_named_by_what_was_seen_before(system):
    """36 of its pixels are off there, where 30 may be, so it has no `could_be` while the mouse is on it."""
    share, mouse = Share(system=system), on(LAST, 20, 20)
    share.look(captured("174140"))
    hidden = captured("174125")
    assert said(share.slots(hidden)[LAST]) == (None, None, ())
    assert [share.slots(hidden, mouse)[LAST].name for _ in range(2)] == [None, DUST]
    assert share.slots(hidden, mouse)[LAST].count == 2


@pytest.mark.parametrize("form", ["open", "pointing"])
@pytest.mark.parametrize("across, down", [(4, 4), (16, 4), (28, 4), (4, 16), (16, 16), (28, 16), (4, 28), (16, 28), (28, 28)])
def test_wherever_the_hand_points_in_the_slot_it_is_named_and_its_number_never_read_short(form, across, down):
    share, pixels, mouse = Share(), bag(s12=(DUST, "12"), s7=("Iron Ore", "5")), on(12, across, down)
    share.look(pixels)
    share.look(with_hand(pixels, mouse, form), mouse)
    slot = share.slots(with_hand(pixels, mouse, form), mouse)[12]
    assert slot.name == DUST and slot.count in (12, None)


def test_with_the_tab_opened_under_the_hand_no_slot_is_named():
    """The dust that the hand hides was never seen, and the Pollen under the higher one of the two points would be the only slot that fits."""
    share, mouse = Share(), on(LAST, 20, 12)
    pixels = put(captured("174125"), LAST - 5, dust())
    assert slot_at(LAST - 5)[1] <= mouse[1] - OWNER < slot_at(LAST - 5)[1] + 32
    for _ in range(4):
        found = share.slots(pixels, mouse)
        assert found[LAST].name is found[LAST - 5].name is None and found[LAST - 5].could_be == DUST_LIKE


EMPTIED = np.full((slots.SIZE, slots.SIZE, 3), slots.EMPTY, np.uint8)


@systems
@pytest.mark.parametrize("before", [EMPTIED, cleared(shown("Iron Ore"))], ids=["empty", "another item"])
@pytest.mark.parametrize("hand_first", [False, True])
def test_dust_that_came_to_a_slot_under_the_hand_does_not_name_the_one_above(before, hand_first, system):
    """The Pollen above it would be the only one that fits, were the slot still taken for what it showed before."""
    share, mouse = Share(system=system), on(LAST, 20, 12)
    share.look(put(put(captured("174140"), LAST - 5, dust()), LAST, before))
    pixels = put(captured("174125"), LAST - 5, dust())
    if hand_first:
        share.look(pixels)
    for _ in range(4):
        found = share.slots(pixels, mouse)
        assert found[LAST].name is found[LAST - 5].name is None


def own_looks(tmp_path, *looks):
    """The slots of the last of these pictures of the game itself, each three times. A look: the picture, and where the mouse is, or None without a
    description."""
    learner = Learner(SeenItems(tmp_path))
    for pixels, mouse in looks:
        areas, pixels = {}, np.pad(pixels, ((0, 100), (0, 300), (0, 0)))
        if mouse is not None:
            x, y = described_at(mouse)
            pixels[y + 20:y + 84, x + 4:x + 68] = shown(DUST).repeat(2, 0).repeat(2, 1)
        readings = analyse(pixels, [inventory.EXTENSION], areas)
        readings["descriptions"] = Reading.none("not_open")
        if mouse is not None:
            readings["descriptions"] = Reading.of((Description(DUST, place=(0, 0, 90, 14)),))
            areas["descriptions"] = ReadArea(x, y, 480, 380, "")
        for _ in range(3):
            done, _ = learner.complete(pixels, readings, areas)
    return done["inventory"].value.slots


@pytest.mark.parametrize("before", [{}, {"s12": ("Iron Ore", "5")}])
@pytest.mark.parametrize("form", ["open", "pointing", "closed"])
def test_in_the_game_s_own_pictures_the_one_above_is_not_named_either(tmp_path, form, before):
    mouse = on(12)
    hidden = with_hand(bag(s7=(DUST, "3"), s12=(DUST, "12")), mouse, form)
    found = own_looks(tmp_path, (bag(s7=(DUST, "3"), **before), None), (hidden, None), (hidden, mouse))
    assert found[7].name is found[12].name is None


def test_in_the_game_s_own_pictures_the_hand_that_comes_before_the_description_loses_no_name(tmp_path):
    pixels = bag(s12=(DUST, "12"))
    hidden = with_hand(pixels, on(12))
    assert own_looks(tmp_path, (pixels, None), (hidden, None), (hidden, on(12)))[12].name == DUST


@pytest.mark.parametrize("down", [0, 2, 4, 6, 12])
@pytest.mark.parametrize("seen_before", [True, False])
def test_the_edge_of_the_hand_over_an_unknown_item_above_leaves_no_doubt(tmp_path, down, seen_before):
    """The hand reaches some rows above the place it points at. It leaves the part of the slot above free by which items are told apart."""
    mouse, pixels = on(12, 16, down), put(bag(s12=(DUST, "12")), 7, made(3))
    hidden = with_hand(pixels, mouse)
    assert own_looks(tmp_path, (pixels, None), (hidden, mouse))[12].name == DUST
    share = Share()
    share.look(pixels)
    if not seen_before:  # what lies above came there with the hand near it
        share = Share()
        share.look(bag(s12=(DUST, "12")))
    assert [share.slots(hidden, mouse)[12].name for _ in range(2)] == [None, DUST]


def test_an_unknown_item_in_plain_view_above_it_is_in_no_doubt():
    """LeafPeek knows few of the Etc tab's pictures, so there is one above it more often than not. In plain view it cannot be the dust."""
    share, pixels = Share(), put(bag(s12=(DUST, "12")), 7, made(3))
    share.look(pixels)
    assert [share.slots(with_hand(pixels, on(12)), on(12))[12].name for _ in range(2)] == [None, DUST]


def test_an_item_that_fills_its_slot_is_none_that_the_hand_hides():
    """In a browser's pictures the black outline of the item above the captured dust blurs into the slot's frame, so that nobody says that it is in
    plain view. But only the hand can cover the item that the mouse is on."""
    share = Share()
    above = share.slots(captured("174140"))[LAST - 5]
    assert said(above) == (None, None, ()) and above.covered is None
    share = Share()  # it was not seen without a description
    pixels = captured("174140")
    assert [share.slots(pixels, on(LAST))[LAST].name for _ in range(2)] == [None, DUST]


def test_what_a_description_covers_is_not_taken_for_another_item():
    """The dust under the box of the description of the item before it, then under the hand, with a Pollen above it."""
    share, pixels = Share(), put(captured("174125"), LAST - 5, dust())
    covered = pixels.copy()
    x, y = slot_at(LAST)
    covered[y - 1:y + 33, x - 1:x + 33] = np.clip(0.3 * covered[y - 1:y + 33, x - 1:x + 33] + (58, 14, 12), 0, 255)
    share.look(covered, on(22), name="Screw")
    for _ in range(3):
        assert not any(slot.name == DUST for slot in share.slots(pixels, on(LAST)))


@pytest.mark.parametrize("things, name, at_edge", [
    ({"s12": (DUST, "12"), "s7": (DUST, "3")}, DUST, False),  # both slots fit
    ({"s12": (DUST, "12")}, "Iron Ore", False),  # it cannot be that
    ({"s12": (DUST, "12")}, DUST, True),  # the description was moved from the edge
    ({"s13": (DUST, "12")}, DUST, False)])  # the mouse is on an empty slot
def test_when_it_is_not_sure_no_slot_is_named(things, name, at_edge):
    share, pixels = Share(), bag(**things)
    share.look(pixels)
    for _ in range(3):
        assert not any(slot.name for slot in share.slots(pixels, on(12), name=name, at_edge=at_edge))


def test_another_name_begins_anew():
    share, pixels = Share(), bag(s12=(DUST, "12"))
    names = [share.slots(pixels, on(12), name=name)[12].name for name in (DUST, "Glowing Pollen", "Glowing Pollen", DUST, DUST)]
    assert names == [None, None, "Glowing Pollen", None, DUST]


@pytest.mark.parametrize("between", ["closed", "tab", "scrolled"])
def test_what_was_seen_before_the_window_showed_something_else_is_forgotten(between):
    share, pixels, mouse = Share(), put(captured("174140"), LAST - 5, cleared(shown("Iron Ore"))), on(LAST, 20, 20)
    hidden = put(captured("174125"), LAST - 5, cleared(shown("Iron Ore")))
    share.look(pixels)
    if between == "closed":
        share.pointing.name(np.zeros((8, 8, 3), np.uint8), {"inventory": Reading.none("not_open")}, {})
    elif between == "tab":
        share.look(bare("use"))
    else:  # several slots show another item, and the hidden one can too
        for number, name in ((10, "Gold Ore"), (11, "Opal Ore")):
            hidden = put(hidden, number, cleared(shown(name)))
    assert [share.slots(hidden, mouse)[LAST].name for _ in range(3)] == [None] * 3


def test_one_other_slot_that_changes_makes_nothing_forgotten():
    """Such as an item picked up while the hand is on the dust. Scrolling changes several."""
    share, mouse = Share(), on(LAST, 20, 20)
    share.look(captured("174140"))
    hidden = put(captured("174125"), 10, cleared(shown("Gold Ore")))
    assert [share.slots(hidden, mouse)[LAST].name for _ in range(2)] == [None, DUST]


def test_a_description_that_a_part_of_a_picture_left_out_is_still_there():
    share, pixels = Share(), bag(s12=(DUST, "12"))
    share.look(pixels, on(12))
    assert share.slots(pixels, again_not_looked_for=("descriptions",))[12].name == DUST


def test_the_readings_given_are_not_changed_and_the_game_s_own_pictures_are_left_alone():
    pointing, readings, areas = Pointing(), {}, {}
    pixels = bag(s12=(DUST, "12"))
    readings.update(analyse(pixels, [inventory.EXTENSION], areas))
    (x, y) = described_at(on(12))
    readings["descriptions"], areas["descriptions"] = Reading.of((Description(DUST, place=(0, 0, 90, 14)),)), ReadArea(x, y, 480, 380, "")
    before = readings["inventory"]
    for _ in range(3):
        assert pointing.name(pixels, readings, areas)["inventory"] is before


@systems
def test_the_engine_names_it_with_the_description_and_the_hand_drawn(system):
    """Everything drawn as the game draws it, sent as Chrome sends it, and read by the engine."""
    letters = "windows" if system == "windows" else "crossover"
    pixels = np.pad(bag(s12=(DUST, "12"), s7=("Iron Ore", "5"), s17=("Opal Ore", "3")), ((0, 100), (0, 300), (0, 0)))
    pixels[(pixels == 90).all(-1)] = 0  # the grey round the window has the box's colours
    with extend._reading_as(False, letters):
        described = with_hand(long_name(DUST, 282, at=described_at(on(12)), pixels=pixels.copy()), on(12))
    pointing, found = Pointing(), []
    for n, one in enumerate((pixels, described, described)):
        seen, readings, areas = analysed(through_browser(one, system=system, seed=n), [inventory.EXTENSION, descriptions.EXTENSION], STARTS[0], letters)
        value = pointing.name(seen, readings, areas, font_set=letters)["inventory"].value.slots[12]
        found.append((value.name, value.count))
        if n:
            assert [(one.name, one.at_edge) for one in readings["descriptions"].value] == [(DUST, False)]
    assert found == [(None, 12), (None, None), (DUST, None)]  # the hand lies beside the number, which could go on under it


def test_the_engine_uses_it_for_a_browser_s_pictures_alone(monkeypatch):
    from leafpeek.engine import loop
    from leafpeek.engine.inputs import Observation, PushInput

    given = []
    monkeypatch.setattr(loop.Pointing, "name", lambda self, pixels, readings, areas, again, font_set: given.append(again) or readings)
    pixels = np.pad(bare(), ((0, 100), (0, 300), (0, 0)))
    for browser in (False, True):
        engine = loop.Engine(PushInput(), browser=browser)
        engine.process(Observation(1.0, make_window(), pixels, None))
        engine.process(Observation(1.5, make_window(), pixels, None, again=True))
        engine.stop()
    assert given == [False, True]
