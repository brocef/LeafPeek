"""A player-shop row whose shortened name could be several equipment scrolls of one kind, named by its tier's icon
(`leafpeek.tables.items.tier_icons`, `shown_anywhere`).

The rows in fixtures/tier-icons are cut at `player_shop.ROW_PLACE` from the owner's Mac captures of player shops (read with the
Mac's font set, "crossover"); they show an item's picture, name and price only. The icons themselves are in
leafpeek/tables/tier-icons."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import cv2
import numpy as np
import pytest

from leafpeek.builtin import player_shop, slots
from leafpeek.engine.analysis import analyse
from leafpeek.frames import data
from leafpeek.tables import items
from fakes import HAND_FORMS, hand, pasted
from leafpeek.plugins.market_analyzer.visits import GONE, JOIN
from test_market_analyzer import Game
from test_shop_covers import hand_fragment, window_with

ROWS = Path(__file__).parent / "fixtures" / "tier-icons"
COVERS = Path(__file__).parent / "fixtures" / "windows" / "shop-covers"
ICONS = Path(items.__file__).with_name("tier-icons")
TIER_OF = {"lesser": "Lesser", "intermediate": "Intermediate", "greater": "Greater", "chaos": "Chaos"}
FOR_SALE = {"Lesser": "0255e2739811e37c", "Intermediate": "3cb8aa807af1b781", "Greater": "300c00f90de4636f", "Chaos": "89475af393cad2ab"}
SOLD = {"Lesser": "1bf48ef904801fbc", "Intermediate": "810d59d04c8da053", "Greater": "de6374fdd91c0a77", "Chaos": "19c229d4f69c9e11"}
# Every sold icon is seen in the game, not only computed: Lesser and Greater in the Windows recordings (spec, Measurement; not
# committed), Intermediate and Chaos in committed rows (`test_the_computed_sold_icons_are_the_ones_seen`).

# (name, count, per bundle, price, sold) of each committed row: spec criterion 2
CROPS = {
    "one-handed-blunt-intermediate.png": ("One-Handed Blunt Weapon Attack Scroll: Intermediate", 1, 1, 29999, False),  # capture-20261208-123013 row 2
    "overall-def-intermediate-sold.png": ("Overall Armor DEF Scroll: Intermediate", 0, 1, 19999, True),  # capture-20261208-123013 row 5
    "overall-str-greater.png": ("Overall Armor STR Scroll: Greater", 1, 1, 31999, False),  # capture-20261208-123018 row 6
    "shoes-speed-chaos-sold.png": ("Shoes Speed Scroll: Chaos", 0, 1, 54999, True),  # capture-20261208-123018 row 3: a whole name
}
SHORTENED = [name for name in CROPS if name != "shoes-speed-chaos-sold.png"]
STR = "overall-str-greater.png"


LOADED = items.tier_icons  # the cached function, whatever a test puts in its place


@pytest.fixture(autouse=True)
def fresh():
    LOADED.cache_clear()
    yield
    LOADED.cache_clear()


def row_of(name):
    return cv2.imread(str(ROWS / name))


def icon_slot(part):
    """A slot holding this fingerprint part, the rest of it black."""
    slot = np.zeros((slots.SIZE, slots.SIZE, 3), np.uint8)
    slot[items.FINGERPRINT] = part
    return slot


def with_icon(row, part):
    """The row with its picture's fingerprint part replaced (the slot is 3 rows below the row's top, as `player_shop` cuts it)."""
    out = row.copy()
    out[3:3 + slots.SIZE, 0:slots.SIZE][items.FINGERPRINT] = part
    return out


def read(row):
    found = player_shop._row(window_with(row), 0)
    return found if isinstance(found, player_shop.PlayerShopRow) else None


def as_tuple(found):
    return None if found is None else (found.name, found.count, found.per_bundle, found.price, found.sold)


# Criterion 1: the icons and their table

def test_the_four_icons_give_their_table_fingerprints():
    found = sorted(path.name for path in ICONS.glob("*.png"))
    assert found == ["chaos.png", "greater.png", "intermediate.png", "lesser.png"]
    for stem, tier in TIER_OF.items():
        part = cv2.imread(str(ICONS / f"{stem}.png"))
        assert part.shape == (16, 18, 3)
        assert slots.fingerprint(icon_slot(part)) == FOR_SALE[tier]
        assert slots.fingerprint(icon_slot(items.sold_icon(part))) == SOLD[tier]
    assert items.tier_icons() == {**{f: t for t, f in FOR_SALE.items()}, **{f: t for t, f in SOLD.items()}}


def test_the_computed_sold_icons_are_the_ones_seen():
    seen = {"Intermediate": Path(__file__).parent / "fixtures" / "windows" / "row-pet-equip-speed-scroll-intermediate-sold.png",
            "Chaos": ROWS / "shoes-speed-chaos-sold.png"}
    for tier, path in seen.items():
        assert slots.fingerprint(cv2.imread(str(path))[3:3 + slots.SIZE, 0:slots.SIZE]) == SOLD[tier]


def test_a_sold_row_is_its_row_for_sale_blended_over_white():
    """The rule gives a sold row's colours from a row's for sale: its ink and background too, not only its picture."""
    assert items.sold_icon(np.array(player_shop.FOR_SALE, np.uint8)).tolist() == [list(c) for c in player_shop.SOLD]


def test_the_table_says_where_each_icon_comes_from():
    table = json.loads(Path(items.__file__).with_name("tier-icons.json").read_text(encoding="utf-8"))
    assert {"source", "taken", "game", "sold"} <= set(table["about"])
    assert set(table["icons"]) == set(TIER_OF)
    for entry in table["icons"].values():
        assert entry["from"] and entry["kinds_seen"]


def test_a_changed_icon_is_an_error(tmp_path, monkeypatch):
    folder = tmp_path / "tier-icons"
    folder.mkdir()
    for path in ICONS.glob("*.png"):
        (folder / path.name).write_bytes(path.read_bytes())
    (tmp_path / "tier-icons.json").write_bytes(ICONS.with_suffix(".json").read_bytes())
    part = cv2.imread(str(folder / "greater.png"))
    part[5, 5] = (1, 2, 3)
    assert cv2.imwrite(str(folder / "greater.png"), part)
    monkeypatch.setattr(items, "TIER_ICONS", folder)
    with pytest.raises(ValueError, match="greater.png"):
        items.tier_icons()


# Criterion 5: the rule in `shown_anywhere`

DEX = "Overall Armor DEX Scroll:..."


def test_a_shortened_scroll_is_named_by_its_tier_s_icon():
    for tier in FOR_SALE:
        for icon in (FOR_SALE[tier], SOLD[tier]):
            name, item = items.shown_anywhere(DEX, icon)
            assert name == f"Overall Armor DEX Scroll: {tier}" and item is not None and item.name == name


def test_without_a_known_icon_it_stays_unnamed():
    assert items.shown_anywhere(DEX) is None
    assert items.shown_anywhere(DEX, None) is None
    assert items.shown_anywhere(DEX, "0123456789abcdef") is None


def test_a_family_outside_the_four_tiers_stays_unnamed():
    assert len({n for c in items._index().names for n in items._beginning("Black Sack:", c, 9)}) > 1
    for icon in (*FOR_SALE.values(), *SOLD.values()):
        assert items.shown_anywhere("Black Sack:...", icon) is None


def test_a_beginning_shared_by_several_kinds_stays_unnamed():
    """ "Overall Armor ..." begins sixteen scrolls of four kinds, and other items besides."""
    for icon in FOR_SALE.values():
        assert items.shown_anywhere("Overall Armor ...", icon) is None
        assert items.shown_anywhere("Earring ...", icon) is None


def patched_names(monkeypatch, extra=(), removed=()):
    """The item table's names with these added to "Use" and those removed from it."""
    index = items._index()
    names = dict(index.names)
    assert set(removed) <= set(names["Use"])
    names["Use"] = tuple(sorted((*(n for n in names["Use"] if n not in removed), *extra)))
    monkeypatch.setattr(items, "_index", lambda: items._Index(index.by_key, index.by_name, index.by_id, names))


def test_a_kind_without_the_icon_s_tier_stays_unnamed(monkeypatch):
    """A table refresh could leave a kind without one of the four tiers; its icon must then name nothing, not another tier."""
    patched_names(monkeypatch, removed=["Overall Armor DEX Scroll: Chaos"])
    assert items.shown_anywhere(DEX, FOR_SALE["Chaos"]) is None
    assert items.shown_anywhere(DEX, SOLD["Chaos"]) is None
    assert items.shown_anywhere(DEX, FOR_SALE["Greater"])[0] == "Overall Armor DEX Scroll: Greater"


def test_a_candidate_of_another_kind_stays_unnamed(monkeypatch):
    patched_names(monkeypatch, ["Overall Armor DEX Scroll:s Box"])
    assert items.shown_anywhere(DEX, FOR_SALE["Intermediate"]) is None


def test_a_name_with_no_tier_among_the_candidates_stays_unnamed(monkeypatch):
    patched_names(monkeypatch, ["Overall Armor DEX Scroll: Rare"])
    assert items.shown_anywhere(DEX, FOR_SALE["Intermediate"]) is None


def test_whole_and_single_names_are_found_whatever_the_icon():
    for icon in (None, *FOR_SALE.values()):
        assert items.shown_anywhere("Shoes Speed Scroll: Chaos", icon)[0] == "Shoes Speed Scroll: Chaos"
        assert items.shown_anywhere("Hat Accuracy Scroll: Inter...", icon)[0] == "Hat Accuracy Scroll: Intermediate"
        assert items.shown_anywhere("Gold Moon Shoes", icon)[0] == "Gold Moon Shoes"


# Criterion 2: committed rows read with their tier

@pytest.mark.parametrize("name, expected", CROPS.items())
def test_each_committed_row_reads_with_its_tier(name, expected):
    found = read(row_of(name))
    assert as_tuple(found) == expected
    assert found.id is not None and items.by_id(found.id).name == found.name and found.category == "Use"


@pytest.mark.parametrize("name", SHORTENED)
def test_without_the_icons_the_shortened_rows_stay_unread(name, monkeypatch):
    """What the reader gave before this change."""
    monkeypatch.setattr(items, "tier_icons", lambda: {})
    assert read(row_of(name)) is None


@pytest.mark.parametrize("stem", sorted(TIER_OF))
def test_a_real_shortened_row_reads_with_each_tier_s_icon(stem):
    """The real "Overall Armor STR Scroll:..." row with each tier's icon in its slot, for sale, and the whole row sold."""
    tier = TIER_OF[stem]
    row = with_icon(row_of(STR), cv2.imread(str(ICONS / f"{stem}.png")))
    assert as_tuple(read(row)) == (f"Overall Armor STR Scroll: {tier}", 1, 1, 31999, False)
    assert as_tuple(read(items.sold_icon(row))) == (f"Overall Armor STR Scroll: {tier}", 0, 1, 31999, True)


# Windows rows of every tier, in the covered crops committed for the Debugger (tests/fixtures/windows/covered): (crop, row from
# 1, name, count, price). 184311's Greater row is probably the one whose description was read by eye (spec, Measurement).
WINDOWS_ROWS = [("ps-184227.png", 3, "Overall Armor LUK Scroll: Lesser", 1, 100000),
                ("ps-t5.png", 1, "Overall Armor STR Scroll: Intermediate", 1, 410000),
                ("ps-184311.png", 3, "Earring Crit. Damage Scroll: Greater", 1, 59999),
                ("ps-184020.png", 4, "Earring Crit. Damage Scroll: Chaos", 1, 249999)]


@pytest.mark.parametrize("crop, row, name, count, price", WINDOWS_ROWS)
def test_windows_shortened_rows_read_with_their_tier(crop, row, name, count, price):
    import test_remembered_on_real_pictures as covered

    found = covered.reading(crop)["rows"][row - 1]
    assert (found["name"], found["count"], found["price"], found["sold"]) == (name, count, price, False)


# Criterion 6 is in tests/test_player_shop.py (`ROWS`).

# Criterion 3, done on Windows (the Windows tier-icon item): real Windows rows read with their tier, and the 45 rows the Windows
# measurement found dropped. The crops in fixtures/windows/tier-icons are cut at `player_shop.ROW_PLACE` from
# report-item-20261214-081847 (rows 1, 3 and 4): a sold Lesser and a sold Greater row, whose sold icons were otherwise pinned only
# as values, and the 450,000 "Overall Armor DEX Scroll:..." row. (name, count, per bundle, price, sold)
WINDOWS_TIERS = Path(__file__).parent / "fixtures" / "windows" / "tier-icons"
WINDOWS_CROPS = {
    "overall-dex-intermediate.png": ("Overall Armor DEX Scroll: Intermediate", 1, 1, 450000, False),  # row 1
    "overall-int-lesser-sold.png": ("Overall Armor INT Scroll: Lesser", 0, 1, 130000, True),  # row 3
    "overall-luk-greater-sold.png": ("Overall Armor LUK Scroll: Greater", 0, 1, 50000, True),  # row 4
}
WINDOWS_SOURCE = ("report-item-20261214-081847", {"overall-dex-intermediate.png": 0, "overall-int-lesser-sold.png": 2,
                                                  "overall-luk-greater-sold.png": 3})


def windows_crop(name):
    return cv2.imread(str(WINDOWS_TIERS / name))


@pytest.mark.parametrize("name, expected", WINDOWS_CROPS.items())
def test_windows_rows_read_with_their_tier(name, expected):
    from test_shop_covers import reading

    found = reading("windows", player_shop._row, window_with(windows_crop(name)), 0)
    assert as_tuple(found) == expected


def test_the_windows_sold_rows_show_the_computed_sold_icons():
    """The sold Lesser and Greater icons seen in the game are the ones `items.sold_icon` computes (the table's sold fingerprints)."""
    for name, tier in (("overall-int-lesser-sold.png", "Lesser"), ("overall-luk-greater-sold.png", "Greater")):
        assert slots.fingerprint(windows_crop(name)[3:3 + slots.SIZE, 0:slots.SIZE]) == SOLD[tier], name


def owner_frame(folder, recording, frame):
    """A frame of the owner's recording or report, or a skip where it is not on this computer."""
    path = (data.recordings_folder() if folder == "recordings" else data.data_folder(make=False) / "reports") / recording
    path = path / "frames" / f"{frame:06d}.png"
    if not path.exists():
        pytest.skip(f"needs the owner's recording {recording}")
    return cv2.imread(str(path))


def shop_window(pixels):
    """The player shop's window as `player_shop.read_window` is given it, and the shop's reading."""
    windows = []
    original = player_shop.read_window

    def keep(window, *told):
        windows.append(window.copy())
        return original(window, *told)

    player_shop.read_window = keep
    try:
        shop = analyse(pixels, [player_shop.EXTENSION], font_set="windows")["player_shop"].value
    finally:
        player_shop.read_window = original
    return windows[0], shop


@pytest.mark.owner_data
def test_the_windows_crops_are_the_report_s_own():
    window, _ = shop_window(owner_frame("reports", WINDOWS_SOURCE[0], 1))
    left, top, width, height = player_shop.ROW_PLACE
    for name, row in WINDOWS_SOURCE[1].items():
        place = top + row * player_shop.PITCH
        assert (window[place:place + height, left:left + width] == windows_crop(name)).all(), name


DROPPED = json.loads((WINDOWS_TIERS / "dropped-rows.json").read_text(encoding="utf-8"))["rows"]


def test_the_dropped_rows_are_the_measured_45():
    """The spec's measurement: 45 rows in 9 recordings, of 8 shortened names, each with one of the eight known icons."""
    assert len(DROPPED) == 45 and len({row["recording"] for row in DROPPED}) == 9
    shown = {}
    for row in DROPPED:
        shown[row["shown"]] = shown.get(row["shown"], 0) + 1
        assert items.tier_icons()[row["fingerprint"]] == row["name"].rsplit(": ", 1)[1]
        assert row["fingerprint"] == (SOLD if row["sold"] else FOR_SALE)[row["name"].rsplit(": ", 1)[1]]
    assert shown == {"Staff Magic Attack Scroll:...": 11, "Gloves Magic Attack Scrol...": 12, "One-Handed Axe Attack S...": 11,
                     "Wand Magic Attack Scroll:...": 3, "Earring Crit. Damage Scr...": 3, "Overall Armor LUK Scroll:...": 3,
                     "Overall Armor DEX Scroll:...": 1, "Overall Armor INT Scroll:...": 1}


@pytest.mark.parametrize("row", [pytest.param(row, marks=pytest.mark.owner_data) for row in DROPPED],
                         ids=lambda row: f"{row['recording']}-{row['frame']}-{row['row']}")
def test_each_dropped_windows_row_is_named_by_its_tier(row):
    """Read from its frame, the row has its expected name and price; without its icon the shortened name stays unread."""
    window, shop = shop_window(owner_frame(row["folder"], row["recording"], row["frame"]))
    found = shop.rows[row["row"] - 1]
    assert found is not None
    assert (found.name, found.price, found.sold) == (row["name"], row["price"], row["sold"])
    x, y = player_shop.SLOT[0], player_shop.SLOT[1] + (row["row"] - 1) * player_shop.PITCH
    assert slots.fingerprint(window[y:y + slots.SIZE, x:x + slots.SIZE]) == row["fingerprint"]
    assert items.shown_anywhere(row["shown"]) is None

# Criterion 4: a newly named row reaches the Market Analyzer

def test_the_market_analyzer_stores_a_newly_named_row_and_its_sale():
    """The real row read for sale, then on a later visit of the same shop the same row sold (the whole row by the sold rule)."""
    row = row_of(STR)
    game = Game()
    for shown, wait in ((row, JOIN + 1), (items.sold_icon(row), GONE + 1)):
        rows = [one for one in asdict(player_shop.read_window(window_with(shown)))["rows"] if one is not None]  # the only row of its shop
        game.visit(rows, seller="Seller A", wait=wait)  # a made-up seller
    name, item = "Overall Armor STR Scroll: Greater", items.named("Overall Armor STR Scroll: Greater")
    found = [(r["name"], r["id"], r["price"], r["sold"]) for r in game.store.listings()]
    assert found == [(name, item.id, 31999, True), (name, item.id, 31999, False)]
    assert [(s["each"], s["items"]) for s in game.store.sales(name)] == [(31999, 1)]


# Must not change (criteria 7 to 9)

def description_piece():
    """The description's columns of row-3-description-over-row-end.png (188 to 198): its pixels of neither row colour."""
    piece = cv2.imread(str(COVERS / "row-3-description-over-row-end.png"))[:, 188:199]
    ink, background = player_shop.FOR_SALE
    return piece, ~((piece == ink).all(-1) | (piece == background).all(-1))


COVERS_OVER_THE_ICON = {**{f"hand {form}": hand(form) for form in sorted(HAND_FORMS)}, "hand's piece": hand_fragment(),
                        "description's piece": description_piece()}


@pytest.mark.parametrize("cover", sorted(COVERS_OVER_THE_ICON))
def test_a_covered_icon_never_gives_another_tier(cover):
    """Criterion 7: a cover pasted over the row's picture, one pixel apart wherever it overlaps the fingerprint part. The name
    the reader would look up with that slot's fingerprint is None or the row's own; one place in the middle is read whole."""
    colours, where = COVERS_OVER_THE_ICON[cover]
    height, width = where.shape
    base = row_of(STR)
    own = "Overall Armor STR Scroll: Greater"
    wrong, unnamed = [], 0
    rows, columns = items.FINGERPRINT
    for top in range(3 + rows.start - height + 1, 3 + rows.stop):
        for left in range(columns.start - width + 1, columns.stop):
            slot = pasted(base, colours, where, top, left)[3:3 + slots.SIZE, 0:slots.SIZE]
            found = items.shown_anywhere("Overall Armor STR Scroll:...", slots.fingerprint(slot))
            if found is None:
                unnamed += 1
            elif found[0] != own:
                wrong.append((top, left, found[0]))
    assert not wrong, wrong[:10]
    assert unnamed > 0
    middle = pasted(base, colours, where, 3 + 10 - height // 2, 21 - width // 2)
    assert read(middle) is None or read(middle).name == own


def test_whole_and_single_names_read_as_before_whatever_the_icon():
    """Criterion 8: the Windows shop-covers rows read as `CROPS` there says, with their own icon and with each tier's."""
    from leafpeek import extend
    from test_shop_covers import CROPS as COVERED, crop

    token = extend._FONT_SET.set("windows")
    try:
        for name, expected in COVERED.items():
            for part in (None, *(cv2.imread(str(path)) for path in sorted(ICONS.glob("*.png")))):
                row = crop(name) if part is None else with_icon(crop(name), part)
                found = read(row)
                got = None if found is None else (found.name, found.id, found.count, found.per_bundle, found.price, found.sold)
                if part is None or "Scroll" not in expected[0]:
                    assert got == expected, name
                else:  # another picture than its own changes nothing but, perhaps, the count beside it
                    assert got is None or got[:2] == expected[:2], name
    finally:
        extend._FONT_SET.reset(token)


@pytest.mark.owner_data
def test_the_committed_rows_are_the_captures_own():
    """The committed rows are cut from these captures, unchanged."""
    sources = {"one-handed-blunt-intermediate.png": ("capture-20261208-123013", 1), "overall-def-intermediate-sold.png": ("capture-20261208-123013", 4),
               "overall-str-greater.png": ("capture-20261208-123018", 5), "shoes-speed-chaos-sold.png": ("capture-20261208-123018", 2)}
    windows = []
    original = player_shop.read_window

    def keep(window, *told):
        windows.append(window.copy())
        return original(window, *told)

    for name, (capture, row) in sources.items():
        path = data.recording_path(capture) / "frames/000001.png"
        if not path.exists():
            pytest.skip("needs the owner's captures of player shops")
        windows.clear()
        player_shop.read_window = keep
        try:
            analyse(cv2.imread(str(path)), [player_shop.EXTENSION])
        finally:
            player_shop.read_window = original
        left, top, width, height = player_shop.ROW_PLACE
        top += row * player_shop.PITCH
        assert (windows[0][top:top + height, left:left + width] == row_of(name)).all(), name
