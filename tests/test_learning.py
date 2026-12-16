"""Learning new items, on made pictures and on a recording with the table of pictures left out."""

from __future__ import annotations

from dataclasses import replace

import cv2
import numpy as np
import pytest

from leafpeek.builtin import descriptions, inventory, shop, slots
from leafpeek.builtin.descriptions import Description
from leafpeek.builtin.inventory import Inventory, Slot
from leafpeek.builtin.shop import Shop, ShopItem
from leafpeek.engine.analysis import ReadArea, analyse
from leafpeek.engine.inputs import Observation
from leafpeek.engine.learning import FRAME, OFTEN, Learner
from leafpeek.engine.loop import Engine
from leafpeek.engine.state import Event
from leafpeek.extend import Reading
from leafpeek.frames import data
from leafpeek.tables import items
from leafpeek.tables.seen import SeenItems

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
    engine._game.observe = lambda *_: []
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
