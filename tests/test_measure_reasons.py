"""tools/measure_reasons.py: what its numbers mean, that both versions take turns, and that each is read by its own LeafPeek."""

from __future__ import annotations

import contextlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import measure_reasons as measuring  # noqa: E402


def test_the_percentile_is_one_of_the_numbers():
    numbers = list(range(1, 101))
    assert (measuring.percentile(numbers, 0.95), measuring.percentile(numbers, 0.5), measuring.percentile([7], 0.95)) == (95, 50, 7)
    assert measuring.percentile([1, 2, 3], 0.95) == 3


@pytest.mark.parametrize("more, passes", [([0.2] * 100, True), ([1.1] * 100, False), ([0.0] * 95 + [9.0] * 5, True), ([0.0] * 94 + [9.0] * 6, False)])
def test_the_limit_is_on_the_median_and_the_95th_percentile(more, passes):
    before = [30.0] * 100
    after = [30.0 + one for one in more]
    assert measuring.within(before, after) is passes
    assert measuring.lines("all", before, after).startswith("all: 100 pictures, median 30.00 ms before")


def test_both_take_turns_and_the_quickest_run_counts():
    asked = []

    def timer(name, times):
        left = iter(times)
        return lambda picture, runs: asked.append((name, picture)) or [next(left)]

    assert measuring.in_turns(b"p", [timer("old", [9, 0.003, 0.002]), timer("new", [0.001, 0.005, 0.004])], 2) == [2.0, 4.0]  # the first run of each does not count
    assert asked == [("old", b"p"), ("new", b"p"), ("old", b"p"), ("new", b"p"), ("new", b"p"), ("old", b"p")]


def test_a_worker_that_reads_with_another_leafpeek_is_an_error(tmp_path, monkeypatch):
    """Else the new version would be timed against itself."""
    monkeypatch.setattr(measuring, "WORKER", ["-c", "print('\"C:/elsewhere/leafpeek/__init__.py\"', flush=True); input()"])
    with pytest.raises(RuntimeError, match="another LeafPeek"):
        with measuring.on_the_desktop(tmp_path, "windows"):
            pass


def test_a_worker_that_ends_before_its_first_line_is_an_error(tmp_path, monkeypatch):
    """As where the LeafPeek that it finds is too old for it. Its own error stands above, from the worker itself."""
    monkeypatch.setattr(measuring, "WORKER", ["-c", "raise SystemExit(3)"])
    with pytest.raises(RuntimeError, match="ended before"):
        with measuring.on_the_desktop(tmp_path, "windows"):
            pass


def test_the_earlier_version_is_timed_twice_and_only_the_new_one_is_judged(tmp_path, monkeypatch, capsys):
    trees = []

    @contextlib.contextmanager
    def reads(tree, computer):
        trees.append(tree)
        yield lambda picture, times: [0.012 if tree == measuring.TREE else 0.010]

    for name in "ab":
        (tmp_path / f"{name}.png").write_bytes(b"")
    monkeypatch.setattr(measuring, "looked_at", lambda path, computer: (True, path.stem == "a"))
    monkeypatch.setattr(measuring, "export", lambda commit, folder: [])
    monkeypatch.setattr(measuring, "on_the_desktop", reads)
    assert measuring.main(["HEAD", str(tmp_path)]) == 1  # 2 ms longer
    assert len(trees) == 3 and trees[0] == trees[2] != trees[1] == measuring.TREE
    said = capsys.readouterr().out.splitlines()
    assert [line.split(":")[0] for line in said] == ["with a description", "in which a part of one did not read", "the others", "noise, the earlier version against itself"]
    assert "+2.00 (95th" in said[0] and "1 pictures" in said[1] and "+0.00 (95th" in said[3]


def test_without_a_description_nothing_is_timed(tmp_path, capsys):
    assert measuring.main(["HEAD", str(tmp_path)]) == 1
    assert "no picture" in capsys.readouterr().err
