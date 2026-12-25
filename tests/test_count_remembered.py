"""tools/count_remembered.py, which counts what the Market Analyzer's page still shows of a shop's covered rows: with readings of made-up shops, that go through
the engine's state as those of pictures do. A letter is a row, `.` one that does not read. Every seller is invented."""

from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

from leafpeek.builtin.player_shop import PlayerShop, PlayerShopRow
from leafpeek.engine.analysis import ReadArea, analyse
from leafpeek.extend import Reading

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))
import count_hovers  # noqa: E402
import count_remembered as tool  # noqa: E402

SELLER, TITLE = "Seller Quillfeather", "Made-up wares"
TOP, BOTTOM, HIDDEN = (True, False, 0), (False, True, 186), (None, None, None)


def row(letter):
    return None if letter == "." else PlayerShopRow(f"Opal {letter}", None, "Etc", 1, 1, 500 + ord(letter), False)


def pictures(*looks, seller=SELLER, apart=0.5):
    """Readings of pictures so many seconds apart: each the rows, and where the bar is."""
    nothing = analyse(np.zeros((300, 400, 3), np.uint8), tool.EXTENSIONS, browser=True, font_set="windows")
    for n, (rows, bar) in enumerate(looks):
        shop = PlayerShop(TITLE, seller, tuple(map(row, rows)), *bar, (None,) * len(rows))
        yield n * apart, {**nothing, "player_shop": Reading.of(shop)}, {"player_shop": ReadArea(200, 100, 1024, 800, "", 2)}


@pytest.mark.parametrize("looks, expected", [
    ([("ABCDEF", TOP), ("AB....", TOP)], {tool.KEPT: 4}),
    ([("AB....", TOP), ("......", TOP)], {tool.KEPT: 2}),  # the others were never read
    ([("ABCDEF", TOP), ("GHIJKL", BOTTOM), ("..C...", TOP)], {tool.KEPT: 5}),
    ([("ABCDEF", TOP), ("GHIJKL", BOTTOM), ("......", TOP)], {tool.LOST: 6}),
    ([("ABCDEF", TOP), ("..C...", HIDDEN), ("ABCDEF", TOP)], {tool.KEPT: 5}),
    ([("ABCDEF", TOP), ("..C...", HIDDEN)], {tool.CANNOT_TELL: 5}),  # only the row says that it is page 1
    ([("SSSSST", TOP), ("SSS...", HIDDEN)], {tool.LOST: 3}),
    ([("ABCDEF", TOP), ("ABC...", TOP), ("ACDEFG", TOP)], {tool.KEPT: 3, tool.CHANGED: 3}),
])
def test_each_covered_row_that_was_read_before_counts_once(looks, expected):
    shop, = tool.shops(tool.play(pictures(*looks)))
    assert {what: n for what, n in tool.count(shop).items() if n} == expected


def test_between_two_pictures_the_plugin_hears_of_the_last_one_as_from_the_host():
    """Else three seconds without a picture look as if the plugin had not been asked, and the helper lets the old rows wait."""
    shop, = tool.shops(tool.play(pictures(("ABCDEF", TOP), ("......", TOP), apart=3)))
    assert len(shop) == 2 and tool.count(shop)[tool.KEPT] == 6


def test_a_row_shown_that_was_not_read_there_is_wrong():
    shop, = tool.shops(tool.play(pictures(("ABCDEF", TOP), ("GHIJKL", BOTTOM), ("GH....", BOTTOM))))
    shop[2].shown[2:] = shop[0].rows[2:]
    assert tool.count(shop)[tool.WRONG] == 4


def test_it_prints_counts_and_no_name(monkeypatch, capsys):
    folders = {"a": pictures(("ABCDEF", TOP), ("AB....", TOP)), "b": pictures(("ABCDEF", TOP), ("A.....", TOP)), "c": pictures(("AB", TOP), ("A.", TOP), seller=None)}
    monkeypatch.setattr(tool, "with_pictures", lambda folders: folders)
    monkeypatch.setattr(tool, "read", lambda folder, font_set, damaged: folders[folder.name])
    monkeypatch.setattr(sys, "argv", ["count_remembered.py", "a", "b", "c", "--apart", "3"])
    tool.main()
    said = capsys.readouterr().out
    zeros = "     0 wrong\n     0 cannot tell\n     0 of the kept, read otherwise later\n"
    assert said == (f"Other players' shops: 2\n     4 kept\n     0 lost\n     1 lost, in a shop whose seller never reads\n{zeros}"
                    f"Other players' shops held apart: 1\n     5 kept\n     0 lost\n     0 lost, in a shop whose seller never reads\n{zeros}")


def test_it_reads_a_folder_of_pictures_and_leaves_out_a_damaged_one(tmp_path, monkeypatch, capsys):
    """The other tests give `play` readings of their own. Here they come from files, as `count_hovers.read` gives them."""
    folder = tmp_path / "of-somebody"
    folder.mkdir()
    for name in ("1", "2", "4"):
        assert cv2.imwrite(str(folder / f"{name}.png"), np.zeros((300, 400, 3), np.uint8))
    (folder / "3.png").write_bytes((folder / "1.png").read_bytes()[:20])
    looks = iter([("ABCDEF", TOP), ("ABC...", TOP), ("AB....", TOP)])

    def with_a_shop(pixels, extensions, areas, **more):
        (_, shop, its), = pictures(next(looks))
        areas.update(its)
        return {**analyse(pixels, extensions, areas, **more), "player_shop": shop["player_shop"]}

    monkeypatch.setattr(count_hovers, "analyse", with_a_shop)
    monkeypatch.setattr(sys, "argv", ["count_remembered.py", str(folder)])
    tool.main()
    said = capsys.readouterr().out
    assert "     7 kept\n     0 lost\n" in said
    assert said.endswith("Left out, since they cannot be opened: 1 picture (folder 1: number 3)\n")
    assert "somebody" not in said and ".png" not in said
