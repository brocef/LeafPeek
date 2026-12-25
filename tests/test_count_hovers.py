"""tools/count_hovers.py, which counts what the Market Analyzer tells of the hovers in a folder of pictures: with readings of made-up shops, that go through the
engine's state as those of pictures do. Every seller is invented."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from leafpeek.builtin.descriptions import EquipmentNumbers, Stat
from leafpeek.builtin.player_shop import PlayerShop, PlayerShopRow
from leafpeek.engine.analysis import ReadArea, analyse
from leafpeek.extend import Reading
from test_market_checks import CLEAN, mouse, under

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))
import count_hovers  # noqa: E402

SELLER, TITLE = "Seller Quillfeather", "Made-up wares"
ROWS = [PlayerShopRow(name, None, category, 1, 1, price, False) for name, category, price in
        (("Opal", "Etc", 501), ("Opal", "Etc", 502), ("Blue Avenger", "Equip", 1_200_000), ("Opal", "Etc", 503), ("Opal", "Etc", 504), ("Opal", "Etc", 505))]
STEP = 0.5


def described(given):
    stats = given["stats"] and tuple(Stat(s["name"], s["total"], s["added"]) for s in given["stats"])
    return EquipmentNumbers(stats, given["enhancements"], None, given["name"], given["improved"], None, tuple(given["place"]), given["at_edge"])


def pictures(*shown):
    """Readings of pictures half a second apart, each of the rows that read and the description, or None."""
    nothing = analyse(np.zeros((300, 400, 3), np.uint8), count_hovers.EXTENSIONS, browser=True, font_set="windows")
    for n, (rows, hover) in enumerate(shown):
        shop = PlayerShop(TITLE, SELLER, tuple(rows), True, True, 0, (None,) * len(rows))
        found = {**nothing, "player_shop": Reading.of(shop), "equipment_numbers": Reading.of(() if hover is None else (described(hover),))}
        yield n * STEP, found, {"player_shop": ReadArea(200, 100, 1024, 800, "", 2), "descriptions": ReadArea(200, 100, 1800, 1400, "", 2)}


COVERED = under(ROWS, 2, 3)
KEPT_LATER = (ROWS, None), (COVERED, mouse(2)), (COVERED, mouse(2)), (ROWS, None)
NOT_KEPT = (COVERED, mouse(2, stats=None)), (COVERED, mouse(2, stats=None)), (ROWS, None)
OPAL = (ROWS, mouse(0, name="Opal", stats=None)), (ROWS, mouse(0, name="Opal", stats=None))


@pytest.mark.parametrize("times, shown, ended, checks", [
    (1, KEPT_LATER, {"kept": 1}, 1),
    (1, (*KEPT_LATER[:3], *OPAL), {"row_covered": 1}, 1),  # the check is made while the next item is under the mouse
    (1, NOT_KEPT, {"stats_unread": 1}, 0),
    (1, OPAL, {}, 0),
    (1, [(ROWS, mouse(2))], {"no reason": 1}, 0),
    (2, [(ROWS, mouse(2))], {"kept": 1}, 1),
    (1, [(ROWS, mouse(2)), (ROWS, mouse(2, stats=CLEAN, slots=10))], {"no reason": 2}, 0),
])
def test_each_hover_counts_once_with_its_last_reason(times, shown, ended, checks):
    counted = count_hovers.Hovers()
    count_hovers.play(pictures(*shown), times, counted)
    assert ({why: n for (_, why), n in counted.ended.items()}, counted.checks) == (ended, checks)


def test_a_file_that_opencv_cannot_open_is_left_out_and_its_path_is_not_printed(tmp_path):
    """OpenCV writes the path itself, past Python's own output and on Windows past `capfd` too. So this looks at what a program of its own prints."""
    script = """import sys; from pathlib import Path; from types import SimpleNamespace; import count_hovers
gone = SimpleNamespace(glob=lambda pattern: [Path(sys.argv[1])])  # as when a file goes away meanwhile; one without permission says the same
damaged = []; print(list(count_hovers.read(gone, "windows", damaged)), damaged)"""
    done = subprocess.run([sys.executable, "-c", script, str(tmp_path / "of-somebody" / "1.png")], capture_output=True, text=True, encoding="utf-8", timeout=60, cwd=Path(count_hovers.__file__).parent,
                          env={**os.environ, "PYTHONPATH": os.pathsep.join(map(str, (Path(count_hovers.__file__).parent, Path(count_hovers.__file__).parents[1])))})
    assert (done.stdout, done.stderr, done.returncode) == ("[] [1]\n", "", 0)


@pytest.mark.parametrize("tool", ["count_hovers", "count_remembered"])
def test_a_folder_without_pictures_stops_the_count(tool, tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "argv", [f"{tool}.py", str(tmp_path / "of-somebody")])
    with pytest.raises(SystemExit, match="^folder 1 is not there, or has no PNG pictures$"):
        __import__(tool).main()


def test_it_prints_counts_and_no_name(monkeypatch, capsys):
    monkeypatch.setattr(count_hovers, "with_pictures", lambda folders: folders)
    monkeypatch.setattr(count_hovers, "read", lambda folder, font_set, damaged: pictures(*(KEPT_LATER if folder.name == "a" else NOT_KEPT)))
    monkeypatch.setattr(sys, "argv", ["count_hovers.py", "a", "b"])
    count_hovers.main()
    said = capsys.readouterr().out
    assert said == ("In other players' shops: 2 hovers of a piece that needs a check\n     1 kept\n     1 stats_unread\n"
                    "In the player's own shop: 0 hovers of a piece that needs a check\nHovers that made a check: 1\n")
