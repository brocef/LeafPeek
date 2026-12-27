"""A picture that several items share gives no name (docs/items.md, "Pictures that several items share"), on made pictures."""

from __future__ import annotations

import json

import numpy as np
import pytest
from chrome_like import starts
from kept_pictures import cleared
from test_inventory import read, write_count
from test_learning import AREAS, CLOSED, art, inventory_with, read_from_browser, screen, taught

from leafpeek.builtin import inventory, slots
from leafpeek.builtin.descriptions import Description
from leafpeek.builtin.inventory import Inventory, Slot
from leafpeek.builtin.shop import Shop, ShopItem
from leafpeek.engine.learning import OFTEN, Learner
from leafpeek.extend import Reading
from leafpeek.tables import icons, items
from leafpeek.tables import seen as seen_module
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


def names(*args, **more):
    """The slots' names after some pictures (`seen`)."""
    return [slot.name for slot in seen(*args, **more)]


def seen(learner, pixels, tab="etc", described=None, slot=0, times=1, before=None, at_edge=False, place=None):
    """The slots after some pictures. `described`: the name of the description over this slot. The description's place says only
    where the mouse is, so its picture is put where the learner looks for it from there."""
    place = place or over(slot)
    if described is not None:
        x, y = BOX[0] + place[0] + 4, BOX[1] + place[1] + 20
        large, pixels = pixels[20:84, 404:468].copy(), pixels.copy()
        pixels[y:y + 64, x:x + 64] = large
        assert y > SLOTS[2][1] + 32  # it lies over no slot
    readings = {"inventory": Reading.of(Inventory(tab, tuple(before or (Slot(place=(*at, 32, 32)) for at in SLOTS)), None)), "shop": CLOSED,
                "descriptions": Reading.of((Description(described, place=place, at_edge=at_edge),)) if described else CLOSED}
    for _ in range(times):
        done, _ = learner.complete(pixels, readings, AREAS)
    return done["inventory"].value.slots


# ----------------------------------------------------------------------------------------------------------------- the rule


@pytest.mark.parametrize("name, tab, given", [
    ("Torn Ledger Pages", "etc", False), ("Old Map Piece (1/4)", "etc", False), ("Apple", "use", False), ("Safety Charm", "cash", False),
    ("Unagi", "use", True), ("Unagi", "etc", False), ("Unagi", None, False),  # Rina's Unagi Special, an Etc item, has the same picture
    ("Mithril Maul", "equip", True), ("Dark Master Sergeant", "equip", True), ("Dark Master Sergeant", "deco", False),
    ("Black High Tops", "deco", True), ("Black High Tops", "equip", False),  # Dark Trigger, which is not the Cash Shop's, has the same picture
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


@starts
def test_a_name_taken_away_is_not_given_by_the_picture_learned_before_the_tables_had_it(tmp_path, monkeypatch, start):
    """Its picture was learned in play. A later LeafPeek has the fingerprint, and not the picture itself, so the learned one is still compared."""
    from test_learning import made

    taught(tmp_path, (made(1), "Leaf"), (made(2), "Odd Leaf"))
    fingerprint = slots.fingerprint(made(1))
    own = dict(items._pictures()) | {fingerprint: "Leaf"}
    monkeypatch.setattr(items, "_pictures", lambda: own)
    pixels = inventory_with(made(1), made(2))
    learned = LearnedPictures(tmp_path)
    learned.refresh()
    assert [s.name for s in read_from_browser(pixels, learned, start)[1][:2]] == ["Leaf", "Odd Leaf"] and learned.named(fingerprint) == "Leaf"
    seen_items = SeenItems(tmp_path)
    seen_items.picture(fingerprint, None, "Gold Ore")
    seen_items.save()
    learned.refresh()
    assert learned.doubted == {"Leaf"} and fingerprint in learned.fingerprints and learned.named(fingerprint) is None
    alone, after = read_from_browser(pixels, learned, start)
    assert [s.name for s in after[:2]] == [None, "Odd Leaf"] and alone[0].name is None


@pytest.mark.parametrize("described", ["Iron 0re", "Gold O...", "Hat Accuracy Scroll: Lesser"])
def test_only_a_whole_name_of_the_tables_takes_a_name_away(tmp_path, described):
    """A misread name, a shortened one, and a scroll, whose picture others share."""
    learner, (fingerprint, ore) = Learner(SeenItems(tmp_path)), shipped("Iron Ore")
    names(learner, picture(ore))
    names(learner, picture(ore, described=ore), described=described, times=4)
    learner.seen.picture(fingerprint, None, described if "Scroll" not in described else None)
    assert not learner.seen.doubted


def test_a_name_taken_away_says_why_and_comes_back_when_the_reason_is_gone(tmp_path, monkeypatch, caplog):
    seen_items, (fingerprint, _) = SeenItems(tmp_path), shipped("Iron Ore")
    with caplog.at_level("INFO", "leafpeek"):
        for _ in range(3):
            seen_items.picture(fingerprint, None, "Gold Ore")
    assert [r.getMessage() for r in caplog.records if "Iron Ore" in r.getMessage() and "Gold Ore" in r.getMessage()] == [caplog.records[0].getMessage()]
    seen_items.save()
    assert json.loads((tmp_path / "seen.json").read_text(encoding="utf-8"))["pictures"][fingerprint]["other"] == "Gold Ore"
    learned = LearnedPictures(tmp_path)
    learned.refresh()
    assert SeenItems(tmp_path).doubted == learned.doubted == {"Iron Ore"}
    own = dict(items._pictures()) | {fingerprint: "Gold Ore"}  # a later LeafPeek has the picture under the other name
    monkeypatch.setattr(items, "_pictures", lambda: own)
    learned = LearnedPictures(tmp_path)
    learned.refresh()
    assert not SeenItems(tmp_path).doubted and not learned.doubted


def test_a_picture_that_was_shared_before_it_came_with_leafpeek_takes_no_name_away(tmp_path):
    """Its entry does not say which items had it."""
    fingerprint = shipped("Iron Ore")[0]
    (tmp_path / "seen.json").write_text(json.dumps({"names": {}, "pictures": {fingerprint: {"name": None, "shared": True, "first_seen": "2026-12-01"}}}), encoding="utf-8")
    seen_items = SeenItems(tmp_path)
    assert not seen_items.doubted
    seen_items.picture(fingerprint, None, "Gold Ore")
    assert seen_items.doubted == {"Iron Ore"}


def test_the_kinds_of_apostrophe_are_no_contradiction(tmp_path, monkeypatch):
    seen_items, (fingerprint, _) = SeenItems(tmp_path), shipped("Fire Boar's Tooth")
    curly = dict(items._pictures()) | {fingerprint: "Fire Boar\u2019s Tooth"}
    monkeypatch.setattr(items, "_pictures", lambda: curly)
    seen_items.picture(fingerprint, None, "Fire Boar's Tooth")
    assert not seen_items.doubted


def test_a_description_counts_only_when_two_pictures_in_a_row_have_it(tmp_path):
    learner, shown = Learner(SeenItems(tmp_path)), art(3)
    plain, pointed = picture(shown), picture(shown, described=shown)
    names(learner, plain)
    assert names(learner, pointed, described=PIECES[0])[0] is None
    names(learner, plain, times=20)
    assert names(learner, pointed, described=PIECES[0])[0] is None
    learner.complete(plain, {"inventory": CLOSED, "shop": CLOSED, "descriptions": CLOSED}, AREAS)  # the inventory is closed for one picture
    assert names(learner, pointed, described=PIECES[0], times=2) == [None if n else PIECES[0] for n in range(3)]
    learner.complete(plain, {"inventory": CLOSED, "shop": CLOSED, "descriptions": CLOSED}, AREAS)
    assert names(learner, pointed, described=PIECES[0])[0] is None


def test_a_mouse_that_could_be_on_two_slots_names_neither(tmp_path):
    learner, shown = Learner(SeenItems(tmp_path)), art(3)
    both = SLOTS[0][0] + 16 + 6 - BOX[0], SLOTS[2][1] + 5 + 36, 90, 14  # one point is in the upper slot and the other in the lower one
    pixels = picture(shown, art(4), shown, described=shown)
    assert names(learner, pixels, described=PIECES[0], place=both, times=3) == [None] * 3
    pixels = picture(shown, art(4), art(5), described=shown)
    assert names(learner, pixels, described=PIECES[0], place=both, times=3)[0] == PIECES[0]


def test_no_slot_is_named_while_the_hand_hides_another_that_the_mouse_can_be_on(tmp_path):
    """The lower slot was never seen without the hand, as when the tab was opened under it. It holds the item, and the upper one only looks like it."""
    both = SLOTS[0][0] + 16 + 6 - BOX[0], SLOTS[2][1] + 5 + 36, 90, 14
    hidden = art(3)
    hidden[8:26, 6:24] = slots.HAND[0]
    pixels = picture(art(3), art(4), hidden, described=art(3))
    learner = Learner(SeenItems(tmp_path))
    assert names(learner, pixels, described=PIECES[0], place=both, times=3) == [None] * 3
    names(learner, picture(art(3), art(4), hidden))  # the hand alone, before the description comes
    assert names(learner, pixels, described=PIECES[0], place=both, times=3) == [None] * 3
    names(learner, picture(art(3), art(4), art(6)))  # another item lay there, which the hand may have changed for this one since
    assert names(learner, pixels, described=PIECES[0], place=both, times=3) == [None] * 3
    names(learner, picture(art(3), art(4), art(3)))  # the same picture in both
    assert names(learner, pixels, described=PIECES[0], place=both, times=3) == [None] * 3
    names(learner, picture(art(3), art(4), art(6)))
    assert names(learner, picture(art(3), art(4), art(6), described=art(3)), described=PIECES[0], place=both, times=3)[0] == PIECES[0]  # in sight


def test_what_a_slot_showed_is_forgotten_when_it_is_empty_or_another_tab_is_open(tmp_path):
    learner, shown = Learner(SeenItems(tmp_path)), art(3)
    hidden = np.full((32, 32, 3), slots.HAND[0], np.uint8)
    covered = picture(hidden, described=shown)
    names(learner, picture(shown))
    assert names(learner, covered, tab="use", described=PIECES[0], times=3)[0] is None  # another tab
    assert names(learner, covered, described=PIECES[0], times=3)[0] == PIECES[0]
    empty = [Slot(empty=True, place=(*at, 32, 32)) for at in SLOTS]
    names(learner, picture(np.full((32, 32, 3), slots.EMPTY, np.uint8)), before=empty)
    assert names(learner, covered, described=PIECES[0], times=3)[0] is None


def test_a_count_under_a_cooldown_s_band_is_read_in_the_slot_under_the_mouse(tmp_path):
    learner, shown = Learner(SeenItems(tmp_path)), art(3)
    write_count(shown, "44")
    band = shown.copy()
    band[8:] = slots.cooled(shown[8:])
    names(learner, picture(shown))
    slot = seen(learner, picture(band, described=shown), described=PIECES[0], times=2)[0]
    assert (slot.name, slot.count) == (PIECES[0], 44)


def test_a_shortened_name_in_a_shop_names_no_picture(tmp_path):
    learner, shown = Learner(SeenItems(tmp_path)), art(3)
    readings = {"inventory": CLOSED, "shop": Reading.of(Shop((ShopItem("Odd Lea...", 5, place=(10, 50, 199, 36)),), (), "etc", False, None)), "descriptions": CLOSED}
    for _ in range(OFTEN):
        learner.complete(screen(in_shop=shown), readings, AREAS)
    assert learner.seen.named(slots.fingerprint(shown)) is None


def test_a_learned_picture_of_two_items_that_are_known_to_share_it_keeps_its_name(tmp_path):
    """Elixir goes in the Use tab and Arcon's Blood in the Etc tab, so the tab says which it is."""
    learner, shown = Learner(SeenItems(tmp_path)), art(3)
    for name in ("Elixir", "Arcon's Blood"):
        learner.seen.picture(slots.fingerprint(shown), shown, name)
    assert names(learner, picture(shown), "use")[0] == "Elixir" and names(learner, picture(shown), "etc")[0] is None
    learner.seen.picture(slots.fingerprint(shown), shown, "Red Potion")
    assert names(learner, picture(shown), "use")[0] is None


def test_a_contradicted_name_without_a_picture_file_is_read_once(tmp_path, monkeypatch):
    fingerprint = next(f for f, n in items._pictures().items() if n == "Meba")
    assert not items.shipped(fingerprint)
    seen_items = SeenItems(tmp_path)
    seen_items.picture(fingerprint, None, "Gold Ore")
    seen_items.save()
    learned, read = LearnedPictures(tmp_path), []
    monkeypatch.setattr(seen_module, "_check", lambda kept: read.append(1))
    for _ in range(3):
        learned.refresh()
    assert read == [1] and learned.doubted == {"Meba"}
