"""tools/count_remembered.py, which counts what the Market Analyzer's page still shows of a shop's covered rows: with readings of made-up shops, that go through
the engine's state as those of pictures do. A letter is a row, `.` one that does not read. Every seller is invented."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

from leafpeek.builtin.player_shop import PlayerShop, PlayerShopRow
from leafpeek.engine.analysis import ReadArea, analyse
from leafpeek.extend import Reading

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))
import count_remembered as tool  # noqa: E402

SELLER, TITLE = "Seller Quillfeather", "Made-up wares"
TOP, BOTTOM, HIDDEN = (True, False, 0), (False, True, 186), (None, None, None)


def row(letter):
    return None if letter == "." else PlayerShopRow(f"Opal {letter}", None, "Etc", 1, 1, 500 + ord(letter), False)


def pictures(*looks, seller=SELLER):
    """Readings of pictures half a second apart: each the rows, and where the bar is."""
    nothing = analyse(np.zeros((300, 400, 3), np.uint8), tool.EXTENSIONS, browser=True, font_set="windows")
    for n, (rows, bar) in enumerate(looks):
        shop = PlayerShop(TITLE, seller, tuple(map(row, rows)), *bar, (None,) * len(rows))
        yield n * 0.5, {**nothing, "player_shop": Reading.of(shop)}, {"player_shop": ReadArea(200, 100, 1024, 800, "", 2)}


@pytest.mark.parametrize("looks, expected", [
    ([("ABCDEF", TOP), ("AB....", TOP)], {tool.KEPT: 4}),
    ([("AB....", TOP), ("......", TOP)], {tool.KEPT: 2}),  # the others were never read
    ([("ABCDEF", TOP), ("GHIJKL", BOTTOM), ("..C...", TOP)], {tool.KEPT: 2, tool.LOST: 3}),
    ([("ABCDEF", TOP), ("..C...", HIDDEN), ("ABCDEF", TOP)], {tool.KEPT: 5}),
    ([("ABCDEF", TOP), ("..C...", HIDDEN)], {tool.CANNOT_TELL: 5}),  # only the row says that it is page 1
    ([("SSSSST", TOP), ("SSS...", HIDDEN)], {tool.LOST: 3}),
    ([("ABCDEF", TOP), ("ABC...", TOP), ("ACDEFG", TOP)], {tool.KEPT: 3, tool.CHANGED: 3}),
])
def test_each_covered_row_that_was_read_before_counts_once(looks, expected):
    shop, = tool.shops(tool.play(pictures(*looks)))
    assert {what: n for what, n in tool.count(shop).items() if n} == expected


def test_a_row_shown_that_was_not_read_there_is_wrong():
    shop, = tool.shops(tool.play(pictures(("ABCDEF", TOP), ("GHIJKL", BOTTOM), ("GH....", BOTTOM))))
    shop[2].shown[2:] = shop[0].rows[2:]
    assert tool.count(shop)[tool.WRONG] == 4


def test_it_prints_counts_and_no_name(monkeypatch, capsys):
    folders = {"a": pictures(("ABCDEF", TOP), ("AB....", TOP)), "b": pictures(("ABCDEF", TOP), ("A.....", TOP)), "c": pictures(("AB", TOP), ("A.", TOP), seller=None)}
    monkeypatch.setattr(tool, "read", lambda folder, font_set: folders[folder.name])
    monkeypatch.setattr(sys, "argv", ["count_remembered.py", "a", "b", "c", "--apart", "3"])
    tool.main()
    said = capsys.readouterr().out
    zeros = "     0 wrong\n     0 cannot tell\n     0 of the kept, read otherwise later\n"
    assert said == (f"Other players' shops: 2\n     4 kept\n     0 lost\n     1 lost, in a shop whose seller never reads\n{zeros}"
                    f"Other players' shops held apart: 1\n     5 kept\n     0 lost\n     0 lost, in a shop whose seller never reads\n{zeros}")
