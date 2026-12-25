"""The built-in readers whose slow steps keep their answers (`leafpeek.engine.kept`): with one memory over many pictures that differ by a
single pixel, the inventory, the NPC shop and the player shop are read as they are without a memory. On made windows; the owner's
recordings were compared with the scripts of the work item that added the memory."""

from __future__ import annotations

import numpy as np
import pytest

from chrome_like import LINED_UP, as_shown
from fakes import hand, pasted
from leafpeek.builtin import inventory, player_shop, shop, slots, status_bar
from leafpeek.engine import kept
from leafpeek.engine.analysis import analyse
from leafpeek.tables import items
from test_inventory import PICTURE, window
from test_status_bar import frame_with
from test_shop_row_covered import AT, npc, players, unreadable

GREEN = (40, 200, 40)  # no colour of a window's frame, nor a shadow on one


def an_inventory():
    """Its extension, its picture, and three of its slots with the frame round them, as top, bottom, left and right: one with an item, one
    with an item that LeafPeek does not know, in plain view, and an empty one."""
    pixels = window({0: "1"}, at=(10, 10))[:300, :210].copy()
    corners = [(54 + 34 * (n // 5), 10 + 36 * (n % 5)) for n in (0, 12, 20)]
    top, left = corners[1]
    pixels[top + 3:top + 29, left + 3:left + 29] = np.random.default_rng(1).integers(0, 200, (26, 26, 3), np.uint8)
    return inventory.EXTENSION, pixels, [(top - 1, top + slots.SIZE + 1, left - 1, left + slots.SIZE + 1) for top, left in corners]


def rows_of(first):
    """Two rows with all they are told from, the gap round them among it. `first`: the first one's part of the window."""
    down, across = first
    return [(AT[1] + down.start + 40 * n, AT[1] + down.stop + 40 * n, AT[0] + across.start, AT[0] + across.stop) for n in range(2)]


def an_npc_shop():
    """The second row has a text that no letters give, in plain view."""
    return shop.EXTENSION, unreadable(npc("Leaf", "Apple")), rows_of(shop._part(shop.STOCK, 0))


def a_player_shop():
    return player_shop.EXTENSION, unreadable(players("Leaf", "Apple"), "player", player_shop.FOR_SALE[0]), rows_of(player_shop.ROW_PART)


def one_pixel_changed(pixels, places, random):
    """Copies with one pixel changed, inside each place and on each side of the line round it, each with which of the two it is. Above and
    below, near the right end, since only the gap at a row's text is looked at."""
    for top, bottom, left, right in places:
        ys, xs = random.integers(top + 1, bottom - 1, 6).tolist(), random.integers(left + 1, right - 1, 6).tolist()
        near_end = right - 2 - random.integers(0, 30, 2)
        for where, spots in (("inside", zip(ys, xs)), ("round it", ((top, near_end[0]), (bottom - 1, near_end[1]), (ys[0], left), (ys[1], right - 1)))):
            for y, x in spots:
                copy = pixels.copy()
                copy[y, x] = GREEN if where == "round it" else copy[y, x] ^ np.uint8(random.choice((1, 16, 255), p=(0.2, 0.2, 0.6)))
                yield where, copy


@pytest.mark.parametrize("browser", [False, LINED_UP], ids=["exact", "browser"])
@pytest.mark.parametrize("made", [an_inventory, an_npc_shop, a_player_shop])
def test_single_pixels_changed_are_read_as_without_a_memory(made, browser, monkeypatch):
    monkeypatch.setattr(items, "_pictures", lambda: {slots.fingerprint(PICTURE): "Red Potion"})
    counted, real = [], kept._worked_out
    monkeypatch.setattr(kept, "_worked_out", lambda *step: counted.append(1) or real(*step))
    memory, random = kept.Kept(), np.random.default_rng(5)
    changed = {"inside": 0, "round it": 0}  # how many of the changes gave another reading
    worked = {None: 0, memory: 0}
    extension, pixels, places = made()

    def read(seen, memory=None):
        before = len(counted)
        found = analyse(seen, [extension], browser=bool(browser), kept=memory)
        worked[memory] += len(counted) - before
        return found

    for clean in (pixels, pasted(pixels, *hand(), places[0][0] + 12, places[0][2] + 10)):  # and with the pointer over the first place
        clean = as_shown(clean, browser)
        expected = read(clean)
        assert expected[extension.name].value is not None
        for where, copy in one_pixel_changed(clean, places, random):  # changed as it arrives, not as it is drawn
            alone = read(copy)
            assert read(clean, memory) == expected and read(copy, memory) == alone
            changed[where] += alone != expected
    assert min(changed.values()) >= 2, changed
    assert worked[memory] < worked[None], worked  # though it read twice as many pictures


@pytest.mark.parametrize("browser", [False, LINED_UP], ids=["exact", "browser"])
def test_the_job_and_the_name_are_worked_out_once_while_they_look_the_same(browser, monkeypatch):
    """And again for any pixel that changed: each reading is the one without a memory."""
    clean = frame_with("level-41").pixels
    names, seen = ("job", "character_name", "character_name_folded"), as_shown(clean, browser)
    areas = {}
    expected = analyse(seen, [status_bar.EXTENSION], areas, browser=bool(browser))
    assert expected["job"].value == "Bandit"
    counted, real, memory = [], kept._worked_out, kept.Kept()
    monkeypatch.setattr(kept, "_worked_out", lambda *step: counted.append(1) or real(*step))
    for _ in range(3):
        assert analyse(seen, [status_bar.EXTENSION], browser=bool(browser), kept=memory) == expected
    assert len(counted) == len(names)
    random, others = np.random.default_rng(2), set()
    for reader in ("job_text", "name_text"):
        area = areas[reader]
        for _ in range(25):
            copy = seen.copy()
            copy[area.y + random.integers(area.height), area.x + random.integers(60)] ^= np.uint8(random.choice((1, 16, 255)))
            alone = analyse(copy, [status_bar.EXTENSION], browser=bool(browser))
            assert analyse(copy, [status_bar.EXTENSION], browser=bool(browser), kept=memory) == alone
            others |= {name for name in names if alone[name] != expected[name]}
    assert "job" in others  # some of the pixels mattered
