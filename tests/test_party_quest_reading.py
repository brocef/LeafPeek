"""What the inventory says of an item that looks like others, and how the mouse on it names it: Party Quester's items (docs/items.md, "Pictures
that several items share"), on the owner's captures and on made pictures."""

from __future__ import annotations

import json

import numpy as np
import pytest
from chrome_like import STARTS, analysed, starts, systems, through_browser
from kept_pictures import cleared
from party_quest import AT, CUTS, DUST, DUST_LIKE, LAST, bare, captured, dust, put, shown, slot_at
from test_inventory import write_count
from test_learning import made, taught

from leafpeek.builtin import inventory, slots
from leafpeek.engine.analysis import analyse
from leafpeek.engine.learning import name_learned
from leafpeek.tables import icons, items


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
    assert json.loads((tmp_path / "seen.json").read_text())["pictures"][slots.fingerprint(shown(DUST))]["other"] == "Iron Ore"
    learned = LearnedPictures(tmp_path)
    learned.refresh()
    pixels, readings, areas = analysed(through_browser(put(bare(), 12, dust())), [inventory.EXTENSION], STARTS[0])
    assert readings["inventory"].value.slots[12].could_be == DUST_LIKE
    assert said(name_learned(pixels, readings, areas, learned)["inventory"].value.slots[12]) == (None, None, ())


assert AT and slot_at  # used by the tests of the mouse below
