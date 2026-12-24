"""A picture that several items share gives no name (docs/items.md, "Pictures that several items share"), on made pictures."""

from __future__ import annotations

import pytest
from chrome_like import starts
from kept_pictures import cleared
from test_inventory import read
from test_learning import AREAS, CLOSED, art, inventory_with, read_from_browser, screen, taught

from leafpeek.builtin import inventory, slots
from leafpeek.builtin.descriptions import Description
from leafpeek.builtin.inventory import Inventory, Slot
from leafpeek.builtin.shop import Shop, ShopItem
from leafpeek.engine.learning import OFTEN, Learner
from leafpeek.extend import Reading
from leafpeek.tables import icons, items
from leafpeek.tables.seen import LearnedPictures, SeenItems

PIECES = ["Old Map Piece (1/4)", "Old Map Piece (2/4)"]  # both have the picture of Torn Ledger Pages
SLOTS = ((10, 50), (46, 50), (10, 84))  # of the inventory in `picture`, and of it in the window
BOX = (400, 0)  # where the descriptions' area begins


def shipped(name):
    """The fingerprint and picture that come with LeafPeek for this item."""
    fingerprint = next(f for f, n in items._pictures().items() if n == name)
    kept = dict(zip(*items._kept()))
    return fingerprint, cleared(kept[fingerprint])


def picture(*shown, described=None):
    """The inventory's slots with these pictures, and a description's picture beside them."""
    pixels = screen(described=described)
    for (x, y), one in zip(SLOTS, shown):
        pixels[y:y + 32, x:x + 32] = one
    return pixels


def over(slot):
    """The place of a description whose mouse points into the middle of this slot."""
    from leafpeek.builtin.descriptions import _points

    x, y = _points((0, 0))[0]
    return SLOTS[slot][0] + 16 - x - BOX[0], SLOTS[slot][1] + 25 - y - BOX[1], 90, 14


def names(learner, pixels, tab="etc", described=None, slot=0, times=1, before=None, at_edge=False):
    """The slots' names after some pictures. `described`: the name of the description over this slot. The description's place says only
    where the mouse is, so its picture is put where the learner looks for it from there."""
    place = over(slot)
    if described is not None:
        x, y = BOX[0] + place[0] + 4, BOX[1] + place[1] + 20
        large, pixels = pixels[20:84, 404:468].copy(), pixels.copy()
        pixels[y:y + 64, x:x + 64] = large
        assert y > SLOTS[2][1] + 32  # it lies over no slot
    readings = {"inventory": Reading.of(Inventory(tab, tuple(before or (Slot(place=(*at, 32, 32)) for at in SLOTS)), None)), "shop": CLOSED,
                "descriptions": Reading.of((Description(described, place=place, at_edge=at_edge),)) if described else CLOSED}
    for _ in range(times):
        done, _ = learner.complete(pixels, readings, AREAS)
    return [slot.name for slot in done["inventory"].value.slots]


# ----------------------------------------------------------------------------------------------------------------- the rule


@pytest.mark.parametrize("name, tab, given", [
    ("Torn Ledger Pages", "etc", False), ("Old Map Piece (1/4)", "etc", False), ("Apple", "use", False), ("Safety Charm", "cash", False),
    ("Unagi", "use", True), ("Unagi", "etc", False), ("Unagi", None, False),  # Rina's Unagi Special, an Etc item, has the same picture
    ("Mithril Maul", "equip", True), ("Dark Master Sergeant", "equip", True), ("Dark Master Sergeant", "deco", False),
    ("Red Potion", "use", True), ("Red Potion", None, True), ("Leaf", "etc", True),
    ("Odd Leaf", "etc", True), ("Odd Leaf", None, True)])  # not in the tables
def test_when_a_picture_s_name_counts(name, tab, given):
    assert icons.name_in_tab(name, tab) == (name if given else None)


def test_a_curly_apostrophe_is_no_other_item():
    fragment = "Zelya's Map Fragment"  # it has the picture of Torn Ledger Pages
    assert icons.name_in_tab(fragment, "etc") is None
    assert icons.same_picture("Torn Ledger Pages", fragment) and icons.same_picture("Unagi", "Rina's Unagi Special")
    assert not icons.same_picture("Iron Ore", "Gold Ore") and not icons.same_picture("Odd Leaf", "Iron Ore")


@pytest.mark.parametrize("damaged", [None, b"not json", b'{"names": {}}', b'{"names": {}, "pictures": 5}', b'{"names": {}, "pictures": [["a"]]}', b'{"names": {}, "pictures": [5]}'])
def test_without_the_list_names_are_given_as_before(damaged, tmp_path, monkeypatch):
    if damaged is not None:
        (tmp_path / "shared-icons.json").write_bytes(damaged)
    monkeypatch.setattr(icons, "FILE", tmp_path / "shared-icons.json")
    icons._groups.cache_clear()
    try:
        assert icons.name_in_tab("Torn Ledger Pages", "etc") == "Torn Ledger Pages"
    finally:
        icons._groups.cache_clear()


def test_every_picture_of_the_list_belongs_to_different_items_of_the_table():
    groups = {frozenset(group) for group in icons._groups().values()}
    assert len(groups) > 100
    for group in groups:
        assert len({items.by_id(i).name for i in group if items.by_id(i)}) > 1


# ------------------------------------------------------------------------------------------------------- the inventory's reader


@pytest.mark.parametrize("name, tab, given", [("Torn Ledger Pages", "etc", False), ("Unagi", "use", True), ("Unagi", "etc", False), ("Iron Ore", "etc", True)])
def test_a_shipped_picture_in_the_inventory(name, tab, given):
    slot = read(inventory_with(shipped(name)[1], tab=tab)).value.slots[12]
    assert slot.name == (name if given else None) and not slot.empty
    assert slot.covered is (None if given else False)  # in plain view, and not named


@starts
def test_a_shipped_picture_in_a_browser_s_picture(tmp_path, start):
    pixels = inventory_with(shipped("Torn Ledger Pages")[1], shipped("Pure Water")[1], tab="etc")
    alone, after = read_from_browser(pixels, taught(tmp_path), start)
    assert [s.name for s in alone[:2]] == [s.name for s in after[:2]] == [None, "Pure Water"]


# --------------------------------------------------------------------------------------------------------------- learned names


def test_a_learned_picture_of_an_item_that_shares_it_gives_no_name(tmp_path):
    learner = Learner(SeenItems(tmp_path))
    shown = art(1)
    learner.seen.picture(slots.fingerprint(shown), shown, "Rina's Unagi Special")
    assert names(learner, picture(shown), "etc")[0] == "Rina's Unagi Special" and names(learner, picture(shown), "use")[0] is None
    other = art(2)
    learner.seen.picture(slots.fingerprint(other), other, PIECES[0])
    under = other.copy()
    under[14:] = slots.cooled(other[14:])
    assert names(learner, picture(other, under), "etc")[:2] == [None, None]


@starts
def test_a_learned_picture_of_an_item_that_shares_it_gives_no_name_in_a_browser_s_picture(tmp_path, start):
    from test_learning import made

    learned = taught(tmp_path, (made(1), PIECES[0]), (made(2), "Odd Leaf"))
    assert [s.name for s in read_from_browser(inventory_with(made(1), made(2)), learned, start)[1][:2]] == [None, "Odd Leaf"]


# ----------------------------------------------------------------------------------------------------- the slot under the mouse


@pytest.mark.parametrize("own", [True, False])
def test_a_description_names_the_slot_under_the_mouse_and_no_other(tmp_path, own):
    """Two slots with one picture, a shipped or a made one: only the one under the mouse, from its second picture on, and only as long as
    the description shows."""
    learner = Learner(SeenItems(tmp_path))
    shown = art(3) if own else shipped("Torn Ledger Pages")[1]
    plain, pointed = picture(shown, shown), picture(shown, shown, described=shown)
    assert names(learner, plain)[:2] == [None, None]
    assert names(learner, pointed, described=PIECES[0], slot=1)[:2] == [None, None]
    assert names(learner, pointed, described=PIECES[0], slot=1)[:2] == [None, PIECES[0]]
    assert names(learner, pointed, described=PIECES[1], slot=0)[:2] == [None, None]  # it may be one picture behind the mouse
    assert names(learner, pointed, described=PIECES[1], slot=0)[:2] == [PIECES[1], None]
    assert names(learner, plain)[:2] == [None, None]


def test_the_hand_over_the_slot_does_not_matter_when_it_was_seen_before(tmp_path):
    learner, shown = Learner(SeenItems(tmp_path)), art(3)
    names(learner, picture(shown))
    covered = shown.copy()
    covered[4:30, 10:30] = slots.HAND[0]
    assert names(learner, picture(covered, described=shown), described=PIECES[0], times=2)[0] == PIECES[0]


def test_a_description_that_does_not_belong_to_the_slot_names_nothing(tmp_path):
    learner, shown = Learner(SeenItems(tmp_path)), art(3)
    names(learner, picture(shown, art(4)))
    assert names(learner, picture(shown, art(4), described=art(4)), described=PIECES[0], slot=0, times=3)[0] is None  # another picture
    learner = Learner(SeenItems(tmp_path / "other"))
    names(learner, picture(shown, art(4)))
    assert names(learner, picture(shown, art(4), described=shown), described=PIECES[0], slot=0, times=3, at_edge=True)[0] is None  # moved away


# ------------------------------------------------------------------------------------------------------------- contradictions


def test_a_description_that_contradicts_a_shipped_name_takes_it_away(tmp_path):
    learner, (_, ore) = Learner(SeenItems(tmp_path)), shipped("Iron Ore")
    named = [Slot("Iron Ore", 6, 4010001, place=(*at, 32, 32)) for at in SLOTS[:2]]
    assert names(learner, picture(ore, ore), before=named) == ["Iron Ore"] * 2
    assert names(learner, picture(ore, ore, described=ore), described="Gold Ore", before=named, times=3) == ["Gold Ore", None]
    assert names(learner, picture(ore, ore), before=named) == [None, None]
    learner.seen.save()
    assert names(Learner(SeenItems(tmp_path)), picture(ore, ore), before=named) == [None, None]


@pytest.mark.parametrize("described, tab", [("Iron Ore", "etc"), ("Rina's Unagi Special", "etc")])
def test_a_description_that_agrees_takes_nothing_away(tmp_path, described, tab):
    """The second one shares its picture with Unagi, a Use item, which the list knows: Unagi keeps its name in its own tab."""
    learner, (fingerprint, own) = Learner(SeenItems(tmp_path)), shipped("Iron Ore" if described == "Iron Ore" else "Unagi")
    names(learner, picture(own), tab)
    names(learner, picture(own, described=own), tab, described=described, times=4)
    assert not learner.seen.doubted and learner.seen.named(fingerprint) is None


def test_a_shop_s_row_that_contradicts_a_shipped_name_takes_it_away(tmp_path):
    learner, (_, ore) = Learner(SeenItems(tmp_path)), shipped("Iron Ore")
    named = [Slot("Iron Ore", 6, 4010001, place=(*SLOTS[0], 32, 32))]
    for name, left in (("Iron Ore", ["Iron Ore"]), ("Gold Ore", [None])):
        readings = {"inventory": CLOSED, "shop": Reading.of(Shop((ShopItem(name, 5, place=(10, 50, 199, 36)),), (), "etc", False, None)), "descriptions": CLOSED}
        for _ in range(OFTEN):
            learner.complete(screen(in_shop=ore), readings, AREAS)
        assert names(learner, picture(ore), before=named) == left


@starts
def test_a_name_taken_away_is_not_given_in_a_browser_s_picture_either(tmp_path, start):
    seen, (fingerprint, ore) = SeenItems(tmp_path), shipped("Topaz Ore")
    pixels = inventory_with(ore)
    learned = LearnedPictures(tmp_path)
    assert read_from_browser(pixels, learned, start)[1][0].name == "Topaz Ore"
    seen.picture(fingerprint, None, "Gold Ore")
    seen.save()
    learned.refresh()
    assert read_from_browser(pixels, learned, start)[1][0].name is None
