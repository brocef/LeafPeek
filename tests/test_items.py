"""The table of items, and the list of those still to look up."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
import pytest
from kept_pictures import FOLDER, cleared, recorded_digits, tinted_left
from test_inventory import write_count

from leafpeek import cli
from leafpeek.builtin import slots
from leafpeek.engine.inputs import Observation
from leafpeek.frames import debug
from leafpeek.tables import items
from leafpeek.tables.seen import SeenItems


def test_the_table_is_sound():
    table = items.table()
    assert len({(i.name, i.category) for i in table}) == len(table)
    assert len({i for item in table for i in item.ids}) == sum(len(item.ids) for item in table)
    assert all(item.category in ("Equip", "Use", "Etc", "Setup", "Cash") for item in table)


@pytest.mark.parametrize("shown, category, expected", [
    ("Charm of the U...", "Etc", 4000020), ("Charm of the Undead", "Etc", 4000020), ("Charm of the U...", "Use", None),
    ("Charm of...", "Etc", 4000020), ("Ch...", "Etc", None)])
def test_an_item_is_identified_by_its_whole_or_shortened_name(shown, category, expected):
    found = items.identify(shown, category)
    assert (found and found.id) == expected


def test_a_shortened_name_of_two_items_is_not_guessed():
    assert items.identify("Arrows for Cros...", "Use").name == "Arrows for Crossbows"
    assert items.identify("Arrows for...", "Use") is None  # for bows, or for crossbows


def test_each_unknown_item_is_listed_once_until_it_is_in_the_table(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path))
    seen = SeenItems(tmp_path / "items")
    assert [seen.add(*i, "message") for i in (("Unknown Thing", "Etc"), ("Mystery Thin...", "Etc"), ("Unknown Thing", "Etc"), ("Charm of the U...", "Etc"), ("Red Potion", None))] \
        == [True, True, False, False, False]
    seen.save()
    assert not SeenItems(tmp_path / "items").add("Unknown Thing", "Etc", "shop")
    assert [w[0] for w in SeenItems(tmp_path / "items").waiting()] == ["Mystery Thin...", "Unknown Thing"]
    assert cli.main(["items"]) == 0
    shown = capsys.readouterr().out
    assert "not in the tables: 2" in shown and "OSMS Data Explorer" in shown and "CC BY 4.0" in shown and "Nexon" in shown
    assert "Maps: 396" in shown and "5386 IDs" in shown


def test_items_and_maps_are_found_by_part_of_their_name(capsys):
    assert cli.main(["items", "--find", "Red Potion"]) == 0
    shown = capsys.readouterr().out
    assert "2000000, 2000007" in shown and " Use " in shown and "https://meowdb.com/msclassic/item-db/270" in shown and "meowdb.com, run by NiaDB" in shown
    assert cli.main(["items", "--find", "henesys"]) == 0
    shown = capsys.readouterr().out
    assert "Victoria Road / Henesys (Victoria Island, town)" in shown and "Warning Street / Henesys Dungeon Entrance" in shown and "maps: 19" in shown


@pytest.mark.parametrize("names", [("Mystery Thin...", "Mystery Thing of Old"), ("Mystery Thing of Old", "Mystery Thin..."), ("Mystery Thin...", "Mystery Thing o...", "Mystery Thing of Old")])
def test_a_shortened_name_and_the_whole_one_are_the_same_item(tmp_path, names):
    seen = SeenItems(tmp_path)
    assert [seen.add(name, "Etc" if n else None, "shop") for n, name in enumerate(names)] == [True] + [False] * (len(names) - 1)
    assert [w[:2] for w in seen.waiting()] == [("Mystery Thing of Old", "Etc")]


def test_an_item_is_recorded_once_whatever_its_category(tmp_path):
    seen = SeenItems(tmp_path)
    assert [seen.add("Odd Leaf", category, "shop") for category in ("Use", "Etc", "Use", None)] == [True, False, False, False]


def test_a_damaged_list_is_kept_and_a_new_one_begun(tmp_path):
    (tmp_path / "seen.json").write_text('{"names": {"Half', encoding="utf-8")
    seen = SeenItems(tmp_path)
    seen.add("Other Thing", "Etc", "shop")
    seen.save()
    assert [w[0] for w in SeenItems(tmp_path).waiting()] == ["Other Thing"] and (tmp_path / "seen-damaged.json").exists()


def test_a_list_nested_too_deep_is_kept_and_a_new_one_begun(tmp_path):
    (tmp_path / "seen.json").write_text("[" * 200_000 + "]" * 200_000, encoding="utf-8")  # too deep for Python's JSON reader
    seen = SeenItems(tmp_path)
    seen.add("Other Thing", "Etc", "shop")
    seen.save()
    assert [w[0] for w in SeenItems(tmp_path).waiting()] == ["Other Thing"] and (tmp_path / "seen-damaged.json").exists()


NAMED = {"category": None, "seen_in": "shop", "first_seen": "x"}
PICTURED = {"name": None, "shared": False, "first_seen": "x"}


@pytest.mark.parametrize("kept", [
    {"names": {"Odd Thing": {}}, "pictures": {}},
    {"names": {"Odd Thing": NAMED | {"category": 5}}, "pictures": {}},
    {"names": {}, "pictures": {"../x": PICTURED}},  # a picture's key is used as a file name
    {"names": {}, "pictures": {"00ff00ff00ff00ff": PICTURED | {"shared": "no"}}},
    {"names": [["Odd Thing", NAMED]], "pictures": {}}])  # a list of pairs, which dict() takes
def test_a_list_with_a_value_of_the_wrong_kind_is_kept_and_a_new_one_begun(tmp_path, kept):
    text = json.dumps(kept)
    (tmp_path / "seen.json").write_text(text, encoding="utf-8")
    seen = SeenItems(tmp_path)
    assert seen.waiting() == [] and seen.unnamed() == []
    assert (tmp_path / "seen-damaged.json").read_text(encoding="utf-8") == text


def test_an_earlier_damaged_list_is_never_replaced(tmp_path):
    (tmp_path / "seen-damaged.json").write_text("old", encoding="utf-8")
    (tmp_path / "seen.json").write_text('{"names": {"Half', encoding="utf-8")
    SeenItems(tmp_path)
    assert (tmp_path / "seen-damaged.json").read_text(encoding="utf-8") == "old"
    assert (tmp_path / "seen-damaged-2.json").read_text(encoding="utf-8") == '{"names": {"Half'


def test_a_damaged_list_that_cannot_be_moved_aside_is_not_written_over(tmp_path, monkeypatch):
    from leafpeek.tables import seen as module

    def refuse(path, companions=()):
        raise OSError("no")

    monkeypatch.setattr(module, "set_aside", refuse)
    (tmp_path / "seen.json").write_text('{"names": {"Half', encoding="utf-8")
    seen = SeenItems(tmp_path)
    seen.add("Other Thing", "Etc", "shop")
    seen.save()
    assert (tmp_path / "seen.json").read_text(encoding="utf-8") == '{"names": {"Half'


def test_a_good_list_is_read(tmp_path):
    (tmp_path / "seen.json").write_text(json.dumps({"names": {"Odd Thing": NAMED | {"note": "kept"}},
                                                    "pictures": {"00ff00ff00ff00ff": PICTURED | {"name": "Odd Thing"}}}), encoding="utf-8")
    seen = SeenItems(tmp_path)
    assert [w[0] for w in seen.waiting()] == ["Odd Thing"] and seen.named("00ff00ff00ff00ff") == "Odd Thing"
    assert not (tmp_path / "seen-damaged.json").exists()


def test_what_could_not_be_written_is_tried_again(tmp_path):
    (tmp_path / "items").write_text("in the way", encoding="utf-8")
    seen = SeenItems(tmp_path / "items")
    seen.add("Other Thing", "Etc", "shop")
    with pytest.raises(OSError):
        seen.save()
    (tmp_path / "items").unlink()
    seen.save()
    assert SeenItems(tmp_path / "items").waiting()


def test_two_debug_pictures_in_one_second_are_both_kept(tmp_path, monkeypatch):
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path))
    seen = Observation(0.0, None, np.zeros((4, 4, 3), np.uint8), None)
    assert len({debug.save(seen, {"item": name}) for name in ("A...", "B...")}) == 2


def test_each_kept_item_picture_is_named_by_its_fingerprint_and_is_in_the_table():
    folder = Path(items.__file__).with_name("item-pictures")
    kept = sorted(folder.glob("*.png"))
    assert len(kept) == 100
    for path in kept:
        picture = cv2.imread(str(path))
        assert picture.shape == (slots.SIZE, slots.SIZE, 3)
        assert slots.fingerprint(picture) == path.stem  # the fingerprint covers rows 2 to 17, columns 12 to 29 only
        assert items.has_picture(path.stem)


def test_a_kept_picture_once_its_recorded_count_is_cleared_shows_no_digit():
    """The kept pictures are recorded slots, and 69 of them show the count that was on screen. Cleared, none has a pixel that
    `slots._tinted` would take for part of a digit, so a test that draws its own count over one finds only that count."""
    showing = 0
    for path in sorted(FOLDER.glob("*.png")):
        picture = cv2.imread(str(path))
        assert tinted_left(cleared(picture)) == [], items.pictured(path.stem)
        showing += bool(recorded_digits(picture).any())
    assert showing == 69  # a helper that found no count could not pass


# Torn Ledger Pages' art has 23 to 45 pixels of the pointer's colours (slots.HAND) in the 8 columns after a three-digit count,
# at least slots.HIDES, so a count of 100 or more beside it is taken for one the pointer covers, and refused. The separate item
# 2026-12-13-a-count-of-100-or-more-beside-torn-ledger-pages-is-never-read is about that; these are pinned until it is done.
REFUSED = {("88249035e047f61c", 100), ("88249035e047f61c", 589), ("88249035e047f61c", 999)}


def test_a_count_drawn_over_a_cleared_kept_picture_is_read():
    """Each count drawn over each kept picture, its recorded count cleared, is read as drawn (except REFUSED)."""
    for path in sorted(FOLDER.glob("*.png")):
        picture = cleared(cv2.imread(str(path)))
        for number in [*range(1, 100), 100, 589, 999]:
            slot = picture.copy()
            write_count(slot, str(number))
            expected = None if (path.stem, number) in REFUSED else number
            assert slots.count(slot) == expected, (items.pictured(path.stem), number)
