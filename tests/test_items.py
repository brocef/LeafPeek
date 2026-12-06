"""The table of items, and the list of those still to look up."""

from collections import Counter
from pathlib import Path

import cv2
import numpy as np
import pytest

from leafpeek import cli
from leafpeek.builtin import slots
from leafpeek.engine.inputs import Observation
from leafpeek.frames import debug
from leafpeek.tables import items
from leafpeek.tables.seen import SeenItems


def test_the_table_is_sound():
    table = items.table()
    assert max(Counter(i.id for i in table).values()) == 1
    for item in table:
        assert item.source.startswith("https://meowdb.com/msclassic/") and item.checked and item.category in ("Equip", "Use", "Etc", "Setup", "Cash")
        assert not item.shown_as or item.shown_as.endswith("...") and item.name.startswith(item.shown_as[:-3])


@pytest.mark.parametrize("shown, category, expected", [
    ("Charm of the U...", "Etc", 367), ("Charm of the Undead", "Etc", 367), ("Charm of the U...", "Use", None), ("Charm of...", "Etc", None)])
def test_an_item_is_identified_by_its_whole_or_shortened_name(shown, category, expected):
    found = items.identify(shown, category)
    assert (found and found.id) == expected


def test_a_shortened_name_of_two_items_is_not_guessed(monkeypatch):
    two = [items.Item(n, name, "Use", "", "", "Bronze Arrow f...") for n, name in ((1, "Bronze Arrow for Bow"), (2, "Bronze Arrow for Crossbow"))]
    monkeypatch.setattr(items, "table", lambda: two)
    assert items.identify("Bronze Arrow f...", "Use") is None and items.identify("Bronze Arrow for Bow", "Use").id == 1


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
    assert "to look up: 2" in shown and "NiaDB" in shown and items.table()[0].source in shown


@pytest.mark.parametrize("names", [("Mystery Thin...", "Mystery Thing of Old"), ("Mystery Thing of Old", "Mystery Thin..."), ("Mystery Thin...", "Mystery Thing o...", "Mystery Thing of Old")])
def test_a_shortened_name_and_the_whole_one_are_the_same_item(tmp_path, names):
    seen = SeenItems(tmp_path)
    assert [seen.add(name, "Etc" if n else None, "shop") for n, name in enumerate(names)] == [True] + [False] * (len(names) - 1)
    assert [w[:2] for w in seen.waiting()] == [("Mystery Thing of Old", "Etc")]


def test_an_item_is_recorded_once_whatever_its_category(tmp_path):
    seen = SeenItems(tmp_path)
    assert [seen.add("Odd Leaf", category, "shop") for category in ("Use", "Etc", "Use", None)] == [True, False, False, False]


def test_a_damaged_list_is_kept_and_a_new_one_begun(tmp_path):
    (tmp_path / "seen.json").write_text('{"names": {"Half')
    seen = SeenItems(tmp_path)
    seen.add("Other Thing", "Etc", "shop")
    seen.save()
    assert [w[0] for w in SeenItems(tmp_path).waiting()] == ["Other Thing"] and (tmp_path / "seen-damaged.json").exists()


def test_what_could_not_be_written_is_tried_again(tmp_path):
    (tmp_path / "items").write_text("in the way")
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
    assert len(kept) == 98
    for path in kept:
        picture = cv2.imread(str(path))
        assert picture.shape == (slots.SIZE, slots.SIZE, 3)
        assert slots.fingerprint(picture) == path.stem  # the fingerprint covers rows 2 to 17, columns 12 to 29 only
        assert items.has_picture(path.stem)
