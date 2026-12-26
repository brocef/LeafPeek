"""Learning new items, on made pictures and on a recording with the table of pictures left out."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import cv2
import numpy as np
import pytest
from chrome_like import analysed, starts, through_browser

from leafpeek.builtin import descriptions, inventory, pointer, shop, slots
from leafpeek.builtin.descriptions import Description
from leafpeek.builtin.inventory import Inventory, Slot
from leafpeek.builtin.shop import Shop, ShopItem
from leafpeek.engine.analysis import ReadArea, analyse
from leafpeek.engine.inputs import Observation
from leafpeek.engine.learning import FRAME, OFTEN, Learner, name_learned
from leafpeek.engine.loop import Engine
from leafpeek.engine.state import Event
from leafpeek.extend import Reading
from leafpeek.frames import data, pictures
from leafpeek.tables import items
from leafpeek.tables.seen import LearnedPictures, SeenItems

RECORDING = data.recording_path("auto-session-20261204-105026")
CLOSED = Reading.none("not_open")
AREAS = {name: ReadArea(x, 0, 170, 276, "") for name, x in (("inventory", 0), ("shop", 200), ("descriptions", 400))}


def art(seed):
    picture = np.full((slots.SIZE, slots.SIZE, 3), slots.EMPTY, np.uint8)
    picture[4:26, 6:28] = np.random.default_rng(seed).integers(0, 200, (22, 22, 3))
    return picture


def screen(in_inventory=None, in_shop=None, described=None):
    pixels = np.full((400, 800, 3), FRAME, np.uint8)
    if in_inventory is not None:
        pixels[50:82, 10:42] = in_inventory
    if in_shop is not None:
        pixels[40:90, 200:260] = slots.EMPTY
        pixels[52:84, 212:244] = in_shop
    if described is not None:
        pixels[20:84, 404:468] = described.repeat(2, 0).repeat(2, 1)
    return pixels


def look(learner, pixels, inventory=False, sold=None, described=None, times=OFTEN, areas=AREAS, descriptions=None):
    """The inventory's only slot after some pictures, and all that was new. `descriptions`, when given, is the descriptions reading."""
    readings = {"inventory": Reading.of(Inventory("use", (Slot(place=(10, 50, 32, 32)),), None)) if inventory else CLOSED,
                "shop": Reading.of(Shop((ShopItem(sold, 5, place=(10, 50, 199, 36)),), (), "use", False, None)) if sold else CLOSED,
                "descriptions": Reading.of((Description(described, place=(0, 0, 90, 14)),)) if described else CLOSED}
    if descriptions is not None:
        readings["descriptions"] = descriptions
    new = []
    for _ in range(times):
        done, found = learner.complete(pixels, readings, areas)
        new += found
    return done["inventory"].value.slots[0].name if inventory else None, new


def test_a_picture_beside_a_name_in_a_shop_is_known_in_the_inventory(tmp_path):
    learner = Learner(SeenItems(tmp_path))
    assert look(learner, screen(in_shop=art(1)), sold="Odd Leaf") == (None, [{"item": "Odd Leaf", "category": None, "seen_in": "shop"}])
    assert look(learner, screen(in_inventory=art(1)), inventory=True, times=1) == ("Odd Leaf", [])
    learner.seen.save()
    assert look(Learner(SeenItems(tmp_path)), screen(in_inventory=art(1)), inventory=True, times=1) == ("Odd Leaf", [])


def test_a_slot_given_a_learned_name_no_longer_says_whether_it_is_covered(tmp_path):
    item = art(6)
    under = item.copy()
    under[14:] = slots.cooled(item[14:])
    under[12:14] = np.round((item[12:14].astype(float) + under[14:16].astype(float)) / 2)
    learner = Learner(SeenItems(tmp_path))
    learner.seen.picture(slots.fingerprint(item), item, "Odd Leaf")
    for shown in (item, under):  # named by its picture, and under a cooldown's band
        readings = {"inventory": Reading.of(Inventory("use", (Slot(place=(10, 50, 32, 32), covered=False),), None)), "shop": CLOSED, "descriptions": CLOSED}
        slot = learner.complete(screen(in_inventory=shown), readings, AREAS)[0]["inventory"].value.slots[0]
        assert (slot.name, slot.covered) == ("Odd Leaf", None)


def lower_doubled(pixels):
    """At double size with its 2 x 2 blocks starting one row down, as a browser once sent it."""
    doubled = pixels.repeat(2, 0).repeat(2, 1)
    return np.concatenate([doubled[:1], doubled])


def test_items_are_learned_from_a_doubled_picture_whose_blocks_start_a_row_down(tmp_path):
    areas = {name: ReadArea(2 * a.x, 2 * a.y + 1, 2 * a.width, 2 * a.height, "", 2, 1, 0) for name, a in AREAS.items()}
    learner = Learner(SeenItems(tmp_path))  # learned at normal size, so a picture cut one row off would not be recognised
    assert look(learner, screen(in_shop=art(1)), sold="Odd Leaf")[1] == [{"item": "Odd Leaf", "category": None, "seen_in": "shop"}]
    assert look(learner, lower_doubled(screen(in_inventory=art(1))), inventory=True, times=1, areas=areas) == ("Odd Leaf", [])


@pytest.mark.parametrize("described_first", [True, False])
def test_an_unknown_item_is_recorded_once_and_gets_its_name_from_its_description(tmp_path, described_first):
    learner = Learner(SeenItems(tmp_path))
    point = lambda: look(learner, screen(in_inventory=art(2), described=art(2)), inventory=True, described="Odd Leaf", times=2)
    if described_first:
        point()
    else:
        assert look(learner, screen(in_inventory=art(2)), inventory=True, times=9) == (None, [])
        point()
    assert look(learner, screen(in_inventory=art(2)), inventory=True) == ("Odd Leaf", [])
    assert len(list(learner.seen.pictures())) == 1 and learner.seen.unnamed() == []


def darkened(colour, times):
    return np.round(np.array(colour, float) * times).astype(np.uint8)


def reaching_over_its_frame(pixels):
    """Like Cranberry Sauce: its black outline over the slot's left frame, its shadow over the frame below."""
    pixels[59:65, 9] = 0
    pixels[82, 13:30] = darkened(FRAME, 0.6)
    return pixels


def test_an_item_with_a_see_through_edge_that_reaches_over_its_frame_is_learned_from_its_description(tmp_path):
    """The see-through pixel darkens the slot's colour in the inventory, and the description's own colour in the description;
    it is left out of the comparison, and the outline and shadow over the frame are not a cover."""
    item, large = art(4), art(4)
    item[8, 12] = darkened(slots.EMPTY, 0.87)
    large[8, 12] = darkened(FRAME, 0.87)
    learner = Learner(SeenItems(tmp_path))
    assert look(learner, reaching_over_its_frame(screen(in_inventory=item)), inventory=True, times=9) == (None, [])
    look(learner, reaching_over_its_frame(screen(in_inventory=item, described=large)), inventory=True, described="Odd Leaf", times=2)
    assert look(learner, reaching_over_its_frame(screen(in_inventory=item)), inventory=True) == ("Odd Leaf", [])


def test_a_pointer_over_the_frame_is_still_a_cover(tmp_path):
    learner, pixels = Learner(SeenItems(tmp_path)), reaching_over_its_frame(screen(in_inventory=art(3)))
    pixels[56:64, 12:18] = slots.HAND[0]  # the hand inside the slot; only its black outline is on the frame, which alone would pass
    look(learner, pixels, inventory=True)
    assert not list(learner.seen.pictures())


def test_a_picture_under_a_cooldown_is_not_kept_and_a_learned_one_is_named_under_it(tmp_path):
    """A cooldown's band moves as it runs, so a picture under it is never kept; one learned without it is named under it."""
    item = art(6)
    under = item.copy()
    under[14:] = slots.cooled(item[14:])
    under[12:14] = np.round((item[12:14].astype(float) + under[14:16].astype(float)) / 2)
    learner = Learner(SeenItems(tmp_path))
    assert look(learner, screen(in_inventory=under), inventory=True, times=OFTEN * 3) == (None, [])
    assert not list(learner.seen.pictures())
    learner.seen.picture(slots.fingerprint(item), item, "Odd Leaf")
    assert look(learner, screen(in_inventory=under), inventory=True, times=1) == ("Odd Leaf", [])


def test_a_covered_item_is_not_recorded(tmp_path):
    learner, pixels = Learner(SeenItems(tmp_path)), screen(in_inventory=art(3))
    pixels[40:70, 30:60] = 9  # a window
    look(learner, pixels, inventory=True)
    assert not list(learner.seen.pictures())


@pytest.mark.parametrize("reason, recorded", [("covered", False), ("not_open", True)])
def test_no_picture_is_recorded_while_a_description_is_covered(tmp_path, reason, recorded):
    """With a description shown whose dot the pointer covers, the pointer is on an item, so no slot's picture is learned."""
    learner = Learner(SeenItems(tmp_path))
    look(learner, screen(in_inventory=art(3)), inventory=True, descriptions=Reading.none(reason))
    assert bool(list(learner.seen.pictures())) is recorded


def test_a_picture_of_two_items_gets_no_name(tmp_path):
    learner = Learner(SeenItems(tmp_path))
    for name in ("Odd Leaf", "Other Leaf"):
        look(learner, screen(in_shop=art(4)), sold=name)
    assert look(learner, screen(in_inventory=art(4)), inventory=True)[0] is None


def test_a_description_whose_picture_was_covered_is_looked_at_again(tmp_path):
    learner = Learner(SeenItems(tmp_path))
    look(learner, screen(in_inventory=art(2)), inventory=True)
    pixels = screen(in_inventory=art(2), described=art(2))
    covered = pixels.copy()
    covered[20:60, 404:468] = 7
    look(learner, covered, inventory=True, described="Odd Leaf")
    assert look(learner, screen(in_inventory=art(2)), inventory=True)[0] is None
    look(learner, pixels, inventory=True, described="Odd Leaf", times=1)
    assert look(learner, screen(in_inventory=art(2)), inventory=True)[0] == "Odd Leaf"


def test_a_list_that_cannot_be_read_is_left_alone(tmp_path):
    (tmp_path / "seen.json").mkdir()
    assert Engine(learn=tmp_path)._learner is None and (tmp_path / "seen.json").is_dir()


def test_the_engine_reads_on_when_nothing_can_be_learned(tmp_path, monkeypatch):
    engine = Engine(learn=tmp_path)
    monkeypatch.setattr(Learner, "complete", lambda *_: 1 / 0)
    engine._game.observe = lambda *_, **__: []
    assert engine.process(Observation(0.0, None, np.zeros((768, 1366, 3), np.uint8), None)) == []


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.skipif(not RECORDING.exists(), reason="needs the project owner's recordings")
def test_no_item_of_a_recording_is_learned_wrongly(tmp_path, monkeypatch):
    known = dict(items._pictures())
    monkeypatch.setattr(items, "_pictures", lambda: {})
    learner = Learner(SeenItems(tmp_path))
    for n in range(200, 830):
        areas, pixels = {}, cv2.imread(str(RECORDING / f"frames/{n:06}.png"))
        if pixels is not None:
            learner.complete(pixels, analyse(pixels, [shop.EXTENSION, inventory.EXTENSION, descriptions.EXTENSION], areas), areas)
    learned = {fingerprint: learner.seen.named(fingerprint) for fingerprint, _ in learner.seen.pictures()}
    # The Greater tier scroll's picture, which every Greater scroll shares, is in the Use tab while that tab flashes (frames 401 to 461),
    # and the table lacks it (work item 2026-12-14-learned-item-pictures-name-the-greater-scroll-s-picture-blackbull-s-deed-to-the-land-…).
    # It may be recorded, but never named.
    known |= {"405f01a9636901f0": None}
    assert learned.keys() <= known.keys() and all(name in (None, known[f]) for f, name in learned.items())
    assert sum(name is not None for name in learned.values()) >= 60


def test_nothing_is_learned_or_named_from_a_browser_s_pictures(tmp_path):
    learner = Learner(SeenItems(tmp_path))
    browser = {name: replace(area, browser=True) for name, area in AREAS.items()}
    assert look(learner, screen(in_shop=art(1)), sold="Odd Leaf", areas=browser) == (None, [])
    assert look(learner, screen(in_shop=art(1)), sold="Odd Leaf") == (None, [{"item": "Odd Leaf", "category": None, "seen_in": "shop"}])
    assert look(learner, screen(in_inventory=art(1)), inventory=True, times=1, areas=browser) == (None, [])  # readings left as they were
    assert look(learner, screen(in_inventory=art(1)), inventory=True, times=1) == ("Odd Leaf", [])


def test_a_gained_item_whose_name_several_items_share_is_not_new(tmp_path):
    def gained(item, category):
        return Event("item_gained", 1, 0.0, 1, {"item": item, "count": 1, "category": category, "id": None, "ids": []})

    learner = Learner(SeenItems(tmp_path))
    assert learner.gained([gained("Red Potion", "Use"), gained("Horny Mushroo...", "Etc")]) == []  # Red Potion has two IDs
    assert learner.gained([gained("Made Up Thing", "Etc"), gained("Made Up Thing", "Etc")]) == [{"item": "Made Up Thing", "category": "Etc", "seen_in": "message"}]


def test_a_learned_picture_is_named_within_the_inventory_s_tab(tmp_path):
    learner = Learner(SeenItems(tmp_path))
    look(learner, screen(in_shop=art(3)), sold="Leaf")
    for tab, expected in (("etc", 4000011), ("cash", None)):  # Leaf is an Etc item and a cash hat
        readings = {"inventory": Reading.of(Inventory(tab, (Slot(place=(10, 50, 32, 32)),), None)), "shop": CLOSED, "descriptions": CLOSED}
        done, _ = learner.complete(screen(in_inventory=art(3)), readings, AREAS)
        assert (done["inventory"].value.slots[0].name, done["inventory"].value.slots[0].id) == ("Leaf", expected)


def test_a_learned_item_under_the_hand_is_never_counted_short(tmp_path):
    """The learner counts the items it names itself, so it finds the pointer's hand too: here the open hand hides the 4 of 14,
    which the colour checks alone read as 1 (found by a sweep of the hand over this slot)."""
    from fakes import pasted
    from test_inventory import write_count
    from test_pointer_hand import form

    item = art(6)
    learner = Learner(SeenItems(tmp_path))
    learner.seen.picture(slots.fingerprint(item), item, "Odd Leaf")
    write_count(item, "14")
    assert look(learner, screen(in_inventory=item), inventory=True, times=1) == ("Odd Leaf", [])
    hand = form("open")
    pixels = pasted(screen(in_inventory=item), hand[..., :3], hand[..., 3] > 0, 50 + 20, 10 + 1)
    assert slots.count(pixels[50:82, 10:42]) == 1  # read short without the hand's shape
    readings = {"inventory": Reading.of(Inventory("use", (Slot(place=(10, 50, 32, 32)),), None)), "shop": CLOSED, "descriptions": CLOSED}
    done, _ = learner.complete(pixels, readings, AREAS)
    assert (done["inventory"].value.slots[0].name, done["inventory"].value.slots[0].count) == ("Odd Leaf", None)


def test_a_learned_item_beside_a_description_s_corner_is_never_counted_short(tmp_path):
    """The learner's counts look round the slot too: a box over the 4 of 14 leaves the item its name and no count."""
    from test_inventory import write_count

    item = art(6)
    learner = Learner(SeenItems(tmp_path))
    learner.seen.picture(slots.fingerprint(item), item, "Odd Leaf")
    write_count(item, "14")
    pixels = screen(in_inventory=item)
    readings = {"inventory": Reading.of(Inventory("use", (Slot(place=(10, 50, 32, 32)),), None)), "shop": CLOSED, "descriptions": CLOSED}
    for box, expected in ((None, 14), (np.s_[50 + 19:200, 10 + 5:300], None)):
        if box:
            pixels[box] = (110, 62, 60)
            assert slots.count(pixels[50:82, 10:42]) == 1  # what the slot alone says
        done, _ = learner.complete(pixels, readings, AREAS)
        assert (done["inventory"].value.slots[0].name, done["inventory"].value.slots[0].count) == ("Odd Leaf", expected)


HAM = Path(__file__).parent / "fixtures" / "maplemas-ham"  # crops of the owner's reports (crops.json)
HAM_SLOT = (72, 180)  # in the inventory window
HAM_FINGERPRINT = "ec346359885c5d84"
LEAF = (0, 221, 136)  # a pixel of the ham's garnish, which reaches over its slot's left frame


def ham_frame(hand=False, described=False):
    """A black picture with the inventory window of report-item-20261216-145457 at (10, 10); with `hand`, the closed hand pasted
    where report-item-20261216-145447 shows it over the ham (top 180, left 78 in the window); with `described`, the ham's
    description picture at (300, 300), where the description built by `ham_readings` shows its picture (its corner and LARGE's
    last offset, (4, 59))."""
    from fakes import pasted
    from test_pointer_hand import form

    pixels = np.zeros((400, 500, 3), np.uint8)
    pixels[10:286, 10:184] = pictures.read(HAM / "inventory-use.png")
    if hand:
        closed = form("closed")
        pixels = pasted(pixels, closed[..., :3], closed[..., 3] > 0, 10 + 180, 10 + 78)
    if described:
        pixels[300:364, 300:364] = pictures.read(HAM / "described.png")
    return pixels


def ham_readings(pixels, described):
    """The inventory read by its reader, and the ham's description built by hand, since the made picture holds only its picture."""
    areas = {}
    readings = analyse(pixels, [inventory.EXTENSION], areas)
    areas["descriptions"] = ReadArea(296, 241, 200, 150, "")
    readings["descriptions"] = Reading.of((Description("Maplemas Ham", place=(0, 0, 113, 14)),)) if described else CLOSED
    readings["shop"] = CLOSED
    return readings, areas


def ham_learned(learner, hand=False):
    """The ham's slot after its description was read twice, then OFTEN pictures with no description open."""
    for _ in range(2):
        learner.complete(ham_frame(described=True), *ham_readings(ham_frame(described=True), True))
    for _ in range(OFTEN):
        done, _ = learner.complete(ham_frame(hand=hand), *ham_readings(ham_frame(hand=hand), False))
    return next(slot for slot in done["inventory"].value.slots if slot.place[:2] == HAM_SLOT)


def test_an_item_whose_own_colours_reach_over_its_frame_is_learned_from_its_description(tmp_path):
    """The Maplemas Ham's plate and garnish reach over its slot's frame in their own colours (report-item-20261216-145457)."""
    slot = ham_learned(Learner(SeenItems(tmp_path)))
    assert (slot.name, slot.count, slot.id) == ("Maplemas Ham", 16, 2020036)


def test_a_hand_over_an_item_that_reaches_over_its_frame_is_still_a_cover(tmp_path):
    learner = Learner(SeenItems(tmp_path))
    assert ham_learned(learner, hand=True).name is None
    x, y = 10 + HAM_SLOT[0], 10 + HAM_SLOT[1]
    covered = slots.fingerprint(ham_frame(hand=True)[y:y + slots.SIZE, x:x + slots.SIZE])
    kept = {fingerprint for fingerprint, _ in learner.seen.pictures()}
    assert covered != HAM_FINGERPRINT  # the hand reaches into the part the fingerprint covers
    assert not {covered, HAM_FINGERPRINT} & kept  # no picture at all from the covered slot, with or without the hand


def spilling(pixels):
    """A made item whose own colours reach over its slot's left frame, as the ham's garnish does."""
    pixels[60:62, 9] = LEAF
    return pixels


def test_an_item_reaching_over_a_frame_more_than_half_covered_is_not_recorded(tmp_path):
    learner, pixels = Learner(SeenItems(tmp_path)), spilling(screen(in_inventory=art(3)))
    pixels[82, 10:30] = 9  # 20 of the bottom frame's 32 pixels: another window, neither black nor a shadow
    look(learner, pixels, inventory=True)
    assert not list(learner.seen.pictures())


def many_hand_colours(pixels, many):
    """`many` pixels of the hand's colour in the made slot, left of its item's picture and too few for any form of the hand."""
    for n in range(many):  # in a 4 x 5 block at rows 56 to 59, columns 12 to 16, inside the slot
        pixels[56 + n // 5, 12 + n % 5] = slots.HAND[0]
    assert slots.hand_pixels(pixels[49:83, 9:43]) == many
    assert pointer.hand_over(pixels[:286, :174]) is None  # so a refusal comes from the colours' count
    return pixels


def test_an_item_reaching_over_its_frame_with_many_hand_colours_is_not_recorded(tmp_path):
    learner = Learner(SeenItems(tmp_path))
    look(learner, many_hand_colours(spilling(screen(in_inventory=art(3))), slots.HIDES), inventory=True)
    assert not list(learner.seen.pictures())


def test_an_item_reaching_over_its_frame_with_fewer_hand_colours_than_the_limit_is_recorded(tmp_path):
    learner = Learner(SeenItems(tmp_path))
    look(learner, many_hand_colours(spilling(screen(in_inventory=art(3))), slots.HIDES - 1), inventory=True)
    assert len(list(learner.seen.pictures())) == 1


def test_the_hand_found_on_a_slot_s_frame_alone_stops_the_second_rule():
    from leafpeek.engine.learning import _spilled

    window, (x, y) = pictures.read(HAM / "inventory-use.png"), HAM_SLOT
    assert _spilled(window, x, y, FRAME, None)
    near = np.zeros((slots.SIZE + 2, slots.SIZE + 2), bool)
    near[0, 10] = True  # one pixel of the top frame
    assert not _spilled(window, x, y, FRAME, near)


def corner_covered(pixels):
    """Something that is not the hand, such as a menu's edge, over the made slot's top left corner: under half of its top and left
    sides, and outside the part of the slot the fingerprint covers, so the picture's fingerprint is the clean one's."""
    pixels[49:60, 9:20] = 9
    return pixels


def test_a_picture_kept_with_a_covered_corner_is_replaced_by_the_whole_one(tmp_path):
    learner, clean = Learner(SeenItems(tmp_path)), screen(in_inventory=art(3))
    look(learner, corner_covered(screen(in_inventory=art(3))), inventory=True)
    assert [slots.fingerprint(kept) for _, kept in learner.seen.pictures()] == [slots.fingerprint(art(3))]  # the same fingerprint
    look(learner, clean, inventory=True)
    assert [kept.tolist() for _, kept in learner.seen.pictures()] == [art(3).tolist()]


def test_a_picture_kept_with_a_covered_corner_is_replaced_after_a_restart(tmp_path):
    learner = Learner(SeenItems(tmp_path))
    look(learner, corner_covered(screen(in_inventory=art(3))), inventory=True)
    learner.seen.save()
    learner = Learner(SeenItems(tmp_path))
    look(learner, screen(in_inventory=art(3)), inventory=True)
    learner.seen.save()
    assert [kept.tolist() for _, kept in SeenItems(tmp_path).pictures()] == [art(3).tolist()]


def test_a_whole_picture_is_never_replaced_by_one_with_a_covered_corner(tmp_path):
    learner = Learner(SeenItems(tmp_path))
    look(learner, screen(in_inventory=art(3)), inventory=True)
    look(learner, corner_covered(screen(in_inventory=art(3))), inventory=True, times=2 * OFTEN)
    learner.seen.save()
    assert [kept.tolist() for _, kept in SeenItems(tmp_path).pictures()] == [art(3).tolist()]


# The four pictures that every equipment scroll of one tier shares. An item that is not a scroll can have one too: the owner's
# Greater scrolls were all named "Blackbull's Deed to the Land".

TIERS = ("lesser", "intermediate", "greater", "chaos")
DEED = "Blackbull's Deed to the Land"


def scroll(tier, count=None):
    """A tier's kept part where the inventory draws it, with a count over it when one is given."""
    from test_inventory import write_count

    picture = np.full((slots.SIZE, slots.SIZE, 3), slots.EMPTY, np.uint8)
    picture[4:20, 10:28] = pictures.read(items.TIER_ICONS / f"{tier}.png")
    if count:
        write_count(picture, count)
    return picture


def real_scroll():
    """The Greater scroll as the game draws it (auto-session-20261204-105026 frame 351, a shop row cut as the inventory cuts)."""
    return pictures.read(Path(__file__).parent / "fixtures" / "tier-icons" / "npc-own-dagger-greater.png")[2:34, 2:34]


def kept_wrongly(folder):
    """The owner's file as it was: the Greater scroll's picture with the deed's name."""
    fingerprint = slots.fingerprint(real_scroll())
    assert fingerprint == "405f01a9636901f0"
    entry = {"name": DEED, "shared": False, "first_seen": "2026-12-05T11:02:35-05:00"}
    (folder / "seen.json").write_text(json.dumps({"names": {}, "pictures": {fingerprint: entry}}), encoding="utf-8")
    pictures.write(folder / f"{fingerprint}.png", real_scroll())
    return fingerprint


def entries(folder):
    return json.loads((folder / "seen.json").read_text(encoding="utf-8"))["pictures"]


@pytest.mark.parametrize("described_first", [True, False])
@pytest.mark.parametrize("count", [None, "100"])
@pytest.mark.parametrize("tier", TIERS)
def test_a_scroll_s_picture_is_not_named_by_another_item_s_description(tmp_path, tier, count, described_first):
    learner, slot = Learner(SeenItems(tmp_path)), scroll(tier, count)
    if not described_first:
        look(learner, screen(in_inventory=slot), inventory=True)
    look(learner, screen(in_inventory=slot, described=scroll(tier)), inventory=True, described=DEED)
    assert look(learner, screen(in_inventory=slot), inventory=True)[0] is None
    learner.seen.save()
    assert [(e["name"], e["shared"]) for e in entries(tmp_path).values()] == [(None, True)]


@pytest.mark.parametrize("tier", TIERS)
def test_a_scroll_s_picture_is_not_named_by_another_item_s_shop_row(tmp_path, tier):
    learner = Learner(SeenItems(tmp_path))
    look(learner, screen(in_shop=scroll(tier)), sold=DEED)
    assert look(learner, screen(in_inventory=scroll(tier)), inventory=True)[0] is None


def test_a_wrong_name_already_kept_for_a_scroll_s_picture_goes_away_by_itself(tmp_path):
    fingerprint = kept_wrongly(tmp_path)
    learner = Learner(SeenItems(tmp_path))
    assert look(learner, screen(in_inventory=real_scroll()), inventory=True, times=1)[0] is None
    learner.seen.save()
    assert entries(tmp_path)[fingerprint] == {"name": None, "shared": True, "first_seen": "2026-12-05T11:02:35-05:00"}


def test_a_wrong_name_goes_away_when_its_picture_s_file_is_gone(tmp_path):
    fingerprint = kept_wrongly(tmp_path)
    (tmp_path / f"{fingerprint}.png").unlink()
    learner = Learner(SeenItems(tmp_path))
    assert look(learner, screen(in_inventory=real_scroll()), inventory=True)[0] is None


def test_a_wrong_name_kept_for_a_scroll_s_picture_is_not_used_for_a_browser_s_pictures(tmp_path):
    fingerprint = kept_wrongly(tmp_path)
    before = (tmp_path / "seen.json").read_bytes()
    learned = LearnedPictures(tmp_path)
    learned.refresh()
    assert learned.fingerprints == (fingerprint,) and learned.named(fingerprint) is None
    assert (tmp_path / "seen.json").read_bytes() == before


# Learned pictures used for a browser's pictures (`name_learned`). The items are made ones and shipped ones, sent as a browser sends them.

SLOT = 12  # the slot that holds the item


def made(seed):
    """An item that no game has, in areas of 4 x 4 pixels of one colour: a browser's pictures keep those, as they keep real items,
    while the single pixels of `art` are blurred into one another."""
    picture = np.full((slots.SIZE, slots.SIZE, 3), slots.EMPTY, np.uint8)
    picture[4:24, 8:28] = np.random.default_rng(seed).integers(0, 200, (5, 5, 3)).repeat(4, 0).repeat(4, 1)
    return picture


def inventory_with(*pictures_, tab="etc"):
    """An open inventory with these pictures from slot 12 on, at (100, 50)."""
    from test_inventory import slot_at, window

    pixels = window({})
    for number, picture in enumerate(pictures_, SLOT):
        x, y = slot_at(number)
        pixels[y:y + 32, x:x + 32] = picture
    pixels[50 + inventory.TAB_ROW - 5:50 + inventory.TAB_ROW + 6, 100 + inventory.TABS[tab] - 10:100 + inventory.TABS[tab] + 20] = inventory.CHOSEN
    return np.ascontiguousarray(pixels[:340, :300])  # no more than is needed, since a browser's picture takes long to make


def taught(folder, *named):
    """Pictures as `leafpeek run` saves them, read as `browser-app` reads them."""
    seen = SeenItems(folder)
    for picture, name in named:
        seen.picture(slots.fingerprint(picture), picture, name)
    seen.save()
    learned = LearnedPictures(folder)
    learned.refresh()
    return learned


def read_from_browser(pixels, learned, start):
    """The slots from slot 12 on, as the readers alone give them and with the learned pictures."""
    pixels, readings, areas = analysed(through_browser(pixels, *start), [inventory.EXTENSION], start)
    before = readings["inventory"]
    after = name_learned(pixels, readings, areas, learned)
    assert readings["inventory"] is before  # what the readers read is left for a report
    return before.value.slots[SLOT:], after["inventory"].value.slots[SLOT:]


def changed_in(picture, many):
    """The picture with this many pixels of the part compared clearly different."""
    picture = picture.copy()
    part = picture[slice(2, 18), slice(12, 30)].reshape(-1, 3)
    part[:many] = np.where(part[:many] > 127, 0, 255)
    picture[2:18, 12:30] = part.reshape(16, 18, 3)
    return picture


@starts
def test_a_learned_item_is_named_in_a_browser_s_picture(tmp_path, start):
    from test_inventory import write_count

    shown = made(1)
    write_count(shown, "37")
    learned = taught(tmp_path, (made(1), "Leaf"), (made(2), "Odd Leaf"))
    (before, *_), (after, *rest) = read_from_browser(inventory_with(shown), learned, start)
    assert (before.name, before.covered) == (None, False)
    assert (after.name, after.count, after.id, after.covered, after.place) == ("Leaf", 37, 4000011, None, before.place)  # the Etc item, not the cash hat
    assert all(slot.empty for slot in rest)


@starts
def test_an_item_learned_while_a_browser_s_pictures_are_read_is_named_in_the_next_one(tmp_path, start):
    learned, pixels = taught(tmp_path, (made(1), "Leaf")), inventory_with(made(1), made(2))
    assert [slot.name for slot in read_from_browser(pixels, learned, start)[1][:2]] == ["Leaf", None]
    taught(tmp_path, (made(2), "Odd Leaf"))  # by the other program
    learned.refresh()
    assert [slot.name for slot in read_from_browser(pixels, learned, start)[1][:2]] == ["Leaf", "Odd Leaf"]


@starts
def test_an_item_with_nothing_learned_is_read_as_before(tmp_path, start):
    from kept_pictures import kept

    before, after = read_from_browser(inventory_with(kept("Red Potion"), made(1)), taught(tmp_path / "nothing"), start)
    assert before == after and [s.name for s in after[:2]] == ["Red Potion", None]


@starts
def test_a_learned_picture_without_a_name_stops_a_shipped_one_from_naming_its_slot(tmp_path, start):
    from kept_pictures import kept

    other = changed_in(kept("Screw"), 20)  # an item that LeafPeek does not ship, near enough to one that it does
    learned = taught(tmp_path, (other, None))
    (before, *_), (after, *_) = read_from_browser(inventory_with(other), learned, start)
    assert before.name == "Screw" and (after.name, after.count, after.id, after.covered) == (None, None, None, False)


@starts
def test_a_slot_near_both_a_shipped_and_a_learned_picture_gets_neither_name(tmp_path, start):
    from kept_pictures import kept

    learned = taught(tmp_path, (changed_in(kept("Red Potion"), 5), "Odd Leaf"))
    (before, *_), (after, *_) = read_from_browser(inventory_with(kept("Red Potion")), learned, start)
    assert before.name == "Red Potion" and after.name is None


def test_a_name_read_from_an_exact_picture_is_kept_beside_a_learned_one_like_it(tmp_path):
    """The fingerprint matches only the item's own colours, so nothing is in doubt, though a learned picture is as near."""
    from kept_pictures import FOLDER

    path = next(p for p in sorted(FOLDER.glob("*.png")) if items.pictured(p.stem) == "Red Potion")
    learned, pixels, areas = taught(tmp_path, (changed_in(cv2.imread(str(path)), 5), "Odd Leaf")), inventory_with(cv2.imread(str(path))), {}
    readings = analyse(pixels, [inventory.EXTENSION], areas, browser=True)
    assert name_learned(pixels, readings, areas, learned)["inventory"].value.slots[SLOT].name == "Red Potion"


@starts
def test_a_learned_picture_under_a_cooldown_does_not_take_its_item_s_name_away(tmp_path, start):
    from kept_pictures import kept

    scroll = kept("Return Scroll to My Home")
    under = scroll.copy()
    under[20:] = slots.cooled(scroll[20:])  # below the part compared, so it is as near as the item's own picture
    under[18:20] = np.round((scroll[18:20].astype(float) + under[20:22].astype(float)) / 2)
    assert slots.cooldown_top(under) is not None
    assert slots.fingerprint(under) == slots.fingerprint(scroll)
    under[2, 12] = under[2, 12] ^ 8  # as learned: not the shipped picture's own fingerprint
    (before, *_), (after, *_) = read_from_browser(inventory_with(scroll, tab="use"), taught(tmp_path, (under, None)), start)
    assert before.name == after.name == "Return Scroll to My Home" and before == after


@starts
def test_a_learned_item_mostly_under_the_hand_is_not_named(tmp_path, start):
    """A learned picture whose compared part holds much of the hand: without the rule for the hand it would name the slot."""
    from fakes import hand, pasted
    from test_inventory import slot_at

    colours, where = hand("open")
    x, y = slot_at(SLOT)
    item = np.full((slots.SIZE, slots.SIZE, 3), slots.EMPTY, np.uint8)  # nothing beside the part compared, whose colours would blend into it
    item[4:9, 13:17] = 60
    covered = item.copy()
    covered[8:13, 18:23] = slots.HAND[0]  # 25 pixels of the hand's colour, fewer than would make another picture of it; at least 20 of them keep it at every start
    learned = taught(tmp_path, (item, "Odd Leaf"))
    (_, *_), (clean, *_) = read_from_browser(inventory_with(item), learned, start)
    (_, *_), (after, *_) = read_from_browser(inventory_with(covered), learned, start)
    assert clean.name == "Odd Leaf" and after.name is None and after.covered is not False
    (_, *_), (after, *_) = read_from_browser(pasted(inventory_with(item), colours, where, y, x), learned, start)
    assert after.name is None and after.covered is True


@starts
def test_a_learned_item_s_count_is_never_read_short_under_the_hand(tmp_path, start):
    """The hand at two places where a browser's 552 is read as 55 without the hand's shape (tests/test_inventory.py, SHORT), and at
    every sixth place over the slot and its count."""
    from fakes import hand, pasted
    from test_inventory import slot_at, write_count

    item = made(1)
    learned = taught(tmp_path, (item, "Odd Leaf"))
    write_count(item, "552")
    x, y = slot_at(SLOT)
    read = set()
    places = [("closed-thumb-out", 9, -30), ("closed-thumb-out", 9, 14)]
    places += [(form, down, right) for form in ("open", "closed-thumb-out") for down in range(8, 31, 6) for right in range(-20, 31, 6)]
    for form, down, right in places:
        colours, where = hand(form)
        _, (slot, *_) = read_from_browser(pasted(inventory_with(item), colours, where, y + down, x + right), learned, start)
        read.add((slot.name, slot.count))
    assert ("Odd Leaf", None) in read and read <= {("Odd Leaf", 552), ("Odd Leaf", None), (None, None)}


def test_learned_pictures_are_used_for_a_browser_s_pictures_only(tmp_path):
    learned, pixels, areas = taught(tmp_path, (made(1), "Odd Leaf")), inventory_with(made(1)), {}
    readings = analyse(pixels, [inventory.EXTENSION], areas)
    assert name_learned(pixels, readings, areas, learned) == readings and readings["inventory"].value.slots[SLOT].name is None
