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

from leafpeek import cli, extend
from leafpeek.builtin import pointer, slots
from leafpeek.engine.colours import as_sent
from leafpeek.engine.inputs import Observation
from leafpeek.frames import debug
from leafpeek.tables import items
from leafpeek.tables import seen as seen_module
from leafpeek.tables.seen import LearnedPictures, SeenItems


def test_the_table_is_sound():
    table = items.table()
    assert len({(i.name, i.category) for i in table}) == len(table)
    assert len({i for item in table for i in item.ids}) == sum(len(item.ids) for item in table)
    assert all(item.category in ("Equip", "Use", "Etc", "Setup", "Cash") for item in table)


def test_several_items_share_a_name_only_when_their_ids_differ(tmp_path, monkeypatch):
    """The shared-name item, criterion 7: what counts is the game's IDs, not the table's entries."""
    entries = [(1, "Listed Twice", "Equip"), (1, "Listed Twice", "Equip"), (2, "In Two Categories", "Equip"), (2, "In Two Categories", "Etc"),
               (3, "One", "Equip"), (4, "Two", "Equip"), (5, "Two", "Equip"), (6, "Hero's", "Equip"), (7, "Hero's", "Etc")]
    (tmp_path / "items.json").write_text(json.dumps({"items": [
        {"id": i, "name": name, "category": category, "sub_category": "", "cash": False} for i, name, category in entries]}), encoding="utf-8")
    monkeypatch.setattr(items, "__file__", str(tmp_path / "items.py"))
    index = items._index.__wrapped__()  # not through the cache, which keeps the game's own table for the other tests
    monkeypatch.setattr(items, "_index", lambda: index)
    assert [name for name in ("Listed Twice", "In Two Categories", "One", "Two", "Hero's", "Hero\u2019s", "Not There") if items.several(name)] == [
        "Two", "Hero's", "Hero\u2019s"]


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
    assert "Maps: 397" in shown and "5386 IDs" in shown


def test_items_and_maps_are_found_by_part_of_their_name(capsys):
    assert cli.main(["items", "--find", "Red Potion"]) == 0
    shown = capsys.readouterr().out
    assert "2000000, 2000007" in shown and " Use " in shown and "#items?q=id%3A02000000  https://osmsdataexplorer.com/#items?q=id%3A02000007" in shown and "CC BY 4.0" in shown
    assert cli.main(["items", "--find", "henesys"]) == 0
    shown = capsys.readouterr().out
    assert "Victoria Road / Henesys (Victoria Island, town)" in shown and "Warning Street / Henesys Dungeon Entrance" in shown and "maps: 19" in shown
    assert shown.count("https://osmsdataexplorer.com/#maps?q=id%3A") == 19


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


def test_a_damaged_list_is_kept_without_os_link(tmp_path, monkeypatch):
    """As in a browser, whose Python has no `os.link`."""
    monkeypatch.delattr("os.link")
    (tmp_path / "seen-damaged.json").write_text("old", encoding="utf-8")
    (tmp_path / "seen.json").write_text('{"names": {"Half', encoding="utf-8")
    SeenItems(tmp_path)
    assert {p.name: p.read_text(encoding="utf-8") for p in tmp_path.iterdir()} == {"seen-damaged.json": "old", "seen-damaged-2.json": '{"names": {"Half'}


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


# The learned pictures as `leafpeek browser-app` reads them: from a folder that another program writes, and that reading never changes.

def learned_art(seed):
    """An item that no game has, with the empty slot's colour around it."""
    picture = np.full((slots.SIZE, slots.SIZE, 3), slots.EMPTY, np.uint8)
    picture[4:26, 6:30] = np.random.default_rng(seed).integers(0, 200, (22, 24, 3))
    return picture


def taught(folder, *named):
    """The folder with these pictures learned, as `leafpeek run` saves them: each a picture and its name or None."""
    seen = SeenItems(folder)
    for art, name in named:
        seen.picture(slots.fingerprint(art), art, name)
    seen.save()
    return seen


def files(folder):
    """Every file of a folder with its content and when it was changed."""
    return {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in sorted(folder.iterdir())}


def held(learned):
    return {f: learned.named(f) for f in learned.fingerprints}


def test_learned_pictures_are_read_with_their_names(tmp_path):
    one, other = learned_art(1), learned_art(2)
    taught(tmp_path, (one, "Odd Leaf"), (other, None))
    before, learned = files(tmp_path), LearnedPictures(tmp_path)
    learned.refresh()
    assert held(learned) == {slots.fingerprint(one): "Odd Leaf", slots.fingerprint(other): None}
    assert {f: art.tolist() for f, art in zip(learned.fingerprints, learned.pictures)} == {slots.fingerprint(a): a.tolist() for a in (one, other)}
    assert files(tmp_path) == before


def test_a_folder_with_nothing_learned_is_no_error_and_is_not_made(tmp_path, caplog):
    learned = LearnedPictures(tmp_path / "items")
    learned.refresh()
    assert held(learned) == {} and learned.pictures.shape == (0, 32, 32, 3)
    assert not (tmp_path / "items").exists() and not caplog.records


def test_what_is_learned_later_is_read_and_an_unchanged_list_is_not_read_again(tmp_path, monkeypatch):
    learned, seen = LearnedPictures(tmp_path), taught(tmp_path, (learned_art(1), "Odd Leaf"))
    learned.refresh()
    seen.picture(slots.fingerprint(learned_art(2)), learned_art(2), None)
    seen.save()
    learned.refresh()
    assert list(held(learned).values()) == ["Odd Leaf", None]
    seen.picture(slots.fingerprint(learned_art(2)), None, "Other Leaf")  # named later, its picture unchanged
    seen.save()
    learned.refresh()
    assert list(held(learned).values()) == ["Odd Leaf", "Other Leaf"]
    monkeypatch.setattr(Path, "read_text", lambda *_, **__: pytest.fail("read again though nothing changed"))
    learned.refresh()


def test_learned_pictures_as_sent_are_made_once_for_each_start_and_only_new_ones_when_more_are_learned(tmp_path, monkeypatch):
    one, other, made = learned_art(1), learned_art(2), []
    monkeypatch.setattr(seen_module, "as_sent", lambda pictures, *start: made.append((len(pictures), start)) or as_sent(pictures, *start))
    learned, seen = LearnedPictures(tmp_path), taught(tmp_path, (one, "Odd Leaf"))
    learned.refresh()
    for _ in range(3):
        learned.refresh()
        assert (learned.sent((1, 0))[0] == as_sent(one[None], 1, 0)).all() and len(learned.sent((0, 1))[0]) == 1
    assert made == [(1, (1, 0)), (1, (0, 1))]
    seen.picture(slots.fingerprint(other), other, None)
    seen.save()
    learned.refresh()
    pictures, dark = learned.sent((1, 0))
    assert (pictures == as_sent(np.array([one, other]), 1, 0)).all() and (dark == slots.cooled(pictures)).all()
    seen.picture(slots.fingerprint(other), None, "Other Leaf")  # a name alone needs no picture made
    seen.save()
    learned.refresh()
    assert len(learned.sent((1, 0))[0]) == 2 and made == [(1, (1, 0)), (1, (0, 1)), (1, (1, 0))]


@pytest.mark.parametrize("start", [None, (0, 0)], ids=["not known", "lined up"])
@pytest.mark.parametrize("top", [None, 9], ids=["in plain view", "under a band"])
def test_no_picture_as_sent_is_made_or_used_unless_the_start_is_off(tmp_path, monkeypatch, start, top):
    """LeafPeek's own capture never gets this far: only a browser's pictures are compared with the nearest one."""
    learned = LearnedPictures(tmp_path)
    taught(tmp_path, (learned_art(1), "Odd Leaf"))
    learned.refresh()
    for module in (items, seen_module):
        monkeypatch.setattr(module, "as_sent", lambda *_: pytest.fail("a picture was made as sent"))
    items._kept_sent.cache_clear()
    for pictures in (items._kept()[1][::10], learned.pictures):
        for picture in pictures:
            slot = picture.copy()
            if top is not None:
                slot[top:] = slots.cooled(slot[top:])
            found = items.nearest(slot, learned, start) if top is None else items.nearest_cooled(slot, top, learned, start)
            assert found is None or (found[1][:2] == picture[:2]).all()
    assert items.nearest(learned_art(1), learned, start)[0] == slots.fingerprint(learned_art(1))


@pytest.mark.parametrize("start", [None, (0, 0), (1, 0), (0, 1), (1, 1)])
@pytest.mark.parametrize("top, limit, limit_off", [(None, 30, 26), (1, 20, 17)], ids=["in plain view", "under a band"])
def test_the_limits_are_those_of_the_start(start, top, limit, limit_off):
    """An item's own picture with ever more pixels clearly different: named up to the one limit lined up or where the start is not known, and up to
    the other where it is off."""
    own = next(art for f, art in zip(*items._kept()) if items.pictured(f) == "Screw")
    shown = (own if start in (None, (0, 0)) else as_sent(own[None], *start)[0]).copy()
    if top is not None:
        shown[top:] = slots.cooled(shown[top:])
    most = 0
    for many in range(1, 60):
        slot = shown.copy()
        part = slot[items.FINGERPRINT].reshape(-1, 3)
        part[:many] = np.where(part[:many] > 127, 0, 255)
        slot[items.FINGERPRINT] = part.reshape(16, 18, 3)
        found = items.nearest(slot, None, start) if top is None else items.nearest_cooled(slot, top, None, start)
        most = many if found is not None and items.pictured(found[0]) == "Screw" else most
    assert most == (limit if start in (None, (0, 0)) else limit_off)


@pytest.mark.parametrize("damage", ['{"names": {"Half', "[" * 200_000 + "]" * 200_000, '{"names": {}, "pictures": {"../x": {}}}', "\udcff"],
                         ids=["half written", "nested too deep", "wrong kind", "not text"])
def test_a_damaged_list_is_left_as_it_is_and_what_was_read_before_stays(tmp_path, caplog, damage):
    taught(tmp_path, (learned_art(1), "Odd Leaf"))
    learned = LearnedPictures(tmp_path)
    learned.refresh()
    good = (tmp_path / "seen.json").read_bytes()
    (tmp_path / "seen.json").write_bytes(damage.encode("utf-8", "surrogateescape"))
    before = files(tmp_path)
    for _ in range(3):
        learned.refresh()
    assert files(tmp_path) == before and list(held(learned).values()) == ["Odd Leaf"]
    assert len(caplog.records) == 1 and "seen.json" in caplog.text
    (tmp_path / "seen.json").write_bytes(good)
    taught(tmp_path, (learned_art(2), "Other Leaf"))
    learned.refresh()
    assert list(held(learned).values()) == ["Odd Leaf", "Other Leaf"]


def test_a_read_that_fails_for_a_moment_is_tried_again_though_the_file_has_not_changed(tmp_path, monkeypatch, caplog):
    """As on Windows, while another program is replacing the file."""
    taught(tmp_path, (learned_art(1), "Odd Leaf"))
    learned, whole = LearnedPictures(tmp_path), Path.read_text

    def refuse(*_, **__):
        raise PermissionError("in use")

    monkeypatch.setattr(Path, "read_text", refuse)
    learned.refresh()
    learned.refresh()
    assert held(learned) == {} and len(caplog.records) == 1
    monkeypatch.setattr(Path, "read_text", whole)
    learned.refresh()
    assert list(held(learned).values()) == ["Odd Leaf"]


def test_a_picture_that_cannot_be_read_is_left_out_until_it_can(tmp_path):
    missing, half, good = (learned_art(n) for n in (1, 2, 3))
    taught(tmp_path, (missing, "Missing"), (half, "Half"), (good, "Good"))
    paths = [tmp_path / f"{slots.fingerprint(a)}.png" for a in (missing, half)]
    whole = [p.read_bytes() for p in paths]
    paths[0].unlink()
    paths[1].write_bytes(whole[1][:len(whole[1]) // 2])  # still being written
    learned = LearnedPictures(tmp_path)
    learned.refresh()
    assert list(held(learned).values()) == ["Good"]
    for path, content in zip(paths, whole):
        path.write_bytes(content)
    learned.refresh()  # the list itself has not changed
    assert list(held(learned).values()) == ["Missing", "Half", "Good"]


@pytest.mark.parametrize("wrong", [learned_art(9), learned_art(1)[:20]], ids=["another item's", "another size"])
def test_a_picture_that_is_not_the_one_its_name_says_is_left_out(tmp_path, wrong):
    taught(tmp_path, (learned_art(1), "Odd Leaf"))
    cv2.imwrite(str(tmp_path / f"{slots.fingerprint(learned_art(1))}.png"), wrong)
    learned = LearnedPictures(tmp_path)
    learned.refresh()
    assert held(learned) == {}


@pytest.mark.parametrize("browser", [False, True])
def test_a_picture_under_a_cooldown_s_band_is_left_out(tmp_path, browser):
    """Also when the refresh is asked for while a browser's picture is being read, when no band is looked for in its slots."""
    under = learned_art(1)
    under[14:] = slots.cooled(under[14:])
    under[12:14] = np.round((learned_art(1)[12:14].astype(float) + under[14:16].astype(float)) / 2)
    assert slots.cooldown_top(under) is not None
    taught(tmp_path, (under, None), (learned_art(2), "Other Leaf"))
    learned = LearnedPictures(tmp_path)
    with extend._reading_as(browser):
        learned.refresh()
    assert list(held(learned).values()) == ["Other Leaf"]


def entered(folder, art, **entry):
    """A folder whose list has this picture with this entry, written without `SeenItems`, which leaves out what LeafPeek's table has."""
    found = slots.fingerprint(art)
    cv2.imwrite(str(folder / f"{found}.png"), art)
    (folder / "seen.json").write_text(json.dumps({"names": {}, "pictures": {found: PICTURED | entry}}), encoding="utf-8")
    learned = LearnedPictures(folder)
    learned.refresh()
    return held(learned)


def test_a_picture_that_two_items_share_has_no_name(tmp_path):
    assert list(entered(tmp_path, learned_art(1), name=None, shared=True).values()) == [None]
    assert list(entered(tmp_path, learned_art(1), name="Odd Leaf", shared=True).values()) == [None]


def test_a_shipped_picture_is_not_held_twice_but_one_only_in_the_table_is_held_by_the_table_s_name(tmp_path, monkeypatch):
    """Bazlud, Black Sneak Pants and Steel Fingerless Gloves are in the table with no picture kept: one learned in play is used."""
    shipped = cv2.imread(str(sorted(FOLDER.glob("*.png"))[0]))
    assert entered(tmp_path, shipped, name="Odd Leaf") == {}
    art, table = learned_art(1), dict(items._pictures())
    monkeypatch.setattr(items, "_pictures", lambda: table | {slots.fingerprint(art): "Bazlud"})
    assert entered(tmp_path, art, name="Odd Leaf") == {slots.fingerprint(art): "Bazlud"}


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


def test_no_kept_picture_shows_the_pointer_s_hand():
    """The picture of Torn Ledger Pages had the hand over its corner until 2026-12-19, which looked like a fault in reading counts."""
    shown = [items.pictured(path.stem) for path in sorted(FOLDER.glob("*.png")) if pointer.search(cv2.imread(str(path)))]
    assert shown == []


def test_a_count_drawn_over_a_cleared_kept_picture_is_read():
    """Each count drawn over each kept picture, its recorded count cleared, is read as drawn."""
    for path in sorted(FOLDER.glob("*.png")):
        picture = cleared(cv2.imread(str(path)))
        for number in [*range(1, 100), 100, 589, 999]:
            slot = picture.copy()
            write_count(slot, str(number))
            assert slots.count(slot) == number, (items.pictured(path.stem), number)
